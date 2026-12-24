package forksync.probe

import distage.ModuleDef
import izumi.distage.plugins.{PluginConfig, PluginDef}
import izumi.distage.testkit.model.TestConfig
import izumi.distage.testkit.scalatest.{AssertZIO, SpecZIO}
import java.nio.file.{Files, Path}
import zio.{IO, Ref, ZIO}

object Fixtures extends PluginDef {
  include(ForkSync.module[IO])
}

final class StatusTest extends SpecZIO with AssertZIO {
  override protected def config: TestConfig =
    super.config.copy(
      pluginConfig = PluginConfig.const(Seq(Fixtures)),
      moduleOverrides = super.config.moduleOverrides ++ new ModuleDef {
        make[Repository[IO]].fromValue(new Repository[IO] {
          def head = ZIO.succeed("a" * 40)
          def commonDir = ZIO.succeed(Path.of("fake"))
        })
      }
    )

  "Status" should {
    "use the injected Git repository and handle a missing journal" in {
      (app: ForkSync[IO]) =>
        for
          status <- app.status
          _      <- assertIO(status == Status("a" * 40, None))
        yield ()
    }

    "preserve both error types and stop at the first failure" in {
      (repo: Repository[IO], check: LocalCheck[IO]) =>
        val timeout = new Repository[IO] {
          def head = ZIO.fail(GitError.TimedOut)
          def commonDir = ZIO.dieMessage("must stop after the Git timeout")
        }
        val busy = new Journal[IO] {
          def latest(commonDir: Path) = ZIO.fail(SnapshotError.Sidecar("state.db-wal"))
        }
        def status(r: Repository[IO]): IO[GitError | SnapshotError, Status] =
          new ForkSync[IO](r, busy, check).status

        for
          gitResult      <- status(timeout).either
          snapshotResult <- status(repo).either
          _              <- assertIO(gitResult == Left(GitError.TimedOut))
          _              <- assertIO(snapshotResult == Left(SnapshotError.Sidecar("state.db-wal")))
        yield ()
    }
  }

  "Self-check" should {
    "read a real SQLite snapshot and interrupt its own PTY shell" in {
      (app: ForkSync[IO]) =>
        for
          result <- app.selfCheck
          _      <- assertIO(result == CheckResult("a" * 40, 42))
        yield ()
    }

    "fail and clean up if the snapshot reader misses the pending effect" in {
      for
        fixture <- Ref.make(Option.empty[Path])
        empty    = new Journal[IO] {
          def latest(commonDir: Path) = fixture.set(Some(commonDir)).as(None)
        }
        result <- new LocalCheck[IO](empty).run.either
        root   <- fixture.get
        _      <- assertIO(result == Left(CheckError.SnapshotMismatch))
        _      <- assertIO(root.exists(p => Files.notExists(p)))
      yield ()
    }
  }
}
