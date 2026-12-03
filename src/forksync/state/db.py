"""Single durable SQLite owner with forward-only transactional migrations."""

from __future__ import annotations

import os
import sqlite3
import time
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Final

from ..errors import (
    BlockedError,
    FatalStateError,
    IntegrityFailure,
    InvalidInputError,
    RecoverableError,
)

SCHEMA_VERSION: Final[int] = 6
BUSY_TIMEOUT_MS: Final[int] = 5000


def now_ms() -> int:
    """UTC epoch milliseconds used by every durable timestamp."""

    return time.time_ns() // 1_000_000


class SchemaNewerError(BlockedError):
    default_code = "SCHEMA_NEWER_THAN_CONTROLLER"
    default_stage = "state"


class UnknownSchemaError(FatalStateError):
    default_code = "STATE_UNKNOWN_SCHEMA"
    default_stage = "state"


class MigrationError(FatalStateError):
    default_code = "STATE_MIGRATION_FAILED"
    default_stage = "state"

    def __init__(self, version: int, message: str) -> None:
        self.failing_version = version
        super().__init__(
            f"schema migration to version {version} failed: {message}",
            code="STATE_MIGRATION_FAILED",
            next_action="restore the pre-migration backup and inspect the failure",
        )


_S00_SCHEMA: Final[tuple[str, ...]] = (
    """
    CREATE TABLE schema_meta (
        version INTEGER PRIMARY KEY,
        applied_at INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE artifact (
        artifact_id TEXT PRIMARY KEY,
        sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
        size INTEGER NOT NULL CHECK (size >= 0),
        media_type TEXT NOT NULL,
        relative_path TEXT NOT NULL,
        created_at INTEGER NOT NULL,
        UNIQUE (sha256, size)
    )
    """,
    """
    CREATE TABLE runtime_installation (
        runtime_id TEXT PRIMARY KEY,
        installation_path TEXT NOT NULL,
        realpath TEXT NOT NULL,
        sha256 TEXT NOT NULL,
        version TEXT NOT NULL,
        status TEXT NOT NULL,
        registered_at INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE project (
        project_id TEXT PRIMARY KEY,
        human_id TEXT NOT NULL UNIQUE,
        active_config_id TEXT REFERENCES config_snapshot(config_id),
        status TEXT NOT NULL,
        created_at INTEGER NOT NULL,
        updated_at INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE config_snapshot (
        config_id TEXT PRIMARY KEY,
        scope TEXT NOT NULL CHECK (scope IN ('global','project','run')),
        project_id TEXT REFERENCES project(project_id),
        version INTEGER NOT NULL CHECK (version >= 1),
        content_hash TEXT NOT NULL,
        artifact_id TEXT NOT NULL REFERENCES artifact(artifact_id),
        redacted_json TEXT NOT NULL,
        created_at INTEGER NOT NULL,
        CHECK (
            (scope = 'global' AND project_id IS NULL)
            OR (scope IN ('project','run') AND project_id IS NOT NULL)
        )
    )
    """,
    """
    CREATE UNIQUE INDEX config_snapshot_global_version
        ON config_snapshot(version) WHERE scope = 'global'
    """,
    """
    CREATE UNIQUE INDEX config_snapshot_project_version
        ON config_snapshot(project_id, version) WHERE scope = 'project'
    """,
    """
    CREATE TABLE execution_profile (
        execution_profile_id TEXT PRIMARY KEY,
        runtime_id TEXT NOT NULL REFERENCES runtime_installation(runtime_id),
        provider TEXT NOT NULL,
        model TEXT NOT NULL,
        variant TEXT,
        agent TEXT NOT NULL,
        focus TEXT NOT NULL,
        status TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE run (
        run_id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES project(project_id),
        target_requested TEXT NOT NULL,
        target_pin TEXT,
        status TEXT NOT NULL,
        phase TEXT NOT NULL,
        budget_snapshot_json TEXT NOT NULL,
        config_id TEXT NOT NULL REFERENCES config_snapshot(config_id),
        created_at INTEGER NOT NULL,
        ended_at INTEGER,
        escalation_reason TEXT
    )
    """,
    """
    CREATE TRIGGER run_target_pin_immutable
    BEFORE UPDATE OF target_pin ON run
    WHEN OLD.target_pin IS NOT NULL
        AND (NEW.target_pin IS NULL OR NEW.target_pin <> OLD.target_pin)
    BEGIN
        SELECT RAISE(ABORT, 'run target pin is immutable');
    END
    """,
    """
    CREATE TABLE agent_session (
        session_id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL REFERENCES run(run_id),
        execution_profile_id TEXT NOT NULL
            REFERENCES execution_profile(execution_profile_id),
        runtime_id TEXT NOT NULL REFERENCES runtime_installation(runtime_id),
        role TEXT NOT NULL CHECK (role IN ('planning','implementation','review')),
        status TEXT NOT NULL,
        requested_provider TEXT,
        requested_model TEXT,
        requested_variant TEXT,
        requested_agent TEXT,
        actual_provider TEXT,
        actual_model TEXT,
        actual_variant TEXT,
        actual_agent TEXT,
        started_at INTEGER,
        ended_at INTEGER
    )
    """,
    """
    CREATE TABLE operation (
        operation_id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL REFERENCES run(run_id),
        subject_type TEXT NOT NULL CHECK (
            subject_type IN (
                'git','dispatch','session_create','validation','artifact','promotion'
            )
        ),
        subject_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        state TEXT NOT NULL CHECK (
            state IN ('intended','started','completed','failed','ambiguous')
        ),
        intent_json TEXT NOT NULL,
        preconditions_json TEXT NOT NULL,
        expected_old_json TEXT,
        expected_new_json TEXT,
        observed_json TEXT,
        result_json TEXT,
        created_at INTEGER NOT NULL,
        updated_at INTEGER NOT NULL
    )
    """,
    """
    CREATE TRIGGER operation_identity_immutable
    BEFORE UPDATE OF operation_id, run_id, subject_type, subject_id, kind,
        intent_json, preconditions_json, expected_old_json, expected_new_json,
        created_at
    ON operation
    BEGIN
        SELECT RAISE(ABORT, 'operation identity is immutable');
    END
    """,
    """
    CREATE TABLE dispatch_attempt (
        attempt_id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL REFERENCES run(run_id),
        assignment_id TEXT,
        assignment_version INTEGER,
        session_id TEXT REFERENCES agent_session(session_id),
        session_creation_operation_id TEXT REFERENCES operation(operation_id),
        role TEXT NOT NULL CHECK (role IN ('planning','implementation','review')),
        execution_profile_id TEXT NOT NULL
            REFERENCES execution_profile(execution_profile_id),
        kind TEXT NOT NULL CHECK (
            kind IN ('planning','implementation','review','validation_feedback','command')
        ),
        request_hash TEXT NOT NULL,
        requested_identity_json TEXT NOT NULL,
        prior_session_state_json TEXT NOT NULL,
        admission_identity_json TEXT NOT NULL,
        phase TEXT NOT NULL CHECK (
            phase IN (
                'prepared','potentially_sent','terminal_observed','ambiguous',
                'reconciled','failed'
            )
        ),
        execution_outcome TEXT NOT NULL CHECK (
            execution_outcome IN ('not_sent','admitted','completed','failed','unknown')
        ),
        prepared_at INTEGER NOT NULL,
        boundary_crossed_at INTEGER,
        observed_at INTEGER,
        http_status INTEGER,
        result_json TEXT
    )
    """,
    """
    CREATE TRIGGER dispatch_attempt_identity_immutable
    BEFORE UPDATE OF attempt_id, run_id, assignment_id, assignment_version,
        session_id, session_creation_operation_id, role, execution_profile_id,
        kind, request_hash, requested_identity_json, prior_session_state_json,
        admission_identity_json, prepared_at
    ON dispatch_attempt
    BEGIN
        SELECT RAISE(ABORT, 'dispatch attempt identity is immutable');
    END
    """,
    """
    CREATE TRIGGER dispatch_attempt_reconciled_immutable
    BEFORE UPDATE ON dispatch_attempt
    WHEN OLD.phase = 'reconciled'
    BEGIN
        SELECT RAISE(ABORT, 'reconciled dispatch attempt is immutable');
    END
    """,
    """
    CREATE TABLE lock_lease (
        lease_id TEXT PRIMARY KEY,
        resource_key TEXT NOT NULL UNIQUE,
        project_id TEXT NOT NULL REFERENCES project(project_id),
        run_id TEXT REFERENCES run(run_id),
        owner_pid INTEGER NOT NULL,
        owner_start TEXT NOT NULL,
        child_observations_json TEXT NOT NULL,
        acquired_at INTEGER NOT NULL,
        expires_at INTEGER NOT NULL,
        reconciled_at INTEGER,
        status TEXT NOT NULL CHECK (status IN ('active','released'))
    )
    """,
)

