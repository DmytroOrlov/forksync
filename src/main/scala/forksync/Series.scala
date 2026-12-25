package forksync

import izumi.functional.bio.{BlockingIO2,F,IO2}
import java.nio.charset.StandardCharsets.{ISO_8859_1,UTF_8}
import java.nio.file.{Files,Path}
import zio.json.ast.Json
import Json.*
import DraftIO.*
import JournalJson.*

private object Series:
  val splitFormat = List("--no-color","--no-ext-diff","--no-textconv","-U0")
  private case class Entry(mode: String, oid: String)
  private case class Change(path: String, old: Entry, next: Entry)
  private case class Reference(parent: String, author: String, encoding: String, message: String)
  private def source(raw: Array[Byte]): Reference =
    val parts = String(raw,ISO_8859_1).split("\n\n",2)
    val lines = parts.head.split("\n").toList
    val parents = lines.filter(_.startsWith("parent "))
    val authors = lines.filter(_.startsWith("author "))
    val encoding = lines.filter(_.startsWith("encoding "))
    if parts.length != 2 || parents.size != 1 || authors.size != 1 || encoding.size > 1 then throw InvalidEvidence("reference")
    Reference(parents.head.drop(7),authors.head,encoding.map("\n" + _).mkString,parts.last)

  // Keep the original raw bytes. Decoding the message as UTF-8 or using
  // commit-tree would change some legitimate encodings and final newlines.
  private def commit(p: DraftPlan, parent: String, tree: String, ref: Option[Reference]) =
    val who = s"ForkSync Controller <controller@forksync.invalid> ${p.deliveryPolicy.approvedMs / 1000} +0000"
    val meta = ref.getOrElse(Reference(parent,"author " + who,"",s"Maintain fork on ${p.endpoint}\n"))
    s"tree $tree\nparent $parent\n${meta.author}\ncommitter $who${meta.encoding}\n\n${meta.message}".getBytes(ISO_8859_1)

  private def parseDelta(raw: Array[Byte]): List[Change] =
    String(raw,ISO_8859_1).split("\u0000").toList.filter(_.nonEmpty).grouped(2).map {
      case List(header,path) => header.drop(1).split(" ") match
        case Array(before,after,old,next,_) => Change(path,Entry(before,old),Entry(after,next))
        case _ => throw InvalidEvidence("diff")
      case _ => throw InvalidEvidence("path")
    }.toList

  def verify[F[+_,+_]: IO2: BlockingIO2](git: DraftGit[F],p: DraftPlan,c: Candidate,expected: String): F[Diagnostic,Unit] = for
    refs <- git.objects(p.history.ids,"commit")
    actual <- git.objects(c.commits.map(_.commit),"commit")
    endpoint <- git.cmd("rev-parse",p.endpoint + "^{tree}")
    _ <- DraftIO[F,Unit] {
      var parent = p.endpoint
      var tree = endpoint.output
      if c.commits.size != refs.size.max(1) || c.tip.tree != expected || c.parent != (p.endpoint :: c.commits.map(_.commit)).init.last then
        reject("DIRECTED_SERIES_INVALID","the complete delivery chain is required")
      c.commits.zipWithIndex.foreach { (r,i) =>
        if r.tree == tree || !actual(i).sameElements(commit(p,parent,r.tree,refs.lift(i).map(source))) then
          reject("DIRECTED_SERIES_INVALID","candidate tree, author, message or sole parent changed")
        parent = r.commit
        tree = r.tree
      }
    }
    _ <- git.objects(c.commits.map(_.tree),"tree",headers = true)
    _ <- recipe(git,p,c.tip,create = false).flatMap { (r,k) =>
      F.ifThenFail(c.recipe != r || c.knowledge != k)(Diagnostic("DIRECTED_RECIPE_CHANGED","candidate invocation or knowledge changed"))
    }
  yield ()

  private def recipe[F[+_,+_]: IO2: BlockingIO2](git: DraftGit[F],p: DraftPlan,tip: Revision,create: Boolean) = for
    inputs <- git.inputs(tip.commit)
    pair <- DraftIO[F,(Recipe,Map[String,String])] {
      val guarded = ImplementAuthority.protectedPaths.toSet
      if inputs.filter(i => guarded(i.path)) != p.inputs.filter(i => guarded(i.path)) then
        reject("DIRECTED_AUTHORITY_CHANGED","the shaped candidate changes protected governing material")
      val item = inputs.find(_.path == "script/n.py").getOrElse(throw InvalidEvidence("missing recipe"))
      val path = Path.of(p.checkout,".git","forksync-directed",p.id,"recipe-" + tip.commit + ".py")
      if create && !exists(path) then Invocation.write(path,java.util.Base64.getDecoder.decode(item.content))
      regular(path)
      if digest(Files.readAllBytes(path)) != item.sha256 then reject("DIRECTED_RECIPE_CHANGED","the protected recipe differs")
      val r = Recipe(item.blob,item.sha256,List(p.engineering.interpreter.path,path.toString),p.deliveryPolicy.environment,ImplementAuthority.validationSeconds)
      r -> inputs.filterNot(_.path == item.path).map(i => i.path -> i.sha256).toMap
    }
  yield pair

