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

  // A grant can remain useful for investigation even when its F0 recipe
  // no longer represents the shaped candidate. Replay uses the same rule.
  private def qualifying(p: DraftPlan,recipe: Option[String]): List[String] =
    val policy = p.deliveryPolicy
    policy.focused.filter(cmd => policy.evidence.isEmpty || !Focused.recipe(cmd) ||
      recipe.contains(p.input("script/n.py").sha256))

  def dispatch(s: Preparation, read: (Validation,Map[String,Set[String]]) => Map[String,Set[String]]): Dispatch =
    val progress = s.delivery
    val p = s.plan
    val n = progress.turns.size + 1
    val purpose = progress.purpose.getOrElse(throw InvalidEvidence("purpose"))
    val history = progress.turns.flatMap(t => t.result.map(r => (t,r)))
    val open = history.flatMap { (t,r) =>
      if r.report != "findings" then Nil else r.decision.toList.flatMap(_.records("findings")).filter(_.field("blocking") == Bool(true)).map { f =>
        val id = t.message + ":" + f.text("id")
        val responses = history.filter { (_,report) =>
          report.decision.flatMap(_.field("findings_addressed").asArray).exists(_.contains(Str(id)))
        }
        def pinned(key: String) = f.get(key).filterNot(_ == Arr()).orElse(responses.iterator.flatMap(_._2.decision)
          .flatMap(_.field(key).asObject.flatMap(_.get(id))).nextOption()).getOrElse(Arr())
        val lines = pinned("observations")
        val operations = pinned("operations")
        val reopened = history.reverseIterator.collectFirst {
          case (turn,report) if turn.purpose.review && turn.dispatch.exists(_.anchor == s.anchor) &&
              report.report == "findings" && report.decision.exists(_.field("missing_evidence").asArray.exists(_.contains(Str(id)))) =>
            turn.number
        }
        f.updated("reopened" -> reopened.map(Num(_)).getOrElse(Null),"id" -> Str(id),"origin" -> Str(t.message),"original_candidate" -> t.dispatch.map(x => Str(x.anchor.commit)).getOrElse(Null),
          "addressed_by" -> responses.lastOption.filter(_._1.number > reopened.getOrElse(0)).map(x => Str(x._1.message)).getOrElse(Null),
          "observations" -> lines,"operations" -> operations,
          "pinned_lines" -> Bool(lines != Arr()),"pinned_operations" -> Bool(operations != Arr()))
      }
    }.sortBy(_.text("id")).zipWithIndex.map((f,i) => f.add("ref",Str(s"T$n.${i+1}")))
    val notes = history.flatMap { (t,r) =>
      // Keep turn order. Within a turn the journal sorts the two document keys.
      if Set("clarify","correct_review","incomplete")(r.report) then Nil
      else r.decision.toList.flatMap(_.obj("knowledge_proposals").fields.toList.sortBy(_._1))
        .map((key,text) => (text,key,t.message))
    }
    val proposals = notes.map(_._1).distinct.zipWithIndex.map { (text,i) =>
      val from = notes.filter(_._1 == text)
      s"K${i+1}" -> Obj("text" -> text,"documents" -> array(from.map(_._2).distinct),"turns" -> array(from.map(_._3)))
    }
    val policy = p.deliveryPolicy
    val current = policy.evidence.isDefined
    val candidate = progress.candidate.filter(_.tip == s.anchor)
    val eligible = qualifying(p,candidate.map(_.recipe.sha256))
    val focused = history.flatMap { (t,r) =>
      r.focused.toList.flatMap(_.zipWithIndex.map { (c,i) =>
        val shaped = candidate.exists(c => t.dispatch.exists(_.manifest.field("final_candidate") == c.fields))
        val applicable = (!current || shaped && eligible.contains(c.command)) &&
          t.dispatch.exists(_.anchor == s.anchor) && t.revision.isEmpty && t.delta.contains(Nil) &&
          !r.tools.exists(Set("edit","write","patch","apply_patch")) &&
          t.released && r.outcome == "succeeded"
        c.fact.updated("assistant" -> Str(c.assistant),"tool" -> Str(c.call),"turn" -> Str(t.message),"number" -> Num(t.number),
          "receipt_sha256" -> Str(r.messagesHash),"index" -> Num(i),"fact_sha256" -> Str(identityHash(c.fact)),
          "review" -> Bool(t.purpose.review),"addressed" -> r.decision.map(_.field("findings_addressed")).getOrElse(Null),
          "applicable" -> Bool(applicable),"ref" -> Str(s"W${t.number}.${i+1}"))
      })
    }
    val validation = progress.validations.lastOption.filter(v => (v.green || progress.comparable.contains(v)) && candidate.contains(v.candidate))
    val needed = open.filter(_.field("runtime") == Bool(true)).flatMap(ReviewEvidence.controls(_,p.checkout))
      .flatMap(c => c.lanes.map(_ -> c.line)).groupMap(_._1)(_._2).view.mapValues(_.toSet).toMap
    val logs = validation.fold(Map.empty[String,Set[String]])(v => read(v,needed))
    val changed = documents.filter { name =>
      val path = s"docs/fork/$name.md"
      candidate.flatMap(_.knowledge.get(path)).exists(_ != p.input(path).sha256)
    }
    val dispositions = array(Option.when(changed.nonEmpty)("applied").toList ++ List("covered","rejected","deferred"))
    val questions = open.map { f =>
      val basis = if f.field("runtime") == Bool(true) then
        ReviewEvidence.offer(f,focused,eligible,purpose,p.checkout,validation.map(_.after),logs)
      else Arr(Str("candidate"))
      f.text("ref") -> basis
    } ++ proposals.map((k,_) => k -> dispositions)
    val previous = history.lastOption.map(_._2)
    val base = Obj("authority_sha256" -> Str(p.hash),"turn" -> Num(n),"role" -> Str(purpose.role),
      "purpose" -> Str(purpose.label),"scope" -> Str("whole selected update including every reference, frozen obligation and applicable evidence"),
      "review_purpose" -> (if purpose.review then Str(purpose.label) else Null),
      "current_commit" -> Str(s.anchor.commit),"current_tree" -> Str(s.anchor.tree),"current_checkpoint" -> Str(s.anchor.commit),
      "model" -> p.engineering.binding,"permissions" -> policy.permissions(purpose),
      "checkout" -> Str(p.checkout),"focused_commands" -> Arr(focused*),"approved_commands" -> array(policy.focused),"series" -> Bool(p.history.ids.nonEmpty),
      "previous_owners" -> progress.owners,"previous_owners_sha256" -> Str(identityHash(progress.owners)),
      "series_issue" -> progress.shapes.lastOption.flatMap(_.issue).map(Str(_)).getOrElse(Null),
      "knowledge_bases" -> dispositions,"changed_knowledge" -> array(changed.toList.sorted),
      "open_findings" -> Arr(open*),"resolution_bases" -> Obj(questions*),"proposal_index" -> Obj(proposals*),
      "remaining_obligations" -> array(previous.toList.flatMap(_.obligations)),
      "clarification" -> previous.filter(_.report == "clarify").flatMap(_.decision).getOrElse(Null),
      "history_sha256" -> Str(identityHash(progress.fields)),
      "history_records" -> Arr(history.map { (t,r) =>
        val entry = Obj("id" -> Str(t.message),"purpose" -> Str(t.purpose.label),
        "status" -> Str(r.report),"result" -> r.decision.getOrElse(Null),
        "discoveries" -> r.proof.flatMap(_.get("discoveries")).getOrElse(Arr()),"observations" -> array(r.observations.getOrElse(Nil)))
        if current then entry.add("obligations",array(r.obligations)) else entry
      }*),
      "final_candidate" -> progress.candidate.filter(_.tip == s.anchor).map(_.fields).getOrElse(Null),
      "latest_validation" -> progress.validations.lastOption.flatMap(_.receipt).getOrElse(Null))
    val manifest = if !current then base else
      val failures = progress.validations.filterNot(_.green).flatMap(_.receipt)
        .map(_.select("receipt_id","commit","recipe_sha256","exit_code","failure_excerpts"))
      base.add("prior_failures",Arr(failures*))
    val evidence = if progress.applicable.isEmpty then manifest else
      manifest.updated("upstream_comparisons" -> progress.comparisonEvidence,
        "review_authorization" -> progress.permission.map(Str(_)).getOrElse(Null),
        "allow_inherited_preexisting" -> Bool(progress.permission.nonEmpty && purpose == Purpose.Final))
    val invocation = policy.procedure.fold(evidence) { procedure =>
      val results = progress.runs.filterNot(_.kind == ProcedureKind.Prepare).map(_.summary)
      val facts = evidence.updated("procedure" -> procedure.fields,"procedure_results" -> Arr(results*))
      if p.engineering.reports != ReportContract.Handoff then facts
      else
        // Share only public identities needed by these procedures. A setup
        // record contains private execution facts and is never a test result.
        val tools = Procedure.requiredTools.toList.sorted.map { key =>
          val tool = policy.publicTool(key).getOrElse(throw InvalidEvidence("unbound procedure tool"))
          key -> tool.fields
        }
        facts.add("procedure_tools",Obj(tools*))
    }
    // Regenerate from the same immutable prefix during replay. Earlier
    // approvals keep their original manifest, prompt, and input file bytes.
    val frozen = if p.engineering.reports.completionBudget then
      invocation.add("completion_budget",s.completionBudget(purpose).fields)
    else invocation
    Dispatch(n,purpose,s.anchor,frozen)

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
          positive(v).getOrElse(throw InvalidEvidence("control")))
        check(ids.nonEmpty && ids.distinct == ids && ids.toSet.subsetOf(expected))
        ids.toSet
      }
    }
    if ops != Arr() then check(expected.subsetOf(covered.toSet))

  private val required = List("schema_version","status","summary","remaining_obligations","blockers","findings_addressed","knowledge_proposals")
  private val implKeys = required.toSet
  private val ready = "ready_for_acceptance"
  private val schema = Str("forksync-implement-result/1")

  // Suggestions on a useful slice travel in history. Only Delivery.owners,
  // at readiness, can supply a Shape. Series verifies the actual hunk layout.
  private def assignments(value: Json,slots: Int,current: Boolean,single: Boolean): Boolean =
    def validSlot(v: Json,level: Int): Boolean =
      positive(v).exists(_ <= slots) || (level > 0 && v.asArray.exists(xs => xs.nonEmpty && xs.forall(validSlot(_,level-1))))
    value.asObject.exists(_.fields.forall { (path,owner) =>
      val syntax = nonblank(path) && !path.startsWith("/") && !path.split("/",-1).exists(Set("..",".",""))
      val safe = syntax && !path.toLowerCase(java.util.Locale.ROOT).split("/").exists(Set(".git","node_modules")) &&
        !ImplementAuthority.protectedPaths.exists(_.equalsIgnoreCase(path))
      val valid = owner == Str("reference") || validSlot(owner,2)
      if current then safe && valid
      else if single then nonblank(path) && !path.startsWith("/") && !path.split("/").exists(Set("..",".")) && valid
      else nonblank(path)
    })

  final case class Implementation(status: String,remaining: List[String],blockers: List[String],decision: Obj)
  def implementation(value: Obj,slots: Int,reports: ReportContract,single: Boolean,findings: Boolean): Either[TurnIssue,Implementation] =
    import TurnIssue.*
    val current = reports.versioned
    val status = value.field("status").asString.getOrElse("")
    def field(ok: Boolean,key: String) = Either.cond(ok,(),InvalidField(key))
    def list(key: String) =
      val items = value.field(key).asArray.map(_.toList.flatMap(_.asString.filter(nonblank)))
      items.filter(xs => value.field(key) == array(xs) && (single && !current || xs.distinct == xs)).toRight(InvalidField(key))
    val allowed = implKeys + "owners" ++ (if findings then Set("observations","operations") else Set.empty)
    val supplement = reports.progressEvidence && status == "continue"
    for
      _ <- required.find(k => !value.contains(k)).map(MissingField(_)).toLeft(())
      _ <- Either.cond(value.keys.forall(k => allowed(k) || supplement && k == "progress_evidence"),(),UnexpectedField)
      _ <- field(value.get("progress_evidence").forall(_.asArray.exists(_.forall(_.asString.exists(nonblank)))),"progress_evidence")
      _ <- field(value.field("schema_version") == schema,"schema_version")
      _ <- field(value.field("summary").asString.exists(nonblank),"summary")
      _ <- field(value.field("knowledge_proposals").asObject.exists(o =>
        o.keys.forall(documents) && o.values.forall(_.asString.exists(nonblank))),"knowledge_proposals")
      remaining <- list("remaining_obligations")
      blockers <- list("blockers")
      _ <- field(Set("continue","hold",ready)(status),"status")
      _ <- field(blockers.nonEmpty == (status == "hold"),"blockers")
      _ <- field(status == "hold" || remaining.nonEmpty == (status == "continue"),"remaining_obligations")
      _ <- field(value.get("owners").forall(v => slots > 0 && (status == ready || current && status == "continue") &&
        assignments(v,slots,current,single)),"owners")
      _ <- field(!single || value.field("findings_addressed") == Arr(),"findings_addressed")
    // Explanations stay in the native fragment. Only Progress can verify a new observation or edit.
    yield Implementation(status,remaining,blockers,value.remove("progress_evidence"))

  def decode(p: DraftPlan, x: Dispatch, raw: Obj, proof: Obj, base: TurnResult, origin: String): TurnResult =
    val m = x.manifest
    val open = m.records("open_findings")
    val ids = open.map(_.text("id")).toSet
    val aliases = open.map(f => f.text("ref") -> f.text("id")).toMap
    def resolve(name: String) = aliases.getOrElse(name,if ids(name) then name else throw InvalidEvidence("stale finding"))
    def expand(v: Json) =
      val list = strings(v).map(resolve)
      check(list.distinct == list)
      list
    def answer(status: String,value: Obj,reasons: List[String] = Nil, witnesses: Option[Obj] = None) =
      val attribution = witnesses.fold(proof)(w => proof.add("witnesses",w)).add("result_sha256",Str(identityHash(value)))
      base.copy(report = status,obligations = reasons,decision = Some(value),proof = Some(
        if raw.contains("previous_owners") then attribution.add("ignored_input_echo",Str("previous_owners")) else attribution))

    val reports = p.engineering.reports
    val slots = if m.field("series") == Bool(true) then p.history.ids.size else 0
    def incomplete(issue: TurnIssue) = base.copy(proof = Some(proof),issue = Option.when(reports.versioned)(issue))

    def engineering(v: Obj): Either[TurnIssue,TurnResult] =
      val request = v.get("operation")
      val approved = x.purpose == Purpose.Implement && p.deliveryPolicy.procedure.isDefined &&
        v.field("status") == Str("continue") && ProcedureKind.requested.exists(k => request.contains(Str(k.code)))
      if request.nonEmpty && !approved then Left(TurnIssue.UnexpectedField)
      else implementation(v.remove("operation"),slots,reports,single = false,findings = open.nonEmpty).flatMap { parsed =>
        try Right(normalize(parsed.copy(decision = request.fold(parsed.decision)(parsed.decision.add("operation",_)))))
        catch case _: InvalidEvidence => Left(TurnIssue.InvalidField("findings_addressed or runtime evidence"))
      }

    def normalize(parsed: Implementation): TurnResult =
      val Implementation(status,remaining,blockers,v) = parsed
      val addressed = expand(v.field("findings_addressed"))
      check(status != ready || addressed.toSet == ids)
      val normalized = List("observations","operations").foldLeft(v.add("findings_addressed",array(addressed))) { (obj,key) =>
        if !v.contains(key) then obj else
          val entries = v.obj(key).fields.toList.map((k,value) => resolve(k) -> value)
          check(entries.map(_._1).distinct.size == entries.size && entries.forall { (id,values) =>
            val f = open.find(_.text("id") == id).getOrElse(throw InvalidEvidence("stale finding"))
            addressed.contains(id) && f.field("runtime") == Bool(true) && values.asArray.exists(_.nonEmpty) &&
              f.field(if key == "operations" then "pinned_operations" else "pinned_lines") == Bool(false)
          })
          obj.remove(key).add(key,Obj(entries*))
      }
      open.filter(f => addressed.contains(f.text("id")) && f.field("runtime") == Bool(true)).foreach { f =>
        def entries(k: String) = normalized.field(k).asObject.flatMap(_.get(f.text("id"))).getOrElse(f.field(k))
        val ops = entries("operations")
        val lines = entries("observations")
        if m.contains("prior_failures") then check(ops != Arr() && lines != Arr())
        controls(ops,lines)
      }
      answer(status,normalized,remaining ++ blockers)

    def verifyPass(v: Obj): Either[String,Obj] =
      lazy val eligible = qualifying(p,m.field("final_candidate").asObject.map(_.obj("recipe").text("sha256")))
      val known = m.obj("proposal_index").values.flatMap(_.asObject.map(_.field("text"))).toSet
      val fresh = proposals(v).fields.filterNot((_,text) => known(text)).map(_._1)
      val needed = m.obj("resolution_bases").keys.toSet ++ fresh
      val resolutions = if v.contains("resolutions") then v.obj("resolutions") else Obj.empty
      val keys = resolutions.keys.toSet
      for
        _ <- Either.cond(v.field("validation_assessment").asString.exists(nonblank),(),"Supply a specific validation assessment")
        _ <- Either.cond(expand(v.field("resolved_finding_ids")).toSet == ids,(),"Resolve every original blocking finding")
        _ <- Either.cond(needed == keys,(),s"Missing resolutions ${(needed -- keys).toList.sorted}. Unexpected ${(keys -- needed).toList.sorted}")
        _ <- open.find(_.field("addressed_by") == Null).toLeft(()).left.map(f => f.text("ref") + " needs an IMPLEMENT response")
        proof <- resolutions.fields.toList.foldLeft[Either[String,Obj]](Right(Obj.empty)) { case (prior,(key,item)) =>
          for
            acc <- prior
            r <- item.asObject.filter(_.keys.toSet == Set("basis","explanation")).toRight(s"$key requires basis and explanation")
            _ <- Either.cond(r.field("explanation").asString.exists(nonblank),(),s"$key requires a nonempty explanation")
            basis = r.field("basis")
            witnesses <- open.find(_.text("ref") == key) match
              case None => Either.cond(m.field("knowledge_bases").asArray.exists(_.contains(basis)),Nil,
                s"$key needs a valid disposition. Applied requires a changed Keepers or Seams hash")
              case Some(f) if f.field("runtime") != Bool(true) =>
                Either.cond(basis == Str("candidate"),Nil,s"$key requires candidate evidence")
              case Some(f) => ReviewEvidence.verify(x,f,basis,base.focused.getOrElse(Nil),eligible)
          yield acc.add(key,Obj("basis" -> basis,"witnesses" -> Arr(witnesses*)))
        }
      yield proof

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
      if verdict != "pass" && verdict != "reproduced" then check(!v.contains("resolutions"))
      verdict match
        case "hold" =>
          check(missing.nonEmpty || v.field("validation_assessment") != Null)
          answer(verdict,normalized,missing)
        case "findings" =>
          val introduced = blocking.map(f => (origin + ":" + f.text("id")) -> f).toMap
          val evidence = missing.map(k => if introduced.contains(origin + ":" + k) then origin + ":" + k else resolve(k))
          check((blocking.nonEmpty || evidence.nonEmpty) && evidence.distinct == evidence && evidence.forall { id =>
            !resolved.contains(id) && introduced.get(id).orElse(open.find(_.text("id") == id)).exists(_.field("runtime") == Bool(true))
          })
          answer(verdict,normalized.add("missing_evidence",array(evidence)),blocking.map(_.text("required_outcome")) ++ evidence)
        case "pass" | "reproduced" =>
          check((verdict == "reproduced") == (x.purpose == Purpose.Compare))
          check(blocking.isEmpty && missing.isEmpty)
          verifyPass(v) match
            case Right(witnesses) => answer(verdict,normalized,witnesses = Some(witnesses))
            case Left(reason) => answer("correct_review",normalized,List(reason))
        case _ => throw InvalidEvidence("verdict")

    def clarification(value: Obj,issue: TurnIssue): TurnResult =
      try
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
      catch case _: InvalidEvidence => incomplete(issue)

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
          engineering(updated).fold(incomplete,identity)
      else
        check(raw.get("previous_owners").forall(v => raw.field("owners").asObject.isDefined && m.field("series") == Bool(true) &&
          raw.field("status") == Str(ready) && v == m.field("previous_owners") && m.field("previous_owners_sha256") == Str(identityHash(m.obj("previous_owners")))))
        val value = raw.remove("previous_owners")
        engineering(value) match
          case Right(result) => result
          case Left(issue) => clarification(value,issue)
    catch case _: InvalidEvidence => incomplete(TurnIssue.InvalidReport)
