import os
import signal
import time
import unittest
from unittest.mock import patch

from forksync.directed import controller, native
from forksync.git_engine import GitRepository
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


class InjectedCrash(RuntimeError):
    pass


class RecoveryTests(unittest.TestCase):
    def test_push_after_terminal_release_preserves_attributed_implementation(self):
        with DirectedFixture() as f:
            remote = f.root / "backup.git"
            f.repository.git("init", "--bare", str(remote))
            f.repository.git("remote", "add", "origin", str(remote))
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([lambda state: implement(state, changes={"feature.txt": b"saved\n"}),
                                   readiness, review])
            with patch.object(f.native, "export_session", side_effect=OSError("export interrupted")):
                code, held = f.command("run")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["pending_effect"]["kind"], "prompt")
            self.assertEqual(held["blocker"]["release"]["work"], "stopped")
            f.repository.git("push", "origin", held["work_branch"])
            code, done = f.command("resume")
            self.assertEqual(code, 0, done.get("blocker"))
            self.assertEqual(len(f.native.calls), 3)
            self.assertEqual(f.repository.text("show", "HEAD:feature.txt"), "saved")

    def test_remote_ref_change_by_active_writer_is_still_refused(self):
        with DirectedFixture(conflict=False) as f:
            self.assertEqual(f.command("init")[0], 1)
            def change(state):
                f.repository.git("update-ref", "refs/remotes/origin/other", f.endpoint)
                return implement(state)
            f.native.steps.append(change)
            code, result = f.command("run")
            self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_GIT_CHANGED"))
            self.assertEqual(f.destination(), f.f0)
            self.assertEqual(result["consumption"]["validation_runs"], 0)

    def test_admitted_terminal_turn_can_be_reconciled_after_deadline(self):
        from forksync.directed.state import DirectedStore
        from forksync.store import RepositoryLock

        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            fixture.native.ack_loss = "admitted"

            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            self.assertEqual(fixture.destination(), fixture.f0)
            submitted = fixture.native.calls[0]["id"]

            with RepositoryLock.acquire(fixture.repository.path) as lock:
                with DirectedStore(lock.layout, lock=lock) as store:
                    effect = store.pending()
                    store.amend_intent(
                        effect,
                        dict(effect["intent"], deadline=time.time() - 1),
                    )

            code, result = fixture.command("resume")
            self.assertEqual(code, 0, result)
            turns = fixture.batch()["details"]["turns"]
            self.assertEqual([turn["purpose"] for turn in turns], ["readiness", "final"])
            self.assertEqual(turns[0]["prompt_message_id"], submitted)
            self.assertEqual([call["id"] for call in fixture.native.calls], [turn["prompt_message_id"] for turn in turns])
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertNotEqual(fixture.destination(), fixture.f0)
            self.assertIsNone(result["pending_effect"])

    def test_lost_ack_waits_for_exact_admission_and_never_reposts(self):
        for delayed in (False, True):
            with self.subTest(delayed=delayed), DirectedFixture(conflict=False, skip=True) as fixture:
                if delayed:
                    fixture.config["runtime"]["limits"].update(wait_seconds=5, request_seconds=0.5)
                    fixture.write_config()
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.extend([readiness, review])
                fixture.native.ack_loss = "delayed" if delayed else "admitted"
                code, response = fixture.command("run")
                self.assertEqual(code, 3, response)
                self.assertEqual(response["blocker"]["code"], "FIXTURE_LOST_ACK")
                self.assertEqual(response["pending_effect"]["kind"], "prompt")
                self.assertEqual(fixture.destination(), fixture.f0)
                submitted = fixture.native.calls[0]["id"]
                code, response = fixture.command("resume")
                self.assertEqual(code, 3 if delayed else 0, response)
                self.assertEqual(sum(call["id"] == submitted for call in fixture.native.calls), 1)
                if delayed:
                    self.assertEqual(response["consumption"]["validation_runs"], 0)
                    self.assertEqual(fixture.destination(), fixture.f0)
                    self.assertEqual(response["pending_effect"]["kind"], "prompt")
                    self.assertEqual(fixture.native.active, {})
                    self.assertIsNotNone(fixture.native.delayed)
                    self.assertEqual(fixture.command("resume")[0], 3)
                    self.assertEqual(len(fixture.native.calls), 1)
                    self.assertEqual(fixture.destination(), fixture.f0)
                else:
                    self.assertEqual(response["consumption"]["validation_runs"], 1)
                    self.assertEqual(len(fixture.native.calls), 2)
                    self.assertEqual(fixture.batch()["details"]["turns"][0]["prompt_message_id"], submitted)
                    self.assertNotEqual(fixture.destination(), fixture.f0)

    def test_retained_interrupt_without_terminal_only_reconciles_read_only(self):
        from forksync.directed.state import DirectedStore

        with DirectedFixture() as fixture:
            fixture.config["runtime"]["limits"]["wait_seconds"] = None
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            edit = b"unfinished edit\n"
            fixture.native.steps.append(lambda state: implement(state, changes={"feature.txt": edit}))

            def interrupt_before_terminal():
                session = fixture.native.calls[-1]["sessionID"]
                # Only the admitted user message is visible after the writer stops.
                del fixture.native.history[session][1:]
                os.kill(os.getpid(), signal.SIGUSR1)

            fixture.native.after_post = interrupt_before_terminal
            code, held = fixture.command("run")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_TURN_UNRESOLVED")
            self.assertEqual(fixture.native.active, {})
            layout = GitRepository.open(fixture.repository.path).layout
            with DirectedStore(layout) as store:
                original = store.pending()
            self.assertTrue(original["intent"]["interrupted"])
            self.assertEqual(held["blocker"]["release"], {"work": "stopped", "runtime": "stopped"})
            prior = fixture.batch()["details"]["runtime"]
            self.assertEqual(fixture.native_processes[prior["pid"]].poll(), 0)
            self.assertIsNone(original["intent"]["deadline"])
            self.assertEqual(original["intent"]["prompt"]["prompt_message_id"], fixture.native.calls[0]["id"])

            with patch.object(fixture.native, "wait", side_effect=AssertionError("ordinary poll after interrupt")) as wait, \
                    patch.object(fixture.native, "messages", wraps=fixture.native.messages) as messages:
                code, resumed = fixture.command("resume")
            wait.assert_not_called()
            messages.assert_called_once()
            self.assertTrue(0 < messages.call_args.kwargs["deadline_seconds"] <= 0.1)
            self.assertEqual(code, 3, resumed)
            self.assertEqual(resumed["blocker"]["code"], "DIRECTED_TURN_UNRESOLVED")
            with DirectedStore(layout) as store:
                recovered = store.pending()
                self.assertEqual(recovered["intent"].pop("reopen")["previous_runtime"], prior)
                self.assertEqual(recovered, original)
            self.assertEqual(fixture.native.interrupts, 1)
            self.assertEqual(len(fixture.native.calls), 1)
            self.assertEqual(len(fixture.batch()["details"]["checkpoints"]), 1)
            self.assertEqual((fixture.repository.path / "feature.txt").read_bytes(), edit)
            self.assertEqual(fixture.destination(), fixture.f0)

    def test_interrupt_ack_with_active_writer_neither_checkpoints_nor_restores(self):
        with DirectedFixture() as fixture:
            fixture.config["runtime"]["limits"]["wait_seconds"] = None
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
            self.assertEqual(result["blocker"]["release"], {"work": "stopped", "runtime": "stopped"})
            self.assertEqual(fixture.native_processes[instance["pid"]].poll(), 0)
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            self.assertEqual(len(fixture.batch()["details"]["checkpoints"]), 1)
            # Completing the explicit previous stop does not continue the
            # migration. A separate resume can read the original terminal
            # record and checkpoint its edits without issuing a new prompt.
            code, result = fixture.command("resume")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_INTERRUPTED")
            self.assertEqual(len(fixture.batch()["details"]["checkpoints"]), 2)
            self.assertEqual(len(fixture.native.calls), 1)
            self.assertEqual(fixture.destination(), fixture.f0)

    @unittest.skip("historical stronger guarantee: an indistinguishable concurrent writer violates exclusive ownership")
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
        from forksync.directed.state import state_directory, write_once

        update = GitRepository.update_ref_cas
        for observed in ("new", "old", "third"):
            with self.subTest(observed=observed), DirectedFixture(conflict=False, skip=True) as fixture:
                if observed == "new":
                    fixture.config["limits"]["max_active_seconds"] = 120
                    fixture.write_config()
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.extend([readiness, review])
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
                with controller.DirectedStore(GitRepository.open(fixture.repository.path).layout) as store:
                    pending = store.pending()
                    code, refused = fixture.command("retire", "--run-id", pending["batch_id"], "--reason", "cancel")
                    self.assertEqual(code, 3, refused)
                    self.assertEqual(store.pending(), pending)
                    self.assertIsNone(store.accepted("fixture"))
                    self.assertTrue(all(p.poll() == 0 for p in fixture.native_processes.values()))
                if observed == "third":
                    fixture.repository.git("update-ref", "refs/heads/destination", fixture.target, old)
                if observed == "new":
                    layout = GitRepository.open(fixture.repository.path).layout
                    write_once(state_directory(layout) / "probes" / "attempts" / "later" / "profile-start.json", b"{}")

                def record(repository, lock, ref, new_commit, expected_old, **kwargs):
                    if ref == "refs/heads/destination":
                        attempts.append((expected_old, new_commit))
                    return update(repository, lock, ref, new_commit, expected_old, **kwargs)

                with patch.object(GitRepository, "update_ref_cas", record):
                    if observed == "new":
                        with patch("time.time", return_value=time.time() + 180):
                            code, result = fixture.command("resume")
                        self.assertGreater(result["consumption"]["active_seconds"], 120)
                    else:
                        code, result = fixture.command("resume")
                self.assertEqual(code, 3 if observed == "third" else 0, result)
                self.assertEqual(fixture.destination(), fixture.target if observed == "third" else new)
                self.assertEqual(len(attempts), 2 if observed == "old" else 1)
                if observed != "third":
                    self.assertEqual(result["accepted_fork"], new)
                    accepted = fixture.batch()
                    self.assertEqual(fixture.command("retire", "--run-id", accepted["batch_id"],
                                                     "--reason", "too late")[0], 3)
                    self.assertEqual(fixture.batch(), accepted)
                    self.assertEqual(result["pending_effect"], None)
                    self.assertEqual(len(fixture.native.calls), 2)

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

                fixture.native.steps.extend([lambda state: implement(state, changes={"feature.txt": b"recovered\n"}),
                                             readiness, review])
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
                self.assertEqual(len(fixture.native.calls), 3)
                self.assertIsNone(result["pending_effect"])

    def test_session_create_and_runtime_launch_reconcile_exact_existing_instance(self):
        for operation in ("runtime_start", "session_create"):
            with self.subTest(operation=operation), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                fixture.native.steps.extend([readiness, review])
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
                self.assertEqual(len(fixture.native.calls), 2)

    def test_session_creation_recovery_and_dispatch_require_exact_permission_readback(self):
        for boundary, injected in (("create", None), ("recover", []), ("dispatch", [
            {"action": "shell", "resource": "*", "effect": "deny"},
        ])):
            with self.subTest(boundary=boundary), DirectedFixture(conflict=False, skip=True) as fixture:
                self.assertEqual(fixture.command("init")[0], 1)
                if boundary == "recover":
                    fixture.native.after_create = self.crash
                    self.assertEqual(fixture.command("run")[0], 6)
                    fixture.native.after_create = None
                get_session = fixture.native.get_session
                reads = 0

                def readback(*args, **kwargs):
                    nonlocal reads
                    session = dict(get_session(*args, **kwargs))
                    reads += 1
                    if boundary != "dispatch" or reads == 2:
                        if injected is None:
                            session.pop("permissions")
                        else:
                            session["permissions"] = injected
                    return session

                with patch.object(fixture.native, "get_session", side_effect=readback):
                    code, result = fixture.command("resume" if boundary == "recover" else "run")
                self.assertEqual(code, 3, result)
                self.assertEqual(result["blocker"]["code"], "RUNTIME_PERMISSION_MODEL")
                self.assertEqual(result["pending_effect"]["kind"], "prompt" if boundary == "dispatch" else "session_create")
                self.assertEqual(fixture.native.calls, [])
                self.assertEqual(fixture.destination(), fixture.f0)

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

    def test_interrupted_accept_preserves_unexpected_writes(self):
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
                self.assertEqual(result["blocker"]["code"], "DIRECTED_REVIEW_EDITED")
                if unknown:
                    self.assertEqual((fixture.repository.path / "operator.txt").read_bytes(), b"unknown\0")
                self.assertEqual((fixture.repository.path / "feature.txt").read_bytes(), b"review wrote this\n")

    def test_interrupted_before_post_charges_one_turn_and_uses_new_session_after_amendment(self):
        from forksync.directed.state import DirectedStore

        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            begin = DirectedStore.begin

            def interrupt_at_intent(store, batch, kind, intent):
                effect = begin(store, batch, kind, intent)
                if kind == "prompt":
                    os.kill(os.getpid(), signal.SIGUSR1)
                return effect

            note = fixture.root / "context.md"
            note.write_text("check the original assertions")
            with patch.object(DirectedStore, "begin", interrupt_at_intent):
                code, result = fixture.command("resume", "--engineering-context", str(note))
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_PROMPT_NOT_DISPATCHED")
            self.assertEqual(result["consumption"]["turns"], 1)
            self.assertFalse(fixture.native.calls)
            self.assertEqual(fixture.destination(), fixture.f0)
            old_session, = fixture.native.sessions
            fixture.native.steps.extend([lambda state: implement(state, changes={"feature.txt": b"repaired\n"}),
                                         readiness, review])
            code, result = fixture.command("resume", "--replace-model", "implement=fixture/new-editor#max")
            self.assertEqual(code, 0, result)
            self.assertEqual(result["consumption"]["turns"], 4)
            self.assertEqual(len(fixture.native.calls), 3)
            self.assertTrue(fixture.batch()["details"]["turns"][0]["manifest"]["engineering_context"])
            self.assertNotEqual(fixture.native.calls[0]["sessionID"], old_session)
            self.assertEqual(fixture.native.sessions[fixture.native.calls[0]["sessionID"]]["model"]["id"], "new-editor")
            self.assertNotEqual(fixture.destination(), fixture.f0)

    def test_effect_after_terminal_snapshot_is_not_attributed(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"native\n"}))

            def late_write():
                fixture.repository.write("unknown.txt", b"operator work\0")
                fixture.repository.write("feature.txt", b"operator replaces native content\n")

            fixture.native.after_export = late_write
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_UNKNOWN_WORK")
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            self.assertEqual((fixture.repository.path / "unknown.txt").read_bytes(), b"operator work\0")
            self.assertEqual((fixture.repository.path / "feature.txt").read_bytes(), b"operator replaces native content\n")
            self.assertEqual(len(fixture.batch()["details"]["checkpoints"]), 1)

    def test_admitted_shell_writer_can_rename_delete_and_change_mode(self):
        with DirectedFixture(conflict=False) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)

            def shell_changes(state):
                checkout = fixture.repository.path
                (checkout / "upstream.txt").unlink()
                (checkout / "feature.txt").rename(checkout / "runner.sh")
                (checkout / "runner.sh").chmod(0o755)
                return implement(state)

            fixture.native.steps.extend([shell_changes, readiness, review])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            final = fixture.destination()
            self.assertNotEqual(final, fixture.f0)
            self.assertIn("100755", fixture.repository.text("ls-tree", final, "runner.sh"))
            self.assertEqual(fixture.repository.text("show", f"{final}:runner.sh"), "fork")
            self.assertEqual(fixture.repository.text("ls-tree", final, "upstream.txt", "feature.txt"), "")

    def test_resume_uses_frozen_reference_copies_after_originals_removed(self):
        from pathlib import Path

        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            for reference in fixture.config["validation"]["policy"]["reference_receipts"]:
                Path(reference["path"]).unlink()
            fixture.native.steps.extend([readiness, review])
            code, result = fixture.command("resume")
            self.assertEqual(code, 0, result)
            self.assertNotEqual(fixture.destination(), fixture.f0)

    def test_lost_runtime_without_quiescence_proof_cannot_be_replaced(self):
        from pathlib import Path
        from forksync.directed.state import canonical, write_once

        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(readiness)
            fixture.native.ack_loss = "admitted"
            code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            old = fixture.batch()["details"]["runtime"]
            fixture.stop_process(fixture.native_processes[old["pid"]])
            write_once(Path(old["root"]) / "stopped.json", canonical({"status": "unreconciled"}).encode())
            with patch.object(native, "start_client", side_effect=AssertionError("replacement writer")):
                code, resumed = fixture.command("resume")
            self.assertEqual(code, 3, resumed)
            self.assertEqual(resumed["blocker"]["code"], "DIRECTED_RUNTIME_UNRECONCILED")
            self.assertEqual(resumed["pending_effect"], result["pending_effect"])
            self.assertEqual(len(fixture.native.calls), 1)
            self.assertEqual(fixture.destination(), fixture.f0)

    def recorded_launch(self, f):
        """Real launch receipts around ScriptedNative, with no supervisor shutdown."""
        from pathlib import Path
        from forksync.directed.state import canonical, write_once

        def launch(current, effect, *, recover):
            root = Path(effect["intent"]["root"])
            directory = root / effect["effect_id"]
            evidence = write_once(directory / "launch.json", canonical(dict(
                authority=current.authority, authority_sha256=current.batch["authority_sha256"],
                checkout=str(current.repository.checkout), instance_root=str(root))).encode())
            current.store.amend_intent(effect, dict(effect["intent"], launch=evidence, launch_requested=time.time()))
            client, record = f.start_client(current, effect, recover=recover)
            record.update(launch_directory=str(directory), launch_sha256=evidence["sha256"],
                          credential=dict(path=str(root / "password")), version="9.8.7")
            write_once(directory / "ready.json", canonical(record).encode())
            current.store.amend_intent(effect, dict(effect["intent"], runtime=record))
            return client, record

        return patch.object(native, "start_client", side_effect=launch)

    def test_completed_turns_survive_runtime_exit_and_reboot_after_validation_stop(self):
        from pathlib import Path
        from forksync.directed.state import DirectedStore, canonical, write_once

        with DirectedFixture(conflict=False) as f:
            self.assertEqual(f.command("init")[0], 1)
            error = "Unexpected project prerequisite"
            f.write_profile(receipt_patch=dict(status="HOLD", error=error, exit=2, pending=["later"],
                                               all_selected_commands_green=False), actual_exit=2,
                            trace="[unit] starting\n[unit] exit=0 test_ok=True ok=True\nHOLD: " + error)
            f.native.steps.extend([implement, readiness])
            # Reproduce the historical journal. Before the stop barrier the
            # server was still alive during validation and could exit afterward.
            with (self.recorded_launch(f), patch.object(controller, "reconcile_validation_stop", return_value=False),
                  patch.object(controller.Controller, "close_decisions", controller.Controller.fresh_decisions)):
                code, held = f.command("run")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_VALIDATION_WRITER_UNKNOWN"))
            old = f.batch()["details"]["runtime"]
            f.stop_process(f.native_processes[old["pid"]])
            stopped = Path(old["launch_directory"]) / "stopped.json"
            write_once(stopped, canonical(dict(status="unreconciled", exit_code=143,
                                               launch_sha256=old["launch_sha256"])).encode())
            with patch.object(native, "mac_boot", return_value=dict(boot_time=time.time() - 300)):
                code, unresolved = f.command("resume")
            self.assertEqual((code, unresolved["blocker"]["code"]), (3, "DIRECTED_RUNTIME_UNRECONCILED"))
            self.assertEqual(unresolved["pending_effect"], held["pending_effect"])
            self.assertEqual(len(f.native.calls), 2)

            def repair(state):
                self.assertEqual(state["latest_validation"]["exit_code"], 2)
                self.assertEqual(state["budget"]["validation_runs"], 1)
                f.write_profile()
                return implement(state, changes={"feature.txt": b"repaired"})

            f.native.steps.extend([repair, readiness, review])
            with patch.object(native, "mac_boot", return_value=dict(boot_time=time.time() + 10, boot_session="next")):
                code, result = f.command("resume")
            self.assertEqual(code, 0, result)
            self.assertEqual(len(f.native.calls), 5)
            self.assertEqual(result["consumption"]["validation_runs"], 2)
            with DirectedStore(GitRepository.open(f.repository.path).layout) as journal:
                original = journal.effect(held["last_validation"]["receipt_id"])
                self.assertEqual(original["observed"]["exit_code"], 2)
                self.assertEqual(original["observed"]["runtime_reboot"]["exit_code"], 143)
                self.assertIn(old, journal.batch()["details"]["runtime_history"])

    def interrupted_generation(self, f, path="feature.txt"):
        f.config["runtime"]["limits"]["wait_seconds"] = None
        f.write_config()
        self.assertEqual(f.command("init")[0], 1)
        f.native.steps.append(lambda state: implement(state, changes={path: b"edit\n"}))

        def acknowledge():
            f.native.calls[0]["time"] = {"created": int(time.time() * 1000)}

        f.native.after_post = acknowledge
        with self.recorded_launch(f), patch.object(
                native, "observe_directed", side_effect=native.Hold("lost", code="LOST", stage="fixture")):
            code, held = f.command("run")
        self.assertEqual(code, 3, held)
        old = f.batch()["details"]["runtime"]
        f.stop_process(f.native_processes[old["pid"]])
        f.stack.enter_context(patch.object(f.native, "wait", side_effect=AssertionError("wait after reboot")))
        f.stack.enter_context(patch.object(native, "mac_boot", return_value=dict(
            boot_time=time.time() + 10, boot_session="next")))
        return ("--run-id", held["batch_id"], "--recover-prompt", held["pending_effect"]["effect_id"],
                "--confirm-reboot")

    def test_reboot_adopts_ready_successor_then_only_checkpoints_original_prompt(self):
        from forksync.directed.state import DirectedStore
        with DirectedFixture() as f:
            args = self.interrupted_generation(f)
            old = f.batch()["details"]["runtime"]

            def crash(current, effect, *, recover):
                f.start_client(current, effect, recover=recover)
                raise InjectedCrash("ready before adoption")

            with patch.object(native, "start_client", side_effect=crash):
                self.assertEqual(f.command("resume", *args)[0], 6)
            self.assertEqual(f.batch()["details"]["runtime"], old)
            with DirectedStore(GitRepository.open(f.repository.path).layout) as store:
                successor = store.pending()["intent"]["reopen"]["runtime"]
            with patch.object(f.native, "running_jobs", return_value=["busy"]):
                code, held = f.command("resume", *args)
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_WRITER_ACTIVE")
                self.assertEqual(len(f.batch()["details"]["checkpoints"]), 1)
            self.assertEqual(f.batch()["details"]["runtime"], successor)
            self.assertEqual(successor["database"], old["database"])
            with patch.object(controller, "git_step", side_effect=InjectedCrash("before checkpoint")):
                self.assertEqual(f.command("resume", *args)[0], 6)
            code, result = f.command("resume", *args)
            self.assertEqual(code, 1, result)
            self.assertEqual(result["operation"], "shape")
            self.assertEqual(f.command("resume", *args)[0], 3)
            self.assertEqual(len(f.batch()["details"]["checkpoints"]), 2)
            self.assertEqual(len(f.native_processes), 2)
            self.assertEqual((len(f.native.calls), f.native.interrupts, result["consumption"]["validation_runs"]), (1, 0, 0))
            self.assertEqual(f.destination(), f.f0)

    def test_reboot_preserves_protected_edit_without_checkpoint(self):
        with DirectedFixture() as f:
            args = self.interrupted_generation(f, "docs/contract.md")
            code, held = f.command("resume", *args)
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_PROTECTED_PATH")
            self.assertEqual((f.repository.path / "docs/contract.md").read_bytes(), b"edit\n")
            self.assertEqual(len(f.batch()["details"]["checkpoints"]), 1)
            self.assertEqual((len(f.native.calls), f.native.interrupts, held["consumption"]["validation_runs"]), (1, 0, 0))
            self.assertEqual(f.destination(), f.f0)

    def test_reboot_requires_exact_generation_confirmation_and_bounded_terminal(self):
        from pathlib import Path
        from forksync.directed.state import DirectedStore
        attach, profile = native.reattach, native.launch_profile
        with DirectedFixture() as f:
            args = self.interrupted_generation(f)
            with patch.object(native, "reattach", side_effect=attach):
                self.assertEqual(f.command("status")[1]["activity"]["unavailable_reason"], "RUNTIME_PROCESS_UNVERIFIED")
                self.assertEqual(f.command("resume", *args[:-1])[0], 3)
            with patch.object(native, "start_client", side_effect=AssertionError("unexpected launch")):
                for invalid in (args[:3] + ("foreign",), args + ("--engineering-context", str(f.profile)),
                                args + ("--replace-model", "implement=fixture/editor#max")):
                    self.assertEqual(f.command("resume", *invalid)[0], 3)
                with patch.object(native, "mac_boot", return_value=dict(boot_time=time.time() - 300)):
                    self.assertEqual(f.command("resume", *args)[1]["blocker"]["code"], "DIRECTED_BOOT_UNKNOWN")
                with patch.object(native, "_gone", return_value=False):
                    self.assertEqual(f.command("resume", *args)[0], 3)
                with patch.object(native, "launch_profile", return_value={}):
                    self.assertEqual(f.command("resume", *args)[0], 3)
                ready = Path(f.batch()["details"]["runtime"]["launch_directory"]) / "ready.json"
                stop = ready.with_name("stop.json")
                stop.write_bytes(b"{}")
                self.assertEqual(f.command("resume", *args)[1]["blocker"]["code"], "DIRECTED_RUNTIME_UNRECONCILED")
                stop.unlink()
                original = ready.read_bytes()
                ready.write_bytes(b"{}")
                with patch.object(native, "launch_profile", side_effect=profile):
                    self.assertEqual(f.command("resume", *args)[0], 3)
                ready.write_bytes(original)
            session = f.native.calls[0]["sessionID"]
            del f.native.history[session][1:]
            for command in (args, ()):
                code, held = f.command("resume", *command)
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_TURN_UNRESOLVED")
            with DirectedStore(GitRepository.open(f.repository.path).layout) as store:
                self.assertNotIn("interrupted", store.pending()["intent"])
            self.assertEqual(f.command("retire", "--run-id", args[1], "--reason", "pending")[0], 3)
            f.repository.write("feature.txt", b"other\n")
            self.assertEqual(f.command("resume", *args)[1]["blocker"]["code"], "DIRECTED_UNKNOWN_WORK")
            self.assertEqual(len(f.batch()["details"]["checkpoints"]), 1)
            self.assertEqual((len(f.native.calls), f.native.interrupts, held["consumption"]["validation_runs"]), (1, 0, 0))
            self.assertEqual(f.destination(), f.f0)

    def test_verified_runtime_stop_resumes_original_pending_turn_with_retained_database(self):
        from contextlib import closing
        import json
        from pathlib import Path
        import sqlite3

        from forksync.directed.state import DirectedStore
        from tests.support.directed_fixture import ScriptedNative

        with DirectedFixture(conflict=False, skip=True, observe_database=True) as fixture:
            database = fixture.root / "session-history.db"
            database.touch()
            fixture.config["runtime"]["profile"]["database"] = str(database)
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)

            def lose_final_ack(state):
                fixture.native.ack_loss = "admitted"
                return readiness(state)

            fixture.native.steps.extend([lose_final_ack, review])
            code, held = fixture.command("run")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["pending_effect"]["kind"], "prompt")
            batch = fixture.batch()
            old = batch["details"]["runtime"]
            readiness_runtime, = batch["details"]["runtime_history"]
            sessions = batch["details"]["session_history"]
            self.assertEqual(Path(old["database"]), database)
            with closing(sqlite3.connect(database)) as connection:
                with connection:
                    connection.execute("CREATE TABLE original_session (session TEXT, history TEXT)")
                    session, = sessions
                    connection.execute("INSERT INTO original_session VALUES (?, ?)", (
                        json.dumps(fixture.native.sessions[session]), json.dumps(fixture.native.history[session]),
                    ))
            fixture.stop_client(old, None, sessions)
            self.assertTrue(native.runtime_stopped(old, sessions))
            with DirectedStore(GitRepository.open(fixture.repository.path).layout) as store:
                original = store.pending()

            reopened = ScriptedNative(fixture.repository)

            def recover(current, effect, *, recover):
                self.assertTrue(recover)
                _, record = fixture.start_client(current, effect, recover=recover)
                self.assertEqual(record["database"], str(database))
                with closing(sqlite3.connect(record["database"])) as connection:
                    identity, history = connection.execute("SELECT session, history FROM original_session").fetchone()
                reopened.sessions[session] = json.loads(identity)
                reopened.history[session] = json.loads(history)
                return reopened, record

            # The successor can already hold the selected DB when the controller
            # dies after its readiness was journaled, before replacing the old
            # runtime record. Historical stop proof must not mean no DB holder now.
            def crash_after_ready(current, effect, *, recover):
                fixture.start_client(current, effect, recover=recover)
                raise InjectedCrash("after successor readiness, before adopting its identity")

            with database.open("rb"):
                with patch.object(native, "start_client", side_effect=crash_after_ready):
                    code, crashed = fixture.command("resume")
                self.assertEqual(code, 6, crashed)
                self.assertEqual(fixture.destination(), fixture.f0)
                self.assertEqual(fixture.batch()["details"]["runtime"], old)
                with DirectedStore(GitRepository.open(fixture.repository.path).layout) as store:
                    successor = store.pending()["intent"]["reopen"]["runtime"]
                self.assertNotEqual(successor["pid"], old["pid"])
                self.assertIsNone(fixture.native_processes[successor["pid"]].poll())
                with patch.object(native, "start_client", side_effect=recover):
                    code, accepted = fixture.command("resume")
            self.assertEqual(code, 0, accepted)
            self.assertEqual(len(fixture.native_processes), 3)
            self.assertTrue(all(p.poll() == 0 for p in fixture.native_processes.values()))
            self.assertIsNone(accepted["pending_effect"])
            self.assertNotEqual(fixture.destination(), fixture.f0)
            self.assertEqual(len(fixture.native.calls), 2)
            self.assertEqual(reopened.calls, [])
            details = fixture.batch()["details"]
            self.assertEqual(details["runtime_history"], [readiness_runtime, old])
            self.assertEqual(details["runtime"], successor)
            self.assertEqual(details["runtime"]["database"], str(database))
            self.assertNotEqual(details["runtime"]["pid"], old["pid"])
            with DirectedStore(GitRepository.open(fixture.repository.path).layout) as store:
                completed = store.effect(original["effect_id"])
            self.assertEqual(completed["status"], "completed")
            for key in ("prompt", "deadline", "invocation"):
                self.assertEqual(completed["intent"][key], original["intent"][key])

