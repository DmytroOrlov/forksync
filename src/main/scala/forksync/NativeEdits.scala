package forksync

import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.Path
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*

/** Frozen reader for pre-observer approvals only. Decode only completed mutations from the correlated native export. Neither
  * the observed workspace nor a presentation diff supplies replacement bytes.
  */
private[forksync] object NativeEdits:
  final case class FileContent(mode: String,text: String)
  private type Files = Map[String,FileContent]
  private case class Chunk(context: Option[String],before: Vector[String],after: Vector[String],eof: Boolean)
  private enum Change:
    case Write(text: String)
    case Replace(old: String,next: String,all: Boolean)
    case Add(text: String)
    case Delete
    case Update(chunks: List[Chunk])
  private case class Display(patch: String,added: Int,deleted: Int)
  private case class Step(from: String,to: String,change: Change,display: Option[Display])
  private case class Call(number: Int,steps: List[Step]):
    def check(ok: Boolean,reason: String = "metadata disagrees with operation input"): Unit =
      if !ok then fail(s"native edit $number — $reason")

  private def fail(reason: String): Nothing =
    reject("DIRECTED_UNKNOWN_WORK",reason + ". Preserve uncheckpointed work")
  private val bom = "\ufeff"
  private def plain(text: String) = text.dropWhile(_ == '\ufeff')
  private def preserveBom(old: String,text: String) =
    if old.startsWith(bom) || text.startsWith(bom) then bom + plain(text) else text

  // OpenCode's patch tool computes all changes in a call before publishing
  // metadata. Repeated destinations can show that call's *final* contents.
  final class Edits private[NativeEdits] (calls: List[Call]):
    val paths = calls.flatMap(_.steps.flatMap(s => List(s.from,s.to))).distinct.sorted

    def attribute(changes: List[FileDelta],originals: Files): Files =
      val after = calls.foldLeft(originals) { (files,call) =>
        val displays = List.newBuilder[(Step,String,String)]
        val result = call.steps.foldLeft(files) { (state,step) =>
          val Step(from,to,change,_) = step
          val previous = state.get(from)
          val before = previous.fold("")(_.text)
          val mode = state.get(to).fold("100644")(_.mode)
          call.check(from == to || !state.contains(to),"move destination already exists")
          val text = change match
            case Change.Write(value) => preserveBom(before,value)
            case Change.Add(value) =>
              call.check(previous.isEmpty,"add destination already exists")
              value
            case Change.Delete =>
              call.check(previous.isDefined)
              ""
            case Change.Update(chunks) =>
              call.check(previous.isDefined)
              preserveBom(before,update(call,plain(before),chunks))
            case Change.Replace(old,next,all) =>
              call.check(previous.isDefined)
              preserveBom(before,replace(call,plain(before),old,next,all))
          displays += ((step,plain(before),plain(text)))
          if change == Change.Delete then state - from
          else (state - from).updated(to,FileContent(mode,text))
        }
        displays.result().foreach { (step,before,after) =>
          step.display.foreach { display =>
            val end = if step.change == Change.Delete then "" else result.get(step.to).fold(after)(f => plain(f.text))
            verify(call,display,before,end,trim = !step.change.isInstanceOf[Change.Replace])
          }
        }
        result
      }
      val expected = paths.filter(path => originals.get(path) != after.get(path)).map { path =>
        after.get(path) match
          case None => FileDelta(path,"deleted","")
          case Some(file) => FileDelta(path,file.mode,digest(file.text.getBytes(UTF_8)))
      }
      val actual = changes.map(c => c.path -> c).toMap
      if actual.size != changes.size || actual.keySet.diff(expected.map(_.path).toSet).nonEmpty then
        fail("unexpected changed path outside the proven delta")
      expected.foreach { e =>
        def mismatch(reason: String): Nothing =
          val position = calls.findLast(_.steps.exists(s => s.from == e.path || s.to == e.path))
          fail(position.fold("")(c => s"native edit ${c.number} — ") + reason)
        actual.get(e.path) match
          case None => mismatch(if e.mode == "deleted" then "expected deletion is missing" else "expected write is missing")
          case Some(a) if a.mode == "deleted" && e.mode != "deleted" => mismatch("expected write is missing")
          case Some(a) if a.mode != e.mode => mismatch("unexpected file mode")
          case Some(a) if a.sha256 != e.sha256 => mismatch("workspace content differs from proven content")
          case _ => ()
      }
      after

  def decode(root: Path,rows: List[Obj]): Edits =
    val tools = for
      m <- rows if m.field("type") == Str("assistant")
      tool <- m.records("content") if tool.field("type") == Str("tool") && tool.obj("state").field("status") == Str("completed")
      if Set("write","edit","patch","apply_patch")(tool.text("name"))
    yield tool
    new Edits(tools.zipWithIndex.map { (tool,index) =>
      val call = Call(index+1,Nil)
      def relative(name: String): String =
        call.check(name.nonEmpty && !name.contains('\u0000') && UTF_8.newEncoder().canEncode(name) &&
          !name.split("/").contains(".."),"invalid path")
        val file = root.resolve(name).normalize()
        call.check(file != root && file.startsWith(root),"path outside checkout")
        val path = root.relativize(file).toString
        call.check(!ImplementAuthority.protectedPath(path),"protected path")
        path
      try
        val state = tool.obj("state")
        val input = state.obj("input")
        val metadata = state.get("metadata").map(_ => state.obj("metadata")).getOrElse(Obj.empty)
        call.check(List(state,metadata).forall(_.get("truncated").forall(_ == Bool(false))),"truncated edit evidence")
        def text(key: String) =
          val value = input.text(key)
          call.check(!value.contains('\u0000') && UTF_8.newEncoder().canEncode(value),"invalid text input")
          value
        def display(record: Obj,from: String,to: String,status: String): Option[Display] =
          val patch = record.text("patch")
          val label = patch.takeWhile(_ != '\n').stripPrefix("Index: ")
          val header = s"Index: $label\n${"=" * 67}\n--- $label\n+++ $label\n"
          call.check(relative(record.text("file")) == to && relative(label) == from && record.text("status") == status &&
            patch.startsWith(header) && patch.endsWith("\n") && record.get("truncated").forall(_ == Bool(false)))
          def count(k: String) = if record.field(k) == Num(0) then 0 else record.positiveInt(k)
          Some(Display(patch.drop(header.length),count("additions"),count("deletions")))
        val steps = tool.text("name") match
          case "write" =>
            val path = relative(text("path"))
            call.check(!metadata.contains("files"),"unexpected write metadata")
            List(Step(path,path,Change.Write(text("content")),None))
          case "edit" =>
            val path = relative(text("path"))
            val files = metadata.records("files")
            call.check(files.size == 1)
            val all = input.get("replaceAll").exists(_.asBoolean.getOrElse(throw InvalidEvidence("replaceAll")))
            List(Step(path,path,Change.Replace(text("oldString"),text("newString"),all),display(files.head,path,path,"modified")))
          case _ =>
            val operations = parsePatch(call,text("patchText"),relative)
            val files = metadata.records("files")
            call.check(operations.nonEmpty && files.size == operations.size,"incomplete patch operation inventory")
            operations.zip(files).map { case ((from,to,change),record) =>
              val status = change match
                case Change.Add(_) => "added"
                case Change.Delete => "deleted"
                case _ => "modified"
              Step(from,to,change,display(record,from,to,status))
            }
        call.copy(steps = steps)
      catch case _: InvalidEvidence => fail(s"native edit ${call.number} — incomplete edit evidence")
    })

  private val header = """\*\*\* (Add|Delete|Update) File: (.+)""".r
  private def parsePatch(call: Call,text: String,relative: String => String): List[(String,String,Change)] =
    val lines = text.strip().split("\n",-1).iterator.map(_.stripSuffix("\r")).buffered
    def requireInput(ok: Boolean) = call.check(ok,"incomplete or unsupported patch input")
    requireInput(lines.next().strip() == "*** Begin Patch")
    def body = lines.hasNext && !lines.head.startsWith("*** ")
    val result = List.newBuilder[(String,String,Change)]
    while lines.hasNext && lines.head.strip() != "*** End Patch" do
      lines.next().strip() match
        case header(action,path) =>
          val from = relative(path.nn.strip())
          action match
            case "Add" =>
              val content = new StringBuilder
              while body do
                val line = lines.next()
                requireInput(line.startsWith("+"))
                content.append(line.tail).append('\n')
              result += ((from,from,Change.Add(content.toString)))
            case "Delete" => result += ((from,from,Change.Delete))
            case _ =>
              val move = "*** Move to: "
              val to = if lines.headOption.exists(_.startsWith(move)) then relative(lines.next().drop(move.length).strip()) else from
              val chunks = List.newBuilder[Chunk]
              while body do
                val context = Option.when(lines.head.startsWith("@@")) {
                  val line = lines.next().stripTrailing()
                  requireInput(line == "@@" || line.startsWith("@@ "))
                  line.drop(3)
                }.filter(_.nonEmpty)
                val old = Vector.newBuilder[String]
                val next = Vector.newBuilder[String]
                var populated = false
                while body && !lines.head.startsWith("@@") do
                  val line = lines.next()
                  requireInput(line.isEmpty || " +-".contains(line.head))
                  if !line.startsWith("+") then old += line.drop(1)
                  if !line.startsWith("-") then next += line.drop(1)
                  populated = true
                requireInput(populated)
                val eof = lines.headOption.contains("*** End of File")
                if eof then
                  lines.next()
                  requireInput(!body || lines.head.startsWith("@@"))
                chunks += Chunk(context,old.result(),next.result(),eof)
              val edits = chunks.result()
              requireInput(edits.nonEmpty)
              result += ((from,to,Change.Update(edits)))
        case _ => fail(s"native edit ${call.number} — unsupported patch header")
    requireInput(lines.hasNext && lines.next().strip() == "*** End Patch" && !lines.hasNext)
    result.result()

  // Search the original lines in input order. Even matched context is
  // replaced from the input. A patch restores LF, leaving untouched CRs.
  private def update(call: Call,before: String,chunks: List[Chunk]): String =
    val lines = before.split("\n",-1).toVector
    val source = if lines.last.isEmpty then lines.init else lines
    var offset = 0
    val output = Vector.newBuilder[String]
    val appended = Vector.newBuilder[String]
    def seek(pattern: Vector[String],eof: Boolean): Int =
      val last = source.size - pattern.size
      val start = if eof then last else offset
      def matches(f: String => String) =
        val expected = pattern.map(f)
        (start to last).find(i => expected.indices.forall(j => f(source(i+j)) == expected(j)))
      if last < offset then -1
      else matches(identity).orElse(matches(_.stripTrailing())).orElse(matches(_.strip())).getOrElse(-1)
    chunks.foreach { chunk =>
      chunk.context.foreach { context =>
        val at = seek(Vector(context),false)
        call.check(at >= 0,"patch context unavailable in the checkpoint")
        output ++= source.slice(offset,at+1)
        offset = at+1
      }
      if chunk.before.isEmpty then appended ++= chunk.after
      else
        val at = seek(chunk.before,chunk.eof)
        call.check(at >= 0,"patch hunk unavailable in the checkpoint")
        output ++= source.slice(offset,at)
        output ++= chunk.after
        offset = at + chunk.before.size
    }
    output ++= source.drop(offset)
    output ++= appended.result()
    (output.result() :+ "").mkString("\n")

  // For edit, OpenCode matches in an LF view except for an explicit
  // line-ending conversion. Do not guess at fuzzy or mixed-region matches.
  private def replace(call: Call,before: String,old: String,next: String,all: Boolean): String =
    val exact = old.replace("\r","") == next.replace("\r","")
    val crlf = before.contains("\r\n")
    val mixed = crlf && before.replace("\r\n","").contains('\n')
    def input(text: String) =
      if exact then text
      else
        val lf = text.replace("\r\n","\n")
        call.check(!mixed || !lf.contains('\n'),"unsupported mixed line endings in edit")
        if crlf then lf.replace("\n","\r\n") else lf
    val search = input(old)
    val first = before.indexOf(search)
    call.check(old != next && search.nonEmpty && first >= 0 && (all || before.indexOf(search,first+search.length) < 0),
      "edit input lacks an exact checkpoint match")
    before.replace(search,input(next))

  private val hunk = """@@ -(\d+),(\d+) \+(\d+),(\d+) @@""".r
  private val line = """[^\n]*\n|[^\n]+\z""".r

  // Check a possible native rendering against BOTH known texts. Use the
  // recorded ranges to walk them in lockstep, then apply patch.ts trimDiff
  // in the forward direction. No need to reproduce a diff algorithm.
  private def verify(call: Call,display: Display,before: String,after: String,trim: Boolean): Unit =
    val old = line.findAllIn(before)
    val next = line.findAllIn(after)
    val records = display.patch.split("\n",-1).iterator.toList.init.iterator.buffered
    val rendered = List.newBuilder[(String,String)]
    var consumed = 0
    var emitted = 0
    var additions = 0
    var deletions = 0
    def number(n: String) = n.toIntOption.getOrElse(fail(s"native edit ${call.number} — invalid metadata range"))
    def take(lines: Iterator[String]): String =
      call.check(lines.hasNext)
      lines.next()
    def unchanged(): Unit =
      call.check(take(old) == take(next))
      consumed += 1
      emitted += 1
    while records.hasNext do
      records.next() match
        case hunk(start,removed,target,inserted) =>
          val left = number(removed.nn)
          val right = number(inserted.nn)
          val at = number(start.nn) - (if left == 0 then 0 else 1)
          call.check(at >= consumed && (left > 0 || right > 0))
          while consumed < at do unchanged()
          val dest = number(target.nn) - (if right == 0 then 0 else 1)
          call.check(dest == emitted)
          while consumed-at < left || emitted-dest < right do
            val row = take(records)
            call.check(row.nonEmpty && " +-".contains(row.head))
            val text = row.head match
              case '+' =>
                emitted += 1
                additions += 1
                take(next)
              case '-' =>
                consumed += 1
                deletions += 1
                take(old)
              case _ =>
                val value = take(old)
                call.check(value == take(next))
                consumed += 1
                emitted += 1
                value
            val missing = records.headOption.contains("\\ No newline at end of file")
            call.check(missing != text.endsWith("\n"))
            if missing then records.next()
            val full = row.head.toString + text.stripSuffix("\n")
            if trim && !full.startsWith("---") && !full.startsWith("+++") then rendered += ((full.tail,row.tail))
            else call.check(full == row)
          call.check(consumed-at == left && emitted-dest == right)
        case _ => fail(s"native edit ${call.number} — incomplete metadata hunk")
    while old.hasNext || next.hasNext do unchanged()
    call.check(additions == display.added && deletions == display.deleted)
    val pairs = rendered.result()
    val indent = pairs.iterator.map(_._1).filterNot(_.isBlank).map(_.segmentLength(_.isWhitespace)).minOption.getOrElse(0)
    call.check(pairs.forall((full,shown) => full.drop(indent) == shown))
