package forksync.probe

import izumi.functional.bio.{BlockingIO2, Error2}
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, Path}
import java.util.concurrent.{FutureTask, TimeUnit}
import scala.util.Try
import zio.json.ast.Json.*
import JournalJson.*

final class GitRepository[F[+_, +_]: Error2: BlockingIO2]:
  def open(checkout: Option[String]): F[GitError, Checkout] = inspect {
    val supplied = checkout match
      case Some("~") => Path.of(System.getProperty("user.home"))
      case Some(path) if path.startsWith("~/") => Path.of(System.getProperty("user.home") + path.drop(1))
      case Some(path) => Path.of(path)
      case None =>
        val top = Checkout(Path.of(".")).git("rev-parse", "--show-toplevel").output
        if top.isEmpty then throw Diagnostic("DIRECTED_CHECKOUT_REQUIRED", "run from a Git checkout or supply --checkout",
          Some("cd to the prepared fork checkout or pass --checkout PATH"))
        Path.of(top)
    val root = Try(supplied.toRealPath()).getOrElse(throw Diagnostic("GIT_CHECKOUT_UNAVAILABLE",
      s"authorized checkout is unavailable: $supplied", Some("supply an existing authorized checkout")))
    val repo = Checkout(root)
    repo.validate()
    repo
  }

  def head: F[GitError, String] = inspect {
    Checkout(Path.of(".")).git("rev-parse", "--verify", "HEAD^{commit}").checked.output
  }

  private def inspect[A](body: => A): F[GitError, A] =
    BlockingIO2[F].syncInterruptibleBlocking(body).leftMap {
      case d: Diagnostic => GitError(d)
      case _ => GitError(Diagnostic("GIT_UNAVAILABLE", "Git executable is unavailable"))
    }

private[probe] final case class GitResult(args: Seq[String], code: Int, bytes: Array[Byte], error: String):
  def output: String = String(bytes, UTF_8).stripSuffix("\n")
  def checked: GitResult =
    if code != 0 then
      val extra = if error.isEmpty then "" else s": $error"
      throw Diagnostic("GIT_COMMAND_FAILED", s"Git command failed: ${args.mkString(" ")} (exit $code)$extra",
        Some("inspect the recorded operation and repository state"))
    this
  def optional: Option[String] = if code == 1 then None else Some(checked.output)

