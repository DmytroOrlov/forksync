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

from forksync.directed import native, results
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
def isolated(f, responder):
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
        with NativeProcess.start(executable, environment=env, work_directory=directory,
                                 log_directory=directory / "logs", limits=Limits()) as process:
            # Fixture supervision still owns a separate disposable writer. Every
            # session, message, export, permission and job query uses real HTTP.
            f.native = process.client
            with patch.object(native, "reattach", return_value=f.native):
                yield f.native, provider


class NativeQualification(unittest.TestCase):
    def test_boundary(self):
        value = implement({"open_findings": []})[0]
        with DirectedFixture(conflict=False) as f, isolated(f, lambda _: ProviderReply(fenced(value))) as (client, api):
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
            self.assertEqual(len(api.requests), 1)

    def exercise(self, case):
        with DirectedFixture(conflict=False) as f:
            checkout = f.repository.path
            responses = []
            completed = threading.Event()

            def responder(_):
                state = json.loads((checkout / LOCATOR).read_text())
                if state["role"] == "implement":
                    value = implement(state)[0]
                    if case == "bare-implement":
                        return ProviderReply("Integrated the fork.\n\n" + canonical(value))
                    return ProviderReply(fenced(value))
                if state["review_purpose"] == "readiness":
                    return ProviderReply(fenced(readiness(state)))
                decision = review(state)
                answer = fenced(decision)
                responses.append(True)
                read = ToolCall("inspect", "read", {"path": "feature.txt"})
                if case == "bare-implement":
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

            with isolated(f, responder) as (client, api):
                f.retain_settings()
                observe = native.observe_directed
                session_ids = []
                submit = client.prompt

                def record_session(sid, **kwargs):
                    session_ids.append(sid)
                    return submit(sid, **kwargs)
                client.prompt = record_session

                def delayed(*args, **kwargs):
                    if case == "background-delayed" and len(api.requests) >= 2:
                        self.assertTrue(completed.wait(15))
                    return observe(*args, **kwargs)

                with patch.object(native, "observe_directed", delayed):
                    code, outcome, log = run_cli(["run", "--target", f.endpoint[:10], "--destination",
                                                  "test-9b31ad", "--yes"], cwd=checkout)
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
                success = case in ("bare-implement", "bare-final", "diagnostic")
                self.assertEqual(code, 0 if success else 3, (outcome.get("blocker"), log))
                self.assertEqual(len(turns), 3)
                self.assertEqual(outcome["consumption"]["validation_runs"], 1)
                self.assertEqual(actual, outcome["final_candidate"]["commit"] if success else f.f0)
                self.assertEqual(actual, outcome["accepted_fork"])
                self.assertEqual(outcome["accepted_upstream"], f.endpoint if success else f.u0)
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
                self.assertEqual(len(api.requests), 5 if case.startswith("background") else
                                 3 if case in ("bare-final", "bare-implement", "anomalous") else 4)

    def test_controller(self):
        for case in os.environ.get("FORKSYNC_NATIVE_CASES", "diagnostic tool split length anomalous "
                                   "disconnect background background-delayed bare-implement bare-final").split():
            with self.subTest(case=case):
                self.exercise(case)
