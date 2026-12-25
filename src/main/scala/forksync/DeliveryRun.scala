package forksync

import izumi.functional.bio.{Async2,BlockingIO2,F,Fork2,IO2,Temporal2}
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*

private object DeliveryRun:
  def check(ok: Boolean,reason: String): Unit =
    if !ok then reject("DIRECTED_DELIVERY_UNVERIFIED",reason)

  def dispatch(s: Preparation): Dispatch = Review.dispatch(s,(v,needed) => ValidationRun.lines(s.plan,v,needed))

  def replay(s: Preparation): Unit =
    val p = s.plan
    val d = s.delivery
    val repo = Checkout(java.nio.file.Path.of(p.checkout))
    d.turns.zipWithIndex.foreach { (t,i) =>
      val before = s.copy(delivery = d.before(i),turn = None)
      check(t.dispatch.contains(dispatch(before)) && t.released && t.sent && t.phase == Phase.Complete,
        "retained role, purpose, scope or candidate differs from the original invocation")
      val input = new Invocation(repo,p,s.prepared,t.dispatch)
      input.verify(t)
      input.messages(t)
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
      ValidationRun.verify(p,v)
    }

  def decision(s: Preparation): Obj =
    val d = s.delivery
    val candidate = d.candidate.getOrElse(throw InvalidEvidence("missing shape"))
    val last = d.turns.lastOption.getOrElse(throw InvalidEvidence("missing final review"))
    val v = d.validations.lastOption.getOrElse(throw InvalidEvidence("missing validation"))
    val dispatch = last.dispatch.getOrElse(throw InvalidEvidence("missing review invocation"))
    val decision = last.result.filter(_.report == "pass").flatMap(_.decision).getOrElse(throw InvalidEvidence("missing pass"))
    val receipt = v.receipt.getOrElse(throw InvalidEvidence("missing receipt"))
    check(candidate.tip == s.anchor && v.candidate == candidate && v.green && v.after < d.turns.size &&
      Set(Purpose.Final,Purpose.Followup)(last.purpose) &&
      dispatch.anchor == candidate.tip && dispatch.manifest.field("final_candidate") == candidate.fields &&
      dispatch.manifest.field("latest_validation") == receipt,
      "final independent acceptance and complete green receipt are required on this exact candidate")
    Obj("authority" -> Str(s.plan.hash),"candidate" -> candidate.fields,"tip" -> Str(candidate.tip.commit),
      "review" -> Str(last.message),"manifest" -> Str(dispatch.hash),
      "decision" -> Str(identityHash(decision)),"receipt" -> Str(identityHash(receipt)),
      "knowledge" -> Obj(candidate.knowledge.toList.map((k,h) => k -> Str(h))*))


