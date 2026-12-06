"""The v0.1 directed maintenance controller (T013-T019).

One product path, in the order the operator reads it:

    run/status/recover -> onboarding authority -> endpoint selection
        -> assignments -> protected native turns -> candidate validation
        -> independent review -> obligation dispositions -> promotion CAS

Three invariants hold the whole flow:

* **Effect ordering.**  Every durable external effect is opened with
  ``begin_effect`` and named in the durable prompt intent *before* the turn
  starts, then observed.  A turn is never re-sent: after an interrupt the
  evidence says whether the runtime admitted it, and the product's only safe
  resumption is a new assignment over a rolled-back workspace.
* **Ordinary runs never advance an unaccepted pair.**  A project whose imported
  pair has no checkpoint can only be advanced by initial acceptance, which
  accepts the exact supplied fork commit through the same validation/review/
  frozen-authority/evidence/CAS machinery.  This gate is enforced before any
  selection work, and the store still refuses to promote an initial candidate
  whose parent is not the attempt's endpoint.
* **Nothing is invented at the boundary.**  Candidate identity is whatever is
  on the protected integration branch; validation runs the operator-approved
  argv; review answers are bound to the exact commit and tree; the controller
  decides acceptance, and the promotion checks refuse a promotion that is not
  supported by durable evidence.
"""

from __future__ import annotations

import hashlib
import os
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from .assignment_plan import (
    AssignmentPlan,
    display,
    new_attempt_id,
    new_assignment_id,
    new_candidate_id,
    plan_feedback_assignment,
    plan_slice_assignments,
)
from .candidate_validation import run_candidate_validation, verify_keeper_integrity
from .git_engine import GitRepository, OperationAuthority
from .git_evidence import collect_net_delta, draft_evidence
from .knowledge import MaintenanceKnowledge, load_maintenance_knowledge
from .outcomes import ForksyncError, Hold, SecurityViolation
from .project_inputs import KeeperObligation, KeeperRelocation, ProjectInputs
from .projects import (
    prior_evidence,
    register_onboarding,
    verify_registered_onboarding,
)
from .review import build_review_prompt, parse_review_document
from .selected_endpoint import EndpointSelection, select_endpoint
from .runtime.authority import (
    AuthorizedRole,
    NativeProfile,
    authorize_role,
    load_native_profile,
    prepare_native_environment,
)
from .runtime.native import NativeProcess, verify_executable
from .runtime.session import (
    InterruptObservation,
    create_session,
    dispatch_prompt,
    expected_execution_identity,
    observe_quiescence,
    observe_turn,
    prepare_prompt_intent,
)
from .runtime.session import TurnObservation
from .store import (
    QuiescenceEvidence,
    RepositoryLock,
    Store,
    TURN_KIND,
    accepted_ref_for,
)

ProductPaths = None  # cli owns the store location; run_maintenance takes the path


@dataclass(frozen=True)
class RunRequest:
    """What one operator invocation asks for, with nothing assumed.

    The supplied pair (``accepted_upstream``/``accepted_fork``) is only a claim
    until initial acceptance runs; ``pinned_target`` is the ultimate upstream
    commit an ordinary run must reach; ``endpoint`` and ``initial_endpoint``
    resolve the two places where the repository alone cannot decide: how far to
    migrate now, and which upstream line an imported fork already maintains.
    """

    project_id: str
    original_branch: str
    accepted_upstream: str | None = None
    accepted_fork: str | None = None
    pinned_target: str | None = None
    endpoint: str | None = None
    initial_endpoint: str | None = None
    resume: bool = False


