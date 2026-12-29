package forksync

import java.lang.foreign.{Arena, FunctionDescriptor, Linker, MemoryLayout}
import java.lang.foreign.ValueLayout.{ADDRESS, JAVA_INT, JAVA_LONG, JAVA_SHORT}
import java.nio.file.{Files, Path}
import java.io.IOException
import scala.jdk.CollectionConverters.*
import scala.util.Using

private object NativeProcess:
  private val linker = Linker.nativeLinker()
  private def call(name: String, args: MemoryLayout*)(options: Linker.Option*) =
    linker.downcallHandle(linker.defaultLookup().find(name).orElseThrow(), FunctionDescriptor.of(JAVA_INT, args*), options*)

  private lazy val renameExclusive = call("renamex_np", ADDRESS, ADDRESS, JAVA_INT)()
  def moveExclusive(from: Path, to: Path): Unit = Using.resource(Arena.ofConfined()) { arena =>
    val result: Int = renameExclusive.invokeExact(arena.allocateFrom(from.toString), arena.allocateFrom(to.toString), 4).asInstanceOf[Int]
    if result != 0 then throw IOException("exclusive rename failed")
  }

  private lazy val cloneFile = call("clonefile", ADDRESS, ADDRESS, JAVA_INT)()
  def cloneExclusive(from: Path, to: Path): Boolean = mac && Using.resource(Arena.ofConfined()) { arena =>
    val flags = 0x0008 | 0x0002 // CLONE_NOFOLLOW_ANY | CLONE_NOOWNERCOPY
    val result: Int = cloneFile.invokeExact(arena.allocateFrom(from.toString), arena.allocateFrom(to.toString), flags).asInstanceOf[Int]
    result == 0
  }

  private lazy val info = call("proc_pidinfo", JAVA_INT, JAVA_INT, JAVA_LONG, ADDRESS, JAVA_INT)()
  private lazy val path = call("proc_pidpath", JAVA_INT, ADDRESS, JAVA_INT)()
  private lazy val open = call("open", ADDRESS, JAVA_INT)()
  private lazy val close = call("close", JAVA_INT)()
  private val errno = Linker.Option.captureCallState("errno")
  private lazy val flock = call("flock", JAVA_INT, JAVA_INT)(errno)
  private lazy val killpg = call("killpg", JAVA_INT, JAVA_INT)(errno)
  private val mac = System.getProperty("os.name") == "Mac OS X"
  private val noFollow = if mac then 0x100 else 0x20000

  // Darwin proc_bsdinfo (sys/proc_info.h). ProcessHandle truncates the
  // microsecond start time used by the controller to disambiguate PID reuse.
  def observe(pid: Int): Option[ProcessIdentity] =
    if !mac || pid <= 0 then return None
    Using.resource(Arena.ofConfined()) { arena =>
      val data = arena.allocate(136, 8)
      val executable = arena.allocate(4096)
      val copied: Int = info.invokeExact(pid, 3, 0L, data, 136).asInstanceOf[Int]
      val length: Int = path.invokeExact(pid, executable, 4096).asInstanceOf[Int]
      Option.when(copied == 136 && data.get(JAVA_INT, 12) == pid && length > 0) {
        val start = f"${data.get(JAVA_LONG, 120)}%d.${data.get(JAVA_LONG, 128)}%06d"
        ProcessIdentity(start, data.get(JAVA_INT, 20), data.get(JAVA_INT, 100), Path.of(executable.getString(0)).toRealPath().toString)
      }
    }

  def groupAbsent(pid: Int): Boolean = pid > 0 && Using.resource(Arena.ofConfined()) { arena =>
    val state = arena.allocate(Linker.Option.captureStateLayout())
    // Signal zero probes existence. Only ESRCH proves group absence.
    val result: Int = killpg.invokeExact(state, pid, 0).asInstanceOf[Int]
    result == -1 && state.get(JAVA_INT, 0) == 3
  }

  // FileChannel.tryLock uses POSIX record locks, independent of the controller's flock.
  def lockHeld(file: Path): Option[Boolean] = Using.resource(Arena.ofConfined()) { arena =>
    val state = arena.allocate(Linker.Option.captureStateLayout())
    val fd: Int = open.invokeExact(arena.allocateFrom(file.toString), noFollow).asInstanceOf[Int]
    if fd < 0 then None
    else
      try
        val result: Int = flock.invokeExact(state, fd, 1 | 4).asInstanceOf[Int] // LOCK_SH | LOCK_NB
        if result == 0 then Some(false)
        else if state.get(JAVA_INT, 0) == (if mac then 35 else 11) then Some(true) // EWOULDBLOCK
        else None
      finally release(fd)
  }

  def release(fd: Int): Unit =
    val closed: Int = close.invokeExact(fd).asInstanceOf[Int]
    if closed != 0 then throw IOException("cannot close descriptor")

  private def descriptor(arena: Arena, file: Path, flags: Int): Int =
    val fd: Int = open.invokeExact(arena.allocateFrom(file.toString), flags | noFollow).asInstanceOf[Int]
    if fd < 0 then throw IOException("cannot open descriptor")
    fd

  def exclusive(file: Path): Option[Int] = Using.resource(Arena.ofConfined()) { arena =>
    val fd = descriptor(arena, file, 2)
    var keep = false
    try
      keep = owns(fd)
      Option.when(keep)(fd)
    finally if !keep then release(fd)
  }

  def owns(fd: Int): Boolean = Using.resource(Arena.ofConfined()) { arena =>
    val state = arena.allocate(Linker.Option.captureStateLayout())
    val result: Int = flock.invokeExact(state, fd, 2 | 4).asInstanceOf[Int] // LOCK_EX | LOCK_NB
    result == 0
  }

  private lazy val isatty = call("isatty", JAVA_INT)()
  def interactiveInput: Boolean =
    val result: Int = isatty.invokeExact(0).asInstanceOf[Int]
    result == 1

  private lazy val poll = call("poll", ADDRESS, if mac then JAVA_INT else JAVA_LONG, JAVA_INT)(errno)
  // Check one byte at a time, including EOF and a redirected partial line.
  def inputReady(): Boolean = Using.resource(Arena.ofConfined()) { arena =>
    val state = arena.allocate(Linker.Option.captureStateLayout())
    val input = arena.allocate(8, 4)
    input.set(JAVA_INT, 4, 1) // fd 0, POLLIN
    def ready(result: Int): Boolean =
      if result < 0 && state.get(JAVA_INT, 0) != 4 then throw IOException("cannot poll input")
      result > 0
    if mac then ready(poll.invokeExact(state, input, 1, 80).asInstanceOf[Int])
    else ready(poll.invokeExact(state, input, 1L, 80).asInstanceOf[Int])
  }

  private lazy val init = call("posix_spawn_file_actions_init", ADDRESS)()
  private lazy val destroy = call("posix_spawn_file_actions_destroy", ADDRESS)()
  private lazy val initAttrs = call("posix_spawnattr_init", ADDRESS)()
  private lazy val setFlags = call("posix_spawnattr_setflags", ADDRESS, JAVA_SHORT)()
  private lazy val destroyAttrs = call("posix_spawnattr_destroy", ADDRESS)()
  private lazy val dup = call("posix_spawn_file_actions_adddup2", ADDRESS, JAVA_INT, JAVA_INT)()
  private lazy val spawn = call("posix_spawnp", ADDRESS, ADDRESS, ADDRESS, ADDRESS, ADDRESS, ADDRESS)()
  private lazy val waitChild = call("waitpid", JAVA_INT, ADDRESS, JAVA_INT)(errno)

  // ProcessBuilder closes non-standard descriptors. A mutating Git must
  // inherit the flock even if this process dies between spawn and wait.
  // Only close our copy. LOCK_UN would also unlock a surviving child's copy.
  def writeGit(builder: ProcessBuilder, lock: Int, stdin: Array[Byte], checkStop: () => Unit): ProcessOutput =
    val dir = Files.createTempDirectory("forksync-git-")
    val in = dir.resolve("in")
    val out = dir.resolve("out")
    val err = dir.resolve("err")
    try
      Files.write(in, stdin)
      Files.createFile(out)
      Files.createFile(err)
      val child = launch(builder, lock, in, out, err, server = false)
      val code = Using.resource(Arena.ofConfined()) { arena =>
        val status = arena.allocate(JAVA_INT)
        val state = arena.allocate(Linker.Option.captureStateLayout())
        // WNOHANG leaves a delayed child protected by its inherited
        // descriptor. A stop abandons only our wait, never its lock.
        var waited = 0
        while waited == 0 do
          waited = waitChild.invokeExact(state, child, status, 1).asInstanceOf[Int]
          if waited < 0 && state.get(JAVA_INT, 0) == 4 then waited = 0
          if waited == 0 then
            checkStop()
            Thread.sleep(10)
        if waited != child then throw IOException("Git outcome unknown")
        val value = status.get(JAVA_INT, 0)
        if (value & 127) == 0 then (value >> 8) & 255 else -(value & 127)
      }
      def read(path: Path, limit: Int) = Using.resource(Files.newInputStream(path))(_.readNBytes(limit))
      ProcessOutput(code, read(out, 64 * 1024 * 1024 + 1), read(err, 4096))
    finally
      List(in, out, err, dir).foreach(p => Files.deleteIfExists(p))

  private lazy val chdir = call("posix_spawn_file_actions_addchdir_np", ADDRESS, ADDRESS)()
  private lazy val fifo = call("mkfifo", ADDRESS, JAVA_SHORT)()
  private lazy val members = call("proc_listpids", JAVA_INT, JAVA_INT, ADDRESS, JAVA_INT)()
  private lazy val children = call("proc_listchildpids", JAVA_INT, ADDRESS, JAVA_INT)()

  // A private process group keeps foreground Ctrl+C with the controller.
  // The stdio lease stays open across controller death. Only the independent
  // server lease is inherited, never the repository lock or a user's stdin.
  def server(builder: ProcessBuilder, root: Path): Int =
    val in = root.resolve("stdin")
    Using.resource(Arena.ofConfined()) { arena =>
      val result: Int = fifo.invokeExact(arena.allocateFrom(in.toString), 384.toShort).asInstanceOf[Int]
      if result != 0 then throw IOException("cannot create private server input")
    }
    val lease = Files.createFile(root.resolve("lease"))
    val fd = exclusive(lease).getOrElse(throw IOException("lease unavailable"))
    try launch(builder, fd, in, Files.createFile(root.resolve("stdout")), Files.createFile(root.resolve("stderr")), server = true)
    finally release(fd)

  def family(pid: Int): Set[Int] = Using.resource(Arena.ofConfined()) { arena =>
    val size = 16384
    val buf = arena.allocate(size.toLong, 4)
    def list(n: Int) =
      if n < 0 || n >= size / 4 then throw IOException("unknown runtime family")
      (0 until n).map(i => buf.getAtIndex(JAVA_INT, i.toLong)).toSet
    val bytes: Int = members.invokeExact(2, pid, buf, size).asInstanceOf[Int]
    val group = list(bytes / 4)
    if bytes % 4 != 0 || !group(pid) then throw IOException("unverified process group")
    (group - pid) ++ list(children.invokeExact(pid, buf, size).asInstanceOf[Int])
  }

  // The recipe is a direct child leading its own process group. Its
  // inherited controller lock outlives a lost wait. Never infer an exit
  // from group absence or from the project's archive.
  def validation(builder: ProcessBuilder,lock: Int,dir: Path): Int =
    launch(builder,lock,dir.resolve("stdin"),dir.resolve("stdout"),dir.resolve("stderr"),server = true)

  private lazy val signal = call("kill",JAVA_INT,JAVA_INT)(errno)
  def interruptChild(pid: Int): Unit = Using.resource(Arena.ofConfined()) { arena =>
    val state = arena.allocate(Linker.Option.captureStateLayout())
    val result: Int = signal.invokeExact(state,pid,2).asInstanceOf[Int]
    if result != 0 && state.get(JAVA_INT,0) != 3 then throw IOException("validation interrupt failed")
  }

  def waitExit(pid: Int): Option[Int] = Using.resource(Arena.ofConfined()) { arena =>
    val status = arena.allocate(JAVA_INT)
    val state = arena.allocate(Linker.Option.captureStateLayout())
    val result: Int = waitChild.invokeExact(state,pid,status,1).asInstanceOf[Int]
    if result < 0 && state.get(JAVA_INT,0) != 4 then throw IOException("validation exit unavailable")
    Option.when(result == pid) {
      val value = status.get(JAVA_INT,0)
      if (value & 127) == 0 then (value >> 8) & 255 else -(value & 127)
    }
  }

  def reap(pid: Int): Unit = Using.resource(Arena.ofConfined()) { arena =>
    val state = arena.allocate(Linker.Option.captureStateLayout())
    val result: Int = waitChild.invokeExact(state, pid, arena.allocate(JAVA_INT), 1).asInstanceOf[Int]
    if result < 0 && state.get(JAVA_INT, 0) != 10 then throw IOException("unknown runtime exit")
  }

  private def launch(builder: ProcessBuilder, lock: Int, in: Path, out: Path, err: Path, server: Boolean): Int =
    Using.resource(Arena.ofConfined()) { arena =>
      def strings(values: List[String]) =
        val array = arena.allocate(ADDRESS, values.size + 1L)
        values.zipWithIndex.foreach((s, i) => array.setAtIndex(ADDRESS, i.toLong, arena.allocateFrom(s)))
        array
      def check(result: Int): Unit = if result != 0 then throw IOException("cannot launch child")
      val command = builder.command().asScala.toList
      val argv = strings(if server then command else command.head :: "-C" :: builder.directory().toString :: command.tail)
      val env = strings(builder.environment().asScala.toList.map((k, v) => k + "=" + v))
      val pid = arena.allocate(JAVA_INT)
      val actions = arena.allocate(128, 8) // Darwin pointer or glibc posix_spawn_file_actions_t
      check(init.invokeExact(actions).asInstanceOf[Int])
      val handles = List.newBuilder[Int]
      try
        for (file, target) <- List(in, out, err).zipWithIndex do
          val fd = descriptor(arena, file, if target == 0 then (if server then 2 else 0) else 1)
          handles += fd
          check(dup.invokeExact(actions, fd, target).asInstanceOf[Int])
        if server then check(chdir.invokeExact(actions, arena.allocateFrom(builder.directory().toString)).asInstanceOf[Int])
        check(dup.invokeExact(actions, lock, lock).asInstanceOf[Int])
        val attrs = arena.allocate(512, 8) // Darwin pointer or glibc posix_spawnattr_t
        check(initAttrs.invokeExact(attrs).asInstanceOf[Int])
        try
          // On Darwin inherit only the explicitly duplicated descriptors.
          if mac then check(setFlags.invokeExact(attrs, (if server then 0x4002 else 0x4000).toShort).asInstanceOf[Int])
          check(spawn.invokeExact(pid, arena.allocateFrom(command.head), actions, attrs, argv, env).asInstanceOf[Int])
        finally
          val ignored: Int = destroyAttrs.invokeExact(attrs).asInstanceOf[Int]
      finally
        val ignored: Int = destroy.invokeExact(actions).asInstanceOf[Int]
        handles.result().foreach(release)
      pid.get(JAVA_INT, 0)
    }
