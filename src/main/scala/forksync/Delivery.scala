package forksync

import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files,Path}
import scala.util.Using
import zio.json.*
import zio.json.ast.Json.*
import JournalJson.*
import DraftIO.*

// Absent on older approvals. Never infer additional disclosure or change
// the prompt and replay rules from the operator's current environment.
final case class EvidencePolicy(publicFailureLogs: List[String]) derives JsonCodec

object EvidencePolicy:
  def select(raw: Option[String]): EvidencePolicy =
    val ids = raw.getOrElse("[]").fromJson[List[String]].toOption.filter(xs =>
      xs.size <= 4 && xs.distinct == xs && xs.forall(_.matches("[a-zA-Z0-9._-]{1,100}")))
    EvidencePolicy(ids.getOrElse(reject("DIRECTED_SETTINGS_INVALID",
      "FORKSYNC_PUBLIC_FAILURE_LOGS requires a JSON list of up to four distinct public command IDs")))

// Missing on older plans. Replay their original prompt, command metadata
// and receipt format without introducing comparison authority.
final case class ExecutionPolicy(priorDurations: Map[String,Long],upstream: List[UpstreamCheck]) derives JsonCodec

final case class PublicTool(path: String,sha256: String) derives JsonCodec:
  def fields = Obj("path" -> Str(path),"sha256" -> Str(sha256))

// Only reviewed, packaged defaults for this exact frozen guide can opt a
// new delivery into setup. Never discover grants in the editable draft.
private[forksync] final case class ProjectProfile(checks: String,procedure: String,inputs: Map[String,String],
    optional: Set[Focused.Check])
private[forksync] object ProjectProfile:
  // Packaged alongside the procedure for one guide. Eligibility for explicit
  // selection never changes the default grants or any existing approval.
  private final case class Foreground(@jsonField("recipe_sha256") recipe: String,checks: List[Focused.Check]) derives JsonDecoder
  def select(p: DraftPlan): Option[ProjectProfile] =
    val guide = p.input("docs/fork/validation.md")
    def resource(name: String) = Option(getClass.getResourceAsStream(s"/projects/${guide.sha256}/$name.json"))
      .map(in => Using.resource(in)(s => String(s.readAllBytes(),UTF_8)))
    def invalid = reject("DIRECTED_SETTINGS_INVALID","incomplete packaged procedure or frozen validation guide")
    resource("procedure").map { procedure =>
      val text = String(java.util.Base64.getDecoder.decode(guide.content),UTF_8)
      val checks = text.split("```json\n",-1).toList match
        case List(_,section) if section.contains("```") => section.take(section.indexOf("```"))
        case _ => invalid
      val inputs = resource("prepare-inputs").getOrElse(invalid).fromJson[Map[String,String]].getOrElse(invalid)
      val offered = resource("foreground").toList.flatMap { raw =>
        val reviewed = raw.fromJson[Foreground].getOrElse(invalid)
        if reviewed.recipe == p.input("script/n.py").sha256 then reviewed.checks else Nil
      }
      ProjectProfile(checks,procedure,inputs,offered.toSet)
    }

