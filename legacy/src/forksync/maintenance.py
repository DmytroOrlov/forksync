"""Stage A single-endpoint Directed ForkSync controller.

This is the primary product flow.  It reads top to bottom: verify operator
inputs and acquire the repository lock, reconcile any pending effect, resume a
verified run or onboard and accept the initial checkpoint, pin the supplied
target and selected endpoint, prepare the mechanical draft, assess feasibility
with bounded relevant evidence, activate the draft, run coherent assignments in
one implementation session (with bounded evidence/check requests and actual
closure-check feedback), perform the optional independent slice review, create
and adopt the exact final-shaped candidate, validate it under a pending effect,
obtain fresh independent review with concrete conflict dispositions and keeper
preservation, repair within the remaining absolute budget or promote the exact
candidate, and preserve every associated native session while reporting the
result.

It builds on the accepted S1 native runtime and S2 Git/store mechanisms and
does not reconstruct them.  It owns no second database, no alternate Git
engine, no workflow framework and no generic executor.
"""

from __future__ import annotations

import hashlib
import json
import os
import signal
import tempfile
import time
import uuid
import shlex
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import git_evidence
from . import review as review_module
from .assignment_plan import (
    Assignment,
    build_assignment_prompt,
    build_assignments,
    build_feedback_prompt,
    build_request_result_prompt,
    parse_session_requests,
)
from .candidate_validation import validate_candidate
from .git_engine import GitRepository, decode_path, encode_path
from .knowledge import MaintenanceKnowledge
from .outcomes import ForksyncError, Hold, SecurityViolation
from .project_inputs import verify_validation_documents
from .projects import OnboardedProject, onboard_project
from .runtime.authority import (
    NativeProfile,
    authorize_role,
    scan_checkout_authority,
)
from .runtime.native import NativeHTTPClient
from .runtime.session import (
    create_session,
    dispatch_prompt,
    expected_execution_identity,
    export_session,
    interrupt_and_reconcile,
    observe_turn,
    prepare_prompt_intent,
    replace_permissions,
)
from .selected_endpoint import (
    build_feasibility_prompt,
    parse_feasibility_response,
    verify_endpoint_interval,
)
from .store import (
    NATIVE_TURN_KIND,
    PROMOTION_KIND,
    VALIDATION_RUN_KIND,
    CandidateRecord,
    QuiescenceEvidence,
    RepositoryLock,
    RunRecord,
    Store,
)

# Bounded admission/observation deadlines for one protected turn.  These are
# wall-clock bounds for the native conversation, not model capability claims.
TURN_ADMISSION_SECONDS = 30.0
TURN_OBSERVE_SECONDS = 900.0
QUIESCENCE_SECONDS = 60.0
# A live interrupt is checked in bounded observation slices so the controller
# can remain responsive without doing HTTP work inside a signal handler.
INTERRUPT_POLL_SECONDS = 2.0
INTERRUPT_QUIESCENCE_SECONDS = 60.0

# Bounded repair/feedback loops.  Each repair is a new assignment and a new
# candidate with fresh evidence; previous evidence stays immutable.
MAX_REPAIR_ROUNDS = 3
MAX_ASSIGNMENT_FEEDBACK_ROUNDS = 2
MAX_SESSION_REQUEST_ROUNDS = 2
MAX_SLICE_REVIEW_ROUNDS = 2

# Absolute run limits.  Wall time spans retries, sessions and restarts because
# it is measured from the durable run creation time.
DEFAULT_LIMITS: dict[str, Any] = {
    "wall_seconds": 7200.0,
    "turns": 60,
    "retries": 8,
}


@dataclass(frozen=True)
class MaintenanceRequest:
    """The operator-supplied directed maintenance request."""

    project_id: str
    endpoint: str | None = None
    target: str | None = None
    original_branch: str = "main"
    limits: dict[str, Any] = field(default_factory=dict)
    slice_review: bool = False
    run_id: str | None = None
    resume: bool = False
    accepted_upstream_commit: str | None = None
    accepted_fork_commit: str | None = None
    evidence_dir: Path | None = None


@dataclass(frozen=True)
class MaintenanceOutcome:
    """The bounded result of one maintenance invocation."""

    result: str
    detail: str
    evidence: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {"result": self.result, "detail": self.detail, "evidence": self.evidence}


class _OperatorInterrupt(Exception):
    """A verified live operator interrupt, carrying the native reconciliation."""

    def __init__(self, observation: Any) -> None:
        super().__init__("operator interrupt")
        self.observation = observation


class _Interrupt:
    """Verified live interrupt handler installed by the active controller.

    The signal handler only records the request; the controller (the single
    state writer) performs the bounded native interruption and reconciliation
    between observation slices.  No HTTP work happens inside the handler.
    """

    def __init__(self) -> None:
        self.requested = False
        self._previous: Any = None
        self._installed = False

    def install(self) -> None:
        try:
            self._previous = signal.getsignal(signal.SIGUSR1)
            signal.signal(signal.SIGUSR1, self._handle)
            self._installed = True
        except (ValueError, OSError):
            self._installed = False

    def restore(self) -> None:
        if self._installed:
            try:
                signal.signal(signal.SIGUSR1, self._previous or signal.SIG_DFL)
            except (ValueError, OSError):
                pass
            self._installed = False

    def _handle(self, signum: int, frame: Any) -> None:
        self.requested = True

    def consume(self) -> bool:
        if not self.requested:
            return False
        self.requested = False
        return True

    def reconcile(self, client: NativeHTTPClient, session_id: str) -> Any:
        self.requested = False
        return interrupt_and_reconcile(
            client, session_id=session_id, wait_seconds=INTERRUPT_QUIESCENCE_SECONDS
        )


class _Budget:
    """Absolute wall/turn/retry budget measured from the durable run."""

    def __init__(self, store: Store, lock: RepositoryLock, run: RunRecord) -> None:
        self.store = store
        self.lock = lock
        self.run = run
        self.last_accounted = time.monotonic()

    def refresh(self) -> None:
        self.run = self.store.get_run(self.run.run_id)

    def deadline(self) -> float:
        created = datetime.fromisoformat(self.run.created_at)
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        return created.timestamp() + float(self.run.limits["wall_seconds"])

    def account_wall(self) -> None:
        now = time.monotonic()
        elapsed = max(0.0, now - self.last_accounted)
        self.last_accounted = now
        if elapsed > 0:
            self.store.consume_run(self.lock, self.run.run_id, wall_seconds=elapsed)
            self.refresh()

    def wall_remaining(self) -> float:
        remaining = self.deadline() - time.time()
        if remaining <= 0:
            self.exhausted("wall-clock")
        return remaining

    def exhausted(self, resource: str) -> None:
        raise Hold(
            f"run {resource} budget is exhausted",
            code="RUN_BUDGET_EXHAUSTED",
            stage="controller",
            next_action="inspect the retained run and its recorded limits",
        )

    def require_remaining(self) -> None:
        self.account_wall()
        self.wall_remaining()

    def require_turn(self) -> None:
        self.require_remaining()
        if self.run.consumption["turns"] >= self.run.limits["turns"]:
            self.exhausted("turn")

    def consume_turn(self) -> None:
        self.require_turn()
        self.run = self.store.consume_run(self.lock, self.run.run_id, turns=1)

    def consume_retry(self) -> None:
        self.require_remaining()
        if self.run.consumption["retries"] >= self.run.limits["retries"]:
            self.exhausted("retry")
        self.run = self.store.consume_run(self.lock, self.run.run_id, retries=1)


class _RunState:
    """The mutable state of one maintenance invocation."""

    def __init__(self, request: MaintenanceRequest) -> None:
        self.request = request
        self.knowledge: MaintenanceKnowledge | None = None
        self.inputs: Any = None
        self.sessions: dict[str, str] = {}
        self.exported: dict[str, Any] = {}
        self.implementation_session_id: str | None = None
        self.session_turns: dict[str, list[dict[str, Any]]] = {}
        self.current_attempt_id: str | None = None
        self.current_scope: tuple[bytes, ...] = ()
        self.evidence_dir: Path | None = request.evidence_dir

    def add_session(self, label: str, session_id: str) -> None:
        self.sessions[f"{label}_{session_id}"] = session_id


def _knowledge_sections(state: _RunState) -> dict[str, str]:
    knowledge = state.knowledge
    if knowledge is None:
        return {}
    return {
        "contract": knowledge.contract.text,
        "keepers": knowledge.keepers.text,
        "seams": knowledge.seams.text,
    }


def _observe_with_interrupt(
    client: NativeHTTPClient,
    dispatch: Any,
    expected_identity: dict[str, str],
    wait_seconds: float,
    interrupt: _Interrupt | None,
) -> Any:
    """Observe a turn in bounded slices, honouring a verified live interrupt."""

    deadline = time.monotonic() + wait_seconds
    while True:
        if interrupt is not None and interrupt.consume():
            observation = interrupt.reconcile(client, dispatch.session_id)
            raise _OperatorInterrupt(observation)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "protected turn did not reach a terminal idle record before the deadline",
                code="AUTH_TERMINAL_TIMEOUT",
                stage="session",
                next_action="interrupt and reconcile the session before retrying",
            )
        try:
            observed = observe_turn(
                client,
                dispatch=dispatch,
                expected_identity=expected_identity,
                wait_seconds=min(remaining, INTERRUPT_POLL_SECONDS),
            )
        except Hold as exc:
            if exc.code == "AUTH_TERMINAL_TIMEOUT":
                continue
            raise
        if interrupt is not None and interrupt.consume():
            observation = interrupt.reconcile(client, dispatch.session_id)
            raise _OperatorInterrupt(observation)
        return observed


