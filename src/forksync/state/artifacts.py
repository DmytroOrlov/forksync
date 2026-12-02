"""Content-addressed artifact storage with integrity verification."""

from __future__ import annotations

import os
import sqlite3
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from ..errors import (
    BlockedError,
    IntegrityFailure,
    InvalidInputError,
    SecurityFailure,
)
from ..ids import content_sha256, new_id, validate_sha256
from .db import Database, now_ms


@dataclass(frozen=True)
class ArtifactRecord:
    artifact_id: str
    sha256: str
    size: int
    media_type: str
    relative_path: str
    created_at: int


@dataclass(frozen=True)
class PendingArtifact:
    sha256: str
    size: int
    media_type: str
    relative_path: str


@dataclass(frozen=True)
class ReferenceScanResult:
    complete: bool
    referenced_artifact_ids: frozenset[str]


class ArtifactStore:
    """State-relative content-addressed storage owned by the persistence layer."""

    def __init__(self, database: Database, root: Path | str | None = None) -> None:
        self.database = database
        self.root = Path(
            root
            if root is not None
            else database.path.parent / "artifacts"
        ).expanduser()

    @staticmethod
    def relative_path_for(sha256: str) -> str:
        return f"{sha256[:2]}/{sha256[2:4]}/{sha256}"

    def _root(self) -> Path:
        try:
            return self.root.resolve()
        except OSError as exc:
            raise SecurityFailure(
                f"artifact root cannot be resolved: {self.root}",
                code="ARTIFACT_ROOT_INVALID",
                stage="artifact",
            ) from exc

    def _check_containment(self, candidate: Path, root: Path) -> None:
        current = candidate
        while current != root and current != current.parent:
            if current.is_symlink():
                raise SecurityFailure(
                    f"artifact path contains a symlink: {current}",
                    code="ARTIFACT_SYMLINK_ESCAPE",
                    stage="artifact",
                )
            current = current.parent
        try:
            resolved = candidate.resolve(strict=False)
        except OSError as exc:
            raise SecurityFailure(
                f"artifact path cannot be resolved: {candidate}",
                code="ARTIFACT_PATH_ESCAPE",
                stage="artifact",
            ) from exc
        if resolved != root and root not in resolved.parents:
            raise SecurityFailure(
                f"artifact path escapes the controller root: {candidate}",
                code="ARTIFACT_PATH_ESCAPE",
                stage="artifact",
            )

    def _destination(self, sha256: str) -> Path:
        root = self._root()
        candidate = root / self.relative_path_for(sha256)
        self._check_containment(candidate, root)
        return candidate

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        descriptor = os.open(path, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    @staticmethod
    def _validate_media_type(media_type: str) -> str:
        if not isinstance(media_type, str) or not media_type.strip():
            raise InvalidInputError(
                "artifact media type must be a non-empty string",
                code="ARTIFACT_MEDIA_TYPE",
                stage="artifact",
            )
        if "\x00" in media_type or "\n" in media_type or "\r" in media_type:
            raise InvalidInputError(
                "artifact media type contains control characters",
                code="ARTIFACT_MEDIA_TYPE",
                stage="artifact",
            )
        return media_type

    def publish_bytes(self, data: bytes, media_type: str) -> PendingArtifact:
        """Write and fsync content, then atomically publish it by hash."""

        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise InvalidInputError(
                "artifact content must be bytes",
                code="ARTIFACT_CONTENT_TYPE",
                stage="artifact",
            )
        content = bytes(data)
        self._validate_media_type(media_type)
        sha256 = content_sha256(content)
        destination = self._destination(sha256)
        destination.parent.mkdir(parents=True, exist_ok=True)
        self._check_containment(destination, self._root())

        if destination.exists():
            self._verify_file(destination, sha256, len(content))
            return PendingArtifact(
                sha256=sha256,
                size=len(content),
                media_type=media_type,
                relative_path=self.relative_path_for(sha256),
            )

        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=destination.parent,
                prefix=f".{sha256}.",
                suffix=".tmp",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                temporary.write(content)
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_path, destination)
            temporary_path = None
            directories = [destination.parent, destination.parent.parent, self._root()]
            for directory in dict.fromkeys(directories):
                if directory.exists():
                    self._fsync_directory(directory)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink(missing_ok=True)

        return PendingArtifact(
            sha256=sha256,
            size=len(content),
            media_type=media_type,
            relative_path=self.relative_path_for(sha256),
        )

    def _verify_file(self, path: Path, sha256: str, expected_size: int) -> bytes:
        try:
            content = path.read_bytes()
        except FileNotFoundError as exc:
            raise IntegrityFailure(
                f"artifact content is missing: {path}",
                code="ARTIFACT_CONTENT_MISSING",
                stage="artifact",
            ) from exc
        except OSError as exc:
            raise IntegrityFailure(
                f"artifact content cannot be read: {path}",
                code="ARTIFACT_CONTENT_UNREADABLE",
                stage="artifact",
            ) from exc
        if len(content) != expected_size:
            raise IntegrityFailure(
                f"artifact size mismatch: expected {expected_size}, found {len(content)}",
                code="ARTIFACT_SIZE_MISMATCH",
                stage="artifact",
            )
        if content_sha256(content) != sha256:
            raise IntegrityFailure(
                "artifact SHA-256 does not match the recorded identity",
                code="ARTIFACT_HASH_MISMATCH",
                stage="artifact",
            )
        return content

    def _record_from_row(self, row: sqlite3.Row) -> ArtifactRecord:
        return ArtifactRecord(
            artifact_id=str(row["artifact_id"]),
            sha256=str(row["sha256"]),
            size=int(row["size"]),
            media_type=str(row["media_type"]),
            relative_path=str(row["relative_path"]),
            created_at=int(row["created_at"]),
        )

    def _insert_row(
        self,
        connection: sqlite3.Connection,
        pending: PendingArtifact,
        *,
        artifact_id: str,
        created_at: int,
    ) -> None:
        connection.execute(
            "INSERT INTO artifact(artifact_id, sha256, size, media_type, "
            "relative_path, created_at) VALUES (?,?,?,?,?,?)",
            (
                artifact_id,
                pending.sha256,
                pending.size,
                pending.media_type,
                pending.relative_path,
                created_at,
            ),
        )

    def register(
        self,
        pending: PendingArtifact,
        *,
        connection: sqlite3.Connection | None = None,
    ) -> ArtifactRecord:
        if connection is None:
            with self.database.transaction() as transaction:
                return self.register(pending, connection=transaction)

        validate_sha256(pending.sha256)
        self._validate_media_type(pending.media_type)
        if type(pending.size) is not int or pending.size < 0:
            raise InvalidInputError(
                "artifact size must be a non-negative integer",
                code="ARTIFACT_SIZE_INVALID", stage="artifact",
            )
        if pending.relative_path != self.relative_path_for(pending.sha256):
            raise SecurityFailure(
                "artifact path does not match its content identity",
                code="ARTIFACT_PATH_ESCAPE", stage="artifact",
            )
        self._verify_file(
            self._destination(pending.sha256), pending.sha256, pending.size
        )

        row = connection.execute(
            "SELECT * FROM artifact WHERE sha256 = ? AND size = ?",
            (pending.sha256, pending.size),
        ).fetchone()
        if row is not None:
            record = self._record_from_row(row)
            if record.media_type != pending.media_type:
                raise InvalidInputError(
                    "artifact content already exists with different metadata",
                    code="ARTIFACT_METADATA_CONFLICT",
                    stage="artifact",
                )
            self._verify_file(
                self._row_path(record), record.sha256, record.size
            )
            return record

        artifact_id = new_id("art")
        created_at = now_ms()
        try:
            self._insert_row(
                connection,
                pending,
                artifact_id=artifact_id,
                created_at=created_at,
            )
        except sqlite3.IntegrityError:
            row = connection.execute(
                "SELECT * FROM artifact WHERE sha256 = ? AND size = ?",
                (pending.sha256, pending.size),
            ).fetchone()
            if row is None:
                raise
            record = self._record_from_row(row)
            if record.media_type != pending.media_type:
                raise InvalidInputError(
                    "artifact content already exists with different metadata",
                    code="ARTIFACT_METADATA_CONFLICT",
                    stage="artifact",
                )
            self._verify_file(
                self._row_path(record), record.sha256, record.size
            )
            return record
        return ArtifactRecord(
            artifact_id=artifact_id,
            sha256=pending.sha256,
            size=pending.size,
            media_type=pending.media_type,
            relative_path=pending.relative_path,
            created_at=created_at,
        )

    def put_bytes(
        self,
        data: bytes,
        media_type: str,
        *,
        connection: sqlite3.Connection | None = None,
    ) -> ArtifactRecord:
        pending = self.publish_bytes(data, media_type)
        return self.register(pending, connection=connection)

    def _row_path(self, record: ArtifactRecord) -> Path:
        if record.relative_path != self.relative_path_for(record.sha256):
            raise SecurityFailure(
                "artifact metadata path is not the canonical content path",
                code="ARTIFACT_PATH_ESCAPE",
                stage="artifact",
            )
        relative = Path(record.relative_path)
        if relative.is_absolute() or ".." in relative.parts:
            raise SecurityFailure(
                f"artifact metadata contains an unsafe relative path: {record.relative_path}",
                code="ARTIFACT_PATH_ESCAPE",
                stage="artifact",
            )
        root = self._root()
        candidate = root / relative
        self._check_containment(candidate, root)
        return candidate

    def get(
        self,
        artifact_id: str,
        *,
        connection: sqlite3.Connection | None = None,
    ) -> bytes:
        if connection is None:
            with self.database.read_connection() as read_connection:
                return self.get(artifact_id, connection=read_connection)
        row = connection.execute(
            "SELECT * FROM artifact WHERE artifact_id = ?", (artifact_id,)
        ).fetchone()
        if row is None:
            raise IntegrityFailure(
                f"artifact metadata is missing: {artifact_id}",
                code="ARTIFACT_METADATA_MISSING",
                stage="artifact",
            )
        record = self._record_from_row(row)
        path = self._row_path(record)
        if path.is_symlink():
            raise SecurityFailure(
                f"artifact content path is a symlink: {path}",
                code="ARTIFACT_SYMLINK_ESCAPE",
                stage="artifact",
            )
        if not path.exists():
            raise IntegrityFailure(
                f"artifact content is missing: {path}",
                code="ARTIFACT_CONTENT_MISSING",
                stage="artifact",
            )
        return self._verify_file(path, record.sha256, record.size)

    def get_record(self, artifact_id: str) -> ArtifactRecord:
        with self.database.read_connection() as connection:
            row = connection.execute(
                "SELECT * FROM artifact WHERE artifact_id = ?", (artifact_id,)
            ).fetchone()
        if row is None:
            raise IntegrityFailure(
                f"artifact metadata is missing: {artifact_id}",
                code="ARTIFACT_METADATA_MISSING",
                stage="artifact",
            )
        return self._record_from_row(row)

    def find_orphans(self) -> list[Path]:
        root = self._root()
        if not root.exists():
            return []
        with self.database.read_connection() as connection:
            referenced = {
                str(row[0])
                for row in connection.execute(
                    "SELECT relative_path FROM artifact"
                ).fetchall()
            }
        orphans: list[Path] = []
        for path in root.rglob("*"):
            if not path.is_file() or path.name.startswith("."):
                continue
            relative = path.relative_to(root).as_posix()
            if relative not in referenced:
                orphans.append(path)
        return sorted(orphans)

    def prune_orphans(
        self,
        *,
        reference_scan: Callable[[], ReferenceScanResult] | None = None,
    ) -> list[Path]:
        """Retain content unless no deletion is needed; S00 cannot prune safely."""

        if reference_scan is None:
            raise BlockedError(
                "orphan pruning requires a complete applicable reference scan",
                code="ARTIFACT_PRUNE_SCAN_REQUIRED",
                stage="artifact",
                next_action="provide a complete reference scan before deleting content",
            )
        scan = reference_scan()
        if not isinstance(scan, ReferenceScanResult):
            raise InvalidInputError(
                "artifact reference scan returned an unsupported result",
                code="ARTIFACT_PRUNE_SCAN_INVALID",
                stage="artifact",
            )
        if not scan.complete:
            raise BlockedError(
                "artifact reference scan is incomplete",
                code="ARTIFACT_PRUNE_SCAN_INCOMPLETE",
                stage="artifact",
            )

        with self.database.read_connection() as connection:
            rows = connection.execute(
                "SELECT artifact_id FROM artifact"
            ).fetchall()
        unreferenced_rows = [
            str(row["artifact_id"])
            for row in rows
            if str(row["artifact_id"]) not in scan.referenced_artifact_ids
        ]
        orphans = self.find_orphans()
        if not unreferenced_rows and not orphans:
            return []

        raise BlockedError(
            "destructive artifact pruning is not supported in S00",
            code="ARTIFACT_PRUNE_NOT_SUPPORTED",
            stage="artifact",
            next_action=(
                "retain artifacts until the complete reference model and a "
                "crash-safe deletion protocol exist"
            ),
        )


def reference_scan_result(
    referenced_artifact_ids: Iterable[str],
    *,
    complete: bool,
) -> ReferenceScanResult:
    return ReferenceScanResult(
        complete=complete,
        referenced_artifact_ids=frozenset(referenced_artifact_ids),
    )
