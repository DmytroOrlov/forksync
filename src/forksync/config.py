"""Strict configuration loading, authority boundaries, and snapshots.

Global configuration is operator-owned. Project and run configuration are
lower authorities: they may tighten security/limits and select a declared
runtime profile, but they cannot expand trust or acceptance authority.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final, Mapping
from urllib.parse import urlsplit

from .errors import BlockedError, InvalidInputError, RecoverableError
from .ids import validate_opaque_identity, validate_sha256

DEFAULT_CONFIG_PATH: Final[Path] = Path("~/.config/forksync/config.toml")
CONFIG_ENV_VAR: Final[str] = "FORKSYNC_CONFIG"

PROFILE_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
MODEL_RE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*(#[A-Za-z0-9][A-Za-z0-9._-]*)?$"
)
COMMAND_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
ROLE_AGENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
SAFE_STRING_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
SENSITIVE_KEY_RE = re.compile(
    r"(password|passwd|secret|token|credential|api[_-]?key|private[_-]?key|"
    r"client[_-]?secret|authorization)",
    re.IGNORECASE,
)
PEM_MARKER = "-----BEGIN "

GLOBAL_SECTIONS: Final[frozenset[str]] = frozenset(
    {"security", "limits", "runtime", "calibration"}
)
LOWER_SECTIONS: Final[frozenset[str]] = frozenset(
    {"security", "limits", "calibration", "profile"}
)
SECURITY_KEYS: Final[frozenset[str]] = frozenset(
    {
        "require_bundled_ca",
        "allow_system_config_hashes",
        "require_read_only_review",
        "require_controller_git",
        "runtime_home",
        "protected_profile",
    }
)
SECURITY_REQUIRED_KEYS: Final[frozenset[str]] = SECURITY_KEYS - {"protected_profile"}
LIMIT_KEYS: Final[frozenset[str]] = frozenset(
    {"max_wall_seconds", "max_model_calls", "max_retries", "max_cost_usd"}
)
LIMIT_REQUIRED_KEYS: Final[frozenset[str]] = LIMIT_KEYS - {"max_cost_usd"}
CALIBRATION_KEYS: Final[frozenset[str]] = frozenset(
    {"strategy", "min_samples", "allow_transfer", "transfer_requires_compatible_profile"}
)
PROFILE_REQUIRED_KEYS: Final[frozenset[str]] = frozenset(
    {
        "executable",
        "expected_version",
        "expected_sha256",
        "dependency_closure",
        "model",
        "agent",
        "focus",
        "config_dir",
        "role_agents",
        "command_allowlist",
    }
)
PROFILE_V02_KEYS: Final[frozenset[str]] = frozenset(
    {
        "provider",
        "variant",
        "provider_package",
        "base_url",
        "provider_model_id",
        "context_limit",
        "output_limit",
        "tools",
        "reasoning",
        "reasoning_effort",
        "provider_auth_env",
        "model_body",
    }
)
PROFILE_KEYS: Final[frozenset[str]] = PROFILE_REQUIRED_KEYS | PROFILE_V02_KEYS
ROLE_KEYS: Final[frozenset[str]] = frozenset(
    {"planning", "implementation", "review"}
)
FOCUS_VALUES: Final[frozenset[str]] = frozenset({"enabled", "disabled"})
ENV_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{0,63}$")
PROVIDER_MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]*$")


class ConfigError(InvalidInputError):
    """Configuration is malformed, unsupported, or contradictory."""

    default_code = "INVALID_CONFIG"
    default_stage = "configuration"


@dataclass(frozen=True)
class Limits:
    max_wall_seconds: int
    max_model_calls: int
    max_retries: int
    max_cost_usd: float | None


@dataclass(frozen=True)
class SecurityPolicy:
    require_bundled_ca: bool
    allow_system_config_hashes: tuple[str, ...]
    require_read_only_review: bool
    require_controller_git: bool
    runtime_home: str
    protected_profile: str | None = None


@dataclass(frozen=True)
class RuntimeProfile:
    name: str
    executable: str
    expected_version: str
    expected_sha256: str
    dependency_closure: str
    model: str
    agent: str
    focus: str
    config_dir: str
    role_agents: Mapping[str, str]
    command_allowlist: tuple[str, ...]
    provider: str | None = None
    variant: str | None = None
    provider_package: str | None = None
    base_url: str | None = None
    provider_model_id: str | None = None
    context_limit: int | None = None
    output_limit: int | None = None
    tools: bool | None = None
    reasoning: bool | None = None
    reasoning_effort: str | None = None
    provider_auth_env: str | None = None
    model_body: Mapping[str, Any] | None = None

    @property
    def provider_id(self) -> str:
        return self.provider or self.model.split("/", 1)[0]

    @property
    def registration_model_id(self) -> str:
        remainder = self.model.split("/", 1)[1]
        return remainder.split("#", 1)[0]

    @property
    def model_variant(self) -> str | None:
        remainder = self.model.split("/", 1)[1]
        return remainder.split("#", 1)[1] if "#" in remainder else None

    @property
    def selected_variant(self) -> str | None:
        return self.variant or self.model_variant

    @property
    def is_v02(self) -> bool:
        return all(
            value is not None
            for value in (
                self.provider,
                self.variant,
                self.provider_package,
                self.base_url,
                self.provider_model_id,
                self.context_limit,
                self.output_limit,
                self.tools,
                self.reasoning,
            )
        )


@dataclass(frozen=True)
class CalibrationDefaults:
    strategy: str
    min_samples: int
    allow_transfer: bool
    transfer_requires_compatible_profile: bool


@dataclass(frozen=True)
class GlobalConfig:
    security: SecurityPolicy
    limits: Limits
    profiles: Mapping[str, RuntimeProfile]
    calibration: CalibrationDefaults
    payload: dict[str, Any]
    canonical_json: str
    content_hash: str
    source_path: Path | None = None

    def authoritative_payload(self) -> dict[str, Any]:
        """Reconstruct authority from the fixed canonical bytes, never the view."""

        try:
            payload = json.loads(self.canonical_json)
        except json.JSONDecodeError as exc:
            raise ConfigError(
                "canonical configuration is not valid JSON",
                code="CONFIG_CANONICAL_INVALID",
            ) from exc
        if not isinstance(payload, dict):
            raise ConfigError(
                "canonical configuration is not an object",
                code="CONFIG_CANONICAL_INVALID",
            )
        if content_hash(payload) != self.content_hash:
            raise ConfigError(
                "canonical configuration hash does not match its identity",
                code="CONFIG_CANONICAL_HASH",
            )
        return copy.deepcopy(payload)


@dataclass(frozen=True)
class PreparedSnapshot:
    scope: str
    project_id: str | None
    version: int
    payload: dict[str, Any]
    redacted_json: str
    content_hash: str
    parents: dict[str, str] = field(default_factory=dict)


def canonical_json(payload: dict[str, Any]) -> str:
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def content_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()


def redact(payload: Any) -> Any:
    """Return a deep redacted copy of a configuration payload."""

    if isinstance(payload, dict):
        redacted: dict[str, Any] = {}
        for key, value in payload.items():
            if SENSITIVE_KEY_RE.search(str(key)):
                redacted[key] = "[REDACTED]"
            else:
                redacted[key] = redact(value)
        return redacted
    if isinstance(payload, list):
        return [redact(value) for value in payload]
    if isinstance(payload, tuple):
        return [redact(value) for value in payload]
    if isinstance(payload, str) and payload.startswith(PEM_MARKER):
        return "[REDACTED]"
    return payload


def _reject_secrets(payload: Any, path: str = "") -> None:
    if isinstance(payload, dict):
        for key, value in payload.items():
            key_path = f"{path}.{key}" if path else str(key)
            if SENSITIVE_KEY_RE.search(str(key)):
                raise ConfigError(
                    f"secret-bearing configuration field is not permitted: {key_path}",
                    code="CONFIG_SECRET_FIELD",
                )
            _reject_secrets(value, key_path)
    elif isinstance(payload, (list, tuple)):
        for index, value in enumerate(payload):
            _reject_secrets(value, f"{path}[{index}]")
    elif isinstance(payload, str) and payload.startswith(PEM_MARKER):
        raise ConfigError(
            f"secret-bearing configuration value is not permitted: {path or '<root>'}",
            code="CONFIG_SECRET_VALUE",
        )


def _require_table(value: Any, path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ConfigError(f"{path} must be a table", code="CONFIG_TYPE")
    return value


def _reject_unknown(payload: dict[str, Any], allowed: frozenset[str], path: str) -> None:
    unknown = sorted(set(payload) - allowed)
    if unknown:
        raise ConfigError(
            f"unknown configuration key(s) in {path or '<root>'}: {', '.join(unknown)}",
            code="CONFIG_UNKNOWN_KEY",
        )


def _require_bool(value: Any, path: str) -> bool:
    if not isinstance(value, bool):
        raise ConfigError(f"{path} must be a boolean", code="CONFIG_TYPE")
    return value


def _require_int(value: Any, path: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{path} must be an integer", code="CONFIG_TYPE")
    if value < minimum:
        raise ConfigError(
            f"{path} must be >= {minimum}", code="CONFIG_BOUND"
        )
    return value


def _require_number(value: Any, path: str, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{path} must be numeric", code="CONFIG_TYPE")
    numeric = float(value)
    if not math.isfinite(numeric) or numeric < minimum:
        raise ConfigError(
            f"{path} must be a finite number >= {minimum}", code="CONFIG_BOUND"
        )
    return numeric


def _require_str(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise ConfigError(
            f"{path} must be a non-empty unpadded string", code="CONFIG_TYPE"
        )
    if "\x00" in value or "\n" in value or "\r" in value:
        raise ConfigError(f"{path} contains control characters", code="CONFIG_TYPE")
    return value


def _require_state_relative_path(value: Any, path: str) -> str:
    text = _require_str(value, path)
    candidate = Path(text)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ConfigError(
            f"{path} must be a state-relative path without traversal",
            code="CONFIG_PATH",
        )
    return text


def _require_absolute_path(value: Any, path: str) -> str:
    text = _require_str(value, path)
    if not Path(text).is_absolute():
        raise ConfigError(f"{path} must be an absolute path", code="CONFIG_PATH")
    return text


def _require_hex_digest(value: Any, path: str) -> str:
    text = _require_str(value, path)
    try:
        return validate_sha256(text)
    except ValueError as exc:
        raise ConfigError(f"{path} must be a lowercase SHA-256 digest", code="CONFIG_HASH") from exc


def split_model_ref(model: str) -> tuple[str, str, str | None]:
    """Split a strict provider/model#variant selection into its parts."""

    if not isinstance(model, str) or not MODEL_RE.fullmatch(model):
        raise ConfigError("model reference has an invalid form", code="CONFIG_MODEL")
    provider, remainder = model.split("/", 1)
    if "#" in remainder:
        model_id, variant = remainder.split("#", 1)
        return provider, model_id, variant
    return provider, remainder, None


