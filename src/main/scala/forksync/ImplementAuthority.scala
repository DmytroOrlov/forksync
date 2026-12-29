package forksync

import izumi.functional.bio.{Async2, BlockingIO2, F, Fork2, Temporal2}
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, Path}
import java.security.MessageDigest
import java.util.HexFormat
import scala.concurrent.duration.*
import scala.util.Using
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*

final case class BoundPath(path: String, key: String):
  def fields = Obj("path" -> Str(path), "identity" -> Str(key))
  def verify(checkout: Path, file: Boolean): Unit =
    val p = Path.of(path)
    if !p.isAbsolute || p.startsWith(checkout) || p.toRealPath() != p || DraftIO.key(p) != key ||
        !(if file then Files.isRegularFile(p) else Files.isDirectory(p)) then
      reject("DIRECTED_PROFILE_CHANGED", "selected executable or profile identity changed")

// The approval freezes both the prompt bytes and how its answer is read.
enum ReportContract(val code: Option[String]):
  case Original extends ReportContract(None)
  case ProvisionalOwners extends ReportContract(Some("forksync-scala/reports-2"))
  case Continuation extends ReportContract(Some("forksync-scala/reports-3"))
  case Completion extends ReportContract(Some("forksync-scala/reports-4"))
  case Handoff extends ReportContract(Some("forksync-scala/reports-5"))
  def versioned = code.isDefined
  def completionBudget = this == Completion || this == Handoff
  def progressEvidence = this == Continuation || completionBudget

