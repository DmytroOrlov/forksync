package forksync

import izumi.functional.bio.{Async2, BlockingIO2, F, Fork2, Temporal2}
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, Path}
import java.util.Base64
import scala.concurrent.duration.*
import scala.util.Using
import zio.json.ast.Json.*
import DraftIO.*
import JournalJson.*

private[forksync] enum NativeRequest(val method: String,val expected: Int):
  case Read extends NativeRequest("GET",200)
  case Submit(body: Obj) extends NativeRequest("POST",200)
  case Interrupt extends NativeRequest("POST",200)
  case CancelJob extends NativeRequest("POST",204)

  def bodyConfig: String = this match
    case Submit(data) => "data-binary = " + render(Str(render(data,compact = true))) + "\n"
    case _ => ""

  def decode(response: ProcessOutput): Obj =
    val limit = ImplementAuthority.responseBytes
    if response.code == 63 || response.stdout.length > limit + 4 then
      reject("RUNTIME_RESPONSE_TOO_LARGE","native HTTP response exceeded the bound")
    val suffix = s"\n$expected".getBytes(UTF_8)
    if response.code != 0 || !response.stdout.endsWith(suffix) || expected == 204 && response.stdout.length != suffix.length then
      reject("RUNTIME_HTTP_UNKNOWN","unexpected OpenCode response. Preserve the original operation")
    if expected == 204 then Obj.empty
    else parse(UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(response.stdout,0,response.stdout.length - suffix.length)).toString)

/** One process group per approved batch. A disconnected controller can
  * recognize the same server by its generation, listener, lease and DB.
  */
