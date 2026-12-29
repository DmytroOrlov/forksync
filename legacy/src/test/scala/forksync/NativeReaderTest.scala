package forksync

import com.sun.net.httpserver.HttpServer
import java.net.InetSocketAddress
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.Files
import izumi.functional.bio.{Primitives2, Temporal2}
import org.scalatest.wordspec.AnyWordSpec
import scala.concurrent.duration.*
import zio.IO
import scala.util.Using
import zio.json.ast.Json.*
import JournalJson.*

final class NativeReaderTest extends AnyWordSpec:
  "Native HTTP operations" should {
    "check method, body, status and byte limit before decoding text" in {
      def response(s: String) = ProcessOutput(0,s.getBytes(UTF_8),Array.emptyByteArray)
      assert(NativeRequest.Read.method == "GET" && NativeRequest.Read.bodyConfig.isEmpty)
      assert(NativeRequest.Submit(Obj.empty).bodyConfig.contains("data-binary"))
      assert(NativeRequest.Interrupt.method == "POST" && NativeRequest.Interrupt.bodyConfig.isEmpty)
      assert(NativeRequest.Interrupt.decode(response("{}\n200")) == Obj.empty)
      assert(NativeRequest.CancelJob.method == "POST" && NativeRequest.CancelJob.bodyConfig.isEmpty)
      assert(NativeRequest.CancelJob.decode(response("\n204")) == Obj.empty)
      intercept[DraftIO.Rejected](NativeRequest.CancelJob.decode(response("{}\n204")))
      intercept[DraftIO.Rejected](NativeRequest.CancelJob.decode(response("{}\n200")))
      val cut = Array.fill[Byte](ImplementAuthority.responseBytes+5)(0xc3.toByte)
      val invalid = intercept[DraftIO.Rejected](NativeRequest.Read.decode(ProcessOutput(0,cut,Array.emptyByteArray)))
      assert(invalid.problem.code == "RUNTIME_RESPONSE_TOO_LARGE")
    }
  }

  "The retained runtime reader" should {
    "enforce one deadline even when the response keeps streaming" in {
      val server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0)
      server.createContext("/ok", exchange => {
        exchange.sendResponseHeaders(200, 2)
        Using.resource(exchange.getResponseBody)(_.write("{}".getBytes(UTF_8)))
      })
      server.createContext("/bad", exchange => {
        exchange.sendResponseHeaders(200, 1)
        Using.resource(exchange.getResponseBody)(_.write('{'))
      })
      server.createContext("/stream", exchange => {
        exchange.sendResponseHeaders(200, 0)
        Using.resource(exchange.getResponseBody) { out =>
          for _ <- 1 to 100 do
            out.write(' ')
            out.flush()
            StatusFixture.run(Temporal2[IO].sleep(40.millis))
        }
      })
      server.start()
      try
        def request(path: String) = NativeReader.request[IO](server.getAddress.getPort, path, "dummy", 400.millis, 1024)
        assert(StatusFixture.run(request("/ok")) == Obj.empty)
        assert(StatusFixture.run(request("/bad").either) == Left(ObservationFailure("RUNTIME_RESPONSE_MALFORMED")))
        val start = System.nanoTime()
        assert(StatusFixture.run(request("/stream").either) == Left(ObservationFailure("RUNTIME_HTTP_DEADLINE")))
        assert((System.nanoTime() - start).nanos < 2.seconds)
      finally server.stop(0)
    }

    "check launch and process identity before authenticated GETs and keep inventory independent of attribution" in {
      assume(System.getProperty("os.name") == "Mac OS X")
      StatusFixture.repository { fork =>
        StatusFixture.repository { profile =>
          val database = Files.createFile(profile.root.resolve("opencode.db"))
          Using.resource(Files.newInputStream(database)) { _ =>
            val server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0)
            val pid = ProcessHandle.current().pid().toInt
            val location = java.net.URLEncoder.encode(fork.root.toString, UTF_8)
            val script = List(
              "/api/info" -> Obj("version" -> Str("fixture"), "pid" -> Num(pid), "tlsCaMode" -> Str("bundled")),
              "/api/experimental/job?sessionID=session&descendants=true&status=running" -> Obj("data" -> Arr(Obj.empty)),
              ("/api/shell?location%5Bdirectory%5D=" + location) ->
                Obj("location" -> Obj("directory" -> Str(fork.root.toString)), "data" -> Arr()),
              "/api/session/session/message?limit=200&order=desc" -> Obj("data" -> Arr(), "cursor" -> Obj.empty))
            val steps = StatusFixture.run(Primitives2[IO].mkRef[Either[String,List[(String,Obj)]]](Right(script)))
            def verifyScript() = assert(StatusFixture.run(steps.get) == Right(Nil))
            server.createContext("/", exchange => {
              val uri = exchange.getRequestURI.toASCIIString
              val method = exchange.getRequestMethod
              val auth = Option(exchange.getRequestHeaders.getFirst("Authorization")).contains("Basic b3BlbmNvZGU6ZHVtbXk=")
              val empty = Using.resource(exchange.getRequestBody)(_.read() < 0)
              val response = StatusFixture.run(steps.modify { remaining =>
                remaining match
                  case Right((expected,value) :: rest) if method == "GET" && uri == expected && auth && empty =>
                    (Some(value),Right(rest))
                  case _ =>
                    val problem = remaining.fold(identity,rest =>
                      s"unexpected $method $uri auth=$auth empty=$empty, expected ${rest.headOption.map(_._1)}")
                    (None,Left(problem))
              })
              val bytes = response.fold("unplanned request")(_.toString).getBytes(UTF_8)
              exchange.sendResponseHeaders(if response.isDefined then 200 else 400, bytes.length.toLong)
              Using.resource(exchange.getResponseBody)(_.write(bytes))
            })
            server.start()
            try
              val observations = new Observations[IO]
              val process = observations.process(StatusFixture.processId(pid)).getOrElse(fail(s"missing test process $pid"))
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

              val activity = StatusFixture.run(PromptActivity.observe(batch, intent, observations)).fields
              assert(activity.text("unavailable_reason") == "AUTH_CURRENT_TURN_MISSING")
              assert(activity.obj("session_inventory").field("running_jobs") == Num(1))
              assert(activity.obj("session_inventory").text("shell_observation") == "no matching shell listed")
              verifyScript()
              assert(!activity.toString.contains("dummy"))

              val defect = IllegalArgumentException("private")
              val broken = new Observations[IO]:
                override def process(pid: ProcessId): Option[ProcessIdentity] = throw defect
              val failed = StatusFixture.run(PromptActivity.observe(batch, intent, broken).exit)
              assert(failed.causeOption.exists(_.dieOption.contains(defect)))

              Files.writeString(credential, "changed")
              val rejected = StatusFixture.run(PromptActivity.observe(batch, intent, observations)).fields
              assert(rejected.text("unavailable_reason") == "DIRECTED_EVIDENCE_CHANGED")
              verifyScript()
            finally server.stop(0)
          }
        }
      }
    }
  }
