package forksync.probe

import cats.effect.IO
import cats.effect.unsafe.implicits.global
import distage.{Injector, ModuleDef}
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, LinkOption, Path}
import java.util.concurrent.TimeUnit
import org.sqlite.SQLiteConfig
import scala.util.Using
import scala.util.control.NonFatal

trait Repository:
  def head: String
  def commonDir: Path

final class GitRepository extends Repository:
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

  def head: String = read("--verify", "HEAD^{commit}")
  def commonDir: Path = Path.of(read("--path-format=absolute", "--git-common-dir"))

trait Journal:
  def latestJson(commonDir: Path): String

final class SnapshotJournal extends Journal:
  // Read only a projection. Never initialize, migrate or reconcile a journal.
  private val sql =
    """SELECT json_object(
      |  'batch_id', batch_id, 'status', status, 'next_operation', next_operation,
      |  'pending_effect', json((SELECT json_object('effect_id',effect_id,'kind',kind)
      |                          FROM effects WHERE status='pending')))
      |FROM batches ORDER BY rowid DESC LIMIT 1""".stripMargin

  def latestJson(commonDir: Path): String =
    val dir = commonDir.resolve("forksync-directed")
    val db = dir.resolve("state.db")
    require(!Files.isSymbolicLink(dir) && !Files.isSymbolicLink(db), "Refusing journal symlink")
    for suffix <- Seq("-wal", "-shm", "-journal") do
      require(Files.notExists(dir.resolve("state.db" + suffix), LinkOption.NOFOLLOW_LINKS),
        "Use an offline snapshot without SQLite sidecars")
    if Files.notExists(db, LinkOption.NOFOLLOW_LINKS) then return "null"
    require(Files.isRegularFile(db, LinkOption.NOFOLLOW_LINKS), "Invalid journal file")
    val cfg = new SQLiteConfig()
    cfg.setReadOnly(true)
    val url = "jdbc:sqlite:" + db.toUri.toASCIIString + "?mode=ro&immutable=1"
    Using.Manager { use =>
      val conn = use(cfg.createConnection(url))
      val statement = use(conn.createStatement())
      statement.execute("PRAGMA query_only=ON")
      val rows = use(statement.executeQuery(sql))
      if rows.next() then rows.getString(1) else "null"
    }.get

final class Status(repo: Repository, journal: Journal):
  def render(): String =
    val id = repo.head
    require(id.matches("[0-9a-f]{40}|[0-9a-f]{64}"), "Invalid commit ID")
    val batch = journal.latestJson(repo.commonDir)
    s"""{"head":"$id","batch":$batch}"""

object Main:
  private def bindings = new ModuleDef {
    make[Repository].from[GitRepository]
    make[Journal].from[SnapshotJournal]
    make[Status]
  }

  def main(args: Array[String]): Unit =
    args.toList match
      case List("--runtime") =>
        println(System.getProperty("org.graalvm.nativeimage.imagecode", "jvm"))
      case List("directed", "status", "--json") =>
        try
          val result = Injector[IO]().produceGet[Status](bindings)
            .use(status => IO.blocking(status.render())).unsafeRunSync()
          System.out.write((result + "\n").getBytes(UTF_8))
          System.out.flush()
        catch
          case NonFatal(error) =>
            error.printStackTrace(System.err)
            sys.exit(2)
      case _ =>
        System.err.println("Usage: forksync-probe directed status --json | --runtime")
        sys.exit(64)