private[forksync] class OpenCode[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2](
    p: DraftPlan, root: Path, terminal: DraftTerminal):
  private val a = p.engineering
  private val repo = Path.of(p.checkout)
  private val lease = root.resolve("lease")
  private val password = root.resolve("password")
  private val launch = root.resolve("launch.json")
  private val config = root.resolve("config/opencode/opencode.json")
  private val history = p.delivery.exists(_.sourceReader.isDefined)
  private val adapters = (Option.when(a.observedEdits)("observe.js" -> EditReceipts.adapter).toList ++
    Option.when(history)("git-source.js" -> DeliveryApproval.reader)).toMap
  private val unknown = Diagnostic("DIRECTED_RUNTIME_UNRECONCILED", "cannot verify the owned runtime. Keep the checkout exclusive and inspect the private logs")
  private type Result[A] = F[Diagnostic, A]
  private def io[A](body: => A): Result[A] = DraftIO[F,A](body)
  private def ensure(ok: Boolean): Unit = if !ok then throw Rejected(unknown)
  private def write(file: Path, text: String): Unit = Invocation.write(file, text.getBytes(UTF_8))
  private def read(file: Path) =
    regular(file)
    Files.readString(file)
  private def command(args: String*) =
    val b = new ProcessBuilder(args*).directory(root.toFile)
    b.environment().clear()
    b
  private def record(pid: Int, start: String, salt: String) = Obj("pid" -> Num(pid), "start" -> Str(start),
    "lease" -> Str(key(lease)), "password_sha256" -> Str(salt), "authority_sha256" -> Str(p.hash),
    "database" -> Str(a.database), "home_memory" -> Bool(false))

  def boot: Result[String] =
    ProcessOutput.run[F](command("/usr/sbin/sysctl", "-n", "kern.bootsessionuuid"), 2.seconds, 128, 1)
      .leftMap(_ => unknown).flatMap { r =>
        val value = String(r.stdout, UTF_8).trim
        if r.code == 0 && value.matches("[A-Fa-f0-9-]{36}") then F.pure(value) else F.fail(unknown)
      }

  // Publication precedes the spawn marker. In PreparingRuntime no
  // controller could have passed that marker, even if a rename succeeded.
  def prepare(index: Option[Array[Byte]]): Result[Unit] = io {
    ensure(index.isDefined == a.observedEdits)
    if !exists(root) then
      val tmp = Files.createTempDirectory(root.getParent,".generation-")
      for dir <- List("config","config/opencode","tmp") do mkdir(tmp.resolve(dir))
      write(tmp.resolve("config/opencode/opencode.json"),render(a.config,compact = true))
      if adapters.nonEmpty then
        val plugins = tmp.resolve("config/opencode/plugins")
        mkdir(plugins)
        adapters.foreach((name,body) => write(plugins.resolve(name),body))
      index.foreach(data => Invocation.write(tmp.resolve("edit-index"),data))
      write(tmp.resolve("password"),EngineeringTurn.id("") + EngineeringTurn.id(""))
      NativeProcess.moveExclusive(tmp,root)
    directory(root)
    val expected = Set("config","tmp","password") ++ index.map(_ => "edit-index")
    ensure(children(root).map(_.getFileName.toString).toSet == expected &&
      read(config) == render(a.config,compact = true) && read(password).matches("[a-f0-9]{64}"))
  }

  private def verifyAdapter(): Unit =
    val dir = config.getParent
    val plugins = dir.resolve("plugins")
    if adapters.nonEmpty then
      directory(plugins)
      ensure(children(dir).toSet == Set(config,plugins) && children(plugins).toSet == adapters.keySet.map(plugins.resolve(_)) &&
        adapters.forall((name,body) => read(plugins.resolve(name)) == body))

  def start(): Result[Unit] = io {
    verifyAdapter()
    val secret = read(password)
    val builder = command(a.executable.path, ImplementAuthority.tlsMode, "serve", "--stdio", "--hostname", "127.0.0.1", "--port", "0")
    val env = builder.environment()
    a.profile.foreach((name,bound) => env.put(name, bound.path))
    Map("XDG_CONFIG_HOME" -> root.resolve("config").toString, "OPENCODE_CONFIG_DIR" -> config.getParent.toString,
      "TMPDIR" -> root.resolve("tmp").toString, "OPENCODE_PASSWORD" -> secret, "OPENCODE_PRINT_LOGS" -> "1",
      "OPENCODE_FLAGS" -> (if history || p.delivery.exists(_.focused.nonEmpty) then "-home_memory,-full_codemode" else "-home_memory"), "OPENCODE_CONFIG_PROJECT_DISABLE" -> "1", "OPENCODE_DISABLE_CLAUDE_CODE" -> "1",
      "PYTHONDONTWRITEBYTECODE" -> "1", "PATH" -> "/usr/bin:/bin:/usr/sbin:/opt/homebrew/bin",
      "GIT_CONFIG_GLOBAL" -> "/dev/null", "GIT_CONFIG_NOSYSTEM" -> "1", "GIT_OPTIONAL_LOCKS" -> "0",
      "GIT_ALLOW_PROTOCOL" -> "", "GIT_NO_LAZY_FETCH" -> "1", "TZ" -> "UTC", "LANG" -> "C.UTF-8").foreach((k,v) => env.put(k,v))
    if a.observedEdits || history then env.put("FORKSYNC_EDIT_ROOT",p.checkout)
    if history then env.put("FORKSYNC_SOURCE_REVISIONS",p.sourceRevisions.mkString(","))
    if a.loopback.nonEmpty then env.put("OPENCODE_DISABLE_MODELS_FETCH", "1")
    terminal.checkStop()
    val pid = NativeProcess.server(builder, root)
    val process = NativeProcess.observe(pid).getOrElse(throw Rejected(unknown))
    write(launch, render(record(pid, process.start, digest(secret.getBytes(UTF_8)))))
  }

  def discover(): Result[Generation] =
    val until = ImplementAuthority.startupSeconds.seconds.fromNow
    val output = root.resolve("stdout")
    def waitReady(): Result[Unit] = for
      ready <- io {
        terminal.checkStop()
        regular(output)
        Files.size(output) > 0
      }
      _ <- if ready then F.unit else if until.isOverdue() then F.fail(unknown)
        else Temporal2[F].sleep(40.millis).flatMap(_ => waitReady())
    yield ()
    io {
      if !exists(launch) then reject("DIRECTED_RUNTIME_UNRECONCILED",
        "launch was possible but there is no verified PID. Preserve the private lease and logs. Do not start a second server")
    }.flatMap(_ => waitReady()).flatMap(_ => generation(output))

  private def generation(output: Path): Result[Generation] = io {
    if !exists(launch) then throw Rejected(unknown)
    val saved = parse(read(launch))
    val pid = saved.positiveInt("pid")
    val line = Using.resource(Files.newBufferedReader(output))(r => Option(r.readLine()).getOrElse(throw Rejected(unknown)))
    val address = parse(line)
    val port = address.text("url").stripSuffix("/").stripPrefix("http://127.0.0.1:").toIntOption.getOrElse(throw Rejected(unknown))
    ensure(address.keys.size == 1 && port > 0 && port <= 65535 && address.text("url").stripSuffix("/") == s"http://127.0.0.1:$port")
    val process = NativeProcess.observe(pid).getOrElse(throw Rejected(unknown))
    val g = Generation(pid, saved.text("start"), process.uid, port, saved.text("lease"), saved.text("password_sha256"))
    verify(g)
    g
  }

  private def verify(g: Generation): Unit =
    directory(root)
    verifyAdapter()
    regular(lease)
    val identity = ProcessIdentity(g.start, g.uid, g.pid, a.executable.path)
    ensure(NativeProcess.observe(g.pid).contains(identity) && NativeProcess.lockHeld(lease).contains(true) &&
      key(lease) == g.leaseKey && parse(read(launch)) == record(g.pid, g.start, g.passwordHash) &&
      digest(read(password).getBytes(UTF_8)) == g.passwordHash && read(config) == render(a.config, compact = true))
    a.profile("OPENCODE_DB").verify(repo, true)

  private def endpoint(g: Generation, until: Deadline, cleanup: Boolean): Result[Unit] =
    def files(args: String*) =
      if until.isOverdue() then F.fail(Diagnostic("DIRECTED_DEADLINE","approved inventory wait expired"))
      else NativeReader.lsof[F](g.pid,args,until.timeLeft,Some(() => !cleanup && terminal.isStopped)).leftMap(_ => unknown)
    for
      _ <- io(verify(g))
      listeners <- files("-iTCP", "-sTCP:LISTEN", "-Fn")
      descriptors <- files("-Fn", a.database, lease.toString)
      _ <- io {
        ensure(listeners.filter(_.startsWith("n")) == List(s"n127.0.0.1:${g.port}") &&
          descriptors.headOption.contains(s"p${g.pid}") && descriptors.contains("n" + a.database) && descriptors.contains("n" + lease))
      }
    yield ()

  def authenticate(g: Generation, until: Deadline, cleanup: Boolean = false): Result[Unit] =
    for
      _ <- endpoint(g,until,cleanup)
      info <- request(g, "/info", until, cleanup = cleanup)
      _ <- io(ensure(info.positiveInt("pid") == g.pid && info.field("version") == Str(a.version) && info.field("tlsCaMode") == Str("bundled")))
    yield ()

  def family(g: Generation, until: Deadline, closeIdle: Boolean, cleanup: Boolean = false): Result[Set[Int]] =
    def members = io {
      verify(g)
      NativeProcess.family(g.pid)
    }
    def released(child: Int,file: Path): Result[Set[Int]] = for
      remaining <- members
      gone <- io(NativeProcess.groupAbsent(child) && !exists(file))
      result <- if gone then F.pure(remaining)
        else if until.isOverdue() then F.fail(unknown)
        else Temporal2[F].sleep(40.millis).flatMap(_ => released(child,file))
    yield result
    members.flatMap { children =>
      if !closeIdle || children.size != 1 || !p.delivery.exists(_.focused.nonEmpty) then F.pure(children)
      else
        val child = children.head
        for
          process <- io(NativeProcess.observe(child))
          stopped <- process match
            case Some(identity) if identity.executable.endsWith("/opencode-pty") =>
              NativeReader.lsof[F](child,List("-Fn"),until.timeLeft,Option.unless(cleanup)(() => terminal.isStopped)).leftMap(_ => unknown)
                .flatMap(fields => io(ShellOwner.closeIdle(a,g,child,identity,fields)))
            case _ => F.pure(Option.empty[Path])
          result <- stopped.fold[Result[Set[Int]]](F.pure(children))(file => released(child,file))
        yield result
    }

  // macOS curl reads the private basic-auth value and request from stdin.
  // No rc file, proxy, redirection or retries. max-time bounds the entire
  // exchange, including headers and a peer trickling bytes indefinitely.
  def request(g: Generation, path: String, until: Deadline, operation: NativeRequest = NativeRequest.Read,
              cleanup: Boolean = false): Result[Obj] =
    val error = Diagnostic("RUNTIME_HTTP_UNKNOWN", "OpenCode request outcome unknown. Preserve the original operation")
    for
      _ <- if operation != NativeRequest.Read then endpoint(g,until,cleanup) else F.unit
      params <- io {
        verify(g)
        if !cleanup then terminal.checkStop()
        val ms = until.timeLeft.toMillis.min(ImplementAuthority.requestSeconds * 1000L)
        if ms <= 0 then reject("DIRECTED_DEADLINE", "approved wait expired. No new work admitted")
        val url = s"http://127.0.0.1:${g.port}/api$path"
        val args = List("/usr/bin/curl", "-q", "--request", operation.method, "--config", "-", "--noproxy", "*", "--globoff", "--no-location", "--retry", "0",
          "--silent", "--max-filesize", ImplementAuthority.responseBytes.toString, "--max-time", (ms / 1000.0).toString, "--header", "Content-Type: application/json",
          "--write-out", "\\n%{response_code}", url)
        val auth = Base64.getEncoder.encodeToString(("opencode:" + read(password)).getBytes(UTF_8))
        (command(args*), "header = \"Authorization: Basic " + auth + "\"\n" + operation.bodyConfig, ms)
      }
      (builder, input, ms) = params
      response <- ProcessOutput.run[F](builder, ms.millis, ImplementAuthority.responseBytes + 5, 1024, input, Some(() => !cleanup && terminal.isStopped)).leftMap(_ => error)
      value <- io(operation.decode(response))
    yield value

  // Only v2 metadata for our own session. Do not copy the profile or
  // inspect unrelated messages, provider accounts or credential storage.
  def sessionExists(id: String): Result[Boolean] = io {
    a.profile("OPENCODE_DB").verify(repo,true)
    val cfg = new org.sqlite.SQLiteConfig()
    cfg.setReadOnly(true)
    cfg.setBusyTimeout(500)
    Using.Manager { use =>
      val c = use(cfg.createConnection("jdbc:sqlite:" + Path.of(a.database).toUri.toASCIIString + "?mode=ro"))
      use(c.createStatement()).execute("PRAGMA trusted_schema=OFF")
      val q = use(c.prepareStatement("SELECT 1 FROM session_v2 WHERE id=?"))
      q.setString(1,id)
      use(q.executeQuery()).next()
    }.get
  }

  def cursor(t: EngineeringTurn, last: Option[String], expected: List[String]): Result[Long] = io {
    a.profile("OPENCODE_DB").verify(repo, true)
    val cfg = new org.sqlite.SQLiteConfig()
    cfg.setReadOnly(true)
    cfg.setBusyTimeout(500)
    Using.Manager { use =>
      val conn = use(cfg.createConnection("jdbc:sqlite:" + Path.of(a.database).toUri.toASCIIString + "?mode=ro"))
      use(conn.createStatement()).execute("PRAGMA trusted_schema=OFF")
      val sql = use(conn.prepareStatement("""SELECT e.seq, typeof(e.seq), (SELECT id FROM session_message
        WHERE session_id=s.id ORDER BY seq DESC LIMIT 1)
        FROM session_v2 s JOIN event_sequence e ON e.aggregate_id=s.id
        WHERE s.id=? AND s.time_suspended IS NULL AND s.doorbell=0 AND s.revert IS NULL
          AND NOT EXISTS (SELECT 1 FROM session_inbox WHERE session_id=s.id)
          AND NOT EXISTS (SELECT 1 FROM job WHERE session_id=s.id AND status='running')"""))
      sql.setString(1,t.session)
      val row = use(sql.executeQuery())
      if !row.next() || row.getString(2) != "integer" || row.getLong(1) < 0 || Option(row.getString(3)) != last then
        reject("DIRECTED_FINALITY_UNKNOWN", "session metadata does not confirm the observed history")
      val sequence = row.getLong(1)
      // An omitted interior page can preserve the last idle. Compare the
      // complete ordered ID inventory for this session at stable boundaries.
      val messages = use(conn.prepareStatement("SELECT id FROM session_message WHERE session_id=? ORDER BY seq"))
      messages.setString(1,t.session)
      val ids = use(messages.executeQuery())
      if !expected.forall(id => ids.next() && id == ids.getString(1)) || ids.next() then
        reject("DIRECTED_HISTORY_CONFLICT","observed pages differ from the owned session inventory")
      sequence
    }.get
  }

  def gone(g: Generation): Result[Boolean] = io {
    NativeProcess.reap(g.pid)
    regular(lease)
    key(lease) == g.leaseKey && NativeProcess.lockHeld(lease).contains(false) &&
      NativeProcess.groupAbsent(g.pid) && ProcessHandle.of(g.pid.toLong).isEmpty
  }

  def shutdown(g: Generation): Result[Unit] =
    val until = ImplementAuthority.shutdownSeconds.seconds.fromNow
    def waitReleased(): Result[Unit] = gone(g).flatMap { absent =>
      if absent then F.unit else if until.isOverdue() then F.fail(unknown)
      else Temporal2[F].sleep(40.millis).flatMap(_ => waitReleased())
    }
    for
      _ <- io {
        val handle = ProcessHandle.of(g.pid.toLong).orElseThrow(() => new Rejected(unknown))
        verify(g)
        ensure(NativeProcess.family(g.pid).isEmpty && handle.destroy())
      }
      _ <- waitReleased()
    yield ()
