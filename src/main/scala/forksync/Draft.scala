package forksync

import zio.json.*
import zio.json.ast.Json.*
import JournalJson.*

enum RunMode(val flag: String):
  case DraftOnly extends RunMode("--draft-only")
  case Implement extends RunMode("--implement")
  case Deliver extends RunMode("--deliver")

enum DraftRequest:
  case Run(target: String, upstream: Option[String], destination: String, series: Option[String], mode: RunMode, explicitDestination: Boolean = false)
  case Resume(id: String, review: Option[String] = None)

enum History:
  case Single
  case References(commits: List[String])

  def ids: List[String] = this match
    case Single => Nil
    case References(commits) => commits

final case class ProjectInput(path: String, blob: String, sha256: String, content: String):
  def fields: Obj = Obj("path" -> Str(path), "blob" -> Str(blob), "sha256" -> Str(sha256))

final case class DraftPlan(id: String, checkout: String, repository: String, configHash: String,
                           source: String, base: String, fork: String, tree: String, endpoint: String,
                           history: History, destination: String, previous: Option[String], inputs: List[ProjectInput], runtime: Option[ImplementAuthority] = None,
                           delivery: Option[DeliveryApproval] = None, preserveGovernance: Boolean = false,
                           preparedTools: Option[Map[String,PublicTool]] = None):
  val work = s"forksync/directed/$id"
  val namespace = s"refs/forksync/retained/scala/$id/$id"
  def sourceRevisions = (List(base,fork,endpoint) ++ history.ids).distinct
  val authorization = if delivery.isDefined then "deliver_local" else if runtime.isEmpty then "prepare_draft_only" else "prepare_and_implement_once"
  val qualification =
    val original = Obj("status" -> Str("unmeasured"), "commit" -> Str(fork), "tree" -> Str(tree))
    if runtime.isEmpty then original
    else delivery.flatMap(_.baseline) match
      case Some(receipt) => original.updated("status" -> Str("measured"),"f0_measurement" -> Str("reused"),
        "receipt" -> receipt,"exit_code" -> receipt.required("exit_code"),"required_final_exit" -> Num(0),
        "allow_inherited_preexisting" -> Bool(false),"recipe" -> input("script/n.py").fields,"guide" -> input("docs/fork/validation.md").fields)
      case None => original.updated("f0_measurement" -> Str("deferred"), "exit_code" -> Null, "required_final_exit" -> Num(0),
      "allow_inherited_preexisting" -> Bool(false), "recipe" -> input("script/n.py").fields,
      "guide" -> input("docs/fork/validation.md").fields)
  def engineering = runtime.getOrElse(throw InvalidEvidence("missing engineering approval"))
  // Authority hashes the operator's original plan. Execution resolves only
  // its public tool bindings from the durable, pre-dispatch observation.
  lazy val effectiveDelivery = delivery.map(d => preparedTools.fold(d)(d.bind))
  def deliveryPolicy = effectiveDelivery.getOrElse(throw InvalidEvidence("missing delivery approval"))
  def input(path: String) = inputs.find(_.path == path).getOrElse(throw InvalidEvidence(path))
  val config: Obj =
    val settings = Obj("checkout" -> Str(checkout), "project_id" -> Str("scala"),
      "accepted_upstream" -> Str(base), "accepted_fork" -> Str(fork), "endpoint" -> Str(endpoint),
      "ultimate_target" -> Str(endpoint), "destination_branch" -> Str(destination), "work_branch" -> Str(work),
      "runtime" -> runtime.fold(Obj.empty)(r => delivery.fold(r.fields)(r.deliveryFields)))
      .merge(delivery.fold(Obj.empty)(a => Obj("delivery" -> a.fields)))
    // Absent on prior approvals. Their checkpoint zero remains Git's raw merge.
    val common = if preserveGovernance then settings.add("preserve_from_f0", Arr(ImplementAuthority.governingPaths.map(Str(_))*)) else settings
    history match
      case History.Single => common
      case History.References(ids) => common.add("reference_series", Arr(ids.map(Str(_))*))

  // The approval discriminator is mandatory. An old draft can never acquire a runtime.
  lazy val authority = Obj("writer" -> Str(DraftPlan.writer), "authorization" -> Str(authorization),
    "batch_id" -> Str(id), "repository" -> Str(repository), "config_sha256" -> Str(configHash),
    "initial_branch" -> Str(source), "initial_destination" -> previous.map(Str(_)).getOrElse(Null),
    "config" -> config, "f0_qualification" -> qualification,
    "inputs" -> Arr(inputs.map(i => i.fields.add("base64", Str(i.content)))*))
  lazy val hash = identityHash(authority)

