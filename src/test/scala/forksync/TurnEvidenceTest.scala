package forksync

import org.scalatest.wordspec.AnyWordSpec
import zio.json.ast.Json.*
import JournalJson.*

final class TurnEvidenceTest extends AnyWordSpec:
  private val bound = BoundPath("/fixture","key")
  private val runtime = ImplementAuthority(bound,"","",Map("OPENCODE_DB" -> bound),"provider","model","variant",None,10,30,"",bound)
  private val p = DraftPlan("","","","","","","","","",History.Single,"",None,
    List("script/n.py","docs/fork/validation.md").map(ProjectInput(_,"","","")),Some(runtime))
  private val t = EngineeringTurn(Phase.Acknowledged,"ses","msg","id","prompt","hash","refs","index")
  private val user = Obj("type" -> Str("user"), "id" -> Str(t.message),"text" -> Str(t.prompt),"metadata" -> t.metadata)
  private val assistant = Obj("type" -> Str("assistant"),"id" -> Str("assistant"),"agent" -> Str("build"),
    "finish" -> Str("stop"),"model" -> runtime.binding,"time" -> Obj("completed" -> Num(1)))
  private val idle = Obj("type" -> Str("idle"),"outcome" -> Str("succeeded"),"id" -> Str("idle"))
  private val decision = Obj("type" -> Str("text"),"text" -> Str("""{"schema_version":"forksync-implement-result/1","status":"ready_for_acceptance","summary":"Done","remaining_obligations":[],"blockers":[],"findings_addressed":[],"knowledge_proposals":{}}"""))
  private val blank = decision.add("text",Str("  \n"))
  private val tool = Obj("type" -> Str("tool"),"name" -> Str("write"),
    "state" -> Obj("status" -> Str("completed"),"input" -> Obj("path" -> Str("fork.txt"),"content" -> Str("changed\n"))))
  private def result(parts: Arr, extra: List[Obj] = Nil) =
    ImplementResult.terminal(p,t,List(user,assistant.add("content",parts)) ++ extra :+ idle,"hash").report

  "The active allowance" should {
    "permit cleanup but never mint more time after a rollback or overflow" in {
      val paused = ActiveTime(500,Some(2000)).measure(false,2500)
      assert(paused.measure(true,9000).measure(false,9100) == ActiveTime(1100,None))
      val lost = ActiveTime(300,Some(2000)).measure(false,1000)
      assert(lost.measure(true,3000).clockLost.contains(true))
      assert(ActiveTime(Long.MaxValue-5,Some(10)).measure(true,20).clockLost.contains(true))
      val plan = p.copy(delivery = Some(DeliveryApproval("","",Map.empty,0,None,None,None,None,None,None)))
      val s = Preparation(plan,DraftStep.Destination,None,time = Some(lost))
      assert(s.remainingMs == 0 && s.writersReleased)
      assert(!s.copy(turn = Some(t)).writersReleased)
      assert(s.copy(turn = Some(t.copy(phase = Phase.PreparingRuntime))).writersReleased)
    }
  }

  "A terminal answer" should {
    "require the actual decision after all tools, allowing trailing whitespace and completed compaction" in {
      assert(result(Arr(decision,tool,blank)) == "incomplete")
      assert(result(Arr(tool,decision,blank)) == "ready_for_acceptance")
      assert(result(Arr(tool,decision),List(Obj("type" -> Str("compaction"),"id" -> Str("c"),"status" -> Str("completed")))) == "ready_for_acceptance")
      assert(result(Arr(decision,tool,decision)) == "incomplete")
      intercept[DraftIO.Rejected](result(Arr(decision),List(idle.add("id",Str("first")))))
    }
  }

  "Attribution" should {
    "reject an incomplete last compaction, split envelope, extra user and another session or model" in {
      assert(result(Arr(decision),List(Obj("type" -> Str("compaction"),"id" -> Str("c"),"status" -> Str("pending")))) == "incomplete")
      val raw = decision.text("text")
      assert(result(Arr(decision.add("text",Str(raw.take(24))),decision.add("text",Str(raw.drop(24))))) == "incomplete")
      intercept[DraftIO.Rejected](result(Arr(decision),List(user.add("id",Str("foreign")))))
      val reply = assistant.add("content",Arr(decision))
      for bad <- List(reply.add("sessionID",Str("different")),reply.remove("model").add("model",Obj.empty),reply.add("id",Str(t.message))) do
        withClue(render(bad)) {
          intercept[DraftIO.Rejected](ImplementResult.terminal(p,t,List(user,bad,idle),"hash"))
        }
    }
  }

  "Investigation" should {
    "ignore generated inputs, empty output, plan-only checks and changing clocks or request IDs" in {
      def read(path: String,text: String) = assistant.add("content",Arr(tool.updated("name" -> Str("read"),
        "state" -> Obj("status" -> Str("completed"),"input" -> Obj("path" -> Str(path)),
          "content" -> Arr(Obj("text" -> Str(text)))))))
      def shell(text: String) = Focused("grep record log",".",text,Some(0),true,"assistant","one")
      def facts(text: String) = Progress.observations("/fixture",Nil,List(shell(text))).map(_.text("sha256"))
      assert(Progress.observations("/fixture",List(read(Invocation.statePath,"turn one"),
        read("/fixture/"+Invocation.locator+"/history.json","generated")),List(shell("  "))).isEmpty)
      assert(facts("12:01:02 request_id=abc").isEmpty)
      assert(facts("matched 12:01:02 request_id=abc") == facts("matched 12:01:03 request_id=bcd"))
      assert(facts("matched") != facts("denied"))
      val observation = Progress.observations("/fixture",List(read("src/owner","use verified roots")),Nil)
      assert(observation.map(_.field("excerpt")) == List(Str("use verified roots")))
      val same = List(read("./src//./owner","use verified roots"))
      assert(Progress.observations("/fixture",same,Nil) == observation)
      assert(Progress.observations("/fixture",same,Nil,canonicalPaths = false).map(_.text("path")) == List("src//./owner"))
      assert(Progress.observations("/fixture",List(read("./NODE_MODULES/.forksync-inputs/history.json","generated")),Nil).isEmpty)
    }

    "bind recipe argv, interpreter and package, denying an unapproved variant and preflight evidence" in {
      val root = java.nio.file.Files.createTempDirectory("checks-").toRealPath()
      val pkg = java.nio.file.Files.createDirectory(root.resolve("package"))
      try
        def approve(args: String) = Focused.native(s"""[{"workdir":"package","argv":[$args]}]""",
          root.toString,"/tools/python@3",Map("PATH" -> "/bin")).headOption.getOrElse(fail("missing grant"))
        val quick = approve("\"--quick\"")
        val cmd = approve("\"--quick\",\"bun\",\"run\",\"test\",\"unit.test.ts\"")
        assert(cmd.startsWith("/usr/bin/env -i -C " + pkg + " PATH=/bin /tools/python@3 "))
        assert(!Focused(quick,".","observed",Some(0),true,"a","c").success)
        intercept[DraftIO.Rejected](approve("\"--full\""))
        intercept[DraftIO.Rejected](approve("\"--quick\",\"bun\",\"run\",\"test\",\"*.ts\""))
        val grant = DeliveryApproval("","",Map.empty,0,None,None,None,None,None,None,List(cmd))
        val wrong = Obj("id" -> Str("call"),"state" -> Obj("status" -> Str("completed"),
          "input" -> Obj("command" -> Str(cmd+" other"))))
        intercept[DraftIO.Rejected](Focused.read(p.copy(delivery = Some(grant)),"a",wrong))
      finally
        java.nio.file.Files.delete(pkg)
        java.nio.file.Files.delete(root)
    }
  }

  "Native edit replay" should {
    val root = java.nio.file.Path.of("/fixture")
    def write(path: String, text: String) = tool.add("state",Obj("status" -> Str("completed"),
      "input" -> Obj("path" -> Str(path),"content" -> Str(text))))
    def edits(parts: Obj*) = ImplementResult.edits(root,List(assistant.add("content",Arr(parts*))))
    def delta(path: String, mode: String, text: String) =
      FileDelta(path,mode,digest(text.getBytes(java.nio.charset.StandardCharsets.UTF_8)))
    val original = Map("fork.txt" -> ImplementResult.FileContent("100644","original\n"))
    val first = delta("fork.txt","100644","changed\n")
    val second = delta("new.py","100644","print(1)\n")

    "require both files at the exact modes even if the remaining path is authentic" in {
      val saved = edits(tool,write("new.py","print(1)\n"))
      assert(saved.attribute(List(first,second),original) == Map(
        "fork.txt" -> ImplementResult.FileContent("100644","changed\n"),
        "new.py" -> ImplementResult.FileContent("100644","print(1)\n")))
      for change <- List(List(first),List(second),Nil,List(first.copy(mode = "100755"),second),
                         List(first,second.copy(sha256 = first.sha256))) do
        intercept[DraftIO.Rejected](saved.attribute(change,original))
    }

    "preserve executable mode, repeated writes and net-zero changes" in {
      val exec = original.updated("fork.txt",ImplementResult.FileContent("100755","original\n"))
      assert(edits(tool).attribute(List(first.copy(mode = "100755")),exec) ==
        Map("fork.txt" -> ImplementResult.FileContent("100755","changed\n")))
      assert(edits(tool,write("fork.txt","original\n")).attribute(Nil,exec) == exec)
      assert(edits(write("fork.txt","intermediate"),tool).attribute(List(first),original) ==
        Map("fork.txt" -> ImplementResult.FileContent("100644","changed\n")))
    }

    "consume a move source and reject incomplete hunks" in {
      val record = Obj("file" -> Str("new.py"), "status" -> Str("modified"),
        "patch" -> Str("Index: fork.txt\n===\n--- fork.txt\n+++ new.py\n@@ -1,1 +1,1 @@\n-original\n+print(1)\n"))
      val change = edits(Obj("type" -> Str("tool"),"name" -> Str("edit"),"state" -> Obj(
        "status" -> Str("completed"),"metadata" -> Obj("files" -> Arr(record)))))
      assert(change.paths == List("fork.txt","new.py"))
      assert(change.attribute(List(FileDelta("fork.txt","deleted",""),second),original) ==
        Map("new.py" -> ImplementResult.FileContent("100644","print(1)\n")))
      intercept[DraftIO.Rejected](change.attribute(List(second),original))
      intercept[DraftIO.Rejected](ImplementResult.replay("original\n",record.text("patch").replace("+1,1","+1,2")))
    }

    "account for empty additions, deletions and pure moves" in {
      def record(source: String,path: String,status: String) = Obj("file" -> Str(path),"status" -> Str(status),
        "additions" -> Num(0),"deletions" -> Num(0),"patch" -> Str(s"Index: $source\n===\n--- $source\n+++ $source\n"))
      def patch(files: Obj*) = edits(Obj("type" -> Str("tool"),"name" -> Str("patch"),"state" -> Obj(
        "status" -> Str("completed"),"metadata" -> Obj("files" -> Arr(files*)))))
      val add = record("empty","empty","added")
      val remove = record("empty","empty","deleted")
      assert(patch(add).attribute(List(delta("empty","100644","")),Map.empty) ==
        Map("empty" -> ImplementResult.FileContent("100644","")))
      assert(patch(add,remove).attribute(Nil,Map.empty).isEmpty)
      assert(patch(record("fork.txt","new.py","modified")).attribute(
        List(FileDelta("fork.txt","deleted",""),delta("new.py","100644","original\n")),original) ==
        Map("new.py" -> ImplementResult.FileContent("100644","original\n")))
      intercept[DraftIO.Rejected](patch(add.add("additions",Num(1))))
      intercept[DraftIO.Rejected](patch(remove).attribute(Nil,Map.empty))
    }
  }

  "Independent review" should {
    val ref = "T4.1"
    val line = "observed"
    val question = Obj("id" -> Str("msg_a:tls"),"ref" -> Str(ref),"runtime" -> Bool(true),"addressed_by" -> Str("msg_b"),
      "observations" -> Arr(Str(line)), "operations" -> Arr(Obj("lane" -> Str("tls"),"controls" -> Arr(Num(1)))))
    val commands = List("grep -x observed file","grep -x refused file")
    val plan = p.copy(delivery = Some(DeliveryApproval("","",Map.empty,0,None,None,None,None,None,None,commands)))
    def offer(f: Obj) = ReviewEvidence.offer(f,Nil,commands,Purpose.Final,
      "/fixture",Some(3),Map("tls" -> Set(line,"refused"),"other" -> Set(line)))
    val manifest = Obj("open_findings" -> Arr(question),"proposal_index" -> Obj.empty,
      "resolution_bases" -> Obj(ref -> offer(question)),
      "latest_validation" -> Obj("commit" -> Str("tip"),"verified_logs" -> Obj("tls" -> Str(line),"other" -> Str(line))))
    val dispatch = Dispatch(4,Purpose.Final,Revision("tree","tip"),manifest)
    val raw = TurnResult("succeeded","idle","hash","incomplete",Nil,Nil,None)
    def pass(basis: String) = Obj("review_ref" -> Str(dispatch.ref),"purpose" -> Str("final"),"verdict" -> Str("pass"),
      "findings" -> Arr(),"missing_evidence" -> Arr(),"resolved_finding_ids" -> Arr(Str(ref)),
      "knowledge_proposals" -> Obj.empty, "validation_assessment" -> Str("Passed."),
      "resolutions" -> Obj(ref -> Obj("basis" -> Str(basis),"explanation" -> Str("Verified on the TLS path."))))
    def review(reply: Obj) = Review.decode(plan,dispatch,reply,Obj.empty,raw,"msg").report

    "require the operation bound to the exact observation on final review" in {
      assert(review(pass("lane:other")) == "correct_review")
      assert(review(pass("lane:tls")) == "pass")
      assert(review(pass("scheduled")) == "correct_review")
      assert(review(pass("lane:tls").add("purpose",Str("readiness"))) == "incomplete")
      assert(review(pass("lane:tls").add("resolved_finding_ids",Arr(Str("T3.1")))) == "incomplete")
      assert(review(pass("lane:tls").add("resolved_finding_ids",Arr(Str(ref),Str("msg_a:tls")))) == "incomplete")
    }
    "require an approved literal operation and reject a failed repeat even with a valid lane" in {
      val check = Focused("grep -x observed file",".",line + "\n",Some(0),true,"assistant","one")
      val opts = Arr(Obj("command" -> Str("grep -x 'observed' file")),Obj("lane" -> Str("tls")))
      val m = manifest.remove("open_findings").remove("resolution_bases").updated("checkout" -> Str("/fixture"),
        "open_findings" -> Arr(question.remove("operations").add("operations",opts)),
        "resolution_bases" -> Obj(ref -> offer(question.add("operations",opts))))
      val x = dispatch.copy(manifest = m)
      def cite(basis: String,checks: Focused*) = Review.decode(plan,x,pass(basis).add("review_ref",Str(x.ref)),
        Obj.empty,raw.copy(focused = Some(checks.toList)),"msg").report
      assert(cite("current",check) == "pass")
      assert(cite("current",check.copy(command = "grep -x observed other")) == "correct_review")
      assert(cite("current",check.copy(workdir = "elsewhere")) == "correct_review")
      assert(cite("current",check,check.copy(exit = None)) == "correct_review")
      assert(cite("lane:tls",check.copy(exit = Some(1))) == "correct_review")
      for cmd <- List("python3 script/n.py","git restore file","grep *","grep ok | sh","grep ok > output") do
        intercept[DraftIO.Rejected](Focused.approve(render(Arr(Str(cmd)))))
    }
    "combine a lane with an isolated control and reject a partial combined check" in {
      val check = Focused("grep -x refused file",".","refused\n",Some(0),true,"assistant","one")
      val direct = Obj("command" -> Str(check.command))
      def mixed(probe: Obj) =
        val finding = question.remove("observations").remove("operations").updated(
          "observations" -> Arr(Str(line),Str("refused")),"operations" -> Arr(Obj("lane" -> Str("tls")),probe))
        val m = manifest.remove("open_findings").remove("resolution_bases").updated("open_findings" -> Arr(finding),
          "checkout" -> Str("/fixture"),"resolution_bases" -> Obj(ref -> offer(finding)))
        val x = dispatch.copy(manifest = m)
        val response = pass("lane:tls").remove("resolutions").updated("review_ref" -> Str(x.ref),
          "resolutions" -> Obj(ref -> Obj("basis" -> Arr(Str("lane:tls"),Str("current")),
            "explanation" -> Str("The lane recorded the first result and the isolated command the second."))))
        Review.decode(plan,x,response,Obj.empty,raw.copy(focused = Some(List(check))),"msg").report
      assert(mixed(direct.add("controls",Arr(Num(2)))) == "pass")
      assert(mixed(direct) == "correct_review")
      assert(mixed(direct.add("controls",Arr(Num(1)))) == "correct_review")
    }

    "replace short response keys with their original IDs without retaining two maps" in {
      val f = question.updated("pinned_operations" -> Bool(false),"pinned_lines" -> Bool(true))
      val x = Dispatch(4,Purpose.Implement,Revision("tree","tip"),Obj("open_findings" -> Arr(f)))
      val v = parse(decision.text("text")).updated("findings_addressed" -> Arr(Str(ref)),
        "operations" -> Obj(ref -> question.required("operations")))
      val response = Review.decode(plan,x,v,Obj.empty,raw,"msg")
      assert(response.report == "ready_for_acceptance")
      assert(response.decision.getOrElse(fail(s"no operations: $response")).obj("operations").keys.toSet == Set("msg_a:tls"))
    }
    "retain valid proposal siblings through a restricted confirmation" in {
      val original = parse(decision.text("text")).add("knowledge_proposals",Obj("keepers" -> Str("Preserve"),"seams" -> Arr()))
      val ask = Obj("fields" -> Arr(Str("knowledge_proposals")),"original" -> original)
      val clarify = Dispatch(2,Purpose.Clarify,Revision("tree","checkpoint"),Obj("open_findings" -> Arr(),"clarification" -> ask))
      def confirm(reply: Obj) = Review.decode(plan,clarify,reply,Obj.empty,raw,"msg")
      val patch = Obj("status" -> Str("ready_for_acceptance"),"knowledge_proposals" -> Obj("seams" -> Str("Moved.")))
      assert(confirm(patch).decision.getOrElse(fail(s"missing confirmation: ${confirm(patch)}")).obj("knowledge_proposals").field("keepers") == Str("Preserve"))
      assert(confirm(patch.add("summary",Str("Changed."))).report == "incomplete")
      assert(confirm(Obj("status" -> Str("hold"),"blockers" -> Arr(Str("Insufficient evidence")))).report == "hold")
    }
  }
