package forksync

import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.Path
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*

private[forksync] object ImplementResult:
  private val formal = """(?m)^[ \t]*(?:```|~~~|\{(?=[ \t]*(?:["'}]|[\w$-]+[ \t]*:|\r?$))|\[(?=[ \t]*(?:\{|\r?$)))|\{(?=[ \t\r\n]*")""".r
  private val fence = """(?m)^[ \t]*```(?:json)?[ \t]*\r?\n""".r
  private val close = """(?m)^[ \t]*```[ \t]*\r?$""".r
  private def whitespace(c: Char) = " \t\r\n".contains(c)
  private def check(ok: Boolean): Unit = if !ok then throw InvalidEvidence("IMPLEMENT result")

  // Scan across parts only to detect competing reports. The last substantive
  // text part alone must contain a complete decision.
  def extract(parts: List[String]): Option[(Obj,Obj)] =
    try
      val text = parts.lastOption.getOrElse(throw InvalidEvidence("missing decision"))
      val joined = parts.mkString("\n")
      val opening = formal.findFirstMatchIn(joined).map(_.start).getOrElse(throw InvalidEvidence("missing decision"))
      val offset = opening - (joined.length - text.length)
      check(offset >= 0 && text.getBytes(UTF_8).length <= 4194304)
      val region = text.drop(offset)
      val (form,start,end) = fence.findPrefixMatchOf(region) match
        case Some(header) =>
          val body = region.drop(header.end)
          val footer = close.findFirstMatchIn(body).getOrElse(throw InvalidEvidence("unterminated fence"))
          check(body.drop(footer.end).forall(whitespace))
          ("fenced", offset + header.end, offset + header.end + footer.start)
        case None =>
          val prefix = text.take(offset)
          val standalone = prefix.forall(whitespace)
          check(standalone || """\n[ \t]*\r?\n\z""".r.findFirstIn(prefix).isDefined)
          (if standalone then "standalone" else "paragraph", offset, text.length)
      val fragment = text.substring(start, end).dropWhile(whitespace).reverse.dropWhile(whitespace).reverse
      val raw = parse(fragment)
      val begin = text.take(text.indexOf(fragment,start)).getBytes(UTF_8).length
      val bytes = fragment.getBytes(UTF_8)
      val proof = Obj("grammar" -> Str("forksync-text/2"), "representation" -> Str(form),
        "start_byte" -> Num(begin), "end_byte" -> Num(begin + bytes.length), "fragment_sha256" -> Str(digest(bytes)),
        "result_sha256" -> Str(identityHash(raw)))
      Some((raw,proof))
    catch case _: InvalidEvidence => None

  def report(parts: List[String], slots: Int): Option[(String,List[String],Obj)] =
    try extract(parts).map { (raw,proof) =>
      def valid(s: String) = !s.contains('\u0000') && UTF_8.newEncoder().canEncode(s) && s.strip().nonEmpty
      val echo = raw.get("previous_owners")
      check(echo.forall(v => slots > 0 && v == Obj.empty && raw.field("owners").asObject.isDefined))
      val value = raw.remove("previous_owners")
      val Review.Implementation(status,remaining,blockers) = Review.implementation(value)
      val optional = Option.when(slots > 0 && status == "ready_for_acceptance")("owners").toSet
      check(value.keys.toSet.subsetOf(Review.implKeys ++ optional) && value.field("findings_addressed") == Arr())
      value.get("owners").foreach { _ =>
        def slot(v: zio.json.ast.Json, level: Int): Boolean =
          positive(v).exists(_ <= slots) || (level > 0 && v.asArray.exists(xs => xs.nonEmpty && xs.forall(slot(_,level-1))))
        check(value.obj("owners").fields.forall((k,v) => valid(k) && !k.startsWith("/") && !k.split("/").exists(Set("..",".")) && (v == Str("reference") || slot(v,2))))
      }
      (status, remaining ++ blockers, if echo.isEmpty then proof else proof.updated("ignored_input_echo" -> Str("previous_owners"),"result_sha256" -> Str(identityHash(value))))
    }
    catch case _: InvalidEvidence => None

  private def requireLineage(valid: Boolean): Unit =
    if !valid then reject("AUTH_ATTRIBUTION_AMBIGUOUS", "native history does not identify just the authorized turn")
  // Reopening ACCEPT under its next generation changes the server-owned
  // temp directory. Keep the notice in the export and compare it on every
  // subsequent read. It is not a user message or an assistant decision.
  def interval(p: DraftPlan,t: EngineeringTurn,rows: List[Obj]): List[Obj] =
    rows match
      case notice :: rest if notice.field("type") == Str("system") && t.purpose.review =>
        val tmp = s"${p.checkout}/.git/forksync-directed/${p.id}/turn-${t.number}/tmp/opencode"
        val meta = notice.obj("metadata")
        requireLineage(meta.field("notice") == Str("instructions") && meta.field("instructionSources") == Arr(Str("core/temp-dir")) &&
          meta.obj("instructionDelta").keys.toSet == Set("core/temp-dir") &&
          notice.field("text") == Str(s"Prefer $tmp over generic system temporary directories such as /tmp; it is pre-created and approved for external access."))
        rest
      case _ => rows

  def correlate(t: EngineeringTurn, rows: List[Obj]): Unit =
    requireLineage(rows.headOption.exists(m => m.field("type") == Str("user") && m.field("id") == Str(t.message) &&
      m.field("text") == Str(t.prompt) && m.field("metadata") == t.metadata &&
      List("files","agents","skills").forall(k => m.get(k).forall(v => v == Null || v == Arr()))))
    val ids = rows.map(_.text("id"))
    requireLineage(ids.forall(_.nonEmpty) && ids.distinct == ids && rows.forall(_.get("sessionID").forall(_ == Str(t.session))) &&
      !rows.tail.exists(_.field("type") == Str("user")))

  private final case class Transcript(raw: TurnResult, decision: Option[List[String]], assistants: List[Obj], checks: List[Focused])
  private def transcript(p: DraftPlan,t: EngineeringTurn,exportRows: List[Obj],hash: String): Transcript =
    val rows = interval(p,t,exportRows)
    correlate(t,rows)
    requireLineage(rows.size >= 2)
    val idle = rows.last
    val outcome = idle.text("outcome")
    val messages = rows.tail.init
    requireLineage(idle.text("type") == "idle" && Set("succeeded","failed","interrupted")(outcome) &&
      messages.forall(m => Set("assistant","synthetic","compaction")(m.text("type"))))
    val assistants = messages.filter(_.text("type") == "assistant")
    requireLineage(assistants.nonEmpty || outcome != "succeeded")
    val attempts = List.newBuilder[Focused]
    val tools = assistants.flatMap { m =>
      requireLineage(m.field("agent") == Str("build") && m.field("model") == p.engineering.binding &&
        m.obj("time").number("completed").signum > 0 && m.text("finish").nonEmpty)
      m.records("content").flatMap { part =>
        part.text("type") match
          case "tool" =>
            requireLineage(t.purpose != Purpose.Clarify)
            val state = part.obj("state")
            requireLineage(Set("completed","error","cancelled")(state.text("status")))
            val name = part.text("name")
            if name == "shell" && p.delivery.exists(_.focused.nonEmpty) then attempts += Focused.read(p,m.text("id"),part)
            else
              requireLineage(Set("read","glob","grep","edit","write","patch","apply_patch")(name) || state.text("status") != "completed")
              requireLineage(!t.purpose.review || state.text("status") != "completed" || Set("read","glob","grep")(name))
            Option.when(state.text("status") == "completed")(name).toList
          case "reasoning" | "text" => Nil
          case _ => throw InvalidEvidence("assistant part")
      }
    }
    val decision = for
      last <- messages.reverse.dropWhile(m => m.field("type") == Str("compaction") && m.field("status") == Str("completed")).headOption if outcome == "succeeded" && idle.field("error") == Null &&
        last.text("type") == "assistant" && last.field("finish") == Str("stop") && last.field("error") == Null
      parts = last.records("content")
      texts = parts.zipWithIndex.collect { case (part,i) if part.text("type") == "text" && part.text("text").strip().nonEmpty => part.text("text") -> i }
      (_,position) <- texts.lastOption if position > parts.lastIndexWhere(_.field("type") == Str("tool"))
    yield texts.map(_._1)
    val raw = TurnResult(outcome,idle.text("id"),hash,"incomplete",Nil,tools,None)
    Transcript(raw,decision,assistants,attempts.result())

  // Verify the exact answer bytes and native tool history. Archive reads
  // never reinterpret a pre-index citation under a newer evidence policy.
  def historical(p: DraftPlan,t: EngineeringTurn,rows: List[Obj],hash: String): Boolean =
    val Transcript(raw,parts,_,checks) = transcript(p,t,rows,hash)
    val verified = for
      x <- t.dispatch
      saved <- t.result if saved.messagesHash == hash && saved.idle == raw.idle && saved.outcome == raw.outcome &&
        saved.tools == raw.tools && saved.focused.getOrElse(Nil) == checks
      (value,fragment) <- parts.flatMap(extract)
      proof <- saved.proof if proof.field("fragment_sha256") == fragment.field("fragment_sha256")
      decision <- saved.decision if proof.field("result_sha256") == Str(identityHash(decision))
    yield saved.report != "pass" || x.purpose.review && value.field("verdict") == Str("pass") &&
      value.field("review_ref") == Str(x.ref) && value.field("purpose") == Str(x.purpose.label) &&
      value.remove("resolved_finding_ids") == decision.remove("resolved_finding_ids")
    verified.contains(true)

  def terminal(p: DraftPlan,t: EngineeringTurn,exportRows: List[Obj],hash: String): TurnResult =
    val Transcript(raw,decision,assistants,checks) = transcript(p,t,exportRows,hash)
    t.dispatch match
      case None => decision.flatMap(report(_,p.history.ids.size)).fold(raw) { (status,remaining,proof) =>
        raw.copy(report = status,obligations = remaining,proof = Some(proof))
      }
      case Some(dispatch) =>
        val facts = Progress.observations(p.checkout,assistants,checks,canonicalPaths = p.deliveryPolicy.evidence.isDefined)
        val base = raw.copy(observations = Some(facts.map(_.text("sha256"))),focused = Option.when(checks.nonEmpty)(checks))
        decision.flatMap(extract).fold(base) { (value,proof) =>
          val evidence = if facts.isEmpty then proof else proof.add("discoveries",Arr(facts*))
          Review.decode(p,dispatch,value,evidence,base,t.message)
        }

  private val mismatch = Diagnostic("DIRECTED_UNKNOWN_WORK",
    "workspace bytes do not match the native edit records. Preserve uncheckpointed work")
  private def expect(ok: Boolean): Unit = if !ok then throw Rejected(mismatch)

  // A file name alone cannot explain an edit made before controller death.
  // Reconstruct the native tool's recorded line changes on checkpoint zero.
  // Reject truncated or lossy evidence instead of guessing from the worktree.
  private val hunk = """@@ -(\d+),(\d+) \+(\d+),(\d+) @@.*""".r
  private[forksync] def replay(original: String, patch: String): String =
    val old = original.linesWithSeparators.buffered
    val output = new StringBuilder()
    val lines = patch.split("\n").iterator.drop(4).buffered
    var consumed = 0
    var emitted = 0
    var minus = 0
    var plus = 0
    var started = false
    def number(s: String) = s.toIntOption.getOrElse(throw Rejected(mismatch))
    def next(): String =
      expect(old.hasNext)
      consumed += 1
      old.next()
    while lines.hasNext do
      lines.next() match
        case hunk(line,count,target,added) =>
          expect(minus == 0 && plus == 0)
          started = true
          minus = number(count.nn)
          plus = number(added.nn)
          val at = number(line.nn) - (if minus == 0 then 0 else 1)
          expect(at >= consumed)
          emitted += at - consumed
          expect(emitted == number(target.nn) - (if plus == 0 then 0 else 1))
          while consumed < at do output.append(next())
        case value =>
          expect(value.nonEmpty && " +-".contains(value.head))
          val end = if lines.headOption.contains("\\ No newline at end of file") then
            lines.next()
            ""
          else "\n"
          val text = value.tail + end
          if value.head != '+' then expect(next() == text)
          if value.head != '+' then minus -= 1
          if value.head != '-' then
            plus -= 1
            emitted += 1
            output.append(text)
          expect(minus >= 0 && plus >= 0)
    expect(started && minus == 0 && plus == 0)
    output.append(old.mkString).toString

  final case class FileContent(mode: String, text: String)
  private sealed trait Edit
  private case class Write(path: String, text: String) extends Edit
  private case class Patch(source: String, path: String, diff: String, status: String) extends Edit

  // Read every affected checkpoint entry, including paths no longer visible
  // to Git. In particular a move consumes its source as well as its target.
  final class Edits private[ImplementResult] (private val edits: List[Edit]):
    val paths = edits.flatMap {
      case Write(name,_) => List(name)
      case Patch(from,to,_,_) => List(from,to)
    }.distinct.sorted

    def attribute(changes: List[FileDelta], originals: Map[String,FileContent]): Map[String,FileContent] =
      val after = edits.foldLeft(originals) {
        case (files, Write(path,text)) =>
          files.updated(path, FileContent(files.get(path).fold("100644")(_.mode), text))
        case (files, Patch(from,to,diff,status)) =>
          val before = files.get(from)
          expect(status match
            case "added" => before.isEmpty && from == to
            case "deleted" => before.nonEmpty && from == to
            case "modified" => before.nonEmpty && (from == to || !files.contains(to))
            case _ => false)
          val original = before.fold("")(_.text)
          val text = if diff.isEmpty then original else replay(original,diff)
          if status == "deleted" then
            expect(from == to && before.isDefined && text.isEmpty)
            files - from
          else (files - from).updated(to,FileContent(before.fold("100644")(_.mode), text))
      }
      val expected = paths.filter(path => originals.get(path) != after.get(path)).map { path =>
        after.get(path) match
          case None => FileDelta(path,"deleted","")
          case Some(file) =>
            expect(UTF_8.newEncoder().canEncode(file.text))
            FileDelta(path,file.mode,digest(file.text.getBytes(UTF_8)))
      }
      expect(expected == changes)
      after

  def edits(root: Path, rows: List[Obj]): Edits =
    def relative(name: String): String =
      val file = root.resolve(name).normalize()
      expect(file != root && file.startsWith(root) && UTF_8.newEncoder().canEncode(name))
      root.relativize(file).toString
    val tools = for
      m <- rows if m.field("type") == Str("assistant")
      tool <- m.records("content") if tool.field("type") == Str("tool") && tool.obj("state").field("status") == Str("completed")
    yield tool
    new Edits(tools.flatMap { tool =>
      val state = tool.obj("state")
      tool.text("name") match
        case "write" =>
          val input = state.obj("input")
          expect(UTF_8.newEncoder().canEncode(input.text("content")) && !input.text("content").contains(0.toChar))
          List(Write(relative(input.text("path")),input.text("content")))
        case "edit" | "patch" | "apply_patch" =>
          val files = state.obj("metadata").records("files")
          expect(files.nonEmpty && state.obj("metadata").field("truncated") != Bool(true))
          files.map { diff =>
            val name = relative(diff.text("file"))
            val patch = diff.text("patch")
            expect(patch.startsWith("Index: ") && UTF_8.newEncoder().canEncode(patch))
            val label = patch.takeWhile(_ != '\n').drop(7)
            val source = relative(label)
            val headerOnly = patch.split("\n").length == 4
            if headerOnly then
              expect(diff.field("additions") == Num(0) && diff.field("deletions") == Num(0) &&
                patch.linesIterator.drop(2).toList == List("--- " + label,"+++ " + label))
            Patch(source,name,if headerOnly then "" else patch,diff.text("status"))
          }
        case _ => Nil
    })
