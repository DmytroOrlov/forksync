package forksync

import izumi.functional.bio.{Async2, BlockingIO2, F, Fork2, IO2, Temporal2}
import java.net.URLEncoder
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{InvalidPathException, NoSuchFileException}
import zio.json.ast.Json
import Json.*
import JournalJson.*

object PromptActivity:
  private def now: Num = Num(System.currentTimeMillis / 1000.0)
  private def encoded(s: String): String = URLEncoder.encode(s, UTF_8).replace("+", "%20")

  def observe[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2](
    batch: Batch, intent: Obj, observations: Observations[F]
  ): F[Nothing, Activity] =
    def unknown(inventory: Obj)(error: Throwable) =
      unavailable[F](error).map { reason =>
        Activity("native messages", "unknown", inventory.updated("polled_at" -> now, "unavailable_reason" -> Str(reason)))
      }

    val poll = for
      prompt <- F.syncThrowable(intent.obj("prompt"))
      session <- F.syncThrowable(prompt.text("session_id"))
      runtime <- F.syncThrowable(batch.config.obj("runtime"))
      client <- NativeReader.verified(batch, observations)
      checkout <- F.syncThrowable(batch.config.text("checkout"))
      listing <- sessionInventory(client, checkout, session)
      inventory = Obj("session_inventory" -> listing)
      activity <- client.messages(encoded(session)).flatMap { messages =>
        F.syncThrowable {
          val observed = correlate(messages, prompt, runtime.text("shell_action"))
          observed.copy(observations = observed.observations.merge(inventory).add("polled_at", now))
        }
      }.catchAll(unknown(inventory))
    yield activity
    poll.catchAll(unknown(Obj.empty))

  private def unavailable[F[+_, +_]: IO2](error: Throwable): F[Nothing, String] = error match
    case e: ObservationFailure => F.pure(e.code)
    case _: NoSuchFileException => F.pure("FileNotFoundError")
    case _: InvalidEvidence | _: InvalidPathException => F.pure("ValueError")
    case _: java.io.IOException => F.pure("DIRECTED_RUNTIME_UNRECONCILED")
    case defect => F.terminate(defect)

  private def sessionInventory[F[+_, +_]: IO2](client: NativeReader[F], checkout: String, session: String): F[Nothing, Obj] =
    val jobs = client.get(s"/api/experimental/job?sessionID=${encoded(session)}&descendants=true&status=running").flatMap { result =>
      F.syncThrowable {
        if result.keys.toSet != Set("data") then throw InvalidEvidence("jobs")
        Num(result.records("data").size)
      }
    }
    val query = "location%5Bdirectory%5D=" + URLEncoder.encode(checkout, UTF_8)
    def fetch(endpoint: String): F[Throwable, Json] =
      client.get("/api/shell" + endpoint).flatMap { result =>
        F.syncThrowable {
          if result.keys.toSet != Set("location", "data") || result.field("location") != Obj("directory" -> Str(checkout)) then
            throw InvalidEvidence("shell location")
          result.required("data")
        }
      }
    val shell = for
      data <- fetch("?" + query)
      id <- F.syncThrowable {
        Obj("shells" -> data).records("shells")
          .find(s => s.text("status") == "running" && s.obj("metadata").field("sessionID") == Str(session))
          .map(s => encoded(s.text("id")))
      }
      size <- id match
        case None => F.pure(None)
        case Some(value) => fetch(s"/$value/output?$query&cursor=0&limit=1").flatMap { output =>
          F.syncThrowable {
            val result = output.asObject.getOrElse(throw InvalidEvidence("shell output"))
            if !(result.keys.toSet == Set("output", "size", "cursor", "truncated") &&
              result.field("output").asString.isDefined && result.number("cursor").scale == 0 &&
              result.field("truncated").asBoolean.isDefined && result.number("size").scale == 0 && result.number("size").signum >= 0) then
              throw InvalidEvidence("shell output")
            Some(result.required("size"))
          }
        }
    yield size
    for
      count <- jobs.leftFlatMap(unavailable[F]).attempt
      bytes <- shell.leftFlatMap(unavailable[F]).attempt
    yield
      val label = bytes match
        case Left(_) => "unknown"
        case Right(None) => "no matching shell listed"
        case Right(Some(_)) => "matching shell listed"
      Obj("source" -> Str("native session inventory"), "running_jobs" -> count.getOrElse(Null),
        "shell_observation" -> Str(label), "shell_output_bytes" -> bytes.toOption.flatten.getOrElse(Null), "polled_at" -> now)

  // A later user message ends attribution. Never take a tool label, text,
  // command, or result from another prompt, even in the same session.
  def correlate(messages: List[Obj], prompt: Obj, shell: String): Activity =
    val start = messages.lastIndexWhere(_.field("type") == Str("user"))
    val tail = messages.drop(start.max(0))
    def stamp(m: Obj): Option[Num] = m.field("time").asObject.flatMap { t =>
      t.get("completed").orElse(t.get("created")).flatMap(_.asNumber).map { n =>
        val millis = n.value.doubleValue
        if !millis.isFinite then throw InvalidEvidence("message time")
        Num(millis / 1000)
      }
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
