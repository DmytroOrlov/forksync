package forksync.probe

import distage.{ModuleDef, TagKK}
import izumi.functional.bio.Monad2
import java.nio.file.Path

enum GitError:
  case TimedOut, InvalidHead
  case CommandFailed(exitCode: Int)
  case Io(cause: Throwable)

enum SnapshotError:
  case Symlink, InvalidFile
  case Sidecar(name: String)
  case NullField(column: String)
  case ReadFailed(cause: Throwable)

enum CheckError:
  case SnapshotMismatch
  case Failed(cause: Throwable)

final case class PendingEffect(effectId: String, kind: String)
final case class Batch(batchId: String, status: String, nextOperation: String, pendingEffect: Option[PendingEffect])
final case class Status(head: String, batch: Option[Batch])

trait Repository[F[_, _]]:
  def head: F[GitError, String]
  def commonDir: F[GitError, Path]

trait Journal[F[_, _]]:
  def latest(commonDir: Path): F[SnapshotError, Option[Batch]]

final class ForkSync[F[+_, +_]: Monad2](repo: Repository[F], journal: Journal[F], check: LocalCheck[F]):
  def status: F[GitError | SnapshotError, Status] =
    for
      id    <- repo.head
      dir   <- repo.commonDir
      batch <- journal.latest(dir)
    yield Status(id, batch)

  def selfCheck: F[GitError | SnapshotError | CheckError, CheckResult] =
    for
      id   <- repo.head
      code <- check.run
    yield CheckResult(id, code)

final case class CheckResult(head: String, childExit: Int)

object ForkSync:
  def module[F[+_, +_]: TagKK]: ModuleDef = new ModuleDef {
    make[Repository[F]].from[GitRepository[F]]
    make[Journal[F]].from[SnapshotJournal[F]]
    make[LocalCheck[F]]
    make[ForkSync[F]]
  }
