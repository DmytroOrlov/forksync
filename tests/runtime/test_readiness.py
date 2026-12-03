import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from forksync.errors import BlockedError, SecurityFailure
from forksync.runtime.http import (
    CommandInfo,
    InfoResponse,
    ModelInfo,
    RuntimeServiceUnavailable,
)
from forksync.runtime.launch import ProcessObservation
from forksync.runtime.readiness import (
    ReadinessUnavailable,
    await_readiness,
    build_trusted_command_projection,
)
from forksync.runtime.registration import (
    inspect_dependency_closure,
    register_controller_copy,
)
from forksync.state.persistence import Persistence
from tests.runtime.fixture_runtime import write_fixture_installation


def info_response(*, pid=1234, version="1.2.3", ca_mode="bundled"):
    return InfoResponse(
        version=version,
        pid=pid,
        hostname="fixture",
        urls=(),
        paths={"tmp": "/tmp/fixture"},
        tls_ca_mode=ca_mode,
        capabilities={"persistentPty": True},
        payload={
            "version": version,
            "pid": pid,
            "tlsCaMode": ca_mode,
            "capabilities": {"persistentPty": True},
        },
    )


def model_record(identifier="fixture-model"):
    return ModelInfo(
        identifier=identifier,
        model_id=identifier,
        provider_id="fixture-provider",
        name="Fixture Model",
        enabled=True,
        variants=("default",),
        payload={
            "id": identifier,
            "modelID": identifier,
            "providerID": "fixture-provider",
            "enabled": True,
            "variants": [{"id": "default"}],
        },
    )


def command_record(name, description="fixture command"):
    return CommandInfo(
        name=name,
        description=description,
        payload={"name": name, "description": description},
    )


