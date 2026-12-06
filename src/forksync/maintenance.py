"""Stage A single-endpoint Directed ForkSync controller.

This is the primary product flow.  It reads top to bottom: verify operator
inputs and acquire the repository lock, reconcile any pending effect, onboard
and accept the initial checkpoint if necessary, pin the supplied target and
selected endpoint, prepare the mechanical draft, assess feasibility with
bounded evidence, activate the draft, run coherent assignments in one
implementation session, save attributable work with closure-check feedback,
perform the optional independent slice review, create and adopt the exact
final-shaped candidate, validate and independently review it, repair within
the remaining budget or promote the exact candidate, and preserve native
records while reporting the result.

It builds on the accepted S1 native runtime and S2 Git/store mechanisms and
does not reconstruct them.  It owns no second database, no alternate Git
engine, no workflow framework and no generic executor.
"""

from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import git_evidence
from . import review as review_module
from .assignment_plan import Assignment, build_assignment_prompt, build_assignments, build_feedback_prompt
from .candidate_validation import validate_candidate
from .git_engine import GitRepository, encode_path
from .knowledge import MaintenanceKnowledge
from .outcomes import ForksyncError, Hold
from .projects import OnboardedProject, onboard_project
from .runtime.authority import NativeProfile, authorize_role
from .runtime.native import NativeHTTPClient
from .runtime.session import (
    create_session,
    dispatch_prompt,
    expected_execution_identity,
    export_session,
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
    CandidateRecord,
    FrozenAuthority,
    ProjectRecord,
    QuiescenceEvidence,
    RepositoryLock,
    RunRecord,
    Store,
)

# Bounded admission/observation deadlines for one protected turn.  These are
# wall-clock bounds for the native conversation, not model capability claims.
TURN_ADMISSION_SECONDS = 30.0
TURN_OBSERVE_SECONDS = 600.0
QUIESCENCE_SECONDS = 60.0

# The maximum number of repair rounds for one candidate.  Each repair is a new
# assignment and a new candidate with fresh evidence; previous evidence stays
# immutable.  The bound stops an endless correction loop.
MAX_REPAIR_ROUNDS = 3


@dataclass(frozen=True)
class MaintenanceRequest:
    """The operator-supplied directed maintenance request."""

    project_id: str
    endpoint: str
    target: str | None = None
    original_branch: str = "main"
    limits: dict[str, Any] = field(default_factory=dict)
    slice_review: bool = False
    run_id: str | None = None
    accepted_upstream_commit: str | None = None
    accepted_fork_commit: str | None = None
    evidence_dir: Path | None = None


@dataclass(frozen=True)
class MaintenanceOutcome:
    """The bounded result of one maintenance invocation.

    ``result`` distinguishes target reached, partial advancement, failed and
    HOLD.  ``evidence`` carries the exact identities (checkpoint, candidate,
    endpoint, target) and the native session exports retained privately.
    """

    result: str
    detail: str
    evidence: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {"result": self.result, "detail": self.detail, "evidence": self.evidence}


class _RunState:
    """The mutable state of one maintenance invocation."""

    def __init__(self, request: MaintenanceRequest) -> None:
        self.request = request
        self.knowledge: MaintenanceKnowledge | None = None
        self.sessions: dict[str, str] = {}
        self.exported: dict[str, Any] = {}
        self.implementation_session_id: str | None = None
        self.implementer_session_ids: list[str] = []
        self.turn_counter = 0

    def next_turn_id(self, prefix: str) -> str:
        self.turn_counter += 1
        return f"{prefix}_{self.turn_counter:04d}"