MIGRATIONS: dict[int, tuple[str, ...]] = {1: _S00_SCHEMA}

_S01_SCHEMA: Final[tuple[str, ...]] = (
    """
    ALTER TABLE runtime_installation
        ADD COLUMN dependency_closure_hash TEXT
    """,
    """
    ALTER TABLE runtime_installation
        ADD COLUMN source TEXT CHECK (
            source IS NULL
            OR source IN ('independent_install','controller_copy')
        )
    """,
    """
    ALTER TABLE runtime_installation
        ADD COLUMN owner_uid INTEGER CHECK (
            owner_uid IS NULL OR owner_uid >= 0
        )
    """,
    """
    CREATE INDEX runtime_installation_realpath
        ON runtime_installation(realpath)
    """,
    """
    CREATE TABLE runtime_process_observation (
        observation_id TEXT PRIMARY KEY,
        runtime_id TEXT NOT NULL
            REFERENCES runtime_installation(runtime_id),
        run_id TEXT REFERENCES run(run_id),
        pid INTEGER NOT NULL CHECK (pid > 0),
        owner_uid INTEGER NOT NULL CHECK (owner_uid >= 0),
        process_start TEXT NOT NULL,
        executable_realpath TEXT NOT NULL,
        bound_address TEXT NOT NULL,
        tls_ca_mode TEXT NOT NULL,
        observed_at INTEGER NOT NULL,
        result TEXT NOT NULL CHECK (result IN ('pass','fail','unknown')),
        evidence_artifact_id TEXT REFERENCES artifact(artifact_id)
    )
    """,
    """
    CREATE INDEX runtime_process_observation_runtime
        ON runtime_process_observation(runtime_id, observed_at)
    """,
    """
    CREATE TABLE trust_observation (
        observation_id TEXT PRIMARY KEY,
        runtime_id TEXT NOT NULL
            REFERENCES runtime_installation(runtime_id),
        process_observation_id TEXT
            REFERENCES runtime_process_observation(observation_id),
        run_id TEXT REFERENCES run(run_id),
        kind TEXT NOT NULL,
        expected TEXT NOT NULL,
        observed TEXT NOT NULL,
        result TEXT NOT NULL CHECK (result IN ('pass','fail','unknown')),
        evidence_artifact_id TEXT REFERENCES artifact(artifact_id),
        created_at INTEGER NOT NULL
    )
    """,
    """
    CREATE INDEX trust_observation_runtime
        ON trust_observation(runtime_id, created_at)
    """,
    """
    CREATE TABLE command_manifest (
        command_manifest_id TEXT PRIMARY KEY,
        runtime_id TEXT NOT NULL
            REFERENCES runtime_installation(runtime_id),
        execution_profile_id TEXT NOT NULL
            REFERENCES execution_profile(execution_profile_id),
        name TEXT NOT NULL,
        registration_source TEXT NOT NULL CHECK (
            registration_source IN (
                'config_document','markdown','plugin','built_in'
            )
        ),
        plugin_id TEXT,
        source_path TEXT NOT NULL,
        source_hash TEXT NOT NULL CHECK (length(source_hash) = 64),
        template_hash TEXT CHECK (
            template_hash IS NULL OR length(template_hash) = 64
        ),
        has_shell_expression INTEGER NOT NULL CHECK (
            has_shell_expression IN (0, 1)
        ),
        callback_authorized INTEGER NOT NULL DEFAULT 0 CHECK (
            callback_authorized IN (0, 1)
        ),
        configured_agent TEXT,
        configured_model TEXT,
        configured_variant TEXT,
        allowed_roles_json TEXT NOT NULL,
        argument_policy TEXT NOT NULL CHECK (
            argument_policy IN ('inline_plain_prompt','safe_token','none')
        ),
        status TEXT NOT NULL,
        UNIQUE (runtime_id, execution_profile_id, name)
    )
    """,
    """
    CREATE INDEX command_manifest_name
        ON command_manifest(name)
    """,
)
MIGRATIONS[2] = _S01_SCHEMA

