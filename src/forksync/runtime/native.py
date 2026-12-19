"""Small owned-process and bounded-HTTP boundary for native OpenCode.

The native server is started as a pipe-owned child.  Its readiness URL is
trusted only after the exact executable, page-owned PID, loopback listener and
TLS CA attestation agree.  HTTP has an absolute deadline and ordinary RPCs have a hard size
bound; a socket idle timeout alone is not sufficient.
"""

from __future__ import annotations

import base64
import ctypes
import http.client
import json
import math
import os
import signal
import socket
import stat
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any, Final, Mapping
from urllib.parse import quote, urlencode, urlsplit

from ..outcomes import Hold, ProtocolViolation, SecurityViolation
from ..project_inputs import Limits

LOOPBACK_HOST: Final[str] = "127.0.0.1"
MINIMAL_PATH: Final[str] = "/usr/bin:/bin:/usr/sbin:/sbin"
SYSTEM_LIBPROC: Final[str] = "/usr/lib/libproc.dylib"
PROC_PIDTBSDINFO: Final[int] = 3
PROC_PIDPATHINFO_MAXSIZE: Final[int] = 4096
READY_LINE_LIMIT: Final[int] = 4096
HTTP_READ_BLOCK: Final[int] = 64 * 1024
TERMINATION_GRACE_SECONDS: Final[float] = 5.0
TERMINATION_KILL_SECONDS: Final[float] = 5.0
MESSAGE_PAGE_SIZE: Final[int] = 200


def _resolved(path: Path) -> Path:
    try:
        return path.resolve(strict=True)
    except OSError as exc:
        raise SecurityViolation(
            f"path cannot be resolved: {path}",
            code="RUNTIME_PATH_UNTRUSTED",
            stage="runtime",
        ) from exc


def _inside(path: Path, roots: tuple[Path, ...]) -> bool:
    return any(path == root or path.is_relative_to(root) for root in roots)


@dataclass(frozen=True)
class ExecutableIdentity:
    requested_path: Path
    realpath: Path
    sha256: str
    version: str
    owner_uid: int
    size: int


def _normalized_version(value: str) -> str:
    text = value.strip().splitlines()[0].strip() if value.strip() else ""
    if text.startswith("opencode "):
        text = text[len("opencode ") :]
    if text.startswith("v"):
        text = text[1:]
    return text


def _version_output(path: Path) -> str:
    try:
        # The approved binary initializes logging even for --version.
        with tempfile.TemporaryDirectory(prefix="forksync-version-") as scratch:
            completed = subprocess.run(
                [str(path), "--version"],
                shell=False,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={
                    "PATH": MINIMAL_PATH, "LANG": "C.UTF-8", "TZ": "UTC",
                    "XDG_DATA_HOME": scratch, "XDG_CONFIG_HOME": scratch,
                    "XDG_CACHE_HOME": scratch, "XDG_STATE_HOME": scratch,
                },
                timeout=10,
            )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SecurityViolation(
            "selected executable cannot report its version",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        ) from exc
    if completed.returncode != 0:
        raise SecurityViolation(
            "selected executable version command failed",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        )
    return _normalized_version(completed.stdout.decode("utf-8", "replace"))


def verify_executable(
    path: Path | str,
    *,
    expected_sha256: str,
    expected_version: str,
    maintained_roots: tuple[Path | str, ...] = (),
) -> ExecutableIdentity:
    """Hash and version the selected executable without accepting a substitute."""
    identity = identify_executable(path, maintained_roots=maintained_roots, expected_sha256=expected_sha256 or "")
    if identity.version != _normalized_version(expected_version):
        raise SecurityViolation(
            "selected executable version mismatched",
            code="RUNTIME_IDENTITY_MISMATCH",
            stage="runtime",
        )
    return identity


