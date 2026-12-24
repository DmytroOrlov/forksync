package forksync

import izumi.functional.bio.{Async2, BlockingIO2, F, Fork2, Temporal2}
import java.io.IOException
import java.nio.charset.StandardCharsets.{ISO_8859_1, UTF_8}
import java.nio.file.{Files, InvalidPathException, LinkOption, Path}
import scala.util.Using
import zio.json.ast.Json
import Json.*
import JournalJson.*

final case class ProcessId private (value: Int)

object ProcessId:
  def decode(value: Json): Option[ProcessId] =
    for
      number <- value.asNumber
      n = number.value
      // Python distinguishes an integer PID from a numerically equal JSON float.
      if n.scale == 0 && n.signum > 0 && n.compareTo(java.math.BigDecimal.valueOf(Int.MaxValue)) <= 0
    yield ProcessId(n.intValueExact)

final case class ProcessIdentity(start: String, uid: Int, group: Int, executable: String):
  def matches(record: Obj): Boolean =
    record.field("process_start") == Str(start) && record.field("owner_uid") == Num(uid)

class Observations[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2]:
  def lock(gitDir: Path): RepositoryLock =
    import RepositoryLock.*
    val directory = gitDir.resolve("forksync")
    val file = directory.resolve("controller.lock")
    if Files.isSymbolicLink(directory) || Files.isRegularFile(directory) then Unknown
    else if Files.notExists(file, LinkOption.NOFOLLOW_LINKS) then Free(None)
    else if !Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS) then Unknown
    else
      // Read the write time first. A controller can refresh the file and
      // release the lock without changing a single journal row.
      val written = try Some(Files.getLastModifiedTime(file, LinkOption.NOFOLLOW_LINKS))
        catch case _: IOException => None
      NativeProcess.lockHeld(file) match
        case Some(false) if written.isDefined => Free(written)
        // The controller truncates the file before refreshing the owner hint.
        case Some(true) => Held(readOwner(file))
        case _ => Unknown

  private def readOwner(file: Path): Option[Obj] =
    try
      Using.resource(Files.newInputStream(file, LinkOption.NOFOLLOW_LINKS)) { in =>
        val text = UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(in.readAllBytes()))
        Some(parse(text.toString))
      }
    catch case _: IOException | _: InvalidEvidence => None

  def process(pid: ProcessId): Option[ProcessIdentity] =
    try NativeProcess.observe(pid.value)
    catch case _: IOException | _: InvalidPathException => None

  def groupAbsent(pid: ProcessId): Boolean = NativeProcess.groupAbsent(pid.value)

  def activity(root: Path, batch: Batch): F[Throwable, Activity] = batch.pending match
    case Some(Pending(_, _, Effect.Prompt(true, intent))) => PromptActivity.observe(batch, intent, this)
    case _ => BlockingIO2[F].syncBlocking(localActivity(root, batch))

  private def localActivity(root: Path, batch: Batch): Activity = batch.pending match
    case Some(Pending(_, _, Effect.Prompt(false, _))) => Activity("journal", "awaiting dispatch")
    case Some(Pending(_, _, Effect.PreparingValidation)) =>
      Activity("native validation", "preparing, recipe not launched",
        Obj("polled_at" -> now, "process_observation" -> Str("not launched")))
    case Some(Pending(id, _, Effect.Validation(intent))) => validation(root, batch.id, id, intent)
    case _ => batch.turns.lastOption match
      case None => Activity("journal", "unknown")
      case Some(t) => Activity("last recorded turn", s"${t.text("role")} ${t.text("status")}",
        Obj("observed_at" -> t.required("finished_at")))

  private def now: Num = Num(System.currentTimeMillis / 1000.0)

  private def validation(root: Path, batch: String, effect: String, intent: Obj): Activity =
    val record = intent.field("process").asObject
    val pid = record.flatMap(r => ProcessId.decode(r.field("pid")))
    val current = pid.flatMap(process)
    val matched = for
      expected <- record
      observed <- current
      if observed.matches(expected) && ProcessId.decode(expected.field("pgid")).exists(_.value == observed.group)
    yield expected.field("executable") == Str(observed.executable)
    val observation = matched match
      case Some(true) => "identity matched"
      case Some(false) => "generation matched; executable differs"
      case None if current.isDefined => "identity differs"
      case None => "unknown"
    val event = if matched.isDefined then "recorded process observed" else "outcome unknown"
    val fields = Obj("polled_at" -> now, "process_observation" -> Str(observation))
    val withPid = pid.fold(fields)(id => fields.add("recorded_pid", Num(id.value)))
    val log = try validationLog(root, batch, effect, intent)
      catch case _: IOException | _: InvalidPathException => Obj.empty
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
