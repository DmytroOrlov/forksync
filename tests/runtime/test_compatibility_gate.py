"""S01 non-inference compatibility gate.

Actual-runtime lane inputs (explicit, non-secret environment variables):

- ``FORKSYNC_S01_RUNTIME_SOURCE``: authorized pinned executable copy input.
- ``FORKSYNC_S01_RUNTIME_SHA256``: exact operator-authorized SHA-256.
- ``FORKSYNC_S01_RUNTIME_VERSION``: exact pinned package version.
- ``FORKSYNC_S01_RETAINED_STATE``: optional controller-owned retained state path.

The native OS account is always the controller UID/account identity. A
``FORKSYNC_S01_OS_USERNAME`` value is ignored on the actual path.
"""

import hashlib
import json
import os
import pwd
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from forksync.errors import SecurityFailure
from forksync.runtime.http import RuntimeHTTPClient
from forksync.runtime.launch import (
    create_isolated_environment,
    launch_runtime,
    observe_version_output,
    probe_interpreter_executable,
)
from forksync.runtime.readiness import (
    JSON_PROBE_NAME,
    MARKDOWN_PROBE_NAME,
    await_readiness,
    build_trusted_command_projection,
)
from forksync.runtime.registration import (
    inspect_dependency_closure,
    observe_source_identity,
    register_controller_copy,
)
from forksync.state.persistence import Persistence
from tests.runtime.fixture_runtime import (
    configure_fixture,
    read_requests,
    write_fixture_installation,
)

DEFAULT_CANDIDATE = Path(
    "/Users/do/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode"
)
MAINTAINED_ROOTS = [
    Path("/Users/do/git/forksync"),
    Path("/Users/do/git/opencode"),
]
FIXTURE_INTERPRETER = probe_interpreter_executable("/usr/bin/python3")


def _authorized_source_inputs() -> dict[str, str] | None:
    source = os.environ.get("FORKSYNC_S01_RUNTIME_SOURCE")
    digest = os.environ.get("FORKSYNC_S01_RUNTIME_SHA256")
    version = os.environ.get("FORKSYNC_S01_RUNTIME_VERSION")
    if not source and not digest and not version:
        return None
    missing = [
        name
        for name, value in (
            ("FORKSYNC_S01_RUNTIME_SOURCE", source),
            ("FORKSYNC_S01_RUNTIME_SHA256", digest),
            ("FORKSYNC_S01_RUNTIME_VERSION", version),
        )
        if not value
    ]
    if missing:
        raise AssertionError(
            "incomplete actual-gate fixture inputs; missing: "
            + ", ".join(missing)
        )
    return {
        "source": source,
        "sha256": digest,
        "version": version,
        "os_username": pwd.getpwuid(os.getuid()).pw_name,
    }


def actual_input_state() -> dict[str, str]:
    try:
        inputs = _authorized_source_inputs()
    except AssertionError as exc:
        return {"status": "invalid", "reason": str(exc)}
    if inputs is None:
        return {
            "status": "absent",
            "reason": "explicit actual-runtime fixture inputs are absent",
        }
    observed = observe_source_identity(
        inputs["source"], maintained_roots=MAINTAINED_ROOTS
    )
    if observed["sha256"] != inputs["sha256"]:
        return {
            "status": "mismatch",
            "reason": (
                "explicitly supplied pin does not match the observed source: "
                f"expected {inputs['sha256']}, observed {observed['sha256']}"
            ),
            "observed_sha256": observed["sha256"],
            "observed_path": observed["path"],
        }
    if not observed["inside_maintained_root"]:
        return {
            "status": "unverified_provenance",
            "reason": (
                "actual fixture copy input is expected to be inside a "
                "maintained repository"
            ),
            "observed_sha256": observed["sha256"],
            "observed_path": observed["path"],
        }
    return {
        "status": "ready",
        "source": inputs["source"],
        "sha256": inputs["sha256"],
        "version": inputs["version"],
    }


def _evidence_directory() -> Path | None:
    raw = os.environ.get("FORKSYNC_S01_EVIDENCE_DIR")
    return None if not raw else Path(raw)


