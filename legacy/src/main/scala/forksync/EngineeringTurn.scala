package forksync

import java.nio.charset.StandardCharsets.UTF_8
import java.util.UUID
import zio.json.*
import zio.json.ast.Json.*
import JournalJson.*

enum Phase(val code: String) derives JsonCodec:
  @jsonHint("Inputs") case Inputs extends Phase("Inputs")
  @jsonHint("Launch") case Launch extends Phase("Launch")
  @jsonHint("Ready") case Ready extends Phase("Ready")
  @jsonHint("Session") case Session extends Phase("Session")
  @jsonHint("Prepared") case Prepared extends Phase("Prepared")
  @jsonHint("PossiblyDispatched") case PossiblyDispatched extends Phase("PossiblyDispatched")
  @jsonHint("Acknowledged") case Acknowledged extends Phase("Acknowledged")
  @jsonHint("Terminal") case Terminal extends Phase("Terminal")
  @jsonHint("Closing") case Closing extends Phase("Closing")
  @jsonHint("Checkpoint") case Checkpoint extends Phase("Checkpoint")
  @jsonHint("Complete") case Complete extends Phase("Complete")
  @jsonHint("ClosingUnsent") case ClosingUnsent extends Phase("ClosingUnsent")
  @jsonHint("Expired") case Expired extends Phase("Expired")
  @jsonHint("Publishing") case Publishing extends Phase("Publishing")
  @jsonHint("PreparingRuntime") case PreparingRuntime extends Phase("PreparingRuntime")
  @jsonHint("Starting") case Starting extends Phase("Starting")
  @jsonHint("ClosingIdle") case ClosingIdle extends Phase("ClosingIdle")
  @jsonHint("IdleExpired") case IdleExpired extends Phase("IdleExpired")

final case class Generation(pid: Int, start: String, uid: Int, port: Int, leaseKey: String, passwordHash: String) derives JsonCodec
final case class FileDelta(path: String, mode: String, sha256: String) derives JsonCodec
final case class Revision(tree: String, commit: String) derives JsonCodec
enum TurnIssue derives JsonCodec:
  @jsonHint("provider.auth") case ProviderAuth
  @jsonHint("continued_after_idle") case ContinuedAfterIdle
  @jsonHint("pending_shell") case PendingShell
  @jsonHint("missing_report") case MissingReport
  @jsonHint("ambiguous_report") case AmbiguousReport
  @jsonHint("missing_field") case MissingField(field: String)
  @jsonHint("invalid_field") case InvalidField(field: String)
  @jsonHint("unexpected_field") case UnexpectedField
  @jsonHint("invalid_report") case InvalidReport

  def message: String = this match
    case ProviderAuth => "Provider authentication failed (provider.auth). Sign in again in the selected OpenCode profile"
    case ContinuedAfterIdle => "native activity continued after idle. Neither answer is usable. Preserve the edits and do not retry the prompt"
    case PendingShell => "report followed a background shell without a foreground result. Preserve the edits and inspect the native history"
    case MissingReport => "missing final report after the last tool"
    case AmbiguousReport => "conflicting or malformed final response. Expected one complete JSON object"
    case MissingField(name) => s"missing required field $name"
    case InvalidField(name) => s"invalid $name for this decision"
    case UnexpectedField => "unexpected field for this decision"
    case InvalidReport => "invalid report or stale evidence references"

final case class TurnResult(outcome: String, idle: String, messagesHash: String, report: String,
    obligations: List[String], tools: List[String], proof: Option[Obj], decision: Option[Obj] = None, observations: Option[List[String]] = None,
    focused: Option[List[Focused]] = None, issue: Option[TurnIssue] = None) derives JsonCodec:
  def authenticationFailed = issue.contains(TurnIssue.ProviderAuth)
  def continued = issue.contains(TurnIssue.ContinuedAfterIdle)
  def exportFile = if continued then "after-idle.json" else "messages.json"
final case class TurnClock(epochMs: Long, monotonicMs: Long, boot: String) derives JsonCodec:
  // The first allowance covers session creation, reservation and dispatch.
  // A wall clock rollback or reboot cannot manufacture more admission time.
  def remaining(seconds: Int): Long =
    val wall = System.currentTimeMillis() - epochMs
    val elapsed = System.nanoTime() / 1000000L - monotonicMs
    if wall < 0 || elapsed < 0 then 0L else seconds * 1000L - math.max(wall, elapsed)

