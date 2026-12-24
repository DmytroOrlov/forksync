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
  // The default decoder accepts a valid prefix. A second document is invalid evidence.
  private val document = new JsonDecoder[Obj]:
    def unsafeDecode(trace: List[JsonError], in: zio.json.internal.RetractReader): Obj =
      val value = JsonDecoder[Obj].unsafeDecode(trace, in)
      var next = in.read()
      while next >= 0 && " \r\n\t".indexOf(next) >= 0 do next = in.read()
      require(next < 0, "trailing JSON")
      value

  def parse(text: String): Obj =
    val value = document.decodeJson(text).fold(msg => throw IllegalArgumentException(msg), identity)
    def check(json: Json): Unit = json match
      case obj: Obj =>
        require(obj.keys.distinct.size == obj.fields.size, "duplicate JSON key")
        obj.values.foreach(check)
      case Arr(items) => items.foreach(check)
      case _ => ()
    check(value)
    value

  extension (o: Obj)
    def field(key: String): Json = o.get(key).getOrElse(Null)
    def required(key: String): Json =
      o.get(key).filterNot(_ == Null).getOrElse(throw IllegalArgumentException(key))
    def text(key: String): String = required(key).asString.getOrElse(throw IllegalArgumentException(key))
    def obj(key: String): Obj = required(key).asObject.getOrElse(throw IllegalArgumentException(key))
    def number(key: String): java.math.BigDecimal =
      required(key).asNumber.map(_.value).getOrElse(throw IllegalArgumentException(key))
    def records(key: String): List[Obj] =
      required(key).asArray.getOrElse(throw IllegalArgumentException(key)).toList.map(
        _.asObject.getOrElse(throw IllegalArgumentException(key)))
    def select(keys: String*): Obj = Obj(keys.map(k => k -> o.field(k))*)
    def updated(fields: (String, Json)*): Obj = fields.foldLeft(o)((a, kv) => a.add(kv._1, kv._2))

  def digest(bytes: Array[Byte]): String =
    HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes))

  def identityHash(value: Obj): String = digest(render(value, compact = true).getBytes(UTF_8))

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
        val fields = if sorted then obj.fields.sortBy(_._1) else obj.fields
        fields.iterator.map((key, v) => quoted(key) + colon + write(v)).mkString("{", comma, "}")
      case Arr(items) => items.iterator.map(write).mkString("[", comma, "]")
      case Num(n) if n.scale != 0 =>
        val exponent = n.precision - n.scale - 1
        if exponent < -4 || exponent >= 16 then
          val fraction = n.scaleByPowerOfTen(-exponent).stripTrailingZeros.toPlainString
          fraction + "e" + (if exponent < 0 then "-" else "+") + f"${math.abs(exponent)}%02d"
        else n.toPlainString
      case other => other.toJson
    write(value)
