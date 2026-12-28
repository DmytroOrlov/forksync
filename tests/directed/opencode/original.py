"""Loopback rehearsal on a fresh output of projects/opencode/prepare.py. Deliberately stops before repair."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import subprocess
from types import SimpleNamespace

from projects.opencode.prepare import ARCHIVE, OBSERVERS, PATH, TREES, checks, sha
from tests.directed.opencode.qualification import E, F, REFS, REGISTRY, U, check_registrations, deliver, implementation
from tests.directed.test_scala_delivery import DEST, profile
from tests.directed.test_scala_procedure import LINT, UPDATED
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider, ToolCall

DRAFT = "5844da9e51f703aa5def6b906862aeb107e3bf8a"
REFERENCE = "node_modules/.forksync-inputs/project-checks.md"
MODEL = "gpt-6.2-sol"
RECIPE = "script/n.py"
ORIGINAL_CLIENT = "d2b67f73cff729df2dbd9f04e274ca5977aacffd9eb93caceb958f99033871b8"


def read_result(reply):
    lines = re.findall(r"^\d+: (.*)$", reply, re.M)
    assert lines, reply[:300]
    return "\n".join(lines) + "\n"


def request(body, state):
    assert body["model"] == MODEL and state["role"] == "implement"
    tools = {v["function"]["name"] for v in body["tools"]}
    assert {"read", "patch", "git_source", "shell"} <= tools and not {"edit", "write"} & tools, tools
    assert (state["U0"], state["F0"], state["E"], state["reference_series"]) == (U, F, E, REFS)
    assert state["draft"]["tree"] == DRAFT
    turn = state["turn"]
    transcript = body["messages"]
    results = {m["tool_call_id"]: m["content"] for m in transcript if m["role"] == "tool"}
    print("Request", turn, list(results), state["current_tree"], flush=True)
    if turn == 1:
        if not results:
            print("Offered", sorted(tools), flush=True)
            return ProviderReply(tool_calls=(ToolCall("api", "read", dict(path="packages/cli-rs/script/gen/api.ts", limit=15)),))
        assert "../rust/methods.ts" in results["api"]
        if "ai" not in results:
            command, = [c for c in state["approved_commands"] if "test/http-timeout.test.ts" in c]
            assert command in str(transcript)
            return ProviderReply(tool_calls=(ToolCall("ai", "shell", dict(command=command, background=False, timeout=600000,
                description="Run the approved timeout and executor controls")),))
        print("Original focused check", results["ai"][-500:], flush=True)
        assert re.search(r"[1-9]\d* pass\s+0 fail", results["ai"]), results["ai"][-500:]
        assert '"exit": 0' in results["ai"] and '"cleanup_errors": []' in results["ai"]
        return implementation("continue", "Read the dispatcher dependencies. Run both project generators.", operation="generate")
    generated = state["procedure_results"][0]
    assert generated["passed"] and len(generated["executions"]) == 3, generated.get("diagnostic")
    if turn == 2:
        if not results:
            assert REFERENCE in str(transcript)
            return ProviderReply(tool_calls=(ToolCall("checks", "read", dict(path=REFERENCE)),))
        # Replay only the actual model-visible document through the native tool.
        if "integrate" not in results:
            text = read_result(results["checks"])
            assert text == checks(), (len(text), sha(text.encode()), text[-220:])
            return ProviderReply(tool_calls=(ToolCall("integrate", "patch",
                dict(patchText=text[text.index("*** Begin Patch"):])),))
        assert "Success. Updated" in results["integrate"], results["integrate"][:700]
        return implementation("continue", "Preflight the integrated project checks against the merged scripts.",
                              operation="preflight")
    if turn == 3:
        previous = state["procedure_results"][-1]
        assert not previous["passed"] and "scripts: lint" in previous["diagnostic"], previous
        if not results:
            return ProviderReply(tool_calls=(ToolCall("manifest", "read", dict(path="package.json")),
                ToolCall("inventory", "read", dict(path=RECIPE, offset=200, limit=140))))
        if "refresh" not in results:
            # The only reviewed entrypoint change in this specimen. Refuse all
            # other changes. Do not copy the whole scripts object into the recipe.
            lint = json.loads(read_result(results["manifest"]))["scripts"]["lint"]
            assert lint == UPDATED
            prior, = [line for line in read_result(results["inventory"]).splitlines() if LINT in line]
            patch = f"*** Begin Patch\n*** Update File: {RECIPE}\n@@\n-{prior}\n+{prior.replace(LINT, lint)}\n*** End Patch"
            return ProviderReply(tool_calls=(ToolCall("refresh", "patch", dict(patchText=patch)),))
        assert "Success. Updated" in results["refresh"], results["refresh"][:700]
        return implementation("continue", "Verify the revised reviewed lint command. Keep every original lane.",
                              operation="preflight")
    assert turn == 4
    return implementation("hold", "This exercise leaves runtime conflicts, ownership, readiness and validation open.")


def prepared_settings(root):
    settings_file, = [f for f in (root / "settings.sh", root / "rehearsal.sh") if f.is_file()]
    words = shlex.split(settings_file.read_text())
    assert all(w == "export" for w in words[::2])
    settings = dict(v.split("=", 1) for v in words[1::2])
    assert settings.keys() == {"HOME", "PATH", "FORKSYNC_TOOL_PATHS", "FORKSYNC_PROCEDURE", "FORKSYNC_PROJECT_CHECKS",
                               "FORKSYNC_MAX_MODEL_TURNS", "FORKSYNC_MAX_VALIDATION_RUNS", "FORKSYNC_ACTIVE_SECONDS",
                               "FORKSYNC_RECIPE_CHECKS", "FORKSYNC_FOCUSED_COMMANDS"}
    assert settings["HOME"] == str(root / "home") and settings["PATH"] == PATH
    assert settings["FORKSYNC_PROJECT_CHECKS"] == checks()
    # Canonical public selection in both original approvals, including
    # signal whitespace, transitive sources, output order and protocol check.
    grant = json.loads(settings["FORKSYNC_PROCEDURE"])
    assert grant["script"] == "generate" and [s["script"] for s in grant["additional"]] == ["migration"]
    original = {k: grant[k] for k in ("workdir", "outputs", "signals")}
    original["inputs"] = {p: d for p, d in grant["inputs"].items() if not p.startswith("packages/core/")}
    original["lanes"] = grant["lanes"][:2]
    assert sha(json.dumps(original, sort_keys=True, separators=(",", ":")).encode()) == ORIGINAL_CLIENT
    return settings


def run(root):
    repo = SimpleNamespace(root=root, path=root / "repo")
    settings = prepared_settings(root)
    assert not (repo.path / ".git/forksync-directed").exists()
    inputs = repo.path / "node_modules/.forksync-inputs"
    errors = []

    def respond(body):
        try:
            return request(body, json.loads((inputs / "batch-state.json").read_bytes()))
        except Exception as error:
            print("Unexpected fixture response", repr(error)[:850], flush=True)
            errors.append(error)
            return implementation("hold", "Fixture expectation failed. Stop the exercise.")

    with ScriptedProvider(respond) as provider:
        env = profile(repo, provider)
        env.update(settings)
        env.update(FORKSYNC_TURN_SECONDS="360", FORKSYNC_ACTIVE_SECONDS="1650", FORKSYNC_MAX_MODEL_TURNS="4",
                   FORKSYNC_MODEL=f"scripted/{MODEL}#low")
        assert env["FORKSYNC_LOOPBACK"] == provider.base_url
        result = deliver(repo, env, F, explicit_series=False)
        if errors:
            raise errors[0]
    verify(repo, result, env)


def verify(repo, result, env):
    def git(*args):
        return subprocess.check_output(["git", *args], env=env, cwd=repo.path, timeout=60)

    assert result["blocker"]["code"] == "DIRECTED_IMPLEMENT_HOLD", result.get("blocker")
    assert result["writer_released"] and result.get("pending_effect") is None
    assert not result.get("accepted") and result["consumption"]["validation_runs"] == 0
    assert git("rev-parse", DEST).decode().strip() == F
    draft = result["draft"]
    assert git("rev-parse", draft["commit"] + "^{tree}").decode().strip() == DRAFT
    conflicts = draft["conflicted_paths"]
    assert len(conflicts) == 38 and sum(len(re.findall(b"^<<<<<<< ", git("show", DRAFT + ":" + path), re.M))
                                        for path in conflicts) == 51
    generated, rejected, preflight = result["procedure_results"]
    assert [r["passed"] for r in (generated, rejected, preflight)] == [True, False, True], preflight.get("diagnostic")
    assert [e["exit"] for r in (generated, rejected, preflight) for e in r["executions"]] == [0, 0, 0, 1, 0]
    assert all(e["released"] for r in (generated, rejected, preflight) for e in r["executions"])
    paths = {d["path"] for d in generated["delta"]}
    assert REGISTRY in paths and len(paths) == 8
    assert paths <= set(conflicts)
    revision = generated["revision"]["commit"]
    assert paths == set(git("diff", "--name-only", revision + "^", revision).decode().splitlines())
    for delta in generated["delta"]:
        data = git("show", generated["revision"]["commit"] + ":" + delta["path"])
        assert sha(data) == delta["sha256"] and not re.search(b"^<<<<<<< ", data, re.M)
    assert preflight["source"]["commit"] == git("rev-parse", "HEAD").decode().strip()
    changes = git("diff", "--name-only", generated["revision"]["commit"], "HEAD").decode().splitlines()
    assert set(changes) == {RECIPE, *OBSERVERS}, changes
    assert not git("status", "--porcelain")
    with (repo.path / ".git/forksync/controller.lock").open() as lock:
        fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
    print("Verified", result["batch_id"], DRAFT, "through", preflight["source"], changes, flush=True)


def components(root):
    """Run only independent components in a second checkout after the scripted HOLD."""
    settings = prepared_settings(root)
    result = json.loads((root / "run.json").read_bytes())
    tools = json.loads(settings["FORKSYNC_TOOL_PATHS"])
    source = SimpleNamespace(root=root, path=root / "repo")
    env = dict(PATH=PATH, HOME=str(root / "home"), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               GIT_ALLOW_PROTOCOL="file", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1")
    verify(source, result, env)
    commit = result["procedure_results"][-1]["source"]["commit"]
    work = root / "components"
    repo = work / "repo"
    repo.mkdir(parents=True)
    for args in (["init", "-q"], ["fetch", "--quiet", "--depth=1", "--no-tags", source.path, commit],
                 ["switch", "--quiet", "--detach", commit]):
        subprocess.run(["git", *args], env=env, cwd=repo, check=True, timeout=120)
    original = work / "original.py"
    original.write_bytes(subprocess.check_output(["git", "show", F + ":" + RECIPE], env=env, cwd=source.path, timeout=20))
    frozen, candidate = [runpy.run_path(str(p)) for p in (original, repo / RECIPE)]
    plan = candidate["PLAN"]
    lanes = {v["id"]: v for v in plan}
    assert len(lanes) == len(plan) and plan[:len(frozen["PLAN"])] == frozen["PLAN"]
    for key in ("EXCLUSIONS", "BASELINE_EXCLUSIONS", "OPEN_FILE_SETUP_ISSUE", "GUI_INVENTORY_SHA256", "TEST_MANIFESTS"):
        assert candidate[key] == frozen[key], key
    assert frozen["REVIEWED_SCRIPTS"]["package.json"]["lint"] == LINT
    frozen["REVIEWED_SCRIPTS"]["package.json"]["lint"] = UPDATED
    assert candidate["REVIEWED_SCRIPTS"] == frozen["REVIEWED_SCRIPTS"]
    print("Original lanes", len(frozen["PLAN"]), "with additions", len(plan))
    grant = json.loads(settings["FORKSYNC_PROCEDURE"])
    required = {lane for step in (grant, *grant["additional"]) for lane in step["lanes"]}
    assert required == lanes.keys(), required ^ lanes.keys()
    for grant_check in json.loads(settings["FORKSYNC_RECIPE_CHECKS"]):
        for arg in grant_check["argv"]:
            if arg.startswith("test/"):
                assert (repo / grant_check["workdir"] / arg).is_file(), arg
    os.environ.update(tools)
    private_bin, selected = candidate["prepare_tools"](work)
    assert {name.upper().replace("-", "_") + "_BIN": tool["path"] for name, tool in selected.items()} == tools
    (work / "tools.json").write_text(json.dumps(selected, indent=2))

    def execute(label, argv, cwd, extra):
        environment = candidate["env_for"](work / label, private_bin) | extra
        log = work / (label + ".log")
        with log.open("xb") as out:
            p = subprocess.run(argv, cwd=cwd, env=environment, timeout=180, stdout=out, stderr=subprocess.STDOUT)
        text = log.read_text()
        print(label, p.returncode, log, flush=True)
        assert p.returncode == 0, text[-1200:]
        return text

    execute("locked-install", ["bun", "install", "--frozen-lockfile", "--offline"], repo,
            {"BUN_INSTALL_CACHE_DIR": str(root / "home/.bun/install/cache")})
    for role, tree in TREES.items():
        # A shallow validation checkout cannot supply the out-of-ancestry
        # observers. No partial staging or fallback to a network or local tag.
        folder = repo / ".cache/fork-observations" / role
        try:
            candidate["stage_observers"](repo, repo, role)
        except subprocess.CalledProcessError as error:
            assert "rev-parse" in error.cmd and ARCHIVE in error.cmd[-1] and not folder.exists(), error
        else:
            raise AssertionError("Unexpected archive in shallow checkout")
        candidate["stage_observers"](source.path, repo, role)
        entries = candidate["git"](source.path, "ls-tree", tree).decode().splitlines()
        assert sorted(f.name for f in folder.iterdir()) == [e.split()[3] for e in entries]
        for entry in entries:
            _, _, oid, name = entry.split()
            file = folder / name
            assert file.read_bytes() == candidate["git"](source.path, "cat-file", "blob", oid)
            if name.endswith(".mjs"):
                execute(name, ["node", "--check", str(file)], repo, {})
        print("Staged verified observer tree", role, tree)
    # Check the real archive entrypoints and relative paths. No Web output
    # exists in this fresh checkout. They must refuse before opening a server.
    for label in ("archive-models", "archive-telemetry", "archive-reconnect"):
        lane = lanes[label]
        log = work / (label + ".log")
        with log.open("xb") as out:
            p = subprocess.run(lane["argv"], cwd=repo / lane["cwd"], env=candidate["env_for"](work / label, private_bin),
                               timeout=15, stdout=out, stderr=subprocess.STDOUT)
        error = log.read_text()
        assert p.returncode == 1 and "ENOENT" in error and str(repo / "packages/desktop/target/web/index.html") in error, error
        assert candidate["missing_observations"](label, log), label
        print(label, "refused missing Web build")
    for label in ("bun-version", "client-generated", "protocol-generated", "core-generated", "registry"):
        lane = lanes[label]
        text = execute(label, lane["argv"], repo / lane["cwd"], {"CI": "1"} if lane["kind"] == "generated" else {})
        for step in (grant, *grant["additional"]):
            if label == step["lanes"][0]:
                assert all(s in text for s in step["signals"]), text[-600:]
        assert not candidate["missing_observations"](label, work / (label + ".log"))
    check_registrations(repo, candidate["env_for"](work / "negative", private_bin), work)
    for name in ("clear_env_secret", "compaction_identity"):
        assert candidate["missing_observations"]("registry", work / (name + ".log"))
    # This unshaped checkout cannot use HEAD~5. Fetch the exact upstream
    # parent locally to exercise the selector on the same comparison.
    selector = ["bun", "run", "lint:changed", "--committed"]
    skipped = execute("implicit-base", selector, repo, {})
    assert "skipping" in skipped and candidate["missing_observations"]("pre-push", work / "implicit-base.log")
    subprocess.run(["git", "fetch", "--quiet", "--no-tags", "--depth=1", source.path, E], cwd=repo, env=env,
                   timeout=120, check=True)
    compared = execute("explicit-base", selector, repo, {"LINT_BASE": E})
    assert E[:10] in compared and not candidate["missing_observations"]("pre-push", work / "explicit-base.log")
    # This unresolved tree must fail lint, but every selected file still
    # has to reach the linter, including paths the root check ignores.
    def lint(paths):
        argv = lanes["changed-typescript"]["argv"] + paths
        log = work / "changed-typescript.log"
        with log.open("xb") as out:
            p = subprocess.run(argv, cwd=repo, env=candidate["env_for"](work / "lint", private_bin),
                               timeout=90, stdout=out, stderr=subprocess.STDOUT)
        report = json.loads(log.read_bytes())
        assert p.returncode == 1 and any("diff marker" in d["message"] for d in report["diagnostics"]), log
        assert OBSERVERS[0] in paths and any(p.startswith("packages/cli-rs/") for p in paths)
        assert not candidate["missing_observations"]("changed-typescript", log, argv)
        assert candidate["missing_observations"]("changed-typescript", log, argv[:-1])
        print("Changed TypeScript", report["number_of_files"], "files, unresolved markers rejected")

    candidate["lint_changed"](repo, E, lint)
    execute("observer-lint", ["bun", "x", "--no-install", "oxlint", OBSERVERS[0]], repo, {})
    assert not subprocess.check_output(["git", "status", "--porcelain"], cwd=repo, env=env, timeout=40)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--components", action="store_true", help="Exercise selected lanes after a rehearsal")
    parser.add_argument("prepared", type=Path)
    args = parser.parse_args()
    (components if args.components else run)(args.prepared.resolve(strict=True))
