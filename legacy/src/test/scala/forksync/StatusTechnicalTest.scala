package forksync

import java.nio.file.{Files, Path}
import org.scalatest.wordspec.AnyWordSpec
import scala.concurrent.duration.*
import scala.util.Using
import zio.{IO, Task, ZIO}
import zio.json.ast.Json.*
import JournalJson.*
import StatusFixture.*

final class StatusTechnicalTest extends AnyWordSpec:
  "CLI parsing" should {
    "accept both checkout forms, help and repeated JSON flags" in repository { fork =>
      val output = cli("--json", "--checkout=" + fork.root, "--json")
      assert(output.code == 0 && output.stderr.isEmpty)
      assert(parse(output.stdoutText).text("command") == "directed status")
      assert(cli("-h") == cli("--help"))
      assert(cli("--help").stdout.exists(_.startsWith("usage: forksync-scala status ")))
      assert(cli("--help") == StatusFixture.run(Main.dispatch(List("directed", "status", "--help"))))
    }

    "reject missing values and unknown options before running Git or emitting JSON" in {
      for flags <- List(List("--checkout"), List("--checkout", "--json"), List("--json=false"), List("--run-id", "batch")) do
        val output = cli(flags*)
        assert(output.code == 2 && output.stdout.isEmpty)
        assert(output.stderr.head.startsWith("usage: forksync"))
    }
  }

  "Subprocess observation" should {
    "drain both pipes past their capture limits without blocking the child" in {
      val command = new ProcessBuilder("sh", "-c", "head -c 262144 /dev/zero >&2 && head -c 262144 /dev/zero")
      val result = StatusFixture.run(ProcessOutput.run[IO](command, 5.seconds, 256, 64))
      assert(result.code == 0 && result.stdout.length == 256 && result.stderr.length == 64)
    }

    "reap the child on timeout even while both readers are blocked" in repository { fork =>
      val pid = fork.root.resolve("child.pid")
      val command = new ProcessBuilder("sh", "-c", """echo $$ > "$1" && exec sleep 15""", "sh", pid.toString)
      val result = StatusFixture.run(ProcessOutput.run[IO](command, 500.millis, 256, 64).either)
      assert(result == Left(ProcessOutput.TimedOut))
      assert(ProcessHandle.of(Files.readString(pid).trim.toLong).isEmpty)
    }
  }

  "Git admission" should {
    "reject local command configuration without invoking it or creating controller directories" in repository { fork =>
      fork.git("config", "core.fsmonitor", "./untrusted")
      val before = fork.contents
      val output = fork.status("--json")
      assert(output.code == 3)
      assert(parse(output.stdoutText).obj("blocker").text("code") == "GIT_UNSUPPORTED_CONFIG")
      assert(fork.contents == before)
    }

    "distinguish an unavailable checkout, a file, and a linked worktree" in repository { fork =>
      def check(name: String) = cli("--checkout", fork.root.resolve(name).toString, "--json")
      assert(check("missing").code == 3)
      assert(check(".git/HEAD").code == 5)
      Files.createDirectories(fork.root.resolve("linked"))
      Files.writeString(fork.root.resolve("linked/.git"), "gitdir: ../.git")
      assert(parse(check("linked").stdoutText).obj("blocker").text("code") == "GIT_UNSUPPORTED_WORKTREE_LAYOUT")
    }
  }

  "SQLite compatibility" should {
    "order by insertion, select only the current project's accepted pair and ignore completed effects" in repository { fork =>
      fork.initialize()
      fork.batch("accepted", "done", id = "z")
      fork.batch("active", "accept", id = "a")
      fork.sql("INSERT INTO accepted_state VALUES ('other','{}')",
        "INSERT INTO effects VALUES ('old','z','prompt','completed','{}',NULL,0,1)")
      val status = fork.jsonStatus()
      assert(status.text("batch_id") == "a" && status.text("accepted_fork") == "fork")
      assert(status.contains("pending_effect") && status.field("pending_effect") == Null)
      assert(status.contains("destination_tip") && status.field("destination_tip") == Null)
    }

    "reject SQL NULL identities, ambiguous effects, malformed JSON and damaged databases without leaking contents" in repository { fork =>
      fork.initialize()
      fork.batch("active", "implement")
      fork.prompt(sent = false)
      def unreadable(): org.scalatest.Assertion =
        val result = fork.status("--json")
        assert(result.code == 2 && result.stderr.isEmpty)
        assert(!result.stdoutText.contains("private"))

      fork.sql("UPDATE effects SET effect_id=NULL")
      unreadable()
      fork.sql("UPDATE effects SET effect_id='e'",
        "INSERT INTO effects VALUES ('conflict','batch','promotion','pending','{}',NULL,2,NULL)")
      unreadable()
      fork.sql("DELETE FROM effects", "UPDATE batches SET batch_id=NULL")
      unreadable()
      fork.sql("UPDATE batches SET batch_id='batch', details_json='private'")
      unreadable()
      Files.writeString(fork.db, "damaged")
      assert(fork.jsonStatus().text("detail").endsWith("(DatabaseError)"))
    }

    "notice a replacement that changes only the JSON type of the recorded PID" in repository { fork =>
      fork.initialize()
      fork.stoppedMeasurement()

      val status = fork.statusDuring {
        fork.sql("""UPDATE local_state SET value_json=replace(value_json,'"pid":999999','"pid":999999.0')""")
      }
      assert(status.obj("measurement").field("recoverable") == Bool(false))
    }

    "stop after one refresh when the validation decision keeps changing" in repository { fork =>
      fork.prepareValidation()
      val changes = new Observations[IO]:
        override def activity(root: Path, batch: Batch): Task[Activity] =
          super.activity(root, batch).tap(_ => ZIO.attemptBlocking(fork.sql("UPDATE effects SET created_at=created_at+1")))

      val result = fork.statusWith(changes, json = true)
      val human = fork.statusWith(changes, json = false)
      assert(result.code == 3 && human.code == 3)
      assert(parse(result.stdoutText).obj("blocker").text("code") == "DIRECTED_STATUS_CHANGED")
      assert(human.stderr.exists(_.contains("retry status")))
      assert(!List(result, human).exists(_.toString.contains("repeat admission")))
    }

    "reject nonnumeric SQLite timestamps before JDBC can coerce a prefix to a number" in repository { fork =>
      fork.pendingRetirement()
      for value <- List("'invalid'", "'123abc'", "NULL", "x'313233'", "1e400") do
        fork.sql(s"UPDATE effects SET created_at=$value")
        val result = fork.status("--json")
        assert(result.code == 2 && result.stderr.isEmpty)
        assert(!parse(result.stdoutText).contains("pending_effect_started_at"))
      fork.sql("UPDATE effects SET created_at=0")
      assert(fork.jsonStatus().field("pending_effect_started_at") == Num(0.0))
    }

    "classify an overflowing duration as unreadable evidence in both CLI formats" in repository { fork =>
      fork.initialize()
      fork.batch("hold", "validation")
      fork.sql("""UPDATE batches SET details_json=replace(details_json,'"active_seconds":1.25','"active_seconds":1e400')""")

      val result = fork.status("--json")
      assert(result.code == 2 && parse(result.stdoutText).text("status") == "failed")
      assert(parse(result.stdoutText).text("detail").endsWith("(ValueError)"))
      assert(fork.status().code == 2)
    }

    "distinguish malformed evidence from a programming defect without exposing exception messages" in repository { fork =>
      fork.initialize()
      fork.batch("active", "implement")
      fork.sql("UPDATE batches SET details_json='{}'")
      val malformed = fork.status("--json")
      assert(malformed.code == 2 && parse(malformed.stdoutText).text("detail").endsWith("(ValueError)"))

      fork.sql("DELETE FROM batches")

      val observations = new Observations[IO]:
        override def lock(gitDir: Path): RepositoryLock = throw IllegalStateException("private")
      val failed = fork.statusWith(observations, json = true)
      assert(failed.code == 6 && parse(failed.stdoutText).text("status") == "fatal")
      assert(failed.stdout.exists(_.contains("IllegalStateException")) && !failed.toString.contains("private"))
    }

    "preserve interruption through status and CLI rendering" in repository { fork =>
      fork.prepareValidation()
      val interrupted = new Observations[IO]:
        override def activity(root: Path, batch: Batch): Task[Activity] = ZIO.interrupt
      val app = new ForkSync[IO](new LocalStatus(new GitRepository[IO],new Journal[IO],interrupted))
      val result = StatusFixture.run(StatusOptions(Some(fork.root.toString), json = true).run(app).exit)
      assert(result.causeOption.exists(_.isInterruptedOnly))
    }

    "read legacy journals without local settings or schema changes" in repository { fork =>
      fork.initialize()
      fork.sql("DROP TABLE local_state")
      val before = fork.contents
      assert(fork.jsonStatus().text("detail").startsWith("no directed batch"))
      assert(fork.contents == before)
    }

    "refuse directory, database and sidecar symlinks without following them" in repository { fork =>
      val dir = fork.repo.journal
      Files.createSymbolicLink(dir, fork.root)
      assert(fork.status().code == 3)
      Files.delete(dir)
      Files.createDirectory(dir)
      Files.createSymbolicLink(fork.db, fork.root.resolve(".git/HEAD"))
      assert(fork.status().code == 3)
      Files.delete(fork.db)
      fork.initialize()
      Files.createSymbolicLink(dir.resolve("state.db-wal"), fork.root.resolve("missing"))
      assert(fork.status().code == 3)
    }

    "show committed WAL frames without changing sidecars or reading uncommitted state" in repository { fork =>
      fork.initialize()
      fork.connection { conn =>
        Using.resource(conn.createStatement()) { sql =>
          sql.execute("PRAGMA journal_mode=WAL")
          sql.executeUpdate("INSERT INTO local_state VALUES ('settings','{}')")
          sql.execute("BEGIN IMMEDIATE")
          sql.executeUpdate("DELETE FROM local_state")
          val before = fork.contents
          assert(fork.jsonStatus().field("settings_retained") == Bool(true))
          assert(fork.contents == before)
          sql.execute("ROLLBACK")
        }
      }
      val closed = fork.contents
      assert(fork.jsonStatus().field("settings_retained") == Bool(true))
      assert(fork.contents == closed)
    }

    "preserve the sign of a Python authority zero without confusing it with quoted text" in repository { fork =>
      fork.initialize()
      fork.batch("active", "validation")
      val signed = authority.replace(""""extra":{""", """"extra":{"zero":[-0.0,0.0,"-0.0"],""")
      val expected = "d811b096fd564fe9b16f795c82bffdbba0a99288854c93b93d6f11021d6a9dbb"
      fork.sql(s"UPDATE batches SET authority_json='$signed',authority_sha256='$expected'")
      assert(fork.status("--json").code == 0)

      fork.sql("UPDATE batches SET authority_json=replace(authority_json,'[-0.0','[0.0')")
      assert(fork.jsonStatus().obj("blocker").text("code") == "DIRECTED_AUTHORITY_CHANGED")
    }

    "match the frozen ASCII authority digest and reject duplicate or trailing JSON" in {
      val python = parse(authority)
      assert(render(python, compact = true) == authority)
      assert(identityHash(python) == authorityHash)
      val value = Obj("z" -> Num(30.0), "unicode" -> Str("⚡😊\n"), "a" -> Bool(true))
      assert(identityHash(value) == "769e56d1117786360ec387dae7c104777acc32a4f8418be53c90202a1c2cc260")
      intercept[IllegalArgumentException](parse("""{"a":{"key":1,"key":2}}"""))
      intercept[IllegalArgumentException](parse("{}{}"))
    }
  }

  "Live observation" should {
    "notice a complete controller cycle even when the journal stays unchanged" in repository { fork =>
      fork.initialize()
      fork.stoppedMeasurement()
      fork.dirtyCheckout()

      fork.withLockFile() { controller =>
        val file = fork.repo.gitDir.resolve("forksync/controller.lock")
        Files.setLastModifiedTime(file, java.nio.file.attribute.FileTime.fromMillis(1000))
        val observations = new Observations[IO]:
          private val acquire = Iterator.single(() => {
            controller.acquire()
            Files.writeString(file, """{"token":"new owner"}""")
            fork.restoreCheckout()
          })
          private val release = Iterator.single(() => {
            fork.dirtyCheckout()
            controller.release()
          })

          override def groupAbsent(pid: ProcessId): Boolean =
            acquire.nextOption().foreach(_())
            super.groupAbsent(pid)

          override def lock(gitDir: Path): RepositoryLock =
            // The checkout is clean only while locked. Recreate the change
            // just before the second lock sample, leaving the receipt alone.
            if !acquire.hasNext then release.nextOption().foreach(_())
            super.lock(gitDir)

        val result = fork.statusWith(observations, json = false)
        assert(result.code == 0)
        assert(result.stdout.exists(_.contains("workspace differs")))
        assert(!result.stderr.exists(_.contains("--recover-measurement")))
      }
    }

    "avoid a second runtime poll if a dispatched prompt changes during status" in repository { fork =>
      fork.initialize()
      fork.batch("active", "implement")
      fork.prompt(sent = true)
      val first = Iterator.single(() => fork.sql("UPDATE effects SET created_at=456"))
      val observations = new Observations[IO]:
        override def activity(root: Path, batch: Batch): Task[Activity] =
          super.activity(root, batch).tap(_ => ZIO.attemptBlocking {
            first.nextOption().getOrElse(fail("unexpected second runtime poll"))()
          })

      val result = fork.statusWith(observations, json = true)
      assert(!first.hasNext && result.code == 3)
      assert(parse(result.stdoutText).text("next_action").contains("retry status"))
    }

    "refuse unsafe lock paths and never treat stale metadata as a held lock" in repository { fork =>
      fork.prepareValidation()
      val file = Files.createDirectories(fork.repo.gitDir.resolve("forksync")).resolve("controller.lock")
      Files.createSymbolicLink(file, fork.db)
      val unknown = fork.jsonStatus()
      assert(unknown.text("next_action") == "repository lock state unknown; do not start another controller")
      assert(unknown.field("owner") == Null)
      Files.delete(file)

      val partial = fork.withControllerLock("""{"pid":""")(fork.jsonStatus())
      assert(partial.field("owner") == Null && partial.text("next_action").contains("repository lock held"))
      Files.writeString(file, """{"pid":123}""")
      val free = fork.jsonStatus()
      assert(free.field("owner") == Null && free.text("next_action").contains("repeat admission"))
    }

    "reject non-integer, non-positive and out-of-range process IDs before any OS probe" in {
      for value <- List(Null, Bool(true), Str("999999"), Num(0), Num(-1), Num(999999.0), Num(1.5), Num(2147483648L)) do
        assert(ProcessId.decode(value).isEmpty)
      assert(ProcessId.decode(Num(999999)).exists(_.value == 999999))
    }

    "retain the distinction between integers and exponent notation without editing quoted data" in {
      val record = parse("""{"pid":999999e0,"groups":[1.2E+1,123],"note":"\"999999e0, $1"}""")
      assert(ProcessId.decode(record.field("pid")).isEmpty)
      assert(record.field("groups").asArray.getOrElse(fail("missing groups")).flatMap(ProcessId.decode).map(_.value).toList == List(123))
      assert(record.text("note") == "\"999999e0, $1")
    }

    "require session, prompt, attempt and request hash and redact tool details" in {
      val prompt = Obj("session_id" -> Str("session"), "prompt_message_id" -> Str("id"),
        "attempt_id" -> Str("attempt"), "request_hash" -> Str("hash"))
      val metadata = Obj("forksync_attempt_id" -> Str("attempt"), "forksync_request_hash" -> Str("hash"))
      val user = Obj("type" -> Str("user"), "metadata" -> metadata, "id" -> Str("id"))
      val tool = Obj("type" -> Str("tool"), "name" -> Str("private"), "state" -> Obj("status" -> Str("running")))
      val assistant = Obj("type" -> Str("assistant"), "content" -> Arr(tool), "time" -> Obj("created" -> Num(12000)))
      def observe(messages: Obj*) = PromptActivity.correlate(messages.toList, prompt, "sh")
      val current = observe(user, assistant)
      assert(current.event == "tool running" && !current.fields.toString.contains("private"))
      assert(current.fields.field("last_event_at") == Num(12.0))
      assert(observe(assistant).source == "session tail")
      assert(observe(user, assistant, Obj("type" -> Str("idle"))).event == "idle observed")
      for mismatch <- List(user.add("sessionID", Str("other")), user.add("id", Str("old")),
                           user.remove("metadata").add("metadata", metadata.remove("forksync_attempt_id")),
                           user.remove("metadata").add("metadata", metadata.remove("forksync_request_hash"))) do
        assert(observe(user, mismatch, assistant).fields.text("unavailable_reason") == "AUTH_CURRENT_TURN_MISSING")
    }

    "ignore symlinked logs, partial lines and announcements outside the bounded tail" in repository { fork =>
      fork.initialize()
      fork.batch("active", "validation")
      val log = fork.validationLog("[old] starting\n" + "x" * 8192 + "\n[latest] starting")
      assert(!fork.jsonStatus().obj("activity").contains("last_recipe_notice"))
      val foreign = Files.writeString(fork.root.resolve("foreign"), "[foreign] starting\n")
      Files.delete(log)
      Files.createSymbolicLink(log, foreign)
      assert(!fork.jsonStatus().obj("activity").contains("stderr_path"))
    }

    "treat contradictory preparation records as possible launches" in {
      val preparing = Obj("phase" -> Str("preparing"))
      for field <- List("streams", "process", "validation_receipt", "validation_observation") do
        assert(Effect.validation(preparing.add(field, Null)) != Effect.PreparingValidation)
    }

    "observe the kernel process generation and reject impossible groups on macOS" in {
      assume(System.getProperty("os.name") == "Mac OS X")
      val observations = new Observations[IO]
      val process = observations.process(processId(ProcessHandle.current().pid().toInt)).getOrElse(fail("missing current process"))
      assert(process.start.matches("[0-9]+[.][0-9]{6}"))
      assert(!observations.groupAbsent(processId(process.group)))
      assert(observations.groupAbsent(processId(999999)))
    }

    "scale disk thresholds per volume and report the more severe state" in {
      import Disk.*
      val low = Space(1000, 99)
      val unknown = Space(0, 0)
      val warning = Space(1000, 100)
      assert(Disk(low, unknown, 1).state == "low")
      assert(Disk(unknown, warning, 1).state == "unknown")
      assert(warning.state == "warning" && Space(1000, 200).state == "ok")
      assert(Space(1000 * GiB, 40 * GiB).reserve == 25 * GiB)
    }
  }