def _protected_turn(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    *,
    role: str,
    edit_paths: tuple[str, ...],
    session_id: str,
    prompt: str,
    run_id: str,
    attempt_id: str | None = None,
    candidate_id: str | None = None,
    assignment_id: str | None = None,
    budget: _Budget,
    interrupt: _Interrupt | None = None,
) -> Any:
    """Run one durable protected native turn and return its observation.

    The pending effect records the exact prompt intent before dispatch.  When
    the turn belongs to an implementation assignment, the same exact intent is
    also recorded in the native_turn record with the operation id before
    dispatch, and the actual dispatch/terminal observations afterward.  The
    effect completes only after the terminal observation is recorded.
    """

    if interrupt is not None and interrupt.consume():
        raise Hold("operator interrupted before dispatch", code="MAINTENANCE_INTERRUPTED",
                   stage="controller", next_action="resume the retained run")
    budget.require_turn()
    authorized = authorize_role(profile, inputs, role=role, edit_paths=edit_paths)
    # Re-check the checkout's instruction/config authority before every protected
    # turn, so an unapproved instruction introduced during adaptation (for
    # example a new AGENTS.md in the draft) cannot silently enter a later turn.
    scan_checkout_authority(
        inputs.resolved_location,
        approved_instruction_hashes=inputs.approved_instruction_hashes,
        project_configuration_inert=True,
    )
    request_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    turn_attempt_id = f"{run_id}.turn.{role}.{uuid.uuid4().hex}"
    intent = prepare_prompt_intent(
        session_id=session_id,
        attempt_id=turn_attempt_id,
        request_hash=request_hash,
    )
    project_id = store.get_run(run_id).project_id
    effect = store.begin_effect(
        lock,
        project_id=project_id,
        run_id=run_id,
        attempt_id=attempt_id,
        candidate_id=candidate_id,
        operation_kind=NATIVE_TURN_KIND,
        authority={
            "role": role,
            "session_id": session_id,
            "prompt_message_id": intent.prompt_message_id,
            "turn_attempt_id": turn_attempt_id,
            "request_hash": request_hash,
            "assignment": assignment_id,
        },
        expected_before={"session_id": session_id, "status": "intended"},
        expected_after={"session_id": session_id, "status": "observed"},
        recovery={
            "action": "observe the exact turn identity; never blindly resend"
        },
    )
    if assignment_id is not None:
        store.record_prompt_intent(
            lock, assignment_id, intent, operation_id=effect.operation_id
        )
    budget.consume_turn()
    store.start_effect(lock, effect.operation_id)
    state.session_turns.setdefault(session_id, []).append({
        "run_id": run_id, "attempt_id": attempt_id, "candidate_id": candidate_id,
        "assignment_id": assignment_id, "turn_id": turn_attempt_id,
        "operation_id": effect.operation_id,
    })
    state.current_attempt_id = attempt_id
    state.current_scope = tuple(os.fsencode(path) for path in edit_paths)
    try:
        dispatch = dispatch_prompt(
            client,
            profile=profile,
            inputs=inputs,
            authorized=authorized,
            location=inputs.resolved_location,
            intent=intent,
            text=prompt,
            admission_seconds=min(TURN_ADMISSION_SECONDS, budget.wall_remaining()),
            max_prompt_bytes=inputs.limits.max_prompt_bytes,
        )
        store.record_effect_observation(
            lock, effect.operation_id, {"dispatch": dispatch.as_dict()}
        )
        if assignment_id is not None:
            store.record_turn_dispatch(lock, turn_attempt_id, dispatch.as_dict())
        try:
            observation = _observe_with_interrupt(
                client,
                dispatch,
                expected_execution_identity(authorized),
                min(TURN_OBSERVE_SECONDS, budget.wall_remaining()),
                interrupt,
            )
        except _OperatorInterrupt as exc:
            quiescent = exc.observation.quiescence.quiescent
            store.record_effect_observation(
                lock,
                effect.operation_id,
                {"interrupt": exc.observation.as_dict()},
                status="failed" if quiescent else "ambiguous",
            )
            if assignment_id is not None:
                store.record_turn_observation(
                    lock,
                    turn_attempt_id,
                    exc.observation.as_dict(),
                    status="interrupted" if quiescent else "ambiguous",
                )
            raise
        status = "completed" if observation.succeeded else "ambiguous"
        store.record_effect_observation(
            lock,
            effect.operation_id,
            {"observation": observation.as_dict()},
            status=status,
        )
        if assignment_id is not None:
            store.record_turn_observation(
                lock,
                turn_attempt_id,
                observation.as_dict(),
                status="observed" if observation.succeeded else "failed",
            )
        if not observation.succeeded:
            raise Hold(
                f"protected {role} turn did not succeed",
                code="MAINTENANCE_TURN_FAILED",
                stage="controller",
                next_action="reconcile the native session before retrying",
            )
        return observation
    except ForksyncError as exc:
        pending = store.pending_effect()
        if pending is not None and pending.operation_id == effect.operation_id and pending.status == "started":
            store.record_effect_observation(
                lock, effect.operation_id, {"error": exc.as_dict()}, status="ambiguous",
            )
            if assignment_id is not None:
                store.record_turn_observation(
                    lock, turn_attempt_id, exc.as_dict(), status="ambiguous",
                )
        raise


def _require_checkout_admission(
    lock: RepositoryLock, repository: GitRepository, inputs
) -> None:
    """The inputs, Git repository and lock must name the same checkout."""

    if (
        repository.checkout != inputs.resolved_location
        or lock.layout.checkout != repository.checkout
    ):
        raise SecurityViolation(
            "operator inputs, Git repository and repository lock name different checkouts",
            code="ONBOARDING_CHECKOUT_MISMATCH",
            stage="onboarding",
        )


def _resumable_run(store: Store, request: MaintenanceRequest) -> RunRecord | None:
    """Find the explicitly named run or the project's latest active run."""

    if request.run_id is not None:
        run = store.get_run(request.run_id)
        if run.status == "active" and run.project_id == request.project_id:
            return run
    else:
        if store._project_or_none(request.project_id) is not None:
            for run in store.runs_for_project(request.project_id):
                if run.status == "active":
                    return run
        if not request.resume:
            return None
    raise Hold(
        "no applicable active run matches the resume request",
        code="MAINTENANCE_RESUME_UNAVAILABLE",
        stage="controller",
        next_action="inspect project status for the applicable active run",
    )


def _reconcile_or_hold(
    store: Store, lock: RepositoryLock, repository: GitRepository
) -> None:
    """Reconcile any pending effect at startup, or HOLD conservatively."""

    pending = store.pending_effect()
    if pending is None:
        return
    if pending.operation_kind == NATIVE_TURN_KIND:
        _recover_native_turn(store, lock, pending)
        return
    reconciliation = store.reconcile_pending_effect(lock, repository)
    if pending.operation_kind == PROMOTION_KIND and reconciliation.status == "completed":
        _restore_recovered_promotion(store, lock, repository, pending)
    if reconciliation.status not in {"completed", "none", "retry"}:
        raise Hold(
            f"pending effect cannot be reconciled: {reconciliation.detail}",
            code="MAINTENANCE_PENDING_EFFECT",
            stage="controller",
            next_action="preserve the observations and reconcile manually",
        )


def _limits(request: MaintenanceRequest) -> dict[str, Any]:
    limits = dict(DEFAULT_LIMITS)
    limits.update(request.limits or {})
    return limits


def _resolve_pair(store: Store, request: MaintenanceRequest) -> tuple[str, str]:
    existing = store._project_or_none(request.project_id)
    upstream = request.accepted_upstream_commit
    fork = request.accepted_fork_commit
    if upstream is None or fork is None:
        if existing is None:
            raise Hold(
                "onboarding requires the accepted upstream/fork pair",
                code="MAINTENANCE_PAIR_MISSING",
                stage="controller",
                next_action="supply the accepted upstream and fork commits",
            )
        upstream = upstream or existing.accepted_upstream_commit
        fork = fork or existing.accepted_fork_commit
    return upstream, fork


