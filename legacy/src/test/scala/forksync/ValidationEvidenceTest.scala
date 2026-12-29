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
    val waited = Execution(r.number("exit").intValue,None,123,List(123),true,stream,stream,Some(save(data.toByteArray)),"refs","refs",100)
    val candidate = Candidate(List(Revision("tree","tip")),"parent",Recipe("blob","recipe",List("run"),Map.empty,30),Map.empty)
    val v = Validation(1,"v",candidate,"ready",ValidationPhase.observed,Some(123),Some(waited))
    v.copy(phase = ValidationPhase.linked,receipt = Some(ValidationRun.receipt(p,v)))

  "A native receipt" should {
    "verify both complete procedure streams separately even after finding the last signal" in fixture { p =>
      def keep(text: String) =
        val hash = digest(text.getBytes(UTF_8))
        Files.writeString(ValidationRun.base(p).resolve(hash),text)
        hash
      val grant = PackageScript("pkg","generate",Nil,List("first stage","last stage"),Nil)
      val out = keep("first stage" + "x"*5000 + "last ")
      val err = keep("stage" + "y"*5000 + "last stage")
      val e = Execution(0,None,123,List(123),true,out,err,None,"refs","refs",100)
      assert(!ProcedureRun.output(p,e).contains("first stage"))
      assert(ValidationRun.stages(p,e,grant))
      assert(!ValidationRun.stages(p,e.copy(stderr = keep("stage")),grant))
      Files.writeString(ValidationRun.base(p).resolve(err),"last stage and unverified suffix")
      assert(intercept[DraftIO.Rejected](ValidationRun.stages(p,e,grant)).problem.message.contains("stream changed"))
    }

    "require the approved formatter, stages and companion lane when generation is enabled" in fixture { p =>
      val path = "/tools/rustfmt"
      val hash = "a"*64
      val grant = Procedure("pkg",Map("package.json" -> hash,"pkg/package.json" -> hash),List("out"),List("verified"),List("tls"))
      val approval = DeliveryApproval("","",Map("RUSTFMT_BIN" -> path),0,None,None,None,None,None,None,
        publicTools = Some(Map("RUSTFMT_BIN" -> hash)),procedure = Some(grant))
      val plan = p.copy(delivery = Some(approval),inputs = p.inputs :+ ProjectInput("script/n.py","","recipe",""))
      def tools(h: String) = receipt.add("tools",Obj("rustfmt" -> Obj("path" -> Str(path),"sha256" -> Str(h))))
      val runtime = ContractStore.fixture(java.nio.file.Path.of(p.checkout),"fixture","f"*40,"e"*40).plan.engineering
      val previous = plan.copy(runtime = Some(runtime.copy(reports = ReportContract.Completion)))
      val current = plan.copy(runtime = Some(runtime.copy(reports = ReportContract.Handoff)))
      assert(link(plan,tools(hash)).green)
      assert(link(previous,tools(hash)).receipt.exists(!_.contains("tools")))
      val recorded = tools(hash).obj("tools")
      val mixed = recorded.updated("rustfmt" -> recorded.obj("rustfmt").add("private",Str("omit")),
        "other" -> Str("private"))
      val observed = link(current,receipt.add("tools",mixed))
      assert(observed.green && observed.receipt.exists(_.field("tools") == recorded))
      for bad <- List(receipt,tools("wrong"),receipt.add("tools",Obj("rustfmt" -> recorded.obj("rustfmt").add("path",Str("/wrong"))))) do
        val rejected = link(current,bad)
        assert(!rejected.complete && rejected.receipt.exists(!_.contains("tools")))
      val partial = link(current,tools(hash),log = "missing".getBytes(UTF_8))
      assert(!partial.green && partial.receipt.exists(!_.contains("tools")))
      for n <- List(0,5000,16380) do
        assert(link(plan,tools(hash),log = ("x"*n + "verified" + "y"*5000).getBytes(UTF_8)).green)
      assert(!link(plan).green && !link(plan,tools("other")).green)
      assert(!link(plan,tools(hash),log = "skipped".getBytes(UTF_8)).green)
      val both = approval.copy(procedure = Some(grant.copy(lanes = List("tls","protocol"))))
      assert(!link(p.copy(delivery = Some(both)),tools(hash)).green)
      val extra = PackageScript("pkg","protocol",List("bindings"),List("indexed"),List("protocol"))
      val steps = approval.copy(procedure = Some(grant.copy(additional = Some(List(extra)))))
      assert(!link(p.copy(delivery = Some(steps)),tools(hash),log = "verified indexed".getBytes(UTF_8)).green)
    }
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
    "refuse green when an explicit selection differs or the child was signalled" in fixture { p =>
      assert(link(p,r = receipt.add("selected_commands",Arr(Str("tls")))).green)
      for bad <- List(Arr(),Arr(Str("tls"),Str("missing")),Arr(Str("other")),Arr(Str("tls"),Str("tls"))) do
        assert(!link(p,r = receipt.add("selected_commands",bad)).green,render(bad))
      assert(!link(p,c = command.add("signal",Num(9))).green)
    }
    "distinguish a contradictory exit from an actual child or project failure" in fixture { p =>
      val red = receipt.updated("exit" -> Num(1),"all_selected_commands_green" -> Bool(false))
      val policy = DeliveryApproval("","",Map.empty,0,None,None,None,None,None,None,
        evidence = Some(EvidencePolicy(List("tls"))))
      val shared = p.copy(delivery = Some(policy))
      for tests <- List(true,false) do
        val invalid = link(shared,red,command.updated("exit" -> Num(3),"test_ok" -> Bool(tests)))
        val saved = invalid.receipt.getOrElse(fail("missing linked execution"))
        assert(!invalid.green && !invalid.complete && !saved.contains("failure_excerpts"))
        assert(saved.field("cleanup_verified") == Bool(true) && saved.obj("verified_logs").keys.isEmpty)
        assert(invalid.observation.exists(o => o.exit == 1 && o.archive.contains(saved.text("archive_sha256"))))
      for failed <- List(command.add("test_ok",Bool(false)),command.add("ok",Bool(false)),
          command.updated("exit" -> Num(3),"ok" -> Bool(false)),
          command.updated("exit" -> Num(3),"ok" -> Bool(false),"test_ok" -> Bool(false))) do
        val result = link(shared,red,failed)
        assert(result.complete && !result.green && result.receipt.exists(_.contains("failure_excerpts")),render(failed))
      succeed
    }
    "share bounded failure output only under the frozen public grant and only on completed failure" in fixture { p =>
      val red = receipt.updated("exit" -> Num(1),"all_selected_commands_green" -> Bool(false))
      val failed = command.updated("exit" -> Num(3),"ok" -> Bool(false),"test_ok" -> Bool(false))
      val bytes = "private prefix".getBytes(UTF_8) ++ Array.fill[Byte](9000)(-1) ++ "decisive assertion".getBytes(UTF_8)
      val policy = DeliveryApproval("","",Map.empty,0,None,None,None,None,None,None,
        evidence = Some(EvidencePolicy.select(Some("""["tls"]"""))))
      val shared = p.copy(delivery = Some(policy))
      assert(link(p,red,failed,bytes).receipt.forall(!_.contains("failure_excerpts")))
      val failure = link(shared,red,failed,bytes)
      val result = failure.receipt.getOrElse(fail("missing failure evidence"))
      val shown = result.obj("failure_excerpts").obj("tls").text("tail")
      assert(failure.complete && !failure.green && shown.length == 4096 && shown.endsWith("decisive assertion"))
      assert(!shown.contains("private prefix") && result.obj("verified_logs").keys.isEmpty)
      for (wrapper,lane) <- List((red.add("interrupted",Num(2)),failed),(red,failed.add("signal",Num(15))),
          (red,failed.add("selection",Obj("missing" -> Arr(Str("expected"))))),(red,failed.add("exit",Num(-2)))) do
        val partial = link(shared,wrapper,lane,bytes)
        assert(Delivery(validations = List(partial)).incomplete && partial.receipt.forall(!_.contains("failure_excerpts")))
      assert(!Delivery(validations = List(failure)).incomplete)
    }
    "verify an old inline index from the archive without trusting its prior explanation" in fixture { p =>
      val v = link(p)
      val current = v.receipt.getOrElse(fail("missing current receipt"))
      val original = current.records("commands").map(c =>
        Obj(c.fields.filterNot((k,_) => Set("interrupted","truncated","incomplete","log_truncated")(k))))
      val historical = current.remove("commands").remove("verified_logs").updated("commands" -> Arr(original*),
        "diagnostic_tails" -> Obj.empty,"verified_logs" -> Obj("tls" -> Str("verified\n")))
      Files.write(ValidationRun.base(p).resolve(identityHash(historical)),render(historical,compact = true).getBytes(UTF_8))
      ValidationRun.verify(p,v.copy(receipt = Some(parse(render(historical)))),archived = true)
      val bad = historical.add("verified_logs",Obj("tls" -> Str("forged")))
      assert(intercept[DraftIO.Rejected](ValidationRun.verify(p,v.copy(receipt = Some(bad)),archived = true))
        .problem.message.contains("historical lane"))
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
