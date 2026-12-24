package forksync.probe

import org.scalatest.wordspec.AnyWordSpec
import zio.json.ast.Json.*
import JournalJson.*
import StatusFixture.repository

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

    "offer explicit recovery only while the stopped measurement still matches the released checkout" in repository { fork =>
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

    "preserve the checkpoint and reserved turn after interruption before dispatch" in repository { fork =>
      fork.initialize()
      fork.batch("hold", "implement", Obj("blocker" -> fork.blocker("DIRECTED_INTERRUPTED")))
      fork.prompt(sent = false)
      val before = fork.contents

      val result = fork.status("--json")
      val status = parse(result.stdout.get)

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
      fork.initialize()
      fork.batch("active", "validation")
      fork.pending("validation", Obj("phase" -> Str("preparing")))

      val status = fork.jsonStatus()

      assert(status.obj("pending_effect").field("launch_possible") == Bool(false))
      assert(status.obj("activity").text("process_observation") == "not launched")
      assert(status.text("next_action").contains("repeat admission"))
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

    "recommend only the same retirement request while retirement is pending" in repository { fork =>
      fork.initialize()
      fork.batch("hold", "implement")
      fork.pending("retire", Obj("reason" -> Str("obsolete")))

      val status = fork.jsonStatus()

      assert(status.text("retirement_reason") == "obsolete")
      assert(status.text("next_action") == "retry directed retire with the same run ID and reason")
    }

    "report retirement without implying acceptance or inviting resume" in repository { fork =>
      fork.initialize()
      fork.batch("retired", "done", Obj("retirement_reason" -> Str("obsolete")))

      val status = fork.jsonStatus()

      assert(status.text("detail").contains("retired without acceptance"))
      assert(status.text("next_action").contains("directed init"))
      assert(status.text("accepted_fork") == "fork")
    }

    "refuse changed authority before reporting any batch as accepted" in repository { fork =>
      fork.initialize()
      fork.batch("accepted", "done")
      fork.changeAuthority()

      val result = fork.status("--json")

      assert(result.code == 3)
      assert(parse(result.stdout.get).obj("blocker").text("code") == "DIRECTED_AUTHORITY_CHANGED")
      assert(result.stderr == List("Next: reconcile the recorded evidence before resuming"))
    }
  }
