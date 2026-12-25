package forksync

import izumi.functional.bio.{BlockingIO2,F,IO2,Temporal2}
import java.nio.ByteBuffer
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files,Path}
import java.util.zip.ZipFile
import scala.concurrent.duration.*
import scala.jdk.CollectionConverters.*
import scala.jdk.OptionConverters.*
import scala.util.Using
import zio.json.*
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*

private object ValidationRun:
  def base(p: DraftPlan): Path = Path.of(p.checkout,".git","forksync-directed",p.id)
  private def check(ok: Boolean, reason: String): Unit =
    if !ok then reject("DIRECTED_VALIDATION_UNRECONCILED",reason + ". Preserve the validation evidence and do not relaunch")

  private def text(bytes: Array[Byte]) = UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString
  private def objectPath(p: DraftPlan,hash: String) =
    check(hash.matches("[0-9a-f]{64}"),"invalid retained object")
    base(p).resolve(hash)
  private def retain(p: DraftPlan,data: Array[Byte]): String =
    val hash = digest(data)
    val file = objectPath(p,hash)
    if !exists(file) then
      val temp = file.resolveSibling(EngineeringTurn.id(".retaining-"))
      Invocation.write(temp,data)
      NativeProcess.moveExclusive(temp,file)
    regular(file)
    check(ImplementAuthority.hash(file) == hash,"retained validation bytes changed")
    hash
  // Only short native lane identifiers go to stderr. Never echo log tails.
  private val event = """(?m)^\[([a-zA-Z0-9._-]{1,100})\] (starting|exit=-?[0-9]+)(?: test_ok=.*)?$""".r
  def lastEvent(path: Path): Option[String] =
    try
      regular(path)
      Using.resource(Files.newByteChannel(path,java.nio.file.LinkOption.NOFOLLOW_LINKS)) { channel =>
        channel.position((channel.size() - 8192L).max(0L))
        val tail = ByteBuffer.allocate(8192)
        channel.read(tail)
        val lines = String(tail.array(),0,tail.position(),UTF_8)
        event.findAllMatchIn(lines).map(m => s"${m.group(1)} ${m.group(2)}").toList.lastOption
      }
    catch case _: java.io.IOException | _: Rejected => None

  private def retainFile(p: DraftPlan,actual: Path): String =
    regular(actual)
    val stamp = (key(actual),Files.size(actual),Files.getLastModifiedTime(actual))
    val hash = ImplementAuthority.hash(actual)
    val saved = objectPath(p,hash)
    if !exists(saved) then
      val tmp = Files.createTempFile(base(p),".archive-",".tmp")
      Using.resource(Files.newOutputStream(tmp,java.nio.file.StandardOpenOption.SYNC))(out => Files.copy(actual,out))
      NativeProcess.moveExclusive(tmp,saved)
    regular(saved)
    check(stamp == (key(actual),Files.size(actual),Files.getLastModifiedTime(actual)) &&
      ImplementAuthority.hash(saved) == hash,"execution file changed during capture")
    hash

  private def capture(p: DraftPlan,stdout: Array[Byte]): Option[String] =
    try
      val line = text(stdout).linesIterator.toList
      if line.size != 1 || !line.head.endsWith(".zip") then None
      else
        val path = Path.of(line.head)
        if !path.isAbsolute || path != path.normalize() then None
        else
          val actual = if path.startsWith("/tmp") then Path.of("/tmp").toRealPath().resolve(Path.of("/tmp").relativize(path)) else path
          if !exists(actual) then throw java.io.IOException("missing native archive")
          Some(retainFile(p,actual))
    catch case _: java.io.IOException | _: java.nio.file.InvalidPathException => None

  // Recreate a receipt only from the durable observation. No reference to
  // a mutable output path or to a successful wrapper exit can stand in for it.
  def receipt(p: DraftPlan,v: Validation): Obj =
    val o = v.observation.getOrElse(throw InvalidEvidence("observation"))
    val archive = o.archive.getOrElse(reject("DIRECTED_ARCHIVE_MISSING","actual wait retained but no native archive proves writer cleanup"))
    check(o.released && o.pid > 1 && v.pid.contains(o.pid) && o.before == o.after,"validation writers or checkout unresolved")
    for hash <- List(archive,o.stdout,o.stderr) do
      val file = objectPath(p,hash)
      regular(file)
      check(ImplementAuthority.hash(file) == hash,"retained execution bytes changed")
    Using.resource(new ZipFile(objectPath(p,archive).toFile)) { zip =>
      val entries = zip.entries().asScala.toList
      val names = entries.map(_.getName)
      check(names.distinct == names && names.forall(n => n.nonEmpty && !n.exists(c => c == '\\' || c == ':') &&
        n.split("/",-1).forall(s => !Set("",".","..")(s))),"ambiguous native archive")
      def read(name: String): Array[Byte] = ValidationLog.read(zip,name) { in =>
        val limit = 16 * 1024 * 1024
        val bytes = in.readNBytes(limit + 1)
        check(bytes.length <= limit,"native metadata exceeds the read bound")
        bytes
      }
      val r = parse(text(read("receipt.json")))
      val commands = parse("{\"commands\":" + text(read("commands.json")) + "}").records("commands")
      val tip = v.candidate.tip
      val source = Obj("head" -> Str(tip.commit),"tree" -> Str(tip.tree))
      check(r.field("source") == source && r.field("recipe_sha256") == Str(v.candidate.recipe.sha256) &&
        r.number("exit").scale == 0 && r.field("exit") == Num(o.exit) && r.field("pending") == Arr() && commands.nonEmpty,
        "native scope, recipe, pending list or exit does not confirm execution")
      val ids = commands.map(_.text("id"))
      val logs = commands.map(_.text("log"))
      check(ids.forall(_.strip().nonEmpty) && ids.distinct == ids && logs.distinct == logs &&
        !logs.exists(Set("receipt.json","commands.json","logs/stability-server.log")),"duplicate native lane or log")
      // A damaged auxiliary member also invalidates the native archive.
      val checked = logs.toSet ++ Set("receipt.json","commands.json","logs/stability-server.log")
      names.filterNot(checked).foreach(name => ValidationLog.read(zip,name)(_ => ()))
      def intact(record: Obj) = List("interrupted","signal","truncated","incomplete","log_truncated","timeout")
        .forall(k => record.field(k) == Null || record.field(k) == Bool(false))
      val publicLogs = p.delivery.flatMap(_.evidence).toList.flatMap(_.publicFailureLogs)
      val lanes = commands.map { c =>
        val log = c.text("log")
        val exit = c.number("exit")
        check(c.field("source") == source && c.field("cleanup_errors") == Arr() &&
          c.get("selection").forall(v => v == Null || v.asObject.nonEmpty) && exit.scale == 0 &&
          c.field("argv").asArray.exists(args => args.nonEmpty && args.forall(_.asString.isDefined)) &&
          c.text("cwd").startsWith("/") && c.field("environment").asObject.nonEmpty,
          "incomplete command or writer cleanup for " + c.text("id"))
        val gaps = c.field("selection").asObject.exists(x => List("error","missing","unexpected").exists(k =>
          !Set[zio.json.ast.Json](Null,Arr(),Bool(false),Str(""))(x.field(k))))
        // The project can fail a test even after a zero exit. A nonzero
        // child exit cannot substantiate the command's own success claim.
        val ok = c.field("ok").asBoolean
        val tests = c.field("test_ok").asBoolean
        val complete = intact(c) && !gaps && exit.signum >= 0 && c.field("error") == Null &&
          ok.exists(success => !success || exit.signum == 0) && tests.isDefined
        val success = complete && ok.contains(true) && tests.contains(true)
        val excerpt = ValidationLog.read(zip,log,Some(c.text("sha256"))) { in =>
          Option.when(complete && !success && publicLogs.contains(c.text("id")))(
            ValidationLog.tail(in,zip.getEntry(log).getSize))
        }
        Lane(c.text("id"),complete,success,c.select("log","sha256").add("bytes",Num(zip.getEntry(log).getSize)),excerpt)
      }
      val log = "logs/stability-server.log"
      r.field("stability_server") match
        case Null => check(!names.contains(log) && !ids.contains("app-stability"),"missing stability server cleanup")
        case server: Obj =>
          check(server.field("cleanup_errors") == Arr() && server.number("exit_after_stop").scale == 0 &&
            server.field("sha256").asString.nonEmpty,"stability server cleanup incomplete")
          ValidationLog.read(zip,log,Some(server.text("sha256")))(_ => ())
        case _ => throw InvalidEvidence("stability server")
      val passed = lanes.forall(_.success)
      val covered = List("selected_commands","selected").forall(key => r.get(key).forall(_.asArray.exists { list =>
        list.size == ids.size && list.toSet == ids.map(Str(_)).toSet
      }))
      val complete = o.error.isEmpty && covered && o.exit >= 0 && intact(r) && r.field("status") == Str("NATIVE_PROFILE_RESULTS_COLLECTED") &&
        r.field("error") == Null && lanes.forall(_.complete) && r.get("all_selected_commands_green").forall(_ == Bool(passed)) &&
        ((o.exit == 0) == passed)
      val verified = if complete && o.exit == 0 then lanes.map(l => l.id -> l.index) else Nil
      val excerpts = lanes.flatMap(l => l.excerpt.map(s => l.id -> l.index.add("tail",Str(s))))
      val result = Obj("receipt_id" -> Str(v.id),"commit" -> Str(tip.commit),"tree" -> Str(tip.tree),"parent" -> Str(v.candidate.parent),
        "readiness" -> Str(v.readiness),"observed_ms" -> Num(o.observedMs),"execution" -> parse(o.toJson),
        "invocation" -> v.candidate.recipe.fields,"guide_sha256" -> Str(p.input("docs/fork/validation.md").sha256),
        "recipe_sha256" -> Str(v.candidate.recipe.sha256),"archive_sha256" -> Str(archive),
        "exit_code" -> Num(o.exit),"execution_complete" -> Bool(complete),"cleanup_verified" -> Bool(true),
        "native" -> r.select("source","status","exit","pending","error","interrupted","all_selected_commands_green"),
        "commands" -> Arr(commands.map(c => c.select("id","source","argv","cwd","exit","ok","test_ok","timeout","selection",
          "interrupted","truncated","incomplete","log_truncated","cleanup_errors","log","sha256").add("environment_sha256",Str(identityHash(c.obj("environment")))))*),
        "verified_logs" -> Obj(verified*))
      if complete && excerpts.nonEmpty then result.add("failure_excerpts",Obj(excerpts*)) else result
    }

  private final case class Lane(id: String,complete: Boolean,success: Boolean,index: Obj,excerpt: Option[String])

  def lines(p: DraftPlan,v: Validation,needed: Map[String,Set[String]]): Map[String,Set[String]] =
    if !v.green || needed.isEmpty then Map.empty
    else
      val r = v.receipt.getOrElse(throw InvalidEvidence("missing validation receipt"))
      val path = objectPath(p,r.text("archive_sha256"))
      regular(path)
      Using.resource(new ZipFile(path.toFile)) { zip =>
        needed.flatMap { (id,lines) =>
          r.obj("verified_logs").get(id).flatMap(_.asObject).map { lane =>
            id -> ValidationLog.read(zip,lane.text("log"),Some(lane.text("sha256")))(ValidationLog.matching(_,lines))
          }
        }
      }

  def verify(p: DraftPlan,v: Validation, archived: Boolean = false): Unit =
    val verified = receipt(p,v)
    val saved = v.receipt.getOrElse(throw InvalidEvidence("missing retained receipt"))
    // The historical index stored UTF-8 logs inline. Compare against
    // freshly verified archive bytes without expanding any old authority.
    val expected = if !archived then verified else
      val commands = verified.records("commands").map(_.select("id","source","argv","cwd","exit","ok","test_ok",
        "timeout","selection","cleanup_errors","log","sha256","environment_sha256"))
      if v.green then
        val logs = saved.obj("verified_logs")
        val index = verified.obj("verified_logs")
        check(logs.keys.toSet == index.keys.toSet && logs.fields.forall((id,line) =>
          line.asString.exists(text => Str(digest(text.getBytes(UTF_8))) == index.obj(id).field("sha256"))),
          "historical lane evidence differs from the verified archive")
      verified.remove("commands").remove("verified_logs").updated("commands" -> Arr(commands*),
        "verified_logs" -> saved.required("verified_logs"),"diagnostic_tails" -> saved.required("diagnostic_tails"))
    val hash = identityHash(saved)
    check(v.phase == ValidationPhase.linked && hash == identityHash(expected),"receipt no longer matches the observation")
    val retained = objectPath(p,hash)
    regular(retained)
    check(ImplementAuthority.hash(retained) == hash,"materialized receipt changed")

