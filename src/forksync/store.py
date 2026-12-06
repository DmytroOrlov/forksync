"""Compact durable operational state and the canonical repository lock.

SQLite stores only controller state: authority, checkpoint, run/endpoint
attempts, retained provisional anchors, assignment/native-turn identity,
obligations/findings/progress, exact candidates and evidence, and one pending
external effect.  Git remains the owner of source and draft content.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import math
import os
import re
import sqlite3
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

from .git_engine import (
    CommitObservation,
    DraftResult,
    GitRepository,
    OperationAuthority,
    PreparedWorkspaceCommit,
    RepositoryLayout,
    RetentionRef,
    decode_path,
    encode_path,
    inspect_repository_layout,
)
from .outcomes import ForksyncError, Hold, SecurityViolation

SCHEMA_COMPONENT = "forksync-store"
SCHEMA_VERSION = 2
LOCK_DIRECTORY = "forksync"
LOCK_FILE_NAME = "controller.lock"
PROMOTION_KIND = "accepted_ref_cas"
BRANCH_KIND = "branch_activation"
PROVISIONAL_KIND = "provisional_commit"
DRAFT_KIND = "draft_preparation"
CANDIDATE_KIND = "final_candidate"
CANDIDATE_ADOPTION_KIND = "candidate_adoption"
INITIAL_CANDIDATE_KIND = "initial_candidate"
TURN_KIND = "model_turn"
ORIGINAL_RESTORE_KIND = "original_branch_restore"
ROLLBACK_KIND = "rollback"
ACCEPTED_REF_PREFIX = "refs/forksync/accepted/"
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")

def _schema_objects(script: str) -> dict[tuple[str, str], str]:
    connection = sqlite3.connect(":memory:")
    try:
        connection.executescript(script)
        rows = connection.execute(
            "SELECT type, name, sql FROM sqlite_master "
            "WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
        ).fetchall()
    finally:
        connection.close()
    return {
        (str(row[0]), str(row[1])): " ".join(str(row[2]).split())
        for row in rows
    }


_SCHEMA_SQL = """
CREATE TABLE store_schema (component TEXT PRIMARY KEY, version INTEGER NOT NULL);
INSERT INTO store_schema(component, version) VALUES ('forksync-store', 2);
CREATE TABLE project (project_id TEXT PRIMARY KEY, checkout_path TEXT NOT NULL UNIQUE, git_dir TEXT NOT NULL, common_dir TEXT NOT NULL, common_dev INTEGER NOT NULL, common_ino INTEGER NOT NULL, object_format TEXT NOT NULL, accepted_upstream_commit TEXT NOT NULL, accepted_fork_commit TEXT NOT NULL, authority_json TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE run (run_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(project_id), accepted_checkpoint_id TEXT REFERENCES checkpoint(checkpoint_id), base_upstream_commit TEXT NOT NULL, base_fork_commit TEXT NOT NULL, pinned_target_commit TEXT NOT NULL, original_branch TEXT NOT NULL, original_head_commit TEXT NOT NULL, frozen_authority_json TEXT NOT NULL, status TEXT NOT NULL, limits_json TEXT NOT NULL, consumption_json TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE checkpoint (checkpoint_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(project_id), run_id TEXT NOT NULL, parent_checkpoint_id TEXT REFERENCES checkpoint(checkpoint_id), operation_id TEXT UNIQUE, acceptance_kind TEXT NOT NULL, prior_upstream_commit TEXT NOT NULL, prior_fork_commit TEXT NOT NULL, upstream_commit TEXT NOT NULL, fork_commit TEXT NOT NULL, selected_endpoint_commit TEXT NOT NULL, candidate_commit TEXT NOT NULL, candidate_tree TEXT NOT NULL, authority_json TEXT NOT NULL, contract_sha256 TEXT NOT NULL, keepers_sha256 TEXT NOT NULL, seams_sha256 TEXT NOT NULL, profile_identity_json TEXT NOT NULL, constitution_version TEXT NOT NULL, validation_json TEXT NOT NULL, review_json TEXT NOT NULL, accepted_ref TEXT NOT NULL, accepted_at TEXT NOT NULL);
CREATE TABLE endpoint_attempt (attempt_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES run(run_id), endpoint_commit TEXT NOT NULL, ultimate_target_commit TEXT NOT NULL, status TEXT NOT NULL, draft_tree TEXT, draft_evidence_json TEXT, initial_provisional_commit TEXT, last_safe_provisional_commit TEXT, integration_branch TEXT, retention_json TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE provisional_anchor (anchor_id TEXT PRIMARY KEY, attempt_id TEXT NOT NULL REFERENCES endpoint_attempt(attempt_id), sequence INTEGER NOT NULL, commit_id TEXT NOT NULL, tree_id TEXT NOT NULL, parent_commit TEXT NOT NULL, assignment_id TEXT, changed_paths_json TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(attempt_id, sequence), UNIQUE(attempt_id, commit_id));
CREATE TABLE assignment (assignment_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES run(run_id), attempt_id TEXT NOT NULL REFERENCES endpoint_attempt(attempt_id), scope_json TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE native_turn (turn_id TEXT PRIMARY KEY, owner_kind TEXT NOT NULL CHECK(owner_kind IN ('assignment','planning','review')), owner_id TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('planning','implementation','review')), assignment_id TEXT REFERENCES assignment(assignment_id), attempt_id TEXT REFERENCES endpoint_attempt(attempt_id), operation_id TEXT REFERENCES pending_effect(operation_id), session_id TEXT NOT NULL, prompt_message_id TEXT NOT NULL, request_hash TEXT NOT NULL, status TEXT NOT NULL, observations_json TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE obligation (obligation_id TEXT PRIMARY KEY, attempt_id TEXT NOT NULL REFERENCES endpoint_attempt(attempt_id), path BLOB NOT NULL, kind TEXT NOT NULL, status TEXT NOT NULL, disposition TEXT, evidence_json TEXT NOT NULL, created_at TEXT NOT NULL, resolved_at TEXT, UNIQUE(attempt_id, path, kind));
CREATE TABLE finding (finding_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES run(run_id), attempt_id TEXT REFERENCES endpoint_attempt(attempt_id), candidate_id TEXT, kind TEXT NOT NULL, status TEXT NOT NULL, message TEXT NOT NULL, evidence_json TEXT NOT NULL, created_at TEXT NOT NULL, closed_at TEXT);
CREATE TABLE progress (progress_id TEXT PRIMARY KEY, attempt_id TEXT NOT NULL REFERENCES endpoint_attempt(attempt_id), tree_id TEXT, check_identity TEXT, meaningful INTEGER NOT NULL, note TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE candidate (candidate_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES run(run_id), attempt_id TEXT NOT NULL REFERENCES endpoint_attempt(attempt_id), commit_id TEXT NOT NULL UNIQUE, tree_id TEXT NOT NULL, parent_commit TEXT NOT NULL, upstream_commit TEXT NOT NULL, fork_commit TEXT NOT NULL, endpoint_commit TEXT NOT NULL, authority_json TEXT NOT NULL, status TEXT NOT NULL, validation_json TEXT NOT NULL, review_json TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE pending_effect (operation_id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES project(project_id), run_id TEXT NOT NULL REFERENCES run(run_id), attempt_id TEXT REFERENCES endpoint_attempt(attempt_id), candidate_id TEXT REFERENCES candidate(candidate_id), operation_kind TEXT NOT NULL, authority_json TEXT NOT NULL, expected_before_json TEXT NOT NULL, expected_after_json TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('intended','started','completed','failed','ambiguous')), observations_json TEXT NOT NULL, recovery_json TEXT NOT NULL, unresolved_slot INTEGER NOT NULL DEFAULT 1 CHECK(unresolved_slot = 1), created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE UNIQUE INDEX one_unresolved_pending_effect ON pending_effect(unresolved_slot) WHERE status IN ('intended','started','ambiguous');
CREATE UNIQUE INDEX checkpoint_candidate_unique ON checkpoint(candidate_commit);
CREATE INDEX run_project_idx ON run(project_id);
CREATE INDEX attempt_run_idx ON endpoint_attempt(run_id);
CREATE INDEX anchor_attempt_idx ON provisional_anchor(attempt_id, sequence);
CREATE INDEX assignment_attempt_idx ON assignment(attempt_id);
CREATE INDEX obligation_attempt_idx ON obligation(attempt_id, status);
CREATE INDEX finding_run_idx ON finding(run_id, status);
CREATE INDEX candidate_attempt_idx ON candidate(attempt_id);
CREATE INDEX pending_project_idx ON pending_effect(project_id, status);
"""

_EXPECTED_SCHEMA_OBJECTS = _schema_objects(_SCHEMA_SQL)




def _hold(
    message: str,
    code: str,
    next_action: str | None = None,
    cause: BaseException | None = None,
) -> None:
    error = Hold(message, code=code, stage="store", next_action=next_action)
    if cause is not None:
        raise error from cause
    raise error


def _security(message: str, code: str, cause: BaseException | None = None) -> None:
    error = SecurityViolation(message, code=code, stage="store")
    if cause is not None:
        raise error from cause
    raise error

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _parse_json(value: str, *, label: str) -> Any:
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError) as exc:
        _hold(f"stored {label} JSON is invalid", "STORE_EVIDENCE_INVALID", cause=exc)


def accepted_ref_for(project_id: str) -> str:
    return ACCEPTED_REF_PREFIX + _require_identifier(project_id, label="project id")


def _require_identifier(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        _security(f"{label} is not a supported controller identifier", "STORE_IDENTIFIER_INVALID")
    return value


def _require_text(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        _security(f"{label} is missing or invalid", "STORE_VALUE_INVALID")
    return value


def _require_sha256(value: Any, *, label: str) -> str:
    text = _require_text(value, label=label).lower()
    if not _SHA256.fullmatch(text):
        _security(f"{label} is not a SHA-256 identity", "STORE_VALUE_INVALID")
    return text


def _require_commit(value: Any, *, label: str) -> str:
    text = _require_text(value, label=label).lower()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", text):
        _security(f"{label} is not a full Git object id", "STORE_VALUE_INVALID")
    return text


def _decode_paths(values: Sequence[str]) -> tuple[bytes, ...]:
    return tuple(decode_path(value) for value in values)


def _encode_paths(paths: Sequence[bytes]) -> list[str]:
    return [encode_path(path) for path in paths]


@dataclass(frozen=True)
class FrozenAuthority:
    """Acceptance authority that a mutable candidate cannot weaken."""

    contract_sha256: str
    keepers_sha256: str
    seams_sha256: str
    profile_identity: Mapping[str, str]
    constitution_version: str = "2.0.0"
    validation_authority: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require_sha256(self.contract_sha256, label="contract identity")
        _require_sha256(self.keepers_sha256, label="keepers identity")
        _require_sha256(self.seams_sha256, label="seams identity")
        _require_text(self.constitution_version, label="constitution version")
        if not isinstance(self.profile_identity, Mapping) or not self.profile_identity:
            _security("execution profile identity is required", "STORE_VALUE_INVALID")
        for key, value in self.profile_identity.items():
            _require_text(key, label="profile identity key")
            _require_text(value, label="profile identity value")
        if not isinstance(self.validation_authority, Mapping):
            _security("validation authority must be structured", "STORE_VALUE_INVALID")

    def as_dict(self) -> dict[str, Any]:
        return {
            "contract_sha256": self.contract_sha256.lower(),
            "keepers_sha256": self.keepers_sha256.lower(),
            "seams_sha256": self.seams_sha256.lower(),
            "profile_identity": dict(self.profile_identity),
            "constitution_version": self.constitution_version,
            "validation_authority": dict(self.validation_authority),
        }

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "FrozenAuthority":
        try:
            return cls(
                contract_sha256=value["contract_sha256"],
                keepers_sha256=value["keepers_sha256"],
                seams_sha256=value["seams_sha256"],
                profile_identity=dict(value["profile_identity"]),
                constitution_version=value.get("constitution_version", "2.0.0"),
                validation_authority=dict(value.get("validation_authority", {})),
            )
        except (KeyError, TypeError) as exc:
            _security("frozen authority is incomplete", "STORE_VALUE_INVALID", cause=exc)


@dataclass(frozen=True)
class QuiescenceEvidence:
    """Observed prior-writer state supplied by S1 or an explicit fixture."""

    no_active_writer: bool
    source: str
    observations: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.no_active_writer, bool):
            _security("writer quiescence must be an explicit observation", "EFFECT_QUIESCENCE_UNKNOWN")
        _require_text(self.source, label="quiescence source")
        if not isinstance(self.observations, Mapping) or not self.observations:
            _security("writer quiescence requires applicable observations", "EFFECT_QUIESCENCE_UNKNOWN")

    def require(self, operation: str) -> None:
        if not self.no_active_writer:
            raise Hold(
                f"{operation} requires verified prior-writer quiescence",
                code="EFFECT_WRITER_NOT_QUIESCENT",
                stage="store",
                next_action="observe or reconcile the previous writer before retrying",
            )

    def as_dict(self) -> dict[str, Any]:
        return {
            "no_active_writer": self.no_active_writer,
            "source": self.source,
            "observations": dict(self.observations),
        }

    @classmethod
    def synthetic_fixture(cls, note: str) -> "QuiescenceEvidence":
        return cls(
            no_active_writer=True,
            source="m2-disposable-fixture",
            observations={
                "note": note,
                "native_model_turn": "not executed by this synthetic fixture",
            },
        )


@dataclass(frozen=True)
class RepositoryLock:
    """One actual OS exclusive lock at the canonical Git-storage location."""

    layout: RepositoryLayout
    lock_path: Path
    _fd: int
    _token: str
    _held: bool = True

    @classmethod
    def acquire(cls, checkout: Path | str) -> "RepositoryLock":
        layout = inspect_repository_layout(checkout)
        lock_directory = layout.common_dir / LOCK_DIRECTORY
        try:
            lock_directory.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise Hold(
                f"canonical repository lock directory cannot be created: {lock_directory}",
                code="LOCK_UNAVAILABLE",
                stage="lock",
            ) from exc
        if lock_directory.is_symlink():
            raise SecurityViolation(
                "canonical repository lock directory is a symlink",
                code="LOCK_UNSUPPORTED",
                stage="lock",
            )
        lock_path = lock_directory / LOCK_FILE_NAME
        flags = os.O_RDWR | os.O_CREAT
        flags |= getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(lock_path, flags, 0o600)
        except OSError as exc:
            raise Hold(
                f"canonical repository lock cannot be opened: {lock_path}",
                code="LOCK_UNAVAILABLE",
                stage="lock",
            ) from exc
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            owner = _read_lock_metadata(lock_path)
            os.close(descriptor)
            detail = (
                f"pid {owner.get('pid')}" if isinstance(owner, dict) else "an active owner"
            )
            raise Hold(
                f"authorized repository is already locked by {detail}",
                code="LOCK_HELD",
                stage="lock",
                next_action="wait for the active controller or use the interrupt path",
            ) from exc
        token = os.urandom(16).hex()
        lock = cls(
            layout=layout,
            lock_path=lock_path,
            _fd=descriptor,
            _token=token,
            _held=True,
        )
        try:
            metadata = {
                "token": token,
                "pid": os.getpid(),
                "checkout": str(layout.checkout),
                "common_dir": str(layout.common_dir),
                "acquired_at": _now(),
            }
            payload = _canonical_json(metadata).encode("utf-8")
            os.lseek(descriptor, 0, os.SEEK_SET)
            os.ftruncate(descriptor, 0)
            os.write(descriptor, payload)
            lock.require_held(layout)
        except Exception:
            lock.release()
            raise
        return lock

    def require_held(self, layout: RepositoryLayout | None = None) -> None:
        if not self._held or self._fd < 0:
            raise SecurityViolation(
                "the canonical repository lock is not held",
                code="LOCK_NOT_HELD",
                stage="lock",
            )
        if layout is not None and (
            layout.checkout != self.layout.checkout
            or layout.git_dir != self.layout.git_dir
            or layout.common_dir != self.layout.common_dir
            or layout.common_dev != self.layout.common_dev
            or layout.common_ino != self.layout.common_ino
        ):
            raise SecurityViolation(
                "the repository lock belongs to a different checkout identity",
                code="LOCK_IDENTITY_MISMATCH",
                stage="lock",
            )
        try:
            descriptor_stat = os.fstat(self._fd)
            path_stat = os.lstat(self.lock_path)
        except OSError as exc:
            raise SecurityViolation(
                "the canonical repository lock inode is no longer observable",
                code="LOCK_LOST",
                stage="lock",
            ) from exc
        if (
            descriptor_stat.st_dev != path_stat.st_dev
            or descriptor_stat.st_ino != path_stat.st_ino
        ):
            raise SecurityViolation(
                "the canonical repository lock file was replaced",
                code="LOCK_INODE_CHANGED",
                stage="lock",
            )
        metadata = _read_lock_metadata(self.lock_path)
        if not isinstance(metadata, dict) or metadata.get("token") != self._token:
            raise SecurityViolation(
                "the canonical repository lock ownership token changed",
                code="LOCK_OWNER_MISMATCH",
                stage="lock",
            )
        try:
            fcntl.flock(self._fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise SecurityViolation(
                "the canonical repository lock is no longer owned by this controller",
                code="LOCK_LOST",
                stage="lock",
            ) from exc

    @classmethod
    def read_owner_without_lock(cls, checkout: Path | str) -> dict[str, Any] | None:
        """Read the active owner hint without acquiring the exclusive lock."""

        layout = inspect_repository_layout(checkout)
        return _read_lock_metadata(layout.common_dir / LOCK_DIRECTORY / LOCK_FILE_NAME)

    def release(self) -> None:
        if self._held and self._fd >= 0:
            try:
                fcntl.flock(self._fd, fcntl.LOCK_UN)
            finally:
                os.close(self._fd)
        object.__setattr__(self, "_held", False)
        object.__setattr__(self, "_fd", -1)

    def close(self) -> None:
        self.release()

    def __enter__(self) -> "RepositoryLock":
        self.require_held()
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.release()


def _read_lock_metadata(path: Path) -> dict[str, Any] | None:
    try:
        raw = path.read_text(encoding="utf-8")
        value = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


@dataclass(frozen=True)
class ProjectRecord:
    project_id: str
    checkout_path: str
    git_dir: str
    common_dir: str
    common_dev: int
    common_ino: int
    object_format: str
    accepted_upstream_commit: str
    accepted_fork_commit: str
    authority: dict[str, Any]
    created_at: str

    def layout(self) -> RepositoryLayout:
        return RepositoryLayout(
            checkout=Path(self.checkout_path),
            git_dir=Path(self.git_dir),
            common_dir=Path(self.common_dir),
            common_dev=self.common_dev,
            common_ino=self.common_ino,
            object_format=self.object_format,
        )

    def frozen_authority(self) -> FrozenAuthority:
        return FrozenAuthority.from_mapping(self.authority)


@dataclass(frozen=True)
class RunRecord:
    run_id: str
    project_id: str
    accepted_checkpoint_id: str | None
    base_upstream_commit: str
    base_fork_commit: str
    pinned_target_commit: str
    original_branch: str
    original_head_commit: str
    frozen_authority: dict[str, Any]
    status: str
    limits: dict[str, Any]
    consumption: dict[str, Any]
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class CheckpointRecord:
    checkpoint_id: str
    project_id: str
    run_id: str
    parent_checkpoint_id: str | None
    operation_id: str | None
    acceptance_kind: str
    prior_upstream_commit: str
    prior_fork_commit: str
    upstream_commit: str
    fork_commit: str
    selected_endpoint_commit: str
    candidate_commit: str
    candidate_tree: str
    authority: dict[str, Any]
    contract_sha256: str
    keepers_sha256: str
    seams_sha256: str
    profile_identity: dict[str, Any]
    constitution_version: str
    validation: dict[str, Any]
    review: dict[str, Any]
    accepted_ref: str
    accepted_at: str


@dataclass(frozen=True)
class AttemptRecord:
    attempt_id: str
    run_id: str
    endpoint_commit: str
    ultimate_target_commit: str
    status: str
    draft_tree: str | None
    draft_evidence: dict[str, Any] | None
    initial_provisional_commit: str | None
    last_safe_provisional_commit: str | None
    integration_branch: str | None
    retention: tuple[dict[str, Any], ...]
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class AnchorRecord:
    anchor_id: str
    attempt_id: str
    sequence: int
    commit_id: str
    tree_id: str
    parent_commit: str
    assignment_id: str | None
    changed_paths: tuple[bytes, ...]
    created_at: str


@dataclass(frozen=True)
class CandidateRecord:
    candidate_id: str
    run_id: str
    attempt_id: str
    commit_id: str
    tree_id: str
    parent_commit: str
    upstream_commit: str
    fork_commit: str
    endpoint_commit: str
    authority: dict[str, Any]
    status: str
    validation: dict[str, Any]
    review: dict[str, Any]
    created_at: str


@dataclass(frozen=True)
class PendingEffectRecord:
    operation_id: str
    project_id: str
    run_id: str
    attempt_id: str | None
    candidate_id: str | None
    operation_kind: str
    authority: dict[str, Any]
    expected_before: dict[str, Any]
    expected_after: dict[str, Any]
    status: str
    observations: tuple[dict[str, Any], ...]
    recovery: dict[str, Any]
    created_at: str
    updated_at: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "operation_id": self.operation_id,
            "project_id": self.project_id,
            "run_id": self.run_id,
            "attempt_id": self.attempt_id,
            "candidate_id": self.candidate_id,
            "operation_kind": self.operation_kind,
            "authority": self.authority,
            "expected_before": self.expected_before,
            "expected_after": self.expected_after,
            "status": self.status,
            "observations": list(self.observations),
            "recovery": self.recovery,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass(frozen=True)
class EffectReconciliation:
    status: str
    effect: PendingEffectRecord | None
    detail: str


@dataclass(frozen=True)
class PromotionResult:
    checkpoint: CheckpointRecord
    effect: PendingEffectRecord
    observed_ref_commit: str


@dataclass(frozen=True)
class DraftPreparation:
    attempt: AttemptRecord
    draft: DraftResult
    initial_commit: str
    retention: tuple[RetentionRef, ...]


@dataclass(frozen=True)
class ProvisionalSave:
    attempt: AttemptRecord
    anchor: AnchorRecord
    prepared: PreparedWorkspaceCommit
    effect: PendingEffectRecord


@dataclass(frozen=True)
class RollbackResult:
    attempt: AttemptRecord
    effect: PendingEffectRecord
    anchor: AnchorRecord
    finding_id: str


class Store:
    """One small SQLite database with forward-only schema initialization."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        existed = self.path.exists() and self.path.stat().st_size > 0
        try:
            self._connection = sqlite3.connect(
                str(self.path), isolation_level=None
            )
        except sqlite3.Error as exc:
            _hold(f"operational store cannot be opened: {self.path}", "STORE_UNAVAILABLE", cause=exc)
        self._connection.row_factory = sqlite3.Row
        try:
            self._connection.execute("PRAGMA foreign_keys = ON")
            self._connection.execute("PRAGMA busy_timeout = 5000")
            self._prepare_schema(existed)
        except Exception:
            self._connection.close()
            raise

    def _prepare_schema(self, existed: bool) -> None:
        try:
            rows = self._connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
        except sqlite3.DatabaseError as exc:
            raise Hold(
                "operational store schema cannot be inspected",
                code="STORE_SCHEMA_UNKNOWN",
                stage="store",
                next_action="preserve the database and supply a supported store",
            ) from exc
        tables = {str(row["name"]) for row in rows}
        if not existed and not tables:
            self._initialize_schema()
            return
        if not tables:
            _hold("operational store is empty but was not initialized by this controller", "STORE_SCHEMA_UNKNOWN")
        try:
            schema_rows = self._connection.execute(
                "SELECT component, version FROM store_schema"
            ).fetchall()
        except sqlite3.DatabaseError as exc:
            _hold("operational store schema version cannot be read", "STORE_SCHEMA_UNKNOWN", cause=exc)
        if len(schema_rows) != 1 or str(schema_rows[0]["component"]) != SCHEMA_COMPONENT:
            raise Hold(
                "operational store schema component is unsupported",
                code="STORE_SCHEMA_UNSUPPORTED",
                stage="store",
                next_action="preserve the database; do not rewrite or reset it",
            )
        version = int(schema_rows[0]["version"])
        if version > SCHEMA_VERSION:
            _hold("operational store user_version is newer than this controller", "STORE_SCHEMA_UNSUPPORTED")
        if version < SCHEMA_VERSION:
            self._migrate_schema(version)
        actual_objects = {
            (str(row["type"]), str(row["name"])): " ".join(str(row["sql"]).split())
            for row in self._connection.execute(
                "SELECT type, name, sql FROM sqlite_master "
                "WHERE name NOT LIKE 'sqlite_%'"
            ).fetchall()
        }
        if actual_objects != _EXPECTED_SCHEMA_OBJECTS:
            raise Hold(
                "operational store table or index definitions are incompatible",
                code="STORE_SCHEMA_UNSUPPORTED",
                stage="store",
                next_action="preserve the database; do not rewrite or reset it",
            )
        user_version = int(
            self._connection.execute("PRAGMA user_version").fetchone()[0]
        )
        if user_version > SCHEMA_VERSION:
            _hold("operational store user_version is newer than this controller", "STORE_SCHEMA_UNSUPPORTED")
        self._enable_wal()
        if user_version != SCHEMA_VERSION:
            self._connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def _migrate_schema(self, version: int) -> None:
        """Advance the compact S2 store to the S3 native-owner records."""

        if version != 1:
            _hold("operational store schema migration is unsupported", "STORE_SCHEMA_UNSUPPORTED")
        with self._transaction() as connection:
            connection.execute("ALTER TABLE native_turn RENAME TO native_turn_v1")
            connection.execute(
                "CREATE TABLE native_turn ("
                "turn_id TEXT PRIMARY KEY, "
                "owner_kind TEXT NOT NULL CHECK(owner_kind IN ('assignment','planning','review')), "
                "owner_id TEXT NOT NULL, "
                "role TEXT NOT NULL CHECK(role IN ('planning','implementation','review')), "
                "assignment_id TEXT REFERENCES assignment(assignment_id), "
                "attempt_id TEXT REFERENCES endpoint_attempt(attempt_id), "
                "operation_id TEXT REFERENCES pending_effect(operation_id), "
                "session_id TEXT NOT NULL, "
                "prompt_message_id TEXT NOT NULL, "
                "request_hash TEXT NOT NULL, "
                "status TEXT NOT NULL, "
                "observations_json TEXT NOT NULL, "
                "created_at TEXT NOT NULL, "
                "updated_at TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT INTO native_turn(turn_id, owner_kind, owner_id, role, "
                "assignment_id, attempt_id, operation_id, session_id, "
                "prompt_message_id, request_hash, status, observations_json, "
                "created_at, updated_at) "
                "SELECT turn_id, 'assignment', assignment_id, 'implementation', "
                "assignment_id, (SELECT a.attempt_id FROM assignment a "
                "WHERE a.assignment_id = native_turn_v1.assignment_id), "
                "operation_id, session_id, prompt_message_id, request_hash, "
                "status, observations_json, created_at, updated_at "
                "FROM native_turn_v1"
            )
            connection.execute("DROP TABLE native_turn_v1")
            connection.execute(
                "UPDATE store_schema SET version = 2 "
                "WHERE component = 'forksync-store'"
            )

    def _initialize_schema(self) -> None:
        self._enable_wal()
        self._connection.executescript(
            "BEGIN IMMEDIATE;\n"
            + _SCHEMA_SQL
            + f"\nPRAGMA user_version = {SCHEMA_VERSION};\nCOMMIT;\n"
        )

    def _enable_wal(self) -> None:
        mode = self._connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]
        if str(mode).lower() != "wal":
            _hold("SQLite WAL mode is unavailable for the operational store", "STORE_WAL_UNAVAILABLE")
        self._connection.execute("PRAGMA synchronous = NORMAL")

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()

    @contextlib.contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        self._connection.execute("BEGIN IMMEDIATE")
        try:
            yield self._connection
        except Exception:
            self._connection.execute("ROLLBACK")
            raise
        else:
            self._connection.execute("COMMIT")

    def _require_lock(
        self, lock: Any, *, project_id: str | None = None
    ) -> RepositoryLock:
        if not isinstance(lock, RepositoryLock):
            _security("durable mutation requires the actual canonical repository lock", "LOCK_NOT_HELD")
        if project_id is None:
            lock.require_held()
            return lock
        project = self.get_project(project_id)
        lock.require_held(project.layout())
        return lock

    def _require_pending_absent(
        self, connection: sqlite3.Connection, *, run_id: str | None = None
    ) -> None:
        if run_id is None:
            row = connection.execute(
                "SELECT operation_id FROM pending_effect "
                "WHERE status IN ('intended','started','ambiguous') LIMIT 1"
            ).fetchone()
        else:
            row = connection.execute(
                "SELECT operation_id FROM pending_effect "
                "WHERE run_id = ? AND status IN ('intended','started','ambiguous') LIMIT 1",
                (run_id,),
            ).fetchone()
        if row is not None:
            raise Hold(
                f"an unresolved external effect is already pending: {row['operation_id']}",
                code="STORE_EFFECT_PENDING",
                stage="store",
                next_action="reconcile the pending effect before starting another",
            )

    def register_project(
        self,
        lock: RepositoryLock,
        project_id: str,
        *,
        accepted_upstream_commit: str,
        accepted_fork_commit: str,
        authority: FrozenAuthority,
    ) -> ProjectRecord:
        self._require_lock(lock)
        project = _require_identifier(project_id, label="project id")
        upstream = _require_commit(
            accepted_upstream_commit, label="accepted upstream commit"
        )
        fork = _require_commit(accepted_fork_commit, label="accepted fork commit")
        if upstream == fork:
            _security("accepted upstream and fork commits must be distinct", "STORE_ACCEPTED_PAIR_INVALID")
        layout = lock.layout
        payload = authority.as_dict()
        existing = self._project_or_none(project)
        if existing is not None:
            if (
                existing.checkout_path != str(layout.checkout)
                or existing.git_dir != str(layout.git_dir)
                or existing.common_dir != str(layout.common_dir)
                or existing.accepted_upstream_commit != upstream
                or existing.accepted_fork_commit != fork
                or _canonical_json(existing.authority) != _canonical_json(payload)
            ):
                raise Hold(
                    "project identity already exists with different authority",
                    code="STORE_PROJECT_CONFLICT",
                    stage="store",
                    next_action="reconcile the existing project authority before retrying",
                )
            return existing
        created = _now()
        with self._transaction() as connection:
            connection.execute(
                "INSERT INTO project(project_id, checkout_path, git_dir, common_dir, "
                "common_dev, common_ino, object_format, accepted_upstream_commit, "
                "accepted_fork_commit, authority_json, created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    project,
                    str(layout.checkout),
                    str(layout.git_dir),
                    str(layout.common_dir),
                    layout.common_dev,
                    layout.common_ino,
                    layout.object_format,
                    upstream,
                    fork,
                    _canonical_json(payload),
                    created,
                ),
            )
        return self.get_project(project)

    def _project_or_none(self, project_id: str) -> ProjectRecord | None:
        row = self._connection.execute(
            "SELECT * FROM project WHERE project_id = ?", (project_id,)
        ).fetchone()
        return None if row is None else _project_record(row)

    def get_project(self, project_id: str) -> ProjectRecord:
        project = self._project_or_none(project_id)
        if project is None:
            _hold(f"unknown project identity: {project_id}", "STORE_PROJECT_UNKNOWN")
        return project

    def create_run(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        run_id: str,
        *,
        project_id: str,
        pinned_target_commit: str,
        limits: Mapping[str, Any],
        accepted_checkpoint_id: str | None = None,
        original_branch: str,
    ) -> RunRecord:
        self._require_lock(lock, project_id=project_id)
        identifier = _require_identifier(run_id, label="run id")
        project = self.get_project(project_id)
        _require_repository_identity(repository, project)
        target = repository.resolve_commit(
            _require_commit(pinned_target_commit, label="pinned target")
        )
        branch = _require_text(original_branch, label="original branch")
        allowed_limits = _normalise_limits(limits)
        latest = self.latest_checkpoint(project_id)
        if accepted_checkpoint_id is not None and (
            latest is None or accepted_checkpoint_id != latest.checkpoint_id
        ):
            raise Hold(
                "accepted checkpoint is not the latest durable checkpoint",
                code="STORE_CHECKPOINT_STALE",
                stage="store",
                next_action="use the latest accepted checkpoint for a new directed run",
            )
        checkpoint = latest
        if checkpoint is not None:
            if checkpoint.project_id != project_id:
                _security("latest checkpoint belongs to a different project", "STORE_CHECKPOINT_PROJECT_MISMATCH")
            if checkpoint.accepted_ref != accepted_ref_for(project_id):
                _hold("latest checkpoint accepted ref is not the project authority ref", "STORE_CHECKPOINT_REF_AUTHORITY_INVALID")
            if _canonical_json(checkpoint.authority) != _canonical_json(
                project.authority
            ):
                _hold("accepted checkpoint frozen authority differs from project authority", "STORE_CHECKPOINT_AUTHORITY_MISMATCH")
            if repository.ref_value(
                checkpoint.accepted_ref
            ) != checkpoint.candidate_commit:
                raise Hold(
                    "latest accepted checkpoint ref is missing or contradictory",
                    code="STORE_CHECKPOINT_REF_MISMATCH",
                    stage="store",
                    next_action="reconcile the accepted ref before a new run",
                )
        original_ref = repository.ref_value(f"refs/heads/{branch}")
        if original_ref != project.accepted_fork_commit:
            _security("original fork branch is not the immutable project baseline", "GIT_ORIGINAL_BRANCH_MOVED")
        original_head = original_ref
        if checkpoint is None:
            base_upstream = project.accepted_upstream_commit
            base_fork = project.accepted_fork_commit
            checkpoint_id = None
        else:
            base_upstream = checkpoint.upstream_commit
            base_fork = checkpoint.fork_commit
            checkpoint_id = checkpoint.checkpoint_id
        if not repository.is_ancestor(base_upstream, target):
            raise Hold(
                "pinned target is not a descendant of the accepted upstream",
                code="STORE_TARGET_NOT_DESCENDANT",
                stage="store",
                next_action="pin a target inside the accepted upstream interval",
            )
        frozen = project.frozen_authority()
        created = _now()
        existing = self._connection.execute(
            "SELECT * FROM run WHERE run_id = ?", (identifier,)
        ).fetchone()
        if existing is not None:
            _hold(f"run identity already exists: {identifier}", "STORE_RUN_CONFLICT")
        with self._transaction() as connection:
            self._require_pending_absent(connection)
            connection.execute(
                "INSERT INTO run(run_id, project_id, accepted_checkpoint_id, "
                "base_upstream_commit, base_fork_commit, pinned_target_commit, "
                "original_branch, original_head_commit, frozen_authority_json, "
                "status, limits_json, consumption_json, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    identifier,
                    project_id,
                    checkpoint_id,
                    base_upstream,
                    base_fork,
                    target,
                    branch,
                    original_head,
                    _canonical_json(frozen.as_dict()),
                    "active",
                    _canonical_json(allowed_limits),
                    _canonical_json({key: 0 for key in allowed_limits}),
                    created,
                    created,
                ),
            )
        return self.get_run(identifier)

    def get_run(self, run_id: str) -> RunRecord:
        row = self._connection.execute(
            "SELECT * FROM run WHERE run_id = ?", (run_id,)
        ).fetchone()
        if row is None:
            _hold(f"unknown run identity: {run_id}", "STORE_RUN_UNKNOWN")
        return _run_record(row)

    def consume_run(self, lock: RepositoryLock, run_id: str, **increments: Any) -> RunRecord:
        run = self.get_run(run_id)
        self._require_lock(lock, project_id=run.project_id)
        increments = {
            key: _non_negative_number(value, key)
            for key, value in increments.items()
        }
        exhausted: list[str] = []
        with self._transaction() as connection:
            row = connection.execute(
                "SELECT limits_json, consumption_json FROM run WHERE run_id = ?",
                (run_id,),
            ).fetchone()
            limits = _parse_json(str(row["limits_json"]), label="run limits")
            consumption = _parse_json(
                str(row["consumption_json"]), label="run consumption"
            )
            for key, amount in increments.items():
                if key not in limits:
                    _security(f"run consumption has no absolute limit: {key}", "STORE_LIMIT_UNKNOWN")
                consumption[key] = consumption.get(key, 0) + amount
                if consumption[key] > limits[key]:
                    exhausted.append(key)
            connection.execute(
                "UPDATE run SET consumption_json = ?, updated_at = ? WHERE run_id = ?",
                (_canonical_json(consumption), _now(), run_id),
            )
        result = self.get_run(run_id)
        if exhausted:
            raise Hold(
                "run budget is exhausted after accounting incurred consumption: "
                + ", ".join(sorted(exhausted)),
                code="RUN_BUDGET_EXHAUSTED",
                stage="store",
                next_action="stop the run; recorded consumption remains durable",
            )
        return result

    def start_endpoint_attempt(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        attempt_id: str,
        *,
        run_id: str,
        endpoint_commit: str,
        integration_branch: str | None = None,
    ) -> AttemptRecord:
        run = self.get_run(run_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        if run.status != "active":
            raise Hold(
                "a completed run cannot start another endpoint attempt",
                code="STORE_RUN_NOT_ACTIVE",
                stage="store",
                next_action="start a new directed run from the latest checkpoint",
            )
        self._require_current_run_baseline(run, repository)
        identifier = _require_identifier(attempt_id, label="endpoint attempt id")
        endpoint = repository.resolve_commit(
            _require_commit(endpoint_commit, label="selected endpoint")
        )
        target = repository.resolve_commit(run.pinned_target_commit)
        if endpoint == run.base_upstream_commit or not repository.is_ancestor(
            run.base_upstream_commit, endpoint
        ):
            raise Hold(
                "selected endpoint is not a strict descendant of accepted upstream",
                code="GIT_ENDPOINT_NOT_DESCENDANT",
                stage="store",
                next_action="select an endpoint inside the pinned interval",
            )
        if endpoint != target and not repository.is_ancestor(endpoint, target):
            raise Hold(
                "selected endpoint is not at or before the pinned ultimate target",
                code="GIT_ENDPOINT_BEYOND_TARGET",
                stage="store",
                next_action="select an earlier endpoint inside the pinned interval",
            )
        branch = (
            integration_branch
            if integration_branch is not None
            else f"forksync/{identifier}"
        )
        _require_text(branch, label="integration branch")
        if branch == run.original_branch or branch.startswith("refs/"):
            _security("temporary integration branch must be a distinct local branch", "STORE_BRANCH_INVALID")
        existing = self._connection.execute(
            "SELECT * FROM endpoint_attempt WHERE attempt_id = ?", (identifier,)
        ).fetchone()
        if existing is not None:
            _hold(f"endpoint attempt already exists: {identifier}", "STORE_ATTEMPT_CONFLICT")
        created = _now()
        with self._transaction() as connection:
            self._require_pending_absent(connection)
            connection.execute(
                "INSERT INTO endpoint_attempt(attempt_id, run_id, endpoint_commit, "
                "ultimate_target_commit, status, retention_json, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (
                    identifier,
                    run_id,
                    endpoint,
                    target,
                    "selected",
                    "[]",
                    created,
                    created,
                ),
            )
            connection.execute(
                "UPDATE endpoint_attempt SET integration_branch = ? WHERE attempt_id = ?",
                (branch, identifier),
            )
        return self.get_attempt(identifier)

    def get_attempt(self, attempt_id: str) -> AttemptRecord:
        row = self._connection.execute(
            "SELECT * FROM endpoint_attempt WHERE attempt_id = ?", (attempt_id,)
        ).fetchone()
        if row is None:
            _hold(f"unknown endpoint attempt: {attempt_id}", "STORE_ATTEMPT_UNKNOWN")
        return _attempt_record(row)

    def abandon_endpoint_attempt(
        self, lock: RepositoryLock, attempt_id: str, *, reason: str
    ) -> AttemptRecord:
        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        self._require_lock(lock, project_id=run.project_id)
        self._require_attempt_mutable(
            attempt, {"selected", "drafted", "integrating", "candidate", "repairing"}
        )
        self._require_pending_absent(self._connection)
        with self._transaction() as connection:
            connection.execute(
                "UPDATE endpoint_attempt SET status = 'abandoned', updated_at = ? "
                "WHERE attempt_id = ?",
                (_now(), attempt_id),
            )
            connection.execute(
                "INSERT INTO finding(finding_id, run_id, attempt_id, candidate_id, "
                "kind, status, message, evidence_json, created_at, closed_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    f"fnd_{uuid.uuid4().hex}",
                    run.run_id,
                    attempt_id,
                    None,
                    "endpoint_attempt_abandoned",
                    "closed",
                    _require_text(reason, label="abandonment reason"),
                    _canonical_json({"attempt_id": attempt_id}),
                    _now(),
                    _now(),
                ),
            )
        return self.get_attempt(attempt_id)

    def _record_draft_transition(
        self,
        connection: sqlite3.Connection,
        attempt: AttemptRecord,
        *,
        draft: DraftResult,
        initial_commit: str,
        retention: Sequence[RetentionRef],
    ) -> None:
        initial = _require_commit(initial_commit, label="initial provisional commit")
        retention_payload = [
            {"ref": ref.ref, "object_id": ref.object_id, "object_type": ref.object_type}
            for ref in retention
        ]
        created = _now()
        connection.execute(
            "UPDATE endpoint_attempt SET status = 'drafted', draft_tree = ?, "
            "draft_evidence_json = ?, initial_provisional_commit = ?, "
            "last_safe_provisional_commit = ?, retention_json = ?, updated_at = ? "
            "WHERE attempt_id = ?",
            (
                draft.result_tree,
                _canonical_json(draft.as_evidence()),
                initial,
                initial,
                _canonical_json(retention_payload),
                created,
                attempt.attempt_id,
            ),
        )
        connection.execute(
            "INSERT INTO provisional_anchor(anchor_id, attempt_id, sequence, "
            "commit_id, tree_id, parent_commit, assignment_id, changed_paths_json, "
            "created_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (
                f"anc_{uuid.uuid4().hex}",
                attempt.attempt_id,
                0,
                initial,
                draft.result_tree,
                attempt.endpoint_commit,
                None,
                "[]",
                created,
            ),
        )
        for path in draft.conflicted_paths:
            stages = [
                {
                    "path": encode_path(stage.path),
                    "mode": stage.mode,
                    "stage": stage.stage,
                    "object_id": stage.object_id,
                }
                for stage in draft.stages_for(path)
            ]
            messages = [
                {
                    "message_type": message.message_type,
                    "paths": _encode_paths(message.paths),
                    "text": message.text,
                }
                for message in draft.messages_for(path)
            ]
            obligation_id = "obl_" + hashlib.sha256(
                attempt.attempt_id.encode("utf-8") + b"\x00" + path
            ).hexdigest()[:24]
            connection.execute(
                "INSERT OR IGNORE INTO obligation(obligation_id, attempt_id, path, "
                "kind, status, disposition, evidence_json, created_at, resolved_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    obligation_id,
                    attempt.attempt_id,
                    path,
                    "merge_conflict",
                    "open",
                    None,
                    _canonical_json(
                        {
                            "path": encode_path(path),
                            "stages": stages,
                            "messages": messages,
                        }
                    ),
                    created,
                    None,
                ),
            )

    def prepare_draft(
        self, lock: RepositoryLock, repository: GitRepository, attempt_id: str
    ) -> DraftPreparation:
        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        self._require_run_active(run)
        self._require_attempt_mutable(attempt, {"selected"})
        self._require_current_run_baseline(run, repository)
        if attempt.draft_tree is not None:
            _hold("endpoint attempt already has a durable draft; continue or abandon it", "STORE_DRAFT_ALREADY_RECORDED")
        effect = self._unresolved_effect()
        if effect is not None:
            if effect.operation_kind != DRAFT_KIND or effect.attempt_id != attempt_id:
                _hold("a different external effect is pending", "STORE_EFFECT_PENDING")
            reconciliation = self.reconcile_pending_effect(lock, repository)
            if reconciliation.status != "retry":
                _hold("draft preparation cannot be resumed safely", "STORE_EFFECT_AMBIGUOUS")
            effect = reconciliation.effect
        authority = self._authority(
            project,
            run,
            attempt,
            expected_branch=run.original_branch,
            expected_head=run.original_head_commit,
        )
        if effect is None:
            before = repository.observe().snapshot()
            effect = self.begin_effect(
                lock,
                project_id=run.project_id,
                run_id=run.run_id,
                attempt_id=attempt_id,
                candidate_id=None,
                operation_kind=DRAFT_KIND,
                authority={
                    "attempt": attempt_id,
                    "endpoint": attempt.endpoint_commit,
                    "target": attempt.ultimate_target_commit,
                },
                expected_before=before,
                expected_after={"draft_tree": None, "initial_commit": None},
                recovery={
                    "action": "HOLD if immutable draft objects may exist without exact identity"
                },
            )
        self.start_effect(lock, effect.operation_id)
        draft = repository.prepare_draft(lock, authority)
        self.record_effect_observation(
            lock,
            effect.operation_id,
            {"draft_tree": draft.result_tree, "draft": draft.as_evidence()},
        )
        initial = repository.create_provisional_commit(
            lock, authority, draft.result_tree
        )
        self.record_effect_observation(
            lock,
            effect.operation_id,
            {
                "initial_commit": initial.commit,
                "tree": initial.tree,
                "parent": initial.parents[0],
            },
        )
        retention = repository.retain_draft_objects(
            lock, authority, draft, initial.commit
        )
        with self._transaction() as connection:
            current = connection.execute(
                "SELECT * FROM endpoint_attempt WHERE attempt_id = ?", (attempt_id,)
            ).fetchone()
            if current["draft_tree"] is not None:
                _hold("endpoint attempt already has draft evidence", "STORE_DRAFT_CONFLICT")
            self._record_draft_transition(
                connection,
                attempt,
                draft=draft,
                initial_commit=initial.commit,
                retention=retention,
            )
            self._append_effect_observation(
                connection,
                effect.operation_id,
                {
                    "completed": True,
                    "draft_tree": draft.result_tree,
                    "initial_commit": initial.commit,
                },
                status="completed",
            )
        return DraftPreparation(
            attempt=self.get_attempt(attempt_id),
            draft=draft,
            initial_commit=initial.commit,
            retention=retention,
        )

    def record_assignment(
        self,
        lock: RepositoryLock,
        assignment_id: str,
        *,
        attempt_id: str,
        scope_paths: Sequence[bytes],
        scope_prefixes: Sequence[bytes] = (),
        acceptance_criteria: Mapping[str, Any] | None = None,
    ) -> None:
        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        self._require_lock(lock, project_id=run.project_id)
        self._require_attempt_mutable(
            attempt,
            {"selected", "drafted", "integrating", "candidate", "repairing"},
        )
        identifier = _require_identifier(assignment_id, label="assignment id")
        if not scope_paths and not scope_prefixes:
            _security("assignment scope is empty", "STORE_SCOPE_INVALID")
        for path in (*scope_paths, *scope_prefixes):
            if not isinstance(path, bytes) or not path:
                _security("assignment scope paths must be non-empty bytes", "STORE_SCOPE_INVALID")
        scope = {
            "paths": _encode_paths(scope_paths),
            "prefixes": _encode_paths(scope_prefixes),
            "acceptance_criteria": dict(acceptance_criteria or {}),
        }
        created = _now()
        with self._transaction() as connection:
            existing = connection.execute(
                "SELECT * FROM assignment WHERE assignment_id = ?", (identifier,)
            ).fetchone()
            if existing is not None:
                if (
                    str(existing["run_id"]) != run.run_id
                    or str(existing["attempt_id"]) != attempt.attempt_id
                    or str(existing["scope_json"]) != _canonical_json(scope)
                ):
                    _hold("assignment identity already belongs to different run/attempt scope", "STORE_ASSIGNMENT_CONFLICT")
                return
            connection.execute(
                "INSERT INTO assignment(assignment_id, run_id, attempt_id, scope_json, "
                "status, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                (
                    identifier,
                    run.run_id,
                    attempt_id,
                    _canonical_json(scope),
                    "assigned",
                    created,
                    created,
                ),
            )

    def assignment_scope(
        self, assignment_id: str, *, run_id: str, attempt_id: str
    ) -> tuple[tuple[bytes, ...], tuple[bytes, ...]]:
        row = self._connection.execute(
            "SELECT * FROM assignment WHERE assignment_id = ?",
            (assignment_id,),
        ).fetchone()
        if row is None:
            _hold(f"unknown assignment: {assignment_id}", "STORE_ASSIGNMENT_UNKNOWN")
        if str(row["run_id"]) != run_id or str(row["attempt_id"]) != attempt_id:
            _security("assignment belongs to a different run or endpoint attempt", "STORE_ASSIGNMENT_OWNERSHIP_MISMATCH")
        scope = _parse_json(str(row["scope_json"]), label="assignment scope")
        return (
            _decode_paths(scope.get("paths", [])),
            _decode_paths(scope.get("prefixes", [])),
        )

    def assignment_record(self, assignment_id: str) -> dict[str, Any]:
        row = self._connection.execute(
            "SELECT * FROM assignment WHERE assignment_id = ?", (assignment_id,)
        ).fetchone()
        if row is None:
            _hold(f"unknown assignment: {assignment_id}", "STORE_ASSIGNMENT_UNKNOWN")
        scope = _parse_json(str(row["scope_json"]), label="assignment scope")
        return {
            "assignment_id": str(row["assignment_id"]),
            "run_id": str(row["run_id"]),
            "attempt_id": str(row["attempt_id"]),
            "status": str(row["status"]),
            "scope": {
                "paths": _decode_paths(scope.get("paths", [])),
                "prefixes": _decode_paths(scope.get("prefixes", [])),
            },
            "acceptance_criteria": dict(scope.get("acceptance_criteria", {})),
            "created_at": str(row["created_at"]),
            "updated_at": str(row["updated_at"]),
        }

    def list_attempts(self, run_id: str) -> tuple[AttemptRecord, ...]:
        self.get_run(run_id)
        rows = self._connection.execute(
            "SELECT * FROM endpoint_attempt WHERE run_id = ? "
            "ORDER BY created_at, attempt_id",
            (run_id,),
        ).fetchall()
        return tuple(_attempt_record(row) for row in rows)

    def list_assignments(self, attempt_id: str) -> tuple[dict[str, Any], ...]:
        self.get_attempt(attempt_id)
        rows = self._connection.execute(
            "SELECT * FROM assignment WHERE attempt_id = ? "
            "ORDER BY created_at, assignment_id",
            (attempt_id,),
        ).fetchall()
        return tuple(self.assignment_record(str(row["assignment_id"])) for row in rows)

    def list_candidates(self, attempt_id: str) -> tuple[CandidateRecord, ...]:
        self.get_attempt(attempt_id)
        rows = self._connection.execute(
            "SELECT * FROM candidate WHERE attempt_id = ? "
            "ORDER BY created_at, candidate_id",
            (attempt_id,),
        ).fetchall()
        return tuple(_candidate_record(row) for row in rows)

    def list_effects(self, project_id: str, *, status: str | None = None) -> tuple[PendingEffectRecord, ...]:
        self.get_project(project_id)
        query = "SELECT * FROM pending_effect WHERE project_id = ?"
        parameters: list[Any] = [project_id]
        if status is not None:
            query += " AND status = ?"
            parameters.append(status)
        query += " ORDER BY created_at, operation_id"
        rows = self._connection.execute(query, parameters).fetchall()
        return tuple(_effect_record(row) for row in rows)

    def latest_run(self, project_id: str) -> RunRecord | None:
        """Most recently created directed run for one project.

        Status and recovery reporting need the budget a run consumed, and the
        run is chosen by creation order rather than by status: an interrupted
        run is still the run whose consumption matters.
        """

        row = self._connection.execute(
            "SELECT * FROM run WHERE project_id = ? ORDER BY created_at DESC LIMIT 1",
            (project_id,),
        ).fetchone()
        if row is None:
            return None
        return _run_record(row)

    def saved_assignment_scopes(
        self, *, run_id: str, attempt_id: str
    ) -> tuple[tuple[str, tuple[bytes, ...]], ...]:
        """Assignment scopes already saved as durable provisional anchors.

        Resume must continue rather than repeat: a saved assignment already has
        an anchor commit, so re-running its slice would duplicate provisional
        work or overwrite durable evidence.  This read is what lets the controller
        tell which planned slices already landed on this attempt.
        """

        rows = self._connection.execute(
            "SELECT assignment_id, scope_json FROM assignment "
            "WHERE run_id = ? AND attempt_id = ? AND status = 'saved' "
            "ORDER BY created_at",
            (run_id, attempt_id),
        ).fetchall()
        return tuple(
            (
                str(row["assignment_id"]),
                _decode_paths(
                    _parse_json(
                        str(row["scope_json"]), label="assignment scope"
                    ).get("paths", [])
                ),
            )
            for row in rows
        )

    def _turn_owner(self, connection: sqlite3.Connection, turn_id: str) -> tuple[str, str, str | None]:
        row = connection.execute(
            "SELECT owner_kind, owner_id, assignment_id, attempt_id FROM native_turn WHERE turn_id = ?",
            (turn_id,),
        ).fetchone()
        if row is None:
            _hold(f"unknown native turn identity: {turn_id}", "STORE_NATIVE_TURN_UNKNOWN")
        owner_kind = str(row["owner_kind"])
        owner_id = str(row["owner_id"])
        assignment_id = None if row["assignment_id"] is None else str(row["assignment_id"])
        attempt_id = None if row["attempt_id"] is None else str(row["attempt_id"])
        if owner_kind == "assignment":
            if assignment_id != owner_id:
                _hold("native turn assignment ownership is inconsistent", "STORE_NATIVE_TURN_OWNERSHIP_MISMATCH")
            run_row = connection.execute(
                "SELECT a.run_id, r.project_id FROM assignment a "
                "JOIN run r ON r.run_id = a.run_id WHERE a.assignment_id = ?",
                (owner_id,),
            ).fetchone()
            if run_row is None:
                _hold("unknown native turn assignment", "STORE_ASSIGNMENT_UNKNOWN")
            return str(run_row["project_id"]), str(run_row["run_id"]), attempt_id
        if owner_kind == "review":
            run_row = connection.execute(
                "SELECT c.run_id, r.project_id FROM candidate c "
                "JOIN run r ON r.run_id = c.run_id WHERE c.candidate_id = ?",
                (owner_id,),
            ).fetchone()
            if run_row is None:
                _hold("unknown native turn candidate", "STORE_CANDIDATE_UNKNOWN")
            return str(run_row["project_id"]), str(run_row["run_id"]), attempt_id
        run_row = connection.execute(
            "SELECT project_id, run_id FROM run WHERE run_id = ?", (owner_id,)
        ).fetchone()
        if run_row is None:
            _hold("unknown native turn run", "STORE_RUN_UNKNOWN")
        return str(run_row["project_id"]), str(run_row["run_id"]), attempt_id

    def _record_turn_intent(
        self,
        lock: RepositoryLock,
        *,
        owner_kind: str,
        owner_id: str,
        role: str,
        intent: Any,
        operation_id: str | None,
        assignment_id: str | None = None,
        attempt_id: str | None = None,
        candidate_id: str | None = None,
        expected_owner: str | None = None,
    ) -> dict[str, str]:
        fields = _prompt_intent_fields(intent)
        turn_id = fields["attempt_id"]
        if operation_id is not None:
            effect = self.get_effect(operation_id)
            expected = {
                "assignment": assignment_id,
                "candidate": candidate_id,
                "attempt": attempt_id,
            }
            if any(
                effect.authority.get(key) != value
                for key, value in expected.items()
                if value is not None
            ):
                _security("native prompt intent links a different pending effect", "STORE_NATIVE_TURN_OWNERSHIP_MISMATCH")
        self._require_lock(lock, project_id=self._project_id_for_turn_owner(owner_kind, owner_id))
        created = _now()
        with self._transaction() as connection:
            existing = connection.execute(
                "SELECT * FROM native_turn WHERE turn_id = ?", (turn_id,)
            ).fetchone()
            if existing is not None:
                if (
                    str(existing["session_id"]) != fields["session_id"]
                    or str(existing["prompt_message_id"]) != fields["prompt_message_id"]
                    or str(existing["request_hash"]) != fields["request_hash"]
                    or str(existing["owner_kind"]) != owner_kind
                    or str(existing["owner_id"]) != owner_id
                    or (
                        existing["operation_id"] is not None
                        and str(existing["operation_id"]) != operation_id
                    )
                ):
                    _hold("native prompt intent already exists with different identity", "STORE_NATIVE_TURN_CONFLICT")
                return fields
            connection.execute(
                "INSERT INTO native_turn(turn_id, owner_kind, owner_id, role, "
                "assignment_id, attempt_id, operation_id, session_id, "
                "prompt_message_id, request_hash, status, observations_json, "
                "created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    turn_id,
                    owner_kind,
                    owner_id,
                    role,
                    assignment_id,
                    attempt_id,
                    operation_id,
                    fields["session_id"],
                    fields["prompt_message_id"],
                    fields["request_hash"],
                    "intended",
                    "[]",
                    created,
                    created,
                ),
            )
        return fields

    def _project_id_for_turn_owner(self, owner_kind: str, owner_id: str) -> str:
        if owner_kind == "assignment":
            row = self._connection.execute(
                "SELECT r.project_id FROM assignment a JOIN run r ON r.run_id = a.run_id "
                "WHERE a.assignment_id = ?",
                (owner_id,),
            ).fetchone()
        elif owner_kind == "review":
            row = self._connection.execute(
                "SELECT r.project_id FROM candidate c JOIN run r ON r.run_id = c.run_id "
                "WHERE c.candidate_id = ?",
                (owner_id,),
            ).fetchone()
        else:
            row = self._connection.execute(
                "SELECT project_id FROM run WHERE run_id = ?", (owner_id,)
            ).fetchone()
        if row is None or row["project_id"] is None:
            _hold("unknown native turn owner", "STORE_NATIVE_TURN_UNKNOWN")
        return str(row["project_id"])

    def record_prompt_intent(
        self,
        lock: RepositoryLock,
        assignment_id: str,
        intent: Any,
        *,
        operation_id: str | None = None,
    ) -> dict[str, str]:
        assignment_id = _require_identifier(assignment_id, label="assignment id")
        row = self._connection.execute(
            "SELECT a.attempt_id, r.project_id, r.run_id FROM assignment a "
            "JOIN run r ON r.run_id = a.run_id WHERE a.assignment_id = ?",
            (assignment_id,),
        ).fetchone()
        if row is None:
            _hold(f"unknown assignment: {assignment_id}", "STORE_ASSIGNMENT_UNKNOWN")
        if operation_id is not None:
            effect = self.get_effect(operation_id)
            if (
                effect.project_id != str(row["project_id"])
                or effect.run_id != str(row["run_id"])
                or effect.attempt_id != str(row["attempt_id"])
                or effect.authority.get("assignment") != assignment_id
            ):
                _security("native prompt intent links a different pending effect", "STORE_NATIVE_TURN_OWNERSHIP_MISMATCH")
        return self._record_turn_intent(
            lock,
            owner_kind="assignment",
            owner_id=assignment_id,
            role="implementation",
            intent=intent,
            operation_id=operation_id,
            assignment_id=assignment_id,
            attempt_id=str(row["attempt_id"]),
        )

    def record_planning_intent(
        self,
        lock: RepositoryLock,
        run_id: str,
        intent: Any,
        *,
        operation_id: str | None = None,
    ) -> dict[str, str]:
        run = self.get_run(run_id)
        if operation_id is not None:
            effect = self.get_effect(operation_id)
            if (
                effect.project_id != run.project_id
                or effect.run_id != run.run_id
                or effect.attempt_id is not None
                or effect.authority.get("assignment") is not None
                or effect.authority.get("candidate") is not None
                or effect.authority.get("owner_assignment") != assignment_id
                or effect.authority.get("owner_candidate") is not None
            ):
                _security("native prompt intent links a different pending effect", "STORE_NATIVE_TURN_OWNERSHIP_MISMATCH")
        return self._record_turn_intent(
            lock,
            owner_kind="planning",
            owner_id=run.run_id,
            role="planning",
            intent=intent,
            operation_id=operation_id,
        )

    def record_review_intent(
        self,
        lock: RepositoryLock,
        candidate_id: str,
        intent: Any,
        *,
        operation_id: str | None = None,
    ) -> dict[str, str]:
        candidate = self.get_candidate(candidate_id)
        run = self.get_run(candidate.run_id)
        if operation_id is not None:
            effect = self.get_effect(operation_id)
            if (
                effect.project_id != run.project_id
                or effect.run_id != run.run_id
                or effect.candidate_id != candidate.candidate_id
                or effect.authority.get("candidate") != candidate.candidate_id
                or effect.authority.get("assignment") is not None
            ):
                _security("native prompt intent links a different pending effect", "STORE_NATIVE_TURN_OWNERSHIP_MISMATCH")
        return self._record_turn_intent(
            lock,
            owner_kind="review",
            owner_id=candidate.candidate_id,
            role="review",
            intent=intent,
            operation_id=operation_id,
            assignment_id=None,
            attempt_id=candidate.attempt_id,
            candidate_id=candidate.candidate_id,
        )

    def record_turn_dispatch(
        self, lock: RepositoryLock, turn_id: str, evidence: Mapping[str, Any]
    ) -> None:
        self._append_turn_observation(lock, turn_id, evidence, status="dispatched")

    def record_turn_observation(
        self,
        lock: RepositoryLock,
        turn_id: str,
        evidence: Mapping[str, Any],
        *,
        status: str,
    ) -> None:
        if status not in {"observed", "failed", "interrupted", "ambiguous"}:
            _security(f"unsupported native turn status: {status}", "STORE_NATIVE_TURN_STATUS")
        self._append_turn_observation(lock, turn_id, evidence, status=status)

    def _append_turn_observation(
        self,
        lock: RepositoryLock,
        turn_id: str,
        evidence: Mapping[str, Any],
        *,
        status: str,
    ) -> None:
        project_id, _run_id, _attempt_id = self._turn_owner(
            self._connection, turn_id
        )
        self._require_lock(lock, project_id=project_id)
        row = self._connection.execute(
            "SELECT observations_json FROM native_turn WHERE turn_id = ?", (turn_id,)
        ).fetchone()
        observations = _parse_json(
            str(row["observations_json"]), label="native turn observations"
        )
        observations.append(dict(evidence))
        with self._transaction() as connection:
            connection.execute(
                "UPDATE native_turn SET status = ?, observations_json = ?, updated_at = ? "
                "WHERE turn_id = ?",
                (status, _canonical_json(observations), _now(), turn_id),
            )

    def get_native_turn(self, turn_id: str) -> dict[str, Any]:
        row = self._connection.execute(
            "SELECT * FROM native_turn WHERE turn_id = ?", (turn_id,)
        ).fetchone()
        if row is None:
            _hold(f"unknown native turn identity: {turn_id}", "STORE_NATIVE_TURN_UNKNOWN")
        return {
            "turn_id": str(row["turn_id"]),
            "owner_kind": str(row["owner_kind"]),
            "owner_id": str(row["owner_id"]),
            "role": str(row["role"]),
            "assignment_id": None if row["assignment_id"] is None else str(row["assignment_id"]),
            "attempt_id": None if row["attempt_id"] is None else str(row["attempt_id"]),
            "operation_id": (
                None if row["operation_id"] is None else str(row["operation_id"])
            ),
            "session_id": str(row["session_id"]),
            "prompt_message_id": str(row["prompt_message_id"]),
            "request_hash": str(row["request_hash"]),
            "status": str(row["status"]),
            "observations": _parse_json(
                str(row["observations_json"]), label="native turn observations"
            ),
        }

    def list_native_turns(self, owner_kind: str, owner_id: str) -> tuple[dict[str, Any], ...]:
        rows = self._connection.execute(
            "SELECT * FROM native_turn WHERE owner_kind = ? AND owner_id = ? "
            "ORDER BY created_at, turn_id",
            (owner_kind, owner_id),
        ).fetchall()
        result = []
        for row in rows:
            item = self.get_native_turn(str(row["turn_id"]))
            result.append(item)
        return tuple(result)

    def prepare_branch_activation(
        self, lock: RepositoryLock, attempt_id: str
    ) -> PendingEffectRecord:
        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        self._require_lock(lock, project_id=run.project_id)
        if not attempt.initial_provisional_commit or not attempt.draft_tree:
            _hold("draft evidence must be durable before branch activation", "STORE_DRAFT_REQUIRED")
        if not attempt.integration_branch:
            _hold("temporary integration branch identity is missing", "STORE_BRANCH_REQUIRED")
        branch_ref = f"refs/heads/{attempt.integration_branch}"
        before = {
            "branch": run.original_branch,
            "head": run.original_head_commit,
            "temp_ref": branch_ref,
            "temp_object": None,
            "original_ref": f"refs/heads/{run.original_branch}",
            "original_object": run.original_head_commit,
            "clean": True,
        }
        after = {
            "branch": attempt.integration_branch,
            "head": attempt.initial_provisional_commit,
            "temp_ref": branch_ref,
            "temp_object": attempt.initial_provisional_commit,
            "original_ref": f"refs/heads/{run.original_branch}",
            "original_object": run.original_head_commit,
            "tree": attempt.draft_tree,
            "clean": True,
        }
        return self.begin_effect(
            lock,
            project_id=run.project_id,
            run_id=run.run_id,
            attempt_id=attempt_id,
            candidate_id=None,
            operation_kind=BRANCH_KIND,
            authority={
                "attempt": attempt_id,
                "branch": attempt.integration_branch,
                "commit": attempt.initial_provisional_commit,
                "tree": attempt.draft_tree,
            },
            expected_before=before,
            expected_after=after,
            recovery={
                "action": "reconcile branch, HEAD, temp ref, index and workspace",
                "temp_ref": branch_ref,
            },
        )

    def activate_integration_branch(
        self, lock: RepositoryLock, repository: GitRepository, attempt_id: str
    ) -> PendingEffectRecord:
        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        self._require_attempt_mutable(attempt, {"drafted"})
        effect = self._unresolved_effect()
        if effect is None:
            effect = self.prepare_branch_activation(lock, attempt_id)
        elif effect.operation_kind != BRANCH_KIND or effect.attempt_id != attempt_id:
            _hold("a different external effect is pending", "STORE_EFFECT_PENDING")
        else:
            reconciliation = self.reconcile_pending_effect(lock, repository)
            if reconciliation.status == "completed":
                return reconciliation.effect
            if reconciliation.status != "retry":
                _hold("branch activation cannot be resumed safely", "STORE_EFFECT_AMBIGUOUS")
            effect = reconciliation.effect
        self.start_effect(lock, effect.operation_id)
        authority = self._authority(
            project,
            run,
            attempt,
            expected_branch=run.original_branch,
            expected_head=run.original_head_commit,
        )
        try:
            assert attempt.integration_branch is not None
            assert attempt.initial_provisional_commit is not None
            repository.activate_integration_branch(
                lock,
                authority,
                attempt.integration_branch,
                attempt.initial_provisional_commit,
            )
        except ForksyncError:
            reconciliation = self._reconcile_branch_effect(
                lock, repository, self.get_effect(effect.operation_id)
            )
            if reconciliation.status == "completed":
                return reconciliation.effect
            raise
        reconciliation = self._reconcile_branch_effect(
            lock, repository, self.get_effect(effect.operation_id)
        )
        if reconciliation.status != "completed":
            _hold("branch activation did not produce durable completion", "STORE_EFFECT_AMBIGUOUS")
        return reconciliation.effect

    def _reconcile_candidate_adoption_effect(
        self, lock: RepositoryLock, repository: GitRepository, effect: PendingEffectRecord
    ) -> EffectReconciliation:
        observation = repository.observe()
        branch_ref = str(effect.expected_after["temp_ref"])
        current = {
            "branch": observation.branch,
            "head": observation.head,
            "tree": observation.tree,
            "temp_ref": branch_ref,
            "temp_object": repository.ref_value(branch_ref),
            "original_ref": effect.expected_after["original_ref"],
            "original_object": repository.ref_value(
                str(effect.expected_after["original_ref"])
            ),
            "clean": observation.clean,
        }
        if _matches_expected(current, effect.expected_after):
            candidate = self.get_candidate(str(effect.candidate_id))
            attempt = self.get_attempt(str(effect.attempt_id))
            with self._transaction() as connection:
                sequence = self._next_anchor_sequence(attempt.attempt_id)
                if connection.execute(
                    "SELECT 1 FROM provisional_anchor WHERE attempt_id = ? "
                    "AND commit_id = ?",
                    (attempt.attempt_id, candidate.commit_id),
                ).fetchone() is None:
                    connection.execute(
                        "INSERT INTO provisional_anchor(anchor_id, attempt_id, "
                        "sequence, commit_id, tree_id, parent_commit, assignment_id, "
                        "changed_paths_json, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                        (
                            f"anc_{uuid.uuid4().hex}",
                            attempt.attempt_id,
                            sequence,
                            candidate.commit_id,
                            candidate.tree_id,
                            candidate.parent_commit,
                            None,
                            "[]",
                            _now(),
                        ),
                    )
                connection.execute(
                    "UPDATE endpoint_attempt SET status = 'candidate', "
                    "last_safe_provisional_commit = ?, updated_at = ? "
                    "WHERE attempt_id = ?",
                    (candidate.commit_id, _now(), attempt.attempt_id),
                )
                self._append_effect_observation(
                    connection,
                    effect.operation_id,
                    {"observation": current},
                    status="completed",
                )
            return EffectReconciliation(
                status="completed",
                effect=self.get_effect(effect.operation_id),
                detail="candidate adopted onto the integration branch",
            )
        if observation.clean and _matches_expected(current, effect.expected_before):
            return EffectReconciliation(
                status="retry",
                effect=self.get_effect(effect.operation_id),
                detail="candidate adoption has not been applied",
            )
        self.record_effect_observation(
            lock,
            effect.operation_id,
            {"observation": current, "reason": "contradictory_candidate_adoption"},
            status="ambiguous",
        )
        _hold("candidate adoption contradicts the expected branch state", "STORE_EFFECT_CONTRADICTION")

    def _reconcile_branch_effect(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        effect: PendingEffectRecord,
        *,
        update_attempt: bool = True,
    ) -> EffectReconciliation:
        run = self.get_run(effect.run_id)
        observation = repository.observe()
        branch_ref = str(effect.expected_after["temp_ref"])
        current = {
            "branch": observation.branch,
            "head": observation.head,
            "tree": observation.tree,
            "temp_ref": branch_ref,
            "temp_object": repository.ref_value(branch_ref),
            "original_ref": f"refs/heads/{run.original_branch}",
            "original_object": repository.ref_value(
                f"refs/heads/{run.original_branch}"
            ),
            "original_head": run.original_head_commit,
            "clean": observation.clean,
        }
        if _matches_expected(current, effect.expected_after):
            updated = self._complete_branch_effect(
                lock, effect, current, update_attempt=update_attempt
            )
            return EffectReconciliation(
                status="completed", effect=updated, detail="branch activation complete"
            )
        if observation.clean and _matches_expected(current, effect.expected_before):
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": current, "reason": "effect_not_applied"},
            )
            return EffectReconciliation(
                status="retry",
                effect=self.get_effect(effect.operation_id),
                detail="branch activation has not been applied",
            )
        updated = self.record_effect_observation(
            lock,
            effect.operation_id,
            {"observation": current, "reason": "contradictory_branch_state"},
            status="ambiguous",
        )
        raise Hold(
            "branch activation contradicts both expected before and after states",
            code="STORE_EFFECT_CONTRADICTION",
            stage="store",
            next_action="preserve the checkout and reconcile the branch manually",
        )

    def _complete_branch_effect(
        self,
        lock: RepositoryLock,
        effect: PendingEffectRecord,
        observation: dict[str, Any],
        *,
        update_attempt: bool = True,
    ) -> PendingEffectRecord:
        attempt_id = str(effect.attempt_id)
        with self._transaction() as connection:
            self._append_effect_observation(
                connection,
                effect.operation_id,
                {"observation": observation},
                status="completed",
            )
            if update_attempt:
                connection.execute(
                    "UPDATE endpoint_attempt SET status = 'integrating', "
                    "integration_branch = ?, updated_at = ? WHERE attempt_id = ?",
                    (
                        str(effect.expected_after["branch"]),
                        _now(),
                        attempt_id,
                    ),
                )
        return self.get_effect(effect.operation_id)

    def save_assignment(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        attempt_id: str,
        *,
        assignment_id: str,
        quiescence: QuiescenceEvidence,
    ) -> ProvisionalSave:
        quiescence.require("saving an assignment")
        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        self._require_run_active(run)
        self._require_attempt_mutable(
            attempt, {"integrating", "candidate", "repairing"}
        )
        self._require_current_run_baseline(run, repository)
        if not attempt.integration_branch or not attempt.last_safe_provisional_commit:
            _hold("temporary integration branch is not active", "STORE_BRANCH_NOT_ACTIVE")
        scope_paths, scope_prefixes = self.assignment_scope(
            assignment_id, run_id=run.run_id, attempt_id=attempt_id
        )
        assignment_status = self._connection.execute(
            "SELECT status FROM assignment WHERE assignment_id = ?",
            (assignment_id,),
        ).fetchone()
        if assignment_status is None or str(assignment_status["status"]) != "assigned":
            _hold("assignment identity has already been saved or is not applicable", "STORE_ASSIGNMENT_ALREADY_SAVED")
        effect = self._unresolved_effect()
        prepared: PreparedWorkspaceCommit | None = None
        if effect is None:
            authority = self._authority(
                project,
                run,
                attempt,
                expected_branch=attempt.integration_branch,
                expected_head=attempt.last_safe_provisional_commit,
            )
            expected = repository.inspect_assignment(
                lock, authority, scope_paths, scope_prefixes=scope_prefixes
            )
            branch_ref = f"refs/heads/{attempt.integration_branch}"
            sequence = self._next_anchor_sequence(attempt_id)
            effect = self.begin_effect(
                lock,
                project_id=run.project_id,
                run_id=run.run_id,
                attempt_id=attempt_id,
                candidate_id=None,
                operation_kind=PROVISIONAL_KIND,
                authority={
                    "attempt": attempt_id,
                    "assignment": assignment_id,
                    "changed_paths": _encode_paths(expected.changed_paths),
                    "original_branch": run.original_branch,
                    "original_head": run.original_head_commit,
                    "quiescence": quiescence.as_dict(),
                },
                expected_before={
                    **expected.observation.snapshot(),
                    "ref": branch_ref,
                    "object": expected.observation.head,
                },
                expected_after={
                    "branch": attempt.integration_branch,
                    "head": None,
                    "ref": branch_ref,
                    "object": None,
                    "tree": None,
                    "parent": expected.observation.head,
                    "changed_paths": _encode_paths(expected.changed_paths),
                },
                recovery={
                    "action": "verify exact staged tree and workspace, then retry or HOLD",
                    "sequence": sequence,
                },
            )
            self.start_effect(lock, effect.operation_id)
            prepared = repository.stage_assignment(lock, authority, expected)
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {
                    "commit": prepared.commit,
                    "tree": prepared.tree,
                    "parent": prepared.parent,
                    "changed_paths": _encode_paths(prepared.changed_paths),
                },
            )
        else:
            if (
                effect.operation_kind != PROVISIONAL_KIND
                or effect.attempt_id != attempt_id
                or effect.authority.get("assignment") != assignment_id
            ):
                _hold("a different external effect is pending", "STORE_EFFECT_PENDING")
            reconciliation = self.reconcile_pending_effect(lock, repository)
            if reconciliation.status == "completed":
                effect = reconciliation.effect
                prepared = self._prepared_from_effect(effect)
                anchor = self._anchor_by_commit(attempt_id, prepared.commit)
                return ProvisionalSave(
                    attempt=self.get_attempt(attempt_id),
                    anchor=anchor,
                    prepared=prepared,
                    effect=effect,
                )
            if reconciliation.status not in {"retry", "retry_prepared"}:
                _hold("provisional commit cannot be resumed safely", "STORE_EFFECT_AMBIGUOUS")
            effect = reconciliation.effect
            prepared = self._prepared_from_effect(effect)
            if prepared is None:
                authority = self._authority(
                    project,
                    run,
                    attempt,
                    expected_branch=str(effect.expected_before["branch"]),
                    expected_head=str(effect.expected_before["head"]),
                )
                expected = repository.inspect_assignment(
                    lock, authority, scope_paths, scope_prefixes=scope_prefixes
                )
                prepared = repository.stage_assignment(lock, authority, expected)
                self.record_effect_observation(
                    lock,
                    effect.operation_id,
                    {
                        "commit": prepared.commit,
                        "tree": prepared.tree,
                        "parent": prepared.parent,
                        "changed_paths": _encode_paths(prepared.changed_paths),
                    },
                )
        assert prepared is not None
        retention_authority = self._authority(
            project,
            run,
            attempt,
            expected_branch=str(effect.expected_before["branch"]),
            expected_head=str(effect.expected_before["head"]),
        )
        repository.retain_provisional(
            lock,
            retention_authority,
            prepared.commit,
            sequence=int(effect.recovery["sequence"]),
        )
        branch_ref = str(effect.expected_after["ref"])
        self.start_effect(lock, effect.operation_id)
        result = repository.update_ref_cas(
            lock,
            branch_ref,
            prepared.commit,
            str(effect.expected_before["object"]),
        )
        observed_ref = repository.ref_value(str(effect.expected_after["ref"]))
        if not result.updated:
            current = {
                "ref": str(effect.expected_after["ref"]),
                "object": observed_ref,
                "expected_old": effect.expected_before["object"],
                "expected_new": prepared.commit,
            }
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": current, "reason": "ref_cas_not_applied"},
            )
            if observed_ref == effect.expected_before["object"]:
                raise Hold(
                    "provisional ref CAS did not advance; reconcile and retry",
                    code="STORE_REF_UNCHANGED",
                    stage="store",
                    next_action="revalidate the prepared assignment and retry the CAS",
                )
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": current, "reason": "ref_changed_to_unexpected_object"},
                status="ambiguous",
            )
            _hold("provisional ref changed to an unexpected object", "STORE_REF_CONTRADICTION")
        if observed_ref != prepared.commit:
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": {"ref": result.ref, "object": observed_ref}},
                status="ambiguous",
            )
            _hold("provisional ref does not equal the exact prepared commit after CAS", "STORE_REF_CONTRADICTION")
        assert prepared is not None
        reconciliation = self._reconcile_provisional_effect(
            lock, repository, self.get_effect(effect.operation_id)
        )
        if reconciliation.status != "completed":
            _hold("provisional CAS did not reach exact completion", "STORE_EFFECT_CONTRADICTION")
        anchor = self._anchor_by_commit(attempt_id, prepared.commit)
        return ProvisionalSave(
            attempt=self.get_attempt(attempt_id),
            anchor=anchor,
            prepared=prepared,
            effect=self.get_effect(effect.operation_id),
        )

    def _prepared_from_effect(
        self, effect: PendingEffectRecord
    ) -> PreparedWorkspaceCommit | None:
        for observation in reversed(effect.observations):
            if not isinstance(observation, dict):
                continue
            if not all(
                observation.get(key)
                for key in ("commit", "tree", "parent", "changed_paths")
            ):
                continue
            return PreparedWorkspaceCommit(
                commit=str(observation["commit"]),
                tree=str(observation["tree"]),
                parent=str(observation["parent"]),
                changed_paths=_decode_paths(observation["changed_paths"]),
            )
        return None

    def _reconcile_provisional_effect(
        self, lock: RepositoryLock, repository: GitRepository, effect: PendingEffectRecord
    ) -> EffectReconciliation:
        observation = repository.observe()
        ref = str(effect.expected_after["ref"])
        observed_ref = repository.ref_value(ref)
        current = {
            "branch": observation.branch,
            "head": observation.head,
            "tree": observation.tree,
            "ref": ref,
            "object": observed_ref,
            "snapshot": observation.snapshot(),
        }
        prepared = self._prepared_from_effect(effect)
        if prepared is not None:
            details = repository.commit_details(prepared.commit)
            if (
                details.tree != prepared.tree
                or details.parents != (prepared.parent,)
                or prepared.parent != effect.expected_before["object"]
            ):
                updated = self.record_effect_observation(
                    lock,
                    effect.operation_id,
                    {"observation": current, "reason": "prepared_commit_contradiction"},
                    status="ambiguous",
                )
                _hold("prepared provisional commit identity is contradictory", "STORE_EFFECT_CONTRADICTION")
        if (
            prepared is not None
            and observation.branch == effect.expected_after["branch"]
            and observation.head == prepared.commit
            and observed_ref == prepared.commit
            and observation.clean
        ):
            original_ref = repository.ref_value(
                f"refs/heads/{effect.authority['original_branch']}"
            )
            if original_ref != effect.authority["original_head"]:
                self.record_effect_observation(
                    lock,
                    effect.operation_id,
                    {"observation": current, "reason": "original_branch_moved"},
                    status="ambiguous",
                )
                _hold("original branch moved during provisional CAS", "STORE_EFFECT_CONTRADICTION")
            self._complete_provisional_effect(
                lock, effect, prepared, observation.head
            )
            return EffectReconciliation(
                status="completed",
                effect=self.get_effect(effect.operation_id),
                detail="provisional commit complete",
            )
        if (
            observation.branch == effect.expected_before["branch"]
            and observation.head == effect.expected_before["head"]
            and observed_ref == effect.expected_before["object"]
        ):
            original_ref = repository.ref_value(
                f"refs/heads/{effect.authority['original_branch']}"
            )
            if original_ref != effect.authority["original_head"]:
                updated = self.record_effect_observation(
                    lock,
                    effect.operation_id,
                    {"observation": current, "reason": "original_branch_moved"},
                    status="ambiguous",
                )
                _hold("original branch moved during provisional preparation", "STORE_EFFECT_CONTRADICTION")
            if prepared is None and effect.status == "intended":
                expected_snapshot = {
                    key: effect.expected_before[key]
                    for key in (
                        "branch",
                        "head",
                        "tree",
                        "changes",
                        "content_identity",
                        "index_matches_head",
                        "worktree_matches_index",
                        "index_sha256",
                        "status_sha256",
                        "in_progress",
                    )
                    if key in effect.expected_before
                }
                if observation.snapshot() == expected_snapshot:
                    return EffectReconciliation(
                        status="retry",
                        effect=self.get_effect(effect.operation_id),
                        detail="assignment preparation has not started",
                    )
            elif prepared is not None:
                expected_paths = set(prepared.changed_paths)
                if (
                    repository.index_tree() == prepared.tree
                    and observation.worktree_matches_index
                    and set(repository.staged_paths()) == expected_paths
                    and set(observation.changed_paths) == expected_paths
                    and all(
                        change.record_type != b"?"
                        for change in observation.changes
                    )
                    and not observation.in_progress
                ):
                    self.record_effect_observation(
                        lock,
                        effect.operation_id,
                        {"observation": current, "reason": "prepared_not_published"},
                    )
                    return EffectReconciliation(
                        status="retry_prepared",
                        effect=self.get_effect(effect.operation_id),
                        detail="exact prepared tree is staged but the ref CAS has not run",
                    )
        updated = self.record_effect_observation(
            lock,
            effect.operation_id,
            {"observation": current, "reason": "contradictory_provisional_state"},
            status="ambiguous",
        )
        raise Hold(
            "provisional commit effect contradicts the retained anchor state",
            code="STORE_EFFECT_CONTRADICTION",
            stage="store",
            next_action="preserve the branch, index and workspace for reconciliation",
        )

    def _complete_provisional_effect(
        self,
        lock: RepositoryLock,
        effect: PendingEffectRecord,
        prepared: PreparedWorkspaceCommit,
        observed_ref: str,
    ) -> AnchorRecord:
        attempt = self.get_attempt(str(effect.attempt_id))
        sequence = int(effect.recovery.get("sequence", self._next_anchor_sequence(attempt.attempt_id)))
        existing = self._connection.execute(
            "SELECT * FROM provisional_anchor WHERE attempt_id = ? AND commit_id = ?",
            (attempt.attempt_id, prepared.commit),
        ).fetchone()
        with self._transaction() as connection:
            if existing is None:
                connection.execute(
                    "INSERT INTO provisional_anchor(anchor_id, attempt_id, sequence, "
                    "commit_id, tree_id, parent_commit, assignment_id, "
                    "changed_paths_json, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        f"anc_{uuid.uuid4().hex}",
                        attempt.attempt_id,
                        sequence,
                        prepared.commit,
                        prepared.tree,
                        prepared.parent,
                        effect.authority.get("assignment"),
                        _canonical_json(_encode_paths(prepared.changed_paths)),
                        _now(),
                    ),
                )
            connection.execute(
                "UPDATE endpoint_attempt SET status = 'integrating', "
                "last_safe_provisional_commit = ?, updated_at = ? WHERE attempt_id = ?",
                (prepared.commit, _now(), attempt.attempt_id),
            )
            assignment_id = effect.authority.get("assignment")
            if isinstance(assignment_id, str):
                connection.execute(
                    "UPDATE assignment SET status = 'saved', updated_at = ? "
                    "WHERE assignment_id = ?",
                    (_now(), assignment_id),
                )
            self._append_effect_observation(
                connection,
                effect.operation_id,
                {"observation": {"ref": effect.expected_after["ref"], "object": observed_ref}},
                status="completed",
            )
        return self._anchor_by_commit(attempt.attempt_id, prepared.commit)

    def create_final_candidate(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        attempt_id: str,
        *,
        candidate_id: str,
    ) -> CandidateRecord:
        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        self._require_run_active(run)
        self._require_attempt_mutable(
            attempt, {"integrating", "candidate", "repairing"}
        )
        self._require_current_run_baseline(run, repository)
        identifier = _require_identifier(candidate_id, label="candidate id")
        if not attempt.integration_branch or not attempt.last_safe_provisional_commit:
            _hold("no active provisional anchor is available for a candidate", "STORE_ANCHOR_REQUIRED")
        evidenced = self._connection.execute(
            "SELECT candidate_id, commit_id, status FROM candidate "
            "WHERE attempt_id = ? AND (validation_json != '{}' OR review_json != '{}')",
            (attempt_id,),
        ).fetchall()
        for row in evidenced:
            if str(row["status"]) in {"superseded", "rejected"}:
                continue
            if (
                str(row["commit_id"]) == attempt.last_safe_provisional_commit
                or not repository.is_ancestor(
                    str(row["commit_id"]), attempt.last_safe_provisional_commit
                )
            ):
                raise Hold(
                    "repair candidate would not descend from the evidenced candidate",
                    code="STORE_CANDIDATE_EVIDENCE_STALE",
                    stage="store",
                    next_action="adopt the candidate before creating repair work",
                )
        authority = self._authority(
            project,
            run,
            attempt,
            expected_branch=attempt.integration_branch,
            expected_head=attempt.last_safe_provisional_commit,
        )
        effect = self._unresolved_effect()
        prepared: CommitObservation | None = None
        if effect is None:
            admission = repository.verify_admission(
                lock, authority, require_clean=True
            )
            effect = self.begin_effect(
                lock,
                project_id=run.project_id,
                run_id=run.run_id,
                attempt_id=attempt_id,
                candidate_id=None,
                operation_kind=CANDIDATE_KIND,
                authority={
                    "candidate_id": identifier,
                    "attempt": attempt_id,
                    "endpoint": attempt.endpoint_commit,
                    "tree": admission.tree,
                },
                expected_before=admission.snapshot(),
                expected_after={"commit": None, "tree": admission.tree},
                recovery={
                    "action": "recover exact observed candidate commit or HOLD"
                },
            )
            self.start_effect(lock, effect.operation_id)
            prepared = repository.create_provisional_commit(
                lock, authority, admission.tree
            )
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {
                    "commit": prepared.commit,
                    "tree": prepared.tree,
                    "parent": prepared.parents[0],
                },
            )
        else:
            if (
                effect.operation_kind != CANDIDATE_KIND
                or effect.attempt_id != attempt_id
                or effect.authority.get("candidate_id") != identifier
            ):
                _hold("a different external effect is pending", "STORE_EFFECT_PENDING")
            reconciliation = self.reconcile_pending_effect(lock, repository)
            if reconciliation.status == "completed":
                return self.get_candidate(str(effect.authority["candidate_id"]))
            if reconciliation.status != "retry":
                _hold("final candidate creation cannot be resumed safely", "STORE_EFFECT_AMBIGUOUS")
            prepared = self._commit_from_effect(effect)
            if prepared is None:
                admission = repository.verify_admission(
                    lock, authority, require_clean=True
                )
                prepared = repository.create_provisional_commit(
                    lock, authority, admission.tree
                )
                self.record_effect_observation(
                    lock,
                    effect.operation_id,
                    {
                        "commit": prepared.commit,
                        "tree": prepared.tree,
                        "parent": prepared.parents[0],
                    },
                )
            effect = reconciliation.effect
        assert prepared is not None
        repository.retain_candidate(lock, authority, identifier, prepared.commit)
        candidate = self._complete_candidate_effect(
            lock, repository, effect, prepared
        )
        return candidate

    def create_initial_candidate(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        attempt_id: str,
        *,
        candidate_id: str,
    ) -> CandidateRecord:
        """Bind the supplied imported pair's fork commit as the exact candidate.

        Initial checkpoint acceptance has no draft, no integration branch and no
        synthesized commit: the subject under acceptance is the operator-supplied
        accepted fork commit itself, so the accepted-ref CAS may only move that
        exact commit.  An endpoint attempt is still required because the claim
        under test is "this fork commit already maintains this upstream endpoint";
        that endpoint must be one of the commit's actual parents, which is the
        topology a merge-based import produces rather than the sole-parent
        net-delta topology an ordinary candidate has.  Everything after this
        binding - validation, review, frozen authority, promotion CAS and
        checkpoint - is the ordinary acceptance mechanism.
        """

        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        self._require_run_active(run)
        self._require_attempt_mutable(attempt, {"selected"})
        self._require_current_run_baseline(run, repository)
        identifier = _require_identifier(candidate_id, label="candidate id")
        if self.latest_checkpoint(project.project_id) is not None:
            raise Hold(
                "the project already has an accepted checkpoint; initial "
                "acceptance applies only to a supplied imported pair",
                code="STORE_INITIAL_ACCEPTANCE_CONFLICT",
                stage="store",
                next_action="advance the accepted checkpoint with an ordinary candidate",
            )
        if attempt.draft_tree is not None or attempt.initial_provisional_commit:
            _hold(
                "a draft was prepared for this attempt, so it is no longer the "
                "unadvanced imported pair",
                "STORE_INITIAL_ACCEPTANCE_CONFLICT",
            )
        if run.base_fork_commit != project.accepted_fork_commit:
            _hold("run fork baseline differs from the supplied fork commit", "STORE_RUN_BASELINE_STALE")
        fork = project.accepted_fork_commit
        authority = self._authority(
            project,
            run,
            attempt,
            expected_branch=run.original_branch,
            expected_head=run.original_head_commit,
        )
        effect = self._unresolved_effect()
        if effect is not None:
            if (
                effect.operation_kind != INITIAL_CANDIDATE_KIND
                or effect.attempt_id != attempt_id
                or effect.authority.get("candidate_id") != identifier
            ):
                _hold("a different external effect is pending", "STORE_EFFECT_PENDING")
            reconciliation = self.reconcile_pending_effect(lock, repository)
            if reconciliation.status == "completed":
                return self.get_candidate(identifier)
            if reconciliation.status != "retry":
                _hold(
                    "initial candidate binding cannot be resumed safely",
                    "STORE_EFFECT_AMBIGUOUS",
                )
            effect = reconciliation.effect
        else:
            admission = repository.verify_admission(lock, authority, require_clean=True)
            details = repository.commit_details(fork)
            if admission.head != fork or admission.tree != details.tree:
                raise Hold(
                    "the checkout does not present the exact supplied fork commit",
                    code="GIT_INITIAL_SUBJECT_MOVED",
                    stage="store",
                    next_action="restore the supplied fork commit before acceptance",
                )
            if attempt.endpoint_commit not in details.parents:
                raise Hold(
                    "the selected endpoint is not an upstream parent of the supplied "
                    "fork commit",
                    code="GIT_INITIAL_ENDPOINT_NOT_PARENT",
                    stage="store",
                    next_action=(
                        "select the upstream commit the fork actually merged, or "
                        "import the endpoint into the fork line first"
                    ),
                )
            effect = self.begin_effect(
                lock,
                project_id=run.project_id,
                run_id=run.run_id,
                attempt_id=attempt_id,
                candidate_id=None,
                operation_kind=INITIAL_CANDIDATE_KIND,
                authority={
                    "candidate_id": identifier,
                    "attempt": attempt_id,
                    "endpoint": attempt.endpoint_commit,
                    "accepted_fork": fork,
                },
                expected_before=admission.snapshot(),
                expected_after={
                    "commit": fork,
                    "tree": details.tree,
                    "acceptance": "initial",
                },
                recovery={
                    "action": (
                        "observe the supplied fork commit; initial acceptance "
                        "never synthesizes a commit"
                    )
                },
            )
            self.start_effect(lock, effect.operation_id)
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {
                    "commit": fork,
                    "tree": details.tree,
                    "parent": details.parents[0] if details.parents else "",
                },
            )
            effect = self.get_effect(effect.operation_id)
        prepared = self._commit_from_effect(effect)
        if prepared is None:
            _hold(
                "initial candidate effect has no observed commit",
                "STORE_EFFECT_AMBIGUOUS",
            )
        assert prepared is not None
        repository.retain_candidate(lock, authority, identifier, prepared.commit)
        with self._transaction() as connection:
            current = connection.execute(
                "SELECT * FROM endpoint_attempt WHERE attempt_id = ?", (attempt_id,)
            ).fetchone()
            if current["draft_tree"] is not None:
                _hold("endpoint attempt already has draft evidence", "STORE_DRAFT_CONFLICT")
            sequence = self._next_anchor_sequence(attempt_id)
            if connection.execute(
                "SELECT 1 FROM provisional_anchor WHERE attempt_id = ? AND commit_id = ?",
                (attempt_id, prepared.commit),
            ).fetchone() is None:
                connection.execute(
                    "INSERT INTO provisional_anchor(anchor_id, attempt_id, sequence, "
                    "commit_id, tree_id, parent_commit, assignment_id, "
                    "changed_paths_json, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        f"anc_{uuid.uuid4().hex}",
                        attempt_id,
                        sequence,
                        prepared.commit,
                        prepared.tree,
                        prepared.parents[0] if prepared.parents else "",
                        None,
                        "[]",
                        _now(),
                    ),
                )
            connection.execute(
                "UPDATE endpoint_attempt SET status = 'candidate', "
                "last_safe_provisional_commit = ?, updated_at = ? WHERE attempt_id = ?",
                (prepared.commit, _now(), attempt_id),
            )
            existing = connection.execute(
                "SELECT * FROM candidate WHERE candidate_id = ?", (identifier,)
            ).fetchone()
            if existing is None:
                connection.execute(
                    "INSERT INTO candidate(candidate_id, run_id, attempt_id, commit_id, "
                    "tree_id, parent_commit, upstream_commit, fork_commit, endpoint_commit, "
                    "authority_json, status, validation_json, review_json, created_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        identifier,
                        run.run_id,
                        attempt_id,
                        prepared.commit,
                        prepared.tree,
                        prepared.parents[0] if prepared.parents else "",
                        run.base_upstream_commit,
                        run.base_fork_commit,
                        attempt.endpoint_commit,
                        _canonical_json(run.frozen_authority),
                        "final",
                        "{}",
                        "{}",
                        _now(),
                    ),
                )
            elif (
                str(existing["commit_id"]) != prepared.commit
                or str(existing["tree_id"]) != prepared.tree
            ):
                _hold(
                    "candidate identity conflicts with durable candidate state",
                    "STORE_CANDIDATE_CONFLICT",
                )
            self._append_effect_observation(
                connection,
                effect.operation_id,
                {
                    "completed": True,
                    "candidate_id": identifier,
                    "commit": prepared.commit,
                },
                status="completed",
            )
        return self.get_candidate(identifier)

    def _reconcile_initial_candidate_effect(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        effect: PendingEffectRecord,
    ) -> EffectReconciliation:
        """Decide whether the exact supplied fork commit was already bound.

        Initial acceptance writes no new commit, so recovery is observational:
        the candidate row either already exists for this effect, or the
        workspace still sits at the expected subject and the binding can be
        retried without synthesizing anything.
        """

        observation = repository.observe()
        prepared = self._commit_from_effect(effect)
        if (
            prepared is not None
            and prepared.commit == effect.expected_after.get("commit")
            and prepared.tree == effect.expected_after.get("tree")
        ):
            row = self._connection.execute(
                "SELECT * FROM candidate WHERE candidate_id = ?",
                (str(effect.authority["candidate_id"]),),
            ).fetchone()
            if row is not None:
                self.record_effect_observation(
                    lock,
                    effect.operation_id,
                    {
                        "observation": {"candidate": str(row["candidate_id"])},
                        "reason": "initial_candidate_already_bound",
                    },
                )
                return EffectReconciliation(
                    status="completed",
                    effect=self.get_effect(effect.operation_id),
                    detail="the exact supplied fork commit is already bound",
                )
        if observation.snapshot() == effect.expected_before:
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {
                    "observation": {
                        "branch": observation.branch,
                        "head": observation.head,
                    },
                    "reason": "initial_candidate_not_applied",
                },
            )
            return EffectReconciliation(
                status="retry",
                effect=self.get_effect(effect.operation_id),
                detail="initial candidate binding can be retried safely",
            )
        self.record_effect_observation(
            lock,
            effect.operation_id,
            {
                "observation": {
                    "branch": observation.branch,
                    "head": observation.head,
                    "clean": observation.clean,
                },
                "reason": "contradictory_initial_candidate_subject",
            },
            status="ambiguous",
        )
        _hold(
            "the supplied fork commit subject contradicts the recorded effect",
            "STORE_EFFECT_CONTRADICTION",
        )

    def _commit_from_effect(
        self, effect: PendingEffectRecord
    ) -> CommitObservation | None:
        for observation in reversed(effect.observations):
            if not isinstance(observation, dict):
                continue
            if not all(observation.get(key) is not None for key in ("commit", "tree", "parent")):
                continue
            parent = str(observation["parent"])
            return CommitObservation(
                commit=str(observation["commit"]),
                tree=str(observation["tree"]),
                parents=(parent,) if parent else (),
            )
        return None

    def _complete_candidate_effect(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        effect: PendingEffectRecord,
        prepared: CommitObservation,
    ) -> CandidateRecord:
        candidate_id = str(effect.authority["candidate_id"])
        run = self.get_run(effect.run_id)
        attempt = self.get_attempt(str(effect.attempt_id))
        details = repository.commit_details(prepared.commit)
        if (
            details.tree != prepared.tree
            or details.parents != (attempt.endpoint_commit,)
        ):
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"reason": "candidate_commit_contradiction"},
                status="ambiguous",
            )
            _hold("final candidate commit identity is contradictory", "STORE_CANDIDATE_INVALID")
        created = _now()
        with self._transaction() as connection:
            existing = connection.execute(
                "SELECT * FROM candidate WHERE candidate_id = ?", (candidate_id,)
            ).fetchone()
            if existing is None:
                for row in connection.execute(
                    "SELECT candidate_id, commit_id, status FROM candidate "
                    "WHERE attempt_id = ? AND candidate_id != ? "
                    "AND (validation_json != '{}' OR review_json != '{}')",
                    (attempt.attempt_id, candidate_id),
                ).fetchall():
                    if str(row["status"]) in {"superseded", "rejected"}:
                        continue
                    if (
                        str(row["commit_id"]) != attempt.last_safe_provisional_commit
                        and repository.is_ancestor(
                            str(row["commit_id"]),
                            attempt.last_safe_provisional_commit,
                        )
                    ):
                        connection.execute(
                            "UPDATE candidate SET status = 'superseded' "
                            "WHERE candidate_id = ?",
                            (str(row["candidate_id"]),),
                        )
                connection.execute(
                    "INSERT INTO candidate(candidate_id, run_id, attempt_id, commit_id, "
                    "tree_id, parent_commit, upstream_commit, fork_commit, endpoint_commit, "
                    "authority_json, status, validation_json, review_json, created_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        candidate_id,
                        run.run_id,
                        attempt.attempt_id,
                        prepared.commit,
                        prepared.tree,
                        attempt.endpoint_commit,
                        run.base_upstream_commit,
                        run.base_fork_commit,
                        attempt.endpoint_commit,
                        _canonical_json(run.frozen_authority),
                        "final",
                        "{}",
                        "{}",
                        created,
                    ),
                )
            elif (
                str(existing["commit_id"]) != prepared.commit
                or str(existing["tree_id"]) != prepared.tree
            ):
                _hold("candidate identity conflicts with durable candidate state", "STORE_CANDIDATE_CONFLICT")
            self._append_effect_observation(
                connection,
                effect.operation_id,
                {
                    "completed": True,
                    "candidate_id": candidate_id,
                    "commit": prepared.commit,
                },
                status="completed",
            )
        return self.get_candidate(candidate_id)

    def _reconcile_candidate_effect(
        self, lock: RepositoryLock, repository: GitRepository, effect: PendingEffectRecord
    ) -> EffectReconciliation:
        observation = repository.observe()
        prepared = self._commit_from_effect(effect)
        candidate_id = str(effect.authority["candidate_id"])
        if prepared is not None:
            if observation.snapshot() == effect.expected_before:
                run = self.get_run(effect.run_id)
                attempt = self.get_attempt(str(effect.attempt_id))
                project = self.get_project(run.project_id)
                authority = self._authority(
                    project,
                    run,
                    attempt,
                    expected_branch=str(observation.branch),
                    expected_head=observation.head,
                )
                repository.retain_candidate(
                    lock, authority, candidate_id, prepared.commit
                )
                candidate = self._complete_candidate_effect(
                    lock, repository, effect, prepared
                )
                return EffectReconciliation(
                    status="completed",
                    effect=self.get_effect(effect.operation_id),
                    detail=f"final candidate {candidate.candidate_id} completed",
                )
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"reason": "candidate_workspace_changed", "snapshot": observation.snapshot()},
                status="ambiguous",
            )
            _hold("final candidate object exists but the workspace moved", "STORE_EFFECT_CONTRADICTION")
        if (
            effect.status == "intended"
            and observation.snapshot() == effect.expected_before
        ):
            return EffectReconciliation(
                status="retry",
                effect=self.get_effect(effect.operation_id),
                detail="final candidate creation was not started",
            )
        self.record_effect_observation(
            lock,
            effect.operation_id,
            {"reason": "candidate_state_unknown", "snapshot": observation.snapshot()},
            status="ambiguous",
        )
        _hold("final candidate creation state is unknown", "STORE_EFFECT_CONTRADICTION")

    def adopt_candidate_for_repair(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        candidate_id: str,
    ) -> CandidateRecord:
        candidate = self.get_candidate(candidate_id)
        run = self.get_run(candidate.run_id)
        attempt = self.get_attempt(candidate.attempt_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        self._require_run_active(run)
        self._require_attempt_mutable(
            attempt, {"integrating", "candidate", "repairing"}
        )
        self._require_candidate_editable(candidate)
        self._require_current_run_baseline(run, repository)
        accepted = self._connection.execute(
            "SELECT checkpoint_id FROM checkpoint WHERE candidate_commit = ?",
            (candidate.commit_id,),
        ).fetchone()
        if accepted is not None:
            _hold("an accepted candidate cannot be repaired or replaced", "STORE_CANDIDATE_ACCEPTED")
        if not attempt.integration_branch or not attempt.last_safe_provisional_commit:
            _hold("candidate adoption requires the integration branch", "STORE_BRANCH_NOT_ACTIVE")
        branch = attempt.integration_branch
        branch_ref = f"refs/heads/{branch}"
        effect = self._unresolved_effect()
        observation = repository.observe()
        if (
            effect is None
            and attempt.status == "candidate"
            and attempt.last_safe_provisional_commit == candidate.commit_id
            and observation.branch == branch
            and observation.head == candidate.commit_id
            and observation.tree == candidate.tree_id
            and observation.clean
        ):
            return candidate
        if effect is None:
            authority = self._authority(
                project,
                run,
                attempt,
                expected_branch=branch,
                expected_head=attempt.last_safe_provisional_commit,
            )
            admission = repository.verify_admission(
                lock, authority, require_clean=True
            )
            expected = repository.commit_details(candidate.commit_id)
            if (
                expected.tree != admission.tree
                or expected.parents != (attempt.endpoint_commit,)
            ):
                _hold("candidate cannot be adopted onto the integration tree", "STORE_CANDIDATE_ADOPTION_INVALID")
            effect = self.begin_effect(
                lock,
                project_id=run.project_id,
                run_id=run.run_id,
                attempt_id=attempt.attempt_id,
                candidate_id=candidate.candidate_id,
                operation_kind=CANDIDATE_ADOPTION_KIND,
                authority={
                    "candidate_id": candidate.candidate_id,
                    "candidate_commit": candidate.commit_id,
                    "candidate_tree": candidate.tree_id,
                    "endpoint": attempt.endpoint_commit,
                    "branch": branch,
                },
                expected_before={
                    **admission.snapshot(),
                    "ref": branch_ref,
                    "object": admission.head,
                    "temp_ref": branch_ref,
                    "temp_object": admission.head,
                    "original_ref": f"refs/heads/{run.original_branch}",
                    "original_object": run.original_head_commit,
                    "clean": True,
                },
                expected_after={
                    "branch": branch,
                    "head": candidate.commit_id,
                    "temp_ref": branch_ref,
                    "temp_object": candidate.commit_id,
                    "original_ref": f"refs/heads/{run.original_branch}",
                    "original_object": run.original_head_commit,
                    "tree": candidate.tree_id,
                    "clean": True,
                },
                recovery={
                    "action": "verify the exact integration ref and unchanged tree"
                },
            )
        elif (
            effect.operation_kind != CANDIDATE_ADOPTION_KIND
            or effect.candidate_id != candidate.candidate_id
        ):
            _hold("a different external effect is pending", "STORE_EFFECT_PENDING")
        else:
            reconciliation = self.reconcile_pending_effect(lock, repository)
            if reconciliation.status == "completed":
                return self.get_candidate(candidate_id)
            if reconciliation.status != "retry":
                _hold("candidate adoption cannot be resumed safely", "STORE_EFFECT_AMBIGUOUS")
            effect = reconciliation.effect
        self.start_effect(lock, effect.operation_id)
        authority = self._authority(
            project,
            run,
            attempt,
            expected_branch=str(effect.expected_before["branch"]),
            expected_head=str(effect.expected_before["head"]),
        )
        repository.adopt_candidate_commit(
            lock, authority, candidate.commit_id
        )
        reconciliation = self._reconcile_candidate_adoption_effect(
            lock, repository, self.get_effect(effect.operation_id)
        )
        if reconciliation.status != "completed":
            _hold("candidate adoption did not reach exact completion", "STORE_EFFECT_AMBIGUOUS")
        return self.get_candidate(candidate_id)

    def restore_original_workspace(
        self, lock: RepositoryLock, repository: GitRepository, run_id: str
    ):
        run = self.get_run(run_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        effect = self._unresolved_effect()
        observation = repository.observe()
        if (
            effect is None
            and observation.branch == run.original_branch
            and observation.head == run.original_head_commit
            and observation.clean
        ):
            return observation
        if effect is None:
            controller_branches = {
                str(row["integration_branch"])
                for row in self._connection.execute(
                    "SELECT integration_branch FROM endpoint_attempt "
                    "WHERE run_id = ? AND integration_branch IS NOT NULL",
                    (run.run_id,),
                ).fetchall()
            }
            if observation.branch not in controller_branches:
                _hold("original workspace restore requires a controller-owned workspace", "STORE_WORKSPACE_SOURCE_UNSUPPORTED")
        branch_ref = f"refs/heads/{run.original_branch}"
        if effect is None:
            effect = self.begin_effect(
                lock,
                project_id=run.project_id,
                run_id=run.run_id,
                attempt_id=None,
                candidate_id=None,
                operation_kind=ORIGINAL_RESTORE_KIND,
                authority={
                    "branch": run.original_branch,
                    "commit": run.original_head_commit,
                },
                expected_before={
                    "branch": observation.branch,
                    "head": observation.head,
                    "temp_ref": branch_ref,
                    "temp_object": repository.ref_value(branch_ref),
                    "original_ref": branch_ref,
                    "original_object": run.original_head_commit,
                    "clean": True,
                },
                expected_after={
                    "branch": run.original_branch,
                    "head": run.original_head_commit,
                    "temp_ref": branch_ref,
                    "temp_object": run.original_head_commit,
                    "original_ref": branch_ref,
                    "original_object": run.original_head_commit,
                    "tree": repository.tree_of(run.original_head_commit),
                    "clean": True,
                },
                recovery={
                    "action": "verify the unchanged original branch and clean workspace"
                },
            )
        elif effect.operation_kind != ORIGINAL_RESTORE_KIND:
            _hold("a different external effect is pending", "STORE_EFFECT_PENDING")
        else:
            reconciliation = self.reconcile_pending_effect(lock, repository)
            if reconciliation.status == "completed":
                return repository.observe()
            if reconciliation.status != "retry":
                _hold("original workspace restoration cannot be resumed safely", "STORE_EFFECT_AMBIGUOUS")
            effect = reconciliation.effect
        self.start_effect(lock, effect.operation_id)
        authority = OperationAuthority(
            project_id=project.project_id,
            run_id=run.run_id,
            attempt_id="",
            checkout=Path(project.checkout_path),
            accepted_upstream=run.base_upstream_commit,
            accepted_fork=run.base_fork_commit,
            selected_endpoint=run.pinned_target_commit,
            ultimate_target=run.pinned_target_commit,
            original_branch=run.original_branch,
            original_head=run.original_head_commit,
            expected_branch=str(effect.expected_before["branch"]),
            expected_head=str(effect.expected_before["head"]),
        )
        repository.activate_integration_branch(
            lock,
            authority,
            run.original_branch,
            run.original_head_commit,
            allow_original_branch=True,
        )
        reconciliation = self._reconcile_branch_effect(
            lock, repository, self.get_effect(effect.operation_id), update_attempt=False
        )
        if reconciliation.status != "completed":
            _hold("original workspace did not reach exact durable completion", "STORE_EFFECT_AMBIGUOUS")
        return repository.observe()

    def get_candidate(self, candidate_id: str) -> CandidateRecord:
        row = self._connection.execute(
            "SELECT * FROM candidate WHERE candidate_id = ?", (candidate_id,)
        ).fetchone()
        if row is None:
            _hold(f"unknown candidate: {candidate_id}", "STORE_CANDIDATE_UNKNOWN")
        return _candidate_record(row)

    def _record_candidate_evidence(
        self,
        lock: RepositoryLock,
        candidate_id: str,
        evidence: Mapping[str, Any],
        *,
        kind: str,
    ) -> CandidateRecord:
        candidate = self.get_candidate(candidate_id)
        run = self.get_run(candidate.run_id)
        self._require_lock(lock, project_id=run.project_id)
        self._require_candidate_editable(candidate)
        payload = dict(evidence)
        if payload.get("candidate_commit") != candidate.commit_id:
            raise SecurityViolation(
                f"{kind} evidence does not bind the exact candidate commit",
                code=f"STORE_{kind.upper()}_CANDIDATE_MISMATCH",
                stage="store",
            )
        existing = candidate.validation if kind == "validation" else candidate.review
        if existing and existing != payload:
            _hold(f"{kind} evidence is already durable and cannot be silently replaced", "STORE_CANDIDATE_EVIDENCE_IMMUTABLE")
        column = "validation_json" if kind == "validation" else "review_json"
        with self._transaction() as connection:
            connection.execute(
                f"UPDATE candidate SET {column} = ? WHERE candidate_id = ?",
                (_canonical_json(payload), candidate_id),
            )
        return self.get_candidate(candidate_id)

    def record_validation_evidence(
        self, lock: RepositoryLock, candidate_id: str, evidence: Mapping[str, Any]
    ) -> CandidateRecord:
        return self._record_candidate_evidence(
            lock, candidate_id, evidence, kind="validation"
        )

    def record_review_evidence(
        self, lock: RepositoryLock, candidate_id: str, evidence: Mapping[str, Any]
    ) -> CandidateRecord:
        return self._record_candidate_evidence(
            lock, candidate_id, evidence, kind="review"
        )

    def prepare_promotion(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        candidate_id: str,
    ) -> PendingEffectRecord:
        candidate = self.get_candidate(candidate_id)
        run = self.get_run(candidate.run_id)
        attempt = self.get_attempt(candidate.attempt_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        self._require_run_active(run)
        self._require_attempt_mutable(attempt, {"candidate"})
        self._require_candidate_editable(candidate)
        accepted_ref = accepted_ref_for(project.project_id)
        existing = self._unresolved_effect()
        if existing is not None:
            if (
                existing.operation_kind == PROMOTION_KIND
                and existing.candidate_id == candidate_id
                and existing.authority.get("accepted_ref") == accepted_ref
            ):
                return existing
            _hold("a different external effect is pending", "STORE_EFFECT_PENDING")
        blockers = self._promotion_blockers(project, run, attempt, candidate, repository)
        if blockers:
            raise Hold(
                "promotion is blocked: " + ", ".join(blockers),
                code="PROMOTION_BLOCKED",
                stage="store",
                next_action="close the listed obligations or provide exact evidence",
            )
        observed_old = repository.ref_value(accepted_ref)
        previous = (
            None
            if run.accepted_checkpoint_id is None
            else self.get_checkpoint(run.accepted_checkpoint_id)
        )
        if previous is None:
            if observed_old is not None:
                raise Hold(
                    "accepted ref already exists without an accepted checkpoint",
                    code="PROMOTION_UNKNOWN_REF",
                    stage="store",
                    next_action="reconcile the existing accepted ref before promotion",
                )
        else:
            if previous.accepted_ref != accepted_ref:
                _hold("accepted ref differs from the prior accepted checkpoint", "PROMOTION_REF_AUTHORITY_MISMATCH")
            if observed_old != previous.candidate_commit:
                _hold("accepted ref does not equal the prior accepted candidate", "PROMOTION_PRIOR_REF_MISMATCH")
        before = {"ref": accepted_ref, "object": observed_old}
        after = {
            "ref": accepted_ref,
            "object": candidate.commit_id,
            "tree": candidate.tree_id,
        }
        return self.begin_effect(
            lock,
            project_id=run.project_id,
            run_id=run.run_id,
            attempt_id=attempt.attempt_id,
            candidate_id=candidate.candidate_id,
            operation_kind=PROMOTION_KIND,
            authority={
                "accepted_ref": accepted_ref,
                "candidate_id": candidate.candidate_id,
                "candidate_commit": candidate.commit_id,
                "candidate_tree": candidate.tree_id,
                "parent_checkpoint_id": run.accepted_checkpoint_id,
                "prior_upstream_commit": run.base_upstream_commit,
                "prior_fork_commit": run.base_fork_commit,
                "validation": candidate.validation,
                "review": candidate.review,
                "frozen_authority": run.frozen_authority,
            },
            expected_before=before,
            expected_after=after,
            recovery={
                "action": "observe the accepted ref, never replay an unknown CAS",
                "status": "intent recorded before accepted-ref compare-and-swap",
            },
        )

    def promote_candidate(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        candidate_id: str,
    ) -> PromotionResult:
        candidate = self.get_candidate(candidate_id)
        run = self.get_run(candidate.run_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        accepted_ref = accepted_ref_for(project.project_id)
        completed = self._connection.execute(
            "SELECT * FROM checkpoint WHERE candidate_commit = ?",
            (candidate.commit_id,),
        ).fetchone()
        if completed is not None:
            checkpoint = _checkpoint_record(completed)
            if checkpoint.accepted_ref != accepted_ref:
                _hold("accepted checkpoint ref is not the project authority ref", "PROMOTION_REF_AUTHORITY_MISMATCH")
            observed = repository.ref_value(checkpoint.accepted_ref)
            if observed != checkpoint.candidate_commit:
                _hold("completed checkpoint disagrees with the accepted ref", "PROMOTION_COMPLETION_CONTRADICTION")
            effect = self.get_effect(str(checkpoint.operation_id))
            return PromotionResult(
                checkpoint=checkpoint,
                effect=effect,
                observed_ref_commit=observed,
            )
        effect = self._unresolved_effect()
        if effect is None:
            effect = self.prepare_promotion(lock, repository, candidate_id)
        elif effect.operation_kind != PROMOTION_KIND:
            _hold("a different external effect is pending", "STORE_EFFECT_PENDING")
        elif effect.candidate_id != candidate_id:
            _hold("pending promotion belongs to a different candidate", "PROMOTION_CANDIDATE_SUBSTITUTION")
        if effect.status == "ambiguous":
            raise Hold(
                "pending promotion is ambiguous and must be reconciled",
                code="PROMOTION_AMBIGUOUS",
                stage="store",
                next_action="inspect the exact accepted ref and preserve the contradiction",
            )
        reconciliation = self.reconcile_pending_effect(lock, repository)
        if reconciliation.status == "completed":
            checkpoint = self.checkpoint_for_operation(effect.operation_id)
            observed = repository.ref_value(str(effect.expected_after["ref"]))
            if checkpoint is None or observed != checkpoint.candidate_commit:
                _hold("completed promotion lacks an exact checkpoint/ref agreement", "PROMOTION_COMPLETION_CONTRADICTION")
            return PromotionResult(
                checkpoint=checkpoint,
                effect=reconciliation.effect,
                observed_ref_commit=observed,
            )
        if reconciliation.status != "retry":
            _hold("promotion cannot be replayed safely", "PROMOTION_AMBIGUOUS")
        effect = reconciliation.effect
        attempt = self.get_attempt(candidate.attempt_id)
        blockers = self._promotion_blockers(
            project, run, attempt, candidate, repository, effect.operation_id
        )
        if blockers:
            raise Hold(
                "promotion retry prerequisites changed: " + ", ".join(blockers),
                code="PROMOTION_BLOCKED",
                stage="store",
                next_action="repair the exact evidence before retrying the CAS",
            )
        if (
            repository.ref_value(str(effect.expected_after["ref"]))
            != effect.expected_before["object"]
        ):
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {
                    "reason": "retry_ref_no_longer_expected_old",
                    "observed": repository.ref_value(
                        str(effect.expected_after["ref"])
                    ),
                },
                status="ambiguous",
            )
            _hold("accepted ref changed before the retry CAS", "PROMOTION_REF_CONTRADICTION")
        self.start_effect(lock, effect.operation_id)
        result = repository.update_ref_cas(
            lock,
            str(effect.expected_after["ref"]),
            str(effect.expected_after["object"]),
            None
            if effect.expected_before["object"] is None
            else str(effect.expected_before["object"]),
        )
        observed = repository.ref_value(str(effect.expected_after["ref"]))
        if not result.updated:
            current = {
                "ref": result.ref,
                "object": observed,
                "expected_old": effect.expected_before["object"],
                "expected_new": effect.expected_after["object"],
            }
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": current, "reason": "ref_cas_not_applied"},
            )
            if observed == effect.expected_before["object"]:
                raise Hold(
                    "accepted-ref CAS did not advance; retry only after revalidation",
                    code="PROMOTION_REF_UNCHANGED",
                    stage="store",
                    next_action="revalidate the exact candidate and retry the CAS",
                )
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": current, "reason": "unexpected_ref_object"},
                status="ambiguous",
            )
            _hold("accepted ref changed to an unexpected object", "PROMOTION_REF_CONTRADICTION")
        if observed != candidate.commit_id:
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": {"ref": result.ref, "object": observed}},
                status="ambiguous",
            )
            _hold("accepted ref does not equal the exact candidate after CAS", "PROMOTION_REF_CONTRADICTION")
        return self._complete_promotion(
            lock,
            repository,
            effect,
            observed,
            observation={"ref": result.ref, "object": observed},
        )

    def _reconcile_draft_effect(
        self, lock: RepositoryLock, repository: GitRepository, effect: PendingEffectRecord
    ) -> EffectReconciliation:
        observation = repository.observe()
        prepared_evidence = any(
            isinstance(item, dict)
            and (item.get("draft_tree") or item.get("initial_commit"))
            for item in effect.observations
        )
        if prepared_evidence:
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {
                    "reason": "draft_objects_may_exist_without_durable_record",
                    "snapshot": observation.snapshot(),
                },
                status="ambiguous",
            )
            raise Hold(
                "draft preparation was interrupted after immutable objects may exist",
                code="STORE_DRAFT_PREPARATION_UNCERTAIN",
                stage="store",
                next_action="preserve the objects and restart from the verified baseline",
            )
        if (
            effect.status == "intended"
            and observation.snapshot() == effect.expected_before
        ):
            return EffectReconciliation(
                status="retry",
                effect=self.get_effect(effect.operation_id),
                detail="draft preparation was not started",
            )
        self.record_effect_observation(
            lock,
            effect.operation_id,
            {"reason": "draft_workspace_changed", "snapshot": observation.snapshot()},
            status="ambiguous",
        )
        _hold("draft preparation state is unknown", "STORE_EFFECT_CONTRADICTION")

    def reconcile_pending_effect(
        self, lock: RepositoryLock, repository: GitRepository
    ) -> EffectReconciliation:
        effect = self._unresolved_effect()
        if effect is None:
            return EffectReconciliation(
                status="none", effect=None, detail="no unresolved external effect"
            )
        project = self.get_project(effect.project_id)
        self._require_lock(lock, project_id=project.project_id)
        _require_repository_identity(repository, project)
        if effect.status == "ambiguous":
            raise Hold(
                "pending external effect is already ambiguous",
                code="STORE_EFFECT_AMBIGUOUS",
                stage="store",
                next_action="preserve the observations and reconcile the exact state",
            )
        if effect.operation_kind == DRAFT_KIND:
            return self._reconcile_draft_effect(lock, repository, effect)
        if effect.operation_kind == BRANCH_KIND:
            return self._reconcile_branch_effect(lock, repository, effect)
        if effect.operation_kind == CANDIDATE_ADOPTION_KIND:
            return self._reconcile_candidate_adoption_effect(
                lock, repository, effect
            )
        if effect.operation_kind == ORIGINAL_RESTORE_KIND:
            return self._reconcile_branch_effect(
                lock, repository, effect, update_attempt=False
            )
        if effect.operation_kind == PROVISIONAL_KIND:
            return self._reconcile_provisional_effect(lock, repository, effect)
        if effect.operation_kind == CANDIDATE_KIND:
            return self._reconcile_candidate_effect(lock, repository, effect)
        if effect.operation_kind == INITIAL_CANDIDATE_KIND:
            return self._reconcile_initial_candidate_effect(
                lock, repository, effect
            )
        if effect.operation_kind == PROMOTION_KIND:
            return self._reconcile_promotion_effect(lock, repository, effect)
        updated = self.record_effect_observation(
            lock,
            effect.operation_id,
            {"reason": "unsupported_effect_kind"},
            status="ambiguous",
        )
        raise Hold(
            f"pending effect kind cannot be reconciled automatically: {effect.operation_kind}",
            code="STORE_EFFECT_UNSUPPORTED",
            stage="store",
            next_action="inspect the persisted authority and exact observations",
        )

    def _reconcile_promotion_effect(
        self, lock: RepositoryLock, repository: GitRepository, effect: PendingEffectRecord
    ) -> EffectReconciliation:
        checkpoint = self.checkpoint_for_operation(effect.operation_id)
        accepted_ref = str(effect.expected_after["ref"])
        observed = repository.ref_value(accepted_ref)
        current = {
            "ref": accepted_ref,
            "object": observed,
            "expected_old": effect.expected_before["object"],
            "expected_new": effect.expected_after["object"],
        }
        if checkpoint is not None:
            if observed != checkpoint.candidate_commit:
                self.record_effect_observation(
                    lock,
                    effect.operation_id,
                    {"observation": current, "reason": "completed_checkpoint_ref_disagrees"},
                    status="ambiguous",
                )
                _hold("completed promotion checkpoint disagrees with the accepted ref", "PROMOTION_COMPLETION_CONTRADICTION")
            updated = self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": current, "reason": "checkpoint_already_completed"},
                status="completed",
            )
            return EffectReconciliation(
                status="completed", effect=updated, detail="promotion already complete"
            )
        if observed == effect.expected_before["object"]:
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": current, "reason": "ref_cas_not_applied"},
            )
            return EffectReconciliation(
                status="retry",
                effect=self.get_effect(effect.operation_id),
                detail="accepted ref still equals the expected old identity",
            )
        if observed == effect.expected_after["object"]:
            try:
                result = self._complete_promotion(
                    lock,
                    repository,
                    effect,
                    observed,
                    observation={"ref": accepted_ref, "object": observed},
                )
            except Hold as exc:
                self.record_effect_observation(
                    lock,
                    effect.operation_id,
                    {"observation": current, "reason": exc.code},
                    status="ambiguous",
                )
                raise
            return EffectReconciliation(
                status="completed",
                effect=result.effect,
                detail="promotion checkpoint completed from the observed ref",
            )
        updated = self.record_effect_observation(
            lock,
            effect.operation_id,
            {"observation": current, "reason": "neither_expected_old_nor_candidate"},
            status="ambiguous",
        )
        raise Hold(
            "accepted ref contradicts both expected before and expected candidate",
            code="PROMOTION_REF_CONTRADICTION",
            stage="store",
            next_action="preserve the ref and prior checkpoint; do not overwrite it",
        )

    def _complete_promotion(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        effect: PendingEffectRecord,
        observed: str,
        *,
        observation: Mapping[str, Any],
    ) -> PromotionResult:
        candidate = self.get_candidate(str(effect.candidate_id))
        run = self.get_run(effect.run_id)
        attempt = self.get_attempt(candidate.attempt_id)
        project = self.get_project(run.project_id)
        blockers = self._promotion_blockers(
            project,
            run,
            attempt,
            candidate,
            repository,
            effect.operation_id,
            completion=True,
        )
        if blockers:
            _hold("promotion completion is blocked: " + ", ".join(blockers), "PROMOTION_BLOCKED")
        authorized_validation = effect.authority.get("validation")
        authorized_review = effect.authority.get("review")
        if (
            authorized_validation != candidate.validation
            or authorized_review != candidate.review
            or effect.authority.get("parent_checkpoint_id")
            != run.accepted_checkpoint_id
            or observed != candidate.commit_id
        ):
            _hold("pending promotion evidence or parent checkpoint changed", "PROMOTION_EVIDENCE_CHANGED")
        existing = self.checkpoint_for_operation(effect.operation_id)
        if existing is None:
            checkpoint_id = f"chk_{uuid.uuid4().hex}"
            frozen = FrozenAuthority.from_mapping(run.frozen_authority)
            parent = run.accepted_checkpoint_id
            # Acceptance kind is data-derived: the supplied fork commit itself
            # being promoted is initial checkpoint acceptance; any other candidate
            # is an ordinary net-delta migration, even on a project's first run.
            acceptance_kind = (
                "initial" if candidate.commit_id == run.base_fork_commit else "migration"
            )
            with self._transaction() as connection:
                connection.execute(
                    "INSERT INTO checkpoint(checkpoint_id, project_id, run_id, "
                    "parent_checkpoint_id, operation_id, acceptance_kind, "
                    "prior_upstream_commit, prior_fork_commit, upstream_commit, "
                    "fork_commit, selected_endpoint_commit, candidate_commit, "
                    "candidate_tree, authority_json, contract_sha256, keepers_sha256, "
                    "seams_sha256, profile_identity_json, constitution_version, "
                    "validation_json, review_json, accepted_ref, accepted_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        checkpoint_id,
                        project.project_id,
                        run.run_id,
                        parent,
                        effect.operation_id,
                        acceptance_kind,
                        run.base_upstream_commit,
                        run.base_fork_commit,
                        attempt.endpoint_commit,
                        candidate.commit_id,
                        attempt.endpoint_commit,
                        candidate.commit_id,
                        candidate.tree_id,
                        _canonical_json(frozen.as_dict()),
                        frozen.contract_sha256,
                        frozen.keepers_sha256,
                        frozen.seams_sha256,
                        _canonical_json(dict(frozen.profile_identity)),
                        frozen.constitution_version,
                        _canonical_json(authorized_validation),
                        _canonical_json(authorized_review),
                        str(effect.expected_after["ref"]),
                        _now(),
                    ),
                )
                self._append_effect_observation(
                    connection,
                    effect.operation_id,
                    {"observation": dict(observation)},
                    status="completed",
                )
                connection.execute(
                    "UPDATE run SET status = 'accepted', updated_at = ? WHERE run_id = ?",
                    (_now(), run.run_id),
                )
                connection.execute(
                    "UPDATE endpoint_attempt SET status = 'accepted', updated_at = ? "
                    "WHERE attempt_id = ?",
                    (_now(), attempt.attempt_id),
                )
                connection.execute(
                    "UPDATE candidate SET status = 'accepted' WHERE candidate_id = ?",
                    (candidate.candidate_id,),
                )
        else:
            checkpoint_id = existing.checkpoint_id
            self._append_effect_observation(
                self._connection,
                effect.operation_id,
                {"observation": dict(observation), "reason": "checkpoint_already_exists"},
                status="completed",
            )
        checkpoint = self.get_checkpoint(checkpoint_id)
        final_ref = repository.ref_value(str(effect.expected_after["ref"]))
        if final_ref != checkpoint.candidate_commit:
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {"observation": {"ref": checkpoint.accepted_ref, "object": final_ref}},
            )
            _hold("accepted ref changed after checkpoint completion", "PROMOTION_COMPLETION_CONTRADICTION")
        return PromotionResult(
            checkpoint=checkpoint,
            effect=self.get_effect(effect.operation_id),
            observed_ref_commit=final_ref,
        )

    def _promotion_blockers(
        self,
        project: ProjectRecord,
        run: RunRecord,
        attempt: AttemptRecord,
        candidate: CandidateRecord,
        repository: GitRepository,
        current_operation_id: str | None = None,
        completion: bool = False,
    ) -> list[str]:
        blockers: list[str] = []
        if run.status != "active":
            blockers.append("run_not_active")
        if attempt.status != "candidate":
            blockers.append(f"attempt_not_candidate:{attempt.status}")
        if attempt.last_safe_provisional_commit != candidate.commit_id:
            blockers.append("candidate_not_adopted")
        if candidate.status != "final":
            blockers.append("candidate_not_final")
        if candidate.attempt_id != attempt.attempt_id:
            blockers.append("candidate_attempt_mismatch")
        if candidate.commit_id == run.base_fork_commit and run.accepted_checkpoint_id is None:
            # The initial subject is an existing import.  Its endpoint is one of
            # its actual parents; it is not required to have a synthesized
            # sole-parent net-delta topology.
            if attempt.endpoint_commit not in repository.commit_details(candidate.commit_id).parents:
                blockers.append("initial_candidate_endpoint_not_parent")
        elif candidate.parent_commit != attempt.endpoint_commit:
            blockers.append("candidate_parent_not_endpoint")
        if candidate.endpoint_commit != attempt.endpoint_commit:
            blockers.append("candidate_endpoint_mismatch")
        if candidate.upstream_commit != run.base_upstream_commit:
            blockers.append("candidate_upstream_mismatch")
        if candidate.fork_commit != run.base_fork_commit:
            blockers.append("candidate_fork_mismatch")
        if _canonical_json(candidate.authority) != _canonical_json(run.frozen_authority):
            blockers.append("candidate_frozen_authority_mismatch")
        if _canonical_json(project.authority) != _canonical_json(run.frozen_authority):
            blockers.append("frozen_authority_changed")
        latest = self.latest_checkpoint(project.project_id)
        parent_id = run.accepted_checkpoint_id
        if latest is None:
            if parent_id is not None:
                blockers.append("run_accepted_checkpoint_missing")
        elif latest.operation_id != current_operation_id:
            if latest.checkpoint_id != parent_id:
                blockers.append("run_accepted_checkpoint_stale")
            elif not completion and repository.ref_value(
                latest.accepted_ref
            ) != latest.candidate_commit:
                blockers.append("latest_checkpoint_ref_mismatch")
        if run.accepted_checkpoint_id is None:
            if (
                run.base_upstream_commit != project.accepted_upstream_commit
                or run.base_fork_commit != project.accepted_fork_commit
            ):
                blockers.append("run_base_pair_changed")
        else:
            checkpoint = self.get_checkpoint(run.accepted_checkpoint_id)
            if (
                checkpoint.upstream_commit != run.base_upstream_commit
                or checkpoint.fork_commit != run.base_fork_commit
            ):
                blockers.append("run_checkpoint_pair_mismatch")
        try:
            details = repository.commit_details(candidate.commit_id)
        except ForksyncError:
            blockers.append("candidate_commit_missing")
        else:
            if details.tree != candidate.tree_id:
                blockers.append("candidate_tree_changed")
            if (
                candidate.commit_id == run.base_fork_commit
                and run.accepted_checkpoint_id is None
            ):
                # Initial acceptance binds the supplied imported fork commit itself.
                # Its upstream side is one of several parents, so the sole-parent
                # net-delta shape is not expected here.
                if attempt.endpoint_commit not in details.parents:
                    blockers.append("initial_candidate_endpoint_not_parent")
            elif details.parents != (attempt.endpoint_commit,):
                blockers.append("candidate_not_single_endpoint_parent")
        open_obligations = self._connection.execute(
            "SELECT COUNT(*) FROM obligation WHERE attempt_id = ? AND status = 'open'",
            (attempt.attempt_id,),
        ).fetchone()[0]
        if open_obligations:
            blockers.append(f"open_conflict_obligations:{open_obligations}")
        open_findings = self._connection.execute(
            "SELECT COUNT(*) FROM finding WHERE run_id = ? AND status = 'open'",
            (run.run_id,),
        ).fetchone()[0]
        if open_findings:
            blockers.append(f"open_findings:{open_findings}")
        blockers.extend(_evidence_blockers("validation", candidate.validation, candidate.commit_id))
        blockers.extend(_evidence_blockers("review", candidate.review, candidate.commit_id))
        return blockers

    def begin_effect(
        self,
        lock: RepositoryLock,
        *,
        project_id: str,
        run_id: str,
        attempt_id: str | None,
        candidate_id: str | None,
        operation_kind: str,
        authority: Mapping[str, Any],
        expected_before: Mapping[str, Any],
        expected_after: Mapping[str, Any],
        recovery: Mapping[str, Any],
        operation_id: str | None = None,
    ) -> PendingEffectRecord:
        project = self.get_project(project_id)
        self._require_lock(lock, project_id=project_id)
        run = self.get_run(run_id)
        if run.project_id != project_id:
            _security("pending effect run belongs to a different project", "STORE_EFFECT_AUTHORITY_MISMATCH")
        if attempt_id is not None and self.get_attempt(attempt_id).run_id != run_id:
            _security("pending effect attempt belongs to a different run", "STORE_EFFECT_AUTHORITY_MISMATCH")
        if candidate_id is not None and self.get_candidate(candidate_id).run_id != run_id:
            _security("pending effect candidate belongs to a different run", "STORE_EFFECT_AUTHORITY_MISMATCH")
        identifier = (
            f"op_{uuid.uuid4().hex}"
            if operation_id is None
            else _require_identifier(operation_id, label="operation id")
        )
        created = _now()
        with self._transaction() as connection:
            self._require_pending_absent(connection)
            connection.execute(
                "INSERT INTO pending_effect(operation_id, project_id, run_id, "
                "attempt_id, candidate_id, operation_kind, authority_json, "
                "expected_before_json, expected_after_json, status, observations_json, "
                "recovery_json, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    identifier,
                    project_id,
                    run_id,
                    attempt_id,
                    candidate_id,
                    _require_text(operation_kind, label="operation kind"),
                    _canonical_json(dict(authority)),
                    _canonical_json(dict(expected_before)),
                    _canonical_json(dict(expected_after)),
                    "intended",
                    "[]",
                    _canonical_json(dict(recovery)),
                    created,
                    created,
                ),
            )
        return self.get_effect(identifier)

    def start_effect(
        self, lock: RepositoryLock, operation_id: str
    ) -> PendingEffectRecord:
        effect = self.get_effect(operation_id)
        self._require_lock(lock, project_id=effect.project_id)
        if effect.status != "intended":
            return effect
        with self._transaction() as connection:
            connection.execute(
                "UPDATE pending_effect SET status = 'started', updated_at = ? "
                "WHERE operation_id = ? AND status = 'intended'",
                (_now(), operation_id),
            )
        return self.get_effect(operation_id)

    def record_effect_observation(
        self,
        lock: RepositoryLock,
        operation_id: str,
        observation: Mapping[str, Any],
        *,
        status: str | None = None,
    ) -> PendingEffectRecord:
        effect = self.get_effect(operation_id)
        self._require_lock(lock, project_id=effect.project_id)
        with self._transaction() as connection:
            self._append_effect_observation(
                connection, operation_id, dict(observation), status=status
            )
        return self.get_effect(operation_id)

    def _append_effect_observation(
        self,
        connection: sqlite3.Connection,
        operation_id: str,
        observation: Mapping[str, Any],
        *,
        status: str | None = None,
    ) -> None:
        row = connection.execute(
            "SELECT status, observations_json FROM pending_effect WHERE operation_id = ?",
            (operation_id,),
        ).fetchone()
        if row is None:
            _hold(f"unknown pending effect: {operation_id}", "STORE_EFFECT_UNKNOWN")
        current = str(row["status"])
        target = current if status is None else status
        if target not in {"intended", "started", "completed", "failed", "ambiguous"}:
            _security(f"unsupported pending effect status: {target}", "STORE_EFFECT_STATUS")
        if current in {"completed", "failed"} and target != current:
            raise Hold(
                "a terminal pending effect cannot be reopened",
                code="STORE_EFFECT_TERMINAL",
                stage="store",
                next_action="record a new effect only after reconciling the completed one",
            )
        observations = _parse_json(
            str(row["observations_json"]), label="pending effect observations"
        )
        observations.append(dict(observation))
        connection.execute(
            "UPDATE pending_effect SET status = ?, observations_json = ?, updated_at = ? "
            "WHERE operation_id = ?",
            (target, _canonical_json(observations), _now(), operation_id),
        )

    def get_effect(self, operation_id: str) -> PendingEffectRecord:
        row = self._connection.execute(
            "SELECT * FROM pending_effect WHERE operation_id = ?", (operation_id,)
        ).fetchone()
        if row is None:
            _hold(f"unknown pending effect: {operation_id}", "STORE_EFFECT_UNKNOWN")
        return _effect_record(row)

    def pending_effect(self, *, project_id: str | None = None) -> PendingEffectRecord | None:
        return self._unresolved_effect(project_id=project_id)

    def latest_effect(self, *, project_id: str | None = None) -> PendingEffectRecord | None:
        if project_id is None:
            row = self._connection.execute(
                "SELECT * FROM pending_effect ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
        else:
            row = self._connection.execute(
                "SELECT * FROM pending_effect WHERE project_id = ? "
                "ORDER BY created_at DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        return None if row is None else _effect_record(row)

    def _unresolved_effect(
        self, *, project_id: str | None = None
    ) -> PendingEffectRecord | None:
        if project_id is None:
            row = self._connection.execute(
                "SELECT * FROM pending_effect "
                "WHERE status IN ('intended','started','ambiguous') "
                "ORDER BY created_at LIMIT 1"
            ).fetchone()
        else:
            row = self._connection.execute(
                "SELECT * FROM pending_effect WHERE project_id = ? "
                "AND status IN ('intended','started','ambiguous') "
                "ORDER BY created_at LIMIT 1",
                (project_id,),
            ).fetchone()
        return None if row is None else _effect_record(row)

    def checkpoint_for_operation(self, operation_id: str) -> CheckpointRecord | None:
        row = self._connection.execute(
            "SELECT * FROM checkpoint WHERE operation_id = ?", (operation_id,)
        ).fetchone()
        return None if row is None else _checkpoint_record(row)

    def get_checkpoint(self, checkpoint_id: str) -> CheckpointRecord:
        row = self._connection.execute(
            "SELECT * FROM checkpoint WHERE checkpoint_id = ?", (checkpoint_id,)
        ).fetchone()
        if row is None:
            _hold(f"unknown checkpoint: {checkpoint_id}", "STORE_CHECKPOINT_UNKNOWN")
        return _checkpoint_record(row)

    def latest_checkpoint(self, project_id: str) -> CheckpointRecord | None:
        row = self._connection.execute(
            "SELECT * FROM checkpoint WHERE project_id = ? "
            "ORDER BY accepted_at DESC LIMIT 1",
            (project_id,),
        ).fetchone()
        return None if row is None else _checkpoint_record(row)

    def rollback_to_anchor(
        self,
        lock: RepositoryLock,
        repository: GitRepository,
        attempt_id: str,
        *,
        anchor_id: str,
        attributable_paths: Sequence[bytes],
        attributable_prefixes: Sequence[bytes] = (),
        quiescence: QuiescenceEvidence,
    ) -> RollbackResult:
        quiescence.require("rollback")
        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        project = self.get_project(run.project_id)
        self._require_lock(lock, project_id=run.project_id)
        _require_repository_identity(repository, project)
        self._require_run_active(run)
        self._require_attempt_mutable(
            attempt, {"integrating", "candidate", "repairing"}
        )
        anchor = self.get_anchor(anchor_id)
        if anchor.attempt_id != attempt_id:
            _security("rollback anchor belongs to a different endpoint attempt", "STORE_ANCHOR_MISMATCH")
        current_anchor = self.last_safe_anchor(attempt_id)
        if anchor.sequence > current_anchor.sequence:
            _security("rollback target is newer than the last safe provisional anchor", "STORE_ROLLBACK_ANCHOR_FUTURE")
        if not attempt.integration_branch or not attempt.last_safe_provisional_commit:
            _hold("temporary integration branch is not active", "STORE_BRANCH_NOT_ACTIVE")
        if not attributable_paths and not attributable_prefixes:
            _security("rollback requires explicit attributable paths", "STORE_ROLLBACK_ATTRIBUTION_REQUIRED")
        self._require_pending_absent(self._connection)
        authority = self._authority(
            project,
            run,
            attempt,
            expected_branch=attempt.integration_branch,
            expected_head=attempt.last_safe_provisional_commit,
        )
        before_snapshot = repository.observe().snapshot()
        before = {
            **before_snapshot,
            "object": attempt.last_safe_provisional_commit,
            "ref": f"refs/heads/{attempt.integration_branch}",
        }
        after = {
            "branch": attempt.integration_branch,
            "head": anchor.commit_id,
            "object": anchor.commit_id,
            "tree": anchor.tree_id,
            "ref": f"refs/heads/{attempt.integration_branch}",
        }
        effect = self.begin_effect(
            lock,
            project_id=run.project_id,
            run_id=run.run_id,
            attempt_id=attempt_id,
            candidate_id=None,
            operation_kind=ROLLBACK_KIND,
            authority={
                "attempt": attempt_id,
                "anchor": anchor_id,
                "target": anchor.commit_id,
                "attributable_paths": _encode_paths(attributable_paths),
                "attributable_prefixes": _encode_paths(attributable_prefixes),
                "quiescence": quiescence.as_dict(),
            },
            expected_before=before,
            expected_after=after,
            recovery={
                "action": "restore only attributable paths and CAS the temporary branch",
                "anchor": anchor_id,
            },
        )
        self.start_effect(lock, effect.operation_id)
        try:
            repository.rollback_to_anchor(
                lock,
                authority,
                anchor.commit_id,
                attributable_paths,
                allowed_prefixes=attributable_prefixes,
            )
        except ForksyncError:
            current = repository.observe()
            expected_snapshot = {
                key: before[key]
                for key in (
                    "branch",
                    "head",
                    "tree",
                    "changes",
                    "content_identity",
                    "index_matches_head",
                    "worktree_matches_index",
                    "index_sha256",
                    "status_sha256",
                    "in_progress",
                )
                if key in before
            }
            unchanged = current.snapshot() == expected_snapshot
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {
                    "reason": (
                        "rollback_rejected_without_effect"
                        if unchanged
                        else "rollback_interrupted_or_partially_applied"
                    ),
                    "observation": current.snapshot(),
                },
                status="failed" if unchanged else "ambiguous",
            )
            raise
        observation = repository.observe()
        if (
            observation.branch != attempt.integration_branch
            or observation.head != anchor.commit_id
            or observation.tree != anchor.tree_id
            or not observation.clean
        ):
            self.record_effect_observation(
                lock,
                effect.operation_id,
                {
                    "observation": {
                        "branch": observation.branch,
                        "head": observation.head,
                        "clean": observation.clean,
                    },
                    "reason": "rollback_observation_mismatch",
                },
                status="ambiguous",
            )
            _hold("rollback did not produce the exact safe anchor state", "STORE_ROLLBACK_CONTRADICTION")
        finding_id = f"fnd_{uuid.uuid4().hex}"
        with self._transaction() as connection:
            connection.execute(
                "UPDATE endpoint_attempt SET last_safe_provisional_commit = ?, "
                "updated_at = ? WHERE attempt_id = ?",
                (anchor.commit_id, _now(), attempt_id),
            )
            connection.execute(
                "INSERT INTO finding(finding_id, run_id, attempt_id, candidate_id, kind, "
                "status, message, evidence_json, created_at, closed_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    finding_id,
                    run.run_id,
                    attempt_id,
                    None,
                    "fresh_implementation_session_required",
                    "open",
                    "a rollback restored the last safe anchor; start a fresh implementation session",
                    _canonical_json(
                        {
                            "anchor_id": anchor_id,
                            "anchor_commit": anchor.commit_id,
                            "restored_branch": attempt.integration_branch,
                            "attributable_paths": _encode_paths(attributable_paths),
                        }
                    ),
                    _now(),
                    None,
                ),
            )
            self._append_effect_observation(
                connection,
                effect.operation_id,
                {
                    "observation": {
                        "branch": observation.branch,
                        "head": observation.head,
                        "tree": observation.tree,
                    },
                    "finding_id": finding_id,
                },
                status="completed",
            )
        return RollbackResult(
            attempt=self.get_attempt(attempt_id),
            effect=self.get_effect(effect.operation_id),
            anchor=anchor,
            finding_id=finding_id,
        )

    def list_obligations(self, attempt_id: str, *, status: str | None = None) -> tuple[dict[str, Any], ...]:
        self.get_attempt(attempt_id)
        query = "SELECT * FROM obligation WHERE attempt_id = ?"
        parameters: list[Any] = [attempt_id]
        if status is not None:
            query += " AND status = ?"
            parameters.append(status)
        query += " ORDER BY path, kind"
        rows = self._connection.execute(query, parameters).fetchall()
        return tuple(
            {
                "obligation_id": str(row["obligation_id"]),
                "attempt_id": str(row["attempt_id"]),
                "path": bytes(row["path"]),
                "kind": str(row["kind"]),
                "status": str(row["status"]),
                "disposition": None if row["disposition"] is None else str(row["disposition"]),
                "evidence": _parse_json(str(row["evidence_json"]), label="obligation evidence"),
                "created_at": str(row["created_at"]),
                "resolved_at": None if row["resolved_at"] is None else str(row["resolved_at"]),
            }
            for row in rows
        )

    def list_findings(self, run_id: str, *, status: str | None = None) -> tuple[dict[str, Any], ...]:
        self.get_run(run_id)
        query = "SELECT * FROM finding WHERE run_id = ?"
        parameters: list[Any] = [run_id]
        if status is not None:
            query += " AND status = ?"
            parameters.append(status)
        query += " ORDER BY created_at, finding_id"
        rows = self._connection.execute(query, parameters).fetchall()
        return tuple(
            {
                "finding_id": str(row["finding_id"]),
                "run_id": str(row["run_id"]),
                "attempt_id": None if row["attempt_id"] is None else str(row["attempt_id"]),
                "candidate_id": None if row["candidate_id"] is None else str(row["candidate_id"]),
                "kind": str(row["kind"]),
                "status": str(row["status"]),
                "message": str(row["message"]),
                "evidence": _parse_json(str(row["evidence_json"]), label="finding evidence"),
                "created_at": str(row["created_at"]),
                "closed_at": None if row["closed_at"] is None else str(row["closed_at"]),
            }
            for row in rows
        )

    def list_progress(self, attempt_id: str) -> tuple[dict[str, Any], ...]:
        self.get_attempt(attempt_id)
        rows = self._connection.execute(
            "SELECT * FROM progress WHERE attempt_id = ? ORDER BY created_at, progress_id",
            (attempt_id,),
        ).fetchall()
        return tuple(
            {
                "progress_id": str(row["progress_id"]),
                "attempt_id": str(row["attempt_id"]),
                "tree_id": None if row["tree_id"] is None else str(row["tree_id"]),
                "check_identity": None if row["check_identity"] is None else str(row["check_identity"]),
                "meaningful": bool(row["meaningful"]),
                "note": str(row["note"]),
                "created_at": str(row["created_at"]),
            }
            for row in rows
        )

    def get_finding(self, finding_id: str) -> dict[str, Any]:
        row = self._connection.execute(
            "SELECT * FROM finding WHERE finding_id = ?", (finding_id,)
        ).fetchone()
        if row is None:
            _hold(f"unknown finding: {finding_id}", "STORE_FINDING_UNKNOWN")
        return {
            "finding_id": str(row["finding_id"]),
            "run_id": str(row["run_id"]),
            "attempt_id": (
                None if row["attempt_id"] is None else str(row["attempt_id"])
            ),
            "candidate_id": (
                None if row["candidate_id"] is None else str(row["candidate_id"])
            ),
            "kind": str(row["kind"]),
            "status": str(row["status"]),
            "message": str(row["message"]),
            "evidence": _parse_json(
                str(row["evidence_json"]), label="finding evidence"
            ),
            "created_at": str(row["created_at"]),
            "closed_at": None if row["closed_at"] is None else str(row["closed_at"]),
        }

    def anchor_for_commit(self, attempt_id: str, commit_id: str) -> AnchorRecord:
        return self._anchor_by_commit(
            attempt_id, _require_commit(commit_id, label="anchor commit")
        )

    def get_anchor(self, anchor_id: str) -> AnchorRecord:
        row = self._connection.execute(
            "SELECT * FROM provisional_anchor WHERE anchor_id = ?", (anchor_id,)
        ).fetchone()
        if row is None:
            _hold(f"unknown provisional anchor: {anchor_id}", "STORE_ANCHOR_UNKNOWN")
        return _anchor_record(row)

    def _anchor_by_commit(self, attempt_id: str, commit: str) -> AnchorRecord:
        row = self._connection.execute(
            "SELECT * FROM provisional_anchor WHERE attempt_id = ? AND commit_id = ?",
            (attempt_id, commit),
        ).fetchone()
        if row is None:
            _hold("provisional commit has no durable anchor", "STORE_ANCHOR_UNKNOWN")
        return _anchor_record(row)

    def last_safe_anchor(self, attempt_id: str) -> AnchorRecord:
        attempt = self.get_attempt(attempt_id)
        if attempt.last_safe_provisional_commit is None:
            _hold("endpoint attempt has no safe provisional anchor", "STORE_ANCHOR_UNKNOWN")
        return self._anchor_by_commit(
            attempt_id, attempt.last_safe_provisional_commit
        )

    def _next_anchor_sequence(self, attempt_id: str) -> int:
        row = self._connection.execute(
            "SELECT COALESCE(MAX(sequence), -1) + 1 FROM provisional_anchor "
            "WHERE attempt_id = ?",
            (attempt_id,),
        ).fetchone()
        return int(row[0])

    def record_progress(
        self,
        lock: RepositoryLock,
        attempt_id: str,
        *,
        meaningful: bool,
        note: str,
        tree_id: str | None = None,
        check_identity: str | None = None,
    ) -> str:
        attempt = self.get_attempt(attempt_id)
        run = self.get_run(attempt.run_id)
        self._require_lock(lock, project_id=run.project_id)
        identifier = f"prg_{uuid.uuid4().hex}"
        with self._transaction() as connection:
            connection.execute(
                "INSERT INTO progress(progress_id, attempt_id, tree_id, "
                "check_identity, meaningful, note, created_at) VALUES (?,?,?,?,?,?,?)",
                (
                    identifier,
                    attempt_id,
                    tree_id,
                    check_identity,
                    1 if meaningful else 0,
                    _require_text(note, label="progress note"),
                    _now(),
                ),
            )
        return identifier

    def record_finding(
        self,
        lock: RepositoryLock,
        run_id: str,
        *,
        kind: str,
        message: str,
        evidence: Mapping[str, Any],
        attempt_id: str | None = None,
        candidate_id: str | None = None,
    ) -> str:
        run = self.get_run(run_id)
        self._require_lock(lock, project_id=run.project_id)
        identifier = f"fnd_{uuid.uuid4().hex}"
        with self._transaction() as connection:
            connection.execute(
                "INSERT INTO finding(finding_id, run_id, attempt_id, candidate_id, "
                "kind, status, message, evidence_json, created_at, closed_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    identifier,
                    run_id,
                    attempt_id,
                    candidate_id,
                    _require_text(kind, label="finding kind"),
                    "open",
                    _require_text(message, label="finding message"),
                    _canonical_json(dict(evidence)),
                    _now(),
                    None,
                ),
            )
        return identifier

    def close_finding(
        self,
        lock: RepositoryLock,
        finding_id: str,
        *,
        evidence: Mapping[str, Any],
    ) -> None:
        row = self._connection.execute(
            "SELECT f.*, r.project_id FROM finding f JOIN run r ON r.run_id = f.run_id "
            "WHERE f.finding_id = ?",
            (finding_id,),
        ).fetchone()
        if row is None:
            _hold(f"unknown finding: {finding_id}", "STORE_FINDING_UNKNOWN")
        self._require_lock(lock, project_id=str(row["project_id"]))
        with self._transaction() as connection:
            connection.execute(
                "UPDATE finding SET status = 'closed', evidence_json = ?, closed_at = ? "
                "WHERE finding_id = ?",
                (_canonical_json(dict(evidence)), _now(), finding_id),
            )

    def resolve_obligation(
        self,
        lock: RepositoryLock,
        obligation_id: str,
        *,
        disposition: str,
        evidence: Mapping[str, Any],
    ) -> None:
        row = self._connection.execute(
            "SELECT o.*, r.project_id FROM obligation o "
            "JOIN endpoint_attempt e ON e.attempt_id = o.attempt_id "
            "JOIN run r ON r.run_id = e.run_id WHERE o.obligation_id = ?",
            (obligation_id,),
        ).fetchone()
        if row is None:
            _hold(f"unknown obligation: {obligation_id}", "STORE_OBLIGATION_UNKNOWN")
        self._require_lock(lock, project_id=str(row["project_id"]))
        with self._transaction() as connection:
            connection.execute(
                "UPDATE obligation SET status = 'resolved', disposition = ?, "
                "evidence_json = ?, resolved_at = ? WHERE obligation_id = ?",
                (
                    _require_text(disposition, label="obligation disposition"),
                    _canonical_json(dict(evidence)),
                    _now(),
                    obligation_id,
                ),
            )

    def open_obligations(self, attempt_id: str) -> tuple[dict[str, Any], ...]:
        rows = self._connection.execute(
            "SELECT * FROM obligation WHERE attempt_id = ? AND status = 'open' "
            "ORDER BY path",
            (attempt_id,),
        ).fetchall()
        return tuple(
            {
                "obligation_id": str(row["obligation_id"]),
                "path": bytes(row["path"]),
                "kind": str(row["kind"]),
                "evidence": _parse_json(str(row["evidence_json"]), label="obligation"),
            }
            for row in rows
        )

    def _require_run_active(self, run: RunRecord) -> None:
        if run.status != "active":
            raise Hold(
                "run is not active for this mutation",
                code="STORE_RUN_NOT_ACTIVE",
                stage="store",
                next_action="start a new directed run from the latest checkpoint",
            )

    def _require_attempt_mutable(
        self, attempt: AttemptRecord, allowed: set[str]
    ) -> None:
        if attempt.status not in allowed:
            _hold(f"endpoint attempt status {attempt.status!r} does not permit this mutation", "STORE_ATTEMPT_NOT_MUTABLE")

    def _require_candidate_editable(self, candidate: CandidateRecord) -> None:
        if candidate.status != "final":
            _hold(f"candidate status {candidate.status!r} is immutable evidence", "STORE_CANDIDATE_NOT_EDITABLE")

    def _require_current_run_baseline(
        self, run: RunRecord, repository: GitRepository
    ) -> None:
        project = self.get_project(run.project_id)
        latest = self.latest_checkpoint(run.project_id)
        if latest is None:
            if run.accepted_checkpoint_id is not None:
                _hold("run names an accepted checkpoint that no longer exists", "STORE_RUN_BASELINE_STALE")
            if (
                run.base_upstream_commit != project.accepted_upstream_commit
                or run.base_fork_commit != project.accepted_fork_commit
            ):
                _hold("run baseline is not the project baseline", "STORE_RUN_BASELINE_STALE")
            return
        if run.accepted_checkpoint_id != latest.checkpoint_id:
            raise Hold(
                "run baseline is not the latest accepted checkpoint",
                code="STORE_RUN_BASELINE_STALE",
                stage="store",
                next_action="start a new directed run from the latest checkpoint",
            )
        if (
            run.base_upstream_commit != latest.upstream_commit
            or run.base_fork_commit != latest.fork_commit
        ):
            _hold("run pair differs from the latest accepted checkpoint", "STORE_RUN_BASELINE_STALE")
        if repository.ref_value(latest.accepted_ref) != latest.candidate_commit:
            _hold("latest accepted ref is missing or contradictory", "STORE_RUN_BASELINE_STALE")

    def _authority(
        self,
        project: ProjectRecord,
        run: RunRecord,
        attempt: AttemptRecord,
        *,
        expected_branch: str,
        expected_head: str,
    ) -> OperationAuthority:
        return OperationAuthority(
            project_id=project.project_id,
            run_id=run.run_id,
            attempt_id=attempt.attempt_id,
            checkout=Path(project.checkout_path),
            accepted_upstream=run.base_upstream_commit,
            accepted_fork=run.base_fork_commit,
            selected_endpoint=attempt.endpoint_commit,
            ultimate_target=run.pinned_target_commit,
            original_branch=run.original_branch,
            original_head=run.original_head_commit,
            expected_branch=expected_branch,
            expected_head=expected_head,
        )


