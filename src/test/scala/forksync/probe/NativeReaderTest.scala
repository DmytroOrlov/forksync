package forksync.probe

import com.sun.net.httpserver.HttpServer
import java.net.InetSocketAddress
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.Files
import java.util.concurrent.ConcurrentLinkedQueue
import org.scalatest.wordspec.AnyWordSpec
import scala.jdk.CollectionConverters.*
import scala.util.Using
import zio.json.ast.Json.*
import JournalJson.*

final class NativeReaderTest extends AnyWordSpec:
  "The retained runtime reader" should {
    "check launch and process identity before authenticated GETs and keep inventory independent of attribution" in {
      assume(System.getProperty("os.name") == "Mac OS X")
      StatusFixture.repository { fork =>
        StatusFixture.repository { profile =>
          val database = Files.createFile(profile.root.resolve("opencode.db"))
          Using.resource(Files.newInputStream(database)) { _ =>
            val server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0)
            val calls = new ConcurrentLinkedQueue[String]()
            val pid = ProcessHandle.current().pid().toInt
            server.createContext("/", exchange => {
              val uri = exchange.getRequestURI
              calls.add(exchange.getRequestMethod + " " + uri)
              val response = uri.getPath match
                case "/api/info" => Obj("version" -> Str("fixture"), "pid" -> Num(pid), "tlsCaMode" -> Str("bundled"))
                case "/api/experimental/job" => Obj("data" -> Arr(Obj.empty))
                case "/api/shell" => Obj("location" -> Obj("directory" -> Str(fork.root.toString)), "data" -> Arr())
                case "/api/session/session/message" => Obj("data" -> Arr(), "cursor" -> Obj.empty)
                case _ => Obj.empty
              val bytes = response.toString.getBytes(UTF_8)
              val authenticated = Option(exchange.getRequestHeaders.getFirst("Authorization")).contains("Basic b3BlbmNvZGU6ZHVtbXk=")
              exchange.sendResponseHeaders(if authenticated then 200 else 401, bytes.length.toLong)
              Using.resource(exchange.getResponseBody)(_.write(bytes))
            })
            server.start()
            try
              val observations = new Observations
              val process = observations.process(StatusFixture.processId(pid)).get
              val root = profile.root
              val dir = Files.createDirectory(root.resolve("launch"))
              val credential = Files.writeString(root.resolve("password"), "dummy")
              val paths = Obj("database" -> Str(database.toString), "home" -> Str(root.toString),
                "xdg_data_home" -> Str(root.toString), "xdg_cache_home" -> Str(root.toString), "xdg_state_home" -> Str(root.toString))
              val limits = Obj("request_seconds" -> Num(2), "max_response_bytes" -> Num(4096),
                "max_message_entries" -> Num(200), "max_message_pages" -> Num(1))
              val runtime = Obj("profile" -> paths, "executable" -> Obj("version" -> Str("fixture")),
                "limits" -> limits, "shell_action" -> Str("sh"))
              val authority = parse(StatusFixture.authority).merge(Obj("config" -> Obj("checkout" -> Str(fork.root.toString), "runtime" -> runtime)))
              val launch = Obj("authority" -> authority, "authority_sha256" -> Str(identityHash(authority)),
                "instance_root" -> Str(root.toString))
              Files.writeString(dir.resolve("launch.json"), render(launch, compact = true))
              val record = Obj("launch_directory" -> Str(dir.toString), "root" -> Str(root.toString), "version" -> Str("fixture"),
                "database" -> Str(database.toString), "launch_sha256" -> Str(identityHash(launch)),
                "credential" -> Obj("path" -> Str(credential.toString), "sha256" -> Str(digest(Files.readAllBytes(credential)))),
                "pid" -> Num(pid), "process_start" -> Str(process.start), "owner_uid" -> Num(process.uid),
                "executable_realpath" -> Str(process.executable), "port" -> Num(server.getAddress.getPort))
              Files.writeString(dir.resolve("ready.json"), render(record, compact = true))
              val intent = Obj("prompt" -> Obj("session_id" -> Str("session")))
              val details = Obj("turns" -> Arr(), "checkpoints" -> Arr(), "runtime" -> record)
              val batch = Batch("batch", BatchState.Active, "implement", authority, details, None, None)

              val activity = PromptActivity.observe(batch, intent, observations).fields
              assert(activity.text("unavailable_reason") == "AUTH_CURRENT_TURN_MISSING")
              assert(activity.obj("session_inventory").field("running_jobs") == Num(1))
              assert(activity.obj("session_inventory").text("shell_observation") == "no matching shell listed")
              assert(calls.size == 4 && calls.asScala.forall(_.startsWith("GET ")))
              assert(calls.asScala.last == "GET /api/session/session/message?limit=200&order=desc")
              assert(!activity.toString.contains("dummy"))

              Files.writeString(credential, "changed")
              val rejected = PromptActivity.observe(batch, intent, observations).fields
              assert(rejected.text("unavailable_reason") == "DIRECTED_EVIDENCE_CHANGED")
              assert(calls.size == 4)
            finally server.stop(0)
          }
        }
      }
    }
  }
