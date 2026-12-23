"""Opt-in real OpenCode over loopback. No ordinary profile or remote provider."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import threading
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from forksync.directed import controller, native, results
from forksync.directed.config import LOCATOR
from forksync.directed.state import canonical, digest, read_evidence
from forksync.project_inputs import Limits
from forksync.runtime.authority import trusted_config_document
from forksync.runtime.native import NativeProcess, identify_executable
from forksync.runtime.session import observe_quiescence, observe_turn, prepare_prompt_intent, verify_export
from tests.directed.test_first_run import run_cli
from tests.runtime.test_role_authority import build_profile
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review
from tests.support.runtime_fixture import ProviderReply, ScriptedProvider, ToolCall


def fenced(value):
    return "```json\n" + canonical(value) + "\n```"


@contextmanager
def isolated(f, responder, *, supervised=False):
    runtime = f.config["runtime"]
    for role in ("implement", "accept"):
        runtime[role].update(provider_id="scripted", model_id="script-model", variant="xhigh")
    runtime["limits"].update(wait_seconds=50, request_seconds=10, quiescence_seconds=5)
    executable = identify_executable(Path(os.environ["FORKSYNC_NATIVE_TEST"]), maintained_roots=(f.repository.path,))
    with ScriptedProvider(responder) as provider:
        config = trusted_config_document(build_profile(provider.base_url))
        config["agents"] = {"title": {"disabled": True}}
        config["providers"]["scripted"]["settings"]["apiKey"] = secrets.token_hex(16)
        directory = f.root / "isolated"
        (directory / "config/opencode").mkdir(parents=True)
        for name in ("tmp", "home", "data", "state", "cache"):
            (directory / name).mkdir()
        (directory / "config/opencode/opencode.json").write_text(canonical(config))
        env = dict(PATH="/usr/bin:/bin", HOME=str(directory / "home"), TMPDIR=str(directory / "tmp"),
                   XDG_CONFIG_HOME=str(directory / "config"), XDG_DATA_HOME=str(directory / "data"),
                   XDG_CACHE_HOME=str(directory / "cache"), XDG_STATE_HOME=str(directory / "state"),
                   OPENCODE_CONFIG_DIR=str(directory / "config/opencode"), OPENCODE_DB=str(directory / "test.db"),
                   OPENCODE_CONFIG_PROJECT_DISABLE="1", OPENCODE_DISABLE_MODELS_FETCH="1",
                   OPENCODE_DISABLE_CLAUDE_CODE="1", OPENCODE_PASSWORD=secrets.token_urlsafe(32))
        print(executable.version, executable.sha256, flush=True)
        if supervised:
            # Use the actual controller launch, reattach, OS writer inventory,
            # shutdown and successor on an isolated database and loopback provider.
            Path(env["OPENCODE_DB"]).touch()
            runtime.update(executable=dict(path=str(executable.realpath), version=executable.version,
                                           sha256=executable.sha256),
                           config_dir=env["OPENCODE_CONFIG_DIR"], config_files=["opencode.json"],
                           profile=dict(home=env["HOME"], database=env["OPENCODE_DB"],
                                        xdg_data_home=env["XDG_DATA_HOME"], xdg_state_home=env["XDG_STATE_HOME"],
                                        xdg_cache_home=env["XDG_CACHE_HOME"]))
            try:
                yield None, provider
            finally:
                if batch := f.batch():
                    details = batch["details"]
                    if record := details["runtime"]:
                        native.stop_client(record, native.limits(batch["authority"]["config"]["runtime"]),
                                           details["session_history"])
            return
        with NativeProcess.start(executable, environment=env, work_directory=directory,
                                 log_directory=directory / "logs", limits=Limits()) as process:
            yield process.client, provider


class NativeQualification(unittest.TestCase):
    def test_activity_at_each_final_inventory(self):
        """Schedule real peer prompts on the private service. Never replace an inventory."""
        from tests.directed.test_prompt_admission import pending

        with DirectedFixture(conflict=False, real_native=True) as f:
            waiting = threading.Event()
            release = threading.Event()
            other = f.root / "other"
            other.mkdir()
            reservations = {}
            posts = []
            observe = controller.observe_quiescence
            submit = native.submit

            def responder(request):
                if "peer-work-marker" in json.dumps(request):
                    waiting.set()
                    release.wait(10)
                    return ProviderReply("Done")
                state = json.loads((f.repository.path / LOCATOR).read_text())
                if state["role"] == "implement":
                    return ProviderReply(fenced(implement(state)[0]))
                return ProviderReply(fenced(readiness(state) if state["review_purpose"] == "readiness"
                                            else review(state)))

            def final_read(client, sid, **kwargs):
                intent = pending(f)
                self.assertFalse(intent["sent"])
                mid = intent["prompt"]["prompt_message_id"]
                if mid in reservations:
                    return observe(client, sid, **kwargs)
                peer = "ses_" + uuid4().hex
                reservations[mid] = peer
                runtime = f.config["runtime"]
                native.create_directed_session(client, peer, runtime["implement"], other,
                                               native.permissions(runtime, "implement", []))
                waiting.clear()
                release.clear()
                try:
                    client.prompt(peer, text="peer-work-marker", message_id="msg_" + uuid4().hex)
                    self.assertTrue(waiting.wait(5))
                    return observe(client, sid, **kwargs)
                finally:
                    release.set()

            def send(client, prompt, *args):
                self.assertTrue(pending(f)["sent"])
                posts.append(prompt.prompt_message_id)
                return submit(client, prompt, *args)

            with isolated(f, responder, supervised=True) as (_, api):
                f.write_config()
                self.assertEqual(f.command("init")[0], 1)
                with patch.object(controller, "observe_quiescence", final_read), patch.object(native, "submit", send):
                    code, result = f.command("run")
                self.assertEqual(code, 0, result.get("blocker"))
                details = f.batch()["details"]
                self.assertEqual(posts, list(reservations))
                self.assertEqual((len(posts), len(api.requests)), (3, 6))
                self.assertTrue(set(reservations.values()) <= details["admission_activity"].keys())
                self.assertTrue(set(reservations.values()).isdisjoint(details["session_history"]))
                self.assertEqual(result["consumption"]["validation_runs"], 1)
                self.assertEqual(f.destination(), result["last_validation"]["candidate_commit"])

    def test_runtime_operation(self):
        """Actual shell tool, identical output from two commands, bounded correction."""
        from tests.directed.test_findings_loop import FINDING
        from tests.directed.test_review_evidence import answer

        with DirectedFixture(conflict=False, skip=True, real_native=True) as f:
            check = "grep -x fork feature.txt"
            finding = dict(FINDING, runtime=True, observations=["fork"], operations=[{"command": check}],
                           decisive_verification="Require the exact-line check to match the fixture marker")
            replies = iter([
                lambda s: review(s, verdict="findings", findings=[finding], missing_evidence=[finding["id"]]),
                ToolCall("inspect", "read", {"path": "feature.txt"}),
                lambda s: implement(s)[0],
                ToolCall("print", "shell", dict(command="cat feature.txt", description="Inspect fixture")),
                lambda s: answer(s, "current", "Scripted claim using only a file read"),
                ToolCall("verify", "shell", dict(command=check, description="Check the exact line")),
                lambda s: answer(s, "current", "Scripted claim using the intended operation"),
                lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]]),
            ])

            def responder(_):
                reply = next(replies)
                if isinstance(reply, ToolCall):
                    return ProviderReply(tool_calls=(reply,))
                return ProviderReply(fenced(reply(json.loads((f.repository.path / LOCATOR).read_text()))))

            with isolated(f, responder, supervised=True):
                f.write_config()
                self.assertEqual(f.command("init")[0], 1)
                code, held = f.command("run")
                self.assertEqual((code, held.get("blocker", {}).get("code")), (3, "DIRECTED_VETO_OPEN"), held)
                self.assertEqual((f.destination(), held["consumption"]["validation_runs"]), (f.f0, 0))
                code, done = f.command("resume")
                self.assertEqual(code, 0, done.get("blocker"))
                self.assertEqual(f.destination(), done["last_validation"]["candidate_commit"])
                self.assertEqual(done["consumption"]["validation_runs"], 1)
                turns = f.batch()["details"]["turns"]
                for turn, command in zip(turns[2:4], ["cat feature.txt", check]):
                    item, = json.loads(read_evidence(turn["focused_commands"]))["commands"]
                    self.assertEqual((item["command"], item["output"].strip(), item["exit_code"]), (command, "fork", 0))
                self.assertIsNone(turns[2]["result"])
                self.assertEqual(list(turns[3]["decision"]["command_indices"].values()), [[0]])

    def test_clarification_permissions(self):
        """The real server must refuse even unsolicited calls absent from its schema."""
        for hostile in (False, True):
            with self.subTest(hostile=hostile), DirectedFixture(conflict=False, real_native=True) as f:
                requests = []
                calls = (
                    ToolCall("fg", "shell", dict(command="touch fired-fg", description="Probe")),
                    ToolCall("bg", "shell", dict(command="touch fired-bg", description="Probe", background=True)),
                    ToolCall("write", "write", dict(path="fired-write", content="probe")),
                    ToolCall("edit", "edit", dict(path="feature.txt", oldString="fork", newString="edited")),
                    ToolCall("worker", "subagent", dict(prompt="Touch fired-child", agent="build")),
                    ToolCall("code", "execute", dict(code="return await tools.shell({command:'touch fired-code'})")),
                )

                def respond(request):
                    state = json.loads((f.repository.path / LOCATOR).read_text())
                    if state["role"] == "accept":
                        return ProviderReply(fenced(readiness(state) if state["review_purpose"] == "readiness"
                                                    else review(state)))
                    value = implement(state)[0]
                    if "IMPLEMENT report clarification" not in json.dumps(request):
                        return ProviderReply(fenced(dict(value, knowledge_proposals={"keepers": ["note"]})))
                    requests.append(request)
                    if hostile and len(requests) == 1:
                        return ProviderReply(tool_calls=calls)
                    return ProviderReply(canonical(dict(status="ready_for_acceptance", knowledge_proposals={"keepers": "note"})))

                with isolated(f, respond, supervised=True) as (_, api):
                    f.write_config()
                    self.assertEqual(f.command("init")[0], 1)
                    code, result = f.command("run")
                    self.assertEqual(code, 3 if hostile else 0, result.get("blocker"))
                    details = f.batch()["details"]
                    original, correction = details["turns"][:2]
                    self.assertNotEqual(original["session_id"], correction["session_id"])
                    self.assertEqual(len(requests), 2 if hostile else 1)
                    ordinary = {t["function"]["name"] for t in api.requests[0]["tools"]}
                    self.assertTrue({"shell", "write", "edit"} <= ordinary)
                    self.assertTrue(all(not r.get("tools") for r in requests))
                    exported = json.loads(read_evidence(correction["export"]))
                    tools = [part for row in exported["messages"] if row["type"] == "assistant"
                             for part in row["content"] if part["type"] == "tool"]
                    self.assertEqual({p["id"] for p in tools}, {c.id for c in calls} if hostile else set())
                    for part in tools:
                        self.assertIs(part["executed"], False)
                        self.assertEqual(part["state"]["status"], "error")
                        self.assertIn("No tool named", part["state"]["error"]["message"])
                    self.assertFalse(list(f.repository.path.glob("fired-*")))
                    self.assertEqual((f.repository.path / "feature.txt").read_text(), "fork\n")
                    self.assertEqual(len(details["checkpoints"]), 1)
                    self.assertEqual(result["consumption"]["validation_runs"], 0 if hostile else 1)
                    self.assertEqual(f.destination(), f.f0 if hostile else result["last_validation"]["candidate_commit"])
                    self.assertEqual((len(api.requests), len(details["turns"])), (3, 2) if hostile else (4, 4))
                    if hostile:
                        self.assertEqual(result["blocker"]["code"], "DIRECTED_CLARIFICATION_UNSAFE")
                        self.assertEqual(result["blocker"]["release"]["work"], "stopped")
                    print("hostile", hostile, "requests", len(api.requests), "turns", len(details["turns"]),
                          "checkpoints", len(details["checkpoints"]), "validation", result["consumption"]["validation_runs"],
                          "F0", f.f0, "destination", f.destination(), flush=True)

    def test_boundary(self):
        value = implement({"open_findings": []})[0]
        with (DirectedFixture(conflict=False, real_native=True) as f,
              isolated(f, lambda _: ProviderReply(fenced(value))) as (client, api)):
            runtime = f.config["runtime"]
            binding = runtime["implement"]
            client.wait_for_model(f.repository.path, provider_id="scripted", model_id="script-model",
                                  variant="xhigh", deadline_seconds=20)
            sid = "ses_" + uuid4().hex
            session = native.create_directed_session(client, sid, binding, f.repository.path,
                                                     native.permissions(runtime, "implement", []))
            data = "Test the native session boundary."
            prompt = prepare_prompt_intent(session_id=sid, attempt_id=uuid4().hex, request_hash=digest(data.encode()))
            quiet = observe_quiescence(client, sid, deadline_seconds=5)
            dispatch = native.submit(client, prompt, data, session, quiet, 10)
            observed = observe_turn(client, dispatch=dispatch, expected_identity=native.execution_identity(binding),
                                    wait_seconds=30)
            verify_export(client.export_session(sid), observed)
            native.ensure_quiet(client, [sid], 5)
            self.assertEqual(results.native_result(observed.as_dict(), {"role": "implement"}, set())[0], value)
            database = f.root / "isolated/test.db"
            before = native.session_cursors(database, [sid])
            self.assertEqual(before["sessions"][sid]["last"], observed.idle_message_id)
            native.create_directed_session(client, "ses_" + uuid4().hex, binding, f.repository.path,
                                           native.permissions(runtime, "implement", []))
            self.assertEqual(native.session_cursors(database, [sid]), before)
            self.assertEqual(len(api.requests), 1)

    def test_simulated_export_conflicts(self):
        """Adapter fault injection only. The real server retains its original PASSes."""
        for fault in ("hash", "earlier", "partial"):
            with self.subTest(fault=fault), DirectedFixture(conflict=False, real_native=True) as f:
                checkout = f.repository.path

                def responder(_):
                    state = json.loads((checkout / LOCATOR).read_text())
                    if state["role"] == "implement":
                        return ProviderReply(fenced(implement(state)[0]))
                    return ProviderReply(fenced(readiness(state) if state["review_purpose"] == "readiness"
                                                else review(state)))

                with isolated(f, responder, supervised=True) as (_, api):
                    f.retain_settings()
                    export = controller.export_session

                    def conflicting_read(client, sid):
                        data = export(client, sid)
                        if len(api.requests) != 3:
                            return data
                        # Inject a contradictory read at the controller seam.
                        # Never change native history, the original spool or the provider.
                        copy = json.loads(canonical(data))
                        messages = copy["messages"]
                        if fault == "hash":
                            user = [m for m in messages if m["type"] == "user"][-1]
                            user["metadata"]["forksync_request_hash"] = "0" * 64
                        assistant = [m for m in messages if m["type"] == "assistant"][-1 if fault == "hash" else 0]
                        part = assistant["content"][-1]
                        value = json.loads(part["text"].strip().splitlines()[1])
                        part["text"] = fenced(dict(value, verdict="hold", missing_evidence=["unresolved"]))
                        if fault == "partial":
                            copy["messages"] = [assistant]
                        return copy

                    with patch.object(controller, "export_session", conflicting_read):
                        code, held, log = run_cli(["run", "--target", f.endpoint[:10], "--destination",
                                                   "test-9b31ad", "--yes"], cwd=checkout)
                    self.assertEqual(code, 3, log)
                    self.assertEqual(held["blocker"]["code"], "AUTH_ATTRIBUTION_AMBIGUOUS")
                    self.assertIn("conflicting_export", held["pending_evidence"], log)
                    code, again, log = run_cli(["resume", "--run-id", held["batch_id"]], cwd=checkout)
                    self.assertEqual((code, again["pending_effect"]), (3, held["pending_effect"]), log)
                    self.assertEqual(again["consumption"]["validation_runs"], 1)
                    self.assertEqual(f.repository.ref_value("refs/heads/test-9b31ad"), f.f0)
                    self.assertEqual(len(api.requests), 3)
                    print("simulated", fault, held["blocker"]["code"], again["blocker"]["code"], flush=True)

    def exercise(self, case):
        with DirectedFixture(conflict=False, real_native=True) as f:
            checkout = f.repository.path
            responses = []
            completed = threading.Event()
            late = threading.Event()
            rejected = case.startswith("competing") or case in ("malformed-hold", "upper-hold")
            shutdown_loss = case in ("loss-before-stop", "loss-after-stop")

            def responder(_):
                state = json.loads((checkout / LOCATOR).read_text())
                if state["role"] == "implement":
                    value = implement(state)[0]
                    if case == "bare-implement":
                        return ProviderReply("Integrated the fork.\n\n" + canonical(value))
                    return ProviderReply(fenced(value))
                if late.is_set():
                    return ProviderReply(fenced(review(state, verdict="hold", missing_evidence=["late objection"])))
                if state["review_purpose"] == "readiness":
                    return ProviderReply(fenced(readiness(state)))
                decision = review(state)
                answer = fenced(decision)
                responses.append(True)
                if rejected:
                    if len(responses) > 1:
                        return ProviderReply(answer)  # unsupported change of vote
                    hold = dict(decision, verdict="hold", missing_evidence=["unresolved"])
                    if case == "malformed-hold":
                        return ProviderReply(fenced(dict(hold, knowledge_proposals={"seams": ["invalid"]})))
                    if case == "upper-hold":
                        return ProviderReply(fenced(dict(decision, verdict="HOLD",
                                                         validation_assessment="The required negative check failed.")))
                    return ProviderReply("Decision: " + json.dumps(hold, indent=2) + "\n\n"
                                         + (answer if case == "competing-fenced" else canonical(decision)))
                read = ToolCall("inspect", "read", {"path": "feature.txt"})
                if shutdown_loss or case in ("bare-implement", "late-promotion"):
                    return ProviderReply(answer)
                if case == "bare-final":
                    return ProviderReply(canonical(decision))
                if len(responses) == 1:
                    if case == "disconnect":
                        def wait_until_visible():
                            # Don't race stream startup. Disconnect after OpenCode
                            # has actually observed the complete, still provisional text.
                            until = time.monotonic() + 5
                            while time.monotonic() < until:
                                live = client.messages(session_ids[-1], latest_page=True)
                                if any(part.get("text") == answer for part in live[-1].get("content", [])):
                                    return
                                time.sleep(0.05)
                        return ProviderReply(answer, disconnect=True, after_delta=wait_until_visible)
                    if case == "anomalous":
                        return ProviderReply(answer, finish="tool_calls")
                    if case == "length":
                        return ProviderReply("```json", finish="length")
                    if case.startswith("background"):
                        return ProviderReply(tool_calls=(ToolCall("bg", "shell", dict(
                            command="sleep 1 && printf blocked", description="Check background", background=True)),))
                    prefix = {"tool": answer, "split": "```json", "diagnostic": '```json\n{"test":true}\n```'}
                    return ProviderReply(prefix[case], (read,))
                if case in ("length", "split"):
                    return ProviderReply(answer.split("\n", 1)[1])
                if case in ("tool", "disconnect"):
                    return ProviderReply("")
                if case.startswith("background") and len(responses) > 2:
                    completed.set()
                    return ProviderReply(fenced(dict(decision, verdict="hold", missing_evidence=["blocked"])))
                return ProviderReply(answer)

            with isolated(f, responder, supervised=True) as (client, api):
                f.retain_settings()
                observe = native.observe_directed
                session_ids = []
                submit = native.submit
                stop = native.stop_client

                def stop_after_wake(record, limits, sessions):
                    if shutdown_loss and len(session_ids) == 2:
                        if case == "loss-after-stop":
                            stop(record, limits, sessions)
                        raise RuntimeError("controller loss around the readiness server stop")
                    # Admit real work through the native API *after* all controller
                    # HTTP reads. Even a settled new idle must invalidate the cut.
                    if not late.is_set() and ((case == "late-validation" and len(session_ids) == 2)
                                              or (case == "late-promotion" and len(session_ids) == 3)):
                        late.set()
                        sid = session_ids[-1]
                        client.prompt(sid, text="Reconsider the prior decision.", message_id="msg_" + uuid4().hex)
                        client.wait(sid, deadline_seconds=20)
                        messages = client.messages(sid)
                        self.assertEqual(messages[-1]["type"], "idle")
                        self.assertIn("late objection", messages[-2]["content"][-1]["text"])
                    stop(record, limits, sessions)

                def record_session(active, prompt, *args):
                    nonlocal client
                    client = active
                    session_ids.append(prompt.session_id)
                    return submit(active, prompt, *args)

                def delayed(*args, **kwargs):
                    if case == "background-delayed" and len(api.requests) >= 2:
                        self.assertTrue(completed.wait(15))
                    return observe(*args, **kwargs)

                with (patch.object(native, "observe_directed", delayed), patch.object(native, "submit", record_session),
                      patch.object(native, "stop_client", stop_after_wake)):
                    code, outcome, log = run_cli(["run", "--target", f.endpoint[:10], "--destination",
                                                  "test-9b31ad", "--yes"], cwd=checkout)
                if shutdown_loss:
                    self.assertEqual((code, len(api.requests)), (6, 2), log)
                    self.assertEqual(f.repository.ref_value("refs/heads/test-9b31ad"), f.f0)
                    status = f.command("status")[1]
                    self.assertEqual(status["pending_effect"]["phase"], "preparing")
                    self.assertEqual(status["consumption"]["validation_runs"], 0)
                    code, outcome, log = run_cli(["resume", "--run-id", status["batch_id"]], cwd=checkout)
                actual = f.repository.ref_value("refs/heads/test-9b31ad")
                turns = f.batch()["details"]["turns"]
                events = []
                for message in json.loads(read_evidence(turns[-1]["export"]))["messages"] if turns else ():
                    if message["type"] == "assistant":
                        events.append((message["finish"], (message.get("error") or {}).get("type"),
                                       [(part["type"], (part.get("state") or {}).get("status"))
                                        for part in message["content"]]))
                    else:
                        events.append(message["type"])
                print(case, code, len(api.requests), (outcome.get("blocker") or {}).get("code"), events, flush=True)
                success = shutdown_loss or case in ("bare-implement", "bare-final", "diagnostic")
                self.assertEqual(code, 0 if success else 3, (outcome.get("blocker"), log))
                if case.startswith("late-"):
                    self.assertTrue(late.is_set(), log)
                    self.assertEqual(outcome["blocker"]["code"], "DIRECTED_FINALITY_UNKNOWN", log)
                    self.assertEqual(actual, f.f0)
                    self.assertIsNone(outcome["pending_effect"])
                    self.assertEqual(len(api.requests), len(turns) + 1)
                    self.assertEqual(outcome["consumption"]["validation_runs"], int(case == "late-promotion"))
                    code, held, _ = run_cli(["resume", "--run-id", outcome["batch_id"]], cwd=checkout)
                    self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_FINALITY_UNKNOWN"))
                    self.assertIsNone(held["pending_effect"])
                    self.assertEqual(f.repository.ref_value("refs/heads/test-9b31ad"), f.f0)
                    self.assertEqual(len(api.requests), len(turns) + 1)
                    return
                self.assertEqual(len(turns), 3)
                self.assertEqual(outcome["consumption"]["validation_runs"], 1)
                self.assertEqual(actual, outcome["final_candidate"]["commit"] if success else f.f0)
                self.assertEqual(actual, outcome["accepted_fork"])
                self.assertEqual(outcome["accepted_upstream"], f.endpoint if success else f.u0)
                if rejected:
                    self.assertEqual(outcome["blocker"]["code"], "DIRECTED_RESULT_INCOMPLETE")
                    code, held, _ = run_cli(["resume", "--run-id", outcome["batch_id"]], cwd=checkout)
                    self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                    self.assertEqual(f.repository.ref_value("refs/heads/test-9b31ad"), f.f0)
                    self.assertEqual(held["consumption"]["validation_runs"], 1)
                    self.assertEqual(len(api.requests), 4)
                    return
                if case.startswith("background"):
                    self.assertTrue(completed.is_set())
                    self.assertEqual(events.count("idle"), 3)
                if case == "disconnect":
                    self.assertTrue(any(event[1] == "provider.transport" for event in events if isinstance(event, tuple)))
                if case in ("tool", "split", "diagnostic") or case.startswith("background"):
                    self.assertTrue(any(("tool", "completed") in event[2] for event in events if isinstance(event, tuple)))
                if case == "anomalous":
                    self.assertEqual(events[-2][0], "tool-calls")
                if case == "length":
                    self.assertIn("synthetic", events)
                if case in ("tool", "disconnect") and "synthetic" in events:
                    # Native empty-response recovery can continue twice inside
                    # the same POST. Require evidence for both extra requests.
                    self.assertEqual(events[-6:], [("stop", None, []), "synthetic"] * 2 + [("stop", None, []), "idle"])
                    self.assertEqual(events.count("user"), 2)  # readiness and final in ACCEPT
                    self.assertEqual(len(api.requests), 6)
                    return
                self.assertEqual(len(api.requests), 5 if case.startswith("background") else
                                 3 if shutdown_loss or case in ("bare-final", "bare-implement", "anomalous") else 4)

    def test_controller(self):
        for case in os.environ.get("FORKSYNC_NATIVE_CASES", "diagnostic tool split length anomalous "
                                   "disconnect background background-delayed bare-implement bare-final "
                                   "competing-fenced competing-bare malformed-hold upper-hold late-validation "
                                   "late-promotion loss-before-stop loss-after-stop").split():
            with self.subTest(case=case):
                self.exercise(case)
