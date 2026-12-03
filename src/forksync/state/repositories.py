"""Minimal durable repositories and guarded dispatch-attempt transitions."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any, Callable

from ..config import (
    PreparedSnapshot,
    effective_run_settings,
    parse_global_config,
    validate_lower_config,
)
from ..errors import (
    BlockedError,
    IntegrityFailure,
    InvalidInputError,
    SecurityFailure,
)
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
RUNTIME_SOURCES = frozenset({"independent_install", "controller_copy"})
RUNTIME_APPROVED_STATUS = "approved"
RUNTIME_SUPERSEDED_STATUS = "superseded"
RUNTIME_LEGACY_STATUSES = frozenset({"active"})
OBSERVATION_RESULTS = frozenset({"pass", "fail", "unknown"})
COMMAND_REGISTRATION_SOURCES = frozenset(
    {"config_document", "markdown", "plugin", "built_in"}
)
COMMAND_ARGUMENT_POLICIES = frozenset(
    {"inline_plain_prompt", "safe_token", "none"}
)
UNRESOLVED_SESSION_STATES = frozenset({"intended", "started", "ambiguous"})
KIND_SESSION_ROLE = {
    "planning": "planning",
    "implementation": "implementation",
    "review": "review",
    "validation_feedback": "implementation",
}
TERMINAL_OUTCOMES = frozenset({"completed", "failed"})
TERMINAL_EVIDENCE_KEYS = (
    "attempt_id",
    "request_hash",
    "session_id",
    "terminal_observation_id",
    "outcome",
)
SNAPSHOT_SCHEMA = "1.0"
RUN_PARENT_KEYS = frozenset({"global_config_id", "project_config_id"})
PROJECT_PARENT_KEYS = frozenset({"global_config_id"})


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
    start_checkpoint_id: str | None = None


@dataclass(frozen=True)
class RuntimeInstallationRecord:
    runtime_id: str
    installation_path: str
    realpath: str
    sha256: str
    version: str
    status: str
    registered_at: int
    dependency_closure_hash: str | None
    source: str | None
    owner_uid: int | None


@dataclass(frozen=True)
class RuntimeProcessObservationRecord:
    observation_id: str
    runtime_id: str
    run_id: str | None
    pid: int
    owner_uid: int
    process_start: str
    executable_realpath: str
    bound_address: str
    tls_ca_mode: str
    observed_at: int
    result: str
    evidence_artifact_id: str | None


@dataclass(frozen=True)
class TrustObservationRecord:
    observation_id: str
    runtime_id: str
    process_observation_id: str | None
    run_id: str | None
    kind: str
    expected: str
    observed: str
    result: str
    evidence_artifact_id: str | None
    created_at: int


@dataclass(frozen=True)
class CommandManifestRecord:
    command_manifest_id: str
    runtime_id: str
    execution_profile_id: str
    name: str
    registration_source: str
    plugin_id: str | None
    source_path: str
    source_hash: str
    template_hash: str | None
    has_shell_expression: bool
    callback_authorized: bool
    configured_agent: str | None
    configured_model: str | None
    configured_variant: str | None
    allowed_roles_json: str
    argument_policy: str
    status: str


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


@dataclass(frozen=True)
class RepositoryIdentityRecord:
    repository_id: str
    project_id: str
    root_commit: str
    remote_fingerprint: str
    object_format: str
    fingerprint_json: str
    first_seen_path: str
    current_path: str
    verified_at: int


@dataclass(frozen=True)
class ProjectPathRecord:
    project_path_id: str
    project_id: str
    path: str
    canonical_path: str
    is_primary: bool
    last_verified_at: int
    status: str
    integration_branch: str | None = None


@dataclass(frozen=True)
class ContractVersionRecord:
    contract_id: str
    project_id: str
    source_path: str
    content_hash: str
    version: str
    status: str
    approved_by: str | None
    approved_at: int | None

    content_artifact_id: str | None = None


@dataclass(frozen=True)
class BatchRecord:
    batch_id: str
    run_id: str
    start_upstream: str
    end_upstream: str
    selection_reason: str
    status: str
    candidate_id: str | None
    created_at: int


@dataclass(frozen=True)
class DraftStateRecord:
    draft_id: str
    run_id: str
    batch_id: str
    kind: str
    base_checkpoint_id: str
    head_sha: str
    branch: str
    rebase_state: str
    conflict_paths_json: str
    index_state_json: str
    worktree_manifest_artifact_id: str
    status: str
    superseded_by: str | None
    created_at: int

    @property
    def conflict_paths(self) -> tuple[str, ...]:
        return tuple(json.loads(self.conflict_paths_json))


@dataclass(frozen=True)
class CandidateRecord:
    candidate_id: str
    run_id: str
    batch_id: str | None
    upstream_sha: str
    acceptance_kind: str
    base_checkpoint_id: str | None
    draft_id: str | None
    head_sha: str
    tree_sha: str
    branch: str
    status: str
    untracked_manifest_json: str
    created_at: int


@dataclass(frozen=True)
class CheckpointRecord:
    checkpoint_id: str
    project_id: str
    run_id: str
    acceptance_kind: str
    parent_checkpoint_id: str | None
    upstream_sha: str
    fork_sha: str
    tree_sha: str
    contract_id: str
    execution_profile_id: str
    validation_bundle_id: str | None
    review_bundle_id: str | None
    ref_name: str
    created_at: int


@dataclass(frozen=True)
class CheckpointPromotionRecord:
    promotion_id: str
    run_id: str
    candidate_id: str
    checkpoint_id: str | None
    state: str
    eligibility_json: str
    expected_old_ref: str | None
    new_ref: str
    intent_json: str
    observed_json: str | None
    created_at: int
    updated_at: int


def _json(value: Any) -> str:
    return canonical_json(value)


def _git_sha(value: str, label: str) -> str:
    if (
        not isinstance(value, str)
        or len(value) not in (40, 64)
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise InvalidInputError(
            f"{label} must be a full lowercase Git object identity",
            code="GIT_OBJECT_IDENTITY",
            stage="git",
        )
    return value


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
        start_checkpoint_id=(
            None
            if "start_checkpoint_id" not in row.keys()
            or row["start_checkpoint_id"] is None
            else str(row["start_checkpoint_id"])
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
        dependency_closure_hash=(
            None
            if row["dependency_closure_hash"] is None
            else str(row["dependency_closure_hash"])
        ),
        source=None if row["source"] is None else str(row["source"]),
        owner_uid=None if row["owner_uid"] is None else int(row["owner_uid"]),
    )


def _process_observation(row: sqlite3.Row) -> RuntimeProcessObservationRecord:
    return RuntimeProcessObservationRecord(
        observation_id=str(row["observation_id"]),
        runtime_id=str(row["runtime_id"]),
        run_id=None if row["run_id"] is None else str(row["run_id"]),
        pid=int(row["pid"]),
        owner_uid=int(row["owner_uid"]),
        process_start=str(row["process_start"]),
        executable_realpath=str(row["executable_realpath"]),
        bound_address=str(row["bound_address"]),
        tls_ca_mode=str(row["tls_ca_mode"]),
        observed_at=int(row["observed_at"]),
        result=str(row["result"]),
        evidence_artifact_id=(
            None
            if row["evidence_artifact_id"] is None
            else str(row["evidence_artifact_id"])
        ),
    )


def _trust_observation(row: sqlite3.Row) -> TrustObservationRecord:
    return TrustObservationRecord(
        observation_id=str(row["observation_id"]),
        runtime_id=str(row["runtime_id"]),
        process_observation_id=(
            None
            if row["process_observation_id"] is None
            else str(row["process_observation_id"])
        ),
        run_id=None if row["run_id"] is None else str(row["run_id"]),
        kind=str(row["kind"]),
        expected=str(row["expected"]),
        observed=str(row["observed"]),
        result=str(row["result"]),
        evidence_artifact_id=(
            None
            if row["evidence_artifact_id"] is None
            else str(row["evidence_artifact_id"])
        ),
        created_at=int(row["created_at"]),
    )


def _command_manifest(row: sqlite3.Row) -> CommandManifestRecord:
    return CommandManifestRecord(
        command_manifest_id=str(row["command_manifest_id"]),
        runtime_id=str(row["runtime_id"]),
        execution_profile_id=str(row["execution_profile_id"]),
        name=str(row["name"]),
        registration_source=str(row["registration_source"]),
        plugin_id=None if row["plugin_id"] is None else str(row["plugin_id"]),
        source_path=str(row["source_path"]),
        source_hash=str(row["source_hash"]),
        template_hash=(
            None if row["template_hash"] is None else str(row["template_hash"])
        ),
        has_shell_expression=bool(row["has_shell_expression"]),
        callback_authorized=bool(row["callback_authorized"]),
        configured_agent=(
            None
            if row["configured_agent"] is None
            else str(row["configured_agent"])
        ),
        configured_model=(
            None
            if row["configured_model"] is None
            else str(row["configured_model"])
        ),
        configured_variant=(
            None
            if row["configured_variant"] is None
            else str(row["configured_variant"])
        ),
        allowed_roles_json=str(row["allowed_roles_json"]),
        argument_policy=str(row["argument_policy"]),
        status=str(row["status"]),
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
    assignment_id = row["assignment_id"]
    assignment_version = row["assignment_version"]
    if assignment_id is None and "legacy_assignment_id" in row.keys():
        assignment_id = row["legacy_assignment_id"]
        assignment_version = row["legacy_assignment_version"]
    return DispatchAttemptRecord(
        attempt_id=str(row["attempt_id"]),
        run_id=str(row["run_id"]),
        assignment_id=None if assignment_id is None else str(assignment_id),
        assignment_version=None if assignment_version is None else int(assignment_version),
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


def _repository_identity(row: sqlite3.Row) -> RepositoryIdentityRecord:
    return RepositoryIdentityRecord(
        repository_id=str(row["repository_id"]),
        project_id=str(row["project_id"]),
        root_commit=str(row["root_commit"]),
        remote_fingerprint=str(row["remote_fingerprint"]),
        object_format=str(row["object_format"]),
        fingerprint_json=str(row["fingerprint_json"]),
        first_seen_path=str(row["first_seen_path"]),
        current_path=str(row["current_path"]),
        verified_at=int(row["verified_at"]),
    )


def _project_path(row: sqlite3.Row) -> ProjectPathRecord:
    return ProjectPathRecord(
        project_path_id=str(row["project_path_id"]),
        project_id=str(row["project_id"]),
        path=str(row["path"]),
        canonical_path=str(row["canonical_path"]),
        is_primary=bool(row["is_primary"]),
        last_verified_at=int(row["last_verified_at"]),
        status=str(row["status"]),
        integration_branch=row["integration_branch"],
    )


def _contract(row: sqlite3.Row) -> ContractVersionRecord:
    return ContractVersionRecord(
        contract_id=str(row["contract_id"]),
        project_id=str(row["project_id"]),
        source_path=str(row["source_path"]),
        content_hash=str(row["content_hash"]),
        version=str(row["version"]),
        status=str(row["status"]),
        approved_by=(
            None if row["approved_by"] is None else str(row["approved_by"])
        ),
        approved_at=(
            None if row["approved_at"] is None else int(row["approved_at"])
        ),
        content_artifact_id=row["content_artifact_id"] if "content_artifact_id" in row.keys() else None,
    )


def _batch(row: sqlite3.Row) -> BatchRecord:
    return BatchRecord(
        batch_id=str(row["batch_id"]),
        run_id=str(row["run_id"]),
        start_upstream=str(row["start_upstream"]),
        end_upstream=str(row["end_upstream"]),
        selection_reason=str(row["selection_reason"]),
        status=str(row["status"]),
        candidate_id=(
            None if row["candidate_id"] is None else str(row["candidate_id"])
        ),
        created_at=int(row["created_at"]),
    )


def _draft(row: sqlite3.Row) -> DraftStateRecord:
    return DraftStateRecord(
        draft_id=str(row["draft_id"]),
        run_id=str(row["run_id"]),
        batch_id=str(row["batch_id"]),
        kind=str(row["kind"]),
        base_checkpoint_id=str(row["base_checkpoint_id"]),
        head_sha=str(row["head_sha"]),
        branch=str(row["branch"]),
        rebase_state=str(row["rebase_state"]),
        conflict_paths_json=str(row["conflict_paths_json"]),
        index_state_json=str(row["index_state_json"]),
        worktree_manifest_artifact_id=str(
            row["worktree_manifest_artifact_id"]
        ),
        status=str(row["status"]),
        superseded_by=(
            None if row["superseded_by"] is None else str(row["superseded_by"])
        ),
        created_at=int(row["created_at"]),
    )


def _candidate(row: sqlite3.Row) -> CandidateRecord:
    return CandidateRecord(
        candidate_id=str(row["candidate_id"]),
        run_id=str(row["run_id"]),
        batch_id=None if row["batch_id"] is None else str(row["batch_id"]),
        upstream_sha=str(row["upstream_sha"]),
        acceptance_kind=str(row["acceptance_kind"]),
        base_checkpoint_id=(
            None
            if row["base_checkpoint_id"] is None
            else str(row["base_checkpoint_id"])
        ),
        draft_id=None if row["draft_id"] is None else str(row["draft_id"]),
        head_sha=str(row["head_sha"]),
        tree_sha=str(row["tree_sha"]),
        branch=str(row["branch"]),
        status=str(row["status"]),
        untracked_manifest_json=str(row["untracked_manifest_json"]),
        created_at=int(row["created_at"]),
    )


def _checkpoint(row: sqlite3.Row) -> CheckpointRecord:
    return CheckpointRecord(
        checkpoint_id=str(row["checkpoint_id"]),
        project_id=str(row["project_id"]),
        run_id=str(row["run_id"]),
        acceptance_kind=str(row["acceptance_kind"]),
        parent_checkpoint_id=(
            None
            if row["parent_checkpoint_id"] is None
            else str(row["parent_checkpoint_id"])
        ),
        upstream_sha=str(row["upstream_sha"]),
        fork_sha=str(row["fork_sha"]),
        tree_sha=str(row["tree_sha"]),
        contract_id=str(row["contract_id"]),
        execution_profile_id=str(row["execution_profile_id"]),
        validation_bundle_id=(
            None
            if row["validation_bundle_id"] is None
            else str(row["validation_bundle_id"])
        ),
        review_bundle_id=(
            None
            if row["review_bundle_id"] is None
            else str(row["review_bundle_id"])
        ),
        ref_name=str(row["ref_name"]),
        created_at=int(row["created_at"]),
    )


def _promotion(row: sqlite3.Row) -> CheckpointPromotionRecord:
    return CheckpointPromotionRecord(
        promotion_id=str(row["promotion_id"]),
        run_id=str(row["run_id"]),
        candidate_id=str(row["candidate_id"]),
        checkpoint_id=(
            None if row["checkpoint_id"] is None else str(row["checkpoint_id"])
        ),
        state=str(row["state"]),
        eligibility_json=str(row["eligibility_json"]),
        expected_old_ref=(
            None
            if row["expected_old_ref"] is None
            else str(row["expected_old_ref"])
        ),
        new_ref=str(row["new_ref"]),
        intent_json=str(row["intent_json"]),
        observed_json=(
            None if row["observed_json"] is None else str(row["observed_json"])
        ),
        created_at=int(row["created_at"]),
        updated_at=int(row["updated_at"]),
    )


def _json_object(raw: str | None, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        raise InvalidInputError(
            f"{label} is not valid JSON",
            code="DISPATCH_IDENTITY",
            stage="dispatch",
        ) from exc
    if not isinstance(payload, dict):
        raise InvalidInputError(
            f"{label} must be an object",
            code="DISPATCH_IDENTITY",
            stage="dispatch",
        )
    return payload


def _validate_role_kind(role: str, kind: str) -> None:
    expected = KIND_SESSION_ROLE.get(kind)
    if expected is not None and role != expected:
        raise InvalidInputError(
            f"dispatch kind {kind} requires role {expected}, not {role}",
            code="DISPATCH_ROLE_KIND",
            stage="dispatch",
        )


def _operation_session_identity(
    row: sqlite3.Row, column: str
) -> str | None:
    raw = row[column]
    if raw is None:
        return None
    try:
        payload = json.loads(str(raw))
    except json.JSONDecodeError as exc:
        raise InvalidInputError(
            f"session creation {column} is not valid JSON",
            code="OPERATION_EVIDENCE",
            stage="dispatch",
        ) from exc
    if not isinstance(payload, dict):
        return None
    value = payload.get("session_id")
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise InvalidInputError(
            f"session creation {column}.session_id is invalid",
            code="OPERATION_EVIDENCE",
            stage="dispatch",
        )
    return value


def _payload_has_terminal_identity(payload: Any, identity: str) -> bool:
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key in {"terminal_observation_id", "terminal_id"} and value == identity:
                return True
            if _payload_has_terminal_identity(value, identity):
                return True
    elif isinstance(payload, list):
        return any(
            _payload_has_terminal_identity(value, identity) for value in payload
        )
    return False


def _validate_requested_identity(
    requested: dict[str, Any],
    *,
    session: AgentSessionRecord,
    profile: ExecutionProfileRecord,
    run_id: str,
) -> None:
    expected = {
        "session_id": session.session_id,
        "run_id": run_id,
        "execution_profile_id": profile.execution_profile_id,
        "runtime_id": session.runtime_id,
        "role": session.role,
        "provider": session.requested_provider or profile.provider,
        "model": session.requested_model or profile.model,
        "variant": session.requested_variant or profile.variant,
        "agent": session.requested_agent or profile.agent,
    }
    for key, actual in expected.items():
        if key not in requested or requested[key] is None:
            continue
        if requested[key] != actual:
            raise InvalidInputError(
                f"requested identity {key} is inconsistent with the session/profile",
                code="DISPATCH_IDENTITY_MISMATCH",
                stage="dispatch",
            )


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

    @staticmethod
    def _snapshot_document(
        *,
        scope: str,
        project_id: str | None,
        version: int,
        parents: dict[str, str],
        settings: dict[str, Any],
        overrides: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        document: dict[str, Any] = {
            "snapshot_schema": SNAPSHOT_SCHEMA,
            "scope": scope,
            "project_id": project_id,
            "version": version,
            "parents": dict(parents),
            "settings": settings,
        }
        if overrides is not None:
            document["overrides"] = overrides
        return document

    @staticmethod
    def _prepared_settings(prepared: PreparedSnapshot) -> dict[str, Any]:
        encoded = prepared.redacted_json.encode("utf-8")
        if content_sha256(encoded) != prepared.content_hash:
            raise InvalidInputError(
                "configuration snapshot hash does not match its canonical content",
                code="CONFIG_HASH_MISMATCH",
                stage="repository",
            )
        try:
            settings = json.loads(prepared.redacted_json)
        except json.JSONDecodeError as exc:
            raise InvalidInputError(
                "configuration snapshot JSON is invalid",
                code="CONFIG_JSON_INVALID",
                stage="repository",
            ) from exc
        if not isinstance(settings, dict):
            raise InvalidInputError(
                "configuration snapshot settings must be an object",
                code="CONFIG_JSON_INVALID",
                stage="repository",
            )
        if canonical_json(settings) != prepared.redacted_json:
            raise InvalidInputError(
                "configuration snapshot JSON is not canonical",
                code="CONFIG_NONCANONICAL",
                stage="repository",
            )
        if prepared.payload != settings:
            raise InvalidInputError(
                "configuration snapshot payload disagrees with canonical settings",
                code="CONFIG_PAYLOAD_MISMATCH",
                stage="repository",
            )
        if not isinstance(prepared.parents, dict) or not all(
            isinstance(key, str) and isinstance(value, str) and value
            for key, value in prepared.parents.items()
        ):
            raise InvalidInputError(
                "configuration snapshot parents are invalid",
                code="CONFIG_PARENT_INVALID",
                stage="repository",
            )
        return settings

    def _load_snapshot_document(
        self,
        connection: sqlite3.Connection,
        config_id: str,
        *,
        expected_scope: str | None = None,
        expected_project: str | None = None,
    ) -> tuple[ConfigSnapshotRecord, dict[str, Any]]:
        validate_opaque_identity(config_id, label="config identity")
        row = connection.execute(
            "SELECT * FROM config_snapshot WHERE config_id = ?", (config_id,)
        ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"configuration snapshot does not exist: {config_id}",
                code="CONFIG_UNKNOWN",
                stage="repository",
            )
        record = _snapshot(row)
        if expected_scope is not None and record.scope != expected_scope:
            raise InvalidInputError(
                f"configuration snapshot scope {record.scope} is not {expected_scope}",
                code="CONFIG_SCOPE",
                stage="repository",
            )
        if expected_project is not None and record.project_id != expected_project:
            raise SecurityFailure(
                "configuration snapshot belongs to a different project",
                code="CONFIG_CROSS_PROJECT_ACTIVATION",
                stage="repository",
            )
        try:
            document = json.loads(record.redacted_json)
        except json.JSONDecodeError as exc:
            raise IntegrityFailure(
                "stored configuration snapshot JSON is invalid",
                code="CONFIG_SNAPSHOT_INTEGRITY",
                stage="repository",
            ) from exc
        if not isinstance(document, dict):
            raise IntegrityFailure(
                "stored configuration snapshot is not an object",
                code="CONFIG_SNAPSHOT_INTEGRITY",
                stage="repository",
            )
        if canonical_json(document) != record.redacted_json:
            raise IntegrityFailure(
                "stored configuration snapshot is not canonical",
                code="CONFIG_SNAPSHOT_INTEGRITY",
                stage="repository",
            )
        if record.content_hash != content_sha256(record.redacted_json.encode("utf-8")):
            raise IntegrityFailure(
                "stored configuration snapshot hash is inconsistent",
                code="CONFIG_SNAPSHOT_INTEGRITY",
                stage="repository",
            )
        if document.get("snapshot_schema") != SNAPSHOT_SCHEMA:
            raise InvalidInputError(
                "configuration snapshot schema is unsupported or unproven",
                code="CONFIG_SNAPSHOT_SCHEMA",
                stage="repository",
            )
        if document.get("scope") != record.scope:
            raise IntegrityFailure(
                "configuration snapshot scope identity is inconsistent",
                code="CONFIG_SNAPSHOT_INTEGRITY",
                stage="repository",
            )
        if document.get("project_id") != record.project_id:
            raise IntegrityFailure(
                "configuration snapshot project identity is inconsistent",
                code="CONFIG_SNAPSHOT_INTEGRITY",
                stage="repository",
            )
        if document.get("version") != record.version:
            raise IntegrityFailure(
                "configuration snapshot version identity is inconsistent",
                code="CONFIG_SNAPSHOT_INTEGRITY",
                stage="repository",
            )
        parents = document.get("parents")
        settings = document.get("settings")
        if not isinstance(parents, dict) or not isinstance(settings, dict):
            raise IntegrityFailure(
                "configuration snapshot parents or settings are invalid",
                code="CONFIG_SNAPSHOT_INTEGRITY",
                stage="repository",
            )
        artifact_bytes = self.artifacts.get(
            record.artifact_id, connection=connection
        )
        if artifact_bytes != record.redacted_json.encode("utf-8"):
            raise IntegrityFailure(
                "configuration snapshot artifact does not match redacted JSON",
                code="CONFIG_SNAPSHOT_INTEGRITY",
                stage="repository",
            )
        return record, document

    def _load_global_parent(
        self,
        connection: sqlite3.Connection,
        config_id: str,
    ):
        record, document = self._load_snapshot_document(
            connection, config_id, expected_scope="global"
        )
        if document["parents"]:
            raise InvalidInputError(
                "global configuration snapshot must not have parents",
                code="CONFIG_PARENT_INVALID",
                stage="repository",
            )
        settings = document["settings"]
        parsed = parse_global_config(settings)
        if canonical_json(parsed.payload) != canonical_json(settings):
            raise InvalidInputError(
                "global configuration snapshot was not persisted from validated settings",
                code="CONFIG_SETTINGS_NOT_VALIDATED",
                stage="repository",
            )
        return record, parsed

    def _load_project_parent(
        self,
        connection: sqlite3.Connection,
        project_id: str,
        config_id: str,
        global_config_id: str,
    ):
        record, document = self._load_snapshot_document(
            connection,
            config_id,
            expected_scope="project",
            expected_project=project_id,
        )
        if set(document["parents"]) != PROJECT_PARENT_KEYS:
            raise InvalidInputError(
                "project configuration snapshot parent set is invalid",
                code="CONFIG_PARENT_INVALID",
                stage="repository",
            )
        if document["parents"]["global_config_id"] != global_config_id:
            raise InvalidInputError(
                "project configuration snapshot global parent is incorrect",
                code="CONFIG_PARENT_INVALID",
                stage="repository",
            )
        _, global_config = self._load_global_parent(
            connection, global_config_id
        )
        settings = document["settings"]
        validated = validate_lower_config(
            settings,
            global_config=global_config,
            path="project configuration",
        )
        if canonical_json(validated) != canonical_json(settings):
            raise InvalidInputError(
                "project configuration snapshot was not persisted from validated settings",
                code="CONFIG_SETTINGS_NOT_VALIDATED",
                stage="repository",
            )
        return record, settings, global_config

    def _load_run_parent(
        self,
        connection: sqlite3.Connection,
        project_id: str,
        config_id: str,
    ):
        record, document = self._load_snapshot_document(
            connection,
            config_id,
            expected_scope="run",
            expected_project=project_id,
        )
        if set(document["parents"]) != RUN_PARENT_KEYS:
            raise InvalidInputError(
                "run configuration snapshot parent set is invalid",
                code="CONFIG_PARENT_INVALID",
                stage="repository",
            )
        global_config_id = document["parents"]["global_config_id"]
        project_config_id = document["parents"]["project_config_id"]
        _, project_settings, global_config = self._load_project_parent(
            connection, project_id, project_config_id, global_config_id
        )
        overrides = document.get("overrides")
        if not isinstance(overrides, dict):
            raise InvalidInputError(
                "run configuration snapshot lacks validated overrides",
                code="CONFIG_SETTINGS_NOT_VALIDATED",
                stage="repository",
            )
        validated = validate_lower_config(
            overrides,
            global_config=global_config,
            parent_overrides=project_settings,
            path="run configuration",
        )
        if canonical_json(validated) != canonical_json(overrides):
            raise InvalidInputError(
                "run configuration snapshot overrides are not validated",
                code="CONFIG_SETTINGS_NOT_VALIDATED",
                stage="repository",
            )
        effective = effective_run_settings(
            global_config,
            project_payload=project_settings,
            run_payload=overrides,
        )
        if canonical_json(effective) != canonical_json(document["settings"]):
            raise InvalidInputError(
                "run configuration snapshot effective settings are inconsistent",
                code="CONFIG_SETTINGS_NOT_VALIDATED",
                stage="repository",
            )
        return record, document, effective

    def create_config_snapshot(
        self,
        prepared: PreparedSnapshot,
        *,
        media_type: str = "application/json",
        connection: sqlite3.Connection | None = None,
    ) -> ConfigSnapshotRecord:
        settings = self._prepared_settings(prepared)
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
            parents = dict(prepared.parents)
            overrides: dict[str, Any] | None = None
            if prepared.scope != "global":
                project_row = connection_.execute(
                    "SELECT project_id FROM project WHERE project_id = ?",
                    (prepared.project_id,),
                ).fetchone()
                if project_row is None:
                    raise InvalidInputError(
                        f"project does not exist: {prepared.project_id}",
                        code="PROJECT_UNKNOWN",
                        stage="repository",
                    )
            if prepared.scope == "global":
                if parents:
                    raise InvalidInputError(
                        "global configuration snapshot must not have parents",
                        code="CONFIG_PARENT_INVALID",
                        stage="repository",
                    )
                parsed = parse_global_config(settings)
                if canonical_json(parsed.payload) != canonical_json(settings):
                    raise InvalidInputError(
                        "global configuration snapshot was not validated",
                        code="CONFIG_SETTINGS_NOT_VALIDATED",
                        stage="repository",
                    )
                document_settings = parsed.payload
            elif prepared.scope == "project":
                if set(parents) != PROJECT_PARENT_KEYS:
                    raise InvalidInputError(
                        "project configuration snapshot requires exactly one global parent",
                        code="CONFIG_PARENT_INVALID",
                        stage="repository",
                    )
                _, global_config = self._load_global_parent(
                    connection_, parents["global_config_id"]
                )
                validated = validate_lower_config(
                    settings,
                    global_config=global_config,
                    path="project configuration",
                )
                if canonical_json(validated) != canonical_json(settings):
                    raise InvalidInputError(
                        "project configuration snapshot was not validated",
                        code="CONFIG_SETTINGS_NOT_VALIDATED",
                        stage="repository",
                    )
                document_settings = validated
            else:
                if set(parents) != RUN_PARENT_KEYS:
                    raise InvalidInputError(
                        "run configuration snapshot requires global and project parents",
                        code="CONFIG_PARENT_INVALID",
                        stage="repository",
                    )
                _, project_settings, global_config = self._load_project_parent(
                    connection_,
                    prepared.project_id,
                    parents["project_config_id"],
                    parents["global_config_id"],
                )
                validated = validate_lower_config(
                    settings,
                    global_config=global_config,
                    parent_overrides=project_settings,
                    path="run configuration",
                )
                if canonical_json(validated) != canonical_json(settings):
                    raise InvalidInputError(
                        "run configuration overrides were not validated",
                        code="CONFIG_SETTINGS_NOT_VALIDATED",
                        stage="repository",
                    )
                overrides = validated
                document_settings = effective_run_settings(
                    global_config,
                    project_payload=project_settings,
                    run_payload=validated,
                )

            document = self._snapshot_document(
                scope=prepared.scope,
                project_id=prepared.project_id,
                version=prepared.version,
                parents=parents,
                settings=document_settings,
                overrides=overrides,
            )
            canonical = canonical_json(document)
            encoded = canonical.encode("utf-8")
            snapshot_hash = content_sha256(encoded)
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
                        snapshot_hash,
                        artifact.artifact_id,
                        canonical,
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

    def get_snapshot_document(self, config_id: str) -> dict[str, Any]:
        with self.database.read_connection() as connection:
            record, _ = self._load_snapshot_document(connection, config_id)
            if record.scope == "global":
                self._load_global_parent(connection, config_id)
            elif record.scope == "project":
                _, document = self._load_snapshot_document(connection, config_id)
                parents = document["parents"]
                if set(parents) != PROJECT_PARENT_KEYS:
                    raise InvalidInputError(
                        "project configuration snapshot parent set is invalid",
                        code="CONFIG_PARENT_INVALID",
                        stage="repository",
                    )
                self._load_project_parent(
                    connection,
                    str(record.project_id),
                    config_id,
                    parents["global_config_id"],
                )
            else:
                self._load_run_parent(
                    connection, str(record.project_id), config_id
                )
            _, document = self._load_snapshot_document(connection, config_id)
            return document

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
            _, document = self._load_snapshot_document(connection, config_id)
            parents = document["parents"]
            if set(parents) != PROJECT_PARENT_KEYS:
                raise InvalidInputError(
                    "project configuration snapshot parent set is invalid",
                    code="CONFIG_PARENT_INVALID",
                    stage="repository",
                )
            self._load_project_parent(
                connection,
                project_id,
                config_id,
                parents["global_config_id"],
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
            if snapshot.scope != "run" or snapshot.project_id != project_id:
                raise InvalidInputError(
                    "run configuration does not belong to the project",
                    code="RUN_CONFIG_SCOPE",
                    stage="repository",
                )
            self._load_run_parent(connection_, project_id, config_id)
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
        dependency_closure_hash: str | None = None,
        source: str | None = None,
        owner_uid: int | None = None,
        replace_existing: bool = False,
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
        registration_fields = (
            dependency_closure_hash,
            source,
            owner_uid,
        )
        if any(value is not None for value in registration_fields) and not all(
            value is not None for value in registration_fields
        ):
            raise InvalidInputError(
                "approved runtime registration requires closure, source, and owner",
                code="RUNTIME_REGISTRATION_INCOMPLETE",
                stage="repository",
            )
        if dependency_closure_hash is not None:
            validate_sha256(dependency_closure_hash)
        if source is not None and source not in RUNTIME_SOURCES:
            raise InvalidInputError(
                f"unsupported runtime installation source: {source}",
                code="RUNTIME_SOURCE",
                stage="repository",
            )
        if owner_uid is not None and (
            type(owner_uid) is not int or owner_uid < 0
        ):
            raise InvalidInputError(
                "runtime owner UID must be a non-negative integer",
                code="RUNTIME_OWNER",
                stage="repository",
            )
        if source is not None and status not in {
            RUNTIME_APPROVED_STATUS,
            "active",
        }:
            raise InvalidInputError(
                "a newly registered runtime must be approved",
                code="RUNTIME_REGISTRATION_STATUS",
                stage="repository",
            )
        if status == RUNTIME_APPROVED_STATUS and source is None:
            raise InvalidInputError(
                "approved runtime registration requires explicit provenance",
                code="RUNTIME_REGISTRATION_INCOMPLETE",
                stage="repository",
            )
        timestamp = now_ms()

        def execute(connection_: sqlite3.Connection) -> RuntimeInstallationRecord:
            if source is not None:
                existing = connection_.execute(
                    "SELECT * FROM runtime_installation "
                    "WHERE realpath = ? AND status = ?",
                    (realpath, RUNTIME_APPROVED_STATUS),
                ).fetchall()
                for row in existing:
                    current = _runtime(row)
                    if (
                        current.sha256 == sha256
                        and current.dependency_closure_hash
                        == dependency_closure_hash
                        and current.source == source
                        and current.owner_uid == owner_uid
                        and current.version == version
                    ):
                        return current
                    if current.runtime_id == identifier:
                        raise InvalidInputError(
                            "runtime identity already has a different approved record",
                            code="RUNTIME_DUPLICATE",
                            stage="repository",
                        )
                    if not replace_existing:
                        raise SecurityFailure(
                            "runtime installation target already has an approved "
                            "identity; explicit re-registration is required",
                            code="RUNTIME_REPLACEMENT_REQUIRES_REGISTRATION",
                            stage="runtime",
                        )
                if replace_existing:
                    connection_.execute(
                        "UPDATE runtime_installation SET status = ? "
                        "WHERE realpath = ? AND status = ? AND runtime_id <> ?",
                        (
                            RUNTIME_SUPERSEDED_STATUS,
                            realpath,
                            RUNTIME_APPROVED_STATUS,
                            identifier,
                        ),
                    )
            try:
                connection_.execute(
                    "INSERT INTO runtime_installation(runtime_id, installation_path, "
                    "realpath, sha256, version, status, registered_at, "
                    "dependency_closure_hash, source, owner_uid) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        installation_path,
                        realpath,
                        sha256,
                        version,
                        status,
                        timestamp,
                        dependency_closure_hash,
                        source,
                        owner_uid,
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

    def find_approved_runtime_by_realpath(
        self, realpath: str
    ) -> RuntimeInstallationRecord | None:
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM runtime_installation "
                "WHERE realpath = ? AND status = ?",
                (realpath, RUNTIME_APPROVED_STATUS),
            ).fetchone()
        return None if row is None else _runtime(row)

    def record_runtime_process_observation(
        self,
        runtime_id: str,
        *,
        pid: int,
        owner_uid: int,
        process_start: str,
        executable_realpath: str,
        bound_address: str,
        tls_ca_mode: str,
        result: str,
        observed_at: int | None = None,
        run_id: str | None = None,
        evidence_artifact_id: str | None = None,
        observation_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> RuntimeProcessObservationRecord:
        validate_opaque_identity(runtime_id, label="runtime identity")
        if type(pid) is not int or pid <= 0:
            raise InvalidInputError(
                "process observation PID must be a positive integer",
                code="RUNTIME_PROCESS_OBSERVATION",
                stage="runtime",
            )
        if type(owner_uid) is not int or owner_uid < 0:
            raise InvalidInputError(
                "process observation owner must be a non-negative integer",
                code="RUNTIME_PROCESS_OBSERVATION",
                stage="runtime",
            )
        for value, label in (
            (process_start, "process start identity"),
            (executable_realpath, "executable realpath"),
            (bound_address, "bound address"),
            (tls_ca_mode, "TLS CA mode"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="RUNTIME_PROCESS_OBSERVATION",
                    stage="runtime",
                )
        if result not in OBSERVATION_RESULTS:
            raise InvalidInputError(
                f"unsupported observation result: {result}",
                code="RUNTIME_PROCESS_OBSERVATION",
                stage="runtime",
            )
        identifier = (
            new_opaque_id()
            if observation_id is None
            else validate_opaque_identity(
                observation_id, label="process observation identity"
            )
        )
        timestamp = now_ms() if observed_at is None else int(observed_at)

        def execute(
            connection_: sqlite3.Connection,
        ) -> RuntimeProcessObservationRecord:
            try:
                connection_.execute(
                    "INSERT INTO runtime_process_observation("
                    "observation_id, runtime_id, run_id, pid, owner_uid, "
                    "process_start, executable_realpath, bound_address, "
                    "tls_ca_mode, observed_at, result, evidence_artifact_id) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        runtime_id,
                        run_id,
                        pid,
                        owner_uid,
                        process_start,
                        executable_realpath,
                        bound_address,
                        tls_ca_mode,
                        timestamp,
                        result,
                        evidence_artifact_id,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "runtime process observation is invalid or already exists",
                    code="RUNTIME_PROCESS_OBSERVATION",
                    stage="runtime",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM runtime_process_observation "
                "WHERE observation_id = ?",
                (identifier,),
            ).fetchone()
            return _process_observation(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_runtime_process_observation(
        self, observation_id: str
    ) -> RuntimeProcessObservationRecord:
        validate_opaque_identity(
            observation_id, label="process observation identity"
        )
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM runtime_process_observation "
                "WHERE observation_id = ?",
                (observation_id,),
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"runtime process observation does not exist: {observation_id}",
                code="RUNTIME_PROCESS_OBSERVATION_UNKNOWN",
                stage="runtime",
            )
        return _process_observation(row)

    def record_trust_observation(
        self,
        runtime_id: str,
        *,
        kind: str,
        expected: str,
        observed: str,
        result: str,
        process_observation_id: str | None = None,
        run_id: str | None = None,
        evidence_artifact_id: str | None = None,
        observation_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> TrustObservationRecord:
        validate_opaque_identity(runtime_id, label="runtime identity")
        for value, label in (
            (kind, "trust observation kind"),
            (expected, "trust observation expectation"),
            (observed, "trust observation result"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="TRUST_OBSERVATION",
                    stage="runtime",
                )
        if result not in OBSERVATION_RESULTS:
            raise InvalidInputError(
                f"unsupported trust observation result: {result}",
                code="TRUST_OBSERVATION",
                stage="runtime",
            )
        identifier = (
            new_opaque_id()
            if observation_id is None
            else validate_opaque_identity(
                observation_id, label="trust observation identity"
            )
        )
        timestamp = now_ms()

        def execute(connection_: sqlite3.Connection) -> TrustObservationRecord:
            try:
                connection_.execute(
                    "INSERT INTO trust_observation("
                    "observation_id, runtime_id, process_observation_id, run_id, "
                    "kind, expected, observed, result, evidence_artifact_id, "
                    "created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        runtime_id,
                        process_observation_id,
                        run_id,
                        kind,
                        expected,
                        observed,
                        result,
                        evidence_artifact_id,
                        timestamp,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "trust observation is invalid or already exists",
                    code="TRUST_OBSERVATION",
                    stage="runtime",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM trust_observation WHERE observation_id = ?",
                (identifier,),
            ).fetchone()
            return _trust_observation(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_trust_observation(self, observation_id: str) -> TrustObservationRecord:
        validate_opaque_identity(
            observation_id, label="trust observation identity"
        )
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM trust_observation WHERE observation_id = ?",
                (observation_id,),
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"trust observation does not exist: {observation_id}",
                code="TRUST_OBSERVATION_UNKNOWN",
                stage="runtime",
            )
        return _trust_observation(row)

    def record_command_manifest(
        self,
        runtime_id: str,
        execution_profile_id: str,
        *,
        name: str,
        registration_source: str,
        source_path: str,
        source_hash: str,
        has_shell_expression: bool,
        allowed_roles: list[str] | tuple[str, ...],
        argument_policy: str,
        status: str,
        template_hash: str | None = None,
        callback_authorized: bool = False,
        plugin_id: str | None = None,
        configured_agent: str | None = None,
        configured_model: str | None = None,
        configured_variant: str | None = None,
        command_manifest_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> CommandManifestRecord:
        validate_opaque_identity(runtime_id, label="runtime identity")
        validate_opaque_identity(
            execution_profile_id, label="execution profile identity"
        )
        if not isinstance(name, str) or not name.strip():
            raise InvalidInputError(
                "command manifest name must be non-empty",
                code="COMMAND_MANIFEST",
                stage="runtime",
            )
        if registration_source not in COMMAND_REGISTRATION_SOURCES:
            raise InvalidInputError(
                f"unsupported command registration source: {registration_source}",
                code="COMMAND_MANIFEST",
                stage="runtime",
            )
        if argument_policy not in COMMAND_ARGUMENT_POLICIES:
            raise InvalidInputError(
                f"unsupported command argument policy: {argument_policy}",
                code="COMMAND_MANIFEST",
                stage="runtime",
            )
        if not isinstance(source_path, str) or not source_path.strip():
            raise InvalidInputError(
                "command manifest source path must be non-empty",
                code="COMMAND_MANIFEST",
                stage="runtime",
            )
        validate_sha256(source_hash)
        if template_hash is not None:
            validate_sha256(template_hash)
        if not isinstance(status, str) or not status.strip():
            raise InvalidInputError(
                "command manifest status must be non-empty",
                code="COMMAND_MANIFEST",
                stage="runtime",
            )
        if not isinstance(allowed_roles, (list, tuple)) or not all(
            role in ROLES for role in allowed_roles
        ):
            raise InvalidInputError(
                "command manifest allowed roles are invalid",
                code="COMMAND_MANIFEST",
                stage="runtime",
            )
        serialized_roles = canonical_json(list(allowed_roles))
        identifier = (
            new_opaque_id()
            if command_manifest_id is None
            else validate_opaque_identity(
                command_manifest_id, label="command manifest identity"
            )
        )

        def execute(connection_: sqlite3.Connection) -> CommandManifestRecord:
            profile = connection_.execute(
                "SELECT runtime_id FROM execution_profile "
                "WHERE execution_profile_id = ?",
                (execution_profile_id,),
            ).fetchone()
            if profile is None or str(profile["runtime_id"]) != runtime_id:
                raise InvalidInputError(
                    "command manifest profile does not belong to the runtime",
                    code="COMMAND_MANIFEST_PROFILE",
                    stage="runtime",
                )
            try:
                connection_.execute(
                    "INSERT INTO command_manifest("
                    "command_manifest_id, runtime_id, execution_profile_id, name, "
                    "registration_source, plugin_id, source_path, source_hash, "
                    "template_hash, has_shell_expression, callback_authorized, "
                    "configured_agent, configured_model, configured_variant, "
                    "allowed_roles_json, argument_policy, status) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        runtime_id,
                        execution_profile_id,
                        name,
                        registration_source,
                        plugin_id,
                        source_path,
                        source_hash,
                        template_hash,
                        int(bool(has_shell_expression)),
                        int(bool(callback_authorized)),
                        configured_agent,
                        configured_model,
                        configured_variant,
                        serialized_roles,
                        argument_policy,
                        status,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "command manifest identity already exists or conflicts",
                    code="COMMAND_MANIFEST_CONFLICT",
                    stage="runtime",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM command_manifest WHERE command_manifest_id = ?",
                (identifier,),
            ).fetchone()
            return _command_manifest(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def list_command_manifests(
        self, runtime_id: str, execution_profile_id: str
    ) -> list[CommandManifestRecord]:
        validate_opaque_identity(runtime_id, label="runtime identity")
        validate_opaque_identity(
            execution_profile_id, label="execution profile identity"
        )
        with self.database.read_connection() as connection:
            rows = connection.execute(
                "SELECT * FROM command_manifest "
                "WHERE runtime_id = ? AND execution_profile_id = ? "
                "ORDER BY name",
                (runtime_id, execution_profile_id),
            ).fetchall()
        return [_command_manifest(row) for row in rows]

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

    def create_discovery_execution_profile(
        self,
        runtime_id: str,
        *,
        execution_profile_id: str | None = None,
    ) -> ExecutionProfileRecord:
        """Create an explicitly unapproved profile used only for S01 discovery.

        Provider, model, and agent facts are unknown at this stage; the record
        says so instead of fabricating an authorization identity.
        """

        return self.create_execution_profile(
            runtime_id,
            provider="unknown",
            model="unknown",
            agent="unknown",
            focus="unverified",
            status="discovery_unapproved",
            execution_profile_id=execution_profile_id,
        )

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

    def record_agent_session_identity(
        self,
        session_id: str,
        *,
        actual_provider: str,
        actual_model: str,
        actual_variant: str | None,
        actual_agent: str,
        status: str | None = None,
    ) -> AgentSessionRecord:
        """Persist post-execution identity after verifying the current turn."""

        validate_opaque_identity(session_id, label="session identity")
        for value, label in (
            (actual_provider, "actual provider"),
            (actual_model, "actual model"),
            (actual_agent, "actual agent"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="SESSION_IDENTITY",
                    stage="repository",
                )
        if actual_variant is not None and (
            not isinstance(actual_variant, str) or not actual_variant.strip()
        ):
            raise InvalidInputError(
                "actual variant must be non-empty when supplied",
                code="SESSION_IDENTITY",
                stage="repository",
            )
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT * FROM agent_session WHERE session_id = ?", (session_id,)
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"agent session does not exist: {session_id}",
                    code="SESSION_UNKNOWN",
                    stage="repository",
                )
            current = _session(row)
            existing = (
                current.actual_provider,
                current.actual_model,
                current.actual_variant,
                current.actual_agent,
            )
            observed = (actual_provider, actual_model, actual_variant, actual_agent)
            if any(value is not None for value in existing) and existing != observed:
                raise SecurityFailure(
                    "agent session actual identity was already recorded differently",
                    code="SESSION_IDENTITY_CONFLICT",
                    stage="repository",
                )
            updated = connection.execute(
                "UPDATE agent_session SET actual_provider = ?, actual_model = ?, "
                "actual_variant = ?, actual_agent = ?, status = COALESCE(?, status) "
                "WHERE session_id = ?",
                (
                    actual_provider,
                    actual_model,
                    actual_variant,
                    actual_agent,
                    status,
                    session_id,
                ),
            )
            if updated.rowcount != 1:
                raise InvalidInputError(
                    f"agent session changed concurrently: {session_id}",
                    code="SESSION_IDENTITY",
                    stage="repository",
                )
            refreshed = connection.execute(
                "SELECT * FROM agent_session WHERE session_id = ?", (session_id,)
            ).fetchone()
            return _session(refreshed)

    # Dispatch attempts ----------------------------------------------------

    def _require_session_ready(
        self,
        connection: sqlite3.Connection,
        *,
        run_id: str,
        execution_profile_id: str,
        session_id: str,
        role: str,
        kind: str,
        requested_identity: dict[str, Any],
        session_creation_operation_id: str | None = None,
    ) -> str:
        _validate_role_kind(role, kind)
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
        profile_row = connection.execute(
            "SELECT * FROM execution_profile WHERE execution_profile_id = ?",
            (execution_profile_id,),
        ).fetchone()
        if profile_row is None:
            raise InvalidInputError(
                f"execution profile does not exist: {execution_profile_id}",
                code="PROFILE_UNKNOWN",
                stage="dispatch",
            )
        profile = _profile(profile_row)
        if profile.runtime_id != session.runtime_id:
            raise InvalidInputError(
                "session runtime does not match its execution profile",
                code="SESSION_RUNTIME_MISMATCH",
                stage="dispatch",
            )
        runtime_row = connection.execute(
            "SELECT runtime_id FROM runtime_installation WHERE runtime_id = ?",
            (session.runtime_id,),
        ).fetchone()
        if runtime_row is None:
            raise InvalidInputError(
                "session runtime installation does not exist",
                code="SESSION_RUNTIME_UNKNOWN",
                stage="dispatch",
            )
        if session.role != role:
            raise InvalidInputError(
                f"session role {session.role} does not match dispatch role {role}",
                code="DISPATCH_SESSION_ROLE_MISMATCH",
                stage="dispatch",
            )
        expected_session_role = KIND_SESSION_ROLE.get(kind, role)
        if session.role != expected_session_role:
            raise InvalidInputError(
                f"dispatch kind {kind} requires session role "
                f"{expected_session_role}, not {session.role}",
                code="DISPATCH_SESSION_ROLE_MISMATCH",
                stage="dispatch",
            )
        _validate_requested_identity(
            requested_identity,
            session=session,
            profile=profile,
            run_id=run_id,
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

        for row in operations:
            if str(row["state"]) in UNRESOLVED_SESSION_STATES:
                raise BlockedError(
                    "session creation is ambiguous or incomplete for this run",
                    code="HOLD_SESSION_CREATION_UNRESOLVED",
                    stage="dispatch",
                    next_action="reconcile the session creation operation",
                )
            observed_identity = _operation_session_identity(row, "observed_json")
            result_identity = _operation_session_identity(row, "result_json")
            if (
                observed_identity is not None
                and result_identity is not None
                and observed_identity != result_identity
            ):
                raise BlockedError(
                    "session creation observation and result identities disagree",
                    code="HOLD_SESSION_CREATION_CONTRADICTORY",
                    stage="dispatch",
                    next_action="reconcile the session creation operation",
                )

        if session_creation_operation_id is not None:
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
            state = str(selected["state"])
            if state != "completed":
                raise BlockedError(
                    f"session creation operation is not complete (state={state})",
                    code="HOLD_SESSION_CREATION_FAILED",
                    stage="dispatch",
                )
            observed_identity = _operation_session_identity(
                selected, "observed_json"
            )
            result_identity = _operation_session_identity(selected, "result_json")
            if observed_identity is None or result_identity is None:
                raise BlockedError(
                    "session creation operation lacks actual session evidence",
                    code="HOLD_SESSION_CREATION_NOT_RECONCILED",
                    stage="dispatch",
                )
            if observed_identity != session_id or result_identity != session_id:
                raise BlockedError(
                    "session creation operation does not identify this session",
                    code="HOLD_SESSION_CREATION_MISMATCH",
                    stage="dispatch",
                )
            return str(selected["operation_id"])

        completed = [
            row
            for row in operations
            if str(row["state"]) == "completed"
            and _operation_session_identity(row, "observed_json") == session_id
            and _operation_session_identity(row, "result_json") == session_id
        ]
        if completed:
            return str(completed[-1]["operation_id"])
        if any(str(row["state"]) == "failed" for row in operations):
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
        _validate_role_kind(role, kind)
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
                role=role,
                kind=kind,
                requested_identity=requested_identity,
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

    @staticmethod
    def _require_no_unresolved_same_session_attempt(
        connection: sqlite3.Connection,
        record: DispatchAttemptRecord,
    ) -> None:
        rows = connection.execute(
            "SELECT attempt_id, phase FROM dispatch_attempt "
            "WHERE run_id = ? AND session_id = ? AND attempt_id <> ? "
            "AND phase IN ('potentially_sent','ambiguous','terminal_observed')",
            (record.run_id, record.session_id, record.attempt_id),
        ).fetchall()
        if rows:
            raise BlockedError(
                "another attempt in this session remains unresolved",
                code="HOLD_SESSION_ATTEMPT_UNRESOLVED",
                stage="dispatch",
                next_action="reconcile the unresolved attempt before dispatching",
            )

    @staticmethod
    def _require_prior_baseline_current(
        connection: sqlite3.Connection,
        record: DispatchAttemptRecord,
    ) -> None:
        prior = _json_object(record.prior_session_state_json, "prior session state")
        declared = prior.get("last_turn_attempt_id")
        if declared is not None and not isinstance(declared, str):
            raise InvalidInputError(
                "prior session baseline identity must be a string",
                code="DISPATCH_PRIOR_STATE",
                stage="dispatch",
            )
        rows = connection.execute(
            "SELECT * FROM dispatch_attempt "
            "WHERE run_id = ? AND session_id = ? AND attempt_id <> ? "
            "ORDER BY prepared_at, rowid",
            (record.run_id, record.session_id, record.attempt_id),
        ).fetchall()
        reconciled = [_attempt(row) for row in rows if str(row["phase"]) == "reconciled"]
        latest = reconciled[-1] if reconciled else None
        if latest is None:
            if declared is not None:
                raise BlockedError(
                    "prior-session baseline refers to an unreconciled or unknown turn",
                    code="DISPATCH_STALE_PRIOR_SESSION",
                    stage="dispatch",
                )
        else:
            if declared != latest.attempt_id:
                raise BlockedError(
                    "prior-session baseline is stale",
                    code="DISPATCH_STALE_PRIOR_SESSION",
                    stage="dispatch",
                )
            if (
                "last_request_hash" in prior
                and prior["last_request_hash"] != latest.request_hash
            ):
                raise BlockedError(
                    "prior-session baseline request hash is stale",
                    code="DISPATCH_STALE_PRIOR_SESSION",
                    stage="dispatch",
                )
        if "last_request_hash" in prior and declared is None:
            raise BlockedError(
                "prior-session baseline hash lacks turn identity",
                code="DISPATCH_STALE_PRIOR_SESSION",
                stage="dispatch",
            )

    def _require_send_preconditions(
        self,
        connection: sqlite3.Connection,
        record: DispatchAttemptRecord,
    ) -> str:
        if not (
            record.phase == "prepared"
            and record.execution_outcome == "not_sent"
            and record.boundary_crossed_at is None
        ):
            raise BlockedError(
                "dispatch attempt is not replay-safe",
                code="HOLD_ATTEMPT_NOT_REPLAY_SAFE",
                stage="dispatch",
                next_action="reconcile the attempt through attributable evidence",
            )
        requested_identity = _json_object(
            record.requested_identity_json, "requested identity"
        )
        operation_id = self._require_session_ready(
            connection,
            run_id=record.run_id,
            execution_profile_id=record.execution_profile_id,
            session_id=record.session_id,
            role=record.role,
            kind=record.kind,
            requested_identity=requested_identity,
            session_creation_operation_id=record.session_creation_operation_id,
        )
        self._require_no_unresolved_same_session_attempt(connection, record)
        self._require_prior_baseline_current(connection, record)
        return operation_id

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
        precondition: (
            Callable[[sqlite3.Connection, DispatchAttemptRecord], None] | None
        ) = None,
        preserve_admitted: bool = False,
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
            if precondition is not None:
                precondition(connection, current)
            if preserve_admitted and current.execution_outcome == "admitted":
                execution_outcome = "admitted"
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
            precondition=self._require_send_preconditions,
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
            preserve_admitted=True,
        )

    def _validate_terminal_evidence(
        self,
        connection: sqlite3.Connection,
        record: DispatchAttemptRecord,
        evidence: dict[str, Any] | None,
        execution_outcome: str,
    ) -> None:
        if not isinstance(evidence, dict) or not evidence:
            raise InvalidInputError(
                "terminal observation requires non-empty attributable evidence",
                code="DISPATCH_TERMINAL_EVIDENCE_REQUIRED",
                stage="dispatch",
            )
        missing = [key for key in TERMINAL_EVIDENCE_KEYS if key not in evidence]
        if missing:
            raise InvalidInputError(
                f"terminal evidence is missing: {', '.join(missing)}",
                code="DISPATCH_TERMINAL_EVIDENCE_REQUIRED",
                stage="dispatch",
            )
        for key in TERMINAL_EVIDENCE_KEYS:
            value = evidence[key]
            if not isinstance(value, str) or not value:
                raise InvalidInputError(
                    f"terminal evidence {key} must be a non-empty string",
                    code="DISPATCH_TERMINAL_EVIDENCE_REQUIRED",
                    stage="dispatch",
                )
        if evidence["attempt_id"] != record.attempt_id:
            raise InvalidInputError(
                "terminal evidence belongs to a different dispatch attempt",
                code="DISPATCH_STALE_EVIDENCE",
                stage="dispatch",
            )
        if evidence["request_hash"] != record.request_hash:
            raise InvalidInputError(
                "terminal evidence belongs to a different request",
                code="DISPATCH_STALE_EVIDENCE",
                stage="dispatch",
            )
        if evidence["session_id"] != record.session_id:
            raise InvalidInputError(
                "terminal evidence belongs to a different session",
                code="DISPATCH_STALE_EVIDENCE",
                stage="dispatch",
            )
        if evidence["outcome"] != execution_outcome:
            raise InvalidInputError(
                "terminal evidence outcome does not match the observed outcome",
                code="DISPATCH_TERMINAL_OUTCOME_MISMATCH",
                stage="dispatch",
            )
        if execution_outcome not in TERMINAL_OUTCOMES:
            raise InvalidInputError(
                "terminal observation requires completed or failed outcome",
                code="DISPATCH_TERMINAL_OUTCOME",
                stage="dispatch",
            )
        prior = _json_object(record.prior_session_state_json, "prior session state")
        expected_prior = prior.get("last_turn_attempt_id")
        evidence_prior = evidence.get("prior_attempt_id")
        if expected_prior is None:
            if evidence_prior is not None:
                raise InvalidInputError(
                    "terminal evidence refers to an unexpected prior turn",
                    code="DISPATCH_STALE_EVIDENCE",
                    stage="dispatch",
                )
        elif evidence_prior != expected_prior:
            raise InvalidInputError(
                "terminal evidence does not match the stored prior-session baseline",
                code="DISPATCH_STALE_EVIDENCE",
                stage="dispatch",
            )
        stored_admission = _json_object(
            record.admission_identity_json, "admission identity"
        )
        if stored_admission:
            if (
                "admission_identity" not in evidence
                or evidence["admission_identity"] != stored_admission
            ):
                raise InvalidInputError(
                    "terminal evidence must carry the stored admission identity",
                    code="DISPATCH_STALE_EVIDENCE",
                    stage="dispatch",
                )
        elif (
            "admission_identity" in evidence
            and evidence["admission_identity"] != stored_admission
        ):
            raise InvalidInputError(
                "terminal evidence admission identity does not match",
                code="DISPATCH_STALE_EVIDENCE",
                stage="dispatch",
            )
        terminal_identity = evidence["terminal_observation_id"]
        rows = connection.execute(
            "SELECT attempt_id, result_json FROM dispatch_attempt "
            "WHERE attempt_id <> ?",
            (record.attempt_id,),
        ).fetchall()
        for row in rows:
            raw = row["result_json"]
            if raw is None:
                continue
            try:
                payload = json.loads(str(raw))
            except json.JSONDecodeError:
                continue
            if _payload_has_terminal_identity(payload, terminal_identity):
                raise InvalidInputError(
                    "terminal observation identity was already recorded",
                    code="DISPATCH_STALE_EVIDENCE",
                    stage="dispatch",
                )

    def observe_admission(
        self,
        attempt_id: str,
        *,
        http_status: int | None = None,
        result: Any = None,
        evidence: dict[str, Any] | None = None,
    ) -> DispatchAttemptRecord:
        validate_id(attempt_id, "dsp")
        if http_status is not None and not (100 <= http_status <= 599):
            raise InvalidInputError(
                "HTTP status must be between 100 and 599",
                code="DISPATCH_HTTP_STATUS",
                stage="dispatch",
            )
        if http_status is not None and not (200 <= http_status <= 299):
            raise InvalidInputError(
                "only a successful HTTP response can establish admission",
                code="DISPATCH_ADMISSION_HTTP",
                stage="dispatch",
            )
        record = self.get_dispatch_attempt(attempt_id)
        if evidence is not None:
            if not isinstance(evidence, dict):
                raise InvalidInputError(
                    "admission evidence must be an object",
                    code="DISPATCH_EVIDENCE",
                    stage="dispatch",
                )
            missing = [
                key
                for key in ("attempt_id", "request_hash", "session_id")
                if key not in evidence
            ]
            if missing:
                raise InvalidInputError(
                    "admission evidence is missing current-attempt correlation",
                    code="DISPATCH_ADMISSION_EVIDENCE_REQUIRED",
                    stage="dispatch",
                )
            for key in ("attempt_id", "request_hash", "session_id"):
                if evidence[key] != getattr(record, key):
                    raise InvalidInputError(
                        "admission evidence does not identify this attempt",
                        code="DISPATCH_STALE_EVIDENCE",
                        stage="dispatch",
                    )
        elif http_status is None:
            raise InvalidInputError(
                "admission without a stored HTTP response requires "
                "explicit current-attempt evidence",
                code="DISPATCH_ADMISSION_EVIDENCE_REQUIRED",
                stage="dispatch",
            )
        payload: dict[str, Any] | None = None
        if result is not None or evidence is not None:
            payload = {}
            if result is not None:
                payload["result"] = result
            if evidence is not None:
                payload["evidence"] = evidence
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
            if current.phase != "potentially_sent":
                raise InvalidInputError(
                    f"admission cannot be recorded from phase {current.phase}",
                    code="DISPATCH_INVALID_TRANSITION",
                    stage="dispatch",
                )
            updated = connection.execute(
                "UPDATE dispatch_attempt SET execution_outcome = 'admitted', "
                "observed_at = ?, http_status = COALESCE(?, http_status), "
                "result_json = COALESCE(?, result_json) "
                "WHERE attempt_id = ? AND phase = 'potentially_sent'",
                (
                    now_ms(),
                    http_status,
                    _json(payload) if payload is not None else None,
                    attempt_id,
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

    def observe_terminal(
        self,
        attempt_id: str,
        *,
        execution_outcome: str,
        http_status: int | None = None,
        result: Any = None,
        evidence: dict[str, Any] | None = None,
    ) -> DispatchAttemptRecord:
        if execution_outcome not in TERMINAL_OUTCOMES:
            raise InvalidInputError(
                "terminal observation requires completed or failed outcome",
                code="DISPATCH_TERMINAL_OUTCOME",
                stage="dispatch",
            )
        record = self.get_dispatch_attempt(attempt_id)
        payload: dict[str, Any] = {}
        if record.result_json is not None:
            try:
                payload["prior_result"] = json.loads(record.result_json)
            except json.JSONDecodeError:
                payload["prior_result"] = record.result_json
        if result is not None:
            payload["result"] = result
        payload["evidence"] = evidence
        return self._transition_attempt(
            attempt_id,
            allowed_from=frozenset({"potentially_sent", "ambiguous"}),
            new_phase="terminal_observed",
            execution_outcome=execution_outcome,
            observed=True,
            http_status=http_status,
            result=payload,
            precondition=lambda connection, current: self._validate_terminal_evidence(
                connection, current, evidence, execution_outcome
            ),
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
        with self.database.read_connection() as connection:
            return self._require_send_preconditions(connection, record)

    # V03 repository identity, Git work records, and checkpoint promotion ---

    def create_repository_identity(
        self,
        project_id: str,
        *,
        root_commit: str,
        remote_fingerprint: str,
        object_format: str,
        fingerprint_json: str | dict[str, Any],
        first_seen_path: str,
        current_path: str,
        repository_id: str | None = None,
        verified_at: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> RepositoryIdentityRecord:
        validate_id(project_id, "prj")
        _git_sha(root_commit, "repository root commit")
        validate_sha256(remote_fingerprint)
        if object_format not in {"sha1", "sha256"}:
            raise InvalidInputError(
                f"unsupported repository object format: {object_format}",
                code="REPOSITORY_OBJECT_FORMAT",
                stage="repository",
            )
        fingerprint = (
            canonical_json(fingerprint_json)
            if isinstance(fingerprint_json, dict)
            else fingerprint_json
        )
        if not isinstance(fingerprint, str) or not fingerprint:
            raise InvalidInputError(
                "repository fingerprint must be canonical JSON",
                code="REPOSITORY_FINGERPRINT",
                stage="repository",
            )
        for value, label in (
            (first_seen_path, "repository first path"),
            (current_path, "repository current path"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="REPOSITORY_PATH",
                    stage="repository",
                )
        identifier = (
            new_id("repo")
            if repository_id is None
            else validate_id(repository_id, "repo")
        )
        timestamp = now_ms() if verified_at is None else int(verified_at)

        def execute(
            connection_: sqlite3.Connection,
        ) -> RepositoryIdentityRecord:
            existing = connection_.execute(
                "SELECT * FROM repository_identity WHERE project_id = ?",
                (project_id,),
            ).fetchone()
            if existing is not None:
                current = _repository_identity(existing)
                if (
                    current.root_commit != root_commit
                    or current.fingerprint_json != fingerprint
                ):
                    raise SecurityFailure(
                        "project repository identity changed or is ambiguous",
                        code="REPOSITORY_IDENTITY_MISMATCH",
                        stage="repository",
                        next_action="re-register only through an authorized identity change",
                    )
                connection_.execute(
                    "UPDATE repository_identity SET current_path = ?, verified_at = ? "
                    "WHERE repository_id = ?",
                    (current_path, timestamp, current.repository_id),
                )
                row = connection_.execute(
                    "SELECT * FROM repository_identity WHERE repository_id = ?",
                    (current.repository_id,),
                ).fetchone()
                return _repository_identity(row)
            try:
                connection_.execute(
                    "INSERT INTO repository_identity(repository_id, project_id, "
                    "root_commit, remote_fingerprint, object_format, "
                    "fingerprint_json, first_seen_path, current_path, verified_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        project_id,
                        root_commit,
                        remote_fingerprint,
                        object_format,
                        fingerprint,
                        first_seen_path,
                        current_path,
                        timestamp,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "repository identity could not be persisted",
                    code="REPOSITORY_IDENTITY_CONFLICT",
                    stage="repository",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM repository_identity WHERE repository_id = ?",
                (identifier,),
            ).fetchone()
            return _repository_identity(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_repository_identity(self, project_id: str) -> RepositoryIdentityRecord:
        validate_id(project_id, "prj")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM repository_identity WHERE project_id = ?",
                (project_id,),
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"repository identity is not registered for project {project_id}",
                code="REPOSITORY_UNKNOWN",
                stage="repository",
            )
        return _repository_identity(row)

    def record_project_path(
        self,
        project_id: str,
        *,
        path: str,
        canonical_path: str,
        integration_branch: str | None = None,
        is_primary: bool = True,
        status: str = "active",
        last_verified_at: int | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> ProjectPathRecord:
        validate_id(project_id, "prj")
        for value, label in (
            (path, "project path"),
            (canonical_path, "canonical path"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="PROJECT_PATH",
                    stage="repository",
                )
        if not isinstance(status, str) or not status.strip():
            raise InvalidInputError(
                "project path status must be non-empty",
                code="PROJECT_PATH",
                stage="repository",
            )
        timestamp = now_ms() if last_verified_at is None else int(last_verified_at)

        def execute(connection_: sqlite3.Connection) -> ProjectPathRecord:
            existing = connection_.execute(
                "SELECT * FROM project_path WHERE project_id = ? "
                "AND canonical_path = ?",
                (project_id, canonical_path),
            ).fetchone()
            if existing is not None:
                connection_.execute(
                    "UPDATE project_path SET path = ?, is_primary = ?, "
                    "last_verified_at = ?, status = ?, "
                    "integration_branch = COALESCE(?, integration_branch) "
                    "WHERE project_path_id = ?",
                    (
                        path,
                        int(bool(is_primary)),
                        timestamp,
                        status,
                        integration_branch,
                        str(existing["project_path_id"]),
                    ),
                )
                row = connection_.execute(
                    "SELECT * FROM project_path WHERE project_path_id = ?",
                    (str(existing["project_path_id"]),),
                ).fetchone()
                return _project_path(row)
            if is_primary:
                connection_.execute(
                    "UPDATE project_path SET is_primary = 0 WHERE project_id = ?",
                    (project_id,),
                )
            identifier = new_id("repo")
            try:
                connection_.execute(
                    "INSERT INTO project_path(project_path_id, project_id, path, "
                    "canonical_path, is_primary, last_verified_at, status, integration_branch) "
                    "VALUES (?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        project_id,
                        path,
                        canonical_path,
                        int(bool(is_primary)),
                        timestamp,
                        status,
                        integration_branch,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "project path could not be persisted",
                    code="PROJECT_PATH_CONFLICT",
                    stage="repository",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM project_path WHERE project_path_id = ?",
                (identifier,),
            ).fetchone()
            return _project_path(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def list_project_paths(self, project_id: str) -> list[ProjectPathRecord]:
        validate_id(project_id, "prj")
        with self.database.read_connection() as connection:
            rows = connection.execute(
                "SELECT * FROM project_path WHERE project_id = ? "
                "ORDER BY is_primary DESC, canonical_path",
                (project_id,),
            ).fetchall()
        return [_project_path(row) for row in rows]

    def create_contract_version(
        self,
        project_id: str,
        *,
        source_path: str,
        content_hash: str,
        version: str,
        status: str = "draft",
        approved_by: str | None = None,
        approved_at: int | None = None,
        contract_id: str | None = None,
        content_artifact_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> ContractVersionRecord:
        validate_id(project_id, "prj")
        validate_sha256(content_hash)
        for value, label in (
            (source_path, "contract source path"),
            (version, "contract version"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="CONTRACT_IDENTITY",
                    stage="repository",
                )
        if status not in {"draft", "approved", "superseded"}:
            raise InvalidInputError(
                f"unsupported contract status: {status}",
                code="CONTRACT_STATUS",
                stage="repository",
            )
        if status == "approved" and (
            not isinstance(approved_by, str)
            or not approved_by.strip()
            or approved_at is None
        ):
            raise InvalidInputError(
                "an approved contract requires explicit approval authority and time",
                code="CONTRACT_APPROVAL",
                stage="repository",
            )
        identifier = (
            new_opaque_id()
            if contract_id is None
            else validate_opaque_identity(contract_id, label="contract identity")
        )

        def execute(connection_: sqlite3.Connection) -> ContractVersionRecord:
            try:
                connection_.execute(
                    "INSERT INTO contract_version(contract_id, project_id, "
                    "source_path, content_hash, version, status, approved_by, "
                    "approved_at, content_artifact_id) VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        project_id,
                        source_path,
                        content_hash,
                        version,
                        status,
                        approved_by,
                        approved_at,
                        content_artifact_id,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "contract version could not be persisted",
                    code="CONTRACT_VERSION_CONFLICT",
                    stage="repository",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM contract_version WHERE contract_id = ?",
                (identifier,),
            ).fetchone()
            return _contract(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_contract_version(self, contract_id: str) -> ContractVersionRecord:
        validate_opaque_identity(contract_id, label="contract identity")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM contract_version WHERE contract_id = ?",
                (contract_id,),
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"contract version does not exist: {contract_id}",
                code="CONTRACT_UNKNOWN",
                stage="repository",
            )
        return _contract(row)

    def create_batch(
        self,
        run_id: str,
        *,
        start_upstream: str,
        end_upstream: str,
        selection_reason: str,
        status: str = "selected",
        batch_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> BatchRecord:
        validate_id(run_id, "run")
        _git_sha(start_upstream, "batch start upstream")
        _git_sha(end_upstream, "batch end upstream")
        if selection_reason not in {
            "target_selected",
            "assignment_decomposition",
            "earlier_endpoint_selected",
        }:
            raise InvalidInputError(
                f"unsupported batch selection reason: {selection_reason}",
                code="BATCH_SELECTION",
                stage="git",
            )
        if not isinstance(status, str) or not status.strip():
            raise InvalidInputError(
                "batch status must be non-empty",
                code="BATCH_STATUS",
                stage="git",
            )
        identifier = new_id("bat") if batch_id is None else validate_id(batch_id, "bat")

        def execute(connection_: sqlite3.Connection) -> BatchRecord:
            if connection_.execute(
                "SELECT run_id FROM run WHERE run_id = ?", (run_id,)
            ).fetchone() is None:
                raise InvalidInputError(
                    f"run does not exist: {run_id}",
                    code="RUN_UNKNOWN",
                    stage="git",
                )
            try:
                connection_.execute(
                    "INSERT INTO batch(batch_id, run_id, start_upstream, "
                    "end_upstream, selection_reason, status, candidate_id, "
                    "created_at) VALUES (?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        run_id,
                        start_upstream,
                        end_upstream,
                        selection_reason,
                        status,
                        None,
                        now_ms(),
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "batch could not be persisted",
                    code="BATCH_INSERT_FAILED",
                    stage="git",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM batch WHERE batch_id = ?", (identifier,)
            ).fetchone()
            return _batch(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_batch(self, batch_id: str) -> BatchRecord:
        validate_id(batch_id, "bat")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM batch WHERE batch_id = ?", (batch_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"batch does not exist: {batch_id}",
                code="BATCH_UNKNOWN",
                stage="git",
            )
        return _batch(row)

    def set_batch_status(
        self,
        batch_id: str,
        status: str,
        *,
        candidate_id: str | None = None,
    ) -> BatchRecord:
        validate_id(batch_id, "bat")
        if not isinstance(status, str) or not status.strip():
            raise InvalidInputError(
                "batch status must be non-empty",
                code="BATCH_STATUS",
                stage="git",
            )
        if candidate_id is not None:
            validate_id(candidate_id, "cand")
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE batch SET status = ?, "
                "candidate_id = COALESCE(?, candidate_id) WHERE batch_id = ?",
                (status, candidate_id, batch_id),
            )
            row = connection.execute(
                "SELECT * FROM batch WHERE batch_id = ?", (batch_id,)
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"batch does not exist: {batch_id}",
                    code="BATCH_UNKNOWN",
                    stage="git",
                )
            return _batch(row)

    def create_draft_state(
        self,
        run_id: str,
        batch_id: str,
        *,
        kind: str,
        base_checkpoint_id: str,
        head_sha: str,
        branch: str,
        rebase_state: str,
        conflict_paths: list[str] | tuple[str, ...],
        index_state: dict[str, Any],
        worktree_manifest_artifact_id: str,
        status: str = "captured",
        draft_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> DraftStateRecord:
        validate_id(run_id, "run")
        validate_id(batch_id, "bat")
        validate_id(base_checkpoint_id, "chk")
        _git_sha(head_sha, "draft head")
        if kind not in {"rebase_conflict", "semantic_repair", "precommit"}:
            raise InvalidInputError(
                f"unsupported draft kind: {kind}",
                code="DRAFT_KIND",
                stage="git",
            )
        for value, label in (
            (branch, "draft branch"),
            (rebase_state, "draft rebase state"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="DRAFT_IDENTITY",
                    stage="git",
                )
        if not isinstance(conflict_paths, (list, tuple)) or not all(
            isinstance(path, str) and path for path in conflict_paths
        ):
            raise InvalidInputError(
                "draft conflict paths must be non-empty strings",
                code="DRAFT_CONFLICT_PATHS",
                stage="git",
            )
        validate_id(worktree_manifest_artifact_id, "art")
        identifier = (
            new_id("draft") if draft_id is None else validate_id(draft_id, "draft")
        )

        def execute(connection_: sqlite3.Connection) -> DraftStateRecord:
            try:
                connection_.execute(
                    "INSERT INTO draft_state(draft_id, run_id, batch_id, kind, "
                    "base_checkpoint_id, head_sha, branch, rebase_state, "
                    "conflict_paths_json, index_state_json, "
                    "worktree_manifest_artifact_id, status, superseded_by, "
                    "created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        run_id,
                        batch_id,
                        kind,
                        base_checkpoint_id,
                        head_sha,
                        branch,
                        rebase_state,
                        _json(list(conflict_paths)),
                        _json(index_state),
                        worktree_manifest_artifact_id,
                        status,
                        None,
                        now_ms(),
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "draft state could not be persisted",
                    code="DRAFT_INSERT_FAILED",
                    stage="git",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM draft_state WHERE draft_id = ?", (identifier,)
            ).fetchone()
            return _draft(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_draft_state(self, draft_id: str) -> DraftStateRecord:
        validate_id(draft_id, "draft")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM draft_state WHERE draft_id = ?", (draft_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"draft state does not exist: {draft_id}",
                code="DRAFT_UNKNOWN",
                stage="git",
            )
        return _draft(row)

    def set_draft_status(
        self,
        draft_id: str,
        status: str,
        *,
        superseded_by: str | None = None,
    ) -> DraftStateRecord:
        validate_id(draft_id, "draft")
        if superseded_by is not None:
            validate_id(superseded_by, "draft")
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE draft_state SET status = ?, "
                "superseded_by = COALESCE(?, superseded_by) WHERE draft_id = ?",
                (status, superseded_by, draft_id),
            )
            row = connection.execute(
                "SELECT * FROM draft_state WHERE draft_id = ?", (draft_id,)
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"draft state does not exist: {draft_id}",
                    code="DRAFT_UNKNOWN",
                    stage="git",
                )
            return _draft(row)

    def create_candidate(
        self,
        run_id: str,
        *,
        upstream_sha: str,
        acceptance_kind: str,
        head_sha: str,
        tree_sha: str,
        branch: str,
        untracked_manifest: dict[str, Any] | list[Any] | None = None,
        batch_id: str | None = None,
        base_checkpoint_id: str | None = None,
        draft_id: str | None = None,
        status: str = "committed",
        candidate_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> CandidateRecord:
        validate_id(run_id, "run")
        _git_sha(upstream_sha, "candidate upstream")
        _git_sha(head_sha, "candidate head")
        _git_sha(tree_sha, "candidate tree")
        if acceptance_kind not in {"initial", "migration"}:
            raise InvalidInputError(
                f"unsupported acceptance kind: {acceptance_kind}",
                code="CANDIDATE_ACCEPTANCE_KIND",
                stage="git",
            )
        if acceptance_kind == "initial":
            if batch_id is not None or base_checkpoint_id is not None:
                raise InvalidInputError(
                    "initial candidate must not have a batch or accepted base",
                    code="CANDIDATE_INITIAL_BASE",
                    stage="git",
                )
        else:
            if batch_id is None or base_checkpoint_id is None:
                raise InvalidInputError(
                    "migration candidate requires a batch and accepted base",
                    code="CANDIDATE_BASE_REQUIRED",
                    stage="git",
                )
            validate_id(batch_id, "bat")
            validate_id(base_checkpoint_id, "chk")
        if draft_id is not None:
            validate_id(draft_id, "draft")
        for value, label in (
            (branch, "candidate branch"),
            (status, "candidate status"),
        ):
            if not isinstance(value, str) or not value.strip():
                raise InvalidInputError(
                    f"{label} must be non-empty",
                    code="CANDIDATE_IDENTITY",
                    stage="git",
                )
        identifier = (
            new_id("cand")
            if candidate_id is None
            else validate_id(candidate_id, "cand")
        )
        manifest = {} if untracked_manifest is None else untracked_manifest

        def execute(connection_: sqlite3.Connection) -> CandidateRecord:
            try:
                connection_.execute(
                    "INSERT INTO candidate(candidate_id, run_id, batch_id, "
                    "upstream_sha, acceptance_kind, base_checkpoint_id, draft_id, "
                    "head_sha, tree_sha, branch, status, "
                    "untracked_manifest_json, created_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        run_id,
                        batch_id,
                        upstream_sha,
                        acceptance_kind,
                        base_checkpoint_id,
                        draft_id,
                        head_sha,
                        tree_sha,
                        branch,
                        status,
                        _json(manifest),
                        now_ms(),
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "candidate could not be persisted",
                    code="CANDIDATE_INSERT_FAILED",
                    stage="git",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM candidate WHERE candidate_id = ?", (identifier,)
            ).fetchone()
            return _candidate(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_candidate(self, candidate_id: str) -> CandidateRecord:
        validate_id(candidate_id, "cand")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM candidate WHERE candidate_id = ?", (candidate_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"candidate does not exist: {candidate_id}",
                code="CANDIDATE_UNKNOWN",
                stage="git",
            )
        return _candidate(row)

    def get_checkpoint(self, checkpoint_id: str) -> CheckpointRecord:
        validate_id(checkpoint_id, "chk")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM checkpoint WHERE checkpoint_id = ?",
                (checkpoint_id,),
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"checkpoint does not exist: {checkpoint_id}",
                code="CHECKPOINT_UNKNOWN",
                stage="git",
            )
        return _checkpoint(row)

    def project_has_real_checkpoint(
        self, project_id: str, *, except_candidate: str | None = None
    ) -> bool:
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM checkpoint c JOIN checkpoint_promotion p "
                "ON p.checkpoint_id = c.checkpoint_id "
                "WHERE c.project_id = ? AND p.state IN ('committed','accepted') "
                "AND p.candidate_id != COALESCE(?, '') "
                "AND c.ref_name LIKE 'refs/forksync/checkpoints/%' LIMIT 1",
                (project_id, except_candidate),
            ).fetchone()
        return row is not None

    def bind_start_checkpoint(self, run_id: str, checkpoint_id: str) -> RunRecord:
        with self.database.transaction() as connection:
            updated = connection.execute(
                "UPDATE run SET start_checkpoint_id = ? WHERE run_id = ? "
                "AND ended_at IS NULL AND (start_checkpoint_id IS NULL "
                "OR start_checkpoint_id = ?) AND EXISTS ("
                "SELECT 1 FROM checkpoint c JOIN checkpoint_promotion p "
                "ON p.checkpoint_id = c.checkpoint_id "
                "WHERE c.checkpoint_id = ? AND c.project_id = run.project_id "
                "AND p.state = 'accepted' "
                "AND c.ref_name LIKE 'refs/forksync/checkpoints/%')",
                (checkpoint_id, run_id, checkpoint_id, checkpoint_id),
            )
            if updated.rowcount != 1:
                raise InvalidInputError(
                    "starting checkpoint is not an accepted checkpoint authorized for this run",
                    code="RUN_START_CHECKPOINT",
                    stage="repository",
                )
            return _run(connection.execute(
                "SELECT * FROM run WHERE run_id = ?", (run_id,)
            ).fetchone())

    def find_accepted_checkpoint_for_run(
        self, run_id: str
    ) -> CheckpointRecord | None:
        validate_id(run_id, "run")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM checkpoint WHERE run_id = ? "
                "ORDER BY created_at DESC, rowid DESC LIMIT 1",
                (run_id,),
            ).fetchone()
        return None if row is None else _checkpoint(row)

    def create_checkpoint_promotion(
        self,
        run_id: str,
        candidate_id: str,
        *,
        state: str,
        eligibility: dict[str, Any],
        expected_old_ref: str | None,
        new_ref: str,
        intent: dict[str, Any],
        observed: dict[str, Any] | None = None,
        checkpoint_id: str | None = None,
        promotion_id: str | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> CheckpointPromotionRecord:
        validate_id(run_id, "run")
        validate_id(candidate_id, "cand")
        if state not in {
            "eligible",
            "intent",
            "ref_created",
            "committed",
            "accepted",
            "failed",
            "ambiguous",
        }:
            raise InvalidInputError(
                f"unsupported promotion state: {state}",
                code="PROMOTION_STATE",
                stage="promotion",
            )
        if checkpoint_id is not None:
            validate_id(checkpoint_id, "chk")
        if not isinstance(new_ref, str) or not new_ref.startswith("refs/"):
            raise InvalidInputError(
                "promotion target must be an explicit fully qualified ref",
                code="PROMOTION_REF",
                stage="promotion",
            )
        identifier = (
            new_id("prom")
            if promotion_id is None
            else validate_id(promotion_id, "prom")
        )
        timestamp = now_ms()

        def execute(connection_: sqlite3.Connection) -> CheckpointPromotionRecord:
            try:
                connection_.execute(
                    "INSERT INTO checkpoint_promotion(promotion_id, run_id, "
                    "candidate_id, checkpoint_id, state, eligibility_json, "
                    "expected_old_ref, new_ref, intent_json, observed_json, "
                    "created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        run_id,
                        candidate_id,
                        checkpoint_id,
                        state,
                        _json(eligibility),
                        expected_old_ref,
                        new_ref,
                        _json(intent),
                        _json(observed) if observed is not None else None,
                        timestamp,
                        timestamp,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "checkpoint promotion could not be persisted",
                    code="PROMOTION_INSERT_FAILED",
                    stage="promotion",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM checkpoint_promotion WHERE promotion_id = ?",
                (identifier,),
            ).fetchone()
            return _promotion(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get_checkpoint_promotion(
        self, promotion_id: str
    ) -> CheckpointPromotionRecord:
        validate_id(promotion_id, "prom")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM checkpoint_promotion WHERE promotion_id = ?",
                (promotion_id,),
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"checkpoint promotion does not exist: {promotion_id}",
                code="PROMOTION_UNKNOWN",
                stage="promotion",
            )
        return _promotion(row)

    def find_promotion_for_candidate(
        self, candidate_id: str
    ) -> CheckpointPromotionRecord | None:
        validate_id(candidate_id, "cand")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM checkpoint_promotion WHERE candidate_id = ?",
                (candidate_id,),
            ).fetchone()
        return None if row is None else _promotion(row)

    def list_checkpoint_promotions(
        self, run_id: str
    ) -> list[CheckpointPromotionRecord]:
        validate_id(run_id, "run")
        with self.database.read_connection() as connection:
            rows = connection.execute(
                "SELECT * FROM checkpoint_promotion WHERE run_id = ? "
                "ORDER BY created_at, rowid",
                (run_id,),
            ).fetchall()
        return [_promotion(row) for row in rows]

    def update_checkpoint_promotion(
        self,
        promotion_id: str,
        *,
        state: str,
        expected_old_ref: str | None = None,
        intent: dict[str, Any] | None = None,
        observed: dict[str, Any] | None = None,
        checkpoint_id: str | None = None,
    ) -> CheckpointPromotionRecord:
        validate_id(promotion_id, "prom")
        if state not in {
            "eligible",
            "intent",
            "ref_created",
            "committed",
            "accepted",
            "failed",
            "ambiguous",
        }:
            raise InvalidInputError(
                f"unsupported promotion state: {state}",
                code="PROMOTION_STATE",
                stage="promotion",
            )
        with self.database.transaction() as connection:
            connection.execute(
                "UPDATE checkpoint_promotion SET state = ?, "
                "expected_old_ref = COALESCE(?, expected_old_ref), "
                "intent_json = COALESCE(?, intent_json), "
                "observed_json = COALESCE(?, observed_json), "
                "checkpoint_id = COALESCE(?, checkpoint_id), updated_at = ? "
                "WHERE promotion_id = ?",
                (
                    state,
                    expected_old_ref,
                    _json(intent) if intent is not None else None,
                    _json(observed) if observed is not None else None,
                    checkpoint_id,
                    now_ms(),
                    promotion_id,
                ),
            )
            row = connection.execute(
                "SELECT * FROM checkpoint_promotion WHERE promotion_id = ?",
                (promotion_id,),
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"checkpoint promotion does not exist: {promotion_id}",
                    code="PROMOTION_UNKNOWN",
                    stage="promotion",
                )
            return _promotion(row)

    def commit_promotion_checkpoint(
        self,
        promotion_id: str,
        *,
        project_id: str,
        acceptance_kind: str,
        parent_checkpoint_id: str | None,
        upstream_sha: str,
        fork_sha: str,
        tree_sha: str,
        contract_id: str,
        execution_profile_id: str,
        validation_bundle_id: str | None,
        review_bundle_id: str | None,
        ref_name: str,
        checkpoint_id: str | None = None,
    ) -> tuple[CheckpointRecord, CheckpointPromotionRecord]:
        """Insert the checkpoint and mark the promotion committed atomically."""

        validate_id(promotion_id, "prom")
        validate_id(project_id, "prj")
        _git_sha(upstream_sha, "checkpoint upstream")
        _git_sha(fork_sha, "checkpoint fork")
        _git_sha(tree_sha, "checkpoint tree")
        if acceptance_kind not in {"initial", "migration"}:
            raise InvalidInputError(
                f"unsupported checkpoint acceptance kind: {acceptance_kind}",
                code="CHECKPOINT_ACCEPTANCE_KIND",
                stage="promotion",
            )
        if acceptance_kind == "initial" and parent_checkpoint_id is not None:
            raise InvalidInputError(
                "initial checkpoint cannot have a parent",
                code="CHECKPOINT_INITIAL_PARENT",
                stage="promotion",
            )
        if acceptance_kind == "migration" and parent_checkpoint_id is None:
            raise InvalidInputError(
                "migration checkpoint requires an accepted parent",
                code="CHECKPOINT_PARENT_REQUIRED",
                stage="promotion",
            )
        if parent_checkpoint_id is not None:
            validate_id(parent_checkpoint_id, "chk")
        validate_opaque_identity(contract_id, label="contract identity")
        validate_opaque_identity(
            execution_profile_id, label="execution profile identity"
        )
        identifier = (
            new_id("chk")
            if checkpoint_id is None
            else validate_id(checkpoint_id, "chk")
        )

        with self.database.transaction() as connection:
            promotion_row = connection.execute(
                "SELECT * FROM checkpoint_promotion WHERE promotion_id = ?",
                (promotion_id,),
            ).fetchone()
            if promotion_row is None:
                raise InvalidInputError(
                    f"checkpoint promotion does not exist: {promotion_id}",
                    code="PROMOTION_UNKNOWN",
                    stage="promotion",
                )
            promotion = _promotion(promotion_row)
            if promotion.state not in {
                "eligible",
                "intent",
                "ref_created",
                "ambiguous",
            }:
                raise InvalidInputError(
                    f"promotion state {promotion.state} cannot commit a checkpoint",
                    code="PROMOTION_STATE",
                    stage="promotion",
                )
            contract_row = connection.execute(
                "SELECT * FROM contract_version WHERE contract_id = ?",
                (contract_id,),
            ).fetchone()
            if contract_row is None:
                raise InvalidInputError(
                    f"contract version does not exist: {contract_id}",
                    code="CONTRACT_UNKNOWN",
                    stage="promotion",
                )
            if str(contract_row["status"]) != "approved":
                raise SecurityFailure(
                    "only an approved contract can authorize acceptance",
                    code="CHECKPOINT_CONTRACT_NOT_APPROVED",
                    stage="promotion",
                )
            if contract_row["project_id"] != project_id:
                raise SecurityFailure(
                    "checkpoint contract belongs to a different project",
                    code="CHECKPOINT_CONTRACT_PROJECT",
                    stage="promotion",
                )
            try:
                connection.execute(
                    "INSERT INTO checkpoint(checkpoint_id, project_id, run_id, "
                    "acceptance_kind, parent_checkpoint_id, upstream_sha, "
                    "fork_sha, tree_sha, contract_id, execution_profile_id, "
                    "validation_bundle_id, review_bundle_id, ref_name, created_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        project_id,
                        promotion.run_id,
                        acceptance_kind,
                        parent_checkpoint_id,
                        upstream_sha,
                        fork_sha,
                        tree_sha,
                        contract_id,
                        execution_profile_id,
                        validation_bundle_id,
                        review_bundle_id,
                        ref_name,
                        now_ms(),
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "checkpoint could not be persisted",
                    code="CHECKPOINT_INSERT_FAILED",
                    stage="promotion",
                ) from exc
            connection.execute(
                "UPDATE checkpoint_promotion SET state = 'committed', "
                "checkpoint_id = ?, updated_at = ? WHERE promotion_id = ? "
                "AND state IN ('eligible','intent','ref_created','ambiguous')",
                (identifier, now_ms(), promotion_id),
            )
            if ref_name.startswith("refs/forksync/fixture-checkpoints/"):
                connection.execute(
                    "UPDATE run SET start_checkpoint_id = COALESCE("
                    "start_checkpoint_id, ?) WHERE run_id = ?",
                    (identifier, promotion.run_id),
                )
            checkpoint_row = connection.execute(
                "SELECT * FROM checkpoint WHERE checkpoint_id = ?", (identifier,)
            ).fetchone()
            refreshed = connection.execute(
                "SELECT * FROM checkpoint_promotion WHERE promotion_id = ?",
                (promotion_id,),
            ).fetchone()
            return _checkpoint(checkpoint_row), _promotion(refreshed)
