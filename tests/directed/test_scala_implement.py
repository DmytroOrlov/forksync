"""Opt-in public CLI qualification. Only disposable profiles and a loopback provider."""

from contextlib import closing
import json
import os
from pathlib import Path
import select
import signal
import sqlite3
import subprocess
import threading
import unittest

from forksync.runtime.native import ProcessIdentityUnavailable, observe_process
from forksync.store import Store
from tests.support.git_fixture import DisposableRepository
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider, ToolCall


@unittest.skipUnless(os.environ.get("FORKSYNC_NATIVE_TEST") and os.environ.get("FORKSYNC_SCALA_TEST"),
                     "requires independent OpenCode and Scala executables on macOS")
class ScalaImplement(unittest.TestCase):
    def test_draft_only_from_a_subdirectory(self):
        from tests.directed.test_scala_delivery import fixture
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        with DisposableRepository() as repo:
            _, history, target, _ = fixture(repo)
            args = [cli, "run", "--target", target, "--json"]
            env = dict(PATH=os.environ["PATH"], HOME=str(repo.root / "home"), FORKSYNC_STATE=str(repo.root / "legacy.db"))
            options = dict(cwd=repo.path / "docs", env=env)
            refs = repo.text("show-ref")
            with subprocess.Popen(args, **options, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE) as proc:
                try:
                    plan = b""
                    while b"Approve this exact plan?" not in plan:
                        self.assertTrue(select.select([proc.stderr], [], [], 30)[0], plan)
                        chunk = os.read(proc.stderr.fileno(), 4096)
                        self.assertTrue(chunk, plan)
                        plan += chunk
                    proc.stdin.write(b"y")
                    proc.stdin.flush()
                    proc.send_signal(signal.SIGINT)
                    self.assertEqual(proc.wait(timeout=20), 3)
                    self.assertEqual(json.load(proc.stdout)["blocker"]["code"], "DIRECTED_INTERRUPTED")
                finally:
                    if proc.poll() is None:
                        proc.kill()
            self.assertEqual(repo.text("show-ref"), refs)
            self.assertFalse((repo.path / ".git/forksync-directed").exists())

            def call(argv, code, answer=""):
                result = subprocess.run(argv, **options, input=answer, text=True, capture_output=True, timeout=60)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                return result.stdout

            draft = json.loads(call(args, 1, "y\n"))
            self.assertIn("implementation has not started", call([cli, "status"], 0))
            refs = repo.text("show-ref")
            resume = [cli, "resume", "--run-id", draft["run_id"], "--json"]
            for result in [draft, json.loads(call([cli, "directed", "status", "--json"], 0)),
                           json.loads(call(resume, 1)), json.loads(call(resume, 1))]:
                self.assertEqual(result["current_checkpoint"], draft["current_checkpoint"])
                self.assertEqual(result["checkpoint_count"], 1)
                self.assertNotIn("implementation", result)
                self.assertNotIn("accepted", result)
            self.assertEqual(repo.text("show-ref"), refs)
            self.assertEqual(repo.rev_parse("forksync/maintenance"), history[-1])

    def test_recover_native_edit_once(self):
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        executable = Path(os.environ["FORKSYNC_NATIVE_TEST"]).resolve(strict=True)
        edited, release = threading.Event(), threading.Event()

        def respond(body):
            if not any(m["role"] == "tool" for m in body["messages"]):
                return ProviderReply(tool_calls=(ToolCall("adapt", "edit", {
                    "path": "new.py", "oldString": "return True", "newString": 'return x != "bad"'}),))
            edited.set()
            release.wait(20)
            return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1", status="continue",
                summary="Moved the input check to the new owner.", remaining_obligations=["Resolve conflicts."],
                blockers=[], findings_addressed=[], knowledge_proposals={})))

        with DisposableRepository() as repo, ScriptedProvider(respond) as provider:
            for name in ("contract", "keepers", "seams", "validation"):
                repo.write(f"docs/fork/{name}.md", b"Preserve input rejection.\n")
            repo.write(".specify/memory/constitution.md", b"Preserve assertions.\n")
            repo.write("script/n.py", b"raise AssertionError('full run forbidden')\n")
            repo.write(".gitignore", b"node_modules/\n")
            repo.write("old.py", b"def allow(x): return True\n")
            repo.write("common", b"base\n")
            repo.write("gone", b"original\n")
            base = repo.commit("base")
            check = b'def allow(x): return x != "bad"\n'
            for name, data in (("old.py", check), ("common", b"ours"), ("gone", b"ours"),
                               ("binary", bytes(range(256))), ("doc", b"five")):
                repo.write(name, data)
                fork = repo.commit(name)
            repo.git("switch", "-c", "upstream", base)
            repo.write("new.py", b"def allow(x): return True\n")
            repo.write("main.py", b"from new import allow\n")
            repo.write("common", b"theirs")
            repo.remove("gone")
            target = repo.commit("move ownership and change both paths")
            repo.git("switch", "main")
            legacy = repo.root / "legacy.db"
            Store(legacy).close()
            original = legacy.read_bytes()
            database = repo.root / "private.db"
            database.touch()
            env = dict(PATH=os.environ["PATH"], HOME=str(repo.root / "home"), OPENCODE_DB=str(database),
                       FORKSYNC_STATE=str(legacy), FORKSYNC_OPENCODE=str(executable),
                       FORKSYNC_LOOPBACK=provider.base_url, FORKSYNC_MODEL="scripted/script-model#xhigh")
            for key in ("XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME"):
                (repo.root / key).mkdir()
                env[key] = str(repo.root / key)
            options = dict(cwd=repo.path / "docs", env=env, capture_output=True, text=True, timeout=90)
            args = [cli, "run", "--target", target, "--implement", "--json"]
            journal = repo.path / ".git/forksync-directed"
            try:
                declined = subprocess.run(args, input="n\n", **options)
                self.assertEqual(declined.returncode, 3, declined.stdout + declined.stderr)
                self.assertFalse(journal.exists() or provider.requests)
                with subprocess.Popen(args, cwd=options["cwd"], env=env, stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE) as controller:
                    try:
                        controller.stdin.write(b"y\n")
                        controller.stdin.flush()
                        self.assertTrue(edited.wait(50))
                        self.assertEqual((repo.path / "new.py").read_bytes(), check)
                    finally:
                        controller.kill()
                        _, err = controller.communicate(timeout=5)
                        release.set()
                self.assertEqual(err.count(b"Approve this exact plan?"), 1)
                state = journal / "state.db"
                before = state.read_bytes(), repo.text("show-ref")
                status = subprocess.run([cli, "status", "--json"], **options)
                self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
                self.assertEqual(before, (state.read_bytes(), repo.text("show-ref")))
                held = json.loads(status.stdout)
                self.assertEqual(held["uncheckpointed_paths"], ["new.py"])
                resume = [cli, "resume", "--run-id", held["run_id"], "--json"]
                for _ in range(2):
                    recovered = subprocess.run(resume, **options)
                    self.assertEqual(recovered.returncode, 1, recovered.stdout + recovered.stderr)
                    result = json.loads(recovered.stdout)
                    self.assertTrue(result["writer_released"])
                    self.assertEqual(result["consumption"]["turns"], 1)
                    zero, one = result["checkpoints"]
                    self.assertEqual(repo.text("rev-parse", "HEAD"), one["commit"])
                    self.assertEqual(repo.text("rev-list", "-1", "--parents", "HEAD"), one["commit"] + " " + zero["commit"])
                    self.assertEqual(repo.text("diff", "--name-only", zero["commit"], "HEAD"), "new.py")
                    for item in (zero, one):
                        self.assertEqual(repo.text("rev-parse", item["retained_ref"]), item["commit"])
                self.assertEqual(repo.text("rev-parse", "main"), fork)
                self.assertEqual(repo.text("rev-parse", "forksync/maintenance"), fork)
                self.assertEqual(list(repo.root.glob("legacy.db*")), [legacy])
                self.assertEqual(legacy.read_bytes(), original)
                self.assertEqual(len(provider.requests), 2)
                with closing(sqlite3.connect(database)) as db:
                    messages = db.execute("SELECT id FROM session_message WHERE type='user'").fetchall()
                self.assertEqual(messages, [(held["implementation"]["message"],)])
            finally:
                release.set()
                for launch in journal.glob("b-*/launch.json"):
                    record = json.loads(launch.read_bytes())
                    try:
                        process = observe_process(record["pid"])
                    except ProcessIdentityUnavailable:
                        continue
                    if process and process.process_start == record["start"] and process.executable_realpath == executable:
                        os.kill(process.pid, signal.SIGTERM)
