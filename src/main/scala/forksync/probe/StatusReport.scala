package forksync.probe

import java.nio.file.{Files, Path}
import java.math.RoundingMode
import scala.util.Try
import zio.json.ast.Json
import Json.*
import JournalJson.*

final case class Disk(checkout: Disk.Space, journal: Disk.Space, observedAt: Double):
  val state = List("low", "unknown", "warning", "ok").find(s => s == checkout.state || s == journal.state).get
  def fields: Obj = Obj("state" -> Str(state), "observed_at" -> Num(observedAt),
    "locations" -> Obj("checkout" -> checkout.fields, "journal" -> journal.fields))

object Disk:
  val GiB = 1024L * 1024 * 1024
  final case class Space(total: Long, free: Long):
    val reserve = math.min(25 * GiB, total / 10)
    val warning = math.min(40 * GiB, total / 5)
    val state = if total <= 0 then "unknown" else if free < reserve then "low" else if free < warning then "warning" else "ok"
    def fields: Obj =
      def bytes(value: Long): Json = if total <= 0 then Null else Num(value)
      Obj("state" -> Str(state), "available_bytes" -> bytes(free), "total_bytes" -> bytes(total),
        "reserve_bytes" -> bytes(reserve), "warning_bytes" -> bytes(warning))
    def description: String =
      if total <= 0 then "unknown"
      else s"${StatusReport.tenth(free.toDouble / GiB)} GiB free (reserve ${StatusReport.tenth(reserve.toDouble / GiB)} GiB)"

  def observe(repo: Checkout): Disk =
    def space(path: Path) = Try {
      val store = Files.getFileStore(path)
      Space(store.getTotalSpace, store.getUsableSpace)
    }.getOrElse(Space(0, 0))
    Disk(space(repo.root), space(if Files.isDirectory(repo.journal) then repo.journal else repo.gitDir), System.currentTimeMillis / 1000.0)

