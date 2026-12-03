"""Checkpoint eligibility, fixture-scoped promotion, and ref/DB reconciliation."""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..projects import require_accepted_base, require_checkout_authority
from ..validation.acceptance import evidence_blockers
from ..errors import BlockedError, InvalidInputError
from ..gitops.checkpoint import (
    checkpoint_ref_name,
    create_checkpoint_ref,
    observe_checkpoint_ref,
)
from ..gitops.topology import observation_of
from ..ids import content_sha256, new_id
from ..state.locks import canonical_resource_key
from ..state.persistence import Persistence
from ..state.repositories import (
    CandidateRecord,
    CheckpointPromotionRecord,
    CheckpointRecord,
)

DEVELOPMENT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class PromotionContext:
    repository_path: Path
    branch: str
    observed_head: str
    observed_tree: str
    contract_id: str
    execution_profile_id: str
    lease_id: str
    fixture_only: bool
    fixture_basis: str | None = None
    accepted_base_checkpoint_id: str | None = None
    blocking_ambiguity: bool = False
    validation_bundle_id: str | None = None
    review_bundle_id: str | None = None


@dataclass(frozen=True)
class EligibilityResult:
    eligible: bool
    reasons: tuple[str, ...]
    payload: dict[str, Any]


@dataclass(frozen=True)
class PromotionResult:
    promotion: CheckpointPromotionRecord
    checkpoint: CheckpointRecord
    ref: dict[str, str]


@dataclass(frozen=True)
class ReconciliationResult:
    status: str
    promotion: CheckpointPromotionRecord
    checkpoint: CheckpointRecord | None
    reasons: tuple[str, ...]


def is_disposable_fixture_repository(path: Path | str) -> bool:
    try:
        resolved = Path(path).expanduser().resolve()
        temporary = Path(tempfile.gettempdir()).resolve()
    except OSError:
        return False
    inside_temp = resolved == temporary or temporary in resolved.parents
    inside_development = (
        resolved == DEVELOPMENT_ROOT or DEVELOPMENT_ROOT in resolved.parents
    )
    return inside_temp and not inside_development


def resolve_acceptance_kind(
    requested: str | None, accepted_base: CheckpointRecord | None
) -> str:
    if accepted_base is None:
        if requested not in {None, "initial"}:
            raise BlockedError(
                "ordinary migration requires an accepted base checkpoint",
                code="HOLD_ACCEPTED_BASE_REQUIRED",
                stage="promotion",
                next_action="complete initial acceptance before ordinary migration",
            )
        return "initial"
    if requested == "initial":
        raise BlockedError(
            "an existing accepted base requires migration acceptance",
            code="HOLD_INITIAL_ACCEPTANCE_ALREADY_EXISTS",
            stage="promotion",
        )
    return "migration"


def _blocking_records(persistence: Persistence, run_id: str) -> list[str]:
    with persistence.read_connection() as connection:
        operations = connection.execute(
            "SELECT operation_id, state FROM operation WHERE run_id = ? "
            "AND state IN ('intended','started','ambiguous') "
            "ORDER BY operation_id",
            (run_id,),
        ).fetchall()
        attempts = connection.execute(
            "SELECT attempt_id, phase FROM dispatch_attempt WHERE run_id = ? "
            "AND phase IN ('potentially_sent','ambiguous','terminal_observed') "
            "ORDER BY attempt_id",
            (run_id,),
        ).fetchall()
    return [
        f"operation_{row['state']}:{row['operation_id']}" for row in operations
    ] + [f"dispatch_{row['phase']}:{row['attempt_id']}" for row in attempts]


