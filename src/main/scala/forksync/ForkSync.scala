package forksync

import distage.{ModuleDef, TagKK}
import izumi.functional.bio.{BlockingIO2, F, IO2}
import zio.json.ast.Json.Obj

final case class Diagnostic(code: String, message: String, action: Option[String] = None, security: Boolean = false)
    extends RuntimeException(message)
final case class GitError(problem: Diagnostic)
enum SnapshotError:
  case Hold(problem: Diagnostic)
  case Unreadable(kind: String)
  case Unexpected(cause: Throwable)

object SnapshotError:
  // Legacy evidence may be decoded lazily, even while rendering a diagnostic.
  def fromEvidence(error: Throwable): SnapshotError = error match
    case _: JournalJson.InvalidEvidence | _: java.nio.file.InvalidPathException => Unreadable("ValueError")
    case _: java.io.IOException => Unreadable("OSError")
    case other => Unexpected(other)

final case class Status(checkout: String, report: Obj)

final class ForkSync[F[+_, +_]: IO2: BlockingIO2](git: GitRepository[F], journal: Journal[F], observations: Observations[F]):
  def status(checkout: Option[String]): F[GitError | SnapshotError, Status] =
    for
      repo   <- git.open(checkout)
      report <- observe(repo, allowRefresh = true)
    yield Status(checkout.getOrElse(repo.root.toString), report)

  // A controller can acquire, commit and release between two free lock
  // samples. Re-read the decision evidence inside the ownership checks.
  // Never keep a transaction or a lock open across Git or runtime calls.
  private def observe(repo: Checkout, allowRefresh: Boolean): F[GitError | SnapshotError, Obj] =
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
    BlockingIO2[F].syncBlocking(observations.lock(repo.gitDir)).leftMap(SnapshotError.fromEvidence)

  private def inspect(repo: Checkout, snapshot: Snapshot, lock: RepositoryLock): F[GitError | SnapshotError, Obj] =
    val current = snapshot match
      case Snapshot.Missing => F.syncThrowable(StatusReport.beforeBatch(StatusReport.fresh, lock))
      case Snapshot.BeforeBatch(local) => Measurement.report(local, repo, observations, lock, git)
      case Snapshot.Latest(batch) =>
        for
          activity <- observations.activity(repo.journal, batch)
          tip <- git.destination(repo, batch.destination)
          report <- F.syncThrowable(StatusReport.forBatch(batch, tip, lock, activity))
        yield report
    current.flatMap(report => BlockingIO2[F].syncBlocking(StatusReport.withDisk(report, Disk.observe(repo)))).leftMap {
      case problem: Diagnostic => GitError(problem)
      case error => SnapshotError.fromEvidence(error)
    }

object ForkSync:
  def module[F[+_, +_]: TagKK]: ModuleDef = new ModuleDef {
    make[GitRepository[F]]
    make[Journal[F]]
    make[Observations[F]]
    make[ForkSync[F]]
  }
