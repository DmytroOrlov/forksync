package forksync

import java.nio.file.Path
import zio.json.*
import zio.json.ast.Json.*
import DraftIO.*
import JournalJson.*

final case class PackageScript(workdir: String,script: String,outputs: List[String],
    signals: List[String],lanes: List[String]) derives JsonCodec:
  def command = List("bun","run",script)
  def description = command.mkString(" ") + " in " + workdir
  def approval = s"""$description
      May change
        ${outputs.mkString("\n        ")}
      Require lanes ${lanes.mkString(", ")}
      Script and first lane must report ${render(Arr(signals.map(Str(_))*))}"""

/** A package selection is a separate controller grant. No command, path,
  * tool, environment or argument is ever taken from an assistant message.
  * Older grants encode just the first (generate) script.
  */
final case class Procedure(workdir: String,inputs: Map[String,String],outputs: List[String],
    signals: List[String],lanes: List[String],script: Option[String] = None,
    additional: Option[List[PackageScript]] = None) derives JsonCodec:
  lazy val fields = parse(this.toJson)
  val first = PackageScript(workdir,script.getOrElse("generate"),outputs,signals,lanes)
  val steps = first :: additional.getOrElse(Nil)
  val allOutputs = steps.flatMap(_.outputs)
  // Only legacy approvals have an implicit command. They carried advisory
  // instructions, without the per-output edit denials or conflict check.
  def reservedOutputs = if script.isDefined then allOutputs else Nil
  private val commands = steps.map(_.description).mkString(", then ")
  def verify(tools: Set[String]): Unit =
    def path(name: String) = name.split("/",-1).forall(s => s.matches("[A-Za-z0-9._@+-]+") &&
      !Set(".","..",".git","node_modules")(s.toLowerCase(java.util.Locale.ROOT))) && !ImplementAuthority.protectedPath(name)
    val reserved = inputs.keySet ++ Set("bun.lock","script/n.py","bunfig.toml")
    val names = (allOutputs ++ reserved).map(_.toLowerCase(java.util.Locale.ROOT))
    def valid(s: PackageScript) =
      path(s.workdir) && inputs.contains(s.workdir + "/package.json") &&
        s.script.matches("[a-zA-Z0-9][a-zA-Z0-9:_-]*") && s.outputs.nonEmpty && s.outputs.forall(path) &&
        s.signals.nonEmpty && s.signals.forall(_.matches("[a-zA-Z0-9 ./_:+-]{1,120}")) &&
        s.lanes.nonEmpty && s.lanes.forall(_.matches("[a-zA-Z0-9._-]{1,100}"))
    if !inputs.contains("package.json") || !steps.forall(valid) ||
        !inputs.forall((name,hash) => path(name) && hash.matches("[a-f0-9]{64}")) || names.distinct != names ||
        names.exists(name => names.exists(_.startsWith(name + "/"))) ||
        !Procedure.requiredTools.subsetOf(tools) then Procedure.invalid()

  def description: String =
    s"""
  IMPLEMENT may request one controller operation on continue. No new shell permissions.
    Isolated committed input, private tool PATH, CI=1, actual bun.lock, ${Procedure.install.mkString(" ")} (local Bun cache)
    Run in order. Only these scripts may change their listed outputs. Checkpoint together after all succeed.
    Before the first turn require coverage of conflicts marked linguist-generated at F0.
    ${steps.map(_.approval).mkString("\n    ")}
    Pinned input SHA-256
      ${inputs.toList.sortBy(_._1).map((path,hash) => hash + "  " + path).mkString("\n      ")}
    Protected candidate script/n.py --quick with the approved interpreter, also before independent readiness. Zero tests.
    Share the public Bun and Rustfmt paths and SHA-256 values with both roles and provider. Require recorded rustfmt identity. Share up to ${Procedure.diagnosticLimit} characters of operation diagnostics with both roles and provider."""

  def instructions(reports: ReportContract): String =
    val checks = if reports == ReportContract.Handoff then
      s"""Read procedure and procedure_results for outputs, exits and diagnostics. procedure_tools gives approved paths and SHA-256 values. Execution evidence comes later. Preserve ${steps.flatMap(_.lanes).mkString(", ")} and check the actual recipe, entrypoints and coverage against F0. Use the optional plan check for a specific uncertainty about selection. It runs zero tests and cannot observe Rustfmt execution.
A complete repair with owners can proceed directly to shaping. The controller runs an automatic preflight of that exact shape before readiness and returns failures for correction. Only after independent readiness can the full profile record tools.rustfmt.path and sha256 for final review. Earlier remaining_obligations describe engineering work. Check the required effects against the frozen contract and open_findings. Preserve decisive assertions, adding them to the applicable maintained checks when missing."""
    else
      s"""Read procedure and procedure_results in batch-state.json for approved inputs, output inventory, exits, diagnostics and checkpoints. Only a verified edit or genuinely new source observation permits continuation. Request preflight early, after an edit or new observation, to diagnose any plan mismatch. It runs zero tests. Review changed entrypoints against frozen F0 and preserve coverage. Ensure the candidate recipe selects the approved RUSTFMT_BIN inside its isolated PATH and records tools.rustfmt.path and sha256. Keep ${steps.flatMap(_.lanes).mkString(", ")} and verify every stage. A shaped candidate must pass its own preflight before readiness."""
    s"""
Controller operations before readiness (never shell calls). On status continue you may add a single field "operation":"generate" for $commands, or "operation":"preflight" for the current candidate's own script/n.py --quick. No arguments. Use generate for generated conflicts after repairing inputs. Do not hand-merge generated output. The controller runs after your edits are checkpointed and the writer is released, then checkpoints verified generated bytes. Assign generated hunks to the actual feature owners in the series.
$checks"""

