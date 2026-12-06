"""Bounded mechanical Git evidence for one selected endpoint.

This module only reads.  Every value comes from the accepted GitRepository
read surface and is byte-exact inside explicit bounds: net deltas between two
commits, rename and deletion inventory, merge conflict stage content,
targeted source excerpts and closure checks against one exact tree.  Nothing
here decides meaning; the planner and the controller judge what the evidence
shows.
"""

from __future__ import annotations

from typing import Any, Final, Mapping, Sequence

from .git_engine import (
    ChangedPath,
    ConflictStage,
    DraftResult,
    GitRepository,
    TreeEntry,
    encode_path,
)
from .outcomes import Hold

MAX_DELTA_PATHS: Final[int] = 4_096
MAX_BLOB_EXCERPT_BYTES: Final[int] = 24 * 1024
MAX_TREE_SCAN_ENTRIES: Final[int] = 20_000
_EXCERPT_CAP: Final[int] = 4_096


def delta_inventory(
    repository: GitRepository,
    old_commit: str,
    new_commit: str,
    *,
    detect_renames: bool = True,
    bound: int = MAX_DELTA_PATHS,
) -> tuple[dict[str, Any], ...]:
    """Report the net path delta between two commits as (kind, old, new).

    ``kind`` is Git's name-status letter: A, M, D, R, C, T.  A rename keeps both
    paths so a move is never mistaken for an unrelated delete and add.
    """

    changes = repository.changed_paths(
        old_commit, new_commit, detect_renames=detect_renames
    )
    if len(changes) > bound:
        raise Hold(
            f"commit delta exceeds the {bound} path evidence bound",
            code="EVIDENCE_DELTA_TOO_LARGE",
            stage="evidence",
            next_action="choose a narrower endpoint or raise the configured bound",
        )
    return tuple(
        {
            "kind": change.kind,
            "path": encode_path(change.path),
            "previous_path": (
                None
                if change.previous_path is None
                else encode_path(change.previous_path)
            ),
        }
        for change in changes
    )


def delta_paths(
    inventory: Sequence[Mapping[str, Any]], *, kinds: frozenset[str] | None = None
) -> tuple[bytes, ...]:
    """Collect changed paths of the requested kinds, sorted and deduplicated."""

    paths: set[bytes] = set()
    for entry in inventory:
        if kinds is None or entry["kind"] in kinds:
            paths.update(
                value
                for value in (entry["path"], entry["previous_path"])
                if value is not None
            )
    return tuple(sorted(paths))


def rename_inventory(
    inventory: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, Any], ...]:
    """List renames and copies as (previous_path, path) pairs."""

    return tuple(
        {"kind": entry["kind"], "from": entry["previous_path"], "to": entry["path"]}
        for entry in inventory
        if entry["kind"] in {"R", "C"}
    )


def deletions(inventory: Sequence[Mapping[str, Any]]) -> tuple[bytes, ...]:
    """List paths removed by the delta, including a rename's old side."""

    return delta_paths(inventory, kinds=frozenset({"D"}))


def tree_inventory(
    repository: GitRepository, commit_or_tree: str, *, bound: int = MAX_TREE_SCAN_ENTRIES
) -> tuple[TreeEntry, ...]:
    """Read one exact tree's entries under a bounded entry count."""

    entries = repository.tree_entries(commit_or_tree, max_entries=bound)
    return entries


def path_entry(
    repository: GitRepository, commit_or_tree: str, path: bytes, *, bound: int = MAX_TREE_SCAN_ENTRIES
) -> TreeEntry | None:
    """Locate one path's entry inside one exact tree, or report absence."""

    for entry in tree_inventory(repository, commit_or_tree, bound=bound):
        if entry.path == path:
            return entry
    return None


def bounded_blob_excerpt(
    repository: GitRepository,
    object_id: str,
    *,
    max_bytes: int = MAX_BLOB_EXCERPT_BYTES,
) -> dict[str, Any]:
    """Read a blob excerpt without letting an oversized object escape the bound."""

    try:
        content = repository.read_blob(object_id, max_bytes=max_bytes)
    except Hold as error:
        if error.code == "GIT_OUTPUT_TOO_LARGE":
            return {
                "object_id": object_id,
                "present": True,
                "excerpt": None,
                "truncated": True,
                "reason": "blob exceeds the evidence byte bound",
            }
        raise
    decoded = content.decode("utf-8", "backslashreplace")
    truncated = len(content) > _EXCERPT_CAP
    return {
        "object_id": object_id,
        "present": True,
        "excerpt": decoded[:_EXCERPT_CAP] if truncated else decoded,
        "truncated": truncated,
        "byte_length": len(content),
    }


def conflict_stage_evidence(
    repository: GitRepository,
    draft: DraftResult,
    path: bytes,
    *,
    max_bytes: int = MAX_BLOB_EXCERPT_BYTES,
) -> tuple[dict[str, Any], ...]:
    """Read each conflict side for one path as (stage number, blob, excerpt).

    Stage 1 is the merge base, stage 2 the endpoint side, stage 3 the accepted
    fork side.  A missing side (delete/modify or add/add shapes) is reported
    as absent rather than invented.
    """

    evidence: list[dict[str, Any]] = []
    for stage in (1, 2, 3):
        found = next(
            (item for item in draft.stages_for(path) if item.stage == stage), None
        )
        if found is None:
            evidence.append({"stage": stage, "present": False})
            continue
        blob = bounded_blob_excerpt(repository, found.object_id, max_bytes=max_bytes)
        evidence.append(
            {
                "stage": stage,
                "present": True,
                "mode": found.mode,
                "object_id": found.object_id,
                "excerpt": blob["excerpt"],
                "truncated": blob["truncated"],
            }
        )
    return tuple(evidence)


def closure_evidence(
    repository: GitRepository,
    commit: str,
    paths: Sequence[bytes],
    *,
    bound: int = MAX_TREE_SCAN_ENTRIES,
) -> dict[str, Any]:
    """Show whether each required path reaches the exact candidate tree."""

    entries = tree_inventory(repository, commit, bound=bound)
    present = {entry.path: entry for entry in entries}
    return {
        "commit": commit,
        "tree": repository.tree_of(commit),
        "entries": [
            {
                "path": encode_path(path),
                "present": path in present,
                "blob": (
                    present[path].object_id if path in present else None
                ),
            }
            for path in paths
        ],
        "absent": [encode_path(path) for path in paths if path not in present],
    }


def blob_pairs(
    repository: GitRepository,
    left_commit: str,
    right_commit: str,
    paths: Sequence[bytes],
    *,
    bound: int = MAX_TREE_SCAN_ENTRIES,
) -> tuple[dict[str, Any], ...]:
    """Compare one path's blob identity between two exact trees.

    Equal blob ids mean the two commits already hold identical content for
    that path, which is how an endpoint that advances nothing is detected
    mechanically instead of by guesswork.
    """

    left = {entry.path: entry for entry in tree_inventory(repository, left_commit, bound=bound)}
    right = {entry.path: entry for entry in tree_inventory(repository, right_commit, bound=bound)}
    pairs: list[dict[str, Any]] = []
    for path in paths:
        left_entry = left.get(path)
        right_entry = right.get(path)
        pairs.append(
            {
                "path": encode_path(path),
                "left_blob": (
                    left_entry.object_id if left_entry is not None else None
                ),
                "right_blob": (
                    right_entry.object_id if right_entry is not None else None
                ),
                "identical": (
                    left_entry is not None
                    and right_entry is not None
                    and left_entry.object_id == right_entry.object_id
                ),
            }
        )
    return tuple(pairs)
