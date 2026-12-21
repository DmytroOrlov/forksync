"""One ordinary reassessment, exact causes and no fresh allowance on restart."""

from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from forksync import cli
from forksync.directed import controller, results
from forksync.directed.state import canonical, read_evidence
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review
from tests.directed.test_model_retry import reject_first_prompts


class DecisionRecovery(unittest.TestCase):
    def test_retained_reason_and_correction_are_stable_across_controller_loss(self):
        for repeat in (True, False):
            with self.subTest(repeat=repeat), DirectedFixture() as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(lambda _: ("Incomplete", {"feature.txt": b"retained"}))
                code, held = f.command("run")
                self.assertEqual(code, 3)
                original = f.batch()["details"]["turns"][0]
                cause = original["rejection"]
                self.assertEqual(cause["code"], "DIRECTED_RESULT_INCOMPLETE")
                self.assertEqual(cause["classification"], "invalid_result")
                self.assertIn("writable", held["next_action"])
                self.assertEqual(held["rejections"], f.command("status")[1]["rejections"])
                self.assertIsNone(held["pending_effect"])
                self.assertEqual(held["rejections"][0]["checkpoint"], held["current_checkpoint"]["commit"])
                self.assertIn("IMPLEMENT", held["detail"])
                self.assertEqual(f.repository.text("show", "HEAD:feature.txt"), "retained")
                err = StringIO()
                with patch("sys.stderr", err), patch("sys.stdout", StringIO()):
                    cli.main(["directed", "status", "--checkout", str(f.repository.path)])
                self.assertIn(original["report"]["path"], err.getvalue())
                self.assertIn(cause["message"], err.getvalue())

                def correct(state):
                    entry, = json.loads(Path(state["history"]).read_text())
                    self.assertEqual(entry["rejection"]["message"], cause["message"])
                    self.assertEqual(entry["rejection"]["checkpoint"], state["current_checkpoint"])
                    self.assertTrue(entry["rejection"]["retained_change"])
                    self.assertEqual(state["current_checkpoint"], held["current_checkpoint"]["commit"])
                    return "Still incomplete" if repeat else implement(state)

                f.native.steps.extend([correct, readiness, review])
                begin = controller.DirectedStore.begin

                def crash(store, batch, kind, intent):
                    effect = begin(store, batch, kind, intent)
                    if kind == "prompt":
                        raise RuntimeError("after charged correction intent")
                    return effect

                with patch.object(controller.DirectedStore, "begin", crash):
                    self.assertEqual(f.command("resume")[0], 6)
                self.assertEqual(len(f.native.calls), 1)
                code, done = f.command("resume")
                self.assertEqual(code, 3 if repeat else 0, done.get("blocker"))
                turns = f.batch()["details"]["turns"]
                self.assertEqual(turns[0], original)
                self.assertIn(cause["message"], read_evidence(turns[1]["prompt"]).decode())
                self.assertEqual(turns[1]["recovery"]["turn_id"], original["turn_id"])
                self.assertEqual(done["rejections"][0]["outcome"], turns[1]["status"])
                if repeat:
                    for _ in range(2):
                        code, still = f.command("resume")
                        self.assertEqual((code, still["blocker"]["code"]), (3, "DIRECTED_CORRECTION_EXHAUSTED"))
                    self.assertEqual(f.destination(), f.f0)
                self.assertEqual(len(f.native.calls), 2 if repeat else 4)
                self.assertEqual(done["consumption"]["turns"], len(f.native.calls))
                self.assertEqual(done["consumption"]["validation_runs"], int(not repeat))

    def test_provider_series_survives_crash_after_rejection(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            reject_first_prompts(f, 3, error_type="provider.transport", assistant=True)
            f.native.steps.extend([lambda _: None] * 3)
            complete = controller.DirectedStore.complete

            def crash(store, batch, effect, observed, **kwargs):
                complete(store, batch, effect, observed, **kwargs)
                if effect["kind"] == "prompt" and len(f.native.calls) == 2:
                    raise RuntimeError("committed second transport rejection")

            with patch.object(controller.Controller, "wait_model_retry") as wait:
                with patch.object(controller.DirectedStore, "complete", crash):
                    self.assertEqual(f.command("run")[0], 6)
                for _ in range(2):
                    code, held = f.command("resume")
                    self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_MODEL_UNAVAILABLE"))
                self.assertEqual([call.args[0] for call in wait.call_args_list], [0, 10])
            self.assertEqual(len(f.native.calls), 3)
            self.assertEqual(held["consumption"]["turns"], 3)
            self.assertIsNone(held["pending_effect"])
            self.assertEqual(held["consumption"]["validation_runs"], 0)

    def test_retry_evidence_distinguishes_outputs_and_child_status(self):
        with DirectedFixture(conflict=False) as f:
            def turn(number, output, child=None, command="check", cwd="client"):
                path = f.root / str(number)
                check = dict(exit_scope="shell", exit_code=0, command=command, workdir=cwd, output=output,
                             child_exit_code=child, call_id=str(number), assistant_message_id=str(number))
                data = canonical(dict(commands=[check])).encode()
                path.write_bytes(data)
                return dict(role="implement", result=dict(summary="Same summary"), manifest=dict(checkpoint={"tree": "a"}),
                            focused_commands=dict(path=str(path), sha256=results.digest(data)))

            first = turn(1, "checked 2026-12-20T13:21:09Z")
            for item in (turn(2, "exit=1", 1), turn(3, "checked 2026-12-21T02:03:54Z"),
                         turn(4, "exit=1", command="check | tail; echo $?")):
                self.assertFalse(results.new_observations(item, [first], successful_shell=True))
            self.assertTrue(results.new_observations(turn(5, "new witness passed"), [first], successful_shell=True))

    def test_masked_exit_and_unbound_retry_cannot_spend_another_profile(self):
        from tests.directed.test_first_run import run_cli
        from tests.support.directed_fixture import CASE_IDENTITIES

        for masked in (True, False):
            with self.subTest(masked=masked), DirectedFixture(conflict=False) as f:
                f.write_profile(failures=[CASE_IDENTITIES[0]])
                f.retain_settings()
                command = "check | tail -n 60; echo EXIT:$?" if masked else "check"

                def check():
                    if len(f.native.calls) == 3:
                        session = f.native.calls[-1]["sessionID"]
                        f.native.history[session][-2]["content"].insert(0, dict(
                            type="tool", id="check", name="shell", state=dict(
                                status="completed", input=dict(command=command, workdir="packages/client"),
                                metadata=dict(exit=0), output='Focused result {"exit": 1}' if masked else "passed")))

                def mistaken(state):
                    return review(state, validation_assessment="The focused lane passed after repairing setup.",
                                  retry_check="C99")

                f.native.after_post = check
                f.native.steps.extend([implement, readiness, implement, mistaken])
                with patch.object(controller, "execute_recipe", wraps=controller.execute_recipe) as launches:
                    code, held, _ = run_cli(["run", "--target", f.endpoint[:10], "--destination", "check-retry",
                                             "--yes"], cwd=f.repository.path)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS" if masked
                                                                      else "DIRECTED_RETRY_EVIDENCE"))
                self.assertEqual(launches.call_count, 1)
                self.assertEqual(len(f.native.calls), 3 if masked else 4)
                self.assertEqual(held["last_validation"]["exit_code"], 1)
                self.assertEqual(held["consumption"]["validation_runs"], 1)
                self.assertEqual(held["accepted_fork"], f.f0)
                self.assertEqual(f.repository.ref_value("refs/heads/check-retry"), f.f0)
                self.assertIsNone(held["pending_effect"])
                receipt = json.loads(read_evidence(f.batch()["details"]["turns"][2]["focused_commands"]))
                self.assertIsNone(receipt["source_at_command"])
                item, = receipt["commands"]
                self.assertEqual((item["exit_code"], item["child_exit_code"], item["workdir"]),
                                 (0, None, "packages/client"))

    def test_existing_null_claim_cannot_supply_a_proposal_or_authorization(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            build = controller.build_invocation

            def old_contract(*args):
                invocation = build(*args)
                invocation.pop("representation_version")
                return invocation

            def bare(state):
                value = dict(implement(state)[0], knowledge_proposals={"seams": "Historical proposal"})
                return "Earlier explanation.\n\n" + canonical(value), {"feature.txt": b"retained"}

            f.native.steps.append(bare)
            with patch.object(controller, "build_invocation", old_contract):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
            self.assertIsNone(held["pending_effect"])
            self.assertIn("fence", held["blocker"]["message"])

            # Simulate the missing fields of an aggregate-only journal on a
            # disposable checkout. A new interpretation must grant nothing.
            with controller._lock(f.repository.path) as lock, controller.DirectedStore(lock.layout, lock=lock) as journal:
                batch = journal.batch()
                details = batch["details"]
                original, = details["turns"]
                for key in ("decision", "rejection", "recovery", "boundary", "continuation"):
                    original.pop(key, None)
                observation = json.loads(read_evidence(original["observation"]))
                observation.pop("source")
                original["observation"] = journal.receipt(batch["batch_id"], canonical(observation).encode())
                details.pop("stops")
                journal.save(batch)

            _, status = f.command("status")
            self.assertIn("writable", status["next_action"])
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(status["consumption"]["validation_runs"], 0)

            def fresh(state):
                self.assertEqual(state["role"], "implement")
                self.assertEqual(state["current_checkpoint"], held["current_checkpoint"]["commit"])
                self.assertEqual(f.batch()["details"]["pending_knowledge"], [])
                return implement(state)

            f.native.steps.extend([fresh, readiness, review])
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(f.batch()["details"]["turns"][0], original)
            self.assertIsNone(original["result"])
            self.assertEqual(done["rejections"][0]["message"], held["blocker"]["message"])
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.native.calls), 4)
            self.assertEqual(f.batch()["details"]["pending_knowledge"], [])

    def test_reused_tool_id_keeps_observed_order_and_contrary_child_metadata(self):
        from types import SimpleNamespace
        from forksync.runtime.session import ToolEvent

        event = ToolEvent("reused", "shell", "completed", input={"command": "check"})
        observation = SimpleNamespace(assistant_message_ids=("one", "two"), tool_events=(event, event))
        messages = []
        for mid, status in (("one", 1), ("two", 0)):
            part = dict(type="tool", name="shell", id="reused", state=dict(
                status="completed", input=event.input, metadata=dict(exit=0, child_exit_code=status),
                output="raw evidence"))
            messages.append(dict(id=mid, content=[part]))
        commands = results.focused_command_outcomes(dict(messages=messages), observation, "shell")
        self.assertEqual([item["assistant_message_id"] for item in commands], ["one", "two"])
        self.assertEqual([item["reported_child_exit_code"] for item in commands], [1, 0])
        self.assertTrue(all(item["child_exit_code"] is None for item in commands))
        with patch.object(results, "read_evidence", return_value=canonical(dict(commands=commands))):
            self.assertEqual(list(results.new_observations({"focused_commands": True}, [], successful_shell=True)),
                             ["C2"])
