"""Connected S3 scenario harness: real native binary, scripted provider, durable store.

This harness drives the product's real launch pattern - the pinned OpenCode
executable started against a scripted OpenAI-compatible provider on a loopback
socket - so the tests prove native tool authority and durable acceptance instead
of simulating them.  The scripted provider is the only stand-in: it decides what
the model does, and nothing in the harness can bypass validation, review or the
promotion checks.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from forksync.cli import ProductPaths
from forksync.git_engine import GitRepository
from forksync.maintenance import (
    RunRequest,
    recover_run,
    run_maintenance,
    status_document,
)
from forksync.project_inputs import (
    ExecutableInput,
    KeeperObligation,
    KeeperRelocation,
    Limits,
    NativeProfileInput,
    ProjectInputs,
    ValidationAuthority,
)
from forksync.store import Store
from tests.support.git_fixture import (
    ImportedPairFixture,
    KNOWLEDGE_DOCUMENTS,
    KNOWLEDGE_MANIFEST,
    build_imported_pair_fixture,
)
from tests.support.runtime_fixture import (
    ProviderReply,
    ScriptedProvider,
    ToolCall,
    text_reply,
    tool_reply,
)

# Pinned executable identity.  These are the same values the accepted S1 runtime
# proofs pin: the checkout's own OpenCode build, by digest and version string.
OPENCODE = Path(
    "/Users/do/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode"
)
OPENCODE_SHA256 = "c333302e75b3c4ddc7098871fa78f6becea1cc9800c681b8d7465b6cc308fe40"
OPENCODE_VERSION = "0.0.0-dev-v2.4.2-202612041351"

KEEPER_OBLIGATIONS = (
    KeeperObligation(keeper_id="keeper-script", path="keeper.sh"),
    KeeperObligation(keeper_id="shared-policy", path="policy.md"),
)

REVIEW_ANSWER_MARKER = "candidate_commit="


def edit_call_write(call_id: str, path: str, content: str) -> ToolCall:
    """One scripted ``write`` call: full content for one checkout path."""

    return ToolCall(
        id=call_id,
        name="write",
        arguments={"path": path, "content": content},
    )


def review_document_from(prompt: str) -> dict[str, Any]:
    """Build the reviewer's structured answer from the prompt it was given.

    The reviewer must bind the exact candidate commit and tree it was shown, so
    the harness parses those identities out of the prompt instead of inventing
    them: an answer bound to anything else would be rejected by the controller,
    which is exactly what the negative controls check.
    """

    commit = re.search(r"candidate_commit=([0-9a-f]{40})", prompt)
    tree = re.search(r"candidate_tree=([0-9a-f]{40})", prompt)
    if commit is None or tree is None:
        raise AssertionError("review prompt carries no candidate identity to bind")
    return {
        "candidate_commit": commit.group(1),
        "candidate_tree": tree.group(1),
        "assessment": "accept",
        "findings": [
            {
                "path": path,
                "commit": commit.group(1),
                "tree": tree.group(1),
                "obligation": "keeper obligations preserved while adopting upstream",
                "disposition": (
                    "the fork-only rule survives in policy.md and keeper.sh still "
                    "exists, so the adopted upstream text did not drop the obligation"
                ),
                "evidence": (
                    "policy.md and keeper.sh are present in the candidate tree with "
                    "fork content merged into upstream text"
                ),
            }
            for path in ("policy.md", "keeper.sh")
        ],
        "obligations": [
            {
                "keeper_id": "keeper-script",
                "path": "keeper.sh",
                "status": "adapted",
                "disposition": (
                    "keeper.sh is retained with the fork's own script body, so upstream "
                    "removal of the path did not remove the maintained behavior"
                ),
            },
            {
                "keeper_id": "shared-policy",
                "path": "policy.md",
                "status": "preserved",
                "disposition": (
                    "policy.md carries both the upstream policy text and the fork-only "
                    "rule in the candidate"
                ),
            },
        ],
    }


class S3Scenario:
    """One disposable product: fixture checkout, product paths, scripted provider.

    ``plan`` is the responder: it sees the protected prompt and either performs
    the planned writes through native tools or answers a review.  Everything the
    product decides - feasibility, obligations, validation, promotion - is
    computed by the product, never by the harness.
    """

    def __init__(
        self,
        *,
        testcase: Any,
        planned_writes: Mapping[str, str] | None = None,
        review_answer: str = "accept",
        limits: Limits | None = None,
        keeper_obligations: tuple[KeeperObligation, ...] = KEEPER_OBLIGATIONS,
        keeper_relocations: tuple[KeeperRelocation, ...] = (),
        review_mode: str = "final",
        validation_passes: bool = True,
        pair: bool = True,
    ) -> None:
        if not pair:
            raise AssertionError("S3 scenarios need the imported pair fixture")
        self.fixture: ImportedPairFixture = build_imported_pair_fixture()
        self.checkout = self.fixture.repository.path
        self.product_root = self.fixture.repository.root / "product"
        self.product_root.mkdir()
        self.native_root = self.product_root / "native"
        self.store_root = self.product_root / "state"
        self.store_root.mkdir()
        self.planned_writes = dict(planned_writes or DEFAULT_PLANNED_WRITES)
        self._review_answer = review_answer
        self.provider = ScriptedProvider(self._responder)
        self.profile_document = self._write_profile_document()
        self.validation_entry_point = self._write_validation_entry_point(
            passes=validation_passes
        )
        self.limits = limits or Limits(
            startup_seconds=20.0,
            request_seconds=30.0,
            wait_seconds=120.0,
            shutdown_seconds=10.0,
            max_slices=4,
            max_slice_paths=60,
            max_repair_rounds=1,
            max_evidence_bytes=96 * 1024,
            validation_timeout_seconds=120.0,
            max_model_turns=12,
            max_endpoint_attempts=1,
            max_promotions=1,
        )
        self.inputs = ProjectInputs(
            location=self.checkout,
            executable=self._executable_input(),
            profile=self._profile_input(),
            limits=self.limits,
            knowledge_manifest=self.checkout / KNOWLEDGE_MANIFEST,
            validation=ValidationAuthority(
                commands=(self._validation_command(),),
                timeout_seconds=120.0,
            ),
            approved_instruction_hashes=self._approved_instruction_hashes(),
            approved_ambient=self._approved_ambient(),
            keeper_obligations=keeper_obligations,
            keeper_relocations=keeper_relocations,
            review_mode=review_mode,
        )
        testcase.addCleanup(self.close)

    def close(self) -> None:
        self.provider.close()

    # --- scripted provider ----------------------------------------------------

    def _responder(self, body: Mapping[str, Any]) -> ProviderReply:
        messages = body.get("messages")
        prompt = ""
        if isinstance(messages, list):
            for message in reversed(messages):
                if isinstance(message, Mapping) and message.get("role") == "user":
                    content = message.get("content")
                    prompt = content if isinstance(content, str) else ""
                    break
        if REVIEW_ANSWER_MARKER in prompt and "Review whether this candidate" in prompt:
            document = review_document_from(prompt)
            document["assessment"] = self._review_answer
            if self._review_answer == "reject":
                document["obligations"] = []
                document["findings"] = [
                    {
                        "path": "policy.md",
                        "commit": document["candidate_commit"],
                        "tree": document["candidate_tree"],
                        "obligation": "fork-only rule",
                        "disposition": (
                            "the candidate's policy.md drops the fork-only rule, so the "
                            "obligation is not maintained"
                        ),
                        "evidence": "policy.md text contains only the upstream rule",
                    }
                ]
            return text_reply(json.dumps(document, sort_keys=True))
        calls = [
            edit_call_write(f"call_{index}", path, content)
            for index, (path, content) in enumerate(self.planned_writes.items())
        ]
        if calls:
            return tool_reply(*calls)
        return text_reply("No work planned for this assignment.")

    # --- product inputs -------------------------------------------------------

    def _write_profile_document(self) -> Path:
        document = {
            "name": "s03-scripted",
            "provider": {
                "id": "scripted",
                "package": "aisdk:@ai-sdk/openai-compatible",
                "settings": {
                    "apiKey": "test-key",
                    "baseURL": self.provider.base_url,
                },
                "models": {
                    "script-model": {
                        "name": "Script Model",
                        "capabilities": {
                            "tools": True,
                            "input": ["text"],
                            "output": ["text"],
                        },
                        "limit": {"context": 200_000, "output": 10_000},
                        "cost": {"input": 0, "output": 0},
                        "variants": [{"id": "xhigh"}],
                    }
                },
            },
            "model": "script-model",
            "variant": "xhigh",
            "route": self.provider.base_url,
            "roles": {
                "planning": "forksync-planner",
                "implementation": "forksync-implementation",
                "review": "forksync-reviewer",
            },
        }
        path = self.product_root / "profile.json"
        path.write_text(json.dumps(document, indent=2, sort_keys=True), encoding="utf-8")
        return path

    def _executable_input(self) -> ExecutableInput:
        return ExecutableInput(
            path=OPENCODE,
            sha256=OPENCODE_SHA256,
            version=OPENCODE_VERSION,
        )

    def _profile_input(self) -> NativeProfileInput:
        return NativeProfileInput(
            name="s03-scripted",
            root=self.native_root,
            provider_id="scripted",
            model_id="script-model",
            variant="xhigh",
            route=self.provider.base_url,
            roles={
                "planning": "forksync-planner",
                "implementation": "forksync-implementation",
                "review": "forksync-reviewer",
            },
            document_path=self.profile_document,
        )

    def _write_validation_entry_point(self, *, passes: bool) -> Path:
        """One approved validation entry point, owned by the operator.

        It checks the keeper obligations mechanically: the fork-only rule must
        still be in ``policy.md`` and ``keeper.sh`` must still exist.  A candidate
        that drops either fails the entry point, so acceptance cannot rest on the
        model's own account of what it did.
        """

        script = (
            "#!/bin/sh\n"
            "test -f keeper.sh || exit 1\n"
            + ("grep -q 'fork rule' policy.md || exit 1\n" if passes else "")
            + "exit 0\n"
        )
        path = self.product_root / "check-keepers.sh"
        path.write_text(script, encoding="utf-8")
        path.chmod(0o755)
        return path

    def _validation_command(self) -> tuple[str, ...]:
        return (str(self.validation_entry_point),)

    def _approved_instruction_hashes(self) -> dict[str, str]:
        """Approve the checkout's own instruction sources by exact identity."""

        approved: dict[str, str] = {}
        for name in ("AGENTS.md", "CLAUDE.md"):
            path = self.checkout / name
            if path.exists():
                approved[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        return approved

    def _approved_ambient(self) -> dict[str, str | None]:
        """Acknowledge pre-existing machine configuration the operator already has.

        ``~/.claude`` exists on this machine; approving it by path (any content)
        is the operator's statement that it does not participate in this project,
        not a product default.  Ambient isolation still runs for every other source.
        """

        approved: dict[str, str | None] = {}
        for name in (".claude", ".agents"):
            path = Path.home() / name
            if path.exists():
                approved[str(path)] = None
        return approved

    # --- product verbs ---------------------------------------------------------

    def store_path(self) -> Path:
        return ProductPaths(
            project_id=self.project_id(), store_root=self.store_root
        ).store_path()

    def project_id(self) -> str:
        return "prj_s03"

    def request(
        self,
        *,
        initial: bool = False,
        target: str | None = None,
        endpoint: str | None = None,
        initial_endpoint: str | None = None,
        supply_pair: bool = True,
    ) -> RunRequest:
        """Build one operator request against the fixture's identities."""

        fixture = self.fixture
        return RunRequest(
            project_id=self.project_id(),
            original_branch=fixture.original_branch,
            accepted_upstream=(
                fixture.upstream_base if initial and supply_pair else None
            ),
            accepted_fork=(fixture.imported_fork if initial and supply_pair else None),
            pinned_target=(
                target
                or (fixture.imported_upstream if initial else fixture.target)
            ),
            endpoint=endpoint,
            initial_endpoint=initial_endpoint,
        )

    def run(self, **overrides: Any) -> Any:
        """Run the product verb end to end and return its report."""

        return run_maintenance(
            inputs=self.inputs,
            request=overrides.get("request") or self.request(
                initial=overrides.get("initial", False),
                target=overrides.get("target"),
                endpoint=overrides.get("endpoint"),
                initial_endpoint=overrides.get("initial_endpoint"),
                supply_pair=overrides.get("supply_pair", True),
            ),
            store_path=self.store_path(),
        )

    def status(self) -> dict[str, Any]:
        return status_document(
            inputs=self.inputs,
            project_id=self.project_id(),
            store_path=self.store_path(),
        )

    def recover(self) -> Any:
        return recover_run(
            inputs=self.inputs,
            project_id=self.project_id(),
            store_path=self.store_path(),
        )

    def open_store(self) -> Store:
        """Open the durable store read-only for assertion."""

        return Store(self.store_path())

    def workspace(self) -> Any:
        return GitRepository.open(self.checkout).observe()

    def ref_value(self, ref: str) -> str | None:
        """Observe one ref without failing when it does not exist.

        Several assertions are about an ref that must *not* exist, so the
        fixture's raising helper is not usable here.
        """

        completed = self.fixture.repository.git(
            "show-ref", "--hash", ref, check=False
        )
        if completed.returncode == 0:
            return completed.stdout.decode("ascii").strip()
        if completed.returncode == 1:
            return None
        raise AssertionError(
            f"fixture ref observation failed: {completed.stderr!r}"
        )

    def branch_refs(self) -> tuple[str, ...]:
        return tuple(
            line
            for line in self.fixture.repository.git(
                "for-each-ref", "--format=%(refname)", "refs/heads"
            ).stdout.decode()
            .splitlines()
            if line
        )

    def set_planned_writes(self, writes: Mapping[str, str]) -> None:
        self.planned_writes = dict(writes)

    def set_review_answer(self, answer: str) -> None:
        self._review_answer = answer

    def provider_requests(self) -> list[dict[str, Any]]:
        """Every provider request the run actually made."""

        return self.provider.requests


DEFAULT_PLANNED_WRITES: dict[str, str] = {
    "policy.md": "upstream policy v3 plus fork rule\n",
    "keeper.sh": "#!/bin/sh\nfork keeper v3 with fork rule\n",
    "guide.md": "upstream guide v3\n",
    "target-only.md": "new upstream behavior to migrate\n",
}