def require_local_provider_route(base_url: str, path: str = "base_url") -> str:
    """Accept only an explicit HTTP loopback provider route."""

    try:
        parsed = urlsplit(base_url)
    except ValueError as exc:
        raise ConfigError(f"{path} is not a valid URL", code="CONFIG_ROUTE") from exc
    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port is None
        or parsed.path not in ("/v1", "/v1/")
        or parsed.query
        or parsed.fragment
    ):
        raise ConfigError(
            f"{path} must be an explicit http://127.0.0.1:<port>/v1 loopback route",
            code="CONFIG_ROUTE_UNSUPPORTED",
        )
    return base_url


def _require_string_list(
    value: Any,
    path: str,
    *,
    pattern: re.Pattern[str] | None = None,
) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ConfigError(f"{path} must be an array", code="CONFIG_TYPE")
    result: list[str] = []
    for index, item in enumerate(value):
        item_path = f"{path}[{index}]"
        text = _require_str(item, item_path)
        if pattern is not None and not pattern.fullmatch(text):
            raise ConfigError(f"{item_path} has an invalid form", code="CONFIG_VALUE")
        result.append(text)
    if len(result) != len(set(result)):
        raise ConfigError(f"{path} contains duplicate entries", code="CONFIG_DUPLICATE")
    return tuple(result)


