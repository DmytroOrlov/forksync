"""Connected product scenario B: assignments, feedback, slice review, repair.

Multiple coherent assignments run in one implementation session; a real
closure-check failure is returned to that session; a bounded evidence/check
request is resolved in the same session; the applicable slice review runs; and
an actionable final-review finding drives a repeated repair with a fresh
candidate and fresh evidence.
"""

from __future__ import annotations

import json
import unittest

from forksync.store import Store
from tests.runtime.test_role_authority import (
    latest_user_text,
    tool_results_after_user,
    OPENCODE,
)
from tests.support.s3_cli import S3CliHarness, build_history, verified_review_pass
from tests.support.runtime_fixture import ToolCall, text_reply, tool_reply

CMD_A = (
    "python3",
    "-c",
    "import pathlib,sys; p=pathlib.Path('a.txt'); "
    "ok=p.exists() and b'<<<<<<<' not in p.read_bytes() "
    "and 'a-wrong' not in p.read_text(); sys.exit(0 if ok else 1)",
)
CMD_B = (
    "python3",
    "-c",
    "import pathlib,sys; p=pathlib.Path('b.txt'); "
    "ok=p.exists() and b'<<<<<<<' not in p.read_bytes() "
    "and 'b-wrong' not in p.read_text(); sys.exit(0 if ok else 1)",
)

FEASIBILITY = json.dumps(
    {
        "schema_version": "1.0",
        "verdict": "feasible",
        "rationale": "Two independent files must be adapted at this endpoint.",
        "assignments": [
            {
                "title": "Resolve a.txt",
                "edit_paths": ["a.txt"],
                "acceptance_criteria": "a.txt is resolved.",
                "closure_checks": [" ".join(CMD_A)],
            },
            {
                "title": "Resolve b.txt",
                "edit_paths": ["b.txt"],
                "acceptance_criteria": "b.txt is resolved.",
                "closure_checks": [" ".join(CMD_B)],
            },
        ],
        "hold": None,
    }
)



def _findings_response(text: str) -> str:
    import re

    commit = re.search(r"Candidate commit: ([0-9a-f]+)", text)
    tree = re.search(r"Candidate tree: ([0-9a-f]+)", text)
    return json.dumps(
        {
            "schema_version": "1.0",
            "verdict": "findings",
            "findings": [
                {
                    "obligation": "KEEPER-1",
                    "location": "a.txt",
                    "evidence": ["the timing note is missing"],
                    "impact": "keeper context is incomplete",
                    "closure_criterion": (
                        "restore the timing note" if "repaired once" not in text
                        else "add the timing boundary observation"
                    ),
                }
            ],
            "limitations": [],
            "reviewed_candidate_commit": commit.group(1) if commit else "",
            "reviewed_candidate_tree": tree.group(1) if tree else "",
        }
    )


def build_responder(seen: dict[str, int], state: dict[str, int]):
    def responder(body):
        text = latest_user_text(body)
        results = tool_results_after_user(body)
        if "read-only planning role" in text:
            seen["planning"] = seen.get("planning", 0) + 1
            return text_reply(FEASIBILITY)
        if "Independently review" in text:
            if "Review kind: slice" in text:
                seen["slice_review"] = seen.get("slice_review", 0) + 1
                return text_reply(verified_review_pass(text))
            if "initial acceptance review" in text:
                seen["initial_review"] = seen.get("initial_review", 0) + 1
                return text_reply(verified_review_pass(text))
            state["final_review"] = state.get("final_review", 0) + 1
            seen["final_review"] = seen.get("final_review", 0) + 1
            if state["final_review"] <= 2:
                return text_reply(_findings_response(text))
            return text_reply(verified_review_pass(text))
        if "The controller resolved your bounded request" in text:
            seen["request_followup"] = seen.get("request_followup", 0) + 1
            if not results:
                return tool_reply(
                    ToolCall(
                        id="write_b_request",
                        name="write",
                        arguments={"path": "b.txt", "content": "b-resolved\n# request\n"},
                    )
                )
            return text_reply("done")
        if "The controller ran the approved checks" in text:
            seen["closure_feedback"] = seen.get("closure_feedback", 0) + 1
            if not results:
                if seen["closure_feedback"] == 1:
                    return tool_reply(
                        ToolCall(
                            id="write_a_closure",
                            name="write",
                            arguments={"path": "a.txt", "content": "a-resolved\n"},
                        )
                    )
                content = "a-resolved\n# repaired once\n"
                if state["final_review"] == 2:
                    content += "# timing boundary verified\n"
                return tool_reply(
                    ToolCall(
                        id=f"write_a_repair_{state['final_review']}",
                        name="write", arguments={"path": "a.txt", "content": content},
                    )
                )
            return text_reply("done")
        if "Implement this ForkSync assignment" in text:
            seen["implementation"] = seen.get("implementation", 0) + 1
            if not results:
                # First call of one implementation turn: perform its edit.
                state["impl_turn"] = state.get("impl_turn", 0) + 1
                turn = state["impl_turn"]
                if turn == 1:
                    return tool_reply(
                        ToolCall(
                            id="write_a_wrong",
                            name="write",
                            arguments={"path": "a.txt", "content": "a-wrong\n"},
                        )
                    )
                if turn == 2:
                    return tool_reply(
                        ToolCall(
                            id="write_b",
                            name="write",
                            arguments={"path": "b.txt", "content": "b-resolved\n"},
                        )
                    )
                return tool_reply(
                    ToolCall(
                        id="write_extra",
                        name="write",
                        arguments={"path": "a.txt", "content": "a-resolved\n"},
                    )
                )
            # Tool-result callback for the current turn: final text.
            if state.get("impl_turn") == 2:
                return text_reply(
                    json.dumps(
                        {
                            "forksync_request": {
                                "evidence_requests": [
                                    {"kind": "read_source", "path": "a.txt"}
                                ],
                                "check_requests": [
                                    {"kind": "approved_check", "index": 0}
                                ],
                                "note": "need the resolved a.txt",
                            }
                        }
                    )
                )
            return text_reply("done")
        return text_reply("ok")

    return responder


