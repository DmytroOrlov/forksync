"""Only a terminal provider rejection before any work can dispatch again."""

import unittest
from unittest.mock import Mock, patch

from forksync.directed import controller
from forksync.directed.controller import Controller
from forksync.outcomes import Hold
from forksync.directed.state import read_evidence, unique_json
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


def reject_first_prompts(fixture, count, *, error_type="provider.no-route", assistant=False,
                         outcome="failed"):
    def after_post():
        if len(fixture.native.calls) <= count:
            session = fixture.native.calls[-1]["sessionID"]
            messages = fixture.native.history[session]
            error = {"type": error_type, "message": "Model unavailable"}
            messages[-1].update(outcome=outcome, error=error)
            if not assistant:
                del messages[-2]
            elif error_type == "provider.transport":
                messages[-2].update(finish="error", error=error)
    fixture.native.after_post = after_post


class DirectedModelRetry(unittest.TestCase):
    def test_partial_export_of_a_known_retry_with_identical_prompt_is_read_only_recoverable(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            reject_first_prompts(f, 2)
            f.native.steps.extend([lambda _: None, lambda _: None,
                                   lambda state: implement(state, changes={"feature.txt": b"resolved\n"}),
                                   readiness, review])
            export = f.native.export_session

            def earlier_attempt(session):
                result = export(session)
                if len(f.native.calls) == 3:
                    prior, current = f.native.calls[-2:]
                    self.assertEqual(prior["text"], current["text"])
                    self.assertNotEqual(prior["id"], current["id"])
                    return dict(result, messages=result["messages"][2:4])
                return result

            with patch.object(Controller, "wait_model_retry"), patch.object(f.native, "export_session", earlier_attempt):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "AUTH_CURRENT_TURN_MISSING"))
            self.assertEqual(f.destination(), f.f0)
            code, done = f.command("resume")
            self.assertEqual((code, len(f.native.calls)), (0, 5), done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 1)

    def test_native_recovered_transport_error_does_not_dispatch_again(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)

            def after_post():
                if len(fixture.native.calls) == 1:
                    session = fixture.native.calls[-1]["sessionID"]
                    messages = fixture.native.history[session]
                    messages.insert(-2, dict(messages[-2], id="msg_transport_error",
                                             finish="error", content=[],
                                             error={"type": "provider.transport",
                                                    "message": "Timed out waiting for WebSocket data"}))

            fixture.native.after_post = after_post
            fixture.native.steps.extend([
                lambda state: implement(state, changes={"feature.txt": b"resolved\n"}),
                readiness, review,
            ])
            with patch.object(Controller, "wait_model_retry", autospec=True) as wait:
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            wait.assert_not_called()
            turns = fixture.batch()["details"]["turns"]
            self.assertEqual([turn["role"] for turn in turns], ["implement", "accept", "accept"])
            self.assertEqual([turn["status"] for turn in turns], ["succeeded"] * 3)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertNotEqual(fixture.destination(), fixture.f0)
            exported = unique_json(read_evidence(turns[0]["export"]))
            self.assertEqual(exported["messages"][1]["error"]["type"], "provider.transport")
            self.assertEqual(exported["messages"][-1]["outcome"], "succeeded")

    def test_two_retries_then_success_preserves_same_role_and_candidate(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            reject_first_prompts(fixture, 2)
            fixture.native.steps.extend([
                lambda _: None, lambda _: None,
                lambda state: implement(state, changes={"feature.txt": b"resolved\n"}),
                readiness, review,
            ])
            with patch.object(Controller, "wait_model_retry", autospec=True) as wait:
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual([call.args[1] for call in wait.call_args_list], [0, 10])
            turns = fixture.batch()["details"]["turns"]
            self.assertEqual([t["status"] for t in turns[:3]], ["incomplete", "incomplete", "succeeded"])
            self.assertEqual(len({t["session_id"] for t in turns[:3]}), 1)
            self.assertEqual(len({t["prompt_message_id"] for t in turns[:3]}), 3)
            self.assertTrue(all(t["manifest"]["checkpoint"] == turns[0]["manifest"]["checkpoint"]
                                for t in turns[:3]))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            for turn in turns[:2]:
                observation = unique_json(read_evidence(turn["observation"]))
                self.assertEqual(observation["terminal_error_type"], "provider.no-route")
                self.assertEqual(observation["assistant_message_ids"], [])

    def test_terminal_transport_error_before_work_retries_readiness(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            reject_first_prompts(fixture, 2, error_type="provider.transport", assistant=True)
            fixture.native.steps.extend([lambda _: None, lambda _: None, readiness, review])
            with patch.object(Controller, "wait_model_retry", autospec=True) as wait:
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual([call.args[1] for call in wait.call_args_list], [0, 10])
            turns = fixture.batch()["details"]["turns"]
            self.assertEqual([t["purpose"] for t in turns], ["readiness", "readiness", "readiness", "final"])
            self.assertEqual([t["status"] for t in turns], ["incomplete", "incomplete", "succeeded", "succeeded"])
            self.assertEqual(len({t["session_id"] for t in turns[:3]}), 1)
            self.assertEqual(len({t["prompt_message_id"] for t in turns[:3]}), 3)
            self.assertTrue(all(t["manifest"]["checkpoint"] == turns[0]["manifest"]["checkpoint"]
                                for t in turns[:3]))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            for turn in turns[:2]:
                observation = unique_json(read_evidence(turn["observation"]))
                self.assertEqual(observation["terminal_error_type"], "provider.transport")
                self.assertEqual(len(observation["assistant_message_ids"]), 1)
                self.assertEqual(observation["assistant_text"], "")
                self.assertEqual(observation["tool_events"], [])

    def test_transport_after_visible_output_or_tool_activity_does_not_retry(self):
        for content in (
            [{"type": "text", "text": "Partial answer"}],
            [{"type": "tool", "id": "tool-one", "name": "read",
              "state": {"status": "completed", "input": {}}}],
        ):
            with self.subTest(content=content), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                reject_first_prompts(fixture, 1, error_type="provider.transport", assistant=True)
                reject = fixture.native.after_post

                def after_post():
                    reject()
                    session = fixture.native.calls[-1]["sessionID"]
                    fixture.native.history[session][-2]["content"] = content

                fixture.native.after_post = after_post
                fixture.native.steps.append(lambda _: None)
                with patch.object(Controller, "wait_model_retry", autospec=True) as wait:
                    _, result = fixture.command("run")
                wait.assert_not_called()
                self.assertEqual(result["blocker"]["code"], "DIRECTED_TURN_INCOMPLETE")
                self.assertIn("provider.transport", result["blocker"]["message"])
                self.assertEqual(len(fixture.native.calls), 1)

    def test_persistent_unavailability_holds_with_exact_resume_hint(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            reject_first_prompts(fixture, 3)
            fixture.native.steps.extend([lambda _: None] * 3)
            with patch.object(Controller, "wait_model_retry", autospec=True) as wait:
                _, result = fixture.command("run")
            self.assertEqual([call.args[1] for call in wait.call_args_list], [0, 10])
            self.assertEqual(result["blocker"]["code"], "DIRECTED_MODEL_UNAVAILABLE")
            self.assertIn("provider.no-route", result["blocker"]["message"])
            self.assertIn("forksync directed resume --run-id " + result["batch_id"], result["next_action"])
            self.assertEqual(result["blocker"]["release"]["work"], "stopped")
            self.assertIsNone(result["pending_effect"])
            self.assertEqual(len(fixture.native.calls), 3)
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            fixture.native.steps.extend([readiness, review])
            code, exhausted = fixture.command("resume")
            self.assertEqual((code, exhausted["blocker"]["code"]), (3, "DIRECTED_MODEL_UNAVAILABLE"))
            self.assertEqual(len(fixture.native.calls), 3)
            code, resumed = fixture.command("resume", "--replace-model", "accept=fixture/available#max")
            self.assertEqual(code, 0, resumed)

    def test_other_errors_partial_assistant_and_interrupt_do_not_retry(self):
        for kwargs in ({"error_type": "provider.rate-limit"}, {"assistant": True}, {"outcome": "interrupted"}):
            with self.subTest(**kwargs), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                reject_first_prompts(fixture, 1, **kwargs)
                fixture.native.steps.append(lambda _: None)
                with patch.object(Controller, "wait_model_retry", autospec=True) as wait:
                    _, result = fixture.command("run")
                wait.assert_not_called()
                self.assertEqual(result["blocker"]["code"], "DIRECTED_TURN_INCOMPLETE")
                self.assertEqual(len(fixture.native.calls), 1)

    def test_export_mismatch_does_not_retry(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            reject_first_prompts(fixture, 1)
            fixture.native.steps.append(lambda _: None)

            def alter_error():
                session = fixture.native.calls[-1]["sessionID"]
                fixture.native.history[session][-1]["error"]["type"] = "provider.other"

            fixture.native.after_export = alter_error
            with patch.object(Controller, "wait_model_retry", autospec=True) as wait:
                _, result = fixture.command("run")
            wait.assert_not_called()
            self.assertEqual(result["blocker"]["code"], "AUTH_ATTRIBUTION_AMBIGUOUS")
            self.assertEqual(len(fixture.native.calls), 1)

    def test_retry_delay_is_interruptible_and_checks_turn_budget(self):
        fake = Mock()
        seconds = 0.0

        def sleep(delay):
            nonlocal seconds
            seconds += delay

        with patch.object(controller.time, "monotonic", lambda: seconds), \
                patch.object(controller.time, "sleep", sleep):
            Controller.wait_model_retry(fake, 0)
            self.assertEqual(seconds, 0)
            Controller.wait_model_retry(fake, 10)
            self.assertAlmostEqual(seconds, 10)
            fake.budget.assert_called_with("turns")

            def interrupted():
                if seconds >= 10.4:
                    raise Hold("stopped", code="DIRECTED_INTERRUPTED", stage="directed")

            fake.check_stop.side_effect = interrupted
            with self.assertRaises(Hold) as stopped:
                Controller.wait_model_retry(fake, 10)
            self.assertEqual(stopped.exception.code, "DIRECTED_INTERRUPTED")
            self.assertLess(seconds, 11)

    def test_retry_respects_exhausted_turn_cap(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["limits"]["max_model_turns"] = 1
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            reject_first_prompts(fixture, 1)
            fixture.native.steps.append(lambda _: None)
            _, result = fixture.command("run")
            self.assertEqual(result["blocker"]["code"], "DIRECTED_BUDGET_EXHAUSTED")
            self.assertEqual(len(fixture.native.calls), 1)
            self.assertEqual(result["consumption"]["turns"], 1)
            self.assertIsNone(result["pending_effect"])

    def test_workspace_edit_prevents_retry_even_without_assistant_message(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            reject_first_prompts(fixture, 1)
            fixture.native.steps.append(lambda _: (None, {"feature.txt": b"partial work\n"}))
            with patch.object(Controller, "wait_model_retry", autospec=True) as wait:
                _, result = fixture.command("run")
            wait.assert_not_called()
            self.assertEqual(result["blocker"]["code"], "DIRECTED_TURN_INCOMPLETE")
            self.assertEqual(len(fixture.native.calls), 1)
            self.assertEqual(fixture.destination(), fixture.f0)
