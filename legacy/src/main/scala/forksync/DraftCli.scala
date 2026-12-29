package forksync

import distage.*
import java.nio.charset.StandardCharsets.UTF_8
import sun.misc.Signal
import zio.{IO, Task, UIO, ZIO}
import zio.json.ast.Json.*
import JournalJson.*

final class DraftTerminal:
  @volatile private var stopped = false
  private val interrupt = new Signal("INT")
  private val previous = Signal.handle(interrupt, _ => {
    if !stopped then
      stopped = true
      notice("Stop requested. Preserving pending work and checking release.")
  })
  def close(): Unit = { Signal.handle(interrupt, previous); () }

  private val interrupted = Diagnostic("DIRECTED_INTERRUPTED", "interrupted. Wait for any surviving writer before resuming")
  def reason(error: Diagnostic): Diagnostic =
    if stopped && !error.security && error != interrupted then
      error.copy(message = "Stop requested. " + error.message)
    else error
  def isStopped = stopped
  def checkStop(): Unit = if stopped then throw DraftIO.Rejected(interrupted)

  def notice(line: String): Unit =
    System.err.write((line + "\n").getBytes(UTF_8))
    System.err.flush()

  def progress(s: Preparation): Unit =
    checkStop()
    if s.step != DraftStep.Prepared then notice(s"${s.plan.id} | ${s.step.name} | Ctrl+C to stop")

  def choice(label: String, proposed: String = ""): String =
    val hint = if proposed.isEmpty then "required, Enter cancels" else s"Enter accepts [${CliOutput.terminal(proposed)}] or type a replacement"
    notice(s"Waiting for input — $label ($hint, Ctrl+C cancels)")
    val value = readLine(4096).getOrElse(DraftIO.reject("DIRECTED_SETTINGS_REQUIRED", "selection cancelled"))
    if value.isEmpty && proposed.isEmpty then DraftIO.reject("DIRECTED_SETTINGS_REQUIRED", "selection cancelled")
    if value.isEmpty then proposed else value

  def approve(p: DraftPlan): Unit =
    checkStop()
    val history = p.history match
      case History.Single => "single (one net commit)"
      case History.References(ids) => ids.mkString("\n    ", "\n    ", "")
    def quote(s: String) = CliOutput.terminal(render(Str(s)))
    val mode = if p.delivery.isDefined then "local delivery" else if p.runtime.isDefined then "one IMPLEMENT turn" else "local draft only"
    notice(s"""ForkSync $mode in ${quote(p.checkout)}
  Source ${quote(p.source)} ${if p.source == p.destination then "is the accepted destination at F0" else "stays at F0"}
  U0  ${p.base}
  F0  ${p.fork}
  E=T ${p.endpoint}
  History in order  $history
  Destination ${quote(p.destination)}  ${p.previous.getOrElse("absent")} -> ${p.fork}
  Work branch ${quote(p.work)}  absent -> provisional child of E
  Preserve F0 contents or absence at ${ImplementAuthority.governingPaths.mkString(", ")}.
${p.runtime.fold("Only local Git preparation is authorized. Stop at activated checkpoint 0.\nF0 is unmeasured. No implementation, validation, acceptance or publication.")(_.description(p))}
Waiting for input — Approve this exact plan? Type y to approve. Enter declines. Ctrl+C cancels. [y/N]""")
    if System.err.checkError() then DraftIO.reject("DIRECTED_APPROVAL_REQUIRED", "could not display the plan")
    if !readLine(64).exists(s => Set("y", "yes")(s.toLowerCase(java.util.Locale.ROOT))) then
      DraftIO.reject("DIRECTED_APPROVAL_REQUIRED", "plan declined. No update started")

  private def readLine(limit: Int): Option[String] =
    val answer = new java.io.ByteArrayOutputStream()
    var complete = false
    while !complete && answer.size < limit do
      checkStop()
      if System.in.available() > 0 || NativeProcess.inputReady() then
        System.in.read() match
          case -1 => return None
          case 3 => throw DraftIO.Rejected(interrupted)
          case 10 => complete = true
          case ch => answer.write(ch)
    checkStop()
    Option.when(complete)(answer.toString(UTF_8).trim)

