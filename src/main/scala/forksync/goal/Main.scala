package forksync.goal

import java.net.URLEncoder
import java.nio.charset.StandardCharsets.{ISO_8859_1, UTF_8}
import java.nio.file.{Files, Path, StandardOpenOption}
import scala.util.control.NonFatal
import ujson.{Arr, Obj, Value}

object Main:
  private val usage = """forksync-goal-scala prepare NEW_DIR SOURCE FORK TARGET control|skill
                       |forksync-goal-scala probe DIR
                       |forksync-goal-scala start DIR PROVIDER/MODEL[#VARIANT]
                       |forksync-goal-scala status DIR
                       |forksync-goal-scala history DIR""".stripMargin
  private val skillId = "forksync-rebase"
  private val skillPath = s"skills/$skillId/SKILL.md"
  // A child can override inherited permissions. Code Mode also offers independent sessions.
  private val restrictions = Arr.from(Seq("skill", "subagent", "opencode_session_*").map { action =>
    Obj("action" -> action, "resource" -> "*", "effect" -> "deny")
  })
  private def restricted(name: String): Boolean =
    name == "skill" || name == "subagent" || name.startsWith("opencode_session_") ||
      name == "agent" || name == "agent.start" || name.startsWith("opencode.session.")
  private def save(file: Path, data: String): Unit =
    Files.writeString(file, data, StandardOpenOption.CREATE_NEW)
  private def read(file: Path) = Files.readString(file)
  private class CommandFailure(cmd: Seq[String], code: Int, output: String)
      extends RuntimeException(s"${cmd.take(4).mkString(" ")} exited $code: ${output.take(400)}"):
    def rpcUnavailable: Boolean = scala.util.Try {
      val error = ujson.read(output)
      error("_tag").str == "RpcError" && error("type").str == "rpc.unavailable"
    }.getOrElse(false)

  private def exec(cwd: Path, cmd: Seq[String]): Array[Byte] =
    val builder = new ProcessBuilder(cmd*).directory(cwd.toFile).redirectError(ProcessBuilder.Redirect.INHERIT)
    val env = builder.environment()
    Seq("TELEGRAM", "TELEGRAM_CHAT_ID", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES").foreach(k => env.remove(k))
    env.put("GIT_NO_REPLACE_OBJECTS", "1")
    env.put("GIT_NO_LAZY_FETCH", "1")
    val p = builder.start()
    p.getOutputStream.close()
    val bytes = p.getInputStream.readAllBytes()
    val code = p.waitFor()
    if code != 0 then throw new CommandFailure(cmd, code, new String(bytes, UTF_8))
    bytes

  private case class Git(dir: Path):
    def raw(args: String*) = exec(dir, Seq("git", "-c", "core.hooksPath=/dev/null") ++ args)
    def apply(args: String*) = new String(raw(args*), UTF_8).trim
    def commit(ref: String) = apply("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    def series(base: String, tip: String): List[String] =
      require(apply("rev-list", "--merges", s"$base..$tip").isEmpty, "First experiment supports linear fork series only")
      apply("rev-list", "--reverse", s"$base..$tip").linesIterator.toList
    def identity(sha: String) =
      // A one-to-one byte mapping avoids recoding messages and trimming trailing newlines.
      val rawCommit = new String(raw("cat-file", "commit", sha), ISO_8859_1)
      val split = rawCommit.indexOf("\n\n")
      (rawCommit.take(split).linesIterator.find(_.startsWith("author ")).getOrElse(sys.error("missing author")),
       rawCommit.drop(split + 2))

  private def prepare(path: String, source: String, fork: String, target: String, mode: String): Unit =
    require(Set("control", "skill").contains(mode), usage)
    val src = Git(Path.of(source).toRealPath())
    val f = src.commit(fork)
    val t = src.commit(target)
    val b = src("merge-base", "--all", f, t)
    require(b.linesIterator.size == 1 && b != t, "Expected a unique base and a newer upstream")
    val series = src.series(b, f)
    require(series.nonEmpty, "No local commits to port")
    val goal = read(Path.of("goal.md")).trim.replace("{{BASE}}", b).replace("{{FORK}}", f).replace("{{TARGET}}", t)
    require(Seq(b, f, t).forall(goal.contains(_)) && !goal.contains("{{") && goal.length <= 4000, "Invalid goal template")
    // Read both inputs before creating a lab or importing either history.
    val attachment = Option.when(mode == "skill") {
      val file = Path.of(skillPath)
      require(Files.isRegularFile(file), s"Missing $skillPath. Prepare from the directory containing goal.md and skills/")
      read(file)
    }
    val dest = Path.of(path).toAbsolutePath.normalize()
    val root = Path.of(src("rev-parse", "--show-toplevel")).toRealPath()
    require(!dest.getParent.toRealPath().startsWith(root), "Choose a lab outside the source checkout")
    val lab = Files.createDirectory(dest).toRealPath()
    val git = Git(Files.createDirectory(lab.resolve("repo")))
    git("init", "-q", "--template=", "--object-format=" + src("rev-parse", "--show-object-format"), "-b", "result")
    git("fetch", "-q", "--no-tags", "--no-write-fetch-head", root.toString,
        f + ":refs/heads/fork", t + ":refs/heads/onto")
    git("switch", "-q", "-C", "result", f)
    git("config", "user.name", "ForkSync Experiment")
    git("config", "user.email", "experiment@example.invalid")
    val plan = Obj("mode" -> mode, "base" -> b, "fork" -> f, "target" -> t, "goal" -> goal)
    attachment.foreach { content =>
      val file = lab.resolve(".opencode").resolve(skillPath)
      Files.createDirectories(file.getParent)
      save(file, content)
      plan("skill") = content
    }
    save(lab.resolve("plan.json"), ujson.write(plan, indent = 2))
    println(s"$mode  $lab  ${series.size} commits\n/goal $goal")

  private case class Trial(dir: Path):
    val plan = ujson.read(read(dir.resolve("plan.json")))
    val git = Git(dir.resolve("repo").toRealPath())
    val withSkill = plan("mode").str == "skill"
    val skill = dir.resolve(".opencode").resolve(skillPath)
    def body = plan("skill").str.split("\n---\n", 2).lift(1).map(_.trim).filter(_.nonEmpty)
      .getOrElse(sys.error("Missing skill body"))
    val location = "?location%5Bdirectory%5D=" + URLEncoder.encode(git.dir.toString, UTF_8).replace("+", "%20")
    val receipt = dir.resolve("session.json")
    private val isolation = dir.resolve("isolation.json")
    // With the managed service disabled each plain API call can get a new, short-lived server.
    private lazy val server = sys.env.get("FORKSYNC_OPENCODE_PORT").toList.flatMap { raw =>
      val port = raw.toIntOption.filter(p => p > 0 && p <= 65535)
        .getOrElse(sys.error("Invalid FORKSYNC_OPENCODE_PORT"))
      require(sys.env.get("OPENCODE_PASSWORD").exists(_.nonEmpty), "Set OPENCODE_PASSWORD for the local server")
      List("--server", s"http://127.0.0.1:$port")
    }
    def api(route: String, data: Option[Value] = None): String =
      val method = if data.isDefined then "POST" else "GET"
      val args = data.toList.flatMap(d => List("--data", ujson.write(d)))
      new String(exec(git.dir, Seq("opencode", "api") ++ server ++ Seq(method, "/api/" + route) ++ args), UTF_8)
    def get(route: String) = ujson.read(api(route))("data")
    def state(id: String): Value =
      def lookup() = ujson.read(api("rpc/opencode.goal/get" + location,
        Some(Obj("input" -> Obj("sessionID" -> id)))))("output")
      // Reopening an idle location can race the goal plugin. Only retry this read.
      try lookup()
      catch case e: CommandFailure if e.rpcUnavailable =>
        System.err.println("Goal plugin unavailable. Retrying the read once.")
        Thread.sleep(400)
        lookup()
    def inputs(): Unit =
      require(git.commit("refs/heads/fork") == plan("fork").str && git.commit("refs/heads/onto") == plan("target").str,
              "Input ref changed")
      require(git("symbolic-ref", "HEAD") == "refs/heads/result" && git("status", "--porcelain").isEmpty,
              "Expected a clean result branch")
      val meta = git.dir.resolve(".git")
      require(Seq("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "sequencer")
        .forall(name => !Files.exists(meta.resolve(name))), "Unfinished Git operation")
    private def inventory(route: String) =
      val response = ujson.read(api(route + location))
      require(response("location")("directory").str == git.dir.toString, "Wrong OpenCode location")
      response("data").arr
    private def registered(): Boolean =
      // Builtins can appear before the location has loaded its configured skills.
      val plugins = inventory("plugin").filter(_("id").str == "opencode.config.skill")
      if plugins.isEmpty then return false
      require(plugins.size == 1 && plugins.head("source")("type").str == "builtin" &&
        plugins.head("state")("status").str == "active", "Skill discovery plugin failed or overridden")
      val entries = inventory("skill").filter(_("id").str == skillId)
      if withSkill then
        require(read(skill) == plan("skill").str, "Changed skill. Prepare a new trial")
        entries.size == 1 && entries.head("path").str == skill.toString &&
          entries.head("content").str.trim == body
      else
        require(entries.isEmpty, "Control contaminated by the rebase skill")
        true
    def probe(): Unit =
      inputs()
      require(git.commit("HEAD") == plan("fork").str && git("remote").isEmpty, "Unexpected starting state")
      // Retry reads only while the location warms up.
      require((0 to 7).exists { i =>
        if i > 0 then Thread.sleep(400)
        registered()
      }, "Skill registry unavailable, overridden or stale")
      println(s"Location and skill registry verified for ${plan("mode").str}")

    private def session(id: String, model: Value): Value =
      val info = get(s"session/$id")
      require(info("id").str == id && info("location")("directory").str == git.dir.toString, "Unexpected session or location")
      require(info("model") == model, "Session model changed")
      info

    // Code Mode advertises nested operations in its catalog, not as separate tool sources.
    private val blockedOperation = """\btools\.(?:opencode\.session\b|skill\b|subagent\b)|\bagent(?:\.start)?\s*\(""".r
    private def codeModeClear(prompt: Value): Boolean =
      val system = prompt("system").arr
      val catalog = system.filter(_("source").str == "core/codemode")
      val agents = system.filter(_("source").str == "core/codemode-agents")
      val execute = prompt("tools").arr.filter(_("source").str == "tool/execute")
      (catalog ++ agents ++ execute).forall { part =>
        val text = part("text").str
        require(!text.isBlank && text.length == part("chars").num)
        blockedOperation.findFirstIn(text).isEmpty
      }

    private def snapshot(id: String, info: Value): Value =
      try
        val usage = get(s"experimental/session/$id/context/usage?includeText=true")
        val prompt = usage("prompt")
        def sources(key: String) = Arr.from(prompt(key).arr.map(_("source").str))
        Obj("sessionID" -> usage("sessionID"), "model" -> usage("window")("model"),
            "permissions" -> info.obj.getOrElse("permissions", ujson.Null), "source" -> prompt("source"),
            "system" -> sources("system"), "tools" -> sources("tools"), "codeModeClear" -> codeModeClear(prompt))
      catch case NonFatal(_) =>
        // CLI and JSON errors can contain the response. Never echo prompt text.
        sys.error("Live context or Code Mode evidence unavailable or malformed")

    // Check the same source relationships before dispatch and when reopening a saved snapshot.
    private def consistentCodeMode(proof: Value): Boolean =
      val system = proof("system").arr
      val catalogs = system.count(_.str == "core/codemode")
      val execute = proof("tools").arr.count(_.str == "tool/execute")
      catalogs == execute && catalogs <= 1 && system.count(_.str == "core/codemode-agents") <= catalogs

    private def isolated(proof: Value, id: String, model: Value, historical: Boolean = false): Boolean =
      proof("sessionID").str == id && proof("model") == model && proof("permissions") == restrictions &&
        proof("source").str == "live" && (historical || proof("codeModeClear").bool && consistentCodeMode(proof)) &&
        Seq("system", "tools").forall { key =>
          val parts = proof(key).arr
          parts.nonEmpty && parts.forall { part =>
            val name = part.str
            name.nonEmpty && name == name.trim && name != "core/skill-guidance" && !restricted(name.stripPrefix("tool/"))
          }
        }

    private def isolationStatus(saved: Value, info: Value): String =
      val id = saved("id").str
      val model = saved("model")
      if !saved.obj.contains("permissions") && !Files.exists(isolation) then
        if saved.obj.contains("includeText") then "unavailable" else "historical"
      else if !saved.obj.get("permissions").contains(restrictions) then "failed"
      else if !Files.exists(isolation) then "unavailable"
      else try
        val before = ujson.read(read(isolation))
        val historical = !saved.obj.contains("includeText") && !before.obj.contains("codeModeClear")
        if !historical && !saved("includeText").bool then "failed"
        else if !isolated(before, id, model, historical) || !isolated(snapshot(id, info), id, model) then "failed"
        else if historical then "historical"
        else "verified"
      catch case NonFatal(e) =>
        System.err.println(s"Isolation evidence unavailable: ${e.getMessage}")
        "unavailable"

    def start(model: String): Unit =
      require(!Files.exists(receipt) && !Files.exists(isolation), "Session already recorded. Use status, do not submit twice")
      val ref = """([^/#\s]+)/([^#\s]+)(?:#([^#\s]+))?""".r.findFirstMatchIn(model)
        .filter(_.matched == model).getOrElse(sys.error(usage))
      val selected = Obj("providerID" -> ref.group(1), "id" -> ref.group(2))
      Option(ref.group(3)).foreach(v => selected("variant") = v)
      probe()
      val data = Obj("location" -> Obj("directory" -> git.dir.toString), "model" -> selected,
                     "title" -> s"ForkSync ${plan("mode").str}", "permissions" -> restrictions)
      val info = ujson.read(api("session", Some(data)))("data")
      val id = info("id").str
      // Record the session before the only request that can start model work.
      val permissions = info.obj.getOrElse("permissions", ujson.Null)
      save(receipt, ujson.write(Obj("id" -> id, "model" -> selected, "permissions" -> permissions, "includeText" -> true)))
      println(s"Session $id saved. If interrupted, check status before taking any further action.")
      require(info("location")("directory").str == git.dir.toString &&
        selected.obj.forall((k,v) => info("model").obj.get(k).contains(v)), "Unexpected session location or model")
      require(permissions == restrictions, "OpenCode did not confirm session restrictions")
      require(state(id) == ujson.Null, "Expected a fresh native goal session")
      require(registered(), "Skill registry changed before submission")
      val proof = snapshot(id, session(id, selected))
      save(isolation, ujson.write(proof))
      require(isolated(proof, id, selected), "Missing or invalid live session isolation")
      val command = Obj("name" -> "goal", "text" -> plan("goal"))
      if withSkill then command("skills") = Arr(Obj("id" -> skillId))
      api(s"session/$id/command", Some(command))
      println("Submitted. Use status to verify admission and history to check Git.")

    // Only scan a settled transcript. Checking the session's current selection alone
    // would miss a fallback or a model switch between two status calls.
    private def field(part: Value, key: String) = part.objOpt.flatMap(_.get(key)).flatMap(_.strOpt)
    private val callStates = Set("running", "completed", "error", "interrupted")
    private case class Execution(output: Boolean = false, restrictedTool: Option[String] = None, complete: Boolean = true,
                                 llmCalls: Map[String, Int] = Map.empty, missingDetails: Boolean = false):
      private def observe(name: String): Execution =
        if restrictedTool.isEmpty && restricted(name) then copy(restrictedTool = Some(name)) else this

      // Count only recorded calls. Never copy inputs or model options into the summary.
      def tool(part: Value): Execution =
        val name = field(part, "name").getOrElse("")
        if name != "execute" then return observe(name)
        val rows = for
          state <- part.obj.get("state").flatMap(_.objOpt)
          metadata <- state.get("metadata").flatMap(_.objOpt)
          calls <- metadata.get("toolCalls").flatMap(_.arrOpt)
        yield calls
        rows match
          case None => copy(missingDetails = true)
          case Some(calls) => calls.foldLeft(this) { (run, call) =>
            val tool = field(call, "tool").getOrElse("")
            val status = field(call, "status").filter(callStates).getOrElse("unknown")
            val seen = run.observe(tool)
            val counts =
              if tool == "llm" then seen.llmCalls.updated(status, seen.llmCalls.getOrElse(status, 0) + 1)
              else seen.llmCalls
            seen.copy(llmCalls = counts, missingDetails = seen.missingDetails || tool.isBlank || status == "unknown")
          }

    private def execution(id: String, model: Value): Execution =
      val route = s"session/$id/message?type=assistant&limit=100&"
      @scala.annotation.tailrec
      def scan(query: String, seen: Set[String], prior: Execution): Execution =
        val page = ujson.read(api(route + query))
        val messages = page("data").arr
        messages.foreach { msg =>
          require(msg("type").str == "assistant" && msg("model") == model, "Unexpected assistant model")
        }
        // Every assistant message requires a content array. An empty array is valid.
        val contents = messages.flatMap(_.obj.get("content").flatMap(_.arrOpt))
        val parts = contents.flatten
        val complete = contents.size == messages.size && parts.forall { part =>
          field(part, "type") match
            case Some("tool") => field(part, "name").exists(!_.isBlank)
            case Some("text" | "reasoning") => field(part, "text").isDefined
            case _ => false
        }
        val tools = parts.iterator.filter(p => field(p, "type").contains("tool"))
        val output = prior.output || messages.exists(_.obj.get("tokens").exists(_("output").num > 0))
        val found = tools.foldLeft(prior)(_.tool(_)).copy(output = output, complete = prior.complete && complete)
        page("cursor").obj.get("next") match
          case None | Some(ujson.Null) => found
          case Some(next) =>
            require(!seen.contains(next.str), "Repeated message cursor")
            scan("cursor=" + URLEncoder.encode(next.str, UTF_8), seen + next.str, found)
      scan("order=asc", Set.empty, Execution())

    private def attached(text: String): Boolean =
      val header = s"<skill_content name=\"$skillId\">\n# Skill: $skillId\n\n"
      val wrapped = s"$header$body\n\nBase directory for this skill: ${skill.getParent}\n"
      val files = "Relative paths in this skill (e.g., scripts/, reference/) are relative to this base directory.\n" +
        "Note: file list is sampled.\n\n<skill_files>\n</skill_files>\n"
      text == body || text == wrapped + "</skill_content>" || text == wrapped + files + "</skill_content>"

    def status(): Unit =
      val saved = ujson.read(read(receipt))
      val id = saved("id").str
      val info = session(id, saved("model"))
      val isolationCheck = isolationStatus(saved, info)
      val goal = state(id)
      if goal == ujson.Null || goal("objective") != plan("goal") then
        println(ujson.write(Obj("session" -> id, "isolation" -> isolationCheck, "kickoffVerified" -> false,
          "executionVerified" -> false), indent = 2))
        sys.error("Native goal absent or changed. Inspect the recorded session. Do not resubmit")
      val kind = if withSkill then "user" else "synthetic"
      val objective = plan("goal").str.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
      val msgs = get(s"session/$id/message?type=$kind&order=asc&limit=1").arr
      val evidence = msgs.headOption.exists { msg =>
        val text = msg("text").str
        val tag = "<untrusted_objective>"
        val matches = text == objective ||
          (text.indexOf(tag) == text.lastIndexOf(tag) && text.contains(s"$tag\n$objective\n</untrusted_objective>"))
        msg("type").str == kind && matches &&
        msg("metadata")("source").str == "goal" && msg("metadata")("goalID") == goal("id") && (if withSkill then
          val skills = msg("skills").arr
          skills.size == 1 && skills.head("id").str == skillId && attached(skills.head("text").str)
        else !msg.obj.contains("skills"))
      }
      // A background tool can start another turn after an earlier idle event.
      val idle = info.obj.get("time").flatMap(_.objOpt).exists { time =>
        time.get("idle").flatMap(_.numOpt).exists(end => time.get("busy").forall(_.num <= end))
      }
      val settled = idle && goal("status").str != "active"
      val run = if settled then execution(id, saved("model")) else Execution()
      val check =
        if run.restrictedTool.isDefined && isolationCheck != "historical" then "failed"
        else if !run.complete && isolationCheck == "verified" then "unavailable"
        else isolationCheck
      val out = Obj("session" -> id, "isolation" -> check, "goal" -> goal("id"), "mode" -> plan("mode"), "status" -> goal("status"),
        "rounds" -> goal("rounds"), "idle" -> idle, "kickoffVerified" -> evidence,
        "executionScope" -> "sessionAssistantMessages", "executionVerified" -> (run.complete && run.output))
      if settled then
        out("observedLlmCalls") = Obj.from(run.llmCalls.map((status, n) => status -> ujson.Num(n)))
        out("executeDetailsMissing") = run.missingDetails
        if run.llmCalls.nonEmpty then out("llmModelVerified") = false
      run.restrictedTool.foreach(name => out("restrictedTool") = name)
      Seq("model","cost","tokens","outcome").foreach(k => info.obj.get(k).foreach(v => out(k) = v))
      goal.obj.get("reason").foreach(v => out("reason") = v)
      println(ujson.write(out, indent = 2))
      require(run.complete, "Missing or malformed assistant content. Transcript incomplete")
      require(check == "verified" || check == "historical", s"Session isolation $check")
      require(evidence, "Kickoff pending or mismatched. Inspect the existing session")
      require(!settled || run.output, "No assistant output on the selected model")

    def history(): Unit =
      inputs()
      val t = plan("target").str
      val h = git.commit("HEAD")
      val old = git.series(plan("base").str, plan("fork").str)
      val fresh = git.series(t, h)
      require(fresh.size == old.size && fresh.headOption.exists(s => git.commit(s + "^") == t),
              "Wrong first parent or commit count")
      old.zip(fresh).foreach { (a,b) =>
        require(git.identity(a) == git.identity(b), s"Author or message changed: $a -> $b")
      }
      println(s"History matches at $h. Behavior still requires independent checks.")

  def main(args: Array[String]): Unit =
    def trial(d: String) = Trial(Path.of(d).toRealPath())
    try args.toList match
      case List("prepare", d, s, f, t, mode) => prepare(d, s, f, t, mode)
      case List("probe", d) => trial(d).probe()
      case List("start", d, model) => trial(d).start(model)
      case List("status", d) => trial(d).status()
      case List("history", d) => trial(d).history()
      case List("--help") => println(usage)
      case _ => sys.error(usage)
    catch case NonFatal(e) =>
      System.err.println(e.getMessage)
      sys.exit(1)
