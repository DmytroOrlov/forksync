"""Trusted V0 configuration projection and source isolation for ordinary prompts.

The controller owns the only protected configuration document. Candidate,
project, home, system, and environment sources are inventoried; none of them may
alter the selected execution profile.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Mapping

from ..config import RuntimeProfile, content_hash
from ..errors import BlockedError, SecurityFailure
from .launch import (
    IsolatedEnvironment,
    StartupSource,
    inspect_startup_sources,
    require_startup_isolation,
    verify_isolated_environment,
    verify_trusted_sources,
)
from .readiness import TrustedCommand, build_trusted_command_projection

REQUIRED_ENVIRONMENT: Final[dict[str, str]] = {
    "OPENCODE_CONFIG_PROJECT_DISABLE": "1",
    "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
    "OPENCODE_DISABLE_CLAUDE_CODE": "1",
    "OPENCODE_DISABLE_MODELS_FETCH": "1",
}
BLOCKED_ENVIRONMENT_KEYS: Final[frozenset[str]] = frozenset(
    {
        "OPENCODE_CONFIG_CONTENT",
        "NODE_OPTIONS",
        "BUN_OPTIONS",
        "NODE_EXTRA_CA_CERTS",
        "SSL_CERT_FILE",
        "SSL_CERT_DIR",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
        "GIT_ASKPASS",
        "SSH_ASKPASS",
    }
)
CANDIDATE_SOURCE_NAMES: Final[tuple[str, ...]] = (
    "opencode.json",
    "opencode.jsonc",
    ".opencode",
    ".agents",
    ".claude",
    "AGENTS.md",
    "CLAUDE.md",
)
SENSITIVE_ENV_RE: Final[tuple[str, ...]] = (
    "PASSWORD",
    "SECRET",
    "TOKEN",
    "API_KEY",
    "CREDENTIAL",
)


@dataclass(frozen=True)
class ConfigSource:
    kind: str
    path: str
    state: str
    sha256: str | None = None
    detail: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "kind": self.kind,
            "path": self.path,
            "state": self.state,
        }
        if self.sha256 is not None:
            payload["sha256"] = self.sha256
        if self.detail is not None:
            payload["detail"] = self.detail
        return payload


@dataclass(frozen=True)
class TrustedProjection:
    commands: tuple[TrustedCommand, ...]
    sources: tuple[ConfigSource, ...]
    manifest_hash: str
    document: dict[str, Any]

    def source_pairs(self) -> tuple[tuple[str, str], ...]:
        return tuple(
            (command.source_path, command.source_hash)
            for command in self.commands
        )

    def summary(self) -> dict[str, Any]:
        return {
            "manifest_hash": self.manifest_hash,
            "sources": [source.to_dict() for source in self.sources],
            "commands": [command.name for command in self.commands],
        }


@dataclass(frozen=True)
class ConfigInventory:
    sources: tuple[ConfigSource, ...]
    candidate_sources: tuple[ConfigSource, ...]
    environment: dict[str, str]
    manifest_hash: str
    startup_sources: tuple[StartupSource, ...]

    def summary(self) -> dict[str, Any]:
        return {
            "manifest_hash": self.manifest_hash,
            "sources": [source.to_dict() for source in self.sources],
            "candidate_sources": [
                source.to_dict() for source in self.candidate_sources
            ],
            "environment": dict(self.environment),
            "startup_sources": [
                {
                    "path": source.path,
                    "state": source.state,
                    "detail": source.detail,
                }
                for source in self.startup_sources
            ],
        }


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _provider_document(profile: RuntimeProfile) -> dict[str, Any]:
    if not profile.is_v02:
        raise BlockedError(
            f"execution profile {profile.name} lacks the required V0 provider, "
            "model, variant, route, and limit selections",
            code="AUTH_PROFILE_INCOMPLETE",
            stage="authorization",
            next_action="select a complete V0 execution profile in trusted configuration",
        )
    assert profile.provider_id
    assert profile.registration_model_id
    assert profile.selected_variant
    assert profile.provider_package
    assert profile.base_url
    assert profile.provider_model_id
    settings: dict[str, Any] = {"baseURL": profile.base_url}
    if profile.provider_auth_env:
        settings["apiKey"] = "{env:" + profile.provider_auth_env + "}"
    model: dict[str, Any] = {
        "modelID": profile.provider_model_id,
        "name": profile.registration_model_id,
        "limit": {
            "context": profile.context_limit,
            "output": profile.output_limit,
        },
        "capabilities": {
            "tools": profile.tools,
            "reasoning": {
                "supported": profile.reasoning,
                "effort": [profile.reasoning_effort or profile.selected_variant],
            }
            if profile.reasoning
            else {"supported": False},
        },
        "variants": [
            {
                "id": profile.selected_variant,
                "settings": {
                    "reasoningEffort": (
                        profile.reasoning_effort or profile.selected_variant
                    )
                },
            }
        ],
    }
    if profile.model_body:
        model["body"] = dict(profile.model_body)
    return {
        "package": profile.provider_package,
        "name": profile.provider_id,
        "settings": settings,
        "models": {profile.registration_model_id: model},
    }


def _agent_document(
    profile: RuntimeProfile,
    *,
    permissions_by_role: Mapping[str, tuple[dict[str, str], ...]],
) -> dict[str, Any]:
    agents: dict[str, Any] = {}
    for role, agent in sorted(profile.role_agents.items()):
        if agent in agents:
            continue
        agents[agent] = {
            "description": f"ForkSync protected {role} role",
            "mode": "primary",
            "model": profile.model,
            "permissions": list(permissions_by_role.get(role, ())),
        }
    return agents


def build_trusted_projection(
    config_dir: Path | str,
    *,
    profile: RuntimeProfile,
    permissions_by_role: Mapping[str, tuple[dict[str, str], ...]],
) -> TrustedProjection:
    """Write the controller-owned projection and return its durable identity."""

    document = {
        "$schema": "https://opencode.ai/config.json",
        "providers": {profile.provider_id: _provider_document(profile)},
        "agents": _agent_document(profile, permissions_by_role=permissions_by_role),
    }
    commands = build_trusted_command_projection(
        config_dir, extra_document=document
    )
    sources: list[ConfigSource] = []
    for command in commands:
        sources.append(
            ConfigSource(
                kind="trusted_projection",
                path=command.source_path,
                state="trusted",
                sha256=command.source_hash,
                detail=command.registration_source,
            )
        )
    manifest_hash = content_hash(
        {
            "document": document,
            "sources": [source.to_dict() for source in sources],
        }
    )
    return TrustedProjection(
        commands=commands,
        sources=tuple(sources),
        manifest_hash=manifest_hash,
        document=document,
    )


def _candidate_sources(candidate_roots: tuple[Path, ...]) -> tuple[ConfigSource, ...]:
    observations: list[ConfigSource] = []
    for root in candidate_roots:
        resolved = Path(root).expanduser().resolve(strict=False)
        for name in CANDIDATE_SOURCE_NAMES:
            path = resolved / name
            if not path.exists() and not path.is_symlink():
                observations.append(
                    ConfigSource("candidate", str(path), "absent")
                )
                continue
            if path.is_dir():
                observations.append(
                    ConfigSource("candidate", str(path), "present_ignored")
                )
                continue
            if path.is_file() and not path.is_symlink():
                observations.append(
                    ConfigSource(
                        "candidate",
                        str(path),
                        "present_ignored",
                        sha256=_hash_file(path),
                    )
                )
                continue
            observations.append(
                ConfigSource(
                    "candidate",
                    str(path),
                    "untrusted",
                    detail="symlink or non-regular candidate source",
                )
            )
    return tuple(observations)


def _home_sources(environment: IsolatedEnvironment) -> tuple[ConfigSource, ...]:
    home = Path(environment.directories["home"])
    return tuple(
        ConfigSource(
            "global_home",
            str(home / name),
            "absent" if not (home / name).exists() else "unexpected_present",
        )
        for name in (".agents", ".claude")
    )


def _safe_environment(environment: IsolatedEnvironment) -> dict[str, str]:
    values: dict[str, str] = {}
    for key, value in environment.values.items():
        if key in BLOCKED_ENVIRONMENT_KEYS:
            raise SecurityFailure(
                f"blocked environment source is present: {key}",
                code="AUTH_ENVIRONMENT_SOURCE_UNTRUSTED",
                stage="configuration",
            )
        if any(marker in key.upper() for marker in SENSITIVE_ENV_RE):
            values[key] = "[REDACTED]"
        else:
            values[key] = value
    return values


def inventory_config_sources(
    environment: IsolatedEnvironment,
    *,
    projection: TrustedProjection,
    candidate_roots: tuple[Path | str, ...] = (),
    startup_sources: tuple[StartupSource, ...] | None = None,
) -> ConfigInventory:
    """Verify the protected projection and inventory all other authorities."""

    for key, expected in REQUIRED_ENVIRONMENT.items():
        if environment.values.get(key) != expected:
            raise SecurityFailure(
                f"required protected environment setting is missing: {key}={expected}",
                code="AUTH_ENVIRONMENT_ISOLATION",
                stage="configuration",
            )
    safe_environment = _safe_environment(environment)
    verified = verify_trusted_sources(projection.source_pairs())
    verify_isolated_environment(
        environment,
        trusted_sources=projection.source_pairs(),
        allow_work_entries=True,
        allow_home_entries=True,
    )
    startup = (
        inspect_startup_sources()
        if startup_sources is None
        else startup_sources
    )
    require_startup_isolation(startup)

    trusted_sources = tuple(
        ConfigSource(
            "trusted_projection",
            path,
            "trusted",
            sha256=digest,
        )
        for path, digest in verified
    )
    home_sources = _home_sources(environment)
    for source in home_sources:
        if source.state != "absent":
            raise SecurityFailure(
                f"isolated home contains an unexpected global source: {source.path}",
                code="AUTH_GLOBAL_SOURCE_UNTRUSTED",
                stage="configuration",
            )
    candidate = _candidate_sources(
        tuple(Path(root) for root in candidate_roots)
    )
    for source in candidate:
        if source.state == "untrusted":
            raise SecurityFailure(
                f"candidate configuration source is not a regular file: {source.path}",
                code="AUTH_CANDIDATE_OVERRIDE",
                stage="configuration",
            )

    manifest_hash = content_hash(
        {
            "projection": projection.manifest_hash,
            "trusted_sources": [source.to_dict() for source in trusted_sources],
            "home_sources": [source.to_dict() for source in home_sources],
            "candidate_sources": [source.to_dict() for source in candidate],
            "environment": safe_environment,
            "startup_sources": [
                {"path": source.path, "state": source.state}
                for source in startup
            ],
        }
    )
    return ConfigInventory(
        sources=trusted_sources + home_sources,
        candidate_sources=candidate,
        environment=safe_environment,
        manifest_hash=manifest_hash,
        startup_sources=startup,
    )


def verify_projection_unchanged(
    environment: IsolatedEnvironment,
    *,
    projection: TrustedProjection,
) -> tuple[tuple[str, str], ...]:
    """Recheck the dispatch-boundary configuration manifest."""

    for key, expected in REQUIRED_ENVIRONMENT.items():
        if environment.values.get(key) != expected:
            raise SecurityFailure(
                f"protected environment changed at the dispatch boundary: {key}",
                code="AUTH_CONFIG_CHANGED",
                stage="configuration",
            )
    _safe_environment(environment)
    try:
        return verify_trusted_sources(projection.source_pairs())
    except SecurityFailure as exc:
        raise SecurityFailure(
            f"trusted configuration changed at the dispatch boundary: {exc}",
            code="AUTH_CONFIG_CHANGED",
            stage="configuration",
        ) from exc
