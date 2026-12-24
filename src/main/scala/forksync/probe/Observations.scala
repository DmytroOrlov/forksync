package forksync.probe

import java.lang.foreign.{Arena, FunctionDescriptor, Linker, MemoryLayout}
import java.lang.foreign.ValueLayout.{ADDRESS, JAVA_INT, JAVA_LONG}
import java.nio.charset.StandardCharsets.ISO_8859_1
import java.nio.file.{Files, LinkOption, Path}
import scala.util.{Try, Using}
import zio.json.ast.Json.*
import JournalJson.*

final case class ProcessIdentity(start: String, uid: Int, group: Int, executable: String):
  def matches(record: Obj): Boolean =
    record.field("process_start") == Str(start) && record.field("owner_uid") == Num(uid)

class Observations:
  def owner(gitDir: Path): Option[Obj] =
    val lock = gitDir.resolve("forksync/controller.lock")
    if Files.notExists(lock, LinkOption.NOFOLLOW_LINKS) then None
    else
      require(Files.isRegularFile(lock) && lock.toRealPath() == lock)
      Option.when(NativeProcess.lockHeld(lock))(Try(parse(Files.readString(lock))).toOption).flatten

  def process(pid: Int): Option[ProcessIdentity] = Try(NativeProcess.observe(pid)).toOption.flatten
  def groupAbsent(pid: Int): Boolean = NativeProcess.groupAbsent(pid)

  def activity(root: Path, batch: Batch): Activity = batch.pending match
    case Some(Pending(_, _, Effect.Prompt(false, _))) => Activity("journal", "awaiting dispatch")
    case Some(Pending(_, _, Effect.Prompt(true, intent))) => PromptActivity.observe(batch, intent, this)
    case Some(p @ Pending(_, _, Effect.Validation(intent))) =>
      if p.effect.preparing then Activity("native validation", "preparing, recipe not launched",
        Obj("polled_at" -> now, "process_observation" -> Str("not launched")))
      else validation(root, batch.id, p.id, intent)
    case _ => batch.turns.lastOption match
      case None => Activity("journal", "unknown")
      case Some(t) => Activity("last recorded turn", s"${t.text("role")} ${t.text("status")}",
        Obj("observed_at" -> t.required("finished_at")))

  private def now: Num = Num(System.currentTimeMillis / 1000.0)

  private def validation(root: Path, batch: String, effect: String, intent: Obj): Activity =
    val record = intent.field("process").asObject
    val pid = record.flatMap(_.field("pid").asNumber).map(_.value.intValueExact)
    val current = pid.flatMap(process)
    val matched = for
      expected <- record
      observed <- current
      if observed.matches(expected) && expected.field("pgid") == Num(observed.group)
    yield expected.field("executable") == Str(observed.executable)
    val observation = matched match
      case Some(true) => "identity matched"
      case Some(false) => "generation matched; executable differs"
      case None if current.isDefined => "identity differs"
      case None => "unknown"
    val event = if matched.isDefined then "recorded process observed" else "outcome unknown"
    val fields = Obj("polled_at" -> now, "process_observation" -> Str(observation))
    val withPid = pid.fold(fields)(id => fields.add("recorded_pid", Num(id)))
    val log = Try(validationLog(root, batch, effect, intent)).getOrElse(Obj.empty)
    Activity("native validation", event, withPid.merge(log))

  private val announcement =
    """\[[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}\] (?:starting|exit=(?:None|-?[0-9]{1,10}) test_ok=(?:True|False) ok=(?:True|False))""".r

  private def validationLog(root: Path, batch: String, effect: String, intent: Obj): Obj =
    val receipts = root.resolve("receipts")
    val path = receipts.resolve(batch).resolve(effect).resolve("stderr")
    if !path.startsWith(receipts) || path.getNameCount != receipts.getNameCount + 3 ||
        intent.field("streams") != Str(path.getParent.toString) || path.toRealPath() != path || !Files.isRegularFile(path) then
      return Obj.empty
    val size = Files.size(path)
    val stamp = Files.getLastModifiedTime(path).toInstant
    val modified = stamp.getEpochSecond.toDouble + stamp.getNano / 1e9
    val fields = Obj("stderr_path" -> Str(path.toString), "stderr_bytes" -> Num(size), "stderr_modified_at" -> Num(modified))
    // Never expose arbitrary recipe output, including fragments at either edge.
    val notice = Using.resource(Files.newInputStream(path, LinkOption.NOFOLLOW_LINKS)) { stream =>
      val start = math.max(0L, size - 8192)
      stream.skipNBytes(start)
      val tail = String(stream.readNBytes((size - start).toInt), ISO_8859_1)
      tail.split("\n", -1).drop(if start > 0 then 1 else 0).dropRight(1).reverseIterator.find(announcement.matches)
    }
    notice.fold(fields)(s => fields.add("last_recipe_notice", Str(s)))