def _parse_security(payload: dict[str, Any], path: str = "security") -> dict[str, Any]:
    _reject_unknown(payload, SECURITY_KEYS, path)
    missing = sorted(SECURITY_REQUIRED_KEYS - set(payload))
    if missing:
        raise ConfigError(
            f"missing required keys in {path}: {', '.join(missing)}",
            code="CONFIG_REQUIRED",
        )
    hashes = _require_string_list(
        payload["allow_system_config_hashes"], f"{path}.allow_system_config_hashes"
    )
    for index, digest in enumerate(hashes):
        try:
            validate_sha256(digest)
        except ValueError as exc:
            raise ConfigError(
                f"{path}.allow_system_config_hashes[{index}] must be a SHA-256 digest",
                code="CONFIG_HASH",
            ) from exc
    protected_profile = payload.get("protected_profile")
    if protected_profile is not None:
        protected_profile = _require_str(
            protected_profile, f"{path}.protected_profile"
        )
        if not PROFILE_NAME_RE.fullmatch(protected_profile):
            raise ConfigError(
                f"{path}.protected_profile has an invalid form",
                code="CONFIG_VALUE",
            )
    return {
        "require_bundled_ca": _require_bool(
            payload["require_bundled_ca"], f"{path}.require_bundled_ca"
        ),
        "allow_system_config_hashes": list(hashes),
        "require_read_only_review": _require_bool(
            payload["require_read_only_review"], f"{path}.require_read_only_review"
        ),
        "require_controller_git": _require_bool(
            payload["require_controller_git"], f"{path}.require_controller_git"
        ),
        "runtime_home": _require_state_relative_path(
            payload["runtime_home"], f"{path}.runtime_home"
        ),
        "protected_profile": protected_profile,
    }


