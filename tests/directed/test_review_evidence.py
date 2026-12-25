import json
from pathlib import Path
import unittest
from unittest.mock import patch

from forksync.directed import config
from forksync.directed.state import read_evidence
from tests.directed.test_findings_loop import FINDING
from tests.directed.test_readiness import observe
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


RUNTIME = dict(FINDING, id="stall", owner="client/http/native.rs", runtime=True,
               requirement="Refuse an incomplete managed body",
               evidence="After headers, a stall causes a second send",
               required_outcome="One refusal without retry",
               decisive_verification="Contrast pre-header recovery with a post-header stall")


def resolution(basis, explanation):
    return dict(basis=basis, explanation=explanation)


BEFORE = "Before headers recovered after two requests."
AFTER = "After headers refused once, next response unused."
CONTROLS = BEFORE + " " + AFTER
PROBE = [{"command": "probe"}]
PINNED = dict(RUNTIME, observations=[BEFORE, AFTER], operations=PROBE)
# The disposable project's deterministic log format belongs only to its tests.
PROFILE_LINES = [f"(pass) {effect} [0.01ms]" for effect in (BEFORE, AFTER)]


def answer(state, basis, explanation):
    item, = state["open_findings"]
    return review(state, resolved_finding_ids=[item["ref"]], resolutions={
        item["ref"]: resolution(basis, explanation)})


def repair_feature(state):
    return implement(state, changes={"feature.txt": b"repaired"})


def supply_controls(state, *lines, changes=None, operations=PROBE):
    result, changes = implement(state, changes=changes)
    item, = state["open_findings"]
    return dict(result, observations={item["ref"]: list(lines)}, operations={item["ref"]: operations}), changes


