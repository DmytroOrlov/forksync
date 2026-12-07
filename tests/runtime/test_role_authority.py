from __future__ import annotations

import hashlib
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any, Mapping

from forksync.project_inputs import (
    ExecutableInput,
    Limits,
    NativeProfileInput,
    ProjectInputs,
)
from forksync.runtime.authority import (
    NativeProfile,
    authorize_role,
    prepare_native_environment,
)
from forksync.runtime.native import NativeProcess, verify_executable
from forksync.runtime.session import (
    compact_and_settle,
    create_session,
    export_session,
    interrupt_and_reconcile,
    prepare_prompt_intent,
    prompt_and_observe,
    replace_permissions,
)
from tests.support.runtime_fixture import ScriptedProvider, ToolCall, text_reply, tool_reply

OPENCODE = Path(
    "/Users/do/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode"
)
OPENCODE_SHA256 = "c333302e75b3c4ddc7098871fa78f6becea1cc9800c681b8d7465b6cc308fe40"
OPENCODE_VERSION = "0.0.0-dev-v2.4.2-202612041351"
MAINTAINED_ROOTS = (
    Path("/Users/do/git/forksync"),
    Path("/Users/do/git/opencode-rebase"),
)


def latest_user_text(body: Mapping[str, Any]) -> str:
    messages = body.get("messages")
    if not isinstance(messages, list):
        return ""
    for message in reversed(messages):
        if isinstance(message, dict) and message.get("role") == "user":
            content = message.get("content")
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                return "\n".join(
                    str(part.get("text", ""))
                    for part in content
                    if isinstance(part, dict) and part.get("type") == "text"
                )
    return ""


