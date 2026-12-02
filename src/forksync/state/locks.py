"""Repository-scoped exclusive leases with explicit reconciliation gates."""

from __future__ import annotations

import json
import os
import sqlite3
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from ..errors import BlockedError, InvalidInputError, SecurityFailure
from ..ids import new_opaque_id, validate_id
from .db import Database, now_ms

DEFAULT_LEASE_TTL_MS = 60 * 60 * 1000


def _require_pid(value: Any, label: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise InvalidInputError(
            f"{label} must be a positive integer",
            code="LEASE_PROCESS_IDENTITY",
            stage="lease",
        )
    return value


def _require_process_start(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InvalidInputError(
            f"{label} must be a non-empty process-start identity",
            code="LEASE_PROCESS_IDENTITY",
            stage="lease",
        )
    return value


def _require_active(value: Any, *, allow_none: bool = True) -> bool | None:
    if value is None and allow_none:
        return None
    if not isinstance(value, bool):
        raise InvalidInputError(
            "process activity observation must be true, false, or unknown",
            code="LEASE_PROCESS_OBSERVATION",
            stage="lease",
        )
    return value


@dataclass(frozen=True)
class ProcessObservation:
    pid: int
    process_start: str | None
    active: bool | None

    def __post_init__(self) -> None:
        _require_pid(self.pid, "process observation pid")
        if self.process_start is not None:
            _require_process_start(
                self.process_start, "process observation start identity"
            )
        _require_active(self.active)


@dataclass(frozen=True)
class LeaseObservation:
    owner_pid: int
    owner_start: str
    owner_active: bool | None
    children: tuple[ProcessObservation, ...] = ()
    external_operations_resolved: bool | None = None

    def __post_init__(self) -> None:
        _require_pid(self.owner_pid, "lease owner pid")
        _require_process_start(self.owner_start, "lease owner start identity")
        _require_active(self.owner_active)
        children = self.children
        if isinstance(children, list):
            children = tuple(children)
        if not isinstance(children, tuple):
            raise InvalidInputError(
                "lease children must be process observations",
                code="LEASE_CHILD_OBSERVATION",
                stage="lease",
            )
        for child in children:
            if not isinstance(child, ProcessObservation):
                raise InvalidInputError(
                    "lease children must be process observations",
                    code="LEASE_CHILD_OBSERVATION",
                    stage="lease",
                )
        object.__setattr__(self, "children", children)
        _require_active(self.external_operations_resolved)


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
    """Resolve an existing directory to one filesystem exclusivity identity."""

    raw = os.fspath(resource)
    if not isinstance(raw, str) or not raw.strip():
        raise InvalidInputError(
            "resource path must be non-empty",
            code="LEASE_RESOURCE_KEY",
            stage="lease",
        )
    if raw.startswith("repo:"):
        raise InvalidInputError(
            "pre-prefixed resource keys are not accepted as canonical identity",
            code="LEASE_RESOURCE_UNSUPPORTED",
            stage="lease",
        )
    expanded = os.path.expanduser(raw)
    if not os.path.exists(expanded):
        raise InvalidInputError(
            f"resource does not exist: {expanded}",
            code="LEASE_RESOURCE_UNSUPPORTED",
            stage="lease",
        )
    try:
        resolved = os.path.realpath(expanded)
        identity = os.stat(resolved)
    except OSError as exc:
        raise InvalidInputError(
            f"resource identity cannot be observed: {expanded}",
            code="LEASE_RESOURCE_UNSUPPORTED",
            stage="lease",
        ) from exc
    if not stat.S_ISDIR(identity.st_mode):
        raise InvalidInputError(
            f"resource is not a directory: {expanded}",
            code="LEASE_RESOURCE_UNSUPPORTED",
            stage="lease",
        )
    return f"repo:{identity.st_dev}:{identity.st_ino}"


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


def _child_payload(child: ProcessObservation | dict[str, Any]) -> dict[str, Any]:
    if isinstance(child, ProcessObservation):
        return {
            "pid": child.pid,
            "process_start": child.process_start,
            "active": child.active,
        }
    if isinstance(child, dict):
        try:
            observation = ProcessObservation(
                pid=child["pid"],
                process_start=child["process_start"],
                active=child["active"],
            )
        except (KeyError, TypeError) as exc:
            raise InvalidInputError(
                "child observation has an invalid shape",
                code="LEASE_CHILD_OBSERVATION",
                stage="lease",
            ) from exc
        return {
            "pid": observation.pid,
            "process_start": observation.process_start,
            "active": observation.active,
        }
    raise InvalidInputError(
        "child observations must be explicit process observations",
        code="LEASE_CHILD_OBSERVATION",
        stage="lease",
    )


def _children_payload(
    children: Sequence[ProcessObservation] | Sequence[dict[str, Any]],
) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, str | None], set[bool | None]] = {}
    for child in children:
        item = _child_payload(child)
        key = (item["pid"], item["process_start"])
        grouped.setdefault(key, set()).add(item["active"])
    payload: list[dict[str, Any]] = []
    for (pid, process_start), activities in grouped.items():
        active: bool | None
        if process_start is None or len(activities) != 1:
            active = None
        else:
            active = next(iter(activities))
        payload.append(
            {
                "pid": pid,
                "process_start": process_start,
                "active": active,
            }
        )
    return sorted(
        payload,
        key=lambda item: (
            item["pid"],
            item["process_start"] or "",
            str(item["active"]),
        ),
    )


