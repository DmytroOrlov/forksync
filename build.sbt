lazy val `forksync-probe` = project.in(file("."))
  .enablePlugins(GraalVMNativeImagePlugin)
  .settings(
    organization := "io.github.dmytroorlov",
    version := "0.1.0-SNAPSHOT",
    scalaVersion := "3.9.0",
    scalacOptions ++= Seq("-deprecation", "-feature", "-unchecked", "-Yexplicit-nulls"),
    Test / exportJars := false,
    Compile / mainClass := Some("forksync.probe.Main"),
    libraryDependencies ++= Seq(
      "io.7mind.izumi" %% "distage-core" % "1.2.25",
      "dev.zio" %% "zio" % "2.1.27",
      "dev.zio" %% "zio-json" % "1.1.3",
      "org.xerial" % "sqlite-jdbc" % "3.55.0.0",
      "io.7mind.izumi" %% "distage-testkit-scalatest" % "1.2.25" % Test,
      "org.scalatest" %% "scalatest" % "3.2.20" % Test
    ),
    // Use fixed product locations even with sbt 2's output layout.
    Universal / target := baseDirectory.value / "target" / "universal",
    GraalVMNativeImage / target := baseDirectory.value / "target" / "native",
    graalVMNativeImageGraalVersion := None,
    // Keep Scala LazyVals warnings out of CLI stderr. SQLite and Darwin
    // process observation both need native access.
    graalVMNativeImageOptions ++= Seq(
      "-J--sun-misc-unsafe-memory-access=allow", "--enable-native-access=ALL-UNNAMED",
      "--enable-url-protocols=http", "-Ob", "-H:+ReportExceptionStackTraces"
    )
  )
