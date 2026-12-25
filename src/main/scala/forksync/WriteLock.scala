package forksync

import izumi.functional.bio.{BlockingIO2, F, IO2}
import java.io.IOException
import java.nio.file.{FileAlreadyExistsException, Files, InvalidPathException, Path, StandardOpenOption}
import java.nio.file.LinkOption.NOFOLLOW_LINKS
import java.nio.file.attribute.{BasicFileAttributes, PosixFilePermissions}
import java.sql.SQLException
import java.util.UUID
import org.sqlite.SQLiteConfig
import scala.jdk.CollectionConverters.*
import scala.util.Using
import zio.json.ast.Json.*
import JournalJson.*

private[forksync] object DraftIO:
  // Translate failures where we leave the blocking filesystem/JDBC boundary.
  final class Rejected(val problem: Diagnostic) extends RuntimeException
  def reject(code: String, message: String): Nothing = throw Rejected(Diagnostic(code, message))
  def unsafe(message: String): Nothing =
    throw Rejected(Diagnostic("DIRECTED_STATE_UNTRUSTED", message, security = true))

  def apply[F[+_, +_]: IO2: BlockingIO2, A](body: => A): F[Diagnostic, A] =
    BlockingIO2[F].syncBlocking(body).catchAll {
      case r: Rejected => F.fail(r.problem)
      case _: InvalidEvidence => F.fail(Diagnostic("DIRECTED_EVIDENCE_CHANGED", "recorded preparation evidence is inconsistent"))
      case _: SQLException => F.fail(Diagnostic("DIRECTED_JOURNAL_UNAVAILABLE", "cannot verify or commit the local journal"))
      case _: IOException | _: InvalidPathException =>
        F.fail(Diagnostic("DIRECTED_IO_FAILED", "cannot verify local files or the Git process outcome"))
      case defect => F.terminate(defect)
    }

  def exists(path: Path): Boolean = !Files.notExists(path, NOFOLLOW_LINKS)
  def directory(path: Path): Unit =
    if !Files.isDirectory(path, NOFOLLOW_LINKS) || path.toRealPath() != path then unsafe(s"expected a real directory at $path")
  def mkdir(path: Path): Unit =
    try Files.createDirectory(path, PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rwx------")))
    catch case _: FileAlreadyExistsException => ()
    directory(path)
  def regular(path: Path): Unit =
    if !Files.isRegularFile(path, NOFOLLOW_LINKS) || path.toRealPath() != path ||
        Files.getAttribute(path, "unix:nlink", NOFOLLOW_LINKS) != 1 then unsafe(s"expected a private regular file at $path")
  def key(path: Path): String =
    val info = Files.readAttributes(path, classOf[BasicFileAttributes], NOFOLLOW_LINKS)
    Option(info.fileKey()).getOrElse(unsafe("cannot establish local file identity")).toString
  def children(path: Path): List[Path] =
    if !exists(path) then Nil
    else
      directory(path)
      Using.resource(Files.list(path))(_.iterator().asScala.toList)

private[forksync] final class WriteLock private (
  val repo: Checkout, val fd: Int, val identity: String, file: Path, lockKey: String, owner: String
):
  import DraftIO.*
  val db: Path = repo.journal.resolve("state.db")

  def verify(): Unit =
    if WriteLock.identity(repo) != identity then unsafe("checkout identity changed")
    regular(file)
    if key(file) != lockKey || !NativeProcess.owns(fd) || Files.readString(file) != owner then
      unsafe("canonical lock or ownership changed")
    if exists(repo.journal) then directory(repo.journal)
    for suffix <- List("", "-wal", "-shm", "-journal") do
      val path = repo.journal.resolve("state.db" + suffix)
      if exists(path) then regular(path)

  // Only fresh repositories are eligible. An old probe or runtime may still
  // have writers even without a current batch, owner hint or measurement.
  def checkPriorWork(): Unit =
    verify()
    def foreign(): Nothing = reject("DIRECTED_LEGACY_WRITER",
      "prior runtime or maintenance work needs reconciliation. Use a fresh dedicated clone")
    if exists(repo.journal.resolve("probes")) then foreign()
    val legacy = file.getParent.resolve("legacy-runtime")
    if children(legacy).exists(_.getFileName.toString.endsWith(".pending")) then foreign()
    val configured = sys.env.get("FORKSYNC_STATE").filter(_.nonEmpty).getOrElse("~/.local/state/forksync/forksync.db")
    val default = Path.of(if configured.startsWith("~/") then System.getProperty("user.home") + configured.drop(1) else configured)
    val journals = children(legacy.resolve("journals")).map { pointer =>
      regular(pointer)
      Path.of(Files.readString(pointer))
    }
    for path <- (default :: journals).distinct do
      val db = path.toAbsolutePath.normalize()
      val sidecars = List("-journal", "-wal", "-shm").map(s => db.resolveSibling(db.getFileName.toString + s)).filter(exists)
      sidecars.foreach(regular)
      if !exists(db) then
        if sidecars.nonEmpty || journals.contains(path) then foreign()
      else
        regular(db)
        try Journal.privateView(db) { copy =>
          val config = new SQLiteConfig()
          config.setReadOnly(true)
          Using.Manager { use =>
            val c = use(config.createConnection("jdbc:sqlite:" + copy.toUri.toASCIIString + "?mode=ro"))
            val sql = use(c.createStatement())
            sql.execute("PRAGMA trusted_schema=OFF")
            sql.execute("BEGIN")
            val stmt = use(c.prepareStatement("""SELECT 1 FROM pending_effect JOIN project USING(project_id)
              WHERE project.checkout_path=? AND pending_effect.status IN ('intended','started','ambiguous') LIMIT 1"""))
            stmt.setString(1, repo.root.toString)
            if use(stmt.executeQuery()).next() then foreign()
            // A damaged WAL can be silently ignored by SQLite. Require a
            // rebuilt index covering the committed frames of a nonempty log.
            val wal = copy.resolveSibling(copy.getFileName.toString + "-wal")
            if exists(wal) && Files.size(wal) > 0 then
              val shm = copy.resolveSibling(copy.getFileName.toString + "-shm")
              val header = Using.resource(Files.newInputStream(shm))(_.readNBytes(48))
              val index = java.nio.ByteBuffer.wrap(header).order(java.nio.ByteOrder.nativeOrder())
              if header.length < 48 || index.getInt(16) <= 0 then foreign()
              val pageSize = index.getShort(14).toInt & 65535
              val size = 32L + index.getInt(16).toLong * (24 + (if pageSize == 1 then 65536 else pageSize))
              if size != Files.size(wal) then
                // A restart reuses the front of the WAL. SQLite also ignores
                // torn frames, so a shorter rebuilt index alone proves nothing.
                // Require the live writer's two index headers to agree with the
                // rebuilt commit boundary and every surplus slot to be stale.
                val original = db.resolveSibling(db.getFileName.toString + "-shm")
                regular(original)
                val raw = Using.resource(Files.newInputStream(original, NOFOLLOW_LINKS))(_.readNBytes(96))
                val stride = (size - 32L) / index.getInt(16)
                if raw.length != 96 || !raw.take(48).sameElements(raw.drop(48)) ||
                    !raw.slice(12,40).sameElements(header.slice(12,40)) ||
                    size >= Files.size(wal) || (Files.size(wal) - size) % stride != 0 then foreign()
                Using.resource(new java.io.RandomAccessFile(wal.toFile,"r")) { log =>
                  log.seek(16)
                  val salt = log.readInt()
                  var previous = salt
                  var at = size
                  while at < log.length() do
                    log.seek(at)
                    if log.readInt() == 0 then foreign()
                    log.seek(at + 8)
                    val older = log.readInt()
                    if older == salt || previous - older < 0 then foreign()
                    previous = older
                    at += stride
                }
                val validated = use(sql.executeQuery("PRAGMA integrity_check"))
                if !validated.next() || validated.getString(1) != "ok" || validated.next() then foreign()
          }.get
        } catch case _: SQLException | _: IOException => foreign()

  def fresh(): Unit =
    checkPriorWork()
    if children(repo.journal).exists(p => !p.getFileName.toString.startsWith(".initial-")) then
      reject("DIRECTED_REPOSITORY_OWNED", "directed state already exists. Inspect forksync-scala status or use a fresh clone")

private[forksync] object WriteLock:
  import DraftIO.*
  def identity(repo: Checkout): String =
    directory(repo.root)
    directory(repo.gitDir)
    key(repo.root) + "/" + key(repo.gitDir)

  def acquire(repo: Checkout): WriteLock =
    val repository = identity(repo)
    val dir = repo.gitDir.resolve("forksync")
    mkdir(dir)
    val file = dir.resolve("controller.lock")
    try Files.createFile(file, PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------")))
    catch case _: FileAlreadyExistsException => ()
    regular(file)
    val lockKey = key(file)
    val fd = NativeProcess.exclusive(file).getOrElse(reject("LOCK_HELD", "repository already locked. Wait for the active writer"))
    try
      regular(file)
      if key(file) != lockKey || identity(repo) != repository then unsafe("lock changed during acquisition")
      val owner = render(Obj("pid" -> Num(ProcessHandle.current().pid()), "token" -> Str(UUID.randomUUID().toString)))
      Files.writeString(file, owner, StandardOpenOption.TRUNCATE_EXISTING, NOFOLLOW_LINKS)
      val lock = new WriteLock(repo, fd, repository, file, lockKey, owner)
      lock.verify()
      lock
    catch
      case e: Throwable =>
        NativeProcess.release(fd)
        throw e
