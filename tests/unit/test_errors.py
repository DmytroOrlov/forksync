import unittest

from forksync.errors import (
    STATUS_BY_EXIT_CODE,
    BlockedError,
    Diagnostic,
    ExitCode,
    FatalStateError,
    ForkSyncError,
    IntegrityFailure,
    InterruptedError,
    InvalidInputError,
    RecoverableError,
    SecurityFailure,
)


class ErrorTests(unittest.TestCase):
    def test_exit_code_contract(self):
        expected = {
            ExitCode.SUCCESS: 0,
            ExitCode.INVALID: 2,
            ExitCode.BLOCKED: 3,
            ExitCode.INTERRUPTED: 4,
            ExitCode.RECOVERABLE: 5,
            ExitCode.SECURITY: 6,
            ExitCode.FATAL: 7,
        }
        for code, value in expected.items():
            self.assertEqual(int(code), value)
            self.assertIn(value, STATUS_BY_EXIT_CODE)

    def test_typed_categories_map_to_stable_outcomes(self):
        cases = [
            (InvalidInputError, ExitCode.INVALID, "invalid"),
            (BlockedError, ExitCode.BLOCKED, "blocked"),
            (InterruptedError, ExitCode.INTERRUPTED, "interrupted"),
            (RecoverableError, ExitCode.RECOVERABLE, "recoverable_error"),
            (SecurityFailure, ExitCode.SECURITY, "security_failure"),
            (FatalStateError, ExitCode.FATAL, "fatal"),
        ]
        for error_type, code, status in cases:
            error = error_type("failure", stage="test")
            self.assertIsInstance(error, ForkSyncError)
            self.assertEqual(error.exit_code, code)
            self.assertEqual(error.status, status)
            self.assertEqual(error.to_dict()["exit_code"], int(code))
            self.assertEqual(error.to_dict()["status"], status)

    def test_diagnostic_carries_code_stage_message_and_next_action(self):
        error = BlockedError(
            "runtime unavailable",
            code="HOLD_RUNTIME",
            stage="runtime",
            next_action="complete runtime adapter",
            obligation="SC-007",
        )
        self.assertEqual(
            error.diagnostic,
            Diagnostic(
                code="HOLD_RUNTIME",
                stage="runtime",
                message="runtime unavailable",
                next_action="complete runtime adapter",
                obligation="SC-007",
            ),
        )
        payload = error.diagnostic.to_dict()
        self.assertEqual(payload["code"], "HOLD_RUNTIME")
        self.assertEqual(payload["stage"], "runtime")
        self.assertEqual(payload["obligation"], "SC-007")

    def test_security_failure_is_not_downgraded(self):
        error = SecurityFailure("path traversal", code="PATH_ESCAPE", stage="artifact")
        self.assertEqual(error.exit_code, ExitCode.SECURITY)
        self.assertEqual(error.status, "security_failure")
        self.assertNotEqual(error.exit_code, ExitCode.INVALID)
        self.assertNotEqual(error.status, "invalid")

    def test_integrity_failure_is_fatal(self):
        error = IntegrityFailure("artifact digest mismatch", stage="artifact")
        self.assertEqual(error.exit_code, ExitCode.FATAL)
        self.assertEqual(error.code, "INTEGRITY_FAILURE")

    def test_default_codes_are_stable(self):
        self.assertEqual(InvalidInputError("x").code, "INVALID_INPUT")
        self.assertEqual(BlockedError("x").code, "HOLD")
        self.assertEqual(FatalStateError("x").code, "FATAL_STATE")