def _require_repository_identity(
    repository: GitRepository, project: ProjectRecord
) -> None:
    if repository.layout != project.layout():
        _security("Git repository identity differs from the durable project authority", "STORE_REPOSITORY_IDENTITY_MISMATCH")


def _normalise_limits(value: Mapping[str, Any]) -> dict[str, float | int]:
    if not isinstance(value, Mapping) or not value:
        _security("absolute run limits are required", "STORE_LIMITS_INVALID")
    limits: dict[str, float | int] = {}
    for key, item in value.items():
        name = _require_text(key, label="run limit key")
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            _security(f"run limit {name} must be numeric", "STORE_LIMITS_INVALID")
        number = float(item)
        if not math.isfinite(number) or number <= 0:
            _security(f"run limit {name} must be finite and positive", "STORE_LIMITS_INVALID")
        limits[name] = item
    return limits


def _non_negative_number(value: Any, label: str) -> float | int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _security(f"consumption value {label} must be numeric", "STORE_LIMITS_INVALID")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        _security(f"consumption value {label} must be finite and non-negative", "STORE_LIMITS_INVALID")
    return value if isinstance(value, int) else number


def _prompt_intent_fields(intent: Any) -> dict[str, str]:
    values: Mapping[str, Any]
    if isinstance(intent, Mapping):
        values = intent
    else:
        payload = getattr(intent, "as_dict", None)
        if not callable(payload):
            _security("prompt intent must expose its exact identity", "STORE_NATIVE_TURN_INVALID")
        values = payload()
    fields = {}
    for name in ("session_id", "prompt_message_id", "attempt_id", "request_hash"):
        fields[name] = _require_text(values.get(name), label=f"prompt intent {name}")
    return fields


