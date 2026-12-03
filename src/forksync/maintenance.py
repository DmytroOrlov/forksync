"""Target-first endpoint selection and controller-owned advance preparation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .assignment.builder import build_assignment
from .errors import BlockedError, InvalidInputError, SecurityFailure
from .evidence.collector import (
    EndpointEvidence, collect_assignment_evidence, collect_upstream_change, evidence_from_change,
)
from .gitops.draft import capture_edit_baseline, require_authorized_edit
from .gitops.topology import is_ancestor, resolve_commit
from .gitops.transaction import commit_candidate_repair, continue_rebase, start_rebase
from .ids import new_id, validate_id
from .projects import pin_target, require_accepted_base, require_checkout_authority
from .state.db import now_ms
from .state.persistence import Persistence
from .state.promotion import PromotionContext, promote_candidate, resolve_acceptance_kind
from .state.repositories import BatchRecord, CandidateRecord, CheckpointRecord
from .validation.keepers import approved_keepers
from .validation.policy import validation_definition, verify_validation_inputs
from .validation.review import review_candidate
from .validation.runner import require_committed_candidate, validate_candidate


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
    run, registration, _lease = require_checkout_authority(
        persistence, run_id, repository, branch
    )
    if (
        run.start_checkpoint_id is not None
        or persistence.repositories.project_has_real_checkpoint(run.project_id)
        or persistence.repositories.find_accepted_checkpoint_for_run(run_id) is not None
    ):
        raise BlockedError(
            "initial acceptance is already established for this run",
            code="HOLD_INITIAL_ACCEPTANCE_ALREADY_EXISTS",
            stage="maintenance",
            next_action="use ordinary migration acceptance from the accepted base",
        )
    observation = registration.observation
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
    if not observation.clean or observation.in_progress is not None:
        raise BlockedError(
            "initial candidate requires a clean checkout without an in-progress Git operation",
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


def maintain_checkpoint(
    persistence, executor, *, repository, branch, contract_id, validation_definition_id,
    initial_pair=None, target=None,
):
    """Accept an exact initial pair or advance the run's approved starting checkpoint.

    The initial pair is (upstream commit, existing fork commit). The executor is
    the existing protected ordinary-prompt boundary.
    """
    run, registration, lease = require_checkout_authority(
        persistence, executor.run_id, repository, branch
    )
    root = registration.observation.root
    if executor.scope != str(root) or executor.repositories is not persistence.repositories:
        raise SecurityFailure(
            "maintenance executor is outside the authorized checkout or project state",
            code="MAINTENANCE_EXECUTOR_SCOPE",
            stage="maintenance",
        )
    definition = validation_definition(persistence, validation_definition_id)
    if (definition["project_id"], definition["contract_id"], definition["cwd"]) != (
        run.project_id, contract_id, str(root)
    ):
        raise SecurityFailure(
            "validation policy is outside approved maintenance authority",
            code="VALIDATION_POLICY_SCOPE",
            stage="maintenance",
        )
    verify_validation_inputs(definition)
    base = None
    assignment_id = None
    implementation_turns = 0
    if initial_pair is not None:
        upstream, fork = initial_pair
        if resolve_commit(root, upstream) != definition["upstream_sha"]:
            _hold(persistence, run, "validation", "no approved validation for the initial upstream")
        candidate = create_initial_candidate(
            persistence, run_id=run.run_id, repository=root, branch=branch,
            upstream_sha=upstream, fork_sha=fork,
        )
    else:
        base = require_accepted_base(persistence, run, run.start_checkpoint_id, root)
        pinned = pin_target(persistence, run.run_id, root, target)
        keepers = approved_keepers(persistence, contract_id)
        change = collect_upstream_change(
            root, base.upstream_sha, pinned, accepted_fork=base.fork_sha
        )
        request = TargetFirstRequest(
            base.upstream_sha, base.fork_sha, pinned,
            evidence_from_change(change, keeper_ids=tuple(k["keeper_id"] for k in keepers)),
        )
        selection = select_target_first(request)
        if selection.batch_end != definition["upstream_sha"]:
            _hold(persistence, run, "validation", "no approved validation for the selected endpoint")
        batch = create_batch_for_selection(persistence, run.run_id, request, selection)
        rebase = start_rebase(
            persistence, run_id=run.run_id, batch_id=batch.batch_id, base_checkpoint=base,
            repository=root, branch=branch, target_commit=selection.batch_end,
        )
        for _attempt in range(executor.limits.max_retries + 1):
            draft = rebase.draft
            if draft is None:
                break
            evidence = collect_assignment_evidence(root, change, draft, keepers)
            assignment_id, revision, prompt = build_assignment(
                persistence, repository=root, batch=batch, draft=draft, evidence=evidence,
                validation_definition_id=validation_definition_id, assignment_id=assignment_id,
            )
            outcome = _execute_assignment(
                executor, root, draft.draft_id, assignment_id, revision, prompt
            )
            implementation_turns += 1
            if outcome.execution_outcome != "completed":
                _hold(persistence, run, "implementation", "protected turn failed")
            if not require_authorized_edit(persistence, draft, root, draft.conflict_paths):
                _hold(persistence, run, "implementation", "conflict repair made no changes")
            rebase = continue_rebase(
                persistence, run_id=run.run_id, batch_id=batch.batch_id, base_checkpoint=base,
                rebase_operation_id=rebase.operation_id, draft=draft, repository=root,
                branch=branch, target_commit=selection.batch_end, authorized_paths=draft.conflict_paths,
            )
        candidate = rebase.candidate
        if candidate is None:
            _hold(persistence, run, "implementation", "bounded conflict repair ended without a candidate")

    previous_findings = set()
    seen_trees = set()
    repaired_reviews = []
    while True:
        validation_id = validate_candidate(
            persistence, candidate, root, branch, validation_definition_id
        )
        review_id = review_candidate(
            persistence, executor, candidate, root, branch, contract_id, validation_id
        )
        with persistence.read_connection() as connection:
            validation = connection.execute(
                "SELECT * FROM validation_run WHERE validation_id = ?", (validation_id,)
            ).fetchone()
            review = connection.execute(
                "SELECT * FROM review WHERE review_id = ?", (review_id,)
            ).fetchone()
            findings = [
                dict(row) for row in connection.execute(
                    "SELECT * FROM finding WHERE review_id = ?", (review_id,),
                )
            ]
        if validation["result"] == "pass" and review["verdict"] == "pass":
            break
        if review["verdict"] in {"security_failure", "inconclusive"} or validation["result"] == "hold":
            _hold(persistence, run, "review", "validation or independent review is unresolved")
        current_findings = {
            (row["obligation"], row["location"], row["closure_criterion"]) for row in findings
        }
        if (
            base is None or implementation_turns >= executor.limits.max_retries + 1
            or current_findings & previous_findings or candidate.tree_sha in seen_trees
        ):
            _hold(persistence, run, "repair", "repair reached its limit or made no progress")
        previous_findings.update(current_findings)
        seen_trees.add(candidate.tree_sha)
        repaired_reviews.append(review_id)
        require_committed_candidate(persistence, candidate, root, branch)
        baseline = capture_edit_baseline(root)
        authorized_paths = tuple(
            path for path in selection.assignment_groups[0]
            if (root / path).is_file()
        )
        if candidate.draft_id:
            authorized_paths = persistence.repositories.get_draft_state(candidate.draft_id).conflict_paths
        if not authorized_paths:
            _hold(persistence, run, "repair", "no authorized repair paths remain")
        evidence = {
            "keepers": keepers, "findings": findings,
            "validation": dict(validation),
            "stdout": persistence.artifacts.get(validation["stdout_artifact_id"]).decode(
                "utf-8", errors="replace"
            ),
            "stderr": persistence.artifacts.get(validation["stderr_artifact_id"]).decode(
                "utf-8", errors="replace"
            ),
        }
        assignment_id, revision, prompt = build_assignment(
            persistence, repository=root, batch=batch, draft=None, evidence=evidence,
            validation_definition_id=validation_definition_id, assignment_id=assignment_id,
            candidate=candidate, authorized_paths=authorized_paths,
        )
        outcome = _execute_assignment(
            executor, root, candidate.candidate_id, assignment_id, revision, prompt
        )
        if outcome.execution_outcome != "completed":
            _hold(persistence, run, "repair", "protected repair turn failed")
        implementation_turns += 1
        try:
            candidate = commit_candidate_repair(
                persistence, candidate, root, branch, baseline=baseline,
                authorized_paths=authorized_paths,
            )
        except BlockedError as exc:
            _hold(persistence, run, "repair", exc.diagnostic.message)
    if repaired_reviews:
        # The fresh reviewer saw every open finding and the new validation.
        with persistence.transaction() as connection:
            connection.executemany(
                "UPDATE finding SET status = 'closed', closure_review_id = ? "
                "WHERE review_id = ? AND status = 'open'",
                [(review_id, identifier) for identifier in repaired_reviews],
            )
    return promote_candidate(
        persistence, candidate_id=candidate.candidate_id,
        context=PromotionContext(
            repository_path=root, branch=branch,
            observed_head=candidate.head_sha, observed_tree=candidate.tree_sha,
            contract_id=contract_id, execution_profile_id=executor.execution_profile_id,
            lease_id=lease.lease_id, fixture_only=False,
            accepted_base_checkpoint_id=base.checkpoint_id if base is not None else None,
            validation_bundle_id=validation_id, review_bundle_id=review_id,
        ),
    )



def _execute_assignment(executor, root, target_id, assignment_id, revision, prompt):
    session = executor.create_session(
        "implementation", location=root, target_id=target_id,
        assignment_id=assignment_id, assignment_version=revision,
    )
    return executor.dispatch(
        session_id=session.session_id, role="implementation", prompt=prompt,
        assignment_id=assignment_id, assignment_version=revision,
    )

def _hold(persistence, run, scope, reason):
    with persistence.transaction() as connection:
        connection.execute(
            "INSERT INTO hold VALUES (?,?,?,?,?,?,?)",
            (new_id("hld"), run.project_id, run.run_id, scope, reason, "open", now_ms()),
        )
    raise BlockedError(reason, code="HOLD_MAINTENANCE", stage=scope)
