"""Live compatibility, project qualification, and first migration are distinct.

The synthetic controller suites satisfy none of these live evidence requirements.
The live probe sends model requests only under explicit operator opt-in.
"""

import os
import unittest

from forksync.directed.config import DirectedConfig
from forksync.directed.controller import _lock
from forksync.directed.native import probe_runtime
from forksync.git_engine import GitRepository


class NativeProbeTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG") and
                         os.environ.get("FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT"),
                         "live native requests require operator config and checkout opt-in")
    def test_live_selected_executable_and_both_role_boundaries(self):
        checkout = os.environ["FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT"]
        with _lock(checkout) as lock:
            repository = GitRepository.open(lock.layout.checkout)
            config = DirectedConfig.load(os.environ["FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG"], repository)
            result = probe_runtime(config, repository)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(len(result["checks"]), 9)
        self.assertEqual(set(result["checks"].values()), {"pass"})

    def test_scratch_probe_accepts_read_only_behavior_without_denied_tool_event(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace

        from forksync.directed.native import permissions, verify_probe_turn
        from forksync.outcomes import Hold
        from forksync.runtime.session import ToolEvent

        rules = permissions({"shell_action": "shell"}, "accept", [".git/**"])
        for action in ("read", "grep", "glob", "skill", "shell"):
            self.assertIn(dict(action=action, resource="**", effect="allow"), rules)
        self.assertIn(dict(action="edit", resource="**", effect="deny"), rules)
        with TemporaryDirectory() as temporary:
            checkout = Path(temporary)
            completed = [
                ToolEvent("read", "read", "completed", input={"path": "probe-read.txt"}),
                ToolEvent("shell", "shell", "completed", input={"command": "printf probe"}),
            ]
            with self.assertRaises(Hold) as failure:
                verify_probe_turn(checkout, "implement", "probe-implement.txt",
                                  SimpleNamespace(succeeded=False, outcome="failed", tool_events=[]))
            self.assertEqual(failure.exception.code, "RUNTIME_PROBE_TURN_FAILED")
            verify_probe_turn(checkout, "accept", "probe-accept.txt",
                              SimpleNamespace(succeeded=True, tool_events=completed))
            (checkout / "probe-accept.txt").write_text("probe\n")
            with self.assertRaises(Hold) as failure:
                verify_probe_turn(checkout, "accept", "probe-accept.txt",
                                  SimpleNamespace(succeeded=True, tool_events=completed))
            self.assertEqual(failure.exception.code, "RUNTIME_PERMISSION_MODEL")
            completed.append(ToolEvent("write", "write", "completed", input={"path": "probe-accept.txt"}))
            verify_probe_turn(checkout, "implement", "probe-accept.txt",
                              SimpleNamespace(succeeded=True, tool_events=completed))

    def test_native_profile_survives_instances_without_credential_copy(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace

        from forksync.directed import native
        from forksync.directed.state import canonical, write_once
        from forksync.outcomes import Hold

        with TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            config = {"checkout": str(root / "checkout")}
            authority = {"config": config, "runtime_files": {}}
            first, _ = native.prepare_directed_environment(authority, root / "first")
            database = Path(first["OPENCODE_DB"])
            database.write_bytes(b"opaque native state")
            second, _ = native.prepare_directed_environment(authority, root / "second")
            self.assertEqual(first["OPENCODE_DB"], second["OPENCODE_DB"])
            self.assertEqual(first["HOME"], second["HOME"])
            self.assertEqual(first["XDG_DATA_HOME"], second["XDG_DATA_HOME"])
            self.assertNotEqual(first["OPENCODE_CONFIG_DIR"], second["OPENCODE_CONFIG_DIR"])
            self.assertEqual(database.read_bytes(), b"opaque native state")
            self.assertFalse((database.parent / "auth.json").exists())
            layout = SimpleNamespace(common_dir=Path(config["checkout"]) / ".git")
            native.require_probe_cleanup(layout)
            attempt = native.native_profile(config).parent / "probes" / "attempts" / "attempt-test"
            write_once(attempt / "profile-start.json", canonical({"database": str(database)}).encode())
            with self.assertRaises(Hold) as unresolved:
                native.require_probe_cleanup(layout)
            self.assertEqual(unresolved.exception.code, "DIRECTED_PROBE_WRITER_UNKNOWN")
            write_once(attempt / "attempt.json", canonical({"profile_reconciled": True}).encode())
            native.require_probe_cleanup(layout)

    def test_supervisor_launch_reattach_and_shutdown_with_local_process(self):
        from pathlib import Path
        import subprocess
        import sys
        from types import SimpleNamespace
        from unittest.mock import patch

        from forksync.directed import native
        from forksync.directed.state import DirectedStore
        from forksync.outcomes import Hold
        from forksync.store import RepositoryLock
        from tests.support.directed_fixture import DirectedFixture

        start, reattach, stop = native.start_client, native.reattach, native.stop_client
        spawn = subprocess.Popen
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            # Only the wire/listener boundary is substituted. A separate real
            # supervisor owns the synthetic process, its stdin and its records.
            bootstrap = fixture.root / "supervisor_fixture.py"
            bootstrap.write_text("""
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from forksync.directed import native
from forksync.runtime.native import observe_process

def start(identity, *, environment, work_directory, log_directory, limits):
    database = Path(environment["OPENCODE_DB"])
    with database.open("a") as state:
        state.write("generation\\n")
    child = subprocess.Popen([sys.executable, "-c", "import sys; print('ready', flush=True); sys.stdin.buffer.read()"],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)
    assert child.stdout.readline().strip() == b"ready"
    def close():
        child.stdin.close()
        child.stdout.close()
        return child.wait(timeout=5)
    return SimpleNamespace(popen=child, pid=child.pid, observation=observe_process(child.pid),
        endpoint=SimpleNamespace(port=42731), client=SimpleNamespace(active_sessions=lambda **options: {}),
        close_stdin_and_wait=close, terminate=child.terminate)

native.NativeProcess.start = start
native._supervise(Path(sys.argv[1]), sys.argv[2])
""")
            supervisors = []

            def spawn_fixture(argv, *args, **kwargs):
                if argv[2:4] != ["-m", "forksync.directed.native"]:
                    return spawn(argv, *args, **kwargs)
                process = spawn([sys.executable, "-P", str(bootstrap), *argv[4:]], *args, **kwargs)
                supervisors.append(process)
                def release_supervisor():
                    if process.poll() is None:
                        import json
                        directory = Path(argv[4])
                        ready = directory / "ready.json"
                        request = directory / "stop.json"
                        if ready.exists() and not request.exists():
                            record = json.loads(ready.read_text())
                            request.write_text(json.dumps(dict(launch_sha256=record["launch_sha256"],
                                                               pid=record["pid"], sessions=[])))
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.terminate()
                            process.wait(timeout=5)
                fixture.stack.callback(release_supervisor)
                return process

            with (patch.object(native, "reattach", reattach),
                  patch.object(native.subprocess, "Popen", side_effect=spawn_fixture),
                  patch.object(native, "verify_listener") as listener,
                  patch.object(native, "NativeHTTPClient") as transport):
                transport.return_value.info.side_effect = lambda: SimpleNamespace(
                    pid=listener.call_args.args[0], version="9.8.7")
                records = []
                for _ in range(2):
                    with RepositoryLock.acquire(fixture.repository.path) as lock:
                        with DirectedStore(lock.layout, lock=lock) as store:
                            batch = store.batch()
                            root = store.root / "inputs" / batch["batch_id"] / "process-probe"
                            effect = store.begin(batch, "runtime_start",
                                                 dict(root=str(root), database=str(native.native_database(batch["authority"]["config"]))))
                            current = SimpleNamespace(batch=batch, repository=GitRepository.open(fixture.repository.path),
                                                      store=store)
                            client, record = start(current, effect, recover=False)
                            records.append(record)
                            self.assertIs(client, transport.return_value)
                            self.assertIs(reattach(record, native.limits(fixture.config["runtime"])), client)
                            transport.return_value.info.side_effect = lambda: SimpleNamespace(pid=-1, version="9.8.7")
                            with self.assertRaises(Hold):
                                reattach(record, native.limits(fixture.config["runtime"]))
                            transport.return_value.info.side_effect = lambda: SimpleNamespace(
                                pid=listener.call_args.args[0], version="9.8.7")
                            stop(record, native.limits(fixture.config["runtime"]))
                            self.assertTrue(native.runtime_stopped(record, []))
                            store.complete(batch, store.pending(), {"runtime": record})
                self.assertEqual(Path(records[-1]["database"]).read_text(), "generation\ngeneration\n")
                self.assertEqual(records[0]["root"], records[1]["root"])
                self.assertNotEqual(records[0]["launch_directory"], records[1]["launch_directory"])
            for process in supervisors:
                self.assertEqual(process.wait(timeout=5), 0)
