package forksync.probe

import distage.ModuleDef
import izumi.distage.plugins.{PluginConfig, PluginDef}
import izumi.distage.testkit.model.TestConfig
import izumi.distage.testkit.scalatest.{AssertZIO, SpecZIO}
import java.nio.file.{Files, Path}
import org.sqlite.SQLiteConfig
import scala.util.Using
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
          _      <- assertIO(CliOutput.status(status) == s"""{"head":"${status.head}","batch":null}""")
        yield ()
    }

    "distinguish a completed effect from a missing ID in the latest snapshot" in {
      (journal: Journal[IO]) =>
        def cleanup(root: Path) = ZIO.attemptBlocking {
          val dir = root.resolve("forksync-directed")
          Files.deleteIfExists(dir.resolve("state.db"))
          Files.deleteIfExists(dir)
          Files.delete(root)
        }.orDie

        ZIO.acquireReleaseWith(ZIO.attemptBlocking(Files.createTempDirectory("status-")))(cleanup) { root =>
          def write(statements: String*) = ZIO.attemptBlocking {
            val db = Files.createDirectories(root.resolve("forksync-directed")).resolve("state.db")
            Using.Manager { use =>
              val connection = use(new SQLiteConfig().createConnection("jdbc:sqlite:" + db.toUri.toASCIIString))
              val sql = use(connection.createStatement())
              statements.foreach(s => sql.executeUpdate(s))
            }.get
          }

          for
            _ <- write(
              "CREATE TABLE batches(batch_id TEXT PRIMARY KEY, status TEXT, next_operation TEXT)",
              "CREATE TABLE effects(effect_id TEXT PRIMARY KEY, batch_id TEXT, kind TEXT, status TEXT)",
              "INSERT INTO batches VALUES ('z', 'hold', 'implement'), ('b', 'accepted', 'done')",
              "INSERT INTO effects VALUES ('e', 'b', 'prompt', 'completed')"
            )
            latest <- journal.latest(root)
            _      <- assertIO(latest == Some(Batch("b", "accepted", "done", None)))
            _      <- write("UPDATE effects SET effect_id=NULL, status='pending'")
            effect <- journal.latest(root).either
            _      <- assertIO(effect == Left(SnapshotError.NullField("effect_id")))
            _      <- write("UPDATE batches SET batch_id=NULL WHERE batch_id='b'")
            batch  <- journal.latest(root).either
            _      <- assertIO(batch == Left(SnapshotError.NullField("batch_id")))
          yield ()
        }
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
