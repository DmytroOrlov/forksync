"""M2 Git gate: exact drafts, provisional work, retention and promotion."""

from __future__ import annotations

import os
import unittest

from forksync.outcomes import Hold, SecurityViolation
from forksync.store import QuiescenceEvidence, RepositoryLock
from tests.support.git_fixture import PATHSPEC_DECOY, PATHSPEC_PATH
from tests.support.m2_harness import M2Harness


SENTINEL = b"unrelated sentinel\n"


class M2GitTests(unittest.TestCase):
    def test_clean_and_conflicted_drafts_retention_and_lock_alias(self) -> None:
        harness = M2Harness(self, prefix="m2-git-draft")
        conflicted = harness.prepare_draft()
        self.assertFalse(conflicted.draft.clean)
        self.assertEqual(len(conflicted.draft.stages), 13)
        self.assertEqual(len(conflicted.draft.conflicted_paths), 5)
        self.assertEqual(
            harness.repository.commit_details(conflicted.initial_commit).parents,
            (harness.fixture.endpoint,),
        )
        self.assertEqual(
            harness.repository.commit_details(conflicted.initial_commit).tree,
            conflicted.draft.result_tree,
        )
        self.assertEqual(
            len(harness.store.open_obligations(harness.attempt.attempt_id)), 5
        )
        conflict_entry = next(
            entry
            for entry in harness.repository.tree_entries(conflicted.initial_commit)
            if entry.path == b"conflict.txt"
        )
        conflict_bytes = harness.repository.read_blob(conflict_entry.object_id)
        self.assertIn(b"<<<<<<<", conflict_bytes)
        self.assertIn(b">>>>>>>", conflict_bytes)
        self.assertEqual(
            harness.store.get_attempt(harness.attempt.attempt_id).status,
            "drafted",
        )
        self.assertIsNone(harness.store.latest_checkpoint("prj_m2"))
        for ref in conflicted.retention:
            self.assertIsNotNone(ref.ref)
            self.assertTrue(ref.ref.startswith("refs/forksync/retained/"))
            self.assertEqual(harness.repository.ref_value(ref.ref), ref.object_id)

        alias = harness.fixture.repository.root / "repository-alias"
        alias.symlink_to(harness.fixture.repository.path)
        with self.assertRaises(Hold) as raised:
            RepositoryLock.acquire(alias)
        self.assertEqual(raised.exception.code, "LOCK_HELD")

        clean_attempt = harness.store.start_endpoint_attempt(
            harness.lock,
            harness.repository,
            "att_clean_m2",
            run_id=harness.run.run_id,
            endpoint_commit=harness.fixture.endpoint_clean,
        )
        clean = harness.store.prepare_draft(
            harness.lock, harness.repository, clean_attempt.attempt_id
        )
        self.assertTrue(clean.draft.clean)
        self.assertEqual(clean.draft.exit_code, 0)
        self.assertEqual(clean.draft.stages, ())
        self.assertEqual(clean.draft.messages, ())
        self.assertEqual(
            harness.repository.ref_value("refs/heads/main"),
            harness.fixture.fork,
        )
        self.assertEqual(
            harness.repository.commit_details(clean.initial_commit).parents,
            (harness.fixture.endpoint_clean,),
        )

    def test_provisional_changes_candidate_evidence_and_accepted_ref_cas(self) -> None:
        harness = M2Harness(self, prefix="m2-git-promote")
        draft = harness.prepare_draft()
        activation = harness.activate()
        self.assertEqual(
            activation.expected_after["head"],
            draft.initial_commit,
        )
        harness.store.record_assignment(
            harness.lock,
            "asn_m2",
            attempt_id=harness.attempt.attempt_id,
            scope_paths=(
                b"conflict.txt",
                b"added.txt",
                b"clean.txt",
                b"clean-renamed.txt",
                b"gone.txt",
            ),
        )
        harness.fixture.repository.write("conflict.txt", b"resolved conflict\n")
        harness.fixture.repository.write("added.txt", b"added during assignment\n")
        os.rename(
            harness.fixture.repository.path / "clean.txt",
            harness.fixture.repository.path / "clean-renamed.txt",
        )
        harness.fixture.repository.remove("gone.txt")
        saved = harness.save("asn_m2")
        self.assertEqual(saved.anchor.parent_commit, draft.initial_commit)
        self.assertIn(b"added.txt", saved.anchor.changed_paths)
        self.assertIn(b"clean.txt", saved.anchor.changed_paths)
        self.assertIn(b"clean-renamed.txt", saved.anchor.changed_paths)
        self.assertIn(b"gone.txt", saved.anchor.changed_paths)
        provisional_changes = harness.repository.changed_paths(
            draft.initial_commit, saved.anchor.commit_id
        )
        self.assertTrue(
            any(change.kind == "renamed" for change in provisional_changes)
        )
        self.assertTrue(
            any(change.kind == "added" for change in provisional_changes)
        )
        self.assertTrue(
            any(change.kind == "deleted" for change in provisional_changes)
        )

        candidate = harness.candidate("cand_m2")
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, candidate.candidate_id
        )
        details = harness.repository.commit_details(candidate.commit_id)
        self.assertEqual(details.parents, (harness.fixture.endpoint,))
        self.assertFalse(
            harness.repository.is_ancestor(
                saved.anchor.commit_id, candidate.commit_id
            )
        )
        with self.assertRaises(Hold) as raised:
            harness.store.promote_candidate(
                harness.lock,
                harness.repository,
                candidate.candidate_id,
            )
        self.assertEqual(raised.exception.code, "PROMOTION_BLOCKED")
        self.assertIn("open_conflict_obligations", raised.exception.message)

        harness.resolve_all_obligations()
        with self.assertRaises(Hold) as raised:
            harness.store.promote_candidate(
                harness.lock,
                harness.repository,
                candidate.candidate_id,
            )
        self.assertIn("validation_evidence_missing", raised.exception.message)
        self.assertIn("review_evidence_missing", raised.exception.message)

        with self.assertRaises(SecurityViolation) as raised:
            harness.store.record_validation_evidence(
                harness.lock,
                candidate.candidate_id,
                {
                    "candidate_commit": harness.fixture.endpoint,
                    "status": "succeeded",
                },
            )
        self.assertEqual(
            raised.exception.code, "STORE_VALIDATION_CANDIDATE_MISMATCH"
        )

        harness.store.record_assignment(
            harness.lock,
            "asn_extra",
            attempt_id=harness.attempt.attempt_id,
            scope_paths=(b"extra.txt",),
        )
        harness.fixture.repository.write("extra.txt", b"later exact candidate\n")
        harness.save("asn_extra")
        replacement = harness.candidate("cand_m2_replacement")
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, replacement.candidate_id
        )
        self.assertNotEqual(candidate.commit_id, replacement.commit_id)
        with self.assertRaises(SecurityViolation) as raised:
            harness.store.record_validation_evidence(
                harness.lock,
                replacement.candidate_id,
                {
                    "candidate_commit": candidate.commit_id,
                    "status": "succeeded",
                },
            )
        self.assertEqual(
            raised.exception.code, "STORE_VALIDATION_CANDIDATE_MISMATCH"
        )
        with self.assertRaises(Hold) as raised:
            harness.store.promote_candidate(
                harness.lock,
                harness.repository,
                replacement.candidate_id,
            )
        self.assertIn("validation_evidence_missing", raised.exception.message)
        self.assertIn("review_evidence_missing", raised.exception.message)

        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, replacement.candidate_id
        )
        workspace = harness.repository.observe()
        self.assertEqual(workspace.head, replacement.commit_id)
        self.assertEqual(workspace.tree, replacement.tree_id)
        self.assertTrue(workspace.clean)
        harness.accept_evidence(replacement)
        with self.assertRaises(Hold) as raised:
            harness.candidate("cand_after_validation")
        self.assertEqual(
            raised.exception.code, "STORE_CANDIDATE_EVIDENCE_STALE"
        )
        result = harness.store.promote_candidate(
            harness.lock,
            harness.repository,
            replacement.candidate_id,
        )
        self.assertEqual(result.observed_ref_commit, replacement.commit_id)
        self.assertEqual(result.checkpoint.candidate_commit, replacement.commit_id)
        self.assertEqual(result.checkpoint.candidate_tree, replacement.tree_id)
        self.assertEqual(result.checkpoint.parent_checkpoint_id, None)
        # The first migration promotion is a migration, not the initial subject.
        # Initial acceptance of an imported fork is a distinct S3 path exercised
        # in tests/integration/test_initial_acceptance.py.  This scenario's CAS,
        # evidence and checkpoint guarantees are preserved unchanged below.
        self.assertEqual(result.checkpoint.acceptance_kind, "migration")
        self.assertEqual(
            result.checkpoint.prior_upstream_commit, harness.fixture.base
        )
        self.assertEqual(
            result.checkpoint.prior_fork_commit, harness.fixture.fork
        )
        self.assertEqual(result.checkpoint.upstream_commit, harness.fixture.endpoint)
        self.assertEqual(result.checkpoint.fork_commit, replacement.commit_id)
        self.assertEqual(
            result.checkpoint.validation["candidate_commit"], replacement.commit_id
        )
        self.assertEqual(
            result.checkpoint.review["candidate_commit"], replacement.commit_id
        )
        self.assertEqual(
            harness.repository.ref_value(harness.accepted_ref),
            replacement.commit_id,
        )
        self.assertEqual(
            harness.repository.ref_value("refs/heads/main"),
            harness.fixture.fork,
        )
        self.assertEqual(
            harness.fixture.repository.git(
                "show", "main:sentinel.txt"
            ).stdout,
            SENTINEL,
        )
        worktrees = harness.fixture.repository.text("worktree", "list", "--porcelain")
        self.assertEqual(worktrees.count("worktree "), 1)
        self.assertEqual(harness.repository.run(["remote"]).stdout, b"")

        harness.restart()
        checkpoint = harness.store.latest_checkpoint("prj_m2")
        self.assertIsNotNone(checkpoint)
        self.assertEqual(checkpoint.candidate_commit, replacement.commit_id)
        self.assertEqual(
            harness.repository.ref_value(harness.accepted_ref),
            replacement.commit_id,
        )

    def test_ignored_untracked_collision_preserves_user_bytes(self) -> None:
        harness = M2Harness(self, prefix="m2-git-ignored")
        attempt = harness.store.start_endpoint_attempt(
            harness.lock,
            harness.repository,
            "att_ignored",
            run_id=harness.run.run_id,
            endpoint_commit=harness.fixture.target,
        )
        harness.store.prepare_draft(
            harness.lock, harness.repository, attempt.attempt_id
        )
        exclude = harness.fixture.repository.path / ".git" / "info" / "exclude"
        exclude.parent.mkdir(parents=True, exist_ok=True)
        exclude.write_text("target.txt\n", encoding="utf-8")
        unknown = b"unknown ignored user bytes\n"
        harness.fixture.repository.write("target.txt", unknown)
        self.assertTrue(harness.repository.observe().clean)
        with self.assertRaises(Hold) as raised:
            harness.store.activate_integration_branch(
                harness.lock, harness.repository, attempt.attempt_id
            )
        self.assertEqual(raised.exception.code, "GIT_IGNORED_WORK_COLLISION")
        self.assertEqual(
            (harness.fixture.repository.path / "target.txt").read_bytes(), unknown
        )
        self.assertEqual(
            harness.repository.observe().branch, harness.run.original_branch
        )

    def test_literal_pathspec_assignment_and_rollback(self) -> None:
        harness = M2Harness(self, prefix="m2-git-literal")
        preparation = harness.prepare_draft()
        harness.activate()
        initial = harness.store.anchor_for_commit(
            harness.attempt.attempt_id, preparation.initial_commit
        )
        harness.store.record_assignment(
            harness.lock,
            "asn_literal",
            attempt_id=harness.attempt.attempt_id,
            scope_paths=(PATHSPEC_PATH,),
        )
        harness.fixture.repository.write(PATHSPEC_PATH, b"literal changed\n")
        saved = harness.save("asn_literal")
        self.assertIn(PATHSPEC_PATH, saved.anchor.changed_paths)
        self.assertEqual(
            (harness.fixture.repository.path / os.fsdecode(PATHSPEC_DECOY)).read_bytes(),
            b"pathspec decoy untouched\n",
        )
        rolled_back = harness.store.rollback_to_anchor(
            harness.lock,
            harness.repository,
            harness.attempt.attempt_id,
            anchor_id=initial.anchor_id,
            attributable_paths=(PATHSPEC_PATH,),
            quiescence=QuiescenceEvidence.synthetic_fixture(
                "synthetic literal-path rollback, no native model turn"
            ),
        )
        self.assertEqual(rolled_back.anchor.commit_id, initial.commit_id)
        self.assertEqual(
            (harness.fixture.repository.path / os.fsdecode(PATHSPEC_PATH)).read_bytes(),
            b"literal pathspec base\n",
        )
        self.assertEqual(
            (harness.fixture.repository.path / os.fsdecode(PATHSPEC_DECOY)).read_bytes(),
            b"pathspec decoy untouched\n",
        )

    def test_rollback_rename_requires_source_and_destination(self) -> None:
        harness = M2Harness(self, prefix="m2-git-rename-rollback")
        preparation = harness.prepare_draft()
        harness.activate()
        initial = harness.store.anchor_for_commit(
            harness.attempt.attempt_id, preparation.initial_commit
        )
        harness.store.record_assignment(
            harness.lock,
            "asn_rename",
            attempt_id=harness.attempt.attempt_id,
            scope_paths=(b"clean.txt", b"clean-renamed.txt"),
        )
        os.rename(
            harness.fixture.repository.path / "clean.txt",
            harness.fixture.repository.path / "clean-renamed.txt",
        )
        harness.save("asn_rename")
        with self.assertRaises(SecurityViolation) as raised:
            harness.store.rollback_to_anchor(
                harness.lock,
                harness.repository,
                harness.attempt.attempt_id,
                anchor_id=initial.anchor_id,
                attributable_paths=(b"clean-renamed.txt",),
                quiescence=QuiescenceEvidence.synthetic_fixture(
                    "synthetic rename rollback, no native model turn"
                ),
            )
        self.assertEqual(raised.exception.code, "GIT_ROLLBACK_UNKNOWN_CHANGE")
        self.assertTrue(
            (harness.fixture.repository.path / "clean-renamed.txt").exists()
        )

    def test_ignored_directory_collision_preserves_nested_bytes(self) -> None:
        harness = M2Harness(self, prefix="m2-git-ignored-dir")
        attempt = harness.store.start_endpoint_attempt(
            harness.lock,
            harness.repository,
            "att_ignored_dir",
            run_id=harness.run.run_id,
            endpoint_commit=harness.fixture.target,
        )
        harness.store.prepare_draft(
            harness.lock, harness.repository, attempt.attempt_id
        )
        exclude = harness.fixture.repository.path / ".git" / "info" / "exclude"
        exclude.parent.mkdir(parents=True, exist_ok=True)
        exclude.write_text("target.txt/\n", encoding="utf-8")
        unknown = b"nested unknown bytes\n"
        target_dir = harness.fixture.repository.path / "target.txt"
        target_dir.mkdir()
        (target_dir / "unknown").write_bytes(unknown)
        with self.assertRaises(Hold) as raised:
            harness.store.activate_integration_branch(
                harness.lock, harness.repository, attempt.attempt_id
            )
        self.assertEqual(raised.exception.code, "GIT_IGNORED_WORK_COLLISION")
        self.assertTrue(target_dir.is_dir())
        self.assertEqual((target_dir / "unknown").read_bytes(), unknown)
        self.assertEqual(
            harness.repository.observe().branch, harness.run.original_branch
        )


if __name__ == "__main__":
    unittest.main()