def maintain(
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs,
    profile: NativeProfile,
    client: NativeHTTPClient,
    request: MaintenanceRequest,
    knowledge: MaintenanceKnowledge | None = None,
    interrupt: _Interrupt | None = None,
) -> MaintenanceOutcome:
    """Run one directed single-endpoint maintenance invocation."""

    # Git object IDs are case-insensitive. Compare pins before deciding
    # whether an operator is starting a genuinely different run.
    if not request.resume and request.run_id is None:
        request = replace(
            request,
            endpoint=request.endpoint.lower() if request.endpoint is not None else None,
            target=request.target.lower() if request.target is not None else None,
        )
    state = _RunState(request)
    state.inputs = inputs
    budget = None
    if state.evidence_dir is None:
        state.evidence_dir = _default_evidence_dir(store)
    owns_interrupt = interrupt is None
    interrupt = interrupt or _Interrupt()
    state.interrupt = interrupt
    if owns_interrupt:
        interrupt.install()
    try:
        _require_checkout_admission(lock, repository, inputs)
        run = _resumable_run(store, request)
        if run is None and request.endpoint is None:
            raise Hold(
                "a selected endpoint is required for a directed run",
                code="MAINTENANCE_ENDPOINT_MISSING",
                stage="controller",
                next_action="supply the operator-selected endpoint",
            )

        # Onboard and freeze the acceptance authority.
        upstream, fork = _resolve_pair(store, request)
        onboarded = onboard_project(
            store,
            lock,
            repository,
            inputs=inputs,
            profile=profile,
            project_id=request.project_id,
            accepted_upstream_commit=upstream,
            accepted_fork_commit=fork,
        )

        state.knowledge = onboarded.knowledge
        if store.latest_checkpoint(request.project_id) is None:
            initial_attempts = store.attempts_for_run(run.run_id) if run else ()
            initial_attempt = initial_attempts[-1] if initial_attempts else None
            if run is not None:
                if (
                    run.accepted_checkpoint_id is not None
                    or run.frozen_authority != onboarded.authority.as_dict()
                    or request.original_branch != run.original_branch
                    or request.target not in (None, run.pinned_target_commit)
                    or (initial_attempt and request.endpoint not in (None, initial_attempt.endpoint_commit))
                    or any(run.limits.get(key) != value for key, value in request.limits.items())
                ):
                    raise Hold("initial acceptance request contradicts the retained run",
                               code="MAINTENANCE_RESUME_UNAVAILABLE", stage="onboarding")
                store._require_current_run_baseline(run, repository)
                request = replace(
                    request, target=run.pinned_target_commit,
                    endpoint=request.endpoint or (
                        initial_attempt.endpoint_commit if initial_attempt else run.pinned_target_commit
                    ),
                )
            verify_endpoint_interval(
                repository, base_upstream=onboarded.project.accepted_upstream_commit,
                endpoint=request.endpoint, target=request.target or request.endpoint,
            )
            _reconcile_or_hold(store, lock, repository)
            if store.pending_effect() is not None:
                raise Hold("initial acceptance has an unresolved effect",
                           code="STORE_EFFECT_PENDING", stage="onboarding")
            if store.latest_checkpoint(request.project_id) is None:
                _accept_initial_checkpoint(
                    state, store=store, lock=lock, repository=repository,
                    inputs=inputs, profile=profile, client=client,
                    onboarded=onboarded, request=request, interrupt=interrupt,
                    run=run, attempt=initial_attempt,
                )
            run = None
        attempt = None
        if run is not None:
            attempts = store.attempts_for_run(run.run_id)
            attempt = attempts[-1] if attempts and run.accepted_checkpoint_id else None
            target = request.target or run.pinned_target_commit
            new_target = target != run.pinned_target_commit
            explicit_resume = request.resume or request.run_id is not None
            replacing_endpoint = (
                not explicit_resume
                and request.endpoint is not None
                and attempt is not None
                and (
                    request.endpoint != attempt.endpoint_commit
                    or new_target
                    or attempt.status == "abandoned"
                )
            )
            _check_active_run_request(store, repository, request, run, attempt, replacing_endpoint)
            if run.frozen_authority != onboarded.authority.as_dict():
                raise Hold(
                    "supplied authority differs from the frozen run",
                    code="ONBOARDING_AUTHORITY_CONFLICT", stage="controller",
                    next_action="restore the exact run authority",
                )
            if replacing_endpoint:
                if store.pending_effect() is not None:
                    raise Hold(
                        "endpoint replacement requires a reconciled workspace",
                        code="STORE_EFFECT_PENDING", stage="controller",
                        next_action="reconcile the pending effect before selecting another endpoint",
                    )
                verify_endpoint_interval(
                    repository, base_upstream=run.base_upstream_commit,
                    endpoint=request.endpoint, target=target,
                )
                _require_resume_workspace(store, lock, repository, run, attempt, replacing=True)
                if not new_target:
                    budget = _Budget(store, lock, run)
                    budget.require_turn()
                # Move off the retained attempt before recording its abandonment.
                # A restart can still verify the original workspace at this boundary.
                store.restore_original_workspace(lock, repository, run.run_id)
                if new_target or attempt.status != "abandoned":
                    store.abandon_endpoint_attempt(
                        lock, attempt.attempt_id, abandon_run=new_target,
                        reason=f"operator selected endpoint {request.endpoint} for target {target}",
                    )
                attempt = None
                if new_target:
                    run = None
            elif attempt is None:
                verify_endpoint_interval(
                    repository, base_upstream=run.base_upstream_commit,
                    endpoint=request.endpoint, target=target,
                )
                observation = repository.observe()
                if (store.pending_effect() is not None or not observation.clean or observation.in_progress
                    or observation.branch != run.original_branch or observation.head != run.original_head_commit):
                    raise Hold("attempt creation requires the exact original workspace", code="MAINTENANCE_RESUME_WORKSPACE",
                               stage="controller", next_action="reconcile the workspace before retrying")
                budget = _Budget(store, lock, run)
                budget.require_turn()
            else:
                _reconcile_or_hold(store, lock, repository)
                attempt = store.get_attempt(attempt.attempt_id)
                _require_resume_workspace(store, lock, repository, run, attempt)

        if run is None:
            _reconcile_or_hold(store, lock, repository)
            # Accept the initial checkpoint if the pair is not yet accepted.
            checkpoint = store.latest_checkpoint(request.project_id)
            target = request.target or request.endpoint
            verify_endpoint_interval(
                repository, base_upstream=checkpoint.upstream_commit if checkpoint else onboarded.project.accepted_upstream_commit,
                endpoint=request.endpoint, target=target,
            )
            # Pin the supplied target and selected endpoint in a directed run.
            checkpoint = store.latest_checkpoint(request.project_id)
            assert checkpoint is not None
            target = request.target or request.endpoint
            run = store.create_run(
                lock,
                repository,
                f"run_{request.project_id}_{uuid.uuid4().hex[:12]}",
                project_id=request.project_id,
                pinned_target_commit=target,
                limits=_limits(request),
                original_branch=request.original_branch,
                accepted_checkpoint_id=checkpoint.checkpoint_id,
            )

        budget = budget or _Budget(store, lock, run)
        if attempt is None:
            attempt = store.start_endpoint_attempt(
                lock, repository, f"att_{request.project_id}_{uuid.uuid4().hex[:12]}",
                run_id=run.run_id, endpoint_commit=request.endpoint,
            )
        if attempt.status == "selected":
            # Prepare the mechanical draft.
            budget.require_remaining()
            preparation = store.prepare_draft(lock, repository, attempt.attempt_id)
            attempt = preparation.attempt

            # Assess feasibility with the affected owners' bounded evidence.
            affected = _affected_paths(repository, run, attempt, preparation.draft)
            feasibility = _assess_feasibility(
                state, store, lock, repository, client, inputs, profile,
                run, attempt, preparation, target, affected, budget, interrupt,
            )
            if not feasibility["valid"] or feasibility["verdict"] != "feasible":
                return _hold_outcome(
                    feasibility.get("rationale", "feasibility not established"),
                    {
                        **feasibility, "run_id": run.run_id, "attempt_id": attempt.attempt_id,
                        "next_action": "use `forksync run` with another endpoint inside the pinned target",
                        "native_evidence_dir": str(state.evidence_dir),
                        "sessions": dict(state.sessions), "native_exports": state.exported,
                    },
                )

            assignments = build_assignments(
                feasibility["assignments"],
                scope=attempt.attempt_id,
                checkout=repository.checkout,
            )

            store.record_assignment_plan(
                lock, attempt.attempt_id,
                [(assignment.assignment_id, assignment.edit_paths, {
                    "plan_position": index,
                    "title": assignment.title,
                    "acceptance_criteria": assignment.acceptance_criteria,
                    "closure_checks": list(assignment.closure_checks),
                    "slice_review": request.slice_review,
                }) for index, assignment in enumerate(assignments)],
            )

        plan = [
            record for record in store.assignments_for_attempt(attempt.attempt_id)
            if "plan_position" in record["scope"]["acceptance_criteria"]
        ]
        if not plan:
            raise Hold(
                "the complete assignment plan is unavailable",
                code="MAINTENANCE_PLAN_UNAVAILABLE",
                stage="controller",
                next_action="recover the approved plan before continuing",
            )
        plan.sort(key=lambda record: record["scope"]["acceptance_criteria"]["plan_position"])
        assignments = [_assignment_from_record(record) for record in plan]
        for assignment in assignments:
            _approved_closure_commands(assignment, inputs.validation.commands)
        if attempt.status == "drafted":
            budget.require_remaining()
            store.activate_integration_branch(lock, repository, attempt.attempt_id)
            attempt = store.get_attempt(attempt.attempt_id)
        _run_assignments(
            state, store, lock, repository, client, inputs, profile,
            run, attempt, plan, budget, interrupt,
        )

        # Optional independent slice review of the completed scope.
        if plan[0]["scope"]["acceptance_criteria"]["slice_review"] and not any(
            candidate.attempt_id == attempt.attempt_id for candidate in store.candidates_for_run(run.run_id)
        ):
            _slice_review(
                state, store, lock, repository, client, inputs, profile,
                run, attempt, assignments, budget, interrupt,
            )

        # Create the exact final candidate, validate, review, then repair or
        # promote.
        return _finalize_candidate(
            state, store, lock, repository, client, inputs, profile,
            run, attempt, assignments, target, budget, interrupt,
        )
    except _OperatorInterrupt as exc:
        return _interrupt_recovery(state, store, lock, repository, exc.observation)
    except ForksyncError as exc:
        evidence = {
            "error": exc.as_dict(), "native_evidence_dir": str(state.evidence_dir),
            "sessions": dict(state.sessions),
            "native_exports": state.exported,
        }
        if budget is not None:
            evidence["run_id"] = budget.run.run_id
        return _hold_outcome(exc.message, evidence)
    finally:
        try:
            _preserve_native_records(state, client, state.evidence_dir)
        finally:
            if owns_interrupt:
                interrupt.restore()


def _default_evidence_dir(store: Store) -> Path:
    base = store.path.parent / "native-evidence"
    base.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(base, 0o700)
    except OSError:
        pass
    run_dir = base / uuid.uuid4().hex
    run_dir.mkdir(mode=0o700, parents=False, exist_ok=False)
    return run_dir


def _affected_paths(repository: GitRepository, run: RunRecord, attempt, draft) -> tuple[bytes, ...]:
    """Bounded paths whose source/stage evidence the planner needs before work."""

    paths = list(draft.conflicted_paths)
    if not paths:
        changes = repository.changed_paths(
            run.base_upstream_commit, attempt.endpoint_commit
        )
        paths = [change.path for change in changes]
    return tuple(paths[: git_evidence.MAX_PATHS_PER_SECTION])


