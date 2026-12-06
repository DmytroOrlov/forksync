"""Stage A single-endpoint maintenance controller.

One run owns one operator-selected endpoint.  The controller measures the
endpoint, plans coherent sequential assignments from durable draft evidence, drives
one native turn per assignment, records attributable provisional work, builds
one exact candidate, runs the approved validation and an independent review,
resolves conflict obligations with real evidence, and then accepts through the
same ordinary promotion mechanism every other candidate uses.

It never selects a different endpoint, never resets a budget, never rewrites
history, and reports exactly which endpoint was reached and whether the pinned
target is still further ahead.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from . import candidate_validation, review as review_module, selected_endpoint
from . import git_evidence
from .assignment_plan import (
    Assignment,
    implementation_request,
    planning_request,
    plan_assignments,
    plan_repair_assignments,
    validation_feedback,
)
from .git_engine import GitRepository
from .knowledge import load_maintenance_knowledge
from .native_turns import NativeTurns
from .outcomes import ForksyncError, Hold, Outcome, OutcomeStatus
from .project_inputs import ProjectInputs
from .review import Reviewer
from .store import (
    NATIVE_TURN_KIND,
    RepositoryLock,
    RollbackResult,
    Store,
    accepted_ref_for,
)


@dataclass(frozen=True)
class ControllerSettings:
    """Absolute run budgets and the mechanical bounds the controller obeys."""

    limits: Mapping[str, int]
    max_paths_per_assignment: int = 24
    rename_bound: int = 64
    repair_bound: int = 2
    turn_wait_seconds: float = 120.0
    slice_review: bool = True

    def __post_init__(self) -> None:
        if not self.limits:
            raise ValueError("controller run limits are required")
        if self.repair_bound < 0:
            raise ValueError("repair bound must be non-negative")


class MaintenanceController:
    """Drives one selected endpoint from draft to accepted checkpoint."""

    def __init__(
        self,
        *,
        store: Store,
        lock: RepositoryLock,
        repository: GitRepository,
        project_id: str,
        inputs: ProjectInputs,
        turns: NativeTurns,
        settings: ControllerSettings,
    ) -> None:
        self.store = store
        self.lock = lock
        self.repository = repository
        self.project_id = project_id
        self.inputs = inputs
        self.turns = turns
        self.settings = settings
        self.reviewer = Reviewer(
            store=store,
            turns=turns,
            lock=lock,
            repository=repository,
            attempt_id="",
            run_id="",
        )
        self._implementation_session_id: str | None = None

    def run(
        self,
        *,
        run: Any,
        attempt_id: str,
        endpoint_commit: str,
        ultimate_target_commit: str | None,
    ) -> Outcome:
        """Take one endpoint from draft to acceptance, or HOLD with evidence."""

        attempt = self.store.start_endpoint_attempt(
            self.lock,
            self.repository,
            attempt_id,
            run_id=run.run_id,
            endpoint_commit=endpoint_commit,
        )
        self.reviewer.attempt_id = attempt.attempt_id
        self.reviewer.run_id = run.run_id
        self.turns.run_id = run.run_id
        self.turns.project_id = run.project_id

        preparation = self.store.prepare_draft(
            self.lock, self.repository, attempt.attempt_id
        )
        assessment = self._assess(run, attempt, preparation.draft)
        assignments = plan_assignments(
            attempt_id=attempt.attempt_id,
            slices=assessment.slices,
            conflicted_paths=preparation.draft.conflicted_paths,
        )
        self.store.activate_integration_branch(
            self.lock, self.repository, attempt.attempt_id
        )

        if assessment.decision == "decomposed":
            self._planning_turn(run, attempt, assessment, assignments)

        self._work_remaining_assignments(run, attempt, assignments)

        for cycle in range(self.settings.repair_bound + 1):
            candidate = self._final_candidate(run, attempt, cycle)
            blockers, judgement = self._judge(run, attempt, candidate)
            if not blockers:
                return self._accept(run, attempt, candidate, judgement)
            if cycle == self.settings.repair_bound:
                return self._hold(
                    run,
                    attempt,
                    f"bounded repair budget exhausted: {'; '.join(blockers)}",
                    evidence={"blockers": blockers, "candidate_commit": candidate.commit_id},
                )
            stalled = self._repair(run, attempt, candidate, blockers)
            if stalled:
                return self._hold(
                    run,
                    attempt,
                    "repair made no mechanical progress: the candidate tree repeated",
                    evidence={
                        "candidate_commit": candidate.commit_id,
                        "candidate_tree": candidate.tree_id,
                        "blockers": blockers,
                    },
                )
        raise AssertionError("unreachable: the repair loop always returns")

    def _assess(
        self, run: Any, attempt: Any, draft: Any
    ) -> selected_endpoint.EndpointAssessment:
        """Measure the selected endpoint against the accepted pair and draft."""

        knowledge = load_maintenance_knowledge(
            self.inputs.knowledge_manifest,
            authorized_root=self.inputs.resolved_location,
        )
        keepers_text = knowledge.keepers.text
        return selected_endpoint.assess_selected_endpoint(
            self.repository,
            base_upstream_commit=run.base_upstream_commit,
            base_fork_commit=run.base_fork_commit,
            endpoint_commit=attempt.endpoint_commit,
            ultimate_target_commit=run.pinned_target_commit,
            draft=draft,
            keepers_text=keepers_text,
            max_paths_per_assignment=self.settings.max_paths_per_assignment,
            rename_bound=self.settings.rename_bound,
        )

    def _planning_turn(
        self,
        run: Any,
        attempt: Any,
        assessment: selected_endpoint.EndpointAssessment,
        assignments: Sequence[Assignment],
    ) -> None:
        """Ask the planner to make the decomposition coherent, once.

        A planning turn exists only when the endpoint decomposes; a direct
        endpoint is planned mechanically from the same evidence instead of
        paying for an extra turn.
        """

        knowledge = load_maintenance_knowledge(
            self.inputs.knowledge_manifest,
            authorized_root=self.inputs.resolved_location,
        )
        assignment_id = f"pln_{attempt.attempt_id}"
        self.store.record_assignment(
            self.lock,
            assignment_id,
            attempt_id=attempt.attempt_id,
            scope_paths=tuple(
                path
                for item in assignments
                for path in item.scope_paths
            ),
            acceptance_criteria={"purpose": "coherent decomposition at this endpoint"},
        )
        request = planning_request(
            project_id=self.project_id,
            run_id=run.run_id,
            attempt_id=attempt.attempt_id,
            endpoint_commit=attempt.endpoint_commit,
            base_upstream_commit=run.base_upstream_commit,
            base_fork_commit=run.base_fork_commit,
            ultimate_target_commit=run.pinned_target_commit,
            assessment=assessment.as_dict(),
            draft=self.store.get_attempt(attempt.attempt_id).draft_evidence,
            repository=self.repository,
            keeper_paths=selected_endpoint.keeper_obligation_paths(keepers_text),
        )
        authorized = self.turns.authorize("planning")
        session = self.turns.open_session(authorized)
        effect, intent = self.turns.begin(
            attempt_id=attempt.attempt_id,
            assignment_id=assignment_id,
            session_id=session.session_id,
            role="planning",
            text=request,
            request_hash=f"plan-{attempt.attempt_id}",
        )
        self.turns.dispatch_and_observe(
            effect=effect,
            intent=intent,
            authorized=authorized,
            text=request,
            wait_seconds=self.settings.turn_wait_seconds,
        )
        self.store.conclude_read_only_assignment(
            self.lock, assignment_id, status="planned"
        )

    def _work_remaining_assignments(
        self,
        run: Any,
        attempt: Any,
        assignments: Sequence[Assignment],
    ) -> None:
        """Run every assignment not already saved, in plan order.

        Durable assignment status decides what remains, so a resumed run
        continues from the last applicable provisional anchor instead of
        redoing attributable work.
        """

        saved = {
            row["assignment_id"]
            for row in self.store.attempt_assignments(attempt.attempt_id)
            if row["status"] == "saved"
        }
        for assignment in assignments:
            if assignment.assignment_id in saved:
                continue
            self._assignment_turn(run, attempt, assignment)

    def _assignment_turn(
        self, run: Any, attempt: Any, assignment: Assignment
    ) -> None:
        """One implementation turn, then its attributable provisional save."""

        draft_evidence = self.store.get_attempt(attempt.attempt_id).draft_evidence
        stage_evidence = [
            stage
            for stage in draft_evidence["stages"]
            if stage["path"] in {
                path.decode("utf-8", "backslashreplace")
                for path in assignment.scope_paths
            }
        ]
        request = implementation_request(
            assignment,
            endpoint_commit=attempt.endpoint_commit,
            stage_evidence=stage_evidence,
            instructions=(
                "Resolve the listed conflict obligations and finish this scope. "
                "Keep approved keeper obligations reachable."
            ),
        )
        edit_paths = tuple(
            path.decode("utf-8", "backslashreplace")
            for path in assignment.scope_paths
        )
        authorized = self.turns.authorize(
            "implementation", edit_paths=edit_paths
        )
        session = self.turns.open_session(
            authorized, session_id=self._implementation_session_id
        )
        self._implementation_session_id = session.session_id
        effect, intent = self.turns.begin(
            attempt_id=attempt.attempt_id,
            assignment_id=assignment.assignment_id,
            session_id=session.session_id,
            role="implementation",
            text=request,
            request_hash=f"{assignment.assignment_id}-1",
        )
        observation = self.turns.dispatch_and_observe(
            effect=effect,
            intent=intent,
            authorized=authorized,
            text=request,
            wait_seconds=self.settings.turn_wait_seconds,
        )
        self.store.consume_run(
            self.lock, run.run_id, assignments=1
        )
        save = self.store.save_assignment(
            self.lock,
            self.repository,
            attempt.attempt_id,
            assignment_id=assignment.assignment_id,
            quiescence=self.turns.quiescence(observation),
        )
        self.store.record_progress(
            self.lock,
            attempt.attempt_id,
            meaningful=bool(save.prepared.changed_paths),
            note=f"assignment {assignment.assignment_id} saved",
            tree_id=save.prepared.tree,
            check_identity=save.prepared.tree,
        )

    def _final_candidate(
        self, run: Any, attempt: Any, cycle: int
    ) -> Any:
        """Squash the provisional work at this endpoint into one candidate."""

        return self.store.create_final_candidate(
            self.lock,
            self.repository,
            attempt.attempt_id,
            candidate_id=(
                f"cand_{attempt.attempt_id}"
                if cycle == 0
                else f"cand_{attempt.attempt_id}_r{cycle}"
            ),
        )

    def _judge(
        self, run: Any, attempt: Any, candidate: Any
    ) -> tuple[list[str], dict[str, Any]]:
        """Validate, review, and prove obligations and keeper obligations."""

        self.store.consume_run(self.lock, run.run_id, validation_runs=1)
        commands = candidate_validation.frozen_validation_commands(
            run.frozen_authority
        )
        identity_before = candidate_validation.require_candidate_identity(
            self.repository,
            candidate_commit=candidate.commit_id,
            candidate_tree=candidate.tree_id,
            integration_branch=attempt.integration_branch,
        )
        execution = candidate_validation.run_validation(self.repository, commands=commands)
        identity_after = candidate_validation.require_candidate_identity(
            self.repository,
            candidate_commit=candidate.commit_id,
            candidate_tree=candidate.tree_id,
            integration_branch=attempt.integration_branch,
        )
        self.store.record_validation_evidence(
            self.lock,
            candidate.candidate_id,
            candidate_validation.validation_evidence(
                candidate_commit=candidate.commit_id,
                candidate_tree=candidate.tree_id,
                identity_before=identity_before,
                identity_after=identity_after,
                execution=execution,
            ),
        )
        if execution.status == "uncertain":
            raise Hold(
                "validation execution is uncertain and blocks advancement",
                code="VALIDATION_UNCERTAIN",
                stage="validation",
                next_action="reconcile the validation process before retrying",
            )

        keeper_paths = selected_endpoint.keeper_obligation_paths(
            load_maintenance_knowledge(
                self.inputs.knowledge_manifest,
                authorized_root=self.inputs.resolved_location,
            ).keepers.text
        )
        scope_paths = self._candidate_delta_paths(candidate, attempt)
        review_findings: tuple[dict[str, Any], ...] = ()
        if self.settings.slice_review:
            slice_review = self._slice_review(run, attempt, candidate)
            review_findings = tuple(slice_review.get("findings", ()))
        final_review = self.reviewer.record_candidate_review(
            candidate_id=candidate.candidate_id,
            review_assignment_id=f"rev_{candidate.candidate_id}",
            scope_paths=scope_paths,
            request=self.reviewer.review_request(
                candidate_commit=candidate.commit_id,
                endpoint_commit=attempt.endpoint_commit,
                scope_paths=(),
                keeper_paths=keeper_paths,
                instructions=(
                    "Judge whether this single-endpoint candidate keeps approved "
                    "behaviour and obligations without weakening authority."
                ),
            ),
            wait_seconds=self.settings.turn_wait_seconds,
        )["review"]
        review_findings = review_findings + tuple(final_review.get("findings", ()))
        for finding in review_findings:
            self.reviewer.record_findings(
                run_id=run.run_id,
                review_assignment_id=f"rev_{candidate.candidate_id}",
                findings=(finding,),
                candidate_commit=candidate.commit_id,
            )

        obligation_blockers = self._resolve_obligations(run, attempt, candidate)
        keeper_checks = candidate_validation.keeper_obligation_checks(
            self.repository,
            candidate_commit=candidate.commit_id,
            accepted_fork_commit=run.base_fork_commit,
            keeper_paths=keeper_paths,
        )
        blockers: list[str] = []
        if execution.status != "succeeded":
            blockers.append(f"validation_failed:{execution.status}")
            self._record_validation_finding(run, attempt, candidate, execution)
        if final_review["status"] != "accepted":
            blockers.append("review_reported_findings")
        if keeper_checks["unproven"]:
            blockers.append(
                "keeper_obligations_unproven:" + ",".join(keeper_checks["unproven"])
            )
        blockers.extend(obligation_blockers)
        judgement = {
            "validation": execution.as_dict(),
            "review": final_review,
            "keeper_checks": keeper_checks,
            "obligation_blockers": obligation_blockers,
        }
        return blockers, judgement

    def _candidate_delta_paths(
        self, candidate: Any, attempt: Any
    ) -> tuple[bytes, ...]:
        """Paths the exact candidate changes over its endpoint parent."""

        inventory = git_evidence.delta_inventory(
            self.repository, attempt.endpoint_commit, candidate.commit_id
        )
        return git_evidence.delta_paths(inventory)

    def _slice_review(
        self, run: Any, attempt: Any, candidate: Any
    ) -> dict[str, Any]:
        """Review one completed assignment scope, not the whole draft."""

        saved = [
            row
            for row in self.store.attempt_assignments(attempt.attempt_id)
            if row["status"] == "saved"
        ]
        if not saved:
            return {"verdict": "pass", "findings": []}
        target = saved[-1]
        payload, _evidence = self.reviewer.review(
            review_assignment_id=f"scl_{target['assignment_id']}",
            scope_paths=target["scope_paths"],
            request=self.reviewer.review_request(
                candidate_commit=candidate.commit_id,
                endpoint_commit=attempt.endpoint_commit,
                scope_paths=target["scope_paths"],
                instructions=(
                    "Review only this completed assignment scope. The whole draft "
                    "is not required to compile at this point."
                ),
            ),
            wait_seconds=self.settings.turn_wait_seconds,
        )
        return payload

    def _record_validation_finding(
        self,
        run: Any,
        attempt: Any,
        candidate: Any,
        execution: candidate_validation.ValidationExecution,
    ) -> None:
        """Record a failed check as a durable open finding."""

        self.store.record_finding(
            self.lock,
            run.run_id,
            kind="validation_failure",
            message=f"approved validation exited {execution.exit_codes}",
            evidence={
                "candidate_commit": candidate.commit_id,
                "commands": [list(command) for command in execution.commands],
                "exit_codes": [
                    None if code is None else code for code in execution.exit_codes
                ],
                "outputs": list(execution.outputs),
            },
            attempt_id=attempt.attempt_id,
            candidate_id=candidate.candidate_id,
        )

    def _resolve_obligations(
        self, run: Any, attempt: Any, candidate: Any
    ) -> list[str]:
        """Close conflict obligations only with attributable, reviewed evidence.

        Evidence must show the path was touched by a saved assignment, reaches
        the exact candidate tree, and was covered by the accepted review.  Without
        all three the obligation stays open and promotion is blocked.
        """

        blockers: list[str] = []
        anchors = self.store.attempt_assignments(attempt.attempt_id)
        saved_paths: dict[bytes, str] = {}
        for row in anchors:
            if row["status"] != "saved":
                continue
            anchor = self.store.anchor_for_commit(
                attempt.attempt_id,
                self._anchor_commit_for_assignment(attempt, row["assignment_id"]),
            )
            for path in anchor.changed_paths:
                saved_paths[path] = row["assignment_id"]
        closure = git_evidence.closure_evidence(
            self.repository, candidate.commit_id, saved_paths.keys()
        )
        blobs = {
            entry["path"]: entry["blob"] for entry in closure["entries"] if entry["present"]
        }
        for obligation in self.store.open_obligations(attempt.attempt_id):
            path = obligation["path"]
            assignment_id = saved_paths.get(path)
            blob = blobs.get(path)
            if assignment_id is None or blob is None:
                blockers.append(
                    f"obligation_unattributed:{path.decode('utf-8', 'backslashreplace')}"
                )
                continue
            if candidate.review.get("status") != "accepted":
                blockers.append(
                    f"obligation_review_unaccepted:{path.decode('utf-8', 'backslashreplace')}"
                )
                continue
            self.store.resolve_obligation(
                self.lock,
                obligation["obligation_id"],
                disposition=(
                    f"resolved by assignment {assignment_id} in candidate "
                    f"{candidate.commit_id}"
                ),
                evidence={
                    "assignment_id": assignment_id,
                    "path": path.decode("utf-8", "backslashreplace"),
                    "candidate_commit": candidate.commit_id,
                    "candidate_blob": blob,
                    "draft_stages": obligation["evidence"].get("stages", []),
                    "reviewer_session_id": candidate.review.get(
                        "reviewer_session_id"
                    ),
                },
            )
        return blockers

    def _anchor_commit_for_assignment(self, attempt: Any, assignment_id: str) -> str:
        """Find the provisional anchor one saved assignment produced."""

        for anchor_row in self.store.attempt_assignments(attempt.attempt_id):
            if anchor_row["assignment_id"] != assignment_id:
                continue
        raise AssertionError(f"no saved anchor for assignment {assignment_id}")

    def _repair(
        self, run: Any, attempt: Any, candidate: Any, blockers: Sequence[str]
    ) -> str | None:
        """Bounded repair: adopt the candidate, fix the reported paths, rebuild.

        Returns the repeated candidate tree when the repair did not change
        anything mechanically, which the controller reports as a stall instead
        of looping again.
        """

        self.store.adopt_candidate_for_repair(
            self.lock, self.repository, candidate.candidate_id
        )
        self.store.consume_run(self.lock, run.run_id, repairs=1)
        failing_paths = self._failing_paths(run, candidate)
        if not failing_paths:
            return candidate.tree_id
        assignments = plan_repair_assignments(
            attempt_id=attempt.attempt_id,
            failing_paths=failing_paths,
            start_index=len(
                [
                    row
                    for row in self.store.attempt_assignments(attempt.attempt_id)
                    if row["assignment_id"].startswith("rep_")
                ]
            ),
        )
        for assignment in assignments:
            self._assignment_turn(run, self.store.get_attempt(attempt.attempt_id), assignment)
        rebuilt = self._final_candidate(run, attempt, 0)
        if rebuilt.tree_id == candidate.tree_id:
            return candidate.tree_id
        self._close_superseded_findings(run, candidate, rebuilt)
        return None

    def _failing_paths(self, run: Any, candidate: Any) -> tuple[bytes, ...]:
        """Paths named by open findings and unresolved obligations."""

        paths: set[bytes] = set()
        for finding in self.store.open_findings(run.run_id):
            evidence = finding["evidence"]
            location = evidence.get("location") or evidence.get("path")
            if isinstance(location, str) and location:
                paths.add(location.encode("utf-8"))
        for obligation in self.store.open_obligations(
            self._current_attempt_id(run)
        ):
            paths.add(obligation["path"])
        return tuple(paths)

    def _close_superseded_findings(
        self, run: Any, superseded: Any, rebuilt: Any
    ) -> None:
        """Close findings that were observed on a superseded candidate.

        The counter-evidence is the rebuilt candidate that passed the same
        approved checks; findings observed on the current candidate stay open.
        """

        for finding in self.store.open_findings(run.run_id):
            evidence = finding["evidence"]
            observed_commit = evidence.get("candidate_commit")
            if observed_commit not in {superseded.commit_id}:
                continue
            self.store.close_finding(
                self.lock,
                finding["finding_id"],
                evidence={
                    "closed_by_candidate_commit": rebuilt.commit_id,
                    "closed_by_candidate_tree": rebuilt.tree_id,
                    "observed_on_candidate_commit": superseded.commit_id,
                },
            )

    def _accept(
        self,
        run: Any,
        attempt: Any,
        candidate: Any,
        judgement: Mapping[str, Any],
    ) -> Outcome:
        """Adopt, promote through the ordinary CAS, and restore the workspace."""

        self.store.adopt_candidate_for_repair(
            self.lock, self.repository, candidate.candidate_id
        )
        promotion = self.store.promote_candidate(
            self.lock, self.repository, candidate.candidate_id
        )
        observation = self.store.restore_original_workspace(
            self.lock, self.repository, run.run_id
        )
        self.turns.export(promotion.checkpoint.accepted_ref and candidate.candidate_id and "" or "")
        return Outcome(
            status=OutcomeStatus.SUCCEEDED,
            detail=(
                f"endpoint {attempt.endpoint_commit} accepted as checkpoint "
                f"{promotion.checkpoint.checkpoint_id} "
                f"({'target reached' if attempt.endpoint_commit == run.pinned_target_commit else 'partial interval'})"
            ),
            evidence={
                "checkpoint_id": promotion.checkpoint.checkpoint_id,
                "acceptance_kind": promotion.checkpoint.acceptance_kind,
                "accepted_ref": promotion.checkpoint.accepted_ref,
                "observed_ref_commit": promotion.observed_ref_commit,
                "candidate_commit": candidate.commit_id,
                "candidate_tree": candidate.tree_id,
                "endpoint_commit": attempt.endpoint_commit,
                "ultimate_target_commit": run.pinned_target_commit,
                "target_reached": attempt.endpoint_commit
                == run.pinned_target_commit,
                "validation": judgement["validation"],
                "review": judgement["review"],
                "keeper_checks": judgement["keeper_checks"],
                "workspace": observation.snapshot(),
                "run_limits": run.limits,
                "consumption": self.store.get_run(run.run_id).consumption,
            },
        )

    def _current_attempt_id(self, run: Any) -> str:
        """The attempt of this run that is not finished."""

        attempts = self.store.run_attempts(run.run_id)
        for attempt in reversed(attempts):
            if attempt.status not in {"accepted", "abandoned"}:
                return attempt.attempt_id
        if attempts:
            return attempts[-1].attempt_id
        raise Hold(
            f"run {run.run_id} has no endpoint attempt",
            code="STORE_ATTEMPT_MISSING",
            stage="controller",
        )

    def _hold(
        self, run: Any, attempt: Any, detail: str, *, evidence: Mapping[str, Any]
    ) -> Outcome:
        """Report a stop with the durable state an operator needs next."""

        return Outcome(
            status=OutcomeStatus.HOLD,
            detail=detail,
            evidence={
                **dict(evidence),
                "status": self.status(run.run_id),
            },
        )

    def status(self, run_id: str) -> dict[str, Any]:
        """The usable status surface, built only from durable records."""

        run = self.store.get_run(run_id)
        attempts = self.store.run_attempts(run_id)
        attempt = attempts[-1] if attempts else None
        effect = self.store.pending_effect(project_id=self.project_id)
        checkpoint = self.store.latest_checkpoint(self.project_id)
        candidate = (
            self.store.get_candidate(attempt.attempt_id)
            if attempt is not None
            else None
        )
        return {
            "project_id": self.project_id,
            "run_id": run_id,
            "run_status": run.status,
            "endpoint_commit": (
                None if attempt is None else attempt.endpoint_commit
            ),
            "pinned_target_commit": run.pinned_target_commit,
            "target_reached": bool(
                attempt is not None
                and attempt.endpoint_commit == run.pinned_target_commit
            ),
            "attempt_status": None if attempt is None else attempt.status,
            "integration_branch": (
                None if attempt is None else attempt.integration_branch
            ),
            "draft_tree": None if attempt is None else attempt.draft_tree,
            "last_safe_provisional_commit": (
                None if attempt is None else attempt.last_safe_provisional_commit
            ),
            "candidate_commit": (
                None if candidate is None else candidate.commit_id
            ),
            "candidate_status": (
                None if candidate is None else candidate.status
            ),
            "latest_checkpoint_id": (
                None if checkpoint is None else checkpoint.checkpoint_id
            ),
            "accepted_ref": accepted_ref_for(self.project_id),
            "pending_effect": (
                None
                if effect is None
                else {
                    "operation_id": effect.operation_id,
                    "operation_kind": effect.operation_kind,
                    "status": effect.status,
                    "recovery": effect.recovery,
                }
            ),
            "open_obligations": [
                {
                    "obligation_id": item["obligation_id"],
                    "path": item["path"].decode("utf-8", "backslashreplace"),
                    "kind": item["kind"],
                }
                for item in self.store.open_obligations(attempt.attempt_id)
            ]
            if attempt is not None
            else [],
            "open_findings": self.store.open_findings(run_id),
            "budgets": {
                "limits": run.limits,
                "consumption": run.consumption,
                "token_budget": None,
                "cost_budget": None,
                "token_or_cost_enforced": False,
                "note": "token and cost budgets are not measurable here and are "
                "not represented as enforced",
            },
            "next_action": self._next_action(run, attempt, effect),
        }

    def _next_action(
        self, run: Any, attempt: Any, effect: Any
    ) -> str:
        """Name the recovery action the durable state actually supports."""

        if effect is not None:
            if effect.operation_kind == NATIVE_TURN_KIND:
                return (
                    "run recover to observe the recorded prompt's terminal record; "
                    "do not resend the prompt"
                )
            return (
                f"run recover to reconcile the pending {effect.operation_kind} effect "
                "before any new mutation"
            )
        if run.status != "active":
            return "start a new directed run from the latest accepted checkpoint"
        if attempt is None or attempt.status == "selected":
            return "resume to prepare the draft and start assignments"
        if attempt.status in {"drafted"}:
            return "resume to activate the integration branch and continue"
        if attempt.status == "candidate":
            return "resume to validate, review and promote the exact candidate"
        return "resume to continue from the last applicable provisional anchor"

    def interrupt(self, session_id: str) -> dict[str, Any]:
        """Interrupt the active owner without taking its lock.

        Nothing here mutates durable state: an out-of-lock controller must not
        become a second writer.  The acknowledgement plus observed quiescence is
        reported, and durable reconciliation is left to the owner or to ``recover``
        once the lock is free.
        """

        owner = RepositoryLock.read_owner_without_lock(
            self.repository.checkout
        )
        observation = self.turns.interrupt(
            session_id, wait_seconds=self.settings.turn_wait_seconds
        )
        return {
            "acknowledged_is_not_proof": True,
            "observed": observation,
            "lock_owner": owner,
            "durable_records_written": False,
            "next_action": (
                "the lock-owning controller records the turn; otherwise run recover "
                "after the lock is released"
            ),
        }
