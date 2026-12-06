"""Selected-endpoint feasibility and planning for Stage A.

Stage A assesses the one operator-selected endpoint (and, when supplied, the
optional later ultimate target) before expensive implementation.  It does not
discover or select alternative endpoints, score routes, apply a fixed
commit-count rule, or prepare a second draft; those are Stage B.  The model
performs the semantic analysis and may return an actionable HOLD with a concrete
rationale; Python collects the mechanical evidence, enforces the workflow
constraints and owns the transition.
"""

from __future__ import annotations

import json
from typing import Any

from .git_engine import GitRepository
from .outcomes import Hold

FEASIBILITY_SCHEMA_VERSION = "1.0"

# The planner may approve work at the selected endpoint or stop with a reasoned
# HOLD.  An earlier-endpoint proposal is not a Stage A outcome.
FEASIBILITY_VERDICTS = frozenset({"feasible", "hold"})

FEASIBILITY_RESPONSE_FIELDS = frozenset(
    {"schema_version", "verdict", "rationale", "assignments", "hold"}
)

ASSIGNMENT_FIELDS = frozenset(
    {"title", "edit_paths", "acceptance_criteria", "closure_checks"}
)


def verify_endpoint_interval(
    repository: GitRepository,
    *,
    base_upstream: str,
    endpoint: str,
    target: str,
) -> dict[str, Any]:
    """Mechanically verify endpoint and ultimate-target identity and ancestry.

    The selected endpoint must be a strict descendant of the accepted upstream
    and at or before the pinned ultimate target; the ultimate target must be a
    descendant of the accepted upstream.  A violation is a HOLD, never a
    silently repaired interval.
    """

    upstream = repository.resolve_commit(base_upstream)
    selected = repository.resolve_commit(endpoint)
    ultimate = repository.resolve_commit(target)
    if selected == upstream or not repository.is_ancestor(upstream, selected):
        raise Hold(
            "selected endpoint is not a strict descendant of the accepted upstream",
            code="SELECTED_ENDPOINT_NOT_DESCENDANT",
            stage="planning",
            next_action="select an endpoint inside the pinned upstream interval",
        )
    if not repository.is_ancestor(upstream, ultimate):
        raise Hold(
            "ultimate target is not a descendant of the accepted upstream",
            code="ULTIMATE_TARGET_NOT_DESCENDANT",
            stage="planning",
            next_action="pin a target inside the accepted upstream interval",
        )
    if selected != ultimate and not repository.is_ancestor(selected, ultimate):
        raise Hold(
            "selected endpoint is not at or before the ultimate target",
            code="SELECTED_ENDPOINT_BEYOND_TARGET",
            stage="planning",
            next_action="select an endpoint at or before the pinned ultimate target",
        )
    return {
        "base_upstream": upstream,
        "selected_endpoint": selected,
        "ultimate_target": ultimate,
        "endpoint_strict_descendant": True,
        "endpoint_within_target": selected == ultimate
        or repository.is_ancestor(selected, ultimate),
    }


def build_feasibility_prompt(
    *,
    feasibility_evidence: Any,
    accepted_upstream: str,
    accepted_fork: str,
    selected_endpoint: str,
    ultimate_target: str,
) -> str:
    """Assemble the single bounded feasibility prompt for the planning turn.

    The prompt carries the accepted-fork customization, net upstream changes,
    actual deletions/renames/conflicts, the relevant Contract/Keepers/Seams, the
    exact selected endpoint, targeted current source and the optional ultimate
    target owner evidence.  It asks the planner to identify surviving or
    replaced architecture owners and to decide between direct adaptation,
    coherent same-endpoint assignments, or a reasoned HOLD.
    """

    header = (
        "You are the read-only planning role for ForkSync. Assess whether the "
        "operator-selected upstream endpoint can be adapted into the accepted "
        "fork while preserving every approved obligation. You may not select a "
        "different endpoint, run shell or Git, edit files, or delegate.\n"
        f"Accepted upstream: {accepted_upstream}\n"
        f"Accepted fork: {accepted_fork}\n"
        f"Selected endpoint: {selected_endpoint}\n"
        f"Ultimate target: {ultimate_target}\n"
        "Identify the surviving and replaced architecture owners. Decide whether "
        "direct adaptation to this endpoint is coherent, or whether the interval "
        "must be decomposed into coherent same-endpoint assignments, or whether "
        "the endpoint is unsuitable or wasteful and work must HOLD with a "
        "concrete engineering rationale.\n"
        'Reply with one raw JSON object (no Markdown fence, no prose) with '
        f'schema_version "{FEASIBILITY_SCHEMA_VERSION}", verdict "feasible" or '
        '"hold", rationale (a non-empty string), assignments (a list; empty when '
        'verdict is "hold"), and hold (an object with non-empty reason and '
        'evidence when verdict is "hold", otherwise null). Each assignment has '
        "title, edit_paths (a non-empty list of repository-relative paths), "
        "acceptance_criteria (a non-empty string) and closure_checks (a list of "
        "strings).\n"
    )
    payload = json.dumps(feasibility_evidence.payload, sort_keys=True, indent=2)
    return header + payload


