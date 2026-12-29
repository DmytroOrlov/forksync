"""Live status is useful during long effects without making release claims."""

import os
import signal
import sqlite3
import time
import unittest
from unittest.mock import patch

from forksync.directed import controller
from forksync.directed.state import DirectedStore
from forksync.git_engine import GitRepository
from forksync.outcomes import Hold
from forksync.store import RepositoryLock
from tests.support.directed_fixture import DirectedFixture, implement, readiness


class StatusActivityTests(unittest.TestCase):
    def test_scala_journal_is_refused_before_read_or_initialization(self):
        with DirectedFixture() as fixture:
            layout = GitRepository.open(fixture.repository.path).layout
            from forksync.directed.state import state_directory
            db = state_directory(layout) / "state.db"
            db.parent.mkdir(exist_ok=True)
            with sqlite3.connect(db) as conn:
                conn.execute("PRAGMA application_id=0x46534431")
            conn.close()
            before = db.read_bytes()
            with RepositoryLock.acquire(fixture.repository.path) as lock:
                for owner in (None, lock):
                    with self.assertRaisesRegex(Hold, "forksync-scala status"):
                        DirectedStore(layout, lock=owner)
            self.assertEqual(before, db.read_bytes())

    def test_prompt_status_reports_independent_inventory_without_claiming_idle(self):
        with DirectedFixture() as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(implement)
            fixture.native.ack_loss = "delayed"
            self.assertEqual(fixture.command("run")[0], 3)
            layout = GitRepository.open(fixture.repository.path).layout
            with DirectedStore(layout) as store:
                before, pending = store.batch(), store.pending()

            # The active shell may not be present in the separate jobs endpoint.
            # Failure of message correlation is not proof of no session activity.
            with patch.object(fixture.native, "shell_activity", create=True, return_value=0) as shell:
                with RepositoryLock.acquire(fixture.repository.path):
                    code, status = fixture.command("status")
                self.assertEqual(code, 0)
                self.assertEqual(status["activity"]["event"], "unknown")
                self.assertEqual(status["activity"]["unavailable_reason"], "AUTH_CURRENT_TURN_MISSING")
                inventory = status["activity"]["session_inventory"]
                self.assertEqual(inventory["running_jobs"], 0)
                self.assertEqual(inventory["shell_observation"], "matching shell listed")
                self.assertEqual(inventory["shell_output_bytes"], 0)
                self.assertIn("do not start another controller", status["next_action"])
                self.assertEqual(status["checkpoint_count"], len(before["details"]["checkpoints"]))
                self.assertEqual(status["pending_effect_started_at"], pending["created_at"])
                shell.assert_called_once_with(str(fixture.repository.path), pending["intent"]["prompt"]["session_id"])

            with patch.object(fixture.native, "running_jobs", side_effect=Hold("inventory unavailable", code="TEST_UNAVAILABLE", stage="test")), \
                    patch.object(fixture.native, "shell_activity", create=True, return_value=None):
                code, status = fixture.command("status")
            self.assertEqual(code, 0)
            inventory = status["activity"]["session_inventory"]
            self.assertIsNone(inventory["running_jobs"])
            self.assertEqual(inventory["shell_observation"], "no matching shell listed")
            self.assertIsNone(inventory["shell_output_bytes"])
            self.assertIsNone(status["owner"])
            with DirectedStore(layout) as store:
                self.assertEqual(store.batch(), before)
                self.assertEqual(store.pending(), pending)
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(len(fixture.native.calls), 1)

    def test_status_observes_actual_pending_validation_not_previous_review(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            marker = fixture.root / "slow-lane"
            fixture.write_profile(slow_lane=str(marker))
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(readiness)
            original = DirectedStore.amend_intent
            samples = []

            def sample(store, effect, intent):
                original(store, effect, intent)
                if effect["kind"] == "validation" and "process" in intent and not samples:
                    deadline = time.monotonic() + 5
                    while not marker.exists() and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertTrue(marker.exists(), "fixture lane did not start")
                    # The controller is the same lock owner; this is the public
                    # read-only status command while a real recipe child runs.
                    before = store.pending()
                    code, result = fixture.command("status")
                    self.assertEqual(code, 0, result)
                    self.assertEqual(result["operation"], "validation")
                    activity = result["activity"]
                    self.assertEqual(activity["source"], "native validation")
                    self.assertIn(activity["process_observation"], ("identity matched", "generation matched; executable differs"))
                    self.assertEqual(activity["recorded_pid"], intent["process"]["pid"])
                    self.assertEqual(activity["last_recipe_notice"], "[fixture-slow] starting")
                    self.assertIn("do not start another controller", result["next_action"])
                    self.assertIsNone(result["last_validation"])
                    self.assertEqual(store.pending(), before)
                    samples.append(result)
                    signal.raise_signal(signal.SIGINT)

            with patch.object(DirectedStore, "amend_intent", sample):
                code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(len(samples), 1)
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(len(fixture.native.calls), 1)
            self.assertTrue(marker.with_suffix(".exit").exists())

    def test_validation_status_does_not_treat_vanished_or_changed_pid_as_exit(self):
        with DirectedFixture() as fixture:
            root = fixture.root / "diagnostics"
            effect = {"effect_id": "effect", "intent": {"process": {
                "pid": os.getpid(), "pgid": os.getpid(), "owner_uid": os.getuid(),
                "process_start": "wrong generation", "executable": "/old/recipe"}}}
            batch = {"batch_id": "batch"}
            stream_dir = root / "receipts" / "batch" / "effect"
            stream_dir.mkdir(parents=True)
            effect["intent"]["streams"] = str(stream_dir)
            log = stream_dir / "stderr"
            log.write_text("private contents\n[fixture-unit] starting\nunfinished")
            activity = controller._validation_activity(root, batch, effect)
            self.assertEqual(activity["process_observation"], "identity differs")
            self.assertEqual(activity["event"], "outcome unknown")
            self.assertEqual(activity["last_recipe_notice"], "[fixture-unit] starting")
            self.assertNotIn("private contents", str(activity))
            self.assertNotIn("exit_code", activity)
            log.unlink()
            other = fixture.root / "foreign.log"
            other.write_text("[foreign-command] starting\n")
            log.symlink_to(other)
            with patch.object(controller, "observe_process", side_effect=Hold("identity unavailable", code="TEST_UNAVAILABLE", stage="test")):
                activity = controller._validation_activity(root, batch, effect)
            self.assertEqual(activity["process_observation"], "unknown")
            self.assertNotIn("last_recipe_notice", activity)
