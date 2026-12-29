package forksync

import izumi.functional.bio.{Async2, BlockingIO2, F, Fork2, Temporal2}
import java.net.URLEncoder
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.Files
import scala.concurrent.duration.*
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*
import Phase.*

/** All decisions run serially under the repository flock. Each transition
  * returns a committed state. Only the successful live transition to
  * PossiblyDispatched can enter postPrompt. Recovery has no such edge.
  */
private[forksync] final class ImplementRun[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2](
    lock: WriteLock, git: DraftGit[F], journal: DraftStore, preparation: PreparationRun[F],
    terminal: DraftTerminal, initial: Preparation, a: ImplementAuthority,services: Services[F]):
  private val p = initial.plan
  private val d = initial.anchor
  private val dispatchInfo = initial.turn.flatMap(_.dispatch).orElse(p.delivery.map(_ => DeliveryRun.dispatch(initial)))
  private val input = new Invocation(lock.repo,p,initial.prepared,dispatchInfo)
  private val files = input.privateRoot
  private val runtime = services.runtime(p,files,terminal)
  private val busy = Diagnostic("DIRECTED_WRITER_ACTIVE", "private session, job or process still active. Keep this checkout exclusive")
  private val changed = Diagnostic("DIRECTED_UNKNOWN_WORK", "unexplained workspace, index or ref change. Preserve the edits")
  private val uncertain = Diagnostic("DIRECTED_PROMPT_UNKNOWN", "the original request may have reached OpenCode. Reconcile only, never resend")
  private type Result[A] = F[Diagnostic,A]
  private def io[A](body: => A): Result[A] = DraftIO[F,A](body)
  private def ensure(ok: Boolean, problem: Diagnostic): Unit = if !ok then throw Rejected(problem)
  private def waitBriefly = Temporal2[F].sleep(140.millis)
  private def now = System.currentTimeMillis()
  private def deadline(t: EngineeringTurn, admitting: Boolean): Deadline =
    val seconds = if admitting then a.admissionSeconds else p.delivery.fold(a.turnSeconds)(_.turnSeconds.getOrElse(Int.MaxValue))
    t.allowance.remaining(seconds).min(initial.remainingMs).max(0L).millis.fromNow

  private def save(s: Preparation, t: EngineeringTurn): Result[Preparation] = io {
    val elapsed = t.clock.fold(0L)(c => math.max(t.elapsedMs, now - c.epochMs))
    journal.record(s, t.copy(elapsedMs = elapsed))
  }

  private def boundaries(s: Preparation, requireDisk: Boolean = false): Result[DraftObservation] = for
    _ <- git.verifyEvidence(s)
    t = s.activeTurn
    _ <- io {
      input.verify(t)
      if requireDisk then
        a.verify(lock.repo.root)
        p.effectiveDelivery.foreach { policy =>
          policy.verify(a)
          Focused.verifyDirectories(policy.focused)
        }
        services.capacity(lock.repo).requireReserve()
    }
    refs <- git.refsHash(p,d,s.turn)
    _ <- F.ifThenFail(refs != t.refsHash)(changed)
    _ <- if !t.sent then git.indexHash().flatMap(h => F.ifThenFail(h != t.indexHash)(changed)) else F.unit
    observed <- preparation.gate(s)
    _ <- F.ifThenFail(!observed.active)(changed)
  yield observed

  private def patch = git.initialEvidence(p,initial.delivery.candidate.filter(c => c.tip == initial.anchor),dispatchInfo.map(_.anchor)).flatMap(data => io(input.material(data)))
  private def begin(): Result[Preparation] = for
    evidence <- patch
    index <- git.indexHash()
    refs <- git.refsHash(p,d,None)
    t <- io(EngineeringTurn(Inputs, previous.lastOption.fold(EngineeringTurn.id("ses_"))(_.session), EngineeringTurn.id("msg_"), EngineeringTurn.id(""),
      Invocation.prompt(p,initial.prepared,dispatchInfo), evidence.hash, refs, index, dispatch = dispatchInfo))
    _ <- io {
      terminal.checkStop()
      Invocation.preflight(lock.repo.root)
      if t.prompt.getBytes(UTF_8).length > ImplementAuthority.promptBytes || t.prompt.contains('\u0000') then reject("DIRECTED_PROMPT_INVALID","invalid prompt size or content")
    }
    started <- save(initial,t)
    staged <- stage(started,evidence)
  yield staged

  private def stage(s: Preparation, patch: Invocation.Materials): Result[Preparation] = for
    t = s.activeTurn
    keys <- io(input.prepare(patch,t))
    pending <- save(s,t.copy(phase = Publishing, locatorKeys = keys))
  yield pending

  private def launch(s: Preparation): Result[Preparation] = for
    _ <- boundaries(s,requireDisk = true)
    _ <- io(s.budget())
    started <- io(exists(files))
    next <- if started then discover(s)
      else save(s,s.activeTurn.copy(phase = PreparingRuntime))
  yield next

  private def spawn(s: Preparation): Result[Preparation] = for
    _ <- boundaries(s,requireDisk = true)
    entries <- if a.observedEdits then git.indexEntries().map(Some(_)) else F.pure(None)
    _ <- io(ensure(entries.forall(data => digest(data) == s.activeTurn.indexHash),changed))
    _ <- runtime.prepare(entries)
    _ <- io {
      s.budget()
      terminal.checkStop()
    }
    // Only the live caller crossing this commit can enter native spawn.
    // Older Starting records remain ambiguous, even without launch.json.
    pending <- save(s,s.activeTurn.copy(phase = Starting))
    _ <- io {
      pending.budget()
      terminal.checkStop()
    }
    _ <- runtime.start()
    ready <- discover(pending)
  yield ready

  private def sessionBody(t: EngineeringTurn) = Obj("id" -> Str(t.session), "model" -> a.binding, "agent" -> Str("build"),
    "location" -> Obj("directory" -> Str(p.checkout)), "permissions" -> p.effectiveDelivery.fold(t.purpose.permissions)(_.permissions(t.purpose)))
  private def session(t: EngineeringTurn) = "/session/" + t.session
  private def verifySession(t: EngineeringTurn, row: Obj): Unit =
    ensure(sessionBody(t).fields.forall((k,v) => row.field(k) == v) && row.field("parentID") == Null &&
      row.field("revert") == Null && row.field("doorbell").asBoolean.forall(!_),
      Diagnostic("DIRECTED_SESSION_CHANGED", "private session identity, history or permission readback differs"))

  private def model(g: Generation, until: Deadline): Result[Unit] = for
    inventory <- runtime.request(g,"/model?location%5Bdirectory%5D=" + URLEncoder.encode(p.checkout,UTF_8).replace("+","%20"),until)
    ready <- io {
      val matching = inventory.records("data").filter(m => m.field("providerID") == Str(a.provider) && m.field("id") == Str(a.model))
      ensure(inventory.obj("location").field("directory") == Str(p.checkout) && matching.size <= 1,
        Diagnostic("DIRECTED_MODEL_UNAVAILABLE", "unexpected native model inventory"))
      matching.exists(m => m.field("enabled") == Bool(true) && m.records("variants").exists(_.field("id") == Str(a.variant)))
    }
    _ <- if ready then F.unit else if until.timeLeft < 300.millis then
      F.fail(Diagnostic("DIRECTED_MODEL_UNAVAILABLE", "approved native model and variant are unavailable"))
    else waitBriefly.flatMap(_ => model(g,until))
  yield ()

  private val previous = initial.delivery.turns.filter(t => t.purpose.review && dispatchInfo.exists(_.purpose.review))
  private def priorIdle = previous.lastOption.flatMap(_.result.map(_.idle))
  private def priorRows = previous.flatMap { old =>
    new Invocation(lock.repo,p,initial.prepared,old.dispatch).messages(old)
  }
  private def cursor(t: EngineeringTurn): Result[Long] = for
    ids <- io((priorRows ++ t.result.toList.flatMap(_ => input.messages(t))).map(_.text("id")))
    sequence <- runtime.cursor(t,t.result.map(_.idle).orElse(priorIdle),ids)
  yield sequence

  // Walk opaque descending pages and replay every earlier approved interval.
  // Never use the latest assistant to fill a missing dispatch.
  private def messages(t: EngineeringTurn, until: Deadline, cleanup: Boolean = false, draining: Boolean = false): Result[List[Obj]] =
    def pages(cursor: Option[String], seen: Set[String], acc: List[Obj], size: Int, limit: Int): Result[List[Obj]] =
      val query = cursor.fold("order=desc")(c => "cursor=" + URLEncoder.encode(c,UTF_8))
      runtime.request(t.owned,session(t) + s"/message?limit=$limit&$query",until,cleanup = cleanup).attempt.flatMap {
        case Left(e) => if e.code == "RUNTIME_RESPONSE_TOO_LARGE" && limit > 1 then pages(cursor,seen,acc,size,limit/2) else F.fail(e)
        case Right(response) => for
          data <- io {
            val page = response.records("data")
            val next = response.obj("cursor").field("next")
            val count = size + render(response,compact = true).getBytes(UTF_8).length
            ensure(count <= 67108864 && acc.size + page.size <= 20000 && seen.size < 512 && page.size <= limit &&
              (next == Null || next.asString.exists(c => c.nonEmpty && !seen(c))) && (page.nonEmpty || next == Null), uncertain)
            (page.reverse ++ acc,next.asString,count)
          }
          (all,next,count) = data
          result <- next match
            case Some(c) => pages(next,seen + c,all,count,limit)
            case None => io {
              val prior = priorRows
              val ids = all.map(_.text("id"))
              val rows = all.drop(prior.size)
              val interval = if previous.nonEmpty && t.sent then ImplementResult.interval(p,t,rows) else rows
              val conflict = !all.startsWith(prior) || ids.distinct != ids ||
                interval.headOption.exists(_.field("id") != Str(t.message)) || interval.drop(1).exists(_.field("type") == Str("user")) ||
                t.result.exists { result =>
                  val original = input.messages(t)
                  val extension = draining && !result.continued && rows.startsWith(original) &&
                    rows.size > original.size && rows.lastOption.exists(_.field("type") == Str("idle"))
                  rows != original && !extension
                }
              val path = files.resolve("contradiction.json")
              if conflict && !exists(path) then Invocation.write(path,render(Obj("data" -> Arr(all*))).getBytes(UTF_8))
              if exists(path) then reject("DIRECTED_HISTORY_CONFLICT","contradictory session history retained. Do not retry the prompt")
              rows
            }
        yield result
      }
    pages(None,Set.empty,Nil,0,200)

  private def jobs(g: Generation, sid: String, until: Deadline, cleanup: Boolean): Result[List[Obj]] = for
    r <- runtime.request(g,s"/experimental/job?sessionID=$sid&descendants=true&status=running",until,cleanup = cleanup)
    rows <- io {
      val list = r.records("data")
      ensure(r.keys.size == 1 && list.forall(j => j.text("id").matches("[A-Za-z0-9_-]+") && j.text("sessionID").matches("ses_[A-Za-z0-9_-]+") &&
        j.field("status") == Str("running")) && list.map(_.text("id")).distinct.size == list.size, uncertain)
      list
    }
  yield rows

  private def active(g: Generation, until: Deadline, cleanup: Boolean): Result[List[String]] =
    runtime.request(g,"/session/active",until,cleanup = cleanup).flatMap { r =>
      io {
        val inventory = r.obj("data")
        ensure(inventory.keys.forall(_.matches("ses_[A-Za-z0-9_-]+")), uncertain)
        inventory.keys.toList.sorted
      }
    }

  // Persist the first observation on restart and every change before polling
  // again. Rewriting the whole batch for a timestamp alone starves status.
  // The active clock and turn deadline run independently of journal writes.
  private def remember(s: Preparation, ids: List[String], reason: String, detail: List[String]): Result[Preparation] =
    val t = s.activeTurn
    val observed = t.busy(ids,reason,detail)
    if initial.turn.contains(t) || !t.sameWriters(observed) then save(s,observed)
    else F.pure(s)

  private def progress(t: EngineeringTurn,notice: Deadline,activity: String): Result[Deadline] =
    if !notice.isOverdue() then F.pure(notice) else io {
      val timing = if p.delivery.isDefined then Timing.line(initial,t,now)
        else s"${t.purpose.label} | ${(now - t.allowance.epochMs).max(0L)/1000L}s"
      terminal.notice(s"$timing | $activity | possibly billed | $files | Ctrl+C to stop")
      15.seconds.fromNow
    }

  // Busy observations are durable before the next read. A remembered peer's
  // recursive jobs must drain even if the active map is now empty.
  private def quiet(s: Preparation, until: Deadline, beforeSession: Boolean = false, cleanup: Boolean = false,
      notice: Deadline = Deadline.now): Result[Preparation] =
    val t = s.activeTurn
    val g = t.owned
    def retry(ids: List[String], reason: String, detail: List[String] = Nil) = for
      saved <- remember(s,ids,reason,detail)
      _ <- F.ifThenFail(until.timeLeft < 200.millis)(busy)
      nextNotice <- if t.phase == Terminal && !cleanup then progress(saved.activeTurn,notice,
        if t.activity.isDefined then reason else s"waiting for writer release ($reason)")
        else F.pure(notice)
      _ <- waitBriefly
      next <- quiet(saved,until,beforeSession,cleanup,nextNotice)
    yield next
    val mine = if beforeSession then Nil else List(t.session)
    for
      _ <- runtime.authenticate(g,until,cleanup)
      ids <- active(g,until,cleanup)
      result <- if ids.nonEmpty then retry(ids,"active") else for
        _ <- if beforeSession then F.unit else for
          role <- runtime.request(g,session(t),until,cleanup = cleanup)
          _ <- io(verifySession(t,role.obj("data")))
          _ <- F.traverse(List("/inbox","/permission")) { path =>
            runtime.request(g,session(t) + path,until,cleanup = cleanup).flatMap(r =>
              io(ensure(r.records("data").isEmpty, Diagnostic("DIRECTED_DECISION_PENDING", "unexpected inbox or approval in the role session"))))
          }
        yield ()
        running <- services.admission.running(mine ++ t.peers,jobs(g,_,until,cleanup))
        children <- runtime.family(g,until,closeIdle = (t.phase == Terminal || cleanup) && running.isEmpty,cleanup = cleanup)
        checked <- if running.nonEmpty then retry(running.map(_._1),"jobs",running.flatMap(_._2.map(_.text("id"))))
          else if children.nonEmpty then retry(Nil,"process",children.toList.map(_.toString))
          else for
            _ <- if t.sent || beforeSession then F.unit else messages(t,until).flatMap(rows => F.ifThenFail(rows.nonEmpty)(
              Diagnostic("AUTH_ATTRIBUTION_AMBIGUOUS","unexpected messages before the first prompt")))
            last <- active(g,until,cleanup)
            next <- if last.nonEmpty then retry(last,"active")
              else if t.unresolved then save(s,t.drained) else F.pure(s)
          yield next
      yield checked
    yield result

  private def discover(s: Preparation): Result[Preparation] = for
    g <- runtime.discover()
    _ <- runtime.authenticate(g,ImplementAuthority.startupSeconds.seconds.fromNow)
    boot <- runtime.boot
    clock = TurnClock(now,System.nanoTime() / 1000000L,boot)
    pending <- save(s,s.activeTurn.copy(phase = Ready, generation = Some(g),clock = Some(clock)))
  yield pending

  private def createSession(pending: Preparation): Result[Preparation] = for
    g = pending.activeTurn.owned
    until = deadline(pending.activeTurn,true)
    boot <- runtime.boot
    _ <- F.ifThenFail(boot != pending.activeTurn.allowance.boot || until.isOverdue())(
      Diagnostic("DIRECTED_DEADLINE","original admission allowance unavailable"))
    _ <- runtime.authenticate(g,until)
    _ <- model(g,until)
    ready <- quiet(pending,until,beforeSession = true)
    _ <- boundaries(ready,requireDisk = true)
    _ <- io {
      ready.budget()
      terminal.checkStop()
    }
    intent <- save(ready,ready.activeTurn.copy(phase = Session))
    _ <- if previous.nonEmpty then F.unit else for
      created <- runtime.request(g,"/session",until,NativeRequest.Submit(sessionBody(ready.activeTurn)))
      _ <- io(verifySession(ready.activeTurn, created.obj("data")))
    yield ()
  yield intent

  private def reserve(s: Preparation): Result[Preparation] = for
    t = s.activeTurn
    until = deadline(t,true)
    _ <- runtime.authenticate(t.owned,until)
    observed <- runtime.request(t.owned,session(t),until)
    _ <- io(verifySession(t,observed.obj("data")))
    sequence <- cursor(t)
    _ <- io {
      if a.observedEdits then EditReceipts.ready(files,p.checkout,t)
      s.budget()
      terminal.checkStop()
      if until.isOverdue() then reject("DIRECTED_DEADLINE","admission expired before reservation")
    }
    reserved <- services.admission.reserve(s,sequence)(save(s,_))
  yield reserved

  // Expiry permits only observation and verified shutdown. The unsent
  // receipt and pending shutdown share one transaction, just as after idle.
  private def withdraw(s: Preparation): Result[Preparation] = for
    t = s.activeTurn
    present <- runtime.sessionExists(t.session)
    _ <- F.ifThenFail(t.reserved && !present || t.phase == Ready && present && previous.isEmpty)(uncertain)
    drained <- quiet(s,8.seconds.fromNow,beforeSession = !present)
    cursor <- if present then this.cursor(t).map(Some(_)) else F.pure(None)
    _ <- F.ifThenFail(t.reserved && t.emptySequence != cursor)(uncertain)
    _ <- io(terminal.checkStop())
    saved <- save(drained,drained.activeTurn.copy(phase = if t.reserved then ClosingUnsent else ClosingIdle,cursor = cursor))
  yield saved

  private def dispatch(s: Preparation): Result[Preparation] =
    val t = s.activeTurn
    val until = deadline(t,true)
    val g = t.owned
    for
      boot <- runtime.boot
      _ <- F.ifThenFail(boot != t.allowance.boot || until.isOverdue())(Diagnostic("DIRECTED_DEADLINE","original admission allowance unavailable"))
      ready <- quiet(s,until)
      _ <- model(g,until)
      _ <- boundaries(ready,requireDisk = true)
      finalSample <- quiet(ready,until)
      result <- if finalSample != ready then dispatch(finalSample) else for
        sequence <- cursor(t)
        _ <- F.ifThenFail(!t.emptySequence.contains(sequence))(
          Diagnostic("AUTH_ATTRIBUTION_AMBIGUOUS","native history changed after reservation"))
        next <- services.admission.submit(finalSample)(active(g,until,false),jobs(g,_,until,false),marker =>
          if !marker.sent then save(finalSample,marker) else io {
            lock.checkPriorWork()
            input.verify(marker)
            if a.observedEdits then EditReceipts.ready(files,p.checkout,t)
            services.capacity(lock.repo).requireReserve()
            terminal.checkStop()
            finalSample.budget()
            if until.isOverdue() || deadline(marker,true).isOverdue() then reject("DIRECTED_ADMISSION_EXPIRED","admission time expired")
            journal.record(finalSample,marker)
          }) { admitted =>
          for
            // Durable admission first. A crash here is deliberately ambiguous.
            _ <- io {
              terminal.notice(s"${p.id} | dispatch ${t.purpose.label} ${t.message} | Ctrl+C to stop")
              terminal.checkStop()
              if until.isOverdue() || deadline(t,true).isOverdue() then throw Rejected(uncertain)
            }
            response <- runtime.request(g,session(t) + "/prompt",until,NativeRequest.Submit(t.body))
            ack <- io {
              val value = response.obj("data")
              ensure(EngineeringTurn.matchesAck(t,value),uncertain)
              value
            }
            next <- save(admitted,admitted.activeTurn.copy(phase = Acknowledged, acknowledgement = Some(ack)))
          yield next
        }
      yield next
    yield result

  private def capture(t: EngineeringTurn,rows: List[Obj]): TurnResult =
    val bytes = render(Obj("data" -> Arr(rows*)),compact = true).getBytes(UTF_8)
    val result = ImplementResult.terminal(p,t,rows,digest(bytes))
    val path = files.resolve(result.exportFile)
    if exists(path) then
      regular(path)
      ensure(Files.readAllBytes(path).sameElements(bytes),uncertain)
    else Invocation.write(path,bytes)
    result

  private def observe(s: Preparation): Result[Preparation] =
    val t = s.activeTurn
    val g = t.owned
    val ordinary = deadline(t,false)
    val until = if t.stopping then 12.seconds.fromNow else ordinary
    def poll(current: Preparation,notice: Deadline): Result[Preparation] = for
      ids <- active(g,until,false)
      sampled <- if ids.exists(_ != t.session) then remember(current,ids,"active",Nil) else F.pure(current)
      rows <- messages(t,until)
      _ <- io {
        val interval = ImplementResult.interval(p,t,rows)
        if interval.nonEmpty then ImplementResult.correlate(t,interval)
      }
      activity = p.effectiveDelivery.flatMap(policy => Timing.activity(rows,policy.focused,now))
      observed <- if !rows.lastOption.exists(_.field("type") == Str("idle")) then
        if ids.isEmpty && rows.isEmpty then F.fail(uncertain)
        else if until.timeLeft < 200.millis then F.fail(Diagnostic("DIRECTED_DEADLINE","turn observation expired"))
        else for
          // A new shell is useful immediately. Coalesce other changes at
          // the progress cadence, never persist an unchanged poll.
          current = sampled.activeTurn
          update = activity.isDefined && current.activity != activity &&
            (notice.isOverdue() || activity.flatMap(_.command) != current.activity.flatMap(_.command))
          tracked <- if update then save(sampled,current.copy(activity = activity)) else F.pure(sampled)
          next <- progress(tracked.activeTurn,notice,if ids.contains(t.session) then "observing" else "waiting for terminal history")
          _ <- waitBriefly
          observed <- poll(tracked,next)
        yield observed
      else for
        result <- io(capture(t,rows))
        next <- save(sampled,sampled.activeTurn.copy(phase = Terminal,result = Some(result),activity = activity))
        _ <- io(Timing.completedChecks(next,next.activeTurn).foreach(terminal.notice))
      yield next
    yield observed
    for
      _ <- t.stopped.fold(F.unit)(saved => git.delta(d,t).flatMap(live => F.ifThenFail(live != saved)(changed)))
      _ <- runtime.authenticate(g,until)
      role <- runtime.request(g,session(t),until)
      _ <- io(verifySession(t,role.obj("data")))
      result <- poll(s,10.seconds.fromNow)
    yield result

  private def verifiedMessages(t: EngineeringTurn): List[Obj] = input.messages(t)

  private def checkDelta(s: Preparation): Result[List[FileDelta]] = for
    t = s.activeTurn
    _ <- F.ifThenFail(t.delta.isEmpty)(Diagnostic("DIRECTED_UNKNOWN_WORK",
      "could not freeze a trustworthy workspace and index before shutdown. Preserve all uncheckpointed work"))
    actual <- git.delta(d,t)
    rows <- io {
      ensure(t.stopped.forall(_ == actual) && t.delta.contains(actual),changed)
      verifiedMessages(t)
    }
    _ <- io {
      ensure(t.purpose == Purpose.Implement || actual.isEmpty,changed)
      val generated = p.delivery.toList.flatMap(_.generatedPaths)
      ensure(!actual.exists(f => generated.exists(_.equalsIgnoreCase(f.path))),
        Diagnostic("DIRECTED_UNKNOWN_WORK","only the approved procedure may change generated files"))
    }
    _ <- if a.observedEdits then for
      proof <- io(EditReceipts.read(files,p.checkout,t,rows))
      base <- git.originalDeltas(d,proof.paths)
      _ <- io {
        proof.verify(actual,base)
        proof.finalFiles.foreach(f => ensure(ProcedureFiles.file(lock.repo.root,f.path) == f,changed))
      }
    yield ()
    else for
      edits <- io(NativeEdits.decode(lock.repo.root,rows))
      base <- git.originals(d,edits.paths)
      _ <- io(git.verifyTouched(edits.paths,edits.attribute(actual,base)))
    yield ()
    _ <- git.staged(d,actual)
  yield actual

  // Freeze the observation, not permission to stage it. A missing sample
  // stays unprovable across restart. Neither that nor a bad tool record
  // should strand an independently identified, quiet private generation.
  private def freeze(s: Preparation): Result[Preparation] = for
    t = s.activeTurn
    ordinary = deadline(t,false)
    until = if t.stopping then 12.seconds.fromNow else ordinary
    drained <- quiet(s,until)
    sample <- git.delta(d,t).attempt
    rows <- messages(t,until,draining = true)
    // Keep the first export intact. Only a strict append can be sealed for
    // shutdown. A crash before Closing must never resurrect the first answer.
    finalTurn <- io {
      val current = drained.activeTurn
      if rows == verifiedMessages(t) then
        ensure(t.result.exists(_.continued) || !exists(files.resolve("after-idle.json")),uncertain)
        current
      else
        val result = capture(t,rows)
        ensure(result.continued,uncertain)
        current.copy(result = Some(result))
    }
    cursor <- this.cursor(finalTurn)
    next <- save(drained,finalTurn.copy(phase = Closing,delta = sample.toOption,cursor = Some(cursor)))
  yield next

  private def close(s: Preparation): Result[Preparation] = for
    t = s.activeTurn
    g = t.owned
    absent = t.unreserved && t.cursor.isEmpty
    cursorCheck = () => if absent then runtime.sessionExists(t.session).flatMap(found => F.ifThenFail(found)(uncertain))
      else cursor(t).flatMap(c => F.ifThenFail(!t.cursor.contains(c))(uncertain))
    gone <- runtime.gone(g)
    _ <- F.ifThenFail(gone && t.unresolved)(busy)
    current <- if gone then F.pure(s) else for
      // Closing is reconciliation only. At expiry allow a short ownership
      // check, never a new full admission window.
      remaining = deadline(t,false)
      until = if t.withdrawn || t.stopping || remaining.isOverdue() then 8.seconds.fromNow
        else Ordering[Deadline].min(remaining,a.quietSeconds.seconds.fromNow)
      quietState <- quiet(s,until,beforeSession = absent)
      _ <- cursorCheck()
      _ <- if t.sent then messages(t,10.seconds.fromNow).void else F.unit
      _ <- io {
        journal.verify(quietState)
        terminal.checkStop()
      }
      _ <- runtime.shutdown(g)
    yield quietState
    released <- runtime.gone(g)
    _ <- cursorCheck()
    _ <- F.ifThenFail(!released)(uncertain)
    next <- save(current,current.activeTurn.copy(phase = if t.unreserved then IdleExpired else if t.withdrawn then Expired else Checkpoint,
      activity = t.activity.map(_.copy(event = "writer released",releasedMs = Some(now)))))
  yield next

  private def write(s: Preparation, args: List[String], stdin: String = ""): Result[String] = for
    _ <- io(journal.verify(s))
    r <- preparation.write(s,args,stdin)
    _ <- F.ifThenFail(r.code != 0)(Diagnostic("GIT_CHECKPOINT_UNKNOWN","Git checkpoint incomplete. Preserve the current index and files"))
  yield String(r.stdout,UTF_8).stripSuffix("\n")

  private def checkpoint(s: Preparation): Result[Preparation] = for
    t = s.activeTurn
    _ <- F.fromEither(t.result.flatMap(_.issue).filter(i => i == TurnIssue.ContinuedAfterIdle || i == TurnIssue.PendingShell)
      .map(i => Diagnostic("DIRECTED_HISTORY_CONFLICT",i.message)).toLeft(()))
    _ <- boundaries(s)
    edits <- checkDelta(s)
    pinned <- if edits.isEmpty then F.pure(s) else for
      staged <- git.staged(d,edits)
      _ <- if staged then F.unit else write(s,List("add","--all","--pathspec-from-file=-","--pathspec-file-nul"),
        edits.map(_.path).mkString("","\u0000","\u0000")).void
      _ <- checkDelta(s)
      exact <- git.staged(d,edits)
      _ <- F.ifThenFail(!exact)(changed)
      tree <- write(s,List("write-tree"))
      _ <- F.ifThenFail(!tree.matches(s"[0-9a-f]{${p.fork.length}}") || tree == d.tree)(changed)
      revision <- t.revision match
        case Some(r) => F.pure(r)
        case None => write(s,List("commit-tree",tree,"-p",d.commit,"-m","ForkSync IMPLEMENT " + p.id)).map(Revision(tree,_))
      _ <- F.ifThenFail(revision.tree != tree || !revision.commit.matches(s"[0-9a-f]{${p.fork.length}}"))(changed)
      _ <- git.verifyRevision(d.commit,revision)
      _ <- git.verifyIndex(tree)
      intent <- if t.revision.nonEmpty then F.pure(s) else save(s,t.copy(revision = Some(revision)))
      observed <- boundaries(intent)
      _ <- checkDelta(intent)
      _ <- git.verifyIndex(tree)
      ref = t.retained(p,revision)
      retain = if observed.retained.contains(ref) then "verify" else "create"
      command = List(p.source,p.destination).distinct.map(b => s"verify refs/heads/$b ${p.fork}\n").mkString +
        s"$retain $ref ${revision.commit}\nupdate refs/heads/${p.work} ${revision.commit} ${d.commit}\n"
      _ <- if observed.head == revision.commit then F.unit else write(intent,List("update-ref","--no-deref","--stdin"),command).void
      _ <- git.verifyRevision(d.commit,revision)
    yield intent
    finished = pinned.activeTurn.copy(phase = Complete)
    _ <- checkDelta(pinned)
    _ <- git.observe(pinned.copy(turn = Some(finished)))
    complete <- save(pinned,finished)
  yield complete

  private def drive(s: Preparation): Result[PreparedDraft] =
    val t = s.activeTurn
    def advance(action: Result[Preparation]) = action.flatMap(drive)
    t.phase match
      case PossiblyDispatched | Acknowledged | Terminal if t.stopping && t.stopped.isEmpty =>
        advance(drainStop(s))
      case PossiblyDispatched | Acknowledged | Terminal if !t.stopping && deadline(t,false).isOverdue() =>
        advance(save(s,t.copy(stopReason = Some("turn deadline expired"))))
      case Inputs => advance(patch.flatMap(patch => stage(s,patch)))
      // Input publication cannot spawn a writer. Keep the disk and budget
      // checks in PreparingRuntime, before the exclusive Starting commit.
      // A pre-existing generation or an older Launch still needs discovery.
      case Publishing => advance(for
        keys <- io(input.publish(t))
        phase <- io(if exists(files) then Launch else PreparingRuntime)
        published <- save(s,t.copy(phase = phase,locatorKeys = keys))
      yield published)
      case Launch => advance(launch(s))
      case PreparingRuntime => advance(spawn(s))
      case Starting => advance(discover(s))
      case Ready | Session | Prepared if deadline(t,true).isOverdue() => advance(withdraw(s))
      case Ready => advance(createSession(s))
      case Session => advance(runtime.sessionExists(t.session).flatMap(found =>
        if found then reserve(s) else withdraw(s)))
      case Prepared => advance(dispatch(s))
      case PossiblyDispatched | Acknowledged => advance(observe(s))
      case Terminal =>
        advance(for
          _ <- io {
            if t.result.exists(_.authenticationFailed) then
              terminal.notice(s"${t.purpose.label} | ${TurnIssue.ProviderAuth.message}. Possibly billed. Verifying writer release…")
          }
          next <- freeze(s)
        yield next)
      case Closing | ClosingUnsent | ClosingIdle => advance(close(s))
      case Checkpoint => advance(checkpoint(s))
      case Expired | IdleExpired => F.fail(s.hold.filter(_.code == "DIRECTED_BUDGET").orElse(t.failure).getOrElse(uncertain))
      case Complete =>
        for
          _ <- io {
            input.verify(t)
            verifiedMessages(t)
          }
          _ <- t.revision.fold(F.unit)(r => git.verifyRevision(d.commit,r))
          refs <- git.refsHash(p,d,s.turn)
          _ <- F.ifThenFail(refs != t.refsHash)(changed)
          observation <- preparation.gate(s)
          _ <- if p.delivery.isDefined then F.unit else t.failure.fold(F.unit)(F.fail(_))
        yield PreparedDraft(s,observation)

  private def stop(s: Preparation): Result[Unit] =
    val t = s.activeTurn
    val g = t.owned
    val until = 4.seconds.fromNow
    def authenticate(): Result[Unit] = for
      _ <- runtime.authenticate(g,until,cleanup = true)
      role <- runtime.request(g,session(t),until,cleanup = true)
      rows <- messages(t,until,cleanup = true)
      _ <- io {
        verifySession(t,role.obj("data"))
        ImplementResult.correlate(t,ImplementResult.interval(p,t,rows))
      }
    yield ()
    def cancel(current: Preparation, pending: List[Obj]): Result[Preparation] = pending match
      case Nil => F.pure(current)
      case job :: tail =>
        val id = job.text("id")
        val owner = job.text("sessionID")
        def ancestor(child: String, seen: Set[String]): Result[Unit] =
          if child == t.session then F.unit
          else if seen(child) || !child.matches("ses_[A-Za-z0-9_-]+") then F.fail(uncertain)
          else for
            read <- runtime.request(g,"/session/" + child,until,cleanup = true)
            parent <- io {
              val row = read.obj("data")
              ensure(row.text("id") == child,uncertain)
              row.text("parentID")
            }
            _ <- ancestor(parent,seen + child)
          yield ()
        for
          _ <- authenticate()
          _ <- ancestor(owner,Set.empty)
          live <- jobs(g,t.session,until,true)
          state = current.activeTurn
          updated <- if !live.exists(_.text("id") == id) || state.cancellations.contains(id) then F.pure(current)
            else for
              _ <- F.ifThenFail(!live.exists(j => j.text("id") == id && j.text("sessionID") == owner))(uncertain)
              saved <- save(current,state.copy(cancellations = state.cancellations.updated(id,owner)))
              _ <- runtime.request(g,s"/experimental/job/$id/cancel",until,NativeRequest.CancelJob,cleanup = true)
            yield saved
          next <- cancel(updated,tail)
        yield next
    for
      _ <- authenticate()
      ids <- active(g,until,true)
      sampled <- if ids.exists(_ != t.session) then remember(s,ids,"active",Nil) else F.pure(s)
      requested <- if t.cancellations.contains("session") || !ids.contains(t.session) then F.pure(sampled)
        else for
          saved <- save(sampled,sampled.activeTurn.copy(cancellations = t.cancellations.updated("session",t.session)))
          response <- runtime.request(g,session(t) + "/interrupt?resume=false",until,NativeRequest.Interrupt,cleanup = true)
          _ <- io(ensure(response.field("interrupted").asBoolean.nonEmpty,uncertain))
        yield saved
      live <- jobs(g,t.session,until,true)
      cancelled <- cancel(requested,live)
      _ <- quiet(cancelled,until,cleanup = true)
    yield ()

  private def drainStop(s: Preparation): Result[Preparation] = for
    _ <- stop(s)
    latest <- io(journal.current())
    edits <- git.delta(d,latest.activeTurn)
    saved <- save(latest,latest.activeTurn.copy(stopped = Some(edits)))
  yield saved

  private def preserve(): Result[Unit] = for
    current <- io(journal.current())
    _ <- current.turn match
      case Some(t) if t.sent && !t.released && !t.stopping =>
        val reason = if terminal.isStopped then "operator stop" else "turn deadline expired"
        for
          // Persist before the first ownership read. A failed inventory
          // cannot let resume return to ordinary work.
          intent <- save(current,t.copy(stopReason = Some(reason)))
          _ <- if t.at(Closing) then F.unit else drainStop(intent).void
        yield ()
      case _ => F.unit
  yield ()

  def run(): Result[PreparedDraft] =
    val action = for
      _ <- io(terminal.notice(s"${p.id} | ${dispatchInfo.fold("IMPLEMENT")(_.purpose.label)} ${initial.turn.fold("inputs")(_.phase.code)} | Ctrl+C to stop"))
      state <- if initial.turn.isDefined then F.pure(initial) else begin()
      _ <- io(state.turn.filter(_.at(Launch)).foreach(input.verify))
      result <- drive(state)
    yield result
    action.catchAll { problem =>
      if terminal.isStopped then preserve().flatMap(_ => F.fail(problem))
      else io(journal.current()).flatMap { state =>
        state.turn match
          case Some(t) if t.sent && !t.at(Closing) && !t.stopping &&
              (deadline(t,false).isOverdue() || problem.code == "DIRECTED_DEADLINE") =>
            preserve().flatMap(_ => F.fail(problem))
          case Some(t) if Set(Ready,Session,Prepared)(t.phase) &&
              (deadline(t,true).isOverdue() || problem.code == "DIRECTED_BUDGET") =>
            withdraw(state).flatMap(close).flatMap(_ => F.fail(problem))
          case _ => F.fail(problem)
      }
    }