def _stored_children(lease: LeaseRecord) -> list[dict[str, Any]]:
    try:
        payload = json.loads(lease.child_observations_json)
    except json.JSONDecodeError as exc:
        raise BlockedError(
            "stored lease child observations are invalid",
            code="LEASE_OBSERVATION_STATE",
            stage="lease",
        ) from exc
    if not isinstance(payload, list):
        raise BlockedError(
            "stored lease child observations are not a list",
            code="LEASE_OBSERVATION_STATE",
            stage="lease",
        )
    return _children_payload(payload)


def _merge_child_observations(
    stored: list[dict[str, Any]],
    observed: Sequence[ProcessObservation],
) -> tuple[list[dict[str, Any]], list[str]]:
    observed_payload = _children_payload(observed)
    merged: list[dict[str, Any]] = []
    reasons: list[str] = []
    used_observed: set[int] = set()

    for known in stored:
        matching_index = None
        for index, candidate in enumerate(observed_payload):
            if index in used_observed:
                continue
            if candidate["pid"] != known["pid"]:
                continue
            if (
                known["process_start"] is not None
                and candidate["process_start"] == known["process_start"]
            ):
                matching_index = index
                break
        if matching_index is not None:
            used_observed.add(matching_index)
            current = dict(observed_payload[matching_index])
            merged.append(current)
            if current["active"] is True:
                reasons.append(f"child_active:{current['pid']}")
            elif current["active"] is None:
                reasons.append(f"child_unknown:{current['pid']}")
            continue

        conflicting = any(
            candidate["pid"] == known["pid"] for candidate in observed_payload
        )
        retained = dict(known)
        retained["active"] = None
        merged.append(retained)
        if known["process_start"] is None:
            reasons.append(f"child_unknown:{known['pid']}")
        elif conflicting:
            reasons.append(f"child_identity_conflict:{known['pid']}")
        else:
            reasons.append(f"child_unobserved:{known['pid']}")

    for index, candidate in enumerate(observed_payload):
        if index in used_observed:
            continue
        if any(
            item["pid"] == candidate["pid"]
            and item["process_start"] == candidate["process_start"]
            for item in merged
        ):
            continue
        merged.append(dict(candidate))
        if candidate["active"] is True:
            reasons.append(f"child_active:{candidate['pid']}")
        elif candidate["active"] is None:
            reasons.append(f"child_unknown:{candidate['pid']}")

    return _children_payload(merged), sorted(set(reasons))


def _durable_unresolved_reasons(
    connection: sqlite3.Connection, lease: LeaseRecord
) -> list[str]:
    operation_states = ("intended", "started", "ambiguous")
    dispatch_phases = ("potentially_sent", "ambiguous", "terminal_observed")
    if lease.run_id is not None:
        operations = connection.execute(
            "SELECT operation_id, state FROM operation WHERE run_id = ? "
            "AND state IN ('intended','started','ambiguous') "
            "ORDER BY operation_id",
            (lease.run_id,),
        ).fetchall()
        attempts = connection.execute(
            "SELECT attempt_id, phase FROM dispatch_attempt WHERE run_id = ? "
            "AND phase IN ('potentially_sent','ambiguous','terminal_observed') "
            "ORDER BY attempt_id",
            (lease.run_id,),
        ).fetchall()
    else:
        operations = connection.execute(
            "SELECT o.operation_id, o.state FROM operation o "
            "JOIN run r ON r.run_id = o.run_id "
            "WHERE r.project_id = ? "
            "AND o.state IN ('intended','started','ambiguous') "
            "ORDER BY o.operation_id",
            (lease.project_id,),
        ).fetchall()
        attempts = connection.execute(
            "SELECT d.attempt_id, d.phase FROM dispatch_attempt d "
            "JOIN run r ON r.run_id = d.run_id "
            "WHERE r.project_id = ? "
            "AND d.phase IN ('potentially_sent','ambiguous','terminal_observed') "
            "ORDER BY d.attempt_id",
            (lease.project_id,),
        ).fetchall()
    reasons = [
        f"operation_{str(row['state'])}:{row['operation_id']}"
        for row in operations
    ]
    reasons.extend(
        f"dispatch_{str(row['phase'])}:{row['attempt_id']}" for row in attempts
    )
    return reasons


