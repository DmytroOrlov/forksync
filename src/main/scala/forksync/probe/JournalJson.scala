package forksync.probe

import java.nio.charset.StandardCharsets.UTF_8
import java.security.MessageDigest
import java.util.HexFormat
import zio.json.*
import zio.json.ast.Json
import Json.*

/** Retained evidence is versioned by its writer. Keep unknown fields in receipts
  * and reports, but never project the whole authority, intent or runtime record.
  */
object JournalJson:
  final class InvalidEvidence(field: String) extends IllegalArgumentException(field)

  // The default decoder accepts a valid prefix. A second document is invalid evidence.
  private val document = new JsonDecoder[Obj]:
    def unsafeDecode(trace: List[JsonError], in: zio.json.internal.RetractReader): Obj =
      val value = JsonDecoder[Obj].unsafeDecode(trace, in)
      var next = in.read()
      while next >= 0 && " \r\n\t".indexOf(next) >= 0 do next = in.read()
      if next >= 0 then throw InvalidEvidence("trailing JSON")
      value

  // BigDecimal loses the float marker in 12e0 and 1.2e1. Preserve it
  // before decoding, or a floating-point process ID could authorize recovery.
  // Skip entire JSON strings, including escaped quotes, when scanning numbers.
  private val exponent = """[0-9][eE][+-]?[0-9]++(?=[,}\]\s])""".r
  private val token = """"(?:[^"\\]++|\\.)*+"|-?[0-9]++(?:\.[0-9]++)?(?:[eE][+-]?[0-9]++)?""".r

  private def preserveFloatTypes(text: String): String =
    if exponent.findFirstIn(text).isEmpty then text
    else token.replaceSomeIn(text, m =>
      val raw = text.substring(m.start, m.end)
      val e = raw.indexWhere(c => c == 'e' || c == 'E')
      val point = raw.indexOf('.')
      val decimals = if point < 0 then 0 else e - point - 1
      Option.when(raw.head != '"' && e > 0 && raw.drop(e + 1).toIntOption.contains(decimals)) {
        raw.take(e) + (if point < 0 then ".0" else "0") + raw.drop(e)
      }
    )

  // BigDecimal erases the sign of zero. Keep a distinct node for the
  // Python float -0.0 so sorting object keys cannot move its sign.
  private val negativeZero = Num(new java.math.BigDecimal("0.0"))

  private def restoreZeroSigns(text: String, value: Obj): Obj =
    val numbers = token.findAllIn(text).filterNot(_.startsWith("\""))
    def restore(json: Json): Json = json match
      case obj: Obj => obj.mapValues(restore)
      case Arr(items) => Arr(items.map(restore))
      case Num(n) =>
        val raw = numbers.next()
        if n.signum == 0 && n.scale != 0 && raw.startsWith("-") then negativeZero else json
      case _ => json
    value.mapValues(restore)

  def parse(text: String): Obj =
    val value = document.decodeJson(preserveFloatTypes(text)).fold(msg => throw InvalidEvidence(msg), identity)
    def check(json: Json): Unit = json match
      case obj: Obj =>
        if obj.keys.distinct.size != obj.fields.size then throw InvalidEvidence("duplicate JSON key")
        obj.values.foreach(check)
      case Arr(items) => items.foreach(check)
      case _ => ()
    check(value)
    if text.contains("-0.") then restoreZeroSigns(text, value) else value

  extension (o: Obj)
    def field(key: String): Json = o.get(key).getOrElse(Null)
    def required(key: String): Json =
      o.get(key).filterNot(_ == Null).getOrElse(throw InvalidEvidence(key))
    def text(key: String): String = required(key).asString.getOrElse(throw InvalidEvidence(key))
    def obj(key: String): Obj = required(key).asObject.getOrElse(throw InvalidEvidence(key))
    def number(key: String): java.math.BigDecimal =
      required(key).asNumber.map(_.value).getOrElse(throw InvalidEvidence(key))
    def records(key: String): List[Obj] =
      required(key).asArray.getOrElse(throw InvalidEvidence(key)).toList.map(
        _.asObject.getOrElse(throw InvalidEvidence(key)))
    def select(keys: String*): Obj = Obj(keys.map(k => k -> o.field(k))*)
    def updated(fields: (String, Json)*): Obj = fields.foldLeft(o)((a, kv) => a.add(kv._1, kv._2))

  def digest(bytes: Array[Byte]): String =
    HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes))

  def identityHash(value: Obj): String = digest(render(value, compact = true).getBytes(UTF_8))

  // String.compareTo orders UTF-16 units, putting supplementary characters
  // before U+E000. Python compares whole Unicode code points at every depth.
  private val keyOrder: Ordering[String] = (a, b) =>
    java.util.Arrays.compare(a.codePoints().toArray, b.codePoints().toArray)

  // Python journals hash sorted ASCII JSON. In particular, Unicode above U+FFFF
  // uses two escapes, and a floating-point limit of 30.0 differs from integer 30.
  def render(value: Json, compact: Boolean = false, sorted: Boolean = true): String =
    val comma = if compact then "," else ", "
    val colon = if compact then ":" else ": "
    def quoted(s: String): String =
      val encoded = s.toJson
      if encoded.forall(_ < 127) then encoded
      else encoded.iterator.map(c => if c < 127 then c.toString else f"\\u${c.toInt}%04x").mkString
    def write(json: Json): String = json match
      case Str(s) => quoted(s)
      case obj: Obj =>
        val fields = if sorted then obj.fields.sortBy(_._1)(using keyOrder) else obj.fields
        fields.iterator.map((key, v) => quoted(key) + colon + write(v)).mkString("{", comma, "}")
      case Arr(items) => items.iterator.map(write).mkString("[", comma, "]")
      case number: Num if number eq negativeZero => "-0.0"
      case Num(n) if n.scale != 0 =>
        val exponent = n.precision - n.scale - 1
        if exponent < -4 || exponent >= 16 then
          val fraction = n.scaleByPowerOfTen(-exponent).stripTrailingZeros.toPlainString
          fraction + "e" + (if exponent < 0 then "-" else "+") + f"${math.abs(exponent)}%02d"
        else n.toPlainString
      case other => other.toJson
    write(value)
