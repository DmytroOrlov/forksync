"""Exercise byte-bounded native message pagination over real loopback HTTP."""

import time
import unittest
from unittest.mock import patch

from forksync.directed import native
from forksync.directed.state import digest
from forksync.outcomes import Hold, ProtocolViolation, SecurityViolation
from forksync.runtime.native import MESSAGE_PAGE_SIZE, NativeHTTPClient
from forksync.runtime.session import PromptDispatch, Quiescence, SessionIdentity, verify_export
from tests.support.directed_fixture import DirectedFixture, readiness, review
from tests.support.runtime_fixture import FakeNativeServer


class NativeMessagePagingTests(unittest.TestCase):
    def client(self, server, bound=4096):
        return NativeHTTPClient(
            password=server.password, port=server.port,
            deadline_seconds=10, max_response_bytes=bound,
        )

    def test_first_page_overflow_preserves_every_message_and_order(self):
        with FakeNativeServer() as server:
            messages = [{"id": f"msg_{n}", "text": "x" * 800} for n in range(12)]
            server.messages["ses_test"] = messages
            with patch.object(server, "_message_page", wraps=server._message_page) as page:
                self.assertEqual(self.client(server).messages("ses_test"), messages)
                reads = [call.kwargs for call in page.call_args_list]
            self.assertEqual(reads[0]["limit"], MESSAGE_PAGE_SIZE)
            first_page = [read for read in reads if read["anchor"] is None]
            reduced = first_page[-1]["limit"]
            self.assertLess(reduced, MESSAGE_PAGE_SIZE)
            following = [read for read in reads if read["anchor"] is not None]
            self.assertTrue(following)
            self.assertTrue(all(read["limit"] == reduced for read in following))

    def test_later_page_overflow_retries_the_same_cursor(self):
        with FakeNativeServer() as server:
            large = [{"id": f"msg_large_{n}", "text": "x" * 2000} for n in range(8)]
            small = [{"id": f"msg_small_{n}"} for n in range(MESSAGE_PAGE_SIZE)]
            messages = large + small
            server.messages["ses_test"] = messages
            with patch.object(server, "_message_page", wraps=server._message_page) as page:
                self.assertEqual(self.client(server, bound=8192).messages("ses_test"), messages)
                reads = [call.kwargs for call in page.call_args_list]
            anchor = small[0]["id"]
            self.assertEqual(reads[1]["anchor"], anchor)
            self.assertEqual(reads[1]["limit"], MESSAGE_PAGE_SIZE)
            self.assertTrue(any(
                read["anchor"] == anchor and read["limit"] < MESSAGE_PAGE_SIZE
                for read in reads
            ))

    def test_single_oversized_message_stops_at_the_byte_bound(self):
        with FakeNativeServer() as server:
            server.messages["ses_test"] = [{"id": "msg_large", "text": "x" * 8192}]
            with patch.object(server, "_message_page", wraps=server._message_page) as page:
                with self.assertRaises(ProtocolViolation) as error:
                    self.client(server).messages("ses_test")
                self.assertEqual(page.call_args.kwargs["limit"], 1)
            self.assertEqual(error.exception.code, "RUNTIME_RESPONSE_TOO_LARGE")
            self.assertIn("GET /api/session/ses_test/message: read ", str(error.exception))
            self.assertIn("(limit 4096)", str(error.exception))
            self.assertNotIn("?limit=", str(error.exception))

    def test_other_protocol_errors_are_not_retried(self):
        with FakeNativeServer(malformed_json=True) as server:
            with self.assertRaises(ProtocolViolation) as error:
                self.client(server).messages("ses_test")
            self.assertNotEqual(error.exception.code, "RUNTIME_RESPONSE_TOO_LARGE")
            self.assertEqual(len(server.requests), 1)

    def test_shrunk_page_still_counts_against_aggregate_bounds(self):
        with FakeNativeServer() as server:
            server.messages["ses_test"] = [
                {"id": f"msg_{n}", "text": "x" * 800} for n in range(12)]
            for bounds in ({"max_pages": 1}, {"max_entries": 1}):
                with self.subTest(bounds=bounds), self.assertRaises(ProtocolViolation) as error:
                    self.client(server).messages("ses_test", **bounds)
                self.assertEqual(error.exception.code, "RUNTIME_RESPONSE_TOO_LARGE")
                self.assertIn("bounded", str(error.exception))

    binding = dict(provider_id="provider", model_id="model", variant="max", agent="build")

    def admitted_turn(self, server, *, preceding=(), assistants=1):
        session_id = "ses_test"
        request_hash = digest(b"current prompt")
        user = dict(id="msg_current", type="user", sessionID=session_id, text="current prompt",
                    metadata=dict(forksync_attempt_id="current", forksync_request_hash=request_hash))
        replies = [
            dict(id=f"msg_reply_{index}", type="assistant", agent=self.binding["agent"],
                 model=native.model(self.binding), time={"completed": 1}, finish="stop",
                 content=[{"type": "text", "text": f"reply {index}"}])
            for index in range(assistants)
        ]
        turn = [user, *replies, dict(id="msg_idle", type="idle", outcome="succeeded")]
        session = SessionIdentity(session_id, self.binding["agent"], native.model(self.binding), "/", ())
        dispatch = PromptDispatch(session_id, user["id"], "current", request_hash,
                                  session, Quiescence((), 0, 0), user)
        server.sessions[session_id] = {"id": session_id}
        server.messages[session_id] = [*preceding, *turn]
        return dispatch, turn

    def observe(self, client, dispatch, *, read_only=True, max_pages=2, max_entries=400):
        runtime = {"limits": dict(quiescence_seconds=5, request_seconds=5,
                                  max_message_pages=max_pages, max_message_entries=max_entries)}
        return native.observe_directed(client, dispatch, self.binding, time.time() + 5,
                                       runtime, lambda: False, read_only=read_only,
                                       verify_full_export_afterward=True)

    def test_observe_current_turn_across_pages_without_traversing_older_history(self):
        earlier = [dict(id=f"msg_older_{index}", type="user") for index in range(900)]
        with FakeNativeServer() as server:
            dispatch, turn = self.admitted_turn(server, preceding=earlier, assistants=250)
            client = self.client(server, bound=2 * 1024 * 1024)
            # The entire history cannot fit inside the configured pagination bounds.
            with self.assertRaises(ProtocolViolation) as error:
                client.messages(dispatch.session_id, max_pages=2, max_entries=400)
            self.assertEqual(error.exception.code, "RUNTIME_RESPONSE_TOO_LARGE")
            for read_only in (False, True):
                with self.subTest(read_only=read_only):
                    with patch.object(server, "_message_page", wraps=server._message_page) as page:
                        observation = self.observe(client, dispatch, read_only=read_only)
                    self.assertEqual(page.call_count, 2)
                    self.assertEqual(observation.assistant_message_ids,
                                     tuple(message["id"] for message in turn[1:-1]))
                    self.assertTrue(observation.succeeded)
                    # Verification and retention still use the whole export, including older messages.
                    exported = client.export_session(dispatch.session_id)
                    self.assertEqual(exported["messages"], earlier + turn)
                    verify_export(exported, observation)
            self.assertFalse(any(request["path"].endswith("/prompt") for request in server.requests))

    def test_missing_prompt_cannot_claim_an_earlier_idle_or_exhausted_scan(self):
        with FakeNativeServer() as server:
            dispatch, turn = self.admitted_turn(server)
            client = self.client(server, bound=2 * 1024 * 1024)
            older = dict(turn[0], id="msg_prior", metadata=dict(
                forksync_attempt_id="prior", forksync_request_hash="prior"))
            server.messages[dispatch.session_id] = [older, *turn[1:]]
            with self.assertRaises(Hold) as error:
                self.observe(client, dispatch)
            self.assertEqual(error.exception.code, "DIRECTED_TURN_UNRESOLVED")
            server.messages[dispatch.session_id][:0] = [
                dict(id=f"msg_old_{index}", type="user") for index in range(900)]
            with self.assertRaises(ProtocolViolation) as error:
                self.observe(client, dispatch)
            self.assertEqual(error.exception.code, "RUNTIME_RESPONSE_TOO_LARGE")

    def test_conflicting_correlation_and_user_boundary_are_rejected(self):
        with FakeNativeServer() as server:
            dispatch, turn = self.admitted_turn(server)
            client = self.client(server, bound=2 * 1024 * 1024)
            turn[0]["metadata"]["forksync_request_hash"] = "other"
            with self.assertRaises(SecurityViolation) as error:
                self.observe(client, dispatch)
            self.assertEqual(error.exception.code, "AUTH_CURRENT_TURN_MISSING")
            turn[0]["metadata"]["forksync_request_hash"] = dispatch.request_hash
            server.messages[dispatch.session_id].insert(-1, dict(id="msg_other", type="user"))
            with self.assertRaises(Hold) as error:
                self.observe(client, dispatch)
            self.assertEqual(error.exception.code, "AUTH_ATTRIBUTION_AMBIGUOUS")

    def test_full_export_still_rejects_older_conflicting_correlation(self):
        with FakeNativeServer() as server:
            earlier = [dict(id=f"msg_old_{index}", type="user") for index in range(900)]
            dispatch, turn = self.admitted_turn(server, preceding=earlier)
            # A contradictory use of the attempt identity is outside the bounded scan.
            earlier[0]["metadata"] = dict(turn[0]["metadata"])
            client = self.client(server, bound=2 * 1024 * 1024)
            observation = self.observe(client, dispatch)
            self.assertTrue(observation.succeeded)
            with self.assertRaises(SecurityViolation) as error:
                verify_export(client.export_session(dispatch.session_id), observation)
            self.assertEqual(error.exception.code, "AUTH_CURRENT_TURN_MISSING")
            # Even an exact duplicated prompt with its own successful older
            # terminal records cannot satisfy verification of the new turn.
            server.messages[dispatch.session_id][:3] = [
                dict(turn[0]), dict(turn[1], id="msg_old_reply"), dict(turn[2], id="msg_old_idle")]
            with self.assertRaises(Hold) as error:
                verify_export(client.export_session(dispatch.session_id), observation)
            self.assertEqual(error.exception.code, "AUTH_ATTRIBUTION_AMBIGUOUS")

    def test_current_turn_itself_still_has_to_fit_the_bounds(self):
        with FakeNativeServer() as server:
            dispatch, _ = self.admitted_turn(server, assistants=410)
            client = self.client(server, bound=2 * 1024 * 1024)
            with self.assertRaises(ProtocolViolation) as error:
                self.observe(client, dispatch)
            self.assertEqual(error.exception.code, "RUNTIME_RESPONSE_TOO_LARGE")

    def test_directed_controller_uses_prompt_boundary_but_never_skips_export_gate(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.extend([readiness, review])
            original = fixture.native.export_session

            def contradictory_export(session_id):
                exported = original(session_id)
                old = dict(exported["messages"][0], id="msg_older_conflicting")
                return dict(exported, messages=[old, *exported["messages"]])

            with (patch.object(fixture.native, "messages", wraps=fixture.native.messages) as messages,
                  patch.object(fixture.native, "export_session", side_effect=contradictory_export)):
                code, result = fixture.command("run")
            self.assertEqual(code, 3, result)
            self.assertEqual(result["blocker"]["code"], "AUTH_ATTRIBUTION_AMBIGUOUS")
            prompt = fixture.native.calls[0]["id"]
            self.assertTrue(any(call.kwargs.get("through_message_id") == prompt
                                for call in messages.call_args_list))
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertEqual(result["consumption"]["validation_runs"], 0)
            self.assertEqual(len(fixture.native.calls), 1)