@dataclass(frozen=True)
class MaintenanceResult:
    """What one verb reported, in the shape the CLI prints.

    ``turns`` is the ordered record of what this invocation actually spent;
    ``repaired``/``interrupted`` mark the two outcomes an operator must act on.
    """

    status: str
    reason: str
    next_action: str | None = None
    project_id: str = ""
    run_id: str = ""
    endpoint: str | None = None
    candidate_commit: str | None = None
    acceptance_kind: str | None = None
    checkpoint_id: str | None = None
    accepted_ref: str | None = None
    turns: tuple[dict[str, Any], ...] = ()
    repaired: bool = False
    interrupted: bool = False
    hold_reason: str | None = None

    def as_document(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "reason": self.reason,
            "next_action": self.next_action,
            "project_id": self.project_id,
            "run_id": self.run_id,
            "endpoint": self.endpoint,
            "candidate_commit": self.candidate_commit,
            "acceptance_kind": self.acceptance_kind,
            "checkpoint_id": self.checkpoint_id,
            "accepted_ref": self.accepted_ref,
            "turn_count": len(self.turns),
            "turns": list(self.turns),
            "repaired": self.repaired,
            "interrupted": self.interrupted,
            "hold_reason": self.hold_reason,
        }


def _held(hold: Hold) -> MaintenanceResult:
    """Report a HOLD as the product's answer, not as a crash.

    A HOLD names the condition and the next permitted action; the CLI turns
    that into a non-zero exit and an operator-readable reason.
    """

    return MaintenanceResult(
        status="held",
        reason=f"{hold.code}: {hold.message}",
        next_action=hold.next_action,
        hold_reason=hold.message,
    )


class _TurnInterrupted(Exception):
    """A native turn was interrupted while its effect was unresolved.

    The identity carried here is what recovery needs: the effect to close, the
    workspace to roll back, and the assignment whose plan must be redone.
    """

    def __init__(
        self,
        *,
        attempt_id: str,
        assignment_id: str,
        turn_id: str,
        session_id: str,
        operation_id: str,
        detail: str,
    ) -> None:
        super().__init__(detail)
        self.attempt_id = attempt_id
        self.assignment_id = assignment_id
        self.turn_id = turn_id
        self.session_id = session_id
        self.operation_id = operation_id
        self.detail = detail


@dataclass(frozen=True)
class _Continuation:
    """Durable state that lets a resumed run continue instead of repeat."""

    run: Any
    attempt: Any


def run_maintenance(
    *,
    inputs: ProjectInputs,
    request: RunRequest,
    store_path: Path,
    observer: Callable[..., Any] | None = None,
) -> MaintenanceResult:
    """Run (or resume, or accept) one project, and report the outcome.

    The lock is taken for the whole verb and released here, so a crash between
    verbs leaves durable records rather than a half-held lock.  Every Hold is
    reported as a result: the operator sees why nothing more is permitted.
    """

    lock = RepositoryLock.acquire(inputs.resolved_location)
    store = Store(store_path)
    repository = GitRepository.open(inputs.resolved_location)
    try:
        return _run(
            store=store,
            lock=lock,
            repository=repository,
            inputs=inputs,
            request=request,
            observer=observer,
        )
    except ForksyncError as failure:
        return MaintenanceResult(
            status=("rejected" if isinstance(failure, SecurityViolation) else "held"),
            reason=f"{failure.code}: {failure.message}",
            next_action=getattr(failure, "next_action", None)
            or "correct the reported condition before running again",
            project_id=request.project_id,
        )
    except _TurnInterrupted as interruption:
        return MaintenanceResult(
            status="interrupted",
            reason=f"native turn interrupted: {interruption.detail}",
            next_action=(
                "run the same request again: the interrupted effect is closed, "
                "the workspace is back at its last safe anchor, and a new "
                "assignment replaces the interrupted plan"
            ),
            interrupted=True,
        )
    finally:
        store.close()
        lock.release()


