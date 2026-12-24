package forksync

import java.math.BigDecimal
import zio.json.ast.Json.*
import JournalJson.*

object Rejections:
  private enum Kind(val label: String):
    case Communication extends Kind("communication")
    case ProviderUnavailable extends Kind("provider_unavailable")
    case Veto extends Kind("veto")
    case NativeCompletion extends Kind("native_completion")
    case Superseded extends Kind("superseded")
    case EvidenceGap extends Kind("evidence_gap")
    case InvalidResult extends Kind("invalid_result")
    case Safety extends Kind("safety")

  private enum Eligibility(val label: String):
    case Clarify extends Eligibility("clarify")
    case Exhausted extends Eligibility("exhausted")
    case Automatic extends Eligibility("automatic")
    case ChangeModel extends Eligibility("change model")
    case Reconcile extends Eligibility("reconcile")
    case Reassess extends Eligibility("ordinary reassessment")

  import Eligibility.*
  import Kind.*

  private final case class Recovery(clarification: BigDecimal, priorAttempts: BigDecimal, corrected: Boolean):
    // Journal counters can exceed Long. Add exactly only on the provider path.
    lazy val providerAttempt: BigDecimal = priorAttempts.add(BigDecimal.ONE)

    // A restricted prompt stays restricted even if the provider was unavailable.
    def eligibility(kind: Kind): Eligibility = kind match
      case Communication | ProviderUnavailable if clarification.signum != 0 =>
        if clarification.compareTo(BigDecimal.TWO) < 0 then Clarify else Exhausted
      case Communication if !corrected => Clarify
      case ProviderUnavailable => if providerAttempt.compareTo(BigDecimal.TWO) <= 0 then Automatic else ChangeModel
      case Safety => Reconcile
      case _ => if corrected then Exhausted else Reassess

  private def recovery(turn: Obj, kind: Kind): Recovery =
    val fields = turn.field("recovery") match
      case Null => Obj.empty // Python records None when there was no recovery.
      case obj: Obj => obj
      case _ => throw InvalidEvidence("recovery")
    def count(key: String): BigDecimal = fields.get(key) match
      case None => BigDecimal.ZERO
      case Some(Num(n)) if n.scale == 0 && n.signum >= 0 => n
      case _ => throw InvalidEvidence(key)
    // Only the counters used by this decision have to be readable.
    val clarification = if kind == Communication || kind == ProviderUnavailable then count("clarification") else BigDecimal.ZERO
    val attempts = if kind == ProviderUnavailable && clarification.signum == 0 then count("provider_attempt") else BigDecimal.ZERO
    Recovery(clarification, attempts, fields.field("correction") != Null)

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
      case Some(Blocker(code, Some(message), _, _)) if b.turns.last.eq(t) && known(code) =>
        classify(t, Obj("code" -> Str(code), "message" -> Str(message)))
      case _ => Obj("classification" -> Str("historical"), "code" -> Str("DIRECTED_HISTORICAL_INCOMPLETE"),
        "message" -> Str("Historical incomplete turn. No decision authority transfers."),
        "eligibility" -> Str(Reassess.label))

  private val boundaries = Map("DIRECTED_REVIEW_PURPOSE" -> "purpose", "DIRECTED_REVIEW_STALE" -> "review_ref",
    "DIRECTED_VALIDATION_ASSESSMENT_MISSING" -> "validation_assessment", "DIRECTED_FINDINGS_OPEN" -> "resolved_finding_ids",
    "DIRECTED_VETO_OPEN" -> "resolutions", "DIRECTED_RETRY_EVIDENCE" -> "retry_check", "DIRECTED_RESULT_INCOMPLETE" -> "terminal JSON")

  private def classify(t: Obj, blocker: Obj): Obj =
    val code = blocker.text("code")
    val kind = code match
      case "DIRECTED_REPORT_DEFECT" => Communication
      case "DIRECTED_MODEL_UNAVAILABLE" => ProviderUnavailable
      case "DIRECTED_IMPLEMENT_HOLD" | "DIRECTED_ACCEPT_HOLD" => Veto
      case "DIRECTED_TURN_INCOMPLETE" | "DIRECTED_SOURCE_INELIGIBLE" | "DIRECTED_INTERRUPTED" => NativeCompletion
      case "DIRECTED_DECISION_SUPERSEDED" => Superseded
      case "DIRECTED_NO_PROGRESS" => EvidenceGap
      case _ if boundaries.contains(code) => InvalidResult
      case _ => Safety
    val reason = blocker.updated("classification" -> Str(kind.label), "boundary" -> Str(boundaries.getOrElse(code, kind.label)),
      "grammar" -> t.get("representation_version").getOrElse(Str("legacy-fenced")),
      "contract" -> t.field("result_schema_version"), "requires_checkpoint" -> Bool(false))
    val attributed = if kind != Veto then reason else
      val result = t.obj("result")
      val objections = List("blockers", "missing_evidence").map(result.field).find(_.asArray.exists(_.nonEmpty))
      reason.add("reported_objections", objections.getOrElse(Arr(result.field("validation_assessment"))))
    val attempts = recovery(t, kind)
    val eligibility = attempts.eligibility(kind)
    val eligible = attributed.add("eligibility", Str(eligibility.label))
    eligibility match
      case Automatic | ChangeModel => eligible.add("attempt", Num(attempts.providerAttempt))
      case Reconcile =>
        val action = reason.field("next_action").asString.filterNot(_ == "reconcile the recorded evidence before resuming")
          .getOrElse("Keep the checkout exclusive. Compare the recorded Git and native evidence against the current checkout and resolve the discrepancy before new work.")
        eligible.add("next_action", Str(action))
      case _ => eligible

  // Older, unrelated history can lack the fields needed for a current diagnosis.
  final case class Guidance(summary: String, resume: Option[String])

  def guidance(b: Batch, reason: Obj): Option[Guidance] =
    b.blocker.filter(_.code == reason.text("code")).map { blocker =>
      val seconds = StatusReport.tenth(reason.number("seconds").doubleValue)
      val role = reason.text("role")
      val summary = s"${role.toUpperCase(java.util.Locale.ROOT)} ${reason.text("purpose")} ended after ${seconds}s" +
        s" | ${reason.text("boundary")} | ${reason.text("message")}"
      val resume = Option.when(blocker.stopped && b.pending.isEmpty && reason.field("grammar") == Str("legacy-fenced") &&
        reason.field("classification") == Str(InvalidResult.label)) {
        val label = reason.text("eligibility")
        Eligibility.values.find(_.label == label) match
          case Some(eligibility) => resumeAction(b, role, eligibility, reason.field("next_action").asString)
          case None => "Unknown recovery eligibility. Keep the checkout exclusive and inspect the recorded rejection before taking action."
      }
      Guidance(summary, resume)
    }

  private def resumeAction(b: Batch, role: String, eligibility: Eligibility, nextAction: Option[String]): String =
    val path = b.details.field("config_path").asString.orElse(
      Option.when(b.authority.field("internal_config") != Bool(true) && b.authority.field("repeat_from") == Null)("PATH"))
    val command = List("forksync", "directed", "resume", "--run-id", b.id, "--checkout", b.config.text("checkout")) ++
      path.toList.flatMap(p => List("--config", p))
    val permission = if role == "implement" then "writable IMPLEMENT" else "independent ACCEPT with shell access"
    eligibility match
      case Exhausted => "No further unchanged reassessment. Inspect the failed report and supply material evidence with --engineering-context PATH for engineering, or retire the batch without acceptance."
      case Clarify => "Continue automatic report clarification with tools denied. Run " + command.map(quote).mkString(" ")
      case Reconcile => nextAction.getOrElse("Reconcile the original effect and checkout before any new work.")
      case _ =>
        val replace = eligibility == ChangeModel
        val lead = if replace then "Provider attempts exhausted. Substitute an available authorized model" else "For a new judgment"
        val args = if replace then command ++ List("--replace-model", role + "=PROVIDER/MODEL#VARIANT") else command
        s"$lead, authorize ordinary $permission. This consumes model turns and may lead to edits and validation. Run " + args.map(quote).mkString(" ")

  def quote(word: String): String =
    if word.matches("[a-zA-Z0-9_@%+=:,./-]+") then word else "'" + word.replace("'", "'\"'\"'") + "'"
