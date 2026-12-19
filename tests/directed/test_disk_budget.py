"""Disk pressure stops admission, not recovery or evidence preservation."""

from collections import namedtuple
import unittest
from unittest.mock import patch

from forksync.directed import disk, validation
from forksync.directed.state import DirectedStore
from forksync.git_engine import GitRepository
from tests.directed.test_first_run import run_cli
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


Usage = namedtuple("Usage", "total used free")


def space(free, total=500):
    return Usage(total * disk.GIB, (total - free) * disk.GIB, free * disk.GIB)


class DiskBudgetTests(unittest.TestCase):
    def test_samples_separate_volumes_and_handles_small_or_unknown_volume(self):
        for samples, expected in (
            ([space(70), space(24)], "low"),
            ([space(25), space(40)], "warning"),
            ([space(40), space(40)], "ok"),
            ([space(3, total=10), space(3, total=10)], "ok"),
            ([space(70), OSError("unavailable")], "unknown"),
        ):
            with self.subTest(expected=expected), patch.object(disk.shutil, "disk_usage", side_effect=samples):
                result = disk.observe_disk("work", "journal")
                self.assertEqual(result["state"], expected)
                self.assertEqual(result["locations"]["checkout"]["available_bytes"], samples[0].free)
                self.assertEqual(result["locations"]["checkout"]["reserve_bytes"],
                                 min(25 * disk.GIB, samples[0].total // 10))

    def test_low_space_blocks_new_turn_and_status_does_not_change_journal(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])
            with patch.object(disk.shutil, "disk_usage", return_value=space(18)):
                code, held = f.command("run")
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_DISK_LOW")
                self.assertIsNone(held["pending_effect"])
                self.assertEqual(held["consumption"]["turns"], 0)
                self.assertFalse(f.native.calls)
                before = f.batch()
                code, status = f.command("status")
                self.assertEqual(code, 0, status)
                self.assertEqual(status["disk"]["state"], "low")
                self.assertIn("18.0 GiB free", status["detail"])
                self.assertEqual(f.batch(), before)
                self.assertEqual(f.destination(), f.f0)
            # Warning is informative, not a second admission gate.
            with patch.object(disk.shutil, "disk_usage", return_value=space(30)):
                code, accepted = f.command("resume")
            self.assertEqual(code, 0, accepted)
            self.assertEqual(accepted["consumption"]["validation_runs"], 1)

    def test_pending_implementation_can_checkpoint_despite_low_disk(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([lambda state: implement(state, changes={"feature.txt": b"resolved fork delta\n"}),
                                   readiness, review])
            f.native.ack_loss = "admitted"
            code, held = f.command("run")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["pending_effect"]["kind"], "prompt")
            before = len(f.batch()["details"]["checkpoints"])
            with patch.object(disk.shutil, "disk_usage", return_value=space(18)):
                code, held = f.command("resume")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_DISK_LOW")
            self.assertIsNone(held["pending_effect"])
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(len(f.batch()["details"]["checkpoints"]), before + 1)
            self.assertEqual(held["consumption"]["validation_runs"], 0)
            self.assertEqual(f.destination(), f.f0)

    def test_new_validation_waits_for_space_after_readiness(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            free = [70]

            def ready(state):
                free[0] = 18
                return readiness(state)
            f.native.steps.extend([ready, review])
            with patch.object(disk.shutil, "disk_usage", side_effect=lambda _: space(free[0])):
                code, held = f.command("run")
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_DISK_LOW")
                self.assertEqual(held["operation"], "validation")
                self.assertIsNone(held["pending_effect"])
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertIsNone(held["last_validation"])
                free[0] = 70
                code, accepted = f.command("resume")
            self.assertEqual(code, 0, accepted)
            self.assertEqual(accepted["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.native.calls), 2)

    def test_low_space_does_not_prevent_recovery_of_durable_validation_exit(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])
            with patch.object(disk.shutil, "disk_usage", return_value=space(70)), \
                    patch.object(validation, "receipt_from_observation", side_effect=RuntimeError("crash after observation")):
                code, result = f.command("run")
            self.assertEqual(code, 6, result)
            with DirectedStore(GitRepository.open(f.repository.path).layout) as store:
                pending = store.pending()
                self.assertIn("validation_observation", pending["intent"])
            with patch.object(disk.shutil, "disk_usage", return_value=space(18)):
                code, held = f.command("resume")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_DISK_LOW")
            self.assertIsNone(held["pending_effect"])
            self.assertEqual(held["last_validation"]["receipt_id"], pending["effect_id"])
            self.assertTrue(held["last_validation"]["execution_complete"])
            self.assertEqual(held["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(f.destination(), f.f0)

    def test_low_space_refuses_fresh_measurement_without_intent_or_child(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            marker = f.root / "lane.pid"
            f.write_profile(slow_lane=str(marker))
            refs = f.repository.text("show-ref")
            with patch.object(disk.shutil, "disk_usage", return_value=space(18)):
                code, held, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--measure-f0",
                     "--settings-source", str(f.config_path), "--yes"], cwd=f.repository.path)
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_DISK_LOW")
            self.assertFalse(marker.exists())
            self.assertFalse(f.native.calls)
            self.assertEqual(f.repository.text("show-ref"), refs)
            with DirectedStore(GitRepository.open(f.repository.path).layout) as store:
                self.assertIsNone(store.local_get("measurement"))
                self.assertIsNone(store.batch())
