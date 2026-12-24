"""Cross-check the small status projection in a disposable, offline clone."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from forksync.directed import state

JVM = ROOT / "target/universal/stage/bin/forksync-probe"
NATIVE = ROOT / "target/native/forksync-probe"


def projection(common, head):
    expected = {"head": head, "batch": None}
    layout = SimpleNamespace(common_dir=common)
    if (state.state_directory(layout) / "state.db").is_file():
        with state.DirectedStore(layout) as store:
            batch = store.batch()
            pending = store.pending()
            if batch:
                expected["batch"] = {k: batch[k] for k in ("batch_id", "status", "next_operation")}
                expected["batch"]["pending_effect"] = (
                    {k: pending[k] for k in ("effect_id", "kind")} if pending else None
                )
    return expected


def seed(db):
    authority = {"config": {"project_id": "probe"}}
    con = sqlite3.connect(db)
    with con:
        con.executescript(state.SCHEMA)
        for key, status, op in (("z-old", "accepted", "done"), ('b-"тест"', "hold", "implement")):
            con.execute("INSERT INTO batches VALUES (?,?,?,?,?,?,?)",
                        (key, "probe", status, state.canonical(authority), state.identity(authority), op, "{}"))
        con.execute("INSERT INTO effects VALUES (?,?,'prompt','pending','{}',NULL,0,NULL)",
                    ("e-1", key))
    con.close()


def snapshot(common):
    # Include refs, index, SQLite sidecars and database contents, even on failure.
    return {str(p.relative_to(common)): hashlib.sha256(p.read_bytes()).digest()
            for p in common.rglob("*") if p.is_file() and not p.is_symlink()}


def exercise(work, programs):
    if "native" in programs:
        standalone = work / "standalone"
        standalone.mkdir()
        programs["native"] = Path(shutil.copy2(programs["native"], standalone))
    home = work / "home"
    home.mkdir()
    repo = work / "checkout with spaces"
    repo.mkdir()
    env = dict(PATH="/usr/bin:/bin", HOME=str(home), TMPDIR=str(work),
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
               LC_ALL="C", LANG="C")

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, env=env, text=True).strip()

    git("init", "-q")
    git("-c", "user.name=Probe", "-c", "user.email=probe@example.invalid",
        "commit", "-q", "--allow-empty", "-m", "offline fixture")
    head = git("rev-parse", "HEAD")
    common = repo / ".git"
    journal = common / "forksync-directed"
    db = journal / "state.db"

    def run(kind, *args, exit_code=0):
        child = env.copy()
        if kind == "jvm":
            child["JAVA_HOME"] = os.environ["JAVA_HOME"]
            child["PATH"] = child["JAVA_HOME"] + "/bin:" + child["PATH"]
        # The native child receives no JAVA_HOME, CLASSPATH or sbt directory.
        started = time.monotonic_ns()
        result = subprocess.run([str(programs[kind]), *args], cwd=repo, env=child,
                                capture_output=True, timeout=60, encoding="utf-8")
        elapsed = (time.monotonic_ns() - started) / 1e6
        if result.returncode != exit_code or (exit_code and result.stdout):
            raise RuntimeError(f"{kind} {args} exit {result.returncode}, expected {exit_code}\n"
                               f"stdout={result.stdout!r}\nstderr={result.stderr}")
        if exit_code == 2 and not any(marker in result.stderr for marker in
                                      ("offline snapshot", "SQLITE_NOTADB", "not a database")):
            raise RuntimeError(f"Unexpected rejection from {kind}: {result.stderr}")
        if result.stderr and not exit_code:
            print(result.stderr, file=sys.stderr, end="")
        return result.stdout.strip(), elapsed

    status = ("directed", "status", "--json")

    def check(label, error=False, repeats=1):
        before = snapshot(common)
        expected = None if error else projection(common, head)
        for kind in programs:
            samples = []
            for _ in range(repeats):
                output, elapsed = run(kind, *status, exit_code=2 if error else 0)
                if not error and json.loads(output) != expected:
                    raise RuntimeError(f"{kind} {label}: {output!r} != {expected!r}")
                if snapshot(common) != before:
                    raise RuntimeError(f"{kind} changed Git or SQLite files during {label}")
                samples.append(elapsed)
            if repeats > 1:
                print(f"{kind} median of {repeats} process launches: {statistics.median(samples):.1f} ms")
        print(f"PASS {label}", flush=True)

    for kind in programs:
        runtime = run(kind, "--runtime")[0]
        if runtime != {"jvm": "jvm", "native": "runtime"}[kind]:
            raise RuntimeError(f"Unexpected {kind} image code: {runtime!r}")
        run(kind, "directed", "run", exit_code=64)
        print(f"PASS {kind} runtime and refusal of mutating command", flush=True)

    check("fresh checkout without a journal")
    journal.mkdir()
    seed(db)
    check("newest batch and pending prompt", repeats=5)
    con = sqlite3.connect(db)
    with con:
        con.execute("UPDATE effects SET status='completed', observed_json='{}', completed_at=1")
        con.execute("UPDATE batches SET status='accepted', next_operation='done' WHERE status='hold'")
    con.close()
    check("accepted after restart")
    wal = journal / "state.db-wal"
    wal.touch()
    check("reject a WAL sidecar", error=True)
    wal.unlink()
    db.write_bytes(b"not a database")
    check("reject a corrupt database", error=True)

    # The self-check must work even when status cannot open the checkout's DB.
    before = snapshot(common)
    for kind in programs:
        output, _ = run(kind, "self-check", "--json")
        expected = {"runtime": kind, "head": head, "sqlite": "ok", "pty": "ok",
                    "signal": "SIGINT", "child_exit": 42}
        if json.loads(output) != expected or snapshot(common) != before:
            raise RuntimeError(f"{kind} self-check failed or changed the checkout: {output!r}")
        print(f"PASS {kind} isolated SQLite and PTY interrupt", flush=True)


if __name__ == "__main__":
    programs = {"jvm": JVM}
    if sys.argv[1:] == ["--native"]:
        programs["native"] = NATIVE
    elif sys.argv[1:]:
        raise SystemExit("Usage: check.py [--native]")
    with tempfile.TemporaryDirectory(prefix="forksync-fixture-") as directory:
        exercise(Path(directory).resolve(), programs)
