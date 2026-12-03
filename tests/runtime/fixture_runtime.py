"""Deterministic synthetic runtime used only by S01 runtime tests."""

from __future__ import annotations

import json
import os
from pathlib import Path

FIXTURE_SOURCE = r'''#!/usr/bin/env python3
import base64
import json
import os
import select
import signal
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

CONFIG = {}
config_path = os.path.join(os.getcwd(), "fixture.json")
if os.path.exists(config_path):
    with open(config_path, "r", encoding="utf-8") as stream:
        CONFIG = json.load(stream)
VERSION = str(CONFIG.get("version", "1.2.3"))
CA_MODE = CONFIG.get("ca_mode", "bundled")
COMMANDS = list(CONFIG.get("commands", []))
COMMAND_DELAY = float(CONFIG.get("command_delay", 0.0))
MODEL_DELAY = float(CONFIG.get("model_delay", 0.0))
MODEL_503_SECONDS = float(CONFIG.get("model_503_seconds", 0.0))
MODEL_EMPTY = bool(CONFIG.get("model_empty", False))
INFO_PID_OFFSET = int(CONFIG.get("info_pid_offset", 0))
REQUIRE_AUTH = bool(CONFIG.get("require_auth", True))
PASSWORD = os.environ.get("OPENCODE_SERVER_PASSWORD", "")
REQUEST_LOG = os.path.join(os.getcwd(), "requests.jsonl")
STARTED = time.monotonic()

with open(os.path.join(os.getcwd(), "environment.json"), "w", encoding="utf-8") as stream:
    json.dump(
        {
            key: value
            for key, value in os.environ.items()
            if key != "OPENCODE_SERVER_PASSWORD"
        },
        stream,
        sort_keys=True,
    )

port = 0
hostname = "127.0.0.1"
args = sys.argv[1:]
if "--version" in args:
    print(VERSION)
    sys.exit(0)
for index, arg in enumerate(args):
    if arg == "--port":
        port = int(args[index + 1])
    elif arg == "--hostname":
        hostname = args[index + 1]

if CONFIG.get("spawn_child"):
    child = subprocess.Popen(
        [
            sys.executable,
            "-c",
            (
                "import os,signal,time;"
                "signal.signal(signal.SIGTERM,signal.SIG_IGN);"
                "os.write(1,b'R');"
                "time.sleep(60)"
            ),
        ],
        stdout=subprocess.PIPE,
    )
    try:
        ready, _, _ = select.select([child.stdout], [], [], 5.0)
        if not ready or child.stdout.read(1) != b"R":
            raise RuntimeError(
                "fixture child did not establish SIGTERM immunity"
            )
    except BaseException:
        child.kill()
        child.wait(timeout=5)
        raise
    finally:
        child.stdout.close()

if CONFIG.get("ignore_sigterm"):
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
else:
    signal.signal(signal.SIGTERM, lambda *_: os._exit(0))


def record(method, path, authorized):
    with open(REQUEST_LOG, "a", encoding="utf-8") as stream:
        stream.write(json.dumps({
            "method": method,
            "path": path,
            "authorized": authorized,
        }) + "\n")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        return

    def _authorized(self):
        if not REQUIRE_AUTH:
            return True
        header = self.headers.get("Authorization", "")
        expected = "Basic " + base64.b64encode(
            ("opencode:" + PASSWORD).encode("utf-8")
        ).decode("ascii")
        return header == expected

    def _send(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        authorized = self._authorized()
        record("GET", self.path, authorized)
        if not authorized:
            self._send(401, {"error": "unauthorized"})
            return
        parsed = urlparse(self.path)
        if parsed.path == "/api/info":
            self._send(200, {
                "version": VERSION,
                "pid": os.getpid() + INFO_PID_OFFSET,
                "hostname": "fixture",
                "urls": ["http://127.0.0.1:%d" % port],
                "paths": {"tmp": os.getcwd()},
                "tlsCaMode": CA_MODE,
                "capabilities": {"persistentPty": True},
            })
            return
        if parsed.path in {"/api/model", "/api/command"}:
            query = parse_qs(parsed.query)
            directory = query.get("location[directory]", [os.getcwd()])[0]
            elapsed = time.monotonic() - STARTED
            if parsed.path == "/api/model":
                if MODEL_503_SECONDS and elapsed < MODEL_503_SECONDS:
                    self._send(503, {"error": "not ready"})
                    return
                if MODEL_DELAY:
                    time.sleep(MODEL_DELAY)
                data = [] if MODEL_EMPTY else [{
                    "id": "fixture-model",
                    "modelID": "fixture-model",
                    "providerID": "fixture-provider",
                    "name": "Fixture Model",
                    "enabled": True,
                    "variants": [{"id": "default"}],
                    "limit": {"context": 200000, "output": 32000},
                    "capabilities": {
                        "tools": True,
                        "input": ["text"],
                        "output": ["text"],
                    },
                }]
                self._send(200, {
                    "location": {"directory": directory},
                    "data": data,
                })
                return
            names = COMMANDS if elapsed >= COMMAND_DELAY else []
            self._send(200, {
                "location": {"directory": directory},
                "data": [
                    {"name": name, "description": "fixture command"}
                    for name in names
                ],
            })
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        record("POST", self.path, self._authorized())
        self._send(404, {"error": "dispatch is not implemented in S01"})


server = ThreadingHTTPServer((hostname, port), Handler)
print("listening on %s:%d" % (hostname, server.server_address[1]), flush=True)
server.serve_forever()
'''


def write_fixture_installation(
    root: Path | str,
    *,
    version: str = "1.2.3",
    executable_name: str = "opencode",
) -> tuple[Path, Path]:
    destination = Path(root)
    destination.mkdir(parents=True, exist_ok=True)
    executable = destination / executable_name
    executable.write_text(FIXTURE_SOURCE, encoding="utf-8")
    executable.chmod(0o700)
    package = destination / "package.json"
    package.write_text(
        json.dumps(
            {
                "name": "@forksync/s01-fixture",
                "version": version,
                "private": True,
            },
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    package.chmod(0o644)
    return executable, package


def configure_fixture(work_directory: Path | str, **options) -> Path:
    work = Path(work_directory)
    work.mkdir(parents=True, exist_ok=True)
    path = work / "fixture.json"
    path.write_text(json.dumps(options, sort_keys=True), encoding="utf-8")
    return path


def read_requests(work_directory: Path | str) -> list[dict]:
    path = Path(work_directory) / "requests.jsonl"
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def environment_snapshot(work_directory: Path | str) -> dict:
    path = Path(work_directory) / "environment.json"
    return json.loads(path.read_text(encoding="utf-8"))