/** Only this approval authorizes another dispatch or moving the destination. */
final case class DeliveryApproval(accept: String, interpreterHash: String, environment: Map[String,String],
    approvedMs: Long, maxTurns: Option[Int], maxRuns: Option[Int], activeSeconds: Option[Int],
    turnSeconds: Option[Int], predecessor: Option[String], baseline: Option[Obj],
    focused: List[String] = Nil, publicTools: Option[Map[String,String]] = None,
    evidence: Option[EvidencePolicy] = None, foregroundWaitMs: Option[Int] = None,
    execution: Option[ExecutionPolicy] = None, procedure: Option[Procedure] = None,
    sourceReader: Option[String] = None, projectChecks: Option[String] = None,
    prepareInputs: Option[Map[String,String]] = None) derives JsonCodec:
  def bind(tools: Map[String,PublicTool]): DeliveryApproval =
    val paths = tools.map((k,v) => k -> v.path)
    if prepareInputs.isEmpty || !Procedure.requiredTools.subsetOf(paths.keySet) ||
        publicTools.exists(_.exists((k,h) => !tools.get(k).contains(PublicTool(environment(k),h)))) then
      reject("DIRECTED_SETTINGS_INVALID","preparation omitted or changed an approved executable")
    copy(environment = environment ++ paths,publicTools = Some(tools.map((k,v) => k -> v.sha256)),
      focused = Focused.bind(focused,environment,paths))
  def upstream = execution.toList.flatMap(_.upstream)
  def priorDurations = execution.fold(Map.empty[String,Long])(_.priorDurations)
  def permissions(purpose: Purpose): Arr =
    if purpose == Purpose.Clarify then purpose.permissions else
      val history = sourceReader.toList.map(_ =>
        Obj("action" -> Str("git_source"),"resource" -> Str("*"),"effect" -> Str("allow")))
      val generated = if purpose != Purpose.Implement then Nil else generatedPaths.map(path =>
        Obj("action" -> Str("edit"),"resource" -> Str(path),"effect" -> Str("deny")))
      Arr((purpose.permissions.elements.toList ++ history ++ generated ++ focused.map(cmd =>
        Obj("action" -> Str("shell"),"resource" -> Str(cmd),"effect" -> Str("allow"))))*)
  def generatedPaths = procedure.toList.flatMap(_.reservedOutputs)
  // The approval may acquire public bindings from the verified setup.
  // The same identity is used for dispatch and for checking the full receipt.
  def publicTool(key: String): Option[PublicTool] = for
    hash <- publicTools.flatMap(_.get(key))
    path <- environment.get(key)
  yield PublicTool(path,hash)

  def checks(reports: ReportContract) = if focused.isEmpty then "No shell commands." else
    foregroundWaitMs.fold("")(ms =>
      s"Set the shell tool's timeout to $ms ms and leave background off. A shellID means the command is still running. Reporting before it finishes invalidates the decision. ") +
    (if reports == ReportContract.Handoff && prepareInputs.isDefined then
      "Copy the complete literal check from approved_commands in batch-state.json, including its environment. No other shell commands."
    else "Only these literal foreground checks at checkout root are approved " + render(Arr(focused.map(Str(_))*)))
  lazy val fields = parse(this.toJson)
  def verify(a: ImplementAuthority): Unit =
    if sourceReader.exists(_ != DeliveryApproval.readerHash) then
      reject("DIRECTED_AUTHORITY_CHANGED","approved Git source reader differs")
    upstream.foreach(_.verify())
    // Explicit overrides may cover only part of the toolchain. The recipe
    // must supply the entire set before bind can grant a command.
    procedure.foreach(_.verify(if prepareInputs.isDefined then Procedure.requiredTools else publicTools.getOrElse(Map.empty).keySet))
    for (name,hash) <- publicTools.toList.flatMap(_.toList) do
      val path = Path.of(environment.getOrElse(name,throw InvalidEvidence("tool path")))
      if !Files.isExecutable(path) || path.toRealPath() != path || ImplementAuthority.hash(path) != hash then
        reject("DIRECTED_AUTHORITY_CHANGED",s"approved validation executable $name differs")
    if interpreterHash != ImplementAuthority.hash(Path.of(a.interpreter.path)) || digest(accept.getBytes(UTF_8)) != DeliveryApproval.hash then
      reject("DIRECTED_AUTHORITY_CHANGED","approved interpreter or ACCEPT body differs")