def _reconciliation_reasons(
    connection: sqlite3.Connection,
    lease: LeaseRecord,
    observation: LeaseObservation,
    *,
    require_owner_inactive: bool,
) -> tuple[list[str], str]:
    if (
        lease.owner_pid != observation.owner_pid
        or lease.owner_start != observation.owner_start
    ):
        raise SecurityFailure(
            "reconciliation observation does not identify the recorded owner",
            code="LEASE_OWNER_MISMATCH",
            stage="lease",
        )
    reasons: list[str] = []
    if require_owner_inactive:
        if observation.owner_active is True:
            reasons.append("owner_active")
        elif observation.owner_active is None:
            reasons.append("owner_unknown")
    elif observation.owner_active is None:
        reasons.append("owner_unknown")

    merged, child_reasons = _merge_child_observations(
        _stored_children(lease), observation.children
    )
    reasons.extend(child_reasons)
    if observation.external_operations_resolved is not True:
        reasons.append("external_operations_unresolved")
    reasons.extend(_durable_unresolved_reasons(connection, lease))
    children_json = json.dumps(
        merged, sort_keys=True, separators=(",", ":")
    )
    return sorted(set(reasons)), children_json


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
        _require_pid(owner_pid, "lease owner_pid")
        _require_process_start(owner_start, "lease owner_start")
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
            project_row = connection_.execute(
                "SELECT project_id FROM project WHERE project_id = ?",
                (project_id,),
            ).fetchone()
            if project_row is None:
                raise InvalidInputError(
                    f"project does not exist: {project_id}",
                    code="LEASE_PROJECT_UNKNOWN",
                    stage="lease",
                )
            if run_id is not None:
                run_row = connection_.execute(
                    "SELECT project_id FROM run WHERE run_id = ?", (run_id,)
                ).fetchone()
                if run_row is None:
                    raise InvalidInputError(
                        f"run does not exist: {run_id}",
                        code="LEASE_RUN_UNKNOWN",
                        stage="lease",
                    )
                if str(run_row["project_id"]) != project_id:
                    raise InvalidInputError(
                        "lease run belongs to a different project",
                        code="LEASE_PROJECT_RUN_MISMATCH",
                        stage="lease",
                    )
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
        observation: LeaseObservation | None = None,
    ) -> LeaseRecord:
        if not isinstance(observation, LeaseObservation):
            raise BlockedError(
                "lease release requires an explicit observation",
                code="LEASE_OBSERVATION_REQUIRED",
                stage="lease",
                next_action="supply owner, child, and external-operation observations",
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
            if lease.owner_pid != owner_pid or lease.owner_start != owner_start:
                raise SecurityFailure(
                    "only the recorded lease owner can release this lease",
                    code="LEASE_OWNER_MISMATCH",
                    stage="lease",
                )
            if lease.status == "released":
                return lease
            reasons, children_json = _reconciliation_reasons(
                connection, lease, observation, require_owner_inactive=False
            )
            connection.execute(
                "UPDATE lock_lease SET child_observations_json = ? "
                "WHERE lease_id = ?",
                (children_json, lease_id),
            )
            if reasons:
                result_lease = _record(
                    connection.execute(
                        "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
                    ).fetchone()
                )
            else:
                connection.execute(
                    "UPDATE lock_lease SET status = 'released', reconciled_at = ? "
                    "WHERE lease_id = ? AND status = 'active'",
                    (now_ms(), lease_id),
                )
                result_lease = _record(
                    connection.execute(
                        "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
                    ).fetchone()
                )
        if reasons:
            raise BlockedError(
                "lease release is blocked by unresolved observations: "
                + ", ".join(reasons),
                code="HOLD_LEASE_UNRESOLVED",
                stage="lease",
                next_action="resolve children and external operations, then retry",
            )
        return result_lease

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
            if lease.status == "released":
                return ReconciliationResult(
                    released=True, reasons=(), lease=lease
                )
            reasons, children_json = _reconciliation_reasons(
                connection, lease, observation, require_owner_inactive=True
            )
            connection.execute(
                "UPDATE lock_lease SET child_observations_json = ? "
                "WHERE lease_id = ?",
                (children_json, lease_id),
            )
            if reasons:
                refreshed = connection.execute(
                    "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
                ).fetchone()
                return ReconciliationResult(
                    released=False,
                    reasons=tuple(reasons),
                    lease=_record(refreshed),
                )
            connection.execute(
                "UPDATE lock_lease SET status = 'released', reconciled_at = ? "
                "WHERE lease_id = ? AND status = 'active'",
                (now_ms(), lease_id),
            )
            refreshed = connection.execute(
                "SELECT * FROM lock_lease WHERE lease_id = ?", (lease_id,)
            ).fetchone()
            return ReconciliationResult(
                released=True, reasons=(), lease=_record(refreshed)
            )
