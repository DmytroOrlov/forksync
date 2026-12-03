"""Approved semantic invariants used for evidence and acceptance."""

from __future__ import annotations

from pathlib import PurePosixPath

from ..errors import InvalidInputError
from ..ids import content_sha256, new_opaque_id
from ..state.db import now_ms



def import_approved_contract(
    persistence, project_id, *, source_path, content, version, approved_by,
):
    """Import the operator's exact approved document bytes with its provenance."""
    artifact = persistence.artifacts.put_bytes(content, "application/octet-stream")
    return persistence.repositories.create_contract_version(
        project_id, source_path=source_path, content_hash=content_sha256(content),
        version=version, status="approved", approved_by=approved_by,
        approved_at=now_ms(), content_artifact_id=artifact.artifact_id,
    )

def import_keepers(persistence, contract_id, definitions):
    """Import (semantic ID, polarity, behavior, expected path) definitions."""
    contract = persistence.repositories.get_contract_version(contract_id)
    rows = []
    for semantic_id, polarity, behavior, path in definitions:
        relative = PurePosixPath(path)
        if (
            contract.status != "approved"
            or relative.is_absolute()
            or ".." in relative.parts
            or not relative.parts
            or relative.parts[0] == ".git"
            or not semantic_id
            or not behavior
            or polarity not in {"positive", "negative"}
        ):
            raise InvalidInputError(
                "keeper definition is outside the approved contract",
                code="KEEPER_DEFINITION",
                stage="validation",
            )
        rows.append((
            new_opaque_id(), contract.project_id, contract_id,
            semantic_id, polarity, behavior, relative.as_posix(),
        ))
    with persistence.transaction() as connection:
        connection.executemany("INSERT INTO keeper VALUES (?,?,?,?,?,?,?)", rows)
    return tuple(row[0] for row in rows)


def approved_keepers(persistence, contract_id):
    with persistence.read_connection() as connection:
        return [
            dict(row) for row in connection.execute(
                "SELECT * FROM keeper WHERE contract_id = ? ORDER BY semantic_id",
                (contract_id,),
            )
        ]
