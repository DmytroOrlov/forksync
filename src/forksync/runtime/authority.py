"""Trusted native profile, private environment and pre-dispatch authority.

OpenCode owns providers, credentials, model definitions and inference.  This
module only authorizes the operator-approved profile and prepares an explicit
private environment.  It never reconstructs a provider or copies ambient
credentials.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Mapping
from urllib.parse import urlsplit

from ..outcomes import Hold, SecurityViolation
from ..project_inputs import ProjectInputs, ROLES

LOOPBACK_HOST: Final[str] = "127.0.0.1"
MINIMAL_PATH: Final[str] = "/usr/bin:/bin:/usr/sbin:/sbin"
SYSTEM_CONFIG_DIRECTORY: Final[Path] = Path("/Library/Application Support/opencode")
MANAGED_PREFERENCE_ROOT: Final[Path] = Path("/Library/Managed Preferences")
DIRECTORY_INVENTORY_BOUND: Final[int] = 2_048
DIRECTORY_SHAPED_NAMES: Final[frozenset[str]] = frozenset(
    {".opencode", ".agents", ".claude"}
)
CANDIDATE_NAMES: Final[frozenset[str]] = frozenset(
    {
        "opencode.json",
        "opencode.jsonc",
        "AGENTS.md",
        "CLAUDE.md",
        ".opencode",
        ".agents",
        ".claude",
    }
)
READ_DENY_RESOURCES: Final[tuple[str, ...]] = (
    "..",
    "../**",
    ".git",
    ".git/**",
    "**/.git",
    "**/.git/**",
    ".opencode",
    ".opencode/**",
    "**/.opencode",
    "**/.opencode/**",
    ".agents",
    ".agents/**",
    "**/.agents",
    "**/.agents/**",
    ".claude",
    ".claude/**",
    "**/.claude",
    "**/.claude/**",
    "AGENTS.md",
    "**/AGENTS.md",
    "CLAUDE.md",
    "**/CLAUDE.md",
    "opencode.json",
    "**/opencode.json",
    "opencode.jsonc",
    "**/opencode.jsonc",
)
DENIED_ACTIONS: Final[tuple[str, ...]] = (
    "execute",
    "shell",
    "bash",
    "git",
    "task",
    "subagent",
    "webfetch",
    "websearch",
    "network",
    "mcp",
    "external_directory",
    "skill",
    "question",
)


def _text(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SecurityViolation(
            f"{label} is required", code="AUTH_PROFILE_INCOMPLETE", stage="authorization"
        )
    return value


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require_loopback_route(route: str, *, label: str = "provider route") -> str:
    if not isinstance(route, str) or not route:
        raise SecurityViolation(
            f"{label} is missing", code="AUTH_ROUTE_REQUIRED", stage="authorization"
        )
    parsed = urlsplit(route)
    if (
        parsed.scheme != "http"
        or parsed.hostname != LOOPBACK_HOST
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise SecurityViolation(
            f"{label} is not the approved literal loopback route",
            code="AUTH_ROUTE_UNSUPPORTED",
            stage="authorization",
            next_action="select the explicitly approved local provider route",
        )
    try:
        port = parsed.port
    except ValueError as exc:
        raise SecurityViolation(
            f"{label} has an invalid port",
            code="AUTH_ROUTE_UNSUPPORTED",
            stage="authorization",
        ) from exc
    if type(port) is not int or not (1 <= port <= 65535):
        raise SecurityViolation(
            f"{label} has no nonzero port",
            code="AUTH_ROUTE_UNSUPPORTED",
            stage="authorization",
        )
    return route.rstrip("/")


@dataclass(frozen=True)
class NativeProfile:
    name: str
    provider_id: str
    package: str
    route: str
    model_id: str
    variant: str
    roles: Mapping[str, str]
    settings: Mapping[str, Any] = field(repr=False)
    models: Mapping[str, Mapping[str, Any]]

    def __post_init__(self) -> None:
        _text(self.name, label="native profile name")
        _text(self.provider_id, label="provider id")
        _text(self.package, label="provider package")
        _text(self.model_id, label="model id")
        _text(self.variant, label="variant")
        require_loopback_route(self.route)
        if set(self.roles) != set(ROLES):
            raise SecurityViolation(
                "native profile must name exactly the planning, implementation and review roles",
                code="AUTH_ROLE_UNAUTHORIZED",
                stage="authorization",
            )
        if self.model_id not in self.models:
            raise SecurityViolation(
                "approved profile does not define the selected model",
                code="AUTH_MODEL_MISMATCH",
                stage="authorization",
            )
        model = self.models[self.model_id]
        if not isinstance(model, dict):
            raise SecurityViolation(
                "approved model definition is malformed",
                code="AUTH_PROFILE_INCOMPLETE",
                stage="authorization",
            )
        capabilities = model.get("capabilities")
        if not isinstance(capabilities, dict) or capabilities.get("tools") is not True:
            raise SecurityViolation(
                "approved model does not explicitly support tools",
                code="AUTH_MODEL_INCOMPATIBLE",
                stage="authorization",
            )
        variants = model.get("variants")
        if not isinstance(variants, list) or not any(
            isinstance(item, dict) and item.get("id") == self.variant
            for item in variants
        ):
            raise SecurityViolation(
                "approved model does not expose the selected variant",
                code="AUTH_VARIANT_MISMATCH",
                stage="authorization",
            )
        base_url = self.settings.get("baseURL")
        if not isinstance(base_url, str) or require_loopback_route(base_url) != self.route:
            raise SecurityViolation(
                "provider settings route does not match the approved route",
                code="AUTH_ROUTE_UNSUPPORTED",
                stage="authorization",
            )

    def model_reference(self) -> str:
        return f"{self.provider_id}/{self.model_id}#{self.variant}"

    def model_ref(self) -> dict[str, str]:
        return {
            "providerID": self.provider_id,
            "id": self.model_id,
            "variant": self.variant,
        }

    def identity(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "provider": self.provider_id,
            "package": self.package,
            "route": self.route,
            "model": self.model_id,
            "variant": self.variant,
            "roles": dict(self.roles),
        }

    def __repr__(self) -> str:
        return f"NativeProfile(name={self.name!r}, provider={self.provider_id!r}, model={self.model_id!r}, variant={self.variant!r}, settings=[REDACTED])"


def load_native_profile(path: Path | str) -> NativeProfile:
    source = Path(path).expanduser()
    try:
        document = json.loads(
            source.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise SecurityViolation(
            f"native profile cannot be loaded: {source}",
            code="AUTH_PROFILE_UNREADABLE",
            stage="authorization",
        ) from exc
    if not isinstance(document, dict):
        raise SecurityViolation(
            "native profile must be a JSON object",
            code="AUTH_PROFILE_INCOMPLETE",
            stage="authorization",
        )
    expected = {"name", "provider", "model", "variant", "roles", "route"}
    if set(document) != expected:
        raise SecurityViolation(
            "native profile fields are incomplete or unsupported",
            code="AUTH_PROFILE_INCOMPLETE",
            stage="authorization",
        )
    provider = document["provider"]
    if not isinstance(provider, dict) or set(provider) != {
        "id",
        "package",
        "settings",
        "models",
    }:
        raise SecurityViolation(
            "native provider definition is incomplete",
            code="AUTH_PROFILE_INCOMPLETE",
            stage="authorization",
        )
    if not isinstance(provider["settings"], dict) or not isinstance(
        provider["models"], dict
    ):
        raise SecurityViolation(
            "native provider settings or models are malformed",
            code="AUTH_PROFILE_INCOMPLETE",
            stage="authorization",
        )
    roles = document["roles"]
    if not isinstance(roles, dict) or set(roles) != set(ROLES):
        raise SecurityViolation(
            "native profile roles are incomplete",
            code="AUTH_ROLE_UNAUTHORIZED",
            stage="authorization",
        )
    return NativeProfile(
        name=_text(document["name"], label="profile name"),
        provider_id=_text(provider["id"], label="provider id"),
        package=_text(provider["package"], label="provider package"),
        route=_text(document["route"], label="route"),
        model_id=_text(document["model"], label="model"),
        variant=_text(document["variant"], label="variant"),
        roles={role: _text(agent, label=f"{role} agent") for role, agent in roles.items()},
        settings=dict(provider["settings"]),
        models={key: dict(value) for key, value in provider["models"].items()},
    )


def authorize_profile(profile: NativeProfile, inputs: ProjectInputs) -> None:
    """Require the selected profile to be exactly the operator-approved identity."""

    expected = inputs.profile
    if (
        profile.name != expected.name
        or profile.provider_id != expected.provider_id
        or profile.model_id != expected.model_id
        or profile.variant != expected.variant
        or profile.route != require_loopback_route(expected.route)
        or dict(profile.roles) != dict(expected.roles)
    ):
        raise SecurityViolation(
            "native profile does not match the approved project inputs",
            code="AUTH_PROFILE_MISMATCH",
            stage="authorization",
        )
    if profile.model_reference() != inputs.model_reference():
        raise SecurityViolation(
            "native model reference does not match the approved identity",
            code="AUTH_MODEL_MISMATCH",
            stage="authorization",
        )


def _filesystem_is_case_insensitive(root: Path) -> bool:
    current = root
    while True:
        name = current.name
        if any(character.isalpha() for character in name):
            alternate = current.with_name(name.swapcase())
            try:
                return alternate.exists() and os.path.samefile(alternate, current)
            except OSError:
                return False
        if current.parent == current:
            return False
        current = current.parent


def validate_edit_path(path: str, *, checkout: Path) -> str:
    """Validate one literal edit grant before it reaches the native policy."""

    if not isinstance(path, str) or not path:
        raise SecurityViolation(
            "edit path is missing", code="AUTH_CHECKOUT_PATHS", stage="authorization"
        )
    if (
        path.startswith("/")
        or "\\" in path
        or "\x00" in path
        or "//" in path
        or any(character in path for character in "*?[]{}")
    ):
        raise SecurityViolation(
            f"edit path is not a literal checkout-relative path: {path!r}",
            code="AUTH_CHECKOUT_PATHS",
            stage="authorization",
        )
    parts = Path(path).parts
    if any(part in ("", ".", "..", ".git") for part in parts):
        raise SecurityViolation(
            f"edit path contains an unsafe component: {path!r}",
            code="AUTH_CHECKOUT_PATHS",
            stage="authorization",
        )
    if not _filesystem_is_case_insensitive(checkout):
        raise SecurityViolation(
            "native edit matching is case-insensitive but the checkout filesystem is not",
            code="AUTH_FILESYSTEM_CASE_MISMATCH",
            stage="authorization",
        )
    current = checkout
    for part in parts[:-1]:
        current = current / part
        if current.is_symlink():
            raise SecurityViolation(
                f"edit path has a symbolic-link component: {path!r}",
                code="AUTH_CHECKOUT_PATHS",
                stage="authorization",
            )
        if not current.is_dir():
            raise SecurityViolation(
                f"edit path parent is missing or not a directory: {path!r}",
                code="AUTH_CHECKOUT_PATHS",
                stage="authorization",
            )
    leaf = checkout / path
    if leaf.exists() or leaf.is_symlink():
        if leaf.is_symlink():
            raise SecurityViolation(
                f"edit target is a symbolic link: {path!r}",
                code="AUTH_CHECKOUT_PATHS",
                stage="authorization",
            )
        if not leaf.is_file():
            raise SecurityViolation(
                f"edit target is not a regular file: {path!r}",
                code="AUTH_CHECKOUT_PATHS",
                stage="authorization",
            )
        value = leaf.stat()
        if value.st_nlink != 1:
            raise SecurityViolation(
                f"edit target has hard links: {path!r}",
                code="AUTH_CHECKOUT_PATHS",
                stage="authorization",
            )
    if leaf.resolve(strict=False) != checkout / path:
        raise SecurityViolation(
            f"edit target does not resolve to its literal checkout path: {path!r}",
            code="AUTH_CHECKOUT_PATHS",
            stage="authorization",
        )
    return path


def canonical_permissions(
    role: str,
    *,
    checkout: Path | str,
    edit_paths: tuple[str, ...] | list[str] = (),
) -> tuple[dict[str, str], ...]:
    """Build the complete ordered native ruleset for one protected role.

    Session rules are appended after agent rules, and the last matching rule
    wins.  The wildcard deny is therefore the base; only approved read resources
    and exact implementation edit paths are added.  ``execute`` is denied so
    Code Mode cannot regroup denied tools behind one execution tool.
    """

    if role not in ROLES:
        raise SecurityViolation(
            f"unsupported protected role: {role}",
            code="AUTH_ROLE_UNAUTHORIZED",
            stage="authorization",
        )
    root = Path(checkout).expanduser().resolve(strict=True)
    rules: list[dict[str, str]] = [
        {"action": "*", "resource": "*", "effect": "deny"},
        {"action": "read", "resource": "**", "effect": "allow"},
    ]
    rules.extend(
        {"action": "read", "resource": resource, "effect": "deny"}
        for resource in READ_DENY_RESOURCES
    )
    if role == "implementation" and edit_paths:
        for edit_path in edit_paths:
            literal = validate_edit_path(edit_path, checkout=root)
            rules.append(
                {"action": "edit", "resource": literal, "effect": "allow"}
            )
    rules.extend(
        {"action": "edit", "resource": resource, "effect": "deny"}
        for resource in READ_DENY_RESOURCES
    )
    rules.extend(
        {"action": action, "resource": "*", "effect": "deny"}
        for action in DENIED_ACTIONS
    )
    return tuple(rules)


@dataclass(frozen=True)
class AuthorizedRole:
    role: str
    agent: str
    model: dict[str, str]
    permissions: tuple[dict[str, str], ...]


def authorize_role(
    profile: NativeProfile,
    inputs: ProjectInputs,
    *,
    role: str,
    edit_paths: tuple[str, ...] | list[str] = (),
) -> AuthorizedRole:
    authorize_profile(profile, inputs)
    if role not in ROLES:
        raise SecurityViolation(
            f"unsupported protected role: {role}",
            code="AUTH_ROLE_UNAUTHORIZED",
            stage="authorization",
        )
    if role != "implementation" and edit_paths:
        raise SecurityViolation(
            "read-only role cannot receive edit paths",
            code="AUTH_PERMISSIONS_UNSAFE",
            stage="authorization",
        )
    return AuthorizedRole(
        role=role,
        agent=profile.roles[role],
        model=profile.model_ref(),
        permissions=canonical_permissions(
            role, checkout=inputs.resolved_location, edit_paths=edit_paths
        ),
    )


def trusted_config_document(profile: NativeProfile) -> dict[str, Any]:
    """Overlay trusted settings on the approved provider definition."""

    provider_models = {key: dict(value) for key, value in profile.models.items()}
    return {
        "model": profile.model_reference(),
        "fallback": None,
        "formatter": False,
        "automations": False,
        "snapshots": False,
        "share": "disabled",
        "update": "disable",
        "plugins": ["-opencode.tools"],
        "permissions": [
            {"action": "*", "resource": "*", "effect": "deny"},
            {"action": "execute", "resource": "*", "effect": "deny"},
        ],
        "providers": {
            profile.provider_id: {
                "name": profile.provider_id,
                "package": profile.package,
                "settings": dict(profile.settings),
                "models": provider_models,
            }
        },
        "agents": {
            profile.roles["planning"]: {"mode": "primary"},
            profile.roles["review"]: {"mode": "primary"},
            profile.roles["implementation"]: {
                "mode": "primary",
                "system": (
                    "IMPLEMENTATION-FIRST MODE. Treat supplied verified evidence "
                    "and edit locations as established. Start with the specified "
                    "edit when established. Investigate additional source only for "
                    "a concrete uncertainty. Make substantive progress or report a "
                    "precise blocker. Do not repeat an unsuccessful approach without "
                    "new evidence."
                ),
            },
            "title": {"disabled": True},
            "compaction": {"model": profile.model_reference()},
        },
    }


def config_sha256(document: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class AmbientSource:
    kind: str
    path: Path
    state: str
    sha256: str | None = None


def _inspect_file(kind: str, path: Path) -> AmbientSource:
    if path.is_symlink():
        return AmbientSource(kind, path, "symlink")
    if not path.exists():
        return AmbientSource(kind, path, "absent")
    if path.is_dir():
        return AmbientSource(kind, path, "present")
    try:
        return AmbientSource(kind, path, "present", _sha256_file(path))
    except OSError:
        return AmbientSource(kind, path, "unreadable")


def inspect_ambient_sources(
    *,
    home: Path,
    config_directory: Path,
    application_support: Path = SYSTEM_CONFIG_DIRECTORY,
    managed_preferences: Path = MANAGED_PREFERENCE_ROOT,
    os_username: str | None = None,
) -> tuple[AmbientSource, ...]:
    """Inventory system, MDM and private-home sources before launch."""

    username = os_username or os.environ.get("USER") or ""
    sources = [
        _inspect_file("system-config", application_support),
        _inspect_file(
            "managed-preferences",
            managed_preferences / username / "ai.opencode.managed.plist",
        ),
        _inspect_file(
            "managed-preferences",
            managed_preferences / "ai.opencode.managed.plist",
        ),
        _inspect_file("home-claude", home / ".claude"),
        _inspect_file("home-agents", home / ".agents"),
        _inspect_file("config-instructions", config_directory / "AGENTS.md"),
        _inspect_file("config-instructions", config_directory / "CLAUDE.md"),
        _inspect_file("config-plugins", config_directory / "plugins"),
    ]
    return tuple(sources)


def require_ambient_isolation(
    sources: tuple[AmbientSource, ...],
    *,
    approved: Mapping[str, str | None] | None = None,
) -> None:
    approved = approved or {}
    blocked = []
    for source in sources:
        if source.state == "absent":
            continue
        expected = approved.get(str(source.path))
        if expected is None and str(source.path) in approved:
            continue
        if expected is not None and source.sha256 == expected:
            continue
        blocked.append(f"{source.path} ({source.state})")
    if blocked:
        raise Hold(
            "unapproved system, managed, home or private configuration source is present: "
            + "; ".join(blocked),
            code="AUTH_AMBIENT_SOURCE_PRESENT",
            stage="authorization",
            next_action=(
                "remove the ambient source or record explicit approved applicability "
                "before protected inference"
            ),
        )


def directory_inventory_identity(
    path: Path | str, *, entry_bound: int = DIRECTORY_INVENTORY_BOUND
) -> str:
    """Hash the exact shape and bytes of one directory-shaped authority source.

    Directory-shaped sources (``.opencode``, ``.agents`` and ``.claude``) carry
    configuration and instructions as a tree, so a content hash of one file is
    not an authority identity.  The inventory covers every entry as
    ``(relative path, kind, mode, content hash or symlink target)`` in sorted
    order: a rename, added file, mode change or symlink substitution produces a
    different identity, and the operator must approve that exact identity.
    """

    root = Path(path).expanduser()
    if not root.is_dir() or root.is_symlink():
        raise SecurityViolation(
            f"directory authority source is not a real directory: {root}",
            code="AUTH_INVENTORY_UNREADABLE",
            stage="authorization",
        )
    records: list[str] = []
    entries = 0
    for directory, names, files in os.walk(root):
        for name in sorted(names) + sorted(files):
            entry = Path(directory) / name
            relative = os.fsdecode(entry.relative_to(root))
            entries += 1
            if entries > entry_bound:
                raise Hold(
                    f"directory authority inventory exceeds {entry_bound} entries: {root}",
                    code="AUTH_INVENTORY_BOUND",
                    stage="authorization",
                    next_action="reduce the approved directory or report the bounded inventory",
                )
            if entry.is_symlink():
                kind, detail = "symlink", os.fsdecode(os.readlink(entry))
            elif entry.is_dir():
                kind, detail = "directory", ""
            elif entry.is_file():
                kind, detail = "file", _sha256_file(entry)
            else:
                kind, detail = "other", ""
            mode = "link" if entry.is_symlink() else oct(entry.stat().st_mode & 0o777)
            records.append(f"{relative}\t{kind}\t{mode}\t{detail}")
    payload = "\n".join(sorted(records)).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def scan_checkout_authority(
    checkout: Path,
    *,
    approved_instruction_hashes: Mapping[str, str] | None = None,
    approved_directories: Mapping[str, str] | None = None,
) -> None:
    """Reject candidate config or instruction sources inside the checkout.

    The native read tool discovers nearby AGENTS.md/CLAUDE.md after a read.
    Scanning before dispatch keeps those sources from entering a protected turn
    unless the operator approved their exact bytes.

    File sources ``AGENTS.md``, ``CLAUDE.md``, ``opencode.json`` and
    ``opencode.jsonc`` are approved by exact file hash through
    ``ProjectInputs.approved_instruction_hashes``.  Directory-shaped sources
    (``.opencode``, ``.agents`` and ``.claude``) are approved by exact
    inventory identity through
    ``ProjectInputs.approved_instruction_directories``: the key is the path
    relative to the checkout and the value is the SHA-256 of
    ``directory_inventory_identity`` for that directory.  Anything that does
    not match an approved identity is reported and rejected.
    """

    root = Path(checkout).expanduser().resolve(strict=True)
    approved = approved_instruction_hashes or {}
    approved_directory_identities = approved_directories or {}
    found: list[str] = []
    inspected = 0
    for directory, names, files in os.walk(root):
        names[:] = [
            name
            for name in names
            if name not in {".git", "node_modules", "__pycache__"}
        ]
        inspected += len(names) + len(files)
        if inspected > 50_000:
            raise Hold(
                "checkout authority scan exceeded its bounded entry count",
                code="AUTH_CHECKOUT_SCAN_BOUND",
                stage="authorization",
            )
        for name in tuple(names) + tuple(files):
            if name not in CANDIDATE_NAMES:
                continue
            path = Path(directory) / name
            relative = str(path.relative_to(root))
            if path.is_symlink():
                found.append(f"{relative} (symlink)")
                continue
            if name in DIRECTORY_SHAPED_NAMES:
                if not path.is_dir():
                    # A file with a directory-shaped name cannot be inventoried
                    # and is never approved by a directory identity.
                    found.append(relative)
                    continue
                try:
                    inventory = directory_inventory_identity(path)
                except Hold as boundary:
                    raise boundary from None
                except SecurityViolation as unreadable:
                    found.append(f"{relative} (unreadable)")
                    continue
                if approved_directory_identities.get(relative) == inventory:
                    continue
                found.append(f"{relative} ({inventory})")
                continue
            try:
                digest = _sha256_file(path)
            except OSError:
                found.append(f"{relative} (unreadable)")
                continue
            if name in {"opencode.json", "opencode.jsonc", "AGENTS.md", "CLAUDE.md"}:
                if approved.get(relative) == digest:
                    continue
                found.append(f"{relative} ({digest})")
            else:
                found.append(relative)
    if found:
        raise Hold(
            "checkout contains unapproved configuration or instruction sources: "
            + ", ".join(sorted(found)),
            code="AUTH_CANDIDATE_SOURCE_PRESENT",
            stage="authorization",
            next_action=(
                "remove the candidate source or approve its exact file hash or "
                "directory inventory identity in project inputs"
            ),
        )


@dataclass(frozen=True)
class NativeEnvironment:
    root: Path
    home: Path
    config_directory: Path
    data_directory: Path
    cache_directory: Path
    state_directory: Path
    temp_directory: Path
    work_directory: Path
    log_directory: Path
    database_path: Path
    config_path: Path
    config_hash: str
    password: str = field(repr=False)
    environment: Mapping[str, str] = field(repr=False)

    def child_environment(self) -> dict[str, str]:
        return dict(self.environment)

    def redacted(self) -> dict[str, Any]:
        return {
            "root": str(self.root),
            "home": str(self.home),
            "config_directory": str(self.config_directory),
            "database_path": str(self.database_path),
            "work_directory": str(self.work_directory),
            "log_directory": str(self.log_directory),
            "config_sha256": self.config_hash,
            "environment_keys": sorted(self.environment),
        }


def checkout_authority_inventory(
    checkout: Path, *, entry_bound: int = DIRECTORY_INVENTORY_BOUND
) -> dict[str, str]:
    """Report every candidate source identity the operator would have to approve.

    Onboarding uses this when the scan rejects the checkout: the HOLD becomes
    actionable because each file hash or directory inventory identity is exactly
    what ``ProjectInputs`` accepts, with no approval inferred by the controller.
    """

    root = Path(checkout).expanduser().resolve(strict=True)
    inventory: dict[str, str] = {}
    for directory, names, files in os.walk(root):
        names[:] = [
            name
            for name in names
            if name not in {".git", "node_modules", "__pycache__"}
        ]
        for name in tuple(names) + tuple(files):
            if name not in CANDIDATE_NAMES:
                continue
            path = Path(directory) / name
            relative = str(path.relative_to(root))
            if path.is_symlink():
                inventory[relative] = "symlink"
            elif path.is_dir():
                inventory[relative] = directory_inventory_identity(
                    path, entry_bound=entry_bound
                )
            else:
                try:
                    inventory[relative] = _sha256_file(path)
                except OSError:
                    inventory[relative] = "unreadable"
    return inventory


def _fresh_private_directory(path: Path) -> Path:
    if path.exists() or path.is_symlink():
        raise SecurityViolation(
            f"fresh private directory already exists: {path}",
            code="AUTH_ENVIRONMENT_EXISTS",
            stage="authorization",
        )
    path.mkdir(mode=0o700, parents=False, exist_ok=False)
    os.chmod(path, 0o700)
    return path


def prepare_native_environment(
    profile: NativeProfile,
    inputs: ProjectInputs,
    *,
    approved_ambient: Mapping[str, str | None] | None = None,
) -> NativeEnvironment:
    """Create one fresh private native environment and trusted profile."""

    authorize_profile(profile, inputs)
    root = inputs.profile.root.resolve(strict=False)
    checkout = inputs.resolved_location
    if root == checkout or root.is_relative_to(checkout) or checkout.is_relative_to(root):
        raise SecurityViolation(
            "native profile root must be separate from the authorized checkout",
            code="AUTH_PROFILE_UNTRUSTED",
            stage="authorization",
        )
    root.parent.mkdir(parents=True, exist_ok=True)
    _fresh_private_directory(root)
    directories = {}
    try:
        for name in ("home", "config", "data", "cache", "state", "tmp", "work", "logs"):
            directories[name] = _fresh_private_directory(root / name)
        config_directory = _fresh_private_directory(root / "config" / "opencode")
        config = trusted_config_document(profile)
        config_path = config_directory / "opencode.json"
        encoded = json.dumps(
            config, indent=2, sort_keys=True, ensure_ascii=False
        ).encode("utf-8")
        config_path.write_bytes(encoded)
        os.chmod(config_path, 0o600)
        password = secrets.token_urlsafe(32)
        environment = {
            "HOME": str(directories["home"]),
            "XDG_CONFIG_HOME": str(directories["config"]),
            "XDG_DATA_HOME": str(directories["data"]),
            "XDG_CACHE_HOME": str(directories["cache"]),
            "XDG_STATE_HOME": str(directories["state"]),
            "TMPDIR": str(directories["tmp"]),
            "OPENCODE_CONFIG_DIR": str(config_directory),
            "OPENCODE_DB": str(directories["state"] / "opencode.db"),
            "OPENCODE_CONFIG_PROJECT_DISABLE": "1",
            "OPENCODE_DISABLE_CLAUDE_CODE": "1",
            "OPENCODE_DISABLE_MODELS_FETCH": "1",
            "PATH": MINIMAL_PATH,
            "TZ": "UTC",
            "LANG": "C.UTF-8",
            "OPENCODE_PASSWORD": password,
        }
        environment = {
            key: value
            for key, value in environment.items()
            if key.upper() not in {
                "HTTP_PROXY",
                "HTTPS_PROXY",
                "ALL_PROXY",
                "NO_PROXY",
            }
        }
        sources = inspect_ambient_sources(
            home=directories["home"],
            config_directory=config_directory,
        )
        require_ambient_isolation(sources, approved=approved_ambient)
        scan_checkout_authority(
            checkout,
            approved_instruction_hashes=inputs.approved_instruction_hashes,
            approved_directories=inputs.approved_instruction_directories,
        )
        return NativeEnvironment(
            root=root,
            home=directories["home"],
            config_directory=config_directory,
            data_directory=directories["data"],
            cache_directory=directories["cache"],
            state_directory=directories["state"],
            temp_directory=directories["tmp"],
            work_directory=directories["work"],
            log_directory=directories["logs"],
            database_path=directories["state"] / "opencode.db",
            config_path=config_path,
            config_hash=config_sha256(config),
            password=password,
            environment=environment,
        )
    except BaseException:
        # The caller must discard the whole private root; do not adopt it.
        raise


def provider_request_settings(profile: NativeProfile) -> Mapping[str, Any]:
    """Return the approved provider settings without exposing them in logs."""

    return dict(profile.settings)
