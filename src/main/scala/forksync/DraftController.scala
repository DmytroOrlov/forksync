package forksync

import izumi.functional.bio.{BlockingIO2, F, IO2}
import java.util.{Base64, UUID}
import DraftStep.*

final case class DraftFailure(problem: Diagnostic, current: Option[Preparation] = None)
final case class PreparedDraft(state: Preparation, checkout: DraftObservation)

final class DraftController[F[+_, +_]: IO2: BlockingIO2](git: GitRepository[F]):
  private def io[A](body: => A) = DraftIO[F, A](body)

  def prepare(request: DraftRequest, checkout: Option[String], terminal: DraftTerminal): F[DraftFailure, PreparedDraft] =
    val acquire = for
      repo <- git.open(checkout).catchAll(e => F.fail(e.problem))
      lock <- io(WriteLock.acquire(repo))
    yield lock
    F.bracket(acquire)(lock => F.orTerminate(BlockingIO2[F].syncBlocking(NativeProcess.release(lock.fd)))) { lock =>
      val local = new DraftGit(git, lock.repo)
      val start = request match
        case DraftRequest.Resume(id) => io(DraftJournal.open(lock, id))
        case run: DraftRequest.Run =>
          for
            id <- io {
              lock.fresh()
              "b-" + UUID.randomUUID().toString.replace("-", "")
            }
            plan <- local.select(id, lock.identity, run)
            _ <- io(terminal.approve(plan))
            again <- local.select(id, lock.identity, run)
            _ <- F.ifThenFail(plan != again)(Diagnostic("DIRECTED_PLAN_CHANGED", "the approved plan changed. Review a new plan"))
            journal <- io {
              terminal.checkStop()
              DraftJournal.create(lock, plan)
              DraftJournal.open(lock, plan.id)
            }
          yield journal
      for
        journal <- start
        initial <- io(journal.current())
        result <- (for
          _ <- local.verifyPlan(initial.plan)
          activated <- new PreparationRun(lock, git, local, journal, terminal).drive(initial)
        yield activated).catchAll { error =>
          // Even the final SQLite commit may have succeeded before its
          // acknowledgement was lost. Never guess the recovery position.
          val reason = terminal.reason(error)
          io(journal.stopped(reason)).catchAll(_ => F.pure(initial)).flatMap(now => F.fail(DraftFailure(reason, Some(now))))
        }
      yield result
    }.catchAll {
      case problem: Diagnostic => F.fail(DraftFailure(terminal.reason(problem)))
      case failure: DraftFailure => F.fail(failure)
    }

private final class PreparationRun[F[+_, +_]: IO2: BlockingIO2](
    lock: WriteLock, git: GitRepository[F], local: DraftGit[F], journal: DraftJournal, terminal: DraftTerminal
):
  private type Result[A] = F[Diagnostic, A]
  private def io[A](body: => A) = DraftIO[F, A](body)

  // Both entry points use this gate, including retries of a partial write.
  private def gate(s: Preparation): Result[DraftObservation] = for
    _ <- io(lock.verify())
    observation <- local.observe(s)
    _ <- io {
      journal.verify(s)
      lock.checkPriorWork()
      terminal.checkStop()
    }
  yield observation

  private def write(s: Preparation, args: List[String], input: String = ""): Result[ProcessOutput] = io {
    val builder = git.command(lock.repo.root, args)
    for role <- List("AUTHOR", "COMMITTER") do
      builder.environment().put(s"GIT_${role}_NAME", "ForkSync Controller")
      builder.environment().put(s"GIT_${role}_EMAIL", "controller@forksync.invalid")
    lock.verify()
    terminal.checkStop()
    val result = NativeProcess.writeGit(builder, lock.fd, input)
    terminal.checkStop()
    if result.stdout.length > 64 * 1024 * 1024 then DraftIO.reject("GIT_OUTPUT_TOO_LARGE", "Git exceeded the capture limit")
    result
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
      _ <- gate(s)
      commit <- write(s, List("commit-tree", merge.tree, "-p", p.endpoint, "-m", "ForkSync provisional net-delta draft"))
      id = String(commit.stdout, java.nio.charset.StandardCharsets.US_ASCII).stripSuffix("\n")
      _ <- F.ifThenFail(commit.code != 0 || !id.matches(s"[a-f0-9]{${p.fork.length}}"))(
        Diagnostic("GIT_DRAFT_FAILED", "Git could not create the provisional commit"))
      draft = Provisional(id, merge, Base64.getEncoder.encodeToString(result.stdout))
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
    ready <- if before.work.isDefined then F.pure(before) else
      publish(s, Map("refs/heads/" + s.plan.work -> d.commit), Set.empty).flatMap(_ => gate(s))
    _ <- F.ifThenFail(!ready.work.contains(d.commit))(Diagnostic("GIT_BRANCH_CONFLICT", "cannot verify the assigned work branch"))
    after <- if ready.active then F.pure(ready) else
      write(s, List("switch", "--no-guess", "--no-overwrite-ignore", s.plan.work)).flatMap(_ => gate(s))
    _ <- F.ifThenFail(!after.active)(Diagnostic("GIT_BRANCH_ACTIVATION_INCOMPLETE",
      "Git could not safely switch branches. Check for ignored files in the way and preserve their contents"))
    _ <- local.verifyTree(d.merge)
    _ <- local.verifyCommit(s.plan, d)
  yield after

  def drive(s: Preparation): Result[PreparedDraft] =
    def advance(current: Preparation) = io(journal.complete(current)).flatMap(drive)
    for
      _ <- io(terminal.progress(s))
      _ <- s.draft match
        case None => F.unit
        case Some(d) => local.verifyTree(d.merge).flatMap(_ => local.verifyCommit(s.plan, d))
      result <- s.step match
        case Destination => destination(s).flatMap(_ => advance(s))
        case Draft =>
          for
            pinned <- if s.draft.isDefined then F.pure(s) else compute(s)
            _ <- retain(pinned, pinned.draft.get)
            next <- advance(pinned)
          yield next
        case Activate =>
          for
            observed <- activate(s, s.draft.get)
            completed <- io(journal.complete(s))
          yield PreparedDraft(completed, observed)
        case Prepared => gate(s).map(PreparedDraft(s, _))
    yield result