final case class ImplementAuthority(executable: BoundPath, sha256: String, version: String, profile: Map[String, BoundPath],
    provider: String, model: String, variant: String, loopback: Option[String], quietSeconds: Int, turnSeconds: Int,
    instruction: String, interpreter: BoundPath, reports: ReportContract = ReportContract.Continuation, multilineInputs: Boolean = true, observedEdits: Boolean = false):
  import ImplementAuthority.*
  def admissionSeconds = math.min(quietSeconds, turnSeconds)
  val instructionHash = digest(instruction.getBytes(UTF_8))
  val binding = Obj("id" -> Str(model), "providerID" -> Str(provider), "variant" -> Str(variant))
  val database = profile("OPENCODE_DB").path
  val validation = Obj("recipe" -> Str("script/n.py"), "authority" -> Str("docs/fork/validation.md"),
    "argv" -> Arr(Str(interpreter.path), Str("script/n.py")), "environment" -> Obj.empty,
    "timeout_seconds" -> Num(validationSeconds), "interpreter" -> interpreter.fields)
  // No ambient project config, plugins or credential files. A scripted route
  // binds only a literal loopback origin and a public dummy provider setting.
  lazy val config: Obj =
    val disabled = Obj("model" -> Str(s"$provider/$model"), "fallback" -> Null, "formatter" -> Bool(false),
      "automations" -> Bool(false), "snapshots" -> Bool(false), "share" -> Str("disabled"), "update" -> Str("disable"),
      "plugins" -> Arr(Str("-opencode.tools")), "agents" -> Obj("title" -> Obj("disabled" -> Bool(true))))
    loopback.fold(disabled) { url =>
      val spec = Obj("name" -> Str(model), "capabilities" -> Obj("tools" -> Bool(true),
        "input" -> Arr(Str("text")), "output" -> Arr(Str("text"))), "limit" -> Obj("context" -> Num(100000), "output" -> Num(10000)),
        "cost" -> Obj("input" -> Num(0), "output" -> Num(0)), "variants" -> Arr(Obj("id" -> Str(variant))))
      disabled.add("providers", Obj(provider -> Obj("name" -> Str(provider), "package" -> Str("aisdk:@ai-sdk/openai-compatible"),
        "settings" -> Obj("baseURL" -> Str(url), "apiKey" -> Str("loopback-only")), "models" -> Obj(model -> spec))))
    }
  lazy val fields = Obj("executable" -> executable.fields.updated("sha256" -> Str(sha256), "version" -> Str(version)),
    "profile" -> Obj(profile.toList.map((k, v) => k -> v.fields)*), "home_memory" -> Bool(false),
    "config_sha256" -> Str(identityHash(config)), "loopback" -> loopback.map(Str(_)).getOrElse(Null),
    "role" -> Str("implement"), "agent" -> Str("build"), "model" -> binding, "permissions" -> permissions,
    "instruction" -> Str(instruction), "instruction_sha256" -> Str(instructionHash), "validation" -> validation,
    "limits" -> Obj("quiescence_seconds" -> Num(quietSeconds), "turn_seconds" -> Num(turnSeconds),
      "startup_seconds" -> Num(startupSeconds), "request_seconds" -> Num(requestSeconds), "shutdown_seconds" -> Num(shutdownSeconds),
      "max_prompt_bytes" -> Num(promptBytes), "max_response_bytes" -> Num(responseBytes), "max_model_turns" -> Num(1)))
    .merge(reports.code.fold(Obj.empty)(code => Obj("report_contract" -> Str(code))))
    .merge(if observedEdits then Obj("edit_contract" -> Str(EditReceipts.contract),"observer_sha256" -> Str(EditReceipts.hash)) else Obj.empty)
    .merge(if multilineInputs then Obj("input_format" -> Str(inputFormat)) else Obj.empty)

  def deliveryFields(d: DeliveryApproval): Obj =
    fields.updated("limits" -> fields.obj("limits").updated("turn_seconds" -> d.turnSeconds.map(Num(_)).getOrElse(Null),
      "max_model_turns" -> d.maxTurns.map(Num(_)).getOrElse(Null),"max_validation_runs" -> d.maxRuns.map(Num(_)).getOrElse(Null),
      "active_seconds" -> d.activeSeconds.map(Num(_)).getOrElse(Null)),
      "permissions" -> d.permissions(Purpose.Implement),
      "accept" -> Obj("binding" -> binding,"permissions" -> d.permissions(Purpose.Readiness),"instruction_sha256" -> Str(DeliveryApproval.hash)),
      "protected_paths" -> Arr(protectedPaths.map(Str(_))*))

  private def observer = if observedEdits then
    s"\n  ${EditReceipts.contract} private OpenCode permission and completion hooks ${EditReceipts.hash}. Reject Add over an existing file before writing. Verify each effect from Git through release."
    else ""

  def description(p: DraftPlan): String = p.delivery match
    case Some(d) => s"""Deliver locally to ${p.destination} by conditional update from F0 after independent final acceptance.
  IMPLEMENT v8 $instructionHash may edit candidate files and the recipe. ACCEPT v8 ${DeliveryApproval.hash} is read only.
  Both roles use $provider/$model#$variant ${loopback.getOrElse("(selected profile)")} in separate sessions. No subagents.$observer${d.sourceReader.fold("")(hash =>
    s"\n  Both may send files from the base, fork, endpoint and selected references to the provider, including deleted files.\n  git_source $hash")}
  ${d.prepareInputs.fold("") { inputs =>
    val cmd = ProcedureRun.prepareCommand(p,"approval")
    s"""Before the first model request, run once at activated checkpoint zero
    ${cmd.argv.mkString(" ")} (verified F0 recipe, private HOME, GIT_ALLOW_PROTOCOL=https)
    Allow public downloads, locked installation and project build hooks. No full profile.
    Bind the returned public *_BIN paths and SHA-256 identities to the checks and generators.
    Additional preparation input SHA-256
      ${inputs.toList.sorted.map((name,sha) => sha + "  " + name).mkString("\n      ")}
  """
  }}${Focused.describe(d.focused,p.checkout,interpreter.path,d.environment)}${d.procedure.fold("")(_.description)}${d.projectChecks.fold("") { text =>
    val data = text.getBytes(UTF_8)
    s"\n  Share ${DeliveryApproval.checksFile} with both roles and provider, ${data.length} bytes sha256 ${digest(data)}. Reference only, no execution grant."
  }}
  OpenCode ${executable.path} $version sha256 $sha256 | $tlsMode | home_memory=false | config ${identityHash(config)}
  Profile ${profile.toList.sortBy(_._1).map((k,v) => k + "=" + v.path).mkString(" ")}
  Frozen F0 inputs
    ${p.inputs.map(i => s"${i.path}  ${i.sha256}").mkString("\n    ")}
  F0 ${d.predecessor.fold("explicitly defer measurement, exit unknown")(id => if d.baseline.exists(_.field("exit_code") == Num(0)) then s"reuse exact green receipt from $id" else
    s"reuse exact receipt from $id, exit ${d.baseline.map(_.number("exit_code").toString).getOrElse("unknown")}")}. No inherited-red waiver.
  Run the shaped script/n.py with ${interpreter.path} (${d.interpreterHash}), ${validationSeconds}s, after readiness. Require complete exit zero.${d.execution.map(_.upstream).filter(_.nonEmpty).fold("")(checks =>
    s"\n  On complete failure run only matching checks once on clean E and share their last ${ValidationLog.displayBytes} bytes per stream. Separate operator permission required for nonzero review.\n    " +
      checks.map(c => render(c.fields)).mkString("\n    "))}
  Environment${Focused.bindings(d.environment).mkString("\n    ","\n    ","")}${d.publicTools.filter(_.nonEmpty).fold("")(tools =>
    Focused.bindings(tools).mkString("\n  Public tool SHA-256\n    ","\n    ",""))}
  ${d.evidence.toList.flatMap(_.publicFailureLogs) match
    case Nil => "Command logs stay private."
    case ids => s"Share the last ${ValidationLog.displayBytes} bytes of failed public logs ${ids.mkString(", ")} with both roles and provider. Approve only credential-free output."}
  Recipe checks use frozen F0 n.py on working sources.${d.foregroundWaitMs.fold("")(ms => s" Foreground wait ${ms} ms, background off.")} Shell exit only. A quick preflight runs no tests.
  Both roles see the remaining shared reservations and shortest review path. A shortfall stops new spending.
  Each reservation can incur multiple provider charges. No monetary cap. Limits ${render(deliveryFields(d).obj("limits"))}
  Active time pauses on a recorded stop with released writers. Only local delivery. No push.
  Authority ${p.hash}""".linesIterator.map(CliOutput.terminal).mkString("\n")
    case None => s"""One IMPLEMENT v8 turn as build on checkpoint 0. Stop after saving attributable edits.
  OpenCode ${executable.path} $version sha256 $sha256
  Profile ${profile.toList.sortBy(_._1).map((k,v) => k + "=" + v.path).mkString(" ")}
  Model $provider/$model#$variant ${loopback.getOrElse("(selected profile)")} | home_memory=false
  Private config ${identityHash(config)} | instruction $instructionHash
  F0 inputs
    ${p.inputs.map(i => s"${i.path}  ${i.sha256}").mkString("\n    ")}
  Read, search and edit candidate files. Frozen inputs, governing paths and Git writes protected.$observer
  Read Git evidence at ${Invocation.locator}/changes.patch. No shell or subagents.
  Admission ${quietSeconds}s | turn ${turnSeconds}s | requests ${requestSeconds}s | startup ${startupSeconds}s | shutdown ${shutdownSeconds}s
  Full validation ${interpreter.path} script/n.py (${validationSeconds}s, no overrides) reserved for later.
  Defer F0 measurement. Exit unknown. Require complete final exit zero.
  Authority ${p.hash}. One possible billable turn, including tool exchanges. Cost unknown.
No second turn, full validation, acceptance, destination advancement or publication.""".linesIterator.map(CliOutput.terminal).mkString("\n")

  def verify(checkout: Path): Unit =
    for (name, item) <- profile do item.verify(checkout, name == "OPENCODE_DB")
    interpreter.verify(checkout, true)
    executable.verify(checkout, true)
    if !Files.isExecutable(Path.of(interpreter.path)) || !Files.isExecutable(Path.of(executable.path)) || hash(Path.of(executable.path)) != sha256 ||
        instructionHash != expectedInstruction then reject("DIRECTED_AUTHORITY_CHANGED", "approved executable or IMPLEMENT instruction changed")

