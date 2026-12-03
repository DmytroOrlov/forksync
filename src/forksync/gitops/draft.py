"""Immutable draft capture for an unresolved rebase."""

from __future__ import annotations

import json
from pathlib import Path

from ..errors import InvalidInputError, SecurityFailure
from ..ids import content_sha256
from ..state.journal import canonical_json
from ..state.persistence import Persistence
from ..state.repositories import DraftStateRecord
from .topology import (
    conflicted_paths,
    observation_of,
    run_git,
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
    manifest = capture_edit_baseline(observation.root)
    manifest["rebase"] = _rebase_identity(observation.git_dir, observation.in_progress)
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



def capture_edit_baseline(repository):
    """Capture working files and the complete index, including stage zero."""
    manifest = worktree_manifest(repository)
    manifest["index"] = run_git(repository, ["ls-files", "--stage", "-z"]).stdout
    return manifest


def changed_worktree_paths(baseline, current):
    captured = {entry["path"]: entry for entry in baseline["entries"]}
    live = {entry["path"]: entry for entry in current["entries"]}
    return tuple(sorted(
        path for path in captured.keys() | live.keys()
        if captured.get(path) != live.get(path)
    ))


def _rebase_identity(git_dir, state):
    if state is None:
        return None
    # The sequencer's command list, onto commit and original branch must
    # survive an implementation turn unchanged along with the full index.
    metadata = git_dir / state
    return {
        path.name: content_sha256(path.read_bytes())
        for path in sorted(metadata.iterdir())
        if path.is_file()
    } if metadata.is_dir() else None


def draft_index_matches(persistence, draft, repository):
    observation = observation_of(repository)
    captured = draft_manifest(persistence, draft)
    return (
        captured.get("index") == run_git(
            repository, ["ls-files", "--stage", "-z"]
        ).stdout
        and captured.get("rebase") == _rebase_identity(
            observation.git_dir, observation.in_progress
        )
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
    return changed_worktree_paths(
        draft_manifest(persistence, draft), worktree_manifest(repository)
    )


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
    if not draft_index_matches(persistence, draft, repository):
        raise SecurityFailure(
            "Git index differs from the captured draft",
            code="DRAFT_INDEX_CHANGED",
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
