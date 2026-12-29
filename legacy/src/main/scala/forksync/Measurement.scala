package forksync

import izumi.functional.bio.{BlockingIO2, F, IO2}
import java.nio.file.Path
import zio.json.ast.Json
import Json.*
import JournalJson.*

object Measurement:
  private enum State(val label: String):
    case Starting extends State("starting")
    case Live(pid: ProcessId) extends State("live")
    case Unresolved(name: String, reason: String) extends State(name)
    case Stopped extends State("stopped_incomplete")
    case Recorded(name: String) extends State(name)

  private val empty = StatusReport.fresh.updated("activity" -> Null, "last_validation" -> Null, "pending_effect" -> Null,
    "consumption" -> Obj("turns" -> Num(0), "validation_runs" -> Num(0), "active_seconds" -> Num(0.0)), "open_findings" -> Num(0))
  private val retained = empty.updated("detail" -> Str("confirmed local settings retained; no directed batch"),
    "next_action" -> Str("run forksync directed run --target <commit>"))

  def report[F[+_, +_]: IO2: BlockingIO2](local: LocalState, repo: Checkout, observations: Observations[F],
                                           lock: RepositoryLock, git: GitRepository[F]): F[Throwable, Obj] =
    val settings = Obj("settings_retained" -> Bool(local.settingsRetained), "evidence_records" -> Num(local.evidenceRecords))
    local.measurement match
      case None =>
        val report = if local.settingsRetained then retained.merge(settings) else empty
        F.syncThrowable(StatusReport.beforeBatch(report, lock))
      case Some(record) =>
        for
          state <- classify(record, lock, observations, repo, git)
          report <- F.syncThrowable(describe(record, lock, state).merge(settings))
        yield report

  private enum Writer:
    case Live(pid: ProcessId)
    case Gone
    case Unknown(reason: String)

  private def writer(process: Option[Obj], pid: Option[ProcessId], observations: Observations[?]): Writer =
    pid match
      case None => Writer.Unknown("measurement process identity is unavailable")
      case Some(id) =>
        val current = observations.process(id)
        if current.exists(identity => process.exists(identity.matches)) then Writer.Live(id)
        else if observations.groupAbsent(id) then Writer.Gone
        else if current.isEmpty then Writer.Unknown("process identity unavailable (RUNTIME_PROCESS_UNVERIFIED); process group may remain")
        else Writer.Unknown("recorded PID is reused or its identity differs while its process group remains")

  private def classify[F[+_, +_]: IO2: BlockingIO2](record: Obj, lock: RepositoryLock, observations: Observations[F],
                                                    repo: Checkout, git: GitRepository[F]): F[Throwable, State] =
    import State.*
    val process = record.field("process").asObject
    val pid = process.flatMap(p => ProcessId.decode(p.field("pid")))
    record.field("status").asString match
      case Some(name @ ("completed" | "not_started")) => F.pure(Recorded(name))
      case Some("pending") => lock match
        case RepositoryLock.Held(_) => F.pure(Starting)
        case _ => F.pure(Unresolved("lost", "measurement launch intent has no observed process or receipt"))
      case Some("running") => BlockingIO2[F].syncBlocking(writer(process, pid, observations)).map {
        case Writer.Live(id) => Live(id)
        case Writer.Gone => Unresolved("lost", "measurement process ended without a durable receipt or exit observation")
        case Writer.Unknown(reason) => Unresolved("unknown_writer", reason)
      }
      case Some("incomplete") =>
        val receipt = record.field("receipt").asObject.getOrElse(Obj.empty)
        for
          issues <- BlockingIO2[F].syncBlocking(releaseProblems(receipt, writer(process, pid, observations), pid, observations))
          problems <- workspaceProblems(receipt, repo, git, issues)
        yield
          val reasons = problems ++ lock.warning
          if reasons.isEmpty then Stopped else Unresolved("unknown_incomplete", reasons.mkString("; "))
      case other => F.pure(Unresolved("unknown_incomplete", "unrecognized measurement state " + other.fold("None")(v => s"'$v'")))

  private def releaseProblems(receipt: Obj, writer: Writer, pid: Option[ProcessId], observations: Observations[?]): List[String] =
    val processIssue = writer match
      case Writer.Live(id) => Some(s"recorded measurement process is still live (pid ${id.value})")
      case Writer.Gone => None
      case Writer.Unknown(reason) => Some(reason)
    val problems = scala.collection.mutable.ListBuffer.from(processIssue)
    if receipt.field("exit_observed") != Bool(true) || !receipt.field("exit_code").asNumber.exists(_.value.scale == 0) then
      problems += "measurement exit was not durably observed"
    if receipt.field("safe_release") != Bool(true) then
      problems += "exit, lane cleanup and workspace identity were not positively established"
    receipt.field("observed_lane_groups").asArray match
      case None => problems += "observed lane groups were not retained"
      case Some(groups) =>
        for group <- groups if !ProcessId.decode(group).exists(observations.groupAbsent) do
          problems += s"observed lane group ${render(group)} is still present or unknown"
    for group <- pid if !observations.groupAbsent(group) do problems += s"measurement process group ${group.value} is still present"
    problems.distinct.toList

  private def workspaceProblems[F[+_, +_]: IO2](receipt: Obj, repo: Checkout, git: GitRepository[F],
                                                issues: List[String]): F[Throwable, List[String]] =
    def unavailable(problems: List[String])(error: Diagnostic | java.io.IOException): F[java.io.IOException, List[String]] = error match
      case d: Diagnostic => F.pure(problems :+ s"workspace identity cannot be verified (${d.code})")
      case e: java.io.IOException => F.fail(e)
    git.cleanSnapshot(repo).redeem(unavailable(issues), { snapshot =>
      val clean = snapshot.exists(hash => receipt.field("workspace_after_sha256") == Str(hash))
      val problems = if clean then issues else issues :+ "checkout workspace differs from the stopped measurement snapshot"
      val matches = receipt.field("git_after").asObject match
        case Some(expected) => git.matchesRefs(repo, expected, released = problems.isEmpty)
        case None => F.pure(false)
      matches.map(ok => if ok then problems else problems :+ "repository refs or local configuration differ from the stopped measurement")
        .catchAll(unavailable(problems))
    })

  private def describe(record: Obj, lock: RepositoryLock, state: State): Obj =
    val log = record.field("progress_log").asString.orElse(record.field("streams").asString.map(p => Path.of(p, "progress.log").toString))
    val path = log.getOrElse("None")
    val logPath = log.map(Str(_)).getOrElse(Null)
    val summary = record.select("status", "effect_id", "commit", "tree", "recipe_sha256", "target").updated(
      "state" -> Str(state.label), "log_path" -> logPath, "recoverable" -> Bool(state == State.Stopped))
    val base = empty.updated("measurement" -> summary, "operation" -> Str("measurement"), "owner" -> lock.owner.getOrElse(Null))
    val activity = Obj("source" -> Str("native measurement"), "log_path" -> logPath)
    def poll = Num(System.currentTimeMillis / 1000.0)
    def blocked(code: String, message: String, action: String, observed: Obj) =
      val blocker = Obj("code" -> Str(code), "stage" -> Str("directed"), "message" -> Str(message), "next_action" -> Str(action))
      base.updated("activity" -> observed, "blocker" -> blocker, "detail" -> Str(message), "next_action" -> Str(action))
    state match
      case State.Recorded(name) =>
        val recorded = retained.updated("measurement" -> summary, "activity" -> activity.updated("source" -> Str("last recorded measurement"),
          "event" -> Str(name), "observed_at" -> record.field("finished_at")))
        StatusReport.beforeBatch(recorded, lock)
      case State.Starting | State.Live(_) =>
        val pid = state match
          case State.Live(id) => Num(id.value)
          case _ => Null
        val event = if state == State.Starting then "starting" else "running"
        val warning = lock.warning.fold("")(" | " + _)
        base.updated("status" -> Str("active"), "detail" -> Str(s"F0 measurement ${state.label} | log $path$warning"),
          "activity" -> activity.updated("event" -> Str(event), "pid" -> pid, "started_at" -> record.field("started_at"), "polled_at" -> poll),
          "next_action" -> Str("wait for the foreground measurement to finish, or press Ctrl+C once in the foreground run"))
      case State.Unresolved(name, reason) =>
        val action = if name == "unknown_incomplete" then
          s"keep the checkout exclusive and inspect retained logs at $path; no fresh attempt or replacement --f0-evidence is accepted until process, lane cleanup and workspace release are positively established"
        else s"keep the checkout exclusive; inspect directed status and retained logs at $path; the ambiguous launch is not replayed and no replacement evidence or fresh attempt is accepted"
        blocked("DIRECTED_MEASUREMENT_UNRESOLVED", s"an F0 measurement is unresolved: $reason", lock.warning.getOrElse(action),
          activity.updated("event" -> Str("unknown"), "unavailable_reason" -> Str(name), "polled_at" -> poll))
      case State.Stopped =>
        def option(key: String, flag: String) = record.field(key).asString.filter(_.nonEmpty).fold("")(s => s" $flag ${Rejections.quote(s)}")
        val command = "forksync directed run" + option("repository", "--checkout") + option("target", "--target") + " --recover-measurement"
        val action = s"inspect retained logs at $path; rerun $command to authorize a fresh attempt, or supply a verified exact --f0-evidence ZIP"
        blocked("DIRECTED_MEASUREMENT_INCOMPLETE", "an earlier stopped F0 measurement needs explicit operator recovery before migration",
          action, activity.updated("event" -> Str("stopped"), "observed_at" -> record.field("finished_at")))
          .add("measurement", summary.updated("exit_code" -> record.obj("receipt").required("exit_code"),
            "safe_release" -> Bool(true), "receipt_ref" -> record.field("receipt_ref")))