object Procedure:
  val requiredTools = Set("BUN_BIN","RUSTFMT_BIN")
  val diagnosticLimit = 2048
  val install = List("bun","install","--frozen-lockfile","--ignore-scripts","--offline")
  private def invalid(): Nothing = reject("DIRECTED_SETTINGS_INVALID","invalid FORKSYNC_PROCEDURE package, pinned inputs, tools, stage signals, lanes or output inventory")
  def select(raw: String,tools: Set[String]): Procedure =
    val data = try parse(raw) catch case _: InvalidEvidence => invalid()
    val selected = raw.fromJson[Procedure].getOrElse(invalid())
    if data != selected.fields then invalid()
    // Freeze the actual first command even for the old input shorthand.
    val value = selected.copy(script = Some(selected.first.script))
    value.verify(tools)
    value

enum ProcedureKind(val code: String) derives JsonCodec:
  @jsonHint("prepare") case Prepare extends ProcedureKind("prepare")
  @jsonHint("generate") case Generate extends ProcedureKind("generate")
  @jsonHint("preflight") case Preflight extends ProcedureKind("preflight")

object ProcedureKind:
  // Preparation is controller-only, once, before the first reservation.
  val requested = List(Generate,Preflight)
  def request(turn: EngineeringTurn): Option[ProcedureKind] = for
    result <- turn.result if turn.purpose == Purpose.Implement && result.report == "continue"
    name <- result.decision.flatMap(_.field("operation").asString)
    kind <- requested.find(_.code == name)
  yield kind

private[forksync] final case class ProcedureCommand(argv: List[String],cwd: Path,env: Map[String,String],label: String,
    script: Option[PackageScript] = None):
  def fields = Obj("argv" -> Arr(argv.map(Str(_))*),"cwd" -> Str(cwd.toString),
    "environment_sha256" -> Str(identityHash(Obj(env.toList.map((k,v) => k -> Str(v))*))),"label" -> Str(label))

/** A launched procedure with no observation is never run again. A verified
  * revision records the exact object bytes before any live checkout write.
  */