def compute_eligibility(
    persistence: Persistence,
    candidate: CandidateRecord,
    context: PromotionContext,
) -> EligibilityResult:
    reasons: list[str] = []
    payload: dict[str, Any] = {
        "candidate_id": candidate.candidate_id,
        "candidate_head": candidate.head_sha,
        "candidate_tree": candidate.tree_sha,
        "acceptance_kind": candidate.acceptance_kind,
        "fixture_only": context.fixture_only,
        "fixture_basis": context.fixture_basis,
        "observed_head": context.observed_head,
        "observed_tree": context.observed_tree,
        "validation_bundle_id": context.validation_bundle_id,
        "review_bundle_id": context.review_bundle_id,
        "contract_id": context.contract_id,
        "repository_path": str(Path(context.repository_path).resolve()),
    }
    if candidate.status != "committed":
        reasons.append(f"candidate_status:{candidate.status}")
    if candidate.head_sha != context.observed_head:
        reasons.append("candidate_head_changed")
    if candidate.tree_sha != context.observed_tree:
        reasons.append("candidate_tree_changed")

    run = persistence.repositories.get_run(candidate.run_id)
    if candidate.acceptance_kind == "initial":
        if candidate.batch_id is not None or candidate.base_checkpoint_id is not None:
            reasons.append("initial_candidate_has_base")
        if context.accepted_base_checkpoint_id is not None:
            reasons.append("initial_context_has_accepted_base")
        payload["parent_checkpoint_id"] = None
    else:
        if (
            candidate.batch_id is None
            or candidate.base_checkpoint_id is None
        ):
            reasons.append("migration_candidate_missing_base")
        base_id = (
            context.accepted_base_checkpoint_id
            or candidate.base_checkpoint_id
        )
        payload["parent_checkpoint_id"] = base_id
        if base_id != candidate.base_checkpoint_id:
            reasons.append("accepted_base_mismatch")
        try:
            base = persistence.repositories.get_checkpoint(str(base_id))
        except (InvalidInputError, TypeError):
            reasons.append("accepted_base_unknown")
            base = None
        if base is not None:
            if base.project_id != run.project_id:
                reasons.append("accepted_base_project_mismatch")
            if context.fixture_only and base.run_id != candidate.run_id:
                reasons.append("accepted_base_run_mismatch")
            if not context.fixture_only and base.ref_name.startswith(
                "refs/forksync/fixture-checkpoints/"
            ):
                reasons.append("fixture_base_not_eligible")
            payload["accepted_base_ref"] = base.ref_name
            payload["accepted_base_fork"] = base.fork_sha

    contract = None
    try:
        contract = persistence.repositories.get_contract_version(
            context.contract_id
        )
    except InvalidInputError:
        reasons.append("contract_unknown")
    if contract is not None:
        if contract.status != "approved":
            reasons.append(f"contract_status:{contract.status}")
        if contract.project_id != run.project_id:
            reasons.append("contract_project_mismatch")
        payload["contract_status"] = contract.status
        payload["contract_hash"] = contract.content_hash

    profile = None
    try:
        profile = persistence.repositories.get_execution_profile(
            context.execution_profile_id
        )
    except InvalidInputError:
        reasons.append("execution_profile_unknown")
    if profile is not None:
        if profile.status in {"discovery_unapproved", "superseded"}:
            reasons.append(f"execution_profile_status:{profile.status}")
        payload["execution_profile_id"] = profile.execution_profile_id

    if not context.lease_id:
        reasons.append("lease_missing")
    else:
        try:
            lease = persistence.leases.get(context.lease_id)
        except InvalidInputError:
            reasons.append("lease_unknown")
        else:
            if lease.status != "active":
                reasons.append(f"lease_status:{lease.status}")
            if lease.run_id != candidate.run_id:
                reasons.append("lease_run_mismatch")
            if lease.project_id != run.project_id:
                reasons.append("lease_project_mismatch")
            try:
                resource_key = canonical_resource_key(context.repository_path)
            except InvalidInputError:
                reasons.append("repository_resource_unknown")
            else:
                if lease.resource_key != resource_key:
                    reasons.append("lease_resource_mismatch")
            payload["lease_id"] = lease.lease_id

    if not context.fixture_only:
        _run, registration, _lease = require_checkout_authority(
            persistence, run.run_id, context.repository_path, context.branch,
            lease_id=context.lease_id,
        )
        if candidate.branch != context.branch:
            reasons.append("candidate_branch_changed")
        _matches, live_reasons = _live_state_matches(candidate, context)
        reasons.extend(live_reasons)
        if candidate.acceptance_kind == "initial":
            if run.start_checkpoint_id or persistence.repositories.project_has_real_checkpoint(
                run.project_id, except_candidate=candidate.candidate_id,
            ):
                reasons.append("initial_acceptance_already_exists")
        elif base is not None:
            require_accepted_base(
                persistence, run, base.checkpoint_id, registration.observation.root,
                promotion_candidate_id=candidate.candidate_id,
            )
        if contract is not None and (
            contract.content_artifact_id is None
            or content_sha256(persistence.artifacts.get(contract.content_artifact_id))
            != contract.content_hash
        ):
            reasons.append("approved_contract_content_missing")
        if profile is not None and profile.status != "active":
            reasons.append("protected_execution_profile_not_active")
        reasons.extend(evidence_blockers(persistence, candidate, context, run))
    elif context.fixture_basis != "v03_integration_fixture":
        reasons.append("fixture_basis_missing")
    elif not is_disposable_fixture_repository(context.repository_path):
        reasons.append("fixture_repository_not_disposable")
    if context.blocking_ambiguity:
        reasons.append("blocking_ambiguity")
    reasons.extend(_blocking_records(persistence, candidate.run_id))

    payload["reasons"] = sorted(set(reasons))
    payload["run_id"] = candidate.run_id
    payload["project_id"] = run.project_id
    payload["branch"] = context.branch
    return EligibilityResult(
        eligible=not reasons,
        reasons=tuple(sorted(set(reasons))),
        payload=payload,
    )


