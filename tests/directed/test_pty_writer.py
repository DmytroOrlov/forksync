import json
import socket
import struct
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from forksync.directed import pty_writer as pty
from forksync.outcomes import Hold


class PtyWriterTests(unittest.TestCase):
    def test_native_inventory_checks_pipe_and_pty_and_refuses_live_or_unknown(self):
        registration = {"pid": 42, "instance_id": "fixture", "protocol": 9, "token": "not-a-real-token"}
        ping = {"type": "pong", **{key: registration[key] for key in ("pid", "instance_id", "protocol")}}
        exited = {"mode": "pipe", "id": 1, "lifecycle": {"status": "exited"}, "exited_at": 10}
        for mode in ("idle", "pipe", "pty", "bad-ping", "bad-inventory", "unknown"):
            with self.subTest(mode=mode):
                def respond(reg, req):
                    if req["op"] == "ping":
                        return dict(ping, pid=999) if mode == "bad-ping" else ping
                    self.assertEqual(req["op"], "list")
                    kind = req["mode"]
                    if kind == mode:
                        return {"type": "processes", "processes": [dict(exited, mode=kind, lifecycle={"status": "running"})]}
                    if mode == "bad-inventory":
                        return {"type": "error"}
                    if mode == "unknown":
                        return {"type": "processes", "processes": [dict(exited, mode=kind, lifecycle={"status": "failed"})]}
                    return {"type": "processes", "processes": [exited] if kind == "pipe" else []}
                with patch.object(pty, "request", side_effect=respond) as call:
                    if mode == "idle":
                        self.assertEqual(pty.idle_inventory(registration), {"pipe": 1, "pty": 0})
                        self.assertEqual([c.args[1] for c in call.call_args_list], [
                            {"op": "ping"}, {"op": "list", "mode": "pipe"}, {"op": "list", "mode": "pty"}])
                    else:
                        with self.assertRaises(pty.PTYBusy if mode in ("pipe", "pty") else Hold) as failure:
                            pty.idle_inventory(registration)
                        self.assertEqual(isinstance(failure.exception, pty.PTYBusy), mode in ("pipe", "pty"))
                    self.assertNotIn({"op": "shutdown"}, [c.args[1] for c in call.call_args_list])

    def test_actual_unix_socket_native_frame_and_truncated_reply(self):
        # Exercise the wire framing on a real local socket, not on a provider.
        for truncated in (False, True):
            with self.subTest(truncated=truncated), tempfile.TemporaryDirectory(dir="/tmp") as root:
                path = str(Path(root) / "pty.sock")
                received = []
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
                    listener.bind(path)
                    listener.listen()
                    listener.settimeout(5)
                    def serve():
                        with listener.accept()[0] as conn, conn.makefile("rb") as stream:
                            size = struct.unpack(">I", stream.read(4))[0]
                            received.append(json.loads(stream.read(size)))
                            payload = b'{"type":"ok"}'
                            conn.sendall(struct.pack(">I", len(payload) + int(truncated)) + payload)
                    worker = threading.Thread(target=serve)
                    worker.start()
                    try:
                        registration = {"socket": path, "token": "fixture"}
                        if truncated:
                            with self.assertRaises(ValueError):
                                pty.request(registration, {"op": "ping"})
                        else:
                            self.assertEqual(pty.request(registration, {"op": "ping"}), {"type": "ok"})
                    finally:
                        worker.join(6)
                    self.assertFalse(worker.is_alive())
                    self.assertEqual(received, [{"token": "fixture", "request": {"op": "ping"}}])

    def test_exact_owned_daemon_only_is_idle_and_shutdown_reconciles_its_group(self):
        import hashlib
        import os
        from types import SimpleNamespace

        for scenario in ("idle", "close", "active", "descendant", "wrong-binary", "unknown-ping"):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory(dir="/tmp") as root:
                root = Path(root).resolve()
                uid = os.getuid()
                content = b"fixture native binary"
                checksum = hashlib.sha256(content).hexdigest()
                executable = root / "cache/opencode/bin/opencode-pty" / ("0.6.0-" + checksum[:16]) / "opencode-pty"
                executable.parent.mkdir(parents=True)
                executable.write_bytes(content + (b"drift" if scenario == "wrong-binary" else b""))
                directory = root / "state/opencode/pty/fixture"
                directory.mkdir(parents=True, mode=0o700)
                lock = directory / "service.lock"
                lock.touch()
                registration_path = directory / "service.json"
                endpoint = root / "socket.sock"
                profile = {"database": str(root / "db"), "xdg_cache_home": str(root / "cache"), "xdg_state_home": str(root / "state")}
                record = {"pid": 100, "owner_uid": uid, "process_start": "start", "database": profile["database"]}
                registration = {"pid": 200, "protocol": 9, "instance_id": "fixture", "socket": str(endpoint), "token": "synthetic"}
                registration_path.write_text(json.dumps(registration))
                registration_path.chmod(0o600)
                parent = SimpleNamespace(owner_uid=uid, process_start="start")
                child = SimpleNamespace(pid=200, owner_uid=uid, process_start="child-start", executable_realpath=executable)
                closed = False
                def family(pid):
                    if pid == 100:
                        return ({100}, set() if closed else {200})
                    return ({200, 300}, {300}) if scenario == "descendant" else ({200}, set())
                def response(reg, req):
                    nonlocal closed
                    if req["op"] == "ping":
                        return {"type": "pong", "pid": 201 if scenario == "unknown-ping" else 200, "instance_id": "fixture", "protocol": 9}
                    if req["op"] == "list":
                        if scenario == "active" and req["mode"] == "pipe":
                            return {"type": "processes", "processes": [{"mode": "pipe", "id": 9, "lifecycle": {"status": "running"}}]}
                        return {"type": "processes", "processes": []}
                    self.assertEqual(req, {"op": "shutdown"})
                    closed = True
                    registration_path.unlink()
                    return {"type": "ok"}
                fields = [b"p200", b"f5", b"n" + os.fsencode(lock), b"f6", b"n" + os.fsencode(endpoint)]
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
                    listener.bind(str(endpoint))
                    with (patch.object(pty, "socket_directory", return_value=root),
                          patch.object(pty, "observe_process", side_effect=lambda pid: parent if pid == 100 else child),
                          patch.object(pty, "observe_process_family", side_effect=family),
                          patch.object(pty, "request", side_effect=response) as request,
                          patch.object(pty.os, "killpg", side_effect=ProcessLookupError) as group):
                        if scenario in ("idle", "close"):
                            self.assertEqual(pty.observe_idle_child(record, child, profile, lambda *args: fields, close_idle=scenario == "close"), {"pipe": 0, "pty": 0})
                            self.assertEqual(closed, scenario == "close")
                            if closed:
                                group.assert_called_once_with(200, 0)
                            else:
                                group.assert_not_called()
                        else:
                            with self.assertRaises(Hold) as failure:
                                pty.observe_idle_child(record, child, profile, lambda *args: fields, close_idle=True)
                            self.assertEqual(isinstance(failure.exception, pty.PTYBusy), scenario in ("active", "descendant"))
                            self.assertFalse(closed)
                            group.assert_not_called()
                        self.assertEqual(any(c.args[1] == {"op": "shutdown"} for c in request.call_args_list), scenario == "close")

    def test_shutdown_never_treats_an_ordinary_child_as_the_pty_service(self):
        import os
        from types import SimpleNamespace
        from forksync.directed import native

        uid = os.getuid()
        profile = {"database": "fixture", "xdg_cache_home": "/cache"}
        record = dict(pid=100, owner_uid=uid, process_start="start", database="fixture",
                      port=9000, executable_realpath="/runtime")
        parent = SimpleNamespace(**record)
        child = SimpleNamespace(pid=200, owner_uid=uid, process_start="child-start",
                                executable_realpath="/other/bin/opencode-pty")
        with (patch.object(native, "observe_process", side_effect=[parent, child]),
              patch.object(native, "observe_process_family", return_value=({100}, {200})),
              patch.object(native, "verify_database_binding"), patch.object(native, "verify_listener"),
              patch.object(pty, "request") as request, self.assertRaises(native.PendingChildren) as pending):
            native.verify_runtime_writers(record, profile=profile, close_idle=True)
        request.assert_not_called()
        with patch.object(native, "_gone", return_value=False), self.assertRaises(native.PendingChildren):
            native.verify_missing_children(pending.exception.children, None)
        with self.assertRaises(Hold) as reused:
            native.verify_missing_children(pending.exception.children, {"pid": 200, "process_start": "child-start"})
        self.assertEqual(reused.exception.code, "DIRECTED_RUNTIME_IDENTITY_CHANGED")

    def test_directed_gate_preserves_idle_daemon_and_refuses_other_children(self):
        from types import SimpleNamespace
        from forksync.directed import native

        record = {"pid": 100, "owner_uid": 501, "process_start": "start", "database": "fixture",
                  "port": 9000, "executable_realpath": "/fixture"}
        profile = {"database": "fixture"}
        observation = SimpleNamespace(owner_uid=501, process_start="start", executable_realpath="/fixture")
        for members, children, permitted in (({100}, set(), True), ({100}, {200}, True),
                                              ({100, 300}, {200}, False), ({100}, {200, 300}, False)):
            with (self.subTest(members=members, children=children),
                  patch.object(native, "observe_process", return_value=observation),
                  patch.object(native, "observe_process_family", return_value=(members, children)),
                  patch.object(native, "verify_database_binding"), patch.object(native, "verify_listener"),
                  patch.object(native, "observe_idle_child") as verify):
                if permitted:
                    native.verify_runtime_writers(record, profile=profile)
                    if children:
                        verify.assert_called_once_with(record, observation, profile, native.lsof_fields, close_idle=False)
                    else:
                        verify.assert_not_called()
                else:
                    with self.assertRaises(Hold):
                        native.verify_runtime_writers(record, profile=profile)
                    verify.assert_not_called()
