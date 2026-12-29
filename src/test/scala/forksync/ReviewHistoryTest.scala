package forksync

import org.scalatest.wordspec.AnyWordSpec
import zio.json.ast.Json.*
import JournalJson.*

final class ReviewHistoryTest extends AnyWordSpec:
  private val bound = BoundPath("/fixture","key")
  private val runtime = ImplementAuthority(bound,"","",Map("OPENCODE_DB" -> bound),"provider","model","variant",None,10,30,"",bound)
  private val probe = Focused("grep observed file",".","observed\n",Some(0),true,"assistant","one")
  private val frozen = probe.copy(command =
    s"/usr/bin/env -i -C /fixture PATH=/bin /tools/python /fixture/${Invocation.locator}/n.py --quick node --version",call = "f0")
  private val policy = DeliveryApproval("","",Map.empty,1,None,None,None,None,None,None,List(frozen.command,probe.command),
    evidence = Some(EvidencePolicy(Nil)))
  private val inputs = DraftPlan.required.map(ProjectInput(_,"","original",""))
  private val p = DraftPlan("","/fixture","","","","","","","",History.Single,"",None,inputs,Some(runtime),Some(policy))
  private val candidate = Candidate(List(Revision("tree","tip")),"parent",Recipe("blob","recipe",List("run"),Map.empty,30),
    inputs.map(i => i.path -> i.sha256).toMap)
  private val draft = Provisional("tip",MergeEvidence("tree",0,Nil,Nil),"")
  private val raw = TurnResult("succeeded","idle","hash","incomplete",Nil,Nil,None)
  private val receipt = Obj("commit" -> Str("tip"),"receipt_id" -> Str("v"),"exit_code" -> Num(0),
    "execution_complete" -> Bool(true),"cleanup_verified" -> Bool(true),"verified_logs" -> Obj("tls" -> Str("observed\n")))
  private def validation(after: Int) = Validation(after,"v",candidate,"msg_ready",ValidationPhase.linked,receipt = Some(receipt))
  private val question = Obj("id" -> Str("tls"),"runtime" -> Bool(true),"blocking" -> Bool(true),
    "observations" -> Arr(Str("observed")),"operations" -> Arr(Obj("command" -> Str(probe.command)),Obj("lane" -> Str("tls"))),
    "owner" -> Str("TLS"),"requirement" -> Str("policy"),"evidence" -> Str("missing"),"required_outcome" -> Str("reject"),
    "decisive_verification" -> Str("verify"))
  private def state(d: Delivery) = Preparation(p,DraftStep.Prepared,Some(draft),delivery = d)
  private def dispatch(d: Delivery) = Review.dispatch(state(d),(_,_) => Map("tls" -> Set("observed")))
  private def append(d: Delivery,x: Dispatch,result: TurnResult) =
    val t = EngineeringTurn(Phase.Complete,"ses",s"msg_${x.number}","a","","","","",result = Some(result),
      dispatch = Some(x),delta = Some(Nil))
    d.copy(turns = d.turns :+ t)
  private def shape(d: Delivery) = d.copy(shapes = d.shapes :+ Shape(d.turns.size,candidate.tip,Obj.empty,Some(candidate),adopted = true))
  private def verdict(x: Dispatch) = Obj("review_ref" -> Str(x.ref),"purpose" -> Str(x.purpose.label),"verdict" -> Str("pass"),
    "findings" -> Arr(),"missing_evidence" -> Arr(),"resolved_finding_ids" -> Arr(),"knowledge_proposals" -> Obj.empty,
    "validation_assessment" -> Str("Inspect the actual producer."))
  private def finding(d: Delivery,missing: Arr,items: Arr = Arr(question)) =
    val x = dispatch(d)
    val result = Review.decode(p,x,verdict(x).updated("verdict" -> Str("findings"),"findings" -> items,"missing_evidence" -> missing),Obj.empty,raw,s"msg_${x.number}")
    assert(result.report == "findings",result.toString)
    append(d,x,result)
  private def address(d: Delivery) =
    val x = dispatch(d)
    val result = Review.decode(p,x,Obj("schema_version" -> Str("forksync-implement-result/1"),"summary" -> Str("checked"),
      "status" -> Str("ready_for_acceptance"),"findings_addressed" -> Arr(x.manifest.records("open_findings").map(_.field("ref"))*),
      "blockers" -> Arr(),"remaining_obligations" -> Arr(),"knowledge_proposals" -> Obj.empty),Obj.empty,raw,s"msg_${x.number}")
    assert(result.report == "ready_for_acceptance",result.toString)
    shape(append(d,x,result))
  private def claim(d: Delivery,basis: String,checks: Focused*) = cite(p,dispatch(d),basis,checks*)
  private def cite(plan: DraftPlan,x: Dispatch,basis: String,checks: Focused*) =
    val refs = x.manifest.records("open_findings").map(_.text("ref"))
    val value = verdict(x).updated("resolved_finding_ids" -> Arr(refs.map(Str(_))*),
      "resolutions" -> Obj(refs.map(_ -> Obj("explanation" -> Str("confirmed"),"basis" -> Str(basis)))*))
    Review.decode(plan,x,value,Obj.empty,raw.copy(focused = Some(checks.toList)),s"msg_${x.number}")
  private val ready = address(finding(shape(Delivery()),Arr()))

  "Proposal references" should {
    "survive journal ordering without losing chronology, attribution or changed text" in {
      import zio.json.*
      def addNotes(d: Delivery, notes: Obj) = append(d,dispatch(d),raw.copy(
        report = "continue",decision = Some(Obj("knowledge_proposals" -> notes))))
      val first = addNotes(Delivery(),Obj("seams" -> Str("first")))
      val notes = Obj("seams" -> Str("owner"),"keepers" -> Str("control"))
      val live = addNotes(first,notes)
      val saved = render(live.fields,compact = true).fromJson[Delivery].fold(e => fail(e),identity)
      val before = dispatch(live)
      val after = dispatch(saved)
      assert(before == after && before.hash == after.hash)
      val index = before.manifest.obj("proposal_index")
      assert(index.obj("K1").text("text") == "first")
      assert(index.obj("K2").text("text") == "control")
      assert(index.obj("K3").text("text") == "owner")
      val repeated = addNotes(live,Obj("seams" -> Str("control")))
      val shared = dispatch(repeated).manifest.obj("proposal_index").obj("K2")
      assert(shared.field("documents") == Arr(Str("keepers"),Str("seams")))
      assert(shared.field("turns") == Arr(Str("msg_2"),Str("msg_3")))
      val changed = addNotes(first,notes.add("seams",Str("moved")))
      assert(dispatch(changed).manifest.obj("proposal_index") != index)
    }
  }

  "Delivery headroom" should {
    def at(d: Delivery, available: Int, runs: Int = 1) =
      val s = state(d)
      s.copy(plan = p.copy(runtime = Some(runtime.copy(reports = ReportContract.Completion)),
        delivery = Some(policy.copy(maxTurns = Some(s.reservations + available),maxRuns = Some(s.charges + runs)))))
    def report(d: Delivery,name: String) = append(d,dispatch(d),raw.copy(report = name,
      decision = Some(Obj("knowledge_proposals" -> Obj.empty))))
    def path(d: Delivery) =
      val w = at(d,8)
      Review.dispatch(w,(_,_) => Map.empty).manifest.obj("completion_budget").field("path")

    "price corrections by their actual purpose and only reuse evidence for an identical shape" in {
      val initial = Delivery()
      val clarification = report(initial,"clarify")
      assert(path(clarification) == Arr(Str("clarification"),Str("readiness"),Str("final")))
      assert(at(clarification,2).reservationLimit.exists(_.message.contains("short by 1")))
      val review = shape(report(initial,"ready_for_acceptance"))
      assert(path(report(review,"correct_review")) == Arr(Str("readiness"),Str("final")))
      assert(at(review,1).reservationLimit.exists(_.message.contains("short by 1")))
      val passed = report(review,"pass")
      assert(at(passed,0).launchLimit.nonEmpty && at(passed,1).launchLimit.isEmpty)
      val green = passed.copy(validations = List(validation(passed.turns.size)))
      val follow = finding(green,Arr())
      assert(path(follow) == Arr(Str("implement"),Str("final_followup")))
      assert(at(follow,2,0).reservationLimit.isEmpty)
      assert(at(follow,1,0).reservationLimit.nonEmpty)
      val reshaped = shape(report(follow,"ready_for_acceptance"))
      assert(at(reshaped,1,0).reservationLimit.isEmpty)
      assert(path(report(reshaped,"correct_review")) == Arr(Str("final_followup")))
      val different = candidate.copy(commits = List(candidate.tip.copy(commit = "changed")))
      val moved = reshaped.copy(shapes = reshaped.shapes.init :+ reshaped.shapes.last.copy(candidate = Some(different)))
      assert(path(moved) == Arr(Str("readiness"),Str("final")))
      assert(at(moved,5,0).reservationLimit.exists(_.message.contains("validation")))
    }

    "freeze the prefix, exclude an already paid reservation from new spending and preserve earlier prompt bytes" in {
      val s = at(Delivery(),3)
      val x = DeliveryRun.dispatch(s)
      val facts = x.manifest.obj("completion_budget")
      assert(facts.field("available") == Num(3) && facts.field("minimum") == Num(3))
      val pending = EngineeringTurn(Phase.Prepared,"ses","msg","a","","","","",dispatch = Some(x))
      val reserved = s.copy(turn = Some(pending))
      assert(reserved.reservations == 1 && reserved.reservationLimit.isEmpty)
      assert(reserved.completionBudget(x.purpose).fields == facts)
      val old = dispatch(Delivery())
      assert(!old.manifest.contains("completion_budget"))
      assert(!Invocation.prompt(p,draft,Some(old)).contains("Shared model reservations"))
      assert(Invocation.prompt(s.plan,draft,Some(x)).contains("implement -> readiness -> final"))
    }
  }

  "Intermediate ownership" should {
    "retain the original report without shaping, binding owners or paying for unsupported progress" in {
      val series = p.copy(history = History.References(List("one","two","three")))
      def pending(d: Delivery) = Review.dispatch(state(d).copy(plan = series),(_,_) => Map.empty)
      val x = pending(Delivery())
      val suggestions = Obj("test.py" -> Num(1),"source.py" -> Arr(Num(1),Num(3)),"docs/fork/seams.md" -> Num(1))
      val items = Arr((1 to 5).map(n => Str("requirement " + n))*)
      val notes = Obj("keepers" -> Str("Preserve layout."),"seams" -> Str("Moved formatter."))
      val value = Obj("schema_version" -> Str("forksync-implement-result/1"),"summary" -> Str("Updated."),
        "status" -> Str("continue"),"remaining_obligations" -> items,"blockers" -> Arr(),"findings_addressed" -> Arr(),
        "owners" -> suggestions,"knowledge_proposals" -> notes)
      def decode(v: Obj) = Review.decode(series,x,v,Obj.empty,raw,"msg_1")
      val result = decode(value)
      assert(result.report == "continue" && result.decision.contains(value),result.toString)
      for blank <- List("", " \t") do
        val malformed = value.add("knowledge_proposals",notes.add("keepers",Str(blank)))
        val rejected = decode(malformed)
        assert(rejected.report == "incomplete" && rejected.issue.contains(TurnIssue.InvalidField("knowledge_proposals")),
          rejected.toString)
      val partial = append(Delivery(),x,result)
      assert(partial.owners == Obj.empty && partial.operation == "implement")
      assert(Progress.blocked(Nil,partial.turns.head).exists(_.code == "DIRECTED_PROGRESS_UNVERIFIED"))
      val next = pending(partial)
      assert(next.manifest.field("previous_owners") == Obj.empty && next.manifest.field("remaining_obligations") == items)
      assert(next.manifest.obj("proposal_index").values.map(_.asObject.map(_.field("text"))).flatten.toSet == notes.values.toSet)
      val finalOwners = Obj("test.py" -> Num(2))
      val complete = value.remove("remaining_obligations").remove("owners").updated("status" -> Str("ready_for_acceptance"),"remaining_obligations" -> Arr(),"owners" -> finalOwners)
      val response = Review.decode(series,next,complete,Obj.empty,raw,"msg_2")
      assert(response.report == "ready_for_acceptance",render(complete) + " " + response.toString)
      val finished = append(partial,next,response)
      assert(finished.operation == "shape" && finished.owners == finalOwners)
      assert(decode(value.remove("blockers")).issue.contains(TurnIssue.MissingField("blockers")))
      for invalid <- List(value.add("blockers",Arr(Str("unresolved"))),value.add("findings_addressed",Arr(Str("T9.1"))),
          value.add("owners",Obj("x" -> Num(4))),complete.add("owners",Obj("/escape" -> Num(1)))) do
        assert(decode(invalid).report == "incomplete",render(invalid))
      val previous = series.copy(runtime = Some(runtime.copy(reports = ReportContract.Original)))
      assert(Review.decode(previous,x,value,Obj.empty,raw,"msg_1") == raw.copy(proof = Some(Obj.empty)))
    }
  }
  private val reviewed = append(ready,dispatch(ready),claim(ready,"scheduled"))
  private val validated = reviewed.copy(validations = List(validation(reviewed.turns.size)))

  "Current witnesses on a shaped candidate" should {
    val alternatives = question.remove("operations").add("operations",Arr(Obj("command" -> Str(frozen.command)),Obj("command" -> Str(probe.command)),
      Obj("lane" -> Str("tls"))))
    lazy val changed = address(finding(shape(Delivery()),Arr(),Arr(alternatives)))
    lazy val x = dispatch(changed)

    "exclude a different F0 recipe even when another producer makes current available" in {
      assert(x.manifest.field("approved_commands") == Arr(Str(frozen.command),Str(probe.command)))
      val stale = cite(p,x,"current",frozen)
      assert(stale.report == "correct_review" && stale.obligations.exists(_.contains("F0 recipe")))
      val retry = append(changed,x,stale)
      assert(claim(retry,"W3.1").report == "correct_review")
      assert(cite(p,x,"current",probe.copy(command = "grep observed elsewhere")).report == "correct_review")
      assert(cite(p,x,"current",probe,probe.copy(exit = Some(3))).report == "correct_review")
      assert(cite(p,x,"current",probe.copy(output = "wrong"),probe).report == "correct_review")
      assert(cite(p,x,"scheduled").report == "pass")
      val unchanged = candidate.copy(recipe = candidate.recipe.copy(sha256 = p.input("script/n.py").sha256))
      val same = changed.copy(shapes = changed.shapes.map(_.copy(candidate = Some(unchanged))))
      assert(claim(same,"current",frozen).report == "pass")
    }
    "keep a pre-policy approval on its original evidence rules" in {
      val old = p.copy(delivery = Some(policy.copy(evidence = None)))
      val legacy = Review.dispatch(state(changed).copy(plan = old),(_,_) => Map.empty)
      assert(!legacy.manifest.contains("prior_failures"))
      assert(cite(old,legacy,"current",frozen).report == "pass")
    }
    "retain the actual first applicable index and reuse only that witness on final review" in {
      for (checks,index) <- List((List(frozen,probe),1),(List(probe,frozen),0),(List(probe),0)) do
        val answer = cite(p,x,"current",checks*)
        assert(answer.report == "pass",answer.obligations)
        val facts = answer.proof.toList.flatMap(_.obj("witnesses").obj("T3.1").records("witnesses"))
        assert(facts.map(_.field("index")) == List(Num(index)))
        assert(facts.map(_.field("tool")) == List(Str(probe.call)))
        val d = append(changed,x,answer).copy(validations = List(validation(x.number)))
        assert(claim(d,s"W3.${index+1}").report == "pass")
        if checks.contains(frozen) then assert(claim(d,s"W3.${checks.indexOf(frozen)+1}").report == "correct_review")
        assert(claim(d,"lane:tls").report == "pass")
        assert(claim(d,"lane:other").report == "correct_review")
      succeed
    }
  }

  "A runtime evidence handoff" should {
    "let the addressing turn fill absent and explicitly empty controls exactly once" in {
      for lines <- List(None,Some(Arr()),question.get("observations"))
          ops <- List(None,Some(Arr()),question.get("operations")) do
        val f = (lines.map("observations" -> _) ++ ops.map("operations" -> _))
          .foldLeft(question.remove("observations").remove("operations"))((o,e) => o.add(e._1,e._2))
        val asked = finding(shape(Delivery()),Arr(Str("tls")),Arr(f))
        def supply(x: Dispatch,keys: List[String]) =
          val ref = x.manifest.records("open_findings").headOption.getOrElse(fail("missing finding")).text("ref")
          val base = Obj("schema_version" -> Str("forksync-implement-result/1"),"summary" -> Str("investigated"),
            "status" -> Str("ready_for_acceptance"),"findings_addressed" -> Arr(Str(ref)),
            "blockers" -> Arr(),"remaining_obligations" -> Arr(),"knowledge_proposals" -> Obj.empty)
          val body = keys.foldLeft(base)((o,k) => o.add(k,Obj(ref -> question.required(k))))
          Review.decode(p,x,body,Obj.empty,raw,s"msg_${x.number}")
        val x = dispatch(asked)
        val fields = List("observations","operations")
        val response = supply(x,fields.filter(k => !f.get(k).exists(_ != Arr())))
        assert(response.report == "ready_for_acceptance",render(f))
        val ready = shape(append(asked,x,response))
        assert(claim(ready,"current",probe).report == "pass",render(f))
        val again = dispatch(finding(ready,Arr(Str("T3.1")),Arr()))
        for key <- fields do assert(supply(again,List(key)).report == "incomplete",key)
      succeed
    }
  }

  "The repeat guard" should {
    "distinguish two open questions and reject an alias for the original one on unchanged evidence" in {
      val other = question.updated("id" -> Str("other"),"owner" -> Str("second owner"))
      val both = address(finding(shape(Delivery()),Arr(),Arr(question,other)))
      val first = finding(both,Arr(Str("T3.1")),Arr())
      val second = finding(address(first),Arr(Str("T5.2")),Arr())
      val repeated = finding(address(second),Arr(Str("msg_1:other")),Arr())
      def blocker(d: Delivery) = d.turns.lastOption.flatMap(Progress.blocked(d.turns,_))
      assert(blocker(first).isEmpty)
      assert(blocker(second).isEmpty)
      assert(blocker(repeated).exists(_.code == "DIRECTED_VETO_OPEN"))
      val fresh = finding(ready,Arr(),Arr(question.add("id",Str("renamed"))))
      assert(blocker(fresh).exists(_.code == "DIRECTED_VETO_OPEN"))
    }
  }

  "A correction on the same candidate" should {
    "keep a contrary check from a rejected report, but allow a new successful observation" in {
      for bad <- List(probe.copy(exit = Some(1)),probe.copy(output = ""),probe.copy(complete = false)) do
        val rejected = claim(validated,"lane:tls",bad)
        assert(rejected.report == "correct_review")
        val next = append(validated,dispatch(validated),rejected)
        assert(claim(next,"lane:tls").report == "correct_review")
        assert(claim(next,"current",probe).report == "pass")
      val typo = claim(validated,"lane:other")
      assert(claim(append(validated,dispatch(validated),typo),"lane:tls").report == "pass")
    }
    "resolve a local missing ID to its origin, excluding only the existing receipt" in {
      val first = shape(Delivery(validations = List(validation(0))))
      val next = address(finding(first,Arr(Str("tls"))))
      assert(claim(next,"lane:tls").report == "correct_review")
    }
    "require actual changed knowledge for indexed or fresh proposals" in {
      def review(key: String,change: String,basis: String) =
        val note = Obj("keepers" -> Str("Verified roots"))
        val earlier = if key == "K1" then append(Delivery(),dispatch(Delivery()),raw.copy(
          report = "ready_for_acceptance",decision = Some(Obj("knowledge_proposals" -> note)))) else Delivery()
        val c = candidate.copy(knowledge = candidate.knowledge.updated(change,"edited"))
        val x = dispatch(earlier.copy(shapes = List(Shape(earlier.turns.size,c.tip,Obj.empty,Some(c),adopted = true))))
        val value = verdict(x).updated("knowledge_proposals" -> (if key == "K1" then Obj.empty else note),
          "resolutions" -> Obj(key -> Obj("basis" -> Str(basis),"explanation" -> Str("Reviewed the keeper"))))
        Review.decode(p,x,value,Obj.empty,raw,"review")
      for key <- List("K1","keepers") do
        assert(review(key,"script/n.py","applied").report == "correct_review")
        assert(review(key,"other","applied").report == "correct_review")
        assert(review(key,"other","covered").report == "pass")
        assert(review(key,"docs/fork/keepers.md","applied").report == "pass")
      succeed
    }
    "reject stale, duplicate or unbound controls and distinguish an unrelated observation" in {
      val x = dispatch(ready)
      val current = x.manifest.records("open_findings").headOption.getOrElse(fail("missing TLS finding"))
      def invalid(missing: Arr,fs: Arr) = Review.decode(p,x,verdict(x).updated("verdict" -> Str("findings"),
        "missing_evidence" -> missing,"findings" -> fs),Obj.empty,raw,"msg_3")
      assert(invalid(Arr(current.field("id"),current.field("ref")),Arr()).report != "findings")
      assert(invalid(Arr(Str("T1.1")),Arr()).report != "findings")
      val wrong = question.add("operations",Arr(Obj("lane" -> Str("tls"),"controls" -> Arr(Num(1),Num(2)))))
      assert(invalid(Arr(),Arr(wrong)).report != "findings")
      assert(claim(validated,"lane:tls",probe.copy(command = "grep other file",exit = Some(1))).report == "pass")
    }
    "allow a later lane after a readiness handoff" in {
      val asked = address(finding(ready,Arr(Str("T3.1")),Arr()))
      val pass = claim(asked,"scheduled")
      assert(pass.report == "pass")
      val next = append(asked,dispatch(asked),pass)
      assert(claim(next.copy(validations = List(validation(next.turns.size))),"lane:tls").report == "pass")
    }
  }

  "Diagnostic timing" should {
    "use native run boundaries, ignore polls and omit unavailable or incomparable history" in {
      val time = Obj("created" -> Num(1),"ran" -> Num(100),"completed" -> Num(7600))
      val shell = Obj("type" -> Str("tool"),"time" -> time,"name" -> Str("shell"),
        "state" -> Obj("status" -> Str("running"),"input" -> Obj("command" -> Str(frozen.command))))
      val rows = List(Obj("content" -> Arr(shell)))
      assert(Timing.duration(shell).contains(7500))
      assert(Timing.duration(Obj("time" -> time.remove("ran"))).isEmpty)
      assert(Timing.duration(Obj("time" -> time.add("completed",Num(10)))).isEmpty)
      val activity = Timing.activity(rows,policy.focused,200)
      assert(activity == Timing.activity(rows,policy.focused,90000))
      assert(activity.flatMap(_.command).contains(frozen.command))
      assert(Timing.activity(rows,Nil,200).flatMap(_.command).isEmpty)
      val past = append(Delivery(),dispatch(Delivery()),raw.copy(focused = Some(List(frozen.copy(durationMs = Some(7500))))))
      val durations = Timing.completed(p,past)
      assert(durations.get(Timing.focusKey(p,frozen.command)).contains(7500))
      assert(!durations.contains(Timing.focusKey(p,frozen.command+" other")))
      val changed = p.copy(inputs = p.inputs.map(_.copy(sha256 = "new")))
      val env = p.copy(delivery = Some(policy.copy(environment = Map("PATH" -> "/another"))))
      assert(!durations.contains(Timing.focusKey(changed,frozen.command)))
      assert(!durations.contains(Timing.focusKey(env,frozen.command)))
      assert(Timing.comparison(78000,None).isEmpty && Timing.comparison(78000,Some(7500)).contains("slow"))
      assert(!Timing.slow(7900,7500))
      val lane = Obj("argv" -> Arr(Str("check")),"selection" -> Arr(Str("file")),"environment_sha256" -> Str("A"))
      assert(Timing.laneMs(lane).isEmpty)
      for field <- List("argv","selection","environment_sha256") do
        assert(Timing.laneKey(p,validation(1),lane) != Timing.laneKey(p,validation(1),lane.add(field,Str("new"))))
    }
  }
