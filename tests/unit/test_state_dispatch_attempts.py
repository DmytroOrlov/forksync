import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from forksync.config import PreparedSnapshot
from forksync.errors import BlockedError, InvalidInputError
from forksync.ids import content_sha256, new_id
from forksync.state.persistence import Persistence


def make_run(persistence: Persistence, human_id: str = "dispatch-project") -> tuple[str, str]:
    project = persistence.repositories.create_project(human_id)
    redacted = "{}"
    prepared = PreparedSnapshot(
        scope="project",
        project_id=project.project_id,
        version=1,
        payload={},
        redacted_json=redacted,
        content_hash=content_sha256(redacted.encode()),
    )
    snapshot = persistence.repositories.create_config_snapshot(prepared)
    persistence.repositories.activate_config(project.project_id, snapshot.config_id)
    run = persistence.repositories.create_run(
        project.project_id, "main", snapshot.config_id
    )
    return project.project_id, run.run_id


class DispatchAttemptTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-dispatch-")
        self.state_path = Path(self.directory.name) / "state.db"
        self.persistence = Persistence(self.state_path).initialize()
        self.repositories = self.persistence.repositories
        self.journal = self.persistence.journal
        self.project_id, self.run_id = make_run(self.persistence)
        self.runtime = self.repositories.create_runtime_installation(
            installation_path="/independent/opencode",
            realpath="/independent/opencode",
            sha256="a" * 64,
            version="1.0",
        )
        self.profile = self.repositories.create_execution_profile(
            self.runtime.runtime_id,
            provider="provider",
            model="model",
            agent="implement",
            focus="enabled",
        )
        self.session_id = "session-alpha"
        self.repositories.create_agent_session(
            self.run_id,
            self.profile.execution_profile_id,
            self.runtime.runtime_id,
            "implementation",
            session_id=self.session_id,
        )
        self.creation_operation = self._complete_session_creation(self.session_id)

    def tearDown(self):
        self.directory.cleanup()

    def _complete_session_creation(self, session_id: str, run_id: str | None = None):
        operation = self.journal.intend(
            run_id or self.run_id,
            "session_create",
            session_id,
            "session_create",
            intent={"session_id": session_id},
            preconditions={"run_id": self.run_id},
            expected_old={"session": None},
            expected_new={"session": session_id},
        )
        self.journal.start(operation.operation_id)
        return self.journal.complete(
            operation.operation_id,
            observed={"session_id": session_id},
            result={"session_id": session_id, "status": "created"},
        )

    def _prepare(
        self,
        *,
        attempt_id: str | None = None,
        session_id: str | None = None,
        role: str = "implementation",
        kind: str = "implementation",
        request_hash: str | None = None,
        prior_session_state: dict | None = None,
        session_creation_operation_id: str | None = None,
        connection=None,
        assignment_id: str | None = None,
        assignment_version: int | None = None,
    ):
        return self.repositories.prepare_dispatch(
            self.run_id,
            self.profile.execution_profile_id,
            session_id or self.session_id,
            role=role,
            kind=kind,
            request_hash=request_hash or content_sha256(b"request-1"),
            requested_identity={
                "provider": "provider",
                "model": "model",
                "agent": "implement",
            },
            prior_session_state=prior_session_state or {},
            admission_identity={"request": "admitted"},
            session_creation_operation_id=session_creation_operation_id,
            attempt_id=attempt_id,
            assignment_id=assignment_id,
            assignment_version=assignment_version,
            connection=connection,
        )

    def test_prepare_close_reopen(self):
        attempt = self._prepare()
        self.assertEqual(attempt.phase, "prepared")
        self.assertEqual(attempt.execution_outcome, "not_sent")
        self.assertIsNone(attempt.boundary_crossed_at)
        self.assertEqual(
            attempt.session_creation_operation_id,
            self.creation_operation.operation_id,
        )
        reopened = Persistence(self.state_path)
        recovered = reopened.repositories.get_dispatch_attempt(attempt.attempt_id)
        self.assertEqual(recovered.phase, "prepared")
        self.assertEqual(recovered.request_hash, attempt.request_hash)

    def test_potentially_sent_is_durable_through_separate_connection(self):
        attempt = self._prepare()
        sent = self.repositories.mark_potentially_sent(attempt.attempt_id)
        self.assertEqual(sent.phase, "potentially_sent")
        self.assertEqual(sent.execution_outcome, "unknown")
        self.assertIsNotNone(sent.boundary_crossed_at)
        connection = sqlite3.connect(self.state_path)
        try:
            row = connection.execute(
                "SELECT phase, execution_outcome, boundary_crossed_at "
                "FROM dispatch_attempt WHERE attempt_id = ?",
                (attempt.attempt_id,),
            ).fetchone()
        finally:
            connection.close()
        self.assertEqual(row[0], "potentially_sent")
        self.assertEqual(row[1], "unknown")
        self.assertIsNotNone(row[2])

    def test_unresolved_possibly_sent_attempt_is_not_replay_safe(self):
        attempt = self._prepare()
        self.assertTrue(self.repositories.is_replay_safe(attempt.attempt_id))
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        self.assertFalse(self.repositories.is_replay_safe(attempt.attempt_id))
        with self.assertRaises(BlockedError) as raised:
            self.repositories.require_dispatch_eligible(attempt.attempt_id)
        self.assertEqual(raised.exception.code, "HOLD_ATTEMPT_NOT_REPLAY_SAFE")

    def test_ambiguous_session_creation_blocks_prepare(self):
        session_id = "session-beta"
        self.repositories.create_agent_session(
            self.run_id,
            self.profile.execution_profile_id,
            self.runtime.runtime_id,
            "implementation",
            session_id=session_id,
        )
        operation = self.journal.intend(
            self.run_id,
            "session_create",
            session_id,
            "session_create",
            intent={"session_id": session_id},
            preconditions={},
        )
        self.journal.start(operation.operation_id)
        self.journal.mark_ambiguous(
            operation.operation_id, observed={"outcome": "unknown"}
        )
        with self.assertRaises(BlockedError) as raised:
            self._prepare(session_id=session_id)
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_CREATION_UNRESOLVED"
        )

    def test_later_session_creation_ambiguity_blocks_dispatch_eligibility(self):
        attempt = self._prepare()
        extra = self.journal.intend(
            self.run_id,
            "session_create",
            self.session_id,
            "session_create",
            intent={"retry": True},
            preconditions={},
        )
        self.journal.start(extra.operation_id)
        self.journal.mark_ambiguous(extra.operation_id, observed={"outcome": "unknown"})
        with self.assertRaises(BlockedError) as raised:
            self.repositories.require_dispatch_eligible(attempt.attempt_id)
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_CREATION_UNRESOLVED"
        )

    def test_session_identity_must_be_reconciled_before_prepare(self):
        session_id = "session-unreconciled"
        self.repositories.create_agent_session(
            self.run_id,
            self.profile.execution_profile_id,
            self.runtime.runtime_id,
            "planning",
            session_id=session_id,
        )
        with self.assertRaises(BlockedError) as raised:
            self._prepare(session_id=session_id, role="planning", kind="planning")
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_CREATION_NOT_RECONCILED"
        )

    def test_invalid_session_and_attempt_identity_are_rejected(self):
        with self.assertRaises(InvalidInputError) as raised:
            self._prepare(session_id="session-does-not-exist")
        self.assertEqual(raised.exception.code, "SESSION_UNKNOWN")
        with self.assertRaises(InvalidInputError):
            self.repositories.get_dispatch_attempt("dsp_" + "0" * 32)

    def test_caller_supplied_session_id_is_not_idempotency_proof(self):
        with self.assertRaises(InvalidInputError) as raised:
            self._prepare(
                session_creation_operation_id=new_id("op"),
            )
        self.assertEqual(
            raised.exception.code, "SESSION_CREATION_OPERATION_UNKNOWN"
        )

    def test_definite_pre_boundary_failure(self):
        attempt = self._prepare()
        failed = self.repositories.fail_before_boundary(
            attempt.attempt_id, result={"reason": "validation precondition"}
        )
        self.assertEqual(failed.phase, "failed")
        self.assertEqual(failed.execution_outcome, "not_sent")
        self.assertIsNotNone(failed.observed_at)
        with self.assertRaises(InvalidInputError):
            self.repositories.mark_potentially_sent(attempt.attempt_id)

    def test_observed_external_failure_is_an_outcome_not_a_phase_failure(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        observed = self.repositories.observe_terminal(
            attempt.attempt_id,
            execution_outcome="failed",
            http_status=500,
            result={"error": "server"},
            evidence={"attempt_id": attempt.attempt_id},
        )
        self.assertEqual(observed.phase, "terminal_observed")
        self.assertEqual(observed.execution_outcome, "failed")
        reconciled = self.repositories.reconcile(attempt.attempt_id)
        self.assertEqual(reconciled.phase, "reconciled")
        self.assertEqual(reconciled.execution_outcome, "failed")

    def test_ambiguous_attempt_is_reconciled_by_later_evidence(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        ambiguous = self.repositories.mark_ambiguous(
            attempt.attempt_id, result={"boundary": "unknown"}
        )
        self.assertEqual(ambiguous.phase, "ambiguous")
        self.assertEqual(ambiguous.execution_outcome, "unknown")
        self.assertFalse(self.repositories.is_replay_safe(attempt.attempt_id))
        terminal = self.repositories.observe_terminal(
            attempt.attempt_id,
            execution_outcome="completed",
            http_status=200,
            evidence={"attempt_id": attempt.attempt_id},
        )
        self.assertEqual(terminal.phase, "terminal_observed")
        reconciled = self.repositories.reconcile(
            attempt.attempt_id, result={"evidence": "late"}
        )
        self.assertEqual(reconciled.phase, "reconciled")
        self.assertEqual(reconciled.execution_outcome, "completed")

    def test_stale_prior_turn_evidence_is_rejected(self):
        first = self._prepare(request_hash=content_sha256(b"turn-1"))
        self.repositories.mark_potentially_sent(first.attempt_id)
        self.repositories.observe_terminal(
            first.attempt_id,
            execution_outcome="completed",
            evidence={"attempt_id": first.attempt_id},
        )
        self.repositories.reconcile(first.attempt_id)

        second = self._prepare(
            request_hash=content_sha256(b"turn-2"),
            prior_session_state={
                "last_turn_attempt_id": first.attempt_id,
                "last_request_hash": first.request_hash,
            },
        )
        self.repositories.mark_potentially_sent(second.attempt_id)
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.observe_terminal(
                second.attempt_id,
                execution_outcome="completed",
                evidence={"request_hash": first.request_hash},
            )
        self.assertEqual(raised.exception.code, "DISPATCH_STALE_EVIDENCE")
        self.assertEqual(
            self.repositories.get_dispatch_attempt(second.attempt_id).phase,
            "potentially_sent",
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.observe_terminal(
                second.attempt_id,
                execution_outcome="completed",
                evidence={"attempt_id": first.attempt_id},
            )
        self.assertEqual(raised.exception.code, "DISPATCH_STALE_EVIDENCE")

    def test_reconciled_identity_and_result_cannot_be_replaced(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        self.repositories.observe_terminal(
            attempt.attempt_id,
            execution_outcome="completed",
            result={"value": 1},
        )
        self.repositories.reconcile(attempt.attempt_id, result={"value": 2})
        with self.assertRaises(InvalidInputError):
            self.repositories.reconcile(attempt.attempt_id, result={"value": 3})
        with self.assertRaises(sqlite3.IntegrityError):
            with self.persistence.transaction() as connection:
                connection.execute(
                    "UPDATE dispatch_attempt SET result_json = ? WHERE attempt_id = ?",
                    ('{"value":9}', attempt.attempt_id),
                )
        with self.assertRaises(sqlite3.IntegrityError):
            with self.persistence.transaction() as connection:
                connection.execute(
                    "UPDATE dispatch_attempt SET request_hash = ? WHERE attempt_id = ?",
                    ("0" * 64, attempt.attempt_id),
                )

    def test_nullable_assignment_correlation_for_planning_and_review(self):
        planning = self._prepare(role="planning", kind="planning")
        review = self._prepare(role="review", kind="review")
        self.assertIsNone(planning.assignment_id)
        self.assertIsNone(planning.assignment_version)
        self.assertIsNone(review.assignment_id)
        with self.assertRaises(InvalidInputError) as raised:
            self._prepare(assignment_id="assignment-1")
        self.assertEqual(
            raised.exception.code, "DISPATCH_ASSIGNMENT_CORRELATION"
        )

    def test_continuation_uses_a_new_attempt_identity(self):
        first = self._prepare()
        self.repositories.mark_potentially_sent(first.attempt_id)
        self.repositories.observe_terminal(
            first.attempt_id,
            execution_outcome="completed",
            evidence={"attempt_id": first.attempt_id},
        )
        self.repositories.reconcile(first.attempt_id)
        second = self._prepare(
            request_hash=content_sha256(b"continuation"),
            prior_session_state={
                "last_turn_attempt_id": first.attempt_id,
                "last_request_hash": first.request_hash,
            },
        )
        self.assertNotEqual(first.attempt_id, second.attempt_id)
        self.assertEqual(second.session_id, first.session_id)
        self.assertEqual(second.phase, "prepared")

    def test_rollback_leaves_prior_valid_state(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        before = self.repositories.get_dispatch_attempt(attempt.attempt_id)
        with self.assertRaises(RuntimeError):
            with self.persistence.transaction() as connection:
                self._prepare(
                    attempt_id=new_id("dsp"),
                    request_hash=content_sha256(b"rolled-back"),
                    connection=connection,
                )
                raise RuntimeError("abort")
        self.assertEqual(
            self.repositories.get_dispatch_attempt(attempt.attempt_id).phase,
            before.phase,
        )
        self.assertEqual(
            len(self.repositories.list_dispatch_attempts(self.run_id)), 1
        )

    def test_invalid_transition_paths_are_rejected(self):
        attempt = self._prepare()
        with self.assertRaises(InvalidInputError):
            self.repositories.observe_terminal(
                attempt.attempt_id, execution_outcome="completed"
            )
        with self.assertRaises(InvalidInputError):
            self.repositories.mark_ambiguous(attempt.attempt_id)
        self.repositories.fail_before_boundary(attempt.attempt_id)
        with self.assertRaises(InvalidInputError):
            self.repositories.reconcile(attempt.attempt_id)
        with self.assertRaises(InvalidInputError):
            self.repositories.mark_ambiguous(attempt.attempt_id)
