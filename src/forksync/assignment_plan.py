"""Assignment identity, scope, closure checks and validation feedback.

An assignment is the unit of attributable work: a bounded path scope, the conflict
obligations it must close, and the criterion the controller can check mechanically
afterwards.  Planning and implementation requests carry the controller's own
evidence to the model, and a failed validation returns to the *same* implementation
session instead of starting a fresh attempt with no memory.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from . import git_evidence
from .git_engine import DraftResult, GitRepository
from .outcomes import Hold

MAX_REQUEST_BYTES: int = 24 * 1024


@dataclass(frozen=True)
class Assignment:
    """One attributable unit of work inside one endpoint attempt."""

    assignment_id: str
    index: int
    scope_paths: tuple[bytes, ...]
    obligation_paths: tuple[bytes, ...]
    acceptance_criteria: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "assignment_id": self.assignment_id,
            "index": self.index,
            "scope_paths": [
                path.decode("utf-8", "backslashreplace") for path in self.scope_paths
            ],
            "obligation_paths": [
                path.decode("utf-8", "backslashreplace")
                for path in self.obligation_paths
            ],
            "acceptance_criteria": dict(self.acceptance_criteria),
        }


def plan_assignments(
    *,
    attempt_id: str,
    slices: Sequence[tuple[bytes, ...]],
    conflicted_paths: Sequence[bytes],
) -> tuple[Assignment, ...]:
    """Derive deterministic assignments from the durable draft evidence.

    Identity is derived from the attempt and the slice index, so a resumed run
    re-plans the same identifiers and the store recognizes them instead of
    inventing a second ledger for the same work.
    """

    conflicted = set(conflicted_paths)
    planned: list[Assignment] = []
    for index, slice_paths in enumerate(slices):
        obligations = tuple(
            path for path in slice_paths if path in conflicted
        )
        planned.append(
            Assignment(
                assignment_id=f"asg_{attempt_id}_{index:03d}",
                index=index,
                scope_paths=tuple(slice_paths),
                obligation_paths=obligations,
                acceptance_criteria={
                    "obligations": [
                        path.decode("utf-8", "backslashreplace")
                        for path in obligations
                    ],
                    "closure": (
                        "every obligation path reaches the final candidate tree "
                        "with one resolved content side"
                    ),
                },
            )
        )
    return tuple(planned)


def plan_repair_assignments(
    *,
    attempt_id: str,
    failing_paths: Sequence[bytes],
    start_index: int,
) -> tuple[Assignment, ...]:
    """Scope bounded repair work to the paths the approved checks reported."""

    if not failing_paths:
        return ()
    ordered = tuple(sorted(set(failing_paths)))
    return (
        Assignment(
            assignment_id=f"rep_{attempt_id}_{start_index:03d}",
            index=start_index,
            scope_paths=ordered,
            obligation_paths=(),
            acceptance_criteria={
                "reason": "approved validation or review reported these paths",
                "closure": "the same approved checks pass on the repaired candidate",
            },
        ),
    )


def planning_request(
    *,
    project_id: str,
    run_id: str,
    attempt_id: str,
    endpoint_commit: str,
    base_upstream_commit: str,
    base_fork_commit: str,
    ultimate_target_commit: str | None,
    assessment: Mapping[str, Any],
    draft: DraftResult,
    repository: GitRepository,
    keeper_paths: Sequence[str],
    max_bytes: int = MAX_REQUEST_BYTES,
) -> str:
    """Ask the planner to plan at the selected endpoint with real evidence.

    Everything below is controller-owned mechanical evidence: the accepted pair,
    the selected endpoint, conflict sides already read from the retained draft
    stages, and the keeper obligations the candidate must keep reachable.  The
    model is not asked to search history or to re-derive the draft.
    """

    stages = {
        path.decode("utf-8", "backslashreplace"): git_evidence.conflict_stage_evidence(
            repository, draft, path
        )
        for path in draft.conflicted_paths
    }
    sections = [
        "ForkSync planning request for one selected endpoint.",
        f"project={project_id} run={run_id} attempt={attempt_id}",
        f"accepted_upstream={base_upstream_commit}",
        f"accepted_fork={base_fork_commit}",
        f"selected_endpoint={endpoint_commit} (do not choose another endpoint)",
        f"ultimate_target={ultimate_target_commit or 'none: endpoint is the target'}",
        f"feasibility={assessment['decision']}: {assessment['rationale']}",
        f"net_upstream_delta_paths={assessment['evidence']['net_upstream_delta_paths']}",
        f"fork_delta_paths={assessment['evidence']['fork_delta_paths']}",
        f"conflicted_paths={len(draft.conflicted_paths)}",
        f"keeper_obligations={', '.join(keeper_paths) or 'none named'}",
        "Plan coherent assignments for exactly this endpoint and report which "
        "paths each assignment owns.",
    ]
    for path, evidence in stages.items():
        rendered = [
            f"stage {item['stage']}: "
            f"{item.get('object_id', 'absent')}"
            + (
                f" excerpt={item['excerpt'][:600]!r}"
                if item.get("excerpt")
                else ""
            )
            for item in evidence
            if item.get("present")
        ]
        sections.append(f"conflict {path}: " + "; ".join(rendered))
    payload = "\n".join(sections)
    if len(payload.encode("utf-8")) > max_bytes:
        raise Hold(
            "planning request exceeds its byte bound; the conflict evidence must be "
            "narrowed before dispatch",
            code="PLANNING_REQUEST_TOO_LARGE",
            stage="assignment_plan",
            next_action="select a narrower endpoint or reduce the conflict evidence",
        )
    return payload


def implementation_request(
    assignment: Assignment,
    *,
    endpoint_commit: str,
    stage_evidence: Sequence[Mapping[str, Any]],
    instructions: str,
) -> str:
    """Ask one implementation turn to finish exactly its own scope."""

    scope = [
        path.decode("utf-8", "backslashreplace")
        for path in assignment.scope_paths
    ]
    stages = [
        f"stage {item['stage']}: {item.get('object_id', 'absent')}"
        for item in stage_evidence
        if item.get("present")
    ]
    return "\n".join(
        [
            f"ForkSync assignment {assignment.assignment_id}.",
            f"selected_endpoint={endpoint_commit}",
            f"edit only these paths: {', '.join(scope) or '(none)'}",
            f"obligations to close: {', '.join(assignment.acceptance_criteria['obligations']) or '(none)'}",
            f"closure: {assignment.acceptance_criteria['closure']}",
            instructions,
            "Conflict sides already read by the controller: "
            + ("; ".join(stages) if stages else "(no conflict stages)"),
        ]
    )


def validation_feedback(
    assignment: Assignment, validation: Mapping[str, Any]
) -> str:
    """Return a failed check to the same implementation session.

    The feedback quotes the actual exit statuses and bounded output tails, so
    the session repairs against real evidence instead of a guess.
    """

    commands = validation.get("commands", ())
    exit_codes = validation.get("exit_codes", ())
    outputs = validation.get("outputs", ())
    lines = [
        f"The approved checks for assignment {assignment.assignment_id} "
        f"did not pass (status={validation.get('status')}).",
    ]
    for command, code, output in zip(commands, exit_codes, outputs):
        lines.append(
            "command "
            + " ".join(command)
            + f" exited {code}:\n{(output or '')[:2000]}"
        )
    lines.append(
        "Fix the reported failure inside this assignment's scope, then stop. "
        "Do not change the approved checks or the endpoint."
    )
    return "\n".join(lines)
