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
from tests.support.directed_fixture import quiet_telegram


class NativeProbeTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG") and
                         os.environ.get("FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT"),
                         "live native requests require operator config and checkout opt-in")
    @quiet_telegram()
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
        from unittest.mock import patch

        from forksync.directed import native
        from forksync.directed.state import write_once
        from tests.support.directed_fixture import DirectedFixture

        with DirectedFixture() as fixture:
            root = fixture.root
            profile = fixture.config["runtime"]["profile"]
            database = Path(profile["database"])
            original = database.read_bytes()
            files = {"opencode.json": b"{}", "opencode.jsonc": b"{ /* selected */ }"}
            authority = {"config": fixture.config, "runtime_files": {
                name: write_once(root / "frozen" / name, content) for name, content in files.items()}}
            with patch.dict(os.environ, {"OPENCODE_API_KEY": "unrelated-fixture-value"}):
                first, password = native.prepare_directed_environment(authority, root / "first")
                second, _ = native.prepare_directed_environment(authority, root / "second")
            for key, name in (("HOME", "home"), ("XDG_DATA_HOME", "xdg_data_home"),
                              ("XDG_CACHE_HOME", "xdg_cache_home"), ("XDG_STATE_HOME", "xdg_state_home"),
                              ("OPENCODE_DB", "database")):
                self.assertEqual(first[key], profile[name])
                self.assertEqual(second[key], profile[name])
            for key in ("OPENCODE_CONFIG_DIR", "TMPDIR", "OPENCODE_PASSWORD"):
                self.assertNotEqual(first[key], second[key])
            self.assertNotIn("OPENCODE_API_KEY", first)
            self.assertEqual(Path(password["path"]).read_text(), first["OPENCODE_PASSWORD"])
            for name, content in files.items():
                self.assertEqual((Path(first["OPENCODE_CONFIG_DIR"]) / name).read_bytes(), content)
            self.assertEqual(database.read_bytes(), original)
            self.assertEqual(list(root.glob("*/**/auth.json")), [])

    def test_private_home_memory_policy_preserves_prior_launches_and_other_services(self):
        from unittest.mock import patch

        from forksync.directed import native
        from forksync.directed.state import identity
        from tests.support.directed_fixture import DirectedFixture

        with DirectedFixture() as fixture, patch.dict(os.environ, {"OPENCODE_FLAGS": "all"}):
            self.assertEqual(fixture.command("init")[0], 1)
            authority = fixture.batch()["authority"]
            runtime = authority["config"]["runtime"]
            prior = dict(authority)
            self.assertIs(prior.pop("home_memory"), False)
            old_binding = identity({"executable": runtime["executable"], "profile": runtime["profile"],
                                    "limits": runtime["limits"], "config": {
                name: item["sha256"] for name, item in prior["runtime_files"].items()}})
            self.assertEqual(native.runtime_binding(prior), old_binding)
            self.assertNotEqual(native.runtime_binding(authority), old_binding)
            old, _ = native.prepare_directed_environment(prior, fixture.root / "legacy")
            self.assertNotIn("OPENCODE_FLAGS", old)
            for launch in ("first", "after-validation"):
                env, _ = native.prepare_directed_environment(authority, fixture.root / launch)
                self.assertEqual(env["OPENCODE_FLAGS"], "-home_memory")
                self.assertEqual(env["OPENCODE_DB"], old["OPENCODE_DB"])
            self.assertEqual(os.environ["OPENCODE_FLAGS"], "all")

    def test_missing_inside_or_drifted_profile_blocks_public_admission(self):
        from pathlib import Path

        from tests.support.directed_fixture import DirectedFixture

        with DirectedFixture() as fixture:
            runtime = fixture.config["runtime"]
            profile = runtime.pop("profile")
            database = Path(profile["database"])
            refs_before = fixture.repository.text("show-ref")
            for changes in (None, {"database": str(fixture.root / "missing.db")},
                            {"database": str(fixture.repository.path / "feature.txt")}):
                with self.subTest(changes=changes):
                    if changes is not None:
                        runtime["profile"] = dict(profile, **changes)
                    fixture.write_config()
                    code, rejected = fixture.command("init")
                    self.assertEqual(code, 3, rejected)
                    self.assertEqual(rejected["blocker"]["code"], "DIRECTED_CONFIG_INVALID")
                    self.assertEqual(fixture.repository.text("show-ref"), refs_before)
            runtime["profile"] = profile
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            initialized_refs = fixture.repository.text("show-ref")
            moved = database.rename(fixture.root / "moved.db")
            database.symlink_to(moved)
            code, rejected = fixture.command("resume")
            self.assertEqual(code, 3, rejected)
            self.assertEqual(rejected["blocker"]["code"], "DIRECTED_PROFILE_CHANGED")
            self.assertIn("differs from the frozen path", rejected["blocker"]["message"])
            self.assertEqual(fixture.repository.text("show-ref"), initialized_refs)
            self.assertEqual(fixture.native_processes, {})
            self.assertEqual(moved.read_bytes(), b"opaque native state\n")

    def test_lsof_requires_positive_observation_of_the_exact_database(self):
        from pathlib import Path
        import subprocess
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from forksync.directed import native
        from forksync.outcomes import Hold

        with TemporaryDirectory() as temporary:
            database = Path(temporary).resolve() / "native.db"
            database.touch()
            arguments = ("/usr/sbin/lsof", "-nP", "-a", "-p", "42", "-Fn", str(database))
            for status, stdout, stderr in ((1, b"", b"warning"), (2, b"", b""), (0, b"", b""),
                                            (0, b"p0\n", b""), (0, b"p42\nunknown\n", b"")):
                with self.subTest(status=status, stdout=stdout, stderr=stderr), \
                        patch.object(native.subprocess, "run",
                                     return_value=subprocess.CompletedProcess(arguments, status, stdout, stderr)):
                    with self.assertRaises(Hold) as rejected:
                        native.verify_database_binding(str(database), 42)
                    self.assertEqual(rejected.exception.code, "DIRECTED_DB_OBSERVATION_UNKNOWN")
            for opened, blocker in ((database, None), (database.with_suffix(".other"), "DIRECTED_DB_NOT_OWNED")):
                observations = [
                    subprocess.CompletedProcess([], 0, b"p42\nf7\nn" + os.fsencode(opened) + b"\n", b""),
                ]
                with patch.object(native.subprocess, "run", side_effect=observations):
                    if blocker:
                        with self.assertRaises(Hold) as rejected:
                            native.verify_database_binding(str(database), 42)
                        self.assertEqual(rejected.exception.code, blocker)
                    else:
                        native.verify_database_binding(str(database), 42)

    def test_legacy_active_batch_without_profile_binding_is_preserved(self):
        from forksync.directed.state import DirectedStore, canonical, identity
        from tests.support.directed_fixture import DirectedFixture

        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            layout = GitRepository.open(fixture.repository.path).layout
            with _lock(fixture.repository.path) as lock, DirectedStore(layout, lock=lock) as store:
                batch = store.batch()
                authority = batch["authority"]
                del authority["config"]["runtime"]["profile"]
                with store.transaction():
                    store.db.execute("UPDATE batches SET authority_json=?, authority_sha256=? WHERE batch_id=?",
                                     (canonical(authority), identity(authority), batch["batch_id"]))
            refs = fixture.repository.text("show-ref")
            code, rejected = fixture.command("resume")
            self.assertEqual(code, 3, rejected)
            self.assertEqual(rejected["blocker"]["code"], "DIRECTED_PROFILE_BINDING_MISSING")
            self.assertEqual(fixture.repository.text("show-ref"), refs)
            self.assertEqual(fixture.native_processes, {})
            self.assertEqual(fixture.batch()["authority"], authority)

    def test_shared_profile_with_owned_job_blocks_checkpoint_until_drained(self):
        from pathlib import Path
        from unittest.mock import patch
        from tests.support.directed_fixture import DirectedFixture, implement, readiness, review

        with DirectedFixture(observe_database=True) as fixture:
            database = Path(fixture.config["runtime"]["profile"]["database"])
            with database.open("rb"), Path(str(database) + "-wal").open("wb"):
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.extend([lambda s: implement(s, changes={"feature.txt": b"resolved"}), readiness, review])
                def jobs(session, **kwargs):
                    return [{"id": "child"}] if fixture.native.calls else []
                with patch.object(fixture.native, "running_jobs", side_effect=jobs):
                    code, held = fixture.command("run")
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_WRITER_ACTIVE")
                self.assertEqual(fixture.command("status")[1]["pending_effect"]["kind"], "prompt")
                self.assertEqual(fixture.destination(), fixture.f0)
                code, accepted = fixture.command("resume")
                self.assertEqual(code, 0, accepted)
                self.assertEqual(len(fixture.native.calls), 3)

    def test_probe_writer_blocks_init_and_promotion_until_reconciled(self):
        from forksync.directed.state import canonical, state_directory, write_once
        from tests.support.directed_fixture import DirectedFixture, readiness, review

        with DirectedFixture(conflict=False, skip=True) as fixture:
            layout = GitRepository.open(fixture.repository.path).layout
            attempts = state_directory(layout) / "probes" / "attempts"
            marker = canonical({"database": fixture.config["runtime"]["profile"]["database"]}).encode()
            refs_before = fixture.repository.text("show-ref")
            write_once(attempts / "before-init" / "profile-start.json", marker)
            for command in ("init", "probe"):
                code, rejected = fixture.command(command)
                self.assertEqual(code, 3, rejected)
                self.assertEqual(rejected["blocker"]["code"], "DIRECTED_PROBE_WRITER_UNKNOWN")
            self.assertEqual(fixture.repository.text("show-ref"), refs_before)
            closed = canonical({"status": "hold", "profile_reconciled": True, "runtime_exit": 0}).encode()
            write_once(attempts / "before-init" / "attempt.json", closed)
            self.assertEqual(fixture.command("init")[0], 1)

            def final_review(state):
                write_once(attempts / "before-cas" / "profile-start.json", marker)
                return review(state)

            fixture.native.steps.extend([readiness, final_review])
            code, rejected = fixture.command("run")
            self.assertEqual(code, 3, rejected)
            self.assertEqual(rejected["blocker"]["code"], "DIRECTED_PROBE_WRITER_UNKNOWN")
            self.assertEqual(fixture.destination(), fixture.f0)
            write_once(attempts / "before-cas" / "attempt.json", closed)
            code, result = fixture.command("resume")
            self.assertEqual(code, 0, result)
            self.assertEqual(len(fixture.native.calls), 2)

    def test_shared_database_allows_promotion_after_final_accept(self):
        from pathlib import Path
        from unittest.mock import patch

        from forksync.directed.controller import Controller
        from tests.support.directed_fixture import DirectedFixture, readiness, review

        gate = Controller.evaluate_promotion_gate
        for state in ("active", "verified", "exit-only"):
            with self.subTest(state=state), DirectedFixture(conflict=False, skip=True, observe_database=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.extend([readiness, review])
                database = Path(fixture.config["runtime"]["profile"]["database"])

                def evaluate(controller):
                    if state == "verified":
                        controller.close_decisions()
                    elif state == "exit-only":
                        fixture.stop_client(controller.details["runtime"], None, controller.details["session_history"])
                    return gate(controller)

                with database.open("rb"), patch.object(Controller, "evaluate_promotion_gate", evaluate):
                    code, accepted = fixture.command("run")
                if state == "exit-only":
                    self.assertEqual((code, accepted["blocker"]["code"]), (3, "DIRECTED_FINALITY_UNKNOWN"))
                    self.assertEqual(fixture.command("resume")[0], 3)
                    self.assertEqual(fixture.destination(), fixture.f0)
                else:
                    self.assertEqual(code, 0, accepted)
                    self.assertEqual(fixture.destination(), accepted["final_candidate"]["commit"])
                self.assertEqual(len(fixture.native_processes), 2)
                self.assertEqual(len(fixture.native.calls), 2)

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
        launch_profile = native.launch_profile
        spawn = subprocess.Popen
        with DirectedFixture(observe_database=True) as fixture:
            fixture.config["runtime"]["limits"]["wait_seconds"] = None
            fixture.config["runtime"]["limits"]["quiescence_seconds"] = 1
            fixture.write_config()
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
from forksync.runtime.native import observe_process, verify_owned_process

def start(identity, *, environment, work_directory, log_directory, limits):
    code = ("import sys, signal; signal.signal(signal.SIGTERM, lambda sig, frame: sys.exit(128 + sig)); "
            "db = open(sys.argv[1], 'a'); db.write('generation\\\\n'); db.flush(); "
            "print('ready', flush=True); sys.stdin.buffer.read()")
    child = subprocess.Popen([sys.executable, "-c", code, environment["OPENCODE_DB"]],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True)
    assert child.stdout.readline().strip() == b"ready"
    def close():
        child.stdin.close()
        child.stdout.close()
        return child.wait(timeout=5)
    def terminate():
        child.terminate()
        return dict(pid=child.pid, returncode=child.wait(timeout=5))
    reads = 0
    def active_sessions(**options):
        nonlocal reads
        reads += 1
        if len(sys.argv) == 3 and reads == 1:
            raise native.Hold("lost stop read", code="RUNTIME_HTTP_FAILED", stage="runtime")
        return {}
    observation = observe_process(child.pid)
    return SimpleNamespace(popen=child, pid=child.pid, observation=observation,
        endpoint=SimpleNamespace(port=42731), client=SimpleNamespace(active_sessions=active_sessions, deadline_seconds=1),
        close_stdin_and_wait=close, terminate=terminate,
        verify_owned=lambda: verify_owned_process(child, observation, expected_executable=observation.executable_realpath))

native.NativeProcess.start = start
native.verify_listener = lambda *args: None
# Reproduce the retained supervisor guard inside its real stop/finally path.
if len(sys.argv) > 3:
    def legacy_guard(record, **kwargs):
        holders = native.lsof_fields("-Fp", record["database"])
        others = [int(f[1:]) for f in holders if f.startswith(b"p") and int(f[1:]) != record["pid"]]
        if others:
            native.hold("DIRECTED_DB_FOREIGN_HOLDER", f"native database or sidecar has other holders: {others}")
    native.verify_runtime_writers = legacy_guard
native._supervise(Path(sys.argv[1]), sys.argv[2])
""")
            supervisors = []

            def spawn_fixture(argv, *args, **kwargs):
                if argv[2:4] != ["-m", "forksync.directed.native"]:
                    return spawn(argv, *args, **kwargs)
                process = spawn([sys.executable, "-P", str(bootstrap), *argv[4:], *(["legacy"] if supervisors else [])], *args, **kwargs)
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

            with (patch.object(native, "launch_profile", launch_profile),
                  patch.object(native, "reattach", reattach),
                  patch.object(native.subprocess, "Popen", side_effect=spawn_fixture),
                  patch.object(native, "verify_listener") as listener,
                  patch.object(native, "NativeHTTPClient") as transport):
                transport.return_value.deadline_seconds = 1
                transport.return_value.info.side_effect = lambda: SimpleNamespace(
                    pid=listener.call_args.args[0], version="9.8.7")
                records = []
                for _ in range(2):
                    with RepositoryLock.acquire(fixture.repository.path) as lock:
                        with DirectedStore(lock.layout, lock=lock) as store:
                            batch = store.batch()
                            root = store.root / "inputs" / batch["batch_id"] / "process-probe"
                            effect = store.begin(batch, "runtime_start",
                                                 dict(root=str(root), database=fixture.config["runtime"]["profile"]["database"],
                                                      binding=native.runtime_binding(batch["authority"])))
                            from forksync.directed.controller import Controller
                            current = Controller(GitRepository.open(fixture.repository.path), lock, store, batch)
                            client, record = start(current, effect, recover=False)
                            records.append(record)
                            self.assertIs(client, transport.return_value)
                            self.assertIs(reattach(record, native.limits(fixture.config["runtime"])), client)
                            transport.return_value.info.side_effect = lambda: SimpleNamespace(pid=-1, version="9.8.7")
                            with self.assertRaises(Hold):
                                reattach(record, native.limits(fixture.config["runtime"]))
                            with self.assertRaises(Hold):
                                stop(record, native.limits(fixture.config["runtime"]))
                            self.assertFalse((Path(record["launch_directory"]) / "stop.json").exists())
                            transport.return_value.info.side_effect = lambda: SimpleNamespace(
                                pid=listener.call_args.args[0], version="9.8.7")
                            client.active_sessions.return_value = {"other": {"type": "busy"}}
                            with self.assertRaises(Hold) as active:
                                stop(record, native.limits(fixture.config["runtime"]))
                            self.assertEqual(active.exception.code, "DIRECTED_WRITER_ACTIVE")
                            self.assertFalse((Path(record["launch_directory"]) / "stop.json").exists())
                            client.active_sessions.return_value = {}
                            with Path(record["database"]).open("rb") as user:
                                stop(record, native.limits(fixture.config["runtime"]))
                                self.assertTrue(user.read())
                            self.assertTrue(native.runtime_stopped(record, []))
                            directory = Path(record["launch_directory"])
                            if len(records) == 1:
                                self.assertIn("rechecking the existing request",
                                              (directory / "supervisor.log").read_text())
                            if len(records) == 2:
                                self.assertTrue((directory / "reconciled.json").is_file())
                                proof = directory / "pre-stop.json"
                                proof.rename(directory / "missing")
                                with self.assertRaises(Hold):
                                    native.runtime_stopped(record, [])
                                (directory / "missing").rename(proof)
                                with patch.object(native, "_gone", return_value=False), self.assertRaises(Hold):
                                    native.runtime_stopped(record, [])
                                with self.assertRaises(Hold):
                                    native.runtime_stopped(record, ["changed"])
                                stopped = directory / "stopped.json"
                                original = stopped.read_bytes()
                                stopped.write_bytes(original.replace(b"DB_FOREIGN_HOLDER", b"UNRELATED"))
                                with self.assertRaises(Hold):
                                    native.runtime_stopped(record, [])
                                self.assertIn(b'"exit_code":143', original)
                                stopped.write_bytes(original.replace(b"143", b"142"))
                                with self.assertRaises(Hold):
                                    native.runtime_stopped(record, [])
                                stopped.write_bytes(original)

                            store.complete(batch, store.pending(), {"runtime": record})
                self.assertEqual(Path(records[-1]["database"]).read_text(), "opaque native state\ngeneration\ngeneration\n")
                self.assertEqual(records[0]["root"], records[1]["root"])
                self.assertNotEqual(records[0]["launch_directory"], records[1]["launch_directory"])
            for process in supervisors:
                self.assertEqual(process.wait(timeout=5), 0)
