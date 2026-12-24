package forksync.probe

import java.nio.file.Path
import zio.json.ast.Json
import Json.*
import JournalJson.*

object Measurement:
  private enum State(val label: String):
    case Starting extends State("starting")
    case Live(pid: Int) extends State("live")
    case Unresolved(name: String, reason: String) extends State(name)
    case Stopped extends State("stopped_incomplete")
    case Recorded(name: String) extends State(name)

  private val empty = StatusReport.fresh.updated("activity" -> Null, "last_validation" -> Null, "pending_effect" -> Null,
    "consumption" -> Obj("turns" -> Num(0), "validation_runs" -> Num(0), "active_seconds" -> Num(0.0)), "open_findings" -> Num(0))
  private val retained = empty.updated("detail" -> Str("confirmed local settings retained; no directed batch"),
    "next_action" -> Str("run forksync directed run --target <commit>"))

  def report(local: LocalState, repo: Checkout, observations: Observations): Obj =
    val settings = Obj("settings_retained" -> Bool(local.settingsRetained), "evidence_records" -> Num(local.evidenceRecords))
    local.measurement match
      case None if local.settingsRetained => retained.merge(settings)
      case None => empty
      case Some(record) =>
        val owner = observations.owner(repo.gitDir)
        val state = classify(record, owner.isDefined, observations, repo)
        describe(record, owner, state).merge(settings)

  private def classify(record: Obj, locked: Boolean, observations: Observations, repo: Checkout): State =
    import State.*
    record.field("status").asString match
      case Some("completed" | "not_started") => Recorded(record.text("status"))
      case Some("pending") if locked => Starting
      case Some("pending") => Unresolved("lost", "measurement launch intent has no observed process or receipt")
      case Some("running" | "incomplete") =>
        val process = record.field("process").asObject
        val pid = process.flatMap(_.field("pid").asNumber).map(_.value.intValueExact)
        val current = pid.flatMap(observations.process)
        val live = current.exists(identity => process.exists(identity.matches))
        val gone = !live && pid.exists(observations.groupAbsent)
        val issue =
          if live then s"recorded measurement process is still live (pid ${pid.get})"
          else if pid.isEmpty then "measurement process identity is unavailable"
          else if gone then "measurement process ended without a durable receipt or exit observation"
          else if current.isEmpty then "process identity unavailable (RUNTIME_PROCESS_UNVERIFIED); process group may remain"
          else "recorded PID is reused or its identity differs while its process group remains"
        if record.text("status") == "incomplete" then
          val reasons = releaseProblems(record, repo, observations, Option.unless(gone)(issue), pid)
          if reasons.isEmpty then Stopped else Unresolved("unknown_incomplete", reasons.mkString("; "))
        else if live then Live(pid.get)
        else Unresolved(if gone then "lost" else "unknown_writer", issue)
      case other => Unresolved("unknown_incomplete", "unrecognized measurement state " + other.fold("None")(v => s"'$v'"))

  private def releaseProblems(record: Obj, repo: Checkout, observations: Observations, processIssue: Option[String],
                              pid: Option[Int]): List[String] =
    val receipt = record.field("receipt").asObject.getOrElse(Obj.empty)
    val problems = scala.collection.mutable.ListBuffer.from(processIssue)
    if receipt.field("exit_observed") != Bool(true) || !receipt.field("exit_code").asNumber.exists(_.value.scale == 0) then
      problems += "measurement exit was not durably observed"
    if receipt.field("safe_release") != Bool(true) then
      problems += "exit, lane cleanup and workspace identity were not positively established"
    receipt.field("observed_lane_groups").asArray match
      case None => problems += "observed lane groups were not retained"
      case Some(groups) =>
        for group <- groups if !group.asNumber.exists(n => observations.groupAbsent(n.value.intValueExact)) do
          problems += s"observed lane group $group is still present or unknown"
    for group <- pid if !observations.groupAbsent(group) do problems += s"measurement process group $group is still present"
    try
      if !repo.cleanSnapshot.exists(hash => receipt.field("workspace_after_sha256") == Str(hash)) then
        problems += "checkout workspace differs from the stopped measurement snapshot"
      if !receipt.field("git_after").asObject.exists(repo.matchesRefs(_, released = problems.isEmpty)) then
        problems += "repository refs or local configuration differ from the stopped measurement"
    catch case d: Diagnostic => problems += s"workspace identity cannot be verified (${d.code})"
    problems.distinct.toList

  private def describe(record: Obj, owner: Option[Obj], state: State): Obj =
    val log = record.field("progress_log").asString.orElse(record.field("streams").asString.map(p => Path.of(p, "progress.log").toString))
    val path = log.getOrElse("None")
    val logPath = log.map(Str(_)).getOrElse(Null)
    val summary = record.select("status", "effect_id", "commit", "tree", "recipe_sha256", "target").updated(
      "state" -> Str(state.label), "log_path" -> logPath, "recoverable" -> Bool(state == State.Stopped))
    val base = empty.updated("measurement" -> summary, "operation" -> Str("measurement"), "owner" -> owner.getOrElse(Null))
    val activity = Obj("source" -> Str("native measurement"), "log_path" -> logPath)
    def poll = Num(System.currentTimeMillis / 1000.0)
    def blocked(code: String, message: String, action: String, observed: Obj) =
      val blocker = Obj("code" -> Str(code), "stage" -> Str("directed"), "message" -> Str(message), "next_action" -> Str(action))
      base.updated("activity" -> observed, "blocker" -> blocker, "detail" -> Str(message), "next_action" -> Str(action))
    state match
      case State.Recorded(name) =>
        retained.updated("measurement" -> summary, "activity" -> activity.updated("source" -> Str("last recorded measurement"),
          "event" -> Str(name), "observed_at" -> record.field("finished_at")))
      case State.Starting | State.Live(_) =>
        val pid = state match
          case State.Live(id) => Num(id)
          case _ => Null
        val event = if state == State.Starting then "starting" else "running"
        base.updated("status" -> Str("active"), "detail" -> Str(s"F0 measurement ${state.label} | log $path"),
          "activity" -> activity.updated("event" -> Str(event), "pid" -> pid, "started_at" -> record.field("started_at"), "polled_at" -> poll),
          "next_action" -> Str("wait for the foreground measurement to finish, or press Ctrl+C once in the foreground run"))
      case State.Unresolved(name, reason) =>
        val action = if name == "unknown_incomplete" then
          s"keep the checkout exclusive and inspect retained logs at $path; no fresh attempt or replacement --f0-evidence is accepted until process, lane cleanup and workspace release are positively established"
        else s"keep the checkout exclusive; inspect directed status and retained logs at $path; the ambiguous launch is not replayed and no replacement evidence or fresh attempt is accepted"
        blocked("DIRECTED_MEASUREMENT_UNRESOLVED", s"an F0 measurement is unresolved: $reason", action,
          activity.updated("event" -> Str("unknown"), "unavailable_reason" -> Str(name), "polled_at" -> poll))
      case State.Stopped =>
        def option(key: String, flag: String) = record.field(key).asString.filter(_.nonEmpty).fold("")(s => s" $flag ${Rejections.quote(s)}")
        val command = "forksync directed run" + option("repository", "--checkout") + option("target", "--target") + " --recover-measurement"
        val action = s"inspect retained logs at $path; rerun $command to authorize a fresh attempt, or supply a verified exact --f0-evidence ZIP"
        blocked("DIRECTED_MEASUREMENT_INCOMPLETE", "an earlier stopped F0 measurement needs explicit operator recovery before migration",
          action, activity.updated("event" -> Str("stopped"), "observed_at" -> record.field("finished_at")))
          .add("measurement", summary.updated("exit_code" -> record.obj("receipt").required("exit_code"),
            "safe_release" -> Bool(true), "receipt_ref" -> record.field("receipt_ref")))
