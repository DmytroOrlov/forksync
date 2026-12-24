package forksync.probe

import distage.Injector
import java.nio.charset.StandardCharsets.UTF_8
import zio.{ExitCode, IO, Task, ZIO, ZIOAppDefault}
import zio.json.*

object Main extends ZIOAppDefault:
  private val usage = "Usage: forksync-probe directed status --json | self-check --json | --runtime"

  private given JsonCodecConfiguration = JsonCodecConfiguration(fieldNameMapping = SnakeCase, explicitNulls = true)
  private given JsonEncoder[PendingEffect] = DeriveJsonEncoder.gen
  private given JsonEncoder[Batch] = DeriveJsonEncoder.gen
  private given JsonEncoder[Status] = DeriveJsonEncoder.gen

  private final case class Report(runtime: String, head: String, sqlite: String, pty: String, signal: String, childExit: Int)
  private given JsonEncoder[Report] = DeriveJsonEncoder.gen

  private def imageCode: String = System.getProperty("org.graalvm.nativeimage.imagecode", "jvm")

  private def report(result: CheckResult): String =
    val runtime = if imageCode == "runtime" then "native" else "jvm"
    Report(runtime, result.head, "ok", "ok", "SIGINT", result.childExit).toJson

  private type CommandError = GitError | SnapshotError | CheckError
  private final case class CliError(message: String, code: Int = 2)

  private def detail(error: Throwable): String =
    Option(error.getMessage).getOrElse(error.getClass.getName)

  private def describe(error: CommandError): String = error match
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

  private def execute(command: ForkSync[IO] => IO[CommandError, String]): IO[CliError, String] =
    // distage provisions in Task. Keep command errors separate from wiring failures.
    Injector[Task]().produceRun(ForkSync.module[IO]) { (app: ForkSync[IO]) =>
      command(app).mapError(e => CliError(describe(e))).either
    }.mapError(e => CliError(s"distage: ${detail(e)}")).absolve

  private def dispatch(args: List[String]): IO[CliError, String] = args match
    case List("directed", "status", "--json") => execute(_.status.map(_.toJson))
    case List("self-check", "--json")         => execute(_.selfCheck.map(report))
    case List("--runtime")                    => ZIO.succeed(imageCode)
    case List("--help")                       => ZIO.succeed(usage)
    case _                                    => ZIO.fail(CliError(usage, 64))

  def run = getArgs.flatMap(args => dispatch(args.toList)).foldZIO(
    error => ZIO.succeed(System.err.println(error.message)) *> exit(ExitCode(error.code)),
    line => ZIO.succeed {
      System.out.write((line + "\n").getBytes(UTF_8))
      System.out.flush()
    }
  )
