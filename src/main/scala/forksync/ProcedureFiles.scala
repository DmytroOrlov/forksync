package forksync

import java.nio.file.{Files,Path}
import java.nio.file.attribute.BasicFileAttributes
import java.security.MessageDigest
import java.util.HexFormat
import scala.util.Using
import scala.jdk.CollectionConverters.*
import DraftIO.*

private object ProcedureFiles:
  def check(ok: Boolean,reason: String): Unit =
    if !ok then reject("DIRECTED_PROCEDURE_UNVERIFIED",reason + ". Preserve the procedure workspace")

  def file(root: Path,name: String): FileDelta =
    val path = root.resolve(name)
    directory(path.getParent)
    if !exists(path) then FileDelta(name,"deleted","")
    else
      regular(path)
      FileDelta(name,if Files.isExecutable(path) then "100755" else "100644",ImplementAuthority.hash(path))

  // Include ignored files, installed packages, modes and private Git state.
  // Never follow a link while walking or accept one as generated output.
  def snapshot(root: Path): Map[String,FileDelta] =
    directory(root)
    val buffer = new Array[Byte](65536)
    val hash = MessageDigest.getInstance("SHA-256")
    Using.resource(Files.walk(root)) { entries =>
      entries.iterator().asScala.filterNot(_ == root).map { path =>
        val name = root.relativize(path).toString
        val attr = Files.readAttributes(path,classOf[BasicFileAttributes],java.nio.file.LinkOption.NOFOLLOW_LINKS)
        if name.toLowerCase(java.util.Locale.ROOT).contains("node_modules/.bin/") then
          check(!Set("rustfmt","bun","bash","node")(path.getFileName.toString.toLowerCase(java.util.Locale.ROOT)),"shadowed tool " + name)
        val entry = if attr.isSymbolicLink then
          val link = Files.readSymbolicLink(path)
          check(!link.isAbsolute && path.getParent.resolve(link).normalize().startsWith(root),"external link " + name)
          FileDelta(name,"120000",JournalJson.digest(link.toString.getBytes(java.nio.charset.StandardCharsets.UTF_8)))
        else if attr.isDirectory then FileDelta(name,"040000","")
        else
          check(attr.isRegularFile && Files.getAttribute(path,"unix:nlink") == 1,"unexpected file " + name)
          Using.resource(Files.newInputStream(path,java.nio.file.LinkOption.NOFOLLOW_LINKS)) { in =>
            var count = in.read(buffer)
            while count > 0 do
              hash.update(buffer,0,count)
              count = in.read(buffer)
          }
          FileDelta(name,if Files.isExecutable(path) then "100755" else "100644",HexFormat.of().formatHex(hash.digest()))
        name -> entry
      }.toMap
    }

  def delta(before: Map[String,FileDelta],after: Map[String,FileDelta]): List[FileDelta] =
    (before.keySet ++ after.keySet).iterator.filter(k => before.get(k) != after.get(k))
      .map(k => after.getOrElse(k,FileDelta(k,"deleted",""))).toList.sortBy(_.path)

  def authorize(procedure: Procedure,changes: List[FileDelta]): Unit =
    changes.foreach { f =>
      check(procedure.outputs.contains(f.path) && Set("100644","100755","deleted")(f.mode),
        "unexpected generated output " + f.path)
    }
