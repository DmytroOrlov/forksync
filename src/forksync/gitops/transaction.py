"""Intent-first Git rebase execution with controller-owned continuation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from ..errors import BlockedError, InvalidInputError, SecurityFailure
from ..ids import new_opaque_id
from ..projects import require_accepted_base, require_checkout_authority
from ..state.persistence import Persistence
from ..state.repositories import (
    CandidateRecord,
    CheckpointRecord,
    DraftStateRecord,
)
from .draft import capture_rebase_draft, require_authorized_edit
from .topology import (
    conflicted_paths,
    is_ancestor,
    observation_of,
    preflight_rebase,
    ref_value,
    resolve_commit,
    run_git,
)


@dataclass(frozen=True)
class RebaseResult:
    batch_id: str
    operation_id: str
    backup_ref: str
    backup_head: str
    head_before: str
    status: str
    head_after: str | None
    draft: DraftStateRecord | None
    candidate: CandidateRecord | None


def _payload(raw: str | None, label: str) -> dict:
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        raise BlockedError(
            f"{label} is not valid JSON",
            code="HOLD_GIT_OPERATION_EVIDENCE",
            stage="git",
        ) from exc
    if not isinstance(value, dict):
        raise BlockedError(
            f"{label} is not an object",
            code="HOLD_GIT_OPERATION_EVIDENCE",
            stage="git",
        )
    return value


def _require_mutation_authority(
    persistence: Persistence,
    *,
    run_id: str,
    batch_id: str,
    base_checkpoint_id: str,
    repository: Path | str,
    target_commit: str,
    branch: str,
):
    """Bind durable project, run, batch, checkpoint, and lease authority."""

    run = persistence.repositories.get_run(run_id)
    batch = persistence.repositories.get_batch(batch_id)
    if batch.run_id != run_id:
        raise InvalidInputError(
            "batch belongs to a different run",
            code="BATCH_RUN_MISMATCH",
            stage="git",
        )
    if run.target_pin is None:
        raise BlockedError(
            "run target is not pinned",
            code="HOLD_TARGET_PIN_REQUIRED",
            stage="git",
        )
    run, registration, lease = require_checkout_authority(
        persistence, run_id, repository, branch
    )
    root = registration.observation.root
    start = resolve_commit(root, batch.start_upstream)
    endpoint = resolve_commit(root, batch.end_upstream)
    pinned = resolve_commit(root, run.target_pin)
    requested = resolve_commit(root, target_commit)
    if requested != endpoint:
        raise SecurityFailure(
            "mutation endpoint differs from the durable batch endpoint",
            code="GIT_ENDPOINT_MISMATCH",
            stage="git",
        )
    if not is_ancestor(root, start, endpoint) or not is_ancestor(
        root, endpoint, pinned
    ):
        raise BlockedError(
            "selected endpoint is outside the pinned target interval",
            code="HOLD_ENDPOINT_OUTSIDE_TARGET",
            stage="git",
            next_action="select an upstream endpoint between the accepted base and pinned target",
        )
    base = require_accepted_base(persistence, run, base_checkpoint_id, root)
    if base.upstream_sha != batch.start_upstream:
        raise SecurityFailure(
            "batch upstream base differs from the accepted checkpoint",
            code="GIT_BATCH_BASE_MISMATCH",
            stage="git",
        )
    return run, batch, base, registration, lease


def _require_rebase_operation(
    persistence: Persistence,
    *,
    operation_id: str,
    run_id: str,
    batch_id: str,
    base: CheckpointRecord,
    repository: Path | str,
    branch: str,
    target_commit: str,
    allowed_states: frozenset[str],
):
    operation = persistence.journal.get(operation_id)
    if (
        operation.run_id != run_id
        or operation.subject_type != "git"
        or operation.subject_id != batch_id
        or operation.kind != "rebase"
        or operation.state not in allowed_states
    ):
        raise BlockedError(
            "rebase operation does not match the durable run and batch",
            code="HOLD_REBASE_OPERATION_MISMATCH",
            stage="git",
        )
    intent = _payload(operation.intent_json, "rebase intent")
    if (
        intent.get("branch") != branch
        or intent.get("onto") != target_commit
        or intent.get("upstream") != base.upstream_sha
        or intent.get("batch_id") != batch_id
        or intent.get("base_checkpoint_id") != base.checkpoint_id
    ):
        raise SecurityFailure(
            "rebase operation intent does not match the authorized batch",
            code="GIT_REBASE_OPERATION_INTENT",
            stage="git",
        )
    backup_ref = intent.get("backup_ref")
    if (
        not isinstance(backup_ref, str)
        or ref_value(repository, backup_ref) != base.fork_sha
    ):
        raise BlockedError(
            "rebase backup ref does not identify the accepted fork",
            code="HOLD_REBASE_BACKUP_MISMATCH",
            stage="git",
        )
    expected_old = _payload(operation.expected_old_json, "rebase expected old")
    if expected_old.get("head") != base.fork_sha:
        raise BlockedError(
            "rebase operation did not start from the accepted fork head",
            code="HOLD_REBASE_OPERATION_HEAD",
            stage="git",
        )
    return operation, intent


def _candidate_for_head(
    persistence: Persistence,
    *,
    run_id: str,
    batch_id: str,
    base_checkpoint: CheckpointRecord,
    repository: Path | str,
    branch: str,
    target_commit: str,
    draft_id: str | None = None,
    recorded: dict | None = None,
) -> CandidateRecord:
    observation = observation_of(repository)
    if recorded is not None:
        recorded_head = recorded.get("head")
        recorded_tree = recorded.get("tree")
        recorded_branch = recorded.get("branch")
        recorded_clean = recorded.get("clean")
        if (
            not isinstance(recorded_head, str)
            or not isinstance(recorded_tree, str)
            or not isinstance(recorded_branch, str)
            or recorded_clean is not True
        ):
            raise BlockedError(
                "completed rebase evidence is incomplete",
                code="HOLD_GIT_REBASE_EVIDENCE",
                stage="git",
            )
        if (
            observation.head != recorded_head
            or observation.tree != recorded_tree
            or observation.branch != recorded_branch
            or not observation.clean
        ):
            raise BlockedError(
                "live repository state no longer matches the recorded rebase result",
                code="HOLD_GIT_RECORDED_STATE_MISMATCH",
                stage="git",
            )
        head = recorded_head
        tree = recorded_tree
    else:
        if not observation.clean:
            raise BlockedError(
                "rebase completed with a dirty worktree; no candidate can be committed",
                code="HOLD_GIT_DIRTY_AFTER_REBASE",
                stage="git",
                next_action="preserve the worktree, then recover or roll back explicitly",
            )
        head = observation.head
        tree = observation.tree
    if not is_ancestor(observation.root, target_commit, head):
        raise SecurityFailure(
            "candidate does not retain the selected upstream endpoint ancestry",
            code="GIT_CANDIDATE_ANCESTRY",
            stage="git",
        )
    if not is_ancestor(observation.root, base_checkpoint.upstream_sha, head):
        raise SecurityFailure(
            "candidate does not retain the accepted upstream base ancestry",
            code="GIT_CANDIDATE_BASE_ANCESTRY",
            stage="git",
        )
    candidate = persistence.repositories.create_candidate(
        run_id,
        upstream_sha=target_commit,
        acceptance_kind="migration",
        batch_id=batch_id,
        base_checkpoint_id=base_checkpoint.checkpoint_id,
        draft_id=draft_id,
        head_sha=head,
        tree_sha=tree,
        branch=branch,
        untracked_manifest=[],
        status="committed",
    )
    persistence.repositories.set_batch_status(
        batch_id, "rebased", candidate_id=candidate.candidate_id
    )
    return candidate


def _new_backup_ref(run_id: str) -> str:
    return f"refs/forksync/backups/{run_id}/{new_opaque_id()}"


def start_rebase(
    persistence: Persistence,
    *,
    run_id: str,
    batch_id: str,
    base_checkpoint: CheckpointRecord,
    repository: Path | str,
    branch: str,
    target_commit: str,
) -> RebaseResult:
    """Create a backup ref and execute ``git rebase --onto U1 U0``."""

    run, batch, base, registration, lease = _require_mutation_authority(
        persistence,
        run_id=run_id,
        batch_id=batch_id,
        base_checkpoint_id=base_checkpoint.checkpoint_id,
        repository=repository,
        target_commit=target_commit,
        branch=branch,
    )
    facts = preflight_rebase(
        registration.observation.root,
        authorized_path=registration.project_path.canonical_path,
        branch=branch,
        accepted_upstream=base.upstream_sha,
        accepted_fork=base.fork_sha,
        target=batch.end_upstream,
        expected_fingerprint=registration.fingerprint,
        lease_owned=True,
    )
    observation = facts.observation
    upstream = facts.accepted_upstream
    target_commit = facts.target_commit
    backup_ref = _new_backup_ref(run_id)
    backup_operation = persistence.journal.intend(
        run_id,
        "git",
        batch_id,
        "backup_ref",
        intent={
            "ref_name": backup_ref,
            "commit": observation.head,
            "batch_id": batch_id,
            "base_checkpoint_id": base.checkpoint_id,
            "project_id": run.project_id,
            "target_pin": run.target_pin,
        },
        preconditions={
            "head": observation.head,
            "branch": branch,
            "lease_id": lease.lease_id,
        },
        expected_old=None,
        expected_new={"ref_name": backup_ref, "commit": observation.head},
    )
    persistence.journal.start(backup_operation.operation_id)
    run_git(observation.root, ["update-ref", backup_ref, observation.head])
    backup_observed = ref_value(observation.root, backup_ref)
    if backup_observed != observation.head:
        raise BlockedError(
            "backup ref does not identify the accepted fork head",
            code="HOLD_GIT_BACKUP_REF",
            stage="git",
        )
    persistence.journal.complete(
        backup_operation.operation_id,
        observed={"ref_name": backup_ref, "commit": backup_observed},
        result={"status": "created"},
    )

    rebase_operation = persistence.journal.intend(
        run_id,
        "git",
        batch_id,
        "rebase",
        intent={
            "branch": branch,
            "onto": target_commit,
            "upstream": upstream,
            "backup_ref": backup_ref,
            "batch_id": batch_id,
            "base_checkpoint_id": base.checkpoint_id,
            "project_id": run.project_id,
            "target_pin": run.target_pin,
        },
        preconditions={
            "head": observation.head,
            "clean": True,
            "backup_ref": backup_ref,
            "lease_id": lease.lease_id,
        },
        expected_old={"branch": branch, "head": observation.head},
        expected_new={"branch": branch, "onto": target_commit},
    )
    persistence.journal.start(rebase_operation.operation_id)
    persistence.repositories.set_batch_status(batch_id, "rebasing")
    completed = run_git(
        observation.root,
        ["rebase", "--onto", target_commit, upstream],
        check=False,
    )
    after = observation_of(observation.root)
    if completed.returncode == 0:
        if not is_ancestor(after.root, target_commit, after.head):
            persistence.journal.fail(
                rebase_operation.operation_id,
                observed={"head": after.head, "tree": after.tree},
                result={"status": "failed", "definitive": True},
            )
            raise SecurityFailure(
                "rebase result does not descend from the selected endpoint",
                code="GIT_REBASE_ANCESTRY",
                stage="git",
            )
        persistence.journal.complete(
            rebase_operation.operation_id,
            observed={
                "head": after.head,
                "tree": after.tree,
                "branch": after.branch,
                "clean": after.clean,
            },
            result={"status": "completed", "onto": target_commit},
        )
        candidate = _candidate_for_head(
            persistence,
            run_id=run_id,
            batch_id=batch_id,
            base_checkpoint=base,
            repository=after.root,
            branch=branch,
            target_commit=target_commit,
            recorded={
                "head": after.head,
                "tree": after.tree,
                "branch": after.branch,
                "clean": after.clean,
            },
        )
        return RebaseResult(
            batch_id=batch_id,
            operation_id=rebase_operation.operation_id,
            backup_ref=backup_ref,
            backup_head=observation.head,
            head_before=observation.head,
            status="completed",
            head_after=after.head,
            draft=None,
            candidate=candidate,
        )

    conflicts = conflicted_paths(after.root)
    if after.in_progress is not None and conflicts:
        draft = capture_rebase_draft(
            persistence,
            run_id=run_id,
            batch_id=batch_id,
            base_checkpoint_id=base_checkpoint.checkpoint_id,
            repository=after.root,
            branch=branch,
        )
        persistence.journal.observe(
            rebase_operation.operation_id,
            {
                "head": after.head,
                "rebase_state": after.in_progress,
                "conflicts": list(conflicts),
                "draft_id": draft.draft_id,
                "status": "conflict",
            },
        )
        persistence.repositories.set_batch_status(batch_id, "adapting")
        return RebaseResult(
            batch_id=batch_id,
            operation_id=rebase_operation.operation_id,
            backup_ref=backup_ref,
            backup_head=observation.head,
            head_before=observation.head,
            status="conflict",
            head_after=None,
            draft=draft,
            candidate=None,
        )

    detail = (completed.stderr or completed.stdout).strip()
    persistence.journal.fail(
        rebase_operation.operation_id,
        observed={
            "head": after.head,
            "in_progress": after.in_progress,
            "stderr": detail[-1000:],
        },
        result={"status": "failed", "definitive": True},
    )
    persistence.repositories.set_batch_status(batch_id, "hold")
    raise BlockedError(
        "rebase failed without a recoverable conflict state"
        + (f": {detail[-1000:]}" if detail else ""),
        code="HOLD_GIT_REBASE_FAILED",
        stage="git",
        next_action="inspect the backup ref and repository state before retrying",
    )


def continue_rebase(
    persistence: Persistence,
    *,
    run_id: str,
    batch_id: str,
    base_checkpoint: CheckpointRecord,
    rebase_operation_id: str,
    draft: DraftStateRecord,
    repository: Path | str,
    branch: str,
    target_commit: str,
    authorized_paths: list[str] | tuple[str, ...],
) -> RebaseResult:
    """Stage only authorized conflict edits and let the controller continue."""

    _run, batch, base, registration, _lease = _require_mutation_authority(
        persistence,
        run_id=run_id,
        batch_id=batch_id,
        base_checkpoint_id=base_checkpoint.checkpoint_id,
        repository=repository,
        target_commit=target_commit,
        branch=branch,
    )
    rebase_operation, _intent = _require_rebase_operation(
        persistence,
        operation_id=rebase_operation_id,
        run_id=run_id,
        batch_id=batch_id,
        base=base,
        repository=registration.observation.root,
        branch=branch,
        target_commit=batch.end_upstream,
        allowed_states=frozenset({"started", "ambiguous"}),
    )
    recorded = _payload(rebase_operation.observed_json, "rebase observation")
    if (
        recorded.get("draft_id") != draft.draft_id
        or persistence.repositories.get_draft_state(draft.draft_id) != draft
    ):
        raise SecurityFailure(
            "draft does not match the recorded rebase observation",
            code="DRAFT_AUTHORITY_MISMATCH",
            stage="git",
        )
    observation = observation_of(registration.observation.root)
    if (
        draft.run_id != run_id
        or draft.batch_id != batch_id
        or draft.base_checkpoint_id != base.checkpoint_id
        or draft.branch != branch
        or draft.status != "captured"
    ):
        raise SecurityFailure(
            "draft does not belong to the authorized rebase",
            code="DRAFT_AUTHORITY_MISMATCH",
            stage="git",
        )
    if (
        observation.in_progress is None
        or observation.in_progress != draft.rebase_state
        or observation.head != draft.head_sha
    ):
        raise BlockedError(
            "repository is not the recorded in-progress rebase draft",
            code="HOLD_DRAFT_REBASE_MISMATCH",
            stage="git",
        )
    repository = registration.observation.root
    changed = require_authorized_edit(
        persistence, draft, repository, authorized_paths
    )
    conflicts = conflicted_paths(repository)
    if not conflicts or set(conflicts) - set(authorized_paths):
        raise BlockedError(
            "every unresolved conflict path must be authorized before staging",
            code="HOLD_DRAFT_NOT_CONFLICTED",
            stage="git",
        )
    if set(conflicts) - set(changed):
        raise BlockedError(
            "every conflict needs an observed resolution before staging",
            code="HOLD_DRAFT_UNRESOLVED_PATH",
            stage="git",
        )
    for path in conflicts:
        file = Path(repository) / path
        if file.is_symlink() or file.resolve() != file:
            raise SecurityFailure(
                "conflict resolution replaced an authorized file with a path alias",
                code="DRAFT_UNAUTHORIZED_PATH_TYPE",
                stage="git",
            )
        if file.is_file() and any(
            line.startswith((b"<<<<<<< ", b">>>>>>> ", b"||||||| "))
            for line in file.read_bytes().splitlines()
        ):
            raise BlockedError(
                f"conflict markers remain in {path}",
                code="HOLD_DRAFT_CONFLICT_MARKERS",
                stage="git",
            )
    stage_operation = persistence.journal.intend(
        run_id,
        "git",
        draft.draft_id,
        "stage_conflicts",
        intent={"paths": list(conflicts), "changed_paths": list(changed)},
        preconditions={"draft_id": draft.draft_id, "rebase_state": draft.rebase_state},
        expected_old={"head": observation_of(repository).head},
        expected_new={"conflict_paths": list(conflicts)},
    )
    persistence.journal.start(stage_operation.operation_id)
    run_git(repository, ["--literal-pathspecs", "add", "--", *conflicts])
    persistence.journal.complete(
        stage_operation.operation_id,
        observed={"paths": list(conflicts)},
        result={"status": "staged"},
    )

    before = observation_of(repository)
    continue_operation = persistence.journal.intend(
        run_id,
        "git",
        draft.draft_id,
        "rebase_continue",
        intent={"draft_id": draft.draft_id, "paths": list(conflicts)},
        preconditions={"staged_paths": list(conflicts), "head": before.head},
        expected_old={"head": before.head, "rebase_state": before.in_progress},
        expected_new={"onto": target_commit},
    )
    persistence.journal.start(continue_operation.operation_id)
    completed = run_git(repository, ["rebase", "--continue"], check=False)
    after = observation_of(repository)

    if completed.returncode != 0:
        remaining = conflicted_paths(after.root)
        if after.in_progress is not None and remaining:
            next_draft = capture_rebase_draft(
                persistence,
                run_id=run_id,
                batch_id=batch_id,
                base_checkpoint_id=base_checkpoint.checkpoint_id,
                repository=after.root,
                branch=branch,
            )
            persistence.repositories.set_draft_status(
                draft.draft_id, "superseded", superseded_by=next_draft.draft_id
            )
            persistence.journal.observe(
                continue_operation.operation_id,
                {
                    "head": after.head,
                    "conflicts": list(remaining),
                    "draft_id": next_draft.draft_id,
                    "status": "conflict",
                },
            )
            persistence.journal.observe(
                rebase_operation_id,
                {
                    "head": after.head,
                    "rebase_state": after.in_progress,
                    "conflicts": list(remaining),
                    "draft_id": next_draft.draft_id,
                    "status": "conflict",
                },
            )
            return RebaseResult(
                batch_id=batch_id,
                operation_id=rebase_operation_id,
                backup_ref="",
                backup_head=before.head,
                head_before=before.head,
                status="conflict",
                head_after=None,
                draft=next_draft,
                candidate=None,
            )
        detail = (completed.stderr or completed.stdout).strip()
        persistence.journal.fail(
            continue_operation.operation_id,
            observed={"head": after.head, "stderr": detail[-1000:]},
            result={"status": "failed", "definitive": True},
        )
        raise BlockedError(
            "rebase continuation failed"
            + (f": {detail[-1000:]}" if detail else ""),
            code="HOLD_GIT_REBASE_CONTINUE_FAILED",
            stage="git",
            next_action="inspect the draft, backup ref, and rebase state",
        )

    persistence.journal.complete(
        continue_operation.operation_id,
        observed={"head": after.head, "tree": after.tree, "clean": after.clean},
        result={"status": "completed"},
    )
    try:
        rebase_operation = persistence.journal.get(rebase_operation_id)
    except InvalidInputError:
        rebase_operation = None
    if rebase_operation is not None and rebase_operation.state in {
        "started",
        "ambiguous",
    }:
        persistence.journal.complete(
            rebase_operation_id,
            observed={
                "head": after.head,
                "tree": after.tree,
                "branch": after.branch,
                "clean": after.clean,
                "draft_id": draft.draft_id,
            },
            result={"status": "completed", "onto": target_commit},
        )
    candidate = _candidate_for_head(
        persistence,
        run_id=run_id,
        batch_id=batch_id,
        base_checkpoint=base,
        repository=after.root,
        branch=branch,
        target_commit=batch.end_upstream,
        draft_id=draft.draft_id,
        recorded={
            "head": after.head,
            "tree": after.tree,
            "branch": after.branch,
            "clean": after.clean,
        },
    )
    persistence.repositories.set_draft_status(draft.draft_id, "resolved")
    return RebaseResult(
        batch_id=batch_id,
        operation_id=rebase_operation_id,
        backup_ref="",
        backup_head=before.head,
        head_before=before.head,
        status="completed",
        head_after=after.head,
        draft=None,
        candidate=candidate,
    )


def record_completed_rebase(
    persistence: Persistence,
    *,
    run_id: str,
    batch_id: str,
    base_checkpoint: CheckpointRecord,
    repository: Path | str,
    branch: str,
    target_commit: str,
    draft_id: str | None = None,
) -> CandidateRecord:
    """Record a candidate only from exact durable completed-rebase evidence."""

    _run, batch, base, registration, _lease = _require_mutation_authority(
        persistence,
        run_id=run_id,
        batch_id=batch_id,
        base_checkpoint_id=base_checkpoint.checkpoint_id,
        repository=repository,
        target_commit=target_commit,
        branch=branch,
    )
    observation = observation_of(registration.observation.root)
    matching = []
    for operation in persistence.journal.list_for_run(run_id):
        if (
            operation.kind != "rebase"
            or operation.state != "completed"
            or operation.subject_id != batch_id
        ):
            continue
        observed = _payload(operation.observed_json, "rebase observation")
        if (
            observed.get("head") == observation.head
            and observed.get("tree") == observation.tree
        ):
            matching.append(operation)
    if len(matching) != 1:
        raise BlockedError(
            "current head has no unique completed rebase record for this batch",
            code="HOLD_GIT_REBASE_RECORD_MISSING",
            stage="git",
            next_action="inspect the durable operations before recording a candidate",
        )
    operation, intent = _require_rebase_operation(
        persistence,
        operation_id=matching[0].operation_id,
        run_id=run_id,
        batch_id=batch_id,
        base=base,
        repository=registration.observation.root,
        branch=branch,
        target_commit=batch.end_upstream,
        allowed_states=frozenset({"completed"}),
    )
    observed = _payload(operation.observed_json, "rebase observation")
    result = _payload(operation.result_json, "rebase result")
    if (
        observed.get("branch") != branch
        or observed.get("clean") is not True
        or result.get("status") != "completed"
        or result.get("onto") != batch.end_upstream
    ):
        raise BlockedError(
            "completed rebase evidence does not authorize candidate recording",
            code="HOLD_GIT_REBASE_EVIDENCE",
            stage="git",
        )
    if draft_id is not None:
        draft = persistence.repositories.get_draft_state(draft_id)
        if (
            draft.run_id != run_id
            or draft.batch_id != batch_id
            or draft.base_checkpoint_id != base.checkpoint_id
            or draft.branch != branch
        ):
            raise SecurityFailure(
                "draft does not belong to the recorded rebase",
                code="DRAFT_AUTHORITY_MISMATCH",
                stage="git",
            )
    return _candidate_for_head(
        persistence,
        run_id=run_id,
        batch_id=batch_id,
        base_checkpoint=base,
        repository=registration.observation.root,
        branch=branch,
        target_commit=batch.end_upstream,
        draft_id=draft_id,
        recorded=observed,
    )


def commit_candidate_repair(
    persistence, candidate, repository, branch, *, baseline, authorized_paths,
):
    """Commit a scoped edit while preserving the previous committed candidate."""
    from .draft import capture_edit_baseline, changed_worktree_paths

    run, batch, base, registration, _lease = _require_mutation_authority(
        persistence, run_id=candidate.run_id, batch_id=candidate.batch_id,
        base_checkpoint_id=candidate.base_checkpoint_id, repository=repository,
        target_commit=candidate.upstream_sha, branch=branch,
    )
    observation = registration.observation
    root = observation.root
    current = capture_edit_baseline(root)
    changed = changed_worktree_paths(baseline, current)
    if (
        persistence.repositories.get_candidate(candidate.candidate_id) != candidate
        or candidate.status != "committed"
        or batch.candidate_id != candidate.candidate_id
        or (observation.head, observation.tree, observation.branch)
        != (candidate.head_sha, candidate.tree_sha, branch)
        or observation.in_progress is not None
        or current["index"] != baseline["index"]
        or set(changed) - set(authorized_paths)
    ):
        raise SecurityFailure(
            "repair changed the index, checkout identity, or files outside its scope",
            code="CANDIDATE_REPAIR_SCOPE",
            stage="git",
        )
    if not changed:
        raise BlockedError(
            "repair made no changes",
            code="HOLD_REPAIR_NO_PROGRESS",
            stage="git",
        )
    operation = persistence.journal.intend(
        run.run_id, "git", candidate.candidate_id, "commit_candidate_repair",
        intent={"paths": list(changed)},
        preconditions={"candidate_id": candidate.candidate_id, "lease_id": _lease.lease_id},
        expected_old={"head": candidate.head_sha, "tree": candidate.tree_sha, "branch": branch},
    )
    persistence.journal.start(operation.operation_id)
    run_git(root, ["--literal-pathspecs", "add", "--", *changed])
    run_git(root, ["commit", "--no-gpg-sign", "-m", "Repair fork maintenance candidate"])
    observed = observation_of(root)
    if (
        not observed.clean or observed.branch != branch
        or ref_value(root, "HEAD^") != candidate.head_sha
        or observed.tree == candidate.tree_sha
    ):
        raise BlockedError(
            "repair did not produce the expected clean descendant",
            code="HOLD_REPAIR_COMMIT_UNATTRIBUTED",
            stage="git",
        )
    facts = {
        "head": observed.head, "tree": observed.tree, "branch": branch, "clean": True,
    }
    persistence.journal.complete(operation.operation_id, observed=facts, result=facts)
    return _candidate_for_head(
        persistence, run_id=run.run_id, batch_id=batch.batch_id, base_checkpoint=base,
        repository=root, branch=branch, target_commit=batch.end_upstream,
        draft_id=candidate.draft_id, recorded=facts,
    )
