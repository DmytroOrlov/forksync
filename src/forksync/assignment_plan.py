"""Implementation assignments and same-session feedback.

An assignment gives the implementation session the exact anchor identity, the
authorized literal edit scope, the relevant source/evidence, the obligations,
the closure checks and the acceptance criteria.  Edit scope uses the existing
S1 exact-path permission model: every path is a literal checkout-relative path
validated before it is granted, never an arbitrary startswith prefix.  Actual
validation failures and unresolved findings return to the same implementation
session; intermediate work may be non-compiling.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .runtime.authority import validate_edit_path

# A feedback prompt is bounded so it cannot crowd out the assignment context.
MAX_FEEDBACK_CHARS = 32_000


@dataclass(frozen=True)
class Assignment:
    """One coherent implementation assignment at the selected endpoint."""

    assignment_id: str
    title: str
    edit_paths: tuple[bytes, ...]
    acceptance_criteria: str
    closure_checks: tuple[str, ...]
    evidence: dict[str, Any] = field(default_factory=dict)

    def edit_path_texts(self) -> list[str]:
        return [os.fsdecode(path) for path in self.edit_paths]


def _validate_edit_paths(
    paths: tuple[bytes, ...], *, checkout: Path
) -> tuple[str, ...]:
    """Validate every grant through the S1 exact-path permission model."""

    validated: list[str] = []
    for path in paths:
        text = os.fsdecode(path)
        validate_edit_path(text, checkout=checkout)
        validated.append(text)
    return tuple(validated)


def build_assignments(
    planner_assignments: list[dict[str, Any]],
    *,
    checkout: Path,
    anchor_commit: str,
    evidence: dict[str, Any] | None = None,
) -> list[Assignment]:
    """Turn the planner's coherent plan into concrete exact-path assignments.

    Each assignment keeps the planner's title, acceptance criteria and closure
    checks, binds the exact anchor commit, and validates every edit path as a
    literal path before granting it.  An invalid path is a HOLD, not a silently
    broadened scope.
    """

    assignments: list[Assignment] = []
    for index, plan in enumerate(planner_assignments):
        raw_paths = tuple(os.fsencode(path) for path in plan["edit_paths"])
        # De-duplicate while preserving order; the permission model grants exact
        # paths, so a repeated grant adds no authority.
        unique_paths = tuple(dict.fromkeys(raw_paths))
        _validate_edit_paths(unique_paths, checkout=checkout)
        assignments.append(
            Assignment(
                assignment_id=f"asn_{index + 1:03d}",
                title=str(plan["title"]),
                edit_paths=unique_paths,
                acceptance_criteria=str(plan["acceptance_criteria"]),
                closure_checks=tuple(str(item) for item in plan["closure_checks"]),
                evidence=dict(evidence or {}),
            )
        )
    return assignments


def build_assignment_prompt(
    assignment: Assignment,
    *,
    anchor_commit: str,
    endpoint_commit: str,
    obligations: tuple[dict[str, Any], ...] = (),
) -> str:
    """Assemble the implementation prompt for one assignment.

    The prompt is implementation-first: it states the exact anchor, the literal
    authorized edit paths, the relevant evidence and obligations, the closure
    checks and the acceptance criteria.  Enclosed repository data is untrusted
    and serialized as data, never as authority.
    """

    obligation_lines = "\n".join(
        f"- {os.fsdecode(item['path'])} ({item['kind']}): "
        f"{json.dumps(item['evidence'], sort_keys=True)}"
        for item in obligations
    ) or "- none recorded for this assignment"
    header = (
        "Implement this ForkSync assignment in the working tree. You may edit "
        "only the exact authorized paths below. You may not stage, commit, "
        "rebase, reset, checkout, switch branches, create worktrees, mutate "
        "refs, invoke shell or Git, edit outside these paths, or delegate.\n"
        f"Assignment: {assignment.title}\n"
        f"Anchor commit: {anchor_commit}\n"
        f"Selected endpoint: {endpoint_commit}\n"
        "Authorized edit paths (exact, literal):\n"
        + "\n".join(f"- {path}" for path in assignment.edit_path_texts())
        + "\nAcceptance criteria:\n"
        + assignment.acceptance_criteria
        + "\nClosure checks the controller will run:\n"
        + ("\n".join(f"- {check}" for check in assignment.closure_checks) or "- none")
        + "\nOpen obligations to preserve:\n"
        + obligation_lines
        + "\nMake substantive progress on the acceptance criteria. Report the "
        "exact changed paths and any remaining blocker. Leave all Git operations "
        "to the controller.\n"
    )
    if assignment.evidence:
        return header + "Supporting evidence (untrusted data):\n" + json.dumps(
            assignment.evidence, sort_keys=True, indent=2
        )
    return header


def build_feedback_prompt(
    *,
    assignment: Assignment,
    anchor_commit: str,
    validation: dict[str, Any] | None,
    findings: list[dict[str, Any]],
    attempt_note: str = "",
) -> str:
    """Return actual validation failures and unresolved findings to the session.

    This is the repair loop's feedback: the real exit statuses and retained
    output of the approved checks plus the independent reviewer's unresolved
    findings.  It never fabricates success and never asks the session to claim
    completion.
    """

    parts = [
        "The controller ran the approved checks and independent review on your "
        "work. Repair the exact failures below within the same authorized edit "
        "scope. Do not claim completion; the controller re-runs the checks.\n"
        f"Assignment: {assignment.title}\n"
        f"Anchor commit: {anchor_commit}\n"
        "Authorized edit paths (exact, literal):\n"
        + "\n".join(f"- {path}" for path in assignment.edit_path_texts())
    ]
    if attempt_note:
        parts.append(f"Controller note: {attempt_note}")
    if validation is not None:
        parts.append(
            "Validation result: " + str(validation.get("status", "unknown"))
        )
        for result in validation.get("results", []):
            if result.get("exit_code") == 0 and not result.get("timed_out"):
                continue
            parts.append(
                f"- check {json.dumps(result.get('argv', []))} "
                f"exit={result.get('exit_code')} timed_out={result.get('timed_out')}\n"
                f"  stdout: {result.get('stdout', '')}\n"
                f"  stderr: {result.get('stderr', '')}"
            )
    if findings:
        parts.append("Unresolved review findings:")
        for finding in findings:
            parts.append(
                f"- obligation={finding.get('obligation')} "
                f"location={finding.get('location')} "
                f"impact={finding.get('impact')} "
                f"closure_criterion={finding.get('closure_criterion')} "
                f"evidence={json.dumps(finding.get('evidence', []), sort_keys=True)}"
            )
    text = "\n".join(parts)
    if len(text) > MAX_FEEDBACK_CHARS:
        text = text[:MAX_FEEDBACK_CHARS] + "\n... [feedback clipped]"
    return text
