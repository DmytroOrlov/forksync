package forksync

import izumi.functional.bio.{F,IO2}
import JournalJson.*
import Phase.*
import zio.json.ast.Json.Obj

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
        else for
          _ <- F.fromEither(s.reservationLimit.toLeft(()))
          _ <- F.ifThenFail(s.remainingMs <= 0)(Diagnostic("DIRECTED_BUDGET","active allowance exhausted before reservation"))
          saved <- commit(t.copy(phase = Prepared,emptySequence = Some(sequence)))
        yield saved
      case _ => F.fail(invalid)

  // Carry the identity through every restart. Even the last inventory
  // before the dispatch marker can introduce a previously unknown writer.
  def running(sessions: List[String],jobs: String => Result[List[Obj]]): Result[List[(String,List[Obj])]] =
    F.traverse(sessions)(sid => jobs(sid).map(rows => sid -> rows)).map(_.filter(_._2.nonEmpty))

  def submit(s: Preparation)(inventory: => Result[List[String]], jobs: String => Result[List[Obj]],
      commit: EngineeringTurn => Result[Preparation])
      (send: Preparation => Result[Preparation]): Result[Preparation] =
    s.turn match
      case Some(t) if t.phase == Prepared =>
        for
          live <- running(t.session :: t.peers,jobs)
          active <- inventory
          result <- if active.nonEmpty then commit(t.busy(active,"active",Nil))
            else if live.nonEmpty then commit(t.busy(live.map(_._1),"jobs",live.flatMap(_._2.map(_.text("id")))))
            else for
              // An earlier controller may have reserved a now futile repair.
              _ <- F.fromEither(s.reservationLimit.toLeft(()))
              _ <- F.ifThenFail(s.remainingMs <= 0)(Diagnostic("DIRECTED_BUDGET","active allowance exhausted before dispatch"))
              marker <- commit(t.drained.copy(phase = PossiblyDispatched,
                admission = Some(EngineeringTurn.positive(t,s.plan,System.currentTimeMillis()))))
              result <- send(marker)
            yield result
        yield result
      case _ => F.fail(invalid)

  def charge(s: Preparation,v: Validation,output: String)(capacity: => Result[Disk],
      commit: Validation => Result[Preparation]): Result[Preparation] =
    if !s.delivery.pendingValidation.contains(v) || v.charged then
      F.fail(Diagnostic("DIRECTED_VALIDATION_EXIT_LOST","possible launch. Never repeat an unobserved validation"))
    else for
      _ <- F.fromEither(s.launchLimit.toLeft(()))
      space <- capacity
      _ <- F.ifThenFail(!space.admissible)(Diagnostic("DIRECTED_DISK_RESERVE",space.description))
      _ <- F.ifThenFail(s.remainingMs <= 0)(Diagnostic("DIRECTED_BUDGET","active allowance exhausted before validation"))
      charged <- commit(v.copy(phase = ValidationPhase.launch_possible,output = Some(output)))
    yield charged

  def install(old: String,tip: String)(read: => Result[Option[String]])(conditionalUpdate: => Result[Unit]): Result[Unit] =
    read.flatMap {
      case Some(`tip`) => F.unit
      case Some(`old`) =>
        conditionalUpdate.flatMap(_ => read).flatMap(actual => F.ifThenFail(!actual.contains(tip))(invalid))
      case _ => F.fail(Diagnostic("DIRECTED_DESTINATION_MOVED","destination changed before delivery"))
    }
