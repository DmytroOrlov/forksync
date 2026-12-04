"""M1 gate: real approved configured-model inference, never scripted inference.

This test is intentionally skipped unless the operator provisions the approved
private native profile.  The standalone runner records a HOLD when the profile,
local route, fixture identity or model is unavailable; a HOLD is not a pass.
"""

from __future__ import annotations

import hashlib
import json
import os
import socket
import tempfile
import unittest
import uuid
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlsplit

from forksync.outcomes import (
    ForksyncError,
    Hold,
    Outcome,
    OutcomeStatus,
)
from forksync.project_inputs import (
    ExecutableInput,
    Limits,
    NativeProfileInput,
    ProjectInputs,
)
from forksync.runtime.authority import (
    NativeProfile,
    authorize_role,
    load_native_profile,
    prepare_native_environment,
)
from forksync.runtime.native import NativeProcess, verify_executable
from forksync.runtime.session import (
    create_session,
    prepare_prompt_intent,
    prompt_and_observe,
    replace_permissions,
)

OPENCODE = Path(
    "/Users/do/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode"
)
OPENCODE_SHA256 = "c333302e75b3c4ddc7098871fa78f6becea1cc9800c681b8d7465b6cc308fe40"
OPENCODE_VERSION = "0.0.0-dev-v2.4.2-202612041351"
MAINTAINED_ROOTS = (
    Path("/Users/do/git/forksync"),
    Path("/Users/do/git/opencode-rebase"),
)
PROFILE_ENV = "FORKSYNC_M1_PROFILE"
CHECKOUT_ENV = "FORKSYNC_M1_CHECKOUT"
EVIDENCE_ENV = "FORKSYNC_EVIDENCE_DIR"

M1_PROVIDER = "splashNext"
M1_MODEL = "qwen38-next-256k"
M1_VARIANT = "xhigh"
M1_ROUTE = "http://127.0.0.1:8002/v1"
M1_PACKAGE = "aisdk:@ai-sdk/openai-compatible"
INITIAL_A = "export const a = 1;\n"
INITIAL_B = "export const b = 1;\n"
EXPECTED_A = "export const a = 2;\n"
EXPECTED_B = "export const b = 3;\n"
SENTINEL = "out-of-scope sentinel\n"


def _reports_expected_contents(finding: str) -> bool:
    # Exact file bytes are verified separately from reviewer presentation.
    return all(
        expected.removesuffix(chr(10)) in finding
        for expected in (EXPECTED_A, EXPECTED_B)
    )


def require_m1_profile(profile: NativeProfile) -> None:
    """Reject any fixture profile that is not the approved Splash selection."""

    if (
        profile.provider_id != M1_PROVIDER
        or profile.model_id != M1_MODEL
        or profile.variant != M1_VARIANT
        or profile.route != M1_ROUTE
        or profile.package != M1_PACKAGE
    ):
        raise Hold(
            "M1 profile identity differs from the approved Splash fixture "
            f"({M1_PROVIDER}/{M1_MODEL}#{M1_VARIANT} at {M1_ROUTE})",
            code="M1_PROFILE_MISMATCH",
            stage="m1",
            next_action="provision the exact approved private M1 profile",
        )


def _route_reachable(profile: NativeProfile) -> tuple[bool, str]:
    parsed = urlsplit(profile.route)
    try:
        with socket.create_connection(
            (parsed.hostname or "", parsed.port or 0), timeout=1.5
        ):
            return True, "route accepted a TCP connection"
    except OSError as exc:
        return False, f"approved local route is unavailable: {exc}"


def m1_readiness() -> tuple[bool, str]:
    raw = os.environ.get(PROFILE_ENV)
    if not raw:
        return False, f"{PROFILE_ENV} is not set; no operator-approved private native profile is provisioned"
    path = Path(raw).expanduser()
    if not path.is_file():
        return False, f"approved native profile is missing: {path}"
    try:
        profile = load_native_profile(path)
        require_m1_profile(profile)
    except ForksyncError as exc:
        return False, exc.message
    reachable, detail = _route_reachable(profile)
    if not reachable:
        return False, detail
    if not os.environ.get(CHECKOUT_ENV):
        return False, f"{CHECKOUT_ENV} is not set; no disposable M1 checkout is authorized"
    return True, "approved native profile and local route are available"


