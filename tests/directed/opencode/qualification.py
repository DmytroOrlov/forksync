"""Opt-in macOS qualification using local objects, offline package caches and a loopback provider."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import subprocess
import tempfile
import time
import unittest
import zipfile

from projects.opencode.prepare import HERE as SUPPORT, PATH, sha
from tests.directed.test_scala_delivery import DEST, assert_released, metadata, profile
from tests.directed.test_scala_procedure import LINT, UPDATED
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider, ToolCall

U = "9b31adad77abef9b98e00ac0453dd05cc91c4e41"
F = "4ea53684b85af9b02e7492ddaf79a58c9c859d29"
E = "7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0"
REFS = ["a20c99d65f95ac3fbdece582b452654cec17890b", "7b81eaa909250b67ed1099283d420ab26b945dde",
        "79555354d82218828676bc05f2adf8c344a11dd5", "e2f624c978d2ac979d50cc790ca3fba5f99a1696", F]
CORE = "packages/core/src/database/"
REGISTRY = CORE + "migration.gen.ts"
CLIENT = "packages/client"
RUST = "packages/cli-rs"
DESKTOP = "packages/desktop"
NATIVE = "packages/cli/test/fixture/tls-ca-mode/native-admission.rs"


class Clone:
    def __init__(self, root, source):
        self.root, self.path = root, root / "repo"
        home = root / "home"
        home.mkdir()
        self.env = dict(PATH=PATH, HOME=str(home), GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
                        GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="file",
                        GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="offline@example.invalid",
                        GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="offline@example.invalid")
        subprocess.run(["git", "clone", "-q", "--no-checkout", "--no-hardlinks", "--single-branch", "--no-tags",
                        str(source.resolve()), self.path], env=self.env, check=True, timeout=100)
        self.git("remote", "remove", "origin")
        self.git("config", "user.name", "Offline fixture")
        self.git("config", "user.email", "offline@example.invalid")
        assert self.text("merge-base", F, E) == U
        assert self.text("rev-list", "--count", U + ".." + E) == "903"
        assert self.text("rev-list", "--reverse", U + ".." + F).splitlines() == REFS

    def git(self, *args, data=None):
        return subprocess.run(["git", *args], input=data, cwd=self.path, env=self.env,
                              stdout=subprocess.PIPE, timeout=90, check=True)

    def text(self, *args):
        return self.git(*args).stdout.decode().strip()

    def blob(self, path, revision=E):
        return self.git("cat-file", "blob", revision + ":" + path).stdout


def grant(repo, mode):
    # Check the maintained permission against the actual pinned manifest.
    package = json.loads((SUPPORT / "procedure.json").read_bytes())
    check = json.loads(repo.blob(CLIENT + "/package.json"))["scripts"]["check:generated"]
    dirs = [os.path.normpath(CLIENT + "/" + s) for s in check.split(" -- ")[1].split()]
    outputs = repo.text("ls-tree", "-r", "--name-only", E, "--", *dirs).splitlines()
    assert len(outputs) == 22 and package["outputs"] == outputs
    for path, digest in package["inputs"].items():
        assert sha(repo.blob(path)) == digest, path
    if mode == "missing":
        del package["additional"]
        package["inputs"] = {p: d for p, d in package["inputs"].items() if not p.startswith("packages/core/")}
    elif mode != "original":
        # Only the deliberately scoped child narrows the Client lanes.
        package["lanes"] = ["client-generated"]
    return package


def isolate(repo, package, mode):
    # This local child of F is an explicitly scoped test input. The five
    # historical references, U and E are unchanged. No generated merge
    # result, linked artifact or runtime evidence is in this tree.
    repo.env["GIT_INDEX_FILE"] = str(repo.root / "fixture.index")
    repo.git("read-tree", U)
    repo.git("restore", "--source=" + F, "--staged", "--", "AGENTS.md", ".specify/memory/constitution.md",
             "docs/fork", "script/n.py", "packages/schema/src", "packages/protocol", *package["outputs"],
             "packages/core/src/session/sql.ts", CORE, "packages/core/schema.json", NATIVE)
    repo.git("restore", "--source=" + REFS[1], "--staged", "--",
             *(DESKTOP + "/crates/" + name for name in ("net-trust", "opencode-kit", "opencode-servers")),
             DESKTOP + "/apps/desktop/src/workspace/servers/health.rs",
             DESKTOP + "/apps/desktop/src/workspace/servers/health/probe.rs")

    def stage(path, text):
        blob = repo.git("hash-object", "-w", "--stdin", data=text.encode()).stdout.decode().strip()
        repo.git("update-index", "--add", "--cacheinfo", "100644," + blob + "," + path)

    # Preserve the old scoped fixture's paths. Original-input preparation
    # keeps the linker next to F0's external CLI observers instead.
    for path in ("packages/core/script/check-registry.ts", "script/check-native-admission.sh"):
        stage(path, (SUPPORT / Path(path).name).read_text())

    guide = ("Disposable qualification only. Preserve Client generation and Core upgrades on an existing database. "
             "Require both native single-probe controls from the linked kit, offline. Record the pinned Bun version. "
             "Use the supplied project observers in the candidate profile. Other suites, app build, packaged releases "
             "and unrelated fork behavior are outside this specimen. Do not claim a complete update.\n\n")
    stage("docs/fork/validation.md", guide + repo.blob("docs/fork/validation.md", F).decode())
    # Pre-review unrelated lint drift for this scope. Leave activation of
    # the new observations and the candidate recipe to IMPLEMENT.
    recipe = repo.blob("script/n.py", F).decode().replace(LINT, UPDATED)
    recipe = recipe.replace("EXCLUSIONS = [", 'PLAN = [lane for lane in PLAN if lane["id"] == "client-generated"]\n\nEXCLUSIONS = [', 1)
    recipe = recipe.replace('["bun","install","--frozen-lockfile"]',
                            '["bun","install","--frozen-lockfile","--ignore-scripts","--offline"]')
    stage("script/n.py", recipe)
    if mode == "no-stall":
        observer = repo.blob(NATIVE, F).decode()
        reduced = observer.replace('["healthy", "silent", "stall", "cut"]', '["healthy", "silent", "cut"]')
        assert reduced != observer
        stage(NATIVE, reduced)
    if mode == "drift":
        stage("packages/core/src/qualification.sql.ts", '''import { sqliteTable, text } from "drizzle-orm/sqlite-core"
export const Example = sqliteTable("qualification_probe", { id: text("id").primaryKey() })
''')
    fork = repo.text("commit-tree", repo.text("write-tree"), "-p", F, "-m", "Isolate generated and native responsibilities")
    del repo.env["GIT_INDEX_FILE"]
    return fork


def offline_config(url, selection="scripted/script-model#xhigh"):
    # Independently compare the CLI's actual config digest before typing y.
    assert re.fullmatch(r"http://127\.0\.0\.1:[1-9]\d*/v1", url)
    assert selection.startswith("scripted/")
    name, variant = selection.removeprefix("scripted/").split("#")
    model = dict(name=name, capabilities=dict(tools=True, input=["text"], output=["text"]),
                 limit=dict(context=100000, output=10000), cost=dict(input=0, output=0), variants=[dict(id=variant)])
    provider = dict(name="scripted", package="aisdk:@ai-sdk/openai-compatible",
                    settings=dict(baseURL=url, apiKey="loopback-only"), models={name: model})
    config = dict(model="scripted/" + name, fallback=None, formatter=False, automations=False, snapshots=False,
                  share="disabled", update="disable", plugins=["-opencode.tools"], agents=dict(title=dict(disabled=True)),
                  providers=dict(scripted=provider))
    return sha(json.dumps(config, separators=(",", ":"), sort_keys=True).encode())


def deliver(repo, env, fork, *, explicit_series=True):
    cli = os.environ["FORKSYNC_SCALA_TEST"]
    selection = ["--series", ",".join(REFS)] if explicit_series else []
    args = [cli, "run", "--target", E, *selection, "--deliver", "--json"]
    log, output = repo.root / "cli.log", repo.root / "run.json"
    until = time.monotonic() + 1800
    with log.open("wb") as err, output.open("wb") as out:
        p = subprocess.Popen(args, cwd=repo.path, env=env, stdin=subprocess.PIPE, stdout=out, stderr=err)
        try:
            stop = time.monotonic() + 110
            while "Approve this exact plan?" not in (approval := log.read_text()):
                if p.poll() is not None or time.monotonic() > stop:
                    raise RuntimeError(approval[-1000:] + output.read_text()[-700:])
                time.sleep(.15)
            for item in [U, fork, E, *REFS, env["FORKSYNC_MODEL"], env["FORKSYNC_LOOPBACK"],
                         "config " + offline_config(env["FORKSYNC_LOOPBACK"], env["FORKSYNC_MODEL"])]:
                assert item in approval, item
            if "FORKSYNC_PROJECT_CHECKS" in env:
                assert sha(env["FORKSYNC_PROJECT_CHECKS"].encode()) in approval
            if not explicit_series:
                history = approval.split("History in order")[1].split("Destination")[0].strip()
                assert [line.strip() for line in history.splitlines()] == REFS, history
            package = json.loads(env["FORKSYNC_PROCEDURE"])
            assert all(digest + "  " + path in approval for path, digest in package["inputs"].items())
            for step in (package, *package.get("additional", [])):
                assert "Require lanes " + ", ".join(step["lanes"]) in approval
            assert "bun run generate in packages/client" in approval
            assert ("bun run migration in packages/core" in approval) == bool(package.get("additional"))
            p.communicate(input=b"y\n", timeout=until - time.monotonic())
        except BaseException:
            if p.poll() is None:
                p.send_signal(signal.SIGINT)
                p.wait(timeout=45)
            raise
    print("CLI", p.returncode, log, flush=True)
    data = json.loads(output.read_bytes())
    print("result", data.get("blocker"), data.get("consumption"), flush=True)
    assert data.get("writer_released"), output
    assert p.returncode == (0 if data.get("accepted") else 3) and data.get("pending_effect") is None
    for launch in (repo.path / ".git/forksync-directed").glob("b-*/turn-*/launch.json"):
        assert_released(unittest.TestCase(), launch.parent)
    return data


OUTSIDE = "fca0d21da1e7d7221b95e559e6b01f1f9ddffae7"  # U^, supplied only as a denial probe
VIEW = DESKTOP + "/crates/session-view/src/"
SOURCE = {"consumer": (F, CORE + "migration.ts"), "old": (F, VIEW + "lib.rs"),
          "moved": (E, VIEW + "host.rs"), "deleted": (U, "packages/core/src/env-secret.ts"),
          "backfill": (REFS[2], CORE + "migration/20261202122935_compaction_identity.ts")}


def history(body, state, first):
    role = state["role"]
    if first:
        assert "git_source" in [t["function"]["name"] for t in body["tools"]]
        pins = [state["U0"], state["E"], *state["reference_series"]]
        assert all(rev in pins for rev, _ in SOURCE.values())
        reads = dict(SOURCE, outside=(OUTSIDE, CORE + "migration.ts"))
        return ProviderReply(tool_calls=tuple(ToolCall(role + key, "git_source", dict(revision=rev, path=path))
                                              for key, (rev, path) in reads.items()))
    results = {m["tool_call_id"]: m["content"] for m in body["messages"] if m["role"] == "tool"}
    assert "Revision outside approved history" in results[role + "outside"]
    sources, more = {}, []
    for name, (rev, path) in SOURCE.items():
        pages = [json.loads(data) for key, data in results.items() if key.startswith(role + name)]
        last = pages[-1]
        if "next" in last:
            more.append(ToolCall(role + name + str(len(pages)), "git_source",
                                 dict(revision=rev, path=path, offset=last["next"])))
        else:
            sources[name] = "".join(p["data"] for p in pages)
            assert sha(sources[name].encode()) == last["sha256"]
    if more:
        return ProviderReply(tool_calls=tuple(more))
    assert "applyOnly(db, migrations)" in sources["consumer"]
    assert all("pub trait TimelineHost" in sources[k] for k in ("old", "moved"))
    assert "session_compaction_identity" in sources["backfill"]
    assert "env_secret" in sources["deleted"] or "EnvSecret" in sources["deleted"]
    print(role, "Git bytes", {k: len(v.encode()) for k, v in sources.items()}, "outside denied")


def implementation(status, summary, **extra):
    return ProviderReply(text=json.dumps(dict(schema_version="forksync-implement-result/1", status=status,
        summary=summary, knowledge_proposals={}, remaining_obligations=["Inspect both generators."] if status == "continue" else [],
        blockers=[summary] if status == "hold" else [], **{"findings_addressed": [], **extra})))


KIT = DESKTOP + "/crates/opencode-kit/src/"
HEALTH = DESKTOP + "/apps/desktop/src/workspace/servers/health.rs"


def repair_native(checkout):
    # Scripted engineering decisions over the readable draft. Keep E's new
    # sync/boxed send owners, helpers and exports. Transfer the retirement
    # checks to those actual owners, including the direct sync call sites.
    for i, name in enumerate(["client.rs", "client/http.rs", "client/http/native.rs",
                              "client/upload.rs", "client/web.rs", "servers/probe.rs", HEALTH]):
        path = name if name == HEALTH else KIT + name
        before = (checkout / path).read_text()
        text = re.sub(r"^<<<<<<< [^\n]*\n(.*?)^=======\n.*?^>>>>>>> [^\n]*\n", r"\1", before, flags=re.M | re.S)
        if name == "client.rs":
            text = text.replace("mod admission;", "mod admission;\npub use admission::AdmissionEpoch;")
        if name == "client/http/native.rs":
            sig = text[text.index("    pub(super) fn exchange_with_limit_sync("):text.index("        let url = self.endpoint_url(path);")]
            text = text.replace(sig, sig + """        if self.admission_retired() {
            return Err(WireError::new(method, path, WireKind::AuthorityRetired));
        }
        let answer = self.exchange_admitted_sync(method, path, body, timeout, headers, limit);
        if self.admission_retired() {
            return Err(WireError::new(method, path, WireKind::AuthorityRetired));
        }
        answer
    }

