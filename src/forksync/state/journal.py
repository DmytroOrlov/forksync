"""External-operation journal with guarded state transitions."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any, Callable

from ..errors import InvalidInputError
from ..ids import new_id, validate_id
from .db import Database, now_ms

OPERATION_STATES = frozenset(
    {"intended", "started", "completed", "failed", "ambiguous"}
)
SUBJECT_TYPES = frozenset(
    {"git", "dispatch", "session_create", "validation", "artifact", "promotion"}
)
_TERMINAL_STATES = frozenset({"completed", "failed"})


def canonical_json(payload: Any) -> str:
    if payload is None:
        return "null"
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


@dataclass(frozen=True)
class OperationRecord:
    operation_id: str
    run_id: str
    subject_type: str
    subject_id: str
    kind: str
    state: str
    intent_json: str
    preconditions_json: str
    expected_old_json: str | None
    expected_new_json: str | None
    observed_json: str | None
    result_json: str | None
    created_at: int
    updated_at: int


class OperationJournal:
    """Records operation intent before an external boundary and facts after."""

    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def _row(row: sqlite3.Row) -> OperationRecord:
        return OperationRecord(
            operation_id=str(row["operation_id"]),
            run_id=str(row["run_id"]),
            subject_type=str(row["subject_type"]),
            subject_id=str(row["subject_id"]),
            kind=str(row["kind"]),
            state=str(row["state"]),
            intent_json=str(row["intent_json"]),
            preconditions_json=str(row["preconditions_json"]),
            expected_old_json=(
                None if row["expected_old_json"] is None else str(row["expected_old_json"])
            ),
            expected_new_json=(
                None if row["expected_new_json"] is None else str(row["expected_new_json"])
            ),
            observed_json=(
                None if row["observed_json"] is None else str(row["observed_json"])
            ),
            result_json=(
                None if row["result_json"] is None else str(row["result_json"])
            ),
            created_at=int(row["created_at"]),
            updated_at=int(row["updated_at"]),
        )

    def intend(
        self,
        run_id: str,
        subject_type: str,
        subject_id: str,
        kind: str,
        *,
        intent: dict[str, Any],
        preconditions: dict[str, Any],
        expected_old: dict[str, Any] | None = None,
        expected_new: dict[str, Any] | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> OperationRecord:
        validate_id(run_id, "run")
        if subject_type not in SUBJECT_TYPES:
            raise InvalidInputError(
                f"unsupported operation subject type: {subject_type}",
                code="OPERATION_SUBJECT_TYPE",
                stage="journal",
            )
        if not isinstance(subject_id, str) or not subject_id.strip():
            raise InvalidInputError(
                "operation subject identity must be non-empty",
                code="OPERATION_SUBJECT_ID",
                stage="journal",
            )
        if not isinstance(kind, str) or not kind.strip():
            raise InvalidInputError(
                "operation kind must be non-empty",
                code="OPERATION_KIND",
                stage="journal",
            )
        if not isinstance(intent, dict) or not isinstance(preconditions, dict):
            raise InvalidInputError(
                "operation intent and preconditions must be objects",
                code="OPERATION_INTENT",
                stage="journal",
            )

        operation_id = new_id("op")
        timestamp = now_ms()
        values = (
            operation_id,
            run_id,
            subject_type,
            subject_id,
            kind,
            "intended",
            canonical_json(intent),
            canonical_json(preconditions),
            canonical_json(expected_old) if expected_old is not None else None,
            canonical_json(expected_new) if expected_new is not None else None,
            None,
            None,
            timestamp,
            timestamp,
        )

        def execute(connection_: sqlite3.Connection) -> OperationRecord:
            try:
                connection_.execute(
                    "INSERT INTO operation(operation_id, run_id, subject_type, "
                    "subject_id, kind, state, intent_json, preconditions_json, "
                    "expected_old_json, expected_new_json, observed_json, "
                    "result_json, created_at, updated_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    values,
                )
            except sqlite3.IntegrityError as exc:
                raise InvalidInputError(
                    "operation intent could not be persisted",
                    code="OPERATION_INSERT_FAILED",
                    stage="journal",
                ) from exc
            row = connection_.execute(
                "SELECT * FROM operation WHERE operation_id = ?", (operation_id,)
            ).fetchone()
            return self._row(row)

        if connection is None:
            with self.database.transaction() as transaction:
                return execute(transaction)
        return execute(connection)

    def get(self, operation_id: str) -> OperationRecord:
        validate_id(operation_id, "op")
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM operation WHERE operation_id = ?", (operation_id,)
            ).fetchone()
        if row is None:
            raise InvalidInputError(
                f"operation does not exist: {operation_id}",
                code="OPERATION_UNKNOWN",
                stage="journal",
            )
        return self._row(row)

    def list_for_run(self, run_id: str) -> list[OperationRecord]:
        validate_id(run_id, "run")
        with self.database.read_connection() as connection:
            rows = connection.execute(
                "SELECT * FROM operation WHERE run_id = ? ORDER BY created_at, rowid",
                (run_id,),
            ).fetchall()
        return [self._row(row) for row in rows]

    def _transition(
        self,
        operation_id: str,
        *,
        allowed_from: frozenset[str],
        new_state: str,
        observed: Any = None,
        result: Any = None,
        require_observation: bool = False,
        guard: Callable[[OperationRecord], None] | None = None,
    ) -> OperationRecord:
        validate_id(operation_id, "op")
        if new_state not in OPERATION_STATES:
            raise InvalidInputError(
                f"unsupported operation state: {new_state}",
                code="OPERATION_STATE",
                stage="journal",
            )
        if require_observation and observed is None:
            raise InvalidInputError(
                "operation observation is required",
                code="OPERATION_OBSERVATION_REQUIRED",
                stage="journal",
            )
        with self.database.transaction() as connection:
            row = connection.execute(
                "SELECT * FROM operation WHERE operation_id = ?", (operation_id,)
            ).fetchone()
            if row is None:
                raise InvalidInputError(
                    f"operation does not exist: {operation_id}",
                    code="OPERATION_UNKNOWN",
                    stage="journal",
                )
            current = self._row(row)
            if current.state not in allowed_from:
                raise InvalidInputError(
                    f"operation {operation_id} cannot transition from "
                    f"{current.state} to {new_state}",
                    code="OPERATION_INVALID_TRANSITION",
                    stage="journal",
                )
            if guard is not None:
                guard(current)
            updated = connection.execute(
                "UPDATE operation SET state = ?, observed_json = COALESCE(?, "
                "observed_json), result_json = COALESCE(?, result_json), "
                "updated_at = ? WHERE operation_id = ? AND state = ?",
                (
                    new_state,
                    canonical_json(observed) if observed is not None else None,
                    canonical_json(result) if result is not None else None,
                    now_ms(),
                    operation_id,
                    current.state,
                ),
            )
            if updated.rowcount != 1:
                raise InvalidInputError(
                    f"operation {operation_id} changed concurrently",
                    code="OPERATION_INVALID_TRANSITION",
                    stage="journal",
                )
            refreshed = connection.execute(
                "SELECT * FROM operation WHERE operation_id = ?", (operation_id,)
            ).fetchone()
            return self._row(refreshed)

    def start(self, operation_id: str) -> OperationRecord:
        return self._transition(
            operation_id, allowed_from=frozenset({"intended"}), new_state="started"
        )

    def complete(
        self,
        operation_id: str,
        *,
        observed: Any = None,
        result: Any = None,
    ) -> OperationRecord:
        def guard(current: OperationRecord) -> None:
            if current.state != "ambiguous":
                return
            if not isinstance(observed, dict) or not observed or not isinstance(
                result, dict
            ) or not result:
                raise InvalidInputError(
                    "ambiguous operation completion requires attributable result evidence",
                    code="OPERATION_RECOVERY_EVIDENCE_REQUIRED",
                    stage="journal",
                )
            if current.subject_type == "session_create":
                session_id = observed.get("session_id")
                if (
                    not isinstance(session_id, str)
                    or not session_id
                    or result.get("session_id") != session_id
                    or result.get("status") != "created"
                ):
                    raise InvalidInputError(
                        "ambiguous session creation requires matching actual "
                        "observed/result session identity and created status",
                        code="OPERATION_RECOVERY_EVIDENCE_REQUIRED",
                        stage="journal",
                    )

        return self._transition(
            operation_id,
            allowed_from=frozenset({"started", "ambiguous"}),
            new_state="completed",
            observed=observed,
            result=result,
            require_observation=True,
            guard=guard,
        )

    def fail(
        self,
        operation_id: str,
        *,
        observed: Any = None,
        result: Any = None,
    ) -> OperationRecord:
        def guard(current: OperationRecord) -> None:
            if current.state != "ambiguous":
                return
            if (
                not isinstance(observed, dict) or not observed
                or not isinstance(result, dict)
                or result.get("definitive") is not True
                or result.get("status", result.get("outcome")) != "failed"
                or ("outcome" in result and result["outcome"] != "failed")
            ):
                raise InvalidInputError(
                    "ambiguous operation failure requires definitive attributable evidence",
                    code="OPERATION_AMBIGUITY_UNRESOLVED",
                    stage="journal",
                )

        return self._transition(
            operation_id,
            allowed_from=frozenset({"intended", "started", "ambiguous"}),
            new_state="failed",
            observed=observed,
            result=result,
            guard=guard,
        )

    def mark_ambiguous(
        self,
        operation_id: str,
        *,
        observed: Any = None,
        result: Any = None,
    ) -> OperationRecord:
        return self._transition(
            operation_id,
            allowed_from=frozenset({"started"}),
            new_state="ambiguous",
            observed=observed,
            result=result,
            require_observation=True,
        )

    def observe(self, operation_id: str, observation: Any) -> OperationRecord:
        validate_id(operation_id, "op")
        with self.database.transaction() as connection:
            updated = connection.execute(
                "UPDATE operation SET observed_json = ?, updated_at = ? "
                "WHERE operation_id = ? AND state IN ('intended','started','ambiguous')",
                (canonical_json(observation), now_ms(), operation_id),
            )
            if updated.rowcount != 1:
                existing = connection.execute(
                    "SELECT state FROM operation WHERE operation_id = ?",
                    (operation_id,),
                ).fetchone()
                if existing is None:
                    raise InvalidInputError(
                        f"operation does not exist: {operation_id}",
                        code="OPERATION_UNKNOWN",
                        stage="journal",
                    )
                raise InvalidInputError(
                    "observation cannot modify a terminal operation",
                    code="OPERATION_INVALID_TRANSITION",
                    stage="journal",
                )
            row = connection.execute(
                "SELECT * FROM operation WHERE operation_id = ?", (operation_id,)
            ).fetchone()
            return self._row(row)