private final class ValidationRun[F[+_,+_]: IO2: BlockingIO2: Temporal2](
    lock: WriteLock,journal: DraftStore,terminal: DraftTerminal,git: DraftGit[F],services: Services[F]):
  import ValidationPhase.*
  import ValidationRun.*
  private type Result[A] = F[Diagnostic,A]
  private def io[A](body: => A): Result[A] = DraftIO[F,A](body)
  private def save(s: Preparation,v: Validation) = io {
    journal.advance(s,s.delivery.copy(validations = s.delivery.validations.init :+ v))
  }

  private def waitFor(pid: Int,until: Deadline,groups: Set[Int],stopping: Option[(String,Deadline)],
                      stderr: Path,started: Long,notice: Deadline): Result[(Int,Set[Int],Option[String])] =
    io(NativeProcess.waitExit(pid)).flatMap {
      case Some(code) =>
        val error = stopping.map(_._1).orElse(Option.when(terminal.isStopped)("interrupted"))
          .orElse(Option.when(until.isOverdue())("timed out")).orElse(Option.when(code < 0)("terminated by signal"))
        F.pure((code,groups,error))
      case None =>
        for
          current <- io {
            if stopping.exists(_._2.isOverdue()) then reject("DIRECTED_VALIDATION_UNKNOWN","private recipe did not return after interruption")
            // Track independently grouped children even if the outer group
            // exits. Only the recipe owns cleanup of the lanes it launched.
            val children = ProcessHandle.of(pid.toLong).toScala.toList.flatMap(h =>
              Using.resource(h.descendants())(_.iterator().asScala.map(_.pid().toInt).toList))
            children.flatMap(NativeProcess.observe).map(_.group).filter(_ > 1).toSet
          }
          stop <- if stopping.isDefined || !until.isOverdue() && !terminal.isStopped then F.pure(stopping)
            else io {
              NativeProcess.interruptChild(pid)
              Some((if terminal.isStopped then "interrupted" else "timed out") -> 25.seconds.fromNow)
            }
          next <- if !notice.isOverdue() then F.pure(notice) else io {
            val elapsed = (System.nanoTime()-started).nanos.toSeconds
            val activity = lastEvent(stderr).getOrElse("waiting for native exit")
            terminal.notice(s"Validation | ${elapsed}s | $activity | Ctrl+C to stop")
            10.seconds.fromNow
          }
          _ <- Temporal2[F].sleep(60.millis)
          result <- waitFor(pid,until,groups ++ current,stop,stderr,started,next)
        yield result
    }

  def execute(s: Preparation,v: Validation,gate: Preparation => Result[String]): Result[Preparation] =
    val p = s.plan
    val recipe = v.candidate.recipe
    v.phase match
      case ValidationPhase.preparing =>
        for
          before <- gate(s)
          name = "validation-" + java.lang.Long.toUnsignedString(java.util.UUID.randomUUID().getLeastSignificantBits)
          output = base(p).resolve(name)
          charged <- services.admission.charge(s,v,name)(io(services.capacity(lock.repo)), possible => io {
            Files.createDirectory(output)
            List("stdin","stdout","stderr").foreach(n => Files.createFile(output.resolve(n)))
            terminal.checkStop()
            s.budget()
            journal.advance(s,s.delivery.copy(validations = s.delivery.validations.init :+ possible))
          })
          pid <- io {
            val builder = new ProcessBuilder(recipe.argv*).directory(lock.repo.root.toFile)
            builder.environment().clear()
            recipe.env.foreach((k,value) => builder.environment().put(k,value))
            lock.verify()
            s.budget()
            terminal.checkStop()
            NativeProcess.validation(builder,lock.fd,output)
          }
          running = v.copy(phase = launch_possible,output = Some(output.getFileName.toString)).copy(pid = Some(pid))
          active <- save(charged,running)
          _ <- io(terminal.notice(s"Validation started | ${v.candidate.tip.commit} | pid $pid | $output"))
          waited <- waitFor(pid,(recipe.timeout * 1000L).min(s.remainingMs).millis.fromNow,Set(pid),None,output.resolve("stderr"),System.nanoTime(),5.seconds.fromNow)
          (exit,groups,error) = waited
          after <- git.observe(active).flatMap(_ => git.refsHash(p,s.prepared,None)).catchAll(_ => F.pure("changed"))
          execution <- io {
            val stdout = retainFile(p,output.resolve("stdout"))
            val stderr = retainFile(p,output.resolve("stderr"))
            val out = objectPath(p,stdout)
            val archive = if Files.size(out) > 65536 then None else capture(p,Files.readAllBytes(out))
            Execution(exit,error,pid,groups.toList.sorted,groups.forall(NativeProcess.groupAbsent),stdout,stderr,
              archive,before,after,System.currentTimeMillis())
          }
          recorded <- save(active,running.copy(phase = observed,observation = Some(execution)))
        yield recorded
      case ValidationPhase.launch_possible => F.fail(Diagnostic("DIRECTED_VALIDATION_EXIT_LOST",
        "validation launch possible. No durable child wait. Preserve streams and writers. No replay or promotion"))
      case ValidationPhase.observed =>
        for
          actual <- gate(s)
          result <- io {
            val observed = v.observation.getOrElse(throw InvalidEvidence("missing saved wait"))
            check(observed.after == actual,"workspace changed since validation")
            val value = receipt(p,v)
            val hash = retain(p,render(value,compact = true).getBytes(UTF_8))
            terminal.notice(s"Validation exit ${observed.exit} | receipt $hash")
            v.copy(phase = linked,receipt = Some(value))
          }
          next <- save(s,result)
        yield next
      case ValidationPhase.linked => F.fail(Diagnostic("DIRECTED_VALIDATION_ALREADY_LINKED","validation already linked"))