private[forksync] object DraftCli:
  val usage = """Usage: forksync-scala run --target COMMIT [--upstream COMMIT] [--destination BRANCH]
                           [--draft-only | --implement | --deliver] [--series single|OID,...] [--checkout PATH] [--json]
       forksync-scala resume --run-id ID [--review-reproduced SCOPE] [--checkout PATH] [--json]
       forksync-scala status [--checkout PATH] [--json]

Interactive run proposes local delivery with one approval. With redirected
stdin, run defaults to draft only. Use --deliver to opt in explicitly.
Use a local commit ID or unique hex prefix (4+ digits). Choose --upstream
from the merge bases if needed. The default destination is forksync/maintenance.
History defaults to the linear fork series. Supply full reference IDs in order
or single for one net commit. Use --draft-only to stop after preparation or
--implement for one OpenCode turn. Delivery includes engineering, independent
review, full validation and conditional local advancement. Resume follows the saved
approval. Partial results exit 1. Accepted delivery exits 0. No push."""

  private val modes = RunMode.values.map(m => m.flag -> m).toMap
  private def parseArgs(command: String, flags: List[String]): Either[String, (DraftRequest, Option[String])] =
    val allowed = if command == "run" then Set("--target", "--upstream", "--destination", "--series", "--checkout")
                  else Set("--run-id", "--checkout", "--review-reproduced")
    def loop(rest: List[String], options: Map[String, String]): Either[String, Map[String, String]] = rest match
      case Nil => Right(options)
      case "--json" :: tail => loop(tail, options)
      case flag :: tail if command == "run" && modes.contains(flag) =>
        if options.keys.exists(modes.contains) then Left("select one run mode once")
        else loop(tail, options.updated(flag, "true"))
      case flag :: tail =>
        val key = flag.takeWhile(_ != '=')
        val inline = flag.contains('=')
        val value = if inline then Some(flag.drop(key.length + 1)) else tail.headOption.filterNot(_.startsWith("-"))
        if !allowed(key) || options.contains(key) then Left("unsupported or repeated option " + flag)
        else value.filter(_.nonEmpty) match
          case None => Left("expected a value for " + key)
          case Some(v) => loop(if inline then tail else tail.drop(1), options.updated(key, v))
    for
      opts <- loop(flags, Map.empty)
      request <- if command == "run" then opts.get("--target").toRight("--target is required").map { t =>
        // A piped yes to the original draft command has no spending authority.
        val mode = opts.keys.flatMap(modes.get).headOption.getOrElse(
          if NativeProcess.interactiveInput then RunMode.Deliver else RunMode.DraftOnly)
        DraftRequest.Run(t, opts.get("--upstream"), opts.getOrElse("--destination", "forksync/maintenance"), opts.get("--series"), mode, opts.contains("--destination"))
      }
      else opts.get("--run-id").toRight("--run-id is required").map(id => DraftRequest.Resume(id,opts.get("--review-reproduced")))
    yield (request, opts.get("--checkout"))

  def dispatch(command: String, flags: List[String]): UIO[CliOutput] =
    val json = flags.contains("--json")
    def failed(text: String, code: Int) =
      val state = if code == 6 then "fatal" else "failed"
      emit(command, json, Obj("status" -> Str(state), "detail" -> Str(text)), code)
    if flags.exists(f => f == "--help" || f == "-h") then ZIO.succeed(CliOutput.line(usage))
    else parseArgs(command, flags) match
      case Left(problem) => ZIO.succeed(failed(problem + ". See forksync-scala " + command + " --help", 2))
      case Right((request, checkout)) =>
        val fatal = failed("unexpected draft preparation failure. Inspect forksync-scala status", 6)
        ZIO.acquireReleaseWith(ZIO.succeed(new DraftTerminal))(t => ZIO.succeed(t.close())) { terminal =>
          ForkSync.run { (app: DraftController[IO]) =>
            app.prepare(request, checkout, terminal).fold(
              failure => failureOutput(command, json, failure),
              result => emit(command, json, report(result.state, result.checkout, RepositoryLock.Free(None)), if result.state.delivery.done then 0 else 1))
          }
        }.catchAll(_ => ZIO.succeed(fatal)).catchSomeDefect {
          case scala.util.control.NonFatal(_) => ZIO.succeed(fatal)
        }

  private def emit(command: String, json: Boolean, payload: Obj, code: Int): CliOutput =
    val next = payload.field("next_action").asString.toList
    val text = if json then render(payload.updated("command" -> Str(command), "exit_code" -> Num(code)))
      else s"ForkSync: ${payload.text("status")} — ${CliOutput.terminal(payload.text("detail"))}"
    CliOutput(code, Some(text), if json then Nil else next.map(s => "Next: " + CliOutput.terminal(s)))

  private def failureOutput(command: String, json: Boolean, failure: DraftFailure): CliOutput =
    val problem = failure.problem
    val state = failure.current
    val status = if state.exists(_.delivery.accepted) then "accepted" else if problem.security then "security_failure" else "hold"
    val base = state.fold(Obj.empty)(s => fields(s))
    val detail = problem.message + state.fold("")(s => previousStop(s,problem) + " | " + summary(s, None, verified = false))
    val action = problem.action.orElse(state.map(s => if s.delivery.awaiting then
      "preserve the returned candidate and inspect status before any further review" else next(s)))
    val blocker = Obj("code" -> Str(problem.code), "message" -> Str(problem.message))
    val payload = base.updated("status" -> Str(status), "detail" -> Str(detail), "blocker" -> blocker,
      "diagnostics" -> Arr(blocker), "next_action" -> action.map(Str(_)).getOrElse(Null))
    emit(command, json, payload, if problem.security then 5 else 3)

  private def next(s: Preparation): String =
    val checkout = " --checkout " + Rejections.quote(s.plan.checkout)
    if s.delivery.awaiting then
      "Inspect the comparisons and assessment in status --json. To authorize independent final review only, run forksync-scala resume --run-id " +
        s.plan.id + " --review-reproduced " + s.delivery.handoff.map(_.scope).getOrElse(throw InvalidEvidence("scope")) + checkout
    else if s.delivery.done then "inspect git log " + Rejections.quote(s.plan.endpoint + ".." + s.plan.destination)
    else if s.turn.exists(_.phase == Phase.Starting) && s.hold.exists(_.code == "DIRECTED_RUNTIME_UNRECONCILED") then
      "inspect the private launch record and lease. Without a verified generation, no new spawn is safe"
    else if s.turn.exists(t => t.stopping && !t.released) then
      "reconcile the stop with forksync-scala resume --run-id " + s.plan.id + checkout
    else if s.writersReleased && s.hold.exists(_.code == "DIRECTED_UNKNOWN_WORK") then
      "preserve the uncheckpointed files and index. Inspect git status and git diff. This work cannot be adopted automatically"
    else if s.turn.exists(t => t.complete && t.failure.isDefined) then
      "preserve this checkpoint and diagnostics. Resume cannot replay a completed turn. A fresh attempt needs a new approval in a separate clone"
    else if s.delivery.procedureRejection.isDefined || s.hold.exists(d => Set("DIRECTED_PROGRESS_UNVERIFIED","DIRECTED_VETO_OPEN","DIRECTED_HISTORY_CONFLICT",
        "DIRECTED_GENERATION_REQUIRED","DIRECTED_AUTHORITY_CHANGED","DIRECTED_DELIVERY_UNVERIFIED",
        "DIRECTED_BUDGET","DIRECTED_VALIDATION_INCOMPLETE","DIRECTED_VALIDATION_UNRECONCILED")(d.code)) &&
        s.writersReleased && s.delivery.promotion.isEmpty then
      "preserve this checkpoint and inspect the blocker. Further work needs a new plan"
    else if s.delivery.pendingRun.exists(_.revision.isEmpty) then "preserve the procedure workspace and reconcile its writers. No relaunch."
    else if s.delivery.pendingComparison.nonEmpty then
      "preserve the upstream checkout and inspect private comparison streams. Missing exit or unresolved cleanup forbids replay"
    else if s.delivery.pendingValidation.exists(_.phase == ValidationPhase.launch_possible) then
      "inspect private validation streams and outstanding writers. An unknown exit cannot be retried"
    else if s.step == DraftStep.Prepared && (s.plan.runtime.isEmpty || s.turn.exists(t => t.complete && (t.failure.isDefined || s.plan.delivery.isEmpty))) then "forksync-scala status --json" + checkout
    else "forksync-scala resume --run-id " + s.plan.id + checkout

  private def summary(s: Preparation, tip: Option[String], verified: Boolean, live: Option[List[FileDelta]] = None): String =
    val p = s.plan
    if p.delivery.nonEmpty then
      val op = if verified && s.delivery.awaiting then
        "review required | checkout returned | " + s.delivery.candidate.map(_.retained(p)).getOrElse("missing ref") +
          " | upstream comparisons " + s.delivery.applicable.map(_.check.lane).mkString(", ")
        else if s.delivery.done then "accepted locally, checkout returned"
        else if s.delivery.accepted then "accepted locally, checkout return pending"
        else s.turn.fold(s.operation)(t => t.purpose.label + " " + t.phase.code)
      val current = s.delivery.candidate.filter(c => s.anchor == c.tip).map(c => "candidate " + c.tip.commit.take(12))
        .orElse(s.checkpoint.map(r => "checkpoint " + r.text("commit").take(12))).getOrElse("draft pending")
      val release = if s.writersReleased then "writers released" else "release unverified"
      val remaining = s.turn.flatMap(_.stopReason).orElse(s.turn.filter(_.unresolved).flatMap(_.lastBusy)
        .flatMap(_.field("reason").asString)).fold("")(" | " + _)
      val cost = if s.delivery.accepted || s.delivery.awaiting then ""
        else if s.turn.exists(_.sent) then " | possibly billed, no resend"
        else if s.delivery.incomplete || s.delivery.procedureRejection.isDefined ||
            s.historicalHold.isDefined || s.remainingMs <= 0 ||
            s.writersReleased && s.hold.exists(_.code == "DIRECTED_BUDGET") then " | no continuation authorized"
        else " | continuation may incur cost"
      val now = System.currentTimeMillis()
      val wall = s.time.filterNot(_.clockLost.contains(true)).flatMap(c => c.startedMs.map(start => c.pausedMs.getOrElse(now) - start))
        .filter(_ >= 0).fold("")(ms => s" | ${ms/1000}s wall")
      val timing = wall + s.turn.filter(_.sent).map(t => " | " + Timing.line(s,t,now)).getOrElse("") +
        s.delivery.pendingValidation.flatMap(v => v.startedMs.map { start =>
          val lane = v.output.flatMap(name => ValidationRun.lastEvent(ValidationRun.base(p).resolve(name).resolve("stderr")))
          s" | validation ${(now-start).max(0L)/1000}s" + lane.fold("")(" | " + _)
        }).getOrElse("")
      return s"$op | ${p.id} | $current | ${p.destination} ${tip.orElse(s.delivery.acceptedPair(p).map(_.text("accepted_fork"))).fold("unverified")(_.take(12))} | $release | ${s.time.fold(0L)(_.measure(false).spentMs/1000)}s active | ${s.reservations} turns, ${s.charges} full runs$cost$remaining$timing".trim
    val state = if s.step != DraftStep.Prepared then "preparation pending at " + s.step.name
      else if verified then "activated draft" else "last recorded activation"
    val checkpoint = s.draft.fold("") { d =>
      val name = if s.checkpoint.isDefined then "checkpoint 0" else "provisional"
      val merge = if d.conflicts.isEmpty then "clean draft" else s"conflicted draft (${d.conflicts.size} paths)"
      s" | $name ${d.commit.take(12)} | $merge"
    }
    val destination = if tip.contains(p.fork) then "at F0 " + p.fork.take(12)
      else tip.fold(if verified then "absent" else "unverified")(id => "at " + id.take(12) + " (expected F0)")
    val summary = s"$state | ${p.id} | work ${p.work}$checkpoint | ${p.destination} $destination"
    s.turn match
      case None => summary + " | implementation has not started"
      case Some(t) =>
        val phase = t.result.fold(t.phase.code)(r => r.outcome + " / " + r.report)
        val release = if s.writersReleased then "writer released" else "writer release unverified"
        val cost = if t.sent then "possibly billed, no resend"
          else if t.clock.exists(_.remaining(p.engineering.admissionSeconds) <= 0) then "unsent, allowance expired"
          else "unsent, resume may incur cost"
        val saved = if t.complete then
          t.revision.fold("no edits")(r => s"checkpoint 1 ${r.commit.take(12)}")
          else live.orElse(t.delta).orElse(t.stopped).fold("edits unverified") { edits =>
            val names = edits.take(3).map(e => CliOutput.terminal(e.path.take(120)))
            val count = if edits.size == 1 then "1 uncheckpointed path" else s"${edits.size} uncheckpointed paths"
            count + (if names.isEmpty then "" else names.mkString(" (", ", ", ")"))
          }
        val remaining = t.result.toList.flatMap(_.obligations).size
        val obligations = if remaining == 0 then "" else s" | $remaining outstanding items"
        val activity = t.lastBusy.flatMap(_.field("reason").asString).fold("")(r => s" | last activity $r")
        s"$summary | IMPLEMENT $phase | $saved | $release | $cost$activity$obligations | validation and acceptance outstanding"

  // A failed verification describes the present observation. It must not
  // replace the reason a released, completed turn originally stopped.
  private def previousStop(s: Preparation,problem: Diagnostic): String =
    s.hold.filter(_.code != problem.code).fold("")(h => s" | recorded stop ${h.code} — ${h.message}")

  private def fields(s: Preparation): Obj =
    val p = s.plan
    val draft = s.draft.map(d => d.fields.updated("evidence" -> d.merge.fields,
      "evidence_sha256" -> Str(d.digest)))
    p.config.remove("runtime").remove("delivery").updated("writer" -> Str(DraftPlan.writer), "authorization" -> Str(p.authorization),
      "batch_id" -> Str(p.id), "run_id" -> Str(p.id), "batch_status" -> Str(s.status), "operation" -> Str(s.operation),
      "initial_branch" -> Str(p.source), "initial_destination" -> p.previous.map(Str(_)).getOrElse(Null),
      "history_mode" -> Str(if p.history == History.Single then "single" else "references"),
      "destination_expected" -> Str(p.fork), "f0_qualification" -> p.qualification,
      "inputs" -> Arr(p.inputs.map(_.fields)*), "authority_sha256" -> Str(p.hash),
      "draft" -> draft.getOrElse(Null), "current_checkpoint" -> s.checkpoint.getOrElse(Null),
      "checkpoint_count" -> Num(s.checkpoints.size), "checkpoints" -> Arr(s.checkpoints*), "consumption" -> s.consumption,
      "last_validation" -> s.delivery.validations.lastOption.flatMap(_.summary).getOrElse(Null),
      "final_candidate" -> s.delivery.candidate.map(_.fields).getOrElse(Null), "blocker" -> Null,
      "recorded_stop" -> s.blocker.getOrElse(Null),
      "pending_effect" -> s.pending.map(op => Obj("effect_id" -> Str(s.effectId(op)), "kind" -> Str(op.name)))
        .orElse(s.effects.find(_.observed.isEmpty).map(e => Obj("effect_id" -> Str(e.id), "kind" -> Str(e.kind)))).getOrElse(Null))
      .merge(s.turn.fold(Obj.empty) { t =>
        val stage = t.phase.code
        Obj("stage" -> Str(stage), "writer_released" -> Bool(s.writersReleased), "possibly_billed" -> Bool(t.sent),
          "diagnostic_directory" -> Str(java.nio.file.Path.of(p.checkout,".git","forksync-directed",p.id).toString),
          "implementation" -> t.fields.select("message","session","admission","peers","lastBusy","clock","delta","stopped","stopReason","cancellations","revision")
            .add("result",t.result.map { r =>
              val result = t.fields.obj("result").select("report","outcome","messagesHash")
              if r.authenticationFailed then result.add("error_type",Str("provider.auth")) else result
            }.getOrElse(Null))
            .updated("request_sha256" -> Str(t.requestHash), "acknowledged" -> Bool(t.acknowledgement.isDefined),
              "sent" -> Bool(t.sent), "phase" -> Str(stage), "model" -> p.engineering.binding))
      })

      .merge(p.delivery.flatMap(_.procedure).fold(Obj.empty)(_ =>
        Obj("procedure_results" -> Arr(s.delivery.runs.map(_.summary)*))))
      .merge(p.delivery.fold(Obj.empty) { _ =>
        val now = System.currentTimeMillis()
        Obj("timing" -> Timing.status(s,now),
          "remaining_model_reservations" -> s.remainingTurns.map(Num(_)).getOrElse(Null),
          "remaining_validation_runs" -> s.remainingRuns.map(Num(_)).getOrElse(Null),
          "consumption" -> s.consumption.add("active_seconds",Num(s.time.fold(0L)(_.measure(false,now).spentMs/1000L))),
          "accepted" -> s.delivery.acceptedPair(p).getOrElse(Null),"writer_released" -> Bool(s.writersReleased),
          "possibly_billed" -> Bool(s.allTurns.exists(_.sent)), "checkout_returned" -> Bool(s.delivery.done || s.delivery.awaiting),
          "candidate_ref" -> s.delivery.candidate.map(c => Str(c.retained(p))).getOrElse(Null),
          "upstream_comparisons" -> Arr(s.delivery.probes.map(_.summary)*),
          "review_scope" -> s.delivery.handoff.map(r => Str(r.scope)).getOrElse(Null),
          "assessment" -> s.delivery.lastReview.flatMap(_.result.flatMap(_.decision)).map(_.field("validation_assessment")).getOrElse(Null),
          "diagnostic_directory" -> Str(ValidationRun.base(p).toString),
          "validation_exit" -> s.delivery.validations.lastOption.flatMap(_.observation).map(o => Num(o.exit)).getOrElse(Null),
          "validation_streams" -> s.delivery.validations.lastOption.flatMap(_.output).map(name => Str(ValidationRun.base(p).resolve(name).toString)).getOrElse(Null),
          "validation_activity" -> s.delivery.pendingValidation.filter(_.phase == ValidationPhase.launch_possible)
            .flatMap(_.output).flatMap(name => ValidationRun.lastEvent(ValidationRun.base(p).resolve(name).resolve("stderr")))
            .map(Str(_)).getOrElse(Null),
          "validation_phase" -> s.delivery.validations.lastOption.map(v => Str(v.phase.code)).getOrElse(Null),
          "turns" -> Arr(s.allTurns.map(t => Obj("role" -> Str(t.purpose.role),"purpose" -> Str(t.purpose.label),
            "timing" -> Timing.turn(s,t,now),"message" -> Str(t.message),"session" -> Str(t.session),"sent" -> Bool(t.sent),
            "result" -> t.result.map(r => Str(r.report)).getOrElse(Null)))*))
      })

  def report(s: Preparation, observation: DraftObservation, lock: RepositoryLock): Obj =
    val interrupted = !s.delivery.done && !s.delivery.awaiting && (s.hold.isDefined || lock.warning.isEmpty && (s.pending.isDefined ||
      s.plan.runtime.isDefined && (!s.turn.exists(_.complete) || s.plan.delivery.nonEmpty)))
    val auth = s.turn.exists(_.result.exists(_.authenticationFailed))
    val note = s.hold.fold(if auth then TurnIssue.ProviderAuth.message else "interrupted")(d => "last stop — " + d.message)
    val detail = (if interrupted then note + " | " else "") + summary(s, observation.destination, verified = true, live = observation.uncheckpointed)
    fields(s).updated("destination_tip" -> observation.destination.map(Str(_)).getOrElse(Null), "owner" -> lock.owner.getOrElse(Null),
      "uncheckpointed_paths" -> observation.uncheckpointed.map(files => Arr(files.map(e => Str(e.path))*)).getOrElse(Null),
      "checkout_branch" -> Str(observation.branch), "checkout_head" -> Str(observation.head),
      "work_tip" -> observation.work.map(Str(_)).getOrElse(Null),
      "detail" -> Str(detail), "status" -> Str(if s.delivery.awaiting then "review_required" else if s.delivery.accepted then "accepted" else if interrupted then "hold" else "partial"),
      "blocker" -> (if interrupted then s.blocker.getOrElse(Obj("code" -> Str("DIRECTED_INTERRUPTED"))) else Null),
      "next_action" -> Str(lock.warning.getOrElse(next(s))))

  def changed(s: Preparation, tip: Option[String], lock: RepositoryLock, problem: Diagnostic): Obj =
    val detail = problem.message + previousStop(s,problem) + " | " + summary(s, tip, verified = false)
    fields(s).updated("checkout_returned" -> Bool(false),"review_scope" -> Null,"destination_tip" -> tip.map(Str(_)).getOrElse(Null), "owner" -> lock.owner.getOrElse(Null),
      "detail" -> Str(detail), "status" -> Str(if s.delivery.accepted then "accepted" else "hold"),
      "blocker" -> Obj("code" -> Str(problem.code), "message" -> Str(problem.message)),
      "next_action" -> Str(lock.warning.orElse(problem.action).getOrElse("preserve the current work and inspect the checkout before continuing")))
