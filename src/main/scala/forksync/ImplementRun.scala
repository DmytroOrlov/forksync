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
    lock: WriteLock, git: DraftGit[F], journal: DraftJournal, preparation: PreparationRun[F],
    terminal: DraftTerminal, initial: Preparation, a: ImplementAuthority):
  private val p = initial.plan
  private val d = initial.workingDraft
  private val dispatchInfo = initial.turn.flatMap(_.dispatch).orElse(p.delivery.map(_ => Review.dispatch(initial)))
  private val input = new Invocation(lock.repo,p,initial.draft.get,dispatchInfo)
  private val files = input.privateRoot
  private val runtime = new OpenCode[F](p,files,terminal)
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
    t.clock.get.remaining(seconds).min(initial.remainingMs).max(0L).millis.fromNow

  private def save(s: Preparation, t: EngineeringTurn): Result[Preparation] = io {
    val elapsed = t.clock.fold(0L)(c => math.max(t.elapsedMs, now - c.epochMs))
    journal.record(s, t.copy(elapsedMs = elapsed))
  }

  private def boundaries(s: Preparation, requireDisk: Boolean = false): Result[DraftObservation] = for
    _ <- git.verifyEvidence(s)
    t = s.turn.get
    _ <- io {
      input.verify(t)
      if requireDisk then a.verify(lock.repo.root)
      if requireDisk && Set("unknown","low")(Disk.observe(lock.repo).state) then
        reject("DIRECTED_DISK_RESERVE", "insufficient or unknown disk reserve")
    }
    refs <- git.refsHash(p,d,s.turn)
    _ <- F.ifThenFail(refs != t.refsHash)(changed)
    _ <- if !t.sent then git.indexHash().flatMap(h => F.ifThenFail(h != t.indexHash)(changed)) else F.unit
    observed <- preparation.gate(s)
    _ <- F.ifThenFail(!observed.active)(changed)
  yield observed

  private def patch = git.initialEvidence(p,initial.delivery.candidate.filter(c => c.tip == initial.anchor),dispatchInfo.map(_.anchor))
  private def begin(): Result[Preparation] = for
    evidence <- patch
    index <- git.indexHash()
    refs <- git.refsHash(p,d,None)
    t = EngineeringTurn(Inputs, previous.lastOption.fold(EngineeringTurn.id("ses_"))(_.session), EngineeringTurn.id("msg_"), EngineeringTurn.id(""),
      Invocation.prompt(p,d,dispatchInfo), input.hash(evidence), refs, index, dispatch = dispatchInfo)
    _ <- io {
      terminal.checkStop()
      Invocation.preflight(lock.repo.root)
      if t.prompt.getBytes(UTF_8).length > 131072 || t.prompt.contains('\u0000') then reject("DIRECTED_PROMPT_INVALID","invalid prompt size or content")
    }
    started <- save(initial,t)
    staged <- stage(started,evidence)
  yield staged

  private def stage(s: Preparation, patch: Array[Byte]): Result[Preparation] = for
    t = s.turn.get
    keys <- io(input.prepare(patch,t))
    pending <- save(s,t.copy(phase = Publishing, locatorKeys = keys))
  yield pending

  private def launch(s: Preparation): Result[Preparation] = for
    _ <- boundaries(s, requireDisk = true)
    // An older Launch may already own a server. An existing generation
    // directory, even without launch.json, is never permission to spawn.
    started <- io(exists(files))
    pending <- if started then F.pure(s) else for
      intent <- save(s,s.turn.get.copy(phase = Starting))
      _ <- runtime.start()
    yield intent
    ready <- discover(pending)
  yield ready

  private def sessionBody(t: EngineeringTurn) = Obj("id" -> Str(t.session), "model" -> a.binding, "agent" -> Str("build"),
    "location" -> Obj("directory" -> Str(p.checkout)), "permissions" -> p.delivery.fold(t.purpose.permissions)(_.permissions(t.purpose)))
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
    new Invocation(lock.repo,p,initial.draft.get,old.dispatch).messages(old)
  }
  private def cursor(t: EngineeringTurn): Result[Long] = for
    ids <- io((priorRows ++ t.result.toList.flatMap(_ => input.messages(t))).map(_.text("id")))
    sequence <- runtime.cursor(t,t.result.map(_.idle).orElse(priorIdle),ids)
  yield sequence

  // Walk opaque descending pages and replay every earlier approved interval.
  // Never use the latest assistant to fill a missing dispatch.
  private def messages(t: EngineeringTurn, until: Deadline, cleanup: Boolean = false): Result[List[Obj]] =
    def pages(cursor: Option[String], seen: Set[String], acc: List[Obj], size: Int, limit: Int): Result[List[Obj]] =
      val query = cursor.fold("order=desc")(c => "cursor=" + URLEncoder.encode(c,UTF_8))
      runtime.request(t.generation.get,session(t) + s"/message?limit=$limit&$query",until,cleanup = cleanup).attempt.flatMap {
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
                rows.dropRight(1).exists(_.field("type") == Str("idle")) ||
                t.result.exists(_ => rows != input.messages(t))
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

  private def remember(s: Preparation, ids: List[String], reason: String, detail: List[String]): Result[Preparation] =
    val t = s.turn.get
    val peers = (t.peers ++ ids.filterNot(_ == t.session)).distinct.sorted
    val sample = Obj("reason" -> Str(reason), "observed_ms" -> Num(now), "sessions" -> Arr(ids.map(Str(_))*),
      "detail" -> Arr(detail.map(Str(_))*))
    save(s,t.copy(peers = peers,lastBusy = Some(sample)))

  // Busy observations are durable before the next read. A remembered peer's
  // recursive jobs must drain even if the active map is now empty.
  private def quiet(s: Preparation, until: Deadline, beforeSession: Boolean = false, cleanup: Boolean = false): Result[Preparation] =
    val t = s.turn.get
    val g = t.generation.get
    def retry(ids: List[String], reason: String, detail: List[String] = Nil) = for
      saved <- remember(s,ids,reason,detail)
      _ <- F.ifThenFail(until.timeLeft < 200.millis)(busy)
      _ <- waitBriefly
      next <- quiet(saved,until,beforeSession,cleanup)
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
        running <- F.traverse(mine ++ t.peers)(sid => jobs(g,sid,until,cleanup).map(rows => sid -> rows))
        children <- runtime.family(g,until,closeIdle = t.phase == Terminal && !cleanup && !running.exists(_._2.nonEmpty))
        checked <- if running.exists(_._2.nonEmpty) then retry(running.filter(_._2.nonEmpty).map(_._1),"jobs",running.flatMap(_._2.map(_.text("id"))))
          else if children.nonEmpty then retry(Nil,"process",children.toList.map(_.toString))
          else for
            _ <- if t.sent || beforeSession then F.unit else messages(t,until).flatMap(rows => F.ifThenFail(rows.nonEmpty)(
              Diagnostic("AUTH_ATTRIBUTION_AMBIGUOUS","unexpected messages before the first prompt")))
            last <- active(g,until,cleanup)
            next <- if last.isEmpty then F.pure(s) else retry(last,"active")
          yield next
      yield checked
    yield result

  private def discover(s: Preparation): Result[Preparation] = for
    g <- runtime.discover()
    _ <- runtime.authenticate(g,20.seconds.fromNow)
    boot <- runtime.boot
    clock = TurnClock(now,System.nanoTime() / 1000000L,boot)
    pending <- save(s,s.turn.get.copy(phase = Ready, generation = Some(g),clock = Some(clock)))
  yield pending

  private def createSession(pending: Preparation): Result[Preparation] = for
    g = pending.turn.get.generation.get
    until = deadline(pending.turn.get,true)
    boot <- runtime.boot
    _ <- F.ifThenFail(boot != pending.turn.get.clock.get.boot || until.isOverdue())(
      Diagnostic("DIRECTED_DEADLINE","original admission allowance unavailable"))
    _ <- runtime.authenticate(g,until)
    _ <- model(g,until)
    ready <- quiet(pending,until,beforeSession = true)
    _ <- boundaries(ready,requireDisk = true)
    _ <- io(terminal.checkStop())
    intent <- save(ready,ready.turn.get.copy(phase = Session))
    _ <- if previous.nonEmpty then F.unit else for
      created <- runtime.request(g,"/session",until,Some(sessionBody(ready.turn.get)))
      _ <- io(verifySession(ready.turn.get, created.obj("data")))
    yield ()
  yield intent

  private def reserve(s: Preparation): Result[Preparation] = for
    t = s.turn.get
    until = deadline(t,true)
    _ <- runtime.authenticate(t.generation.get,until)
    observed <- runtime.request(t.generation.get,session(t),until)
    _ <- io(verifySession(t,observed.obj("data")))
    sequence <- cursor(t)
    _ <- io(terminal.checkStop())
    _ <- F.ifThenFail(previous.lastOption.exists(_.cursor != Some(sequence)))(uncertain)
    reserved <- save(s,t.copy(phase = Prepared,emptySequence = Some(sequence)))
  yield reserved

  // Expiry permits only observation and verified shutdown. The unsent
  // receipt and pending shutdown share one transaction, just as after idle.
  private def withdraw(s: Preparation): Result[Preparation] =
    val t = s.turn.get
    withdrawIdle(s,t)

  private def withdrawIdle(s: Preparation,t: EngineeringTurn): Result[Preparation] = for
    present <- runtime.sessionExists(t.session)
    _ <- F.ifThenFail(t.reserved && !present || t.phase == Ready && present && previous.isEmpty)(uncertain)
    drained <- quiet(s,8.seconds.fromNow,beforeSession = !present)
    cursor <- if present then this.cursor(t).map(Some(_)) else F.pure(None)
    _ <- F.ifThenFail(t.reserved && t.emptySequence != cursor)(uncertain)
    _ <- io(terminal.checkStop())
    saved <- save(drained,drained.turn.get.copy(phase = if t.reserved then ClosingUnsent else ClosingIdle,cursor = cursor))
  yield saved

  private def dispatch(s: Preparation): Result[Preparation] =
    val t = s.turn.get
    val until = deadline(t,true)
    val g = t.generation.get
    for
      boot <- runtime.boot
      _ <- F.ifThenFail(boot != t.clock.get.boot || until.isOverdue())(Diagnostic("DIRECTED_DEADLINE","original admission allowance unavailable"))
      ready <- quiet(s,until)
      _ <- model(g,until)
      _ <- boundaries(ready,requireDisk = true)
      finalSample <- quiet(ready,until)
      result <- if finalSample != ready then dispatch(finalSample) else for
        sequence <- cursor(t)
        _ <- F.ifThenFail(!t.emptySequence.contains(sequence))(
          Diagnostic("AUTH_ATTRIBUTION_AMBIGUOUS","native history changed after reservation"))
        admitted <- io {
          val current = finalSample.turn.get
          lock.checkPriorWork()
          s.budget()
          input.verify(current)
          terminal.checkStop()
          if until.isOverdue() || Set("unknown","low")(Disk.observe(lock.repo).state) then reject("DIRECTED_ADMISSION_EXPIRED","admission time or disk reserve unavailable")
          journal.record(finalSample,current.copy(phase = PossiblyDispatched, admission = Some(EngineeringTurn.positive(current,p,now))))
        }
        // Durable admission first. A crash here is deliberately ambiguous.
        _ <- io {
          terminal.notice(s"${p.id} | dispatch ${t.purpose.label} ${t.message} | Ctrl+C to stop")
          terminal.checkStop()
          if until.isOverdue() then throw Rejected(uncertain)
        }
        response <- runtime.request(g,session(t) + "/prompt",until,Some(t.body))
        ack <- io {
          val value = response.obj("data")
          ensure(EngineeringTurn.matchesAck(t,value),uncertain)
          value
        }
        next <- save(admitted,admitted.turn.get.copy(phase = Acknowledged, acknowledgement = Some(ack)))
      yield next
    yield result

  private def observe(s: Preparation): Result[Preparation] =
    val t = s.turn.get
    val g = t.generation.get
    val ordinary = deadline(t,false)
    val until = if initial.turn.exists(_.sent) || ordinary.isOverdue() then a.quietSeconds.seconds.min(12.seconds).fromNow else ordinary
    def poll(current: Preparation): Result[Preparation] = for
      ids <- active(g,until,false)
      sampled <- if ids.exists(_ != t.session) then remember(current,ids,"active",Nil) else F.pure(current)
      rows <- messages(t,until)
      _ <- io {
        val interval = ImplementResult.interval(p,t,rows)
        if interval.nonEmpty then ImplementResult.correlate(t,interval)
      }
      observed <- if !rows.lastOption.exists(_.field("type") == Str("idle")) then
        if ids.isEmpty && rows.isEmpty || until.timeLeft < 200.millis then F.fail(uncertain)
        else waitBriefly.flatMap(_ => poll(sampled))
      else for
        result <- io {
          val bytes = render(Obj("data" -> Arr(rows*)),compact = true).getBytes(UTF_8)
          val path = files.resolve("messages.json")
          if exists(path) then
            regular(path)
            ensure(Files.readAllBytes(path).sameElements(bytes),uncertain)
          else Invocation.write(path,bytes)
          ImplementResult.terminal(p,t,rows,digest(bytes))
        }
        next <- save(sampled,sampled.turn.get.copy(phase = Terminal,result = Some(result)))
      yield next
    yield observed
    for
      _ <- t.stopped.fold(F.unit)(saved => git.delta(d,t).flatMap(live => F.ifThenFail(live != saved)(changed)))
      _ <- runtime.authenticate(g,until)
      role <- runtime.request(g,session(t),until)
      _ <- io(verifySession(t,role.obj("data")))
      result <- poll(s)
    yield result

  private def verifiedMessages(t: EngineeringTurn): List[Obj] = input.messages(t)

  private def checkDelta(s: Preparation): Result[List[FileDelta]] = for
    t = s.turn.get
    actual <- git.delta(d,t)
    rows <- io {
      ensure(t.stopped.forall(_ == actual) && t.delta.forall(_ == actual),changed)
      verifiedMessages(t)
    }
    edits <- io(ImplementResult.edits(lock.repo.root,rows))
    base <- git.originals(d,edits.paths)
    _ <- io {
      git.verifyTouched(edits.paths,edits.attribute(actual,base))
      ensure(t.purpose == Purpose.Implement || actual.isEmpty,changed)
    }
    _ <- if t.at(Checkpoint) then git.staged(d,actual).void else F.unit
  yield actual

  private def freeze(s: Preparation): Result[Preparation] = for
    t = s.turn.get
    ordinary = deadline(t,false)
    until = if p.delivery.isDefined && !initial.turn.exists(_.sent) && !ordinary.isOverdue() then ordinary
      else a.quietSeconds.seconds.fromNow
    drained <- quiet(s,until)
    _ <- boundaries(drained)
    edits <- checkDelta(drained)
    cursor <- this.cursor(t)
    rows <- messages(t,until)
    _ <- io(ensure(rows == verifiedMessages(t),uncertain))
    next <- save(drained,drained.turn.get.copy(phase = Closing,delta = Some(edits),cursor = Some(cursor)))
  yield next

  private def close(s: Preparation): Result[Preparation] = for
    t = s.turn.get
    g = t.generation.get
    absent = t.unreserved && t.cursor.isEmpty
    cursorCheck = () => if absent then runtime.sessionExists(t.session).flatMap(found => F.ifThenFail(found)(uncertain))
      else cursor(t).flatMap(c => F.ifThenFail(!t.cursor.contains(c))(uncertain))
    gone <- runtime.gone(g)
    current <- if gone then F.pure(s) else for
      quietState <- quiet(s,if t.withdrawn then 8.seconds.fromNow else a.quietSeconds.seconds.fromNow,beforeSession = absent)
      _ <- if t.withdrawn then F.unit else checkDelta(quietState).void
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
    next <- save(current,current.turn.get.copy(phase = if t.unreserved then IdleExpired else if t.withdrawn then Expired else Checkpoint))
  yield next

  private def write(s: Preparation, args: List[String], stdin: String = ""): Result[String] = for
    _ <- io(journal.verify(s))
    r <- preparation.write(s,args,stdin)
    _ <- F.ifThenFail(r.code != 0)(Diagnostic("GIT_CHECKPOINT_UNKNOWN","Git checkpoint incomplete. Preserve the current index and files"))
  yield String(r.stdout,UTF_8).stripSuffix("\n")

  private def checkpoint(s: Preparation): Result[Preparation] = for
    t = s.turn.get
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
      _ <- F.ifThenFail(!tree.matches(s"[0-9a-f]{${p.fork.length}}") || tree == d.merge.tree)(changed)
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
    finished = pinned.turn.get.copy(phase = Complete)
    _ <- checkDelta(pinned)
    _ <- git.observe(pinned.copy(turn = Some(finished)))
    complete <- save(pinned,finished)
  yield complete

  private def drive(s: Preparation): Result[PreparedDraft] =
    val t = s.turn.get
    def advance(action: Result[Preparation]) = action.flatMap(drive)
    t.phase match
      case Inputs => advance(patch.flatMap(patch => stage(s,patch)))
      case Publishing => advance(io(input.publish(t)).flatMap(keys => save(s,t.copy(phase = Launch,locatorKeys = keys))))
      case Launch => advance(launch(s))
      case Starting => advance(discover(s))
      case Ready | Session | Prepared if deadline(t,true).isOverdue() => advance(withdraw(s))
      case Ready => advance(createSession(s))
      case Session => advance(reserve(s))
      case Prepared => advance(dispatch(s))
      case PossiblyDispatched | Acknowledged => advance(observe(s))
      case Terminal => advance(freeze(s))
      case Closing | ClosingUnsent | ClosingIdle => advance(close(s))
      case Checkpoint => advance(checkpoint(s))
      case Expired | IdleExpired => F.fail(t.failure.get)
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
    val t = s.turn.get
    val g = t.generation.get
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
          state = current.turn.get
          updated <- if !live.exists(_.text("id") == id) || state.cancellations.contains(id) then F.pure(current)
            else for
              _ <- F.ifThenFail(!live.exists(j => j.text("id") == id && j.text("sessionID") == owner))(uncertain)
              saved <- save(current,state.copy(cancellations = state.cancellations.updated(id,owner)))
              _ <- runtime.request(g,s"/experimental/job/$id/cancel",until,Some(Obj.empty),cleanup = true,noContent = true)
            yield saved
          next <- cancel(updated,tail)
        yield next
    for
      _ <- authenticate()
      ids <- active(g,until,true)
      requested <- if t.cancellations.contains("session") || !ids.contains(t.session) then F.pure(s)
        else for
          saved <- save(s,t.copy(cancellations = t.cancellations.updated("session",t.session)))
          response <- runtime.request(g,session(t) + "/interrupt?resume=false",until,Some(Obj.empty),cleanup = true)
          _ <- io(ensure(response.field("interrupted").asBoolean.nonEmpty,uncertain))
        yield saved
      live <- jobs(g,t.session,until,true)
      cancelled <- cancel(requested,live)
      _ <- quiet(cancelled,until,cleanup = true)
    yield ()

  private def preserve(): Result[Unit] = for
    current <- io(journal.current())
    _ <- current.turn match
      case Some(t) if terminal.isStopped && t.sent && !t.at(Closing) =>
        // A transport failure can sample a live writer. Only a positively
        // drained stop may freeze a comparison point for later attribution.
        for
          _ <- stop(current)
          latest <- io(journal.current())
          edits <- git.delta(d,t)
          _ <- if t.stopped.nonEmpty then F.unit else save(latest,latest.turn.get.copy(stopped = Some(edits))).void
        yield ()
      case _ => F.unit
  yield ()

  def run(): Result[PreparedDraft] =
    val action = for
      _ <- io(terminal.notice(s"${p.id} | ${dispatchInfo.fold("IMPLEMENT")(_.purpose.label)} ${initial.turn.fold("inputs")(_.phase.toString)} | Ctrl+C to stop"))
      state <- if initial.turn.isDefined then F.pure(initial) else begin()
      _ <- io(state.turn.filter(_.at(Launch)).foreach(input.verify))
      result <- drive(state)
    yield result
    action.catchAll { problem =>
      if terminal.isStopped then preserve().catchAll(_ => F.unit).flatMap(_ => F.fail(problem))
      else io(journal.current()).flatMap { state =>
        state.turn match
          case Some(t) if Set(Ready,Session,Prepared)(t.phase) && deadline(t,true).isOverdue() =>
            withdraw(state).flatMap(close).flatMap(_ => F.fail(problem))
          case _ => F.fail(problem)
      }
    }