def _evidence_blockers(
    kind: str, payload: Mapping[str, Any], candidate_commit: str
) -> list[str]:
    if not payload:
        return [f"{kind}_evidence_missing"]
    blockers: list[str] = []
    if payload.get("candidate_commit") != candidate_commit:
        blockers.append(f"{kind}_candidate_mismatch")
    status = payload.get("status", payload.get("verdict"))
    if kind == "validation":
        if status not in {"succeeded", "passed", "pass"}:
            blockers.append("validation_not_passed")
    else:
        if status not in {"accepted", "passed", "pass"}:
            blockers.append("review_not_accepted")
        reviewer = payload.get("reviewer_session_id")
        if not isinstance(reviewer, str) or not reviewer:
            blockers.append("review_session_missing")
        implementers = payload.get("implementer_session_ids", [])
        if isinstance(implementers, list) and reviewer in implementers:
            blockers.append("review_context_not_independent")
    return blockers


def _matches_expected(observed: Mapping[str, Any], expected: Mapping[str, Any]) -> bool:
    return all(observed.get(key) == value for key, value in expected.items())


def _project_record(row: sqlite3.Row) -> ProjectRecord:
    return ProjectRecord(
        project_id=str(row["project_id"]),
        checkout_path=str(row["checkout_path"]),
        git_dir=str(row["git_dir"]),
        common_dir=str(row["common_dir"]),
        common_dev=int(row["common_dev"]),
        common_ino=int(row["common_ino"]),
        object_format=str(row["object_format"]),
        accepted_upstream_commit=str(row["accepted_upstream_commit"]),
        accepted_fork_commit=str(row["accepted_fork_commit"]),
        authority=_parse_json(str(row["authority_json"]), label="project authority"),
        created_at=str(row["created_at"]),
    )


