"""Public foreground controls with isolated terminals, repositories and native processes."""

import json
import os
from pathlib import Path
import pty
import select
import signal
import subprocess
import sys
import time
import unittest
from unittest.mock import Mock, patch

from forksync.directed import controller, native
from forksync.directed.state import DirectedStore, state_directory
from forksync.git_engine import GitRepository
from forksync.outcomes import Hold
from forksync.store import RepositoryLock
from tests.support.directed_fixture import DirectedFixture, implement, quiet_telegram, readiness, review
from tests.support.pty_capture import scrollback, terminal


def foreground_case():
    """Run with stderr on an isolated controlling terminal, stdout on a pipe."""
    import fcntl
    import termios
    from forksync import cli

    fcntl.ioctl(2, termios.TIOCSCTTY, 0)
    os.tcsetpgrp(2, os.getpgrp())
    with DirectedFixture() as f:
        assert f.command("init")[0] == 1
        f.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"preserved\n"}))

        def slow_read(session, **kwargs):
            del f.native.history[session][1:]
            print("inside slow read", file=sys.stderr, flush=True)
            time.sleep(.9)
            raise Hold("poll expired", code="RUNTIME_HTTP_DEADLINE", stage="runtime")

        def stop(record, limits, sessions):
            f.stop_client(record, limits, sessions)
            assert f.native_processes[record["pid"]].poll() == 0
            print(f"child reaped {time.monotonic()}", file=sys.stderr, flush=True)

        with patch.object(f.native, "wait", slow_read), patch.object(native, "stop_client", stop):
            code = cli.main(["directed", "run", "--checkout", str(f.repository.path),
                             "--config", str(f.config_path), "--json"])
        assert len(f.native.calls) == f.native.interrupts == 1
        assert f.destination() == f.f0
        assert (f.repository.path / "feature.txt").read_bytes() == b"preserved\n"
        return code


