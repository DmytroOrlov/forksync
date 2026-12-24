package forksync.probe

import java.nio.file.{Files, Path}
import java.sql.Connection
import org.sqlite.SQLiteConfig
import scala.jdk.CollectionConverters.*
import scala.util.Using
import zio.{Runtime, UIO, Unsafe}
import zio.json.ast.Json
import Json.*
import JournalJson.*

object StatusFixture:
  def repository[A](test: StatusFixture => A): A =
    val dir = Files.createTempDirectory("fork status ").toRealPath()
    try test(new StatusFixture(dir))
    finally Using.resource(Files.walk(dir))(_.iterator().asScala.toList.reverse.foreach(p => Files.delete(p)))

  def run[A](task: UIO[A]): A = Unsafe.unsafe { implicit unsafe =>
    Runtime.default.unsafe.run(task).getOrThrowFiberFailure()
  }

  def cli(flags: String*): CliOutput = run(Main.dispatch(List("directed", "status") ++ flags))

final class StatusFixture(val root: Path):
  val repo = Checkout(root)
  repo.git("init", "-q", "-b", "fork").checked
  val db: Path = repo.journal.resolve("state.db")

  def status(flags: String*): CliOutput = StatusFixture.cli((Seq("--checkout", root.toString) ++ flags)*)
  def jsonStatus(): Obj = parse(status("--json").stdout.get)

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
    repo.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.org", "commit", "--allow-empty", "-m", "base").checked
    repo.git("rev-parse", "HEAD").checked.output

  def runningMeasurement(): Unit =
    val pid = ProcessHandle.current().pid().toInt
    val current = new Observations().process(pid).get
    measurement("running", Obj("process" -> Obj("pid" -> Num(pid), "owner_uid" -> Num(current.uid),
      "process_start" -> Str(current.start))))

  def stoppedMeasurement(): Unit =
    commit()
    val refs = repo.git("for-each-ref", "--format=%(refname) %(objectname) %(symref)").checked.bytes
    val config = repo.git("config", "--local", "--null", "--list").checked.bytes
    val git = Obj("refs_sha256" -> Str(digest(refs)), "local_config_sha256" -> Str(digest(config)))
    val receipt = Obj("exit_observed" -> Bool(true), "exit_code" -> Num(-2), "safe_release" -> Bool(true),
      "observed_lane_groups" -> Arr(), "workspace_after_sha256" -> Str(repo.cleanSnapshot.get), "git_after" -> git)
    measurement("incomplete", Obj("process" -> Obj("pid" -> Num(999999)), "receipt" -> receipt))

  val checkpoint = Obj("commit" -> Str("draft"), "source_turn_id" -> Null)
  val usage = Obj("turns" -> Num(2), "validation_runs" -> Num(1), "active_seconds" -> Num(1.25))
  val authority = Obj("config" -> Obj("checkout" -> Str(root.toString), "destination_branch" -> Str("delivery"),
    "endpoint" -> Str("endpoint"), "ultimate_target" -> Str("target"), "accepted_upstream" -> Str("upstream"),
    "accepted_fork" -> Str("fork"), "reference_series" -> Arr(Str("first"), Str("second")),
    "runtime" -> Obj("executable" -> Obj("sha256" -> Str("runtime")), "limits" -> Obj.empty)),
    "documents" -> Obj("validation-authority.md" -> Obj("sha256" -> Str("policy"))),
    "f0_qualification" -> Obj("status" -> Str("unmeasured")))

  def batch(state: String, operation: String, details: Obj = Obj.empty, id: String = "batch"): Unit =
    val data = Obj("destination_expected" -> Str("fork"), "work_branch" -> Str("work"), "current_checkpoint" -> checkpoint,
      "checkpoints" -> Arr(checkpoint), "findings" -> Obj.empty, "turns" -> Arr(), "consumption" -> usage).merge(details)
    sql(s"INSERT INTO batches VALUES('$id','project','$state',${literal(authority)},'${identityHash(authority)}','$operation',${literal(data)})")

  def pending(kind: String, intent: Obj): Unit =
    sql(s"INSERT INTO effects VALUES('effect','batch','$kind','pending',${literal(intent)},NULL,123.5,NULL)")

  def prompt(sent: Boolean): Unit =
    pending("prompt", Obj("sent" -> Bool(sent), "invocation" -> Obj.empty, "prompt" -> Obj("session_id" -> Str("private")),
      "initial_report" -> Obj("path" -> Str("report")), "credential" -> Str("secret")))

  def createDestination(): String =
    val tip = commit()
    repo.git("branch", "delivery", tip).checked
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
