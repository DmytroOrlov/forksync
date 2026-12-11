import json
from io import StringIO
import unittest
from unittest.mock import patch

from forksync import cli
from forksync.directed import controller
from forksync.directed.config import LOCATOR
from tests.support.directed_fixture import DirectedFixture, implement, review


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
                    invocation["purpose"] = "intermediate"
                    return invocation

                purpose = "final" if self_label else "intermediate"
                fixture.native.steps.append(lambda state: review(state, purpose=purpose))
                with patch.object(controller, "build_invocation", side_effect=intermediate):
                    self.assert_held(fixture, blocker)

    def test_stale_candidate_tree_and_narrower_scope_hold(self):
        for field, wrong in (("candidate_commit", "a" * 40), ("candidate_tree", "b" * 40), ("scope", "one file")):
            with self.subTest(field=field), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.append(lambda state: review(state, **{field: wrong}))
                self.assert_held(fixture, "DIRECTED_REVIEW_STALE")

    def test_protected_path_and_disposable_input_tamper_hold(self):
        for path, code in (("validation.py", "DIRECTED_PROTECTED_PATH"),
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
            fixture.native.steps.append(review)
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

    def test_controller_recipe_tamper_before_promotion_is_not_waived(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            recipe = fixture.batch()["authority"]["recipe"]["argv"][-1]

            def tamper(state):
                from pathlib import Path
                Path(recipe).write_text("pass\n")
                return review(state)

            fixture.native.steps.append(tamper)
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
            fixture.native.steps.append(review)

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
            fixture.native.steps.append(review)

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