final case class ProcedureRun(after: Int,id: String,kind: ProcedureKind,source: Revision,
    recipe: String,lock: String,executions: List[Execution] = Nil,delta: List[FileDelta] = Nil,
    issue: Option[String] = None,revision: Option[Revision] = None,finished: Boolean = false,
    launching: Boolean = false,diagnostic: Option[String] = None,rejectedOutput: Option[String] = None,
    tools: Option[Map[String,PublicTool]] = None) derives JsonCodec:
  def workspace: Path = Path.of("/private/tmp",id)
  private[forksync] def commands(p: DraftPlan): List[ProcedureCommand] =
    val env = p.deliveryPolicy.environment
    val grant = p.deliveryPolicy.procedure.getOrElse(throw InvalidEvidence("missing package grant"))
    val home = workspace.resolve("home").toString
    val clean = env ++ Map("PATH" -> (workspace.resolve("bin").toString + ":/usr/bin:/bin"),
      "HOME" -> home,"TMPDIR" -> home,"CI" -> "1","BUN_CONFIG_NO_TELEMETRY" -> "1")
    val root = workspace.resolve("repo")
    kind match
      case ProcedureKind.Prepare => List(ProcedureRun.prepareCommand(p,id))
      case ProcedureKind.Preflight =>
        List(ProcedureCommand(List(p.engineering.interpreter.path,workspace.resolve("n.py").toString,"--quick"),
          root,clean,id + "-preflight"))
      case ProcedureKind.Generate =>
        val cache = clean.updated("BUN_INSTALL_CACHE_DIR",Path.of(env("HOME"),".bun/install/cache").toString)
        val bun = env("BUN_BIN")
        ProcedureCommand(bun :: Procedure.install.tail,root,cache,id + "-install") :: grant.steps.zipWithIndex.map { (step,i) =>
          ProcedureCommand(bun :: step.command.tail,root.resolve(step.workdir),clean,
            id + "-generate" + (if i == 0 then "" else s"-${i+1}"),Some(step))
        }
  def failed = issue.isDefined || rejectedOutput.isDefined
  def inputRejection = issue.filter(_ => finished && executions.isEmpty)
    .map(message => Diagnostic(ProcedureFiles.unverified,message))
  def passed = finished && !failed && executions.nonEmpty &&
    executions.forall(e => e.exit == 0 && e.error.isEmpty && e.released && e.before == e.after)
  def retained(p: DraftPlan,r: Revision) = f"${p.namespace}/provisional/$after%04d-generated-${r.commit}"
  def checkpoint(p: DraftPlan) = revision.filter(_ => finished).map { r =>
    Obj("checkpoint_id" -> Str(id),"batch_id" -> Str(p.id),"kind" -> Str("generate"),"seq" -> Num(after),
      "commit" -> Str(r.commit),"tree" -> Str(r.tree),"parent" -> Str(source.commit),"retained_ref" -> Str(retained(p,r)))
  }
  lazy val fields = parse(this.toJson)
  def summary = fields.add("passed",Bool(passed))
  def effect(p: DraftPlan) =
    val intent = fields.remove("finished").updated("authority_sha256" -> Str(p.hash),
      "commands" -> Arr(commands(p).map(_.fields)*))
    TurnEffect(id,kind.code,intent,Option.when(finished)(fields.add("checkpoint",checkpoint(p).getOrElse(Null))))