def _parse_limits(payload: dict[str, Any], path: str = "limits") -> dict[str, Any]:
    _reject_unknown(payload, LIMIT_KEYS, path)
    missing = sorted(LIMIT_REQUIRED_KEYS - set(payload))
    if missing:
        raise ConfigError(
            f"missing required keys in {path}: {', '.join(missing)}",
            code="CONFIG_REQUIRED",
        )
    return {
        "max_wall_seconds": _require_int(
            payload["max_wall_seconds"], f"{path}.max_wall_seconds", minimum=1
        ),
        "max_model_calls": _require_int(
            payload["max_model_calls"], f"{path}.max_model_calls", minimum=1
        ),
        "max_retries": _require_int(
            payload["max_retries"], f"{path}.max_retries", minimum=0
        ),
        "max_cost_usd": (
            None
            if payload.get("max_cost_usd") is None
            else _require_number(
                payload["max_cost_usd"], f"{path}.max_cost_usd", minimum=0.0
            )
        ),
    }


def _parse_calibration(
    payload: dict[str, Any], path: str = "calibration"
) -> dict[str, Any]:
    _reject_unknown(payload, CALIBRATION_KEYS, path)
    missing = sorted(CALIBRATION_KEYS - set(payload))
    if missing:
        raise ConfigError(
            f"missing required keys in {path}: {', '.join(missing)}",
            code="CONFIG_REQUIRED",
        )
    strategy = _require_str(payload["strategy"], f"{path}.strategy")
    if not SAFE_STRING_RE.fullmatch(strategy):
        raise ConfigError(f"{path}.strategy has an invalid form", code="CONFIG_VALUE")
    allow_transfer = _require_bool(
        payload["allow_transfer"], f"{path}.allow_transfer"
    )
    requires_compatible = _require_bool(
        payload["transfer_requires_compatible_profile"],
        f"{path}.transfer_requires_compatible_profile",
    )
    if allow_transfer and not requires_compatible:
        raise ConfigError(
            f"{path} allows transfer without requiring a compatible profile",
            code="CONFIG_CONTRADICTION",
        )
    return {
        "strategy": strategy,
        "min_samples": _require_int(
            payload["min_samples"], f"{path}.min_samples", minimum=1
        ),
        "allow_transfer": allow_transfer,
        "transfer_requires_compatible_profile": requires_compatible,
    }


