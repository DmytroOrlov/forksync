package forksync

import distage.{ModuleDef, TagKK}
import izumi.functional.bio.{BlockingIO2, F, IO2}
import zio.json.ast.Json.Obj

final case class Diagnostic(code: String, message: String, action: Option[String] = None, security: Boolean = false)
final case class GitError(problem: Diagnostic)
enum SnapshotError:
  case Hold(problem: Diagnostic)
  case Unreadable(kind: String)

object SnapshotError:
  // Legacy evidence may be decoded lazily, even while rendering a diagnostic.
  def fromEvidence[F[+_, +_]: IO2](error: Throwable): F[SnapshotError, Nothing] = error match
    case _: JournalJson.InvalidEvidence | _: java.nio.file.InvalidPathException => F.fail(Unreadable("ValueError"))
    case _: java.io.IOException => F.fail(Unreadable("OSError"))
    case defect => F.terminate(defect)

final case class Status(report: Obj, disk: Disk)

private[forksync] trait StatusSource[F[+_,+_]]:
  def open(checkout: Option[String]): F[GitError,Checkout]
  def read(repo: Checkout): F[SnapshotError,Snapshot]
  def lock(repo: Checkout): F[SnapshotError,RepositoryLock]
  def inspect(repo: Checkout,snapshot: Snapshot,lock: RepositoryLock): F[GitError | SnapshotError,Status]

final class ForkSync[F[+_, +_]: IO2](source: StatusSource[F]):
  def status(checkout: Option[String]): F[GitError | SnapshotError, Status] =
    source.open(checkout).flatMap(repo => observe(repo, allowRefresh = true))

  // A controller can acquire, commit and release between two free lock
  // samples. Re-read the decision evidence inside the ownership checks.
  // Never keep a transaction or a lock open across Git or runtime calls.
  private def observe(repo: Checkout, allowRefresh: Boolean): F[GitError | SnapshotError, Status] =
    for
      lock      <- source.lock(repo)
      snapshot  <- source.read(repo)
      report    <- source.inspect(repo, snapshot, lock)
      latest    <- source.read(repo)
      finalLock <- source.lock(repo)
      result    <-
        if snapshot == latest && lock == finalLock then F.pure(report)
        else if allowRefresh && !snapshot.hasDispatchedPrompt then observe(repo, allowRefresh = false)
        else
          val caution = finalLock.warning.getOrElse("keep the checkout exclusive")
          F.fail(SnapshotError.Hold(Diagnostic("DIRECTED_STATUS_CHANGED",
            "directed state or repository ownership changed during observation",
            Some(s"$caution and retry status before taking action"))))
    yield result

private[forksync] final class LocalStatus[F[+_,+_]: IO2: BlockingIO2](
    git: GitRepository[F],journal: Journal[F],observations: Observations[F]) extends StatusSource[F]:
  def open(checkout: Option[String]) = git.open(checkout)
  def read(repo: Checkout) = journal.read(repo)
  def lock(repo: Checkout): F[SnapshotError, RepositoryLock] =
    BlockingIO2[F].syncBlocking(observations.lock(repo.gitDir)).catchAll(SnapshotError.fromEvidence[F])

  def inspect(repo: Checkout, snapshot: Snapshot, lock: RepositoryLock): F[GitError | SnapshotError, Status] =
    val current: F[Diagnostic | Throwable, Obj] = snapshot match
      case Snapshot.Missing => F.syncThrowable(StatusReport.beforeBatch(StatusReport.fresh, lock))
      case Snapshot.BeforeBatch(local) => Measurement.report(local, repo, observations, lock, git)
      case Snapshot.ScalaDraft(state) =>
        val local = new DraftGit(git, repo)
        local.verifyStatus(state).map(observed => DraftCli.report(state, observed, lock)).catchAll { problem =>
          git.destination(repo, state.plan.destination).map(tip => DraftCli.changed(state, tip, lock, problem))
        }
      case Snapshot.Latest(batch) =>
        for
          activity <- observations.activity(repo.journal, batch)
          tip <- git.destination(repo, batch.destination)
          report <- F.syncThrowable(StatusReport.forBatch(batch, tip, lock, activity))
        yield report
    current.flatMap(report => BlockingIO2[F].syncBlocking(Status(report, Disk.observe(repo)))).catchAll {
      case problem: Diagnostic => F.fail(GitError(problem))
      case error: Throwable => SnapshotError.fromEvidence[F](error)
    }

/** Runtime identity and the private directory exist only under the
  * acquired repository lock. Construct clients lazily. Releasing a client
  * never kills a server with a possibly outstanding operation.
  */
private[forksync] class Services[F[+_,+_]: izumi.functional.bio.Async2: BlockingIO2: izumi.functional.bio.Fork2: izumi.functional.bio.Temporal2](
    val admission: Admission[F]):
  def runtime(p: DraftPlan,dir: java.nio.file.Path,terminal: DraftTerminal) = new OpenCode[F](p,dir,terminal)
  def open(lock: WriteLock,id: String): DraftStore = DraftJournal.open(lock,id)
  def capacity(repo: Checkout) = Disk.observe(repo)
  def validation(lock: WriteLock,journal: DraftStore,terminal: DraftTerminal,git: DraftGit[F]) =
    new ValidationRun(lock,journal,terminal,git,this)

object ForkSync:
  def run[A](body: distage.Functoid[zio.Task[A]],overrides: distage.Module = distage.Module.empty): zio.Task[A] =
    distage.Injector[zio.Task]().produceRun(module[zio.IO].overriddenBy(overrides))(body)

  def module[F[+_, +_]: TagKK]: ModuleDef = new ModuleDef {
    make[GitRepository[F]]
    make[Journal[F]]
    make[Observations[F]]
    make[StatusSource[F]].from[LocalStatus[F]]
    make[Admission[F]]
    make[Services[F]]
    make[DraftController[F]]
    make[ForkSync[F]]
  }
