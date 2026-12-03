"""Protected ordinary-prompt sessions, dispatch attempts, and recovery.

The controller owns session creation, pre-dispatch ordering, current-turn
attribution, and restart reconciliation. HTTP admission is never treated as
completion, and an attempt that may have crossed the request boundary is never
blindly replayed.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Mapping

from ..config import GlobalConfig, RuntimeProfile, canonical_json, effective_run_settings
from ..errors import (
    BlockedError,
    IntegrityFailure,
    InvalidInputError,
    RecoverableError,
    SecurityFailure,
)
from ..ids import content_sha256, new_id, validate_opaque_identity
from ..state.db import now_ms
from ..state.persistence import Persistence
from ..projects import require_checkout_authority
from ..state.journal import OperationJournal, OperationRecord
from ..state.repositories import (
    AgentSessionRecord,
    DispatchAttemptRecord,
    Repositories,
    RuntimeInstallationRecord,
)
from .authorization import (
    AuthorizedPrompt,
    authorize_ordinary_prompt,
    authorize_session_creation,
)
from .config_isolation import (
    TrustedProjection,
    inventory_config_sources,
    verify_projection_unchanged,
)
from .http import RuntimeHTTPClient, RuntimeHTTPError, RuntimeProtocolError
from .launch import IsolatedEnvironment, RuntimeProcess, observe_process
from .readiness import ReadinessResult

MESSAGE_PREFIX: Final[str] = "msg_"
SESSION_PREFIX: Final[str] = "ses_"


@dataclass(frozen=True)
class DispatchLimits:
    # Wall time, controller prompt-dispatch count, and retry count are enforced.
    # max_cost_usd is optional; an explicitly requested hard cost limit blocks
    # because V02 cannot enforce it.
    max_wall_seconds: float
    max_model_calls: int
    max_retries: int
    max_cost_usd: float | None

    @classmethod
    def from_settings(cls, settings: Mapping[str, Any]) -> "DispatchLimits":
        limits = settings.get("limits")
        if not isinstance(limits, Mapping):
            raise SecurityFailure(
                "effective operator limits are missing",
                code="AUTH_LIMITS_REQUIRED",
                stage="dispatch",
            )
        cost = limits.get("max_cost_usd")
        return cls(
            max_wall_seconds=float(limits["max_wall_seconds"]),
            max_model_calls=int(limits["max_model_calls"]),
            max_retries=int(limits["max_retries"]),
            max_cost_usd=None if cost is None else float(cost),
        )


@dataclass(frozen=True)
class PromptOutcome:
    attempt_id: str
    session_id: str
    role: str
    prompt_message_id: str
    terminal_observation_id: str
    execution_outcome: str
    actual_provider: str | None
    actual_model: str | None
    actual_variant: str | None
    actual_agent: str | None
    assistant_message_ids: tuple[str, ...]
    prompt_artifact_id: str | None
    terminal_artifact_id: str | None

    def summary(self) -> dict[str, Any]:
        return {
            "attempt_id": self.attempt_id,
            "session_id": self.session_id,
            "role": self.role,
            "prompt_message_id": self.prompt_message_id,
            "terminal_observation_id": self.terminal_observation_id,
            "execution_outcome": self.execution_outcome,
            "actual_identity": {
                "provider": self.actual_provider,
                "model": self.actual_model,
                "variant": self.actual_variant,
                "agent": self.actual_agent,
            },
            "assistant_message_ids": list(self.assistant_message_ids),
            "prompt_artifact_id": self.prompt_artifact_id,
            "terminal_artifact_id": self.terminal_artifact_id,
        }


def new_session_id() -> str:
    return SESSION_PREFIX + uuid.uuid4().hex


def new_message_id() -> str:
    return MESSAGE_PREFIX + uuid.uuid4().hex


class ProtectedPromptExecutor:
    """One controller-owned run profile and runtime connection."""

    def __init__(
        self,
        *,
        repositories: Repositories,
        journal: OperationJournal,
        client: RuntimeHTTPClient,
        registration: RuntimeInstallationRecord,
        profile: RuntimeProfile,
        execution_profile_id: str,
        run_id: str,
        global_config: GlobalConfig,
        effective_settings: Mapping[str, Any],
        run_payload: Mapping[str, Any],
        project_payload: Mapping[str, Any],
        projection: TrustedProjection,
        environment: IsolatedEnvironment,
        process: RuntimeProcess,
        readiness: ReadinessResult,
        scope: str | None = None,
        persistence: Persistence | None = None,
        branch: str | None = None,
        expected_process_executable: str | None = None,
        secret_values: tuple[str, ...] = (),
    ) -> None:
        if not isinstance(global_config, GlobalConfig):
            raise SecurityFailure(
                "protected execution requires the trusted global configuration",
                code="AUTH_CONFIG_REQUIRED",
                stage="authorization",
            )
        if not isinstance(projection, TrustedProjection) or not isinstance(
            environment, IsolatedEnvironment
        ):
            raise SecurityFailure(
                "protected execution requires the trusted projection and environment",
                code="AUTH_PROJECTION_REQUIRED",
                stage="configuration",
            )
        if not isinstance(process, RuntimeProcess) or not isinstance(
            readiness, ReadinessResult
        ):
            raise SecurityFailure(
                "protected execution requires the owned process and readiness evidence",
                code="AUTH_RUNTIME_AUTHORITY",
                stage="authorization",
            )
        startup = Path(environment.directories["work"]).resolve()
        location = Path(scope).expanduser().resolve() if scope is not None else startup
        self.checkout = location != startup
        self.persistence = persistence
        self.branch = branch
        if self.checkout and (
            persistence is None or persistence.repositories is not repositories
            or persistence.journal is not journal or not branch
        ):
            raise SecurityFailure(
                "checkout sessions require durable project and branch authority",
                code="AUTH_SCOPE_UNTRUSTED",
                stage="authorization",
            )
        self.config_roots = (location, *location.parents) if self.checkout else (location,)
        self.repositories = repositories
        self.journal = journal
        self.client = client
        self.registration = registration
        self.profile = profile
        self.execution_profile_id = execution_profile_id
        self.run_id = run_id
        self.global_config = global_config
        self.effective_settings = dict(effective_settings)
        self.run_payload = dict(run_payload)
        self.project_payload = dict(project_payload)
        self.scope = str(location)
        self.projection = projection
        self.environment = environment
        self.process = process
        self.readiness = readiness
        self.expected_process_executable = expected_process_executable
        self.secret_values = tuple(secret for secret in secret_values if secret)
        self.limits = DispatchLimits.from_settings(effective_settings)
        if self.limits.max_cost_usd is not None:
            raise BlockedError(
                "an explicit hard cost limit cannot be enforced in V0",
                code="LIMIT_COST_UNENFORCEABLE",
                stage="dispatch",
                next_action="omit max_cost_usd or provide a runtime with enforceable cost accounting",
            )
        self.inventory = inventory_config_sources(
            environment,
            projection=projection,
            candidate_roots=self.config_roots,
        )
        verify_projection_unchanged(environment, projection=projection)
        self._verify_execution_authority()

    def _verify_execution_authority(self) -> None:
        run = self.repositories.get_run(self.run_id)
        self.run = run
        if run.ended_at is not None:
            raise SecurityFailure(
                "protected execution run is already terminal",
                code="AUTH_RUN_TERMINAL",
                stage="authorization",
            )
        execution_profile = self.repositories.get_execution_profile(
            self.execution_profile_id
        )
        if (
            execution_profile.runtime_id != self.registration.runtime_id
            or execution_profile.provider != self.profile.provider_id
            or execution_profile.model != self.profile.registration_model_id
            or execution_profile.variant != self.profile.selected_variant
            or execution_profile.agent != self.profile.role_agents["implementation"]
            or execution_profile.focus != self.profile.focus
            or execution_profile.status != "active"
        ):
            raise SecurityFailure(
                "durable execution profile does not match the selected protected profile",
                code="AUTH_PROFILE_MISMATCH",
                stage="authorization",
            )
        document = self.repositories.get_snapshot_document(run.config_id)
        settings = document.get("settings") or {}
        overrides = document.get("overrides") or {}
        if self.checkout:
            parents = document["parents"]
            global_settings = self.repositories.get_snapshot_document(
                parents["global_config_id"]
            )["settings"]
            project_settings = self.repositories.get_snapshot_document(
                parents["project_config_id"]
            )["settings"]
            durable_settings = effective_run_settings(
                self.global_config, project_payload=project_settings, run_payload=overrides,
            )
            if (
                global_settings != self.global_config.authoritative_payload()
                or project_settings != self.project_payload or overrides != self.run_payload
                or durable_settings != self.effective_settings
            ):
                raise SecurityFailure(
                    "checkout execution settings differ from immutable run authority",
                    code="AUTH_RUN_SETTINGS_MISMATCH",
                    stage="authorization",
                )
        selected = settings.get("profile") or self.global_config.security.protected_profile
        if selected != self.profile.name:
            raise SecurityFailure(
                "durable run configuration does not select the protected profile",
                code="AUTH_RUN_PROFILE_MISMATCH",
                stage="authorization",
            )
        if overrides.get("profile") not in (None, self.profile.name):
            raise SecurityFailure(
                "durable run profile override does not match the protected profile",
                code="AUTH_RUN_PROFILE_MISMATCH",
                stage="authorization",
            )
        durable = self.repositories.get_runtime_installation(
            self.registration.runtime_id
        )
        if (
            durable.status != "approved"
            or durable.realpath != self.registration.realpath
            or durable.sha256 != self.registration.sha256
            or durable.version != self.registration.version
            or durable.dependency_closure_hash
            != self.registration.dependency_closure_hash
            or durable.owner_uid != self.registration.owner_uid
        ):
            raise SecurityFailure(
                "durable runtime registration does not match the protected authority",
                code="AUTH_RUNTIME_REGISTRATION",
                stage="authorization",
            )
        expected_executable = self.expected_process_executable or durable.realpath
        if (
            self.client.port != self.process.port
            or self.client.host != "127.0.0.1"
            or self.process.observation.executable_realpath != expected_executable
            or self.process.observation.owner_uid != durable.owner_uid
            or self.process.observation.bound_address
            != f"127.0.0.1:{self.process.port}"
        ):
            raise SecurityFailure(
                "runtime client or process endpoint is not the approved owned runtime",
                code="AUTH_ENDPOINT_MISMATCH",
                stage="authorization",
            )
        identity = self.readiness.installation_identity
        if (
            identity.get("runtime_id") != durable.runtime_id
            or identity.get("sha256") != durable.sha256
            or identity.get("dependency_closure_hash")
            != durable.dependency_closure_hash
            or identity.get("version") != durable.version
            or self.readiness.info.pid != self.process.pid
            or self.readiness.info.version != durable.version
            or self.readiness.info.tls_ca_mode != "bundled"
            or self.readiness.process_observation.process_start
            != self.process.observation.process_start
        ):
            raise SecurityFailure(
                "runtime readiness evidence does not match the approved owned process",
                code="AUTH_READINESS_MISMATCH",
                stage="authorization",
            )

    def _verify_live_boundary(self) -> None:
        self._verify_execution_authority()
        current = observe_process(self.process.pid, port=self.process.port)
        if not self.process.alive() or current != self.process.observation:
            raise SecurityFailure(
                "live runtime no longer matches the controller-owned process",
                code="AUTH_RUNTIME_CUSTODY",
                stage="authorization",
            )
        inventory = inventory_config_sources(
            self.environment,
            projection=self.projection,
            candidate_roots=self.config_roots,
        )
        if self.checkout and any(
            source.state != "absent" for source in inventory.candidate_sources
        ):
            raise BlockedError(
                "checkout or ancestor contains configuration sources that require verified isolation",
                code="HOLD_CHECKOUT_CONFIG_ISOLATION",
                stage="authorization",
            )
        verify_projection_unchanged(self.environment, projection=self.projection)

    def _checkout_target(self, role, target_id, assignment_id=None, assignment_version=None):
        if not self.checkout:
            return None
        run, registration, _lease = require_checkout_authority(
            self.persistence, self.run_id, self.scope, self.branch
        )
        observation = registration.observation
        if role == "review" and target_id:
            candidate = self.repositories.get_candidate(target_id)
            if (
                candidate.run_id == run.run_id and candidate.status == "committed"
                and candidate.branch == observation.branch == self.branch
                and (candidate.head_sha, candidate.tree_sha) == (observation.head, observation.tree)
                and observation.clean and observation.in_progress is None
            ):
                return ()
        if role == "implementation" and target_id:
            if target_id.startswith("draft_"):
                draft = self.repositories.get_draft_state(target_id)
                if (
                    draft.run_id == run.run_id and draft.status == "captured"
                    and draft.branch == self.branch and draft.head_sha == observation.head
                    and draft.rebase_state == observation.in_progress
                ):
                    return self._safe_edit_paths(draft.conflict_paths)
            if target_id.startswith("cand_"):
                candidate = self.repositories.get_candidate(target_id)
                revision = self._assignment_revision(assignment_id, assignment_version)
                if (
                    revision and revision["candidate_id"] == target_id
                    and candidate.run_id == run.run_id and candidate.status == "committed"
                    and candidate.branch == observation.branch == self.branch
                    and (candidate.head_sha, candidate.tree_sha) == (observation.head, observation.tree)
                    and observation.clean and observation.in_progress is None
                ):
                    return self._safe_edit_paths(tuple(json.loads(revision["scope_json"])))
        raise SecurityFailure(
            "session target is outside current checkout authority",
            code="AUTH_CHECKOUT_TARGET",
            stage="authorization",
        )

    def _safe_edit_paths(self, paths):
        if paths and all(
            not Path(path).is_absolute()
            and not set(Path(path).parts) & {"..", ".git"}
            and not set(path) & set("*?[]{}")
            and not (Path(self.scope) / path).is_symlink()
            and (Path(self.scope) / path).resolve() == Path(self.scope) / path
            for path in paths
        ):
            return paths
        raise SecurityFailure(
            "assignment edit paths cannot be represented as exact file permissions",
            code="AUTH_CHECKOUT_PATHS",
            stage="authorization",
        )

    def _assignment_revision(self, assignment_id, assignment_version):
        with self.persistence.read_connection() as connection:
            return connection.execute(
                "SELECT r.* FROM assignment_revision r JOIN assignment a "
                "USING (assignment_id) WHERE a.run_id = ? AND r.assignment_id = ? "
                "AND r.revision = ?",
                (self.run_id, assignment_id, assignment_version),
            ).fetchone()

    # Authorization -------------------------------------------------------

    def _authorize_prompt(self, role: str, prompt: str, edit_paths=None) -> AuthorizedPrompt:
        return authorize_ordinary_prompt(
            global_config=self.global_config,
            effective_settings=self.effective_settings,
            role=role,
            scope=self.scope,
            prompt=prompt,
            run_payload=self.run_payload,
            project_payload=self.project_payload,
            agent=self.profile.role_agents[role],
            model=self.profile.model,
            variant=self.profile.selected_variant,
            edit_paths=edit_paths,
            forbidden_secrets=self.secret_values,
        )

    def _authorize_session(self, role: str, edit_paths=None) -> tuple[str, tuple[dict[str, str], ...]]:
        _, agent, permissions = authorize_session_creation(
            global_config=self.global_config,
            effective_settings=self.effective_settings,
            role=role,
            scope=self.scope,
            run_payload=self.run_payload,
            project_payload=self.project_payload,
            agent=self.profile.role_agents[role],
            model=self.profile.model,
            variant=self.profile.selected_variant,
            edit_paths=edit_paths,
        )
        return agent, permissions

    def _model_ref(self, agent: str) -> dict[str, Any]:
        return {
            "providerID": self.profile.provider_id,
            "id": self.profile.registration_model_id,
            "variant": self.profile.selected_variant,
        }

    def _requested_identity(self, role: str, session_id: str) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "execution_profile_id": self.execution_profile_id,
            "runtime_id": self.registration.runtime_id,
            "session_id": session_id,
            "role": role,
            "provider": self.profile.provider_id,
            "model": self.profile.registration_model_id,
            "variant": self.profile.selected_variant,
            "agent": self.profile.role_agents[role],
        }

    # Session creation ----------------------------------------------------

    def create_session(
        self,
        role: str,
        *,
        location: Path | str,
        target_id: str | None = None,
        assignment_id: str | None = None,
        assignment_version: int | None = None,
        requested_session_id: str | None = None,
        session_creation_operation_id: str | None = None,
    ) -> AgentSessionRecord:
        if str(Path(location).expanduser().resolve()) != self.scope:
            raise SecurityFailure(
                "session location differs from the authorized scope",
                code="AUTH_SESSION_LOCATION_MISMATCH",
                stage="authorization",
            )
        edit_paths = self._checkout_target(role, target_id, assignment_id, assignment_version)
        agent, permissions = self._authorize_session(role, edit_paths)
        self._verify_live_boundary()
        requested = (
            new_session_id()
            if requested_session_id is None
            else validate_opaque_identity(
                requested_session_id, label="requested session identity"
            )
        )
        if session_creation_operation_id is not None:
            existing = self.journal.get(session_creation_operation_id)
            if existing.state == "completed":
                return self.repositories.get_agent_session(requested)
        self._reconcile_unresolved_session_creations()
        completed = self._completed_creation_for(requested)
        if completed is not None:
            return self.repositories.get_agent_session(requested)
        intent = {
            "run_id": self.run_id,
            "session_id": requested,
            "execution_profile_id": self.execution_profile_id,
            "runtime_id": self.registration.runtime_id,
            "role": role,
            "agent": agent,
            "provider": self.profile.provider_id,
            "model": self.profile.registration_model_id,
            "variant": self.profile.selected_variant,
            "permissions": list(permissions),
            "location": self.scope,
            "target_id": target_id,
            "assignment_id": assignment_id,
            "assignment_version": assignment_version,
        }
        operation = self.journal.intend(
            self.run_id,
            "session_create",
            requested,
            "session_create",
            intent=intent,
            preconditions={
                "profile": self.profile.name,
                "role": role,
                "runtime_id": self.registration.runtime_id,
            },
            expected_old={"session": None},
            expected_new={"session_id": requested},
        )
        self.journal.start(operation.operation_id)
        try:
            self._verify_live_boundary()
            status, data = self.client.create_session(
                session_id=requested,
                agent=agent,
                model=self._model_ref(agent),
                location=location,
                permissions=permissions,
            )
        except InvalidInputError as exc:
            self._fail_creation(operation, exc, definitive=True)
            raise
        except BaseException as exc:
            self._fail_creation(operation, exc, definitive=False)
            raise
        try:
            actual_id = self._verify_created_session(data, intent)
        except SecurityFailure as exc:
            self._fail_creation(operation, exc, definitive=False)
            raise
        try:
            session = self.repositories.create_agent_session(
                self.run_id,
                self.execution_profile_id,
                self.registration.runtime_id,
                role,
                session_id=actual_id,
                requested_provider=self.profile.provider_id,
                requested_model=self.profile.registration_model_id,
                requested_variant=self.profile.selected_variant,
                requested_agent=agent,
            )
        except InvalidInputError as exc:
            if exc.code != "SESSION_INSERT_FAILED":
                self._fail_creation(operation, exc, definitive=False)
                raise
            session = self.repositories.get_agent_session(actual_id)
            if (
                session.run_id != self.run_id
                or session.execution_profile_id != self.execution_profile_id
                or session.role != role
            ):
                self._fail_creation(operation, exc, definitive=False)
                raise SecurityFailure(
                    "existing session identity belongs to a different protected assignment",
                    code="AUTH_SESSION_IDENTITY_MISMATCH",
                    stage="dispatch",
                ) from exc
        self.journal.complete(
            operation.operation_id,
            observed={
                "session_id": actual_id,
                "status": "created",
                "http_status": status,
                "agent": data.get("agent"),
                "model": data.get("model"),
            },
            result={"session_id": actual_id, "status": "created"},
        )
        return session

    def _completed_creation_for(self, session_id: str) -> OperationRecord | None:
        for operation in self.journal.list_for_run(self.run_id):
            if (
                operation.subject_type == "session_create"
                and operation.subject_id == session_id
                and operation.state == "completed"
            ):
                return operation
        return None

    def _reconcile_unresolved_session_creations(self) -> None:
        for operation in self.journal.list_for_run(self.run_id):
            if operation.subject_type != "session_create":
                continue
            if operation.state not in {"intended", "started", "ambiguous"}:
                continue
            result = self._recover_session_creation(operation)
            if result.get("status") not in {"reconciled", "not_started"}:
                raise BlockedError(
                    "an earlier session creation remains unresolved",
                    code="HOLD_SESSION_CREATION_UNRESOLVED",
                    stage="dispatch",
                    next_action="reconcile the durable session creation before another request",
                )

    def _verify_created_session(
        self, data: Mapping[str, Any], intent: Mapping[str, Any]
    ) -> str:
        actual_id = data.get("id")
        if not isinstance(actual_id, str) or actual_id != intent.get("session_id"):
            raise SecurityFailure(
                "runtime session identity does not match the durable correlation",
                code="AUTH_SESSION_IDENTITY_MISMATCH",
                stage="dispatch",
            )
        if data.get("agent") != intent.get("agent"):
            raise SecurityFailure(
                "runtime session agent does not match the durable intent",
                code="AUTH_SESSION_IDENTITY_MISMATCH",
                stage="dispatch",
            )
        model = data.get("model")
        if not isinstance(model, Mapping) or (
            model.get("providerID") != intent.get("provider")
            or model.get("id") != intent.get("model")
            or model.get("variant") != intent.get("variant")
        ):
            raise SecurityFailure(
                "runtime session model does not match the durable intent",
                code="AUTH_SESSION_IDENTITY_MISMATCH",
                stage="dispatch",
            )
        location = data.get("location")
        if not isinstance(location, Mapping) or str(
            Path(str(location.get("directory", ""))).expanduser().resolve()
        ) != str(Path(str(intent.get("location", ""))).expanduser().resolve()):
            raise SecurityFailure(
                "runtime session location does not match the durable intent",
                code="AUTH_SESSION_LOCATION_MISMATCH",
                stage="dispatch",
            )
        if list(data.get("permissions") or []) != list(intent.get("permissions") or []):
            raise SecurityFailure(
                "runtime session permissions do not match the controller policy",
                code="AUTH_PERMISSIONS_MISMATCH",
                stage="dispatch",
            )
        return actual_id

    def _fail_creation(
        self,
        operation: OperationRecord,
        exc: BaseException,
        *,
        definitive: bool,
    ) -> None:
        observed = {
            "outcome": "failed" if definitive else "unknown",
            "error": getattr(exc, "code", type(exc).__name__),
        }
        try:
            if definitive:
                self.journal.fail(
                    operation.operation_id,
                    observed=observed,
                    result={
                        "status": "failed",
                        "outcome": "failed",
                        "definitive": True,
                    },
                )
            else:
                self.journal.mark_ambiguous(
                    operation.operation_id, observed=observed
                )
        except InvalidInputError:
            # A concurrent/recovery transition already owns this operation.
            return

    # Dispatch ------------------------------------------------------------

    def dispatch(
        self,
        *,
        session_id: str,
        role: str,
        prompt: str,
        assignment_id: str | None = None,
        assignment_version: int | None = None,
        session_creation_operation_id: str | None = None,
    ) -> PromptOutcome:
        self._verify_live_boundary()
        creation = self._completed_creation_for(session_id)
        target_id = None
        if self.checkout:
            if creation is None:
                raise SecurityFailure(
                    "checkout session has no durable creation observation",
                    code="AUTH_SESSION_SCOPE",
                    stage="dispatch",
                )
            intent = json.loads(creation.intent_json)
            target_id = intent.get("target_id")
            self._verify_created_session(self.client.get_session(session_id), intent)
            session_creation_operation_id = creation.operation_id
        edit_paths = self._checkout_target(role, target_id, assignment_id, assignment_version)
        if self.checkout and role == "implementation":
            revision = self._assignment_revision(assignment_id, assignment_version)
            if (
                revision is None
                or (intent.get("assignment_id"), intent.get("assignment_version"))
                != (assignment_id, assignment_version)
                or target_id not in (revision["draft_state_id"], revision["candidate_id"])
                or tuple(json.loads(revision["scope_json"])) != edit_paths
                or self.persistence.artifacts.get(revision["prompt_artifact_id"])
                != prompt.encode("utf-8")
            ):
                raise SecurityFailure(
                    "implementation prompt differs from the assigned draft revision",
                    code="AUTH_ASSIGNMENT_REVISION",
                    stage="dispatch",
                )
        authorized = self._authorize_prompt(role, prompt, edit_paths)
        session = self.repositories.get_agent_session(session_id)
        if session.run_id != self.run_id:
            raise SecurityFailure(
                "protected session belongs to a different run",
                code="AUTH_SESSION_SCOPE",
                stage="dispatch",
            )
        if session.role != role:
            raise SecurityFailure(
                "protected session role does not match the requested role",
                code="AUTH_SESSION_SCOPE",
                stage="dispatch",
            )
        self._preflight_limits(session_id)
        attempt_id = new_id("dsp")
        prompt_message_id = new_message_id()
        prior_state = self._prior_state(session_id)
        admission_identity = {
            "attempt_id": attempt_id,
            "request_hash": authorized.request_hash,
            "session_id": session_id,
            "prompt_message_id": prompt_message_id,
        }
        attempt = self.repositories.prepare_dispatch(
            self.run_id,
            self.execution_profile_id,
            session_id,
            role=role,
            kind=role,
            request_hash=authorized.request_hash,
            requested_identity=self._requested_identity(role, session_id),
            prior_session_state=prior_state,
            admission_identity=admission_identity,
            assignment_id=assignment_id,
            assignment_version=assignment_version,
            session_creation_operation_id=session_creation_operation_id,
            attempt_id=attempt_id,
        )
        try:
            prompt_artifact = self._store_prompt_evidence(
                attempt, authorized, prompt_message_id
            )
            self._verify_live_boundary()
            self._checkout_target(role, target_id, assignment_id, assignment_version)
            self.repositories.mark_potentially_sent(attempt.attempt_id)
        except BaseException as exc:
            try:
                self.repositories.fail_before_boundary(
                    attempt.attempt_id,
                    result={"error": getattr(exc, "code", type(exc).__name__)},
                )
            except InvalidInputError:
                pass
            raise
        try:
            status, admission = self.client.prompt(
                session_id,
                text=prompt,
                message_id=prompt_message_id,
                metadata={
                    "forksync_attempt_id": attempt.attempt_id,
                    "forksync_request_hash": authorized.request_hash,
                },
                deadline_seconds=self._remaining(),
            )
        except BaseException as exc:
            outcome = self._interrupt_and_reconcile(
                attempt,
                session_id=session_id,
                prompt_message_id=prompt_message_id,
                prompt_artifact_id=prompt_artifact.artifact_id,
                http_status=None,
                role=role,
            )
            if outcome is not None:
                return outcome
            self._mark_ambiguous(attempt, exc)
            raise
        admission_id = admission.get("id")
        if (
            admission_id != prompt_message_id
            or admission.get("sessionID") != session_id
            or admission.get("type") != "user"
        ):
            exc = SecurityFailure(
                "runtime admission does not identify the current request and session",
                code="AUTH_ADMISSION_MISMATCH",
                stage="dispatch",
            )
            self._mark_ambiguous(attempt, exc)
            raise exc
        self.repositories.observe_admission(
            attempt.attempt_id,
            http_status=status,
            result={
                "admission_id": admission_id,
                "session_id": session_id,
                "prompt_artifact_id": prompt_artifact.artifact_id,
            },
            evidence={
                "attempt_id": attempt.attempt_id,
                "request_hash": authorized.request_hash,
                "session_id": session_id,
            },
        )
        try:
            self.client.wait(session_id, deadline_seconds=self._remaining())
            messages = self.client.messages(
                session_id, deadline_seconds=self._remaining()
            )
            terminal = self._terminal_from_messages(
                attempt, prompt_message_id, messages
            )
        except BaseException as exc:
            outcome = self._interrupt_and_reconcile(
                attempt,
                session_id=session_id,
                prompt_message_id=prompt_message_id,
                prompt_artifact_id=prompt_artifact.artifact_id,
                http_status=status,
                role=role,
            )
            if outcome is not None:
                return outcome
            self._mark_ambiguous(attempt, exc)
            if isinstance(exc, BlockedError) and exc.code in {
                "AUTH_CURRENT_TURN_MISSING",
                "AUTH_TERMINAL_NOT_OBSERVED",
            }:
                raise
            raise BlockedError(
                "protected prompt terminal state was not observed",
                code="AUTH_TERMINAL_NOT_OBSERVED",
                stage="dispatch",
                next_action="reconcile the durable session before any further dispatch",
            ) from exc
        evidence, identity, assistant_evidence, assistant_ids = terminal
        try:
            return self._finalize_attempt(
                attempt,
                evidence,
                identity,
                assistant_evidence,
                assistant_ids,
                role=role,
                http_status=status,
                prompt_artifact_id=prompt_artifact.artifact_id,
            )
        except SecurityFailure as exc:
            self._mark_ambiguous(attempt, exc)
            raise

    def _finalize_attempt(
        self,
        attempt: DispatchAttemptRecord,
        evidence: Mapping[str, Any],
        identity: Mapping[str, str],
        assistant_evidence: list[dict[str, Any]],
        assistant_ids: tuple[str, ...],
        *,
        role: str,
        http_status: int | None,
        prompt_artifact_id: str | None,
        already_terminal: bool = False,
    ) -> PromptOutcome:
        if identity:
            self._verify_identity(identity, role=role)
        elif evidence["outcome"] != "failed":
            raise SecurityFailure(
                "successful terminal observation has no assistant identity",
                code="AUTH_EXECUTION_IDENTITY_MISSING",
                stage="dispatch",
            )
        if already_terminal:
            terminal = json.loads(attempt.result_json or "{}")
            result = terminal.get("result") or {}
            artifact_id = result.get("terminal_artifact_id")
            if (
                not artifact_id
                or terminal.get("evidence") != evidence
                or result.get("actual_identity") != dict(identity)
                or result.get("assistant_message_ids") != list(assistant_ids)
                or attempt.execution_outcome != evidence["outcome"]
            ):
                raise SecurityFailure(
                    "recovered terminal evidence differs from the durable observation",
                    code="AUTH_TERMINAL_EVIDENCE_CHANGED",
                    stage="dispatch",
                )
            self.repositories.artifacts.get(artifact_id)
            prompt_artifact_id = result.get("prompt_artifact_id")
        else:
            terminal_artifact = self._store_terminal_evidence(
                attempt, evidence, identity, assistant_evidence,
                assistant_ids, prompt_artifact_id,
            )
            artifact_id = terminal_artifact.artifact_id
            self.repositories.observe_terminal(
                attempt.attempt_id,
                execution_outcome=evidence["outcome"],
                http_status=http_status,
                result={
                    "actual_identity": dict(identity),
                    "assistant_message_ids": list(assistant_ids),
                    "prompt_artifact_id": prompt_artifact_id,
                    "terminal_artifact_id": artifact_id,
                },
                evidence=evidence,
            )
        if identity:
            self.repositories.record_agent_session_identity(
                attempt.session_id,
                actual_provider=identity["provider"],
                actual_model=identity["model"],
                actual_variant=identity["variant"],
                actual_agent=identity["agent"],
            )
        # Reconciliation certifies the terminal artifact and session identity are durable.
        reconciled = self.repositories.reconcile(attempt.attempt_id)
        return PromptOutcome(
            attempt_id=reconciled.attempt_id,
            session_id=attempt.session_id,
            role=role,
            prompt_message_id=str(
                json.loads(attempt.admission_identity_json).get(
                    "prompt_message_id", ""
                )
            ),
            terminal_observation_id=evidence["terminal_observation_id"],
            execution_outcome=reconciled.execution_outcome,
            actual_provider=identity.get("provider"),
            actual_model=identity.get("model"),
            actual_variant=identity.get("variant"),
            actual_agent=identity.get("agent"),
            assistant_message_ids=tuple(assistant_ids),
            prompt_artifact_id=prompt_artifact_id,
            terminal_artifact_id=artifact_id,
        )

    def _interrupt_and_reconcile(
        self,
        attempt: DispatchAttemptRecord,
        *,
        session_id: str,
        prompt_message_id: str,
        prompt_artifact_id: str | None,
        http_status: int | None,
        role: str,
    ) -> PromptOutcome | None:
        try:
            self.client.interrupt(session_id, deadline_seconds=5.0)
        except BaseException:
            pass
        try:
            messages = self.client.messages(session_id, deadline_seconds=5.0)
            terminal = self._terminal_from_messages(
                attempt, prompt_message_id, messages
            )
            evidence, identity, assistant_evidence, assistant_ids = terminal
            return self._finalize_attempt(
                attempt,
                evidence,
                identity,
                assistant_evidence,
                assistant_ids,
                role=role,
                http_status=http_status,
                prompt_artifact_id=prompt_artifact_id,
            )
        except BaseException:
            return None

    def _preflight_limits(self, session_id: str) -> None:
        self._remaining()
        attempts = self.repositories.list_dispatch_attempts(self.run_id)
        unresolved = [
            attempt
            for attempt in attempts
            if attempt.phase in {"potentially_sent", "ambiguous", "terminal_observed"}
        ]
        if unresolved:
            raise BlockedError(
                "an earlier protected dispatch outcome remains unknown",
                code="HOLD_RUN_ATTEMPT_UNRESOLVED",
                stage="dispatch",
                next_action="reconcile the unresolved run attempt before another dispatch",
            )
        if any(
            attempt.phase == "reconciled"
            and self._completed_attempt_identity_blocker(attempt)
            for attempt in attempts
        ):
            raise BlockedError(
                "an earlier completed protected dispatch lacks complete identity evidence",
                code="HOLD_DISPATCH_IDENTITY_INCOMPLETE",
                stage="dispatch",
                next_action="reconcile the completed attempt's durable session and terminal evidence",
            )
        if len(attempts) >= self.limits.max_model_calls:
            raise BlockedError(
                "protected run reached its bounded controller prompt-dispatch limit",
                code="LIMIT_CONTROLLER_DISPATCHES",
                stage="dispatch",
                next_action="increase the operator limit or start a new bounded run",
            )
        same_session = [
            attempt for attempt in attempts if attempt.session_id == session_id
        ]
        if len(same_session) >= self.limits.max_retries + 1:
            raise BlockedError(
                "protected session reached its bounded retry limit",
                code="LIMIT_RETRIES",
                stage="dispatch",
                next_action="inspect the durable attempt history before continuing",
            )

    def _remaining(self) -> float:
        elapsed = max(0, now_ms() - self.run.created_at) / 1000.0
        remaining = self.limits.max_wall_seconds - elapsed
        if remaining <= 0:
            raise BlockedError(
                "protected run exceeded its bounded total wall time",
                code="LIMIT_WALL_SECONDS",
                stage="dispatch",
            )
        return remaining

    def _prior_state(self, session_id: str) -> dict[str, Any]:
        attempts = [
            attempt
            for attempt in self.repositories.list_dispatch_attempts(self.run_id)
            if attempt.session_id == session_id and attempt.phase == "reconciled"
        ]
        if not attempts:
            return {}
        latest = attempts[-1]
        return {
            "last_turn_attempt_id": latest.attempt_id,
            "last_request_hash": latest.request_hash,
        }

    def _terminal_from_messages(
        self,
        attempt: DispatchAttemptRecord,
        prompt_message_id: str,
        messages: list[dict[str, Any]],
    ) -> tuple[
        dict[str, Any],
        dict[str, str],
        list[dict[str, Any]],
        tuple[str, ...],
    ]:
        current_index = None
        current_message: dict[str, Any] | None = None
        for index, message in enumerate(messages):
            if message.get("type") != "user":
                continue
            if message.get("id") == prompt_message_id:
                current_index = index
                current_message = message
                break
            metadata = message.get("metadata")
            if (
                isinstance(metadata, dict)
                and metadata.get("forksync_attempt_id") == attempt.attempt_id
            ):
                current_index = index
                current_message = message
                break
        if current_index is None or current_message is None:
            raise BlockedError(
                "the current prompt turn is absent from the session; an earlier turn "
                "cannot satisfy this request",
                code="AUTH_CURRENT_TURN_MISSING",
                stage="dispatch",
                next_action="reconcile the durable session before any further dispatch",
            )
        metadata = current_message.get("metadata")
        if (
            not isinstance(metadata, dict)
            or metadata.get("forksync_attempt_id") != attempt.attempt_id
            or metadata.get("forksync_request_hash") != attempt.request_hash
        ):
            raise SecurityFailure(
                "observed user message does not carry the current attempt correlation",
                code="AUTH_CURRENT_TURN_MISSING",
                stage="dispatch",
            )
        if (
            "sessionID" in current_message
            and current_message.get("sessionID") != attempt.session_id
        ):
            raise SecurityFailure(
                "observed user message belongs to a different session",
                code="AUTH_CURRENT_TURN_MISSING",
                stage="dispatch",
            )
        idle_index = None
        for index in range(current_index + 1, len(messages)):
            if messages[index].get("type") == "user":
                raise BlockedError(
                    "terminal attribution cannot cross another user-message boundary",
                    code="AUTH_CURRENT_TURN_MISSING",
                    stage="dispatch",
                )
            if messages[index].get("type") == "idle":
                idle_index = index
                break
        if idle_index is None:
            raise BlockedError(
                "the current prompt turn has no terminal idle record",
                code="AUTH_TERMINAL_NOT_OBSERVED",
                stage="dispatch",
                next_action="reconcile the durable session before any further dispatch",
            )
        idle = messages[idle_index]
        assistant_messages = [
            message
            for message in messages[current_index + 1 : idle_index]
            if message.get("type") == "assistant"
        ]
        idle_outcome = idle.get("outcome")
        if idle_outcome not in {"succeeded", "failed", "interrupted"}:
            raise BlockedError(
                "the current prompt turn has an invalid idle outcome",
                code="AUTH_TERMINAL_NOT_OBSERVED",
                stage="dispatch",
            )
        if idle_outcome == "succeeded" and not assistant_messages:
            raise BlockedError(
                "the current prompt turn completed without an assistant message",
                code="AUTH_TERMINAL_NOT_OBSERVED",
                stage="dispatch",
            )
        for assistant in assistant_messages:
            if not isinstance(assistant.get("time"), dict) or not isinstance(
                assistant["time"].get("completed"), (int, float)
            ):
                raise BlockedError(
                    "the current assistant message is not terminally completed",
                    code="AUTH_TERMINAL_NOT_OBSERVED",
                    stage="dispatch",
                )
            if not isinstance(assistant.get("finish"), str):
                raise BlockedError(
                    "the current assistant message has no finish reason",
                    code="AUTH_TERMINAL_NOT_OBSERVED",
                    stage="dispatch",
                )
        if not assistant_messages and idle_outcome == "succeeded":
            raise BlockedError(
                "the current prompt turn has no attributable assistant identity",
                code="AUTH_EXECUTION_IDENTITY_MISSING",
                stage="dispatch",
            )
        identity = self._identity_from_assistant(assistant_messages[0]) if assistant_messages else {}
        for assistant in assistant_messages[1:]:
            if self._identity_from_assistant(assistant) != identity:
                raise SecurityFailure(
                    "assistant identity changed within the current turn",
                    code="AUTH_EXECUTION_IDENTITY_MISMATCH",
                    stage="dispatch",
                )
        failed = idle_outcome != "succeeded" or any(
            assistant.get("error") is not None for assistant in assistant_messages
        )
        outcome = "failed" if failed else "completed"
        terminal_id = idle.get("id")
        if not isinstance(terminal_id, str) or not terminal_id:
            raise BlockedError(
                "the current terminal idle record has no identity",
                code="AUTH_TERMINAL_NOT_OBSERVED",
                stage="dispatch",
            )
        prior = json.loads(attempt.prior_session_state_json or "{}")
        evidence: dict[str, Any] = {
            "attempt_id": attempt.attempt_id,
            "request_hash": attempt.request_hash,
            "session_id": attempt.session_id,
            "terminal_observation_id": terminal_id,
            "outcome": outcome,
            "admission_identity": json.loads(
                attempt.admission_identity_json or "{}"
            ),
        }
        if prior.get("last_turn_attempt_id") is not None:
            evidence["prior_attempt_id"] = prior["last_turn_attempt_id"]
        assistant_ids = tuple(
            message["id"]
            for message in assistant_messages
            if isinstance(message.get("id"), str)
        )
        assistant_evidence = [
            {
                "id": message.get("id"),
                "agent": message.get("agent"),
                "model": message.get("model"),
                "finish": message.get("finish"),
                "content": message.get("content"),
                "tokens": message.get("tokens"),
                "cost": message.get("cost"),
                "time": message.get("time"),
                "error": message.get("error"),
            }
            for message in assistant_messages
        ]
        return evidence, identity, assistant_evidence, assistant_ids

    @staticmethod
    def _identity_from_assistant(message: dict[str, Any]) -> dict[str, str]:
        agent = message.get("agent")
        model = message.get("model")
        if not isinstance(agent, str) or not agent:
            raise SecurityFailure(
                "assistant message has no actual agent identity",
                code="AUTH_EXECUTION_IDENTITY_MISSING",
                stage="dispatch",
            )
        if not isinstance(model, dict):
            raise SecurityFailure(
                "assistant message has no actual model identity",
                code="AUTH_EXECUTION_IDENTITY_MISSING",
                stage="dispatch",
            )
        provider = model.get("providerID")
        model_id = model.get("id")
        variant = model.get("variant")
        if not all(isinstance(value, str) and value for value in (provider, model_id)):
            raise SecurityFailure(
                "assistant message model identity is incomplete",
                code="AUTH_EXECUTION_IDENTITY_MISSING",
                stage="dispatch",
            )
        return {
            "provider": provider,
            "model": model_id,
            "variant": variant if isinstance(variant, str) else "",
            "agent": agent,
        }

    def _verify_identity(
        self, identity: Mapping[str, str], *, role: str
    ) -> None:
        expected = {
            "provider": self.profile.provider_id,
            "model": self.profile.registration_model_id,
            "variant": self.profile.selected_variant or "",
            "agent": self.profile.role_agents[role],
        }
        if dict(identity) != expected:
            raise SecurityFailure(
                "actual assistant identity does not match the protected profile",
                code="AUTH_EXECUTION_IDENTITY_MISMATCH",
                stage="dispatch",
            )

    def _mark_ambiguous(
        self, attempt: DispatchAttemptRecord, exc: BaseException
    ) -> None:
        try:
            current = self.repositories.get_dispatch_attempt(attempt.attempt_id)
            if current.phase == "potentially_sent":
                self.repositories.mark_ambiguous(
                    attempt.attempt_id,
                    result={
                        "error": getattr(exc, "code", type(exc).__name__),
                        "boundary": "unknown",
                    },
                )
        except (InvalidInputError, RecoverableError, BlockedError):
            return

    # Private evidence ----------------------------------------------------

    def _sanitize(self, value: Any) -> Any:
        if isinstance(value, dict):
            return {key: self._sanitize(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self._sanitize(item) for item in value]
        if isinstance(value, str):
            for secret in self.secret_values:
                value = value.replace(secret, "[REDACTED]")
            return value
        return value

    def _store_prompt_evidence(
        self,
        attempt: DispatchAttemptRecord,
        authorized: AuthorizedPrompt,
        prompt_message_id: str,
    ):
        document = self._sanitize(
            {
                "kind": "forksync.private.prompt",
                "attempt_id": attempt.attempt_id,
                "request_hash": attempt.request_hash,
                "session_id": attempt.session_id,
                "role": authorized.role,
                "profile": authorized.profile_name,
                "prompt": authorized.prompt,
                "prompt_message_id": prompt_message_id,
            }
        )
        return self.repositories.artifacts.put_bytes(
            (canonical_json(document) + "\n").encode("utf-8"),
            "application/json",
        )

    def _store_terminal_evidence(
        self,
        attempt: DispatchAttemptRecord,
        evidence: Mapping[str, Any],
        identity: Mapping[str, str],
        assistant_evidence: list[dict[str, Any]],
        assistant_ids: tuple[str, ...],
        prompt_artifact_id: str | None,
    ):
        document = self._sanitize(
            {
                "kind": "forksync.private.terminal",
                "attempt_id": attempt.attempt_id,
                "request_hash": attempt.request_hash,
                "session_id": attempt.session_id,
                "terminal_observation_id": evidence["terminal_observation_id"],
                "outcome": evidence["outcome"],
                "actual_identity": dict(identity),
                "assistant_message_ids": list(assistant_ids),
                "assistant_messages": assistant_evidence,
                "prompt_artifact_id": prompt_artifact_id,
            }
        )
        return self.repositories.artifacts.put_bytes(
            (canonical_json(document) + "\n").encode("utf-8"),
            "application/json",
        )

    # Restart reconciliation ---------------------------------------------

    def recover_run(self) -> list[dict[str, Any]]:
        observations: list[dict[str, Any]] = []
        for operation in self.journal.list_for_run(self.run_id):
            if operation.subject_type != "session_create":
                continue
            if operation.state not in {"intended", "started", "ambiguous"}:
                continue
            observations.append(self._recover_session_creation(operation))
        for attempt in self.repositories.list_dispatch_attempts(self.run_id):
            if attempt.phase not in {
                "prepared",
                "potentially_sent",
                "ambiguous",
                "terminal_observed",
                "reconciled",
            }:
                continue
            observations.append(self._recover_attempt(attempt))
        return observations

    def _recover_session_creation(
        self, operation: OperationRecord
    ) -> dict[str, Any]:
        if operation.state == "intended":
            try:
                self.journal.fail(
                    operation.operation_id,
                    observed={"outcome": "not_started"},
                    result={
                        "status": "failed",
                        "outcome": "failed",
                        "definitive": True,
                    },
                )
            except InvalidInputError:
                pass
            return {
                "operation_id": operation.operation_id,
                "kind": "session_create",
                "status": "not_started",
            }
        try:
            data = self.client.get_session(operation.subject_id)
        except RuntimeProtocolError as exc:
            if exc.code == "RUNTIME_ENDPOINT_UNAVAILABLE":
                self.journal.observe(
                    operation.operation_id,
                    {"status": "absent", "session_id": operation.subject_id},
                )
                return {
                    "operation_id": operation.operation_id,
                    "kind": "session_create",
                    "status": "hold",
                    "reason": "session creation remains ambiguous",
                }
            return {
                "operation_id": operation.operation_id,
                "kind": "session_create",
                "status": "hold",
                "reason": exc.code,
            }
        except BaseException as exc:
            return {
                "operation_id": operation.operation_id,
                "kind": "session_create",
                "status": "hold",
                "reason": getattr(exc, "code", type(exc).__name__),
            }
        try:
            intent = json.loads(operation.intent_json)
        except json.JSONDecodeError:
            return {
                "operation_id": operation.operation_id,
                "kind": "session_create",
                "status": "hold",
                "reason": "session creation intent is unreadable",
            }
        if not isinstance(intent, dict):
            return {
                "operation_id": operation.operation_id,
                "kind": "session_create",
                "status": "hold",
                "reason": "session creation intent is not an object",
            }
        try:
            actual_id = self._verify_created_session(data, intent)
        except SecurityFailure as exc:
            self.journal.observe(
                operation.operation_id,
                {
                    "session_id": data.get("id"),
                    "status": "unverified",
                    "reason": exc.code,
                },
            )
            return {
                "operation_id": operation.operation_id,
                "kind": "session_create",
                "status": "hold",
                "reason": exc.code,
            }
        if actual_id != operation.subject_id:
            return {
                "operation_id": operation.operation_id,
                "kind": "session_create",
                "status": "hold",
                "reason": "observed session identity does not match the operation correlation",
            }
        try:
            existing = self.repositories.get_agent_session(actual_id)
        except InvalidInputError:
            existing = None
        if existing is not None:
            if (
                existing.run_id != self.run_id
                or existing.execution_profile_id != intent.get("execution_profile_id")
                or existing.role != intent.get("role")
            ):
                return {
                    "operation_id": operation.operation_id,
                    "kind": "session_create",
                    "status": "hold",
                    "reason": "durable session identity conflicts with creation intent",
                }
        else:
            self.repositories.create_agent_session(
                self.run_id,
                str(intent.get("execution_profile_id", self.execution_profile_id)),
                str(intent.get("runtime_id", self.registration.runtime_id)),
                str(intent.get("role")),
                session_id=actual_id,
                requested_provider=str(
                    intent.get("provider", self.profile.provider_id)
                ),
                requested_model=str(
                    intent.get("model", self.profile.registration_model_id)
                ),
                requested_variant=(
                    None
                    if intent.get("variant") is None
                    else str(intent.get("variant"))
                ),
                requested_agent=str(intent.get("agent")),
            )
        try:
            self.journal.complete(
                operation.operation_id,
                observed={"session_id": actual_id, "status": "created"},
                result={"session_id": actual_id, "status": "created"},
            )
        except InvalidInputError as exc:
            return {
                "operation_id": operation.operation_id,
                "kind": "session_create",
                "status": "hold",
                "reason": exc.code,
            }
        return {
            "operation_id": operation.operation_id,
            "kind": "session_create",
            "status": "reconciled",
            "session_id": actual_id,
        }

    def _completed_attempt_identity_blocker(
        self, attempt: DispatchAttemptRecord
    ) -> str | None:
        """Return a HOLD reason when completed inference lacks identity evidence."""
        if attempt.execution_outcome != "completed":
            return None
        try:
            session = self.repositories.get_agent_session(attempt.session_id)
            requested = json.loads(attempt.requested_identity_json)
            payload = json.loads(attempt.result_json or "null")
        except (InvalidInputError, json.JSONDecodeError):
            return "AUTH_EXECUTION_IDENTITY_MISSING"
        result = payload.get("result") if isinstance(payload, dict) else None
        actual = result.get("actual_identity") if isinstance(result, dict) else None
        if not isinstance(actual, dict):
            return "AUTH_EXECUTION_IDENTITY_MISSING"
        observed = tuple(
            actual.get(key) for key in ("provider", "model", "variant", "agent")
        )
        durable = (
            session.actual_provider,
            session.actual_model,
            session.actual_variant,
            session.actual_agent,
        )
        requested_session = (
            session.requested_provider,
            session.requested_model,
            session.requested_variant,
            session.requested_agent,
        )
        requested_attempt = (
            tuple(
                requested.get(key)
                for key in ("provider", "model", "variant", "agent")
            )
            if isinstance(requested, dict)
            else ()
        )
        if (
            not all(isinstance(value, str) and value for value in observed[:2])
            or not isinstance(observed[2], str)
            or not isinstance(observed[3], str)
            or not observed[3]
        ):
            return "AUTH_EXECUTION_IDENTITY_MISSING"
        if any(value is None or value == "" for value in durable):
            return "AUTH_EXECUTION_IDENTITY_MISSING"
        if (
            observed != durable
            or observed != requested_session
            or observed != requested_attempt
        ):
            return "AUTH_SESSION_IDENTITY_MISMATCH"
        terminal_id = result.get("terminal_artifact_id")
        assistant_ids = result.get("assistant_message_ids")
        if (
            not isinstance(terminal_id, str)
            or not terminal_id
            or not isinstance(assistant_ids, list)
        ):
            return "AUTH_TERMINAL_EVIDENCE_CHANGED"
        try:
            terminal = json.loads(self.repositories.artifacts.get(terminal_id))
        except (
            IntegrityFailure,
            InvalidInputError,
            SecurityFailure,
            json.JSONDecodeError,
        ):
            return "AUTH_TERMINAL_EVIDENCE_CHANGED"
        if (
            not isinstance(terminal, dict)
            or terminal.get("attempt_id") != attempt.attempt_id
            or terminal.get("request_hash") != attempt.request_hash
            or terminal.get("session_id") != attempt.session_id
            or terminal.get("outcome") != attempt.execution_outcome
            or terminal.get("actual_identity") != dict(actual)
            or terminal.get("assistant_message_ids") != assistant_ids
        ):
            return "AUTH_TERMINAL_EVIDENCE_CHANGED"
        return None

    def _recover_attempt(
        self, attempt: DispatchAttemptRecord
    ) -> dict[str, Any]:
        if attempt.phase == "prepared":
            return {
                "attempt_id": attempt.attempt_id,
                "kind": "dispatch",
                "status": "replay_safe_not_sent",
            }
        if attempt.phase == "reconciled":
            blocker = self._completed_attempt_identity_blocker(attempt)
            if blocker is not None:
                return {
                    "attempt_id": attempt.attempt_id,
                    "kind": "dispatch",
                    "status": "hold",
                    "reason": blocker,
                }
            return {
                "attempt_id": attempt.attempt_id,
                "kind": "dispatch",
                "status": "reconciled",
                "execution_outcome": attempt.execution_outcome,
            }
        try:
            admission_identity = json.loads(
                attempt.admission_identity_json or "{}"
            )
        except json.JSONDecodeError:
            admission_identity = {}
        prompt_message_id = admission_identity.get("prompt_message_id")
        if not isinstance(prompt_message_id, str) or not prompt_message_id:
            return {
                "attempt_id": attempt.attempt_id,
                "kind": "dispatch",
                "status": "hold",
                "reason": "dispatch attempt lacks current-turn correlation",
            }
        try:
            messages = self.client.messages(attempt.session_id)
            terminal = self._terminal_from_messages(
                attempt, prompt_message_id, messages
            )
        except (
            BlockedError,
            RecoverableError,
            RuntimeHTTPError,
            SecurityFailure,
        ) as exc:
            if attempt.phase == "potentially_sent":
                self._mark_ambiguous(attempt, exc)
            return {
                "attempt_id": attempt.attempt_id,
                "kind": "dispatch",
                "status": "hold",
                "reason": getattr(exc, "code", type(exc).__name__),
            }
        evidence, identity, assistant_evidence, assistant_ids = terminal
        prompt_artifact_id = None
        try:
            admission_payload = json.loads(attempt.result_json or "null")
            if isinstance(admission_payload, dict):
                result = admission_payload.get("result")
                if isinstance(result, dict):
                    prompt_artifact_id = result.get("prompt_artifact_id")
        except json.JSONDecodeError:
            pass
        try:
            outcome = self._finalize_attempt(
                attempt,
                evidence,
                identity,
                assistant_evidence,
                assistant_ids,
                role=attempt.role,
                http_status=attempt.http_status,
                prompt_artifact_id=prompt_artifact_id,
                already_terminal=attempt.phase == "terminal_observed",
            )
        except (BlockedError, SecurityFailure) as exc:
            if attempt.phase == "potentially_sent":
                self._mark_ambiguous(attempt, exc)
            return {
                "attempt_id": attempt.attempt_id,
                "kind": "dispatch",
                "status": "hold",
                "reason": getattr(exc, "code", type(exc).__name__),
            }
        return {
            "attempt_id": outcome.attempt_id,
            "kind": "dispatch",
            "status": "reconciled",
            "execution_outcome": outcome.execution_outcome,
        }
