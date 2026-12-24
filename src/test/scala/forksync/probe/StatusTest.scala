package forksync.probe

import distage.Identity
import izumi.distage.plugins.{PluginConfig, PluginDef}
import izumi.distage.testkit.model.TestConfig
import izumi.distage.testkit.scalatest.Spec1
import java.nio.file.Path

object Fixtures extends PluginDef {
  make[Repository].fromValue(new Repository {
    def head: String = "a" * 40
    def commonDir: Path = Path.of("fake")
  })
  make[Journal].fromValue(new Journal {
    def latestJson(commonDir: Path): String =
      require(commonDir == Path.of("fake"))
      "null"
  })
  make[ForkSync]
}

final class StatusTest extends Spec1[Identity] {
  override protected def config: TestConfig =
    super.config.copy(pluginConfig = PluginConfig.const(Seq(Fixtures)))

  "Status" should {
    "use the injected Git and journal implementations" in {
      (app: ForkSync) =>
        val expected = "a" * 40
        assert(app.status() == s"""{"head":"$expected","batch":null}""")
    }
  }

  "Self-check" should {
    "read a real SQLite snapshot and interrupt its own PTY shell" in {
      (repo: Repository) =>
        val result = new ForkSync(repo, new SnapshotJournal).selfCheck()
        assert(result == s"""{"runtime":"jvm","head":"${repo.head}","sqlite":"ok","pty":"ok","signal":"SIGINT","child_exit":42}""")
    }

    "fail and clean up if the snapshot reader misses the pending effect" in {
      (repo: Repository) =>
        var fixture = Option.empty[Path]
        val empty = new Journal {
          def latestJson(commonDir: Path): String =
            fixture = Some(commonDir)
            "null"
        }
        val result = scala.util.Try(new ForkSync(repo, empty).selfCheck())
        assert(result.failed.get.getMessage.contains("pending prompt"))
        assert(java.nio.file.Files.notExists(fixture.get))
    }
  }
}