object DeliveryApproval:
  val checksFile = "project-checks.md"
  val hash = "cda5fa9a40ae258550082beac0222f728663d034ecc71123bfbc9e51fc28603e"
  lazy val reader = Using.resource(Option(getClass.getResourceAsStream("/git-source.mjs")).getOrElse(
    reject("DIRECTED_INSTRUCTION_MISSING","missing private Git source reader")))(in => String(in.readAllBytes(),UTF_8))
  lazy val readerHash = digest(reader.getBytes(UTF_8))
  def toolPaths(raw: String,checkout: String): Map[String,String] =
    def invalid = reject("DIRECTED_SETTINGS_INVALID","expected public *_BIN names and absolute executable paths outside the checkout")
    val entries = try parse(raw).fields.toList catch case _: InvalidEvidence => invalid
    entries.map { (name,item) =>
      val path = Path.of(item.asString.getOrElse(invalid))
      if !name.matches("[A-Z][A-Z0-9_]*_BIN") || !path.isAbsolute || !Files.isRegularFile(path) || !Files.isExecutable(path) then invalid
      val real = path.toRealPath()
      if real.startsWith(Path.of(checkout)) then invalid
      name -> real.toString
    }.toMap
  def select(a: ImplementAuthority, prior: Option[Preparation],plan: DraftPlan): DeliveryApproval =
    val body = Using.resource(Option(getClass.getResourceAsStream("/accept-v8.md")).getOrElse(
      reject("DIRECTED_INSTRUCTION_MISSING","missing packaged ACCEPT v8")))(in => String(in.readAllBytes(),UTF_8))
    def cap(key: String, previous: Option[Int]) = sys.env.get(key).map(v =>
      v.toIntOption.filter(_ > 0).getOrElse(reject("DIRECTED_SETTINGS_INVALID",s"$key must be positive"))).orElse(previous)
    val old = prior.flatMap(_.plan.delivery)
    val profile = ProjectProfile.select(plan)
    val tools = sys.env.get("FORKSYNC_TOOL_PATHS").map(toolPaths(_,plan.checkout))
    val procedure = profile match
      case Some(selected) =>
        val grant = Procedure.select(selected.procedure,Procedure.requiredTools)
        if sys.env.get("FORKSYNC_PROCEDURE").exists(Procedure.select(_,Procedure.requiredTools) != grant) then
          reject("DIRECTED_SETTINGS_INVALID","configured procedure differs from the packaged preparation grant")
        Some(grant)
      case None => sys.env.get("FORKSYNC_PROCEDURE").map(Procedure.select(_,tools.getOrElse(Map.empty).keySet))
    val home = profile.fold(a.profile("HOME").path)(_ => Path.of(a.profile("XDG_CACHE_HOME").path,"forksync").toString)
    val path = profile.fold(sys.env.getOrElse("PATH","/usr/bin:/bin"))(_ => "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin")
    val env = Map("HOME" -> home, "PATH" -> path,
      "LANG" -> "C.UTF-8","PYTHONDONTWRITEBYTECODE" -> "1","GIT_CONFIG_GLOBAL" -> "/dev/null",
      "GIT_CONFIG_NOSYSTEM" -> "1","GIT_ALLOW_PROTOCOL" -> "", "GIT_NO_LAZY_FETCH" -> "1","GIT_OPTIONAL_LOCKS" -> "0") ++ tools.getOrElse(Map.empty)
    val requested = sys.env.get("FORKSYNC_RECIPE_CHECKS")
    val optional = requested.flatMap(_ => profile).fold(Set.empty[Focused.Check])(_.optional)
    val checks = sys.env.get("FORKSYNC_FOCUSED_COMMANDS").fold(old.toList.flatMap(_.focused).filterNot(Focused.recipe))(
      Focused.approve) ++ requested.orElse(profile.map(_.checks)).toList.flatMap(
        Focused.native(_,plan.checkout,a.interpreter.path,env,optional))
    val evidence = EvidencePolicy.select(sys.env.get("FORKSYNC_PUBLIC_FAILURE_LOGS"))
    val approval = DeliveryApproval(body,ImplementAuthority.hash(Path.of(a.interpreter.path)),env,System.currentTimeMillis(),
      cap("FORKSYNC_MAX_MODEL_TURNS",old.flatMap(_.maxTurns)).orElse(Some(16)),
      if profile.isDefined then Some(1) else cap("FORKSYNC_MAX_VALIDATION_RUNS",old.flatMap(_.maxRuns)).orElse(Some(2)),
      cap("FORKSYNC_ACTIVE_SECONDS",old.flatMap(_.activeSeconds)).orElse(Some(18000)),Some(a.turnSeconds),
      prior.map(_.plan.id),prior.flatMap(_.delivery.baseline),
      checks,tools.map(_.map((k,v) => k -> ImplementAuthority.hash(Path.of(v)))),
      Some(evidence),
      // OpenCode promotes a foreground command to a job after the wait.
      // Freeze its maximum foreground wait in new prompts only.
      Option.when(checks.nonEmpty)(600000),
      Some(ExecutionPolicy(prior.fold(Map.empty[String,Long])(s => Timing.completed(s.plan,s.delivery)),
        sys.env.get("FORKSYNC_UPSTREAM_CHECKS").toList.flatMap(UpstreamCheck.select(_,plan.checkout,evidence.publicFailureLogs)))),
      procedure,
      Some(readerHash),sys.env.get("FORKSYNC_PROJECT_CHECKS"),profile.map(_.inputs))
    approval.verify(a)
    approval

