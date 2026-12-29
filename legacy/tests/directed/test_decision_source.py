"""Public decision admission on disposable branches, including native continuations."""

from copy import deepcopy
import unittest
from unittest.mock import patch

from forksync.directed import controller
from forksync.directed.state import canonical
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


def text(value):
    return {"type": "text", "text": value}


def wake(history, answer):
    history.extend([dict(type="synthetic", id="job-complete", text="Background work finished"),
                    dict(history[-2], id="resumed", content=[text(answer)]),
                    dict(history[-1], id="next-idle")])


def change(messages, case, objection):
    final = messages[-2]
    answer = final["content"][-1]["text"]
    read = dict(type="tool", id="read-1", name="read", state=dict(status="completed", input={"path": "feature.txt"}))
    earlier = dict(final, id="step", finish="tool-calls", content=[read])
    if case == "prompt":
        messages[-3]["text"] = "different prompt"
    elif case == "parts":
        final["content"] = [text("```json"), text(answer.split("\n", 1)[1])]
    elif case in ("length", "tool-calls", "unknown", "content-filter", "", "interrupted"):
        final["finish"] = case
    elif case == "wake":
        wake(messages, objection)
    elif case == "reverse":
        final["content"] = [text(objection)]
        wake(messages, answer)
    elif case == "mixed":
        final["content"] = [text(objection + "\n\n" + answer)]
    elif case == "competing":
        final["content"][:0] = [text(objection), read]
    elif case == "multipart":
        final["content"].insert(0, text("Commentary {example}"))
    else:
        messages.insert(-2, earlier)
        if case in ("transport", "recovered"):
            earlier.update(finish="error", error={"type": "provider.transport"}, content=[text(answer)])
        if case == "tool":
            earlier["content"].insert(0, text(answer))
        if case in ("tool", "transport"):
            final["content"] = []
        if case == "diagnostic":
            earlier["content"].insert(0, text('```json\n{"diagnostic":true}\n```'))
        if case in ("split", "length-split", "continued"):
            earlier["content"].insert(0, text("```json"))
            if case != "split":
                earlier.update(finish="length", content=earlier["content"][:1])
                messages.insert(-2, dict(type="synthetic", id="length", text="continue"))
            if case != "continued":
                final["content"] = [text(answer.split("\n", 1)[1])]
        if case == "relocated":
            earlier["content"].insert(0, text("explanation"))


