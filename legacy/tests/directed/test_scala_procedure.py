"""One real native writer and an offline disposable package. No operator profile."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import unittest

from tests.directed.test_scala_delivery import (
    APPROVAL, DEST, RECIPE, TLS, assert_released, cleanup, fixture, metadata, profile,
)
from tests.support.git_fixture import DisposableRepository
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider, ToolCall

LINT = ("oxlint && ast-grep scan --rule script/ast-grep/dialog-size.yml packages && "
        "bun script/check-greys.ts && bun run --cwd packages/core script/provider-packages.ts --check")
UPDATED = LINT.replace("packages/core", "packages/ai script/providers.ts --check && bun run --cwd packages/core")
PLAN = b'''if sys.argv[1:] == ["--quick"]:
    assert Path(__file__).parent != Path.cwd() / "script"
    assert not subprocess.check_output(["git","status","--porcelain"])
    assert json.loads(Path("package.json").read_bytes())["scripts"] == {"lint": %s}, "Reviewed entrypoint changed: package.json (scripts: lint)"
    print("Preflight only. No tests run.")
    sys.exit(0)
assert sys.argv[1:] == []
formatter = Path(os.environ["RUSTFMT_BIN"])
tools = dict(rustfmt=dict(path=str(formatter),sha256=hashlib.sha256(formatter.read_bytes()).hexdigest()))
'''
BODY = RECIPE.replace(b"head, tree =", PLAN % json.dumps(LINT).encode() + b"head, tree =").replace(
    b"dict(source=source, exit=code", b"dict(tools=tools, source=source, exit=code")
GENERATOR = rb'''import { realpathSync } from "node:fs"
if (realpathSync(Bun.which("rustfmt")) !== process.env.RUSTFMT_BIN) throw Error("wrong formatter")
const input = await Bun.file("../new.py").text()
const content = input.includes("bad") ? "fn main(){println!(\"ok\")}" : "fn main(){}"
await Bun.write("client.rs", content)
const fmt = Bun.spawnSync(["rustfmt","--edition","2024","client.rs"])
if (fmt.exitCode !== 0) throw Error("formatter")
console.log("formatted client")
'''
LOCK = b'''{"lockfileVersion":2,"configVersion":1,"workspaces":{"":{"name":"example"},"pkg":{"name":"pkg"}},
"packages":{"pkg":["pkg@workspace:pkg"]}}'''
CHECK = '''import os, subprocess
from pathlib import Path
old = Path("pkg/client.rs").read_bytes()
subprocess.run([os.environ["BUN_BIN"], "run", "generate"], cwd="pkg", check=True,
               env=dict(os.environ,PATH=str(Path(os.environ["RUSTFMT_BIN"]).parent)+":"+os.environ["PATH"]))
assert Path("pkg/client.rs").read_bytes() == old
'''


@unittest.skipUnless(os.environ.get("FORKSYNC_NATIVE_TEST") and os.environ.get("FORKSYNC_SCALA_TEST"),
                     "requires isolated native OpenCode, Scala, Bun and rustfmt")
class ScalaProcedure(unittest.TestCase):
    def setup_package(self, generator=GENERATOR):
        self.cli = os.environ["FORKSYNC_SCALA_TEST"]
        repo = self.repo = self.enterContext(DisposableRepository())
        self.inputs = repo.path / "node_modules/.forksync-inputs"
        self.journal = repo.path / ".git/forksync-directed"
        self.files = {
            "package.json": json.dumps(dict(name="example", workspaces=["pkg"], scripts=dict(lint=UPDATED))).encode(),
            "pkg/package.json": b'{"name":"pkg","scripts":{"generate":"bun run gen.js","registry":"exit 90"}}',
            "pkg/gen.js": generator,
        }
        for path, data in self.files.items():
            repo.write(path, data)
        repo.write("bun.lock", LOCK)
        repo.write("pkg/client.rs", b"<<<<<<< before\n=======\n>>>>>>> after\n")
        _, self.refs, self.target, _ = fixture(repo, BODY)
        self.errors = []
        self.visited = []

        def respond(body):
            try:
                state = json.loads((self.inputs / "batch-state.json").read_bytes())
                n = state["turn"]
                fresh = n not in self.visited
                self.visited.append(n)
                return self.decide(body, state, n, fresh)
            except Exception as error:
                self.errors.append(error)
                return ProviderReply(text="Fixture assertion failed.")

        self.provider = self.enterContext(ScriptedProvider(respond))
        self.env = profile(repo, self.provider)
        self.addCleanup(cleanup, self.journal, self.env)
        tools = {key: os.environ.get(key) or shutil.which(key[:-4].lower()) for key in
                 ("BUN_BIN", "RUSTFMT_BIN", "NODE_BIN", "BASH_BIN")}
        grant = dict(workdir="pkg", inputs={k: hashlib.sha256(v).hexdigest() for k,v in self.files.items()},
                     outputs=["pkg/client.rs"], signals=["formatted client"], lanes=["tls","approval"])
        self.env.update(FORKSYNC_PROCEDURE=json.dumps(grant,sort_keys=True), FORKSYNC_TOOL_PATHS=json.dumps(tools),
                        FORKSYNC_MAX_VALIDATION_RUNS="1", FORKSYNC_TURN_SECONDS="90")
        self.launch = ["run", "--target", self.target, "--deliver"]

    @staticmethod
    def report(status, **extra):
        return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1", status=status,
            summary="Review the generated guard.", knowledge_proposals={}, findings_addressed=[],
            remaining_obligations=["Inspect results."] if status == "continue" else [],
            blockers=["Stop fixture."] if status == "hold" else [], **extra)))

    def decide(self, body, state, n, fresh):
        self.assertEqual(state["reference_series"], [] if getattr(self,"single",False) else self.refs)
        self.assertEqual(state["approved_commands"], [])
        # The generator and the full recipe share the approved executable.
        # This must be visible before asking for the first operation. No
        # full execution can be inferred from the binding or the quick plan.
        tools = json.loads(self.env["FORKSYNC_TOOL_PATHS"])
        expected = {}
        for key in ("BUN_BIN", "RUSTFMT_BIN"):
            path = Path(tools[key]).resolve(strict=True)
            expected[key] = dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(state.get("procedure_tools"), expected)
        self.assertNotIn("--prepare", str(body["messages"]))
        if state["role"] == "implement":
            self.assertIn("automatic preflight", str(body["messages"]))
            self.assertIsNone(state["latest_validation"])
        self.assertLess(list(state).index("remaining_obligations"), list(state).index("procedure_results"))
        self.assertLess(list(state).index("procedure_tools"), list(state).index("procedure_results"))
        if hasattr(self, "checks"):
            self.assertIn("node_modules/.forksync-inputs/project-checks.md", str(body["messages"]))
            self.assertEqual((self.inputs / "project-checks.md").read_bytes(), self.checks)
        if state["role"] == "accept":
            self.assertNotIn("edit", [p["action"] for p in state["permissions"] if p["effect"]=="allow"])
            self.assertTrue(state["procedure_results"][-1]["passed"])
            self.assertEqual(state["procedure_results"][-1]["source"]["commit"], state["current_commit"])
            self.assertEqual(state["purpose"], "readiness" if n == 4 else "final")
            self.assertEqual(bool(state["latest_validation"]), n == 5)
            if n == 5:
                self.assertEqual(state["latest_validation"].get("tools"), {"rustfmt": expected["RUSTFMT_BIN"]})
            self.assertEqual((self.inputs / "changes.patch").read_bytes().count(b"Actual parent-to-child "), 5)
            return ProviderReply(text=json.dumps(dict(review_ref=state["review_ref"], purpose=state["purpose"],
                verdict="pass", findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
                validation_assessment="Reviewed the five actual parent diffs and pinned checks.", resolutions={})))
        prompt = str(body["messages"])
        # Discover request syntax from the rendered prompt as a provider must.
        operations = re.findall(r'"(operation)":"([a-z]+)"', prompt)
        self.assertTrue(operations, prompt[-1500:])
        if n == 1:
            if fresh and hasattr(self,"edit"):
                if self.edit:
                    return ProviderReply(tool_calls=(ToolCall("alter","write",dict(path=self.edit[0],content=self.edit[1])),))
            elif fresh:
                return ProviderReply(tool_calls=tuple(ToolCall("edit"+str(i), "write", dict(path=k,content=v))
                    for i,(k,v) in enumerate([("new.py",'def allow(x): return x != "bad"\n'),
                                              ("test_tls.py",TLS+CHECK),("test_approval.py",APPROVAL)])))
            script = json.loads(self.env["FORKSYNC_PROCEDURE"]).get("script","generate")
            self.assertIn(f"bun run {script} in pkg", prompt)
            return self.report("continue", **dict([operations[0]]),progress_evidence=["Edited guard."])
        if self.stop:
            return self.report("hold")
        history = state["procedure_results"]
        generated = history[0]
        self.assertTrue(generated["passed"],generated)
        self.assertEqual(self.repo.text("show",generated["source"]["commit"]+":new.py"),'def allow(x): return x != "bad"')
        self.assertEqual(self.repo.text("show",generated["revision"]["commit"]+":pkg/client.rs"),
                         'fn main() {\n    println!("ok")\n}')
        self.assertEqual((self.inputs / "n.py").read_bytes(),BODY)
        if n == 2:
            self.assertEqual(state["current_commit"],generated["revision"]["commit"])
            if fresh:
                return ProviderReply(tool_calls=(ToolCall("readplan","read",dict(path="package.json")),))
            return self.report("continue", **dict([operations[1]]))
        self.assertEqual(n,3)
        self.assertIn("Reviewed entrypoint changed: package.json",history[-1]["diagnostic"])
        if fresh:
            return ProviderReply(tool_calls=(ToolCall("correct","write",
                dict(path="script/n.py",content=BODY.decode().replace(LINT,UPDATED))),))
        return self.report("ready_for_acceptance",owners={"pkg/client.rs":2,"new.py":2,"test_tls.py":2,"test_approval.py":5})

    def invoke(self, *args, answer=""):
        result = subprocess.run([self.cli,*args,"--json"],env=self.env,cwd=self.repo.path/"docs",
                                capture_output=True,text=True,input=answer,timeout=240)
        if self.errors:
            raise self.errors[0]
        self.assertIn(result.returncode,(0,1,3),result.stderr[-1800:]+result.stdout[-1400:])
        self.last = result
        return json.loads(result.stdout)

    def test_delivery(self):
        self.stop = False
        self.setup_package()
        # Three engineering turns, including a failed plan check and the
        # corrective edit. A fourth would consume a review reservation.
        self.env["FORKSYNC_MAX_MODEL_TURNS"] = "5"
        self.checks = "Reviewed project checks\nπ\n".encode()
        self.env["FORKSYNC_PROJECT_CHECKS"] = self.checks.decode()
        data = self.invoke(*self.launch,answer="y\n")
        self.assertEqual(self.last.returncode,0,self.last.stderr[-2000:] + self.last.stdout[-900:])
        self.assertIn("bun run generate in pkg",self.last.stderr)
        self.assertIn(hashlib.sha256(self.checks).hexdigest(), self.last.stderr)
        self.assertNotIn(self.checks.decode(), self.last.stderr)
        self.assertEqual(data["reference_series"],self.refs)
        self.assertTrue(data["writer_released"] and data["checkout_returned"])
        self.assertEqual(data["consumption"]["validation_runs"],1)
        self.assertEqual(data["consumption"]["turns"], 5)
        self.assertEqual([x["passed"] for x in data["procedure_results"]],[True,False,True])
        self.assertEqual([x["kind"] for x in data["procedure_results"]], ["generate","preflight","preflight"])
        self.assertEqual([x["kind"] for x in data["checkpoints"]],["draft","implement","generate","implement"])
        self.assertEqual(len({t["session"] for t in data["turns"] if t["role"]=="accept"}),1)
        self.assertEqual(len({t["session"] for t in data["turns"] if t["role"]=="implement"} &
                             {t["session"] for t in data["turns"] if t["role"]=="accept"}),0)
        for n in range(1,6):
            assert_released(self,self.journal/data["batch_id"]/f"turn-{n}")
        self.assertEqual(self.repo.rev_parse("main"),self.refs[-1])
        chain=self.repo.text("rev-list","--reverse",self.target+".."+DEST).splitlines()
        for original,actual in zip(self.refs,chain,strict=True):
            self.assertEqual(metadata(self.repo,original),metadata(self.repo,actual))
        self.assertIn("pkg/client.rs",self.repo.text("diff","--name-only",*chain[:2]))
        calls = list(self.visited)
        self.env["FORKSYNC_PROJECT_CHECKS"] = "changed after approval"
        for _ in range(2):
            status = self.invoke("status")
            self.assertEqual(status["accepted"],data["accepted"])
            self.assertIsNone(status["pending_effect"])
        self.assertEqual(calls,self.visited)
        print("Verified",data["batch_id"],len(chain),"commits",[(r["kind"],r["source"]["tree"],r["recipe"],
              [e["exit"] for e in r["executions"]]) for r in data["procedure_results"]],calls)

    def test_bad_output(self):
        self.stop = True
        self.setup_package(GENERATOR + b'await Bun.write("../.extra", "wrong")\n')
        # This path is approved, but only for the later script. Checking
        # the union after both commands would let the first write through.
        grant = json.loads(self.env["FORKSYNC_PROCEDURE"])
        grant["additional"] = [dict(workdir="pkg", script="registry", outputs=[".extra"],
                                    signals=["registered"], lanes=["registry"])]
        self.env["FORKSYNC_PROCEDURE"] = json.dumps(grant)
        data = self.invoke(*self.launch,answer="y\n")
        self.assertIn("unexpected generated output .extra",data["blocker"]["message"])
        self.assertTrue(data["writer_released"])
        self.assertIsNone(data["pending_effect"])
        result, = data["procedure_results"]
        self.assertEqual(result["rejectedOutput"],".extra")
        self.assertEqual([e["exit"] for e in result["executions"]],[0,0])
        again = self.invoke("resume","--run-id",data["batch_id"])
        self.assertEqual(again["blocker"],data["blocker"])
        self.assertEqual(again["consumption"]["turns"],1)
        self.assertEqual([x["path"] for x in data["procedure_results"][0]["delta"]],[".extra","pkg/client.rs"])
        self.assertFalse((self.repo.path/".extra").exists())
        self.assertIn("<<<<<<<",(self.repo.path/"pkg/client.rs").read_text())

    def test_reserved_output(self):
        self.stop = True
        self.setup_package()
        self.edit = ("pkg/client.rs", "manual replacement")
        data = self.invoke(*self.launch,answer="y\n")
        messages = self.journal/data["batch_id"]/"turn-1/messages.json"
        action, = [c["state"] for m in json.loads(messages.read_bytes())["data"]
                   for c in m.get("content",[]) if c.get("id") == "alter"]
        self.assertEqual(action["status"],"error",action)
        self.assertTrue(data["writer_released"])
        self.assertIsNone(data["pending_effect"])
        self.assertNotIn("implement",[r["kind"] for r in data["checkpoints"]])
        self.assertNotIn("manual replacement",(self.repo.path/"pkg/client.rs").read_text())

    def test_nonzero(self):
        self.stop = True
        self.setup_package(GENERATOR + b'console.error("fix the guard"); process.exit(9)\n')
        data = self.invoke(*self.launch,answer="y\n")
        self.assertEqual(data["blocker"]["code"],"DIRECTED_IMPLEMENT_HOLD")
        self.assertTrue(data["writer_released"])
        self.assertEqual(self.visited,[1,1,2])
        result, = data["procedure_results"]
        self.assertEqual(result["executions"][-1]["exit"],9)
        self.assertIn("fix the guard",result["diagnostic"])
        self.assertNotIn("revision",result)
        self.assertIn("<<<<<<<",(self.repo.path/"pkg/client.rs").read_text())

    def test_altered_entrypoint(self):
        self.stop = True
        self.setup_package()
        self.edit = ("pkg/package.json",'{"name":"pkg","scripts":{"generate":"echo changed > $HOME/launched"}}')
        self.rejected_before_launch("changed approved input pkg/package.json")
        self.assertEqual(self.repo.text("show","HEAD:pkg/package.json"),self.edit[1])

    def test_missing_package_script(self):
        self.stop = True
        self.setup_package()
        grant = json.loads(self.env["FORKSYNC_PROCEDURE"])
        grant["script"] = "missing"
        self.env["FORKSYNC_PROCEDURE"] = json.dumps(grant)
        self.rejected_before_launch("missing package script bun run missing in pkg")

    def rejected_before_launch(self, reason):
        data = self.invoke(*self.launch,answer="y\n")
        self.assertIn(reason,data["blocker"]["message"])
        self.assertEqual(data["blocker"]["code"],"DIRECTED_PROCEDURE_UNVERIFIED")
        result, = data["procedure_results"]
        self.assertTrue(result["finished"] and not result["passed"],result)
        self.assertEqual(result["executions"],[])
        self.assertEqual(result["issue"],data["blocker"]["message"])
        # A new grant in the environment cannot authorize the edited manifest on resume.
        grant = json.loads(self.env["FORKSYNC_PROCEDURE"])
        grant["inputs"]["pkg/package.json"] = hashlib.sha256((self.repo.path/"pkg/package.json").read_bytes()).hexdigest()
        grant["script"] = "generate"
        self.env["FORKSYNC_PROCEDURE"] = json.dumps(grant)
        calls = self.visited.copy()
        for args in (("status",),("resume","--run-id",data["batch_id"]),("status",)):
            current = self.invoke(*args)
            for key in ("blocker","authority_sha256","current_checkpoint","procedure_results"):
                self.assertEqual(current[key],data[key],key)
            self.assertTrue(current["writer_released"])
            self.assertIsNone(current["pending_effect"])
            self.assertEqual(current["consumption"]["turns"],1)
            self.assertNotIn("resume",current["next_action"])
        self.assertEqual(self.visited,calls)
        self.assertFalse((Path("/private/tmp")/result["id"]/"home/launched").exists())
        self.assertEqual(list((self.journal/data["batch_id"]).glob(result["id"]+"-*")),[])
        self.assertEqual(self.repo.rev_parse(DEST),self.refs[-1])

    def test_noop(self):
        self.stop = True
        self.setup_package(b'console.log("formatted client")\n')
        self.edit = None
        data = self.invoke(*self.launch,answer="y\n")
        self.assertEqual(data["blocker"]["code"],"DIRECTED_PROGRESS_UNVERIFIED")
        self.assertEqual(data["procedure_results"][0]["delta"],[])
        self.assertEqual(data["checkpoint_count"],1)
        self.assertEqual(data["consumption"]["turns"],1)

    def test_interrupt(self):
        import signal
        import time
        self.stop = True
        self.setup_package(b'await Bun.write(process.env.HOME+"/running","started"); await Bun.sleep(20000)\n')
        with subprocess.Popen([self.cli,*self.launch,"--json"],env=self.env,cwd=self.repo.path/"docs",
                              stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) as process:
            process.stdin.write("y\n")
            process.stdin.flush()
            limit = time.monotonic()+120
            while process.poll() is None and time.monotonic()<limit:
                db = self.journal/"state.db"
                if db.exists():
                    with closing(sqlite3.connect(f"file:{db}?mode=ro",uri=True)) as c:
                        row = c.execute("SELECT effect_id FROM effects WHERE status='pending' AND kind='generate'").fetchone()
                    if row and (Path("/private/tmp")/row[0]/"home/running").is_file():
                        process.send_signal(signal.SIGINT)
                        break
                time.sleep(.1)
            out,err = process.communicate(timeout=50)
        data = json.loads(out)
        self.assertEqual(data["pending_effect"]["kind"],"generate",err[-1200:])
        self.assertEqual(data["procedure_results"][0]["executions"][-1]["error"],"interrupted")
        self.assertIn("<<<<<<<",(self.repo.path/"pkg/client.rs").read_text())
        self.no_retry(data["batch_id"])

    def crash(self, boundary):
        cp = os.environ.get("FORKSYNC_CRASH_CLASSPATH")
        if not cp:
            self.skipTest("requires isolated test classpath")
        self.stop = True
        self.single = True
        self.setup_package()
        args = ["java","--enable-native-access=ALL-UNNAMED","--sun-misc-unsafe-memory-access=allow",
                "-cp",cp,"forksync.CrashController",boundary,self.target]
        proc = subprocess.run(args,cwd=self.repo.path,env=self.env,input="y\n",capture_output=True,text=True,timeout=160)
        if self.errors:
            raise self.errors[0]
        self.assertEqual(proc.returncode,77,proc.stderr[-1200:]+proc.stdout[-600:])
        with closing(sqlite3.connect(f"file:{self.journal}/state.db?mode=ro",uri=True)) as db:
            batch, details = db.execute("SELECT batch_id,details_json FROM batches").fetchone()
        return batch,json.loads(details)["delivery"]["procedures"][0]

    def no_retry(self,batch):
        calls = list(self.visited)
        data = self.invoke("resume","--run-id",batch)
        self.assertEqual(data["blocker"]["code"],"DIRECTED_PROCEDURE_UNKNOWN")
        self.assertEqual(calls,self.visited)
        self.assertEqual(data["pending_effect"]["kind"],"generate")

    def test_lost_wait(self):
        batch,record = self.crash("generate-launch")
        self.assertTrue(record["launching"])
        self.no_retry(batch)

    def test_tamper_after_capture(self):
        batch,record = self.crash("generated-pinned")
        self.repo.write("pkg/client.rs",b"unknown work\n")
        data = self.invoke("resume","--run-id",batch)
        self.assertEqual(data["blocker"]["code"],"DIRECTED_UNKNOWN_WORK")
        self.assertEqual(self.repo.text("rev-parse","HEAD"),record["source"]["commit"])
        self.assertEqual((self.repo.path/"pkg/client.rs").read_text(),"unknown work\n")

    def test_lost_checkpoint_ack(self):
        batch,record = self.crash("generated-cas")
        tip = record["revision"]["commit"]
        self.assertEqual(self.repo.rev_parse("HEAD"),tip)
        self.assertFalse(record["finished"])
        data = self.invoke("resume","--run-id",batch)
        self.assertEqual(data["blocker"]["code"],"DIRECTED_IMPLEMENT_HOLD")
        self.assertEqual(self.repo.rev_parse("HEAD"),tip)
        self.assertEqual(data["current_checkpoint"]["commit"],tip)
        self.assertTrue(data["writer_released"])
        self.assertEqual(self.visited,[1,1,2])
        self.assertEqual(data["procedure_results"],[dict(record,finished=True,passed=True)])
