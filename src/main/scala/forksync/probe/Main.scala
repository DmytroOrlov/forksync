package forksync.probe

import distage.Injector
import java.nio.charset.StandardCharsets.UTF_8
import zio.{ExitCode, IO, Task, UIO, ZIO, ZIOAppDefault}

object Main extends ZIOAppDefault:
  def run =
    for
      args <- getArgs
      output <- dispatch(args.toList)
      _ <- ZIO.succeed {
        output.stderr.foreach(line => System.err.write((line + "\n").getBytes(UTF_8)))
        System.err.flush()
        output.stdout.foreach(line => System.out.write((line + "\n").getBytes(UTF_8)))
        System.out.flush()
      }
      _ <- ZIO.when(output.code != 0)(exit(ExitCode(output.code)))
    yield ()

  private[probe] def dispatch(args: List[String]): UIO[CliOutput] = args match
    case "directed" :: "status" :: flags =>
      StatusOptions.parse(flags) match
        case Left(output) => ZIO.succeed(output)
        case Right(options) => execute(options.run)
    case List("self-check", "--json") => execute(_.selfCheck.fold(
      error => CliOutput.error(s"Self-check: $error"), CliOutput.selfCheck))
    case List("--runtime") => ZIO.succeed(CliOutput.line(System.getProperty("org.graalvm.nativeimage.imagecode", "jvm")))
    case List("--help") => ZIO.succeed(CliOutput.line(usage))
    case _ => ZIO.succeed(CliOutput.error(usage, 64))

  private val usage = "Usage: forksync-probe directed status [--checkout CHECKOUT] [--json] | self-check --json | --runtime"

  private def execute(command: ForkSync[IO] => UIO[CliOutput]): UIO[CliOutput] =
    Injector[Task]().produceRun(ForkSync.module[IO]) { (app: ForkSync[IO]) =>
      command(app)
    }.catchAll(e => ZIO.succeed(CliOutput.error(s"distage: ${e.getMessage}")))

private[probe] final case class StatusOptions(checkout: Option[String] = None, json: Boolean = false):
  def run(app: ForkSync[IO]): UIO[CliOutput] =
    // Malformed retained evidence can also fail while formatting human notes.
    val output = for
      result <- app.status(checkout)
      rendered <- ZIO.attempt(CliOutput.status(result, json)).mapError(_ => SnapshotError.Unreadable("ValueError"))
    yield rendered
    output.catchAll(error => ZIO.succeed(CliOutput.failure(error, json)))

private object StatusOptions:
  private val usage = "usage: forksync directed status [-h] [--checkout CHECKOUT] [--json]"
  private val help = usage + """

options:
  -h, --help           show this help message and exit
  --checkout CHECKOUT  repository checkout (default: current Git checkout
                       root)
  --json"""

  def parse(args: List[String]): Either[CliOutput, StatusOptions] =
    def invalid(msg: String) = Left(CliOutput.error(s"$usage\nforksync directed status: error: $msg"))
    def loop(rest: List[String], options: StatusOptions, unknown: List[String]): Either[CliOutput, StatusOptions] = rest match
      case Nil if unknown.isEmpty => Right(options)
      case Nil => Left(CliOutput.error("usage: forksync [-h]\n                {onboard,run,status,interrupt,resume,recover,directed} ...\n" +
        "forksync: error: unrecognized arguments: " + unknown.reverse.mkString(" ")))
      case flag :: tail =>
        val key = flag.takeWhile(_ != '=')
        val value = Option.when(flag.contains('='))(flag.drop(key.length + 1))
        def matches(name: String) = key.length > 2 && name.startsWith(key)
        if flag == "-h" || matches("--help") && value.isEmpty then Left(CliOutput.line(help))
        else if matches("--json") || matches("--help") then
          if value.nonEmpty then invalid(s"argument ${if matches("--json") then "--json" else "-h/--help"}: ignored explicit argument '${value.get}'")
          else loop(tail, options.copy(json = true), unknown)
        else if matches("--checkout") then
          val path = value.orElse(tail.headOption.filter(s => !s.startsWith("-") || s == "-" || s.matches("-[0-9]+")))
          if path.isEmpty then invalid("argument --checkout: expected one argument")
          else loop(if value.isDefined then tail else tail.drop(1), options.copy(checkout = path), unknown)
        else loop(tail, options, flag :: unknown)
    loop(args, StatusOptions(), Nil)
