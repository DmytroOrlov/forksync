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

  def unchanged(path: Path,now: Long): Option[Long] =
    try
      regular(path)
      val delta = now - Files.getLastModifiedTime(path,java.nio.file.LinkOption.NOFOLLOW_LINKS).toMillis
      Option.when(delta >= 0)(delta)
    catch case _: java.io.IOException | _: Rejected => None

  def retainFile(p: DraftPlan,actual: Path): String =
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
      // Disclose only the attested fields from the archive. A planned tool,
      // a preflight or a different formatter cannot create this observation.
      val procedure = p.delivery.flatMap(_.procedure)
      val formatter = for
        _ <- procedure
        expected <- p.deliveryPolicy.publicTool("RUSTFMT_BIN")
        tools <- r.field("tools").asObject
        actual <- tools.field("rustfmt").asObject
        identity = actual.select("path","sha256") if identity == expected.fields
      yield identity
      val generated = procedure.forall { grant =>
        formatter.isDefined && grant.steps.forall { step =>
          step.lanes.forall(ids.contains) && commands.find(_.text("id") == step.lanes.head).exists { c =>
            val required = step.signals.toSet
            ValidationLog.read(zip,c.text("log"),Some(c.text("sha256")))(ValidationLog.signals(_,required)) == required
          }
        }
      }
      val complete = generated && o.error.isEmpty && covered && o.exit >= 0 && intact(r) && r.field("status") == Str("NATIVE_PROFILE_RESULTS_COLLECTED") &&
        r.field("error") == Null && lanes.forall(_.complete) && r.get("all_selected_commands_green").forall(_ == Bool(passed)) &&
        ((o.exit == 0) == passed)
      val approved = p.delivery.toList.flatMap(_.upstream).map(_.lane)
      val compare = lanes.filter(l => complete && !l.success && approved.contains(l.id)).map(_.id)
      val verified = if complete && (o.exit == 0 || compare.nonEmpty) then lanes.filter(_.success).map(l => l.id -> l.index) else Nil
      val excerpts = lanes.flatMap(l => l.excerpt.map(s => l.id -> l.index.add("tail",Str(s))))
      val result = Obj("receipt_id" -> Str(v.id),"commit" -> Str(tip.commit),"tree" -> Str(tip.tree),"parent" -> Str(v.candidate.parent),
        "readiness" -> Str(v.readiness),"observed_ms" -> Num(o.observedMs),"execution" -> parse(o.toJson),
        "invocation" -> v.candidate.recipe.fields,"guide_sha256" -> Str(p.input("docs/fork/validation.md").sha256),
        "recipe_sha256" -> Str(v.candidate.recipe.sha256),"archive_sha256" -> Str(archive),
        "exit_code" -> Num(o.exit),"execution_complete" -> Bool(complete),"cleanup_verified" -> Bool(true),
        "native" -> r.select("source","status","exit","pending","error","interrupted","all_selected_commands_green"),
        "commands" -> Arr(commands.map { c =>
          val lane = c.select("id","source","argv","cwd","exit","ok","test_ok","timeout","selection",
            "interrupted","truncated","incomplete","log_truncated","cleanup_errors","log","sha256")
            .add("environment_sha256",Str(identityHash(c.obj("environment"))))
          if p.delivery.exists(_.execution.isDefined) && Timing.laneMs(c).isDefined then lane.add("seconds",c.field("seconds"))
          else lane
        }*),
        "verified_logs" -> Obj(verified*))
      val attested = formatter.filter(_ => complete && p.runtime.exists(_.reports == ReportContract.Handoff))
        .fold(result)(tool => result.add("tools",Obj("rustfmt" -> tool)))
      val details = if complete && excerpts.nonEmpty then attested.add("failure_excerpts",Obj(excerpts*)) else attested
      if compare.isEmpty then details else details.add("compare_lanes",Arr(compare.map(Str(_))*))
    }

  def stages(p: DraftPlan,e: Execution,grant: PackageScript): Boolean =
    val required = grant.signals.toSet
    val found = List(e.stdout,e.stderr).flatMap { hash =>
      val file = objectPath(p,hash)
      regular(file)
      val md = java.security.MessageDigest.getInstance("SHA-256")
      val hits = Using.resource(new java.security.DigestInputStream(Files.newInputStream(file),md))(
        ValidationLog.signals(_,required))
      check(java.util.HexFormat.of().formatHex(md.digest()) == hash,"procedure stream changed")
      hits
    }
    found.toSet == required

  def excerpt(p: DraftPlan,hash: String): String =
    val file = objectPath(p,hash)
    regular(file)
    check(ImplementAuthority.hash(file) == hash,"comparison stream changed")
    Using.resource(Files.newInputStream(file))(in => ValidationLog.tail(in,Files.size(file)))

  // A display tail cannot authorize an executable. Decode the complete
  // retained document, including on replay, without consulting the shell.
  def preparedPaths(p: DraftPlan,e: Execution): Map[String,String] =
    val file = objectPath(p,e.stdout)
    regular(file)
    check(Files.size(file) <= ImplementAuthority.promptBytes,"oversized preparation tool map")
    val bytes = Files.readAllBytes(file)
    check(digest(bytes) == e.stdout,"preparation stdout changed")
    DeliveryApproval.toolPaths(text(bytes),p.checkout)

  def verifyComparison(p: DraftPlan,c: Comparison): Unit =
    c.observation.foreach { o =>
      check(c.valid && p.deliveryPolicy.upstream.contains(c.check) && c.source.commit == p.endpoint &&
        c.stdoutTail.contains(excerpt(p,o.stdout)) && c.stderrTail.contains(excerpt(p,o.stderr)),
        "comparison authority, source, cleanup or diagnostic differs")
    }

  private final case class Lane(id: String,complete: Boolean,success: Boolean,index: Obj,excerpt: Option[String])

  def lines(p: DraftPlan,v: Validation,needed: Map[String,Set[String]]): Map[String,Set[String]] =
    if !v.complete || needed.isEmpty then Map.empty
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
                      stderr: Path,started: Long,notice: Deadline,label: String): Result[(Int,Set[Int],Option[String])] =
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
            val silence = unchanged(stderr,System.currentTimeMillis()).fold("")(ms => s" | ${ms/1000}s since last stderr change")
            terminal.notice(s"$label | ${elapsed}s | $activity$silence | ${until.timeLeft.toSeconds.max(0L)}s remaining | Ctrl+C to stop")
            10.seconds.fromNow
          }
          _ <- Temporal2[F].sleep(60.millis)
          result <- waitFor(pid,until,groups ++ current,stop,stderr,started,next,label)
        yield result
    }

  // Procedure children inherit the same repository lock and use the same
  // group observation, real wait and retained streams as full validation.
  def procedure(s: Preparation,invocation: ProcedureCommand): Result[Execution] =
    val ProcedureCommand(command,cwd,env,label,_) = invocation
    val p = s.plan
    val output = base(p).resolve(label)
    val started = System.nanoTime()
    val until = (p.engineering.turnSeconds * 1000L).min(s.remainingMs).millis.fromNow
    for
      pid <- io {
        directory(cwd)
        Files.createDirectory(output)
        List("stdin","stdout","stderr").foreach(n => Files.createFile(output.resolve(n)))
        val builder = new ProcessBuilder(command*).directory(cwd.toFile)
        builder.environment().clear()
        env.foreach((k,value) => builder.environment().put(k,value))
        services.capacity(lock.repo).requireReserve()
        lock.verify()
        p.deliveryPolicy.verify(p.engineering)
        journal.verify(s)
        s.budget()
        terminal.checkStop()
        terminal.notice(s"$label | ${command.mkString(" ")} | $cwd")
        NativeProcess.validation(builder,lock.fd,output)
      }
      waited <- waitFor(pid,until,Set(pid),None,output.resolve("stderr"),started,5.seconds.fromNow,label)
      (code,groups,error) = waited
      observation <- io {
        val duration = (System.nanoTime()-started).nanos.toMillis
        val stdout = retainFile(p,output.resolve("stdout"))
        val stderr = retainFile(p,output.resolve("stderr"))
        val released = groups.forall(NativeProcess.groupAbsent)
        terminal.notice(s"$label | exit $code | released $released | ${duration/1000.0}s")
        Execution(code,error,pid,groups.toList.sorted,released,stdout,stderr,None,s.anchor.commit,
          s.anchor.commit,System.currentTimeMillis(),Some(duration))
      }
    yield observation

  // One comparison per approved operation and E, reused across repairs.
  // Losing the wait leaves the effect pending. No new caller can launch it.
  def compare(s: Preparation,writes: PreparationRun[F],gate: Preparation => Result[Unit]): Result[Preparation] =
    val p = s.plan
    val d = s.delivery
    val root = base(p).resolve("upstream")
    val local = List("-C",root.toString)
    def command(state: Preparation,args: List[String]) = writes.write(state,args).flatMap { r =>
      if r.code == 0 then F.pure(String(r.stdout,UTF_8).stripSuffix("\n"))
      else F.fail(Diagnostic("DIRECTED_COMPARISON_FAILED","cannot prepare or verify the independent upstream checkout"))
    }
    def clean(state: Preparation,source: Revision): Result[Unit] = for
      _ <- io(directory(root))
      identity <- command(state,local ++ List("rev-parse","--show-toplevel","HEAD","HEAD^{tree}"))
      files <- command(state,local ++ List("status","--porcelain=v2","--ignored=matching","--untracked-files=all"))
      _ <- io(check(identity.linesIterator.toList == List(root.toString,source.commit,source.tree) && files.isEmpty,
        "comparison requires unchanged clean E"))
    yield ()
    def record(c: Comparison) = journal.advance(s,d.copy(comparisons = Some(d.probes :+ c)))
    for
      _ <- F.ifThenFail(d.pendingComparison.nonEmpty)(Diagnostic("DIRECTED_COMPARISON_UNKNOWN",
        "comparison may have launched without a retained exit. Preserve the streams and checkout. No retry"))
      _ <- gate(s)
      tree <- git.cmd("rev-parse",p.endpoint + "^{tree}")
      probe <- io {
        val lane = d.missingComparison.getOrElse(throw InvalidEvidence("missing lane"))
        val selected = p.deliveryPolicy.upstream.find(_.lane == lane).getOrElse(throw InvalidEvidence("comparison grant"))
        Comparison(d.turns.size,EngineeringTurn.id("e-"),selected,Revision(tree.output,p.endpoint))
      }
      intent <- io {
        services.capacity(lock.repo).requireReserve()
        s.budget()
        terminal.checkStop()
        record(probe)
      }
      _ <- if d.probes.nonEmpty then F.unit else for
        _ <- io(Files.createDirectory(root))
        format = if p.endpoint.length == 40 then "sha1" else "sha256"
        _ <- command(intent,local ++ List("init","--quiet","--object-format="+format))
        _ <- io(Invocation.write(root.resolve(".git/objects/info/alternates"),
          (lock.repo.gitDir.resolve("objects").toString + "\n").getBytes(UTF_8)))
        _ <- command(intent,local ++ List("switch","--detach","--quiet",p.endpoint))
      yield ()
      _ <- clean(intent,probe.source)
      _ <- gate(intent)
      output = base(p).resolve(probe.id)
      check = probe.check
      until = (check.seconds * 1000L).min(intent.remainingMs).millis.fromNow
      started = System.nanoTime()
      pid <- io {
        val cwd = root.resolve(check.workdir).normalize()
        directory(cwd)
        Files.createDirectory(output)
        List("stdin","stdout","stderr").foreach(n => Files.createFile(output.resolve(n)))
        val builder = new ProcessBuilder(check.argv*).directory(cwd.toFile)
        builder.environment().clear()
        p.deliveryPolicy.environment.foreach((k,value) => builder.environment().put(k,value))
        terminal.notice(s"Compare ${check.lane} on clean E | ${check.seconds}s limit | $output")
        check.verify()
        journal.verify(intent)
        intent.budget()
        terminal.checkStop()
        NativeProcess.validation(builder,lock.fd,output)
      }
      waited <- waitFor(pid,until,Set(pid),None,output.resolve("stderr"),started,5.seconds.fromNow,"Upstream " + check.lane)
      (code,groups,error) = waited
      duration = (System.nanoTime()-started).nanos.toMillis
      unchanged <- clean(intent,probe.source).attempt
      saved <- io {
        val stdout = retainFile(p,output.resolve("stdout"))
        val stderr = retainFile(p,output.resolve("stderr"))
        val execution = Execution(code,error,pid,groups.toList.sorted,groups.forall(NativeProcess.groupAbsent),
          stdout,stderr,None,p.endpoint,if unchanged.isRight then p.endpoint else "changed",System.currentTimeMillis(),Some(duration))
        val observed = probe.copy(observation = Some(execution),stdoutTail = Some(excerpt(p,stdout)),stderrTail = Some(excerpt(p,stderr)))
        terminal.notice(s"Comparison ${check.lane} | exit $code | ${duration/1000.0}s")
        journal.advance(intent,d.copy(comparisons = Some(d.probes :+ observed)))
      }
    yield saved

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
          startedMs = System.currentTimeMillis()
          started = System.nanoTime()
          until = (recipe.timeout * 1000L).min(s.remainingMs).millis.fromNow
          pid <- io {
            val builder = new ProcessBuilder(recipe.argv*).directory(lock.repo.root.toFile)
            builder.environment().clear()
            recipe.env.foreach((k,value) => builder.environment().put(k,value))
            lock.verify()
            s.budget()
            terminal.checkStop()
            NativeProcess.validation(builder,lock.fd,output)
          }
          running = v.copy(phase = launch_possible,output = Some(name),pid = Some(pid),startedMs = Some(startedMs))
          active <- save(charged,running)
          _ <- io(terminal.notice(s"Validation started | ${v.candidate.tip.commit} | pid $pid | $output"))
          waited <- waitFor(pid,until,Set(pid),None,output.resolve("stderr"),started,5.seconds.fromNow,"Validation")
          duration = (System.nanoTime()-started).nanos.toMillis
          (exit,groups,error) = waited
          after <- git.observe(active).flatMap(_ => git.refsHash(p,s.anchor,None)).catchAll(_ => F.pure("changed"))
          execution <- io {
            val stdout = retainFile(p,output.resolve("stdout"))
            val stderr = retainFile(p,output.resolve("stderr"))
            val out = objectPath(p,stdout)
            val archive = if Files.size(out) > 65536 then None else capture(p,Files.readAllBytes(out))
            Execution(exit,error,pid,groups.toList.sorted,groups.forall(NativeProcess.groupAbsent),stdout,stderr,
              archive,before,after,System.currentTimeMillis(),Some(duration))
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
            terminal.notice(s"Validation exit ${observed.exit} | ${observed.durationMs.fold("duration unavailable")(ms => s"${ms/1000.0}s")} | receipt $hash")
            v.copy(phase = linked,receipt = Some(value))
          }
          next <- save(s,result)
        yield next
      case ValidationPhase.linked => F.fail(Diagnostic("DIRECTED_VALIDATION_ALREADY_LINKED","validation already linked"))