final case class EngineeringTurn(
    phase: Phase, session: String, message: String, attempt: String, prompt: String, inputsHash: String,
    refsHash: String, indexHash: String, locatorKeys: List[String] = Nil, generation: Option[Generation] = None,
    clock: Option[TurnClock] = None, peers: List[String] = Nil, lastBusy: Option[Obj] = None,
    emptySequence: Option[Long] = None, admission: Option[Obj] = None, acknowledgement: Option[Obj] = None, result: Option[TurnResult] = None,
    stopped: Option[List[FileDelta]] = None, cancellations: Map[String, String] = Map.empty,
    delta: Option[List[FileDelta]] = None, cursor: Option[Long] = None, revision: Option[Revision] = None,
    elapsedMs: Long = 0L, dispatch: Option[Dispatch] = None, stopReason: Option[String] = None,
    activity: Option[TurnActivity] = None
) derives JsonCodec:
  import Phase.*
  def stopping = stopReason.nonEmpty || cancellations.nonEmpty || stopped.nonEmpty
  def owned = generation.getOrElse(throw InvalidEvidence("missing generation"))
  def allowance = clock.getOrElse(throw InvalidEvidence("missing turn clock"))
  def purpose = dispatch.fold(Purpose.Implement)(_.purpose)
  def number = dispatch.fold(1)(_.number)
  def parent(d: Provisional) = dispatch.fold(d.commit)(_.anchor.commit)
  def unreserved = phase == ClosingIdle || phase == IdleExpired
  def withdrawn = phase == ClosingUnsent || phase == Expired || unreserved
  def released = Set(Checkpoint, Complete, Expired, IdleExpired)(phase)
  // Launch can be a historical spawn intent. PreparingRuntime precedes
  // the exclusive Starting commit and cannot yet have a writer.
  def possibleWriter = !released && at(Launch) && phase != PreparingRuntime
  def complete = Set(Complete, Expired, IdleExpired)(phase)
  def sent = Set(PossiblyDispatched, Acknowledged, Terminal, Closing, Checkpoint, Complete)(phase)
  def reserved = sent || Set(Prepared, ClosingUnsent, Expired)(phase)
  def at(stage: Phase): Boolean = stage match
    case Inputs => true
    case Launch => phase != Inputs && phase != Publishing
    case Ready => at(Launch) && phase != Launch && phase != Starting && phase != PreparingRuntime
    case Session => phase == Session || reserved
    case Prepared => reserved
    case PossiblyDispatched => sent
    case Acknowledged => sent && phase != PossiblyDispatched
    case Terminal => Set(Terminal, Closing, Checkpoint, Complete)(phase)
    case Closing => Set(Closing, Checkpoint, Complete)(phase)
    case Checkpoint => phase == Checkpoint || phase == Complete
    case ClosingUnsent => phase == ClosingUnsent || phase == Expired
    case ClosingIdle => unreserved
    case _ => stage == phase
  def busy(ids: List[String],reason: String,detail: List[String]): EngineeringTurn =
    val sample = Obj("reason" -> Str(reason),"observed_ms" -> Num(System.currentTimeMillis()),
      "sessions" -> Arr(ids.sorted.map(Str(_))*),"detail" -> Arr(detail.sorted.map(Str(_))*),"pending" -> Bool(true))
    copy(peers = (peers ++ ids.filterNot(_ == session)).distinct.sorted,lastBusy = Some(sample))
  def sameWriters(other: EngineeringTurn): Boolean =
    peers == other.peers && lastBusy.map(_.remove("observed_ms")) == other.lastBusy.map(_.remove("observed_ms"))
  def unresolved = lastBusy.exists(_.field("pending") == Bool(true))
  def drained = if !unresolved then this else copy(lastBusy = lastBusy.map(_.add("pending",Bool(false))))
  def requestHash = digest(prompt.getBytes(UTF_8))
  def metadata = Obj("forksync_attempt_id" -> Str(attempt), "forksync_request_hash" -> Str(requestHash))
  def body = Obj("id" -> Str(message), "text" -> Str(prompt), "metadata" -> metadata,
    "delivery" -> Str("steer"), "resume" -> Bool(true))
  lazy val fields: Obj = parse(this.toJson)
  def retained(p: DraftPlan, r: Revision) = f"${p.namespace}/provisional/${number}%04d-${r.commit}"
  def checkpoint(p: DraftPlan, d: Provisional) = revision.filter(_ => complete).map { r =>
    Obj("checkpoint_id" -> Str(p.id + ":" + number), "batch_id" -> Str(p.id), "kind" -> Str("implement"), "seq" -> Num(number),
      "commit" -> Str(r.commit), "tree" -> Str(r.tree), "parent" -> Str(parent(d)), "retained_ref" -> Str(retained(p,r)))
  }
  def failure: Option[Diagnostic] = if withdrawn then
    Some(Diagnostic("DIRECTED_DEADLINE", if unreserved then "generation closed before reservation. No prompt or charge"
      else "original reservation expired without dispatch"))
  else if stopping then Some(Diagnostic("DIRECTED_TURN_STOPPED",stopReason.getOrElse("stop requested") +
    (if released then ". Writer released. Inspect preserved work" else ". Release unverified. Reconcile this stop first")))
  else result.flatMap { r =>
    if r.authenticationFailed then Some(Diagnostic("DIRECTED_PROVIDER_AUTH", TurnIssue.ProviderAuth.message))
    else if r.outcome != "succeeded" then Some(Diagnostic("DIRECTED_TURN_STOPPED", s"native turn ${r.outcome}"))
    else r.report match
      case "continue" if dispatch.isEmpty && delta.exists(_.isEmpty) && !r.tools.exists(Set("read","glob","grep")) =>
        Some(Diagnostic("DIRECTED_PROGRESS_UNVERIFIED", "continuation has no edit or new source observation"))
      case "incomplete" => Some(Diagnostic("DIRECTED_RESULT_INCOMPLETE",
        purpose.role.toUpperCase(java.util.Locale.ROOT) + " " + r.issue.fold("missing or conflicting report")(_.message)))
      case "hold" if purpose.review => Some(Diagnostic("DIRECTED_ACCEPT_HOLD","ACCEPT reported a blocker"))
      case "hold" => Some(Diagnostic("DIRECTED_IMPLEMENT_HOLD", "IMPLEMENT reported a blocker"))
      case _ => None
  }

  // The immutable prefix of each completed effect can be reconstructed
  // from this one turn. Only the tail of this list can be pending.
  def effects(p: DraftPlan, d: Provisional): List[TurnEffect] =
    val data = fields
    val original = Obj("authority_sha256" -> Str(p.hash), "parent" -> Str(parent(d)), "session_id" -> Str(session)).merge(
      dispatch.fold(Obj.empty)(x => Obj("dispatch" -> Str(x.hash),"purpose" -> Str(purpose.label),"number" -> Num(number))))
    def row(kind: String, end: Phase, intent: Obj, observed: => Obj) =
      TurnEffect(p.id + dispatch.fold("")(_ => "-" + number) + "-" + kind, kind, original.merge(intent), Option.when(at(end))(observed))
    val start = row("inputs", Launch, data.select("inputsHash", "refsHash", "indexHash").merge(
      if phase == Publishing then data.select("locatorKeys") else Obj.empty), data.select("locatorKeys"))
    val launch = row("runtime_launch", Ready, Obj("old" -> Str("absent")).merge(
      if phase == Starting then Obj("start_possible" -> Bool(true)) else if phase == PreparingRuntime then Obj("start_possible" -> Bool(false)) else Obj.empty), data.select("generation", "clock"))
    val reused = dispatch.exists(x => x.purpose.review && x.manifest.records("history_records").exists(r =>
      Set("readiness","comparison","final","final_followup")(r.text("purpose"))))
    val create = row("session", if unreserved then ClosingIdle else Prepared, Obj("old" -> Str(if reused then "verified" else "absent"), "possibly_created" -> Bool(at(Session) || unreserved && cursor.nonEmpty)),
      if unreserved then Obj("reserved" -> Bool(false)) else Obj("binding" -> p.engineering.binding, "empty_sequence" -> Num(emptySequence.getOrElse(throw InvalidEvidence("missing reserved cursor")))))
    val submit = row("prompt", if withdrawn then ClosingUnsent else Closing, data.select("attempt", "message", "clock", "admission", "acknowledgement", "cancellations")
      .updated("request_hash" -> Str(requestHash), "sent" -> Bool(sent), "turns_reserved" -> Num(1)),
      if withdrawn then Obj("dispatched" -> Bool(false)) else data.select("result", "delta", "cursor"))
    val close = row("shutdown", if unreserved then IdleExpired else if withdrawn then Expired else Checkpoint, data.select("generation", "cursor"), Obj("released" -> Bool(true)))
    val save = row("checkpoint", Complete, data.select("delta", "revision", "refsHash", "indexHash"),
      Obj("checkpoint" -> checkpoint(p, d).getOrElse(Null)))
    val rows = List(start, launch, create) ++ Option.unless(unreserved)(submit) ++ List(close) ++ Option.unless(withdrawn)(save)
    rows.take(rows.takeWhile(_.observed.isDefined).size + 1)

