"""Bounded, controller-owned Git evidence for planning and implementation.

This module assembles the exact, bounded evidence the planner and the
implementation session receive.  It never exposes ``GitRepository.run`` as a
model-controlled executor: every read goes through the accepted bounded Git
engine methods (``changed_paths``, ``tree_entries``, ``read_blob``,
``commit_details``, ``is_ancestor``, ``path_exists_in_commit``).  Model and
repository content is untrusted input; it is serialized as data, never as
controller authority.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any, Iterable

from .git_engine import GitRepository, encode_path
from .outcomes import ForksyncError

# Evidence bounds.  A single evidence pack must stay inside the native prompt
# bound (ProjectInputs.limits.max_prompt_bytes, default 128 KiB) together with
# the role instructions and knowledge documents, so these are deliberately
# well below that budget.  They stop one large history or blob from crowding
# out the obligations the planner and implementer must actually read.
MAX_PATHS_PER_SECTION = 48
MAX_SOURCE_BYTES = 24 * 1024
MAX_SECTION_CHARS = 16_000
MAX_EVIDENCE_CHARS = 48_000


def _text(path: bytes) -> str:
    """Lossless display of a Git byte path for evidence serialization."""

    return os.fsdecode(path)


def _clip(text: str, limit: int = MAX_SECTION_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... [evidence clipped at {limit} characters]"


def _format_changes(changes: tuple[Any, ...], *, limit: int) -> list[dict[str, Any]]:
    """Serialize ChangedPath records, preserving rename old/new paths."""

    result: list[dict[str, Any]] = []
    for change in changes[:limit]:
        item: dict[str, Any] = {"kind": change.kind, "path": _text(change.path)}
        if change.previous_path is not None:
            item["previous_path"] = _text(change.previous_path)
        result.append(item)
    if len(changes) > limit:
        result.append(
            {
                "kind": "truncated",
                "path": f"{len(changes) - limit} further changes omitted",
            }
        )
    return result


def fork_customization(
    repository: GitRepository,
    accepted_upstream: str,
    accepted_fork: str,
) -> dict[str, Any]:
    """The fork's own changes relative to the accepted upstream.

    These are the customizations maintenance must preserve.  Renames retain
    both the old and the new path so a relocated assertion is not mistaken for
    a deletion.
    """

    changes = repository.changed_paths(accepted_upstream, accepted_fork)
    return {
        "accepted_upstream": accepted_upstream,
        "accepted_fork": accepted_fork,
        "changed": _format_changes(changes, limit=MAX_PATHS_PER_SECTION),
        "changed_count": len(changes),
    }


def net_upstream_changes(
    repository: GitRepository,
    accepted_upstream: str,
    selected_endpoint: str,
) -> dict[str, Any]:
    """Net upstream movement from the accepted upstream to the endpoint.

    Deletions and renames are reported explicitly because they are the changes
    most likely to break a preserved keeper.
    """

    changes = repository.changed_paths(accepted_upstream, selected_endpoint)
    deleted = [c for c in changes if c.kind == "deleted"]
    renamed = [c for c in changes if c.kind == "renamed"]
    added = [c for c in changes if c.kind == "added"]
    return {
        "accepted_upstream": accepted_upstream,
        "selected_endpoint": selected_endpoint,
        "changed": _format_changes(changes, limit=MAX_PATHS_PER_SECTION),
        "changed_count": len(changes),
        "deleted_count": len(deleted),
        "renamed_count": len(renamed),
        "added_count": len(added),
    }


def draft_conflict_evidence(draft: Any) -> dict[str, Any]:
    """Actual deletions/renames/conflicts from the prepared merge-tree draft.

    ``DraftResult.as_evidence`` already preserves the result tree, exact stage
    tuples, absent sides, typed messages and related paths; this surfaces it as
    the feasibility/assignment evidence section without re-deriving anything.
    """

    evidence = draft.as_evidence()
    return {
        "conflicted_paths": evidence["conflicted_paths"],
        "conflict_count": len(evidence["conflicted_paths"]),
        "stages": evidence["stages"],
        "messages": evidence["messages"],
        "result_tree": evidence["result_tree"],
        "clean": evidence["clean"],
    }


def read_source_at(
    repository: GitRepository,
    commit: str,
    path: bytes,
    *,
    max_bytes: int = MAX_SOURCE_BYTES,
) -> dict[str, Any]:
    """Bounded read of one source path at one commit.

    Returns the blob text when the path exists and is readable within the byte
    bound; otherwise an explicit absence/limit marker.  Binary or oversized
    blobs are reported as such rather than inlined.
    """

    if not repository.path_exists_in_commit(commit, path):
        return {"path": _text(path), "commit": commit, "state": "absent"}
    entries = {
        entry.path: entry
        for entry in repository.tree_entries(commit)
        if entry.path == path
    }
    entry = entries.get(path)
    if entry is None or entry.object_type != "blob":
        return {"path": _text(path), "commit": commit, "state": "not-a-blob"}
    try:
        content = repository.read_blob(entry.object_id, max_bytes=max_bytes)
    except Exception:
        return {"path": _text(path), "commit": commit, "state": "unreadable"}
    if b"\x00" in content:
        return {
            "path": _text(path),
            "commit": commit,
            "state": "binary",
            "object_id": entry.object_id,
        }
    return {
        "path": _text(path),
        "commit": commit,
        "state": "text",
        "object_id": entry.object_id,
        "text": content.decode("utf-8", "backslashreplace"),
    }


def targeted_source_evidence(
    repository: GitRepository,
    commit: str,
    paths: tuple[bytes, ...],
) -> dict[str, Any]:
    """Bounded targeted reads of the paths an assignment actually touches."""

    selected = tuple(paths)[:MAX_PATHS_PER_SECTION]
    return {
        "commit": commit,
        "reads": [read_source_at(repository, commit, path) for path in selected],
        "truncated": len(paths) > MAX_PATHS_PER_SECTION,
    }


def ultimate_target_owner_evidence(
    repository: GitRepository,
    selected_endpoint: str,
    ultimate_target: str,
    paths: tuple[bytes, ...],
) -> dict[str, Any] | None:
    """Optional owner evidence for a later ultimate target within the same run.

    Returns ``None`` when the ultimate target equals the selected endpoint (no
    later target supplied).  Otherwise it reports which of the assignment paths
    still exist and who owns them at the ultimate target, using verified
    ancestry so a non-descendant target can never be presented as reachable.
    """

    if ultimate_target == selected_endpoint:
        return None
    if not repository.is_ancestor(selected_endpoint, ultimate_target):
        return {
            "ultimate_target": ultimate_target,
            "state": "not-a-descendant-of-selected-endpoint",
        }
    owners: list[dict[str, Any]] = []
    for path in tuple(paths)[:MAX_PATHS_PER_SECTION]:
        owners.append(
            {
                "path": _text(path),
                "exists_at_target": repository.path_exists_in_commit(
                    ultimate_target, path
                ),
            }
        )
    return {
        "ultimate_target": ultimate_target,
        "selected_endpoint": selected_endpoint,
        "state": "verified-descendant",
        "owners": owners,
    }


@dataclass(frozen=True)
class FeasibilityEvidence:
    """One bounded feasibility pack for the operator-selected endpoint."""

    payload: dict[str, Any]

    def as_prompt_section(self) -> str:
        import json

        return _clip(json.dumps(self.payload, sort_keys=True, indent=2))


def build_feasibility_evidence(
    repository: GitRepository,
    *,
    accepted_upstream: str,
    accepted_fork: str,
    selected_endpoint: str,
    ultimate_target: str,
    draft: Any,
    knowledge_sections: dict[str, str],
    assignment_paths: tuple[bytes, ...] = (),
) -> FeasibilityEvidence:
    """Assemble the single bounded feasibility evidence pack.

    It contains the accepted-fork customization, the net upstream changes, the
    actual draft conflicts, the relevant Contract/Keepers/Seams text, the exact
    selected endpoint, targeted current source and (when supplied) the ultimate
    target owner evidence.  No alternative endpoint is discovered or selected
    here; Stage A assesses only the operator-supplied endpoint.
    """

    payload: dict[str, Any] = {
        "selected_endpoint": selected_endpoint,
        "ultimate_target": ultimate_target,
        "fork_customization": fork_customization(
            repository, accepted_upstream, accepted_fork
        ),
        "net_upstream_changes": net_upstream_changes(
            repository, accepted_upstream, selected_endpoint
        ),
        "draft_conflicts": draft_conflict_evidence(draft),
        "knowledge": knowledge_sections,
    }
    if assignment_paths:
        payload["targeted_source"] = targeted_source_evidence(
            repository, selected_endpoint, assignment_paths
        )
        payload["ultimate_target_owners"] = ultimate_target_owner_evidence(
            repository, selected_endpoint, ultimate_target, assignment_paths
        )
    return FeasibilityEvidence(payload=payload)


def _authorized_commit(
    repository: GitRepository,
    value: Any,
    allowed_commits: frozenset[str],
    *,
    label: str,
) -> str:
    """Resolve one explicit object id and require it to be authorized.

    A request may name only an explicit full/abbreviated object id that resolves
    to a commit the controller already authorized for this assignment.  Symbolic
    refs (``HEAD``, branch names) and any other commit are rejected so a request
    cannot widen the evidence boundary.
    """

    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-fA-F]{7,64}", value):
        raise ValueError(f"{label} must be an explicit object id")
    try:
        resolved = repository.resolve_commit(value)
    except ForksyncError as exc:
        raise ValueError(f"{label} does not resolve to a commit") from exc
    if resolved not in allowed_commits:
        raise ValueError(f"{label} is outside the authorized evidence commits")
    return resolved


def resolve_evidence_request(
    repository: GitRepository,
    request: dict[str, Any],
    *,
    allowed_commit: str,
    allowed_commits: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Resolve one narrowly structured evidence request.

    The planner and implementer may request only bounded reads of Git objects
    and history that the controller has already authorized for this assignment:
    a source blob at an authorized commit, a tree inventory, the changed paths
    between two authorized commits, or ancestry between two authorized commits.
    Arbitrary argv, shell and repository mutation are not representable here.
    Requests naming any commit outside the authorized set are rejected.
    """

    authorized = frozenset(allowed_commits or (allowed_commit,))
    if allowed_commit not in authorized:
        authorized = authorized | {allowed_commit}
    kind = request.get("kind")
    if kind == "read_source":
        path = request.get("path")
        if not isinstance(path, str) or not path:
            raise ValueError("read_source requires a path")
        commit = _authorized_commit(
            repository,
            request.get("commit", allowed_commit),
            authorized,
            label="read_source commit",
        )
        return read_source_at(repository, commit, os.fsencode(path))
    if kind == "tree_inventory":
        commit = _authorized_commit(
            repository,
            request.get("commit", allowed_commit),
            authorized,
            label="tree_inventory commit",
        )
        entries = repository.tree_entries(commit)
        return {
            "commit": commit,
            "entries": [
                {"mode": e.mode, "type": e.object_type, "path": _text(e.path)}
                for e in entries[:MAX_PATHS_PER_SECTION]
            ],
            "truncated": len(entries) > MAX_PATHS_PER_SECTION,
        }
    if kind == "changed_paths":
        base = _authorized_commit(
            repository,
            request.get("base_commit", allowed_commit),
            authorized,
            label="changed_paths base commit",
        )
        other = _authorized_commit(
            repository,
            request.get("other_commit"),
            authorized,
            label="changed_paths other commit",
        )
        changes = repository.changed_paths(base, other)
        return {
            "from": base,
            "to": other,
            "changed": _format_changes(changes, limit=MAX_PATHS_PER_SECTION),
        }
    if kind == "is_ancestor":
        ancestor = _authorized_commit(
            repository,
            request.get("ancestor"),
            authorized,
            label="is_ancestor ancestor",
        )
        descendant = _authorized_commit(
            repository,
            request.get("descendant"),
            authorized,
            label="is_ancestor descendant",
        )
        return {
            "ancestor": ancestor,
            "descendant": descendant,
            "is_ancestor": repository.is_ancestor(ancestor, descendant),
        }
    raise ValueError(f"unsupported evidence request kind: {kind!r}")
