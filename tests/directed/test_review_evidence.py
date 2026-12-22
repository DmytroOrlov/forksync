import json
from pathlib import Path
import unittest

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


class ReviewEvidenceTests(unittest.TestCase):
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
                self.assertNotIn("candidate", state["resolution_bases"][item["ref"]])
                return review(state, verdict="findings", missing_evidence=[item["ref"]],
                              validation_assessment="Compilation cannot observe request count")

            def close(state):
                item, = state["open_findings"]
                self.assertIn(item["id"], state["review_followup"]["findings"])
                witness = state["witnesses"]["W4.1"]
                self.assertIn(witness["turn_id"], state["review_followup"]["evidence"])
                return review(state, resolved_finding_ids=[item["ref"]], resolutions={
                    item["ref"]: resolution("W4.1", "Barrier disconnect exercises the same body error as stall. "
                                             "One refusal after headers, recovery before headers.")})

            def final(state):
                self.assertFalse(state["resolution_bases"])
                return review(state, resolved_finding_ids=[state["open_findings"][0]["id"]])

            f.native.after_post = tools
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[RUNTIME]),
                                   lambda s: implement(s, changes={"client/http/native.rs": b"repair"}),
                                   missing, implement, close, final])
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

    def test_v5_frozen_pair_keeps_the_original_review_contract(self):
        from unittest.mock import patch
        from forksync.directed import config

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
                self.assertNotIn("W2.1", state["resolution_bases"][ref])
                return review(state, resolved_finding_ids=[ref], resolutions={
                    ref: resolution("W5.1", "Probe observed pre-header recovery and one refusal after headers.")})

            f.native.after_post = check
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[RUNTIME]),
                                   lambda s: implement(s, changes={"feature.txt": b"repaired"}),
                                   expect_lane, missing, implement,
                                   lambda s: dict(settle(s), resolved_finding_ids=[]), settle])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_FINDINGS_OPEN"))
            self.assertEqual(f.destination(), f.f0)
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(done["open_findings"], 0)

    def test_reviewer_can_supply_direct_witness_but_cannot_cite_an_absent_run(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)

            def inspect(state):
                ref = state["open_findings"][0]["ref"]
                return review(state, resolved_finding_ids=[ref], resolutions={
                    ref: resolution("current", "Observed one refusal and successful pre-header recovery")})

            def run_probe():
                if len(f.native.calls) == 4:
                    observe(f, "shell", {"command": "probe"}, "refused once, recovered before headers", exit=0)

            f.native.after_post = run_probe
            f.native.steps.extend([lambda s: review(s, verdict="findings", findings=[RUNTIME]),
                                   lambda s: implement(s, changes={"feature.txt": b"repaired"}),
                                   inspect, inspect, lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["ref"]])])
            code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VETO_OPEN"))
            self.assertEqual(f.destination(), f.f0)
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 1)
