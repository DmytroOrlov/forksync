package forksync.probe

import izumi.functional.bio.{BlockingIO2, Error2, F}
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, LinkOption, Path}
import java.util.concurrent.TimeUnit
import org.sqlite.SQLiteConfig
import scala.util.Using

final class GitRepository[F[+_, +_]: Error2: BlockingIO2] extends Repository[F]:
  private def git(args: String*): F[GitError, String] =
    for
      result <- BlockingIO2[F].syncInterruptibleBlocking(read(args*)).leftMap(GitError.Io.apply)
      output <- F.fromEither(result)
    yield output

  private def read(args: String*): Either[GitError, String] =
    val command = Seq("git", "--no-optional-locks", "--no-replace-objects", "rev-parse") ++ args
    val proc = new ProcessBuilder(command*).redirectError(ProcessBuilder.Redirect.INHERIT).start()
    try
      proc.getOutputStream.close()
      // Only a single object ID or a single directory name can be returned here.
      if !proc.waitFor(10, TimeUnit.SECONDS) then Left(GitError.TimedOut)
      else if proc.exitValue() != 0 then Left(GitError.CommandFailed(proc.exitValue()))
      else Right(new String(proc.getInputStream.readAllBytes(), UTF_8).stripSuffix("\n"))
    finally
      if proc.isAlive then proc.destroyForcibly()
      proc.getInputStream.close()

  def head: F[GitError, String] =
    for
      id <- git("--verify", "HEAD^{commit}")
      _  <- F.ifThenFail(!id.matches("[0-9a-f]{40}|[0-9a-f]{64}"))(GitError.InvalidHead)
    yield id

  def commonDir: F[GitError, Path] =
    for
      path <- git("--path-format=absolute", "--git-common-dir")
      dir  <- F.fromAttempt(Path.of(path)).leftMap(GitError.Io.apply)
    yield dir

final class SnapshotJournal[F[+_, +_]: Error2: BlockingIO2] extends Journal[F]:
  // Never initialize, migrate or reconcile a journal.
  private val sql =
    """SELECT b.batch_id, b.status, b.next_operation, e.effect_id, e.kind,
      |       e.batch_id IS NOT NULL AS has_pending
      |FROM batches b LEFT JOIN effects e ON e.batch_id=b.batch_id AND e.status='pending'
      |ORDER BY b.rowid DESC LIMIT 1""".stripMargin

  def latest(commonDir: Path): F[SnapshotError, Option[Batch]] =
    for
      result <- BlockingIO2[F].syncBlocking(read(commonDir)).leftMap(SnapshotError.ReadFailed.apply)
      batch  <- F.fromEither(result)
    yield batch

  private def read(commonDir: Path): Either[SnapshotError, Option[Batch]] =
    val dir = commonDir.resolve("forksync-directed")
    val db = dir.resolve("state.db")
    if Files.isSymbolicLink(dir) || Files.isSymbolicLink(db) then return Left(SnapshotError.Symlink)
    val sidecars = List("state.db-wal", "state.db-shm", "state.db-journal")
    sidecars.find(name => !Files.notExists(dir.resolve(name), LinkOption.NOFOLLOW_LINKS)) match
      case Some(name) => Left(SnapshotError.Sidecar(name))
      case None if Files.notExists(db, LinkOption.NOFOLLOW_LINKS) => Right(None)
      case None if !Files.isRegularFile(db, LinkOption.NOFOLLOW_LINKS) => Left(SnapshotError.InvalidFile)
      case None => query(db)

  private def query(db: Path): Either[SnapshotError, Option[Batch]] =
    val cfg = new SQLiteConfig()
    cfg.setReadOnly(true)
    val url = "jdbc:sqlite:" + db.toUri.toASCIIString + "?mode=ro&immutable=1"
    Using.Manager { use =>
      val conn = use(cfg.createConnection(url))
      val statement = use(conn.createStatement())
      statement.execute("PRAGMA query_only=ON")
      val rows = use(statement.executeQuery(sql))
      def required(column: String): Either[SnapshotError, String] =
        Option(rows.getString(column)).toRight(SnapshotError.NullField(column))

      // Only an unmatched LEFT JOIN means there is no pending effect.
      def pending: Either[SnapshotError, Option[PendingEffect]] =
        if !rows.getBoolean("has_pending") then Right(None)
        else
          for
            id   <- required("effect_id")
            kind <- required("kind")
          yield Some(PendingEffect(id, kind))

      if !rows.next() then Right(None)
      else
        for
          id        <- required("batch_id")
          status    <- required("status")
          operation <- required("next_operation")
          effect    <- pending
        yield Some(Batch(id, status, operation, effect))
    }.get
