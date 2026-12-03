"""Structured V02 and V04 gates using unittest loading and results."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from typing import Any, Final

ROOT: Final[Path] = Path(__file__).resolve().parents[2]
REQUIRED_TESTS: Final[tuple[str, ...]] = (
    "tests.runtime.test_v02_protected_path.V02ProtectedPathTests."
    "test_trusted_projection_and_pre_dispatch_denial",
    "tests.runtime.test_v02_protected_path.V02ProtectedPathTests."
    "test_ordinary_prompt_current_turn_and_read_only_review",
    "tests.runtime.test_v02_protected_path.V02ProtectedPathTests."
    "test_stale_turn_and_restart_reconciliation_without_blind_replay",
    "tests.runtime.test_v02_protected_path.V02ProtectedPathTests."
    "test_credential_exclusion_and_unsupported_mechanism",
    "tests.runtime.test_v02_protected_path.ActualProtectedInferenceTests."
    "test_actual_protected_ordinary_prompt_inference",
)
V04_TEST_CLASS: Final[str] = "tests.integration.test_v04_acceptance.V04AcceptanceTests."
V04_ACTUAL_TEST: Final[str] = V04_TEST_CLASS + "test_actual_protected_complete_transition"
V04_TESTS: Final[tuple[str, ...]] = (
    V04_TEST_CLASS + "test_synthetic_model_complete_transition",
    V04_TEST_CLASS + "test_synthetic_model_repairs_a_failed_candidate",
    V04_TEST_CLASS + "test_synthetic_model_holds_when_assignment_makes_no_progress",
    V04_TEST_CLASS + "test_checkout_and_validation_authority_fail_closed",
    V04_ACTUAL_TEST,
)
V04_SOURCE_PATHS: Final[tuple[str, ...]] = (
    "AGENTS.md",
    "tests/integration/test_v04_acceptance.py",
    "tests/integration/test_v03_git_target_first.py",
    "tests/fixtures/configuration.py",
    "tests/fixtures/git_repo.py",
    "specs/001-autonomous-fork-maintenance/contracts/evidence-assignment.md",
    "specs/001-autonomous-fork-maintenance/contracts/validation-acceptance.md",
)
CONTRACT_PATHS: Final[tuple[str, ...]] = (
    "tests/runtime/fixture_runtime.py",
    "tests/runtime/test_v02_protected_path.py",
    "tests/support/v0_gate.py",
    "tests/unit/test_config.py",
    "specs/001-autonomous-fork-maintenance/spec.md",
    "specs/001-autonomous-fork-maintenance/plan.md",
    "specs/001-autonomous-fork-maintenance/tasks.md",
    "specs/001-autonomous-fork-maintenance/data-model.md",
    "specs/001-autonomous-fork-maintenance/contracts/runtime-adapter.md",
    ".specify/memory/constitution.md",
)
FAIL = frozenset({"failure", "error", "expected failure", "unexpected success"})
HOLD = frozenset({"skip"})


def source_paths() -> tuple[str, ...]:
    source = sorted(
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "src" / "forksync").rglob("*.py")
    )
    return tuple(source) + CONTRACT_PATHS


def source_manifest(*, milestone: str = "V02") -> dict[str, Any]:
    files = []
    extra = V04_SOURCE_PATHS if milestone == "V04" else ()
    for relative in (*source_paths(), *extra):
        path = ROOT / relative
        if path.is_file():
            data = path.read_bytes()
            files.append(
                {
                    "path": relative,
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "size": len(data),
                }
            )
        else:
            files.append({"path": relative, "sha256": None, "size": None})
    combined = hashlib.sha256(
        json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {"algorithm": "sha256", "files": files, "combined_sha256": combined}


class StructuredResult(unittest.TextTestResult):
    def __init__(self, stream, descriptions, verbosity):
        super().__init__(stream, descriptions, verbosity)
        self.identities: dict[str, dict[str, str]] = {}

    def startTest(self, test):
        super().startTest(test)
        self.identities[test.id()] = {
            "id": test.id(),
            "module": type(test).__module__,
            "status": "running",
            "detail": "",
        }

    def _record(self, test, status: str, detail: str = "") -> None:
        record = self.identities.setdefault(
            test.id(),
            {
                "id": test.id(),
                "module": type(test).__module__,
                "status": status,
                "detail": "",
            },
        )
        record["status"] = status
        record["detail"] = detail[:2000]

    def addSuccess(self, test):
        super().addSuccess(test)
        self._record(test, "pass")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._record(test, "failure", self._exc_info_to_string(err, test))

    def addError(self, test, err):
        super().addError(test, err)
        self._record(test, "error", self._exc_info_to_string(err, test))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._record(test, "skip", reason)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._record(test, "expected failure", self._exc_info_to_string(err, test))

    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self._record(test, "unexpected success")

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            status = "failure" if issubclass(err[0], test.failureException) else "error"
            self._record(test, status, self._exc_info_to_string(err, test))


def run_gate(
    evidence_dir: Path, *, milestone: str = "V02", actual_only: bool = False,
) -> tuple[dict[str, Any], int]:
    if milestone == "V04":
        required_tests = (V04_ACTUAL_TEST,) if actual_only else V04_TESTS
    else:
        required_tests = REQUIRED_TESTS
    evidence_dir = Path(evidence_dir)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    before = source_manifest(milestone=milestone)
    gate_run_id = uuid.uuid4().hex
    observation_path = evidence_dir / "actual-inference-observation.json"
    observation_path.unlink(missing_ok=True)
    previous_dir = os.environ.get("FORKSYNC_V02_EVIDENCE_DIR")
    previous_run = os.environ.get("FORKSYNC_V02_GATE_RUN_ID")
    os.environ["FORKSYNC_V02_EVIDENCE_DIR"] = str(evidence_dir)
    os.environ["FORKSYNC_V02_GATE_RUN_ID"] = gate_run_id
    log_path = evidence_dir / "raw-test.log"
    try:
        suite = unittest.TestLoader().loadTestsFromNames(required_tests)
        with log_path.open("w", encoding="utf-8") as log:
            result = unittest.TextTestRunner(
                stream=log, verbosity=2, resultclass=StructuredResult
            ).run(suite)
        identities = list(result.identities.values())
    finally:
        if previous_dir is None:
            os.environ.pop("FORKSYNC_V02_EVIDENCE_DIR", None)
        else:
            os.environ["FORKSYNC_V02_EVIDENCE_DIR"] = previous_dir
        if previous_run is None:
            os.environ.pop("FORKSYNC_V02_GATE_RUN_ID", None)
        else:
            os.environ["FORKSYNC_V02_GATE_RUN_ID"] = previous_run
    after = source_manifest(milestone=milestone)
    observation = None
    if observation_path.is_file():
        try:
            observation = json.loads(observation_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            observation = None
    observation_fresh = (
        isinstance(observation, dict)
        and observation.get("gate_run_id") == gate_run_id
    )
    if not observation_fresh:
        observation = None
    ids = [item["id"] for item in identities]
    missing = [identifier for identifier in required_tests if identifier not in ids]
    duplicates = sorted({identifier for identifier in ids if ids.count(identifier) > 1})
    failed = [item for item in identities if item["status"] in FAIL]
    skipped = [item for item in identities if item["status"] in HOLD]
    stable = before["combined_sha256"] == after["combined_sha256"]
    observation_status = observation.get("status") if observation else None
    cleanup = observation.get("cleanup") if observation else None
    cleanup_blocker = (
        (observation_status == "pass" or cleanup is not None)
        and (not isinstance(cleanup, dict) or cleanup.get("status") != "terminated")
    )
    runtime_policy = observation.get("runtime_policy") if observation else None
    policy = observation if milestone == "V04" else runtime_policy
    tool_enforcement_exercised = (
        isinstance(policy, dict)
        and policy.get("tool_enforcement_exercised") is True
    )
    if (
        missing
        or duplicates
        or failed
        or not stable
        or observation_status == "fail"
        or cleanup_blocker
    ):
        status, exit_code = "fail", 1
    elif skipped or observation_status != "pass" or not tool_enforcement_exercised:
        status, exit_code = "hold", 3
    else:
        status, exit_code = "pass", 0
    payload = {
        "gate": milestone,
        "actual_only": actual_only,
        "deterministic_workflow": next((
            item["status"] for item in identities
            if item["id"] == V04_TEST_CLASS + "test_synthetic_model_complete_transition"
        ), None),
        "gate_run_id": gate_run_id,
        "status": status,
        "exit_code": exit_code,
        "required_tests": list(required_tests),
        "missing_tests": missing,
        "duplicate_tests": duplicates,
        "tests": sorted(identities, key=lambda item: item["id"]),
        "failures": [item["id"] for item in failed],
        "skips": [
            {"id": item["id"], "reason": item["detail"]} for item in skipped
        ],
        "source_manifest": after,
        "source_manifest_stable": stable,
        "actual_inference": observation,
        "actual_inference_status": observation_status,
        "actual_observation_fresh": observation_fresh,
        "cleanup_blocker": cleanup_blocker,
        "tool_enforcement_exercised": tool_enforcement_exercised,
        "raw_test_log": str(log_path),
    }
    (evidence_dir / "gate-result.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (evidence_dir / "source-manifest.json").write_text(
        json.dumps(after, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return payload, exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the structured V02 or V04 gate")
    parser.add_argument("--evidence-dir", type=Path)
    parser.add_argument("--milestone", choices=("V02", "V04"), default="V02")
    parser.add_argument("--actual-only", action="store_true")
    arguments = parser.parse_args(argv)
    if arguments.actual_only and arguments.milestone != "V04":
        parser.error("--actual-only requires --milestone V04")
    evidence_dir = (
        Path(tempfile.mkdtemp(prefix=f"forksync-v0-{arguments.milestone.lower()}-")).resolve()
        if arguments.evidence_dir is None
        else arguments.evidence_dir.expanduser().resolve()
    )
    result, exit_code = run_gate(
        evidence_dir, milestone=arguments.milestone, actual_only=arguments.actual_only,
    )
    print(
        json.dumps(
            {
                "gate": result["gate"],
                "status": result["status"],
                "exit_code": exit_code,
                "evidence_dir": str(evidence_dir),
                "actual_inference_status": result["actual_inference_status"],
                "missing_tests": result["missing_tests"],
            },
            sort_keys=True,
        )
    )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