private object NativeProcess:
  private val linker = Linker.nativeLinker()
  private def call(name: String, args: MemoryLayout*)(options: Linker.Option*) =
    linker.downcallHandle(linker.defaultLookup().find(name).orElseThrow(), FunctionDescriptor.of(JAVA_INT, args*), options*)

  private lazy val info = call("proc_pidinfo", JAVA_INT, JAVA_INT, JAVA_LONG, ADDRESS, JAVA_INT)()
  private lazy val path = call("proc_pidpath", JAVA_INT, ADDRESS, JAVA_INT)()
  private lazy val open = call("open", ADDRESS, JAVA_INT)()
  private lazy val close = call("close", JAVA_INT)()
  private val errno = Linker.Option.captureCallState("errno")
  private lazy val flock = call("flock", JAVA_INT, JAVA_INT)(errno)
  private lazy val killpg = call("killpg", JAVA_INT, JAVA_INT)(errno)
  private val mac = System.getProperty("os.name") == "Mac OS X"

  // Darwin proc_bsdinfo (sys/proc_info.h). ProcessHandle truncates the
  // microsecond start time used by the controller to disambiguate PID reuse.
  def observe(pid: Int): Option[ProcessIdentity] =
    if !mac || pid <= 0 then return None
    Using.resource(Arena.ofConfined()) { arena =>
      val data = arena.allocate(136, 8)
      val executable = arena.allocate(4096)
      val copied: Int = info.invokeExact(pid, 3, 0L, data, 136).asInstanceOf[Int]
      val length: Int = path.invokeExact(pid, executable, 4096).asInstanceOf[Int]
      Option.when(copied == 136 && data.get(JAVA_INT, 12) == pid && length > 0) {
        val start = f"${data.get(JAVA_LONG, 120)}%d.${data.get(JAVA_LONG, 128)}%06d"
        ProcessIdentity(start, data.get(JAVA_INT, 20), data.get(JAVA_INT, 100), Path.of(executable.getString(0)).toRealPath().toString)
      }
    }

  def groupAbsent(pid: Int): Boolean = pid > 0 && Using.resource(Arena.ofConfined()) { arena =>
    val state = arena.allocate(Linker.Option.captureStateLayout())
    // Signal zero probes existence. Only ESRCH proves group absence.
    val result: Int = killpg.invokeExact(state, pid, 0).asInstanceOf[Int]
    result == -1 && state.get(JAVA_INT, 0) == 3
  }

  // FileChannel.tryLock uses POSIX record locks, independent of the controller's flock.
  def lockHeld(file: Path): Boolean = Using.resource(Arena.ofConfined()) { arena =>
    val state = arena.allocate(Linker.Option.captureStateLayout())
    val noFollow = if mac then 0x100 else 0x20000
    val fd: Int = open.invokeExact(arena.allocateFrom(file.toString), noFollow).asInstanceOf[Int]
    require(fd >= 0)
    try
      val result: Int = flock.invokeExact(state, fd, 1 | 4).asInstanceOf[Int] // LOCK_SH | LOCK_NB
      require(result == 0 || state.get(JAVA_INT, 0) == (if mac then 35 else 11))
      result != 0
    finally
      val closed: Int = close.invokeExact(fd).asInstanceOf[Int]
      require(closed == 0)
  }
