"""Project registration, repository identity, target pinning, and lease binding."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .errors import BlockedError, InvalidInputError, SecurityFailure
from .gitops.topology import GitRepositoryObservation, observation_of, resolve_commit
from .ids import content_sha256, validate_id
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
) -> RegisteredRepository:
    """Register one verified repository identity and its checkout path."""

    validate_id(project_id, "prj")
    observation = observation_of(path)
    canonical = canonical_path(observation.root)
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
    identity = persistence.repositories.get_repository_identity(project_id)
    observation = observation_of(path)
    canonical = canonical_path(observation.root)
    if (
        observation.fingerprint_json != identity.fingerprint_json
        or observation.root_commits[0] != identity.root_commit
    ):
        raise SecurityFailure(
            "checkout does not match the registered repository identity",
            code="PROJECT_REPOSITORY_MISMATCH",
            stage="project",
        )
    known = {
        item.canonical_path
        for item in persistence.repositories.list_project_paths(project_id)
    }
    if canonical not in known:
        persistence.repositories.record_project_path(
            project_id,
            path=str(Path(path).expanduser()),
            canonical_path=canonical,
            is_primary=False,
        )
    project_path = next(
        (
            item
            for item in persistence.repositories.list_project_paths(project_id)
            if item.canonical_path == canonical
        ),
        None,
    )
    if project_path is None:
        raise InvalidInputError(
            "registered project path could not be resolved",
            code="PROJECT_PATH_UNKNOWN",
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
    target_commit = resolve_commit(repository, target)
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
    return lease
