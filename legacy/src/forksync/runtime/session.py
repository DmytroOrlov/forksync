"""Protected native session protocol, attribution and quiescence.

The native prompt response only acknowledges queueing.  Completion is proven
from the current prompt message, the following assistant steps and the terminal
idle marker.  A previous turn, a queued prompt or an idle record alone cannot
satisfy a later assignment.
"""

from __future__ import annotations

from hashlib import sha256
import json
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from ..outcomes import Hold, ProtocolViolation, SecurityViolation
from ..project_inputs import ProjectInputs, ROLES
from .authority import (
    AuthorizedRole,
    NativeProfile,
    authorize_profile,
    canonical_permissions,
)
from .native import NativeHTTPClient


def _new_id(prefix: str) -> str:
    return prefix + uuid.uuid4().hex


def expected_execution_identity(authorized: AuthorizedRole) -> dict[str, str]:
    """Map an authorized role to the assistant identity fields native reports."""

    return {
        "provider": authorized.model["providerID"],
        "model": authorized.model["id"],
        "variant": authorized.model["variant"],
        "agent": authorized.agent,
    }


def _user_message_id() -> str:
    return _new_id("msg_")


def canonical_directory(path: Path | str) -> str:
    return str(Path(path).expanduser().resolve(strict=True))


@dataclass(frozen=True)
class SessionIdentity:
    session_id: str
    agent: str
    model: dict[str, str]
    location: str
    permissions: tuple[dict[str, str], ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "agent": self.agent,
            "model": dict(self.model),
            "location": self.location,
            "permissions": [dict(rule) for rule in self.permissions],
        }


def _model_from_payload(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        raise ProtocolViolation(
            "native session has no model object",
            code="AUTH_EXECUTION_IDENTITY_MISSING",
            stage="session",
        )
    provider = value.get("providerID")
    model = value.get("id")
    variant = value.get("variant")
    if (
        not isinstance(provider, str)
        or not provider
        or not isinstance(model, str)
        or not model
        or not isinstance(variant, str)
        or not variant
    ):
        raise ProtocolViolation(
            "native session model identity is incomplete",
            code="AUTH_EXECUTION_IDENTITY_MISSING",
            stage="session",
        )
    return {"providerID": provider, "id": model, "variant": variant}


def _permissions_from_payload(value: Any) -> tuple[dict[str, str], ...]:
    if not isinstance(value, list):
        raise ProtocolViolation(
            "native session permissions are missing",
            code="AUTH_PERMISSION_READBACK_MISSING",
            stage="session",
        )
    result: list[dict[str, str]] = []
    for rule in value:
        if not isinstance(rule, dict) or set(rule) != {
            "action",
            "resource",
            "effect",
        }:
            raise ProtocolViolation(
                "native permission rule is malformed",
                code="AUTH_PERMISSION_READBACK_MISSING",
                stage="session",
            )
        if not all(
            isinstance(rule[key], str) and rule[key]
            for key in ("action", "resource", "effect")
        ):
            raise ProtocolViolation(
                "native permission rule is incomplete",
                code="AUTH_PERMISSION_READBACK_MISSING",
                stage="session",
            )
        result.append(dict(rule))
    return tuple(result)


def session_identity(
    payload: Mapping[str, Any],
    *,
    expected_id: str,
    expected_agent: str,
    expected_model: Mapping[str, str],
    expected_location: str,
    require_permissions: bool = True,
) -> SessionIdentity:
    """Verify a native session payload against the authorized identity."""

    session_id = payload.get("id")
    agent = payload.get("agent")
    location = payload.get("location")
    if not isinstance(session_id, str) or session_id != expected_id:
        raise SecurityViolation(
            "native session ID does not match the requested identity",
            code="AUTH_SESSION_IDENTITY_MISMATCH",
            stage="session",
        )
    if not isinstance(agent, str) or agent != expected_agent:
        raise SecurityViolation(
            "native session agent does not match the authorized role",
            code="AUTH_AGENT_MISMATCH",
            stage="session",
        )
    model = _model_from_payload(payload.get("model"))
    if model != dict(expected_model):
        raise SecurityViolation(
            "native session model does not match the approved profile",
            code="AUTH_MODEL_MISMATCH",
            stage="session",
        )
    if not isinstance(location, dict):
        raise ProtocolViolation(
            "native session location is missing",
            code="AUTH_SESSION_LOCATION_MISMATCH",
            stage="session",
        )
    directory = location.get("directory")
    if not isinstance(directory, str) or canonical_directory(directory) != expected_location:
        raise SecurityViolation(
            "native session location differs from the authorized checkout",
            code="AUTH_SESSION_LOCATION_MISMATCH",
            stage="session",
        )
    raw_permissions = payload.get("permissions")
    if raw_permissions is None and not require_permissions:
        permissions: tuple[dict[str, str], ...] = ()
    else:
        permissions = _permissions_from_payload(raw_permissions)
    return SessionIdentity(
        session_id=session_id,
        agent=agent,
        model=model,
        location=canonical_directory(directory),
        permissions=permissions,
    )


def create_session(
    client: NativeHTTPClient,
    authorized: AuthorizedRole,
    *,
    location: Path | str,
    session_id: str | None = None,
    deadline_seconds: float | None = None,
) -> SessionIdentity:
    """Create or safely recover the exact authorized session identity."""

    identifier = session_id or _new_id("ses_")
    directory = canonical_directory(location)
    data = client.create_session(
        session_id=identifier,
        agent=authorized.agent,
        model=authorized.model,
        location=directory,
        permissions=authorized.permissions,
        deadline_seconds=deadline_seconds,
    )
    identity = session_identity(
        data,
        expected_id=identifier,
        expected_agent=authorized.agent,
        expected_model=authorized.model,
        expected_location=directory,
    )
    if identity.permissions != authorized.permissions:
        # A repeated create can return an existing session unchanged.  Never
        # adopt mismatched authority merely because the ID was accepted.
        raise Hold(
            "native session creation returned different permissions than requested",
            code="AUTH_PERMISSION_CREATE_MISMATCH",
            stage="session",
            next_action="reconcile the existing session before dispatch",
        )
    return identity


def get_session_identity(
    client: NativeHTTPClient,
    authorized: AuthorizedRole,
    *,
    session_id: str,
    location: Path | str,
    deadline_seconds: float | None = None,
) -> SessionIdentity:
    """Verify owner, agent, model and location without judging permissions."""

    data = client.get_session(session_id, deadline_seconds=deadline_seconds)
    return session_identity(
        data,
        expected_id=session_id,
        expected_agent=authorized.agent,
        expected_model=authorized.model,
        expected_location=canonical_directory(location),
        require_permissions=False,
    )


def get_verified_session(
    client: NativeHTTPClient,
    authorized: AuthorizedRole,
    *,
    session_id: str,
    location: Path | str,
    deadline_seconds: float | None = None,
) -> SessionIdentity:
    identity = get_session_identity(
        client, authorized, session_id=session_id, location=location,
        deadline_seconds=deadline_seconds,
    )
    if identity.permissions != authorized.permissions:
        raise Hold(
            "native session permissions differ from the authorized ruleset",
            code="AUTH_PERMISSION_READBACK_MISMATCH",
            stage="session",
            next_action="reconcile the session permissions before dispatch",
        )
    return identity


def replace_permissions(
    client: NativeHTTPClient,
    *,
    session_id: str,
    authorized: AuthorizedRole,
    location: Path | str,
    quiescence_seconds: float = 10.0,
) -> SessionIdentity:
    """Replace the complete ruleset only after existing authority is settled.

    The old rules need not equal the next rules.  We verify the existing owner,
    agent, model and location, then require no active turn, queued input or
    pending approval before the PATCH effect.
    """

    deadline = time.monotonic() + quiescence_seconds
    get_session_identity(
        client, authorized, session_id=session_id, location=location,
        deadline_seconds=_remaining_admission_seconds(deadline),
    )
    observe_quiescence(
        client, session_id, deadline_seconds=_remaining_admission_seconds(deadline),
    )
    client.update_permissions(
        session_id, authorized.permissions,
        deadline_seconds=_remaining_admission_seconds(deadline),
    )
    return get_verified_session(
        client, authorized, session_id=session_id, location=location,
        deadline_seconds=_remaining_admission_seconds(deadline),
    )


@dataclass(frozen=True)
class Quiescence:
    active_sessions: tuple[str, ...]
    inbox_items: int
    pending_approvals: int

    @property
    def quiescent(self) -> bool:
        return not self.active_sessions and self.inbox_items == 0 and self.pending_approvals == 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "active_sessions": list(self.active_sessions),
            "inbox_items": self.inbox_items,
            "pending_approvals": self.pending_approvals,
            "quiescent": self.quiescent,
        }


