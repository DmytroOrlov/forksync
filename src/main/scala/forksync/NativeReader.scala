package forksync

import izumi.functional.bio.{Async2, BlockingIO2, F, Fork2, Temporal2}
import java.net.{HttpURLConnection, Proxy, URI, SocketTimeoutException}
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, LinkOption, Path}
import java.util.Base64
import scala.concurrent.duration.*
import scala.util.{Try, Using}
import zio.json.ast.Json.*
import JournalJson.*

final case class ObservationFailure(code: String) extends RuntimeException(code)

/** Only verified loopback GETs. Never start a runtime or follow a redirect. */
final class NativeReader[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2] private (
  port: Int, password: String, private val timeout: FiniteDuration, limit: Int, entries: Int
):
  private val authorization = "Basic " + Base64.getEncoder.encodeToString(("opencode:" + password).getBytes(UTF_8))
  private val poll = timeout.min(2.seconds)

  def messages(session: String): F[Throwable, List[Obj]] =
    if session.isEmpty then F.fail(ObservationFailure("RUNTIME_SESSION_ID"))
    else F.sync(poll.fromNow).flatMap { deadline =>
      def page(size: Int): F[Throwable, Obj] =
        get(s"/api/session/$session/message?limit=$size&order=desc", deadline.timeLeft).catchAll {
          case ObservationFailure("RUNTIME_RESPONSE_TOO_LARGE") if size > 1 => page(size / 2)
          case error => F.fail(error)
        }
      page(200).flatMap(response => F.syncThrowable(decodeMessages(response)))
    }

  private def decodeMessages(response: Obj): List[Obj] =
    val messages = Try(response.records("data")).getOrElse(throw ObservationFailure("RUNTIME_RESPONSE_MALFORMED"))
    val cursor = response.field("cursor").asObject
    if !cursor.exists(c => c.field("next") == Null || c.field("next").asString.exists(_.nonEmpty)) then
      throw ObservationFailure("RUNTIME_RESPONSE_MALFORMED")
    if messages.size > entries then
      throw ObservationFailure("RUNTIME_RESPONSE_TOO_LARGE")
    messages.reverse

  def get(path: String, duration: FiniteDuration = poll): F[Throwable, Obj] =
    if duration.length <= 0 then F.fail(ObservationFailure("RUNTIME_HTTP_DEADLINE"))
    else NativeReader.request[F](port, path, authorization, duration, limit)