def _run_record(row: sqlite3.Row) -> RunRecord:
    return RunRecord(
        run_id=str(row["run_id"]),
        project_id=str(row["project_id"]),
        accepted_checkpoint_id=(
            None if row["accepted_checkpoint_id"] is None else str(row["accepted_checkpoint_id"])
        ),
        base_upstream_commit=str(row["base_upstream_commit"]),
        base_fork_commit=str(row["base_fork_commit"]),
        pinned_target_commit=str(row["pinned_target_commit"]),
        original_branch=str(row["original_branch"]),
        original_head_commit=str(row["original_head_commit"]),
        frozen_authority=_parse_json(
            str(row["frozen_authority_json"]), label="run frozen authority"
        ),
        status=str(row["status"]),
        limits=_parse_json(str(row["limits_json"]), label="run limits"),
        consumption=_parse_json(str(row["consumption_json"]), label="run consumption"),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
    )


def _checkpoint_record(row: sqlite3.Row) -> CheckpointRecord:
    return CheckpointRecord(
        checkpoint_id=str(row["checkpoint_id"]),
        project_id=str(row["project_id"]),
        run_id=str(row["run_id"]),
        parent_checkpoint_id=(
            None if row["parent_checkpoint_id"] is None else str(row["parent_checkpoint_id"])
        ),
        operation_id=None if row["operation_id"] is None else str(row["operation_id"]),
        acceptance_kind=str(row["acceptance_kind"]),
        prior_upstream_commit=str(row["prior_upstream_commit"]),
        prior_fork_commit=str(row["prior_fork_commit"]),
        upstream_commit=str(row["upstream_commit"]),
        fork_commit=str(row["fork_commit"]),
        selected_endpoint_commit=str(row["selected_endpoint_commit"]),
        candidate_commit=str(row["candidate_commit"]),
        candidate_tree=str(row["candidate_tree"]),
        authority=_parse_json(str(row["authority_json"]), label="checkpoint authority"),
        contract_sha256=str(row["contract_sha256"]),
        keepers_sha256=str(row["keepers_sha256"]),
        seams_sha256=str(row["seams_sha256"]),
        profile_identity=_parse_json(
            str(row["profile_identity_json"]), label="checkpoint profile"
        ),
        constitution_version=str(row["constitution_version"]),
        validation=_parse_json(str(row["validation_json"]), label="checkpoint validation"),
        review=_parse_json(str(row["review_json"]), label="checkpoint review"),
        accepted_ref=str(row["accepted_ref"]),
        accepted_at=str(row["accepted_at"]),
    )