class DecisionSource(unittest.TestCase):
    def exercise(self, case, *, ready=False, success=False):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            native = f.native

            def answer(state):
                self.objection = canonical(review(state, verdict="hold", missing_evidence=["unresolved"]))
                return readiness(state) if ready else review(state)

            native.steps.extend([answer, review] if ready else [readiness, answer])
            count = 1 if ready else 2

            def after_post():
                if len(native.calls) == count:
                    change(native.history[native.calls[-1]["sessionID"]], case, self.objection)

            native.after_post = after_post
            export = native.export_session

            def copy_export(session):
                data = deepcopy(export(session))
                if len(native.calls) == count:
                    messages = data["messages"]
                    if case == "relocated":
                        messages[-3]["content"].extend(messages[-2]["content"])
                        messages[-2]["content"] = []
                    if case == "tool-state":
                        messages[-3]["content"][0]["state"]["status"] = "running"
                    if case == "after-export":
                        wake(native.history[session], self.objection)
                return data

            native.export_session = copy_export
            begin = controller.DirectedStore.begin

            def late(store, batch, kind, intent, **kwargs):
                effect = begin(store, batch, kind, intent, **kwargs)
                if case == "after-intent" and kind == ("validation" if ready else "promotion"):
                    wake(native.history[native.calls[-1]["sessionID"]], self.objection)
                return effect

            # execute_recipe includes shutdown and may reject before there is
            # any permission to launch. Count the durable transition itself.
            authorize = controller.DirectedStore.authorize_validation_launch
            with patch.object(controller.DirectedStore, "begin", late), \
                    patch.object(controller.DirectedStore, "authorize_validation_launch",
                                 autospec=True, side_effect=authorize) as launches:
                code, result = f.command("run")
            self.assertEqual(code, 0 if success else 3, (case, result.get("blocker"), f.destination()))
            self.assertEqual(launches.call_count, int(success or not ready))
            self.assertEqual(len(native.calls), 2 if success else count)
            tip = result["final_candidate"]["commit"] if success else f.f0
            self.assertEqual(f.destination(), tip)
            self.assertEqual(result["accepted_fork"], tip)
            self.assertEqual(result["accepted_upstream"], f.endpoint if success else f.u0)
            if success:
                self.assertIsNone(result["pending_effect"])
            else:
                self.assertEqual(result["current_checkpoint"]["tree"], result["final_candidate"]["tree"])
                self.assertEqual(result["consumption"]["turns"], count)
                self.assertEqual(result["consumption"]["validation_runs"], int(not ready))
                if case in {"relocated", "tool-state", "prompt"}:
                    self.assertEqual(result["blocker"]["code"], "AUTH_ATTRIBUTION_AMBIGUOUS")
                    self.assertEqual(result["pending_effect"]["kind"], "prompt")
                    self.assertIn("conflicting_export", result["pending_evidence"])
                    code, still = f.command("resume")
                    self.assertEqual((code, still["pending_effect"]), (3, result["pending_effect"]))
                    self.assertEqual(len(native.calls), count)
                    self.assertEqual(f.destination(), f.f0)
                else:
                    if case in {"wake", "reverse", "after-export", "after-intent"}:
                        expected = "DIRECTED_DECISION_SUPERSEDED"
                    elif case in {"length", "tool-calls", "unknown", "content-filter", "", "interrupted"}:
                        expected = "DIRECTED_SOURCE_INELIGIBLE"
                    else:
                        expected = "DIRECTED_RESULT_INCOMPLETE"
                    self.assertIsNone(result["pending_effect"])
                    self.assertEqual(result["blocker"]["code"], expected)
                    self.assertEqual(result["rejections"][-1]["code"], expected)

    def test_ineligible_readiness_never_launches_validation(self):
        for case in ("transport", "tool", "split", "parts", "length", "competing", "prompt", "tool-state", "relocated"):
            with self.subTest(case=case):
                self.exercise(case, ready=True)

    def test_ineligible_source_never_promotes(self):
        for case in ("transport", "tool", "split", "length-split", "parts", "length", "tool-calls",
                     "unknown", "interrupted", "content-filter", "", "relocated", "tool-state", "prompt"):
            with self.subTest(case=case):
                self.exercise(case)

    def test_continuation_never_authorizes_either_effect(self):
        for case in ("wake", "reverse", "after-export", "after-intent"):
            for ready in (True, False):
                with self.subTest(case=case, ready=ready):
                    self.exercise(case, ready=ready)

    def test_only_the_eligible_answer_matters(self):
        for case in ("recovered", "diagnostic", "continued", "multipart"):
            with self.subTest(case=case):
                self.exercise(case, success=True)

    def test_same_aggregate_cannot_replace_initial_source_after_crash(self):
        for boundary in ("initial_source", "terminal_observation", "terminal_export"):
            with self.subTest(boundary=boundary), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([readiness, review])
                original = controller.DirectedStore.amend_intent

                def crash(store, effect, intent):
                    original(store, effect, intent)
                    if boundary in intent:
                        raise RuntimeError("interrupted evidence capture")

                with patch.object(controller.DirectedStore, "amend_intent", crash):
                    self.assertEqual(f.command("run")[0], 6)
                messages = f.native.history[f.native.calls[-1]["sessionID"]]
                value = messages[-2]["content"][0]["text"]
                messages[-2]["content"] = [text("```json"), text(value.split("\n", 1)[1])]
                code, held = f.command("resume")
                self.assertEqual((code, held["blocker"]["code"]), (3, "AUTH_ATTRIBUTION_AMBIGUOUS"))
                self.assertEqual(held["pending_effect"]["kind"], "prompt")
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertEqual(len(f.native.calls), 1)
                self.assertEqual(f.destination(), f.f0)

    def test_mixed_decisions_do_not_promote(self):
        self.exercise("mixed")

    def test_equivalent_representations_cost_only_the_three_required_turns(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)

            def resolution(state):
                value = implement(state)[0]
                value["knowledge_proposals"] = {"seams": "The endpoint owns admission."}
                return "Resolved the conflict. {notes}\n\n" + canonical(value), {"feature.txt": b"resolved"}

            f.native.steps.extend([resolution, readiness, lambda s: canonical(review(s))])
            code, done = f.command("run")
            self.assertEqual(code, 0, done["blocker"])
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.native.calls), 3)
            self.assertEqual(f.repository.text("show", f.destination() + ":feature.txt"), "resolved")
            details = f.batch()["details"]
            self.assertEqual(len(details["pending_knowledge"]), 1)
            self.assertEqual([turn["decision"]["representation"] for turn in details["turns"]],
                             ["paragraph", "fenced", "standalone"])
            self.assertIsNone(done["pending_effect"])

    def test_unexplained_vote_cannot_clear_a_hold(self):
        for ready in (False, True):
            with self.subTest(ready=ready), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                def veto(state):
                    return review(state, verdict="hold", missing_evidence=["Need coverage of cleanup"])
                f.native.steps.extend([veto] if ready else [readiness, veto])
                code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_ACCEPT_HOLD"))
                f.native.steps.extend([readiness, review] if ready else [review])
                code, still = f.command("resume")
                self.assertEqual(code, 3, still.get("blocker"))
                self.assertEqual(f.destination(), f.f0)
                self.assertEqual(still["consumption"]["validation_runs"], int(not ready))
                self.assertEqual(still["blocker"]["code"], "DIRECTED_VETO_OPEN")

    def test_reconsideration_binds_original_objection_and_reuses_green(self):
        for basis in ("validation", "absent"):
            with self.subTest(basis=basis), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([readiness, lambda s: review(s, verdict="hold", missing_evidence=["cleanup"])])
                code, held = f.command("run")
                self.assertEqual(code, 3)
                original = f.batch()["details"]["turns"][-1]

                def reconsider(state):
                    key, = state["objections"]
                    self.assertEqual(state["objections"][key]["turn_id"], original["turn_id"])
                    self.assertEqual(state["latest_validation"]["receipt_id"], held["last_validation"]["receipt_id"])
                    return review(state, resolutions={key: dict(basis=basis, explanation=
                        "The retained unit lane exit record confirms cleanup after the child exited.")})

                f.native.steps.append(reconsider)
                code, result = f.command("resume")
                self.assertEqual(code, 0 if basis == "validation" else 3, result.get("blocker"))
                self.assertEqual(f.batch()["details"]["turns"][-2], original)
                self.assertEqual(result["consumption"]["validation_runs"], 1)
                self.assertEqual(len(f.native.calls), 3)
                self.assertEqual(f.destination() == f.f0, basis == "absent")

    def test_stale_reference_or_missing_basis_never_authorizes(self):
        for problem in ("reference", "assessment"):
            with self.subTest(problem=problem), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                def ready(state):
                    self.ref = state["review_ref"]
                    return readiness(state)
                def stale(state):
                    self.assertNotEqual(state["review_ref"], self.ref)
                    answer = review(state)
                    self.assertFalse({"candidate_tree", "candidate_commit", "scope"} & answer.keys())
                    if problem == "assessment":
                        return dict(answer, validation_assessment="")
                    return dict(answer, review_ref=self.ref)
                f.native.steps.extend([ready, stale])
                code, held = f.command("run")
                self.assertEqual(code, 3)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_REVIEW_STALE" if problem == "reference"
                                 else "DIRECTED_VALIDATION_ASSESSMENT_MISSING")
                self.assertEqual(held["consumption"]["validation_runs"], 1)
                self.assertEqual(f.destination(), f.f0)

    def test_fresh_independent_judgment_sees_superseding_hold_after_intent(self):
        for ready in (True, False):
            with self.subTest(ready=ready), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([readiness] if ready else [readiness, review])
                begin = controller.DirectedStore.begin

                def late(store, batch, kind, intent):
                    effect = begin(store, batch, kind, intent)
                    if kind == ("validation" if ready else "promotion"):
                        messages = f.native.history[f.native.calls[-1]["sessionID"]]
                        wake(messages, "Prior calculation wrong. HOLD pending cleanup evidence.")
                    return effect

                with patch.object(controller.DirectedStore, "begin", late):
                    code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_DECISION_SUPERSEDED"))
                self.assertEqual(held["consumption"]["validation_runs"], int(not ready))
                self.assertEqual(f.destination(), f.f0)
                self.assertIsNone(held["pending_effect"])

                def reconsider(state):
                    from pathlib import Path
                    import json
                    entry = json.loads(Path(state["history"]).read_text())[-1]
                    self.assertIn("HOLD pending cleanup evidence", Path(entry["continuation"]).read_text())
                    key, = state["objections"]
                    return review(state, resolutions={key: dict(basis="candidate" if ready else "validation",
                        explanation="Checked teardown against the unit test and the tracked cleanup path.")})

                f.native.steps.extend([reconsider, review] if ready else [reconsider])
                code, done = f.command("resume")
                self.assertEqual(code, 0, done["blocker"])
                self.assertEqual(done["consumption"]["validation_runs"], 1)
                self.assertEqual(len(f.native.calls), 3)
                self.assertNotEqual(f.destination(), f.f0)

    def test_activity_during_validation_preflight_prevents_child_launch(self):
        import subprocess
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(readiness)
            execute = controller.execute_recipe
            popen = subprocess.Popen
            launches = []

            def preflight(ctrl, effect, interrupted, timeout):
                wake(f.native.history[f.native.calls[-1]["sessionID"]], "New unresolved evidence")

                def detect(argv, *args, **kwargs):
                    if argv == effect["intent"]["argv"]:
                        launches.append(argv)
                    return popen(argv, *args, **kwargs)

                with patch.object(subprocess, "Popen", detect):
                    return execute(ctrl, effect, interrupted, timeout)

            with patch.object(controller, "execute_recipe", preflight):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_DECISION_SUPERSEDED"))
            self.assertEqual(launches, [])
            self.assertEqual(held["consumption"]["validation_runs"], 0)
            self.assertEqual(held["accepted_fork"], f.f0)
            self.assertIsNone(held["pending_effect"])
            self.assertEqual(f.destination(), f.f0)
