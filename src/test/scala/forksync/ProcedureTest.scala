package forksync

import java.nio.file.{Files,Path}
import org.scalatest.wordspec.AnyWordSpec
import zio.json.ast.Json.*
import JournalJson.*

final class ProcedureTest extends AnyWordSpec:
  private val inputs = Map("package.json" -> "a"*64,"pkg/package.json" -> "b"*64,"pkg/gen.ts" -> "c"*64)
  private val grant = Procedure("pkg",inputs,List("pkg/output",".manifest"),List("written"),List("generated"))
  private val tools = Map("BUN_BIN" -> "/bin/bun","RUSTFMT_BIN" -> "/bin/rustfmt")
  private val seed = ContractStore.fixture(Path.of("/fixture"),"identity","f"*40,"e"*40)
  private val policy = seed.plan.deliveryPolicy.copy(environment = tools.updated("HOME","/home"),
    publicTools = Some(tools.map((k,_) => k -> "0"*64)),procedure = Some(grant))
  private val plan = seed.plan.copy(delivery = Some(policy))
  private val state = seed.copy(plan = plan)
  private val x = Review.dispatch(state,(_,_) => Map.empty)
  private val raw = TurnResult("succeeded","idle","hash","incomplete",Nil,Nil,None)
  private val report = parse("""{"schema_version":"forksync-implement-result/1","status":"continue","summary":"Requested generation.","remaining_obligations":["Inspect."],"blockers":[],"findings_addressed":[],"knowledge_proposals":{},"operation":"generate"}""")
  private val result = Review.decode(plan,x,report,Obj.empty,raw,"msg")
  private val turn = EngineeringTurn(Phase.Complete,"ses","msg","id","prompt","hash","refs","index",
    result = Some(result),dispatch = Some(x),delta = Some(Nil),emptySequence = Some(0L))
  private val execution = Execution(0,None,123,List(123),true,"stdout","stderr",None,x.anchor.commit,x.anchor.commit,1)
  private val run = ProcedureRun(1,"proc-"+"a"*32,ProcedureKind.Generate,x.anchor,"d"*64,"a"*64,
    List(execution,execution),finished = true)

  "The package grant" should {
    "keep evidence and active decisions ahead of long inventories on every new dispatch" in {
      val prior = plan.copy(runtime = Some(plan.engineering.copy(reports = ReportContract.Completion)))
      val next = prior.copy(runtime = Some(plan.engineering.copy(reports = ReportContract.Handoff)))
      def files(p: DraftPlan) =
        val dispatch = Review.dispatch(state.copy(plan = p),(_,_) => Map.empty)
        val material = new Invocation(Checkout(Path.of(p.checkout)),p,seed.prepared,Some(dispatch)).material(Array.emptyByteArray)
        (dispatch,Invocation.prompt(p,seed.prepared,Some(dispatch)),String(material.contents("batch-state.json"),java.nio.charset.StandardCharsets.UTF_8))
      val (old,oldText,oldState) = files(prior)
      val (now,text,document) = files(next)
      assert(prior.hash != next.hash && prior.engineering.instructionHash == next.engineering.instructionHash)
      assert(old.manifest.contains("completion_budget") && !old.manifest.contains("procedure_tools"))
      assert(oldText.contains("Request preflight early") && !oldText.contains("automatic preflight"))
      assert(!text.contains("Request preflight early") && text.contains("automatic preflight"))
      assert(!oldState.contains("procedure_tools") && files(DraftPlan.decode(prior.authority)) == files(prior))
      val bindings = now.manifest.obj("procedure_tools")
      assert(bindings.keys.toSet == Procedure.requiredTools)
      assert(bindings.obj("RUSTFMT_BIN") == PublicTool("/bin/rustfmt","0"*64).fields)
      assert(document.indexOf("remaining_obligations") < document.indexOf("procedure_results"))
      assert(document.indexOf("procedure_tools") < document.indexOf("procedure_results"))
      assert(files(DraftPlan.decode(next.authority)) == files(next))
      val changed = policy.copy(publicTools = policy.publicTools.map(_.updated("RUSTFMT_BIN","1"*64)))
      assert(files(next.copy(delivery = Some(changed)))._1.hash != now.hash)
    }

    "bind only observed tools after the approved preparation without changing the approval" in StatusFixture.repository { f =>
      val env = Map("HOME" -> "/private/home","GIT_ALLOW_PROTOCOL" -> "")
      val checks = """[{"workdir":".","argv":["--quick","bun","run","test","test/affected.test.ts"]}]"""
      // The fixture deliberately has spaces. Use its real parent for literal
      // command rendering, and its executable child for the containment check.
      val root = f.root.getParent.toString
      def native(e: Map[String,String]) = Focused.native(checks,root,plan.engineering.interpreter.path,e)
      val approval = policy.copy(environment = env,publicTools = None,prepareInputs = Some(inputs),focused = native(env))
      val original = plan.copy(checkout = root,delivery = Some(approval),inputs = plan.inputs.map(_.copy(sha256 = run.recipe)))
      val observed = tools.map((k,path) => k -> PublicTool(path,"0"*64))
      val bound = original.copy(preparedTools = Some(observed))
      assert(bound.hash == original.hash && DraftPlan.decode(bound.authority) == original)
      assert(bound.deliveryPolicy.focused == native(env ++ tools))
      assert(bound.deliveryPolicy.environment == env ++ tools)
      assert(bound.deliveryPolicy.permissions(Purpose.Implement) != approval.permissions(Purpose.Implement))
      val setup = run.copy(after = 0,kind = ProcedureKind.Prepare,executions = List(execution),tools = Some(observed))
      val command = setup.commands(bound).head
      assert(command == setup.commands(original).head && command.cwd == Path.of(root))
      assert(command.argv == List(original.engineering.interpreter.path,"-I","-B","-S","script/n.py","--prepare"))
      assert(command.env == env.updated("GIT_ALLOW_PROTOCOL","https"))
      assert(run.commands(bound).head.env("BUN_INSTALL_CACHE_DIR") == "/private/home/.bun/install/cache")
      val d = Delivery(procedures = Some(List(setup)))
      ProcedureRun.checkHistory(bound,d,seed.prepared)
      assert(d.before(0) == d && d.blocked.isEmpty)
      for invalid <- List(setup.copy(after = 1),setup.copy(tools = None),setup.copy(recipe = "f"*64),
          setup.copy(executions = List(execution,execution)),setup.copy(revision = Some(x.anchor))) do
        intercept[InvalidEvidence](ProcedureRun.checkHistory(bound,d.copy(procedures = Some(List(invalid))),seed.prepared))
      intercept[DraftIO.Rejected](approval.bind(observed - "BUN_BIN"))
      intercept[DraftIO.Rejected](approval.bind(observed.updated("BUN_BIN",PublicTool("/bin/bun ; echo","0"*64))))
      intercept[DraftIO.Rejected](policy.bind(observed))
      val path = Files.writeString(f.root.resolve("tool"),"tool")
      Files.setPosixFilePermissions(path,java.nio.file.attribute.PosixFilePermissions.fromString("rwx------"))
      for raw <- List(s"""{"BUN_BIN":"$path"}""","""{"BUN_BIN":"bin/bun"}""","""{"PATH":"/bin/sh"}""",
          """{"BUN_BIN":"/bin/sh","BUN_BIN":"/bin/sh"}""") do
        assert(intercept[DraftIO.Rejected](DeliveryApproval.toolPaths(raw,root)).problem.code == "DIRECTED_SETTINGS_INVALID")
      val pending = setup.copy(finished = false,launching = true,executions = Nil,tools = None)
      val s = seed.copy(plan = original,delivery = d.copy(procedures = Some(List(pending))))
      assert(!s.writersReleased && s.reservations == 0 && s.charges == 0 && s.operation == "prepare")
      val log = Path.of("/private/retained/stderr")
      val reason = ProcedureRun.prepareFailure(1,
        "error: encountered diff marker\n  --> src/client.rs:54:1\nsetup result\nHOLD: Setup failed (exit 101): cargo\n",log)
      assert(reason.contains("encountered diff marker --> src/client.rs:54:1") && reason.contains("exit 101") && reason.endsWith(log.toString))
      val failed = setup.copy(tools = None,executions = List(execution.copy(exit = 1)),issue = Some(reason))
      val stopped = d.copy(procedures = Some(List(failed)))
      ProcedureRun.checkHistory(original,stopped,seed.prepared)
      assert(stopped.blocked.contains(Diagnostic("DIRECTED_PREPARATION_FAILED",reason)))
    }

    "freeze optional project checks as protected reading without changing any permission" in {
      val text = "Local validation guide\nπ\n"
      val current = plan.copy(delivery = Some(policy.copy(projectChecks = Some(text))))
      val replay = DraftPlan.decode(current.authority)
      val file = DeliveryApproval.checksFile
      def material(p: DraftPlan) =
        new Invocation(Checkout(Path.of(p.checkout)),p,seed.prepared,Some(x)).material(Array.emptyByteArray)
      assert(replay.hash == current.hash && replay.hash != plan.hash)
      assert(!policy.fields.contains("projectChecks"))
      assert(!material(plan).contents.contains(file))
      assert(material(replay).contents(file).sameElements(text.getBytes(java.nio.charset.StandardCharsets.UTF_8)))
      assert(material(replay).hash != material(plan).hash)
      assert(Invocation.prompt(replay,seed.prepared,Some(x)).contains(Invocation.locator + "/" + file))
      assert(!Invocation.prompt(plan,seed.prepared,Some(x)).contains(file))
      for purpose <- Purpose.values do assert(replay.deliveryPolicy.permissions(purpose) == policy.permissions(purpose))
      succeed
    }

    "preserve reports-3 prompt bytes and freeze the separate edit contract only on opt-in" in {
      for historical <- List(seed.plan,plan) do
        val old = DraftPlan.decode(historical.authority)
        val current = old.copy(runtime = Some(old.engineering.copy(observedEdits = true)))
        def prompt(p: DraftPlan) = Invocation.prompt(p,seed.prepared,Some(x))
        assert(!old.engineering.observedEdits && old.hash == historical.hash)
        assert(prompt(old) == prompt(historical) && !prompt(old).contains("Use Add only"))
        assert(current.hash != old.hash && prompt(current).contains("Use Add only"))
        assert(DraftPlan.decode(current.authority).hash == current.hash)
        assert(prompt(current.copy(runtime = old.runtime)) == prompt(old))
      succeed
    }

    "preserve legacy permissions and require edit attribution even for an allowed output" in StatusFixture.repository { f =>
      val command = """[{"workdir":".","argv":["--extended","bun","run","generate"]}]"""
      intercept[DraftIO.Rejected](Focused.native(command,f.root.toString,"/bin/python",Map.empty))
      val shell = Obj("type" -> Str("tool"),"name" -> Str("shell"),
        "state" -> Obj("status" -> Str("completed"),"metadata" -> Obj("exit" -> Num(0))))
      val edits = NativeEdits.decode(f.root,List(Obj("type" -> Str("assistant"),"content" -> Arr(shell))))
      val failure = intercept[DraftIO.Rejected](edits.attribute(List(FileDelta("pkg/output","100644","x")),Map.empty))
      assert(failure.problem.code == "DIRECTED_UNKNOWN_WORK")
      for purpose <- Purpose.values do
        assert(policy.permissions(purpose) == seed.plan.deliveryPolicy.permissions(purpose))
      assert(!render(policy.permissions(Purpose.Readiness)).contains("generate"))
      assert(Procedure.select(render(grant.fields),tools.keySet) == grant.copy(script = Some("generate")))
      for invalid <- List("../outside","pkg/.git/index","node_modules/link","script/n.py","docs/fork/validation.md",
          "pkg/gen.ts","pkg/package.json","bun.lock","a//file") do
        intercept[DraftIO.Rejected](grant.copy(outputs = List(invalid)).verify(tools.keySet))
      intercept[DraftIO.Rejected](Procedure.select(render(grant.fields.add("command",Str("other"))),tools.keySet))
    }

    "bind the Git reader and reserve generated edits only on a fresh delivery" in {
      val fresh = policy.copy(sourceReader = Some(DeliveryApproval.readerHash),
        procedure = Some(Procedure.select(render(grant.fields),tools.keySet)))
      assert(policy.generatedPaths.isEmpty && fresh.generatedPaths == grant.outputs)
      val current = plan.copy(delivery = Some(fresh))
      assert(DraftPlan.decode(current.authority).hash == current.hash)
      assert(plan.hash != current.hash)
      assert(!render(plan.authority).contains("git_source"))
      assert(!Invocation.prompt(plan,seed.prepared,Some(x)).contains("git_source"))
      assert(Invocation.prompt(current,seed.prepared,Some(x)).contains("git_source"))
      for purpose <- Purpose.values do
        val rules = fresh.permissions(purpose).elements.toList.flatMap(_.asObject)
        assert(rules.exists(_.field("action") == Str("git_source")) == (purpose != Purpose.Clarify))
        val before = policy.permissions(purpose).elements.toList.flatMap(_.asObject)
        assert(rules.filter(_.field("action") == Str("shell")) == before.filter(_.field("action") == Str("shell")))
        assert(rules.exists(r => r.field("action") == Str("edit") && r.field("resource") == Str("pkg/output") &&
          r.field("effect") == Str("deny")) == (purpose == Purpose.Implement))
      val stale = fresh.copy(sourceReader = Some("0"*64))
      assert(intercept[DraftIO.Rejected](stale.verify(plan.engineering)).problem.code == "DIRECTED_AUTHORITY_CHANGED")
    }

    "freeze ordered scripts and attribute each output to just its own producer" in {
      val extra = PackageScript("other","build:registry",List("other/table"),List("indexed"),List("registry"))
      val both = grant.copy(inputs = inputs.updated("other/package.json","d"*64),script = Some("generate"),additional = Some(List(extra)))
      val current = plan.copy(delivery = Some(policy.copy(procedure = Some(both))))
      assert(Procedure.select(render(both.fields),tools.keySet) == both)
      assert(DraftPlan.decode(current.authority).hash == current.hash)
      val approval = both.description
      val second = approval.indexOf(extra.description)
      assert(approval.indexOf("pkg/output") > approval.indexOf("bun run generate in pkg") &&
        approval.indexOf("pkg/output") < second && second < approval.indexOf("other/table"))
      assert(both.inputs.forall((path,hash) => approval.contains(hash + "  " + path)))
      val chain = run.commands(current)
      assert(chain.map(_.argv.drop(1)) == List(Procedure.install.tail,List("run","generate"),List("run","build:registry")))
      assert(chain.map(_.cwd.getFileName.toString) == List("repo","pkg","other"))
      val change = FileDelta("other/table","100644","e"*64)
      assert(ProcedureFiles.unexpected(both.outputs,List(change)).contains(change.path))
      assert(ProcedureFiles.unexpected(extra.outputs,List(change)).isEmpty)
      for bad <- List(extra.copy(script = "--shell"),extra.copy(script = "build && bad"),extra.copy(workdir = "unbound"),
          extra.copy(outputs = List("PKG/output")),extra.copy(outputs = List("pkg/gen.ts")),extra.copy(lanes = Nil)) do
        intercept[DraftIO.Rejected](both.copy(additional = Some(List(bad))).verify(tools.keySet))
      val stopped = run.copy(delta = List(change),rejectedOutput = Some(change.path))
      val d = Delivery(turns = List(turn),procedures = Some(List(stopped)))
      ProcedureRun.checkHistory(current,d,seed.prepared)
      assert(d.pendingRun.isEmpty && !stopped.passed && d.blocked.exists(_.code == "DIRECTED_GENERATION_OUTPUT"))
      intercept[InvalidEvidence](ProcedureRun.checkHistory(current,d.copy(procedures =
        Some(List(stopped.copy(executions = List.fill(3)(execution))))),seed.prepared))
    }

    "select only the two literal operations on an approved IMPLEMENT continuation" in {
      assert(result.decision.contains(report),result)
      assert(ProcedureKind.request(turn).contains(ProcedureKind.Generate))
      for kind <- ProcedureKind.requested do
        val prompt = Invocation.prompt(plan,seed.prepared,Some(x))
        assert(prompt.contains("\"operation\":\"" + kind.code + "\""))
        val value = report.add("operation",Str(kind.code))
        assert(Review.decode(plan,x,value,Obj.empty,raw,"msg").decision.contains(value))
        assert(Review.decode(seed.plan,x,value,Obj.empty,raw,"msg").report == "incomplete")
      for value <- List(report.add("operation",Str("prepare")),report.add("operation",Str("generate --force")),report.add("operation",Obj.empty),
          report.updated("status" -> Str("ready_for_acceptance"),"remaining_obligations" -> Arr()),
          report.updated("status" -> Str("hold"),"blockers" -> Arr(Str("stop")))) do
        assert(Review.decode(plan,x,value,Obj.empty,raw,"msg").report == "incomplete",render(value))
      assert(DraftPlan.decode(plan.authority).hash == plan.hash)
      assert(run.commands(plan).last.argv == List("/bin/bun","run","generate"))
      val quick = run.copy(kind = ProcedureKind.Preflight).commands(plan)
      assert(quick.map(_.argv) == List(List(plan.engineering.interpreter.path,run.workspace.resolve("n.py").toString,"--quick")))
    }

    "distinguish a recorded input refusal from an unfinished operation without a wait" in {
      val refused = run.copy(executions = Nil,issue = Some("changed approved input pkg/gen.ts"))
      val d = Delivery(turns = List(turn),procedures = Some(List(refused)))
      ProcedureRun.checkHistory(plan,d,seed.prepared)
      assert(d.pendingRun.isEmpty && d.blocked.exists(_.code == "DIRECTED_PROCEDURE_UNVERIFIED"))
      for launching <- List(false,true) do
        val unknown = refused.copy(finished = false,launching = launching,issue = None)
        val pending = d.copy(procedures = Some(List(unknown)))
        assert(pending.pendingRun.contains(unknown) && unknown.inputRejection.isEmpty)
      intercept[InvalidEvidence](ProcedureRun.checkHistory(plan,d.copy(procedures =
        Some(List(refused.copy(launching = true)))),seed.prepared))
    }

    "require actual progress after a request, no-op, nonzero exit or plan check" in {
      val d = Delivery(turns = List(turn))
      assert(d.operation == "procedure")
      for r <- List(run,run.copy(executions = List(execution.copy(exit = 1)),issue = Some("failed")),
          run.copy(kind = ProcedureKind.Preflight,executions = List(execution))) do
        val next = d.copy(procedures = Some(List(r)))
        assert(next.blocked.exists(_.code == "DIRECTED_PROGRESS_UNVERIFIED"))
        assert(next.before(0) == Delivery())
        assert(next.copy(turns = List(turn.copy(result = Some(result.copy(observations = Some(List("fact"))))))).blocked.isEmpty)
      val uncertain = run.copy(executions = List(execution),finished = false,launching = true)
      val pending = state.copy(delivery = d.copy(procedures = Some(List(uncertain))))
      assert(!pending.writersReleased && pending.operation == "generate" && pending.charges == 0)
      val r = run.copy(revision = Some(Revision("tree","commit")),delta = List(FileDelta("pkg/output","100644","hash")))
      val adopted = d.copy(procedures = Some(List(r)))
      assert(adopted.blocked.isEmpty && adopted.anchor(seed.prepared).commit == "commit")
      assert(adopted.refs(plan).values.toList == List("commit"))
    }

    "include ignored additions, deletions and mode changes, and reject a redirected file" in StatusFixture.repository { f =>
      val dir = Files.createDirectory(f.root.resolve("work"))
      val output = Files.writeString(dir.resolve("old"),"old")
      val other = Files.writeString(dir.resolve("existing"),"old")
      val before = ProcedureFiles.snapshot(dir)
      Files.delete(output)
      Files.setPosixFilePermissions(other,java.nio.file.attribute.PosixFilePermissions.fromString("rwx------"))
      Files.writeString(dir.resolve(".ignored"),"unexpected")
      val changes = ProcedureFiles.delta(before,ProcedureFiles.snapshot(dir))
      assert(changes.map(r => r.path -> r.mode) == List(".ignored" -> "100644","existing" -> "100755","old" -> "deleted"))
      assert(ProcedureFiles.unexpected(grant.allOutputs,changes).contains(".ignored"))
      Files.createSymbolicLink(output,other.getFileName)
      intercept[DraftIO.Rejected](ProcedureFiles.file(dir,"old"))
    }
  }