def _parse_profile(name: str, payload: dict[str, Any]) -> dict[str, Any]:
    path = f"runtime.profiles.{name}"
    if not PROFILE_NAME_RE.fullmatch(name):
        raise ConfigError(f"invalid runtime profile name: {name!r}", code="CONFIG_PROFILE")
    _reject_unknown(payload, PROFILE_KEYS, path)
    missing = sorted(PROFILE_REQUIRED_KEYS - set(payload))
    if missing:
        raise ConfigError(
            f"missing required keys in {path}: {', '.join(missing)}",
            code="CONFIG_REQUIRED",
        )
    model = _require_str(payload["model"], f"{path}.model")
    if not MODEL_RE.fullmatch(model):
        raise ConfigError(f"{path}.model has an invalid form", code="CONFIG_MODEL")
    model_provider, model_id, model_variant = split_model_ref(model)
    focus = _require_str(payload["focus"], f"{path}.focus")
    if focus not in FOCUS_VALUES:
        raise ConfigError(f"{path}.focus is unsupported", code="CONFIG_VALUE")
    role_agents_payload = _require_table(payload["role_agents"], f"{path}.role_agents")
    _reject_unknown(role_agents_payload, ROLE_KEYS, f"{path}.role_agents")
    missing_roles = sorted(ROLE_KEYS - set(role_agents_payload))
    if missing_roles:
        raise ConfigError(
            f"missing role(s) in {path}.role_agents: {', '.join(missing_roles)}",
            code="CONFIG_REQUIRED",
        )
    role_agents: dict[str, str] = {}
    for role in sorted(ROLE_KEYS):
        agent = _require_str(
            role_agents_payload[role], f"{path}.role_agents.{role}"
        )
        if not ROLE_AGENT_RE.fullmatch(agent):
            raise ConfigError(
                f"{path}.role_agents.{role} has an invalid agent name",
                code="CONFIG_VALUE",
            )
        role_agents[role] = agent

    selected = set(payload) & PROFILE_V02_KEYS
    provider: str | None = None
    variant: str | None = None
    provider_package: str | None = None
    base_url: str | None = None
    provider_model_id: str | None = None
    context_limit: int | None = None
    output_limit: int | None = None
    tools: bool | None = None
    reasoning: bool | None = None
    reasoning_effort: str | None = None
    provider_auth_env: str | None = None
    model_body: dict[str, Any] | None = None
    if selected:
        required = PROFILE_V02_KEYS - {
            "reasoning_effort",
            "provider_auth_env",
            "model_body",
        }
        missing_v02 = sorted(required - set(payload))
        if missing_v02:
            raise ConfigError(
                f"incomplete V0 execution profile in {path}; missing: "
                f"{', '.join(missing_v02)}",
                code="CONFIG_PROFILE_INCOMPLETE",
            )
        provider = _require_str(payload["provider"], f"{path}.provider")
        if provider != model_provider:
            raise ConfigError(
                f"{path}.provider must match the provider in {path}.model",
                code="CONFIG_PROFILE_MISMATCH",
            )
        variant = _require_str(payload["variant"], f"{path}.variant")
        if model_variant is None or variant != model_variant:
            raise ConfigError(
                f"{path}.variant must match the variant in {path}.model",
                code="CONFIG_PROFILE_MISMATCH",
            )
        provider_package = _require_str(
            payload["provider_package"], f"{path}.provider_package"
        )
        base_url = require_local_provider_route(
            _require_str(payload["base_url"], f"{path}.base_url"),
            f"{path}.base_url",
        )
        provider_model_id = _require_str(
            payload["provider_model_id"], f"{path}.provider_model_id"
        )
        if not PROVIDER_MODEL_RE.fullmatch(provider_model_id):
            raise ConfigError(
                f"{path}.provider_model_id has an invalid form",
                code="CONFIG_VALUE",
            )
        context_limit = _require_int(
            payload["context_limit"], f"{path}.context_limit", minimum=1
        )
        output_limit = _require_int(
            payload["output_limit"], f"{path}.output_limit", minimum=1
        )
        if output_limit > context_limit:
            raise ConfigError(
                f"{path}.output_limit cannot exceed context_limit",
                code="CONFIG_BOUND",
            )
        tools = _require_bool(payload["tools"], f"{path}.tools")
        reasoning = _require_bool(payload["reasoning"], f"{path}.reasoning")
        if "reasoning_effort" in payload:
            reasoning_effort = _require_str(
                payload["reasoning_effort"], f"{path}.reasoning_effort"
            )
            if not SAFE_STRING_RE.fullmatch(reasoning_effort):
                raise ConfigError(
                    f"{path}.reasoning_effort has an invalid form",
                    code="CONFIG_VALUE",
                )
        if reasoning and reasoning_effort is None:
            reasoning_effort = variant
        if not reasoning and reasoning_effort is not None:
            raise ConfigError(
                f"{path}.reasoning_effort is not applicable when reasoning is false",
                code="CONFIG_CONTRADICTION",
            )
        if "provider_auth_env" in payload:
            provider_auth_env = _require_str(
                payload["provider_auth_env"], f"{path}.provider_auth_env"
            )
            if not ENV_NAME_RE.fullmatch(provider_auth_env):
                raise ConfigError(
                    f"{path}.provider_auth_env has an invalid environment name",
                    code="CONFIG_VALUE",
                )
        if "model_body" in payload:
            body = _require_table(payload["model_body"], f"{path}.model_body")
            _reject_secrets(body, f"{path}.model_body")
            try:
                canonical_json(body)
            except (TypeError, ValueError) as exc:
                raise ConfigError(
                    f"{path}.model_body must contain finite JSON values",
                    code="CONFIG_TYPE",
                ) from exc
            model_body = copy.deepcopy(body)
    return {
        "executable": _require_absolute_path(
            payload["executable"], f"{path}.executable"
        ),
        "expected_version": _require_str(
            payload["expected_version"], f"{path}.expected_version"
        ),
        "expected_sha256": _require_hex_digest(
            payload["expected_sha256"], f"{path}.expected_sha256"
        ),
        "dependency_closure": _require_state_relative_path(
            payload["dependency_closure"], f"{path}.dependency_closure"
        ),
        "model": model,
        "agent": _require_str(payload["agent"], f"{path}.agent"),
        "focus": focus,
        "config_dir": _require_state_relative_path(
            payload["config_dir"], f"{path}.config_dir"
        ),
        "role_agents": role_agents,
        "command_allowlist": list(
            _require_string_list(
                payload["command_allowlist"],
                f"{path}.command_allowlist",
                pattern=COMMAND_RE,
            )
        ),
        "provider": provider,
        "variant": variant,
        "provider_package": provider_package,
        "base_url": base_url,
        "provider_model_id": provider_model_id,
        "context_limit": context_limit,
        "output_limit": output_limit,
        "tools": tools,
        "reasoning": reasoning,
        "reasoning_effort": reasoning_effort,
        "provider_auth_env": provider_auth_env,
        "model_body": model_body,
    }


