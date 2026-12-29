lazy val `forksync-scala` = project.in(file("."))
  .enablePlugins(GraalVMNativeImagePlugin)
  .settings(
    organization := "io.github.dmytroorlov",
    version := "0.1.0-SNAPSHOT",
    scalaVersion := "3.9.0",
    scalacOptions ++= Seq("-deprecation", "-feature", "-unchecked", "-Yexplicit-nulls"),
    Test / exportJars := false,
    Compile / mainClass := Some("forksync.Main"),
    Compile / resourceGenerators += Def.task {
      val instructions = Seq("implement-v8.md", "accept-v8.md").map { name =>
        val output = (Compile / resourceManaged).value / name
        IO.copyFile(baseDirectory.value / "src/forksync/directed/instructions" / name, output)
        output
      }
      val profiles = (baseDirectory.value / "projects" * "*" / "validation.sha256").get().flatMap { guide =>
        val directory = (Compile / resourceManaged).value / "projects" / IO.read(guide).trim
        Seq("procedure.json", "prepare-inputs.json", "foreground.json").map { name =>
          val output = directory / name
          IO.copyFile(guide.getParentFile / name, output)
          output
        }
      }
      instructions ++ profiles
    }.taskValue,
    libraryDependencies ++= Seq(
      "io.7mind.izumi" %% "distage-core" % "1.2.25",
      "io.7mind.izumi" %% "distage-testkit-scalatest" % "1.2.25" % Test,
      "dev.zio" %% "zio" % "2.1.27",
      "dev.zio" %% "zio-json" % "1.1.3",
      "org.xerial" % "sqlite-jdbc" % "3.55.0.0",
      "org.scalatest" %% "scalatest" % "3.2.20" % Test
    ),
    // Use fixed product locations even with sbt 2's output layout.
    Universal / target := baseDirectory.value / "target" / "universal",
    GraalVMNativeImage / target := baseDirectory.value / "target" / "native",
    graalVMNativeImageGraalVersion := None,
    graalVMNativeImageOptions ++= Seq(
      // GraalVM 25 freezes the builder's Unsafe warning policy into the image.
      // Older Scala dependencies still use LazyVals.objectFieldOffset.
      "-J--sun-misc-unsafe-memory-access=allow",
      "--enable-http",
      "--enable-native-access=ALL-UNNAMED",
      "-Ob",
      "-H:+ReportExceptionStackTraces",
    )
  )