_V03_REPOSITORY_SCHEMA: Final[tuple[str, ...]] = (
    """
    CREATE TABLE repository_identity (
        repository_id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL UNIQUE REFERENCES project(project_id),
        root_commit TEXT NOT NULL,
        remote_fingerprint TEXT NOT NULL,
        object_format TEXT NOT NULL,
        fingerprint_json TEXT NOT NULL,
        first_seen_path TEXT NOT NULL,
        current_path TEXT NOT NULL,
        verified_at INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE project_path (
        project_path_id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES project(project_id),
        path TEXT NOT NULL,
        canonical_path TEXT NOT NULL,
        is_primary INTEGER NOT NULL CHECK (is_primary IN (0, 1)),
        last_verified_at INTEGER NOT NULL,
        status TEXT NOT NULL,
        UNIQUE (project_id, canonical_path)
    )
    """,
    """
    CREATE UNIQUE INDEX project_path_primary
        ON project_path(project_id) WHERE is_primary = 1
    """,
    """
    CREATE INDEX project_path_canonical
        ON project_path(canonical_path)
    """,
)
MIGRATIONS[3] = _V03_REPOSITORY_SCHEMA

_V03_GIT_SCHEMA: Final[tuple[str, ...]] = (
    """
    CREATE TABLE contract_version (
        contract_id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES project(project_id),
        source_path TEXT NOT NULL,
        content_hash TEXT NOT NULL CHECK (length(content_hash) = 64),
        version TEXT NOT NULL,
        status TEXT NOT NULL CHECK (
            status IN ('draft', 'approved', 'superseded')
        ),
        approved_by TEXT,
        approved_at INTEGER,
        UNIQUE (project_id, content_hash)
    )
    """,
    """
    CREATE TABLE checkpoint (
        checkpoint_id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES project(project_id),
        run_id TEXT NOT NULL REFERENCES run(run_id),
        acceptance_kind TEXT NOT NULL CHECK (
            acceptance_kind IN ('initial', 'migration')
        ),
        parent_checkpoint_id TEXT REFERENCES checkpoint(checkpoint_id),
        upstream_sha TEXT NOT NULL,
        fork_sha TEXT NOT NULL,
        tree_sha TEXT NOT NULL,
        contract_id TEXT NOT NULL REFERENCES contract_version(contract_id),
        execution_profile_id TEXT NOT NULL
            REFERENCES execution_profile(execution_profile_id),
        validation_bundle_id TEXT,
        review_bundle_id TEXT,
        ref_name TEXT NOT NULL,
        created_at INTEGER NOT NULL,
        CHECK (
            (acceptance_kind = 'initial' AND parent_checkpoint_id IS NULL)
            OR (acceptance_kind = 'migration' AND parent_checkpoint_id IS NOT NULL)
        ),
        UNIQUE (project_id, ref_name)
    )
    """,
    """
    CREATE INDEX checkpoint_run ON checkpoint(run_id, created_at)
    """,
    """
    CREATE TABLE batch (
        batch_id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL REFERENCES run(run_id),
        start_upstream TEXT NOT NULL,
        end_upstream TEXT NOT NULL,
        selection_reason TEXT NOT NULL CHECK (
            selection_reason IN (
                'target_selected',
                'assignment_decomposition',
                'earlier_endpoint_selected'
            )
        ),
        status TEXT NOT NULL,
        candidate_id TEXT,
        created_at INTEGER NOT NULL
    )
    """,
    """
    CREATE INDEX batch_run ON batch(run_id, created_at)
    """,
    """
    CREATE TABLE draft_state (
        draft_id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL REFERENCES run(run_id),
        batch_id TEXT NOT NULL REFERENCES batch(batch_id),
        kind TEXT NOT NULL CHECK (
            kind IN ('rebase_conflict', 'semantic_repair', 'precommit')
        ),
        base_checkpoint_id TEXT NOT NULL REFERENCES checkpoint(checkpoint_id),
        head_sha TEXT NOT NULL,
        branch TEXT NOT NULL,
        rebase_state TEXT NOT NULL,
        conflict_paths_json TEXT NOT NULL,
        index_state_json TEXT NOT NULL,
        worktree_manifest_artifact_id TEXT NOT NULL
            REFERENCES artifact(artifact_id),
        status TEXT NOT NULL,
        superseded_by TEXT REFERENCES draft_state(draft_id),
        created_at INTEGER NOT NULL
    )
    """,
    """
    CREATE INDEX draft_state_batch ON draft_state(batch_id, created_at)
    """,
    """
    CREATE TABLE candidate (
        candidate_id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL REFERENCES run(run_id),
        batch_id TEXT REFERENCES batch(batch_id),
        upstream_sha TEXT NOT NULL,
        acceptance_kind TEXT NOT NULL CHECK (
            acceptance_kind IN ('initial', 'migration')
        ),
        base_checkpoint_id TEXT REFERENCES checkpoint(checkpoint_id),
        draft_id TEXT REFERENCES draft_state(draft_id),
        head_sha TEXT NOT NULL,
        tree_sha TEXT NOT NULL,
        branch TEXT NOT NULL,
        status TEXT NOT NULL,
        untracked_manifest_json TEXT NOT NULL,
        created_at INTEGER NOT NULL,
        CHECK (
            (acceptance_kind = 'initial'
                AND batch_id IS NULL AND base_checkpoint_id IS NULL)
            OR (acceptance_kind = 'migration'
                AND batch_id IS NOT NULL AND base_checkpoint_id IS NOT NULL)
        )
    )
    """,
    """
    CREATE INDEX candidate_run ON candidate(run_id, created_at)
    """,
)
MIGRATIONS[4] = _V03_GIT_SCHEMA

