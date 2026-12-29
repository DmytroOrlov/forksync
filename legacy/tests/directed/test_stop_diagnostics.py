"""Focused checks of stopped native evidence and human-facing diagnostics."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import shlex
import unittest
from unittest.mock import patch

from forksync import cli
from forksync.directed.cli import _print_hold_diagnostics
from forksync.directed.gitsteps import git_matches
from forksync.directed.validation import _paired_stop, check_validation_identity
from forksync.outcomes import Hold


class StopDiagnosticsTests(unittest.TestCase):
    def test_only_new_released_snapshots_distinguish_tracking_drift(self):
        old = dict(refs_sha256="all", local_config_sha256="config")
        before = dict(old, non_remote_refs_sha256="local")
        pushed = dict(before, refs_sha256="new")
        self.assertTrue(git_matches(old, before))
        self.assertFalse(git_matches(old, pushed, released=True))
        self.assertFalse(git_matches(before, pushed))
        self.assertTrue(git_matches(before, pushed, released=True))
        for changed in (old, dict(pushed, non_remote_refs_sha256="other"),
                        dict(pushed, local_config_sha256="other"), dict(pushed, unknown="value")):
            self.assertFalse(git_matches(before, changed, released=True))

    def test_lifecycle_evidence_is_independent_of_informational_lines(self):
        command = dict(id="setup", log="logs/setup.log", exit=0, test_ok=True, ok=True)
        receipt = dict(status="HOLD", pending=["later"], error="Prerequisite missing\nMore detail")
        events = b"[setup] starting\n[setup] exit=0 test_ok=True ok=True\n"
        terminal = b"HOLD: Prerequisite missing\nMore detail\n"
        trace = events + terminal
        for label, observed, expected in (
            ("exact", trace, True),
            ("informational", b"Preparing\n" + events + terminal + b"Evidence copy failed: unavailable\n", True),
            ("extra launch", events + b"[later] starting\n" + terminal, False),
            ("unknown indented launch", events + b" [later] starting\n" + terminal, False),
            ("missing exit", b"[setup] starting\n" + terminal, False),
            ("different exit", trace.replace(b"exit=0", b"exit=1"), False),
            ("different error", trace.replace(b"More detail", b"Other detail"), False),
            ("duplicate HOLD", trace + terminal, False),
            ("truncated", trace[:-1], False),
        ):
            with self.subTest(label=label):
                self.assertIs(_paired_stop(receipt, [command], {command["log"]}, observed), expected)
        receipt["error"] = "Prerequisite missing\n[later] starting"
        self.assertFalse(_paired_stop(receipt, [command], {command["log"]},
                                      events + b"HOLD: Prerequisite missing\n[later] starting\n"))

    def test_drift_reports_components_without_relaxing_identity(self):
        before = dict(refs_sha256="a", local_config_sha256="b")
        check_validation_identity(False, before, before, "After validation")
        for workspace, actual, expected, absent in (
            (True, before, "workspace", "Git refs"),
            (False, dict(before, refs_sha256="c"), "Git refs (expected a, observed c)", "workspace"),
            (False, dict(before, local_config_sha256="d"), "local Git configuration (expected b, observed d)", "workspace"),
            (False, dict(before, unknown="value"), "Git identity record", "workspace"),
        ):
            with self.subTest(expected=expected), self.assertRaises(Hold) as held:
                check_validation_identity(workspace, before, actual, "After validation")
            self.assertEqual(held.exception.code, "DIRECTED_VALIDATION_DRIFT")
            self.assertIn(expected, str(held.exception))
            self.assertNotIn(absent, str(held.exception))

    def test_status_summarizes_an_unsent_prompt_without_rewriting_json(self):
        code = "DIRECTED_WRITER_ACTIVE"
        action = "keep the checkout exclusive and check directed status and owned session and job inventory before resuming"
        commit = "a2e60d1c021d2f7ef8cd8c5b1ee2c2c2b0f60cee"
        space = dict(available_bytes=8 << 30, reserve_bytes=1 << 30)
        payload = dict(status="hold", operation="implement", batch_id="batch", detail="original " + commit,
                       consumption=dict(turns=1), current_checkpoint=dict(commit=commit), next_action=action,
                       activity=dict(source="journal", event="awaiting dispatch"),
                       pending_effect=dict(kind="prompt", effect_id="effect", sent=False),
                       disk=dict(state="ok", locations=dict(checkout=space, journal=space)),
                       blocker=dict(code=code, message="active sessions or running jobs",
                                    release=dict(work="still running", runtime="active", reason=code)))
        with patch("forksync.directed.cli.status", return_value=payload):
            with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as notes:
                self.assertEqual(cli.main(["status", "--checkout", "."]), 0)
            self.assertEqual(out.getvalue(), "ForkSync: hold — IMPLEMENT | checkpoint a2e60d1c021d | disk ok\n")
            text = notes.getvalue()
            self.assertEqual(text.count(code), 1)
            self.assertIn("work still running, runtime active", text)
            self.assertIn("Prompt not sent. One turn is reserved.", text)
            self.assertIn("Next: Keep the checkout exclusive. Check owned session", text)
            self.assertIn("Details: forksync status --json", text)
            for hidden in (commit, "effect_id", "directed status", "--checkout"):
                self.assertNotIn(hidden, text)
            with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as notes:
                self.assertEqual(cli.main(["status", "--checkout", ".", "--json"]), 0)
            self.assertEqual(json.loads(out.getvalue()), dict(payload, command="directed status", exit_code=0))
            self.assertEqual(notes.getvalue(), "")

    def test_diagnostics_show_retained_evidence_and_safe_status_command(self):
        output = StringIO()
        checkout = "/tmp/operator's checkout"
        payload = dict(batch_id="b-fixture", blocker=dict(code="DIRECTED_VALIDATION_WRITER_UNKNOWN",
                       release=dict(work="unknown", runtime="idle")), last_validation=dict(exit_code=1,
                       execution_complete=False, writers_reconciled=False, gaps=["cleanup unknown\x1b"],
                       stderr=dict(path="/private/retained.log"), archive=dict(path="/private/retained.zip")))
        with redirect_stderr(output):
            _print_hold_diagnostics(payload, checkout)
        text = output.getvalue()
        for expected in ('work="unknown"', "complete=False", "writers reconciled in receipt=False",
                         "/private/retained.log", "/private/retained.zip", "cleanup unknown"):
            self.assertIn(expected, text)
        self.assertNotIn("\x1b", text)
        command = next(line.removeprefix("Read-only status: ") for line in text.splitlines()
                       if line.startswith("Read-only status: "))
        self.assertEqual(shlex.split(command), ["forksync", "status", "--checkout", checkout, "--json"])
        for local in (None, "."):
            with redirect_stderr(StringIO()) as output:
                _print_hold_diagnostics(payload, local)
            self.assertIn("Read-only status: forksync status --json\n", output.getvalue())
        self.assertNotIn("directed resume", text)