def observe_quiescence(
    client: NativeHTTPClient,
    session_id: str,
    *,
    deadline_seconds: float,
    on_active=None,
) -> Quiescence:
    """Expose activity before a target-session wait can replace the sample."""

    deadline = time.monotonic() + float(deadline_seconds)
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "session did not reach an observed quiescent state before the deadline",
                code="AUTH_QUIESCENCE_TIMEOUT",
                stage="session",
                next_action="reconcile active sessions, inbox and pending approvals",
            )
        active = client.active_sessions(deadline_seconds=min(remaining, 10.0))
        if not isinstance(active, dict):
            raise ProtocolViolation(
                "native active-session response is malformed",
                code="RUNTIME_ACTIVE_MALFORMED",
                stage="session",
            )
        active_ids = tuple(sorted(key for key in active if isinstance(key, str)))
        if on_active and active_ids:
            on_active(active_ids)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "session did not reach an observed quiescent state before the deadline",
                code="AUTH_QUIESCENCE_TIMEOUT",
                stage="session",
            )
        inbox = client.inbox(
            session_id, deadline_seconds=min(remaining, 10.0)
        )
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "session did not reach an observed quiescent state before the deadline",
                code="AUTH_QUIESCENCE_TIMEOUT",
                stage="session",
            )
        approvals = client.pending_permissions(
            session_id, deadline_seconds=min(remaining, 10.0)
        )
        observation = Quiescence(
            active_sessions=active_ids,
            inbox_items=len(inbox),
            pending_approvals=len(approvals),
        )
        if (
            session_id not in active_ids
            and observation.inbox_items == 0
            and observation.pending_approvals == 0
        ):
            return observation
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "session did not reach an observed quiescent state before the deadline",
                code="AUTH_QUIESCENCE_TIMEOUT",
                stage="session",
            )
        time.sleep(min(0.2, remaining))


@dataclass(frozen=True)
class ToolEvent:
    call_id: str
    name: str
    status: str
    error: Any = None
    input: Mapping[str, Any] | None = None

    def as_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "id": self.call_id,
            "name": self.name,
            "status": self.status,
        }
        if self.error is not None:
            payload["error"] = self.error
        if self.input is not None:
            payload["input"] = dict(self.input)
        return payload