_V03_PROMOTION_SCHEMA: Final[tuple[str, ...]] = (
    """
    CREATE TABLE checkpoint_promotion (
        promotion_id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL REFERENCES run(run_id),
        candidate_id TEXT NOT NULL REFERENCES candidate(candidate_id),
        checkpoint_id TEXT REFERENCES checkpoint(checkpoint_id),
        state TEXT NOT NULL CHECK (
            state IN (
                'eligible', 'intent', 'ref_created', 'committed', 'accepted',
                'failed', 'ambiguous'
            )
        ),
        eligibility_json TEXT NOT NULL,
        expected_old_ref TEXT,
        new_ref TEXT NOT NULL,
        intent_json TEXT NOT NULL,
        observed_json TEXT,
        created_at INTEGER NOT NULL,
        updated_at INTEGER NOT NULL,
        UNIQUE (candidate_id)
    )
    """,
    """
    CREATE INDEX checkpoint_promotion_run
        ON checkpoint_promotion(run_id, created_at)
    """,
    """
    ALTER TABLE run
        ADD COLUMN start_checkpoint_id TEXT REFERENCES checkpoint(checkpoint_id)
    """,
)
MIGRATIONS[5] = _V03_PROMOTION_SCHEMA
def _dispatch_revision_foreign_keys() -> tuple[str, ...]:
    # Preserve pre-V04 correlations as historical labels. New dispatches must
    # reference an existing assignment and its exact immutable revision.
    table, identity_trigger, reconciled_trigger = (
        next(statement for statement in _S00_SCHEMA if marker in statement)
        for marker in (
            "CREATE TABLE dispatch_attempt (",
            "CREATE TRIGGER dispatch_attempt_identity_immutable",
            "CREATE TRIGGER dispatch_attempt_reconciled_immutable",
        )
    )
    table = table.replace(
        "result_json TEXT", """result_json TEXT,
        legacy_assignment_id TEXT,
        legacy_assignment_version INTEGER,
        FOREIGN KEY (assignment_id) REFERENCES assignment(assignment_id),
        FOREIGN KEY (assignment_id, assignment_version)
            REFERENCES assignment_revision(assignment_id, revision)"""
    )
    return (
        "ALTER TABLE dispatch_attempt RENAME TO legacy_dispatch_attempt",
        "DROP TRIGGER dispatch_attempt_identity_immutable",
        "DROP TRIGGER dispatch_attempt_reconciled_immutable",
        table,
        """
        INSERT INTO dispatch_attempt
        SELECT attempt_id, run_id, NULL, NULL, session_id,
               session_creation_operation_id, role, execution_profile_id, kind,
               request_hash, requested_identity_json, prior_session_state_json,
               admission_identity_json, phase, execution_outcome, prepared_at,
               boundary_crossed_at, observed_at, http_status, result_json,
               assignment_id, assignment_version
        FROM legacy_dispatch_attempt
        """,
        "DROP TABLE legacy_dispatch_attempt",
        identity_trigger.replace(
            "assignment_version,", "assignment_version, legacy_assignment_id, legacy_assignment_version,"
        ),
        reconciled_trigger,
    )


