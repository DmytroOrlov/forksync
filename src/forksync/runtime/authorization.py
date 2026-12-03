"""Pre-dispatch authorization for the supported ordinary-prompt path.

This module authorizes an already selected profile; it does not discover,
invent, or substitute providers, models, variants, agents, routes, or
permissions.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Mapping

from ..config import (
    GlobalConfig,
    RuntimeProfile,
    SecurityPolicy,
    canonical_json,
    require_local_provider_route,
    split_model_ref,
)
from ..errors import BlockedError, SecurityFailure
from ..ids import content_sha256

ROLES: Final[frozenset[str]] = frozenset(
    {"planning", "implementation", "review"}
)
UNSUPPORTED_OVERRIDE_KEYS: Final[frozenset[str]] = frozenset(
    {
        "command",
        "command_name",
        "arguments",
        "argument_expansion",
        "callback",
        "callback_id",
        "plugin",
        "plugins",
        "focus",
        "focus_hook",
        "implementation_focus",
        "agent_override",
        "model_override",
        "variant_override",
        "subagent",
        "delegate",
        "delegation",
        "skills",
        "files",
        "agents",
    }
)
PROTECTED_OVERRIDE_KEYS: Final[frozenset[str]] = frozenset(
    {"profile", "trust", "permissions", "acceptance", "security"}
)
NETWORK_ACTIONS: Final[frozenset[str]] = frozenset(
    {
        "webfetch",
        "websearch",
        "fetch",
        "browser",
        "network",
        "mcp",
    }
)
EXECUTION_ACTIONS: Final[frozenset[str]] = frozenset(
    {"shell", "bash", "git", "edit", "write", "patch", "task", "subagent"}
)



@dataclass(frozen=True)
class AuthorizedPrompt:
    role: str
    profile_name: str
    provider: str
    model: str
    variant: str
    agent: str
    scope: str
    permissions: tuple[dict[str, str], ...]
    prompt: str
    request_hash: str
    base_url: str

    def identity(self) -> dict[str, str]:
        return {
            "role": self.role,
            "provider": self.provider,
            "model": self.model,
            "variant": self.variant,
            "agent": self.agent,
        }


def _canonical_scope(scope: str) -> str:
    if not isinstance(scope, str) or not scope.strip():
        raise SecurityFailure(
            "protected execution location is missing",
            code="AUTH_SCOPE_UNTRUSTED",
            stage="authorization",
        )
    path = Path(scope).expanduser()
    if not path.is_absolute() or not path.is_dir():
        raise SecurityFailure(
            "protected execution location must be an existing absolute directory",
            code="AUTH_SCOPE_UNTRUSTED",
            stage="authorization",
        )
    return str(path.resolve())


def permissions_for_role(
    role: str, *, scope: str, edit_paths: tuple[str, ...] | None = None
) -> tuple[dict[str, str], ...]:
    """Return the controller-generated ruleset for one protected role.

    OpenCode names files inside a session location with site-relative,
    slash-normalized resources such as ``src/engine.py``. It names absolute
    out-of-location files with their absolute path and asks for
    ``external_directory`` before reading or editing them. Wildcards also cross
    ``/``, so the explicit external-directory deny below, not the read pattern,
    is the boundary that keeps out-of-checkout paths closed.
    """

    if role not in ROLES:
        raise SecurityFailure(
            f"unsupported protected role: {role}",
            code="AUTH_ROLE_UNAUTHORIZED",
            stage="authorization",
        )
    _canonical_scope(scope)
    rules: list[dict[str, str]] = [
        {"action": "*", "resource": "*", "effect": "deny"},
        {"action": "read", "resource": "**", "effect": "allow"},
    ]
    # Parent-relative resources can name a project worktree outside the
    # authorized location, so they stay denied even though internal reads and
    # the ordinary isolated edit scope are broad.
    rules.extend(
        {"action": "read", "resource": resource, "effect": "deny"}
        for resource in ("..", "../**")
    )
    if role == "implementation":
        resources = ("**",) if edit_paths is None else tuple(edit_paths)
        rules.extend(
            {"action": "edit", "resource": resource, "effect": "allow"}
            for resource in resources
        )
        rules.extend(
            {"action": "edit", "resource": resource, "effect": "deny"}
            for resource in ("..", "../**")
        )
    for action in sorted(
        EXECUTION_ACTIONS | NETWORK_ACTIONS | {"external_directory"}
    ):
        if action == "edit" and role == "implementation":
            continue
        rules.append({"action": action, "resource": "*", "effect": "deny"})
    return tuple(rules)


def validate_permissions(
    role: str,
    permissions: tuple[dict[str, str], ...] | list[dict[str, str]],
    *,
    scope: str,
    edit_paths: tuple[str, ...] | None = None,
) -> None:
    """Reject any caller-supplied ruleset that is not the canonical role policy."""

    canonical = permissions_for_role(role, scope=scope, edit_paths=edit_paths)
    if tuple(permissions) != canonical:
        raise SecurityFailure(
            "caller-supplied permissions do not match the controller role policy",
            code="AUTH_PERMISSIONS_UNSAFE",
            stage="authorization",
        )


def _profile_required(profile: RuntimeProfile) -> None:
    if not profile.is_v02:
        raise SecurityFailure(
            f"execution profile {profile.name} is incomplete for protected execution",
            code="AUTH_PROFILE_INCOMPLETE",
            stage="authorization",
        )
    if not profile.base_url:
        raise SecurityFailure(
            "protected execution profile has no provider route",
            code="AUTH_ROUTE_REQUIRED",
            stage="authorization",
        )
    try:
        require_local_provider_route(profile.base_url, "profile.base_url")
    except Exception as exc:
        raise BlockedError(
            "remote provider routes are unsupported in V0",
            code="AUTH_ROUTE_UNSUPPORTED",
            stage="authorization",
            next_action="select an explicitly authorized loopback provider route",
        ) from exc


def resolve_profile(
    global_config: GlobalConfig,
    *,
    effective_settings: Mapping[str, Any],
    run_payload: Mapping[str, Any] | None = None,
    project_payload: Mapping[str, Any] | None = None,
) -> RuntimeProfile:
    """Resolve the operator-selected profile without accepting lower-authority selection."""

    security: SecurityPolicy = global_config.security
    run_profile = (run_payload or {}).get("profile")
    project_profile = (project_payload or {}).get("profile")
    if security.protected_profile is not None:
        name = security.protected_profile
        if run_profile is not None and run_profile != name:
            raise SecurityFailure(
                "run configuration attempts to override the protected profile",
                code="AUTH_CANDIDATE_OVERRIDE",
                stage="authorization",
            )
        if project_profile is not None:
            raise SecurityFailure(
                "project configuration may not select or override the protected profile",
                code="AUTH_CANDIDATE_OVERRIDE",
                stage="authorization",
            )
    elif run_profile is not None:
        name = run_profile
    elif project_profile is not None:
        raise SecurityFailure(
            "project-selected execution profiles are not authorized for protected execution",
            code="AUTH_PROFILE_SOURCE_UNTRUSTED",
            stage="authorization",
        )
    else:
        raise SecurityFailure(
            "no explicit protected execution profile was selected",
            code="AUTH_PROFILE_REQUIRED",
            stage="authorization",
        )
    if not isinstance(name, str) or name not in global_config.profiles:
        raise SecurityFailure(
            f"protected execution profile is unknown: {name!r}",
            code="AUTH_PROFILE_UNKNOWN",
            stage="authorization",
        )
    if effective_settings.get("profile") not in (None, name):
        raise SecurityFailure(
            "effective configuration selected a different execution profile",
            code="AUTH_PROFILE_MISMATCH",
            stage="authorization",
        )
    profile = global_config.profiles[name]
    _profile_required(profile)
    return profile


def _check_model(
    profile: RuntimeProfile,
    *,
    agent: str | None,
    model: Mapping[str, Any] | str | None,
    variant: str | None,
) -> None:
    if agent is not None and agent not in profile.role_agents.values():
        raise SecurityFailure(
            f"agent {agent!r} is not an authorized role agent for profile {profile.name}",
            code="AUTH_AGENT_MISMATCH",
            stage="authorization",
        )
    if model is None:
        return
    if isinstance(model, str):
        provider, model_id, model_variant = split_model_ref(model)
    elif isinstance(model, Mapping):
        provider = model.get("providerID", model.get("provider"))
        model_id = model.get("id", model.get("model"))
        model_variant = model.get("variant")
        if not all(isinstance(value, str) and value for value in (provider, model_id)):
            raise SecurityFailure(
                "requested model reference is malformed",
                code="AUTH_MODEL_MISMATCH",
                stage="authorization",
            )
    else:
        raise SecurityFailure(
            "requested model reference is malformed",
            code="AUTH_MODEL_MISMATCH",
            stage="authorization",
        )
    if provider != profile.provider_id:
        raise SecurityFailure(
            "requested model provider does not match the protected profile",
            code="AUTH_MODEL_MISMATCH",
            stage="authorization",
        )
    if model_id != profile.registration_model_id:
        raise SecurityFailure(
            "requested registration model does not match the protected profile",
            code="AUTH_MODEL_MISMATCH",
            stage="authorization",
        )
    requested_variant = variant if variant is not None else model_variant
    if requested_variant != profile.selected_variant:
        raise SecurityFailure(
            "requested reasoning variant does not match the protected profile",
            code="AUTH_VARIANT_MISMATCH",
            stage="authorization",
        )


def _reject_overrides(overrides: Mapping[str, Any] | None) -> None:
    if not overrides:
        return
    unsupported = sorted(set(overrides) & UNSUPPORTED_OVERRIDE_KEYS)
    if unsupported:
        raise BlockedError(
            "unsupported execution mechanism requested: " + ", ".join(unsupported),
            code="UNSUPPORTED_MECHANISM",
            stage="authorization",
            next_action="use the ordinary prompt endpoint without commands, callbacks, plugins, or focus hooks",
        )
    protected = sorted(set(overrides) & PROTECTED_OVERRIDE_KEYS)
    if protected:
        raise SecurityFailure(
            "candidate-controlled authorization override is not permitted: "
            + ", ".join(protected),
            code="AUTH_CANDIDATE_OVERRIDE",
            stage="authorization",
        )
    raise BlockedError(
        "unsupported prompt override fields: " + ", ".join(sorted(overrides)),
        code="UNSUPPORTED_MECHANISM",
        stage="authorization",
    )


def authorize_ordinary_prompt(
    *,
    global_config: GlobalConfig,
    effective_settings: Mapping[str, Any],
    role: str,
    scope: str,
    prompt: str,
    run_payload: Mapping[str, Any] | None = None,
    project_payload: Mapping[str, Any] | None = None,
    agent: str | None = None,
    model: Mapping[str, Any] | str | None = None,
    variant: str | None = None,
    permissions: tuple[dict[str, str], ...] | list[dict[str, str]] | None = None,
    edit_paths: tuple[str, ...] | None = None,
    mechanism: str = "ordinary_prompt",
    overrides: Mapping[str, Any] | None = None,
    forbidden_secrets: tuple[str, ...] = (),
) -> AuthorizedPrompt:
    """Authorize one ordinary prompt before any dispatch boundary."""

    if role not in ROLES:
        raise SecurityFailure(
            f"unsupported protected role: {role}",
            code="AUTH_ROLE_UNAUTHORIZED",
            stage="authorization",
        )
    if mechanism != "ordinary_prompt":
        raise BlockedError(
            f"unsupported execution mechanism: {mechanism}",
            code="UNSUPPORTED_MECHANISM",
            stage="authorization",
            next_action="use the ordinary prompt endpoint",
        )
    _reject_overrides(overrides)
    profile = resolve_profile(
        global_config,
        effective_settings=effective_settings,
        run_payload=run_payload,
        project_payload=project_payload,
    )
    role_agent = profile.role_agents[role]
    _check_model(profile, agent=agent, model=model, variant=variant)
    if agent is not None and agent != role_agent:
        raise SecurityFailure(
            f"requested agent {agent!r} is not the authorized {role} agent",
            code="AUTH_AGENT_MISMATCH",
            stage="authorization",
        )
    location = _canonical_scope(scope)
    selected_permissions = permissions_for_role(role, scope=location, edit_paths=edit_paths)
    if permissions is not None:
        validate_permissions(role, permissions, scope=location, edit_paths=edit_paths)
    if not isinstance(prompt, str) or not prompt.strip():
        raise SecurityFailure(
            "ordinary prompt must be non-empty text",
            code="AUTH_PROMPT_INVALID",
            stage="authorization",
        )
    if len(prompt) > 131072:
        raise SecurityFailure(
            "ordinary prompt exceeds the protected input bound",
            code="AUTH_PROMPT_TOO_LARGE",
            stage="authorization",
        )
    if "\x00" in prompt:
        raise SecurityFailure(
            "ordinary prompt contains a control character",
            code="AUTH_PROMPT_INVALID",
            stage="authorization",
        )
    for secret in forbidden_secrets:
        if secret and secret in prompt:
            raise SecurityFailure(
                "prompt contains credential material",
                code="AUTH_CREDENTIAL_IN_PROMPT",
                stage="authorization",
            )
    if not isinstance(scope, str) or not scope.strip():
        raise SecurityFailure(
            "protected execution scope is missing",
            code="AUTH_SCOPE_UNTRUSTED",
            stage="authorization",
        )
    request_hash = content_sha256(
        canonical_json(
            {
                "role": role,
                "profile": profile.name,
                "provider": profile.provider_id,
                "model": profile.registration_model_id,
                "variant": profile.selected_variant,
                "agent": role_agent,
                "scope": location,
                "prompt": prompt,
            }
        ).encode("utf-8")
    )
    return AuthorizedPrompt(
        role=role,
        profile_name=profile.name,
        provider=profile.provider_id,
        model=profile.registration_model_id,
        variant=profile.selected_variant or "",
        agent=role_agent,
        scope=location,
        permissions=selected_permissions,
        prompt=prompt,
        request_hash=request_hash,
        base_url=profile.base_url or "",
    )


def authorize_session_creation(
    *,
    global_config: GlobalConfig,
    effective_settings: Mapping[str, Any],
    role: str,
    scope: str,
    run_payload: Mapping[str, Any] | None = None,
    project_payload: Mapping[str, Any] | None = None,
    agent: str | None = None,
    model: Mapping[str, Any] | str | None = None,
    variant: str | None = None,
    permissions: tuple[dict[str, str], ...] | list[dict[str, str]] | None = None,
    edit_paths: tuple[str, ...] | None = None,
) -> tuple[RuntimeProfile, str, tuple[dict[str, str], ...]]:
    """Authorize a fresh protected session for one role."""

    if role not in ROLES:
        raise SecurityFailure(
            f"unsupported protected role: {role}",
            code="AUTH_ROLE_UNAUTHORIZED",
            stage="authorization",
        )
    profile = resolve_profile(
        global_config,
        effective_settings=effective_settings,
        run_payload=run_payload,
        project_payload=project_payload,
    )
    role_agent = profile.role_agents[role]
    _check_model(profile, agent=agent, model=model, variant=variant)
    if agent is not None and agent != role_agent:
        raise SecurityFailure(
            f"requested agent {agent!r} is not the authorized {role} agent",
            code="AUTH_AGENT_MISMATCH",
            stage="authorization",
        )
    location = _canonical_scope(scope)
    selected_permissions = permissions_for_role(role, scope=location, edit_paths=edit_paths)
    if permissions is not None:
        validate_permissions(role, permissions, scope=location, edit_paths=edit_paths)
    return profile, role_agent, selected_permissions
