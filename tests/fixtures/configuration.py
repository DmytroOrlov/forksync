"""Trusted configuration fixtures for S00 tests."""

from __future__ import annotations

from dataclasses import dataclass

from forksync.config import (
    GlobalConfig,
    parse_global_config,
    prepare_global_snapshot,
    prepare_project_snapshot,
    prepare_run_snapshot,
)
from forksync.state.persistence import Persistence
from forksync.state.repositories import (
    ConfigSnapshotRecord,
    ProjectRecord,
    RunRecord,
)


def valid_payload() -> dict:
    return {
        "security": {
            "require_bundled_ca": True,
            "allow_system_config_hashes": [],
            "require_read_only_review": True,
            "require_controller_git": True,
            "runtime_home": "state/runtime/home",
        },
        "limits": {
            "max_wall_seconds": 86400,
            "max_model_calls": 1000,
            "max_retries": 3,
            "max_cost_usd": 50,
        },
        "runtime": {
            "profiles": {
                "terra-low": {
                    "executable": "/independent/path/opencode",
                    "expected_version": "0.0.0-dev-202612021305",
                    "expected_sha256": "d" * 64,
                    "dependency_closure": "state/runtime/terra-low/closure.json",
                    "model": "provider/model#variant",
                    "agent": "implement",
                    "focus": "enabled",
                    "config_dir": "state/runtime/terra-low/config",
                    "role_agents": {
                        "planning": "plan",
                        "implementation": "implement",
                        "review": "review",
                    },
                    "command_allowlist": ["speckit.plan", "speckit.tasks"],
                }
            }
        },
        "calibration": {
            "strategy": "bounded-hold-grow-reduce",
            "min_samples": 3,
            "allow_transfer": True,
            "transfer_requires_compatible_profile": True,
        },
    }


@dataclass(frozen=True)
class TrustedProjectFixture:
    project: ProjectRecord
    global_snapshot: ConfigSnapshotRecord
    project_snapshot: ConfigSnapshotRecord
    run_snapshot: ConfigSnapshotRecord
    run: RunRecord

    @property
    def project_id(self) -> str:
        return self.project.project_id

    @property
    def run_id(self) -> str:
        return self.run.run_id


def _next_global_version(persistence: Persistence) -> int:
    with persistence.read_connection() as connection:
        row = connection.execute(
            "SELECT MAX(version) FROM config_snapshot WHERE scope = 'global'"
        ).fetchone()
    return int(row[0] or 0) + 1


def global_config_from_snapshot(
    persistence: Persistence, config_id: str
) -> GlobalConfig:
    document = persistence.repositories.get_snapshot_document(config_id)
    return parse_global_config(document["settings"])


def make_global_snapshot(
    persistence: Persistence,
    *,
    payload: dict | None = None,
    version: int | None = None,
) -> ConfigSnapshotRecord:
    prepared = prepare_global_snapshot(
        payload or valid_payload(),
        version=version or _next_global_version(persistence),
    )
    return persistence.repositories.create_config_snapshot(prepared)


def make_project_snapshot(
    persistence: Persistence,
    project_id: str,
    *,
    global_snapshot: ConfigSnapshotRecord,
    version: int = 1,
    overrides: dict | None = None,
) -> ConfigSnapshotRecord:
    global_config = global_config_from_snapshot(
        persistence, global_snapshot.config_id
    )
    prepared = prepare_project_snapshot(
        overrides or {},
        project_id=project_id,
        version=version,
        global_config=global_config,
        parents={"global_config_id": global_snapshot.config_id},
    )
    return persistence.repositories.create_config_snapshot(prepared)


def make_run_snapshot(
    persistence: Persistence,
    project_id: str,
    *,
    global_snapshot: ConfigSnapshotRecord,
    project_snapshot: ConfigSnapshotRecord,
    version: int = 1,
    overrides: dict | None = None,
) -> ConfigSnapshotRecord:
    global_config = global_config_from_snapshot(
        persistence, global_snapshot.config_id
    )
    project_document = persistence.repositories.get_snapshot_document(
        project_snapshot.config_id
    )
    prepared = prepare_run_snapshot(
        overrides or {},
        project_id=project_id,
        version=version,
        global_config=global_config,
        project_payload=project_document["settings"],
        parents={
            "global_config_id": global_snapshot.config_id,
            "project_config_id": project_snapshot.config_id,
        },
    )
    return persistence.repositories.create_config_snapshot(prepared)


def create_project_run(
    persistence: Persistence,
    human_id: str = "fixture-project",
    *,
    project_overrides: dict | None = None,
    run_overrides: dict | None = None,
) -> TrustedProjectFixture:
    project = persistence.repositories.create_project(human_id)
    global_snapshot = make_global_snapshot(persistence)
    project_snapshot = make_project_snapshot(
        persistence,
        project.project_id,
        global_snapshot=global_snapshot,
        overrides=project_overrides,
    )
    persistence.repositories.activate_config(
        project.project_id, project_snapshot.config_id
    )
    run_snapshot = make_run_snapshot(
        persistence,
        project.project_id,
        global_snapshot=global_snapshot,
        project_snapshot=project_snapshot,
        overrides=run_overrides,
    )
    run = persistence.repositories.create_run(
        project.project_id, "main", run_snapshot.config_id
    )
    return TrustedProjectFixture(
        project=project,
        global_snapshot=global_snapshot,
        project_snapshot=project_snapshot,
        run_snapshot=run_snapshot,
        run=run,
    )
