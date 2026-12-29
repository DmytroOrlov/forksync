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
import signal
import tempfile
import time
from collections.abc import Callable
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
    writer_quiescence_verified: bool = True

    def as_dict(self) -> dict[str, Any]:
        return {
            "argv": list(self.argv),
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "timed_out": self.timed_out,
            "writer_quiescence_verified": self.writer_quiescence_verified,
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
    expected_branch: str | None,
) -> None:
    """Bind validation to the exact candidate workspace before and after."""

    observation = repository.observe()
    if (observation.head != candidate_commit or not observation.clean
        or (expected_branch is not None and observation.branch != expected_branch)
    ):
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
    deadline: float,
    environment: dict[str, str],
    interrupted: Callable[[], bool] | None,
) -> CommandResult:
    # File-backed output avoids waiting on a descendant that inherited a pipe.
    with tempfile.TemporaryFile() as stdout_file, tempfile.TemporaryFile() as stderr_file:
        try:
            process = subprocess.Popen(
                argv, cwd=checkout, env=environment, stdin=subprocess.DEVNULL,
                stdout=stdout_file, stderr=stderr_file, start_new_session=True,
            )
        except OSError as exc:
            return CommandResult(
                argv, None, "", f"validation command could not run: {exc}",
                False, False, False,
            )
        timed_out = False
        while process.poll() is None:
            remaining = deadline - time.monotonic()
            timed_out = remaining <= 0
            if timed_out or (interrupted is not None and interrupted()):
                break
            try:
                process.wait(timeout=min(remaining, 0.1))
            except subprocess.TimeoutExpired:
                continue
        uncertain = process.returncode is None
        try:
            os.killpg(process.pid, signal.SIGKILL if uncertain else 0)
        except ProcessLookupError:
            pass
        else:
            # Even a successful leader can leave a writer in its process group.
            uncertain = True
        if process.returncode is None:
            try:
                process.wait(timeout=0.2)
            except subprocess.TimeoutExpired:
                pass
        stdout_file.seek(0)
        stderr_file.seek(0)
        stdout, stdout_truncated = _retain(stdout_file.read(MAX_RETAINED_OUTPUT_BYTES + 1))
        stderr, stderr_truncated = _retain(stderr_file.read(MAX_RETAINED_OUTPUT_BYTES + 1))
        return CommandResult(
            argv, process.returncode, stdout, stderr,
            timed_out, stdout_truncated, stderr_truncated, not uncertain,
        )


def validate_candidate(
    repository: GitRepository,
    *,
    candidate_commit: str,
    commands: tuple[tuple[str, ...], ...],
    timeout_seconds: float = DEFAULT_VALIDATION_TIMEOUT_SECONDS,
    environment: dict[str, str] | None = None,
    interrupted: Callable[[], bool] | None = None,
    expected_branch: str | None = None,
) -> dict[str, Any]:
    """Run every approved validation argv against the exact candidate.

    Success requires the workspace to be the exact clean candidate before and
    after the checks and every approved command to exit 0.  Validation always
    runs in the repository's own authorized checkout; there is no independent
    checkout choice that could validate one repository while reporting another.
    The returned record is bound to ``candidate_commit`` and carries the real
    exit status and retained output of each check.
    """

    if not commands:
        raise Hold(
            "validation authority has no approved commands",
            code="VALIDATION_AUTHORITY_EMPTY",
            stage="validation",
            next_action="supply approved validation entry points for this project",
        )
    checkout = repository.checkout
    run_env = dict(environment if environment is not None else _VALIDATION_ENVIRONMENT)
    _require_workspace_at_candidate(repository, candidate_commit, phase="before", expected_branch=expected_branch)
    deadline = time.monotonic() + min(timeout_seconds, DEFAULT_VALIDATION_TIMEOUT_SECONDS)
    results = []
    for argv in commands:
        if time.monotonic() >= deadline or (interrupted is not None and interrupted()):
            raise Hold(
                "validation stopped before all approved commands ran",
                code="VALIDATION_STOPPED", stage="validation",
                next_action="inspect the retained validation effect",
            )
        result = _run_command(argv, checkout, deadline, run_env, interrupted)
        results.append(result)
        if not result.writer_quiescence_verified:
            break
    _require_workspace_at_candidate(repository, candidate_commit, phase="after", expected_branch=expected_branch)
    succeeded = all(
        result.exit_code == 0 and result.writer_quiescence_verified for result in results
    )
    return {
        "candidate_commit": candidate_commit,
        "status": "succeeded" if succeeded else "failed",
        "commands": [list(argv) for argv in commands],
        "results": [result.as_dict() for result in results],
        "timeout_seconds": timeout_seconds,
        "environment_keys": sorted(run_env),
    }
