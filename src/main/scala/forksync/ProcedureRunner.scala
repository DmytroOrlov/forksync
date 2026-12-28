package forksync

import izumi.functional.bio.{BlockingIO2,F,IO2,Temporal2}
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files,Path}
import java.nio.file.attribute.PosixFilePermissions
import scala.jdk.CollectionConverters.*
import scala.util.Using
import DraftIO.*
import JournalJson.*
import ProcedureFiles.*
import ProcedureKind.*

private final class ProcedureRunner[F[+_,+_]: IO2: BlockingIO2: Temporal2](
    lock: WriteLock,git: DraftGit[F],journal: DraftStore,writes: PreparationRun[F],terminal: DraftTerminal,
    services: Services[F],initial: Preparation):
  private type Result[A] = F[Diagnostic,A]
  private type Gate = Preparation => Result[(String,DraftObservation)]
  private def io[A](body: => A): Result[A] = DraftIO[F,A](body)
  private val p = initial.plan
  private val d = initial.delivery
  private val policy = p.deliveryPolicy
  private val grant = policy.procedure.getOrElse(throw InvalidEvidence("procedure"))
  private val validation = services.validation(lock,journal,terminal,git)

  private def checkInputs(root: Path): Unit =
    grant.inputs.foreach((name,hash) => check(file(root,name).sha256 == hash,"changed approved input " + name))
    grant.steps.foreach { step =>
      val dir = root.resolve(step.workdir)
      directory(dir)
      val pkg = try parse(Files.readString(dir.resolve("package.json")))
        catch case _: InvalidEvidence => reject(unverified,"invalid package manifest in " + step.workdir)
      check(pkg.field("scripts").asObject.flatMap(_.field(step.script).asString).exists(_.nonEmpty),
        "missing package script " + step.description)
    }
    grant.allOutputs.foreach(name => file(root,name))

  // The pinned Git preview, including restored governance, is already the
  // active checkout. Run its byte-identical F0 recipe here, before publishing
  // the controlled locator. A separate install would strand the live checks.
  def prepare(gate: Gate): Result[Preparation] =
    val root = lock.repo.root
    val inputs = policy.prepareInputs.getOrElse(throw InvalidEvidence("missing preparation grant"))
    for
      (refs,_) <- gate(initial)
      _ <- git.checkGeneration(p,initial.prepared)
      ignored <- git.cmd("ls-files","--others","--ignored","--exclude-standard","--directory","-z")
      tracked <- git.cmd("ls-files","-z")
      locked <- git.cmd("cat-file","blob",initial.anchor.commit + ":bun.lock")
      r <- io {
        check(d.turns.isEmpty && initial.turn.isEmpty && d.runs.isEmpty,"preparation requires checkpoint zero")
        check(ignored.bytes.isEmpty && !exists(root.resolve("node_modules")) &&
          !tracked.output.split("\u0000").exists(_.split("/").exists(_.equalsIgnoreCase("node_modules"))),
          "preparation needs a fresh checkout without ignored files or existing node_modules")
        val recipe = p.input("script/n.py").sha256
        check(file(root,"script/n.py").sha256 == recipe,"draft script/n.py differs from the frozen F0 recipe")
        check(file(root,"bun.lock").sha256 == digest(locked.bytes),"draft bun.lock differs from checkpoint zero")
        inputs.foreach((name,hash) => check(file(root,name).sha256 == hash,"changed preparation input " + name))
        checkInputs(root)
        Focused.verifyDirectories(policy.focused)
        val home = Path.of(policy.environment("HOME"))
        mkdir(home)
        check(Files.getOwner(home) == Files.getOwner(lock.repo.journal) &&
          PosixFilePermissions.toString(Files.getPosixFilePermissions(home)) == "rwx------","expected a private preparation HOME")
        mkdir(ValidationRun.base(p))
        services.capacity(lock.repo).requireReserve()
        initial.budget()
        terminal.checkStop()
        ProcedureRun(0,EngineeringTurn.id("proc-"),Prepare,initial.anchor,recipe,digest(locked.bytes),launching = true)
      }
      // Only this caller may cross the launch marker. An unknown wait stays
      // pending on resume. Retain the real exit before consuming stdout.
      intent <- save(initial,r)
      e <- validation.procedure(intent,ProcedureRun.prepareCommand(p,r.id))
      waited = r.copy(launching = false,executions = List(e))
      saved <- save(intent,waited)
      _ <- io(check(e.released && e.error.isEmpty,"unverified preparation release or interruption"))
      (after,_) <- gate(saved)
      _ <- io(check(after == refs,"Git references changed during preparation"))
      observed <- io {
        if e.exit != 0 then
          val reason = ProcedureRun.prepareFailure(e.exit,ValidationRun.excerpt(p,e.stderr),ValidationRun.base(p).resolve(e.stderr))
          waited.copy(finished = true,issue = Some(reason))
        else
          val paths = ValidationRun.preparedPaths(p,e)
          val tools = paths.map((name,path) => name -> PublicTool(path,ImplementAuthority.hash(Path.of(path))))
          policy.bind(tools).verify(p.engineering)
          waited.copy(finished = true,tools = Some(tools))
      }.catchAll { problem =>
        if problem.code != "DIRECTED_SETTINGS_INVALID" then F.fail(problem)
        else
          F.pure(waited.copy(finished = true,issue = Some("Cannot bind script/n.py --prepare output. " + problem.message)))
      }
      done <- save(saved,observed)
    yield done

  private def save(s: Preparation,r: ProcedureRun) = io {
    val runs = s.delivery.runs.filterNot(_.after == r.after) :+ r
    journal.advance(s,s.delivery.copy(procedures = Some(runs)))
  }
  private def write(s: Preparation,args: List[String],bytes: Array[Byte] = Array.emptyByteArray,index: Option[Path] = None) =
    writes.writeBytes(s,args,bytes,index).flatMap { result =>
      if result.code == 0 then F.pure(String(result.stdout,UTF_8).stripSuffix("\n"))
      else F.fail(Diagnostic(unverified,"procedure Git " + args.head + " failed. Preserve the workspace"))
    }

  // Pack just the committed tree and its commit. No linked worktree, remote,
  // alternates or hardlinks. The independent shallow repository can run a
  // native HEAD-based preflight without access through Git to live state.
  private def checkout(s: Preparation,root: Path): Result[Map[String,FileDelta]] =
    val source = s.anchor
    val local = List("-C",root.toString)
    val db = root.resolve(".git")
    for
      _ <- io(Files.createDirectory(root))
      _ <- write(s,local ++ List("init","-q","--object-format=" + (if p.fork.length == 40 then "sha1" else "sha256")))
      ids <- git.cmd("ls-tree","-r","-t","--format=%(objectname)",source.tree)
      _ <- write(s,List("pack-objects","--quiet","--window=0","--compression=1",db.resolve("objects/pack/pack").toString),
        (source.commit + "\n" + source.tree + "\n" + ids.output + "\n").getBytes(UTF_8))
      _ <- io(Invocation.write(db.resolve("shallow"),(source.commit + "\n").getBytes(UTF_8)))
      _ <- write(s,local ++ List("switch","--quiet","--detach",source.commit))
      names <- write(s,local ++ List("status","--porcelain","--ignored","-uall"))
      identity <- write(s,local ++ List("rev-parse","HEAD","HEAD^{tree}"))
      files <- io {
        check(names.isEmpty && identity == source.commit + "\n" + source.tree,"dirty or different input")
        snapshot(root)
      }
    yield files

  private def run(s: Preparation,r: ProcedureRun,root: Path,before: Map[String,FileDelta]): Result[(Preparation,ProcedureRun)] =
    val commands = r.commands(p)
    val cmd = commands.lift(r.executions.size).getOrElse(throw InvalidEvidence("procedure step"))
    val install = r.kind == Generate && r.executions.isEmpty
    for
      intent <- save(s,r.copy(launching = true))
      observed <- validation.procedure(intent,cmd)
      live <- git.observe(intent).attempt
      e = if live.isRight then observed else observed.copy(after = "changed")
      waited = r.copy(executions = r.executions :+ e)
      saved <- save(intent,waited)
      _ <- io(check(e.released && e.error.isEmpty && e.before == e.after,"lost release, interruption or changed source"))
      after <- io(snapshot(root))
      changes = delta(before,after)
      // Check every boundary, including the last one. A later script must
      // neither overwrite an earlier result nor clean up an unapproved write.
      result <- io {
        if install then check(changes.forall(c => c.path.split("/").contains("node_modules") && !before.contains(c.path)),
          "frozen install changed committed inputs")
        else if r.kind == Preflight then check(changes.isEmpty,"preflight wrote to its input")
        val rejected = cmd.script.flatMap(step => unexpected(step.outputs,changes))
        val text = ProcedureRun.output(p,e)
        val missing = cmd.script.exists(step => !ValidationRun.stages(p,e,step))
        val problem = if e.exit != 0 then Some(s"${cmd.label} exited ${e.exit}")
          else Option.when(missing)("required generation stages were not observed")
        waited.copy(delta = if install then Nil else (r.delta ++ changes).sortBy(_.path),
          issue = problem,diagnostic = Some(text.takeRight(Procedure.diagnosticLimit)),rejectedOutput = rejected)
      }
      next <- if result.executions.size < commands.size && !result.failed then run(saved,result,root,after)
        else F.pure((saved,result))
    yield next

  private def perform(s: Preparation,r: ProcedureRun,work: Path,recipe: Array[Byte]): Result[(Preparation,ProcedureRun)] =
    val root = work.resolve("repo")
    val bin = work.resolve("bin")
    val script = work.resolve("n.py")
    for
      _ <- io {
        Files.createDirectory(work,PosixFilePermissions.asFileAttribute(
          PosixFilePermissions.fromString("rwx------")))
        Files.createDirectory(work.resolve("home"))
        Files.createDirectory(bin)
        policy.publicTools.toList.flatMap(_.keys).foreach { key =>
          val name = key.stripSuffix("_BIN").toLowerCase(java.util.Locale.ROOT)
          Files.createSymbolicLink(bin.resolve(name),Path.of(policy.environment(key)))
        }
        Invocation.write(script,recipe)
        Files.setPosixFilePermissions(script,PosixFilePermissions.fromString("r--------"))
      }
      before <- checkout(s,root)
      _ <- io {
        check(file(root,"bun.lock").sha256 == r.lock && file(root,"script/n.py").sha256 == r.recipe &&
          ImplementAuthority.hash(script) == r.recipe,"lock or recipe mismatch")
        if r.kind == Generate then
          check(d.setup.forall(_.lock == r.lock),"bun.lock changed since preparation")
          checkInputs(root)
      }.catchAll { problem =>
        // Only these checks prove refusal before the first launch marker.
        // Never translate a lost Git wait or an error from run into a refusal.
        if problem.code != unverified then F.fail(problem)
        else save(s,r.copy(finished = true,issue = Some(problem.message))).flatMap(_ => F.fail(problem))
      }
      result <- run(s,r,root,before)
      _ <- io {
        regular(script)
        check(ImplementAuthority.hash(script) == r.recipe,"protected recipe changed")
      }
    yield result

  // Hash exactly the captured bytes into private Git objects first. Never
  // stage a path by name from an editable checkout or disposable directory.
  private def revision(s: Preparation,r: ProcedureRun,root: Path): Result[Revision] =
    writes.withIndex(s,r.source.tree) { index =>
      for
        entries <- F.traverse(r.delta) { fileChange =>
          if fileChange.mode == "deleted" then F.pure("0 " + "0"*p.fork.length + "\t" + fileChange.path)
          else for
            bytes <- io {
              val path = root.resolve(fileChange.path)
              regular(path)
              val bytes = Files.readAllBytes(path)
              check(digest(bytes) == fileChange.sha256 && file(root,fileChange.path) == fileChange,"generated bytes changed")
              bytes
            }
            oid <- write(s,List("hash-object","-w","--stdin"),bytes)
          yield fileChange.mode + " " + oid + "\t" + fileChange.path
        }
        _ <- write(s,List("update-index","-z","--index-info"),entries.mkString("","\u0000","\u0000").getBytes(UTF_8),Some(index))
        tree <- write(s,List("write-tree"),index = Some(index))
        commit <- write(s,List("commit-tree",tree,"-p",r.source.commit,"-m","ForkSync generation " + p.id))
      yield Revision(tree,commit)
    }

  // The pending intent permits only the old clean state, the exact new
  // index and bytes, or that same state with the ref transaction complete.
  private def adopt(s: Preparation,r: ProcedureRun,next: Revision,gate: Gate): Result[Preparation] = for
    (_,observed) <- gate(s)
    installed <- git.staged(r.source,r.delta)
    _ <- if installed then F.unit else for
      patch <- git.cmd("diff","--binary","--no-ext-diff","--no-textconv","--no-renames",r.source.commit,next.commit,"--")
      _ <- io {
        journal.verify(s)
        s.budget()
      }
      _ <- write(s,List("apply","--index","--whitespace=nowarn","-"),patch.bytes)
    yield ()
    _ <- git.verifyIndex(next.tree)
    _ <- writes.gate(s)
    _ <- io(r.delta.foreach(f => check(file(lock.repo.root,f.path) == f,"installed bytes differ")))
    ref = r.retained(p,next)
    verify = List(p.source,p.destination).distinct.map(b => s"verify refs/heads/$b ${p.fork}\n").mkString
    _ <- if observed.head == next.commit then F.unit else
      write(s,List("update-ref","--no-deref","--stdin"),(verify + s"create $ref ${next.commit}\n" +
        s"update refs/heads/${p.work} ${next.commit} ${r.source.commit}\n").getBytes(UTF_8)).void
    actual <- writes.gate(s)
    _ <- io(check(actual.head == next.commit && actual.retained.get(ref).contains(next.commit),"checkpoint not retained"))
    done <- save(s,r.copy(finished = true))
  yield done

  def execute(gate: Gate): Result[Preparation] = d.pendingRun match
    case Some(r) => r.revision match
      case Some(next) => adopt(initial,r,next,gate)
      case None => F.fail(Diagnostic("DIRECTED_PROCEDURE_UNKNOWN","procedure may have launched. Preserve streams and workspace. No retry"))
    case None =>
      for
        _ <- gate(initial)
        recipe <- git.cmd("cat-file","blob",initial.anchor.commit + ":script/n.py")
        locked <- git.cmd("cat-file","blob",initial.anchor.commit + ":bun.lock")
        r <- io {
          services.capacity(lock.repo).requireReserve()
          initial.budget()
          terminal.checkStop()
          ProcedureRun(d.turns.size,EngineeringTurn.id("proc-"),d.requested.getOrElse(Preflight),
            initial.anchor,digest(recipe.bytes),digest(locked.bytes))
        }
        intent <- save(initial,r)
        work = r.workspace
        (saved,result) <- perform(intent,r,work,recipe.bytes)
        _ <- gate(saved)
        next <- if result.delta.isEmpty || result.failed then F.pure(Option.empty[Revision])
          else revision(saved,result,work.resolve("repo")).map(Some(_))
        pinned <- save(saved,result.copy(revision = next,finished = next.isEmpty))
        _ <- io {
          terminal.notice(s"${r.kind.code} | ${result.delta.size} paths | ${if result.failed then "failed" else "verified"}")
          if !result.failed then
            Using.resource(Files.walk(work))(_.iterator().asScala.toList.reverse.foreach(Files.delete))
        }
      yield pinned
