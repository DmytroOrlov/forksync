"""Connected product scenario D: live interrupt, rollback and resume (T019).

The controller owns the repository lock and is inside a protected implementation
turn.  A verified live interrupt reaches the active controller (never a second
state writer), the native turn is interrupted and reconciled, the workspace is
rolled back to the retained safe anchor, and the same durable run is resumed
with a fresh implementation session.
"""

from __future__ import annotations

import json
import signal
import threading
import unittest

from forksync.git_engine import GitRepository
from forksync.store import RepositoryLock, Store
from tests.runtime.test_role_authority import (
    latest_user_text,
    tool_results_after_user,
    OPENCODE,
)
from tests.support.s3_cli import S3CliHarness, build_history, verified_review_pass
from tests.support.runtime_fixture import ToolCall, text_reply, tool_reply

FEASIBILITY = json.dumps(
    {
        "schema_version": "1.0",
        "verdict": "feasible",
        "rationale": "The endpoint changes app.txt; direct adaptation is coherent.",
        "assignments": [
            {
                "title": "Resolve app.txt",
                "edit_paths": ["app.txt"],
                "acceptance_criteria": "app.txt is resolved without conflict markers.",
                "closure_checks": [],
            },
            {
                "title": "Adapt notes.txt",
                "edit_paths": ["notes.txt"],
                "acceptance_criteria": "Notes reflect the new endpoint.",
                "closure_checks": [],
            },
            {
                "title": "Adapt settings.txt",
                "edit_paths": ["settings.txt"],
                "acceptance_criteria": "Settings reflect the new endpoint.",
                "closure_checks": [],
            },
        ],
        "hold": None,
    }
)