final case class Checkout(root: Path):
  val gitDir: Path = root.resolve(".git")
  val journal: Path = gitDir.resolve("forksync-directed")

  private val unsupported =
    """^(filter\.|diff\.external$|diff\..*\.command$|diff\..*\.textconv$|merge\..*\.driver$|""" +
    """core\.hookspath$|core\.fsmonitor$|core\.sshcommand$|core\.gitproxy$|core\.worktree$|""" +
    """core\.pager$|pager\.|sequence\.editor$|core\.editor$|credential\.|gpg\.|""" +
    """commit\.gpgsign$|tag\.gpgsign$|submodule\.|include\.|includeif\.)"""

  def validate(): Unit =
    if !Files.isDirectory(root) then
      throw Diagnostic("GIT_UNAUTHORIZED_CHECKOUT", s"authorized checkout is not a directory: $root", security = true)
    if Files.isSymbolicLink(gitDir) || !Files.isDirectory(gitDir) then
      throw Diagnostic("GIT_UNSUPPORTED_WORKTREE_LAYOUT", "only an ordinary checkout with a real .git directory is supported",
        Some("use the dedicated authorized checkout without linked worktrees"))
    if Files.exists(gitDir.resolve("commondir")) then
      throw Diagnostic("GIT_UNSUPPORTED_WORKTREE_LAYOUT", "linked worktrees are not supported",
        Some("use the dedicated authorized ordinary checkout"))
    if Path.of(git("rev-parse", "--absolute-git-dir").checked.output).toRealPath() != gitDir then
      throw Diagnostic("GIT_UNSUPPORTED_WORKTREE_LAYOUT", "repository Git directory is not the authorized checkout .git directory")
    if root.resolve(git("rev-parse", "--git-common-dir").checked.output).toRealPath() != gitDir then
      throw Diagnostic("GIT_UNSUPPORTED_WORKTREE_LAYOUT", "repository common directory differs from its Git directory")
    if Path.of(git("rev-parse", "--show-toplevel").checked.output).toRealPath() != root then
      throw Diagnostic("GIT_UNAUTHORIZED_CHECKOUT", "effective Git worktree root differs from the authorized checkout", security = true)
    if git("rev-parse", "--is-bare-repository").checked.output != "false" then
      throw Diagnostic("GIT_UNSUPPORTED_REPOSITORY", "bare repositories are not supported")
    val format = git("rev-parse", "--show-object-format").checked.output
    if !Set("sha1", "sha256")(format) then throw Diagnostic("GIT_UNSUPPORTED_OBJECT_FORMAT", s"unsupported Git object format: $format")
    val names = git("config", "--local", "--name-only", "--get-regexp", unsupported).optional
      .toList.flatMap(_.linesIterator).map(_.trim).filter(_.nonEmpty).sorted
    if names.nonEmpty then throw Diagnostic("GIT_UNSUPPORTED_CONFIG",
      "repository-local Git configuration is not authorized: " + names.take(10).mkString(", "),
      Some("keep development settings intact and use a separate clean clone without these local settings. Preserve existing work and directed history"))

  def destination(branch: String): Option[String] =
    val ref = s"refs/heads/$branch"
    if ref.contains("..") || ref.contains("@{") || ref.endsWith(".") || ref.contains('\u0000') then
      throw Diagnostic("GIT_REF_INVALID", "ref is not a supported full reference name", security = true)
    git("show-ref", "--verify", "--quiet", ref).optional.map { _ =>
      val oid = git("rev-parse", "--verify", "--end-of-options", ref).checked.output
      if !oid.matches("[0-9a-f]{40}|[0-9a-f]{64}") then
        throw Diagnostic("GIT_OBJECT_ID_INVALID", "ref object is not a full Git object id", security = true)
      oid
    }

  // Only a clean workspace can qualify. Avoid reading changed file contents
  // or walking ignored dependency trees when the receipt already cannot match.
  def cleanSnapshot: Option[String] =
    val branch = git("symbolic-ref", "--short", "-q", "HEAD").optional
    val head = git("rev-parse", "HEAD").checked.output
    val tree = git("rev-parse", s"$head^{tree}").checked.output
    val status = git("status", "--porcelain=v2", "-z", "--untracked-files=all", "--ignored=no", "--no-renames").checked.bytes
    val markers = List("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "BISECT_START", "sequencer", "index.lock")
    Option.when(status.isEmpty && !markers.exists(name => Files.exists(gitDir.resolve(name))) &&
        git("diff-index", "--cached", "--quiet", "HEAD", "--").optional.isDefined) {
      val index = git("ls-files", "--stage", "-z").checked.bytes
      identityHash(Obj("head" -> Str(head), "tree" -> Str(tree), "branch" -> branch.map(Str(_)).getOrElse(Null),
        "changes" -> Arr(), "content_identity" -> Arr(), "in_progress" -> Arr(),
        "index_matches_head" -> Bool(true), "worktree_matches_index" -> Bool(true),
        "index_sha256" -> Str(digest(index)), "status_sha256" -> Str(digest(status))))
    }

  def matchesRefs(expected: Obj, released: Boolean): Boolean =
    val refs = git("for-each-ref", "--format=%(refname) %(objectname) %(symref)").checked.bytes
    val config = git("config", "--local", "--null", "--list").checked.bytes
    // Ref names may contain non-UTF-8 bytes. Preserve each byte in the digest.
    val raw = java.nio.charset.StandardCharsets.ISO_8859_1
    val local = String(refs, raw).linesWithSeparators.filterNot(_.startsWith("refs/remotes/")).mkString.getBytes(raw)
    val allMatch = expected.field("refs_sha256") == Str(digest(refs))
    val keys = Set("refs_sha256", "local_config_sha256")
    val sameConfig = expected.field("local_config_sha256") == Str(digest(config))
    sameConfig && (if expected.keys.toSet == keys then allMatch
      else expected.keys.toSet == keys + "non_remote_refs_sha256" &&
        expected.field("non_remote_refs_sha256") == Str(digest(local)) && (released || allMatch))

  private[probe] def git(args: String*): GitResult =
    val options = List("core.hooksPath=/dev/null", "core.fsmonitor=false", "core.autocrlf=false", "core.safecrlf=false",
      "credential.helper=", "diff.external=", "gc.auto=0", "maintenance.auto=false").flatMap(v => List("-c", v))
    val command = List("git", "--literal-pathspecs", "--no-optional-locks", "--no-replace-objects") ++ options ++ args
    val builder = new ProcessBuilder(command*).directory(root.toFile)
    val env = builder.environment()
    env.clear()
    env.put("PATH", sys.env.getOrElse("PATH", "/usr/bin:/bin"))
    env.put("LC_ALL", "C")
    env.put("HOME", "/dev/null")
    env.put("GIT_CONFIG_NOSYSTEM", "1")
    env.put("GIT_CONFIG_GLOBAL", "/dev/null")
    env.put("GIT_NO_LAZY_FETCH", "1")
    env.put("GIT_TERMINAL_PROMPT", "0")
    Option(root.getParent).foreach(path => env.put("GIT_CEILING_DIRECTORIES", path.toString))
    val proc = builder.start()
    val limit = 64 * 1024 * 1024
    def drain(stream: java.io.InputStream, bound: Int) =
      val task = new FutureTask(() => {
        val data = stream.readNBytes(bound)
        stream.transferTo(java.io.OutputStream.nullOutputStream())
        data
      })
      Thread.startVirtualThread(task)
      task
    try
      proc.getOutputStream.close()
      val out = drain(proc.getInputStream, limit + 1)
      val err = drain(proc.getErrorStream, 65536)
      if !proc.waitFor(120, TimeUnit.SECONDS) then
        throw Diagnostic("GIT_COMMAND_TIMEOUT", s"Git command timed out after 120s: ${args.mkString(" ")}",
          Some("observe the repository state before retrying"))
      val data = out.get(1, TimeUnit.SECONDS)
      if data.length > limit then throw Diagnostic("GIT_OUTPUT_TOO_LARGE", s"Git output exceeded $limit bytes: ${args.mkString(" ")}")
      GitResult(args, proc.exitValue(), data, String(err.get(1, TimeUnit.SECONDS).takeRight(2000), UTF_8).trim)
    finally
      if proc.isAlive then proc.destroyForcibly().waitFor()
      proc.getInputStream.close()
      proc.getErrorStream.close()
