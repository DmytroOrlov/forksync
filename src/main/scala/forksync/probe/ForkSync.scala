package forksync.probe

import distage.{ModuleDef, TagKK}
import izumi.functional.bio.{BlockingIO2, Error2}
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

enum CheckError:
  case SnapshotMismatch
  case Failed(cause: Throwable)

final case class CheckResult(head: String, childExit: Int)
final case class Status(checkout: String, report: Obj)

final class ForkSync[F[+_, +_]: Error2: BlockingIO2](git: GitRepository[F], journal: Journal[F],
                                                   observations: Observations, check: LocalCheck[F]):
  def status(checkout: Option[String]): F[GitError | SnapshotError, Status] =
    for
      repo     <- git.open(checkout)
      snapshot <- journal.read(repo.gitDir)
      report   <- BlockingIO2[F].syncInterruptibleBlocking {
        def lock = observations.lock(repo.gitDir)
        val current = snapshot match
          case Snapshot.Missing => StatusReport.beforeBatch(StatusReport.fresh, lock)
          case Snapshot.BeforeBatch(local) =>
            Measurement.report(local, repo, observations, lock)
          case Snapshot.Latest(batch) =>
            val activity = observations.activity(repo.journal, batch)
            val tip = repo.destination(batch.destination)
            StatusReport.forBatch(batch, tip, lock, activity)
        StatusReport.withDisk(current, Disk.observe(repo))
      }.leftMap {
        case problem: Diagnostic => GitError(problem)
        case error => SnapshotError.fromEvidence(error)
      }
    yield Status(checkout.getOrElse(repo.root.toString), report)

  def selfCheck: F[GitError | SnapshotError | CheckError, CheckResult] =
    for
      id   <- git.head
      code <- check.run
    yield CheckResult(id, code)

object ForkSync:
  def module[F[+_, +_]: TagKK]: ModuleDef = new ModuleDef {
    make[GitRepository[F]]
    make[Journal[F]].from[SnapshotJournal[F]]
    make[Observations]
    make[LocalCheck[F]]
    make[ForkSync[F]]
  }
