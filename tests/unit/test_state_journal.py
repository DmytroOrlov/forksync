import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from forksync.config import PreparedSnapshot
from forksync.errors import InvalidInputError
from forksync.ids import content_sha256, new_id
from forksync.state.journal import OperationJournal
from forksync.state.persistence import Persistence


def make_run(persistence: Persistence) -> tuple[str, str]:
    project = persistence.repositories.create_project("journal-project")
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


class OperationJournalTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-journal-")
        self.state_path = Path(self.directory.name) / "state.db"
        self.persistence = Persistence(self.state_path).initialize()
        self.project_id, self.run_id = make_run(self.persistence)
        self.journal = self.persistence.journal

    def tearDown(self):
        self.directory.cleanup()

    def _intend(self):
        return self.journal.intend(
            self.run_id,
            "session_create",
            "session-1",
            "session_create",
            intent={"role": "implementation"},
            preconditions={"runtime_ready": True},
            expected_old={"session": None},
            expected_new={"session": "session-1"},
        )

    def test_intent_is_durable_before_external_boundary(self):
        operation = self._intend()
        self.assertEqual(operation.state, "intended")
        self.assertEqual(json.loads(operation.intent_json), {"role": "implementation"})
        connection = sqlite3.connect(self.state_path)
        try:
            row = connection.execute(
                "SELECT state, subject_type FROM operation WHERE operation_id = ?",
                (operation.operation_id,),
            ).fetchone()
        finally:
            connection.close()
        self.assertEqual(row, ("intended", "session_create"))

    def test_complete_lifecycle_and_restart(self):
        operation = self._intend()
        started = self.journal.start(operation.operation_id)
        self.assertEqual(started.state, "started")
        completed = self.journal.complete(
            operation.operation_id,
            observed={"session_id": "session-1"},
            result={"status": "created"},
        )
        self.assertEqual(completed.state, "completed")
        self.assertEqual(
            json.loads(completed.observed_json), {"session_id": "session-1"}
        )

        reopened = Persistence(self.state_path)
        recovered = reopened.journal.get(operation.operation_id)
        self.assertEqual(recovered.state, "completed")
        self.assertEqual(json.loads(recovered.result_json), {"status": "created"})

    def test_incomplete_operation_remains_visible(self):
        operation = self._intend()
        self.journal.start(operation.operation_id)
        reopened = Persistence(self.state_path)
        recovered = reopened.journal.get(operation.operation_id)
        self.assertEqual(recovered.state, "started")
        self.assertIsNone(recovered.result_json)

    def test_invalid_transitions_are_rejected(self):
        operation = self._intend()
        with self.assertRaises(InvalidInputError) as raised:
            self.journal.complete(operation.operation_id, observed={"x": 1})
        self.assertEqual(raised.exception.code, "OPERATION_INVALID_TRANSITION")

        self.journal.start(operation.operation_id)
        with self.assertRaises(InvalidInputError):
            self.journal.start(operation.operation_id)
        self.journal.complete(operation.operation_id, observed={"x": 1})
        with self.assertRaises(InvalidInputError):
            self.journal.fail(operation.operation_id, observed={"x": 2})
        with self.assertRaises(InvalidInputError):
            self.journal.observe(operation.operation_id, {"late": True})

    def test_failure_and_ambiguity_are_distinct(self):
        failed = self._intend()
        self.journal.fail(failed.operation_id, observed={"phase": "before_boundary"})
        self.assertEqual(self.journal.get(failed.operation_id).state, "failed")

        ambiguous = self._intend()
        self.journal.start(ambiguous.operation_id)
        self.journal.mark_ambiguous(
            ambiguous.operation_id, observed={"boundary": "unknown"}
        )
        self.assertEqual(self.journal.get(ambiguous.operation_id).state, "ambiguous")
        with self.assertRaises(InvalidInputError):
            self.journal.complete(ambiguous.operation_id, observed={"late": True})

    def test_operation_identity_is_immutable(self):
        operation = self._intend()
        with self.assertRaises(sqlite3.IntegrityError):
            with self.persistence.database.transaction() as connection:
                connection.execute(
                    "UPDATE operation SET subject_id = ? WHERE operation_id = ?",
                    ("different-session", operation.operation_id),
                )
        with self.assertRaises(sqlite3.IntegrityError):
            with self.persistence.database.transaction() as connection:
                connection.execute(
                    "UPDATE operation SET intent_json = ? WHERE operation_id = ?",
                    ('{"tampered":true}', operation.operation_id),
                )

    def test_invalid_operation_inputs_are_rejected(self):
        with self.assertRaises(InvalidInputError):
            self.journal.intend(
                "not-a-run", "session_create", "s", "k", intent={}, preconditions={}
            )
        with self.assertRaises(InvalidInputError):
            self.journal.intend(
                self.run_id, "unknown", "s", "k", intent={}, preconditions={}
            )
        with self.assertRaises(InvalidInputError):
            self.journal.intend(
                self.run_id, "session_create", "", "k", intent={}, preconditions={}
            )
        with self.assertRaises(InvalidInputError):
            self.journal.intend(
                self.run_id, "session_create", "s", "", intent={}, preconditions={}
            )

    def test_session_create_is_a_distinct_subject(self):
        operation = self._intend()
        self.assertEqual(operation.subject_type, "session_create")
        self.assertEqual(operation.subject_id, "session-1")
        self.assertNotEqual(operation.subject_type, "dispatch")

    def test_rollback_leaves_no_operation(self):
        with self.assertRaises(RuntimeError):
            with self.persistence.transaction() as connection:
                self.journal.intend(
                    self.run_id,
                    "session_create",
                    "rolled-back",
                    "session_create",
                    intent={},
                    preconditions={},
                    connection=connection,
                )
                raise RuntimeError("abort")
        with self.persistence.read_connection() as connection:
            self.assertEqual(
                connection.execute(
                    "SELECT COUNT(*) FROM operation WHERE subject_id = 'rolled-back'"
                ).fetchone()[0],
                0,
            )