def parse_global_config(
    payload: dict[str, Any],
    *,
    source_path: Path | None = None,
) -> GlobalConfig:
    table = _require_table(payload, "<root>")
    if "project" in table or "projects" in table:
        raise ConfigError(
            "global configuration must not declare projects",
            code="CONFIG_GLOBAL_PROJECT",
        )
    _reject_unknown(table, GLOBAL_SECTIONS, "")
    missing = sorted(GLOBAL_SECTIONS - set(table))
    if missing:
        raise ConfigError(
            f"missing required global section(s): {', '.join(missing)}",
            code="CONFIG_REQUIRED",
        )
    _reject_secrets(table)

    security = _parse_security(_require_table(table["security"], "security"))
    limits = _parse_limits(_require_table(table["limits"], "limits"))
    calibration = _parse_calibration(
        _require_table(table["calibration"], "calibration")
    )

    runtime = _require_table(table["runtime"], "runtime")
    _reject_unknown(runtime, frozenset({"profiles"}), "runtime")
    profiles_payload = _require_table(runtime.get("profiles"), "runtime.profiles")
    if not profiles_payload:
        raise ConfigError("runtime.profiles must not be empty", code="CONFIG_PROFILE")
    profiles = {
        name: _parse_profile(name, _require_table(profile, f"runtime.profiles.{name}"))
        for name, profile in sorted(profiles_payload.items())
    }
    if (
        security["protected_profile"] is not None
        and security["protected_profile"] not in profiles
    ):
        raise ConfigError(
            "security.protected_profile references an unknown runtime profile",
            code="CONFIG_PROFILE_REFERENCE",
        )

    redacted = redact(table)
    canonical = canonical_json(redacted)
    return GlobalConfig(
        security=SecurityPolicy(
            require_bundled_ca=security["require_bundled_ca"],
            allow_system_config_hashes=tuple(
                security["allow_system_config_hashes"]
            ),
            require_read_only_review=security["require_read_only_review"],
            require_controller_git=security["require_controller_git"],
            runtime_home=security["runtime_home"],
            protected_profile=security["protected_profile"],
        ),
        limits=Limits(
            max_wall_seconds=limits["max_wall_seconds"],
            max_model_calls=limits["max_model_calls"],
            max_retries=limits["max_retries"],
            max_cost_usd=limits["max_cost_usd"],
        ),
        profiles=MappingProxyType({
            name: RuntimeProfile(
                name=name,
                executable=profile["executable"],
                expected_version=profile["expected_version"],
                expected_sha256=profile["expected_sha256"],
                dependency_closure=profile["dependency_closure"],
                model=profile["model"],
                agent=profile["agent"],
                focus=profile["focus"],
                config_dir=profile["config_dir"],
                role_agents=MappingProxyType(dict(profile["role_agents"])),
                command_allowlist=tuple(profile["command_allowlist"]),
                provider=profile["provider"],
                variant=profile["variant"],
                provider_package=profile["provider_package"],
                base_url=profile["base_url"],
                provider_model_id=profile["provider_model_id"],
                context_limit=profile["context_limit"],
                output_limit=profile["output_limit"],
                tools=profile["tools"],
                reasoning=profile["reasoning"],
                reasoning_effort=profile["reasoning_effort"],
                provider_auth_env=profile["provider_auth_env"],
                model_body=(
                    None
                    if profile["model_body"] is None
                    else MappingProxyType(dict(profile["model_body"]))
                ),
            )
            for name, profile in profiles.items()
        }),
        calibration=CalibrationDefaults(
            strategy=calibration["strategy"],
            min_samples=calibration["min_samples"],
            allow_transfer=calibration["allow_transfer"],
            transfer_requires_compatible_profile=calibration[
                "transfer_requires_compatible_profile"
            ],
        ),
        payload=redacted,
        canonical_json=canonical,
        content_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        source_path=source_path,
    )


def load_global_config(
    path: Path | str | None = None,
    *,
    missing_ok: bool = False,
) -> GlobalConfig | None:
    if path is None:
        configured = os.environ.get(CONFIG_ENV_VAR)
        source = Path(configured).expanduser() if configured else DEFAULT_CONFIG_PATH.expanduser()
    else:
        source = Path(path).expanduser()

    if not source.exists():
        if missing_ok:
            return None
        raise BlockedError(
            f"global configuration is missing: {source}",
            code="HOLD_CONFIG_MISSING",
            stage="configuration",
            next_action="provide the operator-owned global configuration",
        )
    try:
        raw = source.read_bytes()
    except OSError as exc:
        raise RecoverableError(
            f"global configuration could not be read: {source}",
            code="CONFIG_READ_FAILED",
            stage="configuration",
        ) from exc
    try:
        payload = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(
            f"global configuration is not valid TOML: {source}: {exc}",
            code="CONFIG_TOML",
            stage="configuration",
        ) from exc
    return parse_global_config(payload, source_path=source)


