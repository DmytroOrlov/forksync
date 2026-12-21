from pathlib import Path
import unittest
from unittest.mock import patch

from forksync.directed import controller, validation
from forksync.directed.state import DirectedStore, read_evidence
from forksync.git_engine import GitRepository
from tests.support.directed_fixture import CASE_IDENTITIES, DirectedFixture, readiness, review

ASSESSMENT = ("Observed failures match the applicable executed reference evidence; "
              "frozen policy permits this inherited red and required behavior remains established.")


class ValidationGateTests(unittest.TestCase):
    def test_preparation_loss_rechecks_shutdown_and_admits_exactly_one_child(self):
        from forksync.directed import native

        for when in ("before stop", "after stop", "streams", "changed"):
            with self.subTest(when=when), DirectedFixture(conflict=False, skip=True) as f:
                f.config["limits"]["max_validation_runs"] = 1
                f.write_config()
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([readiness, review])
                stop = native.stop_client
                authorize = DirectedStore.authorize_validation_launch

                def lose_stop(record, limits, sessions):
                    if when != "before stop":
                        stop(record, limits, sessions)
                    if when != "streams":
                        raise RuntimeError("controller lost during stop")

                def lose_streams(*args):
                    raise RuntimeError("lost after creating exclusive streams")

                with (patch.object(native, "stop_client", lose_stop),
                      patch.object(DirectedStore, "authorize_validation_launch", lose_streams)):
                    self.assertEqual(f.command("run")[0], 6)
                code, status = f.command("status")
                self.assertEqual((code, status["consumption"]["validation_runs"]), (0, 0))
                pending = status["pending_effect"]
                self.assertEqual((pending["phase"], pending["launch_possible"]), ("preparing", False))
                self.assertIn("Resume", status["next_action"])
                self.assertEqual(f.destination(), f.f0)
                if when == "changed":
                    f.native.history[f.native.calls[-1]["sessionID"]][-2]["content"] = []
                with patch.object(DirectedStore, "authorize_validation_launch", autospec=True,
                                  side_effect=authorize) as starts:
                    code, outcome = f.command("resume")
                with DirectedStore(GitRepository.open(f.repository.path).layout) as store:
                    old = store.effect(pending["effect_id"])
                    self.assertEqual(old["status"], "abandoned_not_dispatched")
                    self.assertEqual(old["observed"], {"launched": False})
                    if when == "streams":
                        path = store.root / "receipts" / status["batch_id"] / pending["effect_id"]
                        self.assertEqual((path / "stdout").read_bytes(), b"")
                self.assertIsNone(outcome["pending_effect"])
                if when == "changed":
                    self.assertEqual((code, outcome["blocker"]["code"]), (3, "DIRECTED_FINALITY_UNKNOWN"))
                    self.assertEqual((starts.call_count, len(f.native.calls), f.destination()), (0, 1, f.f0))
                    self.assertEqual(f.command("retire", "--run-id", status["batch_id"], "--reason",
                                               "conflicting shutdown evidence")[0], 0)
                else:
                    self.assertEqual((code, len(f.native.calls)), (0, 2), outcome.get("blocker"))
                    self.assertEqual((starts.call_count, outcome["consumption"]["validation_runs"]), (1, 1))
                    self.assertNotEqual(outcome["last_validation"]["receipt_id"], pending["effect_id"])

    def test_loss_after_launch_transition_and_legacy_unknown_never_replay(self):
        for legacy in (False, True):
            with self.subTest(legacy=legacy), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(readiness)
                authorize = DirectedStore.authorize_validation_launch

                def crash(store, batch, effect):
                    authorize(store, batch, effect)
                    if legacy:
                        intent = dict(effect["intent"])
                        del intent["phase"]
                        store.amend_intent(effect, intent)
                    raise RuntimeError("no durable evidence on the far side of the launch boundary")

                with patch.object(DirectedStore, "authorize_validation_launch", crash):
                    self.assertEqual(f.command("run")[0], 6)
                pending = f.command("status")[1]["pending_effect"]
                self.assertTrue(pending["launch_possible"])
                self.assertEqual(pending["phase"], "legacy" if legacy else "launch_possible")
                with patch.object(controller, "execute_recipe", side_effect=AssertionError("replayed")):
                    code, held = f.command("resume")
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VALIDATION_EXIT_LOST"))
                self.assertEqual(held["pending_effect"], pending)
                self.assertEqual(held["consumption"]["validation_runs"], 1)
                self.assertEqual((len(f.native.calls), f.destination()), (1, f.f0))

    def test_controller_timeout_reconciles_cleanup_without_restarting_qualification(self):
        import signal
        import subprocess
        from tempfile import TemporaryDirectory
        from tests.support.directed_fixture import implement

        with DirectedFixture(conflict=False, skip=True) as f, TemporaryDirectory() as private:
            marker = f.root / "lane"
            f.config["validation"]["timeout_seconds"] = 1
            f.config["limits"]["max_validation_runs"] = 2
            f.write_config()
            f.write_profile(slow_lane=str(marker), archive_on_stop=True, actual_exit=1,
                            command_patch=dict(cwd=private + "/repo", environment=dict(HOME=private + "/home"),
                                               exit=-signal.SIGTERM, log=None),
                            receipt_patch=dict(status="HOLD", error="", exit=1, pending=["unit"],
                                               all_selected_commands_green=False))
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(readiness)
            run = subprocess.run

            def inventory(argv, **kwargs):
                if argv[0] == "/bin/ps":
                    return subprocess.CompletedProcess(argv, 0, b"1 1 unrelated\n", b"")
                if argv[0] == "/usr/sbin/lsof":
                    return subprocess.CompletedProcess(argv, 0, b"p1\nn/other\n", b"")
                return run(argv, **kwargs)

            with patch.object(controller, "interrupted_validation_cleanup", return_value=None):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VALIDATION_WRITER_UNKNOWN"))
            receipt = held["last_validation"]
            self.assertIn("validation timed out", receipt["gaps"])
            self.assertEqual(receipt["observed_lane_groups"], [int(marker.read_text())])
            self.assertFalse(receipt["writers_reconciled"])
            self.assertFalse(receipt["execution_complete"])
            self.assertEqual(receipt["exit_code"], 1)

            quiet = controller.Controller.require_quiet

            def edit_during_wait(ctrl, **kwargs):
                quiet(ctrl, **kwargs)
                if not kwargs.get("releasing"):
                    f.repository.write("feature.txt", b"unknown work")

            with (patch.object(subprocess, "run", side_effect=inventory),
                  patch.object(controller.Controller, "require_quiet", edit_during_wait)):
                code, drift = f.command("resume")
            self.assertEqual((code, drift["blocker"]["code"]), (3, "DIRECTED_VALIDATION_DRIFT"))
            self.assertEqual(drift["pending_effect"], held["pending_effect"])
            self.assertEqual(len(f.native.calls), 1)
            f.repository.git("restore", "feature.txt")

            def unchanged(state):
                self.assertIn("validation timed out", state["latest_validation"]["gaps"])
                return implement(state)

            f.native.steps.append(unchanged)
            with (patch.object(subprocess, "run", side_effect=inventory),
                  patch.object(controller, "execute_recipe", side_effect=AssertionError("repeated timeout"))):
                code, stopped = f.command("resume")
            self.assertEqual((code, stopped["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS"))
            self.assertIsNone(stopped["pending_effect"])
            self.assertEqual(stopped["blocker"]["release"]["work"], "stopped")
            self.assertEqual(stopped["consumption"]["validation_runs"], 1)
            self.assertEqual(stopped["last_validation"], receipt)
            self.assertEqual(f.destination(), f.f0)
            with DirectedStore(GitRepository.open(f.repository.path).layout) as journal:
                effect = journal.effect(receipt["receipt_id"])
                self.assertTrue(effect["observed"]["writers_reconciled"])
                self.assertFalse(effect["observed"]["execution_complete"])
                self.assertEqual(effect["observed"]["receipt"], effect["intent"]["validation_receipt"])
            f.write_profile()
            f.native.steps.extend([lambda state: implement(state, changes={"feature.txt": b"repair"}),
                                   readiness, review])
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["consumption"]["validation_runs"], 2)
            self.assertNotEqual(done["last_validation"]["candidate_tree"], receipt["candidate_tree"])
            self.assertEqual([turn["purpose"] for turn in f.batch()["details"]["turns"]],
                             ["readiness", "implement", "implement", "readiness", "final"])

    def test_native_timeout_hands_off_to_repair_with_remaining_budget(self):
        from tests.support.directed_fixture import implement

        with DirectedFixture(conflict=False, skip=True) as f:
            f.config["limits"]["max_validation_runs"] = 2
            f.write_config()
            f.write_profile(command_patch=dict(timeout=True, exit=-15, test_ok=False, ok=False),
                            receipt_patch=dict(exit=1, all_selected_commands_green=False), actual_exit=1)
            self.assertEqual(f.command("init")[0], 1)

            def repair(state):
                prior = state["latest_validation"]
                self.assertEqual(state["budget"]["validation_runs"], 1)
                self.assertFalse(prior["execution_complete"])
                self.assertTrue(prior["writers_reconciled"])
                self.assertEqual(f.destination(), f.f0)
                with DirectedStore(GitRepository.open(f.repository.path).layout) as journal:
                    effect = journal.effect(prior["receipt_id"])
                self.assertEqual(effect["status"], "completed")
                self.assertFalse(effect["observed"]["execution_complete"])
                self.assertEqual(effect["observed"]["receipt"], effect["intent"]["validation_receipt"])
                f.write_profile()
                return implement(state, changes={"feature.txt": b"repair"})

            f.native.steps.extend([readiness, repair, readiness, review])
            quiet = controller.Controller.require_quiet

            def track_after_release(ctrl, **kwargs):
                quiet(ctrl, **kwargs)
                if ctrl.batch["next_operation"] == "validation" and ctrl.details.get("last_validation"):
                    f.repository.git("update-ref", "refs/remotes/origin/backup", f.endpoint)

            with patch.object(controller.Controller, "require_quiet", track_after_release):
                code, done = f.command("run")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(f.repository.text("rev-parse", "refs/remotes/origin/backup"), f.endpoint)
            self.assertEqual(done["consumption"]["validation_runs"], 2)
            turns = f.batch()["details"]["turns"]
            self.assertEqual([turn["purpose"] for turn in turns], ["readiness", "implement", "readiness", "final"])
            self.assertNotEqual(turns[0]["candidate"]["tree"], done["last_validation"]["candidate_tree"])
            self.assertTrue(done["last_validation"]["execution_complete"])

    def test_native_timeout_with_cleanup_is_incomplete_and_charged(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.config["limits"]["max_validation_runs"] = 1
            f.write_config()
            f.write_profile(command_patch=dict(timeout=True, exit=-15, test_ok=False, ok=False),
                            receipt_patch=dict(exit=1, all_selected_commands_green=False), actual_exit=1)
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(readiness)
            code, result = f.command("run")
            self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_BUDGET_EXHAUSTED"))
            self.assertIsNone(result["pending_effect"])
            self.assertEqual(result["blocker"]["release"]["work"], "stopped")
            self.assertEqual(result["operation"], "implement")
            self.assertFalse(result["last_validation"]["execution_complete"])
            self.assertIn("timed out", str(result["last_validation"]["gaps"]))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            code, resumed = f.command("resume")
            self.assertEqual((code, resumed["blocker"]["code"]), (3, "DIRECTED_BUDGET_EXHAUSTED"))
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(f.destination(), f.f0)

    def test_linked_lane_timeout_keeps_the_original_incomplete_receipt(self):
        from forksync.directed import config
        from tests.support.directed_fixture import implement

        with DirectedFixture(conflict=False, skip=True) as f:
            f.write_profile(command_patch=dict(timeout=True, exit=-15, test_ok=False, ok=False),
                            receipt_patch=dict(exit=1, all_selected_commands_green=False), actual_exit=1)
            with patch.object(config, "INSTRUCTIONS", config.LEGACY_INSTRUCTIONS):
                self.assertEqual(f.command("init")[0], 1)
            frozen = f.batch()["authority"]["instructions"]
            f.native.steps.extend([readiness, implement])
            legacy = dict(exit_code=1, execution_complete=False, cleanup_verified=False,
                          gaps=["unit: command execution is incomplete or malformed"])
            def old_identity(repo):
                return {k: v for k, v in current_identity(repo).items() if k != "non_remote_refs_sha256"}

            current_identity = validation.git_identity
            with (patch.object(validation, "extract_archive", return_value=legacy),
                  patch.object(controller, "git_identity", old_identity),
                  patch.object(validation, "git_identity", old_identity)):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VALIDATION_WRITER_UNKNOWN"))
            receipt = held["last_validation"]
            with patch.object(controller, "execute_recipe", side_effect=AssertionError("repeated timeout")):
                f.repository.git("update-ref", "refs/remotes/origin/backup", f.endpoint)
                code, drift = f.command("resume")
                self.assertEqual((code, drift["blocker"]["code"]), (3, "DIRECTED_VALIDATION_DRIFT"))
                self.assertEqual(drift["pending_effect"], held["pending_effect"])
                f.repository.git("update-ref", "-d", "refs/remotes/origin/backup")
                code, result = f.command("resume")
            self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS"))
            self.assertEqual(result["last_validation"], receipt)
            self.assertEqual(f.batch()["authority"]["instructions"], frozen)
            self.assertTrue(read_evidence(f.batch()["details"]["turns"][-1]["prompt"]).startswith(
                read_evidence(frozen["implement"])))
            self.assertFalse(receipt["writers_reconciled"])
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertIsNone(result["pending_effect"])
            with DirectedStore(GitRepository.open(f.repository.path).layout) as journal:
                observed = journal.effect(receipt["receipt_id"])["observed"]
                self.assertEqual(observed["cleanup_archive"], receipt["archive"])
                self.assertTrue(observed["writers_reconciled"])
                self.assertFalse(observed["execution_complete"])
            self.assertEqual(f.destination(), f.f0)

    def test_admission_still_requires_valid_complete_f0(self):
        import json
        from pathlib import Path
        from zipfile import ZipFile

        from forksync.directed.state import digest

        from itertools import product

        for allow, scenario in product((False, True), ("missing", "incomplete", "wrong_source")):
            with self.subTest(allow=allow, scenario=scenario), DirectedFixture() as fixture:
                policy = fixture.config["validation"]["policy"]
                policy["allow_inherited_preexisting"] = allow
                f0, endpoint = policy["reference_receipts"]
                if scenario == "missing":
                    policy["reference_receipts"] = [endpoint]
                elif scenario == "wrong_source":
                    policy["reference_receipts"] = [dict(f0, path=endpoint["path"], sha256=endpoint["sha256"])]
                else:
                    partial = fixture.root / "partial-f0.zip"
                    with ZipFile(f0["path"]) as original, ZipFile(partial, "w") as amended:
                        for name in original.namelist():
                            data = original.read(name)
                            if Path(name).name == "receipt.json":
                                receipt = json.loads(data)
                                receipt["pending"] = ["unfinished-lane"]
                                data = json.dumps(receipt)
                            amended.writestr(name, data)
                    policy["reference_receipts"] = [dict(f0, path=str(partial), sha256=digest(partial.read_bytes()))]
                fixture.write_config()
                before = fixture.repository.text("show-ref")
                code, result = fixture.command("init")
                self.assertEqual(code, 3, result)
                self.assertEqual(result["blocker"]["code"], "DIRECTED_FREEZE_FAILED")
                self.assertEqual(fixture.repository.text("show-ref"), before)
                self.assertEqual(fixture.native_processes, {})

    def test_missing_red_assessment_can_be_corrected_without_revalidation(self):
        first = CASE_IDENTITIES[0]
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.reference(first)
            fixture.write_profile(failures=[first])
            self.assertEqual(fixture.command("init")[0], 1)

            fixture.native.steps.extend([readiness, review])
            code, rejected = fixture.command("run")

            self.assertEqual(code, 3, rejected)
            self.assertEqual(rejected["blocker"]["code"], "DIRECTED_VALIDATION_ASSESSMENT_MISSING")
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertIsNone(rejected["pending_effect"])
            receipt = rejected["last_validation"]["receipt_id"]

            fixture.native.steps.append(
                lambda state: review(state, validation_assessment=ASSESSMENT))
            code, accepted = fixture.command("resume")

            self.assertEqual(code, 0, accepted)
            self.assertNotEqual(fixture.destination(), fixture.f0)
            self.assertEqual(accepted["last_validation"]["receipt_id"], receipt)
            self.assertEqual(accepted["consumption"]["validation_runs"], 1)
            self.assertEqual(len(fixture.native.calls), 3)

    def test_complete_red_requires_policy_reference_and_assessment(self):
        first, second, _ = CASE_IDENTITIES
        for scenario, reference, allow, assessment, blocker in (
            ("permitted", (first,), True, ASSESSMENT, None),
            ("forbidden", (first,), False, ASSESSMENT, "DIRECTED_INHERITED_RED_FORBIDDEN"),
            ("no_reference_red", (), True, ASSESSMENT, "DIRECTED_VALIDATION_REFERENCE_MISSING"),
            ("missing_assessment", (first,), True, None, "DIRECTED_VALIDATION_ASSESSMENT_MISSING"),
        ):
            with self.subTest(scenario=scenario), DirectedFixture(conflict=False, skip=True) as fixture:
                if not allow:
                    fixture.config["validation"]["policy"]["allow_inherited_preexisting"] = False
                fixture.reference(*reference)
                # F0 alone can support inherited red. Endpoint evidence is
                # supplied only for material claims requiring it; the semantic
                # assessment remains the reviewer's responsibility.
                policy = fixture.config["validation"]["policy"]
                policy["reference_receipts"] = [ref for ref in policy["reference_receipts"] if ref["id"] == "f0"]
                fixture.write_config()
                # The scripted reviewer deliberately misclassifies a different
                # failing case here. The gate checks authority and attribution.
                # The next test exercises a reviewer who detects the difference.
                fixture.write_profile(failures=[second])
                self.assertEqual(fixture.command("init")[0], 1)
                self.assertEqual(set(fixture.batch()["authority"]["references"]), {"f0"})

                def assess(state):
                    self.assertIs(state["allow_inherited_preexisting"], allow)
                    return review(state, validation_assessment=assessment)

                fixture.native.steps.extend([readiness, assess])
                code, result = fixture.command("run")
                self.assertEqual(code, 0 if blocker is None else 3, result)
                if blocker:
                    self.assertEqual(result["blocker"]["code"], blocker, result)
                    self.assertEqual(fixture.destination(), fixture.f0)
                else:
                    self.assertNotEqual(fixture.destination(), fixture.f0)
                    self.assertEqual(result["accepted_fork"], fixture.destination())
                validation = result["last_validation"]
                self.assertEqual(validation["exit_code"], 1)
                self.assertTrue(validation["execution_complete"], validation)
                self.assertTrue(validation["writers_reconciled"], validation)
                self.assertIsNotNone(validation["archive"])
                status_code, status = fixture.command("status")
                self.assertEqual(status_code, 0, status)
                self.assertEqual(status["last_validation"]["exit_code"], 1)

    def test_final_reviewer_can_block_unrelated_red_despite_identical_failure_counts(self):
        from zipfile import ZipFile

        first, second, _ = CASE_IDENTITIES
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.reference(first)
            fixture.write_profile(failures=[second])
            self.assertEqual(fixture.command("init")[0], 1)

            def compare(state):
                self.assertEqual(state["review_purpose"], "final")
                with (ZipFile(state["reference_evidence"]["f0"]["archive"]) as baseline,
                      ZipFile(state["latest_validation"]["raw_receipt_ref"]) as candidate):
                    self.assertIn(b"(fail) first", baseline.read("logs/unit.log"))
                    self.assertIn(b"(fail) second", candidate.read("logs/unit.log"))
                return review(state, verdict="hold", validation_assessment="Only the first case failed on F0.")

            fixture.native.steps.extend([readiness, compare])
            code, held = fixture.command("run")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_ACCEPT_HOLD")
            self.assertEqual(held["consumption"]["validation_runs"], 1)
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_incomplete_execution_is_not_eligible_for_final_review(self):
        for patches in (
            {"receipt_patch": {"status": "HOLD", "error": "setup failed"}},
            {"receipt_patch": {"pending": ["unit"]}},
            {"command_patch": {"selection": {"error": "Missing native report"}}},
            {"omit_commands": True},
            {"stop_before_lanes": True},
            {"omit_members": ["receipt"]},
            {"omit_log_member": True},
            {"actual_exit": 1},
            {"receipt_patch": {"recipe_sha256": "a" * 64}},
            {"receipt_patch": {"source": {"head": "a" * 40, "tree": "b" * 40}}},
        ):
            with self.subTest(patches=patches), DirectedFixture(conflict=False, skip=True) as fixture:
                fixture.write_profile(**patches)
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.append(readiness)
                code, result = fixture.command("run")
                self.assertEqual(code, 3, result)
                receipt_patch = patches.get("receipt_patch", {})
                unknown = (patches.get("omit_commands") or patches.get("stop_before_lanes")
                           or patches.get("omit_log_member") or patches.get("omit_members")
                           or "source" in receipt_patch or "recipe_sha256" in receipt_patch
                           or bool(receipt_patch.get("pending")) or "actual_exit" in patches)
                self.assertEqual(result["blocker"]["code"],
                                 "DIRECTED_VALIDATION_WRITER_UNKNOWN" if unknown else "DIRECTED_VALIDATION_INCOMPLETE")
                self.assertEqual(fixture.destination(), fixture.f0)
                self.assertFalse(result["last_validation"]["execution_complete"])
                self.assertTrue(result["last_validation"]["gaps"])
                if unknown:
                    self.assertEqual(result["pending_effect"]["kind"], "validation")
                self.assertEqual(len(fixture.native.calls), 1)

    def test_lost_exit_never_runs_validation_again_or_moves_destination(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(readiness)
            amend = DirectedStore.amend_intent

            def lost_exit(store, effect, intent):
                if effect["kind"] == "validation" and "validation_observation" in intent:
                    self.assertEqual(intent["validation_observation"]["exit_code"], 0)
                    raise RuntimeError("crash before recording child exit")
                return amend(store, effect, intent)

            with patch.object(DirectedStore, "amend_intent", lost_exit):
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

    def test_validation_recovery_materializes_the_same_receipt_without_replaying(self):
        for boundary in ("before receipt", "after receipt"):
            with self.subTest(boundary=boundary), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(readiness)
                prior_ref = []
                amend = DirectedStore.amend_intent

                def crash_before_link(store, effect, intent):
                    if effect["kind"] == "validation" and "validation_receipt" in intent:
                        prior_ref.append(intent["validation_receipt"])
                        raise RuntimeError("crash after storing receipt before updating intent")
                    return amend(store, effect, intent)

                if boundary == "after receipt":
                    fault = patch.object(DirectedStore, "amend_intent", crash_before_link)
                else:
                    fault = patch.object(validation, "receipt_from_observation",
                                         side_effect=RuntimeError("crash after durable execution observation"))
                with fault:
                    code, result = f.command("run")
                self.assertEqual(code, 6, result)
                self.assertEqual(f.destination(), f.f0)
                with DirectedStore(GitRepository.open(f.repository.path).layout) as journal:
                    pending = journal.pending()
                self.assertEqual(pending["kind"], "validation")
                intent = pending["intent"]
                self.assertNotIn("validation_receipt", intent)
                observation = intent["validation_observation"]
                self.assertEqual(observation["exit_code"], 0)
                self.assertTrue(observation["child_gone"])

                # Even if the project overwrites its output, recovery is of
                # the retained exact observation, not a new read or run.
                archive = Path(read_evidence(observation["stdout"]).decode().strip())
                archive.write_bytes(b"later archive")
                (Path(intent["streams"]) / "stdout").write_bytes(b"later stdout")
                (Path(intent["streams"]) / "stderr").write_bytes(b"later stderr")

                def assess(state):
                    self.assertEqual(f.destination(), f.f0)
                    self.assertEqual(state["latest_validation"]["receipt_id"], pending["effect_id"])
                    self.assertEqual(state["budget"]["validation_runs"], 1)
                    return review(state)

                f.native.steps.append(assess)
                with patch.object(controller, "execute_recipe", side_effect=AssertionError("duplicate execution")):
                    code, accepted = f.command("resume")
                self.assertEqual(code, 0, accepted)
                self.assertEqual(accepted["consumption"]["validation_runs"], 1)
                self.assertEqual(len(f.native.calls), 2)
                receipt = accepted["last_validation"]
                self.assertTrue(receipt["execution_complete"])
                self.assertTrue(receipt["writers_reconciled"])
                self.assertEqual(receipt["receipt_id"], pending["effect_id"])
                self.assertEqual(receipt["archive"], observation["archive"])
                self.assertEqual(receipt["stdout"], observation["stdout"])
                self.assertEqual(receipt["stderr"], observation["stderr"])
                if prior_ref:
                    self.assertEqual(f.batch()["details"]["validation_ref"], prior_ref[0])

    def test_tracking_change_during_validation_is_not_a_post_release_push(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(readiness)
            capture = validation.read_emitted_archive

            def change(path):
                f.repository.git("update-ref", "refs/remotes/origin/other", f.endpoint)
                return capture(path)

            with patch.object(validation, "read_emitted_archive", side_effect=change):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VALIDATION_DRIFT"))
            self.assertFalse(held["last_validation"]["execution_complete"])
            self.assertEqual(held["pending_effect"]["kind"], "validation")
            self.assertEqual(f.destination(), f.f0)

    def test_push_after_validation_exit_preserves_proven_result_only(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            remote = f.root / "backup.git"
            f.repository.git("init", "--bare", str(remote))
            f.repository.git("remote", "add", "origin", str(remote))
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])
            with patch.object(validation, "receipt_from_observation", side_effect=RuntimeError("crash")):
                self.assertEqual(f.command("run")[0], 6)
            with DirectedStore(GitRepository.open(f.repository.path).layout) as journal:
                pending = journal.pending()
            f.repository.git("push", "origin", "HEAD:refs/heads/backup")
            self.assertEqual(f.repository.text("rev-parse", "refs/remotes/origin/backup"),
                             pending["intent"]["candidate"]["commit"])
            with patch.object(controller, "execute_recipe", side_effect=AssertionError("duplicate validation")):
                for change, undo in (
                    (("update-ref", "refs/tags/extra", f.endpoint), ("update-ref", "-d", "refs/tags/extra")),
                    (("config", "branch.main.remote", "origin"), ("config", "--unset", "branch.main.remote")),
                ):
                    f.repository.git(*change)
                    code, held = f.command("resume")
                    self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VALIDATION_DRIFT"))
                    self.assertEqual(f.destination(), f.f0)
                    f.repository.git(*undo)
                code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(done["last_validation"]["receipt_id"], pending["effect_id"])
            self.assertEqual(done["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.native.calls), 2)

    def test_validation_observation_recovery_holds_for_drift_or_corrupt_evidence(self):
        for problem, blocker in (("workspace", "DIRECTED_VALIDATION_DRIFT"),
                                 ("retained artifact", "DIRECTED_EVIDENCE_CHANGED")):
            with self.subTest(problem=problem), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(readiness)
                with patch.object(validation, "receipt_from_observation",
                                  side_effect=RuntimeError("crash after durable execution observation")):
                    self.assertEqual(f.command("run")[0], 6)
                with DirectedStore(GitRepository.open(f.repository.path).layout) as journal:
                    pending = journal.pending()
                if problem == "workspace":
                    f.repository.write("feature.txt", b"unknown work after validation\n")
                else:
                    Path(pending["intent"]["validation_observation"]["stdout"]["path"]).write_bytes(b"corrupt")
                with patch.object(controller, "execute_recipe", side_effect=AssertionError("duplicate execution")):
                    code, held = f.command("resume")
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], blocker)
                self.assertEqual(held["pending_effect"]["effect_id"], pending["effect_id"])
                self.assertEqual(held["consumption"]["validation_runs"], 1)
                self.assertEqual(f.destination(), f.f0)
                self.assertEqual(len(f.native.calls), 1)

    def test_interrupted_scope_checks_detached_processes_without_touching_other_work(self):
        import json
        import os
        from subprocess import CompletedProcess
        from tempfile import TemporaryDirectory
        from zipfile import ZipFile
        from forksync.directed.state import digest
        from forksync.outcomes import Hold

        with TemporaryDirectory() as directory:
            root = Path("/tmp") / "isolated-validation-fixture"
            source = dict(head="candidate", tree="tree")
            archive = Path(directory) / "receipt.zip"
            receipt = dict(candidate_commit=source["head"], candidate_tree=source["tree"],
                           recipe_sha256="recipe", exit_code=1, process=dict(pgid=1234))
            intent = dict(cwd=directory, validation_observation=dict(lane_groups=[2345]))
            def prepare(cwd, home):
                with ZipFile(archive, "w") as z:
                    z.writestr("receipt.json", json.dumps(dict(source=source, recipe_sha256="recipe", exit=1)))
                    z.writestr("commands.json", json.dumps([dict(cwd=str(cwd), environment=dict(HOME=str(home)))]))
                receipt["archive"] = dict(path=str(archive.resolve()), sha256=digest(archive.read_bytes()))
            prepare(root / "repo", root / "lane")
            for scenario in ("clear", "detached", "group", "argv", "unavailable", "shared_scope"):
                with self.subTest(scenario=scenario):
                    if scenario == "shared_scope":
                        prepare(Path("/tmp"), Path("/tmp"))
                    def inventory(argv, **kwargs):
                        work = b"8765 8765 /Applications/OtherApp.app/main\n"
                        if argv[0].endswith("/ps"):
                            if scenario == "group":
                                work += b"9999 2345 bun\n"
                            if scenario == "argv":
                                work += f"9988 9988 bun {root}/repo/test.ts\n".encode()
                            return CompletedProcess(argv, 0, work, b"")
                        self.assertIn(str(os.getuid()), argv)
                        files = b"p8765\nfcwd\nn/Users/operator/other-project\n"
                        if scenario == "detached":
                            files += f"p9876\nfcwd\nn{root.resolve()}/repo\n".encode()
                        return CompletedProcess(argv, 1 if scenario == "unavailable" else 0, files, b"")
                    with patch.object(validation.subprocess, "run", side_effect=inventory):
                        if scenario in {"group", "argv", "detached"}:
                            with self.assertRaises(Hold) as error:
                                validation.interrupted_validation_cleanup(intent, receipt)
                            self.assertEqual(error.exception.code, "DIRECTED_VALIDATION_WRITER_UNKNOWN")
                            self.assertNotIn("8765", str(error.exception))
                        elif scenario == "clear":
                            proof = validation.interrupted_validation_cleanup(intent, receipt)
                            self.assertEqual(proof["method"], "private_root_and_process_groups")
                            self.assertEqual(proof["groups"], [1234, 2345])
                        else:
                            self.assertIsNone(validation.interrupted_validation_cleanup(intent, receipt))

    def test_interrupted_first_validation_restarts_only_after_verified_reboot(self):
        from forksync.directed import native

        with DirectedFixture(conflict=False, skip=True) as f:
            f.write_profile(receipt_patch=dict(status="HOLD", exit=1, pending=["later"]),
                            actual_exit=1)
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])
            execute = controller.execute_recipe

            def stopped(ctrl, effect, interrupted, timeout):
                execute(ctrl, effect, interrupted, timeout)
                observed = dict(effect["intent"]["validation_observation"], error="validation interrupted")
                ctrl.store.amend_intent(effect, dict(effect["intent"], validation_observation=observed))
                return validation.receipt_from_observation(ctrl, effect)

            with patch.object(controller, "execute_recipe", side_effect=stopped):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VALIDATION_WRITER_UNKNOWN"))
            receipt = held["last_validation"]
            self.assertEqual(f.destination(), f.f0)

            args = ["--run-id", held["batch_id"], "--confirm-reboot"]
            with patch.object(native, "mac_boot", return_value=dict(boot_time=receipt["created_at"] + 3,
                                                                     boot_session="new")):
                f.repository.write("feature.txt", b"unknown work")
                code, changed = f.command("resume", *args)
                self.assertEqual((code, changed["blocker"]["code"]), (3, "DIRECTED_VALIDATION_DRIFT"))
                self.assertEqual(changed["consumption"]["validation_runs"], 1)
                self.assertEqual(changed["pending_effect"], held["pending_effect"])
                f.repository.git("restore", "feature.txt")

                quiet = controller.Controller.require_quiet

                def change_config(ctrl, **kwargs):
                    quiet(ctrl, **kwargs)
                    if not kwargs.get("releasing"):
                        f.repository.git("config", "branch.main.remote", "changed")

                with patch.object(controller.Controller, "require_quiet", change_config):
                    code, changed = f.command("resume", *args)
                self.assertEqual((code, changed["blocker"]["code"]), (3, "DIRECTED_VALIDATION_DRIFT"))
                self.assertEqual(changed["pending_effect"], held["pending_effect"])
                self.assertEqual(changed["consumption"]["validation_runs"], 1)
                f.repository.git("config", "--unset", "branch.main.remote")
                f.write_profile()
                code, accepted = f.command("resume", *args)
            self.assertEqual(code, 0, accepted)
            self.assertEqual(accepted["consumption"]["validation_runs"], 2)
            self.assertEqual(len(f.native.calls), 2)
            self.assertEqual(accepted["accepted_fork"], receipt["candidate_commit"])
            with DirectedStore(GitRepository.open(f.repository.path).layout) as journal:
                original = journal.effect(receipt["receipt_id"])
                self.assertFalse(original["observed"]["execution_complete"])
                self.assertEqual(original["observed"]["receipt"], original["intent"]["validation_receipt"])

    def test_stop_rechecks_protected_refs_after_quiescence(self):
        from tests.support.directed_fixture import implement

        with DirectedFixture(conflict=False, skip=True) as f:
            f.write_profile(receipt_patch=dict(status="HOLD", error="missing", exit=1, pending=["later"],
                                               all_selected_commands_green=False), actual_exit=1,
                            trace="[unit] starting\n[unit] exit=0 test_ok=True ok=True\nHOLD: missing")
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, implement])
            quiet = controller.Controller.require_quiet

            def drift(ctrl, **kwargs):
                quiet(ctrl, **kwargs)
                if ctrl.batch["next_operation"] == "validation" and ctrl.details.get("last_validation"):
                    f.repository.git("update-ref", "refs/tags/during-wait", f.endpoint)

            with patch.object(controller.Controller, "require_quiet", drift):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VALIDATION_DRIFT"))
            self.assertEqual(held["pending_effect"]["kind"], "validation")
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(f.destination(), f.f0)

    def test_setup_stop_after_checkout_returns_to_repair_without_replaying_work(self):
        from tests.support.directed_fixture import implement
        from forksync.directed.state import unique_json

        with DirectedFixture(conflict=False) as f:
            commands = [("git-init", ["git", "init"]), ("git-fetch", ["git", "fetch"]),
                        ("git-checkout", ["git", "checkout"])]
            error = "Reviewed entrypoint changed: package.json\nReview details retained"
            trace = "Preparing validation\n" + "".join(f"[{label}] starting\n[{label}] exit=0 test_ok=True ok=True\n"
                            for label, _ in commands) + "HOLD: " + error + "\nEvidence copy failed: unavailable"
            f.write_profile(setup_commands=commands, trace=trace, actual_exit=1,
                            receipt_patch=dict(status="HOLD", exit=1, error=error,
                                               pending=["unit"], all_selected_commands_green=False))

            def repair(state):
                prior = state["latest_validation"]
                self.assertEqual(state["budget"]["validation_runs"], 1)
                self.assertEqual(prior["exit_code"], 1)
                self.assertFalse(prior["execution_complete"])
                self.assertEqual(Path(prior["stderr_ref"]).read_text(), trace + "\n")
                with DirectedStore(GitRepository.open(f.repository.path).layout) as journal:
                    effect = journal.effect(prior["receipt_id"])
                self.assertEqual(effect["status"], "completed")
                self.assertTrue(effect["observed"]["writers_reconciled"])
                self.assertFalse(effect["observed"]["execution_complete"])
                original = unique_json(read_evidence(effect["intent"]["validation_receipt"]))
                self.assertFalse(original["writers_reconciled"])
                self.assertEqual(read_evidence(original["archive"]), Path(prior["raw_receipt_ref"]).read_bytes())
                self.assertEqual(f.destination(), f.f0)
                f.write_profile()
                return implement(state, changes={"feature.txt": b"repaired"})

            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([implement, readiness, repair, readiness, review])
            code, result = f.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(result["consumption"]["validation_runs"], 2)
            self.assertTrue(result["last_validation"]["execution_complete"])
            self.assertEqual([turn["purpose"] for turn in f.batch()["details"]["turns"]],
                             ["implement", "readiness", "implement", "readiness", "final"])

    def test_inventory_stop_requires_exact_cleanup_and_returns_only_to_engineering(self):
        from tests.support.directed_fixture import implement

        error = "Baseline exclusion selector no longer matches: browser"
        trace = "[browser-inventory] starting\n[browser-inventory] exit=0 test_ok=True ok=True\nHOLD: " + error
        for scenario in ("reconcile", "unpaired", "cleanup", "overlap"):
            with self.subTest(scenario=scenario), DirectedFixture(conflict=False, skip=True) as f:
                f.write_profile(
                    command_patch=dict(id="browser-inventory", argv=["check", "--list"],
                                       cleanup_errors=["live"] if scenario == "cleanup" else []),
                    receipt_patch=dict(status="HOLD", exit=1, error=error, all_selected_commands_green=False,
                                       pending=["browser", "browser-inventory" if scenario == "overlap" else "later"]),
                    actual_exit=1, trace=("[unknown] starting\n" if scenario == "unpaired" else "") + trace)
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(readiness)
                with patch.object(controller, "reconcile_validation_stop", return_value=False):
                    code, held = f.command("run")
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_VALIDATION_WRITER_UNKNOWN")
                prior = held["last_validation"]
                self.assertFalse(prior["execution_complete"])

                def repair(state):
                    self.assertEqual(state["budget"]["validation_runs"], 1)
                    self.assertEqual(state["latest_validation"]["receipt_id"], prior["receipt_id"])
                    self.assertEqual(state["latest_validation"]["exit_code"], 1)
                    self.assertFalse(state["latest_validation"]["execution_complete"])
                    self.assertEqual(f.destination(), f.f0)
                    f.write_profile()
                    return implement(state, changes={"feature.txt": b"repaired"})

                f.native.steps.extend([repair, readiness, review])
                code, result = f.command("resume")
                if scenario == "reconcile":
                    self.assertEqual(code, 0, result)
                    self.assertEqual(result["consumption"]["validation_runs"], 2)
                    self.assertEqual([t["purpose"] for t in f.batch()["details"]["turns"]],
                                     ["readiness", "implement", "readiness", "final"])
                    self.assertNotEqual(result["last_validation"]["candidate_tree"], prior["candidate_tree"])
                else:
                    self.assertEqual(code, 3, result)
                    self.assertEqual(result["pending_effect"], held["pending_effect"])
                    self.assertEqual(result["last_validation"], prior)
                    self.assertEqual(len(f.native.calls), 1)

    def test_generated_drift_recovers_only_a_proven_stop_before_the_next_command(self):
        from tests.support.directed_fixture import implement

        message = "Native command changed tracked source: generated"
        stopped = "[generated] starting\n[generated] exit=1 test_ok=False ok=False\nHOLD: "
        for problem in (None, "unpaired", "trace_mismatch", "overlap", "cleanup", "bad_log", "live", "drift", "unchanged"):
            with self.subTest(problem=problem), DirectedFixture(conflict=False, skip=True) as f:
                error = message if problem != "trace_mismatch" else message + "-other"
                f.write_profile(
                    command_patch=dict(id="generated", exit=1, test_ok=False, ok=False,
                                       cleanup_errors=["writer"] if problem == "cleanup" else []),
                    receipt_patch=dict(status="HOLD", exit=1, error=error, all_selected_commands_green=False,
                                       pending=["generated" if problem == "overlap" else "later"]),
                    actual_exit=1, corrupt_command_log=problem == "bad_log",
                    trace=("[later] starting\n" if problem == "unpaired" else "") + stopped + message)
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(readiness)
                with patch.object(controller, "reconcile_validation_stop", return_value=False):
                    code, held = f.command("run")
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_VALIDATION_WRITER_UNKNOWN")
                prior = held["last_validation"]

                def repair(state):
                    self.assertEqual(state["latest_validation"]["receipt_id"], prior["receipt_id"])
                    self.assertFalse(state["latest_validation"]["execution_complete"])
                    self.assertEqual(state["latest_validation"]["exit_code"], 1)
                    self.assertEqual(state["budget"]["validation_runs"], 1)
                    self.assertEqual(f.destination(), f.f0)
                    f.write_profile()
                    return implement(state, changes={} if problem == "unchanged" else {"feature.txt": b"regenerated"})

                f.native.steps.extend([repair, readiness, review])
                if problem == "drift":
                    f.repository.git("config", "branch.main.remote", "changed")
                if problem is None:
                    f.repository.git("update-ref", "refs/remotes/origin/backup", f.endpoint)
                if problem == "live":
                    with patch("forksync.directed.validation.group_gone", return_value=False):
                        code, result = f.command("resume")
                else:
                    code, result = f.command("resume")
                if problem is None:
                    self.assertEqual(code, 0, result)
                    self.assertEqual(result["consumption"]["validation_runs"], 2)
                    self.assertNotEqual(result["last_validation"]["candidate_tree"], prior["candidate_tree"])
                    self.assertEqual([t["purpose"] for t in f.batch()["details"]["turns"]],
                                     ["readiness", "implement", "readiness", "final"])
                elif problem == "unchanged":
                    self.assertEqual(code, 3, result)
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_NO_PROGRESS")
                    self.assertEqual(result["consumption"]["validation_runs"], 1)
                    self.assertEqual(f.destination(), f.f0)
                else:
                    self.assertEqual(code, 3, result)
                    self.assertEqual(result["pending_effect"], held["pending_effect"])
                    self.assertEqual(result["last_validation"], prior)
                    if problem == "drift":
                        self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_DRIFT")
                    self.assertEqual(f.destination(), f.f0)
                    self.assertEqual(len(f.native.calls), 1)

    def test_unknown_native_cleanup_keeps_original_effect_and_blocks_retry(self):
        for patches in (
            {"receipt_patch": {"pending": ["later"]}},
            {"command_patch": {"cleanup_errors": ["native lane group still active"]}},
            {"command_patch": {"timeout": True, "exit": -15, "cleanup_errors": ["group still active"]}},
            {"receipt_patch": {"stability_server": {"cleanup_errors": ["server group still active"]}}},
            {"omit_commands": True},
            {"command_patch": {"sha256": "0" * 64}},
            {"corrupt_command_log": True},
        ):
            with self.subTest(patches=patches), DirectedFixture(conflict=False, skip=True) as fixture:
                fixture.write_profile(**patches)
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.append(readiness)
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

    def test_target_evidence_is_not_applicable_unless_explicitly_qualified(self):
        from forksync.directed.state import canonical, read_evidence, write_once

        first, second, _ = CASE_IDENTITIES
        for qualify in (False, True):
            with self.subTest(qualify=qualify), DirectedFixture(conflict=False, skip=True) as fixture:
                policy = fixture.config["validation"]["policy"]
                green_f0 = next(ref for ref in policy["reference_receipts"] if ref["id"] == "f0")
                # The synthetic recipe writes <commit>.zip on every run. Preserve the
                # actual green F0 bytes before generating a red reference for T.
                green_f0 = green_f0 | write_once(fixture.root / "green-f0.zip", read_evidence(green_f0))
                fixture.frozen_references(first, selections={"f0": [first], "endpoint": [first, second],
                                                              "target": [first, second]})
                red_target = next(ref for ref in policy["reference_receipts"] if ref["id"] == "target")
                policy["reference_receipts"] = [green_f0, red_target]
                fixture.write_config()
                if qualify:
                    policy["qualification"]["endpoint_applicable_reference_ids"] = ["target"]
                    fixture.config_path.write_text(canonical(fixture.config))
                fixture.write_profile(failures=[first])
                init_code, initialized = fixture.command("init")
                self.assertEqual(init_code, 1, initialized)

                def assessment(state):
                    self.assertEqual(state["reference_evidence"]["target"]["applicable"], qualify)
                    self.assertEqual(state["reference_evidence"]["f0"]["exit_code"], 0)
                    self.assertEqual(state["reference_evidence"]["target"]["exit_code"], 1)
                    return review(state, validation_assessment=ASSESSMENT)

                fixture.native.steps.extend([readiness, assessment])
                code, result = fixture.command("run")
                self.assertEqual(code, 0 if qualify else 3, result)
                self.assertEqual(result["last_validation"]["exit_code"], 1)
                if qualify:
                    self.assertNotEqual(fixture.destination(), fixture.f0)
                else:
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_REFERENCE_MISSING")
                    self.assertEqual(fixture.destination(), fixture.f0)

    def test_missing_assessment_can_be_corrected_by_replacement_accept_without_revalidation(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.reference(CASE_IDENTITIES[0])
            fixture.write_profile(failures=[CASE_IDENTITIES[0]])
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            code, rejected = fixture.command("run")
            self.assertEqual(code, 3, rejected)
            self.assertEqual(rejected["blocker"]["code"], "DIRECTED_VALIDATION_ASSESSMENT_MISSING")
            self.assertEqual(fixture.batch()["next_operation"], "accept")
            self.assertEqual(fixture.destination(), fixture.f0)

            def corrected(state):
                self.assertEqual(fixture.destination(), fixture.f0)
                self.assertEqual(state["review_purpose"], "final_followup")
                self.assertEqual(state["final_candidate"], rejected["final_candidate"])
                self.assertEqual(state["latest_validation"]["receipt_id"], rejected["last_validation"]["receipt_id"])
                return review(state, validation_assessment=ASSESSMENT)

            fixture.native.steps.append(corrected)
            with patch.object(controller, "execute_recipe", side_effect=AssertionError("unnecessary rerun")):
                code, accepted = fixture.command("resume", "--replace-model", "accept=fixture/replacement-reviewer#max")
            self.assertEqual(code, 0, accepted)
            self.assertEqual(accepted["consumption"]["validation_runs"], 1)
            self.assertEqual(accepted["last_validation"], rejected["last_validation"])
            self.assertEqual(accepted["last_validation"]["exit_code"], 1)
            self.assertEqual(len(fixture.native.calls), 3)
            self.assertNotEqual(fixture.native.calls[-2]["sessionID"], fixture.native.calls[-1]["sessionID"])
            self.assertEqual(fixture.destination(), rejected["final_candidate"]["commit"])
