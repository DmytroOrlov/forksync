"""Repository-scoped exclusive leases with explicit reconciliation gates."""

from __future__ import annotations

import json
import os
import sqlite3
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from ..errors import BlockedError, InvalidInputError, SecurityFailure
from ..ids import new_opaque_id, validate_id
from .db import Database, now_ms

DEFAULT_LEASE_TTL_MS = 60 * 60 * 1000


@dataclass(frozen=True)
class ProcessObservation:
    pid: int
    process_start: str | None
    active: bool | None


@dataclass(frozen=True)
class LeaseObservation:
    owner_pid: int
    owner_start: str
    owner_active: bool | None
    children: tuple[ProcessObservation, ...] = ()
    external_operations_resolved: bool | None = None


@dataclass(frozen=True)
class LeaseRecord:
    lease_id: str
    resource_key: str
    project_id: str
    run_id: str | None
    owner_pid: int
    owner_start: str
    child_observations_json: str
    acquired_at: int
    expires_at: int
    reconciled_at: int | None
    status: str


@dataclass(frozen=True)
class ReconciliationResult:
    released: bool
    reasons: tuple[str, ...]
    lease: LeaseRecord


def canonical_resource_key(resource: str | Path) -> str:
    """Resolve filesystem aliases to one foundation-level resource key."""

    raw = os.fspath(resource)
    if not isinstance(raw, str) or not raw.strip():
        raise InvalidInputError(
            "resource path must be non-empty",
            code="LEASE_RESOURCE_KEY",
            stage="lease",
        )
    if raw.startswith("repo:"):
        return raw
    expanded = os.path.expanduser(raw)
    resolved = os.path.realpath(expanded)
    normalized = unicodedata.normalize("NFC", resolved)
    return f"repo:{os.path.normcase(normalized)}"


def _record(row: sqlite3.Row) -> LeaseRecord:
    return LeaseRecord(
        lease_id=str(row["lease_id"]),
        resource_key=str(row["resource_key"]),
        project_id=str(row["project_id"]),
        run_id=None if row["run_id"] is None else str(row["run_id"]),
        owner_pid=int(row["owner_pid"]),
        owner_start=str(row["owner_start"]),
        child_observations_json=str(row["child_observations_json"]),
        acquired_at=int(row["acquired_at"]),
        expires_at=int(row["expires_at"]),
        reconciled_at=(
            None if row["reconciled_at"] is None else int(row["reconciled_at"])
        ),
        status=str(row["status"]),
    )


def _children_payload(
    children: Sequence[ProcessObservation] | Sequence[dict[str, Any]],
) -> list[dict[str, Any]]:
    payload: list[dict[str, Any]] = []
    for child in children:
        if isinstance(child, ProcessObservation):
            payload.append(
                {
                    "pid": child.pid,
                    "process_start": child.process_start,
                    "active": child.active,
                }
            )
        elif isinstance(child, dict):
            payload.append(dict(child))
        else:
            raise InvalidInputError(
                "child observations must be explicit process observations",
                code="LEASE_CHILD_OBSERVATION",
                stage="lease",
            )
    return payload


