"""Directed rejection history and eligibility for a fresh dispatch."""

import shlex

from .state import hold, identity


REPORT_DEFECT = "DIRECTED_REPORT_DEFECT"
CLARIFICATION_LIMIT = "DIRECTED_CLARIFICATION_EXHAUSTED"
MAX_CLARIFICATIONS = 2
MODEL_UNAVAILABLE = "DIRECTED_MODEL_UNAVAILABLE"
MODEL_RETRY_DELAYS = (0, 10)
CORRECTION_LIMIT = "DIRECTED_CORRECTION_EXHAUSTED"
LIMIT_ACTION = ("No further unchanged reassessment. Inspect the failed report and supply material evidence "
                "with --engineering-context PATH for engineering, or retire the batch without acceptance.")


def rejection(turn, blocker, *, delta=False):
    code = blocker["code"]
    field = {
        "DIRECTED_REVIEW_PURPOSE": "purpose", "DIRECTED_REVIEW_STALE": "review_ref",
        "DIRECTED_VALIDATION_ASSESSMENT_MISSING": "validation_assessment",
        "DIRECTED_FINDINGS_OPEN": "resolved_finding_ids", "DIRECTED_VETO_OPEN": "resolutions",
        "DIRECTED_RETRY_EVIDENCE": "retry_check", "DIRECTED_RESULT_INCOMPLETE": "terminal JSON",
    }.get(code)
    if code == REPORT_DEFECT:
        kind = "communication"
    elif field:
        kind = "invalid_result"
    elif code == MODEL_UNAVAILABLE:
        kind = "provider_unavailable"
    elif code in {"DIRECTED_IMPLEMENT_HOLD", "DIRECTED_ACCEPT_HOLD"}:
        kind = "veto"
    elif code in {"DIRECTED_TURN_INCOMPLETE", "DIRECTED_SOURCE_INELIGIBLE", "DIRECTED_INTERRUPTED"}:
        kind = "native_completion"
    elif code == "DIRECTED_DECISION_SUPERSEDED":
        kind = "superseded"
    elif code == "DIRECTED_NO_PROGRESS":
        kind = "evidence_gap"
    else:
        kind = "safety"
    recovery = turn.get("recovery") or {}
    reason = dict(blocker, classification=kind, boundary=field or kind,
                  grammar=turn.get("representation_version", "legacy-fenced"),
                  contract=turn.get("result_schema_version"), requires_checkpoint=delta)
    if kind == "veto":
        value = turn["result"]
        reason["reported_objections"] = (value.get("blockers") or value.get("missing_evidence")
                                         or [value.get("validation_assessment")])
    attempt = recovery.get("clarification", 0)
    if attempt and code in (REPORT_DEFECT, MODEL_UNAVAILABLE):
        reason["eligibility"] = "clarify" if attempt < MAX_CLARIFICATIONS else "exhausted"
    elif code == REPORT_DEFECT and (not recovery.get("correction") or delta):
        reason["eligibility"] = "clarify"
    elif kind == "provider_unavailable":
        count = recovery.get("provider_attempt", 0) + 1
        reason.update(attempt=count, eligibility="automatic" if count <= len(MODEL_RETRY_DELAYS) else "change model")
    elif kind == "safety":
        reason["eligibility"] = "reconcile"
        if reason.get("next_action") in (None, "reconcile the recorded evidence before resuming"):
            reason["next_action"] = ("Keep the checkout exclusive. Compare the recorded Git and native evidence "
                                     "against the current checkout and resolve the discrepancy before new work.")
    elif recovery.get("correction") and not delta:
        reason["eligibility"] = "exhausted"
    else:
        reason["eligibility"] = "ordinary reassessment"
    return reason


def prior_rejection(details, turn):
    reason = details.get("rejections", {}).get(turn["turn_id"]) or turn.get("rejection")
    if not reason and turn.get("reconciliation"):
        reason = rejection(turn, turn["reconciliation"]["blocker"])
    if not reason and turn["status"] == "incomplete":
        blocker = details.get("blocker") or {}
        if (turn is details["turns"][-1] and blocker.get("code") in {
                "DIRECTED_RESULT_INCOMPLETE", "DIRECTED_ACCEPT_HOLD", "DIRECTED_IMPLEMENT_HOLD",
                "DIRECTED_REVIEW_PURPOSE", "DIRECTED_REVIEW_STALE"}):
            return rejection(turn, {k: blocker[k] for k in ("code", "message")})
        # Old journals have no durable parser diagnosis. Never reparse or
        # ascribe the current batch blocker to an unrelated earlier turn.
        reason = dict(classification="historical", code="DIRECTED_HISTORICAL_INCOMPLETE",
                      message="Historical incomplete turn. No decision authority transfers.",
                      eligibility="ordinary reassessment")
    return reason


def resume_action(batch, role, reason):
    details = batch["details"]
    command = ["forksync", "directed", "resume", "--run-id", batch["batch_id"],
               "--checkout", batch["authority"]["config"]["checkout"]]
    if path := details.get("config_path"):
        command.extend(["--config", path])
    elif not (batch["authority"].get("internal_config") or batch["authority"].get("repeat_from")):
        command.extend(["--config", "PATH"])
    eligibility = reason["eligibility"]
    if eligibility == "clarify":
        return f"Continue automatic report clarification with tools denied. Run {shlex.join(command)}"
    if eligibility == "reconcile":
        return reason.get("next_action") or "Reconcile the original effect and checkout before any new work."
    if eligibility == "exhausted":
        return LIMIT_ACTION
    lead = "For a new judgment"
    if eligibility == "change model":
        lead = "Provider attempts exhausted. Substitute an available authorized model"
        command.extend(["--replace-model", role + "=PROVIDER/MODEL#VARIANT"])
    authority = "writable IMPLEMENT" if role == "implement" else "independent ACCEPT with shell access"
    return (f"{lead}, authorize ordinary {authority}. This consumes model turns and may lead to edits "
            f"and validation. Run {shlex.join(command)}")


