package forksync

import java.nio.file.{Files,Path}
import zio.json.*
import zio.json.ast.Json.*
import DraftIO.*
import JournalJson.*

/** Native command evidence, never a request to execute a report string.
  * Only literal direct commands selected by the operator receive a grant.
  */
final case class Focused(command: String, workdir: String, output: String, exit: Option[Int],
    complete: Boolean, assistant: String, call: String, durationMs: Option[Long] = None) derives JsonCodec:
  def success = complete && exit.contains(0) && !Focused.planOnly(command)
  def fact: Obj = Obj("command" -> Str(command),"workdir" -> Str(workdir),"output" -> Str(output),
    "exit_code" -> exit.map(Num(_)).getOrElse(Null),"exit_scope" -> Str("shell"),
    "child_exit_code" -> Null,"source_at_command" -> Null,"success" -> Bool(success))

object Focused:
  private val word = """[a-zA-Z0-9_./:@+-]+""".r
  private def direct(s: String) = s.split(" ",-1).toList
  private def safe(s: String) =
    val words = direct(s)
    words.forall(w => word.matches(w) && !w.startsWith("/") && !w.split("/").exists(
      part => part.startsWith(".") || part == "node_modules")) && (words match
      case "grep" :: tail => tail.nonEmpty
      case "python3" :: path :: _ => !path.startsWith("-") && path.endsWith(".py") && path.split("/").last != "n.py"
      case _ => false)

  private val prefix = "/usr/bin/env -i -C "
  def recipe(cmd: String) = cmd.startsWith(prefix)
  def planOnly(cmd: String) = recipe(cmd) && cmd.endsWith("/n.py --quick")

  def bindings(env: Map[String,String]): List[String] = env.toList.sorted.map((k,v) => k + "=" + v)
  private def launcher(checkout: String,python: String) = List(python,Path.of(checkout,Invocation.locator,"n.py").toString)

  // Only the approved recipe can supply the public executable paths.
  // The cwd, interpreter, protected script and every argument stay literal.
  def bind(commands: List[String], env: Map[String,String], paths: Map[String,String]): List[String] =
    val before = settings(env).mkString(" "," "," ")
    val after = settings(env ++ paths).mkString(" "," "," ")
    commands.map(cmd => if recipe(cmd) then cmd.replace(before,after) else cmd)

  private def settings(env: Map[String,String]) =
    val values = bindings(env)
    if !values.forall(_.matches("[A-Z0-9_]+=[a-zA-Z0-9_./:@+-]*")) then
      reject("DIRECTED_SETTINGS_INVALID","focused recipe needs literal paths without whitespace or shell syntax")
    values

  // Abbreviate only the exact shared arguments. The approved strings remain
  // the source of the displayed cwd, argument order and native permissions.
  def describe(commands: List[String],checkout: String,python: String,env: Map[String,String]): String =
    if commands.isEmpty then "No shell commands."
    else
      val run = launcher(checkout,python)
      val shared = (bindings(env) ++ run).mkString(" "," "," ")
      val lines = commands.map(cmd => if recipe(cmd) then cmd.replace(shared," [F0] ") else cmd)
      val key = if lines == commands then "" else
        "\n    [F0] stands for the environment below followed by " + run.mkString(" ")
      "Only these foreground commands at checkout root" + lines.mkString("\n    ","\n    ","") + key

  def verifyDirectories(commands: List[String]): Unit =
    commands.filter(recipe).foreach { cmd =>
      val dir = Path.of(cmd.stripPrefix(prefix).takeWhile(_ != ' '))
      if !Files.isDirectory(dir) || dir.toRealPath() != dir then
        reject("DIRECTED_AUTHORITY_CHANGED","the approved focused working directory is missing or redirected")
    }

  // Freeze cwd, tool paths, clean environment, interpreter and F0 recipe
  // into one exact native permission. No evaluation of a model's argv.
  @jsonNoExtraFields final case class Check(workdir: String,argv: List[String]) derives JsonDecoder
  def native(raw: String,checkout: String,python: String,env: Map[String,String],
             optional: Set[Check] = Set.empty): List[String] =
    def invalid = reject("DIRECTED_SETTINGS_INVALID","expected an approved literal recipe check in an existing checkout directory")
    def relative(path: String) = word.matches(path) && !path.startsWith("-") &&
      path.split("/",-1).forall(s => s.nonEmpty && !s.startsWith(".") && s != "node_modules")
    val variables = settings(env)
    if !List(checkout,python).forall(s => word.matches(s) && Path.of(s).isAbsolute) then
      reject("DIRECTED_SETTINGS_INVALID","focused recipe needs absolute literal paths and a PATH without whitespace or shell syntax")
    val items = raw.fromJson[List[Check]].getOrElse(invalid)
    if items.distinct != items then invalid
    items.map { item =>
      if item.workdir != "." && !relative(item.workdir) then invalid
      val dir = Path.of(checkout).resolve(item.workdir).normalize()
      if !Files.isDirectory(dir) || dir.toRealPath() != dir then invalid
      item.argv match
        case args if optional(item) && args.nonEmpty && args.forall(word.matches) => ()
        case List("--quick") => ()
        case ("--quick" | "--extended") :: tail => tail match
          case List("node","--version") | List("bun","--version") => ()
          case "bun" :: "run" :: ("test" | "typecheck") :: paths if paths.forall(relative) => ()
          case "cargo" :: "test" :: filters if filters.forall(relative) => ()
          case _ => invalid
        case _ => invalid
      prefix + (List(dir.toString) ++ variables ++ launcher(checkout,python) ++ item.argv).mkString(" ")
    }

  def approve(value: String): List[String] =
    value.fromJson[List[String]].toOption.filter(xs => xs.distinct == xs && xs.forall(safe)).getOrElse(
      reject("DIRECTED_SETTINGS_INVALID","FORKSYNC_FOCUSED_COMMANDS requires a JSON list of literal grep or python3 script checks"))

  def backgrounded(state: Obj): Boolean =
    state.field("metadata").asObject.exists(m => m.field("status") == Str("running") || m.field("shellID") != Null) ||
      state.field("input").asObject.exists(_.field("background") == Bool(true))

  private def approved(p: DraftPlan,command: String,dir: String) =
    p.effectiveDelivery.exists(_.focused.contains(command)) && root(p.checkout,dir)

  // Native interruption can retain a shell ID on a failed foreground call.
  // It never supplies a result. Session, job and process release are still
  // required before checkpointing any earlier authenticated edits.
  def interruptedForeground(p: DraftPlan,state: Obj,attempt: Focused): Boolean =
    state.field("status") == Str("error") && approved(p,attempt.command,attempt.workdir) &&
      state.obj("input").get("background").forall(_ == Bool(false)) &&
      state.field("metadata").asObject.exists(m => m.field("interrupted") == Bool(true) &&
        m.field("shellID").asString.exists(_.nonEmpty) && m.field("status") == Null && m.field("timeout") != Bool(true))

  def read(p: DraftPlan,assistant: String,part: Obj): Focused =
    val state = part.obj("state")
    val input = state.obj("input")
    val command = input.text("command")
    val dir = input.get("workdir").map(_.asString.getOrElse(throw InvalidEvidence("workdir"))).getOrElse(".")
    val ok = state.field("status") == Str("completed")
    if ok && !approved(p,command,dir) then
      reject("AUTH_ATTRIBUTION_AMBIGUOUS","unapproved native command or work directory")
    val meta = state.field("metadata").asObject.getOrElse(Obj.empty)
    val content = state.field("content").asArray.toList.flatMap(_.toList)
    val texts = content.flatMap(_.asObject.filter(_.field("type") == Str("text")).flatMap(_.field("text").asString))
    val exit = meta.field("exit").asNumber.map(_.value).filter(n => n.scale == 0 && n.precision <= 9).map(_.intValue)
    val complete = ok && meta.field("status") == Str("completed") && meta.field("truncated") == Bool(false) &&
      !List("signal","error","pid","killed").exists(k => meta.field(k) != Null) &&
      meta.field("timeout") != Bool(true) && !backgrounded(state) && texts.size == 1 && content.size == 1
    Focused(command,if ok then "." else dir,texts.mkString,exit,complete,assistant,part.text("id"),
      if complete && p.delivery.exists(_.execution.isDefined) then Timing.duration(part) else None)

  private def root(base: String,dir: String): Boolean =
    val prefix = Path.of(base)
    dir.nonEmpty && !dir.contains('\u0000') && prefix.resolve(dir).normalize() == prefix && !dir.split("/").contains("..")

  // Quotations around an individual literal do not change its argv entry.
  // Expansions, shell syntax and aliases never match.
  def matches(check: Obj,op: Obj,checkout: String): Boolean =
    val args = op.field("command").asString.toList.flatMap(_.strip().split("[ \t]+").toList).map { arg =>
      if arg.length >= 2 && "'\"".contains(arg.head) && arg.head == arg.last then arg.tail.init else arg
    }
    root(checkout,op.get("workdir").fold(".")(_.asString.getOrElse(""))) &&
      args.forall(a => word.matches(a) || recipe(check.text("command")) && a.matches("[A-Z0-9_]+=[a-zA-Z0-9_./:@+-]*")) &&
      args == direct(check.text("command")) && root(checkout,check.text("workdir"))
