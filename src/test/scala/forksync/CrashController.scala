package forksync

import distage.ModuleDef
import java.nio.file.{Files,Path}
import zio.{IO,ZIO}
import scala.concurrent.duration.Deadline
import zio.json.ast.Json.{Arr,Obj,Str}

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
      else DraftRequest.Run(args(1),None,"forksync/maintenance",Some("single"),RunMode.Deliver)
    def crash(where: String): Unit = if stop == where then java.lang.Runtime.getRuntime.halt(77)
    val overrides = new ModuleDef {
      make[Services[IO]].from((gate: Admission[IO]) => new Services[IO](gate):
        override def capacity(repo: Checkout) =
          if stop != "disk-before-start" then super.capacity(repo)
          else
            val low = Disk.Space(500 * Disk.GiB, 20 * Disk.GiB)
            Disk(low,low,System.currentTimeMillis() / 1000.0)
        override def open(lock: WriteLock,id: String): DraftStore =
          val sqlite = DraftJournal.open(lock,id)
          new DraftStore:
            export sqlite.{enter,current,verify,stopped,pin,complete}
            def record(s: Preparation,t: EngineeringTurn): Preparation =
              val saved = sqlite.record(s,t)
              if t.phase == Phase.Prepared && t.unresolved && t.peers.contains("ses_late") then
                if t.lastBusy.exists(_.get("reason").contains(Str("jobs"))) then crash("recursive")
                else crash("late-" + t.number)
              if t.phase == Phase.Complete && t.number == 3 then crash("drained")
              if t.number == 1 then
                if t.phase == Phase.Checkpoint && t.revision.isDefined then crash("pinned")
                crash(t.phase.code)
              saved
            def advance(s: Preparation,progress: Delivery): Preparation =
              if progress.currentRun.exists(r => r.finished && r.revision.nonEmpty) then crash("generated-cas")
              if !s.delivery.accepted && progress.accepted then crash("after-cas")
              if !s.delivery.done && progress.done then crash("after-return")
              val saved = sqlite.advance(s,progress)
              progress.pendingRun.foreach { r =>
                if r.launching && r.executions.nonEmpty then crash("generate-launch")
                if r.revision.isDefined then crash("generated-pinned")
              }
              if progress.pendingShape.nonEmpty then crash("shape")
              progress.pendingValidation.foreach(v => crash(v.phase.code))
              if progress.promotion.nonEmpty && !progress.accepted then crash("before-cas")
              saved
        override def runtime(p: DraftPlan,dir: Path,terminal: DraftTerminal) =
          new OpenCode[IO](p,dir,terminal):
            override def prepare(index: Option[Array[Byte]]) = super.prepare(index).tap(_ => ZIO.succeed(crash("generation")))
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
            // Only the active-map read following the reserved cursor sees
            // this peer. Restart loses the injection, like the real map.
            private var inject = false
            override def cursor(t: EngineeringTurn,last: Option[String],expected: List[String]) =
              super.cursor(t,last,expected).tap(_ => ZIO.succeed {
                inject = t.phase == Phase.Prepared && stop == "late-" + t.number
              })
            override def request(g: Generation,path: String,until: Deadline,operation: NativeRequest,cleanup: Boolean): IO[Diagnostic,Obj] =
              if inject && path == "/session/active" then
                ZIO.succeed(Obj("data" -> Obj("ses_late" -> Obj.empty)))
              else if stop == "recursive" && path == "/experimental/job?sessionID=ses_late&descendants=true&status=running" then
                ZIO.succeed(Obj("data" -> Arr(Obj("sessionID" -> Str("ses_grandchild"),"id" -> Str("still_running"),"status" -> Str("running")))))
              else if path == "/experimental/job?sessionID=ses_late&descendants=true&status=running" then
                ZIO.succeed(Obj("data" -> Arr()))
              else if path.contains("still_running") || path.startsWith("/session/ses_late/interrupt") then
                ZIO.dieMessage("never cancel an unrelated writer")
              else super.request(g,path,until,operation,cleanup).tap(_ => ZIO.succeed {
                if path == "/session" && operation != NativeRequest.Read then crash("created")
                if path.endsWith("/prompt") then crash("received")
                if operation == NativeRequest.Interrupt then crash("interrupt-sent")
              })
      )
    }
    val terminal = new DraftTerminal
    try
      StatusFixture.run(ForkSync.run({ (controller: DraftController[IO]) =>
        controller.prepare(request,Some(root.toString),terminal).mapError { f =>
          if f.problem.code == "DIRECTED_DISK_RESERVE" then crash("disk-before-start")
          new AssertionError(f.problem)
        }
      },overrides))
      sys.error("requested boundary not reached " + stop)
    finally terminal.close()
