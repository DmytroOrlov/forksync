"""Selected-endpoint feasibility assessed before expensive implementation.

The operator selects the endpoint; this module never discovers or substitutes
another one.  It answers one question with mechanical Git evidence: can the
accepted fork work be adapted at *this* endpoint, and if so into how many
coherent assignments.  Where the endpoint cannot work, the result is an
actionable HOLD naming the concrete evidence, never a silent fallback.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from . import git_evidence
from .git_engine import DraftResult, GitRepository
from .outcomes import Hold

_PATH_TOKEN = re.compile(r"`([^`\s]+)`")


@dataclass(frozen=True)
class EndpointAssessment:
    """Mechanical facts about one operator-selected endpoint."""

    endpoint_commit: str
    ultimate_target_commit: str | None
    fork_delta: tuple[dict[str, Any], ...]
    net_upstream_delta: tuple[dict[str, Any], ...]
    endpoint_to_target_delta: tuple[dict[str, Any], ...] | None
    renames: tuple[dict[str, Any], ...]
    deletions: tuple[bytes, ...]
    conflicted_paths: tuple[bytes, ...]
    conflict_stage_count: int
    keeper_obligations: tuple[dict[str, Any], ...]
    decision: str
    slices: tuple[tuple[bytes, ...], ...]
    rationale: str
    evidence: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "endpoint_commit": self.endpoint_commit,
            "ultimate_target_commit": self.ultimate_target_commit,
            "fork_delta_paths": len(self.fork_delta),
            "net_upstream_delta_paths": len(self.net_upstream_delta),
            "endpoint_to_target_delta_paths": (
                None
                if self.endpoint_to_target_delta is None
                else len(self.endpoint_to_target_delta)
            ),
            "renames": list(self.renames),
            "deletions": [path.decode("utf-8", "backslashreplace") for path in self.deletions],
            "conflicted_paths": [
                path.decode("utf-8", "backslashreplace")
                for path in self.conflicted_paths
            ],
            "conflict_stage_count": self.conflict_stage_count,
            "keeper_obligations": list(self.keeper_obligations),
            "decision": self.decision,
            "slices": [
                tuple(
                    path.decode("utf-8", "backslashreplace") for path in slice_paths
                )
                for slice_paths in self.slices
            ],
            "rationale": self.rationale,
            "evidence": self.evidence,
        }


def keeper_obligation_paths(keepers_text: str) -> tuple[str, ...]:
    """Extract the paths an approved Keepers document names literally.

    Only backticked, path-shaped tokens count, so prose about a module is not
    mistaken for an obligation the candidate must keep reachable.
    """

    found: set[str] = set()
    for token in _PATH_TOKEN.findall(keepers_text):
        if token.startswith("-") or " " in token:
            continue
        if "/" not in token and "." not in token:
            continue
        found.add(token)
    return tuple(sorted(found))


def keeper_obligation_state(
    repository: GitRepository,
    *,
    accepted_upstream_commit: str,
    accepted_fork_commit: str,
    endpoint: str,
    path: str,
) -> dict[str, Any]:
    """Report one keeper obligation's state at the fork and at the endpoint.

    ``deleted_at_endpoint`` means the path exists in the merge base (accepted
    upstream) but is absent at the endpoint, which is exactly how a rename-free
    deletion is recognized by Git.
    """

    token = path.encode("utf-8")
    in_base = repository.path_exists_in_commit(accepted_upstream_commit, token)
    return {
        "path": path,
        "present_in_accepted_upstream": in_base,
        "present_in_accepted_fork": repository.path_exists_in_commit(
            accepted_fork_commit, token
        ),
        "present_at_endpoint": repository.path_exists_in_commit(endpoint, token),
        "deleted_at_endpoint": in_base
        and not repository.path_exists_in_commit(endpoint, token),
    }


def assess_selected_endpoint(
    repository: GitRepository,
    *,
    base_upstream_commit: str,
    base_fork_commit: str,
    endpoint_commit: str,
    ultimate_target_commit: str | None,
    draft: DraftResult,
    keepers_text: str,
    max_paths_per_assignment: int,
    rename_bound: int,
) -> EndpointAssessment:
    """Measure one endpoint against the accepted pair and the durable draft."""

    endpoint = repository.resolve_commit(endpoint_commit)
    fork_delta = git_evidence.delta_inventory(
        repository, base_upstream_commit, base_fork_commit
    )
    net_upstream_delta = git_evidence.delta_inventory(
        repository, base_upstream_commit, endpoint
    )
    target_delta: tuple[dict[str, Any], ...] | None = None
    if ultimate_target_commit is not None:
        target = repository.resolve_commit(ultimate_target_commit)
        if endpoint != target and not repository.is_ancestor(endpoint, target):
            raise Hold(
                "pinned ultimate target is not a descendant of the selected endpoint",
                code="SELECTED_ENDPOINT_TARGET_ANCESTRY",
                stage="selected_endpoint",
                next_action="pin a target at or after the selected endpoint",
            )
        target_delta = git_evidence.delta_inventory(repository, endpoint, target)

    conflicted = tuple(draft.conflicted_paths)
    renames = git_evidence.rename_inventory(net_upstream_delta)
    deleted = git_evidence.deletions(net_upstream_delta)
    obligations = tuple(
        keeper_obligation_state(
            repository,
            accepted_upstream_commit=base_upstream_commit,
            accepted_fork_commit=base_fork_commit,
            endpoint=endpoint,
            path=token,
        )
        for token in keeper_obligation_paths(keepers_text)
    )

    evidence = {
        "fork_delta_paths": len(fork_delta),
        "net_upstream_delta_paths": len(net_upstream_delta),
        "rename_count": len(renames),
        "deletion_count": len(deleted),
        "conflicted_path_count": len(conflicted),
        "conflict_stage_count": len(draft.stages),
        "keeper_obligation_count": len(obligations),
    }

    if len(renames) > rename_bound:
        raise Hold(
            "selected endpoint carries more rename evidence than the configured "
            f"bound ({len(renames)} renames > {rename_bound}); rename-following work "
            "cannot be bounded at this endpoint",
            code="SELECTED_ENDPOINT_RENAME_BOUND",
            stage="selected_endpoint",
            next_action=(
                "select an endpoint with a smaller mechanical rename surface, or "
                "raise the configured rename bound deliberately"
            ),
        )
    dropped = tuple(
        state["path"]
        for state in obligations
        if state["deleted_at_endpoint"] and state["present_in_accepted_fork"]
    )
    if dropped:
        raise Hold(
            "selected endpoint deletes approved keeper obligations the accepted "
            "fork still carries: " + ", ".join(dropped),
            code="SELECTED_ENDPOINT_OBLIGATION_DROPPED",
            stage="selected_endpoint",
            next_action=(
                "select an endpoint before the deletion, or have the operator approve "
                "removing the named keeper obligation"
            ),
        )
    if net_upstream_delta and _advances_nothing(
        repository,
        base_fork_commit=base_fork_commit,
        endpoint=endpoint,
        delta=net_upstream_delta,
    ):
        raise Hold(
            "selected endpoint contributes no content the accepted fork does not "
            "already hold, so adapting here would only reproduce existing work",
            code="SELECTED_ENDPOINT_WASTEFUL",
            stage="selected_endpoint",
            next_action=(
                "select an endpoint carrying net upstream change, or accept the "
                "current accepted state without a maintenance run"
            ),
        )

    work_paths = sorted(
        set(
            git_evidence.delta_paths(net_upstream_delta)
            | set(conflicted)
            | {
                _as_bytes(entry["from"]) | _as_bytes(entry["to"])
                for entry in renames
            }
        )
    )
    if len(conflicted) == 0 and len(work_paths) <= max_paths_per_assignment:
        decision = "direct"
        slices: tuple[tuple[bytes, ...], ...] = (tuple(work_paths),)
        rationale = (
            f"{len(work_paths)} paths adapt without conflict at this endpoint"
        )
    else:
        decision = "decomposed"
        slices = _slice_paths(work_paths, conflicted, max_paths_per_assignment)
        rationale = (
            f"{len(conflicted)} conflicted paths and {len(work_paths)} work paths "
            f"decompose into {len(slices)} coherent assignments at this endpoint"
        )

    return EndpointAssessment(
        endpoint_commit=endpoint,
        ultimate_target_commit=(
            None
            if ultimate_target_commit is None
            else repository.resolve_commit(ultimate_target_commit)
        ),
        fork_delta=fork_delta,
        net_upstream_delta=net_upstream_delta,
        endpoint_to_target_delta=target_delta,
        renames=renames,
        deletions=deleted,
        conflicted_paths=conflicted,
        conflict_stage_count=len(draft.stages),
        keeper_obligations=obligations,
        decision=decision,
        slices=slices,
        rationale=rationale,
        evidence=evidence,
    )


def _advances_nothing(
    repository: GitRepository,
    *,
    base_fork_commit: str,
    endpoint: str,
    delta: tuple[dict[str, Any], ...],
) -> bool:
    """True when every endpoint-delta path already matches the accepted fork.

    Blob identity is compared between the endpoint tree and the accepted fork
    tree.  An endpoint whose changed paths all hold identical content adds no
    work to adapt, so a maintenance run at it is pure churn.
    """

    paths = git_evidence.delta_paths(delta)
    pairs = git_evidence.blob_pairs(repository, endpoint, base_fork_commit, paths)
    if not pairs:
        return False
    return all(
        pair["identical"]
        or (pair["left_blob"] is None and pair["right_blob"] is None)
        for pair in pairs
    )


def _slice_paths(
    work_paths: tuple[bytes, ...],
    conflicted: tuple[bytes, ...],
    max_paths_per_assignment: int,
) -> tuple[tuple[bytes, ...], ...]:
    """Chunk work paths deterministically, conflicted paths first.

    Determinism matters: a resumed run must plan the same assignment identities
    from the same durable draft evidence.
    """

    conflicted_set = set(conflicted)
    ordered = sorted(work_paths, key=lambda path: (path not in conflicted_set, path))
    size = max(1, max_paths_per_assignment)
    return tuple(
        tuple(ordered[start : start + size])
        for start in range(0, len(ordered), size)
    )


def _as_bytes(value: Any) -> bytes:
    """Accept either a raw path or the encoded text form used in evidence."""

    if isinstance(value, bytes):
        return value
    return str(value).encode("utf-8")
