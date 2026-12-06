"""One owner-side native turn: durable intent first, then the POST, then observation.

The ordering is the safety property.  The pending effect is created first, then
the prompt intent links that ``operation_id``, and only then is the prompt sent.
A controller that dies after the POST is therefore reconciled by *observing*
the native session, never by resending the prompt.

The store owns the records; this module drives one turn at a time, reports what
was observed, and converts an observed turn into the quiescence evidence that
later durable mutations require.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .git_engine import GitRepository
from .outcomes import Hold
from .project_inputs import ProjectInputs
from .runtime.authority import AuthorizedRole, NativeProfile, authorize_role
from .runtime.native import NativeHTTPClient
from .runtime.session import (
    PromptDispatch,
    Quiescence,
    SessionIdentity,
    TurnObservation,
    expected_execution_identity,
    interrupt_and_reconcile,
    export_session,
    get_session_identity,
    get_verified_session,
    observe_quiescence,
    observe_turn,
    prepare_prompt_intent,
    dispatch_prompt,
    replace_permissions,
)
from .runtime.session import create_session
from .store import NATIVE_TURN_KIND, QuiescenceEvidence, RepositoryLock, Store


class NativeTurns:
    """Turn broker for one run: sessions, durable intent, observation."""

    def __init__(
        self,
        *,
        store: Store,
        lock: RepositoryLock,
        repository: GitRepository,
        profile: NativeProfile,
        inputs: ProjectInputs,
        client: NativeHTTPClient,
        run_id: str,
    ) -> None:
        self.store = store
        self.lock = lock
        self.repository = repository
        self.profile = profile
        self.inputs = inputs
        self.client = client
        self.run_id = run_id
        self.project_id = store.get_run(run_id).project_id

    def authorize(
        self, role: str, *, edit_paths: tuple[str, ...] = ()
    ) -> AuthorizedRole:
        """Canonical ruleset for one approved role at the authorized checkout."""

        return authorize_role(
            self.profile,
            self.inputs,
            role=role,
            edit_paths=tuple(edit_paths),
        )

    def open_session(
        self, authorized: AuthorizedRole, *, session_id: str | None = None
    ) -> SessionIdentity:
        """Create a fresh session, or replace a known session's whole ruleset."""

        if session_id is None:
            return create_session(
                self.client,
                authorized,
                location=self.inputs.resolved_location,
            )
        return replace_permissions(
            self.client,
            session_id=session_id,
            authorized=authorized,
            location=self.inputs.resolved_location,
        )

    def turn_token(self, attempt_id: str, assignment_id: str) -> str:
        """Name the next turn of one assignment without inventing history.

        The durable native-turn rows already recorded under this assignment
        decide the sequence number, so a resumed controller continues the same
        numbering instead of reusing a turn identity.
        """

        existing = [
            turn
            for turn in self.store.attempt_native_turns(attempt_id)
            if turn["assignment_id"] == assignment_id
        ]
        return f"turn_{assignment_id}_{len(existing) + 1:03d}"

    def begin(
        self,
        *,
        attempt_id: str,
        assignment_id: str,
        session_id: str,
        role: str,
        text: str,
        request_hash: str,
    ) -> tuple[Any, Any]:
        """Record the pending effect and prompt intent before any POST."""

        workspace = self.repository.observe()
        intent = prepare_prompt_intent(
            session_id=session_id,
            attempt_id=self.turn_token(attempt_id, assignment_id),
            request_hash=request_hash,
        )
        effect = self.store.begin_effect(
            self.lock,
            project_id=self.project_id,
            run_id=self.run_id,
            attempt_id=attempt_id,
            candidate_id=None,
            operation_kind=NATIVE_TURN_KIND,
            authority={
                "attempt": attempt_id,
                "assignment": assignment_id,
                "role": role,
                "session_id": session_id,
                "prompt_message_id": intent.prompt_message_id,
                "request_hash": request_hash,
            },
            expected_before={
                "branch": workspace.branch,
                "head": workspace.head,
            },
            expected_after={
                "branch": workspace.branch,
                "head": workspace.head,
                "turn_status": None,
            },
            recovery={
                "action": (
                    "observe the recorded prompt's terminal record in the native "
                    "session; never resend the prompt"
                ),
                "session_id": session_id,
                "prompt_message_id": intent.prompt_message_id,
            },
        )
        self.store.start_effect(self.lock, effect.operation_id)
        self.store.record_prompt_intent(
            self.lock,
            assignment_id,
            intent,
            operation_id=effect.operation_id,
        )
        return effect, intent

    def dispatch_and_observe(
        self,
        *,
        effect: Any,
        intent: Any,
        authorized: AuthorizedRole,
        text: str,
        wait_seconds: float,
    ) -> TurnObservation:
        """Send the already-recorded intent, then observe its terminal turn."""

        self.store.consume_run(self.lock, self.run_id, native_turns=1)
        dispatch = dispatch_prompt(
            self.client,
            profile=self.profile,
            inputs=self.inputs,
            authorized=authorized,
            location=self.inputs.resolved_location,
            intent=intent,
            text=text,
            admission_seconds=min(10.0, wait_seconds),
        )
        self.store.record_turn_dispatch(
            self.lock,
            intent.attempt_id,
            {
                "operation_id": effect.operation_id,
                "admission_quiescence": dispatch.admission_quiescence.as_dict(),
                "acknowledgement": dispatch.as_dict(),
            },
        )
        observation = observe_turn(
            self.client,
            dispatch=dispatch,
            expected_identity=expected_execution_identity(authorized),
            wait_seconds=wait_seconds,
        )
        self.record_terminal(effect, intent, observation)
        return observation

    def record_terminal(
        self, effect: Any, intent: Any, observation: TurnObservation
    ) -> None:
        """Bind the observed terminal turn to both the turn and the effect."""

        status = "observed" if observation.succeeded else "failed"
        self.store.record_turn_observation(
            self.lock,
            intent.attempt_id,
            observation.as_dict(),
            status=status,
        )
        self.store.record_effect_observation(
            self.lock,
            effect.operation_id,
            {
                "turn_status": status,
                "outcome": observation.outcome,
                "idle_message_id": observation.idle_message_id,
                "assistant_message_ids": list(observation.assistant_message_ids),
                "tool_event_count": len(observation.tool_events),
                "quiescence": observation.quiescence.as_dict(),
            },
            status="completed" if observation.succeeded else "failed",
        )

    def reobserve(self, effect: Any, authorized: AuthorizedRole) -> TurnObservation:
        """Observe an interrupted turn's terminal record without any new POST.

        The durable effect supplies the session and prompt message identity, and
        the session identity is re-read read-only, so attribution stays bound
        to the turn that was already sent.
        """

        session_id = str(effect.authority["session_id"])
        session = get_session_identity(
            self.client,
            authorized,
            session_id=session_id,
            location=self.inputs.resolved_location,
        )
        quiescence = observe_quiescence(
            self.client, session_id, deadline_seconds=10.0
        )
        dispatch = PromptDispatch(
            session_id=session_id,
            prompt_message_id=str(effect.authority["prompt_message_id"]),
            attempt_id=_turn_id_for(self.store, effect.operation_id),
            request_hash=str(effect.authority["request_hash"]),
            session=session,
            admission_quiescence=quiescence,
            acknowledgement={"reconstructed_from": "durable pending effect"},
        )
        return observe_turn(
            self.client,
            dispatch=dispatch,
            expected_identity=expected_execution_identity(authorized),
            wait_seconds=30.0,
        )

    def quiescence(self, observation: TurnObservation) -> QuiescenceEvidence:
        """Prior-writer quiescence taken from the turn's own observation."""

        observed = observation.quiescence
        return QuiescenceEvidence(
            no_active_writer=bool(observed.quiescent),
            source="native-turn-observation",
            observations={
                "session_id": observation.session_id,
                "idle_message_id": observation.idle_message_id,
                "outcome": observation.outcome,
                "active_sessions": list(observed.active_sessions),
                "inbox_items": observed.inbox_items,
                "pending_approvals": observed.pending_approvals,
                "quiescent": observed.quiescent,
            },
        )

    def interrupt(self, session_id: str, *, wait_seconds: float) -> dict[str, Any]:
        """Ask the native session to interrupt, then report observed state.

        An acknowledgement is never proof: the returned quiescence is what the
        session actually showed afterwards, and durable reconciliation still
        has to observe the terminal record.
        """

        observation = interrupt_and_reconcile(
            self.client, session_id=session_id, wait_seconds=wait_seconds
        )
        return observation.as_dict()

    def export(self, session_id: str) -> dict[str, Any]:
        """Keep the native records accessible before teardown."""

        return export_session(self.client, session_id)


def _turn_id_for(store: Store, operation_id: str) -> str:
    """Read the durable native turn identity bound to one pending effect."""

    for turn in store.attempt_native_turns(_attempt_of(store, operation_id)):
        if turn["operation_id"] == operation_id:
            return turn["turn_id"]
    raise Hold(
        f"no durable native turn is bound to effect {operation_id}",
        code="STORE_NATIVE_TURN_UNBOUND",
        stage="recovery",
        next_action="reconcile the pending effect before observing the turn",
    )


def _attempt_of(store: Store, operation_id: str) -> str:
    effect = store.get_effect(operation_id)
    if effect.attempt_id is None:
        raise Hold(
            "pending native-turn effect names no endpoint attempt",
            code="STORE_EFFECT_ATTEMPT_MISSING",
            stage="recovery",
        )
    return str(effect.attempt_id)