object DraftPlan:
  val writer = "forksync-scala/draft-1"
  val required = List("docs/fork/contract.md", "docs/fork/keepers.md", "docs/fork/seams.md",
    "docs/fork/validation.md", ".specify/memory/constitution.md", "script/n.py")

  def decode(a: Obj): DraftPlan =
    val c = a.obj("config")
    val history = c.get("reference_series") match
      case None => History.Single
      case Some(arr) =>
        val ids = arr.asArray.getOrElse(throw InvalidEvidence("series")).toList.map(
          _.asString.getOrElse(throw InvalidEvidence("reference")))
        if ids.isEmpty || ids.distinct != ids then throw InvalidEvidence("series")
        History.References(ids)
    val inputs = a.records("inputs").map(i => ProjectInput(i.text("path"), i.text("blob"), i.text("sha256"), i.text("base64")))
    val runtime = a.text("authorization") match
      case "prepare_draft_only" => None
      case "prepare_and_implement_once" | "deliver_local" => Some(ImplementAuthority.decode(c.obj("runtime")))
      case _ => throw InvalidEvidence("authorization")
    val p = DraftPlan(a.text("batch_id"), c.text("checkout"), a.text("repository"), a.text("config_sha256"),
      a.text("initial_branch"), c.text("accepted_upstream"), c.text("accepted_fork"), a.obj("f0_qualification").text("tree"),
      c.text("endpoint"), history, c.text("destination_branch"), a.field("initial_destination").asString, inputs, runtime,
      c.get("delivery").map(v => render(v).fromJson[DeliveryApproval].fold(_ => throw InvalidEvidence("delivery authority"),identity)),
      preserveGovernance = c.contains("preserve_from_f0"))
    if !p.id.matches("b-[0-9a-f]{32}") || !p.fork.matches("[a-f0-9]{40}|[a-f0-9]{64}") ||
        !(List(p.base, p.endpoint, p.tree) ++ history.ids).forall(_.matches(s"[0-9a-f]{${p.fork.length}}")) ||
        p.previous.exists(_ != p.fork) || p.hash != identityHash(a) then throw InvalidEvidence("plan")
    p

final case class RestoredAuthority(tree: String, paths: List[String]) derives JsonCodec

final case class Provisional(commit: String, merge: MergeEvidence, raw: String, restored: Option[RestoredAuthority] = None):
  def tree = restored.fold(merge.tree)(_.tree)
  def conflicts = merge.paths.filterNot(restored.toList.flatMap(_.paths).toSet)
  def fields: Obj =
    val draft = Obj("commit" -> Str(commit), "tree" -> Str(tree), "clean" -> Bool(conflicts.isEmpty),
      "conflicted_paths" -> Arr(conflicts.map(MergeEvidence.display)*))
    restored.fold(draft)(r => draft.add("restored_from_f0", Arr(r.paths.map(Str(_))*)))
  def checkpoint(p: DraftPlan): Obj = Obj("checkpoint_id" -> Str(p.id + ":0"), "batch_id" -> Str(p.id),
    "kind" -> Str("draft"), "seq" -> Num(0), "commit" -> Str(commit), "tree" -> Str(tree),
    "parent" -> Str(p.endpoint), "retained_ref" -> Str(retainedRef(p)))
  private def retainedRef(p: DraftPlan) = s"${p.namespace}/provisional/0000-$commit"
  def refs(p: DraftPlan): Map[String, String] =
    val fixed = List("base" -> p.base, "endpoint" -> p.endpoint, "fork" -> p.fork, "draft" -> commit)
    val series = p.history.ids.zipWithIndex.map((oid, i) => s"candidates/source-$i" -> oid)
    val stages = merge.stages.map(s => s"stages/${s.oid}" -> s.oid)
    val original = restored.map(_ => "merge-tree" -> merge.tree)
    (fixed ++ series ++ stages ++ original).map((name, id) => s"${p.namespace}/$name" -> id).toMap + (retainedRef(p) -> commit)
  val pinned =
    val evidence = Obj("draft_commit" -> Str(commit), "exit_code" -> Num(merge.exit), "merge_base64" -> Str(raw))
    restored.fold(evidence)(r => evidence.add("restored_authority", parse(r.toJson)))
  val digest = identityHash(pinned)

