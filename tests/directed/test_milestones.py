"""Public directed commands on a PTY, with separate JSON and scripted native sessions."""

import time
import unittest
from unittest.mock import patch

from tests.directed.test_findings_loop import FINDING
from tests.directed.test_repeat import command
from tests.support.directed_fixture import CASE_IDENTITIES, DirectedFixture, implement, readiness, review
from tests.support.pty_capture import scrollback, terminal


class MilestoneTests(unittest.TestCase):
    def test_series_repair_survives_narrow_terminal_repaints(self):
        with DirectedFixture() as f:
            f.repository.write("second.txt", b"other\n")
            f.repository.commit("Second change")
            f.retain_settings()
            f.native.steps.extend([
                lambda s: implement(s, changes={"feature.txt": b"partial\n"}),
                lambda s: review(s, verdict="findings", findings=[dict(FINDING, evidence="private\033[2J")]),
                lambda s: implement(s, changes={"feature.txt": b"repaired\n"}),
                readiness, lambda s: review(s, resolved_finding_ids=[s["open_findings"][0]["id"]])])
            with terminal(38) as data:
                code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination", "--yes")
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertEqual(len(f.native.calls), 5)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(f.destination(), result["accepted_fork"])
            self.assertNotIn(b"private\033", data)
            # A PTY emits bytes without emulating visual wrapping. Check the
            # discarded frames too, or an overlong live row could go unnoticed.
            live = [frame for row in data.split(b"\r\n") for frame in row.split(b"\r\033[K")[1:-1]]
            self.assertTrue(live)
            self.assertLess(max(map(len, live)), 38)
            history = scrollback(data)
            self.assertEqual(history.count("request acknowledged"), len(f.native.calls))
            self.assertEqual(history.count("Checkpoint saved"), 2)
            self.assertEqual(history.count("Delivery history reconstructed"), 2)
            self.assertNotIn("receipt reused", history)
            self.assertNotIn("observation unknown", history)
            for marker in (f"Upstream {f.u0[:10]}..{f.endpoint[:10]} | delivery: series of 2",
                           "conflict paths: 1", "IMPLEMENT | turn 1 reserved", "IMPLEMENT reports ready",
                           "Checkpoint saved", "commits: 2", "ACCEPT readiness | findings: 1 (1 blocking)",
                           "IMPLEMENT repair", "1 addressed, pending review", "Checkpoint saved", "commits: 2",
                           "ACCEPT readiness reconsideration | PASS recorded", "Validation started",
                           "Validation complete | exit 0", "ACCEPT final follow-up | PASS recorded",
                           "Promoted locally " + f.destination()[:10], "findings closed: 1",
                           "Accepted | work stopped | private runtime stopped"):
                self.assertIn(marker, history)
                history = history.split(marker, 1)[1]

    def test_lost_ack_and_long_wait_never_become_another_request(self):
        with DirectedFixture() as f:
            f.config["runtime"]["limits"]["wait_seconds"] = None
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([lambda s: implement(s, changes={"feature.txt": b"done\n"}), readiness, review])
            f.native.ack_loss = "admitted"
            with terminal() as data:
                code, held = f.command("run")
            self.assertEqual(code, 3)
            self.assertEqual(f.destination(), f.f0)
            history = scrollback(data)
            self.assertIn("turns charged: 1 | turns recorded: 0", history)
            self.assertIn("work unknown | private runtime idle | FIXTURE_LOST_ACK", history)
            self.assertIn("Request possibly sent", history)
            self.assertIn("Retained checkpoint " + held["current_checkpoint"]["commit"][:10], history)
            self.assertIn("forksync-directed/receipts/" + held["batch_id"], history)
            self.assertIn("forksync directed status --json", history)
            self.assertNotIn("request acknowledged", history)
            self.assertNotIn("directed resume", history)
            original, = f.native.calls
            wall, monotonic, messages = time.time, time.monotonic, f.native.messages
            created = int(wall() * 1000)
            offset = 0

            def wait(session, **kwargs):
                nonlocal offset
                if offset < 1800:
                    offset += 901  # Expire two observations without sleeping for half an hour.
                return 204

            def sample(session, **kwargs):
                if kwargs.get("latest_page") and len(f.native.calls) == 1:
                    if offset == 901:
                        return [dict(original, time={"created": created}, text="private sentinel")]
                    return []
                return messages(session, **kwargs)

            with (terminal(110) as data, patch.object(f.native, "wait", wait),
                  patch.object(f.native, "messages", sample), patch("time.time", lambda: wall() + offset),
                  patch("time.monotonic", lambda: monotonic() + offset)):
                code, result = f.command("resume")
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertGreater(result["consumption"]["active_seconds"], 1800)
            self.assertEqual(len(f.native.calls), 3)
            self.assertEqual(f.batch()["details"]["turns"][0]["prompt_message_id"], original["id"])
            self.assertNotIn(b"private sentinel", data)
            self.assertIn(b"IMPLEMENT waiting | last prompt observed", data)
            self.assertIn(b"activity unknown | last prompt observed", data)
            history = scrollback(data)
            self.assertNotIn("IMPLEMENT waiting", history)
            self.assertIn("checking possibly sent request without resending", history)
            self.assertIn("Checkpoint saved", history)
            self.assertIn("Promoted locally", history)

    def test_red_exit_and_hold_are_retained(self):
        with DirectedFixture(conflict=False) as f:
            f.write_profile(failures=[CASE_IDENTITIES[0]])
            f.native.steps.extend([implement, readiness, implement])
            f.retain_settings()
            with terminal() as data:
                code, result = command(f, "run", "--target", f.endpoint, "--destination", "destination", "--yes")
            self.assertEqual(code, 3)
            self.assertEqual(f.destination(), f.f0)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            history = scrollback(data)
            self.assertIn("Validation failed | exit 1", history)
            self.assertIn("HOLD | work stopped | private runtime idle | DIRECTED_NO_PROGRESS", history)
            self.assertNotIn("Promoted locally", history)
            self.assertNotIn("private runtime stopped", history)