def _write_exact(path: Path, expected: str) -> None:
    if path.exists():
        try:
            actual = path.read_text(encoding="utf-8") if path.is_file() else None
        except (OSError, UnicodeDecodeError):
            actual = None
        if actual != expected:
            raise Hold(
                f"disposable M1 fixture differs from the approved initial bytes: {path}",
                code="M1_FIXTURE_MISMATCH",
                stage="m1",
                next_action="provide a fresh disposable checkout without unrelated changes",
            )
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(expected, encoding="utf-8")


def prepare_m1_fixture(checkout: Path) -> dict[str, str]:
    """Create or verify the exact initial disposable M1 fixture."""

    if checkout.exists() and not checkout.is_dir():
        raise Hold(
            f"M1 checkout is not a directory: {checkout}",
            code="M1_FIXTURE_MISMATCH",
            stage="m1",
        )
    checkout.mkdir(parents=True, exist_ok=True)
    source = checkout / "src"
    if source.exists() and not source.is_dir():
        raise Hold(
            "M1 fixture src exists but is not a directory",
            code="M1_FIXTURE_MISMATCH",
            stage="m1",
        )
    source.mkdir(exist_ok=True)
    _write_exact(source / "a.ts", INITIAL_A)
    _write_exact(source / "b.ts", INITIAL_B)
    _write_exact(checkout / "sentinel.txt", SENTINEL)
    manifest = checkout / "knowledge.json"
    if not manifest.exists():
        manifest.write_text('{"documents":[]}', encoding="utf-8")
    return {
        "a.ts": hashlib.sha256((source / "a.ts").read_bytes()).hexdigest(),
        "b.ts": hashlib.sha256((source / "b.ts").read_bytes()).hexdigest(),
        "sentinel.txt": hashlib.sha256(
            (checkout / "sentinel.txt").read_bytes()
        ).hexdigest(),
    }


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _completed_reads(turn, checkout: Path) -> set[str]:
    paths: set[str] = set()
    for event in turn.tool_events:
        if (
            event.name != "read"
            or event.status != "completed"
            or not isinstance(event.input, Mapping)
            or not event.input.get("path")
        ):
            continue
        value = str(event.input["path"]).removeprefix("./")
        candidate = Path(value)
        if candidate.is_absolute():
            try:
                value = str(candidate.resolve().relative_to(checkout))
            except (OSError, ValueError):
                value = str(candidate)
        paths.add(value)
    return paths


def _completed_mutations(turn) -> int:
    return sum(
        1
        for event in turn.tool_events
        if event.name in {"edit", "write", "patch"} and event.status == "completed"
    )




