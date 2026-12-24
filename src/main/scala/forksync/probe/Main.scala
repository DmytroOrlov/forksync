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

  private def execute(command: ForkSync[IO] => IO[Failure, String]): Task[String] =
    Injector[Task]().produceRun(ForkSync.module[IO]) { (app: ForkSync[IO]) =>
      command(app)
    }

  private def dispatch(args: List[String]): Task[String] = args match
    case List("directed", "status", "--json") => execute(_.status.map(_.toJson))
    case List("self-check", "--json")         => execute(_.selfCheck.map(report))
    case List("--runtime")                    => ZIO.succeed(imageCode)
    case List("--help")                       => ZIO.succeed(usage)
    case _                                    => ZIO.fail(UsageError)

  private object UsageError extends Exception(usage)

  def run = getArgs.flatMap(args => dispatch(args.toList)).foldZIO(
    error => ZIO.succeed(System.err.println(error.getMessage)) *>
      exit(ExitCode(if error == UsageError then 64 else 2)),
    line => ZIO.succeed {
      System.out.write((line + "\n").getBytes(UTF_8))
      System.out.flush()
    }
  )
