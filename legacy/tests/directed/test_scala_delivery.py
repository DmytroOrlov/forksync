"""Public delivery across two endpoints, using only private disposable services."""
from contextlib import closing
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import shutil
import sqlite3
import subprocess
import time
import unittest
import zipfile

from forksync.runtime.native import ProcessIdentityUnavailable, observe_process
from tests.support.git_fixture import DisposableRepository
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider, ToolCall

POLICY = b"""1. Validation infrastructure and fork docs
2. Verified TLS with its tests and service scripts
3. Session resilience
4. Generation telemetry
5. External-directory approval revert and its direct regression tests
"""
RECIPE = b'''from contextlib import closing
import hashlib, json, os, subprocess, sys, zipfile
from pathlib import Path
head, tree = subprocess.check_output(["git", "rev-parse", "HEAD", "HEAD^{tree}"], text=True).split()
source = dict(head=head, tree=tree)
archive = Path.cwd().parent / (head + ".zip")
commands = []
with zipfile.ZipFile(archive, "x") as z:
    for name in ["tls", "approval"]:
        argv = [sys.executable, "test_" + name + ".py"]
        result = subprocess.run(argv, capture_output=True)
        log = result.stdout + result.stderr
        ok = result.returncode == 0
        commands.append(dict(id=name, source=source, cwd=os.getcwd(), argv=argv, environment={},
            exit=result.returncode, ok=ok, test_ok=ok, cleanup_errors=[], log=name + ".log",
            sha256=hashlib.sha256(log).hexdigest()))
        z.writestr(name + ".log", log)
    code = int(any(not c["ok"] for c in commands))
    z.writestr("commands.json", json.dumps(commands))
    z.writestr("receipt.json", json.dumps(dict(source=source, exit=code, pending=[],
        recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        status="NATIVE_PROFILE_RESULTS_COLLECTED", all_selected_commands_green=not code)))
print(archive)
sys.exit(code)
'''
TLS = 'from main import allow\nassert allow("trusted") and not allow("bad")\nprint("verified")\n'
APPROVAL = 'from directory import ask\nassert ask("outside")\nprint("verified")\n'
DEST = "forksync/maintenance"


def fixture(repo, recipe=RECIPE):
    repo.write(".gitignore", b"node_modules/\n")
    repo.write("old.py", b"def allow(x): return True\n")
    repo.write("main.py", b"from old import allow\n")
    repo.write("directory.py", b"def ask(path): return False\n")
    repo.write("shared", b"before\nanchor\nend\n")
    base = repo.commit("base")
    for name in ("contract", "keepers", "seams", "validation"):
        repo.write("docs/fork/" + name + ".md", POLICY)
    repo.write(".specify/memory/constitution.md", b"Keep all assertions.\n")
    repo.write("script/n.py", recipe)
    refs = [repo.commit("Validation\n\nPolicy\n\nSigned-off-by: Fixture <test@invalid>")]
    repo.write("old.py", b'def allow(x): return x != "bad"\n')
    repo.write("service", b"#!/bin/sh\nunset TELEGRAM TELEGRAM_CHAT_ID\nexit 0\n")
    (repo.path / "service").chmod(0o755)
    refs.append(repo.commit("Verified TLS"))
    repo.write("shared", b"before\nanchor\nresilience\n")
    refs.append(repo.commit("Resilience"))
    repo.write("shared", b"generation\nanchor\nresilience\n")
    repo.write("telemetry", bytes(range(256)))
    refs.append(repo.commit("Telemetry"))
    repo.write("directory.py", b'def ask(path): return path == "outside"\n')
    refs.append(repo.commit("Approval revert"))
    # Select a raw message that commit -m cannot write.
    raw = repo.git("cat-file", "commit", refs[-1]).stdout
    raw = raw.replace(b"\n\nApproval revert\n", b"\nencoding ISO-8859-1\n\nApproval revert\n\nCaf\xe9")
    refs[-1] = repo.git(
        "hash-object", "-t", "commit", "-w", "--stdin", input_bytes=raw).stdout.decode().strip()
    repo.git("update-ref", "refs/heads/main", refs[-1])
    repo.switch("upstream", create_from=base)
    repo.write("new.py", b"def allow(x): return True\n")
    repo.write("main.py", b"from new import allow\n")
    first = repo.commit("Move the active TLS owner")
    repo.write("incoming", b"next\n")
    second = repo.commit("Next update")
    repo.switch("main")
    return base, refs, first, second


def profile(repo, provider):
    db = repo.root / "private.db"
    db.touch()
    env = dict(PATH=os.environ["PATH"], HOME=str(repo.root / "home"), OPENCODE_DB=str(db),
               FORKSYNC_STATE=str(repo.root / "legacy.db"), FORKSYNC_LOOPBACK=provider.base_url,
               FORKSYNC_OPENCODE=str(Path(os.environ["FORKSYNC_NATIVE_TEST"]).resolve(strict=True)),
               FORKSYNC_MODEL="scripted/script-model#xhigh")
    for key in ("XDG_STATE_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME"):
        (repo.root / key).mkdir()
        env[key] = str(repo.root / key)
    return env


def assert_released(test, directory):
    record = json.loads((directory / "launch.json").read_bytes())
    with (directory / "lease").open() as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
    for check in (os.kill, os.killpg):
        with test.assertRaises(ProcessLookupError, msg=str(directory)):
            check(record["pid"], 0)


