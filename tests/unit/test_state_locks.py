import json
import tempfile
import unittest
from pathlib import Path

from forksync.errors import BlockedError, InvalidInputError, SecurityFailure
from forksync.ids import content_sha256
from forksync.state.db import now_ms
from forksync.state.locks import (
    LeaseObservation,
    LeaseManager,
    ProcessObservation,
    canonical_resource_key,
)
from forksync.state.persistence import Persistence
from tests.fixtures.configuration import create_project_run
from tests.fixtures.git_repo import create_git_repo


def make_project_run(persistence: Persistence, human_id: str = "lease-project"):
    fixture = create_project_run(persistence, human_id)
    return fixture.project_id, fixture.run_id


class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-leases-")
        self.root = Path(self.directory.name).resolve()
        self.state_path = self.root / "state.db"
        self.persistence = Persistence(self.state_path).initialize()
        self.repositories = self.persistence.repositories
        self.project_id, self.run_id = make_project_run(self.persistence)
        self.leases = LeaseManager(self.persistence.database)
        self.resource = self.root / "repository"
        self.resource.mkdir()

    def tearDown(self):
        self.directory.cleanup()

    def _acquire(self, *, manager=None, resource=None, pid=111, start="start-111", ttl=60000, children=()):
        return (manager or self.leases).acquire(
            resource or self.resource,
            self.project_id,
            run_id=self.run_id,
            owner_pid=pid,
            owner_start=start,
            ttl_ms=ttl,
            child_observations=children,
        )

    def _start_operation(self, state: str = "started"):
        operation = self.persistence.journal.intend(
            self.run_id,
            "git",
            "lease-operation-subject",
            "rebase",
            intent={"action": "rebase"},
            preconditions={"clean": True},
        )
        if state in {"started", "ambiguous"}:
            self.persistence.journal.start(operation.operation_id)
        if state == "ambiguous":
            self.persistence.journal.mark_ambiguous(
                operation.operation_id, observed={"timeout": True}
            )
        return self.persistence.journal.get(operation.operation_id)

    def _unreconciled_dispatch(self):
        runtime = self.repositories.create_runtime_installation(
            installation_path="/lease-runtime",
            realpath="/lease-runtime",
            sha256="a" * 64,
            version="1.0",
        )
        profile = self.repositories.create_execution_profile(
            runtime.runtime_id,
            provider="provider",
            model="model",
            agent="implement",
            focus="enabled",
        )
        session_id = "lease-dispatch-session"
        self.repositories.create_agent_session(
            self.run_id,
            profile.execution_profile_id,
            runtime.runtime_id,
            "implementation",
            session_id=session_id,
        )
        operation = self.persistence.journal.intend(
            self.run_id,
            "session_create",
            session_id,
            "session_create",
            intent={"session_id": session_id},
            preconditions={},
        )
        self.persistence.journal.start(operation.operation_id)
        self.persistence.journal.complete(
            operation.operation_id,
            observed={"session_id": session_id},
            result={"session_id": session_id, "status": "created"},
        )
        attempt = self.repositories.prepare_dispatch(
            self.run_id,
            profile.execution_profile_id,
            session_id,
            role="implementation",
            kind="implementation",
            request_hash=content_sha256(b"lease-dispatch"),
            requested_identity={"model": "model"},
            prior_session_state={},
            admission_identity={"request": "admitted"},
        )
        return self.repositories.mark_potentially_sent(attempt.attempt_id)

    def test_first_lease_is_acquired(self):
        lease = self._acquire()
        self.assertEqual(lease.status, "active")
        self.assertEqual(lease.owner_pid, 111)
        self.assertEqual(lease.owner_start, "start-111")
        self.assertEqual(lease.project_id, self.project_id)
        self.assertEqual(lease.run_id, self.run_id)
        self.assertGreater(lease.expires_at, lease.acquired_at)

    def test_duplicate_concurrent_lease_is_rejected(self):
        self._acquire()
        with self.assertRaises(BlockedError) as raised:
            self._acquire(pid=222, start="start-222")
        self.assertEqual(raised.exception.code, "LEASE_HELD")

    def test_two_actual_database_connections_cannot_both_acquire(self):
        first = Persistence(self.state_path)
        second = Persistence(self.state_path)
        first_lease = LeaseManager(first.database).acquire(
            self.resource,
            self.project_id,
            run_id=self.run_id,
            owner_pid=111,
            owner_start="start-111",
        )
        with self.assertRaises(BlockedError):
            LeaseManager(second.database).acquire(
                self.resource,
                self.project_id,
                run_id=self.run_id,
                owner_pid=222,
                owner_start="start-222",
            )
        self.assertEqual(
            first.leases.get(first_lease.lease_id).owner_pid, 111
        )

    def test_expiry_alone_does_not_authorize_takeover(self):
        lease = self._acquire()
        with self.persistence.transaction() as connection:
            connection.execute(
                "UPDATE lock_lease SET expires_at = ? WHERE lease_id = ?",
                (now_ms() - 1000, lease.lease_id),
            )
        with self.assertRaises(BlockedError) as raised:
            self._acquire(pid=222, start="start-222")
        self.assertEqual(raised.exception.code, "LEASE_HELD")

    def test_dead_owner_plus_surviving_child_does_not_authorize_takeover(self):
        lease = self._acquire()
        result = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(ProcessObservation(222, "child-start", True),),
                external_operations_resolved=True,
            ),
        )
        self.assertFalse(result.released)
        self.assertIn("child_active:222", result.reasons)
        with self.assertRaises(BlockedError):
            self._acquire(pid=333, start="start-333")

    def test_unknown_observations_remain_blocking(self):
        lease = self._acquire()
        unknown_owner = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=None,
                external_operations_resolved=True,
            ),
        )
        self.assertFalse(unknown_owner.released)
        self.assertIn("owner_unknown", unknown_owner.reasons)
        with self.assertRaises(BlockedError):
            self._acquire(pid=222, start="start-222")

        unknown_child = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(ProcessObservation(222, "child-start", None),),
                external_operations_resolved=True,
            ),
        )
        self.assertFalse(unknown_child.released)
        self.assertIn("child_unknown:222", unknown_child.reasons)
        with self.assertRaises(BlockedError):
            self._acquire(pid=333, start="start-333")

    def test_dead_owner_alone_is_not_sufficient(self):
        lease = self._acquire()
        result = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                external_operations_resolved=None,
            ),
        )
        self.assertFalse(result.released)
        self.assertIn("external_operations_unresolved", result.reasons)
        with self.assertRaises(BlockedError):
            self._acquire(pid=222, start="start-222")

    def test_wrong_owner_cannot_release_or_reconcile(self):
        lease = self._acquire()
        with self.assertRaises(SecurityFailure) as raised:
            self.leases.release(
                lease.lease_id,
                owner_pid=999,
                owner_start="different",
                observation=LeaseObservation(
                    owner_pid=999,
                    owner_start="different",
                    owner_active=True,
                    external_operations_resolved=True,
                ),
            )
        self.assertEqual(raised.exception.code, "LEASE_OWNER_MISMATCH")
        with self.assertRaises(SecurityFailure) as raised:
            self.leases.reconcile(
                lease.lease_id,
                LeaseObservation(
                    owner_pid=999,
                    owner_start="different",
                    owner_active=False,
                    external_operations_resolved=True,
                ),
            )
        self.assertEqual(raised.exception.code, "LEASE_OWNER_MISMATCH")

    def test_pid_reuse_is_not_the_same_owner(self):
        lease = self._acquire()
        with self.assertRaises(SecurityFailure) as raised:
            self.leases.reconcile(
                lease.lease_id,
                LeaseObservation(
                    owner_pid=111,
                    owner_start="reused-pid-start",
                    owner_active=False,
                    external_operations_resolved=True,
                ),
            )
        self.assertEqual(raised.exception.code, "LEASE_OWNER_MISMATCH")
        self.assertEqual(self.leases.get(lease.lease_id).status, "active")

    def test_recorded_safe_reconciliation_permits_takeover(self):
        lease = self._acquire()
        result = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(),
                external_operations_resolved=True,
            ),
        )
        self.assertTrue(result.released)
        self.assertEqual(result.lease.status, "released")
        self.assertIsNotNone(result.lease.reconciled_at)
        takeover = self._acquire(pid=222, start="start-222")
        self.assertEqual(takeover.owner_pid, 222)
        self.assertNotEqual(takeover.lease_id, lease.lease_id)
        self.assertEqual(takeover.status, "active")

    def test_owner_can_release_directly(self):
        lease = self._acquire()
        released = self.leases.release(
            lease.lease_id,
            owner_pid=111,
            owner_start="start-111",
            observation=LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=True,
                external_operations_resolved=True,
            ),
        )
        self.assertEqual(released.status, "released")
        replacement = self._acquire(pid=222, start="start-222")
        self.assertEqual(replacement.owner_pid, 222)

    def test_restart_preserves_ownership(self):
        lease = self._acquire()
        reopened = Persistence(self.state_path)
        recovered = LeaseManager(reopened.database).get(lease.lease_id)
        self.assertEqual(recovered.status, "active")
        self.assertEqual(recovered.owner_pid, 111)
        with self.assertRaises(BlockedError):
            LeaseManager(reopened.database).acquire(
                self.resource,
                self.project_id,
                run_id=self.run_id,
                owner_pid=222,
                owner_start="start-222",
            )

    def test_recorded_active_child_omitted_from_observation_blocks_release(self):
        child = ProcessObservation(222, "child-start", True)
        lease = self._acquire(children=(child,))
        result = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(),
                external_operations_resolved=True,
            ),
        )
        self.assertFalse(result.released)
        self.assertIn("child_unobserved:222", result.reasons)
        stored = json.loads(result.lease.child_observations_json)
        self.assertEqual(stored[0]["pid"], 222)
        self.assertEqual(stored[0]["process_start"], "child-start")
        with self.assertRaises(BlockedError):
            self._acquire(pid=333, start="start-333")

    def test_repeated_incomplete_observation_cannot_erase_child(self):
        child = ProcessObservation(222, "child-start", True)
        lease = self._acquire(children=(child,))
        for _ in range(2):
            result = self.leases.reconcile(
                lease.lease_id,
                LeaseObservation(
                    owner_pid=111,
                    owner_start="start-111",
                    owner_active=False,
                    children=(),
                    external_operations_resolved=True,
                ),
            )
            self.assertFalse(result.released)
            self.assertIn("child_unobserved:222", result.reasons)
            stored = json.loads(result.lease.child_observations_json)
            self.assertEqual(stored[0]["pid"], 222)

    def test_matching_inactive_child_resolves_retained_identity(self):
        child = ProcessObservation(222, "child-start", True)
        lease = self._acquire(children=(child,))
        result = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(ProcessObservation(222, "child-start", False),),
                external_operations_resolved=True,
            ),
        )
        self.assertTrue(result.released)

    def test_unknown_and_wrong_start_child_observations_remain_blocking(self):
        child = ProcessObservation(222, "child-start", True)
        lease = self._acquire(children=(child,))
        unknown = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(ProcessObservation(222, "child-start", None),),
                external_operations_resolved=True,
            ),
        )
        self.assertFalse(unknown.released)
        self.assertIn("child_unknown:222", unknown.reasons)

        conflict = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(ProcessObservation(222, "different-start", False),),
                external_operations_resolved=True,
            ),
        )
        self.assertFalse(conflict.released)
        self.assertIn("child_identity_conflict:222", conflict.reasons)
        stored = json.loads(conflict.lease.child_observations_json)
        self.assertTrue(
            any(
                item["pid"] == 222
                and item["process_start"] == "child-start"
                and item["active"] is None
                for item in stored
            )
        )

    def test_contradictory_child_activity_blocks_release_in_both_orders(self):
        lease = self._acquire(
            children=(ProcessObservation(222, "child", True),)
        )
        for first, second in ((False, True), (True, False)):
            with self.assertRaises(BlockedError) as raised:
                self.leases.release(
                    lease.lease_id,
                    owner_pid=111,
                    owner_start="start-111",
                    observation=LeaseObservation(
                        111,
                        "start-111",
                        True,
                        (
                            ProcessObservation(222, "child", first),
                            ProcessObservation(222, "child", second),
                        ),
                        True,
                    ),
                )
            self.assertEqual(raised.exception.code, "HOLD_LEASE_UNRESOLVED")
            self.assertEqual(self.leases.get(lease.lease_id).status, "active")
        with self.assertRaises(BlockedError):
            self._acquire(pid=333, start="start-333")

    def test_contradictory_child_activity_blocks_recovery_in_both_orders(self):
        lease = self._acquire(
            children=(ProcessObservation(222, "child", True),)
        )
        for first, second in ((False, True), (True, False)):
            result = self.leases.reconcile(
                lease.lease_id,
                LeaseObservation(
                    111,
                    "start-111",
                    False,
                    (
                        ProcessObservation(222, "child", first),
                        ProcessObservation(222, "child", second),
                    ),
                    True,
                ),
            )
            self.assertFalse(result.released)
            self.assertEqual(self.leases.get(lease.lease_id).status, "active")
        with self.assertRaises(BlockedError):
            self._acquire(pid=333, start="start-333")

    def test_contradictory_acquisition_observations_are_blocking(self):
        lease = self._acquire(
            children=(
                ProcessObservation(222, "child", False),
                ProcessObservation(222, "child", True),
            )
        )
        stored = json.loads(lease.child_observations_json)
        self.assertEqual(stored[0]["active"], None)
        with self.assertRaises(BlockedError):
            self.leases.release(
                lease.lease_id,
                owner_pid=111,
                owner_start="start-111",
                observation=LeaseObservation(
                    owner_pid=111,
                    owner_start="start-111",
                    owner_active=True,
                    children=(),
                    external_operations_resolved=True,
                ),
            )

    def test_unknown_process_start_cannot_resolve_child_inactive(self):
        lease = self._acquire(
            children=(ProcessObservation(222, None, False),)
        )
        result = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(ProcessObservation(222, None, False),),
                external_operations_resolved=True,
            ),
        )
        self.assertFalse(result.released)
        self.assertIn("child_unknown:222", result.reasons)

    def test_started_durable_operation_blocks_release_until_resolved(self):
        lease = self._acquire()
        operation = self._start_operation("started")
        with self.assertRaises(BlockedError) as raised:
            self.leases.release(
                lease.lease_id,
                owner_pid=111,
                owner_start="start-111",
                observation=LeaseObservation(
                    111,
                    "start-111",
                    True,
                    (),
                    True,
                ),
            )
        self.assertEqual(raised.exception.code, "HOLD_LEASE_UNRESOLVED")
        self.assertEqual(self.leases.get(lease.lease_id).status, "active")
        with self.assertRaises(BlockedError):
            self._acquire(pid=333, start="start-333")

        self.persistence.journal.fail(
            operation.operation_id,
            observed={"error": "definitive"},
            result={"status": "failed", "definitive": True},
        )
        released = self.leases.release(
            lease.lease_id,
            owner_pid=111,
            owner_start="start-111",
            observation=LeaseObservation(
                111,
                "start-111",
                True,
                (),
                True,
            ),
        )
        self.assertEqual(released.status, "released")

    def test_ambiguous_durable_operation_blocks_takeover_until_resolved(self):
        lease = self._acquire()
        operation = self._start_operation("ambiguous")
        result = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                111,
                "start-111",
                False,
                (),
                True,
            ),
        )
        self.assertFalse(result.released)
        self.assertEqual(self.leases.get(lease.lease_id).status, "active")
        with self.assertRaises(BlockedError):
            self._acquire(pid=333, start="start-333")

        self.persistence.journal.complete(
            operation.operation_id,
            observed={"ok": True},
            result={"status": "completed"},
        )
        recovered = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                111,
                "start-111",
                False,
                (),
                True,
            ),
        )
        self.assertTrue(recovered.released)
        self.assertEqual(self._acquire(pid=333, start="start-333").owner_pid, 333)

    def test_unreconciled_dispatch_blocks_release_until_reconciled(self):
        lease = self._acquire()
        attempt = self._unreconciled_dispatch()
        with self.assertRaises(BlockedError) as raised:
            self.leases.release(
                lease.lease_id,
                owner_pid=111,
                owner_start="start-111",
                observation=LeaseObservation(
                    111,
                    "start-111",
                    True,
                    (),
                    True,
                ),
            )
        self.assertEqual(raised.exception.code, "HOLD_LEASE_UNRESOLVED")
        result = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                111,
                "start-111",
                False,
                (),
                True,
            ),
        )
        self.assertFalse(result.released)

        self.repositories.observe_terminal(
            attempt.attempt_id,
            execution_outcome="completed",
            evidence={
                "attempt_id": attempt.attempt_id,
                "request_hash": attempt.request_hash,
                "session_id": attempt.session_id,
                "terminal_observation_id": "lease-terminal-observation",
                "outcome": "completed",
                "admission_identity": {"request": "admitted"},
            },
        )
        self.repositories.reconcile(attempt.attempt_id)
        released = self.leases.release(
            lease.lease_id,
            owner_pid=111,
            owner_start="start-111",
            observation=LeaseObservation(
                111,
                "start-111",
                True,
                (),
                True,
            ),
        )
        self.assertEqual(released.status, "released")

    def test_unrelated_project_operations_do_not_block_lease(self):
        lease = self._acquire()
        unrelated = create_project_run(
            self.persistence, "lease-unrelated-project"
        )
        operation = self.persistence.journal.intend(
            unrelated.run_id,
            "git",
            "unrelated-subject",
            "rebase",
            intent={},
            preconditions={},
        )
        self.persistence.journal.start(operation.operation_id)
        released = self.leases.release(
            lease.lease_id,
            owner_pid=111,
            owner_start="start-111",
            observation=LeaseObservation(
                111,
                "start-111",
                True,
                (),
                True,
            ),
        )
        self.assertEqual(released.status, "released")

    def test_lease_without_run_checks_project_operations(self):
        lease = self.leases.acquire(
            self.resource,
            self.project_id,
            run_id=None,
            owner_pid=111,
            owner_start="start-111",
        )
        operation = self._start_operation("started")
        with self.assertRaises(BlockedError) as raised:
            self.leases.release(
                lease.lease_id,
                owner_pid=111,
                owner_start="start-111",
                observation=LeaseObservation(
                    111,
                    "start-111",
                    True,
                    (),
                    True,
                ),
            )
        self.assertEqual(raised.exception.code, "HOLD_LEASE_UNRESOLVED")
        self.persistence.journal.fail(
            operation.operation_id,
            observed={"error": "definitive"},
            result={"status": "failed", "definitive": True},
        )
        self.assertEqual(
            self.leases.release(
                lease.lease_id,
                owner_pid=111,
                owner_start="start-111",
                observation=LeaseObservation(
                    111,
                    "start-111",
                    True,
                    (),
                    True,
                ),
            ).status,
            "released",
        )

    def test_normal_owner_release_rejects_live_child_and_unresolved_operation(self):
        child = ProcessObservation(222, "child-start", True)
        lease = self._acquire(children=(child,))
        with self.assertRaises(BlockedError) as raised:
            self.leases.release(
                lease.lease_id, owner_pid=111, owner_start="start-111"
            )
        self.assertEqual(raised.exception.code, "LEASE_OBSERVATION_REQUIRED")
        with self.assertRaises(BlockedError) as raised:
            self.leases.release(
                lease.lease_id,
                owner_pid=111,
                owner_start="start-111",
                observation=LeaseObservation(
                    owner_pid=111,
                    owner_start="start-111",
                    owner_active=True,
                    children=(),
                    external_operations_resolved=True,
                ),
            )
        self.assertEqual(raised.exception.code, "HOLD_LEASE_UNRESOLVED")
        self.assertEqual(self.leases.get(lease.lease_id).status, "active")

        with self.assertRaises(BlockedError) as raised:
            self.leases.release(
                lease.lease_id,
                owner_pid=111,
                owner_start="start-111",
                observation=LeaseObservation(
                    owner_pid=111,
                    owner_start="start-111",
                    owner_active=True,
                    children=(ProcessObservation(222, "child-start", False),),
                    external_operations_resolved=None,
                ),
            )
        self.assertEqual(raised.exception.code, "HOLD_LEASE_UNRESOLVED")

    def test_normal_owner_release_after_completed_work_succeeds(self):
        child = ProcessObservation(222, "child-start", True)
        lease = self._acquire(children=(child,))
        released = self.leases.release(
            lease.lease_id,
            owner_pid=111,
            owner_start="start-111",
            observation=LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=True,
                children=(ProcessObservation(222, "child-start", False),),
                external_operations_resolved=True,
            ),
        )
        self.assertEqual(released.status, "released")
        replacement = self._acquire(pid=333, start="start-333")
        self.assertEqual(replacement.owner_pid, 333)

    def test_lease_run_must_belong_to_project(self):
        _, other_run_id = make_project_run(self.persistence, "other-project")
        with self.assertRaises(InvalidInputError) as raised:
            self.leases.acquire(
                self.resource,
                self.project_id,
                run_id=other_run_id,
                owner_pid=111,
                owner_start="start-111",
            )
        self.assertEqual(
            raised.exception.code, "LEASE_PROJECT_RUN_MISMATCH"
        )

    def test_reopening_database_preserves_blocking_child_facts(self):
        child = ProcessObservation(222, "child-start", True)
        lease = self._acquire(children=(child,))
        first = self.leases.reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(),
                external_operations_resolved=True,
            ),
        )
        self.assertFalse(first.released)
        reopened = Persistence(self.state_path)
        second = LeaseManager(reopened.database).reconcile(
            lease.lease_id,
            LeaseObservation(
                owner_pid=111,
                owner_start="start-111",
                owner_active=False,
                children=(),
                external_operations_resolved=True,
            ),
        )
        self.assertFalse(second.released)
        self.assertIn("child_unobserved:222", second.reasons)
        with self.assertRaises(BlockedError):
            LeaseManager(reopened.database).acquire(
                self.resource,
                self.project_id,
                run_id=self.run_id,
                owner_pid=333,
                owner_start="start-333",
            )

    def test_prefixed_and_nonexistent_resource_inputs_are_rejected(self):
        with self.assertRaises(InvalidInputError) as raised:
            canonical_resource_key(f"repo:{self.resource}")
        self.assertEqual(raised.exception.code, "LEASE_RESOURCE_UNSUPPORTED")
        with self.assertRaises(InvalidInputError) as raised:
            canonical_resource_key(self.root / "does-not-exist")
        self.assertEqual(raised.exception.code, "LEASE_RESOURCE_UNSUPPORTED")

    def test_dot_components_and_repeated_lookup_share_identity(self):
        lease = self._acquire()
        dotted = self.root / "repository" / ".." / "repository"
        self.assertEqual(
            canonical_resource_key(dotted), lease.resource_key
        )
        self.assertEqual(
            self.leases.get_for_resource(dotted).lease_id, lease.lease_id
        )

    def test_distinct_resources_remain_distinct_and_case_folding_is_not_assumed(self):
        other = self.root / "other-repository"
        other.mkdir()
        self.assertNotEqual(
            canonical_resource_key(self.resource),
            canonical_resource_key(other),
        )
        case_alias = self.root / "Repository"
        if case_alias.exists():
            if case_alias.stat().st_ino == self.resource.stat().st_ino:
                self.assertEqual(
                    canonical_resource_key(case_alias),
                    canonical_resource_key(self.resource),
                )
            else:
                self.assertNotEqual(
                    canonical_resource_key(case_alias),
                    canonical_resource_key(self.resource),
                )

    def test_alias_resolves_to_same_resource_key(self):
        with tempfile.TemporaryDirectory(prefix="forksync-alias-") as directory:
            fixture = create_git_repo(directory)
            alias = Path(directory) / "alias"
            alias.symlink_to(fixture.path, target_is_directory=True)
            self.assertEqual(
                canonical_resource_key(fixture.path),
                canonical_resource_key(alias),
            )
            lease = self.leases.acquire(
                fixture.path,
                self.project_id,
                run_id=self.run_id,
                owner_pid=111,
                owner_start="start-111",
            )
            self.assertEqual(
                self.leases.get_for_resource(alias).resource_key,
                lease.resource_key,
            )
            with self.assertRaises(BlockedError):
                self.leases.acquire(
                    alias,
                    self.project_id,
                    run_id=self.run_id,
                    owner_pid=222,
                    owner_start="start-222",
                )
