"""Execute the corrected S01 gate once and write review evidence.

Run from the repository root:

    FORKSYNC_S01_RUNTIME_SOURCE=... \
    FORKSYNC_S01_RUNTIME_SHA256=... \
    FORKSYNC_S01_RUNTIME_VERSION=... \
    PYTHONPATH=src python -m tests.runtime.s01_evidence
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from forksync.ids import content_sha256
from forksync.runtime.registration import (
    inspect_dependency_closure,
    observe_source_identity,
)
from tests.runtime.test_compatibility_gate import (
    DEFAULT_CANDIDATE,
    MAINTAINED_ROOTS,
    actual_input_state,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
S01_MODULES = [
    "tests.runtime.test_runtime_identity",
    "tests.runtime.test_runtime_launch",
    "tests.runtime.test_readiness",
    "tests.runtime.test_http",
    "tests.runtime.test_compatibility_gate",
]
S00_MODULES = [
    "tests.unit.test_ids",
    "tests.unit.test_errors",
    "tests.unit.test_config",
    "tests.unit.test_cli",
    "tests.unit.test_state_db",
    "tests.unit.test_state_artifacts",
    "tests.unit.test_state_journal",
    "tests.unit.test_state_dispatch_attempts",
    "tests.unit.test_state_locks",
    "tests.unit.test_state_repositories",
    "tests.contract.test_foundation_gate",
    "tests.integration.test_foundation_restart",
]
REQUIRED_IDENTITIES = {
    "tests.runtime.test_runtime_identity": [
        "tests.runtime.test_runtime_identity.RuntimeRegistrationTests."
        "test_controller_copy_registers_verified_independent_installation",
        "tests.runtime.test_runtime_identity.RuntimeRegistrationTests."
        "test_legacy_s00_identity_cannot_authorize_launch",
        "tests.runtime.test_runtime_identity.RuntimeRegistrationTests."
        "test_changed_executable_and_closure_are_distinguished",
        "tests.runtime.test_runtime_identity.RuntimeRegistrationTests."
        "test_dependency_inside_maintained_root_is_rejected",
    ],
    "tests.runtime.test_runtime_launch": [
        "tests.runtime.test_runtime_launch.LaunchCustodyTests."
        "test_actual_owned_process_and_authenticated_info",
        "tests.runtime.test_runtime_launch.LaunchCustodyTests."
        "test_unapproved_configuration_file_blocks_launch",
        "tests.runtime.test_runtime_launch.LaunchCustodyTests."
        "test_surviving_owned_child_is_a_cleanup_blocker",
        "tests.runtime.test_runtime_launch.LaunchCustodyTests."
        "test_superseded_registration_cannot_launch_through_stale_record",
    ],
    "tests.runtime.test_readiness": [
        "tests.runtime.test_readiness.ReadinessTests."
        "test_wildcard_listener_is_rejected",
        "tests.runtime.test_readiness.ReadinessTests."
        "test_wrong_process_executable_is_rejected",
        "tests.runtime.test_readiness.ReadinessTests."
        "test_changed_trusted_source_is_rejected",
        "tests.runtime.test_readiness.ReadinessTests."
        "test_wrong_password_not_rejected_fails_readiness",
    ],
    "tests.runtime.test_http": [
        "tests.runtime.test_http.HTTPClientTests."
        "test_provider_qualified_model_identities_are_preserved",
        "tests.runtime.test_http.HTTPClientTests."
        "test_duplicate_json_object_keys_are_rejected",
        "tests.runtime.test_http.HTTPClientTests."
        "test_slow_stream_cannot_extend_past_the_request_deadline",
    ],
    "tests.runtime.test_compatibility_gate": [
        "tests.runtime.test_compatibility_gate."
        "DeterministicCompatibilityGateTests."
        "test_complete_non_inference_compatibility_pipeline",
        "tests.runtime.test_compatibility_gate.ActualInputParsingTests."
        "test_misleading_username_override_is_ignored",
    ],
}
ACTUAL_TEST = (
    "tests.runtime.test_compatibility_gate."
    "ActualRuntimeCompatibilityGateTests."
    "test_actual_runtime_non_inference_compatibility"
)
PRIOR_EVIDENCE = Path(
    "/var/folders/yg/jt10cw_114z0fdrh_bmbzlsh0000gn/T/"
    "forksync-001-s01-os6to6n3"
)
PROTECTED = {
    "spec.md": (
        "specs/001-autonomous-fork-maintenance/spec.md",
        "0c9dbd8ec3f9ade7b2179c86a8718da4abaa2cea088fba4f85d9afeec33912c1",
    ),
    "constitution": (
        ".specify/memory/constitution.md",
        "fd1bbb41628e304359661102e4b041708480ece5341941ef4fa8a19591777028",
    ),
    "plan.md": (
        "specs/001-autonomous-fork-maintenance/plan.md",
        "536c40d488228eb765940a3387bd9ecb2cf4e781ac3c58f68e6cfd1ffac0f020",
    ),
    "data-model.md": (
        "specs/001-autonomous-fork-maintenance/data-model.md",
        "65c2c6155938a073332624af3fe11eaf783c195d48a117ed02c23413fbb796f0",
    ),
    "tasks.md initial": (
        "specs/001-autonomous-fork-maintenance/tasks.md",
        "d0b3898a49a55a6736742169152d6b32c701c26c706e06e8fa67f36a7eaf21fb",
    ),
}
VERBOSE_RE = re.compile(
    r"^(test_\S+) \((\S+)\) \.\.\. "
    r"(ok|FAIL|ERROR|skipped|expected failure|unexpected success)(.*)$"
)
ALLOWED_REQUEST_SHAPES = {"/api/info", "/api/model", "/api/command"}
EXPECTED_FOUNDATION_SHA256 = (
    "a3de5a406626699aad820618913a2b0483c66aa6de064aa842c3b023b989517b"
)
FOUNDATION_SOURCE_PREFIXES = (
    "src/forksync/__init__.py",
    "src/forksync/__main__.py",
    "src/forksync/cli.py",
    "src/forksync/config.py",
    "src/forksync/errors.py",
    "src/forksync/ids.py",
    "src/forksync/state/",
    "tests/unit/",
    "tests/contract/test_foundation_gate.py",
    "tests/integration/test_foundation_restart.py",
    "tests/fixtures/",
    "pyproject.toml",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _parse_verbose(
    output: str, modules: list[str]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    per_module: dict[str, dict[str, int]] = {
        module: {"total": 0, "ok": 0, "failure": 0, "error": 0, "skip": 0}
        for module in modules
    }
    identities: list[dict[str, Any]] = []
    for line in output.splitlines():
        match = VERBOSE_RE.match(line)
        if not match:
            continue
        test_name, target, status, remainder = match.groups()
        module = next(
            (item for item in modules if target.startswith(item + ".")), None
        )
        if module is None:
            continue
        identities.append(
            {
                "test": target,
                "status": status,
                "detail": remainder.strip(),
            }
        )
        per_module[module]["total"] += 1
        if status == "ok":
            per_module[module]["ok"] += 1
        elif status == "FAIL":
            per_module[module]["failure"] += 1
        elif status == "ERROR":
            per_module[module]["error"] += 1
        elif status == "skipped":
            per_module[module]["skip"] += 1
    totals = {
        key: sum(module[key] for module in per_module.values())
        for key in ("total", "ok", "failure", "error", "skip")
    }
    complete = totals["total"] > 0 and all(
        module["total"] > 0 for module in per_module.values()
    )
    return (
        {
            "modules": per_module,
            "totals": totals,
            "complete": complete,
            "status": (
                "pass"
                if complete
                and totals["failure"] == 0
                and totals["error"] == 0
                else "fail"
            ),
        },
        identities,
    )


def classify_gate_result(
    *,
    s01: dict[str, Any],
    actual_evidence: dict[str, Any] | None,
    actual_inputs: dict[str, Any],
    required_identities: dict[str, list[str]],
    source_manifest_hash: str,
    source_manifest_stable: bool,
    foundation_reference: dict[str, Any],
) -> dict[str, Any]:
    reasons: list[str] = []
    if not source_manifest_stable:
        reasons.append("source manifest changed during gate execution")
    if len(source_manifest_hash) != 64:
        reasons.append("source manifest hash is not applicable")
    if foundation_reference.get("status") != "referenced_pass":
        reasons.append("foundation evidence reference is not applicable")
    if not foundation_reference.get("verified_file_hash"):
        reasons.append("foundation evidence file hash is not the accepted identity")
    if not foundation_reference.get("result_verified"):
        reasons.append("foundation evidence result is not 209/209 PASS")
    if not foundation_reference.get("source_applicable"):
        reasons.append("foundation source identities do not match current sources")
    if s01.get("returncode") != 0:
        reasons.append(f"S01 subprocess exited {s01.get('returncode')}")
    if s01.get("status") != "pass":
        reasons.append("S01 per-module results are incomplete or failing")
    for module, names in required_identities.items():
        module_counts = s01.get("modules", {}).get(module, {})
        if not module_counts.get("total"):
            reasons.append(f"mandatory module produced no tests: {module}")
        observed = {
            item["test"]: item["status"]
            for item in s01.get("test_identities", [])
        }
        for name in names:
            if name not in observed:
                reasons.append(f"missing decisive identity: {name}")
            elif observed[name] != "ok":
                reasons.append(
                    f"decisive identity did not pass: {name} ({observed[name]})"
                )

    counts: dict[str, int] = {}
    for item in s01.get("test_identities", []):
        test = item["test"]
        status = item["status"]
        counts[test] = counts.get(test, 0) + 1
        if status == "ok":
            continue
        if test == ACTUAL_TEST and status == "skipped":
            continue
        reasons.append(f"mandatory identity is not successful: {test} ({status})")
    duplicates = sorted(name for name, count in counts.items() if count > 1)
    if duplicates:
        reasons.append("duplicate test identities: " + ", ".join(duplicates))

    if reasons:
        return {
            "status": "fail",
            "exit_code": 1,
            "reasons": reasons,
        }

    input_status = actual_inputs.get("status")
    actual_count = counts.get(ACTUAL_TEST, 0)
    actual_status = next(
        (
            item["status"]
            for item in s01.get("test_identities", [])
            if item["test"] == ACTUAL_TEST
        ),
        None,
    )
    if input_status != "ready":
        if actual_count > 1:
            return {
                "status": "fail",
                "exit_code": 1,
                "reasons": ["duplicate actual-runtime test identities"],
            }
        return {
            "status": "hold",
            "exit_code": 3,
            "reasons": [
                f"actual compatibility inputs are {input_status}: "
                f"{actual_inputs.get('reason', '')}"
            ],
        }
    if actual_count != 1:
        return {
            "status": "hold",
            "exit_code": 3,
            "reasons": [
                "successful actual gate requires exactly one actual-runtime "
                f"test identity; observed {actual_count}"
            ],
        }
    if actual_status != "ok":
        return {
            "status": "hold",
            "exit_code": 3,
            "reasons": [
                f"actual compatibility test did not execute successfully: "
                f"{actual_status}"
            ],
        }
    if actual_evidence is None:
        return {
            "status": "hold",
            "exit_code": 3,
            "reasons": ["actual compatibility produced no durable evidence"],
        }
    observed_actual_status = actual_evidence.get("status")
    if observed_actual_status == "fail":
        return {
            "status": "fail",
            "exit_code": 1,
            "reasons": [
                "actual compatibility test failed: "
                + json.dumps(actual_evidence.get("failure", {}), sort_keys=True)
            ],
        }
    if observed_actual_status != "pass":
        return {
            "status": "hold",
            "exit_code": 3,
            "reasons": [
                f"actual compatibility status is {observed_actual_status!r}"
            ],
        }
    cleanup = actual_evidence.get("cleanup") or {}
    if cleanup.get("status") != "terminated":
        return {
            "status": "hold",
            "exit_code": 3,
            "reasons": [f"actual cleanup is unresolved: {cleanup}"],
        }
    shapes = set(actual_evidence.get("request_shapes", []))
    if not shapes or not shapes.issubset(ALLOWED_REQUEST_SHAPES):
        return {
            "status": "hold",
            "exit_code": 3,
            "reasons": [f"unexpected actual request shapes: {sorted(shapes)}"],
        }
    return {"status": "pass", "exit_code": 0, "reasons": []}


def _run_gate(
    modules: list[str],
    *,
    evidence: Path,
    stdout_name: str,
    stderr_name: str,
    log_name: str,
) -> dict[str, Any]:
    argv = [sys.executable, "-m", "unittest", *modules, "-v"]
    environment = dict(os.environ)
    environment["PYTHONPATH"] = str(REPO_ROOT / "src")
    environment["FORKSYNC_S01_EVIDENCE_DIR"] = str(evidence)
    completed = subprocess.run(
        argv,
        cwd=REPO_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=1800,
    )
    _write(evidence / stdout_name, completed.stdout)
    _write(evidence / stderr_name, completed.stderr)
    _write(evidence / log_name, completed.stdout + completed.stderr)
    parsed, identities = _parse_verbose(
        completed.stdout + completed.stderr, modules
    )
    return {
        "argv": argv,
        "cwd": str(REPO_ROOT),
        "returncode": completed.returncode,
        "modules": parsed["modules"],
        "totals": parsed["totals"],
        "complete": parsed["complete"],
        "status": parsed["status"],
        "test_identities": identities,
    }


def _source_manifest() -> dict[str, Any]:
    listed = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
    ).stdout
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "-z"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
    ).stdout
    names = {
        name
        for name in (listed + untracked).decode("utf-8").split("\0")
        if name and not name.endswith(".pyc") and "__pycache__" not in name
    }
    files = []
    for name in sorted(names):
        path = REPO_ROOT / name
        if not path.is_file():
            continue
        files.append(
            {
                "path": name,
                "sha256": _sha256(path),
                "size": path.stat().st_size,
            }
        )
    encoded = json.dumps(files, sort_keys=True, separators=(",", ":"))
    protected = {}
    for label, (name, expected) in PROTECTED.items():
        actual = _sha256(REPO_ROOT / name)
        entry = {
            "path": name,
            "expected": expected,
            "actual": actual,
            "match": actual == expected,
        }
        if label == "tasks.md initial":
            entry["note"] = (
                "expected is the initial generated Tasks identity; the working "
                "file changed only by authorized T001-T013 and T046-T050 markers"
            )
        protected[label] = entry
    return {
        "files": files,
        "file_count": len(files),
        "manifest_hash": content_sha256(encoded.encode("utf-8")),
        "protected": protected,
    }


def _runtime_observations(
    actual_evidence: dict[str, Any] | None,
    *,
    input_state: dict[str, Any],
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "input_state": input_state,
        "actual": actual_evidence,
    }
    deterministic_path = _evidence_current / "deterministic-runtime-observations.json"
    if deterministic_path.is_file():
        payload["deterministic_fixture"] = json.loads(
            deterministic_path.read_text(encoding="utf-8")
        )
    if actual_evidence is None:
        payload["status"] = "hold"
        payload["reason"] = (
            "actual compatibility evidence is absent; no runtime outcome is "
            "claimed"
        )
    else:
        payload["status"] = actual_evidence.get("status", "unknown")
    return payload


def _runtime_closure(input_state: dict[str, Any]) -> dict[str, Any]:
    source = (
        input_state.get("source")
        if input_state.get("status") == "ready"
        else str(DEFAULT_CANDIDATE)
    )
    try:
        observed = observe_source_identity(
            source, maintained_roots=MAINTAINED_ROOTS
        )
        closure = inspect_dependency_closure(
            source, maintained_roots=MAINTAINED_ROOTS
        )
    except Exception as exc:
        return {
            "status": "hold",
            "error": f"{type(exc).__name__}: {exc}",
            "source": source,
        }
    return {
        "status": "observed_read_only_not_authorized",
        "source": observed,
        "closure_hash": closure.closure_hash,
        "manifest": closure.document,
    }


def _foundation_source_applicability(
    current_manifest: dict[str, Any],
) -> tuple[bool, list[str]]:
    prior_manifest_path = PRIOR_EVIDENCE / "source-manifest.json"
    if not prior_manifest_path.is_file():
        return False, ["previous source manifest is unavailable"]
    prior = json.loads(prior_manifest_path.read_text(encoding="utf-8"))
    prior_files = {item["path"]: item["sha256"] for item in prior.get("files", [])}
    current_files = {
        item["path"]: item["sha256"]
        for item in current_manifest.get("files", [])
    }
    relevant = [
        path
        for path in current_files
        if any(
            path == prefix or path.startswith(prefix)
            for prefix in FOUNDATION_SOURCE_PREFIXES
        )
    ]
    mismatches = [
        path
        for path in relevant
        if prior_files.get(path) != current_files[path]
    ]
    return not mismatches, mismatches


def _foundation_reference(
    current_manifest: dict[str, Any],
) -> dict[str, Any]:
    path = PRIOR_EVIDENCE / "foundation-regression.json"
    if not path.is_file():
        return {
            "status": "unavailable",
            "reason": "previous foundation evidence is unavailable",
            "verified_file_hash": False,
            "result_verified": False,
            "source_applicable": False,
        }
    file_hash = _sha256(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    modules = payload.get("modules", {})
    totals = payload.get("totals", {})
    result_verified = (
        payload.get("returncode") == 0
        and payload.get("status") == "pass"
        and totals.get("total") == 209
        and totals.get("ok") == 209
        and totals.get("failure") == 0
        and totals.get("error") == 0
        and totals.get("skip") == 0
        and len(modules) == len(S00_MODULES)
        and all(module.get("total", 0) > 0 for module in modules.values())
    )
    source_applicable, mismatches = _foundation_source_applicability(
        current_manifest
    )
    verified_file_hash = file_hash == EXPECTED_FOUNDATION_SHA256
    status = (
        "referenced_pass"
        if verified_file_hash and result_verified and source_applicable
        else "invalid"
    )
    return {
        "status": status,
        "evidence_directory": str(PRIOR_EVIDENCE),
        "evidence_file": str(path),
        "evidence_sha256": file_hash,
        "expected_evidence_sha256": EXPECTED_FOUNDATION_SHA256,
        "verified_file_hash": verified_file_hash,
        "result_verified": result_verified,
        "source_applicable": source_applicable,
        "source_mismatches": mismatches,
        "totals": totals,
        "modules": modules,
        "returncode": payload.get("returncode"),
        "note": (
            "S00 source and assertions are unchanged by this S01 correction; "
            "the accepted 209-test foundation result is referenced rather than "
            "rerun"
        ),
    }


_evidence_current: Path


def main() -> int:
    global _evidence_current
    evidence = Path(tempfile.mkdtemp(prefix="forksync-001-s01-close-"))
    _evidence_current = evidence
    manifest_before = _source_manifest()
    s01 = _run_gate(
        S01_MODULES,
        evidence=evidence,
        stdout_name="gate.stdout.log",
        stderr_name="gate.stderr.log",
        log_name="gate.log",
    )
    source_manifest = _source_manifest()
    manifest_stable = (
        manifest_before["manifest_hash"] == source_manifest["manifest_hash"]
    )
    foundation = _foundation_reference(source_manifest)
    _write(
        evidence / "foundation-regression.json",
        json.dumps(foundation, indent=2, sort_keys=True) + "\n",
    )
    input_state = actual_input_state()
    actual_path = evidence / "actual-runtime-observations.json"
    actual_evidence = (
        json.loads(actual_path.read_text(encoding="utf-8"))
        if actual_path.is_file()
        else None
    )
    if actual_evidence is None:
        actual_evidence_for_gate = None
        _write(
            actual_path,
            json.dumps(
                {
                    "status": "hold",
                    "input_state": input_state,
                    "reason": (
                        "actual compatibility did not execute; no runtime "
                        "outcome is claimed"
                    ),
                    "request_shapes": [],
                    "cleanup": None,
                },
                indent=2,
                sort_keys=True,
            )
            + "\n",
        )
    else:
        actual_evidence_for_gate = actual_evidence
    classification = classify_gate_result(
        s01=s01,
        actual_evidence=actual_evidence_for_gate,
        actual_inputs=input_state,
        required_identities=REQUIRED_IDENTITIES,
        source_manifest_hash=source_manifest["manifest_hash"],
        source_manifest_stable=manifest_stable,
        foundation_reference=foundation,
    )
    observations = _runtime_observations(
        actual_evidence_for_gate, input_state=input_state
    )
    _write(
        evidence / "runtime-observations.json",
        json.dumps(observations, indent=2, sort_keys=True) + "\n",
    )
    closure = _runtime_closure(input_state)
    _write(
        evidence / "runtime-closure.json",
        json.dumps(closure, indent=2, sort_keys=True) + "\n",
    )
    _write(
        evidence / "source-manifest.json",
        json.dumps(source_manifest, indent=2, sort_keys=True) + "\n",
    )
    negative_controls = [
        item
        for item in s01["test_identities"]
        if any(
            word in item["test"].lower()
            for word in (
                "reject",
                "mismatch",
                "wrong",
                "missing",
                "legacy",
                "replacement",
                "collision",
                "deadline",
                "cleanup",
                "hold",
                "empty",
                "duplicate",
                "redirect",
                "bounded",
                "unapproved",
                "untrusted",
                "not_silently",
                "no_proxy",
                "does_not",
                "absent",
            )
        )
    ]
    evidence_names = [
        "gate.log",
        "gate.stdout.log",
        "gate.stderr.log",
        "foundation-regression.json",
        "source-manifest.json",
        "runtime-observations.json",
        "runtime-closure.json",
        "actual-runtime-observations.json",
    ]
    deterministic_path = evidence / "deterministic-runtime-observations.json"
    if deterministic_path.is_file():
        evidence_names.append("deterministic-runtime-observations.json")
    files_before_gate = {
        name: _sha256(evidence / name) for name in evidence_names
    }
    gate = {
        "evidence_format": 2,
        "generated_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
        "repository": str(REPO_ROOT),
        "cwd": str(REPO_ROOT),
        "exit_code": classification["exit_code"],
        "classification": classification,
        "s01": s01,
        "actual_input_state": input_state,
        "actual_runtime": observations,
        "runtime_closure": {
            "status": closure.get("status"),
            "closure_hash": closure.get("closure_hash"),
        },
        "foundation_regression": foundation,
        "negative_controls": negative_controls,
        "source_manifest_hash": source_manifest["manifest_hash"],
        "source_manifest_stable_during_gate": manifest_stable,
        "protected_identities": source_manifest["protected"],
        "environment": {
            "python": sys.version,
            "python_executable": sys.executable,
            "sqlite": sqlite3.sqlite_version,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "actual_inputs_present": input_state.get("status")
            not in {"absent"},
        },
        "evidence_files": files_before_gate,
        "limitations": [
            "actual protected inference is unproven",
            "Terra Low actual execution identity is unproven",
            "complete configuration-source isolation is unproven",
            "provider-route trust is unproven",
            "session permissions are unproven",
            "registered-command execution and argument safety are unproven",
            "current-turn terminal attribution is unproven",
            "focus behavior is unproven",
            "ambiguous runtime reconciliation is unproven",
            "complete FS1 acceptance is unproven",
            "S01 is not self-accepted",
        ],
    }
    _write(
        evidence / "gate.json",
        json.dumps(gate, indent=2, sort_keys=True) + "\n",
    )
    print(
        json.dumps(
            {
                "evidence_directory": str(evidence),
                "classification": classification,
                "exit_code": classification["exit_code"],
                "s01_totals": s01["totals"],
                "actual_status": observations["status"],
                "source_manifest_hash": source_manifest["manifest_hash"],
                "gate_sha256": _sha256(evidence / "gate.json"),
                "gate_log_sha256": _sha256(evidence / "gate.log"),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return int(classification["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
