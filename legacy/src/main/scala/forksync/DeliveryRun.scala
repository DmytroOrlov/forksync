package forksync

import izumi.functional.bio.{Async2,BlockingIO2,F,Fork2,IO2,Temporal2}
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*

private object DeliveryRun:
  def check(ok: Boolean,reason: String): Unit =
    if !ok then reject("DIRECTED_DELIVERY_UNVERIFIED",reason)

  def dispatch(s: Preparation): Dispatch = Review.dispatch(s,(v,needed) => ValidationRun.lines(s.plan,v,needed))

  // Pre-index deliveries had a different evidence contract. A completed
  // pair may seed a separately approved update after verification of the
  // original inputs, chain, receipt and decision. Never use this projection
  // to authorize any unfinished delivery, including a pending CAS.
  private def historical(before: Preparation,t: EngineeringTurn): Boolean = t.dispatch.exists { x =>
    val m = x.manifest
    val p = before.plan
    val d = before.delivery
    !m.contains("knowledge_bases") && x.anchor == before.anchor && x.purpose.label == d.operation &&
      m.field("authority_sha256") == Str(p.hash) && m.field("history_sha256") == Str(identityHash(d.fields)) &&
      m.field("current_commit") == Str(x.anchor.commit) && m.field("current_tree") == Str(x.anchor.tree) &&
      m.field("model") == p.engineering.binding && m.field("permissions") == p.deliveryPolicy.permissions(x.purpose) &&
      m.field("latest_validation") == d.validations.lastOption.flatMap(_.receipt).getOrElse(Null)
  }

  def replay(s: Preparation): Map[String,List[String]] =
    s.historicalHold.foreach(problem => throw Rejected(problem))
    val p = s.plan
    val d = s.delivery
    val repo = Checkout(java.nio.file.Path.of(p.checkout))
    val legacy = s.legacyDelivery && d.done
    d.runs.foreach(ProcedureRun.verify(p,_))
    val messages = d.turns.zipWithIndex.map { (t,i) =>
      val before = s.copy(delivery = d.before(i),turn = None)
      val matches = if legacy then historical(before,t) else t.dispatch.contains(dispatch(before))
      check(matches && t.released && t.sent && t.phase == Phase.Complete,
        "retained role, purpose, scope or candidate differs from the original invocation")
      val input = new Invocation(repo,p,s.prepared,t.dispatch)
      input.verify(t)
      t.session -> input.messages(t,archived = legacy).map(_.text("id"))
    }
    s.turn.foreach(t => check(t.dispatch.contains(dispatch(s.copy(turn = None))),
      "active dispatch differs from the original authority or current evidence"))
    val sessions = d.turns.filter(_.purpose.review).map(_.session).distinct
    check(sessions.size <= 1 && !d.turns.filterNot(_.purpose.review).exists(t => sessions.contains(t.session)),
      "ACCEPT must use its own independent session")
    d.validations.filter(_.receipt.isDefined).foreach { v =>
      val readiness = d.turns.lift(v.after-1)
      check(readiness.exists(t => t.purpose == Purpose.Readiness && t.message == v.readiness &&
        t.result.exists(_.report == "pass") && t.dispatch.exists(_.manifest.field("final_candidate") == v.candidate.fields)),
        "receipt has no corresponding readiness pass")
      ValidationRun.verify(p,v,archived = legacy)
    }
    d.probes.foreach(ValidationRun.verifyComparison(p,_))
    messages.groupMapReduce(_._1)(_._2)(_ ++ _)

  // The same proof is required for a fresh CAS, a lost acknowledgement
  // and a public claim that the recorded delivery is still verifiable.
  def decision(s: Preparation): Either[Diagnostic,Obj] =
    val d = s.delivery
    val proof = for
      candidate <- d.candidate if candidate.tip == s.anchor
      last <- d.turns.lastOption if Set(Purpose.Final,Purpose.Followup)(last.purpose)
      dispatch <- last.dispatch if dispatch.anchor == candidate.tip &&
        dispatch.manifest.field("final_candidate") == candidate.fields
      decision <- last.result.filter(_.report == "pass").flatMap(_.decision)
      v <- d.validations.lastOption if v.candidate == candidate && v.after < d.turns.size &&
        (v.green || v.complete && last.purpose == Purpose.Final && d.permission.exists { scope =>
          d.handoffs.lastOption.exists(r => ReviewReturn.scope(s.plan,d.before(r.after)).contains(scope)) &&
            dispatch.manifest.field("review_authorization") == Str(scope) &&
            dispatch.manifest.field("upstream_comparisons") == d.comparisonEvidence &&
            dispatch.manifest.field("allow_inherited_preexisting") == Bool(true) &&
            decision.field("validation_assessment").asString.exists(_.strip().nonEmpty)
        })
      receipt <- v.receipt if dispatch.manifest.field("latest_validation") == receipt
    yield Obj("authority" -> Str(s.plan.hash),"candidate" -> candidate.fields,"tip" -> Str(candidate.tip.commit),
      "review" -> Str(last.message),"manifest" -> Str(dispatch.hash),
      "decision" -> Str(identityHash(decision)),"receipt" -> Str(identityHash(receipt)),
      "knowledge" -> Obj(candidate.knowledge.toList.map((k,h) => k -> Str(h))*))
    proof.filter(value => d.promotion.forall(_.gate == value)).toRight(Diagnostic("DIRECTED_DELIVERY_UNVERIFIED",
      "matching final acceptance, complete authorized receipt and unchanged promotion proof required on this candidate"))