@dataclass(frozen=True)
class TurnObservation:
    session_id: str
    prompt_message_id: str
    attempt_id: str
    request_hash: str
    outcome: str
    idle_message_id: str
    assistant_message_ids: tuple[str, ...]
    identity: dict[str, str]
    tool_events: tuple[ToolEvent, ...]
    assistant_text: str
    admission: dict[str, Any]
    quiescence: Quiescence
    terminal_error_type: str | None = None
    source: dict[str, Any] | None = None

    @property
    def succeeded(self) -> bool:
        return self.outcome == "succeeded"

    def as_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "prompt_message_id": self.prompt_message_id,
            "attempt_id": self.attempt_id,
            "request_hash": self.request_hash,
            "outcome": self.outcome,
            "idle_message_id": self.idle_message_id,
            "assistant_message_ids": list(self.assistant_message_ids),
            "identity": dict(self.identity),
            "tool_events": [event.as_dict() for event in self.tool_events],
            "assistant_text": self.assistant_text,
            "source": self.source,
            "admission": self.admission,
            "quiescence": self.quiescence.as_dict(),
            **({"terminal_error_type": self.terminal_error_type} if self.terminal_error_type else {}),
        }


def _identity_from_assistant(message: Mapping[str, Any]) -> dict[str, str]:
    agent = message.get("agent")
    model = message.get("model")
    if not isinstance(agent, str) or not agent:
        raise SecurityViolation(
            "assistant message has no actual agent identity",
            code="AUTH_EXECUTION_IDENTITY_MISSING",
            stage="session",
        )
    if not isinstance(model, dict):
        raise SecurityViolation(
            "assistant message has no actual model identity",
            code="AUTH_EXECUTION_IDENTITY_MISSING",
            stage="session",
        )
    provider = model.get("providerID")
    model_id = model.get("id")
    variant = model.get("variant")
    if (
        not isinstance(provider, str)
        or not provider
        or not isinstance(model_id, str)
        or not model_id
        or not isinstance(variant, str)
        or not variant
    ):
        raise SecurityViolation(
            "assistant message model identity is incomplete",
            code="AUTH_EXECUTION_IDENTITY_MISSING",
            stage="session",
        )
    return {
        "provider": provider,
        "model": model_id,
        "variant": variant,
        "agent": agent,
    }


def _tool_events(assistant: Mapping[str, Any]) -> tuple[ToolEvent, ...]:
    content = assistant.get("content")
    if not isinstance(content, list):
        raise ProtocolViolation(
            "assistant message content is malformed",
            code="AUTH_TERMINAL_NOT_OBSERVED",
            stage="session",
        )
    events: list[ToolEvent] = []
    for part in content:
        if not isinstance(part, dict) or part.get("type") != "tool":
            continue
        state = part.get("state")
        if not isinstance(state, dict):
            raise ProtocolViolation(
                "assistant tool state is malformed",
                code="AUTH_TERMINAL_NOT_OBSERVED",
                stage="session",
            )
        status = state.get("status")
        name = part.get("name")
        call_id = part.get("id")
        if (
            not isinstance(status, str)
            or not isinstance(name, str)
            or not isinstance(call_id, str)
        ):
            raise ProtocolViolation(
                "assistant tool identity is malformed",
                code="AUTH_TERMINAL_NOT_OBSERVED",
                stage="session",
            )
        events.append(
            ToolEvent(
                call_id=call_id,
                name=name,
                status=status,
                error=state.get("error"),
                input=state.get("input") if isinstance(state.get("input"), dict) else None,
            )
        )
    return tuple(events)


def _fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def material_tail(messages):
    """Completed compaction is bookkeeping. A synthetic notification can wake a session."""
    return [message for message in messages
            if not (message.get("type") == "compaction" and message.get("status") == "completed")]


def check_continuation(tail, observed):
    """Only settled additional output under the same identity can go to re-review.

    Additional users, tool work or an open interval require separate writer
    reconciliation. No answer in the tail has a fresh dispatch of its own.
    """
    seen = {*observed["assistant_message_ids"], observed["prompt_message_id"], observed["idle_message_id"]}
    for message in tail:
        mid = message.get("id")
        kind = message.get("type")
        if (not isinstance(mid, str) or not mid or mid in seen
                or message.get("sessionID") not in (None, observed["session_id"])
                or kind not in {"synthetic", "assistant", "idle"}):
            raise Hold("unattributed session activity after idle", code="AUTH_ATTRIBUTION_AMBIGUOUS", stage="session")
        seen.add(mid)
        if kind == "assistant":
            if (_identity_from_assistant(message) != observed["identity"] or _tool_events(message)
                    or not (message.get("time") or {}).get("completed")
                    or any(p.get("type") not in {"text", "reasoning"} for p in message["content"])):
                raise Hold("unreconciled assistant work after idle", code="AUTH_ATTRIBUTION_AMBIGUOUS", stage="session")
    if tail[-1].get("type") != "idle":
        raise Hold("native continuation has no terminal idle", code="DIRECTED_WRITER_UNRECONCILED", stage="session")


