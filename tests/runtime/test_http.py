import base64
import json
import os
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

from forksync.errors import InvalidInputError, SecurityFailure
from forksync.runtime.http import (
    RuntimeAuthError,
    RuntimeHTTPClient,
    RuntimeHTTPError,
    RuntimeProtocolError,
)

PASSWORD = "fixture-secret-password"


class QuietThreadingHTTPServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        return


class HTTPFixture:
    def __init__(self, *, password=PASSWORD):
        self.password = password
        self.info = {
            "version": "1.2.3",
            "pid": 4321,
            "hostname": "fixture",
            "urls": [],
            "tlsCaMode": "bundled",
            "capabilities": {"persistentPty": True},
        }
        self.models = [
            {
                "id": "fixture-model",
                "modelID": "fixture-model",
                "providerID": "fixture-provider",
                "name": "Fixture",
                "enabled": True,
                "variants": [{"id": "default"}],
            }
        ]
        self.commands = [
            {"name": "forksync-s01-json-probe", "description": "probe"}
        ]
        self.status_override = None
        self.redirect = None
        self.raw_body = None
        self.oversized = False
        self.location_override = None
        self.slow_stream = False
        self.slow_chunk_extension = False
        self.requests = []
        self.server = None
        self.thread = None
        self.port = None

    def start(self):
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                return

            def _authorized(self):
                expected = "Basic " + base64.b64encode(
                    ("opencode:" + fixture.password).encode()
                ).decode()
                return self.headers.get("Authorization") == expected

            def do_GET(self):
                fixture.requests.append(
                    {
                        "path": self.path,
                        "host": self.headers.get("Host"),
                        "authorization": "present"
                        if self.headers.get("Authorization")
                        else None,
                    }
                )
                if not self._authorized():
                    self._send(401, {"error": "unauthorized"})
                    return
                if fixture.redirect is not None:
                    self.send_response(302)
                    self.send_header("Location", fixture.redirect)
                    self.send_header("Connection", "close")
                    self.end_headers()
                    return
                if fixture.status_override is not None:
                    self._send(fixture.status_override, {"error": "override"})
                    return
                if fixture.slow_chunk_extension:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Transfer-Encoding", "chunked")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    try:
                        self.wfile.write(b"4;")
                        self.wfile.flush()
                        for _ in range(100):
                            self.wfile.write(b"a")
                            self.wfile.flush()
                            time.sleep(0.03)
                        self.wfile.write(
                            b"\r\n{\"ok\":true}\r\n0\r\n\r\n"
                        )
                        self.wfile.flush()
                    except OSError:
                        return
                    return
                if fixture.slow_stream:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    for _ in range(200):
                        try:
                            self.wfile.write(b" ")
                            self.wfile.flush()
                        except OSError:
                            return
                        time.sleep(0.03)
                    return
                parsed = urlparse(self.path)
                query = parse_qs(parsed.query)
                directory = query.get("location[directory]", [os.getcwd()])[0]
                if fixture.location_override is not None:
                    directory = fixture.location_override
                if fixture.raw_body is not None:
                    body = fixture.raw_body
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if parsed.path == "/api/info":
                    self._send(200, fixture.info)
                elif parsed.path == "/api/model":
                    payload = {
                        "location": {"directory": directory},
                        "data": fixture.models,
                    }
                    if fixture.oversized:
                        payload["data"] = [
                            {
                                "id": "x" * 1000,
                                "providerID": "provider",
                            }
                        ] * 3000
                    self._send(200, payload)
                elif parsed.path == "/api/command":
                    self._send(
                        200,
                        {
                            "location": {"directory": directory},
                            "data": fixture.commands,
                        },
                    )
                else:
                    self._send(404, {"error": "not found"})

            def _send(self, status, payload):
                body = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)

        self.server = QuietThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self

    def stop(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
        if self.thread is not None:
            self.thread.join(timeout=5)

    def client(self, **kwargs):
        return RuntimeHTTPClient(password=self.password, port=self.port, **kwargs)


class HTTPClientTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-http-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.project = self.root / "project"
        self.project.mkdir()
        self.fixture = HTTPFixture().start()
        self.addCleanup(self.fixture.stop)

    def test_info_models_and_commands_are_authenticated_and_location_bound(self):
        client = self.fixture.client()
        info = client.info()
        self.assertEqual(info.version, "1.2.3")
        self.assertEqual(info.pid, 4321)
        self.assertEqual(info.tls_ca_mode, "bundled")
        envelope, models = client.models(self.project)
        self.assertEqual(envelope.directory, str(self.project))
        self.assertEqual(models[0].identifier, "fixture-model")
        self.assertEqual(models[0].provider_id, "fixture-provider")
        self.assertEqual(models[0].variants, ("default",))
        commands_envelope, commands = client.commands(self.project)
        self.assertEqual(commands_envelope.directory, str(self.project))
        self.assertEqual(commands[0].name, "forksync-s01-json-probe")
        self.assertEqual(client.auth_rejection_status(), 401)
        for request in self.fixture.requests:
            self.assertNotIn(self.fixture.password, request["path"])
            self.assertNotIn(PASSWORD, json.dumps(request))

    def test_wrong_password_is_rejected(self):
        client = RuntimeHTTPClient(password="wrong-password", port=self.fixture.port)
        with self.assertRaises(RuntimeAuthError) as raised:
            client.info()
        self.assertEqual(raised.exception.code, "RUNTIME_AUTH_REJECTED")

    def test_missing_and_non_bundled_attestation_fail(self):
        for payload in (
            {key: value for key, value in self.fixture.info.items() if key != "tlsCaMode"},
            {**self.fixture.info, "tlsCaMode": "system"},
            {**self.fixture.info, "tlsCaMode": "unknown"},
        ):
            self.fixture.info = payload
            with self.assertRaises(SecurityFailure) as raised:
                self.fixture.client().info()
            self.assertEqual(raised.exception.code, "RUNTIME_CA_ATTESTATION")

    def test_invalid_info_identity_fields_are_rejected(self):
        for payload in (
            {**self.fixture.info, "pid": "4321"},
            {**self.fixture.info, "pid": 0},
            {**self.fixture.info, "version": ""},
            {**self.fixture.info, "version": 3},
            {**self.fixture.info, "capabilities": []},
        ):
            self.fixture.info = payload
            with self.assertRaises(RuntimeProtocolError):
                self.fixture.client().info()

    def test_malformed_json_is_rejected(self):
        self.fixture.raw_body = b"{not-json"
        with self.assertRaises(RuntimeProtocolError) as raised:
            self.fixture.client().info()
        self.assertEqual(raised.exception.code, "RUNTIME_RESPONSE_MALFORMED")

    def test_provider_qualified_model_identities_are_preserved(self):
        self.fixture.models = [
            {
                "id": "same-id",
                "modelID": "resolved-a",
                "providerID": "provider-a",
                "name": "A",
            },
            {
                "id": "same-id",
                "modelID": "resolved-b",
                "providerID": "provider-b",
                "name": "B",
            },
        ]
        _, models = self.fixture.client().models(self.project)
        self.assertEqual(len(models), 2)
        self.assertEqual(models[0].identifier, "same-id")
        self.assertEqual(models[0].model_id, "resolved-a")
        self.assertEqual(models[0].provider_id, "provider-a")
        self.assertEqual(models[1].model_id, "resolved-b")
        self.assertEqual(models[1].provider_id, "provider-b")

    def test_duplicate_and_invalid_model_identities_are_rejected(self):
        cases = [
            [
                {"id": "same", "modelID": "same", "providerID": "p"},
                {"id": "same", "modelID": "same", "providerID": "p"},
            ],
            [{"id": "a", "modelID": 3, "providerID": "p"}],
            [{"id": "a", "providerID": ""}],
            [{"id": "a", "providerID": "p", "enabled": "yes"}],
            [{"id": "a", "providerID": "p", "variants": [{}]}],
        ]
        for models in cases:
            self.fixture.models = models
            with self.assertRaises(RuntimeProtocolError):
                self.fixture.client().models(self.project)

    def test_duplicate_json_object_keys_are_rejected(self):
        self.fixture.raw_body = (
            b'{"version":"1.2.3","version":"9.9.9","pid":1,'
            b'"tlsCaMode":"bundled"}'
        )
        with self.assertRaises(RuntimeProtocolError) as raised:
            self.fixture.client().info()
        self.assertEqual(
            raised.exception.code, "RUNTIME_RESPONSE_MALFORMED"
        )

    def test_slow_chunk_extension_cannot_detach_the_deadline_watchdog(self):
        self.fixture.slow_chunk_extension = True
        started = time.monotonic()
        with self.assertRaises(RuntimeHTTPError) as raised:
            self.fixture.client(deadline_seconds=0.15).info()
        elapsed = time.monotonic() - started
        self.assertEqual(raised.exception.code, "RUNTIME_HTTP_DEADLINE")
        self.assertLess(
            elapsed,
            0.8,
            "Connection: close + chunked drip bypassed the request deadline",
        )

    def test_slow_stream_cannot_extend_past_the_request_deadline(self):
        self.fixture.slow_stream = True
        started = time.monotonic()
        with self.assertRaises(RuntimeHTTPError) as raised:
            self.fixture.client(deadline_seconds=0.3).info()
        elapsed = time.monotonic() - started
        self.assertEqual(raised.exception.code, "RUNTIME_HTTP_DEADLINE")
        self.assertLess(elapsed, 2.0)

    def test_duplicate_and_invalid_command_names_are_rejected(self):
        for commands in (
            [{"name": "same"}, {"name": "same"}],
            [{"name": ""}],
            [{"name": "valid", "description": 3}],
        ):
            self.fixture.commands = commands
            with self.assertRaises(RuntimeProtocolError):
                self.fixture.client().commands(self.project)

    def test_wrong_location_is_rejected(self):
        other = self.root / "other"
        other.mkdir()
        _, models = self.fixture.client().models(self.project)
        self.assertEqual(len(models), 1)
        self.fixture.location_override = str(self.project)
        with self.assertRaises(SecurityFailure) as raised:
            self.fixture.client().models(other)
        self.assertEqual(raised.exception.code, "RUNTIME_LOCATION_MISMATCH")

    def test_redirects_are_rejected_without_following(self):
        self.fixture.redirect = "http://127.0.0.1:1/elsewhere"
        with self.assertRaises(RuntimeProtocolError) as raised:
            self.fixture.client().info()
        self.assertEqual(raised.exception.code, "RUNTIME_REDIRECT_REJECTED")

    def test_response_size_is_bounded(self):
        self.fixture.oversized = True
        with self.assertRaises(RuntimeProtocolError) as raised:
            self.fixture.client(max_response_bytes=1024).models(self.project)
        self.assertEqual(raised.exception.code, "RUNTIME_RESPONSE_TOO_LARGE")

    def test_unknown_status_and_missing_endpoint_are_failures(self):
        self.fixture.status_override = 500
        with self.assertRaises(RuntimeHTTPError) as raised:
            self.fixture.client().info()
        self.assertEqual(raised.exception.code, "RUNTIME_HTTP_STATUS")
        self.fixture.status_override = 404
        with self.assertRaises(RuntimeProtocolError) as raised:
            self.fixture.client().info()
        self.assertEqual(raised.exception.code, "RUNTIME_ENDPOINT_UNAVAILABLE")

    def test_no_proxy_traversal_or_arbitrary_url_fetching(self):
        hits = []

        class Proxy(BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_GET(self):
                hits.append(self.path)
                self.send_response(200)
                self.end_headers()

        proxy = QuietThreadingHTTPServer(("127.0.0.1", 0), Proxy)
        thread = threading.Thread(target=proxy.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(proxy.server_close)
        self.addCleanup(proxy.shutdown)
        with mock.patch.dict(
            os.environ,
            {
                "HTTP_PROXY": f"http://127.0.0.1:{proxy.server_address[1]}",
                "HTTPS_PROXY": f"http://127.0.0.1:{proxy.server_address[1]}",
                "ALL_PROXY": f"http://127.0.0.1:{proxy.server_address[1]}",
            },
        ):
            info = self.fixture.client().info()
        self.assertEqual(info.version, "1.2.3")
        self.assertEqual(hits, [])
        with self.assertRaises(SecurityFailure) as raised:
            self.fixture.client()._request("GET", "http://example.invalid/")
        self.assertEqual(raised.exception.code, "RUNTIME_ENDPOINT_UNTRUSTED")

    def test_request_deadline_and_response_size_must_be_positive(self):
        for kwargs in (
            {"deadline_seconds": 0},
            {"deadline_seconds": -1},
            {"deadline_seconds": float("inf")},
            {"deadline_seconds": float("nan")},
            {"max_response_bytes": 0},
            {"max_response_bytes": -1},
        ):
            with self.assertRaises(InvalidInputError):
                RuntimeHTTPClient(
                    password=PASSWORD, port=self.fixture.port, **kwargs
                )

    def test_client_refuses_non_literal_loopback_host(self):
        with self.assertRaises(SecurityFailure) as raised:
            RuntimeHTTPClient(
                password=PASSWORD, port=self.fixture.port, host="localhost"
            )
        self.assertEqual(raised.exception.code, "RUNTIME_ENDPOINT_UNTRUSTED")


if __name__ == "__main__":
    unittest.main()