def _effective_section(
    global_payload: dict[str, Any],
    section: str,
    overrides: dict[str, Any] | None,
) -> dict[str, Any]:
    effective = copy.deepcopy(global_payload[section])
    if overrides:
        effective.update(copy.deepcopy(overrides))
    return effective


def _validate_security_override(
    override: dict[str, Any],
    parent: dict[str, Any],
    path: str,
) -> dict[str, Any]:
    _reject_unknown(override, SECURITY_KEYS, path)
    parsed = _parse_security({**parent, **override}, path)
    for key in (
        "require_bundled_ca",
        "require_read_only_review",
        "require_controller_git",
    ):
        if parent[key] and not parsed[key]:
            raise ConfigError(
                f"{path}.{key} cannot weaken the parent authority",
                code="CONFIG_TRUST_WEAKENING",
            )
    if parsed["runtime_home"] != parent["runtime_home"]:
        raise ConfigError(
            f"{path}.runtime_home cannot be relocated by a lower authority",
            code="CONFIG_TRUST_WEAKENING",
        )
    if not set(parsed["allow_system_config_hashes"]).issubset(
        set(parent["allow_system_config_hashes"])
    ):
        raise ConfigError(
            f"{path}.allow_system_config_hashes cannot add trusted hashes",
            code="CONFIG_TRUST_WEAKENING",
        )
    if "protected_profile" in override and parsed["protected_profile"] != parent.get(
        "protected_profile"
    ):
        raise ConfigError(
            f"{path}.protected_profile cannot be changed by a lower authority",
            code="CONFIG_TRUST_WEAKENING",
        )
    return {
        key: parsed[key]
        for key in override
    }


def _validate_limits_override(
    override: dict[str, Any],
    parent: dict[str, Any],
    path: str,
) -> dict[str, Any]:
    _reject_unknown(override, LIMIT_KEYS, path)
    parsed = _parse_limits({**parent, **override}, path)
    for key in LIMIT_KEYS:
        child = parsed[key]
        parent_value = parent.get(key)
        if child is None:
            if parent_value is not None:
                raise ConfigError(
                    f"{path}.{key} cannot remove the parent hard limit",
                    code="CONFIG_TRUST_WEAKENING",
                )
            continue
        if parent_value is not None and child > parent_value:
            raise ConfigError(
                f"{path}.{key} cannot exceed the parent limit",
                code="CONFIG_TRUST_WEAKENING",
            )
    return {key: parsed[key] for key in override}


def _validate_calibration_override(
    override: dict[str, Any],
    parent: dict[str, Any],
    path: str,
) -> dict[str, Any]:
    _reject_unknown(override, CALIBRATION_KEYS, path)
    parsed = _parse_calibration({**parent, **override}, path)
    if "strategy" in override and parsed["strategy"] != parent["strategy"]:
        raise ConfigError(
            f"{path}.strategy cannot be changed by a lower authority",
            code="CONFIG_TRUST_WEAKENING",
        )
    if parsed["min_samples"] < parent["min_samples"]:
        raise ConfigError(
            f"{path}.min_samples cannot reduce the evidence requirement",
            code="CONFIG_TRUST_WEAKENING",
        )
    if parsed["allow_transfer"] and not parent["allow_transfer"]:
        raise ConfigError(
            f"{path}.allow_transfer cannot be enabled by a lower authority",
            code="CONFIG_TRUST_WEAKENING",
        )
    if parent["transfer_requires_compatible_profile"] and not parsed[
        "transfer_requires_compatible_profile"
    ]:
        raise ConfigError(
            f"{path}.transfer_requires_compatible_profile cannot be weakened",
            code="CONFIG_TRUST_WEAKENING",
        )
    return {key: parsed[key] for key in override}