object ProcedureRun:
  // Always reconstruct this command from the original approval, never
  // from its own output. The controlled environment keeps Git disabled.
  private[forksync] def prepareCommand(p: DraftPlan,id: String): ProcedureCommand =
    val approved = p.delivery.getOrElse(throw InvalidEvidence("missing approval"))
    ProcedureCommand(List(p.engineering.interpreter.path,"-I","-B","-S","script/n.py","--prepare"),
      Path.of(p.checkout),approved.environment.updated("GIT_ALLOW_PROTOCOL","https"),id + "-prepare")

  // The final wrapper error may name only the child and its exit. Keep
  // the compiler's reason and location private to the operator as well.
  private[forksync] def prepareFailure(exit: Int,tail: String,log: Path): String =
    val lines = tail.linesIterator.map(_.strip()).filter(_.nonEmpty).toList
    val cause = lines.dropWhile(s => !s.startsWith("error:") && !s.startsWith("fatal:")).take(2)
    val reason = (cause ++ lines.takeRight(1)).distinct.map(_.take(350)).mkString(" ")
    s"script/n.py --prepare exited $exit. ${CliOutput.terminal(reason)} See private stderr at $log"

  def checkHistory(p: DraftPlan,d: Delivery,draft: Provisional): Unit =
    import ProcedureKind.*
    def check(ok: Boolean): Unit = if !ok then throw InvalidEvidence("procedure history")
    check(d.runs.map(_.after) == d.runs.map(_.after).distinct.sorted)
    d.runs.foreach { r =>
      val before = d.before(r.after).copy(procedures = None)
      val setup = r.kind == Prepare
      check(p.deliveryPolicy.procedure.isDefined && r.after >= 0 && r.after <= d.turns.size &&
        r.id.matches("proc-[a-f0-9]{32}") && r.source == before.anchor(draft) &&
        List(r.recipe,r.lock).forall(_.matches("[a-f0-9]{64}")) &&
        (if setup then r.after == 0 && p.deliveryPolicy.prepareInputs.isDefined && r.recipe == p.input("script/n.py").sha256
         else r.after > 0 && (before.requested.contains(r.kind) || r.kind == Preflight && before.needsPreflight)) &&
        (r.finished || d.pendingRun.contains(r)))
      check(r.tools.isDefined == (setup && r.passed))
      if setup then
        check(r.executions.size <= 1 && r.delta.isEmpty && r.rejectedOutput.isEmpty)
        check(r.tools.forall(m => Procedure.requiredTools.subsetOf(m.keySet) && m.values.forall(_.sha256.matches("[a-f0-9]{64}"))))
      check(!r.launching || !r.finished && r.revision.isEmpty && r.executions.size < r.commands(p).size)
      check(!r.finished || r.passed || r.failed && r.executions.forall(e => e.released && e.error.isEmpty && e.after == e.before))
      if r.inputRejection.isDefined then
        check(r.after == d.turns.size && r.delta.isEmpty && r.diagnostic.isEmpty && r.rejectedOutput.isEmpty)
      check(r.revision.isEmpty || r.kind == Generate && !r.failed && r.delta.nonEmpty)
      r.rejectedOutput.foreach { name =>
        check(r.finished && r.after == d.turns.size && r.commands(p).lift(r.executions.size - 1).flatMap(_.script)
          .exists(step => ProcedureFiles.unexpected(step.outputs,r.delta.filter(_.path == name)).contains(name)))
      }
      check(!r.passed || (r.delta.nonEmpty == r.revision.nonEmpty && r.executions.size == r.commands(p).size))
    }
    if p.deliveryPolicy.procedure.isDefined then
      d.turns.foreach { t =>
        if t.purpose == Purpose.Readiness then check(d.runs.exists(r =>
          r.kind == Preflight && r.after == t.number-1 && r.passed && t.dispatch.exists(_.anchor == r.source)))
        if ProcedureKind.request(t).isDefined && t.number < d.turns.size then check(d.runs.exists(_.after == t.number))
      }

  def verify(p: DraftPlan,r: ProcedureRun): Unit =
    val grant = p.deliveryPolicy.procedure.getOrElse(throw InvalidEvidence("procedure approval"))
    val outputs = r.executions.map { e =>
      ProcedureFiles.check(e.pid > 1 && e.groups.contains(e.pid) && e.before == r.source.commit,"procedure attribution")
      r.tools.foreach { tools =>
        ProcedureFiles.check(ValidationRun.preparedPaths(p,e) == tools.map((name,tool) => name -> tool.path),
          "prepared executables differ from recipe output")
      }
      output(p,e)
    }
    if r.finished || r.revision.isDefined then
      ProcedureFiles.check(r.diagnostic == outputs.lastOption.filter(_ => r.kind != ProcedureKind.Prepare).map(_.takeRight(Procedure.diagnosticLimit)),"procedure diagnostic")
    if r.revision.nonEmpty || r.passed then
      ProcedureFiles.check(ProcedureFiles.unexpected(grant.allOutputs,r.delta).isEmpty,"unexpected generated output")
      ProcedureFiles.check(r.kind == ProcedureKind.Generate || r.delta.isEmpty,"preflight modified the source")
      ProcedureFiles.check(r.executions.forall(e => e.exit == 0 && e.error.isEmpty && e.released && e.before == e.after),
        "procedure exit or release")
      if r.kind == ProcedureKind.Generate then
        ProcedureFiles.check(r.executions.size == r.commands(p).size &&
          r.executions.drop(1).zip(grant.steps).forall((e,step) => ValidationRun.stages(p,e,step)),"missing generated stages")

  def output(p: DraftPlan,e: Execution): String =
    List(e.stdout,e.stderr).map(ValidationRun.excerpt(p,_)).mkString("\n").strip()
