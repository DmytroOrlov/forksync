package forksync

import zio.json.ast.Json.*
import JournalJson.*

/** Evidence stays in the native export. Only stable observations, scoped
  * to the inspected tree, can pay for another read-only engineering turn.
  */
private object Progress:
  private val volatile = """(?i)\b(?:\d{4}-\d\d-\d\d[T ]?)?\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)?|\b\d{4}-\d\d-\d\d\b|\b\d+(?:\.\d+)?\s*(?:ms|seconds?|s)\b|["']?(?:seconds|timestamp|elapsed|request[_ -]?id)["']?\s*[:= ]\s*["']?[\w.:+-]+["']?|\b[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}\b""".r
  private def fact(source: Obj,output: String): Option[Obj] =
    val stable = volatile.replaceAllIn(output,"").strip()
    Option.when(stable.nonEmpty) {
      val id = identityHash(source.add("output",Str(stable)))
      source.updated("sha256" -> Str(id),"excerpt" -> Str(output.take(512)))
    }

  // Indexed approvals before the evidence policy hashed the spelling
  // returned by the tool. A replay must reproduce those discovery IDs.
  def observations(checkout: String,assistants: List[Obj],checks: List[Focused],canonicalPaths: Boolean = true): List[Obj] =
    val reads = for
      message <- assistants
      part <- message.records("content")
      if part.field("type") == Str("tool") && part.field("name").asString.exists(Set("read","glob","grep","git_source"))
      state = part.obj("state") if state.field("status") == Str("completed")
      input <- state.field("input").asObject.toList
      path <- input.field("path").asString.orElse(input.field("filePath").asString).toList
      raw = path.stripPrefix(checkout + "/")
      relative = if canonicalPaths then raw.split("/",-1).filterNot(s => s.isEmpty || s == ".").mkString("/")
        else raw.stripPrefix("./")
      pathKey = if canonicalPaths then raw.toLowerCase(java.util.Locale.ROOT) else relative
      if relative.nonEmpty && !pathKey.startsWith("/") && !pathKey.split("/").exists(Set(".git","node_modules",".."))
      content <- state.field("content").asArray.toList
      text = content.flatMap(_.asObject.flatMap(_.field("text").asString)).mkString("\n")
      if !text.contains(Invocation.locator)
      item <- fact(Obj("tool" -> part.field("name"),"path" -> Str(relative)),text).toList
    yield item
    val focused = checks.filter(_.success).flatMap(c => fact(c.fact.remove("output"),c.output))
    (reads ++ focused).distinctBy(_.text("sha256"))

  // missing_evidence already contains canonical IDs. Local IDs on new
  // findings, short refs and W numbers can all change between reports.
  private case class Questions(blocking: Set[String],missing: Set[String],evidence: Set[String])
  private def questions(t: EngineeringTurn): Option[Questions] = for
    x <- t.dispatch
    r <- t.result if r.report == "findings"
    decision <- r.decision
  yield
    val m = x.manifest
    val introduced = decision.records("findings").filter(_.field("blocking") == Bool(true)).map { f =>
      t.message + ":" + f.text("id") -> identityHash(f.remove("id"))
    }.toMap
    val missing = decision.field("missing_evidence").asArray.toList.flatMap(_.toList.flatMap(_.asString)).toSet
    val witnesses = m.records("focused_commands").map(w => w.text("ref") -> w).toMap
    val evidence = for
      f <- m.records("open_findings") if missing(f.text("id"))
      offer = m.obj("resolution_bases").obj(f.text("ref"))
      s <- offer.field("sources").asArray.toList.flatMap(_.toList.flatMap(_.asString))
      source <- witnesses.get(s).flatMap(w => fact(w.select("command","workdir"),w.text("output")).map(_.text("sha256")))
        .orElse(Option.when(s.startsWith("lane:"))(s)).toList
    yield identityHash(f.select("id","operations","observations").add("source",Str(source)))
    Questions(introduced.values.toSet,missing.map(k => introduced.getOrElse(k,k)),evidence.toSet)

  def blocked(history: List[EngineeringTurn],turn: EngineeringTurn,requireProgress: Boolean = false): Option[Diagnostic] =
    val previous = history.filterNot(_.message == turn.message)
    val known = previous.filter(_.dispatch.map(_.anchor.tree) == turn.dispatch.map(_.anchor.tree))
      .flatMap(_.result.flatMap(_.observations).getOrElse(Nil)).toSet
    val novel = turn.result.flatMap(_.observations).exists(_.exists(v => !known(v)))
    turn.result.map(_.report) match
      case Some(report) if (report == "continue" || requireProgress) && turn.revision.isEmpty && !novel =>
        Some(Diagnostic("DIRECTED_PROGRESS_UNVERIFIED","no new source observation or edit on this tree. Preserve the checkpoint and review the last report"))
      case Some("correct_review") if previous.lastOption.exists(_.result.exists(_.report == "correct_review")) =>
        Some(Diagnostic("DIRECTED_VETO_OPEN","review evidence correction did not resolve the original objection"))
      case Some("findings") =>
        val repeated = questions(turn).exists { now =>
          previous.exists(old => old.purpose == turn.purpose && old.dispatch.map(_.anchor) == turn.dispatch.map(_.anchor) &&
            questions(old).contains(now))
        }
        Option.when(repeated)(Diagnostic("DIRECTED_VETO_OPEN","repeated questions on the same candidate without changed evidence"))
      case _ => None
