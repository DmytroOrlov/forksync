import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from forksync.ids import new_id, new_opaque_id
from forksync.state import db
from forksync.state.db import (
    Database,
    MigrationError,
    SchemaNewerError,
    now_ms,
)


class StateDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-state-")
        self.path = Path(self.directory.name) / "state.db"

    def tearDown(self):
        self.directory.cleanup()

    def _initialize(self) -> Database:
        database = Database(self.path)
        self.assertEqual(database.initialize(), 1)
        return database

    def test_real_file_create_write_close_reopen_read(self):
        database = self._initialize()
        self.assertTrue(self.path.exists())
        with database.transaction() as connection:
            connection.execute(
                "INSERT INTO project VALUES (?,?,?,?,?,?)",
                (new_id("prj"), "human-1", None, "active", now_ms(), now_ms()),
            )
        with database.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT human_id FROM project").fetchone()[0],
                "human-1",
            )
        reopened = Database(self.path)
        self.assertEqual(reopened.initialize(), 1)
        with reopened.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM project").fetchone()[0],
                1,
            )

    def test_schema_version_and_inventory(self):
        database = self._initialize()
        with database.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0],
                1,
            )
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
                if not row[0].startswith("sqlite_")
            }
            self.assertEqual(
                tables,
                {
                    "schema_meta",
                    "artifact",
                    "project",
                    "config_snapshot",
                    "run",
                    "operation",
                    "dispatch_attempt",
                    "lock_lease",
                    "runtime_installation",
                    "execution_profile",
                    "agent_session",
                },
            )

    def test_wal_foreign_keys_and_no_absent_parent_tables(self):
        database = self._initialize()
        with database.read_connection() as connection:
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            self.assertEqual(
                connection.execute("PRAGMA journal_mode").fetchone()[0].lower(), "wal"
            )
            references = database.schema_foreign_key_parents(connection)
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
                if not row[0].startswith("sqlite_")
            }
            self.assertTrue(references)
            missing = [
                reference for reference in references if reference[2] not in tables
            ]
            self.assertEqual(missing, [])
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_foreign_key_enforcement_rejects_orphans(self):
        database = self._initialize()
        with self.assertRaises(sqlite3.IntegrityError):
            with database.transaction() as connection:
                connection.execute(
                    "INSERT INTO run VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        new_id("run"),
                        new_id("prj"),
                        "main",
                        None,
                        "pending",
                        "initial",
                        "{}",
                        new_opaque_id(),
                        now_ms(),
                        None,
                        None,
                    ),
                )

    def test_canonical_foreign_key_insertion_order(self):
        database = self._initialize()
        now = now_ms()
        artifact_id = new_id("art")
        project_id = new_id("prj")
        config_id = new_opaque_id()
        runtime_id = new_opaque_id()
        profile_id = new_opaque_id()
        run_id = new_id("run")
        session_id = "session-1"
        operation_id = new_id("op")
        attempt_id = new_id("dsp")
        lease_id = new_opaque_id()

        with database.transaction() as connection:
            connection.execute(
                "INSERT INTO artifact VALUES (?,?,?,?,?,?)",
                (artifact_id, "a" * 64, 2, "application/json", "aa/bb/cc", now),
            )
            connection.execute(
                "INSERT INTO project VALUES (?,?,?,?,?,?)",
                (project_id, "human-1", None, "active", now, now),
            )
            connection.execute(
                "INSERT INTO config_snapshot VALUES (?,?,?,?,?,?,?,?)",
                (
                    config_id,
                    "project",
                    project_id,
                    1,
                    "b" * 64,
                    artifact_id,
                    "{}",
                    now,
                ),
            )
            connection.execute(
                "UPDATE project SET active_config_id=?, updated_at=? WHERE project_id=?",
                (config_id, now, project_id),
            )
            connection.execute(
                "INSERT INTO runtime_installation VALUES (?,?,?,?,?,?,?)",
                (runtime_id, "/runtime", "/runtime", "c" * 64, "1.0", "active", now),
            )
            connection.execute(
                "INSERT INTO execution_profile VALUES (?,?,?,?,?,?,?,?)",
                (profile_id, runtime_id, "provider", "model", None, "agent", "enabled", "active"),
            )
            connection.execute(
                "INSERT INTO run VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    run_id,
                    project_id,
                    "main",
                    None,
                    "pending",
                    "initial",
                    "{}",
                    config_id,
                    now,
                    None,
                    None,
                ),
            )
            connection.execute(
                "INSERT INTO agent_session VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    session_id,
                    run_id,
                    profile_id,
                    runtime_id,
                    "implementation",
                    "active",
                    "provider",
                    "model",
                    None,
                    "agent",
                    None,
                    None,
                    None,
                    None,
                    now,
                    None,
                ),
            )
            connection.execute(
                "INSERT INTO operation VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    operation_id,
                    run_id,
                    "session_create",
                    session_id,
                    "session_create",
                    "completed",
                    "{}",
                    "{}",
                    None,
                    json.dumps({"session_id": session_id}),
                    json.dumps({"session_id": session_id}),
                    "{}",
                    now,
                    now,
                ),
            )
            connection.execute(
                "INSERT INTO dispatch_attempt VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    attempt_id,
                    run_id,
                    None,
                    None,
                    session_id,
                    operation_id,
                    "implementation",
                    profile_id,
                    "implementation",
                    "d" * 64,
                    "{}",
                    "{}",
                    "{}",
                    "prepared",
                    "not_sent",
                    now,
                    None,
                    None,
                    None,
                    None,
                ),
            )
            connection.execute(
                "INSERT INTO lock_lease VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    lease_id,
                    "repo:/fixture",
                    project_id,
                    run_id,
                    123,
                    "start-1",
                    "[]",
                    now,
                    now + 1000,
                    None,
                    "active",
                ),
            )
        database.verify()
        with database.read_connection() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM dispatch_attempt").fetchone()[0], 1)

    def test_transaction_rollback_leaves_no_partial_write(self):
        database = self._initialize()
        with self.assertRaises(RuntimeError):
            with database.transaction() as connection:
                connection.execute(
                    "INSERT INTO project VALUES (?,?,?,?,?,?)",
                    (new_id("prj"), "rolled-back", None, "active", now_ms(), now_ms()),
                )
                raise RuntimeError("abort")
        with database.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM project").fetchone()[0], 0
            )

    def test_failed_migration_rolls_back_and_retains_prior_schema(self):
        database = self._initialize()
        with database.transaction() as connection:
            connection.execute(
                "INSERT INTO project VALUES (?,?,?,?,?,?)",
                (new_id("prj"), "preserved", None, "active", now_ms(), now_ms()),
            )

        broken_migrations = dict(db.MIGRATIONS)
        broken_migrations[2] = (
            "CREATE TABLE migration_probe (id INTEGER PRIMARY KEY)",
            "CREATE TABLE deliberately_broken (",
        )
        with mock.patch.object(db, "SCHEMA_VERSION", 2), mock.patch.object(
            db, "MIGRATIONS", broken_migrations
        ):
            with self.assertRaises(MigrationError) as raised:
                Database(self.path).initialize()
        self.assertEqual(raised.exception.failing_version, 2)

        with database.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0],
                1,
            )
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            self.assertNotIn("migration_probe", tables)
            self.assertEqual(
                connection.execute("SELECT human_id FROM project").fetchone()[0],
                "preserved",
            )
        backups = list(self.path.parent.glob("state.db.backup-v1-*"))
        self.assertEqual(len(backups), 1)

    def test_newer_schema_is_refused_without_modification(self):
        database = self._initialize()
        with database.transaction() as connection:
            connection.execute("UPDATE schema_meta SET version = 2")
        before = hashlib.sha256(self.path.read_bytes()).hexdigest()
        before_stat = self.path.stat()

        with self.assertRaises(SchemaNewerError) as raised:
            Database(self.path).initialize()
        self.assertEqual(raised.exception.code, "SCHEMA_NEWER_THAN_CONTROLLER")
        after = hashlib.sha256(self.path.read_bytes()).hexdigest()
        after_stat = self.path.stat()
        self.assertEqual(before, after)
        self.assertEqual(before_stat.st_mtime_ns, after_stat.st_mtime_ns)
        self.assertEqual(
            list(self.path.parent.glob("state.db.backup-*")),
            [],
            "newer schema must be refused before any backup or migration",
        )

    def test_unknown_schema_is_refused(self):
        connection = sqlite3.connect(self.path)
        try:
            connection.execute("CREATE TABLE mystery (id INTEGER)")
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(db.UnknownSchemaError):
            Database(self.path).initialize()

    def test_doctor_observation_is_read_only(self):
        database = self._initialize()
        before = hashlib.sha256(self.path.read_bytes()).hexdigest()
        observation = database.observe()
        self.assertEqual(observation["version"], 1)
        self.assertEqual(observation["journal_mode"], "wal")
        self.assertTrue(observation["foreign_keys"])
        self.assertEqual(observation["missing_foreign_key_parents"], [])
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(), before)
