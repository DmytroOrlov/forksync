"""Opt-in ABI controls. Both controllers operate only on this test's repositories."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from threading import Event
import time
import unittest

from tests.directed.test_scala_delivery import DEST, RECIPE, cleanup, fixture, profile
from tests.directed.test_scala_native_controls import report
from tests.support.git_fixture import DisposableRepository
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider, ToolCall


@unittest.skipUnless(os.getenv("FORKSYNC_NATIVE_TEST") and os.getenv("FORKSYNC_SCALA_TEST"),
                     "requires trusted native OpenCode and the current Scala CLI")
class PriorJournal(unittest.TestCase):
    def setUp(self):
        self.current = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        self.repo = self.enterContext(DisposableRepository())
        _, _, self.first, self.second = fixture(self.repo)
        self.repo.write("script/n.py", RECIPE.replace(b'["tls", "approval"]', b'["ok"]'))
        self.repo.write("test_ok.py", b'print("ok")\n')
        self.fork = self.repo.commit("Exercise a native command")
        self.journal = self.repo.path / ".git/forksync-directed"
        self.db = self.journal / "state.db"
        self.read_sources = False
        self.release = Event()
        self.provider = self.enterContext(ScriptedProvider(self.respond))
        self.env = profile(self.repo, self.provider)
        self.addCleanup(cleanup, self.journal, self.env)
        self.addCleanup(self.release.set)
        self.run_args = ["run", "--target", self.first, "--series", "single"]

    def respond(self, body):
        inputs = self.repo.path / "node_modules/.forksync-inputs"
        state = json.loads((inputs / "batch-state.json").read_bytes())
        if state["role"] == "implement":
            if self.read_sources and len(self.provider.requests) == 1:
                return ProviderReply(tool_calls=(ToolCall("read_guide", "read", dict(path="docs/./fork/keepers.md")),))
            self.release.wait(60)
            return report()
        return ProviderReply(text=json.dumps(dict(review_ref=state["review_ref"], purpose=state["purpose"],
            verdict="pass", findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
            validation_assessment="Inspect one command.")))

    def invoke(self, cli, args, expected):
        proc = subprocess.run([cli, *args, "--json"], cwd=self.repo.path, env=self.env,
                              input="y\n" if args[0] == "run" else "", text=True, capture_output=True, timeout=360)
        try:
            result = json.loads(proc.stdout)
        except ValueError:
            self.fail(f"invalid CLI response, exit {proc.returncode} {proc.stderr[-1000:]} {proc.stdout[-600:]}")
        self.assertEqual(proc.returncode, expected, (result.get("blocker"), result.get("detail"), proc.stderr[-1000:]))
        return result

    def stop_after(self, cli, args, point):
        # Observe commits from another process. Never rewrite a journal to
        # simulate the writer we are trying to qualify.
        with subprocess.Popen([cli, *args, "--json"], cwd=self.repo.path, env=self.env, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            try:
                if args[0] == "run":
                    proc.stdin.write(b"y\n")
                    proc.stdin.flush()
                deadline = time.monotonic() + 180
                while proc.poll() is None and time.monotonic() < deadline:
                    time.sleep(.01)
                    if not self.db.exists():
                        continue
                    with closing(sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)) as db:
                        row = db.execute("SELECT batch_id,next_operation,details_json FROM batches").fetchone()
                    if not row:
                        continue
                    batch, op, details = row
                    state = json.loads(details)
                    phases = state["delivery"]["validations"]
                    if point in (op, state.get("implementation", {}).get("phase"), phases[-1]["phase"] if phases else ""):
                        return ["resume", "--run-id", batch]
            finally:
                if proc.poll() is None:
                    proc.kill()
                out, err = proc.communicate(timeout=10)
        self.fail(f"missed {point} {out[-500:]} {err[-600:]}")

    def snapshot(self):
        return hashlib.sha256(self.db.read_bytes()).hexdigest(), self.repo.text("show-ref"), len(self.provider.requests)

    def assert_readable(self, result, code):
        before = self.snapshot()
        resume = ["resume", "--run-id", result["run_id"]]
        for args in (["status"], resume, resume):
            data = self.invoke(self.current, args, 0 if args[0] == "status" else code)
            self.assertIsNone(data["blocker"], data["detail"])
            for name in ("status", "authorization", "authority_sha256", "current_checkpoint"):
                self.assertEqual(data[name], result[name])
        self.assertEqual(before, self.snapshot())

    @unittest.skipUnless(os.getenv("FORKSYNC_SCALA_PREVIOUS"), "requires a Scala CLI built at 49f0b20")
    def test_pre_index_delivery(self):
        old = os.environ["FORKSYNC_SCALA_PREVIOUS"]
        args = [*self.run_args, "--deliver"]
        for point in ["Prepared", "Acknowledged", "shape", "preparing", "observed", "linked"]:
            args = self.stop_after(old, args, point)
            if point == "Acknowledged":
                self.release.set()
            before = self.snapshot()
            for probe in (["status"], args, args):
                hold = self.invoke(self.current, probe, 0 if probe[0] == "status" else 3)
                self.assertEqual(hold["blocker"]["code"], "DIRECTED_HISTORICAL_DELIVERY", hold["detail"])
                self.assertEqual(hold["run_id"], args[-1])
            self.assertEqual(self.snapshot()[:2], before[:2])
            self.assertEqual(self.repo.rev_parse(DEST), self.fork)
        accepted = self.invoke(old, args, 0)
        self.assertEqual(len(self.provider.requests), 3)
        self.assert_readable(accepted, 0)
        updated = self.invoke(self.current, ["run", "--target", self.second, "--deliver"], 0)
        self.assertEqual(updated["accepted_upstream"], self.first)
        self.assertEqual(updated["accepted_fork"], accepted["accepted"]["accepted_fork"])
        self.assertEqual(len(self.provider.requests), 6)

    @unittest.skipUnless(os.getenv("FORKSYNC_SCALA_PREVIOUS"), "requires a Scala CLI built at 49f0b20")
    def test_pre_index_draft(self):
        self.assert_readable(self.invoke(os.environ["FORKSYNC_SCALA_PREVIOUS"], self.run_args, 1), 1)

    @unittest.skipUnless(os.getenv("FORKSYNC_SCALA_PREVIOUS"), "requires a Scala CLI built at 49f0b20")
    def test_pre_index_implementation(self):
        self.release.set()
        result = self.invoke(os.environ["FORKSYNC_SCALA_PREVIOUS"], [*self.run_args, "--implement"], 1)
        self.assert_readable(result, 1)
        self.assertEqual(len(self.provider.requests), 1)

    @unittest.skipUnless(os.getenv("FORKSYNC_SCALA_BEFORE_BUDGET"), "requires the CLI built at fb7eed9")
    def test_old_proposal_order_still_rejects_replay_and_preserves_the_original_stop(self):
        inputs = self.repo.path / "node_modules/.forksync-inputs/batch-state.json"
        observed = set()

        def answer(_):
            turn = json.loads(inputs.read_bytes())["turn"]
            if turn == 3:
                return report("hold")
            if turn not in observed:
                observed.add(turn)
                return ProviderReply(tool_calls=(ToolCall(f"read{turn}", "read",
                    dict(path="main.py" if turn == 1 else "new.py")),))
            notes = {"seams": "Active owner", "keepers": "Keep its check"} if turn == 1 else {}
            return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                status="continue", summary="Inspected an import.", remaining_obligations=["Inspect its owner."],
                blockers=[], knowledge_proposals=notes, findings_addressed=[])))

        self.provider.responder = answer
        old = self.invoke(os.environ["FORKSYNC_SCALA_BEFORE_BUDGET"], [*self.run_args, "--deliver"], 3)
        self.assertEqual(old["blocker"]["code"], "DIRECTED_IMPLEMENT_HOLD", old["detail"])
        self.assertEqual(old["implementation"]["phase"], "Complete")
        # Public usage includes the active reservation. The journal appends
        # only successful turns, so replay must also verify the active one.
        self.assertEqual([t["result"] for t in old["turns"]], ["continue", "continue", "hold"])
        with closing(sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)) as db:
            persisted = json.loads(db.execute("SELECT details_json FROM batches WHERE batch_id=?",
                                               (old["run_id"],)).fetchone()[0])
        self.assertEqual(len(persisted["delivery"]["turns"]), 2)
        self.assertEqual(persisted["implementation"]["message"], old["turns"][-1]["message"])
        self.assertEqual(persisted["implementation"]["phase"], "Complete")
        calls = len(self.provider.requests)
        for args in (["status"], ["resume", "--run-id", old["run_id"]], ["status"]):
            current = self.invoke(self.current, args, 0 if args[0] == "status" else 3)
            self.assertEqual(current["blocker"]["code"], "DIRECTED_DELIVERY_UNVERIFIED", current["detail"])
            self.assertEqual(current["recorded_stop"], old["blocker"])
            self.assertIn("DIRECTED_IMPLEMENT_HOLD", current["detail"])
            self.assertEqual(current["authority_sha256"], old["authority_sha256"])
            self.assertEqual(current["current_checkpoint"], old["current_checkpoint"])
            self.assertTrue(current["writer_released"])
            self.assertIsNone(current["pending_effect"])
            self.assertEqual(len(self.provider.requests), calls)
        self.assertEqual(self.repo.rev_parse(DEST), self.fork)

    @unittest.skipUnless(os.getenv("FORKSYNC_SCALA_BEFORE_BUDGET"), "requires the CLI built at fb7eed9")
    def test_old_readiness_without_final_reservation(self):
        self.env.update(FORKSYNC_MAX_MODEL_TURNS="2", FORKSYNC_MAX_VALIDATION_RUNS="1")
        self.release.set()
        old = self.invoke(os.environ["FORKSYNC_SCALA_BEFORE_BUDGET"], [*self.run_args, "--deliver"], 3)
        self.assertEqual([t["result"] for t in old["turns"]], ["ready_for_acceptance", "pass"])
        self.env["FORKSYNC_MAX_MODEL_TURNS"] = "20"
        for args in (["status"], ["resume", "--run-id", old["run_id"]], ["status"]):
            result = self.invoke(self.current, args, 0 if args[0] == "status" else 3)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_BUDGET", result["detail"])
            self.assertEqual(result["authority_sha256"], old["authority_sha256"])
            self.assertEqual(result["final_candidate"], old["final_candidate"])
            self.assertEqual(result["remaining_model_reservations"], 0)
            self.assertEqual(result["remaining_validation_runs"], 1)
            self.assertIsNone(result["pending_effect"])
            self.assertTrue(result["writer_released"])
        self.assertFalse(list(self.repo.root.glob("*.zip")))
        self.assertEqual(self.repo.rev_parse(DEST), self.fork)
        self.assertEqual(len(self.provider.requests), 2)

    @unittest.skipUnless(os.getenv("FORKSYNC_SCALA_REVIEWED"), "requires a Scala CLI built at 2ebc9f5")
    def test_indexed_reservation(self):
        self.env["FORKSYNC_MAX_MODEL_TURNS"] = "3"
        args = self.stop_after(os.environ["FORKSYNC_SCALA_REVIEWED"], [*self.run_args, "--deliver"], "Prepared")
        self.assertFalse(self.provider.requests)
        approval = self.invoke(self.current, ["status"], 0)["authority_sha256"]
        self.env.update(FORKSYNC_MAX_MODEL_TURNS="1", FORKSYNC_PUBLIC_FAILURE_LOGS='["ok"]')
        self.release.set()
        for _ in range(2):
            done = self.invoke(self.current, args, 0)
            self.assertEqual(done["authority_sha256"], approval)
            self.assertEqual(len(self.provider.requests), 3)

    @unittest.skipUnless(os.getenv("FORKSYNC_SCALA_REVIEWED"), "requires a Scala CLI built at 2ebc9f5")
    def test_reserved_unsent_repair_after_last_red(self):
        old = os.environ["FORKSYNC_SCALA_REVIEWED"]
        self.repo.write("test_ok.py", b"raise SystemExit(3)\n")
        fork = self.repo.commit("Exercise a released red lane")
        self.env["FORKSYNC_MAX_VALIDATION_RUNS"] = "1"
        self.release.set()
        args = self.stop_after(old, [*self.run_args, "--deliver"], "linked")
        args = self.stop_after(old, args, "Prepared")
        for _ in range(2):
            held = self.invoke(self.current, args, 3)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_BUDGET", held["detail"])
            self.assertTrue(held["writer_released"])
            self.assertFalse(held["implementation"]["sent"])
            self.assertEqual(held["consumption"]["turns"], 3)
            self.assertEqual(held["consumption"]["validation_runs"], 1)
            self.assertEqual(held["last_validation"]["exit_code"], 1)
            self.assertEqual(len(self.provider.requests), 2)
            self.assertEqual(self.repo.rev_parse(DEST), fork)

    @unittest.skipUnless(os.getenv("FORKSYNC_SCALA_REVIEWED"), "requires a Scala CLI built at 2ebc9f5")
    def test_indexed_source_observation(self):
        self.release.set()
        self.read_sources = True
        args = self.stop_after(os.environ["FORKSYNC_SCALA_REVIEWED"], [*self.run_args, "--deliver"], "shape")
        with closing(sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)) as db:
            details, = db.execute("SELECT details_json FROM batches").fetchone()
            observed = json.loads(details)["delivery"]["turns"][0]["result"]["observations"]
        self.assertEqual(len(observed), 1)
        self.assertEqual(len(self.provider.requests), 2)
        for _ in range(2):
            done = self.invoke(self.current, args, 0)
            self.assertEqual(done["status"], "accepted", done["detail"])
            self.assertEqual(len(self.provider.requests), 4)
