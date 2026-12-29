package forksync

import distage.Lifecycle
import izumi.functional.bio.Primitives2
import java.nio.file.Path
import org.scalatest.Assertions.*
import scala.util.Using
import zio.{IO,Task,ZIO}
import zio.json.ast.Json.*
import JournalJson.*
import Phase.*

/** Both controllers run the same transitions. The store models only
  * persistence and Git. Native activity is a finite script. Process
  * identity, actual HTTP and SIGKILL are exercised by the CLI fixtures.
  */
private trait ContractStore:
  def initial: Preparation
  def reopen: IO[Diagnostic,Preparation]
  def record(s: Preparation,t: EngineeringTurn): IO[Diagnostic,Preparation]
  def advance(s: Preparation,d: Delivery): IO[Diagnostic,Preparation]
  def destination: IO[Diagnostic,Option[String]]
  def update(old: String,next: String): IO[Diagnostic,Unit]
  def tip: String
  def peer: String
  def checkPersisted: Task[Unit]

private object ContractStore:
  val comparison = UpstreamCheck("width",".",List("/approved/probe"),15,"hash")
  private def body(name: String) = Using.resource(scala.io.Source.fromResource(name,getClass.getClassLoader))(_.mkString)
  def fixture(root: Path,identity: String,fork: String,endpoint: String): Preparation =
    val bound = BoundPath("/test","identity")
    val profile = List("HOME","XDG_CACHE_HOME","XDG_DATA_HOME","XDG_STATE_HOME","OPENCODE_DB").map(_ -> bound).toMap
    val runtime = ImplementAuthority(bound,"","fixture",profile,"scripted","script-model","xhigh",
      Some("http://127.0.0.1:1/v1"),120,3600,body("implement-v8.md"),bound)
    val policy = DeliveryApproval(body("accept-v8.md"),"",Map.empty,123,Some(6),Some(1),None,None,None,None,List("grep observed file"),
      evidence = Some(EvidencePolicy(List("width"))),execution = Some(ExecutionPolicy(Map.empty,List(comparison))))
    val p = DraftPlan("b-" + "0"*32,root.toString,identity,"","fork","a"*40,fork,"b"*40,endpoint,
      History.Single,"delivery",Some(fork),DraftPlan.required.map(ProjectInput(_,"","hash","")),Some(runtime),Some(policy))
    val tree = "c"*40
    val draft = Provisional("d"*40,MergeEvidence(tree,0,Nil,Nil),MergeEvidence.encoded(tree+"\u0000\u0000").value)
    Preparation(p,DraftStep.Prepared,Some(draft),time = Some(ActiveTime(0,Some(System.currentTimeMillis()))))

  def managed(root: Path,services: Services[IO]) =
    Lifecycle.make[Task,WriteLock](ZIO.attemptBlocking {
      val f = new StatusFixture(root)
      f.commit()
      f.git("branch","delivery")
      f.commit()
      f.commit()
      WriteLock.acquire(f.repo)
    })(lock => ZIO.attemptBlocking(NativeProcess.release(lock.fd))).map { lock =>
      val git = new GitRepository[IO]
      def oid(name: String) = StatusFixture.run(git.checked(lock.repo,"rev-parse",name)).output
      val seed = fixture(root,lock.identity,oid("delivery"),oid("HEAD^"))
      val p = seed.plan
      DraftJournal.create(lock,p,None)
      def open = services.open(lock,p.id)
      val store = open
      val pinned = store.pin(store.complete(store.current()),seed.prepared)
      val prepared = store.complete(store.complete(pinned))
      new ContractStore:
        val initial = prepared
        val tip = oid("HEAD")
        val peer = p.endpoint
        def reopen = DraftIO[IO,Preparation](open.current())
        def record(s: Preparation,t: EngineeringTurn) = DraftIO[IO,Preparation](open.record(s,t))
        def advance(s: Preparation,d: Delivery) = DraftIO[IO,Preparation](open.advance(s,d))
        def destination = git.destination(lock.repo,"delivery").mapError {
          case d: Diagnostic => d
          case e: java.io.IOException => fail("Git destination read failed",e)
        }
        def update(old: String,next: String) =
          git.checked(lock.repo,"update-ref","refs/heads/delivery",next,old).orDieWith(e => new AssertionError(e)).unit
        def checkPersisted = ZIO.attemptBlocking {
          val config = new org.sqlite.SQLiteConfig()
          config.setReadOnly(true)
          Using.Manager { use =>
            val c = use(config.createConnection("jdbc:sqlite:" + lock.db.toUri.toASCIIString + "?mode=ro"))
            val rows = use(use(c.createStatement()).executeQuery(
              "SELECT intent_json FROM effects WHERE status='pending' AND kind='prompt'"))
            assert(rows.next(),"no pending prompt on disk")
            val intent = parse(rows.getString(1))
            assert(intent.field("sent") == Bool(true) && intent.field("turns_reserved") == Num(1))
            assert(!rows.next())
          }.get
          ()
        }
    }

  def memory = for
    seed <- ZIO.succeed(fixture(Path.of("/fixture"),"key","1"*40,"2"*40))
    state <- Primitives2[IO].mkRef(seed)
    dest <- Primitives2[IO].mkRef(seed.plan.fork)
  yield new ContractStore:
    val initial = seed
    val tip = "3"*40
    val peer = seed.plan.endpoint
    def reopen = state.get
    private def put(s: Preparation,next: Preparation) = state.modify { actual =>
      assert(actual == s,"stale journal write")
      (next,next)
    }
    def record(s: Preparation,t: EngineeringTurn) = put(s,s.copy(turn = Some(t)))
    def advance(s: Preparation,d: Delivery) = put(s,s.copy(turn = None,delivery = d))
    def destination = dest.get.map(Some(_))
    def update(old: String,next: String) = dest.update { current =>
      assert(current == old,"stale CAS")
      next
    }.unit
    def checkPersisted = state.get.map { saved =>
      assert(saved.activeTurn.sent && saved.consumption.field("turns") == Num(1))
      ()
    }

