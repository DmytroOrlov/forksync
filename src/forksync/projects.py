"""Project registration, repository identity, target pinning, and lease binding."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .errors import BlockedError, InvalidInputError, SecurityFailure
from .gitops.checkpoint import observe_checkpoint_ref
from .gitops.topology import GitRepositoryObservation, observation_of, resolve_commit
from .ids import content_sha256, validate_id
from .runtime.launch import observe_process
from .state.locks import LeaseRecord
from .state.persistence import Persistence
from .state.repositories import ProjectPathRecord, RepositoryIdentityRecord


@dataclass(frozen=True)
class RegisteredRepository:
    project_id: str
    identity: RepositoryIdentityRecord
    project_path: ProjectPathRecord
    observation: GitRepositoryObservation

    @property
    def fingerprint(self) -> str:
        return content_sha256(self.identity.fingerprint_json.encode("utf-8"))


def canonical_path(path: Path | str) -> str:
    supplied = Path(path).expanduser()
    try:
        return os.path.realpath(supplied)
    except OSError as exc:
        raise InvalidInputError(
            f"repository path cannot be resolved: {supplied}",
            code="PROJECT_PATH",
            stage="project",
        ) from exc


def register_repository(
    persistence: Persistence,
    project_id: str,
    path: Path | str,
    *,
    is_primary: bool = True,
    integration_branch: str | None = None,
) -> RegisteredRepository:
    """Register one verified repository identity and its checkout path."""

    validate_id(project_id, "prj")
    observation = observation_of(path)
    canonical = canonical_path(observation.root)
    approved_branch = integration_branch or observation.branch
    if not approved_branch or approved_branch != observation.branch:
        raise InvalidInputError(
            "registration requires checkout of the operator-approved branch",
            code="PROJECT_BRANCH_REQUIRED",
            stage="project",
        )
    identity = persistence.repositories.create_repository_identity(
        project_id,
        root_commit=observation.root_commits[0],
        remote_fingerprint=observation.remote_fingerprint,
        object_format=observation.object_format,
        fingerprint_json=observation.fingerprint_json,
        first_seen_path=canonical,
        current_path=canonical,
    )
    project_path = persistence.repositories.record_project_path(
        project_id,
        path=str(Path(path).expanduser()),
        canonical_path=canonical,
        is_primary=is_primary,
        integration_branch=approved_branch,
    )
    return RegisteredRepository(
        project_id=project_id,
        identity=identity,
        project_path=project_path,
        observation=observation,
    )


def verify_repository(
    persistence: Persistence,
    project_id: str,
    path: Path | str,
) -> RegisteredRepository:
    """Resolve an alias-safe checkout and reject a different repository."""

    validate_id(project_id, "prj")
    canonical = canonical_path(path)
    project_path = next(
        (
            item
            for item in persistence.repositories.list_project_paths(project_id)
            if item.canonical_path == canonical
        ),
        None,
    )
    if project_path is None or project_path.status != "active":
        raise SecurityFailure(
            "checkout is not registered for this project",
            code="PROJECT_PATH_UNKNOWN",
            stage="project",
        )
    identity = persistence.repositories.get_repository_identity(project_id)
    observation = observation_of(canonical)
    if (
        observation.fingerprint_json != identity.fingerprint_json
        or observation.root_commits[0] != identity.root_commit
    ):
        raise SecurityFailure(
            "checkout does not match the registered repository identity",
            code="PROJECT_REPOSITORY_MISMATCH",
            stage="project",
        )
    return RegisteredRepository(
        project_id=project_id,
        identity=identity,
        project_path=project_path,
        observation=observation,
    )


def pin_target(
    persistence: Persistence,
    run_id: str,
    repository: Path | str,
    target: str,
) -> str:
    """Resolve and durably pin the immutable target commit."""

    validate_id(run_id, "run")
    run = persistence.repositories.get_run(run_id)
    registration = verify_repository(persistence, run.project_id, repository)
    target_commit = resolve_commit(registration.observation.root, target)
    run = persistence.repositories.set_target_pin(run_id, target_commit)
    if run.target_pin != target_commit:
        raise InvalidInputError(
            "target pin does not match the resolved commit",
            code="RUN_TARGET_PIN",
            stage="project",
        )
    return target_commit


def acquire_repository_lease(
    persistence: Persistence,
    project_id: str,
    run_id: str,
    path: Path | str,
    *,
    owner_pid: int,
    owner_start: str,
    ttl_ms: int | None = None,
) -> LeaseRecord:
    kwargs = {}
    if ttl_ms is not None:
        kwargs["ttl_ms"] = ttl_ms
    return persistence.leases.acquire(
        path,
        project_id,
        run_id=run_id,
        owner_pid=owner_pid,
        owner_start=owner_start,
        **kwargs,
    )


def require_owned_lease(
    persistence: Persistence,
    lease_id: str,
    *,
    project_id: str,
    run_id: str,
    path: Path | str,
) -> LeaseRecord:
    lease = persistence.leases.get(lease_id)
    if lease.status != "active":
        raise BlockedError(
            f"repository lease is not active: {lease.status}",
            code="HOLD_GIT_LEASE_REQUIRED",
            stage="project",
        )
    if lease.project_id != project_id or lease.run_id != run_id:
        raise SecurityFailure(
            "repository lease belongs to a different project or run",
            code="LEASE_OWNER_MISMATCH",
            stage="project",
        )
    if persistence.leases.get_for_resource(path) != lease:
        raise SecurityFailure(
            "repository lease does not cover this checkout alias",
            code="LEASE_RESOURCE_MISMATCH",
            stage="project",
        )
    controller = observe_process(os.getpid())
    if (lease.owner_pid, lease.owner_start) != (
        controller.pid, controller.process_start
    ):
        raise SecurityFailure(
            "repository lease is held by another controller process",
            code="LEASE_PROCESS_MISMATCH",
            stage="project",
        )
    return lease


def require_integration_branch(registration: RegisteredRepository, branch: str) -> None:
    if registration.project_path.integration_branch != branch:
        raise SecurityFailure(
            "integration branch is not authorized for this checkout",
            code="PROJECT_BRANCH_UNAUTHORIZED",
            stage="project",
        )


def require_checkout_authority(persistence, run_id, repository, branch, *, lease_id=None):
    run = persistence.repositories.get_run(run_id)
    registration = verify_repository(persistence, run.project_id, repository)
    require_integration_branch(registration, branch)
    root = registration.observation.root
    lease = persistence.leases.get_for_resource(root)
    if lease is None or (lease_id is not None and lease.lease_id != lease_id):
        raise BlockedError(
            "checkout requires the run's active lease",
            code="HOLD_GIT_LEASE_REQUIRED",
            stage="project",
        )
    require_owned_lease(
        persistence, lease.lease_id, project_id=run.project_id, run_id=run_id, path=root
    )
    return run, registration, lease


def require_accepted_base(
    persistence, run, checkpoint_id, repository, *, bound=True, promotion_candidate_id=None,
):
    base = persistence.repositories.get_checkpoint(checkpoint_id)
    with persistence.read_connection() as connection:
        accepted = connection.execute(
            "SELECT 1 FROM checkpoint_promotion WHERE checkpoint_id = ? "
            "AND state = 'accepted'",
            (checkpoint_id,),
        ).fetchone()
        successor = connection.execute(
            "SELECT 1 FROM checkpoint c JOIN checkpoint_promotion p "
            "ON p.checkpoint_id = c.checkpoint_id "
            "WHERE c.parent_checkpoint_id = ? AND p.state IN ('committed','accepted') "
            "AND p.candidate_id != COALESCE(?, '') LIMIT 1",
            (checkpoint_id, promotion_candidate_id),
        ).fetchone()
    same_run = base.run_id == run.run_id
    fixture = base.ref_name.startswith("refs/forksync/fixture-checkpoints/")
    if (
        base.project_id != run.project_id
        or accepted is None
        or (successor is not None and not fixture)
        or (fixture and not same_run)
        or (bound and not same_run and run.start_checkpoint_id != checkpoint_id)
        or observe_checkpoint_ref(repository, base.ref_name) != {
            "ref_name": base.ref_name, "commit": base.fork_sha, "tree": base.tree_sha,
        }
    ):
        raise SecurityFailure(
            "checkpoint is outside the authorized accepted base for this run",
            code="GIT_BASE_CHECKPOINT_MISMATCH",
            stage="git",
        )
    return base


def bind_run_start(persistence, run_id, repository, branch, checkpoint_id):
    run, registration, _lease = require_checkout_authority(
        persistence, run_id, repository, branch
    )
    observation = registration.observation
    base = require_accepted_base(
        persistence, run, checkpoint_id, observation.root, bound=False
    )
    if (observation.head, observation.tree, observation.branch) != (
        base.fork_sha, base.tree_sha, branch
    ) or not observation.clean or observation.in_progress is not None:
        raise BlockedError(
            "checkout must be clean at the selected starting checkpoint",
            code="HOLD_START_CHECKPOINT_CHANGED",
            stage="project",
        )
    return persistence.repositories.bind_start_checkpoint(run_id, checkpoint_id)
