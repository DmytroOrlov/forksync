package forksync.probe

import cats.effect.{ExitCode, IO, IOApp}
import distage.{Injector, ModuleDef}
import java.nio.charset.StandardCharsets.UTF_8

private def imageCode: String = System.getProperty("org.graalvm.nativeimage.imagecode", "jvm")

final class ForkSync(repo: Repository, journal: Journal):
  private def head: String =
    val id = repo.head
    require(id.matches("[0-9a-f]{40}|[0-9a-f]{64}"), "Invalid commit ID")
    id

  def status(): String =
    val id = head
    val batch = journal.latestJson(repo.commonDir)
    s"""{"head":"$id","batch":$batch}"""

  def selfCheck(): String =
    val id = head
    val exit = LocalCheck.run(journal)
    val runtime = if imageCode == "runtime" then "native" else "jvm"
    s"""{"runtime":"$runtime","head":"$id","sqlite":"ok","pty":"ok","signal":"SIGINT","child_exit":$exit}"""

object Main extends IOApp:
  private val usage = "Usage: forksync-probe directed status --json | self-check --json | --runtime"

  private def execute(command: ForkSync => String): IO[ExitCode] =
    val bindings = new ModuleDef {
      make[Repository].from[GitRepository]
      make[Journal].from[SnapshotJournal]
      make[ForkSync]
    }
    Injector[IO]().produceGet[ForkSync](bindings)
      .use(app => IO.interruptible(command(app)))
      .flatMap { result =>
        IO {
          System.out.write((result + "\n").getBytes(UTF_8))
          System.out.flush()
          ExitCode.Success
        }
      }
      .handleErrorWith(error => IO(error.printStackTrace(System.err)).as(ExitCode(2)))

  def run(args: List[String]): IO[ExitCode] = args match
    case List("directed", "status", "--json") => execute(_.status())
    case List("self-check", "--json")         => execute(_.selfCheck())
    case List("--runtime")                    => IO.println(imageCode).as(ExitCode.Success)
    case List("--help")                       => IO.println(usage).as(ExitCode.Success)
    case _                                    => IO(System.err.println(usage)).as(ExitCode(64))
