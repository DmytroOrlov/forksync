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

    "leave shell and edit attribution unchanged even for an allowed output" in StatusFixture.repository { f =>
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
      assert(Procedure.select(render(grant.fields),tools.keySet) == grant)
      for invalid <- List("../outside","pkg/.git/index","node_modules/link","script/n.py","docs/fork/validation.md",
          "pkg/gen.ts","pkg/package.json","bun.lock","a//file") do
        intercept[DraftIO.Rejected](grant.copy(outputs = List(invalid)).verify(tools.keySet))
      intercept[DraftIO.Rejected](Procedure.select(render(grant.fields.add("command",Str("other"))),tools.keySet))
    }

    "select only the two literal operations on an approved IMPLEMENT continuation" in {
      assert(result.decision.contains(report),result)
      assert(ProcedureKind.request(turn).contains(ProcedureKind.Generate))
      for kind <- ProcedureKind.values do
        val prompt = Invocation.prompt(plan,seed.prepared,Some(x))
        assert(prompt.contains("\"operation\":\"" + kind.code + "\""))
        val value = report.add("operation",Str(kind.code))
        assert(Review.decode(plan,x,value,Obj.empty,raw,"msg").decision.contains(value))
        assert(Review.decode(seed.plan,x,value,Obj.empty,raw,"msg").report == "incomplete")
      for value <- List(report.add("operation",Str("generate --force")),report.add("operation",Obj.empty),
          report.updated("status" -> Str("ready_for_acceptance"),"remaining_obligations" -> Arr()),
          report.updated("status" -> Str("hold"),"blockers" -> Arr(Str("stop")))) do
        assert(Review.decode(plan,x,value,Obj.empty,raw,"msg").report == "incomplete",render(value))
      assert(DraftPlan.decode(plan.authority).hash == plan.hash)
      assert(run.commands(plan).last.argv == List("/bin/bun","run","generate"))
      val quick = run.copy(kind = ProcedureKind.Preflight).commands(plan)
      assert(quick.map(_.argv) == List(List(plan.engineering.interpreter.path,run.workspace.resolve("n.py").toString,"--quick")))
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
      intercept[DraftIO.Rejected](ProcedureFiles.authorize(grant,changes))
      Files.createSymbolicLink(output,other.getFileName)
      intercept[DraftIO.Rejected](ProcedureFiles.file(dir,"old"))
    }
  }
