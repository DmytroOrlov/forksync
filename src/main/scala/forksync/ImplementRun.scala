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
  private val d = initial.draft.get
  private val input = new Invocation(lock.repo,p,d)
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
    val seconds = if admitting then a.admissionSeconds else a.turnSeconds
    t.clock.get.remaining(seconds).max(0L).millis.fromNow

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

  private def begin(): Result[Preparation] = for
    patch <- git.initialEvidence(p)
    index <- git.indexHash()
    refs <- git.refsHash(p,d,None)
    t = EngineeringTurn(Inputs, EngineeringTurn.id("ses_"), EngineeringTurn.id("msg_"), EngineeringTurn.id(""),
      Invocation.prompt(p,d), input.hash(patch), refs, index)
    _ <- io {
      terminal.checkStop()
      Invocation.preflight(lock.repo.root)
      if t.prompt.getBytes(UTF_8).length > 131072 || t.prompt.contains('\u0000') then reject("DIRECTED_PROMPT_INVALID","invalid prompt size or content")
    }
    started <- save(initial,t)
    launched <- launch(started,patch)
  yield launched

  private def launch(s: Preparation, patch: Array[Byte]): Result[Preparation] = for
    t = s.turn.get
    keys <- io(input.publish(patch,t))
    pending <- save(s,t.copy(phase = Launch, locatorKeys = keys))
    _ <- boundaries(pending, requireDisk = true)
    _ <- runtime.start()
  yield pending

  private def sessionBody(t: EngineeringTurn) = Obj("id" -> Str(t.session), "model" -> a.binding, "agent" -> Str("build"),
    "location" -> Obj("directory" -> Str(p.checkout)), "permissions" -> ImplementAuthority.permissions)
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

  private def messages(t: EngineeringTurn, until: Deadline, cleanup: Boolean = false): Result[List[Obj]] = for
    response <- runtime.request(t.generation.get,session(t) + "/message?limit=200&order=desc",until,cleanup = cleanup)
    rows <- io {
      val page = response.records("data")
      val next = response.obj("cursor").field("next")
      ensure(page.size < 200 && (next == Null || next.asString.exists(_.nonEmpty)) && (page.nonEmpty || next == Null), uncertain)
      page.reverse
    }
  yield rows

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
        children <- runtime.family(g)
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
    created <- runtime.request(g,"/session",until,Some(sessionBody(ready.turn.get)))
    _ <- io(verifySession(ready.turn.get, created.obj("data")))
  yield intent

  private def reserve(s: Preparation): Result[Preparation] = for
    t = s.turn.get
    until = deadline(t,true)
    _ <- runtime.authenticate(t.generation.get,until)
    observed <- runtime.request(t.generation.get,session(t),until)
    _ <- io(verifySession(t,observed.obj("data")))
    sequence <- runtime.cursor(t,None)
    _ <- io(terminal.checkStop())
    reserved <- save(s,t.copy(phase = Prepared,emptySequence = Some(sequence)))
  yield reserved

  // Expiry permits only observation and verified shutdown. The unsent
  // receipt and pending shutdown share one transaction, just as after idle.
  private def withdraw(s: Preparation): Result[Preparation] = for
    drained <- quiet(s,4.seconds.fromNow)
    t = drained.turn.get
    cursor <- runtime.cursor(t,None)
    _ <- F.ifThenFail(!t.emptySequence.contains(cursor))(uncertain)
    _ <- io(terminal.checkStop())
    saved <- save(drained,t.copy(phase = ClosingUnsent,cursor = Some(cursor)))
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
        sequence <- runtime.cursor(t,None)
        _ <- F.ifThenFail(!t.emptySequence.contains(sequence))(
          Diagnostic("AUTH_ATTRIBUTION_AMBIGUOUS","native history changed after reservation"))
        admitted <- io {
          val current = finalSample.turn.get
          lock.checkPriorWork()
          input.verify(current)
          terminal.checkStop()
          if until.isOverdue() || Set("unknown","low")(Disk.observe(lock.repo).state) then reject("DIRECTED_ADMISSION_EXPIRED","admission time or disk reserve unavailable")
          journal.record(finalSample,current.copy(phase = PossiblyDispatched, admission = Some(EngineeringTurn.positive(current,p,now))))
        }
        // Durable admission first. A crash here is deliberately ambiguous.
        _ <- io {
          terminal.notice(s"${p.id} | dispatch IMPLEMENT ${t.message} | Ctrl+C to stop")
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
      _ <- if rows.isEmpty then F.unit else io(ImplementResult.correlate(t,rows))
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

  private def verifiedMessages(t: EngineeringTurn): List[Obj] =
    val path = files.resolve("messages.json")
    regular(path)
    val bytes = Files.readAllBytes(path)
    val rows = parse(String(bytes,UTF_8)).records("data")
    ensure(t.result.contains(ImplementResult.terminal(p,t,rows,digest(bytes))),uncertain)
    rows

  private def checkDelta(s: Preparation): Result[List[FileDelta]] = for
    t = s.turn.get
    actual <- git.delta(d,t)
    rows <- io {
      ensure(t.stopped.forall(_ == actual) && t.delta.forall(_ == actual),changed)
      verifiedMessages(t)
    }
    _ <- if t.delta.nonEmpty then F.unit else for
      base <- git.originals(d,actual)
      _ <- io(ImplementResult.attribute(lock.repo.root,rows,actual,base))
    yield ()
  yield actual

  private def freeze(s: Preparation): Result[Preparation] = for
    t = s.turn.get
    until = a.quietSeconds.seconds.fromNow
    drained <- quiet(s,until)
    _ <- boundaries(drained)
    edits <- checkDelta(drained)
    cursor <- runtime.cursor(t, t.result.map(_.idle))
    rows <- messages(t,until)
    _ <- io(ensure(rows == verifiedMessages(t),uncertain))
    next <- save(drained,drained.turn.get.copy(phase = Closing,delta = Some(edits),cursor = Some(cursor)))
  yield next

  private def close(s: Preparation): Result[Preparation] = for
    t = s.turn.get
    g = t.generation.get
    gone <- runtime.gone(g)
    current <- if gone then F.pure(s) else for
      quietState <- quiet(s,if t.withdrawn then 4.seconds.fromNow else a.quietSeconds.seconds.fromNow)
      _ <- if t.withdrawn then F.unit else checkDelta(quietState).void
      cursor <- runtime.cursor(t,t.result.map(_.idle))
      _ <- io {
        journal.verify(quietState)
        ensure(t.cursor.contains(cursor),uncertain)
        terminal.checkStop()
      }
      _ <- runtime.shutdown(g)
    yield quietState
    released <- runtime.gone(g)
    last <- runtime.cursor(t,t.result.map(_.idle))
    _ <- F.ifThenFail(!released || !t.cursor.contains(last))(uncertain)
    next <- save(current,current.turn.get.copy(phase = if t.withdrawn then Expired else Checkpoint))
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
      command = s"verify refs/heads/${p.source} ${p.fork}\nverify refs/heads/${p.destination} ${p.fork}\n" +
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
      case Inputs => advance(git.initialEvidence(p).flatMap(patch => launch(s,patch)))
      case Launch => advance(discover(s))
      case Ready => advance(createSession(s))
      case Session => advance(reserve(s))
      case Prepared if deadline(t,true).isOverdue() => advance(withdraw(s))
      case Prepared => advance(dispatch(s))
      case PossiblyDispatched | Acknowledged => advance(observe(s))
      case Terminal => advance(freeze(s))
      case Closing | ClosingUnsent => advance(close(s))
      case Checkpoint => advance(checkpoint(s))
      case Expired => F.fail(t.failure.get)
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
          _ <- t.failure.fold(F.unit)(F.fail(_))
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
        ImplementResult.correlate(t,rows)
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
      case Some(t) if t.sent && !t.at(Closing) =>
        for
          _ <- if terminal.isStopped then stop(current).catchAll(_ => F.unit) else F.unit
          latest <- io(journal.current())
          edits <- git.delta(d,t)
          _ <- if t.stopped.nonEmpty then F.unit else save(latest,latest.turn.get.copy(stopped = Some(edits))).void
        yield ()
      case _ => F.unit
  yield ()

  def run(): Result[PreparedDraft] =
    val action = for
      _ <- io(terminal.notice(s"${p.id} | IMPLEMENT ${initial.turn.fold("inputs")(_.phase.toString)} | Ctrl+C to stop"))
      state <- if initial.turn.isDefined then F.pure(initial) else begin()
      _ <- io(state.turn.filter(_.at(Launch)).foreach(input.verify))
      result <- drive(state)
    yield result
    action.catchAll(problem => preserve().catchAll(_ => F.unit).flatMap(_ => F.fail(problem)))