def _validate_lower_payload(
    table: dict[str, Any],
    *,
    global_config: GlobalConfig,
    parent_overrides: dict[str, Any] | None,
    path: str,
) -> dict[str, Any]:
    global_payload = global_config.authoritative_payload()
    parent_security = _effective_section(
        global_payload, "security", (parent_overrides or {}).get("security")
    )
    parent_limits = _effective_section(
        global_payload, "limits", (parent_overrides or {}).get("limits")
    )
    parent_calibration = _effective_section(
        global_payload, "calibration", (parent_overrides or {}).get("calibration")
    )

    validated: dict[str, Any] = {}
    if "security" in table:
        validated["security"] = _validate_security_override(
            _require_table(table["security"], f"{path}.security"),
            parent_security,
            f"{path}.security",
        )
    if "limits" in table:
        validated["limits"] = _validate_limits_override(
            _require_table(table["limits"], f"{path}.limits"),
            parent_limits,
            f"{path}.limits",
        )
    if "calibration" in table:
        validated["calibration"] = _validate_calibration_override(
            _require_table(table["calibration"], f"{path}.calibration"),
            parent_calibration,
            f"{path}.calibration",
        )
    if "profile" in table:
        profile_name = _require_str(table["profile"], f"{path}.profile")
        if profile_name not in global_config.profiles:
            raise ConfigError(
                f"{path}.profile references an unknown runtime profile: {profile_name}",
                code="CONFIG_PROFILE_REFERENCE",
            )
        validated["profile"] = profile_name
    return validated


def validate_lower_config(
    payload: dict[str, Any],
    *,
    global_config: GlobalConfig,
    parent_overrides: dict[str, Any] | None = None,
    path: str = "configuration",
) -> dict[str, Any]:
    """Validate overrides, including any supplied parent, against fixed authority."""

    table = _require_table(payload, path)
    _reject_unknown(table, LOWER_SECTIONS, path)
    _reject_secrets(table)

    validated_parent: dict[str, Any] | None = None
    if parent_overrides is not None:
        parent_table = _require_table(parent_overrides, "parent configuration")
        _reject_unknown(
            parent_table, LOWER_SECTIONS, "parent configuration"
        )
        _reject_secrets(parent_table)
        validated_parent = _validate_lower_payload(
            parent_table,
            global_config=global_config,
            parent_overrides=None,
            path="parent configuration",
        )
    return _validate_lower_payload(
        table,
        global_config=global_config,
        parent_overrides=validated_parent,
        path=path,
    )


def effective_run_settings(
    global_config: GlobalConfig,
    *,
    project_payload: dict[str, Any] | None = None,
    run_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Freeze the effective validated run settings against parent authority."""

    project = (
        validate_lower_config(
            project_payload,
            global_config=global_config,
            path="project configuration",
        )
        if project_payload
        else {}
    )
    run = validate_lower_config(
        run_payload or {},
        global_config=global_config,
        parent_overrides=project or None,
        path="run configuration",
    )
    effective = global_config.authoritative_payload()
    for section in ("security", "limits", "calibration"):
        effective[section].update(project.get(section, {}))
        effective[section].update(run.get(section, {}))
    profile = run.get("profile", project.get("profile"))
    if profile is not None:
        effective["profile"] = profile
    return effective


def prepare_global_snapshot(
    payload: dict[str, Any],
    *,
    version: int = 1,
) -> PreparedSnapshot:
    parsed = parse_global_config(payload)
    return PreparedSnapshot(
        scope="global",
        project_id=None,
        version=version,
        payload=parsed.payload,
        redacted_json=parsed.canonical_json,
        content_hash=parsed.content_hash,
    )


def prepare_project_snapshot(
    payload: dict[str, Any],
    *,
    project_id: str,
    version: int,
    global_config: GlobalConfig,
    parents: dict[str, str] | None = None,
) -> PreparedSnapshot:
    validate_opaque_identity(project_id, label="project identity")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ConfigError("project configuration version must be >= 1", code="CONFIG_VERSION")
    validated = validate_lower_config(
        payload, global_config=global_config, path="project configuration"
    )
    redacted = redact(validated)
    canonical = canonical_json(redacted)
    return PreparedSnapshot(
        scope="project",
        project_id=project_id,
        version=version,
        payload=redacted,
        redacted_json=canonical,
        content_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        parents=dict(parents or {}),
    )


def prepare_run_snapshot(
    payload: dict[str, Any],
    *,
    project_id: str,
    version: int,
    global_config: GlobalConfig,
    project_payload: dict[str, Any] | None = None,
    parents: dict[str, str] | None = None,
) -> PreparedSnapshot:
    validate_opaque_identity(project_id, label="project identity")
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ConfigError("run configuration version must be >= 1", code="CONFIG_VERSION")
    validated = validate_lower_config(
        payload,
        global_config=global_config,
        parent_overrides=project_payload,
        path="run configuration",
    )
    redacted = redact(validated)
    canonical = canonical_json(redacted)
    return PreparedSnapshot(
        scope="run",
        project_id=project_id,
        version=version,
        payload=redacted,
        redacted_json=canonical,
        content_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        parents=dict(parents or {}),
    )
