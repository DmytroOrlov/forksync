package forksync.probe

import zio.json.ast.Json.*
import JournalJson.*

object Rejections:
  def history(b: Batch): List[Obj] =
    val commits = b.checkpoints.map(c => c.field("source_turn_id") -> c.required("commit")).toMap
    val recoveries = b.turns.flatMap(t => t.field("recovery").asObject.map(_.required("turn_id") -> t)).toMap
    val rejected = b.turns.flatMap(t => prior(b, t).map(t.required("turn_id") -> _)).toMap
    for
      turn <- b.turns
      id = turn.required("turn_id")
      reason <- rejected.get(id)
    yield
      val next = recoveries.get(id)
      val manifest = turn.obj("manifest")
      val outcome = next match
        case Some(t) if rejected.contains(t.required("turn_id")) => Str("incomplete")
        case Some(t) => t.required("status")
        case None if turn.field("reconciliation").asObject.nonEmpty => Str("reconciled")
        case _ => Null
      reason.merge(turn.select("turn_id", "effect_id", "role", "purpose", "observation", "report", "export")).updated(
        "checkpoint" -> commits.getOrElse(id, manifest.obj("checkpoint").required("commit")),
        "retained_change" -> Bool(commits.contains(id)), "seconds" -> turn.required("active_seconds"),
        "model" -> manifest.required("binding"), "recovery" -> next.fold(turn.field("reconciliation"))(_.field("recovery")),
        "recovery_turn" -> next.fold[zio.json.ast.Json](Null)(_.field("turn_id")), "outcome" -> outcome)

  private def prior(b: Batch, t: Obj): Option[Obj] =
    val saved = b.details.field("rejections").asObject.flatMap(_.field(t.text("turn_id")).asObject)
    saved.orElse(t.field("rejection").asObject)
      .orElse(t.field("reconciliation").asObject.map(r => classify(t, r.obj("blocker"))))
      .orElse(Option.when(t.text("status") == "incomplete")(historical(b, t)))

  // Only the last incomplete turn can inherit a legacy parser diagnosis.
  // Reading history never reparses the report or records a new decision.
  private def historical(b: Batch, t: Obj): Obj =
    val known = Set("DIRECTED_RESULT_INCOMPLETE", "DIRECTED_ACCEPT_HOLD", "DIRECTED_IMPLEMENT_HOLD",
      "DIRECTED_REVIEW_PURPOSE", "DIRECTED_REVIEW_STALE")
    b.blocker match
      case Some(blocker) if b.turns.last.eq(t) && known(blocker.text("code")) =>
        classify(t, blocker.select("code", "message"))
      case _ => Obj("classification" -> Str("historical"), "code" -> Str("DIRECTED_HISTORICAL_INCOMPLETE"),
        "message" -> Str("Historical incomplete turn. No decision authority transfers."),
        "eligibility" -> Str("ordinary reassessment"))

  private val boundaries = Map("DIRECTED_REVIEW_PURPOSE" -> "purpose", "DIRECTED_REVIEW_STALE" -> "review_ref",
    "DIRECTED_VALIDATION_ASSESSMENT_MISSING" -> "validation_assessment", "DIRECTED_FINDINGS_OPEN" -> "resolved_finding_ids",
    "DIRECTED_VETO_OPEN" -> "resolutions", "DIRECTED_RETRY_EVIDENCE" -> "retry_check", "DIRECTED_RESULT_INCOMPLETE" -> "terminal JSON")

  private def classify(t: Obj, blocker: Obj): Obj =
    val code = blocker.text("code")
    val kind = code match
      case "DIRECTED_REPORT_DEFECT" => "communication"
      case "DIRECTED_MODEL_UNAVAILABLE" => "provider_unavailable"
      case "DIRECTED_IMPLEMENT_HOLD" | "DIRECTED_ACCEPT_HOLD" => "veto"
      case "DIRECTED_TURN_INCOMPLETE" | "DIRECTED_SOURCE_INELIGIBLE" | "DIRECTED_INTERRUPTED" => "native_completion"
      case "DIRECTED_DECISION_SUPERSEDED" => "superseded"
      case "DIRECTED_NO_PROGRESS" => "evidence_gap"
      case _ if boundaries.contains(code) => "invalid_result"
      case _ => "safety"
    val recovery = t.field("recovery").asObject.getOrElse(Obj.empty)
    val retry = recovery.field("correction") != Null
    val attempt = recovery.field("clarification").asNumber.fold(0)(_.value.intValue)
    val reason = blocker.updated("classification" -> Str(kind), "boundary" -> Str(boundaries.getOrElse(code, kind)),
      "grammar" -> t.get("representation_version").getOrElse(Str("legacy-fenced")),
      "contract" -> t.field("result_schema_version"), "requires_checkpoint" -> Bool(false))
    val attributed = if kind != "veto" then reason else
      val result = t.obj("result")
      val objections = List("blockers", "missing_evidence").map(result.field).find(_.asArray.exists(_.nonEmpty))
      reason.add("reported_objections", objections.getOrElse(Arr(result.field("validation_assessment"))))
    def eligible(value: String) = attributed.add("eligibility", Str(value))
    kind match
      case "communication" | "provider_unavailable" if attempt > 0 => eligible(if attempt < 2 then "clarify" else "exhausted")
      case "communication" if !retry => eligible("clarify")
      case "provider_unavailable" =>
        val count = recovery.field("provider_attempt").asNumber.fold(1)(_.value.intValue + 1)
        eligible(if count <= 2 then "automatic" else "change model").add("attempt", Num(count))
      case "safety" =>
        val action = reason.field("next_action").asString.filterNot(_ == "reconcile the recorded evidence before resuming")
          .getOrElse("Keep the checkout exclusive. Compare the recorded Git and native evidence against the current checkout and resolve the discrepancy before new work.")
        eligible("reconcile").add("next_action", Str(action))
      case _ => eligible(if retry then "exhausted" else "ordinary reassessment")

  def summary(r: Obj): String =
    val seconds = StatusReport.tenth(r.number("seconds").doubleValue)
    s"${r.text("role").toUpperCase(java.util.Locale.ROOT)} ${r.text("purpose")} ended after ${seconds}s | ${r.text("boundary")} | ${r.text("message")}"

  def resumeAction(b: Batch, reason: Obj): Option[String] =
    val stopped = b.blocker.flatMap(_.field("release").asObject).exists(_.field("work") == Str("stopped"))
    Option.when(stopped && b.pending.isEmpty && reason.field("grammar") == Str("legacy-fenced") &&
      reason.field("classification") == Str("invalid_result")) {
      val path = b.details.field("config_path").asString.orElse(
        Option.when(b.authority.field("internal_config") != Bool(true) && b.authority.field("repeat_from") == Null)("PATH"))
      val command = List("forksync", "directed", "resume", "--run-id", b.id, "--checkout", b.config.text("checkout")) ++
        path.toList.flatMap(p => List("--config", p))
      val role = reason.text("role")
      val permission = if role == "implement" then "writable IMPLEMENT" else "independent ACCEPT with shell access"
      val eligibility = reason.text("eligibility")
      eligibility match
        case "exhausted" => "No further unchanged reassessment. Inspect the failed report and supply material evidence with --engineering-context PATH for engineering, or retire the batch without acceptance."
        case "clarify" => "Continue automatic report clarification with tools denied. Run " + command.map(quote).mkString(" ")
        case "reconcile" => reason.field("next_action").asString.getOrElse("Reconcile the original effect and checkout before any new work.")
        case _ =>
          val replace = eligibility == "change model"
          val lead = if replace then "Provider attempts exhausted. Substitute an available authorized model" else "For a new judgment"
          val args = if replace then command ++ List("--replace-model", role + "=PROVIDER/MODEL#VARIANT") else command
          s"$lead, authorize ordinary $permission. This consumes model turns and may lead to edits and validation. Run " + args.map(quote).mkString(" ")
    }

  def quote(word: String): String =
    if word.matches("[a-zA-Z0-9_@%+=:,./-]+") then word else "'" + word.replace("'", "'\"'\"'") + "'"
