"""Bounded stdlib fixtures for the S1 native boundary.

``FakeNativeServer`` isolates HTTP protocol mechanics.  ``ScriptedProvider``
speaks the OpenAI-compatible streaming shape to the actual selected executable;
it never represents configured production inference.
"""

from __future__ import annotations

import base64
import json
import os
import re
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.parse import parse_qs, urlparse


def _basic(password: str) -> str:
    return "Basic " + base64.b64encode(f"opencode:{password}".encode()).decode()


class _QuietThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address) -> None:
        # A bounded client may close its socket at the deadline; that is a
        # tested failure mode, not fixture output.
        return


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: Mapping[str, Any]


@dataclass(frozen=True)
class ProviderReply:
    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    finish: str = "stop"
    disconnect: bool = False
    after_delta: Callable[[], None] | None = None
    http_error: tuple[int, str] | None = None


def text_reply(value: str) -> ProviderReply:
    return ProviderReply(text=value)


def tool_reply(*calls: ToolCall) -> ProviderReply:
    return ProviderReply(tool_calls=tuple(calls))


class ScriptedProvider:
    """OpenAI-compatible streaming provider on a literal loopback socket."""

    def __init__(
        self,
        responder: Callable[[dict[str, Any]], ProviderReply],
    ) -> None:
        self.responder = responder
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        provider = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_args: Any) -> None:
                return

            def do_POST(self) -> None:
                if urlparse(self.path).path != "/v1/chat/completions":
                    self._send(404, b"not found", "text/plain")
                    return
                length = int(self.headers.get("Content-Length", "0") or "0")
                raw = self.rfile.read(length) if length else b""
                try:
                    body = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    self._send(400, b"invalid json", "text/plain")
                    return
                if not isinstance(body, dict):
                    self._send(400, b"invalid body", "text/plain")
                    return
                with provider._lock:
                    provider.requests.append(body)
                try:
                    reply = provider.responder(body)
                except Exception as exc:  # test fixture must surface the failure
                    self._send(500, str(exc).encode(), "text/plain")
                    return
                if not isinstance(reply, ProviderReply):
                    self._send(500, b"responder returned no reply", "text/plain")
                    return
                if reply.http_error:
                    status, message = reply.http_error
                    body = {"error": {"type": "invalid_request_error", "message": message}}
                    self._send(status, json.dumps(body).encode(), "application/json")
                    return
                self._stream(body, reply)

            def _send(self, status: int, body: bytes, content_type: str) -> None:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            def _stream(self, request: Mapping[str, Any], reply: ProviderReply) -> None:
                model = request.get("model", "script-model")
                created = int(time.time())

                def chunk(delta: Mapping[str, Any], finish: str | None = None) -> bytes:
                    return (
                        "data: "
                        + json.dumps(
                            {
                                "id": "chatcmpl-scripted",
                                "object": "chat.completion.chunk",
                                "created": created,
                                "model": model,
                                "choices": [
                                    {
                                        "index": 0,
                                        "delta": dict(delta),
                                        "finish_reason": finish,
                                    }
                                ],
                            }
                        )
                        + "\n\n"
                    ).encode()

                chunks: list[bytes] = [chunk({"role": "assistant", "content": ""})]
                if reply.text:
                    chunks.append(chunk({"content": reply.text}))
                if reply.disconnect:
                    body = b"".join(chunks)
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Content-Length", str(len(body) + 4096))
                    self.send_header("Connection", "close")
                    self.end_headers()
                    self.wfile.write(body)
                    self.wfile.flush()
                    if reply.after_delta:
                        reply.after_delta()
                    self.close_connection = True
                    return
                if reply.tool_calls:
                    for index, call in enumerate(reply.tool_calls):
                        chunks.append(
                            chunk(
                                {
                                    "tool_calls": [
                                        {
                                            "index": index,
                                            "id": call.id,
                                            "type": "function",
                                            "function": {
                                                "name": call.name,
                                                "arguments": "",
                                            },
                                        }
                                    ]
                                }
                            )
                        )
                        chunks.append(
                            chunk(
                                {
                                    "tool_calls": [
                                        {
                                            "index": index,
                                            "function": {
                                                "arguments": json.dumps(
                                                    dict(call.arguments),
                                                    sort_keys=True,
                                                )
                                            },
                                        }
                                    ]
                                }
                            )
                        )
                    chunks.append(chunk({}, "tool_calls"))
                else:
                    chunks.append(chunk({}, reply.finish))
                chunks.append(
                    (
                        "data: "
                        + json.dumps(
                            {
                                "choices": [],
                                "usage": {
                                    "prompt_tokens": 10,
                                    "completion_tokens": 1,
                                    "total_tokens": 11,
                                },
                            }
                        )
                        + "\n\n"
                    ).encode()
                )
                chunks.append(b"data: [DONE]\n\n")
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Connection", "close")
                self.end_headers()
                for item in chunks:
                    self.wfile.write(item)
                    self.wfile.flush()
                self.close_connection = True

        self._server = _QuietThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="forksync-scripted-provider",
            daemon=True,
        )
        self._thread.start()

    @property
    def port(self) -> int:
        return int(self._server.server_address[1])

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5.0)

    def __enter__(self) -> "ScriptedProvider":
        return self

    def __exit__(self, *_args: Any) -> None:
        self.close()


