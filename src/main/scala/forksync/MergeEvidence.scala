package forksync

import java.nio.charset.StandardCharsets.{ISO_8859_1, UTF_8}
import java.util.Base64
import zio.json.ast.Json.*

final case class Stage(path: String, mode: String, stage: Int, oid: String)
final case class MergeMessage(paths: List[String], kind: String, text: String)

final case class MergeEvidence(tree: String, exit: Int, stages: List[Stage], messages: List[MergeMessage]):
  // Git's NUL fields are byte strings. Latin-1 is a reversible byte mapping
  // here. The wire format uses base64, even for non-UTF-8 names.
  import MergeEvidence.*
  val clean = exit == 0
  val paths = (stages.map(_.path) ++ messages.filter(_.kind.startsWith("CONFLICT")).flatMap(_.paths)).distinct.sorted
  lazy val fields: Obj = Obj("result_tree" -> Str(tree), "exit_code" -> Num(exit), "clean" -> Bool(clean),
    "conflicted_paths" -> Arr(paths.map(encoded)*),
    "stages" -> Arr(stages.map(s => Obj("path" -> encoded(s.path), "mode" -> Str(s.mode),
      "stage" -> Num(s.stage), "object_id" -> Str(s.oid)))*),
    "messages" -> Arr(messages.map(m => Obj("paths" -> Arr(m.paths.map(encoded)*),
      "message_type" -> display(m.kind), "text" -> display(m.text), "type_base64" -> encoded(m.kind),
      "text_base64" -> encoded(m.text)))*))

object MergeEvidence:
  def encoded(bytes: String): Str = Str(Base64.getEncoder.encodeToString(bytes.getBytes(ISO_8859_1)))
  def display(bytes: String): Str = Str(String(bytes.getBytes(ISO_8859_1), UTF_8))
  val invalid = Diagnostic("GIT_DRAFT_EVIDENCE_INVALID", "merge-tree returned malformed or inconsistent evidence")

  def parse(raw: Array[Byte], code: Int, width: Int): Either[Diagnostic, MergeEvidence] =
    if code != 0 && code != 1 then return Left(Diagnostic("GIT_MERGE_TREE_FAILED", s"merge-tree failed (exit $code)"))
    val fields = String(raw, ISO_8859_1).split("\u0000", -1)
    val end = fields.length - 1
    def oid(s: String) = s.length == width && s.matches("[0-9a-f]+")
    if fields(end).nonEmpty || end < 2 || !oid(fields(0)) then return Left(invalid)
    var i = 1
    val stages = List.newBuilder[Stage]
    while i < end && fields(i).nonEmpty do
      val field = fields(i)
      val tab = field.indexOf('\t')
      if tab <= 0 || tab == field.length - 1 then return Left(invalid)
      field.take(tab).split(" ", -1) match
        case Array(mode @ ("100644" | "100755" | "120000" | "160000"), id, n @ ("1" | "2" | "3")) if oid(id) =>
          stages += Stage(field.drop(tab + 1), mode, n.toInt, id)
        case _ => return Left(invalid)
      i += 1
    if i == end then return Left(invalid)
    i += 1
    val messages = List.newBuilder[MergeMessage]
    while i < end do
      val n = fields(i).toIntOption.getOrElse(0)
      if n <= 0 || !fields(i).matches("[0-9]+") || n > end - i - 3 then return Left(invalid)
      val paths = fields.slice(i + 1, i + n + 1).toList
      val kind = fields(i + n + 1)
      val text = fields(i + n + 2)
      if paths.exists(_.isEmpty) || kind.isEmpty || text.isEmpty then return Left(invalid)
      messages += MergeMessage(paths, kind, text)
      i += n + 3
    val evidence = MergeEvidence(fields(0), code, stages.result(), messages.result())
    if evidence.clean != evidence.paths.isEmpty || evidence.stages.distinctBy(s => (s.path, s.stage)) != evidence.stages ||
        (!evidence.clean && !evidence.messages.exists(_.kind.startsWith("CONFLICT"))) then Left(invalid)
    else Right(evidence)
