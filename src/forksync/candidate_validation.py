"""Controller-run validation of one exact candidate (T016).

Only operator-approved argv runs, with ``shell=False``, in the authorized checkout,
under a bounded timeout, with the real exit status recorded.  Candidate and
source identity are proven before and after execution, and any uncertainty -
a timeout, a changed workspace, an in-progress Git operation - blocks
advancement instead of being reported as a failure the model can argue with.

Keeper integrity is checked mechanically here: an approved keeper path that
disappears without an approved relocation is a blocker, and an approved
relocation is only satisfied when its replacement path exists in the candidate.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from .git_engine import GitRepository
from .outcomes import Hold
from .project_inputs import KeeperObligation, KeeperRelocation, ProjectInputs
from .store import OperationAuthority, RepositoryLock

# A validation process is bounded by the operator-approved timeout; output is
# retained up to this many bytes per stream so evidence cannot grow unbounded.
VALIDATION_OUTPUT_BYTES = 64 * 1024

# Validation sees a minimal, candidate-independent environment.  Nothing about
# the operator's shell, credentials or home directory is inherited.
VALIDATION_ENVIRONMENT = {
    "PATH": "/usr/bin:/bin",
    "LC_ALL": "C",
    "PYTHONDONTWRITEBYTECODE": "1",
    "GIT_NAMESPACE": "",
}


@dataclass(frozen=True)
class ValidationReport:
    """Result of one approved validation pass over one exact candidate."""

    status: str
    commands: tuple[tuple[str, ...], ...]
    exit_codes: tuple[int | None, ...]
    stdout_tail: str
    stderr_tail: str
    identity_before: dict[str, Any]
    identity_after: dict[str, Any]
    reason: str | None = None

    @property
    def passed(self) -> bool:
        return self.status == "succeeded"

    def as_evidence(self, candidate_commit: str) -> dict[str, Any]:
        """The payload durable promotion requires before it will proceed."""

        return {
            "candidate_commit": candidate_commit,
            "status": self.status,
            "commands": [list(command) for command in self.commands],
            "exit_codes": list(self.exit_codes),
            "stdout_tail": self.stdout_tail,
            "stderr_tail": self.stderr_tail,
            "identity_before": self.identity_before,
            "identity_after": self.identity_after,
            "reason": self.reason,
        }


def _identity_payload(
    observation: Any,
) -> dict[str, Any]:
    return {
        "branch": observation.branch,
        "head": observation.head,
        "tree": observation.tree,
        "clean": observation.clean,
        "in_progress": list(observation.in_progress),
    }


def run_candidate_validation(
    repository: GitRepository,
    lock: RepositoryLock,
    *,
    authority: OperationAuthority,
    inputs: ProjectInputs,
    expected_commit: str,
) -> ValidationReport:
    """Run every approved entry point against the exact candidate checkout.

    The workspace must present ``expected_commit`` before and after execution;
    a command that changes tracked content, leaves the repository dirty or
    starts a Git operation makes the result uncertain rather than failed.
    """

    commands = tuple(inputs.validation.commands)
    if not commands:
        raise Hold(
            "no approved validation entry point is available",
            code="VALIDATION_AUTHORITY_MISSING",
            stage="validation",
            next_action="approve an executable validation entry point",
        )
    before = repository.verify_admission(lock, authority, require_clean=True)
    if before.head != expected_commit:
        raise Hold(
            "the checkout does not present the exact candidate commit",
            code="VALIDATION_SUBJECT_MISMATCH",
            stage="validation",
            next_action="restore the exact candidate before validating",
        )
    identity_before = _identity_payload(before)
    checkout = repository.checkout
    timeout_seconds = min(
        inputs.limits.validation_timeout_seconds,
        inputs.validation.timeout_seconds,
    )
    exit_codes: list[int | None] = []
    stdout_parts: list[str] = []
    stderr_parts: list[str] = []
    for command in commands:
        try:
            completed = subprocess.run(
                list(command),
                cwd=str(checkout),
                env=dict(VALIDATION_ENVIRONMENT),
                shell=False,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            return ValidationReport(
                status="uncertain",
                commands=commands,
                exit_codes=tuple(exit_codes) + (None,),
                stdout_tail=_tail(stdout_parts, exc.stdout),
                stderr_tail=_tail(stderr_parts, exc.stderr)
                + f"\nvalidation timed out after {timeout_seconds} seconds",
                identity_before=identity_before,
                identity_after=_identity_payload(repository.observe()),
                reason="VALIDATION_TIMEOUT",
            )
        except OSError as exc:
            return ValidationReport(
                status="uncertain",
                commands=commands,
                exit_codes=tuple(exit_codes) + (None,),
                stdout_tail=_tail(stdout_parts, b""),
                stderr_tail=_tail(stderr_parts, str(exc).encode("utf-8")),
                identity_before=identity_before,
                identity_after=_identity_payload(repository.observe()),
                reason="VALIDATION_ENTRY_UNEXECUTABLE",
            )
        exit_codes.append(completed.returncode)
        stdout_parts.append(completed.stdout.decode("utf-8", errors="replace"))
        stderr_parts.append(completed.stderr.decode("utf-8", errors="replace"))
        if completed.returncode != 0:
            return ValidationReport(
                status="failed",
                commands=commands,
                exit_codes=tuple(exit_codes),
                stdout_tail="\n".join(stdout_parts)[-VALIDATION_OUTPUT_BYTES:],
                stderr_tail="\n".join(stderr_parts)[-VALIDATION_OUTPUT_BYTES:],
                identity_before=identity_before,
                identity_after=_identity_payload(repository.observe()),
                reason=f"VALIDATION_EXIT_{completed.returncode}",
            )
    after = repository.verify_admission(lock, authority, require_clean=True)
    identity_after = _identity_payload(after)
    if after.head != expected_commit or after.tree != before.tree:
        raise Hold(
            "validation changed the candidate or its checkout; the result is "
            "uncertain and cannot advance",
            code="VALIDATION_SUBJECT_CHANGED",
            stage="validation",
            next_action="restore the exact candidate and revalidate",
        )
    if after.in_progress or not after.clean:
        raise Hold(
            "an active writer or unfinished Git operation leaves validation uncertain",
            code="VALIDATION_EFFECT_UNCERTAIN",
            stage="validation",
            next_action="reconcile the workspace before advancing",
        )
    return ValidationReport(
        status="succeeded",
        commands=commands,
        exit_codes=tuple(exit_codes),
        stdout_tail="\n".join(stdout_parts)[-VALIDATION_OUTPUT_BYTES:],
        stderr_tail="\n".join(stderr_parts)[-VALIDATION_OUTPUT_BYTES:],
        identity_before=identity_before,
        identity_after=identity_after,
    )


def _tail(parts: Sequence[str], raw: bytes | None) -> str:
    joined = "\n".join(parts)
    if raw:
        joined += raw.decode("utf-8", errors="replace")
    return joined[-VALIDATION_OUTPUT_BYTES:]


def verify_keeper_integrity(
    repository: GitRepository,
    *,
    candidate_commit: str,
    accepted_fork_commit: str,
    obligations: tuple[KeeperObligation, ...],
    relocations: tuple[KeeperRelocation, ...],
) -> dict[str, Any]:
    """Prove each keeper obligation still holds in the candidate.

    A relocated keeper is satisfied only by its approved replacement path
    existing in the candidate tree; the mapping itself is recorded so the
    accepted checkpoint carries the keeper ID with old and new paths.
    """

    relocated = {relocation.keeper_id: relocation for relocation in relocations}
    observed: list[dict[str, Any]] = []
    blockers: list[str] = []
    for obligation in obligations:
        path = obligation.path.encode("utf-8")
        present = repository.path_exists_in_commit(candidate_commit, path)
        entry: dict[str, Any] = {
            "keeper_id": obligation.keeper_id,
            "path": obligation.path,
            "present_in_candidate": present,
            "present_in_accepted_fork": repository.path_exists_in_commit(
                accepted_fork_commit, path
            ),
        }
        if present:
            entry["disposition"] = "preserved"
        elif obligation.keeper_id in relocated:
            replacement = relocated[obligation.keeper_id]
            if repository.path_exists_in_commit(
                candidate_commit, replacement.new_path.encode("utf-8")
            ):
                entry["disposition"] = "verified_relocation"
                entry["relocation"] = {
                    "keeper_id": replacement.keeper_id,
                    "old_path": replacement.old_path,
                    "new_path": replacement.new_path,
                }
            else:
                blockers.append(
                    f"keeper {obligation.keeper_id} relocated to an absent path: "
                    f"{replacement.new_path}"
                )
                entry["disposition"] = "relocation_target_absent"
        else:
            blockers.append(
                f"keeper {obligation.keeper_id} coverage disappeared: {obligation.path}"
            )
            entry["disposition"] = "coverage_removed"
        observed.append(entry)
    return {"keepers": observed, "blockers": blockers}
