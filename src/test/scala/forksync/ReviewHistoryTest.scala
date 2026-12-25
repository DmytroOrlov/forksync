package forksync

import org.scalatest.wordspec.AnyWordSpec
import zio.json.ast.Json.*
import JournalJson.*

final class ReviewHistoryTest extends AnyWordSpec:
  private val bound = BoundPath("/fixture","key")
  private val runtime = ImplementAuthority(bound,"","",Map("OPENCODE_DB" -> bound),"provider","model","variant",None,10,30,"",bound)
  private val probe = Focused("grep observed file",".","observed\n",Some(0),true,"assistant","one")
  private val policy = DeliveryApproval("","",Map.empty,1,None,None,None,None,None,None,List(probe.command))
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
    val result = Review.decode(x,verdict(x).updated("verdict" -> Str("findings"),"findings" -> items,"missing_evidence" -> missing),Obj.empty,raw,s"msg_${x.number}")
    assert(result.report == "findings",result.toString)
    append(d,x,result)
  private def address(d: Delivery) =
    val x = dispatch(d)
    val result = Review.decode(x,Obj("schema_version" -> Str("forksync-implement-result/1"),"summary" -> Str("checked"),
      "status" -> Str("ready_for_acceptance"),"findings_addressed" -> Arr(x.manifest.records("open_findings").map(_.field("ref"))*),
      "blockers" -> Arr(),"remaining_obligations" -> Arr(),"knowledge_proposals" -> Obj.empty),Obj.empty,raw,s"msg_${x.number}")
    assert(result.report == "ready_for_acceptance",result.toString)
    shape(append(d,x,result))
  private def claim(d: Delivery,basis: String,checks: Focused*) =
    val x = dispatch(d)
    val refs = x.manifest.records("open_findings").map(_.text("ref"))
    val value = verdict(x).updated("resolved_finding_ids" -> Arr(refs.map(Str(_))*),
      "resolutions" -> Obj(refs.map(_ -> Obj("explanation" -> Str("confirmed"),"basis" -> Str(basis)))*))
    Review.decode(x,value,Obj.empty,raw.copy(focused = Some(checks.toList)),s"msg_${x.number}")
  private val ready = address(finding(shape(Delivery()),Arr()))
  private val reviewed = append(ready,dispatch(ready),claim(ready,"scheduled"))
  private val validated = reviewed.copy(validations = List(validation(reviewed.turns.size)))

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
        Review.decode(x,value,Obj.empty,raw,"review")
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
      def invalid(missing: Arr,fs: Arr) = Review.decode(x,verdict(x).updated("verdict" -> Str("findings"),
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
