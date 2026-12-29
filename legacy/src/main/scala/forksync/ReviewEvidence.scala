package forksync

import zio.json.ast.Json
import Json.*
import JournalJson.*

/** A turn is indivisible evidence. A failed repeat spoils that control
  * for the whole turn, including a PASS rejected for another reason.
  */
private object ReviewEvidence:
  final case class Control(position: Int, line: String, producers: List[Obj], checkout: String):
    private def declared(fact: Obj) = producers.exists(op => op.contains("command") && Focused.matches(fact,op,checkout))
    def witness(fact: Obj) = declared(fact) && fact.field("success") == Bool(true) &&
      fact.text("output").linesIterator.contains(line)
    def contradicts(fact: Obj) = declared(fact) && !witness(fact)
    val lanes = producers.flatMap(_.field("lane").asString)
    def describe = s"control $position requires ${render(Str(line))} from ${render(Arr(producers*))}"
    def eligible(f: Obj, attempts: List[Obj], approved: List[String], purpose: Purpose,
                 validatedAfter: Option[Int], logs: Map[String,Set[String]]): List[String] =
      val applicable = attempts.filter(_.field("applicable") == Bool(true))
      val reopened = if f.field("reopened") == Null then 0 else f.positiveInt("reopened")
      val lastConflict = applicable.filter(contradicts).map(_.positiveInt("number")).maxOption.getOrElse(0)
      val after = math.max(reopened,lastConflict)
      val prior = applicable.filter { w =>
        w.positiveInt("number") > after && witness(w) && (reopened == 0 || w.field("review") == Bool(true) ||
          w.field("addressed").asArray.exists(_.contains(f.field("id"))))
      }.map(_.text("ref"))
      val current = Option.when(approved.exists(cmd => !Focused.planOnly(cmd) && declared(Obj("command" -> Str(cmd),"workdir" -> Str(".")))))("current")
      val profile = if purpose == Purpose.Readiness then Option.when(lanes.nonEmpty)("scheduled").toList
        else lanes.filter(lane => validatedAfter.exists(_ >= after) && logs.get(lane).exists(_(line))).map("lane:" + _)
      (current.toList ++ prior ++ profile).distinct

  def controls(f: Obj,checkout: String): List[Control] =
    val ops = f.records("operations")
    f.required("observations").asArray.getOrElse(throw InvalidEvidence("observations")).toList.zipWithIndex.map { (line,i) =>
      Control(i+1,line.asString.getOrElse(throw InvalidEvidence("observation")),
        ops.filter(_.get("controls").forall(_.asArray.exists(_.contains(Num(i+1))))),checkout)
    }

  def offer(f: Obj,attempts: List[Obj],approved: List[String],purpose: Purpose,checkout: String,
            validatedAfter: Option[Int],logs: Map[String,Set[String]]): Obj =
    val items = controls(f,checkout)
    val options = items.map(_.eligible(f,attempts,approved,purpose,validatedAfter,logs))
    val scheduled = options.nonEmpty && options.forall(_.contains("scheduled"))
    val offered = options.map(_.filter(s => s != "scheduled" || scheduled))
    Obj("sources" -> Arr(offered.flatten.distinct.map(Str(_))*),
      "per_control" -> Arr(offered.map(row => Arr(row.map(Str(_))*))*),
      "observations" -> f.field("observations"),"operations" -> f.field("operations"))

  def verify(x: Dispatch,f: Obj,basis: Json,checks: List[Focused],eligible: List[String]): Either[String,List[Obj]] =
    val m = x.manifest
    val key = f.text("ref")
    val items = controls(f,m.field("checkout").asString.getOrElse("."))
    val selected = basis.asString.map(b => List.fill(items.size)(Str(b))).orElse(basis.asArray.map(_.toList))
    val attempts = checks.map(_.fact)
    val options = m.obj("resolution_bases").obj(key).recordsOfSources
    for
      _ <- Either.cond(items.nonEmpty && items.forall(_.producers.nonEmpty),(),s"$key needs observations and operations from IMPLEMENT")
      sources <- selected.filter(_.size == items.size).toRight(s"$key needs exactly ${items.size} bases in control order")
      proof <- items.zip(sources).foldLeft[Either[String,List[Obj]]](Right(Nil)) { case (prior,(item,value)) =>
        val reason = s"$key ${item.describe}"
        for
          acc <- prior
          source <- value.asString.toRight(reason)
          _ <- Either.cond(!attempts.exists(item.contradicts),(),s"$reason. Contrary or incomplete repeat in this turn. Obtain a later observation")
          allowed <- options.lift(item.position-1).toRight(reason)
          _ <- Either.cond(allowed.contains(Str(source)) && (source != "scheduled" || basis == Str("scheduled") && x.purpose == Purpose.Readiness),
            (),s"$reason. Eligible sources ${render(Arr(allowed*))}")
          witness <- if source == "current" then checks.zipWithIndex.find((c,_) => eligible.contains(c.command) && item.witness(c.fact))
              .map((c,i) => Obj("index" -> Num(i),"assistant" -> Str(c.assistant),"tool" -> Str(c.call),"fact_sha256" -> Str(identityHash(c.fact))))
              .toRight(if attempts.exists(item.witness) then s"$reason. The frozen F0 recipe differs from this candidate" else reason)
            else if source.startsWith("W") then m.records("focused_commands").find(_.field("ref") == value)
              .map(_.select("turn","receipt_sha256","index","fact_sha256")).toRight(reason)
            else if source.startsWith("lane:") then Right(m.obj("latest_validation").select("receipt_id","archive_sha256"))
            else Right(Obj.empty)
        yield witness.updated("control" -> Num(item.position),"basis" -> value) :: acc
      }
    yield proof.reverse

  extension (offer: Obj)
    private def recordsOfSources: List[List[Json]] =
      offer.required("per_control").asArray.toList.flatMap(_.toList.map(_.asArray.toList.flatMap(_.toList)))
