package forksync.probe

import java.nio.charset.StandardCharsets.UTF_8
import zio.{UIO, ZIO}
import zio.json.*

private[probe] type CommandError = GitError | SnapshotError | CheckError

private[probe] object CliOutput:
  def status(result: Status): String = result.toJson

  def selfCheck(result: CheckResult): String =
    val runtime = if imageCode == "runtime" then "native" else "jvm"
    Report(runtime, result.head, "ok", "ok", "SIGINT", result.childExit).toJson

  def imageCode: String = System.getProperty("org.graalvm.nativeimage.imagecode", "jvm")

  // Keep JSON in UTF-8 even when the terminal uses the C locale.
  def writeLine(line: String): UIO[Unit] = ZIO.succeed {
    System.out.write((line + "\n").getBytes(UTF_8))
    System.out.flush()
  }

  def detail(error: Throwable): String =
    Option(error.getMessage).getOrElse(error.getClass.getName)

  def describe(error: CommandError): String = error match
    case GitError.TimedOut            => "Git timed out"
    case GitError.InvalidHead         => "Git returned an invalid commit ID"
    case GitError.CommandFailed(code) => s"Git could not inspect the checkout (exit $code)"
    case GitError.Io(cause)           => s"Git: ${detail(cause)}"
    case SnapshotError.Symlink        => "Refusing journal symlink"
    case SnapshotError.InvalidFile    => "Invalid journal file"
    case SnapshotError.Sidecar(name)  => s"Use an offline snapshot without SQLite sidecars ($name)"
    case SnapshotError.NullField(col) => s"SQLite snapshot: unexpected NULL in $col"
    case SnapshotError.ReadFailed(e)  => s"SQLite snapshot: ${detail(e)}"
    case CheckError.SnapshotMismatch  => "SQLite snapshot did not preserve the pending prompt"
    case CheckError.Failed(cause)     => s"Self-check: ${detail(cause)}"

  private given JsonCodecConfiguration = JsonCodecConfiguration(fieldNameMapping = SnakeCase, explicitNulls = true)
  private given JsonEncoder[PendingEffect] = DeriveJsonEncoder.gen
  private given JsonEncoder[Batch] = DeriveJsonEncoder.gen
  private given JsonEncoder[Status] = DeriveJsonEncoder.gen

  private final case class Report(runtime: String, head: String, sqlite: String, pty: String, signal: String, childExit: Int)
  private given JsonEncoder[Report] = DeriveJsonEncoder.gen
