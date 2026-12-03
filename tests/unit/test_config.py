import copy
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from forksync.config import (
    CONFIG_ENV_VAR,
    ConfigError,
    canonical_json,
    effective_run_settings,
    load_global_config,
    parse_global_config,
    prepare_global_snapshot,
    prepare_project_snapshot,
    prepare_run_snapshot,
    redact,
    require_local_provider_route,
    split_model_ref,
    validate_lower_config,
)
from forksync.errors import BlockedError
from tests.fixtures.configuration import valid_payload


VALID_TOML = """
[security]
require_bundled_ca = true
allow_system_config_hashes = []
require_read_only_review = true
require_controller_git = true
runtime_home = "state/runtime/home"

[limits]
max_wall_seconds = 86400
max_model_calls = 1000
max_retries = 3
max_cost_usd = 50

[runtime.profiles.terra-low]
executable = "/independent/path/opencode"
expected_version = "0.0.0-dev-202612021305"
expected_sha256 = "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
dependency_closure = "state/runtime/terra-low/closure.json"
model = "provider/model#variant"
agent = "implement"
focus = "enabled"
config_dir = "state/runtime/terra-low/config"
role_agents = { planning = "plan", implementation = "implement", review = "review" }
command_allowlist = ["speckit.plan", "speckit.tasks"]

[calibration]
strategy = "bounded-hold-grow-reduce"
min_samples = 3
allow_transfer = true
transfer_requires_compatible_profile = true
"""


class GlobalConfigTests(unittest.TestCase):
    def test_load_valid_global_configuration(self):
        with tempfile.TemporaryDirectory(prefix="forksync-config-") as directory:
            path = Path(directory) / "config.toml"
            path.write_text(VALID_TOML, encoding="utf-8")
            config = load_global_config(path)
            self.assertEqual(config.source_path, path)
            self.assertTrue(config.security.require_bundled_ca)
            self.assertEqual(config.limits.max_model_calls, 1000)
            self.assertEqual(config.profiles["terra-low"].model, "provider/model#variant")
            self.assertEqual(config.calibration.strategy, "bounded-hold-grow-reduce")
            self.assertEqual(len(config.content_hash), 64)

    def test_environment_selects_configuration(self):
        with tempfile.TemporaryDirectory(prefix="forksync-config-") as directory:
            path = Path(directory) / "config.toml"
            path.write_text(VALID_TOML, encoding="utf-8")
            with mock.patch.dict(os.environ, {CONFIG_ENV_VAR: str(path)}):
                config = load_global_config()
            self.assertEqual(config.source_path, path)

    def test_missing_configuration_is_a_hold(self):
        with tempfile.TemporaryDirectory(prefix="forksync-config-") as directory:
            path = Path(directory) / "missing.toml"
            with self.assertRaises(BlockedError) as raised:
                load_global_config(path)
            self.assertEqual(raised.exception.code, "HOLD_CONFIG_MISSING")
            self.assertIsNone(load_global_config(path, missing_ok=True))

    def test_duplicate_toml_declaration_is_rejected(self):
        duplicated = VALID_TOML + "\n[limits]\nmax_retries = 1\n"
        with tempfile.TemporaryDirectory(prefix="forksync-config-") as directory:
            path = Path(directory) / "config.toml"
            path.write_text(duplicated, encoding="utf-8")
            with self.assertRaises(ConfigError) as raised:
                load_global_config(path)
            self.assertEqual(raised.exception.code, "CONFIG_TOML")

    def test_global_configuration_cannot_declare_projects(self):
        payload = valid_payload()
        payload["projects"] = {"x": {}}
        with self.assertRaises(ConfigError) as raised:
            parse_global_config(payload)
        self.assertEqual(raised.exception.code, "CONFIG_GLOBAL_PROJECT")

    def test_unknown_keys_are_rejected(self):
        payload = valid_payload()
        payload["limits"]["unexpected"] = 1
        with self.assertRaises(ConfigError) as raised:
            parse_global_config(payload)
        self.assertEqual(raised.exception.code, "CONFIG_UNKNOWN_KEY")

    def test_nested_types_and_bounds_are_validated(self):
        cases = []
        payload = valid_payload()
        payload["limits"]["max_retries"] = -1
        cases.append(payload)
        payload = valid_payload()
        payload["security"]["require_bundled_ca"] = "yes"
        cases.append(payload)
        payload = valid_payload()
        payload["runtime"]["profiles"]["terra-low"]["expected_sha256"] = "abc"
        cases.append(payload)
        payload = valid_payload()
        payload["runtime"]["profiles"]["terra-low"]["executable"] = "relative/opencode"
        cases.append(payload)
        payload = valid_payload()
        payload["runtime"]["profiles"]["terra-low"]["role_agents"].pop("review")
        cases.append(payload)
        for invalid in cases:
            with self.assertRaises(ConfigError):
                parse_global_config(invalid)

    def test_contradictory_settings_are_rejected(self):
        payload = valid_payload()
        payload["calibration"]["transfer_requires_compatible_profile"] = False
        with self.assertRaises(ConfigError) as raised:
            parse_global_config(payload)
        self.assertEqual(raised.exception.code, "CONFIG_CONTRADICTION")

    def test_secret_bearing_fields_are_rejected(self):
        payload = valid_payload()
        payload["runtime"]["profiles"]["terra-low"]["api_key"] = "secret"
        with self.assertRaises(ConfigError) as raised:
            parse_global_config(payload)
        self.assertIn(raised.exception.code, {"CONFIG_SECRET_FIELD", "CONFIG_UNKNOWN_KEY"})

    def test_redaction_and_canonical_hash_are_deterministic(self):
        first = {"b": 1, "a": {"token": "x", "value": "y"}}
        second = {"a": {"value": "y", "token": "x"}, "b": 1}
        self.assertEqual(redact(first), {"b": 1, "a": {"token": "[REDACTED]", "value": "y"}})
        self.assertEqual(canonical_json(redact(first)), canonical_json(redact(second)))
        self.assertEqual(
            prepare_global_snapshot(valid_payload()).content_hash,
            prepare_global_snapshot(valid_payload()).content_hash,
        )


class LowerAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.global_config = parse_global_config(valid_payload())

    def test_project_snapshot_contains_canonical_redacted_json(self):
        snapshot = prepare_project_snapshot(
            {"limits": {"max_model_calls": 10}, "profile": "terra-low"},
            project_id="project-1",
            version=1,
            global_config=self.global_config,
        )
        self.assertEqual(snapshot.scope, "project")
        self.assertEqual(snapshot.version, 1)
        self.assertEqual(snapshot.payload["limits"]["max_model_calls"], 10)
        self.assertEqual(snapshot.redacted_json, canonical_json(snapshot.payload))
        self.assertEqual(len(snapshot.content_hash), 64)

    def test_project_cannot_weaken_trust(self):
        cases = [
            {"security": {"require_bundled_ca": False}},
            {"security": {"require_read_only_review": False}},
            {"security": {"runtime_home": "elsewhere"}},
            {"security": {"allow_system_config_hashes": ["a" * 64]}},
            {"limits": {"max_model_calls": 1001}},
            {"calibration": {"min_samples": 2}},
            {"profile": "missing-profile"},
        ]
        for payload in cases:
            with self.assertRaises(ConfigError) as raised:
                prepare_project_snapshot(
                    payload,
                    project_id="project-1",
                    version=1,
                    global_config=self.global_config,
                )
            self.assertIn(
                raised.exception.code,
                {
                    "CONFIG_TRUST_WEAKENING",
                    "CONFIG_PROFILE_REFERENCE",
                    "CONFIG_CONTRADICTION",
                },
            )

    def test_project_cannot_enable_disabled_transfer(self):
        payload = valid_payload()
        payload["calibration"]["allow_transfer"] = False
        global_config = parse_global_config(payload)
        with self.assertRaises(ConfigError) as raised:
            prepare_project_snapshot(
                {"calibration": {"allow_transfer": True}},
                project_id="project-1",
                version=1,
                global_config=global_config,
            )
        self.assertEqual(raised.exception.code, "CONFIG_TRUST_WEAKENING")

    def test_project_can_tighten_trust(self):
        snapshot = prepare_project_snapshot(
            {
                "security": {"require_read_only_review": True},
                "limits": {"max_cost_usd": 5},
                "calibration": {"allow_transfer": False, "min_samples": 5},
            },
            project_id="project-1",
            version=1,
            global_config=self.global_config,
        )
        self.assertEqual(snapshot.payload["limits"]["max_cost_usd"], 5.0)
        self.assertFalse(snapshot.payload["calibration"]["allow_transfer"])

    def test_run_snapshot_cannot_expand_project_authority(self):
        project_payload = {"limits": {"max_model_calls": 10}}
        with self.assertRaises(ConfigError) as raised:
            prepare_run_snapshot(
                {"limits": {"max_model_calls": 20}},
                project_id="project-1",
                version=1,
                global_config=self.global_config,
                project_payload=project_payload,
            )
        self.assertEqual(raised.exception.code, "CONFIG_TRUST_WEAKENING")

        snapshot = prepare_run_snapshot(
            {"limits": {"max_model_calls": 5}, "profile": "terra-low"},
            project_id="project-1",
            version=1,
            global_config=self.global_config,
            project_payload=project_payload,
        )
        self.assertEqual(snapshot.payload["limits"]["max_model_calls"], 5)

    def test_run_snapshot_rejects_unknown_keys(self):
        with self.assertRaises(ConfigError) as raised:
            prepare_run_snapshot(
                {"acceptance_rules": {"bypass": True}},
                project_id="project-1",
                version=1,
                global_config=self.global_config,
            )
        self.assertEqual(raised.exception.code, "CONFIG_UNKNOWN_KEY")

    def test_mutating_input_does_not_mutate_snapshot_or_global(self):
        payload = {"limits": {"max_model_calls": 10}}
        snapshot = prepare_project_snapshot(
            payload,
            project_id="project-1",
            version=1,
            global_config=self.global_config,
        )
        payload["limits"]["max_model_calls"] = 1
        self.assertEqual(snapshot.payload["limits"]["max_model_calls"], 10)
        self.assertEqual(self.global_config.limits.max_model_calls, 1000)

    def test_deep_copy_guards_nested_payloads(self):
        source = copy.deepcopy(valid_payload())
        snapshot = prepare_global_snapshot(source)
        source["runtime"]["profiles"]["terra-low"]["model"] = "changed"
        self.assertEqual(
            snapshot.payload["runtime"]["profiles"]["terra-low"]["model"],
            "provider/model#variant",
        )

    def test_parent_overrides_are_validated_before_use(self):
        with self.assertRaises(ConfigError) as raised:
            validate_lower_config(
                {"limits": {"max_model_calls": 5}},
                global_config=self.global_config,
                parent_overrides={"security": {"require_bundled_ca": False}},
            )
        self.assertEqual(raised.exception.code, "CONFIG_TRUST_WEAKENING")
        with self.assertRaises(ConfigError) as raised:
            validate_lower_config(
                {"limits": {"max_model_calls": 5}},
                global_config=self.global_config,
                parent_overrides={"unexpected": {"value": 1}},
            )
        self.assertEqual(raised.exception.code, "CONFIG_UNKNOWN_KEY")
        with self.assertRaises(ConfigError) as raised:
            validate_lower_config(
                {"limits": {"max_model_calls": 5}},
                global_config=self.global_config,
                parent_overrides={"security": {"api_key": "synthetic-secret"}},
            )
        self.assertIn(
            raised.exception.code,
            {"CONFIG_SECRET_FIELD", "CONFIG_UNKNOWN_KEY"},
        )

    def test_mutated_global_payload_does_not_change_authority(self):
        self.global_config.payload["security"]["require_bundled_ca"] = False
        with self.assertRaises(ConfigError) as raised:
            prepare_project_snapshot(
                {"security": {"require_bundled_ca": False}},
                project_id="project-1",
                version=1,
                global_config=self.global_config,
            )
        self.assertEqual(raised.exception.code, "CONFIG_TRUST_WEAKENING")
        self.assertEqual(
            self.global_config.authoritative_payload()["security"][
                "require_bundled_ca"
            ],
            True,
        )

    def test_profile_views_are_immutable(self):
        with self.assertRaises(TypeError):
            self.global_config.profiles["new-profile"] = object()
        profile = self.global_config.profiles["terra-low"]
        with self.assertRaises(TypeError):
            profile.role_agents["planning"] = "tampered"
        self.assertEqual(profile.role_agents["planning"], "plan")

    def test_tampered_canonical_authority_is_rejected(self):
        object.__setattr__(
            self.global_config,
            "canonical_json",
            canonical_json({"security": {"require_bundled_ca": False}}),
        )
        with self.assertRaises(ConfigError) as raised:
            self.global_config.authoritative_payload()
        self.assertEqual(raised.exception.code, "CONFIG_CANONICAL_HASH")

    def test_effective_run_settings_freeze_parent_policy(self):
        effective = effective_run_settings(
            self.global_config,
            project_payload={"limits": {"max_model_calls": 10}},
            run_payload={"limits": {"max_model_calls": 5}},
        )
        self.assertEqual(effective["limits"]["max_model_calls"], 5)
        self.assertTrue(effective["security"]["require_bundled_ca"])
        with self.assertRaises(ConfigError):
            effective_run_settings(
                self.global_config,
                project_payload={"limits": {"max_model_calls": 10}},
                run_payload={"limits": {"max_model_calls": 20}},
            )


