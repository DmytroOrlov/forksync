"""Controller-run operator validation bound to the exact candidate.

Validation executes only operator-approved argv from the frozen validation
authority.  It never assembles a shell command from model text, never runs
through a shell pipeline that masks the exit code, and verifies the candidate
identity and relevant workspace state before and after the checks so an earlier
writer or an uncertain validation effect cannot advance acceptance.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .git_engine import GitRepository
from .outcomes import Hold

# A validation check is a bounded controller-run subprocess.  The default bound
# is generous enough for a real test suite while still terminating a hung check;
# the operator may narrow it through the run limits.
DEFAULT_VALIDATION_TIMEOUT_SECONDS = 600.0

# Retained raw output is capped per stream so one chatty check cannot bloat the
# durable evidence record.  The cap is reported in the evidence, never silent.
MAX_RETAINED_OUTPUT_BYTES = 64 * 1024

# The validation subprocess runs with an explicit, minimal environment.  It is
# not the controller's own environment and not model-controlled.
_VALIDATION_ENVIRONMENT = {
    "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
    "LC_ALL": "C",
    "PYTHONDONTWRITEBYTECODE": "1",
}


@dataclass(frozen=True)
class CommandResult:
    """The actual outcome of one approved validation argv."""

    argv: tuple[str, ...]
    exit_code: int | None
    stdout: str
    stderr: str
    timed_out: bool
    stdout_truncated: bool
    stderr_truncated: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "argv": list(self.argv),
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "timed_out": self.timed_out,
            "stdout_truncated": self.stdout_truncated,
            "stderr_truncated": self.stderr_truncated,
        }


def _retain(stream: bytes | None) -> tuple[str, bool]:
    if stream is None:
        return "", False
    truncated = len(stream) > MAX_RETAINED_OUTPUT_BYTES
    return stream[:MAX_RETAINED_OUTPUT_BYTES].decode("utf-8", "backslashreplace"), truncated


def _require_workspace_at_candidate(
    repository: GitRepository,
    candidate_commit: str,
    *,
    phase: str,
) -> None:
    """Bind validation to the exact candidate workspace before and after."""

    observation = repository.observe()
    if observation.head != candidate_commit or not observation.clean:
        raise Hold(
            f"validation {phase}: the workspace is not the exact clean candidate "
            f"{candidate_commit} (head={observation.head}, clean={observation.clean})",
            code="VALIDATION_WORKSPACE_UNVERIFIED",
            stage="validation",
            next_action="restore the exact candidate workspace before validating",
        )


def _run_command(
    argv: tuple[str, ...],
    checkout: Path,
    timeout_seconds: float,
    environment: dict[str, str],
) -> CommandResult:
    try:
        completed = subprocess.run(
            list(argv),
            cwd=str(checkout),
            env=environment,
            shell=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        stdout, stdout_truncated = _retain(exc.stdout)
        stderr, stderr_truncated = _retain(exc.stderr)
        return CommandResult(
            argv=argv,
            exit_code=None,
            stdout=stdout,
            stderr=stderr,
            timed_out=True,
            stdout_truncated=stdout_truncated,
            stderr_truncated=stderr_truncated,
        )
    except OSError as exc:
        return CommandResult(
            argv=argv,
            exit_code=None,
            stdout="",
            stderr=f"validation command could not run: {exc}",
            timed_out=False,
            stdout_truncated=False,
            stderr_truncated=False,
        )
    stdout, stdout_truncated = _retain(completed.stdout)
    stderr, stderr_truncated = _retain(completed.stderr)
    return CommandResult(
        argv=argv,
        exit_code=completed.returncode,
        stdout=stdout,
        stderr=stderr,
        timed_out=False,
        stdout_truncated=stdout_truncated,
        stderr_truncated=stderr_truncated,
    )


def validate_candidate(
    repository: GitRepository,
    *,
    candidate_commit: str,
    commands: tuple[tuple[str, ...], ...],
    checkout: Path,
    timeout_seconds: float = DEFAULT_VALIDATION_TIMEOUT_SECONDS,
    environment: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Run every approved validation argv against the exact candidate.

    Success requires the workspace to be the exact clean candidate before and
    after the checks and every approved command to exit 0.  The returned record
    is bound to ``candidate_commit`` and carries the real exit status and the
    retained output of each check, ready for the store's candidate evidence.
    """

    if not commands:
        raise Hold(
            "validation authority has no approved commands",
            code="VALIDATION_AUTHORITY_EMPTY",
            stage="validation",
            next_action="supply approved validation entry points for this project",
        )
    run_env = dict(environment if environment is not None else _VALIDATION_ENVIRONMENT)
    _require_workspace_at_candidate(repository, candidate_commit, phase="before")
    results = [
        _run_command(argv, Path(checkout), timeout_seconds, run_env)
        for argv in commands
    ]
    _require_workspace_at_candidate(repository, candidate_commit, phase="after")
    succeeded = all(
        result.exit_code == 0 and not result.timed_out for result in results
    )
    return {
        "candidate_commit": candidate_commit,
        "status": "succeeded" if succeeded else "failed",
        "commands": [list(argv) for argv in commands],
        "results": [result.as_dict() for result in results],
        "timeout_seconds": timeout_seconds,
        "environment_keys": sorted(run_env),
    }