MIGRATIONS[6] = (
    "ALTER TABLE project_path ADD COLUMN integration_branch TEXT",
    "ALTER TABLE contract_version ADD COLUMN content_artifact_id TEXT REFERENCES artifact(artifact_id)",
    """
    CREATE TABLE keeper (
        keeper_id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES project(project_id),
        contract_id TEXT NOT NULL REFERENCES contract_version(contract_id),
        semantic_id TEXT NOT NULL,
        polarity TEXT NOT NULL CHECK (polarity IN ('positive','negative')),
        description TEXT NOT NULL,
        path TEXT NOT NULL,
        UNIQUE (contract_id, semantic_id)
    )
    """,
    """
    CREATE TABLE evidence (
        evidence_id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES project(project_id),
        run_id TEXT NOT NULL REFERENCES run(run_id),
        draft_state_id TEXT REFERENCES draft_state(draft_id),
        kind TEXT NOT NULL,
        artifact_id TEXT NOT NULL REFERENCES artifact(artifact_id),
        created_at INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE assignment (
        assignment_id TEXT PRIMARY KEY,
        run_id TEXT NOT NULL REFERENCES run(run_id),
        batch_id TEXT NOT NULL REFERENCES batch(batch_id),
        kind TEXT NOT NULL,
        created_at INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE assignment_revision (
        assignment_id TEXT NOT NULL REFERENCES assignment(assignment_id),
        revision INTEGER NOT NULL CHECK (revision > 0),
        draft_state_id TEXT REFERENCES draft_state(draft_id),
        candidate_id TEXT REFERENCES candidate(candidate_id),
        evidence_id TEXT NOT NULL REFERENCES evidence(evidence_id),
        prompt_artifact_id TEXT NOT NULL REFERENCES artifact(artifact_id),
        scope_json TEXT NOT NULL,
        created_at INTEGER NOT NULL,
        CHECK ((draft_state_id IS NULL) != (candidate_id IS NULL)),
        PRIMARY KEY (assignment_id, revision)
    )
    """,
    """
    CREATE TRIGGER assignment_revision_immutable
    BEFORE UPDATE ON assignment_revision
    BEGIN SELECT RAISE(ABORT, 'assignment revision is immutable'); END
    """,
    *_dispatch_revision_foreign_keys(),
    """
    CREATE TRIGGER dispatch_assignment_revision_insert
    BEFORE INSERT ON dispatch_attempt
    WHEN (NEW.assignment_id IS NOT NULL OR NEW.assignment_version IS NOT NULL)
    AND NOT EXISTS (
        SELECT 1 FROM assignment_revision r JOIN assignment a USING (assignment_id)
        WHERE r.assignment_id = NEW.assignment_id
          AND r.revision = NEW.assignment_version AND a.run_id = NEW.run_id
    )
    BEGIN SELECT RAISE(ABORT, 'dispatch assignment revision is out of scope'); END
    """,
    """
    CREATE TABLE validation_definition (
        validation_definition_id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES project(project_id),
        contract_id TEXT NOT NULL REFERENCES contract_version(contract_id),
        upstream_sha TEXT NOT NULL,
        argv_json TEXT NOT NULL,
        cwd TEXT NOT NULL,
        timeout_seconds REAL NOT NULL CHECK (timeout_seconds > 0),
        expected_exit INTEGER NOT NULL,
        assertion_selector TEXT NOT NULL,
        inputs_json TEXT NOT NULL,
        keeper_paths_json TEXT NOT NULL,
        supersedes_validation_definition_id TEXT REFERENCES validation_definition(
            validation_definition_id
        ),
        approval_artifact_id TEXT REFERENCES artifact(artifact_id)
    )
    """,
    """
    CREATE TABLE keeper_validation (
        keeper_id TEXT NOT NULL REFERENCES keeper(keeper_id),
        validation_definition_id TEXT NOT NULL
            REFERENCES validation_definition(validation_definition_id),
        PRIMARY KEY (keeper_id, validation_definition_id)
    )
    """,
    """
    CREATE TABLE validation_run (
        validation_id TEXT PRIMARY KEY,
        validation_definition_id TEXT NOT NULL
            REFERENCES validation_definition(validation_definition_id),
        candidate_id TEXT NOT NULL REFERENCES candidate(candidate_id),
        tree_sha TEXT NOT NULL,
        stdout_artifact_id TEXT NOT NULL REFERENCES artifact(artifact_id),
        stderr_artifact_id TEXT NOT NULL REFERENCES artifact(artifact_id),
        exit_code INTEGER,
        policy_artifact_id TEXT NOT NULL REFERENCES artifact(artifact_id),
        env_fingerprint TEXT NOT NULL,
        result TEXT NOT NULL CHECK (result IN ('pass','fail','hold')),
        started_at INTEGER NOT NULL,
        ended_at INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE review (
        review_id TEXT PRIMARY KEY,
        candidate_id TEXT NOT NULL REFERENCES candidate(candidate_id),
        validation_id TEXT NOT NULL REFERENCES validation_run(validation_id),
        attempt_id TEXT NOT NULL UNIQUE REFERENCES dispatch_attempt(attempt_id),
        review_session_id TEXT NOT NULL UNIQUE REFERENCES agent_session(session_id),
        terminal_artifact_id TEXT NOT NULL REFERENCES artifact(artifact_id),
        verdict TEXT NOT NULL CHECK (
            verdict IN ('pass','findings','security_failure','inconclusive')
        ),
        tree_sha TEXT NOT NULL,
        result_json TEXT NOT NULL,
        created_at INTEGER NOT NULL
    )
    """,
    """
    CREATE TABLE finding (
        finding_id TEXT PRIMARY KEY,
        review_id TEXT NOT NULL REFERENCES review(review_id),
        obligation TEXT NOT NULL,
        location TEXT NOT NULL,
        evidence_json TEXT NOT NULL,
        impact TEXT NOT NULL,
        closure_criterion TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open',
        closure_review_id TEXT REFERENCES review(review_id)
    )
    """,
    """
    CREATE TABLE hold (
        hold_id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES project(project_id),
        run_id TEXT NOT NULL REFERENCES run(run_id),
        scope TEXT NOT NULL,
        reason TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open',
        created_at INTEGER NOT NULL
    )
    """,
)

