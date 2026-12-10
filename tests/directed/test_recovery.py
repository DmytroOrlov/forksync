import os
import signal
import unittest
from unittest.mock import patch

from forksync.directed import controller, native
from forksync.git_engine import GitRepository
from tests.support.directed_fixture import DirectedFixture, implement, review


class InjectedCrash(RuntimeError):
    pass


class RecoveryTests(unittest.TestCase):
    def test_lost_ack_waits_for_exact_admission_and_never_reposts(self):
        for delayed in (False, True):
            with self.subTest(delayed=delayed), DirectedFixture(conflict=False, skip=True) as fixture:
                if delayed:
                    fixture.config["runtime"]["limits"].update(wait_seconds=5, request_seconds=0.5)
                    fixture.write_config()
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.append(review)
                fixture.native.ack_loss = "delayed" if delayed else "admitted"
                code, response = fixture.command("run")
                self.assertEqual(code, 3, response)
                self.assertEqual(response["blocker"]["code"], "FIXTURE_LOST_ACK")
                self.assertEqual(response["pending_effect"]["kind"], "prompt")
                self.assertEqual(fixture.destination(), fixture.f0)
                submitted = fixture.native.calls[0]["id"]
                code, response = fixture.command("resume")
                self.assertEqual(code, 3 if delayed else 0, response)
                self.assertEqual([call["id"] for call in fixture.native.calls], [submitted])
                if delayed:
                    self.assertEqual(fixture.destination(), fixture.f0)
                    self.assertEqual(response["pending_effect"]["kind"], "prompt")
                    self.assertEqual(fixture.native.active, {})
                    self.assertIsNotNone(fixture.native.delayed)
                    self.assertEqual(fixture.command("resume")[0], 3)
                    self.assertEqual(len(fixture.native.calls), 1)
                    self.assertEqual(fixture.destination(), fixture.f0)
                else:
                    self.assertEqual(fixture.batch()["details"]["turns"][0]["prompt_message_id"], submitted)
                    self.assertNotEqual(fixture.destination(), fixture.f0)

    def test_interrupt_ack_with_active_writer_neither_checkpoints_nor_restores(self):
        with DirectedFixture() as fixture:
            fixture.config["runtime"]["limits"]["wait_seconds"] = 60
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"interrupted edit\n"}))

            def interrupt():
                session = fixture.native.calls[-1]["sessionID"]
                fixture.native.active[session] = {"type": "busy"}
                os.kill(os.getpid(), signal.SIGUSR1)

            fixture.native.after_post = interrupt
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(fixture.native.interrupts, 1)
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            self.assertEqual(len(fixture.batch()["details"]["checkpoints"]), 1)
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual((fixture.repository.path / "feature.txt").read_bytes(), b"interrupted edit\n")
            instance = fixture.batch()["details"]["runtime"]

            fixture.native.active.clear()
            code, result = fixture.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_INTERRUPTED")
            self.assertEqual(fixture.batch()["details"]["runtime"], instance)
            self.assertEqual(len(fixture.batch()["details"]["checkpoints"]), 2)
            self.assertEqual(len(fixture.native.calls), 1)
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_unknown_work_is_preserved_even_during_a_current_edit(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)

            def add_unknown():
                fixture.repository.write("unknown.txt", b"operator work\x00")
                fixture.repository.write("feature.txt", b"operator replaces native content\n")

            fixture.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"native\n"}))
            fixture.native.after_post = add_unknown
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_UNKNOWN_WORK")
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual((fixture.repository.path / "unknown.txt").read_bytes(), b"operator work\x00")
            self.assertEqual((fixture.repository.path / "feature.txt").read_bytes(), b"operator replaces native content\n")
            self.assertEqual(len(fixture.batch()["details"]["checkpoints"]), 1)

    def test_crash_after_cas_and_exact_old_or_third_ref(self):
        update = GitRepository.update_ref_cas
        for observed in ("new", "old", "third"):
            with self.subTest(observed=observed), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.append(review)
                attempts = []

                def crash(repository, lock, ref, new_commit, expected_old, **kwargs):
                    if ref == "refs/heads/destination":
                        attempts.append((expected_old, new_commit))
                        if observed == "new":
                            outcome = update(repository, lock, ref, new_commit, expected_old, **kwargs)
                            self.assertTrue(outcome.updated)
                        raise InjectedCrash("at destination CAS boundary")
                    return update(repository, lock, ref, new_commit, expected_old, **kwargs)

                with patch.object(GitRepository, "update_ref_cas", crash):
                    code, result = fixture.command("run")
                self.assertEqual(code, 6, result)
                old, new = attempts[0]
                self.assertEqual(old, fixture.f0)
                self.assertEqual(fixture.destination(), new if observed == "new" else old)
                if observed == "third":
                    fixture.repository.git("update-ref", "refs/heads/destination", fixture.target, old)

                def record(repository, lock, ref, new_commit, expected_old, **kwargs):
                    if ref == "refs/heads/destination":
                        attempts.append((expected_old, new_commit))
                    return update(repository, lock, ref, new_commit, expected_old, **kwargs)

                with patch.object(GitRepository, "update_ref_cas", record):
                    code, result = fixture.command("resume")
                self.assertEqual(code, 3 if observed == "third" else 0, result)
                self.assertEqual(fixture.destination(), fixture.target if observed == "third" else new)
                self.assertEqual(len(attempts), 2 if observed == "old" else 1)
                if observed != "third":
                    self.assertEqual(result["accepted_fork"], new)
                    self.assertEqual(result["pending_effect"], None)
                    self.assertEqual(len(fixture.native.calls), 1)

    def test_init_activation_shaping_staging_and_return_reconcile(self):
        for operation in ("destination_init", "draft", "activate", "shape", "checkpoint", "return_checkout"):
            with self.subTest(operation=operation), DirectedFixture() as fixture:
                original = controller.git_step
                injected = False

                def die_after_effect(current, kind):
                    nonlocal injected
                    if kind != operation or injected:
                        return original(current, kind)
                    injected = True
                    if kind == "checkpoint":
                        stage = current.repository.stage_workspace_changes

                        def after_staging(*args, **kwargs):
                            stage(*args, **kwargs)
                            raise InjectedCrash("after staging, before recorded commit")

                        with patch.object(current.repository, "stage_workspace_changes", after_staging):
                            return original(current, kind)
                    with patch.object(current, "complete", side_effect=InjectedCrash("after external Git effect")):
                        return original(current, kind)

                fixture.native.steps.extend([lambda state: implement(state, changes={"feature.txt": b"recovered\n"}), review])
                initializing = operation in controller.INIT_OPERATIONS
                if not initializing:
                    self.assertEqual(fixture.command("init")[0], 1)
                with patch.object(controller, "git_step", die_after_effect):
                    code, result = fixture.command("init" if initializing else "run")
                self.assertEqual(code, 6, result)
                if operation != "return_checkout":
                    self.assertEqual(fixture.destination(), fixture.f0)
                code, result = fixture.command("resume")
                self.assertEqual(code, 0, result)
                self.assertEqual(fixture.repository.text("branch", "--show-current"), "destination")
                self.assertNotEqual(fixture.destination(), fixture.f0)
                self.assertEqual(len(fixture.native.calls), 2)
                self.assertIsNone(result["pending_effect"])

    def test_session_create_and_runtime_launch_reconcile_exact_existing_instance(self):
        for operation in ("runtime_start", "session_create"):
            with self.subTest(operation=operation), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.append(review)
                if operation == "runtime_start":
                    start = fixture.start_client

                    def crash(current, effect, *, recover):
                        start(current, effect, recover=recover)
                        raise InjectedCrash("after ready observation")

                    with patch.object(native, "start_client", side_effect=crash):
                        code, result = fixture.command("run")
                else:
                    fixture.native.after_create = lambda: self.crash()
                    code, result = fixture.command("run")
                    fixture.native.after_create = None
                self.assertEqual(code, 6, result)
                self.assertEqual(fixture.destination(), fixture.f0)
                self.assertEqual(len(fixture.native.calls), 0)
                code, result = fixture.command("resume")
                self.assertEqual(code, 0, result)
                self.assertEqual(len(fixture.native.sessions), 1)
                self.assertEqual(len(fixture.native.calls), 1)

    @staticmethod
    def crash():
        raise InjectedCrash("after session creation")

    def test_budget_and_explicit_model_amendment_survive_restart(self):
        with DirectedFixture() as fixture:
            fixture.config["limits"]["max_model_turns"] = 1
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(lambda state: "plan only")
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["consumption"]["turns"], 1)
            code, result = fixture.command("resume", "--replace-model", "implement=fixture/new-editor#max")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_BUDGET_EXHAUSTED")
            self.assertEqual(result["consumption"]["turns"], 1)
            self.assertEqual(len(fixture.native.calls), 1)
            self.assertEqual(fixture.batch()["details"]["amendments"][0]["new"]["model_id"], "new-editor")
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_config_drift_holds_before_another_dispatch(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            code, result = fixture.command("init")
            self.assertEqual(code, 1, result)
            fixture.config["limits"]["max_model_turns"] += 1
            fixture.write_config()
            code, result = fixture.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_CONFIG_DRIFT")
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertFalse(fixture.native.calls)

    def test_ignored_collision_preserves_operator_bytes_during_activation(self):
        with DirectedFixture(conflict=False) as fixture:
            repository = fixture.repository
            repository.switch("collision", create_from=fixture.endpoint)
            repository.write("node_modules/occupied.txt", b"incoming tracked content\n")
            repository.git("add", "-f", "node_modules/occupied.txt")
            endpoint = repository.commit("force-add ignored path upstream")
            repository.switch("main")
            fixture.config.update(endpoint=endpoint, ultimate_target=endpoint)
            fixture.frozen_references()
            fixture.write_config()
            repository.write("node_modules/occupied.txt", b"operator ignored bytes\x00")
            code, result = fixture.command("init")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "GIT_IGNORED_WORK_COLLISION")
            self.assertEqual(result["pending_effect"]["kind"], "activate")
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual((repository.path / "node_modules/occupied.txt").read_bytes(), b"operator ignored bytes\x00")

    def test_interrupted_accept_restores_only_observed_unprotected_writes(self):
        for unknown in (False, True):
            with self.subTest(unknown=unknown), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)

                def interrupt():
                    if unknown:
                        fixture.repository.write("operator.txt", b"unknown\0")
                    os.kill(os.getpid(), signal.SIGUSR1)

                fixture.native.steps.append(lambda state: (review(state), {"feature.txt": b"review wrote this\n"}))
                fixture.native.after_post = interrupt
                code, result = fixture.command("run")
                self.assertEqual(code, 3, result)
                self.assertEqual(fixture.destination(), fixture.f0)
                if unknown:
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_UNKNOWN_WORK")
                    self.assertEqual((fixture.repository.path / "operator.txt").read_bytes(), b"unknown\0")
                    self.assertEqual((fixture.repository.path / "feature.txt").read_bytes(), b"review wrote this\n")
                else:
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_REVIEW_EDITED")
                    self.assertEqual((fixture.repository.path / "feature.txt").read_bytes(), b"fork\n")

    def test_interrupted_before_post_charges_one_turn_and_uses_new_session_after_amendment(self):
        from copy import deepcopy
        from forksync.directed.state import DirectedStore

        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            amended = deepcopy(fixture.config)
            amended["runtime"]["implement"]["model_id"] = "new-editor"
            qualified = fixture.root / "amended.json"
            from forksync.directed.config import DirectedConfig
            from forksync.directed.state import canonical
            qualified.write_text(canonical(amended))
            config = DirectedConfig.load(qualified, GitRepository.open(fixture.repository.path))
            fixture.qualify_runtime(config.data)
            begin = DirectedStore.begin

            def interrupt_at_intent(store, batch, kind, intent):
                effect = begin(store, batch, kind, intent)
                if kind == "prompt":
                    os.kill(os.getpid(), signal.SIGUSR1)
                return effect

            with patch.object(DirectedStore, "begin", interrupt_at_intent):
                code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_PROMPT_NOT_DISPATCHED")
            self.assertEqual(result["consumption"]["turns"], 1)
            self.assertFalse(fixture.native.calls)
            self.assertEqual(fixture.destination(), fixture.f0)
            old_session, = fixture.native.sessions
            fixture.native.steps.extend([lambda state: implement(state, changes={"feature.txt": b"repaired\n"}), review])
            code, result = fixture.command("resume", "--replace-model", "implement=fixture/new-editor#max")
            self.assertEqual(code, 0, result)
            self.assertEqual(result["consumption"]["turns"], 3)
            self.assertEqual(len(fixture.native.calls), 2)
            self.assertNotEqual(fixture.native.calls[0]["sessionID"], old_session)
            self.assertEqual(fixture.native.sessions[fixture.native.calls[0]["sessionID"]]["model"]["id"], "new-editor")
            self.assertNotEqual(fixture.destination(), fixture.f0)
