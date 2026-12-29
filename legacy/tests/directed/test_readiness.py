from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import unittest

from forksync.directed.native import prepare_directed_environment
from forksync.directed.state import read_evidence
from forksync import cli
from tests.directed.test_findings_loop import FINDING
from tests.directed.test_resources import pending_prompt
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review
from tests.support.pty_capture import scrollback, terminal


def observe(fixture, name, inputs, output, **metadata):
    """Add a native tool part to the current scripted assistant message."""
    call = fixture.native.calls[-1]
    parts = fixture.native.history[call["sessionID"]][-2]["content"]
    parts.insert(0, dict(type="tool", id="check", name=name, state=dict(
        status="completed", input=inputs, output=output, metadata=metadata)))


def investigate(state):
    result, changes = implement(state, status="continue")
    result.update(summary="feature.txt still contains the fork behavior. Verify the upstream interaction.",
                  remaining_obligations=["Exercise the integration path"])
    return result, changes


class ReadinessTests(unittest.TestCase):
    def test_implementation_hold_reports_attributed_blockers_without_promoting(self):
        with DirectedFixture(conflict=False) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            blockers = ["The native test failed; operator disposition is required.",
                        "A second unresolved test.\n\x1b[2J",
                        "A long diagnostic: " + "x" * 1000,
                        "See the complete retained report for this fourth blocker."]

            def blocked(state):
                result, changes = implement(state, status="hold")
                return dict(result, blockers=blockers), changes

            fixture.native.steps.append(blocked)
            common = ["--checkout", str(fixture.repository.path)]
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = cli.main(["directed", "run", "--config", str(fixture.config_path), *common])
            self.assertEqual(code, 3)
            self.assertIn("IMPLEMENT reported (not independently verified)", err.getvalue())
            self.assertIn(blockers[0], err.getvalue())
            self.assertIn(r"\n\u001b[2J", err.getvalue())
            self.assertNotIn("\x1b[2J", err.getvalue())
            self.assertIn("[truncated]", err.getvalue())
            self.assertIn("More reported blockers in the retained report", err.getvalue())
            self.assertNotIn(blockers[3], err.getvalue())
            self.assertEqual(fixture.destination(), fixture.f0)

            code, status = fixture.command("status")
            self.assertEqual(code, 0)
            self.assertEqual(status["blocker"]["code"], "DIRECTED_IMPLEMENT_HOLD")
            self.assertEqual(status["consumption"]["validation_runs"], 0)
            last = fixture.batch()["details"]["turns"][-1]
            reported = status["implementation_hold"]
            self.assertEqual(reported["reported_blockers"], blockers)
            self.assertEqual(reported["turn_id"], last["turn_id"])
            self.assertEqual(reported["report"], last["report"])
            self.assertIn(last["report"]["path"], err.getvalue())
            self.assertEqual(len(fixture.native.calls), 1)

            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(cli.main(["directed", "status", *common]), 0)
            self.assertIn(blockers[0], err.getvalue())

    def test_review_can_import_the_project_recipe_without_dirtying_the_candidate(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            env, _ = prepare_directed_environment(fixture.batch()["authority"], fixture.root / "runtime")

            def inspect_recipe(state):
                subprocess.run([sys.executable, "-c", "import n"], cwd=fixture.repository.path / "script",
                               env=env, check=True)
                return readiness(state)

            fixture.native.steps.extend([inspect_recipe, review])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(fixture.destination(), result["last_validation"]["candidate_commit"])

    def test_content_only_evidence_between_implementation_slices(self):
        for tool in ("read", "shell"):
            with self.subTest(tool=tool), DirectedFixture() as fixture:
                self.assertEqual(fixture.command("init")[0], 1)

                def native_content():
                    if len(fixture.native.calls) != 1:
                        return
                    inputs = {"path": "feature.txt"} if tool == "read" else {"command": "cat feature.txt"}
                    call = fixture.native.calls[-1]
                    parts = fixture.native.history[call["sessionID"]][-2]["content"]
                    content = [dict(type="text", text="private feature output")]
                    meta = {}
                    if tool == "shell":
                        meta = dict(exit=1, status="exited")
                        content.append(dict(type="text", text="Exit code: 1"))
                    parts.insert(0, dict(type="tool", id="observed", name=tool, state=dict(
                        status="completed", input=inputs, content=content, metadata=meta)))

                def repair(state):
                    self.assertEqual(state["budget"]["validation_runs"], 0)
                    entry, = json.loads(Path(state["history"]).read_text())
                    check, = json.loads(Path(entry["focused_commands"]).read_text())["commands"]
                    if tool == "read":
                        self.assertIn("output_sha256", check)
                        self.assertNotIn("private feature output", str(check))
                    else:
                        self.assertEqual(check["output"], "private feature output")
                        self.assertEqual((check["exit_scope"], check["exit_code"]), ("shell", 1))
                        self.assertIsNone(check["child_exit_code"])
                    return implement(state, changes={"feature.txt": b"resolved\n"})

                fixture.native.after_post = native_content
                fixture.native.steps.extend([investigate, repair, readiness, review])
                code, result = fixture.command("run")
                self.assertEqual(code, 0, result.get("blocker"))
                self.assertEqual(result["consumption"]["validation_runs"], 1)
                self.assertEqual([t["role"] for t in fixture.batch()["details"]["turns"]],
                                 ["implement", "implement", "accept", "accept"])

    def test_native_notices_and_unrelated_parts_do_not_make_progress(self):
        from types import SimpleNamespace
        from forksync.directed.results import focused_command_outcomes
        from forksync.runtime.session import ToolEvent

        event = ToolEvent("id", "shell", "completed", input={"command": "check"})
        observation = SimpleNamespace(assistant_message_ids=("current",), tool_events=(event,))

        def capture(content, *, msg="current", call="id", command="check", meta=None):
            state = dict(status="completed", input={"command": command}, content=content,
                         metadata=dict(exit=1) if meta is None else meta)
            part = dict(type="tool", name="shell", id=call, state=state)
            return focused_command_outcomes(dict(messages=[dict(id=msg, content=[part])]), observation, "shell")

        text = dict(type="text", text="meaningful")
        for content in (None, [], [None], [dict(type="file", uri="private")],
                        [dict(type="text", text=" ")], [dict(type="text", text="Exit code: 1")],
                        [dict(type="text", text="(no output)"), dict(type="text", text="Exit code: 1")],
                        [dict(type="text", text="(no output, exit code 0)")]):
            check, = capture(content)
            self.assertIsNone(check["output"])
            self.assertEqual(check["exit_code"], 1)
        for mismatch in (dict(msg="old"), dict(call="other"), dict(command="other")):
            self.assertEqual(capture([text], **mismatch), [])
        self.assertEqual(capture([text], meta={"status": "running"}), [])
        check, = capture([text], meta={})
        self.assertIsNone(check["exit_code"])
        self.assertIsNone(check["child_exit_code"])

    def test_source_read_between_slices_keeps_checkpoint_and_one_final_profile(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            checkpoints = []

            def slice_one(state):
                result, changes = implement(state, changes={"feature.txt": b"fork behavior\n"}, status="continue")
                return dict(result, remaining_obligations=["Inspect fork behavior"]), changes

            def read_source(state):
                self.assertEqual(state["remaining_obligations"], ["Inspect fork behavior"])
                checkpoints.append(state["current_checkpoint"])
                return investigate(state)

            def record_read():
                if len(fixture.native.calls) == 2:
                    observe(fixture, "read", {"filePath": "feature.txt"},
                            (fixture.repository.path / "feature.txt").read_text())

            def slice_two(state):
                self.assertEqual(checkpoints, [state["current_checkpoint"]])
                self.assertEqual(state["budget"]["validation_runs"], 0)
                result, changes = implement(state, changes={"integration.txt": b"connected\n"}, status="continue")
                return dict(result, remaining_obligations=["Check integration"]), changes

            def ready(state):
                self.assertNotEqual(checkpoints[0], state["current_checkpoint"])
                self.assertEqual(state["budget"]["validation_runs"], 0)
                return implement(state)

            fixture.native.after_post = record_read
            fixture.native.steps.extend([slice_one, read_source, slice_two, ready, readiness, review])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result.get("blocker"))
            details = fixture.batch()["details"]
            self.assertEqual(len(details["checkpoints"]), 3)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(result["consumption"]["turns"], 6)
            self.assertEqual(details["final_review"]["candidate"]["commit"], fixture.destination())
            self.assertEqual(result["last_validation"]["candidate_commit"], fixture.destination())

    def test_missing_witness_can_close_only_by_fresh_review_on_original_receipt(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            original = []

            def missing(state):
                original.append((state["latest_validation"], Path(state["git_evidence"]).read_bytes()))
                return review(state, verdict="findings", findings=[dict(
                    FINDING, required_outcome="Demonstrate fork text survives")], missing_evidence=["F1"])

            def witness(state):
                result, changes = implement(state)
                result["summary"] = "The focused comparison confirmed the fork text on this candidate."
                return result, changes

            def record_check():
                if len(fixture.native.calls) == 3:
                    run = subprocess.run(["grep", "-x", "fork", "feature.txt"], cwd=fixture.repository.path,
                                         capture_output=True, text=True)
                    observe(fixture, "shell", {"command": "grep -x fork feature.txt"}, run.stdout, exit=run.returncode)

            def close(state):
                self.assertEqual(fixture.destination(), fixture.f0)
                self.assertEqual(original, [(state["latest_validation"], Path(state["git_evidence"]).read_bytes())])
                self.assertEqual(state["review_purpose"], "final_followup")
                self.assertIn("evidence", state["review_followup"])
                return review(state, resolved_finding_ids=[state["open_findings"][0]["id"]])

            fixture.native.after_post = record_check
            fixture.native.steps.extend([readiness, missing, witness, close])
            with terminal() as data:
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result.get("blocker"))
            history = scrollback(data)
            self.assertEqual(history.count("Validation started"), 1)
            self.assertEqual(history.count("Validation receipt reused for review"), 1)
            self.assertIn("ACCEPT final follow-up | PASS recorded", history)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(result["open_findings"], 0)
            self.assertEqual(len(fixture.native.calls), 4)

    def test_cleanup_does_not_hide_failed_child_across_lost_ack_and_replacement(self):
        with DirectedFixture(conflict=False) as fixture:
            fixture.config["runtime"]["limits"]["wait_seconds"] = None
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            command = """sh -c 'echo "keyboard assertion failed" >&2; exit 1'
child=$?
echo "lane exit $child"
true"""
            run = subprocess.run(["sh", "-c", command], cwd=fixture.repository.path, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual((run.returncode, run.stdout), (0, "keyboard assertion failed\nlane exit 1\n"))

            def diagnostic(state):
                result, changes = investigate(state)
                result["summary"] = "Keyboard failure reproduced. Cleanup masked the child exit."
                return result, changes

            def attach_output():
                if len(fixture.native.calls) != 1:
                    return
                observe(fixture, "shell", {"command": command, "workdir": state_dir}, run.stdout, exit=run.returncode)
                session = fixture.native.calls[0]["sessionID"]
                fixture.native.history[session][-2]["content"].insert(0, dict(
                    type="tool", id="unrelated", name="private", state=dict(status="completed", output="PRIVATE")))

            def inspect(state):
                history = json.loads(Path(state["history"]).read_text())
                entry = history[0]
                evidence = json.loads(Path(entry["focused_commands"]).read_text())
                self.assertNotIn("PRIVATE", str(evidence))
                self.assertEqual(evidence["turn_id"], entry["turn_id"])
                self.assertEqual(evidence["prompt_message_id"], fixture.native.calls[0]["id"])
                self.assertEqual(evidence["workspace_before_sha256"], evidence["workspace_terminal_sha256"])
                self.assertIsNone(evidence["source_at_command"])
                check, = evidence["commands"]
                self.assertEqual(check["assistant_message_id"], "assistant-" + evidence["prompt_message_id"])
                self.assertEqual((check["call_id"], check["workdir"]), ("check", state_dir))
                self.assertEqual((check["exit_scope"], check["exit_code"]), ("shell", 0))
                self.assertIsNone(check["child_exit_code"])
                self.assertEqual(check["output"], run.stdout)
                self.assertIn("Cleanup masked", Path(entry["report"]).read_text())
                if state["role"] == "implement":
                    return implement(state, changes={"feature.txt": b"fixture repair\n"})
                return review(state)

            state_dir = str(fixture.repository.path)
            fixture.native.steps.extend([diagnostic, inspect, inspect, inspect])
            fixture.native.ack_loss = "immediate"
            fixture.native.after_post = attach_output
            code, result = fixture.command("run")
            self.assertEqual(result["blocker"]["code"], "FIXTURE_LOST_ACK")
            code, result = fixture.command("resume", "--replace-model", "implement=fixture/new#max")
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertEqual(result["consumption"]["turns"], 4)
            self.assertEqual(len({call["sessionID"] for call in fixture.native.calls}), 3)
            for turn in fixture.batch()["details"]["turns"]:
                prompt = read_evidence(turn["prompt"]).decode()
                # New instructions keep the transferable evidence principle without
                # prescribing a historical OpenCode-specific keyboard investigation.
                for phrase in ("whole selected update", "discriminating witness", "negative control",
                               "affected native lane", "shell exit covers only the surrounding invocation"):
                    self.assertIn(phrase, prompt)
                frozen = fixture.batch()["authority"]["instructions"][turn["role"]]
                self.assertTrue(prompt.startswith(read_evidence(frozen).decode()))
                self.assertNotIn("F04", prompt)
                self.assertIn("Only the controller runs the full profile", prompt)

    def test_live_status_is_read_only_and_scoped_to_pending_prompt(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.ack_loss = "delayed"
            fixture.native.steps.append(investigate)
            self.assertEqual(fixture.command("run")[0], 3)
            before = fixture.batch()
            intent = pending_prompt(fixture)
            self.assertEqual(fixture.command("status")[1]["activity"]["event"], "unknown")
            fixture.native.delayed()
            observe(fixture, "shell", {"command": "private text"}, "private output")
            history = fixture.native.history[fixture.native.calls[0]["sessionID"]]
            history.pop()  # native idle has not arrived
            code, result = fixture.command("status")
            self.assertEqual(code, 0)
            self.assertEqual((result["operation"], result["role"]), ("implement", "implement"))
            self.assertEqual(result["activity"]["source"], "native messages")
            self.assertIn("shell completed", result["detail"])
            self.assertNotIn("private", str(result))
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            self.assertEqual(result["current_checkpoint"], before["details"]["current_checkpoint"])
            self.assertEqual(fixture.batch(), before)
            self.assertEqual(pending_prompt(fixture), intent)
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(len(fixture.native.calls), 1)

    def test_frozen_explicit_and_omitted_defaults_keep_original_prompt_and_authority(self):
        from unittest.mock import patch
        from forksync.directed import config

        for explicit in (False, True):
            with self.subTest(explicit=explicit), DirectedFixture(conflict=False) as fixture:
                if explicit:
                    fixture.config["instructions"] = {role: {"sha256": sha}
                                                      for role, (_, sha) in config.LEGACY_INSTRUCTIONS.items()}
                    fixture.write_config()
                fixture.native.ack_loss = "delayed"
                fixture.native.steps.extend([implement, review])
                # Simulate the frozen authority issued before the readiness stage existed.
                original_write = config.write_once

                def previous_write(path, data):
                    if path.name == "authority.json":
                        from forksync.directed.state import canonical
                        authority = json.loads(data)
                        del authority["review_before_validation"]
                        data = canonical(authority).encode()
                    return original_write(path, data)

                def previous_freeze(*args, **kwargs):
                    authority = config.freeze(*args, **kwargs)
                    del authority["review_before_validation"]
                    return authority

                with (patch.object(config, "INSTRUCTIONS", config.LEGACY_INSTRUCTIONS),
                      patch.object(config, "write_once", previous_write),
                      patch("forksync.directed.controller.freeze", previous_freeze)):
                    self.assertEqual(fixture.command("init")[0], 1)
                    self.assertEqual(fixture.command("run")[0], 3)
                original = fixture.batch()
                pending = pending_prompt(fixture)
                fixture.native.delayed()
                code, result = fixture.command("resume")
                self.assertEqual(code, 0, result.get("blocker"))
                final = fixture.batch()
                self.assertEqual(final["authority_sha256"], original["authority_sha256"])
                self.assertEqual(final["authority"], original["authority"])
                turns = final["details"]["turns"]
                self.assertEqual(turns[0]["prompt"], pending["invocation"]["prompt"])
                self.assertEqual(turns[0]["visible"], pending["invocation"]["visible"])
                self.assertEqual(len(fixture.native.calls), 2)
                for turn in turns:
                    body = final["authority"]["instructions"][turn["role"]]
                    self.assertEqual(body["sha256"], config.LEGACY_INSTRUCTIONS[turn["role"]][1])
                    text = read_evidence(turn["prompt"])
                    self.assertTrue(text.startswith(read_evidence(body)))
                    self.assertNotIn(b"trusted keyboard", text)

    def test_repeated_observation_and_unsupported_same_tree_claim_hold(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([investigate, investigate])
            fixture.native.after_post = lambda: observe(fixture, "read", {"filePath": "feature.txt"}, "same bytes")
            code, result = fixture.command("run")
            self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS"))
            self.assertEqual(result["consumption"]["turns"], 2)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([lambda state: review(state, verdict="findings", findings=[FINDING]),
                                         implement])
            code, result = fixture.command("run")
            self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS"))
            self.assertEqual(result["open_findings"], 1)
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(result["consumption"]["validation_runs"], 0)

    def test_preflight_and_final_witness_do_not_reopen_a_verified_repair(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["limits"]["max_model_turns"] = 10
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)

            def missing(state):
                prior = [item["id"] for item in state["open_findings"]]
                self.assertEqual(state["budget"]["validation_runs"], int(state["review_purpose"] != "readiness"))
                return review(state, verdict="findings", resolved_finding_ids=prior,
                              findings=[dict(FINDING, id="witness")], missing_evidence=["witness"])

            def observe_witness():
                if len(fixture.native.calls) in (4, 7):
                    observe(fixture, "read", {"filePath": "feature.txt"}, f"witness {len(fixture.native.calls)}")

            def close(state):
                self.assertEqual(state["review_purpose"], "final_followup")
                self.assertEqual(state["readiness_review"]["candidate"], state["final_candidate"])
                self.assertEqual(len(state["open_findings"]), 3)
                return review(state, resolved_finding_ids=[item["id"] for item in state["open_findings"]])

            fixture.native.after_post = observe_witness
            fixture.native.steps.extend([
                lambda state: review(state, verdict="findings", findings=[FINDING]),
                lambda state: implement(state, changes={"feature.txt": b"corrected\n"}),
                missing, implement, readiness, missing, investigate,
                # A separate ready turn can reuse the preceding slice's new focused evidence.
                implement, close,
            ])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(result["open_findings"], 0)

    def test_followup_needs_new_evidence_and_explicit_closure_and_checks_originals(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([
                lambda state: review(state, verdict="findings", findings=[dict(
                    FINDING, required_outcome="Show the retained fork line")], missing_evidence=["F1"]),
                implement,
            ])
            code, result = fixture.command("run")
            self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS"))
            self.assertEqual(result["open_findings"], 1)
            self.assertEqual(fixture.destination(), fixture.f0)

            def inspect_source():
                if len(fixture.native.calls) == 3:
                    observe(fixture, "read", {"filePath": "feature.txt"},
                            (fixture.repository.path / "feature.txt").read_text())

            fixture.native.after_post = inspect_source
            fixture.native.steps.extend([investigate, implement, review])
            code, result = fixture.command("resume")
            self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_FINDINGS_OPEN"))
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(result["consumption"]["validation_runs"], 0)

            def tamper(state):
                turns = fixture.batch()["details"]["turns"]
                Path(turns[2]["focused_commands"]["path"]).write_text("{}")
                return review(state, resolved_finding_ids=[state["open_findings"][0]["id"]])

            fixture.native.steps.append(tamper)
            code, result = fixture.command("resume")
            self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_EVIDENCE_CHANGED"))
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertEqual(fixture.destination(), fixture.f0)