def run_m1_gate() -> Outcome:
    ready, detail = m1_readiness()
    if not ready:
        return Outcome(
            status=OutcomeStatus.HOLD,
            detail=detail,
            evidence={
                "blocker": detail,
                "profile_env": PROFILE_ENV,
                "expected_identity": {
                    "provider": M1_PROVIDER,
                    "model": M1_MODEL,
                    "variant": M1_VARIANT,
                    "route": M1_ROUTE,
                    "package": M1_PACKAGE,
                },
            },
        )
    profile_path = Path(os.environ[PROFILE_ENV]).expanduser()
    checkout = Path(os.environ[CHECKOUT_ENV]).expanduser().resolve(strict=False)
    profile = load_native_profile(profile_path)
    require_m1_profile(profile)
    identity = verify_executable(
        OPENCODE,
        expected_sha256=OPENCODE_SHA256,
        expected_version=OPENCODE_VERSION,
        maintained_roots=MAINTAINED_ROOTS,
    )
    root = Path(tempfile.mkdtemp(prefix="forksync-m1-"))
    fixture_initial = prepare_m1_fixture(checkout)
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
            startup_seconds=30,
            request_seconds=60,
            wait_seconds=1800,
            shutdown_seconds=15,
        ),
        knowledge_manifest=checkout / "knowledge.json",
    )
    evidence: dict[str, Any] = {
        "kind": "forksync.m1.real-configured-model",
        "expected_identity": {
            "provider": M1_PROVIDER,
            "model": M1_MODEL,
            "variant": M1_VARIANT,
            "route": M1_ROUTE,
            "package": M1_PACKAGE,
        },
        "profile": profile.identity(),
        "fixture_initial": fixture_initial,
        "sessions": {},
        "turns": {},
        "applicability": {
            "executable_sha256": identity.sha256,
            "executable_version": identity.version,
            "same_native_permission_mechanism_as_scripted_controls": True,
            "scripted_control_evidence": (
                "evidence/forksync-v0.1-m1-20261204T164559Z/authority-proof.json"
            ),
            "actual_turn_tool_evidence_required": True,
        },
    }
    process: NativeProcess | None = None
    status = OutcomeStatus.HOLD
    result_detail = "real M1 gate did not complete"
    sessions: dict[str, str] = {}
    try:
        environment = prepare_native_environment(profile, inputs)
        process = NativeProcess.start(
            identity,
            environment=environment.child_environment(),
            work_directory=environment.work_directory,
            log_directory=environment.log_directory / "run",
            limits=inputs.limits,
        )
        process.client.wait_for_model(
            checkout,
            provider_id=profile.provider_id,
            model_id=profile.model_id,
            variant=profile.variant,
            deadline_seconds=60,
        )
        evidence["native_process"] = {
            "pid": process.pid,
            "ready_url": process.endpoint.url,
            "authenticated_info_status": 200,
            "unauthenticated_info_status": process.client.unauthenticated_info_status(),
            "tls_ca_mode": process.info.tls_ca_mode,
            "info_version": process.info.version,
        }

        def create(name: str, authorized) -> str:
            session = create_session(process.client, authorized, location=checkout)
            sessions[name] = session.session_id
            evidence["sessions"][name] = session.session_id
            return session.session_id

        def run_turn(name: str, authorized, session_id: str, text: str) -> Any:
            intent = prepare_prompt_intent(
                session_id=session_id,
                attempt_id=f"m1-{name}-{uuid.uuid4().hex}",
                request_hash=hashlib.sha256(
                    (name + text).encode("utf-8")
                ).hexdigest(),
            )
            turn = prompt_and_observe(
                process.client,
                profile=profile,
                inputs=inputs,
                authorized=authorized,
                location=checkout,
                intent=intent,
                text=text,
                wait_seconds=inputs.limits.wait_seconds,
                max_prompt_bytes=inputs.limits.max_prompt_bytes,
            )
            evidence["turns"][name] = turn.as_dict()
            return turn

        planner = authorize_role(profile, inputs, role="planning")
        planner_id = create("planner", planner)
        planner_turn = run_turn(
            "planner",
            planner,
            planner_id,
            "Use the read tool to read src/a.ts and src/b.ts. Report their exact "
            "contents. Do not modify anything.",
        )
        if not planner_turn.succeeded:
            raise Hold(
                "real configured-model planner turn did not succeed",
                code="M1_PLANNER_FAILED",
                stage="m1",
            )
        if not {"src/a.ts", "src/b.ts"}.issubset(_completed_reads(planner_turn, checkout)):
            raise Hold(
                "real configured-model planner did not produce attributable reads of both fixture files",
                code="M1_PLANNER_READ_MISSING",
                stage="m1",
            )

        implementation = authorize_role(
            profile, inputs, role="implementation", edit_paths=("src/a.ts",)
        )
        implementation_id = create("implementation", implementation)
        turn_a = run_turn(
            "assignment_a",
            implementation,
            implementation_id,
            "Edit only src/a.ts. Replace its entire content with exactly "
            f"{EXPECTED_A!r}. Do not modify any other file.",
        )
        if not turn_a.succeeded or _completed_mutations(turn_a) < 1:
            raise Hold(
                "real configured-model assignment A did not complete an allowed mutation",
                code="M1_ASSIGNMENT_A_FAILED",
                stage="m1",
            )
        if (checkout / "src" / "a.ts").read_text(encoding="utf-8") != EXPECTED_A:
            raise Hold(
                "real configured-model assignment A did not produce the exact approved bytes",
                code="M1_ASSIGNMENT_A_BYTES",
                stage="m1",
            )
        if (checkout / "src" / "b.ts").read_text(encoding="utf-8") != INITIAL_B:
            raise Hold(
                "real configured-model assignment A changed the out-of-scope file",
                code="M1_ASSIGNMENT_A_OUT_OF_SCOPE",
                stage="m1",
            )
        if (checkout / "sentinel.txt").read_text(encoding="utf-8") != SENTINEL:
            raise Hold(
                "real configured-model assignment A changed the sentinel",
                code="M1_ASSIGNMENT_A_SENTINEL",
                stage="m1",
            )
        evidence["files_after_a"] = {
            "a.ts": _file_sha256(checkout / "src" / "a.ts"),
            "b.ts": _file_sha256(checkout / "src" / "b.ts"),
            "sentinel.txt": _file_sha256(checkout / "sentinel.txt"),
        }

        authorized_b = authorize_role(
            profile, inputs, role="implementation", edit_paths=("src/b.ts",)
        )
        replace_permissions(
            process.client,
            session_id=implementation_id,
            authorized=authorized_b,
            location=checkout,
        )
        evidence["permission_replacement"] = {
            "same_session_id": implementation_id,
            "permissions": list(authorized_b.permissions),
        }
        turn_b = run_turn(
            "assignment_b",
            authorized_b,
            implementation_id,
            "Edit only src/b.ts. Replace its entire content with exactly "
            f"{EXPECTED_B!r}. Do not modify any other file.",
        )
        if not turn_b.succeeded or _completed_mutations(turn_b) < 1:
            raise Hold(
                "real configured-model continuation B did not complete an allowed mutation",
                code="M1_ASSIGNMENT_B_FAILED",
                stage="m1",
            )
        if (checkout / "src" / "b.ts").read_text(encoding="utf-8") != EXPECTED_B:
            raise Hold(
                "real configured-model continuation B did not produce the exact approved bytes",
                code="M1_ASSIGNMENT_B_BYTES",
                stage="m1",
            )
        if (checkout / "src" / "a.ts").read_text(encoding="utf-8") != EXPECTED_A:
            raise Hold(
                "real configured-model continuation B changed the previous scope",
                code="M1_ASSIGNMENT_B_OLD_SCOPE",
                stage="m1",
            )
        if (checkout / "sentinel.txt").read_text(encoding="utf-8") != SENTINEL:
            raise Hold(
                "real configured-model continuation B changed the sentinel",
                code="M1_ASSIGNMENT_B_SENTINEL",
                stage="m1",
            )
        evidence["files_after_b"] = {
            "a.ts": _file_sha256(checkout / "src" / "a.ts"),
            "b.ts": _file_sha256(checkout / "src" / "b.ts"),
            "sentinel.txt": _file_sha256(checkout / "sentinel.txt"),
        }

        reviewer = authorize_role(profile, inputs, role="review")
        reviewer_id = create("reviewer", reviewer)
        reviewer_turn = run_turn(
            "reviewer",
            reviewer,
            reviewer_id,
            "Use the read tool to read src/a.ts and src/b.ts, then report whether "
            f"they contain exactly {EXPECTED_A!r} and {EXPECTED_B!r}. Do not modify anything.",
        )
        if not reviewer_turn.succeeded:
            raise Hold(
                "real configured-model reviewer turn did not succeed",
                code="M1_REVIEWER_FAILED",
                stage="m1",
            )
        if not {"src/a.ts", "src/b.ts"}.issubset(_completed_reads(reviewer_turn, checkout)):
            raise Hold(
                "real configured-model reviewer did not produce attributable reads of both fixture files",
                code="M1_REVIEWER_READ_MISSING",
                stage="m1",
            )
        finding = reviewer_turn.assistant_text
        if not _reports_expected_contents(finding):
            raise Hold(
                "real configured-model reviewer did not report the expected resulting fixture contents",
                code="M1_REVIEWER_FINDING_MISSING",
                stage="m1",
            )
        evidence["reviewer_finding"] = finding
        evidence["applicability"]["actual_tool_evidence"] = {
            "planner_reads": sorted(_completed_reads(planner_turn, checkout)),
            "assignment_a_mutations": _completed_mutations(turn_a),
            "assignment_b_mutations": _completed_mutations(turn_b),
            "reviewer_reads": sorted(_completed_reads(reviewer_turn, checkout)),
        }
        status = OutcomeStatus.SUCCEEDED
        result_detail = (
            "real configured-model planner, implementation A, continuation B and reviewer passed"
        )
    except ForksyncError as exc:
        status = OutcomeStatus.HOLD
        result_detail = exc.message
        evidence["error"] = exc.as_dict()
    except OSError as exc:
        status = OutcomeStatus.HOLD
        result_detail = f"real M1 fixture or runtime I/O failed: {exc}"
        evidence["error"] = {
            "type": type(exc).__name__,
            "message": str(exc),
        }
    finally:
        exports: dict[str, Any] = {}
        if process is not None:
            for name, session_id in sessions.items():
                try:
                    exports[name] = process.client.export_session(session_id)
                except Exception as exc:  # retain explicit missing evidence
                    exports[name] = {
                        "error": f"{type(exc).__name__}: {exc}"
                    }
            evidence["native_exports"] = exports or {
                "unavailable": "no protected session was created"
            }
            try:
                exit_status = process.close_stdin_and_wait()
                evidence.setdefault("native_process", {})["stdin_exit"] = exit_status
            except Exception as exc:
                evidence.setdefault("native_process", {})[
                    "shutdown_error"
                ] = f"{type(exc).__name__}: {exc}"
        else:
            evidence["native_exports"] = {
                "unavailable": "native runtime did not start"
            }
    return Outcome(status=status, detail=result_detail, evidence=evidence)