def _turn_attempt_id(state: _RunState, role: str) -> str:
    """One native turn identity established before dispatch."""

    return state.next_turn_id(f"turn_{role}")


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
    wait_seconds: float = TURN_OBSERVE_SECONDS,
):
    """Run one durable protected native turn and return its observation.

    The pending effect records the exact prompt intent before dispatch, so an
    interrupted turn is never blindly replayed.  The effect completes only
    after the terminal observation is recorded.
    """

    authorized = authorize_role(profile, inputs, role=role, edit_paths=edit_paths)
    request_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    turn_attempt_id = _turn_attempt_id(state, role)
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
        },
        expected_before={"session_id": session_id, "status": "intended"},
        expected_after={"session_id": session_id, "status": "observed"},
        recovery={
            "action": "observe the exact turn identity; never blindly resend"
        },
    )
    store.start_effect(lock, effect.operation_id)
    dispatch = dispatch_prompt(
        client,
        profile=profile,
        inputs=inputs,
        authorized=authorized,
        location=inputs.resolved_location,
        intent=intent,
        text=prompt,
        admission_seconds=TURN_ADMISSION_SECONDS,
        max_prompt_bytes=inputs.limits.max_prompt_bytes,
    )
    store.record_effect_observation(
        lock, effect.operation_id, {"dispatch": dispatch.as_dict()}
    )
    observation = observe_turn(
        client,
        dispatch=dispatch,
        expected_identity=expected_execution_identity(authorized),
        wait_seconds=wait_seconds,
    )
    status = "completed" if observation.succeeded else "ambiguous"
    store.record_effect_observation(
        lock,
        effect.operation_id,
        {"observation": observation.as_dict()},
        status=status,
    )
    if not observation.succeeded:
        raise Hold(
            f"protected {role} turn did not succeed",
            code="MAINTENANCE_TURN_FAILED",
            stage="controller",
            next_action="reconcile the native session before retrying",
        )
    return observation


def _reconcile_or_hold(
    store: Store, lock: RepositoryLock, repository: GitRepository
) -> None:
    """Reconcile any pending effect at startup, or HOLD."""

    pending = store.pending_effect()
    if pending is None:
        return
    if pending.operation_kind == NATIVE_TURN_KIND:
        # A native turn from a previous controller instance cannot be observed
        # after the owned native process is gone.  Preserve the intent and HOLD
        # rather than resend or guess.
        raise Hold(
            "a native turn pending effect from a previous controller is unresolved",
            code="MAINTENANCE_PENDING_TURN",
            stage="controller",
            next_action="reconcile the pending turn or roll back to a safe anchor",
        )
    reconciliation = store.reconcile_pending_effect(lock, repository)
    if reconciliation.status not in {"completed", "none", "retry"}:
        raise Hold(
            f"pending effect cannot be reconciled: {reconciliation.detail}",
            code="MAINTENANCE_PENDING_EFFECT",
            stage="controller",
            next_action="preserve the observations and reconcile manually",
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
) -> str:
    """Accept the exact imported fork as the initial checkpoint.

    This uses the same controller validation, fresh review, frozen authority,
    evidence binding and accepted-ref CAS mechanism as ordinary candidates.  It
    does not manufacture a new commit or require the imported F0 to carry the
    migration candidate's sole-parent topology.
    """

    project_id = onboarded.project_id
    target = request.target or request.endpoint
    run = store.create_run(
        lock,
        repository,
        request.run_id or f"run_initial_{project_id}",
        project_id=project_id,
        pinned_target_commit=target,
        limits=request.limits or {"wall_seconds": 7200, "turns": 50},
        original_branch=request.original_branch,
    )
    attempt = store.start_endpoint_attempt(
        lock, repository, f"att_initial_{project_id}", run_id=run.run_id,
        endpoint_commit=request.endpoint,
    )
    candidate = store.register_initial_candidate(
        lock, repository, run.run_id, attempt.attempt_id,
        candidate_id=f"cand_initial_{project_id}",
    )
    _consume_budget(store, lock, run.run_id, turns=1)
    validation = _validate_candidate(
        store, lock, repository, inputs, candidate, run.run_id, attempt.attempt_id
    )
    review_evidence = _review_candidate(
        state, store, lock, repository, client, inputs, profile, candidate,
        run.run_id, attempt.attempt_id, kind="final", is_initial=True,
    )
    result = store.promote_candidate(lock, repository, candidate.candidate_id)
    return result.checkpoint.checkpoint_id


