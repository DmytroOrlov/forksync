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
    destination: Option[String], work: Option[String], retained: Map[String, String], uncheckpointed: Option[List[FileDelta]] = None)

private final class DraftGit[F[+_, +_]: IO2: BlockingIO2](git: GitRepository[F], repo: Checkout):
  private type Result[A] = F[Diagnostic, A]
  private def io[A](body: => A) = DraftIO[F, A](body)
  private def read[A](action: F[Diagnostic | IOException, A]): Result[A] = action.catchAll {
    case d: Diagnostic => F.fail(d)
    case _: IOException => F.fail(Diagnostic("GIT_UNAVAILABLE", "cannot read the local Git repository"))
  }
  def cmd(args: String*) = read(git.checked(repo, args*))
  // Only an opted-in generator prohibits manual conflict repair. Check the
  // project's own marks on the actual merge before reserving a model turn.
  def checkGeneration(p: DraftPlan,d: Provisional): Result[Unit] =
    val outputs = p.deliveryPolicy.generatedPaths.toSet
    val paths = d.conflicts.map(name => MergeEvidence.display(name).value).filterNot(outputs)
    if outputs.isEmpty || paths.isEmpty then F.unit
    else for
      attrs <- read(git.run(repo,List("check-attr","--source=" + p.fork,"-z","--stdin","linguist-generated"),
        paths.mkString("","\u0000","\u0000")))
      rows = attrs.output.split("\u0000",-1).toList.dropRight(1).grouped(3).toList
      _ <- ensure(attrs.code == 0 && rows.map(_.take(2)) == paths.map(name => List(name,"linguist-generated")),
        "DIRECTED_GENERATION_UNVERIFIED","cannot verify generated conflicts at the approved fork")
      missing = rows.collect { case List(path,_,"set" | "true") => path }
      _ <- ensure(missing.isEmpty,"DIRECTED_GENERATION_REQUIRED",
        "generated conflicts outside the approved procedure. No model turn reserved. Include the responsible script and outputs in a fresh approval for " +
          missing.mkString(", "))
    yield ()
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

  def direct(name: String): Result[Option[String]] = for
    _ <- io(protect(List(heads(name),"logs/" + heads(name))))
    symbolic <- optional("symbolic-ref", "--no-recurse", "-q", heads(name))
    _ <- ensure(symbolic.isEmpty, "DIRECTED_SYMBOLIC_REF", s"branch $name must be a direct local ref")
    value <- read(git.destination(repo, name))
  yield value

  private def workspace(requireClean: Boolean = true): Result[Position] = for
    _ <- io {
      protect(List("HEAD", "index", "config", "packed-refs", "logs/HEAD", "objects", "refs", "info"))
      if List("commondir", "worktrees", "shallow", "info/grafts", "objects/info/alternates").exists(
          name => DraftIO.exists(repo.gitDir.resolve(name))) then
        DraftIO.reject("GIT_UNSUPPORTED_REPOSITORY", "use an independent full clone without worktrees, alternates or grafts")
    }
    _ <- git.validateLocal(repo).catchAll {
      case d: Diagnostic => F.fail(d)
      case _: IOException => F.fail(Diagnostic("GIT_UNAVAILABLE", "cannot check local repository configuration"))
    }
    config <- cmd("config", "--local", "--null", "--list")
    flags <- cmd("ls-files", "-v", "-z")
    _ <- ensure(String(flags.bytes, ISO_8859_1).split("\u0000").forall(s => s.isEmpty || s.startsWith("H ")),
      "GIT_UNSUPPORTED_INDEX_FLAG", "use a clean, fully populated index without assume-unchanged or skip-worktree flags")
    ref <- optional("symbolic-ref", "--no-recurse", "-q", "HEAD")
    source <- F.fromOption(Diagnostic("DIRECTED_SOURCE_BRANCH_REQUIRED", "check out a prepared local branch"))(
      ref.filter(_.startsWith("refs/heads/")).map(_.stripPrefix("refs/heads/")))
    _ <- branchName(source)
    ids <- cmd("rev-parse", "HEAD", "HEAD^{tree}").map(_.output.linesIterator.toList)
    _ <- ensure(ids.size == 2, "GIT_HEAD_MISMATCH", "HEAD must identify the direct local branch tip")
    head = ids.head
    tree = ids.last
    clean <- if requireClean then read(git.cleanAt(repo, head)) else io(git.noOperation(repo))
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

  private val missing = Diagnostic("GIT_RETAINED_OBJECT_MISSING", "a required Git object is unavailable or has the wrong type. Restore the recorded objects before resuming")

  // Read raw payloads by their byte counts. Never split a blob or a
  // commit message on a delimiter supplied by the repository.
  def objects(ids: List[String], kind: String, headers: Boolean = false): Result[List[Array[Byte]]] =
    if ids.isEmpty then F.pure(Nil)
    else for
      result <- read(git.run(repo, List("cat-file", if headers then "--batch-check" else "--batch"), ids.mkString("", "\n", "\n")))
      bytes <- io {
        if result.code != 0 then throw DraftIO.Rejected(missing)
        val in = new java.io.ByteArrayInputStream(result.bytes)
        val records = ids.map { id =>
          val line = Iterator.continually(in.read()).takeWhile(b => b >= 0 && b != 10).map(_.toChar).mkString
          val length = line.stripPrefix(s"$id $kind ").toIntOption.filter(_ >= 0).getOrElse(throw DraftIO.Rejected(missing))
          if headers then Array.emptyByteArray
          else
            if length > in.available() then throw DraftIO.Rejected(missing)
            val value = in.readNBytes(length)
            if in.read() != 10 then throw DraftIO.Rejected(missing)
            value
        }
        if in.available() != 0 then throw DraftIO.Rejected(missing)
        records
      }
    yield bytes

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
        commits <- objects(ids, "commit")
        parents <- F.traverse(commits) { bytes =>
          val header = String(bytes, ISO_8859_1).split("\n\n", 2).head.linesIterator.toList
          val parent = header.filter(_.startsWith("parent ")).map(_.drop(7))
          ensure(parent.size == 1 && header.count(_.startsWith("author ")) == 1 &&
            header.count(_.startsWith("encoding ")) <= 1 && parent.head.matches(s"[0-9a-f]{${fork.length}}"), invalid, hint)
            .map(_ => parent.head)
        }
        _ <- objects(parents.distinct.filterNot(ids.toSet), "commit", headers = true)
        _ <- ensure(selection.isDefined || (ids.last == fork && parents == start :: ids.init), invalid,
          "automatic selection requires the entire linear U0..F0 history. " + hint)
      yield History.References(ids)

  def inputs(fork: String): Result[List[ProjectInput]] =
    val paths = DraftPlan.required :+ "AGENTS.md"
    for
      listing <- cmd((List("ls-tree", "-z", fork, "--") ++ paths)*)
      entries = String(listing.bytes, UTF_8).split("\u0000").toList.flatMap { record =>
        record.split("\t", 2) match
          case Array(meta, path) => Some(path -> meta)
          case _ => None
      }.toMap
      present = paths.filter(p => p != "AGENTS.md" || entries.contains(p))
      blobs <- F.traverse(present) { path =>
        val problem = Diagnostic("DIRECTED_INPUT_MISSING", s"prepare a regular tracked file at F0 for $path")
        F.fromOption(problem)(entries.get(path).filter(_.matches(s"100(644|755) blob [a-f0-9]{${fork.length}}"))).map(_.split(" ").last)
      }
      payloads <- objects(blobs, "blob")
      files <- F.traverse(present.zip(blobs).zip(payloads)) { case ((path, blob), data) =>
        val valid = path == "script/n.py" || (try UTF_8.newDecoder().decode(ByteBuffer.wrap(data)).toString.strip().nonEmpty
          catch case _: java.nio.charset.CharacterCodingException => false)
        ensure(valid, "DIRECTED_INPUT_MISSING", s"prepare a regular tracked file at F0 for $path").map(_ =>
          ProjectInput(path, blob, digest(data), Base64.getEncoder.encodeToString(data)))
      }
    yield files

  private def branches(p: DraftPlan, repeat: Boolean = false): Result[Unit] = for
    _ <- branchName(p.destination)
    _ <- branchName(p.work)
    names = List(p.source, p.destination, p.work).map(_.toLowerCase(java.util.Locale.ROOT))
    _ <- ensure((names.distinct.size == 3 || repeat && p.source == p.destination && p.work != p.source) && !names.exists(x => names.exists(_.startsWith(x + "/"))),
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

  def select(id: String, identity: String, request: DraftRequest.Run, prior: Option[Preparation] = None): Result[DraftPlan] = for
    start <- workspace()
    tip <- direct(start.branch)
    _ <- ensure(tip.contains(start.head), "GIT_HEAD_MISMATCH", "HEAD must identify the direct local branch tip")
    target <- resolve(request.target, start.head.length)
    upstream <- base(start.head, target, request.upstream)
    _ <- ensure(prior.forall(s => s.plan.endpoint == upstream && s.delivery.candidate.exists(_.tip.commit == start.head) &&
        start.branch == s.plan.destination && (!request.explicitDestination || request.destination == start.branch)),
      "DIRECTED_PAIR_INVALID","the next update must start on the returned destination at the accepted upstream and tip")
    defaults = prior.flatMap(s => s.delivery.candidate.map(c =>
      if s.plan.history == History.Single then "single" else c.commits.map(_.commit).mkString(",")))
    history <- series(upstream, start.head, request.series.orElse(defaults))
    files <- inputs(start.head)
    proposal = DraftPlan(id, repo.root.toString, identity, start.config, start.branch, upstream, start.head,
      start.tree, target, history, prior.fold(request.destination)(_.plan.destination), None, files, preserveGovernance = true)
    _ <- branches(proposal,prior.isDefined)
    _ <- io(protect(List(proposal.namespace, "logs/" + proposal.namespace)))
    destination <- direct(proposal.destination)
    _ <- ensure(destination.forall(_ == proposal.fork), "DIRECTED_DESTINATION_MOVED", "choose an absent destination or one at F0")
    work <- direct(proposal.work)
    refs <- directRefs(proposal.namespace)
    _ <- ensure(work.isEmpty && refs.isEmpty, "GIT_BRANCH_CONFLICT", "the assigned preparation refs are already in use")
  yield proposal.copy(previous = destination)

  def verifyEvidence(s: Preparation): Result[Unit] = for
    _ <- verifyPlan(s.plan)
    _ <- F.traverse(s.delivery.turns.flatMap(t => t.revision.map(r => (t,r)))) { (t,revision) =>
      t.dispatch match
        case Some(x) => verifyRevision(x.anchor.commit,revision)
        case None => F.fail(Diagnostic("DIRECTED_EVIDENCE_CHANGED","missing checkpoint dispatch"))
    }
    _ <- F.traverse(s.delivery.runs)(verifyProcedure)
    _ <- s.draft match
      case None => F.unit
      case Some(d) => verifyTree(d.merge).flatMap(_ => verifyCommit(s.plan, d))
  yield ()

  def verifyStatus(s: Preparation): Result[DraftObservation] = for
    _ <- verifyEvidence(s)
    position <- observe(s)
    _ <- if s.plan.delivery.isEmpty then F.unit else io(DeliveryRun.replay(s)).void
    _ <- if s.delivery.promotion.isEmpty then F.unit else F.fromEither(DeliveryRun.decision(s)).void
    _ <- F.traverse(s.delivery.candidate.toList)(c => Series.verify(this,s.plan,c,c.tip.tree))
    result <- s.turn match
      case None => F.pure(position)
      case Some(t) =>
        val d = s.anchor
        val input = new Invocation(repo,s.plan,s.prepared,t.dispatch)
        for
          _ <- io {
            if t.at(Phase.Launch) then input.verify(t)
            t.result.foreach(_ => input.messages(t))
          }
          hash <- refsHash(s.plan,d,s.turn)
          _ <- F.ifThenFail(hash != t.refsHash)(unknown)
          _ <- t.revision.fold(F.unit)(r => verifyRevision(d.commit,r))
          live <- if !t.sent || t.complete then F.pure(position) else for
            changes <- delta(d,t)
            _ <- F.ifThenFail(t.delta.orElse(t.stopped).exists(_ != changes))(unknown)
          yield position.copy(uncheckpointed = Some(changes))
        yield live
  yield result

  private def verifyPlan(p: DraftPlan): Result[Unit] = for
    _ <- branchName(p.source)
    _ <- branches(p,p.delivery.exists(_.predecessor.isDefined))
    _ <- resolve(p.endpoint, p.fork.length)
    _ <- base(p.fork, p.endpoint, Some(p.base))
    tree <- cmd("rev-parse", s"${p.fork}^{tree}")
    _ <- ensure(tree.output == p.tree, "GIT_SOURCE_CHANGED", "the original F0 tree is unavailable")
    _ <- series(p.base, p.fork, Some(if p.history == History.Single then "single" else p.history.ids.mkString(",")))
    files <- inputs(p.fork)
    _ <- ensure(files == p.inputs, "DIRECTED_AUTHORITY_CHANGED", "tracked project authority differs from F0")
  yield ()

  private def directRefs(prefixes: String*): Result[Map[String,String]] = for
    refs <- cmd((List("for-each-ref", "--format=%(refname) %(objectname) %(symref)") ++ prefixes)*)
    _ <- ensure(refs.error.isEmpty && refs.output.linesIterator.forall(_.endsWith(" ")),
      "GIT_RETENTION_CHANGED", "unexpected symbolic or broken branch or retention ref")
  yield refs.output.linesIterator.map(line => line.takeWhile(_ != ' ') -> line.dropWhile(_ != ' ').trim).toMap

  def observe(s: Preparation): Result[DraftObservation] =
    val p = s.plan
    val expected = s.draft.fold(Map.empty[String, String])(_.refs(p)) ++ s.delivery.refs(p)
    for
      identity <- io(WriteLock.identity(repo))
      _ <- ensure(p.repository == identity && p.checkout == repo.root.toString,
        "GIT_CHECKOUT_CHANGED", "this is not the original checkout")
      _ <- io(protect((List(heads(p.source), heads(p.destination), heads(p.work), p.namespace) ++ expected.keys)
        .flatMap(ref => List(ref, "logs/" + ref))))
      // Observe all three tips and retention together. A dangling symref
      // can be absent from for-each-ref, so never infer absence from it.
      snapshot <- directRefs(p.namespace,heads(p.source),heads(p.destination),heads(p.work))
      branch = (name: String) => snapshot.get(heads(name)).fold(direct(name))(id => F.pure(Option(id)))
      source <- branch(p.source)
      dest <- branch(p.destination)
      work <- branch(p.work)
      refs = snapshot.filter((name,_) => name == p.namespace || name.startsWith(p.namespace + "/"))
      _ <- ensure(p.source == p.destination || source.contains(p.fork), "GIT_ORIGINAL_BRANCH_MOVED", "the source branch moved from F0")
      promoted = s.delivery.promotion.nonEmpty && s.delivery.candidate.exists(c => dest.contains(c.tip.commit))
      _ <- ensure(promoted || !s.delivery.accepted && (dest.contains(p.fork) || (s.step == Destination && dest == p.previous)),
        "DIRECTED_DESTINATION_MOVED", "the destination differs from its recorded tip")
      activation = s.step == Activate || s.step == Prepared
      revision = s.turn.flatMap(t => t.revision.map(r => t.retained(p,r) -> r))
      generated = s.delivery.pendingRun.flatMap(g => g.revision.map(r => g.retained(p,r) -> r))
      possible = revision.orElse(generated).orElse(s.delivery.pendingShape.flatMap(_.candidate.map(c => c.retained(p) -> c.tip)))
      advanced = possible.exists((_, r) => work.contains(r.commit))
      allowed = expected ++ possible.map((ref,r) => ref -> r.commit)
      _ <- ensure(refs.forall((k,v) => allowed.get(k).contains(v)) &&
          (!activation || expected.forall((k,v) => refs.get(k).contains(v))) && (!advanced || refs == allowed),
        "GIT_RETENTION_CHANGED", "retained Git objects differ from the recorded draft")
      _ <- ensure((!s.turn.exists(t => t.complete && t.revision.isDefined) || advanced) &&
        (work.isEmpty || (activation && work == s.draft.map(d => s.delivery.anchor(d).commit)) || advanced), "GIT_BRANCH_CONFLICT", "unexpected work branch tip")
      position <- workspace(requireClean = !s.turn.exists(t => t.sent && !t.complete) && generated.isEmpty)
      _ <- F.traverse(generated.toList) { (_,r) =>
        val delta = s.delivery.pendingRun.toList.flatMap(_.delta)
        for
          installed <- staged(s.anchor,delta)
          _ <- F.ifThenFail(advanced && !installed)(unknown)
          tree = if installed then r.tree else s.anchor.tree
          _ <- verifyIndex(tree)
          changes <- cmd("diff","--name-only","-z",tree,"--")
          untracked <- cmd("ls-files","--others","--exclude-standard","-z")
          _ <- F.ifThenFail(changes.bytes.nonEmpty || untracked.bytes.nonEmpty)(unknown)
        yield ()
      }
      _ <- ensure(position.config == p.configHash, "GIT_CONFIG_CHANGED", "local Git configuration changed after approval")
      active = activation && position.branch == p.work && work.contains(position.head) &&
        (s.draft.exists(_ => position.head == s.anchor.commit && position.tree == s.anchor.tree) ||
          possible.exists((_,r) => position.head == r.commit && position.tree == r.tree))
      original = position.branch == p.source && position.head == p.fork && position.tree == p.tree
      returned = s.delivery.accepted && position.branch == p.destination && promoted && dest.contains(position.head) && work == dest
      review = s.delivery.handoff.map(_.phase)
      parked = original && review.exists(_ != ReviewPhase.Authorized) && work.contains(s.anchor.commit)
      _ <- ensure((active && !s.delivery.done && !s.delivery.awaiting) || parked || returned || (s.step != Prepared && original), "DIRECTED_WORKSPACE_CHANGED",
        "checkout differs from the approved source or recorded activation. Preserve the current work")
    yield DraftObservation(position.branch, position.head, active, dest, work, refs)

  def verifyTree(merge: MergeEvidence): Result[Unit] = for
    tree <- cmd("cat-file", "-t", merge.tree)
    _ <- ensure(tree.output == "tree", "GIT_DRAFT_TREE_INVALID", "merge result does not name a tree")
    _ <- objects(merge.stages.filter(_.mode != "160000").map(_.oid).distinct, "blob", headers = true)
    _ <- objects(merge.stages.filter(_.mode == "160000").map(_.oid).distinct, "commit", headers = true)
  yield ()

  private def differences(from: String, to: String, paths: List[String]) =
    cmd((List("diff-tree", "-r", "--no-renames", "--ignore-submodules=none", "--name-only", "-z", from, to, "--") ++ paths)*)
      .map(r => names(r.bytes).sorted)

  def authorityChanges(p: DraftPlan, tree: String): Result[List[String]] =
    if !p.preserveGovernance then F.pure(Nil)
    else for
      paths <- differences(tree, p.tree, ImplementAuthority.governingPaths)
      _ <- ensure(paths.forall(ImplementAuthority.governingPaths.contains), "DIRECTED_AUTHORITY_CHANGED",
        "a governing path contains other files. Preserve the merge and inspect the path collision")
    yield paths

  def verifyCommit(p: DraftPlan, d: Provisional): Result[Unit] = for
    kind <- cmd("cat-file", "-t", d.commit)
    content <- cmd("cat-file", "commit", d.commit)
    header = content.output.takeWhile(_ != '\u0000').split("\n\n", 2).head.linesIterator.toList
    _ <- ensure(kind.output == "commit" && header.filter(_.startsWith("tree ")) == List("tree " + d.tree) &&
      header.filter(_.startsWith("parent ")) == List("parent " + p.endpoint), "GIT_DRAFT_CHANGED",
      "provisional tree or sole endpoint parent differs from the recorded draft")
    // Both before pinning and on recovery, compare the effective tree with
    // F0 on governing paths and with the raw merge everywhere else.
    remaining <- authorityChanges(p, d.tree)
    _ <- ensure(remaining.isEmpty, "DIRECTED_AUTHORITY_CHANGED", "draft does not preserve F0 governance")
    _ <- F.traverse(d.restored.toList) { r =>
      differences(d.merge.tree, r.tree, Nil).flatMap(paths =>
        ensure(p.preserveGovernance && paths == r.paths && paths.forall(ImplementAuthority.governingPaths.contains),
          "GIT_DRAFT_CHANGED", "draft differs from the raw merge outside the approved restoration"))
    }
  yield ()

  def initialEvidence(p: DraftPlan, candidate: Option[Candidate] = None, checkpoint: Option[Revision] = None): Result[Array[Byte]] =
    val context = if p.delivery.isDefined then "--unified=3" else "--unified=1000000"
    // Keep exact object identities. Repeating base85 payloads for every
    // role and history view obscures the surrounding reviewable changes.
    val binary = if p.delivery.exists(_.evidence.isDefined) then "--full-index" else "--binary"
    val format = List("--no-ext-diff", "--no-textconv", "--no-color", "--find-renames", binary)
    for
      ignored <- optional("check-ignore", "--no-index", "--", Invocation.statePath)
      _ <- ensure(ignored.isDefined, "DIRECTED_INPUT_COLLISION", "the state locator must be ignored at the active checkpoint")
      tracked <- cmd("ls-files", "-z", "--", Invocation.locator)
      _ <- ensure(tracked.bytes.isEmpty, "DIRECTED_INPUT_COLLISION", "the state locator must not be tracked")
      delta <- cmd((List("diff", context) ++ format ++ List(p.base, p.fork, "--"))*)
      incoming <- cmd((List("diff", context) ++ format ++ List(p.base, p.endpoint, "--"))*)
      history <- if p.history.ids.isEmpty then F.pure(Array.emptyByteArray)
        else cmd((List("show", "--no-walk=unsorted", "--format=fuller") ++ format ++ p.history.ids ++ List("--"))*).map(_.bytes)
      current <- F.traverse(checkpoint.toList.filterNot(r => candidate.exists(_.tip == r))) { r =>
        cmd((List("diff") ++ Series.splitFormat ++ List("--no-renames",binary,p.endpoint,r.commit,"--"))*).map(v =>
          ("E to current checkpoint " + r.commit + "\n").getBytes(UTF_8) ++ v.bytes)
      }
      actual <- F.traverse(candidate.toList.flatMap(_.commits)) { r =>
        cmd((List("show","--format=fuller") ++ format ++ List(r.commit,"--"))*).map(v =>
          ("Actual parent-to-child " + r.commit + "\n").getBytes(UTF_8) ++ v.bytes)
      }
    yield
      val chunks = List("U0 to F0\n".getBytes(UTF_8),delta.bytes,"U0 to E\n".getBytes(UTF_8),incoming.bytes,
        "Ordered references\n".getBytes(UTF_8),history) ++ current ++ actual
      val evidence = new Array[Byte](chunks.map(_.length).sum)
      var start = 0
      chunks.foreach { chunk =>
        System.arraycopy(chunk,0,evidence,start,chunk.length)
        start += chunk.length
      }
      evidence

  // Only these two exact changes are permitted to the entire ref set.
  // Normalize the work ref and omit its new retention name after checking
  // their actual values in observe, including a lost update-ref receipt.
  def refsHash(p: DraftPlan, d: Revision, turn: Option[EngineeringTurn]): Result[String] = for
    refs <- cmd("for-each-ref", "--format=%(refname) %(objectname) %(symref)")
    _ <- ensure(refs.error.isEmpty, "GIT_RETENTION_CHANGED", "broken Git reference")
    retention = turn.flatMap(t => t.revision.map(r => t.retained(p,r)))
    lines = String(refs.bytes, ISO_8859_1).linesWithSeparators.filterNot(line =>
      retention.exists(ref => line.startsWith(ref + " ")) || p.delivery.nonEmpty &&
        (line.startsWith(p.namespace + "/shaped/") || line.startsWith(p.namespace + "/provisional/") && !line.startsWith(p.namespace + "/provisional/0000-"))).map { line =>
      if line.startsWith(heads(p.work) + " ") then heads(p.work) + " " + (if p.delivery.nonEmpty then p.endpoint else d.commit) + " \n"
      else if p.delivery.nonEmpty && line.startsWith(heads(p.destination) + " ") then heads(p.destination) + " " + p.fork + " \n"
      else line
    }
  yield digest(lines.mkString.getBytes(ISO_8859_1))

  def indexEntries(): Result[Array[Byte]] = cmd("ls-files", "--stage", "-z").map(_.bytes)
  def indexHash(): Result[String] = indexEntries().map(digest)

  private val unknown = Diagnostic("DIRECTED_UNKNOWN_WORK", "workspace or index differs from the attributable edit. Preserve all files")
  private def names(data: Array[Byte]): List[String] =
    UTF_8.newDecoder().decode(ByteBuffer.wrap(data)).toString.split("\u0000").toList.filter(_.nonEmpty)

  // Hash bytes before staging. A gitlink, symlink, non-regular path or
  // protected path can never be swept into the provisional commit.
  def delta(d: Revision, t: EngineeringTurn): Result[List[FileDelta]] = for
    staged <- cmd("diff", "--cached", "--no-renames", "--ignore-submodules=none", "--name-only", "-z", d.commit, "--")
    index <- indexHash()
    _ <- F.ifThenFail(index != t.indexHash && !t.at(Phase.Checkpoint))(unknown)
    tracked <- cmd("diff", "--no-renames", "--ignore-submodules=none", "--name-only", "-z", d.commit, "--")
    untracked <- cmd("ls-files", "--others", "--exclude-standard", "-z")
    result <- io {
      val paths = (names(tracked.bytes) ++ names(untracked.bytes)).distinct.sorted
      val added = names(staged.bytes).sorted
      if (added.nonEmpty && (!t.at(Phase.Checkpoint) || added != paths)) ||
          (added.isEmpty && index != t.indexHash) then throw DraftIO.Rejected(unknown)
      paths.map { name =>
        val path = repo.root.resolve(name)
        if !path.startsWith(repo.root) || path != path.normalize() || name.endsWith("/") ||
            ImplementAuthority.protectedPath(name) then throw DraftIO.Rejected(unknown)
        if !DraftIO.exists(path) then FileDelta(name, "deleted", "")
        else
          DraftIO.regular(path)
          val mode = Files.getAttribute(path, "unix:mode").asInstanceOf[Int]
          FileDelta(name, if (mode & 64) != 0 then "100755" else "100644", digest(Files.readAllBytes(path)))
      }
    }
  yield result

  private def originalBytes(d: Revision, edits: List[String]): Result[List[(String,String,Array[Byte])]] =
    if edits.isEmpty then F.pure(Nil)
    else for
      files <- cmd((List("ls-tree", "-z", d.commit, "--") ++ edits)*)
      entries <- io(names(files.bytes).map { record =>
        record.split("\t",2) match
          case Array(meta,path) if meta.matches("100(644|755) blob [a-f0-9]+") => (path,meta.take(6),meta.split(" ").last)
          case _ => throw DraftIO.Rejected(unknown)
      })
      contents <- objects(entries.map(_._3), "blob")
    yield entries.zip(contents).map { case ((path,mode,_),bytes) => (path,mode,bytes) }

  def originalDeltas(d: Revision, edits: List[String]): Result[List[FileDelta]] =
    originalBytes(d,edits).map(_.map((path,mode,bytes) => FileDelta(path,mode,digest(bytes))))

  def originals(d: Revision, edits: List[String]): Result[Map[String,NativeEdits.FileContent]] = for
    blobs <- originalBytes(d,edits)
    result <- io(blobs.map { (path,mode,bytes) =>
      val text = UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString
      path -> NativeEdits.FileContent(mode,text)
    }.toMap)
  yield result

  // Git omits ignored paths and net-zero changes. Every tool path must
  // nevertheless have its exact final bytes, existence and executable bit.
  def verifyTouched(paths: List[String], after: Map[String,NativeEdits.FileContent]): Unit =
    paths.foreach { name =>
      val path = repo.root.resolve(name)
      after.get(name) match
        case None => if DraftIO.exists(path) then throw DraftIO.Rejected(unknown)
        case Some(expected) =>
          DraftIO.regular(path)
          val mode = Files.getAttribute(path,"unix:mode").asInstanceOf[Int]
          if ((mode & 64) != 0) != (expected.mode == "100755") ||
              !Files.readAllBytes(path).sameElements(expected.text.getBytes(UTF_8)) then throw DraftIO.Rejected(unknown)
    }

  private def verifyProcedure(run: ProcedureRun): Result[Unit] = for
    recipe <- cmd("cat-file","blob",run.source.commit + ":script/n.py")
    lock <- cmd("cat-file","blob",run.source.commit + ":bun.lock")
    _ <- F.ifThenFail(digest(recipe.bytes) != run.recipe || digest(lock.bytes) != run.lock)(unknown)
    _ <- F.traverse(run.revision.toList) { r =>
      for
        _ <- verifyRevision(run.source.commit,r)
        actual <- cmd("diff","--raw","--no-abbrev","--no-renames","-z",run.source.commit,r.commit,"--")
        verified <- fileDeltas(actual)
        _ <- F.ifThenFail(verified != run.delta)(unknown)
      yield ()
    }
  yield ()

  def staged(d: Revision, files: List[FileDelta]): Result[Boolean] = for
    changes <- cmd("diff", "--cached", "--raw", "--no-abbrev", "--no-renames", "-z", d.commit, "--")
    actual <- fileDeltas(changes)
    _ <- F.ifThenFail(actual.nonEmpty && actual != files)(unknown)
  yield actual == files

  private def fileDeltas(changes: GitResult): Result[List[FileDelta]] = for
    entries <- io {
      names(changes.bytes).grouped(2).map {
        case List(meta,path) =>
          val parts = meta.split(" ")
          if parts.length != 5 || !Set("A","D","M")(parts.last) then throw DraftIO.Rejected(unknown)
          (path, parts(1), parts(3))
        case _ => throw DraftIO.Rejected(unknown)
      }.toList.sortBy(_._1)
    }
    contents <- objects(entries.filterNot(_._2 == "000000").map(_._3), "blob")
    actual = {
      val blobs = contents.iterator
      entries.map { (path,mode,_) =>
        if mode == "000000" then FileDelta(path,"deleted","") else FileDelta(path,mode,digest(blobs.next()))
      }
    }
  yield actual

  def verifyIndex(tree: String): Result[Unit] =
    optional("diff", "--quiet", "--cached", "--ignore-submodules=none", tree, "--")
      .flatMap(matches => F.ifThenFail(matches.isEmpty)(unknown))

  def verifyRevision(parent: String, revision: Revision): Result[Unit] = for
    content <- cmd("cat-file", "commit", revision.commit)
    header = content.output.split("\n\n", 2).head.linesIterator.toList
    _ <- ensure(header.filter(_.startsWith("tree ")) == List("tree " + revision.tree) &&
      header.filter(_.startsWith("parent ")) == List("parent " + parent), "GIT_CHECKPOINT_CHANGED",
      "retained implementation does not have the recorded tree and sole draft parent")
  yield ()