def _invalid(reason: str) -> dict[str, Any]:
    return {
        "valid": False,
        "verdict": "invalid",
        "rationale": reason,
        "assignments": [],
        "hold": None,
    }


def parse_feasibility_response(text: str) -> dict[str, Any]:
    """Parse one strict feasibility response; malformed means HOLD.

    A malformed, stale or contradictory planner response is reported invalid so
    the controller HOLDs rather than acting on an unverified plan.  Only a
    well-formed ``feasible`` with coherent assignments or a well-formed ``hold``
    with a concrete rationale is accepted.
    """

    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate field: {key}")
            result[key] = value
        return result

    try:
        stripped = text.strip()
        lines = stripped.splitlines()
        if len(lines) >= 3 and lines[0] in {"```json", "```"} and lines[-1] == "```":
            stripped = "\n".join(lines[1:-1])
        parsed = json.loads(stripped, object_pairs_hook=unique)
    except (ValueError, TypeError):
        return _invalid("Malformed or contradictory feasibility response")
    if (
        not isinstance(parsed, dict)
        or set(parsed) != FEASIBILITY_RESPONSE_FIELDS
        or parsed["schema_version"] != FEASIBILITY_SCHEMA_VERSION
        or parsed["verdict"] not in FEASIBILITY_VERDICTS
        or not isinstance(parsed.get("rationale"), str)
        or not parsed["rationale"].strip()
    ):
        return _invalid("Feasibility response shape or verdict is invalid")
    if parsed["verdict"] == "feasible":
        assignments = parsed.get("assignments")
        if not isinstance(assignments, list) or not assignments:
            return _invalid("Feasible verdict without coherent assignments")
        for assignment in assignments:
            if (
                not isinstance(assignment, dict)
                or set(assignment) != ASSIGNMENT_FIELDS
                or not isinstance(assignment.get("title"), str)
                or not assignment["title"].strip()
                or not isinstance(assignment.get("edit_paths"), list)
                or not assignment["edit_paths"]
                or any(
                    not isinstance(path, str) or not path
                    for path in assignment["edit_paths"]
                )
                or not isinstance(assignment.get("acceptance_criteria"), str)
                or not assignment["acceptance_criteria"].strip()
                or not isinstance(assignment.get("closure_checks"), list)
                or any(
                    not isinstance(item, str) or not item.strip()
                    for item in assignment["closure_checks"]
                )
            ):
                return _invalid("Invalid feasibility assignment structure")
        return {
            "valid": True,
            "verdict": "feasible",
            "rationale": parsed["rationale"],
            "assignments": assignments,
            "hold": None,
        }
    hold = parsed.get("hold")
    if (
        not isinstance(hold, dict)
        or not isinstance(hold.get("reason"), str)
        or not hold["reason"].strip()
        or not isinstance(hold.get("evidence"), str)
        or not hold["evidence"].strip()
    ):
        return _invalid("Hold verdict without a concrete rationale and evidence")
    return {
        "valid": True,
        "verdict": "hold",
        "rationale": parsed["rationale"],
        "assignments": [],
        "hold": hold,
    }