enum DraftStep(val name: String):
  case Destination extends DraftStep("destination_init")
  case Draft extends DraftStep("draft")
  case Activate extends DraftStep("activate")
  case Prepared extends DraftStep("prepared")

  def next: Option[DraftStep] = this match
    case Destination => Some(Draft)
    case Draft => Some(Activate)
    case Activate => Some(Prepared)
    case Prepared => None

object DraftStep:
  def prefix(through: DraftStep): List[DraftStep] =
    def loop(at: DraftStep): List[DraftStep] =
      if at == Prepared then Nil
      else if at == through then List(at)
      else at :: at.next.toList.flatMap(loop)
    loop(Destination)

/** Snapshot at the dispatch boundary. The first element is the requested
  * turn, or final ACCEPT when considering a new validation. No clock samples
  * here: the exact same history prefix must reproduce the same invocation.
  */
private[forksync] final case class CompletionBudget(path: List[Purpose], remaining: Option[Int],
    validations: Option[Int], launching: Boolean):
  private val needsRun = launching || path.contains(Purpose.Readiness)
  private val minimum = path.size
  private val shortfall = remaining.map(n => (minimum - n).max(0))
  private val route = path.map(_.label).mkString(" -> ")
  private def count(value: Option[Int]) = value.fold("uncapped")(_.toString)
  private def guidance =
    val spare = remaining.fold("")(n => s" Extra reservations beyond that path: ${(n - minimum).max(0)}.")
    s"Shared model reservations including this turn: ${count(remaining)}. Shortest path: $route.$spare Full runs left: ${count(validations)}."
  def refusal: Option[Diagnostic] =
    if needsRun && validations.exists(_ <= 0) then
      Some(Diagnostic("DIRECTED_BUDGET","validation allowance exhausted. A new full run is required"))
    else for
      available <- remaining
      missing <- shortfall if missing > 0
    yield Diagnostic("DIRECTED_BUDGET",
      s"$available model reservations available, need at least $minimum ($route), short by $missing. Preserve the checkpoint")
  def fields: Obj = Obj(
    "available" -> remaining.map(Num(_)).getOrElse(Null), "minimum" -> Num(minimum),
    "shortfall" -> shortfall.map(Num(_)).getOrElse(Null),
    "path" -> Arr(path.map(p => Str(p.label))*), "summary" -> Str(guidance),
    "validation_runs_available" -> validations.map(Num(_)).getOrElse(Null),
    "validation_required" -> Bool(needsRun))

