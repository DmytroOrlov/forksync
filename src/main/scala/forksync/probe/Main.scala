package forksync.probe

import distage.Injector
import zio.{Console, ExitCode, IO, Task, ZIO, ZIOAppDefault}

object Main extends ZIOAppDefault:
  def run =
    val result = for
      args <- getArgs
      line <- dispatch(args.toList)
    yield line

    result.foldZIO(
      error => Console.printLineError(error.message).orDie *> exit(ExitCode(error.code)),
      CliOutput.writeLine
    )

  private def dispatch(args: List[String]): IO[CliError, String] = args match
    case List("directed", "status", "--json") => execute(_.status.map(CliOutput.status))
    case List("self-check", "--json")         => execute(_.selfCheck.map(CliOutput.selfCheck))
    case List("--runtime")                    => ZIO.succeed(CliOutput.imageCode)
    case List("--help")                       => ZIO.succeed(usage)
    case _                                    => ZIO.fail(CliError(usage, 64))

  private val usage = "Usage: forksync-probe directed status --json | self-check --json | --runtime"
  private final case class CliError(message: String, code: Int = 2)

  private def execute(command: ForkSync[IO] => IO[CommandError, String]): IO[CliError, String] =
    // distage provisions in Task. Keep command errors separate from wiring failures.
    Injector[Task]().produceRun(ForkSync.module[IO]) { (app: ForkSync[IO]) =>
      command(app).mapError(e => CliError(CliOutput.describe(e))).either
    }.mapError(e => CliError(s"distage: ${CliOutput.detail(e)}")).absolve
