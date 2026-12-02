"""Shared persistence owner consumed by runtime, Git, evidence, and workflow."""

from __future__ import annotations

from pathlib import Path

from ..errors import InvalidInputError
from .artifacts import ArtifactStore
from .db import Database
from .journal import OperationJournal
from .repositories import Repositories

STATE_FILENAME = "state.db"


class Persistence:
    """One SQLite owner plus its content-addressed artifact store."""

    def __init__(
        self,
        state_path: Path | str,
        *,
        artifact_root: Path | str | None = None,
    ) -> None:
        self.database = Database(state_path)
        self.artifacts = ArtifactStore(self.database, artifact_root)
        self.journal = OperationJournal(self.database)
        self.repositories = Repositories(self.database, self.artifacts)
        self._leases = None

    def initialize(self) -> "Persistence":
        self.database.initialize()
        return self

    def verify(self) -> int:
        return self.database.verify()

    @property
    def leases(self):
        if self._leases is None:
            from .locks import LeaseManager

            self._leases = LeaseManager(self.database)
        return self._leases

    def transaction(self):
        return self.database.transaction()

    def read_connection(self):
        return self.database.read_connection()

    def __enter__(self) -> "Persistence":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None


def open_persistence(
    state_path: Path | str,
    *,
    artifact_root: Path | str | None = None,
    create: bool = False,
) -> Persistence:
    """Open the shared owner; creation is explicit, never implicit."""

    persistence = Persistence(state_path, artifact_root=artifact_root)
    if create:
        persistence.initialize()
    elif not persistence.database.path.exists():
        raise InvalidInputError(
            f"state database is missing: {persistence.database.path}",
            code="STATE_NOT_INITIALIZED",
            stage="state",
        )
    else:
        persistence.verify()
    return persistence
