"""Controlled private loopback launch with explicit environment and custody."""

from __future__ import annotations

import ctypes
import hashlib
import os
import pwd
import select
import shutil
import stat
import secrets
import signal
import socket
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Mapping

from ..errors import BlockedError, InvalidInputError, RecoverableError, SecurityFailure
from ..ids import validate_sha256
from ..state.repositories import Repositories, RuntimeInstallationRecord
from .registration import (
    DependencyClosure,
    inspect_dependency_closure,
    require_launchable,
)
from .identity import inspect_executable

SYSTEM_LIBPROC: Final[str] = "/usr/lib/libproc.dylib"
PROC_PIDTBSDINFO: Final[int] = 3
PROC_PIDPATHINFO_MAXSIZE: Final[int] = 4096
DEFAULT_DEADLINE_SECONDS: Final[float] = 30.0
TERMINATION_GRACE_SECONDS: Final[float] = 10.0
TERMINATION_KILL_SECONDS: Final[float] = 5.0
MINIMAL_PATH: Final[str] = "/usr/bin:/bin:/usr/sbin:/sbin"
MAX_CAPTURE_BYTES: Final[int] = 64 * 1024
STARTUP_SOURCE_CANDIDATES: Final[tuple[str, ...]] = (
    "/Library/Application Support/opencode",
    "/Library/Managed Preferences/{username}/ai.opencode.managed.plist",
    "/Library/Managed Preferences/ai.opencode.managed.plist",
)


class LaunchFailure(RecoverableError):
    default_code = "RUNTIME_LAUNCH_FAILED"
    default_stage = "runtime"


@dataclass(frozen=True)
class StartupSource:
    path: str
    state: str
    detail: str | None = None


@dataclass(frozen=True)
class IsolatedEnvironment:
    root: str
    directories: Mapping[str, str]
    values: Mapping[str, str]
    password: str = field(repr=False)

    def child_environment(self) -> dict[str, str]:
        environment = dict(self.values)
        environment["OPENCODE_SERVER_PASSWORD"] = self.password
        return environment

    def redacted(self) -> dict[str, Any]:
        return {
            "root": self.root,
            "directories": dict(self.directories),
            "values": {
                key: (
                    "[REDACTED]"
                    if any(
                        marker in key.upper()
                        for marker in (
                            "PASSWORD",
                            "SECRET",
                            "TOKEN",
                            "API_KEY",
                            "CREDENTIAL",
                        )
                    )
                    else value
                )
                for key, value in self.values.items()
            },
        }


@dataclass(frozen=True)
class ProcessObservation:
    pid: int
    owner_uid: int
    process_start: str
    executable_realpath: str
    bound_address: str
    alive: bool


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
        pid,
        PROC_PIDTBSDINFO,
        0,
        ctypes.byref(info),
        ctypes.sizeof(info),
    )
    if copied != ctypes.sizeof(info):
        return None
    start = f"{info.pbi_start_tvsec}.{info.pbi_start_tvusec:06d}"
    return info.pbi_pid, info.pbi_uid, start


def _pid_path(pid: int) -> str | None:
    try:
        library = ctypes.CDLL(SYSTEM_LIBPROC, use_errno=True)
    except OSError:
        return None
    buffer = ctypes.create_string_buffer(PROC_PIDPATHINFO_MAXSIZE)
    copied = library.proc_pidpath(pid, buffer, PROC_PIDPATHINFO_MAXSIZE)
    if copied <= 0:
        return None
    return buffer.value.decode("utf-8", "replace")


