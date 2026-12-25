package forksync

import izumi.functional.bio.{BlockingIO2, F, IO2}
import java.nio.file.{Files, LinkOption, NoSuchFileException, Path}
import java.nio.file.attribute.BasicFileAttributes
import java.sql.{Connection, ResultSet, SQLException}
import org.sqlite.{SQLiteConfig, SQLiteException}
import scala.util.Using
import zio.json.ast.Json.*
import JournalJson.*

final class Journal[F[+_, +_]: IO2: BlockingIO2]:
  def read(repo: Checkout): F[SnapshotError, Snapshot] =
    BlockingIO2[F].syncBlocking(load(repo.journal)).catchAll {
      case e: SQLiteException if Set(11, 26).contains(e.getErrorCode) => F.fail(SnapshotError.Unreadable("DatabaseError"))
      case _: SQLException => F.fail(SnapshotError.Unreadable("OperationalError"))
      case error => SnapshotError.fromEvidence[F](error)
    }.flatMap(result => F.fromEither(result))

  private def hold(code: String, message: String): Left[SnapshotError, Nothing] =
    Left(SnapshotError.Hold(Diagnostic(code, message, Some("reconcile the recorded evidence before resuming"))))

  private def load(root: Path): Either[SnapshotError, Snapshot] =
    val db = root.resolve("state.db")
    if Files.isSymbolicLink(root) then return hold("DIRECTED_STATE_UNTRUSTED", "directed state directory is a symlink")
    if Files.isSymbolicLink(db) then return hold("DIRECTED_STATE_UNTRUSTED", "directed state database is a symlink")
    if Files.notExists(db, LinkOption.NOFOLLOW_LINKS) then return Right(Snapshot.Missing)
    if !Files.isRegularFile(db, LinkOption.NOFOLLOW_LINKS) then return Left(SnapshotError.Unreadable("OperationalError"))
    val unsafe = List("-wal", "-shm", "-journal").exists { suffix =>
      val path = root.resolve("state.db" + suffix)
      !Files.notExists(path, LinkOption.NOFOLLOW_LINKS) && !Files.isRegularFile(path, LinkOption.NOFOLLOW_LINKS)
    }
    if unsafe then return hold("DIRECTED_STATE_UNTRUSTED", "directed state sidecar is not a regular file")

    val header = Using.resource(Files.newInputStream(db, LinkOption.NOFOLLOW_LINKS))(_.readNBytes(20))
    if header.lift(18).contains(2.toByte) then readWal(db) else query(db)

  // SQLite may create WAL sidecars or change shared reader marks even in
  // mode=ro. Let SQLite rebuild that transient index only in a private copy.
  // A concurrent append or checkpoint invalidates the entire copy. Bound
  // retries so a continuously busy writer cannot keep this CLI alive.
  private def readWal(db: Path): Either[SnapshotError, Snapshot] =
    val files = List(db, db.resolveSibling("state.db-wal"))
    def versions = files.filterNot(p => Files.notExists(p, LinkOption.NOFOLLOW_LINKS)).map { path =>
      val attr = Files.readAttributes(path, classOf[BasicFileAttributes], LinkOption.NOFOLLOW_LINKS)
      (path = path, regular = attr.isRegularFile, key = Option(attr.fileKey()), modified = attr.lastModifiedTime(), size = attr.size())
    }
    val copy = Files.createTempDirectory("forksync-status-")
    def copyStableGeneration(): Either[SnapshotError, Boolean] =
      try
        val before = versions
        if before.exists(!_.regular) then return hold("DIRECTED_STATE_UNTRUSTED", "journal changed during read")
        for version <- before do
          val path = version.path
          Using.resource(Files.newInputStream(path, LinkOption.NOFOLLOW_LINKS))(in => Files.copy(in, copy.resolve(path.getFileName)))
        val after = versions
        if after.exists(!_.regular) then hold("DIRECTED_STATE_UNTRUSTED", "journal changed during read")
        else Right(after == before)
      catch case _: NoSuchFileException => Right(false) // Last writer closed and removed the WAL.
    @scala.annotation.tailrec
    def attempt(remaining: Int): Either[SnapshotError, Snapshot] =
      files.foreach(path => Files.deleteIfExists(copy.resolve(path.getFileName)))
      copyStableGeneration() match
        case Left(error) => Left(error)
        case Right(true) => query(copy.resolve("state.db"))
        case Right(false) if remaining > 1 => attempt(remaining - 1)
        case Right(false) => Left(SnapshotError.Unreadable("OperationalError"))
    try attempt(4)
    finally
      for suffix <- List("-shm", "-wal", "") do Files.deleteIfExists(copy.resolve("state.db" + suffix))
      Files.delete(copy)

  private def query(db: Path): Either[SnapshotError, Snapshot] =
    val config = new SQLiteConfig()
    config.setReadOnly(true)
    // Hold one read transaction across all tables. Close it before polling
    // Git or the native server. immutable=1 would ignore committed WAL frames.
    Using.Manager { use =>
      val conn = use(config.createConnection("jdbc:sqlite:" + db.toUri.toASCIIString + "?mode=ro"))
      val statement = use(conn.createStatement())
      statement.execute("PRAGMA query_only=ON")
      statement.execute("PRAGMA trusted_schema=OFF")
      statement.execute("BEGIN")
      val scalaDraft = Using.resource(statement.executeQuery("PRAGMA application_id"))(r => r.next() && r.getInt(1) == DraftJournal.applicationId)
      if scalaDraft then
        try Right(Snapshot.ScalaDraft(DraftJournal.read(conn)))
        catch case _: InvalidEvidence => hold("DIRECTED_EVIDENCE_CHANGED", "recorded preparation evidence is inconsistent")
      else
        val latest = use(statement.executeQuery("SELECT * FROM batches ORDER BY rowid DESC LIMIT 1"))
        if latest.next() then batch(conn, latest).map(Snapshot.Latest(_))
        else Right(Snapshot.BeforeBatch(local(conn)))
    }.get

  private def string(row: ResultSet, name: String): String =
    Option(row.getString(name)).getOrElse(throw InvalidEvidence(name))

  private def local(conn: Connection): LocalState =
    val entries = Using.resource(conn.createStatement()) { sql =>
      val exists = Using.resource(sql.executeQuery("SELECT 1 FROM sqlite_master WHERE type='table' AND name='local_state'"))(_.next())
      if !exists then Map.empty[String, Obj]
      else Using.resource(sql.executeQuery("SELECT key,value_json FROM local_state WHERE key IN ('settings','measurement','evidence')")) { rows =>
        Iterator.continually(rows.next()).takeWhile(identity).map { _ =>
          string(rows, "key") -> parse(string(rows, "value_json"))
        }.toMap
      }
    }
    val count = entries.get("evidence").flatMap(_.field("records").asArray).fold(0)(_.size)
    LocalState(entries.contains("settings"), count, entries.get("measurement"))

  private def batch(conn: Connection, row: ResultSet): Either[SnapshotError, Batch] =
    val authority = parse(string(row, "authority_json"))
    if identityHash(authority) != string(row, "authority_sha256") then
      return hold("DIRECTED_AUTHORITY_CHANGED", "frozen authority does not match its digest")
    val id = string(row, "batch_id")
    val state = string(row, "status") match
      case "active" => BatchState.Active
      case "hold" => BatchState.Hold
      case "accepted" => BatchState.Accepted
      case "retired" => BatchState.Retired
      case _ => throw InvalidEvidence("status")
    val accepted = Using.resource(conn.prepareStatement("SELECT value_json FROM accepted_state WHERE project_id=?")) { query =>
      query.setString(1, string(row, "project_id"))
      Using.resource(query.executeQuery())(r => Option.when(r.next())(parse(string(r, "value_json"))))
    }
    Right(Batch(id, state, string(row, "next_operation"), authority, parse(string(row, "details_json")), accepted, pending(conn, id)))

  private def pending(conn: Connection, batchId: String): Option[Pending] =
    Using.Manager { use =>
      val sql = use(conn.createStatement())
      val row = use(sql.executeQuery("""SELECT effect_id, batch_id, kind, intent_json, created_at, typeof(created_at) AS created_type
        FROM effects WHERE status='pending' LIMIT 2"""))
      Option.when(row.next()) {
        if string(row, "batch_id") != batchId then throw InvalidEvidence("pending batch")
        val intent = parse(string(row, "intent_json"))
        val effect = string(row, "kind") match
          case "prompt" => Effect.Prompt(intent.required("sent").asBoolean.getOrElse(throw InvalidEvidence("sent")), intent)
          case "validation" => Effect.validation(intent)
          case "retire" => Effect.Retire(intent.text("reason"))
          case kind => Effect.Other(kind)
        // JDBC getDouble would silently accept a numeric prefix of a TEXT value.
        if !Set("integer", "real")(string(row, "created_type")) then throw InvalidEvidence("created_at")
        val created = row.getDouble("created_at")
        if !created.isFinite then throw InvalidEvidence("created_at")
        val result = Pending(string(row, "effect_id"), created, effect)
        if row.next() then throw InvalidEvidence("multiple pending effects")
        result
      }
    }.get