class AssignmentRepairScenarioTests(unittest.TestCase):
    maxDiff = None

    @unittest.skipUnless(OPENCODE.exists(), "approved OpenCode executable is unavailable")
    def test_multiple_assignments_feedback_request_slice_and_repair(self) -> None:
        seen: dict[str, int] = {}
        state: dict[str, int] = {}
        harness = S3CliHarness(self, build_responder(seen, state))
        harness.write_inputs(validation_commands=(CMD_A, CMD_B))
        history = build_history(
            harness.repo,
            base_files={
                "a.txt": b"a0\n",
                "b.txt": b"b0\n",
                "sentinel.txt": b"sentinel\n",
            },
            fork_changes={"a.txt": b"a-fork\n", "b.txt": b"b-fork\n"},
            endpoint1_changes={"a.txt": b"a-endpoint\n", "b.txt": b"b-endpoint\n"},
        )
        code, payload = harness.run(
            "prj_repair",
            history["base"],
            history["fork"],
            endpoint=history["endpoint1"],
            slice_review=True,
            limits={"turns": 11, "retries": 2},
        )
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["result"], "target_reached", payload)

        # Real closure-check failure and feedback returned to the session.
        self.assertGreaterEqual(seen.get("closure_feedback", 0), 1)
        # Bounded evidence/check request resolved in the same session.
        self.assertGreaterEqual(seen.get("request_followup", 0), 1)
        # Applicable slice review ran.
        self.assertGreaterEqual(seen.get("slice_review", 0), 1)
        # Both repairs consume a turn and lead to fresh candidate evidence.
        self.assertEqual(seen.get("final_review", 0), 3)

        with Store(harness.state) as store:
            runs = store.runs_for_project("prj_repair")
            maintenance_run = runs[0]  # latest directed run
            attempts = store.attempts_for_run(maintenance_run.run_id)
            self.assertEqual(len(attempts), 1)
            attempt = attempts[0]
            candidates = store.candidates_for_run(maintenance_run.run_id)
            self.assertEqual(len(candidates), 3)
            self.assertEqual(len({item.commit_id for item in candidates}), 3)
            self.assertEqual([item.status for item in candidates], ["superseded", "superseded", "accepted"])
            self.assertEqual([item.review["status"] for item in candidates], ["rejected", "rejected", "accepted"])
            for candidate in candidates:
                self.assertEqual(candidate.validation["candidate_commit"], candidate.commit_id)
                self.assertEqual(candidate.review["candidate_tree"], candidate.tree_id)
            self.assertEqual(maintenance_run.consumption["turns"], 11)
            self.assertEqual(maintenance_run.consumption["retries"], 2)
            # Assignment identities are unique and the repair is durable.
            assignment_ids = [
                record["assignment_id"]
                for record in store.assignments_for_attempt(attempt.attempt_id)
            ]
            self.assertEqual(len(assignment_ids), len(set(assignment_ids)))
            self.assertEqual(sum(".repair." in identifier for identifier in assignment_ids), 2)
            # The finding raised by the first review is closed by the fresh review.
            findings = [
                finding
                for finding in store.findings_for_run(maintenance_run.run_id)
                if finding["kind"] == "review_finding"
            ]
            self.assertEqual(len(findings), 2)
            for finding in findings:
                self.assertEqual(finding["status"], "closed")
                original = finding["evidence"]["finding"]
                closure = finding["evidence"]["closure"]
                self.assertIn(original["closure_criterion"], closure["verification"])
                self.assertNotEqual(finding["evidence"]["candidate_commit"], closure["candidate_commit"])
                self.assertEqual(closure["candidate_commit"], candidates[-1].commit_id)
            self.assertTrue(any(
                item["meaningful"] and item["note"].startswith("passed approved check")
                for item in store.progress_for_attempt(attempt.attempt_id)
            ))
        # One implementation session served all assignments and the repair.
        sessions = payload["evidence"]["sessions"]
        implementation_sessions = [
            key for key in sessions if key.startswith("implementation")
        ]
        self.assertEqual(len(implementation_sessions), 1)
        self.assertEqual(harness.repo.ref_value("refs/heads/main"), history["fork"])


if __name__ == "__main__":
    unittest.main()
