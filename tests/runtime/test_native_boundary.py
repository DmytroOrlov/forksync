from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from forksync.outcomes import Hold, ProtocolViolation, SecurityViolation
from forksync.project_inputs import (
    ExecutableInput,
    Limits,
    NativeProfileInput,
    ProjectInputs,
)
from forksync.runtime.authority import NativeProfile, prepare_native_environment
from forksync.runtime.native import (
    NativeHTTPClient,
    NativeProcess,
    parse_ready_url,
    verify_executable,
    observe_process,
    verify_owned_process,
)
from tests.support.runtime_fixture import FakeNativeServer

OPENCODE = Path(
    "/Users/do/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode"
)
OPENCODE_SHA256 = "c333302e75b3c4ddc7098871fa78f6becea1cc9800c681b8d7465b6cc308fe40"
OPENCODE_VERSION = "0.0.0-dev-v2.4.2-202612041351"
MAINTAINED_ROOTS = (
    Path("/Users/do/git/forksync"),
    Path("/Users/do/git/opencode-rebase"),
)


def fixture_profile(route: str = "http://127.0.0.1:8100/v1") -> NativeProfile:
    return NativeProfile(
        name="fixture",
        provider_id="scripted",
        package="aisdk:@ai-sdk/openai-compatible",
        route=route,
        model_id="script-model",
        variant="xhigh",
        roles={
            "planning": "forksync-planner",
            "implementation": "forksync-implementation",
            "review": "forksync-reviewer",
        },
        settings={"apiKey": "test-key", "baseURL": route},
        models={
            "script-model": {
                "name": "Script Model",
                "capabilities": {"tools": True, "input": ["text"], "output": ["text"]},
                "limit": {"context": 100_000, "output": 10_000},
                "cost": {"input": 0, "output": 0},
                "variants": [{"id": "xhigh"}],
            }
        },
    )


class NativeBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.identity = verify_executable(
            OPENCODE,
            expected_sha256=OPENCODE_SHA256,
            expected_version=OPENCODE_VERSION,
            maintained_roots=MAINTAINED_ROOTS,
        )

    def test_wrong_executable_hash_and_version_fail_before_launch(self) -> None:
        with self.assertRaises(SecurityViolation):
            verify_executable(
                OPENCODE,
                expected_sha256="0" * 64,
                expected_version=OPENCODE_VERSION,
                maintained_roots=MAINTAINED_ROOTS,
            )
        with self.assertRaises(SecurityViolation):
            verify_executable(
                OPENCODE,
                expected_sha256=OPENCODE_SHA256,
                expected_version="0.0.0-dev-wrong",
                maintained_roots=MAINTAINED_ROOTS,
            )

    def test_ready_url_is_literal_loopback(self) -> None:
        endpoint = parse_ready_url("http://127.0.0.1:45678")
        self.assertEqual(endpoint.host, "127.0.0.1")
        self.assertEqual(endpoint.port, 45678)
        for bad in (
            "https://127.0.0.1:45678",
            "http://localhost:45678",
            "http://127.0.0.1:0",
            "http://127.0.0.1:45678/path",
            "http://user:pass@127.0.0.1:45678",
            "http://127.0.0.1:45678?x=1",
            "http://192.0.2.1:45678",
        ):
            with self.subTest(url=bad):
                with self.assertRaises(SecurityViolation):
                    parse_ready_url(bad)

    def test_actual_executable_startup_auth_identity_and_stdin_exit(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="forksync-native-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        checkout = root / "checkout"
        checkout.mkdir()
        (checkout / "src").mkdir()
        (checkout / "src" / "a.ts").write_text("a\n", encoding="utf-8")
        manifest = checkout / "knowledge.json"
        manifest.write_text('{"documents":[]}', encoding="utf-8")
        profile = fixture_profile()
        inputs = ProjectInputs(
            location=checkout,
            executable=ExecutableInput(
                path=OPENCODE,
                sha256=OPENCODE_SHA256,
                version=OPENCODE_VERSION,
            ),
            profile=NativeProfileInput(
                name="fixture",
                root=root / "native",
                provider_id="scripted",
                model_id="script-model",
                variant="xhigh",
                route="http://127.0.0.1:8100/v1",
                roles=dict(profile.roles),
            ),
            limits=Limits(startup_seconds=20, request_seconds=10, shutdown_seconds=10),
            knowledge_manifest=manifest,
        )
        environment = prepare_native_environment(profile, inputs)
        process = NativeProcess.start(
            self.identity,
            environment=environment.child_environment(),
            work_directory=environment.work_directory,
            log_directory=environment.log_directory / "run",
            limits=inputs.limits,
        )
        try:
            self.assertEqual(process.info.pid, process.pid)
            self.assertEqual(process.info.version, OPENCODE_VERSION)
            self.assertEqual(process.info.tls_ca_mode, "bundled")
            self.assertEqual(process.info.urls, (process.endpoint.url,))
            self.assertEqual(
                process.client.unauthenticated_info_status(), 401
            )
            self.assertEqual(process.client.info().pid, process.pid)
            process.verify_owned()
            self.assertIn(b'{"url"', process.stdout_tail.text().encode())
            self.assertLessEqual(
                len(process.stderr_tail.text()),
                inputs.limits.log_tail_bytes,
            )
        finally:
            returncode = process.close_stdin_and_wait()
        self.assertEqual(returncode, 0)

    def test_terminate_exposes_retained_logs_without_raw_tails(self) -> None:
        """S1-F-04: termination evidence points at retained logs, never raw tails."""

        with tempfile.TemporaryDirectory(prefix="forksync-terminate-") as name:
            root = Path(name)
            checkout = root / "checkout"
            checkout.mkdir()
            manifest = checkout / "knowledge.json"
            manifest.write_text('{"documents":[]}', encoding="utf-8")
            profile = fixture_profile()
            inputs = ProjectInputs(
                location=checkout,
                executable=ExecutableInput(
                    path=OPENCODE,
                    sha256=OPENCODE_SHA256,
                    version=OPENCODE_VERSION,
                ),
                profile=NativeProfileInput(
                    name="fixture",
                    root=root / "native",
                    provider_id="scripted",
                    model_id="script-model",
                    variant="xhigh",
                    route="http://127.0.0.1:8100/v1",
                    roles=dict(profile.roles),
                ),
                limits=Limits(startup_seconds=20, request_seconds=10, shutdown_seconds=10),
                knowledge_manifest=manifest,
            )
            environment = prepare_native_environment(profile, inputs)
            process = NativeProcess.start(
                self.identity,
                environment=environment.child_environment(),
                work_directory=environment.work_directory,
                log_directory=environment.log_directory / "run",
                limits=inputs.limits,
            )
            cleanup = process.terminate()
            self.assertEqual(
                set(cleanup),
                {"pid", "returncode", "stdout_log", "stderr_log"},
            )
            self.assertEqual(cleanup["pid"], process.pid)
            self.assertEqual(Path(cleanup["stdout_log"]), process.stdout_path)
            self.assertEqual(Path(cleanup["stderr_log"]), process.stderr_path)
            self.assertTrue(Path(cleanup["stdout_log"]).is_file())
            self.assertNotIn("stdout_tail", cleanup)
            self.assertNotIn("stderr_tail", cleanup)
            self.assertNotIn(
                process.endpoint.url,
                json.dumps(cleanup, sort_keys=True),
            )

    def test_wrong_owner_is_rejected(self) -> None:
        child = subprocess.Popen(["/bin/sleep", "5"])
        self.addCleanup(lambda: (child.kill(), child.wait(timeout=5)))
        observation = observe_process(child.pid)
        with self.assertRaises(SecurityViolation):
            verify_owned_process(
                child, observation, expected_executable=Path("/bin/cat")
            )

    def test_bounded_http_rejects_bad_protocol_and_deadline(self) -> None:
        for option, expected in (
            ({"malformed_json": True}, ProtocolViolation),
            ({"duplicate_keys": True}, ProtocolViolation),
            ({"oversized": True}, ProtocolViolation),
        ):
            with self.subTest(option=option):
                with FakeNativeServer(**option) as server:
                    client = NativeHTTPClient(
                        password=server.password,
                        port=server.port,
                        deadline_seconds=2,
                        max_response_bytes=1024,
                    )
                    with self.assertRaises(expected):
                        client.info()
        with FakeNativeServer() as server:
            client = NativeHTTPClient(
                password="wrong",
                port=server.port,
                deadline_seconds=2,
                max_response_bytes=1024,
            )
            with self.assertRaises(SecurityViolation):
                client.info()
        with FakeNativeServer(delay_seconds=1.0) as server:
            client = NativeHTTPClient(
                password=server.password,
                port=server.port,
                deadline_seconds=0.2,
                max_response_bytes=1024,
            )
            with self.assertRaises(Hold):
                client.info()
        with FakeNativeServer(redirect=True) as server:
            client = NativeHTTPClient(
                password=server.password,
                port=server.port,
                deadline_seconds=2,
                max_response_bytes=1024,
            )
            with self.assertRaises(SecurityViolation):
                client.info()


if __name__ == "__main__":
    unittest.main()