private final class DeliveryRun[F[+_,+_]: Async2: BlockingIO2: Fork2: Temporal2](
    lock: WriteLock,git: DraftGit[F],journal: DraftStore,preparation: PreparationRun[F],terminal: DraftTerminal,a: ImplementAuthority,services: Services[F]):
  import DeliveryRun.*
  private type Result[A] = F[Diagnostic,A]
  private def io[A](body: => A): Result[A] = DraftIO[F,A](body)
  private def save(s: Preparation,d: Delivery) = io(journal.advance(s,d))
  private def exact(s: Preparation): Result[(String,DraftObservation)] = for
    _ <- git.verifyEvidence(s)
    ids <- io {
      a.verify(lock.repo.root)
      s.plan.deliveryPolicy.verify(a)
      replay(s)
    }
    _ <- F.traverse(s.delivery.turns.reverse.distinctBy(_.session)) { t =>
      val input = new Invocation(lock.repo,s.plan,s.prepared,t.dispatch)
      val runtime = services.runtime(s.plan,input.privateRoot,terminal)
      for
        current <- runtime.cursor(t,t.result.map(_.idle),ids.getOrElse(t.session,Nil))
        _ <- F.ifThenFail(!t.cursor.contains(current))(Diagnostic("DIRECTED_HISTORY_CONFLICT","owned session changed after release"))
      yield ()
    }
    refs <- git.refsHash(s.plan,s.anchor,None)
    _ <- F.ifThenFail(s.delivery.turns.exists(_.refsHash != refs))(Diagnostic("DIRECTED_REF_CHANGED","Git refs changed since admission"))
    observed <- preparation.gate(s)
  yield (refs,observed)

  private def runTurn(s: Preparation): Result[Preparation] =
    val p = s.plan
    val d = s.delivery
    for
      _ <- if s.turn.nonEmpty then
        val t = s.activeTurn
        if t.sent || t.withdrawn then io(replay(s)).void
        else exact(s).void
      else for
        _ <- F.fromEither(d.blocked.orElse(s.reservationLimit).toLeft(()))
        _ <- exact(s)
        _ <- if d.turns.isEmpty && d.setup.isEmpty then git.checkGeneration(p,s.prepared) else F.unit
        _ <- io {
          s.budget()
          terminal.notice(s"${p.id} | ${d.operation} | ${s.anchor.commit.take(12)} | Ctrl+C to stop")
        }
      yield ()
      runner <- io(new ImplementRun(lock,git,journal,preparation,terminal,s,a,services))
      completed <- runner.run()
      state = completed.state
      turn = state.activeTurn
      _ <- F.fromEither(turn.failure.orElse(Progress.blocked(d.turns,turn)
        .filterNot(_ => ProcedureKind.request(turn).nonEmpty)).toLeft(()))
      _ <- io {
        val r = turn.result.getOrElse(throw InvalidEvidence("missing completed decision"))
        terminal.notice(Timing.line(state,turn,System.currentTimeMillis()) + " | " + r.report)
        new Invocation(lock.repo,p,state.prepared,turn.dispatch).retain(turn)
      }
      next <- save(state,d.copy(turns = d.turns :+ turn))
    yield next

  private def shape(s: Preparation): Result[Preparation] =
    val d = s.delivery
    val p = s.plan
    def replace(item: Shape) = save(s,d.copy(shapes = d.shapes.init :+ item))
    d.pendingShape match
      case None =>
        for
          _ <- exact(s)
          item = Shape(d.turns.size,s.anchor,d.owners)
          next <- save(s,d.copy(shapes = d.shapes :+ item))
        yield next
      case Some(item) if item.candidate.isEmpty =>
        for
          _ <- exact(s)
          built <- new Series(git,preparation,s,item).build().attempt
          next <- built match
            case Right(candidate) => replace(item.copy(candidate = Some(candidate)))
            case Left(problem) if problem.code == "DIRECTED_SERIES_ASSIGNMENT" =>
              if d.shapes.init.exists(old => old.anchor.tree == item.anchor.tree && old.issue.contains(problem.message)) then F.fail(problem)
              else replace(item.copy(issue = Some(problem.message)))
            case Left(problem) => F.fail(problem)
        yield next
      case Some(item) =>
        val c = item.candidate.getOrElse(throw InvalidEvidence("missing computed shape"))
        val ref = c.retained(p)
        for
          _ <- Series.verify(git,p,c,item.anchor.tree)
          (_,o) <- exact(s)
          verify = List(p.source,p.destination).distinct.map(b => s"verify refs/heads/$b ${p.fork}\n").mkString
          retain = if o.retained.contains(ref) then "verify" else "create"
          commands = verify + s"$retain $ref ${c.tip.commit}\nupdate refs/heads/${p.work} ${c.tip.commit} ${item.anchor.commit}\n"
          _ <- if o.head == c.tip.commit then F.unit else preparation.write(s,List("update-ref","--no-deref","--stdin"),commands).void
          actual <- preparation.gate(s)
          _ <- io {
            check(actual.head == c.tip.commit && actual.retained.get(ref).contains(c.tip.commit),"shape was not adopted")
            terminal.notice(s"Shaped ${c.commits.size} commits | ${c.tip.commit}")
          }
          next <- replace(item.copy(adopted = true))
        yield next

  private def validate(s: Preparation): Result[Preparation] =
    val d = s.delivery
    val candidate = d.candidate.getOrElse(throw InvalidEvidence("missing candidate"))
    val last = d.turns.lastOption.getOrElse(throw InvalidEvidence("missing readiness"))
    def gate(current: Preparation): Result[String] = for
      _ <- io {
        check(last.purpose == Purpose.Readiness && last.result.exists(_.report == "pass") && last.dispatch.exists(x =>
          x.anchor == candidate.tip && x.manifest.field("final_candidate") == candidate.fields) && current.anchor == candidate.tip,
          "only matching readiness permits validation")
        check(!d.validations.exists(v => v.receipt.nonEmpty && (v.candidate == candidate ||
          !v.green && v.candidate.tip.tree == candidate.tip.tree)),"unchanged validation premise. No repeat authorized")
        current.delivery.pendingValidation.foreach(v => check(v.candidate == candidate &&
          v.readiness == last.message && v.after == d.turns.size,"validation intent differs from readiness"))
      }
      _ <- Series.verify(git,s.plan,candidate,current.anchor.tree)
      (refs,_) <- exact(current)
    yield refs
    d.pendingValidation match
      case None =>
        for
          _ <- F.fromEither(s.launchLimit.toLeft(()))
          _ <- gate(s)
          v = Validation(d.turns.size,EngineeringTurn.id("v-"),candidate,last.message)
          next <- save(s,d.copy(validations = d.validations :+ v))
        yield next
      case Some(v) => services.validation(lock,journal,terminal,git).execute(s,v,gate)

  private def promote(s: Preparation): Result[Preparation] =
    val d = s.delivery
    val p = s.plan
    val candidate = d.candidate.getOrElse(throw InvalidEvidence("missing candidate"))
    val tip = candidate.tip.commit
    def gate(): Result[Obj] = for
      _ <- Series.verify(git,p,candidate,s.anchor.tree)
      _ <- exact(s)
      proof <- F.fromEither(decision(s))
      _ <- io {
        s.budget()
        terminal.checkStop()
      }
    yield proof
    // CAS acknowledgement can be lost. Once the intended tip is present
    // only record it. The old value never inherits permission from a prior gate.
    d.promotion match
      case None => gate().flatMap(g => save(s,d.copy(promotion = Some(Promotion(g)))))
      case Some(intent) =>
        for
          _ <- services.admission.install(p.fork,tip)(git.direct(p.destination)) {
            for
              _ <- gate()
              _ <- io {
                journal.verify(s)
                s.budget()
                terminal.checkStop()
              }
              _ <- preparation.write(s,List("update-ref","--no-deref","refs/heads/" + p.destination,tip,p.fork))
            yield ()
          }
          _ <- F.fromEither(decision(s))
          _ <- io {
            lock.verify()
            replay(s)
          }
          _ <- Series.verify(git,p,candidate,s.anchor.tree)
          advanced <- save(s,d.copy(promotion = Some(intent.copy(acceptedMs = Some(System.currentTimeMillis())))))
        yield advanced

  private def returnCheckout(s: Preparation): Result[Preparation] = for
    o <- preparation.gate(s)
    _ <- if o.branch == s.plan.destination then F.unit else
      preparation.write(s,List("switch","--no-guess","--no-overwrite-ignore",s.plan.destination)).void
    current <- preparation.gate(s)
    _ <- F.ifThenFail(current.branch != s.plan.destination)(Diagnostic("DIRECTED_RETURN_PENDING","accepted destination advanced. Return to checkout pending"))
    done <- save(s,s.delivery.copy(promotion = s.delivery.promotion.map(_.copy(returned = true))))
  yield done

  private def checkCandidate(s: Preparation): Result[Unit] = for
    candidate <- F.fromOption(Diagnostic("DIRECTED_DELIVERY_UNVERIFIED","missing shaped candidate"))(
      s.delivery.candidate.filter(_.tip == s.anchor))
    _ <- Series.verify(git,s.plan,candidate,s.anchor.tree)
    _ <- exact(s)
  yield ()

  private def reviewCheckout(s: Preparation,permission: Option[String]): Result[Preparation] =
    val p = s.plan
    val d = s.delivery
    def saveReturn(r: ReviewReturn) = save(s,d.copy(returns = Some(d.handoffs.filterNot(_.after == r.after) :+ r)))
    for
      _ <- checkCandidate(s)
      scope <- F.fromOption(Diagnostic("DIRECTED_REVIEW_SCOPE","comparison and independent assessment required"))(ReviewReturn.scope(p,d))
      next <- d.handoff match
        case None => saveReturn(ReviewReturn(d.turns.size,scope,ReviewPhase.Returning))
        case Some(r) if r.phase == ReviewPhase.Returned =>
          for
            _ <- F.ifThenFail(!permission.contains(scope) || r.scope != scope)(
              Diagnostic("DIRECTED_REVIEW_SCOPE","explicit permission for the unchanged result required"))
            _ <- io(s.budget())
            _ <- F.fromEither(s.reservationLimit.toLeft(()))
            authorized <- saveReturn(r.copy(phase = ReviewPhase.Reactivating))
          yield authorized
        case Some(r) =>
          val returning = r.phase == ReviewPhase.Returning
          val branch = if returning then p.source else p.work
          for
            before <- preparation.gate(s)
            _ <- if before.branch == branch then F.unit else
              preparation.write(s,List("switch","--no-guess","--no-overwrite-ignore",branch)).void
            current <- preparation.gate(s)
            _ <- F.ifThenFail(current.branch != branch)(Diagnostic("DIRECTED_RETURN_PENDING","review checkout transition incomplete"))
            updated <- saveReturn(r.copy(phase = if returning then ReviewPhase.Returned else ReviewPhase.Authorized))
          yield updated
    yield next

  def drive(s: Preparation,permission: Option[String] = None): Result[PreparedDraft] =
    if s.delivery.done || s.delivery.awaiting && permission.isEmpty then git.verifyStatus(s).map(PreparedDraft(s,_))
    else if s.delivery.incomplete then F.fail(Diagnostic("DIRECTED_VALIDATION_INCOMPLETE",
      "validation or comparison incomplete or inconsistent. Preserve the observed exit and private evidence. No repair, repeat or promotion authorized"))
    else
      val step = if s.turn.nonEmpty then runTurn(s)
      else if s.plan.deliveryPolicy.prepareInputs.isDefined && s.delivery.setup.isEmpty then
        F.fromEither(s.reservationLimit.toLeft(())).flatMap(_ =>
          new ProcedureRunner(lock,git,journal,preparation,terminal,services,s).prepare(exact))
      else if s.delivery.operation == "procedure" || s.plan.deliveryPolicy.procedure.isDefined && s.delivery.needsPreflight then
        new ProcedureRunner(lock,git,journal,preparation,terminal,services,s).execute(exact)
      else s.delivery.operation match
        case "shape" => shape(s)
        case "validation" => validate(s)
        case "compare_upstream" => services.validation(lock,journal,terminal,git).compare(s,preparation,checkCandidate)
        case "review_required" | "review_checkout" => reviewCheckout(s,permission)
        case "promotion" => promote(s)
        case "return_checkout" => returnCheckout(s)
        case _ => runTurn(s)
      step.flatMap(next => drive(next))
