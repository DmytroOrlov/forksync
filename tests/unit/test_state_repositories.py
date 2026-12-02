import sqlite3
import tempfile
import unittest
from pathlib import Path

from forksync.config import (
    PreparedSnapshot,
    canonical_json,
    parse_global_config,
    prepare_global_snapshot,
    prepare_project_snapshot,
    prepare_run_snapshot,
)
from forksync.errors import InvalidInputError, SecurityFailure
from forksync.ids import content_sha256
from forksync.state.persistence import Persistence
from tests.fixtures.configuration import (
    create_project_run,
    global_config_from_snapshot,
    make_global_snapshot,
    make_project_snapshot,
    valid_payload,
)


def prepared_snapshot(
    *,
    scope: str,
    project_id: str | None,
    version: int,
    settings: dict,
    parents: dict[str, str],
    payload: dict | None = None,
) -> PreparedSnapshot:
    canonical = canonical_json(settings)
    return PreparedSnapshot(
        scope=scope,
        project_id=project_id,
        version=version,
        payload=settings if payload is None else payload,
        redacted_json=canonical,
        content_hash=content_sha256(canonical.encode()),
        parents=parents,
    )


class RepositoryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-repositories-")
        self.state_path = Path(self.directory.name) / "state.db"
        self.persistence = Persistence(self.state_path).initialize()
        self.repositories = self.persistence.repositories

    def tearDown(self):
        self.directory.cleanup()

    def _config_count(self) -> int:
        with self.persistence.read_connection() as connection:
            return int(
                connection.execute("SELECT COUNT(*) FROM config_snapshot").fetchone()[0]
            )

    def _artifact_count(self) -> int:
        with self.persistence.read_connection() as connection:
            return int(connection.execute("SELECT COUNT(*) FROM artifact").fetchone()[0])

    def _project_with_config(self, human_id: str = "project-1"):
        project = self.repositories.create_project(human_id)
        global_snapshot = make_global_snapshot(self.persistence)
        project_snapshot = make_project_snapshot(
            self.persistence,
            project.project_id,
            global_snapshot=global_snapshot,
        )
        return project, project_snapshot, global_snapshot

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

    def test_config_snapshot_is_content_addressed_and_provenanced(self):
        project, config, global_snapshot = self._project_with_config()
        self.assertEqual(config.scope, "project")
        self.assertEqual(config.project_id, project.project_id)
        self.assertEqual(config.version, 1)
        document = self.repositories.get_snapshot_document(config.config_id)
        self.assertEqual(document["snapshot_schema"], "1.0")
        self.assertEqual(
            document["parents"], {"global_config_id": global_snapshot.config_id}
        )
        stored = self.persistence.artifacts.get(config.artifact_id)
        self.assertEqual(stored.decode("utf-8"), config.redacted_json)
        self.assertEqual(
            config.content_hash,
            content_sha256(config.redacted_json.encode()),
        )
        original = self.repositories.get_config_snapshot(config.config_id)
        self.assertEqual(original.content_hash, config.content_hash)

    def test_atomic_configuration_activation(self):
        project, config, _ = self._project_with_config()
        self.assertIsNone(project.active_config_id)
        before_update = self.repositories.get_project(project.project_id).updated_at
        activated = self.repositories.activate_config(project.project_id, config.config_id)
        self.assertEqual(activated.active_config_id, config.config_id)
        self.assertGreaterEqual(activated.updated_at, before_update)
        reopened = Persistence(self.state_path)
        self.assertEqual(
            reopened.repositories.get_project(project.project_id).active_config_id,
            config.config_id,
        )

    def test_cross_project_and_wrong_scope_activation_are_rejected(self):
        first, first_config, _ = self._project_with_config("project-1")
        second = self.repositories.create_project("project-2")
        with self.assertRaises(SecurityFailure) as raised:
            self.repositories.activate_config(second.project_id, first_config.config_id)
        self.assertEqual(
            raised.exception.code, "CONFIG_CROSS_PROJECT_ACTIVATION"
        )

        global_snapshot = make_global_snapshot(self.persistence)
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.activate_config(
                first.project_id, global_snapshot.config_id
            )
        self.assertEqual(raised.exception.code, "CONFIG_ACTIVATION_SCOPE")

    def test_run_requires_run_scoped_configuration(self):
        first, first_config, global_snapshot = self._project_with_config("project-1")
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_run(
                first.project_id, "main", first_config.config_id
            )
        self.assertEqual(raised.exception.code, "RUN_CONFIG_SCOPE")

        global_only = make_global_snapshot(self.persistence)
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_run(
                first.project_id, "main", global_only.config_id
            )
        self.assertEqual(raised.exception.code, "RUN_CONFIG_SCOPE")

    def test_run_target_pin_is_recorded_and_immutable(self):
        fixture = create_project_run(self.persistence)
        self.assertEqual(fixture.run.target_pin, None)
        pinned = self.repositories.set_target_pin(
            fixture.run_id, "a" * 40
        )
        self.assertEqual(pinned.target_pin, "a" * 40)
        self.assertEqual(
            self.repositories.set_target_pin(fixture.run_id, "a" * 40).target_pin,
            "a" * 40,
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.set_target_pin(fixture.run_id, "b" * 40)
        self.assertEqual(raised.exception.code, "RUN_TARGET_PIN_IMMUTABLE")
        with self.assertRaises(sqlite3.IntegrityError):
            with self.persistence.transaction() as connection:
                connection.execute(
                    "UPDATE run SET target_pin = ? WHERE run_id = ?",
                    ("b" * 40, fixture.run_id),
                )

    def test_minimum_runtime_profile_and_session_identity(self):
        fixture = create_project_run(self.persistence)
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
            fixture.run_id,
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
        with self.assertRaises(InvalidInputError):
            self.repositories.create_agent_session(
                fixture.run_id,
                profile.execution_profile_id,
                runtime.runtime_id,
                "implementation",
                session_id="session-1",
            )

    def test_session_runtime_must_match_profile(self):
        fixture = create_project_run(self.persistence)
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
                fixture.run_id,
                profile.execution_profile_id,
                other_runtime.runtime_id,
                "implementation",
                session_id="session-mismatch",
            )
        self.assertEqual(raised.exception.code, "SESSION_RUNTIME_MISMATCH")

    def test_project_parent_cannot_weaken_global_authority(self):
        project = self.repositories.create_project("project-1")
        global_snapshot = make_global_snapshot(self.persistence)
        before_configs = self._config_count()
        before_artifacts = self._artifact_count()
        malicious = prepared_snapshot(
            scope="project",
            project_id=project.project_id,
            version=1,
            settings={"security": {"require_bundled_ca": False}},
            parents={"global_config_id": global_snapshot.config_id},
        )
        with self.assertRaises(Exception) as raised:
            self.repositories.create_config_snapshot(malicious)
        self.assertEqual(raised.exception.code, "CONFIG_TRUST_WEAKENING")
        self.assertEqual(self._config_count(), before_configs)
        self.assertEqual(self._artifact_count(), before_artifacts)

    def test_run_cannot_raise_project_tightened_limits(self):
        project = self.repositories.create_project("project-1")
        global_snapshot = make_global_snapshot(self.persistence)
        project_snapshot = make_project_snapshot(
            self.persistence,
            project.project_id,
            global_snapshot=global_snapshot,
            overrides={"limits": {"max_model_calls": 10}},
        )
        before_configs = self._config_count()
        before_artifacts = self._artifact_count()
        run = prepared_snapshot(
            scope="run",
            project_id=project.project_id,
            version=1,
            settings={"limits": {"max_model_calls": 20}},
            parents={
                "global_config_id": global_snapshot.config_id,
                "project_config_id": project_snapshot.config_id,
            },
        )
        with self.assertRaises(Exception) as raised:
            self.repositories.create_config_snapshot(run)
        self.assertEqual(raised.exception.code, "CONFIG_TRUST_WEAKENING")
        self.assertEqual(self._config_count(), before_configs)
        self.assertEqual(self._artifact_count(), before_artifacts)

    def test_mutated_global_view_does_not_authorize_weakening(self):
        project = self.repositories.create_project("project-1")
        global_snapshot = make_global_snapshot(self.persistence)
        global_config = global_config_from_snapshot(
            self.persistence, global_snapshot.config_id
        )
        global_config.payload["security"]["require_bundled_ca"] = False
        with self.assertRaises(TypeError):
            global_config.profiles["injected"] = object()
        with self.assertRaises(TypeError):
            global_config.profiles["terra-low"].role_agents["planning"] = "tampered"
        with self.assertRaises(Exception) as raised:
            self.repositories.create_config_snapshot(
                prepared_snapshot(
                    scope="project",
                    project_id=project.project_id,
                    version=1,
                    settings={"security": {"require_bundled_ca": False}},
                    parents={"global_config_id": global_snapshot.config_id},
                )
            )
        self.assertEqual(raised.exception.code, "CONFIG_TRUST_WEAKENING")

    def test_mismatched_canonical_json_and_payload_rejected(self):
        project = self.repositories.create_project("project-1")
        global_snapshot = make_global_snapshot(self.persistence)
        before_configs = self._config_count()
        before_artifacts = self._artifact_count()
        prepared = prepared_snapshot(
            scope="project",
            project_id=project.project_id,
            version=1,
            settings={"limits": {"max_model_calls": 10}},
            parents={"global_config_id": global_snapshot.config_id},
            payload={"limits": {"max_model_calls": 999}},
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_config_snapshot(prepared)
        self.assertEqual(raised.exception.code, "CONFIG_PAYLOAD_MISMATCH")
        self.assertEqual(self._config_count(), before_configs)
        self.assertEqual(self._artifact_count(), before_artifacts)

    def test_direct_secret_snapshot_is_rejected_before_publication(self):
        before_configs = self._config_count()
        before_artifacts = self._artifact_count()
        secret_settings = {"password": "synthetic-sentinel"}
        prepared = prepared_snapshot(
            scope="global",
            project_id=None,
            version=99,
            settings=secret_settings,
            parents={},
        )
        with self.assertRaises(Exception) as raised:
            self.repositories.create_config_snapshot(prepared)
        self.assertIn(
            raised.exception.code,
            {"CONFIG_SECRET_FIELD", "CONFIG_UNKNOWN_KEY"},
        )
        self.assertEqual(self._config_count(), before_configs)
        self.assertEqual(self._artifact_count(), before_artifacts)
        with self.persistence.read_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM artifact").fetchone()[0],
                0,
            )

    def test_malformed_and_noncanonical_snapshot_json_rejected(self):
        project = self.repositories.create_project("project-1")
        global_snapshot = make_global_snapshot(self.persistence)
        before_configs = self._config_count()
        noncanonical = PreparedSnapshot(
            scope="project",
            project_id=project.project_id,
            version=1,
            payload={"limits": {"max_model_calls": 5}},
            redacted_json=' { "limits": {"max_model_calls": 5} } ',
            content_hash=content_sha256(
                b' { "limits": {"max_model_calls": 5} } '
            ),
            parents={"global_config_id": global_snapshot.config_id},
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_config_snapshot(noncanonical)
        self.assertEqual(raised.exception.code, "CONFIG_NONCANONICAL")
        malformed = PreparedSnapshot(
            scope="project",
            project_id=project.project_id,
            version=1,
            payload={},
            redacted_json="{",
            content_hash=content_sha256(b"{"),
            parents={"global_config_id": global_snapshot.config_id},
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_config_snapshot(malformed)
        self.assertEqual(raised.exception.code, "CONFIG_JSON_INVALID")
        self.assertEqual(self._config_count(), before_configs)

    def test_incorrect_parent_references_are_rejected(self):
        project = self.repositories.create_project("project-1")
        other_project = self.repositories.create_project("project-2")
        global_one = make_global_snapshot(self.persistence)
        global_two = make_global_snapshot(self.persistence)
        project_snapshot = make_project_snapshot(
            self.persistence,
            project.project_id,
            global_snapshot=global_one,
        )
        with self.assertRaises(Exception) as raised:
            self.repositories.create_config_snapshot(
                prepared_snapshot(
                    scope="project",
                    project_id=project.project_id,
                    version=2,
                    settings={},
                    parents={"global_config_id": "0" * 32},
                )
            )
        self.assertEqual(raised.exception.code, "CONFIG_UNKNOWN")

        wrong_global = prepared_snapshot(
            scope="run",
            project_id=project.project_id,
            version=1,
            settings={},
            parents={
                "global_config_id": global_two.config_id,
                "project_config_id": project_snapshot.config_id,
            },
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_config_snapshot(wrong_global)
        self.assertEqual(raised.exception.code, "CONFIG_PARENT_INVALID")

        wrong_project = prepared_snapshot(
            scope="run",
            project_id=other_project.project_id,
            version=1,
            settings={},
            parents={
                "global_config_id": global_one.config_id,
                "project_config_id": project_snapshot.config_id,
            },
        )
        with self.assertRaises(SecurityFailure) as raised:
            self.repositories.create_config_snapshot(wrong_project)
        self.assertEqual(
            raised.exception.code, "CONFIG_CROSS_PROJECT_ACTIVATION"
        )

    def test_parent_version_changes_do_not_reinterpret_existing_run(self):
        fixture = create_project_run(
            self.persistence,
            "versioned-project",
            project_overrides={"limits": {"max_model_calls": 10}},
            run_overrides={"limits": {"max_model_calls": 5}},
        )
        original = self.repositories.get_snapshot_document(
            fixture.run_snapshot.config_id
        )
        self.assertEqual(original["settings"]["limits"]["max_model_calls"], 5)

        global_v2 = make_global_snapshot(self.persistence, version=2)
        project_v2 = make_project_snapshot(
            self.persistence,
            fixture.project_id,
            global_snapshot=global_v2,
            version=2,
            overrides={"limits": {"max_model_calls": 100}},
        )
        self.repositories.activate_config(fixture.project_id, project_v2.config_id)
        after = self.repositories.get_snapshot_document(
            fixture.run_snapshot.config_id
        )
        self.assertEqual(
            after["parents"]["project_config_id"], fixture.project_snapshot.config_id
        )
        self.assertEqual(after["settings"]["limits"]["max_model_calls"], 5)
        self.assertEqual(
            self.repositories.get_run(fixture.run_id).config_id,
            fixture.run_snapshot.config_id,
        )

    def test_missing_project_is_rejected_before_artifact_publication(self):
        global_snapshot = make_global_snapshot(self.persistence)
        before_configs = self._config_count()
        before_artifacts = self._artifact_count()
        prepared = prepared_snapshot(
            scope="project",
            project_id="prj_" + "0" * 32,
            version=1,
            settings={},
            parents={"global_config_id": global_snapshot.config_id},
        )
        with self.assertRaises(InvalidInputError) as raised:
            self.repositories.create_config_snapshot(prepared)
        self.assertEqual(raised.exception.code, "PROJECT_UNKNOWN")
        self.assertEqual(self._config_count(), before_configs)
        self.assertEqual(self._artifact_count(), before_artifacts)

    def test_transaction_local_configuration_chain_commits(self):
        project = self.repositories.create_project("tx-project")
        global_config = parse_global_config(valid_payload())
        with self.persistence.transaction() as connection:
            parent = self.repositories.create_config_snapshot(
                prepare_global_snapshot(valid_payload(), version=1),
                connection=connection,
            )
            project_snapshot = self.repositories.create_config_snapshot(
                prepare_project_snapshot(
                    {},
                    project_id=project.project_id,
                    version=1,
                    global_config=global_config,
                    parents={"global_config_id": parent.config_id},
                ),
                connection=connection,
            )
            run_snapshot = self.repositories.create_config_snapshot(
                prepare_run_snapshot(
                    {"limits": {"max_model_calls": 5}},
                    project_id=project.project_id,
                    version=1,
                    global_config=global_config,
                    project_payload={},
                    parents={
                        "global_config_id": parent.config_id,
                        "project_config_id": project_snapshot.config_id,
                    },
                ),
                connection=connection,
            )

        self.repositories.activate_config(
            project.project_id, project_snapshot.config_id
        )
        reopened = Persistence(self.state_path)
        document = reopened.repositories.get_snapshot_document(
            run_snapshot.config_id
        )
        self.assertEqual(
            document["parents"],
            {
                "global_config_id": parent.config_id,
                "project_config_id": project_snapshot.config_id,
            },
        )
        self.assertEqual(document["settings"]["limits"]["max_model_calls"], 5)
        self.assertEqual(
            reopened.repositories.get_project(project.project_id).active_config_id,
            project_snapshot.config_id,
        )
        self.assertEqual(
            reopened.artifacts.get(run_snapshot.artifact_id),
            run_snapshot.redacted_json.encode(),
        )

    def test_transaction_rollback_leaves_no_configuration_or_metadata(self):
        project = self.repositories.create_project("rollback-project")
        global_config = parse_global_config(valid_payload())
        with self.assertRaises(RuntimeError):
            with self.persistence.transaction() as connection:
                parent = self.repositories.create_config_snapshot(
                    prepare_global_snapshot(valid_payload(), version=1),
                    connection=connection,
                )
                self.repositories.create_config_snapshot(
                    prepare_project_snapshot(
                        {},
                        project_id=project.project_id,
                        version=1,
                        global_config=global_config,
                        parents={"global_config_id": parent.config_id},
                    ),
                    connection=connection,
                )
                raise RuntimeError("rollback configuration chain")
        self.assertEqual(self._config_count(), 0)
        self.assertEqual(self._artifact_count(), 0)
        self.assertGreaterEqual(len(self.persistence.artifacts.find_orphans()), 1)

    def test_configuration_identity_survives_restart(self):
        fixture = create_project_run(
            self.persistence,
            "restart-config",
            project_overrides={"limits": {"max_model_calls": 10}},
        )
        reopened = Persistence(self.state_path)
        project = reopened.repositories.get_project(fixture.project_id)
        self.assertEqual(project.active_config_id, fixture.project_snapshot.config_id)
        run = reopened.repositories.get_run(fixture.run_id)
        self.assertEqual(run.config_id, fixture.run_snapshot.config_id)
        document = reopened.repositories.get_snapshot_document(
            fixture.run_snapshot.config_id
        )
        self.assertEqual(document["settings"]["limits"]["max_model_calls"], 10)
        self.assertTrue(document["settings"]["security"]["require_bundled_ca"])
