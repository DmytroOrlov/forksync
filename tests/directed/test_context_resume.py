import unittest
from unittest.mock import patch

from forksync.git_engine import GitRepository
from forksync.outcomes import Hold
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


class ConsumedContextTests(unittest.TestCase):
    def test_same_context_recovers_accepted_checkout_return(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            note = fixture.root / "context.md"
            note.write_text("Reassess the existing evidence")
            args = ("--engineering-context", str(note))
            fixture.native.steps.extend([implement, readiness, review])
            run = GitRepository.run

            def stop_before_switch(repo, argv, **kwargs):
                if argv[:2] == ["switch", "--no-overwrite-ignore"] and argv[-1] == "destination":
                    raise Hold("fixture checkout interruption", code="FIXTURE_STOP", stage="fixture")
                return run(repo, argv, **kwargs)

            with patch.object(GitRepository, "run", stop_before_switch):
                code, held = fixture.command("resume", *args)
            self.assertEqual(code, 3, held)
            self.assertEqual(fixture.batch()["status"], "accepted")
            self.assertEqual(held["pending_effect"]["kind"], "return_checkout")
            tip, calls = fixture.destination(), list(fixture.native.calls)
            notes = fixture.batch()["details"]["engineering_context"].copy()
            code, done = fixture.command("resume", *args)
            self.assertEqual(code, 0, done)
            self.assertIsNone(done["pending_effect"])
            self.assertEqual(fixture.destination(), tip)
            self.assertEqual(fixture.native.calls, calls)
            self.assertEqual(fixture.batch()["details"]["engineering_context"], notes)
            self.assertEqual(fixture.batch()["details"]["consumption"]["validation_runs"], 1)
            self.assertEqual(fixture.command("resume", *args)[0], 0)
            note.write_text("Different evidence cannot amend acceptance")
            self.assertEqual(fixture.command("resume", *args)[0], 3)
            self.assertEqual(fixture.destination(), tip)
            self.assertEqual(fixture.native.calls, calls)
            self.assertEqual(fixture.batch()["details"]["engineering_context"], notes)

    def test_same_context_reconciles_observed_cas_without_new_dispatch(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            note = fixture.root / "context.md"
            note.write_text("Reassess the existing evidence")
            args = ("--engineering-context", str(note))
            fixture.native.steps.extend([implement, readiness, review])
            original = GitRepository.update_ref_cas

            def crash(repo, lock, ref, new, old, **kwargs):
                result = original(repo, lock, ref, new, old, **kwargs)
                if ref == "refs/heads/destination":
                    self.assertTrue(result.updated)
                    raise RuntimeError("fixture lost acknowledgement after CAS")
                return result

            with patch.object(GitRepository, "update_ref_cas", crash):
                self.assertEqual(fixture.command("resume", *args)[0], 6)
            tip, calls = fixture.destination(), list(fixture.native.calls)
            notes = fixture.batch()["details"]["engineering_context"].copy()
            self.assertEqual(fixture.batch()["next_operation"], "promotion")
            code, done = fixture.command("resume", *args)
            self.assertEqual(code, 0, done)
            self.assertIsNone(done["pending_effect"])
            self.assertEqual(fixture.destination(), tip)
            self.assertEqual(fixture.native.calls, calls)
            self.assertEqual(fixture.batch()["details"]["engineering_context"], notes)
            self.assertEqual(fixture.batch()["details"]["consumption"]["validation_runs"], 1)
