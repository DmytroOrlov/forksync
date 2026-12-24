package forksync.probe

import distage.ModuleDef
import izumi.distage.plugins.{PluginConfig, PluginDef}
import izumi.distage.testkit.model.TestConfig
import izumi.distage.testkit.scalatest.{AssertZIO, SpecZIO}
import java.nio.file.{Files, Path}
import zio.{IO, Ref, ZIO}
import zio.json.ast.Json.*

object Fixtures extends PluginDef {
  include(ForkSync.module[IO])
}

final class StatusTest extends SpecZIO with AssertZIO {
  override protected def config: TestConfig =
    super.config.copy(
      pluginConfig = PluginConfig.const(Seq(Fixtures)),
      moduleOverrides = super.config.moduleOverrides ++ new ModuleDef {
        make[Observations].fromValue(new Observations {
          override def lock(gitDir: Path): RepositoryLock = RepositoryLock.Held(Some(Obj("pid" -> Num(123))))
        })
      }
    )

  "Repository lock observations" should {
    "take precedence over pending effect advice even when the recorded PID may be stale" in {
      (app: ForkSync[IO]) =>
        ZIO.attemptBlocking {
          StatusFixture.repository { fork =>
            fork.initialize()
            fork.batch("hold", "implement")
            fork.prompt(sent = false)
            val result = StatusFixture.run(StatusOptions(Some(fork.root.toString), json = true).run(app))
            val status = JournalJson.parse(result.stdout.get)
            assert(status.get("next_action").contains(Str("repository lock held; do not start another controller")))
            assert(status.get("owner").contains(Obj("pid" -> Num(123))))
          }
        }
    }
  }

  "Self-check" should {
    "read a real SQLite snapshot and interrupt its own PTY shell" in {
      (app: ForkSync[IO]) =>
        for
          result <- app.selfCheck
          _      <- assertIO(result.head.matches("[0-9a-f]{40}|[0-9a-f]{64}") && result.childExit == 42)
        yield ()
    }

    "clean up after a failed read" in {
      for
        fixture <- Ref.make(Option.empty[Path])
        empty    = new Journal[IO] {
          def read(gitDir: Path) = fixture.set(Some(gitDir)).as(Snapshot.Missing)
        }
        result <- new LocalCheck[IO](empty).run.either
        root   <- fixture.get
        _      <- assertIO(result == Left(CheckError.SnapshotMismatch))
        _      <- assertIO(root.exists(p => Files.notExists(p)))
      yield ()
    }
  }
}
