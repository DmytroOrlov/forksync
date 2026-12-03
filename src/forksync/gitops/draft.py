"""Immutable draft capture for an unresolved rebase."""

from __future__ import annotations

import json
from pathlib import Path

from ..errors import InvalidInputError, SecurityFailure
from ..state.journal import canonical_json
from ..state.persistence import Persistence
from ..state.repositories import DraftStateRecord
from .topology import (
    conflicted_paths,
    observation_of,
    unmerged_index,
    worktree_manifest,
)


def capture_rebase_draft(
    persistence: Persistence,
    *,
    run_id: str,
    batch_id: str,
    base_checkpoint_id: str,
    repository: Path | str,
    branch: str,
) -> DraftStateRecord:
    """Persist the exact conflict/worktree state before any repair edit."""

    observation = observation_of(repository)
    conflicts = conflicted_paths(observation.root)
    index_state = unmerged_index(observation.root)
    manifest = worktree_manifest(observation.root)
    artifact = persistence.artifacts.put_bytes(
        canonical_json(manifest).encode("utf-8"),
        "application/json",
    )
    rebase_state = observation.in_progress or "none"
    if not conflicts:
        raise InvalidInputError(
            "draft capture requires an unresolved conflict",
            code="DRAFT_NOT_CONFLICTED",
            stage="git",
        )
    return persistence.repositories.create_draft_state(
        run_id,
        batch_id,
        kind="rebase_conflict",
        base_checkpoint_id=base_checkpoint_id,
        head_sha=observation.head,
        branch=branch,
        rebase_state=rebase_state,
        conflict_paths=conflicts,
        index_state=index_state,
        worktree_manifest_artifact_id=artifact.artifact_id,
    )


def draft_manifest(
    persistence: Persistence, draft: DraftStateRecord
) -> dict:
    raw = persistence.artifacts.get(draft.worktree_manifest_artifact_id)
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SecurityFailure(
            "draft worktree manifest is not valid JSON",
            code="DRAFT_MANIFEST_INVALID",
            stage="git",
        ) from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("entries"), list):
        raise SecurityFailure(
            "draft worktree manifest has an unsupported shape",
            code="DRAFT_MANIFEST_INVALID",
            stage="git",
        )
    return payload


def changed_paths_since_draft(
    persistence: Persistence,
    draft: DraftStateRecord,
    repository: Path | str,
) -> tuple[str, ...]:
    captured = {
        str(entry["path"]): entry
        for entry in draft_manifest(persistence, draft)["entries"]
        if isinstance(entry, dict) and "path" in entry
    }
    current = {
        str(entry["path"]): entry
        for entry in worktree_manifest(repository)["entries"]
        if isinstance(entry, dict) and "path" in entry
    }
    changed = {
        path
        for path in set(captured) | set(current)
        if captured.get(path) != current.get(path)
    }
    return tuple(sorted(changed))


def require_authorized_edit(
    persistence: Persistence,
    draft: DraftStateRecord,
    repository: Path | str,
    authorized_paths: list[str] | tuple[str, ...],
) -> tuple[str, ...]:
    """Reject worktree changes outside the explicitly authorized conflict scope."""

    allowed = set(authorized_paths)
    if not allowed:
        raise InvalidInputError(
            "conflict continuation requires an explicit authorized path set",
            code="DRAFT_SCOPE_REQUIRED",
            stage="git",
        )
    changed = changed_paths_since_draft(persistence, draft, repository)
    unexpected = sorted(set(changed) - allowed)
    if unexpected:
        raise SecurityFailure(
            "draft changed outside the authorized conflict paths: "
            + ", ".join(unexpected),
            code="DRAFT_UNAUTHORIZED_CHANGE",
            stage="git",
            next_action="invalidate the assignment and preserve evidence before repair",
        )
    return changed
