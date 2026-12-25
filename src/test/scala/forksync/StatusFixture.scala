package forksync

import distage.ModuleDef
import org.scalatest.Assertions.fail
import java.lang.foreign.{Arena, FunctionDescriptor, Linker, MemoryLayout}
import java.lang.foreign.ValueLayout.{ADDRESS, JAVA_INT}
import java.nio.file.{Files, Path}
import java.sql.Connection
import org.sqlite.SQLiteConfig
import scala.jdk.CollectionConverters.*
import scala.util.Using
import zio.{IO, Runtime, Task, Unsafe}
import zio.json.ast.Json
import Json.*
import JournalJson.*

object StatusFixture:
  // Frozen with forksync.directed.state.canonical and identity. The nested
  // U+E000 and U+1F60A keys distinguish Python ordering from UTF-16 ordering.
  private def evidence(name: String): String =
    Using.resource(scala.io.Source.fromResource(s"python/$name.json", getClass.getClassLoader))(_.mkString.trim)

  val authority = evidence("authority")
  val authorityHash = "4082bfb51e2b834fbda9bd8e5a2704904a636162cfdd91e31d5d14ff334ecea9"
  val receipt = evidence("receipt")

  extension (result: CliOutput)
    def stdoutText: String = result.stdout.getOrElse(fail(s"missing CLI stdout (exit ${result.code}, ${result.stderr.mkString(" ")})"))
  def processId(pid: Int): ProcessId = ProcessId.decode(Num(pid)).getOrElse(fail(s"invalid PID $pid"))

  def repository[A](test: StatusFixture => A): A =
    val dir = Files.createTempDirectory("fork status ").toRealPath()
    try test(new StatusFixture(dir))
    finally Using.resource(Files.walk(dir))(_.iterator().asScala.toList.reverse.foreach(p => Files.delete(p)))

  def run[A](task: IO[Any, A]): A = Unsafe.unsafe { implicit unsafe =>
    Runtime.default.unsafe.run(task).getOrThrowFiberFailure()
  }

  def cli(flags: String*): CliOutput = run(Main.dispatch("status" :: flags.toList))

import StatusFixture.stdoutText