def _run(
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs: ProjectInputs,
    request: RunRequest,
    observer: Callable[..., Any] | None,
) -> MaintenanceResult:
    """The ordered product flow for one invocation."""

    profile = _load_profile(inputs)
    knowledge = _knowledge(inputs)
    if request.accepted_upstream and request.accepted_fork:
        receipt = register_onboarding(
            store,
            lock,
            repository,
            project_id=request.project_id,
            inputs=inputs,
            profile=profile,
            accepted_upstream=request.accepted_upstream,
            accepted_fork=request.accepted_fork,
            original_branch=request.original_branch,
            pinned_target=request.pinned_target,
        )
    else:
        receipt = verify_registered_onboarding(
            store,
            lock,
            repository,
            project_id=request.project_id,
            inputs=inputs,
            profile=profile,
            original_branch=request.original_branch,
        )
    project = receipt.project
    recovered = _recover(store, lock, repository, project)
    if recovered is not None:
        return recovered
    checkpoint = prior_evidence(store, repository, project)["accepted_checkpoint"]
    if request.accepted_fork and checkpoint is None:
        return _initial_acceptance(
            store=store,
            lock=lock,
            repository=repository,
            inputs=inputs,
            knowledge=knowledge,
            request=request,
            receipt=receipt,
            profile=profile,
            observer=observer,
        )
    if checkpoint is None:
        # The negative control for a naive migration engine: an imported pair
        # that nobody accepted is not a starting point for ordinary migration.
        return _held(
            Hold(
                "the project has no accepted checkpoint, so the imported pair "
                "has never been accepted; an ordinary run must not advance from it",
                code="MAINTENANCE_NO_ACCEPTED_PAIR",
                stage="maintenance",
                next_action=(
                    "run initial acceptance for the supplied pair, or point at a "
                    "project that already has a checkpoint"
                ),
            )
        )
    if request.pinned_target is None:
        return _held(
            Hold(
                "an ordinary migration requires a pinned ultimate upstream target",
                code="MAINTENANCE_TARGET_UNPINNED",
                stage="maintenance",
                next_action="pin the upstream commit this run must reach",
            )
        )
    run = store.latest_run(project.project_id)
    if run is None or run.status != "active" or not request.resume:
        run = store.create_run(
            lock,
            repository,
            f"run_{uuid.uuid4().hex}",
            project_id=project.project_id,
            pinned_target_commit=repository.resolve_commit(request.pinned_target),
            limits=_run_limits(inputs),
            original_branch=request.original_branch,
        )
    selection = select_endpoint(
        store,
        lock,
        repository,
        run=run,
        attempt_id=_attempt_id(run.run_id, 1),
        endpoint=request.endpoint,
        limits=inputs.limits,
    )
    if not selection.feasible:
        return _held_endpoint(store, lock, run, selection)
    return _maintain_endpoint(
        store=store,
        lock=lock,
        repository=repository,
        inputs=inputs,
        knowledge=knowledge,
        request=request,
        receipt=receipt,
        profile=profile,
        run=run,
        selection=selection,
        observer=observer,
    )


def _held_endpoint(
    store: Store, lock: RepositoryLock, run: Any, selection: EndpointSelection
) -> MaintenanceResult:
    """Report why this endpoint must not be attempted as one migration."""

    return MaintenanceResult(
        status="held",
        reason="; ".join(selection.blockers),
        next_action=selection.reason,
        project_id=run.project_id,
        run_id=run.run_id,
        endpoint=selection.endpoint,
        hold_reason=selection.reason,
    )


