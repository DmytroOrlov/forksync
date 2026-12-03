"""Load the durable controller and reviewer evidence used by promotion."""

from __future__ import annotations

import json

from ..errors import InvalidInputError, SecurityFailure
from ..gitops.topology import run_git
from .policy import validation_definition, verify_validation_inputs
from .review import assistant_review_text, parse_review


def evidence_blockers(persistence, candidate, context, run):
    if not context.validation_bundle_id or not context.review_bundle_id:
        return ["candidate_validation_and_review_required"]
    with persistence.read_connection() as connection:
        validations = connection.execute(
            "SELECT v.*, d.contract_id, d.upstream_sha, d.cwd, d.project_id "
            "FROM validation_run v JOIN validation_definition d "
            "USING (validation_definition_id) WHERE v.validation_id = ?",
            (context.validation_bundle_id,),
        ).fetchone()
        review = connection.execute(
            "SELECT r.*, a.phase, a.execution_outcome, a.result_json AS terminal_result, "
            "s.run_id, s.execution_profile_id, s.role, s.started_at, "
            "s.requested_provider, s.requested_model, s.requested_variant, s.requested_agent, "
            "s.actual_provider, s.actual_model, s.actual_variant, s.actual_agent "
            "FROM review r JOIN dispatch_attempt a ON a.attempt_id = r.attempt_id "
            "AND a.session_id = r.review_session_id "
            "JOIN agent_session s ON s.session_id = r.review_session_id "
            "WHERE r.review_id = ? AND a.run_id = s.run_id "
            "AND a.execution_profile_id = s.execution_profile_id AND a.role = 'review'",
            (context.review_bundle_id,),
        ).fetchone()
        keepers = connection.execute(
            "SELECT k.keeper_id, k.path, kv.validation_definition_id FROM keeper k "
            "LEFT JOIN keeper_validation kv ON kv.keeper_id = k.keeper_id "
            "AND kv.validation_definition_id = ? WHERE k.contract_id = ?",
            (validations["validation_definition_id"] if validations else None,
             context.contract_id),
        ).fetchall()
        blockers = connection.execute(
            "SELECT 1 FROM hold WHERE run_id = ? AND status = 'open' "
            "UNION ALL SELECT 1 FROM finding f JOIN review r USING (review_id) "
            "JOIN candidate c USING (candidate_id) "
            "WHERE c.run_id = ? AND f.status = 'open' LIMIT 1",
            (run.run_id, run.run_id),
        ).fetchone()
        implementation = None
        if candidate.draft_id is not None:
            implementation = connection.execute(
                "SELECT a.attempt_id FROM dispatch_attempt a "
                "JOIN assignment_revision r ON a.assignment_id = r.assignment_id "
                "AND a.assignment_version = r.revision "
                "JOIN agent_session s ON s.session_id = a.session_id "
                "WHERE r.draft_state_id = ? AND a.run_id = ? "
                "AND a.execution_profile_id = ? AND s.execution_profile_id = ? "
                "AND a.role = 'implementation' AND s.role = 'implementation' "
                "AND a.phase = 'reconciled' AND a.execution_outcome = 'completed' "
                "AND s.actual_provider = s.requested_provider "
                "AND s.actual_model = s.requested_model "
                "AND s.actual_variant = s.requested_variant "
                "AND s.actual_agent = s.requested_agent LIMIT 1",
                (candidate.draft_id, run.run_id, context.execution_profile_id,
                 context.execution_profile_id),
            ).fetchone()
        batch = connection.execute(
            "SELECT candidate_id FROM batch WHERE batch_id = ?", (candidate.batch_id,)
        ).fetchone() if candidate.batch_id else None
    reasons = []
    if blockers:
        reasons.append("open_hold_or_finding")
    if candidate.draft_id is not None and implementation is None:
        reasons.append("protected_implementation_evidence_missing")
    if candidate.batch_id and (batch is None or batch["candidate_id"] != candidate.candidate_id):
        reasons.append("candidate_was_superseded")
    if candidate.batch_id:
        reasons.extend(_mutation_blockers(persistence, candidate, context))
    policy_paths = {}
    if validations is None or (
        validations["result"], validations["candidate_id"], validations["tree_sha"],
        validations["contract_id"], validations["upstream_sha"], validations["project_id"],
    ) != (
        "pass", candidate.candidate_id, candidate.tree_sha,
        context.contract_id, candidate.upstream_sha, run.project_id,
    ):
        reasons.append("candidate_validation_not_applicable")
    else:
        try:
            definition = validation_definition(
                persistence, validations["validation_definition_id"]
            )
            verify_validation_inputs(definition)
            policy_paths = json.loads(definition["keeper_paths_json"])
            policy = json.loads(persistence.artifacts.get(validations["policy_artifact_id"]))
            stdout = persistence.artifacts.get(validations["stdout_artifact_id"])
            persistence.artifacts.get(validations["stderr_artifact_id"])
            if (
                definition != policy
                or validations["exit_code"] != definition["expected_exit"]
                or definition["assertion_selector"].encode("utf-8") not in stdout.splitlines()
            ):
                reasons.append("validation_evidence_changed")
        except (InvalidInputError, SecurityFailure, ValueError):
            reasons.append("validation_evidence_changed")
    if not keepers or any(row["validation_definition_id"] is None for row in keepers):
        reasons.append("mandatory_keeper_coverage_missing")
    tracked_paths = set(run_git(
        context.repository_path, ["ls-tree", "-r", "--name-only", "-z", candidate.head_sha]
    ).stdout.split("\0"))
    if any(
        policy_paths.get(row["keeper_id"], row["path"]) not in tracked_paths
        for row in keepers
    ):
        reasons.append("expected_keeper_path_missing")
    if (
        review is None
        or (
            review["candidate_id"], review["tree_sha"], review["validation_id"],
            review["verdict"], review["phase"], review["execution_outcome"],
            review["run_id"], review["execution_profile_id"], review["role"],
        ) != (
            candidate.candidate_id, candidate.tree_sha, context.validation_bundle_id,
            "pass", "reconciled", "completed",
            run.run_id, context.execution_profile_id, "review",
        )
        or validations is None
        or review["started_at"] is None
        or review["started_at"] < validations["ended_at"]
        or any(
            not review[f"actual_{part}"]
            or review[f"actual_{part}"] != review[f"requested_{part}"]
            for part in ("provider", "model", "variant", "agent")
        )
    ):
        reasons.append("independent_review_not_applicable")
    else:
        try:
            correlation = json.loads(review["terminal_result"])["result"]
            terminal = json.loads(persistence.artifacts.get(review["terminal_artifact_id"]))
            if (
                correlation["terminal_artifact_id"] != review["terminal_artifact_id"]
                or terminal["attempt_id"] != review["attempt_id"]
                or terminal["session_id"] != review["review_session_id"]
                or terminal["actual_identity"] != correlation["actual_identity"]
                or parse_review(assistant_review_text(terminal), candidate.tree_sha)
                != json.loads(review["result_json"])
            ):
                reasons.append("review_terminal_correlation_changed")
        except (InvalidInputError, SecurityFailure, ValueError, KeyError, TypeError):
            reasons.append("review_terminal_correlation_changed")
    return reasons


