"""Bounded mechanical Git evidence collected by the controller.

Every function here reads Git objects through the accepted ``git_engine`` reader
and returns a payload small enough to place in front of a model.  The controller
- not the model - owns Git: the model receives these observations and is told that
enclosed source text is untrusted data.  Rename records follow ``ChangedPath``:
``(kind, path, previous_path)`` where ``kind`` is one of ``A M D R T C``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Sequence

from .git_engine import (
    GitRepository,
    DraftResult,
    TreeEntry,
    encode_path,
)
from .outcomes import Hold

# Evidence bounds.  A blob above the excerpt bound is replaced by its object
# identity, so evidence size never depends on repository content.
EVIDENCE_EXCERPT_BYTES = 2 * 1024
MAX_HISTORY_ENTRIES = 12
MAX_SLICE_PATHS = 200


def display(path: bytes) -> str:
    """Filesystem-displayable form of a byte-exact Git path."""

    return os.fsdecode(path)


@dataclass(frozen=True)
class PathChange:
    """One rename-aware path change: kind, current path, prior path if renamed."""

    kind: str
    path: bytes
    previous_path: bytes | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "path": display(self.path),
            "previous_path": (
                None
                if self.previous_path is None
                else display(self.previous_path)
            ),
        }


@dataclass(frozen=True)
class NetDelta:
    """Rename-aware net change between two durable commits."""

    base: str
    target: str
    changes: tuple[PathChange, ...]

    @property
    def touched_paths(self) -> set[bytes]:
        paths: set[bytes] = set()
        for change in self.changes:
            paths.add(change.path)
            if change.previous_path is not None:
                paths.add(change.previous_path)
        return paths

    @property
    def deletions(self) -> tuple[PathChange, ...]:
        return tuple(change for change in self.changes if change.kind == "D")

    @property
    def renames(self) -> tuple[PathChange, ...]:
        return tuple(change for change in self.changes if change.kind == "R")

    def as_dict(self) -> dict[str, Any]:
        return {
            "base": self.base,
            "target": self.target,
            "change_count": len(self.changes),
            "changes": [change.as_dict() for change in self.changes],
        }


def collect_net_delta(
    repository: GitRepository, base: str, target: str
) -> NetDelta:
    """Rename-aware net delta between two durable commits, within the bound."""

    changes = repository.changed_paths(base, target, detect_renames=True)
    if len(changes) > MAX_SLICE_PATHS:
        raise Hold(
            f"net delta spans {len(changes)} paths, above the bounded "
            f"{MAX_SLICE_PATHS} evidence limit",
            code="EVIDENCE_DELTA_TOO_BROAD",
            stage="evidence",
            next_action="select an endpoint whose interval fits the limits",
        )
    return NetDelta(
        base=repository.resolve_commit(base),
        target=repository.resolve_commit(target),
        changes=tuple(
            sorted(
                (
                    PathChange(
                        kind=change.kind,
                        path=change.path,
                        previous_path=change.previous_path,
                    )
                    for change in changes
                ),
                key=lambda change: (change.path, change.kind),
            )
        ),
    )


def overlap_paths(*deltas: NetDelta) -> set[bytes]:
    """Paths every supplied delta touches; these are the conflict candidates."""

    shared: set[bytes] | None = None
    for delta in deltas:
        if shared is None:
            shared = set(delta.touched_paths)
        else:
            shared &= delta.touched_paths
    return shared or set()


def _blob_object(
    repository: GitRepository, commit: str, path: bytes
) -> str | None:
    """Blob object id for ``path`` inside ``commit``, or None when absent."""

    for entry in repository.tree_entries(commit):
        if entry.path == path:
            return entry.object_id if entry.object_type == "blob" else None
    return None


def source_excerpt(
    repository: GitRepository,
    commit: str,
    path: bytes,
    *,
    max_bytes: int = EVIDENCE_EXCERPT_BYTES,
) -> dict[str, Any]:
    """Bounded content observation for one path at one commit.

    A blob larger than the excerpt bound is reported by identity, so evidence
    size never depends on repository content; the model can still read the file
    through its own authorized tools when it needs more.
    """

    object_id = _blob_object(repository, commit, path)
    if object_id is None:
        return {"path": display(path), "present": False}
    try:
        content = repository.read_blob(object_id, max_bytes=max_bytes)
    except Hold as failure:
        if failure.code != "GIT_OUTPUT_TOO_LARGE":
            raise
        return {
            "path": display(path),
            "commit": commit,
            "object_id": object_id,
            "present": True,
            "truncated": True,
            "reason": f"blob exceeds the {max_bytes} byte excerpt bound",
        }
    return {
        "path": display(path),
        "commit": commit,
        "object_id": object_id,
        "present": True,
        "byte_length": len(content),
        "content": content.decode("utf-8", errors="replace"),
    }


def path_sources(
    repository: GitRepository,
    path: bytes,
    *,
    revisions: Sequence[tuple[str, str]],
) -> dict[str, Any]:
    """Compare one path across named revisions.

    ``revisions`` pairs are ``(label, commit)``; the label is what the model
    sees, so observations stay attributable to durable identities such as
    ``accepted_fork`` and ``selected_endpoint``.
    """

    observed: dict[str, Any] = {}
    for label, commit in revisions:
        observed[label] = source_excerpt(repository, repository.resolve_commit(commit), path)
    return {"path": display(path), "revisions": observed}


def targeted_history(
    repository: GitRepository,
    commit: str,
    path: bytes,
    *,
    max_entries: int = MAX_HISTORY_ENTRIES,
) -> tuple[dict[str, str], ...]:
    """Bounded upstream history that actually touched ``path``.

    Only commit, parents and authoring date are collected: the point is to show
    where an upstream decision came from, not to replay a log.
    """

    completed = repository.run(
        [
            "log",
            "-z",
            f"--max-count={max_entries}",
            "--format=%H%x1f%P%x1f%aI",
            "--",
            display(path),
        ],
        allowed=(0,),
    )
    records: list[dict[str, str]] = []
    for record in completed.stdout.split(b"\x00"):
        if not record:
            continue
        commit_id, separator, remainder = record.partition(b"\x1f")
        parents_text, _, authored = remainder.rpartition(b"\x1f")
        if not separator or not authored:
            raise Hold(
                "targeted history output is malformed",
                code="EVIDENCE_HISTORY_INVALID",
                stage="evidence",
            )
        records.append(
            {
                "commit": commit_id.decode("ascii", "replace"),
                # An empty parent list means the commit is a repository root.
                "parents": parents_text.decode("ascii", "replace"),
                "authored": authored.decode("ascii", "replace"),
            }
        )
    return tuple(records)


def draft_evidence(
    draft: DraftResult,
    *,
    max_paths: int = 40,
    max_stages_per_path: int = 3,
) -> dict[str, Any]:
    """Bounded model-facing view of the durable net-delta draft.

    Stage semantics are fixed by the accepted engine: stage 1 = accepted upstream,
    stage 2 = selected endpoint, stage 3 = accepted fork.  Absent sides are kept,
    because a missing side is itself the evidence.  Paths are filesystem-displayable
    here; the stored form stays byte-exact in ``git_engine``/``store``.
    """

    conflicted = sorted(display(path) for path in draft.conflicted_paths)
    stages_by_path: dict[str, list[dict[str, Any]]] = {}
    for stage in draft.stages:
        path = display(stage.path)
        bucket = stages_by_path.setdefault(path, [])
        if len(bucket) < max_stages_per_path:
            bucket.append(
                {
                    "mode": stage.mode,
                    "stage": stage.stage,
                    "object_id": stage.object_id,
                }
            )
    return {
        "result_tree": draft.result_tree,
        "exit_code": draft.exit_code,
        "clean": draft.clean,
        "conflicted_paths": conflicted[:max_paths],
        "conflict_path_count": len(conflicted),
        "stages": stages_by_path,
        "messages": [
            {
                "message_type": message.message_type,
                "paths": [display(path) for path in message.paths],
                "text": message.text,
            }
            for message in draft.messages
        ][:max_paths],
        "stage_semantics": {
            "1": "accepted upstream",
            "2": "selected endpoint",
            "3": "accepted fork",
        },
    }


def tree_inventory(
    repository: GitRepository, commit: str, *, prefix: bytes
) -> tuple[TreeEntry, ...]:
    """Tree entries under one directory prefix, bounded by the engine's cap."""

    exact = repository.resolve_commit(commit)
    return tuple(
        entry for entry in repository.tree_entries(exact) if entry.path.startswith(prefix)
    )


def encode_paths(paths: Sequence[bytes]) -> list[str]:
    """Stored form of byte paths, matching the durable store's encoding."""

    return [encode_path(path) for path in paths]
