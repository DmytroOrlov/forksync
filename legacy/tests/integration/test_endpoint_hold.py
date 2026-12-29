"""Connected scenario C: a feasibility HOLD and operator-selected replacement."""


from __future__ import annotations

import json
import unittest

from forksync.store import NATIVE_TURN_KIND, RepositoryLock, Store
from tests.runtime.test_role_authority import (
    latest_user_text,
    tool_results_after_user,
    OPENCODE,
)
from tests.support.s3_cli import S3CliHarness, build_history, verified_review_pass
from tests.support.runtime_fixture import ToolCall, text_reply, tool_reply

HOLD = json.dumps(
    {
        "schema_version": "1.0",
        "verdict": "hold",
        "rationale": "The later target replaces the architecture owner that the "
        "selected endpoint still preserves, so adapting here would be wasted work.",
        "assignments": [],
        "hold": {
            "reason": "The selected endpoint is a transient architecture that the "
            "later ultimate target replaces.",
            "evidence": "The ultimate-target owner evidence removes the timing "
            "owner this endpoint preserves.",
        },
    }
)


FEASIBLE = json.dumps({
    "schema_version": "1.0",
    "verdict": "feasible",
    "rationale": "The replacement endpoint has a stable owner and a coherent adaptation.",
    "assignments": [{
        "title": "Adapt the replacement endpoint",
        "edit_paths": ["app.txt"],
        "acceptance_criteria": "Preserve the fork behavior at the new owner.",
        "closure_checks": [],
    }],
    "hold": None,
})


