"""Stage A single-endpoint end-to-end scenario (T017, scenario A).

This is the connected product scenario: ordinary onboarding of an existing F0,
exact initial validation/review/acceptance, selected-endpoint draft, a coherent
assignment performed by one implementation session, the exact final candidate,
final validation and fresh review, and actual promotion through the controller.

It uses the real approved OpenCode executable with the scripted provider (the
accepted M1/role-authority seam), a disposable Git repository, and the production
store/git_engine/native owners.  It is skipped unless the approved executable is
present, so it never blocks the mechanical gate.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any, Mapping

from forksync.git_engine import GitRepository
from forksync.knowledge import load_maintenance_knowledge
from forksync.maintenance import MaintenanceRequest, maintain
from forksync.outcomes import Hold
from forksync.project_inputs import (
    ExecutableInput,
    Limits,
    NativeProfileInput,
    ProjectInputs,
    ValidationAuthority,
)
from forksync.runtime.authority import NativeProfile, prepare_native_environment
from forksync.runtime.native import NativeProcess, verify_executable
from forksync.store import RepositoryLock, Store, accepted_ref_for
from tests.runtime.test_role_authority import (
    MAINTAINED_ROOTS,
    OPENCODE,
    OPENCODE_SHA256,
    OPENCODE_VERSION,
    latest_user_text,
    tool_results_after_user,
)
from tests.support.runtime_fixture import ScriptedProvider, ToolCall, text_reply, tool_reply

CONTRACT = "# Contract\n\nPreserve the fork customizations.\n"
KEEPERS = "# Keepers\n\n- KEEPER-1: request-local timing is preserved.\n"
SEAMS = "# Seams\n\n- The HTTP transport owns request timing.\n"

FEASIBILITY = json.dumps(
    {
        "schema_version": "1.0",
        "verdict": "feasible",
        "rationale": "The endpoint changes app.txt; direct adaptation preserves the keeper.",
        "assignments": [
            {
                "title": "Resolve app.txt",
                "edit_paths": ["app.txt"],
                "acceptance_criteria": "app.txt reflects the merged intent.",
                "closure_checks": [],
            }
        ],
        "hold": None,
    }
)


def _extract(pattern: str, text: str) -> str:
    match = re.search(pattern, text)
    return match.group(1) if match else ""


def build_responder():
    def responder(body: Mapping[str, Any]):
        user_text = latest_user_text(body)
        results = tool_results_after_user(body)
        if "Implement this ForkSync assignment" in user_text:
            if not results:
                return tool_reply(
                    ToolCall(
                        id="call_write_app",
                        name="write",
                        arguments={"path": "app.txt", "content": "resolved app\n"},
                    )
                )
            return text_reply("Assignment complete.")
        if "read-only planning role" in user_text:
            return text_reply(FEASIBILITY)
        if "Independently review" in user_text:
            return text_reply(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "verdict": "pass",
                        "findings": [],
                        "limitations": [],
                        "reviewed_candidate_commit": _extract(
                            r"Candidate commit: ([0-9a-f]+)", user_text
                        ),
                        "reviewed_candidate_tree": _extract(
                            r"Candidate tree: ([0-9a-f]+)", user_text
                        ),
                    }
                )
            )
        return text_reply("ok")

    return responder


def build_profile(route: str) -> NativeProfile:
    return NativeProfile(
        name="s3-e2e",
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


@unittest.skipUnless(
    OPENCODE.exists() and os.environ.get("FORKSYNC_S3_E2E", "1") == "1",
    "approved OpenCode executable is unavailable; end-to-end lane is HOLD",
)
class SingleEndpointEndToEndTests(unittest.TestCase):
    maxDiff = None

    def test_ordinary_onboarding_to_promotion(self) -> None:
        from tests.support.git_fixture import DisposableRepository

        repo = DisposableRepository()
        self.addCleanup(repo.close)
        checkout = repo.path

        # --- Disposable Git history with committed knowledge documents. ---
        def doc_digest(text: str) -> str:
            return hashlib.sha256(text.encode("utf-8")).hexdigest()

        repo.write("contract.md", CONTRACT.encode("utf-8"))
        repo.write("keepers.md", KEEPERS.encode("utf-8"))
        repo.write("seams.md", SEAMS.encode("utf-8"))
        repo.write(
            "knowledge.json",
            json.dumps(
                {
                    "documents": [
                        {"kind": "contract", "path": "contract.md", "sha256": doc_digest(CONTRACT)},
                        {"kind": "keepers", "path": "keepers.md", "sha256": doc_digest(KEEPERS)},
                        {"kind": "seams", "path": "seams.md", "sha256": doc_digest(SEAMS)},
                    ]
                },
                sort_keys=True,
            ).encode("utf-8"),
        )
        repo.write("app.txt", b"base\n")
        repo.write("sentinel.txt", b"unrelated sentinel\n")
        base = repo.commit("base")
        repo.switch("fork-source", create_from=base)
        repo.write("app.txt", b"fork customization\n")
        fork = repo.commit("fork")
        repo.switch("endpoint", create_from=base)
        repo.write("app.txt", b"endpoint change\n")
        endpoint = repo.commit("endpoint")
        repo.switch("main", create_from=fork)

        repository = GitRepository.open(checkout)
        store = Store(repo.root / "state.db")
        lock = RepositoryLock.acquire(checkout)

        provider = ScriptedProvider(build_responder())
        self.addCleanup(provider.close)
        profile = build_profile(provider.base_url)
        inputs = _inputs(checkout, profile, repo.root)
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
            process.client.wait_for_model(
                checkout,
                provider_id=profile.provider_id,
                model_id=profile.model_id,
                variant=profile.variant,
                deadline_seconds=60,
            )
            knowledge = load_maintenance_knowledge(
                checkout / "knowledge.json", authorized_root=checkout
            )
            outcome = maintain(
                store=store,
                lock=lock,
                repository=repository,
                inputs=inputs,
                profile=profile,
                client=process.client,
                knowledge=knowledge,
                request=MaintenanceRequest(
                    project_id="prj_s3e2e",
                    endpoint=endpoint,
                    target=None,
                    original_branch="main",
                    limits={"wall_seconds": 600, "turns": 30},
                    slice_review=False,
                    accepted_upstream_commit=base,
                    accepted_fork_commit=fork,
                ),
            )
            self.assertEqual(outcome.result, "target_reached", outcome.detail)
            evidence = outcome.evidence
            self.assertEqual(evidence["reached_upstream"], endpoint)
            self.assertEqual(evidence["acceptance_kind"], "migration")
            # The initial checkpoint accepted the exact imported fork.
            self.assertEqual(
                repository.ref_value(accepted_ref_for("prj_s3e2e")),
                evidence["candidate_commit"],
            )
            # The original fork branch is unchanged.
            self.assertEqual(repository.ref_value("refs/heads/main"), fork)
        finally:
            store.close()
            lock.release()


def _inputs(checkout: Path, profile: NativeProfile, root: Path) -> ProjectInputs:
    return ProjectInputs(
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
            startup_seconds=30, request_seconds=60, wait_seconds=120, shutdown_seconds=15
        ),
        knowledge_manifest=checkout / "knowledge.json",
        validation=ValidationAuthority(
            commands=(
                ("python3", "-c", "import pathlib,sys; sys.exit(0 if pathlib.Path('sentinel.txt').exists() else 1)"),
            )
        ),
    )


if __name__ == "__main__":
    unittest.main()
