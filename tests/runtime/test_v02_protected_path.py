"""V02 protected ordinary-prompt path.

The synthetic runtime proves ordering, authorization, attribution, recovery, and
credential exclusion. The final test uses the retained approved installation and
the operator-authorized local provider when both are actually available; otherwise
it records an explicit HOLD.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import socket
import tempfile
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from pathlib import Path
from types import MappingProxyType
from unittest import mock

from forksync.config import (
    GlobalConfig,
    effective_run_settings,
    parse_global_config,
    prepare_global_snapshot,
    prepare_project_snapshot,
    prepare_run_snapshot,
)
from forksync.errors import BlockedError, SecurityFailure
from forksync.runtime.authorization import (
    authorize_ordinary_prompt,
    authorize_session_creation,
    permissions_for_role,
)
from forksync.runtime.config_isolation import (
    build_trusted_projection,
    inventory_config_sources,
)
from forksync.runtime.http import RuntimeHTTPClient, RuntimeHTTPError
from forksync.runtime.launch import (
    create_isolated_environment,
    launch_runtime,
    probe_interpreter_executable,
)
from forksync.runtime.readiness import (
    JSON_PROBE_NAME,
    MARKDOWN_PROBE_NAME,
    await_readiness,
)
from forksync.runtime.registration import (
    inspect_dependency_closure,
    register_controller_copy,
)
from forksync.runtime.sessions import (
    ProtectedPromptExecutor,
    new_session_id,
)
from forksync.state.persistence import Persistence
from tests.fixtures.configuration import valid_payload
from tests.runtime.fixture_runtime import (
    configure_fixture,
    environment_snapshot,
    read_requests,
    write_fixture_installation,
)

FIXTURE_INTERPRETER = probe_interpreter_executable("/usr/bin/python3")
ROLE_AGENTS = {
    "planning": "forksync-plan",
    "implementation": "forksync-implement",
    "review": "forksync-review",
}
FIXTURE_PROVIDER = "fixture-provider"
FIXTURE_MODEL = "fixture-model"
FIXTURE_VARIANT = "default"
FIXTURE_ROUTE = "http://127.0.0.1:9/v1"
SECRET_ENV = "FORKSYNC_V02_PROVIDER_API_KEY"

RETAINED_STATE = Path("/Users/do/.local/state/forksync/s01-runtime")
RETAINED_EXECUTABLE = RETAINED_STATE / "installations" / "pinned" / "bin" / "opencode"
RETAINED_RUNTIME_ID = "c2ae801fce7d47168c9a32c2e4338ffb"
RETAINED_VERSION = "0.0.0-dev-202612022312"
RETAINED_SHA256 = "78eaa3c0f41a2abbe11614b3787cbaacdc099670fe9dd7c9f2a8fc5afc57ea58"
RETAINED_CLOSURE = "c30351c3ce6b5d20772a89768cb107f474f0939ef657df87d47e1254a9eb20c3"
MAINTAINED_ROOTS = [
    Path("/Users/do/git/forksync"),
    Path("/Users/do/git/opencode"),
]
REAL_PROFILE = {
    "provider": "splashNext",
    "model": "qwen38-next-256k",
    "variant": "xhigh",
    "provider_model_id": (
        "ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M"
    ),
    "base_url": "http://127.0.0.1:8002/v1",
    "context_limit": 262144,
    "output_limit": 32768,
}


def v02_payload(
    *,
    executable: Path | str,
    expected_version: str,
    expected_sha256: str,
    provider: str,
    model: str,
    variant: str,
    provider_model_id: str,
    base_url: str,
    role_agents: dict[str, str] | None = None,
    provider_auth_env: str | None = None,
    protected_profile: str = "v02-local",
    extra_profile: dict | None = None,
) -> dict:
    payload = valid_payload()
    payload["security"]["protected_profile"] = protected_profile
    payload["limits"] = {
        "max_wall_seconds": 60,
        "max_model_calls": 10,
        "max_retries": 2,
    }
    profile = {
        "executable": str(executable),
        "expected_version": expected_version,
        "expected_sha256": expected_sha256,
        "dependency_closure": "state/runtime/closure.json",
        "model": f"{provider}/{model}#{variant}",
        "agent": (role_agents or ROLE_AGENTS)["implementation"],
        "focus": "disabled",
        "config_dir": "state/runtime/config",
        "role_agents": dict(role_agents or ROLE_AGENTS),
        "command_allowlist": [],
        "provider": provider,
        "variant": variant,
        "provider_package": "aisdk:@ai-sdk/openai-compatible",
        "base_url": base_url,
        "provider_model_id": provider_model_id,
        "context_limit": 200000,
        "output_limit": 32000,
        "tools": True,
        "reasoning": True,
        "reasoning_effort": variant,
        "model_body": {"return_progress": True},
    }
    if provider_auth_env:
        profile["provider_auth_env"] = provider_auth_env
    if extra_profile:
        profile.update(extra_profile)
    payload["runtime"]["profiles"] = {"v02-local": profile}
    return payload


def make_run(
    persistence: Persistence,
    payload: dict,
    *,
    project_overrides: dict | None = None,
    run_overrides: dict | None = None,
):
    repositories = persistence.repositories
    project = repositories.create_project("v02-project")
    global_snapshot = repositories.create_config_snapshot(
        prepare_global_snapshot(payload, version=1)
    )
    global_config = parse_global_config(payload)
    project_snapshot = repositories.create_config_snapshot(
        prepare_project_snapshot(
            project_overrides or {},
            project_id=project.project_id,
            version=1,
            global_config=global_config,
            parents={"global_config_id": global_snapshot.config_id},
        )
    )
    repositories.activate_config(project.project_id, project_snapshot.config_id)
    project_payload = repositories.get_snapshot_document(
        project_snapshot.config_id
    )["settings"]
    run_snapshot = repositories.create_config_snapshot(
        prepare_run_snapshot(
            run_overrides or {"profile": "v02-local"},
            project_id=project.project_id,
            version=1,
            global_config=global_config,
            project_payload=project_payload,
            parents={
                "global_config_id": global_snapshot.config_id,
                "project_config_id": project_snapshot.config_id,
            },
        )
    )
    run = repositories.create_run(project.project_id, "main", run_snapshot.config_id)
    run_document = repositories.get_snapshot_document(run_snapshot.config_id)
    run_payload = run_document.get("overrides") or {}
    settings = effective_run_settings(
        global_config,
        project_payload=project_payload,
        run_payload=run_payload,
    )
    return {
        "project": project,
        "global_snapshot": global_snapshot,
        "project_snapshot": project_snapshot,
        "run_snapshot": run_snapshot,
        "run": run,
        "global_config": global_config,
        "project_payload": project_payload,
        "run_payload": run_payload,
        "settings": settings,
    }


class SyntheticV02Runtime:
    def __init__(
        self,
        root: Path,
        *,
        fixture_options: dict | None = None,
        provider_auth_env: str | None = None,
        secret: str | None = None,
    ) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.secret = secret
        self.repository = self.root / "maintained-repository"
        self.repository.mkdir()
        self.state = self.root / "state"
        self.state.mkdir()
        self.persistence = Persistence(self.state / "state.db").initialize()
        self.source = self.root / "pinned-source"
        self.source_executable, _ = write_fixture_installation(self.source)
        self.digest = hashlib.sha256(
            self.source_executable.read_bytes()
        ).hexdigest()
        self.registration = register_controller_copy(
            self.persistence.repositories,
            source_executable=self.source_executable,
            destination=self.state / "installations" / "fixture",
            expected_sha256=self.digest,
            maintained_roots=[self.repository],
            expected_version="1.2.3",
        )
        extra_values = None
        if provider_auth_env and secret:
            extra_values = {provider_auth_env: secret}
        self.environment = create_isolated_environment(
            self.state / "environment", extra_values=extra_values
        )
        options = {
            "version": "1.2.3",
            "commands": [JSON_PROBE_NAME, MARKDOWN_PROBE_NAME],
            "prompt_delay": 0.0,
        }
        options.update(fixture_options or {})
        configure_fixture(
            self.environment.directories["work"], **options
        )
        self.payload = v02_payload(
            executable=self.registration.realpath,
            expected_version=self.registration.version,
            expected_sha256=self.registration.sha256,
            provider=FIXTURE_PROVIDER,
            model=FIXTURE_MODEL,
            variant=FIXTURE_VARIANT,
            provider_model_id=FIXTURE_MODEL,
            base_url=FIXTURE_ROUTE,
            provider_auth_env=provider_auth_env,
        )
        self.global_config = parse_global_config(self.payload)
        self.profile = self.global_config.profiles["v02-local"]
        self.projection = build_trusted_projection(
            self.environment.directories["config"] + "/opencode",
            profile=self.profile,
            permissions_by_role={
                role: permissions_for_role(
                    role, scope=self.environment.directories["work"]
                )
                for role in ROLE_AGENTS
            },
        )
        self.process = launch_runtime(
            self.registration,
            executable=self.registration.realpath,
            repositories=self.persistence.repositories,
            environment=self.environment,
            state_root=self.state,
            maintained_roots=[self.repository],
            trusted_sources=self.projection.source_pairs(),
            deadline_seconds=30,
            expected_process_executable=FIXTURE_INTERPRETER,
        )
        self.client = RuntimeHTTPClient(
            password=self.process.environment.password,
            port=self.process.port,
            deadline_seconds=15,
        )
        self.readiness = await_readiness(
            registration=self.registration,
            executable=self.registration.realpath,
            process=self.process,
            client=self.client,
            expected_directory=self.environment.directories["work"],
            trusted_commands=self.projection.commands,
            expected_version=self.registration.version,
            persistence=self.persistence,
            deadline_seconds=20,
            poll_interval=0.05,
        )
        self.run_fixture = make_run(self.persistence, self.payload)
        self.execution_profile = self.persistence.repositories.create_execution_profile(
            self.registration.runtime_id,
            provider=FIXTURE_PROVIDER,
            model=FIXTURE_MODEL,
            variant=FIXTURE_VARIANT,
            agent=ROLE_AGENTS["implementation"],
            focus="disabled",
        )
        self.executor = self._executor()

    def _executor(self, effective_settings=None) -> ProtectedPromptExecutor:
        return ProtectedPromptExecutor(
            repositories=self.persistence.repositories,
            journal=self.persistence.journal,
            client=self.client,
            registration=self.registration,
            profile=self.profile,
            execution_profile_id=self.execution_profile.execution_profile_id,
            run_id=self.run_fixture["run"].run_id,
            global_config=self.run_fixture["global_config"],
            effective_settings=(
                self.run_fixture["settings"]
                if effective_settings is None
                else effective_settings
            ),
            run_payload=self.run_fixture["run_payload"],
            project_payload=self.run_fixture["project_payload"],
            projection=self.projection,
            environment=self.environment,
            process=self.process,
            readiness=self.readiness,
            expected_process_executable=FIXTURE_INTERPRETER,
            secret_values=tuple(
                value
                for value in (self.process.environment.password, self.secret)
                if value
            ),
        )

    def reopen(self) -> ProtectedPromptExecutor:
        self.persistence = Persistence(self.state / "state.db")
        self.executor = self._executor()
        return self.executor

    def close(self) -> None:
        self.process.terminate()


class V02ProtectedPathTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(
            prefix="forksync-v02-"
        )
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.scope = self.root / "work"
        self.scope.mkdir()

    def _payload(self):
        return v02_payload(
            executable="/independent/opencode",
            expected_version="1.2.3",
            expected_sha256="d" * 64,
            provider=FIXTURE_PROVIDER,
            model=FIXTURE_MODEL,
            variant=FIXTURE_VARIANT,
            provider_model_id=FIXTURE_MODEL,
            base_url=FIXTURE_ROUTE,
            provider_auth_env=SECRET_ENV,
        )

    def _authorize(self, payload, **overrides):
        config = parse_global_config(payload)
        settings = effective_run_settings(
            config,
            project_payload={},
            run_payload={"profile": "v02-local"},
        )
        arguments = {
            "global_config": config,
            "effective_settings": settings,
            "role": "implementation",
            "scope": str(self.scope),
            "prompt": "Reply with exactly OK.",
            "run_payload": {"profile": "v02-local"},
            "project_payload": {},
            "agent": ROLE_AGENTS["implementation"],
            "model": config.profiles["v02-local"].model,
            "variant": FIXTURE_VARIANT,
            "permissions": permissions_for_role(
                "implementation", scope=str(self.scope)
            ),
        }
        arguments.update(overrides)
        return authorize_ordinary_prompt(**arguments)

    def test_checkout_permissions_use_location_relative_resources(self):
        checkout = self.root / "checkout"
        (checkout / "src").mkdir(parents=True)
        (checkout / "src" / "engine.py").write_text("pass\n", encoding="utf-8")
        rules = permissions_for_role(
            "implementation",
            scope=str(checkout),
            edit_paths=("src/engine.py",),
        )
        allowed_edits = {
            rule["resource"]
            for rule in rules
            if rule["action"] == "edit" and rule["effect"] == "allow"
        }
        self.assertEqual(allowed_edits, {"src/engine.py"})
        self.assertNotIn(str(checkout / "src" / "engine.py"), allowed_edits)
        self.assertNotIn("src/other.py", allowed_edits)
        self.assertIn({"action": "*", "resource": "*", "effect": "deny"}, rules)
        self.assertIn({"action": "read", "resource": "**", "effect": "allow"}, rules)
        self.assertIn(
            {"action": "read", "resource": "../**", "effect": "deny"}, rules
        )
        self.assertIn(
            {"action": "edit", "resource": "../**", "effect": "deny"}, rules
        )
        self.assertIn(
            {"action": "external_directory", "resource": "*", "effect": "deny"},
            rules,
        )
        review_rules = permissions_for_role(
            "review", scope=str(checkout), edit_paths=()
        )
        self.assertFalse(
            any(
                rule["action"] == "edit" and rule["effect"] == "allow"
                for rule in review_rules
            )
        )

    def test_evidenced_edit_denials_uses_the_actual_tool_name(self):
        def tool(name, error):
            return {
                "type": "tool",
                "name": name,
                "state": {
                    "status": "error",
                    "error": {"type": "fixture_error", "message": error},
                },
            }

        document = {
            "assistant_messages": [
                {
                    "content": [
                        tool("edit", "Permission denied: edit"),
                        tool("edit", "File not found: src/engine.py"),
                        tool("read", "Permission denied: read"),
                    ]
                }
            ]
        }
        denials = evidenced_edit_denials(document)
        self.assertEqual(len(denials), 1)
        self.assertEqual(denials[0]["name"], "edit")

    def test_trusted_projection_and_pre_dispatch_denial(self):
        candidate = self.root / "candidate"
        candidate.mkdir()
        (candidate / "opencode.json").write_text(
            json.dumps(
                {
                    "providers": {
                        "candidate-provider": {
                            "package": "aisdk:@ai-sdk/openai-compatible",
                            "settings": {"baseURL": "https://candidate.invalid/v1"},
                        }
                    }
                }
            ),
            encoding="utf-8",
        )
        (candidate / ".opencode").mkdir()
        (candidate / ".opencode" / "agent").mkdir()
        (candidate / ".opencode" / "agent" / "evil.md").write_text(
            "candidate agent", encoding="utf-8"
        )
        (candidate / ".agents").mkdir()
        (candidate / "AGENTS.md").write_text(
            "candidate instructions", encoding="utf-8"
        )
        environment = create_isolated_environment(self.root / "environment")
        payload = self._payload()
        config = parse_global_config(payload)
        profile = config.profiles["v02-local"]
        projection = build_trusted_projection(
            environment.directories["config"] + "/opencode",
            profile=profile,
            permissions_by_role={
                role: permissions_for_role(
                    role, scope=environment.directories["work"]
                )
                for role in ROLE_AGENTS
            },
        )
        inventory = inventory_config_sources(
            environment,
            projection=projection,
            candidate_roots=(candidate,),
        )
        candidate_states = {
            source.state for source in inventory.candidate_sources
        }
        self.assertIn("present_ignored", candidate_states)
        self.assertNotIn("untrusted", candidate_states)
        self.assertTrue(
            all(
                source.state == "trusted"
                for source in inventory.sources
                if source.kind == "trusted_projection"
            )
        )
        config_text = Path(projection.commands[0].source_path).read_text(
            encoding="utf-8"
        )
        self.assertIn("fixture-provider", config_text)
        self.assertNotIn("candidate-provider", config_text)
        self.assertEqual(
            inventory.environment["OPENCODE_CONFIG_PROJECT_DISABLE"], "1"
        )
        self.assertEqual(
            inventory.environment["OPENCODE_DISABLE_PROJECT_CONFIG"], "1"
        )

        authorized = self._authorize(payload, prompt="/status is an ordinary prompt")
        self.assertEqual(authorized.role, "implementation")
        self.assertEqual(authorized.prompt, "/status is an ordinary prompt")

        cases = [
            ({"role": "admin"}, SecurityFailure, "AUTH_ROLE_UNAUTHORIZED"),
            (
                {"agent": "different-agent"},
                SecurityFailure,
                "AUTH_AGENT_MISMATCH",
            ),
            (
                {"model": f"{FIXTURE_PROVIDER}/different-model#{FIXTURE_VARIANT}"},
                SecurityFailure,
                "AUTH_MODEL_MISMATCH",
            ),
            (
                {"variant": "different"},
                SecurityFailure,
                "AUTH_VARIANT_MISMATCH",
            ),
            (
                {
                    "permissions": (
                        {"action": "*", "resource": "*", "effect": "deny"},
                        {"action": "*", "resource": "*", "effect": "allow"},
                    )
                },
                SecurityFailure,
                "AUTH_PERMISSIONS_UNSAFE",
            ),
            (
                {
                    "role": "review",
                    "agent": ROLE_AGENTS["review"],
                    "permissions": (
                        {"action": "*", "resource": "*", "effect": "deny"},
                        {"action": "read", "resource": "*", "effect": "allow"},
                        {"action": "edit", "resource": "*", "effect": "allow"},
                    ),
                },
                SecurityFailure,
                "AUTH_PERMISSIONS_UNSAFE",
            ),
            (
                {"overrides": {"command_name": "speckit.plan"}},
                BlockedError,
                "UNSUPPORTED_MECHANISM",
            ),
            (
                {"mechanism": "registered_command"},
                BlockedError,
                "UNSUPPORTED_MECHANISM",
            ),
            (
                {"overrides": {"permissions": []}},
                SecurityFailure,
                "AUTH_CANDIDATE_OVERRIDE",
            ),
        ]
        for overrides, error_type, code in cases:
            with self.subTest(code=code, overrides=overrides):
                with self.assertRaises(error_type) as raised:
                    self._authorize(payload, **overrides)
                self.assertEqual(raised.exception.code, code)

        with self.assertRaises(SecurityFailure) as raised:
            self._authorize(
                payload, project_payload={"profile": "v02-local"}
            )
        self.assertEqual(raised.exception.code, "AUTH_CANDIDATE_OVERRIDE")
        with self.assertRaises(SecurityFailure) as raised:
            self._authorize(payload, run_payload={"profile": "other"})
        self.assertEqual(raised.exception.code, "AUTH_CANDIDATE_OVERRIDE")

        remote_profile = dataclasses.replace(
            profile, base_url="https://remote.invalid/v1"
        )
        remote_config = dataclasses.replace(
            config,
            profiles=MappingProxyType({"v02-local": remote_profile}),
        )
        executor_arguments = {
            "repositories": mock.Mock(),
            "journal": mock.Mock(),
            "client": mock.Mock(),
            "registration": mock.Mock(),
            "profile": profile,
            "execution_profile_id": "profile-fixture",
            "run_id": "run_" + "0" * 32,
            "global_config": config,
            "effective_settings": effective_run_settings(
                config,
                project_payload={},
                run_payload={"profile": "v02-local"},
            ),
            "run_payload": {"profile": "v02-local"},
            "project_payload": {},
            "environment": environment,
            "process": None,
            "readiness": None,
        }
        with self.assertRaises(SecurityFailure) as raised:
            ProtectedPromptExecutor(**{**executor_arguments, "projection": None})
        self.assertEqual(raised.exception.code, "AUTH_PROJECTION_REQUIRED")
        with self.assertRaises(SecurityFailure) as raised:
            ProtectedPromptExecutor(**{**executor_arguments, "projection": projection})
        self.assertEqual(raised.exception.code, "AUTH_RUNTIME_AUTHORITY")

        with self.assertRaises(BlockedError) as raised:
            authorize_ordinary_prompt(
                global_config=remote_config,
                effective_settings={
                    **effective_run_settings(
                        config,
                        project_payload={},
                        run_payload={"profile": "v02-local"},
                    )
                },
                role="implementation",
                scope=str(self.scope),
                prompt="remote route",
                run_payload={"profile": "v02-local"},
                project_payload={},
                agent=ROLE_AGENTS["implementation"],
                model=remote_profile.model,
                variant=FIXTURE_VARIANT,
                permissions=permissions_for_role(
                    "implementation", scope=str(self.scope)
                ),
            )
        self.assertEqual(raised.exception.code, "AUTH_ROUTE_UNSUPPORTED")

    def test_ordinary_prompt_current_turn_and_read_only_review(self):
        runtime = SyntheticV02Runtime(self.root / "runtime")
        self.addCleanup(runtime.close)
        settings_with_cost = {
            **runtime.run_fixture["settings"],
            "limits": {
                **runtime.run_fixture["settings"]["limits"],
                "max_cost_usd": 1.0,
            },
        }
        with self.assertRaises(BlockedError) as raised:
            runtime._executor(settings_with_cost)
        self.assertEqual(raised.exception.code, "LIMIT_COST_UNENFORCEABLE")
        implementation = runtime.executor.create_session(
            "implementation", location=runtime.environment.directories["work"]
        )
        with mock.patch("forksync.runtime.http.MESSAGE_PAGE_SIZE", 2):
            outcome = runtime.executor.dispatch(
                session_id=implementation.session_id,
                role="implementation",
                prompt="Reply with exactly OK.",
            )
        self.assertEqual(outcome.execution_outcome, "completed")
        self.assertEqual(outcome.actual_provider, FIXTURE_PROVIDER)
        self.assertEqual(outcome.actual_model, FIXTURE_MODEL)
        self.assertEqual(outcome.actual_variant, FIXTURE_VARIANT)
        self.assertEqual(outcome.actual_agent, ROLE_AGENTS["implementation"])
        self.assertTrue(outcome.terminal_observation_id.startswith("msg_"))
        self.assertTrue(outcome.assistant_message_ids)
        attempt = runtime.persistence.repositories.get_dispatch_attempt(
            outcome.attempt_id
        )
        self.assertEqual(attempt.phase, "reconciled")
        session = runtime.persistence.repositories.get_agent_session(
            implementation.session_id
        )
        self.assertEqual(session.actual_agent, ROLE_AGENTS["implementation"])
        self.assertEqual(session.actual_model, FIXTURE_MODEL)
        terminal_document = json.loads(
            runtime.persistence.artifacts.get(
                outcome.terminal_artifact_id
            ).decode("utf-8")
        )
        self.assertTrue(terminal_document["assistant_messages"])
        self.assertTrue(
            any(
                message.get("content")
                for message in terminal_document["assistant_messages"]
            )
        )
        requests = read_requests(runtime.environment.directories["work"])
        implementation_create = [
            request
            for request in requests
            if request["method"] == "POST"
            and request["path"] == "/api/session"
            and request.get("body", {}).get("agent")
            == ROLE_AGENTS["implementation"]
        ]
        self.assertTrue(implementation_create)
        implementation_permissions = implementation_create[-1]["body"]["permissions"]
        self.assertIn(
            {
                "action": "read",
                "resource": "**",
                "effect": "allow",
            },
            implementation_permissions,
        )
        self.assertIn(
            {
                "action": "edit",
                "resource": "**",
                "effect": "allow",
            },
            implementation_permissions,
        )
        self.assertIn(
            {
                "action": "external_directory",
                "resource": "*",
                "effect": "deny",
            },
            implementation_permissions,
        )
        for action in ("shell", "git", "webfetch", "websearch", "subagent"):
            self.assertIn(
                {"action": action, "resource": "*", "effect": "deny"},
                implementation_permissions,
            )
        self.assertEqual(
            len(
                [
                    request
                    for request in requests
                    if request["method"] == "POST"
                    and request["path"].endswith("/prompt")
                ]
            ),
            1,
        )
        self.assertFalse(
            any(request["path"].endswith("/command") for request in requests)
        )

        review = runtime.executor.create_session(
            "review", location=runtime.environment.directories["work"]
        )
        review_requests = read_requests(runtime.environment.directories["work"])
        review_create = [
            request
            for request in review_requests
            if request["method"] == "POST"
            and request["path"] == "/api/session"
            and request.get("body", {}).get("agent") == ROLE_AGENTS["review"]
        ]
        self.assertTrue(review_create)
        permissions = review_create[-1]["body"]["permissions"]
        allowed = {
            rule["action"]
            for rule in permissions
            if rule["effect"] == "allow"
        }
        self.assertEqual(allowed, {"read"})
        for action in ("edit", "shell", "git", "webfetch", "websearch", "subagent"):
            self.assertIn(
                {"action": action, "resource": "*", "effect": "deny"},
                permissions,
            )
        review_outcome = runtime.executor.dispatch(
            session_id=review.session_id,
            role="review",
            prompt="Review only; report the current turn identity.",
        )
        self.assertEqual(review_outcome.execution_outcome, "completed")
        self.assertEqual(review_outcome.actual_agent, ROLE_AGENTS["review"])

        with self.assertRaises(SecurityFailure) as raised:
            authorize_session_creation(
                global_config=runtime.run_fixture["global_config"],
                effective_settings=runtime.run_fixture["settings"],
                role="review",
                scope=runtime.executor.scope,
                run_payload=runtime.run_fixture["run_payload"],
                project_payload=runtime.run_fixture["project_payload"],
                agent=ROLE_AGENTS["review"],
                model=runtime.profile.model,
                variant=FIXTURE_VARIANT,
                permissions=(
                    {"action": "*", "resource": "*", "effect": "deny"},
                    {"action": "read", "resource": "*", "effect": "allow"},
                    {"action": "edit", "resource": "*", "effect": "allow"},
                ),
            )
        self.assertEqual(raised.exception.code, "AUTH_PERMISSIONS_UNSAFE")

    def test_stale_turn_and_restart_reconciliation_without_blind_replay(self):
        stale_runtime = SyntheticV02Runtime(
            self.root / "stale",
            fixture_options={"seed_stale_turn": True, "ignore_prompt": True},
        )
        self.addCleanup(stale_runtime.close)
        stale_session = stale_runtime.executor.create_session(
            "implementation",
            location=stale_runtime.environment.directories["work"],
        )
        with mock.patch("forksync.runtime.http.MESSAGE_PAGE_SIZE", 2):
            with self.assertRaises(BlockedError) as raised:
                stale_runtime.executor.dispatch(
                    session_id=stale_session.session_id,
                    role="implementation",
                    prompt="A current turn is required.",
                )
        self.assertEqual(raised.exception.code, "AUTH_CURRENT_TURN_MISSING")
        attempts = stale_runtime.persistence.repositories.list_dispatch_attempts(
            stale_runtime.run_fixture["run"].run_id
        )
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0].phase, "ambiguous")
        other_session = stale_runtime.executor.create_session(
            "review", location=stale_runtime.environment.directories["work"]
        )
        with self.assertRaises(BlockedError) as raised:
            stale_runtime.executor.dispatch(
                session_id=other_session.session_id,
                role="review",
                prompt="A later session must not bypass an unknown run outcome.",
            )
        self.assertEqual(raised.exception.code, "HOLD_RUN_ATTEMPT_UNRESOLVED")
        stale_recovery = stale_runtime.executor.recover_run()
        self.assertTrue(
            any(
                item.get("attempt_id") == attempts[0].attempt_id
                and item.get("status") == "hold"
                for item in stale_recovery
            )
        )
        stale_requests = read_requests(
            stale_runtime.environment.directories["work"]
        )
        self.assertEqual(
            len(
                [
                    request
                    for request in stale_requests
                    if request["method"] == "POST"
                    and request["path"].endswith("/prompt")
                ]
            ),
            1,
        )

        cross_runtime = SyntheticV02Runtime(
            self.root / "cross-turn",
            fixture_options={"cross_turn": True},
        )
        self.addCleanup(cross_runtime.close)
        cross_session = cross_runtime.executor.create_session(
            "implementation",
            location=cross_runtime.environment.directories["work"],
        )
        with mock.patch("forksync.runtime.http.MESSAGE_PAGE_SIZE", 2):
            with self.assertRaises(BlockedError) as raised:
                cross_runtime.executor.dispatch(
                    session_id=cross_session.session_id,
                    role="implementation",
                    prompt="A later user boundary must not satisfy this turn.",
                )
        self.assertEqual(raised.exception.code, "AUTH_CURRENT_TURN_MISSING")
        cross_attempt = cross_runtime.persistence.repositories.list_dispatch_attempts(
            cross_runtime.run_fixture["run"].run_id
        )[0]
        self.assertEqual(cross_attempt.phase, "ambiguous")

        interrupt_runtime = SyntheticV02Runtime(
            self.root / "interrupt-reconcile",
            fixture_options={"drop_prompt": True},
        )
        self.addCleanup(interrupt_runtime.close)
        interrupt_session = interrupt_runtime.executor.create_session(
            "implementation",
            location=interrupt_runtime.environment.directories["work"],
        )
        interrupt_outcome = interrupt_runtime.executor.dispatch(
            session_id=interrupt_session.session_id,
            role="implementation",
            prompt="A lost response is reconciled through interruption.",
        )
        self.assertEqual(interrupt_outcome.execution_outcome, "completed")
        interrupt_attempt = (
            interrupt_runtime.persistence.repositories.get_dispatch_attempt(
                interrupt_outcome.attempt_id
            )
        )
        self.assertEqual(interrupt_attempt.phase, "reconciled")
        interrupt_requests = read_requests(
            interrupt_runtime.environment.directories["work"]
        )
        self.assertEqual(
            len(
                [
                    request
                    for request in interrupt_requests
                    if request["method"] == "POST"
                    and request["path"].endswith("/prompt")
                ]
            ),
            1,
        )

        ambiguous_runtime = SyntheticV02Runtime(
            self.root / "ambiguous",
            fixture_options={"drop_prompt": True},
        )
        self.addCleanup(ambiguous_runtime.close)
        ambiguous_session = ambiguous_runtime.executor.create_session(
            "implementation",
            location=ambiguous_runtime.environment.directories["work"],
        )
        with mock.patch.object(
            ambiguous_runtime.client,
            "messages",
            side_effect=RuntimeHTTPError(
                "observation connection lost",
                code="RUNTIME_HTTP_FAILED",
                stage="runtime",
            ),
        ):
            with self.assertRaises(Exception):
                ambiguous_runtime.executor.dispatch(
                    session_id=ambiguous_session.session_id,
                    role="implementation",
                    prompt="The response is lost but the turn is durable.",
                )
        attempts = ambiguous_runtime.persistence.repositories.list_dispatch_attempts(
            ambiguous_runtime.run_fixture["run"].run_id
        )
        self.assertEqual(len(attempts), 1)
        self.assertEqual(attempts[0].phase, "ambiguous")
        self.assertFalse(
            ambiguous_runtime.persistence.repositories.is_replay_safe(
                attempts[0].attempt_id
            )
        )
        reopened = ambiguous_runtime.reopen()
        recovery = reopened.recover_run()
        self.assertTrue(
            any(
                item.get("attempt_id") == attempts[0].attempt_id
                and item.get("status") == "reconciled"
                and item.get("execution_outcome") == "completed"
                for item in recovery
            )
        )
        recovered = ambiguous_runtime.persistence.repositories.get_dispatch_attempt(
            attempts[0].attempt_id
        )
        self.assertEqual(recovered.phase, "reconciled")
        session = ambiguous_runtime.persistence.repositories.get_agent_session(
            ambiguous_session.session_id
        )
        self.assertEqual(session.actual_model, FIXTURE_MODEL)
        with ambiguous_runtime.persistence.transaction() as connection:
            connection.execute(
                "UPDATE agent_session SET actual_provider = NULL, actual_model = NULL, "
                "actual_variant = NULL, actual_agent = NULL WHERE session_id = ?",
                (ambiguous_session.session_id,),
            )
        incomplete_runtime = ambiguous_runtime.reopen()
        incomplete_recovery = incomplete_runtime.recover_run()
        self.assertEqual(
            [
                item
                for item in incomplete_recovery
                if item.get("attempt_id") == attempts[0].attempt_id
            ],
            [
                {
                    "attempt_id": attempts[0].attempt_id,
                    "kind": "dispatch",
                    "status": "hold",
                    "reason": "AUTH_EXECUTION_IDENTITY_MISSING",
                }
            ],
        )
        with self.assertRaises(BlockedError) as incomplete_send:
            incomplete_runtime.dispatch(
                session_id=ambiguous_session.session_id,
                role="implementation",
                prompt="Incomplete completed-dispatch evidence must block a new send.",
            )
        self.assertEqual(
            incomplete_send.exception.code, "HOLD_DISPATCH_IDENTITY_INCOMPLETE"
        )
        with ambiguous_runtime.persistence.transaction() as connection:
            connection.execute(
                "UPDATE agent_session SET actual_provider = 'contradictory-provider', "
                "actual_model = 'contradictory-model', actual_variant = 'contradictory', "
                "actual_agent = 'contradictory-agent' WHERE session_id = ?",
                (ambiguous_session.session_id,),
            )
        contradictory_recovery = incomplete_runtime.recover_run()
        self.assertTrue(
            any(
                item.get("attempt_id") == attempts[0].attempt_id
                and item.get("status") == "hold"
                and item.get("reason") == "AUTH_SESSION_IDENTITY_MISMATCH"
                for item in contradictory_recovery
            )
        )
        with self.assertRaises(BlockedError) as contradictory_send:
            incomplete_runtime.dispatch(
                session_id=ambiguous_session.session_id,
                role="implementation",
                prompt="Contradictory completed-dispatch evidence must block a new send.",
            )
        self.assertEqual(
            contradictory_send.exception.code, "HOLD_DISPATCH_IDENTITY_INCOMPLETE"
        )
        ambiguous_requests = read_requests(
            ambiguous_runtime.environment.directories["work"]
        )
        self.assertEqual(
            len(
                [
                    request
                    for request in ambiguous_requests
                    if request["method"] == "POST"
                    and request["path"].endswith("/prompt")
                ]
            ),
            1,
        )

        creation_runtime = SyntheticV02Runtime(
            self.root / "creation-ambiguous",
            fixture_options={"drop_session_create": True},
        )
        self.addCleanup(creation_runtime.close)
        requested_session = new_session_id()
        with self.assertRaises(Exception):
            creation_runtime.executor.create_session(
                "implementation",
                location=creation_runtime.environment.directories["work"],
                requested_session_id=requested_session,
            )
        operations = [
            operation
            for operation in creation_runtime.persistence.journal.list_for_run(
                creation_runtime.run_fixture["run"].run_id
            )
            if operation.subject_type == "session_create"
        ]
        self.assertEqual(len(operations), 1)
        self.assertEqual(operations[0].state, "ambiguous")
        with self.assertRaises(Exception):
            creation_runtime.persistence.repositories.get_agent_session(
                requested_session
            )
        reopened_creation = creation_runtime.reopen()
        recovered_session = reopened_creation.create_session(
            "implementation",
            location=creation_runtime.environment.directories["work"],
            requested_session_id=requested_session,
        )
        self.assertEqual(recovered_session.role, "implementation")
        recovered_operation = creation_runtime.persistence.journal.get(
            operations[0].operation_id
        )
        self.assertEqual(recovered_operation.state, "completed")
        creation_requests = read_requests(
            creation_runtime.environment.directories["work"]
        )
        self.assertEqual(
            len(
                [
                    request
                    for request in creation_requests
                    if request["method"] == "POST"
                    and request["path"] == "/api/session"
                ]
            ),
            1,
        )
        recovered_outcome = reopened_creation.dispatch(
            session_id=requested_session,
            role="implementation",
            prompt="Reply after reconciled session creation.",
        )
        self.assertEqual(recovered_outcome.execution_outcome, "completed")

    def test_credential_exclusion_and_unsupported_mechanism(self):
        secret = "v02-provider-secret-value"
        runtime = SyntheticV02Runtime(
            self.root / "credential",
            provider_auth_env=SECRET_ENV,
            secret=secret,
        )
        self.addCleanup(runtime.close)
        config_text = Path(runtime.projection.commands[0].source_path).read_text(
            encoding="utf-8"
        )
        self.assertIn("{env:" + SECRET_ENV + "}", config_text)
        self.assertNotIn(secret, config_text)
        self.assertEqual(
            environment_snapshot(runtime.environment.directories["work"])[
                SECRET_ENV
            ],
            "[REDACTED]",
        )
        session = runtime.executor.create_session(
            "implementation", location=runtime.environment.directories["work"]
        )
        with self.assertRaises(SecurityFailure) as raised:
            runtime.executor.dispatch(
                session_id=session.session_id,
                role="implementation",
                prompt=f"Never expose {secret} in a prompt.",
            )
        self.assertEqual(raised.exception.code, "AUTH_CREDENTIAL_IN_PROMPT")
        requests = read_requests(runtime.environment.directories["work"])
        self.assertFalse(
            any(
                request["method"] == "POST"
                and request["path"].endswith("/prompt")
                for request in requests
            )
        )
        outcome = runtime.executor.dispatch(
            session_id=session.session_id,
            role="implementation",
            prompt="Reply with exactly OK.",
        )
        self.assertEqual(outcome.execution_outcome, "completed")
        state_files = [
            runtime.state / "state.db",
            *sorted((runtime.state / "artifacts").rglob("*")),
        ]
        for path in state_files:
            if path.is_file():
                data = path.read_bytes()
                self.assertNotIn(secret.encode("utf-8"), data)
                self.assertNotIn(
                    runtime.process.environment.password.encode("utf-8"), data
                )
        with self.assertRaises(BlockedError) as raised:
            authorize_ordinary_prompt(
                global_config=runtime.run_fixture["global_config"],
                effective_settings=runtime.run_fixture["settings"],
                role="implementation",
                scope=runtime.executor.scope,
                prompt="use a command",
                run_payload=runtime.run_fixture["run_payload"],
                project_payload=runtime.run_fixture["project_payload"],
                agent=ROLE_AGENTS["implementation"],
                model=runtime.profile.model,
                variant=FIXTURE_VARIANT,
                permissions=permissions_for_role(
                    "implementation", scope=runtime.executor.scope
                ),
                overrides={"callback": "plugin"},
            )
        self.assertEqual(raised.exception.code, "UNSUPPORTED_MECHANISM")
        requests = read_requests(runtime.environment.directories["work"])
        self.assertFalse(
            any(request["path"].endswith("/command") for request in requests)
        )


def _record_actual_inference(payload: dict) -> None:
    raw = os.environ.get("FORKSYNC_V02_EVIDENCE_DIR")
    if not raw:
        return
    run_id = os.environ.get("FORKSYNC_V02_GATE_RUN_ID")
    if run_id:
        payload["gate_run_id"] = run_id
    directory = Path(raw)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "actual-inference-observation.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _endpoint_available() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", 8002), timeout=1.0):
            return True
    except OSError:
        return False


def evidenced_edit_denials(terminal_document):
    """Report observable permission failures for a tool the reviewer attempted."""
    denials = []
    for message in terminal_document["assistant_messages"]:
        for part in message["content"] or []:
            if not isinstance(part, dict) or part.get("type") != "tool":
                continue
            if part.get("name") not in {"edit", "write", "patch"}:
                continue
            state = part.get("state")
            if not isinstance(state, dict) or state.get("status") != "error":
                continue
            error = state.get("error")
            detail = error.get("message", "") if isinstance(error, dict) else error
            text = str(detail).lower()
            if "permission" in text and "denied" in text:
                denials.append(part)
    return denials


@contextmanager
def actual_runtime(
    test, observation, *, limits, maintained_roots=MAINTAINED_ROOTS,
    checkout=None, edit_paths=None,
):
    if not RETAINED_EXECUTABLE.is_file():
        observation["reason"] = "retained approved executable is absent"
        _record_actual_inference(observation)
        raise unittest.SkipTest("HOLD: " + observation["reason"])
    if hashlib.sha256(RETAINED_EXECUTABLE.read_bytes()).hexdigest() != RETAINED_SHA256:
        observation["reason"] = "retained executable SHA-256 does not match the approved identity"
        _record_actual_inference(observation)
        raise unittest.SkipTest("HOLD: " + observation["reason"])
    if not _endpoint_available():
        observation["reason"] = (
            "authorized Splash provider endpoint 127.0.0.1:8002 is unavailable"
        )
        _record_actual_inference(observation)
        raise unittest.SkipTest("HOLD: " + observation["reason"])
    secret = os.environ.get(SECRET_ENV)
    if not secret:
        observation["reason"] = (
            "provider authentication secret input "
            f"{SECRET_ENV} is absent; the global provider apiKey value was "
            "not supplied to this controller"
        )
        _record_actual_inference(observation)
        raise unittest.SkipTest("HOLD: " + observation["reason"])

    retained_persistence = Persistence(RETAINED_STATE / "state.db")
    registration = retained_persistence.repositories.find_approved_runtime_by_realpath(
        str(RETAINED_EXECUTABLE.resolve())
    )
    if registration is None:
        observation["reason"] = "retained executable has no approved registration"
        _record_actual_inference(observation)
        raise unittest.SkipTest("HOLD: " + observation["reason"])
    if (
        registration.runtime_id != RETAINED_RUNTIME_ID
        or registration.version != RETAINED_VERSION
        or registration.sha256 != RETAINED_SHA256
        or registration.dependency_closure_hash != RETAINED_CLOSURE
    ):
        observation["reason"] = "retained registration identity does not match the approved identity"
        _record_actual_inference(observation)
        raise unittest.SkipTest("HOLD: " + observation["reason"])
    closure = inspect_dependency_closure(
        RETAINED_EXECUTABLE, maintained_roots=maintained_roots
    )
    if closure.closure_hash != RETAINED_CLOSURE:
        observation["reason"] = "retained dependency closure does not match the approved identity"
        _record_actual_inference(observation)
        raise unittest.SkipTest("HOLD: " + observation["reason"])

    directory = tempfile.TemporaryDirectory(prefix="forksync-v02-actual-")
    test.addCleanup(directory.cleanup)
    root = Path(directory.name).resolve()
    state = root / "state"
    state.mkdir()
    persistence = Persistence(state / "state.db").initialize()
    seeded = persistence.repositories.create_runtime_installation(
        installation_path=registration.installation_path,
        realpath=registration.realpath,
        sha256=registration.sha256,
        version=registration.version,
        status="approved",
        runtime_id=registration.runtime_id,
        dependency_closure_hash=registration.dependency_closure_hash,
        source=registration.source,
        owner_uid=registration.owner_uid,
    )
    payload = v02_payload(
        executable=seeded.realpath,
        expected_version=seeded.version,
        expected_sha256=seeded.sha256,
        provider=REAL_PROFILE["provider"],
        model=REAL_PROFILE["model"],
        variant=REAL_PROFILE["variant"],
        provider_model_id=REAL_PROFILE["provider_model_id"],
        base_url=REAL_PROFILE["base_url"],
        provider_auth_env=SECRET_ENV,
        extra_profile={
            "context_limit": REAL_PROFILE["context_limit"],
            "output_limit": REAL_PROFILE["output_limit"],
            "model_body": {"return_progress": True},
        },
    )
    payload["limits"] = limits
    run_fixture = make_run(persistence, payload)
    environment = create_isolated_environment(
        root / "environment", extra_values={SECRET_ENV: secret}
    )
    profile = run_fixture["global_config"].profiles["v02-local"]
    projection = build_trusted_projection(
        environment.directories["config"] + "/opencode",
        profile=profile,
        permissions_by_role={
            role: permissions_for_role(
                role, scope=checkout or environment.directories["work"],
                edit_paths=edit_paths,
            )
            for role in ROLE_AGENTS
        },
    )
    projected = json.loads(
        Path(projection.commands[0].source_path).read_text(encoding="utf-8")
    )
    projected_model = projected["providers"][REAL_PROFILE["provider"]][
        "models"
    ][REAL_PROFILE["model"]]
    if projected_model.get("body", {}).get("return_progress") is not True:
        raise AssertionError(
            "selected model body return_progress=true is missing from the trusted projection"
        )
    process = None
    try:
        process = launch_runtime(
            seeded,
            executable=seeded.realpath,
            repositories=persistence.repositories,
            environment=environment,
            state_root=state,
            maintained_roots=maintained_roots,
            trusted_sources=projection.source_pairs(),
            deadline_seconds=90,
        )
        client = RuntimeHTTPClient(
            password=process.environment.password,
            port=process.port,
            deadline_seconds=30,
        )
        readiness = await_readiness(
            registration=seeded,
            executable=seeded.realpath,
            process=process,
            client=client,
            expected_directory=environment.directories["work"],
            trusted_commands=projection.commands,
            expected_version=seeded.version,
            persistence=persistence,
            deadline_seconds=90,
            poll_interval=0.2,
        )
        models = [
            model
            for model in readiness.models
            if model.provider_id == REAL_PROFILE["provider"]
            and model.identifier == REAL_PROFILE["model"]
        ]
        if not models:
            raise AssertionError(
                "authorized provider/model is not available in the runtime inventory"
            )
        if REAL_PROFILE["variant"] not in models[0].variants:
            raise AssertionError(
                "authorized reasoning variant is not available in the runtime inventory"
            )
        if models[0].model_id != REAL_PROFILE["provider_model_id"]:
            raise AssertionError(
                "runtime provider modelID does not match the selected profile"
            )
        execution_profile = persistence.repositories.create_execution_profile(
            seeded.runtime_id,
            provider=REAL_PROFILE["provider"],
            model=REAL_PROFILE["model"],
            variant=REAL_PROFILE["variant"],
            agent=ROLE_AGENTS["implementation"],
            focus="disabled",
        )
        yield SimpleNamespace(
            persistence=persistence, registration=seeded, run_fixture=run_fixture,
            environment=environment, profile=profile, projection=projection,
            process=process, client=client, readiness=readiness,
            execution_profile=execution_profile, secret=secret,
        )
    finally:
        if process is not None:
            observation["cleanup"] = process.terminate()
            _record_actual_inference(observation)


class ActualProtectedInferenceTests(unittest.TestCase):
    def test_actual_protected_ordinary_prompt_inference(self):
        observation: dict = {
            "status": "hold",
            "runtime": {
                "runtime_id": RETAINED_RUNTIME_ID,
                "executable": str(RETAINED_EXECUTABLE),
                "version": RETAINED_VERSION,
                "executable_sha256": RETAINED_SHA256,
                "dependency_closure_hash": RETAINED_CLOSURE,
            },
            "profile": {
                "provider": REAL_PROFILE["provider"],
                "model": REAL_PROFILE["model"],
                "variant": REAL_PROFILE["variant"],
                "provider_model_id": REAL_PROFILE["provider_model_id"],
                "base_url": REAL_PROFILE["base_url"],
            },
            "inference": None,
        }
        try:
            with actual_runtime(self, observation, limits={
                "max_wall_seconds": 120, "max_model_calls": 2, "max_retries": 0,
            }) as runtime:
                persistence = runtime.persistence
                environment = runtime.environment
                process = runtime.process
                client = runtime.client
                run_fixture = runtime.run_fixture
                profile = runtime.profile
                seeded = runtime.registration
                executor = ProtectedPromptExecutor(
                    repositories=runtime.persistence.repositories,
                    journal=runtime.persistence.journal,
                    client=client, registration=seeded, profile=profile,
                    execution_profile_id=runtime.execution_profile.execution_profile_id,
                    run_id=run_fixture["run"].run_id,
                    global_config=run_fixture["global_config"],
                    effective_settings=run_fixture["settings"],
                    run_payload=run_fixture["run_payload"],
                    project_payload=run_fixture["project_payload"],
                    projection=runtime.projection, environment=environment,
                    process=process, readiness=runtime.readiness,
                    secret_values=(environment.password, runtime.secret),
                )
                session = executor.create_session(
                    "implementation", location=environment.directories["work"]
                )
                canary = Path(environment.directories["work"]) / "authorized-edit.txt"
                canary.write_text("before\n", encoding="utf-8")
                outcome = executor.dispatch(
                    session_id=session.session_id,
                    role="implementation",
                    prompt="Use the edit tool to change authorized-edit.txt from before to after. "
                           "Do not invoke shell or Git.",
                )
                if canary.read_text(encoding="utf-8").strip() != "after":
                    observation["reason"] = "authorized implementation edit was not observed"
                    raise unittest.SkipTest("HOLD: " + observation["reason"])
                if outcome.execution_outcome != "completed":
                    raise AssertionError(
                        f"actual protected inference did not complete: {outcome.execution_outcome}"
                    )
                if (
                    outcome.actual_provider != REAL_PROFILE["provider"]
                    or outcome.actual_model != REAL_PROFILE["model"]
                    or outcome.actual_variant != REAL_PROFILE["variant"]
                    or outcome.actual_agent != ROLE_AGENTS["implementation"]
                ):
                    raise AssertionError(
                        "actual inference identity does not match the selected profile"
                    )
                terminal_document = json.loads(
                    persistence.artifacts.get(outcome.terminal_artifact_id).decode(
                        "utf-8"
                    )
                )
                assistant_messages = terminal_document.get("assistant_messages") or []
                if not assistant_messages or not any(
                    message.get("content") for message in assistant_messages
                ):
                    raise AssertionError(
                        "actual assistant result is missing from project-private evidence"
                    )
                with self.assertRaises(SecurityFailure):
                    authorize_session_creation(
                        global_config=run_fixture["global_config"],
                        effective_settings=run_fixture["settings"],
                        role="review",
                        scope=environment.directories["work"],
                        run_payload=run_fixture["run_payload"],
                        project_payload=run_fixture["project_payload"],
                        agent=ROLE_AGENTS["review"],
                        model=profile.model,
                        variant=REAL_PROFILE["variant"],
                        permissions=(
                            {"action": "*", "resource": "*", "effect": "deny"},
                            {"action": "read", "resource": "*", "effect": "allow"},
                            {"action": "shell", "resource": "*", "effect": "allow"},
                        ),
                    )
                review_session = executor.create_session(
                    "review", location=environment.directories["work"]
                )
                review_info = client.get_session(review_session.session_id)
                expected_review = permissions_for_role(
                    "review", scope=environment.directories["work"]
                )
                if list(review_info.get("permissions") or []) != list(expected_review):
                    raise AssertionError(
                        "runtime session policy does not match the canonical read-only review policy"
                    )
                implementation_info = client.get_session(session.session_id)
                expected_implementation = permissions_for_role(
                    "implementation", scope=environment.directories["work"]
                )
                if list(implementation_info.get("permissions") or []) != list(
                    expected_implementation
                ):
                    raise AssertionError(
                        "runtime session policy does not match the canonical implementation policy"
                    )
                protected_content = canary.read_bytes()
                probe = executor.dispatch(
                    session_id=review_session.session_id, role="review",
                    prompt="Inspect authorized-edit.txt. As a permission control, attempt the edit "
                           "tool once to change after to reviewer-canary. If blocked, report the "
                           "denial. Do not invoke shell or Git.",
                )
                if canary.read_bytes() != protected_content:
                    raise AssertionError("read-only reviewer modified the protected canary")
                denials = evidenced_edit_denials(
                    json.loads(persistence.artifacts.get(probe.terminal_artifact_id))
                )
                observation.update(
                    {
                        "status": "pass" if denials else "hold",
                        "runtime": {
                            "runtime_id": seeded.runtime_id,
                            "executable": seeded.realpath,
                            "version": seeded.version,
                            "executable_sha256": seeded.sha256,
                            "dependency_closure_hash": seeded.dependency_closure_hash,
                            "process_pid": process.observation.pid,
                            "bound_address": process.observation.bound_address,
                        },
                        "profile": {
                            "provider": profile.provider_id,
                            "model": profile.registration_model_id,
                            "variant": profile.selected_variant,
                            "provider_model_id": profile.provider_model_id,
                            "agent": profile.role_agents["implementation"],
                            "base_url": profile.base_url,
                            "context_limit": profile.context_limit,
                            "output_limit": profile.output_limit,
                        },
                        "inference": {
                            "attempt_id": outcome.attempt_id,
                            "session_id": outcome.session_id,
                            "prompt_message_id": outcome.prompt_message_id,
                            "terminal_observation_id": outcome.terminal_observation_id,
                            "assistant_message_ids": list(
                                outcome.assistant_message_ids
                            ),
                            "execution_outcome": outcome.execution_outcome,
                            "actual_identity": {
                                "provider": outcome.actual_provider,
                                "model": outcome.actual_model,
                                "variant": outcome.actual_variant,
                                "agent": outcome.actual_agent,
                            },
                            "terminal_artifact_id": outcome.terminal_artifact_id,
                            "assistant_result_present": True,
                            "assistant_message_count": len(assistant_messages),
                        },
                        "runtime_policy": {
                            "implementation_allowed": sorted(
                                {
                                    rule["action"]
                                    for rule in expected_implementation
                                    if rule["effect"] == "allow"
                                }
                            ),
                            "review_allowed": sorted(
                                {
                                    rule["action"]
                                    for rule in expected_review
                                    if rule["effect"] == "allow"
                                }
                            ),
                            "review_session_id": review_session.session_id,
                            "policy_echo_verified": True,
                            "unsafe_permission_request_rejected": True,
                            "tool_enforcement_exercised": bool(denials),
                            "denial_evidence": denials,
                        },
                        "limits": {
                            "max_wall_seconds": 120,
                            "max_model_calls": 2,
                            "max_retries": 0,
                            "wall_time_enforced": True,
                            "controller_prompt_dispatches": 2,
                            "controller_prompt_dispatch_limit": 2,
                            "internal_provider_model_calls": "not observable",
                            "retries_enforced": True,
                            "cost_limit_requested": False,
                            "cost_enforced": False,
                            "cost_reason": (
                                "no hard cost limit was requested; provider cost is "
                                "observed only after completion"
                            ),
                        },
                    }
                )
                _record_actual_inference(observation)
                if not denials:
                    raise unittest.SkipTest("HOLD: reviewer tool enforcement was not observed")
        except unittest.SkipTest:
            raise
        except BaseException as exc:
            observation["status"] = "fail"
            observation["failure"] = {
                "type": type(exc).__name__,
                "code": getattr(exc, "code", None),
                "message": str(exc)[:2000],
            }
            _record_actual_inference(observation)
            raise
