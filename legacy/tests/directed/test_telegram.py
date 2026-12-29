"""Terminal notifications are operator-only, optional and best effort."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
import threading
import time
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs

from forksync import cli
from forksync.directed import cli as directed_cli, telegram
from forksync.outcomes import Hold
from forksync.store import RepositoryLock
from tests.support.directed_fixture import DirectedFixture, readiness, review


TOKEN = "12345:fixture_token"
CHAT_ID = "-12345"
SETTINGS = {"TELEGRAM": TOKEN, "TELEGRAM_CHAT_ID": CHAT_ID}
BATCH = "b-" + "1" * 32
CHECKPOINT = "a" * 40
HOLD = {
    "status": "hold", "operation": "implement", "batch_id": BATCH,
    "detail": "private report from model", "next_action": "private path /Users/me/repo",
    "current_checkpoint": {"commit": CHECKPOINT},
    "last_validation": {"exit_code": 1, "stderr": {"path": "/private/receipt"}},
    "blocker": {"code": "DIRECTED_IMPLEMENT_HOLD", "message": "private prompt output",
                "release": {"work": "unknown", "runtime": "unknown"}},
}


class TelegramDelivery(unittest.TestCase):
    def test_posts_only_compact_operational_fields(self):
        response = Mock(status=200)
        response.read.return_value = b'{"ok": true}'
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock()
        with patch.object(telegram, "urlopen", return_value=response) as transport, \
                patch.object(telegram.socket, "gethostname", return_value="test-mac.local"):
            telegram.notify_completion(SETTINGS, "resume", HOLD | {"exit_code": 3}, elapsed=3661)
        transport.assert_called_once()
        request = transport.call_args.args[0]
        self.assertEqual(request.full_url, f"https://api.telegram.org/bot{TOKEN}/sendMessage")
        self.assertEqual(request.method, "POST")
        form = parse_qs(request.data.decode())
        self.assertEqual(form["chat_id"], [CHAT_ID])
        message = form["text"][0]
        for expected in ("ForkSync: HOLD", "test-mac", BATCH, "IMPLEMENT_HOLD",
                         "1h 01m 01s", CHECKPOINT[:12], "Last validation exit: 1", "Work: unknown"):
            self.assertIn(expected, message)
        for secret in (TOKEN, "private report", "private path", "private prompt", "/private/receipt"):
            self.assertNotIn(secret, message)
        self.assertEqual(set(form), {"chat_id", "text"})

    def test_disabled_without_both_variables(self):
        with patch.object(telegram, "_post") as transport:
            for settings in ({}, {"TELEGRAM": TOKEN}, {"TELEGRAM_CHAT_ID": CHAT_ID}):
                telegram.notify_completion(settings, "resume", HOLD, elapsed=2)
        transport.assert_not_called()

    def test_delivery_errors_do_not_disclose_credentials(self):
        for failure in (OSError(f"request failed: {TOKEN}"), False):
            with self.subTest(failure=type(failure).__name__), redirect_stderr(StringIO()) as stderr:
                with patch.object(telegram, "_post", side_effect=failure if isinstance(failure, Exception) else None,
                                  return_value=failure):
                    telegram.notify_completion(SETTINGS, "resume", HOLD, elapsed=2)
                self.assertIn("not delivered", stderr.getvalue())
                self.assertNotIn(TOKEN, stderr.getvalue())

    def test_stalled_transport_cannot_delay_cli_indefinitely(self):
        release = threading.Event()
        try:
            with patch.object(telegram, "DELIVERY_SECONDS", .05), \
                    patch.object(telegram, "_post", side_effect=lambda *_: release.wait()), \
                    redirect_stderr(StringIO()) as stderr:
                start = time.monotonic()
                telegram.notify_completion(SETTINGS, "resume", HOLD, elapsed=2)
                self.assertLess(time.monotonic() - start, 1.0)
                self.assertIn("not delivered", stderr.getvalue())
        finally:
            release.set()


class TelegramCLI(unittest.TestCase):
    def invoke(self, name="resume", *args):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(StringIO()):
            code = cli.main(["directed", name, "--checkout", "/fixture", "--json", *args])
        return code, json.loads(output.getvalue())

    def test_ordinary_commands_are_quiet_before_operator_commands(self):
        accepted = {"status": "accepted", "operation": "done", "batch_id": BATCH, "detail": "done"}
        with (patch.object(telegram, "_post", return_value=True) as transport,
              patch.dict(os.environ, SETTINGS),
              patch.object(directed_cli, "drive_batch", return_value=HOLD.copy()),
              patch.object(directed_cli, "init_batch", return_value=accepted),
              patch.object(directed_cli, "status", return_value=HOLD.copy())):
            with DirectedFixture() as fixture:
                self.assertEqual(fixture.command("run")[0], 3)
                after_run = transport.call_count
                self.assertEqual(fixture.command("resume")[0], 3)
                self.assertEqual((after_run, transport.call_count - after_run), (0, 0))

            self.assertEqual(self.invoke("run", "--target", "abcd", "--destination", "delivery")[0], 0)
            self.assertEqual(transport.call_count, 1)
            self.assertIn("ForkSync: accepted", transport.call_args.args[2])
            self.assertEqual(self.invoke("status")[0], 0)
            self.assertEqual(transport.call_count, 1)
            self.assertEqual(self.invoke("resume", "--run-id", BATCH)[0], 3)
            self.assertEqual(transport.call_count, 2)
            self.assertIn("ForkSync: HOLD", transport.call_args.args[2])

    def test_nested_setup_failure_and_exception_restore_the_caller(self):
        def fail_setup(*args, **kwargs):
            self.assertTrue(SETTINGS.keys().isdisjoint(os.environ))
            raise ValueError("fixture setup failed")

        with patch.object(telegram, "_post") as transport, patch.dict(os.environ, SETTINGS):
            with self.assertRaisesRegex(RuntimeError, "test failed"), DirectedFixture():
                with (patch.object(DirectedFixture, "frozen_references", fail_setup),
                      self.assertRaisesRegex(ValueError, "fixture setup failed")):
                    DirectedFixture()
                self.assertTrue(SETTINGS.keys().isdisjoint(os.environ))
                raise RuntimeError("test failed")
            self.assertEqual({key: os.environ[key] for key in SETTINGS}, SETTINGS)
            transport.assert_not_called()

    def test_hold_notifies_once_after_command_without_secret_inheritance(self):
        released = threading.Event()

        def run(*args, **kwargs):
            self.assertNotIn("TELEGRAM", os.environ)
            self.assertNotIn("TELEGRAM_CHAT_ID", os.environ)
            try:
                return HOLD
            finally:
                released.set()

        messages = []

        def post(token, chat, message):
            messages.append((released.is_set(), token, chat, message))
            return True

        with (patch.object(telegram, "_post", side_effect=post), patch.dict(os.environ, SETTINGS),
              patch.object(directed_cli, "drive_batch", side_effect=run)):
            code, result = self.invoke("resume", "--run-id", BATCH)
            self.assertEqual(os.environ["TELEGRAM"], TOKEN)
            self.assertEqual(os.environ["TELEGRAM_CHAT_ID"], CHAT_ID)
        self.assertEqual(code, 3)
        self.assertEqual(result, HOLD | {"exit_code": 3, "command": "directed resume"})
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0][:3], (True, TOKEN, CHAT_ID))
        self.assertIn("HOLD", messages[0][3])

    def test_run_acceptance_and_status_polling(self):
        accepted = {"status": "accepted", "operation": "done", "batch_id": BATCH, "detail": "done"}
        with (patch.object(telegram, "_post", return_value=True) as transport, patch.dict(os.environ, SETTINGS),
              patch.object(directed_cli, "init_batch", return_value=accepted),
              patch.object(directed_cli, "status", return_value=HOLD.copy())):
            code, _ = self.invoke("run", "--target", "abcd")
            self.assertEqual(code, 0)
            code, _ = self.invoke("status")
            self.assertEqual(code, 0)
        transport.assert_called_once()
        self.assertIn("ForkSync: accepted", transport.call_args.args[2])

    def test_failure_and_delivery_failure_keep_existing_exit(self):
        errors = [
            (Hold("interrupted", code="DIRECTED_INTERRUPTED", stage="directed"), 3, "DIRECTED_INTERRUPTED"),
            (Hold("private diagnostic", code="DIRECTED_BATCH_UNKNOWN", stage="directed"), 3, "DIRECTED_BATCH_UNKNOWN"),
            (OSError("private filesystem path"), 2, "ForkSync: failed"),
            (RuntimeError("private unexpected failure"), 6, "ended without a result"),
        ]
        for error, expected_exit, expected_message in errors:
            with (self.subTest(error=type(error).__name__), patch.object(telegram, "_post", return_value=False) as transport,
                  patch.dict(os.environ, SETTINGS), patch.object(directed_cli, "drive_batch", side_effect=error)):
                code, result = self.invoke("resume", "--run-id", BATCH)
                self.assertEqual(os.environ["TELEGRAM"], TOKEN)
            self.assertEqual(code, expected_exit)
            self.assertEqual(result["exit_code"], code)
            transport.assert_called_once()
            message = transport.call_args.args[2]
            self.assertIn(expected_message, message)
            self.assertNotIn("private", message.lower().replace("private runtime", ""))

    def test_actual_accepted_batch_releases_checkout_before_notification(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            messages = []

            def post(token, chat, message):
                # A new exclusive lock proves the controller has released it.
                with RepositoryLock.acquire(fixture.repository.path):
                    messages.append(message)
                return True

            with patch.object(telegram, "_post", side_effect=post), patch.dict(os.environ, SETTINGS):
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(len(messages), 1)
            self.assertIn("ForkSync: accepted", messages[0])
            self.assertEqual(result["status"], "accepted")
            self.assertEqual(result["consumption"]["validation_runs"], 1)