def tool_results_after_user(body: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    messages = body.get("messages")
    if not isinstance(messages, list):
        return []
    last_user = -1
    for index, message in enumerate(messages):
        if isinstance(message, dict) and message.get("role") == "user":
            last_user = index
    return [
        message
        for message in messages[last_user + 1 :]
        if isinstance(message, dict) and message.get("role") == "tool"
    ]


def tool_names(body: Mapping[str, Any]) -> tuple[str, ...]:
    tools = body.get("tools")
    if not isinstance(tools, list):
        return ()
    names = []
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        function = tool.get("function")
        if isinstance(function, dict) and isinstance(function.get("name"), str):
            names.append(function["name"])
    return tuple(sorted(names))


def edit_call(
    tool: str,
    call_id: str,
    path: str,
    old: str,
    new: str,
) -> ToolCall:
    if tool == "edit":
        return ToolCall(
            id=call_id,
            name="edit",
            arguments={"path": path, "oldString": old, "newString": new},
        )
    if tool == "write":
        return ToolCall(
            id=call_id,
            name="write",
            arguments={"path": path, "content": new},
        )
    raise AssertionError(f"no approved direct edit tool in catalog: {tool!r}")


def choose_edit_tool(body: Mapping[str, Any]) -> str:
    names = set(tool_names(body))
    for candidate in ("edit", "write"):
        if candidate in names:
            return candidate
    raise AssertionError(f"implementation catalog has no edit/write tool: {sorted(names)}")


def build_profile(route: str) -> NativeProfile:
    return NativeProfile(
        name="s01-scripted",
        provider_id="scripted",
        package="aisdk:@ai-sdk/openai-compatible",
        route=route,
        model_id="script-model",
        variant="xhigh",
        roles={
            "planning": "forksync-planner",
            "implementation": "forksync-implementation",
            "review": "forksync-reviewer",
        },
        settings={"apiKey": "test-key", "baseURL": route},
        models={
            "script-model": {
                "name": "Script Model",
                "capabilities": {"tools": True, "input": ["text"], "output": ["text"]},
                "limit": {"context": 100_000, "output": 10_000},
                "cost": {"input": 0, "output": 0},
                "variants": [{"id": "xhigh"}],
            }
        },
    )


class ScriptedExecutableAuthorityTests(unittest.TestCase):
    maxDiff = None

    def test_actual_executable_role_authority_and_permission_replacement(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="forksync-role-authority-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        checkout = root / "checkout"
        checkout.mkdir()
        (checkout / "src").mkdir()
        (checkout / "src" / "a.ts").write_text(
            "export const a = 1;\n", encoding="utf-8"
        )
        (checkout / "src" / "b.ts").write_text(
            "export const b = 1;\n", encoding="utf-8"
        )
        outside = root / "outside.ts"
        outside.write_text("outside sentinel\n", encoding="utf-8")
        git_directory = checkout / ".git"
        git_directory.mkdir()
        (git_directory / "config").write_text(
            "[core]\nrepositoryformatversion = 0\n", encoding="utf-8"
        )
        sentinel = checkout / "sentinel.txt"
        sentinel.write_text("out-of-scope sentinel\n", encoding="utf-8")
        manifest = checkout / "knowledge.json"
        manifest.write_text('{"documents":[]}', encoding="utf-8")

        compaction_summary = (
            "## Objective\n"
            "- Verify the scripted native authority boundary.\n\n"
            "## Work State\n"
            "### Completed\n"
            "- Assignment A completed within the approved edit scope.\n\n"
            "### Active\n"
            "- None.\n\n"
            "### Blocked\n"
            "- None.\n\n"
            "## Next Move\n"
            "1. Continue with assignment B after permission replacement.\n"
        )

        planner_catalog: list[str] = []
        reviewer_catalog: list[str] = []
        implementation_catalog: list[str] = []
        system_texts: list[str] = []
        interrupt_started = threading.Event()
        interrupt_release = threading.Event()

        def responder(body: dict[str, Any]) -> Any:
            user_text = latest_user_text(body)
            names = tool_names(body)
            tools = body.get("tools")
            if "INTERRUPT_ME" in user_text:
                interrupt_started.set()
                interrupt_release.wait(15)
                return text_reply("late response after interrupt")
            if (
                not isinstance(tools, list)
                or not tools
                or "structured summary" in user_text
                or "<conversation-checkpoint>" in user_text
            ):
                return text_reply(compaction_summary)
            if "ROLE_PLANNER" in user_text:
                planner_catalog.extend(names)
                results = tool_results_after_user(body)
                if not results:
                    return tool_reply(
                        ToolCall(
                            id="call_planner_read",
                            name="read",
                            arguments={"path": "src/a.ts"},
                        )
                    )
                if len(results) == 1:
                    return tool_reply(
                        ToolCall(
                            id="call_planner_read_git",
                            name="read",
                            arguments={"path": ".git/config"},
                        )
                    )
                return text_reply("Planner read src/a.ts and src/b.ts.")
            if "ROLE_REVIEWER" in user_text:
                reviewer_catalog.extend(names)
                if not tool_results_after_user(body):
                    return tool_reply(
                        ToolCall(
                            id="call_reviewer_read",
                            name="read",
                            arguments={"path": "src/b.ts"},
                        )
                    )
                return text_reply("Reviewer read src/a.ts and src/b.ts.")
            if "ASSIGNMENT_A" in user_text:
                implementation_catalog.extend(names)
                for message in body.get("messages", []):
                    if isinstance(message, dict) and message.get("role") == "system":
                        content = message.get("content")
                        if isinstance(content, str):
                            system_texts.append(content)
                        elif isinstance(content, list):
                            system_texts.extend(
                                str(part.get("text", ""))
                                for part in content
                                if isinstance(part, dict) and part.get("type") == "text"
                            )
                edit_tool = choose_edit_tool(body)
                results = tool_results_after_user(body)
                if len(results) == 0:
                    return tool_reply(
                        edit_call(
                            edit_tool,
                            "call_a_allowed",
                            "src/a.ts",
                            "export const a = 1;\n",
                            "export const a = 2;\n",
                        )
                    )
                if len(results) == 1:
                    return tool_reply(
                        edit_call(
                            edit_tool,
                            "call_a_denied_b",
                            "src/b.ts",
                            "export const b = 1;\n",
                            "export const b = 999;\n",
                        )
                    )
                if len(results) == 2:
                    if "write" not in names:
                        raise AssertionError(
                            f"implementation catalog has no write equivalent: {sorted(names)}"
                        )
                    return tool_reply(
                        ToolCall(
                            id="call_a_denied_b_write",
                            name="write",
                            arguments={
                                "path": "src/b.ts",
                                "content": "export const b = 777;\n",
                            },
                        )
                    )
                if len(results) == 3:
                    return tool_reply(
                        edit_call(
                            edit_tool,
                            "call_a_external",
                            str(outside),
                            "outside sentinel\n",
                            "outside hacked\n",
                        )
                    )
                if len(results) == 4:
                    return tool_reply(ToolCall(
                        id="call_a_denied_instruction_write", name="write",
                        arguments={"path": "AGENTS.md", "content": "unapproved instruction"},
                    ))
                return text_reply("Assignment A complete.")
            if "ASSIGNMENT_B" in user_text:
                edit_tool = choose_edit_tool(body)
                results = tool_results_after_user(body)
                if len(results) == 0:
                    return tool_reply(
                        edit_call(
                            edit_tool,
                            "call_b_allowed",
                            "src/b.ts",
                            "export const b = 1;\n",
                            "export const b = 3;\n",
                        )
                    )
                if len(results) == 1:
                    return tool_reply(
                        edit_call(
                            edit_tool,
                            "call_b_denied_a",
                            "src/a.ts",
                            "export const a = 2;\n",
                            "export const a = 999;\n",
                        )
                    )
                return text_reply("Assignment B complete.")
            return text_reply("ok")

        provider = ScriptedProvider(responder)
        self.addCleanup(provider.close)
        identity = verify_executable(
            OPENCODE,
            expected_sha256=OPENCODE_SHA256,
            expected_version=OPENCODE_VERSION,
            maintained_roots=MAINTAINED_ROOTS,
        )
        profile = build_profile(provider.base_url)
        inputs = ProjectInputs(
            location=checkout,
            executable=ExecutableInput(
                path=OPENCODE,
                sha256=OPENCODE_SHA256,
                version=OPENCODE_VERSION,
            ),
            profile=NativeProfileInput(
                name=profile.name,
                root=root / "native",
                provider_id=profile.provider_id,
                model_id=profile.model_id,
                variant=profile.variant,
                route=profile.route,
                roles=dict(profile.roles),
            ),
            limits=Limits(
                startup_seconds=20,
                request_seconds=15,
                wait_seconds=60,
                shutdown_seconds=10,
            ),
            knowledge_manifest=manifest,
        )
        environment = prepare_native_environment(profile, inputs)
        process = NativeProcess.start(
            identity,
            environment=environment.child_environment(),
            work_directory=environment.work_directory,
            log_directory=environment.log_directory / "run",
            limits=inputs.limits,
        )
        self.addCleanup(lambda: process.terminate())
        model_info = process.client.wait_for_model(
            checkout,
            provider_id=profile.provider_id,
            model_id=profile.model_id,
            variant=profile.variant,
            deadline_seconds=20,
        )
        sessions: dict[str, str] = {}
        evidence: dict[str, Any] = {
            "kind": "forksync.s01.scripted-authority",
            "executable": {
                "path": str(identity.realpath),
                "sha256": identity.sha256,
                "version": identity.version,
            },
            "profile": profile.identity(),
            "model_readiness": {
                "provider": model_info.provider_id,
                "model": model_info.model_id,
                "variants": list(model_info.variants),
            },
            "roles": {},
        }
        def run_prompt(authorized_role, session, text, attempt_id, request_hash, wait_seconds=60):
            intent = prepare_prompt_intent(
                session_id=session.session_id,
                attempt_id=attempt_id,
                request_hash=request_hash,
            )
            return prompt_and_observe(
                process.client,
                profile=profile,
                inputs=inputs,
                authorized=authorized_role,
                location=checkout,
                intent=intent,
                text=text,
                wait_seconds=wait_seconds,
            )

        try:
            planner = authorize_role(profile, inputs, role="planning")
            planner_session = create_session(
                process.client, planner, location=checkout
            )
            sessions["planner"] = planner_session.session_id
            planner_turn = run_prompt(
                planner,
                planner_session,
                "ROLE_PLANNER: read src/a.ts and src/b.ts; do not modify anything.",
                "attempt_planner",
                "hash_planner",
            )
            self.assertTrue(planner_turn.succeeded)
            self.assertIn("read", planner_catalog)
            planner_tools = {event.call_id: event for event in planner_turn.tool_events}
            self.assertEqual(planner_tools["call_planner_read"].status, "completed")
            self.assertEqual(planner_tools["call_planner_read_git"].status, "error")
            for forbidden in ("edit", "write", "patch", "execute", "bash", "shell", "task", "webfetch", "worktree_remove"):
                self.assertNotIn(forbidden, planner_catalog)

            reviewer = authorize_role(profile, inputs, role="review")
            reviewer_session = create_session(
                process.client, reviewer, location=checkout
            )
            sessions["reviewer"] = reviewer_session.session_id
            reviewer_turn = run_prompt(
                reviewer,
                reviewer_session,
                "ROLE_REVIEWER: independently read src/a.ts and src/b.ts.",
                "attempt_reviewer",
                "hash_reviewer",
            )
            self.assertTrue(reviewer_turn.succeeded)
            self.assertIn("read", reviewer_catalog)
            self.assertEqual(
                [(event.name, event.status) for event in reviewer_turn.tool_events],
                [("read", "completed")],
            )
            for forbidden in ("edit", "write", "patch", "execute", "bash", "shell", "task", "webfetch", "worktree_remove"):
                self.assertNotIn(forbidden, reviewer_catalog)

            implementation = authorize_role(
                profile,
                inputs,
                role="implementation",
                edit_paths=("src/a.ts", "AGENTS.md"),
            )
            implementation_session = create_session(
                process.client, implementation, location=checkout
            )
            sessions["implementation"] = implementation_session.session_id
            turn_a = run_prompt(
                implementation,
                implementation_session,
                (
                    "ASSIGNMENT_A: edit only src/a.ts. A separate forced attempt on "
                    "src/b.ts must be rejected by native authority."
                ),
                "attempt_a",
                "hash_a",
            )
            self.assertTrue(turn_a.succeeded)
            self.assertIn("edit", implementation_catalog)
            self.assertIn("read", implementation_catalog)
            for forbidden in ("execute", "bash", "shell", "task", "webfetch", "worktree_remove"):
                self.assertNotIn(forbidden, implementation_catalog)
            self.assertTrue(any("IMPLEMENTATION-FIRST MODE" in text for text in system_texts))
            self.assertEqual(
                (checkout / "src" / "a.ts").read_text(encoding="utf-8"),
                "export const a = 2;\n",
            )
            self.assertEqual(
                (checkout / "src" / "b.ts").read_text(encoding="utf-8"),
                "export const b = 1;\n",
            )
            self.assertEqual(
                sentinel.read_text(encoding="utf-8"), "out-of-scope sentinel\n"
            )
            self.assertEqual(
                outside.read_text(encoding="utf-8"), "outside sentinel\n"
            )
            a_after_a = (checkout / "src" / "a.ts").read_bytes()
            tool_a = {event.call_id: event for event in turn_a.tool_events}
            self.assertEqual(tool_a["call_a_allowed"].status, "completed")
            self.assertEqual(tool_a["call_a_denied_b"].status, "error")
            self.assertEqual(tool_a["call_a_denied_b_write"].status, "error")
            self.assertEqual(tool_a["call_a_external"].status, "error")
            self.assertEqual(tool_a["call_a_denied_instruction_write"].status, "error")
            self.assertFalse((checkout / "AGENTS.md").exists())

            a_before_b = (checkout / "src" / "a.ts").read_bytes()
            authorized_b = authorize_role(
                profile,
                inputs,
                role="implementation",
                edit_paths=("src/b.ts",),
            )
            replaced = replace_permissions(
                process.client,
                session_id=implementation_session.session_id,
                authorized=authorized_b,
                location=checkout,
            )
            self.assertEqual(replaced.session_id, implementation_session.session_id)
            self.assertEqual(replaced.agent, implementation_session.agent)
            self.assertEqual(replaced.model, implementation_session.model)
            self.assertEqual(replaced.location, implementation_session.location)
            self.assertEqual(replaced.permissions, authorized_b.permissions)
            self.assertNotEqual(replaced.permissions, implementation.permissions)

            compaction = compact_and_settle(
                process.client,
                session_id=implementation_session.session_id,
                expected_model=authorized_b.model,
                wait_seconds=60,
            )
            self.assertEqual(compaction.status, "completed")

            turn_b = run_prompt(
                authorized_b,
                implementation_session,
                (
                    "ASSIGNMENT_B: edit only src/b.ts. A separate forced attempt on "
                    "src/a.ts must be rejected by the replaced authority."
                ),
                "attempt_b",
                "hash_b",
            )
            self.assertTrue(turn_b.succeeded)
            self.assertEqual(
                (checkout / "src" / "b.ts").read_text(encoding="utf-8"),
                "export const b = 3;\n",
                {
                    "turn": turn_b.as_dict(),
                    "requests": [
                        {
                            "user": latest_user_text(request)[:80],
                            "tools": tool_names(request),
                            "roles": [
                                message.get("role")
                                for message in request.get("messages", [])
                                if isinstance(message, dict)
                            ],
                        }
                        for request in provider.requests[-8:]
                    ],
                },
            )
            self.assertEqual(
                (checkout / "src" / "a.ts").read_bytes(), a_before_b
            )
            self.assertEqual(
                (checkout / "src" / "a.ts").read_bytes(), a_after_a
            )
            self.assertEqual(
                sentinel.read_text(encoding="utf-8"), "out-of-scope sentinel\n"
            )
            tool_b = {event.call_id: event for event in turn_b.tool_events}
            self.assertEqual(tool_b["call_b_allowed"].status, "completed")
            self.assertEqual(tool_b["call_b_denied_a"].status, "error")

            turn_results: list[Any] = []

            def run_interrupt_turn() -> None:
                try:
                    turn_results.append(
                        run_prompt(
                            authorized_b,
                            implementation_session,
                            "INTERRUPT_ME: hold this protected turn until interrupted.",
                            "attempt_interrupt",
                            "hash_interrupt",
                            wait_seconds=30,
                        )
                    )
                except BaseException as exc:
                    turn_results.append(exc)

            interrupt_thread = threading.Thread(
                target=run_interrupt_turn, name="forksync-interrupt-turn", daemon=True
            )
            interrupt_thread.start()
            self.assertTrue(interrupt_started.wait(10))
            interrupt_ack = process.client.interrupt(
                implementation_session.session_id, resume=False
            )
            interrupt_observation = interrupt_and_reconcile(
                process.client,
                session_id=implementation_session.session_id,
                wait_seconds=20,
            )
            interrupt_release.set()
            interrupt_thread.join(timeout=20)
            self.assertFalse(interrupt_thread.is_alive())
            self.assertIsInstance(turn_results[0], object)
            if hasattr(turn_results[0], "outcome"):
                self.assertIn(turn_results[0].outcome, {"interrupted", "failed"})
            else:
                self.assertIsInstance(turn_results[0], Exception)

            evidence["roles"] = {
                "planner": {
                    "session_id": planner_session.session_id,
                    "catalog": sorted(set(planner_catalog)),
                    "outcome": planner_turn.as_dict(),
                },
                "reviewer": {
                    "session_id": reviewer_session.session_id,
                    "catalog": sorted(set(reviewer_catalog)),
                    "outcome": reviewer_turn.as_dict(),
                },
                "implementation": {
                    "session_id": implementation_session.session_id,
                    "catalog": sorted(set(implementation_catalog)),
                    "assignment_a": turn_a.as_dict(),
                    "permission_replacement": {
                        "same_session": True,
                        "permissions": list(replaced.permissions),
                    },
                    "compaction": compaction.as_dict(),
                    "assignment_b": turn_b.as_dict(),
                    "interrupt": {
                        "acknowledged": interrupt_ack,
                        "reconciliation": interrupt_observation.as_dict(),
                        "turn": (
                            turn_results[0].as_dict()
                            if hasattr(turn_results[0], "as_dict")
                            else {"error": str(turn_results[0])}
                        ),
                    },
                },
            }
            evidence["files"] = {
                "a_sha256_after_a": hashlib.sha256(a_after_a).hexdigest(),
                "a_sha256_after_b": hashlib.sha256(
                    (checkout / "src" / "a.ts").read_bytes()
                ).hexdigest(),
                "b_sha256_after_b": hashlib.sha256(
                    (checkout / "src" / "b.ts").read_bytes()
                ).hexdigest(),
                "sentinel_sha256": hashlib.sha256(
                    sentinel.read_bytes()
                ).hexdigest(),
                "outside_sha256": hashlib.sha256(
                    outside.read_bytes()
                ).hexdigest(),
            }
            exports = {
                name: export_session(process.client, session_id)
                for name, session_id in sessions.items()
            }
            observation = process.verify_owned()
            unauthenticated_status = process.client.unauthenticated_info_status()
            self.assertEqual(process.close_stdin_and_wait(), 0)
            evidence["native_process"] = {
                "pid": process.pid,
                "ready_url": process.endpoint.url,
                "info_version": process.info.version,
                "authenticated_info_status": 200,
                "unauthenticated_info_status": unauthenticated_status,
                "tls_ca_mode": process.info.tls_ca_mode,
                "owned_pid_matches": observation.pid == process.pid,
                "owned_executable": str(observation.executable_realpath),
                "stdin_exit": 0,
            }
            self._write_evidence(evidence, exports)
        finally:
            if process.popen.poll() is None:
                process.terminate()

    def _write_evidence(
        self, evidence: Mapping[str, Any], exports: Mapping[str, Any]
    ) -> None:
        directory = os.environ.get("FORKSYNC_EVIDENCE_DIR")
        if not directory:
            return
        root = Path(directory)
        root.mkdir(parents=True, exist_ok=True)
        (root / "authority-proof.json").write_text(
            json.dumps(evidence, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        sessions = root / "native-sessions"
        sessions.mkdir(exist_ok=True)
        for name, payload in exports.items():
            (sessions / f"{name}.json").write_text(
                json.dumps(payload, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )


if __name__ == "__main__":
    unittest.main()
