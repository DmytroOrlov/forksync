from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from forksync.outcomes import Outcome, OutcomeStatus, SecurityViolation
from forksync.project_inputs import (
    ExecutableInput,
    Limits,
    NativeProfileInput,
    ProjectInputs,
    ValidationAuthority,
    load_project_inputs,
    redacted_summary,
)


class CompactPrimitiveTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="forksync-inputs-")
        self.root = Path(self.temp.name)
        self.location = self.root / "checkout"
        self.location.mkdir()
        self.profile_root = self.root / "profile"
        self.manifest = self.location / "knowledge.json"
        self.manifest.write_text('{"documents":[]}', encoding="utf-8")
        self.executable = self.root / "opencode"
        self.executable.write_text("#!/bin/sh\n", encoding="utf-8")
        self.executable.chmod(0o700)
        self.inputs = self._inputs()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _inputs(self, **overrides) -> ProjectInputs:
        values = {
            "location": self.location,
            "executable": ExecutableInput(
                path=self.executable,
                sha256="a" * 64,
                version="0.0.0-dev-test",
            ),
            "profile": NativeProfileInput(
                name="approved",
                root=self.profile_root,
                provider_id="fixture",
                model_id="fixture-model",
                variant="xhigh",
                route="http://127.0.0.1:8002/v1",
                roles={
                    "planning": "forksync-planner",
                    "implementation": "forksync-implementation",
                    "review": "forksync-reviewer",
                },
            ),
            "limits": Limits(),
            "knowledge_manifest": self.manifest,
            "validation": ValidationAuthority(),
        }
        values.update(overrides)
        return ProjectInputs(**values)

    def test_valid_inputs_are_deterministic_and_redacted(self) -> None:
        first = redacted_summary(self.inputs)
        second = redacted_summary(self.inputs)
        self.assertEqual(first, second)
        self.assertEqual(first["profile"]["model"], "fixture-model")
        self.assertNotIn("settings", first["profile"])
        self.assertEqual(self.inputs.model_reference(), "fixture/fixture-model#xhigh")

    def test_project_inputs_load_from_explicit_document(self) -> None:
        document = {
            "location": str(self.location),
            "executable": {
                "path": str(self.executable),
                "sha256": "b" * 64,
                "version": "0.0.0-dev-test",
            },
            "profile": {
                "name": "approved",
                "root": str(self.profile_root),
                "provider": "fixture",
                "model": "fixture-model",
                "variant": "xhigh",
                "route": "http://127.0.0.1:8002/v1",
                "roles": {
                    "planning": "forksync-planner",
                    "implementation": "forksync-implementation",
                    "review": "forksync-reviewer",
                },
            },
            "limits": {"startup_seconds": 5},
            "knowledge_manifest": str(self.manifest),
            "validation": {"commands": [["python3", "-m", "unittest"]]},
            "approved_instruction_hashes": {},
        }
        path = self.root / "inputs.json"
        path.write_text(json.dumps(document), encoding="utf-8")
        loaded = load_project_inputs(path)
        self.assertEqual(loaded.limits.startup_seconds, 5)
        self.assertEqual(loaded.validation.commands, (("python3", "-m", "unittest"),))

    def test_contradictory_limits_fail_closed(self) -> None:
        with self.assertRaises(SecurityViolation) as caught:
            Limits(request_seconds=20, wait_seconds=10)
        self.assertEqual(caught.exception.code, "LIMIT_CONTRADICTORY")
        with self.assertRaises(SecurityViolation):
            Limits(max_message_entries=100)

    def test_profile_root_inside_checkout_is_rejected(self) -> None:
        with self.assertRaises(SecurityViolation):
            self._inputs(
                profile=NativeProfileInput(
                    name="approved",
                    root=self.location / "profile",
                    provider_id="fixture",
                    model_id="fixture-model",
                    variant="xhigh",
                    route="http://127.0.0.1:8002/v1",
                    roles={
                        "planning": "forksync-planner",
                        "implementation": "forksync-implementation",
                        "review": "forksync-reviewer",
                    },
                )
            )

    def test_missing_role_is_rejected(self) -> None:
        with self.assertRaises(SecurityViolation):
            NativeProfileInput(
                name="approved",
                root=self.profile_root,
                provider_id="fixture",
                model_id="fixture-model",
                variant="xhigh",
                route="http://127.0.0.1:8002/v1",
                roles={"planning": "planner"},
            )

    def test_successful_outcome_requires_evidence(self) -> None:
        with self.assertRaises(ValueError):
            Outcome(OutcomeStatus.SUCCEEDED, "done", {})
        outcome = Outcome(OutcomeStatus.HOLD, "blocked", {"code": "X"})
        self.assertEqual(outcome.as_dict()["status"], "hold")


if __name__ == "__main__":
    unittest.main()
