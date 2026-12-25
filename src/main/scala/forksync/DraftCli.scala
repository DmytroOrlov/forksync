package forksync

import distage.Injector
import java.nio.charset.StandardCharsets.UTF_8
import sun.misc.Signal
import zio.{IO, Task, UIO, ZIO}
import zio.json.ast.Json.*
import JournalJson.*

final class DraftTerminal:
  @volatile private var stopped = false
  private val interrupt = new Signal("INT")
  private val previous = Signal.handle(interrupt, _ => stopped = true)
  def close(): Unit = { Signal.handle(interrupt, previous); () }

  private val interrupted = Diagnostic("DIRECTED_INTERRUPTED", "preparation interrupted")
  def reason(error: Diagnostic): Diagnostic = if stopped && !error.security then interrupted else error
  def checkStop(): Unit = if stopped then throw DraftIO.Rejected(interrupted)

  private def notice(line: String): Unit =
    System.err.write((line + "\n").getBytes(UTF_8))
    System.err.flush()

  def progress(s: Preparation): Unit =
    checkStop()
    if s.step != DraftStep.Prepared then notice(s"${s.plan.id} | ${s.step.name} | Ctrl+C to stop")

  def approve(p: DraftPlan): Unit =
    checkStop()
    val history = p.history match
      case History.Single => "single (one net commit)"
      case History.References(ids) => ids.mkString("\n    ", "\n    ", "")
    def quote(s: String) = CliOutput.terminal(render(Str(s)))
    notice(s"""ForkSync local draft in ${quote(p.checkout)}
  Source ${quote(p.source)} stays at F0
  U0  ${p.base}
  F0  ${p.fork}
  E=T ${p.endpoint}
  History in order  $history
  Destination ${quote(p.destination)}  ${p.previous.getOrElse("absent")} -> ${p.fork}
  Work branch ${quote(p.work)}  absent -> provisional child of E
Only local Git preparation is authorized. Stop at activated checkpoint 0.
F0 is unmeasured. No implementation, validation, acceptance or publication.
Approve this exact plan? [y/N]""")
    if System.err.checkError() then DraftIO.reject("DIRECTED_APPROVAL_REQUIRED", "could not display the plan")
    val answer = new StringBuilder
    var complete = false
    while !complete && answer.length < 64 do
      checkStop()
      if System.in.available() > 0 || NativeProcess.inputReady() then
        System.in.read() match
          case -1 => complete = true; answer.clear()
          case 3 => throw DraftIO.Rejected(interrupted)
          case 10 => complete = true
          case ch => answer += ch.toChar
    checkStop()
    if !complete || !Set("y", "yes")(answer.toString.trim.toLowerCase(java.util.Locale.ROOT)) then
      DraftIO.reject("DIRECTED_APPROVAL_REQUIRED", "plan declined. No update started")

