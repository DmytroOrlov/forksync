"""Public delivery across two endpoints, using only private disposable services."""
import hashlib
import json
import os
from pathlib import Path
import signal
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
RECIPE = b'''import hashlib, json, os, subprocess, sys, zipfile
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


def fixture(repo):
    repo.write(".gitignore", b"node_modules/\n")
    repo.write("old.py", b"def allow(x): return True\n")
    repo.write("main.py", b"from old import allow\n")
    repo.write("directory.py", b"def ask(path): return False\n")
    repo.write("shared", b"before\nanchor\nend\n")
    base = repo.commit("base")
    for name in ("contract", "keepers", "seams", "validation"):
        repo.write("docs/fork/" + name + ".md", POLICY)
    repo.write(".specify/memory/constitution.md", b"Keep all assertions.\n")
    repo.write("script/n.py", RECIPE)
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
                        with sqlite3.connect(env["OPENCODE_DB"]) as db:
                            native_ids = {row[0] for row in db.execute("SELECT id FROM session_message WHERE type='user'")}
                        self.assertTrue({t["message"] for t in data["turns"]} <= native_ids)
                        print("Delivery", target, chain, "elapsed", round(time.monotonic()-since, 1),
                              "turns", turns, "runs", runs, "provider", len(provider.requests), flush=True)
                        refs, start = chain, target
                        # The accepted plan supplies the verified role and binary defaults.
                        if target == first:
                            env.pop("FORKSYNC_MODEL")
                            env.pop("FORKSYNC_OPENCODE")
                    self.assertEqual(len({r[1] for r in reviews[:5]}), 3)
                    self.assertEqual(len({r[2] for r in reviews[:5]}), 1)
                    self.assertEqual(reviews[4], reviews[5])
                    self.assertEqual(len(list(repo.root.glob("*.zip"))), 3)
                    for path in repo.root.glob("*.zip"):
                        with zipfile.ZipFile(path) as evidence:
                            self.assertEqual(json.loads(evidence.read("receipt.json"))["exit"], 0)
                            for c in json.loads(evidence.read("commands.json")):
                                self.assertEqual(hashlib.sha256(evidence.read(c["log"])).hexdigest(), c["sha256"])
                    with sqlite3.connect(env["OPENCODE_DB"]) as db:
                        ids = db.execute("SELECT id FROM session_message WHERE type='user'").fetchall()
                    self.assertEqual(len(ids), 12)
                    self.assertEqual(len(set(ids)), len(ids))
                finally:
                    cleanup(journal, initial_profile)

    def test_conflict_single_and_focused_review(self):
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        checks, turns, seen = [], [], set()
        command = "grep -x generation shared"
        with DisposableRepository() as repo:
            base, original, _, _ = fixture(repo)
            repo.switch("conflicted", create_from=base)
            repo.write("old.py", b'def allow(x): return x == "trusted"\n')
            target = repo.commit("Enforce the upstream allow list")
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
                        return ProviderReply(tool_calls=tuple(ToolCall("edit" + str(i), "write", dict(path=k, content=v))
                            for i, (k, v) in enumerate([("test_tls.py", TLS), ("test_approval.py", APPROVAL),
                                ("script/n.py", RECIPE.decode() + "# validated both policies\n")])))
                    return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                        status="continue" if n == 1 else "ready_for_acceptance",
                        summary="Resolve both policies and supply direct checks.", blockers=[], knowledge_proposals={},
                        remaining_obligations=["Supply regression checks."] if n == 1 else [], findings_addressed=ids)))
                checks.append(state["final_candidate"]["recipe"]["sha256"] != state["original_recipe"]["sha256"])
                verdict = dict(review_ref=state["review_ref"], purpose=state["purpose"], verdict="pass", findings=[],
                    missing_evidence=[], resolved_finding_ids=ids, knowledge_proposals={},
                    validation_assessment="Observed the actual telemetry text and reviewed both regression checks.")
                if n == 3:
                    verdict.update(verdict="findings", findings=[dict(id="generation", blocking=True, runtime=True,
                        owner="telemetry", requirement="Keep the generation field", evidence="Conflict resolution",
                        required_outcome="Confirm exact value", decisive_verification="Check the resulting line",
                        observations=["generation"], operations=[dict(command="grep -x 'generation' shared")])])
                elif n == 5 and fresh:
                    return ProviderReply(tool_calls=(ToolCall("focused", "shell", dict(
                        command=command, description="Confirm generation field")),))
                else:
                    if n == 6:
                        evidence = json.loads((inputs / "history.json").read_bytes())["focused_commands"]
                        checks.append(any(f["ref"] == "W5.1" and f["output"] == "generation\n" and
                                          f["exit_code"] == 0 and f["applicable"] for f in evidence))
                    verdict["resolutions"] = {k: dict(basis="current" if n == 5 else "W5.1",
                        explanation="Literal generation line on this unchanged candidate.") for k in ids}
                return ProviderReply(text=json.dumps(verdict))

            with ScriptedProvider(respond) as provider:
                env = profile(repo, provider)
                env.update(FORKSYNC_FOCUSED_COMMANDS=json.dumps([command]), FORKSYNC_MAX_MODEL_TURNS="6")
                try:
                    result = subprocess.run([cli, "run", "--target", target, "--series", "single", "--deliver", "--json"],
                        cwd=repo.path, env=env, input="y\n", capture_output=True, text=True, timeout=420)
                    self.assertEqual(result.returncode, 0, result.stderr[-1600:] + result.stdout[-800:])
                    self.assertEqual(turns, [1, 1, 2, 2, 3, 4, 5, 5, 6])
                    self.assertTrue(all(checks))
                    data = json.loads(result.stdout)
                    self.assertEqual(data["consumption"]["validation_runs"], 1)
                    self.assertEqual(repo.rev_parse("HEAD^"), target)
                    self.assertEqual(repo.rev_parse(DEST), repo.rev_parse("HEAD"))
                    self.assertEqual(repo.rev_parse("main"), original[-1])
                    self.assertEqual(repo.text("status", "--porcelain"), "")
                finally:
                    cleanup(journal, env)