class InterruptRecoveryScenarioTests(unittest.TestCase):
    maxDiff = None

    @unittest.skipUnless(OPENCODE.exists(), "approved OpenCode executable is unavailable")
    def test_live_interrupt_rollback_then_resume(self) -> None:
        seen: dict[str, int] = {}
        implementation_started = threading.Event()
        release = threading.Event()
        interrupted_sessions: list[str] = []
        expected_anchors: list[str] = []
        implementation_prompts: list[str] = []

        def responder(body):
            text = latest_user_text(body)
            results = tool_results_after_user(body)
            if "read-only planning role" in text:
                seen["planning"] = seen.get("planning", 0) + 1
                return text_reply(FEASIBILITY)
            if "Independently review" in text:
                seen["review"] = seen.get("review", 0) + 1
                return text_reply(verified_review_pass(text))
            if "Implement this ForkSync assignment" in text:
                if not results:
                    seen["implementation"] = seen.get("implementation", 0) + 1
                    implementation_prompts.append(text)
                    if "Adapt notes.txt" in text:
                        path = "notes.txt"
                    elif "Adapt settings.txt" in text:
                        path = "settings.txt"
                    else:
                        path = "app.txt"
                    return tool_reply(
                        ToolCall(
                            id=f"write_{seen['implementation']}", name="write",
                            arguments={"path": path, "content": "resolved\n"},
                        )
                    )
                if seen["implementation"] == 2:
                    expected_anchors.append(harness.repo.rev_parse("HEAD"))
                    implementation_started.set()
                    release.wait(15)
                return text_reply("done")
            return text_reply("ok")

        harness = S3CliHarness(self, responder)
        history = build_history(
            harness.repo,
            base_files={
                "app.txt": b"base\n", "notes.txt": b"notes\n", "settings.txt": b"settings\n",
                "sentinel.txt": b"sentinel\n",
            },
            fork_changes={"app.txt": b"fork\n"},
            endpoint1_changes={"app.txt": b"endpoint one\n"},
        )

        evidence_dir = harness.root / "shared-evidence"

        # A harmless default handler prevents a stray signal from terminating
        # the test process before the controller installs its own handler.
        previous = signal.getsignal(signal.SIGUSR1)
        signal.signal(signal.SIGUSR1, lambda *_: None)

        interrupt_results = []

        def interrupt_once() -> None:
            try:
                if implementation_started.wait(30):
                    interrupt_results.append(harness._invoke([
                        "interrupt", "--checkout", str(harness.checkout), "--json",
                    ]))
            finally:
                release.set()

        sender = threading.Thread(target=interrupt_once)
        sender.start()
        try:
            code, payload = harness.run(
                "prj_interrupt",
                history["base"],
                history["fork"],
                endpoint=history["endpoint1"],
                limits={"turns": 6, "retries": 1},
                evidence_dir=evidence_dir,
            )
        finally:
            release.set()
            sender.join(timeout=30)
            signal.signal(signal.SIGUSR1, previous)

        self.assertEqual(len(interrupt_results), 1, payload)
        interrupt_code, interrupt_result = interrupt_results[0]
        self.assertEqual(interrupt_code, 0, interrupt_result)
        self.assertEqual(interrupt_result["status"], "signalled")
        self.assertEqual(code, 3, payload)  # EXIT_HOLD
        self.assertEqual(payload["result"], "hold", payload)
        evidence = payload["evidence"]
        self.assertIn("interrupt", evidence, payload)
        self.assertTrue(evidence["interrupt"]["quiescence"]["quiescent"], payload)
        self.assertIn("rollback", evidence, payload)
        self.assertEqual(
            evidence["rollback"]["anchor_commit"],
            expected_anchors[0],
        )
        run_id = evidence["run_id"]
        # The interrupted implementation session is retained in the evidence.
        sessions = evidence["sessions"]
        implementation_keys = [
            key for key in sessions if key.startswith("implementation")
        ]
        self.assertTrue(implementation_keys)
        interrupted_sessions.extend(sessions[key] for key in implementation_keys)

        # The workspace is restored exactly to the retained safe anchor.
        lock = RepositoryLock.acquire(harness.checkout)
        try:
            repository = GitRepository.open(harness.checkout)
            observation = repository.observe()
        finally:
            lock.release()
        self.assertTrue(observation.clean)
        self.assertEqual(observation.head, expected_anchors[0])
        self.assertEqual((harness.checkout / "notes.txt").read_bytes(), b"notes\n")
        with Store(harness.state) as store:
            run_before = store.get_run(run_id)
            attempt = store.attempts_for_run(run_id)[0]
            self.assertEqual(
                [item["status"] for item in store.assignments_for_attempt(attempt.attempt_id)],
                ["verified", "assigned", "assigned"],
            )
        self.assertEqual(run_before.consumption["turns"], 3)
        exports_before = {path: path.read_bytes()
                          for path in (evidence_dir / "native-sessions").glob("*.json")}
        self.assertTrue(exports_before)

        # Operator inputs can approve another local profile, but the prior run
        # can only use its durable execution and check authority.
        original_profile = harness.profile_path.read_bytes()
        original_inputs = harness.inputs_path.read_bytes()
        profile = json.loads(original_profile)
        profile["model"] = "different-model"
        profile["provider"]["models"]["different-model"] = profile["provider"]["models"]["script-model"]
        harness.profile_path.write_text(json.dumps(profile))
        harness.write_inputs(validation_commands=(("true",),))
        inputs = json.loads(harness.inputs_path.read_bytes())
        inputs["profile"]["model"] = "different-model"
        harness.inputs_path.write_text(json.dumps(inputs))
        code_bad, bad = harness.resume("prj_interrupt", history["base"], history["fork"], run_id=run_id)
        self.assertEqual(code_bad, 3, bad)
        self.assertEqual(bad["evidence"]["error"]["code"], "ONBOARDING_AUTHORITY_CONFLICT")
        self.assertEqual(seen["implementation"], 2)
        harness.profile_path.write_bytes(original_profile)
        harness.inputs_path.write_bytes(original_inputs)

        code_missing, missing = harness.resume(
            "prj_interrupt", history["base"], history["fork"], run_id="run_missing",
        )
        self.assertEqual(code_missing, 3, missing)
        self.assertEqual(missing["evidence"]["error"]["code"], "STORE_RUN_UNKNOWN")
        code_wrong, wrong = harness.resume(
            "prj_interrupt", history["base"], history["fork"], run_id=run_id,
            endpoint=history["base"],
        )
        self.assertEqual(code_wrong, 3, wrong)
        self.assertEqual(wrong["evidence"]["error"]["code"], "MAINTENANCE_RESUME_UNAVAILABLE")
        self.assertEqual(harness.repo.rev_parse("HEAD"), expected_anchors[0])

        original_ref = "refs/heads/main"
        harness.repo.git("update-ref", original_ref, history["base"], history["fork"])
        try:
            code_moved, moved = harness.resume(
                "prj_interrupt", history["base"], history["fork"], run_id=run_id,
            )
            self.assertEqual(code_moved, 3, moved)
            self.assertEqual(moved["evidence"]["error"]["code"], "GIT_ORIGINAL_BRANCH_MOVED")
            self.assertEqual(harness.repo.rev_parse("HEAD"), expected_anchors[0])
            self.assertEqual(seen["implementation"], 2)
        finally:
            harness.repo.git("update-ref", original_ref, history["fork"], history["base"])

        # Resume the same durable run from the retained anchor with a fresh
        # implementation session, then complete and promote.
        code2, payload2 = harness.resume(
            "prj_interrupt",
            history["base"],
            history["fork"],
            run_id=run_id,
            evidence_dir=evidence_dir,
        )
        self.assertEqual(code2, 0, payload2)
        self.assertEqual(payload2["result"], "target_reached", payload2)
        self.assertEqual(payload2["evidence"]["reached_upstream"], history["endpoint1"])
        self.assertEqual(
            payload2["evidence"]["run_id"], run_id, "resume must not replace the run"
        )
        resumed_sessions = payload2["evidence"]["sessions"]
        resumed_implementation = [
            resumed_sessions[key]
            for key in resumed_sessions
            if key.startswith("implementation")
        ]
        self.assertTrue(resumed_implementation)
        # A fresh implementation session was created after the interrupt.
        self.assertTrue(
            set(resumed_implementation).isdisjoint(set(interrupted_sessions))
        )
        self.assertEqual(seen["implementation"], 4)
        self.assertEqual(seen["planning"], 1)
        self.assertIn("fresh_implementation_session_required", implementation_prompts[2])
        with Store(harness.state) as store:
            resumed = store.get_run(run_id)
            self.assertEqual(resumed.limits, run_before.limits)
            self.assertEqual(resumed.consumption["turns"], 6)
            assignments = store.assignments_for_attempt(attempt.attempt_id)
            self.assertEqual([item["status"] for item in assignments], ["verified"] * 3)
            interrupted_then_retried = store.native_turns_for_assignment(assignments[1]["assignment_id"])
            self.assertEqual([item["status"] for item in interrupted_then_retried], ["interrupted", "observed"])
            self.assertEqual(len({item["turn_id"] for item in interrupted_then_retried}), 2)
        for path, before in exports_before.items():
            self.assertEqual(path.read_bytes(), before)
        exports_after = [json.loads(path.read_bytes())
                         for path in (evidence_dir / "native-sessions").glob("*.json")
                         if path not in exports_before]
        self.assertTrue(any(
            record["session_id"] in resumed_implementation
            and any(turn["run_id"] == run_id and turn["attempt_id"] == attempt.attempt_id
                    for turn in record["turns"])
            for record in exports_after
        ))
        self.assertEqual(harness.repo.ref_value("refs/heads/main"), history["fork"])


