package forksync.probe

import java.net.URLEncoder
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.NoSuchFileException
import scala.util.Try
import scala.util.control.NonFatal
import zio.json.ast.Json
import Json.*
import JournalJson.*

object PromptActivity:
  private def now: Num = Num(System.currentTimeMillis / 1000.0)
  private def encoded(s: String): String = URLEncoder.encode(s, UTF_8).replace("+", "%20")

  def observe(batch: Batch, intent: Obj, observations: Observations): Activity =
    var inventory = Obj.empty
    def unknown(reason: String) = Activity("native messages", "unknown",
      inventory.updated("polled_at" -> now, "unavailable_reason" -> Str(reason)))
    try
      val prompt = intent.obj("prompt")
      val session = prompt.text("session_id")
      val runtime = batch.config.obj("runtime")
      val client = NativeReader.verified(batch, observations)
      val listing = sessionInventory(client, batch.config.text("checkout"), session)
      inventory = Obj("session_inventory" -> listing)
      val messages = client.messages(encoded(session))
      val observed = correlate(messages, prompt, runtime.text("shell_action"))
      observed.copy(observations = observed.observations.merge(inventory).add("polled_at", now))
    catch
      case e: ObservationFailure => unknown(e.code)
      case _: NoSuchFileException => unknown("FileNotFoundError")
      case _: IllegalArgumentException => unknown("ValueError")
      case NonFatal(_) => unknown("DIRECTED_RUNTIME_UNRECONCILED")

  private def sessionInventory(client: NativeReader, checkout: String, session: String): Obj =
    val jobs = Try {
      val result = client.get(s"/api/experimental/job?sessionID=${encoded(session)}&descendants=true&status=running")
      require(result.keys.toSet == Set("data"))
      Num(result.records("data").size)
    }.toOption
    val shell = Try {
      val query = "location%5Bdirectory%5D=" + URLEncoder.encode(checkout, UTF_8)
      def fetch(endpoint: String): Json =
        val result = client.get("/api/shell" + endpoint)
        require(result.keys.toSet == Set("location", "data") && result.field("location") == Obj("directory" -> Str(checkout)))
        result.required("data")
      val shells = Obj("shells" -> fetch("?" + query)).records("shells")
      shells.find(s => s.text("status") == "running" && s.obj("metadata").field("sessionID") == Str(session)).map { s =>
        val result = fetch(s"/${encoded(s.text("id"))}/output?$query&cursor=0&limit=1").asObject.get
        require(result.keys.toSet == Set("output", "size", "cursor", "truncated") &&
          result.field("output").asString.isDefined && result.number("cursor").scale == 0 &&
          result.field("truncated").asBoolean.isDefined && result.number("size").scale == 0 && result.number("size").signum >= 0)
        result.required("size")
      }
    }.toOption
    val label = shell match
      case None => "unknown"
      case Some(None) => "no matching shell listed"
      case Some(Some(_)) => "matching shell listed"
    Obj("source" -> Str("native session inventory"), "running_jobs" -> jobs.getOrElse(Null),
      "shell_observation" -> Str(label), "shell_output_bytes" -> shell.flatten.getOrElse(Null), "polled_at" -> now)

  // A later user message ends attribution. Never take a tool label, text,
  // command, or result from another prompt, even in the same session.
  def correlate(messages: List[Obj], prompt: Obj, shell: String): Activity =
    val start = messages.lastIndexWhere(_.field("type") == Str("user"))
    val tail = messages.drop(start.max(0))
    def stamp(m: Obj): Option[Num] = m.field("time").asObject.flatMap { t =>
      t.get("completed").orElse(t.get("created")).flatMap(_.asNumber).map(n => Num(n.value.doubleValue / 1000))
    }
    def observed(source: String, label: String, page: List[Obj]) =
      val last = page.reverseIterator.flatMap(stamp).nextOption()
      Activity(source, label, Obj("last_event_at" -> last.getOrElse(Null)))
    if start < 0 && messages.nonEmpty then observed("session tail", "prompt outside latest page", messages)
    else if !tail.headOption.exists(matches(_, prompt)) then
      Activity("native messages", "unknown", Obj("unavailable_reason" -> Str("AUTH_CURRENT_TURN_MISSING")))
    else
      val idle = tail.indexWhere(_.field("type") == Str("idle"))
      if idle >= 0 then observed("native messages", "idle observed", tail.take(idle + 1))
      else
        val assistant = tail.findLast(_.field("type") == Str("assistant"))
        val label = assistant.fold("prompt observed") { message =>
          val parts = message.field("content").asArray.toList.flatten.flatMap(_.asObject)
          parts.findLast(_.field("type") == Str("tool")).fold("assistant message") { tool =>
            val name = tool.field("name").asString.getOrElse("")
            val safe = if name == shell then "shell" else if Set("read", "write", "edit", "grep", "glob")(name) then name else "tool"
            val status = tool.obj("state").text("status")
            if Set("completed", "running", "error", "pending")(status) then s"$safe $status" else safe
          }
        }
        observed("native messages", label, tail)

  private def matches(message: Obj, prompt: Obj): Boolean =
    val metadata = message.field("metadata").asObject.getOrElse(Obj.empty)
    (message.field("sessionID") == Null || message.field("sessionID") == prompt.required("session_id")) &&
      message.field("id") == prompt.required("prompt_message_id") &&
      metadata.field("forksync_attempt_id") == prompt.required("attempt_id") &&
      metadata.field("forksync_request_hash") == prompt.required("request_hash")
