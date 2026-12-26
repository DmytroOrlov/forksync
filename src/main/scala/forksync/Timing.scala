package forksync

import zio.json.*
import zio.json.ast.Json.*
import JournalJson.*

/** Diagnostic observations only. Admission and cancellation always use
  * the original turn clock and remaining active allowance.
  */
final case class TurnActivity(event: String, changedMs: Long, command: Option[String] = None,
    ranMs: Option[Long] = None, idleMs: Option[Long] = None, releasedMs: Option[Long] = None) derives JsonCodec

private object Timing:
  def stamp(row: Obj,key: String): Option[Long] =
    row.field("time").asObject.flatMap(_.field(key).asNumber).map(_.value)
      .filter(n => n.scale == 0 && n.signum > 0 && n.precision <= 15).map(_.longValue)

  def duration(row: Obj): Option[Long] = for
    start <- stamp(row,"ran")
    end <- stamp(row,"completed") if end >= start
  yield end - start

  // Native tool times are distinct from assistant generation timestamps.
  // Never publish arbitrary arguments, raw output or an unapproved command.
  def activity(rows: List[Obj],approved: List[String],now: Long): Option[TurnActivity] =
    val last = rows.lastOption
    val tool = rows.reverseIterator.flatMap(_.field("content").asArray.toList.flatMap(_.reverse))
      .flatMap(_.asObject).find(_.field("type") == Str("tool"))
    val running = for
      part <- tool
      state <- part.field("state").asObject if state.field("status") == Str("running")
      start <- stamp(part,"ran") if start <= now
    yield
      val command = state.field("input").asObject.flatMap(_.field("command").asString)
        .filter(c => part.field("name") == Str("shell") && approved.contains(c))
      TurnActivity(if command.isDefined then "focused check" else "tool running",start,command,Some(start))
    val idle = last.exists(_.field("type") == Str("idle"))
    if idle then Some(TurnActivity("waiting for writer release",now,idleMs = Some(now)))
    else running.orElse {
      val changes = last.toList.flatMap(r => List(stamp(r,"created"),stamp(r,"completed"))) ++
        tool.toList.map(stamp(_,"completed"))
      changes.flatten.filter(_ <= now).maxOption.map(time => TurnActivity("session active",time))
    }

  private def key(p: DraftPlan,recipe: String,selection: Obj) =
    val a = p.deliveryPolicy
    identityHash(selection.updated("recipe" -> Str(recipe),"python" -> Str(a.interpreterHash),
      "env" -> a.fields.field("environment"),"tools" -> a.fields.field("publicTools")))
  def focusKey(p: DraftPlan,cmd: String) =
    key(p,p.input("script/n.py").sha256,Obj("command" -> Str(cmd)))
  def laneKey(p: DraftPlan,v: Validation,c: Obj) =
    key(p,v.candidate.recipe.sha256,c.select("id","argv","cwd","selection","environment_sha256"))

  def completed(p: DraftPlan,d: Delivery): Map[String,Long] =
    val checks = for
      t <- d.turns if t.released
      c <- t.result.flatMap(_.focused).getOrElse(Nil) if c.complete && c.exit.isDefined && Focused.recipe(c.command)
      ms <- c.durationMs.toList
    yield focusKey(p,c.command) -> ms
    val lanes = for
      v <- d.validations if v.complete
      r <- v.receipt.toList
      c <- r.records("commands")
      ms <- laneMs(c).toList
    yield laneKey(p,v,c) -> ms
    (checks ++ lanes).toMap

  def laneMs(c: Obj): Option[Long] = c.field("seconds").asNumber.map(_.value)
    .filter(n => n.signum >= 0 && n.doubleValue <= 86400).map(_.movePointRight(3).longValue)

  def previous(s: Preparation) = s.plan.deliveryPolicy.priorDurations ++ completed(s.plan,s.delivery)
  def slow(ms: Long,previous: Long) = previous > 0 && ms >= previous * 2 && ms - previous >= 5000
  def comparison(elapsed: Long,previous: Option[Long]): String = previous.fold("") { ms =>
    (if slow(elapsed,ms) then " | slow" else "") + s" | previous ${ms/1000.0}s"
  }

  private def label(command: String) =
    if Focused.recipe(command) then command.split("/n.py ").lastOption.getOrElse("recipe").take(110)
    else command.take(110)

  def turn(s: Preparation,t: EngineeringTurn,now: Long): Obj =
    val a = t.activity
    val sent = t.admission.map(_.number("observed_ms").longValue)
    val idle = a.flatMap(_.idleMs)
    val end = a.flatMap(_.releasedMs).getOrElse(now)
    val observed = if t.result.isEmpty then Some(now) else idle
    def elapsed(start: Option[Long],stop: Long) = start.filter(_ <= stop).map(ms => Num(stop-ms)).getOrElse(Null)
    val latest = (a.map(_.changedMs).toList ++ a.flatMap(_.releasedMs) ++ t.lastBusy.flatMap(_.field("observed_ms").asNumber.map(_.value.longValue)) ++ sent).maxOption
    val previousMs = a.flatMap(_.command).filter(Focused.recipe).flatMap(cmd => previous(s).get(focusKey(s.plan,cmd)))
    val remaining = for
      c <- t.clock
      seconds <- s.plan.deliveryPolicy.turnSeconds if !t.released
    yield Num((seconds * 1000L - (now - c.epochMs)).min(s.remainingMs).max(0L))
    val focused = t.result.flatMap(_.focused).getOrElse(Nil).map { check =>
      val name = Option.when(s.plan.deliveryPolicy.focused.contains(check.command))(label(check.command))
      Obj("command" -> name.map(Str(_)).getOrElse(Null),"duration_ms" -> check.durationMs.map(Num(_)).getOrElse(Null),
        "complete" -> Bool(check.complete),"shell_exit" -> check.exit.map(Num(_)).getOrElse(Null))
    }
    Obj("event" -> a.map(x => Str(x.event)).getOrElse(Null),
      "model_ms" -> observed.map(stop => elapsed(sent,stop)).getOrElse(Null),
      "release_wait_ms" -> elapsed(idle,end),"remaining_ms" -> remaining.getOrElse(Null),
      "last_change_ms" -> latest.map(Num(_)).getOrElse(Null),"unchanged_ms" -> elapsed(latest.filter(_ => !t.released),end),
      "command" -> a.flatMap(_.command).map(cmd => Str(label(cmd))).getOrElse(Null),
      "tool_elapsed_ms" -> elapsed(a.flatMap(_.ranMs),end),"previous_ms" -> previousMs.map(Num(_)).getOrElse(Null),
      "focused" -> Arr(focused*))

  def completedChecks(s: Preparation,t: EngineeringTurn): List[String] =
    t.result.flatMap(_.focused).getOrElse(Nil).filter(c => s.plan.deliveryPolicy.focused.contains(c.command)).map { c =>
      val elapsed = c.durationMs.fold("") { ms =>
        val prior = Option.when(Focused.recipe(c.command))(focusKey(s.plan,c.command)).flatMap(previous(s).get)
        s" | ${ms/1000.0}s" + comparison(ms,prior)
      }
      val outcome = c.exit.filter(_ => c.complete).fold("result unverified")(code => s"shell exit $code")
      s"${t.purpose.label} ${t.number} | focused check | ${label(c.command)}$elapsed | $outcome"
    }

  def line(s: Preparation,t: EngineeringTurn,now: Long): String =
    val row = turn(s,t,now)
    def ms(name: String) = row.field(name).asNumber.map(_.value.longValue)
    def seconds(name: String,suffix: String) = ms(name).fold("")(v => s" | ${v/1000}s $suffix")
    val check = row.field("command").asString.fold("")(cmd => " | " + cmd +
      seconds("tool_elapsed_ms","elapsed") + comparison(ms("tool_elapsed_ms").getOrElse(0L),ms("previous_ms")))
    val event = row.field("event").asString.fold("")(" | " + _)
    val remaining = if t.released then "" else seconds("unchanged_ms","since last observed change") + seconds("remaining_ms","remaining")
    s"${t.purpose.label} ${t.number}" + seconds("model_ms","model") + event + check + seconds("release_wait_ms","release") + remaining

  def status(s: Preparation,now: Long): Obj =
    val clock = s.time.filterNot(_.clockLost.contains(true))
    val wall = clock.flatMap(t => t.startedMs.map(start => t.pausedMs.getOrElse(now) - start)).filter(_ >= 0)
    val validation = s.delivery.validations.lastOption
    val current = validation.flatMap(v => v.observation.flatMap(_.durationMs)
      .orElse(v.startedMs.filter(_ => v.observation.isEmpty).map(now-_)))
    val running = validation.filter(v => v.phase == ValidationPhase.launch_possible)
    val limit = for
      v <- running
      ms <- current if ms >= 0
    yield Num((v.candidate.recipe.timeout * 1000L - ms).min(s.remainingMs).max(0L))
    val stream = running.flatMap(_.output).map(name => ValidationRun.base(s.plan).resolve(name).resolve("stderr"))
    val lanes = validation.toList.flatMap { v =>
      val prior = s.plan.deliveryPolicy.priorDurations ++
        completed(s.plan,s.delivery.copy(validations = s.delivery.validations.dropRight(1)))
      v.receipt.toList.flatMap(_.records("commands")).map { cmd =>
        val ms = laneMs(cmd)
        val prev = prior.get(laneKey(s.plan,v,cmd))
        cmd.select("id","exit").updated("duration_ms" -> ms.map(Num(_)).getOrElse(Null),
          "previous_ms" -> prev.map(Num(_)).getOrElse(Null),"slow" -> Bool(ms.exists(m => prev.exists(slow(m,_)))))
      }
    }
    Obj("wall_ms" -> wall.map(Num(_)).getOrElse(Null),
      "active_ms" -> clock.map(t => Num(t.measure(false,now).spentMs)).getOrElse(Null),
      "validation_remaining_ms" -> limit.getOrElse(Null),
      "validation_stderr_unchanged_ms" -> stream.flatMap(ValidationRun.unchanged(_,now)).map(Num(_)).getOrElse(Null),
      "validation_ms" -> current.filter(_ >= 0).map(Num(_)).getOrElse(Null),"lanes" -> Arr(lanes*))
