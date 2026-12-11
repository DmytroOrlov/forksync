import unittest
from unittest.mock import patch

from forksync.directed import controller
from forksync.directed.validation import read_profile, validate_dispositions
from forksync.directed.state import canonical
from forksync.outcomes import Hold
from tests.support.directed_fixture import (
    APPROVED_EXCLUSIONS, CASE_IDENTITIES, RETIREMENT_AUTHORITY, DirectedFixture, review,
)


def disposition(state, *, observed="failure-0", reference="failure-0"):
    return dict(receipt_id=state["latest_validation"]["receipt_id"], observation_id=observed,
                kind="inherited_preexisting", reference_receipt_id="f0", reference_observation_id=reference)


class ValidationGateTests(unittest.TestCase):
    def test_missing_disposition_can_be_corrected_without_revalidation(self):
        first = CASE_IDENTITIES[0]
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.reference(first)
            fixture.write_profile(failures=[first])
            self.assertEqual(fixture.command("init")[0], 1)

            fixture.native.steps.append(review)
            code, rejected = fixture.command("run")

            self.assertEqual(code, 3, rejected)
            self.assertEqual(
                rejected["blocker"]["code"],
                "DIRECTED_FAILURE_UNACCOUNTED",
            )
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertIsNone(rejected["pending_effect"])
            receipt = rejected["last_validation"]["receipt_id"]

            fixture.native.steps.append(
                lambda state: review(
                    state,
                    validation_dispositions=[disposition(state)],
                )
            )
            code, accepted = fixture.command("resume")

            self.assertEqual(code, 0, accepted)
            self.assertNotEqual(fixture.destination(), fixture.f0)
            self.assertEqual(
                accepted["last_validation"]["receipt_id"], receipt
            )
            self.assertEqual(
                accepted["consumption"]["validation_runs"], 1
            )
            self.assertEqual(len(fixture.native.calls), 2)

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
            {"receipt_patch": {"status": "HOLD", "error": "setup failed"}},
            {"receipt_patch": {"invalidated_exclusions": ["no longer applicable"]}},
            {"omit_commands": True},
            {"stop_before_lanes": True},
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
                receipt_patch = patches.get("receipt_patch", {})
                unknown = patches.get("omit_commands") or {"source", "recipe_sha256"} & receipt_patch.keys()
                self.assertEqual(result["blocker"]["code"],
                                 "DIRECTED_VALIDATION_WRITER_UNKNOWN" if unknown else "DIRECTED_VALIDATION_INCOMPLETE")
                self.assertEqual(fixture.destination(), fixture.f0)
                self.assertFalse(result["last_validation"]["execution_complete"])
                self.assertTrue(result["last_validation"]["gaps"])
                if patches.get("stop_before_lanes"):
                    self.assertTrue(result["last_validation"]["writers_reconciled"])
                    self.assertIsNone(result["pending_effect"])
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

    def test_unknown_native_cleanup_keeps_original_effect_and_blocks_retry(self):
        for patches in (
            {"command_patch": {"cleanup_errors": ["native lane group still active"]}},
            {"receipt_patch": {"stability_server": {"cleanup_errors": ["server group still active"]}}},
            {"omit_commands": True},
            {"finalization_patch": {"commands_sha256": "0" * 64}},
            {"corrupt_command_log": True},
        ):
            with self.subTest(patches=patches), DirectedFixture(conflict=False, skip=True) as fixture:
                fixture.write_profile(**patches)
                self.assertEqual(fixture.command("init")[0], 1)
                code, result = fixture.command("run")
                self.assertEqual(code, 3, result)
                self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_WRITER_UNKNOWN")
                self.assertEqual(result["pending_effect"]["kind"], "validation")
                self.assertFalse(result["last_validation"]["writers_reconciled"])
                self.assertFalse(result["last_validation"]["execution_complete"])
                self.assertIsNotNone(result["last_validation"]["process"]["pid"])
                self.assertEqual(result["last_validation"]["exit_code"], 0)
                fixture.write_profile()
                with patch.object(controller, "execute_recipe", side_effect=AssertionError("duplicate validation")):
                    code, resumed = fixture.command("resume")
                self.assertEqual(code, 3, resumed)
                self.assertEqual(resumed["pending_effect"], result["pending_effect"])
                self.assertEqual(resumed["last_validation"], result["last_validation"])
                self.assertEqual(resumed["consumption"]["validation_runs"], 1)
                self.assertEqual(fixture.destination(), fixture.f0)

    def test_source_specific_discovery_preserves_fork_and_upstream_coverage(self):
        a, b, c = CASE_IDENTITIES
        for scenario in ("union", "lost", "skipped", "unexecuted", "equivalent"):
            with self.subTest(scenario=scenario), DirectedFixture(conflict=False, skip=True) as fixture:
                fixture.frozen_references(selections={"f0": [a, b], "endpoint": [a, c]})
                fixture.write_config()
                self.assertEqual(fixture.command("init")[0], 1)
                replacement = {"file": "equivalent.test.ts", "name": "fork assertion retained"}
                fixture.write_profile(**{
                    "union": {"identities": [a, b, c]},
                    "lost": {"identities": [a, c]},
                    "skipped": {"identities": [a, b, c], "skips": [b]},
                    "unexecuted": {"identities": [a, b, c], "executed_identities": [a, c]},
                    "equivalent": {"identities": [a, c, replacement]},
                }[scenario])

                def assess(state):
                    self.assertEqual(fixture.destination(), fixture.f0)
                    latest = state["latest_validation"]
                    return review(state, coverage_dispositions=[
                        dict(receipt_id=latest["receipt_id"], coverage_id=coverage_id, command_id="unit",
                             replacement=replacement, assessment="Equivalent full fork assertion at its new location")
                        for coverage_id in latest["coverage_changes"]
                    ] if scenario == "equivalent" else [])

                fixture.native.steps.append(assess)
                code, result = fixture.command("run")
                accepted = scenario in {"union", "equivalent"}
                self.assertEqual(code, 0 if accepted else 3, result)
                self.assertEqual(fixture.destination() == fixture.f0, not accepted)
                if not accepted:
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_INCOMPLETE"
                                     if scenario == "unexecuted" else "DIRECTED_COVERAGE_UNACCOUNTED")
                self.assertEqual(result["last_validation"]["exit_code"], 0)

    def test_native_report_basis_without_independent_discovery(self):
        # A lane whose runner has no independent pre-execution listing (Bun)
        # is accounted from its hashed native report. That is not discovery:
        # the internal selection records no discovered inventory for it.
        a, b, c = CASE_IDENTITIES
        for scenario, patches, expected_code, blocker in (
            ("complete", {"basis": "native-report"}, 0, None),
            ("missing_report", {"basis": "native-report", "omit_report_member": True}, 3, "DIRECTED_VALIDATION_INCOMPLETE"),
            ("corrupt_report", {"basis": "native-report", "corrupt_report": True}, 3, "DIRECTED_VALIDATION_INCOMPLETE"),
            ("omitted_report", {"basis": "native-report", "omit_report": True}, 3, "DIRECTED_VALIDATION_INCOMPLETE"),
            ("unaccounted_filtering", {"basis": "native-report",
                                       "identities": [*CASE_IDENTITIES, {"file": "filtered.test.ts", "name": "unknown"}],
                                       "failures": []}, 3, "DIRECTED_VALIDATION_INCOMPLETE"),
        ):
            with self.subTest(scenario=scenario), DirectedFixture(conflict=False, skip=True) as fixture:
                if scenario == "unaccounted_filtering":
                    unknown = patches["identities"][-1]
                    patches = dict(patches, filtered_identities=[unknown])
                fixture.write_profile(**{"identities": CASE_IDENTITIES} | patches)
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.append(review)
                code, result = fixture.command("run")
                self.assertEqual(code, expected_code, result)
                if blocker:
                    self.assertEqual(result["blocker"]["code"], blocker, result)
                    self.assertEqual(fixture.destination(), fixture.f0)
                    self.assertFalse(result["last_validation"]["execution_complete"])
                    self.assertTrue(result["last_validation"]["gaps"])
                    if scenario in ("missing_report", "corrupt_report"):
                        # Incomplete but stopped: cleanup is established.
                        self.assertTrue(result["last_validation"]["writers_reconciled"])
                else:
                    self.assertNotEqual(fixture.destination(), fixture.f0)
                    self.assertTrue(result["last_validation"]["execution_complete"], result["last_validation"])
                    selection = result["last_validation"]["selection"]["unit"]
                    self.assertEqual(selection["basis"], "native-report")
                    self.assertIsNone(selection["discovered"])
                    self.assertEqual(result["last_validation"]["coverage_changes"], {})

    def test_native_report_failure_evidence_and_lost_reference_coverage(self):
        first, second, third = CASE_IDENTITIES
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.reference(first)
            fixture.write_profile(basis="native-report", failures=[first], failure_evidence="report")
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(lambda state: review(
                state, validation_dispositions=[disposition(state)]))
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            failures = result["last_validation"]["failures"]
            failure = failures[0] if isinstance(failures, list) else failures["failure-0"]
            self.assertEqual(failure["raw_member"], "native-report.xml")
            self.assertEqual(failure["test_identity"], first)

        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.write_profile(basis="native-report", identities=[first, third])
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(review)
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_COVERAGE_UNACCOUNTED")
            self.assertTrue(result["last_validation"]["execution_complete"])
            self.assertEqual(list(result["last_validation"]["coverage_changes"].values())[0]["kind"], "removed")
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_native_report_filtering_requires_exact_approved_exclusion(self):
        approved = APPROVED_EXCLUSIONS[0]["test_identity"]
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.write_profile(basis="native-report", identities=[*CASE_IDENTITIES, approved],
                                  filtered_identities=[approved])
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(review)
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertTrue(result["last_validation"]["execution_complete"], result["last_validation"]["gaps"])
            self.assertNotIn(approved, result["last_validation"]["selection"]["unit"]["executed"])

    def test_native_report_todo_is_preserved_and_needs_approved_skip(self):
        _, second, _ = CASE_IDENTITIES
        todo_skip = {"test_identity": second, "outcome": "todo"}
        with DirectedFixture(conflict=False, skip=True, profile_skips=[second]) as fixture:
            fixture.frozen_references(skips=[todo_skip])
            fixture.write_config()
            fixture.write_profile(basis="native-report", skips=[todo_skip])
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(review)
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            unit = result["last_validation"]["selection"]["unit"]
            self.assertEqual(unit["skipped"], [todo_skip])
            self.assertIn(second, unit["executed"])
            self.assertNotIn(second, unit["passed"])

        # The same todo was already skipped in the reference inventory, so it
        # is not newly skipped coverage even where the historically derived
        # approved-skips list does not name it.
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.frozen_references(skips=[{"test_identity": second, "outcome": "todo"}])
            fixture.write_config()
            fixture.write_profile(basis="native-report",
                                  skips=[{"test_identity": second, "outcome": "todo"}])
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(review)
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(result["last_validation"]["coverage_changes"], {})

    def test_strict_success_lane_failure_cannot_be_inherited_waived(self):
        profile = dict(commands={"lint": dict(kind="indivisible", skips=[], strict_success=True)},
                       setup=[], exclusions=[], tools={})
        parsed = read_profile(b"```forksync-validation-profile\n" + canonical(profile).encode() + b"\n```\n")
        self.assertTrue(parsed["commands"]["lint"]["strict_success"])
        failure = dict(command_id="lint", test_identity={"command": "lint"})
        receipt = dict(receipt_id="receipt", execution_complete=True, gaps=[], failures={"failure-0": failure})
        authority = dict(
            config=dict(accepted_fork="f" * 40, endpoint="e" * 40,
                        validation=dict(policy=dict(allow_inherited_preexisting=True, qualification={}))),
            profile=parsed,
            references={"f0": dict(candidate_commit="f" * 40, failures={"failure-0": failure})},
        )
        with self.assertRaises(Hold) as raised:
            validate_dispositions(receipt, [dict(
                receipt_id="receipt", observation_id="failure-0", kind="inherited_preexisting",
                reference_receipt_id="f0", reference_observation_id="failure-0")], authority)
        self.assertEqual(raised.exception.code, "DIRECTED_DISPOSITION_INVALID")

    def test_future_only_coverage_is_not_required_at_endpoint(self):
        a, b, c = CASE_IDENTITIES
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.frozen_references(selections={"f0": [a], "endpoint": [a, b], "target": [a, b, c]})
            fixture.write_config()
            fixture.write_profile(identities=[a, b])
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(review)
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(result["last_validation"]["coverage_changes"], {})
            self.assertNotEqual(fixture.destination(), fixture.f0)

    def test_target_evidence_can_substitute_only_with_frozen_endpoint_applicability(self):
        from forksync.directed.state import canonical

        a, b, _ = CASE_IDENTITIES
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.frozen_references(selections={"f0": [a], "endpoint": [a, b], "target": [a, b]})
            policy = fixture.config["validation"]["policy"]
            policy["reference_receipts"] = [ref for ref in policy["reference_receipts"] if ref["id"] != "endpoint"]
            fixture.write_config()
            code, rejected = fixture.command("init")
            self.assertEqual(code, 3, rejected)
            self.assertIn("applicable endpoint evidence", rejected["blocker"]["message"])

            policy["qualification"]["endpoint_applicable_reference_ids"] = ["target"]
            fixture.config_path.write_text(canonical(fixture.config))
            fixture.write_profile(identities=[a, b])
            self.assertEqual(fixture.command("init")[0], 1)

            def assess(state):
                self.assertTrue(state["reference_evidence"]["target"]["applicable"])
                return review(state)

            fixture.native.steps.append(assess)
            code, accepted = fixture.command("run")
            self.assertEqual(code, 0, accepted)
            self.assertNotEqual(fixture.destination(), fixture.f0)

    def test_retirement_requires_upstream_only_coverage_and_frozen_authority(self):
        a, _, retired = CASE_IDENTITIES
        for scenario in ("authorized", "fork", "unsupported"):
            with self.subTest(scenario=scenario), DirectedFixture(conflict=False, skip=True) as fixture:
                fixture.frozen_references(selections={
                    "f0": [a, retired] if scenario == "fork" else [a], "endpoint": [a, retired],
                })
                fixture.write_config()
                fixture.write_profile(identities=[a])
                self.assertEqual(fixture.command("init")[0], 1)

                def assess(state):
                    latest = state["latest_validation"]
                    return review(state, coverage_dispositions=[
                        dict(receipt_id=latest["receipt_id"], coverage_id=key, command_id="unit",
                             kind="retired", authority_document="fork-contract.md",
                             authority_excerpt="Unfrozen permission" if scenario == "unsupported" else RETIREMENT_AUTHORITY,
                             assessment="The legacy adapter was removed and its upstream-only check is retired.")
                        for key in latest["coverage_changes"]
                    ])

                fixture.native.steps.append(assess)
                code, result = fixture.command("run")
                self.assertEqual(code, 0 if scenario == "authorized" else 3, result)
                self.assertEqual(fixture.destination() == fixture.f0, scenario != "authorized")
                if scenario != "authorized":
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_COVERAGE_UNACCOUNTED")

    def test_insufficient_pass_can_be_corrected_by_replacement_accept_without_revalidation(self):
        from copy import deepcopy
        from forksync.directed.config import DirectedConfig
        from forksync.directed.state import canonical
        from forksync.git_engine import GitRepository

        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.reference(CASE_IDENTITIES[0])
            fixture.write_profile(failures=[CASE_IDENTITIES[0]])
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(review)
            code, rejected = fixture.command("run")
            self.assertEqual(code, 3, rejected)
            self.assertEqual(rejected["blocker"]["code"], "DIRECTED_FAILURE_UNACCOUNTED")
            self.assertEqual(fixture.batch()["next_operation"], "accept")
            self.assertEqual(fixture.destination(), fixture.f0)

            amended = deepcopy(fixture.config)
            amended["runtime"]["accept"]["model_id"] = "replacement-reviewer"
            probe_config = fixture.root / "probe-replacement.json"
            probe_config.write_text(canonical(amended))
            config = DirectedConfig.load(probe_config, GitRepository.open(fixture.repository.path))
            fixture.qualify_runtime(config.data)

            def corrected(state):
                self.assertEqual(fixture.destination(), fixture.f0)
                self.assertEqual(state["review_purpose"], "final_followup")
                self.assertEqual(state["final_candidate"], rejected["final_candidate"])
                self.assertEqual(state["latest_validation"]["receipt_id"], rejected["last_validation"]["receipt_id"])
                return review(state, validation_dispositions=[disposition(state)])

            fixture.native.steps.append(corrected)
            with patch.object(controller, "execute_recipe", side_effect=AssertionError("unnecessary rerun")):
                code, accepted = fixture.command("resume", "--replace-model", "accept=fixture/replacement-reviewer#max")
            self.assertEqual(code, 0, accepted)
            self.assertEqual(accepted["consumption"]["validation_runs"], 1)
            self.assertEqual(accepted["last_validation"], rejected["last_validation"])
            self.assertEqual(accepted["last_validation"]["exit_code"], 1)
            self.assertEqual(len(fixture.native.calls), 2)
            self.assertNotEqual(fixture.native.calls[0]["sessionID"], fixture.native.calls[1]["sessionID"])
            self.assertEqual(fixture.destination(), rejected["final_candidate"]["commit"])
