"""Interruption classification, rollback, and checkpoint ref/DB reconciliation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from ..errors import BlockedError, SecurityFailure
from ..ids import validate_id
from ..projects import require_owned_lease, verify_repository
from ..state.persistence import Persistence
from ..state.promotion import PromotionContext, reconcile_promotion
from .draft import changed_paths_since_draft
from .topology import (
    is_ancestor,
    observation_of,
    ref_value,
    resolve_commit,
    run_git,
)


@dataclass(frozen=True)
class RecoveryObservation:
    run_id: str
    status: str
    action: str
    head: str
    branch: str | None
    rebase_state: str | None
    backup_ref: str | None
    backup_head: str | None
    unresolved_operations: tuple[str, ...]
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class RollbackResult:
    status: str
    head: str
    branch: str
    backup_ref: str
    backup_head: str
    aborted_rebase: bool


def _payload(raw: str | None, label: str) -> dict:
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        raise BlockedError(
            f"{label} is not valid JSON",
            code="HOLD_GIT_OPERATION_EVIDENCE",
            stage="recovery",
        ) from exc
    if not isinstance(value, dict):
        raise BlockedError(
            f"{label} is not an object",
            code="HOLD_GIT_OPERATION_EVIDENCE",
            stage="recovery",
        )
    return value


def _rebase_records(
    persistence: Persistence,
    run_id: str,
    *,
    states: frozenset[str],
    batch_id: str | None = None,
) -> list[tuple[object, dict, dict, dict]]:
    records = []
    for operation in persistence.journal.list_for_run(run_id):
        if (
            operation.kind != "rebase"
            or operation.state not in states
            or (batch_id is not None and operation.subject_id != batch_id)
        ):
            continue
        records.append(
            (
                operation,
                _payload(operation.intent_json, "rebase intent"),
                _payload(operation.observed_json, "rebase observation"),
                _payload(operation.result_json, "rebase result"),
            )
        )
    return records


def _backup_for_run(
    persistence: Persistence, run_id: str
) -> tuple[str | None, str | None, str | None, str | None]:
    for operation in reversed(persistence.journal.list_for_run(run_id)):
        if operation.kind != "backup_ref" or operation.state != "completed":
            continue
        intent = _payload(operation.intent_json, "backup intent")
        observed = _payload(operation.observed_json, "backup observation")
        ref_name = observed.get("ref_name")
        commit = observed.get("commit")
        if isinstance(ref_name, str) and isinstance(commit, str):
            batch_id = intent.get("batch_id")
            return (
                ref_name,
                commit,
                operation.operation_id,
                batch_id if isinstance(batch_id, str) else None,
            )
    return None, None, None, None


def _batch_interval(
    persistence: Persistence,
    repository: Path | str,
    run_id: str,
    batch_id: str,
):
    run = persistence.repositories.get_run(run_id)
    batch = persistence.repositories.get_batch(batch_id)
    if batch.run_id != run_id or run.target_pin is None:
        raise BlockedError(
            "rollback batch is not bound to a pinned run",
            code="HOLD_ROLLBACK_AUTHORITY",
            stage="recovery",
        )
    root = Path(repository)
    start = resolve_commit(root, batch.start_upstream)
    endpoint = resolve_commit(root, batch.end_upstream)
    pinned = resolve_commit(root, run.target_pin)
    if not is_ancestor(root, start, endpoint) or not is_ancestor(
        root, endpoint, pinned
    ):
        raise BlockedError(
            "rollback batch is outside the pinned target interval",
            code="HOLD_ENDPOINT_OUTSIDE_TARGET",
            stage="recovery",
        )
    return run, batch


def _base_checkpoint(
    persistence: Persistence,
    run_id: str,
    batch,
    base_checkpoint_id: str,
):
    base = persistence.repositories.get_checkpoint(base_checkpoint_id)
    run = persistence.repositories.get_run(run_id)
    if base.run_id != run_id or base.project_id != run.project_id:
        raise SecurityFailure(
            "rollback base checkpoint belongs to another project or run",
            code="HOLD_ROLLBACK_AUTHORITY",
            stage="recovery",
        )
    if base.upstream_sha != batch.start_upstream:
        raise SecurityFailure(
            "rollback base checkpoint does not match the batch base",
            code="HOLD_ROLLBACK_AUTHORITY",
            stage="recovery",
        )
    return base


def recover_run(
    persistence: Persistence,
    *,
    run_id: str,
    repository: Path | str,
    branch: str,
) -> RecoveryObservation:
    validate_id(run_id, "run")
    persistence.repositories.get_run(run_id)
    observation = observation_of(repository)
    operations = [
        operation
        for operation in persistence.journal.list_for_run(run_id)
        if operation.state in {"intended", "started", "ambiguous"}
    ]
    backup_ref, backup_head, backup_operation, batch_id = _backup_for_run(
        persistence, run_id
    )
    unresolved = tuple(operation.operation_id for operation in operations)
    if backup_ref is not None and ref_value(repository, backup_ref) != backup_head:
        return RecoveryObservation(
            run_id=run_id,
            status="hold_backup_mismatch",
            action="hold",
            head=observation.head,
            branch=observation.branch,
            rebase_state=observation.in_progress,
            backup_ref=backup_ref,
            backup_head=backup_head,
            unresolved_operations=unresolved,
            reasons=("backup_ref_mismatch",),
        )
    if observation.in_progress is not None:
        records = _rebase_records(
            persistence,
            run_id,
            states=frozenset({"started", "ambiguous"}),
            batch_id=batch_id,
        )
        attributed = [
            record
            for record in records
            if record[1].get("backup_ref") == backup_ref
            and record[0].subject_id == batch_id
        ]
        if len(attributed) != 1:
            return RecoveryObservation(
                run_id=run_id,
                status="hold_unattributed_rebase",
                action="hold",
                head=observation.head,
                branch=observation.branch,
                rebase_state=observation.in_progress,
                backup_ref=backup_ref,
                backup_head=backup_head,
                unresolved_operations=unresolved,
                reasons=("rebase_operation_not_unique",),
            )
        return RecoveryObservation(
            run_id=run_id,
            status="rebase_in_progress",
            action="rollback_to_backup_or_continue_with_recorded_draft",
            head=observation.head,
            branch=observation.branch,
            rebase_state=observation.in_progress,
            backup_ref=backup_ref,
            backup_head=backup_head,
            unresolved_operations=unresolved,
            reasons=(
                "rebase_in_progress",
                f"operation:{attributed[0][0].operation_id}",
                f"batch:{batch_id}",
            ),
        )
    if backup_head is not None and observation.head != backup_head:
        matches = []
        for operation, intent, observed, result in _rebase_records(
            persistence,
            run_id,
            states=frozenset({"completed"}),
        ):
            if batch_id is not None and operation.subject_id != batch_id:
                continue
            if (
                backup_ref is not None
                and intent.get("backup_ref") != backup_ref
            ):
                continue
            if (
                observed.get("head") == observation.head
                and observed.get("tree") == observation.tree
                and observed.get("branch") == branch
                and observed.get("clean") is True
                and result.get("status") == "completed"
            ):
                matches.append((operation, intent))
        if len(matches) != 1:
            return RecoveryObservation(
                run_id=run_id,
                status="hold_unattributed_head",
                action="hold",
                head=observation.head,
                branch=observation.branch,
                rebase_state=None,
                backup_ref=backup_ref,
                backup_head=backup_head,
                unresolved_operations=unresolved,
                reasons=("head_not_recorded_by_controller",),
            )
        operation, intent = matches[0]
        return RecoveryObservation(
            run_id=run_id,
            status="rebased_but_unrecorded",
            action="record_candidate_or_rollback",
            head=observation.head,
            branch=observation.branch,
            rebase_state=None,
            backup_ref=backup_ref,
            backup_head=backup_head,
            unresolved_operations=unresolved,
            reasons=(
                f"operation:{operation.operation_id}",
                f"batch:{operation.subject_id}",
                f"backup:{backup_operation}",
            ),
        )
    return RecoveryObservation(
        run_id=run_id,
        status="clean" if not unresolved else "operations_unresolved",
        action="continue" if not unresolved else "reconcile_operations",
        head=observation.head,
        branch=observation.branch,
        rebase_state=None,
        backup_ref=backup_ref,
        backup_head=backup_head,
        unresolved_operations=unresolved,
        reasons=() if not unresolved else ("unresolved_operations",),
    )


def rollback_to_backup(
    persistence: Persistence,
    *,
    run_id: str,
    repository: Path | str,
    branch: str,
    backup_ref: str,
    backup_head: str,
    reason: str,
) -> RollbackResult:
    """Roll back only a uniquely attributable controller-owned mutation."""

    validate_id(run_id, "run")
    run = persistence.repositories.get_run(run_id)
    registration = verify_repository(persistence, run.project_id, repository)
    root = registration.observation.root
    lease = persistence.leases.get_for_resource(root)
    if lease is None:
        raise BlockedError(
            "rollback requires the durable repository lease",
            code="HOLD_GIT_LEASE_REQUIRED",
            stage="recovery",
        )
    require_owned_lease(
        persistence,
        lease.lease_id,
        project_id=run.project_id,
        run_id=run_id,
        path=root,
    )
    if not isinstance(backup_ref, str) or not backup_ref.startswith(
        "refs/forksync/backups/"
    ):
        raise SecurityFailure(
            "rollback target is not a ForkSync backup ref",
            code="GIT_ROLLBACK_REF",
            stage="recovery",
        )
    expected = resolve_commit(root, backup_head)
    if ref_value(root, backup_ref) != expected:
        raise BlockedError(
            "backup ref does not identify the expected pre-operation commit",
            code="HOLD_ROLLBACK_BACKUP_MISMATCH",
            stage="recovery",
        )
    backups = []
    for operation in persistence.journal.list_for_run(run_id):
        if operation.kind != "backup_ref" or operation.state != "completed":
            continue
        observed = _payload(operation.observed_json, "backup observation")
        if (
            observed.get("ref_name") == backup_ref
            and observed.get("commit") == expected
        ):
            backups.append((operation, _payload(operation.intent_json, "backup intent")))
    if len(backups) != 1:
        raise BlockedError(
            "backup ref has no unique controller-owned journal identity",
            code="HOLD_ROLLBACK_UNATTRIBUTED",
            stage="recovery",
        )
    backup_operation, backup_intent = backups[0]
    batch_id = backup_intent.get("batch_id")
    base_checkpoint_id = backup_intent.get("base_checkpoint_id")
    if not isinstance(batch_id, str) or not isinstance(base_checkpoint_id, str):
        raise BlockedError(
            "backup journal lacks durable batch and base authority",
            code="HOLD_ROLLBACK_AUTHORITY",
            stage="recovery",
        )
    _, batch = _batch_interval(persistence, root, run_id, batch_id)
    base = _base_checkpoint(
        persistence, run_id, batch, base_checkpoint_id
    )
    observation = observation_of(root)
    aborted = False
    if observation.in_progress is not None:
        with persistence.read_connection() as connection:
            rows = connection.execute(
                "SELECT draft_id FROM draft_state WHERE run_id = ? AND batch_id = ? "
                "AND status = 'captured' ORDER BY created_at DESC, rowid DESC",
                (run_id, batch_id),
            ).fetchall()
        if len(rows) != 1:
            raise BlockedError(
                "in-progress rebase has no unique captured draft",
                code="HOLD_ROLLBACK_UNATTRIBUTED",
                stage="recovery",
            )
        draft = persistence.repositories.get_draft_state(str(rows[0]["draft_id"]))
        if (
            draft.branch != branch
            or draft.base_checkpoint_id != base.checkpoint_id
            or draft.rebase_state != observation.in_progress
            or draft.head_sha != observation.head
        ):
            raise BlockedError(
                "in-progress rebase does not match the recorded draft",
                code="HOLD_ROLLBACK_UNATTRIBUTED",
                stage="recovery",
            )
        if changed_paths_since_draft(persistence, draft, root):
            raise BlockedError(
                "rollback would discard unknown draft changes",
                code="HOLD_ROLLBACK_UNKNOWN_DRAFT_CHANGES",
                stage="recovery",
                next_action="capture or reconcile the changed draft before rollback",
            )
        records = _rebase_records(
            persistence,
            run_id,
            states=frozenset({"started", "ambiguous"}),
            batch_id=batch_id,
        )
        attributed = [
            record
            for record in records
            if record[1].get("backup_ref") == backup_ref
            and record[1].get("onto") == batch.end_upstream
            and record[1].get("upstream") == batch.start_upstream
            and record[1].get("branch") == branch
            and record[1].get("base_checkpoint_id") == base.checkpoint_id
        ]
        if len(attributed) != 1:
            raise BlockedError(
                "in-progress rebase has no unique controller-owned operation",
                code="HOLD_ROLLBACK_UNATTRIBUTED",
                stage="recovery",
            )
        abort = persistence.journal.intend(
            run_id,
            "git",
            batch_id,
            "rebase_abort",
            intent={
                "reason": reason,
                "rebase_state": observation.in_progress,
                "operation_id": attributed[0][0].operation_id,
            },
            preconditions={
                "backup_ref": backup_ref,
                "backup_head": expected,
                "draft_id": draft.draft_id,
            },
            expected_old={"head": observation.head},
            expected_new={"head": expected},
        )
        persistence.journal.start(abort.operation_id)
        run_git(root, ["rebase", "--abort"])
        aborted = True
        observation = observation_of(root)
        if (
            observation.in_progress is not None
            or observation.head != expected
            or observation.branch != branch
            or not observation.clean
        ):
            raise BlockedError(
                "abort did not restore the exact backup state",
                code="HOLD_ROLLBACK_INCOMPLETE",
                stage="recovery",
            )
        persistence.journal.complete(
            abort.operation_id,
            observed={
                "head": observation.head,
                "branch": observation.branch,
                "clean": observation.clean,
            },
            result={"status": "aborted", "backup_head": expected},
        )
    else:
        if observation.branch != branch or not observation.clean:
            raise BlockedError(
                "rollback requires a clean authorized integration branch",
                code="HOLD_ROLLBACK_DIRTY",
                stage="recovery",
            )
        if observation.head != expected:
            matches = [
                record
                for record in _rebase_records(
                    persistence,
                    run_id,
                    states=frozenset({"completed"}),
                    batch_id=batch_id,
                )
                if record[2].get("head") == observation.head
                and record[2].get("tree") == observation.tree
                and record[2].get("branch") == branch
                and record[2].get("clean") is True
                and record[3].get("status") == "completed"
                and record[1].get("onto") == batch.end_upstream
                and record[1].get("backup_ref") == backup_ref
            ]
            if len(matches) != 1:
                raise BlockedError(
                    "clean head is not attributable to this controller operation",
                    code="HOLD_ROLLBACK_UNATTRIBUTED_HEAD",
                    stage="recovery",
                )
            reset = persistence.journal.intend(
                run_id,
                "git",
                batch_id,
                "rollback_reset",
                intent={
                    "reason": reason,
                    "backup_ref": backup_ref,
                    "operation_id": matches[0][0].operation_id,
                },
                preconditions={"clean": True, "branch": branch},
                expected_old={"branch": branch, "head": observation.head},
                expected_new={"branch": branch, "head": expected},
            )
            persistence.journal.start(reset.operation_id)
            run_git(root, ["reset", "--hard", expected])
            observation = observation_of(root)
            if observation.head != expected:
                raise BlockedError(
                    "rollback reset did not reach the backup commit",
                    code="HOLD_ROLLBACK_INCOMPLETE",
                    stage="recovery",
                )
            persistence.journal.complete(
                reset.operation_id,
                observed={"head": observation.head, "branch": observation.branch},
                result={"status": "rolled_back", "backup_ref": backup_ref},
            )

    for operation in reversed(persistence.journal.list_for_run(run_id)):
        if (
            operation.kind in {"rebase", "rebase_continue"}
            and operation.state in {"intended", "started", "ambiguous"}
        ):
            persistence.journal.complete(
                operation.operation_id,
                observed={
                    "head": observation.head,
                    "rolled_back": True,
                    "backup_ref": backup_ref,
                },
                result={"status": "rolled_back", "backup_ref": backup_ref},
            )
    with persistence.read_connection() as connection:
        rows = connection.execute(
            "SELECT draft_id FROM draft_state WHERE run_id = ? AND batch_id = ? "
            "AND status IN ('captured','repairing')",
            (run_id, batch_id),
        ).fetchall()
    for row in rows:
        persistence.repositories.set_draft_status(str(row["draft_id"]), "rolled_back")
    return RollbackResult(
        status="rolled_back",
        head=observation.head,
        branch=str(observation.branch),
        backup_ref=backup_ref,
        backup_head=expected,
        aborted_rebase=aborted,
    )


def reconcile_run_promotions(
    persistence: Persistence,
    run_id: str,
    *,
    context: PromotionContext | None = None,
) -> list[object]:
    validate_id(run_id, "run")
    results = []
    for promotion in persistence.repositories.list_checkpoint_promotions(run_id):
        if promotion.state in {"accepted", "failed"}:
            continue
        results.append(
            reconcile_promotion(
                persistence, promotion.promotion_id, context=context
            )
        )
    return results