def _check_active_run_request(store, repository, request, run, attempt, replacing_endpoint):
    new_target = replacing_endpoint and request.target not in (None, run.pinned_target_commit)
    if (
        (attempt is None and (request.resume or request.run_id is not None or not request.endpoint
                             or not run.accepted_checkpoint_id or request.target not in (None, run.pinned_target_commit)))
        or (attempt is not None and not replacing_endpoint and (
            attempt.status == "abandoned"
            or request.endpoint not in (None, attempt.endpoint_commit)
            or request.target not in (None, run.pinned_target_commit)
        ))
        or request.original_branch != run.original_branch
        or (not new_target and any(run.limits.get(key) != value for key, value in request.limits.items()))
    ):
        raise Hold(
            "resume request contradicts the durable run or has no resumable attempt",
            code="MAINTENANCE_RESUME_UNAVAILABLE",
            stage="controller",
            next_action="use the recorded run, endpoint, target, branch and limits",
        )
    store._require_current_run_baseline(run, repository)


def _require_resume_workspace(store, lock, repository, run, attempt, *, replacing=False):
    project = store.get_project(run.project_id)
    if (
        attempt.status in {"selected", "drafted", "abandoned"}
        or (replacing and repository.observe().branch == run.original_branch)
    ):
        branch, commit = run.original_branch, run.original_head_commit
    else:
        branch = attempt.integration_branch
        commit = store.last_safe_anchor(attempt.attempt_id).commit_id
    repository.verify_admission(
        lock,
        store._authority(project, run, attempt, expected_branch=branch, expected_head=commit),
        require_clean=True,
    )


def _assignment_from_record(record: dict[str, Any]) -> Assignment:
    scope = record.get("scope", {})
    criteria = scope.get("acceptance_criteria", {})
    return Assignment(
        assignment_id=str(record["assignment_id"]),
        title=criteria["title"],
        edit_paths=tuple(decode_path(path) for path in scope.get("paths", [])),
        acceptance_criteria=str(
            criteria.get("acceptance_criteria", "Complete the recorded assignment.")
        ),
        closure_checks=tuple(
            str(check) for check in criteria.get("closure_checks", [])
        ),
    )


def _accept_initial_checkpoint(
    state: _RunState,
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs,
    profile: NativeProfile,
    client: NativeHTTPClient,
    onboarded: OnboardedProject,
    request: MaintenanceRequest,
    interrupt: _Interrupt,
    run: RunRecord | None,
    attempt,
) -> str:
    """Accept the exact imported fork as the initial checkpoint.

    This uses the same controller validation, fresh review, frozen authority,
    evidence binding and accepted-ref CAS mechanism as ordinary candidates.  It
    does not manufacture a new commit or require the imported F0 to carry the
    migration candidate's sole-parent topology.
    """

    project_id = onboarded.project_id
    target = request.target or request.endpoint
    workspace = repository.observe()
    if (workspace.branch != request.original_branch or not workspace.clean or workspace.in_progress
        or workspace.head != onboarded.project.accepted_fork_commit
        or (run is not None and workspace.head != run.original_head_commit)):
        raise Hold("initial acceptance requires the exact clean original workspace",
                   code="STORE_INITIAL_WORKSPACE_UNVERIFIED", stage="onboarding")
    if run is None:
        run = store.create_run(
            lock, repository, f"run_initial_{project_id}_{uuid.uuid4().hex[:8]}",
            project_id=project_id, pinned_target_commit=target, limits=_limits(request),
            original_branch=request.original_branch,
        )
    budget = _Budget(store, lock, run)
    budget.require_remaining()
    if attempt is None:
        attempt = store.start_endpoint_attempt(
            lock, repository, f"att_initial_{project_id}_{uuid.uuid4().hex[:8]}",
            run_id=run.run_id, endpoint_commit=request.endpoint,
        )
    candidates = store.candidates_for_run(run.run_id)
    candidate = candidates[-1] if candidates else None
    if attempt.status != "selected" or (candidate is not None and (
        candidate.attempt_id != attempt.attempt_id or candidate.status != "final"
        or not store._is_initial_subject(run, candidate) or candidate.tree_id != workspace.tree
        or candidate.authority != run.frozen_authority
    )):
        raise Hold("retained initial subject is inconsistent", code="STORE_INITIAL_WORKSPACE_UNVERIFIED",
                   stage="onboarding")
    if candidate is not None and (
        (candidate.validation and candidate.validation.get("status") != "succeeded")
        or (candidate.review and candidate.review.get("status") != "accepted")
    ):
        if not request.resume:
            raise Hold("initial acceptance was unsuccessful", code="MAINTENANCE_INITIAL_RETRY_REQUIRED",
                       stage="onboarding", next_action="inspect retained evidence and explicitly resume to retry F0")
        budget.require_turn()
        budget.consume_retry()
        candidate = None
    if candidate is None:
        candidate = store.register_initial_candidate(
            lock, repository, run.run_id, attempt.attempt_id,
            candidate_id=f"cand_initial_{project_id}_{uuid.uuid4().hex[:8]}",
        )
    validation = candidate.validation or _validate_candidate(
        state, store, lock, repository, inputs, candidate, run, attempt, budget
    )
    dispositions = _conflict_dispositions(store, repository, attempt, candidate, validation)
    review_evidence = candidate.review or _review_candidate(
        state, store, lock, repository, client, inputs, profile, candidate,
        run, attempt, kind="initial", is_initial=True, validation=validation,
        dispositions=dispositions, preservation=_keeper_preservation(state.knowledge), budget=budget,
        interrupt=interrupt,
    )
    _resolve_conflict_obligations(
        store, lock, repository, attempt, candidate, validation,
        dispositions, review_evidence,
    )
    budget.require_remaining()
    if interrupt.consume():
        raise Hold(
            "operator interrupted before initial promotion",
            code="MAINTENANCE_INTERRUPTED", stage="controller",
            next_action="inspect the retained initial candidate",
        )
    result = store.promote_candidate(lock, repository, candidate.candidate_id)
    return result.checkpoint.checkpoint_id


def _validate_candidate(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs,
    candidate: CandidateRecord,
    run: RunRecord,
    attempt,
    budget: _Budget,
) -> dict[str, Any]:
    """Run operator-approved validation under one pending effect."""

    validation = _run_validation(
        state, store, lock, repository, run, attempt, budget, candidate.commit_id,
        tuple(tuple(command) for command in inputs.validation.commands),
        candidate_id=candidate.candidate_id,
    )
    store.record_validation_evidence(lock, candidate.candidate_id, validation)
    return validation


def _run_validation(
    state, store, lock, repository, run, attempt, budget, commit, commands,
    *, candidate_id=None,
):
    budget.require_remaining()
    if state.interrupt.consume():
        raise Hold("operator interrupted before validation", code="MAINTENANCE_INTERRUPTED",
                   stage="controller", next_action="resume the retained run")
    inputs = state.inputs
    verify_validation_documents(inputs.validation, root=repository.checkout)
    branch = run.original_branch if attempt.status == "selected" else attempt.integration_branch
    _require_workspace_at_candidate(repository, commit, branch=branch)
    approved = {tuple(command) for command in inputs.validation.commands}
    if not commands or any(command not in approved for command in commands):
        raise Hold(
            "validation command is outside frozen authority",
            code="VALIDATION_AUTHORITY_UNAPPROVED", stage="validation",
            next_action="use the frozen approved validation argv",
        )
    effect = store.begin_effect(
        lock, project_id=run.project_id, run_id=run.run_id,
        attempt_id=attempt.attempt_id, candidate_id=candidate_id,
        operation_kind=VALIDATION_RUN_KIND,
        authority={
            "candidate_id": candidate_id, "candidate_commit": commit,
            "commands": [list(command) for command in commands],
            "validation_documents": dict(inputs.validation.documents),
            "profile": run.frozen_authority["profile_identity"],
        },
        expected_before={"head": commit, "clean": True, "branch": branch},
        expected_after={"head": commit, "clean": True, "branch": branch},
        recovery={"action": "reconcile the exact prior validation writer"},
    )
    store.start_effect(lock, effect.operation_id)
    try:
        validation = validate_candidate(
            repository, candidate_commit=commit, commands=commands,
            timeout_seconds=budget.wall_remaining(),
            interrupted=state.interrupt.consume, expected_branch=branch,
        )
    except ForksyncError as exc:
        store.record_effect_observation(
            lock, effect.operation_id, {"error": exc.as_dict()}, status="ambiguous",
        )
        raise
    validation.update({"cwd": str(repository.checkout), "operation_id": effect.operation_id})
    if any(not result["writer_quiescence_verified"] for result in validation["results"]):
        store.record_effect_observation(
            lock, effect.operation_id, {"validation": validation}, status="ambiguous",
        )
        raise Hold("validation writer quiescence is uncertain",
                   code="STORE_VALIDATION_UNCERTAIN", stage="validation",
                   next_action="reconcile the exact validation writer")
    store.record_effect_observation(
        lock, effect.operation_id, {"validation": validation}, status="completed",
    )
    for result in validation["results"]:
        command_identity = hashlib.sha256(json.dumps(result["argv"]).encode("utf-8")).hexdigest()
        passed = result["exit_code"] == 0
        prior = next(
            (item for item in reversed(store.progress_for_attempt(attempt.attempt_id))
             if item["note"].endswith(command_identity)), None
        )
        store.record_progress(
            lock, attempt.attempt_id,
            meaningful=passed and prior is not None and prior["note"].startswith("failed "),
            note=f"{'passed' if passed else 'failed'} approved check {command_identity}",
            tree_id=repository.tree_of(commit),
            check_identity=_check_identity({"results": [result]}),
        )
    return validation


def _check_identity(validation: dict[str, Any]) -> str:
    identity = [
        [result.get("argv"), result.get("exit_code"), result.get("timed_out")]
        for result in validation.get("results", [])
    ]
    return hashlib.sha256(
        json.dumps(identity, sort_keys=True).encode("utf-8")
    ).hexdigest()