object NativeReader:
  private[forksync] def request[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2](
    port: Int, path: String, authorization: String, duration: FiniteDuration, limit: Int
  ): F[Throwable, Obj] =
    val blocking = BlockingIO2[F]
    val start = for
      conn <- blocking.syncBlocking {
        val url = URI.create(s"http://127.0.0.1:$port$path").toURL
        val conn = url.openConnection(Proxy.NO_PROXY).asInstanceOf[HttpURLConnection]
        conn.setInstanceFollowRedirects(false)
        conn.setUseCaches(false)
        conn.setRequestProperty("Authorization", authorization)
        conn.setRequestProperty("Connection", "close")
        val millis = duration.toMillis.max(1).min(Int.MaxValue).toInt
        conn.setConnectTimeout(millis)
        conn.setReadTimeout(millis)
        conn
      }
      read <- Fork2[F].fork(blocking.syncBlocking(response(conn, limit)))
    yield (conn, read)

    // Bound the entire response, even when individual reads keep succeeding.
    F.bracket(start) { (conn, read) =>
      F.guarantee(blocking.shiftBlocking(F.sync(conn.disconnect())), read.interrupt)
    } { (_, read) =>
      Temporal2[F].timeoutFail(duration)(ObservationFailure("RUNTIME_HTTP_DEADLINE"), read.join)
    }.leftMap {
      case failure: ObservationFailure => failure
      case _: SocketTimeoutException => ObservationFailure("RUNTIME_HTTP_DEADLINE")
      case _ => ObservationFailure("RUNTIME_HTTP_FAILED")
    }

  private def response(conn: HttpURLConnection, limit: Int): Obj =
    conn.getResponseCode match
      case 301 | 302 | 303 | 307 | 308 => throw ObservationFailure("RUNTIME_REDIRECT_REJECTED")
      case 401 | 403 => throw ObservationFailure("RUNTIME_AUTH_REJECTED")
      case 200 => ()
      case _ => throw ObservationFailure("RUNTIME_HTTP_STATUS")
    if Option(conn.getContentType).exists(t => !t.toLowerCase(java.util.Locale.ROOT).contains("json")) then
      throw ObservationFailure("RUNTIME_RESPONSE_MALFORMED")
    val bytes = Using.resource(conn.getInputStream)(_.readNBytes(limit + 1))
    if bytes.length > limit then throw ObservationFailure("RUNTIME_RESPONSE_TOO_LARGE")
    if conn.getContentLengthLong >= 0 && conn.getContentLengthLong != bytes.length then throw ObservationFailure("RUNTIME_HTTP_FAILED")
    Try(parse(UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(bytes)).toString))
      .getOrElse(throw ObservationFailure("RUNTIME_RESPONSE_MALFORMED"))

  def verified[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2](
    batch: Batch, observations: Observations[F]
  ): F[Throwable, NativeReader[F]] =
    val blocking = BlockingIO2[F]
    for
      limits <- F.syncThrowable(batch.config.obj("runtime").obj("limits"))
      record <- F.syncThrowable(batch.details.field("runtime").asObject.getOrElse(throw ObservationFailure("TypeError")))
      entries <- F.syncThrowable(verifyLimits(limits))
      identity <- blocking.syncBlocking(verifyProcess(record, batch.authority, observations))
      (pid, port) = identity
      listeners <- lsof[F](pid, "-iTCP", "-sTCP:LISTEN", "-Fn")
      client <- blocking.syncBlocking {
        val addresses = listeners.filter(_.endsWith(s":$port"))
        if addresses != List(s"n127.0.0.1:$port") || port <= 0 || port > 65535 then
          throw ObservationFailure("RUNTIME_PROCESS_LISTENER_MISMATCH")
        val credential = record.obj("credential")
        val password = evidence(Path.of(credential.text("path")), credential.text("sha256"))
        val timeout = limits.number("request_seconds").doubleValue.seconds
        val limit = limits.number("max_response_bytes").intValueExact
        if limit <= 0 || limit == Int.MaxValue then throw ObservationFailure("RUNTIME_RESPONSE_BOUND")
        new NativeReader[F](port, password, timeout, limit, entries)
      }
      info <- client.get("/api/info", client.timeout)
      database <- blocking.syncBlocking {
        verifyInfo(info, pid, record)
        val database = record.text("database")
        val path = Path.of(database)
        if !Files.isRegularFile(path) || path.toRealPath() != path then throw ObservationFailure("DIRECTED_PROFILE_CHANGED")
        database
      }
      fields <- lsof[F](pid, "-Fn", database)
      _ <- F.syncThrowable(verifyDatabase(pid, database, fields))
    yield client

  private def verifyLimits(limits: Obj): Int =
    val counts = List("max_response_bytes", "max_prompt_bytes", "max_message_entries", "max_message_pages", "log_tail_bytes")
    val times = List("startup_seconds", "request_seconds", "shutdown_seconds")
    if counts.flatMap(limits.get).exists(v => !v.asNumber.exists(n => n.value.scale == 0 && n.value.signum > 0)) ||
        times.flatMap(limits.get).exists(v => !v.asNumber.exists(n => n.value.signum > 0 && n.value.doubleValue.isFinite)) then
      throw ObservationFailure("LIMIT_INVALID")
    val entries = limits.number("max_message_entries").intValueExact
    if entries < 200 then throw ObservationFailure("LIMIT_CONTRADICTORY")
    entries

  private def verifyProcess(record: Obj, authority: Obj, observations: Observations[?]): (Int, Int) =
    verifyLaunch(record, authority)
    val id = ProcessId.decode(record.field("pid")).getOrElse(throw ObservationFailure("RUNTIME_PROCESS_UNVERIFIED"))
    val pid = id.value
    val port = record.number("port").intValueExact
    val process = observations.process(id).getOrElse(throw ObservationFailure("RUNTIME_PROCESS_UNVERIFIED"))
    if !process.matches(record) || record.text("executable_realpath") != process.executable then
      throw ObservationFailure("DIRECTED_RUNTIME_IDENTITY_CHANGED")
    (pid, port)

  private def verifyInfo(info: Obj, pid: Int, record: Obj): Unit =
    if ProcessId.decode(info.field("pid")).isEmpty ||
        !info.field("version").asString.exists(_.nonEmpty) then throw ObservationFailure("RUNTIME_INFO_MALFORMED")
    if info.field("tlsCaMode") != Str("bundled") then throw ObservationFailure("RUNTIME_CA_ATTESTATION")
    if info.get("urls").exists(v => !v.asArray.exists(_.forall(_.asString.isDefined))) ||
        info.field("hostname") != Null && info.field("hostname").asString.isEmpty then throw ObservationFailure("RUNTIME_INFO_MALFORMED")
    if info.field("pid") != Num(pid) || info.field("version") != record.field("version") then
      throw ObservationFailure("DIRECTED_RUNTIME_IDENTITY_CHANGED")

  private def verifyDatabase(pid: Int, database: String, fields: List[String]): Unit =
    val descriptor = """f(?:[0-9]+|cwd|rtd|txt|mem|mmap|DEL)""".r
    val valid = fields.zip(fields.drop(1)).forall { (previous, field) =>
      descriptor.matches(field) || (descriptor.matches(previous) && field.startsWith("n") && field.length > 1)
    }
    if fields.nonEmpty && (!fields.headOption.contains(s"p$pid") || !valid) then
      throw ObservationFailure("DIRECTED_DB_OBSERVATION_UNKNOWN")
    if !fields.contains("n" + database) then throw ObservationFailure("DIRECTED_DB_NOT_OWNED")

  private def evidence(path: Path, hash: String): String =
    require(path.toRealPath() == path && Files.isRegularFile(path))
    val bytes = Using.resource(Files.newInputStream(path, LinkOption.NOFOLLOW_LINKS))(_.readAllBytes())
    if digest(bytes) != hash then throw ObservationFailure("DIRECTED_EVIDENCE_CHANGED")
    UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(bytes)).toString

  private def verifyLaunch(record: Obj, frozen: Obj): Unit =
    val dir = Path.of(record.text("launch_directory"))
    val launch = parse(evidence(dir.resolve("launch.json"), record.text("launch_sha256")))
    val authority = launch.obj("authority")
    val config = authority.obj("config")
    val runtime = config.obj("runtime")
    val profile = runtime.obj("profile")
    val paths = Set("home", "xdg_data_home", "xdg_cache_home", "xdg_state_home", "database")
    val checkout = Path.of(config.text("checkout"))
    if profile.keys.toSet != paths || !paths.forall { key =>
        val path = Path.of(profile.text(key))
        path.isAbsolute && !path.startsWith(checkout) && Try(path.toRealPath()).toOption.contains(path) &&
          (if key == "database" then Files.isRegularFile(path) else Files.isDirectory(path))
      } then throw ObservationFailure("DIRECTED_PROFILE_CHANGED")
    if authority != frozen || identityHash(authority) != launch.text("authority_sha256") || record.field("root") != launch.field("instance_root") ||
        dir.getParent != Path.of(record.text("root")) || record.field("database") != profile.field("database") ||
        record.obj("credential").text("path") != dir.getParent.resolve("password").toString ||
        record.field("version") != runtime.obj("executable").required("version") then
      throw ObservationFailure("DIRECTED_RUNTIME_IDENTITY_CHANGED")
    try evidence(dir.resolve("ready.json"), identityHash(record))
    catch case _: ObservationFailure => throw ObservationFailure("DIRECTED_RUNTIME_IDENTITY_CHANGED")

  private def lsof[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2](pid: Int, options: String*): F[Throwable, List[String]] =
    val listener = options.contains("-iTCP")
    val failure = ObservationFailure(if listener then "RUNTIME_LISTENER_OBSERVATION_UNAVAILABLE" else "DIRECTED_DB_OBSERVATION_UNKNOWN")
    def command =
      val builder = new ProcessBuilder((Seq("/usr/sbin/lsof", "-nP", "-a", "-p", pid.toString) ++ options)*)
      builder.environment().clear()
      builder.environment().put("PATH", "/usr/bin:/bin:/usr/sbin")
      builder
    val timeout = if listener then 10.seconds else 5.seconds
    ProcessOutput.run[F](command, timeout, failure, Int.MaxValue, 1).leftMap(_ => failure).flatMap { result =>
      if result.stderr.nonEmpty || result.code != 0 && !(result.code == 1 && result.stdout.isEmpty) then F.fail(failure)
      else F.pure(String(result.stdout, UTF_8).linesIterator.toList)
    }
