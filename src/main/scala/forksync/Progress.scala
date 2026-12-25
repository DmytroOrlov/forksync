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

  def observations(checkout: String,assistants: List[Obj],checks: List[Focused]): List[Obj] =
    val reads = for
      message <- assistants
      part <- message.records("content")
      if part.field("type") == Str("tool") && part.field("name").asString.exists(Set("read","glob","grep"))
      state = part.obj("state") if state.field("status") == Str("completed")
      input <- state.field("input").asObject.toList
      path <- input.field("path").asString.orElse(input.field("filePath").asString).toList
      relative = path.stripPrefix(checkout + "/").stripPrefix("./")
      if relative.nonEmpty && !relative.startsWith("/") && !relative.split("/").exists(Set(".git","node_modules",".."))
      content <- state.field("content").asArray.toList
      text = content.flatMap(_.asObject.flatMap(_.field("text").asString)).mkString("\n")
      if !text.contains(Invocation.locator)
      item <- fact(Obj("tool" -> part.field("name"),"path" -> Str(relative)),text).toList
    yield item
    val focused = checks.filter(_.success).flatMap(c => fact(c.fact.remove("output"),c.output))
    (reads ++ focused).distinctBy(_.text("sha256"))

  def blocked(history: List[EngineeringTurn],turn: EngineeringTurn): Option[Diagnostic] =
    val previous = history.filterNot(_.message == turn.message)
    val known = previous.filter(_.dispatch.map(_.anchor.tree) == turn.dispatch.map(_.anchor.tree))
      .flatMap(_.result.flatMap(_.observations).getOrElse(Nil)).toSet
    val novel = turn.result.flatMap(_.observations).exists(_.exists(v => !known(v)))
    Option.when(turn.result.exists(_.report == "continue") && turn.revision.isEmpty && !novel)(
      Diagnostic("DIRECTED_PROGRESS_UNVERIFIED","no new source observation or edit on this tree. Preserve the checkpoint and review the last report"))
