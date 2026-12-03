"""Checkpoint ref naming, creation, and observation."""

from __future__ import annotations

from pathlib import Path

from ..errors import BlockedError
from ..state.persistence import Persistence
from .topology import ref_value, resolve_commit, run_git, tree_of


def checkpoint_ref_name(
    project_id: str, promotion_id: str, *, fixture_only: bool
) -> str:
    namespace = (
        "refs/forksync/fixture-checkpoints"
        if fixture_only
        else "refs/forksync/checkpoints"
    )
    return f"{namespace}/{project_id}/{promotion_id}"


def observe_checkpoint_ref(
    repository: Path | str, ref_name: str
) -> dict[str, str] | None:
    commit = ref_value(repository, ref_name)
    if commit is None:
        return None
    return {
        "ref_name": ref_name,
        "commit": commit,
        "tree": tree_of(repository, commit),
    }


def create_checkpoint_ref(
    persistence: Persistence,
    *,
    run_id: str,
    repository: Path | str,
    ref_name: str,
    commit: str,
) -> dict[str, str]:
    """Journal intent, create the checkpoint ref, and observe it."""

    if ref_value(repository, ref_name) is not None:
        raise BlockedError(
            f"checkpoint ref already exists: {ref_name}",
            code="HOLD_CHECKPOINT_REF_EXISTS",
            stage="promotion",
            next_action="reconcile the existing ref before creating another",
        )
    resolved = resolve_commit(repository, commit)
    operation = persistence.journal.intend(
        run_id,
        "promotion",
        ref_name,
        "checkpoint_ref",
        intent={"ref_name": ref_name, "commit": resolved},
        preconditions={"ref_absent": True},
        expected_old=None,
        expected_new={"ref_name": ref_name, "commit": resolved},
    )
    persistence.journal.start(operation.operation_id)
    absent_object = "0" * len(resolved)
    run_git(repository, ["update-ref", ref_name, resolved, absent_object])
    observed = observe_checkpoint_ref(repository, ref_name)
    if observed is None or observed["commit"] != resolved:
        raise BlockedError(
            "checkpoint ref creation did not produce the expected commit",
            code="HOLD_CHECKPOINT_REF_MISMATCH",
            stage="promotion",
        )
    persistence.journal.complete(
        operation.operation_id,
        observed=observed,
        result={"status": "created", **observed},
    )
    return observed
