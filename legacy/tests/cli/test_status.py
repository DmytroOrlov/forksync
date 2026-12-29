"""CLI status and onboarding surface (T018).

The CLI is a thin surface over the store and controller.  Status reports the
actionable state without database inspection, and outcomes are compact JSON
with stable exit codes distinguishing target reached, partial, failed and HOLD.
"""

from __future__ import annotations

import io
import json
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from pathlib import Path

from forksync import cli
from forksync.git_engine import GitRepository
from forksync.runtime.authority import NativeProfile
from forksync.store import FrozenAuthority, RepositoryLock, Store
from tests.support.git_fixture import build_merge_fixture


def _authority() -> FrozenAuthority:
    return FrozenAuthority(
        contract_sha256="a" * 64,
        keepers_sha256="b" * 64,
        seams_sha256="c" * 64,
        profile_identity={"name": "p", "provider": "p", "model": "m", "variant": "v"},
        constitution_version="2.0.0",
        validation_authority={"commands": [["python3", "-c", "pass"]]},
    )


def _run_cli(argv):
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        exit_code = cli.main(argv)
    return exit_code, json.loads(buffer.getvalue())


class CliStatusTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = build_merge_fixture()
        self.addCleanup(self.fixture.repository.close)
        self.checkout = self.fixture.repository.path
        self.store_path = self.fixture.repository.root / "cli-state.db"
        self.lock = RepositoryLock.acquire(self.checkout)
        self.addCleanup(self.lock.release)
        self.repository = GitRepository.open(self.checkout)
        self.store = Store(self.store_path)
        self.addCleanup(self.store.close)
        self.store.register_project(
            self.lock,
            "prj_cli",
            accepted_upstream_commit=self.fixture.base,
            accepted_fork_commit=self.fixture.fork,
            authority=_authority(),
        )

    def test_status_reports_project_without_checkpoint(self) -> None:
        exit_code, payload = _run_cli(
            [
                "status",
                "--project-id",
                "prj_cli",
                "--state",
                str(self.store_path),
                "--json",
            ]
        )
        self.assertEqual(exit_code, cli.EXIT_OK)
        self.assertEqual(payload["status"], "ok")
        evidence = payload["evidence"]
        self.assertEqual(evidence["project_id"], "prj_cli")
        self.assertIsNone(evidence["accepted_checkpoint"])
        self.assertIsNone(evidence["pending_effect"])
        self.assertIn("next_action", evidence)

    def test_status_defaults_to_the_current_checkout(self) -> None:
        subdir = self.checkout / "nested"
        subdir.mkdir()
        with chdir(subdir):
            code, current = _run_cli(["status", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(current["command"], "directed status")
        self.assertEqual(current["status"], "hold")
        self.assertIn("no directed batch", current["detail"])
        self.assertFalse((self.checkout / ".git" / "forksync-directed").exists())

    def test_status_rejects_ambiguous_store_selection(self) -> None:
        for flags in (["--project-id", "prj_cli", "--checkout", "."], ["--state", "db"], ["--limit", "2"]):
            with self.subTest(flags=flags), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                cli.main(["status", *flags])
            self.assertEqual(error.exception.code, 2)

    def test_status_reports_checkpoint_after_acceptance(self) -> None:
        run = self.store.create_run(
            self.lock,
            self.repository,
            "run_cli",
            project_id="prj_cli",
            pinned_target_commit=self.fixture.endpoint,
            limits={"wall_seconds": 600, "turns": 10},
            original_branch="main",
        )
        attempt = self.store.start_endpoint_attempt(
            self.lock,
            self.repository,
            "att_cli",
            run_id=run.run_id,
            endpoint_commit=self.fixture.endpoint,
        )
        candidate = self.store.register_initial_candidate(
            self.lock,
            self.repository,
            run.run_id,
            attempt.attempt_id,
            candidate_id="cand_cli",
        )
        self.store.record_validation_evidence(
            self.lock,
            candidate.candidate_id,
            {"candidate_commit": candidate.commit_id, "status": "succeeded"},
        )
        self.store.record_review_evidence(
            self.lock,
            candidate.candidate_id,
            {
                "candidate_commit": candidate.commit_id,
                "status": "accepted",
                "reviewer_session_id": "ses_r",
                "implementer_session_ids": ["ses_i"],
            },
        )
        self.store.promote_candidate(self.lock, self.repository, candidate.candidate_id)
        exit_code, payload = _run_cli(
            [
                "status",
                "--project-id",
                "prj_cli",
                "--state",
                str(self.store_path),
                "--json",
            ]
        )
        self.assertEqual(exit_code, cli.EXIT_OK)
        checkpoint = payload["evidence"]["accepted_checkpoint"]
        self.assertIsNotNone(checkpoint)
        self.assertEqual(checkpoint["acceptance_kind"], "initial")
        self.assertEqual(checkpoint["candidate_commit"], self.fixture.fork)

    def test_status_unknown_project_is_hold(self) -> None:
        exit_code, payload = _run_cli(
            [
                "status",
                "--project-id",
                "missing",
                "--state",
                str(self.store_path),
                "--json",
            ]
        )
        self.assertEqual(exit_code, cli.EXIT_HOLD)
        self.assertEqual(payload["status"], "hold")

    def test_exit_codes_distinguish_outcomes(self) -> None:
        self.assertEqual(cli._exit_code_for_result("target_reached"), cli.EXIT_OK)
        self.assertEqual(cli._exit_code_for_result("partial"), cli.EXIT_PARTIAL)
        self.assertEqual(cli._exit_code_for_result("failed"), cli.EXIT_FAILED)
        self.assertEqual(cli._exit_code_for_result("hold"), cli.EXIT_HOLD)


if __name__ == "__main__":
    unittest.main()
