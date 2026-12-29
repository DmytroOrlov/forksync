"""Transient native observation failures do not replay an admitted prompt."""

import unittest
from unittest.mock import Mock, patch

from forksync.directed import native
from forksync.outcomes import Hold, ProtocolViolation, SecurityViolation
from tests.support.directed_fixture import DirectedFixture, readiness, review


class TransportRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.dispatch = object()
        self.result = object()
        self.runtime = {"limits": dict(quiescence_seconds=.5, request_seconds=30,
                                      max_message_pages=50, max_message_entries=10_000)}
        self.binding = dict(provider_id="provider", model_id="model", variant="max", agent="build")
        self.seconds = 0.
        self.failure = Hold("native connection failed", code="RUNTIME_HTTP_FAILED", stage="runtime")

    def clock(self):
        return self.seconds

    def sleep(self, seconds):
        self.seconds += seconds

    def observe(self, observer, *, deadline=None, interrupted=lambda: False, on_interrupt=None, read_only=False):
        with patch.object(native, "observe_turn", observer), \
                patch.object(native.time, "monotonic", self.clock), \
                patch.object(native.time, "time", self.clock), \
                patch.object(native.time, "sleep", self.sleep):
            return native.observe_directed(self.client, self.dispatch, self.binding, deadline,
                                           self.runtime, interrupted, on_interrupt, read_only=read_only)

    def assert_same_turn(self, observer):
        for call in observer.call_args_list:
            self.assertIs(call.kwargs["dispatch"], self.dispatch)
        self.client.prompt.assert_not_called()

    def test_recovers_transient_connection_failure_and_deadline(self):
        timeout = Hold("native read deadline", code="RUNTIME_HTTP_DEADLINE", stage="runtime")
        observer = Mock(side_effect=[self.failure, timeout, self.result])
        self.assertIs(self.observe(observer), self.result)
        self.assert_same_turn(observer)
        self.assertEqual(observer.call_count, 3)
        self.assertLess(self.seconds, .5)
        self.assertTrue(all(call.kwargs["strict_wait"] for call in observer.call_args_list))
        self.client.progress.assert_called()

    def test_persistent_transport_failure_stops_with_original_blocker(self):
        observer = Mock(side_effect=self.failure)
        with self.assertRaises(Hold) as caught:
            self.observe(observer)
        self.assertIs(caught.exception, self.failure)
        self.assert_same_turn(observer)
        self.assertGreater(observer.call_count, 1)
        self.assertAlmostEqual(self.seconds, .5)
        self.assertAlmostEqual(observer.call_args_list[-1].kwargs["wait_seconds"], .1)

    def test_normal_pending_poll_does_not_consume_transport_grace(self):
        pending = Hold("turn still active", code="AUTH_TERMINAL_TIMEOUT", stage="session")
        observer = Mock(side_effect=[self.failure, pending, self.failure, self.failure, self.result])
        self.assertIs(self.observe(observer), self.result)
        self.assertGreater(self.seconds, .5)
        self.assert_same_turn(observer)

    def test_active_deadline_precedes_transport_grace(self):
        def poll(*args, **kwargs):
            if kwargs.get("read_only"):
                return self.result
            raise self.failure

        observer = Mock(side_effect=poll)
        self.assertIs(self.observe(observer, deadline=.3), self.result)
        self.assertAlmostEqual(self.seconds, .3)
        self.assertTrue(observer.call_args.kwargs["read_only"])
        self.assert_same_turn(observer)
        self.assertEqual(observer.call_count, 3)

    def test_stop_during_transport_outage_uses_only_final_readback(self):
        stopped = False

        def poll(*args, **kwargs):
            nonlocal stopped
            if kwargs.get("read_only"):
                return self.result
            stopped = True
            raise self.failure

        observer = Mock(side_effect=poll)
        interrupt = Mock()
        self.assertIs(self.observe(observer, interrupted=lambda: stopped, on_interrupt=interrupt), self.result)
        self.assertEqual(observer.call_count, 2)
        self.assertTrue(observer.call_args.kwargs["read_only"])
        self.assertEqual(self.seconds, 0)
        interrupt.assert_called_once_with()
        self.assert_same_turn(observer)

    def test_other_failures_and_stopped_readback_are_not_retried(self):
        for failure, read_only in (
            (ProtocolViolation("oversized", code="RUNTIME_RESPONSE_TOO_LARGE", stage="runtime"), False),
            (SecurityViolation("identity changed", code="RUNTIME_HTTP_FAILED", stage="runtime"), False),
            (Hold("model error", code="DIRECTED_MODEL_ERROR", stage="directed"), False),
            (self.failure, True),
        ):
            with self.subTest(code=failure.code, read_only=read_only):
                observer = Mock(side_effect=failure)
                with self.assertRaises(type(failure)) as caught:
                    self.observe(observer, read_only=read_only)
                self.assertIs(caught.exception, failure)
                observer.assert_called_once()
                self.assert_same_turn(observer)

    def test_supervisor_stop_rechecks_only_transient_observations(self):
        self.client.deadline_seconds = 30
        timeout = Hold("native read deadline", code="RUNTIME_HTTP_DEADLINE", stage="runtime")
        self.client.active_sessions.side_effect = [self.failure, timeout, {}]
        with patch.object(native.time, "monotonic", self.clock), \
                patch.object(native.time, "sleep", self.sleep):
            native.observe_stop_quiescence(self.client, [], .5)
        self.assertEqual(self.client.active_sessions.call_count, 3)
        self.assertAlmostEqual(self.seconds, .4)
        self.client.interrupt.assert_not_called()
        self.client.prompt.assert_not_called()

    def test_supervisor_stop_never_retries_conflicts_or_exceeds_cleanup_window(self):
        self.client.deadline_seconds = 30
        for failure, count in ((self.failure, 3), (native.ObservedWriter("running job"), 1),
                               (SecurityViolation("identity changed", code="RUNTIME_HTTP_FAILED",
                                                  stage="runtime"), 1)):
            with self.subTest(failure=type(failure).__name__):
                self.seconds = 0.
                self.client.active_sessions.reset_mock()
                self.client.active_sessions.side_effect = failure
                with patch.object(native.time, "monotonic", self.clock), \
                        patch.object(native.time, "sleep", self.sleep), \
                        self.assertRaises(type(failure)) as caught:
                    native.observe_stop_quiescence(self.client, [], .5)
                self.assertIs(caught.exception, failure)
                self.assertEqual(self.client.active_sessions.call_count, count)
                self.assertLessEqual(self.seconds, .5)
        self.client.interrupt.assert_not_called()
        self.client.prompt.assert_not_called()

    def test_directed_run_recovers_without_new_model_prompt(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            fixture.config["runtime"]["limits"]["quiescence_seconds"] = 1
            fixture.write_config()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            original_wait = fixture.native.wait
            failures = 2

            def wait(session, **kwargs):
                nonlocal failures
                if failures:
                    failures -= 1
                    raise self.failure
                return original_wait(session, **kwargs)

            with patch.object(fixture.native, "wait", side_effect=wait):
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(failures, 0)
            self.assertEqual(len(fixture.native.calls), 2)
            self.assertEqual(len({call["id"] for call in fixture.native.calls}), 2)

