"""Authenticated loopback HTTP client for read-only runtime compatibility."""

from __future__ import annotations

import base64
import http.client
import json
import math
import socket
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final
from urllib.parse import quote, urlencode

from ..errors import (
    BlockedError,
    InvalidInputError,
    RecoverableError,
    SecurityFailure,
)

LOOPBACK_HOST: Final[str] = "127.0.0.1"
MAX_RESPONSE_BYTES: Final[int] = 2 * 1024 * 1024
DEFAULT_REQUEST_SECONDS: Final[float] = 10.0
# OpenCode returns session messages newest first by default and allows at most
# 200 entries per request. A finite page/message bound keeps cursor-following
# from turning one observation into unbounded work.
MESSAGE_PAGE_SIZE: Final[int] = 200
MAX_MESSAGE_PAGES: Final[int] = 50
MAX_MESSAGE_ENTRIES: Final[int] = 10_000


class RuntimeHTTPError(RecoverableError):
    default_code = "RUNTIME_HTTP_FAILED"
    default_stage = "runtime"


class RuntimeAuthError(SecurityFailure):
    default_code = "RUNTIME_AUTH_REJECTED"
    default_stage = "runtime"


class RuntimeProtocolError(BlockedError):
    default_code = "RUNTIME_PROTOCOL_INCOMPATIBLE"
    default_stage = "runtime"


class RuntimeServiceUnavailable(RuntimeHTTPError):
    default_code = "RUNTIME_SERVICE_UNAVAILABLE"


@dataclass(frozen=True)
class InfoResponse:
    version: str
    pid: int
    hostname: str | None
    urls: tuple[str, ...]
    paths: dict[str, Any] | None
    tls_ca_mode: str
    capabilities: dict[str, Any] | None
    payload: dict[str, Any]


@dataclass(frozen=True)
class ModelInfo:
    identifier: str
    model_id: str | None
    provider_id: str
    name: str | None
    enabled: bool | None
    variants: tuple[str, ...]
    payload: dict[str, Any]


@dataclass(frozen=True)
class CommandInfo:
    name: str
    description: str | None
    payload: dict[str, Any]


@dataclass(frozen=True)
class LocationEnvelope:
    directory: str
    data: tuple[Any, ...]
    payload: dict[str, Any]