final case class TurnEffect(id: String, kind: String, intent: Obj, observed: Option[Obj])

object EngineeringTurn:
  import Phase.*
  def id(prefix: String) = prefix + UUID.randomUUID().toString.replace("-", "")
  def decode(value: Obj, p: DraftPlan, d: Provisional): EngineeringTurn =
    val raw = render(value, compact = true)
    val t = raw.fromJson[EngineeringTurn].fold(_ => throw InvalidEvidence("IMPLEMENT turn"), identity)
    if render(t.fields, compact = true) != raw then throw InvalidEvidence("IMPLEMENT encoding")
    validate(t,p,d)
    t

  def validate(t: EngineeringTurn,p: DraftPlan,d: Provisional): Unit =
    def check(ok: Boolean): Unit = if !ok then throw InvalidEvidence("IMPLEMENT evidence")
    check(t.session.matches("ses_[0-9a-f]{32}") && t.message.matches("msg_[0-9a-f]{32}") &&
      t.attempt.matches("[0-9a-f]{32}") && t.dispatch.isDefined == p.delivery.isDefined && t.prompt == Invocation.prompt(p,d,t.dispatch) && t.elapsedMs >= 0)
    check(List(t.inputsHash, t.refsHash, t.indexHash).forall(_.matches("[0-9a-f]{64}")))
    check((t.phase == Publishing || t.at(Launch)) == t.locatorKeys.nonEmpty && t.cursor.forall(_ >= 0))
    check(t.reserved == t.emptySequence.isDefined && t.emptySequence.forall(_ >= 0))
    check(t.sent || !t.stopping)
    check(!t.released || !t.unresolved)
    check(t.stopReason.forall(Set("operator stop","turn deadline expired")))
    check(t.at(Ready) == t.generation.isDefined && t.at(Ready) == t.clock.isDefined)
    t.clock.foreach(c => check(c.epochMs > 0 && c.epochMs <= 253402300799999L && c.monotonicMs > 0 &&
      c.monotonicMs < Long.MaxValue / 1000000L && c.boot.matches("[A-Fa-f0-9-]{36}")))
    t.generation.foreach(g => check(g.pid > 1 && g.port > 0 && g.port <= 65535 && g.uid >= 0 && g.start.nonEmpty))
    check(t.sent == t.admission.isDefined && t.peers.distinct == t.peers && t.peers.forall(_.matches("ses_[A-Za-z0-9_-]+")))
    t.admission.foreach { a =>
      val stamp = a.number("observed_ms")
      check(stamp.scale == 0 && stamp.signum > 0 && stamp.precision <= 15 && a == positive(t,p,stamp.longValue))
      val when = a.number("observed_ms").longValue
      val start = t.allowance.epochMs
      check(when >= start && when - start < p.engineering.admissionSeconds * 1000L)
    }
    check((t.phase != Acknowledged || t.acknowledgement.isDefined) && (t.sent || t.acknowledgement.isEmpty))
    t.acknowledgement.foreach(a => check(matchesAck(t,a)))
    check(t.at(Terminal) == t.result.isDefined && (t.unreserved || (t.at(Closing) || t.withdrawn) == t.cursor.isDefined))
    check(t.delta.isDefined == t.at(Closing) || t.delta.isEmpty && (t.phase == Closing || t.phase == Checkpoint))
    check((t.revision.isEmpty || t.released && t.delta.exists(_.nonEmpty)) &&
      (!t.complete || t.revision.isDefined == t.delta.exists(_.nonEmpty)))
    t.revision.foreach(r => check(List(r.commit, r.tree).forall(_.matches(s"[a-f0-9]{${p.fork.length}}"))))

  def positive(t: EngineeringTurn, p: DraftPlan, now: Long) =
    Obj("session_id" -> Str(t.session), "message_id" -> Str(t.message), "request_hash" -> Str(t.requestHash),
      "authority_sha256" -> Str(p.hash), "observed_ms" -> Num(now), "quiescent" -> Bool(true),
      "active" -> Obj.empty, "running_jobs" -> Arr(), "inbox" -> Arr(), "permissions_pending" -> Arr(),
      "history" -> t.dispatch.fold[zio.json.ast.Json](Arr())(_.manifest.field("history_sha256")), "empty_sequence" -> Num(t.emptySequence.getOrElse(throw InvalidEvidence("missing reserved cursor"))), "generation" -> Num(t.owned.pid), "checkpoint_refs" -> Str(t.refsHash),
      "index_sha256" -> Str(t.indexHash), "inputs_sha256" -> Str(t.inputsHash), "disk_reserve" -> Bool(true))
  def matchesAck(t: EngineeringTurn, ack: Obj) = ack.field("id") == Str(t.message) &&
    ack.field("sessionID") == Str(t.session) && ack.field("type") == Str("user")