def _review_candidate(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    candidate: CandidateRecord,
    run: RunRecord,
    attempt,
    *,
    kind: str,
    validation: dict[str, Any],
    dispositions: list[dict[str, Any]],
    preservation: dict[str, Any],
    budget: _Budget,
    interrupt: _Interrupt,
    is_initial: bool = False,
) -> dict[str, Any]:
    """Obtain one fresh independent review of the exact candidate."""

    budget.require_remaining()
    reviewer = authorize_role(profile, inputs, role="review")
    session = create_session(client, reviewer, location=inputs.resolved_location, deadline_seconds=min(inputs.limits.request_seconds, budget.wall_remaining()))
    state.add_session(f"review_{kind}", session.session_id)
    prior_findings = [
        finding for finding in store.open_findings(run.run_id, attempt_id=attempt.attempt_id)
        if finding["kind"] != "fresh_implementation_session_required"
    ]
    required = [
        *preservation["keepers"]["candidate_keeper_ids"],
        *(item["obligation_id"] for item in dispositions),
        *(finding["finding_id"] for finding in prior_findings),
    ]
    if preservation["seams"]["changed"]:
        required.append("knowledge:seams")
    changed_paths = tuple(
        change.path for change in repository.changed_paths(run.base_fork_commit, candidate.commit_id)
    )
    prompt_evidence = {
        "previous_accepted_source": git_evidence.targeted_source_evidence(
            repository, run.base_fork_commit, changed_paths
        ),
        "candidate_source": git_evidence.targeted_source_evidence(
            repository, candidate.commit_id, changed_paths
        ),
        "required_verifications": required,
        "prior_findings": prior_findings,
        "candidate_commit": candidate.commit_id,
        "candidate_tree": candidate.tree_id,
        "knowledge": _knowledge_sections(state),
        "validation": validation,
        "conflict_dispositions": dispositions,
        "keeper_preservation": preservation,
    }
    instruction = (
        "This is the initial acceptance review of the imported fork baseline. "
        "Verify every supplied conflict disposition and keeper assertion."
        if is_initial
        else "This is the mandatory final independent review of the maintenance "
        "candidate. Verify every supplied conflict disposition and keeper assertion. "
        "You may include knowledge_updates with full replacement keepers or seams text "
        "grounded in the candidate and validation. Preserve every existing keeper ID, "
        "supply mappings for new keepers, and verify ownership changes under knowledge:seams."
    )
    prompt = review_module.build_review_prompt(
        kind=kind,
        candidate_commit=candidate.commit_id,
        candidate_tree=candidate.tree_id,
        evidence=prompt_evidence,
        instruction=instruction,
    )
    _require_workspace_at_candidate(
        repository, candidate.commit_id,
        branch=run.original_branch if is_initial else attempt.integration_branch,
    )
    observation = _protected_turn(
        state, store, lock, client, inputs, profile, role="review",
        edit_paths=(), session_id=session.session_id, prompt=prompt,
        run_id=run.run_id, attempt_id=attempt.attempt_id,
        candidate_id=candidate.candidate_id, budget=budget, interrupt=interrupt,
    )
    _require_workspace_at_candidate(
        repository, candidate.commit_id,
        branch=run.original_branch if is_initial else attempt.integration_branch,
    )
    parsed = review_module.parse_review_response(
        observation.assistant_text,
        candidate_commit=candidate.commit_id,
        candidate_tree=candidate.tree_id,
        required_verifications=tuple(required),
        allow_knowledge_updates=not is_initial,
    )
    if parsed["verdict"] == "pass":
        try:
            preservation = _keeper_preservation(state.knowledge, parsed.get("knowledge_updates"))
        except UnicodeEncodeError:
            parsed = review_module.inconclusive_review(candidate.commit_id, candidate.tree_id, "Invalid knowledge text")
        if preservation["keepers"]["missing_keeper_ids"]:
            parsed = review_module.inconclusive_review(candidate.commit_id, candidate.tree_id, "Update removed approved keepers")
    if parsed["verdict"] == "pass":
        old_keepers = preservation["keepers"]["approved_keeper_ids"]
        candidate_text = preservation["keepers"]["candidate_text"]
        for keeper_id in preservation["keepers"]["candidate_keeper_ids"]:
            mapping = parsed["verified"][keeper_id]
            old = mapping["old_assertion"]
            new = mapping["new_assertion"]
            if (keeper_id not in new or new not in candidate_text
                or (keeper_id in old_keepers and (
                    keeper_id not in old or old not in state.knowledge.keepers.text
                ))
                or (keeper_id not in old_keepers and old != "new keeper")):
                parsed = review_module.inconclusive_review(
                    candidate.commit_id, candidate.tree_id,
                    f"keeper {keeper_id} assertion mapping does not match the evidence",
                )
                break
    review_evidence = review_module.build_review_evidence(
        parsed,
        candidate_commit=candidate.commit_id,
        candidate_tree=candidate.tree_id,
        reviewer_session_id=session.session_id,
        implementer_session_ids=sorted({
            turn["session_id"]
            for assignment in store.assignments_for_attempt(attempt.attempt_id)
            for turn in store.native_turns_for_assignment(assignment["assignment_id"])
        }),
        validation=validation,
    )
    review_evidence["conflict_dispositions"] = dispositions
    review_evidence["keeper_preservation"] = preservation
    if review_evidence["status"] == "accepted":
        review_evidence["accepted_knowledge"] = {
            kind: {"sha256": item["sha256"]}
            for kind, item in preservation.items()
        }
    store.record_review_evidence(lock, candidate.candidate_id, review_evidence)
    return review_evidence


def _require_workspace_at_candidate(
    repository: GitRepository, commit: str, *, branch: str | None = None,
) -> None:
    observation = repository.observe()
    if observation.head != commit or not observation.clean or (branch is not None and observation.branch != branch):
        raise Hold(
            f"workspace is not the exact clean candidate {commit}",
            code="MAINTENANCE_WORKSPACE_UNVERIFIED",
            stage="acceptance",
            next_action="restore the exact candidate workspace",
        )


def _assess_feasibility(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    run: RunRecord,
    attempt,
    preparation,
    target: str,
    affected_paths: tuple[bytes, ...],
    budget: _Budget,
    interrupt: _Interrupt,
) -> dict[str, Any]:
    """One bounded feasibility planning turn with affected-owner evidence."""

    budget.require_remaining()
    planner = authorize_role(profile, inputs, role="planning")
    session = create_session(client, planner, location=inputs.resolved_location, deadline_seconds=min(inputs.limits.request_seconds, budget.wall_remaining()))
    state.add_session("planning", session.session_id)
    evidence = git_evidence.build_feasibility_evidence(
        repository,
        accepted_upstream=run.base_upstream_commit,
        accepted_fork=run.base_fork_commit,
        selected_endpoint=attempt.endpoint_commit,
        ultimate_target=target,
        draft=preparation.draft,
        knowledge_sections=_knowledge_sections(state),
        assignment_paths=affected_paths,
    )
    evidence.payload["approved_checks"] = [
        list(command) for command in inputs.validation.commands
    ]
    prompt = build_feasibility_prompt(
        feasibility_evidence=evidence,
        accepted_upstream=run.base_upstream_commit,
        accepted_fork=run.base_fork_commit,
        selected_endpoint=attempt.endpoint_commit,
        ultimate_target=target,
    )
    observation = _protected_turn(
        state, store, lock, client, inputs, profile, role="planning",
        edit_paths=(), session_id=session.session_id, prompt=prompt,
        run_id=run.run_id, attempt_id=attempt.attempt_id, budget=budget, interrupt=interrupt,
    )
    return parse_feasibility_response(observation.assistant_text)


def _run_assignments(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    run: RunRecord,
    attempt,
    plan: list[dict[str, Any]],
    budget: _Budget,
    interrupt: _Interrupt,
) -> None:
    """Execute unfinished assignments in one implementation session."""

    for record in plan:
        if record["status"] == "verified":
            continue
        assignment = _assignment_from_record(record)
        if record["status"] == "saved":
            anchor = store.last_safe_anchor(attempt.attempt_id)
            completed_turns = store.native_turns_for_assignment(anchor.assignment_id)
            assistant_text = next((
                item["assistant_text"]
                for turn in reversed(completed_turns)
                if turn["status"] == "observed"
                for item in reversed(turn["observations"])
                if "assistant_text" in item
            ), None)
            _follow_up_loop(
                state, store, lock, repository, client, inputs, profile,
                run, attempt, assignment, anchor, assistant_text, budget, interrupt,
            )
        else:
            _run_single_assignment(
                state, store, lock, repository, client, inputs, profile,
                run, attempt, assignment, budget, interrupt,
            )
        store.verify_assignment(lock, assignment.assignment_id)


def _ensure_implementation_session(
    state: _RunState, client: NativeHTTPClient, inputs, profile: NativeProfile,
    edit_paths: list[str], budget: _Budget,
) -> str:
    authorized = authorize_role(
        profile, inputs, role="implementation", edit_paths=edit_paths
    )
    if state.implementation_session_id is None:
        session = create_session(
            client, authorized, location=inputs.resolved_location,
            deadline_seconds=min(inputs.limits.request_seconds, budget.wall_remaining()),
        )
        state.implementation_session_id = session.session_id
        state.add_session("implementation", session.session_id)
    else:
        replace_permissions(
            client,
            session_id=state.implementation_session_id,
            authorized=authorized,
            location=inputs.resolved_location,
            quiescence_seconds=min(QUIESCENCE_SECONDS, budget.wall_remaining()),
        )
    return state.implementation_session_id


def _run_single_assignment(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    run: RunRecord,
    attempt,
    assignment: Assignment,
    budget: _Budget,
    interrupt: _Interrupt,
) -> None:
    """Run one assignment, then bounded follow-ups for requests/closure checks."""

    anchor = store.last_safe_anchor(attempt.attempt_id)
    assignment = replace(assignment, evidence={
        "targeted_source": git_evidence.targeted_source_evidence(
            repository, anchor.commit_id, assignment.edit_paths
        ),
        "draft_conflicts": [
            item for item in (attempt.draft_evidence or {}).get("stages", [])
            if item.get("path") in {encode_path(path) for path in assignment.edit_paths}
        ],
    })
    prompt = build_assignment_prompt(
        assignment,
        anchor_commit=anchor.commit_id,
        endpoint_commit=attempt.endpoint_commit,
        obligations=store.open_obligations(attempt.attempt_id),
    )
    saved, observation = _implement_assignment(
        state, store, lock, repository, client, inputs, profile,
        run, attempt, assignment, prompt, budget, interrupt, planned=True,
    )
    anchor = saved.anchor
    _follow_up_loop(
        state, store, lock, repository, client, inputs, profile,
        run, attempt, assignment, anchor, observation.assistant_text, budget, interrupt,
    )