def _basic_auth(password: str) -> str:
    raw = f"opencode:{password}".encode("utf-8")
    return "Basic " + base64.b64encode(raw).decode("ascii")


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON constant: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _decode_json(body: bytes) -> Any:
    try:
        return json.loads(
            body.decode("utf-8"),
            parse_constant=_reject_constant,
            object_pairs_hook=_unique_object,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeProtocolError(
            "runtime response is not valid JSON",
            code="RUNTIME_RESPONSE_MALFORMED",
            stage="runtime",
        ) from exc


def _normalized_directory(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise RuntimeProtocolError(
            "runtime location directory is missing",
            code="RUNTIME_LOCATION_MISSING",
            stage="runtime",
        )
    return str(Path(value).expanduser().resolve(strict=False))


class RuntimeHTTPClient:
    """Fixed loopback client; never proxies, redirects, or fetches arbitrary URLs."""

    def __init__(
        self,
        *,
        password: str,
        port: int,
        host: str = LOOPBACK_HOST,
        deadline_seconds: float = DEFAULT_REQUEST_SECONDS,
        max_response_bytes: int = MAX_RESPONSE_BYTES,
    ) -> None:
        if not isinstance(password, str) or not password:
            raise SecurityFailure(
                "runtime password is required",
                code="RUNTIME_AUTH_CONFIGURATION",
                stage="runtime",
            )
        if host != LOOPBACK_HOST:
            raise SecurityFailure(
                "runtime HTTP client is restricted to the literal loopback host",
                code="RUNTIME_ENDPOINT_UNTRUSTED",
                stage="runtime",
            )
        if type(port) is not int or not (1 <= port <= 65535):
            raise RuntimeProtocolError(
                "runtime port is invalid",
                code="RUNTIME_ENDPOINT_UNTRUSTED",
                stage="runtime",
            )
        deadline_value = float(deadline_seconds)
        if not math.isfinite(deadline_value) or deadline_value <= 0:
            raise InvalidInputError(
                "runtime request deadline must be finite and positive",
                code="RUNTIME_HTTP_DEADLINE",
                stage="runtime",
            )
        if (
            type(max_response_bytes) is not int
            or max_response_bytes <= 0
        ):
            raise InvalidInputError(
                "runtime response size limit must be a positive integer",
                code="RUNTIME_RESPONSE_BOUND",
                stage="runtime",
            )
        self.password = password
        self.port = port
        self.host = host
        self.deadline_seconds = deadline_value
        self.max_response_bytes = max_response_bytes
        self._authorization = _basic_auth(password)
        self.request_log: list[dict[str, Any]] = []

    def _connection(self) -> http.client.HTTPConnection:
        return http.client.HTTPConnection(
            self.host,
            self.port,
            timeout=max(0.1, self.deadline_seconds),
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        authorization: str | None = None,
        password_override: str | None = None,
        body: bytes | None = None,
        content_type: str | None = None,
        deadline_seconds: float | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        if not path.startswith("/api/") or "://" in path:
            raise SecurityFailure(
                "runtime client only supports fixed /api/ paths",
                code="RUNTIME_ENDPOINT_UNTRUSTED",
                stage="runtime",
            )
        remaining = float(
            self.deadline_seconds if deadline_seconds is None else deadline_seconds
        )
        if remaining <= 0:
            raise RuntimeHTTPError(
                "runtime request has no remaining deadline",
                code="RUNTIME_HTTP_DEADLINE",
                stage="runtime",
            )
        headers = {
            "Accept": "application/json",
            "Connection": "close",
            "Authorization": (
                _basic_auth(password_override)
                if password_override is not None
                else (authorization or self._authorization)
            ),
        }
        if body is not None:
            headers["Content-Type"] = content_type or "application/json"
            headers["Content-Length"] = str(len(body))
        connection = http.client.HTTPConnection(
            self.host,
            self.port,
            timeout=remaining,
        )
        interrupted = threading.Event()
        owned_socket = None

        def interrupt() -> None:
            interrupted.set()
            sock = owned_socket
            if sock is not None:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

        started = time.monotonic()
        timer = None
        response = None
        try:
            connection.connect()
            owned_socket = connection.sock
            budget = remaining - (time.monotonic() - started)
            if budget <= 0 or owned_socket is None:
                raise RuntimeHTTPError(
                    "runtime connection exceeded its bounded deadline",
                    code="RUNTIME_HTTP_DEADLINE",
                    stage="runtime",
                )
            owned_socket.settimeout(budget)
            timer = threading.Timer(budget, interrupt)
            timer.daemon = True
            timer.start()
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            status = response.status
            header_map = {key.lower(): value for key, value in response.getheaders()}
            chunks: list[bytes] = []
            total = 0
            while True:
                elapsed = time.monotonic() - started
                if interrupted.is_set() or elapsed >= remaining:
                    raise RuntimeHTTPError(
                        "runtime request exceeded its bounded deadline",
                        code="RUNTIME_HTTP_DEADLINE",
                        stage="runtime",
                    )
                reader = getattr(response, "read1", response.read)
                chunk = reader(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > self.max_response_bytes:
                    raise RuntimeProtocolError(
                        "runtime response exceeded the bounded size",
                        code="RUNTIME_RESPONSE_TOO_LARGE",
                        stage="runtime",
                    )
                chunks.append(chunk)
            body = b"".join(chunks)
            elapsed = time.monotonic() - started
            if interrupted.is_set() or elapsed >= remaining:
                raise RuntimeHTTPError(
                    "runtime request exceeded its bounded deadline",
                    code="RUNTIME_HTTP_DEADLINE",
                    stage="runtime",
                )
            self.request_log.append(
                {"method": method, "path": path, "status": status}
            )
            return status, header_map, body
        except (OSError, http.client.HTTPException) as exc:
            if interrupted.is_set() or (time.monotonic() - started) >= remaining:
                raise RuntimeHTTPError(
                    "runtime request exceeded its bounded deadline",
                    code="RUNTIME_HTTP_DEADLINE",
                    stage="runtime",
                ) from exc
            raise RuntimeHTTPError(
                f"runtime HTTP request failed: {exc}",
                code="RUNTIME_HTTP_FAILED",
                stage="runtime",
            ) from exc
        finally:
            if timer is not None:
                timer.cancel()
                timer.join()
            if response is not None:
                response.close()
            connection.close()

    def _check_status(
        self,
        status: int,
        *,
        path: str,
        allowed: tuple[int, ...] = (200,),
    ) -> None:
        if status in (301, 302, 303, 307, 308):
            raise RuntimeProtocolError(
                "runtime returned an unexpected redirect",
                code="RUNTIME_REDIRECT_REJECTED",
                stage="runtime",
            )
        if status in (401, 403):
            raise RuntimeAuthError(
                f"runtime rejected authentication with status {status}",
                code="RUNTIME_AUTH_REJECTED",
                stage="runtime",
            )
        if status == 404:
            raise RuntimeProtocolError(
                f"runtime endpoint is unavailable: {path}",
                code="RUNTIME_ENDPOINT_UNAVAILABLE",
                stage="runtime",
            )
        if status == 503:
            raise RuntimeServiceUnavailable(
                "runtime service is not ready",
                code="RUNTIME_SERVICE_UNAVAILABLE",
                stage="runtime",
            )
        if status not in allowed:
            raise RuntimeHTTPError(
                f"runtime returned unexpected status {status} for {path}",
                code="RUNTIME_HTTP_STATUS",
                stage="runtime",
            )

    def _decode_body(
        self,
        status: int,
        headers: dict[str, str],
        body: bytes,
        *,
        path: str,
    ) -> Any:
        if status == 204 or not body:
            return None
        content_type = headers.get("content-type", "")
        if content_type and "json" not in content_type.lower():
            raise RuntimeProtocolError(
                "runtime response content type is not JSON",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return _decode_json(body)

    def _get_json(
        self,
        path: str,
        *,
        password_override: str | None = None,
        allowed: tuple[int, ...] = (200,),
        deadline_seconds: float | None = None,
    ) -> tuple[int, Any]:
        status, headers, body = self._request(
            "GET",
            path,
            password_override=password_override,
            deadline_seconds=deadline_seconds,
        )
        self._check_status(status, path=path, allowed=allowed)
        return status, self._decode_body(status, headers, body, path=path)

    def _post_json(
        self,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        allowed: tuple[int, ...] = (200,),
        deadline_seconds: float | None = None,
    ) -> tuple[int, Any]:
        body = None
        if payload is not None:
            try:
                body = json.dumps(
                    payload,
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=False,
                    allow_nan=False,
                ).encode("utf-8")
            except (TypeError, ValueError) as exc:
                raise InvalidInputError(
                    "runtime request payload is not valid JSON",
                    code="RUNTIME_REQUEST_MALFORMED",
                    stage="runtime",
                ) from exc
        status, headers, response_body = self._request(
            "POST",
            path,
            body=body,
            content_type="application/json" if body is not None else None,
            deadline_seconds=deadline_seconds,
        )
        self._check_status(status, path=path, allowed=allowed)
        return status, self._decode_body(
            status, headers, response_body, path=path
        )

    @staticmethod
    def _data_object(payload: Any, *, endpoint: str) -> dict[str, Any]:
        if not isinstance(payload, dict) or not isinstance(
            payload.get("data"), dict
        ):
            raise RuntimeProtocolError(
                f"runtime {endpoint} response has no data object",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return payload["data"]

    @staticmethod
    def _data_list(payload: Any, *, endpoint: str) -> list[Any]:
        if not isinstance(payload, dict) or not isinstance(
            payload.get("data"), list
        ):
            raise RuntimeProtocolError(
                f"runtime {endpoint} response has no data list",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return payload["data"]

    def info(self) -> InfoResponse:
        _, payload = self._get_json("/api/info")
        if not isinstance(payload, dict):
            raise RuntimeProtocolError(
                "runtime /api/info response is not an object",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        version = payload.get("version")
        pid = payload.get("pid")
        if not isinstance(version, str) or not version:
            raise RuntimeProtocolError(
                "runtime /api/info version is missing or invalid",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        if type(pid) is not int or pid <= 0:
            raise RuntimeProtocolError(
                "runtime /api/info PID is missing or invalid",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        tls_ca_mode = payload.get("tlsCaMode")
        if tls_ca_mode != "bundled":
            raise SecurityFailure(
                "runtime process does not attest bundled TLS CA mode",
                code="RUNTIME_CA_ATTESTATION",
                stage="runtime",
            )
        hostname = payload.get("hostname")
        if hostname is not None and not isinstance(hostname, str):
            raise RuntimeProtocolError(
                "runtime /api/info hostname is invalid",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        urls = payload.get("urls")
        if urls is None:
            urls = []
        if not isinstance(urls, list) or not all(
            isinstance(item, str) for item in urls
        ):
            raise RuntimeProtocolError(
                "runtime /api/info urls are invalid",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        paths = payload.get("paths")
        if paths is not None and not isinstance(paths, dict):
            raise RuntimeProtocolError(
                "runtime /api/info paths are invalid",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        capabilities = payload.get("capabilities")
        if capabilities is not None and not isinstance(capabilities, dict):
            raise RuntimeProtocolError(
                "runtime /api/info capabilities are invalid",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        return InfoResponse(
            version=version,
            pid=pid,
            hostname=hostname,
            urls=tuple(urls),
            paths=paths,
            tls_ca_mode=tls_ca_mode,
            capabilities=capabilities,
            payload=payload,
        )

    @staticmethod
    def _location_path(endpoint: str, directory: Path | str) -> str:
        resolved = str(Path(directory).expanduser().resolve(strict=False))
        query = urlencode({"location[directory]": resolved}, quote_via=quote)
        return f"{endpoint}?{query}"

    @staticmethod
    def _envelope(payload: Any, *, endpoint: str) -> LocationEnvelope:
        if not isinstance(payload, dict):
            raise RuntimeProtocolError(
                f"runtime {endpoint} response is not an object",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        location = payload.get("location")
        if not isinstance(location, dict):
            raise RuntimeProtocolError(
                f"runtime {endpoint} location is missing",
                code="RUNTIME_LOCATION_MISSING",
                stage="runtime",
            )
        directory = location.get("directory")
        if not isinstance(directory, str) or not directory:
            raise RuntimeProtocolError(
                f"runtime {endpoint} location directory is missing",
                code="RUNTIME_LOCATION_MISSING",
                stage="runtime",
            )
        data = payload.get("data")
        if not isinstance(data, list):
            raise RuntimeProtocolError(
                f"runtime {endpoint} data is not a list",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return LocationEnvelope(
            directory=directory,
            data=tuple(data),
            payload=payload,
        )

    def models(self, directory: Path | str) -> tuple[LocationEnvelope, tuple[ModelInfo, ...]]:
        resolved = Path(directory).expanduser().resolve(strict=False)
        _, payload = self._get_json(self._location_path("/api/model", resolved))
        envelope = self._envelope(payload, endpoint="/api/model")
        if _normalized_directory(envelope.directory) != str(resolved):
            raise SecurityFailure(
                "runtime model inventory belongs to an unintended project location",
                code="RUNTIME_LOCATION_MISMATCH",
                stage="runtime",
            )
        models: list[ModelInfo] = []
        identifiers: set[tuple[str, str]] = set()
        for item in envelope.data:
            if not isinstance(item, dict):
                raise RuntimeProtocolError(
                    "runtime model entry is not an object",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            identifier = item.get("id")
            model_identifier = item.get("modelID")
            provider = item.get("providerID")
            if (
                not isinstance(identifier, str)
                or not identifier
                or not isinstance(provider, str)
                or not provider
            ):
                raise RuntimeProtocolError(
                    "runtime model identity is missing or invalid",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            if model_identifier is not None and (
                not isinstance(model_identifier, str) or not model_identifier
            ):
                raise RuntimeProtocolError(
                    "runtime modelID is invalid",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            identity_key = (provider, identifier)
            if identity_key in identifiers:
                raise RuntimeProtocolError(
                    "runtime model inventory contains duplicate provider-qualified "
                    "identities",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            identifiers.add(identity_key)
            enabled = item.get("enabled")
            if enabled is not None and not isinstance(enabled, bool):
                raise RuntimeProtocolError(
                    "runtime model enabled flag is invalid",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            variants = item.get("variants")
            variant_ids: list[str] = []
            if variants is not None:
                if not isinstance(variants, list):
                    raise RuntimeProtocolError(
                        "runtime model variants are invalid",
                        code="RUNTIME_MODEL_MALFORMED",
                        stage="runtime",
                    )
                for variant in variants:
                    if not isinstance(variant, dict) or not isinstance(
                        variant.get("id"), str
                    ):
                        raise RuntimeProtocolError(
                            "runtime model variant is malformed",
                            code="RUNTIME_MODEL_MALFORMED",
                            stage="runtime",
                        )
                    variant_ids.append(variant["id"])
            name = item.get("name")
            if name is not None and not isinstance(name, str):
                raise RuntimeProtocolError(
                    "runtime model name is invalid",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            models.append(
                ModelInfo(
                    identifier=identifier,
                    model_id=model_identifier,
                    provider_id=provider,
                    name=name,
                    enabled=enabled,
                    variants=tuple(variant_ids),
                    payload=item,
                )
            )
        return envelope, tuple(models)

    def commands(
        self, directory: Path | str
    ) -> tuple[LocationEnvelope, tuple[CommandInfo, ...]]:
        resolved = Path(directory).expanduser().resolve(strict=False)
        _, payload = self._get_json(self._location_path("/api/command", resolved))
        envelope = self._envelope(payload, endpoint="/api/command")
        if _normalized_directory(envelope.directory) != str(resolved):
            raise SecurityFailure(
                "runtime command registry belongs to an unintended project location",
                code="RUNTIME_LOCATION_MISMATCH",
                stage="runtime",
            )
        commands: list[CommandInfo] = []
        names: set[str] = set()
        for item in envelope.data:
            if not isinstance(item, dict):
                raise RuntimeProtocolError(
                    "runtime command entry is not an object",
                    code="RUNTIME_COMMAND_MALFORMED",
                    stage="runtime",
                )
            name = item.get("name")
            if not isinstance(name, str) or not name:
                raise RuntimeProtocolError(
                    "runtime command name is missing or invalid",
                    code="RUNTIME_COMMAND_MALFORMED",
                    stage="runtime",
                )
            if name in names:
                raise RuntimeProtocolError(
                    "runtime command registry contains duplicate names",
                    code="RUNTIME_COMMAND_MALFORMED",
                    stage="runtime",
                )
            names.add(name)
            description = item.get("description")
            if description is not None and not isinstance(description, str):
                raise RuntimeProtocolError(
                    "runtime command description is invalid",
                    code="RUNTIME_COMMAND_MALFORMED",
                    stage="runtime",
                )
            commands.append(
                CommandInfo(name=name, description=description, payload=item)
            )
        return envelope, tuple(commands)

    @staticmethod
    def _session_path(session_id: str, suffix: str = "") -> str:
        if not isinstance(session_id, str) or not session_id:
            raise InvalidInputError(
                "runtime session identity is required",
                code="RUNTIME_SESSION_ID",
                stage="runtime",
            )
        encoded = quote(session_id, safe="")
        return f"/api/session/{encoded}{suffix}"

    def create_session(
        self,
        *,
        session_id: str,
        agent: str,
        model: dict[str, Any],
        location: Path | str,
        permissions: tuple[dict[str, str], ...] | list[dict[str, str]],
        deadline_seconds: float | None = None,
    ) -> tuple[int, dict[str, Any]]:
        resolved = str(Path(location).expanduser().resolve(strict=False))
        status, payload = self._post_json(
            "/api/session",
            {
                "id": session_id,
                "agent": agent,
                "model": model,
                "location": {"directory": resolved},
                "permissions": list(permissions),
            },
            deadline_seconds=deadline_seconds,
        )
        return status, self._data_object(payload, endpoint="/api/session")

    def get_session(
        self,
        session_id: str,
        *,
        deadline_seconds: float | None = None,
    ) -> dict[str, Any]:
        _, payload = self._get_json(
            self._session_path(session_id),
            deadline_seconds=deadline_seconds,
        )
        return self._data_object(payload, endpoint="session.get")

    def prompt(
        self,
        session_id: str,
        *,
        text: str,
        message_id: str,
        metadata: dict[str, Any] | None = None,
        delivery: str = "steer",
        resume: bool = True,
        deadline_seconds: float | None = None,
    ) -> tuple[int, dict[str, Any]]:
        status, payload = self._post_json(
            self._session_path(session_id, "/prompt"),
            {
                "id": message_id,
                "text": text,
                "metadata": metadata or {},
                "delivery": delivery,
                "resume": resume,
            },
            deadline_seconds=deadline_seconds,
        )
        return status, self._data_object(payload, endpoint="session.prompt")

    def wait(
        self,
        session_id: str,
        *,
        deadline_seconds: float | None = None,
    ) -> int:
        status, _ = self._post_json(
            f"/api/experimental/session/{quote(session_id, safe='')}/wait",
            allowed=(200, 204),
            deadline_seconds=deadline_seconds,
        )
        return status

    def messages(
        self,
        session_id: str,
        *,
        deadline_seconds: float | None = None,
    ) -> list[dict[str, Any]]:
        """Return the session timeline in chronological order.

        The runtime's message endpoint defaults to descending order, so each
        explicit descending page is collected in traversal order and the whole
        sequence is reversed once. The supplied deadline is the total budget
        for every page, not a fresh budget per request.
        """

        started = time.monotonic()
        total_deadline = float(
            self.deadline_seconds
            if deadline_seconds is None
            else deadline_seconds
        )
        endpoint = self._session_path(session_id, "/message")
        pages: list[list[dict[str, Any]]] = []
        seen_cursors: set[str] = set()
        cursor: str | None = None
        entry_count = 0
        for _ in range(MAX_MESSAGE_PAGES):
            remaining = total_deadline - (time.monotonic() - started)
            if remaining <= 0:
                raise RuntimeHTTPError(
                    "runtime session message pagination exceeded its deadline",
                    code="RUNTIME_HTTP_DEADLINE",
                    stage="runtime",
                )
            query = (
                {"order": "desc", "limit": MESSAGE_PAGE_SIZE}
                if cursor is None
                else {"cursor": cursor, "limit": MESSAGE_PAGE_SIZE}
            )
            _, payload = self._get_json(
                endpoint + "?" + urlencode(query),
                deadline_seconds=remaining,
            )
            data = self._data_list(payload, endpoint="session.message")
            if not all(isinstance(item, dict) for item in data):
                raise RuntimeProtocolError(
                    "runtime session message entry is not an object",
                    code="RUNTIME_RESPONSE_MALFORMED",
                    stage="runtime",
                )
            cursor_payload = payload.get("cursor")
            if not isinstance(cursor_payload, dict):
                raise RuntimeProtocolError(
                    "runtime session.message response has no cursor object",
                    code="RUNTIME_RESPONSE_MALFORMED",
                    stage="runtime",
                )
            next_cursor = cursor_payload.get("next")
            if next_cursor is not None and (
                not isinstance(next_cursor, str) or not next_cursor
            ):
                raise RuntimeProtocolError(
                    "runtime session.message cursor.next is malformed",
                    code="RUNTIME_RESPONSE_MALFORMED",
                    stage="runtime",
                )
            if data:
                entry_count += len(data)
                if entry_count > MAX_MESSAGE_ENTRIES:
                    raise RuntimeProtocolError(
                        "runtime session message history exceeded the bounded "
                        "aggregate size",
                        code="RUNTIME_RESPONSE_TOO_LARGE",
                        stage="runtime",
                    )
                pages.append(data)
            if next_cursor is None:
                break
            if next_cursor in seen_cursors:
                raise RuntimeProtocolError(
                    "runtime session.message pagination repeated a cursor",
                    code="RUNTIME_RESPONSE_MALFORMED",
                    stage="runtime",
                )
            seen_cursors.add(next_cursor)
            cursor = next_cursor
        else:
            raise RuntimeProtocolError(
                "runtime session message pagination exceeded the bounded page "
                "count",
                code="RUNTIME_RESPONSE_TOO_LARGE",
                stage="runtime",
            )
        chronological = [item for page in pages for item in page]
        chronological.reverse()
        return chronological

    def inbox(
        self,
        session_id: str,
        *,
        deadline_seconds: float | None = None,
    ) -> list[dict[str, Any]]:
        _, payload = self._get_json(
            self._session_path(session_id, "/inbox"),
            deadline_seconds=deadline_seconds,
        )
        data = self._data_list(payload, endpoint="session.inbox")
        if not all(isinstance(item, dict) for item in data):
            raise RuntimeProtocolError(
                "runtime session inbox entry is not an object",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return list(data)

    def export_session(
        self,
        session_id: str,
        *,
        deadline_seconds: float | None = None,
    ) -> dict[str, Any]:
        _, payload = self._get_json(
            f"/api/experimental/session/{quote(session_id, safe='')}/export",
            deadline_seconds=deadline_seconds,
        )
        return self._data_object(payload, endpoint="session.export")

    def interrupt(
        self,
        session_id: str,
        *,
        resume: bool = False,
        deadline_seconds: float | None = None,
    ) -> dict[str, Any]:
        query = urlencode({"resume": "true" if resume else "false"})
        _, payload = self._post_json(
            self._session_path(session_id, "/interrupt") + "?" + query,
            {},
            deadline_seconds=deadline_seconds,
        )
        if not isinstance(payload, dict) or not isinstance(
            payload.get("interrupted"), bool
        ):
            raise RuntimeProtocolError(
                "runtime interrupt response is malformed",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return payload

    def auth_rejection_status(self) -> int:
        """Probe the protected endpoint with a wrong password and return 401/403."""

        status, _, _ = self._request(
            "GET",
            "/api/info",
            password_override="not-the-controller-password",
        )
        if status not in (401, 403):
            raise SecurityFailure(
                "runtime accepted a wrong password",
                code="RUNTIME_AUTH_NOT_ENFORCED",
                stage="runtime",
            )
        return status