""" + sig.replace("pub(super) fn exchange_with_limit_sync", "fn exchange_admitted_sync"))
        if name == "client/http.rs":
            check = "if self.admission_retired() { return Err(WireError::new(method, path, WireKind::AuthorityRetired)) }"
            text = text.replace("            let url = self.endpoint_url(path);\n            let send = self.start_wasm_exchange",
                                "            " + check + "\n            let url = self.endpoint_url(path);\n            let send = self.start_wasm_exchange")
            text = text.replace("self.finish_wasm_exchange(method, path, send.await, limit)",
                                "let sent = send.await;\n            " + check + "\n            self.finish_wasm_exchange(method, path, sent, limit)")
        if name == "client/upload.rs":
            text = text.replace("            let mut reader = Progress", """            if self.admission_retired() {
                return Err(UploadError::failed("MANAGED_CLIENT_AUTHORITY_RETIRED: managed client authority was retired by a newer accepted generation"));
            }
            let mut reader = Progress""")
        if name == "client/web.rs":
            text = text.replace("        let data = decode_event_chunk(chunk, control)?;", """        if is_closed(control) || guard.abort().signal().aborted() {
            return Err(event_down(WireKind::Dropped("stream aborted".into())));
        }
        let data = decode_event_chunk(chunk, control)?;""")
        if name == "servers/probe.rs":
            text = text.replace("hostname: info.hostname })", "hostname: info.hostname, tls_ca_mode: info.tls_ca_mode })")
        assert text != before and "<<<<<<<" not in text, name
        # Send only the changed span with a few lines of unique context.
        left, right = before.splitlines(True), text.splitlines(True)
        start = next(j for j, (a,b) in enumerate(zip(left,right)) if a != b) - 2
        end = next(j for j, (a,b) in enumerate(zip(reversed(left),reversed(right))) if a != b) - 2
        end = min(end, min(len(left),len(right)) - start - 5)
        old, new = ("".join(lines[max(start,0):len(lines)-max(end,0)]) for lines in (left,right))
        assert before.count(old) == 1 and before.replace(old,new) == text
        yield ToolCall(f"admit{i}", "edit", dict(path=path, oldString=old, newString=new))


def ownership(inputs):
    # Use the zero-context patch provided to IMPLEMENT, including new
    # paths. A mixed generated line first belongs to its last dependency.
    owners = {"packages/core/script/check-registry.ts": 3, "script/check-native-admission.sh": 2}
    tail = (inputs / "changes.patch").read_bytes().rsplit(b"\nE to current checkpoint ", 1)[-1]
    for delta in tail.decode(errors="replace").split("\ndiff --git a/")[1:]:
        path = delta.split(" b/", 1)[0]
        if path.startswith(KIT):
            owners[path] = 2
        elif path.startswith((CLIENT + "/", RUST + "/")) or path == "packages/protocol/openapi.json":
            hunks = re.split(r"^@@ .*?@@[^\n]*\n", delta, flags=re.M)[1:]
            owners[path] = [2 if re.search("tls_?ca_?mode", h, re.I) else
                            4 if re.search("telemetry|attempt_?id", h, re.I) else 3 for h in hunks]
    return owners


LANES = '''PLAN += [
    dict(id="bun-version", cwd=".", argv=["bun", "--version"], kind="tool"),
    dict(id="core-generated", cwd="packages/core", argv=["bun", "run", "migration", "--check"], kind="generated"),
    dict(id="registry", cwd="packages/core", argv=["bun", "run", "script/check-registry.ts"], kind="database"),
    dict(id="native-admission", cwd="packages/desktop", argv=["bash", "../../script/check-native-admission.sh"], kind="admission"),
]

'''
TOOLS = '''        "rustfmt": [shutil.which("rustfmt",path=PATH)],
        "cargo": [shutil.which("cargo",path=PATH)],
        "rustc": [shutil.which("rustc",path=PATH)],
'''
ENV = '''            if kind == "admission": e["CARGO_HOME"] = cargo_cache(original)
            if kind == "generated": e["CI"] = "1"
'''


def recipe_edits():
    for i, (anchor, insert) in enumerate([
        ("EXCLUSIONS = [\n {\n", LANES),
        ('        "node": [str(durable_node), shutil.which("node",path=PATH)],', TOOLS),
        ('            if label=="packages-gui-plugins-non-electron": argv += ["./"+p for p in gui_files if p not in lane["excluded"]]', ENV),
    ]):
        yield ToolCall(f"plan{i}", "edit", dict(path="script/n.py", oldString=anchor, newString=insert+anchor))


SILENT = "kit silent recovered requests=2"
STALL = "kit stall refused requests=1 spare=unused"
REGISTRY_LINES = ["existing database env_secret cleared", "compaction retained=2 deleted=2 fabricated=0",
                  "registry reapply writes=0"]


def implement(body, state, inputs, mode, call):
    if state["turn"] == 1:
        request = history(body, state, call == 1)
        if request:
            return request
        assert "migration" in str(state["procedure"]["additional"])
        return implementation("continue", "Rebuild the Client outputs and Core registry from the merged inputs.",
                              operation="generate")
    if mode == "original":
        return implementation("hold", "Full conflict resolution is outside this disposable probe.")
    checkout = Path(state["checkout"])
    questions = state["open_findings"]
    assert not state["series_issue"], state["series_issue"]
    if not questions:
        if call == 1:
            return ProviderReply(tool_calls=tuple(repair_native(checkout)))
        for path in state["draft"]["conflicted_paths"]:
            assert "<<<<<<<" not in (checkout / path).read_text(), path
        owners = ownership(inputs)
    else:
        checks = json.loads((inputs / "history.json").read_bytes())["focused_commands"]
        assert checks[0]["applicable"] and checks[0]["success"], checks
        edits = list(recipe_edits())
        if call <= len(edits):
            return ProviderReply(tool_calls=(edits[call-1],))
        recipe = (checkout / "script/n.py").read_text()
        assert all(s in recipe for s in (LANES, TOOLS, ENV))
        owners = state["previous_owners"]
    return implementation("ready_for_acceptance", "Preserve the sync and boxed send paths with retirement guards. "
                          "Keep admission and its observer in TLS, the registry consumer in resilience and shared "
                          "generated hunks with their last dependency. Review the candidate checks.",
                          findings_addressed=[f["ref"] for f in questions], owners=owners)


def accept(body, state, inputs, call):
    checkout = Path(state["checkout"])
    questions = state["open_findings"]
    checks = json.loads((inputs / "history.json").read_bytes())["focused_commands"]
    recipe = (checkout / "script/n.py").read_text()
    assert state["role"] == "accept"
    candidate = state["final_candidate"]
    assert sha((inputs / "candidate-recipe.py").read_bytes()) == candidate["recipe"]["sha256"]
    assert candidate["commit"] == state["current_commit"]
    actual = (inputs / "changes.patch").read_bytes().split(b"\nActual parent-to-child ")[1:]
    assert [part[:40].decode() for part in actual] == candidate["series"]
    for part, marker in zip(actual, [b"script/n.py", b"native-admission.rs", b"compaction_identity",
                                    b"session.telemetry", b"schema/src/agent.ts"], strict=True):
        assert marker in part, marker
    assert b"Incomplete managed health response" in actual[1]
    assert b"check-registry.ts" in actual[2]
    assert "applyOnly(db, migrations)" in (checkout / CORE / "migration.ts").read_text()
    observer = (checkout / NATIVE).read_text()
    assert all(s in observer for s in ("assert_eq!(auth,", "Content-Length: 100", 'case != "cut"',
                                       "reply(check_request(", "ProbeResult::Unreachable", SILENT, STALL))
    assert "--locked --offline" in (checkout / "script/check-native-admission.sh").read_text()
    assert (checkout / "packages/core/script/check-registry.ts").read_text().count("DatabaseMigration.apply(db)") == 2
    assert "edit" not in [r["action"] for r in state["permissions"] if r["effect"] == "allow"]
    command, = state["approved_commands"]
    answer = dict(review_ref=state["review_ref"], purpose=state["purpose"], verdict="pass", findings=[],
                  missing_evidence=[], resolved_finding_ids=[], knowledge_proposals={}, validation_assessment=None)
    if not questions:
        assert candidate["recipe"]["sha256"] == state["original_recipe"]["sha256"]
        request = history(body, state, call == 1)
        if request:
            return request
        if not any(m.get("tool_call_id") == "runtime" for m in body["messages"]):
            return ProviderReply(tool_calls=(ToolCall("runtime", "shell", dict(command=command, background=False,
                timeout=600000, description="Check the approved Bun version using the frozen profile")),))
        assert "1.4.4" in str(body["messages"][-1])
        guide = (inputs / "validation.md").read_text()
        assert SILENT in guide and STALL in guide
        answer.update(verdict="findings", findings=[
            dict(id="admission", blocking=True, runtime=True, owner="TLS", requirement="Managed service admission",
                 evidence="The sync exchange moved. The current profile does not link the observer.",
                 required_outcome="Recover silence and refuse an incomplete body with a spare response.",
                 decisive_verification="Link the kit and execute the authenticated native observer.",
                 observations=[SILENT, STALL], operations=[dict(lane="native-admission")]),
            dict(id="database", blocking=True, runtime=True, owner="Core", requirement="Existing database upgrade",
                 evidence="The registry changed. Individual migration unit tests bypass registration.",
                 required_outcome="Remove secrets and recover only supported identities exactly once.",
                 decisive_verification="Run the real consumer twice on existing data.",
                 observations=REGISTRY_LINES, operations=[dict(lane="registry")]),
            dict(id="tool", blocking=True, runtime=True, owner="Validation", requirement="Use pinned Bun",
                 evidence="Client and Core share the same pinned runtime.",
                 required_outcome="Bun 1.4.4 on the candidate.", decisive_verification="Observe bun --version.",
                 observations=["1.4.4"], operations=[dict(command=command), dict(lane="bun-version")])])
    else:
        assert all(s in recipe for s in (LANES, TOOLS, ENV))
        assert candidate["recipe"]["sha256"] != state["original_recipe"]["sha256"]
        assert not checks[0]["applicable"] and checks[0]["success"]
        if state["purpose"] == "readiness" and call == 1:
            return ProviderReply(tool_calls=(ToolCall("repeat", "shell", dict(command=command, background=False,
                timeout=600000, description="Recheck the frozen recipe after candidate changes")),))
        answer.update(resolutions={}, validation_assessment="The changed plan runs both project observers. "
                      "Require fresh candidate evidence for every control including the pinned runtime.")
        final = state["purpose"] == "final"
        if final:
            receipt = state["latest_validation"]
            assert receipt["commit"] == candidate["commit"] and receipt["tree"] == candidate["tree"]
            assert receipt["recipe_sha256"] == candidate["recipe"]["sha256"] and receipt["exit_code"] == 0
            assert len(checks) == 2 and all(c["success"] and not c["applicable"] for c in checks)
        for finding in questions:
            key = finding["ref"]
            rows = state["resolution_bases"][key]["per_control"]
            lane = next(op["lane"] for op in finding["operations"] if "lane" in op)
            basis = "lane:" + lane if final else "scheduled"
            print("offer", state["purpose"], lane, rows, flush=True)
            if final and lane == "native-admission" and not rows[-1]:
                assert rows == [[basis], []], rows
                # Deliberately submit a plausible but unsupported PASS once.
                if any(t["status"] == "correct_review" for t in json.loads((inputs/"history.json").read_bytes())["turns"]):
                    answer.update(verdict="hold", resolved_finding_ids=[], missing_evidence=[key])
                    del answer["resolutions"]
                    break
            else:
                assert rows == [[basis]] * len(finding["observations"]), rows
            answer["resolved_finding_ids"].append(key)
            why = {
                "native-admission": "The authenticated retry is allowed only before the response starts. EOF cannot prove the live partial-body deadline.",
                "registry": "Only consumer execution can establish cleanup and exact identity recovery without repeat writes.",
                "bun-version": "The frozen version check cannot cover the changed recipe. Use the actual profile runtime.",
            }
            answer["resolutions"][key] = dict(basis=basis, explanation=why[lane])
        if final and answer["verdict"] == "pass":
            answer["validation_assessment"] = "The exact candidate profile completed. Reviewed all five diffs and the offered controls."
    return ProviderReply(text=json.dumps(answer))


def verify(repo, result, mode, env):
    generated = result["procedure_results"][0]
    if mode == "drift":
        assert result["blocker"]["code"] == "DIRECTED_GENERATION_OUTPUT"
        assert len(generated["executions"]) == 3 and all(e["released"] and e["exit"] == 0 for e in generated["executions"])
        extra = generated["rejectedOutput"]
        assert re.fullmatch(CORE + r"migration/\d{14}_[^/]+\.ts", extra), extra
        assert {extra, REGISTRY, CORE + "schema.gen.ts", "packages/core/schema.json"} <= {x["path"] for x in generated["delta"]}
        assert "revision" not in generated and repo.text("rev-parse", "HEAD") == generated["source"]["commit"]
        assert repo.text("rev-parse", DEST) == repo.text("rev-parse", "experiment")
        assert not (repo.path / extra).exists() and "<<<<<<<" in (repo.path / REGISTRY).read_text()
        print("rejected unapproved migration", extra, generated["id"])
        return
    tip = generated["revision"]["commit"]
    assert repo.text("rev-parse", tip + "^") == generated["source"]["commit"]
    delta = {x["path"] for x in generated["delta"]}
    assert delta == set(repo.text("diff", "--name-only", tip + "^", tip).splitlines())
    assert REGISTRY in delta and len(delta) == 8, delta
    for entry in generated["delta"]:
        data = repo.blob(entry["path"], tip)
        assert sha(data) == entry["sha256"] and not re.search(b"^<<<<<<< ", data, re.M)
    assert all(e["released"] and e["exit"] == 0 for e in generated["executions"])
    check_sources(repo, result)
    print("generated", tip, sorted(delta))
    if mode == "original":
        assert result["blocker"]["code"] == "DIRECTED_IMPLEMENT_HOLD"
        assert repo.text("rev-parse", DEST) == F
        return
    check_delivery(repo, result, mode, env)


def check_sources(repo, result):
    log = repo.path / ".git/forksync-directed" / result["batch_id"]
    # Independent byte comparison. Neither provider sees these Git commands.
    repo.git("cat-file", "-e", OUTSIDE + ":" + CORE + "migration.ts")
    assert b"applyOnly(db, migrations)" not in (log / "turn-1/inputs/changes.patch").read_bytes()
    for role in {t["role"] for t in result["turns"]}:
        n = next(i for i,t in enumerate(result["turns"],1) if t["role"] == role)
        messages = json.loads((log / f"turn-{n}/messages.json").read_bytes())["data"]
        tools = {c["id"]: c["state"] for m in messages for c in m.get("content",[]) if c.get("name") == "git_source"}
        for key,(rev,path) in SOURCE.items():
            blob = repo.blob(path, rev)
            obtained = bytearray()
            for name, saved in tools.items():
                if name.startswith(role + key):
                    assert saved["status"] == "completed"
                    assert saved["input"]["revision"] == rev and saved["input"]["path"] == path
                    page = json.loads(saved["content"][0]["text"])
                    assert page["offset"] == len(obtained) and page["sha256"] == sha(blob)
                    obtained.extend(page["data"].encode())
            assert obtained == blob
        denied = tools[role + "outside"]
        assert denied["status"] == "error" and "content" not in denied
        assert denied["error"]["message"] == "Revision outside approved history"


def remove_registrations(repo, commit):
    # A separate clone reads the delivered tree only after acceptance.
    probe = repo.root / "controls"
    env = repo.env | {"BUN_CONFIG_NO_TELEMETRY": "1", "GIT_ALLOW_PROTOCOL": ""}
    subprocess.run(["git", "clone", "-q", "--no-checkout", "--no-hardlinks", "--no-tags", repo.path, probe],
                   env=repo.env, timeout=100, check=True)
    subprocess.run(["git", "switch", "-q", "--detach", commit], cwd=probe, env=env, timeout=60, check=True)
    subprocess.run(["bun","install","--offline","--ignore-scripts","--frozen-lockfile"], cwd=probe, env=env,
                   timeout=120, check=True, stdout=subprocess.DEVNULL)
    check_registrations(probe, env, repo.root)


def check_registrations(probe, env, evidence):
    registry = probe / REGISTRY
    before = registry.read_text()
    for name in ("clear_env_secret", "compaction_identity"):
        alias, = re.findall(r'^import (m\d+) from ".*_' + name + r'\.js"', before, re.M)
        changed = before.replace("  " + alias + ",\n", "")
        assert changed != before and changed.count("import ") == before.count("import ")
        registry.write_text(changed)
        control = subprocess.run(["bun", "run", "script/check-registry.ts"], cwd=probe / "packages/core", env=env,
                                 timeout=60, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (evidence / (name + ".log")).write_bytes(control.stdout)
        assert control.returncode != 0
        if name == "clear_env_secret":
            assert b"existing env_secret was not cleared" in control.stdout and REGISTRY_LINES[0].encode() not in control.stdout
        else:
            assert REGISTRY_LINES[0].encode() in control.stdout and b"FROM session_compaction_identity" in control.stdout
            assert REGISTRY_LINES[1].encode() not in control.stdout
        print("rejected missing", name, control.returncode)
    registry.write_text(before)


def check_delivery(repo, result, mode, env):
    log = repo.path / ".git/forksync-directed" / result["batch_id"]
    roles = {role: {t["session"] for t in result["turns"] if t["role"] == role} for role in ["implement", "accept"]}
    assert roles["implement"] and roles["accept"] and roles["implement"].isdisjoint(roles["accept"])
    candidate, receipt = result["final_candidate"], result["last_validation"]
    commit = candidate["commit"]
    assert receipt["commit"] == commit and receipt["tree"] == repo.text("rev-parse", commit + "^{tree}")
    assert receipt["recipe_sha256"] == sha(repo.blob("script/n.py", commit))
    assert receipt["execution_complete"] and receipt["cleanup_verified"] and receipt["exit_code"] == 0
    archive = log / receipt["archive_sha256"]
    assert sha(archive.read_bytes()) == archive.name
    with zipfile.ZipFile(archive) as z:
        logs = {}
        for cmd in json.loads(z.read("commands.json")):
            data = z.read(cmd["log"])
            assert sha(data) == cmd["sha256"] and cmd["source"] == dict(head=commit, tree=receipt["tree"])
            assert cmd["test_ok"] and cmd["ok"] and not cmd["cleanup_errors"] and cmd["exit"] == 0
            logs[cmd["id"]] = data.decode(errors="replace").splitlines()
        assert set(REGISTRY_LINES) <= set(logs["registry"])
        native = logs["native-admission"]
        assert SILENT in native and (STALL in native) == (mode == "pass")
        assert "cut: 1 request(s), Some((Unreachable, None))" in native
        assert "1.4.4" in logs["bun-version"]
        print("verified archive", archive, [s for s in native if s.startswith(("kit ", "cut:"))])
    decisions = [t["result"] for t in result["turns"]]
    with closing(sqlite3.connect(f"file:{log.parent}/state.db?mode=ro", uri=True)) as db:
        assert not db.execute("SELECT kind FROM effects WHERE status='pending'").fetchall()
        details, = db.execute("SELECT details_json FROM batches WHERE batch_id=?", (result["batch_id"],)).fetchone()
    # The complete journal history includes the released terminal HOLD,
    # which has no successor in the delivery loop.
    turns = json.loads(details)["turns"]
    assert [turn["report"] for turn in turns] == decisions
    if mode == "no-stall":
        assert decisions[-2:] == ["correct_review", "hold"], decisions
        reason, = turns[-2]["obligations"]
        assert STALL in reason and "Eligible sources []" in reason, reason
        print("rejected unsupported PASS", reason)
        assert not result["accepted"] and repo.text("rev-parse", DEST) == repo.text("rev-parse", "experiment")
    else:
        assert decisions[-1] == "pass" and result["checkout_returned"]
        proof = turns[-1]["proof"]["witnesses"]
        lanes = {item["basis"]: item["witnesses"] for item in proof.values()}
        for lane, count in (("native-admission", 2), ("registry", 3), ("bun-version", 1)):
            basis = "lane:" + lane
            assert lanes[basis] == [dict(control=i + 1, basis=basis, archive_sha256=archive.name,
                                         receipt_id=receipt["receipt_id"]) for i in range(count)]
        assert result["accepted"]["accepted_fork"] == commit == repo.text("rev-parse", DEST)
        chain = repo.text("rev-list", "--reverse", E + ".." + DEST).splitlines()
        for original, actual in zip(REFS, chain, strict=True):
            assert metadata(repo, original) == metadata(repo, actual)
        print("delivered", chain)
    status = subprocess.run([os.environ["FORKSYNC_SCALA_TEST"], "status", "--json"], env=env, cwd=repo.path,
                            capture_output=True, timeout=240)
    readback = json.loads(status.stdout)
    assert readback["accepted"] == result["accepted"] and readback["last_validation"] == receipt
    assert readback["pending_effect"] is None and readback["writer_released"]
    if mode == "pass":
        remove_registrations(repo, commit)


def run(mode, source, cache):
    root = Path(tempfile.mkdtemp(prefix="oc-" + mode + "-", dir=os.environ.get("FORKSYNC_PROOF_DIR", "/private/tmp"))).resolve()
    print("Evidence", root, flush=True)
    repo = Clone(root, source)
    package = grant(repo, mode)
    fork = F if mode in {"missing", "original"} else isolate(repo, package, mode)
    repo.git("switch", "-q", "-c", "experiment", fork)
    home = root / "home"
    (home / ".bun").symlink_to(cache.resolve() / "home/.bun", target_is_directory=True)
    if mode in {"pass","no-stall"}:
        cargo = home / "Library/Caches/ForkSync/opencode/cargo" / sha(os.fsencode(repo.path))[:24]
        cargo.mkdir(mode=0o700, parents=True)
        for name in ("registry/index", "registry/cache", "git/db"):
            target = cargo / name
            target.parent.mkdir(exist_ok=True)
            subprocess.run(["cp", "-cR", cache / "cargo" / name, target], check=True, timeout=90)
    errors, requests = [], []

    def respond(body):
        try:
            assert body["model"] == "script-model"
            inputs = repo.path / "node_modules/.forksync-inputs"
            state = json.loads((inputs / "batch-state.json").read_bytes())
            assert state["reference_series"] == REFS
            n = state["turn"]
            print("request", n, state["purpose"], state["current_commit"], flush=True)
            requests.append(n)
            if n > 1:
                result = state["procedure_results"][0]
                assert result["passed"] and len(result["executions"]) == 3, result.get("diagnostic")
            if state["role"] == "implement":
                return implement(body, state, inputs, mode, requests.count(n))
            return accept(body, state, inputs, requests.count(n))
        except Exception as error:
            errors.append(error)
            return ProviderReply(text="Fixture failure")

    with ScriptedProvider(respond) as provider:
        env = profile(repo, provider)
        tools = {name: os.environ.get(name) or shutil.which(name[:-4].lower(), path=PATH)
                 for name in ("BUN_BIN", "NODE_BIN", "BASH_BIN", "RUSTFMT_BIN", "CARGO_BIN", "RUSTC_BIN")}
        env.update(PATH=PATH, FORKSYNC_TOOL_PATHS=json.dumps(tools), FORKSYNC_PROCEDURE=json.dumps(package),
                   FORKSYNC_TURN_SECONDS="240", FORKSYNC_MAX_VALIDATION_RUNS="1", FORKSYNC_ACTIVE_SECONDS="1700",
                   FORKSYNC_RECIPE_CHECKS=json.dumps([dict(workdir=".", argv=["--quick", "bun", "--version"])]))
        result = deliver(repo, env, fork)
        if errors:
            raise errors[0]
        assert not repo.text("--no-optional-locks", "status", "--porcelain")
        if mode in {"missing", "original"}:
            conflicts = result["draft"]["conflicted_paths"]
            draft = result["draft"]["commit"]
            assert len(conflicts) == 38 and sum(len(re.findall(b"^<<<<<<< ", repo.blob(p, draft), re.M))
                                                for p in conflicts) == 51
        if mode == "missing":
            assert not provider.requests and result["consumption"]["turns"] == 0
            assert result["blocker"]["code"] == "DIRECTED_GENERATION_REQUIRED" and REGISTRY in result["blocker"]["message"]
            assert repo.text("rev-parse", DEST) == F
            return
        verify(repo, result, mode, env)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run qualification with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["missing", "original", "drift", "no-stall", "pass"])
    parser.add_argument("source", type=Path)
    parser.add_argument("cache", type=Path)
    run(**vars(parser.parse_args()))
