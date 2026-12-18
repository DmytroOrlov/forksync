"""Exercise byte-bounded native message pagination over real loopback HTTP."""

import unittest
from unittest.mock import patch

from forksync.outcomes import ProtocolViolation
from forksync.runtime.native import MESSAGE_PAGE_SIZE, NativeHTTPClient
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
