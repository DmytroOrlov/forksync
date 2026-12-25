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
  def report(parts: List[String], slots: Int): Option[(String,List[String],Obj)] =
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
      def valid(s: String) = !s.contains('\u0000') && UTF_8.newEncoder().canEncode(s) && s.strip().nonEmpty
      val echo = raw.get("previous_owners")
      check(echo.forall(v => slots > 0 && v == Obj.empty && raw.field("owners").asObject.isDefined))
      val value = raw.remove("previous_owners")
      val status = value.text("status")
      val fields = Set("schema_version","status","summary","remaining_obligations","findings_addressed","blockers","knowledge_proposals")
      val optional = Option.when(slots > 0 && status == "ready_for_acceptance")("owners").toSet
      check(value.keys.toSet.subsetOf(fields ++ optional) && value.field("schema_version") == Str("forksync-implement-result/1"))
      check(valid(value.text("summary")) && value.field("findings_addressed") == Arr())
      def strings(key: String) = value.required(key).asArray.getOrElse(throw InvalidEvidence(key)).toList.map(v =>
        v.asString.filter(valid).getOrElse(throw InvalidEvidence(key)))
      val remaining = strings("remaining_obligations")
      val blockers = strings("blockers")
      val proposals = value.obj("knowledge_proposals")
      check(proposals.keys.toSet.subsetOf(Set("seams","keepers")) && proposals.values.forall(_.asString.exists(valid)))
      value.get("owners").foreach { _ =>
        def slot(v: zio.json.ast.Json, level: Int): Boolean =
          ProcessId.decode(v).exists(_.value <= slots) || (level > 0 && v.asArray.exists(xs => xs.nonEmpty && xs.forall(slot(_,level-1))))
        check(value.obj("owners").fields.forall((k,v) => valid(k) && !k.startsWith("/") && !k.split("/").exists(Set("..",".")) && (v == Str("reference") || slot(v,2))))
      }
      check(status match
        case "hold" => blockers.nonEmpty
        case "continue" => remaining.nonEmpty && blockers.isEmpty
        case "ready_for_acceptance" => remaining.isEmpty && blockers.isEmpty
        case _ => false)
      val begin = text.take(text.indexOf(fragment,start)).getBytes(UTF_8).length
      val bytes = fragment.getBytes(UTF_8)
      val proof = Obj("grammar" -> Str("forksync-text/2"), "representation" -> Str(form),
        "start_byte" -> Num(begin), "end_byte" -> Num(begin + bytes.length), "fragment_sha256" -> Str(digest(bytes)),
        "result_sha256" -> Str(identityHash(value)))
      Some((status, remaining ++ blockers, if echo.isEmpty then proof else proof.add("ignored_input_echo", Str("previous_owners"))))
    catch case _: InvalidEvidence => None

  private def requireLineage(valid: Boolean): Unit =
    if !valid then reject("AUTH_ATTRIBUTION_AMBIGUOUS", "native history does not identify just the authorized turn")
  def correlate(t: EngineeringTurn, rows: List[Obj]): Unit =
    requireLineage(rows.headOption.exists(m => m.field("type") == Str("user") && m.field("id") == Str(t.message) &&
      m.field("text") == Str(t.prompt) && m.field("metadata") == t.metadata &&
      List("files","agents","skills").forall(k => m.get(k).forall(v => v == Null || v == Arr()))))
    val ids = rows.map(_.text("id"))
    requireLineage(ids.forall(_.nonEmpty) && ids.distinct == ids && rows.forall(_.get("sessionID").forall(_ == Str(t.session))) &&
      !rows.tail.exists(_.field("type") == Str("user")))

  def terminal(p: DraftPlan, t: EngineeringTurn, rows: List[Obj], hash: String): TurnResult =
    correlate(t,rows)
    val idle = rows.last
    val outcome = idle.text("outcome")
    val messages = rows.tail.init
    requireLineage(idle.text("type") == "idle" && Set("succeeded","failed","interrupted")(outcome) &&
      messages.forall(m => Set("assistant","synthetic","compaction")(m.text("type"))))
    val assistants = messages.filter(_.text("type") == "assistant")
    requireLineage(assistants.nonEmpty || outcome != "succeeded")
    val tools = assistants.flatMap { m =>
      requireLineage(m.field("agent") == Str("build") && m.field("model") == p.runtime.get.binding &&
        m.obj("time").number("completed").signum > 0 && m.text("finish").nonEmpty)
      m.records("content").flatMap { part =>
        part.text("type") match
          case "tool" =>
            val state = part.obj("state")
            requireLineage(Set("completed","error","cancelled")(state.text("status")))
            val name = part.text("name")
            requireLineage(Set("read","glob","grep","edit","write","patch","apply_patch")(name) || state.text("status") != "completed")
            Option.when(state.text("status") == "completed")(name).toList
          case "reasoning" | "text" => Nil
          case _ => throw InvalidEvidence("assistant part")
      }
    }
    val decision = for
      last <- messages.lastOption if outcome == "succeeded" && idle.field("error") == Null &&
        last.text("type") == "assistant" && last.field("finish") == Str("stop") && last.field("error") == Null
      parts = last.records("content")
      if parts.lastIndexWhere(_.field("type") == Str("text")) > parts.lastIndexWhere(_.field("type") == Str("tool"))
      result <- report(parts.filter(_.text("type") == "text").map(_.text("text")).filter(_.strip().nonEmpty),p.history.ids.size)
    yield result
    TurnResult(outcome, idle.text("id"), hash, decision.fold("incomplete")(_._1),
      decision.toList.flatMap(_._2), tools, decision.map(_._3))

  private val mismatch = Diagnostic("DIRECTED_UNKNOWN_WORK",
    "workspace bytes do not match the native edit records. Preserve uncheckpointed work")
  private def expect(ok: Boolean): Unit = if !ok then throw Rejected(mismatch)

  // A file name alone cannot explain an edit made before controller death.
  // Reconstruct the native tool's recorded line changes on checkpoint zero.
  // Reject truncated or lossy evidence instead of guessing from the worktree.
  private val hunk = """@@ -(\d+),\d+ \+\d+,\d+ @@.*""".r
  private[forksync] def replay(original: String, patch: String): String =
    val old = original.linesWithSeparators.buffered
    val output = new StringBuilder()
    val lines = patch.split("\n").iterator.drop(4).buffered
    var consumed = 0
    def next(): String =
      expect(old.hasNext)
      consumed += 1
      old.next()
    while lines.hasNext do
      lines.next() match
        case hunk(line) =>
          val at = line.nn.toIntOption.getOrElse(throw Rejected(mismatch)).max(1) - 1
          expect(at >= consumed)
          while consumed < at do output.append(next())
        case value =>
          expect(value.nonEmpty && " +-".contains(value.head))
          val end = if lines.headOption.contains("\\ No newline at end of file") then
            lines.next()
            ""
          else "\n"
          val text = value.tail + end
          if value.head != '+' then expect(next() == text)
          if value.head != '-' then output.append(text)
    output.append(old.mkString).toString

  def attribute(root: Path, rows: List[Obj], changes: List[FileDelta], originals: Map[String,String]): Unit =
    val tools = for
      m <- rows if m.field("type") == Str("assistant")
      tool <- m.records("content") if tool.field("type") == Str("tool") && tool.obj("state").field("status") == Str("completed")
    yield tool
    def relative(name: String): String =
      val file = root.resolve(name).normalize()
      expect(file.startsWith(root))
      root.relativize(file).toString
    val after = tools.foldLeft(originals) { (files, tool) =>
      val state = tool.obj("state")
      tool.text("name") match
        case "write" =>
          val input = state.obj("input")
          files.updated(relative(input.text("path")),input.text("content"))
        case "edit" | "patch" | "apply_patch" =>
          state.obj("metadata").records("files").foldLeft(files) { (current, diff) =>
            val name = relative(diff.text("file"))
            val patch = diff.text("patch")
            expect(patch.startsWith("Index: "))
            val source = relative(patch.takeWhile(_ != '\n').drop(7))
            val content = replay(current.getOrElse(source,""), patch)
            val updated = current - source
            if diff.text("status") == "deleted" then
              expect(content.isEmpty)
              updated
            else updated.updated(name,content)
          }
        case _ => files
    }
    for change <- changes do
      val name = change.path
      expect(after.get(name) != originals.get(name))
      if change.mode == "deleted" then expect(!after.contains(name))
      else expect(after.get(name).exists(value => digest(value.getBytes(UTF_8)) == change.sha256))
