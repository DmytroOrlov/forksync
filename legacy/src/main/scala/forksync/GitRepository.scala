package forksync

import izumi.functional.bio.{Async2, BlockingIO2, F, Fork2, Temporal2}
import java.io.IOException
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, InvalidPathException, Path}
import scala.concurrent.duration.*
import zio.json.ast.Json.*
import JournalJson.*

private[forksync] final case class GitResult(args: Seq[String], code: Int, bytes: Array[Byte], error: String):
  def output: String = String(bytes, UTF_8).stripSuffix("\n")
  def failure: Diagnostic =
    val extra = if error.isEmpty then "" else s": $error"
    Diagnostic("GIT_COMMAND_FAILED", s"Git command failed: ${args.mkString(" ")} (exit $code)$extra",
      Some("inspect the recorded operation and repository state"))

final case class Checkout(root: Path):
  val gitDir: Path = root.resolve(".git")
  val journal: Path = gitDir.resolve("forksync-directed")

final class GitRepository[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2]:
  private val blocking = BlockingIO2[F]

  def open(checkout: Option[String]): F[GitError, Checkout] =
    val validated: F[Diagnostic | Throwable, Checkout] = for
      supplied <- checkout match
        case Some(path) => F.syncThrowable {
          val home = System.getProperty("user.home")
          Path.of(if path == "~" || path.startsWith("~/") then home + path.drop(1) else path)
        }
        case None => git(Checkout(Path.of(".")), "rev-parse", "--show-toplevel").flatMap { result =>
          if result.output.isEmpty then F.fail(Diagnostic("DIRECTED_CHECKOUT_REQUIRED", "run from a Git checkout or supply --checkout",
            Some("cd to the prepared fork checkout or pass --checkout PATH")))
          else F.syncThrowable(Path.of(result.output))
        }
      repo <- blocking.syncBlocking(Checkout(supplied.toRealPath())).catchAll {
        case _: IOException => F.fail(Diagnostic("GIT_CHECKOUT_UNAVAILABLE",
          s"authorized checkout is unavailable: $supplied", Some("supply an existing authorized checkout")))
        case defect => F.terminate(defect)
      }
      _ <- validate(repo)
    yield repo
    validated.catchAll {
      case d: Diagnostic => F.fail(GitError(d))
      case _: IOException | _: InvalidPathException => F.fail(GitError(Diagnostic("GIT_UNAVAILABLE", "Git executable is unavailable")))
      case defect: Throwable => F.terminate(defect)
    }

  private val unsupported =
    """^(filter\.|diff\.external$|diff\..*\.command$|diff\..*\.textconv$|merge\..*\.driver$|""" +
    """core\.hookspath$|core\.fsmonitor$|core\.sshcommand$|core\.gitproxy$|core\.worktree$|""" +
    """core\.pager$|pager\.|sequence\.editor$|core\.editor$|credential\.|gpg\.|""" +
    """commit\.gpgsign$|tag\.gpgsign$|submodule\.|include\.|includeif\.)"""

  private def validate(repo: Checkout): F[Diagnostic | Throwable, Unit] =
    import repo.{root, gitDir}
    def verify(flag: String, expected: Path, problem: Diagnostic) =
      for
        path <- checked(repo, "rev-parse", flag)
        actual <- blocking.syncBlocking {
          val reported = if flag == "--git-common-dir" then root.resolve(path.output) else Path.of(path.output)
          reported.toRealPath()
        }
        _ <- F.ifThenFail(actual != expected)(problem)
      yield ()
    for
      _ <- blocking.shiftBlocking(F.fromEither {
        if !Files.isDirectory(root) then
          Left(Diagnostic("GIT_UNAUTHORIZED_CHECKOUT", s"authorized checkout is not a directory: $root", security = true))
        else if Files.isSymbolicLink(gitDir) || !Files.isDirectory(gitDir) then
          Left(Diagnostic("GIT_UNSUPPORTED_WORKTREE_LAYOUT", "only an ordinary checkout with a real .git directory is supported",
            Some("use the dedicated authorized checkout without linked worktrees")))
        else if Files.exists(gitDir.resolve("commondir")) then
          Left(Diagnostic("GIT_UNSUPPORTED_WORKTREE_LAYOUT", "linked worktrees are not supported",
            Some("use the dedicated authorized ordinary checkout")))
        else Right(())
      })
      _ <- verify("--absolute-git-dir", gitDir, Diagnostic("GIT_UNSUPPORTED_WORKTREE_LAYOUT",
        "repository Git directory is not the authorized checkout .git directory"))
      _ <- verify("--git-common-dir", gitDir, Diagnostic("GIT_UNSUPPORTED_WORKTREE_LAYOUT",
        "repository common directory differs from its Git directory"))
      _ <- verify("--show-toplevel", root, Diagnostic("GIT_UNAUTHORIZED_CHECKOUT",
        "effective Git worktree root differs from the authorized checkout", security = true))
      bare <- checked(repo, "rev-parse", "--is-bare-repository")
      _ <- F.ifThenFail(bare.output != "false")(Diagnostic("GIT_UNSUPPORTED_REPOSITORY", "bare repositories are not supported"))
      format <- checked(repo, "rev-parse", "--show-object-format").map(_.output)
      _ <- F.ifThenFail(!Set("sha1", "sha256")(format))(Diagnostic("GIT_UNSUPPORTED_OBJECT_FORMAT", s"unsupported Git object format: $format"))
      _ <- validateLocal(repo)
    yield ()

  private[forksync] def validateLocal(repo: Checkout): F[Diagnostic | IOException, Unit] =
    for
      config <- optional(repo, "config", "--local", "--name-only", "--get-regexp", unsupported)
      names = config.toList.flatMap(_.linesIterator).map(_.trim).filter(_.nonEmpty).sorted
      _ <- F.ifThenFail(names.nonEmpty)(Diagnostic("GIT_UNSUPPORTED_CONFIG",
        "repository-local Git configuration is not authorized: " + names.take(10).mkString(", "),
        Some("keep development settings intact and use a separate clean clone without these local settings. Preserve existing work and directed history")))
    yield ()

  def destination(repo: Checkout, branch: String): F[Diagnostic | IOException, Option[String]] =
    val ref = s"refs/heads/$branch"
    if ref.contains("..") || ref.contains("@{") || ref.endsWith(".") || ref.contains('\u0000') then
      F.fail(Diagnostic("GIT_REF_INVALID", "ref is not a supported full reference name", security = true))
    else optional(repo, "show-ref", "--verify", "--quiet", ref).flatMap {
      case None => F.pure(None)
      case Some(_) => checked(repo, "rev-parse", "--verify", "--end-of-options", ref).flatMap { result =>
        val oid = result.output
        if oid.matches("[0-9a-f]{40}|[0-9a-f]{64}") then F.pure(Some(oid))
        else F.fail(Diagnostic("GIT_OBJECT_ID_INVALID", "ref object is not a full Git object id", security = true))
      }
    }

  // Only a clean workspace can qualify. Avoid reading changed file contents
  // or walking ignored dependency trees when the receipt already cannot match.
  def cleanSnapshot(repo: Checkout): F[Diagnostic | IOException, Option[String]] =
    for
      branch <- optional(repo, "symbolic-ref", "--short", "-q", "HEAD")
      head <- checked(repo, "rev-parse", "HEAD").map(_.output)
      tree <- checked(repo, "rev-parse", s"$head^{tree}").map(_.output)
      matches <- cleanAt(repo, head)
      snapshot <- if !matches then F.pure(None) else checked(repo, "ls-files", "--stage", "-z").map { index =>
        Some(identityHash(Obj("head" -> Str(head), "tree" -> Str(tree), "branch" -> branch.map(Str(_)).getOrElse(Null),
          "changes" -> Arr(), "content_identity" -> Arr(), "in_progress" -> Arr(),
          "index_matches_head" -> Bool(true), "worktree_matches_index" -> Bool(true),
          "index_sha256" -> Str(digest(index.bytes)), "status_sha256" -> Str(digest(Array.emptyByteArray)))))
      }
    yield snapshot

  private[forksync] def noOperation(repo: Checkout): Boolean =
    val markers = List("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "BISECT_START", "sequencer", "index.lock")
    markers.forall(name => Files.notExists(repo.gitDir.resolve(name), java.nio.file.LinkOption.NOFOLLOW_LINKS))

  private[forksync] def cleanAt(repo: Checkout, head: String): F[Diagnostic | IOException, Boolean] =
    for
      status <- checked(repo, "status", "--porcelain=v2", "-z", "--untracked-files=all", "--ignored=no", "--no-renames", "--ignore-submodules=none")
      clean <- blocking.shiftBlocking(F.sync(status.bytes.isEmpty && noOperation(repo)))
      matches <- if clean then optional(repo, "diff-index", "--ignore-submodules=none", "--cached", "--quiet", head, "--").map(_.isDefined) else F.pure(false)
    yield matches

  def matchesRefs(repo: Checkout, expected: Obj, released: Boolean): F[Diagnostic | IOException, Boolean] =
    for
      refs <- checked(repo, "for-each-ref", "--format=%(refname) %(objectname) %(symref)").map(_.bytes)
      config <- checked(repo, "config", "--local", "--null", "--list").map(_.bytes)
    yield
      // Ref names may contain non-UTF-8 bytes. Preserve each byte in the digest.
      val raw = java.nio.charset.StandardCharsets.ISO_8859_1
      val local = String(refs, raw).linesWithSeparators.filterNot(_.startsWith("refs/remotes/")).mkString.getBytes(raw)
      val allMatch = expected.field("refs_sha256") == Str(digest(refs))
      val keys = Set("refs_sha256", "local_config_sha256")
      val sameConfig = expected.field("local_config_sha256") == Str(digest(config))
      sameConfig && (if expected.keys.toSet == keys then allMatch
        else expected.keys.toSet == keys + "non_remote_refs_sha256" &&
          expected.field("non_remote_refs_sha256") == Str(digest(local)) && (released || allMatch))

  private[forksync] def checked(repo: Checkout, args: String*): F[Diagnostic | IOException, GitResult] =
    git(repo, args*).flatMap(result => if result.code == 0 then F.pure(result) else F.fail(result.failure))

  private[forksync] def optional(repo: Checkout, args: String*): F[Diagnostic | IOException, Option[String]] =
    git(repo, args*).flatMap { result =>
      result.code match
        case 0 => F.pure(Some(result.output))
        case 1 => F.pure(None)
        case _ => F.fail(result.failure)
    }

  private def git(repo: Checkout, args: String*): F[Diagnostic | IOException, GitResult] =
    run(repo, args)

  private[forksync] def run(repo: Checkout, args: Seq[String], input: String = ""): F[Diagnostic | IOException, GitResult] =
    val limit = 64 * 1024 * 1024
    for
      result <- ProcessOutput.run[F](command(repo.root, args), 120.seconds, limit + 1, 65536, input).catchAll {
        case ProcessOutput.TimedOut => F.fail(Diagnostic("GIT_COMMAND_TIMEOUT", s"Git command or output capture timed out: ${args.mkString(" ")}",
          Some("observe the repository state before retrying")))
        case e: IOException => F.fail(e)
      }
      _ <- F.ifThenFail(result.stdout.length > limit)(Diagnostic("GIT_OUTPUT_TOO_LARGE", s"Git output exceeded $limit bytes: ${args.mkString(" ")}"))
    yield GitResult(args, result.code, result.stdout, String(result.stderr.takeRight(2000), UTF_8).trim)

  private[forksync] def command(root: Path, args: Seq[String]): ProcessBuilder =
    val options = List("core.hooksPath=/dev/null", "core.fsmonitor=false", "core.autocrlf=false", "core.safecrlf=false", "core.filemode=true",
      "credential.helper=", "diff.external=", "gc.auto=0", "maintenance.auto=false",
      "commit.gpgSign=false", "submodule.recurse=false", "core.useReplaceRefs=false").flatMap(v => List("-c", v))
    val command = List("git", "--no-optional-locks", "--no-replace-objects") ++ Option.unless(args.headOption.contains("check-ignore"))("--literal-pathspecs") ++ options ++ args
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
    env.put("GIT_ALLOW_PROTOCOL", "")
    Option(root.getParent).foreach(path => env.put("GIT_CEILING_DIRECTORIES", path.toString))
    builder
