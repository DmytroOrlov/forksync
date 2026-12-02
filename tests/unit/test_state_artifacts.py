import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from forksync.errors import (
    BlockedError,
    IntegrityFailure,
    InvalidInputError,
    SecurityFailure,
)
from forksync.ids import content_sha256, new_id, new_opaque_id
from forksync.state.artifacts import (
    ArtifactStore,
    PendingArtifact,
    reference_scan_result,
)
from forksync.state.db import Database, now_ms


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

    def test_register_missing_content_creates_no_metadata(self):
        pending = self.store.publish_bytes(
            b"missing before register", "text/plain"
        )
        (self.root / "artifacts" / pending.relative_path).unlink()
        with self.assertRaises(IntegrityFailure) as raised:
            self.store.register(pending)
        self.assertEqual(
            raised.exception.code, "ARTIFACT_CONTENT_MISSING"
        )
        self.assertEqual(self._count_artifacts(), 0)

    def test_register_corrupt_content_creates_no_metadata(self):
        pending = self.store.publish_bytes(
            b"original content", "text/plain"
        )
        (self.root / "artifacts" / pending.relative_path).write_bytes(
            b"tampered content"
        )
        with self.assertRaises(IntegrityFailure) as raised:
            self.store.register(pending)
        self.assertEqual(raised.exception.code, "ARTIFACT_HASH_MISMATCH")
        self.assertEqual(self._count_artifacts(), 0)

    def test_register_wrong_size_creates_no_metadata(self):
        pending = self.store.publish_bytes(b"wrong size", "text/plain")
        wrong = PendingArtifact(
            sha256=pending.sha256,
            size=pending.size + 1,
            media_type=pending.media_type,
            relative_path=pending.relative_path,
        )
        with self.assertRaises(IntegrityFailure) as raised:
            self.store.register(wrong)
        self.assertEqual(raised.exception.code, "ARTIFACT_SIZE_MISMATCH")
        self.assertEqual(self._count_artifacts(), 0)

    def test_register_invalid_sha_creates_no_metadata(self):
        pending = PendingArtifact(
            sha256="not-a-sha256",
            size=1,
            media_type="text/plain",
            relative_path=self.store.relative_path_for("not-a-sha256"),
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.store.register(pending)
        self.assertEqual(raised.exception.code, "INVALID_IDENTIFIER")
        self.assertEqual(self._count_artifacts(), 0)

    def test_register_noncanonical_and_traversal_paths_are_rejected(self):
        pending = self.store.publish_bytes(b"noncanonical", "text/plain")
        cases = ["arbitrary/contained/path", "../../escape"]
        for relative_path in cases:
            invalid = PendingArtifact(
                sha256=pending.sha256,
                size=pending.size,
                media_type=pending.media_type,
                relative_path=relative_path,
            )
            with self.assertRaises(SecurityFailure) as raised:
                self.store.register(invalid)
            self.assertEqual(raised.exception.code, "ARTIFACT_PATH_ESCAPE")
            self.assertEqual(self._count_artifacts(), 0)

    def test_register_symlink_destination_is_rejected(self):
        content = b"symlink registration"
        sha256 = content_sha256(content)
        relative_path = self.store.relative_path_for(sha256)
        destination = self.root / "artifacts" / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        outside = self.root / "outside-register"
        outside.write_bytes(content)
        destination.symlink_to(outside)
        pending = PendingArtifact(
            sha256=sha256,
            size=len(content),
            media_type="text/plain",
            relative_path=relative_path,
        )
        with self.assertRaises(SecurityFailure) as raised:
            self.store.register(pending)
        self.assertEqual(raised.exception.code, "ARTIFACT_SYMLINK_ESCAPE")
        self.assertEqual(self._count_artifacts(), 0)

    def test_duplicate_content_in_same_transaction(self):
        with self.database.transaction() as connection:
            first = self.store.put_bytes(
                b"same transaction", "text/plain",
                connection=connection,
            )
            second = self.store.put_bytes(
                b"same transaction", "text/plain",
                connection=connection,
            )
            self.assertEqual(first.artifact_id, second.artifact_id)
        self.assertEqual(self._count_artifacts(), 1)
        self.assertEqual(
            self.store.get(first.artifact_id), b"same transaction"
        )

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

    def test_noncanonical_recorded_path_is_rejected(self):
        record = self.store.put_bytes(b"canonical", "text/plain")
        contained = self.root / "artifacts" / "arbitrary-contained"
        contained.write_bytes(b"canonical")
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE artifact SET relative_path = ? WHERE artifact_id = ?",
                ("arbitrary-contained", record.artifact_id),
            )
        with self.assertRaises(SecurityFailure) as raised:
            self.store.get(record.artifact_id)
        self.assertEqual(raised.exception.code, "ARTIFACT_PATH_ESCAPE")

    def test_symlink_escape_is_rejected(self):
        record = self.store.put_bytes(b"symlink", "text/plain")
        canonical = self.root / "artifacts" / record.relative_path
        outside = self.root / "outside"
        outside.write_bytes(b"symlink")
        canonical.unlink()
        canonical.symlink_to(outside)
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

    def test_outer_rollback_leaves_no_metadata_and_retains_orphan(self):
        with self.assertRaises(RuntimeError):
            with self.database.transaction() as connection:
                self.store.put_bytes(
                    b"rolled-back artifact",
                    "text/plain",
                    connection=connection,
                )
                raise RuntimeError("rollback")
        self.assertEqual(self._count_artifacts(), 0)
        orphans = self.store.find_orphans()
        self.assertEqual(len(orphans), 1)
        self.assertTrue(orphans[0].exists())

    def test_repeated_registration_in_one_outer_transaction(self):
        with self.database.transaction() as connection:
            first = self.store.put_bytes(
                b"repeat registration", "text/plain", connection=connection
            )
            second = self.store.put_bytes(
                b"repeat registration", "text/plain", connection=connection
            )
            third = self.store.put_bytes(
                b"repeat registration", "text/plain", connection=connection
            )
            self.assertEqual(
                {first.artifact_id, second.artifact_id, third.artifact_id},
                {first.artifact_id},
            )
        self.assertEqual(self._count_artifacts(), 1)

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

        with self.assertRaises(BlockedError) as raised:
            self.store.prune_orphans(
                reference_scan=lambda: reference_scan_result([], complete=False)
            )
        self.assertEqual(raised.exception.code, "ARTIFACT_PRUNE_SCAN_INCOMPLETE")
        self.assertTrue(path.exists())

    def test_complete_reference_scan_with_no_deletions_is_noop(self):
        record = self.store.put_bytes(b"reference me", "text/plain")

        removed = self.store.prune_orphans(
            reference_scan=lambda: reference_scan_result(
                [record.artifact_id], complete=True
            )
        )
        self.assertEqual(removed, [])
        self.assertEqual(self.store.get(record.artifact_id), b"reference me")

    def test_destructive_pruning_is_blocked_before_metadata_or_file_loss(self):
        first = self.store.put_bytes(b"prune artifact A", "text/plain")
        second = self.store.put_bytes(b"prune artifact B", "text/plain")
        project_id = new_id("prj")
        config_id = new_opaque_id()
        timestamp = now_ms()
        with self.database.transaction() as connection:
            connection.execute(
                "INSERT INTO project VALUES (?,?,?,?,?,?)",
                (project_id, "prune-project", None, "active", timestamp, timestamp),
            )
            connection.execute(
                "INSERT INTO config_snapshot VALUES (?,?,?,?,?,?,?,?)",
                (
                    config_id,
                    "project",
                    project_id,
                    1,
                    "b" * 64,
                    second.artifact_id,
                    "{}",
                    timestamp,
                ),
            )

        with self.assertRaises(BlockedError) as raised:
            self.store.prune_orphans(
                reference_scan=lambda: reference_scan_result([], complete=True)
            )
        self.assertEqual(raised.exception.code, "ARTIFACT_PRUNE_NOT_SUPPORTED")

        reopened = ArtifactStore(
            Database(self.root / "state.db"), self.root / "artifacts"
        )
        self.assertEqual(reopened.get(first.artifact_id), b"prune artifact A")
        self.assertEqual(reopened.get(second.artifact_id), b"prune artifact B")
        self.assertEqual(self._count_artifacts(), 2)

    def test_unreferenced_published_orphan_is_retained(self):
        pending = self.store.publish_bytes(b"retain orphan", "text/plain")
        path = self.root / "artifacts" / pending.relative_path
        with self.assertRaises(BlockedError) as raised:
            self.store.prune_orphans(
                reference_scan=lambda: reference_scan_result([], complete=True)
            )
        self.assertEqual(raised.exception.code, "ARTIFACT_PRUNE_NOT_SUPPORTED")
        self.assertTrue(path.exists())
        self.assertIn(path, self.store.find_orphans())