// Only a durably stopped controller with released writers may pause the
// active-time charge. Unobserved gaps after a crash count conservatively.
final case class ActiveTime(spentMs: Long, sinceMs: Option[Long], clockLost: Option[Boolean] = None,
    startedMs: Option[Long] = None, pausedMs: Option[Long] = None) derives JsonCodec:
  def measure(running: Boolean, now: Long = System.currentTimeMillis()): ActiveTime =
    // A bad clock must inhibit spending, including after another restart,
    // without preventing the writer from being drained or a stop recorded.
    val elapsed = sinceMs.fold(0L)(now - _)
    val lost = clockLost.contains(true) || spentMs < 0 || sinceMs.exists(at => at < 0 || at > now) ||
      elapsed < 0 || elapsed > Long.MaxValue - spentMs
    ActiveTime(if lost then spentMs else spentMs + elapsed,Option.when(running)(now),Option.when(lost)(true),
      startedMs,Option.when(!running && startedMs.isDefined)(now))

enum Purpose(val label: String) derives JsonCodec:
  case Implement extends Purpose("implement")
  case Clarify extends Purpose("clarification")
  case Readiness extends Purpose("readiness")
  @jsonHint("comparison") case Compare extends Purpose("comparison")
  case Final extends Purpose("final")
  case Followup extends Purpose("final_followup")
  def review = this == Compare || this == Readiness || this == Final || this == Followup
  def role = if review then "accept" else "implement"
  def permissions = this match
    case Implement => ImplementAuthority.permissions
    case Clarify => Arr(ImplementAuthority.permissions.elements.head)
    case _ => Arr(ImplementAuthority.permissions.elements.filterNot(_.asObject.exists(_.field("action") == Str("edit"))))

final case class Dispatch(number: Int, purpose: Purpose, anchor: Revision, manifest: Obj) derives JsonCodec:
  lazy val hash = identityHash(manifest)
  def ref = "R" + hash.take(12)
  lazy val fields = parse(this.toJson)

final case class Recipe(blob: String, sha256: String, argv: List[String], env: Map[String,String], timeout: Int) derives JsonCodec:
  lazy val fields = parse(this.toJson).updated("recipe" -> Str("script/n.py"), "command" -> Str(argv.map(Rejections.quote).mkString(" ")))

final case class Candidate(commits: List[Revision], parent: String, recipe: Recipe, knowledge: Map[String,String]) derives JsonCodec:
  def tip = commits.lastOption.getOrElse(throw InvalidEvidence("empty candidate series"))
  def fields = Obj("commit" -> Str(tip.commit),"parent" -> Str(parent),"tree" -> Str(tip.tree),
    "series" -> Arr(commits.map(r => Str(r.commit))*),"recipe" -> recipe.fields)
  def retained(p: DraftPlan) = p.namespace + "/shaped/" + tip.commit

