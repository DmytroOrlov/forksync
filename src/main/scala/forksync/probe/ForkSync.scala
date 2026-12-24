package forksync.probe

import distage.{ModuleDef, TagKK}
import izumi.functional.bio.Monad2
import java.nio.file.Path

sealed abstract class Failure(operation: String, cause: Throwable)
  extends Exception(s"$operation: ${cause.getMessage}", cause)

object Failure:
  final case class Git(error: Throwable) extends Failure("Git", error)
  final case class Snapshot(error: Throwable) extends Failure("SQLite snapshot", error)
  final case class Check(error: Throwable) extends Failure("Self-check", error)

final case class PendingEffect(effectId: String, kind: String)
final case class Batch(batchId: String, status: String, nextOperation: String, pendingEffect: Option[PendingEffect])
final case class Status(head: String, batch: Option[Batch])

trait Repository[F[_, _]]:
  def head: F[Failure.Git, String]
  def commonDir: F[Failure.Git, Path]

trait Journal[F[_, _]]:
  def latest(commonDir: Path): F[Failure.Snapshot, Option[Batch]]

final class ForkSync[F[+_, +_]: Monad2](repo: Repository[F], journal: Journal[F], check: LocalCheck[F]):
  def status: F[Failure, Status] =
    for
      id    <- repo.head
      dir   <- repo.commonDir
      batch <- journal.latest(dir)
    yield Status(id, batch)

  def selfCheck: F[Failure, CheckResult] =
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