class ContinuationTests(unittest.TestCase):
    def test_new_context_after_readiness_requires_reassessment_before_first_profile(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(readiness)
            with patch.object(controller.Controller, "validation", side_effect=InjectedCrash("before launch")):
                self.assertEqual(f.command("run")[0], 6)
            batch = f.batch()
            self.assertEqual(batch["next_operation"], "validation")
            self.assertEqual(batch["details"]["consumption"]["validation_runs"], 0)
            candidate = batch["details"]["final_candidate"]

            note = f.root / "note.md"
            note.write_text("Check the existing negative control for the fork.")

            def reassess(state):
                self.assertEqual(state["final_candidate"], candidate)
                self.assertIsNone(state["latest_validation"])
                self.assertTrue(state["engineering_context"])
                return readiness(state)

            f.native.steps.extend([implement, reassess, review])
            code, result = f.command("resume", "--engineering-context", str(note))
            self.assertEqual(code, 0, result)
            turns = f.batch()["details"]["turns"]
            self.assertEqual([turn["purpose"] for turn in turns], ["readiness", "implement", "readiness", "final"])
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(f.destination(), candidate["commit"])

    def test_context_at_promotion_reconciles_tip_first(self):
        for performed in (True, False):
            with self.subTest(performed=performed), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([readiness, review])
                update = GitRepository.update_ref_cas

                def crash(repo, lock, ref, new, old, **kwargs):
                    if ref == "refs/heads/destination":
                        if performed:
                            self.assertTrue(update(repo, lock, ref, new, old, **kwargs).updated)
                        raise InjectedCrash("CAS boundary")
                    return update(repo, lock, ref, new, old, **kwargs)

                with patch.object(GitRepository, "update_ref_cas", crash):
                    self.assertEqual(f.command("run")[0], 6)
                tip = f.destination()
                note = f.root / "context.md"
                note.write_text("reassess the existing evidence")
                if not performed:
                    f.native.steps.extend([implement, review])
                code, result = f.command("resume", "--engineering-context", str(note))
                self.assertEqual(code, 3 if performed else 0, result)
                self.assertEqual(f.batch()["status"], "accepted")
                self.assertEqual(f.batch()["details"]["consumption"]["validation_runs"], 1)
                self.assertEqual(len(f.native.calls), 2 if performed else 4)
                self.assertNotEqual(f.destination(), f.f0)
                if performed:
                    self.assertEqual(f.destination(), tip)
                    self.assertNotIn("engineering_context", f.batch()["details"])

    def test_large_pending_export_then_context_before_validation(self):
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import json
        from pathlib import Path
        from threading import Thread
        from forksync.runtime.native import NativeHTTPClient

        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            note = f.root / "note.md"
            note.write_text("Recheck the drawer")
            args = ("--engineering-context", str(note))
            def reassess(state):
                self.assertEqual(state["budget"]["validation_runs"], 0)
                self.assertEqual(Path(state["engineering_context"][0]).read_text(), note.read_text())
                self.assertEqual((f.repository.path / "feature.txt").read_text(), "resolved")
                return implement(state)

            f.native.steps.extend([
                lambda s: implement(s, changes={"feature.txt": b"resolved"}), reassess, readiness, review,
            ])
            original = f.native.export_session
            class Handler(BaseHTTPRequestHandler):
                def log_message(self, *args):
                    pass

                def do_GET(self):
                    self.send_response(200)
                    self.send_header("Content-Length", str(len(self.server.body) + self.server.missing))
                    self.end_headers()
                    self.wfile.write(self.server.body)

            from contextlib import ExitStack
            with HTTPServer(("127.0.0.1", 0), Handler) as server, ExitStack() as cleanup:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()
                cleanup.callback(thread.join)
                cleanup.callback(server.shutdown)
                client = NativeHTTPClient(password="fixture", port=server.server_port, deadline_seconds=5,
                                          max_response_bytes=2**21)
                client.export_directory = f.root
                server.missing = 0
                def large(session):
                    payload = original(session)
                    payload["info"] = dict(f.native.sessions[session], title="x" * 2200000)
                    server.body = json.dumps({"data": payload}).encode()
                    return client.request("GET", "/api/experimental/session/" + session + "/export")
                with patch.object(f.native, "export_session", side_effect=large):
                    code, held = f.command("run")
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "RUNTIME_RESPONSE_TOO_LARGE")
                body = server.body
                with patch.object(f.native, "export_session", side_effect=client.export_session):
                    # A different dispatch may be reread. Partially matching
                    # identities are contradictions, covered in DecisionIntegrity.
                    wrong = json.loads(body)
                    wrong["data"]["messages"] = [dict(type="user", id="msg_unrelated")]
                    for bad, missing in [(json.dumps(wrong).encode(), 0), (body, 5), (b'{"data":1,"data":2}', 0)]:
                        server.body, server.missing = bad, missing
                        code, stopped = f.command("resume", *args)
                        self.assertEqual(code, 3, stopped)
                        self.assertEqual(stopped["pending_effect"], held["pending_effect"])
                        self.assertEqual(len(f.native.calls), 1)
                    server.body = body
                    f.native.ack_loss = "admitted"
                    code, lost = f.command("resume", *args)
                    self.assertEqual(code, 3, lost)
                    self.assertEqual(lost["blocker"]["code"], "FIXTURE_LOST_ACK")
            code, done = f.command("resume", *args)
            self.assertEqual(code, 0, done)
            turns = f.batch()["details"]["turns"]
            self.assertEqual([t["purpose"] for t in turns], ["implement", "implement", "readiness", "final"])
            self.assertEqual(turns[0]["result"]["status"], "ready_for_acceptance")
            self.assertGreater(Path(turns[0]["export"]["path"]).stat().st_size, 2**21)
            for turn in turns[2:]:
                self.assertEqual(turns[1]["manifest"]["engineering_context"], turn["manifest"]["engineering_context"])
            self.assertEqual(len(f.native.calls), 4)
            self.assertEqual(f.command("resume", *args)[0], 0)
            self.assertEqual(len(f.native.calls), 4)
            note.write_text("New evidence cannot amend an accepted batch")
            self.assertEqual(f.command("resume", *args)[0], 3)
