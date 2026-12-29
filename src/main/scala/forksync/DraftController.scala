package forksync

import izumi.functional.bio.{Async2, BlockingIO2, F, Fork2, IO2, Temporal2}
import java.nio.file.{Files, Path}
import java.util.{Base64, UUID}
import DraftStep.*

final case class DraftFailure(problem: Diagnostic, current: Option[Preparation] = None)
final case class PreparedDraft(state: Preparation, checkout: DraftObservation)

final class DraftController[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2](git: GitRepository[F],services: Services[F]):
  private def io[A](body: => A) = DraftIO[F, A](body)

  def prepare(request: DraftRequest, checkout: Option[String], terminal: DraftTerminal): F[DraftFailure, PreparedDraft] =
    val acquire = for
      repo <- git.open(checkout).catchAll(e => F.fail(e.problem))
      lock <- io(WriteLock.acquire(repo))
    yield lock
    F.bracket(acquire)(lock => F.orTerminate(BlockingIO2[F].syncBlocking(NativeProcess.release(lock.fd)))) { lock =>
      val local = new DraftGit(git, lock.repo)
      val start = request match
        case DraftRequest.Resume(id,review) => io {
          val journal = services.open(lock,id)
          review.foreach { scope =>
            val current = journal.current()
            if !current.delivery.awaiting || !current.delivery.handoff.exists(_.scope == scope) then
              DraftIO.reject("DIRECTED_REVIEW_SCOPE","requires the exact returned comparison scope from status")
          }
          journal
        }
        case run: DraftRequest.Run =>
          for
            prior <- io {
              if run.mode == RunMode.Deliver then DraftJournal.predecessor(lock)
              else
                lock.fresh()
                None
            }
            id <- io(EngineeringTurn.id("b-"))
            _ <- F.traverse(prior.toList)(s => local.verifyStatus(s))
            selected <- local.select(id, lock.identity, run,prior)
            runtime <- if run.mode != RunMode.DraftOnly then
              io(Invocation.preflight(lock.repo.root)).flatMap(_ => ImplementAuthority.select[F](lock.repo, terminal,prior.flatMap(_.plan.runtime))).map { a =>
                Some(if run.mode == RunMode.Deliver then a.copy(reports = ReportContract.Completion) else a)
              }
            else F.pure(None)
            approval <- io(Option.when(run.mode == RunMode.Deliver)(DeliveryApproval.select(runtime.getOrElse(throw JournalJson.InvalidEvidence("missing runtime")),prior,selected)))
            plan = selected.copy(runtime = runtime, delivery = approval)
            _ <- io(terminal.approve(plan))
            again <- local.select(id, lock.identity, run,prior)
            _ <- F.traverse(prior.toList)(s => local.verifyStatus(s))
            _ <- F.ifThenFail(selected != again)(Diagnostic("DIRECTED_PLAN_CHANGED", "the approved plan changed. Review a new plan"))
            journal <- io {
              terminal.checkStop()
              runtime.foreach { a =>
                Invocation.preflight(lock.repo.root)
                a.verify(lock.repo.root)
              }
              terminal.checkStop()
              approval.foreach(_.verify(plan.engineering))
              DraftJournal.create(lock, plan,prior)
              services.open(lock, plan.id)
            }
          yield journal
      for
        journal <- start
        initial <- io(journal.enter())
        _ <- F.fromEither(initial.historicalHold.map(DraftFailure(_,Some(initial))).toLeft(()))
        result <- (for
          _ <- if initial.delivery.done then F.unit else local.verifyEvidence(initial)
          _ <- io(initial.plan.runtime.filter(_ => !initial.turn.exists(_.sent) && initial.delivery.promotion.isEmpty).foreach(_.verify(lock.repo.root)))
          preparation = new PreparationRun(lock, git, local, journal, terminal)
          result <- initial.plan.runtime match
            case None => preparation.drive(initial)
            case Some(authority) if initial.plan.delivery.nonEmpty =>
              val runner = new DeliveryRun(lock,local,journal,preparation,terminal,authority,services)
              // A completed CAS and a dirty checkout are independent facts.
              // Reconcile an existing promotion intent before checkout return.
              val review = request match
                case DraftRequest.Resume(_,scope) => scope
                case _ => None
              if initial.delivery.promotion.nonEmpty then runner.drive(initial)
              else preparation.drive(initial).flatMap(draft => runner.drive(draft.state,review))
            case Some(authority) =>
              preparation.drive(initial).flatMap(draft =>
                new ImplementRun(lock,local,journal,preparation,terminal,draft.state,authority,services).run())
        yield result).catchAll { error =>
          // Even the final SQLite commit may have succeeded before its
          // acknowledgement was lost. Never guess the recovery position.
          val reason = terminal.reason(error)
          io(journal.stopped(reason)).catchAll { failure =>
            F.fail(DraftFailure(Diagnostic("DIRECTED_STOP_UNCONFIRMED",
              reason.code + " / " + failure.code + ". Stop could not be confirmed. Preserve the journal and inspect status")))
          }.flatMap(now => F.fail(DraftFailure(reason, Some(now))))
        }
      yield result
    }.catchAll {
      case problem: Diagnostic => F.fail(DraftFailure(terminal.reason(problem)))
      case failure: DraftFailure => F.fail(failure)
    }