def _live_state_matches(
    candidate: CandidateRecord, context: PromotionContext
) -> tuple[bool, tuple[str, ...]]:
    reasons: list[str] = []
    observation = observation_of(context.repository_path)
    if not observation.clean or observation.in_progress is not None:
        reasons.append("live_checkout_not_clean")
    if observation.head != candidate.head_sha:
        reasons.append("live_head_changed")
    if observation.tree != candidate.tree_sha:
        reasons.append("live_tree_changed")
    if observation.branch != context.branch:
        reasons.append("live_branch_changed")
    if observation.head != context.observed_head:
        reasons.append("context_head_stale")
    if observation.tree != context.observed_tree:
        reasons.append("context_tree_stale")
    return not reasons, tuple(reasons)


def promote_candidate(
    persistence: Persistence,
    *,
    candidate_id: str,
    context: PromotionContext,
) -> PromotionResult:
    candidate = persistence.repositories.get_candidate(candidate_id)
    run = persistence.repositories.get_run(candidate.run_id)
    project_id = run.project_id
    promotion_id = new_id("prom")
    ref_name = checkpoint_ref_name(
        project_id, promotion_id, fixture_only=context.fixture_only
    )
    eligibility = compute_eligibility(persistence, candidate, context)
    if not eligibility.eligible:
        persistence.repositories.create_checkpoint_promotion(
            candidate.run_id,
            candidate_id,
            state="failed",
            eligibility=eligibility.payload,
            expected_old_ref=None,
            new_ref=ref_name,
            intent={"rejected": True, "reasons": list(eligibility.reasons)},
            promotion_id=promotion_id,
        )
        raise BlockedError(
            "checkpoint promotion is not eligible: "
            + ", ".join(eligibility.reasons),
            code="PROMOTION_NOT_ELIGIBLE",
            stage="promotion",
            next_action="resolve the listed eligibility obligations",
        )

    promotion = persistence.repositories.create_checkpoint_promotion(
        candidate.run_id,
        candidate_id,
        state="eligible",
        eligibility=eligibility.payload,
        expected_old_ref=None,
        new_ref=ref_name,
        intent={"candidate_id": candidate_id, "head": candidate.head_sha},
        promotion_id=promotion_id,
    )
    promotion = persistence.repositories.update_checkpoint_promotion(
        promotion.promotion_id,
        state="intent",
        expected_old_ref=None,
        intent={
            "candidate_id": candidate_id,
            "head": candidate.head_sha,
            "tree": candidate.tree_sha,
            "ref_name": ref_name,
            "acceptance_kind": candidate.acceptance_kind,
            "fixture_only": context.fixture_only,
        },
    )
    live_ok, live_reasons = _live_state_matches(candidate, context)
    if not live_ok:
        promotion = persistence.repositories.update_checkpoint_promotion(
            promotion.promotion_id,
            state="ambiguous",
            observed={"reasons": list(live_reasons)},
        )
        raise BlockedError(
            "candidate changed before checkpoint ref creation: "
            + ", ".join(live_reasons),
            code="HOLD_PROMOTION_LIVE_STATE",
            stage="promotion",
            next_action="invalidate stale evidence and re-evaluate eligibility",
        )
    recheck = compute_eligibility(persistence, candidate, context)
    if not recheck.eligible:
        promotion = persistence.repositories.update_checkpoint_promotion(
            promotion.promotion_id,
            state="ambiguous",
            observed={"reasons": list(recheck.reasons)},
        )
        raise BlockedError(
            "checkpoint eligibility changed before ref creation: "
            + ", ".join(recheck.reasons),
            code="HOLD_PROMOTION_ELIGIBILITY_CHANGED",
            stage="promotion",
            next_action="resolve the listed eligibility obligations",
        )
    observed = create_checkpoint_ref(
        persistence,
        run_id=candidate.run_id,
        repository=context.repository_path,
        ref_name=ref_name,
        commit=candidate.head_sha,
    )
    promotion = persistence.repositories.update_checkpoint_promotion(
        promotion.promotion_id,
        state="ref_created",
        observed=observed,
    )
    checkpoint, promotion = (
        persistence.repositories.commit_promotion_checkpoint(
            promotion.promotion_id,
            project_id=project_id,
            acceptance_kind=candidate.acceptance_kind,
            parent_checkpoint_id=(
                None
                if candidate.acceptance_kind == "initial"
                else candidate.base_checkpoint_id
            ),
            upstream_sha=candidate.upstream_sha,
            fork_sha=candidate.head_sha,
            tree_sha=candidate.tree_sha,
            contract_id=context.contract_id,
            execution_profile_id=context.execution_profile_id,
            validation_bundle_id=context.validation_bundle_id,
            review_bundle_id=context.review_bundle_id,
            ref_name=ref_name,
        )
    )
    final_ref = observe_checkpoint_ref(context.repository_path, ref_name)
    if (
        final_ref is None
        or final_ref["commit"] != checkpoint.fork_sha
        or final_ref["tree"] != checkpoint.tree_sha
    ):
        promotion = persistence.repositories.update_checkpoint_promotion(
            promotion.promotion_id,
            state="ambiguous",
            observed={"ref": final_ref, "checkpoint_id": checkpoint.checkpoint_id},
        )
        raise BlockedError(
            "checkpoint ref and database identity disagree after commit",
            code="HOLD_CHECKPOINT_REF_DB_MISMATCH",
            stage="promotion",
            next_action="run ref/DB reconciliation before any further promotion",
        )
    promotion = persistence.repositories.update_checkpoint_promotion(
        promotion.promotion_id,
        state="accepted",
        observed=final_ref,
        checkpoint_id=checkpoint.checkpoint_id,
    )
    return PromotionResult(
        promotion=promotion, checkpoint=checkpoint, ref=final_ref
    )


