package forksync

import java.nio.charset.StandardCharsets.UTF_8
import java.util.UUID
import zio.json.*
import zio.json.ast.Json.*
import JournalJson.*

enum Phase derives JsonCodec:
  case Inputs, Launch, Ready, Session, Prepared, PossiblyDispatched, Acknowledged, Terminal, Closing, Checkpoint, Complete
  case ClosingUnsent, Expired

final case class Generation(pid: Int, start: String, uid: Int, port: Int, leaseKey: String, passwordHash: String) derives JsonCodec
final case class FileDelta(path: String, mode: String, sha256: String) derives JsonCodec
final case class Revision(tree: String, commit: String) derives JsonCodec
final case class TurnResult(outcome: String, idle: String, messagesHash: String, report: String,
    obligations: List[String], tools: List[String], proof: Option[Obj]) derives JsonCodec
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
    elapsedMs: Long = 0L
) derives JsonCodec:
  import Phase.*
  // Expiry branches off at Prepared and never traverses the send marker.
  def withdrawn = phase == ClosingUnsent || phase == Expired
  def at(stage: Phase): Boolean =
    if withdrawn then stage.ordinal <= Prepared.ordinal || stage == ClosingUnsent || stage == phase
    else phase.ordinal >= stage.ordinal
  def sent = at(PossiblyDispatched)
  def released = at(Checkpoint) || phase == Expired
  def complete = phase == Complete || phase == Expired
  def reserved = at(Prepared)
  def requestHash = digest(prompt.getBytes(UTF_8))
  def metadata = Obj("forksync_attempt_id" -> Str(attempt), "forksync_request_hash" -> Str(requestHash))
  def body = Obj("id" -> Str(message), "text" -> Str(prompt), "metadata" -> metadata,
    "delivery" -> Str("steer"), "resume" -> Bool(true))
  def fields: Obj = parse(this.toJson)
  def retained(p: DraftPlan, r: Revision) = s"${p.namespace}/provisional/0001-${r.commit}"
  def checkpoint(p: DraftPlan, d: Provisional) = revision.filter(_ => complete).map { r =>
    Obj("checkpoint_id" -> Str(p.id + ":1"), "batch_id" -> Str(p.id), "kind" -> Str("implement"), "seq" -> Num(1),
      "commit" -> Str(r.commit), "tree" -> Str(r.tree), "parent" -> Str(d.commit), "retained_ref" -> Str(retained(p,r)))
  }
  def failure: Option[Diagnostic] = if withdrawn then
    Some(Diagnostic("DIRECTED_DEADLINE", "original reservation expired without dispatch"))
  else result.flatMap { r =>
    if r.outcome != "succeeded" then Some(Diagnostic("DIRECTED_TURN_STOPPED", s"native turn ${r.outcome}"))
    else r.report match
      case "continue" if delta.exists(_.isEmpty) && !r.tools.exists(Set("read","glob","grep")) =>
        Some(Diagnostic("DIRECTED_PROGRESS_UNVERIFIED", "continuation has no edit or new source observation"))
      case "incomplete" => Some(Diagnostic("DIRECTED_RESULT_INCOMPLETE", "missing or conflicting IMPLEMENT report"))
      case "hold" => Some(Diagnostic("DIRECTED_IMPLEMENT_HOLD", "IMPLEMENT reported a blocker"))
      case _ => None
  }

  // The immutable prefix of each completed effect can be reconstructed
  // from this one turn. Only the tail of this list can be pending.
  def effects(p: DraftPlan, d: Provisional): List[TurnEffect] =
    val data = fields
    val original = Obj("authority_sha256" -> Str(p.hash), "parent" -> Str(d.commit), "session_id" -> Str(session))
    def row(kind: String, end: Phase, intent: Obj, observed: => Obj) =
      TurnEffect(p.id + "-" + kind, kind, original.merge(intent), Option.when(at(end))(observed))
    val start = row("inputs", Launch, data.select("inputsHash", "refsHash", "indexHash"), data.select("locatorKeys"))
    val launch = row("runtime_launch", Ready, Obj("old" -> Str("absent")), data.select("generation", "clock"))
    val create = row("session", Prepared, Obj("old" -> Str("absent"), "possibly_created" -> Bool(at(Session))), Obj("binding" -> p.runtime.get.binding, "empty_sequence" -> Num(emptySequence.get)))
    val submit = row("prompt", if withdrawn then ClosingUnsent else Closing, data.select("attempt", "message", "clock", "admission", "acknowledgement", "cancellations")
      .updated("request_hash" -> Str(requestHash), "sent" -> Bool(sent), "turns_reserved" -> Num(1)),
      if withdrawn then Obj("dispatched" -> Bool(false)) else data.select("result", "delta", "cursor"))
    val close = row("shutdown", if withdrawn then Expired else Checkpoint, data.select("generation", "cursor"), Obj("released" -> Bool(true)))
    val save = row("checkpoint", Complete, data.select("delta", "revision", "refsHash", "indexHash"),
      Obj("checkpoint" -> checkpoint(p, d).getOrElse(Null)))
    val rows = List(start, launch, create, submit, close) ++ Option.unless(withdrawn)(save)
    rows.take(rows.takeWhile(_.observed.isDefined).size + 1)

