package forksync

import java.nio.charset.StandardCharsets.UTF_8
import org.scalatest.wordspec.AnyWordSpec
import zio.json.*
import zio.json.ast.Json.*
import JournalJson.*

final class EditReceiptsTest extends AnyWordSpec:
  private val original = FileDelta("bill","100644","a"*64)
  private val changed = original.copy(sha256 = "b"*64)
  private val absent = original.copy(mode = "deleted",sha256 = "")
  private def call(id: String,before: FileDelta,after: FileDelta,kind: String = "modified") =
    val intent = Obj("session" -> Str("session"),"message" -> Str("message"),"call" -> Str(id),
      "before" -> Arr(parse(before.toJson)),"kinds" -> Arr(Str(kind))).toJson
    val proof = Obj("intent" -> Str(digest(intent.getBytes(UTF_8))),"after" -> Arr(parse(after.toJson)))
    val state = Obj("status" -> Str("completed"),"input" -> Obj("path" -> Str("bill")),
      "metadata" -> Obj("forksync" -> proof))
    intent -> Obj("type" -> Str("tool"),"id" -> Str(id),"name" -> Str("edit"),"state" -> state)
  private val (line,tool) = call("one",original,changed)
  private def decode(lines: List[String],tools: Obj*) =
    EditReceipts.decode(lines,"session",List(Obj("type" -> Str("assistant"),"id" -> Str("message"),"content" -> Arr(tools*))))
  private def unknown(f: => Any)(using pos: org.scalactic.source.Position) =
    withClue(s"control on line ${pos.lineNumber} ")(assert(intercept[DraftIO.Rejected](f).problem.code == "DIRECTED_UNKNOWN_WORK"))

  "A native edit receipt" should {
    "need no display text but require the exact original object and whole delta" in {
      val proof = decode(List(line),tool)
      proof.verify(List(changed),List(original))
      unknown(proof.verify(List(changed),Nil))
      unknown(proof.verify(List(changed),List(changed)))
      unknown(proof.verify(List(original),List(original)))
      unknown(proof.verify(List(changed.copy(mode = "100755")),List(original)))
      unknown(proof.verify(List(changed,original.copy(path = "extra")),List(original)))
    }
    "retain net-zero paths and chain by intent order across tool calls" in {
      val (second,revert) = call("two",changed,original)
      val proof = decode(List(line,second),revert,tool)
      proof.verify(Nil,List(original))
      assert(proof.finalFiles == List(original))
      val (other,gap) = call("two",original,changed)
      unknown(decode(List(line,other),tool,gap))
      val (last,remove) = call("two",changed,absent,"deleted")
      decode(List(line,last),tool,remove).verify(List(absent),List(original))
      succeed
    }
    "distinguish a refusal from an interrupted or unacknowledged effect" in {
      val refused = tool.updated("state" -> Obj("status" -> Str("failed")))
      decode(Nil,refused).verify(Nil,Nil)
      unknown(decode(List(line),refused))
      unknown(decode(List(line)))
      unknown(decode(Nil,tool))
      unknown(decode(List(line),tool,tool))
      val missing = tool.remove("state").add("state",tool.obj("state").remove("metadata"))
      assert(!missing.obj("state").contains("metadata"))
      unknown(decode(List(line),missing))
      unknown(decode(List(line + " "),tool))
      unknown(EditReceipts.decode(List(line),"other",List(Obj("type" -> Str("assistant"),
        "id" -> Str("message"),"content" -> Arr(tool)))))
    }
    "reject false creates and inconsistent file identity even with matching intent hashes" in {
      for (intent,result) <- List(call("two",original,changed,"added"),
          call("two",original,changed.copy(path = "other")),call("two",original,changed.copy(mode = "100755")),
          call("two",original,changed.copy(sha256 = "truncated")),call("two",absent,changed)) do
        unknown(decode(List(intent),result))
      succeed
    }
  }