private trait WriteContract extends ControllerSpec:
  private def noJobs(sid: String): IO[Diagnostic,List[Obj]] = ZIO.succeed(Nil)
  private def session(store: ContractStore): IO[Diagnostic,Preparation] = session(store,store.initial)
  private def session(store: ContractStore,s: Preparation) =
    val x = DeliveryRun.dispatch(s)
    val id = x.number.toString * 32
    val t = EngineeringTurn(Inputs,"ses_"+id,"msg_"+id,id,
      Invocation.prompt(s.plan,s.prepared,Some(x)),"4"*64,"5"*64,"6"*64,dispatch = Some(x))
    val clock = TurnClock(System.currentTimeMillis(),System.nanoTime()/1000000L,"0"*36)
    val g = Generation(42,"start",501,1234,"lease","password")
    for
      inputs <- store.record(s,t)
      preparing <- store.record(inputs,t.copy(phase = PreparingRuntime,locatorKeys = List("test")))
      again <- store.reopen
      _ <- assertIO(again == preparing && !again.activeTurn.sent && again.writersReleased)
      starting <- store.record(again,again.activeTurn.copy(phase = Starting))
      _ <- assertIO(!starting.writersReleased)
      ready <- store.record(starting,starting.activeTurn.copy(phase = Ready,generation = Some(g),clock = Some(clock)))
      pending <- store.record(ready,ready.activeTurn.copy(phase = Session))
    yield pending

  "The prompt boundary" should {
    "reserve once, refuse a late peer and reconcile a lost acknowledgement twice without sending" in {
      (store: ContractStore,admit: Admission[IO]) =>
        for
          pending <- session(store)
          reserved <- admit.reserve(pending,0)(store.record(pending,_))
          duplicate <- admit.reserve(reserved,0)(_ => ZIO.dieMessage("double reservation")).either
          _ <- assertIO(duplicate.isLeft)
          posts <- Primitives2[IO].mkRef(0)
          denied <- admit.submit(reserved)(ZIO.succeed(List("ses_peer")),noJobs,store.record(reserved,_))(
            _ => ZIO.dieMessage("POST with active peer"))
          _ <- assertIO(denied.activeTurn.unresolved)
          active <- store.reopen
          _ <- assertIO(!active.activeTurn.sent && active.activeTurn.peers == List("ses_peer"))
          _ <- ZIO.foreachDiscard(1 to 2) { _ =>
            for
              pending <- store.reopen
              held <- admit.submit(pending)(ZIO.succeed(Nil),sid => if sid == "ses_peer" then
                ZIO.succeed(List(Obj("id" -> Str("child"),"sessionID" -> Str("ses_grandchild")))) else noJobs(sid),
                store.record(pending,_))(_ => ZIO.dieMessage("POST while recursive job alive"))
              _ <- assertIO(!held.activeTurn.sent && held.activeTurn.unresolved && held.activeTurn.cancellations.isEmpty)
            yield ()
          }
          retry <- store.reopen
          unavailable <- admit.submit(retry)(ZIO.fail(Diagnostic("UNAVAILABLE","inventory lost")),_ => ZIO.succeed(Nil),
            _ => ZIO.dieMessage("inventory unavailable"))(_ => ZIO.dieMessage("POST on missing inventory")).either
          _ <- assertIO(unavailable.left.exists(_.code == "UNAVAILABLE"))
          lost <- admit.submit(retry)(ZIO.succeed(Nil),_ => ZIO.succeed(Nil),store.record(retry,_)) { _ =>
            posts.update(_+1) *> ZIO.fail(Diagnostic("LOST","provider accepted, acknowledgement lost"))
          }.either
          _ <- assertIO(lost.left.exists(_.code == "LOST"))
          _ <- store.checkPersisted
          _ <- ZIO.foreachDiscard(1 to 2) { _ =>
            for
              recovered <- store.reopen
              _ <- assertIO(recovered.activeTurn.sent && recovered.activeTurn.acknowledgement.isEmpty)
              retry <- admit.submit(recovered)(ZIO.dieMessage("admission after marker"),noJobs,store.record(recovered,_))(
                _ => ZIO.dieMessage("second POST")).either
              _ <- assertIO(retry.isLeft)
            yield ()
          }
          count <- posts.get
          _ <- assertIO(count == 1)
        yield ()
    }

    "preserve a stop before cancellation and its attempted operation despite a lost reply" in {
      (store: ContractStore,admit: Admission[IO]) =>
        for
          pending <- session(store)
          reserved <- admit.reserve(pending,0)(store.record(pending,_))
          sent <- admit.submit(reserved)(ZIO.succeed(Nil),noJobs,store.record(reserved,_))(s => ZIO.succeed(s))
          saved <- store.record(sent,sent.activeTurn.copy(stopReason = Some("operator stop")))
          restart <- store.reopen
          _ <- assertIO(saved == restart && restart.activeTurn.stopping && restart.activeTurn.stopped.isEmpty)
          marked <- store.record(restart,restart.activeTurn.copy(cancellations = Map("session" -> restart.activeTurn.session)))
          again <- store.reopen
          _ <- assertIO(marked == again && !again.activeTurn.released && again.activeTurn.cancellations.contains("session"))
        yield ()
    }
  }

  private def completed(store: ContractStore,admit: Admission[IO],s: Preparation,report: String,
      evidence: List[String] = Nil,decide: (EngineeringTurn,TurnResult) => TurnResult = (_,r) => r) = for
    pending <- session(store,s)
    reserved <- admit.reserve(pending,0)(store.record(pending,_))
    sent <- admit.submit(reserved)(ZIO.succeed(Nil),noJobs,store.record(reserved,_))(s => ZIO.succeed(s))
    result = TurnResult("succeeded","idle","0"*64,report,Nil,Nil,None,
      Some(Obj("knowledge_proposals" -> Obj.empty)),Some(evidence))
    seen <- store.record(sent,sent.activeTurn.copy(phase = Terminal,result = Some(decide(sent.activeTurn,result))))
    drained <- store.record(seen,seen.activeTurn.copy(phase = Closing,delta = Some(Nil),cursor = Some(3)))
    released <- store.record(drained,drained.activeTurn.copy(phase = Checkpoint))
    done <- store.record(released,released.activeTurn.copy(phase = Complete))
  yield done

  private def retain(store: ContractStore,s: Preparation) =
    store.advance(s,s.delivery.copy(turns = s.delivery.turns :+ s.activeTurn))

  private def shape(store: ContractStore,impl: Preparation) = for
    done <- retain(store,impl)
    intent = Shape(done.delivery.turns.size,done.anchor,Obj.empty)
    pending <- store.advance(done,done.delivery.copy(shapes = done.delivery.shapes :+ intent))
    candidate = Candidate(List(Revision(done.anchor.tree,store.tip)),done.plan.endpoint,
      Recipe("blob","hash",List("run"),Map.empty,30),Map.empty)
    prepared = intent.copy(candidate = Some(candidate))
    built <- store.advance(pending,pending.delivery.copy(shapes = done.delivery.shapes :+ prepared))
    shaped <- store.advance(built,built.delivery.copy(shapes = done.delivery.shapes :+ prepared.copy(adopted = true)))
    _ <- assertIO(shaped.delivery.operation == "readiness")
  yield shaped

  private def validation(store: ContractStore,admit: Admission[IO],earlier: Int = 0) = for
    start <- ZIO.foldLeft(1 to earlier)(store.initial) { (s,i) =>
      completed(store,admit,s,"continue",List(s"fact-$i")).flatMap(retain(store,_))
    }
    impl <- completed(store,admit,start,"ready_for_acceptance")
    shaped <- shape(store,impl)
    pass <- completed(store,admit,shaped,"pass")
    ready <- retain(store,pass)
    _ <- assertIO(ready.delivery.operation == "validation")
    candidate = ready.delivery.candidate.getOrElse(fail("missing shaped candidate"))
    v = Validation(ready.delivery.turns.size,"v-"+"5"*32,candidate,pass.activeTurn.message)
    planned <- store.advance(ready,ready.delivery.copy(validations = List(v)))
  yield (planned,v)

  private def linkedValidation(store: ContractStore,admit: Admission[IO],exit: Int,compare: Boolean = false) =
    def green = ZIO.succeed(Disk(Disk.Space(100,50),Disk.Space(100,50),0))
    for
      (prepared,v) <- validation(store,admit)
      started <- admit.charge(prepared,v,"validation-4321")(green,charged =>
        store.advance(prepared,prepared.delivery.copy(validations = List(charged))))
      wait = Execution(exit,None,123,List(123),true,"stdout","stderr",Some("archive"),"refs","refs",10)
      actual = v.copy(phase = ValidationPhase.observed,pid = Some(123),observation = Some(wait),output = Some("validation-4321"))
      observed <- store.advance(started,started.delivery.copy(validations = List(actual)))
      again <- store.reopen
      _ <- assertIO(again == observed && again.delivery.pendingValidation.contains(actual))
      basic = Obj("receipt_id" -> Str(v.id),"commit" -> Str(store.tip),"tree" -> Str(v.candidate.tip.tree),
        "exit_code" -> Num(exit),"execution_complete" -> Bool(true),"cleanup_verified" -> Bool(true))
      receipt = if !compare then basic else basic.updated("compare_lanes" -> Arr(Str("width")),
        "failure_excerpts" -> Obj("width" -> Obj("tail" -> Str("wrong width"))),
        "commands" -> Arr(Obj("id" -> Str("width"),"ok" -> Bool(false),"test_ok" -> Bool(false))))
      qualified = actual.copy(phase = ValidationPhase.linked,receipt = Some(receipt))
      linked <- store.advance(again,again.delivery.copy(validations = List(qualified)))
    yield (linked,qualified,receipt)

  "Spending after restart" should {
    "charge a prepared profile only with a final review reservation, including the last one" in {
      (store: ContractStore,admit: Admission[IO]) =>
        for
          (planned,v) <- validation(store,admit,earlier = 3)
          _ <- ZIO.foreachDiscard(1 to 2) { _ =>
            for
              s <- store.reopen
              _ <- assertIO(s == planned && s.reservations == 5 && s.charges == 0 && s.writersReleased)
              // Earlier controllers could reach readiness without leaving room
              // for final review. Exercise that boundary without writing a new
              // approval or consuming the last reservation in this store.
              exhausted = s.copy(plan = s.plan.copy(delivery = s.plan.delivery.map(_.copy(maxTurns = Some(s.reservations)))))
              result <- admit.charge(exhausted,v,"validation-1234")(ZIO.dieMessage("checked disk before budget"),
                _ => ZIO.dieMessage("validation cannot be reviewed")).either
              _ <- assertIO(result.left.exists(d => d.code == "DIRECTED_BUDGET" && d.message.contains("short by 1")))
            yield ()
          }
          charged <- admit.charge(planned,v,"validation-1234")(ZIO.succeed(Disk(Disk.Space(100,50),Disk.Space(100,50),0)),
            item => store.advance(planned,planned.delivery.copy(validations = List(item))))
          _ <- assertIO(charged.reservations == 5 && charged.charges == 1)
          actual <- store.destination
          _ <- assertIO(actual.contains(store.initial.plan.fork))
        yield ()
    }

    "preserve a released final red run without reserving a repair turn" in {
      (store: ContractStore,admit: Admission[IO]) =>
        for
          (linked,red,_) <- linkedValidation(store,admit,1)
          _ <- assertIO(red.complete && !red.green && linked.writersReleased && linked.charges == 1)
          pending <- session(store,linked)
          _ <- ZIO.foreachDiscard(1 to 2) { _ =>
            for
              s <- store.reopen
              _ <- assertIO(s == pending && s.reservations == 2 && s.delivery.validations == List(red))
              result <- admit.reserve(s,0)(_ => ZIO.dieMessage("reserved a futile repair")).either
              _ <- assertIO(result.left.exists(d => d.code == "DIRECTED_BUDGET" && d.message.contains("validation")))
            yield ()
          }
          // A controller predating this guard could already have reserved the turn.
          _ <- store.record(pending,pending.activeTurn.copy(phase = Prepared,emptySequence = Some(0)))
          reserved <- store.reopen
          refused <- admit.submit(reserved)(ZIO.succeed(Nil),noJobs,_ => ZIO.dieMessage("marked a futile repair"))(
            _ => ZIO.dieMessage("submitted a futile repair")).either
          _ <- assertIO(refused.left.exists(_.code == "DIRECTED_BUDGET"))
          actual <- store.destination
          _ <- assertIO(actual.contains(store.initial.plan.fork))
        yield ()
    }
  }

  "Evidence after restart" should {
    "attribute the saved uncheckpointed edit and reject an extra path before continuing" in {
      (store: ContractStore,admit: Admission[IO]) =>
        val change = FileDelta("file","100644",digest("edited".getBytes(java.nio.charset.StandardCharsets.UTF_8)))
        val write = Obj("type" -> Str("tool"),"name" -> Str("write"),"state" -> Obj("status" -> Str("completed"),
          "input" -> Obj("path" -> Str("file"),"content" -> Str("edited"))))
        val messages = List(Obj("type" -> Str("assistant"),"content" -> Arr(write)))
        for
          pending <- session(store)
          reserved <- admit.reserve(pending,0)(store.record(pending,_))
          sent <- admit.submit(reserved)(ZIO.succeed(Nil),noJobs,store.record(reserved,_))(s => ZIO.succeed(s))
          result = TurnResult("succeeded","idle","0"*64,"continue",Nil,List("write"),None)
          seen <- store.record(sent,sent.activeTurn.copy(phase = Terminal,result = Some(result)))
          _ <- store.record(seen,seen.activeTurn.copy(phase = Closing,delta = Some(List(change)),cursor = Some(3)))
          again <- store.reopen
          _ <- assertIO(again.activeTurn.delta.contains(List(change)) && again.activeTurn.revision.isEmpty)
          edits = NativeEdits.decode(Path.of(again.plan.checkout),messages)
          delta = again.activeTurn.delta.getOrElse(fail("missing change after restart"))
          _ <- assertIO(edits.attribute(delta,Map.empty) == Map("file" -> NativeEdits.FileContent("100644","edited")))
          extra <- DraftIO[IO,Map[String,NativeEdits.FileContent]](edits.attribute(delta :+ change.copy(path = "unrelated"),Map.empty)).either
          _ <- assertIO(extra.left.exists(_.code == "DIRECTED_UNKNOWN_WORK"))
        yield ()
    }

    "carry a rejected contrary probe across a restart and exclude the original witness" in {
      (store: ContractStore,admit: Admission[IO]) =>
        val probe = Focused("grep observed file",".","observed\n",Some(0),true,"assistant","one")
        val finding = Obj("id" -> Str("probe"),"blocking" -> Bool(true),"runtime" -> Bool(true),
          "observations" -> Arr(Str("observed")),"operations" -> Arr(Obj("command" -> Str(probe.command))))
        def claim(t: EngineeringTurn,r: TurnResult) =
          val x = t.dispatch.getOrElse(fail("missing review dispatch"))
          val ref = x.manifest.records("open_findings").map(_.text("ref")) match
            case List(key) => key
            case other => fail(s"expected one open probe, received $other")
          val body = Obj("verdict" -> Str("pass"),"review_ref" -> Str(x.ref),"purpose" -> Str(x.purpose.label),
            "resolved_finding_ids" -> Arr(Str(ref)),"missing_evidence" -> Arr(),"findings" -> Arr(),
            "validation_assessment" -> Str("Check the output"),"knowledge_proposals" -> Obj.empty,
            "resolutions" -> Obj(ref -> Obj("basis" -> Str("W3.1"),"explanation" -> Str("Probe output"))))
          Review.decode(store.initial.plan,x,body,Obj.empty,r,t.message)
        for
          impl <- completed(store,admit,store.initial,"ready_for_acceptance")
          shaped <- shape(store,impl)
          question <- completed(store,admit,shaped,"findings",decide = (_,r) => r.copy(
            decision = r.decision.map(_.add("findings",Arr(finding)))))
          asked <- retain(store,question)
          fix <- completed(store,admit,asked,"ready_for_acceptance",decide = (_,r) => r.copy(
            decision = r.decision.map(_.add("findings_addressed",Arr(Str(question.activeTurn.message + ":probe")))),
            focused = Some(List(probe))))
          candidate <- shape(store,fix)
          veto <- completed(store,admit,candidate,"pass",decide = (t,r) => {
            assert(claim(t,r).report == "pass","the original witness must qualify before the contradiction")
            claim(t,r.copy(focused = Some(List(probe.copy(exit = Some(1))))))
          })
          _ <- assertIO(veto.activeTurn.result.exists(_.report == "correct_review"))
          _ <- retain(store,veto)
          recovered <- store.reopen
          prior = recovered.delivery.turns.lastOption.flatMap(_.result)
          _ <- assertIO(prior.flatMap(_.focused).contains(List(probe.copy(exit = Some(1)))))
          correction <- completed(store,admit,recovered,"pass",decide = claim)
          _ <- assertIO(correction.activeTurn.result.exists(_.report == "correct_review"))
          saved <- retain(store,correction)
          _ <- assertIO(saved.delivery.operation == "readiness" && saved.delivery.validations.isEmpty)
        yield ()
    }

    "distinguish a new source fact from an unchanged observation on the same tree" in {
      (store: ContractStore,admit: Admission[IO]) =>
        for
          first <- completed(store,admit,store.initial,"continue",List("fact"))
          _ <- assertIO(Progress.blocked(Nil,first.activeTurn).isEmpty)
          retained <- retain(store,first)
          _ <- completed(store,admit,retained,"continue",List("fact"))
          again <- store.reopen
          _ <- assertIO(Progress.blocked(again.delivery.turns,again.activeTurn).exists(_.code == "DIRECTED_PROGRESS_UNVERIFIED"))
          _ <- assertIO(again.consumption.field("turns") == Num(2))
        yield ()
    }

    "admit a full profile once after space recovers and never recreate a lost wait" in {
      (store: ContractStore,admit: Admission[IO]) =>
        def space(total: Long,free: Long) = ZIO.succeed(Disk(Disk.Space(total,free),Disk.Space(100,50),0))
        for
          (planned,v) <- validation(store,admit)
          _ <- ZIO.foreachDiscard(List(space(100,5),space(0,0))) { capacity =>
            admit.charge(planned,v,"validation-1234")(capacity,_ => ZIO.dieMessage("charged without space")).either.flatMap { result =>
              assertIO(result.left.exists(_.code == "DIRECTED_DISK_RESERVE"))
            }
          }
          again <- store.reopen
          _ <- assertIO(again == planned && again.consumption.field("validation_runs") == Num(0))
          launches <- Primitives2[IO].mkRef(0)
          _ <- admit.charge(again,v,"validation-1234")(space(100,12),item =>
            store.advance(again,again.delivery.copy(validations = List(item)))) *> launches.update(_+1)
          _ <- ZIO.foreachDiscard(1 to 2) { _ =>
            for
              recovered <- store.reopen
              _ <- assertIO(recovered.delivery.pendingValidation.exists(r => r.charged && !r.green && r.observation.isEmpty))
              _ <- assertIO(recovered.consumption.field("validation_runs") == Num(1))
              result <- admit.charge(recovered,v,"validation-1234")(space(100,50),_ => ZIO.dieMessage("charged twice"))
                .tap(_ => launches.update(_+1)).either
              _ <- assertIO(result.left.exists(_.code == "DIRECTED_VALIDATION_EXIT_LOST"))
            yield ()
          }
          count <- launches.get
          _ <- assertIO(count == 1)
        yield ()
    }
  }

  "Conditional delivery" should {
    "keep acceptance separate from checkout return and preserve the next upstream across reopening" in {
      (store: ContractStore,admit: Admission[IO]) =>
        val old = store.initial.plan.fork
        for
          (linked,qualified,receipt) <- linkedValidation(store,admit,0)
          finalTurn <- completed(store,admit,linked,"pass")
          reviewed <- retain(store,finalTurn)
          stale = reviewed.copy(delivery = reviewed.delivery.copy(validations = List(qualified.copy(receipt = Some(receipt.add("receipt_id",Str("other")))))))
          _ <- assertIO(DeliveryRun.decision(stale).isLeft)
          proof <- ZIO.fromEither(DeliveryRun.decision(reviewed)).map(Promotion(_))
          intent <- store.advance(reviewed,reviewed.delivery.copy(promotion = Some(proof)))
          _ <- admit.install(old,store.tip)(store.destination)(store.update(old,store.tip))
          recovered <- store.reopen
          _ <- assertIO(recovered == intent && !recovered.delivery.accepted)
          _ <- admit.install(old,store.tip)(store.destination)(ZIO.dieMessage("repeat performed update"))
          accepted = proof.copy(acceptedMs = Some(42))
          _ <- store.advance(recovered,recovered.delivery.copy(promotion = Some(accepted)))
          pending <- store.reopen
          _ <- assertIO(pending.delivery.accepted && !pending.delivery.done && pending.operation == "return_checkout")
          _ <- store.advance(pending,pending.delivery.copy(promotion = Some(accepted.copy(returned = true))))
          returned <- store.reopen
          _ <- assertIO(returned.delivery.done && returned.delivery.acceptedPair(returned.plan).exists(pair =>
            pair.field("accepted_upstream") == Str(returned.plan.endpoint) && pair.field("accepted_fork") == Str(store.tip)))
        yield ()
    }

    "keep a comparison separate from permission and require a fresh exact final assessment" in {
      (store: ContractStore,admit: Admission[IO]) =>
        val p = store.initial.plan
        val probe = Comparison(2,"e-" + "7"*32,ContractStore.comparison,Revision("tree",p.endpoint))
        val waited = Execution(3,None,123,List(123),true,"stdout","stderr",None,p.endpoint,p.endpoint,20)
        val evidence = probe.copy(observation = Some(waited),stdoutTail = Some("wrong width"),stderrTail = Some(""))
        def assess(t: EngineeringTurn,r: TurnResult) =
          r.copy(decision = r.decision.map(_.add("validation_assessment",Str("Compared width and all other checks"))))
        def transition(s: Preparation,scope: String,phase: ReviewPhase) =
          store.advance(s,s.delivery.copy(returns = Some(List(ReviewReturn(3,scope,phase)))))
        for
          (linked,_,_) <- linkedValidation(store,admit,1,compare = true)
          intent <- store.advance(linked,linked.delivery.copy(comparisons = Some(List(probe))))
          pending <- store.reopen
          _ <- assertIO(intent == pending && !pending.writersReleased && pending.delivery.pendingComparison.contains(probe))
          compared <- store.advance(pending,pending.delivery.copy(comparisons = Some(List(evidence))))
          _ <- assertIO(compared.writersReleased && compared.delivery.operation == "comparison")
          checked <- completed(store,admit,compared,"reproduced",decide = assess).flatMap(retain(store,_))
          scope = ReviewReturn.scope(p,checked.delivery).getOrElse(fail("missing comparison scope"))
          returning <- transition(checked,scope,ReviewPhase.Returning)
          _ <- transition(returning,scope,ReviewPhase.Returned)
          paused <- store.reopen
          _ <- assertIO(paused.delivery.awaiting && paused.delivery.permission.isEmpty && DeliveryRun.decision(paused).isLeft)
          reactivating <- transition(paused,scope,ReviewPhase.Reactivating)
          authorized <- transition(reactivating,scope,ReviewPhase.Authorized)
          _ <- assertIO(authorized.delivery.operation == "final" && DeliveryRun.decision(authorized).isLeft)
          reviewed <- completed(store,admit,authorized,"pass",decide = assess).flatMap(retain(store,_))
          _ <- assertIO(DeliveryRun.decision(reviewed).isRight && reviewed.charges == 1)
          _ <- assertIO(DeliveryRun.decision(reviewed.copy(delivery = reviewed.delivery.copy(returns = None))).isLeft)
          other = evidence.copy(stdoutTail = Some("different failure"))
          _ <- assertIO(DeliveryRun.decision(reviewed.copy(delivery = reviewed.delivery.copy(comparisons = Some(List(other))))).isLeft)
          old <- store.destination
          _ <- assertIO(old.contains(p.fork))
        yield ()
    }

    "refuse expired active time before reservation, and dispatch" in {
      (store: ContractStore,admit: Admission[IO]) =>
        def elapsed(s: Preparation) = s.copy(plan = s.plan.copy(delivery =
          s.plan.delivery.map(_.copy(activeSeconds = Some(5)))),time = Some(ActiveTime(5000,None)))
        for
          waiting <- session(store)
          denied <- admit.reserve(elapsed(waiting),0)(_ => ZIO.dieMessage("reserved after expiry")).either
          _ <- assertIO(denied.left.exists(_.code == "DIRECTED_BUDGET"))
          reserved <- admit.reserve(waiting,0)(store.record(waiting,_))
          expired <- admit.submit(elapsed(reserved))(ZIO.succeed(Nil),noJobs,_ => ZIO.dieMessage("marked after expiry"))(
            _ => ZIO.dieMessage("sent after expiry")).either
          _ <- assertIO(expired.left.exists(_.code == "DIRECTED_BUDGET"))
          restored <- store.reopen
          _ <- assertIO(!restored.activeTurn.sent)
        yield ()
    }

    "reconcile the intended tip without another write, and preserve a third value" in {
      (store: ContractStore,admit: Admission[IO]) =>
        val old = store.initial.plan.fork
        def install = admit.install(old,store.tip)(store.destination)
        for
          _ <- install(store.update(old,store.tip))
          _ <- install(ZIO.dieMessage("repeated CAS"))
          _ <- store.update(store.tip,store.peer)
          result <- install(ZIO.dieMessage("overwrote a third value")).either
          _ <- assertIO(result.left.exists(_.code == "DIRECTED_DESTINATION_MOVED"))
          actual <- store.destination
          _ <- assertIO(actual.contains(store.peer))
        yield ()
    }
  }
