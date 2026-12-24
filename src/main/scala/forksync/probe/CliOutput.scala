package forksync.probe

import zio.json.ast.Json
import Json.*
import JournalJson.*

final case class CliOutput(code: Int, stdout: Option[String], stderr: List[String])

object CliOutput:
  def line(text: String): CliOutput = CliOutput(0, Some(text), Nil)
  def error(text: String, code: Int = 2): CliOutput = CliOutput(code, None, List(text))

  def selfCheck(result: CheckResult): CliOutput =
    val runtime = if System.getProperty("org.graalvm.nativeimage.imagecode", "jvm") == "runtime" then "native" else "jvm"
    line(render(Obj("runtime" -> Str(runtime), "head" -> Str(result.head), "sqlite" -> Str("ok"), "pty" -> Str("ok"),
      "signal" -> Str("SIGINT"), "child_exit" -> Num(result.childExit)), compact = true, sorted = false))

  def status(result: Status, json: Boolean): CliOutput =
    val report = result.report
    val payload = if report.field("status") == Str("active") then
      report.updated("status" -> Str("partial"), "batch_status" -> Str("active"))
    else report
    val notes = if json then Nil else diagnostics(payload, result.checkout)
    emit(payload, json, 0, notes)

  def failure(error: GitError | SnapshotError, json: Boolean): CliOutput =
    def diagnostic(problem: Diagnostic, stage: String): CliOutput =
      val action = problem.action.map(Str(_))
      val fields = Obj("code" -> Str(problem.code), "stage" -> Str(stage), "message" -> Str(problem.message))
      val reason = action.fold(fields)(value => fields.add("next_action", value))
      val payload = Obj("diagnostics" -> Arr(reason), "detail" -> Str(problem.message))
      val notes = problem.action.toList.map("Next: " + _)
      if problem.security then emit(payload.add("status", Str("security_failure")), json, 5, notes)
      else emit(payload.updated("status" -> Str("hold"), "blocker" -> reason, "next_action" -> action.getOrElse(Null)), json, 3, notes)
    error match
      case GitError(d) => diagnostic(d, if d.code.startsWith("GIT_") then "git" else "directed")
      case SnapshotError.Hold(d) => diagnostic(d, "directed")
      case SnapshotError.Unexpected(cause) =>
        val detail = s"unexpected directed status failure (${cause.getClass.getSimpleName})"
        emit(Obj("status" -> Str("fatal"), "detail" -> Str(detail)), json, 6, Nil)
      case SnapshotError.Unreadable(kind) =>
        emit(Obj("status" -> Str("failed"), "detail" -> Str(s"directed state or input could not be read ($kind)")), json, 2, Nil)

  private def emit(payload: Obj, json: Boolean, code: Int, notes: List[String]): CliOutput =
    val text = if json then render(payload.updated("command" -> Str("directed status"), "exit_code" -> Num(code)))
      else s"ForkSync: ${payload.text("status")} — ${terminal(payload.text("detail"))}"
    CliOutput(code, Some(text), notes.map(terminal))

  private val hiddenTypes = Set[Int](Character.FORMAT, Character.LINE_SEPARATOR, Character.PARAGRAPH_SEPARATOR,
    Character.SURROGATE, Character.PRIVATE_USE, Character.UNASSIGNED)

  private def terminal(value: String): String =
    val output = new java.lang.StringBuilder
    value.codePoints().forEach { cp =>
      val hidden = Character.isISOControl(cp) || hiddenTypes(Character.getType(cp)) ||
        Character.isSpaceChar(cp) && cp != 32
      cp match
        case 9 => output.append("\\t")
        case 10 => output.append("\\n")
        case 13 => output.append("\\r")
        case _ if !hidden => output.appendCodePoint(cp)
        case _ if cp < 256 => output.append(f"\\x$cp%02x")
        case _ if cp < 65536 => output.append(f"\\u$cp%04x")
        case _ => output.append(f"\\U$cp%08x")
    }
    output.toString

  private def display(value: Json): String = value match
    case Null => "None"
    case Bool(b) => if b then "True" else "False"
    case Str(s) => s
    case _ => render(value)

  private def quoted(value: Json): String = render(value, sorted = false)
  private def bounded(value: Json): String =
    val s = quoted(value)
    if s.length <= 800 then s else s.take(800) + " [truncated]"

  private def diagnostics(p: Obj, checkout: String): List[String] =
    val lines = List.newBuilder[String]
    val blocker = p.field("blocker").asObject
    val rejections = p.field("rejections").asArray.toList.flatten.flatMap(_.asObject)
    if p.text("status") == "hold" then
      blocker.foreach(b => lines += "Blocker: " + quoted(b.field("code")))
      if p.contains("batch_id") then
        lines ++= checkpointNotes(p, blocker, rejections.lastOption)
      for b <- blocker; release <- b.field("release").asObject do
        val entries = List("work", "runtime", "validation", "reason").filter(release.contains)
        lines += "Last recorded release: " + entries.map(k => k + "=" + quoted(release.field(k))).mkString(", ")
      p.field("last_validation").asObject.foreach(receipt => lines ++= receiptNotes(receipt))
      for activity <- p.field("activity").asObject; path <- activity.get("stderr_path") do
        lines += "Pending validation stderr: " + quoted(path)
      if p.contains("batch_id") then lines += s"Read-only status: forksync directed status --checkout ${Rejections.quote(checkout)} --json"
      for report <- p.field("implementation_hold").asObject do
        lines += "IMPLEMENT reported (not independently verified):"
        val blockers = report.required("reported_blockers").asArray.get
        blockers.take(3).foreach(b => lines += "  - " + bounded(b))
        if blockers.size > 3 then lines += "  More reported blockers in the retained report."
        lines += "IMPLEMENT report: " + quoted(report.obj("report").field("path"))
      p.field("next_action").asString.foreach(next => lines += "Next: " + next)
    if blocker.isEmpty then
      for r <- rejections.headOption do
        lines += s"First rejection ${r.text("code")} | ${r.text("message")} | report ${r.obj("report").text("path")} | full history in status --json"
    lines.result()

  private def checkpointNotes(p: Obj, blocker: Option[Obj], rejection: Option[Obj]): List[String] =
    val lines = List.newBuilder[String]
    val commit = p.field("current_checkpoint").asObject.map(_.field("commit")).getOrElse(Null)
    val pending = p.field("pending_effect")
    lines += s"Checkpoint ${display(commit)} | destination ${quoted(p.field("destination_branch"))} at ${display(p.field("destination_tip"))} | " +
      s"shaped=${display(Bool(p.field("final_candidate") != Null))} | validations=${p.obj("consumption").number("validation_runs")} | " +
      s"ACCEPT turns=${p.number("review_turns")} | pending=${quoted(pending)}"
    if blocker.exists(_.field("code") == Str("DIRECTED_ADMISSION_CONFLICT")) then
      lines += "The original writer check does not authorize this turn. A later idle session cannot repair it."
    pending.asObject.flatMap(_.field("sent").asBoolean).foreach { sent =>
      lines += (if sent then "Prompt possibly sent. Resume checks the original request without resending it. Later turns can incur costs."
        else "Prompt not sent. One turn is reserved. After release, resume may send this request and incur model costs.")
    }
    for r <- rejection do
      lines += s"Last rejected ${r.text("role").toUpperCase(java.util.Locale.ROOT)} ${r.text("purpose")} (${StatusReport.tenth(r.number("seconds").doubleValue)}s) " +
        s"${r.text("code")} | ${quoted(r.field("message"))} | ${r.text("eligibility")}"
      lines += s"  Checkpoint ${display(r.field("checkpoint"))} | new changes retained=${display(r.field("retained_change"))}"
      for key <- List("report", "observation", "export") do lines += s"  $key: " + quoted(r.obj(key).field("path"))
      if r.text("role") == "accept" && r.field("reported_objections").asArray.exists(_.nonEmpty) then
        lines += "  ACCEPT reported " + quoted(r.field("reported_objections")).take(800)
    for evidence <- p.field("pending_evidence").asObject; (name, ref) <- evidence.fields; obj <- ref.asObject do
      lines += s"  $name: " + quoted(obj.field("path"))
    lines.result()

  private def receiptNotes(receipt: Obj): List[String] =
    val lines = List.newBuilder[String]
    lines += s"Last validation receipt: exit=${display(receipt.field("exit_code"))}, complete=${display(receipt.field("execution_complete"))}, " +
      s"writers reconciled in receipt=${display(receipt.get("writers_reconciled").getOrElse(Str("unknown")))}"
    receipt.field("gaps").asArray.foreach(_.take(4).foreach(g => lines += "  - " + bounded(g)))
    for key <- List("stderr", "stdout", "archive"); ref <- receipt.field(key).asObject; path <- ref.get("path") do
      lines += s"  $key: " + quoted(path)
    lines.result()