private[forksync] object DraftCli:
  val usage = """Usage: forksync-scala run --target COMMIT [--upstream COMMIT] [--destination BRANCH]
                           [--series single|OID,...] [--checkout PATH] [--json]
       forksync-scala resume --run-id ID [--checkout PATH] [--json]
       forksync-scala status [--checkout PATH] [--json]

Run prepares a local draft in the current checkout after confirmation.
Use a local commit ID or unique hex prefix (4+ digits). Choose --upstream
from the merge bases if needed. The default destination is forksync/maintenance.
History defaults to the linear fork series. Supply full reference IDs in order
or single for one net commit. Resume only finishes the named preparation.
Prepared drafts exit 1. No model, validation, acceptance or publication."""

  private def parseArgs(command: String, flags: List[String]): Either[String, (DraftRequest, Option[String])] =
    val allowed = if command == "run" then Set("--target", "--upstream", "--destination", "--series", "--checkout")
                  else Set("--run-id", "--checkout")
    def loop(rest: List[String], options: Map[String, String]): Either[String, Map[String, String]] = rest match
      case Nil => Right(options)
      case "--json" :: tail => loop(tail, options)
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
      request <- if command == "run" then opts.get("--target").toRight("--target is required").map(t =>
        DraftRequest.Run(t, opts.get("--upstream"), opts.getOrElse("--destination", "forksync/maintenance"), opts.get("--series")))
      else opts.get("--run-id").toRight("--run-id is required").map(DraftRequest.Resume(_))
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
          Injector[Task]().produceRun(ForkSync.module[IO]) { (app: DraftController[IO]) =>
            app.prepare(request, checkout, terminal).fold(
              failure => failureOutput(command, json, failure),
              result => emit(command, json, report(result.state, result.checkout, RepositoryLock.Free(None)), 1))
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
    val status = if problem.security then "security_failure" else "hold"
    val base = state.fold(Obj.empty)(s => fields(s))
    val detail = problem.message + state.fold("")(s => " | " + summary(s, None, verified = false))
    val action = state.map(next).orElse(problem.action)
    val blocker = Obj("code" -> Str(problem.code), "message" -> Str(problem.message))
    val payload = base.updated("status" -> Str(status), "detail" -> Str(detail), "blocker" -> blocker,
      "diagnostics" -> Arr(blocker), "next_action" -> action.map(Str(_)).getOrElse(Null))
    emit(command, json, payload, if problem.security then 5 else 3)

  private def next(s: Preparation): String =
    val checkout = " --checkout " + Rejections.quote(s.plan.checkout)
    if s.step == DraftStep.Prepared then "forksync-scala status --json" + checkout
    else "forksync-scala resume --run-id " + s.plan.id + checkout

  private def summary(s: Preparation, tip: Option[String], verified: Boolean): String =
    val p = s.plan
    val state = if s.step != DraftStep.Prepared then "preparation pending at " + s.step.name
      else if verified then "activated draft" else "last recorded activation"
    val checkpoint = s.draft.fold("") { d =>
      val name = if s.checkpoint.isDefined then "checkpoint 0" else "provisional"
      val merge = if d.merge.clean then "clean draft" else s"conflicted draft (${d.merge.paths.size} paths)"
      s" | $name ${d.commit.take(12)} | $merge"
    }
    val destination = if tip.contains(p.fork) then "at F0 " + p.fork.take(12)
      else tip.fold(if verified then "absent" else "unverified")(id => "at " + id.take(12) + " (expected F0)")
    s"$state | ${p.id} | work ${p.work}$checkpoint | ${p.destination} $destination | implementation has not started"

  private def fields(s: Preparation): Obj =
    val p = s.plan
    val draft = s.draft.map(d => Obj("commit" -> Str(d.commit), "tree" -> Str(d.merge.tree), "clean" -> Bool(d.merge.clean),
      "conflicted_paths" -> Arr(d.merge.paths.map(MergeEvidence.display)*), "evidence" -> d.merge.fields,
      "evidence_sha256" -> Str(d.digest)))
    p.config.remove("runtime").updated("writer" -> Str(DraftPlan.writer), "authorization" -> Str("prepare_draft_only"),
      "batch_id" -> Str(p.id), "run_id" -> Str(p.id), "batch_status" -> Str(s.status), "operation" -> Str(s.step.name),
      "initial_branch" -> Str(p.source), "initial_destination" -> p.previous.map(Str(_)).getOrElse(Null),
      "history_mode" -> Str(if p.history == History.Single then "single" else "references"),
      "destination_expected" -> Str(p.fork), "f0_qualification" -> p.qualification,
      "inputs" -> Arr(p.inputs.map(_.fields)*), "authority_sha256" -> Str(p.hash),
      "draft" -> draft.getOrElse(Null), "current_checkpoint" -> s.checkpoint.getOrElse(Null),
      "checkpoint_count" -> Num(s.checkpoint.size), "consumption" -> s.consumption,
      "last_validation" -> Null, "final_candidate" -> Null, "blocker" -> Null,
      "pending_effect" -> s.pending.map(op => Obj("effect_id" -> Str(s.effectId(op)), "kind" -> Str(op.name))).getOrElse(Null))

  def report(s: Preparation, observation: DraftObservation, lock: RepositoryLock): Obj =
    val interrupted = s.pending.isDefined && lock.warning.isEmpty
    val note = s.hold.fold("interrupted")(d => "last stop — " + d.message)
    val detail = (if interrupted then note + " | " else "") + summary(s, observation.destination, verified = true)
    fields(s).updated("destination_tip" -> observation.destination.map(Str(_)).getOrElse(Null), "owner" -> lock.owner.getOrElse(Null),
      "checkout_branch" -> Str(observation.branch), "checkout_head" -> Str(observation.head),
      "work_tip" -> observation.work.map(Str(_)).getOrElse(Null),
      "detail" -> Str(detail), "status" -> Str(if interrupted then "hold" else "partial"),
      "blocker" -> (if interrupted then s.blocker.getOrElse(Obj("code" -> Str("DIRECTED_INTERRUPTED"))) else Null),
      "next_action" -> Str(lock.warning.getOrElse(next(s))))

  def changed(s: Preparation, tip: Option[String], lock: RepositoryLock, problem: Diagnostic): Obj =
    val detail = problem.message + " | " + summary(s, tip, verified = false)
    fields(s).updated("destination_tip" -> tip.map(Str(_)).getOrElse(Null), "owner" -> lock.owner.getOrElse(Null),
      "detail" -> Str(detail), "status" -> Str("hold"),
      "blocker" -> Obj("code" -> Str(problem.code), "message" -> Str(problem.message)),
      "next_action" -> Str(lock.warning.getOrElse("preserve the current work and inspect the checkout before continuing")))