def _cursor(message: Mapping[str, Any], order: str) -> str:
    payload = {"id": message["id"], "order": order, "direction": "next"}
    return base64.urlsafe_b64encode(
        json.dumps(payload, sort_keys=True).encode()
    ).decode()


def _decode_cursor(value: str) -> dict[str, Any] | None:
    try:
        padded = value + "=" * (-len(value) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict) or not isinstance(payload.get("id"), str):
        return None
    return payload


class FakeNativeServer:
    """Small HTTP fake for client protocol, pagination and failure mechanics."""

    def __init__(
        self,
        *,
        password: str = "fixture-password",
        version: str = "0.0.0-dev-test",
        tls_ca_mode: str = "bundled",
        page_size: int = 200,
        auto_turn: bool = False,
        auto_turn_outcome: str = "succeeded",
        auto_turn_identity: Mapping[str, Any] | None = None,
        interrupt_result: bool = True,
        compact_status: str = "completed",
        compact_model: Mapping[str, str] | None = None,
        compact_no_settle: bool = False,
        malformed_json: bool = False,
        duplicate_keys: bool = False,
        oversized: bool = False,
        delay_seconds: float = 0.0,
        repeated_cursor: bool = False,
        short_page_next: bool = False,
        drop_prompt_response: bool = False,
        redirect: bool = False,
    ) -> None:
        self.password = password
        self.version = version
        self.tls_ca_mode = tls_ca_mode
        self.page_size = page_size
        self.auto_turn = auto_turn
        self.auto_turn_outcome = auto_turn_outcome
        self.auto_turn_identity = dict(auto_turn_identity or {})
        self.interrupt_result = interrupt_result
        self.compact_status = compact_status
        self.compact_model = dict(compact_model or {})
        self.compact_no_settle = compact_no_settle
        self.malformed_json = malformed_json
        self.duplicate_keys = duplicate_keys
        self.oversized = oversized
        self.delay_seconds = delay_seconds
        self.repeated_cursor = repeated_cursor
        self.short_page_next = short_page_next
        self.drop_prompt_response = drop_prompt_response
        self.redirect = redirect
        self.sessions: dict[str, dict[str, Any]] = {}
        self.messages: dict[str, list[dict[str, Any]]] = {}
        self.inbox_items: dict[str, list[dict[str, Any]]] = {}
        self.permission_items: dict[str, list[dict[str, Any]]] = {}
        self.active: dict[str, Any] = {}
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        server = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_args: Any) -> None:
                return

            def _authorized(self) -> bool:
                return self.headers.get("Authorization", "") == _basic(server.password)

            def _body(self) -> dict[str, Any] | None:
                length = int(self.headers.get("Content-Length", "0") or "0")
                raw = self.rfile.read(length) if length else b"{}"
                try:
                    value = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    return None
                return value if isinstance(value, dict) else None

            def _send(self, status: int, payload: Any) -> None:
                if server.delay_seconds:
                    time.sleep(server.delay_seconds)
                if server.redirect:
                    self.send_response(302)
                    self.send_header("Location", "http://example.invalid/")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if server.malformed_json:
                    body = b"{not json"
                elif server.duplicate_keys:
                    body = b'{"data":{},"data":{}}'
                elif server.oversized:
                    body = b'{"data":"' + b"x" * (3 * 1024 * 1024) + b'"}'
                else:
                    body = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            def do_GET(self) -> None:  # noqa: N802
                authorized = self._authorized()
                parsed = urlparse(self.path)
                server.requests.append({"method": "GET", "path": parsed.path, "authorized": authorized})
                if not authorized:
                    self._send(401, {"error": "unauthorized"})
                    return
                path = parsed.path
                if path == "/api/info":
                    self._send(
                        200,
                        {
                            "version": server.version,
                            "pid": os.getpid(),
                            "hostname": "fake",
                            "urls": [f"http://127.0.0.1:{server.port}"],
                            "paths": {"tmp": "/tmp"},
                            "tlsCaMode": server.tls_ca_mode,
                            "capabilities": {},
                        },
                    )
                    return
                if path == "/api/model":
                    query = parse_qs(parsed.query)
                    directory = query.get("location[directory]", ["/tmp"])[0]
                    self._send(
                        200,
                        {
                            "location": {"directory": directory},
                            "data": [
                                {
                                    "id": "fixture-model",
                                    "providerID": "fixture-provider",
                                    "enabled": True,
                                    "variants": [{"id": "xhigh"}],
                                }
                            ],
                        },
                    )
                    return
                if path == "/api/session/active":
                    self._send(200, {"data": dict(server.active)})
                    return
                if re.fullmatch(r"/api/session/[^/]+/message", path):
                    session_id = path.split("/")[3]
                    query = parse_qs(parsed.query)
                    cursor = query.get("cursor", [None])[0]
                    if cursor is not None and not server.repeated_cursor:
                        decoded = _decode_cursor(cursor)
                        if decoded is None:
                            self._send(400, {"error": "invalid cursor"})
                            return
                        order = decoded.get("order", "desc")
                        limit = min(int(query.get("limit", [server.page_size])[0]), 200)
                        data, next_cursor = server._message_page(
                            session_id, order=order, limit=limit, anchor=decoded["id"]
                        )
                    else:
                        order = "desc" if server.repeated_cursor else query.get("order", ["desc"])[0]
                        limit = min(int(query.get("limit", [server.page_size])[0]), 200)
                        data, next_cursor = server._message_page(
                            session_id, order=order, limit=limit, anchor=None
                        )
                    if server.repeated_cursor:
                        next_cursor = "repeat-valid" if data else None
                    self._send(200, {"data": data, "cursor": {"previous": None, "next": next_cursor}})
                    return
                if re.fullmatch(r"/api/session/[^/]+/inbox", path):
                    session_id = path.split("/")[3]
                    self._send(200, {"data": list(server.inbox_items.get(session_id, []))})
                    return
                if re.fullmatch(r"/api/session/[^/]+/permission", path):
                    session_id = path.split("/")[3]
                    self._send(200, {"data": list(server.permission_items.get(session_id, []))})
                    return
                if re.fullmatch(r"/api/experimental/session/[^/]+/export", path):
                    session_id = path.split("/")[4]
                    self._send(
                        200,
                        {
                            "data": {
                                "info": server.sessions.get(session_id, {}),
                                "messages": server.messages.get(session_id, []),
                            }
                        },
                    )
                    return
                match = re.fullmatch(r"/api/session/([^/]+)", path)
                if match:
                    session = server.sessions.get(match.group(1))
                    if session is None:
                        self._send(404, {"error": "not found"})
                    else:
                        self._send(200, {"data": session})
                    return
                self._send(404, {"error": "not found"})

            def do_PATCH(self) -> None:  # noqa: N802
                authorized = self._authorized()
                parsed = urlparse(self.path)
                server.requests.append({"method": "PATCH", "path": parsed.path, "authorized": authorized})
                if not authorized:
                    self._send(401, {"error": "unauthorized"})
                    return
                session_id = parsed.path.rsplit("/", 1)[-1]
                session = server.sessions.get(session_id)
                if session is None:
                    self._send(404, {"error": "not found"})
                    return
                body = self._body()
                if body is None:
                    self._send(400, {"error": "invalid body"})
                    return
                if "permissions" in body:
                    session["permissions"] = list(body["permissions"])
                self._send(204, {})

            def do_POST(self) -> None:  # noqa: N802
                authorized = self._authorized()
                parsed = urlparse(self.path)
                server.requests.append({"method": "POST", "path": parsed.path, "authorized": authorized})
                if not authorized:
                    self._send(401, {"error": "unauthorized"})
                    return
                body = self._body()
                path = parsed.path
                if path == "/api/session":
                    if body is None:
                        self._send(400, {"error": "invalid body"})
                        return
                    session_id = body.get("id", "ses_fixture")
                    if session_id in server.sessions:
                        self._send(200, {"data": server.sessions[session_id]})
                        return
                    session = {
                        "id": session_id,
                        "agent": body.get("agent"),
                        "model": body.get("model"),
                        "location": body.get("location"),
                        "permissions": list(body.get("permissions", [])),
                        "projectID": "prj_fixture",
                        "cost": 0,
                        "tokens": {"input": 0, "output": 0},
                        "time": {"created": int(time.time() * 1000)},
                    }
                    server.sessions[session_id] = session
                    server.messages.setdefault(session_id, [])
                    self._send(200, {"data": session})
                    return
                match = re.fullmatch(r"/api/session/([^/]+)/prompt", path)
                if match:
                    session_id = match.group(1)
                    if body is None or session_id not in server.sessions:
                        self._send(400, {"error": "invalid prompt"})
                        return
                    message = {
                        "id": body.get("id", "msg_fixture"),
                        "sessionID": session_id,
                        "type": "user",
                        "text": body.get("text", ""),
                        "metadata": body.get("metadata", {}),
                        "time": {"created": int(time.time() * 1000)},
                    }
                    server.messages.setdefault(session_id, []).append(message)
                    if server.drop_prompt_response:
                        self.close_connection = True
                        return
                    if server.auto_turn:
                        identity = server.auto_turn_identity or {
                            "agent": server.sessions[session_id].get("agent"),
                            "model": server.sessions[session_id].get("model"),
                        }
                        server.messages[session_id].append(
                            {
                                "id": "msg_assistant_fixture",
                                "sessionID": session_id,
                                "type": "assistant",
                                "agent": identity.get("agent"),
                                "model": identity.get("model"),
                                "content": [{"type": "text", "text": "fixture reply"}],
                                "finish": "stop",
                                "time": {"created": int(time.time() * 1000), "completed": int(time.time() * 1000)},
                            }
                        )
                        server.messages[session_id].append(
                            {
                                "id": "msg_idle_fixture",
                                "sessionID": session_id,
                                "type": "idle",
                                "outcome": server.auto_turn_outcome,
                                "time": {"created": int(time.time() * 1000)},
                            }
                        )
                    self._send(
                        200,
                        {
                            "data": {
                                "id": message["id"],
                                "sessionID": session_id,
                                "type": "user",
                                "payload": {"text": message["text"], "metadata": message["metadata"]},
                                "delivery": body.get("delivery", "steer"),
                            }
                        },
                    )
                    return
                match = re.fullmatch(r"/api/session/([^/]+)/compact", path)
                if match:
                    session_id = match.group(1)
                    if body is None or session_id not in server.sessions:
                        self._send(400, {"error": "invalid compact"})
                        return
                    model = server.compact_model or server.sessions[session_id].get("model")
                    request_id = body.get("id", "msg_compact_fixture")
                    if not server.compact_no_settle:
                        server.messages.setdefault(session_id, []).append(
                            {
                                "id": request_id,
                                "candidateID": request_id,
                                "sessionID": session_id,
                                "type": "compaction",
                                "status": server.compact_status,
                                "published": server.compact_status == "completed",
                                "reason": "manual",
                                "model": model,
                                "summary": "fixture summary",
                                "time": {"created": int(time.time() * 1000)},
                            }
                        )
                    self._send(
                        200,
                        {
                            "data": {
                                "id": body.get("id", "msg_compact_fixture"),
                                "sessionID": session_id,
                                "type": "compaction",
                                "payload": {},
                                "delivery": body.get("delivery", "steer"),
                            }
                        },
                    )
                    return
                match = re.fullmatch(r"/api/experimental/session/([^/]+)/wait", path)
                if match:
                    self._send(204, {})
                    return
                match = re.fullmatch(r"/api/session/([^/]+)/interrupt", path)
                if match:
                    self._send(200, {"interrupted": server.interrupt_result})
                    return
                self._send(404, {"error": "not found"})

        self._server = _QuietThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="forksync-fake-native",
            daemon=True,
        )
        self._thread.start()

    @property
    def port(self) -> int:
        return int(self._server.server_address[1])

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def _message_page(
        self,
        session_id: str,
        *,
        order: str,
        limit: int,
        anchor: str | None,
    ) -> tuple[list[dict[str, Any]], str | None]:
        messages = list(self.messages.get(session_id, []))
        if order == "desc":
            messages.reverse()
        if anchor is not None:
            index = next(
                (position for position, item in enumerate(messages) if item.get("id") == anchor),
                None,
            )
            if index is None:
                return [], None
            page = messages[index + 1 : index + 1 + limit]
        else:
            page = messages[:limit]
        next_cursor = None
        if page and (len(page) == limit or self.short_page_next):
            next_cursor = _cursor(page[-1], order)
        return page, next_cursor

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5.0)

    def __enter__(self) -> "FakeNativeServer":
        return self

    def __exit__(self, *_args: Any) -> None:
        self.close()


def write_fake_executable(path: Path, *, content: str = "#!/bin/sh\nexit 0\n") -> Path:
    path.write_text(content, encoding="utf-8")
    os.chmod(path, 0o700)
    return path