private final class DeliveryRun[F[+_,+_]: Async2: BlockingIO2: Fork2: Temporal2](
    lock: WriteLock,git: DraftGit[F],journal: DraftStore,preparation: PreparationRun[F],terminal: DraftTerminal,a: ImplementAuthority,services: Services[F]):
  import DeliveryRun.*
  private type Result[A] = F[Diagnostic,A]
  private def io[A](body: => A): Result[A] = DraftIO[F,A](body)
  private def save(s: Preparation,d: Delivery) = io(journal.advance(s,d))
  private def exact(s: Preparation): Result[String] = for
    _ <- git.verifyEvidence(s)
    _ <- io {
      a.verify(lock.repo.root)
      s.plan.deliveryPolicy.verify(a)
      replay(s)
    }
    _ <- F.traverse(s.delivery.turns.reverse.distinctBy(_.session)) { t =>
      val input = new Invocation(lock.repo,s.plan,s.prepared,t.dispatch)
      val runtime = services.runtime(s.plan,input.privateRoot,terminal)
      for
        ids <- io(s.delivery.turns.filter(_.session == t.session).flatMap { item =>
          new Invocation(lock.repo,s.plan,s.prepared,item.dispatch).messages(item).map(_.text("id"))
        })
        current <- runtime.cursor(t,t.result.map(_.idle),ids)
        _ <- F.ifThenFail(!t.cursor.contains(current))(Diagnostic("DIRECTED_HISTORY_CONFLICT","owned session changed after release"))
      yield ()
    }
    refs <- git.refsHash(s.plan,s.prepared,None)
    _ <- F.ifThenFail(s.delivery.turns.exists(_.refsHash != refs))(Diagnostic("DIRECTED_REF_CHANGED","Git refs changed since admission"))
    _ <- preparation.gate(s)
  yield refs

  private def runTurn(s: Preparation): Result[Preparation] =
    val p = s.plan
    val d = s.delivery
    for
      _ <- if s.turn.nonEmpty then
        val t = s.activeTurn
        if t.sent || t.withdrawn then io(replay(s))
        else exact(s).void
      else for
        _ <- exact(s)
        _ <- io {
          val policy = p.deliveryPolicy
          s.budget()
          if policy.maxTurns.exists(_ <= d.turns.size) then reject("DIRECTED_BUDGET","model turn limit reached")
          d.turns.lastOption.foreach { t =>
            val r = t.result.getOrElse(throw InvalidEvidence("missing completed decision"))
            if r.report == "correct_review" && d.turns.dropRight(1).lastOption.exists(_.result.exists(_.report == "correct_review")) then
              reject("DIRECTED_VETO_OPEN","review evidence correction did not resolve the original objection")
            Progress.blocked(d.turns,t).foreach(problem => throw Rejected(problem))
            if r.report == "findings" && d.turns.dropRight(1).exists(old => old.purpose == t.purpose &&
                old.dispatch.map(_.anchor) == t.dispatch.map(_.anchor) && old.result.exists(o => o.report == "findings" &&
                  o.decision.map(_.field("findings")) == r.decision.map(_.field("findings")))) then
              reject("DIRECTED_VETO_OPEN","repeated findings on the same candidate")
          }
          terminal.notice(s"${p.id} | ${d.operation} | ${s.anchor.commit.take(12)} | Ctrl+C to stop")
        }
      yield ()
      runner <- io(new ImplementRun(lock,git,journal,preparation,terminal,s,a,services))
      completed <- runner.run()
      state = completed.state
      turn = state.activeTurn
      _ <- io {
        turn.failure.foreach(reason => throw Rejected(reason))
        val r = turn.result.getOrElse(throw InvalidEvidence("missing completed decision"))
        Progress.blocked(d.turns,turn).foreach(problem => throw Rejected(problem))
        terminal.notice(s"${turn.purpose.label} | ${r.report} | writer released")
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
          _ <- exact(s)
          o <- preparation.gate(s)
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
      refs <- exact(current)
    yield refs
    d.pendingValidation match
      case None => gate(s).flatMap { _ =>
        val v = Validation(d.turns.size,EngineeringTurn.id("v-"),candidate,last.message)
        save(s,d.copy(validations = d.validations :+ v))
      }
      case Some(v) => services.validation(lock,journal,terminal,git).execute(s,v,gate)

  private def promote(s: Preparation): Result[Preparation] =
    val d = s.delivery
    val p = s.plan
    val candidate = d.candidate.getOrElse(throw InvalidEvidence("missing candidate"))
    val tip = candidate.tip.commit
    def gate(): Result[Obj] = for
      _ <- Series.verify(git,p,candidate,s.anchor.tree)
      _ <- exact(s)
      proof <- io {
        val value = decision(s)
        check(d.promotion.forall(_.gate == value),"promotion decision differs from the saved intent")
        s.budget()
        terminal.checkStop()
        value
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
          _ <- io {
            lock.verify()
            check(decision(s) == intent.gate,"the approved local ref update is unresolved")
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

  def drive(s: Preparation): Result[PreparedDraft] =
    if s.delivery.done then preparation.gate(s).map(PreparedDraft(s,_))
    else
      val step = if s.turn.nonEmpty then runTurn(s) else s.delivery.operation match
        case "shape" => shape(s)
        case "validation" => validate(s)
        case "promotion" => promote(s)
        case "return_checkout" => returnCheckout(s)
        case _ => runTurn(s)
      step.flatMap(drive)