class LeaseManager:
    """Guarded lease acquisition, release, and safe reconciliation."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def get(self, lease_id: str) -> LeaseRecord:
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"lease does not exist: {lease_id}",
                code="LEASE_UNKNOWN",
                stage="lease",
            )
        return _record(row)

    def get_for_resource(self, resource: str | Path) -> LeaseRecord | None:
        key = canonical_resource_key(resource)
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM lock_lease WHERE resource_key = ?", (key,)
            ).fetchone()
        return None if row is None else _record(row)

    def acquire(
        self,
        resource: str | Path,
        project_id: str,
        *,
        run_id: str | None,
        owner_pid: int,
        owner_start: str,
        ttl_ms: int = DEFAULT_LEASE_TTL_MS,
        child_observations: Sequence[ProcessObservation] | Sequence[dict[str, Any]] = (),
        connection: sqlite3.Connection | None = None,
    ) -> LeaseRecord:
        validate_id(project_id, "prj")
        if run_id is not None:
            validate_id(run_id, "run")
        if not isinstance(owner_pid, int) or isinstance(owner_pid, bool) or owner_pid <= 0:
            raise InvalidInputError(
                "lease owner_pid must be a positive integer",
                code="LEASE_OWNER_PID",
                stage="lease",
            )
        if not isinstance(owner_start, str) or not owner_start.strip():
            raise InvalidInputError(
                "lease owner_start must be a non-empty process-start identity",
                code="LEASE_OWNER_START",
                stage="lease",
            )
        if not isinstance(ttl_ms, int) or isinstance(ttl_ms, bool) or ttl_ms <= 0:
            raise InvalidInputError(
                "lease ttl_ms must be a positive integer",
                code="LEASE_TTL",
                stage="lease",
            )
        key = canonical_resource_key(resource)
        children_json = json.dumps(
            _children_payload(child_observations),
            sort_keys=True,
            separators=(",", ":"),
        )
        acquired_at = now_ms()
        expires_at = acquired_at + ttl_ms

        def execute(connection_: sqlite3.Connection) -> LeaseRecord:
            existing_row = connection_.execute(
                "SELECT * FROM lock_lease WHERE resource_key = ?", (key,)
            ).fetchone()
            if existing_row is not None:
                existing = _record(existing_row)
                if existing.status == "active":
                    raise BlockedError(
                        f"resource is already leased by pid {existing.owner_pid} "
                        f"(start={existing.owner_start})",
                        code="LEASE_HELD",
                        stage="lease",
                        next_action="reconcile or release the current owner before retrying",
                    )
                if existing.status != "released":
                    raise BlockedError(
                        f"lease is in an unknown state: {existing.status}",
                        code="LEASE_HELD",
                        stage="lease",
                    )
                lease_id = new_opaque_id()
                connection_.execute(
                    "UPDATE lock_lease SET lease_id = ?, project_id = ?, run_id = ?, "
                    "owner_pid = ?, owner_start = ?, child_observations_json = ?, "
                    "acquired_at = ?, expires_at = ?, reconciled_at = NULL, "
                    "status = 'active' WHERE resource_key = ?",
                    (
                        lease_id,
                        project_id,
                        run_id,
                        owner_pid,
                        owner_start,
                        children_json,
                        acquired_at,
                        expires_at,
                        key,
                    ),
                )
            else:
                lease_id = new_opaque_id()
                connection_.execute(
                    "INSERT INTO lock_lease(lease_id, resource_key, project_id, "
                    "run_id, owner_pid, owner_start, child_observations_json, "
                    "acquired_at, expires_at, reconciled_at, status) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?, 'active')",
                    (
                        lease_id,
                        key,
                        project_id,
                        run_id,
                        owner_pid,
                        owner_start,
                        children_json,
                        acquired_at,
                        expires_at,
                        None,
                    ),
                )
            row = connection_.execute(
                "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
            ).fetchone()
            return _record(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def release(
        self,
        lease_id: str,
        *,
        owner_pid: int,
        owner_start: str,
    ) -> LeaseRecord:
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"lease does not exist: {lease_id}",
                    code="LEASE_UNKNOWN",
                    stage="lease",
                )
            lease = _record(row)
            if lease.owner_pid != owner_pid or lease.owner_start != owner_start:
                raise SecurityFailure(
                    "only the recorded lease owner can release this lease",
                    code="LEASE_OWNER_MISMATCH",
                    stage="lease",
                )
            if lease.status == "released":
                return lease
            connection.execute(
                "UPDATE lock_lease SET status = 'released', reconciled_at = ? "
                "WHERE lease_id = ? AND status = 'active'",
                (now_ms(), lease_id),
            )
            refreshed = connection.execute(
                "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
            ).fetchone()
            return _record(refreshed)

    def reconcile(
        self,
        lease_id: str,
        observation: LeaseObservation,
    ) -> ReconciliationResult:
        if not isinstance(observation, LeaseObservation):
            raise InvalidInputError(
                "lease reconciliation requires an explicit observation",
                code="LEASE_OBSERVATION",
                stage="lease",
            )
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"lease does not exist: {lease_id}",
                    code="LEASE_UNKNOWN",
                    stage="lease",
                )
            lease = _record(row)
            if (
                lease.owner_pid != observation.owner_pid
                or lease.owner_start != observation.owner_start
            ):
                raise SecurityFailure(
                    "reconciliation observation does not identify the recorded owner",
                    code="LEASE_OWNER_MISMATCH",
                    stage="lease",
                )
            if lease.status == "released":
                return ReconciliationResult(
                    released=True, reasons=(), lease=lease
                )

            reasons: list[str] = []
            if observation.owner_active is True:
                reasons.append("owner_active")
            elif observation.owner_active is None:
                reasons.append("owner_unknown")
            for child in observation.children:
                if child.active is True:
                    reasons.append(f"child_active:{child.pid}")
                elif child.active is None:
                    reasons.append(f"child_unknown:{child.pid}")
            if observation.external_operations_resolved is not True:
                reasons.append("external_operations_unresolved")

            children_json = json.dumps(
                _children_payload(observation.children),
                sort_keys=True,
                separators=(",", ":"),
            )
            if reasons:
                connection.execute(
                    "UPDATE lock_lease SET child_observations_json = ? "
                    "WHERE lease_id = ?",
                    (children_json, lease_id),
                )
                refreshed = connection.execute(
                    "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
                ).fetchone()
                return ReconciliationResult(
                    released=False,
                    reasons=tuple(reasons),
                    lease=_record(refreshed),
                )

            connection.execute(
                "UPDATE lock_lease SET child_observations_json = ?, "
                "reconciled_at = ?, status = 'released' "
                "WHERE lease_id = ? AND status = 'active'",
                (children_json, now_ms(), lease_id),
            )
            refreshed = connection.execute(
                "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
            ).fetchone()
            return ReconciliationResult(
                released=True, reasons=(), lease=_record(refreshed)
            )