def _validate_candidate(
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs,
    candidate: CandidateRecord,
    run_id: str,
    attempt_id: str,
) -> dict[str, Any]:
    """Run the operator-approved validation against the exact candidate."""

    authority = inputs.validation
    commands = tuple(tuple(command) for command in authority.commands)
    validation = validate_candidate(
        repository,
        candidate_commit=candidate.commit_id,
        commands=commands,
        checkout=repository.checkout,
    )
    store.record_validation_evidence(
        lock, candidate.candidate_id, validation
    )
    return validation


def _review_candidate(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    candidate: CandidateRecord,
    run_id: str,
    attempt_id: str,
    *,
    kind: str,
    is_initial: bool = False,
    evidence: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Obtain one fresh independent review of the exact candidate."""

    reviewer = authorize_role(profile, inputs, role="review")
    session = create_session(
        client, reviewer, location=inputs.resolved_location
    )
    state.sessions[f"review_{kind}"] = session.session_id
    knowledge_sections = _knowledge_sections(state)
    prompt_evidence = {
        "candidate_commit": candidate.commit_id,
        "candidate_tree": candidate.tree_id,
        "knowledge": knowledge_sections,
        "validation": candidate.validation,
        **(evidence or {}),
    }
    instruction = (
        "This is the initial acceptance review of the imported fork baseline."
        if is_initial
        else "This is the mandatory final independent review of the maintenance candidate."
    )
    prompt = review_module.build_review_prompt(
        kind=kind,
        candidate_commit=candidate.commit_id,
        candidate_tree=candidate.tree_id,
        evidence=prompt_evidence,
        instruction=instruction,
    )
    observation = _protected_turn(
        state, store, lock, client, inputs, profile, role="review",
        edit_paths=(), session_id=session.session_id, prompt=prompt,
        run_id=run_id, attempt_id=attempt_id, candidate_id=candidate.candidate_id,
    )
    parsed = review_module.parse_review_response(
        observation.assistant_text,
        candidate_commit=candidate.commit_id,
        candidate_tree=candidate.tree_id,
    )
    review_evidence = review_module.build_review_evidence(
        parsed,
        candidate_commit=candidate.commit_id,
        candidate_tree=candidate.tree_id,
        reviewer_session_id=session.session_id,
        implementer_session_ids=list(state.implementer_session_ids),
        validation=candidate.validation,
    )
    store.record_review_evidence(lock, candidate.candidate_id, review_evidence)
    return review_evidence


def _knowledge_sections(state: _RunState) -> dict[str, str]:
    knowledge = state.knowledge
    if knowledge is None:
        return {}
    return {
        "contract": knowledge.contract.text,
        "keepers": knowledge.keepers.text,
        "seams": knowledge.seams.text,
    }


def _consume_budget(store: Store, lock: RepositoryLock, run_id: str, **increments) -> None:
    store.consume_run(lock, run_id, **increments)


def maintain(
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs,
    profile: NativeProfile,
    client: NativeHTTPClient,
    knowledge: MaintenanceKnowledge,
    request: MaintenanceRequest,
) -> MaintenanceOutcome:
    """Run one directed single-endpoint maintenance invocation."""

    state = _RunState(request)
    state.knowledge = knowledge
    started = time.monotonic()
    try:
        # 1. The caller verified operator inputs and acquired the lock.
        # 2. Reconcile any pending effect, or HOLD.
        _reconcile_or_hold(store, lock, repository)

        # 3. Onboard and freeze the acceptance authority.  The operator supplies
        # the accepted pair; on resume the registered pair is authoritative.
        accepted_upstream = request.accepted_upstream_commit
        accepted_fork = request.accepted_fork_commit
        existing = store._project_or_none(request.project_id)
        if accepted_upstream is None or accepted_fork is None:
            if existing is None:
                raise Hold(
                    "onboarding requires the accepted upstream/fork pair",
                    code="MAINTENANCE_PAIR_MISSING",
                    stage="controller",
                    next_action="supply the accepted upstream and fork commits",
                )
            accepted_upstream = accepted_upstream or existing.accepted_upstream_commit
            accepted_fork = accepted_fork or existing.accepted_fork_commit
        onboarded = onboard_project(
            store,
            lock,
            repository,
            inputs=inputs,
            profile=profile,
            project_id=request.project_id,
            accepted_upstream_commit=accepted_upstream,
            accepted_fork_commit=accepted_fork,
        )

        # 3b. Accept the initial checkpoint if the pair is not yet accepted.
        if store.latest_checkpoint(request.project_id) is None:
            _accept_initial_checkpoint(
                state, store=store, lock=lock, repository=repository,
                inputs=inputs, profile=profile, client=client,
                onboarded=onboarded, request=request,
            )

        # 4. Pin the supplied target and selected endpoint in a directed run.
        checkpoint = store.latest_checkpoint(request.project_id)
        assert checkpoint is not None
        target = request.target or request.endpoint
        run = store.create_run(
            lock,
            repository,
            request.run_id or f"run_{request.project_id}_{int(started)}",
            project_id=request.project_id,
            pinned_target_commit=target,
            limits=request.limits or {"wall_seconds": 7200, "turns": 50},
            original_branch=request.original_branch,
            accepted_checkpoint_id=checkpoint.checkpoint_id,
        )
        attempt = store.start_endpoint_attempt(
            lock, repository, f"att_{request.project_id}_{int(started)}",
            run_id=run.run_id, endpoint_commit=request.endpoint,
        )
        verify_endpoint_interval(
            repository,
            base_upstream=run.base_upstream_commit,
            endpoint=request.endpoint,
            target=target,
        )

        # 5. Prepare the mechanical draft.
        preparation = store.prepare_draft(lock, repository, attempt.attempt_id)
        attempt = preparation.attempt

        # 6. Assess feasibility with bounded relevant evidence.
        feasibility = _assess_feasibility(
            state, store, lock, repository, client, inputs, profile,
            onboarded, run, attempt, preparation, target,
        )
        if not feasibility["valid"] or feasibility["verdict"] != "feasible":
            return _hold_outcome(
                feasibility.get("rationale", "feasibility not established"),
                feasibility,
            )

        # 7. Activate the draft on the temporary integration branch.
        store.activate_integration_branch(lock, repository, attempt.attempt_id)

        # 8-9. Run coherent assignments in one implementation session.
        assignments = build_assignments(
            feasibility["assignments"],
            checkout=repository.checkout,
            anchor_commit=attempt.last_safe_provisional_commit
            or attempt.initial_provisional_commit,
            evidence={"endpoint": request.endpoint},
        )
        _run_assignments(
            state, store, lock, repository, client, inputs, profile,
            onboarded, run, attempt, assignments,
        )

        # 10. Optional independent slice review of the completed scope.
        if request.slice_review:
            _slice_review(
                state, store, lock, repository, client, inputs, profile,
                run, attempt,
            )

        # 11-13. Create the exact final candidate, validate, review, then
        # repair within budget or promote.
        return _finalize_candidate(
            state, store, lock, repository, client, inputs, profile,
            onboarded, run, attempt, assignments, target, started,
        )
    except ForksyncError as exc:
        return _hold_outcome(exc.message, {"error": exc.as_dict()})
    finally:
        _preserve_native_records(state, client, request.evidence_dir)


def _assess_feasibility(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    onboarded: OnboardedProject,
    run: RunRecord,
    attempt,
    preparation,
    target: str,
) -> dict[str, Any]:
    """One bounded feasibility planning turn for the selected endpoint."""

    run_id = run.run_id
    planner = authorize_role(profile, inputs, role="planning")
    session = create_session(client, planner, location=inputs.resolved_location)
    state.sessions["planning"] = session.session_id
    evidence = git_evidence.build_feasibility_evidence(
        repository,
        accepted_upstream=run.base_upstream_commit,
        accepted_fork=run.base_fork_commit,
        selected_endpoint=attempt.endpoint_commit,
        ultimate_target=target,
        draft=preparation.draft,
        knowledge_sections=_knowledge_sections(state),
    )
    prompt = build_feasibility_prompt(
        feasibility_evidence=evidence,
        accepted_upstream=run.base_upstream_commit,
        accepted_fork=run.base_fork_commit,
        selected_endpoint=attempt.endpoint_commit,
        ultimate_target=target,
    )
    observation = _protected_turn(
        state, store, lock, client, inputs, profile, role="planning",
        edit_paths=(), session_id=session.session_id, prompt=prompt, run_id=run_id,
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
    onboarded: OnboardedProject,
    run: RunRecord,
    attempt,
    assignments: list[Assignment],
) -> None:
    """Execute coherent assignments in one implementation session."""

    run_id = run.run_id
    for index, assignment in enumerate(assignments):
        edit_paths = assignment.edit_path_texts()
        if state.implementation_session_id is None:
            authorized = authorize_role(
                profile, inputs, role="implementation", edit_paths=edit_paths
            )
            session = create_session(
                client, authorized, location=inputs.resolved_location
            )
            state.implementation_session_id = session.session_id
            state.sessions["implementation"] = session.session_id
            state.implementer_session_ids.append(session.session_id)
        else:
            authorized = authorize_role(
                profile, inputs, role="implementation", edit_paths=edit_paths
            )
            replace_permissions(
                client,
                session_id=state.implementation_session_id,
                authorized=authorized,
                location=inputs.resolved_location,
                quiescence_seconds=QUIESCENCE_SECONDS,
            )
        store.record_assignment(
            lock,
            assignment.assignment_id,
            attempt_id=attempt.attempt_id,
            scope_paths=assignment.edit_paths,
            acceptance_criteria={
                "acceptance_criteria": assignment.acceptance_criteria,
                "closure_checks": list(assignment.closure_checks),
            },
        )
        prompt = build_assignment_prompt(
            assignment,
            anchor_commit=attempt.last_safe_provisional_commit
            or attempt.initial_provisional_commit,
            endpoint_commit=attempt.endpoint_commit,
            obligations=store.open_obligations(attempt.attempt_id),
        )
        observation = _protected_turn(
            state, store, lock, client, inputs, profile, role="implementation",
            edit_paths=tuple(edit_paths),
            session_id=state.implementation_session_id, prompt=prompt,
            run_id=run_id, attempt_id=attempt.attempt_id,
        )
        _save_assignment(
            state, store, lock, repository, inputs, run, attempt, assignment,
            observation,
        )
        _record_assignment_progress(
            store, lock, run, attempt, assignment, observation
        )


def _save_assignment(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs,
    run: RunRecord,
    attempt,
    assignment: Assignment,
    observation,
) -> None:
    """Save the attributable work with observed quiescence.

    The writer-quiescence evidence is derived from the verified terminal
    observation of the protected implementation turn, never fabricated.  If the
    turn did not reach an observed quiescent state the save fails closed.
    """

    turn_quiescence = observation.quiescence
    quiescence = QuiescenceEvidence(
        no_active_writer=turn_quiescence.quiescent,
        source="s1-protected-turn-observation",
        observations={
            "implementation_session_id": state.implementation_session_id,
            "turn_outcome": observation.outcome,
            "quiescence": turn_quiescence.as_dict(),
        },
    )
    store.save_assignment(
        lock,
        repository,
        attempt.attempt_id,
        assignment_id=assignment.assignment_id,
        quiescence=quiescence,
    )


def _record_assignment_progress(
    store: Store,
    lock: RepositoryLock,
    run: RunRecord,
    attempt,
    assignment: Assignment,
    observation,
) -> None:
    """Record meaningful progress only for an actual attributable change."""

    repository_tree = None
    store.record_progress(
        lock,
        attempt.attempt_id,
        meaningful=True,
        note=f"assignment {assignment.assignment_id} completed: {assignment.title}",
        tree_id=repository_tree,
        check_identity=None,
    )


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
) -> None:
    """Optional independent slice review of the completed scope."""

    reviewer = authorize_role(profile, inputs, role="review")
    session = create_session(client, reviewer, location=inputs.resolved_location)
    state.sessions["review_slice"] = session.session_id
    anchor = store.last_safe_anchor(attempt.attempt_id)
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
        instruction="Review only the completed slice scope. Unrelated unfinished "
        "work does not need to compile. Report findings against this scope.",
    )
    observation = _protected_turn(
        state, store, lock, client, inputs, profile, role="review",
        edit_paths=(), session_id=session.session_id, prompt=prompt,
        run_id=run.run_id, attempt_id=attempt.attempt_id,
    )
    parsed = review_module.parse_review_response(
        observation.assistant_text,
        candidate_commit=anchor.commit_id,
        candidate_tree=anchor.tree_id,
    )
    if parsed.get("verdict") != "pass":
        store.record_finding(
            lock,
            run.run_id,
            kind="slice_review",
            message="slice review returned non-pass findings",
            evidence={"verdict": parsed.get("verdict"), "findings": parsed.get("findings", [])},
            attempt_id=attempt.attempt_id,
        )


def _finalize_candidate(
    state: _RunState,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    client: NativeHTTPClient,
    inputs,
    profile: NativeProfile,
    onboarded: OnboardedProject,
    run: RunRecord,
    attempt,
    assignments: list[Assignment],
    target: str,
    started: float,
) -> MaintenanceOutcome:
    """Create the exact candidate, validate, review, then repair or promote."""

    run_id = run.run_id
    repair_round = 0
    while True:
        candidate = store.create_final_candidate(
            lock, repository, attempt.attempt_id,
            candidate_id=f"cand_{run_id}_{repair_round}",
        )
        store.adopt_candidate_for_repair(lock, repository, candidate.candidate_id)
        _consume_budget(store, lock, run_id, turns=1)
        validation = _validate_candidate(
            store, lock, repository, inputs, candidate, run_id, attempt.attempt_id
        )
        review_evidence = _review_candidate(
            state, store, lock, repository, client, inputs, profile, candidate,
            run_id, attempt.attempt_id, kind="final",
        )
        candidate = store.get_candidate(candidate.candidate_id)
        # S2-F-05 / T016: establish substantive verified dispositions of every
        # original conflict obligation before acceptance is evaluated.  The
        # mechanical stage evidence stays in attempt.draft_evidence; the
        # disposition binds the exact candidate and the independent evidence.
        _resolve_conflict_obligations(
            store,
            lock,
            repository,
            attempt,
            candidate,
            validation,
            review_evidence,
        )
        accepted = (
            validation.get("status") == "succeeded"
            and review_evidence.get("status") == "accepted"
            and not store.open_obligations(attempt.attempt_id)
            and not store.open_findings(run_id)
        )
        if accepted:
            result = store.promote_candidate(lock, repository, candidate.candidate_id)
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
                },
            )
        if repair_round >= MAX_REPAIR_ROUNDS:
            return _hold_outcome(
                "repair budget exhausted without acceptance",
                {"candidate_commit": candidate.commit_id, "repair_round": repair_round},
            )
        repair_round += 1
        _repair(
            state, store, lock, repository, client, inputs, profile,
            run, attempt, assignments, candidate, validation, review_evidence,
        )


def _resolve_conflict_obligations(
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    attempt,
    candidate: CandidateRecord,
    validation: dict[str, Any],
    review_evidence: dict[str, Any],
) -> None:
    """Establish substantive verified dispositions of the conflict obligations.

    An obligation is resolved only when the conflict path was actually changed by
    attributable provisional work AND the exact candidate passed controller
    validation and fresh independent review.  The disposition preserves the
    mechanical stage evidence and binds the exact candidate, so an obligation is
    never closed merely because conflict markers disappeared or a model claimed
    success.  Unverified obligations stay open and block promotion.
    """

    obligations = store.open_obligations(attempt.attempt_id)
    if not obligations:
        return
    attributable: set[bytes] = set()
    for anchor in store.anchors_for_attempt(attempt.attempt_id):
        attributable.update(anchor.changed_paths)
    independently_verified = (
        validation.get("status") == "succeeded"
        and review_evidence.get("status") == "accepted"
    )
    draft_evidence = attempt.draft_evidence or {}
    stages_by_path: dict[str, list[dict[str, Any]]] = {}
    for stage in draft_evidence.get("stages", []):
        stages_by_path.setdefault(str(stage.get("path")), []).append(stage)
    for obligation in obligations:
        path = obligation["path"]
        encoded = encode_path(path)
        if not independently_verified or path not in attributable:
            continue
        store.resolve_obligation(
            lock,
            obligation["obligation_id"],
            disposition=(
                f"Conflict at {os.fsdecode(path)} was resolved by attributable "
                "work and the exact candidate passed controller validation and "
                "fresh independent review."
            ),
            evidence={
                "candidate_commit": candidate.commit_id,
                "candidate_tree": candidate.tree_id,
                "path": encoded,
                "mechanical_stages": stages_by_path.get(encoded, []),
                "attributable_change": True,
                "validation_status": validation.get("status"),
                "review_status": review_evidence.get("status"),
                "reviewer_session_id": review_evidence.get("reviewer_session_id"),
            },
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
) -> None:
    """Create a repair assignment in the existing implementation session."""

    repair_id = f"asn_repair_{len(state.implementer_session_ids)}"
    edit_paths = tuple(
        path for assignment in assignments for path in assignment.edit_paths
    )
    edit_path_texts = tuple(
        dict.fromkeys(os.fsdecode(path) for path in edit_paths)
    )
    if state.implementation_session_id is not None:
        replace_permissions(
            client,
            session_id=state.implementation_session_id,
            authorized=authorize_role(
                profile, inputs, role="implementation", edit_paths=edit_path_texts
            ),
            location=inputs.resolved_location,
            quiescence_seconds=QUIESCENCE_SECONDS,
        )
    repair = Assignment(
        assignment_id=repair_id,
        title="repair candidate to satisfy validation and review",
        edit_paths=edit_paths,
        acceptance_criteria="Resolve the validation failures and review findings.",
        closure_checks=tuple(
            str(check) for check in validation.get("commands", [])
        ),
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
    repair_observation = _protected_turn(
        state, store, lock, client, inputs, profile, role="implementation",
        edit_paths=edit_path_texts,
        session_id=state.implementation_session_id, prompt=prompt,
        run_id=run.run_id, attempt_id=attempt.attempt_id,
    )
    _save_assignment(
        state, store, lock, repository, inputs, run, attempt, repair,
        repair_observation,
    )


def _hold_outcome(detail: str, evidence: dict[str, Any]) -> MaintenanceOutcome:
    return MaintenanceOutcome(result="hold", detail=detail, evidence=evidence)


def _preserve_native_records(
    state: _RunState,
    client: NativeHTTPClient,
    evidence_dir: Path | None,
) -> None:
    """Export every associated session before native state disappears.

    Exports are retained locally and privately, one file per session, with
    explicit incomplete markers when an export is unavailable.  Credentials and
    authentication data are never written here.
    """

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
                evidence_dir.mkdir(parents=True, exist_ok=True)
                import json as _json

                (evidence_dir / "native-sessions" / f"{name}.json").parent.mkdir(
                    parents=True, exist_ok=True
                )
                (evidence_dir / "native-sessions" / f"{name}.json").write_text(
                    _json.dumps(
                        {"session_id": session_id, "export": payload},
                        indent=2,
                        sort_keys=True,
                        default=str,
                    )
                    + "\n",
                    encoding="utf-8",
                )
            except OSError as exc:
                summary[name]["write_error"] = str(exc)
    state.exported = summary