def cleanup(journal, env):
    for launch in journal.glob("b-*/turn-*/launch.json"):
        record = json.loads(launch.read_bytes())
        try:
            process = observe_process(record["pid"])
        except ProcessIdentityUnavailable:
            continue
        if (process and process.process_start == record["start"]
                and process.executable_realpath == Path(env["FORKSYNC_OPENCODE"])):
            os.kill(process.pid, signal.SIGTERM)


def metadata(repo, oid):
    header, message = repo.git("cat-file", "commit", oid).stdout.split(b"\n\n", 1)
    return [h for h in header.splitlines() if h.startswith((b"author ", b"encoding "))], message


@unittest.skipUnless(os.environ.get("FORKSYNC_NATIVE_TEST") and os.environ.get("FORKSYNC_SCALA_TEST"),
                     "requires independent OpenCode and Scala executables on macOS")
class ScalaDelivery(unittest.TestCase):
    def test_ownership_evidence_and_repeat(self):
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        reviews, seen, errors = [], set(), []
        with DisposableRepository() as repo:
            base, original, first, second = fixture(repo)
            inputs = repo.path / "node_modules/.forksync-inputs"

            def decide(body):
                state = json.loads((inputs / "batch-state.json").read_bytes())
                index = (inputs / "changes-index.txt").read_text()
                self.assertIn("U0 to F0", index)
                self.assertEqual((inputs / "n.py").read_bytes(), RECIPE)
                if state["final_candidate"]:
                    self.assertEqual((inputs / "candidate-recipe.py").read_bytes(), RECIPE)
                    self.assertEqual(index.count("Actual parent-to-child "), 5)
                else:
                    self.assertIn("hunk 1 ", index)
                n = state["turn"]
                key = state["batch_id"], n
                initial = state["E"] == first
                fresh = key not in seen
                seen.add(key)
                if state["role"] == "implement":
                    if initial and n == 1 and fresh:
                        self.assertEqual((repo.path / "new.py").read_text(), "def allow(x): return True\n")
                        return ProviderReply(tool_calls=tuple(ToolCall("write" + str(i), "write", dict(path=k, content=v))
                            for i, (k, v) in enumerate([("new.py", 'def allow(x): return x != "bad"\n'),
                                                       ("test_tls.py", TLS), ("test_approval.py", APPROVAL),
                                                       ("shared", "generation adapted\nanchor\nresilience adapted\n")])))
                    owners = {"new.py": 2, "telemetry": 1, "shared": [4, 3], "test_tls.py": 1 if n == 1 else 2,
                              "test_approval.py": 5 if n > 4 else 1} if initial else {}
                    return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                        status="ready_for_acceptance", summary="Move tests with the specific protection.",
                        remaining_obligations=[], blockers=[], knowledge_proposals={}, owners=owners,
                        findings_addressed=[f["ref"] for f in state["open_findings"]])))
                if fresh:
                    return ProviderReply(tool_calls=(ToolCall("review" + str(n), "read",
                        dict(path="node_modules/.forksync-inputs/changes.patch")),))
                # Inspect the actual patch delivered by the native read. The two
                # candidate trees coincide even when the owners are wrong.
                text = str(body["messages"][-1]["content"])
                parts = text.split("Actual parent-to-child ")[1:]
                self.assertEqual(len(parts), 5, text[-500:])
                self.assertIn("b/telemetry", parts[3])
                self.assertIn("b/service", parts[1])
                self.assertIn("Verified TLS with its tests", text)
                candidate = state["final_candidate"]
                self.assertEqual([x[:40] for x in parts], candidate["series"])
                reviews.append((state["purpose"], candidate["commit"], candidate["tree"]))
                verdict = dict(review_ref=state["review_ref"], purpose=state["purpose"], verdict="pass",
                    findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
                    validation_assessment="Reviewed the actual five diffs and pinned checks.")
                if "b/test_tls.py" not in parts[1]:
                    self.assertIn("b/test_tls.py", parts[0])
                    self.assertFalse(list(repo.root.glob("*.zip")))
                    verdict.update(verdict="findings", findings=[dict(id="tls", blocking=True, owner="TLS",
                        requirement="Slot 2 owns TLS tests", evidence="test_tls.py in slot 1",
                        required_outcome="Move it to slot 2", decisive_verification="Check the TLS lane",
                        runtime=True, observations=["verified"], operations=[dict(lane="tls", controls=[1])])])
                elif state["purpose"] == "final" and "b/test_approval.py" not in parts[4]:
                    self.assertTrue((repo.root / (candidate["commit"] + ".zip")).exists())
                    verdict.update(verdict="findings", findings=[dict(id="directory", blocking=True,
                        owner="external-directory approval", requirement="Direct regression in slot 5",
                        evidence="test_approval.py in slot 1", required_outcome="Move it to slot 5",
                        decisive_verification="Inspect the fifth diff")])
                else:
                    resolutions = {}
                    for finding in state["open_findings"]:
                        basis = "candidate"
                        if finding.get("runtime"):
                            basis = "scheduled" if state["purpose"] == "readiness" else "lane:tls"
                            if n == 8:
                                basis = "lane:approval"  # identical output, wrong operation
                        ref = finding["ref"]
                        verdict["resolved_finding_ids"].append(ref)
                        resolutions[ref] = dict(basis=basis, explanation="Exact lane and test ownership checked.")
                    verdict.update(resolutions=resolutions)
                return ProviderReply(text=json.dumps(verdict))

            def respond(body):
                try:
                    return decide(body)
                except Exception as error:
                    errors.append(error)
                    return ProviderReply(text="Fixture assertion failed.")

            journal = repo.path / ".git/forksync-directed"
            with ScriptedProvider(respond) as provider:
                env = profile(repo, provider)
                initial_profile = env.copy()

                def invoke(*args, answer=""):
                    return subprocess.run([cli, *args], input=answer, cwd=repo.path / "docs", env=env,
                                          capture_output=True, text=True, timeout=600)

                try:
                    args = ("run", "--target", first, "--deliver", "--json")
                    self.assertEqual(invoke(*args, "--implement").returncode, 2)
                    self.assertEqual(invoke(*args, answer="n\n").returncode, 3)
                    self.assertFalse(journal.exists() or provider.requests)
                    refs, start = original, base
                    for target, turns, runs in [(first, 9, 2), (second, 3, 1)]:
                        since = time.monotonic()
                        result = invoke("run", "--target", target, "--deliver", "--json", answer="y\n")
                        if errors:
                            raise errors[0]
                        self.assertEqual(result.returncode, 0, result.stderr[-1800:] + result.stdout[-1200:])
                        self.assertEqual(result.stderr.count("Approve this exact plan?"), 1)
                        for role in ["implement", "accept"]:
                            path = Path(__file__).resolve().parents[2] / "src/forksync/directed/instructions" / (role + "-v8.md")
                            self.assertIn(role.upper() + " v8 " + hashlib.sha256(path.read_bytes()).hexdigest(), result.stderr)
                        data = json.loads(result.stdout)
                        self.assertEqual(data["consumption"]["turns"], turns)
                        self.assertEqual(data["consumption"]["validation_runs"], runs)
                        self.assertEqual(data["accepted_upstream"], start)
                        self.assertEqual(data["reference_series"], refs)
                        self.assertTrue(data["writer_released"] and data["checkout_returned"])
                        self.assertEqual(len({t["session"] for t in data["turns"] if t["role"] == "accept"}), 1)
                        tip = repo.rev_parse(DEST)
                        self.assertEqual(repo.rev_parse("main"), original[-1])
                        self.assertEqual(repo.rev_parse("HEAD"), tip)
                        self.assertEqual(repo.text("branch", "--show-current"), DEST)
                        self.assertEqual(data["accepted"]["accepted_upstream"], target)
                        self.assertEqual(data["accepted"]["accepted_fork"], tip)
                        chain = repo.text("rev-list", "--reverse", target + ".." + tip).splitlines()
                        self.assertEqual(len(chain), 5)
                        self.assertEqual(repo.rev_parse(tip + "^{tree}"), data["checkpoints"][-1]["tree"])
                        for i, (before, after) in enumerate(zip(refs, chain)):
                            parent = chain[i-1] if i else target
                            self.assertEqual(repo.text("rev-list", "--parents", "-1", after), after + " " + parent)
                            self.assertEqual(metadata(repo, before), metadata(repo, after))
                            paths = set(repo.text("diff", "--name-only", parent, after).splitlines())
                            self.assertEqual(paths, [
                                {"docs/fork/" + n + ".md" for n in ("contract", "validation", "keepers", "seams")}
                                | {"script/n.py", ".specify/memory/constitution.md"},
                                {"new.py", "old.py", "test_tls.py", "service"}, {"shared"},
                                {"telemetry", "shared"}, {"directory.py", "test_approval.py"}][i])
                        self.assertEqual(repo.text("show", chain[2] + ":shared"), "before\nanchor\nresilience adapted")
                        self.assertEqual(repo.text("show", chain[3] + ":shared"), "generation adapted\nanchor\nresilience adapted")
                        self.assertTrue(repo.text("ls-tree", tip, "service").startswith("100755"))
                        self.assertEqual(repo.git("show", tip + ":telemetry").stdout, bytes(range(256)))
                        self.assertEqual(json.loads(invoke("status", "--json").stdout)["status"], "accepted")
                        self.assertIn("accepted", invoke("status").stdout)
                        self.assertEqual(repo.text("status", "--porcelain"), "")
                        self.assertFalse(inputs.exists())
                        with closing(sqlite3.connect(env["OPENCODE_DB"])) as db:
                            native_ids = {row[0] for row in db.execute("SELECT id FROM session_message WHERE type='user'")}
                        self.assertTrue({t["message"] for t in data["turns"]} <= native_ids)
                        print("Delivery", target, chain, "elapsed", round(time.monotonic()-since, 1),
                              "turns", turns, "runs", runs, "provider", len(provider.requests), flush=True)
                        refs, start = chain, target
                        # The accepted plan supplies the verified role and binary defaults.
                        if target == first:
                            env.pop("FORKSYNC_MODEL")
                            env.pop("FORKSYNC_OPENCODE")
                            before = repo.text("show-ref"), len(provider.requests), set(repo.root.glob("*.zip"))
                            preview = invoke("run", "--target", second, "--deliver", "--json", answer="n\n")
                            self.assertEqual(preview.returncode, 3, preview.stderr[-900:])
                            self.assertEqual(json.loads(preview.stdout)["blocker"]["code"], "DIRECTED_APPROVAL_REQUIRED")
                            self.assertIn("U0  " + first, preview.stderr)
                            self.assertIn("F0  " + tip, preview.stderr)
                            self.assertIn("E=T " + second, preview.stderr)
                            self.assertIn("\n    ".join(chain), preview.stderr)
                            self.assertIn("reuse exact green receipt from " + data["run_id"], preview.stderr)
                            self.assertIn(DEST, preview.stderr)
                            self.assertEqual((repo.text("show-ref"), len(provider.requests), set(repo.root.glob("*.zip"))), before)
                            previous = json.loads(invoke("status", "--json").stdout)
                            for key in ["run_id", "accepted", "consumption", "last_validation"]:
                                self.assertEqual(previous[key], data[key], key)
                    self.assertEqual(len({r[1] for r in reviews[:5]}), 3)
                    self.assertEqual(len({r[2] for r in reviews[:5]}), 1)
                    self.assertEqual(reviews[4], reviews[5])
                    self.assertEqual(len(list(repo.root.glob("*.zip"))), 3)
                    for path in repo.root.glob("*.zip"):
                        with zipfile.ZipFile(path) as evidence:
                            self.assertEqual(json.loads(evidence.read("receipt.json"))["exit"], 0)
                            for c in json.loads(evidence.read("commands.json")):
                                self.assertEqual(hashlib.sha256(evidence.read(c["log"])).hexdigest(), c["sha256"])
                    with closing(sqlite3.connect(env["OPENCODE_DB"])) as db:
                        ids = db.execute("SELECT id FROM session_message WHERE type='user'").fetchall()
                    self.assertEqual(len(ids), 12)
                    self.assertEqual(len(set(ids)), len(ids))
                finally:
                    cleanup(journal, initial_profile)

    def test_conflict_single_and_focused_review(self):
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        checks, turns, seen = [], [], set()
        command = "grep -x generation shared"
        recipe = RECIPE.replace(b"head, tree =", b"""if sys.argv[1:] == ["--quick", "node", "--version"]:
    subprocess.run(sys.argv[2:], check=True)
    assert "generation" in Path("shared").read_text().splitlines()
    print("generation")
    sys.exit(0)
head, tree =""")
        with DisposableRepository() as repo:
            base, original, _, _ = fixture(repo, recipe)
            repo.switch("conflicted", create_from=base)
            repo.write("old.py", b'def allow(x): return x == "trusted"\n')
            target = repo.commit("Enforce the upstream allow list")
            # The provider emits the opposite order from the persisted JSON.
            proposals = {"seams": "The active policy combines both input restrictions in old.py.",
                         "keepers": "Check the untrusted input as well as the trusted one."}
            repo.switch("main")
            journal = repo.path / ".git/forksync-directed"
            inputs = repo.path / "node_modules/.forksync-inputs"

            def respond(body):
                state = json.loads((inputs / "batch-state.json").read_bytes())
                n = state["turn"]
                fresh = n not in seen
                seen.add(n)
                turns.append(n)
                ids = [f["ref"] for f in state["open_findings"]]
                if state["role"] == "implement":
                    if n == 1 and fresh:
                        checks.append(state["draft"]["clean"] is False)
                        return ProviderReply(tool_calls=(ToolCall("resolve", "write", dict(
                            path="old.py", content='def allow(x): return x == "trusted" and x != "bad"\n')),))
                    if n == 2 and fresh:
                        previous, = json.loads((inputs / "history.json").read_bytes())["turns"]
                        checks.append(previous["result"]["knowledge_proposals"] == proposals
                                      and state["proposal_index"]["K1"]["text"] == proposals["keepers"]
                                      and state["proposal_index"]["K2"]["text"] == proposals["seams"]
                                      and state["remaining_obligations"] == ["Supply regression checks."])
                        return ProviderReply(tool_calls=tuple(ToolCall("edit" + str(i), "write", dict(path=k, content=v))
                            for i, (k, v) in enumerate([("test_tls.py", TLS), ("test_approval.py", APPROVAL),
                                ("script/n.py", recipe.decode() + "# validated both policies\n")])))
                    return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                        status="continue" if n == 1 else "ready_for_acceptance",
                        summary="Resolve both policies and supply direct checks.", blockers=[],
                        knowledge_proposals=proposals if n == 1 else {},
                        remaining_obligations=["Supply regression checks."] if n == 1 else [], findings_addressed=ids)))
                checks.append(state["final_candidate"]["recipe"]["sha256"] != state["original_recipe"]["sha256"])
                verdict = dict(review_ref=state["review_ref"], purpose=state["purpose"], verdict="pass", findings=[],
                    missing_evidence=[], resolved_finding_ids=ids, knowledge_proposals={},
                    validation_assessment="Observed the actual telemetry text and reviewed both regression checks.")
                if n == 3:
                    verdict.update(verdict="findings", findings=[dict(id="generation", blocking=True, runtime=True,
                        owner="telemetry", requirement="Keep the generation field", evidence="Conflict resolution",
                        required_outcome="Confirm exact value", decisive_verification="Check the resulting line",
                        observations=["generation"], operations=[dict(command=state["approved_commands"][1]),
                                                                 dict(command="grep -x 'generation' shared")])])
                elif n in (5, 6) and fresh:
                    # Same line, two approved alternatives. Only the ordinary command
                    # can witness the changed recipe. The first claim needs correction.
                    selected = state["approved_commands"][1] if n == 5 else command
                    return ProviderReply(tool_calls=(ToolCall("focused" + str(n), "shell", dict(
                        command=selected, description="Confirm generation field")),))
                else:
                    if n == 7:
                        evidence = json.loads((inputs / "history.json").read_bytes())["focused_commands"]
                        checks.append([(f["ref"], f["applicable"], f["exit_code"], "generation" in f["output"].splitlines())
                                       for f in evidence] == [("W5.1", False, 0, True), ("W6.1", True, 0, True)])
                    verdict["resolutions"] = {k: dict(basis="current" if n in (5, 6) else "W6.1",
                        explanation="Literal generation line on this unchanged candidate.") for k in ids}
                    verdict["resolutions"]["K1"] = dict(basis="covered",
                        explanation="The tests exercise both acceptance and rejection.")
                    verdict["resolutions"]["K2"] = dict(basis="deferred",
                        explanation="The test names both restrictions. Revisit the index if the policy moves.")
                return ProviderReply(text=json.dumps(verdict))

            with ScriptedProvider(respond) as provider:
                env = profile(repo, provider)
                env.update(FORKSYNC_FOCUSED_COMMANDS=json.dumps([command]), FORKSYNC_MAX_MODEL_TURNS="7",
                           FORKSYNC_MAX_VALIDATION_RUNS="1", PATH="/opt/homebrew/bin:/usr/bin:/bin",
                           FORKSYNC_RECIPE_CHECKS=json.dumps([dict(workdir=".", argv=["--quick", "node", "--version"])]))
                try:
                    result = subprocess.run([cli, "run", "--target", target, "--series", "single", "--deliver", "--json"],
                        cwd=repo.path, env=env, input="y\n", capture_output=True, text=True, timeout=420)
                    self.assertEqual(result.returncode, 0, result.stderr[-1600:] + result.stdout[-800:])
                    data = json.loads(result.stdout)
                    self.assertEqual(data["turns"][4]["result"], "correct_review", data["turns"])
                    self.assertEqual(turns, [1, 1, 2, 2, 3, 4, 5, 5, 6, 6, 7])
                    self.assertEqual(checks, [True] * 9)
                    self.assertEqual(data["consumption"]["turns"], 7)
                    reopened = subprocess.run([cli, "status", "--json"], cwd=repo.path, env=env,
                        capture_output=True, text=True, timeout=60, check=True)
                    view = json.loads(reopened.stdout)
                    self.assertIsNone(view["blocker"], view["detail"])
                    self.assertEqual(view["accepted"], data["accepted"])
                    for _ in range(2):
                        resumed = subprocess.run([cli, "resume", "--run-id", data["run_id"], "--json"],
                            cwd=repo.path, env=env, capture_output=True, text=True, timeout=60, check=True)
                        self.assertEqual(json.loads(resumed.stdout)["accepted"], data["accepted"])
                    self.assertEqual(len(provider.requests), 11)
                    self.assertEqual(data["consumption"]["validation_runs"], 1)
                    self.assertEqual(repo.rev_parse("HEAD^"), target)
                    self.assertEqual(repo.rev_parse(DEST), repo.rev_parse("HEAD"))
                    self.assertEqual(repo.rev_parse("main"), original[-1])
                    self.assertEqual(repo.text("status", "--porcelain"), "")
                finally:
                    cleanup(journal, env)

    def test_distinct_missing_questions_and_repeated_veto(self):
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        with DisposableRepository() as repo:
            _, original, target, _ = fixture(repo)
            journal = repo.path / ".git/forksync-directed"
            inputs = repo.path / "node_modules/.forksync-inputs"

            def respond(body):
                state = json.loads((inputs / "batch-state.json").read_bytes())
                n = state["turn"]
                refs = {f["owner"]: f["ref"] for f in state["open_findings"]}
                if state["role"] == "implement":
                    answer = dict(schema_version="forksync-implement-result/1", status="ready_for_acceptance",
                        summary="Identify the two independent checks.", remaining_obligations=[], blockers=[],
                        knowledge_proposals={}, findings_addressed=list(refs.values()))
                    if n == 3:
                        answer.update(observations={ref: ["verified"] for ref in refs.values()},
                                      operations={ref: [dict(lane=name)] for name, ref in refs.items()})
                else:
                    answer = dict(review_ref=state["review_ref"], purpose=state["purpose"], verdict="findings",
                        findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
                        validation_assessment="Need evidence for an independent owner.")
                    if n == 2:
                        answer["findings"] = [dict(id=name, owner=name, requirement="Preserve " + name,
                            evidence="Unclear behavior", required_outcome="Verify the owner",
                            decisive_verification="Check the expected result", runtime=True, blocking=True,
                            observations=[], operations=[]) for name in ("tls", "approval")]
                    else:
                        for name, ref in refs.items():
                            control = state["resolution_bases"][ref]
                            self.assertEqual(control["operations"], [dict(lane=name)])
                            self.assertEqual(control["observations"], ["verified"])
                        answer["missing_evidence"] = [refs["tls" if n == 4 else "approval"]]
                return ProviderReply(text=json.dumps(answer))

            with ScriptedProvider(respond) as provider:
                env = profile(repo, provider)
                env["FORKSYNC_MAX_MODEL_TURNS"] = "9"
                def invoke(*args, answer=""):
                    result = subprocess.run([cli, *args, "--json"], input=answer, cwd=repo.path, env=env,
                                            capture_output=True, text=True, timeout=420)
                    self.assertEqual(result.returncode, 3, result.stderr[-900:])
                    data = json.loads(result.stdout)
                    self.assertEqual(data["blocker"]["code"], "DIRECTED_VETO_OPEN", data["detail"])
                    self.assertEqual(data["consumption"]["turns"], 8)
                    self.assertEqual(data["consumption"]["validation_runs"], 0)
                    self.assertEqual(repo.rev_parse(DEST), original[-1])
                    self.assertEqual(len(provider.requests), 8)
                    return data["run_id"]
                try:
                    batch = invoke("run", "--target", target, "--series", "single", "--deliver", answer="y\n")
                    for _ in range(2):
                        invoke("resume", "--run-id", batch)
                finally:
                    cleanup(journal, env)

    def test_contradictory_check_survives_correction_and_restart(self):
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        command = "grep -x verified shared"
        with DisposableRepository() as repo:
            _, original, target, _ = fixture(repo)
            inputs = repo.path / "node_modules/.forksync-inputs"
            journal = repo.path / ".git/forksync-directed"
            attempts, offers = [], []

            def respond(body):
                state = json.loads((inputs / "batch-state.json").read_bytes())
                n = state["turn"]
                fresh = n not in attempts
                attempts.append(n)
                ids = [f["ref"] for f in state["open_findings"]]
                if n == 1 and fresh:
                    return ProviderReply(tool_calls=tuple(ToolCall("w" + str(i), "write", dict(path=k, content=v))
                        for i, (k, v) in enumerate([("new.py", 'def allow(x): return x != "bad"\n'),
                                                    ("test_tls.py", TLS), ("test_approval.py", APPROVAL)])))
                if n in (1, 3):
                    return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                        status="ready_for_acceptance", summary="Inspect behavior.", remaining_obligations=[],
                        blockers=[], knowledge_proposals={}, findings_addressed=ids)))
                if n == 5 and fresh:
                    return ProviderReply(tool_calls=(ToolCall("negative", "shell", dict(
                        command=command, description="Check exact line in shared")),))
                verdict = dict(review_ref=state["review_ref"], purpose=state["purpose"], verdict="pass",
                    findings=[], missing_evidence=[], resolved_finding_ids=ids, knowledge_proposals={},
                    validation_assessment="Check exact line from declared producers.")
                if n == 2:
                    verdict.update(verdict="findings", findings=[dict(id="tls", blocking=True, runtime=True,
                        owner="TLS", requirement="Verify the line", evidence="Missing control",
                        required_outcome="Confirm exact value", decisive_verification="Check the resulting line",
                        observations=["verified"], operations=[dict(command=command), dict(lane="tls")])])
                else:
                    offers.append(state["resolution_bases"][ids[0]]["sources"])
                    verdict.update(resolutions={ids[0]: dict(basis="scheduled" if n == 4 else "lane:tls",
                        explanation="Cite original profile result.")})
                return ProviderReply(text=json.dumps(verdict))

            with ScriptedProvider(respond) as provider:
                env = profile(repo, provider)
                env.update(FORKSYNC_FOCUSED_COMMANDS=json.dumps([command]), FORKSYNC_MAX_MODEL_TURNS="8",
                           FORKSYNC_MAX_VALIDATION_RUNS="1")
                def invoke(*args, answer=""):
                    result = subprocess.run([cli, *args, "--json"], cwd=repo.path / "docs", env=env, input=answer,
                                            capture_output=True, text=True, timeout=360)
                    self.assertIn(result.returncode, [0, 3], result.stderr[-1200:] + result.stdout[-800:])
                    return json.loads(result.stdout)
                try:
                    first = invoke("run", "--target", target, "--series", "single", "--deliver", answer="y\n")
                    self.assertEqual(first["blocker"]["code"], "DIRECTED_VETO_OPEN", first["detail"])
                    self.assertIn("lane:tls", offers[1])
                    self.assertNotIn("lane:tls", offers[2])
                    self.assertEqual(attempts, [1, 1, 2, 3, 4, 5, 5, 6])
                    for view in (invoke("status"), invoke("resume", "--run-id", first["run_id"]),
                                 invoke("resume", "--run-id", first["run_id"])):
                        self.assertEqual(view["blocker"]["code"], "DIRECTED_VETO_OPEN", view["detail"])
                        self.assertEqual(view["consumption"]["validation_runs"], 1)
                        self.assertEqual([t["result"] for t in view["turns"]][-2:], ["correct_review"] * 2)
                        self.assertTrue(view["writer_released"])
                        self.assertEqual(repo.rev_parse(DEST), original[-1])
                    self.assertEqual(len(provider.requests), 8)
                    self.assertEqual(len(list(repo.root.glob("*.zip"))), 1)
                    self.assertEqual(len(list(journal.glob("b-*/turn-*/messages.json"))), 6)
                finally:
                    cleanup(journal, env)

    def test_generated_inputs_do_not_pay_for_another_turn(self):
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        with DisposableRepository() as repo:
            fixture(repo)
            # The merge stages alone exceed one native read. A single giant
            # JSON line loses everything after the reader's short excerpt.
            for i in range(100):
                repo.write(f"conflicts/part-{i}", b"fork\n")
            fork = repo.commit("Local additions")
            repo.switch("upstream")
            for i in range(100):
                repo.write(f"conflicts/part-{i}", b"upstream\n")
            target = repo.commit("Incoming additions")
            repo.switch("main")
            journal = repo.path / ".git/forksync-directed"
            pages = []
            def respond(body):
                if len(body["messages"]) == 1 or not any(m["role"] == "tool" for m in body["messages"]):
                    path = "node_modules/.forksync-inputs/batch-state.json"
                    lines = (repo.path / path).read_text().splitlines()
                    offset = next(i for i, line in enumerate(lines, 1) if '"resolution_bases"' in line)
                    return ProviderReply(tool_calls=(ToolCall("read_state", "read",
                        dict(path=path, offset=offset, limit=4)),))
                pages.append(str(body["messages"][-1]["content"]))
                return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                    status="continue", summary="Looking around.", remaining_obligations=["Investigate."],
                    blockers=[], knowledge_proposals={"seams": "Inspect the new path."},
                    findings_addressed=[])))

            with ScriptedProvider(respond) as provider:
                env = profile(repo, provider)
                env.update(FORKSYNC_MAX_MODEL_TURNS="3")
                try:
                    args = ["run", "--target", target, "--deliver"]
                    for index in range(3):
                        result = subprocess.run([cli, *args, "--json"], cwd=repo.path, env=env, input="y\n" if not index else "",
                                                capture_output=True, text=True, timeout=120)
                        self.assertEqual(result.returncode, 3, result.stderr[-600:])
                        data = json.loads(result.stdout)
                        self.assertEqual(data["blocker"]["code"], "DIRECTED_PROGRESS_UNVERIFIED", data["detail"])
                        self.assertEqual(data["consumption"]["turns"], 1)
                        self.assertEqual(data["consumption"]["validation_runs"], 0)
                        self.assertTrue(data["writer_released"])
                        self.assertEqual(data["checkpoint_count"], 1)
                        self.assertEqual(repo.rev_parse(DEST), fork)
                        args = ["resume", "--run-id", data["run_id"]]
                    self.assertEqual(len(provider.requests), 2)
                    self.assertIn("resolution_bases", pages[0], pages[0][:200])
                finally:
                    cleanup(journal, env)

    def test_projected_prefixes_and_repair_on_three_commits(self):
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        with DisposableRepository() as repo:
            sep = b"\n".join(str(i).encode() for i in range(20))
            text = b"start\n" + sep + b"\nend\n"
            repo.write(".gitignore", b"node_modules/\n")
            repo.write("packages/probe/README", b"Read a test version\n")
            repo.write("text", text)
            repo.write("status", text)
            base = repo.commit("Initial")
            for name in ("contract", "keepers", "seams", "validation"):
                repo.write("docs/fork/" + name + ".md", b"Maintain formatter behavior.\n")
            repo.write(".specify/memory/constitution.md", b"Keep assertions.\n")
            recipe = RECIPE.replace(b'["tls", "approval"]', b'["format"]').replace(
                b"head, tree =", b'if len(sys.argv)>1:\n    assert sys.argv[1:]==["--quick","node","--version"] and Path.cwd().name=="probe"\n    subprocess.run([os.environ["NODE_BIN"], "--version"], check=True)\n    assert os.environ["LANG"] == "C.UTF-8" and Path("../../fmt.py").exists()\n    print("package control")\n    sys.exit(0)\nhead, tree =')
            repo.write("script/n.py", recipe)
            evolved = recipe.replace(b"commands = []", b'assert os.path.isabs(os.environ["NODE_BIN"])\ncommands = []')
            repo.write("text", text.replace(b"start", b"first"))
            repo.write("status", text.replace(b"start", b"temporary"))
            one = repo.commit("Document conventions")
            repo.write("text", text.replace(b"start", b"first").replace(b"end", b"second"))
            repo.write("status", text.replace(b"end", b"done"))
            two = repo.commit("Refine conventions")
            repo.write("fmt.py", b'def fmt(value): return value\n')
            three = repo.commit("Add formatter")
            repo.switch("incoming", create_from=base)
            incoming = text.replace(b"\n10\n", b"\nother\n")
            repo.write("text", incoming)
            repo.write("status", text.replace(b"start", b"upstream"))
            target = repo.commit("Upstream")
            repo.switch("main")
            journal = repo.path / ".git/forksync-directed"
            inputs = repo.path / "node_modules/.forksync-inputs"
            history, exits, checks = [], [], []

            def respond(body):
                state = json.loads((inputs / "batch-state.json").read_bytes())
                n = state["turn"]
                fresh = n not in history
                history.append(n)
                if state["role"] == "implement":
                    if n == 1 and fresh:
                        return ProviderReply(tool_calls=(
                            ToolCall("recipe", "write", dict(path="script/n.py", content=evolved.decode())),
                            ToolCall("guide", "write", dict(path="guide.md", content="Formatter convention\n")),
                            ToolCall("test", "write", dict(path="test_format.py", content=(
                                'from fmt import fmt\nassert fmt(" hello ") == "hello"\n'
                                'import sys\nsys.stdout.buffer.write(b"\\xff" * (16 * 1024 * 1024) + b"\\npassed\\n")\n')))))
                    if n == 3 and fresh:
                        exits.append(state["latest_validation"]["exit_code"])
                        failure = state["latest_validation"]["failure_excerpts"]["format"]
                        checks.append("AssertionError" in failure["tail"] and not state["latest_validation"]["verified_logs"])
                        return ProviderReply(tool_calls=(ToolCall("repair", "write",
                            dict(path="fmt.py", content="def fmt(value): return value.strip()\n")),))
                    return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                        status="ready_for_acceptance", summary="Respect input conventions.", remaining_obligations=[],
                        blockers=[], knowledge_proposals={}, findings_addressed=[],
                        owners={"guide.md": 1, "test_format.py": 3, "status": 2})))
                if n == 2 and fresh:
                    checks.append((inputs / "candidate-recipe.py").read_bytes() == evolved and
                                  (inputs / "n.py").read_bytes() == recipe)
                    return ProviderReply(tool_calls=(ToolCall("package", "shell", dict(
                        command=state["approved_commands"][0], description="Check the package")) ,))
                if n == 2:
                    checks.append("package control" in str(body["messages"][-1]["content"]))
                if state["purpose"] == "final":
                    exits.append(state["latest_validation"]["exit_code"])
                    checks.append(state["latest_validation"]["verified_logs"]["format"]["bytes"] > 16 * 1024 * 1024)
                    checks.append(state["latest_validation"]["recipe_sha256"] == hashlib.sha256(evolved).hexdigest())
                    checks.append("AssertionError" in state["prior_failures"][0]["failure_excerpts"]["format"]["tail"])
                    checks.append(not json.loads((inputs / "history.json").read_bytes())["focused_commands"][0]["applicable"])
                return ProviderReply(text=json.dumps(dict(review_ref=state["review_ref"], purpose=state["purpose"],
                    verdict="pass", findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
                    validation_assessment="Review formatting assertions.")))

            with ScriptedProvider(respond) as provider:
                env = profile(repo, provider)
                env.update(FORKSYNC_MAX_MODEL_TURNS="6", FORKSYNC_MAX_VALIDATION_RUNS="2",
                           PATH="/opt/homebrew/bin:/usr/bin:/bin",
                           FORKSYNC_TOOL_PATHS=json.dumps({"NODE_BIN": shutil.which("node")}),
                           FORKSYNC_PUBLIC_FAILURE_LOGS='["format"]',
                           FORKSYNC_RECIPE_CHECKS=json.dumps([dict(workdir="packages/probe", argv=["--quick", "node", "--version"])]))
                def invoke(*args, answer=""):
                    result = subprocess.run(["/usr/bin/time", "-l", cli, *args, "--json"], cwd=repo.path, env=env,
                                            input=answer, capture_output=True, text=True, timeout=360)
                    peak = [line.strip() for line in result.stderr.splitlines() if "maximum resident set size" in line]
                    print(args[0], peak, flush=True)
                    self.assertEqual(result.returncode, 0, result.stderr[-1500:] + result.stdout[-800:])
                    return json.loads(result.stdout)
                try:
                    start = time.monotonic()
                    data = invoke("run", "--target", target, "--deliver", answer="y\n")
                    self.assertEqual(data["consumption"]["validation_runs"], 2)
                    self.assertEqual(exits, [1, 0])
                    self.assertEqual(checks, [True] * 7)
                    self.assertEqual(history, [1, 1, 2, 2, 3, 3, 4, 5])
                    chain = repo.text("rev-list", "--reverse", target + ".." + DEST).splitlines()
                    self.assertEqual(len(chain), 3)
                    for parent, commit, prior in zip([target, *chain[:-1]], chain, [one, two, three], strict=True):
                        self.assertEqual(repo.text("rev-list", "-1", "--parents", commit), commit + " " + parent)
                        self.assertEqual(metadata(repo, commit), metadata(repo, prior))
                    self.assertEqual(repo.git("show", chain[0] + ":text").stdout, incoming.replace(b"start", b"first"))
                    self.assertEqual(repo.git("show", chain[1] + ":text").stdout,
                                     incoming.replace(b"start", b"first").replace(b"end", b"second"))
                    self.assertEqual(repo.git("show", chain[0] + ":status").stdout, text.replace(b"start", b"upstream"))
                    self.assertEqual(repo.git("show", chain[1] + ":status").stdout,
                                     text.replace(b"start", b"upstream").replace(b"end", b"done"))
                    self.assertEqual(repo.git("show", chain[0] + ":guide.md").stdout, b"Formatter convention\n")
                    self.assertEqual(repo.rev_parse("HEAD^{tree}"), data["current_checkpoint"]["tree"])
                    self.assertEqual(repo.text("status", "--porcelain"), "")
                    files = list(journal.glob("b-*/turn-*/inputs/batch-state.json"))
                    self.assertEqual(len(files), 5)
                    largest = max(p.stat().st_size for p in files)
                    self.assertLess(largest, 128 * 1024)
                    elapsed = time.monotonic() - start
                    timings = []
                    for args in [("status",), ("resume", "--run-id", data["run_id"])]:
                        start = time.monotonic()
                        self.assertEqual(invoke(*args)["accepted"], data["accepted"])
                        timings.append(round(time.monotonic() - start, 2))
                    self.assertEqual(len(provider.requests), 8)
                    print("Three commits", round(elapsed, 2), "status/resume", timings, "state bytes", largest,
                          "db bytes", (journal/"state.db").stat().st_size, flush=True)
                finally:
                    cleanup(journal, env)
