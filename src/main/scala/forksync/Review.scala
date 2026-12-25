package forksync

import java.nio.charset.StandardCharsets.UTF_8
import zio.json.ast.Json
import Json.*
import JournalJson.*

/** Facts are frozen before the request. A claim to have repaired a finding
  * never removes the originating question from the reviewer's scope.
  */
private object Review:
  private def check(condition: Boolean): Unit = if !condition then throw InvalidEvidence("decision")
  private def nonblank(s: String) = s.strip().nonEmpty && !s.contains('\u0000') && UTF_8.newEncoder().canEncode(s)
  private def string(value: Json) = value.asString.filter(nonblank).getOrElse(throw InvalidEvidence("text"))
  private def strings(value: Json): List[String] =
    val result = value.asArray.getOrElse(throw InvalidEvidence("list")).toList.map(string)
    check(result.distinct == result)
    result
  private def array(values: List[String]) = Arr(values.map(Str(_))*)
  private val documents = Set("keepers","seams")
  private def proposals(value: Obj): Obj =
    val notes = value.obj("knowledge_proposals")
    check(notes.keys.toSet.subsetOf(documents) && notes.values.forall(_.asString.exists(nonblank)))
    notes

  def dispatch(s: Preparation): Dispatch =
    val progress = s.delivery
    val p = s.plan
    val n = progress.turns.size + 1
    val purpose = Purpose.values.find(_.label == progress.operation).getOrElse(throw InvalidEvidence("purpose"))
    val history = progress.turns.flatMap(t => t.result.map(r => (t,r)))
    val open = history.flatMap { (t,r) =>
      if r.report != "findings" then Nil else r.decision.get.records("findings").filter(_.field("blocking") == Bool(true)).map { f =>
        val id = t.message + ":" + f.text("id")
        val response = history.reverseIterator.find { (_,report) =>
          report.decision.flatMap(_.field("findings_addressed").asArray).exists(_.contains(Str(id)))
        }
        def pinned(key: String) = f.get(key).orElse(response.flatMap(_._2.decision.flatMap(_.field(key).asObject.flatMap(_.get(id))))).getOrElse(Arr())
        val reopened = history.reverseIterator.collectFirst {
          case (turn,report) if turn.purpose.review && turn.dispatch.exists(_.anchor == s.anchor) &&
              report.report == "findings" && report.decision.exists(_.field("missing_evidence").asArray.exists(_.contains(Str(id)))) =>
            turn.number
        }
        f.updated("reopened" -> reopened.map(Num(_)).getOrElse(Null),"id" -> Str(id),"origin" -> Str(t.message),"original_candidate" -> Str(t.dispatch.get.anchor.commit),
          "addressed_by" -> response.map(x => Str(x._1.message)).getOrElse(Null),
          "observations" -> pinned("observations"),"operations" -> pinned("operations"),
          "pinned_lines" -> Bool(f.contains("observations")),"pinned_operations" -> Bool(f.contains("operations")))
      }
    }.sortBy(_.text("id")).zipWithIndex.map((f,i) => f.add("ref",Str(s"T$n.${i+1}")))
    val notes = history.flatMap { (t,r) =>
      if Set("clarify","correct_review","incomplete")(r.report) then Nil else r.decision.toList.flatMap(_.obj("knowledge_proposals").fields.toList)
        .map((key,text) => (text,key,t.message))
    }
    val proposals = notes.map(_._1).distinct.zipWithIndex.map { (text,i) =>
      val from = notes.filter(_._1 == text)
      s"K${i+1}" -> Obj("text" -> text,"documents" -> array(from.map(_._2).distinct),"turns" -> array(from.map(_._3)))
    }
    val focused = history.flatMap { (t,r) =>
      r.focused.toList.flatMap(_.zipWithIndex.map { (c,i) =>
        val applicable = t.dispatch.exists(_.anchor == s.anchor) && t.revision.isEmpty && t.delta.contains(Nil) &&
          t.released && r.outcome == "succeeded"
        c.fact.updated("assistant" -> Str(c.assistant),"tool" -> Str(c.call),"turn" -> Str(t.message),"number" -> Num(t.number),
          "receipt_sha256" -> Str(r.messagesHash),"index" -> Num(i),"fact_sha256" -> Str(identityHash(c.fact)),
          "applicable" -> Bool(applicable),"ref" -> Str(s"W${t.number}.${i+1}"))
      })
    }
    val witnesses = focused.filter(f => f.field("applicable") == Bool(true) && f.field("success") == Bool(true))
    val policy = p.delivery.get
    val questions = open.map { f =>
      val basis = if f.field("runtime") == Bool(true) then
        val available = witnesses.filter(w => f.field("reopened") == Null ||
          w.number("number").intValue > f.number("reopened").intValue)
        val commands = if policy.focused.isEmpty then Nil else "current" :: available.map(_.text("ref"))
        val lane = if purpose == Purpose.Readiness then List("scheduled") else
          Option.when(f.field("reopened") == Null)("lane").toList
        Obj("sources" -> array(commands ++ lane),
          "observations" -> f.field("observations"),"operations" -> f.field("operations"))
      else Arr(Str("candidate"))
      f.text("ref") -> basis
    } ++ proposals.map((k,_) => k -> array(List("applied","covered","rejected","deferred")))
    val previous = history.lastOption.map(_._2)
    val manifest = Obj("authority_sha256" -> Str(p.hash),"turn" -> Num(n),"role" -> Str(purpose.role),
      "purpose" -> Str(purpose.label),"scope" -> Str("whole selected update including every reference, frozen obligation and applicable evidence"),
      "review_purpose" -> (if purpose.review then Str(purpose.label) else Null),
      "current_commit" -> Str(s.anchor.commit),"current_tree" -> Str(s.anchor.tree),"current_checkpoint" -> Str(s.anchor.commit),
      "model" -> p.runtime.get.binding,"permissions" -> policy.permissions(purpose),
      "checkout" -> Str(p.checkout),"focused_commands" -> Arr(focused*),"approved_commands" -> array(policy.focused),"series" -> Bool(p.history.ids.nonEmpty),
      "previous_owners" -> progress.owners,"previous_owners_sha256" -> Str(identityHash(progress.owners)),
      "series_issue" -> progress.shapes.lastOption.flatMap(_.issue).map(Str(_)).getOrElse(Null),
      "open_findings" -> Arr(open*),"resolution_bases" -> Obj(questions*),"proposal_index" -> Obj(proposals*),
      "remaining_obligations" -> array(previous.toList.flatMap(_.obligations)),
      "clarification" -> previous.filter(_.report == "clarify").flatMap(_.decision).getOrElse(Null),
      "history_sha256" -> Str(identityHash(progress.fields)),
      "history_records" -> Arr(history.map { (t,r) => Obj("id" -> Str(t.message),"purpose" -> Str(t.purpose.label),
        "status" -> Str(r.report),"result" -> r.decision.getOrElse(Null),"observations" -> array(r.observations.getOrElse(Nil))) }*),
      "final_candidate" -> progress.candidate.filter(_.tip == s.anchor).map(_.fields).getOrElse(Null),
      "latest_validation" -> progress.validations.lastOption.flatMap(_.receipt).getOrElse(Null))
    Dispatch(n,purpose,s.anchor,manifest)

  private def controls(ops: Json,lines: Json): Unit =
    val observations = strings(lines)
    check(observations.forall(x => !x.exists(c => c == '\n' || c == '\r')))
    val expected = (1 to observations.size).toSet
    val covered = Obj("ops" -> ops).records("ops").flatMap { item =>
      if item.contains("lane") then
        check(item.keys.toSet.subsetOf(Set("lane","controls")))
        string(item.required("lane"))
      else
        check(item.keys.toSet.subsetOf(Set("command","workdir","controls")))
        string(item.required("command"))
        item.get("workdir").foreach(string)
      item.get("controls").fold(expected) { values =>
        val ids = values.asArray.getOrElse(throw InvalidEvidence("controls")).map(v =>
          ProcessId.decode(v).getOrElse(throw InvalidEvidence("control")).value)
        check(ids.nonEmpty && ids.distinct == ids && (observations.isEmpty || ids.toSet.subsetOf(expected)))
        ids.toSet
      }
    }
    if ops != Arr() then check(expected.subsetOf(covered.toSet))

  private val implKeys = Set("schema_version","status","summary","remaining_obligations","blockers","findings_addressed","knowledge_proposals")
  private val ready = "ready_for_acceptance"
  private val schema = Str("forksync-implement-result/1")

  def decode(x: Dispatch, raw: Obj, proof: Obj, base: TurnResult): TurnResult =
    val m = x.manifest
    val open = m.records("open_findings")
    val ids = open.map(_.text("id")).toSet
    val aliases = open.map(f => f.text("ref") -> f.text("id")).toMap
    def resolve(name: String) = aliases.getOrElse(name,if ids(name) then name else throw InvalidEvidence("stale finding"))
    def expand(v: Json) =
      val list = strings(v).map(resolve)
      check(list.distinct == list)
      list
    def answer(status: String,value: Obj,reasons: List[String] = Nil) =
      val attribution = proof.add("result_sha256",Str(identityHash(value)))
      base.copy(report = status,obligations = reasons,decision = Some(value),proof = Some(
        if raw.contains("previous_owners") then attribution.add("ignored_input_echo",Str("previous_owners")) else attribution))

    def engineering(v: Obj): TurnResult =
      val status = v.text("status")
      val allowed = implKeys ++ Option.when(status == ready && m.field("series") == Bool(true))("owners") ++
        (if open.nonEmpty then Set("observations","operations") else Set.empty)
      check(v.keys.toSet.subsetOf(allowed) && v.field("schema_version") == schema)
      string(v.required("summary"))
      proposals(v)
      v.get("owners").foreach(_ => check(v.obj("owners").keys.forall(nonblank)))
      val remaining = strings(v.field("remaining_obligations"))
      val blockers = strings(v.field("blockers"))
      val addressed = expand(v.field("findings_addressed"))
      check(status match
        case "continue" => remaining.nonEmpty && blockers.isEmpty
        case "hold" => blockers.nonEmpty
        case "ready_for_acceptance" => remaining.isEmpty && blockers.isEmpty && addressed.toSet == ids
        case _ => false)
      val normalized = List("observations","operations").foldLeft(v.add("findings_addressed",array(addressed))) { (obj,key) =>
        if !v.contains(key) then obj else
          val entries = v.obj(key).fields.toList.map((k,value) => resolve(k) -> value)
          check(entries.map(_._1).distinct.size == entries.size && entries.forall { (id,values) =>
            val f = open.find(_.text("id") == id).get
            addressed.contains(id) && f.field("runtime") == Bool(true) && values.asArray.exists(_.nonEmpty) &&
              f.field(if key == "operations" then "pinned_operations" else "pinned_lines") == Bool(false)
          })
          obj.remove(key).add(key,Obj(entries*))
      }
      open.filter(f => addressed.contains(f.text("id")) && f.field("runtime") == Bool(true)).foreach { f =>
        def entries(k: String) = normalized.field(k).asObject.flatMap(_.get(f.text("id"))).getOrElse(f.field(k))
        controls(entries("operations"),entries("observations"))
      }
      answer(status,normalized,remaining ++ blockers)

    def verifyPass(v: Obj): Unit =
      string(v.required("validation_assessment"))
      check(expand(v.field("resolved_finding_ids")).toSet == ids)
      val known = m.obj("proposal_index").values.map(_.asObject.get.field("text")).toSet
      val fresh = proposals(v).fields.filterNot((_,text) => known(text)).map(_._1)
      val needed = m.obj("resolution_bases").keys.toSet ++ fresh
      val resolutions = if v.contains("resolutions") then v.obj("resolutions") else Obj.empty
      check(needed == resolutions.keys.toSet)
      check(open.forall(_.field("addressed_by") != Null))
      resolutions.fields.foreach { (key,item) =>
        val r = item.asObject.getOrElse(throw InvalidEvidence("resolution"))
        check(r.keys.toSet == Set("basis","explanation"))
        string(r.required("explanation"))
        val basis = r.required("basis")
        open.find(_.text("ref") == key) match
          case None => check(Set("applied","covered","rejected","deferred")(string(basis)))
          case Some(f) if f.field("runtime") != Bool(true) => check(basis == Str("candidate"))
          case Some(f) =>
            val lines = strings(f.required("observations"))
            val ops = f.records("operations")
            check(lines.nonEmpty && ops.nonEmpty && f.field("addressed_by") != Null)
            controls(f.required("operations"),f.required("observations"))
            val selected = basis.asString.fold(basis.asArray.getOrElse(throw InvalidEvidence("basis")).map(string).toList)(b => List.fill(lines.size)(b))
            check(selected.size == lines.size)
            val attempts = base.focused.toList.flatten.map(_.fact)
            lines.zip(selected).zipWithIndex.foreach { case ((line,source),i) =>
              val allowed = ops.filter(_.get("controls").forall(_.asArray.exists(_.contains(Num(i+1)))))
              def declared(c: Obj) = allowed.exists(o => o.contains("command") && Focused.matches(c,o,m.text("checkout")))
              def observed(c: Obj) = c.field("success") == Bool(true) && c.text("output").linesIterator.contains(line)
              check(attempts.filter(declared).forall(observed))
              if basis == Str("scheduled") then check(x.purpose == Purpose.Readiness && allowed.exists(_.contains("lane")))
              else if source.startsWith("lane:") then
                val lane = source.drop(5)
                check(x.purpose != Purpose.Readiness && f.field("reopened") == Null && allowed.exists(_.field("lane") == Str(lane)))
                val receipt = m.obj("latest_validation")
                check(receipt.field("commit") == Str(x.anchor.commit) && receipt.obj("verified_logs").get(lane)
                  .exists(_.asString.exists(_.linesIterator.contains(line))))
              else
                check(m.obj("resolution_bases").obj(key).field("sources").asArray.exists(_.contains(Str(source))))
                if source == "current" then check(attempts.exists(declared))
                else
                  val evidence = m.records("focused_commands")
                  val index = evidence.indexWhere(_.field("ref") == Str(source))
                  check(index >= 0)
                  val cited = evidence(index)
                  check(cited.field("applicable") == Bool(true) && declared(cited) && observed(cited))
                  check(evidence.filter(c => c.field("turn") == cited.field("turn") && declared(c)).forall(observed))
                  check(evidence.drop(index+1).filter(c => c.field("applicable") == Bool(true) && declared(c)).forall(observed))
            }
      }

    def acceptance(v: Obj): TurnResult =
      val keys = Set("review_ref","purpose","verdict","findings","missing_evidence","resolved_finding_ids","validation_assessment","knowledge_proposals")
      val verdict = v.text("verdict")
      check(v.keys.toSet - "resolutions" == keys && v.field("review_ref") == Str(x.ref) && v.field("purpose") == Str(x.purpose.label))
      check(v.field("validation_assessment") == Null || v.field("validation_assessment").asString.exists(nonblank))
      proposals(v)
      val missing = strings(v.field("missing_evidence"))
      val findings = v.records("findings")
      val local = findings.map(_.text("id"))
      check(local.distinct == local && local.forall(k => k.matches("[a-zA-Z0-9_-]+") && !aliases.contains(k)))
      findings.foreach { f =>
        val fields = Set("id","requirement","owner","evidence","required_outcome","decisive_verification")
        check(fields.forall(k => f.field(k).asString.exists(nonblank)) && f.field("blocking").asBoolean.isDefined &&
          f.keys.toSet.subsetOf(fields ++ Set("blocking","runtime","operations","observations")) && f.get("runtime").forall(_.asBoolean.isDefined))
        if f.contains("observations") || f.contains("operations") then
          check(f.field("runtime") == Bool(true))
          controls(f.get("operations").getOrElse(Arr()),f.get("observations").getOrElse(Arr()))
      }
      val resolved = expand(v.field("resolved_finding_ids"))
      val normalized = v.add("resolved_finding_ids",array(resolved))
      val blocking = findings.filter(_.field("blocking") == Bool(true))
      if verdict != "pass" then check(!v.contains("resolutions"))
      verdict match
        case "hold" =>
          check(missing.nonEmpty || v.field("validation_assessment") != Null)
          answer(verdict,normalized,missing)
        case "findings" =>
          val evidence = missing.map(k => if blocking.exists(_.text("id") == k) then k else resolve(k))
          check((blocking.nonEmpty || evidence.nonEmpty) && evidence.distinct == evidence && evidence.forall { id =>
            !resolved.contains(id) && (blocking ++ open).exists(f => f.text("id") == id && f.field("runtime") == Bool(true))
          })
          answer(verdict,normalized.add("missing_evidence",array(evidence)),blocking.map(_.text("required_outcome")) ++ evidence)
        case "pass" =>
          check(blocking.isEmpty && missing.isEmpty)
          try
            verifyPass(v)
            answer(verdict,normalized)
          catch case _: InvalidEvidence =>
            answer("correct_review",normalized,List("Supply a specific assessment and resolve every dispatched question using its exact allowed evidence and log lines."))
        case _ => throw InvalidEvidence("verdict")

    try
      if x.purpose.review then acceptance(raw)
      else if x.purpose == Purpose.Clarify then
        val request = m.obj("clarification")
        val prior = request.obj("original")
        val keys = strings(request.required("fields"))
        if raw.field("status") == Str("hold") then
          val reasons = strings(raw.required("blockers"))
          check(reasons.nonEmpty && raw.keys.toSet == Set("status","blockers"))
          answer("hold",raw,reasons)
        else
          check(raw.field("status") == Str(ready) && raw.fields.forall((k,v) => keys.contains(k) || prior.get(k).contains(v)))
          val updated = keys.foldLeft(prior) { (o,k) =>
            val value = raw.required(k)
            if k != "knowledge_proposals" then o.remove(k).add(k,value)
            else
              val notes = prior.field(k).asObject.getOrElse(Obj.empty)
              val patch = raw.obj(k)
              check(notes.keys.isEmpty || patch.keys.toSet.subsetOf(notes.keys.toSet))
              check(notes.fields.forall { (name,text) =>
                if text.asString.exists(nonblank) then patch.get(name).forall(_ == text)
                else patch.contains(name)
              })
              o.remove(k).add(k,notes.merge(patch))
          }
          engineering(updated)
      else
        check(raw.get("previous_owners").forall(v => raw.field("owners").asObject.isDefined && m.field("series") == Bool(true) &&
          raw.field("status") == Str(ready) && v == m.field("previous_owners") && m.field("previous_owners_sha256") == Str(identityHash(m.obj("previous_owners")))))
        val value = raw.remove("previous_owners")
        try engineering(value)
        catch case _: InvalidEvidence =>
          check(value.field("status") == Str(ready) && value.field("summary").asString.exists(nonblank) &&
            value.keys.toSet.subsetOf(implKeys + "owners") && value.get("schema_version").forall(_ == schema) &&
            value.get("owners").forall(_.asObject.isDefined) && value.field("knowledge_proposals").asObject.forall(_.keys.toSet.subsetOf(documents)))
          val empty = List("remaining_obligations","blockers")
          check(empty.forall(k => Set[Json](Null,Arr(),Str(""),Obj.empty)(value.field(k))))
          val claims = value.field("findings_addressed")
          val addressed = if Set[Json](Null,Str(""),Obj.empty)(claims) then Nil else strings(claims)
          val normalized = addressed.map(k => aliases.getOrElse(k,k))
          val unknown = normalized.filterNot(ids)
          check(normalized.distinct == normalized && normalized.size == ids.size &&
            (unknown.isEmpty || unknown.size == 1 && unknown.head.matches("T[0-9]+[.][0-9]+|msg_[a-z0-9]+:.+")))
          val fields = empty.filter(k => value.field(k) != Arr()) ++ Option.when(!value.contains("schema_version"))("schema_version") ++
            Option.when(claims.asArray.isEmpty || unknown.nonEmpty)("findings_addressed") ++
            Option.when(value.field("knowledge_proposals").asObject.forall(_.values.exists(!_.asString.exists(nonblank))))("knowledge_proposals")
          check(fields.nonEmpty)
          val original = if unknown.nonEmpty then value else value.add("findings_addressed",array(normalized))
          answer("clarify",Obj("fields" -> array(fields),"original" -> original,"original_refs" -> Obj(aliases.toList.map((k,v) => k -> Str(v))*)),fields)
    catch case _: InvalidEvidence => base.copy(proof = Some(proof))
