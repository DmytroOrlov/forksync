package forksync

import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files,Path}
import scala.util.Using
import zio.json.*
import zio.json.ast.Json.*
import DraftIO.*
import JournalJson.*

/** The private intent is durable before permission returns. Its exact bytes
  * must occur by digest in a completed call in the sealed native export.
  * Order by permission, not by assistant part order (calls may overlap).
  */
private[forksync] object EditReceipts:
  val contract = "forksync-scala/edit-1"
  lazy val adapter = Using.resource(Option(getClass.getResourceAsStream("/observe.mjs")).getOrElse(
    reject("DIRECTED_INSTRUCTION_MISSING","missing private edit observer")))(in => String(in.readAllBytes(),UTF_8))
  lazy val hash = digest(adapter.getBytes(UTF_8))

  private def check(ok: Boolean, reason: String): Unit =
    if !ok then reject("DIRECTED_UNKNOWN_WORK",reason + ". Preserve the native evidence, index and files")

  private enum Kind derives JsonDecoder:
    @jsonHint("added") case Add
    @jsonHint("modified") case Modify
    @jsonHint("deleted") case Delete
  private case class Intent(session: String,message: String,call: String,before: List[FileDelta],
      kinds: List[Kind]) derives JsonDecoder
  private case class Outcome(intent: String,after: List[FileDelta]) derives JsonDecoder
  private case class Change(before: FileDelta,after: FileDelta)

  final case class Proof private[EditReceipts] (initial: Map[String,FileDelta],finalFiles: List[FileDelta]):
    def paths = finalFiles.map(_.path)
    def verifyDelta(actual: List[FileDelta]): Unit =
      check(actual == finalFiles.filterNot(f => initial.get(f.path).contains(f)),
        "workspace content differs from observed native effects")
    def verify(actual: List[FileDelta],originals: List[FileDelta]): Unit =
      check(initial.values.filterNot(_.mode == "deleted").toList.sortBy(_.path) == originals.sortBy(_.path),
        "native edit started from different Git bytes or mode")
      verifyDelta(actual)

  private def records(dir: Path,root: String,t: EngineeringTurn): List[String] =
    val file = dir.resolve("edit-intents")
    check(exists(file),"private edit observer did not start")
    regular(file)
    check(Files.size(file) <= 67108864L,"oversized edit evidence")
    val text = Files.readString(file)
    val lines = text.linesIterator.toList
    check(text.endsWith("\n") && lines.headOption.exists(line =>
      parse(line) == Obj("pid" -> Num(t.owned.pid),"root" -> Str(root),"index" -> Str(t.indexHash))),"wrong edit observer generation or incomplete intent")
    lines.drop(1)

  def ready(dir: Path,root: String,t: EngineeringTurn): Unit =
    check(records(dir,root,t).isEmpty,"edit permission before dispatch")

  def read(dir: Path,root: String,t: EngineeringTurn,rows: List[Obj]): Proof =
    decode(records(dir,root,t),t.session,rows)

  def decode(lines: List[String],session: String,rows: List[Obj]): Proof =
    def decoded[A: JsonDecoder](value: Obj) = value.toJson.fromJson[A].fold(
      _ => reject("DIRECTED_UNKNOWN_WORK","incomplete native edit receipt. Preserve all files"),identity)
    val completed = for
      message <- rows if message.field("type") == Str("assistant")
      part <- message.records("content") if part.field("type") == Str("tool")
      state = part.obj("state") if state.field("status") == Str("completed")
      if Set("write","edit","patch","apply_patch")(part.text("name"))
    yield
      check(state.field("input").asObject.nonEmpty,"missing native edit input")
      val evidence = state.field("metadata").asObject.flatMap(_.field("forksync").asObject)
      (message.text("id"),part.text("id")) -> decoded[Outcome](evidence.getOrElse(Obj.empty))
    val outcomes = completed.toMap
    val intents = lines.map { line =>
      val record = parse(line)
      check(!record.contains("unexpected"),"edit refused because the path had different Git bytes or mode")
      decoded[Intent](record) -> digest(line.getBytes(UTF_8))
    }
    val keys = intents.map((i,_) => (i.message,i.call))
    check(keys.distinct == keys && keys.toSet == outcomes.keySet && completed.size == keys.size,
      "permission and completed edit inventories differ")
    val changes = intents.flatMap { (i,hash) =>
      val result = outcomes(i.message -> i.call)
      check(i.session == session && result.intent == hash && i.before.nonEmpty &&
        i.before.size == i.kinds.size && i.before.size == result.after.size &&
        i.before.map(_.path).distinct.size == i.before.size,"conflicting native edit receipt")
      i.before.zip(i.kinds).zip(result.after).map { case ((before,kind),after) =>
        val name = before.path
        check(name == after.path && !ImplementAuthority.protectedPath(name) &&
          !name.contains('\u0000') && name.split("/",-1).forall(n =>
            !Set("",".","..",".git","node_modules")(n.toLowerCase(java.util.Locale.ROOT))),"unsafe native edit path")
        def valid(f: FileDelta) = if f.mode == "deleted" then f.sha256.isEmpty
          else Set("100644","100755")(f.mode) && f.sha256.matches("[0-9a-f]{64}")
        check(valid(before) && valid(after) && (kind match
          case Kind.Add => before.mode == "deleted" && after.mode == "100644"
          case Kind.Modify => before.mode != "deleted" && after.mode == before.mode
          case Kind.Delete => before.mode != "deleted" && after.mode == "deleted"
        ),"native operation contradicts observed presence or mode")
        Change(before,after)
      }
    }
    val (start,end) = changes.foldLeft((Map.empty[String,FileDelta],Map.empty[String,FileDelta])) {
      case ((first,last),Change(before,after)) =>
        val path = before.path
        check(last.get(path).forall(_ == before),"file changed between native edits")
        (if first.contains(path) then first else first.updated(path,before),last.updated(path,after))
    }
    Proof(start,end.values.toList.sortBy(_.path))
