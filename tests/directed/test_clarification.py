"""The report can change without replaying the engineering or granting review authority."""

import os
import signal
import subprocess
import unittest
from unittest.mock import patch

from forksync.directed import controller, results
from forksync.directed.state import canonical, identity, read_evidence
from forksync.outcomes import Hold
from tests.directed.test_findings_loop import FINDING
from tests.directed.test_readiness import observe
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


def malformed(state):
    claim, edits = implement(state, changes={"feature.txt": b"saved\n"})
    del claim["knowledge_proposals"]
    return claim, edits


def wrong_type(state):
    return dict(implement(state)[0], remaining_obligations="")


def invalid_notes(state):
    return dict(status="ready_for_acceptance", knowledge_proposals=[])


def confirm_empty(state):
    return dict(status="ready_for_acceptance", knowledge_proposals={})


class ReportClarification(unittest.TestCase):
    def test_charged_intent_recovers_then_corrects_without_another_edit(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([malformed, invalid_notes, confirm_empty, readiness, review])
            begin = controller.DirectedStore.begin
            ids = []

            def crash(store, batch, kind, intent):
                effect = begin(store, batch, kind, intent)
                if kind == "prompt" and intent["invocation"].get("recovery"):
                    ids.append(intent["prompt"]["prompt_message_id"])
                    raise RuntimeError("after clarification reservation")
                return effect

            with patch.object(controller.DirectedStore, "begin", crash):
                self.assertEqual(f.command("run")[0], 6)
            stopped = f.command("status")[1]
            self.assertFalse(stopped["pending_effect"]["sent"])
            self.assertEqual(stopped["pending_effect"]["recovery"]["clarification"], 1)
            self.assertEqual((stopped["consumption"]["turns"], len(f.native.calls)), (2, 1))
            before = f.batch()["details"]
            self.assertEqual(len(before["checkpoints"]), 2)
            self.assertEqual(f.destination(), f.f0)
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            details = f.batch()["details"]
            first, second, third, ready, final = details["turns"]
            self.assertEqual(first, before["turns"][0])
            self.assertEqual(details["checkpoints"], before["checkpoints"])
            self.assertEqual(ids, [second["prompt_message_id"]])
            self.assertEqual([t["result"] for t in (first, second)], [None, None])
            self.assertEqual([t["purpose"] for t in (ready, final)], ["readiness", "final"])
            self.assertEqual(len({call["id"] for call in f.native.calls}), 5)
            self.assertEqual((done["consumption"]["turns"], done["consumption"]["validation_runs"]), (5, 1))
            self.assertEqual(f.destination(), done["last_validation"]["candidate_commit"])
            self.assertEqual(f.repository.text("show", f.destination() + ":feature.txt"), "saved")
            for n, turn in enumerate([second, third], 1):
                self.assertEqual(turn["recovery"]["clarification"], n)
                self.assertEqual(turn["recovery"]["correction"], first["turn_id"])
                self.assertEqual(turn["manifest"]["checkpoint"], before["current_checkpoint"])
                self.assertNotEqual(turn["session_id"], first["session_id"])
                self.assertEqual(f.native.sessions[turn["session_id"]]["permissions"],
                                 [dict(action="*", resource="*", effect="deny")])
                prompt = read_evidence(turn["prompt"]).decode()
                self.assertIn("Do not repeat engineering", prompt)
                self.assertIn("missing fields", prompt)
                self.assertIn("Original decision: " + canonical(malformed({"open_findings": []})[0]), prompt)
                self.assertNotIn("argv_prefix", prompt)
                self.assertIn("knowledge_proposals", prompt)
                self.assertNotIn("Reassess the evidence", prompt)
                if n == 2:
                    self.assertIn("knowledge_proposals: expected a JSON object", prompt)
            for key in ("report", "observation", "export"):
                self.assertTrue(read_evidence(first[key]))

    def test_frozen_owner_and_original_ref_survive_a_different_short_id_map(self):
        key = "a" * 32 + ":F1"
        original = dict(implement({}, addressed=["T2.1"])[0], owners={"file": 1}, blockers=None)
        origin = dict(finding_refs={"T2.1": key}, findings={key: {"payload": {"blocking": True}}})
        manifest = dict(origin, reference_series=["ref"], finding_refs={"T3.1": key},
                        report_anchor=results.report_anchor(original, origin),
                        report_fields=results.report_fields(original, origin["finding_refs"], {key}))
        invocation = dict(role="implement", representation_version=results.REPRESENTATION,
                          manifest=manifest, manifest_sha256=identity(manifest))
        reply = dict(status="ready_for_acceptance", blockers=[])
        result = results.parse_result(canonical(reply), invocation, {key})
        self.assertEqual(result, dict(original, blockers=[], findings_addressed=[key]))
        for extra in (dict(owners={"file": 2}), dict(operations={}), dict(remaining_obligations=["repair"])):
            with self.assertRaises(Hold):
                results.parse_result(canonical(dict(reply, **extra)), invocation, {key})
        manifest["report_fields"]["retained"]["summary"] = "Different"
        with self.assertRaisesRegex(Hold, "does not match its dispatch"):
            results.parse_result(canonical(reply), invocation, {key})

    def test_partial_note_correction_preserves_sibling_and_requires_explicit_repair(self):
        with DirectedFixture(conflict=False) as f:
            self.assertEqual(f.command("init")[0], 1)
            notes = dict(seams="Keep both transport paths.", keepers=["Retain the control."])
            f.native.steps.extend([
                lambda s: dict(implement(s)[0], knowledge_proposals=notes),
                confirm_empty,
                lambda s: dict(status="ready_for_acceptance", knowledge_proposals={"keepers": "Retain the control."}),
                readiness, review])
            code, done = f.command("run")
            self.assertEqual(code, 0, done.get("blocker"))
            first, retry, corrected, ready, final = f.batch()["details"]["turns"]
            self.assertIsNone(first["result"])
            self.assertIsNone(retry["result"])
            self.assertEqual(corrected["result"]["knowledge_proposals"], dict(notes, keepers="Retain the control."))
            self.assertEqual(set(ready["manifest"]["resolution_bases"]), {"K1", "K2"})
            self.assertEqual(done["consumption"]["validation_runs"], 1)

    def test_confirmation_cannot_delete_replace_or_add_knowledge(self):
        for replacement in ({}, {"keepers": "Different"}, {"seams": "Different"}):
            with self.subTest(replacement=replacement), DirectedFixture(conflict=False) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([
                    lambda s: dict(wrong_type(s), knowledge_proposals={"seams": "Check both paths."}),
                    lambda s: dict(status="ready_for_acceptance", remaining_obligations=[],
                                   knowledge_proposals=replacement)])
                code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
                self.assertEqual((len(f.native.calls), held["consumption"]["validation_runs"]), (2, 0))
                self.assertEqual(f.destination(), f.f0)

    def test_confirmation_must_be_explicit_and_can_veto(self):
        for answer, expected in (({"knowledge_proposals": {}}, "DIRECTED_RESULT_INCOMPLETE"),
                                 ({"status": "hold", "blockers": ["Uncertain"]}, "DIRECTED_IMPLEMENT_HOLD")):
            with self.subTest(answer=answer), DirectedFixture() as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([malformed, lambda s: answer])
                code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, expected))
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertEqual(f.destination(), f.f0)
                if "blockers" in answer:
                    self.assertEqual(held["implementation_hold"]["reported_blockers"], answer["blockers"])

    def test_frozen_full_report_approval_does_not_enable_compact_confirmation(self):
        with DirectedFixture() as f:
            freeze = controller.freeze

            def old(config, repository, directory):
                authority = freeze(config, repository, directory)
                authority["report_clarification"] = True
                (directory / "authority.json").write_text(canonical(authority))
                return authority

            with patch.object(controller, "freeze", old):
                self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([malformed, confirm_empty])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
            self.assertNotIn("report_fields", f.batch()["details"]["turns"][-1]["manifest"])
            self.assertEqual(f.destination(), f.f0)

    def test_exhaustion_survives_resume_and_model_change(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([malformed, invalid_notes, invalid_notes])
            for args in (("run",), ("resume",), ("resume", "--replace-model", "implement=fixture/new#max")):
                code, held = f.command(*args)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_CLARIFICATION_EXHAUSTED"))
                self.assertEqual((len(f.native.calls), held["consumption"]["turns"]), (3, 3))
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertIsNone(held["pending_effect"])
                self.assertEqual(f.destination(), f.f0)

    def test_interrupt_before_post_spends_the_reserved_slot(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([malformed, invalid_notes])
            begin = controller.DirectedStore.begin

            def stop(store, batch, kind, intent):
                effect = begin(store, batch, kind, intent)
                if kind == "prompt" and intent["invocation"].get("recovery"):
                    os.kill(os.getpid(), signal.SIGUSR1)
                return effect

            with patch.object(controller.DirectedStore, "begin", stop):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_PROMPT_NOT_DISPATCHED"))
            self.assertEqual((len(f.native.calls), held["consumption"]["turns"]), (1, 2))
            code, held = f.command("resume")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_CLARIFICATION_EXHAUSTED"))
            self.assertEqual((len(f.native.calls), held["consumption"]["turns"]), (2, 3))
            self.assertEqual(f.batch()["details"]["turns"][-1]["recovery"]["clarification"], 2)
            self.assertEqual(f.destination(), f.f0)

    def test_evidence_remains_owned_by_original_turn_and_exact_candidate(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def check():
                if len(f.native.calls) == 3:
                    run = subprocess.run(["grep", "-x", "fork", "feature.txt"], cwd=f.repository.path,
                                         capture_output=True, text=True)
                    observe(f, "shell", {"command": "grep -x fork feature.txt"}, run.stdout, exit=run.returncode)

            def close(state):
                return review(state, resolved_finding_ids=[state["open_findings"][0]["ref"]])

            f.native.after_post = check
            f.native.steps.extend([readiness, lambda s: review(s, verdict="findings", findings=[FINDING],
                                                              missing_evidence=["F1"]),
                                   wrong_type, lambda s: dict(status="ready_for_acceptance", remaining_obligations=[]), close])
            code, done = f.command("run")
            self.assertEqual(code, 0, done.get("blocker"))
            ready, finding, original, correction, final = f.batch()["details"]["turns"]
            self.assertEqual(ready["candidate"], final["candidate"])
            self.assertEqual(finding["manifest"]["validation"], final["manifest"]["validation"])
            self.assertEqual(final["manifest"]["review_followup"]["evidence"],
                             {original["turn_id"]: original["focused_commands"]["sha256"]})
            self.assertIsNone(original["result"])
            self.assertIsNone(correction["focused_commands"])
            self.assertEqual((len(f.native.calls), done["consumption"]["validation_runs"]), (5, 1))
            self.assertEqual(f.destination(), ready["candidate"]["commit"])

    def test_untrusted_or_contradictory_reports_get_no_automatic_turn(self):
        for issue in ("unknown", "hold", "duplicate", "conflict", "obligation", "missing judgment"):
            with self.subTest(issue=issue), DirectedFixture(conflict=False) as f:
                self.assertEqual(f.command("init")[0], 1)

                def invalid(state):
                    value = wrong_type(state)
                    negative = dict(value, status="hold", blockers=["stop"])
                    return {"unknown": dict(value, security_objection="do not ship"),
                            "hold": negative, "duplicate": '{"status":"hold",' + canonical(value)[1:],
                            "conflict": canonical(negative) + "\n\n" + canonical(value),
                            "obligation": dict(value, remaining_obligations=["repair"]),
                            "missing judgment": {k: v for k, v in value.items() if k != "status"}}[issue]

                f.native.steps.append(invalid)
                code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
                if issue == "unknown":
                    self.assertIn('unexpected fields ["security_objection"]', held["detail"])
                self.assertEqual((len(f.native.calls), held["consumption"]["validation_runs"]), (1, 0))
                self.assertEqual(f.destination(), f.f0)

    def test_legacy_budget_and_permission_drift_block_dispatch(self):
        for case, expected in (("legacy", "DIRECTED_RESULT_INCOMPLETE"),
                               ("budget", "DIRECTED_BUDGET_EXHAUSTED"),
                               ("permission", "RUNTIME_PERMISSION_MODEL")):
            with self.subTest(case=case), DirectedFixture() as f:
                freeze = controller.freeze

                def approval(config, repository, directory):
                    authority = freeze(config, repository, directory)
                    if case == "legacy":
                        del authority["report_clarification"]
                        (directory / "authority.json").write_text(canonical(authority))
                    return authority

                if case == "budget":
                    f.config["limits"]["max_model_turns"] = 1
                    f.write_config()
                with patch.object(controller, "freeze", approval):
                    self.assertEqual(f.command("init")[0], 1)

                def drift():
                    if case == "permission" and len(f.native.sessions) == 2:
                        session = list(f.native.sessions.values())[-1]
                        session["permissions"] = [dict(action="*", resource="*", effect="allow")]

                f.native.after_create = drift
                f.native.steps.append(malformed)
                code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, expected))
                self.assertEqual((len(f.native.calls), held["consumption"]["turns"]), (1, 1))
                self.assertEqual(f.repository.text("show", "HEAD:feature.txt"), "saved")
                self.assertEqual(f.destination(), f.f0)

    def test_empty_provider_failure_has_no_separate_allowance(self):
        from tests.directed.test_model_retry import reject_first_prompts

        with DirectedFixture(conflict=False) as f:
            self.assertEqual(f.command("init")[0], 1)

            def empty(state):
                reject_first_prompts(f, 3)

            f.native.steps.extend([wrong_type, empty, empty])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_CLARIFICATION_EXHAUSTED"))
            self.assertEqual((len(f.native.calls), held["consumption"]["turns"]), (3, 3))
            self.assertEqual(held["consumption"]["validation_runs"], 0)
            self.assertEqual([t["classification"] for t in held["rejections"]],
                             ["communication", "provider_unavailable", "provider_unavailable"])
            self.assertTrue(all(len(f.native.sessions[c["sessionID"]]["permissions"]) == 1
                                for c in f.native.calls[1:]))
            self.assertEqual(f.destination(), f.f0)

    def test_changed_candidate_after_validation_needs_fresh_review_and_profile(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, lambda s: review(s, verdict="findings", findings=[FINDING]),
                                   malformed, confirm_empty, readiness,
                                   lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]])])
            code, done = f.command("run")
            self.assertEqual(code, 0, done.get("blocker"))
            first, rejected, original, correction, ready, final = f.batch()["details"]["turns"]
            self.assertEqual((len(f.native.calls), done["consumption"]["validation_runs"]), (6, 2))
            self.assertEqual(first["candidate"], rejected["candidate"])
            self.assertNotEqual(ready["candidate"]["tree"], first["candidate"]["tree"])
            self.assertEqual(ready["candidate"], final["candidate"])
            self.assertNotEqual(rejected["manifest"]["validation"], final["manifest"]["validation"])
            self.assertEqual(correction["recovery"]["correction"], original["turn_id"])
            self.assertEqual(f.destination(), final["candidate"]["commit"])

    def test_local_id_shared_by_two_reviews_stays_ambiguous(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def finding(state):
                return review(state, verdict="findings", findings=[dict(
                    FINDING, id="F2", evidence="Review of " + state["final_candidate"]["commit"])])

            def ambiguous(state):
                items = state["open_findings"]
                self.assertEqual([item["id"].split(":")[-1] for item in items], ["F2", "F2"])
                return implement(state, addressed=["F2", items[1]["ref"]], changes={"feature.txt": b"second"})

            f.native.steps.extend([finding, lambda s: implement(s, changes={"feature.txt": b"first"}),
                                   finding, ambiguous])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
            self.assertIn('unknown references ["F2"]', held["detail"])
            self.assertEqual((len(f.native.calls), held["open_findings"], held["consumption"]["validation_runs"]),
                             (4, 2, 0))
            self.assertEqual(f.repository.text("show", "HEAD:feature.txt"), "second")
            self.assertEqual(f.destination(), f.f0)

    def test_correction_cannot_change_claims_or_suppress_a_veto(self):
        for change, expected in ((dict(summary="Different implementation"), "DIRECTED_RESULT_INCOMPLETE"),
                                 (dict(status="hold", blockers=["Unverified repair"]), "DIRECTED_IMPLEMENT_HOLD")):
            with self.subTest(change=change), DirectedFixture() as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([malformed, lambda s: dict(implement(s)[0], **change)])
                code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, expected))
                self.assertEqual((len(f.native.calls), held["consumption"]["validation_runs"]), (2, 0))
                self.assertEqual(f.destination(), f.f0)
                if "blockers" in change:
                    self.assertEqual(held["implementation_hold"]["reported_blockers"], change["blockers"])

    def test_interrupted_admitted_clarification_is_read_only_on_resume(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([malformed, implement])

            def interrupt():
                if len(f.native.calls) == 2:
                    session = f.native.calls[-1]["sessionID"]
                    del f.native.history[session][1:]  # Admitted, no terminal answer.
                    os.kill(os.getpid(), signal.SIGUSR1)

            f.native.after_post = interrupt
            with patch.object(f.native, "interrupt", wraps=f.native.interrupt) as stop:
                for operation in ("run", "resume"):
                    code, held = f.command(operation)
                    self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_TURN_UNRESOLVED"))
                    self.assertEqual(held["pending_effect"]["recovery"]["clarification"], 1)
                    self.assertTrue(held["pending_effect"]["sent"])
                    self.assertEqual((len(f.native.calls), held["consumption"]["turns"]), (2, 2))
                    self.assertEqual(held["consumption"]["validation_runs"], 0)
                    self.assertEqual(len(f.batch()["details"]["checkpoints"]), 2)
                    self.assertEqual(f.destination(), f.f0)
                self.assertEqual(stop.call_count, 1)
                self.assertEqual(stop.call_args.args[0], f.native.calls[1]["sessionID"])