object ImplementAuthority:
  private val inputFormat = "multiline-json/1"
  val tlsMode = "--tls-ca-mode=bundled"
  val validationSeconds = 7200
  val requestSeconds = 10
  val shutdownSeconds = 10
  val startupSeconds = 20
  val promptBytes = 131072
  val responseBytes = 8388608
  val locator = "node_modules/.forksync-inputs"
  val governingPaths = List("docs/fork/contract.md", "docs/fork/validation.md", "AGENTS.md", ".specify/memory/constitution.md")
  val protectedPaths = List(".git", locator) ++ governingPaths
  def protectedPath(path: String): Boolean =
    val lower = path.toLowerCase(java.util.Locale.ROOT)
    protectedPaths.exists { n =>
      val name = n.toLowerCase(java.util.Locale.ROOT)
      lower == name || lower.startsWith(name + "/") || name.startsWith(lower + "/")
    }
  private def rule(action: String, resource: String, effect: String) =
    Obj("action" -> Str(action), "resource" -> Str(resource), "effect" -> Str(effect))
  val permissions = Arr((List(rule("*", "*", "deny")) ++ List("read", "grep", "glob", "edit").map(rule(_, "**", "allow")) ++
    List("read","grep","glob").flatMap(action => List(".git", ".git/**").map(rule(action, _, "deny"))) ++
    (protectedPaths ++ List(".git/**", locator + "/**", "node_modules", "node_modules/**")).map(rule("edit", _, "deny")))*)
  val expectedInstruction = "5d1d64f07c8e726ec9a24301d3b17dada7b2bb33a4f1fe90c1e17da38fa2da18"
  private val names = Set("HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "OPENCODE_DB")
  private val modelSpec = """([\w.-]+)/([\w./-]+)#([\w.-]+)""".r
  private val route = """http://127\.0\.0\.1:([1-9][0-9]{0,4})/v1""".r
  def hash(path: Path): String =
    val md = MessageDigest.getInstance("SHA-256")
    Using.resource(Files.newInputStream(path)) { in =>
      val block = new Array[Byte](65536)
      var n = in.read(block)
      while n > 0 do
        md.update(block, 0, n)
        n = in.read(block)
    }
    HexFormat.of().formatHex(md.digest())
  private def valid(a: ImplementAuthority): Boolean =
    names == a.profile.keySet && modelSpec.matches(s"${a.provider}/${a.model}#${a.variant}") &&
      a.quietSeconds >= 1 && a.quietSeconds <= 120 && a.turnSeconds >= 1 && a.turnSeconds <= 86400 &&
      a.instructionHash == expectedInstruction && a.version.matches("[a-zA-Z0-9.+_-]{1,120}") &&
      a.loopback.forall {
        case route(port) => port.nn.toInt <= 65535 && a.provider == "scripted"
        case _ => false
      } && (a.provider != "scripted" || a.loopback.nonEmpty)

  def decode(o: Obj): ImplementAuthority =
    def path(value: Obj) = BoundPath(value.text("path"), value.text("identity"))
    val e = o.obj("executable")
    val m = o.obj("model")
    val reports = ReportContract.values.find(_.code.map(Str(_)) == o.get("report_contract")).getOrElse(throw InvalidEvidence("report_contract"))
    val a = ImplementAuthority(path(e), e.text("sha256"), e.text("version"), names.map(k => k -> path(o.obj("profile").obj(k))).toMap,
      m.text("providerID"), m.text("id"), m.text("variant"), o.field("loopback").asString,
      o.obj("limits").positiveInt("quiescence_seconds"), if o.field("accept") != Null && o.obj("limits").field("turn_seconds") == Null then 3600 else o.obj("limits").positiveInt("turn_seconds"),
      o.text("instruction"), path(o.obj("validation").obj("interpreter")), reports,
      o.get("input_format").contains(Str(inputFormat)),o.contains("edit_contract"))
    if a.observedEdits && (o.field("edit_contract") != Str(EditReceipts.contract) || o.field("observer_sha256") != Str(EditReceipts.hash)) then
      throw InvalidEvidence("edit contract")
    if !valid(a) then throw InvalidEvidence("runtime")
    a

  def select[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2](repo: Checkout, terminal: DraftTerminal, previous: Option[ImplementAuthority] = None): F[Diagnostic, ImplementAuthority] =
    def io[A](a: => A) = DraftIO[F, A](a)
    def find(name: String) = sys.env.getOrElse("PATH", "").split(":").iterator.map(p => Path.of(p, name))
      .find(p => Files.isExecutable(p)).fold("")(_.toString)
    def bind(value: String, file: Boolean = true): BoundPath =
      val selected = Path.of(value)
      if !selected.isAbsolute || selected.normalize().startsWith(repo.root) then unsafe("select an absolute path outside the maintenance checkout")
      val path = selected.toRealPath()
      val item = BoundPath(path.toString, key(path))
      item.verify(repo.root, file)
      item
    def setting(key: String, default: String) = sys.env.get(key).filter(_.nonEmpty).getOrElse(default)
    def seconds(key: String, default: Int) = setting(key, default.toString).toIntOption.getOrElse(0)
    for
      initial <- io {
        if System.getProperty("os.name") != "Mac OS X" then reject("DIRECTED_RUNTIME_UNAVAILABLE", "verified native process ownership requires macOS")
        val binary = bind(sys.env.get("FORKSYNC_OPENCODE").orElse(previous.map(_.executable.path)).getOrElse(terminal.choice("Trusted OpenCode executable", find("opencode"))))
        val selection = sys.env.get("FORKSYNC_MODEL").orElse(previous.map(a => s"${a.provider}/${a.model}#${a.variant}")).getOrElse(terminal.choice("Provider/model#variant"))
        val (provider, model, variant) = selection match
          case modelSpec(a,b,c) => (a.nn,b.nn,c.nn)
          case _ => reject("DIRECTED_SETTINGS_INVALID", "select provider/model#variant")
        val home = setting("HOME", System.getProperty("user.home"))
        val data = setting("XDG_DATA_HOME",previous.fold(home + "/.local/share")(_.profile("XDG_DATA_HOME").path))
        val paths = Map("HOME" -> home, "XDG_DATA_HOME" -> data, "XDG_CACHE_HOME" -> setting("XDG_CACHE_HOME",previous.fold(home + "/.cache")(_.profile("XDG_CACHE_HOME").path)),
          "XDG_STATE_HOME" -> setting("XDG_STATE_HOME", previous.fold(home + "/.local/state")(_.profile("XDG_STATE_HOME").path)),
          "OPENCODE_DB" -> setting("OPENCODE_DB", previous.fold(data + "/opencode/opencode.db")(_.database)))
        val profile = paths.map((k,v) => k -> bind(v, k == "OPENCODE_DB"))
        val body = Using.resource(Option(getClass.getResourceAsStream("/implement-v8.md")).getOrElse(
          reject("DIRECTED_INSTRUCTION_MISSING", "missing packaged IMPLEMENT v8")))(in => String(in.readAllBytes(), UTF_8))
        val exe = Path.of(binary.path)
        val magic = Using.resource(Files.newInputStream(exe))(in => HexFormat.of().formatHex(in.readNBytes(4)))
        if !Files.isExecutable(exe) || !Set("cffaedfe", "cafebabe", "cafebabf")(magic) then unsafe("select an independent native OpenCode executable")
        val a = ImplementAuthority(binary, hash(exe), "unverified", profile, provider, model, variant, sys.env.get("FORKSYNC_LOOPBACK").orElse(previous.flatMap(_.loopback)),
          seconds("FORKSYNC_QUIET_SECONDS", previous.fold(120)(_.quietSeconds)), seconds("FORKSYNC_TURN_SECONDS", previous.fold(3600)(_.turnSeconds)), body, bind(find("python3")),observedEdits = true)
        if !valid(a) then reject("DIRECTED_SETTINGS_INVALID", "check the model, native limits, loopback binding and packaged v8 identity")
        terminal.checkStop()
        a
      }
      version <- F.bracket(io(Files.createTempDirectory("forksync-version-"))) { scratch =>
        F.orTerminate(BlockingIO2[F].syncBlocking(Using.resource(Files.walk(scratch)) { files =>
          import scala.jdk.CollectionConverters.*
          files.iterator().asScala.toList.reverse.foreach(p => Files.deleteIfExists(p))
        }))
      } { scratch =>
        def command =
          val b = new ProcessBuilder(initial.executable.path, "--version").directory(scratch.toFile)
          val env = b.environment()
          env.clear()
          for name <- names - "OPENCODE_DB" ++ Set("TMPDIR", "XDG_CONFIG_HOME") do env.put(name, scratch.toString)
          env.put("PATH", "/usr/bin:/bin")
          env.put("OPENCODE_DISABLE_MODELS_FETCH", "1")
          b
        ProcessOutput.run[F](command, 10.seconds, 1024, 1024).leftMap(_ =>
          Diagnostic("RUNTIME_IDENTITY_UNAVAILABLE", "cannot verify the selected OpenCode version")).flatMap { result =>
          val version = String(result.stdout, UTF_8).trim.stripPrefix("opencode v")
          if result.code != 0 || !valid(initial.copy(version = version)) then F.fail(Diagnostic("RUNTIME_IDENTITY_UNAVAILABLE", "invalid version"))
          else F.pure(version)
        }
      }
    yield initial.copy(version = version)
