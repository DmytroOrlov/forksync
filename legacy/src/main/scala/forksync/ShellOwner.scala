package forksync

import java.net.{StandardProtocolFamily,UnixDomainSocketAddress}
import java.nio.ByteBuffer
import java.nio.channels.{SelectionKey,Selector,SocketChannel}
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files,Path}
import scala.concurrent.duration.*
import scala.util.Using
import zio.json.ast.Json.*
import DraftIO.*
import JournalJson.*

/** A shell request can leave a detached native PTY helper. Only the exact
  * child of this generation, holding the private profile lock and registered
  * socket, can be queried or asked to close. Both inventories must agree.
  */
private object ShellOwner:
  private def check(ok: Boolean): Unit = if !ok then
    reject("DIRECTED_RUNTIME_UNRECONCILED","cannot prove private shell ownership and release. Preserve the native logs")

  private def ask(address: Path, token: String, request: Obj): Obj =
    val deadline = 5.seconds.fromNow
    val bytes = render(Obj("token" -> Str(token),"request" -> request),compact = true).getBytes(UTF_8)
    Using.Manager { use =>
      val socket = use(SocketChannel.open(StandardProtocolFamily.UNIX))
      val selector = use(Selector.open())
      socket.configureBlocking(false)
      def waitFor(action: Int): Unit =
        socket.register(selector,action)
        check(!deadline.isOverdue() && selector.select(deadline.timeLeft.toMillis.max(1)) > 0)
        selector.selectedKeys().clear()
      def read(size: Int): ByteBuffer =
        val data = ByteBuffer.allocate(size)
        while data.hasRemaining do
          check(!deadline.isOverdue())
          val n = socket.read(data)
          check(n >= 0)
          if n == 0 then waitFor(SelectionKey.OP_READ)
        data.flip()
      if !socket.connect(UnixDomainSocketAddress.of(address)) then
        while !socket.finishConnect() do waitFor(SelectionKey.OP_CONNECT)
      val frame = ByteBuffer.allocate(4+bytes.length).putInt(bytes.length).put(bytes).flip()
      while frame.hasRemaining do
        check(!deadline.isOverdue())
        if socket.write(frame) == 0 then waitFor(SelectionKey.OP_WRITE)
      val size = read(4).getInt()
      check(size > 0 && size <= 8388608)
      parse(UTF_8.newDecoder().decode(read(size)).toString)
    }.get

  def closeIdle(a: ImplementAuthority,g: Generation,child: Int,identity: ProcessIdentity,descriptors: List[String]): Option[Path] =
    val cache = Path.of(a.profile("XDG_CACHE_HOME").path,"opencode/bin/opencode-pty")
    val executable = Path.of(identity.executable)
    def unix(path: Path,key: String) = Files.getAttribute(path,"unix:" + key).asInstanceOf[Int]
    def owner(path: Path): Unit = check(unix(path,"uid") == g.uid)
    check(child == identity.group && identity.uid == g.uid && executable.startsWith(cache) &&
      cache.relativize(executable).toString.matches("[a-zA-Z0-9._+-]+-[a-f0-9]{16}/opencode-pty"))
    regular(executable)
    owner(executable)
    check(ImplementAuthority.hash(executable).startsWith(executable.getParent.getFileName.toString.takeRight(16)))
    val state = Path.of(a.profile("XDG_STATE_HOME").path,"opencode/pty")
    check(descriptors.filter(_.startsWith("p")) == List("p" + child))
    val paths = descriptors.collect { case line if line.startsWith("n/") => Path.of(line.drop(1)) }.toSet
    val locks = paths.filter(p => p.startsWith(state) && state.relativize(p).getNameCount == 2 && p.endsWith("service.lock"))
    check(locks.size == 1)
    val lock = locks.head
    regular(lock)
    owner(lock)
    val dir = lock.getParent
    directory(dir)
    val file = dir.resolve("service.json")
    regular(file)
    for path <- List(dir,file) do
      owner(path)
      check((unix(path,"mode") & 63) == 0)
    val bytes = Files.readAllBytes(file)
    val registration = parse(UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes)).toString)
    val token = registration.text("token")
    check(registration.positiveInt("pid") == child && registration.positiveInt("protocol") == 9 &&
      token.nonEmpty && registration.text("instance_id").nonEmpty)
    val address = Path.of(registration.text("socket"))
    check(address.isAbsolute && address == address.normalize() && paths(address) &&
      address.getParent.toRealPath() == Path.of("/private/tmp/opencode-pty-" + g.uid) &&
      !Files.isSymbolicLink(address) && (unix(address,"mode") & 61440) == 49152)
    owner(address)
    def stable(): Unit =
      check(NativeProcess.observe(g.pid).contains(ProcessIdentity(g.start,g.uid,g.pid,a.executable.path)) &&
        NativeProcess.observe(child).contains(identity) && NativeProcess.family(g.pid) == Set(child) &&
        Files.readAllBytes(file).sameElements(bytes))
    stable()
    val ping = ask(address,token,Obj("op" -> Str("ping")))
    check(ping.field("type") == Str("pong") && List("pid","protocol","instance_id").forall(k => ping.field(k) == registration.field(k)))
    val idle = List("pipe","pty").forall { mode =>
      val reply = ask(address,token,Obj("op" -> Str("list"),"mode" -> Str(mode)))
      check(reply.field("type") == Str("processes"))
      reply.records("processes").forall { proc =>
        val status = proc.obj("lifecycle").text("status")
        check(proc.field("mode") == Str(mode) && proc.number("id").scale == 0 &&
          (status == "running" || status == "exited" && proc.number("exited_at").scale == 0))
        status == "exited"
      }
    }
    stable()
    Option.when(idle && NativeProcess.family(child).isEmpty) {
      check(ask(address,token,Obj("op" -> Str("shutdown"))).field("type") == Str("ok"))
      file
    }
