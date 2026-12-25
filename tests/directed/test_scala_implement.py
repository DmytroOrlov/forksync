"""Opt-in public CLI qualification. Only disposable profiles and a loopback provider."""

import json
import os
from pathlib import Path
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
                self.assertEqual(declined.returncode, 3)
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
                self.assertEqual(status.returncode, 0)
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
                with sqlite3.connect(database) as db:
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
