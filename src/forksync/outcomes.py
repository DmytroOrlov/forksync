"""Small typed outcomes shared by the S1 native execution path.

A HOLD is an intentional, reportable stop.  It is distinct from a failed
operation because the caller must not treat it as success and must not retry
blindly.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class OutcomeStatus(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    INTERRUPTED = "interrupted"
    HOLD = "hold"


class ForksyncError(Exception):
    """Base error carrying a stable code and the stage that raised it."""

    def __init__(
        self,
        message: str,
        *,
        code: str,
        stage: str,
        next_action: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.stage = stage
        self.next_action = next_action

    def as_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "code": self.code,
            "stage": self.stage,
            "message": self.message,
        }
        if self.next_action is not None:
            result["next_action"] = self.next_action
        return result


class SecurityViolation(ForksyncError):
    """Authority or identity is not what the controller approved."""


class ProtocolViolation(ForksyncError):
    """A native API response is malformed or outside the supported protocol."""


class Hold(ForksyncError):
    """A bounded stop that requires operator or reconciliation attention."""


@dataclass(frozen=True)
class Outcome:
    status: OutcomeStatus
    detail: str
    evidence: dict[str, Any]

    def __post_init__(self) -> None:
        if not self.detail.strip():
            raise ValueError("outcome detail must not be empty")
        if self.status is OutcomeStatus.SUCCEEDED and not self.evidence:
            raise ValueError("a successful outcome requires evidence")

    @property
    def is_success(self) -> bool:
        return self.status is OutcomeStatus.SUCCEEDED

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status.value,
            "detail": self.detail,
            "evidence": self.evidence,
        }


def hold_from_error(exc: ForksyncError) -> Outcome:
    """Convert a bounded error into a non-success outcome for a gate report."""

    return Outcome(
        status=OutcomeStatus.HOLD,
        detail=exc.message,
        evidence=exc.as_dict(),
    )