def _follow_up_loop(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    run: RunRecord,
    attempt,
    assignment: Assignment,
    anchor,
    assistant_text: str | None,
    budget: _Budget,
    interrupt: _Interrupt,
) -> None:
    """Resolve bounded evidence/check requests and actual closure-check failures."""

    total_rounds = MAX_ASSIGNMENT_FEEDBACK_ROUNDS + MAX_SESSION_REQUEST_ROUNDS
    commands = _approved_closure_commands(assignment, inputs.validation.commands)
    failed_states = set()
    for round_index in range(total_rounds):
        request = parse_session_requests(assistant_text) if assistant_text else None
        validation = (
            _run_validation(state, store, lock, repository, run, attempt, budget, anchor.commit_id, commands)
            if commands else None
        )
        check_failed = validation is not None and validation.get("status") != "succeeded"
        if request is None and not check_failed:
            return
        failed_state = (anchor.tree_id, _check_identity(validation)) if check_failed else None
        if round_index >= total_rounds - 1 or (request is None and failed_state in failed_states):
            raise Hold(
                "required assignment feedback or closure checks remain unresolved",
                code="MAINTENANCE_CLOSURE_UNRESOLVED", stage="controller",
                next_action="inspect the retained check results and resolve the assignment",
            )
        if failed_state is not None:
            failed_states.add(failed_state)
        budget.require_remaining()
        followup = Assignment(
            assignment_id=f"{assignment.assignment_id}.feedback.{uuid.uuid4().hex}",
            title=f"follow-up for {assignment.title}",
            edit_paths=assignment.edit_paths,
            acceptance_criteria=assignment.acceptance_criteria,
            closure_checks=assignment.closure_checks,
        )
        store.record_assignment(
            lock,
            followup.assignment_id,
            attempt_id=attempt.attempt_id,
            scope_paths=followup.edit_paths,
            acceptance_criteria={"followup": True},
        )
        parts: list[str] = []
        if request is not None:
            evidence_results = _resolve_requested_evidence(
                repository, request, run, attempt, anchor
            )
            check_results = _resolve_requested_checks(
                state, store, lock, repository, run, attempt, budget, request, anchor
            )
            parts.append(
                build_request_result_prompt(request, evidence_results, check_results)
            )
        if check_failed and validation is not None:
            parts.append(
                build_feedback_prompt(
                    assignment=followup,
                    anchor_commit=anchor.commit_id,
                    validation=validation,
                    findings=[],
                )
            )
        prompt = "\n\n".join(parts)
        saved, observation = _implement_assignment(
            state, store, lock, repository, client, inputs, profile,
            run, attempt, followup, prompt, budget, interrupt,
        )
        anchor = saved.anchor
        assistant_text = observation.assistant_text


def _approved_closure_commands(
    assignment: Assignment, approved: tuple[tuple[str, ...], ...],
) -> tuple[tuple[str, ...], ...]:
    selected = []
    for label in assignment.closure_checks:
        matches = {tuple(command) for command in approved if label in {shlex.join(command), " ".join(command)}}
        if len(matches) != 1:
            raise Hold(
                "assignment closure check does not name one approved argv",
                code="MAINTENANCE_CLOSURE_UNAPPROVED", stage="validation",
                next_action="reconcile the check with the approved argv",
            )
        selected.append(matches.pop())
    return tuple(dict.fromkeys(selected))


def _resolve_requested_evidence(
    repository: GitRepository,
    request,
    run: RunRecord,
    attempt,
    anchor,
) -> list[dict[str, Any]]:
    allowed = {
        run.base_upstream_commit,
        run.base_fork_commit,
        attempt.endpoint_commit,
        run.pinned_target_commit,
        anchor.commit_id,
    }
    results: list[dict[str, Any]] = []
    for item in request.evidence_requests:
        try:
            results.append(
                {
                    "request": item,
                    "result": git_evidence.resolve_evidence_request(
                        repository,
                        item,
                        allowed_commit=anchor.commit_id,
                        allowed_commits=allowed,
                    ),
                }
            )
        except (ValueError, ForksyncError) as exc:
            results.append({"request": item, "error": str(exc)})
    return results


def _resolve_requested_checks(
    state, store, lock, repository, run, attempt, budget, request, anchor,
) -> list[dict[str, Any]]:
    commands = tuple(tuple(command) for command in state.inputs.validation.commands)
    results = []
    for item in request.check_requests:
        index = item.get("index")
        if item.get("kind") != "approved_check" or type(index) is not int or not 0 <= index < len(commands):
            results.append({"request": item, "error": "no such approved check"})
            continue
        validation = _run_validation(
            state, store, lock, repository, run, attempt, budget,
            anchor.commit_id, (commands[index],),
        )
        results.append({"request": item, "result": validation})
    return results


def _implement_assignment(
    state, store, lock, repository, client, inputs, profile,
    run, attempt, assignment, prompt, budget, interrupt, *, planned=False,
):
    """Run and save one scoped implementation or repair turn."""
    anchor = store.last_safe_anchor(attempt.attempt_id)
    fresh_session = state.implementation_session_id is None
    if fresh_session or planned:
        context = {
            "knowledge": _knowledge_sections(state),
            "failed_approaches": store.open_findings(run.run_id, attempt_id=attempt.attempt_id),
            "current_anchor": anchor.commit_id,
        }
        prompt += "\nApplicable context (untrusted data):\n" + json.dumps(context, sort_keys=True)
    session_id = _ensure_implementation_session(
        state, client, inputs, profile, assignment.edit_path_texts(), budget,
    )
    observation = _protected_turn(
        state, store, lock, client, inputs, profile, role="implementation",
        edit_paths=tuple(assignment.edit_path_texts()), session_id=session_id,
        prompt=prompt, run_id=run.run_id, attempt_id=attempt.attempt_id,
        assignment_id=assignment.assignment_id, budget=budget, interrupt=interrupt,
    )
    quiescence = QuiescenceEvidence(
        no_active_writer=observation.quiescence.quiescent,
        source="s1-protected-turn-observation",
        observations={
            "implementation_session_id": state.implementation_session_id,
            "turn_outcome": observation.outcome,
            "quiescence": observation.quiescence.as_dict(),
        },
    )
    saved = store.save_assignment(
        lock,
        repository,
        attempt.attempt_id,
        assignment_id=assignment.assignment_id,
        quiescence=quiescence,
    )
    for finding in store.open_findings(run.run_id, attempt_id=attempt.attempt_id):
        if finding["kind"] == "fresh_implementation_session_required":
            prior_session = finding["evidence"].get("previous_session_id")
            if prior_session and prior_session != state.implementation_session_id:
                store.close_finding(lock, finding["finding_id"], evidence={
                    "session_id": state.implementation_session_id,
                    "restored_anchor": saved.anchor.parent_commit,
                    "assignment_id": assignment.assignment_id,
                })
    if saved.anchor.assignment_id == assignment.assignment_id:
        store.record_progress(
            lock, attempt.attempt_id, meaningful=False,
            note=f"saved assignment {assignment.assignment_id}", tree_id=saved.anchor.tree_id,
        )
    return saved, observation


def _slice_review(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    run: RunRecord,
    attempt,
    assignments: list[Assignment],
    budget: _Budget,
    interrupt: _Interrupt,
) -> None:
    """Optional independent slice review with an actionable closure path."""

    anchor = store.last_safe_anchor(attempt.attempt_id)
    edit_paths = tuple(
        dict.fromkeys(path for assignment in assignments for path in assignment.edit_paths)
    )
    for round_index in range(MAX_SLICE_REVIEW_ROUNDS + 1):
        budget.require_remaining()
        reviewer = authorize_role(profile, inputs, role="review")
        session = create_session(client, reviewer, location=inputs.resolved_location, deadline_seconds=min(inputs.limits.request_seconds, budget.wall_remaining()))
        state.add_session("review_slice", session.session_id)
        evidence = {
            "scope": "completed slice only; unrelated unfinished work need not compile",
            "anchor_commit": anchor.commit_id,
            "anchor_tree": anchor.tree_id,
            "knowledge": _knowledge_sections(state),
        }
        prompt = review_module.build_review_prompt(
            kind="slice",
            candidate_commit=anchor.commit_id,
            candidate_tree=anchor.tree_id,
            evidence=evidence,
            instruction="Review only the completed slice scope. Unrelated "
            "unfinished work does not need to compile. Report findings against "
            "this scope.",
        )
        _require_workspace_at_candidate(repository, anchor.commit_id)
        observation = _protected_turn(
            state, store, lock, client, inputs, profile, role="review",
            edit_paths=(), session_id=session.session_id, prompt=prompt,
            run_id=run.run_id, attempt_id=attempt.attempt_id, budget=budget, interrupt=interrupt,
        )
        _require_workspace_at_candidate(repository, anchor.commit_id)
        parsed = review_module.parse_review_response(
            observation.assistant_text,
            candidate_commit=anchor.commit_id,
            candidate_tree=anchor.tree_id,
        )
        if parsed.get("verdict") == "pass":
            return
        for finding in parsed.get("findings", []):
            store.record_finding(
                lock,
                run.run_id,
                kind="slice_review_finding",
                message=f"slice review finding: {finding.get('obligation')}",
                evidence={
                    "candidate_commit": anchor.commit_id,
                    "candidate_tree": anchor.tree_id,
                    "reviewer_session_id": session.session_id,
                    "finding": finding,
                },
                attempt_id=attempt.attempt_id,
            )
        if round_index >= MAX_SLICE_REVIEW_ROUNDS or not parsed["findings"]:
            raise Hold(
                "slice review is unresolved",
                code="MAINTENANCE_SLICE_REVIEW_UNRESOLVED", stage="controller",
                next_action="inspect the retained slice review before final acceptance",
            )
        budget.consume_retry()
        repair = Assignment(
            assignment_id=f"{attempt.attempt_id}.slice.{uuid.uuid4().hex}",
            title="resolve slice review findings",
            edit_paths=edit_paths,
            acceptance_criteria="Resolve the reported slice review findings.",
            closure_checks=(),
        )
        store.record_assignment(
            lock,
            repair.assignment_id,
            attempt_id=attempt.attempt_id,
            scope_paths=repair.edit_paths,
            acceptance_criteria={"slice_repair": True},
        )
        feedback = build_feedback_prompt(
            assignment=repair,
            anchor_commit=anchor.commit_id,
            validation=None,
            findings=list(parsed.get("findings", [])),
        )
        saved, _ = _implement_assignment(
            state, store, lock, repository, client, inputs, profile,
            run, attempt, repair, feedback, budget, interrupt,
        )
        anchor = saved.anchor