def _attempt_record(row: sqlite3.Row) -> AttemptRecord:
    retention = _parse_json(str(row["retention_json"]), label="attempt retention")
    return AttemptRecord(
        attempt_id=str(row["attempt_id"]),
        run_id=str(row["run_id"]),
        endpoint_commit=str(row["endpoint_commit"]),
        ultimate_target_commit=str(row["ultimate_target_commit"]),
        status=str(row["status"]),
        draft_tree=None if row["draft_tree"] is None else str(row["draft_tree"]),
        draft_evidence=(
            None
            if row["draft_evidence_json"] is None
            else _parse_json(str(row["draft_evidence_json"]), label="draft evidence")
        ),
        initial_provisional_commit=(
            None
            if row["initial_provisional_commit"] is None
            else str(row["initial_provisional_commit"])
        ),
        last_safe_provisional_commit=(
            None
            if row["last_safe_provisional_commit"] is None
            else str(row["last_safe_provisional_commit"])
        ),
        integration_branch=(
            None if row["integration_branch"] is None else str(row["integration_branch"])
        ),
        retention=tuple(retention),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
    )


def _anchor_record(row: sqlite3.Row) -> AnchorRecord:
    return AnchorRecord(
        anchor_id=str(row["anchor_id"]),
        attempt_id=str(row["attempt_id"]),
        sequence=int(row["sequence"]),
        commit_id=str(row["commit_id"]),
        tree_id=str(row["tree_id"]),
        parent_commit=str(row["parent_commit"]),
        assignment_id=(
            None if row["assignment_id"] is None else str(row["assignment_id"])
        ),
        changed_paths=_decode_paths(
            _parse_json(str(row["changed_paths_json"]), label="anchor changed paths")
        ),
        created_at=str(row["created_at"]),
    )


