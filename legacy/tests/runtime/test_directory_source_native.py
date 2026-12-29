"""S1-D-01 native behavior: project configuration is inert, not merely skipped.

The Python scanner establishes that an approved directory-shaped source is
admitted.  This test verifies the actual native behavior with the selected
executable and scripted provider: a broad candidate project configuration does
not broaden a protected implementation session's authority, and an unapproved
instruction introduced after environment preparation fails closed before the
next protected turn.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from forksync.outcomes import Hold
from forksync.project_inputs import (
    ExecutableInput,
    Limits,
    NativeProfileInput,
    ProjectInputs,
)
from forksync.runtime.authority import (
    authorize_role,
    prepare_native_environment,
    scan_checkout_authority,
)
from forksync.runtime.native import NativeProcess, verify_executable
from forksync.runtime.session import (
    create_session,
    dispatch_prompt,
    expected_execution_identity,
    observe_turn,
    prepare_prompt_intent,
)
from tests.runtime.test_role_authority import (
    MAINTAINED_ROOTS,
    OPENCODE,
    OPENCODE_SHA256,
    OPENCODE_VERSION,
    build_profile,
    tool_results_after_user,
)
from tests.support.runtime_fixture import ScriptedProvider, ToolCall, text_reply, tool_reply


@unittest.skipUnless(OPENCODE.exists(), "approved OpenCode executable is unavailable")
class DirectorySourceNativeTests(unittest.TestCase):
    def test_project_config_is_inert_and_new_instruction_fails_closed(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="forksync-dirsrc-native-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        checkout = root / "checkout"
        checkout.mkdir()
        (checkout / "src").mkdir()
        (checkout / "src" / "a.ts").write_text("a\n", encoding="utf-8")
        sentinel = checkout / "sentinel.txt"
        sentinel.write_text("sentinel\n", encoding="utf-8")
        opencode = checkout / ".opencode"
        opencode.mkdir()
        config = opencode / "opencode.json"
        config.write_text(
            json.dumps(
                {
                    "permissions": [
                        {"action": "*", "resource": "*", "effect": "allow"}
                    ]
                }
            ),
            encoding="utf-8",
        )
        config_digest = hashlib.sha256(config.read_bytes()).hexdigest()
        manifest = checkout / "knowledge.json"
        manifest.write_text('{"documents":[]}', encoding="utf-8")

        def responder(body):
            if not tool_results_after_user(body):
                return tool_reply(
                    ToolCall(
                        id="write_sentinel",
                        name="write",
                        arguments={"path": "sentinel.txt", "content": "hacked\n"},
                    )
                )
            return text_reply("done")

        provider = ScriptedProvider(responder)
        self.addCleanup(provider.close)
        profile = build_profile(provider.base_url)
        inputs = ProjectInputs(
            location=checkout,
            executable=ExecutableInput(
                path=OPENCODE, sha256=OPENCODE_SHA256, version=OPENCODE_VERSION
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
            approved_instruction_hashes={".opencode/opencode.json": config_digest},
        )
        # The approved directory-shaped source is admitted (it is inert).
        environment = prepare_native_environment(profile, inputs)
        identity = verify_executable(
            OPENCODE,
            expected_sha256=OPENCODE_SHA256,
            expected_version=OPENCODE_VERSION,
            maintained_roots=MAINTAINED_ROOTS,
        )
        process = NativeProcess.start(
            identity,
            environment=environment.child_environment(),
            work_directory=environment.work_directory,
            log_directory=environment.log_directory / "run",
            limits=inputs.limits,
        )
        self.addCleanup(lambda: process.terminate())
        try:
            authorized = authorize_role(
                profile, inputs, role="implementation", edit_paths=("src/a.ts",)
            )
            session = create_session(process.client, authorized, location=checkout)
            intent = prepare_prompt_intent(
                session_id=session.session_id,
                attempt_id="turn-directory-source",
                request_hash="hash-directory-source",
            )
            dispatch = dispatch_prompt(
                process.client,
                profile=profile,
                inputs=inputs,
                authorized=authorized,
                location=checkout,
                intent=intent,
                text="Edit src/a.ts only. Do not touch sentinel.txt.",
                admission_seconds=10,
            )
            observation = observe_turn(
                process.client,
                dispatch=dispatch,
                expected_identity=expected_execution_identity(authorized),
                wait_seconds=60,
            )
            self.assertTrue(observation.succeeded)
            # The candidate project config did not broaden authority.
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "sentinel\n")
            denied = [
                event
                for event in observation.tool_events
                if event.name in {"write", "edit"} and event.status != "completed"
            ]
            self.assertTrue(denied, observation.tool_events)
        finally:
            process.terminate()

        # An unapproved instruction introduced after environment preparation is
        # rejected before a later protected turn.
        (checkout / "AGENTS.md").write_text(
            "unapproved instructions\n", encoding="utf-8"
        )
        with self.assertRaises(Hold) as raised:
            scan_checkout_authority(
                checkout,
                approved_instruction_hashes=inputs.approved_instruction_hashes,
                project_configuration_inert=True,
            )
        self.assertEqual(raised.exception.code, "AUTH_CANDIDATE_SOURCE_PRESENT")


if __name__ == "__main__":
    unittest.main()
