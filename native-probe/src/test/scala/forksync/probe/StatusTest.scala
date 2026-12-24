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
  make[Status]
}

final class StatusTest extends Spec1[Identity] {
  override protected def config: TestConfig =
    super.config.copy(pluginConfig = PluginConfig.const(Seq(Fixtures)))

  "Status" should {
    "use the injected Git and journal implementations" in {
      (status: Status) =>
        val expected = "a" * 40
        assert(status.render() == s"""{"head":"$expected","batch":null}""")
    }
  }
}
