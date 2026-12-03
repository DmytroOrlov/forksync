import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from forksync.errors import FatalStateError, IntegrityFailure, InvalidInputError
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
        self.assertEqual(database.initialize(), 6)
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
        self.assertEqual(reopened.initialize(), 6)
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
                6,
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
                    "runtime_process_observation",
                    "trust_observation",
                    "command_manifest",
                    "repository_identity",
                    "project_path",
                    "contract_version",
                    "checkpoint",
                    "batch",
                    "draft_state",
                    "candidate",
                    "checkpoint_promotion",
                    "keeper",
                    "evidence",
                    "assignment",
                    "assignment_revision",
                    "validation_definition",
                    "keeper_validation",
                    "validation_run",
                    "review",
                    "finding",
                    "hold",
                },
            )

    def test_explicit_v1_database_migrates_to_v6_and_preserves_s00_rows(self):
        connection = sqlite3.connect(self.path)
        try:
            for statement in db._S00_SCHEMA:
                connection.execute(statement)
            connection.execute(
                "INSERT INTO schema_meta(version, applied_at) VALUES (?, ?)",
                (1, now_ms()),
            )
            connection.execute(
                "INSERT INTO project VALUES (?,?,?,?,?,?)",
                (
                    new_id("prj"),
                    "legacy-project",
                    None,
                    "active",
                    now_ms(),
                    now_ms(),
                ),
            )
            connection.execute(
                "INSERT INTO runtime_installation("
                "runtime_id, installation_path, realpath, sha256, version, "
                "status, registered_at) VALUES (?,?,?,?,?,?,?)",
                (
                    "legacy-runtime",
                    "/legacy/runtime",
                    "/legacy/runtime",
                    "c" * 64,
                    "legacy-version",
                    "active",
                    now_ms(),
                ),
            )
            connection.commit()
        finally:
            connection.close()

        database = Database(self.path)
        self.assertEqual(database.initialize(), 6)
        backups = list(self.path.parent.glob("state.db.backup-v1-*"))
        self.assertEqual(len(backups), 1)
        self.assertTrue(backups[0].is_file())
        with database.read_connection() as read:
            self.assertEqual(
                [
                    row[0]
                    for row in read.execute(
                        "SELECT version FROM schema_meta ORDER BY version"
                    )
                ],
                [1, 2, 3, 4, 5, 6],
            )
            self.assertEqual(
                read.execute(
                    "SELECT human_id FROM project WHERE human_id = 'legacy-project'"
                ).fetchone()[0],
                "legacy-project",
            )
            runtime = read.execute(
                "SELECT * FROM runtime_installation "
                "WHERE runtime_id = 'legacy-runtime'"
            ).fetchone()
            self.assertEqual(runtime["status"], "active")
            self.assertIsNone(runtime["dependency_closure_hash"])
            self.assertIsNone(runtime["source"])
            self.assertIsNone(runtime["owner_uid"])
            columns = {
                row[1]
                for row in read.execute(
                    "PRAGMA table_info(dispatch_attempt)"
                )
            }
            self.assertNotIn("command_manifest_id", columns)
        self.assertEqual(Database(self.path).initialize(), 6)

    def test_schema_v6_version_aware_migration_verification(self):
        database = self._initialize()
        with database.read_connection() as connection:
            self.assertEqual(
                [
                    row[0]
                    for row in connection.execute(
                        "SELECT version FROM schema_meta ORDER BY version"
                    )
                ],
                [1, 2, 3, 4, 5, 6],
            )
            self.assertEqual(
                database.required_tables_for(1),
                frozenset(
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
                    }
                ),
            )
            self.assertIn(
                "command_manifest", database.required_tables_for(2)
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
                    "INSERT INTO run VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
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
                "INSERT INTO runtime_installation("
                "runtime_id, installation_path, realpath, sha256, version, "
                "status, registered_at) VALUES (?,?,?,?,?,?,?)",
                (runtime_id, "/runtime", "/runtime", "c" * 64, "1.0", "active", now),
            )
            connection.execute(
                "INSERT INTO execution_profile VALUES (?,?,?,?,?,?,?,?)",
                (profile_id, runtime_id, "provider", "model", None, "agent", "enabled", "active"),
            )
            connection.execute(
                "INSERT INTO run VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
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
                "INSERT INTO dispatch_attempt VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,NULL,NULL)",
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
        broken_migrations[7] = (
            "CREATE TABLE migration_probe (id INTEGER PRIMARY KEY)",
            "CREATE TABLE deliberately_broken (",
        )
        synthetic_required = dict(db.REQUIRED_TABLES_BY_VERSION)
        synthetic_required[7] = db.REQUIRED_TABLES_BY_VERSION[6]
        with mock.patch.object(db, "SCHEMA_VERSION", 7), mock.patch.object(
            db, "MIGRATIONS", broken_migrations
        ), mock.patch.object(
            db, "REQUIRED_TABLES_BY_VERSION", synthetic_required
        ):
            with self.assertRaises(MigrationError) as raised:
                Database(self.path).initialize()
        self.assertEqual(raised.exception.failing_version, 7)

        with database.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0],
                6,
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
        backups = list(self.path.parent.glob("state.db.backup-v6-*"))
        self.assertEqual(len(backups), 1)
        backup = sqlite3.connect(backups[0])
        try:
            self.assertEqual(
                backup.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0],
                6,
            )
            self.assertEqual(
                backup.execute("SELECT human_id FROM project").fetchone()[0],
                "preserved",
            )
        finally:
            backup.close()

    def test_migration_with_absent_fk_parent_is_rejected_before_commit(self):
        database = self._initialize()
        with database.transaction() as connection:
            connection.execute(
                "INSERT INTO project VALUES (?,?,?,?,?,?)",
                (new_id("prj"), "preserved-fk", None, "active", now_ms(), now_ms()),
            )
        invalid_migrations = dict(db.MIGRATIONS)
        invalid_migrations[7] = (
            "CREATE TABLE bad_ref ("
            "id INTEGER PRIMARY KEY, "
            "parent_id INTEGER REFERENCES absent_parent(id))",
        )
        synthetic_required = dict(db.REQUIRED_TABLES_BY_VERSION)
        synthetic_required[7] = db.REQUIRED_TABLES_BY_VERSION[6]
        with mock.patch.object(db, "SCHEMA_VERSION", 7), mock.patch.object(
            db, "MIGRATIONS", invalid_migrations
        ), mock.patch.object(
            db, "REQUIRED_TABLES_BY_VERSION", synthetic_required
        ):
            with self.assertRaises(MigrationError) as raised:
                Database(self.path).initialize()
        self.assertEqual(raised.exception.failing_version, 7)
        with database.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0],
                6,
            )
            self.assertIsNone(
                connection.execute(
                    "SELECT name FROM sqlite_master WHERE name = 'bad_ref'"
                ).fetchone()
            )
            self.assertEqual(
                connection.execute("SELECT human_id FROM project").fetchone()[0],
                "preserved-fk",
            )
            self.assertEqual(
                connection.execute("PRAGMA foreign_key_check").fetchall(), []
            )

    def test_valid_synthetic_migration_commits(self):
        database = self._initialize()
        valid_migrations = dict(db.MIGRATIONS)
        valid_migrations[7] = (
            "CREATE TABLE migration_probe (id INTEGER PRIMARY KEY)",
        )
        synthetic_required = dict(db.REQUIRED_TABLES_BY_VERSION)
        synthetic_required[7] = db.REQUIRED_TABLES_BY_VERSION[6]
        with mock.patch.object(db, "SCHEMA_VERSION", 7), mock.patch.object(
            db, "MIGRATIONS", valid_migrations
        ), mock.patch.object(
            db, "REQUIRED_TABLES_BY_VERSION", synthetic_required
        ):
            self.assertEqual(Database(self.path).initialize(), 7)
        with database.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0],
                7,
            )
            self.assertIsNotNone(
                connection.execute(
                    "SELECT name FROM sqlite_master WHERE name = 'migration_probe'"
                ).fetchone()
            )

    def test_claimed_supported_version_with_missing_table_is_rejected(self):
        self._initialize()
        connection = sqlite3.connect(self.path)
        try:
            connection.execute("DROP TABLE lock_lease")
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(IntegrityFailure) as raised:
            Database(self.path).initialize()
        self.assertEqual(raised.exception.code, "STATE_SCHEMA_INCOMPLETE")

    def test_newer_database_ordinary_transaction_and_connect_rejected(self):
        database = self._initialize()
        with database.transaction() as connection:
            connection.execute(
                "INSERT INTO project VALUES (?,?,?,?,?,?)",
                (new_id("prj"), "protected-row", None, "active", now_ms(), now_ms()),
            )
        with database.transaction() as connection:
            connection.execute("UPDATE schema_meta SET version = 7 WHERE version = 6")
        with self.assertRaises(SchemaNewerError):
            with Database(self.path).transaction() as connection:
                connection.execute(
                    "DELETE FROM project WHERE human_id = 'protected-row'"
                )
        with self.assertRaises(SchemaNewerError):
            Database(self.path).connect(read_only=False)
        with database.read_connection() as connection:
            self.assertEqual(
                connection.execute(
                    "SELECT COUNT(*) FROM project WHERE human_id = 'protected-row'"
                ).fetchone()[0],
                1,
            )

    def test_public_writable_connection_is_not_exposed(self):
        database = self._initialize()
        connection = database.connect()
        try:
            with self.assertRaises(sqlite3.OperationalError):
                connection.execute(
                    "INSERT INTO project VALUES (?,?,?,?,?,?)",
                    (
                        new_id("prj"),
                        "read-only-write",
                        None,
                        "active",
                        now_ms(),
                        now_ms(),
                    ),
                )
        finally:
            connection.close()
        with self.assertRaises(InvalidInputError) as raised:
            database.connect(read_only=False)
        self.assertEqual(
            raised.exception.code,
            "STATE_WRITABLE_CONNECTION_UNSUPPORTED",
        )
        with database.read_connection() as check:
            self.assertIsNone(
                check.execute(
                    "SELECT project_id FROM project WHERE human_id = 'read-only-write'"
                ).fetchone()
            )

    def test_read_only_connection_cannot_escape_after_schema_advance(self):
        database = self._initialize()
        stale = database.connect()
        newer = sqlite3.connect(self.path)
        try:
            newer.execute("UPDATE schema_meta SET version = 7 WHERE version = 6")
            newer.commit()
        finally:
            newer.close()
        try:
            with self.assertRaises(sqlite3.OperationalError):
                stale.execute(
                    "INSERT INTO project VALUES (?,?,?,?,?,?)",
                    (
                        new_id("prj"),
                        "stale-escape",
                        None,
                        "active",
                        now_ms(),
                        now_ms(),
                    ),
                )
        finally:
            stale.close()
        check = sqlite3.connect(self.path)
        try:
            self.assertIsNone(
                check.execute(
                    "SELECT project_id FROM project WHERE human_id = 'stale-escape'"
                ).fetchone()
            )
        finally:
            check.close()

    def test_stale_database_instance_cannot_write_after_schema_advance(self):
        stale = Database(self.path)
        stale.initialize()
        advancing = Database(self.path)
        with advancing.transaction() as connection:
            connection.execute("UPDATE schema_meta SET version = 7 WHERE version = 6")
        with self.assertRaises(SchemaNewerError):
            with stale.transaction() as connection:
                connection.execute(
                    "INSERT INTO project VALUES (?,?,?,?,?,?)",
                    (new_id("prj"), "stale-write", None, "active", now_ms(), now_ms()),
                )
        with advancing.read_connection() as connection:
            self.assertIsNone(
                connection.execute(
                    "SELECT project_id FROM project WHERE human_id = 'stale-write'"
                ).fetchone()
            )

    def test_uninitialized_database_ordinary_transaction_rejected(self):
        missing = Database(self.path.parent / "missing.db")
        with self.assertRaises(FatalStateError) as raised:
            with missing.transaction() as connection:
                connection.execute("SELECT 1")
        self.assertEqual(raised.exception.code, "STATE_NOT_INITIALIZED")
        self.assertFalse(missing.path.exists())

    def test_post_commit_fsync_failure_reports_uncertainty_not_rollback(self):
        with mock.patch(
            "forksync.state.db.os.fsync",
            side_effect=OSError("synthetic post-commit fsync failure"),
        ):
            with self.assertRaises(IntegrityFailure) as raised:
                Database(self.path).initialize()
        self.assertEqual(raised.exception.code, "STATE_POST_COMMIT_UNCERTAIN")
        self.assertNotIsInstance(raised.exception, MigrationError)
        connection = sqlite3.connect(self.path)
        try:
            self.assertEqual(
                connection.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0],
                6,
            )
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
                if not row[0].startswith("sqlite_")
            }
            self.assertIn("project", tables)
        finally:
            connection.close()

    def test_newer_schema_is_refused_without_modification(self):
        database = self._initialize()
        with database.transaction() as connection:
            connection.execute("UPDATE schema_meta SET version = 7 WHERE version = 6")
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
        self.assertEqual(observation["version"], 6)
        self.assertEqual(observation["journal_mode"], "wal")
        self.assertTrue(observation["foreign_keys"])
        self.assertEqual(observation["missing_foreign_key_parents"], [])
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(), before)
