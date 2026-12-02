"""Typed fail-closed error categories and stable exit-code outcomes."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Any, Final


class ExitCode(IntEnum):
    SUCCESS = 0
    INVALID = 2
    BLOCKED = 3
    INTERRUPTED = 4
    RECOVERABLE = 5
    SECURITY = 6
    FATAL = 7


STATUS_BY_EXIT_CODE: Final[dict[int, str]] = {
    int(ExitCode.SUCCESS): "success",
    int(ExitCode.INVALID): "invalid",
    int(ExitCode.BLOCKED): "blocked",
    int(ExitCode.INTERRUPTED): "interrupted",
    int(ExitCode.RECOVERABLE): "recoverable_error",
    int(ExitCode.SECURITY): "security_failure",
    int(ExitCode.FATAL): "fatal",
}


@dataclass(frozen=True)
class Diagnostic:
    """A stable machine-readable failure or HOLD description."""

    code: str
    stage: str
    message: str
    next_action: str | None = None
    obligation: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "code": self.code,
            "stage": self.stage,
            "message": self.message,
        }
        if self.next_action is not None:
            payload["next_action"] = self.next_action
        if self.obligation is not None:
            payload["obligation"] = self.obligation
        return payload


class ForkSyncError(Exception):
    """Base class for controller failures carrying a diagnostic and exit code."""

    exit_code: ExitCode = ExitCode.FATAL
    status: str = "fatal"
    default_code: str = "FORK_SYNC_ERROR"
    default_stage: str = "controller"

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        stage: str | None = None,
        next_action: str | None = None,
        obligation: str | None = None,
    ) -> None:
        super().__init__(message)
        self.diagnostic = Diagnostic(
            code=code or self.default_code,
            stage=stage or self.default_stage,
            message=message,
            next_action=next_action,
            obligation=obligation,
        )

    @property
    def code(self) -> str:
        return self.diagnostic.code

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "exit_code": int(self.exit_code),
            "diagnostics": [self.diagnostic.to_dict()],
        }


class InvalidInputError(ForkSyncError):
    exit_code = ExitCode.INVALID
    status = "invalid"
    default_code = "INVALID_INPUT"


class BlockedError(ForkSyncError):
    exit_code = ExitCode.BLOCKED
    status = "blocked"
    default_code = "HOLD"


class InterruptedError(ForkSyncError):
    exit_code = ExitCode.INTERRUPTED
    status = "interrupted"
    default_code = "INTERRUPTED"


class RecoverableError(ForkSyncError):
    exit_code = ExitCode.RECOVERABLE
    status = "recoverable_error"
    default_code = "RECOVERABLE_ERROR"


class SecurityFailure(ForkSyncError):
    exit_code = ExitCode.SECURITY
    status = "security_failure"
    default_code = "SECURITY_FAILURE"


class FatalStateError(ForkSyncError):
    exit_code = ExitCode.FATAL
    status = "fatal"
    default_code = "FATAL_STATE"


class IntegrityFailure(FatalStateError):
    """Durable content or state no longer matches its recorded identity."""

    default_code = "INTEGRITY_FAILURE"
