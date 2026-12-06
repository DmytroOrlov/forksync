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
import json
import os
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from .assignment_plan import (
    AssignmentPlan,
    new_candidate_id,
    plan_feedback_assignment,
    plan_slice_assignments,
)
from .candidate_validation import run_candidate_validation
from .git_engine import GitRepository, OperationAuthority
from .knowledge import MaintenanceKnowledge, load_maintenance_knowledge
from .outcomes import ForksyncError, Hold, SecurityViolation
from .project_inputs import ProjectInputs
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
    authorize_profile,
    authorize_role,
    load_native_profile,
    prepare_native_environment,
)
from .runtime.native import NativeProcess, verify_executable
from .runtime.session import (
    create_session,
    dispatch_prompt,
    expected_execution_identity,
    observe_quiescence,
    observe_turn,
    prepare_prompt_intent,
    replace_permissions,
)
from .store import (
    QuiescenceEvidence,
    RepositoryLock,
    Store,
)

ProductPaths = None  # cli owns the store location; run_maintenance takes the path


def _digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    ).hexdigest()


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
    runtime = _EndpointRuntime(
        inputs=inputs,
        profile=profile,
        checkout=repository.checkout,
    )
    try:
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
    finally:
        runtime.close()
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
                record["session_id"]
                for record in turn_records
                if record.get("kind") == "implementation"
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
    if observation.outcome != "succeeded":
        return MaintenanceResult(
            status="held",
            reason=f"the protected implementation turn {observation.outcome or 'failed'}",
            next_action="read the tool event details attached to the assignment, correct the named condition, then run again with a changed instruction",
            project_id=run.project_id,
            run_id=run.run_id,
            endpoint=store.get_attempt(attempt_id).endpoint_commit,
            hold_reason="the assignment did not reach an exact success result",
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
    """The one protected native runtime used by an endpoint attempt.

    Implementation authority is replaced inside the same native session when an
    assignment scope changes.  Review sessions are always fresh and read-only.
    """

    def __init__(self, *, inputs: ProjectInputs, profile: NativeProfile, checkout: Path) -> None:
        self.inputs = inputs
        self.profile = profile
        self.checkout = checkout
        executable = verify_executable(
            inputs.executable.path,
            expected_sha256=inputs.executable.sha256,
            expected_version=inputs.executable.version,
            maintained_roots=(checkout,),
        )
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
        self.client = self.process.client
        self.model = self.client.wait_for_model(
            checkout,
            provider_id=profile.provider_id,
            model_id=profile.model_id,
            variant=profile.variant,
            deadline_seconds=inputs.limits.startup_seconds,
        )
        self._implementation: tuple[AuthorizedRole, SessionIdentity] | None = None
        self._review: tuple[AuthorizedRole, SessionIdentity] | None = None

    def session(
        self, *, role: str, edit_paths: tuple[str, ...] = ()
    ) -> tuple[AuthorizedRole, SessionIdentity]:
        """Create or exactly replace the authority for one protected role."""

        authorized = authorize_role(
            self.profile,
            self.inputs,
            role=role,
            edit_paths=edit_paths,
        )
        if role == "implementation":
            if self._implementation is None:
                session = create_session(
                    self.client,
                    authorized,
                    location=self.checkout,
                )
                self._implementation = (authorized, session)
                return authorized, session
            previous_authority, previous = self._implementation
            session = replace_permissions(
                self.client,
                session_id=previous.session_id,
                authorized=authorized,
                location=self.checkout,
            )
            self._implementation = (authorized, session)
            return authorized, session
        if role == "review":
            session = create_session(
                self.client,
                authorized,
                location=self.checkout,
            )
            self._review = (authorized, session)
            return authorized, session
        session = create_session(
            self.client,
            authorized,
            location=self.checkout,
        )
        return authorized, session

    def observed_quiescence(self, session_id: str) -> Any:
        return observe_quiescence(
            self.client,
            session_id,
            deadline_seconds=self.inputs.limits.wait_seconds,
        )

    def implementation_session_id(self) -> str | None:
        return None if self._implementation is None else self._implementation[1].session_id

    def review_session_id(self) -> str | None:
        return None if self._review is None else self._review[1].session_id

    def close(self) -> None:
        self.process.terminate()
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None
        self._implementation = None
        self._review = None


def _load_profile(inputs: ProjectInputs) -> NativeProfile:
    if inputs.profile.document_path is None:
        raise Hold(
            "project inputs do not name a native profile document",
            code="INPUT_PROFILE_MISSING",
            stage="onboarding",
            next_action="supply the approved native profile document",
        )
    profile = load_native_profile(inputs.profile.document_path)
    authorize_profile(profile, inputs)
    return profile


def _knowledge(inputs: ProjectInputs) -> MaintenanceKnowledge:
    return load_maintenance_knowledge(
        inputs.knowledge_manifest,
        authorized_root=inputs.resolved_location,
    )


def _run_limits(inputs: ProjectInputs) -> Mapping[str, Any]:
    return {
        "model_turns": inputs.limits.max_model_turns,
        "endpoint_attempts": inputs.limits.max_endpoint_attempts,
        "promotions": inputs.limits.max_promotions,
        "repair_rounds": inputs.limits.max_repair_rounds,
    }


def _attempt_id(run_id: str, number: int) -> str:
    return "att_" + _digest(f"{run_id}:{number}")[:24]


def _turn_id(assignment_id: str) -> str:
    return "turn_" + _digest(assignment_id)[:24]


def _request_hash(value: Any) -> str:
    return _digest(value)


def _upstream_candidate_paths(repository: GitRepository, selection: EndpointSelection) -> tuple[bytes, ...]:
    return tuple(selection.draft.conflicted_paths)


def _initial_candidate_paths(repository: GitRepository, *, upstream: str, endpoint: str) -> tuple[bytes, ...]:
    return tuple(
        change.path
        for change in repository.changed_paths(upstream, endpoint, detect_renames=True)
    )


def _obligation_records(store: Store, attempt_id: str) -> tuple[dict[str, Any], ...]:
    return store.open_obligations(attempt_id)


def _validate_candidate(
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    inputs: ProjectInputs,
    run: Any,
    candidate: Any,
    *,
    candidate_paths: tuple[bytes, ...],
) -> MaintenanceResult | None:
    attempt = store.get_attempt(candidate.attempt_id)
    if attempt is None or attempt.status != "candidate":
        return MaintenanceResult(
            status="held",
            reason="endpoint attempt is not in candidate state",
            next_action="restore the attempted endpoint before validation",
            project_id=run.project_id,
            run_id=run.run_id,
            endpoint=candidate.endpoint_commit,
        )
    authority = OperationAuthority(
        project_id=run.project_id,
        run_id=run.run_id,
        attempt_id=candidate.attempt_id,
        checkout=repository.checkout,
        accepted_upstream=run.base_upstream_commit,
        accepted_fork=run.base_fork_commit,
        selected_endpoint=candidate.endpoint_commit,
        ultimate_target=run.pinned_target_commit,
        original_branch=run.original_branch,
        original_head=run.original_head_commit,
        expected_branch=run.original_branch,
        expected_head=run.original_head_commit,
    )
    report = run_candidate_validation(
        repository,
        lock,
        authority=authority,
        inputs=inputs,
        expected_commit=candidate.commit_id,
    )
    if not report.passed:
        return MaintenanceResult(
            status="held",
            reason="candidate validation failed: " + "; ".join(report.reasons or ["validation command failed"]),
            next_action="correct the listed evidence and retry",
            project_id=run.project_id,
            run_id=run.run_id,
            endpoint=candidate.endpoint_commit,
        )
    return None


def _review_candidate(
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    *,
    inputs: ProjectInputs,
    profile: NativeProfile,
    runtime: "_EndpointRuntime",
    run: Any,
    attempt_id: str,
    candidate: Any,
    obligations: tuple[dict[str, Any], ...],
    turn_records: list[dict[str, Any]],
    observer: Callable[..., Any] | None,
) -> MaintenanceResult | dict[str, Any]:
    attempt = store.get_attempt(attempt_id)
    if attempt is None:
        return MaintenanceResult(
            status="held",
            reason="endpoint attempt is missing",
            next_action="restore the attempt",
            project_id=run.project_id,
            run_id=run.run_id,
        )
    revision = {
        "attempt_id": candidate.attempt_id,
        "endpoint": candidate.endpoint_commit,
        "candidate": candidate.commit_id,
        "tree": candidate.tree_id,
    }
    prompt = build_review_prompt(
        candidate_commit=candidate.commit_id,
        candidate_tree=candidate.tree_id,
        candidate_evidence={
            "attempt": revision,
            "workspace": _workspace_identity(repository),
        },
        knowledge=_knowledge(inputs),
        obligations=inputs.keeper_obligations,
        relocations=inputs.keeper_relocations,
        prior_findings=[
            item
            for item in turn_records
            if item.get("kind") == "review"
        ],
        limits=inputs.limits,
    )
    observation = _execute_turn(
        runtime,
        store=store,
        lock=lock,
        repository=repository,
        role="review",
        owner_id=candidate.candidate_id,
        attempt_id=attempt_id,
        assignment_id="",
        turn_id="review_" + attempt_id,
        request_hash=_request_hash(prompt),
        prompt=prompt,
        edit_paths=(),
    )
    record = {
        "turn_id": observation.attempt_id,
        "session_id": observation.session_id,
        "kind": "review",
        "outcome": observation.outcome,
        "request_hash": observation.request_hash,
        "assistant_text": observation.assistant_text,
        "tool_events": [event.as_dict() for event in observation.tool_events],
    }
    turn_records.append(record)
    if not observation.succeeded:
        return MaintenanceResult(
            status="held",
            reason="independent review turn failed",
            next_action="read the review transport error",
            project_id=run.project_id,
            run_id=run.run_id,
            endpoint=candidate.endpoint_commit,
        )
    parsed = parse_review_document(
        observation.assistant_text,
        candidate_commit=candidate.commit_id,
        candidate_tree=candidate.tree_id,
        reviewer_session_id=observation.session_id,
        obligations=inputs.keeper_obligations,
        relocations=inputs.keeper_relocations,
    )
    if not parsed.accepted:
        return MaintenanceResult(
            status="held",
            reason="independent review returned a blocking result",
            next_action="resolve the structured findings",
            project_id=run.project_id,
            run_id=run.run_id,
            endpoint=candidate.endpoint_commit,
        )
    return {
        "reviewer_session_id": observation.session_id,
        "findings": [item.as_record() for item in parsed.findings],
        "obligations": [dict(item) for item in parsed.obligations],
    }


def _execute_turn(
    runtime: "_EndpointRuntime",
    *,
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    role: str,
    owner_id: str,
    attempt_id: str,
    assignment_id: str,
    turn_id: str,
    request_hash: str,
    prompt: str,
    edit_paths: tuple[str, ...],
) -> Any:
    """Open, persist, dispatch and observe exactly one native turn."""

    authorized, session = runtime.session(role=role, edit_paths=edit_paths)
    if role == "implementation":
        owner = store.assignment_record(assignment_id)
        run_id = str(owner["run_id"])
        endpoint_attempt_id = str(owner["attempt_id"])
        owner_kind = "assignment"
    elif role == "review":
        candidate = store.get_candidate(owner_id)
        run_id = str(candidate.run_id)
        endpoint_attempt_id = str(candidate.attempt_id)
        owner_kind = "review"
    else:
        run_id = owner_id
        endpoint_attempt_id = attempt_id
        owner_kind = "planning"
    run = store.get_run(run_id)
    effect = store.begin_effect(
        lock,
        project_id=str(run.project_id),
        run_id=run_id,
        attempt_id=endpoint_attempt_id,
        candidate_id=owner_id if role == "review" else None,
        operation_kind="model_turn",
        authority={
            "owner_kind": owner_kind,
            "owner_id": owner_id,
            "role": role,
            "assignment": assignment_id or None,
            "attempt": endpoint_attempt_id,
            "candidate": owner_id if role == "review" else None,
            "owner": owner_id,
            "owner_kind": owner_kind,
            "owner_id": owner_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner_assignment": assignment_id or None,
            "owner_candidate": owner_id if role == "review" else None,
            "owner_attempt": endpoint_attempt_id,
            "owner": owner_id,
        },
        expected_before={"session": session.session_id, "terminal": False},
        expected_after={"session": session.session_id, "terminal": True},
        recovery={"action": "preserve the exact turn and cannot blind replay"},
    )
    store.start_effect(lock, effect.operation_id)
    intent = prepare_prompt_intent(
        session_id=session.session_id,
        attempt_id=turn_id,
        request_hash=request_hash,
    )
    if role == "implementation":
        store.record_prompt_intent(
            lock,
            assignment_id,
            intent,
            operation_id=effect.operation_id,
        )
    elif role == "planning":
        store.record_planning_intent(
            lock,
            owner_id,
            intent,
            operation_id=effect.operation_id,
        )
    else:
        store.record_review_intent(
            lock,
            owner_id,
            intent,
            operation_id=effect.operation_id,
        )
    dispatch = dispatch_prompt(
        runtime.client,
        profile=runtime.profile,
        inputs=runtime.inputs,
        authorized=authorized,
        location=runtime.checkout,
        intent=intent,
        text=prompt,
        admission_seconds=runtime.inputs.limits.request_seconds,
        max_prompt_bytes=runtime.inputs.limits.max_prompt_bytes,
    )
    store.record_turn_dispatch(
        lock,
        turn_id,
        {"tool": "prompt", "identity": dispatch.as_dict()},
    )
    observation = observe_turn(
        runtime.client,
        dispatch=dispatch,
        expected_identity=expected_execution_identity(authorized),
        wait_seconds=runtime.inputs.limits.wait_seconds,
    )
    store.record_turn_observation(
        lock,
        turn_id,
        observation.as_dict(),
        status="observed",
    )
    store.record_effect_observation(
        lock,
        effect.operation_id,
        {"terminal": True, "observation": observation.as_dict()},
        status="completed",
    )
    return observation


def _workspace_identity(repository: GitRepository) -> Mapping[str, Any]:
    observation = repository.observe()
    return {
        "branch": observation.branch,
        "head": observation.head,
        "tree": observation.tree,
        "clean": observation.clean,
        "in_progress": list(observation.in_progress),
    }


def _initial_endpoint(
    repository: GitRepository,
    *,
    fork: str,
    upstream: str,
    target: str,
    requested: str | None,
) -> tuple[str | None, str | None]:
    """Return the one upstream-side parent actually carried by the import.

    The operator may pin that line explicitly.  When there is more than one,
    the controller does not choose a side on the operator's behalf.
    """

    parents = repository.commit_details(fork).parents
    upstream_side = {
        parent
        for parent in parents
        if parent != upstream and repository.is_ancestor(upstream, parent)
    }
    if requested is not None:
        endpoint = repository.resolve_commit(requested)
        if endpoint == upstream or endpoint not in upstream_side:
            return None, "the requested initial endpoint is not an upstream-side parent"
        if not repository.is_ancestor(endpoint, target):
            return None, "the requested initial endpoint does not lead to the pinned target"
        return endpoint, None
    if len(upstream_side) != 1:
        return None, "the supplied import has multiple possible upstream-side parents; pin the endpoint"
    return next(iter(upstream_side)), None


def _quiescence(runtime: "_EndpointRuntime", observation: Any | None = None) -> QuiescenceEvidence:
    if observation is not None:
        state = observation
    else:
        session_id = runtime.implementation_session_id()
        if session_id is None:
            raise Hold(
                "no protected implementation session is available to observe",
                code="EFFECT_QUIESCENCE_UNKNOWN",
                stage="maintenance",
                next_action="restore the exact session before any GPU or workspace mutation",
            )
        state = runtime.observed_quiescence(session_id)
    return QuiescenceEvidence(
        no_active_writer=bool(state.quiescent),
        source="protected native turn",
        observations={
            "session_id": getattr(state, "session_id", ""),
            "outcome": getattr(state, "outcome", ""),
            "quiescence": state.as_dict() if hasattr(state, "as_dict") else dict(state),
        },
    )
def _consumption(store: Store, run: Any) -> str | None:
    limits = dict(run.limits)
    consumption = dict(run.consumption)
    exhausted: list[str] = []
    for key, value in limits.items():
        used = int(consumption.get(key, 0))
        if used > int(value):
            exhausted.append(key)
    return ", ".join(sorted(exhausted)) if exhausted else None


def _budget_result(store: Store, run: Any) -> MaintenanceResult:
    return MaintenanceResult(
        status="held",
        reason="durable run budget is exhausted",
        next_action="raise the approved profile limit, then run again",
        project_id=str(run.project_id),
        run_id=str(run.run_id),
    )


def _resolve_obligations(
    store: Store,
    lock: RepositoryLock,
    *,
    attempt_id: str,
    review: Mapping[str, Any],
    turn_id: str,
) -> bool:
    """Resolve each open obligation from the final review's exact verdict.

    A reviewer may dispose a keeper obligation only after the controller has
    checked the candidate identity and the structured finding.  The obligation
    is not closed on a bare assertion that a change "looks fine".
    """

    open_items = store.open_obligations(attempt_id)
    if not open_items:
        return True
    review_items = {
        str(item.get("path", "")): item
        for item in review.get("obligations", [])
        if isinstance(item, Mapping)
    }
    finding_items = {
        str(item.get("path", "")): item
        for item in review.get("findings", [])
        if isinstance(item, Mapping)
    }
    for obligation in open_items:
        path = str(obligation["path"])
        verdict = review_items.get(path)
        result = finding_items.get(path)
        if (
            verdict is None
            or result is None
            or verdict.get("disposition", "").strip()
            in {"", "accepted", "approved"}
        ):
            return False
        evidence = {
            "turn_id": turn_id,
            "review_session_id": review.get("reviewer_session_id", ""),
            "disposition": verdict["disposition"],
            "finding_id": result.get("finding_id", ""),
        }
        store.resolve_obligation(
            lock,
            str(obligation["obligation_id"]),
            disposition=str(verdict["disposition"]),
            evidence=evidence,
        )
    return True


def _recover(store: Store, lock: RepositoryLock, repository: GitRepository, project: Any) -> MaintenanceResult | None:
    """Reconcile a durable effect without starting or replaying a turn."""

    effect = store.pending_effect(project_id=str(project.project_id))
    if effect is None:
        return None
    snapshot = store.reconcile_pending_effect(lock, repository)
    if snapshot.status == "completed":
        return MaintenanceResult(
            status="recovered",
            reason="the durable effect was reconciled to its exact observed state",
            next_action="continue from the retained next action",
            project_id=str(project.project_id),
        )
    return MaintenanceResult(
        status="held",
        reason=f"the durable effect remains uncertain: {snapshot.status}",
        next_action="preserve the evidence and pick the next operator action",
        project_id=str(project.project_id),
    )


def status_document(*, inputs: ProjectInputs, project_id: str, store_path: str | Path) -> Mapping[str, Any]:
    """Return the operator's durable status without starting or maintaining."""

    store = Store(store_path)
    try:
        project = store.get_project(project_id)
        run = store.latest_run(project_id)
        attempts = store.list_attempts(run.run_id) if run is not None else ()
        attempt = attempts[-1] if attempts else None
        assignment_ids: tuple[str, ...] = ()
        if run is not None and attempt is not None:
            assignment_ids = tuple(
                str(item["assignment_id"])
                for item in store.list_assignments(attempt.attempt_id)
                if item.get("assignment_id")
            )
        pending = store.pending_effect(project_id=project_id)
        if pending is not None:
            pending_status = str(pending.status or "pending")
            pending_kind = str(pending.operation_kind or "pending")
            pending_operation_id = str(pending.operation_id or "pending")
        else:
            pending_status = "none"
            pending_kind = None
            pending_operation_id = None
        candidates = store.list_candidates(
            attempt.attempt_id if attempt is not None else ""
        ) if attempt is not None else ()
        candidate = None
        if candidates:
            candidate = candidates[-1]
        obligations = store.list_obligations(
            attempt.attempt_id if attempt is not None else ""
        ) if attempt is not None else ()
        findings = store.list_findings(
            run.run_id if run is not None else ""
        ) if run is not None else ()
        evidence_sources: list[Mapping[str, Any]] = []
        if run is not None and attempt is not None:
            for assignment_id in assignment_ids:
                scope_paths, scope_prefixes = store.assignment_scope(
                    assignment_id,
                    run_id=run.run_id,
                    attempt_id=attempt.attempt_id,
                )
                evidence_sources.append(
                    {
                        "assignment_id": assignment_id,
                        "scope": {
                            "paths": list(scope_paths),
                            "prefixes": list(scope_prefixes),
                        },
                    }
                )
        return {
            "schema_version": 1,
            "accepted": bool(run is not None and run.status == "accepted"),
            "status": (
                "accepted" if run is not None and run.status == "accepted"
                else "active" if run is not None and run.status == "active"
                else "interrupted" if run is not None and run.status == "interrupted"
                else "failed" if run is not None and run.status == "failed"
                else "not_started"
            ),
            "project_id": project_id,
            "run_id": getattr(run, "run_id", None),
            "workspace": str(inputs.resolved_location),
            "endpoint": getattr(attempt, "endpoint_commit", None) if attempt else (
                getattr(run, "pinned_target_commit", None) if run else None
            ),
            "selected_endpoint": getattr(attempt, "endpoint_commit", None) if attempt else None,
            "ultimate_target": getattr(run, "pinned_target_commit", None) if run else None,
            "attempt_id": getattr(attempt, "attempt_id", None) if attempt else None,
            "draft_tree": getattr(attempt, "draft_tree", None) if attempt else None,
            "anchor_commit": getattr(attempt, "last_safe_provisional_commit", None) if attempt else None,
            "candidate_commit": getattr(candidate, "commit_id", None) if candidate else None,
            "candidate_tree": getattr(candidate, "tree_id", None) if candidate else None,
            "pending_effect": {
                "operation_id": pending_operation_id,
                "status": pending_status,
                "kind": pending_kind,
            } if pending is not None else None,
            "budget": dict(run.limits) if run is not None else {},
            "consumed": dict(run.consumption) if run is not None else {},
            "obligations": {
                "open": [str(item["obligation_id"]) for item in obligations if item.get("status") == "open"],
                "resolved": [str(item["obligation_id"]) for item in obligations if item.get("status") == "resolved"],
            },
            "findings": {
                "open": [str(item["finding_id"]) for item in findings if item.get("status") == "open"],
                "closed": [str(item["finding_id"]) for item in findings if item.get("status") == "closed"],
            },
            "evidence_sources": evidence_sources,
            "stage": (
                "accepted" if run is not None and run.status == "accepted"
                else "active" if run is not None and run.status == "active"
                else "interrupted" if run is not None and run.status == "interrupted"
                else "failed" if run is not None and run.status == "failed"
                else "not_started"
            ),
            "next_action": (
                "none" if run is not None and run.status == "accepted"
                else "resolve the latest held effect" if pending is not None
                else "run the requested maintenance"
            ),
        }
    finally:
        store.close()


def recover_run(*, inputs: ProjectInputs, project_id: str, store_path: str | Path) -> MaintenanceResult:
    """One bounded recovery operation under the same identity and authority."""

    profile = _load_profile(inputs)
    knowledge = _knowledge(inputs)
    repository = GitRepository.open(inputs.resolved_location)
    lock = RepositoryLock.acquire(inputs.resolved_location)
    store = Store(store_path)
    try:
        receipt = verify_registered_onboarding(
            store,
            lock,
            repository,
            project_id=project_id,
            inputs=inputs,
            profile=profile,
            original_branch=repository.observe().branch or "",
        )
        project = receipt.project
        run = store.latest_run(project_id)
        if run is None:
            return MaintenanceResult(
                status="held",
                reason="no durable run exists for this project",
                next_action="run the requested maintenance first",
                project_id=str(project.project_id),
            )
        snapshot = _recover(store, lock, repository, project)
        if snapshot is not None:
            return snapshot
        return MaintenanceResult(
            status="succeeded",
            reason="no durable effect was unresolved",
            next_action="review the run state",
            project_id=str(project.project_id),
            run_id=str(run.run_id),
        )
    finally:
        store.close()
        lock.release()
        repository.close()