private final class Series[F[+_,+_]: IO2: BlockingIO2](git: DraftGit[F], writes: PreparationRun[F],s: Preparation,shape: Shape):
  import Series.*
  private val p = s.plan
  private val refs = p.history.ids
  private type Result[A] = F[Diagnostic,A]
  private def io[A](body: => A): Result[A] = DraftIO[F,A](body)
  private def issue(reason: String) = Diagnostic("DIRECTED_SERIES_ASSIGNMENT",reason)
  private def write(args: List[String],bytes: Array[Byte] = Array.emptyByteArray,index: Option[Path] = None) =
    writes.writeBytes(s,args,bytes,index).flatMap { result =>
      if result.code != 0 then F.fail(Diagnostic("DIRECTED_SHAPE_UNKNOWN","could not construct the approved Git objects"))
      else F.pure(String(result.stdout,UTF_8).trim)
    }
  private def put(kind: String,bytes: Array[Byte]) =
    write(List("hash-object","-t",kind,"-w","--stdin"),bytes).flatMap { oid =>
      if oid.matches(s"[0-9a-f]{${p.fork.length}}") then F.pure(oid) else F.fail(Diagnostic("GIT_OBJECT_UNKNOWN","invalid written object"))
    }
  private def delta(a: String,b: String) =
    git.cmd("diff-tree","-r","--raw","--no-abbrev","--no-renames","-z",a,b,"--").flatMap(r => io(parseDelta(r.bytes)))

  // Each relevant prefix has the same explicit merge base. A conflicting
  // intermediate is never fed into a subsequent projection.
  private def project(base: String,slot: Int) = for
    raw <- writes.write(s,List("merge-tree","--write-tree","--messages","-z","--merge-base=" + base,p.endpoint,refs(slot-1)))
    merged <- F.fromEither(MergeEvidence.parse(raw.stdout,raw.code,p.fork.length))
    changes <- delta(p.endpoint,merged.tree)
  yield slot -> (merged.paths.toSet,changes.map(c => c.path -> c.next).toMap)

  private def slot(value: Json) = JournalJson.positive(value).filter(_ <= refs.size)
  private val hunk = """(?m)^@@ -([0-9]+)(?:,([0-9]+))? \+([0-9]+)(?:,([0-9]+))? @@""".r
  private def divide(name: String,owners: List[Json],diff: Array[Byte],original: Array[Byte],result: Array[Byte])
      : Either[Diagnostic,List[(Int,Array[Byte])]] =
    def lines(bytes: Array[Byte]) = """[^\n]*\n|[^\n]+$""".r.findAllIn(String(bytes,ISO_8859_1)).toVector
    val left = lines(original)
    val right = lines(result)
    val hunks = hunk.findAllMatchIn(String(diff,ISO_8859_1)).toList
    if owners.length != hunks.length || hunks.isEmpty then return Left(issue(s"$name needs ${hunks.size} hunk owners or one whole-file owner"))
    val out = List.newBuilder[(Int,String)]
    var offset = 0
    val work = hunks.zip(owners).iterator
    while work.hasNext do
      val (m,o) = work.next()
      val n = Option(m.group(2)).fold(1)(_.toInt)
      val count = Option(m.group(4)).fold(1)(_.toInt)
      val a = m.group(1).nn.toInt - (if n == 0 then 0 else 1)
      val b = m.group(3).nn.toInt - (if count == 0 then 0 else 1)
      val assignments = o.asArray.fold(List.fill(n+count)(o))(_.toList).flatMap(slot)
      if assignments.size != n+count || o.asArray.exists(_.size != n+count) then return Left(issue(s"expected ${n+count} line owners for $name"))
      out ++= left.slice(offset,a).map(0 -> _)
      out ++= assignments.take(n).map(-_).zip(left.slice(a,a+n))
      out ++= assignments.drop(n).zip(right.slice(b,b+count))
      offset = a+n
    out ++= left.drop(offset).map(0 -> _)
    val records = out.result()
    val used = records.map(_._1.abs).filter(_ > 0).distinct.sorted
    val steps = used.map(i => i -> records.collect { case (k,line) if k >= 0 && k <= i || k < -i => line }.mkString.getBytes(ISO_8859_1))
    if steps.isEmpty || !steps.last._2.sameElements(result) then return Left(issue("hunks do not reproduce the checkpoint"))
    Right(steps)

  private def split(c: Change,owners: List[Json]): Result[Map[Int,Entry]] = for
    ids <- F.traverse(List(c.old,c.next)) { e =>
      if e.mode == "000000" then put("blob",Array.emptyByteArray)
      else if Set("100644","100755")(e.mode) then F.pure(e.oid)
      else F.fail(issue("split requires regular text"))
    }
    diff <- git.cmd((List("diff") ++ splitFormat ++ List(ids.head,ids.last))*)
    blobs <- git.objects(ids,"blob")
    data <- F.fromEither(divide(MergeEvidence.display(c.path).value,owners,diff.bytes,blobs.head,blobs.last))
    entries <- F.traverse(data.init) { (i,bytes) =>
      put("blob",bytes).map(id => i -> Entry(if c.next.mode == "000000" then c.old.mode else c.next.mode,id))
    }
  yield entries.toMap.updated(data.last._1,c.next)

  private def assignments(sources: List[Reference]): Result[List[Map[String,Entry]]] = for
    changes <- delta(p.endpoint,shape.anchor.tree)
    deltas <- F.traverse(sources.zipWithIndex) { (r,i) => delta(r.parent,refs(i)).map(_.map(c => c.path -> (i+1,c))) }
    history = deltas.flatten.groupMap(_._1)(_._2)
    paths = changes.map(c => c -> history.getOrElse(c.path,Nil))
    linear = sources.map(_.parent).drop(1) == refs.init
    deferrable = paths.filter { (c,h) => h.nonEmpty && h.head._2.old != c.old &&
      (h.size > 1 || shape.owners.contains(MergeEvidence.display(c.path).value)) }
    projected <- F.traverse(if linear then deferrable.flatMap(_._2.map(_._1)).distinct else Nil)(slot => project(sources.head.parent,slot))
    projections = projected.toMap
    resolved <- F.traverse(paths) { (c,h) =>
      val name = MergeEvidence.display(c.path).value
      val choice = shape.owners.get(name)
      val connected = h.nonEmpty && h.head._2.old == c.old && h.zip(h.drop(1)).forall((a,b) => a._2.next == b._2.old)
      val exact = if connected then h.map((i,v) => i -> v.next).toMap
        else if h.nonEmpty && h.forall((i,_) => projections.get(i).exists(x => !x._1(c.path))) then
          h.map((i,_) => i -> projections(i)._2.getOrElse(c.path,c.old)).toMap
        else Map.empty[Int,Entry]
      val immutable = h.nonEmpty && exact.get(h.last._1).contains(c.next)
      val result: Result[Map[Int,Entry]] =
        if immutable then F.pure(exact)
        else if h.size == 1 && (h.head._2.next == c.next || choice.isEmpty) then F.pure(Map(h.head._1 -> c.next))
        else if refs.size == 1 && choice.isEmpty then F.pure(Map(1 -> c.next))
        else choice match
          case Some(Str("reference")) if connected && h.size > 1 => F.pure(exact.updated(h.last._1,c.next))
          case Some(Arr(items)) => split(c,items.toList)
          case Some(v) => F.pure(slot(v).map(_ -> c.next).toMap)
          case _ => F.pure(Map.empty)
      result.map(m => (c.path,h.map(_._1),m))
    }
    slots <- {
      val missing = resolved.collect { case (name,hints,m) if m.isEmpty => MergeEvidence.display(name).value + hints.mkString(" [",",","]") }
      val extra = shape.owners.keys.toSet -- changes.map(c => MergeEvidence.display(c.path).value)
      if missing.nonEmpty || extra.nonEmpty then F.fail(issue(s"Assign paths (historical slots) ${missing.mkString(", ")}. Remove absent paths ${extra.toList.sorted.mkString(", ")}"))
      else F.pure((1 to refs.size).map(i => resolved.flatMap((name,_,m) => m.get(i).map(name -> _)).toMap).toList)
    }
  yield slots

  def build(): Result[Candidate] = for
    raws <- git.objects(refs,"commit")
    sources <- io(raws.map(source))
    trees <- if refs.isEmpty then F.pure(List(shape.anchor.tree)) else for
      updates <- assignments(sources)
      dir <- io(Files.createTempDirectory(Path.of(p.checkout,".git","forksync-directed",p.id),"index-"))
      path = dir.resolve("index")
      index = Some(path)
      _ <- write(List("read-tree",p.endpoint),index = index)
      result <- F.traverse(updates) { changes =>
        val data = changes.toList.sortBy(_._1).map { (path,e) =>
          val mode = if e.mode == "000000" then "0" else e.mode
          s"$mode ${e.oid}\t$path\u0000"
        }.mkString
        write(List("update-index","-z","--index-info"),data.getBytes(ISO_8859_1),index).flatMap(_ => write(List("write-tree"),index = index))
      }
      _ <- io {
        Files.delete(path)
        Files.delete(dir)
      }
    yield result
    endpoint <- git.cmd("rev-parse",p.endpoint + "^{tree}")
    empty = trees.zip(endpoint.output :: trees.init).indexWhere((tree,previous) => tree == previous)
    _ <- F.ifThenFail(empty >= 0)(issue(s"Empty responsibility for slot ${empty+1}. Assign a nonempty change to every reference."))
    _ <- F.ifThenFail(trees.last != shape.anchor.tree)(Diagnostic("DIRECTED_SERIES_TREE","reconstruction differs from the finished tree"))
    chain <- F.foldLeft(trees.zipWithIndex)(List.empty[Revision]) { case (chain,(tree,i)) =>
      val parent = chain.headOption.fold(p.endpoint)(_.commit)
      put("commit",commit(p,parent,tree,sources.lift(i))).map(id => Revision(tree,id) :: chain)
    }
    pair <- recipe(git,p,chain.head,create = true)
    candidate = Candidate(chain.reverse,chain.drop(1).headOption.fold(p.endpoint)(_.commit),pair._1,pair._2)
    _ <- verify(git,p,candidate,shape.anchor.tree)
  yield candidate
