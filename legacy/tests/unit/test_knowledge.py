from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from forksync.knowledge import knowledge_identity, load_maintenance_knowledge
from forksync.outcomes import SecurityViolation


class KnowledgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="forksync-knowledge-")
        self.root = Path(self.temp.name)
        self.documents = {}
        for kind in ("contract", "keepers", "seams"):
            path = self.root / f"{kind}.md"
            path.write_text(f"# {kind}\napproved\n", encoding="utf-8")
            self.documents[kind] = path
        self.manifest = self.root / "knowledge.json"
        self._write_manifest()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _entry(self, kind: str, *, digest: str | None = None) -> dict[str, str]:
        path = self.documents[kind]
        return {
            "kind": kind,
            "path": path.name,
            "sha256": digest
            or hashlib.sha256(path.read_bytes()).hexdigest(),
        }

    def _write_manifest(self, entries=None) -> None:
        if entries is None:
            entries = [self._entry(kind) for kind in self.documents]
        self.manifest.write_text(
            json.dumps({"documents": entries}), encoding="utf-8"
        )

    def test_loads_all_three_documents_in_order(self) -> None:
        knowledge = load_maintenance_knowledge(
            self.manifest, authorized_root=self.root
        )
        self.assertEqual(
            knowledge_identity(knowledge),
            {
                kind: hashlib.sha256(path.read_bytes()).hexdigest()
                for kind, path in self.documents.items()
            },
        )
        self.assertEqual(knowledge.keepers.text, "# keepers\napproved\n")

    def test_missing_document_fails_closed(self) -> None:
        self._write_manifest([self._entry("contract"), self._entry("keepers")])
        with self.assertRaises(SecurityViolation) as caught:
            load_maintenance_knowledge(self.manifest, authorized_root=self.root)
        self.assertEqual(caught.exception.code, "KNOWLEDGE_INCOMPLETE")

    def test_changed_document_fails_closed(self) -> None:
        self._write_manifest(
            [
                self._entry("contract"),
                self._entry("keepers", digest="0" * 64),
                self._entry("seams"),
            ]
        )
        with self.assertRaises(SecurityViolation) as caught:
            load_maintenance_knowledge(self.manifest, authorized_root=self.root)
        self.assertEqual(caught.exception.code, "KNOWLEDGE_IDENTITY_MISMATCH")

    def test_duplicate_kind_is_rejected(self) -> None:
        entries = [self._entry(kind) for kind in self.documents]
        entries.append(self._entry("contract"))
        self._write_manifest(entries)
        with self.assertRaises(SecurityViolation) as caught:
            load_maintenance_knowledge(self.manifest, authorized_root=self.root)
        self.assertEqual(caught.exception.code, "KNOWLEDGE_INVALID")

    def test_path_escape_is_rejected(self) -> None:
        self._write_manifest(
            [
                self._entry("contract"),
                self._entry("keepers"),
                {"kind": "seams", "path": "../outside.md", "sha256": "0" * 64},
            ]
        )
        with self.assertRaises(SecurityViolation):
            load_maintenance_knowledge(self.manifest, authorized_root=self.root)


if __name__ == "__main__":
    unittest.main()