def _decision_source(messages, start, end, session_id):
    """Preserve native boundaries independently of the human-readable LF report.

    Only the final assistant can speak for this dispatch. Keep its actual text
    parts for strict extraction. Earlier steps need only a reproducible projection
    into the raw export. Ignore timing, token accounting and provider internals.
    """
    user, idle = messages[start], messages[end]
    prompt = user.get("text")
    result = dict(adapter="opencode-session/1", messages=[], terminal_parts=[],
                  prompt_sha256=sha256(prompt.encode()).hexdigest() if isinstance(prompt, str) else None,
                  idle_error=idle.get("error"), idle_id=idle["id"], idle_outcome=idle["outcome"])
    pending_shells = set()
    seen = {user["id"], idle["id"]}
    for message in messages[start + 1:end]:
        kind = message.get("type")
        mid = message.get("id")
        if mid in seen or message.get("sessionID") not in (None, session_id):
            result["conflict"] = "ambiguous native message identity"
        if mid:
            seen.add(mid)
        row = dict(type=kind, id=mid)
        result["messages"].append(row)
        if kind != "assistant":
            row["digest"] = _fingerprint({k: message.get(k) for k in ("text", "summary", "status", "metadata")})
            if kind == "synthetic":
                meta = message.get("metadata")
                meta = meta if isinstance(meta, dict) else {}
                if meta.get("source") == "shell" and meta.get("state") in ("completed", "error", "cancelled"):
                    pending_shells.discard(meta.get("shellID"))
            if kind != "compaction" or message.get("status") != "completed":
                result["terminal_parts"] = []
                result.pop("assistant_id", None)
            continue
        result.pop("last_tool", None)
        row.update(finish=message["finish"], error=message.get("error"), parts=[])
        result.update(assistant_id=mid, terminal_parts=[], finish=row["finish"], error=row["error"])
        for index, part in enumerate(message["content"]):
            tag = part.get("type") if isinstance(part, dict) else None
            if tag not in ("text", "reasoning", "tool"):
                result["conflict"] = "unknown assistant content"
                continue
            item = dict(type=tag, id=part.get("id"))
            row["parts"].append(item)
            if tag == "tool":
                state = part["state"]
                meta = state.get("metadata")
                meta = meta if isinstance(meta, dict) else {}
                item.update(name=part["name"], status=state["status"], state_sha256=_fingerprint(state))
                if meta.get("status") == "running" or (isinstance(state.get("input"), dict)
                                                       and state["input"].get("background") is True):
                    pending_shells.add(meta.get("shellID") or ("unidentified", mid, index))
                # Earlier text cannot decide the outcome. Keep it to detect
                # competing formal decisions inside this same assistant.
                result["last_tool"] = index
            else:
                value = part.get("text")
                item["sha256"] = _fingerprint(value)
                if tag == "text":
                    if not isinstance(value, str):
                        result["conflict"] = "malformed assistant text"
                    elif value.strip():
                        result["terminal_parts"].append(dict(index=index, text=value))
    if (idle.get("sessionID") not in (None, session_id) or user["id"] == idle["id"]
            or any(user.get(key) for key in ("files", "agents", "skills"))):
        result["conflict"] = "unexpected prompt inputs or idle identity"
    if pending_shells:
        result["unsettled_background"] = True
    return result