final class StatusFixture(val root: Path):
  val repo = Checkout(root)
  private val repository = new GitRepository[IO]
  def git(args: String*): GitResult = StatusFixture.run(repository.checked(repo, args*))
  git("init", "-q", "--object-format=sha1", "-b", "fork")
  val db: Path = repo.journal.resolve("state.db")

  def status(flags: String*): CliOutput = StatusFixture.cli((Seq("--checkout", root.toString) ++ flags)*)
  def jsonStatus(): Obj = parse(status("--json").stdoutText)

  def contents: Map[Path, String] =
    Using.resource(Files.walk(root)) { paths =>
      paths.iterator().asScala.map(p => p -> (if Files.isDirectory(p) then "directory" else digest(Files.readAllBytes(p)))).toMap
    }

  def connection[A](body: Connection => A): A =
    Files.createDirectories(repo.journal)
    Using.resource(new SQLiteConfig().createConnection("jdbc:sqlite:" + db.toUri.toASCIIString))(body)

  def sql(statements: String*): Unit = connection { conn =>
    Using.resource(conn.createStatement()) { stmt => statements.foreach(s => stmt.executeUpdate(s)) }
  }

  def initialize(): Unit = sql(
    "CREATE TABLE batches(batch_id TEXT PRIMARY KEY, project_id TEXT, status TEXT, authority_json TEXT, authority_sha256 TEXT, next_operation TEXT, details_json TEXT)",
    "CREATE TABLE effects(effect_id TEXT PRIMARY KEY, batch_id TEXT, kind TEXT, status TEXT, intent_json TEXT, observed_json TEXT, created_at REAL, completed_at REAL)",
    "CREATE TABLE accepted_state(project_id TEXT PRIMARY KEY, value_json TEXT)",
    "CREATE TABLE local_state(key TEXT PRIMARY KEY, value_json TEXT)")

  private def literal(value: Json): String = "'" + value.toString.replace("'", "''") + "'"

  def local(key: String, value: Obj): Unit =
    sql(s"INSERT OR REPLACE INTO local_state VALUES('$key', ${literal(value)})")

  def measurement(state: String, fields: Obj = Obj.empty): Unit =
    local("measurement", Obj("status" -> Str(state), "effect_id" -> Str("baseline"), "target" -> Str("target"),
      "progress_log" -> Str("/logs/baseline"), "repository" -> Str(root.toString)).merge(fields))

  def commit(): String =
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.org", "commit", "--allow-empty", "-m", "base")
    git("rev-parse", "HEAD").output

  def runningMeasurement(): Unit =
    val pid = ProcessHandle.current().pid().toInt
    val current = new Observations[IO]().process(StatusFixture.processId(pid)).getOrElse(fail(s"missing status process $pid"))
    measurement("running", Obj("process" -> Obj("pid" -> Num(pid), "owner_uid" -> Num(current.uid),
      "process_start" -> Str(current.start))))

  def stoppedMeasurement(pid: Json = Num(999999), laneGroups: Arr = Arr()): Unit =
    // Recreate the empty Git commit and local config observed by Python's
    // git_identity and GitRepository.observe().snapshot() for receipt.json.
    Files.writeString(repo.gitDir.resolve("config"), "[core]\n\tbare = false\n")
    val tree = git("hash-object", "-w", "-t", "tree", "/dev/null").output
    val author = "Fixture <fixture@example.org> 1700000000 +0000"
    val base = Files.writeString(repo.gitDir.resolve("base"), s"tree $tree\nauthor $author\ncommitter $author\n\nbase\n")
    val head = git("hash-object", "-w", "-t", "commit", base.toString).output
    git("update-ref", "HEAD", head)
    val receipt = parse(StatusFixture.receipt).add("observed_lane_groups", laneGroups)
    measurement("incomplete", Obj("process" -> Obj("pid" -> pid), "receipt" -> receipt))

  def prepareValidation(): Unit =
    initialize()
    batch("active", "validation")
    pending("validation", Obj("phase" -> Str("preparing")))

  def pendingRetirement(): Unit =
    initialize()
    batch("hold", "implement")
    pending("retire", Obj("reason" -> Str("obsolete")))

  def authorizeValidationLaunch(): Unit = duringValidationLaunch(())

  def duringValidationLaunch[A](read: => A): A = connection { conn =>
    Using.resource(conn.createStatement()) { sql =>
      Using.resource(sql.executeQuery("PRAGMA journal_mode=WAL"))(r => require(r.next() && r.getString(1) == "wal"))
      conn.setAutoCommit(false)
      sql.executeUpdate("""UPDATE batches SET details_json=json_set(details_json,'$.consumption.validation_runs',2)""")
      sql.executeUpdate("""UPDATE effects SET intent_json='{"phase":"launch_possible"}'""")
      val result = read
      conn.commit()
      result
    }
  }

  // Pause after the first live probe, with the journal snapshot already in
  // hand. The writer runs synchronously here so the schedule needs no sleeps.
  def statusDuring(change: => Unit): Obj =
    val observations = new Observations[IO]:
      private lazy val transition = change

      override def groupAbsent(pid: ProcessId): Boolean =
        val absent = super.groupAbsent(pid)
        transition
        absent

      override def activity(root: Path, batch: Batch): Task[Activity] =
        super.activity(root, batch).tap(_ => zio.ZIO.attemptBlocking(transition))

    parse(statusWith(observations, json = true).stdoutText)

  def statusWith(observations: Observations[IO], json: Boolean): CliOutput =
    StatusFixture.run(ForkSync.run({ (app: ForkSync[IO]) =>
      StatusOptions(Some(root.toString), json).run(app)
    },new ModuleDef {
      make[Observations[IO]].fromValue(observations)
    }))

  def dirtyCheckout(): Unit = Files.createFile(root.resolve("temporary-work"))
  def restoreCheckout(): Unit = Files.delete(root.resolve("temporary-work"))

  def withControllerLock[A](metadata: String)(read: => A): A =
    withLockFile(metadata) { lock =>
      lock.acquire()
      read
    }

  // FileChannel locks do not contend with the controller's BSD flock.
  final class ControllerLock(fd: Int):
    private val linker = Linker.nativeLinker()
    private val flock = linker.downcallHandle(linker.defaultLookup().find("flock").orElseThrow(),
      FunctionDescriptor.of(JAVA_INT, JAVA_INT, JAVA_INT))
    private def change(operation: Int): Unit =
      val result: Int = flock.invokeExact(fd, operation).asInstanceOf[Int]
      require(result == 0)
    def acquire(): Unit = change(2 | 4)
    def release(): Unit = change(8)

  def withLockFile[A](metadata: String = "")(test: ControllerLock => A): A = Using.resource(Arena.ofConfined()) { arena =>
    val file = Files.createDirectories(repo.gitDir.resolve("forksync")).resolve("controller.lock")
    Files.writeString(file, metadata)
    val linker = Linker.nativeLinker()
    def call(name: String, args: MemoryLayout*) =
      linker.downcallHandle(linker.defaultLookup().find(name).orElseThrow(), FunctionDescriptor.of(JAVA_INT, args*))
    val fd: Int = call("open", ADDRESS, JAVA_INT).invokeExact(arena.allocateFrom(file.toString), 0).asInstanceOf[Int]
    require(fd >= 0)
    try test(new ControllerLock(fd))
    finally
      val closed: Int = call("close", JAVA_INT).invokeExact(fd).asInstanceOf[Int]
      require(closed == 0)
  }

  val checkpoint = Obj("commit" -> Str("draft"), "source_turn_id" -> Null)
  val usage = Obj("turns" -> Num(2), "validation_runs" -> Num(1), "active_seconds" -> Num(1.25))
  def batch(state: String, operation: String, details: Obj = Obj.empty, id: String = "batch"): Unit =
    val data = Obj("destination_expected" -> Str("fork"), "work_branch" -> Str("work"), "current_checkpoint" -> checkpoint,
      "checkpoints" -> Arr(checkpoint), "findings" -> Obj.empty, "turns" -> Arr(), "consumption" -> usage).merge(details)
    sql(s"INSERT INTO batches VALUES('$id','project','$state','${StatusFixture.authority}','${StatusFixture.authorityHash}','$operation',${literal(data)})")

  def pending(kind: String, intent: Obj): Unit =
    sql(s"INSERT INTO effects VALUES('effect','batch','$kind','pending',${literal(intent)},NULL,123.5,NULL)")

  def prompt(sent: Boolean): Unit =
    pending("prompt", Obj("sent" -> Bool(sent), "invocation" -> Obj.empty, "prompt" -> Obj("session_id" -> Str("private")),
      "initial_report" -> Obj("path" -> Str("report")), "credential" -> Str("secret")))

  def createDestination(): String =
    val tip = commit()
    git("branch", "delivery", tip)
    tip

  def changeAuthority(): Unit = sql("UPDATE batches SET authority_sha256='different'")

  def acceptedPair(): Unit =
    sql("""INSERT INTO accepted_state VALUES('project','{"accepted_upstream":"endpoint","accepted_fork":"delivered"}')""")

  def blocker(code: String): Obj =
    Obj("code" -> Str(code), "next_action" -> Str("inspect evidence"), "message" -> Str("interrupted"),
      "release" -> Obj("work" -> Str("stopped")))

  def turn(role: String, state: String): Obj =
    Obj("role" -> Str(role), "purpose" -> Str("review"), "turn_id" -> Str("turn"), "effect_id" -> Str("original"),
      "status" -> Str(state), "finished_at" -> Num(20), "active_seconds" -> Num(12),
      "manifest" -> Obj("binding" -> Str("model"), "checkpoint" -> checkpoint),
      "report" -> Obj("path" -> Str("/report")), "export" -> Obj("path" -> Str("/export")),
      "observation" -> Obj("path" -> Str("/observation")))

  def acceptedAfterReassessment(): Unit =
    val rejected = turn("accept", "incomplete").add("rejection", blocker("DIRECTED_ACCEPT_HOLD")
      .updated("classification" -> Str("veto"), "eligibility" -> Str("ordinary reassessment")))
    val reviewed = turn("accept", "succeeded").updated("turn_id" -> Str("retry"),
      "recovery" -> Obj("turn_id" -> Str("turn")), "decision" -> Str("PASS"))
    val findings = Obj("fixed" -> Obj("status" -> Str("closed")))
    acceptedPair()
    batch("accepted", "done", Obj("turns" -> Arr(rejected, reviewed), "findings" -> findings,
      "continuation_requests" -> Num(1), "stops" -> Arr(Obj("reason" -> Str("interrupted")))))

  def validationLog(contents: String): Path =
    val streams = Files.createDirectories(repo.journal.resolve("receipts/batch/effect"))
    pending("validation", Obj("streams" -> Str(streams.toString), "process" -> Obj("pid" -> Num(999999))))
    Files.writeString(streams.resolve("stderr"), contents)
