package forksync

import izumi.functional.bio.{Async2, BlockingIO2, Concurrent2, Exit, F, Fork2, Temporal2}
import java.io.{IOException, InputStream, OutputStream}
import scala.concurrent.duration.*

private[forksync] final case class ProcessOutput(code: Int, stdout: Array[Byte], stderr: Array[Byte])

private[forksync] object ProcessOutput:
  case object TimedOut

  def run[F[+_, +_]: Async2: BlockingIO2: Fork2: Temporal2](
    builder: => ProcessBuilder, timeout: FiniteDuration, stdoutLimit: Int, stderrLimit: Int, input: String = "", stop: Option[() => Boolean] = None
  ): F[IOException | TimedOut.type, ProcessOutput] =
    val blocking = BlockingIO2[F]
    def drain(stream: InputStream, limit: Int) = blocking.syncBlocking {
      val bytes = stream.readNBytes(limit)
      stream.transferTo(OutputStream.nullOutputStream())
      bytes
    }

    def waitFor(process: Process, stop: Option[() => Boolean]): F[Throwable | TimedOut.type, Int] =
      if stop.isEmpty then blocking.syncInterruptibleBlocking(process.waitFor())
      else if stop.exists(_()) then F.fail(TimedOut)
      else if !process.isAlive then F.pure(process.exitValue())
      else Temporal2[F].sleep(20.millis).flatMap(_ => waitFor(process, stop))

    // Drain both pipes while the child runs, even after reaching the capture limits.
    val start = for
      process <- blocking.syncBlocking(builder.start())
      stdout = drain(process.getInputStream, stdoutLimit)
      stderr = drain(process.getErrorStream, stderrLimit)
      readers <- Fork2[F].fork(Concurrent2[F].zipPar(stdout, stderr))
    yield (process, readers)

    F.bracketCase(start) { (resource, exit: Exit[Throwable | TimedOut.type, ProcessOutput]) =>
      val (process, readers) = resource
      val close = blocking.syncBlocking {
        if process.isAlive then process.destroyForcibly().waitFor()
        process.getInputStream.close()
        process.getErrorStream.close()
      }
      // A descendant can inherit the pipes. Close our handles and signal
      // cancellation without joining a blocked OS read past the deadline.
      val cancel = exit match
        case Exit.Success(_) => F.unit
        case _ => Fork2[F].fork(readers.interrupt).void
      F.guarantee(F.orTerminate(close), cancel)
    } { (process, readers) =>
      for
        _ <- F.ifThenFail(stop.exists(_()))(TimedOut)
        _ <- blocking.syncBlocking(scala.util.Using.resource(process.getOutputStream)(
          _.write(input.getBytes(java.nio.charset.StandardCharsets.UTF_8))))
        code <- Temporal2[F].timeoutFail(timeout)(TimedOut, waitFor(process, stop))
        pipes <- Temporal2[F].timeoutFail(1.second)(TimedOut, readers.join)
      yield ProcessOutput(code, pipes._1, pipes._2)
    }.catchAll {
      case TimedOut => F.fail(TimedOut)
      case e: IOException => F.fail(e)
      case defect: Throwable => F.terminate(defect)
    }
