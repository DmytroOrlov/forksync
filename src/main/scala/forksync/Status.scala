package forksync

import zio.json.ast.Json
import Json.*
import JournalJson.*

enum Snapshot:
  case Missing
  case BeforeBatch(local: LocalState)
  case Latest(batch: Batch)
  case ScalaDraft(state: Preparation)

  // A status invocation may poll a dispatched prompt only once.
  def hasDispatchedPrompt: Boolean = this match
    case Latest(batch) => batch.pending.exists {
      case Pending(_, _, Effect.Prompt(true, _)) => true
      case _ => false
    }
    case _ => false

final case class LocalState(settingsRetained: Boolean, evidenceRecords: Int, measurement: Option[Obj])

enum RepositoryLock:
  case Free(lastOwnerWrite: Option[java.nio.file.attribute.FileTime])
  case Unknown
  case Held(metadata: Option[Obj])

  def owner: Option[Obj] = this match
    case Held(metadata) => metadata
    case _ => None

  def warning: Option[String] = this match
    case Free(_) => None
    case Held(_) => Some("repository lock held; do not start another controller")
    case Unknown => Some("repository lock state unknown; do not start another controller")

enum BatchState(val code: String):
  case Active extends BatchState("active")
  case Hold extends BatchState("hold")
  case Accepted extends BatchState("accepted")
  case Retired extends BatchState("retired")

final case class Blocker(code: String, message: Option[String], nextAction: Option[String], stopped: Boolean)

final case class Batch(id: String, state: BatchState, operation: String, authority: Obj, details: Obj,
                       accepted: Option[Obj], pending: Option[Pending]):
  val config = authority.obj("config")
  val destination = config.text("destination_branch")
  val turns = details.records("turns")
  val checkpoints = details.records("checkpoints")
  val blocker = details.field("blocker").asObject.map { fields =>
    Blocker(fields.text("code"), fields.field("message").asString, fields.field("next_action").asString,
      fields.field("release").asObject.exists(_.field("work") == Str("stopped")))
  }
  val checkpoint = details.field("current_checkpoint").asObject.flatMap(_.field("commit").asString)

  val retirementReason: Option[String] =
    if state == BatchState.Retired then Some(details.text("retirement_reason"))
    else pending.collect { case Pending(_, _, Effect.Retire(reason)) => reason }

  def nextStep(lock: RepositoryLock, rejection: Option[Obj]): NextStep =
    // A child can inherit the descriptor and outlive the recorded controller.
    lock.warning match
      case Some(warning) => NextStep(warning)
      case None if state == BatchState.Retired => NextStep("use directed init for a separately authorized batch")
      case None if retirementReason.isDefined => NextStep("retry directed retire with the same run ID and reason")
      case None => continuation(rejection.flatMap(Rejections.guidance(this, _)))

  private def continuation(matching: Option[Rejections.Guidance]): NextStep =
    val preparing = pending.exists(_.effect == Effect.PreparingValidation)
    val action =
      if preparing then "Keep the checkout exclusive. Resume to verify shutdown and repeat admission before spending a validation run."
      else matching.flatMap(_.resume)
        .orElse(blocker.flatMap(_.nextAction)).getOrElse(operation)
    val hint = blocker match
      case Some(problem) =>
        val reason = matching.map(_.summary).orElse(problem.message).getOrElse(throw InvalidEvidence("blocker.message"))
        s"$reason → $action"
      case None if pending.nonEmpty && !preparing => "observe or reconcile the pending effect before resuming"
      case None => action
    NextStep(action, hint)

final case class NextStep(action: String, hint: String)

object NextStep:
  def apply(action: String): NextStep = NextStep(action, action)

final case class Pending(id: String, created: Double, effect: Effect)

enum Effect(val kind: String):
  case Prompt(sent: Boolean, intent: Obj) extends Effect("prompt")
  case PreparingValidation extends Effect("validation")
  case Validation(intent: Obj) extends Effect("validation")
  case Retire(reason: String) extends Effect("retire")
  case Other(name: String) extends Effect(name)

object Effect:
  // Charging a run and replacing 'preparing' happen in the same journal commit.
  // Older intents and contradictory launch evidence cannot prove non-dispatch.
  def validation(intent: Obj): Effect =
    val launchEvidence = List("process", "streams", "validation_observation", "validation_receipt")
    if intent.field("phase") == Str("preparing") && !launchEvidence.exists(intent.contains) then PreparingValidation
    else Validation(intent)

final case class Activity(source: String, event: String, observations: Obj = Obj.empty):
  def fields: Obj = observations.updated("source" -> Str(source), "event" -> Str(event))
