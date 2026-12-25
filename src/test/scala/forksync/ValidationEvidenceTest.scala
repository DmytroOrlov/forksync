package forksync

import java.io.ByteArrayOutputStream
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.Files
import java.util.zip.{ZipEntry, ZipOutputStream}
import scala.util.Using
import org.scalatest.wordspec.AnyWordSpec
import zio.json.ast.Json.*
import JournalJson.*

final class ValidationEvidenceTest extends AnyWordSpec:
  private val source = Obj("head" -> Str("tip"),"tree" -> Str("tree"))
  private val command = Obj("id" -> Str("tls"),"source" -> source,"log" -> Str("tls.log"),"exit" -> Num(0),
    "environment" -> Obj.empty,"cwd" -> Str("/private/test"),"argv" -> Arr(Str("test")),
    "cleanup_errors" -> Arr(),"ok" -> Bool(true),"test_ok" -> Bool(true))
  private val receipt = Obj("status" -> Str("NATIVE_PROFILE_RESULTS_COLLECTED"),"source" -> source,
    "exit" -> Num(0),"recipe_sha256" -> Str("recipe"),"pending" -> Arr(),"all_selected_commands_green" -> Bool(true))
  private def fixture(test: DraftPlan => org.scalatest.Assertion) = StatusFixture.repository { f =>
    val plan = DraftPlan("batch",f.root.toString,"","","","","","","",History.Single,"",None,
      List(ProjectInput("docs/fork/validation.md","","guide","")))
    Files.createDirectories(ValidationRun.base(plan))
    test(plan)
  }
  private def link(p: DraftPlan,r: Obj = receipt,c: Obj = command, log: Array[Byte] = "verified\n".getBytes(UTF_8)) =
    val data = new ByteArrayOutputStream()
    Using.resource(new ZipOutputStream(data)) { zip =>
      def put(name: String,bytes: Array[Byte]) =
        zip.putNextEntry(new ZipEntry(name))
        zip.write(bytes)
        zip.closeEntry()
      put("receipt.json",render(r).getBytes(UTF_8))
      val lane = if c.contains("sha256") then c else c.add("sha256",Str(digest(log)))
      put("commands.json",render(Arr(lane)).getBytes(UTF_8))
      put("tls.log",log)
    }
    def save(bytes: Array[Byte]) =
      val hash = digest(bytes)
      Files.write(ValidationRun.base(p).resolve(hash),bytes)
      hash
    val stream = save(Array.emptyByteArray)
    val waited = Execution(0,None,123,List(123),true,stream,stream,Some(save(data.toByteArray)),"refs","refs",100)
    val candidate = Candidate(List(Revision("tree","tip")),"parent",Recipe("blob","recipe",List("run"),Map.empty,30),Map.empty)
    val v = Validation(1,"v",candidate,"ready",ValidationPhase.observed,Some(123),Some(waited))
    v.copy(phase = ValidationPhase.linked,receipt = Some(ValidationRun.receipt(p,v)))

  "A native receipt" should {
    for scope <- List("execution","command") do
      s"reject signal numbers even under a claimed success at $scope" in fixture { p =>
        def attempt(flag: zio.json.ast.Json) = if scope == "execution" then link(p,r = receipt.add("interrupted",flag))
          else link(p,c = command.add("interrupted",flag))
        assert(link(p).green && attempt(Null).green && attempt(Bool(false)).green)
        for flag <- List(Num(2),Bool(true),Str("false"),Arr()) do
          val result = attempt(flag)
          assert(!result.green && result.receipt.exists(_.obj("verified_logs").keys.isEmpty),s"$scope $flag")
        assert(attempt(Num(2)).observation.exists(_.exit == 0))
      }
    "verify a late complete line past malformed bytes without journalling the log" in fixture { p =>
      val log = Array.fill[Byte](32 * 1024 * 1024)(-1) ++ "verified\nlate result\n".getBytes(UTF_8)
      val checked = link(p,log = log)
      val facts = checked.receipt.getOrElse(fail("missing linked receipt"))
      assert(checked.green && render(facts).length < 4096)
      assert(facts.obj("verified_logs").obj("tls").field("bytes") == Num(log.length))
      assert(ValidationRun.lines(p,checked,Map("tls" -> Set("verified","late result","result"))) == Map("tls" -> Set("late result")))
    }
    "reject partial lanes, inconsistent flags, damaged members and missing cleanup" in fixture { p =>
      for lane <- List(command.add("exit",Num(1)),command.add("truncated",Bool(true)),command.remove("ok"),
          command.remove("test_ok"),command.add("ok",Str("true")),command.add("test_ok",Bool(false))) do
        assert(!link(p,c = lane).green,render(lane))
      intercept[DraftIO.Rejected](link(p,c = command.remove("cleanup_errors")))
      intercept[DraftIO.Rejected](link(p,c = command.add("sha256",Str("bad"))))
      intercept[DraftIO.Rejected](link(p,r = receipt.add("pending",Arr(Str("later")))))
      assert(!link(p,r = receipt.add("all_selected_commands_green",Bool(false))).green)
    }
  }
