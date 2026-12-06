"""Controller-run approved validation with real exit status and bounded execution.

Only the frozen authority's commands may run, as argv with no shell, inside the
authorized checkout.  The exact candidate identity is observed before and after,
so a check that mutates the candidate or moves the branch blocks advancement
instead of being reported as a pass.  A self-report from the model is never
validation evidence.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from typing import Any, Final, Mapping, Sequence

from . import git_evidence
from .git_engine import GitRepository
from .outcomes import Hold, SecurityViolation

OUTPUT_TAIL_BYTES: Final[int] = 8 * 1024
VALIDATION_TIMEOUT_SECONDS: Final[float] = 900.0
MINIMAL_PATH: Final[str] = "/usr/bin:/bin:/usr/sbin:/sbin"


@dataclass(frozen=True)
class ValidationExecution:
    """What actually ran, with real exit statuses and bounded output."""

    status: str
    commands: tuple[tuple[str, ...], ...]
    exit_codes: tuple[int | None, ...]
    outputs: tuple[str, ...]
    timed_out_command: str | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "commands": [list(command) for command in self.commands],
            "exit_codes": [
                None if code is None else code for code in self.exit_codes
            ],
            "outputs": list(self.outputs),
            "timed_out_command": self.timed_out_command,
        }


def frozen_validation_commands(run_authority: Mapping[str, Any]) -> tuple[tuple[str, ...], ...]:
    """Read the validation entry points from the frozen run authority only.

    The candidate cannot expand this list: it is taken from the authority the
    run froze at creation, which the store already refuses to let drift.
    """

    authority = run_authority.get("validation_authority")
    if not isinstance(authority, Mapping) or not authority.get("commands"):
        raise Hold(
            "frozen validation authority is missing from the durable run",
            code="VALIDATION_AUTHORITY_MISSING",
            stage="validation",
            next_action="re-onboard the project with approved validation entry points",
        )
    commands: list[tuple[str, ...]] = []
    for command in authority["commands"]:
        if not isinstance(command, Sequence) or not command or any(
            not isinstance(part, str) or not part for part in command
        ):
            raise SecurityViolation(
                "frozen validation command is malformed",
                code="VALIDATION_COMMAND_INVALID",
                stage="validation",
            )
        commands.append(tuple(command))
    return tuple(commands)


def require_candidate_identity(
    repository: GitRepository,
    *,
    candidate_commit: str,
    candidate_tree: str,
    integration_branch: str,
) -> dict[str, Any]:
    """Bind validation to one exact clean candidate on the integration branch."""

    observation = repository.observe()
    if observation.in_progress:
        raise Hold(
            "repository has an in-progress operation while validating: "
            + ", ".join(observation.in_progress),
            code="VALIDATION_WORKSPACE_IN_PROGRESS",
            stage="validation",
            next_action="recover or abort the in-progress operation first",
        )
    if (
        observation.branch != integration_branch
        or observation.head != candidate_commit
        or observation.tree != candidate_tree
        or not observation.clean
    ):
        raise SecurityViolation(
            "workspace does not equal the exact committed candidate",
            code="VALIDATION_CANDIDATE_IDENTITY_MISMATCH",
            stage="validation",
        )
    return {
        "branch": observation.branch,
        "head": observation.head,
        "tree": observation.tree,
        "clean": observation.clean,
        "index_matches_head": observation.index_matches_head,
    }


def run_validation(
    repository: GitRepository,
    *,
    commands: tuple[tuple[str, ...], ...],
    timeout_seconds: float = VALIDATION_TIMEOUT_SECONDS,
    output_bytes: int = OUTPUT_TAIL_BYTES,
) -> ValidationExecution:
    """Execute each approved command and keep the real exit status.

    Execution is bounded per command and output is capped, and the child sees a
    minimal environment with no inherited credentials or proxy settings.
    """

    checkout = repository.checkout
    environment = {"PATH": MINIMAL_PATH, "HOME": str(checkout), "LC_ALL": "C"}
    commands_ran: list[tuple[str, ...]] = []
    exit_codes: list[int | None] = []
    outputs: list[str] = []
    for command in commands:
        try:
            completed = subprocess.run(
                list(command),
                cwd=str(checkout),
                env=environment,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return ValidationExecution(
                status="uncertain",
                commands=tuple(commands_ran),
                exit_codes=tuple(exit_codes),
                outputs=tuple(outputs),
                timed_out_command=" ".join(command),
            )
        combined = (completed.stdout + b"\n" + completed.stderr)[-output_bytes:]
        commands_ran.append(tuple(command))
        exit_codes.append(completed.returncode)
        outputs.append(combined.decode("utf-8", "backslashreplace"))
    status = (
        "succeeded" if all(code == 0 for code in exit_codes) and exit_codes else "failed"
    )
    return ValidationExecution(
        status=status,
        commands=tuple(commands_ran),
        exit_codes=tuple(exit_codes),
        outputs=tuple(outputs),
        timed_out_command=None,
    )


def validation_evidence(
    *,
    candidate_commit: str,
    identity_before: Mapping[str, Any],
    execution: ValidationExecution,
    identity_after: Mapping[str, Any],
    candidate_tree: str,
) -> dict[str, Any]:
    """Assemble durable validation evidence for one exact candidate.

    Identity is recorded on both sides of execution.  If they disagree, the
    candidate was not the thing that was validated and the evidence is refused
    by the caller before it reaches the store.
    """

    if identity_before != identity_after:
        raise SecurityViolation(
            "validation changed the candidate workspace identity",
            code="VALIDATION_IDENTITY_CHANGED",
            stage="validation",
        )
    return {
        "candidate_commit": candidate_commit,
        "candidate_tree": candidate_tree,
        "status": "succeeded" if execution.status == "succeeded" else "failed",
        "commands": [list(command) for command in execution.commands],
        "exit_codes": [
            None if code is None else code for code in execution.exit_codes
        ],
        "outputs": list(execution.outputs),
        "identity_before": dict(identity_before),
        "identity_after": dict(identity_after),
        "source": "controller-run approved validation",
    }


def keeper_obligation_checks(
    repository: GitRepository,
    *,
    candidate_commit: str,
    accepted_fork_commit: str,
    keeper_paths: Sequence[str],
) -> dict[str, Any]:
    """Show whether each named keeper obligation reaches the candidate.

    A path that moved rather than disappeared is reported as a relocation only
    when the same content blob is present somewhere else in the candidate tree,
    so verified relocation is evidence, not an assumption.
    """

    entries = git_evidence.tree_inventory(repository, candidate_commit, bound=20_000)
    by_path = {
        entry.path.decode("utf-8", "backslashreplace"): entry for entry in entries
    }
    blobs_in_tree = {entry.object_id for entry in entries}
    satisfied: list[dict[str, Any]] = []
    relocated: list[dict[str, Any]] = []
    unproven: list[dict[str, Any]] = []
    for path in keeper_paths:
        entry = by_path.get(path)
        if entry is not None:
            satisfied.append({"path": path, "blob": entry.object_id, "state": "present"})
            continue
        # Relocation is only claimable when the exact obligation content still
        # exists somewhere in the candidate tree; the obligation's own blob is
        # read from the accepted fork to make that comparison mechanical.
        fork_blob = _accepted_fork_blob(repository, accepted_fork_commit, path)
        if fork_blob is not None and fork_blob in blobs_in_tree:
            relocated.append(
                {
                    "path": path,
                    "blob": fork_blob,
                    "state": "relocated content present in candidate tree",
                }
            )
            continue
        unproven.append({"path": path, "state": "absent"})
    return {
        "candidate_commit": candidate_commit,
        "obligations": sorted(satisfied, key=lambda item: item["path"]),
        "relocations": sorted(relocated, key=lambda item: item["path"]),
        "unproven": sorted(item["path"] for item in unproven),
    }


def _accepted_fork_blob(
    repository: GitRepository, accepted_fork_commit: str, path: str
) -> str | None:
    """Find one path's blob identity inside one exact commit's tree."""

    token = path.encode("utf-8")
    for entry in git_evidence.tree_inventory(repository, accepted_fork_commit, bound=20_000):
        if entry.path == token:
            return entry.object_id
    return None
