"""M2 recovery gate: actual restart, exact effects, rollback and retention."""

from __future__ import annotations

import os
import unittest
from unittest import mock

from forksync.git_engine import OperationAuthority
from forksync.maintenance import recover_run
from forksync.outcomes import ForksyncError, Hold
from forksync.store import QuiescenceEvidence
from tests.support.m2_harness import M2Harness

def fixture_target_upstream(harness: M2Harness) -> str:
    return harness.fixture.endpoint



class M2RecoveryTests(unittest.TestCase):
    def test_draft_restart_preserves_identity_and_safe_continuation(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-draft")
        preparation = harness.prepare_draft()
        harness.store.consume_run(harness.lock, harness.run.run_id, turns=3)
        before = harness.store.get_attempt(harness.attempt.attempt_id)
        harness.restart()
        attempt = harness.store.get_attempt(harness.attempt.attempt_id)
        self.assertEqual(attempt.draft_tree, before.draft_tree)
        self.assertEqual(
            attempt.initial_provisional_commit,
            preparation.initial_commit,
        )
        self.assertEqual(
            attempt.last_safe_provisional_commit,
            preparation.initial_commit,
        )
        self.assertEqual(len(harness.store.open_obligations(attempt.attempt_id)), 5)
        self.assertIsNone(harness.store.pending_effect())
        harness.activate()
        harness.assignment("asn_continue", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"continued safely\n")
        saved = harness.save("asn_continue")
        self.assertEqual(saved.prepared.parent, preparation.initial_commit)
        self.assertEqual(
            harness.repository.ref_value("refs/heads/main"),
            harness.fixture.fork,
        )
        self.assertEqual(
            harness.store.get_run(harness.run.run_id).consumption["turns"], 3
        )

    def test_branch_activation_completes_without_replay_after_restart(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-branch")
        preparation = harness.prepare_draft()
        effect = harness.store.prepare_branch_activation(
            harness.lock, harness.attempt.attempt_id
        )
        harness.store.start_effect(harness.lock, effect.operation_id)
        authority = OperationAuthority(
            project_id=harness.project.project_id,
            run_id=harness.run.run_id,
            attempt_id=harness.attempt.attempt_id,
            checkout=harness.fixture.repository.path,
            accepted_upstream=harness.fixture.base,
            accepted_fork=harness.fixture.fork,
            selected_endpoint=harness.fixture.endpoint,
            ultimate_target=harness.fixture.target,
            original_branch="main",
            original_head=harness.fixture.fork,
            expected_branch="main",
            expected_head=harness.fixture.fork,
        )
        harness.repository.activate_integration_branch(
            harness.lock,
            authority,
            "forksync/att_m2",
            preparation.initial_commit,
        )
        harness.restart()
        reconciliation = harness.store.reconcile_pending_effect(
            harness.lock, harness.repository
        )
        self.assertEqual(reconciliation.status, "completed")
        self.assertEqual(reconciliation.effect.status, "completed")
        observation = harness.repository.observe()
        self.assertEqual(observation.branch, "forksync/att_m2")
        self.assertEqual(observation.head, preparation.initial_commit)
        self.assertTrue(observation.clean)
        self.assertEqual(
            harness.repository.ref_value("refs/heads/main"),
            harness.fixture.fork,
        )
        self.assertIsNone(harness.store.pending_effect())

    def test_accepted_ref_cas_completes_checkpoint_after_restart(self) -> None:
        for checkpoint_already_completed in (False, True):
            with self.subTest(checkpoint_already_completed=checkpoint_already_completed):
                self.check_promotion_recovery(checkpoint_already_completed)

    def check_promotion_recovery(self, checkpoint_already_completed: bool) -> None:
        harness = M2Harness(self, prefix="m2-recovery-cas")
        candidate = harness.progress_to_candidate()
        harness.resolve_all_obligations()
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, candidate.candidate_id
        )
        harness.accept_evidence(candidate)
        effect = harness.store.prepare_promotion(
            harness.lock,
            harness.repository,
            candidate.candidate_id,
        )
        harness.store.start_effect(harness.lock, effect.operation_id)
        update = harness.repository.update_ref_cas(
            harness.lock,
            harness.accepted_ref,
            candidate.commit_id,
            None,
        )
        self.assertTrue(update.updated)
        harness.restart()
        if checkpoint_already_completed:
            harness.store.reconcile_pending_effect(harness.lock, harness.repository)
            harness.restart()
            harness.fixture.repository.write("operator-work.txt", b"unattributed\n")
            with self.assertRaises(Hold) as held:
                recover_run(store=harness.store, lock=harness.lock, repository=harness.repository)
            self.assertEqual(held.exception.code, "GIT_WORKSPACE_DIRTY")
            self.assertEqual(harness.repository.observe().head, candidate.commit_id)
            self.assertEqual((harness.repository.checkout / "operator-work.txt").read_bytes(), b"unattributed\n")
            harness.fixture.repository.remove("operator-work.txt")
        result = recover_run(store=harness.store, lock=harness.lock, repository=harness.repository)
        self.assertEqual(result["status"], "completed")
        workspace = harness.repository.observe()
        self.assertEqual(workspace.branch, harness.run.original_branch)
        self.assertEqual(workspace.head, harness.run.original_head_commit)
        self.assertTrue(workspace.clean)
        checkpoint = harness.store.checkpoint_for_operation(effect.operation_id)
        self.assertIsNotNone(checkpoint)
        self.assertEqual(checkpoint.candidate_commit, candidate.commit_id)
        self.assertEqual(checkpoint.candidate_tree, candidate.tree_id)
        self.assertEqual(checkpoint.operation_id, effect.operation_id)
        self.assertEqual(
            harness.repository.ref_value(harness.accepted_ref),
            candidate.commit_id,
        )
        self.assertEqual(
            harness.store.get_effect(effect.operation_id).status, "completed"
        )
        harness.restart()
        self.assertIsNone(harness.store.pending_effect())
        self.assertEqual(
            harness.store.latest_checkpoint("prj_m2").candidate_commit,
            candidate.commit_id,
        )
        self.assertEqual(
            harness.repository.ref_value(harness.accepted_ref),
            candidate.commit_id,
        )

        next_run = harness.store.create_run(
            harness.lock, harness.repository, "run_after_recovery", project_id=harness.project.project_id,
            pinned_target_commit=harness.fixture.target, limits={"turns": 5}, original_branch="main",
        )
        next_attempt = harness.store.start_endpoint_attempt(
            harness.lock, harness.repository, "att_after_recovery", run_id=next_run.run_id,
            endpoint_commit=harness.fixture.target,
        )
        self.assertEqual(next_run.base_fork_commit, candidate.commit_id)
        self.assertEqual(harness.store.prepare_draft(
            harness.lock, harness.repository, next_attempt.attempt_id,
        ).attempt.status, "drafted")

    def test_ref_still_old_reports_retry_without_claiming_acceptance(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-retry")
        candidate = harness.progress_to_candidate()
        harness.resolve_all_obligations()
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, candidate.candidate_id
        )
        harness.accept_evidence(candidate)
        effect = harness.store.prepare_promotion(
            harness.lock,
            harness.repository,
            candidate.candidate_id,
        )
        harness.store.start_effect(harness.lock, effect.operation_id)
        harness.restart()
        reconciliation = harness.store.reconcile_pending_effect(
            harness.lock, harness.repository
        )
        self.assertEqual(reconciliation.status, "retry")
        self.assertEqual(reconciliation.effect.status, "started")
        self.assertIsNone(
            harness.store.checkpoint_for_operation(effect.operation_id)
        )
        self.assertIsNone(harness.repository.ref_value(harness.accepted_ref))
        result = harness.store.promote_candidate(
            harness.lock,
            harness.repository,
            candidate.candidate_id,
        )
        self.assertEqual(result.observed_ref_commit, candidate.commit_id)
        self.assertIsNotNone(
            harness.store.checkpoint_for_operation(effect.operation_id)
        )

    def test_contradictory_ref_observation_holds_and_is_preserved(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-contradiction")
        candidate = harness.progress_to_candidate()
        harness.resolve_all_obligations()
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, candidate.candidate_id
        )
        harness.accept_evidence(candidate)
        effect = harness.store.prepare_promotion(
            harness.lock,
            harness.repository,
            candidate.candidate_id,
        )
        harness.store.start_effect(harness.lock, effect.operation_id)
        harness.fixture.repository.git(
            "update-ref", harness.accepted_ref, harness.fixture.endpoint
        )
        harness.restart()
        with self.assertRaises(Hold) as raised:
            harness.store.reconcile_pending_effect(
                harness.lock, harness.repository
            )
        self.assertEqual(raised.exception.code, "PROMOTION_REF_CONTRADICTION")
        pending = harness.store.pending_effect()
        self.assertIsNotNone(pending)
        self.assertEqual(pending.status, "ambiguous")
        self.assertEqual(len(pending.observations), 1)
        self.assertEqual(
            pending.observations[0]["observation"]["object"],
            harness.fixture.endpoint,
        )
        self.assertEqual(
            harness.repository.ref_value(harness.accepted_ref),
            harness.fixture.endpoint,
        )
        self.assertIsNone(
            harness.store.checkpoint_for_operation(effect.operation_id)
        )
        harness.restart()
        preserved = harness.store.pending_effect()
        self.assertEqual(preserved.status, "ambiguous")
        self.assertEqual(preserved.observations[0], pending.observations[0])
        with self.assertRaises(Hold) as raised:
            harness.store.reconcile_pending_effect(
                harness.lock, harness.repository
            )
        self.assertEqual(raised.exception.code, "STORE_EFFECT_AMBIGUOUS")
        self.assertEqual(
            harness.repository.ref_value(harness.accepted_ref),
            harness.fixture.endpoint,
        )

    def test_rollback_restores_attribution_and_holds_unknown_work(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-rollback")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_one", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"first attribution\n")
        first = harness.save("asn_one")
        harness.assignment("asn_two", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"second attribution\n")
        second = harness.save("asn_two")
        self.assertNotEqual(first.anchor.commit_id, second.anchor.commit_id)
        rolled_back = harness.store.rollback_to_anchor(
            harness.lock,
            harness.repository,
            harness.attempt.attempt_id,
            anchor_id=first.anchor.anchor_id,
            attributable_paths=[b"conflict.txt"],
            quiescence=QuiescenceEvidence.synthetic_fixture(
                "synthetic rollback, no native model turn executed"
            ),
        )
        self.assertEqual(rolled_back.attempt.last_safe_provisional_commit, first.anchor.commit_id)
        self.assertEqual(
            harness.repository.observe().head, first.anchor.commit_id
        )
        self.assertTrue(harness.repository.observe().clean)
        self.assertEqual(
            (harness.fixture.repository.path / "conflict.txt").read_bytes(),
            b"first attribution\n",
        )
        finding = harness.store.get_finding(rolled_back.finding_id)
        self.assertEqual(finding["kind"], "fresh_implementation_session_required")
        self.assertEqual(finding["status"], "open")

        harness.fixture.repository.write("unknown.txt", b"unknown work must stay\n")
        with self.assertRaises(ForksyncError) as raised:
            harness.store.rollback_to_anchor(
                harness.lock,
                harness.repository,
                harness.attempt.attempt_id,
                anchor_id=first.anchor.anchor_id,
                attributable_paths=[b"conflict.txt"],
                quiescence=QuiescenceEvidence.synthetic_fixture(
                    "synthetic unknown-work rollback, no native turn"
                ),
            )
        self.assertEqual(raised.exception.code, "GIT_ROLLBACK_UNKNOWN_CHANGE")
        self.assertEqual(
            harness.repository.observe().head, first.anchor.commit_id
        )
        self.assertTrue((harness.fixture.repository.path / "unknown.txt").exists())
        self.assertEqual(
            (harness.fixture.repository.path / "conflict.txt").read_bytes(),
            b"first attribution\n",
        )
        failed = harness.store.latest_effect(project_id=harness.project.project_id)
        self.assertEqual(failed.status, "failed")


    def test_incomplete_draft_preparation_holds_conservatively(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-incomplete-draft")
        with mock.patch.object(
            harness.repository,
            "retain_draft_objects",
            side_effect=RuntimeError("interrupt after draft objects"),
        ):
            with self.assertRaises(RuntimeError):
                harness.prepare_draft()
        pending = harness.store.pending_effect()
        self.assertEqual(pending.operation_kind, "draft_preparation")
        self.assertEqual(pending.status, "started")
        self.assertTrue(
            any(
                isinstance(item, dict) and item.get("draft_tree")
                for item in pending.observations
            )
        )
        harness.restart()
        with self.assertRaises(Hold) as raised:
            harness.store.reconcile_pending_effect(
                harness.lock, harness.repository
            )
        self.assertEqual(
            raised.exception.code, "STORE_DRAFT_PREPARATION_UNCERTAIN"
        )
        preserved = harness.store.pending_effect()
        self.assertEqual(preserved.status, "ambiguous")
        self.assertEqual(
            preserved.observations[: len(pending.observations)],
            pending.observations,
        )
        self.assertEqual(
            preserved.observations[-1]["reason"],
            "draft_objects_may_exist_without_durable_record",
        )
        self.assertIsNone(
            harness.store.get_attempt(harness.attempt.attempt_id).draft_tree
        )

    def test_index_changing_assignment_preparation_retries_exactly(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-index")
        preparation = harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_index", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"indexed assignment\n")
        with mock.patch.object(
            harness.repository,
            "update_ref_cas",
            side_effect=RuntimeError("interrupt before provisional CAS"),
        ):
            with self.assertRaises(RuntimeError):
                harness.save("asn_index")
        pending = harness.store.pending_effect()
        self.assertEqual(pending.operation_kind, "provisional_commit")
        self.assertEqual(pending.status, "started")
        prepared_observation = next(
            item
            for item in pending.observations
            if isinstance(item, dict) and item.get("commit")
        )
        self.assertEqual(
            harness.repository.observe().head, preparation.initial_commit
        )
        harness.restart()
        reconciliation = harness.store.reconcile_pending_effect(
            harness.lock, harness.repository
        )
        self.assertEqual(reconciliation.status, "retry_prepared")
        self.assertEqual(
            harness.repository.observe().head, preparation.initial_commit
        )
        saved = harness.save("asn_index")
        self.assertEqual(saved.anchor.commit_id, prepared_observation["commit"])
        self.assertEqual(
            harness.repository.observe().head, prepared_observation["commit"]
        )
        self.assertTrue(harness.repository.observe().clean)

    def test_successful_provisional_cas_completes_without_existing_anchor(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-cas-anchor")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_cas", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"cas assignment\n")
        with mock.patch.object(
            harness.store,
            "_complete_provisional_effect",
            side_effect=RuntimeError("interrupt after provisional CAS"),
        ):
            with self.assertRaises(RuntimeError):
                harness.save("asn_cas")
        pending = harness.store.pending_effect()
        prepared_observation = next(
            item
            for item in pending.observations
            if isinstance(item, dict) and item.get("commit")
        )
        self.assertEqual(
            harness.repository.ref_value("refs/heads/forksync/att_m2"),
            prepared_observation["commit"],
        )
        with self.assertRaises(Hold):
            harness.store.anchor_for_commit(
                harness.attempt.attempt_id, prepared_observation["commit"]
            )
        harness.restart()
        reconciliation = harness.store.reconcile_pending_effect(
            harness.lock, harness.repository
        )
        self.assertEqual(reconciliation.status, "completed")
        self.assertEqual(reconciliation.effect.status, "completed")
        anchor = harness.store.anchor_for_commit(
            harness.attempt.attempt_id, prepared_observation["commit"]
        )
        self.assertEqual(anchor.tree_id, prepared_observation["tree"])
        self.assertEqual(
            harness.store.get_attempt(
                harness.attempt.attempt_id
            ).last_safe_provisional_commit,
            anchor.commit_id,
        )
        self.assertTrue(harness.repository.observe().clean)

    def test_ambiguous_effect_blocks_direct_assignment_retry(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-ambiguous-direct")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_ambiguous", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"ambiguous attempt\n")
        effect = harness.store.begin_effect(
            harness.lock,
            project_id=harness.project.project_id,
            run_id=harness.run.run_id,
            attempt_id=harness.attempt.attempt_id,
            candidate_id=None,
            operation_kind="provisional_commit",
            authority={
                "attempt": harness.attempt.attempt_id,
                "assignment": "asn_ambiguous",
                "original_branch": "main",
                "original_head": harness.fixture.fork,
                "changed_paths": [],
            },
            expected_before={
                "branch": "forksync/att_m2",
                "head": harness.store.get_attempt(
                    harness.attempt.attempt_id
                ).last_safe_provisional_commit,
                "ref": "refs/heads/forksync/att_m2",
                "object": harness.store.get_attempt(
                    harness.attempt.attempt_id
                ).last_safe_provisional_commit,
            },
            expected_after={
                "branch": "forksync/att_m2",
                "head": None,
                "ref": "refs/heads/forksync/att_m2",
                "object": None,
                "tree": None,
                "parent": None,
                "changed_paths": [],
            },
            recovery={"sequence": 1},
        )
        harness.store.record_effect_observation(
            harness.lock,
            effect.operation_id,
            {"reason": "synthetic contradiction"},
            status="ambiguous",
        )
        with self.assertRaises(Hold) as raised:
            harness.save("asn_ambiguous")
        self.assertEqual(raised.exception.code, "STORE_EFFECT_AMBIGUOUS")
        self.assertEqual(
            harness.repository.observe().head,
            harness.store.get_attempt(
                harness.attempt.attempt_id
            ).last_safe_provisional_commit,
        )

    def test_abandoned_attempt_is_retained_and_budget_does_not_reset(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-abandon")
        first = harness.prepare_draft()
        harness.store.consume_run(harness.lock, harness.run.run_id, turns=5)
        harness.store.abandon_endpoint_attempt(
            harness.lock,
            harness.attempt.attempt_id,
            reason="fixture endpoint attempt superseded",
        )
        second_attempt = harness.store.start_endpoint_attempt(
            harness.lock,
            harness.repository,
            "att_m2_second",
            run_id=harness.run.run_id,
            endpoint_commit=harness.fixture.endpoint_mid,
        )
        second = harness.store.prepare_draft(
            harness.lock, harness.repository, second_attempt.attempt_id
        )
        self.assertNotEqual(second.draft.result_tree, first.draft.result_tree)
        retained = harness.store.get_attempt(harness.attempt.attempt_id)
        self.assertEqual(retained.status, "abandoned")
        self.assertEqual(retained.draft_tree, first.draft.result_tree)
        self.assertEqual(retained.initial_provisional_commit, first.initial_commit)
        self.assertGreaterEqual(len(retained.retention), 4)
        for ref in retained.retention:
            self.assertEqual(
                harness.repository.ref_value(ref["ref"]), ref["object_id"]
            )
        first_anchor = harness.store.anchor_for_commit(
            harness.attempt.attempt_id, first.initial_commit
        )
        self.assertEqual(first_anchor.commit_id, first.initial_commit)
        harness.store.consume_run(harness.lock, harness.run.run_id, turns=2)
        run = harness.store.get_run(harness.run.run_id)
        self.assertEqual(run.consumption["turns"], 7)
        self.assertEqual(run.limits["turns"], 20)

    def test_rollback_unlinks_symlink_leaf_without_touching_target(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-symlink")
        preparation = harness.prepare_draft()
        harness.activate()
        initial = harness.store.anchor_for_commit(
            harness.attempt.attempt_id, preparation.initial_commit
        )
        link = harness.fixture.repository.path / "link"
        os.symlink("sentinel.txt", link)
        self.assertTrue(link.is_symlink())
        sentinel = harness.fixture.repository.path / "sentinel.txt"
        original = sentinel.read_bytes()
        rolled_back = harness.store.rollback_to_anchor(
            harness.lock,
            harness.repository,
            harness.attempt.attempt_id,
            anchor_id=initial.anchor_id,
            attributable_paths=(b"link",),
            quiescence=QuiescenceEvidence.synthetic_fixture(
                "synthetic symlink rollback, no native model turn"
            ),
        )
        self.assertEqual(rolled_back.anchor.commit_id, initial.commit_id)
        self.assertFalse(os.path.lexists(link))
        self.assertTrue(sentinel.exists())
        self.assertEqual(sentinel.read_bytes(), original)
        self.assertTrue(harness.repository.observe().clean)

    def test_rollback_requires_explicit_writer_quiescence(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-quiescence")
        preparation = harness.prepare_draft()
        harness.activate()
        initial = harness.store.anchor_for_commit(
            harness.attempt.attempt_id, preparation.initial_commit
        )
        harness.fixture.repository.write("conflict.txt", b"uncommitted change\n")
        before = (harness.fixture.repository.path / "conflict.txt").read_bytes()
        with self.assertRaises(Hold) as raised:
            harness.store.rollback_to_anchor(
                harness.lock,
                harness.repository,
                harness.attempt.attempt_id,
                anchor_id=initial.anchor_id,
                attributable_paths=(b"conflict.txt",),
                quiescence=QuiescenceEvidence(
                    no_active_writer=False,
                    source="s1-turn-observation",
                    observations={"active_writer": True},
                ),
            )
        self.assertEqual(raised.exception.code, "EFFECT_WRITER_NOT_QUIESCENT")
        self.assertIsNone(harness.store.pending_effect())
        self.assertEqual(
            (harness.fixture.repository.path / "conflict.txt").read_bytes(), before
        )

    def test_partial_rollback_is_ambiguous_not_failed(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-partial")
        preparation = harness.prepare_draft()
        harness.activate()
        initial = harness.store.anchor_for_commit(
            harness.attempt.attempt_id, preparation.initial_commit
        )
        harness.assignment("asn_partial", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"committed change\n")
        harness.save("asn_partial")

        def partial_then_fail(*args, **kwargs):
            harness.repository.run(
                [
                    "restore",
                    f"--source={initial.commit_id}",
                    "--staged",
                    "--worktree",
                    "--",
                    "conflict.txt",
                ]
            )
            raise Hold(
                "synthetic interruption after partial restore",
                code="GIT_ROLLBACK_INCOMPLETE",
                stage="git",
            )

        with mock.patch.object(
            harness.repository, "rollback_to_anchor", side_effect=partial_then_fail
        ):
            with self.assertRaises(Hold):
                harness.store.rollback_to_anchor(
                    harness.lock,
                    harness.repository,
                    harness.attempt.attempt_id,
                    anchor_id=initial.anchor_id,
                    attributable_paths=(b"conflict.txt",),
                    quiescence=QuiescenceEvidence.synthetic_fixture(
                        "synthetic partial restore, no native model turn"
                    ),
                )
        pending = harness.store.pending_effect()
        self.assertEqual(pending.status, "ambiguous")
        self.assertEqual(
            pending.observations[-1]["reason"],
            "rollback_interrupted_or_partially_applied",
        )
        harness.restart()
        with self.assertRaises(Hold) as raised:
            harness.store.reconcile_pending_effect(
                harness.lock, harness.repository
            )
        self.assertEqual(raised.exception.code, "STORE_EFFECT_AMBIGUOUS")

    def test_latest_checkpoint_continuity_for_next_directed_run(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-continuity")
        candidate = harness.progress_to_candidate()
        harness.resolve_all_obligations()
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, candidate.candidate_id
        )
        workspace = harness.repository.observe()
        self.assertEqual(workspace.head, candidate.commit_id)
        self.assertEqual(workspace.tree, candidate.tree_id)
        harness.accept_evidence(candidate)
        promotion = harness.store.promote_candidate(
            harness.lock,
            harness.repository,
            candidate.candidate_id,
        )
        checkpoint = promotion.checkpoint
        self.assertEqual(
            harness.repository.ref_value("refs/heads/main"),
            harness.fixture.fork,
        )
        second_run = harness.store.create_run(
            harness.lock,
            harness.repository,
            "run_second",
            project_id=harness.project.project_id,
            pinned_target_commit=harness.fixture.target,
            limits={"turns": 4, "wall_seconds": 600},
            original_branch="main",
        )
        self.assertEqual(second_run.accepted_checkpoint_id, checkpoint.checkpoint_id)
        self.assertEqual(second_run.base_upstream_commit, fixture_target_upstream(harness))
        self.assertEqual(second_run.base_fork_commit, candidate.commit_id)
        self.assertEqual(second_run.original_head_commit, harness.fixture.fork)
        with self.assertRaises(Hold) as raised:
            harness.store.create_run(
                harness.lock,
                harness.repository,
                "run_stale",
                project_id=harness.project.project_id,
                pinned_target_commit=harness.fixture.target,
                limits={"turns": 1},
                accepted_checkpoint_id="chk_missing",
                original_branch="main",
            )
        self.assertEqual(raised.exception.code, "STORE_CHECKPOINT_STALE")
        restored = harness.store.restore_original_workspace(
            harness.lock, harness.repository, harness.run.run_id
        )
        self.assertEqual(restored.branch, "main")
        self.assertEqual(restored.head, harness.fixture.fork)
        self.assertTrue(restored.clean)
        second_attempt = harness.store.start_endpoint_attempt(
            harness.lock,
            harness.repository,
            "att_second",
            run_id=second_run.run_id,
            endpoint_commit=harness.fixture.target,
        )
        second_draft = harness.store.prepare_draft(
            harness.lock, harness.repository, second_attempt.attempt_id
        )
        self.assertIn(second_draft.draft.exit_code, (0, 1))
        self.assertTrue(second_draft.draft.result_tree)
        self.assertEqual(
            harness.repository.ref_value("refs/heads/main"),
            harness.fixture.fork,
        )
        self.assertEqual(
            harness.store.latest_checkpoint("prj_m2").candidate_commit,
            candidate.commit_id,
        )

    def test_final_candidate_creation_recovers_from_observed_commit(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-candidate")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_candidate", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"candidate recover\n")
        saved = harness.save("asn_candidate")
        with mock.patch.object(
            harness.store,
            "_complete_candidate_effect",
            side_effect=RuntimeError("interrupt after candidate retention"),
        ):
            with self.assertRaises(RuntimeError):
                harness.candidate("cand_recover")
        pending = harness.store.pending_effect()
        self.assertEqual(pending.operation_kind, "final_candidate")
        prepared_observation = next(
            item
            for item in pending.observations
            if isinstance(item, dict) and item.get("commit")
        )
        with self.assertRaises(Hold):
            harness.store.get_candidate("cand_recover")
        harness.restart()
        reconciliation = harness.store.reconcile_pending_effect(
            harness.lock, harness.repository
        )
        self.assertEqual(reconciliation.status, "completed")
        candidate = harness.store.get_candidate("cand_recover")
        self.assertEqual(candidate.commit_id, prepared_observation["commit"])
        self.assertEqual(candidate.tree_id, prepared_observation["tree"])
        self.assertEqual(candidate.parent_commit, harness.fixture.endpoint)
        self.assertEqual(candidate.tree_id, saved.anchor.tree_id)

    def test_retry_prepared_rejects_additional_unknown_work(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-unknown-retry")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_unknown_retry", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"prepared retry\n")
        with mock.patch.object(
            harness.repository,
            "update_ref_cas",
            side_effect=RuntimeError("interrupt before provisional CAS"),
        ):
            with self.assertRaises(RuntimeError):
                harness.save("asn_unknown_retry")
        harness.fixture.repository.write("unknown-retry.txt", b"unknown work\n")
        harness.restart()
        with self.assertRaises(Hold) as raised:
            harness.store.reconcile_pending_effect(
                harness.lock, harness.repository
            )
        self.assertEqual(raised.exception.code, "STORE_EFFECT_CONTRADICTION")
        self.assertEqual(
            harness.store.pending_effect().status, "ambiguous"
        )
        self.assertTrue(
            (harness.fixture.repository.path / "unknown-retry.txt").exists()
        )

    def test_accepted_run_rejects_stale_same_run_attempt(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-stale-run")
        candidate = harness.progress_to_candidate()
        harness.resolve_all_obligations()
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, candidate.candidate_id
        )
        harness.accept_evidence(candidate)
        promotion = harness.store.promote_candidate(
            harness.lock, harness.repository, candidate.candidate_id
        )
        self.assertEqual(
            promotion.checkpoint.accepted_ref,
            "refs/forksync/accepted/prj_m2",
        )
        self.assertEqual(harness.store.get_run(harness.run.run_id).status, "accepted")
        self.assertEqual(
            harness.store.get_attempt(harness.attempt.attempt_id).status,
            "accepted",
        )
        self.assertEqual(
            harness.store.get_candidate(candidate.candidate_id).status,
            "accepted",
        )
        harness.store.restore_original_workspace(
            harness.lock, harness.repository, harness.run.run_id
        )
        with self.assertRaises(Hold) as raised:
            harness.store.adopt_candidate_for_repair(
                harness.lock, harness.repository, candidate.candidate_id
            )
        self.assertEqual(raised.exception.code, "STORE_RUN_NOT_ACTIVE")
        with self.assertRaises(Hold) as raised:
            harness.candidate("cand_after_accept")
        self.assertEqual(raised.exception.code, "STORE_RUN_NOT_ACTIVE")
        with self.assertRaises(Hold) as raised:
            harness.store.start_endpoint_attempt(
                harness.lock,
                harness.repository,
                "att_stale_same_run",
                run_id=harness.run.run_id,
                endpoint_commit=harness.fixture.endpoint_mid,
            )
        self.assertEqual(raised.exception.code, "STORE_RUN_NOT_ACTIVE")
        with self.assertRaises(Hold):
            harness.store.get_attempt("att_stale_same_run")

    def test_same_run_repair_produces_new_candidate_with_fresh_evidence(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-repair")
        harness.store.consume_run(harness.lock, harness.run.run_id, turns=3)
        candidate_a = harness.progress_to_candidate(candidate_id="cand_repair_a")
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, candidate_a.candidate_id
        )
        adopted_anchor = harness.store.anchor_for_commit(
            harness.attempt.attempt_id, candidate_a.commit_id
        )
        self.assertEqual(adopted_anchor.parent_commit, harness.fixture.endpoint)
        harness.store.record_validation_evidence(
            harness.lock,
            candidate_a.candidate_id,
            {
                "candidate_commit": candidate_a.commit_id,
                "status": "failed",
                "commands": [["python3", "-m", "unittest"]],
            },
        )
        rejected = harness.store.get_candidate(candidate_a.candidate_id)
        self.assertEqual(rejected.validation["status"], "failed")
        harness.assignment("asn_repair", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"repaired content\n")
        repair = harness.save("asn_repair")
        self.assertEqual(repair.prepared.parent, candidate_a.commit_id)
        candidate_b = harness.candidate("cand_repair_b")
        self.assertNotEqual(candidate_a.commit_id, candidate_b.commit_id)
        self.assertEqual(
            harness.repository.commit_details(candidate_b.commit_id).parents,
            (harness.fixture.endpoint,),
        )
        superseded = harness.store.get_candidate(candidate_a.candidate_id)
        self.assertEqual(superseded.commit_id, candidate_a.commit_id)
        self.assertEqual(superseded.validation["status"], "failed")
        self.assertEqual(superseded.status, "superseded")
        self.assertEqual(candidate_b.validation, {})
        self.assertEqual(candidate_b.review, {})
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, candidate_b.candidate_id
        )
        harness.resolve_all_obligations()
        harness.accept_evidence(candidate_b)
        promotion = harness.store.promote_candidate(
            harness.lock, harness.repository, candidate_b.candidate_id
        )
        self.assertEqual(promotion.checkpoint.candidate_commit, candidate_b.commit_id)
        self.assertEqual(promotion.checkpoint.parent_checkpoint_id, None)
        self.assertEqual(
            harness.store.get_candidate(candidate_b.candidate_id).status,
            "accepted",
        )
        self.assertEqual(
            harness.store.get_candidate(candidate_a.candidate_id).status,
            "superseded",
        )
        self.assertEqual(
            harness.store.get_run(harness.run.run_id).consumption["turns"], 3
        )
        self.assertEqual(
            harness.repository.ref_value("refs/heads/main"),
            harness.fixture.fork,
        )

    def test_rollback_rejects_ignored_descendant_collision(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-rollback-ignored")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_added", b"added.txt")
        harness.fixture.repository.write("added.txt", b"committed addition\n")
        added = harness.save("asn_added")
        added_path = harness.fixture.repository.path / "added.txt"
        added_path.unlink()
        added_path.mkdir()
        unknown = b"nested rollback unknown\n"
        (added_path / "unknown").write_bytes(unknown)
        exclude = harness.fixture.repository.path / ".git" / "info" / "exclude"
        exclude.parent.mkdir(parents=True, exist_ok=True)
        exclude.write_text("added.txt/\n", encoding="utf-8")
        with self.assertRaises(Hold) as raised:
            harness.store.rollback_to_anchor(
                harness.lock,
                harness.repository,
                harness.attempt.attempt_id,
                anchor_id=added.anchor.anchor_id,
                attributable_paths=(b"added.txt",),
                quiescence=QuiescenceEvidence.synthetic_fixture(
                    "synthetic rollback collision, no native model turn"
                ),
            )
        self.assertEqual(raised.exception.code, "GIT_IGNORED_WORK_COLLISION")
        self.assertTrue(added_path.is_dir())
        self.assertEqual((added_path / "unknown").read_bytes(), unknown)

    def test_changed_content_identity_blocks_stale_assignment_retry(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-content")
        preparation = harness.prepare_draft()
        harness.activate()
        path = harness.fixture.repository.path / "conflict.txt"
        path.write_bytes(b"one\n")
        first = harness.repository.observe().snapshot()
        path.write_bytes(b"two\n")
        second = harness.repository.observe().snapshot()
        self.assertNotEqual(first, second)
        self.assertNotEqual(
            first["content_identity"], second["content_identity"]
        )
        authority = OperationAuthority(
            project_id=harness.project.project_id,
            run_id=harness.run.run_id,
            attempt_id=harness.attempt.attempt_id,
            checkout=harness.fixture.repository.path,
            accepted_upstream=harness.fixture.base,
            accepted_fork=harness.fixture.fork,
            selected_endpoint=harness.fixture.endpoint,
            ultimate_target=harness.fixture.target,
            original_branch="main",
            original_head=harness.fixture.fork,
            expected_branch="forksync/att_m2",
            expected_head=preparation.initial_commit,
        )
        expected = harness.repository.inspect_assignment(
            harness.lock, authority, (b"conflict.txt",)
        )
        path.write_bytes(b"three\n")
        with self.assertRaises(Hold) as raised:
            harness.repository.stage_assignment(
                harness.lock, authority, expected
            )
        self.assertEqual(raised.exception.code, "GIT_ASSIGNMENT_STATE_CHANGED")
        self.assertEqual(path.read_bytes(), b"three\n")
        self.assertIsNone(harness.store.pending_effect())

    def test_lost_draft_result_before_observation_holds_after_restart(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-lost-draft")
        original = harness.repository.prepare_draft

        def lost_result(*args, **kwargs):
            original(*args, **kwargs)
            raise RuntimeError("lost merge-tree result")

        with mock.patch.object(
            harness.repository, "prepare_draft", side_effect=lost_result
        ):
            with self.assertRaises(RuntimeError):
                harness.prepare_draft()
        pending = harness.store.pending_effect()
        self.assertEqual(pending.status, "started")
        self.assertEqual(pending.observations, ())
        harness.restart()
        with self.assertRaises(Hold) as raised:
            harness.store.reconcile_pending_effect(
                harness.lock, harness.repository
            )
        self.assertEqual(raised.exception.code, "STORE_EFFECT_CONTRADICTION")
        self.assertEqual(harness.store.pending_effect().status, "ambiguous")
        self.assertIsNone(
            harness.store.get_attempt(harness.attempt.attempt_id).draft_tree
        )

    def test_lost_candidate_result_before_observation_holds_after_restart(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-lost-candidate")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_lost_candidate", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"lost candidate\n")
        harness.save("asn_lost_candidate")
        original = harness.repository.create_provisional_commit

        def lost_result(*args, **kwargs):
            original(*args, **kwargs)
            raise RuntimeError("lost candidate commit result")

        with mock.patch.object(
            harness.repository,
            "create_provisional_commit",
            side_effect=lost_result,
        ):
            with self.assertRaises(RuntimeError):
                harness.candidate("cand_lost")
        pending = harness.store.pending_effect()
        self.assertEqual(pending.status, "started")
        self.assertEqual(pending.observations, ())
        harness.restart()
        with self.assertRaises(Hold) as raised:
            harness.store.reconcile_pending_effect(
                harness.lock, harness.repository
            )
        self.assertEqual(raised.exception.code, "STORE_EFFECT_CONTRADICTION")
        self.assertEqual(harness.store.pending_effect().status, "ambiguous")

    def test_provisional_completion_rejects_moved_original_branch(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-original-moved")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_original", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"original moved\n")
        with mock.patch.object(
            harness.store,
            "_complete_provisional_effect",
            side_effect=RuntimeError("interrupt after CAS"),
        ):
            with self.assertRaises(RuntimeError):
                harness.save("asn_original")
        harness.fixture.repository.git(
            "update-ref",
            "refs/heads/main",
            harness.fixture.endpoint,
        )
        harness.restart()
        with self.assertRaises(Hold) as raised:
            harness.store.reconcile_pending_effect(
                harness.lock, harness.repository
            )
        self.assertEqual(raised.exception.code, "STORE_EFFECT_CONTRADICTION")
        self.assertEqual(harness.store.pending_effect().status, "ambiguous")

    def test_normal_provisional_completion_rejects_moved_original_branch(self) -> None:
        harness = M2Harness(self, prefix="m2-normal-original-moved")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_original", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"edited\n")
        cas = harness.repository.update_ref_cas

        def move_original_after_cas(*args, **kwargs):
            result = cas(*args, **kwargs)
            if result.updated and result.ref.startswith("refs/heads/"):
                harness.fixture.repository.git(
                    "update-ref", "refs/heads/main", harness.fixture.endpoint
                )
            return result

        with mock.patch.object(harness.repository, "update_ref_cas", side_effect=move_original_after_cas):
            with self.assertRaises(Hold) as raised:
                harness.save("asn_original")
        self.assertEqual(raised.exception.code, "STORE_EFFECT_CONTRADICTION")
        self.assertEqual(harness.store.pending_effect().status, "ambiguous")

    def test_lost_staging_result_holds_after_restart(self) -> None:
        harness = M2Harness(self, prefix="m2-lost-staging")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_lost", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"edited\n")
        stage = harness.repository.stage_assignment

        def lose_result(*args, **kwargs):
            stage(*args, **kwargs)
            raise RuntimeError("lost staging result")

        with mock.patch.object(harness.repository, "stage_assignment", side_effect=lose_result):
            with self.assertRaises(RuntimeError):
                harness.save("asn_lost")
        harness.restart()
        with self.assertRaises(Hold) as raised:
            harness.store.reconcile_pending_effect(harness.lock, harness.repository)
        self.assertEqual(raised.exception.code, "STORE_EFFECT_CONTRADICTION")
        self.assertEqual(harness.store.pending_effect().status, "ambiguous")

    def test_second_promotion_completes_after_cas_interruption(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-second-promotion")
        first_candidate = harness.progress_to_candidate(candidate_id="cand_first")
        harness.resolve_all_obligations()
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, first_candidate.candidate_id
        )
        harness.accept_evidence(first_candidate)
        first = harness.store.promote_candidate(
            harness.lock, harness.repository, first_candidate.candidate_id
        )
        harness.store.restore_original_workspace(
            harness.lock, harness.repository, harness.run.run_id
        )
        second_run = harness.store.create_run(
            harness.lock,
            harness.repository,
            "run_second_promotion",
            project_id=harness.project.project_id,
            pinned_target_commit=harness.fixture.target,
            limits={"turns": 5, "wall_seconds": 900},
            original_branch="main",
        )
        second_attempt = harness.store.start_endpoint_attempt(
            harness.lock,
            harness.repository,
            "att_second_promotion",
            run_id=second_run.run_id,
            endpoint_commit=harness.fixture.target,
        )
        # Exercise actual commit-tree with identical timestamps: a clean
        # draft and final candidate may legitimately be the same Git object.
        from forksync import git_engine
        controller_environment = git_engine._controller_environment

        def fixed_commit_time(layout):
            env = controller_environment(layout)
            env["GIT_AUTHOR_DATE"] = "2000-01-01T00:00:00+00:00"
            env["GIT_COMMITTER_DATE"] = env["GIT_AUTHOR_DATE"]
            return env

        with mock.patch.object(git_engine, "_controller_environment", side_effect=fixed_commit_time):
            draft = harness.store.prepare_draft(
                harness.lock, harness.repository, second_attempt.attempt_id
            )
            harness.store.activate_integration_branch(
                harness.lock, harness.repository, second_attempt.attempt_id
            )
            second_candidate = harness.store.create_final_candidate(
                harness.lock,
                harness.repository,
                second_attempt.attempt_id,
                candidate_id="cand_second",
            )
        self.assertEqual(second_candidate.commit_id, draft.initial_commit)
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, second_candidate.candidate_id
        )
        for obligation in harness.store.open_obligations(second_attempt.attempt_id):
            harness.store.resolve_obligation(
                harness.lock,
                obligation["obligation_id"],
                disposition="fixture verified",
                evidence={"fixture": True},
            )
        harness.store.record_validation_evidence(
            harness.lock,
            second_candidate.candidate_id,
            {
                "candidate_commit": second_candidate.commit_id,
                "status": "succeeded",
            },
        )
        harness.store.record_review_evidence(
            harness.lock,
            second_candidate.candidate_id,
            {
                "candidate_commit": second_candidate.commit_id,
                "status": "accepted",
                "reviewer_session_id": "ses_second_review",
                "implementer_session_ids": ["ses_second_impl"],
            },
        )
        effect = harness.store.prepare_promotion(
            harness.lock, harness.repository, second_candidate.candidate_id
        )
        harness.store.start_effect(harness.lock, effect.operation_id)
        update = harness.repository.update_ref_cas(
            harness.lock,
            harness.accepted_ref,
            second_candidate.commit_id,
            first.checkpoint.candidate_commit,
        )
        self.assertTrue(update.updated)
        harness.restart()
        reconciliation = harness.store.reconcile_pending_effect(
            harness.lock, harness.repository
        )
        self.assertEqual(reconciliation.status, "completed")
        checkpoint = harness.store.checkpoint_for_operation(effect.operation_id)
        self.assertIsNotNone(checkpoint)
        self.assertEqual(
            checkpoint.parent_checkpoint_id, first.checkpoint.checkpoint_id
        )
        self.assertEqual(
            checkpoint.prior_fork_commit, first_candidate.commit_id
        )
        self.assertEqual(checkpoint.candidate_commit, second_candidate.commit_id)
        self.assertEqual(
            harness.repository.ref_value(harness.accepted_ref),
            second_candidate.commit_id,
        )
        self.assertEqual(harness.store.get_run(second_run.run_id).status, "accepted")
        self.assertEqual(
            harness.store.get_candidate(second_candidate.candidate_id).status,
            "accepted",
        )
        self.assertEqual(
            harness.store.latest_checkpoint("prj_m2").checkpoint_id,
            checkpoint.checkpoint_id,
        )

    def test_saved_assignment_and_abandoned_attempt_are_not_reused(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-reuse")
        harness.prepare_draft()
        harness.activate()
        harness.assignment("asn_once", b"conflict.txt")
        harness.fixture.repository.write("conflict.txt", b"once\n")
        harness.save("asn_once")
        with self.assertRaises(Hold) as raised:
            harness.store.save_assignment(
                harness.lock,
                harness.repository,
                harness.attempt.attempt_id,
                assignment_id="asn_once",
                quiescence=QuiescenceEvidence.synthetic_fixture(
                    "synthetic duplicate save, no native model turn"
                ),
            )
        self.assertEqual(raised.exception.code, "STORE_ASSIGNMENT_ALREADY_SAVED")
        harness.store.abandon_endpoint_attempt(
            harness.lock,
            harness.attempt.attempt_id,
            reason="fixture attempt abandoned",
        )
        with self.assertRaises(Hold) as raised:
            harness.store.activate_integration_branch(
                harness.lock, harness.repository, harness.attempt.attempt_id
            )
        self.assertEqual(raised.exception.code, "STORE_ATTEMPT_NOT_MUTABLE")
        with self.assertRaises(Hold) as raised:
            harness.store.prepare_draft(
                harness.lock, harness.repository, harness.attempt.attempt_id
            )
        self.assertEqual(raised.exception.code, "STORE_ATTEMPT_NOT_MUTABLE")

    def test_accepted_candidate_evidence_and_rollback_are_immutable(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-accepted-immutable")
        candidate = harness.progress_to_candidate()
        harness.resolve_all_obligations()
        harness.store.adopt_candidate_for_repair(
            harness.lock, harness.repository, candidate.candidate_id
        )
        harness.accept_evidence(candidate)
        promotion = harness.store.promote_candidate(
            harness.lock, harness.repository, candidate.candidate_id
        )
        with self.assertRaises(Hold) as raised:
            harness.store.record_review_evidence(
                harness.lock,
                candidate.candidate_id,
                {
                    "candidate_commit": candidate.commit_id,
                    "status": "failed",
                    "reviewer_session_id": "ses_late",
                },
            )
        self.assertEqual(raised.exception.code, "STORE_CANDIDATE_NOT_EDITABLE")
        with self.assertRaises(Hold) as raised:
            harness.store.rollback_to_anchor(
                harness.lock,
                harness.repository,
                harness.attempt.attempt_id,
                anchor_id=promotion.checkpoint.checkpoint_id,
                attributable_paths=(b"conflict.txt",),
                quiescence=QuiescenceEvidence.synthetic_fixture(
                    "synthetic accepted rollback, no native model turn"
                ),
            )
        self.assertEqual(raised.exception.code, "STORE_RUN_NOT_ACTIVE")

    def test_original_restore_rejects_unrelated_clean_branch(self) -> None:
        harness = M2Harness(self, prefix="m2-recovery-restore-source")
        harness.prepare_draft()
        harness.activate()
        harness.fixture.repository.git(
            "switch", "--force-create", "unrelated", harness.fixture.fork
        )
        with self.assertRaises(Hold) as raised:
            harness.store.restore_original_workspace(
                harness.lock, harness.repository, harness.run.run_id
            )
        self.assertEqual(raised.exception.code, "STORE_WORKSPACE_SOURCE_UNSUPPORTED")
        self.assertEqual(
            harness.repository.observe().branch, "unrelated"
        )


if __name__ == "__main__":
    unittest.main()
