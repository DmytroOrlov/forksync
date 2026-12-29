package forksync

import java.nio.file.{Files,Path}
import zio.json.*
import zio.json.ast.Json.*
import DraftIO.*
import JournalJson.*

/** A separate, operator-selected direct process. The candidate's recipe,
  * model arguments and lane output cannot choose what executes on E.
  */
final case class UpstreamCheck(lane: String, workdir: String, argv: List[String], seconds: Int,
                               executableHash: String) derives JsonCodec:
  def verify(): Unit =
    val file = Path.of(argv.headOption.getOrElse(throw InvalidEvidence("comparison executable")))
    if file.toRealPath() != file || !Files.isExecutable(file) || ImplementAuthority.hash(file) != executableHash then
      reject("DIRECTED_AUTHORITY_CHANGED","upstream comparison executable changed")
  def fields = parse(this.toJson)

object UpstreamCheck:
  private case class Settings(lane: String,workdir: String,argv: List[String],seconds: Int) derives JsonDecoder
  def select(raw: String,checkout: String,publicLogs: List[String]): List[UpstreamCheck] =
    def invalid = reject("DIRECTED_SETTINGS_INVALID",
      "FORKSYNC_UPSTREAM_CHECKS needs unique public lane IDs, relative directories, literal argv with an absolute executable and 1–7200 seconds")
    val settings = raw.fromJson[List[Settings]].getOrElse(invalid)
    if settings.distinctBy(_.lane) != settings then invalid
    settings.map { s =>
      val dir = s.workdir
      if !publicLogs.contains(s.lane) || s.seconds <= 0 || s.seconds > ImplementAuthority.validationSeconds ||
          dir != "." && !dir.split("/",-1).forall(_.matches("[a-zA-Z0-9_+-][a-zA-Z0-9_.+-]*")) ||
          !s.argv.forall(_.matches("[a-zA-Z0-9_./:@+=-]+")) then invalid
      val exe = Path.of(s.argv.headOption.getOrElse(invalid))
      if !exe.isAbsolute || !Files.isRegularFile(exe) || !Files.isExecutable(exe) then invalid
      val real = exe.toRealPath()
      if real.startsWith(Path.of(checkout)) then invalid
      UpstreamCheck(s.lane,dir,real.toString :: s.argv.drop(1),s.seconds,ImplementAuthority.hash(real))
    }

final case class Comparison(after: Int,id: String,check: UpstreamCheck,source: Revision,
                            observation: Option[Execution] = None,stdoutTail: Option[String] = None,
                            stderrTail: Option[String] = None) derives JsonCodec:
  def fields = parse(this.toJson)
  def failed = valid && observation.exists(o => o.released && o.after == source.commit && o.error.isEmpty && o.exit > 0) &&
    List(stdoutTail,stderrTail).flatten.exists(_.strip().nonEmpty)
  def effect(p: DraftPlan) =
    val input = fields.select("after","id","check","source").add("authority_sha256",Str(p.hash))
    TurnEffect(id,"compare_upstream",input,observation.filter(_.released).map(_ => fields))
  def valid = observation.forall(o => o.pid > 1 && o.groups.contains(o.pid) &&
    o.before == source.commit && o.archive.isEmpty)
  def summary = fields.remove("stdoutTail").remove("stderrTail")

enum ReviewPhase derives JsonCodec:
  @jsonHint("returning") case Returning
  @jsonHint("returned") case Returned
  @jsonHint("reactivating") case Reactivating
  @jsonHint("authorized") case Authorized

/** The return and optional reactivation each have their own durable
  * intent. Only the exact returned result can receive review authority.
  */
final case class ReviewReturn(after: Int,scope: String,phase: ReviewPhase) derives JsonCodec:
  import ReviewPhase.*
  def effects(p: DraftPlan) =
    val prefix = p.id + "-review-" + after
    val intent = Obj("scope" -> Str(scope),"original" -> Str(p.source),"work" -> Str(p.work))
    TurnEffect(prefix,"return_for_review",intent,Option.unless(phase == Returning)(Obj("returned" -> Bool(true)))) ::
      Option.when(phase == Reactivating || phase == Authorized)(
        TurnEffect(prefix+"-authorize","authorize_review",intent,Option.when(phase == Authorized)(Obj("authorized" -> Bool(true))))).toList

object ReviewReturn:
  def scope(p: DraftPlan,d: Delivery): Option[String] = for
    v <- d.comparable
    receipt <- v.receipt
    turn <- d.turns.lastOption if turn.purpose == Purpose.Compare && turn.released
    x <- turn.dispatch if x.anchor == v.candidate.tip && x.manifest.field("latest_validation") == receipt &&
      x.manifest.field("upstream_comparisons") == d.comparisonEvidence
    result <- turn.result if result.report == "reproduced"
    decision <- result.decision
  yield identityHash(Obj("authority" -> Str(p.hash),"candidate" -> v.candidate.fields,"receipt" -> Str(identityHash(receipt)),
    "comparisons" -> d.comparisonEvidence,"assessment" -> decision,"dispatch" -> Str(x.hash)))
