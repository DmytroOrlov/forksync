"""Typed controller identifiers and SHA-256 content identities."""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass
from typing import Final

from .errors import InvalidInputError

# Canonical entity prefixes accepted by the data model. Identity tokens are
# opaque, standard-library generated UUID4 hex values.
ENTITY_PREFIXES: Final[tuple[str, ...]] = (
    "prj",
    "repo",
    "run",
    "chk",
    "cand",
    "draft",
    "bat",
    "slc",
    "asg",
    "asgv",
    "turn",
    "dsp",
    "op",
    "val",
    "rev",
    "fnd",
    "hld",
    "prom",
    "cap",
    "mea",
    "trn",
    "art",
)
PREFIX_SET: Final[frozenset[str]] = frozenset(ENTITY_PREFIXES)

_TOKEN_RE = re.compile(r"^[0-9a-f]{32}$")
_ENTITY_RE = re.compile(
    r"^(?:" + "|".join(re.escape(prefix) for prefix in ENTITY_PREFIXES) + r")_[0-9a-f]{32}$"
)
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class IdentifierError(InvalidInputError, ValueError):
    """Raised when an identifier or content identity is malformed."""

    default_code = "INVALID_IDENTIFIER"
    default_stage = "identity"


@dataclass(frozen=True, order=True)
class EntityId:
    """A prefix-qualified opaque controller identity."""

    prefix: str
    token: str

    def __post_init__(self) -> None:
        if self.prefix not in PREFIX_SET:
            raise IdentifierError(f"unknown identifier prefix: {self.prefix!r}")
        if not _TOKEN_RE.fullmatch(self.token):
            raise IdentifierError(f"invalid identifier token: {self.token!r}")

    def __str__(self) -> str:
        return f"{self.prefix}_{self.token}"


@dataclass(frozen=True, order=True)
class ContentId:
    """A SHA-256 content identity, distinct from entity identities."""

    digest: str
    algorithm: str = "sha256"

    def __post_init__(self) -> None:
        if self.algorithm != "sha256":
            raise IdentifierError(f"unsupported content identity: {self.algorithm!r}")
        if not _SHA256_RE.fullmatch(self.digest):
            raise IdentifierError(f"invalid SHA-256 digest: {self.digest!r}")

    def __str__(self) -> str:
        return f"{self.algorithm}:{self.digest}"


def normalize_prefix(prefix: str) -> str:
    normalized = prefix[:-1] if prefix.endswith("_") else prefix
    if normalized not in PREFIX_SET:
        raise IdentifierError(f"unknown identifier prefix: {prefix!r}")
    return normalized


def new_id(prefix: str) -> str:
    """Generate a new stable entity identifier for the supplied prefix."""

    normalized = normalize_prefix(prefix)
    return str(EntityId(normalized, uuid.uuid4().hex))


def new_opaque_id() -> str:
    """Generate an opaque controller ID for a model entity without a prefix."""

    return uuid.uuid4().hex


def validate_id(value: str, expected_prefix: str | None = None) -> str:
    """Validate and return an entity identifier, optionally prefix-bound."""

    if not isinstance(value, str) or not _ENTITY_RE.fullmatch(value):
        raise IdentifierError(f"invalid entity identifier: {value!r}")
    prefix = value.split("_", 1)[0]
    if expected_prefix is not None and prefix != normalize_prefix(expected_prefix):
        raise IdentifierError(
            f"identifier {value!r} does not have prefix {expected_prefix!r}"
        )
    return value


def entity_id(value: str, expected_prefix: str | None = None) -> EntityId:
    validate_id(value, expected_prefix)
    prefix, token = value.split("_", 1)
    return EntityId(prefix, token)


def validate_opaque_identity(value: str, *, label: str = "identity") -> str:
    """Validate an externally owned opaque identity such as a session ID."""

    if not isinstance(value, str):
        raise IdentifierError(f"{label} must be a string")
    if not value or value != value.strip():
        raise IdentifierError(f"{label} must be a non-empty, unpadded string")
    if "\x00" in value or "\n" in value or "\r" in value:
        raise IdentifierError(f"{label} contains control characters")
    if len(value) > 512:
        raise IdentifierError(f"{label} is unreasonably long")
    return value


def content_sha256(data: bytes) -> str:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise IdentifierError("content identity requires bytes")
    return hashlib.sha256(bytes(data)).hexdigest()


def content_id(data: bytes) -> ContentId:
    return ContentId(content_sha256(data))


def validate_sha256(value: str) -> str:
    if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
        raise IdentifierError(f"invalid SHA-256 digest: {value!r}")
    return value
