import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from forksync.errors import BlockedError, InvalidInputError
from forksync.ids import content_sha256, new_id
from forksync.state.persistence import Persistence
from tests.fixtures.configuration import create_project_run


class DispatchAttemptTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-dispatch-")
        self.state_path = Path(self.directory.name) / "state.db"
        self.persistence = Persistence(self.state_path).initialize()
        self.repositories = self.persistence.repositories
        self.journal = self.persistence.journal
        fixture = create_project_run(self.persistence, "dispatch-project")
        self.project_id = fixture.project_id
        self.run_id = fixture.run_id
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

    def _create_role_session(self, role: str, session_id: str | None = None):
        identifier = session_id or f"session-{role}"
        self.repositories.create_agent_session(
            self.run_id,
            self.profile.execution_profile_id,
            self.runtime.runtime_id,
            role,
            session_id=identifier,
        )
        return identifier, self._complete_session_creation(identifier)

    def _terminal_evidence(
        self,
        attempt,
        *,
        terminal_id: str = "terminal-1",
        outcome: str = "completed",
        **overrides,
    ):
        evidence = {
            "attempt_id": attempt.attempt_id,
            "request_hash": attempt.request_hash,
            "session_id": attempt.session_id,
            "terminal_observation_id": terminal_id,
            "outcome": outcome,
        }
        prior = json.loads(attempt.prior_session_state_json or "{}")
        if prior.get("last_turn_attempt_id") is not None:
            evidence["prior_attempt_id"] = prior["last_turn_attempt_id"]
        admission = json.loads(attempt.admission_identity_json or "{}")
        if admission:
            evidence["admission_identity"] = admission
        evidence.update(overrides)
        return evidence

    def _admission_evidence(self, attempt):
        return {
            "attempt_id": attempt.attempt_id,
            "request_hash": attempt.request_hash,
            "session_id": attempt.session_id,
        }

    def _prepare(
        self,
        *,
        attempt_id: str | None = None,
        session_id: str | None = None,
        execution_profile_id: str | None = None,
        role: str = "implementation",
        kind: str = "implementation",
        request_hash: str | None = None,
        prior_session_state: dict | None = None,
        requested_identity: dict | None = None,
        session_creation_operation_id: str | None = None,
        connection=None,
        assignment_id: str | None = None,
        assignment_version: int | None = None,
    ):
        return self.repositories.prepare_dispatch(
            self.run_id,
            execution_profile_id or self.profile.execution_profile_id,
            session_id or self.session_id,
            role=role,
            kind=kind,
            request_hash=request_hash or content_sha256(b"request-1"),
            requested_identity=requested_identity
            or {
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
            evidence=self._terminal_evidence(
                attempt, terminal_id="terminal-failure", outcome="failed"
            ),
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
            evidence=self._terminal_evidence(
                attempt, terminal_id="terminal-ambiguous"
            ),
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
            evidence=self._terminal_evidence(
                first, terminal_id="terminal-first"
            ),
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
                evidence=self._terminal_evidence(
                    second,
                    terminal_id="terminal-second",
                    request_hash=first.request_hash,
                ),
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
                evidence=self._terminal_evidence(
                    second,
                    terminal_id="terminal-second",
                    attempt_id=first.attempt_id,
                ),
            )
        self.assertEqual(raised.exception.code, "DISPATCH_STALE_EVIDENCE")

    def test_reconciled_identity_and_result_cannot_be_replaced(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        self.repositories.observe_terminal(
            attempt.attempt_id,
            execution_outcome="completed",
            result={"value": 1},
            evidence=self._terminal_evidence(
                attempt, terminal_id="terminal-reconciled"
            ),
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
        planning_session, _ = self._create_role_session("planning")
        review_session, _ = self._create_role_session("review")
        planning = self._prepare(
            session_id=planning_session, role="planning", kind="planning"
        )
        review = self._prepare(
            session_id=review_session, role="review", kind="review"
        )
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
            evidence=self._terminal_evidence(
                first, terminal_id="terminal-continuation"
            ),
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

    def test_role_mismatch_and_kind_role_combinations_rejected(self):
        with self.assertRaises(InvalidInputError) as raised:
            self._prepare(role="review", kind="review")
        self.assertEqual(
            raised.exception.code, "DISPATCH_SESSION_ROLE_MISMATCH"
        )
        with self.assertRaises(InvalidInputError) as raised:
            self._prepare(role="planning", kind="review")
        self.assertEqual(raised.exception.code, "DISPATCH_ROLE_KIND")
        validation = self._prepare(
            role="implementation", kind="validation_feedback"
        )
        self.assertEqual(validation.kind, "validation_feedback")
        with self.assertRaises(InvalidInputError) as raised:
            self._prepare(role="planning", kind="validation_feedback")
        self.assertEqual(raised.exception.code, "DISPATCH_ROLE_KIND")

    def test_requested_identity_mismatch_rejected(self):
        with self.assertRaises(InvalidInputError) as raised:
            self._prepare(requested_identity={"model": "different-model"})
        self.assertEqual(raised.exception.code, "DISPATCH_IDENTITY_MISMATCH")

    def test_unresolved_session_creation_after_prepare_blocks_send(self):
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
        self.journal.mark_ambiguous(
            extra.operation_id, observed={"outcome": "unknown"}
        )
        with self.assertRaises(BlockedError) as raised:
            self.repositories.mark_potentially_sent(attempt.attempt_id)
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_CREATION_UNRESOLVED"
        )
        current = self.repositories.get_dispatch_attempt(attempt.attempt_id)
        self.assertEqual(current.phase, "prepared")
        self.assertEqual(current.execution_outcome, "not_sent")
        self.assertIsNone(current.boundary_crossed_at)

    def test_competing_same_session_send_blocked_across_connections(self):
        first = self._prepare(request_hash=content_sha256(b"competing-1"))
        second = self._prepare(request_hash=content_sha256(b"competing-2"))
        first_connection = Persistence(self.state_path)
        second_connection = Persistence(self.state_path)
        first_connection.repositories.mark_potentially_sent(first.attempt_id)
        with self.assertRaises(BlockedError) as raised:
            second_connection.repositories.mark_potentially_sent(second.attempt_id)
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_ATTEMPT_UNRESOLVED"
        )
        current = second_connection.repositories.get_dispatch_attempt(
            second.attempt_id
        )
        self.assertEqual(current.phase, "prepared")
        self.assertEqual(current.execution_outcome, "not_sent")

    def test_terminal_unreconciled_attempt_blocks_send_until_reconciled(self):
        first = self._prepare(request_hash=content_sha256(b"turn-a"))
        self.repositories.mark_potentially_sent(first.attempt_id)
        self.repositories.observe_terminal(
            first.attempt_id,
            execution_outcome="completed",
            evidence=self._terminal_evidence(
                first, terminal_id="terminal-turn-a"
            ),
        )
        second = self._prepare(
            request_hash=content_sha256(b"turn-b"),
            prior_session_state={
                "last_turn_attempt_id": first.attempt_id,
                "last_request_hash": first.request_hash,
            },
        )
        with self.assertRaises(BlockedError) as raised:
            self.repositories.mark_potentially_sent(second.attempt_id)
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_ATTEMPT_UNRESOLVED"
        )
        self.repositories.reconcile(first.attempt_id)
        sent = self.repositories.mark_potentially_sent(second.attempt_id)
        self.assertEqual(sent.phase, "potentially_sent")

    def test_stale_prior_baseline_after_prepare_is_rejected(self):
        first = self._prepare(request_hash=content_sha256(b"baseline-a"))
        stale = self._prepare(request_hash=content_sha256(b"baseline-b"))
        self.repositories.mark_potentially_sent(first.attempt_id)
        self.repositories.observe_terminal(
            first.attempt_id,
            execution_outcome="completed",
            evidence=self._terminal_evidence(
                first, terminal_id="terminal-baseline-a"
            ),
        )
        self.repositories.reconcile(first.attempt_id)
        with self.assertRaises(BlockedError) as raised:
            self.repositories.mark_potentially_sent(stale.attempt_id)
        self.assertEqual(
            raised.exception.code, "DISPATCH_STALE_PRIOR_SESSION"
        )
        self.assertEqual(
            self.repositories.get_dispatch_attempt(stale.attempt_id).phase,
            "prepared",
        )
        fresh = self._prepare(
            request_hash=content_sha256(b"baseline-c"),
            prior_session_state={
                "last_turn_attempt_id": first.attempt_id,
                "last_request_hash": first.request_hash,
            },
        )
        self.assertEqual(
            self.repositories.mark_potentially_sent(fresh.attempt_id).phase,
            "potentially_sent",
        )

    def test_separate_authorized_role_sessions_are_independently_usable(self):
        planning_session, _ = self._create_role_session("planning")
        review_session, _ = self._create_role_session("review")
        planning = self._prepare(
            session_id=planning_session,
            role="planning",
            kind="planning",
            request_hash=content_sha256(b"planning-send"),
        )
        review = self._prepare(
            session_id=review_session,
            role="review",
            kind="review",
            request_hash=content_sha256(b"review-send"),
        )
        self.assertEqual(
            self.repositories.mark_potentially_sent(planning.attempt_id).phase,
            "potentially_sent",
        )
        self.assertEqual(
            self.repositories.mark_potentially_sent(review.attempt_id).phase,
            "potentially_sent",
        )

    def test_terminal_evidence_is_required_and_empty_is_rejected(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        for evidence in (None, {}, {"attempt_id": attempt.attempt_id}):
            with self.assertRaises(InvalidInputError) as raised:
                self.repositories.observe_terminal(
                    attempt.attempt_id,
                    execution_outcome="completed",
                    evidence=evidence,
                )
            self.assertEqual(
                raised.exception.code, "DISPATCH_TERMINAL_EVIDENCE_REQUIRED"
            )
            self.assertEqual(
                self.repositories.get_dispatch_attempt(attempt.attempt_id).phase,
                "potentially_sent",
            )

    def test_failed_redirect_and_informational_http_do_not_admit(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        for status in (500, 401, 302, 101):
            with self.assertRaises(InvalidInputError) as raised:
                self.repositories.observe_admission(
                    attempt.attempt_id,
                    http_status=status,
                    evidence=self._admission_evidence(attempt),
                )
            self.assertEqual(raised.exception.code, "DISPATCH_ADMISSION_HTTP")
            current = self.repositories.get_dispatch_attempt(attempt.attempt_id)
            self.assertEqual(current.phase, "potentially_sent")
            self.assertEqual(current.execution_outcome, "unknown")
            self.assertFalse(self.repositories.is_replay_safe(attempt.attempt_id))
        admitted = self.repositories.observe_admission(
            attempt.attempt_id,
            http_status=204,
            evidence=self._admission_evidence(attempt),
        )
        self.assertEqual(admitted.phase, "potentially_sent")
        self.assertEqual(admitted.execution_outcome, "admitted")
        with self.assertRaises(InvalidInputError):
            self.repositories.reconcile(attempt.attempt_id)

    def test_admission_without_http_requires_current_attempt_evidence(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.observe_admission(attempt.attempt_id)
        self.assertEqual(
            raised.exception.code, "DISPATCH_ADMISSION_EVIDENCE_REQUIRED"
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.observe_admission(
                attempt.attempt_id,
                evidence={"attempt_id": attempt.attempt_id},
            )
        self.assertEqual(
            raised.exception.code, "DISPATCH_ADMISSION_EVIDENCE_REQUIRED"
        )
        admitted = self.repositories.observe_admission(
            attempt.attempt_id,
            evidence=self._admission_evidence(attempt),
        )
        self.assertEqual(admitted.execution_outcome, "admitted")
        self.assertEqual(admitted.phase, "potentially_sent")

    def test_terminal_evidence_requires_matching_stored_admission_identity(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        self.repositories.observe_admission(
            attempt.attempt_id,
            http_status=204,
            evidence=self._admission_evidence(attempt),
        )
        missing = self._terminal_evidence(attempt, terminal_id="terminal-missing")
        missing.pop("admission_identity")
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.observe_terminal(
                attempt.attempt_id,
                execution_outcome="completed",
                evidence=missing,
            )
        self.assertEqual(raised.exception.code, "DISPATCH_STALE_EVIDENCE")
        mismatched = self._terminal_evidence(
            attempt,
            terminal_id="terminal-mismatched",
            admission_identity={"request": "different"},
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.observe_terminal(
                attempt.attempt_id,
                execution_outcome="completed",
                evidence=mismatched,
            )
        self.assertEqual(raised.exception.code, "DISPATCH_STALE_EVIDENCE")
        observed = self.repositories.observe_terminal(
            attempt.attempt_id,
            execution_outcome="completed",
            evidence=self._terminal_evidence(
                attempt, terminal_id="terminal-correct"
            ),
        )
        self.assertEqual(observed.phase, "terminal_observed")

    def test_existing_admission_fact_survives_ambiguity(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        self.repositories.observe_admission(
            attempt.attempt_id,
            http_status=204,
            evidence=self._admission_evidence(attempt),
        )
        ambiguous = self.repositories.mark_ambiguous(
            attempt.attempt_id, result={"boundary": "unknown"}
        )
        self.assertEqual(ambiguous.phase, "ambiguous")
        self.assertEqual(ambiguous.execution_outcome, "admitted")
        terminal = self.repositories.observe_terminal(
            attempt.attempt_id,
            execution_outcome="completed",
            evidence=self._terminal_evidence(
                attempt, terminal_id="terminal-after-admission"
            ),
        )
        self.assertEqual(terminal.execution_outcome, "completed")

    def test_admission_is_not_terminal_completion(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        admitted = self.repositories.observe_admission(
            attempt.attempt_id,
            http_status=204,
            evidence={
                "attempt_id": attempt.attempt_id,
                "request_hash": attempt.request_hash,
                "session_id": attempt.session_id,
            },
        )
        self.assertEqual(admitted.phase, "potentially_sent")
        self.assertEqual(admitted.execution_outcome, "admitted")
        self.assertEqual(admitted.http_status, 204)
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.reconcile(attempt.attempt_id)
        self.assertEqual(raised.exception.code, "DISPATCH_INVALID_TRANSITION")
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.observe_terminal(
                attempt.attempt_id,
                execution_outcome="admitted",
                evidence=self._terminal_evidence(attempt),
            )
        self.assertEqual(raised.exception.code, "DISPATCH_TERMINAL_OUTCOME")

    def test_terminal_correlation_negative_controls(self):
        attempt = self._prepare()
        self.repositories.mark_potentially_sent(attempt.attempt_id)
        cases = [
            (self._terminal_evidence(attempt, attempt_id="dsp_" + "0" * 32), "DISPATCH_STALE_EVIDENCE"),
            (self._terminal_evidence(attempt, request_hash="0" * 64), "DISPATCH_STALE_EVIDENCE"),
            (self._terminal_evidence(attempt, session_id="other-session"), "DISPATCH_STALE_EVIDENCE"),
            (self._terminal_evidence(attempt, outcome="failed"), "DISPATCH_TERMINAL_OUTCOME_MISMATCH"),
        ]
        for evidence, expected_code in cases:
            with self.assertRaises(InvalidInputError) as raised:
                self.repositories.observe_terminal(
                    attempt.attempt_id,
                    execution_outcome="completed",
                    evidence=evidence,
                )
            self.assertEqual(raised.exception.code, expected_code)
            self.assertEqual(
                self.repositories.get_dispatch_attempt(attempt.attempt_id).phase,
                "potentially_sent",
            )

    def test_reused_terminal_observation_identity_is_rejected(self):
        first = self._prepare(request_hash=content_sha256(b"terminal-a"))
        self.repositories.mark_potentially_sent(first.attempt_id)
        self.repositories.observe_terminal(
            first.attempt_id,
            execution_outcome="completed",
            evidence=self._terminal_evidence(
                first, terminal_id="terminal-shared"
            ),
        )
        self.repositories.reconcile(first.attempt_id)
        second = self._prepare(
            request_hash=content_sha256(b"terminal-b"),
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
                evidence=self._terminal_evidence(
                    second, terminal_id="terminal-shared"
                ),
            )
        self.assertEqual(raised.exception.code, "DISPATCH_STALE_EVIDENCE")
        self.assertEqual(
            self.repositories.get_dispatch_attempt(second.attempt_id).phase,
            "potentially_sent",
        )

    def test_ambiguous_session_creation_recovered_after_restart(self):
        session_id = "session-recovered"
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
            "requested-session-correlation",
            "session_create",
            intent={"requested_session": session_id},
            preconditions={},
        )
        self.journal.start(operation.operation_id)
        self.journal.mark_ambiguous(
            operation.operation_id, observed={"outcome": "unknown"}
        )
        reopened = Persistence(self.state_path)
        self.assertEqual(
            reopened.journal.get(operation.operation_id).state, "ambiguous"
        )
        with self.assertRaises(BlockedError) as raised:
            reopened.repositories.prepare_dispatch(
                self.run_id,
                self.profile.execution_profile_id,
                session_id,
                role="implementation",
                kind="implementation",
                request_hash=content_sha256(b"recovered"),
                requested_identity={"model": "model"},
                prior_session_state={},
                admission_identity={"request": "admitted"},
            )
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_CREATION_UNRESOLVED"
        )
        completed = reopened.journal.complete(
            operation.operation_id,
            observed={"session_id": session_id},
            result={"session_id": session_id, "status": "created"},
        )
        attempt = reopened.repositories.prepare_dispatch(
            self.run_id,
            self.profile.execution_profile_id,
            session_id,
            role="implementation",
            kind="implementation",
            request_hash=content_sha256(b"recovered"),
            requested_identity={"model": "model"},
            prior_session_state={},
            admission_identity={"request": "admitted"},
        )
        self.assertEqual(
            attempt.session_creation_operation_id, completed.operation_id
        )
        self.assertEqual(
            reopened.repositories.mark_potentially_sent(attempt.attempt_id).phase,
            "potentially_sent",
        )

    def test_nested_session_identity_is_not_creation_correlation(self):
        session_id = "session-nested"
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
            intent={"requested_session": session_id},
            preconditions={},
        )
        self.journal.start(operation.operation_id)
        self.journal.complete(
            operation.operation_id,
            observed={"nested": {"session_id": session_id}},
            result={"nested": {"session_id": session_id}},
        )
        with self.assertRaises(BlockedError) as raised:
            self._prepare(session_id=session_id)
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_CREATION_NOT_RECONCILED"
        )

    def test_subject_identity_without_actual_evidence_is_rejected(self):
        session_id = "session-subject-only"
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
        self.journal.complete(
            operation.operation_id, observed={}, result={"status": "requested"}
        )
        with self.assertRaises(BlockedError) as raised:
            self._prepare(session_id=session_id)
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_CREATION_NOT_RECONCILED"
        )

    def test_contradictory_session_creation_identities_are_rejected(self):
        session_id = "session-contradictory"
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
        self.journal.complete(
            operation.operation_id,
            observed={"session_id": session_id},
            result={"session_id": "different-actual-session"},
        )
        with self.assertRaises(BlockedError) as raised:
            self._prepare(session_id=session_id)
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_CREATION_CONTRADICTORY"
        )

    def test_unrelated_run_cannot_satisfy_session_creation(self):
        session_id = "session-other-run"
        self.repositories.create_agent_session(
            self.run_id,
            self.profile.execution_profile_id,
            self.runtime.runtime_id,
            "implementation",
            session_id=session_id,
        )
        other_run_id = create_project_run(
            self.persistence, "unrelated-project"
        ).run_id
        operation = self.journal.intend(
            other_run_id,
            "session_create",
            session_id,
            "session_create",
            intent={"session_id": session_id},
            preconditions={},
        )
        self.journal.start(operation.operation_id)
        self.journal.complete(
            operation.operation_id,
            observed={"session_id": session_id},
            result={"session_id": session_id},
        )
        with self.assertRaises(BlockedError) as raised:
            self._prepare(session_id=session_id)
        self.assertEqual(
            raised.exception.code, "HOLD_SESSION_CREATION_NOT_RECONCILED"
        )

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
