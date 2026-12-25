package forksync

import java.net.URLClassLoader
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, Path}
import java.util.Base64
import org.scalatest.wordspec.AnyWordSpec
import org.sqlite.SQLiteConfig
import scala.util.Using
import zio.json.ast.Json.*
import JournalJson.*
import StatusFixture.repository

object TestClasspath:
  private val fromLoader =
    Iterator.iterate(Option(getClass.getClassLoader))(_.flatMap(c => Option(c.getParent)))
      .takeWhile(_.isDefined).flatten.collect { case loader: URLClassLoader => loader }
      .flatMap(_.getURLs).filter(_.getProtocol == "file").map(url => Path.of(url.toURI).toString)
      .toList.distinct.mkString(java.io.File.pathSeparator)

  val value = if fromLoader.nonEmpty then fromLoader else sys.props("java.class.path")
  def main(args: Array[String]): Unit = println("FORKSYNC_CRASH_CLASSPATH=" + value)

final class DraftContractTest extends AnyWordSpec:
  // Run Main in a fresh JVM so approval, signals, lock release and recovery
  // cross the same process boundary as the installed command.
  private val classpath = TestClasspath.value

  private class Fork(val f: StatusFixture, count: Int = 5):
    val root = f.root
    val db = f.db
    def git(args: String*): String = f.git(args*).output
    def write(name: String, text: String): Unit =
      val path = root.resolve(name)
      Files.createDirectories(path.getParent)
      Files.writeString(path, text)

    private def commit(message: String): String =
      git("add", "-A")
      git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.org", "commit", "-m", message)
      git("rev-parse", "HEAD")

    for file <- List("contract", "keepers", "seams", "validation") do write(s"docs/fork/$file.md", file)
    write(".specify/memory/constitution.md", "Tracked constitution\n")
    write("AGENTS.md", "Original instructions\n")
    write("script/n.py", "raise Exception('must not run')\n")
    write(".gitignore", "node_modules/\n")
    write("common.txt", "base\n")
    write("gone.txt", "old\n")
    val base = commit("base")
    val binary = Array.tabulate(256)(_.toByte)
    val refs = List("fork.txt", "common.txt", "gone.txt", "binary", "doc.md").take(count).map { name =>
      if name == "binary" then Files.write(root.resolve(name), binary) else write(name, "fork\n")
      commit(s"change $name\n\nBody for $name")
    }
    val fork = refs.last
    git("switch", "-c", "upstream", base)
    write("upstream.txt", "new\n")
    val clean = commit("upstream only")
    write("common.txt", "incoming\n")
    Files.delete(root.resolve("gone.txt"))
    val conflict = commit("edit and delete")
    git("switch", "fork")

    def start(args: List[String], interruptAfter: Option[String] = None): Process =
      val java = Path.of(System.getProperty("java.home"), "bin", "java").toString
      val cli = List(java, "--enable-native-access=ALL-UNNAMED", "--sun-misc-unsafe-memory-access=allow",
        "-cp", classpath, "forksync.Main") ++ args ++ List("--json")
      val builder = new ProcessBuilder(cli*).directory(root.resolve("docs").toFile)
      val env = builder.environment()
      env.remove("TELEGRAM")
      env.remove("TELEGRAM_CHAT_ID")
      env.put("FORKSYNC_STATE", root.resolve(".git/absent.db").toString)
      interruptAfter.foreach { kind =>
        val bin = Files.createDirectories(root.resolve(".git/test-bin"))
        // Only the child CLI sees this shim. Stop after the actual Git
        // mutation and before the controller gets the exit status.
        val real = env.get("PATH").split(":").map(p => Path.of(p, "git")).find(p => Files.isExecutable(p)).getOrElse(fail("missing git binary"))
        val wrapper = Files.writeString(bin.resolve("git"), s"""#!/bin/sh
unset TELEGRAM TELEGRAM_CHAT_ID
case " $$* " in
  *" update-ref "*)
    cat > "$bin/commands"
    if grep -q 'create refs/heads/forksync/maintenance ' "$bin/commands"; then step=destination_init
    elif grep -q 'create refs/forksync/retained' "$bin/commands"; then step=draft
    else step=work; fi
    if [ "$$step" = draft ] && [ "$kind" = draft ]; then
      grep -v '/candidates/' "$bin/commands" > "$bin/subset"
      exec < "$bin/subset"
    else
      exec < "$bin/commands"
    fi ;;
  *" switch "*) step=activate ;;
  *) exec "$real" "$$@" ;;
esac
"$real" "$$@" || exit 1
if [ "$$step" = "$kind" ]; then kill -INT "$$PPID"; fi
""")
        assert(wrapper.toFile.setExecutable(true))
        env.put("PATH", bin.toString + ":" + env.get("PATH"))
      }
      builder.start()

    def cli(args: List[String], code: Int, input: String = "y\n", after: Option[String] = None): Obj =
      val p = start(args, after)
      Using.resource(p.getOutputStream)(_.write(input.getBytes(UTF_8)))
      val out = String(p.getInputStream.readAllBytes(), UTF_8)
      val err = String(p.getErrorStream.readAllBytes(), UTF_8)
      assert(p.waitFor() == code, out + err)
      val payload = parse(out)
      assert(payload.field("exit_code") == Num(code))
      payload

    def run(target: String, extra: String*) = List("run", "--target", target) ++ extra
    def status(): Obj = cli(List("status"), 0)
    def row(query: String): String =
      val config = new SQLiteConfig()
      config.setReadOnly(true)
      Using.Manager { use =>
        val c = use(config.createConnection("jdbc:sqlite:" + db.toUri.toASCIIString + "?mode=ro"))
        val r = use(use(c.createStatement()).executeQuery(query))
        assert(r.next())
        Option(r.getString(1)).getOrElse(fail("empty SQL result"))
      }.get

    def verify(target: String, result: Obj): org.scalatest.Assertion =
      val head = git("rev-parse", "HEAD")
      val checkpoint = result.obj("current_checkpoint")
      assert(git("symbolic-ref", "HEAD") == "refs/heads/" + result.text("work_branch"))
      assert(git("rev-parse", "refs/heads/fork") == fork && git("rev-parse", "refs/heads/forksync/maintenance") == fork)
      assert(git("rev-list", "-1", "--parents", head) == s"$head $target")
      assert(checkpoint.text("commit") == head && git("rev-parse", checkpoint.text("retained_ref")) == head)
      assert(git("status", "--porcelain").isEmpty && git("ls-files", "-u").isEmpty)
      assert(Files.readString(root.resolve("fork.txt")) == "fork\n")
      assert(Files.readString(root.resolve("upstream.txt")) == "new\n")
      assert(Files.readAllBytes(root.resolve("binary")).sameElements(binary))
      val expected = new ProcessBuilder("git", "merge-tree", "--write-tree", "--messages", "-z", "--merge-base=" + base,
        target, fork).directory(root.toFile).start()
      val tree = String(expected.getInputStream.readAllBytes().takeWhile(_ != 0), UTF_8)
      assert(expected.waitFor() == (if target == clean then 0 else 1))
      assert(tree == git("rev-parse", "HEAD^{tree}") && tree == checkpoint.text("tree"))
      assert(row("SELECT count(*) FROM effects WHERE status='completed'") == "3")
      assert(row("SELECT count(*) FROM effects WHERE status='pending'") == "0")
      assert(row("SELECT count(*) FROM accepted_state") == "0")
      val details = parse(row("SELECT details_json FROM batches"))
      assert(details.records("checkpoints") == List(checkpoint) && checkpoint.field("seq") == Num(0))
      assert(details.records("turns").isEmpty && details.obj("consumption").field("validation_runs") == Num(0))
      val authority = parse(row("SELECT authority_json FROM batches"))
      assert(authority.obj("config").field("reference_series") == Arr(refs.map(Str(_))*))
      assert(authority.obj("f0_qualification").text("status") == "unmeasured")
      assert(authority.text("authorization") == "prepare_draft_only")
      val before = f.contents
      val observed = status()
      assert(observed.obj("draft") == result.obj("draft") && observed.text("status") == "partial")
      assert(f.contents == before)

  "Scala draft preparation" should {
    "apply all five changes once to the object behind a shadowed prefix and leave a clean draft" in repository { f =>
      val r = new Fork(f)
      val prefix = r.clean.take(10)
      r.git("tag", prefix, r.base)
      r.git("branch", "forksync/maintenance")
      Files.setLastModifiedTime(r.root.resolve("common.txt"), java.nio.file.attribute.FileTime.fromMillis(1))
      val result = r.cli(r.run(prefix), 1)
      r.verify(r.clean, result)
      assert(result.obj("draft").field("clean") == Bool(true))
    }

    "reconcile all three lost acknowledgements once, preserving conflicts and refusing third values and unknown work" in repository { f =>
      val r = new Fork(f)
      val paused = r.cli(r.run(r.conflict), 3, after = Some("destination_init"))
      assert(paused.obj("blocker").text("code") == "DIRECTED_INTERRUPTED")
      val id = paused.text("batch_id")
      val resume = List("resume", "--run-id", id)
      assert(r.status().text("next_action").contains(s"resume --run-id $id"))
      assert(r.git("rev-parse", "forksync/maintenance") == r.fork)
      r.cli(r.run(r.clean), 3)
      r.cli(List("resume", "--run-id", "wrong"), 3)
      r.git("update-ref", "refs/heads/forksync/maintenance", r.clean, r.fork)
      r.cli(resume, 3)
      assert(r.git("rev-parse", "forksync/maintenance") == r.clean)
      r.git("update-ref", "refs/heads/forksync/maintenance", r.fork, r.clean)
      val pinned = r.cli(resume, 3, after = Some("draft"))
      val draft = pinned.obj("draft").text("commit")
      assert(pinned.text("operation") == "draft" && r.git("rev-parse", "HEAD") == r.fork)
      val retained = r.git("for-each-ref", "--format=%(refname)", "refs/forksync/retained")
      assert(retained.contains("/provisional/") && !retained.contains("/candidates/"))
      assert(r.row("SELECT json_extract(intent_json,'$.draft_commit') FROM effects WHERE kind='draft'") == draft)
      val switched = r.cli(resume, 3, after = Some("activate"))
      assert(switched.text("operation") == "activate" && r.git("rev-parse", "HEAD") == draft)
      val refs = r.git("show-ref")
      r.write("mine", "preserve")
      r.cli(resume, 3)
      assert(r.status().obj("blocker").text("code") == "GIT_WORKSPACE_DIRTY")
      assert(Files.readString(r.root.resolve("mine")) == "preserve" && r.git("show-ref") == refs)
      Files.delete(r.root.resolve("mine"))
      val result = r.cli(resume, 1)
      r.verify(r.conflict, result)
      val evidence = r.status().obj("draft").obj("evidence")
      def path(value: String) = String(Base64.getDecoder.decode(value), UTF_8)
      val stages = evidence.records("stages").groupMap(s => path(s.text("path")))(_.number("stage").intValue)
      assert(stages == Map("common.txt" -> List(1, 2, 3), "gone.txt" -> List(1, 3)))
      assert(evidence.records("messages").count(_.text("message_type").startsWith("CONFLICT")) == 2)
      assert(r.cli(resume, 1).obj("draft").text("commit") == draft && r.git("show-ref") == refs)
    }

    "read committed legacy WAL state without touching the original files" in repository { f =>
      val r = new Fork(f, 1)
      val db = f.repo.gitDir.resolve("absent.db")
      def snapshot = f.contents.filter((path, _) => path.getFileName.toString.startsWith("absent.db"))
      def open() = new SQLiteConfig().createConnection("jdbc:sqlite:" + db.toUri.toASCIIString)
      Using.resource(open()) { c =>
        val sql = c.createStatement()
        sql.execute("PRAGMA journal_mode=WAL")
        sql.execute("CREATE TABLE project(project_id INTEGER, checkout_path TEXT)")
        sql.execute("CREATE TABLE pending_effect(project_id INTEGER, status TEXT)")
      }
      val closed = snapshot
      assert(closed.keySet == Set(db))
      r.cli(r.run(r.clean), 3, "n\n")
      assert(snapshot == closed)
      Using.resource(open()) { c =>
        val sql = c.createStatement()
        sql.execute("PRAGMA wal_autocheckpoint=0")
        for i <- 1 to 5 do sql.execute(s"PRAGMA user_version=$i")
        Using.resource(sql.executeQuery("PRAGMA wal_checkpoint(RESTART)"))(row => assert(row.next() && row.getInt(1) == 0))
        sql.execute("PRAGMA user_version=5")
        val recycled = snapshot
        assert(r.cli(r.run(r.clean), 3, "n\n").obj("blocker").text("code") == "DIRECTED_APPROVAL_REQUIRED")
        assert(!Files.exists(r.db) && snapshot == recycled)
        sql.execute(s"INSERT INTO project VALUES(1, '${r.root}')")
        sql.execute("INSERT INTO pending_effect VALUES(1, 'started')")
        val matching = snapshot
        assert(r.cli(r.run(r.clean), 3).obj("blocker").text("code") == "DIRECTED_LEGACY_WRITER")
        assert(!Files.exists(r.db) && snapshot == matching)
        sql.execute("UPDATE project SET checkout_path='/another/checkout'")
        val unrelated = snapshot
        r.cli(r.run(r.clean), 1)
        assert(snapshot == unrelated)
      }
    }

    "refuse a populated dirty gitlink hidden by .gitmodules before approval" in repository { f =>
      val r = new Fork(f, 1)
      r.write("nested/file", "original")
      r.git("-C", "nested", "init", "-q")
      r.git("-C", "nested", "add", "file")
      r.git("-C", "nested", "-c", "user.name=Fixture", "-c", "user.email=test@example.org", "commit", "-m", "nested")
      r.write(".gitmodules", "[submodule \"nested\"]\n path = nested\n url = ../nested\n ignore = all\n")
      r.git("add", "nested", ".gitmodules")
      f.commit()
      r.write("nested/file", "uncommitted")
      assert(r.git("status", "--porcelain").isEmpty)
      assert(r.cli(r.run(r.clean), 3).obj("blocker").text("code") == "GIT_WORKSPACE_DIRTY")
      assert(!Files.exists(r.db) && Files.readString(r.root.resolve("nested/file")) == "uncommitted")
    }

    "keep a missing reference visible in status and never upgrade a draft on resume" in repository { f =>
      val r = new Fork(f, 1)
      val ref = r.git("-c", "user.name=Fixture", "-c", "user.email=test@example.org", "commit-tree",
        r.git("rev-parse", "HEAD^{tree}"), "-p", r.base, "-m", "reference")
      val prepared = r.cli(r.run(r.clean, "--series", ref), 1)
      val resume = List("resume", "--run-id", prepared.text("run_id"))
      r.cli(resume :+ "--implement", 2)
      val path = f.repo.gitDir.resolve(s"objects/${ref.take(2)}/${ref.drop(2)}")
      val saved = Files.move(path, path.resolveSibling("saved"))
      val before = f.contents
      val report = r.status()
      assert(f.contents == before && report.field("reference_series") == Arr(Str(ref)))
      assert(report.obj("blocker").text("code") == "GIT_RETAINED_OBJECT_MISSING")
      assert(r.cli(resume, 3).obj("blocker") == report.obj("blocker"))
      Files.move(saved, path)
      assert(r.status().field("blocker") == Null)
      assert(r.cli(resume, 1).text("authorization") == "prepare_draft_only")
    }

    "accept a terminal decision only in one unambiguous final text part" in {
      val result = """{"schema_version":"forksync-implement-result/1","status":"continue","summary":"Edited","remaining_obligations":["test"],"blockers":[],"findings_addressed":[],"knowledge_proposals":{}}"""
      val prefix = "Changed π.\n\n"
      val valid = ImplementResult.report(List(prefix + result), 1).getOrElse(fail("missing report"))
      assert(valid._1 == "continue" && valid._2 == List("test"))
      assert(valid._3.field("start_byte") == Num(prefix.getBytes(UTF_8).length))
      for bad <- List(List(result, result), List(result + " after"), List(result.dropRight(1), "}"),
          List(result.replace("continue", "ready_for_acceptance")), List(result.replace("continue", "hold"))) do
        assert(ImplementResult.report(bad, 1).isEmpty)
    }

    "check the native edit against the prior bytes, including a missing final newline" in {
      val patch = "Index: f\n===\n--- f\n+++ f\n@@ -2,1 +2,1 @@\n-old\n+new\n\\ No newline at end of file\n"
      assert(ImplementResult.replay("first\nold\n", patch) == "first\nnew")
      intercept[DraftIO.Rejected](ImplementResult.replay("first\nunknown\n", patch))
    }

    "keep withdrawal outside the send path and reject clocks that run backwards" in {
      assert(TurnClock(Long.MaxValue, 1, "boot").remaining(30) == 0)
      val t = EngineeringTurn(Phase.ClosingUnsent, "session", "message", "attempt", "prompt", "inputs", "refs", "index")
      assert(t.reserved && !t.sent && !t.released && !t.complete)
      val expired = t.copy(phase = Phase.Expired)
      assert(expired.reserved && !expired.sent && expired.released && expired.complete && expired.failure.nonEmpty)
      assert(t.copy(phase = Phase.PossiblyDispatched).sent)
    }

    "keep the prompt cancellable and exclusive and reject drift before saving approval" in repository { f =>
      val r = new Fork(f, 2)
      val args = r.run(r.clean)
      val before = r.git("show-ref")
      for answer <- List("n\n", "", "yes") do
        assert(r.cli(args, 3, answer).obj("blocker").text("code") == "DIRECTED_APPROVAL_REQUIRED")
      f.withControllerLock("") {
        assert(r.cli(args, 3).obj("blocker").text("code") == "LOCK_HELD")
      }
      for stop <- List("DIRECTED_INTERRUPTED", "GIT_WORKSPACE_DIRTY", "GIT_UNSUPPORTED_CONFIG") do
        val p = r.start(args)
        try
          val lines = scala.io.Source.fromInputStream(p.getErrorStream).getLines()
          assert(lines.exists(_.contains("Approve this exact plan?")))
          assert(NativeProcess.lockHeld(f.repo.gitDir.resolve("forksync/controller.lock")).contains(true))
          if stop == "DIRECTED_INTERRUPTED" then
            p.getOutputStream.write('y')
            p.getOutputStream.flush()
            assert(new ProcessBuilder("kill", "-INT", p.pid().toString).start().waitFor() == 0)
          else
            if stop == "GIT_WORKSPACE_DIRTY" then r.git("update-ref", "refs/heads/fork", r.clean, r.fork)
            else r.git("config", "core.hooksPath", "keep-my-hooks")
            Using.resource(p.getOutputStream)(_.write("y\n".getBytes(UTF_8)))
          val result = parse(String(p.getInputStream.readAllBytes(), UTF_8))
          assert(p.waitFor() == 3)
          assert(result.obj("blocker").text("code") == stop)
          if stop == "GIT_WORKSPACE_DIRTY" then r.git("update-ref", "refs/heads/fork", r.fork, r.clean)
        finally if p.isAlive then p.destroyForcibly().waitFor()
      assert(r.git("config", "--local", "core.hooksPath") == "keep-my-hooks")
      assert(!Files.exists(r.db) && r.git("show-ref") == before && r.git("rev-parse", "HEAD") == r.fork)
    }

    "preserve ignored bytes, then activate the pinned two-commit draft when the collision is gone" in repository { f =>
      val r = new Fork(f, 2)
      r.git("switch", "-c", "force", r.clean)
      val file = "node_modules/incoming"
      r.write(file, "incoming")
      r.git("add", "-f", file)
      r.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.org", "commit", "-m", "tracked upstream")
      val target = r.git("rev-parse", "HEAD")
      r.git("switch", "fork")
      r.write(file, "operator\u0000bytes")
      val held = r.cli(r.run(target), 3)
      val draft = held.obj("current_checkpoint").text("commit")
      assert(held.obj("pending_effect").text("kind") == "activate")
      assert(r.status().obj("blocker").text("code") == "GIT_BRANCH_ACTIVATION_INCOMPLETE")
      assert(held.field("reference_series") == Arr(r.refs.map(Str(_))*))
      assert(Files.readString(r.root.resolve(file)) == "operator\u0000bytes")
      assert(r.git("rev-parse", "HEAD") == r.fork && r.git("rev-parse", "forksync/maintenance") == r.fork)
      Files.move(r.root.resolve(file), r.root.resolve("node_modules/saved"))
      val resumed = r.cli(List("resume", "--run-id", held.text("batch_id")), 1)
      assert(resumed.obj("draft").text("commit") == draft && Files.readString(r.root.resolve(file)) == "incoming")
      assert(Files.readString(r.root.resolve("node_modules/saved")) == "operator\u0000bytes")
      f.sql("UPDATE effects SET intent_json=json_set(intent_json,'$.merge_base64','bad') WHERE kind='draft'")
      assert(r.cli(List("resume", "--run-id", held.text("batch_id")), 3).obj("blocker").text("code") == "DIRECTED_EVIDENCE_CHANGED")
    }

    "require a real commit, a verified base and explicit intent for nonlinear history" in repository { f =>
      val r = new Fork(f, 2)
      val target = r.clean
      for bad <- List("HEAD", "abc", r.git("rev-parse", "HEAD^{tree}")) do
        assert(r.cli(r.run(bad), 3).obj("blocker").text("code") == "DIRECTED_TARGET_INVALID")
      val blobs = (1 to 1000).map(i => Files.writeString(r.root.resolve(".git/blob" + i), s"example $i").toString)
      val objects = r.git((List("hash-object", "-w") ++ blobs)*).linesIterator.toList
      val prefix = objects.groupBy(_.take(4)).find(_._2.size > 1).getOrElse(fail("no ambiguous prefix"))._1
      assert(r.cli(r.run(prefix), 3).obj("blocker").text("code") == "DIRECTED_TARGET_AMBIGUOUS")
      for chosen <- List(r.base, r.refs.head.take(12), r.fork + "," + r.fork) do
        r.cli(r.run(target, "--series", chosen), 3)
      def cross(a: String, b: String): String = r.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.org",
        "commit-tree", r.git("rev-parse", "HEAD^{tree}"), "-p", a, "-p", b, "-m", "cross")
      val left = cross(r.fork, target)
      val right = cross(target, r.fork)
      r.git("switch", "-c", "prepared", left)
      assert(r.cli(r.run(right), 3).obj("blocker").text("code") == "DIRECTED_BASE_AMBIGUOUS")
      r.cli(r.run(right, "--upstream", r.base), 3)
      val selected = r.run(right, "--upstream", target)
      assert(r.cli(selected, 3).obj("blocker").text("code") == "DIRECTED_SERIES_INVALID")
      assert(!Files.exists(r.db))
      val one = r.cli(selected ++ List("--series", r.refs.head, "--destination", "local-only"), 1)
      assert(one.field("reference_series") == Arr(Str(r.refs.head)))
      assert(one.text("accepted_upstream") == target && one.text("destination_branch") == "local-only")
    }

    "reject unsafe checkouts and foreign work without mutating the source or other journals" in repository { f =>
      val r = new Fork(f, 1)
      val args = r.run(r.clean, "--series", "single")
      r.cli(args :+ "--yes", 2)
      assert(!Files.exists(f.repo.gitDir.resolve("forksync")))
      r.git("switch", "--detach")
      r.cli(args, 3)
      r.git("switch", "fork")
      r.git("branch", "wrong", r.clean)
      r.git("symbolic-ref", "refs/heads/indirect", "refs/heads/fork")
      for name <- List("fork", "wrong", "indirect", "bad..ref") do r.cli(args ++ List("--destination", name), 3)
      for flag <- List("assume-unchanged", "skip-worktree") do
        r.git("update-index", "--" + flag, "common.txt")
        assert(r.cli(args, 3).obj("blocker").text("code") == "GIT_UNSUPPORTED_INDEX_FLAG")
        r.git("update-index", "--no-" + flag, "common.txt")
      r.write("common.txt", "operator edit")
      r.cli(args, 3)
      assert(Files.readString(r.root.resolve("common.txt")) == "operator edit")
      r.write("common.txt", "base\n")
      assert(!Files.exists(r.db))
      val redirect = Files.createDirectories(f.repo.gitDir.resolve("decoy"))
      Files.createSymbolicLink(f.repo.journal, redirect)
      r.cli(args, 5)
      assert(Files.notExists(redirect.resolve("state.db")))
      Files.delete(f.repo.journal)
      val legacy = f.repo.gitDir.resolve("forksync/legacy-runtime/unknown.pending")
      r.write(".git/forksync/legacy-runtime/unknown.pending", "possibly live")
      assert(r.cli(args, 3).obj("blocker").text("code") == "DIRECTED_LEGACY_WRITER")
      Files.delete(legacy)
      f.initialize()
      f.measurement("pending")
      val before = Files.readAllBytes(r.db)
      r.cli(args, 3)
      assert(Files.readAllBytes(r.db).sameElements(before))
      f.batch("hold", "implement")
      val foreign = Files.readAllBytes(r.db)
      r.cli(List("resume", "--run-id", "batch"), 3)
      assert(Files.readAllBytes(r.db).sameElements(foreign))
      assert(r.git("rev-parse", "HEAD") == r.fork && r.git("rev-parse", "wrong") == r.clean)
    }

    "keep structured path bytes and reject truncated, duplicate and inconsistent conflict records" in {
      val tree = "a" * 40
      val oid = "b" * 40
      val path = "tab\tline\nÿ"
      val stage = s"100644 $oid 3\t$path\u0000"
      val message = s"1\u0000$path\u0000CONFLICT (contents)\u0000details\u0000"
      def parseMerge(text: String, code: Int = 1) =
        MergeEvidence.parse(text.getBytes(java.nio.charset.StandardCharsets.ISO_8859_1), code, 40)
      val raw = tree + "\u0000" + stage + "\u0000" + message
      val parsed = parseMerge(raw).fold(e => fail(s"merge evidence: $e"),identity)
      assert(parsed.stages == List(Stage(path, "100644", 3, oid)))
      assert(parsed.fields.records("stages").head.text("path") == "dGFiCWxpbmUK/w==")
      assert(parseMerge(raw, 0).isLeft && parseMerge(raw.dropRight(1)).isLeft)
      assert(parseMerge(raw.replace(stage, stage + stage)).isLeft)
      assert(parseMerge(raw.replace(message, "2" + message.tail)).isLeft)
      assert(parseMerge(tree + "\u0000\u0000").isLeft && parseMerge(raw, 128).isLeft)
    }
  }