class EndpointHoldScenarioTests(unittest.TestCase):
    def make_history(self):
        seen: dict[str, int] = {}
        planning_prompts: list[str] = []

        def responder(body):
            text = latest_user_text(body)
            if "Independently review" in text:
                seen["review"] = seen.get("review", 0) + 1
                return text_reply(verified_review_pass(text))
            if "read-only planning role" in text:
                planning_prompts.append(text)
                selected = f"Selected endpoint: {history['endpoint1']}\n"
                return text_reply(HOLD if selected in text else FEASIBLE)
            if "Implement this ForkSync assignment" in text:
                if tool_results_after_user(body):
                    return text_reply("adapted")
                seen["implementation"] = seen.get("implementation", 0) + 1
                return tool_reply(ToolCall(
                    id="write_app", name="write",
                    arguments={"path": "app.txt", "content": "resolved at the new owner\n"},
                ))
            return text_reply("ok")

        harness = S3CliHarness(self, responder)
        history = build_history(
            harness.repo,
            base_files={"app.txt": b"base\n", "sentinel.txt": b"sentinel\n"},
            fork_changes={"app.txt": b"fork\n"},
            endpoint1_changes={"app.txt": b"endpoint one\n"},
            endpoint2_changes={"app.txt": b"endpoint two\n"},
        )
        return harness, history, seen, planning_prompts

    @unittest.skipUnless(OPENCODE.exists(), "approved OpenCode executable is unavailable")
    def test_reasoned_hold_before_implementation_spend(self) -> None:
        harness, history, seen, planning_prompts = self.make_history()
        evidence_dir = harness.root / "shared-evidence"
        # E1 uses one planning turn. E2 needs planning, implementation and review.
        limits = {"turns": 4, "retries": 1}
        code, payload = harness.run(
            "prj_hold",
            history["base"],
            history["fork"],
            endpoint=history["endpoint1"],
            target=history["endpoint2"],
            evidence_dir=evidence_dir,
            limits=limits,
        )
        self.assertEqual(code, 3, payload)  # EXIT_HOLD
        self.assertEqual(payload["result"], "hold", payload)
        self.assertIn("wasted work", payload["detail"])
        self.assertIn("forksync run", payload["evidence"]["next_action"])
        # No implementation turn was spent after infeasibility was established.
        self.assertEqual(seen.get("implementation", 0), 0)
        # The feasibility prompt carried the later ultimate target and its owner
        # evidence, not only the selected endpoint.
        self.assertEqual(len(planning_prompts), 1)
        self.assertIn(history["endpoint2"], planning_prompts[0])
        self.assertIn("ultimate_target_owners", planning_prompts[0])
        with Store(harness.state) as store:
            # Initial acceptance of the imported pair is established, but no
            # maintenance candidate was created for the held endpoint.
            checkpoint = store.latest_checkpoint("prj_hold")
            self.assertIsNotNone(checkpoint)
            assert checkpoint is not None
            self.assertEqual(checkpoint.acceptance_kind, "initial")
            runs = store.runs_for_project("prj_hold")
            self.assertEqual(len(runs), 2)  # initial acceptance + held directed run
            held_run = runs[0]
            self.assertEqual(held_run.status, "active")
            self.assertEqual(store.candidates_for_run(held_run.run_id), ())

            held_attempt, = store.attempts_for_run(held_run.run_id)
            self.assertEqual(held_attempt.endpoint_commit, history["endpoint1"])
            self.assertEqual(held_attempt.status, "drafted")
            self.assertEqual(held_run.consumption["turns"], 1)
            self.assertIsNone(store.pending_effect())
        self.assertTrue(held_attempt.retention)
        self.assertEqual(harness.repo.rev_parse("HEAD"), history["fork"])
        exports_before = {path: path.read_bytes()
                          for path in (evidence_dir / "native-sessions").glob("*.json")}
        self.assertTrue(any(
            any(turn["attempt_id"] == held_attempt.attempt_id for turn in json.loads(data)["turns"])
            for data in exports_before.values()
        ))

        wrong_resume, result = harness.resume(
            "prj_hold", history["base"], history["fork"],
            run_id=held_run.run_id, endpoint=history["endpoint2"],
        )
        self.assertEqual(wrong_resume, 3, result)
        self.assertEqual(result["evidence"]["error"]["code"], "MAINTENANCE_RESUME_UNAVAILABLE")

        def select_replacement():
            # Omitted --target preserves the active pin and its budget.
            return harness.run(
                "prj_hold", history["base"], history["fork"],
                endpoint=history["endpoint2"], evidence_dir=evidence_dir,
            )

        operator_file = harness.checkout / "operator-work.txt"
        operator_file.write_bytes(b"operator work\n")
        dirty_code, dirty = select_replacement()
        self.assertEqual(dirty_code, 3, dirty)
        self.assertEqual(dirty["evidence"]["error"]["code"], "GIT_WORKSPACE_DIRTY")
        self.assertEqual(operator_file.read_bytes(), b"operator work\n")
        operator_file.unlink()

        with Store(harness.state) as store, RepositoryLock.acquire(harness.checkout) as lock:
            pending = store.begin_effect(
                lock, project_id=held_run.project_id, run_id=held_run.run_id,
                attempt_id=held_attempt.attempt_id, candidate_id=None, operation_kind=NATIVE_TURN_KIND,
                authority={}, expected_before={}, expected_after={}, recovery={},
            )
            pending = store.start_effect(lock, pending.operation_id)
        pending_code, blocked = select_replacement()
        self.assertEqual(pending_code, 3, blocked)
        self.assertEqual(blocked["evidence"]["error"]["code"], "STORE_EFFECT_PENDING")
        self.assertEqual(harness.repo.rev_parse("HEAD"), history["fork"])
        with Store(harness.state) as store, RepositoryLock.acquire(harness.checkout) as lock:
            self.assertEqual(store.pending_effect(), pending)
            self.assertEqual(store.attempts_for_run(held_run.run_id), (held_attempt,))
            self.assertEqual(store.get_run(held_run.run_id).consumption, held_run.consumption)
            store.record_effect_observation(
                lock, pending.operation_id, {"fixture": "no external writer was launched"},
                status="failed",
            )
        self.assertEqual(len(planning_prompts), 1)
        self.assertEqual(seen.get("implementation", 0), 0)

        # Alternate spelling of the same pin cannot be used to reset the budget.
        reset_code, reset = harness.run(
            "prj_hold", history["base"], history["fork"], endpoint=history["endpoint2"],
            target=history["endpoint2"].upper(), limits={"turns": 9},
        )
        self.assertEqual(reset_code, 3, reset)
        self.assertEqual(reset["evidence"]["error"]["code"], "MAINTENANCE_RESUME_UNAVAILABLE")
        self.assertEqual(len(planning_prompts), 1)

        code, accepted = select_replacement()
        self.assertEqual(code, 0, accepted)
        self.assertEqual(accepted["result"], "target_reached")
        self.assertEqual(accepted["evidence"]["run_id"], held_run.run_id)
        self.assertEqual(accepted["evidence"]["reached_upstream"], history["endpoint2"])
        self.assertEqual(seen["implementation"], 1)
        self.assertEqual(len(planning_prompts), 2)
        self.assertIn(f"Selected endpoint: {history['endpoint2']}\n", planning_prompts[-1])
        self.assertIn(f"Accepted upstream: {checkpoint.upstream_commit}\n", planning_prompts[-1])
        self.assertIn(f"Accepted fork: {checkpoint.fork_commit}\n", planning_prompts[-1])

        with Store(harness.state) as store:
            self.assertEqual(len(store.runs_for_project("prj_hold")), 2)
            continued = store.get_run(held_run.run_id)
            self.assertEqual(continued.limits, held_run.limits)
            self.assertEqual(continued.pinned_target_commit, held_run.pinned_target_commit)
            self.assertEqual(continued.consumption["turns"], held_run.consumption["turns"] + 3)
            self.assertGreater(continued.consumption["wall_seconds"], held_run.consumption["wall_seconds"])
            self.assertEqual(continued.consumption["retries"], held_run.consumption["retries"])
            previous, replacement = store.attempts_for_run(held_run.run_id)
            self.assertEqual(previous.status, "abandoned")
            self.assertEqual(previous.draft_evidence, held_attempt.draft_evidence)
            self.assertEqual(previous.initial_provisional_commit, held_attempt.initial_provisional_commit)
            self.assertEqual(previous.retention, held_attempt.retention)
            self.assertEqual(replacement.endpoint_commit, history["endpoint2"])
            self.assertEqual(replacement.status, "accepted")
            latest = store.latest_checkpoint("prj_hold")
            self.assertEqual(latest.parent_checkpoint_id, checkpoint.checkpoint_id)
            self.assertEqual(latest.prior_upstream_commit, checkpoint.upstream_commit)
            self.assertEqual(latest.prior_fork_commit, checkpoint.fork_commit)
        for ref in held_attempt.retention:
            self.assertEqual(harness.repo.ref_value(ref["ref"]), ref["object_id"])
        for path, data in exports_before.items():
            self.assertEqual(path.read_bytes(), data)
        self.assertEqual(harness.repo.ref_value("refs/heads/main"), history["fork"])

    @unittest.skipUnless(OPENCODE.exists(), "approved OpenCode executable is unavailable")
    def test_new_target_requires_an_explicit_pin(self) -> None:
        harness, history, seen, planning_prompts = self.make_history()
        pair = ("prj_repin", history["base"], history["fork"])
        code, held = harness.run(*pair, endpoint=history["endpoint1"])
        self.assertEqual(code, 3, held)
        old_run_id = held["evidence"]["run_id"]

        code, outside_pin = harness.run(*pair, endpoint=history["endpoint2"])
        self.assertEqual(code, 3, outside_pin)
        self.assertEqual(outside_pin["evidence"]["error"]["code"], "SELECTED_ENDPOINT_BEYOND_TARGET")
        self.assertEqual(len(planning_prompts), 1)
        self.assertEqual(seen.get("implementation", 0), 0)

        code, accepted = harness.run(*pair, endpoint=history["endpoint2"], target=history["endpoint2"])
        self.assertEqual(code, 0, accepted)
        new_run_id = accepted["evidence"]["run_id"]
        self.assertNotEqual(new_run_id, old_run_id)
        with Store(harness.state) as store:
            self.assertEqual(store.get_run(old_run_id).status, "abandoned")
            self.assertEqual(store.get_run(old_run_id).consumption["turns"], 1)
            previous, = store.attempts_for_run(old_run_id)
            self.assertEqual(previous.status, "abandoned")
            self.assertTrue(previous.retention)
            self.assertEqual(store.get_run(new_run_id).pinned_target_commit, history["endpoint2"])
            self.assertEqual(store.get_run(new_run_id).consumption["turns"], 3)


if __name__ == "__main__":
    unittest.main()
