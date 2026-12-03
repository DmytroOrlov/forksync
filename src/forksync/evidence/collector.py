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
