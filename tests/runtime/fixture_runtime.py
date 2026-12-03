"""Deterministic synthetic runtime used by S01 and V02 runtime tests."""

from __future__ import annotations

import json
import os
from pathlib import Path

FIXTURE_SOURCE = r'''#!/usr/bin/env python3
import base64
import json
import os
import re
import select
import signal
import socket
import subprocess
import sys
import threading
import time
import uuid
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
MESSAGE_DEFAULT_LIMIT = 50
MESSAGE_MAX_LIMIT = 200
REQUIRE_AUTH = bool(CONFIG.get("require_auth", True))
PASSWORD = os.environ.get("OPENCODE_SERVER_PASSWORD", "")
REQUEST_LOG = os.path.join(os.getcwd(), "requests.jsonl")
STARTED = time.monotonic()
SESSIONS = {}
LOCK = threading.Lock()

SENSITIVE = ("PASSWORD", "SECRET", "TOKEN", "API_KEY", "CREDENTIAL")

with open(os.path.join(os.getcwd(), "environment.json"), "w", encoding="utf-8") as stream:
    json.dump(
        {
            key: ("[REDACTED]" if any(marker in key.upper() for marker in SENSITIVE) else value)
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


def now_ms():
    return int(time.time() * 1000)


def record(method, path, authorized, body=None):
    entry = {"method": method, "path": path, "authorized": authorized}
    if body is not None:
        entry["body"] = body
    with open(REQUEST_LOG, "a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry) + "\n")


def session_info(session):
    return {
        "id": session["id"],
        "projectID": "prj_fixture",
        "agent": session["agent"],
        "model": session["model"],
        "cost": 0,
        "tokens": {"input": 0, "output": 0, "reasoning": 0, "cache": {"read": 0, "write": 0}},
        "time": {"created": session["created"], "updated": session["updated"]},
        "location": {"directory": session["directory"]},
        "permissions": session.get("permissions", []),
    }


def user_message(session, message_id, text, metadata):
    return {
        "id": message_id,
        "sessionID": session["id"],
        "type": "user",
        "text": text,
        "metadata": metadata or {},
        "time": {"created": now_ms()},
    }


def assistant_message(session, message_id):
    identity = CONFIG.get("assistant_identity") or {
        "agent": session["agent"],
        "model": session["model"],
    }
    outcome = CONFIG.get("assistant_outcome", "succeeded")
    message = {
        "id": message_id,
        "sessionID": session["id"],
        "type": "assistant",
        "agent": identity["agent"],
        "model": identity["model"],
        "content": [{"type": "text", "text": "fixture reply"}],
        "finish": CONFIG.get("assistant_finish", "stop"),
        "cost": CONFIG.get("assistant_cost", 0.0),
        "tokens": CONFIG.get("assistant_tokens", {"input": 1, "output": 1}),
        "time": {"created": now_ms(), "completed": now_ms()},
    }
    if outcome != "succeeded":
        message["error"] = {"type": "fixture_error", "message": "fixture failure"}
    return message


def idle_message(session):
    outcome = CONFIG.get("assistant_outcome", "succeeded")
    return {
        "id": "msg_" + uuid.uuid4().hex,
        "sessionID": session["id"],
        "type": "idle",
        "outcome": outcome,
        "time": {"created": now_ms()},
    }


def message_cursor(message, order, direction):
    return base64.urlsafe_b64encode(
        json.dumps(
            {"id": message["id"], "order": order, "direction": direction}
        ).encode("utf-8")
    ).decode("ascii")


def decode_message_cursor(value):
    try:
        padded = value + "=" * (-len(value) % 4)
        payload = json.loads(
            base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
        )
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    if not isinstance(payload.get("id"), str):
        return None
    if payload.get("order") not in ("asc", "desc"):
        return None
    if payload.get("direction") not in ("previous", "next"):
        return None
    return payload


def message_page(messages, *, order, limit, anchor=None, direction="next"):
    if anchor is None:
        if order == "asc":
            return messages[:limit]
        return list(reversed(messages[-limit:]))
    anchor_index = next(
        (
            index
            for index, message in enumerate(messages)
            if message.get("id") == anchor
        ),
        None,
    )
    if anchor_index is None:
        return []
    if direction == "next":
        if order == "asc":
            return messages[anchor_index + 1 : anchor_index + 1 + limit]
        return list(
            reversed(messages[max(0, anchor_index - limit) : anchor_index])
        )
    if order == "asc":
        return messages[max(0, anchor_index - limit) : anchor_index]
    return list(
        reversed(messages[anchor_index + 1 : anchor_index + 1 + limit])
    )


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

    def _body(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        return payload if isinstance(payload, dict) else None

    def _send(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def _drop(self):
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.connection.close()
        except OSError:
            pass
        self.close_connection = True

    def do_GET(self):
        authorized = self._authorized()
        record("GET", self.path, authorized)
        if not authorized:
            self._send(401, {"error": "unauthorized"})
            return
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/info":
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
        if path in {"/api/model", "/api/command"}:
            query = parse_qs(parsed.query)
            directory = query.get("location[directory]", [os.getcwd()])[0]
            elapsed = time.monotonic() - STARTED
            if path == "/api/model":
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
        if path == "/api/session":
            with LOCK:
                data = [session_info(session) for session in SESSIONS.values()]
            self._send(200, {"data": data, "cursor": {"previous": None, "next": None}})
            return
        if path == "/api/session/active":
            self._send(200, {"data": {}})
            return
        match = re.fullmatch(r"/api/session/([^/]+)/message", path)
        if match:
            session = SESSIONS.get(match.group(1))
            if session is None:
                self._send(404, {"error": "session not found"})
                return
            query = parse_qs(parsed.query)
            cursor_token = query.get("cursor", [None])[0]
            if cursor_token is not None and "order" in query:
                self._send(
                    400, {"error": "cursor cannot be combined with order"}
                )
                return
            order = query.get("order", ["desc"])[0]
            if order not in ("asc", "desc"):
                self._send(400, {"error": "invalid message order"})
                return
            try:
                limit = int(
                    query.get("limit", [str(MESSAGE_DEFAULT_LIMIT)])[0]
                )
            except (TypeError, ValueError):
                self._send(400, {"error": "invalid message limit"})
                return
            if not 1 <= limit <= MESSAGE_MAX_LIMIT:
                self._send(400, {"error": "invalid message limit"})
                return
            direction = "next"
            anchor = None
            if cursor_token is not None:
                decoded = decode_message_cursor(cursor_token)
                if decoded is None:
                    self._send(400, {"error": "invalid cursor"})
                    return
                order = decoded["order"]
                direction = decoded["direction"]
                anchor = decoded["id"]
            with LOCK:
                data = message_page(
                    list(session["messages"]),
                    order=order,
                    limit=limit,
                    anchor=anchor,
                    direction=direction,
                )
            first = data[0] if data else None
            last = data[-1] if data else None
            self._send(
                200,
                {
                    "data": data,
                    "cursor": {
                        "previous": (
                            message_cursor(first, order, "previous")
                            if first
                            else None
                        ),
                        "next": (
                            message_cursor(last, order, "next") if last else None
                        ),
                    },
                },
            )
            return
        match = re.fullmatch(r"/api/session/([^/]+)/inbox", path)
        if match:
            session = SESSIONS.get(match.group(1))
            if session is None:
                self._send(404, {"error": "session not found"})
                return
            self._send(200, {"data": list(session.get("inbox", []))})
            return
        match = re.fullmatch(r"/api/experimental/session/([^/]+)/export", path)
        if match:
            session = SESSIONS.get(match.group(1))
            if session is None:
                self._send(404, {"error": "session not found"})
                return
            self._send(200, {
                "data": {
                    "info": session_info(session),
                    "messages": list(session["messages"]),
                }
            })
            return
        match = re.fullmatch(r"/api/session/([^/]+)", path)
        if match:
            session = SESSIONS.get(match.group(1))
            if session is None:
                self._send(404, {"error": "session not found"})
                return
            self._send(200, {"data": session_info(session)})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        authorized = self._authorized()
        body = self._body()
        record("POST", self.path, authorized, body)
        if not authorized:
            self._send(401, {"error": "unauthorized"})
            return
        if body is None:
            self._send(400, {"error": "invalid json"})
            return
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/api/session":
            status = CONFIG.get("session_create_status")
            if status:
                self._send(int(status), {"error": "configured session failure"})
                return
            session_id = body.get("id")
            if not isinstance(session_id, str) or not session_id.startswith("ses"):
                self._send(400, {"error": "invalid session id"})
                return
            with LOCK:
                existing = SESSIONS.get(session_id)
                if existing is not None:
                    self._send(200, {"data": session_info(existing)})
                    return
                session = {
                    "id": session_id,
                    "agent": body.get("agent"),
                    "model": body.get("model"),
                    "directory": (body.get("location") or {}).get("directory", os.getcwd()),
                    "permissions": body.get("permissions", []),
                    "messages": [],
                    "inbox": [],
                    "created": now_ms(),
                    "updated": now_ms(),
                }
                if CONFIG.get("seed_stale_turn"):
                    session["messages"].append(
                        user_message(session, "msg_" + uuid.uuid4().hex, "old prompt", {})
                    )
                    session["messages"].append(
                        assistant_message(session, "msg_" + uuid.uuid4().hex)
                    )
                    session["messages"].append(idle_message(session))
                SESSIONS[session_id] = session
            if CONFIG.get("drop_session_create"):
                self._drop()
                return
            self._send(200, {"data": session_info(session)})
            return
        match = re.fullmatch(r"/api/session/([^/]+)/prompt", path)
        if match:
            session = SESSIONS.get(match.group(1))
            if session is None:
                self._send(404, {"error": "session not found"})
                return
            status = CONFIG.get("prompt_http_status")
            if status:
                self._send(int(status), {"error": "configured prompt failure"})
                return
            if CONFIG.get("drop_without_store"):
                self._drop()
                return
            message_id = body.get("id") or ("msg_" + uuid.uuid4().hex)
            if not isinstance(message_id, str) or not message_id.startswith("msg_"):
                self._send(400, {"error": "invalid message id"})
                return
            if not CONFIG.get("ignore_prompt"):
                with LOCK:
                    session["messages"].append(
                        user_message(
                            session,
                            message_id,
                            str(body.get("text", "")),
                            body.get("metadata") or {},
                        )
                    )
                    if CONFIG.get("cross_turn"):
                        session["messages"].append(
                            user_message(
                                session,
                                "msg_" + uuid.uuid4().hex,
                                "later user boundary",
                                {},
                            )
                        )
                    session["messages"].append(
                        assistant_message(session, "msg_" + uuid.uuid4().hex)
                    )
                    session["messages"].append(idle_message(session))
                    session["updated"] = now_ms()
            if CONFIG.get("drop_prompt"):
                self._drop()
                return
            self._send(200, {
                "data": {
                    "id": message_id,
                    "sessionID": session["id"],
                    "time": {"created": now_ms()},
                    "type": "user",
                    "payload": {
                        "text": str(body.get("text", "")),
                        "metadata": body.get("metadata") or {},
                    },
                    "delivery": body.get("delivery", "steer"),
                }
            })
            return
        match = re.fullmatch(r"/api/experimental/session/([^/]+)/wait", path)
        if match:
            if match.group(1) not in SESSIONS:
                self._send(404, {"error": "session not found"})
                return
            delay = float(CONFIG.get("wait_delay", 0.0))
            if delay:
                time.sleep(delay)
            self.send_response(204)
            self.send_header("Connection", "close")
            self.end_headers()
            return
        match = re.fullmatch(r"/api/session/([^/]+)/interrupt", path)
        if match:
            if match.group(1) not in SESSIONS:
                self._send(404, {"error": "session not found"})
                return
            self._send(200, {"interrupted": bool(CONFIG.get("interrupt_result", False))})
            return
        self._send(404, {"error": "not found"})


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