object StatusReport:
  def tenth(value: Double): String =
    if !value.isFinite then throw InvalidEvidence("non-finite number")
    new java.math.BigDecimal(value).setScale(1, RoundingMode.HALF_EVEN).toPlainString

  val fresh: Obj = Obj("status" -> Str("hold"), "detail" -> Str("no directed batch"),
    "next_action" -> Str("run forksync directed run --target COMMIT or use directed init --config PATH"))

  def beforeBatch(report: Obj, lock: RepositoryLock): Obj = lock.warning match
    case None => report
    case Some(warning) =>
      report.updated("owner" -> lock.owner.getOrElse(Null), "next_action" -> Str(warning),
        "detail" -> Str(report.text("detail") + " | " + warning))

  def withDisk(report: Obj, disk: Disk): Obj =
    val summary = s"disk ${disk.state} | checkout: ${disk.checkout.description}; journal: ${disk.journal.description}"
    report.updated("disk" -> disk.fields, "detail" -> Str(report.text("detail") + " | " + summary))

  def forBatch(batch: Batch, tip: Option[String], lock: RepositoryLock, activity: Activity): Obj =
    val details = batch.details
    val config = batch.config
    val accepted = batch.accepted.getOrElse(config)
    val role = Option.when(Set("implement", "accept")(batch.operation))(Str(batch.operation))
    val rejections = Rejections.history(batch)
    val decisions = batch.turns.map { t =>
      t.select("turn_id", "purpose", "role", "decision").updated(
        "model" -> t.obj("manifest").required("binding"), "contract" -> t.field("result_schema_version"),
        "seconds" -> t.required("active_seconds"))
    }
    val open = details.obj("findings").values.count(_.asObject.getOrElse(throw InvalidEvidence("findings")).text("status") != "closed")
    val base = Obj(
      "batch_id" -> Str(batch.id), "operation" -> Str(batch.operation), "role" -> role.getOrElse(Null),
      "status" -> Str(batch.state.toString.toLowerCase(java.util.Locale.ROOT)), "activity" -> activity.fields,
      "owner" -> lock.owner.getOrElse(Null), "destination_tip" -> tip.map(Str(_)).getOrElse(Null),
      "destination_expected" -> details.field("destination_expected"), "work_branch" -> details.field("work_branch"),
      "checkpoint_count" -> Num(batch.checkpoints.size),
      "current_checkpoint" -> details.field("current_checkpoint"), "final_candidate" -> details.field("final_candidate"),
      "blocker" -> details.field("blocker"), "consumption" -> details.required("consumption"), "open_findings" -> Num(open),
      "last_validation" -> details.field("last_validation"), "rejections" -> Arr(rejections*), "decisions" -> Arr(decisions*),
      "review_turns" -> Num(batch.turns.count(_.text("role") == "accept")),
      "runtime_sha256" -> config.obj("runtime").obj("executable").required("sha256"),
      "stops" -> details.get("stops").getOrElse(Arr()), "continuation_requests" -> details.get("continuation_requests").getOrElse(Num(0)),
      "accepted_upstream" -> accepted.required("accepted_upstream"), "accepted_fork" -> accepted.required("accepted_fork"),
      "endpoint" -> config.required("endpoint"), "ultimate_target" -> config.required("ultimate_target"),
      "destination_branch" -> Str(batch.destination))
    val evidence = qualifications(batch).merge(pendingEvidence(batch))
    val progress = guidance(batch, activity, batch.nextStep(lock, rejections.lastOption))
    base.merge(evidence).merge(progress)

  private def qualifications(batch: Batch): Obj =
    val details = batch.details
    val baseline = batch.authority.filterKeys(_ == "f0_qualification")
    val series = batch.config.field("reference_series").asArray.filter(_.nonEmpty).map { ids =>
      Obj("reference_series" -> Arr(ids), "series_issue" -> details.field("series_issue"))
    }
    val inherited = details.filter((key, value) => key == "inherited_red_review" && value != Null)
    val validation = for
      receipt <- details.field("last_validation").asObject
      if receipt.field("recipe_sha256").asString.exists(_.nonEmpty)
    yield
      val authority = batch.authority.obj("documents").field("validation-authority.md").asObject
      val qualification = receipt.select("recipe_sha256", "exit_code", "execution_complete").updated(
        "commit" -> receipt.required("candidate_commit"), "tree" -> receipt.required("candidate_tree"),
        "writers_reconciled" -> receipt.get("writers_reconciled").getOrElse(Bool(false)),
        "archive_sha256" -> receipt.field("archive").asObject.map(_.field("sha256")).getOrElse(Null),
        "validation_authority_sha256" -> authority.map(_.field("sha256")).getOrElse(Null))
      Obj("validation_qualification" -> qualification)
    val implementation = for
      turn <- batch.turns.lastOption if batch.state == BatchState.Hold && batch.pending.isEmpty
      if batch.blocker.exists(_.text("code") == "DIRECTED_IMPLEMENT_HOLD") && turn.text("role") == "implement"
      result <- turn.field("result").asObject if result.field("status") == Str("hold")
      blockers <- result.field("blockers").asArray if blockers.nonEmpty
    yield Obj("implementation_hold" -> turn.select("turn_id", "report").add("reported_blockers", Arr(blockers)))
    List(series, validation, implementation).flatten.foldLeft(baseline.merge(inherited))(_.merge(_))

  private def pendingEvidence(batch: Batch): Obj =
    val publicKeys = Set("initial_source", "initial_report", "terminal_observation", "terminal_export",
      "conflicting_observation", "conflicting_export", "conflicting_messages", "continuation")
    val conflict = batch.details.field("conflicting_history").asObject.map(v => Obj("conflicting_history" -> v))
    val pending = batch.pending.map { p =>
      val summary = Obj("kind" -> Str(p.effect.kind), "effect_id" -> Str(p.id))
      p.effect match
        case Effect.Prompt(sent, intent) =>
          val recovery = intent.obj("invocation").field("recovery").asObject.filter(_.nonEmpty)
          val prompt = summary.add("sent", Bool(sent))
          recovery.fold(prompt)(v => prompt.add("recovery", v))
        case Effect.PreparingValidation =>
          summary.updated("phase" -> Str("preparing"), "launch_possible" -> Bool(false))
        case Effect.Validation(intent) =>
          summary.updated("phase" -> intent.get("phase").getOrElse(Str("legacy")), "launch_possible" -> Bool(true))
        case _ => summary
    }
    val evidence = batch.pending.map(_.effect) match
      case Some(Effect.Prompt(_, intent)) => Some(intent.filterKeys(publicKeys).merge(conflict.getOrElse(Obj.empty)))
      case _ => conflict
    val fields = Obj("pending_effect" -> pending.getOrElse(Null))
    val timed = batch.pending.fold(fields)(p => fields.add("pending_effect_started_at", Num(p.created)))
    evidence.fold(timed)(v => timed.add("pending_evidence", v))

  private def guidance(batch: Batch, activity: Activity, next: NextStep): Obj =
    val fields = Obj("next_action" -> Str(next.action))
    batch.retirementReason match
      case Some(reason) =>
        val outcome = if batch.state == BatchState.Retired then s"retired without acceptance ($reason)" else "retirement pending"
        fields.updated("retirement_reason" -> Str(reason), "detail" -> Str(s"$outcome. ${next.hint}"))
      case None =>
        val usage = batch.details.obj("consumption")
        val checkpoint = batch.checkpoint.getOrElse("none")
        val kind = batch.pending.fold("none")(_.effect.kind)
        val detail = s"${batch.operation} | ${activity.source}: ${event(activity)} | checkpoint $checkpoint | pending $kind | " +
          s"${usage.number("turns")} turns, ${usage.number("validation_runs")} validations, " +
          s"${tenth(usage.number("active_seconds").doubleValue)}s recorded | next ${next.hint}"
        fields.add("detail", Str(detail))

  private def event(activity: Activity): String =
    val fields = activity.observations
    val label = fields.field("unavailable_reason").asString.getOrElse(activity.event)
    val inventory = fields.field("session_inventory").asObject.fold("") { i =>
      val jobs = i.field("running_jobs").asNumber.fold("unknown")(_.value.toString)
      val size = i.field("shell_output_bytes").asNumber.fold("")(n => s" (${n.value} bytes)")
      s"; native jobs listed=$jobs; ${i.text("shell_observation")}$size"
    }
    label + inventory + fields.field("last_recipe_notice").asString.fold("")("; last recipe: " + _)
