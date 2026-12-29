lazy val checkTrial = taskKey[Unit]("Check the staged launcher on local Git fixtures")

lazy val `forksync-goal-scala` = project.in(file(".")).enablePlugins(JavaAppPackaging).settings(
  organization := "io.github.dmytroorlov",
  version := "0.1.0-SNAPSHOT",
  scalaVersion := "3.9.0",
  scalacOptions ++= Seq("-deprecation", "-feature", "-unchecked"),
  Compile / mainClass := Some("forksync.goal.Main"),
  Universal / target := baseDirectory.value / "target" / "universal",
  checkTrial := Def.uncached {
    val _ = (Universal / stage).value
    val exit = scala.sys.process.Process(Seq("sh", "experiments/test.sh"), baseDirectory.value).!
    if (exit != 0) sys.error("Trial controls failed")
  },
  Test / test := (Test / test).dependsOn(checkTrial).evaluated,
  libraryDependencies += "com.lihaoyi" %% "ujson" % "4.3.2"
)