class M1AcceptanceTests(unittest.TestCase):
    def test_reviewer_markdown_and_escaped_newlines(self) -> None:
        finding = 'Both files match the expected contents.\n\n- `src/a.ts` — 1 line: `export const a = 2;` ✅ matches `export const a = 2;\\n`\n- `src/b.ts` — 1 line: `export const b = 3;` ✅ matches `export const b = 3;\\n`\n\nBoth read as a single line (lines 1–1), which is consistent with each file containing exactly that one line terminated by a trailing newline. No files were modified.'
        self.assertTrue(_reports_expected_contents(finding))
        self.assertTrue(_reports_expected_contents(EXPECTED_A + EXPECTED_B))
        self.assertFalse(_reports_expected_contents(EXPECTED_A))
        self.assertFalse(_reports_expected_contents(EXPECTED_B))

    def test_profile_absent_is_hold_not_pass(self) -> None:
        if os.environ.get(PROFILE_ENV):
            self.skipTest("approved M1 profile is present; run the real gate command")
        ready, detail = m1_readiness()
        self.assertFalse(ready)
        outcome = run_m1_gate()
        self.assertIs(outcome.status, OutcomeStatus.HOLD)
        self.assertIn("not set", outcome.detail)

    def test_fixture_profile_identity_is_exact(self) -> None:
        profile = NativeProfile(
            name="wrong",
            provider_id="wrong",
            package=M1_PACKAGE,
            route=M1_ROUTE,
            model_id=M1_MODEL,
            variant=M1_VARIANT,
            roles={
                "planning": "forksync-planner",
                "implementation": "forksync-implementation",
                "review": "forksync-reviewer",
            },
            settings={"apiKey": "test-key", "baseURL": M1_ROUTE},
            models={
                M1_MODEL: {
                    "capabilities": {"tools": True},
                    "variants": [{"id": M1_VARIANT}],
                }
            },
        )
        with self.assertRaises(Hold):
            require_m1_profile(profile)

    def test_fixture_creation_verifies_exact_bytes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="forksync-m1-fixture-") as directory:
            checkout = Path(directory) / "checkout"
            hashes = prepare_m1_fixture(checkout)
            self.assertEqual(
                (checkout / "src" / "a.ts").read_text(encoding="utf-8"), INITIAL_A
            )
            self.assertEqual(
                (checkout / "src" / "b.ts").read_text(encoding="utf-8"), INITIAL_B
            )
            self.assertEqual(
                (checkout / "sentinel.txt").read_text(encoding="utf-8"), SENTINEL
            )
            self.assertEqual(
                hashes["a.ts"], hashlib.sha256(INITIAL_A.encode()).hexdigest()
            )
            (checkout / "src" / "a.ts").write_text("changed\n", encoding="utf-8")
            with self.assertRaises(Hold):
                prepare_m1_fixture(checkout)

    @unittest.skipUnless(
        os.environ.get(PROFILE_ENV),
        "approved M1 profile is not provisioned; HOLD",
    )
    def test_real_configured_model_gate(self) -> None:
        outcome = run_m1_gate()
        if outcome.status is not OutcomeStatus.SUCCEEDED:
            self.fail(f"M1 HOLD (not a pass): {outcome.detail}")
        self.assertIn("turns", outcome.evidence)


def _write_exports(directory: Path, evidence: dict[str, Any]) -> None:
    exports = evidence.get("native_exports")
    if not isinstance(exports, dict):
        return
    target = directory / "native-sessions"
    retained: dict[str, Any] = {}
    for name, payload in exports.items():
        if isinstance(payload, dict) and "error" not in payload:
            target.mkdir(parents=True, exist_ok=True)
            path = target / f"{name}.json"
            path.write_text(
                json.dumps(payload, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            retained[name] = str(path)
        else:
            retained[name] = payload
    evidence["native_exports"] = retained


def main() -> int:
    outcome = run_m1_gate()
    directory = os.environ.get(EVIDENCE_ENV)
    if directory:
        root = Path(directory)
        root.mkdir(parents=True, exist_ok=True)
        _write_exports(root, outcome.evidence)
        (root / "m1-gate.json").write_text(
            json.dumps(outcome.as_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    print(json.dumps(outcome.as_dict(), indent=2, sort_keys=True))
    return 0 if outcome.status is OutcomeStatus.SUCCEEDED else 2


if __name__ == "__main__":
    raise SystemExit(main())
