package forksync

import java.io.{InputStream,OutputStream}
import java.nio.charset.StandardCharsets.UTF_8
import java.security.{DigestInputStream,MessageDigest}
import java.util.HexFormat
import java.util.zip.{CheckedInputStream,CRC32,ZipFile}
import scala.util.Using
import JournalJson.*

/** Consume to EOF even after a match. The CRC, uncompressed size and
  * producer digest cover the original bytes, including malformed UTF-8.
  */
private object ValidationLog:
  private final class Counter(in: InputStream) extends InputStream:
    var count = 0L
    override def read(b: Array[Byte],off: Int,len: Int): Int =
      val n = in.read(b,off,len)
      count += n.max(0)
      n
    override def read(): Int =
      val n = in.read()
      if n >= 0 then count += 1
      n

  def read[A](zip: ZipFile,name: String,expected: Option[String] = None)(consume: InputStream => A): A =
    val entry = Option(zip.getEntry(name)).getOrElse(throw InvalidEvidence("ZIP member"))
    val crc = new CRC32()
    val hash = MessageDigest.getInstance("SHA-256")
    Using.resource(new DigestInputStream(new CheckedInputStream(zip.getInputStream(entry),crc),hash)) { in =>
      val counted = new Counter(in)
      val result = consume(counted)
      counted.transferTo(OutputStream.nullOutputStream())
      if crc.getValue != entry.getCrc || counted.count != entry.getSize ||
          expected.exists(_ != HexFormat.of().formatHex(hash.digest())) then
        DraftIO.reject("DIRECTED_VALIDATION_UNRECONCILED","corrupt native member or incorrect log digest. Preserve the observed exit")
      result
    }

  // Procedure signals are literal ASCII. A match may span two reads,
  // never two streams. Keep consuming after a match for the digest.
  def signals(in: InputStream,required: Set[String]): Set[String] =
    val overlap = (required.map(_.length).maxOption.getOrElse(1) - 1).max(0)
    val chunk = new Array[Byte](16384)
    var suffix = ""
    var missing = required
    var n = in.read(chunk)
    while n > 0 do
      if missing.nonEmpty then
        val window = suffix + String(chunk,0,n,java.nio.charset.StandardCharsets.ISO_8859_1)
        missing = missing.filterNot(signal => window.contains(signal))
        suffix = window.takeRight(overlap)
      n = in.read(chunk)
    required -- missing

  val displayBytes = 4096
  // Only for explicitly public failure diagnostics. Decode after clipping.
  // Never use this lossy display to match a control.
  def tail(in: InputStream,size: Long): String =
    in.skipNBytes((size - displayBytes).max(0L))
    String(in.readNBytes(displayBytes),UTF_8)

  // Never interpret a clipped display as proof. Compare complete lines
  // byte-for-byte, with memory bounded by the longest requested line.
  def matching(in: InputStream,required: Set[String]): Set[String] =
    val expected = required.toList.map(line => line -> line.getBytes(UTF_8))
    val line = new Array[Byte](expected.map(_._2.length).maxOption.getOrElse(0) + 1)
    val chunk = new Array[Byte](65536)
    val found = Set.newBuilder[String]
    var size = 0
    def end(): Unit =
      if size > 0 && size < line.length then
        expected.foreach { (s,bytes) =>
          if java.util.Arrays.equals(line,0,size,bytes,0,bytes.length) then found += s
        }
      size = 0
    var n = in.read(chunk)
    while n > 0 do
      var i = 0
      while i < n do
        if chunk(i) == 10 || chunk(i) == 13 then end()
        else if size < line.length then
          line(size) = chunk(i)
          size += 1
        i += 1
      n = in.read(chunk)
    end()
    found.result()