def _terminal_turn(
    messages: list[dict[str, Any]],
    *,
    session_id: str,
    prompt_message_id: str,
    attempt_id: str,
    request_hash: str,
    expected_identity: Mapping[str, str],
    source=None,
) -> tuple[str, str, tuple[str, ...], dict[str, str], tuple[ToolEvent, ...], str, str | None]:
    current_index: int | None = None
    current: dict[str, Any] | None = None
    for index, message in enumerate(messages):
        if message.get("type") != "user":
            continue
        metadata = message.get("metadata")
        if message.get("id") == prompt_message_id or (
            isinstance(metadata, dict)
            and metadata.get("forksync_attempt_id") == attempt_id
        ):
            current_index = index
            current = message
            break
    if current_index is None or current is None:
        raise Hold(
            "the current prompt turn is absent from the session; an earlier turn cannot satisfy it",
            code="AUTH_CURRENT_TURN_MISSING",
            stage="session",
            next_action="reconcile the session before further dispatch",
        )
    metadata = current.get("metadata")
    if (
        current.get("id") != prompt_message_id
        or not isinstance(metadata, dict)
        or metadata.get("forksync_attempt_id") != attempt_id
        or metadata.get("forksync_request_hash") != request_hash
    ):
        raise SecurityViolation(
            "observed prompt message does not carry the current attempt correlation",
            code="AUTH_CURRENT_TURN_MISSING",
            stage="session",
        )
    if current.get("sessionID") not in (None, session_id):
        raise SecurityViolation(
            "observed prompt message belongs to a different session",
            code="AUTH_CURRENT_TURN_MISSING",
            stage="session",
        )
    idle_index: int | None = None
    for index in range(current_index + 1, len(messages)):
        if messages[index].get("type") == "user":
            raise Hold(
                "terminal attribution would cross another user-message boundary",
                code="AUTH_ATTRIBUTION_AMBIGUOUS",
                stage="session",
                next_action="reconcile the one-outstanding-turn protocol before dispatch",
            )
        if messages[index].get("type") == "idle":
            idle_index = index
            break
    if idle_index is None:
        raise Hold(
            "the current prompt turn has no terminal idle record",
            code="AUTH_TERMINAL_NOT_OBSERVED",
            stage="session",
            next_action="reconcile the session before further dispatch",
        )
    idle = messages[idle_index]
    outcome = idle.get("outcome")
    if outcome not in {"succeeded", "failed", "interrupted"}:
        raise ProtocolViolation(
            "the current prompt turn has an invalid idle outcome",
            code="AUTH_TERMINAL_NOT_OBSERVED",
            stage="session",
        )
    idle_id = idle.get("id")
    if not isinstance(idle_id, str) or not idle_id:
        raise ProtocolViolation(
            "the terminal idle record has no identity",
            code="AUTH_TERMINAL_NOT_OBSERVED",
            stage="session",
        )
    assistants = [
        message
        for message in messages[current_index + 1 : idle_index]
        if message.get("type") == "assistant"
    ]
    if outcome == "succeeded" and not assistants:
        raise Hold(
            "the current prompt turn completed without an attributable assistant message",
            code="AUTH_TERMINAL_NOT_OBSERVED",
            stage="session",
        )
    identity: dict[str, str] | None = None
    assistant_ids: list[str] = []
    tool_events: list[ToolEvent] = []
    assistant_texts: list[str] = []
    for assistant in assistants:
        time_value = assistant.get("time")
        finish = assistant.get("finish")
        if (
            not isinstance(time_value, dict)
            or not isinstance(time_value.get("completed"), (int, float))
            or isinstance(time_value.get("completed"), bool)
            or not isinstance(finish, str)
            or not isinstance(assistant.get("content"), list)
        ):
            raise Hold(
                "an assistant message in the current turn is not terminally completed",
                code="AUTH_TERMINAL_NOT_OBSERVED",
                stage="session",
            )
        actual = _identity_from_assistant(assistant)
        if identity is None:
            identity = actual
        elif actual != identity:
            raise SecurityViolation(
                "assistant identity changed within the current turn",
                code="AUTH_EXECUTION_IDENTITY_MISMATCH",
                stage="session",
            )
        message_id = assistant.get("id")
        if not isinstance(message_id, str) or not message_id:
            raise ProtocolViolation(
                "assistant message has no identity",
                code="AUTH_TERMINAL_NOT_OBSERVED",
                stage="session",
            )
        assistant_ids.append(message_id)
        tool_events.extend(_tool_events(assistant))
        for part in assistant["content"]:
            if (
                isinstance(part, dict)
                and part.get("type") == "text"
                and isinstance(part.get("text"), str)
            ):
                assistant_texts.append(part["text"])
    if outcome == "succeeded" and identity is None:
        raise Hold(
            "the current prompt turn has no attributable assistant identity",
            code="AUTH_EXECUTION_IDENTITY_MISSING",
            stage="session",
        )
    expected = dict(expected_identity)
    if identity is not None and identity != expected:
        raise SecurityViolation(
            "actual assistant identity does not match the protected profile",
            code="AUTH_EXECUTION_IDENTITY_MISMATCH",
            stage="session",
        )
    if source is not None:
        source.update(_decision_source(messages, current_index, idle_index, session_id))
        tail = material_tail(messages[idle_index + 1:])
        if tail:
            source["continuation"] = tail
    # Native retries may leave failed assistant attempts in a successful turn.
    # Keep them in the export; only a terminal failure or a conflicting final
    # assistant error prevents successful turn classification.
    final_assistant = assistants[-1] if assistants else {}
    failed = (outcome != "succeeded" or final_assistant.get("error") is not None
              or final_assistant.get("finish") == "error")
    error = idle.get("error")
    error_type = error.get("type") if outcome == "failed" and isinstance(error, dict) else None
    return (
        "failed" if failed else "succeeded",
        idle_id,
        tuple(assistant_ids),
        identity or {},
        tuple(tool_events),
        "\n".join(assistant_texts),
        error_type if isinstance(error_type, str) else None,
    )


@dataclass(frozen=True)
class PromptIntent:
    """Exact protected prompt identity established before the POST effect."""

    session_id: str
    prompt_message_id: str
    attempt_id: str
    request_hash: str

    def as_dict(self) -> dict[str, str]:
        return {
            "session_id": self.session_id,
            "prompt_message_id": self.prompt_message_id,
            "attempt_id": self.attempt_id,
            "request_hash": self.request_hash,
        }


def prepare_prompt_intent(
    *,
    session_id: str,
    attempt_id: str,
    request_hash: str,
    prompt_message_id: str | None = None,
) -> PromptIntent:
    """Establish the exact intent before a protected dispatch effect."""

    values = {
        "session_id": session_id,
        "attempt_id": attempt_id,
        "request_hash": request_hash,
    }
    for label, value in values.items():
        if not isinstance(value, str) or not value.strip() or "\x00" in value:
            raise SecurityViolation(
                f"protected prompt {label} is missing or invalid",
                code="AUTH_PROMPT_INTENT_INVALID",
                stage="session",
            )
    message_id = prompt_message_id or _user_message_id()
    if (
        not isinstance(message_id, str)
        or not message_id.startswith("msg_")
        or "\x00" in message_id
    ):
        raise SecurityViolation(
            "protected prompt message identity is invalid",
            code="AUTH_PROMPT_INTENT_INVALID",
            stage="session",
        )
    return PromptIntent(
        session_id=session_id,
        prompt_message_id=message_id,
        attempt_id=attempt_id,
        request_hash=request_hash,
    )


@dataclass(frozen=True)
class PromptDispatch:
    """Verified admission plus queue acknowledgement; never completion proof."""

    session_id: str
    prompt_message_id: str
    attempt_id: str
    request_hash: str
    session: SessionIdentity
    admission_quiescence: Quiescence
    acknowledgement: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "prompt_message_id": self.prompt_message_id,
            "attempt_id": self.attempt_id,
            "request_hash": self.request_hash,
            "session": self.session.as_dict(),
            "admission_quiescence": self.admission_quiescence.as_dict(),
            "acknowledgement_type": self.acknowledgement.get("type"),
        }


