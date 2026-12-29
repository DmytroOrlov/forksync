"""Controller validation and independent review (T016).

Validation runs only operator-approved argv against the exact candidate with a
real exit status and retained output, verifying the candidate workspace before
and after.  Review is fresh, advisory, strictly structured, and binds the exact
candidate commit AND tree.
"""

from __future__ import annotations

import unittest

from forksync import review as review_module
from forksync.candidate_validation import validate_candidate
from forksync.git_engine import GitRepository
from forksync.outcomes import Hold
from tests.support.git_fixture import build_merge_fixture

PASS_COMMANDS = (("python3", "-c", "pass"),)
FAIL_COMMANDS = (("python3", "-c", "import sys; sys.exit(3)"),)


class CandidateValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = build_merge_fixture()
        self.addCleanup(self.fixture.repository.close)
        self.repository = GitRepository.open(self.fixture.repository.path)

    def test_validation_binds_exact_candidate_and_passes(self) -> None:
        result = validate_candidate(
            self.repository,
            candidate_commit=self.fixture.fork,
            commands=PASS_COMMANDS,
        )
        self.assertEqual(result["status"], "succeeded")
        self.assertEqual(result["candidate_commit"], self.fixture.fork)
        self.assertEqual(result["results"][0]["exit_code"], 0)

    def test_validation_reports_real_failure_exit_status(self) -> None:
        result = validate_candidate(
            self.repository,
            candidate_commit=self.fixture.fork,
            commands=FAIL_COMMANDS,
        )
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["results"][0]["exit_code"], 3)

    def test_wall_deadline_stops_validation_before_next_command(self) -> None:
        import time

        started = time.monotonic()
        result = validate_candidate(
            self.repository,
            candidate_commit=self.fixture.fork,
            commands=(("sleep", "3"), ("true",)),
            timeout_seconds=0.15,
        )
        self.assertLess(time.monotonic() - started, 2)
        self.assertEqual(result["status"], "failed")
        check, = result["results"]
        self.assertEqual(check["argv"], ["sleep", "3"])
        self.assertTrue(check["timed_out"])
        self.assertFalse(check["writer_quiescence_verified"])
        self.assertTrue(self.repository.observe().clean)

    def test_validation_rejects_dirty_workspace(self) -> None:
        self.fixture.repository.write("conflict.txt", b"dirty\n")
        with self.assertRaises(Hold) as raised:
            validate_candidate(
                self.repository,
                candidate_commit=self.fixture.fork,
                commands=PASS_COMMANDS,
            )
        self.assertEqual(raised.exception.code, "VALIDATION_WORKSPACE_UNVERIFIED")

    def test_validation_rejects_wrong_candidate(self) -> None:
        # The workspace is at the fork, not the endpoint; validation fails closed.
        with self.assertRaises(Hold) as raised:
            validate_candidate(
                self.repository,
                candidate_commit=self.fixture.endpoint,
                commands=PASS_COMMANDS,
            )
        self.assertEqual(raised.exception.code, "VALIDATION_WORKSPACE_UNVERIFIED")

    def test_empty_authority_is_hold(self) -> None:
        with self.assertRaises(Hold) as raised:
            validate_candidate(
                self.repository,
                candidate_commit=self.fixture.fork,
                commands=(),
            )
        self.assertEqual(raised.exception.code, "VALIDATION_AUTHORITY_EMPTY")

    def test_validation_rejects_independent_checkout_argument(self) -> None:
        # Reproduced authority defect: validation no longer accepts an
        # independent checkout that could differ from the repository.
        from pathlib import Path

        with self.assertRaises(TypeError):
            validate_candidate(  # type: ignore[call-arg]
                self.repository,
                candidate_commit=self.fixture.fork,
                commands=PASS_COMMANDS,
                checkout=Path("/tmp"),
            )

    def test_validation_runs_only_in_repository_checkout(self) -> None:
        # The approved command's cwd is the repository checkout, so its marker
        # lands there; validation then fails closed because the workspace is no
        # longer the exact clean candidate.
        command = (
            "python3",
            "-c",
            "import pathlib; pathlib.Path('cwd-marker.txt').write_text('ok')",
        )
        with self.assertRaises(Hold) as raised:
            validate_candidate(
                self.repository,
                candidate_commit=self.fixture.fork,
                commands=(command,),
            )
        self.assertEqual(raised.exception.code, "VALIDATION_WORKSPACE_UNVERIFIED")
        self.assertTrue(
            (self.fixture.repository.path / "cwd-marker.txt").exists()
        )