def _initial_acceptance(
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs: ProjectInputs,
    knowledge: MaintenanceKnowledge,
    request: RunRequest,
    receipt: Any,
    profile: NativeProfile,
    observer: Callable[..., Any] | None,
) -> MaintenanceResult:
    """Accept the supplied imported pair at the exact fork commit.

    Initial acceptance is not a migration: the pair's fork commit is already
    the operator's work, so the product must claim that commit, not
    re-materialize the import.  The endpoint is derived from the supplied commit
    - the unique parent that is a strict descendant of the accepted upstream and
    an ancestor-or-self of the pinned target - and an ambiguous or absent one
    stops the run unless the operator pins it.  The candidate is the supplied
    commit itself on a dedicated initial attempt: no draft is prepared (that
    would re-materialize the resolved conflicts onto the integration branch) and
    the integration branch is never adopted.  From there the flow is the
    ordinary one: validation, independent review, obligation dispositions,
    frozen authority, promotion CAS.
    """

    pair = receipt.pair
    fork = pair["accepted_fork"]
    upstream = pair["accepted_upstream"]
    target = request.pinned_target or fork
    endpoint, reason = _initial_endpoint(
        repository,
        fork=fork,
        upstream=upstream,
        target=target,
        requested=request.initial_endpoint,
    )
    if endpoint is None:
        return _held(
            Hold(
                reason,
                code="MAINTENANCE_INITIAL_ENDPOINT_UNDETERMINED",
                stage="maintenance",
                next_action=(
                    "pin --initial-endpoint to the upstream commit this fork "
                    "already maintains, and pin --target to the upstream commit "
                    "later runs must reach"
                ),
            )
        )
    run = store.create_run(
        lock,
        repository,
        f"run_{uuid.uuid4().hex}",
        project_id=receipt.project.project_id,
        pinned_target_commit=repository.resolve_commit(target),
        limits=_run_limits(inputs),
        original_branch=request.original_branch,
    )
    store.consume_run(lock, run.run_id, endpoint_attempts=1)
    attempt_id = _attempt_id(run.run_id, 1)
    store.start_endpoint_attempt(
        lock,
        repository,
        attempt_id,
        run_id=run.run_id,
        endpoint_commit=endpoint,
        integration_branch=f"forksync/initial/{run.run_id[4:20]}",
    )
    candidate_id = new_candidate_id()
    candidate = store.create_initial_candidate(
        lock, repository, attempt_id, candidate_id=candidate_id
    )
    turn_records: list[dict[str, Any]] = []
    held = _validate_candidate(
        store,
        lock,
        repository,
        inputs,
        run,
        candidate,
        candidate_paths=_initial_candidate_paths(
            repository, upstream=upstream, endpoint=endpoint
        ),
    )
    if held is not None:
        return MaintenanceResult(
            **{**held.as_document(), "run_id": run.run_id, "endpoint": endpoint}
        )
    review = _review_candidate(
        store,
        lock,
        repository,
        inputs=inputs,
        profile=profile,
        run=run,
        attempt_id=attempt_id,
        candidate=candidate,
        obligations=_obligation_records(store, attempt_id),
        turn_records=turn_records,
        observer=observer,
    )
    if isinstance(review, MaintenanceResult):
        return review
    dispositions = _resolve_obligations(
        store, lock, attempt_id=attempt_id, review=review, turn_id=f"obligations_{attempt_id}"
    )
    if dispositions is None:
        return MaintenanceResult(
            status="held",
            reason=(
                "the review produced no substantive, verified disposition for every "
                "conflict obligation under the accepted pair"
            ),
            next_action="have the reviewer judge each obligation, then resume",
            project_id=receipt.project.project_id,
            run_id=run.run_id,
            endpoint=endpoint,
        )
    store.record_validation_evidence(
        lock,
        candidate_id,
        {
            "candidate_commit": candidate.commit_id,
            "status": "succeeded",
            "commands": [list(command) for command in receipt.validation_authority],
        },
    )
    store.record_review_evidence(
        lock,
        candidate_id,
        {
            "candidate_commit": candidate.commit_id,
            "status": "accepted",
            "reviewer_session_id": review["reviewer_session_id"],
            "implementer_session_ids": tuple(
                record["session_id"] for record in turn_records
            ),
            "findings": review["findings"],
            "obligations": review["obligations"],
        },
    )
    store.prepare_promotion(lock, repository, candidate_id)
    try:
        promotion = store.promote_candidate(lock, repository, candidate_id)
    except ForksyncError as failure:
        return _initial_refusal(store, lock, run, failure)
    checkpoint = promotion.checkpoint
    return MaintenanceResult(
        status="accepted",
        reason=(
            "the supplied imported pair is accepted at its exact fork commit, "
            "with the endpoint the import actually carries"
        ),
        project_id=receipt.project.project_id,
        run_id=run.run_id,
        endpoint=endpoint,
        candidate_commit=candidate.commit_id,
        acceptance_kind=checkpoint.acceptance_kind,
        checkpoint_id=checkpoint.checkpoint_id,
        accepted_ref=checkpoint.accepted_ref,
        turns=tuple(turn_records),
    )


def _initial_refusal(
    store: Store,
    lock: RepositoryLock,
    run: Any,
    failure: ForksyncError,
) -> MaintenanceResult:
    """Say what the promotion checks refused, and undo only what is safe.

    The candidate row stays as evidence that this endpoint was tried; the
    attempt is abandoned so a later run can state a different endpoint without
    pretending this attempt ever succeeded.
    """

    store.abandon_endpoint_attempt(
        lock,
        _attempt_id(run.run_id, 1),
        reason=f"initial acceptance refused: {failure.code}",
    )
    return MaintenanceResult(
        status="held",
        reason=f"{failure.code}: {failure.message}",
        next_action=(
            "pin the endpoint the import actually carries, then run initial "
            "acceptance again"
        ),
        project_id=run.project_id,
        run_id=run.run_id,
        hold_reason=failure.message,
    )


