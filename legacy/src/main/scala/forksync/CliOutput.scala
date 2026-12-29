package forksync

import zio.json.ast.Json
import Json.*
import JournalJson.*

final case class CliOutput(code: Int, stdout: Option[String], stderr: List[String])

object CliOutput:
  def line(text: String): CliOutput = CliOutput(0, Some(text), Nil)
  def error(text: String, code: Int = 2): CliOutput = CliOutput(code, None, List(text))

  def status(result: Status, json: Boolean, checkout: Option[String]): CliOutput =
    val report = result.report
    val payload = if report.field("status") == Str("active") then
      report.updated("status" -> Str("partial"), "batch_status" -> Str("active"))
    else report
    val disk = result.disk
    if json then
      val full = payload.updated("disk" -> disk.fields, "detail" -> Str(payload.text("detail") + " | " + disk.description))
      emit(full, true, 0, Nil)
    else if payload.field("writer") == Str(DraftPlan.writer) then
      emit(payload, false, 0, List("Next: " + payload.text("next_action")))
    else
      val space = if disk.state == "ok" then "disk ok" else disk.description
      val summary = headline(payload) + " | " + space
      emit(payload.add("detail", Str(summary)), false, 0, diagnostics(payload, checkout))

  private def headline(p: Obj): String =
    if p.contains("retirement_reason") && p.field("status") == Str("hold") then "retirement pending"
    else if !p.contains("batch_id") || p.contains("retirement_reason") then p.text("detail")
    else
      val activity = p.obj("activity")
      val hold = p.field("status") == Str("hold")
      val parts = List.newBuilder[String]
      if p.field("status") == Str("accepted") && p.field("operation") == Str("done") then
        parts += p.text("destination_branch") + p.field("destination_tip").asString.fold("")(tip => " at " + tip.take(12))
      else
        parts += (if p.field("operation") == Str("return_checkout") then "checkout return pending"
          else p.text("operation").toUpperCase(java.util.Locale.ROOT))
        val event = StatusReport.event(activity)
        val source = activity.text("source")
        val redundant = source == "journal" && (event == "unknown" || (hold && event == "awaiting dispatch"))
        if !redundant then parts += source + ": " + event
        for checkpoint <- p.field("current_checkpoint").asObject; id <- checkpoint.field("commit").asString do
          parts += "checkpoint " + id.take(12)
      if !hold then
        val action = operatorAction(p, p.text("next_action"))
        if action != p.text("operation") then parts += action
      parts.result().mkString(" | ")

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
      case SnapshotError.Unreadable(kind) =>
        emit(Obj("status" -> Str("failed"), "detail" -> Str(s"directed state or input could not be read ($kind)")), json, 2, Nil)

  def fatal(cause: Throwable, json: Boolean): CliOutput =
    val detail = s"unexpected directed status failure (${cause.getClass.getSimpleName})"
    emit(Obj("status" -> Str("fatal"), "detail" -> Str(detail)), json, 6, Nil)

  private def emit(payload: Obj, json: Boolean, code: Int, notes: List[String]): CliOutput =
    val text = if json then render(payload.updated("command" -> Str("directed status"), "exit_code" -> Num(code)))
      else s"ForkSync: ${payload.text("status")} — ${terminal(payload.text("detail"))}"
    CliOutput(code, Some(text), notes.map(terminal))

  private val hiddenTypes = Set[Int](Character.FORMAT, Character.LINE_SEPARATOR, Character.PARAGRAPH_SEPARATOR,
    Character.SURROGATE, Character.PRIVATE_USE, Character.UNASSIGNED)

  private[forksync] def terminal(value: String): String =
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

  private def evidencePath(record: Obj, key: String): Option[String] =
    record.field(key).asObject.flatMap(_.field("path").asString)

  private def diagnostics(p: Obj, checkout: Option[String]): List[String] =
    val lines = List.newBuilder[String]
    val blocker = p.field("blocker").asObject
    val rejections = p.field("rejections").asArray.toList.flatten.flatMap(_.asObject)
    if p.text("status") == "hold" then
      for b <- blocker do
        val code = b.text("code")
        val reason = b.field("message").asString.filter(_ => p.contains("batch_id"))
        lines += code + reason.fold("")(" — " + _)
        for release <- b.field("release").asObject do
          val entries = List("work", "runtime", "validation", "reason").flatMap { key =>
            release.field(key).asString.filterNot(v => key == "reason" && v == code).map(v => s"$key $v")
          }
          if entries.nonEmpty then lines += "Last recorded: " + entries.mkString(", ")
      if p.contains("batch_id") then lines ++= holdNotes(p, blocker, rejections.lastOption)
      for receipt <- p.field("last_validation").asObject if receipt.field("execution_complete") != Bool(true) ||
          receipt.field("exit_code") != Num(0) || receipt.field("writers_reconciled") != Bool(true) do
        lines ++= receiptNotes(receipt)
      for activity <- p.field("activity").asObject; path <- activity.get("stderr_path") do
        lines += "Pending validation stderr: " + quoted(path)
      for report <- p.field("implementation_hold").asObject do
        lines += "IMPLEMENT reported (not independently verified):"
        val blockers = report.required("reported_blockers").asArray.getOrElse(throw InvalidEvidence("reported blockers"))
        blockers.take(3).foreach(b => lines += "  - " + bounded(b))
        if blockers.size > 3 then lines += "  More reported blockers in the retained report."
        evidencePath(report, "report").foreach(path => lines += "IMPLEMENT report: " + quoted(Str(path)))
      for next <- p.field("next_action").asString if p.contains("batch_id") || !p.text("detail").endsWith(next) do
        lines += "Next: " + operatorAction(p, next)
      if p.contains("batch_id") then
        val target = checkout.filterNot(_ == ".").fold("")(path => s" --checkout ${Rejections.quote(path)}")
        lines += s"Details: forksync-scala status$target --json"
    if blocker.isEmpty then
      for r <- rejections.headOption do
        val report = evidencePath(r, "report").fold("")(path => s" | report $path")
        lines += s"First rejection ${r.text("code")} | ${r.text("message")}$report | full history in status --json"
    lines.result()

  // Keep historical commands and paths intact, including any stop reconciliation suffix.
  private def operatorAction(p: Obj, next: String): String =
    val old = "keep the checkout exclusive and check directed status and "
    if p.field("blocker") == Null && p.field("pending_effect") != Null && p.field("operation") == Str(next) then
      "observe or reconcile the pending effect before resuming"
    else if next.startsWith(old) then "Keep the checkout exclusive. Check " + next.stripPrefix(old)
    else next

  private def holdNotes(p: Obj, blocker: Option[Obj], rejection: Option[Obj]): List[String] =
    val lines = List.newBuilder[String]
    val pending = p.field("pending_effect")
    if blocker.exists(_.field("code") == Str("DIRECTED_ADMISSION_CONFLICT")) then
      lines += "The original writer check does not authorize this turn. A later idle session cannot repair it."
    pending.asObject.flatMap(_.field("sent").asBoolean).foreach { sent =>
      lines += (if sent then "Prompt possibly sent. Resume checks it without resending. Later turns can incur costs."
        else "Prompt not sent. One turn is reserved. Resuming after release may incur costs.")
    }
    for r <- rejection do
      val message = if blocker.exists(_.field("message") == r.field("message")) then "" else " | " + quoted(r.field("message"))
      lines += s"Last rejected ${r.text("role").toUpperCase(java.util.Locale.ROOT)} ${r.text("purpose")}$message | ${r.text("eligibility")}"
      if r.text("role") == "accept" && r.field("reported_objections").asArray.exists(_.nonEmpty) then
        lines += "  ACCEPT reported " + quoted(r.field("reported_objections")).take(800)
    lines.result()

  private def receiptNotes(receipt: Obj): List[String] =
    val lines = List.newBuilder[String]
    lines += s"Last validation receipt: exit=${display(receipt.field("exit_code"))}, complete=${display(receipt.field("execution_complete"))}, " +
      s"writers reconciled in receipt=${display(receipt.get("writers_reconciled").getOrElse(Str("unknown")))}"
    receipt.field("gaps").asArray.foreach(_.take(4).foreach(g => lines += "  - " + bounded(g)))
    for key <- List("stderr", "stdout", "archive"); ref <- receipt.field(key).asObject; path <- ref.get("path") do
      lines += s"  $key: " + quoted(path)
    lines.result()