def _write_actual_observations(payload: dict) -> None:
    directory = _evidence_directory()
    if directory is None:
        return
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "actual-runtime-observations.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _reported_version(output: str) -> str | None:
    tokens = output.strip().split()
    if not tokens:
        return None
    token = tokens[-1]
    return token[1:] if token.startswith("v") else token


def _retained_state() -> Path:
    raw = os.environ.get("FORKSYNC_S01_RETAINED_STATE")
    path = (
        Path(raw).expanduser()
        if raw
        else Path.home() / ".local" / "state" / "forksync" / "s01-runtime"
    )
    resolved = path.resolve(strict=False)
    for maintained in MAINTAINED_ROOTS:
        if resolved.is_relative_to(maintained.resolve(strict=True)):
            raise AssertionError(
                "retained state must be outside every maintained repository"
            )
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path, 0o700)
    return path


class DeterministicCompatibilityGateTests(unittest.TestCase):
    """Full production-owner pipeline against a synthetic executable."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(
            prefix="forksync-s01-gate-fixture-"
        )
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.repository = self.root / "maintained-repository"
        self.repository.mkdir()
        self.source = self.root / "pinned-source"
        self.source_executable, _ = write_fixture_installation(self.source)
        self.digest = hashlib.sha256(
            self.source_executable.read_bytes()
        ).hexdigest()
        self.state = self.root / "controller-state"
        self.state.mkdir()
        self.persistence = Persistence(self.state / "state.db").initialize()
        self.project = self.state / "project"
        self.project.mkdir()
        self.registration = register_controller_copy(
            self.persistence.repositories,
            source_executable=self.source_executable,
            destination=self.state / "installations" / "fixture",
            expected_sha256=self.digest,
            maintained_roots=[self.repository],
            expected_version="1.2.3",
        )
        self.environment = create_isolated_environment(
            self.state / "environment"
        )
        configure_fixture(
            self.environment.directories["work"],
            version="1.2.3",
            commands=[JSON_PROBE_NAME, MARKDOWN_PROBE_NAME],
            command_delay=0.15,
            model_503_seconds=0.15,
        )
        self.trusted = build_trusted_command_projection(
            self.environment.directories["config"] + "/opencode"
        )
        self.trusted_sources = [
            (command.source_path, command.source_hash)
            for command in self.trusted
        ]

    def test_complete_non_inference_compatibility_pipeline(self):
        executable = self.registration.realpath
        closure = inspect_dependency_closure(
            executable, maintained_roots=[self.repository]
        )
        self.assertEqual(closure.version, "1.2.3")
        self.assertFalse(
            Path(self.registration.installation_path).is_relative_to(
                self.repository
            )
        )

        version_observation = observe_version_output(
            self.registration,
            executable=executable,
            repositories=self.persistence.repositories,
            environment=create_isolated_environment(
                self.state / "version-environment"
            ),
            maintained_roots=[self.repository],
            trusted_sources=(),
        )
        self.assertEqual(version_observation["stdout"], "1.2.3")
        self.assertEqual(version_observation["returncode"], 0)

        process = launch_runtime(
            self.registration,
            executable=executable,
            repositories=self.persistence.repositories,
            environment=self.environment,
            state_root=self.state,
            maintained_roots=[self.repository],
            trusted_sources=self.trusted_sources,
            deadline_seconds=15,
            os_username="fixture-user",
            application_support=self.root / "no-application-support",
            managed_preferences=self.root / "no-managed-preferences",
            expected_process_executable=FIXTURE_INTERPRETER,
        )
        try:
            client = RuntimeHTTPClient(
                password=process.environment.password,
                port=process.port,
            )
            result = await_readiness(
                registration=self.registration,
                executable=executable,
                process=process,
                client=client,
                expected_directory=self.environment.directories["work"],
                trusted_commands=self.trusted,
                expected_version=self.registration.version,
                persistence=self.persistence,
                deadline_seconds=20,
                poll_interval=0.05,
            )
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
            self.assertTrue(result.models)
            self.assertTrue(
                {JSON_PROBE_NAME, MARKDOWN_PROBE_NAME}.issubset(
                    {command.name for command in result.commands}
                )
            )
            self.assertEqual(len(result.command_manifest_records), 2)
            for record in result.command_manifest_records:
                self.assertFalse(record.callback_authorized)
                self.assertEqual(record.status, "discovery_unapproved")
            observed_summary = {
                "registration": {
                    "runtime_id": self.registration.runtime_id,
                    "installation_path": self.registration.installation_path,
                    "realpath": self.registration.realpath,
                    "sha256": self.registration.sha256,
                    "version": self.registration.version,
                    "dependency_closure_hash": (
                        self.registration.dependency_closure_hash
                    ),
                    "source": self.registration.source,
                    "owner_uid": self.registration.owner_uid,
                    "status": self.registration.status,
                },
                "source_copy_input": {
                    "path": str(self.source_executable),
                    "sha256": self.digest,
                },
                "process": {
                    "pid": process.observation.pid,
                    "owner_uid": process.observation.owner_uid,
                    "process_start": process.observation.process_start,
                    "executable_realpath": (
                        process.observation.executable_realpath
                    ),
                    "bound_address": process.observation.bound_address,
                },
                "version_output": version_observation,
                "info": {
                    "version": result.info.version,
                    "pid": result.info.pid,
                    "tls_ca_mode": result.info.tls_ca_mode,
                    "urls": list(result.info.urls),
                },
                "auth_rejection_status": 401,
                "readiness": result.summary(),
                "request_shapes": [
                    request["path"].split("?", 1)[0]
                    for request in client.request_log
                ],
            }
        finally:
            cleanup = process.terminate()
        observed_summary["cleanup"] = cleanup
        self.assertEqual(cleanup["status"], "terminated")
        with self.assertRaises(ProcessLookupError):
            os.kill(process.pid, 0)

        self.assertTrue(observed_summary["request_shapes"])
        for path in observed_summary["request_shapes"]:
            self.assertIn(
                path, {"/api/info", "/api/model", "/api/command"}
            )
        self.assertNotIn(
            "post", {item["method"].lower() for item in client.request_log}
        )

        reopened = Persistence(self.state / "state.db")
        self.assertEqual(reopened.verify(), 6)
        evidence = reopened.artifacts.get(result.evidence_artifact.artifact_id)
        evidence_payload = json.loads(evidence)
        self.assertEqual(
            evidence_payload["discovery_manifest_hash"],
            result.discovery_manifest_hash,
        )
        self.assertNotIn(
            process.environment.password, evidence.decode("utf-8")
        )
        manifests = reopened.repositories.list_command_manifests(
            self.registration.runtime_id,
            result.command_manifest_records[0].execution_profile_id,
        )
        self.assertEqual(
            {record.name for record in manifests},
            {JSON_PROBE_NAME, MARKDOWN_PROBE_NAME},
        )
        evidence_directory = _evidence_directory()
        if evidence_directory:
            (evidence_directory / "deterministic-runtime-observations.json").write_text(
                json.dumps(observed_summary, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )

    def test_authorized_candidate_identity_is_observed_without_execution(self):
        observed = observe_source_identity(
            DEFAULT_CANDIDATE, maintained_roots=MAINTAINED_ROOTS
        )
        self.assertTrue(observed["inside_maintained_root"])
        self.assertEqual(len(observed["sha256"]), 64)
        self.assertNotEqual(observed["path"], self.registration.realpath)


class ActualInputParsingTests(unittest.TestCase):
    def test_absent_inputs_are_distinguished(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(_authorized_source_inputs())
            self.assertEqual(actual_input_state()["status"], "absent")

    def test_complete_inputs_use_native_username_without_override(self):
        native = pwd.getpwuid(os.getuid()).pw_name
        environment = {
            "FORKSYNC_S01_RUNTIME_SOURCE": str(DEFAULT_CANDIDATE),
            "FORKSYNC_S01_RUNTIME_SHA256": "0" * 64,
            "FORKSYNC_S01_RUNTIME_VERSION": "1.0",
        }
        with mock.patch.dict(os.environ, environment, clear=True):
            inputs = _authorized_source_inputs()
        self.assertEqual(inputs["os_username"], native)

    def test_misleading_username_override_is_ignored(self):
        native = pwd.getpwuid(os.getuid()).pw_name
        environment = {
            "FORKSYNC_S01_RUNTIME_SOURCE": str(DEFAULT_CANDIDATE),
            "FORKSYNC_S01_RUNTIME_SHA256": "0" * 64,
            "FORKSYNC_S01_RUNTIME_VERSION": "1.0",
            "FORKSYNC_S01_OS_USERNAME": "attacker-account",
        }
        with mock.patch.dict(os.environ, environment, clear=True):
            inputs = _authorized_source_inputs()
        self.assertEqual(inputs["os_username"], native)
        self.assertNotEqual(inputs["os_username"], "attacker-account")

    def test_partial_inputs_are_rejected(self):
        environment = {
            "FORKSYNC_S01_RUNTIME_SOURCE": str(DEFAULT_CANDIDATE),
        }
        with mock.patch.dict(os.environ, environment, clear=True):
            status = actual_input_state()
        self.assertEqual(status["status"], "invalid")
        self.assertIn("missing", status["reason"])

    def test_pin_mismatch_is_distinguished_from_absence(self):
        observed = observe_source_identity(
            DEFAULT_CANDIDATE, maintained_roots=MAINTAINED_ROOTS
        )
        environment = {
            "FORKSYNC_S01_RUNTIME_SOURCE": str(DEFAULT_CANDIDATE),
            "FORKSYNC_S01_RUNTIME_SHA256": "0" * 64,
            "FORKSYNC_S01_RUNTIME_VERSION": "1.0",
        }
        with mock.patch.dict(os.environ, environment, clear=True):
            status = actual_input_state()
        self.assertEqual(status["status"], "mismatch")
        self.assertEqual(status["observed_sha256"], observed["sha256"])
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(actual_input_state()["status"], "absent")


class ActualRuntimeCompatibilityGateTests(unittest.TestCase):
    """Real pinned executable lane. Explicit HOLD when the input is absent."""

    def test_actual_runtime_non_inference_compatibility(self):
        state = actual_input_state()
        if state["status"] == "absent":
            observed = observe_source_identity(
                DEFAULT_CANDIDATE, maintained_roots=MAINTAINED_ROOTS
            )
            self.skipTest(
                "HOLD: actual runtime fixture inputs are absent. "
                f"observed_candidate_sha256={observed['sha256']}; "
                f"observed_candidate_path={observed['path']}; "
                "no executable was copied or launched"
            )
        if state["status"] != "ready":
            self.fail(f"HOLD: {state['reason']}")

        retained = _retained_state()
        persistence = Persistence(retained / "state.db").initialize()
        installation = retained / "installations" / "pinned"
        executable = installation / "bin" / "opencode"
        if installation.exists():
            if not executable.is_file():
                self.fail(
                    "HOLD: retained installation exists without the expected "
                    "executable"
                )
            digest = hashlib.sha256(executable.read_bytes()).hexdigest()
            if digest != state["sha256"]:
                self.fail(
                    "HOLD: retained installation hash differs from the explicit "
                    f"pin: expected {state['sha256']}, observed {digest}; the "
                    "retained installation was not overwritten"
                )
            registration = persistence.repositories.find_approved_runtime_by_realpath(
                str(executable.resolve())
            )
            if registration is None:
                self.fail(
                    "HOLD: retained installation has no approved registration"
                )
            if registration.version != state["version"]:
                self.fail(
                    "HOLD: retained installation version differs from the pin"
                )
            closure = inspect_dependency_closure(
                executable, maintained_roots=MAINTAINED_ROOTS
            )
            if closure.closure_hash != registration.dependency_closure_hash:
                self.fail(
                    "HOLD: retained installation closure differs from its "
                    "approved registration"
                )
        else:
            registration = register_controller_copy(
                persistence.repositories,
                source_executable=state["source"],
                destination=installation,
                expected_sha256=state["sha256"],
                maintained_roots=MAINTAINED_ROOTS,
                expected_version=state["version"],
            )
            executable = Path(registration.realpath)

        process = None
        observations: dict = {
            "status": "fail",
            "retained_state": str(retained),
            "registration": {
                "runtime_id": registration.runtime_id,
                "installation_path": registration.installation_path,
                "realpath": registration.realpath,
                "sha256": registration.sha256,
                "version": registration.version,
                "dependency_closure_hash": (
                    registration.dependency_closure_hash
                ),
                "source": registration.source,
                "owner_uid": registration.owner_uid,
                "status": registration.status,
            },
            "source": {
                "path": state["source"],
                "sha256": state["sha256"],
            },
            "request_shapes": [],
            "cleanup": None,
        }
        try:
            version_environment = create_isolated_environment(
                retained
                / "environments"
                / f"version-{secrets.token_hex(6)}"
            )
            version_observation = observe_version_output(
                registration,
                executable=executable,
                repositories=persistence.repositories,
                environment=version_environment,
                maintained_roots=MAINTAINED_ROOTS,
                trusted_sources=(),
                deadline_seconds=30,
            )
            observations["version_output"] = version_observation
            if version_observation["returncode"] != 0:
                self.fail(
                    "HOLD: runtime version command failed: "
                    f"{version_observation}"
                )
            reported_version = _reported_version(
                version_observation["stdout"]
            )
            observations["reported_version"] = reported_version
            if reported_version != state["version"]:
                self.fail(
                    "HOLD: runtime version output differs from the pin: "
                    f"expected {state['version']}, observed "
                    f"{version_observation['stdout']!r}"
                )

            environment = create_isolated_environment(
                retained
                / "environments"
                / f"run-{secrets.token_hex(6)}"
            )
            trusted = build_trusted_command_projection(
                environment.directories["config"] + "/opencode"
            )
            process = launch_runtime(
                registration,
                executable=executable,
                repositories=persistence.repositories,
                environment=environment,
                state_root=retained,
                maintained_roots=MAINTAINED_ROOTS,
                trusted_sources=[
                    (command.source_path, command.source_hash)
                    for command in trusted
                ],
                deadline_seconds=90,
            )
            observations["process"] = {
                "pid": process.observation.pid,
                "owner_uid": process.observation.owner_uid,
                "process_start": process.observation.process_start,
                "executable_realpath": (
                    process.observation.executable_realpath
                ),
                "bound_address": process.observation.bound_address,
            }
            client = RuntimeHTTPClient(
                password=process.environment.password,
                port=process.port,
                deadline_seconds=15,
            )
            result = await_readiness(
                registration=registration,
                executable=executable,
                process=process,
                client=client,
                expected_directory=environment.directories["work"],
                trusted_commands=trusted,
                expected_version=state["version"],
                persistence=persistence,
                deadline_seconds=90,
                poll_interval=0.2,
            )
            observations["readiness"] = result.summary()
            observations["request_shapes"] = [
                item["path"].split("?", 1)[0] for item in client.request_log
            ]
            observations["auth_rejection_status"] = 401
            observations["status"] = "running"
        except BaseException as exc:
            observations["failure"] = {
                "type": type(exc).__name__,
                "code": getattr(exc, "code", None),
                "message": str(exc)[:2000],
            }
            _write_actual_observations(observations)
            if process is not None:
                process.terminate()
            raise

        cleanup = process.terminate()
        observations["cleanup"] = cleanup
        if cleanup.get("status") != "terminated":
            observations["status"] = "cleanup_blocker"
            _write_actual_observations(observations)
            self.fail(
                f"S01 actual-runtime cleanup is unresolved: {cleanup}"
            )
        with self.assertRaises(ProcessLookupError):
            os.kill(process.pid, 0)

        final_closure = inspect_dependency_closure(
            executable, maintained_roots=MAINTAINED_ROOTS
        )
        final_digest = hashlib.sha256(executable.read_bytes()).hexdigest()
        current = persistence.repositories.get_runtime_installation(
            registration.runtime_id
        )
        observations["final_identity"] = {
            "executable_sha256": final_digest,
            "dependency_closure_hash": final_closure.closure_hash,
            "registration_status": current.status,
        }
        observations["retained_closure"] = {
            "closure_hash": final_closure.closure_hash,
            "manifest": final_closure.document,
        }
        if (
            final_digest != state["sha256"]
            or final_closure.closure_hash
            != registration.dependency_closure_hash
            or current.status != "approved"
        ):
            observations["status"] = "identity_changed"
            _write_actual_observations(observations)
            self.fail("HOLD: retained installation identity changed")

        self.assertTrue(observations["request_shapes"])
        for path in observations["request_shapes"]:
            self.assertIn(
                path, {"/api/info", "/api/model", "/api/command"}
            )
        self.assertNotIn(
            "post", {item["method"].lower() for item in client.request_log}
        )
        observations["status"] = "pass"
        observations["inference_boundary"] = {
            "methods": sorted(
                {item["method"] for item in client.request_log}
            ),
            "paths": sorted(set(observations["request_shapes"])),
            "prompt_or_command_dispatch": False,
        }
        _write_actual_observations(observations)


if __name__ == "__main__":
    unittest.main()


class EvidenceRunnerClassificationTests(unittest.TestCase):
    def _runner(self):
        from tests.runtime import s01_evidence

        return s01_evidence

    def _passing_s01(self, runner):
        identities = []
        for module, names in runner.REQUIRED_IDENTITIES.items():
            for name in names:
                identities.append({"test": name, "status": "ok", "detail": ""})
        identities.append({"test": runner.ACTUAL_TEST, "status": "ok", "detail": ""})
        modules = {
            module: {
                "total": len(names),
                "ok": len(names),
                "failure": 0,
                "error": 0,
                "skip": 0,
            }
            for module, names in runner.REQUIRED_IDENTITIES.items()
        }
        totals = {
            "total": sum(item["total"] for item in modules.values()),
            "ok": sum(item["ok"] for item in modules.values()),
            "failure": 0,
            "error": 0,
            "skip": 0,
        }
        return {
            "returncode": 0,
            "modules": modules,
            "totals": totals,
            "complete": True,
            "status": "pass",
            "test_identities": identities,
        }

    def _foundation(self):
        return {
            "status": "referenced_pass",
            "verified_file_hash": True,
            "result_verified": True,
            "source_applicable": True,
        }

    def _classify(self, runner, s01, actual, inputs=None):
        return runner.classify_gate_result(
            s01=s01,
            actual_evidence=actual,
            actual_inputs=inputs or {"status": "ready"},
            required_identities=runner.REQUIRED_IDENTITIES,
            source_manifest_hash="a" * 64,
            source_manifest_stable=True,
            foundation_reference=self._foundation(),
        )

    def _actual_pass(self):
        return {
            "status": "pass",
            "cleanup": {"status": "terminated"},
            "request_shapes": ["/api/info", "/api/model", "/api/command"],
        }

    def test_empty_log_is_not_a_pass(self):
        runner = self._runner()
        parsed, identities = runner._parse_verbose("", runner.S01_MODULES)
        self.assertFalse(parsed["complete"])
        self.assertEqual(parsed["status"], "fail")
        self.assertEqual(identities, [])

    def test_missing_module_is_a_failure(self):
        runner = self._runner()
        s01 = self._passing_s01(runner)
        s01["modules"]["tests.runtime.test_http"]["total"] = 0
        classification = self._classify(runner, s01, self._actual_pass())
        self.assertEqual(classification["exit_code"], 1)

    def test_mandatory_skip_is_a_hold(self):
        runner = self._runner()
        s01 = self._passing_s01(runner)
        for item in s01["test_identities"]:
            if item["test"] == runner.ACTUAL_TEST:
                item["status"] = "skipped"
        classification = self._classify(runner, s01, None)
        self.assertEqual(classification["exit_code"], 3)

    def test_failed_subprocess_is_a_failure(self):
        runner = self._runner()
        s01 = self._passing_s01(runner)
        s01["returncode"] = 1
        classification = self._classify(runner, s01, self._actual_pass())
        self.assertEqual(classification["exit_code"], 1)

    def test_missing_actual_evidence_is_a_hold(self):
        runner = self._runner()
        classification = self._classify(runner, self._passing_s01(runner), None)
        self.assertEqual(classification["exit_code"], 3)

    def test_unsuccessful_cleanup_is_a_hold(self):
        runner = self._runner()
        actual = self._actual_pass()
        actual["cleanup"] = {
            "status": "cleanup_blocker",
            "reason": "surviving child",
        }
        classification = self._classify(
            runner, self._passing_s01(runner), actual
        )
        self.assertEqual(classification["exit_code"], 3)

    def test_genuinely_successful_classification_is_a_pass(self):
        runner = self._runner()
        classification = self._classify(
            runner, self._passing_s01(runner), self._actual_pass()
        )
        self.assertEqual(classification["status"], "pass")
        self.assertEqual(classification["exit_code"], 0)

    def test_non_actual_mandatory_skip_is_a_failure(self):
        runner = self._runner()
        s01 = self._passing_s01(runner)
        s01["test_identities"][0]["status"] = "skipped"
        classification = self._classify(
            runner, s01, self._actual_pass()
        )
        self.assertEqual(classification["exit_code"], 1)

    def test_absent_actual_identity_is_not_a_pass(self):
        runner = self._runner()
        s01 = self._passing_s01(runner)
        s01["test_identities"] = [
            item
            for item in s01["test_identities"]
            if item["test"] != runner.ACTUAL_TEST
        ]
        classification = self._classify(
            runner, s01, self._actual_pass()
        )
        self.assertEqual(classification["exit_code"], 3)

    def test_duplicate_ordinary_identity_is_a_failure(self):
        runner = self._runner()
        s01 = self._passing_s01(runner)
        duplicate = dict(s01["test_identities"][0])
        s01["test_identities"].append(duplicate)
        classification = self._classify(
            runner, s01, self._actual_pass()
        )
        self.assertEqual(classification["exit_code"], 1)

    def test_duplicate_actual_identity_is_not_a_pass(self):
        runner = self._runner()
        s01 = self._passing_s01(runner)
        s01["test_identities"].append(
            {"test": runner.ACTUAL_TEST, "status": "ok", "detail": ""}
        )
        classification = self._classify(
            runner, s01, self._actual_pass()
        )
        self.assertEqual(classification["exit_code"], 1)

    def test_expected_failure_and_unexpected_success_are_failures(self):
        runner = self._runner()
        for status in ("expected failure", "unexpected success"):
            s01 = self._passing_s01(runner)
            s01["test_identities"][0]["status"] = status
            classification = self._classify(
                runner, s01, self._actual_pass()
            )
            self.assertEqual(classification["exit_code"], 1)

    def test_unstable_source_manifest_is_a_failure(self):
        runner = self._runner()
        classification = runner.classify_gate_result(
            s01=self._passing_s01(runner),
            actual_evidence=self._actual_pass(),
            actual_inputs={"status": "ready"},
            required_identities=runner.REQUIRED_IDENTITIES,
            source_manifest_hash="a" * 64,
            source_manifest_stable=False,
            foundation_reference=self._foundation(),
        )
        self.assertEqual(classification["exit_code"], 1)

    def test_invalid_foundation_reference_is_a_failure(self):
        runner = self._runner()
        foundation = self._foundation()
        foundation["source_applicable"] = False
        classification = runner.classify_gate_result(
            s01=self._passing_s01(runner),
            actual_evidence=self._actual_pass(),
            actual_inputs={"status": "ready"},
            required_identities=runner.REQUIRED_IDENTITIES,
            source_manifest_hash="a" * 64,
            source_manifest_stable=True,
            foundation_reference=foundation,
        )
        self.assertEqual(classification["exit_code"], 1)