_S00_TABLES: Final[frozenset[str]] = frozenset(
    {
        "schema_meta",
        "artifact",
        "project",
        "config_snapshot",
        "run",
        "operation",
        "dispatch_attempt",
        "lock_lease",
        "runtime_installation",
        "execution_profile",
        "agent_session",
    }
)
REQUIRED_TABLES_BY_VERSION: Final[dict[int, frozenset[str]]] = {
    1: _S00_TABLES,
    2: _S00_TABLES
    | {
        "runtime_process_observation",
        "trust_observation",
        "command_manifest",
    },
    3: _S00_TABLES
    | {
        "runtime_process_observation",
        "trust_observation",
        "command_manifest",
        "repository_identity",
        "project_path",
    },
    4: _S00_TABLES
    | {
        "runtime_process_observation",
        "trust_observation",
        "command_manifest",
        "repository_identity",
        "project_path",
        "contract_version",
        "checkpoint",
        "batch",
        "draft_state",
        "candidate",
    },
    5: _S00_TABLES
    | {
        "runtime_process_observation",
        "trust_observation",
        "command_manifest",
        "repository_identity",
        "project_path",
        "contract_version",
        "checkpoint",
        "batch",
        "draft_state",
        "candidate",
        "checkpoint_promotion",
    },
}
REQUIRED_TABLES_BY_VERSION[6] = REQUIRED_TABLES_BY_VERSION[5] | {
    "keeper", "evidence", "assignment", "assignment_revision",
    "validation_definition", "keeper_validation", "validation_run",
    "review", "finding", "hold",
}
REQUIRED_TABLES: Final[frozenset[str]] = REQUIRED_TABLES_BY_VERSION[SCHEMA_VERSION]


