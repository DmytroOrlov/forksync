import json
from io import StringIO
import unittest
from unittest.mock import patch

from forksync import cli
from forksync.directed import controller
from forksync.directed.config import LOCATOR
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


class PromotionGateTests(unittest.TestCase):
    def assert_held(self, fixture, code):
        exit_code, result = fixture.command("run")
        self.assertEqual(exit_code, 3, result)
        self.assertEqual(result["blocker"]["code"], code, result)
        self.assertEqual(fixture.destination(), fixture.f0)

    def test_intermediate_dispatch_cannot_be_promoted_or_call_itself_final(self):
        original = controller.build_invocation
        for self_label, blocker in ((False, "DIRECTED_REVIEW_PURPOSE"), (True, "DIRECTED_REVIEW_PURPOSE")):
            with self.subTest(self_label=self_label), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)

                def intermediate(*args):
                    invocation = original(*args)
                    if invocation["purpose"] != "readiness":
                        invocation["purpose"] = "intermediate"
                    return invocation

                purpose = "final" if self_label else "intermediate"
                fixture.native.steps.extend([readiness, lambda state: review(state, purpose=purpose)])
                with patch.object(controller, "build_invocation", side_effect=intermediate):
                    self.assert_held(fixture, blocker)

    def test_readiness_must_identify_the_candidate_and_cannot_declare_final_acceptance(self):
        for field, wrong, blocker in (("purpose", "final", "DIRECTED_REVIEW_PURPOSE"),
                                      ("candidate_tree", "b" * 40, "DIRECTED_REVIEW_STALE")):
            with self.subTest(field=field), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.append(lambda state: review(state, **{field: wrong}))
                self.assert_held(fixture, blocker)
                self.assertEqual(fixture.batch()["details"]["consumption"]["validation_runs"], 0)

    def test_stale_candidate_tree_and_narrower_scope_hold(self):
        for field, wrong in (("candidate_commit", "a" * 40), ("candidate_tree", "b" * 40)):
            with self.subTest(field=field), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.extend([readiness, lambda state: review(state, **{field: wrong})])
                self.assert_held(fixture, "DIRECTED_REVIEW_STALE")

        # A narrowed dispatch cannot authorize a full run or promotion.
        original = controller.build_invocation
        for purpose, runs in (("readiness", 0), ("final", 1)):
            with self.subTest(purpose=purpose), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)

                def narrow(*args):
                    invocation = original(*args)
                    if invocation["purpose"] == purpose:
                        invocation["scope"] = "one file"
                    return invocation

                fixture.native.steps.extend([readiness, review])
                with patch.object(controller, "build_invocation", side_effect=narrow):
                    self.assert_held(fixture, "DIRECTED_REVIEW_STALE")
                self.assertEqual(fixture.batch()["details"]["consumption"]["validation_runs"], runs)

    def test_review_envelope_retry_keeps_full_scope_and_receipt(self):
        from forksync.directed.state import canonical

        with DirectedFixture(conflict=False, skip=True) as fixture:
            qualification = fixture.config["validation"]["policy"]["qualification"]
            scope = "All fixture obligations. " + "Preserve required behavior. " * 140
            qualification["approved_scope"] = scope
            fixture.config_path.write_text(canonical(fixture.config))
            self.assertEqual(fixture.command("init")[0], 1)
            # An extra model-controlled scope is not a v3 result.
            fixture.native.steps.extend([readiness, lambda state: review(state, scope="one file")])
            self.assert_held(fixture, "DIRECTED_RESULT_INCOMPLETE")
            rejected = fixture.batch()["details"]
            self.assertEqual(rejected["turns"][-1]["scope"], scope)
            self.assertEqual(rejected["consumption"]["validation_runs"], 1)
            self.assertEqual(rejected["turns"][-1]["status"], "incomplete")

            def corrected(state):
                self.assertEqual(state["review_scope"], scope)
                self.assertEqual(state["final_candidate"], rejected["final_candidate"])
                self.assertEqual(state["latest_validation"]["receipt_id"], rejected["last_validation"]["receipt_id"])
                self.assertTrue(state["previous_review"])
                return review(state)

            fixture.native.steps.append(corrected)
            with patch.object(controller, "execute_recipe", side_effect=AssertionError("unnecessary validation rerun")):
                code, accepted = fixture.command("resume")
            self.assertEqual(code, 0, accepted)
            self.assertEqual(accepted["last_validation"], rejected["last_validation"])
            self.assertEqual(accepted["consumption"]["validation_runs"], 1)
            self.assertNotEqual(fixture.destination(), fixture.f0)
            turns = fixture.batch()["details"]["turns"]
            self.assertEqual(len(turns), 3)
            self.assertNotEqual(turns[-2]["prompt_message_id"], turns[-1]["prompt_message_id"])
            self.assertEqual(turns[-1]["scope"], scope)
            self.assertNotIn("scope", turns[-1]["result"])

    def test_retained_v2_scope_and_dispatched_schema_remain_exact(self):
        from forksync.directed import results
        from forksync.directed.state import canonical
        from forksync.outcomes import Hold

        candidate = {"commit": "a" * 40, "tree": "b" * 40}
        invocation = dict(role="accept", purpose="final", scope="full authority", candidate=candidate)
        current = review(dict(final_candidate=candidate, review_purpose="final"))
        old = dict(current, schema_version=results.LEGACY_ACCEPT_VERSION, scope=invocation["scope"])

        def parse(value, dispatched):
            return results.parse_result("```json\n" + canonical(value) + "\n```", dispatched, set())

        self.assertEqual(parse(old, invocation), old)
        with self.assertRaises(Hold) as stale:
            parse(dict(old, scope="one file"), invocation)
        self.assertEqual(stale.exception.code, "DIRECTED_REVIEW_STALE")
        with self.assertRaises(Hold):
            parse(current, invocation)
        updated = dict(invocation, result_schema_version=results.ACCEPT["schema_version"])
        self.assertEqual(parse(current, updated), current)
        with self.assertRaises(Hold):
            parse(old, updated)

    def test_protected_path_and_disposable_input_tamper_hold(self):
        for path, code in (("docs/contract.md", "DIRECTED_PROTECTED_PATH"),
                           ("AGENTS.md", "DIRECTED_PROTECTED_PATH"),
                           (".specify/memory/constitution.md", "DIRECTED_PROTECTED_PATH"),
                           ("docs/validation.md", "DIRECTED_PROTECTED_PATH"),
                           (str(LOCATOR), "DIRECTED_INPUT_CHANGED")):
            with self.subTest(path=path), DirectedFixture() as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.append(lambda state: implement(state, changes={path: b"changed\n"}))
                self.assert_held(fixture, code)
                self.assertEqual((fixture.repository.path / path).read_bytes(), b"changed\n")
                self.assertEqual(fixture.repository.rev_parse("refs/heads/destination"), fixture.f0)
                self.assertEqual(fixture.batch()["details"]["consumption"]["validation_runs"], 0)

    def test_absent_root_agents_at_accepted_fork_freezes_and_cannot_be_added(self):
        # The accepted fork intentionally has no root AGENTS.md; freezing must
        # not manufacture one, and the Constitution stays mandatory.
        with DirectedFixture(conflict=False, skip=True, agents=False) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertNotEqual(fixture.destination(), fixture.f0)
            # No placeholder authority document was created or promised.
            self.assertNotIn("AGENTS.md", fixture.batch()["authority"]["sources"])
            self.assertIn("constitution.md", fixture.batch()["details"]["candidate_knowledge"])
            self.assertNotIn("AGENTS.md", fixture.batch()["details"]["candidate_knowledge"])

        with DirectedFixture(conflict=False, agents=False) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(lambda state: implement(
                state, changes={"AGENTS.md": b"# unauthorized instructions\n"}))
            self.assert_held(fixture, "DIRECTED_PROTECTED_PATH")
            self.assertEqual(fixture.batch()["details"]["consumption"]["validation_runs"], 0)

    def test_upstream_agents_removal_restores_frozen_absence_after_export_hold(self):
        with DirectedFixture(agents=False) as f:
            repo = f.repository
            repo.switch("upstream")
            repo.write("AGENTS.md", b"upstream instructions")
            f.config["endpoint"] = f.config["ultimate_target"] = repo.commit("upstream instructions")
            repo.switch("main")
            f.reference()
            self.assertEqual(f.command("init")[0], 1)
            note = f.root / "context.md"
            note.write_text("Reassess before validation")
            args = ("--engineering-context", str(note))

            def first(state):
                repo.remove("AGENTS.md")
                return implement(state, changes={"feature.txt": b"retained"})

            def reassess(state):
                self.assertEqual(state["budget"]["validation_runs"], 0)
                self.assertEqual(repo.text("show", "HEAD:feature.txt"), "retained")
                self.assertEqual(repo.text("ls-tree", "HEAD", "--", "AGENTS.md"), "")
                return implement(state)

            f.native.steps.extend([first, reassess, readiness, review])
            f.native.ack_loss = "admitted"
            self.assertEqual(f.command("run")[0], 3)
            # The old gate rejected even the required absence, after completing the prompt.
            with patch.object(controller.Controller, "restores_absence", return_value=False):
                code, held = f.command("resume", *args)
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_PROTECTED_PATH")
            self.assertIsNone(held["pending_effect"])
            original = f.batch()["details"]["turns"][0]
            repo.write("feature.txt", b"unknown")
            self.assertEqual(f.command("resume", *args)[0], 3)
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(repo.text("show", "HEAD:AGENTS.md"), "upstream instructions")
            repo.write("feature.txt", b"retained")
            code, done = f.command("resume", *args)
            self.assertEqual(code, 0, done)
            self.assertEqual(f.batch()["details"]["turns"][0], original)
            self.assertEqual(len(f.native.calls), 4)

    def test_controller_recipe_tamper_before_promotion_is_not_waived(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            recipe = fixture.batch()["authority"]["recipe"]["argv"][-1]

            def tamper(state):
                from pathlib import Path
                Path(recipe).write_text("pass\n")
                return review(state)

            fixture.native.steps.extend([readiness, tamper])
            self.assert_held(fixture, "DIRECTED_INPUT_CHANGED")

    def test_legacy_mutating_entry_points_refuse_directed_owner(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            common = ["--checkout", str(fixture.repository.path), "--json"]
            pair = ["--inputs", "/missing", "--profile", "/missing", "--upstream", fixture.u0, "--fork", fixture.f0]
            extra = {
                "onboard": pair + ["--project-id", "fixture"],
                "run": pair + ["--project-id", "fixture", "--endpoint", fixture.endpoint],
                "resume": pair + ["--project-id", "fixture", "--endpoint", fixture.endpoint],
                "recover": [],
            }
            for command, additions in extra.items():
                with self.subTest(command=command), patch("sys.stdout", new_callable=StringIO) as stream:
                    self.assertEqual(cli.main([command, *common, *additions]), 3)
                    self.assertEqual(json.loads(stream.getvalue())["diagnostics"][0]["code"], "DIRECTED_REPOSITORY_OWNED")
                    self.assertEqual(fixture.destination(), fixture.f0)

    def test_mismatched_final_parent_is_refused_even_after_pass(self):
        original = controller.git_step
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])

            def wrong_parent(current, operation):
                original(current, operation)
                if operation == "shape":
                    current.details["final_candidate"]["parent"] = fixture.u0
                    current.store.save(current.batch)

            with patch.object(controller, "git_step", side_effect=wrong_parent):
                self.assert_held(fixture, "DIRECTED_PARENT_MISMATCH")

    def test_old_cas_intent_cannot_bypass_a_current_authority_check(self):
        from pathlib import Path
        from forksync.git_engine import GitRepository

        update = GitRepository.update_ref_cas
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])

            def stop_at_cas(repository, lock, ref, new, old, **kwargs):
                if ref == "refs/heads/destination":
                    raise RuntimeError("stopped before CAS")
                return update(repository, lock, ref, new, old, **kwargs)

            with patch.object(GitRepository, "update_ref_cas", stop_at_cas):
                self.assertEqual(fixture.command("run")[0], 6)
            self.assertEqual(fixture.destination(), fixture.f0)
            Path(fixture.batch()["authority"]["recipe"]["argv"][-1]).write_text("pass\n")
            code, result = fixture.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_INPUT_CHANGED")
            self.assertEqual(result["pending_effect"]["kind"], "promotion")
            self.assertEqual(fixture.destination(), fixture.f0)