def _candidate_record(row: sqlite3.Row) -> CandidateRecord:
    return CandidateRecord(
        candidate_id=str(row["candidate_id"]),
        run_id=str(row["run_id"]),
        attempt_id=str(row["attempt_id"]),
        commit_id=str(row["commit_id"]),
        tree_id=str(row["tree_id"]),
        parent_commit=str(row["parent_commit"]),
        upstream_commit=str(row["upstream_commit"]),
        fork_commit=str(row["fork_commit"]),
        endpoint_commit=str(row["endpoint_commit"]),
        authority=_parse_json(str(row["authority_json"]), label="candidate authority"),
        status=str(row["status"]),
        validation=_parse_json(str(row["validation_json"]), label="candidate validation"),
        review=_parse_json(str(row["review_json"]), label="candidate review"),
        created_at=str(row["created_at"]),
    )


def _effect_record(row: sqlite3.Row) -> PendingEffectRecord:
    observations = _parse_json(
        str(row["observations_json"]), label="pending effect observations"
    )
    return PendingEffectRecord(
        operation_id=str(row["operation_id"]),
        project_id=str(row["project_id"]),
        run_id=str(row["run_id"]),
        attempt_id=None if row["attempt_id"] is None else str(row["attempt_id"]),
        candidate_id=(
            None if row["candidate_id"] is None else str(row["candidate_id"])
        ),
        operation_kind=str(row["operation_kind"]),
        authority=_parse_json(str(row["authority_json"]), label="effect authority"),
        expected_before=_parse_json(
            str(row["expected_before_json"]), label="effect before"
        ),
        expected_after=_parse_json(
            str(row["expected_after_json"]), label="effect after"
        ),
        status=str(row["status"]),
        observations=tuple(observations),
        recovery=_parse_json(str(row["recovery_json"]), label="effect recovery"),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
    )
