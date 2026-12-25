package forksync

import org.scalatest.{Args,DoNotDiscover,DynaTags,Filter,Status as SuiteStatus,Suites}
import distage.{Activation,Lifecycle,ModuleDef,Scene}
import izumi.distage.model.definition.StandardAxis.Repo
import izumi.distage.testkit.scalatest.{AssertZIO,SpecZIO}
import izumi.functional.bio.Primitives2
import java.nio.file.{Files,Path}
import scala.jdk.CollectionConverters.*
import scala.util.Using
import zio.{IO,Task,ZIO}
import zio.json.ast.Json.*
import JournalJson.*

private object ManagedCheckout:
  def resource = Lifecycle.make[Task,Path](ZIO.attemptBlocking(Files.createTempDirectory("forksync-managed-").toRealPath())) { root =>
    ZIO.attemptBlocking {
      Using.resource(Files.walk(root))(_.iterator().asScala.toList.reverse.foreach(Files.delete))
    }
  }

private trait PendingStatus extends StatusSource[IO]:
  def change: Task[Unit]

private class MemoryStatus extends PendingStatus:
  private val repo = Checkout(Path.of("/fixture"))
  private val details = Obj("turns" -> Arr(),"checkpoints" -> Arr(),"findings" -> Obj.empty,
    "consumption" -> Obj("turns" -> Num(1),"active_seconds" -> Num(0),"validation_runs" -> Num(0)))
  private val batch = Batch("batch",BatchState.Active,"implement",parse(StatusFixture.authority),details,None,
    Some(Pending("effect",123.5,Effect.Prompt(true,Obj("invocation" -> Obj.empty)))))
  private val owner = StatusFixture.run(Primitives2[IO].mkRef[RepositoryLock](RepositoryLock.Free(None)))
  def open(checkout: Option[String]) = ZIO.succeed(repo)
  def read(repo: Checkout) = ZIO.succeed(Snapshot.Latest(batch))
  def lock(repo: Checkout) = owner.get
  def change = owner.set(RepositoryLock.Held(None))
  def inspect(repo: Checkout,snapshot: Snapshot,lock: RepositoryLock) =
    val space = Disk.Space(100,30)
    ZIO.succeed(Status(StatusReport.forBatch(batch,None,lock,Activity("native messages","unknown")),Disk(space,space,0)))

private class LocalPending(root: Path,source: LocalStatus[IO]) extends PendingStatus:
  private val f = new StatusFixture(root)
  f.initialize()
  f.batch("active","implement")
  f.prompt(sent = true)
  def open(checkout: Option[String]) = source.open(Some(root.toString))
  def read(repo: Checkout) = source.read(repo)
  def lock(repo: Checkout) = source.lock(repo)
  def inspect(repo: Checkout,snapshot: Snapshot,lock: RepositoryLock) = source.inspect(repo,snapshot,lock)
  def change = ZIO.attemptBlocking {
    val held = WriteLock.acquire(f.repo)
    NativeProcess.release(held.fd)
  }

// sbt 2 may construct the next suite after testkit has closed registration.
// Register this fixed set together. No classpath-wide discovery.

final class ControllerContracts extends Suites(new MemoryContractTest,new ProductionContractTest,new BorrowedLockTest):
  override def run(testName: Option[String],args: Args): SuiteStatus =
    // sbt 2 selects the parent by a dynamic ScalaTest tag. Propagate that
    // exact selection to its children while preserving specific test filters.
    val f = args.filter
    val tags = f.dynaTags
    val children = tags.suiteTags.get(suiteId).toList.flatMap(ts => nestedSuites.map(_.suiteId -> ts))
    val inherited = DynaTags(tags.suiteTags ++ children,tags.testTags)
    super.run(testName,args.copy(filter = Filter(f.tagsToInclude,f.tagsToExclude,f.excludeNestedSuites,inherited)))

abstract class ControllerSpec extends SpecZIO with AssertZIO:
  override def modifyClasspathScan = graph => graph.acceptPackages("forksync","org.scalatest.distage","izumi.distage.testkit")

abstract class DualContractTest extends WriteContract:
  override def config = super.config.copy(
    activation = Activation(Scene -> Scene.Managed),
    moduleOverrides = super.config.moduleOverrides ++ ForkSync.module[IO] ++ new ModuleDef {
      make[Path].tagged(Scene.Managed).fromResource(ManagedCheckout.resource)
      make[LocalStatus[IO]]
      make[ContractStore].tagged(Repo.Dummy).fromEffect(ContractStore.memory)
      make[ContractStore].tagged(Repo.Prod).fromResource(ContractStore.managed)
      make[PendingStatus].tagged(Repo.Dummy).from[MemoryStatus]
      make[PendingStatus].tagged(Repo.Prod).from[LocalPending]
    })

  "Status during a dispatched prompt" should {
    "report unknown work without exposing credentials" in { (source: PendingStatus) =>
      for
        result <- new ForkSync[IO](source).status(None)
        _ <- assertIO(result.report.obj("pending_effect").field("sent") == Bool(true))
        _ <- assertIO(result.report.obj("activity").text("event") == "unknown")
        _ <- assertIO(!render(result.report).contains("secret"))
      yield ()
    }

    "refuse an ownership change without polling twice" in { (source: PendingStatus) =>
      val once = new StatusSource[IO]:
        export source.{open,read,lock}
        private val remaining = Iterator.single(source.change)
        def inspect(repo: Checkout,snapshot: Snapshot,lock: RepositoryLock) =
          source.inspect(repo,snapshot,lock).tap(_ => remaining.nextOption()
            .getOrElse(ZIO.dieMessage("unexpected second native poll")).orDie)
      for
        result <- new ForkSync[IO](once).status(None).either
        _ <- assertIO(result.left.exists {
          case SnapshotError.Hold(problem) => problem.code == "DIRECTED_STATUS_CHANGED"
          case _ => false
        })
      yield ()
    }
  }

@DoNotDiscover final class MemoryContractTest extends DualContractTest:
  override def config = super.config.copy(activation = super.config.activation ++ Activation(Repo -> Repo.Dummy))

@DoNotDiscover final class ProductionContractTest extends DualContractTest:
  override def config = super.config.copy(activation = super.config.activation ++ Activation(Repo -> Repo.Prod))

@DoNotDiscover final class BorrowedLockTest extends ControllerSpec:
  override def config = super.config.copy(
    activation = Activation(Repo -> Repo.Prod,Scene -> Scene.Provided),
    moduleOverrides = super.config.moduleOverrides ++ ForkSync.module[IO] ++ new ModuleDef {
      make[Option[String]].tagged(Scene.Provided).fromValue(sys.env.get("FORKSYNC_PROVIDED_CHECKOUT"))
    })
  "Provided checkout" should {
    "observe the externally held lock and leave it with its owner" in { (path: Option[String],app: ForkSync[IO]) =>
      val root = path.getOrElse(cancel("opt in with FORKSYNC_PROVIDED_CHECKOUT and an externally held disposable lock"))
      def check = app.status(Some(root)).flatMap(s => assertIO(s.report.text("next_action").contains("repository lock held")))
      check *> check
    }
  }