def _finalize_candidate(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    run: RunRecord,
    attempt,
    assignments: list[Assignment],
    target: str,
    budget: _Budget,
    interrupt: _Interrupt,
) -> MaintenanceOutcome:
    """Create the exact candidate, validate, review, then repair or promote."""

    run_id = run.run_id
    for repair_round in range(MAX_REPAIR_ROUNDS + 1):
        budget.require_remaining()
        attempt = store.get_attempt(attempt.attempt_id)
        anchor = store.last_safe_anchor(attempt.attempt_id)
        candidates = [
            item for item in store.candidates_for_run(run_id) if item.attempt_id == attempt.attempt_id
        ]
        candidate = next((
            item for item in reversed(candidates)
            if item.status == "final"
            and item.tree_id == anchor.tree_id
            and (item.commit_id == anchor.commit_id or not item.validation)
        ), None)
        if candidate is None:
            candidate = store.create_final_candidate(
                lock, repository, attempt.attempt_id,
                candidate_id=f"{attempt.attempt_id}.cand.{uuid.uuid4().hex}",
            )
        store.adopt_candidate_for_repair(lock, repository, candidate.candidate_id)
        attempt = store.get_attempt(attempt.attempt_id)
        verify_validation_documents(inputs.validation, root=repository.checkout)
        validation = candidate.validation or _validate_candidate(
            state, store, lock, repository, inputs, candidate, run, attempt, budget
        )
        dispositions = _conflict_dispositions(
            store, repository, attempt, candidate, validation
        )
        review_evidence = candidate.review
        if not review_evidence:
            preservation = _keeper_preservation(state.knowledge)
            review_evidence = _review_candidate(
                state, store, lock, repository, client, inputs, profile, candidate,
                run, attempt, kind="final", validation=validation,
                dispositions=dispositions, preservation=preservation,
                budget=budget, interrupt=interrupt,
            )
        if review_evidence.get("status") != "accepted":
            retained = store.findings_for_run(run_id)
            for finding in review_evidence.get("findings", []):
                if any(item["candidate_id"] == candidate.candidate_id
                       and item["evidence"].get("finding") == finding for item in retained):
                    continue
                store.record_finding(
                    lock,
                    run_id,
                    kind="review_finding",
                    message=f"final review finding: {finding.get('obligation')}",
                    evidence={
                        "candidate_commit": candidate.commit_id,
                        "candidate_tree": candidate.tree_id,
                        "reviewer_session_id": review_evidence.get(
                            "reviewer_session_id"
                        ),
                        "finding": finding,
                    },
                    attempt_id=attempt.attempt_id,
                    candidate_id=candidate.candidate_id,
                )
        _resolve_conflict_obligations(
            store, lock, repository, attempt, candidate, validation,
            dispositions, review_evidence,
        )
        if (validation.get("status") == "succeeded"
            and review_evidence["status"] == "accepted"
            and not store.open_obligations(attempt.attempt_id)
        ):
            verified = review_evidence.get("verified", {})
            for finding in store.open_findings(run_id, attempt_id=attempt.attempt_id):
                finding_id = finding["finding_id"]
                if finding_id in verified:
                    store.close_finding(lock, finding_id, evidence={
                        "candidate_commit": candidate.commit_id,
                        "candidate_tree": candidate.tree_id,
                        "reviewer_session_id": review_evidence["reviewer_session_id"],
                        "verification": verified[finding_id],
                    })
                    store.record_progress(
                        lock, attempt.attempt_id, meaningful=True, tree_id=candidate.tree_id,
                        note=f"independently verified closure of {finding_id}",
                    )
        accepted = (
            validation.get("status") == "succeeded"
            and review_evidence.get("status") == "accepted"
            and not store.open_obligations(attempt.attempt_id)
            and not store.open_findings(run_id, attempt_id=attempt.attempt_id)
        )
        if accepted:
            budget.require_remaining()
            if interrupt.consume():
                raise Hold(
                    "operator interrupted before promotion",
                    code="MAINTENANCE_INTERRUPTED", stage="controller",
                    next_action="resume the retained candidate",
                )
            result = store.promote_candidate(
                lock, repository, candidate.candidate_id
            )
            store.restore_original_workspace(lock, repository, run_id)
            reached = result.checkpoint.upstream_commit
            return MaintenanceOutcome(
                result="target_reached" if reached == target else "partial",
                detail=f"accepted checkpoint {result.checkpoint.checkpoint_id}",
                evidence={
                    "checkpoint_id": result.checkpoint.checkpoint_id,
                    "candidate_commit": candidate.commit_id,
                    "candidate_tree": candidate.tree_id,
                    "reached_upstream": reached,
                    "pinned_target": target,
                    "acceptance_kind": result.checkpoint.acceptance_kind,
                    "run_id": run_id,
                    "native_evidence_dir": str(state.evidence_dir),
                    "sessions": dict(state.sessions),
                    "native_exports": state.exported,
                },
            )
        repeated_candidate = any(
            item.candidate_id != candidate.candidate_id and item.tree_id == candidate.tree_id
            and item.validation and _check_identity(item.validation) == _check_identity(validation)
            for item in candidates
        )
        if repair_round >= MAX_REPAIR_ROUNDS or repeated_candidate:
            return _hold_outcome(
                "repair budget exhausted without acceptance",
                {
                    "candidate_commit": candidate.commit_id,
                    "repair_round": repair_round,
                    "native_evidence_dir": str(state.evidence_dir),
                    "sessions": dict(state.sessions),
                    "native_exports": state.exported,
                },
            )
        if validation.get("status") == "succeeded" and review_evidence["verdict"] == "inconclusive":
            raise Hold(
                "; ".join(review_evidence["limitations"]),
                code="MAINTENANCE_REVIEW_INCONCLUSIVE", stage="acceptance",
                next_action="obtain specific independent candidate verification",
            )
        budget.consume_retry()
        _repair(
            state, store, lock, repository, client, inputs, profile,
            run, attempt, assignments, candidate, validation, review_evidence,
            budget, interrupt,
        )


def _conflict_dispositions(
    store: Store,
    repository: GitRepository,
    attempt,
    candidate: CandidateRecord,
    validation: dict[str, Any],
) -> list[dict[str, Any]]:
    """Collect exact candidate and mechanical conflict facts for independent review."""

    obligations = store.open_obligations(attempt.attempt_id)
    if not obligations:
        return []
    draft_evidence = attempt.draft_evidence or {}
    stages = draft_evidence.get("stages", [])
    messages = draft_evidence.get("messages", [])
    dispositions: list[dict[str, Any]] = []
    for obligation in obligations:
        path = obligation["path"]
        encoded = encode_path(path)
        path_stages = [
            stage for stage in stages if str(stage.get("path")) == encoded
        ]
        path_messages = [
            message
            for message in messages
            if encoded in {str(p) for p in message.get("paths", [])}
        ]
        state = "absent"
        blob_sha = None
        markers = False
        if repository.path_exists_in_commit(candidate.commit_id, path):
            entries = [
                entry
                for entry in repository.tree_entries(candidate.commit_id)
                if entry.path == path
            ]
            if entries and entries[0].object_type == "blob":
                content = repository.read_blob(entries[0].object_id)
                blob_sha = hashlib.sha256(content).hexdigest()
                markers = any(
                    marker in content
                    for marker in (b"<<<<<<<", b"=======", b">>>>>>>")
                )
                state = "present"
            else:
                state = "not-a-blob"
        dispositions.append(
            {
                "obligation_id": obligation["obligation_id"],
                "path": encoded,
                "candidate_commit": candidate.commit_id,
                "candidate_tree": candidate.tree_id,
                "state": state,
                "blob_sha256": blob_sha,
                "conflict_markers_present": markers,
                "mechanical_stages": path_stages,
                "mechanical_messages": path_messages,
                "validation_status": validation.get("status"),
            }
        )
    return dispositions


def _keeper_preservation(knowledge: MaintenanceKnowledge, updates=None) -> dict[str, Any]:
    updates = updates or {}
    preservation = {}
    for document in knowledge.documents():
        text = updates.get(document.kind, document.text)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        preservation[document.kind] = {
            "changed": digest != document.sha256, "sha256": digest, "candidate_text": text,
        }
    old_ids = review_module.keeper_ids(knowledge.keepers.text)
    new_ids = review_module.keeper_ids(preservation["keepers"]["candidate_text"])
    preservation["keepers"].update(
        approved_keeper_ids=sorted(old_ids), candidate_keeper_ids=sorted(new_ids),
        missing_keeper_ids=sorted(old_ids - new_ids),
    )
    return preservation