def _maintain_endpoint(
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs: ProjectInputs,
    knowledge: MaintenanceKnowledge,
    request: RunRequest,
    receipt: Any,
    profile: NativeProfile,
    run: Any,
    selection: EndpointSelection,
    observer: Callable[..., Any] | None,
) -> MaintenanceResult:
    """Work one selected endpoint on its integration branch.

    Every slice is a durable assignment whose native writes are saved as an
    anchor before the next one starts, so an interrupt can roll back to a
    known-good commit instead of guessing.  A failed validation or a rejected
    review produces a *new* assignment with the feedback in it; the previous
    evidence stays as it was.
    """

    endpoint = selection.endpoint
    turn_records: list[dict[str, Any]] = []
    runtime = _EndpointRuntime(inputs=inputs, profile=profile, checkout=repository.checkout)
    try:
        if _consumption(store, run) is not None:
            return _budget_result(store, run)
        store.consume_run(lock, run.run_id, endpoint_attempts=1)
        attempt_id = _attempt_id(run.run_id, 1)
        store.start_endpoint_attempt(
            lock,
            repository,
            attempt_id,
            run_id=run.run_id,
            endpoint_commit=endpoint,
            integration_branch=f"forksync/{run.run_id[4:20]}",
        )
        store.prepare_draft(lock, repository, attempt_id)
        store.activate_integration_branch(lock, repository, attempt_id)
        saved = {
            assignment_id: paths
            for assignment_id, paths in store.saved_assignment_scopes(
                run_id=run.run_id, attempt_id=attempt_id
            )
        }
        plans = plan_slice_assignments(
            selection,
            repository=repository,
            attempt_id=attempt_id,
            fork_commit=run.base_fork_commit,
            knowledge=knowledge,
            obligations=receipt.keeper_obligations,
            relocations=inputs.keeper_relocations,
            limits=inputs.limits,
        )
        for plan in plans:
            if plan.scope_paths and plan.scope_paths in saved.values():
                continue
            assignment_result = _run_assignment(
                store=store,
                lock=lock,
                repository=repository,
                inputs=inputs,
                profile=profile,
                runtime=runtime,
                run=run,
                attempt_id=attempt_id,
                plan=plan,
                turn_records=turn_records,
                observer=observer,
            )
            if isinstance(assignment_result, MaintenanceResult):
                return assignment_result
            saved[plan.assignment_id] = plan.scope_paths
        candidate = store.create_final_candidate(
            lock,
            repository,
            attempt_id,
            candidate_id=new_candidate_id(),
        )
        verdict = _candidate_verdict(
            store=store,
            lock=lock,
            repository=repository,
            inputs=inputs,
            profile=profile,
            runtime=runtime,
            run=run,
            attempt_id=attempt_id,
            candidate=candidate,
            selection=selection,
            turn_records=turn_records,
            observer=observer,
        )
        if isinstance(verdict, MaintenanceResult):
            return verdict
        promotion = store.promote_candidate(
            lock, repository, verdict["candidate_id"]
        )
        return MaintenanceResult(
            status="accepted",
            reason=(
                "the selected endpoint is migrated and accepted on the integration "
                "branch; the original branch still points at its original commit"
            ),
            project_id=run.project_id,
            run_id=run.run_id,
            endpoint=endpoint,
            candidate_commit=verdict["candidate_id"] and promotion.checkpoint.fork_commit,
            acceptance_kind=promotion.checkpoint.acceptance_kind,
            checkpoint_id=promotion.checkpoint.checkpoint_id,
            accepted_ref=promotion.checkpoint.accepted_ref,
            turns=tuple(turn_records),
        )
    finally:
        runtime.close()


