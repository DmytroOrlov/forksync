"""Physical controls. All databases, providers, checkouts and signals are local to the test."""
from contextlib import closing
import json
import os
from pathlib import Path
import secrets
import signal
import sqlite3
import subprocess
import threading
import time
import unittest
from uuid import uuid4

from forksync.project_inputs import Limits
from forksync.runtime.authority import trusted_config_document
from forksync.runtime.native import NativeHTTPClient, NativeProcess, identify_executable
from tests.directed.test_scala_delivery import APPROVAL, TLS, assert_released, cleanup, fixture, profile, DEST, RECIPE
from tests.runtime.test_role_authority import build_profile
from tests.support.git_fixture import DisposableRepository
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider, ToolCall


def report(status="ready_for_acceptance"):
    return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
        status=status, summary="Check the repository", remaining_obligations=[],
        blockers=["stop here"] if status == "hold" else [], knowledge_proposals={}, findings_addressed=[])))


@unittest.skipUnless(os.environ.get("FORKSYNC_NATIVE_TEST") and os.environ.get("FORKSYNC_SCALA_TEST"),
                     "requires independent OpenCode and Scala executables on macOS")
class NativeControls(unittest.TestCase):
    def setUp(self):
        self.cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        self.repo = self.enterContext(DisposableRepository())
        _, self.original, self.target, _ = fixture(self.repo)
        self.journal = self.repo.path / ".git/forksync-directed"

    def start(self, responder):
        self.provider = self.enterContext(ScriptedProvider(responder))
        self.env = profile(self.repo, self.provider)
        self.addCleanup(cleanup, self.journal, self.env)
        self.args = ["run", "--target", self.target, "--series", "single", "--deliver"]

    def invoke(self, *args, answer="", timeout=100):
        result = subprocess.run([self.cli, *args, "--json"], cwd=self.repo.path, env=self.env,
                                text=True, capture_output=True, input=answer, timeout=timeout)
        self.assertIn(result.returncode, [0, 1, 3], result.stderr[-500:] + result.stdout[-500:])
        return json.loads(result.stdout)

    def test_quick_foreground(self):
        self.check_shell(False)

    def test_post_idle_shell(self):
        self.check_shell(True)

    def check_shell(self, delayed):
        root = self.repo.root
        self.repo.write("script/n.py", b"""import pathlib, sys, time
assert sys.argv[1:] == ["--quick", "node", "--version"]
pathlib.Path("../started").touch()
deadline = time.monotonic() + 120
while not pathlib.Path("../finish").exists():
    if time.monotonic() > deadline:
        sys.exit(1)
    time.sleep(.05)
print("job done")
""")
        fork = self.repo.commit("Bound the focused check")
        prompts = []

        def respond(body):
            prompts.append(json.dumps(body))
            if len(prompts) == 1:
                inputs = self.repo.path / "node_modules/.forksync-inputs/batch-state.json"
                command, = json.loads(inputs.read_bytes())["approved_commands"]
                return ProviderReply(tool_calls=(ToolCall("foreground", "shell", dict(
                    command=command, background=False, timeout=300 if delayed else 600000,
                    description="Run the quick procedure")),))
            return report("hold" if not delayed else "ready_for_acceptance")

        self.start(respond)
        self.env.update(PATH="/opt/homebrew/bin:/usr/bin:/bin", FORKSYNC_RECIPE_CHECKS=json.dumps([
            dict(workdir=".", argv=["--quick", "node", "--version"])]))
        with subprocess.Popen([self.cli, *self.args, "--json"], cwd=self.repo.path, env=self.env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
            try:
                process.stdin.write("y\n")
                process.stdin.flush()
                until = time.monotonic() + 55
                while process.poll() is None and not (root / "started").exists() and time.monotonic() < until:
                    time.sleep(.1)
                self.assertTrue((root / "started").exists(), prompts[-1][-300:] if prompts else "no prompt")
                self.assertIn("600000 ms", prompts[0])
                with closing(sqlite3.connect(f"file:{self.journal}/state.db?mode=ro", uri=True)) as db:
                    until = time.monotonic() + 14
                    while time.monotonic() < until:
                        turn = json.loads(db.execute("SELECT details_json FROM batches").fetchone()[0])["implementation"]
                        waiting = (turn.get("lastBusy") or {}).get("reason") == "jobs"
                        if (delayed and waiting) or (not delayed and (turn.get("activity") or {}).get("command")):
                            break
                        time.sleep(.1)
                    if delayed:
                        self.assertEqual(turn["phase"], "Terminal")
                        self.assertEqual(turn["lastBusy"]["reason"], "jobs")
                    version = db.execute("PRAGMA data_version").fetchone()[0]
                    for _ in range(2):
                        state = self.invoke("status")
                        self.assertFalse(state["writer_released"], state["detail"])
                        self.assertEqual(state["consumption"]["turns"], 1)
                        timing = state["turns"][0]["timing"]
                        self.assertGreater(timing["remaining_ms"], 0)
                        if delayed:
                            self.assertIsNotNone(timing["release_wait_ms"])
                        else:
                            self.assertEqual(timing["command"], "--quick node --version")
                            self.assertIsNone(timing["previous_ms"])
                    time.sleep(1)
                    self.assertEqual(version, db.execute("PRAGMA data_version").fetchone()[0])
                (root / "finish").touch()
                out, err = process.communicate(timeout=45)
            finally:
                (root / "finish").touch(exist_ok=True)
                if process.poll() is None:
                    process.terminate()
                    process.communicate(timeout=10)
        state = json.loads(out)
        private = self.journal / state["run_id"] / "turn-1"
        original = json.loads((private / "messages.json").read_bytes())["data"]
        part = next(p for m in original for p in m.get("content", []) if p["type"] == "tool")
        print("shell", part.get("time"), part["state"].get("metadata"), state["detail"], flush=True)
        self.assertEqual(process.returncode, 3, err[-900:])
        self.assertEqual(state["checkpoint_count"], 1)
        self.assertEqual(self.repo.rev_parse(DEST), fork)
        self.assertTrue(state["writer_released"], state["detail"])
        assert_released(self, private)
        code = "DIRECTED_HISTORY_CONFLICT" if delayed else "DIRECTED_IMPLEMENT_HOLD"
        self.assertEqual(state["blocker"]["code"], code, state["detail"])
        self.assertIn("job done", prompts[-1])
        self.assertGreaterEqual(state["timing"]["wall_ms"], state["timing"]["active_ms"])
        if delayed:
            self.assertIn("waiting for writer release", err)
            appended = json.loads((private / "after-idle.json").read_bytes())["data"]
            self.assertEqual(original, appended[:len(original)])
            self.assertEqual([m["type"] for m in appended[len(original):]], ["synthetic", "assistant", "idle"])
        else:
            self.assertEqual(part["state"]["metadata"]["exit"], 0)
            self.assertNotIn("shellID", part["state"]["metadata"])
            measured, = state["turns"][0]["timing"]["focused"]
            self.assertEqual(measured["duration_ms"], part["time"]["completed"] - part["time"]["ran"])
            self.assertIn("shell exit 0", err)
        for _ in range(2):
            saved = self.invoke("status")
            self.assertEqual(saved["blocker"]["code"], code, saved["detail"])
            self.assertTrue(saved["writer_released"])
        self.assertEqual(len(prompts), 3 if delayed else 2)

    def test_due_maintenance(self):
        maintenance = threading.Event()
        def respond(body):
            text = json.dumps(body)
            if "Daily maintenance of your personal workspace" in text:
                maintenance.set()
                return ProviderReply(text="Maintenance observed.")
            if "fixture-source" in text:
                return ProviderReply(text="Transcript fixture.")
            if "unrelated-fixture" in text:
                return ProviderReply(text="Unrelated session.")
            unrelated_message("during")
            return report("hold")

        self.start(respond)
        repo = self.repo
        key = "plugin:" + "opencode.home-memory".encode("utf-16-be").hex() + ":state/global"
        binary = identify_executable(Path(self.env["FORKSYNC_OPENCODE"]), maintained_roots=(repo.path,))
        control = repo.root / "control"
        cfg = control / "config/opencode"
        cfg.mkdir(parents=True)
        document = trusted_config_document(build_profile(self.provider.base_url))
        document["agents"] = {"title": {"disabled": True}}
        (cfg / "opencode.json").write_text(json.dumps(document))
        env = {k: v for k, v in self.env.items() if not k.startswith("FORKSYNC")}
        env.update(OPENCODE_PASSWORD=secrets.token_urlsafe(32), XDG_CONFIG_HOME=str(cfg.parent),
                   OPENCODE_CONFIG_DIR=str(cfg), OPENCODE_DISABLE_MODELS_FETCH="1",
                   OPENCODE_CONFIG_PROJECT_DISABLE="1", OPENCODE_DISABLE_CLAUDE_CODE="1", TMPDIR=str(control))
        def server(tag):
            return NativeProcess.start(binary, environment=env, work_directory=control,
                                       log_directory=control / tag, limits=Limits())
        def ready(client):
            client.wait_for_model(repo.path, provider_id="scripted", model_id="script-model",
                                  variant="xhigh", deadline_seconds=20)
        with server("seed") as process:
            client = process.client
            ready(client)
            sid = "ses_" + uuid4().hex
            client.create_session(session_id=sid, location=repo.path, agent="build",
                model=dict(providerID="scripted", id="script-model", variant="xhigh"), permissions=[])
            client.prompt(sid, text="fixture-source", message_id="msg_" + uuid4().hex)
            client.wait(sid, deadline_seconds=20)
        database = self.env["OPENCODE_DB"]
        with closing(sqlite3.connect(database)) as db:
            self.assertEqual(db.execute("UPDATE kv SET value=? WHERE key=?", ('{"last":1}', key)).rowcount, 1)
            db.commit()
        self.assertEqual(len(self.provider.requests), 1)
        # A second native process uses another database and profile. It must
        # serve work while the controlled prompt is still awaiting its reply.
        other = repo.root / "other"
        other.mkdir()
        isolated = dict(env, OPENCODE_DB=str(other / "other.db"), OPENCODE_PASSWORD=secrets.token_urlsafe(32))
        for variable in ("HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "TMPDIR"):
            (other / variable).mkdir()
            isolated[variable] = str(other / variable)
        marker = "ses_" + uuid4().hex
        with NativeProcess.start(binary, environment=isolated, work_directory=other,
                                 log_directory=other / "logs", limits=Limits()) as independent:
            peer = independent.client
            ready(peer)
            peer.create_session(session_id=marker, location=other, agent="build",
                model=dict(providerID="scripted", id="script-model", variant="xhigh"), permissions=[])

            def unrelated_message(when):
                peer.prompt(marker, text="unrelated-fixture " + when, message_id="msg_" + uuid4().hex)
                peer.wait(marker, deadline_seconds=20)

            unrelated_message("before")
            result = self.invoke(*self.args, answer="y\n")
            unrelated_message("after")
            self.assertEqual(peer.get_session(marker)["id"], marker)
        self.assertEqual(result["blocker"]["code"], "DIRECTED_IMPLEMENT_HOLD", result["detail"])
        self.assertTrue(result["writer_released"])
        self.assertFalse(maintenance.is_set())
        self.assertEqual(len(self.provider.requests), 5)
        self.assertEqual(sum("unrelated-fixture" in json.dumps(r) for r in self.provider.requests), 3)
        with closing(sqlite3.connect(database)) as db:
            self.assertEqual(json.loads(db.execute("SELECT value FROM kv WHERE key=?", (key,)).fetchone()[0]), {"last": 1})
        with server("positive") as process:
            ready(process.client)
            self.assertTrue(maintenance.wait(15), "a normal launch must consume the same due watermark")
        self.assertEqual(len(self.provider.requests), 6)

    def crash(self, boundary, target):
        cp = os.environ.get("FORKSYNC_CRASH_CLASSPATH")
        if not cp:
            self.skipTest("requires Test/fullClasspath with the test-only crash controller")
        args = ["java", "--enable-native-access=ALL-UNNAMED", "--sun-misc-unsafe-memory-access=allow",
                "-cp", cp, "forksync.CrashController", boundary, target]
        proc = subprocess.run(args, cwd=self.repo.path, env=self.env, input="y\n" if target == self.target else "",
                              capture_output=True, text=True, timeout=160)
        self.assertEqual(proc.returncode, 77, boundary + " " + proc.stderr[-1200:] + proc.stdout[-600:])
        with closing(sqlite3.connect(f"file:{self.journal}/state.db?mode=ro", uri=True)) as db:
            row = db.execute("SELECT batch_id, details_json FROM batches").fetchone()
            self.assertLessEqual(db.execute("SELECT count(*) FROM effects WHERE status='pending'").fetchone()[0], 1)
        return row[0], json.loads(row[1])

    def responding(self, body):
        inputs = self.repo.path / "node_modules/.forksync-inputs"
        state = json.loads((inputs / "batch-state.json").read_bytes())
        if state["role"] == "implement":
            if not (self.repo.path / "test_format.py").exists():
                return ProviderReply(tool_calls=(ToolCall("write", "write",
                    dict(path="test_format.py", content='print("ok")\n')),))
            return report()
        return ProviderReply(text=json.dumps(dict(review_ref=state["review_ref"], purpose=state["purpose"],
            verdict="pass", findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
            validation_assessment="Inspect one test.")))

    def configure(self):
        self.repo.write("script/n.py", RECIPE.replace(b'["tls", "approval"]', b'["format"]'))
        self.fork = self.repo.commit("Test one command")
        self.start(self.responding)

    def test_peer_first_seen_at_last_read_survives_two_restarts_in_every_role(self):
        self.configure()
        target = self.target
        for number, requests in enumerate([0, 2, 3], 1):
            target, state = self.crash(f"late-{number}", target)
            initial = state["implementation"]
            self.assertEqual(initial["lastBusy"]["reason"], "active")
            self.assertEqual(initial["peers"], ["ses_late"])
            for _ in range(2):
                target, state = self.crash("recursive", target)
                pending = state["implementation"]
                self.assertEqual(pending["phase"], "Prepared")
                self.assertEqual(pending["message"], initial["message"])
                self.assertEqual(pending["lastBusy"]["detail"], ["still_running"])
                self.assertTrue(pending["lastBusy"]["pending"])
                self.assertEqual(pending["cancellations"], {})
                self.assertEqual(state["consumption"]["turns"], number)
                self.assertEqual(len(self.provider.requests), requests)
                self.assertEqual(self.repo.rev_parse(DEST), self.fork)
        target, state = self.crash("drained", target)
        self.assertFalse(state["implementation"]["lastBusy"]["pending"])
        for _ in range(2):
            done = self.invoke("resume", "--run-id", target)
            self.assertEqual(done["status"], "accepted", done["detail"])
            self.assertEqual(done["consumption"]["turns"], 3)
            self.assertEqual(len(self.provider.requests), 4)

    def test_disk_refusal_before_first_runtime(self):
        self.configure()
        batch, state = self.crash("disk-before-start", self.target)
        result = self.invoke("status", timeout=15)
        self.assertEqual(result["blocker"]["code"], "DIRECTED_DISK_RESERVE", result["detail"])
        self.assertEqual(result["batch_id"], batch)
        self.assertTrue(result["writer_released"], result["detail"])
        self.assertEqual(result["implementation"]["phase"], "PreparingRuntime")
        self.assertIn("pausedMs", state["active_time"])
        self.assertEqual(result["consumption"], state["consumption"])
        self.assertEqual(result["consumption"]["turns"], 0)
        self.assertFalse(result["possibly_billed"])
        self.assertFalse(self.provider.requests)
        self.assertFalse((self.journal / batch / "turn-1").exists())
        self.assertEqual(self.repo.rev_parse(DEST), self.fork)
        with closing(sqlite3.connect(f"file:{self.journal}/state.db?mode=ro", uri=True)) as db:
            row, = db.execute("SELECT kind, intent_json FROM effects WHERE status='pending'").fetchall()
        self.assertEqual(row[0], "runtime_launch")
        self.assertIs(json.loads(row[1])["start_possible"], False)

    def test_changed_destination_after_final_pass_blocks_the_pending_update(self):
        self.configure()
        self.env.update(FORKSYNC_MAX_MODEL_TURNS="3", FORKSYNC_MAX_VALIDATION_RUNS="1")
        batch, state = self.crash("before-cas", self.target)
        self.assertEqual(state["consumption"]["validation_runs"], 1)
        self.assertEqual(state["consumption"]["turns"], 3)
        self.assertEqual(self.repo.rev_parse(DEST), self.fork)
        self.repo.git("update-ref", "refs/heads/" + DEST, self.target, self.fork)
        calls = len(self.provider.requests)
        for args in (["status"], ["resume", "--run-id", batch], ["status"]):
            result = self.invoke(*args)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_DESTINATION_MOVED", result["detail"])
            self.assertIsNone(result["accepted"])
            self.assertTrue(result["writer_released"])
            self.assertFalse(result["checkout_returned"])
            self.assertEqual(self.repo.rev_parse(DEST), self.target)
            self.assertEqual(self.repo.rev_parse("main"), self.fork)
            self.assertEqual(len(self.provider.requests), calls)
            self.assertEqual(len(list(self.repo.root.glob("*.zip"))), 1)

    def test_restart_across_durable_writes(self):
        self.configure()
        self.env.update(FORKSYNC_MAX_MODEL_TURNS="3", FORKSYNC_MAX_VALIDATION_RUNS="1")
        target = self.target
        for boundary in ["Publishing", "PreparingRuntime", "generation", "created", "Prepared", "received",
                         "Terminal", "Checkpoint", "pinned",
                         "shape", "preparing", "observed", "before-cas", "after-cas", "after-return"]:
            target, state = self.crash(boundary, target)
            if boundary in ("Publishing", "PreparingRuntime", "generation", "created", "Prepared"):
                self.assertFalse(self.provider.requests)
            if boundary in ("created", "Prepared", "received", "Terminal", "Checkpoint", "pinned", "shape"):
                self.assertEqual(len(list(self.journal.glob("b-*/turn-*/launch.json"))), 1)
            if boundary in ("Terminal", "Checkpoint", "pinned", "shape"):
                self.assertEqual(len(self.provider.requests), 2)
                self.assertEqual(state["consumption"]["turns"], 1)
            if boundary == "Terminal":
                terminal = state["implementation"]
                self.assertEqual(terminal["phase"], "Terminal")
                self.assertEqual(self.repo.text("status", "--short"), "?? test_format.py")
            if boundary in ("Checkpoint", "pinned"):
                turn = state["implementation"]
                assert_released(self, self.journal / target / "turn-1")
                self.assertEqual(turn["message"], terminal["message"])
                self.assertEqual(turn["result"], terminal["result"])
                self.assertEqual((self.repo.path / "test_format.py").read_bytes(), b'print("ok")\n')
                if boundary == "pinned":
                    self.assertEqual(self.repo.git("show", turn["revision"]["commit"] + ":test_format.py").stdout,
                                     b'print("ok")\n')
            if boundary in ("preparing", "observed", "before-cas", "after-cas", "after-return"):
                self.assertEqual(state["consumption"]["validation_runs"], int(boundary != "preparing"))
            if boundary in ("after-cas", "after-return"):
                self.assertNotEqual(self.repo.rev_parse(DEST), self.fork)
            else:
                self.assertEqual(self.repo.rev_parse(DEST), self.fork)
        tip = self.repo.rev_parse(DEST)
        for _ in range(2):
            data = self.invoke("resume", "--run-id", target)
            self.assertEqual(data["status"], "accepted", data["detail"])
            self.assertEqual(data["consumption"]["turns"], 3)
            self.assertEqual(data["checkpoint_count"], 2)
            self.assertTrue(data["checkout_returned"])
            self.assertEqual(data["accepted"]["accepted_fork"], tip)
            self.assertEqual(self.repo.rev_parse("HEAD"), tip)
        self.assertEqual(len(self.provider.requests), 4)
        self.assertEqual(len(list(self.repo.root.glob("*.zip"))), 1)
        self.assertEqual(self.repo.text("reflog", "show", "--format=%H", DEST).splitlines(), [tip, self.fork])
        with closing(sqlite3.connect(self.env["OPENCODE_DB"])) as db:
            ids = db.execute("SELECT id FROM session_message WHERE type='user'").fetchall()
        self.assertEqual(sorted(ids), sorted((t["message"],) for t in data["turns"]))

    def uncertain(self, phase, code, reserved=0):
        self.configure()
        batch, _ = self.crash(phase, self.target)
        for _ in range(2):
            result = self.invoke("resume", "--run-id", batch)
            self.assertEqual(result["blocker"]["code"], code, result["detail"])
            self.assertEqual(result["consumption"]["turns"], reserved)
            self.assertEqual(result["possibly_billed"], phase == "PossiblyDispatched")
            self.assertEqual(self.repo.rev_parse(DEST), self.fork)
            self.assertFalse(self.provider.requests)
            self.assertEqual(len(list(self.journal.glob("b-*/turn-*/launch.json"))), int(phase != "Starting"))

    def test_no_second_generation(self):
        self.uncertain("Starting", "DIRECTED_RUNTIME_UNRECONCILED")

    def test_server_owns_lease_but_controller_lost_pid(self):
        from forksync.runtime.native import observe_process
        self.configure()
        batch, _ = self.crash("spawned", self.target)
        folder = self.journal / batch / "turn-1"
        lease = folder / "lease"

        def holder():
            ids = subprocess.check_output(["/usr/sbin/lsof", "-nP", "-t", str(lease)], text=True).splitlines()
            self.assertEqual(len(ids), 1, ids)
            observed = observe_process(int(ids[0]))
            self.assertEqual(observed.executable_realpath, Path(self.env["FORKSYNC_OPENCODE"]))
            self.assertEqual(observed.owner_uid, os.getuid())
            return observed

        owner = holder()
        try:
            for _ in range(2):
                result = self.invoke("resume", "--run-id", batch)
                self.assertEqual(result["blocker"]["code"], "DIRECTED_RUNTIME_UNRECONCILED", result["detail"])
                self.assertFalse(result["writer_released"] or result["possibly_billed"])
                self.assertFalse((folder / "launch.json").exists())
                self.assertEqual(holder(), owner)
            self.assertTrue(json.loads((folder / "stdout").read_text().splitlines()[0])["url"].startswith("http://127.0.0.1:"))
            self.assertEqual(len(self.provider.requests), 0)
            self.assertEqual(self.repo.rev_parse(DEST), self.fork)
        finally:
            if holder() == owner:
                os.kill(owner.pid, signal.SIGTERM)

    def test_empty_session_intent(self):
        self.uncertain("Session", "DIRECTED_DEADLINE")

    def test_no_resend_after_marker(self):
        self.uncertain("PossiblyDispatched", "DIRECTED_PROMPT_UNKNOWN", 1)

    def test_patch_refused_before_any_write_and_corrected_in_same_prompt(self):
        before = (self.repo.path / "directory.py").read_text()
        created = self.repo.path / "invoice"
        replacement = "def ask(path): return True"
        seen = []

        def respond(body):
            state = json.loads((self.repo.path / "node_modules/.forksync-inputs/batch-state.json").read_bytes())
            seen.append((state["turn"], state["current_commit"]))
            if len(seen) == 1:
                self.assertIn("patch", [item["function"]["name"] for item in body["tools"]])
                return ProviderReply(tool_calls=(ToolCall("invalid", "patch", dict(patchText=(
                    "*** Begin Patch\n*** Add File: invoice\n+paid\n*** Add File: directory.py\n+oops\n*** End Patch"))),))
            if len(seen) == 2:
                self.assertIn("Use Update File", str(body["messages"][-1]))
                self.assertFalse(created.exists())
                self.assertEqual((self.repo.path / "directory.py").read_text(), before)
                return ProviderReply(tool_calls=(ToolCall("correct", "patch", dict(patchText=(
                    "*** Begin Patch\n*** Add File: invoice\n+paid\n*** Update File: directory.py\n@@\n-" +
                    before.strip() + "\n+" + replacement + "\n*** End Patch"))),))
            if len(seen) == 3:
                return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                    status="continue", summary="Corrected invoice.", remaining_obligations=["Inspect invoice."],
                    blockers=[], knowledge_proposals={}, findings_addressed=[])))
            return report("hold")

        self.start(respond)
        self.env["FORKSYNC_MODEL"] = "scripted/gpt-script-model#xhigh"
        data = self.invoke(*self.args, answer="y\n")
        self.assertEqual(data["blocker"]["code"], "DIRECTED_IMPLEMENT_HOLD", data["detail"])
        draft, saved = data["checkpoints"]
        self.assertEqual(seen, [(1, draft["commit"])] * 3 + [(2, saved["commit"])])
        self.assertEqual(self.repo.rev_parse(saved["retained_ref"]), saved["commit"])
        self.assertEqual(self.repo.text("show", "HEAD:invoice"), "paid")
        self.assertEqual(self.repo.text("show", "HEAD:directory.py"), replacement)
        self.assertEqual(self.repo.text("status", "--short"), "")
        batch = self.journal / data["batch_id"]
        rows = json.loads((batch / "turn-1/messages.json").read_bytes())["data"]
        refusal, applied = [part["state"] for m in rows if m["type"] == "assistant"
                            for part in m["content"] if part["type"] == "tool"]
        self.assertEqual(refusal["error"]["type"], "permission.rejected")
        self.assertIn("*** Add File: directory.py", refusal["input"]["patchText"])
        self.assertEqual(len(applied["metadata"]["forksync"]["after"]), 2)
        for i in (1, 2):
            assert_released(self, batch / f"turn-{i}")
        self.assertEqual(self.invoke("status")["checkpoints"], data["checkpoints"])
        self.assertEqual(len(seen), 4)

    def test_native_write_and_edit_chain(self):
        file = self.repo.path / "invoice"
        calls = []

        def respond(body):
            calls.append({item["function"]["name"] for item in body["tools"]})
            if not file.exists():
                return ProviderReply(tool_calls=(ToolCall("create", "write", dict(path="invoice", content="draft\n")),))
            if file.read_bytes() == b"draft\n":
                return ProviderReply(tool_calls=(ToolCall("revise", "edit", dict(
                    path="invoice", oldString="draft", newString="paid")),))
            return report("hold")

        self.start(respond)
        data = self.invoke(*self.args, answer="y\n")
        self.assertTrue({"write", "edit"} <= calls[0])
        self.assertEqual(data["blocker"]["code"], "DIRECTED_IMPLEMENT_HOLD", data["detail"])
        self.assertEqual(data["checkpoint_count"], 2)
        self.assertEqual(file.read_bytes(), b"paid\n")
        self.assertEqual(self.repo.text("show", "HEAD:invoice"), "paid")
        self.assertIsNone(data["pending_effect"])
        self.assertTrue(data["writer_released"])

    def test_prior_bytes_must_match_the_checkpoint(self):
        target = self.repo.path / "directory.py"

        def intervene(body):
            if len(self.provider.requests) == 1:
                target.write_bytes(b"unknown prior bytes\n")
                return ProviderReply(tool_calls=(ToolCall("write", "write",
                    dict(path=target.name, content="known final bytes\n")),))
            return report()

        self.check_unknown_edit(intervene, "different Git bytes")
        self.assertEqual(target.read_bytes(), b"unknown prior bytes\n")
        self.assertEqual(self.repo.text("status", "--short"), "M directory.py")

    def test_extra_file_is_never_staged(self):
        extra = self.repo.path / "unreported"
        def intervene(body):
            if not (self.repo.path / "invoice").exists():
                return ProviderReply(tool_calls=(ToolCall("write", "write",dict(path="invoice", content="paid")),))
            extra.write_bytes(b"unknown")
            return report()

        self.check_unknown_edit(intervene, "content differs")
        self.assertEqual(extra.read_bytes(), b"unknown")
        self.assertEqual(self.repo.text("status", "--short"), "?? invoice\n?? unreported")

    def test_refused_edit_preserves_bytes_and_releases_the_writer(self):
        edited = self.repo.path / "example.txt"
        def intervene(body):
            if not edited.exists():
                return ProviderReply(tool_calls=(ToolCall("write", "write",
                    dict(path=edited.name, content="  verified\n")),))
            self.assertEqual(edited.read_bytes(), b"  verified\n")
            edited.write_bytes(b" verified\n")
            return report()
        self.check_unknown_edit(intervene, "content differs")
        self.assertEqual(self.repo.text("status", "--short"), "?? example.txt")
        self.assertEqual(edited.read_bytes(), b" verified\n")

    def check_unknown_edit(self, intervene, reason):
        self.start(intervene)
        first = self.invoke(*self.args, answer="y\n")
        assert_released(self, self.journal / first["run_id"] / "turn-1")
        for result in (first, self.invoke("resume", "--run-id", first["run_id"])):
            self.assertEqual(result["blocker"]["code"], "DIRECTED_UNKNOWN_WORK", result["detail"])
            self.assertIn(reason, result["detail"])
            self.assertTrue(result["writer_released"])
            self.assertEqual(result["checkpoint_count"], 1)
            self.assertEqual(result["consumption"]["turns"], 1)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
        self.assertEqual(self.repo.text("diff", "--cached", "--name-only"), "")
        self.assertEqual(self.repo.rev_parse(DEST), self.original[-1])
        self.assertEqual(len(self.provider.requests), 2)

    def test_provider_auth_hint_survives_restart_without_disclosure_or_replay(self):
        secret = "PRIVATE-CANARY"
        self.start(lambda _: ProviderReply(http_error=(401, "sign in expired " + secret)))
        def run(*args, answer=""):
            p = subprocess.run([self.cli, *args], cwd=self.repo.path, env=self.env, text=True,
                               input=answer, capture_output=True, timeout=100)
            self.assertEqual(p.returncode, 0 if args[0] == "status" else 3, p.stderr[-500:])
            self.assertNotIn(secret, p.stdout + p.stderr)
            self.assertIn("provider.auth", p.stdout)
            return p
        initial = run(*self.args, "--json", answer="y\n")
        self.assertIn("Verifying writer release", initial.stderr)
        first = json.loads(initial.stdout)
        assert_released(self, self.journal / first["run_id"] / "turn-1")
        run("status")
        for result in (first, json.loads(run("status", "--json").stdout),
                       json.loads(run("resume", "--run-id", first["run_id"], "--json").stdout)):
            self.assertEqual(result["blocker"]["code"], "DIRECTED_PROVIDER_AUTH", result["detail"])
            self.assertTrue(result["writer_released"] and result["possibly_billed"])
            self.assertEqual(result["consumption"]["turns"], 1)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
        self.assertEqual(self.repo.rev_parse(DEST), self.original[-1])
        self.assertEqual(len(self.provider.requests), 1)

    def test_last_green_run_still_allows_final_evidence_followup(self):
        self.repo.write("test_format.py", b'print("ok")\n')
        self.repo.write("script/n.py", RECIPE.replace(b'["tls", "approval"]', b'["format"]'))
        self.repo.commit("Exercise a stable lane")
        reviews = []

        def respond(body):
            state = json.loads((self.repo.path / "node_modules/.forksync-inputs/batch-state.json").read_bytes())
            if state["turn"] <= 2:
                return self.responding(body)
            refs = [f["ref"] for f in state["open_findings"]]
            answer = json.loads(self.responding(body).text)
            if state["role"] == "implement":
                answer.update(findings_addressed=refs)
            else:
                reviews.append((state["purpose"], state["latest_validation"]["receipt_id"]))
                if state["purpose"] == "final":
                    answer.update(verdict="findings", findings=[dict(id="format", blocking=True, runtime=True,
                        owner="format", requirement="Check output", evidence="Need line attribution",
                        required_outcome="Identify producer", decisive_verification="Check the format log",
                        observations=["ok"], operations=[dict(lane="format")])])
                else:
                    answer.update(resolved_finding_ids=refs, resolutions={ref: dict(basis="lane:format",
                        explanation="The format lane emitted ok on this candidate.") for ref in refs})
            return ProviderReply(text=json.dumps(answer))

        self.start(respond)
        self.env.update(FORKSYNC_MAX_MODEL_TURNS="5", FORKSYNC_MAX_VALIDATION_RUNS="1")
        data = self.invoke(*self.args, answer="y\n", timeout=300)
        self.assertEqual(data["status"], "accepted", data["detail"])
        self.assertEqual(data["consumption"]["validation_runs"], 1)
        self.assertEqual(data["consumption"]["turns"], 5)
        self.assertEqual(reviews, [(purpose, data["last_validation"]["receipt_id"]) for purpose in ("final", "final_followup")])
        self.assertEqual(self.repo.rev_parse(DEST), data["accepted"]["accepted_fork"])
        self.assertEqual(len(self.provider.requests), 5)
        self.assertEqual(len(list(self.repo.root.glob("*.zip"))), 1)

    def test_receipt_bound_review(self):
        self.check_upstream("same")

    def test_different_assertion_on_upstream(self):
        self.check_upstream("different")

    def test_candidate_only_failure(self):
        self.check_upstream("green")

    def check_upstream(self, upstream):
        import shutil
        repo = self.repo
        repo.switch("comparison", create_from=self.target)
        repo.write("test_format.py", b"""from pathlib import Path
if Path("script/n.py").exists():
    print("assert width == 3, observed 2")
    raise SystemExit(3)
""" + {"green": b'print("ok")', "different": b'print("assert size == 1")\nraise SystemExit(3)',
       "same": b'print("assert width == 3, observed 2")\nraise SystemExit(3)'}[upstream])
        repo.write("test_other.py", b'print("ok")\n')
        target = repo.commit("An upstream check without a fork recipe")
        repo.write("next", b"next\n")
        later = repo.commit("Future endpoint")
        repo.switch("main")
        recipe = RECIPE.replace(b'["tls", "approval"]', b'["format", "other"]').replace(
            b'exit=result.returncode,', b'seconds=0.125, exit=result.returncode,')
        repo.write("script/n.py", recipe)
        fork = repo.commit("Run two lanes")
        assessments = []

        def respond(body):
            state = json.loads((repo.path / "node_modules/.forksync-inputs/batch-state.json").read_bytes())
            if state["purpose"] not in ("comparison", "final"):
                return self.responding(body)
            check, = state["upstream_comparisons"]
            left = state["latest_validation"]["failure_excerpts"]["format"]["tail"]
            right = check["stdoutTail"]
            verdict = "reproduced" if state["purpose"] == "comparison" else "pass"
            assessments.append((state["purpose"], state["allow_inherited_preexisting"],
                                state.get("review_authorization"), left, right))
            answer = json.loads(self.responding(body).text)
            answer.update(verdict=verdict if left == right else "hold",
                          validation_assessment="Compared the same width assertion and fixture. Other lane verified."
                          if left == right else "The upstream assertion concerns a different condition.")
            return ProviderReply(text=json.dumps(answer))

        self.start(respond)
        self.args[2] = target
        checks = [dict(lane=name, argv=[shutil.which("python3"), f"test_{name}.py"], workdir=".", seconds=10)
                  for name in ("format", "other")]
        self.env.update(FORKSYNC_MAX_VALIDATION_RUNS="1", FORKSYNC_MAX_MODEL_TURNS="4",
                        FORKSYNC_PUBLIC_FAILURE_LOGS='["format","other"]', FORKSYNC_UPSTREAM_CHECKS=json.dumps(checks))
        result = self.invoke(*self.args, answer="y\n", timeout=250)
        print(upstream, result["status"], result["detail"], flush=True)
        self.assertEqual(result["consumption"]["validation_runs"], 1)
        self.assertEqual(result["validation_exit"], 1)
        self.assertEqual(result["timing"]["lanes"][0]["duration_ms"], 125)
        self.assertTrue(result["writer_released"], result)
        self.assertIsNone(result["accepted"])
        self.assertEqual(repo.rev_parse(DEST), fork)
        comparison, = result["upstream_comparisons"]
        self.assertEqual(comparison["source"]["commit"], target)
        self.assertEqual(comparison["check"]["lane"], "format")
        self.assertEqual(comparison["observation"]["exit"], 0 if upstream == "green" else 3)
        if upstream != "same":
            self.assertEqual(result["status"], "hold")
            expected = "DIRECTED_BUDGET" if upstream == "green" else "DIRECTED_ACCEPT_HOLD"
            self.assertEqual(result["blocker"]["code"], expected)
            self.assertIsNone(result["review_scope"])
            return
        self.assertEqual(result["status"], "review_required")
        self.assertIn("width", result["assessment"])
        self.assertEqual(repo.rev_parse("HEAD"), fork)
        self.assertTrue(result["checkout_returned"])
        self.assertEqual(repo.text("branch", "--show-current"), "main")
        candidate = repo.rev_parse(result["candidate_ref"])
        self.assertEqual(result["final_candidate"]["commit"], candidate)
        self.assertEqual(repo.rev_parse(candidate + "^"), target)
        resume = ["resume", "--run-id", result["run_id"]]
        scope = result["review_scope"]
        self.assertIn(scope, result["next_action"])
        for args in (["status"], resume):
            self.assertEqual(self.invoke(*args)["status"], "review_required")
        wrong = self.invoke(*resume, "--review-reproduced", "0" * 64)
        self.assertEqual(wrong["blocker"]["code"], "DIRECTED_REVIEW_SCOPE")
        self.assertEqual(len(self.provider.requests), 3)
        command = [*resume, "--review-reproduced", scope]
        stream = self.journal / result["run_id"] / comparison["observation"]["stdout"]
        original = stream.read_bytes()
        stream.write_bytes(b"edited")
        try:
            refused = self.invoke(*command)
            self.assertEqual(refused["status"], "hold")
            self.assertEqual(repo.rev_parse(DEST), fork)
            self.assertEqual(len(self.provider.requests), 3)
        finally:
            stream.write_bytes(original)
        accepted = self.invoke(*command, timeout=160)
        self.assertEqual(accepted["status"], "accepted", accepted["detail"])
        self.assertEqual(accepted["last_validation"], result["last_validation"])
        self.assertEqual(accepted["validation_exit"], 1)
        self.assertEqual(accepted["consumption"]["validation_runs"], 1)
        self.assertEqual(accepted["accepted"]["accepted_fork"], candidate)
        self.assertEqual(repo.rev_parse(DEST), candidate)
        self.assertEqual(repo.rev_parse("main"), fork)
        self.assertEqual(len(self.provider.requests), 4)
        self.assertEqual([a[:3] for a in assessments], [("comparison", False, None), ("final", True, scope)])
        self.assertEqual(len(list(repo.root.glob("*.zip"))), 1)
        self.assertEqual(self.invoke("status")["status"], "accepted")
        proposal = subprocess.run([self.cli, "run", "--deliver", "--target", later], cwd=repo.path, env=self.env,
                                  input="n\n", capture_output=True, text=True, timeout=50)
        self.assertIn("reuse exact receipt from " + result["run_id"] + ", exit 1", proposal.stderr)
        self.assertEqual(len(self.provider.requests), 4)

    def test_exactly_two_reviews_left_after_ready(self):
        self.check_completion_window("ready", 16)

    def test_do_not_buy_an_implement_that_cannot_finish(self):
        self.check_completion_window("continue", 16)

    def test_completed_hold_keeps_its_own_diagnostic_on_drift(self):
        self.check_completion_window("hold", 24)

    def check_completion_window(self, outcome, limit):
        """Same ordered proposals, edit and read-only turns as the long update."""
        self.repo.write("test_tls.py", TLS.encode())
        self.repo.write("test_approval.py", APPROVAL.encode())
        fork = self.repo.commit("Exercise the new owner and external approval")
        inputs = self.repo.path / "node_modules/.forksync-inputs"
        notes = {1: {"seams": "Policy moved to new.py"},
                 3: {"seams": "Active import", "keepers": "Reject bad inputs"},
                 4: {"keepers": "Keep trusted inputs"},
                 5: {"seams": "Approval owner", "keepers": "Deny outside writes"}}
        reads = {11: "main.py", 13: "test_tls.py", 14: "test_approval.py"}
        seen, views, errors = {}, [], []

        def decide(body):
            state = json.loads((inputs / "batch-state.json").read_bytes())
            n = state["turn"]
            if n not in seen:
                self.assertEqual(body["model"], "gpt-6.2-sol")
                self.assertEqual(state["model"]["variant"], "low")
                tools = {tool["function"]["name"] for tool in body["tools"]}
                self.assertTrue({"read", "git_source"} <= tools, tools)
                self.assertFalse({"write", "edit"} & tools, tools)
                self.assertEqual("patch" in tools, state["role"] == "implement", tools)
                budget = state["completion_budget"]
                seen[n] = state["purpose"]
                available = limit - n + 1
                route = ["implement", "readiness", "final"] if state["role"] == "implement" else (
                    ["readiness", "final"] if n == 15 else ["final"])
                summary = budget.pop("summary")
                self.assertEqual(budget, dict(available=available, minimum=len(route), path=route,
                    validation_runs_available=int(n != 16), validation_required=n != 16, shortfall=0))
                # Inspect the native request as well as the state file. History
                # alone cannot tell us what the engineer was asked this turn.
                prompt = str(body["messages"][-1]["content"])
                self.assertIn(f"Shared model reservations including this turn: {available}.", prompt)
                self.assertIn(" -> ".join(route), prompt)
                self.assertIn(summary, prompt)
                self.assertIn(f"Extra reservations beyond that path: {available - len(route)}.", prompt)
                if 1 < n <= 14:
                    self.assertEqual(state["remaining_obligations"], [f"Check input {n}"])
                if n == 14:
                    self.assertEqual([state["proposal_index"][f"K{i}"]["text"] for i in range(1, 7)],
                        ["Policy moved to new.py", "Reject bad inputs", "Active import", "Keep trusted inputs",
                         "Deny outside writes", "Approval owner"])
                    views.append(self.invoke("status", timeout=60))
                if state["role"] == "implement" and n <= 14:
                    if n in reads:
                        return ProviderReply(tool_calls=(ToolCall(f"read{n}", "read", dict(path=reads[n])),))
                    if n == 1:
                        path, content = "new.py", 'def allow(x): return x != "bad"\n'
                    else:
                        path = "test_tls.py"
                        content = TLS + "".join(f'assert allow("trusted{i}")\n' for i in range(2, n+1))
                    before = (self.repo.path / path).read_text()
                    patch = (f"*** Begin Patch\n*** Update File: {path}\n@@\n"
                             + "".join(f"-{line}\n" for line in before.splitlines())
                             + "".join(f"+{line}\n" for line in content.splitlines()) + "*** End Patch")
                    return ProviderReply(tool_calls=(ToolCall(f"fix{n}", "patch", dict(patchText=patch)),))
            if state["role"] == "implement":
                status = "ready_for_acceptance" if n == 14 and outcome == "ready" else "hold" if n == 15 else "continue"
                return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                    status=status, summary="Checked the active policy and its consumers.", findings_addressed=[],
                    remaining_obligations=[f"Check input {n+1}"] if status == "continue" else [],
                    blockers=["Missing a decisive effect"] if status == "hold" else [], knowledge_proposals=notes.get(n, {}))))
            candidate = state["final_candidate"]
            self.assertEqual(state["current_commit"], candidate["commit"])
            if n == 15:
                self.assertIsNone(state["latest_validation"])
            else:
                self.assertEqual(state["latest_validation"]["commit"], candidate["commit"])
                self.assertEqual(state["latest_validation"]["exit_code"], 0)
            return ProviderReply(text=json.dumps(dict(review_ref=state["review_ref"], purpose=state["purpose"],
                verdict="pass", findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
                resolutions={key: dict(basis="covered", explanation="Tests exercise both policy outcomes.")
                             for key in state["proposal_index"]},
                validation_assessment="Checked the active import and the positive and negative controls.")))

        def respond(body):
            try:
                return decide(body)
            except Exception as error:
                errors.append(error)
                return report("hold")

        self.start(respond)
        # Match the native patch-only tool family of this binding. The
        # provider remains scripted and cannot send any request off loopback.
        self.env.update(FORKSYNC_MAX_MODEL_TURNS=str(limit), FORKSYNC_MAX_VALIDATION_RUNS="1",
                        FORKSYNC_MODEL="scripted/gpt-6.2-sol#low")
        result = self.invoke(*self.args, answer="y\n", timeout=900)
        if errors:
            raise errors[0]
        self.assertEqual(len(views), 1, result["detail"])
        self.assertIsNone(views[0]["blocker"], views[0]["detail"])
        self.assertEqual(views[0]["consumption"]["turns"], 14)
        self.assertFalse(views[0]["writer_released"])
        self.assertEqual(views[0]["pending_effect"]["kind"], "prompt")
        expected = {"ready": 16, "continue": 14, "hold": 15}[outcome]
        self.assertEqual(list(seen), list(range(1, expected+1)), result["detail"])
        self.assertEqual(result["current_checkpoint"]["seq"], 12)
        self.assertEqual(result["consumption"]["turns"], expected)
        self.assertEqual(result["remaining_model_reservations"], limit - expected)
        self.assertEqual(result["remaining_validation_runs"], int(outcome != "ready"))
        self.assertEqual(result["consumption"]["validation_runs"], int(outcome == "ready"))
        self.assertTrue(result["writer_released"])
        self.assertIsNone(result["pending_effect"])
        self.assertEqual(self.repo.rev_parse("main"), fork)
        run = result["run_id"]
        print("Window", run, outcome, result["detail"], "requests", len(self.provider.requests), flush=True)
        if outcome == "ready":
            self.assertEqual(result["status"], "accepted", result["detail"])
            self.assertEqual(list(seen.values())[-2:], ["readiness", "final"])
            self.assertEqual(result["last_validation"]["commit"], self.repo.rev_parse(DEST))
            self.assertTrue(result["checkout_returned"])
        else:
            self.assertEqual(self.repo.rev_parse(DEST), fork)
            self.assertEqual(result["current_checkpoint"]["commit"], self.repo.rev_parse("HEAD"))
            self.assertIsNone(result["last_validation"])
            if outcome == "continue":
                self.assertEqual(result["blocker"]["code"], "DIRECTED_BUDGET")
                self.assertIn("2 model reservations available, need at least 3 (implement -> readiness -> final), short by 1", result["detail"])
                self.assertFalse((self.journal / run / "turn-15").exists())
            else:
                self.assertEqual(result["blocker"]["code"], "DIRECTED_IMPLEMENT_HOLD")
                self.assertEqual(result["implementation"]["phase"], "Complete")
                self.assertEqual(result["implementation"]["result"]["report"], "hold")
        calls = len(self.provider.requests)
        self.env["FORKSYNC_MAX_MODEL_TURNS"] = "50"  # resume cannot change the grant
        for args in (["status"], ["resume", "--run-id", run], ["status"]):
            view = self.invoke(*args, timeout=90)
            for key in ("blocker", "current_checkpoint", "authority_sha256", "last_validation", "accepted"):
                self.assertEqual(view[key], result[key], view["detail"])
            self.assertEqual(len(self.provider.requests), calls)
            self.assertTrue(view["writer_released"])
            self.assertIsNone(view["pending_effect"])
        for n in seen:
            assert_released(self, self.journal / run / f"turn-{n}")
        if outcome == "hold":
            # Alter a retained file only in this disposable fixture. Reject
            # the drift and still show why the actual last turn stopped.
            saved = self.journal / run / "turn-4/inputs/batch-state.json"
            saved.write_bytes(saved.read_bytes() + b"\n")
            changed = self.invoke("status")
            self.assertEqual(changed["blocker"]["code"], "DIRECTED_EVIDENCE_CHANGED", changed["detail"])
            self.assertEqual(changed["recorded_stop"], result["blocker"])
            self.assertIn("DIRECTED_IMPLEMENT_HOLD", changed["detail"])
            self.assertEqual(self.repo.rev_parse(DEST), fork)
            self.assertEqual(len(self.provider.requests), calls)

    def test_insufficient_allowance_before_any_request(self):
        self.start(self.responding)
        self.env.update(FORKSYNC_MAX_MODEL_TURNS="2")
        result = self.invoke(*self.args, answer="y\n")
        self.env.update(FORKSYNC_MAX_MODEL_TURNS="20")
        for view in (result, self.invoke("status"), self.invoke("resume", "--run-id", result["run_id"])):
            self.assertEqual(view["blocker"]["code"], "DIRECTED_BUDGET", view["detail"])
            self.assertIn("short by 1", view["detail"])
            self.assertEqual(view["consumption"]["turns"], 0)
            self.assertEqual(view["consumption"]["validation_runs"], 0)
            self.assertTrue(view["writer_released"])
            self.assertIsNone(view["pending_effect"])
            self.assertEqual(self.repo.rev_parse(DEST), self.original[-1])
        self.assertFalse(self.provider.requests)
        self.assertFalse(list(self.journal.glob("b-*/turn-*")))

    def test_no_repair_after_last_red_run(self):
        self.check_spending_hold(runs=1)

    def test_contradictory_child_success_cannot_trigger_repair_or_disclosure(self):
        self.check_spending_hold(runs=2, contradiction=True)

    def check_spending_hold(self, *, runs, contradiction=False):
        self.repo.write("test_format.py", b'print("diagnostic")\nraise SystemExit(3)\n')
        recipe = RECIPE.replace(b'["tls", "approval"]', b'["format"]')
        if contradiction:
            recipe = recipe.replace(b'z.writestr("commands.json"', b'commands[0].update(ok=True, test_ok=True)\n    z.writestr("commands.json"')
        self.repo.write("script/n.py", recipe)
        fork = self.repo.commit("Test one command")
        self.start(self.responding)
        self.env.update(FORKSYNC_MAX_MODEL_TURNS="6", FORKSYNC_MAX_VALIDATION_RUNS=str(runs),
                        FORKSYNC_PUBLIC_FAILURE_LOGS='["format"]')
        result = self.invoke(*self.args, answer="y\n")
        self.env.update(FORKSYNC_MAX_MODEL_TURNS="12", FORKSYNC_MAX_VALIDATION_RUNS="4")
        for attempt in range(3):
            data = self.invoke("resume", "--run-id", result["run_id"]) if attempt else result
            code = "DIRECTED_VALIDATION_INCOMPLETE" if contradiction else "DIRECTED_BUDGET"
            self.assertEqual(data["blocker"]["code"], code, data["detail"])
            self.assertIn("no continuation authorized", data["detail"])
            self.assertEqual(data["consumption"]["turns"], 2, data["detail"])
            self.assertEqual(data["consumption"]["validation_runs"], 1, data["detail"])
            self.assertTrue(data["writer_released"])
            self.assertIsNone(data["pending_effect"])
            self.assertEqual(data["final_candidate"], result["final_candidate"])
            self.assertEqual(data["current_checkpoint"], result["current_checkpoint"])
            self.assertEqual(data["last_validation"], result["last_validation"])
            self.assertEqual(self.repo.rev_parse(DEST), fork)
            self.assertEqual(len(self.provider.requests), 2)
            self.assertEqual(len(list(self.repo.root.glob("*.zip"))), 1)
            summary = data["last_validation"]
            self.assertEqual(data["validation_exit"], 1)
            self.assertEqual(summary["execution_complete"], not contradiction)
            batch = self.journal / data["run_id"]
            archive = self.repo.root / (summary["commit"] + ".zip")
            self.assertEqual((batch / summary["archive_sha256"]).read_bytes(), archive.read_bytes())
            receipt = json.loads((batch / summary["receipt_sha256"]).read_bytes())
            self.assertEqual(receipt["commands"][0]["exit"], 3)
            self.assertEqual("failure_excerpts" in receipt, not contradiction)
        with closing(sqlite3.connect(self.env["OPENCODE_DB"])) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM session_message WHERE type='user'").fetchone()[0], 2)

    def test_interrupted_receipt_does_not_authorize_repair(self):
        recipe = RECIPE.replace(b'["tls", "approval"]', b'["format"]').replace(
            b"pending=[]", b'pending=[], interrupted=2')
        self.check_interrupted(recipe, 0)

    def test_child_dies_by_signal(self):
        self.repo.write("test_format.py", b"import os, signal\nos.kill(os.getpid(), signal.SIGTERM)\n")
        self.check_interrupted(RECIPE.replace(b'["tls", "approval"]', b'["format"]'), 1)

    def test_signalled_wrapper_cannot_look_like_a_completed_nonzero_exit(self):
        # Even a complete-looking failure archive claiming 128 + SIGTERM
        # cannot establish that the wrapper returned normally.
        self.repo.write("test_format.py", b"raise SystemExit(3)\n")
        recipe = RECIPE.replace(b'["tls", "approval"]', b'["format"]').replace(
            b'code = int(any(not c["ok"] for c in commands))', b'code = 143').replace(
            b"print(archive)\nsys.exit(code)", b"print(archive, flush=True)\nimport signal\nos.kill(os.getpid(), signal.SIGTERM)")
        self.check_interrupted(recipe, -signal.SIGTERM)

    def check_interrupted(self, recipe, exit_code):
        self.repo.write("script/n.py", recipe)
        fork = self.repo.commit("Interrupt validation")
        requests = 2 if (self.repo.path / "test_format.py").exists() else 3
        self.start(self.responding)
        code = "DIRECTED_VALIDATION_INCOMPLETE" if exit_code >= 0 else "DIRECTED_VALIDATION_UNRECONCILED"
        data = self.invoke(*self.args, answer="y\n")
        for attempt in range(3):
            if attempt:
                data = self.invoke("resume", "--run-id", data["run_id"])
            self.assertEqual(data["blocker"]["code"], code, data["detail"])
            self.assertEqual(data["validation_exit"], exit_code)
            self.assertEqual(data["writer_released"], exit_code >= 0)
            self.assertEqual(data["consumption"]["validation_runs"], 1)
            self.assertEqual(len(self.provider.requests), requests)
            self.assertEqual(self.repo.rev_parse(DEST), fork)
            self.assertEqual(len(list(self.repo.root.glob("*.zip"))), 1)

    def test_no_relaunch_without_wait(self):
        self.configure()
        self.env["FORKSYNC_MAX_VALIDATION_RUNS"] = "1"
        batch, _ = self.crash("launch_possible", self.target)
        for _ in range(2):
            result = self.invoke("resume", "--run-id", batch)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_EXIT_LOST")
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertFalse(result["writer_released"])
            self.assertEqual(self.repo.rev_parse(DEST), self.fork)
            self.assertFalse(list(self.repo.root.glob("*.zip")))
        self.assertEqual(len(self.provider.requests), 3)

    def test_ctrl_c_during_an_authenticated_edit(self):
        self.stopped_edit("operator stop")

    def test_active_allowance_expires_during_an_authenticated_edit(self):
        self.stopped_edit("turn deadline expired")

    def stopped_edit(self, reason):
        waiting, release = threading.Event(), threading.Event()

        def respond(body):
            if not (self.repo.path / "retained").exists():
                return ProviderReply(tool_calls=(ToolCall("write", "write",
                    dict(path="retained", content="unfinished work\n")),))
            waiting.set()
            release.wait(50)
            return report()

        self.start(respond)
        if reason == "turn deadline expired":
            self.env["FORKSYNC_ACTIVE_SECONDS"] = "25"
        with subprocess.Popen([self.cli, *self.args, "--json"], cwd=self.repo.path, env=self.env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
            try:
                process.stdin.write("y\n")
                process.stdin.flush()
                self.assertTrue(waiting.wait(50))
                if reason == "operator stop":
                    process.send_signal(signal.SIGINT)
                out, err = process.communicate(timeout=45)
                self.assertEqual(process.returncode, 3, err[-900:] + out[-600:])
            finally:
                release.set()
                if process.poll() is None:
                    process.kill()
                    process.communicate(timeout=5)
        first = json.loads(out)
        self.assertEqual(first["implementation"]["stopReason"], reason, first["detail"])
        self.assertEqual(first["implementation"]["cancellations"], {"session": first["implementation"]["session"]})
        for _ in range(2):
            resumed = self.invoke("resume", "--run-id", first["run_id"])
            self.assertEqual(resumed["blocker"]["code"], "DIRECTED_TURN_STOPPED", resumed["detail"])
            self.assertTrue(resumed["writer_released"])
            self.assertEqual(resumed["consumption"]["turns"], 1)
            self.assertEqual((self.repo.path / "retained").read_text(), "unfinished work\n")
            self.assertEqual(self.repo.rev_parse(DEST), self.original[-1])
        self.assertEqual(len(self.provider.requests), 2)

    def test_interrupt_reply_lost_with_live_descendant(self):
        cp = os.environ.get("FORKSYNC_CRASH_CLASSPATH")
        if not cp:
            self.skipTest("requires Test/fullClasspath with the test-only crash controller")
        live = self.repo.root / "descendant"
        self.repo.write("probe.py", b"""import subprocess, sys
subprocess.run([sys.executable, "-c", "import time,os,pathlib; pathlib.Path('../descendant').write_text(str(os.getpid())); time.sleep(35)"])
""")
        before = self.repo.commit("Test interruption")
        def respond(body):
            if not (self.repo.path / "retained").exists():
                return ProviderReply(tool_calls=(ToolCall("write", "write",
                    dict(path="retained", content="unfinished work\n")),))
            if not live.exists():
                return ProviderReply(tool_calls=(ToolCall("probe", "shell",
                    dict(command="python3 probe.py", description="Check the active child")),))
            return report()

        self.start(respond)
        self.env["FORKSYNC_FOCUSED_COMMANDS"] = '["python3 probe.py"]'
        args = ["java", "--enable-native-access=ALL-UNNAMED", "--sun-misc-unsafe-memory-access=allow",
                "-cp", cp, "forksync.CrashController", "interrupt-sent", self.target]
        with subprocess.Popen(args, cwd=self.repo.path, env=self.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as process:
            try:
                process.stdin.write("y\n")
                process.stdin.flush()
                until = time.monotonic() + 55
                while process.poll() is None and not live.exists() and time.monotonic() < until:
                    time.sleep(.05)
                self.assertTrue(live.exists(), "approved foreground command did not start its child")
                pid = int(live.read_text())
                os.kill(pid, 0)
                process.send_signal(signal.SIGINT)
                out, err = process.communicate(timeout=25)
                self.assertEqual(process.returncode, 77, err[-900:] + out[-600:])
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate(timeout=5)
        first = self.invoke("status")
        self.assertEqual(first["implementation"]["stopReason"], "operator stop", first["detail"])
        self.assertEqual(first["implementation"]["cancellations"], {"session": first["implementation"]["session"]})
        for _ in range(2):
            resumed = self.invoke("resume", "--run-id", first["run_id"])
            self.assertEqual(resumed["blocker"]["code"], "DIRECTED_TURN_STOPPED", resumed["detail"])
            self.assertTrue(resumed["writer_released"])
            self.assertEqual(resumed["implementation"]["cancellations"], first["implementation"]["cancellations"])
            self.assertEqual(resumed["implementation"]["phase"], "Complete")
            self.assertIsNone(resumed["pending_effect"])
            self.assertEqual(resumed["consumption"]["validation_runs"], 0)
            self.assertEqual(resumed["consumption"]["turns"], 1)
            self.assertEqual(self.repo.git("show", "HEAD:retained").stdout, b"unfinished work\n")
            self.assertEqual((self.repo.path / "retained").read_text(), "unfinished work\n")
            self.assertEqual(self.repo.rev_parse(DEST), before)
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)
        self.assertEqual(len(self.provider.requests), 2)

    def test_archive_survives_without_controller_wait(self):
        ready, release = self.repo.root / "written", self.repo.root / "release"
        recipe = RECIPE.replace(b'["tls", "approval"]', b'["format"]').replace(b"print(archive)", b"""print(archive, flush=True)
import time
parent = Path.cwd().parent
(parent / 'written').touch()
while not (parent / 'release').exists():
    time.sleep(.05)
""")
        self.repo.write("script/n.py", recipe)
        fork = self.repo.commit("Archive before process exit")
        self.start(self.responding)
        with subprocess.Popen([self.cli, *self.args, "--json"], cwd=self.repo.path, env=self.env, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as process:
            try:
                process.stdin.write("y\n")
                process.stdin.flush()
                until = time.monotonic() + 120
                while not ready.exists() and process.poll() is None and time.monotonic() < until:
                    time.sleep(.1)
                self.assertTrue(ready.exists(), "wrapper did not finish writing its archive")
                process.kill()
                process.communicate(timeout=10)
                state = self.invoke("status")
                self.assertEqual(state["validation_phase"], "launch_possible")
                self.assertIsNone(state["validation_exit"])
            finally:
                release.touch()
                if process.poll() is None:
                    process.kill()
                    process.communicate(timeout=5)
        for _ in range(2):
            result = self.invoke("resume", "--run-id", state["run_id"])
            self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_EXIT_LOST", result["detail"])
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertIsNone(result["last_validation"])
            self.assertEqual(self.repo.rev_parse(DEST), fork)
        self.assertEqual(len(list(self.repo.root.glob("*.zip"))), 1)
        self.assertEqual(len(self.provider.requests), 3)

    def test_reserved_turn_never_dispatches_while_peer_active(self):
        waiting, release = threading.Event(), threading.Event()

        def respond(body):
            if "peer-script" in json.dumps(body):
                waiting.set()
                release.wait(50)
            return ProviderReply(text="done")

        self.start(respond)
        self.env["FORKSYNC_QUIET_SECONDS"] = "15"
        batch, state = self.crash("Prepared", self.target)
        turn = state["implementation"]
        root = self.journal / batch / "turn-1"
        client = NativeHTTPClient(password=(root / "password").read_text(),
            port=turn["generation"]["port"], deadline_seconds=10, max_response_bytes=1 << 20)
        peer, mid = "ses_" + uuid4().hex, "msg_" + uuid4().hex
        (self.repo.root / "other").mkdir()
        client.create_session(session_id=peer, location=self.repo.root / "other", agent="build",
            model=dict(providerID="scripted", id="script-model", variant="xhigh"), permissions=[])
        try:
            client.prompt(peer, text="peer-script", message_id=mid)
            self.assertTrue(waiting.wait(10))
            held = self.invoke("resume", "--run-id", batch)
            self.assertFalse(held["possibly_billed"], held["detail"])
            self.assertEqual(held["consumption"]["turns"], 1)
            self.assertIn(peer, held["implementation"]["lastBusy"]["sessions"])
            self.assertEqual(held["implementation"]["cancellations"], {})
            self.assertEqual(client.get_session(peer)["id"], peer)
        finally:
            release.set()
        client.wait(peer, deadline_seconds=15)
        for _ in range(2):
            stopped = self.invoke("resume", "--run-id", batch)
            self.assertTrue(stopped["writer_released"], stopped["detail"])
            self.assertEqual(stopped["blocker"]["code"], "DIRECTED_DEADLINE")
            self.assertFalse(stopped["possibly_billed"])
        with closing(sqlite3.connect(self.env["OPENCODE_DB"])) as db:
            ids = db.execute("SELECT id FROM session_message WHERE type='user'").fetchall()
        self.assertEqual(ids, [(mid,)])
        self.assertEqual(len(self.provider.requests), 1)

    def test_paginated_history_and_denied_shell(self):
        def respond(body):
            index = len(self.provider.requests)
            if index == 1:
                return ProviderReply(tool_calls=(ToolCall("denied", "shell",
                    dict(command="grep -x other shared", description="Deliberately outside grant")),))
            if index <= 201:
                return ProviderReply(tool_calls=(ToolCall("r" + str(index), "read", dict(path="shared")),))
            return report("hold")

        self.start(respond)
        self.env.update(FORKSYNC_FOCUSED_COMMANDS='["grep -x generation shared"]', FORKSYNC_MAX_MODEL_TURNS="3")
        result = subprocess.run([self.cli, *self.args, "--json"], cwd=self.repo.path, env=self.env,
                                text=True, capture_output=True, input="y\n", timeout=360)
        self.assertEqual(result.returncode, 3, result.stderr[-500:])
        outcome = json.loads(result.stdout)
        self.assertEqual(outcome["blocker"]["code"], "DIRECTED_IMPLEMENT_HOLD", outcome["detail"])
        self.assertEqual(outcome["consumption"]["turns"], 1)
        self.assertEqual(len(self.provider.requests), 202)
        root = self.journal / outcome["run_id"] / "turn-1"
        rows = json.loads((root / "messages.json").read_bytes())["data"]
        with closing(sqlite3.connect(self.env["OPENCODE_DB"])) as db:
            ids = db.execute("SELECT id FROM session_message WHERE session_id=? ORDER BY seq",
                             (outcome["implementation"]["session"],)).fetchall()
        self.assertGreater(len(ids), 200)
        self.assertEqual([(r["id"],) for r in rows], ids)
        self.assertEqual(len(ids), len(set(ids)))
        shells = [p for r in rows if r["type"] == "assistant" for p in r["content"] if p.get("name") == "shell"]
        self.assertEqual([p["state"]["status"] for p in shells], ["error"])
        self.assertEqual(self.invoke("status")["blocker"]["code"], "DIRECTED_IMPLEMENT_HOLD")
        self.assertEqual(self.repo.rev_parse(DEST), self.original[-1])


@unittest.skipUnless(os.environ.get("FORKSYNC_CRASH_CLASSPATH"), "requires the isolated Scala Test classpath")
class ExternalOwnership(unittest.TestCase):
    def test_scala_borrows_a_lock_from_another_process(self):
        import fcntl

        with DisposableRepository() as repo:
            repo.write("readme", b"External lock control\n")
            repo.commit("Owner")
            folder = repo.path / ".git/forksync"
            folder.mkdir()
            path = folder / "controller.lock"
            path.touch()

            def contents():
                return {p: p.read_bytes() for p in repo.path.rglob("*") if p.is_file()}
            original = contents()

            def trial(held):
                result = subprocess.run(["java", "--enable-native-access=ALL-UNNAMED", "--sun-misc-unsafe-memory-access=allow",
                    "-cp", os.environ["FORKSYNC_CRASH_CLASSPATH"], "org.scalatest.tools.Runner", "-oW",
                    "-s", "forksync.ControllerContracts"], env=dict(os.environ, FORKSYNC_PROVIDED_CHECKOUT=str(repo.path)),
                    text=True, capture_output=True, timeout=100)
                output = result.stdout + result.stderr
                expected = "observe the externally held lock and leave it with its owner"
                self.assertIn(expected, output, output[-800:])
                self.assertIn("canceled 0", output)
                self.assertEqual(result.returncode == 0, held, output[-1000:])
                if not held:
                    self.assertIn(expected + " *** FAILED", output)
                    self.assertIn("failed 1,", output)
                self.assertEqual(contents(), original)

            with path.open("r+") as writer:
                fcntl.flock(writer, fcntl.LOCK_EX)
                trial(True)
                with path.open("r") as verifier, self.assertRaises(BlockingIOError):
                    fcntl.flock(verifier, fcntl.LOCK_EX | fcntl.LOCK_NB)
            trial(False)
