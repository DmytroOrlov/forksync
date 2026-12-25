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

final class ForkSync[F[+_, +_]: IO2: BlockingIO2](git: GitRepository[F], journal: Journal[F], observations: Observations[F]):
  def status(checkout: Option[String]): F[GitError | SnapshotError, Status] =
    git.open(checkout).flatMap(repo => observe(repo, allowRefresh = true))

  // A controller can acquire, commit and release between two free lock
  // samples. Re-read the decision evidence inside the ownership checks.
  // Never keep a transaction or a lock open across Git or runtime calls.
  private def observe(repo: Checkout, allowRefresh: Boolean): F[GitError | SnapshotError, Status] =
    for
      lock      <- readLock(repo)
      snapshot  <- journal.read(repo)
      report    <- inspect(repo, snapshot, lock)
      latest    <- journal.read(repo)
      finalLock <- readLock(repo)
      result    <-
        if snapshot == latest && lock == finalLock then F.pure(report)
        else if allowRefresh && !snapshot.hasDispatchedPrompt then observe(repo, allowRefresh = false)
        else
          val caution = finalLock.warning.getOrElse("keep the checkout exclusive")
          F.fail(SnapshotError.Hold(Diagnostic("DIRECTED_STATUS_CHANGED",
            "directed state or repository ownership changed during observation",
            Some(s"$caution and retry status before taking action"))))
    yield result

  private def readLock(repo: Checkout): F[SnapshotError, RepositoryLock] =
    BlockingIO2[F].syncBlocking(observations.lock(repo.gitDir)).catchAll(SnapshotError.fromEvidence[F])

  private def inspect(repo: Checkout, snapshot: Snapshot, lock: RepositoryLock): F[GitError | SnapshotError, Status] =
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

object ForkSync:
  def module[F[+_, +_]: TagKK]: ModuleDef = new ModuleDef {
    make[GitRepository[F]]
    make[Journal[F]]
    make[Observations[F]]
    make[DraftController[F]]
    make[ForkSync[F]]
  }