class NativeTurnRecoveryTests(unittest.TestCase):
    """Restart-side recovery of a dispatched native turn (no live controller)."""

    def setUp(self) -> None:
        from forksync.git_engine import GitRepository
        from forksync.store import RepositoryLock, Store
        from tests.support.git_fixture import build_merge_fixture
        from tests.support.m2_harness import fixture_authority

        self.fixture = build_merge_fixture()
        self.addCleanup(self.fixture.repository.close)
        self.checkout = self.fixture.repository.path
        self.store = Store(self.fixture.repository.root / "recover-state.db")
        self.addCleanup(self.store.close)
        self.lock = RepositoryLock.acquire(self.checkout)
        self.addCleanup(self.lock.release)
        self.repository = GitRepository.open(self.checkout)
        self.store.register_project(
            self.lock,
            "prj_recover",
            accepted_upstream_commit=self.fixture.base,
            accepted_fork_commit=self.fixture.fork,
            authority=fixture_authority(),
        )
        self.run = self.store.create_run(
            self.lock,
            self.repository,
            "run_recover",
            project_id="prj_recover",
            pinned_target_commit=self.fixture.endpoint,
            limits={"wall_seconds": 600, "turns": 10, "retries": 2},
            original_branch="main",
        )
        self.attempt = self.store.start_endpoint_attempt(
            self.lock,
            self.repository,
            "att_recover",
            run_id=self.run.run_id,
            endpoint_commit=self.fixture.endpoint,
        )
        self.store.prepare_draft(self.lock, self.repository, self.attempt.attempt_id)
        self.store.activate_integration_branch(
            self.lock, self.repository, self.attempt.attempt_id
        )
        self.assignment_id = "att_recover.asn001"
        self.store.record_assignment(
            self.lock,
            self.assignment_id,
            attempt_id=self.attempt.attempt_id,
            scope_paths=(b"conflict.txt",),
        )
        self.effect = self._dispatch_effect()

    def _dispatch_effect(self):
        from forksync.store import NATIVE_TURN_KIND

        effect = self.store.begin_effect(
            self.lock,
            project_id="prj_recover",
            run_id=self.run.run_id,
            attempt_id=self.attempt.attempt_id,
            candidate_id=None,
            operation_kind=NATIVE_TURN_KIND,
            authority={
                "role": "implementation",
                "session_id": "ses_interrupted",
                "prompt_message_id": "msg_interrupted",
                "turn_attempt_id": "turn_recover",
                "request_hash": "hash",
                "assignment": self.assignment_id,
            },
            expected_before={"session_id": "ses_interrupted", "status": "intended"},
            expected_after={"session_id": "ses_interrupted", "status": "observed"},
            recovery={"action": "never blindly resend"},
        )
        self.store.start_effect(self.lock, effect.operation_id)
        self.store.record_effect_observation(
            self.lock,
            effect.operation_id,
            {"dispatch": {"session_id": "ses_interrupted", "prompt_message_id": "msg_interrupted"}},
        )
        return self.store.get_effect(effect.operation_id)

    def test_recover_holds_without_prior_writer_quiescence(self) -> None:
        from forksync.maintenance import recover_run
        from forksync.outcomes import Hold

        for content in (None, b"partial model edit\n"):
            with self.subTest(content=content):
                if content is not None:
                    self.fixture.repository.write("conflict.txt", content)
                before = self.repository.observe().snapshot()
                original = (self.checkout / "conflict.txt").read_bytes()
                with self.assertRaises(Hold) as raised:
                    recover_run(store=self.store, lock=self.lock, repository=self.repository)
                self.assertEqual(raised.exception.code, "MAINTENANCE_RECOVER_UNKNOWN")
                self.assertEqual(self.repository.observe().snapshot(), before)
                self.assertEqual((self.checkout / "conflict.txt").read_bytes(), original)
                self.assertEqual(self.store.pending_effect(), self.effect)

    def test_recover_holds_on_unknown_workspace_change(self) -> None:
        from forksync.maintenance import recover_run
        from forksync.outcomes import Hold

        self.fixture.repository.write("sentinel.txt", b"unknown edits\n")
        with self.assertRaises(Hold) as raised:
            recover_run(
                store=self.store, lock=self.lock, repository=self.repository
            )
        self.assertEqual(raised.exception.code, "MAINTENANCE_RECOVER_UNKNOWN")
        # The unknown change and pending intent are preserved, never hidden.
        self.assertEqual(
            (self.checkout / "sentinel.txt").read_bytes(), b"unknown edits\n"
        )
        self.assertIsNotNone(self.store.pending_effect())

    def test_validation_recovery_requires_prior_writer_quiescence(self) -> None:
        from forksync.maintenance import recover_run
        from forksync.outcomes import Hold
        from forksync.store import VALIDATION_RUN_KIND

        self.store.record_effect_observation(
            self.lock, self.effect.operation_id,
            {"fixture": "verified native shutdown"}, status="failed",
        )
        before = self.repository.observe().snapshot()

        def validation_intent():
            return self.store.begin_effect(
                self.lock, project_id=self.run.project_id, run_id=self.run.run_id,
                attempt_id=self.attempt.attempt_id, candidate_id=None,
                operation_kind=VALIDATION_RUN_KIND,
                authority={"commands": [["sleep", "60"]]},
                expected_before={"head": before["head"], "clean": True},
                expected_after={"head": before["head"], "clean": True},
                recovery={"action": "reconcile the prior validation writer"},
            )

        intended = validation_intent()
        result = recover_run(store=self.store, lock=self.lock, repository=self.repository)
        self.assertEqual(result["status"], "retry")
        self.assertEqual(self.store.get_effect(intended.operation_id).status, "failed")

        started = validation_intent()
        self.store.start_effect(self.lock, started.operation_id)
        with self.assertRaises(Hold) as raised:
            recover_run(store=self.store, lock=self.lock, repository=self.repository)
        self.assertEqual(raised.exception.code, "STORE_VALIDATION_UNCERTAIN")
        self.assertEqual(self.store.pending_effect().operation_id, started.operation_id)
        self.assertEqual(self.store.pending_effect().status, "started")
        self.assertEqual(self.repository.observe().snapshot(), before)


