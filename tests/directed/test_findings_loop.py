import json
import unittest

from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


FINDING = dict(id="F1", requirement="Preserve fork behavior", owner="feature.txt",
               evidence="fixture line 1\nExact whitespace:  two spaces.", required_outcome="Repair the behavior.",
               decisive_verification="Read the repaired result and compare required behavior.", blocking=True)


class FindingsLoopTests(unittest.TestCase):
    def test_two_reviews_typo_then_short_refs_survive_lost_ack_and_final_recheck(self):
        from forksync.directed.state import read_evidence

        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["limits"]["max_model_turns"] = 12
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)

            def raise_findings(state):
                count = 3 if state["open_findings"] else 8
                return review(state, verdict="findings", findings=[
                    dict(FINDING, id=f"F{i}", evidence=f"Review with {count} findings, item {i}")
                    for i in range(1, count + 1)])

            def repair(state):
                return implement(state, changes={"feature.txt": b"first repair\n"},
                                 addressed=[item["ref"] for item in state["open_findings"]])

            def typo(state):
                items = state["open_findings"]
                self.assertEqual(len(items), 11)
                self.assertEqual(sum(x["id"].endswith(":F2") for x in items), 2)
                ids = [item["id"] for item in items]
                index = next(i for i, item in enumerate(items) if item["id"].endswith(":F2")
                             and "8 findings" in item["evidence"])
                ids[index] = ids[index][:16] + "bd" + ids[index][16:]
                return implement(state, changes={"feature.txt": b"second repair\n"}, addressed=ids)

            def correct(state):
                self.assertEqual(fixture.repository.text("show", "HEAD:feature.txt"), "second repair")
                prompt = fixture.native.calls[-1]["text"]
                self.assertIn("findings_addressed: unknown references", prompt)
                self.assertIn("Never guess", prompt)
                for item in state["open_findings"]:
                    self.assertIn(item["id"], prompt)
                    self.assertIn(item["evidence"], prompt)
                return dict(status="ready_for_acceptance",
                            findings_addressed=[item["ref"] for item in state["open_findings"]])

            def verify(state):
                self.assertEqual(len(state["open_findings"]), 11)
                return review(state, resolved_finding_ids=[item["ref"] for item in state["open_findings"]])

            def lose_correction_ack():
                if len(fixture.native.calls) == 4:
                    fixture.native.ack_loss = "admitted"

            fixture.native.after_post = lose_correction_ack
            fixture.native.steps.extend([raise_findings, repair, raise_findings, typo, correct, verify, verify])
            code, interrupted = fixture.command("run")
            prior = fixture.batch()["details"]
            self.assertEqual(prior["turns"][-1]["rejection"]["classification"], "communication")
            self.assertIsNone(prior["turns"][-1]["result"])
            self.assertEqual(sum(f["status"] == "addressed" for f in prior["findings"].values()), 8)
            self.assertEqual(len(prior["findings"]), 11)
            self.assertEqual(interrupted["consumption"]["validation_runs"], 0)
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(code, 3, interrupted)
            self.assertEqual(interrupted["pending_effect"]["kind"], "prompt")
            submitted = fixture.native.calls[-1]["id"]
            code, done = fixture.command("resume")
            self.assertEqual(code, 0, done)
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(done["open_findings"], 0)
            self.assertEqual(len(fixture.native.calls), 7)
            details = fixture.batch()["details"]
            self.assertEqual(details["turns"][4]["prompt_message_id"], submitted)
            self.assertEqual(details["turns"][3], prior["turns"][3])
            self.assertTrue(all(f["closed_by_accept_turn_id"] == details["turns"][-1]["turn_id"]
                                for f in details["findings"].values()))
            for turn in details["turns"][4:]:
                prompt = read_evidence(turn["prompt"]).decode()
                self.assertIn("IMPLEMENT report clarification" if turn["role"] == "implement"
                              else "owner, evidence, required_outcome, decisive_verification and boolean blocking", prompt)
                self.assertEqual(prompt.count("Current short IDs"), 1)
                refs = turn["manifest"]["finding_refs"]
                self.assertEqual(set(refs.values()), set(prior["findings"]))
                field = "findings_addressed" if turn["role"] == "implement" else "resolved_finding_ids"
                self.assertEqual(set(turn["result"][field]), set(prior["findings"]))
                for ref in refs:
                    self.assertIn(f'"{ref}"', read_evidence(turn["report"]).decode())
                    self.assertIn(f'"{ref}"', read_evidence(turn["prompt"]).decode())

    def test_finding_refs_are_exact_unique_and_invocation_scoped(self):
        from forksync.directed.results import IMPLEMENT, parse_result
        from forksync.directed.state import canonical, identity
        from forksync.outcomes import Hold

        keys = ["a" * 32 + ":F2", "b" * 32 + ":F2"]
        refs = {"T5.1": keys[0], "T5.2": keys[1]}
        manifest = {"finding_refs": refs}
        invocation = dict(role="implement", manifest=manifest, manifest_sha256=identity(manifest))

        def parse(ids, dispatch=invocation):
            payload = dict(IMPLEMENT, status="ready_for_acceptance", findings_addressed=ids)
            return parse_result("```json\n" + canonical(payload) + "\n```", dispatch, set(keys))

        for ids in (["F2", "T5.2"], ["T5.1"], ["T4.1", "T5.2"], ["T5.1", "T5.2", keys[1]],
                    ["T5.1", "T5.1"], ["T5.1", "T5.3"]):
            with self.subTest(ids=ids), self.assertRaises(Hold):
                parse(ids)
        self.assertEqual(parse(["T5.1", keys[1]])["findings_addressed"], keys)
        old = dict(role="implement", manifest={})
        self.assertEqual(parse(keys, old)["findings_addressed"], keys)
        with self.assertRaises(Hold):
            parse(list(refs), old)
        refs["T5.1"], refs["T5.2"] = refs["T5.2"], refs["T5.1"]
        with self.assertRaises(Hold):
            parse(list(refs))
        refs["T5.1"] = refs["T5.2"]
        with self.assertRaises(Hold):
            parse(list(refs), dict(invocation, manifest_sha256=identity(manifest)))

    def test_proposal_contract_in_both_prompts_and_checkpoint_recovery(self):
        from pathlib import Path
        from forksync.directed.state import read_evidence

        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)

            def malformed(state):
                result, changes = implement(state, changes={"feature.txt": b"resolved\n"})
                return dict(result, knowledge_proposals={"lessons": "Unexpected key"}), changes

            fixture.native.steps.append(malformed)
            code, held = fixture.command("run")
            self.assertEqual(code, 3)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_RESULT_INCOMPLETE")
            self.assertIn("knowledge_proposals", held["blocker"]["message"])
            self.assertIsNone(held["pending_effect"])
            self.assertEqual(held["consumption"]["validation_runs"], 0)
            self.assertEqual(fixture.destination(), fixture.f0)
            prior = fixture.batch()["details"]["turns"][0]
            self.assertEqual(prior["status"], "incomplete")

            def repair(state):
                self.assertEqual(state["current_checkpoint"], held["current_checkpoint"]["commit"])
                pins = json.loads(Path(state["git_evidence"]).read_text().splitlines()[0])
                self.assertEqual(pins["C"], state["current_checkpoint"])
                self.assertNotEqual(pins["C"], prior["manifest"]["checkpoint"]["commit"])
                self.assertEqual(Path(state["previous_implementation"]).read_bytes(), read_evidence(prior["report"]))
                result, changes = implement(state)
                return dict(result, knowledge_proposals={"keepers": "Retain the behavior"}), changes

            fixture.native.steps.extend([repair, readiness, review])
            code, done = fixture.command("resume")
            self.assertEqual(code, 0, done)
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            details = fixture.batch()["details"]
            self.assertEqual(details["turns"][0], prior)
            self.assertEqual([t["role"] for t in details["turns"]], ["implement", "implement", "accept", "accept"])
            self.assertEqual(len({call["id"] for call in fixture.native.calls}), 4)
            self.assertEqual(details["pending_knowledge"], [
                {"turn_id": details["turns"][1]["turn_id"], "proposals": {"keepers": "Retain the behavior"}}
            ])
            for turn in details["turns"][1:]:
                prompt = read_evidence(turn["prompt"]).decode()
                for phrase in ('"knowledge_proposals": {}', '"keepers"', '"seams"', "non-empty string"):
                    self.assertIn(phrase, prompt)

    def test_unknown_finding_envelope_retains_checkpoint_and_resumes_after_local_push(self):
        """An invalid terminal result is a HOLD, not a lost migration or a waiver."""
        from pathlib import Path
        from forksync.directed.state import read_evidence

        with DirectedFixture() as fixture:
            remote = fixture.root / "review.git"
            fixture.repository.git("init", "--bare", str(remote))
            fixture.repository.git("remote", "add", "origin", str(remote))
            self.assertEqual(fixture.command("init")[0], 1)

            def malformed(state):
                self.assertEqual(state["open_findings"], [])
                result, changes = implement(state, changes={"feature.txt": b"saved fork repair\n"})
                return dict(result, findings_addressed=["self-reported repair"]), changes

            fixture.native.steps.append(malformed)
            code, held = fixture.command("run")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_RESULT_INCOMPLETE")
            self.assertIn('findings_addressed: unknown references ["self-reported repair"]', held["blocker"]["message"])
            self.assertIsNone(held["pending_effect"])
            self.assertEqual(held["consumption"]["validation_runs"], 0)
            self.assertEqual(fixture.destination(), fixture.f0)
            checkpoint = held["current_checkpoint"]["commit"]
            self.assertEqual(fixture.repository.text("show", checkpoint + ":feature.txt"), "saved fork repair")
            prior = fixture.batch()["details"]["turns"][0]
            self.assertEqual(prior["status"], "incomplete")

            # The operator preserves the held work on a local remote, which
            # modifies tracking refs/config but does not amend the checkpoint.
            work = held["work_branch"]
            fixture.repository.git("push", "--set-upstream", "origin", work)
            self.assertEqual(fixture.repository.text("rev-parse", "HEAD"), checkpoint)

            def repair_envelope(state):
                self.assertEqual(state["current_checkpoint"], checkpoint)
                self.assertEqual(state["open_findings"], [])
                self.assertEqual(Path(state["previous_implementation"]).read_bytes(), read_evidence(prior["report"]))
                self.assertEqual(fixture.repository.text("show", "HEAD:feature.txt"), "saved fork repair")
                # Correct only the result. No second implementation edit.
                return implement(state)

            fixture.native.steps.extend([repair_envelope, readiness, review])
            code, done = fixture.command("resume")
            self.assertEqual(code, 0, done)
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertNotEqual(fixture.destination(), fixture.f0)
            details = fixture.batch()["details"]
            self.assertEqual(details["turns"][0], prior)
            self.assertEqual([t["role"] for t in details["turns"]], ["implement", "implement", "accept", "accept"])
            self.assertEqual(len({call["id"] for call in fixture.native.calls}), 4)
            self.assertEqual(fixture.repository.text("show", fixture.destination() + ":feature.txt"), "saved fork repair")

    def test_reject_bad_proposals_in_either_role_without_relaxing_result_checks(self):
        from forksync.directed.results import IMPLEMENT, ACCEPT, parse_result
        from forksync.directed.state import canonical
        from forksync.outcomes import Hold

        candidate = {"commit": "a" * 40, "tree": "b" * 40}
        for role, result in (
            ("implement", dict(IMPLEMENT, status="ready_for_acceptance")),
            ("accept", review({"final_candidate": candidate, "review_purpose": "final"})),
        ):
            invocation = dict(role=role, candidate=candidate, purpose="final", result_schema_version=result["schema_version"])

            def parse(proposals):
                text = "\x60\x60\x60json\n" + canonical(dict(result, knowledge_proposals=proposals)) + "\n\x60\x60\x60"
                return parse_result(text, invocation, set())

            for proposals in (None, [], "text", {"contract": "override"}, {"keepers": []},
                              {"seams": {}}, {"keepers": " "}, {"seams": "a\0b"}):
                with self.subTest(role=role, proposals=proposals), self.assertRaises(Hold) as error:
                    parse(proposals)
                self.assertEqual(error.exception.code, "DIRECTED_RESULT_INCOMPLETE")
                self.assertIn("knowledge_proposals", error.exception.message)
            for proposals in ({}, {"seams": "new owner"}, {"keepers": "a", "seams": "b"}):
                self.assertEqual(parse(proposals)["knowledge_proposals"], proposals)

    def test_initial_skip_does_not_skip_repair_and_only_independent_closure_counts(self):
        for close in (False, True):
            with self.subTest(close=close), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                rejected = []

                def findings(state):
                    self.assertEqual(state["review_purpose"], "readiness")
                    self.assertIsNone(state["latest_validation"])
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

                fixture.native.steps.extend((findings, repair, readiness, final))
                exit_code, result = fixture.command("run")
                self.assertEqual(exit_code, 0 if close else 3, result)
                self.assertEqual(fixture.destination() == fixture.f0, not close)
                self.assertEqual(result["open_findings"], 0 if close else 1)
                self.assertEqual(result["consumption"]["validation_runs"], 1)
                self.assertEqual([turn["role"] for turn in fixture.batch()["details"]["turns"]],
                                 ["accept", "implement", "accept", "accept"])
                self.assertTrue(fixture.repository.object_exists(rejected[0]))
                self.assertEqual(len(list((fixture.repository.path / ".git/forksync-directed/receipts"
                                          / result["batch_id"]).glob("*.zip"))), 1)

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
                readiness, review,
            ])

            def suppress_current_review():
                if len(fixture.native.calls) == 4:
                    session = fixture.native.calls[-1]["sessionID"]
                    self.assertEqual(session, fixture.native.calls[0]["sessionID"])
                    del fixture.native.history[session][-3:]

            fixture.native.after_post = suppress_current_review
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_TURN_UNRESOLVED")
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(len(fixture.native.calls), 4)
