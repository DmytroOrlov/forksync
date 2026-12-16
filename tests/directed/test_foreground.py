"""Public foreground controls with isolated terminals, repositories and native processes."""

import json
import os
import pty
import select
import signal
import subprocess
import sys
import time
import unittest
from unittest.mock import Mock, patch

from forksync.directed import controller, native
from forksync.directed.state import DirectedStore
from forksync.git_engine import GitRepository
from forksync.outcomes import Hold
from tests.support.directed_fixture import DirectedFixture, implement, review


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
            self.assertFalse(f.native.calls)
            self.assertEqual(f.destination(), f.f0)

    def test_stop_at_gate_intent_and_after_actual_cas(self):
        gate = controller.Controller.evaluate_promotion_gate
        begin = DirectedStore.begin
        update = GitRepository.update_ref_cas
        for boundary in ("gate", "intent", "performed"):
            with self.subTest(boundary=boundary), DirectedFixture(conflict=False, skip=True) as f:
                self.assertEqual(f.command("init")[0], 1)
                f.native.steps.append(review)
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
                    self.assertEqual(len(f.native.calls), 1)
                    self.assertEqual(accepted["consumption"]["validation_runs"], 1)

    def test_stop_after_validation_intent_does_not_launch(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            self.assertEqual(f.command("init")[0], 1)
            begin = DirectedStore.begin

            def stop(store, batch, kind, intent):
                effect = begin(store, batch, kind, intent)
                if kind == "validation":
                    signal.raise_signal(signal.SIGINT)
                return effect

            with patch.object(DirectedStore, "begin", stop):
                code, result = f.command("run")
            self.assertEqual(code, 3, result)
            self.assertTrue(result["blocker"]["stop_requested"])
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertIsNone(result["pending_effect"])
            self.assertIsNone(result["last_validation"])
            self.assertFalse(f.native.calls)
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
                f.native.history[session] = [dict(f.native.calls[0], time={"created": now}, text="private content")]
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

    def test_missing_observation_is_not_positive_inventory(self):
        for times in ([0, 2], [0, 0, 2]):
            client = Mock(deadline_seconds=1)
            with patch.object(native.time, "monotonic", side_effect=times), \
                    patch.object(native, "observe_quiescence"), self.assertRaises(Hold) as caught:
                native.ensure_quiet(client, ["owned"], 1)
            self.assertEqual(caught.exception.code, "DIRECTED_WRITER_UNRECONCILED")
            client.running_jobs.assert_not_called()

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
