package forksync.probe

import java.lang.foreign.{Arena, FunctionDescriptor, Linker, MemoryLayout}
import java.lang.foreign.ValueLayout.{ADDRESS, JAVA_INT, JAVA_LONG}
import java.nio.file.Path
import scala.util.Using

private object NativeProcess:
  private val linker = Linker.nativeLinker()
  private def call(name: String, args: MemoryLayout*)(options: Linker.Option*) =
    linker.downcallHandle(linker.defaultLookup().find(name).orElseThrow(), FunctionDescriptor.of(JAVA_INT, args*), options*)

  private lazy val info = call("proc_pidinfo", JAVA_INT, JAVA_INT, JAVA_LONG, ADDRESS, JAVA_INT)()
  private lazy val path = call("proc_pidpath", JAVA_INT, ADDRESS, JAVA_INT)()
  private lazy val open = call("open", ADDRESS, JAVA_INT)()
  private lazy val close = call("close", JAVA_INT)()
  private val errno = Linker.Option.captureCallState("errno")
  private lazy val flock = call("flock", JAVA_INT, JAVA_INT)(errno)
  private lazy val killpg = call("killpg", JAVA_INT, JAVA_INT)(errno)
  private val mac = System.getProperty("os.name") == "Mac OS X"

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
    val noFollow = if mac then 0x100 else 0x20000
    val fd: Int = open.invokeExact(arena.allocateFrom(file.toString), noFollow).asInstanceOf[Int]
    if fd < 0 then None
    else
      try
        val result: Int = flock.invokeExact(state, fd, 1 | 4).asInstanceOf[Int] // LOCK_SH | LOCK_NB
        if result == 0 then Some(false)
        else if state.get(JAVA_INT, 0) == (if mac then 35 else 11) then Some(true) // EWOULDBLOCK
        else None
      finally
        val closed: Int = close.invokeExact(fd).asInstanceOf[Int]
        if closed != 0 then throw java.io.IOException("cannot close lock descriptor")
  }
