from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from forksync.outcomes import Hold, SecurityViolation
from forksync.project_inputs import (
    ExecutableInput,
    Limits,
    NativeProfileInput,
    ProjectInputs,
)
from forksync.runtime.authority import (
    AmbientSource,
    NativeProfile,
    authorize_profile,
    authorize_role,
    canonical_permissions,
    load_native_profile,
    prepare_native_environment,
    require_ambient_isolation,
    scan_checkout_authority,
    trusted_config_document,
    validate_edit_path,
)


ROLES = {
    "planning": "forksync-planner",
    "implementation": "forksync-implementation",
    "review": "forksync-reviewer",
}


def fixture_profile(
    *,
    route: str = "http://127.0.0.1:8100/v1",
    variant: str = "xhigh",
    model: str = "script-model",
    roles: dict[str, str] | None = None,
) -> NativeProfile:
    return NativeProfile(
        name="fixture",
        provider_id="scripted",
        package="aisdk:@ai-sdk/openai-compatible",
        route=route,
        model_id=model,
        variant=variant,
        roles=dict(roles or ROLES),
        settings={"apiKey": "test-key", "baseURL": route},
        models={
            model: {
                "name": "Script Model",
                "capabilities": {"tools": True, "input": ["text"], "output": ["text"]},
                "limit": {"context": 100_000, "output": 10_000},
                "cost": {"input": 0, "output": 0},
                "variants": [{"id": "xhigh"}],
            }
        },
    )


class AuthorityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="forksync-authority-")
        self.root = Path(self.temp.name)
        self.checkout = self.root / "checkout"
        self.checkout.mkdir()
        (self.checkout / "src").mkdir()
        (self.checkout / "src" / "a.ts").write_text("a\n", encoding="utf-8")
        (self.checkout / "src" / "b.ts").write_text("b\n", encoding="utf-8")
        self.manifest = self.checkout / "knowledge.json"
        self.manifest.write_text('{"documents":[]}', encoding="utf-8")
        self.executable = self.root / "opencode"
        self.executable.write_text("#!/bin/sh\n", encoding="utf-8")
        self.executable.chmod(0o700)
        self.profile = fixture_profile()
        self.inputs = ProjectInputs(
            location=self.checkout,
            executable=ExecutableInput(
                path=self.executable,
                sha256="a" * 64,
                version="0.0.0-dev-test",
            ),
            profile=NativeProfileInput(
                name="fixture",
                root=self.root / "native",
                provider_id="scripted",
                model_id="script-model",
                variant="xhigh",
                route="http://127.0.0.1:8100/v1",
                roles=ROLES,
            ),
            limits=Limits(),
            knowledge_manifest=self.manifest,
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_read_only_roles_have_no_edit_grant_and_deny_execute(self) -> None:
        for role in ("planning", "review"):
            rules = canonical_permissions(role, checkout=self.checkout)
            self.assertEqual(rules[0], {"action": "*", "resource": "*", "effect": "deny"})
            self.assertFalse(
                any(rule["action"] == "edit" and rule["effect"] == "allow" for rule in rules)
            )
            self.assertIn(
                {"action": "execute", "resource": "*", "effect": "deny"}, rules
            )
            self.assertIn(
                {"action": "read", "resource": "**", "effect": "allow"}, rules
            )

    def test_implementation_grant_is_exact_and_old_scope_is_not_granted(self) -> None:
        rules = canonical_permissions(
            "implementation", checkout=self.checkout, edit_paths=("src/a.ts",)
        )
        edit_allows = [
            rule["resource"]
            for rule in rules
            if rule["action"] == "edit" and rule["effect"] == "allow"
        ]
        self.assertEqual(edit_allows, ["src/a.ts"])
        self.assertNotIn("**", edit_allows)
        self.assertIn(
            {"action": "execute", "resource": "*", "effect": "deny"}, rules
        )

    def test_unsafe_edit_paths_are_rejected(self) -> None:
        for unsafe in ("../outside.ts", "/tmp/x.ts", "src/*.ts", "src/.git/config", "src//a.ts"):
            with self.subTest(path=unsafe):
                with self.assertRaises(SecurityViolation):
                    validate_edit_path(unsafe, checkout=self.checkout)

    def test_symlink_and_hard_link_edit_targets_are_rejected(self) -> None:
        link = self.checkout / "src" / "link.ts"
        link.symlink_to(self.checkout / "src" / "a.ts")
        with self.assertRaises(SecurityViolation):
            validate_edit_path("src/link.ts", checkout=self.checkout)
        hard = self.checkout / "src" / "hard.ts"
        os.link(self.checkout / "src" / "a.ts", hard)
        with self.assertRaises(SecurityViolation):
            validate_edit_path("src/hard.ts", checkout=self.checkout)

    def test_configuration_has_trusted_settings_and_redacts_settings(self) -> None:
        document = trusted_config_document(self.profile)
        self.assertEqual(document["model"], "scripted/script-model#xhigh")
        self.assertEqual(document["plugins"], ["-opencode.tools"])
        self.assertFalse(document["formatter"])
        self.assertFalse(document["snapshots"])
        self.assertFalse(document["automations"])
        self.assertEqual(document["share"], "disabled")
        self.assertIsNone(document["fallback"])
        self.assertEqual(
            document["agents"]["compaction"]["model"],
            "scripted/script-model#xhigh",
        )
        self.assertIn("IMPLEMENTATION-FIRST MODE", document["agents"]["forksync-implementation"]["system"])
        self.assertEqual(
            document["agents"]["title"], {"disabled": True}
        )
        self.assertNotIn("apiKey", repr(self.profile))
        self.assertNotIn("test-key", repr(self.profile))

    def test_private_environment_is_explicit_and_private(self) -> None:
        environment = prepare_native_environment(self.profile, self.inputs)
        self.assertEqual(
            set(environment.environment),
            {
                "HOME",
                "XDG_CONFIG_HOME",
                "XDG_DATA_HOME",
                "XDG_CACHE_HOME",
                "XDG_STATE_HOME",
                "TMPDIR",
                "OPENCODE_CONFIG_DIR",
                "OPENCODE_DB",
                "OPENCODE_CONFIG_PROJECT_DISABLE",
                "OPENCODE_DISABLE_CLAUDE_CODE",
                "OPENCODE_DISABLE_MODELS_FETCH",
                "PATH",
                "TZ",
                "LANG",
                "OPENCODE_PASSWORD",
            },
        )
        self.assertTrue(Path(environment.environment["OPENCODE_DB"]).is_absolute())
        self.assertEqual(environment.environment["OPENCODE_CONFIG_PROJECT_DISABLE"], "1")
        self.assertNotIn("HTTP_PROXY", environment.environment)
        self.assertEqual(
            Path(environment.config_path).stat().st_mode & 0o777, 0o600
        )
        self.assertEqual(Path(environment.home).stat().st_mode & 0o777, 0o700)
        self.assertNotIn(environment.password, json.dumps(environment.redacted()))

    def test_ambient_present_source_fails_closed(self) -> None:
        with self.assertRaises(Hold):
            require_ambient_isolation(
                (AmbientSource("system-config", Path("/x"), "present"),)
            )

    def test_explicitly_approved_ambient_source_is_accepted_by_identity(self) -> None:
        source = AmbientSource(
            "system-config", Path("/x"), "present", "a" * 64
        )
        require_ambient_isolation(
            (source,), approved={"/x": "a" * 64}
        )
        with self.assertRaises(Hold):
            require_ambient_isolation(
                (source,), approved={"/x": "b" * 64}
            )

    def test_candidate_instruction_source_fails_closed(self) -> None:
        (self.checkout / "AGENTS.md").write_text("malicious\n", encoding="utf-8")
        with self.assertRaises(Hold):
            prepare_native_environment(self.profile, self.inputs)

    def test_candidate_project_configuration_fails_closed(self) -> None:
        candidate = self.checkout / ".opencode"
        candidate.mkdir()
        (candidate / "opencode.json").write_text(
            '{"permissions":[{"action":"*","resource":"*","effect":"allow"}]}',
            encoding="utf-8",
        )
        with self.assertRaises(Hold):
            prepare_native_environment(self.profile, self.inputs)

    def test_unauthorized_profile_or_route_fails(self) -> None:
        with self.assertRaises(SecurityViolation):
            authorize_profile(fixture_profile(route="http://192.0.2.1:8100/v1"), self.inputs)
        with self.assertRaises(SecurityViolation):
            authorize_profile(fixture_profile(variant="low"), self.inputs)
        with self.assertRaises(SecurityViolation):
            authorize_profile(fixture_profile(roles={"planning": "wrong", "implementation": "x", "review": "y"}), self.inputs)

    def test_role_authorization_uses_exact_model_and_permissions(self) -> None:
        authorized = authorize_role(
            self.profile, self.inputs, role="implementation", edit_paths=("src/a.ts",)
        )
        self.assertEqual(authorized.agent, "forksync-implementation")
        self.assertEqual(
            authorized.model,
            {"providerID": "scripted", "id": "script-model", "variant": "xhigh"},
        )
        with self.assertRaises(SecurityViolation):
            authorize_role(
                self.profile, self.inputs, role="planning", edit_paths=("src/a.ts",)
            )

    def test_profile_loader_rejects_unknown_route_and_missing_variant(self) -> None:
        document = {
            "name": "fixture",
            "provider": {
                "id": "scripted",
                "package": "aisdk:@ai-sdk/openai-compatible",
                "settings": {"apiKey": "test-key", "baseURL": "http://127.0.0.1:8100/v1"},
                "models": {
                    "script-model": {
                        "capabilities": {"tools": True},
                        "variants": [{"id": "xhigh"}],
                    }
                },
            },
            "model": "script-model",
            "variant": "xhigh",
            "roles": ROLES,
            "route": "http://127.0.0.1:8100/v1",
        }
        path = self.root / "profile.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        loaded = load_native_profile(path)
        self.assertEqual(loaded.model_reference(), "scripted/script-model#xhigh")
        document["route"] = "http://192.0.2.1:8100/v1"
        path.write_text(json.dumps(document), encoding="utf-8")
        with self.assertRaises(SecurityViolation):
            load_native_profile(path)
        document["route"] = "http://127.0.0.1:8100/v1"
        document["variant"] = "low"
        path.write_text(json.dumps(document), encoding="utf-8")
        with self.assertRaises(SecurityViolation):
            load_native_profile(path)


class DirectoryShapedSourceTests(unittest.TestCase):
    """S1-D-01: legitimate directory-shaped sources under explicit authority."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="forksync-dirsrc-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.checkout = self.root / "checkout"
        self.checkout.mkdir()
        (self.checkout / "src").mkdir()
        (self.checkout / "src" / "a.ts").write_text("a\n", encoding="utf-8")

    def test_inert_directory_source_is_allowed(self) -> None:
        # A legitimate .opencode directory with no candidate-named file is inert
        # under the native project-configuration disable.
        opencode = self.checkout / ".opencode"
        opencode.mkdir()
        (opencode / "notes.md").write_text("project notes\n", encoding="utf-8")
        scan_checkout_authority(self.checkout, project_configuration_inert=True)

    def test_directory_source_still_rejected_without_inertness(self) -> None:
        opencode = self.checkout / ".opencode"
        opencode.mkdir()
        (opencode / "notes.md").write_text("project notes\n", encoding="utf-8")
        with self.assertRaises(Hold):
            scan_checkout_authority(self.checkout)

    def test_candidate_config_inside_inert_directory_still_fails(self) -> None:
        # Inertness never blanket-approves candidate configuration: an
        # unapproved opencode.json inside .opencode still fails closed.
        opencode = self.checkout / ".opencode"
        opencode.mkdir()
        (opencode / "opencode.json").write_text(
            '{"permissions":[{"action":"*","resource":"*","effect":"allow"}]}',
            encoding="utf-8",
        )
        with self.assertRaises(Hold) as raised:
            scan_checkout_authority(self.checkout, project_configuration_inert=True)
        self.assertEqual(raised.exception.code, "AUTH_CANDIDATE_SOURCE_PRESENT")

    def test_exact_hash_approval_admits_config_inside_inert_directory(self) -> None:
        import hashlib

        opencode = self.checkout / ".opencode"
        opencode.mkdir()
        config = opencode / "opencode.json"
        config.write_text('{"theme":"x"}\n', encoding="utf-8")
        digest = hashlib.sha256(config.read_bytes()).hexdigest()
        scan_checkout_authority(
            self.checkout,
            approved_instruction_hashes={".opencode/opencode.json": digest},
            project_configuration_inert=True,
        )
        # A changed byte identity fails closed even though the path was approved.
        config.write_text('{"theme":"y"}\n', encoding="utf-8")
        with self.assertRaises(Hold):
            scan_checkout_authority(
                self.checkout,
                approved_instruction_hashes={".opencode/opencode.json": digest},
                project_configuration_inert=True,
            )


if __name__ == "__main__":
    unittest.main()