class ReviewEvidenceTests(unittest.TestCase):
    def test_runtime_evidence_at_readiness_and_final_review(self):
        # The first five are the original v6 reports. Also try an accurate
        # build quotation and the same successful probe with the current contract.
        for case, command, output, status, explanation, accepted, runs in (
            ("absent", None, None, None, CONTROLS, False, 0),
            ("failed", "probe", CONTROLS, 1, CONTROLS, False, 0),
            ("compile", "compile", "Build complete", 0, "Build completed successfully.", False, 0),
            ("controls", "probe", CONTROLS, 0, CONTROLS, False, 0),
            ("scheduled", None, None, None, "The unit lane will cover the incomplete body.", False, 1),
            ("quoted build", "compile", "Build complete", 0, "Build completed successfully.", False, 0),
            ("cited", "probe", CONTROLS, 0, "Both controls reached their respective barriers.", True, 1),
        ):
            with self.subTest(case=case), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)

                def check():
                    if command and len(f.native.calls) == 3:
                        observe(f, "shell", {"command": command}, output, exit=status)

                def assess(state):
                    item, = state["open_findings"]
                    self.assertEqual(item["decisive_verification"], RUNTIME["decisive_verification"])
                    ref = item["ref"]
                    answers = {}
                    if state["review_purpose"] == "readiness":
                        basis = "scheduled" if case == "scheduled" else "current"
                        if case == "quoted build":
                            basis = {"current": [output]}
                        answers[ref] = resolution(basis, explanation)
                    elif case == "scheduled":
                        answers[ref] = resolution("validation", "The unit lane passed.")
                    return review(state, resolved_finding_ids=[ref], resolutions=answers)

                def repair(state):
                    if case == "cited":
                        return supply_controls(state, CONTROLS, changes={"feature.txt": b"repaired"})
                    return repair_feature(state)

                f.native.after_post = check
                f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[RUNTIME]),
                                       repair, assess, assess])
                code, result = f.command("run")
                self.assertEqual(code, 0 if accepted else 3, result.get("blocker"))
                self.assertEqual(result["consumption"]["validation_runs"], runs)
                self.assertEqual(f.destination(), result["last_validation"]["candidate_commit"] if accepted else f.f0)
                self.assertEqual(len(f.native.calls), 4 if runs else 3)
                if not accepted:
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_VETO_OPEN")
                    self.assertEqual(result["open_findings"], 1)
                else:
                    self.assertNotEqual(f.destination(), f.f0)

    def test_pinned_controls_cannot_be_replaced_by_a_real_build_or_a_partial_result(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def tools():
                if len(f.native.calls) == 3:
                    observe(f, "shell", {"command": "compile"}, "Build complete", exit=0)
                if len(f.native.calls) == 4:
                    observe(f, "shell", {"command": "probe"}, BEFORE, exit=0)

            f.native.after_post = tools
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[PINNED]), repair_feature,
                                   lambda s: answer(s, "current", CONTROLS),
                                   lambda s: answer(s, "current", CONTROLS)])
            for command in ("run", "resume"):
                code, held = f.command(command)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                self.assertIn("direct check", held["blocker"]["message"])
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertEqual(f.destination(), f.f0)
            self.assertEqual(f.command("resume")[1]["blocker"]["code"], "DIRECTED_CORRECTION_EXHAUSTED")

    def test_implementation_cannot_replace_the_original_controls_even_after_an_edit(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def replace(state):
                result, edits = repair_feature(state)
                pinned = next(item for item in state["open_findings"] if item.get("observations"))
                return dict(result, observations={pinned["ref"]: ["Build complete"]}), edits

            f.native.steps.extend([lambda s: review(s, verdict="findings",
                                                   findings=[PINNED, dict(RUNTIME, id="other")]), replace])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_RESULT_INCOMPLETE"))
            self.assertIn("without original observations", held["blocker"]["message"])
            self.assertEqual(held["consumption"]["validation_runs"], 0)
            self.assertEqual(f.repository.text("show", "HEAD:feature.txt"), "repaired")
            self.assertEqual(f.destination(), f.f0)
            details = f.batch()["details"]
            original = next(row for row in details["findings"].values() if row["payload"]["id"] == RUNTIME["id"])
            self.assertEqual(original["payload"], PINNED)
            self.assertIsNone(details["turns"][-1]["result"])

    def test_only_the_command_with_the_cited_output_can_supply_its_status_and_source(self):
        for first, second in ((dict(exit=1), dict(exit=0, child_exit_code=1)),
                              (dict(exit=0, interrupted=True), dict(exit=0, cwd="/"))):
            with self.subTest(first=first), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)

                def tools():
                    if len(f.native.calls) in (3, 4):
                        observe(f, "shell", {"command": "probe"}, CONTROLS,
                                **(first if len(f.native.calls) == 3 else second))
                        observe(f, "shell", {"command": "something-else"}, "Successful", exit=0)

                def claim(state):
                    return answer(state, "current", "The server reached both barriers.")

                f.native.after_post = tools
                f.native.steps.extend([lambda s: review(s, verdict="findings",
                                                        findings=[dict(RUNTIME, observations=[CONTROLS], operations=PROBE)]),
                                       repair_feature, claim, claim])
                for command in ("run", "resume"):
                    code, held = f.command(command)
                    self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                    self.assertIn("direct check", held["blocker"]["message"])
                    self.assertEqual(held["consumption"]["validation_runs"], 0)
                    self.assertEqual(f.destination(), f.f0)

    def test_scheduled_profile_needs_the_actual_cited_command_and_both_pinned_results(self):
        for available, isolated in ((1, True), (1, False), (2, False)):
            with self.subTest(available=available, isolated=isolated), DirectedFixture(conflict=False, skip=True) as f:
                f.write_profile(identities=[dict(file="probe", name=line) for line in (BEFORE, AFTER)[:available]])
                self.assertEqual(f.command("init")[0], 1)
                # The correction runs only the second control. Without a narrower
                # declaration v8 requires the probe to report both results.
                probe = {"command": "probe", "controls": [2]} if isolated else PROBE[0]
                finding = dict(RUNTIME, observations=PROFILE_LINES, operations=[{"lane": "unit"}, probe])

                def final(state):
                    item, = state["open_findings"]
                    self.assertEqual(item["observations"], PROFILE_LINES)
                    self.assertIn("lane", state["resolution_bases"][item["ref"]]["sources"])
                    return answer(state, "lane:unit", CONTROLS)

                f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[finding]), repair_feature,
                                       lambda s: answer(s, "scheduled", "Unit is due to exercise both barriers."),
                                       final])
                code, result = f.command("run")
                self.assertEqual(result["consumption"]["validation_runs"], 1)
                if available == 2:
                    self.assertEqual(code, 0, result.get("blocker"))
                    self.assertEqual(f.destination(), result["last_validation"]["candidate_commit"])
                else:
                    self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                    self.assertEqual(f.destination(), f.f0)
                    # Obtain the missing control during independent correction.
                    f.native.after_post = lambda: observe(f, "shell", {"command": "probe"}, PROFILE_LINES[1], exit=0)
                    f.native.steps.append(lambda s: answer(s, ["lane:unit", "current"], CONTROLS))
                    code, done = f.command("resume")
                    self.assertEqual(result["last_validation"], done["last_validation"])
                    self.assertEqual(done["consumption"]["validation_runs"], 1)
                    if isolated:
                        self.assertEqual(code, 0, done.get("blocker"))
                        self.assertEqual(f.destination(), result["last_validation"]["candidate_commit"])
                    else:
                        self.assertEqual((code, done["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                        self.assertIn("omitted a required control", done["blocker"]["message"])
                        self.assertEqual(f.destination(), f.f0)

    def test_matching_log_cannot_supply_a_different_or_unsuccessful_lane(self):
        for command in (dict(id="other"), dict(test_ok=False), dict(truncated=True)):
            with self.subTest(command=command), DirectedFixture(conflict=False, skip=True) as f:
                f.write_profile(identities=[dict(file="probe", name=line) for line in (BEFORE, AFTER)],
                                command_patch=command)
                self.assertEqual(f.command("init")[0], 1)
                finding = dict(RUNTIME, observations=PROFILE_LINES, operations=[{"lane": "unit"}, *PROBE])
                f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[finding]), repair_feature,
                                       lambda s: answer(s, "scheduled", "Unit is due to exercise both barriers."),
                                       lambda s: answer(s, "lane:unit", CONTROLS)])
                code, held = f.command("run")
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                reason = "incomplete validation observation" if "truncated" in command else "no successful validation command"
                self.assertIn(reason, held["blocker"]["message"])
                self.assertEqual(held["last_validation"]["exit_code"], 0)
                self.assertEqual(held["consumption"]["validation_runs"], 1)
                self.assertEqual(f.destination(), f.f0)

    def test_readiness_evidence_request_does_not_exclude_a_later_qualifying_lane(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.write_profile(identities=[dict(file="probe", name=line) for line in (BEFORE, AFTER)])
            self.assertEqual(f.command("init")[0], 1)

            def tools():
                if len(f.native.calls) == 2:
                    observe(f, "read", {"path": "probe"}, "Found both project assertions")

            f.native.after_post = tools
            f.native.steps.extend([
                lambda s: review(s, verdict="findings", findings=[RUNTIME], missing_evidence=[RUNTIME["id"]]),
                lambda s: supply_controls(s, *PROFILE_LINES, operations=[{"lane": "unit"}]),
                lambda s: answer(s, "scheduled", "Unit is due to exercise both barriers."),
                lambda s: answer(s, "lane:unit", CONTROLS)])
            code, done = f.command("run")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(f.destination(), done["last_validation"]["candidate_commit"])

    def test_repair_after_validation_invalidates_both_the_witness_and_the_profile(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            first = []

            def check():
                if len(f.native.calls) in (2, 3, 7):
                    observe(f, "shell", {"command": "probe"}, BEFORE + "\n" + AFTER, exit=0)
                if len(f.native.calls) == 6:
                    f.native.ack_loss = "admitted"

            def qualify(state):
                by_owner = {item["owner"]: item["ref"] for item in state["open_findings"]}
                refs = {by_owner[RUNTIME["owner"]]: resolution("current", CONTROLS)}
                if "feature.txt" in by_owner:
                    refs[by_owner["feature.txt"]] = resolution("candidate", "The requested edit is in feature.txt")
                self.assertFalse(state["witnesses"])  # Includes no editing-turn check.
                self.assertIsNone(state["latest_validation"])
                return review(state, resolved_finding_ids=list(refs), resolutions=refs)

            def reopen(state):
                first.append(state["latest_validation"]["candidate_commit"])
                return review(state, verdict="findings", findings=[FINDING])

            def stale(state):
                self.assertFalse(state["witnesses"])
                result = qualify(state)
                for item in result["resolutions"].values():
                    if item["basis"] == "current":
                        item["basis"] = "W3.1"
                return result

            f.native.after_post = check
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[PINNED]),
                                   repair_feature, qualify, reopen,
                                   lambda s: implement(s, changes={"feature.txt": b"second repair"}),
                                   stale, qualify, lambda s: review(
                                       s, resolved_finding_ids=[item["ref"] for item in s["open_findings"]])])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual(held["consumption"]["validation_runs"], 1)
            self.assertEqual(f.destination(), f.f0)
            code, interrupted = f.command("resume")
            self.assertEqual((code, interrupted["blocker"]["code"]), (3, "FIXTURE_LOST_ACK"))
            self.assertEqual(interrupted["pending_effect"]["kind"], "prompt")
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 2)
            self.assertEqual(len(f.native.calls), 8)
            self.assertNotEqual(first[0], f.destination())
            self.assertEqual(f.destination(), done["last_validation"]["candidate_commit"])
            turns = f.batch()["details"]["turns"]
            self.assertIsNone(turns[5]["result"])
            self.assertEqual(turns[6]["decision"]["focused_sha256"], turns[6]["focused_commands"]["sha256"])
            self.assertEqual(list(turns[6]["decision"]["command_indices"].values()), [[0, 0]])

    def test_grouped_proposals_and_fresh_clone(self):
        with DirectedFixture(conflict=False) as f:
            self.assertEqual(f.command("init")[0], 1)
            lesson = "Native reads now live in client/http/native.rs"
            passage = "### Sender\n| native | `client/http/native.rs` |\n"

            def adapt(state):
                paths = state["knowledge_paths"]
                self.assertEqual(paths["seams"], "docs/seams.md")
                result, changes = implement(state, status="continue", changes={
                    paths["seams"]: passage.encode(), "client/http/native.rs": b"fn send() {}\n"})
                return dict(result, remaining_obligations=["Check retry policy"],
                            knowledge_proposals=dict(seams=lesson, keepers="Keep the fixture")), changes

            def finish(state):
                return dict(implement(state)[0], knowledge_proposals=dict(seams=lesson, keepers="Remove the fixture"))

            def assess(state):
                proposals = json.loads(Path(state["proposals"]).read_text())
                self.assertEqual(len(proposals), 3)
                self.assertEqual(Path(state["authority"]["fork-seams.md"]).read_text(), "# Fixture seams\n")
                self.assertEqual(f.repository.text("show", state["final_candidate"]["commit"] + ":docs/seams.md"),
                                 passage.strip())
                choices = {lesson: resolution("applied", "Sender table matches the new native send function"),
                           "Keep the fixture": resolution("covered", "Fixture keepers heading already present"),
                           "Remove the fixture": resolution("rejected", "Would remove a required control")}
                self.assertEqual([len(p["origins"]) for p in proposals.values() if p["text"] == lesson], [2])
                return review(state, resolutions={k: choices[p["text"]] for k, p in proposals.items()})

            def late(state):
                self.assertFalse(state["resolution_bases"])
                return review(state, knowledge_proposals={"keepers": "Optional diagram"},
                              resolutions={"keepers": resolution("deferred", "Optional until another sender appears")})

            f.native.steps.extend([adapt, finish, assess, late])
            code, result = f.command("run")
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.native.calls), 4)
            clone = f.root / "fresh"
            f.repository.git("clone", "--no-local", "-b", "destination", str(f.repository.path), str(clone))
            self.assertFalse((clone / ".git/forksync-directed").exists())
            self.assertEqual((clone / "docs/seams.md").read_text(), passage)
            self.assertTrue((clone / "client/http/native.rs").exists())
            self.assertEqual((clone / "docs/keepers.md").read_text(), "# Fixture keepers\n")

    def test_runtime_question_survives_repair_and_evidence_only_followup(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def tools():
                if len(f.native.calls) == 2:
                    observe(f, "shell", {"command": "cargo check"}, "Compiled successfully", exit=0)
                if len(f.native.calls) == 4:
                    observe(f, "shell", {"command": "probe --barriers"}, "before: recovered, after: refused sends=1", exit=0)

            def missing(state):
                item, = state["open_findings"]
                self.assertEqual(item["decisive_verification"], RUNTIME["decisive_verification"])
                self.assertTrue(item["addressed_by_turn_id"])
                self.assertNotEqual(item["origin_candidate"], state["final_candidate"])
                self.assertEqual(state["resolution_bases"][item["ref"]]["observations"], [])
                return review(state, verdict="findings", missing_evidence=[item["ref"]],
                              validation_assessment="Compilation cannot observe request count")

            def close(state):
                item, = state["open_findings"]
                self.assertIn(item["id"], state["review_followup"]["findings"])
                witness = state["witnesses"]["W4.1"]
                self.assertIn(witness["turn_id"], state["review_followup"]["evidence"])
                return review(state, resolved_finding_ids=[item["ref"]], resolutions={
                    item["ref"]: resolution("W4.1",
                                             "Barrier disconnect exercises the same body error as stall. "
                                             "One refusal after headers, recovery before headers.")})

            def final(state):
                self.assertFalse(state["resolution_bases"])
                return review(state, resolved_finding_ids=[state["open_findings"][0]["id"]])

            f.native.after_post = tools
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[RUNTIME]),
                                   lambda s: implement(s, changes={"client/http/native.rs": b"repair"}),
                                   missing, lambda s: supply_controls(s, "before: recovered, after: refused sends=1",
                                                                      operations=[{"command": "probe --barriers"}]),
                                   close, final])
            code, result = f.command("run")
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.batch()["details"]["findings"]), 1)

    def test_late_required_lesson_reshapes_and_revalidates_after_restart(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            lesson = "Document the admitted sender"

            def discovery(state):
                return review(state, verdict="findings", knowledge_proposals={"keepers": lesson},
                              findings=[dict(FINDING, owner="docs/keepers.md", required_outcome=lesson)])

            def repair(state):
                self.assertEqual(json.loads(Path(state["proposals"]).read_text())["K1"]["text"], lesson)
                return implement(state, changes={"docs/keepers.md": b"# Fixture keepers\nUse the admitted sender.\n"})

            def approve(state):
                ref = state["open_findings"][0]["ref"]
                return review(state, resolved_finding_ids=[ref], resolutions={
                    "K1": resolution("applied", "Keepers now describes the required admission."),
                    ref: resolution("candidate", "The new passage retains the guard and old obligations.")})

            f.native.steps.extend([readiness, discovery, repair, lambda s: review(
                s, resolved_finding_ids=[s["open_findings"][0]["ref"]], resolutions={})])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual(f.destination(), f.f0)
            prior = f.batch()["details"]["turns"]
            self.assertIsNone(held.get("last_validation"))
            f.native.steps.extend([approve, lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]])])
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 2)
            self.assertNotEqual(prior[1]["candidate"]["commit"], f.destination())
            self.assertEqual(f.batch()["details"]["turns"][:4], prior)
            self.assertEqual(done["last_validation"]["candidate_commit"], f.destination())

    def test_stale_masked_and_source_only_answers_cannot_close_runtime_question(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def observe_checks():
                if len(f.native.calls) == 1:
                    observe(f, "shell", {"command": "probe"}, "Earlier observation", exit=0)
                if len(f.native.calls) == 2:
                    observe(f, "shell", {"command": "probe | tail"}, "Child failed", exit=0, child_exit_code=1)

            def insufficient(state):
                self.assertFalse(state["witnesses"])
                ref = state["open_findings"][0]["ref"]
                return review(state, resolved_finding_ids=[ref], resolutions={
                    ref: resolution("candidate", "Inspected the source and successful compilation")})

            f.native.after_post = observe_checks
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[RUNTIME]),
                                   lambda s: implement(s, changes={"feature.txt": b"repaired"}),
                                   insufficient, insufficient])
            for command in ("run", "resume"):
                code, held = f.command(command)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertEqual(f.destination(), f.f0)
            self.assertEqual(f.command("resume")[1]["blocker"]["code"], "DIRECTED_CORRECTION_EXHAUSTED")
            self.assertEqual(len(f.native.calls), 4)
            turns = f.batch()["details"]["turns"]
            masked, = json.loads(read_evidence(turns[1]["focused_commands"]))["commands"]
            self.assertEqual((masked["exit_code"], masked["reported_child_exit_code"]), (0, 1))

    def test_scheduled_witness_requires_actual_final_evidence(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def scheduled(state):
                ref = state["open_findings"][0]["ref"]
                return review(state, resolved_finding_ids=[ref], resolutions={
                    ref: resolution("scheduled", "Expect the unit lane to cover the managed probe")})

            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[RUNTIME]),
                                   lambda s: implement(s, changes={"feature.txt": b"repaired"}),
                                   scheduled, scheduled])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual(held["consumption"]["validation_runs"], 1)
            self.assertEqual(f.destination(), f.f0)

    def test_v6_pending_runtime_review_keeps_its_frozen_contract(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            with patch.object(config, "INSTRUCTIONS", config.V6_INSTRUCTIONS):
                self.assertEqual(f.command("init")[0], 1)
            authority = f.batch()["authority"]

            def tools():
                if len(f.native.calls) == 2:
                    f.native.ack_loss = "admitted"
                if len(f.native.calls) == 3:
                    observe(f, "shell", {"command": "probe"}, CONTROLS, exit=0)

            f.native.after_post = tools
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[RUNTIME]),
                                   repair_feature, lambda s: answer(s, "current", CONTROLS),
                                   lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]])])
            self.assertEqual(f.command("run")[1]["blocker"]["code"], "FIXTURE_LOST_ACK")
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(f.batch()["authority"], authority)
            self.assertEqual(len(f.native.calls), 4)
            self.assertEqual(f.batch()["details"]["turns"][2]["result_schema_version"], "forksync-accept-result/4")

    def test_v5_frozen_pair_keeps_the_original_review_contract(self):
        with DirectedFixture(conflict=False) as f:
            with patch.object(config, "INSTRUCTIONS", config.V5_INSTRUCTIONS):
                self.assertEqual(f.command("init")[0], 1)
            f.native.ack_loss = "admitted"
            f.native.steps.extend([lambda s: dict(implement(s)[0], knowledge_proposals={"keepers": "Old note"}),
                                   readiness, review])
            self.assertEqual(f.command("run")[0], 3)
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(len(f.native.calls), 3)
            for turn in f.batch()["details"]["turns"]:
                self.assertNotIn("resolution_bases", turn["manifest"])
                self.assertTrue(read_evidence(turn["prompt"]).startswith(
                    read_evidence(f.batch()["authority"]["instructions"][turn["role"]])))

    def test_profile_omission_reopens_original_question_and_reuses_receipt(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            receipts = []

            def expect_lane(state):
                ref = state["open_findings"][0]["ref"]
                return review(state, resolved_finding_ids=[ref], resolutions={
                    ref: resolution("scheduled", "The unit lane is expected to exercise stall recovery")})

            def missing(state):
                receipts.append(state["latest_validation"]["receipt_id"])
                return review(state, verdict="findings", missing_evidence=[state["open_findings"][0]["ref"]],
                              validation_assessment="The unit lane exercised a different transport")

            def check():
                if len(f.native.calls) == 2:
                    observe(f, "shell", {"command": "compile"}, "Build complete", exit=0)
                if len(f.native.calls) == 5:
                    observe(f, "shell", {"command": "probe"}, "recovered before headers, refused after, sends=1", exit=0)

            def settle(state):
                ref = state["open_findings"][0]["ref"]
                self.assertEqual(receipts, [state["latest_validation"]["receipt_id"]])
                self.assertNotIn("W2.1", state["resolution_bases"][ref]["sources"])
                return review(state, resolved_finding_ids=[ref], resolutions={
                    ref: resolution("W5.1",
                                    "Probe observed pre-header recovery and one refusal after headers.")})

            f.native.after_post = check
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[RUNTIME]),
                                   lambda s: implement(s, changes={"feature.txt": b"repaired"}),
                                   expect_lane, missing, lambda s: supply_controls(
                                       s, "recovered before headers, refused after, sends=1"),
                                   lambda s: dict(settle(s), resolved_finding_ids=[]), settle])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_FINDINGS_OPEN"))
            self.assertEqual(f.destination(), f.f0)
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(done["open_findings"], 0)

    def test_second_handoff_cannot_restore_an_explicitly_reopened_readiness_answer(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.config["limits"]["max_model_turns"] = 9
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)

            attempts = [{"command": f"probe --attempt {turn}"} for turn in (3, 5)]

            def tools():
                turn = len(f.native.calls)
                if turn in (3, 5):
                    observe(f, "shell", {"command": f"probe --attempt {turn}"}, CONTROLS, exit=0)
                if turn == 7:
                    observe(f, "read", {"path": "feature.txt"}, "repaired")

            def another(state):
                return review(state, verdict="findings", resolved_finding_ids=[state["open_findings"][0]["ref"]],
                              findings=[FINDING], missing_evidence=[FINDING["id"]])

            def close(state):
                runtime = next(item for item in state["open_findings"] if item.get("runtime"))
                self.assertNotIn(runtime["id"], state["review_followup"]["findings"])
                self.assertEqual(state["resolution_bases"][runtime["ref"]]["sources"], ["current", "W5.1"])
                result = review(state, resolved_finding_ids=[i["ref"] for i in state["open_findings"]])
                if len(f.native.calls) == 9:
                    result["resolutions"][runtime["ref"]] = resolution("W5.1", CONTROLS)
                return result

            f.native.after_post = tools
            f.native.steps.extend([lambda s: review(s, verdict="findings",
                                                   findings=[dict(RUNTIME, observations=[CONTROLS], operations=attempts)]), repair_feature,
                                   lambda s: answer(s, "current", CONTROLS),
                                   lambda s: review(s, verdict="findings", missing_evidence=[s["open_findings"][0]["ref"]]),
                                   implement, another, implement, close, close])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual(f.destination(), f.f0)
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(done["open_findings"], 0)

    def test_unperformed_cas_rechecks_the_current_final_observation(self):
        from forksync.git_engine import GitRepository

        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            update = GitRepository.update_ref_cas

            def interrupt(repository, lock, ref, new, old, **kwargs):
                if ref == "refs/heads/destination":
                    raise RuntimeError("stopped before CAS")
                return update(repository, lock, ref, new, old, **kwargs)

            def tools():
                if len(f.native.calls) == 4:
                    observe(f, "shell", {"command": "probe"}, CONTROLS, exit=0)

            f.native.after_post = tools
            f.native.steps.extend([lambda s: review(s, verdict="findings",
                                                   findings=[dict(RUNTIME, observations=[CONTROLS], operations=PROBE)]), repair_feature,
                                   lambda s: answer(s, "scheduled", "Check the unit lane for both controls."),
                                   lambda s: answer(s, "current", CONTROLS)])
            with patch.object(GitRepository, "update_ref_cas", interrupt):
                self.assertEqual(f.command("run")[0], 6)
            turn = f.batch()["details"]["turns"][-1]
            self.assertEqual(turn["decision"]["focused_sha256"], turn["focused_commands"]["sha256"])
            Path(turn["focused_commands"]["path"]).write_text("{}")
            code, held = f.command("resume")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_EVIDENCE_CHANGED"))
            self.assertEqual(held["pending_effect"]["kind"], "promotion")
            self.assertEqual(f.destination(), f.f0)
            self.assertEqual(len(f.native.calls), 4)

    def test_reviewer_can_supply_direct_witness_but_cannot_cite_an_absent_run(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def inspect(state):
                ref = state["open_findings"][0]["ref"]
                return review(state, resolved_finding_ids=[ref], resolutions={
                    ref: resolution("current",
                                    "Observed one refusal and successful pre-header recovery")})

            def run_probe():
                if len(f.native.calls) == 4:
                    observe(f, "shell", {"command": "probe"}, "refused once, recovered before headers", exit=0)

            f.native.after_post = run_probe
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[dict(
                                       RUNTIME, operations=PROBE, observations=["refused once, recovered before headers"])]),
                                   lambda s: implement(s, changes={"feature.txt": b"repaired"}),
                                   inspect, inspect, lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]])])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual(f.destination(), f.f0)
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 1)
