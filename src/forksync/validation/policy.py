"""Import operator-approved, revision-specific validation commands."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath

from ..errors import InvalidInputError, SecurityFailure
from ..gitops.topology import resolve_commit
from ..ids import new_opaque_id
from ..projects import verify_repository


def approve_validation(
    persistence, contract_id, *, repository, upstream_sha, argv,
    assertion_selector, keeper_ids, timeout_seconds, expected_exit=0,
    inputs=(), supersedes=None, independent_verification=None, keeper_relocations=None,
):
    """Import an operator-owned executable and a decisive selection contract.

    Executables and separate assertion programs are hashed at import. The
    approved command emits its selector line after its assertions execute.
    Independent verification is approved evidence of the old-to-new assertion
    mapping and execution of positive and negative controls.
    """
    contract = persistence.repositories.get_contract_version(contract_id)
    registration = verify_repository(persistence, contract.project_id, repository)
    cwd = Path(registration.project_path.canonical_path)
    executable = Path(argv[0]) if argv else Path(".")
    if (
        contract.status != "approved"
        or not executable.is_absolute()
        or not executable.is_file()
        or not assertion_selector
        or "\n" in assertion_selector
        or not keeper_ids
        or not 0 < timeout_seconds < float("inf")
    ):
        raise InvalidInputError(
            "validation requires operator-owned argv, a decisive selector and a finite timeout",
            code="VALIDATION_POLICY_INVALID",
            stage="validation",
        )
    upstream_sha = resolve_commit(cwd, upstream_sha)
    input_hashes = {}
    files = [executable, *(Path(path) for path in inputs)]
    for argument in argv[1:]:
        # File arguments must be operator-owned. Inline argv (such as Python
        # -c) is already frozen as part of the definition.
        try:
            path = cwd / argument
            if len(argument) < 1024 and "\n" not in argument and path.is_file():
                files.append(path)
        except (OSError, ValueError):
            continue
    for path in files:
        resolved = path.resolve()
        if not path.is_absolute() or resolved.is_relative_to(cwd) or not path.is_file():
            raise SecurityFailure(
                "validation control is stored in the candidate checkout",
                code="VALIDATION_CANDIDATE_CONTROLLED",
                stage="validation",
            )
        input_hashes[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()

    approval = None
    relocations = keeper_relocations or {}
    if supersedes or independent_verification or relocations:
        if not supersedes or not isinstance(independent_verification, dict) or not all(
            isinstance(independent_verification.get(key), str)
            and independent_verification[key].strip()
            for key in ("reviewer", "assertion_mapping", "positive_evidence", "negative_evidence")
        ) or independent_verification["reviewer"] == contract.approved_by:
            raise InvalidInputError(
                "validation replacement requires independent assertion-preserving evidence",
                code="VALIDATION_REPLACEMENT_APPROVAL_REQUIRED",
                stage="validation",
            )
        for key in ("positive_evidence", "negative_evidence"):
            if not persistence.artifacts.get(independent_verification[key]):
                raise InvalidInputError(
                    "replacement evidence must include both executed behavioral controls",
                    code="VALIDATION_REPLACEMENT_EVIDENCE",
                    stage="validation",
                )
        approval = persistence.artifacts.put_bytes(
            json.dumps(independent_verification, sort_keys=True).encode(), "application/json"
        ).artifact_id

    identifier = new_opaque_id()
    with persistence.transaction() as connection:
        expected = set(keeper_ids)
        actual = {
            row["keeper_id"]: row["path"] for row in connection.execute(
                "SELECT keeper_id, path FROM keeper WHERE contract_id = ?", (contract_id,)
            )
        }
        if not expected <= actual.keys() or not relocations.keys() <= expected:
            raise InvalidInputError(
                "validation references a keeper outside the approved contract",
                code="VALIDATION_KEEPER_SCOPE",
                stage="validation",
            )
        if supersedes:
            previous = connection.execute(
                "SELECT * FROM validation_definition WHERE validation_definition_id = ? "
                "AND contract_id = ?", (supersedes, contract_id),
            ).fetchone()
            prior_keepers = {
                row["keeper_id"] for row in connection.execute(
                    "SELECT keeper_id FROM keeper_validation WHERE validation_definition_id = ?",
                    (supersedes,),
                )
            }
            if previous is None or expected != prior_keepers:
                raise InvalidInputError(
                    "replacement does not preserve the approved keeper set",
                    code="VALIDATION_REPLACEMENT_KEEPERS",
                    stage="validation",
                )
        else:
            for keeper in expected:
                existing = connection.execute(
                    "SELECT 1 FROM keeper_validation kv JOIN validation_definition d "
                    "USING (validation_definition_id) WHERE kv.keeper_id = ? "
                    "AND d.cwd = ? AND d.upstream_sha = ?",
                    (keeper, str(cwd), upstream_sha),
                ).fetchone()
                if existing:
                    raise InvalidInputError(
                        "replacing approved validation requires independent evidence",
                        code="VALIDATION_REPLACEMENT_APPROVAL_REQUIRED",
                        stage="validation",
                    )
        approved_paths = {keeper_id: actual[keeper_id] for keeper_id in expected}
        for keeper_id, new_path in relocations.items():
            relative = PurePosixPath(new_path)
            if (
                relative.is_absolute() or not relative.parts
                or ".." in relative.parts or relative.parts[0] == ".git"
            ):
                raise InvalidInputError(
                    "relocated keeper path is outside project scope",
                    code="VALIDATION_REPLACEMENT_PATH",
                    stage="validation",
                )
            approved_paths[keeper_id] = relative.as_posix()
        connection.execute(
            "INSERT INTO validation_definition VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                identifier, contract.project_id, contract_id, upstream_sha,
                json.dumps(argv), str(cwd), timeout_seconds, expected_exit,
                assertion_selector, json.dumps(input_hashes, sort_keys=True),
                json.dumps(approved_paths, sort_keys=True), supersedes, approval,
            ),
        )
        connection.executemany(
            "INSERT INTO keeper_validation VALUES (?,?)",
            [(keeper_id, identifier) for keeper_id in sorted(expected)],
        )
    return identifier


def validation_definition(persistence, definition_id):
    with persistence.read_connection() as connection:
        row = connection.execute(
            "SELECT d.* FROM validation_definition d JOIN contract_version c "
            "ON c.contract_id = d.contract_id "
            "WHERE d.validation_definition_id = ? AND c.status = 'approved' "
            "AND NOT EXISTS (SELECT 1 FROM validation_definition newer "
            "WHERE newer.supersedes_validation_definition_id = d.validation_definition_id "
            "AND newer.upstream_sha = d.upstream_sha)",
            (definition_id,),
        ).fetchone()
    if row is None:
        raise InvalidInputError(
            "validation definition is missing, unapproved, or superseded",
            code="VALIDATION_DEFINITION_INACTIVE",
            stage="validation",
        )
    return dict(row)


def verify_validation_inputs(definition):
    for path, digest in json.loads(definition["inputs_json"]).items():
        source = Path(path)
        if (
            not source.is_file()
            or source.resolve().is_relative_to(Path(definition["cwd"]))
            or hashlib.sha256(source.read_bytes()).hexdigest() != digest
        ):
            raise SecurityFailure(
                "operator validation input changed after approval",
                code="VALIDATION_INPUT_CHANGED",
                stage="validation",
            )
