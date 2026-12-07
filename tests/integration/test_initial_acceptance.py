"""Initial checkpoint acceptance of an imported fork (T013/T016).

The initial subject is the exact imported fork commit F0, accepted in place
through the same candidate record, frozen authority, evidence binding and
accepted-ref CAS mechanism used for ordinary migration candidates.  No new
commit is manufactured and F0 is not required to carry the migration
candidate's sole-endpoint-parent topology.
"""

from __future__ import annotations

import sqlite3
import unittest

from forksync.outcomes import Hold, SecurityViolation
from forksync.store import (
    FrozenAuthority,
    _PREVIOUS_SCHEMA_OBJECTS,
    RepositoryLock,
    Store,
    accepted_ref_for,
)
from forksync.git_engine import GitRepository
from tests.support.git_fixture import build_merge_fixture


def _authority() -> FrozenAuthority:
    return FrozenAuthority(
        contract_sha256="a" * 64,
        keepers_sha256="b" * 64,
        seams_sha256="c" * 64,
        profile_identity={
            "name": "fixture-profile",
            "provider": "fixture",
            "model": "fixture-model",
            "variant": "fixture-variant",
        },
        constitution_version="2.0.0",
        validation_authority={"commands": [["python3", "-c", "pass"]]},
    )


class InitialAcceptanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = build_merge_fixture()
        self.addCleanup(self.fixture.repository.close)
        self.store_path = self.fixture.repository.root / "initial-state.db"
        self.lock = RepositoryLock.acquire(self.fixture.repository.path)
        self.addCleanup(self.lock.release)
        self.repository = GitRepository.open(self.fixture.repository.path)
        self.store = Store(self.store_path)
        self.addCleanup(self.store.close)
        self.project = self.store.register_project(
            self.lock,
            "prj_initial",
            accepted_upstream_commit=self.fixture.base,
            accepted_fork_commit=self.fixture.fork,
            authority=_authority(),
        )

    def _run_and_attempt(self):
        run = self.store.create_run(
            self.lock,
            self.repository,
            "run_initial",
            project_id=self.project.project_id,
            pinned_target_commit=self.fixture.endpoint,
            limits={"wall_seconds": 600, "turns": 10},
            original_branch="main",
        )
        attempt = self.store.start_endpoint_attempt(
            self.lock,
            self.repository,
            "att_initial",
            run_id=run.run_id,
            endpoint_commit=self.fixture.endpoint,
        )
        return run, attempt

    def _evidence(self, candidate):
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
                "reviewer_session_id": "ses_reviewer",
                "implementer_session_ids": ["ses_implementer"],
            },
        )

    def test_initial_acceptance_binds_exact_imported_fork(self) -> None:
        run, attempt = self._run_and_attempt()
        candidate = self.store.register_initial_candidate(
            self.lock,
            self.repository,
            run.run_id,
            attempt.attempt_id,
            candidate_id="cand_initial",
        )
        # The candidate is the exact imported fork commit and its own tree.
        self.assertEqual(candidate.commit_id, self.fixture.fork)
        self.assertEqual(candidate.tree_id, self.repository.tree_of(self.fixture.fork))
        self.assertEqual(candidate.fork_commit, self.fixture.fork)
        self.assertEqual(candidate.upstream_commit, self.fixture.base)
        # The imported fork keeps its own Git parent, not the endpoint.
        details = self.repository.commit_details(candidate.commit_id)
        self.assertEqual(candidate.parent_commit, details.parents[0])
        self.assertNotEqual(details.parents, (self.fixture.endpoint,))

        self._evidence(candidate)
        result = self.store.promote_candidate(
            self.lock, self.repository, candidate.candidate_id
        )
        checkpoint = result.checkpoint
        self.assertEqual(checkpoint.acceptance_kind, "initial")
        self.assertIsNone(checkpoint.parent_checkpoint_id)
        # The initial checkpoint keeps the registered upstream; it does not
        # advance to the selected endpoint.
        self.assertEqual(checkpoint.upstream_commit, self.fixture.base)
        self.assertEqual(checkpoint.fork_commit, self.fixture.fork)
        self.assertEqual(checkpoint.candidate_commit, self.fixture.fork)
        self.assertEqual(checkpoint.prior_upstream_commit, self.fixture.base)
        self.assertEqual(checkpoint.prior_fork_commit, self.fixture.fork)
        self.assertEqual(
            self.repository.ref_value(accepted_ref_for("prj_initial")),
            self.fixture.fork,
        )
        # The original fork branch is untouched.
        self.assertEqual(
            self.repository.ref_value("refs/heads/main"), self.fixture.fork
        )

    def test_retry_preserves_rejected_initial_evidence_across_store_upgrade(self) -> None:
        run, attempt = self._run_and_attempt()
        first = self.store.register_initial_candidate(
            self.lock, self.repository, run.run_id, attempt.attempt_id, candidate_id="cand_rejected",
        )
        evidence = {"candidate_commit": first.commit_id, "status": "failed"}
        self.store.record_validation_evidence(self.lock, first.candidate_id, evidence)

        # Recreate the prior S3 candidate uniqueness constraint around the
        # retained record before reopening the database with the new Store.
        path = self.store.path
        self.store.close()
        with sqlite3.connect(path) as connection:
            connection.executescript(
                "PRAGMA legacy_alter_table = ON; ALTER TABLE candidate RENAME TO candidate_test; "
                + _PREVIOUS_SCHEMA_OBJECTS["table", "candidate"] + "; "
                "INSERT INTO candidate SELECT * FROM candidate_test; DROP TABLE candidate_test; "
                + _PREVIOUS_SCHEMA_OBJECTS["index", "candidate_attempt_idx"] + "; "
                "UPDATE store_schema SET version = 1; PRAGMA user_version = 1;"
            )
        with Store(path) as reopened:
            self.assertEqual(reopened.get_candidate(first.candidate_id).validation, evidence)
            retry = reopened.register_initial_candidate(
                self.lock, self.repository, run.run_id, attempt.attempt_id, candidate_id="cand_retry",
            )
            self.assertEqual(retry.commit_id, first.commit_id)
            self.assertEqual(retry.tree_id, first.tree_id)
            self.assertEqual(reopened.get_candidate(first.candidate_id).status, "rejected")
            self.assertEqual(reopened.get_candidate(first.candidate_id).validation, evidence)
            self.assertFalse(retry.validation)

    def test_initial_acceptance_requires_clean_checkout_at_fork(self) -> None:
        run, attempt = self._run_and_attempt()
        # Move the workspace off the accepted fork; initial acceptance fails closed.
        self.fixture.repository.write("conflict.txt", b"dirty workspace\n")
        with self.assertRaises(Hold) as raised:
            self.store.register_initial_candidate(
                self.lock,
                self.repository,
                run.run_id,
                attempt.attempt_id,
                candidate_id="cand_initial",
            )
        self.assertEqual(raised.exception.code, "STORE_INITIAL_WORKSPACE_UNVERIFIED")

    def test_initial_acceptance_rejects_supplied_hash_without_evidence(self) -> None:
        run, attempt = self._run_and_attempt()
        candidate = self.store.register_initial_candidate(
            self.lock,
            self.repository,
            run.run_id,
            attempt.attempt_id,
            candidate_id="cand_initial",
        )
        # A registered candidate with no validation/review evidence cannot be
        # promoted: a supplied hash or ref alone is not acceptance.
        with self.assertRaises(Hold) as raised:
            self.store.promote_candidate(
                self.lock, self.repository, candidate.candidate_id
            )
        self.assertIn("validation_evidence_missing", raised.exception.message)
        self.assertIn("review_evidence_missing", raised.exception.message)

    def test_initial_acceptance_rejects_weakened_authority(self) -> None:
        run, attempt = self._run_and_attempt()
        candidate = self.store.register_initial_candidate(
            self.lock,
            self.repository,
            run.run_id,
            attempt.attempt_id,
            candidate_id="cand_initial",
        )
        self._evidence(candidate)
        # A project whose frozen authority changed after registration cannot
        # promote the initial subject under the new authority.
        weakened = FrozenAuthority(
            contract_sha256="d" * 64,
            keepers_sha256="b" * 64,
            seams_sha256="c" * 64,
            profile_identity=dict(_authority().profile_identity),
            constitution_version="2.0.0",
            validation_authority={"commands": [["python3", "-c", "pass"]]},
        )
        self.store._connection.execute(
            "UPDATE project SET authority_json = ? WHERE project_id = ?",
            (__import__("json").dumps(weakened.as_dict(), sort_keys=True), "prj_initial"),
        )
        with self.assertRaises(Hold) as raised:
            self.store.promote_candidate(
                self.lock, self.repository, candidate.candidate_id
            )
        self.assertIn("frozen_authority_changed", raised.exception.message)

    def test_second_initial_acceptance_is_blocked(self) -> None:
        run, attempt = self._run_and_attempt()
        candidate = self.store.register_initial_candidate(
            self.lock,
            self.repository,
            run.run_id,
            attempt.attempt_id,
            candidate_id="cand_initial",
        )
        self._evidence(candidate)
        self.store.promote_candidate(
            self.lock, self.repository, candidate.candidate_id
        )
        # A second initial acceptance for the same project is blocked.
        run2 = self.store.create_run(
            self.lock,
            self.repository,
            "run_initial_2",
            project_id=self.project.project_id,
            pinned_target_commit=self.fixture.endpoint,
            limits={"wall_seconds": 600, "turns": 10},
            original_branch="main",
        )
        attempt2 = self.store.start_endpoint_attempt(
            self.lock,
            self.repository,
            "att_initial_2",
            run_id=run2.run_id,
            endpoint_commit=self.fixture.endpoint,
        )
        with self.assertRaises(Hold) as raised:
            self.store.register_initial_candidate(
                self.lock,
                self.repository,
                run2.run_id,
                attempt2.attempt_id,
                candidate_id="cand_initial_2",
            )
        self.assertEqual(raised.exception.code, "STORE_INITIAL_ALREADY_ACCEPTED")


if __name__ == "__main__":
    unittest.main()