def _run_assignment(
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs: ProjectInputs,
    profile: NativeProfile,
    runtime: "_EndpointRuntime",
    run: Any,
    attempt_id: str,
    plan: AssignmentPlan,
    turn_records: list[dict[str, Any]],
    observer: Callable[..., Any] | None,
) -> MaintenanceResult | None:
    """Execute one assignment's plan turn, or report why it cannot proceed.

    The turn's writes are scoped by native authority to the assignment scope, and
    the workspace is saved as a durable anchor before any further work.
    """

    store.record_assignment(
        lock,
        plan.assignment_id,
        attempt_id=attempt_id,
        scope_paths=plan.scope_paths,
        acceptance_criteria={
            "obligations_required": True,
            "validation_required": True,
            "review_required": True,
        },
    )
    observation = _execute_turn(
        runtime,
        store=store,
        lock=lock,
        role="implementation",
        attempt_id=attempt_id,
        assignment_id=plan.assignment_id,
        turn_id=_turn_id(plan.assignment_id),
        request_hash=_request_hash(plan),
        prompt=plan.prompt,
        edit_paths=plan.edit_paths,
    )
    turn_records.append(
        {
            "turn_id": observation.attempt_id,
            "session_id": observation.session_id,
            "kind": "implementation",
            "assignment_id": plan.assignment_id,
            "outcome": observation.outcome,
            "tool_events": [event.name for event in observation.tool_events],
        }
    )
    saved = store.save_assignment(
        lock,
        repository,
        attempt_id,
        assignment_id=plan.assignment_id,
        quiescence=_quiescence(runtime, observation.quiescence),
    )
    return None


def _candidate_verdict(
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs: ProjectInputs,
    profile: NativeProfile,
    runtime: "_EndpointRuntime",
    run: Any,
    attempt_id: str,
    candidate: Any,
    selection: EndpointSelection,
    turn_records: list[dict[str, Any]],
    observer: Callable[..., Any] | None,
    attempt_number: int = 1,
) -> MaintenanceResult | dict[str, Any]:
    """Validate, review, and disposition-check one candidate.

    Returns the durable candidate identity when acceptance may proceed, a
    ``MaintenanceResult`` when the product must hold, and repairs by feeding a
    new assignment back through the same path until the retry bound is reached.
    """

    failures: list[str] = []
    held = _validate_candidate(
        store,
        lock,
        repository,
        inputs,
        run,
        candidate,
        candidate_paths=_upstream_candidate_paths(repository, selection),
    )
    if held is not None:
        failures.append(held.reason)
    if failures:
        if attempt_number >= inputs.limits.max_repair_rounds + 1:
            return MaintenanceResult(
                status="held",
                reason="candidate validation did not pass: "
                + "; ".join(failures),
                next_action=(
                    "the repair bound is used: change the assignment scope, the "
                    "validation authority, or the endpoint, then run again"
                ),
                project_id=run.project_id,
                run_id=run.run_id,
                repaired=True,
            )
        repair = plan_feedback_assignment(
            selection,
            repository=repository,
            attempt_id=attempt_id,
            fork_commit=run.base_fork_commit,
            failures=failures,
        )
        store.adopt_candidate_for_repair(lock, repository, candidate.candidate_id)
        store.rollback_to_anchor(
            lock,
            repository,
            attempt_id,
            anchor_id=store.last_safe_anchor(attempt_id).anchor_id,
            attributable_paths=repair.scope_paths,
            quiescence=_quiescence(runtime),
        )
        _run_assignment(
            store=store,
            lock=lock,
            repository=repository,
            inputs=inputs,
            profile=profile,
            runtime=runtime,
            run=run,
            attempt_id=attempt_id,
            plan=repair,
            turn_records=turn_records,
            observer=observer,
        )
        repaired_candidate = store.create_final_candidate(
            lock,
            repository,
            attempt_id,
            candidate_id=new_candidate_id(),
        )
        return _candidate_verdict(
            store=store,
            lock=lock,
            repository=repository,
            inputs=inputs,
            profile=profile,
            runtime=runtime,
            run=run,
            attempt_id=attempt_id,
            candidate=repaired_candidate,
            selection=selection,
            turn_records=turn_records,
            observer=observer,
            attempt_number=attempt_number + 1,
        )
    review = _review_candidate(
        store,
        lock,
        repository,
        inputs=inputs,
        profile=profile,
        runtime=runtime,
        run=run,
        attempt_id=attempt_id,
        candidate=candidate,
        obligations=_obligation_records(store, attempt_id),
        turn_records=turn_records,
        observer=observer,
    )
    if isinstance(review, MaintenanceResult):
        return review
    dispositions = _resolve_obligations(
        store,
        lock,
        attempt_id=attempt_id,
        review=review,
        turn_id=f"obligations_{attempt_id}",
    )
    if dispositions is None:
        return MaintenanceResult(
            status="held",
            reason=(
                "the reviewer gave no substantive, verified disposition for every "
                "conflict obligation, so the endpoint cannot be accepted"
            ),
            next_action="resume with a review that judges each obligation",
            project_id=run.project_id,
            run_id=run.run_id,
            endpoint=selection.endpoint,
        )
    store.record_validation_evidence(
        lock,
        candidate.candidate_id,
        {
            "candidate_commit": candidate.commit_id,
            "status": "succeeded",
            "commands": [list(command) for command in inputs.validation.commands],
        },
    )
    store.record_review_evidence(
        lock,
        candidate.candidate_id,
        {
            "candidate_commit": candidate.commit_id,
            "status": "accepted",
            "reviewer_session_id": review["reviewer_session_id"],
            "implementer_session_ids": tuple(
                record["session_id"]
                for record in turn_records
                if record["kind"] == "implementation"
            ),
            "findings": review["findings"],
            "obligations": review["obligations"],
        },
    )
    store.prepare_promotion(lock, repository, candidate.candidate_id)
    return {
        "candidate_id": candidate.candidate_id,
        "commit_id": candidate.commit_id,
        "review": review,
    }


