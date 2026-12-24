package forksync.probe

import zio.json.ast.Json
import Json.*
import JournalJson.*

enum Snapshot:
  case Missing
  case BeforeBatch(local: LocalState)
  case Latest(batch: Batch)

final case class LocalState(settingsRetained: Boolean, evidenceRecords: Int, measurement: Option[Obj])

enum BatchState:
  case Active, Hold, Accepted, Retired

final case class Batch(id: String, state: BatchState, operation: String, authority: Obj, details: Obj,
                       accepted: Option[Obj], pending: Option[Pending]):
  val config = authority.obj("config")
  val destination = config.text("destination_branch")
  val turns = details.records("turns")
  val checkpoints = details.records("checkpoints")
  val blocker = details.field("blocker").asObject
  val checkpoint = details.field("current_checkpoint").asObject.flatMap(_.field("commit").asString)

  def nextStep(locked: Boolean, rejection: Option[Obj]): NextStep =
    // An inherited descriptor may still hold the lock after controller exit.
    // Do not present a historical retry suggestion as permission to start.
    if locked && pending.isDefined then
      val warning = "repository lock held; do not start another controller"
      return NextStep(warning, warning)

    val matching = rejection.filter(reason => blocker.exists(_.text("code") == reason.text("code")))
    val preparing = pending.exists(_.effect.preparing)
    val action =
      if preparing then "Keep the checkout exclusive. Resume to verify shutdown and repeat admission before spending a validation run."
      else matching.flatMap(Rejections.resumeAction(this, _))
        .orElse(blocker.flatMap(_.field("next_action").asString)).getOrElse(operation)
    val hint = blocker match
      case Some(problem) =>
        val reason = matching.fold(problem.text("message"))(Rejections.summary)
        s"$reason → $action"
      case None if pending.nonEmpty && !preparing => "observe or reconcile the pending effect before resuming"
      case None => action
    NextStep(action, hint)

final case class NextStep(action: String, hint: String)

final case class Pending(id: String, created: Json, effect: Effect)

enum Effect(val kind: String):
  case Prompt(sent: Boolean, intent: Obj) extends Effect("prompt")
  case Validation(intent: Obj) extends Effect("validation")
  case Retire(reason: String) extends Effect("retire")
  case Other(name: String) extends Effect(name)

  // Charging a run and replacing 'preparing' happen in the same journal commit.
  // Older intents and contradictory launch evidence cannot prove non-dispatch.
  def preparing: Boolean = this match
    case Validation(intent) =>
      intent.field("phase") == Str("preparing") &&
        !List("process", "streams", "validation_observation", "validation_receipt").exists(intent.contains)
    case _ => false

final case class Activity(source: String, event: String, observations: Obj = Obj.empty):
  def fields: Obj = observations.updated("source" -> Str(source), "event" -> Str(event))