class ScriptedClient:
    def __init__(
        self,
        *,
        info=None,
        model_script=None,
        command_script=None,
        directory=None,
        repeat_last=False,
        port=4567,
        host="127.0.0.1",
        auth_status=401,
    ):
        self.info_value = info or info_response()
        self.model_script = list(model_script or [])
        self.command_script = list(command_script or [])
        self.directory = directory
        self.repeat_last = repeat_last
        self.port = port
        self.host = host
        self.deadline_seconds = 10.0
        self.auth_status = auth_status
        self.calls = []
        self.last_model = None
        self.last_command = None

    def auth_rejection_status(self):
        self.calls.append(("auth",))
        return self.auth_status

    def info(self):
        self.calls.append(("info",))
        return self.info_value

    def models(self, directory):
        self.calls.append(("models", str(directory)))
        if not self.model_script:
            if not self.repeat_last:
                raise AssertionError("unexpected model poll")
            value = self.last_model
        else:
            value = self.model_script.pop(0)
            self.last_model = value
        if isinstance(value, BaseException):
            raise value
        return (
            SimpleNamespace(directory=str(directory)),
            tuple(value),
        )

    def commands(self, directory):
        self.calls.append(("commands", str(directory)))
        if not self.command_script:
            if not self.repeat_last:
                raise AssertionError("unexpected command poll")
            value = self.last_command
        else:
            value = self.command_script.pop(0)
            self.last_command = value
        if isinstance(value, BaseException):
            raise value
        return (
            SimpleNamespace(directory=str(directory)),
            tuple(value),
        )


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-readiness-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.repository = self.root / "repository"
        self.repository.mkdir()
        self.source = self.root / "source"
        self.executable, _ = write_fixture_installation(self.source)
        digest = hashlib.sha256(self.executable.read_bytes()).hexdigest()
        self.state = self.root / "state"
        self.state.mkdir()
        self.persistence = Persistence(self.state / "state.db").initialize()
        self.registration = register_controller_copy(
            self.persistence.repositories,
            source_executable=self.executable,
            destination=self.state / "runtime",
            expected_sha256=digest,
            maintained_roots=[self.repository],
            expected_version="1.2.3",
        )
        self.project = self.root / "project"
        self.project.mkdir()
        self.config = self.root / "config"
        self.trusted = build_trusted_command_projection(self.config)
        self.names = tuple(command.name for command in self.trusted)
        self.closure = inspect_dependency_closure(self.registration.realpath)
        self.process = SimpleNamespace(
            pid=1234,
            port=4567,
            observation=ProcessObservation(
                pid=1234,
                owner_uid=os.getuid(),
                process_start="1000.000001",
                executable_realpath=self.registration.realpath,
                bound_address="127.0.0.1:4567",
                alive=True,
            ),
        )
        self.observed = ProcessObservation(
            pid=1234,
            owner_uid=os.getuid(),
            process_start="1000.000001",
            executable_realpath=self.registration.realpath,
            bound_address="127.0.0.1:4567",
            alive=True,
        )

    def run_readiness(self, client, *, deadline_seconds=0.5, **kwargs):
        with mock.patch(
            "forksync.runtime.readiness.observe_process",
            return_value=self.observed,
        ):
            return await_readiness(
                registration=self.registration,
                executable=self.registration.realpath,
                process=self.process,
                client=client,
                expected_directory=self.project,
                trusted_commands=self.trusted,
                expected_version="1.2.3",
                persistence=self.persistence,
                deadline_seconds=deadline_seconds,
                poll_interval=0.01,
                sleep=lambda _seconds: None,
                **kwargs,
            )

    def test_initial_empty_registries_settle_after_bounded_discovery(self):
        client = ScriptedClient(
            model_script=[
                RuntimeServiceUnavailable("not ready"),
                [],
                [model_record()],
            ],
            command_script=[[], [command_record(name) for name in self.names]],
        )
        result = self.run_readiness(client)
        self.assertEqual(
            [stage.stage for stage in result.stages],
            [
                "installation",
                "process",
                "authenticated_info",
                "plugin_model",
                "command_registration",
            ],
        )
        self.assertEqual(result.info.pid, 1234)
        self.assertEqual(result.info.tls_ca_mode, "bundled")
        self.assertEqual(len(result.models), 1)
        self.assertEqual(
            {command.name for command in result.commands}, set(self.names)
        )
        records = self.persistence.repositories.list_command_manifests(
            self.registration.runtime_id,
            result.command_manifest_records[0].execution_profile_id,
        )
        self.assertEqual(len(records), 2)
        for record in records:
            self.assertFalse(record.callback_authorized)
            self.assertEqual(record.allowed_roles_json, "[]")
            self.assertEqual(record.argument_policy, "none")
            self.assertEqual(record.status, "discovery_unapproved")
            self.assertFalse(record.has_shell_expression)
        self.assertIsNotNone(result.process_observation_record)
        self.assertIsNotNone(result.evidence_artifact)
        artifact_ids = {
            record.evidence_artifact_id
            for record in result.trust_observation_records
        }
        self.assertEqual(
            artifact_ids, {result.evidence_artifact.artifact_id}
        )
        self.assertEqual(
            result.process_observation_record.evidence_artifact_id,
            result.evidence_artifact.artifact_id,
        )
        kinds = {
            record.kind for record in result.trust_observation_records
        }
        self.assertEqual(
            kinds,
            {
                "process_ownership",
                "tls_ca_attestation",
                "auth_boundary",
                "model_inventory",
                "command_registration",
                "discovery_manifest",
            },
        )

    def test_empty_model_inventory_at_deadline_is_a_precise_hold(self):
        client = ScriptedClient(
            model_script=[[]],
            command_script=[[command_record(name) for name in self.names]],
            repeat_last=True,
        )
        with self.assertRaises(ReadinessUnavailable) as raised:
            self.run_readiness(client, deadline_seconds=0.2)
        self.assertEqual(
            raised.exception.code, "RUNTIME_MODEL_INVENTORY_EMPTY"
        )

    def test_missing_required_probe_at_deadline_is_a_precise_hold(self):
        client = ScriptedClient(
            model_script=[[model_record()]],
            command_script=[[command_record(self.names[0])]],
            repeat_last=True,
        )
        with self.assertRaises(ReadinessUnavailable) as raised:
            self.run_readiness(client, deadline_seconds=0.05)
        self.assertEqual(
            raised.exception.code, "RUNTIME_COMMAND_REGISTRATION_MISSING"
        )
        self.assertIn(self.names[1], raised.exception.diagnostic.message)

    def test_info_pid_and_version_mismatches_are_rejected(self):
        client = ScriptedClient(
            info=info_response(pid=9999),
            model_script=[[model_record()]],
            command_script=[[command_record(name) for name in self.names]],
        )
        with self.assertRaises(SecurityFailure) as raised:
            self.run_readiness(client)
        self.assertEqual(raised.exception.code, "RUNTIME_INFO_PID_MISMATCH")

        client = ScriptedClient(
            info=info_response(version="9.9.9"),
            model_script=[[model_record()]],
            command_script=[[command_record(name) for name in self.names]],
        )
        with self.assertRaises(ReadinessUnavailable) as raised:
            self.run_readiness(client)
        self.assertEqual(raised.exception.code, "RUNTIME_VERSION_MISMATCH")

    def test_wrong_location_is_not_silently_accepted(self):
        class WrongLocationClient(ScriptedClient):
            def models(self, directory):
                raise SecurityFailure(
                    "wrong location",
                    code="RUNTIME_LOCATION_MISMATCH",
                    stage="runtime",
                )

        client = WrongLocationClient()
        with self.assertRaises(SecurityFailure) as raised:
            self.run_readiness(client)
        self.assertEqual(raised.exception.code, "RUNTIME_LOCATION_MISMATCH")

    def test_command_registry_alone_does_not_establish_plugin_readiness(self):
        client = ScriptedClient(
            model_script=[[]],
            command_script=[
                [command_record(name) for name in self.names]
            ],
            repeat_last=True,
        )
        with self.assertRaises(ReadinessUnavailable) as raised:
            self.run_readiness(client, deadline_seconds=0.2)
        self.assertEqual(
            raised.exception.code, "RUNTIME_MODEL_INVENTORY_EMPTY"
        )

    def test_absent_speckit_command_is_not_a_readiness_prerequisite(self):
        observed = [command_record(name) for name in self.names]
        self.assertNotIn(
            "speckit.implement", {command.name for command in observed}
        )
        client = ScriptedClient(
            model_script=[[model_record()]],
            command_script=[observed],
        )
        result = self.run_readiness(client)
        self.assertNotIn(
            "speckit.implement",
            {command.name for command in result.commands},
        )

    def test_projection_contains_only_inert_json_and_markdown_sources(self):
        files = sorted(
            path.relative_to(self.config).as_posix()
            for path in self.config.rglob("*")
            if path.is_file()
        )
        self.assertEqual(
            files,
            [
                "command/forksync-s01-markdown-probe.md",
                "opencode.json",
            ],
        )
        document = json.loads(
            (self.config / "opencode.json").read_text(encoding="utf-8")
        )
        self.assertEqual(set(document), {"commands"})
        self.assertEqual(
            set(document["commands"]), {"forksync-s01-json-probe"}
        )
        for command in self.trusted:
            self.assertFalse(command.callback_authorized)
            self.assertFalse(command.has_shell_expression)
            self.assertEqual(
                command.template_hash,
                hashlib.sha256(command.template.encode("utf-8")).hexdigest(),
            )

    def test_observed_command_names_do_not_establish_dispatch_authorization(self):
        client = ScriptedClient(
            model_script=[[model_record()]],
            command_script=[
                [command_record(name) for name in self.names]
                + [command_record("untrusted-observed-command")]
            ],
        )
        result = self.run_readiness(client)
        self.assertIn(
            "untrusted-observed-command",
            {command.name for command in result.commands},
        )
        records = self.persistence.repositories.list_command_manifests(
            self.registration.runtime_id,
            result.command_manifest_records[0].execution_profile_id,
        )
        self.assertEqual(
            {record.name for record in records}, set(self.names)
        )
        self.assertNotIn(
            "untrusted-observed-command",
            {record.name for record in records},
        )
        for record in records:
            self.assertFalse(record.callback_authorized)
            self.assertEqual(record.status, "discovery_unapproved")

    def test_wildcard_listener_is_rejected(self):
        from dataclasses import replace

        wildcard = replace(self.observed, bound_address="*:4567")
        client = ScriptedClient(
            model_script=[[model_record()]],
            command_script=[[command_record(name) for name in self.names]],
        )
        with mock.patch(
            "forksync.runtime.readiness.observe_process",
            return_value=wildcard,
        ):
            with self.assertRaises(SecurityFailure) as raised:
                await_readiness(
                    registration=self.registration,
                    executable=self.registration.realpath,
                    process=self.process,
                    client=client,
                    expected_directory=self.project,
                    trusted_commands=self.trusted,
                    expected_version="1.2.3",
                    persistence=self.persistence,
                    deadline_seconds=0.5,
                    sleep=lambda _seconds: None,
                )
        self.assertEqual(
            raised.exception.code, "RUNTIME_PROCESS_LISTENER_MISMATCH"
        )

    def test_wrong_process_executable_is_rejected(self):
        from dataclasses import replace

        wrong = replace(
            self.observed, executable_realpath="/another/executable"
        )
        client = ScriptedClient(
            model_script=[[model_record()]],
            command_script=[[command_record(name) for name in self.names]],
        )
        with mock.patch(
            "forksync.runtime.readiness.observe_process",
            return_value=wrong,
        ):
            with self.assertRaises(SecurityFailure) as raised:
                await_readiness(
                    registration=self.registration,
                    executable=self.registration.realpath,
                    process=self.process,
                    client=client,
                    expected_directory=self.project,
                    trusted_commands=self.trusted,
                    expected_version="1.2.3",
                    persistence=self.persistence,
                    deadline_seconds=0.5,
                    sleep=lambda _seconds: None,
                )
        self.assertEqual(
            raised.exception.code, "RUNTIME_PROCESS_EXECUTABLE_MISMATCH"
        )

    def test_client_must_be_bound_to_the_owned_port(self):
        client = ScriptedClient(port=9999)
        with self.assertRaises(SecurityFailure) as raised:
            self.run_readiness(client)
        self.assertEqual(raised.exception.code, "RUNTIME_ENDPOINT_UNTRUSTED")

    def test_wrong_password_not_rejected_fails_readiness(self):
        client = ScriptedClient(
            model_script=[[model_record()]],
            command_script=[[command_record(name) for name in self.names]],
            auth_status=200,
        )
        with self.assertRaises(SecurityFailure) as raised:
            self.run_readiness(client)
        self.assertEqual(raised.exception.code, "RUNTIME_AUTH_NOT_ENFORCED")

    def test_changed_trusted_source_is_rejected(self):
        Path(self.trusted[0].source_path).write_text(
            "changed", encoding="utf-8"
        )
        client = ScriptedClient(
            model_script=[[model_record()]],
            command_script=[[command_record(name) for name in self.names]],
        )
        with self.assertRaises(SecurityFailure) as raised:
            self.run_readiness(client)
        self.assertEqual(
            raised.exception.code, "RUNTIME_PROJECTION_CHANGED"
        )

    def test_process_disappearance_before_persistence_is_rejected(self):
        client = ScriptedClient(
            model_script=[[model_record()]],
            command_script=[[command_record(name) for name in self.names]],
        )
        disappeared = SecurityFailure(
            "process disappeared",
            code="RUNTIME_PROCESS_NOT_ALIVE",
            stage="runtime",
        )
        with mock.patch(
            "forksync.runtime.readiness.observe_process",
            side_effect=[self.observed, disappeared],
        ):
            with self.assertRaises(SecurityFailure) as raised:
                await_readiness(
                    registration=self.registration,
                    executable=self.registration.realpath,
                    process=self.process,
                    client=client,
                    expected_directory=self.project,
                    trusted_commands=self.trusted,
                    expected_version="1.2.3",
                    persistence=self.persistence,
                    deadline_seconds=0.5,
                    sleep=lambda _seconds: None,
                )
        self.assertEqual(
            raised.exception.code, "RUNTIME_PROCESS_NOT_ALIVE"
        )

    def test_evidence_survives_reopening_the_single_persistence_owner(self):
        client = ScriptedClient(
            model_script=[[model_record()]],
            command_script=[[command_record(name) for name in self.names]],
        )
        result = self.run_readiness(client)
        reopened = Persistence(self.state / "state.db")
        self.assertEqual(reopened.verify(), 2)
        self.assertEqual(
            reopened.repositories.get_runtime_installation(
                self.registration.runtime_id
            ).runtime_id,
            self.registration.runtime_id,
        )
        observation = reopened.repositories.get_runtime_process_observation(
            result.process_observation_record.observation_id
        )
        self.assertEqual(observation.pid, 1234)
        self.assertEqual(observation.result, "pass")
        artifact = reopened.artifacts.get(result.evidence_artifact.artifact_id)
        payload = json.loads(artifact)
        self.assertEqual(
            payload["discovery_manifest_hash"],
            result.discovery_manifest_hash,
        )
        self.assertNotIn(
            "OPENCODE_SERVER_PASSWORD", artifact.decode("utf-8")
        )


if __name__ == "__main__":
    unittest.main()