class ReviewParsingTests(unittest.TestCase):
    COMMIT = "a" * 40
    TREE = "b" * 40

    def _response(self, verdict, findings=None, limitations=None):
        import json

        return json.dumps(
            {
                "schema_version": "1.0",
                "verdict": verdict,
                "findings": findings or [],
                "limitations": limitations or [],
                "reviewed_candidate_commit": self.COMMIT,
                "reviewed_candidate_tree": self.TREE,
            }
        )

    def test_pass_response_accepted(self) -> None:
        parsed = review_module.parse_review_response(
            self._response("pass"),
            candidate_commit=self.COMMIT,
            candidate_tree=self.TREE,
        )
        self.assertEqual(parsed["verdict"], "pass")
        self.assertEqual(review_module.review_status("pass"), "accepted")

    def test_findings_response_not_accepted(self) -> None:
        parsed = review_module.parse_review_response(
            self._response(
                "findings",
                findings=[
                    {
                        "obligation": "KEEPER-1",
                        "location": "src/a.ts",
                        "evidence": ["timing owner removed"],
                        "impact": "keeper weakened",
                        "closure_criterion": "restore timing",
                    }
                ],
            ),
            candidate_commit=self.COMMIT,
            candidate_tree=self.TREE,
        )
        self.assertEqual(parsed["verdict"], "findings")
        self.assertEqual(review_module.review_status("findings"), "rejected")

    def test_stale_commit_identity_is_inconclusive(self) -> None:
        # A review of a different commit cannot be reused for this candidate.
        parsed = review_module.parse_review_response(
            self._response("pass"),
            candidate_commit="c" * 40,  # different commit
            candidate_tree=self.TREE,
        )
        self.assertEqual(parsed["verdict"], "inconclusive")

    def test_stale_tree_identity_is_inconclusive(self) -> None:
        parsed = review_module.parse_review_response(
            self._response("pass"),
            candidate_commit=self.COMMIT,
            candidate_tree="d" * 40,  # different tree
        )
        self.assertEqual(parsed["verdict"], "inconclusive")

    def test_contradictory_pass_is_inconclusive(self) -> None:
        parsed = review_module.parse_review_response(
            self._response(
                "pass",
                findings=[
                    {
                        "obligation": "K",
                        "location": "L",
                        "evidence": ["e"],
                        "impact": "i",
                        "closure_criterion": "c",
                    }
                ],
            ),
            candidate_commit=self.COMMIT,
            candidate_tree=self.TREE,
        )
        self.assertEqual(parsed["verdict"], "inconclusive")

    def test_malformed_response_is_inconclusive(self) -> None:
        parsed = review_module.parse_review_response(
            "I think it looks fine, pass.",
            candidate_commit=self.COMMIT,
            candidate_tree=self.TREE,
        )
        self.assertEqual(parsed["verdict"], "inconclusive")

    def test_review_evidence_binds_candidate_and_sessions(self) -> None:
        parsed = review_module.parse_review_response(
            self._response("pass"),
            candidate_commit=self.COMMIT,
            candidate_tree=self.TREE,
        )
        evidence = review_module.build_review_evidence(
            parsed,
            candidate_commit=self.COMMIT,
            candidate_tree=self.TREE,
            reviewer_session_id="ses_reviewer",
            implementer_session_ids=["ses_impl"],
            validation={"status": "succeeded"},
        )
        self.assertEqual(evidence["candidate_commit"], self.COMMIT)
        self.assertEqual(evidence["candidate_tree"], self.TREE)
        self.assertEqual(evidence["status"], "accepted")
        self.assertEqual(evidence["reviewer_session_id"], "ses_reviewer")
        self.assertEqual(evidence["implementer_session_ids"], ["ses_impl"])


if __name__ == "__main__":
    unittest.main()
