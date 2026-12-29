package forksync

import java.nio.ByteBuffer
import java.nio.file.{Files, LinkOption, Path}
import java.sql.{Connection, ResultSet}
import java.util.Base64
import org.sqlite.SQLiteConfig
import scala.util.Using
import zio.json.*
import zio.json.ast.Json.*
import DraftIO.*
import DraftStep.*
import JournalJson.*

/** The directed tables remain the sole account of ownership and progress.
  * Mark the SQLite file as well as the approval so resume never opens a
  * Python journal for writing, even to initialize a missing table.
  */
private[forksync] object DraftJournal:
  val applicationId = 0x46534431 // FSD1
  private val schema = List(
    s"PRAGMA application_id=$applicationId",
    """CREATE TABLE batches(batch_id TEXT PRIMARY KEY, project_id TEXT NOT NULL,
      status TEXT NOT NULL CHECK(status IN ('active','hold','accepted','retired')),
      authority_json TEXT NOT NULL, authority_sha256 TEXT NOT NULL, next_operation TEXT NOT NULL, details_json TEXT NOT NULL)""",
    """CREATE UNIQUE INDEX unresolved_batch ON batches ((1))
      WHERE status NOT IN ('accepted','retired') OR next_operation != 'done'""",
    """CREATE TABLE effects(effect_id TEXT PRIMARY KEY, batch_id TEXT NOT NULL REFERENCES batches,
      kind TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','completed','abandoned_not_dispatched')),
      intent_json TEXT NOT NULL, observed_json TEXT, created_at REAL NOT NULL, completed_at REAL)""",
    "CREATE UNIQUE INDEX pending_effect ON effects ((1)) WHERE status='pending'",
    "CREATE TABLE accepted_state(project_id TEXT PRIMARY KEY, value_json TEXT NOT NULL)",
    "CREATE TABLE local_state(key TEXT PRIMARY KEY, value_json TEXT NOT NULL)")

  private def check(value: Boolean): Unit = if !value then throw InvalidEvidence("inconsistent preparation")
  private def json(o: Obj) = render(o, compact = true)
  private def intent(s: Preparation, step: DraftStep): Obj =
    val p = s.plan
    val data = step match
      case Destination => Obj("branch" -> Str(p.destination), "old" -> p.previous.map(Str(_)).getOrElse(Null), "new" -> Str(p.fork))
      case Draft => Obj("anchor" -> Str(p.fork), "base" -> Str(p.base), "endpoint" -> Str(p.endpoint),
        "namespace" -> Str(p.namespace), "expected_refs" -> Obj.empty).merge(s.draft.fold(Obj.empty)(_.pinned))
      case Activate => Obj("branch" -> Str(p.work), "old" -> Str(p.source), "old_head" -> Str(p.fork),
        "old_work_tip" -> Null, "new" -> Str(s.prepared.commit))
      case Prepared => throw InvalidEvidence("no effect after activation")
    data.add("authority_sha256", Str(p.hash))

  private def observed(s: Preparation, step: DraftStep): Obj = step match
    case Destination => Obj("destination_tip" -> Str(s.plan.fork))
    case Draft => Obj("retained" -> Obj(s.prepared.refs(s.plan).toList.map((name, oid) => name -> Str(oid))*))
    case Activate => Obj("branch" -> Str(s.plan.work), "commit" -> Str(s.prepared.commit), "tree" -> Str(s.prepared.tree))
    case Prepared => throw InvalidEvidence("no effect after activation")

  private def decodeDraft(intent: Obj, width: Int): Option[Provisional] = intent.get("draft_commit").map { _ =>
    val raw = intent.text("merge_base64")
    val bytes = try Base64.getDecoder.decode(raw) catch case _: IllegalArgumentException => throw InvalidEvidence("merge")
    val code = intent.number("exit_code")
    check(code == java.math.BigDecimal.ZERO || code == java.math.BigDecimal.ONE)
    val evidence = MergeEvidence.parse(bytes, code.intValue(), width).fold(_ => throw InvalidEvidence("merge"), identity)
    val commit = intent.text("draft_commit")
    check(commit.matches(s"[a-f0-9]{$width}"))
    val restored = intent.get("restored_authority").map { item =>
      val value = render(item).fromJson[RestoredAuthority].fold(_ => throw InvalidEvidence("draft authority"),identity)
      check(value.tree.matches(s"[a-f0-9]{$width}") && value.tree != evidence.tree && value.paths.nonEmpty &&
        value.paths == value.paths.distinct.sorted && value.paths.forall(ImplementAuthority.governingPaths.contains))
      value
    }
    Provisional(commit, evidence, raw, restored)
  }

  // Decode and cross-check all three receipts, including the original pinned
  // bytes. A checkpoint is insufficient to infer the next permitted effect.
  def read(c: Connection): Preparation = Using.Manager { use =>
    def query(sql: String) = use(use(c.createStatement()).executeQuery(sql))
    def field(r: ResultSet, name: String) = Option(r.getString(name)).getOrElse(throw InvalidEvidence(name))
    check(!query("SELECT 1 FROM local_state LIMIT 1").next())
    check(!query("SELECT 1 FROM sqlite_master WHERE type IN ('trigger','view')").next())
    val row = query("SELECT * FROM batches ORDER BY rowid")
    var latest = Option.empty[Preparation]
    var accepted = Option.empty[Obj]
    while row.next() do
      val state = decodeBatch(c,row)
      val prior = latest
      check(prior.forall(_.delivery.done))
      check(state.plan.delivery.flatMap(_.predecessor) == prior.map(_.plan.id))
      prior.foreach { old =>
        check(old.plan.endpoint == state.plan.base && old.delivery.candidate.exists(_.tip.commit == state.plan.fork) &&
          old.plan.destination == state.plan.destination && state.plan.source == state.plan.destination &&
          old.plan.checkout == state.plan.checkout && old.plan.repository == state.plan.repository &&
          state.plan.delivery.flatMap(_.baseline) == old.delivery.baseline)
      }
      latest = Some(state)
      state.delivery.acceptedPair(state.plan).foreach(value => accepted = Some(value))
    val pair = query("SELECT * FROM accepted_state")
    accepted.foreach(a => check(pair.next() && field(pair,"project_id") == "scala" && field(pair,"value_json") == json(a)))
    check(!pair.next() && !query("SELECT 1 FROM effects LEFT JOIN batches USING(batch_id) WHERE batches.batch_id IS NULL").next())
    latest.getOrElse(throw InvalidEvidence("missing batch"))
  }.get

  private def decodeBatch(c: Connection,row: ResultSet): Preparation = Using.Manager { use =>
    def field(r: ResultSet, name: String) = Option(r.getString(name)).getOrElse(throw InvalidEvidence(name))
    val approved = DraftPlan.decode(parse(field(row, "authority_json")))
    val details = field(row, "details_json")
    val data = parse(details)
    val delivery = approved.delivery.fold(Delivery()) { _ =>
      render(data.obj("delivery"),compact = true).fromJson[Delivery].fold(_ => throw InvalidEvidence("delivery"),identity)
    }
    val p = approved.copy(preparedTools = delivery.setup.flatMap(_.tools))
    check(field(row, "authority_sha256") == p.hash && field(row, "batch_id") == p.id && field(row, "project_id") == "scala")
    val status = field(row, "status")
    val operation = field(row, "next_operation")
    val step = DraftStep.values.find(_.name == operation).getOrElse(Prepared)
    val hold = data.field("blocker").asObject.map(d => Diagnostic(d.text("code"), d.text("message")))
    val sql = use(c.prepareStatement("SELECT *, typeof(created_at) AS created_type, typeof(completed_at) AS completed_type FROM effects WHERE batch_id=? ORDER BY rowid"))
    sql.setString(1,p.id)
    val rows = use(sql.executeQuery())
    def times(pending: Boolean): Unit =
      for name <- List("created") ++ Option.unless(pending)("completed") do
        check(Set("integer","real")(field(rows, name + "_type")))
        val seconds = rows.getDouble(name + "_at")
        check(seconds.isFinite && seconds > 0 && seconds < 253402300800L)
      check(Option(rows.getString("completed_at")).isEmpty == pending)
    var draft = Option.empty[Provisional]
    for op <- DraftStep.prefix(step) do
      val pending = op == step
      check(rows.next() && field(rows, "batch_id") == p.id && field(rows, "kind") == op.name)
      val record = field(rows, "intent_json")
      if op == Draft then draft = decodeDraft(parse(record), p.fork.length)
      if op == Activate then check(draft.nonEmpty)
      val s = Preparation(p, step, draft)
      check(field(rows, "effect_id") == s.effectId(op) && json(intent(s, op)) == record)
      check(field(rows, "status") == (if pending then "pending" else "completed"))
      times(pending)
      if !pending && op == Draft then check(draft.nonEmpty)
      check(Option(rows.getString("observed_json")) == Option.unless(pending)(json(observed(s, op))))
    val turn = data.get("implementation").map { item =>
      check(step == Prepared && p.runtime.nonEmpty && draft.nonEmpty)
      EngineeringTurn.decode(item.asObject.getOrElse(throw InvalidEvidence("turn")), p, draft.getOrElse(throw InvalidEvidence("missing draft")))
    }
    p.delivery.foreach { policy =>
      val progress = delivery
      check(progress.turns.isEmpty && progress.runs.isEmpty || step == Prepared)
      // The final canonical details comparison covers the original encoding.
      progress.turns.foreach { t =>
        check(t.complete && t.sent)
        EngineeringTurn.validate(t,p,draft.getOrElse(throw InvalidEvidence("missing draft")))
      }
      val all = progress.turns ++ turn
      if progress.turns.nonEmpty || progress.runs.nonEmpty then
        ProcedureRun.checkHistory(p,progress,draft.getOrElse(throw InvalidEvidence("missing draft")))
      check(all.isEmpty || policy.prepareInputs.isEmpty || progress.setup.exists(_.passed))
      check(all.zipWithIndex.forall((t,i) => t.number == i+1) && all.distinctBy(_.message) == all && all.distinctBy(_.attempt) == all)
      check(progress.shapes.forall(s => s.after > 0 && s.after <= progress.turns.size && (!s.adopted || s.candidate.nonEmpty)))
      check(progress.validations.forall(v => v.id.matches("v-[0-9a-f]{32}") && v.after > 0 && v.after <= progress.turns.size &&
        v.output.forall(_.matches("validation-[0-9]+")) && v.charged == v.output.isDefined &&
        (v.phase == ValidationPhase.linked || v.phase == ValidationPhase.observed) == v.observation.isDefined &&
        (v.phase == ValidationPhase.linked) == v.receipt.isDefined && v.pid.forall(_ > 1)))
      check(progress.probes.distinctBy(_.check.lane) == progress.probes && progress.probes.forall(c =>
        c.id.matches("e-[0-9a-f]{32}") && c.source.commit == p.endpoint && c.valid &&
        p.deliveryPolicy.upstream.contains(c.check) && progress.validations.exists(v =>
          v.after == c.after && v.targets.contains(c.check.lane))))
      check(progress.handoffs.forall(r => r.after > 0 && r.after <= progress.turns.size &&
        ReviewReturn.scope(p,progress.before(r.after)).contains(r.scope)))
      check(!progress.accepted || progress.candidate.nonEmpty &&
        (progress.validations.lastOption.exists(_.green) || progress.permission.isDefined))
    }
    val time = p.delivery.map { _ =>
      val used = render(data.obj("active_time")).fromJson[ActiveTime].fold(_ => throw InvalidEvidence("time"),identity)
      check(used.spentMs >= 0 && (used.sinceMs.isDefined || delivery.done || delivery.awaiting || hold.isDefined))
      used
    }
    val current = Preparation(p, step, draft, hold, turn, delivery,time)
    for e <- current.effects do
      check(rows.next() && field(rows,"batch_id") == p.id && field(rows,"effect_id") == e.id && field(rows,"kind") == e.kind)
      check(field(rows,"intent_json") == json(e.intent) && Option(rows.getString("observed_json")) == e.observed.map(json))
      check(field(rows,"status") == (if e.observed.isEmpty then "pending" else "completed"))
      times(e.observed.isEmpty)
    check(current.operation == operation)
    check(!rows.next() && current.status == status && json(current.details) == details)
    check(step != Prepared || hold.isEmpty || p.runtime.nonEmpty)
    current
  }.get

  private def transaction[A](path: Path)(body: Connection => A): A = Using.Manager { use =>
    val config = new SQLiteConfig()
    config.setBusyTimeout(1000)
    val c = use(config.createConnection("jdbc:sqlite:" + path.toUri.toASCIIString + "?mode=rw"))
    val sql = use(c.createStatement())
    sql.execute("PRAGMA trusted_schema=OFF")
    sql.execute("PRAGMA foreign_keys=ON")
    sql.execute("PRAGMA synchronous=FULL")
    sql.execute("BEGIN IMMEDIATE")
    val result = body(c)
    sql.execute("COMMIT")
    result
  }.get

  private def update(c: Connection, sql: String, params: String*): Unit =
    Using.resource(c.prepareStatement(sql)) { stmt =>
      params.zipWithIndex.foreach((value, i) => stmt.setString(i + 1, value))
      check(stmt.executeUpdate() == 1)
    }

  private def begin(c: Connection, s: Preparation): Unit = s.pending.foreach { step =>
    update(c, "INSERT INTO effects VALUES(?,?,?,'pending',?,NULL,unixepoch('subsec'),NULL)",
      s.effectId(step), s.plan.id, step.name, json(intent(s, step)))
  }

  // Publish the approval and first intent together. A lost initialization
  // before the rename leaves no authoritative batch and cannot have run Git.
  def predecessor(lock: WriteLock): Option[Preparation] =
    lock.checkPriorWork()
    if !exists(lock.db) then
      lock.fresh()
      None
    else
      verifyHeader(lock)
      val previous = transaction(lock.db)(read)
      if !previous.delivery.done || previous.plan.repository != lock.identity || previous.plan.checkout != lock.repo.root.toString then
        reject("DIRECTED_REPOSITORY_OWNED","only an accepted and returned Scala delivery permits the next update")
      Some(previous)

  private def initial(plan: DraftPlan) =
    val now = System.currentTimeMillis()
    Preparation(plan,Destination,None,time = plan.delivery.map(_ => ActiveTime(0L,Some(now),startedMs = Some(now))))

  def create(lock: WriteLock, plan: DraftPlan, prior: Option[Preparation]): Unit =
    if prior.isDefined then
      lock.checkPriorWork()
      verifyHeader(lock)
      transaction(lock.db) { c =>
        check(prior.contains(read(c)) && prior.exists(_.delivery.done))
        val s = initial(plan)
        update(c, "INSERT INTO batches VALUES(?,'scala','active',?,?,?,?)",
          plan.id, json(plan.authority), plan.hash, Destination.name, json(s.details))
        begin(c,s)
        check(read(c) == s)
      }
    else initialize(lock,plan)

  private def initialize(lock: WriteLock, plan: DraftPlan): Unit =
    lock.fresh()
    val root = lock.repo.journal
    mkdir(root)
    val file = Files.createTempFile(root, ".initial-", ".db")
    try
      val state = initial(plan)
      transaction(file) { c =>
        Using.resource(c.createStatement())(stmt => schema.foreach(q => stmt.execute(q)))
        update(c, "INSERT INTO batches VALUES(?,'scala','active',?,?,?,?)",
          plan.id, json(plan.authority), plan.hash, Destination.name, json(state.details))
        begin(c, state)
      }
      lock.fresh()
      Files.move(file, lock.db)
      Using.resource(java.nio.channels.FileChannel.open(root))(_.force(true))
    finally Files.deleteIfExists(file)

  def open(lock: WriteLock, id: String): DraftJournal =
    lock.checkPriorWork()
    if !exists(lock.db) then reject("DIRECTED_BATCH_MISSING", "no Scala preparation in this checkout")
    verifyHeader(lock)
    new DraftJournal(lock,id,key(lock.db))

  private def verifyHeader(lock: WriteLock): Unit =
    val header = Using.resource(Files.newInputStream(lock.db, LinkOption.NOFOLLOW_LINKS))(_.readNBytes(72))
    if header.length != 72 || ByteBuffer.wrap(header).getInt(68) != applicationId then
      reject("DIRECTED_FOREIGN_BATCH", "resume requires a Scala draft. Existing directed state was left intact")

