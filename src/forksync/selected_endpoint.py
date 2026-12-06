"""Directed endpoint feasibility and coherent slice decomposition (T014).

The controller selects one upstream endpoint per attempt and decides, from
mechanical evidence, whether that interval can be maintained as one net-delta
attempt.  A bound that does not fit is reported as an actionable HOLD; the
product never silently narrows the interval or drops conflicted paths, because
that would advance a partial migration while claiming the whole one.

An endpoint is feasible when:
  * the supplied pair and endpoint form a real forward interval
    (``accepted_upstream`` is a strict ancestor of the endpoint);
  ``merge_delta`` produces a result tree (exit code 0 or 1);
  * every conflicted path fits inside the configured slice bounds.

``merge_delta`` exit code 2 is a Git mechanism failure, not a judgement about
the interval, and is held separately.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Sequence

from .git_engine import GitRepository, OperationAuthority
from .git_engine import DraftResult
from .git_evidence import collect_net_delta, overlap_paths
from .outcomes import Hold
from .project_inputs import Limits


@dataclass(frozen=True)
class Slice:
    """One bounded unit of a net-delta interval: conflicts plus their context.

    ``conflicts`` are the paths the net-delta draft could not resolve mechanically;
    ``both_sides_touched`` are paths both the fork line and the upstream interval
    changed, which is why those conflicts exist; ``context`` are upstream-changed
    paths in the same directories that the resolver needs to see but should not
    rewrite.  ``scope_paths`` is what the assignment may write.
    """

    conflicts: tuple[bytes, ...]
    both_sides_touched: tuple[bytes, ...]
    context: tuple[bytes, ...]

    @property
    def scope_paths(self) -> tuple[bytes, ...]:
        return tuple(sorted(set(self.conflicts) | set(self.both_sides_touched)))

    @property
    def evidence_paths(self) -> tuple[bytes, ...]:
        return tuple(sorted(set(self.scope_paths) | set(self.context)))

    def as_dict(self) -> dict[str, Any]:
        from .git_engine import encode_path

        return {
            "conflicts": [encode_path(path) for path in self.conflicts],
            "both_sides_touched": [
                encode_path(path) for path in self.both_sides_touched
            ],
            "context": [encode_path(path) for path in self.context],
            "scope_path_count": len(self.scope_paths),
        }


@dataclass(frozen=True)
class EndpointSelection:
    """The selected endpoint, its mechanical feasibility, and its slices.

    ``blockers`` is non-empty only when this endpoint must not be attempted as
    one net-delta migration; ``reason`` then names the actionable alternative.
    """

    endpoint: str
    upstream_base: str
    pinned_target: str
    draft: DraftResult
    slices: tuple[Slice, ...]
    interval_changes: int
    conflict_count: int
    blockers: tuple[str, ...] = ()
    reason: str | None = None

    @property
    def feasible(self) -> bool:
        return not self.blockers

    def as_evidence(self) -> dict[str, Any]:
        from .git_engine import encode_path

        return {
            "accepted_upstream": self.upstream_base,
            "selected_endpoint": self.endpoint,
            "pinned_target": self.pinned_target,
            "interval": f"{self.upstream_base}..{self.endpoint}",
            "endpoint_is_target": self.endpoint == self.pinned_target,
            "changed_path_count": self.interval_changes,
            "conflict_path_count": self.conflict_count,
            "clean": self.draft.clean,
            "draft_result_tree": self.draft.result_tree,
            "conflicted_paths": [
                encode_path(path) for path in self.draft.conflicted_paths
            ],
            "slices": [slice.as_dict() for slice in self.slices],
            "blockers": list(self.blockers),
            "reason": self.reason,
        }


def _readonly_authority(
    *,
    project_id: str,
    run_id: str,
    attempt_id: str,
    checkout: Any,
    accepted_upstream: str,
    accepted_fork: str,
    endpoint: str,
    pinned_target: str,
    original_branch: str,
    original_head: str,
) -> OperationAuthority:
    return OperationAuthority(
        project_id=project_id,
        run_id=run_id,
        attempt_id=attempt_id,
        checkout=checkout,
        accepted_upstream=accepted_upstream,
        accepted_fork=accepted_fork,
        selected_endpoint=endpoint,
        ultimate_target=pinned_target,
        original_branch=original_branch,
        original_head=original_head,
        # A read-only operation may target the current workspace state, and it
        # never moves it: expected identities are the observed ones.
        expected_branch=original_branch,
        expected_head=original_head,
    )


def select_endpoint(
    store: Any,
    lock: Any,
    repository: GitRepository,
    *,
    run: Any,
    attempt_id: str,
    endpoint: str | None,
    limits: Limits,
) -> EndpointSelection:
    """Choose the endpoint for one attempt and prove its feasibility.

    Without an operator-pinned endpoint the whole remaining interval is
    attempted, so the endpoint is the run's pinned target: the product migrates
    everything it was asked to migrate, or it HOLDs.  A smaller endpoint is
    chosen only when the operator supplies it.  ``attempt_id`` is the identity
    the read-only evidence is bound to, so the audit trail records which attempt
    the feasibility decision justified.
    """

    project = store.get_project(run.project_id)
    selected = repository.resolve_commit(endpoint) if endpoint else run.pinned_target_commit
    upstream_base = run.base_upstream_commit
    pinned_target = run.pinned_target_commit
    if selected == upstream_base:
        raise Hold(
            "the selected endpoint is the accepted upstream commit itself",
            code="GIT_ENDPOINT_UPSTREAM_ONLY",
            stage="store",
            next_action="select an upstream commit the fork does not already contain",
        )
    if not repository.is_ancestor(upstream_base, selected):
        raise Hold(
            "the selected endpoint is not a descendant of the accepted upstream",
            code="GIT_ENDPOINT_NOT_FORWARD",
            stage="evidence",
            next_action="select an endpoint inside the accepted upstream interval",
        )
    if selected != pinned_target and not repository.is_ancestor(selected, pinned_target):
        raise Hold(
            "the selected endpoint does not lead to the pinned ultimate target",
            code="GIT_ENDPOINT_NOT_TOWARD_TARGET",
            stage="evidence",
            next_action=(
                "select an endpoint that is an ancestor-or-self of the pinned "
                "target, or pin a different target"
            ),
        )
    authority = _readonly_authority(
        project_id=project.project_id,
        run_id=run.run_id,
        attempt_id=attempt_id,
        checkout=repository.checkout,
        accepted_upstream=upstream_base,
        accepted_fork=run.base_fork_commit,
        endpoint=selected,
        pinned_target=pinned_target,
        original_branch=run.original_branch,
        original_head=run.original_head_commit,
    )
    draft = repository.prepare_draft(lock, authority)
    # ``prepare_draft`` accepts only merge-tree exit codes 0 and 1, so a mechanism
    # failure already surfaced as a Git HOLD inside the engine; anything reaching
    # here is a usable result tree with or without conflicts.
    if draft.exit_code not in (0, 1):
        raise Hold(
            "Git could not produce a usable net-delta result tree for this endpoint",
            code="GIT_MECHANISM_UNAVAILABLE",
            stage="git",
            next_action="verify the selected endpoint and Git version before retrying",
        )
    upstream_changes = collect_net_delta(repository, upstream_base, selected)
    fork_changes = collect_net_delta(repository, upstream_base, run.base_fork_commit)
    conflicts = set(draft.conflicted_paths)
    both_sides = overlap_paths(upstream_changes, fork_changes)
    slices = _decompose_slices(
        conflicts=conflicts,
        both_sides=both_sides,
        upstream_changes=upstream_changes.touched_paths,
        limits=limits,
    )
    blockers: list[str] = []
    reason: str | None = None
    if len(upstream_changes.changes) > limits.max_slice_paths:
        blockers.append("interval_exceeds_slice_path_bound")
        reason = (
            f"the interval changes {len(upstream_changes.changes)} paths, above the "
            f"approved bound of {limits.max_slice_paths}; pin a smaller endpoint or "
            "raise the bound deliberately"
        )
    if conflicts and len(slices) > limits.max_slices:
        blockers.append("conflict_slice_count_exceeds_bound")
        reason = (
            f"the interval needs {len(slices)} coherent slices, above the approved "
            f"bound of {limits.max_slices}; pin a smaller endpoint or raise the bound"
        )
    return EndpointSelection(
        endpoint=selected,
        upstream_base=upstream_base,
        pinned_target=pinned_target,
        draft=draft,
        slices=slices,
        interval_changes=len(upstream_changes.changes),
        conflict_count=len(conflicts),
        blockers=tuple(blockers),
        reason=reason,
    )


def _decompose_slices(
    *,
    conflicts: set[bytes],
    both_sides: set[bytes],
    upstream_changes: set[bytes],
    limits: Limits,
) -> tuple[Slice, ...]:
    """Group conflicted paths into coherent slices with their local context.

    Conflicts that share a directory are one unit: they usually come from one
    upstream refactor the fork also changed.  A conflict in a directory nothing
    else touches stays its own slice.  Context is bounded and read-only by scope
    (it is evidence, not a write target).
    """

    if not conflicts:
        touched = both_sides or set()
        if not touched:
            return (Slice(conflicts=(), both_sides_touched=(), context=()),)
        return (
            Slice(
                conflicts=(),
                both_sides_touched=tuple(sorted(touched)),
                context=tuple(sorted(upstream_changes - touched))[: limits.max_slice_paths],
            ),
        )
    by_directory: dict[bytes, set[bytes]] = {}
    for path in conflicts:
        directory = path.rpartition(b"/")[0]
        by_directory.setdefault(directory, set()).add(path)
    slices: list[Slice] = []
    for directory, paths in sorted(by_directory.items()):
        shared = {
            path
            for path in both_sides
            if path.rpartition(b"/")[0] == directory and path not in conflicts
        }
        context = {
            path
            for path in upstream_changes
            if path.rpartition(b"/")[0] == directory
            and path not in conflicts
            and path not in shared
        }
        slices.append(
            Slice(
                conflicts=tuple(sorted(paths)),
                both_sides_touched=tuple(sorted(shared)),
                context=tuple(sorted(context))[: limits.max_slice_paths],
            )
        )
    return tuple(slices)
