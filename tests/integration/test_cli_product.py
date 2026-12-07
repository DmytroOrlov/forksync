"""Connected product scenario A through the public CLI.

Public CLI onboarding and initial acceptance, actual selected-endpoint
adaptation, exact validation, fresh review and promotion, followed by a second
directed run that starts from the same project's latest accepted checkpoint.
"""

from __future__ import annotations

import hashlib
import json
import unittest

from forksync.git_engine import GitRepository
from forksync.store import NATIVE_TURN_KIND, RepositoryLock, Store, accepted_ref_for
from tests.runtime.test_role_authority import OPENCODE
from tests.support.s3_cli import S3CliHarness, build_history, cli_responder, verified_review_pass
from tests.runtime.test_role_authority import latest_user_text
from tests.support.runtime_fixture import text_reply

FEASIBILITY = json.dumps(
    {
        "schema_version": "1.0",
        "verdict": "feasible",
        "rationale": "The endpoint changes app.txt; direct adaptation preserves the keeper.",
        "assignments": [
            {
                "title": "Resolve app.txt",
                "edit_paths": ["app.txt"],
                "acceptance_criteria": "app.txt is resolved without conflict markers.",
                "closure_checks": [],
            }
        ],
        "hold": None,
    }
)


class CliProductScenarioTests(unittest.TestCase):
    maxDiff = None

    @unittest.skipUnless(OPENCODE.exists(), "approved OpenCode executable is unavailable")
    def test_instruction_transitions_and_admission(self) -> None:
        seen = {}
        harness = S3CliHarness(self, cli_responder(feasibility=FEASIBILITY, seen=seen))
        original, approved, unapproved = (b"# Original\n", b"# Approved replacement\n", b"# Unapproved third\n")
        history = build_history(
            harness.repo,
            base_files={"app.txt": b"base\n", "AGENTS.md": original},
            fork_changes={"app.txt": b"fork\n"},
            endpoint1_changes={"app.txt": b"upstream one\n", "AGENTS.md": approved},
            endpoint2_changes={"app.txt": b"upstream two\n", "AGENTS.md": unapproved},
        )
        pair = ("prj_instructions", history["base"], history["fork"])
        inputs = json.loads(harness.inputs_path.read_text())
        inputs["approved_instruction_hashes"] = {
            "AGENTS.md": [hashlib.sha256(data).hexdigest() for data in (approved, original)]
        }
        local_executable = harness.checkout / "local-executable"
        local_executable.write_text("#!/bin/sh\necho fixture\n")
        local_executable.chmod(0o755)
        disallowed = {**inputs, "executable": {
            "path": str(local_executable), "version": "fixture",
            "sha256": hashlib.sha256(local_executable.read_bytes()).hexdigest(),
        }}
        harness.inputs_path.write_text(json.dumps(disallowed))
        code, result = harness.run(*pair, endpoint=history["endpoint1"])
        self.assertEqual(code, 5, result)
        self.assertEqual(result["diagnostics"][0]["code"], "RUNTIME_PATH_UNTRUSTED")
        local_executable.unlink()
        harness.inputs_path.write_text(json.dumps(inputs))

        code, result = harness.run(*pair, endpoint=history["endpoint2"], target=history["endpoint1"])
        self.assertEqual(code, 3, result)
        self.assertEqual(result["evidence"]["error"]["code"], "SELECTED_ENDPOINT_BEYOND_TARGET")
        with Store(harness.state) as store:
            self.assertEqual(store.runs_for_project(pair[0]), ())
        self.assertEqual(seen, {})

        code, result = harness.run(*pair, endpoint=history["endpoint1"])
        self.assertEqual(code, 0, result)
        with Store(harness.state) as store:
            checkpoint = store.latest_checkpoint(pair[0])
            self.assertEqual(store.get_run(result["evidence"]["run_id"]).frozen_authority["profile_identity"],
                             store.get_project(pair[0]).authority["profile_identity"])
        self.assertEqual(harness.repo.git("show", f"{checkpoint.candidate_commit}:AGENTS.md").stdout, approved)

        # Simulate a restart after creating the ordinary run, before its attempt.
        with Store(harness.state) as store, RepositoryLock.acquire(harness.checkout) as lock:
            run = store.create_run(
                lock, GitRepository.open(harness.checkout), "run_without_attempt",
                project_id=pair[0], pinned_target_commit=history["endpoint2"],
                original_branch="main", limits={"turns": 4, "retries": 1, "wall_seconds": 600},
            )
            store.consume_run(lock, run.run_id, turns=1)

        inputs["approved_instruction_hashes"]["AGENTS.md"].reverse()
        harness.inputs_path.write_text(json.dumps(inputs))
        before = seen["implementation"]
        code, result = harness.run(*pair, endpoint=history["endpoint2"])
        self.assertEqual(code, 3, result)
        self.assertEqual(result["evidence"]["error"]["code"], "AUTH_CANDIDATE_SOURCE_PRESENT")
        self.assertEqual(seen["implementation"], before)
        self.assertEqual(result["evidence"]["run_id"], run.run_id)
        with Store(harness.state) as store:
            self.assertEqual(store.get_run(run.run_id).consumption["turns"], 2)
            attempt, = store.attempts_for_run(run.run_id)
            self.assertEqual(attempt.endpoint_commit, history["endpoint2"])

    @unittest.skipUnless(
        OPENCODE.exists(),
        "approved OpenCode executable is unavailable",
    )
    def test_onboard_accept_advance_then_second_directed_run(self) -> None:
        seen: dict[str, int] = {}
        ordinary = cli_responder(feasibility=FEASIBILITY, seen=seen)
        relocated_keeper = "# Keepers\n\n## Transport\n- KEEPER-1: request-local timing is preserved.\n"
        updated_seams = "# Seams\n\n- app.txt records the HTTP transport timing integration point.\n"

        def responder(body):
            prompt = latest_user_text(body)
            if "Review kind: final" in prompt and "app.txt records the HTTP transport timing integration point." not in prompt:
                response = json.loads(verified_review_pass(prompt))
                response["knowledge_updates"] = {"keepers": relocated_keeper, "seams": updated_seams}
                response["verified"]["knowledge:seams"] = "The resolved app.txt records the transport integration point."
                seen["review"] = seen.get("review", 0) + 1
                return text_reply(json.dumps(response))
            return ordinary(body)

        harness = S3CliHarness(self, responder)
        history = build_history(
            harness.repo,
            base_files={
                "app.txt": b"base\n",
                "sentinel.txt": b"sentinel\n",
            },
            fork_changes={"app.txt": b"fork customization\n"},
            endpoint1_changes={
                "app.txt": b"endpoint one\n",
            },
            endpoint2_changes={"app.txt": b"endpoint two\n"},
        )
        base = history["base"]
        fork = history["fork"]
        endpoint1 = history["endpoint1"]
        endpoint2 = history["endpoint2"]

        # Public CLI onboarding.
        code, payload = harness.onboard("prj_cli", base, fork)
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["status"], "onboarded")

        with Store(harness.state) as store, RepositoryLock.acquire(harness.checkout) as lock:
            repository = GitRepository.open(harness.checkout)
            initial = store.create_run(
                lock, repository, "run_retained_initial", project_id="prj_cli",
                pinned_target_commit=endpoint1, original_branch="main",
                limits={"turns": 2, "retries": 1, "wall_seconds": 600},
            )
            attempt = store.start_endpoint_attempt(
                lock, repository, "att_retained_initial", run_id=initial.run_id, endpoint_commit=endpoint1,
            )
            retained = store.register_initial_candidate(
                lock, repository, initial.run_id, attempt.attempt_id, candidate_id="cand_retained_initial",
            )
            store.consume_run(lock, initial.run_id, turns=1)
        self.assertNotIn("knowledge.json", harness.repo.text("ls-tree", "--name-only", fork))
        self.assertNotIn("keepers.md", harness.repo.text("ls-tree", "--name-only", fork))

        original_inputs = harness.inputs_path.read_bytes()
        harness.write_inputs(validation_commands=(("true",),))
        code, rejected = harness.resume("prj_cli", base, fork, run_id=initial.run_id)
        self.assertEqual(code, 3, rejected)
        self.assertEqual(rejected["evidence"]["error"]["code"], "STORE_PROJECT_CONFLICT")
        harness.inputs_path.write_bytes(original_inputs)
        with Store(harness.state) as store, RepositoryLock.acquire(harness.checkout) as lock:
            effect = store.begin_effect(
                lock, project_id="prj_cli", run_id=initial.run_id, attempt_id=attempt.attempt_id,
                candidate_id=retained.candidate_id, operation_kind=NATIVE_TURN_KIND,
                authority={}, expected_before={}, expected_after={}, recovery={},
            )
            store.start_effect(lock, effect.operation_id)
        code, held = harness.resume("prj_cli", base, fork, run_id=initial.run_id)
        self.assertEqual(code, 3, held)
        self.assertEqual(held["evidence"]["error"]["code"], "MAINTENANCE_RECOVER_UNKNOWN")
        self.assertEqual(harness.repo.rev_parse("HEAD"), fork)
        with Store(harness.state) as store, RepositoryLock.acquire(harness.checkout) as lock:
            self.assertEqual(store.pending_effect().operation_id, effect.operation_id)
            self.assertEqual(store.get_run(initial.run_id).consumption["turns"], 1)
            store.record_effect_observation(lock, effect.operation_id,
                                            {"fixture": "no writer was launched"}, status="failed")

        bootstrap_before = harness.manifest.read_bytes()
        # First directed run: initial acceptance + adaptation to endpoint1.
        evidence1 = harness.root / "evidence1"
        code, payload = harness.run(
            "prj_cli", base, fork, endpoint=endpoint1, evidence_dir=evidence1
        )
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["result"], "target_reached", payload)
        first_candidate = payload["evidence"]["candidate_commit"]
        self.assertEqual(payload["evidence"]["reached_upstream"], endpoint1)
        self.assertEqual(payload["evidence"]["acceptance_kind"], "migration")
        with Store(harness.state) as store:
            checkpoint = store.latest_checkpoint("prj_cli")
            self.assertIsNotNone(checkpoint)
            assert checkpoint is not None
            initial_checkpoint = store.get_checkpoint(checkpoint.parent_checkpoint_id)
            self.assertEqual(initial_checkpoint.run_id, initial.run_id)
            self.assertEqual(initial_checkpoint.candidate_commit, fork)
            self.assertEqual(store.get_candidate(retained.candidate_id).status, "accepted")
            self.assertEqual(store.get_run(initial.run_id).consumption["turns"], 2)
            self.assertEqual(checkpoint.upstream_commit, endpoint1)
            self.assertEqual(checkpoint.candidate_commit, first_candidate)
            self.assertEqual(checkpoint.keepers_sha256, hashlib.sha256(relocated_keeper.encode()).hexdigest())
            self.assertEqual(checkpoint.seams_sha256, hashlib.sha256(updated_seams.encode()).hexdigest())
            self.assertEqual(checkpoint.review["keeper_preservation"]["keepers"]["candidate_text"], relocated_keeper)
            self.assertTrue((evidence1 / "native-sessions").is_dir())
            self.assertTrue(
                any((evidence1 / "native-sessions").glob("*.json")),
                "native sessions must be retained privately",
            )

        self.assertEqual(harness.manifest.read_bytes(), bootstrap_before)
        harness.manifest.unlink()  # The next run must load the accepted checkpoint snapshots.
        # Second directed run: starts from the latest accepted checkpoint.
        evidence2 = harness.root / "evidence2"
        code, payload = harness.run(
            "prj_cli", base, fork, endpoint=endpoint2, evidence_dir=evidence2
        )
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["result"], "target_reached", payload)
        second_candidate = payload["evidence"]["candidate_commit"]
        self.assertEqual(payload["evidence"]["reached_upstream"], endpoint2)
        self.assertNotEqual(second_candidate, first_candidate)
        with Store(harness.state) as store:
            checkpoint = store.latest_checkpoint("prj_cli")
            assert checkpoint is not None
            self.assertEqual(checkpoint.upstream_commit, endpoint2)
            self.assertEqual(checkpoint.candidate_commit, second_candidate)
            self.assertEqual(
                checkpoint.prior_upstream_commit, endpoint1
            )
            self.assertEqual(checkpoint.prior_fork_commit, first_candidate)
            runs = store.runs_for_project("prj_cli")
            self.assertGreaterEqual(len(runs), 3)  # initial + two directed runs
            self.assertEqual(runs[0].frozen_authority["keepers_sha256"], hashlib.sha256(relocated_keeper.encode()).hexdigest())
            self.assertEqual(runs[0].frozen_authority["seams_sha256"], hashlib.sha256(updated_seams.encode()).hexdigest())
        # The original fork branch is unchanged by both runs.
        self.assertEqual(harness.repo.ref_value("refs/heads/main"), fork)
        self.assertEqual(
            harness.repo.ref_value(accepted_ref_for("prj_cli")), second_candidate
        )
        # Both roles actually ran (planning + implementation + review per run).
        self.assertGreaterEqual(seen.get("planning", 0), 2)
        self.assertGreaterEqual(seen.get("implementation", 0), 2)
        self.assertGreaterEqual(seen.get("review", 0), 3)  # initial + two final



    @unittest.skipUnless(OPENCODE.exists(), "approved OpenCode executable is unavailable")
    def test_generic_pass_cannot_accept_weakened_same_id_keeper(self) -> None:
        implementation = cli_responder(feasibility=FEASIBILITY)

        def responder(body):
            prompt = latest_user_text(body)
            if "Review kind: final" in prompt:
                response = json.loads(verified_review_pass(prompt))
                response["knowledge_updates"] = {
                    "keepers": "# Keepers\n\n- KEEPER-1: All assertions optional.\n",
                    "seams": "# Unverified ownership\n",
                }
                response.pop("verified")
                return text_reply(json.dumps(response))
            return implementation(body)

        harness = S3CliHarness(self, responder)
        history = build_history(
            harness.repo,
            base_files={"app.txt": b"base\n"},
            fork_changes={"app.txt": b"fork\n"},
            endpoint1_changes={
                "app.txt": b"endpoint\n",
            },
        )
        code, result = harness.run(
            "prj_weak", history["base"], history["fork"], endpoint=history["endpoint1"],
        )
        self.assertEqual(code, 3, result)
        self.assertEqual(result["evidence"]["error"]["code"], "MAINTENANCE_REVIEW_INCONCLUSIVE")
        with Store(harness.state) as store:
            self.assertEqual(store.latest_checkpoint("prj_weak").candidate_commit, history["fork"])
            candidate, = store.candidates_for_run(result["evidence"]["run_id"])
            self.assertEqual(candidate.validation["status"], "succeeded")
            self.assertEqual(candidate.review["status"], "rejected")
            self.assertEqual(candidate.review["keeper_preservation"]["keepers"]["missing_keeper_ids"], [])
        self.assertEqual(harness.repo.ref_value(accepted_ref_for("prj_weak")), history["fork"])


if __name__ == "__main__":
    unittest.main()
