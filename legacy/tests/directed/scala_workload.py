"""Opt-in scale measurement with actual Git, native sessions and local delivery."""
import hashlib
import json
import os
from pathlib import Path
import random
import shlex
import shutil
import subprocess
from tempfile import TemporaryFile
import time
import unittest

from tests.directed.test_scala_delivery import RECIPE, cleanup, fixture, profile
from tests.support.git_fixture import DisposableRepository
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider


def workload(repo):
    base, original, _, _ = fixture(repo)
    repo.git("config", "gc.auto", "0")
    repo.switch("scale", create_from=base)
    for i in range(6000):
        repo.write(f"src/{i//60:03}/file{i:04}.py", f"class Item{i}:\n    enabled = True\n".encode())
    repo.write("src/drop.py", b"old = True\n")
    repo.write("src/owner.py", b"import sys\nowner = 13\n")
    root = repo.commit("Many files")
    delta = bytearray()
    for i in range(5000):
        delta.extend(f"commit refs/heads/up\ncommitter Fixture <n@invalid> {1710000000+i} +0000\ndata 6\nupdate\n".encode())
        if not i:
            delta.extend(f"from {root}\n".encode())
        delta.extend(f"M 100644 inline incoming/{i%800}.md\ndata 8\n{i:08d}\n".encode())
    repo.git("fast-import", "--quiet", input_bytes=bytes(delta))
    repo.switch("up")
    repo.git("mv", "src/owner.py", "src/active.py")
    repo.remove("src/drop.py")
    target = repo.commit("Move owner and retire old implementation")
    repo.switch("scale")
    for slot, reference in enumerate(original):
        repo.git("cherry-pick", "--no-commit", reference)
        for i in range(slot * 120, (slot + 1) * 120):
            repo.write(f"src/{i//60:03}/file{i:04}.py", f"class Item{i}:\n    enabled = False\n".encode())
        if slot == 0:
            repo.write("script/n.py", RECIPE.replace(b'["tls", "approval"]', b'["ok"]'))
            repo.write("test_ok.py", b'from src.active import owner\nassert owner==37\nprint("verified")\n')
        if slot == 1:
            repo.write("src/owner.py", b"import sys\nowner = 37\n")
            repo.write("large.txt", b"word word word word\n" * 100000)
        if slot == 2:
            repo.write("binary.dat", random.Random(37).randbytes(3 * 1024 * 1024))
        repo.commit(f"Responsibility {slot}")
    return target


def usage(root):
    return sum(f.stat().st_size for f in root.rglob("*") if f.is_file())


class Scale(unittest.TestCase):
    def test_delivery(self):
        cli = Path(os.environ["FORKSYNC_SCALA_TEST"]).resolve(strict=True)
        repo = self.enterContext(DisposableRepository())
        target = workload(repo)
        binary = repo.rev_parse("HEAD:binary.dat")
        journal = repo.path / ".git/forksync-directed"
        inputs = repo.path / "node_modules/.forksync-inputs"

        def decide(body):
            state = json.loads((inputs / "batch-state.json").read_bytes())
            if state["role"] == "implement":
                return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1",
                    status="ready_for_acceptance", summary="Assign renamed owner to slot 2", remaining_obligations=[],
                    blockers=[], knowledge_proposals={}, findings_addressed=[], owners={"src/active.py": 2})))
            return ProviderReply(text=json.dumps(dict(review_ref=state["review_ref"], purpose=state["purpose"],
                verdict="pass", findings=[], missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={},
                validation_assessment="Check the renamed implementation.")))

        provider = self.enterContext(ScriptedProvider(decide))
        env = profile(repo, provider)
        self.addCleanup(cleanup, journal, env)
        env.update(FORKSYNC_MAX_MODEL_TURNS="4", FORKSYNC_MAX_VALIDATION_RUNS="1", FORKSYNC_TURN_SECONDS="300")
        log = repo.root / "git.log"
        shim = repo.root / "shim"
        shim.mkdir()
        executable = shutil.which("git")
        self.assertIsNotNone(executable, "Git is required on PATH")
        git = shlex.quote(executable)
        (shim / "git").write_text(f'#!/bin/sh\nunset TELEGRAM TELEGRAM_CHAT_ID\n'
                                  f'printf "%s\\n" "$*" >> {shlex.quote(str(log))}\nexec {git} "$@"\n')
        (shim / "git").chmod(0o755)
        env["PATH"] = str(shim) + ":" + env["PATH"]

        def count():
            commands = log.read_text().splitlines()
            return dict(git=len(commands), status=sum(" status --porcelain" in x for x in commands),
                        index=sum(" ls-files -v" in x for x in commands))

        def call(*args):
            log.write_text("")
            start = time.monotonic()
            marks = ("Approve this", " | draft ", " | activate ", " | implement inputs", "dispatch ",
                     "Validation ", "Shaped ", "maximum resident", " real ")
            with TemporaryFile() as output, subprocess.Popen(
                ["/usr/bin/time", "-l", cli, *args, "--json"], env=env, cwd=repo.path, stdin=subprocess.PIPE,
                stdout=output, stderr=subprocess.PIPE, text=True,
            ) as proc:
                if args[0] == "run":
                    proc.stdin.write("y\n")
                proc.stdin.close()
                for line in proc.stderr:
                    if any(s in line for s in marks):
                        print(round(time.monotonic() - start, 2), count(), line.strip()[:120], flush=True)
                code = proc.wait(timeout=10)
                elapsed = round(time.monotonic() - start, 2)
                output.seek(0)
                data = json.load(output)
            print(args[0], elapsed, count(), "fixture", usage(repo.root), "journal", usage(journal), flush=True)
            self.assertEqual(code, 0, (data.get("blocker"), data.get("detail")))
            return data

        print("initial", usage(repo.root), flush=True)
        data = call("run", "--target", target, "--deliver")
        self.assertEqual(len(repo.text("rev-list", target + "..HEAD").splitlines()), 5)
        self.assertEqual(repo.rev_parse("HEAD:binary.dat"), binary)
        self.assertEqual(data["consumption"]["validation_runs"], 1)
        self.assertEqual(len(provider.requests), 3)
        print("state.db", (journal / "state.db").stat().st_size, flush=True)
        evidence = sorted(journal.glob("b-*/turn-*/inputs"))
        self.assertEqual(len(evidence), 3)
        for folder in evidence:
            patch = (folder / "changes.patch").read_bytes()
            self.assertTrue(binary.encode() in patch and b"large.txt" in patch, folder)
            print(folder.parent.name, {f.name: f.stat().st_size for f in folder.iterdir()},
                  hashlib.sha256(patch).hexdigest(), "base85", b"GIT binary patch" in patch, flush=True)
        call("status")
        for _ in range(2):
            self.assertEqual(call("resume", "--run-id", data["run_id"])["status"], "accepted")
        self.assertEqual(len(provider.requests), 3)
