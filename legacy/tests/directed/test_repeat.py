"""Repeat an accepted update through the public CLI without preparing another configuration."""
from contextlib import redirect_stdout
from io import StringIO
import json
import signal
from pathlib import Path
import unittest

from forksync import cli
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


def command(f, name, *args):
    output = StringIO()
    with redirect_stdout(output):
        code = cli.main(["directed", name, "--checkout", str(f.repository.path), "--json", *args])
    return code, json.loads(output.getvalue())


class RepeatTests(unittest.TestCase):
    def accept_first(self, f):
        self.assertEqual(f.command("init")[0], 1)
        f.native.steps.extend([readiness, review])
        code, result = f.command("run")
        self.assertEqual(code, 0, result)
        return f.batch()

    def test_uses_accepted_delivery_after_retirement_and_resumes_without_json(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            first = self.accept_first(f)
            final = f.destination()
            f.config.update(accepted_upstream=f.endpoint, accepted_fork=final, endpoint=f.target)
            f.frozen_references()
            f.write_config(omit_pair=True)
            code, trial = f.command("init")
            self.assertEqual(code, 1, trial)
            args = ["--target", f.target, "--scope", "Preserve the fork and verify one input."]
            self.assertEqual(command(f, "run", *args)[0], 3)
            self.assertEqual(f.batch()["batch_id"], trial["batch_id"])
            code, result = f.command("retire", "--run-id", trial["batch_id"], "--reason", "Stop trial")
            self.assertEqual(code, 0, result)
            f.config_path.unlink()
            f.native.ack_loss = "admitted"
            f.native.steps.extend([implement, readiness, review])
            code, result = command(f, "run", *args)
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "FIXTURE_LOST_ACK", result)
            self.assertEqual(f.destination(), final)
            self.assertEqual(command(f, "resume", "--run-id", trial["batch_id"])[0], 3)
            self.assertEqual(command(f, "resume")[0], 3)
            self.assertEqual(command(f, "run", *args)[0], 3)
            code, result = command(f, "resume", "--run-id", result["batch_id"])
            self.assertEqual(code, 0, result)
            last = f.batch()
            self.assertEqual(last["authority"]["repeat_from"], first["batch_id"])
            receipt = first["details"]["last_validation"]
            self.assertEqual(list(last["authority"]["references"]), [receipt["receipt_id"]])
            copied = last["authority"]["references"][receipt["receipt_id"]]["archive"]
            self.assertEqual(copied["sha256"], receipt["archive"]["sha256"])
            self.assertNotEqual(copied["path"], receipt["archive"]["path"])
            policy = last["authority"]["config"]["validation"]["policy"]
            self.assertFalse(policy["allow_inherited_preexisting"])
            self.assertEqual(policy["qualification"]["endpoint"], f.target)
            self.assertEqual([t["scope"] for t in last["details"]["turns"]], [args[-1]] * 3)
            self.assertEqual((len(f.native.calls), result["consumption"]["validation_runs"]), (5, 1))
            self.assertEqual(f.repository.rev_parse(f.destination() + "^"), f.target)
            self.assertEqual(result["accepted_fork"], f.destination())

    def test_repeat_without_accepted_evidence_cannot_start(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            args = ["--target", f.target, "--scope", "Full update"]
            self.assertEqual(command(f, "run", *args)[0], 3)
            first = self.accept_first(f)
            tip = f.destination()
            f.config_path.unlink()
            for invalid in (args[:2], ["--target", "HEAD", "--scope", "Full"], [*args[:2], "--scope", " "]):
                self.assertEqual(command(f, "run", *invalid)[0], 3)
            empty = f.root / "empty.md"
            empty.write_text("  ")
            self.assertEqual(command(f, "run", *args, "--engineering-context", str(empty))[0], 3)
            archive = Path(first["details"]["last_validation"]["archive"]["path"])
            archive.write_bytes(b"corrupt")
            code, result = command(f, "run", *args)
            self.assertEqual(result["diagnostics"][0]["code"], "DIRECTED_EVIDENCE_CHANGED", result)
            self.assertNotEqual(code, 0, result)
            self.assertEqual(f.batch(), first)
            self.assertEqual(len(f.native.calls), 2)
            self.assertEqual(f.destination(), tip)

    def test_target_runs_through_independent_review_in_one_invocation(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.accept_first(f)
            f.config_path.unlink()
            f.native.steps.extend([implement, readiness, review])
            evidence = f.root / "reader.md"
            evidence.write_text("One input, then observe readiness.")
            code, result = command(f, "run", "--target", f.target, "--scope", "Full accepted fork",
                                   "--engineering-context", str(evidence))
            self.assertEqual(code, 0, result)
            self.assertEqual(result["accepted_upstream"], f.target)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            details = f.batch()["details"]
            self.assertEqual([t["purpose"] for t in details["turns"]], ["implement", "readiness", "final"])
            editor, ready, final = details["turns"]
            self.assertNotEqual(editor["session_id"], ready["session_id"])
            self.assertEqual(ready["session_id"], final["session_id"])
            self.assertIsNone(ready["manifest"]["validation"])
            self.assertEqual(final["manifest"]["validation"], details["validation_ref"])
            note, = details["engineering_context"].values()
            self.assertEqual(Path(note["receipt"]["path"]).read_bytes(), evidence.read_bytes())
            for turn in details["turns"]:
                self.assertEqual(turn["manifest"]["engineering_context"], details["engineering_context"])

    def test_runtime_drift_stops_before_initializing(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            settings = f.root / "settings.json"
            settings.write_text("{}")
            f.config["runtime"]["config_files"] = [settings.name]
            f.write_config()
            first = self.accept_first(f)
            settings.write_text('{"changed": true}')
            code, result = command(f, "run", "--target", f.target, "--scope", "Full update")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_FREEZE_FAILED")
            self.assertEqual(f.batch(), first)
            self.assertEqual(len(f.native.calls), 2)

    def test_stop_during_first_prompt_cannot_start_validation(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.accept_first(f)
            old = f.destination()
            f.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"preserved\n"}))
            f.native.after_post = lambda: signal.raise_signal(signal.SIGINT)
            code, result = command(f, "run", "--target", f.target, "--scope", "Full update")
            self.assertEqual(code, 3, result)
            self.assertTrue(result["blocker"]["stop_requested"])
            self.assertEqual(f.destination(), old)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertEqual((len(f.native.calls), f.native.interrupts), (3, 1))
            self.assertEqual((f.repository.path / "feature.txt").read_bytes(), b"preserved\n")
