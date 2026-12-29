package forksync

import java.nio.charset.StandardCharsets.UTF_8
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*

private[forksync] object ImplementResult:
  private val formal = """(?m)^[ \t]*(?:```|~~~|\{(?=[ \t]*(?:["'}]|[\w$-]+[ \t]*:|\r?$))|\[(?=[ \t]*(?:\{|\r?$)))|\{(?=[ \t\r\n]*")""".r
  private val fence = """(?m)^[ \t]*```(?:json)?[ \t]*\r?\n""".r
  private val close = """(?m)^[ \t]*```[ \t]*\r?$""".r
  private def whitespace(c: Char) = " \t\r\n".contains(c)
  private def check(ok: Boolean): Unit = if !ok then throw InvalidEvidence("IMPLEMENT result")

  // Scan across parts only to detect competing reports. The last substantive
  // text part alone must contain a complete decision.
  def extract(parts: List[String]): Option[(Obj,Obj)] =
    try
      val text = parts.lastOption.getOrElse(throw InvalidEvidence("missing decision"))
      val joined = parts.mkString("\n")
      val opening = formal.findFirstMatchIn(joined).map(_.start).getOrElse(throw InvalidEvidence("missing decision"))
      val offset = opening - (joined.length - text.length)
      check(offset >= 0 && text.getBytes(UTF_8).length <= 4194304)
      val region = text.drop(offset)
      val (form,start,end) = fence.findPrefixMatchOf(region) match
        case Some(header) =>
          val body = region.drop(header.end)
          val footer = close.findFirstMatchIn(body).getOrElse(throw InvalidEvidence("unterminated fence"))
          check(body.drop(footer.end).forall(whitespace))
          ("fenced", offset + header.end, offset + header.end + footer.start)
        case None =>
          val prefix = text.take(offset)
          val standalone = prefix.forall(whitespace)
          check(standalone || """\n[ \t]*\r?\n\z""".r.findFirstIn(prefix).isDefined)
          (if standalone then "standalone" else "paragraph", offset, text.length)
      val fragment = text.substring(start, end).dropWhile(whitespace).reverse.dropWhile(whitespace).reverse
      val raw = parse(fragment)
      val begin = text.take(text.indexOf(fragment,start)).getBytes(UTF_8).length
      val bytes = fragment.getBytes(UTF_8)
      val proof = Obj("grammar" -> Str("forksync-text/2"), "representation" -> Str(form),
        "start_byte" -> Num(begin), "end_byte" -> Num(begin + bytes.length), "fragment_sha256" -> Str(digest(bytes)),
        "result_sha256" -> Str(identityHash(raw)))
      Some((raw,proof))
    catch case _: InvalidEvidence => None

  def report(parts: List[String],slots: Int,reports: ReportContract = ReportContract.Continuation): Either[TurnIssue,(String,List[String],Obj)] =
    for
      (raw,proof) <- extract(parts).toRight(TurnIssue.AmbiguousReport)
      echo = raw.get("previous_owners")
      _ <- Either.cond(echo.forall(v => slots > 0 && v == Obj.empty && raw.field("owners").asObject.isDefined &&
        (!reports.versioned || raw.field("status") == Str("ready_for_acceptance"))),(),TurnIssue.InvalidField("previous_owners"))
      result <- Review.implementation(raw.remove("previous_owners"),slots,reports,single = true,findings = false)
      verified = proof.add("result_sha256",Str(identityHash(result.decision)))
      evidence = if echo.isEmpty then verified else verified.add("ignored_input_echo",Str("previous_owners"))
    yield (result.status,result.remaining ++ result.blockers,evidence)

  private def requireLineage(valid: Boolean): Unit =
    if !valid then reject("AUTH_ATTRIBUTION_AMBIGUOUS", "native history does not identify just the authorized turn")
  // Reopening ACCEPT under its next generation changes the server-owned
  // temp directory. Keep the notice in the export and compare it on every
  // subsequent read. It is not a user message or an assistant decision.
  def interval(p: DraftPlan,t: EngineeringTurn,rows: List[Obj]): List[Obj] =
    rows match
      case notice :: rest if notice.field("type") == Str("system") && t.purpose.review =>
        val tmp = s"${p.checkout}/.git/forksync-directed/${p.id}/turn-${t.number}/tmp/opencode"
        val meta = notice.obj("metadata")
        requireLineage(meta.field("notice") == Str("instructions") && meta.field("instructionSources") == Arr(Str("core/temp-dir")) &&
          meta.obj("instructionDelta").keys.toSet == Set("core/temp-dir") &&
          notice.field("text") == Str(s"Prefer $tmp over generic system temporary directories such as /tmp; it is pre-created and approved for external access."))
        rest
      case _ => rows

  def correlate(t: EngineeringTurn, rows: List[Obj]): Unit =
    requireLineage(rows.headOption.exists(m => m.field("type") == Str("user") && m.field("id") == Str(t.message) &&
      m.field("text") == Str(t.prompt) && m.field("metadata") == t.metadata &&
      List("files","agents","skills").forall(k => m.get(k).forall(v => v == Null || v == Arr()))))
    val ids = rows.map(_.text("id"))
    requireLineage(ids.forall(_.nonEmpty) && ids.distinct == ids && rows.forall(_.get("sessionID").forall(_ == Str(t.session))) &&
      !rows.tail.exists(_.field("type") == Str("user")))

  private final case class Transcript(raw: TurnResult, decision: Option[List[String]], assistants: List[Obj], checks: List[Focused])
  private def transcript(p: DraftPlan,t: EngineeringTurn,exportRows: List[Obj],hash: String): Transcript =
    val rows = interval(p,t,exportRows)
    correlate(t,rows)
    requireLineage(rows.size >= 2)
    val idle = rows.last
    val outcome = idle.text("outcome")
    val messages = rows.tail.init
    // A timed-out foreground shell can notify OpenCode and wake the same
    // session after idle. The full interval can prove release, never a
    // decision. Still verify the caller, model, tools and every message ID.
    val continued = messages.exists(_.field("type") == Str("idle"))
    requireLineage(idle.text("type") == "idle" && Set("succeeded","failed","interrupted")(outcome) &&
      messages.forall(m => Set("assistant","synthetic","compaction")(m.text("type")) ||
        m.text("type") == "idle" && m.field("outcome") == Str("succeeded") && m.field("error") == Null))
    val assistants = messages.filter(_.text("type") == "assistant")
    requireLineage(assistants.nonEmpty || outcome != "succeeded")
    val attempts = List.newBuilder[Focused]
    var pending = false
    val tools = assistants.flatMap { m =>
      requireLineage(m.field("agent") == Str("build") && m.field("model") == p.engineering.binding &&
        m.obj("time").number("completed").signum > 0 && m.text("finish").nonEmpty)
      m.records("content").flatMap { part =>
        part.text("type") match
          case "tool" =>
            requireLineage(t.purpose != Purpose.Clarify)
            val state = part.obj("state")
            requireLineage(Set("completed","error","cancelled")(state.text("status")))
            val name = part.text("name")
            if name == "shell" && p.delivery.exists(_.focused.nonEmpty) then
              val attempt = Focused.read(p,m.text("id"),part)
              attempts += attempt
              val cancelled = p.engineering.reports == ReportContract.Completion && outcome == "interrupted" &&
                t.cancellations.get("session").contains(t.session) && Focused.interruptedForeground(p,state,attempt)
              pending ||= Focused.backgrounded(state) && !cancelled
            else if name == "git_source" && state.text("status") == "completed" then
              requireLineage(p.delivery.exists(_.sourceReader.isDefined) &&
                p.sourceRevisions.contains(state.obj("input").text("revision")))
            else
              requireLineage(Set("read","glob","grep","edit","write","patch","apply_patch")(name) || state.text("status") != "completed")
              requireLineage(!t.purpose.review || state.text("status") != "completed" || Set("read","glob","grep")(name))
            Option.when(state.text("status") == "completed")(name).toList
          case "reasoning" | "text" => Nil
          case _ => throw InvalidEvidence("assistant part")
      }
    }
    val decision = for
      last <- messages.reverse.dropWhile(m => m.field("type") == Str("compaction") && m.field("status") == Str("completed")).headOption if !continued && !pending && outcome == "succeeded" && idle.field("error") == Null &&
        last.text("type") == "assistant" && last.field("finish") == Str("stop") && last.field("error") == Null
      parts = last.records("content")
      texts = parts.zipWithIndex.collect { case (part,i) if part.text("type") == "text" && part.text("text").strip().nonEmpty => part.text("text") -> i }
      (_,position) <- texts.lastOption if position > parts.lastIndexWhere(_.field("type") == Str("tool"))
    yield texts.map(_._1)
    // Only the correlated terminal event can classify a provider error.
    // Assistant text, earlier errors and HTTP bodies are never diagnostics.
    val auth = outcome == "failed" && idle.field("error").asObject.exists(_.field("type") == Str("provider.auth"))
    val raw = TurnResult(outcome,idle.text("id"),hash,"incomplete",Nil,tools,None,
      issue = if continued then Some(TurnIssue.ContinuedAfterIdle) else if pending then Some(TurnIssue.PendingShell)
        else Option.when(p.engineering.reports.versioned && auth)(TurnIssue.ProviderAuth))
    Transcript(raw,decision,assistants,attempts.result())

  // Verify the exact answer bytes and native tool history. Archive reads
  // never reinterpret a pre-index citation under a newer evidence policy.
  def historical(p: DraftPlan,t: EngineeringTurn,rows: List[Obj],hash: String): Boolean =
    val Transcript(raw,parts,_,checks) = transcript(p,t,rows,hash)
    val verified = for
      x <- t.dispatch
      saved <- t.result if saved.messagesHash == hash && saved.idle == raw.idle && saved.outcome == raw.outcome &&
        saved.tools == raw.tools && saved.focused.getOrElse(Nil) == checks
      (value,fragment) <- parts.flatMap(extract)
      proof <- saved.proof if proof.field("fragment_sha256") == fragment.field("fragment_sha256")
      decision <- saved.decision if proof.field("result_sha256") == Str(identityHash(decision))
    yield saved.report != "pass" || x.purpose.review && value.field("verdict") == Str("pass") &&
      value.field("review_ref") == Str(x.ref) && value.field("purpose") == Str(x.purpose.label) &&
      value.remove("resolved_finding_ids") == decision.remove("resolved_finding_ids")
    verified.contains(true)

  def terminal(p: DraftPlan,t: EngineeringTurn,exportRows: List[Obj],hash: String): TurnResult =
    val Transcript(raw,decision,assistants,checks) = transcript(p,t,exportRows,hash)
    def rejected(base: TurnResult,issue: TurnIssue) =
      base.copy(issue = base.issue.orElse(Option.when(p.engineering.reports.versioned && base.outcome == "succeeded")(issue)))
    t.dispatch match
      case None =>
        decision.toRight(TurnIssue.MissingReport).flatMap(report(_,p.history.ids.size,p.engineering.reports)) match
          case Left(issue) => rejected(raw,issue)
          case Right((status,remaining,proof)) => raw.copy(report = status,obligations = remaining,proof = Some(proof))
      case Some(dispatch) =>
        val facts = Progress.observations(p.checkout,assistants,checks,canonicalPaths = p.deliveryPolicy.evidence.isDefined)
        val base = raw.copy(observations = Some(facts.map(_.text("sha256"))),focused = Option.when(checks.nonEmpty)(checks))
        decision.flatMap(extract).fold(rejected(base,if decision.isEmpty then TurnIssue.MissingReport else TurnIssue.AmbiguousReport)) { (value,proof) =>
          val evidence = if facts.isEmpty then proof else proof.add("discoveries",Arr(facts*))
          Review.decode(p,dispatch,value,evidence,base,t.message)
        }
