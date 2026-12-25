package forksync

import izumi.functional.bio.{BlockingIO2, F, IO2}
import java.io.IOException
import java.nio.ByteBuffer
import java.nio.charset.StandardCharsets.{ISO_8859_1, UTF_8}
import java.nio.file.Files
import java.util.Base64
import JournalJson.digest
import DraftStep.*

private final case class Position(branch: String, head: String, tree: String, config: String)
private[forksync] final case class DraftObservation(branch: String, head: String, active: Boolean,
    destination: Option[String], work: Option[String], retained: Map[String, String])

private final class DraftGit[F[+_, +_]: IO2: BlockingIO2](git: GitRepository[F], repo: Checkout):
  private type Result[A] = F[Diagnostic, A]
  private def io[A](body: => A) = DraftIO[F, A](body)
  private def read[A](action: F[Diagnostic | IOException, A]): Result[A] = action.catchAll {
    case d: Diagnostic => F.fail(d)
    case _: IOException => F.fail(Diagnostic("GIT_UNAVAILABLE", "cannot read the local Git repository"))
  }
  private def cmd(args: String*) = read(git.checked(repo, args*))
  private def optional(args: String*) = read(git.optional(repo, args*))
  private def ensure(ok: Boolean, code: String, message: String): Result[Unit] = F.ifThenFail(!ok)(Diagnostic(code, message))
  private def heads(name: String) = "refs/heads/" + name

  private def protect(paths: List[String]): Unit =
    for name <- paths do
      var path = repo.gitDir.resolve(name)
      while path.startsWith(repo.gitDir) && path != repo.gitDir do
        if Files.isSymbolicLink(path) then DraftIO.unsafe("Git storage traverses a symbolic link")
        path = path.getParent

  private def branchName(name: String): Result[Unit] = for
    _ <- ensure(!name.startsWith("-") && !name.startsWith("refs/") && name != "HEAD" && !name.contains('\u0000'),
      "GIT_REF_INVALID", "choose a valid local branch name")
    valid <- optional("check-ref-format", heads(name))
    _ <- ensure(valid.isDefined, "GIT_REF_INVALID", "choose a valid local branch name")
    _ <- io(protect(List(heads(name), "logs/" + heads(name))))
  yield ()

  private def direct(name: String): Result[Option[String]] = for
    symbolic <- optional("symbolic-ref", "--no-recurse", "-q", heads(name))
    _ <- ensure(symbolic.isEmpty, "DIRECTED_SYMBOLIC_REF", s"branch $name must be a direct local ref")
    value <- read(git.destination(repo, name))
  yield value

  private def workspace(): Result[Position] = for
    _ <- io {
      protect(List("HEAD", "index", "config", "packed-refs", "logs/HEAD", "objects", "refs", "info"))
      if List("commondir", "worktrees", "shallow", "info/grafts", "objects/info/alternates").exists(
          name => DraftIO.exists(repo.gitDir.resolve(name))) then
        DraftIO.reject("GIT_UNSUPPORTED_REPOSITORY", "use an independent full clone without worktrees, alternates or grafts")
    }
    _ <- git.open(Some(repo.root.toString)).catchAll(e => F.fail(e.problem))
    config <- cmd("config", "--local", "--null", "--list")
    flags <- cmd("ls-files", "-v", "-z")
    _ <- ensure(String(flags.bytes, ISO_8859_1).split("\u0000").forall(s => s.isEmpty || s.startsWith("H ")),
      "GIT_UNSUPPORTED_INDEX_FLAG", "use a clean, fully populated index without assume-unchanged or skip-worktree flags")
    ref <- optional("symbolic-ref", "--no-recurse", "-q", "HEAD")
    source <- F.fromOption(Diagnostic("DIRECTED_SOURCE_BRANCH_REQUIRED", "check out a prepared local branch"))(
      ref.filter(_.startsWith("refs/heads/")).map(_.stripPrefix("refs/heads/")))
    _ <- branchName(source)
    tip <- direct(source)
    head <- cmd("rev-parse", "--verify", "HEAD").map(_.output)
    _ <- ensure(tip.contains(head), "GIT_HEAD_MISMATCH", "HEAD must identify the direct local branch tip")
    tree <- cmd("rev-parse", s"$head^{tree}").map(_.output)
    clean <- read(git.cleanAt(repo, head))
    _ <- ensure(clean, "GIT_WORKSPACE_DIRTY", "preserve existing work. A clean index and workspace with no Git operation in progress are required")
  yield Position(source, head, tree, digest(config.bytes))

  private def resolve(value: String, width: Int): Result[String] = for
    _ <- ensure(value.matches(s"[a-fA-F0-9]{4,$width}"), "DIRECTED_TARGET_INVALID",
      "select a local hexadecimal commit ID or a prefix of at least four digits")
    prefix = value.toLowerCase(java.util.Locale.ROOT)
    matches <- cmd("rev-parse", "--disambiguate=" + prefix).map(_.output.linesIterator.toList.distinct)
    _ <- ensure(matches.size <= 1, "DIRECTED_TARGET_AMBIGUOUS", "ambiguous local object ID. Supply a longer prefix")
    id <- F.fromOption(Diagnostic("DIRECTED_TARGET_INVALID", "no such local commit"))(
      matches.headOption.filter(x => x.length == width && x.startsWith(prefix) && x.matches("[a-f0-9]+")))
    kind <- cmd("cat-file", "-t", id)
    _ <- ensure(kind.output == "commit", "DIRECTED_TARGET_INVALID", "select a commit object by ID")
  yield id

  private def base(fork: String, endpoint: String, chosen: Option[String]): Result[String] = for
    result <- optional("merge-base", "--all", fork, endpoint)
    bases = result.toList.flatMap(_.linesIterator).distinct
    _ <- ensure(bases.nonEmpty, "DIRECTED_BASE_MISSING", "the fork and target have no common base")
    selected <- chosen match
      case Some(value) => resolve(value, fork.length)
      case None if bases.size == 1 => F.pure(bases.head)
      case None => F.fail(Diagnostic("DIRECTED_BASE_AMBIGUOUS", "select --upstream from " + bases.mkString(", ")))
    _ <- ensure(bases.contains(selected), "DIRECTED_BASE_INVALID", "select --upstream from " + bases.mkString(", "))
    _ <- ensure(selected != fork && selected != endpoint, "DIRECTED_PAIR_INVALID", "F0 and E must both strictly descend from U0")
  yield selected

  private def series(start: String, fork: String, selection: Option[String]): Result[History] = selection match
    case Some("single") => F.pure(History.Single)
    case _ =>
      val invalid = "DIRECTED_SERIES_INVALID"
      val hint = "select distinct full single-parent commits with --series in delivery order or use --series single"
      for
        ids <- selection match
          case None => cmd("rev-list", "--reverse", "--topo-order", start + ".." + fork).map(_.output.linesIterator.toList)
          case Some(list) => F.pure(list.split(",", -1).toList)
        _ <- ensure(ids.nonEmpty && ids.distinct == ids && ids.forall(_.matches(s"[0-9a-f]{${fork.length}}")), invalid, hint)
        parents <- F.traverse(ids) { id =>
          for
            kind <- cmd("cat-file", "-t", id)
            _ <- ensure(kind.output == "commit", invalid, hint)
            bytes <- cmd("cat-file", "commit", id)
            header = String(bytes.bytes, ISO_8859_1).split("\n\n", 2).head.split("\n").toList
            parent = header.filter(_.startsWith("parent ")).map(_.drop(7))
            _ <- ensure(parent.size == 1 && header.count(_.startsWith("author ")) == 1 &&
              header.count(_.startsWith("encoding ")) <= 1 && parent.head.matches(s"[0-9a-f]{${fork.length}}"), invalid, hint)
            _ <- if selection.isDefined then cmd("cat-file", "-t", parent.head).flatMap(r => ensure(r.output == "commit", invalid, hint))
                 else F.unit
          yield parent.head
        }
        _ <- ensure(selection.isDefined || (ids.last == fork && parents == start :: ids.init), invalid,
          "automatic selection requires the entire linear U0..F0 history. " + hint)
      yield History.References(ids)

  private def inputs(fork: String): Result[List[ProjectInput]] =
    val paths = DraftPlan.required :+ "AGENTS.md"
    for
      listing <- cmd((List("ls-tree", "-z", fork, "--") ++ paths)*)
      entries = String(listing.bytes, UTF_8).split("\u0000").toList.flatMap { record =>
        record.split("\t", 2) match
          case Array(meta, path) => Some(path -> meta)
          case _ => None
      }.toMap
      files <- F.traverse(paths.filter(p => p != "AGENTS.md" || entries.contains(p))) { path =>
        val problem = Diagnostic("DIRECTED_INPUT_MISSING", s"prepare a regular tracked file at F0 for $path")
        for
          entry <- F.fromOption(problem)(entries.get(path).filter(_.matches(s"100(644|755) blob [a-f0-9]{${fork.length}}")))
          blob = entry.split(" ").last
          data <- cmd("cat-file", "blob", blob).map(_.bytes)
          valid = path == "script/n.py" || (try UTF_8.newDecoder().decode(ByteBuffer.wrap(data)).toString.strip().nonEmpty
            catch case _: java.nio.charset.CharacterCodingException => false)
          _ <- F.ifThenFail(!valid)(problem)
        yield ProjectInput(path, blob, digest(data), Base64.getEncoder.encodeToString(data))
      }
    yield files

  private def branches(p: DraftPlan): Result[Unit] = for
    _ <- branchName(p.destination)
    _ <- branchName(p.work)
    names = List(p.source, p.destination, p.work).map(_.toLowerCase(java.util.Locale.ROOT))
    _ <- ensure(names.distinct.size == 3 && !names.exists(x => names.exists(_.startsWith(x + "/"))),
      "DIRECTED_DESTINATION_INVALID", "source, destination and work must be separate local branches")
    all <- cmd("for-each-ref", "--format=%(refname:strip=2)", "refs/heads")
    _ <- ensure(!all.output.linesIterator.exists { branch =>
      val lower = branch.toLowerCase(java.util.Locale.ROOT)
      List(p.destination, p.work).exists { name =>
        val protectedName = name.toLowerCase(java.util.Locale.ROOT)
        branch != name && (lower == protectedName || lower.startsWith(protectedName + "/") || protectedName.startsWith(lower + "/"))
      }
    }, "GIT_BRANCH_CONFLICT", "an existing branch conflicts with the proposed destination or work branch")
  yield ()

  def select(id: String, identity: String, request: DraftRequest.Run): Result[DraftPlan] = for
    start <- workspace()
    target <- resolve(request.target, start.head.length)
    upstream <- base(start.head, target, request.upstream)
    history <- series(upstream, start.head, request.series)
    files <- inputs(start.head)
    proposal = DraftPlan(id, repo.root.toString, identity, start.config, start.branch, upstream, start.head,
      start.tree, target, history, request.destination, None, files)
    _ <- branches(proposal)
    _ <- io(protect(List(proposal.namespace, "logs/" + proposal.namespace)))
    destination <- direct(proposal.destination)
    _ <- ensure(destination.forall(_ == proposal.fork), "DIRECTED_DESTINATION_MOVED", "choose an absent destination or one at F0")
    work <- direct(proposal.work)
    refs <- retained(proposal)
    _ <- ensure(work.isEmpty && refs.isEmpty, "GIT_BRANCH_CONFLICT", "the assigned preparation refs are already in use")
  yield proposal.copy(previous = destination)

  def verifyPlan(p: DraftPlan): Result[Unit] = for
    _ <- branchName(p.source)
    _ <- branches(p)
    _ <- resolve(p.endpoint, p.fork.length)
    _ <- base(p.fork, p.endpoint, Some(p.base))
    tree <- cmd("rev-parse", s"${p.fork}^{tree}")
    _ <- ensure(tree.output == p.tree, "GIT_SOURCE_CHANGED", "the original F0 tree is unavailable")
    _ <- series(p.base, p.fork, Some(if p.history == History.Single then "single" else p.history.ids.mkString(",")))
    files <- inputs(p.fork)
    _ <- ensure(files == p.inputs, "DIRECTED_AUTHORITY_CHANGED", "tracked project authority differs from F0")
  yield ()

  private def retained(p: DraftPlan): Result[Map[String, String]] = for
    refs <- cmd("for-each-ref", "--format=%(refname) %(objectname) %(symref)", p.namespace)
    _ <- ensure(refs.error.isEmpty && refs.output.linesIterator.forall(_.endsWith(" ")),
      "GIT_RETENTION_CHANGED", "unexpected symbolic or broken retention ref")
  yield refs.output.linesIterator.map(line => line.takeWhile(_ != ' ') -> line.dropWhile(_ != ' ').trim).toMap

  def observe(s: Preparation): Result[DraftObservation] =
    val p = s.plan
    val expected = s.draft.fold(Map.empty[String, String])(_.refs(p))
    for
      position <- workspace()
      identity <- io(WriteLock.identity(repo))
      _ <- ensure(p.repository == identity && p.checkout == repo.root.toString,
        "GIT_CHECKOUT_CHANGED", "this is not the original checkout")
      _ <- ensure(position.config == p.configHash, "GIT_CONFIG_CHANGED", "local Git configuration changed after approval")
      _ <- io(protect((List(heads(p.source), heads(p.destination), heads(p.work), p.namespace) ++ expected.keys)
        .flatMap(ref => List(ref, "logs/" + ref))))
      source <- direct(p.source)
      dest <- direct(p.destination)
      work <- direct(p.work)
      refs <- retained(p)
      _ <- ensure(source.contains(p.fork), "GIT_ORIGINAL_BRANCH_MOVED", "the source branch moved from F0")
      _ <- ensure(dest.contains(p.fork) || (s.step == Destination && dest == p.previous),
        "DIRECTED_DESTINATION_MOVED", "the destination differs from its recorded tip")
      activation = s.step == Activate || s.step == Prepared
      _ <- ensure(refs.forall((k, v) => expected.get(k).contains(v)) && (!activation || refs == expected),
        "GIT_RETENTION_CHANGED", "retained Git objects differ from the recorded draft")
      _ <- ensure(work.isEmpty || (activation && work == s.draft.map(_.commit)), "GIT_BRANCH_CONFLICT", "unexpected work branch tip")
      active = activation && position.branch == p.work && work.contains(position.head) &&
        s.draft.exists(d => position.head == d.commit && position.tree == d.merge.tree)
      original = position.branch == p.source && position.head == p.fork && position.tree == p.tree
      _ <- ensure(active || (s.step != Prepared && original), "DIRECTED_WORKSPACE_CHANGED",
        "checkout differs from the approved source or recorded activation. Preserve the current work")
    yield DraftObservation(position.branch, position.head, active, dest, work, refs)

  def verifyTree(merge: MergeEvidence): Result[Unit] = for
    tree <- cmd("cat-file", "-t", merge.tree)
    _ <- ensure(tree.output == "tree", "GIT_DRAFT_TREE_INVALID", "merge result does not name a tree")
    _ <- F.traverse(merge.stages.distinctBy(s => (s.mode, s.oid))) { stage =>
      cmd("cat-file", "-t", stage.oid).flatMap(result =>
        F.ifThenFail(result.output != (if stage.mode == "160000" then "commit" else "blob"))(MergeEvidence.invalid))
    }
  yield ()

  def verifyCommit(p: DraftPlan, d: Provisional): Result[Unit] = for
    kind <- cmd("cat-file", "-t", d.commit)
    content <- cmd("cat-file", "commit", d.commit)
    header = content.output.takeWhile(_ != '\u0000').split("\n\n", 2).head.linesIterator.toList
    _ <- ensure(kind.output == "commit" && header.filter(_.startsWith("tree ")) == List("tree " + d.merge.tree) &&
      header.filter(_.startsWith("parent ")) == List("parent " + p.endpoint), "GIT_DRAFT_CHANGED",
      "provisional tree or sole endpoint parent differs from the recorded draft")
  yield ()