/** Each transition returns only after commit. A caller which did not
  * observe its return must open the store again before deciding anything.
  */
private[forksync] trait DraftStore:
  def enter(): Preparation
  def current(): Preparation
  def verify(expected: Preparation): Unit
  def stopped(problem: Diagnostic): Preparation
  def pin(s: Preparation,draft: Provisional): Preparation
  def complete(s: Preparation): Preparation
  def record(s: Preparation,turn: EngineeringTurn): Preparation
  def advance(s: Preparation,progress: Delivery): Preparation

private[forksync] final class DraftJournal private (lock: WriteLock, id: String, dbKey: String) extends DraftStore:
  import DraftJournal.*

  private def withCurrent[A](body: (Connection, Preparation) => A): A =
    lock.verify()
    if key(lock.db) != dbKey then unsafe("directed database was replaced")
    transaction(lock.db) { c =>
      val s = read(c)
      if s.plan.id != id || s.plan.checkout != lock.repo.root.toString || s.plan.repository != lock.identity then
        reject("DIRECTED_BATCH_MISMATCH", "resume requires the exact current run ID and original checkout")
      body(c, s)
    }

  def enter(): Preparation = withCurrent { (c,state) =>
    // Identify an incompatible pending delivery before even restarting
    // its active clock. Reading the old journal grants no new authority.
    if state.historicalHold.isDefined || state.delivery.awaiting then state
    else if state.time.exists(_.sinceMs.isEmpty) && !state.delivery.done then
      val active = state.measure()
      update(c,"UPDATE batches SET details_json=? WHERE batch_id=?",json(active.details),id)
      active
    else state
  }
  def current(): Preparation = withCurrent((_, s) => s)
  def verify(expected: Preparation): Unit = check(current() == expected)

  // A known refusal is different from a crash with no acknowledgement.
  // Neither changes the pending intent or authorizes a different retry.
  def stopped(problem: Diagnostic): Preparation = withCurrent { (c, actual) =>
    if actual.delivery.done || actual.plan.delivery.isEmpty && actual.pending.isEmpty && (actual.plan.runtime.isEmpty || actual.turn.exists(_.complete)) || problem.security then actual
    else
      val original = actual.turn.filter(_.phase == Phase.Complete).flatMap(_.failure).flatMap(f => actual.hold.filter(_.code == f.code))
      val held = actual.copy(hold = original.orElse(Some(problem))).measure(!actual.writersReleased)
      update(c, "UPDATE batches SET status=?, details_json=? WHERE batch_id=?", held.status,json(held.details),id)
      held
  }

  def pin(s: Preparation, draft: Provisional): Preparation = withCurrent { (c, actual) =>
    check(actual == s && s.step == Draft && s.draft.isEmpty)
    val pinned = s.copy(draft = Some(draft), hold = None).measure()
    update(c, "UPDATE effects SET intent_json=? WHERE status='pending'", json(intent(pinned, Draft)))
    update(c, "UPDATE batches SET status='active', details_json=? WHERE batch_id=?", json(pinned.details),id)
    pinned
  }

  // The receipt and the next intent always commit together. Neither this
  // transaction nor the one pinning a draft spans a Git call or user input.
  def complete(s: Preparation): Preparation = withCurrent { (c, actual) =>
    check(actual == s)
    val next = s.step.next.getOrElse(throw InvalidEvidence("already activated"))
    val updated = s.copy(step = next, hold = None).measure()
    update(c, "UPDATE effects SET status='completed', observed_json=?, completed_at=unixepoch('subsec') WHERE status='pending'",
      json(observed(s, s.step)))
    update(c, "UPDATE batches SET status='active', next_operation=?, details_json=? WHERE batch_id=?", updated.operation, json(updated.details),id)
    begin(c, updated)
    updated
  }

  // All entry points compare the entire authorized state under BEGIN
  // IMMEDIATE. A caller may send only after this method returns from COMMIT.
  def record(s: Preparation, turn: EngineeringTurn): Preparation =
    persist(s,s.copy(turn = Some(turn), hold = if turn.complete then turn.failure else None))

  def advance(s: Preparation, progress: Delivery): Preparation =
    check(s.plan.delivery.isDefined && s.turn.forall(_.complete))
    val bound = s.plan.copy(preparedTools = progress.setup.flatMap(_.tools))
    persist(s,s.copy(plan = bound,delivery = progress, turn = None, hold = None))

  private def persist(s: Preparation,proposed: Preparation): Preparation = withCurrent { (c, actual) =>
    val next = proposed.measure(!proposed.delivery.done && !proposed.delivery.awaiting)
    check(actual == s && s.step == Prepared && s.plan.runtime.isDefined)
    if !s.delivery.accepted && next.delivery.accepted then
      update(c,"INSERT INTO accepted_state VALUES('scala',?) ON CONFLICT(project_id) DO UPDATE SET value_json=excluded.value_json",
        json(next.delivery.acceptedPair(s.plan).getOrElse(throw InvalidEvidence("missing accepted pair"))))
    val previous = s.effects
    val effects = next.effects
    check(effects.startsWith(previous.takeWhile(_.observed.isDefined)) &&
      effects.size >= previous.size && effects.size <= previous.size + 1)
    previous.find(_.observed.isEmpty).foreach { old =>
      val e = effects(previous.size - 1)
      check(e.id == old.id)
      e.observed match
        case Some(receipt) =>
          update(c, """UPDATE effects SET intent_json=?, status='completed', observed_json=?, completed_at=unixepoch('subsec')
            WHERE effect_id=? AND status='pending' AND intent_json=?""", json(e.intent), json(receipt), old.id, json(old.intent))
        case None =>
          update(c, "UPDATE effects SET intent_json=? WHERE effect_id=? AND status='pending' AND intent_json=?",
            json(e.intent), old.id, json(old.intent))
    }
    effects.drop(previous.size).foreach { e =>
      check(e.observed.isEmpty)
      update(c, "INSERT INTO effects VALUES(?,?,?,'pending',?,NULL,unixepoch('subsec'),NULL)",
        e.id, id, e.kind, json(e.intent))
    }
    update(c, "UPDATE batches SET status=?, next_operation=?, details_json=? WHERE batch_id=?",
      next.status, next.operation, json(next.details), id)
    check(read(c) == next)
    next
  }
