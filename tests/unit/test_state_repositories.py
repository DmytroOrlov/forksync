import sqlite3
import tempfile
import unittest
from pathlib import Path

from forksync.config import PreparedSnapshot
from forksync.errors import InvalidInputError, SecurityFailure
from forksync.ids import content_sha256, new_id
from forksync.state.db import now_ms
from forksync.state.persistence import Persistence


def snapshot(project_id: str | None, scope: str = "project", version: int = 1) -> PreparedSnapshot:
    redacted = '{"limits":{"max_model_calls":10}}'
    return PreparedSnapshot(
        scope=scope,
        project_id=project_id,
        version=version,
        payload={"limits": {"max_model_calls": 10}},
        redacted_json=redacted,
        content_hash=content_sha256(redacted.encode()),
    )


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-repositories-")
        self.state_path = Path(self.directory.name) / "state.db"
        self.persistence = Persistence(self.state_path).initialize()
        self.repositories = self.persistence.repositories

    def tearDown(self):
        self.directory.cleanup()

    def _project_with_config(self, human_id: str = "project-1"):
        project = self.repositories.create_project(human_id)
        config = self.repositories.create_config_snapshot(
            snapshot(project.project_id)
        )
        return project, config

    def test_project_identity_uniqueness_and_timestamps(self):
        project = self.repositories.create_project("human-1")
        self.assertTrue(project.project_id.startswith("prj_"))
        self.assertEqual(project.status, "active")
        self.assertIsNotNone(project.created_at)
        self.assertGreaterEqual(project.updated_at, project.created_at)
        self.assertEqual(self.repositories.get_project(project.project_id), project)
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_project("human-1")
        self.assertEqual(raised.exception.code, "PROJECT_HUMAN_ID_DUPLICATE")
        reopened = Persistence(self.state_path)
        self.assertEqual(
            reopened.repositories.get_project(project.project_id).human_id, "human-1"
        )

    def test_config_snapshot_is_content_addressed_and_immutable(self):
        project, config = self._project_with_config()
        self.assertEqual(config.scope, "project")
        self.assertEqual(config.project_id, project.project_id)
        self.assertEqual(config.version, 1)
        self.assertEqual(config.content_hash, snapshot(project.project_id).content_hash)
        stored = self.persistence.artifacts.get(config.artifact_id)
        self.assertEqual(stored.decode("utf-8"), config.redacted_json)
        with self.assertRaises(InvalidInputError):
            self.repositories.create_config_snapshot(snapshot(project.project_id))
        original = self.repositories.get_config_snapshot(config.config_id)
        self.assertEqual(original.content_hash, config.content_hash)

    def test_atomic_configuration_activation(self):
        project, config = self._project_with_config()
        self.assertIsNone(project.active_config_id)
        before_update = self.repositories.get_project(project.project_id).updated_at
        activated = self.repositories.activate_config(project.project_id, config.config_id)
        self.assertEqual(activated.active_config_id, config.config_id)
        self.assertGreaterEqual(activated.updated_at, before_update)
        self.assertEqual(
            self.repositories.get_config_snapshot(config.config_id).content_hash,
            config.content_hash,
        )
        reopened = Persistence(self.state_path)
        self.assertEqual(
            reopened.repositories.get_project(project.project_id).active_config_id,
            config.config_id,
        )

    def test_cross_project_and_wrong_scope_activation_are_rejected(self):
        first, first_config = self._project_with_config("project-1")
        second = self.repositories.create_project("project-2")
        with self.assertRaises(SecurityFailure) as raised:
            self.repositories.activate_config(second.project_id, first_config.config_id)
        self.assertEqual(
            raised.exception.code, "CONFIG_CROSS_PROJECT_ACTIVATION"
        )

        global_config = self.repositories.create_config_snapshot(
            snapshot(None, scope="global")
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.activate_config(first.project_id, global_config.config_id)
        self.assertEqual(raised.exception.code, "CONFIG_ACTIVATION_SCOPE")

        run_config = self.repositories.create_config_snapshot(
            snapshot(first.project_id, scope="run")
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.activate_config(first.project_id, run_config.config_id)
        self.assertEqual(raised.exception.code, "CONFIG_ACTIVATION_SCOPE")

    def test_run_requires_project_scoped_configuration(self):
        first, first_config = self._project_with_config("project-1")
        second = self.repositories.create_project("project-2")
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_run(
                second.project_id, "main", first_config.config_id
            )
        self.assertEqual(raised.exception.code, "RUN_CONFIG_SCOPE")

        global_config = self.repositories.create_config_snapshot(
            snapshot(None, scope="global")
        )
        with self.assertRaises(InvalidInputError):
            self.repositories.create_run(
                first.project_id, "main", global_config.config_id
            )

    def test_run_target_pin_is_recorded_and_immutable(self):
        project, config = self._project_with_config()
        run = self.repositories.create_run(
            project.project_id,
            "origin/main",
            config.config_id,
            target_pin="a" * 40,
            budget_snapshot={"max_model_calls": 10},
        )
        self.assertTrue(run.run_id.startswith("run_"))
        self.assertEqual(run.target_pin, "a" * 40)
        self.assertEqual(run.budget_snapshot_json, '{"max_model_calls":10}')
        self.assertEqual(
            self.repositories.set_target_pin(run.run_id, "a" * 40).target_pin,
            "a" * 40,
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.set_target_pin(run.run_id, "b" * 40)
        self.assertEqual(raised.exception.code, "RUN_TARGET_PIN_IMMUTABLE")
        with self.assertRaises(sqlite3.IntegrityError):
            with self.persistence.transaction() as connection:
                connection.execute(
                    "UPDATE run SET target_pin = ? WHERE run_id = ?",
                    ("b" * 40, run.run_id),
                )

    def test_run_target_pin_can_be_recorded_once(self):
        project, config = self._project_with_config()
        run = self.repositories.create_run(
            project.project_id, "origin/main", config.config_id
        )
        pinned = self.repositories.set_target_pin(run.run_id, "c" * 40)
        self.assertEqual(pinned.target_pin, "c" * 40)
        reopened = Persistence(self.state_path)
        self.assertEqual(
            reopened.repositories.get_run(run.run_id).target_pin, "c" * 40
        )

    def test_minimum_runtime_profile_and_session_identity(self):
        project, config = self._project_with_config()
        run = self.repositories.create_run(
            project.project_id, "main", config.config_id
        )
        runtime = self.repositories.create_runtime_installation(
            installation_path="/independent/opencode",
            realpath="/independent/opencode",
            sha256="d" * 64,
            version="1.0",
        )
        profile = self.repositories.create_execution_profile(
            runtime.runtime_id,
            provider="provider",
            model="model",
            agent="implement",
            focus="enabled",
        )
        session = self.repositories.create_agent_session(
            run.run_id,
            profile.execution_profile_id,
            runtime.runtime_id,
            "implementation",
            session_id="session-1",
            requested_provider="provider",
            requested_model="model",
            requested_agent="implement",
            actual_provider="provider",
            actual_model="model",
            actual_agent="implement",
        )
        self.assertEqual(session.role, "implementation")
        self.assertEqual(session.status, "active")
        self.assertEqual(
            self.repositories.get_agent_session("session-1").session_id, "session-1"
        )
        with self.assertRaises(InvalidInputError):
            self.repositories.create_agent_session(
                run.run_id,
                profile.execution_profile_id,
                runtime.runtime_id,
                "implementation",
                session_id="session-1",
            )

    def test_session_runtime_must_match_profile(self):
        project, config = self._project_with_config()
        run = self.repositories.create_run(
            project.project_id, "main", config.config_id
        )
        runtime = self.repositories.create_runtime_installation(
            installation_path="/runtime-a",
            realpath="/runtime-a",
            sha256="e" * 64,
            version="1.0",
        )
        other_runtime = self.repositories.create_runtime_installation(
            installation_path="/runtime-b",
            realpath="/runtime-b",
            sha256="f" * 64,
            version="1.0",
        )
        profile = self.repositories.create_execution_profile(
            runtime.runtime_id,
            provider="provider",
            model="model",
            agent="implement",
            focus="enabled",
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_agent_session(
                run.run_id,
                profile.execution_profile_id,
                other_runtime.runtime_id,
                "implementation",
                session_id="session-mismatch",
            )
        self.assertEqual(raised.exception.code, "SESSION_RUNTIME_MISMATCH")

    def test_configuration_snapshot_hash_mismatch_is_rejected(self):
        project = self.repositories.create_project("project-1")
        prepared = PreparedSnapshot(
            scope="project",
            project_id=project.project_id,
            version=1,
            payload={},
            redacted_json="{}",
            content_hash="0" * 64,
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_config_snapshot(prepared)
        self.assertEqual(raised.exception.code, "CONFIG_HASH_MISMATCH")