def _listening_addresses(pid: int) -> tuple[str, ...]:
    if not Path("/usr/sbin/lsof").exists():
        raise BlockedError(
            "trusted listening-address observation is unavailable",
            code="RUNTIME_LISTENER_OBSERVATION_UNAVAILABLE",
            stage="runtime",
        )
    try:
        completed = subprocess.run(
            [
                "/usr/sbin/lsof",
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
        raise BlockedError(
            f"listening-address observation failed: {exc}",
            code="RUNTIME_LISTENER_OBSERVATION_UNAVAILABLE",
            stage="runtime",
        ) from exc
    return tuple(
        line[1:].strip()
        for line in completed.stdout.splitlines()
        if line.startswith("n") and line[1:].strip()
    )


def verified_listener_address(pid: int, port: int) -> str:
    """Require exactly one literal IPv4 loopback listener on the owned port."""

    addresses = _listening_addresses(pid)
    on_port = [address for address in addresses if address.endswith(f":{port}")]
    expected = f"127.0.0.1:{port}"
    if on_port != [expected]:
        raise SecurityFailure(
            "owned process must expose exactly one literal IPv4 loopback "
            f"listener on port {port}; observed {list(on_port) or 'none'} "
            f"(all listeners: {list(addresses)})",
            code="RUNTIME_PROCESS_LISTENER_MISMATCH",
            stage="runtime",
        )
    return expected


def probe_interpreter_executable(interpreter: Path | str) -> str:
    """Establish the observed executable identity of a trusted test interpreter.

    This is only for deterministic script fixtures. The native-runtime lane
    never supplies an interpreter identity.
    """

    path = Path(interpreter).expanduser()
    if not path.is_absolute():
        raise SecurityFailure(
            "test interpreter path must be absolute",
            code="RUNTIME_PROCESS_EXECUTABLE_MISMATCH",
            stage="runtime",
        )
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise SecurityFailure(
            "test interpreter is unavailable",
            code="RUNTIME_PROCESS_EXECUTABLE_MISMATCH",
            stage="runtime",
        ) from exc
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise SecurityFailure(
            "test interpreter is not executable",
            code="RUNTIME_PROCESS_EXECUTABLE_MISMATCH",
            stage="runtime",
        )
    if resolved.stat().st_uid not in (0, os.getuid()):
        raise SecurityFailure(
            "test interpreter has an untrusted owner",
            code="RUNTIME_PROCESS_EXECUTABLE_MISMATCH",
            stage="runtime",
        )
    process = subprocess.Popen(
        [
            str(resolved),
            "-c",
            (
                "import time\n"
                "print('fixture-interpreter-ready', flush=True)\n"
                "time.sleep(1.0)\n"
            ),
        ],
        shell=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        # /usr/bin/python3 is a launcher that execs the framework binary. The
        # acknowledgement is emitted by the final interpreter, so the identity
        # observed afterwards cannot be the pre-exec launcher.
        ready, _, _ = select.select([process.stdout], [], [], 5.0)
        if not ready or process.stdout.readline() != b"fixture-interpreter-ready\n":
            raise SecurityFailure(
                "test interpreter did not acknowledge startup",
                code="RUNTIME_PROCESS_OBSERVATION_UNAVAILABLE",
                stage="runtime",
            )
        observed = _pid_path(process.pid)
        if observed is None:
            raise SecurityFailure(
                "test interpreter identity could not be observed",
                code="RUNTIME_PROCESS_OBSERVATION_UNAVAILABLE",
                stage="runtime",
            )
        return observed
    finally:
        process.stdout.close()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=3)


def observe_process(
    pid: int,
    *,
    port: int | None = None,
) -> ProcessObservation:
    info = _bsd_info(pid)
    if info is None:
        raise SecurityFailure(
            f"process identity cannot be observed for PID {pid}",
            code="RUNTIME_PROCESS_OBSERVATION_UNAVAILABLE",
            stage="runtime",
        )
    observed_pid, owner_uid, start = info
    try:
        os.kill(pid, 0)
    except OSError:
        raise SecurityFailure(
            f"process {pid} is not alive",
            code="RUNTIME_PROCESS_NOT_ALIVE",
            stage="runtime",
        ) from None
    executable = _pid_path(pid)
    if executable is None:
        raise SecurityFailure(
            f"process executable cannot be observed for PID {pid}",
            code="RUNTIME_PROCESS_OBSERVATION_UNAVAILABLE",
            stage="runtime",
        )
    address = "" if port is None else verified_listener_address(pid, port)
    return ProcessObservation(
        pid=observed_pid,
        owner_uid=owner_uid,
        process_start=start,
        executable_realpath=executable,
        bound_address=address,
        alive=True,
    )


def inspect_startup_sources(
    *,
    os_username: str | None = None,
    application_support: Path | str = Path("/Library/Application Support"),
    managed_preferences: Path | str = Path("/Library/Managed Preferences"),
) -> tuple[StartupSource, ...]:
    username = os_username or pwd.getpwuid(os.getuid()).pw_name
    roots = {
        "/Library/Application Support/opencode": Path(application_support) / "opencode",
        (
            f"/Library/Managed Preferences/{username}/"
            "ai.opencode.managed.plist"
        ): (
            Path(managed_preferences) / username / "ai.opencode.managed.plist"
        ),
        "/Library/Managed Preferences/ai.opencode.managed.plist": (
            Path(managed_preferences) / "ai.opencode.managed.plist"
        ),
    }
    observations: list[StartupSource] = []
    for label, path in roots.items():
        try:
            path.stat()
        except FileNotFoundError:
            observations.append(StartupSource(label, "absent"))
            continue
        except PermissionError as exc:
            observations.append(
                StartupSource(label, "unreadable", f"permission denied: {exc}")
            )
            continue
        except OSError as exc:
            observations.append(
                StartupSource(label, "unreadable", f"{type(exc).__name__}: {exc}")
            )
            continue
        if not os.access(path, os.R_OK):
            observations.append(
                StartupSource(label, "unreadable", "path is not readable")
            )
            continue
        observations.append(StartupSource(label, "present"))
    return tuple(observations)


def require_startup_isolation(
    sources: tuple[StartupSource, ...],
) -> None:
    blocked = [
        source for source in sources if source.state != "absent"
    ]
    if blocked:
        raise BlockedError(
            "unapproved system or managed runtime configuration is present: "
            + "; ".join(
                f"{source.path} ({source.state})" for source in blocked
            ),
            code="RUNTIME_STARTUP_SOURCE_UNVERIFIED",
            stage="runtime",
            next_action=(
                "establish the applicability and authority of every present or "
                "unreadable system configuration source before launch"
            ),
        )


def _verified_directory(path: Path, *, owner_uid: int) -> Path:
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise SecurityFailure(
            f"controller environment directory is missing: {path}",
            code="RUNTIME_ENVIRONMENT_UNAVAILABLE",
            stage="runtime",
        ) from exc
    if path.is_symlink() or resolved != path.absolute():
        raise SecurityFailure(
            f"controller environment directory is not canonical: {path}",
            code="RUNTIME_ENVIRONMENT_SYMLINK",
            stage="runtime",
        )
    value = resolved.stat()
    if value.st_uid != owner_uid:
        raise SecurityFailure(
            f"controller environment directory has a foreign owner: {path}",
            code="RUNTIME_OWNER_MISMATCH",
            stage="runtime",
        )
    if stat.S_IMODE(value.st_mode) & 0o077:
        raise SecurityFailure(
            f"controller environment directory is not private: {path}",
            code="RUNTIME_ENVIRONMENT_PERMISSIONS",
            stage="runtime",
        )
    return resolved


def _make_private_directory(path: Path) -> Path:
    if path.exists() or path.is_symlink():
        raise SecurityFailure(
            f"fresh controller environment already exists: {path}",
            code="RUNTIME_ENVIRONMENT_EXISTS",
            stage="runtime",
        )
    path.mkdir(mode=0o700, parents=True, exist_ok=False)
    os.chmod(path, 0o700)
    return path


def create_isolated_environment(
    root: Path | str,
    *,
    password: str | None = None,
    path: str = MINIMAL_PATH,
    extra_values: Mapping[str, str] | None = None,
) -> IsolatedEnvironment:
    """Create one fresh controller-owned startup environment.

    Existing directories are never adopted, chmodded, or reused. ``extra_values``
    is the explicit controller-owned allowlist for provider authentication or
    locale inputs; arbitrary process environment is never inherited.
    """

    root_path = Path(root).expanduser()
    if root_path.is_symlink():
        raise SecurityFailure(
            "controller environment root must not be a symbolic link",
            code="RUNTIME_ENVIRONMENT_SYMLINK",
            stage="runtime",
        )
    root_path.parent.mkdir(parents=True, exist_ok=True)
    _make_private_directory(root_path)
    try:
        directories = {
            "home": root_path / "home",
            "config": root_path / "config",
            "data": root_path / "data",
            "cache": root_path / "cache",
            "state": root_path / "state",
            "tmp": root_path / "tmp",
            "work": root_path / "work",
        }
        for directory in directories.values():
            _make_private_directory(directory)
        config_root = root_path / "config" / "opencode"
        _make_private_directory(config_root)
        generated = password or secrets.token_urlsafe(32)
        if not generated:
            raise InvalidInputError(
                "server password must be non-empty",
                code="RUNTIME_PASSWORD",
                stage="runtime",
            )
        values = {
            "HOME": str(directories["home"]),
            "XDG_CONFIG_HOME": str(directories["config"]),
            "XDG_DATA_HOME": str(directories["data"]),
            "XDG_CACHE_HOME": str(directories["cache"]),
            "XDG_STATE_HOME": str(directories["state"]),
            "TMPDIR": str(directories["tmp"]),
            "OPENCODE_CONFIG_DIR": str(config_root),
            "PATH": path,
            "TZ": "UTC",
            "LANG": "C.UTF-8",
            "OPENCODE_CONFIG_PROJECT_DISABLE": "1",
            "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
            "OPENCODE_DISABLE_MODELS_FETCH": "1",
            "OPENCODE_DISABLE_CLAUDE_CODE": "1",
        }
        if extra_values:
            for key, value in extra_values.items():
                if (
                    not isinstance(key, str)
                    or not key
                    or key != key.strip()
                    or "\x00" in key
                    or "\n" in key
                    or "\r" in key
                ):
                    raise InvalidInputError(
                        "extra environment key is invalid",
                        code="RUNTIME_ENVIRONMENT_KEY",
                        stage="runtime",
                    )
                if not isinstance(value, str) or "\x00" in value:
                    raise InvalidInputError(
                        f"extra environment value is invalid for {key}",
                        code="RUNTIME_ENVIRONMENT_VALUE",
                        stage="runtime",
                    )
                if key in values or key == "OPENCODE_SERVER_PASSWORD":
                    raise SecurityFailure(
                        f"extra environment cannot replace protected setting: {key}",
                        code="RUNTIME_ENVIRONMENT_OVERRIDE",
                        stage="runtime",
                    )
                values[key] = value
    except BaseException:
        shutil.rmtree(root_path, ignore_errors=True)
        raise
    return IsolatedEnvironment(
        root=str(root_path),
        directories={key: str(value) for key, value in directories.items()},
        values=values,
        password=generated,
    )


def verify_trusted_sources(
    trusted_sources: tuple[tuple[Path | str, str], ...] | list[tuple[Path | str, str]],
) -> tuple[tuple[str, str], ...]:
    observed: list[tuple[str, str]] = []
    for raw_path, expected_hash in trusted_sources:
        validate_sha256(expected_hash)
        path = Path(raw_path).expanduser()
        if path.is_symlink():
            raise SecurityFailure(
                f"trusted projection source is a symbolic link: {path}",
                code="RUNTIME_PROJECTION_UNTRUSTED",
                stage="runtime",
            )
        try:
            resolved = path.resolve(strict=True)
        except OSError as exc:
            raise SecurityFailure(
                f"trusted projection source is missing: {path}",
                code="RUNTIME_PROJECTION_MISSING",
                stage="runtime",
            ) from exc
        if not resolved.is_file():
            raise SecurityFailure(
                f"trusted projection source is not a regular file: {path}",
                code="RUNTIME_PROJECTION_UNTRUSTED",
                stage="runtime",
            )
        if resolved.stat().st_uid != os.getuid():
            raise SecurityFailure(
                f"trusted projection source has a foreign owner: {path}",
                code="RUNTIME_OWNER_MISMATCH",
                stage="runtime",
            )
        digest = _hash_file(resolved)
        if digest != expected_hash:
            raise SecurityFailure(
                f"trusted projection source changed: {path}",
                code="RUNTIME_PROJECTION_CHANGED",
                stage="runtime",
            )
        observed.append((str(resolved), digest))
    return tuple(observed)


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_isolated_environment(
    environment: IsolatedEnvironment,
    *,
    trusted_sources: tuple[tuple[Path | str, str], ...] | list[tuple[Path | str, str]],
    allow_work_entries: bool = True,
    allow_home_entries: bool = False,
) -> None:
    root = _verified_directory(Path(environment.root), owner_uid=os.getuid())
    directories = {
        name: _verified_directory(Path(path), owner_uid=os.getuid())
        for name, path in environment.directories.items()
    }
    home_entries = list(directories["home"].iterdir())
    if home_entries and not allow_home_entries:
        stray = home_entries[0]
        raise SecurityFailure(
            f"isolated HOME contains unapproved material: {stray}",
            code="RUNTIME_STARTUP_SOURCE_UNVERIFIED",
            stage="runtime",
        )
    observed_sources = verify_trusted_sources(trusted_sources)
    allowed = {Path(path).resolve() for path, _ in observed_sources}
    config_root = directories["config"]
    for path in config_root.rglob("*"):
        if path.is_symlink():
            raise SecurityFailure(
                f"isolated configuration contains a symbolic link: {path}",
                code="RUNTIME_PROJECTION_UNTRUSTED",
                stage="runtime",
            )
        if path.is_dir():
            continue
        if not path.is_file():
            raise SecurityFailure(
                f"isolated configuration contains a non-regular entry: {path}",
                code="RUNTIME_PROJECTION_UNTRUSTED",
                stage="runtime",
            )
        resolved = path.resolve()
        if resolved not in allowed:
            raise SecurityFailure(
                f"isolated configuration contains an unapproved file: {path}",
                code="RUNTIME_CONFIG_SOURCE_UNTRUSTED",
                stage="runtime",
            )
        if stat.S_IMODE(resolved.stat().st_mode) & 0o111:
            raise SecurityFailure(
                f"isolated configuration contains an executable file: {path}",
                code="RUNTIME_CONFIG_SOURCE_UNTRUSTED",
                stage="runtime",
            )
    for source in allowed:
        if not source.is_relative_to(config_root):
            raise SecurityFailure(
                f"trusted projection source is outside OPENCODE_CONFIG_DIR: {source}",
                code="RUNTIME_PROJECTION_UNTRUSTED",
                stage="runtime",
            )
    work = directories["work"]
    for path in work.iterdir():
        if path.is_symlink():
            raise SecurityFailure(
                f"isolated work directory contains a symbolic link: {path}",
                code="RUNTIME_ENVIRONMENT_SYMLINK",
                stage="runtime",
            )
        if not allow_work_entries:
            raise SecurityFailure(
                f"isolated work directory is not empty: {path}",
                code="RUNTIME_ENVIRONMENT_UNTRUSTED",
                stage="runtime",
            )
        if path.is_file() and stat.S_IMODE(path.stat().st_mode) & 0o111:
            raise SecurityFailure(
                f"isolated work directory contains an executable file: {path}",
                code="RUNTIME_ENVIRONMENT_UNTRUSTED",
                stage="runtime",
            )


def reserve_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _wait_for_listener(
    process: subprocess.Popen[bytes],
    *,
    port: int,
    deadline: float,
) -> None:
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise LaunchFailure(
                f"runtime exited before listening (status {process.returncode})",
                code="RUNTIME_EXIT_BEFORE_LISTEN",
                stage="runtime",
            )
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.settimeout(0.25)
            try:
                probe.connect(("127.0.0.1", port))
                return
            except OSError:
                pass
        time.sleep(0.05)
    raise LaunchFailure(
        "runtime did not listen on loopback within the bounded deadline",
        code="RUNTIME_DEADLINE_EXCEEDED",
        stage="runtime",
    )


def _capture_tail(path: Path) -> str:
    try:
        data = path.read_bytes()
    except OSError:
        return ""
    return data[-MAX_CAPTURE_BYTES:].decode("utf-8", "replace")


class RuntimeProcess:
    """Handle for exactly one controller-owned process group."""

    def __init__(
        self,
        popen: subprocess.Popen[bytes],
        *,
        environment: IsolatedEnvironment,
        port: int,
        observation: ProcessObservation,
        stdout_path: Path,
        stderr_path: Path,
        closure: DependencyClosure,
        executable: Path,
    ) -> None:
        self.popen = popen
        self.environment = environment
        self.port = port
        self.observation = observation
        self.stdout_path = stdout_path
        self.stderr_path = stderr_path
        self.closure = closure
        self.executable = executable
        self.cleanup_result: dict[str, Any] | None = None

    @property
    def pid(self) -> int:
        return self.popen.pid

    def alive(self) -> bool:
        return self.popen.poll() is None

    def _group_alive(self) -> bool:
        try:
            os.killpg(self.pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True

    def terminate(self) -> dict[str, Any]:
        if self.cleanup_result is not None:
            return self.cleanup_result
        leader_running = self.popen.poll() is None
        if leader_running:
            try:
                current = observe_process(self.pid)
            except SecurityFailure:
                self.cleanup_result = {
                    "status": "cleanup_blocker",
                    "reason": (
                        "process identity is unavailable while the owned leader "
                        "is still running; not terminated"
                    ),
                    "pid": self.pid,
                }
                return self.cleanup_result
            if (
                current.process_start != self.observation.process_start
                or current.executable_realpath
                != self.observation.executable_realpath
            ):
                self.cleanup_result = {
                    "status": "cleanup_blocker",
                    "reason": "process identity changed; not terminated",
                    "pid": self.pid,
                }
                return self.cleanup_result
            try:
                os.killpg(self.pid, signal.SIGTERM)
            except ProcessLookupError:
                leader_running = False
            except OSError as exc:
                self.cleanup_result = {
                    "status": "cleanup_blocker",
                    "reason": f"SIGTERM failed: {exc}",
                    "pid": self.pid,
                }
                return self.cleanup_result
            try:
                self.popen.wait(timeout=TERMINATION_GRACE_SECONDS)
            except subprocess.TimeoutExpired:
                try:
                    current = observe_process(self.pid)
                except SecurityFailure:
                    self.cleanup_result = {
                        "status": "cleanup_blocker",
                        "reason": (
                            "process identity is unavailable before SIGKILL; "
                            "not terminated"
                        ),
                        "pid": self.pid,
                    }
                    return self.cleanup_result
                if (
                    current.process_start != self.observation.process_start
                    or current.executable_realpath
                    != self.observation.executable_realpath
                ):
                    self.cleanup_result = {
                        "status": "cleanup_blocker",
                        "reason": "process identity changed before SIGKILL",
                        "pid": self.pid,
                    }
                    return self.cleanup_result
                try:
                    os.killpg(self.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    self.popen.wait(timeout=TERMINATION_KILL_SECONDS)
                except subprocess.TimeoutExpired:
                    self.cleanup_result = {
                        "status": "cleanup_blocker",
                        "reason": "owned process survived SIGKILL",
                        "pid": self.pid,
                    }
                    return self.cleanup_result
        else:
            self.popen.wait()

        if self._group_alive():
            self.cleanup_result = {
                "status": "cleanup_blocker",
                "reason": (
                    "owned process group remains active after leader termination"
                ),
                "pid": self.pid,
            }
            return self.cleanup_result
        self.cleanup_result = {
            "status": "terminated",
            "pid": self.pid,
            "returncode": self.popen.returncode,
        }
        return self.cleanup_result


def _outside_maintained(path: Path, maintained_roots: tuple[Path, ...]) -> None:
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise SecurityFailure(
            f"runtime path cannot be resolved: {path}",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        ) from exc
    for maintained in maintained_roots:
        try:
            root = maintained.resolve(strict=True)
        except OSError as exc:
            raise SecurityFailure(
                f"maintained root cannot be resolved: {maintained}",
                code="RUNTIME_IDENTITY_UNAVAILABLE",
                stage="runtime",
            ) from exc
        if path.is_relative_to(maintained) or resolved.is_relative_to(root):
            raise SecurityFailure(
                "runtime path is inside a maintained repository",
                code="RUNTIME_PATH_UNTRUSTED",
                stage="runtime",
            )


def verify_launch_authority(
    registration: RuntimeInstallationRecord,
    *,
    executable: Path | str,
    repositories: Repositories,
    maintained_roots: list[Path | str] | tuple[Path | str, ...],
) -> tuple[RuntimeInstallationRecord, DependencyClosure]:
    """Re-establish durable registration and filesystem authority."""

    roots = tuple(Path(root).expanduser() for root in maintained_roots)
    if not roots:
        raise InvalidInputError(
            "at least one maintained root is required",
            code="RUNTIME_MAINTAINED_ROOTS",
            stage="runtime",
        )
    durable = repositories.get_runtime_installation(registration.runtime_id)
    for field in (
        "runtime_id",
        "installation_path",
        "realpath",
        "sha256",
        "version",
        "status",
        "registered_at",
        "dependency_closure_hash",
        "source",
        "owner_uid",
    ):
        if getattr(durable, field) != getattr(registration, field):
            raise SecurityFailure(
                f"runtime registration snapshot is stale for field {field}",
                code="RUNTIME_REGISTRATION_STALE",
                stage="runtime",
            )
    if durable.status != "approved":
        raise SecurityFailure(
            f"runtime registration is not approved: {durable.status}",
            code="RUNTIME_REGISTRATION_UNAPPROVED",
            stage="runtime",
        )
    if (
        durable.source is None
        or durable.owner_uid is None
        or durable.dependency_closure_hash is None
    ):
        raise SecurityFailure(
            "runtime registration lacks approved provenance",
            code="RUNTIME_LEGACY_IDENTITY_UNVERIFIED",
            stage="runtime",
        )
    executable_path = Path(executable).expanduser()
    identity = inspect_executable(
        executable_path,
        maintained_roots=roots,
        expected_sha256=durable.sha256,
    )
    if identity.realpath != durable.realpath:
        raise SecurityFailure(
            "executable realpath does not match the durable registration",
            code="RUNTIME_TARGET_REPLACED",
            stage="runtime",
        )
    installation_root = Path(durable.installation_path).expanduser()
    _outside_maintained(installation_root, roots)
    try:
        executable_real = Path(identity.realpath).resolve(strict=True)
        installation_real = installation_root.resolve(strict=True)
    except OSError as exc:
        raise SecurityFailure(
            "runtime installation path cannot be resolved",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        ) from exc
    if not executable_real.is_relative_to(installation_real):
        raise SecurityFailure(
            "registered executable is outside its installation root",
            code="RUNTIME_CLOSURE_PATH",
            stage="runtime",
        )
    if installation_real.stat().st_uid != durable.owner_uid:
        raise SecurityFailure(
            "runtime installation owner UID does not match the registration",
            code="RUNTIME_OWNER_MISMATCH",
            stage="runtime",
        )
    closure = inspect_dependency_closure(
        executable_real, maintained_roots=roots
    )
    if closure.closure_hash != durable.dependency_closure_hash:
        raise SecurityFailure(
            "runtime dependency closure does not match the registration",
            code="RUNTIME_CLOSURE_CHANGED",
            stage="runtime",
        )
    require_launchable(
        durable,
        executable=executable_real,
        closure=closure,
        owner_uid=durable.owner_uid,
    )
    return durable, closure


def _process_executable_matches(
    observed: str,
    *,
    expected_realpath: str,
    closure: DependencyClosure,
    expected_process_executable: str | None,
) -> None:
    if observed == expected_realpath:
        return
    if expected_process_executable is not None and closure.format == "script":
        expected = str(Path(expected_process_executable).expanduser())
        if not Path(expected).is_absolute():
            raise SecurityFailure(
                "synthetic interpreter identity must be absolute",
                code="RUNTIME_PROCESS_EXECUTABLE_MISMATCH",
                stage="runtime",
            )
        try:
            resolved = str(Path(expected).resolve(strict=True))
        except OSError as exc:
            raise SecurityFailure(
                "synthetic interpreter identity is unavailable",
                code="RUNTIME_PROCESS_EXECUTABLE_MISMATCH",
                stage="runtime",
            ) from exc
        if observed == resolved:
            return
    raise SecurityFailure(
        "observed process executable does not match the authorized installation",
        code="RUNTIME_PROCESS_EXECUTABLE_MISMATCH",
        stage="runtime",
    )


def _verify_state_root(
    state_root: Path | str,
    maintained_roots: tuple[Path, ...],
) -> Path:
    root = Path(state_root).expanduser()
    try:
        resolved_root = root.resolve(strict=True)
    except OSError as exc:
        raise SecurityFailure(
            f"runtime state root is unavailable: {root}",
            code="RUNTIME_ENVIRONMENT_UNAVAILABLE",
            stage="runtime",
        ) from exc
    for maintained in maintained_roots:
        try:
            maintained_path = maintained.resolve(strict=True)
        except OSError as exc:
            raise SecurityFailure(
                f"maintained root cannot be resolved: {maintained}",
                code="RUNTIME_IDENTITY_UNAVAILABLE",
                stage="runtime",
            ) from exc
        if resolved_root.is_relative_to(maintained_path):
            raise SecurityFailure(
                "runtime state root is inside a maintained repository",
                code="RUNTIME_PATH_UNTRUSTED",
                stage="runtime",
            )
    return resolved_root


def launch_runtime(
    registration: RuntimeInstallationRecord,
    *,
    executable: Path | str,
    repositories: Repositories,
    environment: IsolatedEnvironment,
    state_root: Path | str,
    maintained_roots: list[Path | str] | tuple[Path | str, ...],
    trusted_sources: tuple[tuple[Path | str, str], ...]
    | list[tuple[Path | str, str]] = (),
    deadline_seconds: float = DEFAULT_DEADLINE_SECONDS,
    port: int | None = None,
    os_username: str | None = None,
    application_support: Path | str = Path("/Library/Application Support"),
    managed_preferences: Path | str = Path("/Library/Managed Preferences"),
    expected_process_executable: str | None = None,
    allow_work_entries: bool = True,
) -> RuntimeProcess:
    """Launch one registered installation and verify actual ownership."""

    roots = tuple(Path(root).expanduser() for root in maintained_roots)
    _verify_state_root(state_root, roots)
    durable, closure = verify_launch_authority(
        registration,
        executable=executable,
        repositories=repositories,
        maintained_roots=roots,
    )
    require_startup_isolation(
        inspect_startup_sources(
            os_username=os_username,
            application_support=application_support,
            managed_preferences=managed_preferences,
        )
    )
    verify_isolated_environment(
        environment,
        trusted_sources=trusted_sources,
        allow_work_entries=allow_work_entries,
    )
    selected_port = reserve_loopback_port() if port is None else port
    if type(selected_port) is not int or not (1 <= selected_port <= 65535):
        raise InvalidInputError(
            "runtime port is invalid",
            code="RUNTIME_PORT",
            stage="runtime",
        )
    logs = Path(environment.root) / "launch-logs"
    if logs.exists():
        raise SecurityFailure(
            "fresh launch log directory already exists",
            code="RUNTIME_ENVIRONMENT_EXISTS",
            stage="runtime",
        )
    _make_private_directory(logs)
    stdout_path = logs / "runtime.stdout.log"
    stderr_path = logs / "runtime.stderr.log"
    argv = [
        durable.realpath,
        "--tls-ca-mode=bundled",
        "serve",
        "--hostname",
        "127.0.0.1",
        "--port",
        str(selected_port),
    ]
    deadline = time.monotonic() + float(deadline_seconds)
    process: subprocess.Popen[bytes] | None = None
    try:
        with stdout_path.open("wb") as stdout, stderr_path.open("wb") as stderr:
            process = subprocess.Popen(
                argv,
                shell=False,
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=stderr,
                cwd=environment.directories["work"],
                env=environment.child_environment(),
                start_new_session=True,
                close_fds=True,
            )
        _wait_for_listener(process, port=selected_port, deadline=deadline)
        observation = observe_process(process.pid, port=selected_port)
        if observation.owner_uid != durable.owner_uid:
            raise SecurityFailure(
                "launched process owner UID does not match the registration",
                code="RUNTIME_PROCESS_OWNER_MISMATCH",
                stage="runtime",
            )
        _process_executable_matches(
            observation.executable_realpath,
            expected_realpath=durable.realpath,
            closure=closure,
            expected_process_executable=expected_process_executable,
        )
        if observation.bound_address != f"127.0.0.1:{selected_port}":
            raise SecurityFailure(
                "owned process is not listening on the exact loopback endpoint",
                code="RUNTIME_PROCESS_LISTENER_MISMATCH",
                stage="runtime",
            )
        return RuntimeProcess(
            process,
            environment=environment,
            port=selected_port,
            observation=observation,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
            closure=closure,
            executable=Path(durable.realpath),
        )
    except BaseException:
        if process is not None and process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except OSError:
                pass
            try:
                process.wait(timeout=TERMINATION_GRACE_SECONDS)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except OSError:
                    pass
                try:
                    process.wait(timeout=TERMINATION_KILL_SECONDS)
                except subprocess.TimeoutExpired:
                    pass
        raise


def observe_version_output(
    registration: RuntimeInstallationRecord,
    *,
    executable: Path | str,
    repositories: Repositories,
    environment: IsolatedEnvironment,
    maintained_roots: list[Path | str] | tuple[Path | str, ...],
    trusted_sources: tuple[tuple[Path | str, str], ...]
    | list[tuple[Path | str, str]] = (),
    deadline_seconds: float = 15.0,
) -> dict[str, Any]:
    """Run the approved executable's version command under the same authority."""

    durable, closure = verify_launch_authority(
        registration,
        executable=executable,
        repositories=repositories,
        maintained_roots=maintained_roots,
    )
    require_startup_isolation(inspect_startup_sources())
    verify_isolated_environment(
        environment,
        trusted_sources=trusted_sources,
        allow_work_entries=True,
    )
    argv = [durable.realpath, "--version"]
    try:
        completed = subprocess.run(
            argv,
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment.child_environment(),
            cwd=environment.directories["work"],
            timeout=deadline_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise LaunchFailure(
            "runtime version command exceeded its bounded deadline",
            code="RUNTIME_VERSION_TIMEOUT",
            stage="runtime",
        ) from exc
    except OSError as exc:
        raise LaunchFailure(
            f"runtime version command could not start: {exc}",
            code="RUNTIME_VERSION_UNAVAILABLE",
            stage="runtime",
        ) from exc
    return {
        "argv": argv,
        "returncode": completed.returncode,
        "stdout": completed.stdout[:MAX_CAPTURE_BYTES].decode("utf-8", "replace").strip(),
        "stderr": completed.stderr[:MAX_CAPTURE_BYTES].decode("utf-8", "replace").strip(),
        "executable_sha256": durable.sha256,
        "dependency_closure_hash": closure.closure_hash,
    }
