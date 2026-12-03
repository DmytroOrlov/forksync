"""Execute durable operator validation and retain exact candidate evidence."""

from __future__ import annotations

import json
import subprocess

from ..errors import BlockedError, SecurityFailure
from ..ids import content_sha256, new_id
from ..projects import require_checkout_authority
from ..state.db import now_ms
from .policy import validation_definition, verify_validation_inputs


def require_committed_candidate(persistence, candidate, repository, branch):
    run, registration, lease = require_checkout_authority(
        persistence, candidate.run_id, repository, branch
    )
    observation = registration.observation
    if (
        persistence.repositories.get_candidate(candidate.candidate_id) != candidate
        or candidate.status != "committed"
        or (candidate.head_sha, candidate.tree_sha, candidate.branch)
        != (observation.head, observation.tree, observation.branch)
        or not observation.clean
        or observation.in_progress is not None
    ):
        raise BlockedError(
            "checkout differs from the exact clean committed candidate",
            code="HOLD_CANDIDATE_CHANGED",
            stage="validation",
        )
    return run, observation, lease


def validate_candidate(persistence, candidate, repository, branch, definition_id):
    run, observation, _lease = require_committed_candidate(
        persistence, candidate, repository, branch
    )
    definition = validation_definition(persistence, definition_id)
    if (
        definition["project_id"], definition["upstream_sha"], definition["cwd"]
    ) != (run.project_id, candidate.upstream_sha, str(observation.root)):
        raise SecurityFailure(
            "validation definition does not apply to this revision and checkout",
            code="VALIDATION_POLICY_SCOPE",
            stage="validation",
        )
    environment = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"}
    verify_validation_inputs(definition)
    policy = persistence.artifacts.put_bytes(
        json.dumps(definition, sort_keys=True).encode("utf-8"), "application/json"
    )
    env_fingerprint = content_sha256(
        json.dumps(environment, sort_keys=True).encode("utf-8")
    )
    started = now_ms()
    exit_code = None
    result = "hold"
    try:
        completed = subprocess.run(
            json.loads(definition["argv_json"]),
            cwd=definition["cwd"],
            env=environment,
            shell=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=definition["timeout_seconds"],
        )
    except subprocess.TimeoutExpired as exc:
        stdout, stderr = exc.stdout or b"", exc.stderr or b""
    except OSError as exc:
        stdout, stderr = b"", str(exc).encode("utf-8")
    else:
        exit_code, stdout, stderr = completed.returncode, completed.stdout, completed.stderr
        if exit_code != definition["expected_exit"]:
            result = "fail"
        elif definition["assertion_selector"].encode("utf-8") in stdout.splitlines():
            result = "pass"
    require_committed_candidate(persistence, candidate, repository, branch)
    verify_validation_inputs(definition)
    stdout_artifact = persistence.artifacts.put_bytes(stdout, "application/octet-stream")
    stderr_artifact = persistence.artifacts.put_bytes(stderr, "application/octet-stream")
    identifier = new_id("val")
    with persistence.transaction() as connection:
        connection.execute(
            "INSERT INTO validation_run VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                identifier, definition_id, candidate.candidate_id,
                candidate.tree_sha, stdout_artifact.artifact_id,
                stderr_artifact.artifact_id, exit_code, policy.artifact_id, env_fingerprint,
                result, started, now_ms(),
            ),
        )
    return identifier