def reconcile_promotion(
    persistence: Persistence,
    promotion_id: str,
    *,
    context: PromotionContext | None = None,
) -> ReconciliationResult:
    """Reconcile a promotion boundary without replaying an unknown mutation."""

    promotion = persistence.repositories.get_checkpoint_promotion(promotion_id)
    candidate = persistence.repositories.get_candidate(promotion.candidate_id)
    checkpoint = (
        None
        if promotion.checkpoint_id is None
        else persistence.repositories.get_checkpoint(promotion.checkpoint_id)
    )
    production = promotion.new_ref.startswith("refs/forksync/checkpoints/")
    if context is not None and (context.fixture_only == production):
        return ReconciliationResult(
            status="hold_eligibility", promotion=promotion, checkpoint=checkpoint,
            reasons=("promotion_namespace_and_authority_disagree",),
        )
    if production and context is not None:
        original = json.loads(promotion.eligibility_json)
        current = {
            "contract_id": context.contract_id,
            "execution_profile_id": context.execution_profile_id,
            "validation_bundle_id": context.validation_bundle_id,
            "review_bundle_id": context.review_bundle_id,
            "repository_path": str(Path(context.repository_path).resolve()),
            "branch": context.branch,
        }
        if any(original.get(key) != value for key, value in current.items()):
            return ReconciliationResult(
                status="hold_eligibility", promotion=promotion, checkpoint=checkpoint,
                reasons=("promotion_recovery_authority_changed",),
            )
    ref = observe_checkpoint_ref(context.repository_path, promotion.new_ref) if context else None

    if checkpoint is not None:
        if ref is None:
            promotion = persistence.repositories.update_checkpoint_promotion(
                promotion.promotion_id,
                state="ambiguous",
                observed={"reason": "checkpoint_ref_missing"},
            )
            return ReconciliationResult(
                status="hold_missing_ref",
                promotion=promotion,
                checkpoint=checkpoint,
                reasons=("checkpoint_ref_missing",),
            )
        if (
            ref["commit"] != checkpoint.fork_sha
            or ref["tree"] != checkpoint.tree_sha
        ):
            promotion = persistence.repositories.update_checkpoint_promotion(
                promotion.promotion_id,
                state="ambiguous",
                observed={"ref": ref, "reason": "checkpoint_ref_mismatch"},
            )
            return ReconciliationResult(
                status="hold_mismatch",
                promotion=promotion,
                checkpoint=checkpoint,
                reasons=("checkpoint_ref_mismatch",),
            )
        if promotion.state != "accepted":
            if production and (
                context is None or context.fixture_only
                or context.contract_id != checkpoint.contract_id
                or context.validation_bundle_id != checkpoint.validation_bundle_id
                or context.review_bundle_id != checkpoint.review_bundle_id
                or context.execution_profile_id != checkpoint.execution_profile_id
                or not compute_eligibility(persistence, candidate, context).eligible
            ):
                return ReconciliationResult(
                    status="hold_eligibility", promotion=promotion, checkpoint=checkpoint,
                    reasons=("production_eligibility_changed",),
                )
            promotion = persistence.repositories.update_checkpoint_promotion(
                promotion.promotion_id,
                state="accepted",
                observed=ref,
                checkpoint_id=checkpoint.checkpoint_id,
            )
        return ReconciliationResult(
            status="accepted",
            promotion=promotion,
            checkpoint=checkpoint,
            reasons=(),
        )

    if ref is None:
        return ReconciliationResult(
            status="retry_ref",
            promotion=promotion,
            checkpoint=None,
            reasons=("checkpoint_ref_absent",),
        )
    if ref["commit"] != candidate.head_sha or ref["tree"] != candidate.tree_sha:
        promotion = persistence.repositories.update_checkpoint_promotion(
            promotion.promotion_id,
            state="ambiguous",
            observed={"ref": ref, "reason": "ref_does_not_match_candidate"},
        )
        return ReconciliationResult(
            status="hold_ref_mismatch",
            promotion=promotion,
            checkpoint=None,
            reasons=("ref_does_not_match_candidate",),
        )
    if context is None:
        promotion = persistence.repositories.update_checkpoint_promotion(
            promotion.promotion_id,
            state="ambiguous",
            observed={"ref": ref, "reason": "eligibility_context_missing"},
        )
        return ReconciliationResult(
            status="hold_missing_eligibility",
            promotion=promotion,
            checkpoint=None,
            reasons=("eligibility_context_missing",),
        )
    eligibility = compute_eligibility(persistence, candidate, context)
    if not eligibility.eligible:
        promotion = persistence.repositories.update_checkpoint_promotion(
            promotion.promotion_id,
            state="ambiguous",
            observed={
                "ref": ref,
                "reasons": list(eligibility.reasons),
            },
        )
        return ReconciliationResult(
            status="hold_not_eligible",
            promotion=promotion,
            checkpoint=None,
            reasons=eligibility.reasons,
        )
    run = persistence.repositories.get_run(candidate.run_id)
    checkpoint, promotion = persistence.repositories.commit_promotion_checkpoint(
        promotion.promotion_id,
        project_id=run.project_id,
        acceptance_kind=candidate.acceptance_kind,
        parent_checkpoint_id=(
            None
            if candidate.acceptance_kind == "initial"
            else candidate.base_checkpoint_id
        ),
        upstream_sha=candidate.upstream_sha,
        fork_sha=candidate.head_sha,
        tree_sha=candidate.tree_sha,
        contract_id=context.contract_id,
        execution_profile_id=context.execution_profile_id,
        validation_bundle_id=context.validation_bundle_id,
        review_bundle_id=context.review_bundle_id,
        ref_name=promotion.new_ref,
    )
    promotion = persistence.repositories.update_checkpoint_promotion(
        promotion.promotion_id,
        state="accepted",
        observed=ref,
        checkpoint_id=checkpoint.checkpoint_id,
    )
    return ReconciliationResult(
        status="recovered",
        promotion=promotion,
        checkpoint=checkpoint,
        reasons=(),
    )
