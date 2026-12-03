"""Deterministic Git impact collection for target-first endpoint selection."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..gitops.topology import observation_of, resolve_commit, run_git


@dataclass(frozen=True)
class UpstreamChange:
    base: str
    endpoint: str
    changed_paths: tuple[str, ...]
    deleted_paths: tuple[str, ...]
    renamed_paths: tuple[tuple[str, str], ...]
    conflict_candidates: tuple[str, ...]


@dataclass(frozen=True)
class EndpointEvidence:
    endpoint: str
    changed_paths: tuple[str, ...]
    deleted_paths: tuple[str, ...] = ()
    renamed_paths: tuple[tuple[str, str], ...] = ()
    conflict_paths: tuple[str, ...] = ()
    surviving_owners: tuple[str, ...] = ()
    replaced_owners: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    keeper_ids: tuple[str, ...] = ()
    security_boundaries: tuple[str, ...] = ()
    coherent_groups: tuple[tuple[str, ...], ...] = ()
    requires_evidence: tuple[str, ...] = ()
    keeper_risk: bool = False
    security_risk: bool = False
    metadata: dict = field(default_factory=dict)


def _parse_name_status(payload: str) -> tuple[
    list[str], list[str], list[tuple[str, str]]
]:
    tokens = payload.split("\0")
    changed: list[str] = []
    deleted: list[str] = []
    renamed: list[tuple[str, str]] = []
    index = 0
    while index < len(tokens):
        status = tokens[index]
        index += 1
        if not status:
            continue
        kind = status[:1]
        if kind in {"R", "C"}:
            if index + 1 >= len(tokens):
                break
            old_path = tokens[index]
            new_path = tokens[index + 1]
            index += 2
            changed.append(new_path)
            if kind == "R":
                renamed.append((old_path, new_path))
            continue
        if index >= len(tokens):
            break
        path = tokens[index]
        index += 1
        changed.append(path)
        if kind == "D":
            deleted.append(path)
    return sorted(set(changed)), sorted(set(deleted)), sorted(set(renamed))


def collect_upstream_change(
    repository: Path | str,
    upstream_base: str,
    endpoint: str,
    *,
    accepted_fork: str | None = None,
) -> UpstreamChange:
    observation = observation_of(repository)
    base = resolve_commit(observation.root, upstream_base)
    target = resolve_commit(observation.root, endpoint)
    output = run_git(
        observation.root,
        ["diff", "--name-status", "-z", "--find-renames", base, target],
    ).stdout
    changed, deleted, renamed = _parse_name_status(output)
    conflict_candidates: tuple[str, ...] = ()
    if accepted_fork is not None:
        fork = resolve_commit(observation.root, accepted_fork)
        fork_output = run_git(
            observation.root,
            ["diff", "--name-only", "-z", base, fork],
        ).stdout
        fork_paths = {path for path in fork_output.split("\0") if path}
        conflict_candidates = tuple(sorted(set(changed) & fork_paths))
    return UpstreamChange(
        base=base,
        endpoint=target,
        changed_paths=tuple(changed),
        deleted_paths=tuple(deleted),
        renamed_paths=tuple(renamed),
        conflict_candidates=conflict_candidates,
    )


def evidence_from_change(
    change: UpstreamChange,
    *,
    surviving_owners: tuple[str, ...] = (),
    replaced_owners: tuple[str, ...] = (),
    dependencies: tuple[str, ...] = (),
    keeper_ids: tuple[str, ...] = (),
    security_boundaries: tuple[str, ...] = (),
    coherent_groups: tuple[tuple[str, ...], ...] = (),
    requires_evidence: tuple[str, ...] = (),
    keeper_risk: bool = False,
    security_risk: bool = False,
) -> EndpointEvidence:
    return EndpointEvidence(
        endpoint=change.endpoint,
        changed_paths=change.changed_paths,
        deleted_paths=change.deleted_paths,
        renamed_paths=change.renamed_paths,
        conflict_paths=change.conflict_candidates,
        surviving_owners=tuple(surviving_owners),
        replaced_owners=tuple(replaced_owners),
        dependencies=tuple(dependencies),
        keeper_ids=tuple(keeper_ids),
        security_boundaries=tuple(security_boundaries),
        coherent_groups=tuple(coherent_groups),
        requires_evidence=tuple(requires_evidence),
        keeper_risk=keeper_risk,
        security_risk=security_risk,
    )


def collect_assignment_evidence(repository, change, draft, keepers):
    """Capture relevant blobs and conflict index stages, including absent paths."""
    paths = (
        set(change.changed_paths) | set(change.deleted_paths)
        | {old_path for old_path, _new_path in change.renamed_paths}
        | {keeper["path"] for keeper in keepers}
        | set(draft.conflict_paths)
    )

    def blob(ref, path):
        spec = f"{ref}{path}" if ref.startswith(":") else f"{ref}:{path}"
        output = run_git(repository, ["show", spec], check=False)
        return output.stdout if output.returncode == 0 else None

    return {
        "upstream_base": change.base,
        "endpoint": change.endpoint,
        "draft_id": draft.draft_id,
        "changed_paths": list(change.changed_paths),
        "deleted_paths": list(change.deleted_paths),
        "renamed_paths": list(change.renamed_paths),
        "source": {
            path: {
                "upstream_before": blob(change.base, path),
                "upstream_after": blob(change.endpoint, path),
                # Stage 1 is the merge base, 2 upstream and 3 the replayed fork.
                "conflict_stages": [
                    blob(f":{stage}:", path) for stage in (1, 2, 3)
                ] if path in draft.conflict_paths else [],
            }
            for path in sorted(paths)
        },
        "keepers": keepers,
    }