def identify_executable(path: Path | str, *, maintained_roots: tuple[Path | str, ...],
                        expected_sha256: str | None = None) -> ExecutableIdentity:
    """Inspect a trusted selection. Check any existing pin before executing --version."""
    requested = Path(path).expanduser()
    if not requested.is_absolute():
        raise SecurityViolation(
            "selected executable path must be absolute",
            code="RUNTIME_PATH_UNTRUSTED",
            stage="runtime",
        )
    resolved = _resolved(requested)
    roots = tuple(_resolved(Path(root).expanduser()) for root in maintained_roots)
    if _inside(requested, roots) or _inside(resolved, roots):
        raise SecurityViolation(
            "selected executable is inside a maintained repository",
            code="RUNTIME_PATH_UNTRUSTED",
            stage="runtime",
        )
    try:
        with resolved.open("rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode) or not os.access(resolved, os.X_OK):
                raise OSError("not an executable regular file")
            digest = sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
            after = os.fstat(stream.fileno())
        current = resolved.stat()

        def stamp(value: os.stat_result) -> tuple[int, ...]:
            return (
                value.st_dev,
                value.st_ino,
                value.st_size,
                value.st_mtime_ns,
                value.st_ctime_ns,
                value.st_uid,
                value.st_mode,
            )

        if (
            stamp(before) != stamp(after)
            or stamp(after) != stamp(current)
            or (expected_sha256 is not None and digest.hexdigest() != expected_sha256.lower())
        ):
            raise SecurityViolation(
                "selected executable identity changed or hash mismatched",
                code="RUNTIME_IDENTITY_MISMATCH",
                stage="runtime",
            )
    except OSError as exc:
        raise SecurityViolation(
            "selected executable cannot be read",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        ) from exc
    version = _version_output(resolved)
    if not version:
        raise SecurityViolation(
            "selected executable reported an empty version",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        )
    return ExecutableIdentity(
        requested_path=requested,
        realpath=resolved,
        sha256=digest.hexdigest(),
        version=version,
        owner_uid=before.st_uid,
        size=before.st_size,
    )


@dataclass(frozen=True)
class ProcessObservation:
    pid: int
    owner_uid: int
    process_start: str
    executable_realpath: Path


def _bsd_info(pid: int) -> tuple[int, int, str] | None:
    try:
        library = ctypes.CDLL(SYSTEM_LIBPROC, use_errno=True)
    except OSError:
        return None

    class BSDInfo(ctypes.Structure):
        _fields_ = [
            ("pbi_flags", ctypes.c_uint32),
            ("pbi_status", ctypes.c_uint32),
            ("pbi_xstatus", ctypes.c_uint32),
            ("pbi_pid", ctypes.c_uint32),
            ("pbi_ppid", ctypes.c_uint32),
            ("pbi_uid", ctypes.c_uint32),
            ("pbi_gid", ctypes.c_uint32),
            ("pbi_ruid", ctypes.c_uint32),
            ("pbi_rgid", ctypes.c_uint32),
            ("pbi_svuid", ctypes.c_uint32),
            ("pbi_svgid", ctypes.c_uint32),
            ("rfu_1", ctypes.c_uint32),
            ("pbi_comm", ctypes.c_char * 16),
            ("pbi_name", ctypes.c_char * 32),
            ("pbi_nfiles", ctypes.c_uint32),
            ("pbi_pgid", ctypes.c_uint32),
            ("pbi_pjobc", ctypes.c_uint32),
            ("e_tdev", ctypes.c_uint32),
            ("e_tpgid", ctypes.c_uint32),
            ("pbi_nice", ctypes.c_int32),
            ("pbi_start_tvsec", ctypes.c_uint64),
            ("pbi_start_tvusec", ctypes.c_uint64),
        ]

    info = BSDInfo()
    copied = library.proc_pidinfo(
        pid, PROC_PIDTBSDINFO, 0, ctypes.byref(info), ctypes.sizeof(info)
    )
    if copied != ctypes.sizeof(info):
        return None
    return (
        info.pbi_pid,
        info.pbi_uid,
        f"{info.pbi_start_tvsec}.{info.pbi_start_tvusec:06d}",
    )


def _pid_path(pid: int) -> Path | None:
    try:
        library = ctypes.CDLL(SYSTEM_LIBPROC, use_errno=True)
    except OSError:
        return None
    buffer = ctypes.create_string_buffer(PROC_PIDPATHINFO_MAXSIZE)
    copied = library.proc_pidpath(pid, buffer, PROC_PIDPATHINFO_MAXSIZE)
    if copied <= 0:
        return None
    return Path(buffer.value.decode("utf-8", "replace"))


class ProcessIdentityUnavailable(SecurityViolation):
    """An incomplete kernel sample, distinct from an observed identity change."""

    def __init__(self, pid: int, info: tuple[int, int, str] | None, path: Path | None):
        self.pid = pid
        self.info = info
        self.path = path
        super().__init__(
            f"owned process identity is unavailable for PID {pid}",
            code="RUNTIME_PROCESS_UNVERIFIED",
            stage="runtime",
        )


def observe_process(pid: int) -> ProcessObservation:
    info = _bsd_info(pid)
    if info is not None and info[0] != pid:
        raise SecurityViolation(
            "process identity changed while observing it",
            code="RUNTIME_PROCESS_UNVERIFIED",
            stage="runtime",
        )
    path = _pid_path(pid)
    if info is None or path is None:
        raise ProcessIdentityUnavailable(pid, info, path)
    observed_pid, owner_uid, process_start = info
    return ProcessObservation(
        pid=observed_pid,
        owner_uid=owner_uid,
        process_start=process_start,
        executable_realpath=_resolved(path),
    )


def verify_owned_process(
    popen: subprocess.Popen[bytes],
    observation: ProcessObservation,
    *,
    expected_executable: Path,
) -> ProcessObservation:
    """Require the reported PID to be the exact child this controller owns."""

    if popen.poll() is not None:
        raise SecurityViolation(
            "owned native process is no longer running",
            code="RUNTIME_PROCESS_EXITED",
            stage="runtime",
        )
    current = observe_process(popen.pid)
    expected = expected_executable.resolve(strict=True)
    if (
        observation.pid != popen.pid
        or current.pid != popen.pid
        or current.process_start != observation.process_start
        or current.executable_realpath != expected
        or observation.executable_realpath != expected
    ):
        raise SecurityViolation(
            "reported runtime PID does not identify the owned executable",
            code="RUNTIME_PROCESS_IDENTITY_MISMATCH",
            stage="runtime",
        )
    return current


def observe_process_family(pid: int) -> tuple[set[int], set[int]]:
    """Return the owned process group and direct children using the native process API."""
    # Darwin's PROC_PGRP_ONLY selector filters the kernel process table by PGID.
    process_group_selector = 2
    buffer = (ctypes.c_int * 4096)()
    capacity = ctypes.sizeof(buffer)

    def read(function, *arguments, bytes_returned=False):
        ctypes.set_errno(0)
        size = function(*arguments, ctypes.byref(buffer), capacity)
        # proc_listpids returns bytes, while proc_listchildpids returns a PID count.
        count, remainder = divmod(size, ctypes.sizeof(ctypes.c_int) if bytes_returned else 1)
        if count < 0 or count >= len(buffer) or remainder or ctypes.get_errno():
            raise Hold("owned runtime process inventory is unavailable",
                       code="RUNTIME_PROCESS_FAMILY_UNAVAILABLE", stage="runtime")
        return set(buffer[:count])

    try:
        library = ctypes.CDLL(SYSTEM_LIBPROC, use_errno=True)
        group = os.getpgid(pid)
        if group != pid:
            raise OSError("the runtime does not lead its own process group")
        members = read(library.proc_listpids, process_group_selector, group, bytes_returned=True)
        children = read(library.proc_listchildpids, pid)
    except (OSError, AttributeError) as exc:
        raise Hold("cannot observe the owned runtime process family",
                   code="RUNTIME_PROCESS_FAMILY_UNAVAILABLE", stage="runtime") from exc
    if pid not in members:
        raise Hold("the owned runtime is absent from its expected process group",
                   code="RUNTIME_PROCESS_FAMILY_UNAVAILABLE", stage="runtime")
    return members, children


def _listening_addresses(pid: int) -> tuple[str, ...]:
    lsof = Path("/usr/sbin/lsof")
    if not lsof.exists():
        raise Hold(
            "trusted listener observation is unavailable",
            code="RUNTIME_LISTENER_OBSERVATION_UNAVAILABLE",
            stage="runtime",
        )
    try:
        completed = subprocess.run(
            [
                str(lsof),
                "-nP",
                "-a",
                "-p",
                str(pid),
                "-iTCP",
                "-sTCP:LISTEN",
                "-Fn",
            ],
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Hold(
            f"listener observation failed: {exc}",
            code="RUNTIME_LISTENER_OBSERVATION_UNAVAILABLE",
            stage="runtime",
        ) from exc
    return tuple(
        line[1:].strip()
        for line in completed.stdout.splitlines()
        if line.startswith("n") and line[1:].strip()
    )


def verify_listener(pid: int, port: int) -> str:
    addresses = _listening_addresses(pid)
    expected = f"{LOOPBACK_HOST}:{port}"
    on_port = [address for address in addresses if address.endswith(f":{port}")]
    if on_port != [expected]:
        raise SecurityViolation(
            "owned process must listen only on the exact literal loopback endpoint",
            code="RUNTIME_PROCESS_LISTENER_MISMATCH",
            stage="runtime",
        )
    return expected


@dataclass(frozen=True)
class ReadyEndpoint:
    url: str
    host: str
    port: int


def parse_ready_url(raw: str) -> ReadyEndpoint:
    """Accept only a literal IPv4 loopback ready URL with a nonzero port."""

    if not isinstance(raw, str) or not raw:
        raise ProtocolViolation(
            "native ready line has no URL",
            code="RUNTIME_READY_URL_MISSING",
            stage="runtime",
        )
    parsed = urlsplit(raw)
    if (
        parsed.scheme != "http"
        or parsed.hostname != LOOPBACK_HOST
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
    ):
        raise SecurityViolation(
            "native ready URL is not the supported literal loopback endpoint",
            code="RUNTIME_ENDPOINT_UNTRUSTED",
            stage="runtime",
        )
    try:
        port = parsed.port
    except ValueError as exc:
        raise ProtocolViolation(
            "native ready URL has no valid port",
            code="RUNTIME_ENDPOINT_UNTRUSTED",
            stage="runtime",
        ) from exc
    if type(port) is not int or not (1 <= port <= 65535):
        raise SecurityViolation(
            "native ready URL has no nonzero port",
            code="RUNTIME_ENDPOINT_UNTRUSTED",
            stage="runtime",
        )
    canonical = f"http://{LOOPBACK_HOST}:{port}"
    if raw.rstrip("/") != canonical:
        raise SecurityViolation(
            "native ready URL is not canonical",
            code="RUNTIME_ENDPOINT_UNTRUSTED",
            stage="runtime",
        )
    return ReadyEndpoint(url=canonical, host=LOOPBACK_HOST, port=port)


@dataclass(frozen=True)
class NativeInfo:
    version: str
    pid: int
    hostname: str | None
    urls: tuple[str, ...]
    tls_ca_mode: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class ModelInfo:
    provider_id: str
    model_id: str
    variants: tuple[str, ...]
    enabled: bool | None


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


def decode_json(body: bytes, *, endpoint: str) -> Any:
    try:
        return json.loads(
            body.decode("utf-8"),
            parse_constant=_reject_constant,
            object_pairs_hook=_unique_object,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ProtocolViolation(
            f"native {endpoint} response is not valid JSON",
            code="RUNTIME_RESPONSE_MALFORMED",
            stage="runtime",
        ) from exc


class NativeHTTPClient:
    """Authenticated loopback client with no proxy or redirect behavior."""

    def __init__(
        self,
        *,
        password: str,
        port: int,
        deadline_seconds: float,
        max_response_bytes: int,
    ) -> None:
        if not isinstance(password, str) or not password:
            raise SecurityViolation(
                "native server password is required",
                code="RUNTIME_AUTH_CONFIGURATION",
                stage="runtime",
            )
        if type(port) is not int or not (1 <= port <= 65535):
            raise SecurityViolation(
                "native port is invalid",
                code="RUNTIME_ENDPOINT_UNTRUSTED",
                stage="runtime",
            )
        if not math.isfinite(float(deadline_seconds)) or deadline_seconds <= 0:
            raise SecurityViolation(
                "native request deadline must be finite and positive",
                code="RUNTIME_DEADLINE_INVALID",
                stage="runtime",
            )
        if type(max_response_bytes) is not int or max_response_bytes <= 0:
            raise SecurityViolation(
                "native response bound must be a positive integer",
                code="RUNTIME_RESPONSE_BOUND",
                stage="runtime",
            )
        self._password = password
        self.port = port
        self.deadline_seconds = float(deadline_seconds)
        self.max_response_bytes = max_response_bytes
        self.export_directory: Path | None = None
        self.progress = None
        self._authorization = _basic_auth(password)
        self.request_log: list[dict[str, Any]] = []

    def __repr__(self) -> str:
        return (
            f"NativeHTTPClient(host={LOOPBACK_HOST!r}, port={self.port!r}, "
            "password=[REDACTED])"
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        body: bytes | None = None,
        export_stream=None,
        content_type: str | None = None,
        authorization: bool = True,
        deadline_seconds: float | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        if (
            not isinstance(path, str)
            or not path.startswith("/api/")
            or "://" in path
            or "#" in path
        ):
            raise SecurityViolation(
                "native client only supports fixed /api/ paths",
                code="RUNTIME_ENDPOINT_UNTRUSTED",
                stage="runtime",
            )
        remaining = float(
            self.deadline_seconds if deadline_seconds is None else deadline_seconds
        )
        if not math.isfinite(remaining) or remaining <= 0:
            raise Hold(
                "native request has no remaining deadline",
                code="RUNTIME_HTTP_DEADLINE",
                stage="runtime",
            )
        headers = {
            "Accept": "application/json",
            "Connection": "close",
        }
        if authorization:
            headers["Authorization"] = self._authorization
        if body is not None:
            headers["Content-Type"] = content_type or "application/json"
            headers["Content-Length"] = str(len(body))
        connection = http.client.HTTPConnection(
            LOOPBACK_HOST, self.port, timeout=remaining
        )
        interrupted = threading.Event()
        owned_socket: socket.socket | None = None

        def interrupt() -> None:
            interrupted.set()
            if owned_socket is not None:
                try:
                    owned_socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

        started = time.monotonic()
        timer: threading.Timer | None = None
        response: http.client.HTTPResponse | None = None
        try:
            connection.connect()
            owned_socket = connection.sock
            budget = remaining - (time.monotonic() - started)
            if budget <= 0 or owned_socket is None:
                raise Hold(
                    "native connection exceeded its bounded deadline",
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
                if interrupted.is_set() or (time.monotonic() - started) >= remaining:
                    raise Hold(
                        "native request exceeded its bounded deadline",
                        code="RUNTIME_HTTP_DEADLINE",
                        stage="runtime",
                    )
                chunk = response.read(HTTP_READ_BLOCK)
                if not chunk:
                    break
                total += len(chunk)
                if export_stream is not None:
                    export_stream.write(chunk)
                    if self.progress:
                        self.progress(f"export received {total} bytes", periodic=True)
                    continue
                if total > self.max_response_bytes:
                    raise ProtocolViolation(
                        f"native response exceeded the bounded size for {method} "
                        f"{path.split('?', 1)[0]}: read {total} bytes "
                        f"(limit {self.max_response_bytes})",
                        code="RUNTIME_RESPONSE_TOO_LARGE",
                        stage="runtime",
                    )
                chunks.append(chunk)
            if interrupted.is_set() or (time.monotonic() - started) >= remaining:
                raise Hold(
                    "native request exceeded its bounded deadline",
                    code="RUNTIME_HTTP_DEADLINE",
                    stage="runtime",
                )
            if response.length:
                raise http.client.IncompleteRead(b"", response.length)
            self.request_log.append(
                {"method": method, "path": path, "status": status}
            )
            return status, header_map, b"".join(chunks)
        except (OSError, http.client.HTTPException) as exc:
            if interrupted.is_set() or (time.monotonic() - started) >= remaining:
                raise Hold(
                    "native request exceeded its bounded deadline",
                    code="RUNTIME_HTTP_DEADLINE",
                    stage="runtime",
                ) from exc
            raise Hold(
                f"native HTTP request failed: {exc}",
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

    @staticmethod
    def _check_status(
        status: int,
        *,
        path: str,
        allowed: tuple[int, ...],
    ) -> None:
        if status in (301, 302, 303, 307, 308):
            raise SecurityViolation(
                "native response attempted an unexpected redirect",
                code="RUNTIME_REDIRECT_REJECTED",
                stage="runtime",
            )
        if status in (401, 403):
            raise SecurityViolation(
                "native server rejected authentication",
                code="RUNTIME_AUTH_REJECTED",
                stage="runtime",
            )
        if status not in allowed:
            raise ProtocolViolation(
                f"native returned unexpected status {status} for {path}",
                code="RUNTIME_HTTP_STATUS",
                stage="runtime",
            )

    def _decode_body(
        self,
        status: int,
        headers: Mapping[str, str],
        body: bytes,
        *,
        path: str,
    ) -> Any:
        if status == 204 or not body:
            return None
        content_type = headers.get("content-type", "")
        if content_type and "json" not in content_type.lower():
            raise ProtocolViolation(
                "native response content type is not JSON",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return decode_json(body, endpoint=path)

    def request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        allowed: tuple[int, ...] = (200,),
        authorization: bool = True,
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
                raise ProtocolViolation(
                    "native request payload is not valid JSON",
                    code="RUNTIME_REQUEST_MALFORMED",
                    stage="runtime",
                ) from exc
        status, headers, response_body = self._request(
            method.upper(),
            path,
            body=body,
            content_type="application/json" if body is not None else None,
            authorization=authorization,
            deadline_seconds=deadline_seconds,
        )
        self._check_status(status, path=path, allowed=allowed)
        return status, self._decode_body(
            status, headers, response_body, path=path
        )

    @staticmethod
    def data_object(payload: Any, *, endpoint: str) -> dict[str, Any]:
        if not isinstance(payload, dict) or not isinstance(
            payload.get("data"), dict
        ):
            raise ProtocolViolation(
                f"native {endpoint} response has no data object",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return payload["data"]

    @staticmethod
    def data_list(payload: Any, *, endpoint: str) -> list[Any]:
        if not isinstance(payload, dict) or not isinstance(
            payload.get("data"), list
        ):
            raise ProtocolViolation(
                f"native {endpoint} response has no data list",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return payload["data"]

    def info(self) -> NativeInfo:
        _, payload = self.request("GET", "/api/info")
        if not isinstance(payload, dict):
            raise ProtocolViolation(
                "native /api/info response is not an object",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        version = payload.get("version")
        pid = payload.get("pid")
        tls_ca_mode = payload.get("tlsCaMode")
        urls = payload.get("urls", [])
        hostname = payload.get("hostname")
        if not isinstance(version, str) or not version:
            raise ProtocolViolation(
                "native /api/info version is missing",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        if type(pid) is not int or pid <= 0:
            raise ProtocolViolation(
                "native /api/info PID is missing",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        if tls_ca_mode != "bundled":
            raise SecurityViolation(
                "native process does not attest bundled TLS CA mode",
                code="RUNTIME_CA_ATTESTATION",
                stage="runtime",
            )
        if hostname is not None and not isinstance(hostname, str):
            raise ProtocolViolation(
                "native /api/info hostname is invalid",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        if not isinstance(urls, list) or not all(
            isinstance(item, str) for item in urls
        ):
            raise ProtocolViolation(
                "native /api/info urls are invalid",
                code="RUNTIME_INFO_MALFORMED",
                stage="runtime",
            )
        return NativeInfo(
            version=version,
            pid=pid,
            hostname=hostname,
            urls=tuple(urls),
            tls_ca_mode=tls_ca_mode,
            payload=payload,
        )

    def unauthenticated_info_status(self) -> int:
        status, _, _ = self._request("GET", "/api/info", authorization=False)
        return status

    @staticmethod
    def _session_path(session_id: str, suffix: str = "") -> str:
        if not isinstance(session_id, str) or not session_id:
            raise SecurityViolation(
                "native session identity is required",
                code="RUNTIME_SESSION_ID",
                stage="runtime",
            )
        return f"/api/session/{quote(session_id, safe='')}{suffix}"

    def create_session(
        self,
        *,
        session_id: str,
        agent: str,
        model: Mapping[str, str],
        location: Path | str,
        permissions: tuple[dict[str, str], ...] | list[dict[str, str]],
        deadline_seconds: float | None = None,
    ) -> dict[str, Any]:
        resolved = str(Path(location).expanduser().resolve(strict=False))
        _, payload = self.request(
            "POST",
            "/api/session",
            payload={
                "id": session_id,
                "agent": agent,
                "model": dict(model),
                "location": {"directory": resolved},
                "permissions": list(permissions),
            },
            deadline_seconds=deadline_seconds,
        )
        return self.data_object(payload, endpoint="/api/session")

    def get_session(
        self, session_id: str, *, deadline_seconds: float | None = None
    ) -> dict[str, Any]:
        _, payload = self.request(
            "GET",
            self._session_path(session_id),
            deadline_seconds=deadline_seconds,
        )
        return self.data_object(payload, endpoint="session.get")

    def update_permissions(
        self,
        session_id: str,
        permissions: tuple[dict[str, str], ...] | list[dict[str, str]],
        *,
        deadline_seconds: float | None = None,
    ) -> None:
        status, _ = self.request(
            "PATCH",
            self._session_path(session_id),
            payload={"permissions": list(permissions)},
            allowed=(204,),
            deadline_seconds=deadline_seconds,
        )
        if status != 204:
            raise ProtocolViolation(
                "native permission replacement did not return 204",
                code="AUTH_PERMISSION_UPDATE_NOT_DURABLE",
                stage="authorization",
            )

    def prompt(
        self,
        session_id: str,
        *,
        text: str,
        message_id: str,
        metadata: Mapping[str, Any] | None = None,
        delivery: str = "steer",
        resume: bool = True,
        deadline_seconds: float | None = None,
    ) -> dict[str, Any]:
        _, payload = self.request(
            "POST",
            self._session_path(session_id, "/prompt"),
            payload={
                "id": message_id,
                "text": text,
                "metadata": dict(metadata or {}),
                "delivery": delivery,
                "resume": resume,
            },
            deadline_seconds=deadline_seconds,
        )
        return self.data_object(payload, endpoint="session.prompt")

    def wait(
        self, session_id: str, *, deadline_seconds: float | None = None
    ) -> int:
        status, _ = self.request(
            "POST",
            f"/api/experimental/session/{quote(session_id, safe='')}/wait",
            allowed=(200, 204),
            deadline_seconds=deadline_seconds,
        )
        return status

    def active_sessions(
        self, *, deadline_seconds: float | None = None
    ) -> dict[str, Any]:
        _, payload = self.request(
            "GET", "/api/session/active", deadline_seconds=deadline_seconds
        )
        return self.data_object(payload, endpoint="session.active")

    def messages(
        self,
        session_id: str,
        *,
        type_filter: str | None = None,
        deadline_seconds: float | None = None,
        latest_page: bool = False,
        max_pages: int = 50,
        max_entries: int = 10_000,
        through_message_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return chronological messages, following opaque descending cursors.

        When a caller separately verifies the full session export, it can
        stop at the page containing its current prompt. The page/entry/byte
        bounds still apply; not finding the prompt is not proof of a turn.
        """

        started = time.monotonic()
        total_deadline = float(
            self.deadline_seconds
            if deadline_seconds is None
            else deadline_seconds
        )
        endpoint = self._session_path(session_id, "/message")
        pages: list[list[dict[str, Any]]] = []
        seen: set[str] = set()
        cursor: str | None = None
        entries = 0
        limit = MESSAGE_PAGE_SIZE
        for _ in range(max_pages):
            while True:
                remaining = total_deadline - (time.monotonic() - started)
                if remaining <= 0:
                    raise Hold(
                        "native message pagination exceeded its deadline",
                        code="RUNTIME_HTTP_DEADLINE",
                        stage="runtime",
                    )
                query: dict[str, Any] = {"limit": limit}
                if cursor is None:
                    query["order"] = "desc"
                else:
                    query["cursor"] = cursor
                if type_filter is not None:
                    query["type"] = type_filter
                try:
                    _, payload = self.request(
                        "GET",
                        endpoint + "?" + urlencode(query),
                        deadline_seconds=remaining,
                    )
                except ProtocolViolation as exc:
                    if exc.code != "RUNTIME_RESPONSE_TOO_LARGE" or limit == 1:
                        raise
                    # Full messages can vary in size. Retry only this unread
                    # page, without consuming its cursor or raising the bound.
                    limit = max(1, limit // 2)
                else:
                    break
            data = self.data_list(payload, endpoint="session.message")
            if not all(isinstance(item, dict) for item in data):
                raise ProtocolViolation(
                    "native session message entry is not an object",
                    code="RUNTIME_RESPONSE_MALFORMED",
                    stage="runtime",
                )
            cursor_payload = payload.get("cursor")
            if not isinstance(cursor_payload, dict):
                raise ProtocolViolation(
                    "native session.message response has no cursor object",
                    code="RUNTIME_RESPONSE_MALFORMED",
                    stage="runtime",
                )
            next_cursor = cursor_payload.get("next")
            if next_cursor is not None and (
                not isinstance(next_cursor, str) or not next_cursor
            ):
                raise ProtocolViolation(
                    "native session.message cursor.next is malformed",
                    code="RUNTIME_RESPONSE_MALFORMED",
                    stage="runtime",
                )
            if data:
                entries += len(data)
                if entries > max_entries:
                    raise ProtocolViolation(
                        "native message history exceeded the bounded aggregate size",
                        code="RUNTIME_RESPONSE_TOO_LARGE",
                        stage="runtime",
                    )
                pages.append(data)
            if (latest_page or next_cursor is None or
                    (through_message_id is not None and
                     any(item.get("id") == through_message_id for item in data))):
                break
            if next_cursor in seen:
                raise ProtocolViolation(
                    "native message pagination repeated a cursor",
                    code="RUNTIME_RESPONSE_MALFORMED",
                    stage="runtime",
                )
            seen.add(next_cursor)
            cursor = next_cursor
        else:
            raise ProtocolViolation(
                "native message pagination exceeded the bounded page count",
                code="RUNTIME_RESPONSE_TOO_LARGE",
                stage="runtime",
            )
        chronological = [item for page in pages for item in page]
        chronological.reverse()
        return chronological

    def inbox(
        self, session_id: str, *, deadline_seconds: float | None = None
    ) -> list[dict[str, Any]]:
        _, payload = self.request(
            "GET",
            self._session_path(session_id, "/inbox"),
            deadline_seconds=deadline_seconds,
        )
        data = self.data_list(payload, endpoint="session.inbox")
        if not all(isinstance(item, dict) for item in data):
            raise ProtocolViolation(
                "native inbox entry is not an object",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return list(data)

    def pending_permissions(
        self, session_id: str, *, deadline_seconds: float | None = None
    ) -> list[dict[str, Any]]:
        _, payload = self.request(
            "GET",
            self._session_path(session_id, "/permission"),
            deadline_seconds=deadline_seconds,
        )
        data = self.data_list(payload, endpoint="session.permission")
        if not all(isinstance(item, dict) for item in data):
            raise ProtocolViolation(
                "native permission request is not an object",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return list(data)

    def interrupt(
        self,
        session_id: str,
        *,
        resume: bool = False,
        deadline_seconds: float | None = None,
    ) -> bool:
        query = urlencode({"resume": "true" if resume else "false"})
        _, payload = self.request(
            "POST",
            self._session_path(session_id, "/interrupt") + "?" + query,
            payload={},
            deadline_seconds=deadline_seconds,
        )
        if not isinstance(payload, dict) or not isinstance(
            payload.get("interrupted"), bool
        ):
            raise ProtocolViolation(
                "native interrupt response is malformed",
                code="RUNTIME_RESPONSE_MALFORMED",
                stage="runtime",
            )
        return payload["interrupted"]

    def compact(
        self,
        session_id: str,
        *,
        message_id: str,
        delivery: str = "steer",
        deadline_seconds: float | None = None,
    ) -> dict[str, Any]:
        _, payload = self.request(
            "POST",
            self._session_path(session_id, "/compact"),
            payload={"id": message_id, "delivery": delivery},
            deadline_seconds=deadline_seconds,
        )
        return self.data_object(payload, endpoint="session.compact")

    def export_session(
        self, session_id: str, *, deadline_seconds: float | None = None
    ) -> dict[str, Any]:
        path = f"/api/experimental/session/{quote(session_id, safe='')}/export"
        # A unique private spool survives partial transfers and decoder failures.
        # stdlib JSON still materializes the complete document in memory.
        with tempfile.NamedTemporaryFile(dir=self.export_directory, prefix="export-", suffix=".json",
                                         delete=self.export_directory is None) as stream:
            status, headers, _ = self._request("GET", path, deadline_seconds=deadline_seconds,
                                               export_stream=stream)
            stream.flush()
            os.fsync(stream.fileno())
            self._check_status(status, path=path, allowed=(200,))
            if self.progress:
                self.progress(f"export transport complete {stream.tell()} bytes")
            stream.seek(0)
            payload = self._decode_body(status, headers, stream.read(), path=path)
        data = self.data_object(payload, endpoint="session.export")
        if (set(payload) != {"data"} or not isinstance(data.get("info"), dict)
                or data["info"].get("id") != session_id or not isinstance(data.get("messages"), list)
                or not all(isinstance(item, dict) for item in data["messages"])):
            raise ProtocolViolation("invalid native session export", code="RUNTIME_RESPONSE_MALFORMED",
                                    stage="runtime")
        return data

    def shell_activity(self, directory, session_id):
        """Only return sizes for running commands tagged with this session."""
        query = urlencode({"location[directory]": str(directory)})
        def fetch(suffix):
            _, payload = self.request("GET", "/api/shell" + suffix, deadline_seconds=min(self.deadline_seconds, 2))
            if (not isinstance(payload, dict) or set(payload) != {"location", "data"}
                    or payload["location"] != {"directory": str(directory)}):
                raise ValueError("unverified shell location")
            return payload["data"]

        shells = fetch("?" + query)
        if not isinstance(shells, list):
            raise ValueError("invalid shell list")
        for shell in shells:
            if shell["status"] == "running" and shell["metadata"].get("sessionID") == session_id:
                # A single bounded sample per notice, never display output.
                output = fetch(f"/{quote(shell['id'], safe='')}/output?{query}&cursor=0&limit=1")
                if (set(output) != {"output", "size", "cursor", "truncated"}
                        or type(output["size"]) is not int or type(output["cursor"]) is not int
                        or not isinstance(output["output"], str) or type(output["truncated"]) is not bool):
                    raise ValueError("invalid shell output")
                return output["size"]
        return None

    def running_jobs(self, session_id, *, deadline_seconds):
        query = urlencode({"sessionID": session_id, "descendants": "true", "status": "running"})
        _, payload = self.request("GET", "/api/experimental/job?" + query, deadline_seconds=deadline_seconds)
        jobs = self.data_list(payload, endpoint="job")
        if set(payload) != {"data"} or not all(isinstance(job, dict) for job in jobs):
            raise ProtocolViolation("invalid job inventory", code="RUNTIME_RESPONSE_MALFORMED", stage="runtime")
        return jobs

    def models(
        self, location: Path | str, *, deadline_seconds: float | None = None
    ) -> list[ModelInfo]:
        resolved = str(Path(location).expanduser().resolve(strict=False))
        query = urlencode({"location[directory]": resolved}, quote_via=quote)
        _, payload = self.request(
            "GET", f"/api/model?{query}", deadline_seconds=deadline_seconds
        )
        if not isinstance(payload, dict):
            raise ProtocolViolation(
                "native /api/model response is not an object",
                code="RUNTIME_MODEL_MALFORMED",
                stage="runtime",
            )
        location_payload = payload.get("location")
        if not isinstance(location_payload, dict) or Path(
            str(location_payload.get("directory", ""))
        ).resolve(strict=False) != Path(resolved):
            raise SecurityViolation(
                "native model inventory belongs to an unintended location",
                code="RUNTIME_LOCATION_MISMATCH",
                stage="runtime",
            )
        data = self.data_list(payload, endpoint="session.model")
        models: list[ModelInfo] = []
        for item in data:
            if not isinstance(item, dict):
                raise ProtocolViolation(
                    "native model entry is not an object",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            provider = item.get("providerID")
            identifier = item.get("id")
            variants = item.get("variants", [])
            enabled = item.get("enabled")
            if (
                not isinstance(provider, str)
                or not provider
                or not isinstance(identifier, str)
                or not identifier
            ):
                raise ProtocolViolation(
                    "native model identity is missing",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            if not isinstance(variants, list) or not all(
                isinstance(variant, dict)
                and isinstance(variant.get("id"), str)
                and variant["id"]
                for variant in variants
            ):
                raise ProtocolViolation(
                    "native model variants are malformed",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            if enabled is not None and not isinstance(enabled, bool):
                raise ProtocolViolation(
                    "native model enabled flag is invalid",
                    code="RUNTIME_MODEL_MALFORMED",
                    stage="runtime",
                )
            models.append(
                ModelInfo(
                    provider_id=provider,
                    model_id=identifier,
                    variants=tuple(variant["id"] for variant in variants),
                    enabled=enabled,
                )
            )
        return models

    def wait_for_model(
        self,
        location: Path | str,
        *,
        provider_id: str,
        model_id: str,
        variant: str,
        deadline_seconds: float,
        interrupted=None,
    ) -> ModelInfo:
        """Bounded readiness observation for the one required model only."""

        started = time.monotonic()
        last_error: BaseException | None = None
        while True:
            if interrupted and interrupted():
                raise Hold("stopped during model readiness", code="DIRECTED_INTERRUPTED", stage="runtime")
            remaining = deadline_seconds - (time.monotonic() - started)
            if remaining <= 0:
                raise Hold(
                    "approved native model did not settle before the deadline",
                    code="RUNTIME_MODEL_NOT_READY",
                    stage="runtime",
                    next_action=(
                        "verify the approved provider is configured and the native "
                        "profile exposes the required model and variant"
                    ),
                ) from last_error
            try:
                for model in self.models(location, deadline_seconds=min(remaining, 10.0)):
                    if (
                        model.provider_id == provider_id
                        and model.model_id == model_id
                        and variant in model.variants
                        and model.enabled is not False
                    ):
                        return model
            except Hold as exc:
                last_error = exc
            except ProtocolViolation as exc:
                last_error = exc
            time.sleep(min(0.2, max(0.0, remaining)))


class _TailBuffer:
    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._data = bytearray()
        self._lock = threading.Lock()

    def append(self, chunk: bytes) -> None:
        with self._lock:
            self._data.extend(chunk)
            if len(self._data) > self._limit:
                del self._data[: len(self._data) - self._limit]

    def text(self) -> str:
        with self._lock:
            return self._data.decode("utf-8", "replace")


class NativeProcess:
    """Exactly one controller-owned stdio native server process."""

    def __init__(
        self,
        popen: subprocess.Popen[bytes],
        *,
        endpoint: ReadyEndpoint,
        client: NativeHTTPClient,
        info: NativeInfo,
        observation: ProcessObservation,
        stdout_path: Path,
        stderr_path: Path,
        stdout_tail: _TailBuffer,
        stderr_tail: _TailBuffer,
        shutdown_seconds: float,
        threads: tuple[threading.Thread, ...],
        stdout_stream: Any,
        stderr_stream: Any,
    ) -> None:
        self.popen = popen
        self.endpoint = endpoint
        self.client = client
        self.info = info
        self.observation = observation
        self.stdout_path = stdout_path
        self.stderr_path = stderr_path
        self.stdout_tail = stdout_tail
        self.stderr_tail = stderr_tail
        self.shutdown_seconds = shutdown_seconds
        self._threads = threads
        self._stdout_stream = stdout_stream
        self._stderr_stream = stderr_stream
        self._closed = False

    @property
    def pid(self) -> int:
        return self.popen.pid

    @property
    def password(self) -> str:
        return self.client._password

    def __repr__(self) -> str:
        return (
            f"NativeProcess(pid={self.pid!r}, url={self.endpoint.url!r}, "
            "password=[REDACTED])"
        )

    @classmethod
    def start(
        cls,
        identity: ExecutableIdentity,
        *,
        environment: Mapping[str, str],
        work_directory: Path | str,
        log_directory: Path | str,
        limits: Limits,
    ) -> "NativeProcess":
        password = environment.get("OPENCODE_PASSWORD", "")
        if not password:
            raise SecurityViolation(
                "native child environment has no generated password",
                code="RUNTIME_AUTH_CONFIGURATION",
                stage="runtime",
            )
        work = Path(work_directory).expanduser().resolve(strict=True)
        logs = Path(log_directory).expanduser()
        if logs.exists() or logs.is_symlink():
            raise SecurityViolation(
                "fresh native log directory already exists",
                code="RUNTIME_ENVIRONMENT_EXISTS",
                stage="runtime",
            )
        logs.mkdir(mode=0o700, parents=False, exist_ok=False)
        stdout_path = logs / "native.stdout.log"
        stderr_path = logs / "native.stderr.log"
        argv = [
            str(identity.realpath),
            "--tls-ca-mode=bundled",
            "serve",
            "--stdio",
            "--hostname",
            LOOPBACK_HOST,
            "--port",
            "0",
        ]
        process: subprocess.Popen[bytes] | None = None
        stdout_tail = _TailBuffer(limits.log_tail_bytes)
        stderr_tail = _TailBuffer(limits.log_tail_bytes)
        ready = threading.Event()
        ready_line: list[bytes | None] = [None]
        threads: list[threading.Thread] = []
        stdout_stream = stdout_path.open("wb")
        stderr_stream = stderr_path.open("wb")

        def drain_stdout() -> None:
            try:
                while True:
                    line = process.stdout.readline(READY_LINE_LIMIT) if process else b""
                    if not line:
                        break
                    stdout_stream.write(line)
                    stdout_stream.flush()
                    stdout_tail.append(line)
                    if not ready.is_set():
                        if line.endswith(b"\n"):
                            ready_line[0] = line
                            ready.set()
                        else:
                            ready_line[0] = b""
                            ready.set()
            finally:
                ready.set()

        def drain_stderr() -> None:
            try:
                while True:
                    chunk = process.stderr.read(HTTP_READ_BLOCK) if process else b""
                    if not chunk:
                        break
                    stderr_stream.write(chunk)
                    stderr_stream.flush()
                    stderr_tail.append(chunk)
            finally:
                pass

        try:
            process = subprocess.Popen(
                argv,
                shell=False,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=work,
                env=dict(environment),
                start_new_session=True,
                close_fds=True,
            )
            stdout_thread = threading.Thread(
                target=drain_stdout, name="forksync-native-stdout", daemon=True
            )
            stderr_thread = threading.Thread(
                target=drain_stderr, name="forksync-native-stderr", daemon=True
            )
            stdout_thread.start()
            stderr_thread.start()
            threads = [stdout_thread, stderr_thread]
            if not ready.wait(limits.startup_seconds):
                raise Hold(
                    "native server did not publish a ready URL before the startup deadline",
                    code="RUNTIME_STARTUP_TIMEOUT",
                    stage="runtime",
                )
            raw_line = ready_line[0]
            if not raw_line or not raw_line.endswith(b"\n") or len(raw_line) > READY_LINE_LIMIT:
                raise ProtocolViolation(
                    "native ready line is missing or oversized",
                    code="RUNTIME_READY_URL_MISSING",
                    stage="runtime",
                )
            try:
                ready_payload = decode_json(raw_line.strip(), endpoint="ready")
            except ProtocolViolation:
                raise
            if not isinstance(ready_payload, dict) or set(ready_payload) != {"url"}:
                raise ProtocolViolation(
                    "native ready line must contain exactly one url field",
                    code="RUNTIME_READY_URL_MISSING",
                    stage="runtime",
                )
            endpoint = parse_ready_url(ready_payload["url"])
            client = NativeHTTPClient(
                password=password,
                port=endpoint.port,
                deadline_seconds=limits.request_seconds,
                max_response_bytes=limits.max_response_bytes,
            )
            client.export_directory = log_directory
            if process.poll() is not None:
                raise SecurityViolation(
                    "native process exited before its boundary was verified",
                    code="RUNTIME_PROCESS_EXITED",
                    stage="runtime",
                )
            info = client.info()
            status = client.unauthenticated_info_status()
            if status != 401:
                raise SecurityViolation(
                    "native server did not reject an unauthenticated request with 401",
                    code="RUNTIME_AUTH_BOUNDARY",
                    stage="runtime",
                )
            if info.pid != process.pid:
                raise SecurityViolation(
                    "native /api/info PID does not match the owned subprocess",
                    code="RUNTIME_PROCESS_IDENTITY_MISMATCH",
                    stage="runtime",
                )
            if info.version != identity.version:
                raise SecurityViolation(
                    "native /api/info version does not match the selected executable",
                    code="RUNTIME_IDENTITY_MISMATCH",
                    stage="runtime",
                )
            if endpoint.url not in info.urls:
                raise SecurityViolation(
                    "native /api/info does not report the ready URL",
                    code="RUNTIME_ENDPOINT_UNTRUSTED",
                    stage="runtime",
                )
            observation = observe_process(process.pid)
            verify_owned_process(
                process, observation, expected_executable=identity.realpath
            )
            verify_listener(process.pid, endpoint.port)
            return cls(
                process,
                endpoint=endpoint,
                client=client,
                info=info,
                observation=observation,
                stdout_path=stdout_path,
                stderr_path=stderr_path,
                stdout_tail=stdout_tail,
                stderr_tail=stderr_tail,
                shutdown_seconds=limits.shutdown_seconds,
                threads=tuple(threads),
                stdout_stream=stdout_stream,
                stderr_stream=stderr_stream,
            )
        except BaseException:
            if process is not None and process.poll() is None:
                _terminate_group(process, TERMINATION_GRACE_SECONDS)
            stdout_stream.close()
            stderr_stream.close()
            raise

    def verify_owned(self) -> ProcessObservation:
        current = verify_owned_process(
            self.popen,
            self.observation,
            expected_executable=self.observation.executable_realpath,
        )
        if self.info.pid != self.pid:
            raise SecurityViolation(
                "native info PID changed",
                code="RUNTIME_PROCESS_IDENTITY_MISMATCH",
                stage="runtime",
            )
        return current

    def close_stdin_and_wait(self) -> int:
        """Close the pipe that owns the server and require a clean exit."""

        if self._closed:
            return self.popen.returncode if self.popen.returncode is not None else -1
        self._closed = True
        if self.popen.stdin is not None:
            try:
                self.popen.stdin.close()
            except OSError:
                pass
        try:
            returncode = self.popen.wait(timeout=self.shutdown_seconds)
        except subprocess.TimeoutExpired as exc:
            _terminate_group(self.popen, TERMINATION_GRACE_SECONDS)
            self._close_streams()
            raise Hold(
                "native server did not exit after stdin close",
                code="RUNTIME_SHUTDOWN_TIMEOUT",
                stage="runtime",
            ) from exc
        for thread in self._threads:
            thread.join(timeout=2.0)
        self._close_streams()
        if returncode != 0:
            raise Hold(
                f"native server exited with status {returncode} after stdin close",
                code="RUNTIME_SHUTDOWN_FAILED",
                stage="runtime",
                next_action="inspect the bounded native stdout/stderr tails",
            )
        return returncode

    def terminate(self) -> dict[str, Any]:
        """Best-effort cleanup for a failed test or an unreconciled boundary.

        S1-F-04: the controller-visible result never carries the raw stdout or
        stderr tails.  Credential and authentication material must not enter
        ordinary results, diagnostic envelopes or review prompts, so only the
        PID, return code and the protected private log references are returned.
        The bounded tail buffers remain available internally for diagnosis.
        """

        if self.popen.poll() is None:
            _terminate_group(self.popen, TERMINATION_GRACE_SECONDS)
        for thread in self._threads:
            thread.join(timeout=2.0)
        self._close_streams()
        return {
            "pid": self.pid,
            "returncode": self.popen.returncode,
            "stdout_log": str(self.stdout_path),
            "stderr_log": str(self.stderr_path),
        }

    def _close_streams(self) -> None:
        for stream in (self._stdout_stream, self._stderr_stream):
            try:
                stream.close()
            except OSError:
                pass
        for stream in (self.popen.stdout, self.popen.stderr):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass

    def __enter__(self) -> "NativeProcess":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        if exc_type is None:
            self.close_stdin_and_wait()
        else:
            self.terminate()


def _terminate_group(process: subprocess.Popen[bytes], grace: float) -> None:
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except OSError:
        pass
    try:
        process.wait(timeout=grace)
        return
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except OSError:
        pass
    try:
        process.wait(timeout=TERMINATION_KILL_SECONDS)
    except subprocess.TimeoutExpired:
        pass