class V02ExecutionProfileTests(unittest.TestCase):
    def _payload(self, **overrides):
        payload = valid_payload()
        profile = payload["runtime"]["profiles"]["terra-low"]
        profile.update(
            {
                "model": "splashNext/qwen38-next-256k#xhigh",
                "agent": "forksync-implement",
                "focus": "disabled",
                "role_agents": {
                    "planning": "forksync-plan",
                    "implementation": "forksync-implement",
                    "review": "forksync-review",
                },
                "command_allowlist": [],
                "provider": "splashNext",
                "variant": "xhigh",
                "provider_package": "aisdk:@ai-sdk/openai-compatible",
                "base_url": "http://127.0.0.1:8002/v1",
                "provider_model_id": (
                    "ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M"
                ),
                "context_limit": 262144,
                "output_limit": 32768,
                "tools": True,
                "reasoning": True,
                "reasoning_effort": "xhigh",
                "provider_auth_env": "FORKSYNC_V02_PROVIDER_API_KEY",
                "model_body": {"return_progress": True},
            }
        )
        profile.update(overrides)
        return payload

    def test_complete_v02_profile_records_distinct_model_identities(self):
        config = parse_global_config(self._payload())
        profile = config.profiles["terra-low"]
        self.assertTrue(profile.is_v02)
        self.assertEqual(profile.provider_id, "splashNext")
        self.assertEqual(profile.registration_model_id, "qwen38-next-256k")
        self.assertEqual(profile.provider_model_id, "ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M")
        self.assertEqual(profile.selected_variant, "xhigh")
        self.assertEqual(profile.reasoning_effort, "xhigh")
        self.assertEqual(profile.model_body, {"return_progress": True})
        self.assertEqual(
            split_model_ref(profile.model),
            ("splashNext", "qwen38-next-256k", "xhigh"),
        )

    def test_cost_limit_is_optional(self):
        payload = self._payload()
        del payload["limits"]["max_cost_usd"]
        self.assertIsNone(parse_global_config(payload).limits.max_cost_usd)
        self.assertEqual(
            parse_global_config(self._payload()).limits.max_cost_usd, 50
        )

    def test_incomplete_or_mismatched_v02_profile_is_rejected(self):
        for overrides, code in (
            ({"provider_package": None}, "CONFIG_PROFILE_INCOMPLETE"),
            ({"provider": "other"}, "CONFIG_PROFILE_MISMATCH"),
            ({"variant": "high"}, "CONFIG_PROFILE_MISMATCH"),
            ({"output_limit": 300000}, "CONFIG_BOUND"),
            ({"reasoning": False}, "CONFIG_CONTRADICTION"),
        ):
            payload = self._payload(**overrides)
            if overrides.get("provider_package", "present") is None:
                del payload["runtime"]["profiles"]["terra-low"]["provider_package"]
            with self.subTest(overrides=overrides):
                with self.assertRaises(ConfigError) as raised:
                    parse_global_config(payload)
                self.assertEqual(raised.exception.code, code)

    def test_remote_or_ambiguous_provider_routes_are_rejected(self):
        for route in (
            "https://provider.example/v1",
            "http://localhost:8002/v1",
            "http://127.0.0.1:8002/v2",
            "http://user:pass@127.0.0.1:8002/v1",
        ):
            with self.subTest(route=route):
                with self.assertRaises(ConfigError) as raised:
                    require_local_provider_route(route)
                self.assertEqual(raised.exception.code, "CONFIG_ROUTE_UNSUPPORTED")
        self.assertEqual(
            require_local_provider_route("http://127.0.0.1:8002/v1"),
            "http://127.0.0.1:8002/v1",
        )

    def test_protected_profile_is_global_only_and_not_lower_authority(self):
        payload = self._payload()
        payload["security"]["protected_profile"] = "terra-low"
        config = parse_global_config(payload)
        self.assertEqual(config.security.protected_profile, "terra-low")
        with self.assertRaises(ConfigError) as raised:
            validate_lower_config(
                {"security": {"protected_profile": "other"}},
                global_config=config,
            )
        self.assertEqual(raised.exception.code, "CONFIG_TRUST_WEAKENING")
