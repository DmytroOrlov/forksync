import tempfile
import unittest
from pathlib import Path

from forksync.config import PreparedSnapshot
from forksync.errors import BlockedError, SecurityFailure
from forksync.ids import content_sha256
from forksync.state.db import now_ms
from forksync.state.locks import (
    LeaseObservation,
    LeaseManager,
    ProcessObservation,
    canonical_resource_key,
)
from forksync.state.persistence import Persistence
from tests.fixtures.git_repo import create_git_repo


def make_project_run(persistence: Persistence, human_id: str = "lease-project"):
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


class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-leases-")
        self.root = Path(self.directory.name).resolve()
        self.state_path = self.root / "state.db"
        self.persistence = Persistence(self.state_path).initialize()
        self.project_id, self.run_id = make_project_run(self.persistence)
        self.leases = LeaseManager(self.persistence.database)
        self.resource = self.root / "repository"
        self.resource.mkdir()

    def tearDown(self):
        self.directory.cleanup()

    def _acquire(self, *, manager=None, resource=None, pid=111, start="start-111", ttl=60000):
        return (manager or self.leases).acquire(
            resource or self.resource,
            self.project_id,
            run_id=self.run_id,
            owner_pid=pid,
            owner_start=start,
            ttl_ms=ttl,
        )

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
                lease.lease_id, owner_pid=999, owner_start="different"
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
            lease.lease_id, owner_pid=111, owner_start="start-111"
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
