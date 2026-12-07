"""Load the approved Contract, Keepers and Seams documents.

Identity is the SHA-256 of the exact bytes the operator approved.  The manifest
is intentionally separate from the documents so a candidate cannot redefine
its own obligations.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .outcomes import SecurityViolation

KNOWLEDGE_KINDS = ("contract", "keepers", "seams")


@dataclass(frozen=True)
class KnowledgeDocument:
    kind: str
    path: Path | None
    sha256: str
    text: str


@dataclass(frozen=True)
class MaintenanceKnowledge:
    contract: KnowledgeDocument
    keepers: KnowledgeDocument
    seams: KnowledgeDocument

    def documents(self) -> tuple[KnowledgeDocument, ...]:
        return (self.contract, self.keepers, self.seams)


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def _canonical_document_path(path: Path, *, root: Path) -> Path:
    if path.is_absolute():
        raise SecurityViolation(
            "knowledge document path must be relative to the authorized location",
            code="KNOWLEDGE_PATH_UNTRUSTED",
            stage="knowledge",
        )
    resolved_root = root.resolve(strict=True)
    try:
        target = (resolved_root / path).resolve(strict=True)
    except OSError as exc:
        raise SecurityViolation(
            f"knowledge document is unavailable: {path}",
            code="KNOWLEDGE_UNAVAILABLE",
            stage="knowledge",
        ) from exc
    if not target.is_relative_to(resolved_root):
        raise SecurityViolation(
            "knowledge document escapes the authorized location",
            code="KNOWLEDGE_PATH_UNTRUSTED",
            stage="knowledge",
        )
    if not target.is_file():
        raise SecurityViolation(
            f"knowledge document is not a file: {path}",
            code="KNOWLEDGE_UNAVAILABLE",
            stage="knowledge",
        )
    return target


def load_maintenance_knowledge(
    manifest_path: Path | str, *, authorized_root: Path | str, excluded_root: Path | None = None
) -> MaintenanceKnowledge:
    """Load exactly one Contract, Keepers and Seams document.

    Missing, duplicate, unknown, escaped or changed documents fail closed.
    """

    manifest = Path(manifest_path).expanduser()
    root = Path(authorized_root).expanduser()
    try:
        manifest = manifest.resolve(strict=True)
        if excluded_root is not None and manifest.is_relative_to(excluded_root):
            raise SecurityViolation("knowledge manifest is inside the checkout",
                                    code="KNOWLEDGE_PATH_UNTRUSTED", stage="knowledge")
        payload = json.loads(
            manifest.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise SecurityViolation(
            f"knowledge manifest cannot be loaded: {manifest}",
            code="KNOWLEDGE_UNAVAILABLE",
            stage="knowledge",
        ) from exc
    if not isinstance(payload, dict) or set(payload) != {"documents"}:
        raise SecurityViolation(
            "knowledge manifest must contain only a documents list",
            code="KNOWLEDGE_INVALID",
            stage="knowledge",
        )
    entries = payload["documents"]
    if not isinstance(entries, list):
        raise SecurityViolation(
            "knowledge manifest documents must be a list",
            code="KNOWLEDGE_INVALID",
            stage="knowledge",
        )
    selected: dict[str, KnowledgeDocument] = {}
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"kind", "path", "sha256"}:
            raise SecurityViolation(
                "knowledge manifest entry is malformed",
                code="KNOWLEDGE_INVALID",
                stage="knowledge",
            )
        kind = entry["kind"]
        if kind not in KNOWLEDGE_KINDS:
            raise SecurityViolation(
                f"unknown knowledge document kind: {kind!r}",
                code="KNOWLEDGE_INVALID",
                stage="knowledge",
            )
        if kind in selected:
            raise SecurityViolation(
                f"duplicate knowledge document kind: {kind}",
                code="KNOWLEDGE_INVALID",
                stage="knowledge",
            )
        expected = entry["sha256"]
        if not isinstance(expected, str) or len(expected) != 64:
            raise SecurityViolation(
                f"knowledge document hash is malformed: {kind}",
                code="KNOWLEDGE_INVALID",
                stage="knowledge",
            )
        path = _canonical_document_path(Path(entry["path"]), root=root)
        if excluded_root is not None and path.is_relative_to(excluded_root):
            raise SecurityViolation("knowledge document is inside the checkout",
                                    code="KNOWLEDGE_PATH_UNTRUSTED", stage="knowledge")
        try:
            content = path.read_bytes()
            text = content.decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise SecurityViolation("knowledge document is not readable UTF-8",
                                    code="KNOWLEDGE_UNAVAILABLE", stage="knowledge") from exc
        observed = hashlib.sha256(content).hexdigest()
        if observed != expected.lower():
            raise SecurityViolation(
                f"knowledge document changed: {kind}",
                code="KNOWLEDGE_IDENTITY_MISMATCH",
                stage="knowledge",
            )
        if not text.strip():
            raise SecurityViolation(
                f"knowledge document is empty: {kind}",
                code="KNOWLEDGE_INVALID",
                stage="knowledge",
            )
        selected[kind] = KnowledgeDocument(
            kind=kind, path=path, sha256=observed, text=text
        )
    missing = [kind for kind in KNOWLEDGE_KINDS if kind not in selected]
    if missing:
        raise SecurityViolation(
            "knowledge manifest is missing: " + ", ".join(missing),
            code="KNOWLEDGE_INCOMPLETE",
            stage="knowledge",
        )
    return MaintenanceKnowledge(
        contract=selected["contract"],
        keepers=selected["keepers"],
        seams=selected["seams"],
    )


def knowledge_identity(knowledge: MaintenanceKnowledge) -> Mapping[str, str]:
    """Return the evidence-safe identity of all three documents."""

    return {document.kind: document.sha256 for document in knowledge.documents()}
