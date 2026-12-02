"""Minimal durable repositories and guarded dispatch-attempt transitions."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any

from ..config import PreparedSnapshot
from ..errors import BlockedError, InvalidInputError, SecurityFailure
from ..ids import (
    content_sha256,
    new_id,
    new_opaque_id,
    validate_id,
    validate_opaque_identity,
    validate_sha256,
)
from .artifacts import ArtifactStore
from .db import Database, now_ms
from .journal import canonical_json

DISPATCH_PHASES = frozenset(
    {
        "prepared",
        "potentially_sent",
        "terminal_observed",
        "ambiguous",
        "reconciled",
        "failed",
    }
)
DISPATCH_OUTCOMES = frozenset(
    {"not_sent", "admitted", "completed", "failed", "unknown"}
)
DISPATCH_KINDS = frozenset(
    {"planning", "implementation", "review", "validation_feedback", "command"}
)
ROLES = frozenset({"planning", "implementation", "review"})
UNRESOLVED_SESSION_STATES = frozenset({"intended", "started", "ambiguous"})


@dataclass(frozen=True)
class ProjectRecord:
    project_id: str
    human_id: str
    active_config_id: str | None
    status: str
    created_at: int
    updated_at: int


@dataclass(frozen=True)
class ConfigSnapshotRecord:
    config_id: str
    scope: str
    project_id: str | None
    version: int
    content_hash: str
    artifact_id: str
    redacted_json: str
    created_at: int


@dataclass(frozen=True)
class RunRecord:
    run_id: str
    project_id: str
    target_requested: str
    target_pin: str | None
    status: str
    phase: str
    budget_snapshot_json: str
    config_id: str
    created_at: int
    ended_at: int | None
    escalation_reason: str | None


@dataclass(frozen=True)
class RuntimeInstallationRecord:
    runtime_id: str
    installation_path: str
    realpath: str
    sha256: str
    version: str
    status: str
    registered_at: int


@dataclass(frozen=True)
class ExecutionProfileRecord:
    execution_profile_id: str
    runtime_id: str
    provider: str
    model: str
    variant: str | None
    agent: str
    focus: str
    status: str


@dataclass(frozen=True)
class AgentSessionRecord:
    session_id: str
    run_id: str
    execution_profile_id: str
    runtime_id: str
    role: str
    status: str
    requested_provider: str | None
    requested_model: str | None
    requested_variant: str | None
    requested_agent: str | None
    actual_provider: str | None
    actual_model: str | None
    actual_variant: str | None
    actual_agent: str | None
    started_at: int | None
    ended_at: int | None


@dataclass(frozen=True)
class DispatchAttemptRecord:
    attempt_id: str
    run_id: str
    assignment_id: str | None
    assignment_version: int | None
    session_id: str
    session_creation_operation_id: str | None
    role: str
    execution_profile_id: str
    kind: str
    request_hash: str
    requested_identity_json: str
    prior_session_state_json: str
    admission_identity_json: str
    phase: str
    execution_outcome: str
    prepared_at: int
    boundary_crossed_at: int | None
    observed_at: int | None
    http_status: int | None
    result_json: str | None


def _json(value: Any) -> str:
    return canonical_json(value)


def _project(row: sqlite3.Row) -> ProjectRecord:
    return ProjectRecord(
        project_id=str(row["project_id"]),
        human_id=str(row["human_id"]),
        active_config_id=(
            None if row["active_config_id"] is None else str(row["active_config_id"])
        ),
        status=str(row["status"]),
        created_at=int(row["created_at"]),
        updated_at=int(row["updated_at"]),
    )


def _snapshot(row: sqlite3.Row) -> ConfigSnapshotRecord:
    return ConfigSnapshotRecord(
        config_id=str(row["config_id"]),
        scope=str(row["scope"]),
        project_id=None if row["project_id"] is None else str(row["project_id"]),
        version=int(row["version"]),
        content_hash=str(row["content_hash"]),
        artifact_id=str(row["artifact_id"]),
        redacted_json=str(row["redacted_json"]),
        created_at=int(row["created_at"]),
    )


def _run(row: sqlite3.Row) -> RunRecord:
    return RunRecord(
        run_id=str(row["run_id"]),
        project_id=str(row["project_id"]),
        target_requested=str(row["target_requested"]),
        target_pin=None if row["target_pin"] is None else str(row["target_pin"]),
        status=str(row["status"]),
        phase=str(row["phase"]),
        budget_snapshot_json=str(row["budget_snapshot_json"]),
        config_id=str(row["config_id"]),
        created_at=int(row["created_at"]),
        ended_at=None if row["ended_at"] is None else int(row["ended_at"]),
        escalation_reason=(
            None if row["escalation_reason"] is None else str(row["escalation_reason"])
        ),
    )


def _runtime(row: sqlite3.Row) -> RuntimeInstallationRecord:
    return RuntimeInstallationRecord(
        runtime_id=str(row["runtime_id"]),
        installation_path=str(row["installation_path"]),
        realpath=str(row["realpath"]),
        sha256=str(row["sha256"]),
        version=str(row["version"]),
        status=str(row["status"]),
        registered_at=int(row["registered_at"]),
    )


def _profile(row: sqlite3.Row) -> ExecutionProfileRecord:
    return ExecutionProfileRecord(
        execution_profile_id=str(row["execution_profile_id"]),
        runtime_id=str(row["runtime_id"]),
        provider=str(row["provider"]),
        model=str(row["model"]),
        variant=None if row["variant"] is None else str(row["variant"]),
        agent=str(row["agent"]),
        focus=str(row["focus"]),
        status=str(row["status"]),
    )


def _session(row: sqlite3.Row) -> AgentSessionRecord:
    return AgentSessionRecord(
        session_id=str(row["session_id"]),
        run_id=str(row["run_id"]),
        execution_profile_id=str(row["execution_profile_id"]),
        runtime_id=str(row["runtime_id"]),
        role=str(row["role"]),
        status=str(row["status"]),
        requested_provider=(
            None if row["requested_provider"] is None else str(row["requested_provider"])
        ),
        requested_model=(
            None if row["requested_model"] is None else str(row["requested_model"])
        ),
        requested_variant=(
            None if row["requested_variant"] is None else str(row["requested_variant"])
        ),
        requested_agent=(
            None if row["requested_agent"] is None else str(row["requested_agent"])
        ),
        actual_provider=(
            None if row["actual_provider"] is None else str(row["actual_provider"])
        ),
        actual_model=(
            None if row["actual_model"] is None else str(row["actual_model"])
        ),
        actual_variant=(
            None if row["actual_variant"] is None else str(row["actual_variant"])
        ),
        actual_agent=(
            None if row["actual_agent"] is None else str(row["actual_agent"])
        ),
        started_at=None if row["started_at"] is None else int(row["started_at"]),
        ended_at=None if row["ended_at"] is None else int(row["ended_at"]),
    )


def _attempt(row: sqlite3.Row) -> DispatchAttemptRecord:
    return DispatchAttemptRecord(
        attempt_id=str(row["attempt_id"]),
        run_id=str(row["run_id"]),
        assignment_id=(
            None if row["assignment_id"] is None else str(row["assignment_id"])
        ),
        assignment_version=(
            None if row["assignment_version"] is None else int(row["assignment_version"])
        ),
        session_id=str(row["session_id"]),
        session_creation_operation_id=(
            None
            if row["session_creation_operation_id"] is None
            else str(row["session_creation_operation_id"])
        ),
        role=str(row["role"]),
        execution_profile_id=str(row["execution_profile_id"]),
        kind=str(row["kind"]),
        request_hash=str(row["request_hash"]),
        requested_identity_json=str(row["requested_identity_json"]),
        prior_session_state_json=str(row["prior_session_state_json"]),
        admission_identity_json=str(row["admission_identity_json"]),
        phase=str(row["phase"]),
        execution_outcome=str(row["execution_outcome"]),
        prepared_at=int(row["prepared_at"]),
        boundary_crossed_at=(
            None if row["boundary_crossed_at"] is None else int(row["boundary_crossed_at"])
        ),
        observed_at=(
            None if row["observed_at"] is None else int(row["observed_at"])
        ),
        http_status=(
            None if row["http_status"] is None else int(row["http_status"])
        ),
        result_json=(
            None if row["result_json"] is None else str(row["result_json"])
        ),
    )


def _contains_identity(payload: Any, identity: str) -> bool:
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key in {"session_id", "actual_session_id"} and value == identity:
                return True
            if _contains_identity(value, identity):
                return True
    elif isinstance(payload, list):
        return any(_contains_identity(value, identity) for value in payload)
    return False


class Repositories:
    """Small concrete repository owner for foundation entities."""

    def __init__(self, database: Database, artifacts: ArtifactStore) -> None:
        self.database = database
        self.artifacts = artifacts

    # Projects and configuration snapshots ---------------------------------

    def create_project(
        self,
        human_id: str,
        *,
        project_id: str | None = None,
        status: str = "active",
        connection: sqlite3.Connection | None = None,
    ) -> ProjectRecord:
        if not isinstance(human_id, str) or not human_id.strip():
            raise InvalidInputError(
                "project human identity must be non-empty",
                code="PROJECT_HUMAN_ID",
                stage="repository",
            )
        identifier = new_id("prj") if project_id is None else validate_id(project_id, "prj")
        if not isinstance(status, str) or not status.strip():
            raise InvalidInputError(
                "project status must be non-empty",
                code="PROJECT_STATUS",
                stage="repository",
            )
        timestamp = now_ms()

        def execute(connection_: sqlite3.Connection) -> ProjectRecord:
            try:
                connection_.execute(
                    "INSERT INTO project(project_id, human_id, active_config_id, "
                    "status, created_at, updated_at) VALUES (?,?,?,?,?,?)",
                    (identifier, human_id, None, status, timestamp, timestamp),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    f"project human identity already exists: {human_id}",
                    code="PROJECT_HUMAN_ID_DUPLICATE",
                    stage="repository",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM project WHERE project_id = ?", (identifier,)
            ).fetchone()
            return _project(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_project(self, project_id: str) -> ProjectRecord:
        validate_id(project_id, "prj")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM project WHERE project_id = ?", (project_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"project does not exist: {project_id}",
                code="PROJECT_UNKNOWN",
                stage="repository",
            )
        return _project(row)

    def create_config_snapshot(
        self,
        prepared: PreparedSnapshot,
        *,
        media_type: str = "application/json",
        connection: sqlite3.Connection | None = None,
    ) -> ConfigSnapshotRecord:
        encoded = prepared.redacted_json.encode("utf-8")
        if content_sha256(encoded) != prepared.content_hash:
            raise InvalidInputError(
                "configuration snapshot hash does not match its canonical content",
                code="CONFIG_HASH_MISMATCH",
                stage="repository",
            )
        if prepared.scope not in {"global", "project", "run"}:
            raise InvalidInputError(
                f"unsupported configuration scope: {prepared.scope}",
                code="CONFIG_SCOPE",
                stage="repository",
            )
        if prepared.scope == "global" and prepared.project_id is not None:
            raise InvalidInputError(
                "global configuration snapshot cannot reference a project",
                code="CONFIG_SCOPE",
                stage="repository",
            )
        if prepared.scope != "global" and prepared.project_id is None:
            raise InvalidInputError(
                "project/run configuration snapshot requires project identity",
                code="CONFIG_SCOPE",
                stage="repository",
            )

        def execute(connection_: sqlite3.Connection) -> ConfigSnapshotRecord:
            artifact = self.artifacts.put_bytes(
                encoded, media_type, connection=connection_
            )
            config_id = new_opaque_id()
            timestamp = now_ms()
            try:
                connection_.execute(
                    "INSERT INTO config_snapshot(config_id, scope, project_id, "
                    "version, content_hash, artifact_id, redacted_json, created_at) "
                    "VALUES (?,?,?,?,?,?,?,?)",
                    (
                        config_id,
                        prepared.scope,
                        prepared.project_id,
                        prepared.version,
                        prepared.content_hash,
                        artifact.artifact_id,
                        prepared.redacted_json,
                        timestamp,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "configuration snapshot version already exists or its project is unknown",
                    code="CONFIG_VERSION_CONFLICT",
                    stage="repository",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM config_snapshot WHERE config_id = ?", (config_id,)
            ).fetchone()
            return _snapshot(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_config_snapshot(self, config_id: str) -> ConfigSnapshotRecord:
        validate_opaque_identity(config_id, label="config identity")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM config_snapshot WHERE config_id = ?", (config_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"configuration snapshot does not exist: {config_id}",
                code="CONFIG_UNKNOWN",
                stage="repository",
            )
        return _snapshot(row)

    def activate_config(self, project_id: str, config_id: str) -> ProjectRecord:
        validate_id(project_id, "prj")
        validate_opaque_identity(config_id, label="config identity")
        with self.database.transaction() as connection:
            project_row = connection.execute(
                "SELECT * FROM project WHERE project_id = ?", (project_id,)
            ).fetchone()
            if project_row is None:
                raise InvalidInputError(
                    f"project does not exist: {project_id}",
                    code="PROJECT_UNKNOWN",
                    stage="repository",
                )
            snapshot_row = connection.execute(
                "SELECT * FROM config_snapshot WHERE config_id = ?", (config_id,)
            ).fetchone()
            if snapshot_row is None:
                raise InvalidInputError(
                    f"configuration snapshot does not exist: {config_id}",
                    code="CONFIG_UNKNOWN",
                    stage="repository",
                )
            snapshot = _snapshot(snapshot_row)
            if snapshot.scope != "project":
                raise InvalidInputError(
                    "only project-scoped configuration can be activated",
                    code="CONFIG_ACTIVATION_SCOPE",
                    stage="repository",
                )
            if snapshot.project_id != project_id:
                raise SecurityFailure(
                    "configuration snapshot belongs to a different project",
                    code="CONFIG_CROSS_PROJECT_ACTIVATION",
                    stage="repository",
                )
            connection.execute(
                "UPDATE project SET active_config_id = ?, updated_at = ? "
                "WHERE project_id = ?",
                (config_id, now_ms(), project_id),
            )
            refreshed = connection.execute(
                "SELECT * FROM project WHERE project_id = ?", (project_id,)
            ).fetchone()
            return _project(refreshed)

    # Runs -----------------------------------------------------------------

    def create_run(
        self,
        project_id: str,
        target_requested: str,
        config_id: str,
        *,
        run_id: str | None = None,
        target_pin: str | None = None,
        status: str = "pending",
        phase: str = "initialized",
        budget_snapshot: dict[str, Any] | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> RunRecord:
        validate_id(project_id, "prj")
        validate_opaque_identity(config_id, label="config identity")
        if not isinstance(target_requested, str) or not target_requested.strip():
            raise InvalidInputError(
                "run target_requested must be non-empty",
                code="RUN_TARGET",
                stage="repository",
            )
        if target_pin is not None and (
            not isinstance(target_pin, str) or not target_pin.strip()
        ):
            raise InvalidInputError(
                "run target_pin must be a non-empty string when recorded",
                code="RUN_TARGET_PIN",
                stage="repository",
            )
        identifier = new_id("run") if run_id is None else validate_id(run_id, "run")

        def execute(connection_: sqlite3.Connection) -> RunRecord:
            config_row = connection_.execute(
                "SELECT * FROM config_snapshot WHERE config_id = ?", (config_id,)
            ).fetchone()
            if config_row is None:
                raise InvalidInputError(
                    f"configuration snapshot does not exist: {config_id}",
                    code="CONFIG_UNKNOWN",
                    stage="repository",
                )
            snapshot = _snapshot(config_row)
            if snapshot.scope not in {"project", "run"} or snapshot.project_id != project_id:
                raise InvalidInputError(
                    "run configuration does not belong to the project",
                    code="RUN_CONFIG_SCOPE",
                    stage="repository",
                )
            timestamp = now_ms()
            try:
                connection_.execute(
                    "INSERT INTO run(run_id, project_id, target_requested, target_pin, "
                    "status, phase, budget_snapshot_json, config_id, created_at, "
                    "ended_at, escalation_reason) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        project_id,
                        target_requested,
                        target_pin,
                        status,
                        phase,
                        _json(budget_snapshot or {}),
                        config_id,
                        timestamp,
                        None,
                        None,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "run could not be persisted",
                    code="RUN_INSERT_FAILED",
                    stage="repository",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM run WHERE run_id = ?", (identifier,)
            ).fetchone()
            return _run(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_run(self, run_id: str) -> RunRecord:
        validate_id(run_id, "run")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM run WHERE run_id = ?", (run_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"run does not exist: {run_id}",
                code="RUN_UNKNOWN",
                stage="repository",
            )
        return _run(row)

    def set_target_pin(self, run_id: str, target_pin: str) -> RunRecord:
        validate_id(run_id, "run")
        if not isinstance(target_pin, str) or not target_pin.strip():
            raise InvalidInputError(
                "run target_pin must be non-empty",
                code="RUN_TARGET_PIN",
                stage="repository",
            )
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT * FROM run WHERE run_id = ?", (run_id,)
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"run does not exist: {run_id}",
                    code="RUN_UNKNOWN",
                    stage="repository",
                )
            current = _run(row)
            if current.target_pin is not None:
                if current.target_pin == target_pin:
                    return current
                raise InvalidInputError(
                    "target_pin is immutable once recorded",
                    code="RUN_TARGET_PIN_IMMUTABLE",
                    stage="repository",
                )
            try:
                connection.execute(
                    "UPDATE run SET target_pin = ? WHERE run_id = ? AND target_pin IS NULL",
                    (target_pin, run_id),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "target_pin is immutable once recorded",
                    code="RUN_TARGET_PIN_IMMUTABLE",
                    stage="repository",
                ) from exc
            refreshed = connection.execute(
                "SELECT * FROM run WHERE run_id = ?", (run_id,)
            ).fetchone()
            return _run(refreshed)

    # Runtime, profile, and session identity --------------------------------

    def create_runtime_installation(
        self,
        *,
        installation_path: str,
        realpath: str,
        sha256: str,
        version: str,
        status: str = "active",
        runtime_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> RuntimeInstallationRecord:
        validate_sha256(sha256)
        identifier = (
            new_opaque_id()
            if runtime_id is None
            else validate_opaque_identity(runtime_id, label="runtime identity")
        )
        for value, label in (
            (installation_path, "runtime installation path"),
            (realpath, "runtime realpath"),
            (version, "runtime version"),
            (status, "runtime status"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="RUNTIME_IDENTITY",
                    stage="repository",
                )
        timestamp = now_ms()

        def execute(connection_: sqlite3.Connection) -> RuntimeInstallationRecord:
            try:
                connection_.execute(
                    "INSERT INTO runtime_installation(runtime_id, installation_path, "
                    "realpath, sha256, version, status, registered_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (
                        identifier,
                        installation_path,
                        realpath,
                        sha256,
                        version,
                        status,
                        timestamp,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "runtime installation identity already exists",
                    code="RUNTIME_DUPLICATE",
                    stage="repository",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM runtime_installation WHERE runtime_id = ?", (identifier,)
            ).fetchone()
            return _runtime(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_runtime_installation(self, runtime_id: str) -> RuntimeInstallationRecord:
        validate_opaque_identity(runtime_id, label="runtime identity")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM runtime_installation WHERE runtime_id = ?", (runtime_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"runtime installation does not exist: {runtime_id}",
                code="RUNTIME_UNKNOWN",
                stage="repository",
            )
        return _runtime(row)

    def create_execution_profile(
        self,
        runtime_id: str,
        *,
        provider: str,
        model: str,
        agent: str,
        focus: str,
        variant: str | None = None,
        status: str = "active",
        execution_profile_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> ExecutionProfileRecord:
        validate_opaque_identity(runtime_id, label="runtime identity")
        identifier = (
            new_opaque_id()
            if execution_profile_id is None
            else validate_opaque_identity(
                execution_profile_id, label="execution profile identity"
            )
        )
        for value, label in (
            (provider, "execution profile provider"),
            (model, "execution profile model"),
            (agent, "execution profile agent"),
            (focus, "execution profile focus"),
            (status, "execution profile status"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="PROFILE_IDENTITY",
                    stage="repository",
                )

        def execute(connection_: sqlite3.Connection) -> ExecutionProfileRecord:
            try:
                connection_.execute(
                    "INSERT INTO execution_profile(execution_profile_id, runtime_id, "
                    "provider, model, variant, agent, focus, status) "
                    "VALUES (?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        runtime_id,
                        provider,
                        model,
                        variant,
                        agent,
                        focus,
                        status,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "execution profile could not be persisted or its runtime is unknown",
                    code="PROFILE_INSERT_FAILED",
                    stage="repository",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM execution_profile WHERE execution_profile_id = ?",
                (identifier,),
            ).fetchone()
            return _profile(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_execution_profile(self, execution_profile_id: str) -> ExecutionProfileRecord:
        validate_opaque_identity(
            execution_profile_id, label="execution profile identity"
        )
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM execution_profile WHERE execution_profile_id = ?",
                (execution_profile_id,),
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"execution profile does not exist: {execution_profile_id}",
                code="PROFILE_UNKNOWN",
                stage="repository",
            )
        return _profile(row)

    def create_agent_session(
        self,
        run_id: str,
        execution_profile_id: str,
        runtime_id: str,
        role: str,
        *,
        session_id: str,
        status: str = "active",
        requested_provider: str | None = None,
        requested_model: str | None = None,
        requested_variant: str | None = None,
        requested_agent: str | None = None,
        actual_provider: str | None = None,
        actual_model: str | None = None,
        actual_variant: str | None = None,
        actual_agent: str | None = None,
        started_at: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> AgentSessionRecord:
        validate_id(run_id, "run")
        validate_opaque_identity(execution_profile_id, label="execution profile identity")
        validate_opaque_identity(runtime_id, label="runtime identity")
        validate_opaque_identity(session_id, label="session identity")
        if role not in ROLES:
            raise InvalidInputError(
                f"unsupported session role: {role}",
                code="SESSION_ROLE",
                stage="repository",
            )
        if not isinstance(status, str) or not status.strip():
            raise InvalidInputError(
                "agent session status must be non-empty",
                code="SESSION_STATUS",
                stage="repository",
            )

        def execute(connection_: sqlite3.Connection) -> AgentSessionRecord:
            profile_row = connection_.execute(
                "SELECT * FROM execution_profile WHERE execution_profile_id = ?",
                (execution_profile_id,),
            ).fetchone()
            if profile_row is None:
                raise InvalidInputError(
                    f"execution profile does not exist: {execution_profile_id}",
                    code="PROFILE_UNKNOWN",
                    stage="repository",
                )
            profile = _profile(profile_row)
            if profile.runtime_id != runtime_id:
                raise InvalidInputError(
                    "session runtime does not match its execution profile",
                    code="SESSION_RUNTIME_MISMATCH",
                    stage="repository",
                )
            timestamp = now_ms()
            try:
                connection_.execute(
                    "INSERT INTO agent_session(session_id, run_id, "
                    "execution_profile_id, runtime_id, role, status, "
                    "requested_provider, requested_model, requested_variant, "
                    "requested_agent, actual_provider, actual_model, actual_variant, "
                    "actual_agent, started_at, ended_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        session_id,
                        run_id,
                        execution_profile_id,
                        runtime_id,
                        role,
                        status,
                        requested_provider,
                        requested_model,
                        requested_variant,
                        requested_agent,
                        actual_provider,
                        actual_model,
                        actual_variant,
                        actual_agent,
                        timestamp if started_at is None else started_at,
                        None,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "agent session identity already exists or its dependencies are unknown",
                    code="SESSION_INSERT_FAILED",
                    stage="repository",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM agent_session WHERE session_id = ?", (session_id,)
            ).fetchone()
            return _session(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_agent_session(self, session_id: str) -> AgentSessionRecord:
        validate_opaque_identity(session_id, label="session identity")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM agent_session WHERE session_id = ?", (session_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"agent session does not exist: {session_id}",
                code="SESSION_UNKNOWN",
                stage="repository",
            )
        return _session(row)

    # Dispatch attempts ----------------------------------------------------

    def _require_session_ready(
        self,
        connection: sqlite3.Connection,
        *,
        run_id: str,
        execution_profile_id: str,
        session_id: str,
        session_creation_operation_id: str | None = None,
    ) -> str:
        session_row = connection.execute(
            "SELECT * FROM agent_session WHERE session_id = ?", (session_id,)
        ).fetchone()
        if session_row is None:
            raise InvalidInputError(
                f"agent session does not exist: {session_id}",
                code="SESSION_UNKNOWN",
                stage="dispatch",
            )
        session = _session(session_row)
        if session.run_id != run_id:
            raise InvalidInputError(
                "session belongs to a different run",
                code="SESSION_RUN_MISMATCH",
                stage="dispatch",
            )
        if session.execution_profile_id != execution_profile_id:
            raise InvalidInputError(
                "session belongs to a different execution profile",
                code="SESSION_PROFILE_MISMATCH",
                stage="dispatch",
            )
        if session.status != "active":
            raise BlockedError(
                f"session {session_id} is not active (status={session.status})",
                code="HOLD_SESSION_NOT_ACTIVE",
                stage="dispatch",
            )

        operations = connection.execute(
            "SELECT * FROM operation WHERE subject_type = 'session_create' "
            "AND run_id = ? ORDER BY created_at, rowid",
            (run_id,),
        ).fetchall()

        def matches(row: sqlite3.Row) -> bool:
            if str(row["subject_id"]) == session_id:
                return True
            for column in ("observed_json", "result_json"):
                raw = row[column]
                if raw is None:
                    continue
                try:
                    payload = json.loads(str(raw))
                except json.JSONDecodeError:
                    continue
                if _contains_identity(payload, session_id):
                    return True
            return False

        if session_creation_operation_id is not None:
            subject_operations = [
                row for row in operations if str(row["subject_id"]) == session_id
            ]
            unresolved = [
                row
                for row in subject_operations
                if str(row["state"]) in UNRESOLVED_SESSION_STATES
            ]
            if unresolved:
                raise BlockedError(
                    "session creation is ambiguous or incomplete",
                    code="HOLD_SESSION_CREATION_UNRESOLVED",
                    stage="dispatch",
                    next_action="reconcile the session creation operation",
                )
            validate_id(session_creation_operation_id, "op")
            selected = next(
                (
                    row
                    for row in operations
                    if str(row["operation_id"]) == session_creation_operation_id
                ),
                None,
            )
            if selected is None:
                raise InvalidInputError(
                    "session creation operation does not exist for this run",
                    code="SESSION_CREATION_OPERATION_UNKNOWN",
                    stage="dispatch",
                )
            if not matches(selected):
                raise InvalidInputError(
                    "session creation operation does not identify this session",
                    code="SESSION_CREATION_OPERATION_MISMATCH",
                    stage="dispatch",
                )
            state = str(selected["state"])
            if state in UNRESOLVED_SESSION_STATES:
                raise BlockedError(
                    "session creation is ambiguous or incomplete",
                    code="HOLD_SESSION_CREATION_UNRESOLVED",
                    stage="dispatch",
                    next_action="reconcile the session creation operation",
                )
            if state != "completed":
                raise BlockedError(
                    f"session creation operation is not complete (state={state})",
                    code="HOLD_SESSION_CREATION_FAILED",
                    stage="dispatch",
                )
            return str(selected["operation_id"])

        subject_operations = [row for row in operations if str(row["subject_id"]) == session_id]
        unresolved = [
            row
            for row in subject_operations
            if str(row["state"]) in UNRESOLVED_SESSION_STATES
        ]
        if unresolved:
            raise BlockedError(
                "session creation is ambiguous or incomplete",
                code="HOLD_SESSION_CREATION_UNRESOLVED",
                stage="dispatch",
                next_action="reconcile the session creation operation",
            )
        completed = [
            row
            for row in operations
            if str(row["state"]) == "completed" and matches(row)
        ]
        if not completed:
            failed = [
                row for row in subject_operations if str(row["state"]) == "failed"
            ]
            if failed:
                raise BlockedError(
                    "session creation failed and no actual session identity was reconciled",
                    code="HOLD_SESSION_CREATION_FAILED",
                    stage="dispatch",
                )
            raise BlockedError(
                "actual session identity has not been reconciled through a "
                "completed session-creation operation",
                code="HOLD_SESSION_CREATION_NOT_RECONCILED",
                stage="dispatch",
                next_action="record and complete the session creation operation",
            )
        return str(completed[-1]["operation_id"])

    def prepare_dispatch(
        self,
        run_id: str,
        execution_profile_id: str,
        session_id: str,
        *,
        role: str,
        kind: str,
        request_hash: str,
        requested_identity: dict[str, Any],
        prior_session_state: dict[str, Any],
        admission_identity: dict[str, Any],
        assignment_id: str | None = None,
        assignment_version: int | None = None,
        session_creation_operation_id: str | None = None,
        attempt_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> DispatchAttemptRecord:
        validate_id(run_id, "run")
        validate_opaque_identity(execution_profile_id, label="execution profile identity")
        validate_opaque_identity(session_id, label="session identity")
        validate_sha256(request_hash)
        if role not in ROLES:
            raise InvalidInputError(
                f"unsupported dispatch role: {role}",
                code="DISPATCH_ROLE",
                stage="dispatch",
            )
        if kind not in DISPATCH_KINDS:
            raise InvalidInputError(
                f"unsupported dispatch kind: {kind}",
                code="DISPATCH_KIND",
                stage="dispatch",
            )
        if (assignment_id is None) != (assignment_version is None):
            raise InvalidInputError(
                "assignment identity and version must be supplied together",
                code="DISPATCH_ASSIGNMENT_CORRELATION",
                stage="dispatch",
            )
        if assignment_id is not None:
            validate_opaque_identity(assignment_id, label="assignment identity")
            if (
                not isinstance(assignment_version, int)
                or isinstance(assignment_version, bool)
                or assignment_version < 1
            ):
                raise InvalidInputError(
                    "assignment version must be a positive integer",
                    code="DISPATCH_ASSIGNMENT_CORRELATION",
                    stage="dispatch",
                )
        for value, label in (
            (requested_identity, "requested identity"),
            (prior_session_state, "prior session state"),
            (admission_identity, "admission identity"),
        ):
            if not isinstance(value, dict):
                raise InvalidInputError(
                    f"{label} must be an object",
                    code="DISPATCH_IDENTITY",
                    stage="dispatch",
                )
        identifier = (
            new_id("dsp") if attempt_id is None else validate_id(attempt_id, "dsp")
        )

        def execute(connection_: sqlite3.Connection) -> DispatchAttemptRecord:
            run_row = connection_.execute(
                "SELECT run_id FROM run WHERE run_id = ?", (run_id,)
            ).fetchone()
            if run_row is None:
                raise InvalidInputError(
                    f"run does not exist: {run_id}",
                    code="RUN_UNKNOWN",
                    stage="dispatch",
                )
            profile_row = connection_.execute(
                "SELECT execution_profile_id FROM execution_profile "
                "WHERE execution_profile_id = ?",
                (execution_profile_id,),
            ).fetchone()
            if profile_row is None:
                raise InvalidInputError(
                    f"execution profile does not exist: {execution_profile_id}",
                    code="PROFILE_UNKNOWN",
                    stage="dispatch",
                )
            creation_operation_id = self._require_session_ready(
                connection_,
                run_id=run_id,
                execution_profile_id=execution_profile_id,
                session_id=session_id,
                session_creation_operation_id=session_creation_operation_id,
            )
            prepared_at = now_ms()
            try:
                connection_.execute(
                    "INSERT INTO dispatch_attempt(attempt_id, run_id, assignment_id, "
                    "assignment_version, session_id, session_creation_operation_id, "
                    "role, execution_profile_id, kind, request_hash, "
                    "requested_identity_json, prior_session_state_json, "
                    "admission_identity_json, phase, execution_outcome, prepared_at, "
                    "boundary_crossed_at, observed_at, http_status, result_json) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        run_id,
                        assignment_id,
                        assignment_version,
                        session_id,
                        creation_operation_id,
                        role,
                        execution_profile_id,
                        kind,
                        request_hash,
                        _json(requested_identity),
                        _json(prior_session_state),
                        _json(admission_identity),
                        "prepared",
                        "not_sent",
                        prepared_at,
                        None,
                        None,
                        None,
                        None,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "dispatch attempt could not be persisted",
                    code="DISPATCH_INSERT_FAILED",
                    stage="dispatch",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM dispatch_attempt WHERE attempt_id = ?", (identifier,)
            ).fetchone()
            return _attempt(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_dispatch_attempt(self, attempt_id: str) -> DispatchAttemptRecord:
        validate_id(attempt_id, "dsp")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM dispatch_attempt WHERE attempt_id = ?", (attempt_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"dispatch attempt does not exist: {attempt_id}",
                code="DISPATCH_UNKNOWN",
                stage="dispatch",
            )
        return _attempt(row)

    def list_dispatch_attempts(self, run_id: str) -> list[DispatchAttemptRecord]:
        validate_id(run_id, "run")
        with self.database.read_connection() as connection:
            rows = connection.execute(
                "SELECT * FROM dispatch_attempt WHERE run_id = ? "
                "ORDER BY prepared_at, rowid",
                (run_id,),
            ).fetchall()
        return [_attempt(row) for row in rows]

    def _transition_attempt(
        self,
        attempt_id: str,
        *,
        allowed_from: frozenset[str],
        new_phase: str,
        execution_outcome: str | None = None,
        boundary_crossed: bool = False,
        observed: bool = False,
        http_status: int | None = None,
        result: Any = None,
    ) -> DispatchAttemptRecord:
        validate_id(attempt_id, "dsp")
        if new_phase not in DISPATCH_PHASES:
            raise InvalidInputError(
                f"unsupported dispatch phase: {new_phase}",
                code="DISPATCH_PHASE",
                stage="dispatch",
            )
        if execution_outcome is not None and execution_outcome not in DISPATCH_OUTCOMES:
            raise InvalidInputError(
                f"unsupported execution outcome: {execution_outcome}",
                code="DISPATCH_OUTCOME",
                stage="dispatch",
            )
        if http_status is not None and not (100 <= http_status <= 599):
            raise InvalidInputError(
                "HTTP status must be between 100 and 599",
                code="DISPATCH_HTTP_STATUS",
                stage="dispatch",
            )
        timestamp = now_ms()
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT * FROM dispatch_attempt WHERE attempt_id = ?", (attempt_id,)
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"dispatch attempt does not exist: {attempt_id}",
                    code="DISPATCH_UNKNOWN",
                    stage="dispatch",
                )
            current = _attempt(row)
            if current.phase not in allowed_from:
                raise InvalidInputError(
                    f"dispatch attempt {attempt_id} cannot transition from "
                    f"{current.phase} to {new_phase}",
                    code="DISPATCH_INVALID_TRANSITION",
                    stage="dispatch",
                )
            updated = connection.execute(
                "UPDATE dispatch_attempt SET phase = ?, "
                "execution_outcome = COALESCE(?, execution_outcome), "
                "boundary_crossed_at = COALESCE(?, boundary_crossed_at), "
                "observed_at = COALESCE(?, observed_at), "
                "http_status = COALESCE(?, http_status), "
                "result_json = COALESCE(?, result_json) "
                "WHERE attempt_id = ? AND phase = ?",
                (
                    new_phase,
                    execution_outcome,
                    timestamp if boundary_crossed else None,
                    timestamp if observed else None,
                    http_status,
                    _json(result) if result is not None else None,
                    attempt_id,
                    current.phase,
                ),
            )
            if updated.rowcount != 1:
                raise InvalidInputError(
                    f"dispatch attempt {attempt_id} changed concurrently",
                    code="DISPATCH_INVALID_TRANSITION",
                    stage="dispatch",
                )
            refreshed = connection.execute(
                "SELECT * FROM dispatch_attempt WHERE attempt_id = ?", (attempt_id,)
            ).fetchone()
            return _attempt(refreshed)

    def mark_potentially_sent(self, attempt_id: str) -> DispatchAttemptRecord:
        return self._transition_attempt(
            attempt_id,
            allowed_from=frozenset({"prepared"}),
            new_phase="potentially_sent",
            execution_outcome="unknown",
            boundary_crossed=True,
        )

    def fail_before_boundary(
        self,
        attempt_id: str,
        *,
        result: Any = None,
    ) -> DispatchAttemptRecord:
        return self._transition_attempt(
            attempt_id,
            allowed_from=frozenset({"prepared"}),
            new_phase="failed",
            execution_outcome="not_sent",
            observed=True,
            result=result,
        )

    def mark_ambiguous(
        self,
        attempt_id: str,
        *,
        result: Any = None,
    ) -> DispatchAttemptRecord:
        return self._transition_attempt(
            attempt_id,
            allowed_from=frozenset({"potentially_sent"}),
            new_phase="ambiguous",
            execution_outcome="unknown",
            observed=True,
            result=result,
        )

    @staticmethod
    def _validate_terminal_evidence(
        record: DispatchAttemptRecord,
        evidence: dict[str, Any] | None,
    ) -> None:
        if evidence is None:
            return
        if not isinstance(evidence, dict):
            raise InvalidInputError(
                "terminal evidence must be an object",
                code="DISPATCH_EVIDENCE",
                stage="dispatch",
            )
        if "attempt_id" in evidence and evidence["attempt_id"] != record.attempt_id:
            raise InvalidInputError(
                "terminal evidence belongs to a different dispatch attempt",
                code="DISPATCH_STALE_EVIDENCE",
                stage="dispatch",
            )
        if "request_hash" in evidence and evidence["request_hash"] != record.request_hash:
            raise InvalidInputError(
                "terminal evidence belongs to a different request",
                code="DISPATCH_STALE_EVIDENCE",
                stage="dispatch",
            )
        if "prior_attempt_id" in evidence:
            try:
                prior = json.loads(record.prior_session_state_json)
            except json.JSONDecodeError as exc:
                raise InvalidInputError(
                    "prior session state is not valid JSON",
                    code="DISPATCH_PRIOR_STATE",
                    stage="dispatch",
                ) from exc
            expected_prior = (
                prior.get("last_turn_attempt_id")
                if isinstance(prior, dict)
                else None
            )
            if expected_prior is None or evidence["prior_attempt_id"] != expected_prior:
                raise InvalidInputError(
                    "terminal evidence refers to an unexpected prior turn",
                    code="DISPATCH_STALE_EVIDENCE",
                    stage="dispatch",
                )

    def observe_terminal(
        self,
        attempt_id: str,
        *,
        execution_outcome: str,
        http_status: int | None = None,
        result: Any = None,
        evidence: dict[str, Any] | None = None,
    ) -> DispatchAttemptRecord:
        if execution_outcome not in {"admitted", "completed", "failed"}:
            raise InvalidInputError(
                "terminal observation requires admitted, completed, or failed outcome",
                code="DISPATCH_OUTCOME",
                stage="dispatch",
            )
        record = self.get_dispatch_attempt(attempt_id)
        self._validate_terminal_evidence(record, evidence)
        payload: dict[str, Any] | None = None
        if result is not None or evidence is not None:
            payload = {}
            if result is not None:
                payload["result"] = result
            if evidence is not None:
                payload["evidence"] = evidence
        return self._transition_attempt(
            attempt_id,
            allowed_from=frozenset({"potentially_sent", "ambiguous"}),
            new_phase="terminal_observed",
            execution_outcome=execution_outcome,
            observed=True,
            http_status=http_status,
            result=payload,
        )

    def reconcile(
        self,
        attempt_id: str,
        *,
        result: Any = None,
    ) -> DispatchAttemptRecord:
        validate_id(attempt_id, "dsp")
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT * FROM dispatch_attempt WHERE attempt_id = ?", (attempt_id,)
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"dispatch attempt does not exist: {attempt_id}",
                    code="DISPATCH_UNKNOWN",
                    stage="dispatch",
                )
            current = _attempt(row)
            if current.phase != "terminal_observed":
                raise InvalidInputError(
                    f"dispatch attempt {attempt_id} cannot reconcile from "
                    f"{current.phase}",
                    code="DISPATCH_INVALID_TRANSITION",
                    stage="dispatch",
                )
            existing = current.result_json
            if result is not None:
                if existing is None:
                    payload: Any = result
                else:
                    try:
                        terminal = json.loads(existing)
                    except json.JSONDecodeError:
                        terminal = existing
                    payload = {"terminal_result": terminal, "reconciliation": result}
                result_json = _json(payload)
            else:
                result_json = existing
            updated = connection.execute(
                "UPDATE dispatch_attempt SET phase = 'reconciled', "
                "result_json = ?, observed_at = COALESCE(observed_at, ?) "
                "WHERE attempt_id = ? AND phase = 'terminal_observed'",
                (result_json, now_ms(), attempt_id),
            )
            if updated.rowcount != 1:
                raise InvalidInputError(
                    f"dispatch attempt {attempt_id} changed concurrently",
                    code="DISPATCH_INVALID_TRANSITION",
                    stage="dispatch",
                )
            refreshed = connection.execute(
                "SELECT * FROM dispatch_attempt WHERE attempt_id = ?", (attempt_id,)
            ).fetchone()
            return _attempt(refreshed)

    def is_replay_safe(self, attempt_id: str) -> bool:
        record = self.get_dispatch_attempt(attempt_id)
        return (
            record.phase == "prepared"
            and record.execution_outcome == "not_sent"
            and record.boundary_crossed_at is None
        )

    def require_dispatch_eligible(self, attempt_id: str) -> str:
        record = self.get_dispatch_attempt(attempt_id)
        if not self.is_replay_safe(attempt_id):
            raise BlockedError(
                "dispatch attempt is not replay-safe",
                code="HOLD_ATTEMPT_NOT_REPLAY_SAFE",
                stage="dispatch",
                next_action="reconcile the attempt through attributable evidence",
            )
        with self.database.read_connection() as connection:
            return self._require_session_ready(
                connection,
                run_id=record.run_id,
                execution_profile_id=record.execution_profile_id,
                session_id=record.session_id,
                session_creation_operation_id=record.session_creation_operation_id,
            )