def _mutation_blockers(persistence, candidate, context):
    matching = []
    for operation in persistence.journal.list_for_run(candidate.run_id):
        if (
            operation.kind not in {"rebase", "commit_candidate_repair"}
            or operation.subject_type != "git" or operation.state != "completed"
        ):
            continue
        observed = json.loads(operation.observed_json or "{}")
        if (
            observed.get("head"), observed.get("tree"), observed.get("branch"),
            observed.get("clean"),
        ) == (candidate.head_sha, candidate.tree_sha, candidate.branch, True):
            matching.append(operation)
    if len(matching) != 1:
        return ["candidate_mutation_not_attributable"]
    operation = matching[0]
    if operation.kind == "rebase":
        return [] if operation.subject_id == candidate.batch_id else ["candidate_batch_mismatch"]
    prior = persistence.repositories.get_candidate(operation.subject_id)
    with persistence.read_connection() as connection:
        attempt = connection.execute(
            "SELECT 1 FROM dispatch_attempt a JOIN assignment_revision r "
            "ON a.assignment_id = r.assignment_id AND a.assignment_version = r.revision "
            "JOIN agent_session s ON s.session_id = a.session_id "
            "WHERE r.candidate_id = ? AND a.run_id = ? AND a.execution_profile_id = ? "
            "AND a.phase = 'reconciled' AND a.execution_outcome = 'completed' "
            "AND a.role = 'implementation' AND s.role = 'implementation' "
            "AND s.actual_provider = s.requested_provider AND s.actual_model = s.requested_model "
            "AND s.actual_variant = s.requested_variant AND s.actual_agent = s.requested_agent",
            (prior.candidate_id, candidate.run_id, context.execution_profile_id),
        ).fetchone()
    if prior.batch_id != candidate.batch_id or attempt is None:
        return ["candidate_repair_not_attributable"]
    return []
