lazy val probe = project.in(file("."))
  .enablePlugins(GraalVMNativeImagePlugin)
  .settings(
    name := "forksync-probe",
    organization := "io.github.dmytroorlov",
    version := "0.1.0-SNAPSHOT",
    scalaVersion := "3.9.0",
    scalacOptions ++= Seq("-deprecation", "-feature", "-unchecked", "-Yretain-trees"),
    Compile / mainClass := Some("forksync.probe.Main"),
    libraryDependencies ++= Seq(
      "io.7mind.izumi" %% "distage-core" % "1.2.25",
      "org.typelevel" %% "cats-effect" % "3.7.1",
      "org.xerial" % "sqlite-jdbc" % "3.55.0.0",
      "io.7mind.izumi" %% "distage-testkit-scalatest" % "1.2.25" % Test,
      "org.scalatest" %% "scalatest" % "3.2.20" % Test
    ),
    // Use fixed product locations even with sbt 2's output layout.
    Universal / target := baseDirectory.value / "target" / "universal",
    GraalVMNativeImage / target := baseDirectory.value / "target" / "native",
    graalVMNativeImageGraalVersion := None,
    graalVMNativeImageOptions ++= Seq("-Ob", "-H:+ReportExceptionStackTraces")
  )