final case class Shape(after: Int, anchor: Revision, owners: Obj, candidate: Option[Candidate] = None,
    issue: Option[String] = None, adopted: Boolean = false) derives JsonCodec:
  def finished = adopted || issue.isDefined
  def effect(p: DraftPlan) =
    val intent = parse(this.toJson).remove("adopted").remove("issue").add("authority_sha256",Str(p.hash))
    TurnEffect(p.id + "-shape-" + after,"shape",intent,issue.map(e => Obj("issue" -> Str(e))).orElse(candidate.filter(_ => adopted).map(_.fields)))

enum ValidationPhase(val code: String) derives JsonCodec:
  @jsonHint("preparing") case preparing extends ValidationPhase("preparing")
  @jsonHint("launch_possible") case launch_possible extends ValidationPhase("launch_possible")
  @jsonHint("observed") case observed extends ValidationPhase("observed")
  @jsonHint("linked") case linked extends ValidationPhase("linked")

final case class Validation(after: Int, id: String, candidate: Candidate, readiness: String,
    phase: ValidationPhase = ValidationPhase.preparing, pid: Option[Int] = None,
    observation: Option[Execution] = None, receipt: Option[Obj] = None, output: Option[String] = None,
    startedMs: Option[Long] = None) derives JsonCodec:
  def charged = phase != ValidationPhase.preparing
  def summary = receipt.map(r => r.select("receipt_id","commit","tree","parent","exit_code","execution_complete",
    "cleanup_verified","archive_sha256","recipe_sha256","guide_sha256","observed_ms").add("receipt_sha256",Str(identityHash(r))))
  def complete = receipt.exists(r => r.field("execution_complete") == Bool(true) && r.field("cleanup_verified") == Bool(true))
  def green = complete && receipt.exists(_.field("exit_code") == Num(0))
  def targets = receipt.toList.flatMap(_.field("compare_lanes").asArray.toList.flatMap(_.toList.flatMap(_.asString)))
  def failedLanes = if green || !complete then Nil else receipt.toList.flatMap(_.records("commands"))
    .filter(c => c.field("ok") != Bool(true) || c.field("test_ok") != Bool(true)).map(_.text("id"))
  def effect(p: DraftPlan) = TurnEffect(id,"validation",
    parse(this.toJson).remove("receipt").add("authority_sha256",Str(p.hash)), receipt)

final case class Execution(exit: Int, error: Option[String], pid: Int, groups: List[Int], released: Boolean,
    stdout: String, stderr: String, archive: Option[String], before: String, after: String, observedMs: Long,
    durationMs: Option[Long] = None) derives JsonCodec

final case class Promotion(gate: Obj, acceptedMs: Option[Long] = None, returned: Boolean = false) derives JsonCodec:
  def effects(p: DraftPlan) =
    val intent = Obj("old" -> Str(p.fork),"new" -> gate.required("tip"),"branch" -> Str(p.destination),
      "gate" -> gate,"gate_sha256" -> Str(identityHash(gate)))
    TurnEffect(p.id + "-promotion","promotion",intent,acceptedMs.map(ms =>
      Obj("tip" -> gate.required("tip"),"accepted_ms" -> Num(ms)))) :: acceptedMs.toList.map { _ =>
      TurnEffect(p.id + "-return","return_checkout",intent.select("branch","new"), Option.when(returned)(Obj("returned" -> Bool(true))))
    }