def _verify_dispatch_authority(
    *,
    profile: NativeProfile,
    inputs: ProjectInputs,
    authorized: AuthorizedRole,
    location: Path | str,
) -> None:
    """Re-establish profile, role, ruleset and checkout authority pre-dispatch."""

    authorize_profile(profile, inputs)
    if authorized.role not in ROLES:
        raise SecurityViolation(
            "dispatch role is not an approved protected role",
            code="AUTH_ROLE_UNAUTHORIZED",
            stage="authorization",
        )
    if canonical_directory(location) != str(inputs.resolved_location):
        raise SecurityViolation(
            "dispatch location differs from the authorized checkout",
            code="AUTH_SESSION_LOCATION_MISMATCH",
            stage="authorization",
        )
    if (
        authorized.agent != profile.roles[authorized.role]
        or authorized.model != profile.model_ref()
    ):
        raise SecurityViolation(
            "dispatch role identity does not match the approved native profile",
            code="AUTH_AGENT_MISMATCH",
            stage="authorization",
        )
    edit_paths: list[str] = []
    actual_rules: list[dict[str, str]] = []
    try:
        for rule in authorized.permissions:
            actual_rules.append(
                {
                    "action": rule["action"],
                    "resource": rule["resource"],
                    "effect": rule["effect"],
                }
            )
            if rule["action"] == "edit" and rule["effect"] == "allow":
                edit_paths.append(rule["resource"])
    except (KeyError, TypeError) as exc:
        raise SecurityViolation(
            "dispatch ruleset is malformed",
            code="AUTH_PERMISSIONS_UNSAFE",
            stage="authorization",
        ) from exc
    expected = canonical_permissions(
        authorized.role,
        checkout=inputs.resolved_location,
        edit_paths=tuple(edit_paths),
    )
    if tuple(actual_rules) != expected:
        raise SecurityViolation(
            "dispatch ruleset is not the canonical authority for this role",
            code="AUTH_PERMISSIONS_UNSAFE",
            stage="authorization",
        )