class ForegroundTests(unittest.TestCase):
    def cancel_admission(self, f, target, exchanges, *, remote=False, terminal=True):
        """Exercise actual input and the public CLI before approving work."""
        checkout = f.repository.path
        layout = GitRepository.open(checkout).layout
        refs = f.repository.text("show-ref")
        head = f.repository.text("status", "--porcelain", "--branch")
        before = (None, None, None, None)
        if (state_directory(layout) / "state.db").exists():
            with DirectedStore(layout) as journal:
                before = (journal.batch(), journal.local_get("settings"),
                          journal.local_get("measurement"), journal.local_get("evidence"))
        profile = f.config["runtime"]["profile"]
        environment = dict(os.environ, HOME=profile["home"], OPENCODE_DB=profile["database"],
                           **{key.upper(): value for key, value in profile.items() if key.startswith("xdg_")})
        root = Path(__file__).resolve().parents[2]
        self.assertTrue({"TELEGRAM", "TELEGRAM_CHAT_ID"}.isdisjoint(environment))
        environment["PYTHONPATH"] = os.pathsep.join(
            [str(root / "src"), str(root), environment.get("PYTHONPATH", "")])
        # Keep the terminal on stdin, with stderr in a file. A full output PTY
        # must never be mistaken for a stuck controller during this test.
        harness = "import sys; from forksync.cli import main; sys.exit(main(sys.argv[1:]))"
        if terminal:
            harness = ("import fcntl, os, termios; fcntl.ioctl(0, termios.TIOCSCTTY, 0); "
                       "os.tcsetpgrp(0, os.getpgrp()); " + harness)
            master, slave = pty.openpty()
        else:
            slave, master = os.pipe()
            # An incomplete line makes redirected readline block after select.
            os.write(master, b"incomplete")
        log = f.root / "admission-stderr"
        try:
            with log.open("wb") as stderr:
                child = subprocess.Popen(
                    [sys.executable, "-B", "-c", harness, "directed", "run", "--target", target,
                     "--checkout", str(checkout), "--json"],
                    stdin=slave, stdout=subprocess.PIPE, stderr=stderr, env=environment,
                    cwd=checkout, start_new_session=True)
                os.close(slave)
                slave = None
                try:
                    for prompt, response in exchanges:
                        deadline = time.monotonic() + 15
                        while prompt not in log.read_bytes():
                            self.assertIsNone(child.poll(), log.read_bytes())
                            self.assertLess(time.monotonic(), deadline, log.read_bytes())
                            time.sleep(.01)
                        if response is not None:
                            os.write(master, response)
                    owner = RepositoryLock.read_owner_without_lock(checkout)
                    self.assertEqual(owner["pid"], child.pid)
                    start = time.monotonic()
                    if remote:
                        self.assertEqual(f.command("interrupt")[0], 0)
                    else:
                        os.write(master, b"\x03")
                    try:
                        stdout, _ = child.communicate(timeout=4)
                    except subprocess.TimeoutExpired:
                        self.fail("stop did not release the unanswered prompt: " + repr(log.read_bytes()))
                    self.assertLess(time.monotonic() - start, 4)
                    self.assertEqual(child.returncode, 3, (stdout, log.read_bytes()))
                    self.assertEqual(json.loads(stdout)["blocker"]["code"], "DIRECTED_INTERRUPTED")
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.communicate(timeout=5)
                    child.stdout.close()
        finally:
            os.close(master)
            if slave is not None:
                os.close(slave)
        self.assertIsNone(RepositoryLock.read_owner_without_lock(checkout))
        with RepositoryLock.acquire(checkout), DirectedStore(layout) as journal:
            self.assertEqual((journal.batch(), journal.local_get("settings"),
                              journal.local_get("measurement"), journal.local_get("evidence")), before)
            self.assertIsNone(journal.pending())
        self.assertEqual(f.repository.text("show-ref"), refs)
        self.assertEqual(f.repository.text("status", "--porcelain", "--branch"), head)

    def test_ctrl_c_at_executable_selection_without_enter(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.cancel_admission(f, f.endpoint, [(b"Enter its path or accept the displayed default: ", None)])

    def test_ctrl_c_at_model_selection_without_enter(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.cancel_admission(f, f.endpoint, [
                (b"Enter its path or accept the displayed default: ", os.fsencode(f.executable) + b"\n"),
                (b"OpenCode model for build and plan", None)])

    def test_stop_at_first_plan_confirmation(self):
        for remote in (False, True):
            with self.subTest(remote=remote), DirectedFixture(conflict=False, skip=True) as f:
                self.cancel_admission(f, f.endpoint, [
                    (b"Enter its path or accept the displayed default: ", os.fsencode(f.executable) + b"\n"),
                    (b"OpenCode model for build and plan", b"fixture/editor#max\n"),
                    (b"Approve this exact plan? [y/N]", None)], remote=remote)

    def test_directed_interrupt_at_incomplete_redirected_plan_approval(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.retain_settings()
            self.cancel_admission(f, f.endpoint, [(b"Approve this exact plan? [y/N]", None)],
                                  remote=True, terminal=False)

    def test_ctrl_c_at_ambiguous_base_selection(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            tree = f.repository.rev_parse("HEAD^{tree}")
            def commit(parents, message):
                args = ["commit-tree", tree]
                for parent in parents:
                    args.extend(["-p", parent])
                return f.repository.git(*args, input_bytes=message.encode()).stdout.decode().strip()
            left, right = commit([f.u0], "left"), commit([f.u0], "right")
            fork, target = commit([left, right], "fork"), commit([right, left], "target")
            f.repository.git("branch", "prepared", fork)
            f.repository.switch("prepared")
            self.cancel_admission(f, target, [(b"Enter the verified common base U0 commit: ", None)])

    def test_ctrl_c_at_repeat_plan_confirmation(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.extend([readiness, review])
            self.assertEqual(f.command("run")[0], 0)
            self.cancel_admission(f, f.target, [(b"Approve this exact plan? [y/N]", None)])

    @quiet_telegram()
    def test_ctrl_c_during_slow_read(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        unrelated = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"],
                                     stdin=subprocess.PIPE, start_new_session=True)
        self.addCleanup(unrelated.communicate, timeout=5)
        child = subprocess.Popen([sys.executable, "-B", __file__], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=slave, start_new_session=True)
        os.close(slave)
        self.addCleanup(child.stdout.close)
        output = bytearray()

        def until(marker):
            deadline = time.monotonic() + 40
            while marker not in output:
                if not select.select([master], [], [], max(0, deadline - time.monotonic()))[0]:
                    self.fail(output)
                data = os.read(master, 4096)
                self.assertTrue(data, output)
                output.extend(data)

        try:
            until(b"inside slow read")
            self.assertIn(b"Ctrl+C to stop", output)
            self.assertIn(b"IMPLEMENT", output)
            start = time.monotonic()
            os.write(master, b"\x03")
            until(b"Stopping | checking release")
            ack = time.monotonic() - start
            until(b"work stopped")
            until(b"forksync directed status --json")
            history = scrollback(output)
            self.assertLess(history.index("request acknowledged"), history.index("Stopping | checking release"))
            self.assertLess(history.index("child reaped"), history.index("HOLD | work stopped | private runtime stopped"))
            self.assertNotIn("Accepted |", history)
            elapsed = float(output.split(b"child reaped ")[1].splitlines()[0]) - start
            print(f"PTY acknowledgement {ack:.3f}s, private child reaped {elapsed:.3f}s", file=sys.stderr)
            self.assertLess(ack, .7)
            self.assertLess(elapsed, 5)
            self.assertIsNone(unrelated.poll())
            self.assertEqual(child.wait(timeout=10), 3, output)
            result = json.loads(child.stdout.read())
            self.assertEqual(result["exit_code"], 3)
            self.assertEqual(result["blocker"]["release"], {"work": "stopped", "runtime": "stopped"})
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            self.assertEqual(result["consumption"]["validation_runs"], 0)
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=5)

    def test_directed_interrupt_reaps_independent_lane_without_claiming_a_receipt(self):
        from concurrent.futures import ThreadPoolExecutor

        with DirectedFixture(conflict=False, skip=True) as f:
            marker = f.root / "lane.pid"
            f.write_profile(slow_lane=str(marker))
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(readiness)

            def send_request():
                deadline = time.monotonic() + 30
                while not marker.exists() or not marker.stat().st_size:
                    if time.monotonic() > deadline:
                        raise AssertionError("validation did not launch the lane")
                    time.sleep(.02)
                lane = int(marker.read_text())
                self.assertEqual(os.getpgid(lane), lane)
                start = time.monotonic()
                request = subprocess.run([sys.executable, "-B", "-m", "forksync", "directed", "interrupt",
                                          "--checkout", str(f.repository.path), "--json"],
                                         capture_output=True, check=True, timeout=8)
                self.assertEqual(json.loads(request.stdout)["status"], "signalled")
                return start, lane

            with ThreadPoolExecutor(max_workers=1) as sender:
                future = sender.submit(send_request)
                code, held = f.command("run")
                start, lane = future.result()
            self.assertEqual(code, 3, held)
            exit_code, end = json.loads(marker.with_suffix(".exit").read_text())
            self.assertEqual(exit_code, -signal.SIGTERM)
            self.assertTrue(native.process_group_absent(lane))
            self.assertLess(end - start, 5)
            print(f"Interrupt command launch to lane reap {end - start:.3f}s", file=sys.stderr)
            receipt = held["last_validation"]
            self.assertEqual(receipt["exit_code"], 130)
            self.assertEqual(receipt["observed_lane_groups"], [lane])
            self.assertFalse(receipt["execution_complete"])
            self.assertFalse(receipt["writers_reconciled"])
            self.assertEqual(held["blocker"]["release"]["work"], "unknown")
            self.assertTrue(held["blocker"]["stop_requested"])
            self.assertEqual(f.command("interrupt")[0], 3)
            with patch.object(controller, "execute_recipe", side_effect=AssertionError("replayed validation")):
                code, again = f.command("resume")
            self.assertEqual(code, 3, again)
            self.assertEqual(again["pending_effect"], held["pending_effect"])
            self.assertEqual(again["consumption"]["validation_runs"], 1)
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(f.destination(), f.f0)

    def test_stop_at_gate_intent_and_after_actual_cas(self):
        gate = controller.Controller.evaluate_promotion_gate
        begin = DirectedStore.begin
        update = GitRepository.update_ref_cas
        for boundary in ("gate", "intent", "performed"):
            with self.subTest(boundary=boundary), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([readiness, review])
                updates = []

                def evaluate(current):
                    result = gate(current)
                    if boundary == "gate":
                        signal.raise_signal(signal.SIGINT)
                    return result

                def persist(store, batch, kind, intent):
                    effect = begin(store, batch, kind, intent)
                    if boundary == "intent" and kind == "promotion":
                        signal.raise_signal(signal.SIGUSR1)
                    return effect

                def cas(repo, lock, ref, new, old, **kwargs):
                    result = update(repo, lock, ref, new, old, **kwargs)
                    if ref == "refs/heads/destination":
                        updates.append(new)
                        if boundary == "performed":
                            signal.raise_signal(signal.SIGINT)
                    return result

                with patch.object(GitRepository, "update_ref_cas", cas):
                    with patch.object(controller.Controller, "evaluate_promotion_gate", evaluate), \
                            patch.object(DirectedStore, "begin", persist):
                        code, held = f.command("run")
                    self.assertEqual(code, 3, held)
                    self.assertTrue(held["blocker"]["stop_requested"])
                    self.assertEqual(len(updates), int(boundary == "performed"))
                    self.assertEqual(held["accepted_fork"], f.destination())
                    if boundary != "performed":
                        self.assertEqual(f.destination(), f.f0)
                    code, accepted = f.command("resume")
                    self.assertEqual(code, 0, accepted)
                    self.assertEqual(updates, [f.destination()])
                    self.assertEqual(len(f.native.calls), 2)
                    self.assertEqual(accepted["consumption"]["validation_runs"], 1)

    def test_stop_after_validation_intent_does_not_launch(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(readiness)
            begin = DirectedStore.begin

            def stop(store, batch, kind, intent):
                effect = begin(store, batch, kind, intent)
                if kind == "validation":
                    signal.raise_signal(signal.SIGINT)
                return effect

            with terminal() as data, patch.object(DirectedStore, "begin", stop):
                code, result = f.command("run")
            self.assertEqual(code, 3, result)
            self.assertNotIn("Validation started", scrollback(data))
            self.assertTrue(result["blocker"]["stop_requested"])
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertIsNone(result["pending_effect"])
            self.assertIsNone(result["last_validation"])
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(f.destination(), f.f0)

    def test_changed_session_blocks_both_stop_requests(self):
        with DirectedFixture() as f:
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"keep\n"}))

            def stale():
                session = f.native.calls[0]["sessionID"]
                f.native.sessions[session]["id"] = "other"
                signal.raise_signal(signal.SIGINT)

            f.native.after_post = stale
            with patch.object(f.native, "request", create=True) as request:
                code, held = f.command("run")
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["release"]["work"], "unknown")
            self.assertEqual(f.native.interrupts, 0)
            request.assert_not_called()
            self.assertIsNone(next(iter(f.native_processes.values())).poll())
            self.assertEqual(held["pending_effect"]["kind"], "prompt")

    def test_redirected_stall_never_refreshes_an_old_event(self):
        from io import StringIO

        with DirectedFixture() as f:
            f.config["runtime"]["limits"]["wait_seconds"] = None
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"keep\n"}))
            wall, monotonic = time.time, time.monotonic
            now = int(wall() * 1000)
            offset = 0

            def stall(session, **kwargs):
                nonlocal offset
                message = dict(f.native.calls[0], time={"created": now}, text="private content")
                # The session-scoped native message listing may omit sessionID.
                message.pop("sessionID")
                f.native.history[session] = [message]
                offset += 20
                if offset == 60:
                    signal.raise_signal(signal.SIGINT)
                raise Hold("slow poll", code="RUNTIME_HTTP_DEADLINE", stage="runtime")

            output = StringIO()
            with patch("sys.stderr", output), patch.object(f.native, "wait", stall), \
                    patch("time.time", lambda: wall() + offset), patch("time.monotonic", lambda: monotonic() + offset):
                code, result = f.command("run")
            self.assertEqual(code, 3, result)
            lines = output.getvalue()
            self.assertNotIn("\033", lines)
            self.assertNotIn("private content", lines)
            self.assertIn("Ctrl+C to stop", lines)
            samples = [line for line in lines.splitlines() if "poll=" in line]
            self.assertEqual(len(samples), 2, samples)
            for line in samples:
                self.assertIn("waiting | last prompt observed", line)
                self.assertIn(f"last event={now / 1000}", line)
            with DirectedStore(GitRepository.open(f.repository.path).layout) as store:
                log = store.root / (result["batch_id"] + ".progress.log")
                self.assertEqual(log.stat().st_mode & 0o077, 0)
                self.assertIn(samples[-1], log.read_text())

    def test_progress_does_not_attribute_another_session_or_request(self):
        prompt = dict(session_id="ses_owned", prompt_message_id="msg_owned",
                      attempt_id="attempt", request_hash="digest")
        batch = {"authority": {"config": {"runtime": {
            "shell_action": "shell", "limits": {"request_seconds": 30,
                "max_message_pages": 50, "max_message_entries": 10000}}}}}
        client = Mock()
        for session, request in (("ses_other", "digest"), (None, "different"), (None, "digest")):
            with self.subTest(session=session, request=request):
                user = {"id": "msg_owned", "type": "user", "time": {"created": 1000},
                        "metadata": {"forksync_attempt_id": "attempt", "forksync_request_hash": request}}
                if session:
                    user["sessionID"] = session
                client.messages.return_value = [user, {"type": "assistant", "time": {"created": 2000},
                    "content": [{"type": "tool", "name": "edit", "state": {"status": "completed"}}]}]
                activity = controller._prompt_activity(batch, {"sent": True, "prompt": prompt}, client)
                if session is None and request == "digest":
                    self.assertEqual((activity["event"], activity["last_event_at"]), ("edit completed", 2))
                else:
                    self.assertEqual(activity["event"], "unknown")
                    self.assertEqual(activity["unavailable_reason"], "AUTH_CURRENT_TURN_MISSING")

    def test_missing_observation_is_not_positive_inventory(self):
        for times in ([0, 2], [0, 0, 2]):
            client = Mock(deadline_seconds=1)
            with patch.object(native.time, "monotonic", side_effect=times), \
                    patch.object(native, "observe_quiescence"), self.assertRaises(Hold) as caught:
                native.ensure_quiet(client, ["owned"], 1)
            self.assertEqual(caught.exception.code, "DIRECTED_WRITER_UNRECONCILED")
            client.running_jobs.assert_not_called()

    def test_terminal_job_waits_past_quiescence_but_respects_explicit_turn_caps(self):
        for limit in (None, "wait_seconds", "max_active_seconds"):
            with self.subTest(limit=limit), DirectedFixture() as f:
                f.config["runtime"]["limits"].update(quiescence_seconds=2, wait_seconds=None)
                if limit == "wait_seconds":
                    f.config["runtime"]["limits"][limit] = 12
                elif limit:
                    f.config["limits"][limit] = 12
                f.write_config()
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.extend([
                    lambda state: implement(state, changes={"feature.txt": b"keep\n"}),
                    readiness, review,
                ])
                wall, monotonic = time.time, time.monotonic
                elapsed = 0
                samples = 0

                def jobs(session, **kwargs):
                    nonlocal elapsed, samples
                    if len(f.native.calls) != 1 or (limit is None and samples >= 3):
                        return []
                    # The terminal response is already observable. The native
                    # shell keeps running for longer than a reconciliation window.
                    self.assertEqual(f.native.history[session][-1]["type"], "idle")
                    self.assertEqual(f.destination(), f.f0)
                    samples += 1
                    elapsed += 5
                    return [dict(id="job_owned", sessionID=session, status="running")]

                with patch.object(f.native, "running_jobs", jobs), \
                        patch("time.time", lambda: wall() + elapsed), \
                        patch("time.monotonic", lambda: monotonic() + elapsed):
                    code, result = f.command("run")
                if limit is None:
                    self.assertEqual(code, 0, result)
                    self.assertEqual(samples, 3)
                    self.assertGreater(result["consumption"]["active_seconds"], 15)
                    self.assertEqual(result["consumption"]["turns"], 3)
                    self.assertEqual(result["consumption"]["validation_runs"], 1)
                    self.assertNotEqual(f.destination(), f.f0)
                else:
                    self.assertEqual(code, 3, result)
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_WRITER_ACTIVE")
                    self.assertEqual(result["blocker"]["release"]["work"], "still running")
                    self.assertEqual(result["pending_effect"]["kind"], "prompt")
                    self.assertEqual(result["consumption"]["turns"], 1)
                    self.assertEqual(result["consumption"]["validation_runs"], 0)
                    self.assertEqual(len(f.batch()["details"]["checkpoints"]), 1)
                    self.assertEqual(f.destination(), f.f0)
                self.assertEqual(f.native.interrupts, 0)

    def test_incomplete_reply_waits_for_job_then_preserves_checkpoint(self):
        with DirectedFixture() as f:
            f.config["runtime"]["limits"].update(quiescence_seconds=0.1, wait_seconds=None)
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(lambda state: ("The test is still running; I will continue.",
                                                 {"feature.txt": b"keep\n"}))
            samples = 0

            def jobs(session, **kwargs):
                nonlocal samples
                if not f.native.calls or samples >= 2:
                    return []
                samples += 1
                self.assertEqual(f.destination(), f.f0)
                return [dict(id="job_owned", sessionID=session, status="running")]

            with patch.object(f.native, "running_jobs", jobs):
                code, result = f.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(samples, 2)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_RESULT_INCOMPLETE")
            self.assertEqual(result["blocker"]["release"]["work"], "stopped")
            self.assertIsNone(result["pending_effect"])
            self.assertEqual(len(f.batch()["details"]["checkpoints"]), 2)
            self.assertEqual((f.repository.path / "feature.txt").read_bytes(), b"keep\n")
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertEqual(f.destination(), f.f0)

    def test_unknown_inventory_after_terminal_job_still_holds(self):
        with DirectedFixture() as f:
            f.config["runtime"]["limits"].update(quiescence_seconds=2, wait_seconds=None)
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"keep\n"}))
            samples = 0

            def jobs(session, **kwargs):
                nonlocal samples
                if not f.native.calls:
                    return []
                samples += 1
                if samples == 1:
                    return [dict(id="job_owned", sessionID=session, status="running")]
                raise Hold("inventory unavailable", code="RUNTIME_HTTP_FAILED", stage="runtime")

            with patch.object(f.native, "running_jobs", jobs):
                code, result = f.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "RUNTIME_HTTP_FAILED")
            self.assertEqual(result["blocker"]["release"]["work"], "unknown")
            self.assertEqual(result["pending_effect"]["kind"], "prompt")
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(f.native.interrupts, 0)
            self.assertEqual(f.destination(), f.f0)

    def test_terminal_message_does_not_detach_a_running_job(self):
        with DirectedFixture() as f:
            f.config["runtime"]["limits"]["quiescence_seconds"] = 5
            f.write_config()
            self.assertEqual(f.command("init")[0], 1)
            f.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"keep\n"}))
            reads = []

            def jobs(session, **kwargs):
                if not f.native.calls:
                    return []
                reads.append(time.monotonic())
                if len(reads) == 2:
                    signal.raise_signal(signal.SIGINT)
                return [dict(id="job_owned", sessionID=session, status="running")]

            with patch.object(f.native, "running_jobs", jobs), \
                    patch.object(f.native, "request", return_value=(204, None), create=True) as request:
                code, held = f.command("run")
            self.assertEqual(code, 3, held)
            self.assertGreaterEqual(reads[1] - reads[0], .45)
            self.assertEqual(f.native.interrupts, 1)
            request.assert_called_once()
            self.assertEqual(held["blocker"]["release"]["work"], "still running")
            self.assertEqual(held["pending_effect"]["kind"], "prompt")
            self.assertEqual(len(f.native.calls), 1)
            self.assertEqual(f.destination(), f.f0)

    def test_stop_after_terminal_idle_waits_for_actual_job_exit_on_run_and_resume(self):
        for recovering in (False, True):
            with self.subTest(resume=recovering), DirectedFixture() as f:
                f.config["runtime"]["limits"].update(quiescence_seconds=2, wait_seconds=None)
                f.write_config()
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"keep\n"}))
                stopping = not recovering
                cancelled = False
                after_cancel = 0
                sent_signal = False
                pty_checks = 0
                verify_writers = native.verify_runtime_writers

                def writers(record, **kwargs):
                    nonlocal pty_checks
                    if after_cancel >= 3:
                        pty_checks += 1
                        if pty_checks == 1:
                            raise native.ObservedWriter("the verified native PTY has live descendants")
                    return verify_writers(record, **kwargs)

                def jobs(session, **kwargs):
                    nonlocal sent_signal, after_cancel
                    if not f.native.calls:
                        return []
                    self.assertEqual(f.native.history[session][-1]["type"], "idle")
                    self.assertEqual(f.destination(), f.f0)
                    if cancelled:
                        after_cancel += 1
                        if after_cancel >= 3:
                            return []
                    elif stopping and not sent_signal:
                        sent_signal = True
                        signal.raise_signal(signal.SIGINT)
                    return [dict(kind="shell", id="sh_owned", sessionID=session, status="running")]

                def cancel(method, path, **kwargs):
                    nonlocal cancelled
                    self.assertEqual((method, path), ("POST", "/api/experimental/job/sh_owned/cancel"))
                    cancelled = True
                    if recovering:
                        raise Hold("cancel response lost", code="RUNTIME_HTTP_DEADLINE", stage="runtime")
                    return 204, None

                with patch.object(f.native, "running_jobs", jobs), \
                        patch.object(native, "verify_runtime_writers", writers), \
                        patch.object(f.native, "request", side_effect=cancel, create=True) as request:
                    if recovering:
                        # Model the HOLD left by the previous controller: the
                        # exact acknowledged prompt survives with a live job.
                        require_quiet = controller.Controller.require_quiet

                        def old_gate(current, **kwargs):
                            kwargs["wait_for_writers"] = False
                            return require_quiet(current, **kwargs)

                        with patch.object(controller.Controller, "require_quiet", old_gate):
                            code, first = f.command("run")
                        self.assertEqual(code, 3, first)
                        self.assertEqual(first["blocker"]["release"]["work"], "still running")
                        request.assert_not_called()
                        stopping = True
                    code, held = f.command("resume" if recovering else "run")

                self.assertEqual(code, 3, held)
                self.assertTrue(held["blocker"]["stop_requested"])
                self.assertEqual(held["blocker"]["release"], dict(work="stopped", runtime="stopped"))
                self.assertGreaterEqual(after_cancel, 3)
                self.assertGreaterEqual(pty_checks, 2)
                self.assertEqual(f.native.interrupts, 1)
                request.assert_called_once()
                self.assertEqual(len(f.native.calls), 1)
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertEqual((f.repository.path / "feature.txt").read_bytes(), b"keep\n")
                self.assertEqual(f.destination(), f.f0)
                if recovering:
                    self.assertEqual(held["pending_effect"], first["pending_effect"])

    def test_resume_finishes_persisted_stop_without_replaying_cancellation(self):
        for inventory_failed in (False, True):
            with self.subTest(inventory_failed=inventory_failed), DirectedFixture() as f:
                f.config["runtime"]["limits"].update(quiescence_seconds=0.1, wait_seconds=None)
                f.write_config()
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"keep\n"}))
                recovering = False
                cancelled = []

                def stop():
                    signal.raise_signal(signal.SIGINT)

                def jobs(session, **kwargs):
                    if not f.native.calls:
                        return []
                    if inventory_failed and not recovering:
                        raise Hold("inventory unavailable", code="RUNTIME_HTTP_DEADLINE", stage="runtime")
                    if recovering and cancelled:
                        return []
                    return [dict(kind="shell", id="sh_owned", sessionID=session, status="running")]

                def cancel(method, path, **kwargs):
                    cancelled.append(path)
                    return 204, None

                f.native.after_post = stop
                with patch.object(f.native, "running_jobs", jobs), \
                        patch.object(f.native, "request", side_effect=cancel, create=True) as request:
                    code, first = f.command("run")
                    self.assertEqual(code, 3, first)
                    self.assertEqual(first["pending_effect"]["kind"], "prompt")
                    self.assertEqual(request.call_count, 0 if inventory_failed else 1)
                    recovering = True
                    code, held = f.command("resume")
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_INTERRUPTED")
                self.assertEqual(held["blocker"]["release"], dict(work="stopped", runtime="stopped"))
                self.assertEqual(held["pending_effect"], first["pending_effect"])
                request.assert_called_once()
                self.assertEqual(f.native.interrupts, 1)
                self.assertEqual(len(f.native.calls), 1)
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertEqual(f.destination(), f.f0)

    def test_remaining_job_is_never_cancelled_twice(self):
        for case in ("204", "lost", "changed", "missing", "drained"):
            with self.subTest(case=case), DirectedFixture() as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"keep\n"}))
                inventory = []
                queries = []

                def stop():
                    session = f.native.calls[0]["sessionID"]
                    f.native.sessions["ses_child"] = dict(id="ses_child", parentID=session)
                    inventory.append(dict(id="job/a", sessionID="ses_child", status="running"))
                    signal.raise_signal(signal.SIGINT)

                def jobs(root, **kwargs):
                    if not inventory:
                        return []
                    self.assertEqual(root, f.native.calls[0]["sessionID"])
                    queries.append(root)
                    if case == "missing":
                        raise Hold("inventory unavailable", code="RUNTIME_HTTP_DEADLINE", stage="runtime")
                    if case == "changed" and len(queries) > 1:
                        return [dict(inventory[0], sessionID="other")]
                    return inventory.copy()

                def cancel(method, path, *, allowed, deadline_seconds):
                    self.assertEqual((method, path, allowed), ("POST", "/api/experimental/job/job%2Fa/cancel", (204,)))
                    signal.raise_signal(signal.SIGUSR1)
                    if case == "lost":
                        raise Hold("lost response", code="RUNTIME_HTTP_DEADLINE", stage="runtime")
                    if case == "drained":
                        inventory.clear()
                    return 204, None

                f.native.after_post = stop
                with patch.object(f.native, "running_jobs", jobs), \
                        patch.object(f.native, "request", side_effect=cancel, create=True) as request:
                    code, held = f.command("run")
                    self.assertEqual(code, 3, held)
                    release = held["blocker"]["release"]
                    if case == "drained":
                        self.assertEqual(release, dict(work="stopped", runtime="stopped"))
                        self.assertEqual(len(f.batch()["details"]["checkpoints"]), 2)
                        self.assertEqual((f.repository.path / "feature.txt").read_bytes(), b"keep\n")
                    else:
                        self.assertEqual(release["work"], "unknown" if case == "missing" else "still running")
                        self.assertEqual(held["pending_effect"]["kind"], "prompt")
                        with DirectedStore(GitRepository.open(f.repository.path).layout) as store:
                            attempted = store.pending()["intent"]["stop"]["jobs"]
                            if case == "204":
                                self.assertEqual(attempted["job/a"]["http_status"], 204)
                            elif case == "lost":
                                self.assertNotIn("http_status", attempted["job/a"])
                        self.assertEqual(f.command("resume")[0], 3)
                        self.assertEqual(len(f.batch()["details"]["checkpoints"]), 1)
                    self.assertEqual(request.call_count, int(case not in ("missing", "changed")))
                    self.assertEqual(len(f.native.calls), 1)
                    self.assertEqual(f.native.interrupts, 1)
                    self.assertEqual(held["consumption"]["validation_runs"], 0)
                    self.assertEqual(f.destination(), f.f0)


if __name__ == "__main__":
    sys.exit(foreground_case())