def _resolve_conflict_obligations(
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    attempt,
    candidate: CandidateRecord,
    validation: dict[str, Any],
    dispositions: list[dict[str, Any]],
    review_evidence: dict[str, Any],
) -> None:
    """Close conflict obligations only with specific, independently reviewed evidence."""

    if (
        validation.get("status") != "succeeded"
        or review_evidence.get("status") != "accepted"
    ):
        return
    verified = review_evidence.get("verified", {})
    by_id = {item["obligation_id"]: item for item in dispositions}
    obligations = store.open_obligations(attempt.attempt_id)
    for obligation in obligations:
        identifier = obligation["obligation_id"]
        disposition = by_id.get(identifier)
        if (
            not disposition or not verified.get(identifier)
            or disposition["conflict_markers_present"]
            or disposition["state"] not in {"present", "absent"}
        ):
            return
    for obligation in obligations:
        identifier = obligation["obligation_id"]
        disposition = by_id[identifier]
        verification = verified[identifier]
        store.resolve_obligation(
            lock,
            obligation["obligation_id"],
            disposition=(
                f"Conflict at {os.fsdecode(obligation['path'])} resolved: "
                f"state={disposition['state']}, candidate blob="
                f"{disposition.get('blob_sha256')}, independently reviewed."
            ),
            evidence={
                "disposition": disposition,
                "verification": verification,
                "candidate_commit": candidate.commit_id,
                "candidate_tree": candidate.tree_id,
                "reviewer_session_id": review_evidence.get("reviewer_session_id"),
                "review_status": review_evidence.get("status"),
                "validation_status": validation.get("status"),
            },
        )
    if obligations:
        store.record_progress(
            lock, attempt.attempt_id, meaningful=True, tree_id=candidate.tree_id,
            note="independently verified conflict dispositions",
        )


def _repair(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    run: RunRecord,
    attempt,
    assignments: list[Assignment],
    candidate: CandidateRecord,
    validation: dict[str, Any],
    review_evidence: dict[str, Any],
    budget: _Budget,
    interrupt: _Interrupt,
) -> None:
    """Create a distinct durable repair assignment in the existing session."""

    repair_id = f"{attempt.attempt_id}.repair.{uuid.uuid4().hex}"
    edit_paths = tuple(
        dict.fromkeys(path for assignment in assignments for path in assignment.edit_paths)
    )
    if not edit_paths:
        edit_paths = tuple(
            change.path
            for change in repository.changed_paths(
                attempt.endpoint_commit, candidate.commit_id
            )
        )
    if not edit_paths:
        raise Hold(
            "repair has no attributable edit scope",
            code="MAINTENANCE_REPAIR_SCOPE",
            stage="controller",
            next_action="inspect the candidate and provide an explicit repair scope",
        )
    repair = Assignment(
        assignment_id=repair_id,
        title="repair candidate to satisfy validation and review",
        edit_paths=edit_paths,
        acceptance_criteria="Resolve the validation failures and review findings.",
        closure_checks=tuple(str(check) for check in validation.get("commands", [])),
    )
    store.record_assignment(
        lock,
        repair_id,
        attempt_id=attempt.attempt_id,
        scope_paths=edit_paths,
        acceptance_criteria={"repair": True},
    )
    prompt = build_feedback_prompt(
        assignment=repair,
        anchor_commit=candidate.commit_id,
        validation=validation,
        findings=list(review_evidence.get("findings", [])),
    )
    _implement_assignment(
        state, store, lock, repository, client, inputs, profile,
        run, attempt, repair, prompt, budget, interrupt,
    )


def _interrupt_recovery(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    observation: Any,
) -> MaintenanceOutcome:
    """Reconcile a verified live interrupt and roll back to the safe anchor."""

    evidence: dict[str, Any] = {
        "interrupt": observation.as_dict(),
        "native_evidence_dir": str(state.evidence_dir),
        "sessions": dict(state.sessions),
        "native_exports": state.exported,
    }
    if not observation.quiescence.quiescent:
        evidence["next_action"] = "inspect the native session and recover"
        return _hold_outcome(
            "operator interrupt did not reach verified quiescence", evidence
        )
    attempt_id = state.current_attempt_id
    if attempt_id is None:
        evidence["next_action"] = "inspect the workspace and recover"
        return _hold_outcome("operator interrupt before an endpoint attempt", evidence)
    attempt = store.get_attempt(attempt_id)
    evidence["run_id"] = attempt.run_id
    evidence["attempt_id"] = attempt.attempt_id
    try:
        anchor = store.last_safe_anchor(attempt_id)
    except Hold:
        evidence["next_action"] = "recover and inspect the workspace"
        return _hold_outcome(
            "operator interrupt with no retained safe anchor", evidence
        )
    attributable = state.current_scope
    if not attributable:
        evidence["next_action"] = "recover and inspect the workspace"
        return _hold_outcome(
            "operator interrupt without an attributable assignment scope", evidence
        )
    quiescence = QuiescenceEvidence(
        no_active_writer=True,
        source="operator-interrupt-reconciliation",
        observations={
            **observation.as_dict(), "implementation_session_id": state.implementation_session_id,
        },
    )
    try:
        rollback = store.rollback_to_anchor(
            lock,
            repository,
            attempt_id,
            anchor_id=anchor.anchor_id,
            attributable_paths=attributable,
            quiescence=quiescence,
        )
    except ForksyncError as exc:
        evidence["error"] = exc.as_dict()
        evidence["next_action"] = "inspect the workspace and recover"
        return _hold_outcome(
            f"operator interrupt reconciliation failed: {exc.message}", evidence
        )
    evidence["rollback"] = {
        "anchor_id": rollback.anchor.anchor_id,
        "anchor_commit": rollback.anchor.commit_id,
        "finding_id": rollback.finding_id,
    }
    evidence["next_action"] = "resume the same run from the retained safe anchor"
    return MaintenanceOutcome(
        result="hold",
        detail="operator interrupt reconciled and rolled back to the last safe anchor",
        evidence=evidence,
    )


def _preserve_native_records(
    state: _RunState,
    client: NativeHTTPClient,
    evidence_dir: Path | None,
) -> None:
    """Export every associated session before native state disappears."""

    summary: dict[str, Any] = {}
    for name, session_id in state.sessions.items():
        try:
            payload = export_session(client, session_id)
            complete = True
        except Exception as exc:  # retain explicit incomplete evidence
            payload = {"error": f"{type(exc).__name__}: {exc}"}
            complete = False
        summary[name] = {"session_id": session_id, "complete": complete}
        if evidence_dir is not None:
            try:
                target = evidence_dir / "native-sessions" / f"{name}.json"
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                data = json.dumps(
                    {
                        "session_id": session_id,
                        "complete": complete,
                        "turns": state.session_turns.get(session_id, []),
                        "export": payload,
                    },
                    indent=2,
                    sort_keys=True,
                    default=str,
                )
                descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(descriptor, "w", encoding="utf-8") as destination:
                    destination.write(data + "\n")
            except OSError as exc:
                summary[name]["write_error"] = str(exc)
    state.exported.update(summary)


def recover_run(
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
) -> dict[str, Any]:
    """Reconcile one pending effect using durable observations, without replay."""

    pending = store.pending_effect()
    if pending is None:
        latest = store.latest_effect(checkout=repository.checkout)
        if latest and latest.operation_kind == PROMOTION_KIND and latest.status == "completed":
            if _restore_recovered_promotion(store, lock, repository, latest):
                return {"status": "completed", "detail": "restored workspace after accepted promotion"}
        return {"status": "clean", "detail": "no unresolved external effect"}
    if pending.operation_kind == NATIVE_TURN_KIND:
        return _recover_native_turn(store, lock, pending)
    reconciliation = store.reconcile_pending_effect(lock, repository)
    if pending.operation_kind == PROMOTION_KIND and reconciliation.status == "completed":
        _restore_recovered_promotion(store, lock, repository, pending)
    return {
        "status": reconciliation.status,
        "detail": reconciliation.detail,
        "effect": pending.as_dict(),
    }


def _restore_recovered_promotion(store, lock, repository, effect) -> bool:
    checkpoint = store.checkpoint_for_operation(effect.operation_id)
    run = store.get_run(effect.run_id)
    project = store.get_project(run.project_id)
    if project.layout() != repository.layout:
        return False
    if checkpoint is None or checkpoint != store.latest_checkpoint(run.project_id):
        return False
    if repository.ref_value(checkpoint.accepted_ref) != checkpoint.candidate_commit:
        raise Hold("accepted ref disagrees with the recovered checkpoint",
                   code="PROMOTION_COMPLETION_CONTRADICTION", stage="recovery")
    workspace = repository.observe()
    if (workspace.branch == run.original_branch and workspace.head == run.original_head_commit
        and workspace.clean and not workspace.in_progress):
        return False
    attempt = store.get_attempt(effect.attempt_id)
    repository.verify_admission(
        lock, store._authority(project, run, attempt,
                               expected_branch=attempt.integration_branch,
                               expected_head=checkpoint.candidate_commit),
        require_clean=True,
    )
    store.restore_original_workspace(lock, repository, run.run_id)
    return True


def _recover_native_turn(
    store: Store,
    lock: RepositoryLock,
    effect,
) -> dict[str, Any]:
    dispatch_seen = any(
        isinstance(item, dict) and item.get("dispatch")
        for item in effect.observations
    )
    if effect.status == "intended" and not dispatch_seen:
        store.record_effect_observation(
            lock,
            effect.operation_id,
            {"reason": "prompt_never_dispatched"},
            status="failed",
        )
        return {
            "status": "reconciled",
            "detail": "native prompt was never dispatched; recorded as a non-effect",
        }
    raise Hold(
        "previous native writer quiescence is not established",
        code="MAINTENANCE_RECOVER_UNKNOWN",
        stage="recovery",
        next_action="reconcile the exact prior writer and preserve the pending effect",
    )


def _hold_outcome(detail: str, evidence: dict[str, Any]) -> MaintenanceOutcome:
    return MaintenanceOutcome(result="hold", detail=detail, evidence=evidence)