def _remaining_admission_seconds(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise Hold(
            "protected session admission deadline expired",
            code="AUTH_ADMISSION_TIMEOUT", stage="session",
            next_action="reconcile the retained session before retrying",
        )
    return remaining


def dispatch_prompt(
    client: NativeHTTPClient,
    *,
    profile: NativeProfile,
    inputs: ProjectInputs,
    authorized: AuthorizedRole,
    location: Path | str,
    intent: PromptIntent,
    text: str,
    admission_seconds: float = 10.0,
    max_prompt_bytes: int = 128 * 1024,
) -> PromptDispatch:
    """Verify admission and dispatch one already-established prompt intent.

    All profile, role, session, ruleset, location and quiescence checks happen
    before the prompt POST.  The caller owns the intent and can persist it before
    this effect; S1 deliberately provides no persistence implementation.
    """

    deadline = time.monotonic() + admission_seconds

    _verify_dispatch_authority(
        profile=profile, inputs=inputs, authorized=authorized, location=location
    )
    session = get_verified_session(
        client, authorized, session_id=intent.session_id, location=location,
        deadline_seconds=_remaining_admission_seconds(deadline),
    )
    admission_quiescence = observe_quiescence(
        client, intent.session_id, deadline_seconds=_remaining_admission_seconds(deadline)
    )
    if not isinstance(text, str) or not text.strip():
        raise SecurityViolation(
            "protected prompt must be non-empty text",
            code="AUTH_PROMPT_INVALID",
            stage="session",
        )
    if len(text.encode("utf-8")) > max_prompt_bytes:
        raise SecurityViolation(
            "protected prompt exceeds the approved input bound",
            code="AUTH_PROMPT_TOO_LARGE",
            stage="session",
        )
    if "\x00" in text:
        raise SecurityViolation(
            "protected prompt contains a control character",
            code="AUTH_PROMPT_INVALID",
            stage="session",
        )
    data = client.prompt(
        intent.session_id,
        text=text,
        message_id=intent.prompt_message_id,
        metadata={
            "forksync_attempt_id": intent.attempt_id,
            "forksync_request_hash": intent.request_hash,
        },
        delivery="steer",
        resume=True,
        deadline_seconds=_remaining_admission_seconds(deadline),
    )
    if (
        data.get("id") != intent.prompt_message_id
        or data.get("sessionID") != intent.session_id
        or data.get("type") != "user"
    ):
        raise Hold(
            "native prompt acknowledgement does not identify the queued current turn",
            code="AUTH_PROMPT_ACK_MISMATCH",
            stage="session",
            next_action="do not replay the prompt; reconcile the exact intent and session",
        )
    return PromptDispatch(
        session_id=intent.session_id,
        prompt_message_id=intent.prompt_message_id,
        attempt_id=intent.attempt_id,
        request_hash=intent.request_hash,
        session=session,
        admission_quiescence=admission_quiescence,
        acknowledgement=data,
    )


def observe_turn(
    client: NativeHTTPClient,
    *,
    dispatch: PromptDispatch,
    expected_identity: Mapping[str, str],
    wait_seconds: float,
    message_bounds: Mapping[str, int] | None = None,
    read_only: bool = False,
    strict_wait: bool = False,
    verify_full_export_afterward: bool = False,
    on_source=None,
    on_history=None,
    on_active=None,
) -> TurnObservation:
    """Observe the terminal turn belonging to one already-dispatched prompt.

    Callers that mechanically verify the full export before accepting the
    observation need not read every older page on each polling iteration.
    """

    deadline = time.monotonic() + float(wait_seconds)
    messages: list[dict[str, Any]] | None = None
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "protected turn did not reach a terminal idle record before the deadline",
                code="AUTH_TERMINAL_TIMEOUT",
                stage="session",
                next_action="interrupt and reconcile the session before retrying",
            )
        if not read_only:
            try:
                client.wait(dispatch.session_id, deadline_seconds=min(remaining, 30.0))
            except Hold as exc:
                # Directed polling may have no outer expiry. Only a bounded
                # long-poll timeout is recoverable there.
                if strict_wait and exc.code != "RUNTIME_HTTP_DEADLINE":
                    raise
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "protected turn did not reach a terminal idle record before the deadline",
                code="AUTH_TERMINAL_TIMEOUT",
                stage="session",
            )
        messages = client.messages(
            dispatch.session_id,
            deadline_seconds=min(remaining, 30.0),
            through_message_id=dispatch.prompt_message_id if verify_full_export_afterward else None,
            **(message_bounds or {}),
        )
        prompt_index = next((i for i, m in enumerate(messages)
                             if m.get("id") == dispatch.prompt_message_id), len(messages))
        if on_history and prompt_index:
            # A bounded read can expose the end of an earlier dispatch only
            # once, even before the current dispatch has an idle.
            on_history(messages[:prompt_index])
        if read_only or any(m.get("type") == "idle" for m in messages[prompt_index+1:]):
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "protected turn did not reach a terminal idle record before the deadline",
                code="AUTH_TERMINAL_TIMEOUT",
                stage="session",
            )
        time.sleep(min(0.2, remaining))
    assert messages is not None
    source = {}
    (
        outcome,
        idle_id,
        assistant_ids,
        identity,
        tool_events,
        assistant_text,
        terminal_error_type,
    ) = _terminal_turn(
        messages,
        session_id=dispatch.session_id,
        prompt_message_id=dispatch.prompt_message_id,
        attempt_id=dispatch.attempt_id,
        request_hash=dispatch.request_hash,
        expected_identity=expected_identity, source=source,
    )
    if on_source:
        # A later quiescence wait can time out, wake the session or be
        # interrupted. Preserve the observed interval before that wait.
        on_source(source, assistant_text)
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise Hold(
            "protected turn reached an idle record but its observation deadline expired",
            code="AUTH_QUIESCENCE_TIMEOUT",
            stage="session",
        )
    quiescence = observe_quiescence(
        client,
        dispatch.session_id,
        deadline_seconds=remaining,
        on_active=on_active,
    )
    return TurnObservation(
        session_id=dispatch.session_id,
        prompt_message_id=dispatch.prompt_message_id,
        attempt_id=dispatch.attempt_id,
        request_hash=dispatch.request_hash,
        outcome=outcome,
        idle_message_id=idle_id,
        assistant_message_ids=assistant_ids,
        identity=identity,
        tool_events=tool_events,
        assistant_text=assistant_text,
        admission=dispatch.as_dict(),
        quiescence=quiescence,
        terminal_error_type=terminal_error_type, source=source,
    )


def prompt_and_observe(
    client: NativeHTTPClient,
    *,
    profile: NativeProfile,
    inputs: ProjectInputs,
    authorized: AuthorizedRole,
    location: Path | str,
    intent: PromptIntent,
    text: str,
    wait_seconds: float,
    admission_seconds: float = 10.0,
    max_prompt_bytes: int = 128 * 1024,
) -> TurnObservation:
    """Convenience composition of admitted dispatch and observation."""

    dispatch = dispatch_prompt(
        client,
        profile=profile,
        inputs=inputs,
        authorized=authorized,
        location=location,
        intent=intent,
        text=text,
        admission_seconds=admission_seconds,
        max_prompt_bytes=max_prompt_bytes,
    )
    return observe_turn(
        client,
        dispatch=dispatch,
        expected_identity=expected_execution_identity(authorized),
        wait_seconds=wait_seconds,
    )


@dataclass(frozen=True)
class CompactionObservation:
    request_id: str
    message_id: str
    status: str
    published: bool
    model: dict[str, str]
    summary_length: int
    quiescence: Quiescence

    def as_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "message_id": self.message_id,
            "status": self.status,
            "published": self.published,
            "model": dict(self.model),
            "summary_length": self.summary_length,
            "quiescence": self.quiescence.as_dict(),
        }


