package forksync.probe

import izumi.functional.bio.{BlockingIO2, Error2}
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, LinkOption, Path}
import java.util.concurrent.TimeUnit
import org.sqlite.SQLiteConfig
import scala.util.Using

final class GitRepository[F[+_, +_]: Error2: BlockingIO2] extends Repository[F]:
  private def git[A](op: => A): F[Failure.Git, A] =
    BlockingIO2[F].syncInterruptibleBlocking(op).leftMap(Failure.Git.apply)

  private def read(args: String*): String =
    val command = Seq("git", "--no-optional-locks", "--no-replace-objects", "rev-parse") ++ args
    val proc = new ProcessBuilder(command*).redirectError(ProcessBuilder.Redirect.INHERIT).start()
    try
      proc.getOutputStream.close()
      // Only a single object ID or a single directory name can be returned here.
      if !proc.waitFor(10, TimeUnit.SECONDS) then throw new IllegalStateException("Git timed out")
      if proc.exitValue() != 0 then throw new IllegalStateException("Cannot inspect Git checkout")
      new String(proc.getInputStream.readAllBytes(), UTF_8).stripSuffix("\n")
    finally
      if proc.isAlive then proc.destroyForcibly()
      proc.getInputStream.close()

  def head: F[Failure.Git, String] = git {
    val id = read("--verify", "HEAD^{commit}")
    require(id.matches("[0-9a-f]{40}|[0-9a-f]{64}"), "Invalid commit ID")
    id
  }

  def commonDir: F[Failure.Git, Path] = git {
    Path.of(read("--path-format=absolute", "--git-common-dir"))
  }

final class SnapshotJournal[F[+_, +_]: Error2: BlockingIO2] extends Journal[F]:
  // Never initialize, migrate or reconcile a journal.
  private val sql =
    """SELECT b.batch_id, b.status, b.next_operation, e.effect_id, e.kind
      |FROM batches b LEFT JOIN effects e ON e.batch_id=b.batch_id AND e.status='pending'
      |ORDER BY b.rowid DESC LIMIT 1""".stripMargin

  def latest(commonDir: Path): F[Failure.Snapshot, Option[Batch]] =
    BlockingIO2[F].syncBlocking(read(commonDir)).leftMap(Failure.Snapshot.apply)

  private def read(commonDir: Path): Option[Batch] =
    val dir = commonDir.resolve("forksync-directed")
    val db = dir.resolve("state.db")
    require(!Files.isSymbolicLink(dir) && !Files.isSymbolicLink(db), "Refusing journal symlink")
    for suffix <- Seq("-wal", "-shm", "-journal") do
      require(Files.notExists(dir.resolve("state.db" + suffix), LinkOption.NOFOLLOW_LINKS),
        "Use an offline snapshot without SQLite sidecars")
    if Files.notExists(db, LinkOption.NOFOLLOW_LINKS) then return None
    require(Files.isRegularFile(db, LinkOption.NOFOLLOW_LINKS), "Invalid journal file")
    val cfg = new SQLiteConfig()
    cfg.setReadOnly(true)
    val url = "jdbc:sqlite:" + db.toUri.toASCIIString + "?mode=ro&immutable=1"
    Using.Manager { use =>
      val conn = use(cfg.createConnection(url))
      val statement = use(conn.createStatement())
      statement.execute("PRAGMA query_only=ON")
      val rows = use(statement.executeQuery(sql))
      if !rows.next() then None
      else
        val pending = Option(rows.getString(4)).map(id => PendingEffect(id, rows.getString(5)))
        Some(Batch(rows.getString(1), rows.getString(2), rows.getString(3), pending))
    }.get
