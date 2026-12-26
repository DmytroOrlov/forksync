"""Two real local updates, including the native indented patch and continue contract."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
import zipfile

from tests.directed.test_scala_delivery import DEST, RECIPE, assert_released, cleanup, metadata, profile
from tests.support.git_fixture import DisposableRepository
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider, ToolCall

POLICY = """1. Validation and maintenance knowledge
2. Indented shipping label and its exact rendering test
3. Hazard exclusion on every dispatch route and its tests
4. Round weight up to a billable unit and test boundaries
5. Require a signature outside the depot and test both choices
"""
LANES = ["label", "route", "weight", "signature"]
GUIDE = {"keepers": "Retain the two-column inset on every label row.",
         "seams": "Check hazard exclusion at the dispatch entrypoint after routing moves."}
OBLIGATIONS = ["Reject hazardous parcels at the new route.", "Keep new destinations available.",
               "Check each label row including indentation.", "Verify weight and signature boundaries.",
               "Add a live dispatch regression to the new validation lane."]
PRELIMINARY = {"label.py": 1, "test_label.py": 3, "script/n.py": 2}
INSET = "label.py"
TRUSTED = "bb11a7cce3b6b76b2ecd55ef9cbe4a7301a04cc0b349c9b74161643710415322"


def recipe(lanes):
    return RECIPE.decode().replace('["tls", "approval"]', json.dumps(lanes)).replace(
        "commands = []", 'with (archive.parent / "starts").open("a") as out:\n    print(head, file=out)\ncommands = []')


def label(indent, middle):
    rows = ["Parcel", "Sender", "Address", "Route", middle, "Weight", "Price", "Signature", "End"]
    rendered = "".join(indent + row + "\n" for row in rows)
    return {INSET: 'LABEL = """\n' + rendered + '"""\n',
            "test_label.py": f'from label import LABEL\nassert LABEL == {repr(chr(10) + rendered)}\nprint("aligned")\n'}


def project(repo, indent):
    base = {".gitignore": "node_modules/\n__pycache__/\n", "dispatch.py": "from local import allow\n",
            "local.py": "def allow(kind, zone): return True\n",
            "weight.py": "def units(grams): return grams // 500\n",
            "signature.py": "def sign(zone): return False\n"}
    for path, text in base.items():
        repo.write(path, text.encode())
    repo.write("AGENTS.md", b"Original instructions\n")
    start = repo.commit("Parcel service")
    repo.remove("AGENTS.md")
    groups = [
        {"docs/fork/contract.md": POLICY, "docs/fork/validation.md": "Run all behavior lanes. Require exit zero.\n",
         "docs/fork/keepers.md": "Preserve the label.\n", "docs/fork/seams.md": "Inspect dispatch.\n",
         ".specify/memory/constitution.md": "Keep all assertions.\n", "script/n.py": recipe(LANES)},
        label(indent, "Standard"),
        {"local.py": 'def allow(kind, zone): return kind != "hazard"\n',
         "test_route.py": 'from dispatch import allow\nassert allow("mail", "depot") and not allow("hazard", "depot")\nprint("protected")\n'},
        {"weight.py": "def units(grams): return (grams + 499) // 500\n",
         "test_weight.py": 'from weight import units\nassert [units(g) for g in (0, 1, 500, 501)] == [0, 1, 1, 2]\nprint("rounded")\n'},
        {"signature.py": 'def sign(zone): return zone != "depot"\n',
         "test_signature.py": 'from signature import sign\nassert sign("dock") and not sign("depot")\nprint("signed")\n'}]
    refs = []
    for files, responsibility in zip(groups, POLICY.splitlines()):
        for path, text in files.items():
            repo.write(path, text.encode())
        if "script/n.py" in files:
            (repo.path / "script/n.py").chmod(0o755)
        refs.append(repo.commit(responsibility + "\n\nMaintainer: parcel operations"))
    repo.switch("upstream", create_from=start)
    endpoints = []
    for owner, zones in [("regional", ("depot", "dock")), ("network", ("depot", "dock", "air"))]:
        repo.write("AGENTS.md", f"Use the {owner} route\n".encode())
        evolution = {"dispatch.py": f"from {owner} import allow\n",
                     owner + ".py": f"def allow(kind, zone): return zone in {zones!r}\n"}
        for path, text in evolution.items():
            repo.write(path, text.encode())
        base.update(evolution)
        target = repo.commit("Transfer routing to " + owner + " and support " + zones[-1])
        adaptation = {owner + ".py": f'def allow(kind, zone): return kind != "hazard" and zone in {zones!r}\n',
                      "test_network.py": f'''from dispatch import allow
for zone in {zones!r}:
    assert allow("mail", zone) and not allow("hazard", zone)
assert not allow("mail", "unknown")
print("bounded")
'''}
        endpoints.append((target, base.copy(), adaptation))
    repo.switch("main")
    revised = label(indent, "Priority") | {"script/n.py": recipe(LANES + ["network"])}
    for doc, text in GUIDE.items():
        path = "docs/fork/" + doc + ".md"
        revised[path] = groups[0][path] + text + "\n"
    return start, refs, groups, revised, endpoints


def patch(before, after):
    rows = ["*** Begin Patch"]
    for path, value in after.items():
        if path in before:
            rows.extend(["*** Update File: " + path, "@@"])
            rows.extend("-" + line for line in before[path].splitlines())
        else:
            rows.append("*** Add File: " + path)
        rows.extend("+" + line for line in value.splitlines())
    return "\n".join(rows + ["*** End Patch"])


def implementation(status, owners):
    partial = status == "continue"
    return dict(schema_version="forksync-implement-result/1", status=status,
                summary=("Revised the priority label and its exact whitespace witness. Documented dispatch "
                         "ownership and added the network lane. The moved route still accepts hazards."
                         if partial else "The current dispatch owner now guards every supported route. "
                         "Assign the label and its witness to printing, the recipe to validation, and "
                         "the new owner and matrix of positive and negative checks to routing."),
                blockers=[], remaining_obligations=OBLIGATIONS if partial else [], findings_addressed=[],
                knowledge_proposals=GUIDE if partial else {}, owners=owners)


@unittest.skipUnless(os.environ.get("FORKSYNC_NATIVE_TEST") and os.environ.get("FORKSYNC_SCALA_TEST"),
                     "requires trusted OpenCode and the packaged Scala controller")
class ScalaCampaign(unittest.TestCase):
    def setUp(self):
        self.cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        self.repo = DisposableRepository()
        if not os.environ.get("FORKSYNC_KEEP_FIXTURE"):
            self.addCleanup(self.repo.close)
        self.root = self.repo.root
        self.journal = self.repo.path / ".git/forksync-directed"
        self.inputs = self.repo.path / "node_modules/.forksync-inputs"
        self.provider = self.enterContext(ScriptedProvider(self.respond))
        self.env = profile(self.repo, self.provider)
        # Native tool selection exposes patch for GPT-shaped model names.
        self.env["FORKSYNC_MODEL"] = "scripted/gpt-script-model#xhigh"
        self.addCleanup(cleanup, self.journal, self.env.copy())
        self.errors = []
        self.reviews = []
        print("Fixture", self.root, flush=True)

    def test_two_updates(self):
        self.indent = "  "
        self.start, original, groups, revised, endpoints = project(self.repo, self.indent)
        self.refs = original
        self.groups = groups
        self.expected = {k: v for group in groups for k, v in group.items()}
        self.first_checkpoint = self.expected | revised
        self.patches = [patch(self.expected, {p: revised[p] for p in paths}) for paths in
                        [[INSET, "test_label.py"], ["script/n.py"], ["docs/fork/keepers.md", "docs/fork/seams.md"]]]
        self.groups[0].update({k: v for k, v in revised.items() if k not in self.groups[1]})
        self.groups[1].update(label(self.indent, "Priority"))
        self.expected.update(revised)
        self.starts = []
        for self.number, (self.target, self.upstream, adaptation) in enumerate(endpoints, 1):
            self.adapt = patch(self.upstream | self.expected, adaptation)
            self.groups[2].update(adaptation)
            self.expected.update(adaptation)
            self.owners = dict.fromkeys(adaptation, 3)
            if self.number == 1:
                self.owners.update({"label.py": 2, "test_label.py": 2, "script/n.py": 1})
            self.exchanges = {}
            self.reviews.clear()
            before = len(self.provider.requests)
            data = self.run_interactive()
            self.verify(data, original[-1], before)
            self.refs = self.reviews[-1]["series"]
            self.start = self.target
            if self.number == 1:
                for key in ["FORKSYNC_MODEL", "FORKSYNC_OPENCODE", "FORKSYNC_LOOPBACK"]:
                    self.env.pop(key)

    def invoke(self, *args):
        p = subprocess.run([self.cli, *args, "--json"], env=self.env, cwd=self.repo.path,
                           capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr[-1300:] + p.stdout[-1200:])
        return json.loads(p.stdout)

    def run_interactive(self):
        prefix = self.root / str(self.number)
        before = self.repo.text("show-ref"), len(self.provider.requests)
        master, slave = os.openpty()
        started = time.monotonic()
        with prefix.with_suffix(".stderr").open("wb") as err, prefix.with_suffix(".stdout").open("wb") as out:
            p = subprocess.Popen([self.cli, "run", "--target", self.target], env=self.env, cwd=self.repo.path,
                                 stdin=slave, stdout=out, stderr=err)
            os.close(slave)
            try:
                while p.poll() is None and time.monotonic() - started < 60:
                    plan = prefix.with_suffix(".stderr").read_text()
                    if "[y/N]" in plan:
                        break
                    time.sleep(.025)
                self.assertIn("ForkSync local delivery", plan)
                self.assertIn("Preserve F0 contents or absence", plan)
                self.assertEqual(plan.count("Approve this exact plan?"), 1, plan)
                for item in [self.start, *self.refs, self.target, DEST, TRUSTED, "7200s", "Enter declines",
                             "scripted/gpt-script-model#xhigh", self.provider.base_url]:
                    self.assertIn(item, plan)
                limits = json.loads(plan.split("Limits ", 1)[1].splitlines()[0])
                self.assertEqual([limits[k] for k in ("quiescence_seconds", "turn_seconds", "max_model_turns",
                                                     "max_validation_runs", "active_seconds")],
                                 [120, 3600, 16, 2, 18000])
                self.assertEqual(before, (self.repo.text("show-ref"), len(self.provider.requests)))
                os.write(master, b"y\n")
                p.wait(timeout=600)
            finally:
                os.close(master)
                if p.poll() is None:
                    p.kill()
                    p.wait()
        if self.errors:
            raise self.errors[0]
        self.assertEqual(p.returncode, 0, prefix.with_suffix(".stderr").read_text()[-1600:] +
                         prefix.with_suffix(".stdout").read_text()[-1200:])
        print("Update", self.number, self.target, "seconds", round(time.monotonic()-started, 2), flush=True)
        return self.invoke("status")

    def respond(self, body):
        try:
            return self.decide(body)
        except Exception as error:
            self.errors.append(error)
            return ProviderReply(text="Fixture check failed.")

    def decide(self, body):
        self.assertEqual(body["model"], "gpt-script-model")
        state = json.loads((self.inputs / "batch-state.json").read_bytes())
        self.assertEqual((state["U0"], state["F0"], state["E"]), (self.start, self.refs[-1], self.target))
        self.assertEqual(state["reference_series"], self.refs)
        self.assertIn("AGENTS.md", state["protected_paths"])
        self.assertFalse((self.repo.path / "AGENTS.md").exists())
        self.assertIsNone(state["repository_instructions"])
        self.assertEqual(state["draft"]["restored_from_f0"], ["AGENTS.md"])
        self.assertEqual(state["draft"]["conflicted_paths"], [])
        self.assertFalse(state["git_evidence"]["merge"]["clean"])
        self.assertEqual(state["runtime"]["executable_sha256"], TRUSTED)
        n = state["turn"]
        count = self.exchanges.get(n, 0)
        self.exchanges[n] = count + 1
        print("Turn", n, state["purpose"], "exchange", count + 1, flush=True)
        if state["role"] == "implement":
            partial = self.number == 1 and n == 1
            self.assertEqual(n, 1 if partial or self.number == 2 else 2)
            if count == 0:
                self.witness("test_route.py", success=False)
                if self.number == 1 and not partial:
                    self.checkpoint(state)
            else:
                self.assertIn("Success. Updated", str(body["messages"][-1]["content"]))
            edits = self.patches if partial else [self.adapt]
            if count < len(edits):
                return ProviderReply(tool_calls=(ToolCall(f"patch{n}-{count}", "patch",
                                                         {"patchText": edits[count]}),))
            if partial:
                self.check_workspace(self.upstream | self.first_checkpoint)
                decision = implementation("continue", PRELIMINARY)
            else:
                self.check_workspace(self.upstream | self.expected)
                decision = implementation("ready_for_acceptance", self.owners)
            return ProviderReply(text=json.dumps(decision))

        if count == 0:
            return ProviderReply(tool_calls=(ToolCall(f"review{n}", "read",
                {"path": "node_modules/.forksync-inputs/changes.patch"}),))
        return self.review(state, str(body["messages"][-1]["content"]))

    def witness(self, path, success=True):
        p = subprocess.run([sys.executable, "-B", path], cwd=self.repo.path, env=self.env, capture_output=True)
        self.assertEqual(p.returncode, 0 if success else 1, (path, p.stderr))
        if not success:
            self.assertIn(b"AssertionError", p.stderr)

    def check_workspace(self, files):
        for path, text in files.items():
            f = self.repo.path / path
            self.assertEqual(f.read_bytes(), text.encode(), path)
            self.assertEqual(bool(f.stat().st_mode & 0o111), path == "script/n.py", path)

    def checkpoint(self, state):
        self.assertEqual(state["remaining_obligations"], OBLIGATIONS)
        self.assertEqual(state["previous_owners"], {})
        self.assertIsNone(state["clarification"])
        history = json.loads((self.inputs / "history.json").read_bytes())
        previous, = history["turns"]
        self.assertEqual(previous["status"], "continue")
        self.assertEqual(previous["result"], implementation("continue", PRELIMINARY))
        self.assertEqual({v["text"] for v in state["proposal_index"].values()}, set(GUIDE.values()))
        self.assertEqual(history["proposals"], state["proposal_index"])
        self.assertTrue(all(v["turns"] == [previous["id"]] for v in history["proposals"].values()))
        self.assertEqual(self.repo.rev_parse("HEAD"), state["current_checkpoint"])
        self.check_tree(state["current_checkpoint"], self.upstream | self.first_checkpoint)
        first, = [f.parent for f in (self.journal / state["batch_id"]).glob("turn-*/launch.json")
                  if (f.parent / "messages.json").exists()]
        assert_released(self, first)
        rows = json.loads((first / "messages.json").read_bytes())["data"]
        calls = [c["state"] for m in rows if m["type"] == "assistant"
                 for c in m["content"] if c["type"] == "tool" and c["name"] == "patch"]
        self.assertEqual([c["input"]["patchText"] for c in calls], self.patches)
        self.assertEqual([c["status"] for c in calls], ["completed"] * 3)
        files = [f for c in calls for f in c["metadata"]["files"]]
        self.assertEqual([f["file"] for f in files],
                         [INSET, "test_label.py", "script/n.py", "docs/fork/keepers.md", "docs/fork/seams.md"])
        self.assertEqual(files[0]["patch"].splitlines()[-10:],
            [" Parcel", " Sender", " Address", " Route", "-Standard", "+Priority", " Weight", " Price", " Signature", " End"])
        self.assertIn("-" + self.indent + "Standard", calls[0]["input"]["patchText"])
        print("Checkpoint", state["current_checkpoint"], "3 patches, 5 files, stripped indent", len(self.indent),
              "obligations and proposals retained, writer gone", flush=True)

    def check_tree(self, commit, files):
        entries = self.repo.git("ls-tree", "-rz", commit).stdout.split(b"\0")
        expected = {}
        for path, text in files.items():
            raw = text.encode()
            oid = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
            mode = "100755" if path == "script/n.py" else "100644"
            expected[path] = mode + " blob " + oid
        self.assertEqual({path: header for header, path in (row.decode().split("\t") for row in entries if row)}, expected)

    def check_series(self, candidate):
        self.assertEqual(len(candidate["series"]), 5)
        parent = self.target
        tree = self.upstream.copy()
        for source, commit, group in zip(self.refs, candidate["series"], self.groups):
            self.assertEqual(self.repo.text("rev-list", "--parents", "-1", commit), commit + " " + parent)
            self.assertEqual(metadata(self.repo, source), metadata(self.repo, commit))
            changed = set(group) | ({"AGENTS.md"} if parent == self.target else set())
            self.assertEqual(set(self.repo.text("diff", "--no-renames", "--name-only", parent, commit).splitlines()), changed)
            tree.update(group)
            self.check_tree(commit, tree)
            parent = commit
        self.assertEqual(candidate["commit"], parent)
        self.assertEqual(candidate["tree"], self.repo.rev_parse(parent + "^{tree}"))

    def review(self, state, text):
        candidate = state["final_candidate"]
        self.assertEqual(state["purpose"], "readiness" if not self.reviews else "final")
        self.assertEqual(state["previous_owners"], self.owners)
        parts = text.split("Actual parent-to-child ")[1:]
        self.assertEqual([p[:40] for p in parts], candidate["series"], text[-400:])
        for part, group in zip(parts, self.groups):
            for path in group:
                self.assertIn("b/" + path, part)
        self.check_series(candidate)
        self.check_workspace(self.upstream | self.expected)
        self.assertEqual((self.inputs / "candidate-recipe.py").read_text(), self.expected["script/n.py"])
        self.assertEqual(self.repo.rev_parse(DEST), self.refs[-1])
        if self.reviews:
            self.assertEqual(candidate, self.reviews[0])
            self.receipt(candidate, state["latest_validation"])
        else:
            self.assertIsNone(state["latest_validation"])
            self.assertFalse((self.root / (candidate["commit"] + ".zip")).exists())
        self.reviews.append(candidate)
        resolutions = {}
        for key, proposal in state["proposal_index"].items():
            doc, = proposal["documents"]
            self.assertIn(proposal["text"], self.expected["docs/fork/" + doc + ".md"])
            resolutions[key] = dict(basis="applied", explanation="Present in the shaped " + doc + " file.")
        return ProviderReply(text=json.dumps(dict(review_ref=state["review_ref"], purpose=state["purpose"],
            verdict="pass", findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
            validation_assessment="Checked five ordered diffs and route coverage." if not state["latest_validation"]
                else "All five lanes ran on this exact tree and recipe, with expected outputs and no cleanup failures.",
            resolutions=resolutions)))

    def receipt(self, candidate, proof):
        commit = candidate["commit"]
        self.assertEqual(proof["commit"], commit)
        self.assertEqual(proof["exit_code"], 0)
        with zipfile.ZipFile(self.root / (commit + ".zip")) as z:
            source = dict(head=commit, tree=candidate["tree"])
            receipt = json.loads(z.read("receipt.json"))
            self.assertEqual(receipt["source"], source)
            self.assertEqual(receipt["recipe_sha256"], hashlib.sha256(self.expected["script/n.py"].encode()).hexdigest())
            self.assertEqual(receipt["pending"], [])
            self.assertEqual(receipt["exit"], 0)
            commands = json.loads(z.read("commands.json"))
            self.assertEqual([c["id"] for c in commands], LANES + ["network"])
            for c, output in zip(commands, ["aligned", "protected", "rounded", "signed", "bounded"]):
                self.assertEqual(c["source"], source)
                self.assertEqual(c["exit"], 0)
                self.assertEqual(c["cleanup_errors"], [])
                self.assertTrue(c["ok"] and c["test_ok"])
                self.assertEqual(c["argv"][1:], ["test_" + c["id"] + ".py"])
                log = z.read(c["log"])
                self.assertEqual(log, (output + "\n").encode())
                self.assertEqual(hashlib.sha256(log).hexdigest(), c["sha256"])

    def verify(self, data, original, before):
        self.assertEqual(len(self.reviews), 2)
        candidate = self.reviews[-1]
        tip = candidate["commit"]
        self.check_series(candidate)
        self.assertEqual(data["accepted"]["accepted_upstream"], self.target)
        self.assertEqual(data["accepted"]["accepted_fork"], tip)
        self.assertEqual(self.repo.rev_parse("main"), original)
        self.assertEqual(self.repo.rev_parse(DEST), tip)
        self.assertEqual(self.repo.rev_parse("HEAD"), tip)
        self.assertEqual(self.repo.text("branch", "--show-current"), DEST)
        self.assertEqual(self.repo.text("status", "--porcelain"), "")
        self.assertTrue(data["writer_released"] and data["checkout_returned"])
        self.check_workspace(self.upstream | self.expected)
        for lane in LANES + ["network"]:
            self.witness("test_" + lane + ".py")
        self.starts.append(tip)
        self.assertEqual((self.root / "starts").read_text().splitlines(), self.starts)
        self.assertEqual(data["consumption"]["validation_runs"], 1)
        self.assertEqual(data["consumption"]["turns"], 4 if self.number == 1 else 3)
        implement = {t["session"] for t in data["turns"] if t["role"] == "implement"}
        review = {t["session"] for t in data["turns"] if t["role"] == "accept"}
        self.assertTrue(implement and review and implement.isdisjoint(review))
        self.assertEqual(len({t["message"] for t in data["turns"]}), len(data["turns"]))
        self.assertEqual(len(self.provider.requests)-before, 10 if self.number == 1 else 6)
        for t in (self.journal / data["batch_id"]).glob("turn-*/launch.json"):
            assert_released(self, t.parent)
        print("Accepted", self.target, candidate["series"], "exchanges", self.exchanges, flush=True)