def compact_and_settle(
    client: NativeHTTPClient,
    *,
    session_id: str,
    expected_model: Mapping[str, str],
    wait_seconds: float,
    request_id: str | None = None,
) -> CompactionObservation:
    """Queue native compaction and require its exact published settlement."""

    deadline = time.monotonic() + float(wait_seconds)
    compaction_request_id = request_id or _user_message_id()
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise Hold(
            "native compaction request has no remaining deadline",
            code="AUTH_COMPACTION_TIMEOUT",
            stage="session",
        )
    acknowledgement = client.compact(
        session_id,
        message_id=compaction_request_id,
        deadline_seconds=min(remaining, 30.0),
    )
    if acknowledgement.get("type") != "compaction":
        raise Hold(
            "native compaction acknowledgement is not a compaction inbox item",
            code="AUTH_COMPACTION_NOT_QUEUED",
            stage="session",
        )
    settled: dict[str, Any] | None = None
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "native compaction did not settle before the deadline",
                code="AUTH_COMPACTION_TIMEOUT",
                stage="session",
            )
        try:
            client.wait(session_id, deadline_seconds=min(remaining, 30.0))
        except Hold:
            pass
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "native compaction did not settle before the deadline",
                code="AUTH_COMPACTION_TIMEOUT",
                stage="session",
            )
        messages = client.messages(
            session_id, deadline_seconds=min(remaining, 30.0)
        )
        candidates = [
            message
            for message in messages
            if message.get("type") == "compaction"
            and message.get("id") == compaction_request_id
            and message.get("candidateID") == compaction_request_id
            and message.get("status") in {"completed", "failed"}
        ]
        if candidates:
            settled = candidates[-1]
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise Hold(
                "native compaction did not settle before the deadline",
                code="AUTH_COMPACTION_TIMEOUT",
                stage="session",
            )
        time.sleep(min(0.2, remaining))
    assert settled is not None
    status = settled.get("status")
    if status != "completed":
        raise Hold(
            "native compaction failed; no custom compaction fallback is used: "
            + json.dumps(settled.get("error", {}), sort_keys=True),
            code="AUTH_COMPACTION_FAILED",
            stage="session",
            next_action="inspect the native compaction error before continuing",
        )
    if settled.get("published") is not True:
        raise Hold(
            "native compaction completed without published durable settlement",
            code="AUTH_COMPACTION_NOT_PUBLISHED",
            stage="session",
            next_action="reconcile the native compaction record before continuing",
        )
    model = _model_from_payload(settled.get("model"))
    if model != dict(expected_model):
        raise SecurityViolation(
            "native compaction used a different model than the approved identity",
            code="AUTH_COMPACTION_MODEL_MISMATCH",
            stage="session",
        )
    summary = settled.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        raise ProtocolViolation(
            "native compaction message has no native summary text",
            code="AUTH_COMPACTION_MALFORMED",
            stage="session",
        )
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise Hold(
            "native compaction settled but its observation deadline expired",
            code="AUTH_QUIESCENCE_TIMEOUT",
            stage="session",
        )
    quiescence = observe_quiescence(
        client, session_id, deadline_seconds=remaining
    )
    return CompactionObservation(
        request_id=compaction_request_id,
        message_id=str(settled.get("id")),
        status=status,
        published=True,
        model=model,
        summary_length=len(summary),
        quiescence=quiescence,
    )


@dataclass(frozen=True)
class InterruptObservation:
    acknowledged: bool
    quiescence: Quiescence
    external_effects_reconciled: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "acknowledged": self.acknowledged,
            "quiescence": self.quiescence.as_dict(),
            "external_effects_reconciled": self.external_effects_reconciled,
        }


def interrupt_and_reconcile(
    client: NativeHTTPClient,
    *,
    session_id: str,
    wait_seconds: float,
) -> InterruptObservation:
    acknowledged = client.interrupt(session_id, resume=False)
    quiescence = observe_quiescence(
        client, session_id, deadline_seconds=wait_seconds
    )
    return InterruptObservation(
        acknowledged=acknowledged,
        quiescence=quiescence,
        external_effects_reconciled=False,
    )


def verify_messages(messages, observed, *, allow_continuation=False):
    """Reproduce the observed interval, including content ownership and tool state."""
    source = {}
    outcome, idle, assistants, identity, tools, report, error_type = _terminal_turn(
        messages, session_id=observed["session_id"], prompt_message_id=observed["prompt_message_id"],
        attempt_id=observed["attempt_id"], request_hash=observed["request_hash"],
        expected_identity=observed["identity"], source=source)
    if source.get("conflict") or source["prompt_sha256"] != observed["request_hash"]:
        raise Hold(source.get("conflict") or "observed prompt differs from submitted text",
                   code="AUTH_ATTRIBUTION_AMBIGUOUS", stage="session")
    expected = dict(observed.get("source") or {})
    tail = source.pop("continuation", [])
    original = expected.pop("continuation", [])
    if (tail != original and (not allow_continuation or tail[:len(original)] != original)):
        raise Hold("native history continued after idle", code="AUTH_ATTRIBUTION_AMBIGUOUS", stage="session")
    if (outcome, idle, list(assistants), identity, [t.as_dict() for t in tools], report, error_type, source) != (
            observed["outcome"], observed["idle_message_id"], observed["assistant_message_ids"],
            observed["identity"], observed["tool_events"], observed["assistant_text"],
            observed.get("terminal_error_type"), expected):
        raise Hold("native history differs from the original execution or continued after idle",
                   code="AUTH_ATTRIBUTION_AMBIGUOUS", stage="session")
    return tail


def verify_export(exported, observation, *, allow_continuation=False):
    """Correlate the full export with the independent message observation."""
    observed = observation.as_dict() if isinstance(observation, TurnObservation) else observation
    if exported.get("info", {}).get("id") != observed["session_id"]:
        raise Hold("export session differs", code="AUTH_CURRENT_TURN_MISSING", stage="session")
    return verify_messages(exported["messages"], observed, allow_continuation=allow_continuation)


def export_session(client: NativeHTTPClient, session_id: str) -> dict[str, Any]:
    """Expose the native export handoff before runtime teardown."""

    return client.export_session(session_id)