final case class Preparation(plan: DraftPlan, step: DraftStep, draft: Option[Provisional], hold: Option[Diagnostic] = None, turn: Option[EngineeringTurn] = None,
    delivery: Delivery = Delivery(), time: Option[ActiveTime] = None):
  def measure(running: Boolean = true): Preparation = copy(time = time.map(_.measure(running)))
  def remainingMs: Long = plan.delivery.fold(Long.MaxValue) { approval =>
    time.map(_.measure(true)).filterNot(_.clockLost.contains(true)).fold(0L) { measured =>
      approval.activeSeconds.fold(Long.MaxValue)(_ * 1000L - measured.spentMs)
    }
  }
  def budget(): Unit =
    if remainingMs <= 0 then DraftIO.reject("DIRECTED_BUDGET","approved active time exhausted or clock unavailable")
  def writersReleased = !turn.exists(_.possibleWriter) && !delivery.pendingValidation.exists(_.charged) && delivery.pendingComparison.isEmpty &&
    !delivery.pendingRun.exists(r => r.launching || r.executions.exists(!_.released))
  def allTurns = delivery.turns ++ turn
  def reservations = allTurns.count(_.reserved)
  def charges = delivery.validations.count(_.charged)
  def legacyDelivery = allTurns.exists(_.dispatch.exists(x => !x.manifest.contains("knowledge_bases"))) ||
    allTurns.isEmpty && plan.delivery.exists(a => a.evidence.isEmpty && a.publicTools.isEmpty)
  def historicalHold: Option[Diagnostic] = Option.when(legacyDelivery && !delivery.done)(
    Diagnostic("DIRECTED_HISTORICAL_DELIVERY","unversioned or pre-index Scala delivery at " + operation +
      ". This build cannot verify its original dispatch contract. Keep the checkout and private profile exclusive",
      Some("preserve state.db, the batch directory and native database. Reconcile this run with its original ForkSync build. Never resend a possible prompt or rerun a lost wait")))
  // A Prepared turn already owns one reservation. It counts against the
  // cap but may use its own place exactly once. Never apply this gate to
  // observing a possible send, draining a writer or linking a retained wait.
  def remainingTurns = plan.delivery.flatMap(_.maxTurns).map(_ - reservations)
  def remainingRuns = plan.delivery.flatMap(_.maxRuns).map(_ - charges)
  private[forksync] def completionBudget(from: Purpose): CompletionBudget =
    val credit = if turn.exists(_.phase == Phase.Prepared) then 1 else 0
    CompletionBudget(delivery.shortestPath(from,anchor),remainingTurns.map(_ + credit),remainingRuns,launching = false)
  def launchLimit =
    CompletionBudget(List(Purpose.Final),remainingTurns,remainingRuns,launching = true).refusal
  def reservationLimit = plan.delivery.flatMap { _ =>
    val purpose = if delivery.awaiting then Purpose.Final
      else delivery.purpose.getOrElse(throw InvalidEvidence("missing model operation"))
    completionBudget(purpose).refusal
  }
  def prepared = draft.getOrElse(throw InvalidEvidence("missing provisional draft"))
  def activeTurn = turn.getOrElse(throw InvalidEvidence("missing active turn"))
  def anchor = delivery.anchor(prepared)
  import DraftStep.*
  def checkpoints = draft.filter(_ => step == Activate || step == Prepared).toList.flatMap(d =>
    d.checkpoint(plan) :: allTurns.flatMap(t => t.checkpoint(plan,d).toList ++
      delivery.runs.filter(_.after == t.number).flatMap(_.checkpoint(plan))))
  def checkpoint = checkpoints.lastOption
  lazy val effects = draft.toList.flatMap(d => delivery.effects(plan,d) ++ turn.toList.flatMap(_.effects(plan,d)))
  def operation = effects.find(_.observed.isEmpty).fold(
    turn.fold(if step == Prepared && plan.delivery.nonEmpty then delivery.operation else step.name)(t => if t.withdrawn then "expired" else "implemented"))(_.kind)
  def pending = Option.when(step != Prepared)(step)
  def status = if delivery.accepted then "accepted" else if hold.isDefined || delivery.awaiting then "hold" else "active"
  def blocker = hold.map(d => Obj("code" -> Str(d.code), "message" -> Str(d.message)))
  def effectId(operation: DraftStep) = plan.id.stripPrefix("b-") + "-" + operation.name
  val consumption = Obj("turns" -> Num(reservations), "validation_runs" -> Num(charges),
    "active_seconds" -> Num(time.fold(allTurns.map(_.elapsedMs).sum)(_.spentMs) / 1000))
  lazy val details: Obj = Obj("initial_branch" -> Str(plan.source),
    "initial_destination" -> plan.previous.map(Str(_)).getOrElse(Null), "destination_expected" -> Str(plan.fork),
    "work_branch" -> Str(plan.work), "turns" -> Arr(allTurns.filter(_.result.nonEmpty).map(_.fields.required("result"))*), "findings" -> Obj.empty, "consumption" -> consumption,
    "blocker" -> blocker.getOrElse(Null),
    "current_checkpoint" -> checkpoint.getOrElse(Null), "checkpoints" -> Arr(checkpoints*),
    "draft" -> draft.map(d => Obj("commit" -> Str(d.commit), "tree" -> Str(d.tree),
      "clean" -> Bool(d.conflicts.isEmpty), "evidence_sha256" -> Str(d.digest))).getOrElse(Null)).merge(
      turn.fold(Obj.empty)(t => Obj("implementation" -> t.fields, "turn_sha256" -> Str(identityHash(t.fields))))).merge(
        plan.delivery.fold(Obj.empty)(_ => Obj("active_time" -> parse(time.getOrElse(throw InvalidEvidence("active_time")).toJson), "delivery" -> delivery.fields, "delivery_sha256" -> Str(identityHash(delivery.fields)))))
