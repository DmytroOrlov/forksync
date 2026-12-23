"""Public directed commands with real Git and journal, scripted service."""
from contextlib import closing
import json
import signal
import sqlite3
import unittest
from unittest.mock import patch

from forksync.directed import controller
from forksync.directed.state import DirectedStore
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review
from tests.support.pty_capture import scrollback, terminal


PEER = {"ses_other": {"type": "running"}}


def pending(f):
    # Observe committed state at the service boundary without taking the controller lock.
    path = f.repository.path / ".git/forksync-directed/state.db"
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT intent_json FROM effects WHERE status='pending' AND kind='prompt'").fetchone()
    return json.loads(row[0]) if row else None


class PromptAdmission(unittest.TestCase):
    def start(self, f):
        f.config["runtime"]["limits"]["quiescence_seconds"] = 1
        f.config["limits"]["max_model_turns"] = 3
        f.write_config()
        self.assertEqual(f.command("init")[0], 1)
        f.native.steps.extend([lambda s: implement(s, changes={"feature.txt": b"fixed"}), readiness, review])

    def accepted(self, f, code, result):
        self.assertEqual(code, 0, result.get("blocker"))
        self.assertEqual(len(f.native.calls), 3)
        self.assertEqual(len({call["id"] for call in f.native.calls}), 3)
        self.assertEqual(result["consumption"]["turns"], 3)
        self.assertEqual(result["consumption"]["validation_runs"], 1)
        self.assertEqual(f.destination(), result["last_validation"]["candidate_commit"])

    def sweep(self, inject=None):
        with DirectedFixture(conflict=False) as f:
            self.start(f)
            samples = [[], [], []]
            first_ids = {}

            def active(**kwargs):
                intent = pending(f)
                if not intent or intent["sent"]:
                    return {}
                turn = len(f.native.calls)
                first_ids.setdefault(turn, intent["prompt"]["prompt_message_id"])
                busy = inject == (turn, len(samples[turn]))
                samples[turn].append(busy)
                return PEER if busy else {}

            def posted():
                turn = len(f.native.calls) - 1
                intent = pending(f)
                self.assertTrue(intent["sent"])
                self.assertEqual(f.native.calls[-1]["id"], first_ids[turn])
                self.assertFalse(samples[turn][-1], "sent after a negative read")
                self.assertTrue(intent["admission"]["quiescent"])
                self.assertEqual(intent["admission"]["active_sessions"], [])

            f.native.after_post = posted
            with patch.object(f.native, "active_sessions", active):
                self.accepted(f, *f.command("run"))
            self.assertEqual(sum(map(sum, samples)), int(inject is not None))
            self.assertNotIn("ses_other", f.batch()["details"]["session_history"])
            return list(map(len, samples))

    def test_transient_at_every_unsent_read_in_all_three_turns(self):
        # Discover the read positions on a clean run, including the final one.
        for turn, count in enumerate(self.sweep()):
            self.assertGreater(count, 0)
            for sample in range(count):
                with self.subTest(turn=turn, sample=sample):
                    self.sweep((turn, sample))

    def test_unsent_survives_restart_and_disappearing_peer_with_live_job(self):
        with DirectedFixture(conflict=False) as f:
            self.start(f)
            with patch.object(f.native, "active_sessions", lambda **kw: PEER if pending(f) else {}):
                code, result = f.command("run")
            self.assertEqual(code, 3)
            self.assertFalse(f.command("status")[1]["pending_effect"]["sent"])
            original = pending(f)["prompt"]
            self.assertIn("ses_other", f.batch()["details"]["admission_activity"])
            with patch.object(f.native, "running_jobs", lambda sid, **kw: [{}] if sid == "ses_other" else []):
                code, result = f.command("resume")
            self.assertEqual(code, 3)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_WRITER_ACTIVE")
            self.assertEqual(pending(f)["prompt"], original)
            self.assertFalse(pending(f)["sent"])
            self.assertFalse(f.native.calls)
            self.assertFalse(f.native.interrupts)
            self.assertEqual(f.destination(), f.f0)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.accepted(f, *f.command("resume"))
            self.assertEqual(f.native.calls[0]["id"], original["prompt_message_id"])

    def test_owned_session_wait_cannot_hide_a_peer_with_surviving_jobs(self):
        with DirectedFixture(conflict=False) as f:
            self.start(f)
            seen = []

            def active(**kwargs):
                intent = pending(f)
                if intent and not seen:
                    seen.append("active")
                    return {**PEER, intent["prompt"]["session_id"]: {"type": "running"}}
                return {}

            def jobs(sid, **kwargs):
                if sid in PEER:
                    seen.append("job")
                    return [{"status": "running"}]
                return []

            with patch.object(f.native, "active_sessions", active), patch.object(f.native, "running_jobs", jobs):
                code, result = f.command("run")
            self.assertEqual(code, 3)
            self.assertIn("job", seen)
            self.assertFalse(f.native.calls)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertEqual(f.destination(), f.f0)

    def test_unexplained_edit_during_wait_remains_protected(self):
        with DirectedFixture(conflict=False) as f:
            self.start(f)
            def active(**kwargs):
                if pending(f):
                    f.repository.write("feature.txt", b"unattributed edit")
                    f.native.active_sessions = lambda **kw: {}
                    return PEER
                return {}

            f.native.active_sessions = active
            code, result = f.command("run")
            self.assertEqual(code, 3)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_UNKNOWN_WORK")
            self.assertFalse(f.native.calls)
            self.assertFalse(pending(f)["sent"])
            self.assertEqual((f.repository.path / "feature.txt").read_bytes(), b"unattributed edit")
            self.assertEqual(f.destination(), f.f0)

    def test_lost_acknowledgement_cannot_repair_old_negative_admission(self):
        for negative in (False, True):
            with self.subTest(negative=negative), DirectedFixture(conflict=False) as f:
                self.start(f)
                f.native.ack_loss = "admitted"
                code, result = f.command("run")
                self.assertEqual(code, 3)
                self.assertTrue(result["pending_effect"]["sent"])
                self.assertEqual(result["blocker"]["code"], "FIXTURE_LOST_ACK")
                if not negative:
                    self.accepted(f, *f.command("resume"))
                    continue
                # Reconstruct the older controller's journal after its unauthorized POST.
                with controller._lock(f.repository.path) as lock, DirectedStore(lock.layout, lock=lock) as store:
                    effect = store.pending()
                    intent = effect["intent"]
                    admission = dict(intent["admission"], quiescent=False, active_sessions=list(PEER))
                    store.amend_intent(effect, dict(intent, admission=admission))
                for _ in range(2):
                    code, result = f.command("resume")
                    self.assertEqual(code, 3)
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_ADMISSION_CONFLICT")
                    self.assertIn("terminal_observation", pending(f))
                    self.assertEqual(len(f.native.calls), 1)
                    self.assertEqual(result["consumption"]["validation_runs"], 0)
                    self.assertEqual(f.destination(), f.f0)
                    self.assertEqual((f.repository.path / "feature.txt").read_bytes(), b"fixed")

    def test_completed_negative_decision_blocks_new_effects_after_restart(self):
        for operation, posts, validations in (("validation", 2, 0), ("promotion", 3, 1)):
            with self.subTest(operation=operation), DirectedFixture(conflict=False) as f:
                self.start(f)
                def stop(*args, **kwargs):
                    controller.hold("FIXTURE_STOP", "stop before dependent effect")

                with patch.object(controller.Controller, operation, stop):
                    code, result = f.command("run")
                self.assertEqual(result["blocker"]["code"], "FIXTURE_STOP")
                # Simulate upgrade with an already completed negative review.
                with controller._lock(f.repository.path) as lock, DirectedStore(lock.layout, lock=lock) as store:
                    turn = store.batch()["details"]["turns"][-1]
                    with store.transaction():
                        store.db.execute("""UPDATE effects SET intent_json =
                            json_set(intent_json, '$.admission.active_sessions', json_array('ses_other'))
                            WHERE effect_id=?""", (turn["effect_id"],))
                code, result = f.command("resume")
                self.assertEqual(code, 3)
                self.assertEqual(result["blocker"]["code"], "DIRECTED_ADMISSION_CONFLICT")
                self.assertEqual(len(f.native.calls), posts)
                self.assertEqual(result["consumption"]["validation_runs"], validations)
                self.assertEqual(f.destination(), f.f0)

    def test_transient_before_session_creation_and_during_job_drain(self):
        with DirectedFixture(conflict=False) as f:
            self.start(f)
            events = []

            def active(**kwargs):
                if not events:
                    events.append("active")
                    return PEER
                return {}

            def jobs(sid, **kwargs):
                if sid in PEER and events == ["active"]:
                    events.append("running")
                    return [{"status": "running"}]
                if sid in PEER and events == ["active", "running"]:
                    events.append("drained")
                return []

            with patch.object(f.native, "active_sessions", active), patch.object(f.native, "running_jobs", jobs):
                self.accepted(f, *f.command("run"))
            self.assertEqual(events, ["active", "running", "drained"])

    def test_interrupt_during_automatic_recheck_preserves_the_unsent_request(self):
        with DirectedFixture(conflict=False) as f:
            self.start(f)
            requested = []

            def active(**kwargs):
                intent = pending(f)
                if intent and not requested:
                    requested.append(intent["prompt"]["prompt_message_id"])
                    signal.raise_signal(signal.SIGINT)
                    return PEER
                return {}

            with terminal() as data, patch.object(f.native, "active_sessions", active):
                code, result = f.command("run")
            self.assertEqual(code, 3)
            self.assertFalse(result["pending_effect"]["sent"])
            self.assertIn("Request unsent", scrollback(data))
            self.assertNotIn("request acknowledged", scrollback(data))
            self.assertFalse(f.native.calls)
            self.assertEqual(result["consumption"]["turns"], 1)
            self.assertEqual(f.destination(), f.f0)
            self.accepted(f, *f.command("resume"))
            self.assertEqual(requested, [f.native.calls[0]["id"]])

    def test_terminal_wait_does_not_forget_a_peer_job(self):
        with DirectedFixture(conflict=False) as f:
            self.start(f)
            samples = []
            allowances = []

            def active(**kwargs):
                if f.native.calls and not samples:
                    samples.append("together")
                    return {**PEER, f.native.calls[0]["sessionID"]: {"type": "running"}}
                return {}

            def jobs(sid, **kwargs):
                if sid in PEER:
                    allowances.append(kwargs["deadline_seconds"])
                    return [{"status": "running"}]
                return []

            with patch.object(f.native, "active_sessions", active), patch.object(f.native, "running_jobs", jobs):
                code, held = f.command("run")
            self.assertEqual(code, 3)
            # A peer must not renew the owned turn’s wait window. The
            # subsequent release inventory has its own allowance.
            self.assertLess(min(allowances), 0.6)
            self.assertEqual(held["blocker"]["release"]["work"], "still running")
            self.assertEqual(held["consumption"]["validation_runs"], 0)
            self.assertEqual(len(f.native.calls), 1)
            self.assertTrue(pending(f)["sent"])
            self.assertEqual(f.destination(), f.f0)
            self.assertNotIn("ses_other", f.batch()["details"]["session_history"])
            self.assertEqual(f.native.interrupts, 0)
            self.accepted(f, *f.command("resume"))

    def test_an_idle_first_session_may_already_contain_unowned_work(self):
        with DirectedFixture(conflict=False) as f:
            self.start(f)

            def active(**kwargs):
                intent = pending(f)
                if intent and not intent["sent"]:
                    sid = intent["prompt"]["session_id"]
                    if not f.native.history[sid]:
                        f.native.history[sid].append(dict(id="msg_other", type="user", text="other work"))
                        return {sid: {"type": "running"}}
                return {}

            with patch.object(f.native, "active_sessions", active):
                for command in ("run", "resume"):
                    code, held = f.command(command)
                    self.assertEqual(code, 3)
                    self.assertEqual(held["blocker"]["code"], "AUTH_ATTRIBUTION_AMBIGUOUS")
                    self.assertFalse(pending(f)["sent"])
                    self.assertFalse(f.native.calls)
                    self.assertEqual(held["consumption"]["turns"], 1)
                    self.assertEqual(f.destination(), f.f0)
