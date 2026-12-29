import json
import time
import unittest
from unittest.mock import patch

from forksync.directed.config import DirectedConfig
from forksync.directed.state import DirectedStore
from forksync.git_engine import GitRepository
from forksync.outcomes import Hold
from tests.directed.test_findings_loop import FINDING
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


def pending_prompt(fixture):
    with DirectedStore(GitRepository.open(fixture.repository.path).layout) as store:
        return store.pending()["intent"]


class ResourceTests(unittest.TestCase):
    def test_useful_continuations_and_readiness_repairs_spend_one_profile_without_caps(self):
        with DirectedFixture(conflict=False) as fixture:
            del fixture.config["limits"]
            del fixture.config["runtime"]["limits"]["wait_seconds"]
            fixture.write_config()
            code, result = fixture.command("init")
            self.assertEqual(code, 1, result)
            frozen = fixture.batch()["authority"]["config"]
            self.assertEqual(frozen["limits"], dict(max_model_turns=None, max_validation_runs=None,
                                                    max_active_seconds=None))
            self.assertIsNone(frozen["runtime"]["limits"]["wait_seconds"])

            def add_case(state):
                index = len(fixture.native.calls)
                expected = [] if index == 1 else [f"Cover inputs {index} through 14"]
                self.assertEqual(state["remaining_obligations"], expected)
                result, changes = implement(state, changes={
                    f"cases/square-{index}.py": f"assert {index}**2 == {index**2}\n".encode()})
                if index < 14:
                    result.update(status="continue", remaining_obligations=[f"Cover inputs {index + 1} through 14"])
                return result, changes

            missing_cases = iter(range(1, 7))

            def inspect(state):
                self.assertEqual(state["review_purpose"], "readiness")
                self.assertEqual(state["remaining_obligations"], [])
                self.assertIsNone(state["latest_validation"])
                self.assertEqual(state["budget"]["validation_runs"], 0)
                missing = next(missing_cases)
                return review(state, verdict="findings", findings=[dict(
                    FINDING, id=f"case{missing}", owner=f"cases/square-{missing}.py",
                    evidence=f"Missing negative input for case {missing}")])

            def repair(state):
                path = next(item["owner"] for item in state["open_findings"]
                            if b"(-" not in (fixture.repository.path / item["owner"]).read_bytes())
                index = int(path.split("-")[1].split(".")[0])
                return implement(state, changes={path: (fixture.repository.path / path).read_bytes()
                                                  + f"assert (-{index})**2 == {index**2}\n".encode()})

            def final(state):
                self.assertEqual(state["review_purpose"], "final_followup")
                self.assertEqual(state["readiness_review"]["candidate"], state["final_candidate"])
                self.assertEqual(state["latest_validation"]["candidate_commit"], state["final_candidate"]["commit"])
                return review(state, resolved_finding_ids=[item["id"] for item in state["open_findings"]])

            fixture.native.steps.extend([add_case] * 14 + [inspect, repair] * 6 + [readiness, final])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(result["consumption"]["turns"], 28)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            turns = fixture.batch()["details"]["turns"]
            self.assertEqual(len(turns), 28)
            self.assertEqual([turn["role"] for turn in turns[:14]], ["implement"] * 14)
            with DirectedStore(GitRepository.open(fixture.repository.path).layout) as store:
                validations = [store.effect(row[0]) for row in store.db.execute(
                    "SELECT effect_id FROM effects WHERE kind='validation'")]
            validation, = validations
            self.assertEqual(validation["intent"]["candidate"]["commit"], fixture.destination())
            self.assertEqual(validation["observed"]["exit_code"], 0)
            self.assertTrue(validation["observed"]["receipt"]["sha256"])

    def test_null_caps_survive_lost_ack_and_long_observation(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["limits"] = dict(max_model_turns=None, max_validation_runs=None, max_active_seconds=None)
            fixture.config["runtime"]["limits"]["wait_seconds"] = None
            fixture.write_config()
            code, result = fixture.command("init")
            self.assertEqual(code, 1, result)
            fixture.native.steps.extend([readiness, review])
            fixture.native.ack_loss = "delayed"
            self.assertEqual(fixture.command("run")[0], 3)
            original = pending_prompt(fixture)
            offset = 0
            wall, monotonic = time.time, time.monotonic

            from io import StringIO
            progress = StringIO()

            def wait(session, *, deadline_seconds):
                nonlocal offset
                if len(fixture.native.calls) == 2:
                    return 204
                if offset:
                    self.assertIn("last event=", progress.getvalue())
                    self.assertIn("poll=", progress.getvalue())
                self.assertTrue(0 < deadline_seconds <= 1)
                if offset < 1801:
                    offset += 901
                else:
                    fixture.native.delayed()
                return 204

            with patch("sys.stderr", progress), patch.object(fixture.native, "wait", wait), patch("time.time", lambda: wall() + offset), \
                    patch("time.monotonic", lambda: monotonic() + offset):
                code, result = fixture.command("resume")
            self.assertEqual(code, 0, result)
            self.assertIn("ACCEPT waiting", progress.getvalue())
            self.assertNotIn("password", progress.getvalue())
            self.assertIsNone(original["deadline"])
            self.assertGreater(result["consumption"]["active_seconds"], 1800)
            self.assertEqual(result["consumption"]["turns"], 2)
            observed = [call["id"] for call in fixture.native.calls]
            self.assertEqual(observed[0], original["prompt"]["prompt_message_id"])
            self.assertEqual(len(set(observed)), 2)

    def test_omitted_wait_with_count_caps_does_not_expire_mid_turn(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            del fixture.config["runtime"]["limits"]["wait_seconds"]
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            wall, monotonic = time.time, time.monotonic
            offset = 0
            terminal = []

            def wait(session, *, deadline_seconds):
                nonlocal offset
                if offset == 0:
                    terminal.extend(fixture.native.history[session])
                    fixture.native.history[session].clear()
                    offset = 1900
                    raise Hold("poll expired", code="RUNTIME_HTTP_DEADLINE", stage="runtime")
                fixture.native.history[session].extend(terminal)
                terminal.clear()
                return 204

            with patch("time.time", lambda: wall() + offset), patch("time.monotonic", lambda: monotonic() + offset), \
                    patch.object(fixture.native, "wait", wait):
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertGreater(result["consumption"]["active_seconds"], 1800)
            self.assertGreater(fixture.batch()["details"]["turns"][0]["active_seconds"], 1800)

    def test_shorter_turn_restricts_post(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["runtime"]["limits"].update(wait_seconds=10, request_seconds=30)
            fixture.write_config()
            code, result = fixture.command("init")
            self.assertEqual(code, 1, result)
            fixture.native.steps.extend([readiness, review])
            with patch.object(fixture.native, "prompt", wraps=fixture.native.prompt) as post:
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertTrue(0 < post.call_args.kwargs["deadline_seconds"] < 10)

    def test_post_and_wait_use_request_bound(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            with patch.object(fixture.native, "prompt", wraps=fixture.native.prompt) as post, \
                    patch.object(fixture.native, "wait", wraps=fixture.native.wait) as wait:
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            for request in (post, wait):
                self.assertTrue(0 < request.call_args.kwargs["deadline_seconds"] <= 1, request.call_args)

    def test_wait_transport_failure_preserves_pending_prompt(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            failure = Hold("connection failed", code="RUNTIME_HTTP_FAILED", stage="runtime")
            with patch.object(fixture.native, "wait", side_effect=failure):
                code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], failure.code)
            self.assertTrue(pending_prompt(fixture)["sent"])
            self.assertEqual(fixture.command("resume")[0], 0)
            self.assertEqual(len(fixture.native.calls), 2)

    def test_legacy_omission_preserves_frozen_wait_and_expired_admission(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            bounds = fixture.config["runtime"]["limits"]
            bounds["wait_seconds"] = 1800.0
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            del bounds["wait_seconds"]
            fixture.write_config()

            def delay_final(state):
                fixture.native.ack_loss = "delayed"
                return readiness(state)

            fixture.native.steps.extend([delay_final, review])
            code, result = fixture.command("run")
            self.assertEqual(result["blocker"]["code"], "FIXTURE_LOST_ACK")
            original = pending_prompt(fixture)
            self.assertEqual(original["deadline"], original["started_at"] + 1800)
            for changed in (None, 1801):
                bounds["wait_seconds"] = changed
                fixture.write_config()
                code, result = fixture.command("resume")
                self.assertEqual(result["blocker"]["code"], "DIRECTED_CONFIG_DRIFT")
            del bounds["wait_seconds"]
            fixture.write_config()
            with patch("time.time", return_value=original["deadline"] + 1), patch.object(fixture.native, "wait") as wait:
                code, result = fixture.command("resume")
                self.assertEqual(result["blocker"]["code"], "DIRECTED_TURN_UNRESOLVED")
                self.assertEqual(pending_prompt(fixture), original)
                fixture.native.delayed()
                self.assertEqual(fixture.command("resume")[0], 0)
                wait.assert_not_called()
            self.assertEqual(len(fixture.native.calls), 2)

    def test_active_cap_bounds_prompt_but_allows_terminal_reconciliation(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["limits"]["max_active_seconds"] = 60
            del fixture.config["runtime"]["limits"]["wait_seconds"]
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(readiness)
            fixture.native.ack_loss = "admitted"
            self.assertEqual(fixture.command("run")[0], 3)
            intent = pending_prompt(fixture)
            self.assertTrue(0 < intent["deadline"] - intent["started_at"] <= 60)
            with patch("time.time", return_value=intent["deadline"] + 10):
                code, result = fixture.command("resume")
            self.assertEqual(result["blocker"]["code"], "DIRECTED_BUDGET_EXHAUSTED")
            self.assertIsNone(result["pending_effect"])
            self.assertEqual(len(fixture.batch()["details"]["turns"]), 1)
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_shutdown_time_counts_before_validation_admission(self):
        from forksync.directed.controller import Controller

        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["limits"]["max_active_seconds"] = 120
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(readiness)
            close = Controller.close_decisions

            def slow_shutdown(current):
                close(current)
                current.charged_at -= 121

            with patch.object(Controller, "close_decisions", slow_shutdown):
                code, held = fixture.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_BUDGET_EXHAUSTED"))
            self.assertIsNone(held["pending_effect"])
            self.assertEqual(held["consumption"]["validation_runs"], 0)
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_expiry_during_last_receipt_check_cannot_issue_or_strand_a_cas(self):
        from forksync.directed.controller import Controller

        with DirectedFixture(conflict=False, skip=True) as f:
            f.config["limits"]["max_active_seconds"] = 120
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])
            verify = Controller.verified_validation
            update = GitRepository.update_ref_cas
            delayed = []

            def last_check(ctrl, workspace):
                receipt = verify(ctrl, workspace)
                if ctrl.batch["next_operation"] == "promotion" and ctrl.client is None:
                    ctrl.charged_at -= 121
                    delayed.append(receipt["receipt_id"])
                return receipt

            def observe(repo, lock, name, *args, **kwargs):
                self.assertNotEqual(name, "refs/heads/destination", "expired promotion attempted a CAS")
                return update(repo, lock, name, *args, **kwargs)

            with (patch.object(Controller, "verified_validation", last_check),
                  patch.object(GitRepository, "update_ref_cas", observe)):
                for command in ("run", "resume"):
                    code, held = f.command(command)
                    self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_BUDGET_EXHAUSTED"))
                    self.assertGreaterEqual(held["consumption"]["active_seconds"], 120)
                    self.assertIsNone(held["pending_effect"])
                    self.assertEqual((f.destination(), held["accepted_fork"]), (f.f0, f.f0))
            self.assertEqual(delayed, [held["last_validation"]["receipt_id"]])
            self.assertEqual(f.command("retire", "--run-id", held["batch_id"], "--reason", "expired")[0], 0)

    def test_no_full_profile_if_readiness_used_the_last_model_turn(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["limits"]["max_model_turns"] = 1
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(readiness)
            for command in ("run", "resume"):
                code, held = fixture.command(command)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_BUDGET_EXHAUSTED"))
                self.assertEqual(held["consumption"]["turns"], 1)
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertEqual(fixture.destination(), fixture.f0)

    def test_validation_cap_stops_before_second_candidate_run(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["limits"]["max_validation_runs"] = 1
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([
                readiness, lambda state: review(state, verdict="findings", findings=[FINDING]),
                lambda state: implement(state, changes={"feature.txt": b"fixed\n"}), readiness,
            ])
            for command in ("run", "resume"):
                code, result = fixture.command(command)
                self.assertEqual(code, 3, result)
                self.assertEqual(result["blocker"]["code"], "DIRECTED_BUDGET_EXHAUSTED")
                self.assertEqual(result["consumption"]["validation_runs"], 1)
                self.assertEqual(len(fixture.native.calls), 4)

    def test_invalid_limits_fail_closed(self):
        with DirectedFixture() as fixture:
            repository = GitRepository.open(fixture.repository.path)
            for key in ("max_model_turns", "max_validation_runs", "max_active_seconds", "wait_seconds", "request_seconds"):
                invalid = [True, 0, -1, "1", float("inf"), float("nan"), [], {}]
                if key in ("max_model_turns", "max_validation_runs"):
                    invalid.append(1.5)
                if key == "request_seconds":
                    invalid.append(None)
                for value in invalid:
                    with self.subTest(key=key, value=value):
                        data = json.loads(fixture.config_path.read_text())
                        (data if key.startswith("max") else data["runtime"])["limits"][key] = value
                        fixture.config_path.write_text(json.dumps(data))
                        with self.assertRaises(Hold):
                            DirectedConfig.load(fixture.config_path, repository)
                        fixture.write_config()

    def test_expired_active_cap_reconciles_launch_before_new_session(self):
        from forksync.directed import native

        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["limits"]["max_active_seconds"] = 120
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)

            def crash_after_ready(controller, effect, *, recover):
                fixture.start_client(controller, effect, recover=recover)
                raise RuntimeError("crash after runtime readiness")

            with patch.object(native, "start_client", side_effect=crash_after_ready):
                self.assertEqual(fixture.command("run")[0], 6)
            with patch("time.time", return_value=time.time() + 180):
                code, result = fixture.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_BUDGET_EXHAUSTED")
            self.assertIsNone(result["pending_effect"])
            self.assertIn(fixture.batch()["details"]["runtime"]["pid"], fixture.native_processes)
            self.assertFalse(fixture.native.sessions)
            self.assertEqual(result["consumption"]["turns"], 0)
