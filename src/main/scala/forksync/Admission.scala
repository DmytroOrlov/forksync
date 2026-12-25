package forksync

import izumi.functional.bio.{F,IO2}
import JournalJson.*
import Phase.*

/** The effect belongs to the caller that committed its marker, never to
  * a caller that happened to read it. Work before these commits may be
  * repeated. Observation and safe release do not need spending authority.
  */
private[forksync] final class Admission[F[+_,+_]: IO2]:
  private type Result[A] = F[Diagnostic,A]
  private val invalid = Diagnostic("DIRECTED_ADMISSION_CHANGED","the pending operation changed. Reconcile before continuing")

  def reserve(s: Preparation,sequence: Long)(commit: EngineeringTurn => Result[Preparation]): Result[Preparation] =
    s.turn match
      case Some(t) if t.phase == Session && sequence >= 0 =>
        val prior = s.delivery.turns.filter(_.session == t.session).lastOption
        if prior.exists(_.cursor != Some(sequence)) then F.fail(Diagnostic("DIRECTED_HISTORY_CONFLICT","owned session cursor changed"))
        else if s.remainingMs <= 0 || s.plan.delivery.flatMap(_.maxTurns).exists(_ <= s.allTurns.count(_.reserved)) then
          F.fail(Diagnostic("DIRECTED_BUDGET","model reservation allowance exhausted"))
        else commit(t.copy(phase = Prepared,emptySequence = Some(sequence)))
      case _ => F.fail(invalid)

  def submit(s: Preparation)(inventory: => Result[List[String]], commit: EngineeringTurn => Result[Preparation])
      (send: Preparation => Result[Preparation]): Result[Preparation] =
    s.turn match
      case Some(t) if t.phase == Prepared =>
        for
          active <- inventory
          _ <- F.ifThenFail(active.nonEmpty)(Diagnostic("DIRECTED_WRITER_ACTIVE","private service active at final admission. No prompt sent"))
          _ <- F.ifThenFail(s.remainingMs <= 0)(Diagnostic("DIRECTED_BUDGET","active allowance exhausted before dispatch"))
          marker <- commit(t.copy(phase = PossiblyDispatched,
            admission = Some(EngineeringTurn.positive(t,s.plan,System.currentTimeMillis()))))
          result <- send(marker)
        yield result
      case _ => F.fail(invalid)

  def charge(s: Preparation,v: Validation,output: String)(capacity: => Result[Disk],
      commit: Validation => Result[Preparation]): Result[Preparation] =
    if !s.delivery.pendingValidation.contains(v) || v.charged then
      F.fail(Diagnostic("DIRECTED_VALIDATION_EXIT_LOST","possible launch. Never repeat an unobserved validation"))
    else for
      space <- capacity
      _ <- F.ifThenFail(!space.admissible)(Diagnostic("DIRECTED_DISK_RESERVE",space.description))
      _ <- F.ifThenFail(s.remainingMs <= 0 || s.plan.delivery.flatMap(_.maxRuns).exists(_ <= s.delivery.validations.count(_.charged)))(
        Diagnostic("DIRECTED_BUDGET","validation allowance exhausted"))
      charged <- commit(v.copy(phase = ValidationPhase.launch_possible,output = Some(output)))
    yield charged

  def install(old: String,tip: String)(read: => Result[Option[String]])(conditionalUpdate: => Result[Unit]): Result[Unit] =
    read.flatMap {
      case Some(`tip`) => F.unit
      case Some(`old`) =>
        conditionalUpdate.flatMap(_ => read).flatMap(actual => F.ifThenFail(!actual.contains(tip))(invalid))
      case _ => F.fail(Diagnostic("DIRECTED_DESTINATION_MOVED","destination changed before delivery"))
    }
