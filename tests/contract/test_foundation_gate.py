import hashlib
import tempfile
import unittest
from pathlib import Path

from forksync.errors import IntegrityFailure
from forksync.ids import content_sha256
from forksync.state.db import Database, SchemaNewerError
from forksync.state.persistence import Persistence
from tests.fixtures.configuration import create_project_run
from tests.fixtures.git_repo import (
    DEVELOPMENT_REPO_ROOT,
    FixtureContainmentError,
    FixtureError,
    create_git_repo,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
S00_MANDATORY_MODULES = [
    "tests.unit.test_ids",
    "tests.unit.test_errors",
    "tests.unit.test_config",
    "tests.unit.test_cli",
    "tests.unit.test_state_db",
    "tests.unit.test_state_artifacts",
    "tests.unit.test_state_journal",
    "tests.unit.test_state_dispatch_attempts",
    "tests.unit.test_state_locks",
    "tests.unit.test_state_repositories",
    "tests.contract.test_foundation_gate",
    "tests.integration.test_foundation_restart",
]


def _iter_test_cases(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from _iter_test_cases(test)
        else:
            yield test


def make_run(persistence: Persistence) -> tuple[str, str]:
    fixture = create_project_run(persistence, "foundation-gate")
    return fixture.project_id, fixture.run_id


class FoundationGateTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-foundation-gate-")
        self.root = Path(self.directory.name).resolve()
        self.state_path = self.root / "state.db"
        self.persistence = Persistence(self.state_path).initialize()

    def tearDown(self):
        self.directory.cleanup()

    def test_disposable_git_fixture_is_contained_and_recorded(self):
        fixture = create_git_repo(self.root)
        self.assertTrue(fixture.path.is_relative_to(fixture.root))
        self.assertEqual(fixture.root, self.root)
        self.assertEqual(fixture.branch, "main")
        self.assertRegex(fixture.head, r"^[0-9a-f]{40,64}$")
        self.assertIn(fixture.object_format, {"sha1", "sha256"})
        with self.assertRaises(FixtureError):
            create_git_repo(self.root)
        with self.assertRaises(FixtureContainmentError):
            create_git_repo(DEVELOPMENT_REPO_ROOT)

    def test_schema_inventory_and_foreign_key_closure(self):
        with self.persistence.read_connection() as connection:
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
            references = self.persistence.database.schema_foreign_key_parents(
                connection
            )
            self.assertTrue(references)
            self.assertEqual(
                [reference for reference in references if reference[2] not in tables],
                [],
            )
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(
                connection.execute("SELECT MAX(version) FROM schema_meta").fetchone()[0],
                6,
            )

    def test_durable_artifact_round_trip_and_integrity_failure(self):
        record = self.persistence.artifacts.put_bytes(b"gate evidence", "text/plain")
        reopened = Persistence(self.state_path)
        self.assertEqual(reopened.artifacts.get(record.artifact_id), b"gate evidence")
        path = self.root / "artifacts" / record.relative_path
        path.write_bytes(b"corrupt!")
        with self.assertRaises(IntegrityFailure):
            reopened.artifacts.get(record.artifact_id)

    def test_transaction_rollback_preserves_state(self):
        with self.assertRaises(RuntimeError):
            with self.persistence.transaction() as connection:
                connection.execute(
                    "INSERT INTO project VALUES (?,?,?,?,?,?)",
                    ("prj_" + "0" * 32, "rolled-back", None, "active", 1, 1),
                )
                raise RuntimeError("rollback")
        with self.persistence.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM project").fetchone()[0], 0
            )

    def test_newer_schema_is_refused_without_modification(self):
        with self.persistence.transaction() as connection:
            connection.execute("UPDATE schema_meta SET version = 7 WHERE version = 6")
        before = hashlib.sha256(self.state_path.read_bytes()).hexdigest()
        with self.assertRaises(SchemaNewerError):
            Database(self.state_path).initialize()
        self.assertEqual(hashlib.sha256(self.state_path.read_bytes()).hexdigest(), before)

    def test_dispatch_phase_and_session_creation_identity_survive_restart(self):
        project_id, run_id = make_run(self.persistence)
        runtime = self.persistence.repositories.create_runtime_installation(
            installation_path="/runtime",
            realpath="/runtime",
            sha256="a" * 64,
            version="1.0",
        )
        profile = self.persistence.repositories.create_execution_profile(
            runtime.runtime_id,
            provider="provider",
            model="model",
            agent="implement",
            focus="enabled",
        )
        session_id = "foundation-session"
        self.persistence.repositories.create_agent_session(
            run_id,
            profile.execution_profile_id,
            runtime.runtime_id,
            "implementation",
            session_id=session_id,
        )
        operation = self.persistence.journal.intend(
            run_id,
            "session_create",
            session_id,
            "session_create",
            intent={"session_id": session_id},
            preconditions={"run_id": run_id},
        )
        self.persistence.journal.start(operation.operation_id)
        completed = self.persistence.journal.complete(
            operation.operation_id,
            observed={"session_id": session_id},
            result={"session_id": session_id},
        )
        attempt = self.persistence.repositories.prepare_dispatch(
            run_id,
            profile.execution_profile_id,
            session_id,
            role="implementation",
            kind="implementation",
            request_hash=content_sha256(b"foundation request"),
            requested_identity={"model": "model"},
            prior_session_state={},
            admission_identity={"request": "admitted"},
        )
        self.assertEqual(
            attempt.session_creation_operation_id, completed.operation_id
        )
        self.persistence.repositories.mark_potentially_sent(attempt.attempt_id)

        reopened = Persistence(self.state_path)
        recovered = reopened.repositories.get_dispatch_attempt(attempt.attempt_id)
        self.assertEqual(recovered.phase, "potentially_sent")
        self.assertEqual(recovered.execution_outcome, "unknown")
        self.assertEqual(
            recovered.session_creation_operation_id, completed.operation_id
        )
        self.assertFalse(reopened.repositories.is_replay_safe(attempt.attempt_id))

    def test_exclusive_lease_across_independent_connections(self):
        _, run_id = make_run(self.persistence)
        project_id = self.persistence.repositories.get_run(run_id).project_id
        resource = self.root / "leased-repository"
        resource.mkdir()
        lease = self.persistence.leases.acquire(
            resource,
            project_id,
            run_id=run_id,
            owner_pid=100,
            owner_start="start-100",
        )
        second = Persistence(self.state_path)
        with self.assertRaises(Exception) as raised:
            second.leases.acquire(
                resource,
                project_id,
                run_id=run_id,
                owner_pid=200,
                owner_start="start-200",
            )
        self.assertEqual(raised.exception.code, "LEASE_HELD")
        self.assertEqual(
            second.leases.get(lease.lease_id).owner_start, "start-100"
        )

    def test_single_persistence_owner_exposes_one_database(self):
        self.assertIs(self.persistence.repositories.database, self.persistence.database)
        self.assertIs(self.persistence.artifacts.database, self.persistence.database)
        self.assertIs(self.persistence.journal.database, self.persistence.database)
        self.assertIs(self.persistence.leases.database, self.persistence.database)
        self.assertEqual(
            self.persistence.database.path, self.persistence.repositories.database.path
        )

    def test_every_mandatory_module_exists_and_loads_with_tests(self):
        loader = unittest.TestLoader()
        for module in S00_MANDATORY_MODULES:
            relative = Path(*module.split(".")).with_suffix(".py")
            self.assertTrue((REPO_ROOT / relative).is_file(), relative)
            suite = loader.loadTestsFromName(module)
            cases = list(_iter_test_cases(suite))
            self.assertGreater(len(cases), 0, f"module selected no tests: {module}")
            self.assertFalse(
                any(isinstance(case, unittest.loader._FailedTest) for case in cases),
                f"module failed to load: {module}",
            )
