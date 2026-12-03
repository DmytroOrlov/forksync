import hashlib
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from forksync.errors import BlockedError, RecoverableError, SecurityFailure
from forksync.runtime.http import RuntimeHTTPClient
from forksync.runtime.launch import (
    LaunchFailure,
    ProcessObservation,
    create_isolated_environment,
    inspect_startup_sources,
    launch_runtime,
    observe_version_output,
    probe_interpreter_executable,
    require_startup_isolation,
)
from forksync.runtime.readiness import build_trusted_command_projection
from forksync.runtime.registration import (
    inspect_dependency_closure,
    register_controller_copy,
)
from forksync.state.persistence import Persistence
from tests.runtime.fixture_runtime import (
    configure_fixture,
    environment_snapshot,
    write_fixture_installation,
)

PROBE_NAMES = ["forksync-s01-json-probe", "forksync-s01-markdown-probe"]
INTERPRETER = probe_interpreter_executable("/usr/bin/python3")


class LaunchFixture(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-launch-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.repository = self.root / "repository"
        self.repository.mkdir()
        self.source = self.root / "source"
        self.executable, _ = write_fixture_installation(self.source)
        self.digest = hashlib.sha256(self.executable.read_bytes()).hexdigest()
        self.state = self.root / "state"
        self.state.mkdir()
        self.persistence = Persistence(self.state / "state.db").initialize()
        self.registration = register_controller_copy(
            self.persistence.repositories,
            source_executable=self.executable,
            destination=self.state / "runtime",
            expected_sha256=self.digest,
            maintained_roots=[self.repository],
            expected_version="1.2.3",
        )
        self._environment_counter = 0
        self.fixture_options = {
            "version": "1.2.3",
            "commands": PROBE_NAMES,
        }

    def make_environment(self, **options):
        self._environment_counter += 1
        environment = create_isolated_environment(
            self.state / f"environment-{self._environment_counter}"
        )
        fixture_options = dict(self.fixture_options)
        fixture_options.update(options)
        configure_fixture(
            environment.directories["work"], **fixture_options
        )
        return environment

    def launch(self, *, environment=None, trusted_sources=(), **kwargs):
        selected_environment = environment or self.make_environment()
        options = {
            "repositories": self.persistence.repositories,
            "environment": selected_environment,
            "state_root": self.state,
            "maintained_roots": [self.repository],
            "trusted_sources": trusted_sources,
            "os_username": "fixture-user",
            "application_support": self.root / "no-application-support",
            "managed_preferences": self.root / "no-managed-preferences",
            "expected_process_executable": INTERPRETER,
        }
        options.update(kwargs)
        return launch_runtime(
            self.registration,
            executable=self.registration.realpath,
            **options,
        )


class IsolatedEnvironmentTests(LaunchFixture):
    def test_environment_is_explicit_and_excludes_ambient_injection(self):
        sentinels = {
            "HTTP_PROXY": "http://ambient.invalid:8080",
            "HTTPS_PROXY": "http://ambient.invalid:8080",
            "NODE_OPTIONS": "--require=/tmp/ambient.js",
            "BUN_OPTIONS": "--preload=/tmp/ambient.js",
            "SSL_CERT_FILE": "/tmp/ambient-ca.pem",
            "NODE_EXTRA_CA_CERTS": "/tmp/ambient-ca.pem",
            "OPENCODE_PASSWORD": "ambient-password",
            "OPENCODE_CONFIG_CONTENT": "{}",
        }
        with mock.patch.dict(os.environ, sentinels):
            environment = create_isolated_environment(self.root / "isolated")
        child = environment.child_environment()
        for key in sentinels:
            self.assertNotIn(key, child)
        self.assertEqual(
            child["OPENCODE_CONFIG_PROJECT_DISABLE"], "1"
        )
        self.assertEqual(child["OPENCODE_DISABLE_PROJECT_CONFIG"], "1")
        self.assertEqual(child["OPENCODE_DISABLE_MODELS_FETCH"], "1")
        self.assertEqual(child["OPENCODE_DISABLE_CLAUDE_CODE"], "1")
        self.assertEqual(child["PATH"], "/usr/bin:/bin:/usr/sbin:/sbin")
        self.assertTrue(child["OPENCODE_SERVER_PASSWORD"])
        self.assertNotIn(
            child["OPENCODE_SERVER_PASSWORD"], environment.redacted()["values"]
        )
        for directory in environment.directories.values():
            self.assertTrue(Path(directory).is_dir())
            self.assertEqual(
                Path(directory).stat().st_mode & 0o777,
                0o700,
            )

    def test_environment_creation_never_adopts_existing_directories(self):
        target = self.root / "existing"
        target.mkdir()
        (target / "marker").write_text("existing", encoding="utf-8")
        with self.assertRaises(SecurityFailure) as raised:
            create_isolated_environment(target)
        self.assertEqual(
            raised.exception.code, "RUNTIME_ENVIRONMENT_EXISTS"
        )
        self.assertEqual(
            (target / "marker").read_text(encoding="utf-8"), "existing"
        )

    def test_launched_process_sees_only_the_explicit_environment(self):
        with mock.patch.dict(
            os.environ,
            {
                "OPENCODE_PASSWORD": "ambient-password",
                "HTTPS_PROXY": "http://ambient.invalid:8080",
                "NODE_OPTIONS": "--require=/tmp/ambient.js",
            },
        ):
            environment = self.make_environment()
            process = self.launch(environment=environment, deadline_seconds=10)
        self.addCleanup(process.terminate)
        snapshot = environment_snapshot(environment.directories["work"])
        self.assertNotIn("OPENCODE_PASSWORD", snapshot)
        self.assertNotIn("HTTPS_PROXY", snapshot)
        self.assertNotIn("NODE_OPTIONS", snapshot)
        self.assertNotIn("OPENCODE_SERVER_PASSWORD", snapshot)
        self.assertEqual(snapshot["HOME"], environment.directories["home"])
        self.assertEqual(
            snapshot["OPENCODE_CONFIG_DIR"],
            environment.directories["config"] + "/opencode",
        )

    def test_prepared_trusted_projection_is_the_launched_configuration(self):
        environment = self.make_environment()
        trusted = build_trusted_command_projection(
            environment.directories["config"] + "/opencode"
        )
        sources = [
            (command.source_path, command.source_hash)
            for command in trusted
        ]
        process = self.launch(
            environment=environment,
            trusted_sources=sources,
            deadline_seconds=10,
        )
        self.addCleanup(process.terminate)
        snapshot = environment_snapshot(environment.directories["work"])
        self.assertEqual(
            snapshot["OPENCODE_CONFIG_DIR"],
            environment.directories["config"] + "/opencode",
        )

    def test_startup_sources_distinguish_absent_present_and_unreadable(self):
        application_support = self.root / "application-support"
        managed = self.root / "managed-preferences"
        application_support.mkdir()
        managed.mkdir()
        sources = inspect_startup_sources(
            os_username="fixture-user",
            application_support=application_support,
            managed_preferences=managed,
        )
        self.assertTrue(all(source.state == "absent" for source in sources))
        require_startup_isolation(sources)

        present = application_support / "opencode"
        present.mkdir()
        sources = inspect_startup_sources(
            os_username="fixture-user",
            application_support=application_support,
            managed_preferences=managed,
        )
        self.assertEqual(
            [source.state for source in sources],
            ["present", "absent", "absent"],
        )
        with self.assertRaises(BlockedError) as raised:
            require_startup_isolation(sources)
        self.assertEqual(
            raised.exception.code, "RUNTIME_STARTUP_SOURCE_UNVERIFIED"
        )

        unreadable = managed / "ai.opencode.managed.plist"
        unreadable.write_text("managed", encoding="utf-8")
        unreadable.chmod(0o000)
        sources = inspect_startup_sources(
            os_username="fixture-user",
            application_support=application_support,
            managed_preferences=managed,
        )
        self.assertIn("unreadable", [source.state for source in sources])
        with self.assertRaises(BlockedError):
            require_startup_isolation(sources)

    def test_default_startup_source_username_is_the_native_account(self):
        import pwd

        application_support = self.root / "native-support"
        managed = self.root / "native-managed"
        native = pwd.getpwuid(os.getuid()).pw_name
        (managed / native).mkdir(parents=True)
        (managed / native / "ai.opencode.managed.plist").write_text(
            "managed", encoding="utf-8"
        )
        sources = inspect_startup_sources(
            application_support=application_support,
            managed_preferences=managed,
        )
        states = {source.path: source.state for source in sources}
        self.assertEqual(
            states[
                f"/Library/Managed Preferences/{native}/ai.opencode.managed.plist"
            ],
            "present",
        )


class LaunchCustodyTests(LaunchFixture):
    def test_actual_owned_process_and_authenticated_info(self):
        process = self.launch(deadline_seconds=15)
        self.addCleanup(process.terminate)
        observation = process.observation
        self.assertEqual(observation.pid, process.pid)
        self.assertEqual(observation.owner_uid, os.getuid())
        self.assertTrue(observation.process_start)
        self.assertEqual(
            observation.bound_address, f"127.0.0.1:{process.port}"
        )
        self.assertEqual(observation.executable_realpath, INTERPRETER)
        client = RuntimeHTTPClient(
            password=process.environment.password,
            port=process.port,
        )
        info = client.info()
        self.assertEqual(info.pid, process.pid)
        self.assertEqual(info.version, "1.2.3")
        self.assertEqual(info.tls_ca_mode, "bundled")
        self.assertEqual(client.auth_rejection_status(), 401)
        result = process.terminate()
        self.assertEqual(result["status"], "terminated")
        with self.assertRaises(ProcessLookupError):
            os.kill(process.pid, 0)

    def test_restart_keeps_installation_identity_but_changes_process(self):
        first = self.launch(deadline_seconds=15)
        try:
            first_observation = first.observation
            first_runtime_id = self.registration.runtime_id
            first_closure = inspect_dependency_closure(
                self.registration.realpath
            ).closure_hash
        finally:
            first.terminate()
        second = self.launch(deadline_seconds=15)
        try:
            self.assertEqual(
                self.persistence.repositories.get_runtime_installation(
                    first_runtime_id
                ).runtime_id,
                first_runtime_id,
            )
            self.assertEqual(
                inspect_dependency_closure(
                    self.registration.realpath
                ).closure_hash,
                first_closure,
            )
            self.assertNotEqual(first_observation.pid, second.observation.pid)
            self.assertNotEqual(
                first_observation.process_start,
                second.observation.process_start,
            )
        finally:
            second.terminate()

    def test_cleanup_escalates_for_owned_process_ignoring_sigterm(self):
        environment = self.make_environment(ignore_sigterm=True)
        process = self.launch(environment=environment, deadline_seconds=10)
        with mock.patch(
            "forksync.runtime.launch.TERMINATION_GRACE_SECONDS", 0.2
        ), mock.patch(
            "forksync.runtime.launch.TERMINATION_KILL_SECONDS", 2.0
        ):
            result = process.terminate()
        self.assertEqual(result["status"], "terminated")
        with self.assertRaises(ProcessLookupError):
            os.kill(process.pid, 0)

    def test_surviving_owned_child_is_a_cleanup_blocker(self):
        environment = self.make_environment()
        fixture = Path(environment.directories["work"]) / "fixture.json"
        payload = __import__("json").loads(fixture.read_text(encoding="utf-8"))
        payload["spawn_child"] = True
        fixture.write_text(
            __import__("json").dumps(payload), encoding="utf-8"
        )
        process = self.launch(environment=environment, deadline_seconds=10)
        try:
            with mock.patch(
                "forksync.runtime.launch.TERMINATION_GRACE_SECONDS", 0.2
            ), mock.patch(
                "forksync.runtime.launch.TERMINATION_KILL_SECONDS", 0.2
            ):
                first = process.terminate()
                second = process.terminate()
            self.assertEqual(first["status"], "cleanup_blocker")
            self.assertEqual(second, first)
            self.assertIn("process group remains active", first["reason"])
        finally:
            try:
                os.killpg(process.pid, 9)
            except OSError:
                pass

    def test_unknown_process_identity_does_not_authorize_signalling(self):
        process = self.launch(deadline_seconds=10)
        try:
            with mock.patch(
                "forksync.runtime.launch.observe_process",
                side_effect=SecurityFailure(
                    "identity unavailable",
                    code="RUNTIME_PROCESS_OBSERVATION_UNAVAILABLE",
                    stage="runtime",
                ),
            ):
                result = process.terminate()
                repeated = process.terminate()
            self.assertEqual(result["status"], "cleanup_blocker")
            self.assertIn("identity is unavailable", result["reason"])
            self.assertEqual(repeated, result)
            self.assertTrue(process.alive())
        finally:
            try:
                os.killpg(process.pid, 9)
            except OSError:
                pass
            try:
                process.popen.wait(timeout=3)
            except Exception:
                pass

    def test_port_collision_does_not_attach_to_the_incumbent(self):
        first = self.launch(deadline_seconds=15)
        try:
            with self.assertRaises((RecoverableError, SecurityFailure)):
                self.launch(deadline_seconds=2, port=first.port)
            self.assertTrue(first.alive())
            client = RuntimeHTTPClient(
                password=first.environment.password,
                port=first.port,
            )
            self.assertEqual(client.info().pid, first.pid)
        finally:
            first.terminate()

    def test_bounded_deadline_terminates_a_non_listening_child(self):
        sleepy_root = self.root / "sleepy"
        sleepy_root.mkdir()
        sleepy = sleepy_root / "opencode"
        sleepy.write_text(
            "#!/usr/bin/env python3\nimport time\ntime.sleep(60)\n",
            encoding="utf-8",
        )
        sleepy.chmod(0o700)
        (sleepy_root / "package.json").write_text(
            '{"name":"sleepy","version":"1.2.3"}', encoding="utf-8"
        )
        digest = hashlib.sha256(sleepy.read_bytes()).hexdigest()
        registration = register_controller_copy(
            self.persistence.repositories,
            source_executable=sleepy,
            destination=self.state / "sleepy-runtime",
            expected_sha256=digest,
            maintained_roots=[self.repository],
        )
        sleepy_state = self.state / "sleepy-state"
        sleepy_state.mkdir()
        environment = create_isolated_environment(sleepy_state / "env")
        started = time.monotonic()
        with self.assertRaises(LaunchFailure) as raised:
            launch_runtime(
                registration,
                executable=registration.realpath,
                repositories=self.persistence.repositories,
                environment=environment,
                state_root=sleepy_state,
                maintained_roots=[self.repository],
                deadline_seconds=0.6,
                os_username="fixture-user",
                application_support=self.root / "no-application-support",
                managed_preferences=self.root / "no-managed-preferences",
                expected_process_executable=INTERPRETER,
            )
        self.assertLess(time.monotonic() - started, 8)
        self.assertIn(
            raised.exception.code,
            {"RUNTIME_DEADLINE_EXCEEDED", "RUNTIME_EXIT_BEFORE_LISTEN"},
        )

    def test_unapproved_startup_source_blocks_launch(self):
        application_support = self.root / "blocking-support"
        (application_support / "opencode").mkdir(parents=True)
        with self.assertRaises(BlockedError) as raised:
            self.launch(
                deadline_seconds=5,
                application_support=application_support,
            )
        self.assertEqual(
            raised.exception.code, "RUNTIME_STARTUP_SOURCE_UNVERIFIED"
        )

    def test_unapproved_configuration_file_blocks_launch(self):
        environment = self.make_environment()
        plugin = (
            Path(environment.directories["config"])
            / "opencode"
            / "plugin.js"
        )
        plugin.write_text("executable extension", encoding="utf-8")
        plugin.chmod(0o700)
        with self.assertRaises(SecurityFailure) as raised:
            self.launch(environment=environment)
        self.assertEqual(
            raised.exception.code, "RUNTIME_CONFIG_SOURCE_UNTRUSTED"
        )

    def test_symlinked_startup_directory_is_rejected(self):
        environment = self.make_environment()
        work = Path(environment.directories["work"])
        shutil.rmtree(work)
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        work.symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaises(SecurityFailure) as raised:
            self.launch(environment=environment)
        self.assertEqual(
            raised.exception.code, "RUNTIME_ENVIRONMENT_SYMLINK"
        )

    def test_missing_or_replaced_executable_is_rejected_before_spawn(self):
        environment = self.make_environment()
        with self.assertRaises(SecurityFailure) as raised:
            launch_runtime(
                self.registration,
                executable=self.root / "missing-runtime",
                repositories=self.persistence.repositories,
                environment=environment,
                state_root=self.state,
                maintained_roots=[self.repository],
                os_username="fixture-user",
                application_support=self.root / "no-application-support",
                managed_preferences=self.root / "no-managed-preferences",
            )
        self.assertEqual(
            raised.exception.code, "RUNTIME_IDENTITY_UNAVAILABLE"
        )

        other_source = self.root / "other"
        other_executable, _ = write_fixture_installation(other_source)
        other_digest = hashlib.sha256(other_executable.read_bytes()).hexdigest()
        other = register_controller_copy(
            self.persistence.repositories,
            source_executable=other_executable,
            destination=self.state / "other-runtime",
            expected_sha256=other_digest,
            maintained_roots=[self.repository],
        )
        with self.assertRaises(SecurityFailure) as raised:
            launch_runtime(
                self.registration,
                executable=other.realpath,
                repositories=self.persistence.repositories,
                environment=self.make_environment(),
                state_root=self.state,
                maintained_roots=[self.repository],
                os_username="fixture-user",
                application_support=self.root / "no-application-support",
                managed_preferences=self.root / "no-managed-preferences",
                expected_process_executable=INTERPRETER,
            )
        self.assertEqual(raised.exception.code, "RUNTIME_TARGET_REPLACED")

    def test_maintained_root_executable_is_rejected_at_launch(self):
        candidate_root = self.repository / "candidate"
        candidate_root.mkdir()
        candidate, _ = write_fixture_installation(candidate_root)
        digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
        closure = inspect_dependency_closure(candidate)
        registration = self.persistence.repositories.create_runtime_installation(
            installation_path=str(candidate_root),
            realpath=str(candidate.resolve()),
            sha256=digest,
            version="1.2.3",
            status="approved",
            dependency_closure_hash=closure.closure_hash,
            source="independent_install",
            owner_uid=os.getuid(),
        )
        with self.assertRaises(SecurityFailure) as raised:
            launch_runtime(
                registration,
                executable=registration.realpath,
                repositories=self.persistence.repositories,
                environment=self.make_environment(),
                state_root=self.state,
                maintained_roots=[self.repository],
                os_username="fixture-user",
                application_support=self.root / "no-application-support",
                managed_preferences=self.root / "no-managed-preferences",
                expected_process_executable=INTERPRETER,
            )
        self.assertEqual(raised.exception.code, "RUNTIME_PATH_UNTRUSTED")

    def test_superseded_registration_cannot_launch_through_stale_record(self):
        stale = self.registration
        closure = inspect_dependency_closure(stale.realpath)
        self.persistence.repositories.create_runtime_installation(
            installation_path=stale.installation_path,
            realpath=stale.realpath,
            sha256="f" * 64,
            version="9.9.9",
            status="approved",
            dependency_closure_hash=closure.closure_hash,
            source="controller_copy",
            owner_uid=os.getuid(),
            replace_existing=True,
        )
        with self.assertRaises(SecurityFailure) as raised:
            launch_runtime(
                stale,
                executable=stale.realpath,
                repositories=self.persistence.repositories,
                environment=self.make_environment(),
                state_root=self.state,
                maintained_roots=[self.repository],
                os_username="fixture-user",
                application_support=self.root / "no-application-support",
                managed_preferences=self.root / "no-managed-preferences",
                expected_process_executable=INTERPRETER,
            )
        self.assertIn(
            raised.exception.code,
            {"RUNTIME_REGISTRATION_STALE", "RUNTIME_REGISTRATION_UNAPPROVED"},
        )

    def test_observed_process_identity_mismatch_aborts_launch(self):
        with mock.patch(
            "forksync.runtime.launch.observe_process",
            return_value=ProcessObservation(
                pid=1,
                owner_uid=os.getuid(),
                process_start="1.1",
                executable_realpath="/tmp/unrelated-executable",
                bound_address="127.0.0.1:1",
                alive=True,
            ),
        ):
            with self.assertRaises(SecurityFailure) as raised:
                self.launch(deadline_seconds=10)
        self.assertEqual(
            raised.exception.code, "RUNTIME_PROCESS_EXECUTABLE_MISMATCH"
        )

    def test_version_observation_uses_controlled_environment_and_authority(self):
        environment = create_isolated_environment(self.root / "version-env")
        observed = observe_version_output(
            self.registration,
            executable=self.registration.realpath,
            repositories=self.persistence.repositories,
            environment=environment,
            maintained_roots=[self.repository],
            trusted_sources=(),
        )
        self.assertEqual(observed["returncode"], 0)
        self.assertEqual(observed["stdout"], "1.2.3")
        self.assertEqual(observed["stderr"], "")
        self.assertEqual(
            observed["dependency_closure_hash"],
            self.registration.dependency_closure_hash,
        )


if __name__ == "__main__":
    unittest.main()


class ListenerInvariantTests(unittest.TestCase):
    def test_loopback_entry_cannot_hide_a_non_loopback_listener(self):
        from forksync.runtime import launch

        with mock.patch.object(
            launch,
            "_listening_addresses",
            return_value=("127.0.0.1:4567", "*:4567"),
        ):
            with self.assertRaises(SecurityFailure) as raised:
                launch.verified_listener_address(123, 4567)
        self.assertEqual(
            raised.exception.code, "RUNTIME_PROCESS_LISTENER_MISMATCH"
        )

    def test_only_literal_loopback_is_accepted(self):
        from forksync.runtime import launch

        for addresses in (
            ("*:4567",),
            ("0.0.0.0:4567",),
            ("[::]:4567",),
            ("[::1]:4567",),
            ("192.168.1.2:4567",),
        ):
            with mock.patch.object(
                launch, "_listening_addresses", return_value=addresses
            ):
                with self.assertRaises(SecurityFailure):
                    launch.verified_listener_address(123, 4567)
        with mock.patch.object(
            launch,
            "_listening_addresses",
            return_value=("127.0.0.1:4567",),
        ):
            self.assertEqual(
                launch.verified_listener_address(123, 4567),
                "127.0.0.1:4567",
            )
