from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from forksync.outcomes import Hold, ProtocolViolation, SecurityViolation
from forksync.project_inputs import (
    ExecutableInput,
    Limits,
    NativeProfileInput,
    ProjectInputs,
)
from forksync.runtime.authority import NativeProfile, authorize_role
from forksync.runtime.native import NativeHTTPClient
from forksync.runtime.session import (
    _terminal_turn,
    compact_and_settle,
    create_session,
    dispatch_prompt,
    expected_execution_identity,
    get_verified_session,
    interrupt_and_reconcile,
    observe_quiescence,
    observe_turn,
    prepare_prompt_intent,
    prompt_and_observe,
    replace_permissions,
)
from tests.support.runtime_fixture import FakeNativeServer


ROLES = {
    "planning": "forksync-planner",
    "implementation": "forksync-implementation",
    "review": "forksync-reviewer",
}
MODEL = {"providerID": "fixture-provider", "id": "fixture-model", "variant": "xhigh"}
EXPECTED_IDENTITY = {
    "provider": "fixture-provider",
    "model": "fixture-model",
    "variant": "xhigh",
    "agent": "forksync-planner",
}


class SessionProtocolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="forksync-session-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.location = self.root / "checkout"
        self.location.mkdir()
        (self.location / "src").mkdir()
        (self.location / "src" / "a.ts").write_text("a\n", encoding="utf-8")
        (self.location / "src" / "b.ts").write_text("b\n", encoding="utf-8")
        self.manifest = self.location / "knowledge.json"
        self.manifest.write_text('{"documents":[]}', encoding="utf-8")
        self.executable = self.root / "opencode"
        self.executable.write_text("#!/bin/sh\n", encoding="utf-8")
        self.profile = NativeProfile(
            name="fixture",
            provider_id="fixture-provider",
            package="aisdk:@ai-sdk/openai-compatible",
            route="http://127.0.0.1:8100/v1",
            model_id="fixture-model",
            variant="xhigh",
            roles=ROLES,
            settings={"apiKey": "test-key", "baseURL": "http://127.0.0.1:8100/v1"},
            models={
                "fixture-model": {
                    "capabilities": {"tools": True},
                    "variants": [{"id": "xhigh"}],
                }
            },
        )
        self.inputs = ProjectInputs(
            location=self.location,
            executable=ExecutableInput(
                path=self.executable,
                sha256="a" * 64,
                version="0.0.0-dev-test",
            ),
            profile=NativeProfileInput(
                name="fixture",
                root=self.root / "native",
                provider_id="fixture-provider",
                model_id="fixture-model",
                variant="xhigh",
                route="http://127.0.0.1:8100/v1",
                roles=ROLES,
            ),
            limits=Limits(),
            knowledge_manifest=self.manifest,
        )

    def authorized(self, role: str = "planning", edit_paths=()):
        return authorize_role(
            self.profile, self.inputs, role=role, edit_paths=tuple(edit_paths)
        )

    def client(self, server: FakeNativeServer, *, deadline: float = 2.0) -> NativeHTTPClient:
        return NativeHTTPClient(
            password=server.password,
            port=server.port,
            deadline_seconds=deadline,
            max_response_bytes=2 * 1024 * 1024,
        )

    def prompt_count(self, server: FakeNativeServer) -> int:
        return sum(
            1
            for request in server.requests
            if request["method"] == "POST"
            and request["path"].endswith("/prompt")
        )

    def patch_count(self, server: FakeNativeServer) -> int:
        return sum(
            1 for request in server.requests if request["method"] == "PATCH"
        )

    def test_create_patch_readback_and_continuation_identity(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            implementation_a = self.authorized(
                "implementation", ("src/a.ts",)
            )
            implementation_b = self.authorized(
                "implementation", ("src/b.ts",)
            )
            first = create_session(client, implementation_a, location=self.location)
            self.assertEqual(first.permissions, implementation_a.permissions)
            second = replace_permissions(
                client,
                session_id=first.session_id,
                authorized=implementation_b,
                location=self.location,
            )
            self.assertEqual(second.session_id, first.session_id)
            self.assertEqual(second.agent, implementation_a.agent)
            self.assertEqual(second.model, implementation_a.model)
            self.assertEqual(second.permissions, implementation_b.permissions)
            third = get_verified_session(
                client,
                implementation_b,
                session_id=first.session_id,
                location=self.location,
            )
            self.assertEqual(third.permissions, implementation_b.permissions)
            with self.assertRaises(Hold):
                get_verified_session(
                    client,
                    implementation_a,
                    session_id=first.session_id,
                    location=self.location,
                )

    def test_replacement_allows_omitted_old_permissions(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            implementation_a = self.authorized(
                "implementation", ("src/a.ts",)
            )
            implementation_b = self.authorized(
                "implementation", ("src/b.ts",)
            )
            session = create_session(
                client, implementation_a, location=self.location
            )
            del server.sessions[session.session_id]["permissions"]
            replaced = replace_permissions(
                client,
                session_id=session.session_id,
                authorized=implementation_b,
                location=self.location,
            )
            self.assertEqual(replaced.permissions, implementation_b.permissions)

    def test_repeated_session_create_recovers_only_exact_identity(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            session_id = "ses_repeated"
            implementation_a = self.authorized(
                "implementation", ("src/a.ts",)
            )
            implementation_b = self.authorized(
                "implementation", ("src/b.ts",)
            )
            first = create_session(
                client,
                implementation_a,
                location=self.location,
                session_id=session_id,
            )
            again = create_session(
                client,
                implementation_a,
                location=self.location,
                session_id=session_id,
            )
            self.assertEqual(again.session_id, first.session_id)
            self.assertEqual(again.permissions, implementation_a.permissions)
            with self.assertRaises(Hold):
                create_session(
                    client,
                    implementation_b,
                    location=self.location,
                    session_id=session_id,
                )

    def test_prompt_attribution_uses_current_turn_and_terminal_idle(self) -> None:
        identity = {"agent": ROLES["planning"], "model": dict(MODEL)}
        with FakeNativeServer(auto_turn=True, auto_turn_identity=identity) as server:
            client = self.client(server)
            planner = self.authorized()
            session = create_session(client, planner, location=self.location)
            intent = prepare_prompt_intent(
                session_id=session.session_id,
                attempt_id="attempt_1",
                request_hash="hash_1",
            )
            observation = prompt_and_observe(
                client,
                profile=self.profile,
                inputs=self.inputs,
                authorized=planner,
                location=self.location,
                intent=intent,
                text="inspect",
                wait_seconds=5,
            )
            self.assertTrue(observation.succeeded)
            self.assertEqual(
                observation.assistant_message_ids, ("msg_assistant_fixture",)
            )
            self.assertIn("fixture reply", observation.assistant_text)
            self.assertTrue(observation.quiescence.quiescent)

    def test_prior_turn_cannot_satisfy_current_request(self) -> None:
        messages = [
            {
                "id": "msg_prior",
                "type": "user",
                "metadata": {
                    "forksync_attempt_id": "old",
                    "forksync_request_hash": "old",
                },
            },
            {
                "id": "msg_old_assistant",
                "type": "assistant",
                "agent": ROLES["planning"],
                "model": MODEL,
                "content": [],
                "finish": "stop",
                "time": {"completed": 1},
            },
            {"id": "msg_old_idle", "type": "idle", "outcome": "succeeded"},
        ]
        with self.assertRaises(Hold) as caught:
            _terminal_turn(
                messages,
                session_id="ses_fixture",
                prompt_message_id="msg_current",
                attempt_id="current",
                request_hash="current",
                expected_identity=EXPECTED_IDENTITY,
            )
        self.assertEqual(caught.exception.code, "AUTH_CURRENT_TURN_MISSING")

    def test_user_boundary_before_idle_is_ambiguous(self) -> None:
        messages = [
            {
                "id": "msg_current",
                "type": "user",
                "metadata": {
                    "forksync_attempt_id": "current",
                    "forksync_request_hash": "hash",
                },
            },
            {"id": "msg_other", "type": "user", "metadata": {}},
            {"id": "msg_idle", "type": "idle", "outcome": "succeeded"},
        ]
        with self.assertRaises(Hold) as caught:
            _terminal_turn(
                messages,
                session_id="ses_fixture",
                prompt_message_id="msg_current",
                attempt_id="current",
                request_hash="hash",
                expected_identity={},
            )
        self.assertEqual(caught.exception.code, "AUTH_ATTRIBUTION_AMBIGUOUS")

    def test_identity_mismatch_and_failed_idle_are_distinguished(self) -> None:
        messages = [
            {
                "id": "msg_current",
                "type": "user",
                "metadata": {
                    "forksync_attempt_id": "current",
                    "forksync_request_hash": "hash",
                },
            },
            {
                "id": "msg_assistant",
                "type": "assistant",
                "agent": "other",
                "model": MODEL,
                "content": [{"type": "text", "text": "x"}],
                "finish": "stop",
                "time": {"completed": 1},
            },
            {"id": "msg_idle", "type": "idle", "outcome": "succeeded"},
        ]
        with self.assertRaises(SecurityViolation):
            _terminal_turn(
                messages,
                session_id="ses_fixture",
                prompt_message_id="msg_current",
                attempt_id="current",
                request_hash="hash",
                expected_identity=EXPECTED_IDENTITY,
            )
        messages[-1]["outcome"] = "failed"
        messages[1]["agent"] = ROLES["planning"]
        outcome, _, _, _, _, text, _ = _terminal_turn(
            messages,
            session_id="ses_fixture",
            prompt_message_id="msg_current",
            attempt_id="current",
            request_hash="hash",
            expected_identity=EXPECTED_IDENTITY,
        )
        self.assertEqual(outcome, "failed")
        self.assertEqual(text, "x")

    def test_intermediate_tool_finish_is_allowed_and_tool_error_is_preserved(self) -> None:
        messages = [
            {
                "id": "msg_current",
                "type": "user",
                "metadata": {
                    "forksync_attempt_id": "current",
                    "forksync_request_hash": "hash",
                },
            },
            {
                "id": "msg_assistant",
                "type": "assistant",
                "agent": ROLES["planning"],
                "model": MODEL,
                "content": [
                    {
                        "type": "tool",
                        "id": "call_1",
                        "name": "edit",
                        "state": {
                            "status": "error",
                            "error": {"message": "denied"},
                            "input": {"path": "src/b.ts"},
                        },
                    }
                ],
                "finish": "tool-calls",
                "time": {"completed": 1},
            },
            {"id": "msg_idle", "type": "idle", "outcome": "succeeded"},
        ]
        outcome, _, _, _, tools, text, _ = _terminal_turn(
            messages,
            session_id="ses_fixture",
            prompt_message_id="msg_current",
            attempt_id="current",
            request_hash="hash",
            expected_identity=EXPECTED_IDENTITY,
        )
        self.assertEqual(outcome, "succeeded")
        self.assertEqual(text, "")
        self.assertEqual(tools[0].status, "error")
        self.assertEqual(tools[0].name, "edit")

    def test_recovered_assistant_error_is_not_a_terminal_turn_failure(self) -> None:
        user = dict(id="msg_current", type="user",
                    metadata=dict(forksync_attempt_id="current", forksync_request_hash="hash"))
        failed = dict(id="msg_failed", type="assistant", agent=ROLES["planning"],
                      model=MODEL, time={"completed": 1}, finish="error", content=[],
                      error={"type": "provider.transport", "message": "Timed out waiting for WebSocket data"})
        recovered = dict(id="msg_recovered", type="assistant", agent=ROLES["planning"],
                         model=MODEL, time={"completed": 2}, finish="stop",
                         content=[{"type": "text", "text": "recovered"}])
        idle = dict(id="msg_idle", type="idle", outcome="succeeded")

        def terminal(messages):
            return _terminal_turn(messages, session_id="ses_fixture",
                                  prompt_message_id="msg_current", attempt_id="current",
                                  request_hash="hash", expected_identity=EXPECTED_IDENTITY)

        outcome, _, assistants, _, _, report, _ = terminal([user, failed, recovered, idle])
        self.assertEqual(outcome, "succeeded")
        self.assertEqual(assistants, ("msg_failed", "msg_recovered"))
        self.assertEqual(report, "recovered")

        for messages in (
            [user, failed, idle],
            [user, recovered, failed, idle],
            [user, dict(failed, error=None), idle],
            [user, failed, recovered, dict(idle, outcome="failed")],
            [user, failed, recovered, dict(idle, outcome="interrupted")],
        ):
            with self.subTest(messages=messages):
                self.assertEqual(terminal(messages)[0], "failed")
        with self.assertRaises(SecurityViolation):
            terminal([user, failed, dict(recovered, agent="other"), idle])

    def test_messages_follow_short_pages_and_reverse_once(self) -> None:
        with FakeNativeServer(page_size=2, short_page_next=True) as server:
            client = self.client(server, deadline=5)
            session = create_session(
                client, self.authorized(), location=self.location
            )
            server.messages[session.session_id] = [
                {"id": f"msg_{index}", "type": "user"} for index in range(5)
            ]
            messages = client.messages(session.session_id, max_pages=10)
            self.assertEqual(
                [message["id"] for message in messages],
                [f"msg_{index}" for index in range(5)],
            )

    def test_repeated_cursor_is_rejected(self) -> None:
        with FakeNativeServer(page_size=2, repeated_cursor=True) as server:
            client = self.client(server, deadline=5)
            session = create_session(
                client, self.authorized(), location=self.location
            )
            server.messages[session.session_id] = [
                {"id": f"msg_{index}", "type": "user"} for index in range(5)
            ]
            with self.assertRaises(ProtocolViolation) as caught:
                client.messages(session.session_id, max_pages=10)
            self.assertEqual(caught.exception.code, "RUNTIME_RESPONSE_MALFORMED")

    def test_inbox_and_pending_approval_block_quiescence(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            session = create_session(
                client, self.authorized(), location=self.location
            )
            server.inbox_items[session.session_id] = [
                {"id": "msg_inbox", "type": "user"}
            ]
            with self.assertRaises(Hold):
                observe_quiescence(
                    client, session.session_id, deadline_seconds=0.3
                )
            server.inbox_items.clear()
            server.permission_items[session.session_id] = [{"id": "per_1"}]
            with self.assertRaises(Hold):
                observe_quiescence(
                    client, session.session_id, deadline_seconds=0.3
                )
            server.permission_items.clear()
            observation = observe_quiescence(
                client, session.session_id, deadline_seconds=1
            )
            self.assertTrue(observation.quiescent)

    def test_interrupt_acknowledgement_is_not_quiescence_proof(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            session = create_session(
                client, self.authorized(), location=self.location
            )
            server.active = {session.session_id: {"type": "running"}}
            with self.assertRaises(Hold):
                interrupt_and_reconcile(
                    client, session_id=session.session_id, wait_seconds=0.3
                )
            server.active = {}
            observation = interrupt_and_reconcile(
                client, session_id=session.session_id, wait_seconds=1
            )
            self.assertTrue(observation.acknowledged)
            self.assertFalse(observation.external_effects_reconciled)

    def test_native_compaction_settles_on_approved_model(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            session = create_session(
                client, self.authorized(), location=self.location
            )
            server.compact_model = MODEL
            observation = compact_and_settle(
                client,
                session_id=session.session_id,
                expected_model=MODEL,
                wait_seconds=2,
            )
            self.assertEqual(observation.status, "completed")
            self.assertTrue(observation.published)
            self.assertEqual(observation.model, MODEL)
            self.assertTrue(observation.quiescence.quiescent)

    def test_export_is_exposed_before_teardown(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            session = create_session(
                client, self.authorized(), location=self.location
            )
            export = client.export_session(session.session_id)
            self.assertEqual(export["info"]["id"], session.session_id)
            self.assertEqual(export["messages"], [])

    def test_dispatch_rejects_wrong_identity_activity_or_rules_without_prompt(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            planner = self.authorized()
            session = create_session(client, planner, location=self.location)
            intent = prepare_prompt_intent(
                session_id=session.session_id,
                attempt_id="attempt_admission",
                request_hash="hash_admission",
            )
            before = self.prompt_count(server)

            server.sessions[session.session_id]["model"] = {
                "providerID": "other",
                "id": "other",
                "variant": "xhigh",
            }
            with self.assertRaises(SecurityViolation):
                dispatch_prompt(
                    client,
                    profile=self.profile,
                    inputs=self.inputs,
                    authorized=planner,
                    location=self.location,
                    intent=intent,
                    text="must not dispatch",
                    admission_seconds=0.3,
                )
            self.assertEqual(self.prompt_count(server), before)

            server.sessions[session.session_id]["model"] = dict(MODEL)
            server.sessions[session.session_id]["agent"] = "other"
            with self.assertRaises(SecurityViolation):
                dispatch_prompt(
                    client,
                    profile=self.profile,
                    inputs=self.inputs,
                    authorized=planner,
                    location=self.location,
                    intent=intent,
                    text="must not dispatch",
                    admission_seconds=0.3,
                )
            self.assertEqual(self.prompt_count(server), before)

            server.sessions[session.session_id]["agent"] = ROLES["planning"]
            other_location = self.root / "other"
            other_location.mkdir()
            server.sessions[session.session_id]["location"] = {
                "directory": str(other_location)
            }
            with self.assertRaises(SecurityViolation):
                dispatch_prompt(
                    client,
                    profile=self.profile,
                    inputs=self.inputs,
                    authorized=planner,
                    location=self.location,
                    intent=intent,
                    text="must not dispatch",
                    admission_seconds=0.3,
                )
            self.assertEqual(self.prompt_count(server), before)

            server.sessions[session.session_id]["location"] = {
                "directory": str(self.location)
            }
            server.sessions[session.session_id]["permissions"] = []
            with self.assertRaises(Hold):
                dispatch_prompt(
                    client,
                    profile=self.profile,
                    inputs=self.inputs,
                    authorized=planner,
                    location=self.location,
                    intent=intent,
                    text="must not dispatch",
                    admission_seconds=0.3,
                )
            self.assertEqual(self.prompt_count(server), before)

            server.sessions[session.session_id]["permissions"] = list(
                planner.permissions
            )
            server.active = {session.session_id: {"type": "running"}}
            with self.assertRaises(Hold):
                dispatch_prompt(
                    client,
                    profile=self.profile,
                    inputs=self.inputs,
                    authorized=planner,
                    location=self.location,
                    intent=intent,
                    text="must not dispatch",
                    admission_seconds=0.3,
                )
            self.assertEqual(self.prompt_count(server), before)

    def test_permission_replacement_rejects_busy_or_wrong_session_without_patch(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            implementation_a = self.authorized(
                "implementation", ("src/a.ts",)
            )
            implementation_b = self.authorized(
                "implementation", ("src/b.ts",)
            )
            session = create_session(
                client, implementation_a, location=self.location
            )
            before = self.patch_count(server)
            server.active = {session.session_id: {"type": "running"}}
            with self.assertRaises(Hold):
                replace_permissions(
                    client,
                    session_id=session.session_id,
                    authorized=implementation_b,
                    location=self.location,
                    quiescence_seconds=0.3,
                )
            self.assertEqual(self.patch_count(server), before)

            server.active = {}
            server.sessions[session.session_id]["agent"] = "other"
            with self.assertRaises(SecurityViolation):
                replace_permissions(
                    client,
                    session_id=session.session_id,
                    authorized=implementation_b,
                    location=self.location,
                )
            self.assertEqual(self.patch_count(server), before)

    def test_lost_prompt_acknowledgement_keeps_preestablished_intent(self) -> None:
        with FakeNativeServer(drop_prompt_response=True) as server:
            client = self.client(server)
            planner = self.authorized()
            session = create_session(client, planner, location=self.location)
            intent = prepare_prompt_intent(
                session_id=session.session_id,
                prompt_message_id="msg_preestablished",
                attempt_id="attempt_lost",
                request_hash="hash_lost",
            )
            with self.assertRaises(Hold):
                dispatch_prompt(
                    client,
                    profile=self.profile,
                    inputs=self.inputs,
                    authorized=planner,
                    location=self.location,
                    intent=intent,
                    text="lost acknowledgement control",
                )
            self.assertEqual(intent.prompt_message_id, "msg_preestablished")
            self.assertEqual(intent.attempt_id, "attempt_lost")
            stored = server.messages[session.session_id][-1]
            self.assertEqual(stored["id"], intent.prompt_message_id)
            self.assertEqual(
                stored["metadata"]["forksync_attempt_id"], intent.attempt_id
            )

    def test_observation_deadlines_are_not_renewed(self) -> None:
        with FakeNativeServer() as server:
            client = self.client(server)
            planner = self.authorized()
            session = create_session(client, planner, location=self.location)
            intent = prepare_prompt_intent(
                session_id=session.session_id,
                attempt_id="attempt_deadline",
                request_hash="hash_deadline",
            )
            dispatch = dispatch_prompt(
                client,
                profile=self.profile,
                inputs=self.inputs,
                authorized=planner,
                location=self.location,
                intent=intent,
                text="no terminal idle",
            )
            started = time.monotonic()
            with self.assertRaises(Hold):
                observe_turn(
                    client,
                    dispatch=dispatch,
                    expected_identity=expected_execution_identity(planner),
                    wait_seconds=0.4,
                )
            self.assertLess(time.monotonic() - started, 2.0)

            server.active = {session.session_id: {"type": "running"}}
            started = time.monotonic()
            with self.assertRaises(Hold):
                observe_quiescence(
                    client, session.session_id, deadline_seconds=0.3
                )
            self.assertLess(time.monotonic() - started, 2.0)

    def test_compaction_deadline_is_not_renewed(self) -> None:
        with FakeNativeServer(compact_no_settle=True) as server:
            client = self.client(server)
            session = create_session(
                client, self.authorized(), location=self.location
            )
            started = time.monotonic()
            with self.assertRaises(Hold):
                compact_and_settle(
                    client,
                    session_id=session.session_id,
                    expected_model=MODEL,
                    wait_seconds=0.4,
                )
            self.assertLess(time.monotonic() - started, 2.0)


if __name__ == "__main__":
    unittest.main()