final case class TurnEffect(id: String, kind: String, intent: Obj, observed: Option[Obj])

object EngineeringTurn:
  import Phase.*
  def id(prefix: String) = prefix + UUID.randomUUID().toString.replace("-", "")
  def decode(value: Obj, p: DraftPlan, d: Provisional): EngineeringTurn =
    def check(ok: Boolean): Unit = if !ok then throw InvalidEvidence("IMPLEMENT evidence")
    val raw = render(value, compact = true)
    val t = raw.fromJson[EngineeringTurn].fold(_ => throw InvalidEvidence("IMPLEMENT turn"), identity)
    check(render(t.fields, compact = true) == raw)
    check(t.session.matches("ses_[0-9a-f]{32}") && t.message.matches("msg_[0-9a-f]{32}") &&
      t.attempt.matches("[0-9a-f]{32}") && t.prompt == Invocation.prompt(p,d) && t.elapsedMs >= 0)
    check(List(t.inputsHash, t.refsHash, t.indexHash).forall(_.matches("[0-9a-f]{64}")))
    check(t.at(Launch) == t.locatorKeys.nonEmpty && t.cursor.forall(_ >= 0))
    check(t.reserved == t.emptySequence.isDefined && t.emptySequence.forall(_ >= 0))
    check(t.sent || t.cancellations.isEmpty && t.stopped.isEmpty)
    check(t.at(Ready) == t.generation.isDefined && t.at(Ready) == t.clock.isDefined)
    t.clock.foreach(c => check(c.epochMs > 0 && c.epochMs <= 253402300799999L && c.monotonicMs > 0 &&
      c.monotonicMs < Long.MaxValue / 1000000L && c.boot.matches("[A-Fa-f0-9-]{36}")))
    t.generation.foreach(g => check(g.pid > 1 && g.port > 0 && g.port <= 65535 && g.uid >= 0 && g.start.nonEmpty))
    check(t.sent == t.admission.isDefined && t.peers.distinct == t.peers && t.peers.forall(_.matches("ses_[A-Za-z0-9_-]+")))
    t.admission.foreach { a =>
      val stamp = a.number("observed_ms")
      check(stamp.scale == 0 && stamp.signum > 0 && stamp.precision <= 15 && a == positive(t,p,stamp.longValue))
      val when = a.number("observed_ms").longValue
      val start = t.clock.get.epochMs
      check(when >= start && when - start < p.runtime.get.admissionSeconds * 1000L)
    }
    check((t.phase != Acknowledged || t.acknowledgement.isDefined) && (t.sent || t.acknowledgement.isEmpty))
    t.acknowledgement.foreach(a => check(matchesAck(t,a)))
    check(t.at(Terminal) == t.result.isDefined && t.at(Closing) == t.delta.isDefined && (t.at(Closing) || t.withdrawn) == t.cursor.isDefined)
    check((t.revision.isEmpty || t.released && t.delta.exists(_.nonEmpty)) &&
      (!t.complete || t.revision.isDefined == t.delta.exists(_.nonEmpty)))
    t.revision.foreach(r => check(List(r.commit, r.tree).forall(_.matches(s"[a-f0-9]{${p.fork.length}}"))))
    t
  def positive(t: EngineeringTurn, p: DraftPlan, now: Long) =
    Obj("session_id" -> Str(t.session), "message_id" -> Str(t.message), "request_hash" -> Str(t.requestHash),
      "authority_sha256" -> Str(p.hash), "observed_ms" -> Num(now), "quiescent" -> Bool(true),
      "active" -> Obj.empty, "running_jobs" -> Arr(), "inbox" -> Arr(), "permissions_pending" -> Arr(),
      "history" -> Arr(), "empty_sequence" -> Num(t.emptySequence.get), "generation" -> Num(t.generation.get.pid), "checkpoint_refs" -> Str(t.refsHash),
      "index_sha256" -> Str(t.indexHash), "inputs_sha256" -> Str(t.inputsHash), "disk_reserve" -> Bool(true))
  def matchesAck(t: EngineeringTurn, ack: Obj) = ack.field("id") == Str(t.message) &&
    ack.field("sessionID") == Str(t.session) && ack.field("type") == Str("user")