final case class Delivery(turns: List[EngineeringTurn] = Nil, shapes: List[Shape] = Nil,
    validations: List[Validation] = Nil, promotion: Option[Promotion] = None,
    comparisons: Option[List[Comparison]] = None, returns: Option[List[ReviewReturn]] = None, procedures: Option[List[ProcedureRun]] = None) derives JsonCodec:
  lazy val fields = parse(this.toJson)
  def accepted = promotion.exists(_.acceptedMs.nonEmpty)
  def done = promotion.exists(_.returned)
  def acceptedPair(p: DraftPlan): Option[Obj] = promotion.flatMap(m => m.acceptedMs.map { ms =>
    Obj("project_id" -> Str("scala"),"batch_id" -> Str(p.id),"accepted_upstream" -> Str(p.endpoint),
      "accepted_fork" -> m.gate.required("tip"),"knowledge" -> m.gate.required("knowledge"),"updated_at" -> Num(ms))
  })
  def effects(p: DraftPlan,d: Provisional) = setup.toList.map(_.effect(p)) ++ turns.zipWithIndex.flatMap { (t,n) =>
    t.effects(p,d) ++ shapes.filter(_.after == n+1).map(_.effect(p)) ++ runs.filter(_.after == n+1).map(_.effect(p)) ++ validations.filter(_.after == n+1).map(_.effect(p)) ++
      probes.filter(_.after == n+1).map(_.effect(p)) ++ handoffs.filter(_.after == n+1).flatMap(_.effects(p))
  } ++ promotion.toList.flatMap(_.effects(p))
  def before(n: Int) = Delivery(turns.take(n),shapes.filter(_.after <= n),validations.filter(_.after <= n),
    comparisons = comparisons.map(_.filter(_.after <= n)).filter(_.nonEmpty),
    returns = returns.map(_.filter(_.after <= n)).filter(_.nonEmpty),
    procedures = procedures.map(_.filter(_.after <= n)).filter(_.nonEmpty))
  def runs = procedures.getOrElse(Nil)
  def setup = runs.find(_.kind == ProcedureKind.Prepare)
  def currentRun = runs.lastOption.filter(_.after == turns.size)
  def pendingRun = currentRun.filterNot(_.finished)
  def requested = turns.lastOption.flatMap(ProcedureKind.request).filter(_ => currentRun.isEmpty)
  def needsPreflight = operation == "readiness" && currentRun.isEmpty
  def procedureRejection = setup.flatMap(_.issue).map(reason => Diagnostic("DIRECTED_PREPARATION_FAILED",reason))
    .orElse(currentRun.flatMap(_.rejectedOutput).map(path => Diagnostic("DIRECTED_GENERATION_OUTPUT",
    "unexpected generated output " + path + ". No generated changes applied. Inspect the isolated workspace before a fresh approval")))
    .orElse(currentRun.flatMap(_.inputRejection))
  def blocked = procedureRejection
    .orElse(turns.lastOption.filter(_ => !currentRun.exists(r => r.finished && r.revision.nonEmpty)).flatMap { t =>
      Progress.blocked(turns,t,requireProgress = currentRun.exists(r => r.finished && !r.passed))
    })
  def probes = comparisons.getOrElse(Nil)
  def handoffs = returns.getOrElse(Nil)
  def handoff = handoffs.lastOption.filter(_.after == turns.size)
  def awaiting = handoff.exists(_.phase == ReviewPhase.Returned)
  def pendingComparison = probes.lastOption.filterNot(_.observation.exists(_.released))
  def missingComparison = validations.lastOption.filter(_.after == turns.size)
    .flatMap(_.targets.find(id => !probes.exists(_.check.lane == id)))
  def applicable = probes.filter(c => validations.lastOption.exists(_.targets.contains(c.check.lane)))
  def comparisonEvidence = Arr(applicable.map(_.fields)*)
  def comparable = validations.lastOption.filter { v =>
    v.complete && !v.green && candidate.contains(v.candidate) && v.targets.nonEmpty &&
      v.targets == v.failedLanes && v.targets.forall { id =>
        applicable.exists(c => c.check.lane == id && c.failed) &&
          v.receipt.flatMap(_.field("failure_excerpts").asObject).flatMap(_.field(id).asObject)
            .flatMap(_.field("tail").asString).exists(_.strip().nonEmpty)
      }
  }
  def permission = for
    v <- comparable
    returned <- handoffs.lastOption if returned.phase == ReviewPhase.Authorized && returned.after > v.after &&
      shapes.forall(_.after < returned.after)
  yield returned.scope
  def baseline = validations.lastOption.flatMap(_.summary).map { r =>
    permission.fold(r)(scope => r.updated("review_scope" -> Str(scope),
      "validation_assessment" -> lastReview.flatMap(_.result.flatMap(_.decision)).map(_.required("validation_assessment")).getOrElse(Null)))
  }
  def anchor(d: Provisional): Revision =
    shapes.lastOption.filter(s => s.adopted && s.after == turns.size).flatMap(_.candidate.map(_.tip))
      .orElse(currentRun.filter(_.finished).flatMap(_.revision))
      .orElse(turns.lastOption.flatMap(t => t.revision.orElse(t.dispatch.map(_.anchor)))).getOrElse(Revision(d.tree,d.commit))
  def candidate = shapes.reverseIterator.find(_.adopted).flatMap(_.candidate)
  def refs(p: DraftPlan) = (turns.flatMap(t => t.revision.map(r => t.retained(p,r) -> r.commit)) ++
    runs.filter(_.finished).flatMap(g => g.revision.map(r => g.retained(p,r) -> r.commit)) ++
    shapes.filter(_.adopted).flatMap(_.candidate.map(c => c.retained(p) -> c.tip.commit))).toMap
  def owners = turns.reverseIterator.flatMap(_.result).find(_.report == "ready_for_acceptance")
    .flatMap(_.decision.flatMap(_.get("owners")).flatMap(_.asObject)).getOrElse(Obj.empty)
  def lastReview = turns.reverseIterator.find(_.purpose.review)
  def pendingShape = shapes.lastOption.filterNot(_.finished)
  def pendingValidation = validations.lastOption.filter(_.receipt.isEmpty)
  def incomplete = validations.exists(v => v.phase == ValidationPhase.linked && !v.complete) ||
    probes.exists(c => c.observation.exists(o => !o.released || o.error.isDefined || o.exit < 0 || o.after != c.source.commit))
  // A second shape can reuse an exact receipt. A different commit with
  // identical files cannot. Use this same branch when pricing an unchanged
  // response to a finding and when choosing the actual next reviewer.
  private def shapedReview =
    if validations.lastOption.exists(v => v.green && candidate.contains(v.candidate)) then Purpose.Followup
    else if comparable.isDefined then Purpose.Compare else Purpose.Readiness

  def purpose = Purpose.values.find(_.label == operation)

  // Lower bound only. Assume a valid answer this turn, no further findings
  // and, if possible, evidence-only work on the same candidate. Recompute
  // after every real transition. This does not reserve or authorize anything.
  def shortestPath(from: Purpose, anchor: Revision): List[Purpose] =
    import Purpose.*
    from match
      case Implement | Clarify =>
        val review = if candidate.exists(_.tip.tree == anchor.tree) then shapedReview else Readiness
        from :: shortestPath(review,anchor)
      case Readiness | Compare => List(from,Final)
      case Final | Followup => List(from)

  def operation =
    if done then "done"
    else if accepted then "return_checkout"
    else if promotion.nonEmpty then "promotion"
    else if pendingValidation.nonEmpty then "validation"
    else if missingComparison.nonEmpty || pendingComparison.nonEmpty then "compare_upstream"
    else if handoff.nonEmpty then handoff.map(_.phase) match
      case Some(ReviewPhase.Authorized) => "final"
      case Some(ReviewPhase.Returned) => "review_required"
      case _ => "review_checkout"
    else if pendingRun.isDefined || requested.isDefined then "procedure"
    else if currentRun.exists(r => !r.passed) then "implement"
    else if pendingShape.nonEmpty then "shape"
    else if shapes.lastOption.exists(s => s.adopted && s.after == turns.size) then shapedReview.label
    else if comparable.exists(_.after == turns.size) then "comparison"
    else if validations.lastOption.exists(v => v.after == turns.size && v.green) then "final"
    else turns.lastOption.flatMap(_.result).map(_.report) match
      case Some("ready_for_acceptance") if !shapes.lastOption.exists(_.after == turns.size) => "shape"
      case Some("pass") if turns.last.purpose == Purpose.Readiness && !validations.lastOption.exists(_.after == turns.size) => "validation"
      case Some("reproduced") => "review_checkout"
      case Some("pass") if turns.last.purpose != Purpose.Readiness => "promotion"
      case Some("correct_review") => turns.last.purpose.label
      case Some("clarify") => "clarification"
      case _ => "implement"
