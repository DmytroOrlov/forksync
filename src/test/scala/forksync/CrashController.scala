package forksync

import distage.ModuleDef
import java.nio.file.{Files,Path}
import zio.{IO,ZIO}
import scala.concurrent.duration.Deadline
import zio.json.ast.Json.Obj

/** Separate test JVM. The parent owns a fresh scripted checkout. Stop
  * after real SQLite commits, without finalizers or fabricated evidence.
  */
object CrashController:
  def main(args: Array[String]): Unit =
    val root = Path.of("").toRealPath()
    require(root.getParent.getFileName.toString.startsWith("forksync-m2-") && root.getFileName.toString == "repo")
    require(sys.env.get("FORKSYNC_MODEL").contains("scripted/script-model#xhigh"))
    require(sys.env("FORKSYNC_LOOPBACK").matches("http://127[.]0[.]0[.]1:[0-9]+/v1"))
    require(Path.of(sys.env("OPENCODE_DB")).toRealPath() == root.getParent.resolve("private.db"))
    val stop = args(0)
    val request = if args(1).startsWith("b-") then DraftRequest.Resume(args(1))
      else DraftRequest.Run(args(1),None,"forksync/maintenance",Some("single"),deliver = true)
    def crash(where: String): Unit = if stop == where then java.lang.Runtime.getRuntime.halt(77)
    val overrides = new ModuleDef {
      make[Services[IO]].from((gate: Admission[IO]) => new Services[IO](gate):
        override def open(lock: WriteLock,id: String): DraftStore =
          val sqlite = DraftJournal.open(lock,id)
          new DraftStore:
            export sqlite.{enter,current,verify,stopped,pin,complete}
            def record(s: Preparation,t: EngineeringTurn): Preparation =
              val saved = sqlite.record(s,t)
              if t.number == 1 then
                if t.phase == Phase.Checkpoint && t.revision.isDefined then crash("pinned")
                crash(t.phase.code)
              saved
            def advance(s: Preparation,progress: Delivery): Preparation =
              if !s.delivery.accepted && progress.accepted then crash("after-cas")
              if !s.delivery.done && progress.done then crash("after-return")
              val saved = sqlite.advance(s,progress)
              if progress.pendingShape.nonEmpty then crash("shape")
              progress.pendingValidation.foreach(v => crash(v.phase.code))
              if progress.promotion.nonEmpty && !progress.accepted then crash("before-cas")
              saved
        override def runtime(p: DraftPlan,dir: Path,terminal: DraftTerminal) =
          new OpenCode[IO](p,dir,terminal):
            override def prepare() = super.prepare().tap(_ => ZIO.succeed(crash("generation")))
            override def start() =
              if stop != "spawned" then super.start()
              else
                // Let the real server inherit its lease, but make the exclusive
                // PID record creation fail. Remove only our empty obstruction.
                val marker = dir.resolve("launch.json")
                ZIO.attemptBlocking(Files.createDirectory(marker)).orDie *> super.start().tapError { _ =>
                  ZIO.attemptBlocking {
                    Files.delete(marker)
                    crash("spawned")
                  }.orDie
                }
            override def request(g: Generation,path: String,until: Deadline,operation: NativeRequest,cleanup: Boolean): IO[Diagnostic,Obj] =
              super.request(g,path,until,operation,cleanup).tap(_ => ZIO.succeed {
                if path == "/session" && operation != NativeRequest.Read then crash("created")
                if path.endsWith("/prompt") then crash("received")
                if operation == NativeRequest.Interrupt then crash("interrupt-sent")
              })
      )
    }
    val terminal = new DraftTerminal
    try
      StatusFixture.run(ForkSync.run({ (controller: DraftController[IO]) =>
        controller.prepare(request,Some(root.toString),terminal).mapError(f => new AssertionError(f.problem))
      },overrides))
      sys.error("requested boundary not reached " + stop)
    finally terminal.close()
