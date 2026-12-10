import unittest
from unittest.mock import patch

from forksync.directed import controller
from tests.support.directed_fixture import CASE_IDENTITIES, DirectedFixture, review


def disposition(state, *, observed="failure-0", reference="failure-0"):
    return dict(receipt_id=state["latest_validation"]["receipt_id"], observation_id=observed,
                kind="inherited_preexisting", reference_receipt_id="f0", reference_observation_id=reference)


class ValidationGateTests(unittest.TestCase):
    def test_complete_red_requires_an_exact_executed_reference_for_each_failure(self):
        first, second, _ = CASE_IDENTITIES
        for reference, candidate, expected in (
            ((first,), (first,), None),
            ((first,), (second,), "DIRECTED_DISPOSITION_INVALID"),
            ((first,), (first, second), "DIRECTED_FAILURE_UNACCOUNTED"),
            ((), (first,), "DIRECTED_DISPOSITION_INVALID"),
        ):
            with self.subTest(reference=reference, candidate=candidate), DirectedFixture(conflict=False, skip=True) as fixture:
                fixture.reference(*reference)
                fixture.write_profile(failures=candidate)
                code, result = fixture.command("init")
                self.assertEqual(code, 1, result)
                reference_observation = "failure-0" if reference else "excluded-native"
                fixture.native.steps.append(lambda state: review(
                    state, validation_dispositions=[disposition(state, reference=reference_observation)]))
                code, result = fixture.command("run")
                self.assertEqual(code, 3 if expected else 0, result)
                if expected:
                    self.assertEqual(result["blocker"]["code"], expected)
                    self.assertEqual(fixture.destination(), fixture.f0)
                else:
                    self.assertNotEqual(fixture.destination(), fixture.f0)
                    self.assertEqual(result["accepted_fork"], fixture.destination())
                    self.assertEqual(len(fixture.batch()["details"]["dispositions"]), 1)
                validation = result["last_validation"]
                self.assertEqual(validation["exit_code"], 1)
                self.assertTrue(validation["execution_complete"], validation)
                self.assertEqual(len(validation["failures"]), len(candidate))
                self.assertIsNotNone(validation["archive"])
                status_code, status = fixture.command("status")
                self.assertEqual(status_code, 0, status)
                self.assertEqual([item["test_identity"] for item in status["last_validation"]["failures"]], list(candidate))

    def test_profile_gaps_are_not_eligible_for_review_waivers(self):
        for patches in (
            {"command_patch": {"cleanup_errors": ["active process"]}},
            {"receipt_patch": {"status": "HOLD", "error": "setup failed"}},
            {"receipt_patch": {"invalidated_exclusions": ["no longer applicable"]}},
            {"omit_commands": True},
            {"omit_members": ["observations"]},
            {"command_patch": {"selection": {"identities": [], "missing": [], "unexpected": []}}},
            {"command_patch": {"selection": {"identities": CASE_IDENTITIES, "missing": ["first"], "unexpected": []}}},
            {"command_patch": {"failure_ids": []}, "failures": [CASE_IDENTITIES[0]]},
            {"actual_exit": 1},
            {"receipt_patch": {"recipe_sha256": "a" * 64}},
            {"receipt_patch": {"source": {"head": "a" * 40, "tree": "b" * 40}}},
        ):
            with self.subTest(patches=patches), DirectedFixture(conflict=False, skip=True) as fixture:
                fixture.write_profile(**patches)
                self.assertEqual(fixture.command("init")[0], 1)
                code, result = fixture.command("run")
                self.assertEqual(code, 3, result)
                self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_INCOMPLETE")
                self.assertEqual(fixture.destination(), fixture.f0)
                self.assertFalse(result["last_validation"]["execution_complete"])
                self.assertTrue(result["last_validation"]["gaps"])
                self.assertFalse(fixture.native.calls)

    def test_lost_exit_never_runs_validation_again_or_moves_destination(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            execute = controller.execute_recipe

            def lost_exit(*args):
                execute(*args)
                raise RuntimeError("crash before recording child exit")

            with patch.object(controller, "execute_recipe", side_effect=lost_exit):
                code, result = fixture.command("run")
            self.assertEqual(code, 6, result)
            with patch.object(controller, "execute_recipe", side_effect=AssertionError("duplicate execution")):
                code, result = fixture.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_EXIT_LOST")
            self.assertEqual(result["pending_effect"]["kind"], "validation")
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertIsNone(result["last_validation"]["exit_code"])
            self.assertFalse(result["last_validation"]["execution_complete"])
            self.assertEqual(fixture.destination(), fixture.f0)
