import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from forksync.errors import BlockedError, IntegrityFailure, SecurityFailure
from forksync.ids import content_sha256
from forksync.state.artifacts import ArtifactStore
from forksync.state.db import Database


class ArtifactStoreTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-artifacts-")
        self.root = Path(self.directory.name).resolve()
        self.database = Database(self.root / "state.db")
        self.database.initialize()
        self.store = ArtifactStore(self.database, self.root / "artifacts")

    def tearDown(self):
        self.directory.cleanup()

    def _count_artifacts(self) -> int:
        with self.database.read_connection() as connection:
            return int(connection.execute("SELECT COUNT(*) FROM artifact").fetchone()[0])

    def test_content_round_trip_and_restart_read(self):
        record = self.store.put_bytes(b"durable evidence", "text/plain")
        self.assertEqual(self.store.get(record.artifact_id), b"durable evidence")
        self.assertEqual(record.sha256, content_sha256(b"durable evidence"))
        reopened = ArtifactStore(Database(self.root / "state.db"), self.root / "artifacts")
        self.assertEqual(reopened.get(record.artifact_id), b"durable evidence")
        self.assertEqual(self._count_artifacts(), 1)

    def test_duplicate_content_is_deduplicated(self):
        first = self.store.put_bytes(b"same bytes", "text/plain")
        second = self.store.put_bytes(b"same bytes", "text/plain")
        self.assertEqual(first.artifact_id, second.artifact_id)
        self.assertEqual(self._count_artifacts(), 1)

    def test_duplicate_content_with_conflicting_metadata_is_rejected(self):
        self.store.put_bytes(b"same bytes", "text/plain")
        with self.assertRaises(Exception) as raised:
            self.store.put_bytes(b"same bytes", "application/json")
        self.assertEqual(raised.exception.code, "ARTIFACT_METADATA_CONFLICT")

    def test_missing_content_is_an_integrity_failure(self):
        record = self.store.put_bytes(b"will vanish", "text/plain")
        path = self.root / "artifacts" / record.relative_path
        path.unlink()
        with self.assertRaises(IntegrityFailure) as raised:
            self.store.get(record.artifact_id)
        self.assertEqual(raised.exception.code, "ARTIFACT_CONTENT_MISSING")

    def test_corrupted_content_is_an_integrity_failure(self):
        record = self.store.put_bytes(b"original", "text/plain")
        path = self.root / "artifacts" / record.relative_path
        path.write_bytes(b"tampered")
        with self.assertRaises(IntegrityFailure) as raised:
            self.store.get(record.artifact_id)
        self.assertEqual(raised.exception.code, "ARTIFACT_HASH_MISMATCH")

    def test_inconsistent_recorded_size_is_an_integrity_failure(self):
        record = self.store.put_bytes(b"original", "text/plain")
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE artifact SET size = size + 1 WHERE artifact_id = ?",
                (record.artifact_id,),
            )
        with self.assertRaises(IntegrityFailure) as raised:
            self.store.get(record.artifact_id)
        self.assertEqual(raised.exception.code, "ARTIFACT_SIZE_MISMATCH")

    def test_missing_metadata_is_an_integrity_failure(self):
        with self.assertRaises(IntegrityFailure) as raised:
            self.store.get("art_" + "0" * 32)
        self.assertEqual(raised.exception.code, "ARTIFACT_METADATA_MISSING")

    def test_path_traversal_is_rejected(self):
        record = self.store.put_bytes(b"traversal", "text/plain")
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE artifact SET relative_path = ? WHERE artifact_id = ?",
                ("../../escape", record.artifact_id),
            )
        with self.assertRaises(SecurityFailure) as raised:
            self.store.get(record.artifact_id)
        self.assertEqual(raised.exception.code, "ARTIFACT_PATH_ESCAPE")

    def test_symlink_escape_is_rejected(self):
        record = self.store.put_bytes(b"symlink", "text/plain")
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "evil").write_bytes(b"symlink")
        (self.root / "artifacts" / "link").symlink_to(outside, target_is_directory=True)
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE artifact SET relative_path = ? WHERE artifact_id = ?",
                ("link/evil", record.artifact_id),
            )
        with self.assertRaises(SecurityFailure) as raised:
            self.store.get(record.artifact_id)
        self.assertEqual(raised.exception.code, "ARTIFACT_SYMLINK_ESCAPE")

    def test_interrupted_publication_leaves_only_a_retained_orphan(self):
        pending = self.store.publish_bytes(b"published but unregistered", "text/plain")
        self.assertEqual(self._count_artifacts(), 0)
        published = self.root / "artifacts" / pending.relative_path
        self.assertTrue(published.exists())
        orphans = self.store.find_orphans()
        self.assertIn(published, orphans)

    def test_metadata_insertion_failure_does_not_create_a_reference(self):
        with mock.patch.object(
            self.store, "_insert_row", side_effect=RuntimeError("insert failed")
        ):
            with self.assertRaises(RuntimeError):
                self.store.put_bytes(b"orphaned content", "text/plain")
        self.assertEqual(self._count_artifacts(), 0)
        self.assertEqual(len(self.store.find_orphans()), 1)

    def test_orphans_are_not_pruned_without_complete_reference_scan(self):
        pending = self.store.publish_bytes(b"must remain", "text/plain")
        path = self.root / "artifacts" / pending.relative_path
        self.assertTrue(path.exists())
        with self.assertRaises(BlockedError) as raised:
            self.store.prune_orphans()
        self.assertEqual(raised.exception.code, "ARTIFACT_PRUNE_SCAN_REQUIRED")
        self.assertTrue(path.exists())

    def test_incomplete_reference_scan_does_not_prune(self):
        pending = self.store.publish_bytes(b"must remain", "text/plain")
        path = self.root / "artifacts" / pending.relative_path
        from forksync.state.artifacts import reference_scan_result

        with self.assertRaises(BlockedError) as raised:
            self.store.prune_orphans(
                reference_scan=lambda: reference_scan_result([], complete=False)
            )
        self.assertEqual(raised.exception.code, "ARTIFACT_PRUNE_SCAN_INCOMPLETE")
        self.assertTrue(path.exists())

    def test_complete_reference_scan_can_remove_unreferenced_metadata(self):
        record = self.store.put_bytes(b"reference me", "text/plain")
        from forksync.state.artifacts import reference_scan_result

        removed = self.store.prune_orphans(
            reference_scan=lambda: reference_scan_result(
                [record.artifact_id], complete=True
            )
        )
        self.assertEqual(removed, [])
        self.assertEqual(self.store.get(record.artifact_id), b"reference me")
