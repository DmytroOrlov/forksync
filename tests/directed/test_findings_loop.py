import unittest

from tests.support.directed_fixture import DirectedFixture, implement, review


FINDING = dict(id="F1", requirement="Preserve fork behavior", owner="feature.txt",
               evidence="fixture line 1\nExact whitespace:  two spaces.", required_outcome="Repair the behavior.",
               decisive_verification="Read the repaired result and compare required behavior.", blocking=True)


class FindingsLoopTests(unittest.TestCase):
    def test_initial_skip_does_not_skip_repair_and_only_independent_closure_counts(self):
        for close in (False, True):
            with self.subTest(close=close), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                rejected = []

                def findings(state):
                    rejected.append(state["final_candidate"]["commit"])
                    return review(state, verdict="findings", findings=[FINDING])

                def repair(state):
                    self.assertEqual(fixture.destination(), fixture.f0)
                    self.assertEqual(len(state["open_findings"]), 1)
                    supplied = state["open_findings"][0]
                    self.assertEqual({key: supplied[key] for key in FINDING.keys() - {"id"}},
                                     {key: FINDING[key] for key in FINDING.keys() - {"id"}})
                    self.assertTrue(supplied["id"].endswith(":F1"))
                    self.assertEqual(fixture.batch()["details"]["findings"][supplied["id"]]["payload"], FINDING)
                    return implement(state, changes={"feature.txt": b"corrected\n"})

                def final(state):
                    self.assertEqual(fixture.destination(), fixture.f0)
                    self.assertNotEqual(state["final_candidate"]["commit"], rejected[0])
                    self.assertEqual(state["review_purpose"], "final_followup")
                    finding_id = state["open_findings"][0]["id"]
                    self.assertEqual(fixture.batch()["details"]["findings"][finding_id]["status"], "addressed")
                    return review(state, resolved_finding_ids=[finding_id] if close else [])

                fixture.native.steps.extend((findings, repair, final))
                exit_code, result = fixture.command("run")
                self.assertEqual(exit_code, 0 if close else 3, result)
                self.assertEqual(fixture.destination() == fixture.f0, not close)
                self.assertEqual(result["open_findings"], 0 if close else 1)
                self.assertEqual(result["consumption"]["validation_runs"], 2)
                self.assertEqual([turn["role"] for turn in fixture.batch()["details"]["turns"]],
                                 ["accept", "implement", "accept"])
                self.assertTrue(fixture.repository.object_exists(rejected[0]))
                self.assertGreaterEqual(len(list((fixture.repository.path / ".git/forksync-directed/receipts"
                                                   / result["batch_id"]).glob("*.zip"))), 2)

    def test_plan_only_with_attributable_change_saves_a_checkpoint_but_holds(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(lambda state: ("I will fix this.", {"feature.txt": b"saved progress\n"}))
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_RESULT_INCOMPLETE")
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(fixture.repository.text("show", result["current_checkpoint"]["commit"] + ":feature.txt"),
                             "saved progress")
            self.assertEqual(len(fixture.batch()["details"]["checkpoints"]), 2)
            self.assertEqual(result["consumption"]["validation_runs"], 0)

    def test_no_progress_continue_and_duplicate_envelope_hold(self):
        for duplicate in (False, True):
            with self.subTest(duplicate=duplicate), DirectedFixture() as fixture:
                self.assertEqual(fixture.command("init")[0], 1)

                def response(state):
                    if not duplicate:
                        return implement(state, status="continue")
                    from forksync.directed.state import canonical
                    envelope = "\x60\x60\x60json\n" + canonical(implement(state)[0]) + "\n\x60\x60\x60"
                    return envelope + "\n" + envelope

                fixture.native.steps.append(response)
                code, result = fixture.command("run")
                self.assertEqual(code, 3, result)
                self.assertEqual(fixture.destination(), fixture.f0)
                self.assertEqual(result["blocker"]["code"],
                                 "DIRECTED_RESULT_INCOMPLETE" if duplicate else "DIRECTED_NO_PROGRESS")

    def test_previous_accept_messages_do_not_satisfy_a_new_prompt(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["runtime"]["limits"].update(wait_seconds=5, request_seconds=0.5)
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([
                lambda state: review(state, verdict="findings", findings=[FINDING]),
                lambda state: implement(state, changes={"feature.txt": b"corrected\n"}),
                review,
            ])

            def suppress_current_review():
                if len(fixture.native.calls) == 3:
                    session = fixture.native.calls[-1]["sessionID"]
                    self.assertEqual(session, fixture.native.calls[0]["sessionID"])
                    del fixture.native.history[session][-3:]

            fixture.native.after_post = suppress_current_review
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_TURN_UNRESOLVED")
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(len(fixture.native.calls), 3)