class InterruptCliVerificationTests(unittest.TestCase):
    """The interrupt command is only a verified signal sender."""

    def test_interrupt_signals_only_verified_owner(self) -> None:
        import io
        import json
        import os
        import signal
        from contextlib import redirect_stdout

        from forksync import cli
        from forksync.runtime.native import observe_process
        from forksync.store import RepositoryLock
        from tests.support.git_fixture import build_merge_fixture

        fixture = build_merge_fixture()
        self.addCleanup(fixture.repository.close)
        me = observe_process(os.getpid())
        identity = {
            "owner_uid": me.owner_uid,
            "process_start": me.process_start,
            "executable_realpath": str(me.executable_realpath),
        }
        lock = RepositoryLock.acquire(
            fixture.repository.path, owner_identity=identity
        )
        self.addCleanup(lock.release)
        previous = signal.getsignal(signal.SIGUSR1)
        received: list[bool] = []
        signal.signal(signal.SIGUSR1, lambda *_: received.append(True))

        def invoke():
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = cli.main(
                    [
                        "interrupt",
                        "--checkout", str(fixture.repository.path),
                        "--json",
                    ]
                )
            return code, json.loads(buffer.getvalue())

        try:
            code, payload = invoke()
            self.assertEqual(code, 0, payload)
            self.assertEqual(payload["status"], "signalled")
            self.assertEqual(len(received), 1)
            # A mismatched process-start identity is refused and not signalled.
            metadata = json.loads(lock.lock_path.read_text(encoding="utf-8"))
            metadata["owner_identity"]["process_start"] = "0.000000"
            lock.lock_path.write_text(json.dumps(metadata), encoding="utf-8")
            before = len(received)
            code2, payload2 = invoke()
            self.assertEqual(code2, cli.EXIT_SECURITY, payload2)
            self.assertEqual(payload2["status"], "security_failure")
            self.assertEqual(len(received), before)
        finally:
            signal.signal(signal.SIGUSR1, previous)


if __name__ == "__main__":
    unittest.main()
