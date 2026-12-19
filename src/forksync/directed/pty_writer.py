"""Observe the owned OpenCode protocol-9 shell daemon, not just its PID.

A detached opencode-pty is a normal server-owned service. Its pipe and PTY
inventories, OS family and registration must all agree before it is idle.
Only owner shutdown closes this service; active/unknown children stay HOLD.
"""
import hashlib
import os
from pathlib import Path
import re
import socket
import stat
import struct
import time

from ..outcomes import Hold
from ..runtime.native import observe_process, observe_process_family
from .state import canonical, hold, unique_json


class PTYBusy(Hold):
    """A verified helper still has work; distinct from invalid PTY evidence."""

    def __init__(self, message):
        super().__init__(message, code="DIRECTED_WRITER_ACTIVE", stage="directed")


def require(condition, message):
    if not condition:
        hold("DIRECTED_WRITER_ACTIVE", message)


def request(registration, value):
    # Native protocol 9: a u32 big-endian length and one authenticated JSON frame.
    payload = canonical({"token": registration["token"], "request": value}).encode()
    deadline = time.monotonic() + 5
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as peer:
        peer.settimeout(5)
        peer.connect(registration["socket"])
        peer.sendall(struct.pack(">I", len(payload)) + payload)

        def read(size):
            data = bytearray()
            while len(data) < size:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("native PTY observation deadline")
                peer.settimeout(remaining)
                part = peer.recv(size - len(data))
                if not part:
                    raise ValueError("incomplete native PTY reply")
                data.extend(part)
            return bytes(data)

        size = struct.unpack(">I", read(4))[0]
        require(0 < size <= 8 * 1024 * 1024, "invalid native PTY frame length")
        result = unique_json(read(size))
        require(isinstance(result, dict), "invalid native PTY reply")
        return result


def idle_inventory(registration):
    ping = request(registration, {"op": "ping"})
    require(ping.get("type") == "pong" and all(
        ping.get(key) == registration[key] for key in ("pid", "instance_id", "protocol")),
        "native PTY registration does not identify the live daemon")
    counts = {}
    busy = False
    for mode in ("pipe", "pty"):
        reply = request(registration, {"op": "list", "mode": mode})
        processes = reply.get("processes")
        require(reply.get("type") == "processes" and isinstance(processes, list),
                f"native {mode} inventory is unavailable")
        for process in processes:
            require(isinstance(process, dict) and process.get("mode") == mode
                    and type(process.get("id")) is int
                    and isinstance(process.get("lifecycle"), dict),
                    f"native {mode} has an unverified process")
            status = process["lifecycle"].get("status")
            if status == "running":
                busy = True
            else:
                require(status == "exited" and type(process.get("exited_at")) is int,
                        f"native {mode} has an unverified process")
        counts[mode] = len(processes)
    if busy:
        raise PTYBusy("the verified native PTY has a running command")
    return counts


def private_file(path, mode, uid):
    info = path.lstat()
    require(path.resolve() == path and mode(info.st_mode) and info.st_uid == uid,
            "unverified native PTY file identity")
    return info


def socket_directory(uid):
    return Path(f"/tmp/opencode-pty-{uid}").resolve()


def observe_idle_child(record, observed, profile, lsof_fields, *, close_idle=False):
    """Return verified PTY counts, or None for a command that must exit."""
    parent = record["pid"]
    child = observed.pid
    uid = record["owner_uid"]
    require(uid == os.getuid() == observed.owner_uid and profile["database"] == record["database"],
            "native PTY owner/profile differs from the verified runtime")
    executable = Path(observed.executable_realpath)
    cache = Path(profile["xdg_cache_home"]) / "opencode/bin/opencode-pty"
    if not executable.is_relative_to(cache):
        # Ordinary runtime children can still be finishing at a writer gate.
        # Never query their sockets or send them a PTY shutdown request.
        return None
    relative = executable.relative_to(cache)
    require(len(relative.parts) == 2
            and relative.name == "opencode-pty"
            and re.fullmatch(r"[0-9A-Za-z._+-]+-[0-9a-f]{16}", relative.parts[0]),
            "unexpected native runtime child executable")
    private_file(executable, stat.S_ISREG, uid)
    with executable.open("rb") as f:
        checksum = hashlib.file_digest(f, "sha256").hexdigest()
    require(checksum.startswith(relative.parts[0][-16:]), "native PTY cache digest differs")

    fields = lsof_fields("-a", "-p", str(child), "-Fn")
    require(fields and fields[0] == f"p{child}".encode()
            and not any(field.startswith(b"p") for field in fields[1:]),
            "native PTY open files could not be attributed")
    paths = {Path(os.fsdecode(field[1:])) for field in fields if field.startswith(b"n/")}
    state_root = Path(profile["xdg_state_home"]) / "opencode/pty"
    locks = [path for path in paths if path.name == "service.lock" and path.parent.parent == state_root]
    require(len(locks) == 1, "native PTY has no unique selected-profile service lock")
    lock = locks[0]
    private_file(lock, stat.S_ISREG, uid)
    directory = lock.parent
    info = private_file(directory, stat.S_ISDIR, uid)
    require(info.st_mode & 0o077 == 0, "native PTY directory is not private")
    registration_path = directory / "service.json"
    info = private_file(registration_path, stat.S_ISREG, uid)
    require(info.st_mode & 0o077 == 0, "native PTY registration is not private")
    registration_bytes = registration_path.read_bytes()
    registration = unique_json(registration_bytes)
    require(isinstance(registration, dict) and registration.get("pid") == child
            and registration.get("protocol") == 9
            and all(isinstance(registration.get(key), str) and registration[key]
                    for key in ("token", "instance_id", "socket")),
            "unsupported or unverified native PTY registration")
    endpoint = Path(registration["socket"])
    require(endpoint in paths and endpoint.is_absolute() and ".." not in endpoint.parts
            and endpoint.parent.resolve() == socket_directory(uid),
            "native PTY socket is not held by the observed child")
    info = endpoint.lstat()
    require(stat.S_ISSOCK(info.st_mode) and info.st_uid == uid and not endpoint.is_symlink(),
            "native PTY socket identity differs")

    def verify_family():
        current = observe_process(parent)
        require(current.owner_uid == uid and current.process_start == record["process_start"]
                and observe_process(child) == observed
                and observe_process_family(parent) == ({parent}, {child})
                and registration_path.read_bytes() == registration_bytes,
                "native PTY identity or process family changed")
        members, children = observe_process_family(child)
        require(child in members, "native PTY is absent from its process group")
        if members != {child} or children:
            raise PTYBusy("the verified native PTY has live descendants")

    verify_family()
    counts = idle_inventory(registration)
    verify_family()
    if close_idle:
        # Called only at the existing owned-runtime shutdown boundary. Do not
        # terminate an active terminal, an unknown child, or a foreign daemon.
        require(request(registration, {"op": "shutdown"}).get("type") == "ok",
                "native PTY shutdown acknowledgement is missing")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                os.killpg(child, 0)  # observation only, never a signal to stop it
            except ProcessLookupError:
                if (not registration_path.exists()
                        and observe_process_family(parent) == ({parent}, set())):
                    return counts
            time.sleep(0.1)
        hold("DIRECTED_RUNTIME_SHUTDOWN_UNKNOWN", "native PTY shutdown is not verified")
    return counts
