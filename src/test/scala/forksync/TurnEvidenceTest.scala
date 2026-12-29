package forksync

import org.scalatest.wordspec.AnyWordSpec
import zio.json.ast.Json.*
import zio.json.*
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

  "Protected role documents" should {
    "give each patch independent bytes without changing a previous archive or an occupied destination" in StatusFixture.repository { f =>
      import java.nio.file.{FileAlreadyExistsException, Files}
      val original = Array.tabulate[Byte](180000)(_.toByte)
      val prior = f.root.resolve("previous")
      Invocation.write(prior, original)
      val changed = original.updated(73001, 42.toByte)
      val versions = List(original, original.take(9), original ++ Array(1.toByte), changed, Array.emptyByteArray)
      for (bytes, i) <- versions.zipWithIndex do
        val current = f.root.resolve(s"patch-$i")
        Invocation.writePatch(prior, current, bytes)
        assert(!Files.isSameFile(current, prior))
        assert(Files.readAllBytes(current).sameElements(bytes), s"wrong patch $i")
        intercept[FileAlreadyExistsException](Invocation.writePatch(prior, current, Array(0.toByte)))
        assert(Files.readAllBytes(current).sameElements(bytes))
        Files.writeString(current, "edited")
        assert(Files.readAllBytes(prior).sameElements(original))
      val alias = Files.createSymbolicLink(f.root.resolve("alias"), prior)
      intercept[DraftIO.Rejected](Invocation.writePatch(alias, f.root.resolve("unsafe"), original))
      assert(!Files.exists(f.root.resolve("unsafe")))
    }

    "keep large inventories pageable and preserve the original bytes for historical approvals" in {
      val question = Obj("text" -> Str("A quote \" and a newline\n"), "id" -> Str("Q1"))
      val state = Obj("git_evidence" -> Arr(List.fill(2500)(question)*), "remaining_obligations" -> Arr(Str("Check Q1")),
        "latest_validation" -> Null, "open_findings" -> Arr(question))
      val page = Invocation.document(state, multiline = true)
      assert(page.linesIterator.forall(_.length < 100))
      assert(page.indexOf("remaining_obligations") < page.indexOf("git_evidence"))
      assert(render(parse(page)) == render(state))
      assert(Invocation.document(parse(render(state)), multiline = true) == page)
      assert(Invocation.document(state, multiline = false) == render(state))
    }
  }

  "Writer observations" should {
    "ignore just the sample time and retain every activity and drain transition" in {
      val jobs = t.busy(List("ses_peer"),"jobs",List("job_one"))
      val earlier = jobs.copy(lastBusy = jobs.lastBusy.map(_.add("observed_ms",Num(1))))
      assert(!t.sameWriters(jobs) && jobs.unresolved)
      assert(earlier.sameWriters(jobs))
      assert(!jobs.sameWriters(jobs.busy(List("ses_peer"),"jobs",List("job_two"))))
      assert(!jobs.sameWriters(jobs.busy(List("ses_other"),"jobs",List("job_one"))))
      assert(!jobs.sameWriters(jobs.busy(List("ses_peer"),"active",Nil)))
      assert(!jobs.sameWriters(jobs.drained))
      assert(!jobs.drained.unresolved && jobs.drained.peers == List("ses_peer"))
    }
  }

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
      assert(!s.copy(turn = Some(t.copy(phase = Phase.Launch))).writersReleased)
      assert(s.copy(turn = Some(t.copy(phase = Phase.PreparingRuntime))).writersReleased)
    }
  }

  "A terminal answer" should {
    "distinguish an interrupted foreground ID from a detached job without granting any result" in {
      val delivery = DeliveryApproval("","",Map.empty,0,None,None,None,None,None,None,focused = List("python3 probe.py"))
      val current = p.copy(checkout = "/fixture",runtime = Some(runtime.copy(reports = ReportContract.Completion)),delivery = Some(delivery))
      val cancel = t.copy(stopReason = Some("operator stop"),cancellations = Map("session" -> t.session))
      val input = Obj("command" -> Str("python3 probe.py"))
      val meta = Obj("shellID" -> Str("sh_1"),"interrupted" -> Bool(true),"truncated" -> Bool(false))
      def read(plan: DraftPlan = current, turn: EngineeringTurn = cancel, settings: Obj = input,
          evidence: Obj = meta, outcome: String = "interrupted", status: String = "error") =
        val state = Obj("status" -> Str(status),"input" -> settings,"metadata" -> evidence)
        val shell = Obj("id" -> Str("call"),"type" -> Str("tool"),"name" -> Str("shell"),"state" -> state)
        val reply = assistant.add("content",Arr(shell,decision))
        ImplementResult.terminal(plan,turn,List(user,reply,idle.add("outcome",Str(outcome))),"hash")
      val stopped = read()
      assert(stopped.issue.isEmpty && stopped.report == "incomplete" && stopped.decision.isEmpty)
      assert(cancel.copy(result = Some(stopped)).failure.exists(_.code == "DIRECTED_TURN_STOPPED"))
      assert(!Focused.read(current,"assistant",Obj("id" -> Str("call"),"state" ->
        Obj("status" -> Str("error"),"input" -> input,"metadata" -> meta))).success)
      val blocked = List(read(plan = current.copy(runtime = Some(runtime))), read(turn = t),
        read(turn = cancel.copy(cancellations = Map("session" -> "other"))),
        read(settings = input.add("background",Bool(true))), read(settings = input.add("command",Str("python3 other.py"))),
        read(settings = input.add("workdir",Str("/outside"))), read(evidence = meta.add("status",Str("running"))),
        read(evidence = meta.remove("interrupted")),read(evidence = meta.add("timeout",Bool(true))),
        read(status = "completed"),read(outcome = "succeeded"))
      for r <- blocked do assert(r.issue.contains(TurnIssue.PendingShell) && r.decision.isEmpty,r)
    }

    "classify only an authenticated failed idle, even without an assistant message" in {
      val error = Obj("type" -> Str("provider.auth"),"message" -> Str("PRIVATE-CANARY"))
      def failed(event: Obj) = ImplementResult.terminal(p,t,List(user,event),"hash")
      val terminal = idle.updated("outcome" -> Str("failed"),"error" -> error)
      val auth = failed(terminal)
      assert(auth.authenticationFailed && !auth.toJson.contains("PRIVATE-CANARY"))
      val unknown = failed(terminal.add("error",error.add("type",Str("provider.fiction"))))
      assert(unknown.issue.isEmpty && !unknown.toJson.contains("PRIVATE-CANARY"))
      assert(failed(terminal.add("outcome",Str("interrupted"))).issue.isEmpty)
    }

    "preserve a valid continue report with provisional owners only under the new authority" in {
      val proposal = parse(decision.text("text")).updated("status" -> Str("continue"),
        "remaining_obligations" -> Arr(Str("test")),"owners" -> Obj("test.py" -> Num(1)))
      val parts = List(render(proposal))
      assert(ImplementResult.report(parts,2).exists(_._1 == "continue"))
      assert(ImplementResult.report(parts,2,ReportContract.Original).isLeft)
      assert(ImplementResult.report(parts,0) == Left(TurnIssue.InvalidField("owners")))
      for bad <- List(Obj("../escape" -> Num(1)),Obj("bad" -> Num(3)),Obj("x" -> Arr()),Obj(".git/config" -> Num(1))) do
        assert(ImplementResult.report(List(render(proposal.add("owners",bad))),2) == Left(TurnIssue.InvalidField("owners")))
      assert(ImplementResult.report(List(render(proposal.remove("summary"))),2) == Left(TurnIssue.MissingField("summary")))
      assert(ImplementResult.report(List(render(proposal.add("PRIVATE-CANARY",Str("secret")))),2) == Left(TurnIssue.UnexpectedField))
    }

    "require the actual decision after all tools, allowing trailing whitespace and completed compaction" in {
      assert(result(Arr(decision,tool,blank)) == "incomplete")
      assert(result(Arr(tool,decision,blank)) == "ready_for_acceptance")
      assert(result(Arr(tool,decision),List(Obj("type" -> Str("compaction"),"id" -> Str("c"),"status" -> Str("completed")))) == "ready_for_acceptance")
      assert(result(Arr(decision,tool,decision)) == "incomplete")
      val first = idle.add("id",Str("first"))
      val appended = List(user,assistant.add("content",Arr(decision)),first,
        assistant.updated("id" -> Str("again"),"content" -> Arr(decision)),idle)
      val invalid = ImplementResult.terminal(p,t,appended,"digest")
      assert(invalid.continued && invalid.report == "incomplete" && invalid.decision.isEmpty)
      assert(invalid.idle == "idle" && invalid.messagesHash == "digest")
    }
  }

  "Delivery continuation" should {
    val fixture = ContractStore.fixture(java.nio.file.Path.of("/fixture"),"repo","f"*40,"e"*40)
    val plan = fixture.plan.copy(history = History.References(List("1"*40,"f"*40)))
    def invocation(p: DraftPlan) =
      val x = Review.dispatch(fixture.copy(plan = p),(_,_) => Map.empty)
      val hash = "0"*64
      EngineeringTurn(Phase.Inputs,"ses_"+"1"*32,"msg_"+"2"*32,"3"*32,
        Invocation.prompt(p,fixture.prepared,Some(x)),hash,hash,hash,dispatch = Some(x))
    def decode(p: DraftPlan,turn: EngineeringTurn,text: String) =
      val request = turn.body.add("type",Str("user"))
      val reply = assistant.updated("model" -> p.engineering.binding,"content" -> Arr(decision.add("text",Str(text))))
      ImplementResult.terminal(p,turn,List(request,reply,idle),"hash")
    val obligations = List("Check cancellation.","Test retry.","Inspect callers.")
    val canonical = parse(decision.text("text")).updated("status" -> Str("continue"),
      "summary" -> Str("Updated the handler and tested invalid input."),
      "remaining_obligations" -> Arr(obligations.map(Str(_))*),
      "knowledge_proposals" -> Obj("keepers" -> Str("Reject invalid input."),"seams" -> Str("Handler moved.")))
    val extra = Arr(Str("Read handler."),Str("Changed guard."),Str("Added test."),Str("Test passed."))
    val extended = canonical.add("progress_evidence",extra)

    "reconstruct the reports-2 approval and prompt from fc04425 and retain its rejection" in {
      val config = plan.config.add("runtime",plan.config.obj("runtime").add("report_contract",Str("forksync-scala/reports-2")))
      val old = DraftPlan.decode(plan.authority.add("config",config))
      val turn = invocation(old)
      assert(old.hash == "8f04be4b4692b3b95e7fe1cdcbcbb573961efd06f2b729c7dd14b2c324779e57")
      assert(turn.requestHash == "87b84911892f480fa704061675c3c69051ee1fb53d8e261c4b33583a66cdb58b")
      EngineeringTurn.validate(turn,old,fixture.prepared)
      assert(decode(old,turn,render(canonical)).decision.contains(canonical))
      val rejected = decode(old,turn,render(extended))
      assert(rejected.report == "incomplete" && rejected.issue.contains(TurnIssue.UnexpectedField),rejected)
    }

    "accept the rendered example and keep explanations separate from the decision and independent progress" in {
      val turn = invocation(plan)
      assert(plan.config.obj("runtime").text("report_contract") == "forksync-scala/reports-3")
      val example = turn.prompt.linesIterator.find(_.startsWith("""{"schema_version":""")).getOrElse(fail("missing example"))
      val sample = decode(plan,turn,example)
      assert(sample.report == "continue" && sample.decision.contains(parse(example)),sample)
      val single = plan.copy(delivery = None)
      val once = turn.copy(dispatch = None,prompt = Invocation.prompt(single,fixture.prepared))
      assert(once.prompt.contains(example) && once.prompt.contains("One engineering turn only"))
      val reported = decode(single,once,render(extended))
      assert(reported.report == "continue" && reported.obligations == obligations,reported)
      val original = decode(plan,turn,render(canonical))
      assert(original.report == "continue" && original.decision.contains(canonical),original)
      for notes <- List(extra,Arr(),Arr(Str("Different."),Str("Different."))) do
        val text = render(canonical.add("progress_evidence",notes))
        val result = decode(plan,turn,text)
        assert(result.report == "continue" && result.decision == original.decision && result.obligations == obligations,result)
        val proof = result.proof.getOrElse(fail(result.toString))
        assert(proof.text("fragment_sha256") == digest(text.getBytes(java.nio.charset.StandardCharsets.UTF_8)))
        assert(proof.text("result_sha256") == identityHash(canonical))
        val completed = turn.copy(phase = Phase.Complete,result = Some(result),delta = Some(Nil))
        assert(Progress.blocked(Nil,completed).exists(_.code == "DIRECTED_PROGRESS_UNVERIFIED"))
      succeed
    }

    "reject malformed, contradictory or unauthorized additions without clarification" in {
      val turn = invocation(plan)
      val malformed = List(Null,Str("evidence"),Obj.empty,Arr(Num(1)),Arr(Str("ok"),Str(" \t")),Arr(Str("bad\u0000")))
      val empty = extended.remove("remaining_obligations").add("remaining_obligations",Arr())
      val invalid = List(extended.remove("summary"),empty,
        extended.add("blockers",Arr(Str("blocked"))),extended.add("approved_commands",Arr(Str("deploy"))),
        empty.updated("status" -> Str("hold"),"blockers" -> Arr(Str("blocked"))),
        empty.add("status",Str("ready_for_acceptance")))
      for v <- invalid ++ malformed.map(canonical.add("progress_evidence",_)) do
        val rejected = decode(plan,turn,render(v))
        assert(rejected.report == "incomplete" && rejected.decision.isEmpty,(v,rejected))
      succeed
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

    "admit a reviewed project operation only with its original directory, recipe and literal arguments" in {
      val root = java.nio.file.Files.createTempDirectory("offered-").toRealPath()
      val pkg = java.nio.file.Files.createDirectories(root.resolve("packages/desktop"))
      try
        val guideHash = "c4db0d1ae96f7a243d6616f7342a097175e8c3e19a1b2ed1888245d0eb25e04d"
        val recipe = "414c50ce06b5dfac5d4889ec3c3e0eb1afd18312e5284f70f2b8a5408ce38e7c"
        val guide = java.util.Base64.getEncoder.encodeToString("```json\n[]\n```".getBytes(java.nio.charset.StandardCharsets.UTF_8))
        def offers(g: String, r: String) = ProjectProfile.select(p.copy(inputs = List(
          ProjectInput("docs/fork/validation.md","",g,guide), ProjectInput("script/n.py","",r,"")))).toList.flatMap(_.optional).toSet
        val commands = offers(guideHash,recipe)
        assert(commands.contains(Focused.Check("packages/desktop",List("--native-admission"))))
        assert(commands.contains(Focused.Check(".",List("--extended","node","packages/cli/test/fixture/telemetry.mjs"))))
        assert(offers("0"*64,recipe).isEmpty && offers(guideHash,"f"*64).isEmpty)
        def allow(c: Focused.Check, extra: Set[Focused.Check]) =
          val check = Obj("workdir" -> Str(c.workdir),"argv" -> Arr(c.argv.map(Str(_))*))
          Focused.native(render(Arr(check)),root.toString,"/bin/python",Map.empty,extra)
        for c <- commands do
          val granted = allow(c,commands)
          val cwd = if c.workdir == "." then root else pkg
          assert(granted == List(s"/usr/bin/env -i -C $cwd /bin/python $root/${Invocation.locator}/n.py ${c.argv.mkString(" ")}"))
          intercept[DraftIO.Rejected](allow(c,Set.empty))
          intercept[DraftIO.Rejected](allow(c.copy(workdir = if c.workdir == "." then "packages/desktop" else "."),commands))
          intercept[DraftIO.Rejected](allow(c.copy(argv = c.argv :+ "extra"),commands))
        for argv <- List(List("--full"),List("--prepare"),List("--extended","node","other.mjs"),
            List("--extended","node","-e","code"),List("--extended","cargo","build"),List("--native-admission","--full")) do
          intercept[DraftIO.Rejected](allow(Focused.Check(".",argv),commands))
        succeed
      finally
        java.nio.file.Files.delete(pkg)
        java.nio.file.Files.delete(root.resolve("packages"))
        java.nio.file.Files.delete(root)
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
        val commands = List("grep word file",quick,cmd)
        val plan = Focused.describe(commands,root.toString,"/tools/python@3",Map("PATH" -> "/bin"))
        val displayed = plan.linesIterator.drop(1).map(_.strip()).toList
        val common = "PATH=/bin /tools/python@3 " + root.resolve(Invocation.locator).resolve("n.py")
        assert(displayed.last.endsWith(common.stripPrefix("PATH=/bin ")))
        assert(displayed.init.map(_.replace("[F0]",common)) == commands)
        assert(Focused.describe(List(cmd),root.toString,"/other",Map.empty).contains(cmd))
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
    def edits(parts: Obj*) = NativeEdits.decode(root,List(assistant.add("content",Arr(parts*))))
    def delta(path: String, mode: String, text: String) =
      FileDelta(path,mode,digest(text.getBytes(java.nio.charset.StandardCharsets.UTF_8)))
    val original = Map("fork.txt" -> NativeEdits.FileContent("100644","original\n"))
    val first = delta("fork.txt","100644","changed\n")
    val second = delta("new.py","100644","print(1)\n")

    "require both files at the exact modes even if the remaining path is authentic" in {
      val saved = edits(tool,write("new.py","print(1)\n"))
      assert(saved.attribute(List(first,second),original) == Map(
        "fork.txt" -> NativeEdits.FileContent("100644","changed\n"),
        "new.py" -> NativeEdits.FileContent("100644","print(1)\n")))
      for change <- List(List(first),List(second),Nil,List(first.copy(mode = "100755"),second),
                         List(first,second.copy(sha256 = first.sha256))) do
        intercept[DraftIO.Rejected](saved.attribute(change,original))
    }

    "preserve executable mode, repeated writes and net-zero changes" in {
      val exec = original.updated("fork.txt",NativeEdits.FileContent("100755","original\n"))
      assert(edits(tool).attribute(List(first.copy(mode = "100755")),exec) ==
        Map("fork.txt" -> NativeEdits.FileContent("100755","changed\n")))
      assert(edits(tool,write("fork.txt","original\n")).attribute(Nil,exec) == exec)
      assert(edits(write("fork.txt","intermediate"),tool).attribute(List(first),original) ==
        Map("fork.txt" -> NativeEdits.FileContent("100644","changed\n")))
    }

    def record(from: String,to: String,status: String,body: String = "",added: Int = 0,deleted: Int = 0) =
      val label = s"/fixture/$from"
      Obj("file" -> Str(to),"status" -> Str(status),"additions" -> Num(added),"deletions" -> Num(deleted),
        "patch" -> Str(s"Index: $label\n${"=" * 67}\n--- $label\n+++ $label\n$body"))
    def mutation(name: String,in: Obj,files: Obj*) = Obj("type" -> Str("tool"),"name" -> Str(name),
      "state" -> Obj("status" -> Str("completed"),"input" -> in,"metadata" -> Obj("files" -> Arr(files*))))
    def patch(input: String,files: Obj*) =
      mutation("patch",Obj("patchText" -> Str(s"*** Begin Patch\n$input\n*** End Patch")),files*)
    def rejects(reason: String)(run: => Any) =
      val problem = intercept[DraftIO.Rejected](run).problem
      assert(problem.code == "DIRECTED_UNKNOWN_WORK" && problem.message.contains(reason),problem.toString)

    "derive indented bytes from input with tabs, blanks, multiple hunks and a repeated edit" in {
      val old = "\tfirst\n\told\n\n\tlast\n"
      val before = Map("fork.txt" -> NativeEdits.FileContent("100755",old))
      val body = "@@ -1,4 +1,4 @@\n first\n-old\n+middle\n \n-last\n+end\n"
      val file = record("fork.txt","fork.txt","modified",body,2,2)
      val input = "*** Update File: fork.txt\n@@ \tfirst\n-\told\n+\tmiddle\n@@\n-\tlast\n+\tend\n*** End of File"
      val step = patch(input,file)
      val expected = "\tfirst\n\tmiddle\n\n\tend\n"
      val actual = List(delta("fork.txt","100755",expected))
      assert(edits(step).attribute(actual,before)("fork.txt").text == expected)
      assert(edits(step,write("fork.txt",old)).attribute(Nil,before) == before)
      rejects("expected write is missing")(edits(step).attribute(Nil,before))
      rejects("unexpected file mode")(edits(step).attribute(actual.map(_.copy(mode = "100644")),before))
      rejects("content differs")(edits(step).attribute(List(delta("fork.txt","100755",expected.replace("\t","  "))),before))
      rejects("unexpected changed path")(edits(step).attribute(actual :+ second,before))
      for bad <- List(file.add("file",Str("other")),file.add("deletions",Num(1)),
          file.add("patch",Str(file.text("patch").replace("middle","wrong"))),
          file.add("patch",Str(file.text("patch").replace("+1,4","+1,5")))) do
        rejects("native edit 1")(edits(patch(input,bad)).attribute(actual,before))
      rejects("native edit 2")(edits(write("other","ok"),patch(input,file.add("truncated",Bool(true)))))
      rejects("incomplete")(edits(mutation("patch",Obj.empty,file)))
      rejects("incomplete")(edits(patch(input)))
    }

    "match the native BOM, CRLF and missing final newline behavior" in {
      val old = "\ufeffhead\r\n\tchange\r\nlast"
      val before = Map("fork.txt" -> NativeEdits.FileContent("100644",old))
      val body = "@@ -1,3 +1,3 @@\n head\r\n-\tchange\r\n-last\n\\ No newline at end of file\n+\tchanged\n+last\n"
      val file = record("fork.txt","fork.txt","modified",body,2,2)
      val step = patch("*** Update File: fork.txt\n@@\n-\tchange\n+\tchanged",file)
      val expected = "\ufeffhead\r\n\tchanged\nlast\n"
      assert(edits(step).attribute(List(delta("fork.txt","100644",expected)),before)("fork.txt").text == expected)
      val crlf = old.replace("change","changed")
      val input = Obj("path" -> Str("fork.txt"),"oldString" -> Str("change\n"),"newString" -> Str("changed\n"))
      val exact = record("fork.txt","fork.txt","modified","@@ -2,1 +2,1 @@\n-\tchange\r\n+\tchanged\r\n",1,1)
      val change = mutation("edit",input,exact)
      assert(edits(change).attribute(List(delta("fork.txt","100644",crlf)),before)("fork.txt").text == crlf)
      assert(edits(write("fork.txt",old.tail)).attribute(Nil,before) == before)
      rejects("metadata")(edits(mutation("edit",input.add("newString",Str("wrong")),exact)).attribute(Nil,before))
    }

    "consume a move source and verify the missing newline marker" in {
      val file = record("fork.txt","new.py","modified","@@ -1,1 +1,1 @@\n-original\n+print(1)\n",1,1)
      val change = edits(patch("*** Update File: fork.txt\n*** Move to: new.py\n@@\n-original\n+print(1)",file))
      assert(change.paths == List("fork.txt","new.py"))
      assert(change.attribute(List(FileDelta("fork.txt","deleted",""),second),original) ==
        Map("new.py" -> NativeEdits.FileContent("100644","print(1)\n")))
      rejects("expected deletion")(change.attribute(List(second),original))
      val in = Obj("path" -> Str("fork.txt"),"oldString" -> Str("original\n"),"newString" -> Str("new"))
      val diff = record("fork.txt","fork.txt","modified","@@ -1,1 +1,1 @@\n-original\n+new\n\\ No newline at end of file\n",1,1)
      val edit = edits(mutation("edit",in,diff))
      assert(edit.attribute(List(delta("fork.txt","100644","new")),original)("fork.txt").text == "new")
      rejects("match")(edit.attribute(Nil,Map("fork.txt" -> NativeEdits.FileContent("100644","other\n"))))
    }

    "account for empty additions, deletions, pure moves and repeated destinations" in {
      val add = record("empty","empty","added")
      val remove = record("empty","empty","deleted")
      val create = patch("*** Add File: empty",add)
      val delete = patch("*** Delete File: empty",remove)
      assert(edits(create).attribute(List(delta("empty","100644","")),Map.empty) ==
        Map("empty" -> NativeEdits.FileContent("100644","")))
      assert(edits(create,delete).attribute(Nil,Map.empty).isEmpty)
      val move = patch("*** Update File: fork.txt\n*** Move to: new.py\n@@\n original",record("fork.txt","new.py","modified"))
      assert(edits(move).attribute(List(FileDelta("fork.txt","deleted",""),delta("new.py","100644","original\n")),
        original.updated("fork.txt",NativeEdits.FileContent("100755","original\n"))) ==
        Map("new.py" -> NativeEdits.FileContent("100644","original\n")))
      val twice = patch("*** Add File: f\n+  first\n*** Update File: f\n@@\n-  first\n+  second",
        record("f","f","added","@@ -0,0 +1,1 @@\n+second\n",1),
        record("f","f","modified","@@ -1,1 +1,1 @@\n-first\n+second\n",1,1))
      assert(edits(twice).attribute(List(delta("f","100644","  second\n")),Map.empty)("f").text == "  second\n")
      rejects("metadata")(edits(patch("*** Add File: empty",add.add("additions",Num(1)))).attribute(Nil,Map.empty))
      rejects("metadata")(edits(delete).attribute(Nil,Map.empty))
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
      assert(review(pass("lane:tls").add("progress_evidence",Arr(Str("passed")))) == "incomplete")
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
      val f = question.remove("operations").updated("operations" -> Arr(),"pinned_operations" -> Bool(false),"pinned_lines" -> Bool(true))
      val x = Dispatch(4,Purpose.Implement,Revision("tree","tip"),Obj("open_findings" -> Arr(f),"prior_failures" -> Arr()))
      val v = parse(decision.text("text")).updated("findings_addressed" -> Arr(Str(ref)),
        "operations" -> Obj(ref -> question.required("operations")))
      val response = Review.decode(plan,x,v,Obj.empty,raw,"msg")
      assert(response.report == "ready_for_acceptance")
      assert(response.decision.getOrElse(fail(s"no operations: $response")).obj("operations").keys.toSet == Set("msg_a:tls"))
      val more = v.updated("status" -> Str("continue"),"remaining_obligations" -> Arr(Str("Retest.")),
        "progress_evidence" -> Arr(Str("Checked owner.")))
      val continued = Review.decode(plan,x,more,Obj.empty,raw,"msg")
      assert(continued.decision.exists(_.field("findings_addressed") == Arr(Str("msg_a:tls"))),continued)
      assert(Review.decode(plan,x,more.remove("operations"),Obj.empty,raw,"msg").report == "incomplete")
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
