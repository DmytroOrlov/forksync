"""Validated operator inputs for one protected ForkSync execution.

The document is intentionally small.  It names authority that the operator has
already approved; it does not discover providers, models, repositories, or
validation commands.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from .outcomes import ForksyncError, SecurityViolation

ROLES = ("planning", "implementation", "review")


def _text(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SecurityViolation(
            f"{label} is required", code="INPUT_MISSING", stage="inputs"
        )
    if "\x00" in value:
        raise SecurityViolation(
            f"{label} contains a control character",
            code="INPUT_INVALID",
            stage="inputs",
        )
    return value


def _sha256(value: Any, *, label: str) -> str:
    text = _text(value, label=label).lower()
    if len(text) != 64 or any(character not in "0123456789abcdef" for character in text):
        raise SecurityViolation(
            f"{label} must be a SHA-256 hex digest",
            code="INPUT_INVALID",
            stage="inputs",
        )
    return text


def _positive_int(value: Any, *, label: str) -> int:
    if type(value) is not int or value <= 0:
        raise SecurityViolation(
            f"{label} must be a positive integer",
            code="LIMIT_INVALID",
            stage="inputs",
        )
    return value


def _positive_seconds(value: Any, *, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SecurityViolation(
            f"{label} must be a number", code="LIMIT_INVALID", stage="inputs"
        )
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise SecurityViolation(
            f"{label} must be finite and positive",
            code="LIMIT_INVALID",
            stage="inputs",
        )
    return number


@dataclass(frozen=True)
class Limits:
    """Bounds for one native process and its API conversation.

    Request bounds are per request; ``wait_seconds`` is the total budget for one
    protected turn including polling.  Contradictory combinations fail closed.
    """

    startup_seconds: float = 20.0
    request_seconds: float = 30.0
    wait_seconds: float = 1800.0
    shutdown_seconds: float = 10.0
    max_response_bytes: int = 2 * 1024 * 1024
    max_prompt_bytes: int = 128 * 1024
    max_message_pages: int = 50
    max_message_entries: int = 10_000
    log_tail_bytes: int = 64 * 1024

    def __post_init__(self) -> None:
        for label, value in (
            ("startup_seconds", self.startup_seconds),
            ("request_seconds", self.request_seconds),
            ("wait_seconds", self.wait_seconds),
            ("shutdown_seconds", self.shutdown_seconds),
        ):
            _positive_seconds(value, label=label)
        for label, value in (
            ("max_response_bytes", self.max_response_bytes),
            ("max_prompt_bytes", self.max_prompt_bytes),
            ("max_message_pages", self.max_message_pages),
            ("max_message_entries", self.max_message_entries),
            ("log_tail_bytes", self.log_tail_bytes),
        ):
            _positive_int(value, label=label)
        if self.request_seconds > self.wait_seconds:
            raise SecurityViolation(
                "request deadline exceeds the protected turn deadline",
                code="LIMIT_CONTRADICTORY",
                stage="inputs",
            )
        if self.max_message_entries < 200:
            raise SecurityViolation(
                "message entry bound is smaller than one native page",
                code="LIMIT_CONTRADICTORY",
                stage="inputs",
            )


@dataclass(frozen=True)
class ExecutableInput:
    path: Path
    sha256: str
    version: str

    def __post_init__(self) -> None:
        if not isinstance(self.path, Path) or not self.path.is_absolute():
            raise SecurityViolation(
                "selected executable path must be absolute",
                code="RUNTIME_PATH_UNTRUSTED",
                stage="inputs",
            )
        _sha256(self.sha256, label="executable sha256")
        _text(self.version, label="executable version")


@dataclass(frozen=True)
class NativeProfileInput:
    """An operator-approved native profile, not a reconstructed provider."""

    name: str
    root: Path
    provider_id: str
    model_id: str
    variant: str
    route: str
    roles: Mapping[str, str]

    def __post_init__(self) -> None:
        _text(self.name, label="native profile name")
        if not isinstance(self.root, Path) or not self.root.is_absolute():
            raise SecurityViolation(
                "native profile root must be absolute",
                code="AUTH_PROFILE_UNTRUSTED",
                stage="inputs",
            )
        for label, value in (
            ("provider id", self.provider_id),
            ("model id", self.model_id),
            ("variant", self.variant),
            ("route", self.route),
        ):
            _text(value, label=label)
        if set(self.roles) != set(ROLES):
            raise SecurityViolation(
                "native profile must name exactly the planning, implementation and review roles",
                code="AUTH_ROLE_UNAUTHORIZED",
                stage="inputs",
            )
        for role, agent in self.roles.items():
            _text(agent, label=f"{role} agent")


@dataclass(frozen=True)
class ValidationAuthority:
    """Operator-approved validation entry points and their exact identity."""

    commands: tuple[tuple[str, ...], ...] = ()
    documents: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for command in self.commands:
            if (
                not isinstance(command, tuple)
                or not command
                or any(not isinstance(part, str) or not part for part in command)
            ):
                raise SecurityViolation(
                    "validation command is malformed",
                    code="AUTH_VALIDATION_INVALID",
                    stage="inputs",
                )
        for path, digest in self.documents.items():
            _text(path, label="validation document")
            _sha256(digest, label="validation document sha256")


@dataclass(frozen=True)
class ProjectInputs:
    location: Path
    executable: ExecutableInput
    profile: NativeProfileInput
    limits: Limits
    knowledge_manifest: Path
    validation: ValidationAuthority = field(default_factory=ValidationAuthority)
    approved_instruction_hashes: Mapping[str, str | tuple[str, ...]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.location, Path) or not self.location.is_absolute():
            raise SecurityViolation(
                "authorized location must be absolute",
                code="AUTH_SCOPE_UNTRUSTED",
                stage="inputs",
            )
        try:
            resolved = self.location.resolve(strict=True)
        except OSError as exc:
            raise SecurityViolation(
                f"authorized location is unavailable: {self.location}",
                code="AUTH_SCOPE_UNTRUSTED",
                stage="inputs",
            ) from exc
        if not resolved.is_dir():
            raise SecurityViolation(
                "authorized location is not a directory",
                code="AUTH_SCOPE_UNTRUSTED",
                stage="inputs",
            )
        if self.profile.root == resolved or self.profile.root.resolve(
            strict=False
        ).is_relative_to(resolved):
            raise SecurityViolation(
                "native profile root must be outside the authorized checkout",
                code="AUTH_PROFILE_UNTRUSTED",
                stage="inputs",
            )
        if not isinstance(self.knowledge_manifest, Path):
            raise SecurityViolation(
                "knowledge manifest path is required",
                code="INPUT_MISSING",
                stage="inputs",
            )
        approvals = {}
        for path, identities in self.approved_instruction_hashes.items():
            _text(path, label="approved instruction path")
            if isinstance(identities, str):
                identities = (identities,)
            if not isinstance(identities, (list, tuple)) or not identities:
                raise SecurityViolation(
                    "instruction approval requires one or more exact hashes",
                    code="INPUT_INVALID", stage="inputs",
                )
            hashes = tuple(sorted({_sha256(digest, label="approved instruction sha256")
                                   for digest in identities}))
            approvals[path] = hashes[0] if len(hashes) == 1 else hashes
        object.__setattr__(self, "approved_instruction_hashes", approvals)

    @property
    def resolved_location(self) -> Path:
        return self.location.resolve(strict=True)

    def model_reference(self) -> str:
        return f"{self.profile.provider_id}/{self.profile.model_id}#{self.profile.variant}"


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def load_project_inputs(path: Path | str) -> ProjectInputs:
    """Load one explicit operator document; unknown fields are rejected."""

    source = Path(path).expanduser()
    try:
        document = json.loads(
            source.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise SecurityViolation(
            f"project inputs cannot be loaded: {source}",
            code="INPUT_UNREADABLE",
            stage="inputs",
        ) from exc
    if not isinstance(document, dict):
        raise SecurityViolation(
            "project inputs must be a JSON object",
            code="INPUT_INVALID",
            stage="inputs",
        )
    expected = {
        "location",
        "executable",
        "profile",
        "limits",
        "knowledge_manifest",
        "validation",
        "approved_instruction_hashes",
    }
    unknown = sorted(set(document) - expected)
    if unknown:
        raise SecurityViolation(
            "project inputs contain unsupported fields: " + ", ".join(unknown),
            code="INPUT_INVALID",
            stage="inputs",
        )
    try:
        executable = document["executable"]
        profile = document["profile"]
        limits = document.get("limits", {})
        validation = document.get("validation", {})
        return ProjectInputs(
            location=Path(_text(document["location"], label="location")).expanduser(),
            executable=ExecutableInput(
                path=Path(_text(executable["path"], label="executable path")).expanduser(),
                sha256=_sha256(executable["sha256"], label="executable sha256"),
                version=_text(executable["version"], label="executable version"),
            ),
            profile=NativeProfileInput(
                name=_text(profile["name"], label="profile name"),
                root=Path(_text(profile["root"], label="profile root")).expanduser(),
                provider_id=_text(profile["provider"], label="provider id"),
                model_id=_text(profile["model"], label="model id"),
                variant=_text(profile["variant"], label="variant"),
                route=_text(profile["route"], label="route"),
                roles=dict(profile["roles"]),
            ),
            limits=Limits(**limits),
            knowledge_manifest=Path(
                _text(document["knowledge_manifest"], label="knowledge manifest")
            ).expanduser(),
            validation=ValidationAuthority(
                commands=tuple(
                    tuple(command) for command in validation.get("commands", ())
                ),
                documents=dict(validation.get("documents", {})),
            ),
            approved_instruction_hashes=dict(
                document.get("approved_instruction_hashes", {})
            ),
        )
    except (KeyError, TypeError) as exc:
        raise SecurityViolation(
            "project inputs are incomplete or malformed",
            code="INPUT_INVALID",
            stage="inputs",
        ) from exc


def redacted_summary(inputs: ProjectInputs) -> dict[str, Any]:
    """Return evidence-safe input identity without credentials or settings."""

    return {
        "location": str(inputs.resolved_location),
        "executable": {
            "path": str(inputs.executable.path),
            "sha256": inputs.executable.sha256,
            "version": inputs.executable.version,
        },
        "profile": {
            "name": inputs.profile.name,
            "provider": inputs.profile.provider_id,
            "model": inputs.profile.model_id,
            "variant": inputs.profile.variant,
            "route": inputs.profile.route,
            "roles": dict(inputs.profile.roles),
        },
        "limits": {
            "startup_seconds": inputs.limits.startup_seconds,
            "request_seconds": inputs.limits.request_seconds,
            "wait_seconds": inputs.limits.wait_seconds,
            "shutdown_seconds": inputs.limits.shutdown_seconds,
            "max_response_bytes": inputs.limits.max_response_bytes,
            "max_prompt_bytes": inputs.limits.max_prompt_bytes,
            "max_message_pages": inputs.limits.max_message_pages,
            "max_message_entries": inputs.limits.max_message_entries,
        },
    }


def verify_validation_documents(
    authority: ValidationAuthority, *, root: Path | str
) -> dict[str, str]:
    """Verify the exact bytes of every operator-approved validation document.

    The validation authority names documents by checkout-relative path and exact
    SHA-256; a claimed digest alone never authorizes use.  Each path must resolve
    inside the authorized root, be a regular file, and hash to the approved
    digest.  Keeper source paths are deliberately not validated here: keepers are
    semantic obligations that may be relocated, not fixed validation inputs.
    """

    base = Path(root).expanduser().resolve(strict=True)
    verified: dict[str, str] = {}
    for relative, expected in authority.documents.items():
        relative_path = Path(relative)
        if relative_path.is_absolute():
            raise SecurityViolation(
                f"approved validation document path is absolute: {relative}",
                code="VALIDATION_DOCUMENT_UNTRUSTED",
                stage="validation",
            )
        try:
            path = (base / relative_path).resolve(strict=True)
        except OSError as exc:
            raise SecurityViolation(
                f"approved validation document is unavailable: {relative}",
                code="VALIDATION_DOCUMENT_UNAVAILABLE",
                stage="validation",
            ) from exc
        if not path.is_relative_to(base) or not path.is_file():
            raise SecurityViolation(
                f"approved validation document escapes or is not a file: {relative}",
                code="VALIDATION_DOCUMENT_UNTRUSTED",
                stage="validation",
            )
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected.lower():
            raise SecurityViolation(
                f"approved validation document identity changed: {relative}",
                code="VALIDATION_DOCUMENT_IDENTITY_MISMATCH",
                stage="validation",
            )
        verified[relative] = digest
    return verified