private final class PreparationRun[F[+_, +_]: IO2: BlockingIO2](
    lock: WriteLock, git: GitRepository[F], local: DraftGit[F], journal: DraftStore, terminal: DraftTerminal
):
  private type Result[A] = F[Diagnostic, A]
  private def io[A](body: => A) = DraftIO[F, A](body)

  // Both entry points use this gate, including retries of a partial write.
  def gate(s: Preparation): Result[DraftObservation] = for
    _ <- io(lock.verify())
    observation <- local.observe(s)
    _ <- io {
      journal.verify(s)
      lock.checkPriorWork()
      terminal.checkStop()
    }
  yield observation

  def write(s: Preparation, args: List[String], input: String = ""): Result[ProcessOutput] =
    writeBytes(s,args,input.getBytes(java.nio.charset.StandardCharsets.UTF_8))

  def writeBytes(s: Preparation,args: List[String],input: Array[Byte],index: Option[Path] = None): Result[ProcessOutput] = io {
    val builder = git.command(lock.repo.root, args)
    index.foreach(path => builder.environment().put("GIT_INDEX_FILE",path.toString))
    for role <- List("AUTHOR", "COMMITTER") do
      s.turn.flatMap(_.clock).foreach(c => builder.environment().put(s"GIT_${role}_DATE", s"@${c.epochMs / 1000L} +0000"))
      builder.environment().put(s"GIT_${role}_NAME", "ForkSync Controller")
      builder.environment().put(s"GIT_${role}_EMAIL", "controller@forksync.invalid")
    lock.verify()
    terminal.checkStop()
    val result = NativeProcess.writeGit(builder, lock.fd, input, () => terminal.checkStop())
    terminal.checkStop()
    if result.stdout.length > 64 * 1024 * 1024 then DraftIO.reject("GIT_OUTPUT_TOO_LARGE", "Git exceeded the capture limit")
    result
  }

  // The draft and series builders never stage into the operator's index.
  // A lost wait may leave a child holding the lock. Only reclaim a private
  // index once every command using it has returned.
  def withIndex[A](s: Preparation, start: String)(use: Path => Result[A]): Result[A] = for
    dir <- io(Files.createTempDirectory(lock.repo.journal, "index-"))
    index = dir.resolve("index")
    read <- writeBytes(s, List("read-tree", start), Array.emptyByteArray, Some(index))
    _ <- F.ifThenFail(read.code != 0)(Diagnostic("GIT_INDEX_FAILED", "cannot prepare a private Git index"))
    result <- use(index)
    _ <- io {
      Files.delete(index)
      Files.delete(dir)
    }
  yield result

  private def restoreAuthority(s: Preparation, merge: MergeEvidence): Result[Option[RestoredAuthority]] =
    local.authorityChanges(s.plan, merge.tree).flatMap {
      case Nil => F.pure(None)
      case paths => withIndex(s, merge.tree) { index =>
        val failed = Diagnostic("GIT_DRAFT_FAILED", "cannot preserve the approved F0 governing files")
        for
          restored <- writeBytes(s, List("restore", "--staged", "--source=" + s.plan.fork, "--") ++ paths, Array.emptyByteArray, Some(index))
          _ <- F.ifThenFail(restored.code != 0)(failed)
          result <- writeBytes(s, List("write-tree"), Array.emptyByteArray, Some(index))
          tree = String(result.stdout, java.nio.charset.StandardCharsets.US_ASCII).stripSuffix("\n")
          _ <- F.ifThenFail(result.code != 0 || !tree.matches(s"[a-f0-9]{${s.plan.fork.length}}"))(failed)
        yield Some(RestoredAuthority(tree, paths))
      }
    }

  // Verify existing direct refs and create missing ones in one Git ref
  // transaction. Never update a ref from any nonempty value.
  private def publish(s: Preparation, refs: Map[String, String], existing: Set[String]): Result[Unit] =
    val p = s.plan
    val source = s"refs/heads/${p.source}"
    val destination = s"refs/heads/${p.destination}"
    val checks = Map(source -> p.fork) ++ Option.when(s.step != Destination)(destination -> p.fork)
    val records = (checks ++ refs).toList.sorted.map { (ref, oid) =>
      val action = if checks.contains(ref) || existing(ref) then "verify" else "create"
      s"$action $ref $oid\n"
    }
    write(s, List("update-ref", "--no-deref", "--stdin"), records.mkString).void

  private def destination(s: Preparation): Result[Unit] = for
    before <- gate(s)
    _ <- if before.destination.isEmpty then publish(s, Map("refs/heads/" + s.plan.destination -> s.plan.fork), Set.empty) else F.unit
    after <- gate(s)
    _ <- F.ifThenFail(!after.destination.contains(s.plan.fork))(
      Diagnostic("DIRECTED_DESTINATION_MOVED", "could not verify creation of the destination at F0"))
  yield ()

  private def compute(s: Preparation): Result[Preparation] =
    val p = s.plan
    for
      _ <- gate(s)
      result <- write(s, List("merge-tree", "--write-tree", "--messages", "-z", "--merge-base=" + p.base, p.endpoint, p.fork))
      merge <- F.fromEither(MergeEvidence.parse(result.stdout, result.code, p.fork.length))
      _ <- local.verifyTree(merge)
      restored <- restoreAuthority(s, merge)
      _ <- gate(s)
      commit <- write(s, List("commit-tree", restored.fold(merge.tree)(_.tree), "-p", p.endpoint, "-m", "ForkSync provisional net-delta draft"))
      id = String(commit.stdout, java.nio.charset.StandardCharsets.US_ASCII).stripSuffix("\n")
      _ <- F.ifThenFail(commit.code != 0 || !id.matches(s"[a-f0-9]{${p.fork.length}}"))(
        Diagnostic("GIT_DRAFT_FAILED", "Git could not create the provisional commit"))
      draft = Provisional(id, merge, Base64.getEncoder.encodeToString(result.stdout), restored)
      _ <- local.verifyCommit(p, draft)
      pinned <- io(journal.pin(s, draft))
    yield pinned

  private def retain(s: Preparation, d: Provisional): Result[Unit] =
    val expected = d.refs(s.plan)
    for
      before <- gate(s)
      _ <- if before.retained == expected then F.unit else publish(s, expected, before.retained.keySet)
      after <- gate(s)
      _ <- F.ifThenFail(after.retained != expected)(Diagnostic("GIT_RETENTION_FAILED", "draft retention is incomplete"))
    yield ()

  private def activate(s: Preparation, d: Provisional): Result[DraftObservation] = for
    before <- gate(s)
    // switch -c fails without checking out an intervening third value.
    // Exact existing refs from interrupted older writers remain recoverable.
    args = List("switch", "--no-guess", "--no-overwrite-ignore") ++
      (if before.work.isEmpty then List("-c", s.plan.work, d.commit) else List(s.plan.work))
    _ <- if before.active then F.unit else write(s, args).void
    _ <- local.verifyEvidence(s)
    after <- gate(s)
    _ <- F.ifThenFail(!after.active)(Diagnostic("GIT_BRANCH_ACTIVATION_INCOMPLETE",
      "Git could not safely switch branches. Check for ignored files in the way and preserve their contents"))
  yield after

  def drive(s: Preparation): Result[PreparedDraft] =
    def advance(current: Preparation) = io(journal.complete(current)).flatMap(drive)
    for
      _ <- io(terminal.progress(s))
      result <- s.step match
        case Destination => destination(s).flatMap(_ => advance(s))
        case Draft =>
          for
            pinned <- if s.draft.isDefined then F.pure(s) else compute(s)
            _ <- retain(pinned, pinned.prepared)
            next <- advance(pinned)
          yield next
        case Activate =>
          for
            observed <- activate(s, s.prepared)
            completed <- io(journal.complete(s))
          yield PreparedDraft(completed, observed)
        case Prepared => gate(s).map(PreparedDraft(s, _))
    yield result