class Database:
    """Owns one SQLite database file; connections are short-lived."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path).expanduser()

    @property
    def is_memory(self) -> bool:
        return str(self.path) == ":memory:"

    def _connect(self, *, read_only: bool) -> sqlite3.Connection:
        if read_only:
            if not self.path.exists():
                raise FileNotFoundError(self.path)
            uri = f"{self.path.resolve().as_uri()}?mode=ro"
            connection = sqlite3.connect(
                uri,
                uri=True,
                isolation_level=None,
                timeout=BUSY_TIMEOUT_MS / 1000,
            )
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
            connection.execute("PRAGMA query_only = ON")
            return connection

        if not self.is_memory:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(
            str(self.path),
            isolation_level=None,
            timeout=BUSY_TIMEOUT_MS / 1000,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
        if not self.is_memory:
            mode = connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]
            if str(mode).lower() != "wal":
                connection.close()
                raise FatalStateError(
                    f"SQLite WAL mode could not be enabled for {self.path}",
                    code="STATE_WAL_UNAVAILABLE",
                    stage="state",
                )
        return connection

    def connect(self, *, read_only: bool = True) -> sqlite3.Connection:
        if read_only:
            return self._connect(read_only=True)
        self._require_current_write_schema()
        raise InvalidInputError(
            "public writable connections are not exposed",
            code="STATE_WRITABLE_CONNECTION_UNSUPPORTED",
            stage="state",
            next_action="use Database.transaction() for ordinary writes",
        )

    def _require_current_write_schema(self) -> None:
        if self.is_memory:
            raise FatalStateError(
                "in-memory databases are not supported as durable state",
                code="STATE_NOT_INITIALIZED",
                stage="state",
            )
        if not self.path.exists():
            raise FatalStateError(
                f"state database is not initialized: {self.path}",
                code="STATE_NOT_INITIALIZED",
                stage="state",
            )
        probe = self._connect(read_only=True)
        try:
            version = self._read_version(probe)
        finally:
            probe.close()
        self._require_supported_write_version(version)

    def _require_current_write_schema_on(
        self, connection: sqlite3.Connection
    ) -> int:
        version = self._read_version(connection)
        self._require_supported_write_version(version)
        return version

    @staticmethod
    def _require_supported_write_version(version: int) -> None:
        if version > SCHEMA_VERSION:
            raise SchemaNewerError(
                f"state schema version {version} is newer than controller "
                f"version {SCHEMA_VERSION}",
                code="SCHEMA_NEWER_THAN_CONTROLLER",
            )
        if version < SCHEMA_VERSION:
            raise FatalStateError(
                f"state schema version {version} is not the supported version "
                f"{SCHEMA_VERSION}",
                code="STATE_NOT_INITIALIZED" if version == 0 else "STATE_SCHEMA_INCOMPLETE",
                stage="state",
            )

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        self._require_current_write_schema()
        connection = self._connect(read_only=False)
        try:
            connection.execute("BEGIN IMMEDIATE")
            self._require_current_write_schema_on(connection)
            yield connection
            connection.execute("COMMIT")
        except BaseException:
            if connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        finally:
            connection.close()

    @contextmanager
    def read_connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect(read_only=True)
        try:
            yield connection
        finally:
            connection.close()

    @staticmethod
    def _table_names(connection: sqlite3.Connection) -> set[str]:
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
        return {
            str(row[0])
            for row in rows
            if not str(row[0]).startswith("sqlite_")
        }

    @classmethod
    def _read_version(cls, connection: sqlite3.Connection) -> int:
        tables = cls._table_names(connection)
        if "schema_meta" not in tables:
            if tables:
                raise UnknownSchemaError(
                    "state database contains tables but no schema_meta authority",
                    code="STATE_UNKNOWN_SCHEMA",
                )
            return 0
        row = connection.execute(
            "SELECT MAX(version) FROM schema_meta"
        ).fetchone()
        version = row[0] if row is not None else None
        if version is None:
            if tables - {"schema_meta"}:
                raise UnknownSchemaError(
                    "schema_meta is empty while domain tables exist",
                    code="STATE_UNKNOWN_SCHEMA",
                )
            return 0
        if not isinstance(version, int) or version < 1:
            raise UnknownSchemaError(
                f"invalid schema version: {version!r}",
                code="STATE_UNKNOWN_SCHEMA",
            )
        return version

    def initialize(self) -> int:
        """Create or migrate the database, refusing newer or unknown schemas."""

        target = SCHEMA_VERSION
        if self.path.exists() or self.is_memory:
            try:
                probe = self._connect(read_only=True)
            except sqlite3.Error as exc:
                raise FatalStateError(
                    f"state database could not be opened for inspection: {self.path}",
                    code="STATE_OPEN_FAILED",
                    stage="state",
                ) from exc
            try:
                current = self._read_version(probe)
            finally:
                probe.close()
            if current > target:
                raise SchemaNewerError(
                    f"state schema version {current} is newer than controller "
                    f"version {target}",
                    code="SCHEMA_NEWER_THAN_CONTROLLER",
                    next_action="use a controller that supports the newer schema",
                )
            if current == target:
                self.verify()
                return current
        else:
            current = 0

        self._migrate(current, target)
        self.verify()
        return target

    def _migrate(self, current: int, target: int) -> None:
        if target < current:
            raise MigrationError(target, "forward-only migrations cannot downgrade")

        connection: sqlite3.Connection | None = None
        committed = False
        failing_version = current + 1
        try:
            connection = self._connect(read_only=False)
            if current > 0:
                self._backup(connection, current)
            connection.execute("BEGIN IMMEDIATE")
            for version in range(current + 1, target + 1):
                failing_version = version
                statements = MIGRATIONS.get(version)
                if statements is None:
                    raise MigrationError(
                        version, f"no migration is registered for version {version}"
                    )
                for statement in statements:
                    connection.execute(statement)
                connection.execute(
                    "INSERT INTO schema_meta(version, applied_at) VALUES (?, ?)",
                    (version, now_ms()),
                )
                self._verify_migration_target(connection, version)
            connection.execute("COMMIT")
            committed = True
        except MigrationError:
            if connection is not None and connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        except RecoverableError:
            if connection is not None and connection.in_transaction:
                connection.execute("ROLLBACK")
            raise
        except BaseException as exc:
            if connection is not None and connection.in_transaction:
                connection.execute("ROLLBACK")
            if committed:
                raise IntegrityFailure(
                    f"schema migration to version {target} committed but "
                    f"post-commit verification failed: {exc}",
                    code="STATE_POST_COMMIT_UNCERTAIN",
                    stage="state",
                    next_action="inspect the durable state before retrying",
                ) from exc
            raise MigrationError(failing_version, str(exc)) from exc
        finally:
            if connection is not None:
                connection.close()

        if committed and not self.is_memory:
            try:
                descriptor = os.open(self.path, os.O_RDWR)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
            except OSError as exc:
                raise IntegrityFailure(
                    f"schema migration committed at version {target} but durable "
                    f"synchronization failed: {exc}",
                    code="STATE_POST_COMMIT_UNCERTAIN",
                    stage="state",
                    next_action="verify the committed state before relying on it",
                ) from exc

    @staticmethod
    def required_tables_for(version: int) -> frozenset[str]:
        try:
            return REQUIRED_TABLES_BY_VERSION[version]
        except KeyError as exc:
            raise FatalStateError(
                f"no required physical schema is registered for version {version}",
                code="STATE_SCHEMA_INCOMPLETE",
                stage="state",
            ) from exc

    def _verify_migration_target(
        self, connection: sqlite3.Connection, target: int
    ) -> None:
        version = self._read_version(connection)
        if version != target:
            raise IntegrityFailure(
                f"migration target {target} does not match schema authority {version}",
                code="STATE_SCHEMA_INCOMPLETE",
                stage="state",
            )
        tables = self._table_names(connection)
        missing_tables = sorted(self.required_tables_for(target) - tables)
        if missing_tables:
            raise IntegrityFailure(
                "migration is missing required tables: "
                + ", ".join(missing_tables),
                code="STATE_SCHEMA_INCOMPLETE",
                stage="state",
            )
        missing_parents = sorted(
            {
                (child, column, parent)
                for child, column, parent in self.schema_foreign_key_parents(
                    connection
                )
                if parent not in tables
            }
        )
        if missing_parents:
            raise IntegrityFailure(
                "migration contains foreign keys to absent parent tables: "
                + ", ".join(
                    f"{child}.{column}->{parent}"
                    for child, column, parent in missing_parents
                ),
                code="STATE_FOREIGN_KEY_PARENT_MISSING",
                stage="state",
            )
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        if str(integrity).lower() != "ok":
            raise IntegrityFailure(
                f"SQLite integrity check failed before commit: {integrity}",
                code="STATE_INTEGRITY_FAILED",
                stage="state",
            )
        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise IntegrityFailure(
                f"SQLite foreign-key check found {len(violations)} violation(s) "
                "before commit",
                code="STATE_FOREIGN_KEY_VIOLATION",
                stage="state",
            )

    def _backup(self, connection: sqlite3.Connection, current: int) -> Path:
        backup_path = self.path.with_name(
            f"{self.path.name}.backup-v{current}-{now_ms()}"
        )
        try:
            backup = sqlite3.connect(str(backup_path))
            try:
                connection.backup(backup)
                backup.commit()
            finally:
                backup.close()
            if not self.is_memory:
                descriptor = os.open(backup_path, os.O_RDWR)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
            return backup_path
        except BaseException as exc:
            raise RecoverableError(
                f"pre-migration backup failed for {self.path}",
                code="STATE_MIGRATION_BACKUP_FAILED",
                stage="state",
                next_action="verify state storage permissions and free space",
            ) from exc

    def verify(self) -> int:
        with self.read_connection() as connection:
            version = self._read_version(connection)
            if version > SCHEMA_VERSION:
                raise SchemaNewerError(
                    f"state schema version {version} is newer than controller "
                    f"version {SCHEMA_VERSION}",
                    code="SCHEMA_NEWER_THAN_CONTROLLER",
                )
            if version < SCHEMA_VERSION:
                raise IntegrityFailure(
                    f"state schema version {version} is not the supported version "
                    f"{SCHEMA_VERSION}",
                    code="STATE_SCHEMA_INCOMPLETE",
                    stage="state",
                )
            tables = self._table_names(connection)
            missing_tables = sorted(self.required_tables_for(version) - tables)
            if missing_tables:
                raise IntegrityFailure(
                    "state schema is missing required tables: "
                    + ", ".join(missing_tables),
                    code="STATE_SCHEMA_INCOMPLETE",
                    stage="state",
                )
            missing_parents = sorted(
                {
                    (child, column, parent)
                    for child, column, parent in self.schema_foreign_key_parents(
                        connection
                    )
                    if parent not in tables
                }
            )
            if missing_parents:
                raise IntegrityFailure(
                    "state schema contains foreign keys to absent parent tables: "
                    + ", ".join(
                        f"{child}.{column}->{parent}"
                        for child, column, parent in missing_parents
                    ),
                    code="STATE_FOREIGN_KEY_PARENT_MISSING",
                    stage="state",
                )
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            if str(integrity).lower() != "ok":
                raise IntegrityFailure(
                    f"SQLite integrity check failed: {integrity}",
                    code="STATE_INTEGRITY_FAILED",
                    stage="state",
                )
            violations = connection.execute("PRAGMA foreign_key_check").fetchall()
            if violations:
                raise IntegrityFailure(
                    f"SQLite foreign-key check found {len(violations)} violation(s)",
                    code="STATE_FOREIGN_KEY_VIOLATION",
                    stage="state",
                )
            if not self.is_memory:
                mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
                if str(mode).lower() != "wal":
                    raise IntegrityFailure(
                        f"state database is not in WAL mode: {mode}",
                        code="STATE_WAL_REQUIRED",
                        stage="state",
                    )
            return version

    @staticmethod
    def schema_foreign_key_parents(
        connection: sqlite3.Connection,
    ) -> list[tuple[str, str, str]]:
        """Return (child table, column, parent table) foreign-key references."""

        tables = sorted(
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        )
        references: list[tuple[str, str, str]] = []
        for table in tables:
            for row in connection.execute(
                f'PRAGMA foreign_key_list("{table}")'
            ).fetchall():
                references.append((table, str(row[3]), str(row[2])))
        return references

    def observe(self) -> dict[str, object]:
        """Read-only schema observation for doctor; never creates or migrates."""

        with self.read_connection() as connection:
            version = self._read_version(connection)
            if version > SCHEMA_VERSION:
                raise SchemaNewerError(
                    f"state schema version {version} is newer than controller "
                    f"version {SCHEMA_VERSION}",
                    code="SCHEMA_NEWER_THAN_CONTROLLER",
                )
            tables = sorted(self._table_names(connection))
            references = self.schema_foreign_key_parents(connection)
            missing_parents = sorted(
                {
                    (child, column, parent)
                    for child, column, parent in references
                    if parent not in tables
                }
            )
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
            foreign_keys = connection.execute("PRAGMA foreign_keys").fetchone()[0]
            return {
                "path": str(self.path),
                "version": version,
                "tables": tables,
                "journal_mode": str(journal_mode).lower(),
                "foreign_keys": bool(foreign_keys),
                "integrity": str(integrity).lower(),
                "missing_foreign_key_parents": missing_parents,
            }
