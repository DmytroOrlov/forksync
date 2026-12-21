"""Cross-check decisions at the points where validation and delivery become possible."""

from copy import deepcopy
import json
import subprocess
import unittest
from unittest.mock import patch

from forksync.directed import controller, native, results
from forksync.directed.state import canonical, read_evidence
from tests.directed.test_decision_source import text, wake
from tests.directed.test_first_run import run_cli
from tests.support.directed_fixture import CASE_IDENTITIES, DirectedFixture, implement, readiness, review


def fenced(value):
    return "```json\n" + canonical(value) + "\n```"


class DecisionIntegrity(unittest.TestCase):
    def test_split_competition_and_misspelled_hold_survive_another_vote(self):
        reason = "A required negative test failed. Do not promote."
        for case in ("split", "HOLD", " Hold "):
            with self.subTest(case=case), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)

                def answer(state):
                    if case == "split":
                        return review(state)
                    return review(state, verdict=case, validation_assessment=reason,
                                  knowledge_proposals={"seams": "Discard me"})

                def split():
                    if case == "split" and len(f.native.calls) == 2:
                        parts = f.native.history[f.native.calls[-1]["sessionID"]][-2]["content"]
                        claim = json.loads(parts[-1]["text"].splitlines()[1])
                        veto = canonical(dict(claim, verdict="hold", missing_evidence=[reason]))
                        parts[:0] = [text("Decision: {"), text(veto[1:])]

                f.native.after_post = split
                f.native.steps.extend([readiness, answer, review])
                code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
                code, again = f.command("resume")
                self.assertEqual((code, again["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                self.assertEqual((f.destination(), again["accepted_fork"]), (f.f0, f.f0))
                details = f.batch()["details"]
                turn, next_vote = details["turns"][1:]
                self.assertIsNone(turn["result"])
                self.assertFalse(details["pending_knowledge"])
                objection = next_vote["manifest"]["objections"]["V2"]
                self.assertEqual(objection["report_sha256"], turn["report"]["sha256"])
                if case != "split":
                    self.assertEqual(objection["reasons"], [reason])

    def test_used_readiness_with_a_hidden_competing_claim_cannot_promote_after_upgrade(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])

            def split_readiness():
                if len(f.native.calls) == 1:
                    parts = f.native.history[f.native.calls[-1]["sessionID"]][-2]["content"]
                    claim = json.loads(parts[-1]["text"].splitlines()[1])
                    veto = canonical(dict(claim, verdict="hold", missing_evidence=["unresolved"]))
                    parts[:0] = [text("Decision: {"), text(veto[1:])]

            f.native.after_post = split_readiness
            # Reproduce 2087cca's successful single-part parse, then upgrade
            # after the receipt and final vote have already been recorded.
            with (patch.object(results, "decision_text", lambda parts: parts[-1]["text"]),
                  patch.object(controller.Controller, "promotion", side_effect=RuntimeError("controller stopped"))):
                self.assertEqual(f.command("run")[0], 6)
            self.assertEqual(f.batch()["next_operation"], "promotion")
            code, held = f.command("resume")
            self.assertEqual((code, f.destination(), held["accepted_fork"]), (3, f.f0, f.f0))
            self.assertEqual((len(f.native.calls), held["consumption"]["validation_runs"]), (2, 1))

    def test_inline_multiline_objection_blocks_fenced_and_bare_pass(self):
        for wrap in (fenced, canonical):
            with self.subTest(wrap=wrap.__name__), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)

                def both(state):
                    objection = review(state, verdict="hold", missing_evidence=["unresolved"])
                    return "Decision: " + json.dumps(objection, indent=2) + "\n\n" + wrap(review(state))

                f.native.steps.extend([readiness, both])
                code, held = f.command("run")
                self.assertEqual((code, f.destination()), (3, f.f0))
                self.assertEqual(held["blocker"]["code"], "DIRECTED_RESULT_INCOMPLETE")

    def test_rejected_objections_require_evidence_on_resume(self):
        for mixed in (True, False):
            with self.subTest(mixed=mixed), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)

                def rejected(state):
                    veto = review(state, verdict="hold", missing_evidence=["cleanup was never checked"])
                    if mixed:
                        return canonical(veto) + "\n\n" + fenced(review(state))
                    return dict(veto, knowledge_proposals={"seams": ["invalid"]})

                f.native.steps.extend([readiness, rejected, review])
                code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
                code, again = f.command("resume")
                self.assertEqual((code, f.destination()), (3, f.f0))
                self.assertEqual(again["blocker"]["code"], "DIRECTED_VETO_OPEN")
                self.assertEqual(again["consumption"]["validation_runs"], 1)
                turns = f.batch()["details"]["turns"]
                self.assertIsNone(turns[1]["result"])
                self.assertEqual(turns[-1]["manifest"]["objections"]["V2"]["turn_id"], turns[1]["turn_id"])

    def test_conflict_cannot_be_replaced_by_a_clean_export(self):
        for case in ("hash", "readiness", "unrelated"):
            with self.subTest(case=case), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([readiness, review])
                export = f.native.export_session

                def change(session):
                    data = deepcopy(export(session))
                    if len(f.native.calls) == 2:
                        if case == "unrelated":
                            return {"info": {"id": "ses_elsewhere"}, "messages": []}
                        if case == "hash":
                            data["messages"][-3]["metadata"]["forksync_request_hash"] = "0" * 64
                        message = data["messages"][-2 if case == "hash" else 1]
                        claim = json.loads(message["content"][-1]["text"].splitlines()[1])
                        message["content"] = [text(fenced(dict(claim, verdict="hold", missing_evidence=["gap"])))]
                    return data

                with patch.object(f.native, "export_session", change):
                    code, held = f.command("run")
                self.assertEqual((code, f.destination()), (3, f.f0))
                self.assertEqual(held["blocker"]["code"], "AUTH_CURRENT_TURN_MISSING" if case == "unrelated"
                                 else "AUTH_ATTRIBUTION_AMBIGUOUS")
                code, result = f.command("resume")
                self.assertEqual(len(f.native.calls), 2)
                self.assertEqual(result["consumption"]["validation_runs"], 1)
                if case == "unrelated":
                    self.assertEqual((code, f.destination()), (0, result["final_candidate"]["commit"]))
                else:
                    self.assertEqual((code, f.destination()), (3, f.f0))
                    self.assertEqual(result["pending_effect"], held["pending_effect"])
                    self.assertIn("conflicting_export", result["pending_evidence"])

    def test_paged_final_turn_rechecks_readiness_at_shutdown(self):
        for case in ("conflict", "unrelated", "match"):
            with self.subTest(case=case), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([readiness, review])
                read, export = f.native.messages, f.native.export_session
                reads = 0

                def page(session, **kwargs):
                    return read(session, **kwargs)[-3:]

                def full(session):
                    nonlocal reads
                    data = deepcopy(export(session))
                    if len(f.native.calls) == 2:
                        reads += 1
                        if case == "unrelated" and reads == 2:
                            return {"info": {"id": "ses_elsewhere"}, "messages": []}
                        if case == "conflict" and reads > 1:
                            data["messages"][1]["content"] = [text("Earlier readiness changed")]
                    return data

                with patch.object(f.native, "messages", page), patch.object(f.native, "export_session", full):
                    code, outcome = f.command("run")
                    if case == "unrelated":
                        self.assertEqual((code, f.destination()), (3, f.f0))
                        self.assertEqual(outcome["blocker"]["code"], "AUTH_CURRENT_TURN_MISSING")
                        code, outcome = f.command("resume")
                self.assertEqual(reads, 3 if case == "unrelated" else 2)
                self.assertEqual(code, 3 if case == "conflict" else 0, outcome.get("blocker"))
                self.assertEqual(f.destination(), f.f0 if case == "conflict" else outcome["final_candidate"]["commit"])
                if case == "conflict":
                    self.assertEqual(f.command("resume")[0], 3)
                    self.assertEqual(f.destination(), f.f0)
                self.assertEqual(len(f.native.calls), 2)
                self.assertEqual(outcome["consumption"]["validation_runs"], 1)

    def test_partial_readiness_seen_only_once_survives_restart(self):
        for case in ("first page", "crash", "shutdown", "export", "consistent export"):
            with self.subTest(case=case), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([readiness, review])
                read, export = f.native.messages, f.native.export_session
                compare = controller.Controller.verify_fragment
                seen = []
                closing = False

                def clipped(sid):
                    page = deepcopy(read(sid)[1:])
                    if case != "consistent export":
                        page[0]["content"] = [text("Earlier readiness now reports HOLD")]
                    seen.append(sid)
                    return page

                def once(sid, **kwargs):
                    if len(f.native.calls) == 2 and not seen and (
                            case in ("first page", "crash") or case == "shutdown" and closing):
                        return clipped(sid)
                    return read(sid, **kwargs)

                def partial(sid):
                    result = export(sid)
                    if len(f.native.calls) == 2 and not seen and case.endswith("export"):
                        return dict(result, messages=clipped(sid)[:1])
                    return result

                def compare_or_crash(current, *args, **kwargs):
                    if case == "crash" and seen:
                        raise RuntimeError("lost between linking and checking a partial observation")
                    return compare(current, *args, **kwargs)

                def opening(database, sessions):
                    nonlocal closing
                    closing = len(f.native.calls) == 2
                    return f.session_cursors(database, sessions)

                with (patch.object(f.native, "messages", once), patch.object(f.native, "export_session", partial),
                      patch.object(controller.Controller, "verify_fragment", compare_or_crash),
                      patch.object(native, "session_cursors", opening)):
                    code, first = f.command("run")
                self.assertEqual(len(seen), 1)
                self.assertEqual((code, f.destination()), (6 if case == "crash" else 3, f.f0))
                if case != "crash":
                    self.assertEqual(first["blocker"]["code"], "AUTH_CURRENT_TURN_MISSING" if case == "consistent export"
                                     else "AUTH_ATTRIBUTION_AMBIGUOUS")
                code, again = f.command("resume")
                self.assertEqual((len(f.native.calls), again["consumption"]["validation_runs"]), (2, 1))
                if case == "consistent export":
                    self.assertEqual((code, f.destination()), (0, again["final_candidate"]["commit"]))
                else:
                    self.assertEqual((code, again["blocker"]["code"]), (3, "AUTH_ATTRIBUTION_AMBIGUOUS"))
                    self.assertEqual((f.destination(), again["accepted_fork"]), (f.f0, f.f0))

    def test_accept_wakes_while_controller_reads_implement(self):
        for effect in ("promotion", "validation"):
            with self.subTest(effect=effect), DirectedFixture(conflict=False) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([implement, readiness, review])
                begin = controller.DirectedStore.begin
                execute = controller.execute_recipe
                read = f.native.messages
                armed = fired = False

                def arm(store, batch, kind, intent, **kwargs):
                    nonlocal armed
                    record = begin(store, batch, kind, intent, **kwargs)
                    if kind == effect == "promotion":
                        armed = True
                    return record

                def preflight(*args):
                    nonlocal armed
                    if effect == "validation":
                        armed = True
                    return execute(*args)

                def race(session, **kwargs):
                    nonlocal fired
                    if armed and not fired and session == f.native.calls[0]["sessionID"]:
                        fired = True
                        wake(f.native.history[f.native.calls[-1]["sessionID"]], "HOLD. Cleanup is unverified.")
                    return read(session, **kwargs)

                f.native.messages = race
                with (patch.object(controller.DirectedStore, "begin", arm),
                      patch.object(controller, "execute_recipe", preflight)):
                    code, held = f.command("run")
                self.assertTrue(fired)
                self.assertEqual((code, f.destination()), (3, f.f0))
                self.assertEqual(held["consumption"]["validation_runs"], int(effect == "promotion"))
                self.assertIsNone(held["pending_effect"])

    def test_interrupted_shutdown_cannot_erase_a_late_objection(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])

            def stop(record, limits, sessions):
                if len(f.native.calls) == 1:
                    return f.stop_client(record, limits, sessions)
                wake(f.native.history[sessions[0]], "HOLD. Missing evidence.")
                f.stop_client(record, limits, sessions)
                raise RuntimeError("lost confirmation of shutdown")

            with patch.object(native, "stop_client", stop):
                self.assertEqual(f.command("run")[0], 6)
            self.assertTrue(all(process.poll() == 0 for process in f.native_processes.values()))
            code, held = f.command("resume")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_FINALITY_UNKNOWN"))
            self.assertIsNone(held["pending_effect"])
            # Even a subsequent matching read cannot revoke the recorded conflict.
            del f.native.history[f.native.calls[-1]["sessionID"]][-3:]
            code, held = f.command("resume")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_FINALITY_UNKNOWN"))
            self.assertEqual(held["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.native.calls), 2)
            self.assertEqual(f.destination(), f.f0)
            self.assertEqual(f.command("retire", "--run-id", held["batch_id"], "--reason",
                                       "Conflicting native decision")[0], 0)
            self.assertEqual(f.destination(), f.f0)

    def test_dispatch_conflict_survives_crash_before_comparison(self):
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                self.interrupted_export(legacy)

    def test_completed_legacy_review_cannot_hide_a_contradictory_export(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])
            finish = controller.Controller.finish_turn

            def legacy_finish(current, effect, observation, report, export, observed, focused):
                if effect["intent"]["invocation"]["purpose"] != "final":
                    return finish(current, effect, observation, report, export, observed, focused)
                # The old controller accepted a clean reread after shelving
                # this contradictory export under unmatched_exports.
                prior = json.loads(read_evidence(export))
                prior["messages"][-3]["metadata"]["forksync_request_hash"] = "wrong"
                prior["messages"][-2]["content"] = [text("HOLD")]
                ref = current.store.receipt(current.batch["batch_id"], current.json_bytes(prior))
                intent = dict(effect["intent"], unmatched_exports={ref["sha256"]: ref})
                intent.pop("export_reads")
                current.store.amend_intent(effect, intent)
                finish(current, effect, observation, report, export, observed, focused)
                raise RuntimeError("upgrade after recording the final vote")

            with patch.object(controller.Controller, "finish_turn", legacy_finish):
                self.assertEqual(f.command("run")[0], 6)
            self.assertEqual(f.batch()["next_operation"], "promotion")
            code, held = f.command("resume")
            self.assertEqual((code, f.destination()), (3, f.f0))
            self.assertEqual(held["blocker"]["code"], "AUTH_ATTRIBUTION_AMBIGUOUS")
            self.assertEqual(len(f.native.calls), 2)

    def interrupted_export(self, legacy):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])
            export, amend = f.native.export_session, controller.DirectedStore.amend_intent

            def inconsistent(sid):
                data = deepcopy(export(sid))
                data["messages"][0]["metadata"]["forksync_request_hash"] = "wrong"
                return data

            def crash(store, effect, intent):
                if legacy and "terminal_export" in intent:
                    # The prior controller stored conflicting identity under
                    # unmatched_exports and allowed a fresh read on resume.
                    intent = dict(intent)
                    wrong = intent.pop("terminal_export")
                    intent.pop("export_reads")
                    intent["unmatched_exports"] = {wrong["sha256"]: wrong}
                amend(store, effect, intent)
                if "terminal_export" in intent or "unmatched_exports" in intent:
                    raise RuntimeError("lost after linking export")

            with (patch.object(f.native, "export_session", inconsistent),
                  patch.object(controller.DirectedStore, "amend_intent", crash)):
                self.assertEqual(f.command("run")[0], 6)
            code, held = f.command("resume")
            self.assertEqual((code, held["consumption"]["validation_runs"]), (3, 0))
            self.assertEqual(held["blocker"]["code"], "AUTH_ATTRIBUTION_AMBIGUOUS")
            self.assertIn("conflicting_export", held["pending_evidence"])
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(f.destination(), f.f0)

    def test_shell_only_success_requires_a_direct_command(self):
        for script in ("! grep x missing", "if false; then check; fi", "bash -c 'false'", "env sh -c true",
                       "command eval false", "check | head", "check && true", "check\ntrue", "!(check)"):
            self.assertFalse(results.direct_command(script), script)
        self.assertTrue(results.direct_command("python ../../script/n.py --quick bun run check:generated"))

    def test_negated_failure_cannot_authorize_another_profile(self):
        with DirectedFixture(conflict=False) as f:
            f.write_profile(failures=[CASE_IDENTITIES[0]])
            f.retain_settings()
            command = "grep witness missing.input"
            exits = []

            def record_check():
                if len(f.native.calls) in (1, 3):
                    script = ("! " if exits else "") + command
                    child = subprocess.run(["/bin/sh", "-c", script], cwd=f.repository.path,
                                           capture_output=True, text=True)
                    exits.append(child.returncode)
                    session = f.native.calls[-1]["sessionID"]
                    f.native.history[session][-2]["content"].insert(0, dict(
                        type="tool", id="check", name="shell", state=dict(
                            status="completed", input=dict(command=script), metadata=dict(exit=child.returncode),
                            output=child.stderr)))

            f.native.after_post = record_check
            f.native.steps.extend([implement, readiness, implement, readiness, implement])
            with patch.object(controller, "execute_recipe", wraps=controller.execute_recipe) as launches:
                code, held, _ = run_cli(["run", "--target", f.endpoint[:10], "--destination", "check-retry",
                                         "--yes"], cwd=f.repository.path)
            self.assertEqual(exits, [2, 0])
            self.assertEqual(launches.call_count, 1)
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS"))
            self.assertEqual(len(f.native.calls), 3)
            self.assertEqual(f.repository.ref_value("refs/heads/check-retry"), f.f0)
