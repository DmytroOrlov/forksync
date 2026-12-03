"""Target-first endpoint selection and controller-owned advance preparation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .errors import BlockedError, InvalidInputError, SecurityFailure
from .evidence.collector import EndpointEvidence
from .gitops.topology import is_ancestor, observation_of, resolve_commit
from .ids import validate_id
from .state.persistence import Persistence
from .state.promotion import resolve_acceptance_kind
from .state.repositories import BatchRecord, CandidateRecord, CheckpointRecord


@dataclass(frozen=True)
class WorkloadPolicy:
    max_direct_workload: int = 12
    max_assignment_workload: int = 6
    max_assignments: int = 4
    max_conflicts: int = 2
    max_replaced_owners: int = 2
    max_earlier_endpoints: int = 4


@dataclass(frozen=True)
class TargetFirstRequest:
    upstream_base: str
    accepted_fork: str
    target: str
    target_evidence: EndpointEvidence
    earlier_endpoints: tuple[EndpointEvidence, ...] = ()
    policy: WorkloadPolicy = WorkloadPolicy()


@dataclass(frozen=True)
class TargetSelection:
    outcome: str
    batch_end: str
    selection_reason: str
    assignment_groups: tuple[tuple[str, ...], ...]
    preserved_keepers: tuple[str, ...]
    preserved_security_boundaries: tuple[str, ...]
    reasons: tuple[str, ...]
    evidence: dict


def _workload(evidence: EndpointEvidence) -> int:
    return (
        len(evidence.changed_paths)
        + len(evidence.deleted_paths)
        + 2 * len(evidence.conflict_paths)
        + 2 * len(evidence.replaced_owners)
        + len(evidence.dependencies)
    )


def _directly_manageable(
    evidence: EndpointEvidence, policy: WorkloadPolicy
) -> bool:
    return (
        _workload(evidence) <= policy.max_direct_workload
        and len(evidence.conflict_paths) <= policy.max_conflicts
        and len(evidence.replaced_owners) <= policy.max_replaced_owners
    )


def _coherent_decomposition(
    evidence: EndpointEvidence, policy: WorkloadPolicy
) -> tuple[tuple[str, ...], ...] | None:
    groups = tuple(
        tuple(sorted(group)) for group in evidence.coherent_groups if group
    )
    if not groups or len(groups) > policy.max_assignments:
        return None
    if any(len(group) > policy.max_assignment_workload for group in groups):
        return None
    covered = {path for group in groups for path in group}
    expected = set(evidence.changed_paths) | set(evidence.deleted_paths)
    if expected - covered:
        return None
    return groups


def _assessment(
    evidence: EndpointEvidence, policy: WorkloadPolicy
) -> tuple[str, tuple[str, ...]]:
    if evidence.requires_evidence:
        return "needs_evidence", tuple(evidence.requires_evidence)
    if evidence.keeper_risk:
        return "unsafe", ("keeper_risk",)
    if evidence.security_risk:
        return "unsafe", ("security_risk",)
    if _directly_manageable(evidence, policy):
        return "manageable", ()
    if _coherent_decomposition(evidence, policy) is not None:
        return "decomposable", ()
    return "too_large", ()


def _selection(
    outcome: str,
    evidence: EndpointEvidence,
    groups: tuple[tuple[str, ...], ...],
    reasons: tuple[str, ...],
    *,
    target: str,
) -> TargetSelection:
    reason_map = {
        "target_selected": "target_selected",
        "assignment_decomposition": "assignment_decomposition",
        "earlier_endpoint_selected": "earlier_endpoint_selected",
        "needs_evidence": "needs_evidence",
        "hold": "hold",
    }
    if outcome not in reason_map:
        raise InvalidInputError(
            f"unsupported target-first outcome: {outcome}",
            code="TARGET_FIRST_OUTCOME",
            stage="maintenance",
        )
    return TargetSelection(
        outcome=outcome,
        batch_end=evidence.endpoint,
        selection_reason=reason_map[outcome],
        assignment_groups=groups,
        preserved_keepers=tuple(evidence.keeper_ids),
        preserved_security_boundaries=tuple(evidence.security_boundaries),
        reasons=reasons,
        evidence={
            "requested_target": target,
            "selected_endpoint": evidence.endpoint,
            "workload": _workload(evidence),
            "changed_paths": len(evidence.changed_paths),
            "deleted_paths": len(evidence.deleted_paths),
            "conflicts": len(evidence.conflict_paths),
            "surviving_owners": list(evidence.surviving_owners),
            "replaced_owners": list(evidence.replaced_owners),
            "dependencies": list(evidence.dependencies),
            "keepers": list(evidence.keeper_ids),
            "security_boundaries": list(evidence.security_boundaries),
            "decomposition": [list(group) for group in groups],
            "reasons": list(reasons),
        },
    )


def select_target_first(request: TargetFirstRequest) -> TargetSelection:
    """Evaluate the final target first, then a bounded set of earlier endpoints."""

    if request.target_evidence.endpoint != request.target:
        raise InvalidInputError(
            "target evidence does not identify the requested target",
            code="TARGET_FIRST_EVIDENCE",
            stage="maintenance",
        )
    policy = request.policy
    target_assessment, target_reasons = _assessment(
        request.target_evidence, policy
    )
    if target_assessment == "needs_evidence":
        return _selection(
            "needs_evidence",
            request.target_evidence,
            (),
            ("target_requires_evidence", *target_reasons),
            target=request.target,
        )
    if target_assessment == "manageable":
        evidence = request.target_evidence
        groups = (
            tuple(sorted(evidence.changed_paths + evidence.deleted_paths)),
        )
        return _selection(
            "target_selected", evidence, groups, (), target=request.target
        )
    if target_assessment == "decomposable":
        groups = _coherent_decomposition(request.target_evidence, policy) or ()
        return _selection(
            "assignment_decomposition",
            request.target_evidence,
            groups,
            ("coherent_internal_decomposition",),
            target=request.target,
        )

    earlier = request.earlier_endpoints[-policy.max_earlier_endpoints :]
    skipped: list[str] = []
    evidence_missing = False
    for evidence in reversed(earlier):
        assessment, reasons = _assessment(evidence, policy)
        if assessment == "needs_evidence":
            evidence_missing = True
            skipped.extend(f"{evidence.endpoint}:{reason}" for reason in reasons)
            continue
        if assessment == "unsafe":
            skipped.extend(f"{evidence.endpoint}:{reason}" for reason in reasons)
            continue
        if assessment == "manageable":
            groups = (
                tuple(sorted(evidence.changed_paths + evidence.deleted_paths)),
            )
        elif assessment == "decomposable":
            groups = _coherent_decomposition(evidence, policy) or ()
        else:
            skipped.append(f"{evidence.endpoint}:too_large")
            continue
        return _selection(
            "earlier_endpoint_selected",
            evidence,
            groups,
            (
                "target_interval_too_large",
                *target_reasons,
                *skipped,
            ),
            target=request.target,
        )
    if evidence_missing:
        return _selection(
            "needs_evidence",
            request.target_evidence,
            (),
            ("target_interval_too_large", *target_reasons, *skipped),
            target=request.target,
        )
    return _selection(
        "hold",
        request.target_evidence,
        (),
        ("target_interval_too_large", *target_reasons, *skipped),
        target=request.target,
    )


def create_batch_for_selection(
    persistence: Persistence,
    run_id: str,
    request: TargetFirstRequest,
    selection: TargetSelection,
) -> BatchRecord:
    if selection.outcome not in {
        "target_selected",
        "assignment_decomposition",
        "earlier_endpoint_selected",
    }:
        raise BlockedError(
            f"target-first selection cannot create a batch: {selection.outcome}",
            code="HOLD_TARGET_FIRST",
            stage="maintenance",
            next_action="supply missing evidence or choose a supported endpoint",
        )
    return persistence.repositories.create_batch(
        run_id,
        start_upstream=request.upstream_base,
        end_upstream=selection.batch_end,
        selection_reason=selection.selection_reason,
    )


def create_initial_candidate(
    persistence: Persistence,
    *,
    run_id: str,
    repository: Path | str,
    branch: str,
    upstream_sha: str,
    fork_sha: str,
) -> CandidateRecord:
    """Capture the exact existing U0/F0 pair without fabricating a parent."""

    validate_id(run_id, "run")
    persistence.repositories.get_run(run_id)
    if (
        persistence.repositories.find_accepted_checkpoint_for_run(run_id)
        is not None
    ):
        raise BlockedError(
            "initial acceptance is already established for this run",
            code="HOLD_INITIAL_ACCEPTANCE_ALREADY_EXISTS",
            stage="maintenance",
            next_action="use ordinary migration acceptance from the accepted base",
        )
    observation = observation_of(repository)
    upstream = resolve_commit(observation.root, upstream_sha)
    fork = resolve_commit(observation.root, fork_sha)
    if observation.branch != branch:
        raise BlockedError(
            "initial candidate requires the authorized integration branch",
            code="HOLD_INITIAL_BRANCH",
            stage="maintenance",
        )
    if observation.head != fork:
        raise BlockedError(
            "initial candidate HEAD does not equal the declared fork commit",
            code="HOLD_INITIAL_HEAD",
            stage="maintenance",
        )
    if not observation.clean:
        raise BlockedError(
            "initial candidate requires a clean worktree",
            code="HOLD_INITIAL_DIRTY",
            stage="maintenance",
        )
    if not is_ancestor(observation.root, upstream, fork):
        raise SecurityFailure(
            "declared upstream base is not an ancestor of the fork commit",
            code="INITIAL_ANCESTRY",
            stage="maintenance",
        )
    return persistence.repositories.create_candidate(
        run_id,
        upstream_sha=upstream,
        acceptance_kind=resolve_acceptance_kind("initial", None),
        head_sha=observation.head,
        tree_sha=observation.tree,
        branch=branch,
        untracked_manifest=[],
        status="committed",
    )