def next_recovery(controller, role):
    """Charge by linking the prior attempt inside the ordinary prompt intent."""
    details = controller.details
    if not details["turns"]:
        return None
    last = details["turns"][-1]
    reason = prior_rejection(details, last)
    if not reason or last["role"] != role:
        return None
    manifest = last["manifest"]
    prior = last.get("recovery") or {}
    provider = reason["classification"] == "provider_unavailable"
    same_model = controller.binding(role) == manifest["binding"]
    premise = identity(dict(role=role, tree=details["current_checkpoint"]["tree"],
                            authority=controller.batch["authority_sha256"], validation=details.get("validation_ref"),
                            context=sorted(details.get("engineering_context", {})),
                            findings=sorted(details["findings"])))
    recovery = dict(turn_id=last["turn_id"], effect_id=last["effect_id"], code=reason["code"],
                    basis=last["observation"]["sha256"], premise=premise, rule="directed-recovery/1")
    if reason["eligibility"] == "clarify" and not controller.context_pending():
        # A proven unsent, abandoned intent still spent a turn. An unresolved
        # intent bypasses this function and keeps its exact number and ID.
        spent = prior.get("clarification", 0) + details["consumption"]["turns"] - reason["charged_turns"]
        if spent >= MAX_CLARIFICATIONS:
            hold(CLARIFICATION_LIMIT, "Report clarification exhausted. " + reason["message"], LIMIT_ACTION)
        return dict(recovery, action="automatic report clarification", clarification=spent + 1,
                    correction=prior["correction"] if prior.get("clarification") else last["turn_id"])
    # A failed restricted request cannot start an unrestricted provider retry.
    if provider and not prior.get("clarification"):
        # Switching away and back to an already exhausted binding does
        # not buy another series of identical empty attempts.
        binding = controller.binding(role)
        count = 0
        for turn in reversed(details["turns"]):
            if (turn["role"] != role or (turn.get("rejection") or {}).get("code") != MODEL_UNAVAILABLE):
                break
            if turn["manifest"]["binding"] == binding:
                count += 1
        if count > len(MODEL_RETRY_DELAYS):
            hold(MODEL_UNAVAILABLE, reason["message"], resume_action(controller.batch, role,
                                                                   dict(reason, eligibility="change model")))
        recovery.update(action="retry empty failure" if same_model else "replace unavailable model",
                        provider_attempt=count)
        if prior.get("correction"):
            recovery.update(correction=prior["correction"])
    else:
        if reason["eligibility"] == "reconcile":
            # recover_instruction_removal independently verifies frozen absence,
            # exact bytes and Git state. Only its completed checkpoint can
            # release this specific protected-path stop for new engineering.
            checkpoint = details["checkpoints"][-1]
            if not (reason["code"] == "DIRECTED_PROTECTED_PATH" and controller.context_pending()
                    and checkpoint["source_turn_id"] == last["turn_id"]
                    and checkpoint["commit"] == details["current_checkpoint"]["commit"]):
                hold(reason["code"], reason["message"], resume_action(controller.batch, role, reason))
        if prior.get("correction") and prior["premise"] == premise:
            if prior.get("clarification") == MAX_CLARIFICATIONS and reason["code"] in (REPORT_DEFECT, MODEL_UNAVAILABLE):
                hold(CLARIFICATION_LIMIT, "Report clarification exhausted. " + reason["message"], LIMIT_ACTION)
            hold(CORRECTION_LIMIT, f"{role.upper()} already reassessed this evidence. {reason['message']}", LIMIT_ACTION)
        recovery.update(action="ordinary reassessment", correction=last["turn_id"])
    return recovery


def rejection_history(details):
    """Join immutable observations with actual checkpoints and later dispatches."""
    turns = details["turns"]
    checkpoints = {c["source_turn_id"]: c["commit"] for c in details["checkpoints"]}
    outcomes = {t["recovery"]["turn_id"]: t for t in turns if t.get("recovery")}
    for turn in turns:
        reason = prior_rejection(details, turn)
        if not reason:
            continue
        key = turn["turn_id"]
        following = outcomes.get(key)
        outcome = None
        if following:
            outcome = "incomplete" if prior_rejection(details, following) else following["status"]
        elif turn.get("reconciliation"):
            outcome = "reconciled"
        yield dict(reason, turn_id=key, effect_id=turn["effect_id"], role=turn["role"], purpose=turn["purpose"],
                   checkpoint=checkpoints.get(key, turn["manifest"]["checkpoint"]["commit"]),
                   retained_change=key in checkpoints, seconds=turn["active_seconds"], model=turn["manifest"]["binding"],
                   recovery=following["recovery"] if following else turn.get("reconciliation"),
                   recovery_turn=following["turn_id"] if following else None, outcome=outcome,
                   **{name: turn[name] for name in ("observation", "report", "export")})