class _EndpointRuntime:
    """The one protected native runtime an endpoint attempt spends turns on.

    The executable, environment and role authority come only from the approved
    inputs and profile, and the process is owned here so that closing it is
    part of the product flow rather than a test detail.  ``terminate`` reports
    the retained log identities, which is what an interrupt report cites.
    """

    def __init__(self, *, inputs: ProjectInputs, profile: NativeProfile, checkout: Path) -> None:
        self.checkout = checkout
        executable = verify_executable(
            inputs.executable.path,
            expected_sha256=inputs.executable.sha256,
            expected_version=inputs.executable.version,
            maintained_roots=(checkout,),
        )
        self.profile = profile
        self.environment = prepare_native_environment(
            profile, inputs, approved_ambient=inputs.approved_ambient
        )
        self.process = NativeProcess.start(
            executable,
            environment=self.environment.child_environment(),
            work_directory=self.environment.work_directory,
            log_directory=self.environment.log_directory / "run",
            limits=inputs.limits,
        )
        self.model = self.process.client.wait_for_model(
            checkout,
            provider_id=profile.provider_id,
            model_id=profile.model_id,
            variant=profile.variant,
            deadline_seconds=inputs.limits.startup_seconds,
        )
        self._sessions: dict[tuple[str, tuple[str, ...]], SessionIdentity] = {}

    def session(
        self, *, role: str, edit_paths: tuple[str, ...] = ()
    ) -> tuple[AuthorizedRole, SessionIdentity]:
        """Create or reuse one session for a role and its exact write scope.

        The scope is part of the key on purpose: changing what a session may
        write means a new session, because review evidence must come from a
        fresh, read-only authority rather than a session that already wrote.
        """

        key = (role, edit_paths)
        existing = self._sessions.get(key)
        if existing is not None:
            return existing.authorized, existing.session
        authorized = authorize_role(
            self.profile,
            self._inputs(),
            role=role,
            edit_paths=edit_paths,
        )
        session = create_session(self.process.client, authorized, location=self.checkout)
        self._sessions[key] = _SessionPair(authorized, session)
        return authorized, session

    def inputs(self) -> ProjectInputs:
        raise NotImplementedError

    def _inputs(self) -> ProjectInputs:
        raise NotImplementedError

    def close(self) -> None:
        self.process.terminate()


@dataclass(frozen=True)
class _SessionPair:
    """One native session and the authority that created it."""

    authorized: AuthorizedRole
    session: SessionIdentity
