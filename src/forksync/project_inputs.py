"""Validated operator inputs for one protected ForkSync execution.

The document is intentionally small.  It names authority that the operator has
already approved; it does not discover providers, models, repositories, or
validation commands.
"""

from __future__ import annotations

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
    """Bounds for one native process, its API conversation and one controller run.

    Request bounds are per request; ``wait_seconds`` is the total budget for one
    protected turn including polling.  The workload fields bound how much one
    selected endpoint may ask of the controller; the run budget fields are
    absolute consumption limits recorded durably and are deliberately separate
    from endpoint and session identity.  Contradictory combinations fail closed.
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
    # Workload bounds for one selected endpoint.
    max_slices: int = 4
    max_slice_paths: int = 60
    max_repair_rounds: int = 2
    max_evidence_bytes: int = 96 * 1024
    validation_timeout_seconds: float = 600.0
    # Absolute run budget (consumed durably; never reset by retries).
    max_model_turns: int = 24
    max_endpoint_attempts: int = 1
    max_promotions: int = 1

    def __post_init__(self) -> None:
        for label, value in (
            ("startup_seconds", self.startup_seconds),
            ("request_seconds", self.request_seconds),
            ("wait_seconds", self.wait_seconds),
            ("shutdown_seconds", self.shutdown_seconds),
            ("validation_timeout_seconds", self.validation_timeout_seconds),
        ):
            _positive_seconds(value, label=label)
        for label, value in (
            ("max_response_bytes", self.max_response_bytes),
            ("max_prompt_bytes", self.max_prompt_bytes),
            ("max_message_pages", self.max_message_pages),
            ("max_message_entries", self.max_message_entries),
            ("log_tail_bytes", self.log_tail_bytes),
            ("max_slices", self.max_slices),
            ("max_slice_paths", self.max_slice_paths),
            ("max_repair_rounds", self.max_repair_rounds),
            ("max_evidence_bytes", self.max_evidence_bytes),
            ("max_model_turns", self.max_model_turns),
            ("max_endpoint_attempts", self.max_endpoint_attempts),
            ("max_promotions", self.max_promotions),
        ):
            _positive_int(value, label=label)
        if self.max_repair_rounds < 0 or self.max_slices < 1:
            raise SecurityViolation(
                "workload bounds must leave room for one slice",
                code="LIMIT_CONTRADICTORY",
                stage="inputs",
            )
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
        if self.max_evidence_bytes > self.max_prompt_bytes:
            raise SecurityViolation(
                "evidence bound exceeds the authorized prompt size",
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
    # Where the approved profile document lives, when the operator supplies one.
    # It is deliberately separate from ``root``: ``prepare_native_environment``
    # recreates ``root`` on every launch, so the approved identity can never be
    # read from a directory the product is about to rebuild.
    document_path: Path | None = None

    def __post_init__(self) -> None:
        _text(self.name, label="native profile name")
        if self.document_path is not None and (
            not isinstance(self.document_path, Path)
            or not self.document_path.is_absolute()
        ):
            raise SecurityViolation(
                "native profile document must be an absolute path",
                code="AUTH_PROFILE_UNTRUSTED",
                stage="inputs",
            )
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


def _checkout_relative(value: str, *, label: str) -> bool:
    """True only for a normalized, checkout-relative, non-``.git`` path."""

    from posixpath import normpath

    return (
        bool(value)
        and "\x00" not in value
        and not value.startswith(("/", "\\"))
        and normpath(value) == value
        and value not in {".", ".."}
        and ".git" not in value.split("/")
    )


@dataclass(frozen=True)
class KeeperObligation:
    """One approved keeper obligation: stable keeper id plus the path whose
    behavior it protects in the accepted fork.

    The path is where coverage lives now, not a promise about where it lives
    later: FR-V01-071 preserves the keeper, and a relocation records the mapping
    separately.
    """

    keeper_id: str
    path: str

    def __post_init__(self) -> None:
        _text(self.keeper_id, label="keeper id")
        if not _checkout_relative(self.path, label="keeper path"):
            raise SecurityViolation(
                f"keeper path is not checkout-relative: {self.path}",
                code="INPUT_INVALID",
                stage="inputs",
            )


@dataclass(frozen=True)
class KeeperRelocation:
    """Operator-approved relocation of one keeper under an already approved entry
    point: ``keeper_id``, the path that disappeared and its replacement path.
    """

    keeper_id: str
    old_path: str
    new_path: str

    def __post_init__(self) -> None:
        _text(self.keeper_id, label="keeper id")
        for label, value in (("old path", self.old_path), ("new path", self.new_path)):
            if not _checkout_relative(value, label=f"keeper relocation {label}"):
                raise SecurityViolation(
                    f"keeper relocation {label} is not checkout-relative: {value}",
                    code="INPUT_INVALID",
                    stage="inputs",
                )
        if self.old_path == self.new_path:
            raise SecurityViolation(
                "keeper relocation must name a different replacement path",
                code="INPUT_INVALID",
                stage="inputs",
            )


def _checkout_relative(value: str, *, label: str) -> bool:
    from posixpath import normpath

    return (
        bool(value)
        and "\x00" not in value
        and not value.startswith(("/", "\\"))
        and normpath(value) == value
        and value not in {".", ".."}
        and ".git" not in value.split("/")
    )


@dataclass(frozen=True)
class ValidationAuthority:
    """Operator-approved validation entry points and their exact identity."""

    commands: tuple[tuple[str, ...], ...] = ()
    documents: Mapping[str, str] = field(default_factory=dict)
    timeout_seconds: float = 600.0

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
        _positive_seconds(self.timeout_seconds, label="validation timeout_seconds")


@dataclass(frozen=True)
class ProjectInputs:
    location: Path
    executable: ExecutableInput
    profile: NativeProfileInput
    limits: Limits
    knowledge_manifest: Path
    validation: ValidationAuthority = field(default_factory=ValidationAuthority)
    approved_instruction_hashes: Mapping[str, str] = field(default_factory=dict)
    # Approved applicability of pre-existing ambient configuration sources.
    # A ``None`` value approves any content at that path; a digest approves
    # exactly that content.  This is the operator's acknowledgment that the
    # machine already has configuration, not a product default.
    approved_ambient: Mapping[str, str | None] = field(default_factory=dict)
    # Keeper obligations frozen at onboarding and their approved relocations.
    keeper_obligations: tuple[KeeperObligation, ...] = ()
    keeper_relocations: tuple[KeeperRelocation, ...] = ()
    # Independent review policy: "final" reviews only the final candidate,
    # "slice" additionally reviews each completed slice.  FR-V01-051 requires
    # this to be configurable; the final review is never optional.
    review_mode: str = "final"

    def __post_init__(self) -> None:
        if self.review_mode not in {"final", "slice"}:
            raise SecurityViolation(
                "review_mode must be 'final' or 'slice'",
                code="INPUT_INVALID",
                stage="inputs",
            )
        for keeper in self.keeper_obligations:
            if not isinstance(keeper, KeeperObligation):
                raise SecurityViolation(
                    "keeper obligation must name a keeper id and path",
                    code="INPUT_INVALID",
                    stage="inputs",
                )
        for relocation in self.keeper_relocations:
            if not isinstance(relocation, KeeperRelocation):
                raise SecurityViolation(
                    "keeper relocation must name a keeper id and both paths",
                    code="INPUT_INVALID",
                    stage="inputs",
                )
        relocated = {
            relocation.keeper_id for relocation in self.keeper_relocations
        }
        unknown = relocated - {keeper.keeper_id for keeper in self.keeper_obligations}
        if unknown:
            raise SecurityViolation(
                "keeper relocation names an unapproved keeper: "
                + ", ".join(sorted(unknown)),
                code="INPUT_INVALID",
                stage="inputs",
            )
        for path, digest in self.approved_ambient.items():
            _text(path, label="approved ambient path")
            if digest is not None:
                _sha256(digest, label="approved ambient sha256")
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
        for path, digest in self.approved_instruction_hashes.items():
            _text(path, label="approved instruction path")
            _sha256(digest, label="approved instruction sha256")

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
        "approved_ambient",
        "keepers",
        "keeper_relocations",
        "review_mode",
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
                document_path=(
                    Path(_text(
                        profile["document_path"], label="profile document path"
                    )).expanduser()
                    if profile.get("document_path")
                    else None
                ),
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
                timeout_seconds=float(validation.get("timeout_seconds", 600.0)),
            ),
            approved_instruction_hashes=dict(
                document.get("approved_instruction_hashes", {})
            ),
            approved_ambient=dict(document.get("approved_ambient", {})),
            keeper_obligations=tuple(
                KeeperObligation(
                    keeper_id=_text(row["keeper_id"], label="keeper id"),
                    path=_text(row["path"], label="keeper path"),
                )
                for row in document.get("keepers", ())
            ),
            keeper_relocations=tuple(
                KeeperRelocation(
                    keeper_id=_text(row["keeper_id"], label="keeper id"),
                    old_path=_text(row["old_path"], label="keeper old path"),
                    new_path=_text(row["new_path"], label="keeper new path"),
                )
                for row in document.get("keeper_relocations", ())
            ),
            review_mode=_text(
                document.get("review_mode", "final"), label="review mode"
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
            "max_slices": inputs.limits.max_slices,
            "max_slice_paths": inputs.limits.max_slice_paths,
            "max_repair_rounds": inputs.limits.max_repair_rounds,
            "max_evidence_bytes": inputs.limits.max_evidence_bytes,
            "validation_timeout_seconds": inputs.limits.validation_timeout_seconds,
            "max_model_turns": inputs.limits.max_model_turns,
            "max_endpoint_attempts": inputs.limits.max_endpoint_attempts,
            "max_promotions": inputs.limits.max_promotions,
        },
        "validation": {
            "commands": [list(command) for command in inputs.validation.commands],
            "documents": dict(inputs.validation.documents),
            "timeout_seconds": inputs.validation.timeout_seconds,
        },
        "review_mode": inputs.review_mode,
        "keepers": {
            "obligations": [
                {"keeper_id": keeper.keeper_id, "path": keeper.path}
                for keeper in inputs.keeper_obligations
            ],
            "relocations": [
                {
                    "keeper_id": relocation.keeper_id,
                    "old_path": relocation.old_path,
                    "new_path": relocation.new_path,
                }
                for relocation in inputs.keeper_relocations
            ],
        },
        "approved_instruction_sources": sorted(inputs.approved_instruction_hashes),
        "approved_ambient_sources": sorted(inputs.approved_ambient),
    }
