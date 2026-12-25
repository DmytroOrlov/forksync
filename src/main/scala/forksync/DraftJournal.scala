package forksync

import java.nio.ByteBuffer
import java.nio.file.{Files, LinkOption, Path}
import java.sql.{Connection, ResultSet}
import java.util.Base64
import org.sqlite.SQLiteConfig
import scala.util.Using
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
        "old_work_tip" -> Null, "new" -> Str(s.draft.get.commit))
      case Prepared => throw InvalidEvidence("no effect after activation")
    data.add("authority_sha256", Str(p.hash))

  private def observed(s: Preparation, step: DraftStep): Obj = step match
    case Destination => Obj("destination_tip" -> Str(s.plan.fork))
    case Draft => Obj("retained" -> Obj(s.draft.get.refs(s.plan).toList.map((name, oid) => name -> Str(oid))*))
    case Activate => Obj("branch" -> Str(s.plan.work), "commit" -> Str(s.draft.get.commit), "tree" -> Str(s.draft.get.merge.tree))
    case Prepared => throw InvalidEvidence("no effect after activation")

  private def decodeDraft(intent: Obj, width: Int): Option[Provisional] = intent.get("draft_commit").map { _ =>
    val raw = intent.text("merge_base64")
    val bytes = try Base64.getDecoder.decode(raw) catch case _: IllegalArgumentException => throw InvalidEvidence("merge")
    val code = intent.number("exit_code")
    check(code == java.math.BigDecimal.ZERO || code == java.math.BigDecimal.ONE)
    val evidence = MergeEvidence.parse(bytes, code.intValue(), width).fold(_ => throw InvalidEvidence("merge"), identity)
    val commit = intent.text("draft_commit")
    check(commit.matches(s"[a-f0-9]{$width}"))
    Provisional(commit, evidence, raw)
  }

  // Decode and cross-check all three receipts, including the original pinned
  // bytes. A checkpoint is insufficient to infer the next permitted effect.
  def read(c: Connection): Preparation = Using.Manager { use =>
    def query(sql: String) = use(use(c.createStatement()).executeQuery(sql))
    def field(r: ResultSet, name: String) = Option(r.getString(name)).getOrElse(throw InvalidEvidence(name))
    check(!query("SELECT 1 FROM accepted_state UNION ALL SELECT 1 FROM local_state LIMIT 1").next())
    check(!query("SELECT 1 FROM sqlite_master WHERE type IN ('trigger','view')").next())
    val row = query("SELECT * FROM batches")
    check(row.next())
    val p = DraftPlan.decode(parse(field(row, "authority_json")))
    check(field(row, "authority_sha256") == p.hash && field(row, "batch_id") == p.id && field(row, "project_id") == "scala")
    val status = field(row, "status")
    val operation = field(row, "next_operation")
    val step = DraftStep.values.find(_.name == operation).getOrElse(Prepared)
    val details = field(row, "details_json")
    val hold = parse(details).field("blocker").asObject.map(d => Diagnostic(d.text("code"), d.text("message")))
    check(!row.next())
    val rows = query("SELECT *, typeof(created_at) AS created_type, typeof(completed_at) AS completed_type FROM effects ORDER BY rowid")
    def times(pending: Boolean): Unit =
      for name <- List("created") ++ Option.unless(pending)("completed") do
        check(Set("integer","real")(field(rows, name + "_type")))
        val seconds = rows.getDouble(name + "_at")
        check(seconds.isFinite && seconds > 0 && seconds < 253402300800L)
      check(Option(rows.getString("completed_at")).isEmpty == pending)
    var draft = Option.empty[Provisional]
    for op <- List(Destination, Draft, Activate) if op.ordinal <= step.ordinal do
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
    val turn = parse(details).get("implementation").map { data =>
      check(step == Prepared && p.runtime.nonEmpty && draft.nonEmpty)
      EngineeringTurn.decode(data.asObject.getOrElse(throw InvalidEvidence("turn")), p, draft.get)
    }
    val current = Preparation(p, step, draft, hold, turn)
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
  def create(lock: WriteLock, plan: DraftPlan): Unit =
    lock.fresh()
    val root = lock.repo.journal
    mkdir(root)
    val file = Files.createTempFile(root, ".initial-", ".db")
    try
      val state = Preparation(plan, Destination, None)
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
    val header = Using.resource(Files.newInputStream(lock.db, LinkOption.NOFOLLOW_LINKS))(_.readNBytes(72))
    if header.length != 72 || ByteBuffer.wrap(header).getInt(68) != applicationId then
      reject("DIRECTED_FOREIGN_BATCH", "resume requires a Scala draft. Existing directed state was left intact")
    new DraftJournal(lock, id, key(lock.db))

private[forksync] final class DraftJournal private (lock: WriteLock, id: String, dbKey: String):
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

  def current(): Preparation = withCurrent((_, s) => s)
  def verify(expected: Preparation): Unit = check(current() == expected)

  // A known refusal is different from a crash with no acknowledgement.
  // Neither changes the pending intent or authorizes a different retry.
  def stopped(problem: Diagnostic): Preparation = withCurrent { (c, actual) =>
    if (actual.pending.isEmpty && (actual.plan.runtime.isEmpty || actual.turn.exists(_.complete))) || problem.security then actual
    else
      val held = actual.copy(hold = Some(problem))
      update(c, "UPDATE batches SET status='hold', details_json=?", json(held.details))
      held
  }

  def pin(s: Preparation, draft: Provisional): Preparation = withCurrent { (c, actual) =>
    check(actual == s && s.step == Draft && s.draft.isEmpty)
    val pinned = s.copy(draft = Some(draft), hold = None)
    update(c, "UPDATE effects SET intent_json=? WHERE status='pending'", json(intent(pinned, Draft)))
    update(c, "UPDATE batches SET status='active', details_json=?", json(pinned.details))
    pinned
  }

  // The receipt and the next intent always commit together. Neither this
  // transaction nor the one pinning a draft spans a Git call or user input.
  def complete(s: Preparation): Preparation = withCurrent { (c, actual) =>
    check(actual == s)
    val next = s.step match
      case Destination => Draft
      case Draft => Activate
      case Activate => Prepared
      case Prepared => throw InvalidEvidence("already activated")
    val updated = s.copy(step = next, hold = None)
    update(c, "UPDATE effects SET status='completed', observed_json=?, completed_at=unixepoch('subsec') WHERE status='pending'",
      json(observed(s, s.step)))
    update(c, "UPDATE batches SET status='active', next_operation=?, details_json=?", next.name, json(updated.details))
    begin(c, updated)
    updated
  }

  // All entry points compare the entire authorized state under BEGIN
  // IMMEDIATE. A caller may send only after this method returns from COMMIT.
  def record(s: Preparation, turn: EngineeringTurn): Preparation = withCurrent { (c, actual) =>
    check(actual == s && s.step == Prepared && s.plan.runtime.isDefined)
    val next = s.copy(turn = Some(turn), hold = if turn.complete then turn.failure else None)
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
