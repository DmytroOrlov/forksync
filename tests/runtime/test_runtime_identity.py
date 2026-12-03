import hashlib
from pathlib import Path
import tempfile
import unittest

from forksync.errors import SecurityFailure
from forksync.runtime.identity import inspect_executable


class RuntimeIdentityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.repository = self.root / "repository"
        self.repository.mkdir()
        self.binary = self.root / "runtime"
        self.binary.write_bytes(b"fixture executable")
        self.binary.chmod(0o700)
        self.digest = hashlib.sha256(
            b"fixture executable"
        ).hexdigest()

    def inspect(self, path, digest=None):
        return inspect_executable(
            path,
            maintained_roots=[self.repository],
            expected_sha256=(
                self.digest if digest is None else digest
            ),
        )

    def test_independent_executable_identity(self):
        identity = self.inspect(self.binary)
        self.assertEqual(identity.sha256, self.digest)
        self.assertEqual(
            identity.realpath, str(self.binary.resolve())
        )

    def test_wrong_hash_is_rejected(self):
        with self.assertRaises(SecurityFailure) as raised:
            self.inspect(self.binary, "0" * 64)
        self.assertEqual(
            raised.exception.code,
            "RUNTIME_IDENTITY_MISMATCH",
        )

    def test_repository_alias_to_external_binary_is_rejected(self):
        alias = self.repository / "alias"
        alias.symlink_to(self.binary)
        with self.assertRaises(SecurityFailure) as raised:
            self.inspect(alias)
        self.assertEqual(
            raised.exception.code,
            "RUNTIME_PATH_UNTRUSTED",
        )

    def test_external_alias_to_repository_binary_is_rejected(self):
        candidate = self.repository / "binary"
        candidate.write_bytes(b"fixture executable")
        candidate.chmod(0o700)
        alias = self.root / "alias"
        alias.symlink_to(candidate)
        with self.assertRaises(SecurityFailure) as raised:
            self.inspect(alias)
        self.assertEqual(
            raised.exception.code,
            "RUNTIME_PATH_UNTRUSTED",
        )


if __name__ == "__main__":
    unittest.main()


import json
import os

from forksync.errors import BlockedError
from forksync.state.persistence import Persistence
from forksync.runtime.registration import (
    classify_runtime,
    controller_copy_installation,
    inspect_dependency_closure,
    register_controller_copy,
    register_independent_installation,
    require_launchable,
)
from tests.runtime.fixture_runtime import write_fixture_installation


class RuntimeRegistrationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-runtime-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.repository = self.root / "repository"
        self.repository.mkdir()
        self.source = self.root / "source"
        self.executable, self.package = write_fixture_installation(self.source)
        self.digest = hashlib.sha256(self.executable.read_bytes()).hexdigest()
        self.state = self.root / "state"
        self.state.mkdir()
        self.persistence = Persistence(self.state / "state.db").initialize()
        self.repositories = self.persistence.repositories

    def copy_register(self, *, destination=None, **kwargs):
        return register_controller_copy(
            self.repositories,
            source_executable=self.executable,
            destination=(
                self.state / "runtime" if destination is None else destination
            ),
            expected_sha256=self.digest,
            maintained_roots=[self.repository],
            **kwargs,
        )

    def test_controller_copy_registers_verified_independent_installation(self):
        record = self.copy_register(expected_version="1.2.3")
        self.assertEqual(record.source, "controller_copy")
        self.assertEqual(record.status, "approved")
        self.assertEqual(record.owner_uid, os.getuid())
        self.assertEqual(record.sha256, self.digest)
        self.assertEqual(record.version, "1.2.3")
        self.assertFalse(Path(record.installation_path).is_relative_to(self.repository))
        closure = inspect_dependency_closure(record.realpath)
        self.assertEqual(record.dependency_closure_hash, closure.closure_hash)
        self.assertEqual(
            {item.relative_path for item in closure.files},
            {"opencode", "package.json"},
        )
        self.assertEqual(
            classify_runtime(record, executable=record.realpath, closure=closure),
            "unchanged",
        )
        self.assertEqual(
            require_launchable(
                record, executable=record.realpath, closure=closure
            ),
            "unchanged",
        )

    def test_authorized_copy_source_may_live_in_maintained_root(self):
        inside_source = self.repository / "candidate"
        inside_source.mkdir()
        executable, _ = write_fixture_installation(inside_source)
        digest = hashlib.sha256(executable.read_bytes()).hexdigest()
        record = register_controller_copy(
            self.repositories,
            source_executable=executable,
            destination=self.state / "pinned",
            expected_sha256=digest,
            maintained_roots=[self.repository],
        )
        self.assertEqual(record.source, "controller_copy")
        self.assertFalse(
            Path(record.installation_path).is_relative_to(self.repository)
        )

    def test_copy_source_hash_mismatch_is_rejected(self):
        with self.assertRaises(SecurityFailure) as raised:
            register_controller_copy(
                self.repositories,
                source_executable=self.executable,
                destination=self.state / "runtime",
                expected_sha256="0" * 64,
                maintained_roots=[self.repository],
            )
        self.assertEqual(raised.exception.code, "RUNTIME_SOURCE_HASH_MISMATCH")
        self.assertFalse((self.state / "runtime").exists())

    def test_copy_destination_is_not_overwritten(self):
        destination = self.state / "runtime"
        destination.mkdir()
        marker = destination / "keep"
        marker.write_text("existing", encoding="utf-8")
        with self.assertRaises(SecurityFailure) as raised:
            register_controller_copy(
                self.repositories,
                source_executable=self.executable,
                destination=destination,
                expected_sha256=self.digest,
                maintained_roots=[self.repository],
            )
        self.assertEqual(raised.exception.code, "RUNTIME_DESTINATION_EXISTS")
        self.assertEqual(marker.read_text(encoding="utf-8"), "existing")

    def test_copy_destination_symlink_is_rejected(self):
        target = self.root / "elsewhere"
        target.mkdir()
        destination = self.state / "runtime"
        destination.symlink_to(target, target_is_directory=True)
        with self.assertRaises(SecurityFailure) as raised:
            register_controller_copy(
                self.repositories,
                source_executable=self.executable,
                destination=destination,
                expected_sha256=self.digest,
                maintained_roots=[self.repository],
            )
        self.assertEqual(
            raised.exception.code, "RUNTIME_DESTINATION_UNTRUSTED"
        )

    def test_controller_copy_version_mismatch_is_hold(self):
        with self.assertRaises(BlockedError) as raised:
            self.copy_register(expected_version="9.9.9")
        self.assertEqual(raised.exception.code, "RUNTIME_VERSION_MISMATCH")
        self.assertFalse((self.state / "runtime").exists())

    def test_closure_manifest_is_canonical_and_deterministic(self):
        first = inspect_dependency_closure(self.executable)
        second = inspect_dependency_closure(self.executable)
        self.assertEqual(first.closure_hash, second.closure_hash)
        self.assertEqual(first.canonical_json, second.canonical_json)
        self.assertEqual(first.version, "1.2.3")
        self.assertIn("bounded_observation", first.document)
        self.assertTrue(first.document["linkage"]["bounded"])

    def test_missing_and_nonexecutable_runtime_are_rejected(self):
        with self.assertRaises(SecurityFailure) as missing:
            inspect_dependency_closure(self.root / "absent")
        self.assertEqual(
            missing.exception.code, "RUNTIME_IDENTITY_UNAVAILABLE"
        )
        nonexecutable = self.root / "nonexecutable"
        nonexecutable.write_text("fixture", encoding="utf-8")
        nonexecutable.chmod(0o600)
        with self.assertRaises(SecurityFailure) as raised:
            inspect_dependency_closure(nonexecutable)
        self.assertEqual(
            raised.exception.code, "RUNTIME_IDENTITY_UNAVAILABLE"
        )

    def test_independent_registration_rejects_maintained_source(self):
        with self.assertRaises(SecurityFailure) as raised:
            register_independent_installation(
                self.repositories,
                executable=self.executable,
                maintained_roots=[self.source],
                expected_sha256=self.digest,
                expected_version="1.2.3",
            )
        self.assertEqual(raised.exception.code, "RUNTIME_PATH_UNTRUSTED")

    def test_independent_registration_and_restart_identity(self):
        record = register_independent_installation(
            self.repositories,
            executable=self.executable,
            maintained_roots=[self.repository],
            expected_sha256=self.digest,
            expected_version="1.2.3",
        )
        self.assertEqual(record.source, "independent_install")
        closure = inspect_dependency_closure(record.realpath)
        self.assertEqual(
            classify_runtime(record, executable=record.realpath, closure=closure),
            "unchanged",
        )

    def test_legacy_s00_identity_cannot_authorize_launch(self):
        legacy = self.repositories.create_runtime_installation(
            installation_path=str(self.source),
            realpath=str(self.executable),
            sha256=self.digest,
            version="1.2.3",
        )
        closure = inspect_dependency_closure(self.executable)
        self.assertEqual(
            classify_runtime(
                legacy, executable=self.executable, closure=closure
            ),
            "legacy_unverified",
        )
        with self.assertRaises(BlockedError) as raised:
            require_launchable(
                legacy, executable=self.executable, closure=closure
            )
        self.assertEqual(
            raised.exception.code, "RUNTIME_LEGACY_IDENTITY_UNVERIFIED"
        )

    def test_changed_executable_and_closure_are_distinguished(self):
        record = self.copy_register()
        copied = Path(record.realpath)
        copied.write_text(copied.read_text() + "\n# changed\n", encoding="utf-8")
        closure = inspect_dependency_closure(copied)
        self.assertEqual(
            classify_runtime(record, executable=copied, closure=closure),
            "changed_executable",
        )
        with self.assertRaises(SecurityFailure) as raised:
            require_launchable(record, executable=copied, closure=closure)
        self.assertEqual(raised.exception.code, "RUNTIME_EXECUTABLE_CHANGED")

        fresh = self.copy_register(destination=self.state / "fresh")
        package = Path(fresh.installation_path) / "package.json"
        payload = json.loads(package.read_text(encoding="utf-8"))
        payload["version"] = "1.2.4"
        package.write_text(json.dumps(payload), encoding="utf-8")
        closure = inspect_dependency_closure(Path(fresh.realpath))
        self.assertEqual(
            classify_runtime(fresh, executable=fresh.realpath, closure=closure),
            "changed_closure",
        )
        with self.assertRaises(SecurityFailure) as raised:
            require_launchable(fresh, executable=fresh.realpath, closure=closure)
        self.assertEqual(raised.exception.code, "RUNTIME_CLOSURE_CHANGED")

    def test_replaced_installation_target_is_distinguished(self):
        record = self.copy_register()
        other = self.copy_register(destination=self.state / "other")
        closure = inspect_dependency_closure(other.realpath)
        self.assertEqual(
            classify_runtime(record, executable=other.realpath, closure=closure),
            "replaced_target",
        )
        with self.assertRaises(SecurityFailure) as raised:
            require_launchable(record, executable=other.realpath, closure=closure)
        self.assertEqual(raised.exception.code, "RUNTIME_TARGET_REPLACED")

    def test_owner_mismatch_is_rejected(self):
        record = self.copy_register()
        closure = inspect_dependency_closure(record.realpath)
        with self.assertRaises(SecurityFailure) as raised:
            require_launchable(
                record,
                executable=record.realpath,
                closure=closure,
                owner_uid=os.getuid() + 1,
            )
        self.assertEqual(raised.exception.code, "RUNTIME_OWNER_MISMATCH")

    def test_replacement_requires_explicit_registration(self):
        record = self.copy_register()
        closure = inspect_dependency_closure(record.realpath)
        with self.assertRaises(SecurityFailure) as raised:
            self.repositories.create_runtime_installation(
                installation_path=record.installation_path,
                realpath=record.realpath,
                sha256="f" * 64,
                version="9.9.9",
                status="approved",
                dependency_closure_hash=closure.closure_hash,
                source="controller_copy",
                owner_uid=os.getuid(),
            )
        self.assertEqual(
            raised.exception.code,
            "RUNTIME_REPLACEMENT_REQUIRES_REGISTRATION",
        )
        replacement = self.repositories.create_runtime_installation(
            installation_path=record.installation_path,
            realpath=record.realpath,
            sha256="f" * 64,
            version="9.9.9",
            status="approved",
            dependency_closure_hash=closure.closure_hash,
            source="controller_copy",
            owner_uid=os.getuid(),
            replace_existing=True,
        )
        self.assertEqual(
            self.repositories.get_runtime_installation(record.runtime_id).status,
            "superseded",
        )
        self.assertEqual(replacement.status, "approved")

    def test_unresolved_candidate_dependency_is_a_hold(self):
        import shutil
        from unittest import mock

        from forksync.runtime import registration

        macho = self.root / "macho"
        macho.mkdir()
        executable = macho / "opencode"
        shutil.copyfile("/usr/bin/true", executable)
        executable.chmod(0o700)
        (macho / "package.json").write_text(
            '{"name":"macho-fixture","version":"1.2.3"}', encoding="utf-8"
        )

        def hostile_tool(argv):
            if argv[1] == "-L":
                return (
                    0,
                    f"{executable}:\n"
                    "\t/Users/do/git/opencode/candidate/libhostile.dylib "
                    "(compatibility version 1.0.0, current version 1.0.0)",
                )
            return 0, ""

        with mock.patch.object(
            registration, "_run_tool", side_effect=hostile_tool
        ):
            with self.assertRaises(BlockedError) as raised:
                registration.inspect_dependency_closure(executable)
        self.assertEqual(
            raised.exception.code, "RUNTIME_DEPENDENCY_UNRESOLVED"
        )

    def test_usr_local_lib_is_not_trusted_platform(self):
        import shutil
        from unittest import mock

        from forksync.runtime import registration

        macho = self.root / "usr-local"
        macho.mkdir()
        executable = macho / "opencode"
        shutil.copyfile("/usr/bin/true", executable)
        executable.chmod(0o700)
        (macho / "package.json").write_text(
            '{"name":"@opencode/cli-fixture","version":"1.2.3"}',
            encoding="utf-8",
        )

        def hostile_tool(argv):
            if argv[1] == "-L":
                return (
                    0,
                    f"{executable}:\n"
                    "\t/usr/local/lib/libnot-system.dylib "
                    "(compatibility version 1.0.0, current version 1.0.0)",
                )
            return 0, ""

        with mock.patch.object(
            registration, "_run_tool", side_effect=hostile_tool
        ):
            with self.assertRaises(BlockedError) as raised:
                registration.inspect_dependency_closure(executable)
        self.assertEqual(
            raised.exception.code, "RUNTIME_DEPENDENCY_UNRESOLVED"
        )

    def test_dependency_inside_maintained_root_is_rejected(self):
        import shutil
        from unittest import mock

        from forksync.runtime import registration

        dependency = self.repository / "libcandidate.dylib"
        dependency.write_bytes(b"candidate dependency")
        macho = self.root / "maintained-dep"
        macho.mkdir()
        executable = macho / "opencode"
        shutil.copyfile("/usr/bin/true", executable)
        executable.chmod(0o700)
        (macho / "package.json").write_text(
            '{"name":"@opencode/cli-fixture","version":"1.2.3"}',
            encoding="utf-8",
        )

        def hostile_tool(argv):
            if argv[1] == "-L":
                return (
                    0,
                    f"{executable}:\n"
                    f"\t{dependency} "
                    "(compatibility version 1.0.0, current version 1.0.0)",
                )
            return 0, ""

        with mock.patch.object(
            registration, "_run_tool", side_effect=hostile_tool
        ):
            with self.assertRaises(BlockedError) as raised:
                registration.inspect_dependency_closure(
                    executable,
                    maintained_roots=[self.repository],
                )
        self.assertEqual(
            raised.exception.code, "RUNTIME_DEPENDENCY_UNRESOLVED"
        )

    def test_unknown_packaging_format_is_hold(self):
        import shutil

        macho = self.root / "unknown-packaging"
        macho.mkdir()
        executable = macho / "opencode"
        shutil.copyfile("/usr/bin/true", executable)
        executable.chmod(0o700)
        (macho / "package.json").write_text(
            '{"name":"unrecognized-package","version":"1.2.3"}',
            encoding="utf-8",
        )
        with self.assertRaises(BlockedError) as raised:
            inspect_dependency_closure(executable)
        self.assertEqual(
            raised.exception.code, "RUNTIME_PACKAGING_UNKNOWN"
        )

    def test_dependency_closure_replacement_is_not_silently_mutated(self):
        record = self.copy_register()
        package = Path(record.installation_path) / "package.json"
        package.write_text(
            package.read_text(encoding="utf-8") + " ",
            encoding="utf-8",
        )
        closure = inspect_dependency_closure(record.realpath)
        self.assertNotEqual(record.dependency_closure_hash, closure.closure_hash)
        with self.assertRaises(SecurityFailure):
            require_launchable(record, executable=record.realpath, closure=closure)


if __name__ == "__main__":
    unittest.main()
