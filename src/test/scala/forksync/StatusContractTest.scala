package forksync

import org.scalatest.wordspec.AnyWordSpec
import zio.json.ast.Json.*
import JournalJson.*
import StatusFixture.{repository,stdoutText}

final class StatusContractTest extends AnyWordSpec:
  "Directed status" should {
    "explain how to start on a fresh checkout without creating a journal or requiring a commit" in repository { fork =>
      val before = fork.contents

      val result = fork.status()

      assert(result.code == 0)
      assert(result.stdout.exists(_.startsWith("ForkSync: hold — no directed batch | disk ")))
      assert(result.stderr == List("Next: run forksync directed run --target COMMIT or use directed init --config PATH"))
      assert(fork.contents == before)
    }

    "distinguish retained first-run settings and evidence from an initialized batch" in repository { fork =>
      fork.initialize()
      fork.local("settings", Obj("model" -> Str("private")))
      fork.local("evidence", Obj("records" -> Arr(Obj.empty)))

      val status = fork.jsonStatus()

      assert(status.field("settings_retained") == Bool(true))
      assert(status.field("evidence_records") == Num(1))
      assert(!status.contains("batch_id") && !status.toString.contains("private"))
      assert(status.obj("disk").obj("locations").keys.toSet == Set("checkout", "journal"))
    }

    "show live baseline work and its log before a batch exists" in repository { fork =>
      assume(System.getProperty("os.name") == "Mac OS X")
      fork.initialize()
      fork.runningMeasurement()

      val status = fork.jsonStatus()

      assert(status.text("status") == "partial" && status.text("operation") == "measurement")
      assert(status.obj("measurement").text("state") == "live")
      assert(status.obj("activity").text("log_path") == "/logs/baseline")
      assert(status.text("next_action").contains("press Ctrl+C once"))
      assert(!status.contains("batch_id"))
    }

    "recognize a starting measurement while the lock owner record is empty" in repository { fork =>
      fork.initialize()
      fork.measurement("pending")

      val status = fork.withControllerLock("")(fork.jsonStatus())

      assert(status.obj("measurement").text("state") == "starting")
      assert(status.text("detail").contains("repository lock held"))
      assert(status.text("next_action").contains("wait for the foreground measurement"))
    }

    "keep a lost measurement on hold without authorizing replay or replacement" in repository { fork =>
      fork.initialize()
      fork.measurement("pending")

      val status = fork.jsonStatus()

      assert(status.text("operation") == "measurement")
      assert(status.obj("measurement").text("state") == "lost")
      assert(status.obj("blocker").text("code") == "DIRECTED_MEASUREMENT_UNRESOLVED")
      assert(status.text("next_action").contains("no replacement evidence or fresh attempt"))
      assert(!status.contains("batch_id"))
    }

    "honor a stopped Python measurement receipt only while the released checkout still matches" in repository { fork =>
      fork.initialize()
      fork.stoppedMeasurement()

      val stopped = fork.jsonStatus()
      assert(stopped.obj("measurement").field("recoverable") == Bool(true))
      assert(stopped.text("next_action").contains("--recover-measurement"))

      fork.commit()
      val changed = fork.jsonStatus()
      assert(changed.obj("measurement").text("state") == "unknown_incomplete")
      assert(changed.obj("measurement").field("recoverable") == Bool(false))
      assert(changed.text("detail").contains("workspace differs"))
    }

    "withhold recovery when a process or lane group ID is recorded as a decimal" in repository { fork =>
      fork.initialize()
      fork.stoppedMeasurement(pid = Num(999999.0))
      val invalidWriter = fork.jsonStatus()

      fork.stoppedMeasurement(laneGroups = Arr(Num(999999.0)))
      val invalidLane = fork.jsonStatus()

      for status <- List(invalidWriter, invalidLane) do
        assert(status.obj("measurement").text("state") == "unknown_incomplete")
        assert(status.obj("measurement").field("recoverable") == Bool(false))
        assert(status.obj("blocker").text("code") == "DIRECTED_MEASUREMENT_UNRESOLVED")
        assert(!status.toString.contains("--recover-measurement"))
    }

    "withhold measurement recovery while another controller owns the checkout" in repository { fork =>
      fork.initialize()
      fork.stoppedMeasurement()

      val status = fork.withControllerLock("")(fork.jsonStatus())

      assert(status.obj("measurement").field("recoverable") == Bool(false))
      assert(status.text("detail").contains("repository lock held"))
      assert(!status.toString.contains("--recover-measurement"))
    }

    "withhold recovery when a controller takes the lock before restoring the checkout" in repository { fork =>
      fork.initialize()
      fork.stoppedMeasurement()
      fork.dirtyCheckout()

      fork.withLockFile() { lock =>
        val status = fork.statusDuring {
          lock.acquire()
          fork.restoreCheckout()
        }

        assert(status.obj("measurement").field("recoverable") == Bool(false))
        assert(status.text("next_action").contains("repository lock held"))
        assert(!status.toString.contains("--recover-measurement"))
      }
      assert(fork.jsonStatus().obj("measurement").field("recoverable") == Bool(true))
    }

    "discard the old receipt when a new launch replaces it between two free lock observations" in repository { fork =>
      fork.initialize()
      fork.stoppedMeasurement()
      fork.dirtyCheckout()

      val status = fork.withLockFile() { lock =>
        fork.statusDuring {
          lock.acquire()
          fork.measurement("pending", Obj("effect_id" -> Str("replacement")))
          fork.restoreCheckout()
          lock.release()
        }
      }

      assert(status.obj("measurement").text("effect_id") == "replacement")
      assert(status.obj("measurement").text("state") == "lost")
      assert(status.obj("measurement").field("recoverable") == Bool(false))
      assert(!status.toString.contains("--recover-measurement"))
    }

    "report active work as partial and show the real destination independently of its expected tip" in repository { fork =>
      fork.initialize()
      val tip = fork.createDestination()
      fork.batch("active", "implement")

      val status = fork.jsonStatus()

      assert(status.text("status") == "partial" && status.text("batch_status") == "active")
      assert(status.text("role") == "implement" && status.text("operation") == "implement")
      assert(status.text("destination_tip") == tip && status.text("destination_expected") == "fork")
      assert(status.field("reference_series") == Arr(Str("first"), Str("second")))
      assert(status.obj("f0_qualification").text("status") == "unmeasured")
    }

    "respect a held lock even if the owner PID recorded before prompt dispatch is stale" in repository { fork =>
      fork.initialize()
      fork.batch("hold", "implement")
      fork.prompt(sent = false)

      val status = fork.withControllerLock("""{"pid":999999}""")(fork.jsonStatus())

      assert(status.obj("owner").field("pid") == Num(999999))
      assert(status.text("next_action") == "repository lock held; do not start another controller")
    }

    "preserve the checkpoint and reserved turn after interruption before dispatch" in repository { fork =>
      fork.initialize()
      fork.batch("hold", "implement", Obj("blocker" -> fork.blocker("DIRECTED_INTERRUPTED")))
      fork.prompt(sent = false)
      val before = fork.contents

      val result = fork.status("--json")
      val status = parse(result.stdoutText)

      assert(result.code == 0 && result.stderr.isEmpty)
      assert(status.text("status") == "hold" && status.field("exit_code") == Num(0))
      assert(status.obj("activity").text("event") == "awaiting dispatch")
      assert(status.obj("pending_effect").field("sent") == Bool(false))
      assert(status.obj("pending_evidence").obj("initial_report").text("path") == "report")
      assert(status.obj("current_checkpoint") == fork.checkpoint && status.field("checkpoint_count") == Num(1))
      assert(status.obj("consumption") == fork.usage)
      assert(!status.toString.contains("secret"))
      assert(fork.status().stderr.exists(_.contains("Prompt not sent. One turn is reserved.")))
      assert(fork.contents == before)
    }

    "show the writer hold once and keep the full evidence in JSON" in repository { fork =>
      fork.initialize()
      val original = "keep the checkout exclusive and check directed status and owned session and job inventory before resuming"
      val release = Obj("work" -> Str("still running"), "runtime" -> Str("active"), "reason" -> Str("DIRECTED_WRITER_ACTIVE"))
      val blocker = fork.blocker("DIRECTED_WRITER_ACTIVE").updated("release" -> release, "next_action" -> Str(original))
      val commit = "a2e60d1c021d2f7ef8cd8c5b1ee2c2c2b0f60cee"
      fork.batch("hold", "implement", Obj("blocker" -> blocker, "current_checkpoint" -> Obj("commit" -> Str(commit))))
      fork.prompt(sent = false)
      val before = fork.contents
      val human = fork.status()
      val json = fork.jsonStatus()
      assert(human.stdout.exists(_.startsWith("ForkSync: hold — IMPLEMENT | checkpoint a2e60d1c021d | disk ")))
      assert(human.stderr.count(_.contains("DIRECTED_WRITER_ACTIVE")) == 1)
      assert(human.stderr.exists(_.contains("work still running, runtime active")))
      assert(human.stderr.exists(_.startsWith("Next: Keep the checkout exclusive. Check owned session")))
      assert(!human.stderr.exists(line => line.contains("directed status") || line.contains("effect_id") || line.contains(commit)))
      assert(json.text("next_action") == original && json.text("detail").contains(commit))
      assert(json.obj("pending_effect").text("effect_id") == "effect")
      assert(fork.contents == before)
    }

    "separate a failed live observation from the historical blocker of a possibly sent prompt" in repository { fork =>
      fork.initialize()
      fork.batch("hold", "implement", Obj("blocker" -> fork.blocker("DIRECTED_WRITER_ACTIVE")))
      fork.prompt(sent = true)

      val status = fork.jsonStatus()

      assert(status.obj("activity").text("event") == "unknown")
      assert(status.obj("activity").contains("unavailable_reason"))
      assert(status.obj("blocker").text("code") == "DIRECTED_WRITER_ACTIVE")
      assert(status.obj("pending_effect").field("sent") == Bool(true))
      assert(fork.status().stderr.exists(_.contains("without resending")))
    }

    "distinguish validation preparation from a possible recipe launch" in repository { fork =>
      fork.prepareValidation()

      val status = fork.jsonStatus()

      assert(status.obj("pending_effect").field("launch_possible") == Bool(false))
      assert(status.obj("activity").text("process_observation") == "not launched")
      assert(status.text("next_action").contains("repeat admission"))
    }

    "keep the lock warning while the controller is rewriting its owner metadata" in repository { fork =>
      fork.prepareValidation()

      fork.withControllerLock("") {
        val before = fork.contents
        val status = fork.jsonStatus()

        assert(status.field("owner") == Null)
        assert(status.text("next_action") == "repository lock held; do not start another controller")
        assert(fork.status().stdout.exists(_.contains("repository lock held")))
        assert(fork.contents == before)
      }
      assert(fork.jsonStatus().text("next_action").contains("repeat admission"))
    }

    "show the validation charge and possible launch together, only after the writer commits" in repository { fork =>
      fork.prepareValidation()

      val during = fork.duringValidationLaunch(fork.jsonStatus())
      val after = fork.jsonStatus()

      assert(during.obj("consumption").field("validation_runs") == Num(1))
      assert(during.obj("pending_effect").field("launch_possible") == Bool(false))
      assert(after.obj("consumption").field("validation_runs") == Num(2))
      assert(after.obj("pending_effect").field("launch_possible") == Bool(true))
    }

    "refresh the launch permission and charge when validation starts and the controller releases the lock during status" in repository { fork =>
      fork.prepareValidation()

      val status = fork.withLockFile() { lock =>
        lock.acquire()
        fork.statusDuring {
          fork.authorizeValidationLaunch()
          lock.release()
        }
      }

      assert(status.obj("pending_effect").text("phase") == "launch_possible")
      assert(status.obj("pending_effect").field("launch_possible") == Bool(true))
      assert(status.obj("consumption").field("validation_runs") == Num(2))
      assert(!status.toString.contains("repeat admission"))
    }

    "show the pending validation instead of a prior review and never infer exit from a vanished process" in repository { fork =>
      fork.initialize()
      fork.batch("active", "validation", Obj("turns" -> Arr(fork.turn("accept", "succeeded"))))
      fork.validationLog("private output\n[unit] starting\n[unfinished] starting")

      val status = fork.jsonStatus()
      val activity = status.obj("activity")

      assert(activity.text("source") == "native validation" && activity.text("event") == "outcome unknown")
      assert(activity.text("last_recipe_notice") == "[unit] starting")
      assert(!activity.contains("exit_code") && !activity.toString.contains("private output"))
      assert(status.obj("pending_effect").field("launch_possible") == Bool(true))
      assert(status.field("pending_effect_started_at") == Num(123.5))
    }

    "attribute IMPLEMENT objections, retain full evidence in JSON and bound the terminal explanation" in repository { fork =>
      fork.initialize()
      val objections = Arr(Str("reason\n\u001b[31m"), Str("x" * 900), Str("third"), Str("fourth"))
      val turn = fork.turn("implement", "succeeded").add("result", Obj("status" -> Str("hold"), "blockers" -> objections))
      fork.batch("hold", "implement", Obj("turns" -> Arr(turn), "blocker" -> fork.blocker("DIRECTED_IMPLEMENT_HOLD")))

      val status = fork.jsonStatus()
      val diagnostics = fork.status().stderr

      assert(status.obj("implementation_hold").field("reported_blockers") == objections)
      assert(diagnostics.contains("IMPLEMENT reported (not independently verified):"))
      assert(diagnostics.exists(_.endsWith("[truncated]")) && !diagnostics.exists(_.contains("fourth")))
      assert(!diagnostics.exists(s => s.contains('\n') || s.contains('\u001b')))
    }

    "keep lock and retirement guidance when the blocker message is missing" in repository { fork =>
      fork.initialize()
      val details = Obj("blocker" -> Obj("code" -> Str("DIRECTED_RESULT_INCOMPLETE")))
      fork.batch("hold", "implement", details)
      val locked = fork.withControllerLock("{}")(fork.jsonStatus())
      assert(locked.text("next_action").contains("repository lock held"))
      assert(fork.status("--json").code == 2) // The ordinary hold needs a reason.
      fork.batch("retired", "done", details.add("retirement_reason", Str("replaced")), id = "retired")
      val retired = fork.jsonStatus()
      assert(retired.text("status") == "retired" && retired.text("next_action").contains("directed init"))
    }

    "show IMPLEMENT objections in both formats without a report reference" in repository { fork =>
      fork.initialize()
      val objections = Arr(Str("supply evidence"))
      val turn = fork.turn("implement", "succeeded").filterKeys(_ != "report")
        .add("result", Obj("status" -> Str("hold"), "blockers" -> objections))
      fork.batch("hold", "implement", Obj("turns" -> Arr(turn), "blocker" -> fork.blocker("DIRECTED_IMPLEMENT_HOLD")))

      val json = fork.jsonStatus()
      val human = fork.status()
      assert(json.text("status") == "hold" && json.obj("implementation_hold").field("reported_blockers") == objections)
      assert(human.code == 0 && human.stderr.exists(_.contains("supply evidence")))
      assert(!human.stderr.exists(_.startsWith("IMPLEMENT report:")))
    }

    "reject stringified recovery records before recommending another turn" in repository { fork =>
      fork.initialize()
      val prior = Obj("turn_id" -> Str("prior"))
      val cases = List(
        ("DIRECTED_RESULT_INCOMPLETE", prior.add("correction", Str("prior")), "exhausted"),
        ("DIRECTED_MODEL_UNAVAILABLE", prior.add("provider_attempt", Num(2)), "change model"))
      for (code, recovery, expected) <- cases do
        val blocker = fork.blocker(code)
        def record(value: zio.json.ast.Json, id: String): Unit =
          val turn = fork.turn("implement", "incomplete").updated("recovery" -> value, "reconciliation" -> Obj("blocker" -> blocker))
          fork.batch("hold", "implement", Obj("turns" -> Arr(turn), "blocker" -> blocker), id)
        record(recovery, code)
        assert(fork.jsonStatus().records("rejections").head.text("eligibility") == expected)

        record(Str(render(recovery)), code + "-string")
        val before = fork.contents
        val json = fork.jsonStatus()
        val human = fork.status()
        assert(json.field("exit_code") == Num(2) && !json.contains("next_action"))
        assert(human.code == 2 && human.stderr.isEmpty && human.stdout.exists(_.contains("ValueError")))
        assert(fork.contents == before)
    }

    "distinguish omitted recovery counters from malformed ones" in repository { fork =>
      fork.initialize()
      val blocker = fork.blocker("DIRECTED_MODEL_UNAVAILABLE")
      def record(id: String, recovery: Obj): Unit =
        val turn = fork.turn("implement", "incomplete").updated("recovery" -> recovery,
          "reconciliation" -> Obj("blocker" -> blocker))
        fork.batch("hold", "implement", Obj("turns" -> Arr(turn), "blocker" -> blocker), id)
      val prior = Obj("turn_id" -> Str("prior"))
      record("absent", prior)
      assert(fork.jsonStatus().records("rejections").head.field("attempt") == Num(1))
      for key <- List("provider_attempt", "clarification")
          (value, index) <- List(Str("2"), Null, Bool(true), Num(-1), Num(1.5)).zipWithIndex do
        record(key + index, prior.add(key, value))
        val json = fork.jsonStatus()
        assert(json.field("exit_code") == Num(2) && !json.contains("next_action"))
    }

    "preserve unknown eligibility without recommending a writable resume" in repository { fork =>
      fork.initialize()
      val blocker = fork.blocker("DIRECTED_RESULT_INCOMPLETE")
      val rejection = blocker.updated("grammar" -> Str("legacy-fenced"), "classification" -> Str("invalid_result"),
        "boundary" -> Str("format"), "eligibility" -> Str("unrecognized"))
      val turn = fork.turn("implement", "incomplete").add("rejection", rejection)
      fork.batch("hold", "implement", Obj("turns" -> Arr(turn), "blocker" -> blocker))
      val before = fork.contents
      val json = fork.jsonStatus()
      assert(json.records("rejections").head.text("eligibility") == "unrecognized")
      assert(json.text("next_action").contains("inspect the recorded rejection"))
      assert(!fork.status().stderr.exists(line => line.contains("writable") || line.contains("directed resume")))
      assert(fork.contents == before)
    }

    "keep provider attempts exact and never turn an exhausted clarification into an automatic retry" in repository { fork =>
      fork.initialize()
      val blocker = fork.blocker("DIRECTED_MODEL_UNAVAILABLE")
      def rejected(id: String, key: String, count: BigInt) =
        fork.turn("accept", "incomplete").updated("turn_id" -> Str(id),
          "reconciliation" -> Obj("blocker" -> blocker), "recovery" -> Obj("turn_id" -> Str("prior-" + id), key -> Num(count)))
      val counts = List(BigInt(1), BigInt(2), BigInt(Int.MaxValue), BigInt(1) << 32, BigInt(Long.MaxValue))
      val providers = counts.map(n => rejected(n.toString, "provider_attempt", n))
      val clarifications = List(BigInt(1), BigInt(2), BigInt(1) << 32).map(n => rejected("c" + n, "clarification", n))
      fork.batch("hold", "accept", Obj("turns" -> Arr((providers ++ clarifications)*), "blocker" -> blocker))
      val before = fork.contents

      val status = fork.jsonStatus()
      val (attempts, restricted) = status.records("rejections").splitAt(counts.size)
      assert(attempts.map(_.number("attempt").toBigIntegerExact) == counts.map(n => (n + 1).bigInteger))
      assert(attempts.map(_.text("eligibility")) == List("automatic", "change model", "change model", "change model", "change model"))
      assert(restricted.map(_.text("eligibility")) == List("clarify", "exhausted", "exhausted"))
      assert(!restricted.exists(_.contains("attempt")))
      assert(status.text("next_action") == "inspect evidence")
      assert(fork.status().stderr.exists(_.endsWith("| exhausted")))
      assert(fork.contents == before)
    }

    "use a saved rejection for guidance without rewriting its evidence or overriding a held lock" in repository { fork =>
      fork.initialize()
      val blocker = fork.blocker("DIRECTED_RESULT_INCOMPLETE")
      val saved = blocker.updated("grammar" -> Str("legacy-fenced"), "classification" -> Str("invalid_result"),
        "boundary" -> Str("terminal JSON"), "eligibility" -> Str("exhausted"), "extra" -> Obj("original" -> Bool(true)))
      val turn = fork.turn("accept", "incomplete").add("rejection", saved.add("eligibility", Str("clarify")))
      fork.batch("hold", "accept", Obj("turns" -> Arr(turn), "blocker" -> blocker, "rejections" -> Obj("turn" -> saved)))

      val status = fork.jsonStatus()
      assert(status.text("next_action").startsWith("No further unchanged reassessment"))
      assert(status.records("rejections").head.field("extra") == saved.field("extra"))
      assert(fork.withControllerLock("{}")(fork.jsonStatus()).text("next_action").contains("repository lock held"))
    }

    "explain the cost of a fresh judgment for a stopped legacy rejection" in repository { fork =>
      fork.initialize()
      fork.batch("hold", "accept", Obj("turns" -> Arr(fork.turn("accept", "incomplete")),
        "blocker" -> fork.blocker("DIRECTED_RESULT_INCOMPLETE")))

      val status = fork.jsonStatus()

      assert(status.records("rejections").head.text("boundary") == "terminal JSON")
      assert(status.text("next_action").contains("independent ACCEPT with shell access"))
      assert(status.text("next_action").contains("consumes model turns"))
      assert(status.text("next_action").contains("resume --run-id batch"))
    }

    "keep acceptance, checkout return and validation evidence distinct" in repository { fork =>
      fork.initialize()
      fork.acceptedPair()
      val receipt = Obj("recipe_sha256" -> Str("recipe"), "candidate_commit" -> Str("delivered"),
        "candidate_tree" -> Str("tree"), "exit_code" -> Num(1), "execution_complete" -> Bool(true))
      fork.batch("accepted", "return_checkout", Obj("last_validation" -> receipt, "final_candidate" -> Obj("commit" -> Str("delivered"))))
      fork.pending("return_checkout", Obj.empty)

      val status = fork.jsonStatus()

      assert(status.text("accepted_fork") == "delivered" && status.text("accepted_upstream") == "endpoint")
      assert(status.text("operation") == "return_checkout" && status.obj("pending_effect").text("kind") == "return_checkout")
      assert(status.field("last_validation") == receipt)
      val qualification = status.obj("validation_qualification")
      assert(qualification.text("validation_authority_sha256") == "policy")
      assert(qualification.field("exit_code") == Num(1) && qualification.field("writers_reconciled") == Bool(false))
      assert(fork.status().stdout.exists(_.contains("checkout return pending")))
    }

    "keep the original rejection, recovery outcome and stop history after final acceptance" in repository { fork =>
      fork.initialize()
      fork.acceptedAfterReassessment()

      val status = fork.jsonStatus()

      assert(status.text("status") == "accepted" && status.text("operation") == "done")
      assert(status.field("open_findings") == Num(0) && status.field("review_turns") == Num(2))
      assert(status.records("decisions").last.text("decision") == "PASS")
      val rejection = status.records("rejections").head
      assert(rejection.text("code") == "DIRECTED_ACCEPT_HOLD")
      assert(rejection.text("recovery_turn") == "retry" && rejection.text("outcome") == "succeeded")
      assert(status.field("continuation_requests") == Num(1) && status.records("stops").nonEmpty)
      assert(fork.status().stderr.exists(_.startsWith("First rejection DIRECTED_ACCEPT_HOLD")))
    }

    "give a held lock priority over retrying retirement without hiding the request" in repository { fork =>
      fork.pendingRetirement()

      fork.withControllerLock("""{"pid":123}""") {
        val status = fork.jsonStatus()

        assert(status.obj("owner").field("pid") == Num(123))
        assert(status.text("retirement_reason") == "obsolete")
        assert(status.field("pending_effect_started_at") == Num(123.5))
        assert(status.text("next_action") == "repository lock held; do not start another controller")
        assert(!status.text("detail").contains("retry"))
        assert(fork.status().stderr.contains("Next: repository lock held; do not start another controller"))
      }
    }

    "recommend only the same retirement request while retirement is pending" in repository { fork =>
      fork.pendingRetirement()

      val status = fork.jsonStatus()

      assert(status.text("retirement_reason") == "obsolete")
      assert(status.field("checkpoint_count") == Num(1))
      assert(status.field("pending_effect_started_at") == Num(123.5))
      assert(status.text("next_action") == "retry directed retire with the same run ID and reason")
    }

    "report retirement without implying acceptance or inviting resume" in repository { fork =>
      fork.initialize()
      fork.batch("retired", "done", Obj("retirement_reason" -> Str("obsolete")))

      val status = fork.jsonStatus()

      assert(status.field("checkpoint_count") == Num(1))
      assert(!status.contains("pending_effect_started_at"))
      assert(status.text("detail").contains("retired without acceptance"))
      assert(status.text("next_action").contains("directed init"))
      assert(status.text("accepted_fork") == "fork")
    }

    "recognize a Python authority with Unicode keys outside the basic multilingual plane" in repository { fork =>
      fork.initialize()
      fork.batch("accepted", "done")

      val status = fork.jsonStatus()

      assert(status.text("status") == "accepted")
      assert(status.text("destination_branch") == "delivery")
    }

    "refuse changed authority before reporting any batch as accepted" in repository { fork =>
      fork.initialize()
      fork.batch("accepted", "done")
      fork.changeAuthority()

      val result = fork.status("--json")

      assert(result.code == 3)
      assert(parse(result.stdoutText).obj("blocker").text("code") == "DIRECTED_AUTHORITY_CHANGED")
      assert(result.stderr == List("Next: reconcile the recorded evidence before resuming"))
    }
  }
