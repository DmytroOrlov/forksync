package forksync.probe

import izumi.functional.bio.{BlockingIO2, F, IO2}
import java.nio.file.{Files, Path}
import java.util.concurrent.TimeUnit
import org.sqlite.SQLiteConfig
import zio.json.ast.Json.*
import scala.concurrent.duration.*
import scala.jdk.CollectionConverters.*
import scala.util.Using

final class LocalCheck[F[+_, +_]: IO2: BlockingIO2](journal: Journal[F]):
  private def blocking[A](op: => A): F[CheckError, A] =
    BlockingIO2[F].syncBlocking(op).leftMap(CheckError.Failed.apply)

  private def cleanup(root: Path): F[Nothing, Unit] =
    BlockingIO2[F].syncBlocking {
      Using.resource(Files.walk(root)) { paths =>
        paths.iterator().asScala.toList.reverse.foreach(path => Files.deleteIfExists(path))
      }
    }.orTerminate

  def run: F[SnapshotError | CheckError, Int] =
    val temporaryDir = blocking(Files.createTempDirectory("forksync-probe-"))
    F.bracket[SnapshotError | CheckError, Path, Int](temporaryDir)(cleanup) { root =>
      for
        _      <- blocking(writeFixture(root))
        actual <- journal.read(root)
        _      <- F.ifThenFail(actual != expected)(CheckError.SnapshotMismatch)
        code   <- BlockingIO2[F].syncInterruptibleBlocking(interruptTerminal(root)).leftMap(CheckError.Failed.apply)
      yield code
    }

  private val authority = Obj("config" -> Obj("destination_branch" -> Str("maintenance")))
  private val details = Obj("turns" -> Arr(), "checkpoints" -> Arr())
  private val prompt = Obj("sent" -> Bool(false))
  private val expected = Snapshot.Latest(Batch("fixture", BatchState.Hold, "implement", authority, details, None,
    Some(Pending("e1", Num(1.0), Effect.Prompt(false, prompt)))))

  // Close the fixture writer before reopening through the same reader as status.
  private def writeFixture(root: Path): Unit =
    val db = Files.createDirectory(root.resolve("forksync-directed")).resolve("state.db")
    Using.Manager { use =>
      val conn = use(new SQLiteConfig().createConnection("jdbc:sqlite:" + db.toUri.toASCIIString))
      val sql = use(conn.createStatement())
      sql.executeUpdate(s"""CREATE TABLE batches AS SELECT 'fixture' AS batch_id, 'project' AS project_id,
        'hold' AS status, 'implement' AS next_operation, '$authority' AS authority_json,
        '${JournalJson.identityHash(authority)}' AS authority_sha256, '$details' AS details_json""")
      sql.executeUpdate("CREATE TABLE accepted_state(project_id TEXT, value_json TEXT)")
      sql.executeUpdate(s"""CREATE TABLE effects AS SELECT 'e1' AS effect_id, 'fixture' AS batch_id,
        'prompt' AS kind, 'pending' AS status, '$prompt' AS intent_json, 1.0 AS created_at""")
    }.get

  // The terminal driver converts ETX into SIGINT for the foreground shell.
  // Never send a host signal to a PID learned from terminal output.
  private val child =
    """test -t 0 && test -t 1 || exit 10
      |stty -echo isig intr '^C' || exit 11
      |trap 'echo INTERRUPTED; exit 42' INT
      |echo READY $$
      |read -r line
      |exit 12""".stripMargin

  private def interruptTerminal(root: Path): Int =
    val argv = System.getProperty("os.name") match
      case "Mac OS X" | "Darwin" => List("/usr/bin/script", "-q", "/dev/null", "/bin/sh", "-c", child)
      case "Linux" => List("/usr/bin/script", "-q", "-e", "-c", child, "/dev/null")
      case os => throw new UnsupportedOperationException(s"No PTY check for $os")
    val output = root.resolve("terminal.log")
    val builder = new ProcessBuilder(argv*).directory(root.toFile)
      .redirectErrorStream(true).redirectOutput(output.toFile)
    val env = builder.environment()
    env.clear()
    env.put("PATH", "/usr/bin:/bin")
    env.put("SHELL", "/bin/sh")
    env.put("LC_ALL", "C")
    val proc = builder.start()
    try
      val deadline = 5.seconds.fromNow
      val ready = """READY ([0-9]+)\r?\n""".r
      def readPid: Option[Long] =
        for
          readyLine <- ready.findFirstMatchIn(Files.readString(output))
          digits    <- Option(readyLine.group(1))
          pid       <- digits.toLongOption
        yield pid

      var pid = readPid
      while pid.isEmpty && proc.isAlive && deadline.hasTimeLeft() do
        Thread.sleep(10)
        pid = readPid
      val shell = ProcessHandle.of(pid.getOrElse {
        throw new IllegalStateException(s"PTY did not become ready: ${Files.readString(output)}")
      }).orElseThrow()
      require(shell.parent().orElseThrow().pid() == proc.pid(), "Unexpected PTY process parent")
      val input = proc.getOutputStream
      input.write(3)
      input.flush()
      require(proc.waitFor(5, TimeUnit.SECONDS), "PTY did not stop after Ctrl+C")
      val code = proc.exitValue()
      val transcript = Files.readString(output)
      require(code == 42 && transcript.linesIterator.contains("INTERRUPTED"),
        s"Missing SIGINT acknowledgement (exit $code): $transcript")
      require(!shell.isAlive, "PTY shell still running")
      code
    finally
      // Closing stdin lets a blocked read finish. Only escalate our own child.
      try proc.getOutputStream.close()
      finally
        if proc.isAlive && !proc.waitFor(1, TimeUnit.SECONDS) then
          proc.destroyForcibly()
          require(proc.waitFor(2, TimeUnit.SECONDS), "Could not reap script")
