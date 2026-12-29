"""Connected CLI harness for the S3 product scenarios.

Builds a disposable Git history with committed knowledge documents, writes the
operator inputs and native profile JSON documents, and drives the public CLI.
The native lane uses the real approved executable with the scripted provider
(the accepted M1/role-authority seam); it never performs real inference.
"""

from __future__ import annotations

import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

from forksync import cli
from tests.runtime.test_role_authority import (
    OPENCODE,
    OPENCODE_SHA256,
    OPENCODE_VERSION,
)
from tests.support.git_fixture import DisposableRepository
from tests.support.runtime_fixture import ScriptedProvider
from tests.support.s3_native import (
    write_knowledge,
    inputs_document,
    profile_document,
)

# Default approved validation: the resolved file must exist and contain no
# conflict markers.  This is a real controller-run check, not a model claim.
DEFAULT_VALIDATION = (
    (
        "python3",
        "-c",
        "import pathlib,sys; p=pathlib.Path('app.txt'); "
        "sys.exit(0 if p.exists() and b'<<<<<<<' not in p.read_bytes() else 1)",
    ),
)


def build_history(
    repo: DisposableRepository,
    *,
    base_files: dict[str, bytes],
    fork_changes: dict[str, bytes],
    endpoint1_changes: dict[str, bytes],
    endpoint2_changes: dict[str, bytes] | None = None,
) -> dict[str, str]:
    """Build base -> (fork, endpoint1 -> endpoint2) history."""
    for path, content in base_files.items():
        repo.write(path, content)
    base = repo.commit("base")
    repo.switch("fork-source", create_from=base)
    for path, content in fork_changes.items():
        repo.write(path, content)
    fork = repo.commit("fork")
    repo.switch("endpoint1", create_from=base)
    for path, content in endpoint1_changes.items():
        repo.write(path, content)
    endpoint1 = repo.commit("endpoint1")
    endpoint2 = ""
    if endpoint2_changes is not None:
        repo.switch("endpoint2", create_from=endpoint1)
        for path, content in endpoint2_changes.items():
            repo.write(path, content)
        endpoint2 = repo.commit("endpoint2")
    repo.switch("main", create_from=fork)
    return {
        "base": base,
        "fork": fork,
        "endpoint1": endpoint1,
        "endpoint2": endpoint2,
    }


class S3CliHarness:
    """One disposable checkout, scripted provider and public CLI state."""

    def __init__(self, testcase: Any, responder) -> None:
        self.repo = DisposableRepository()
        testcase.addCleanup(self.repo.close)
        self.checkout = self.repo.path
        self.root = self.repo.root
        self.state = self.root / "state.db"
        self.native_root = self.root / "native"
        self.manifest, _ = write_knowledge(self.root / "knowledge")
        self.profile_path = self.root / "profile.json"
        self.inputs_path = self.root / "inputs.json"
        self.provider = ScriptedProvider(responder)
        testcase.addCleanup(self.provider.close)
        self.validation_commands = DEFAULT_VALIDATION
        self.profile_path.write_text(
            json.dumps(profile_document(self.provider.base_url), sort_keys=True),
            encoding="utf-8",
        )
        self.write_inputs()

    def write_inputs(
        self,
        *,
        validation_commands: tuple[tuple[str, ...], ...] | None = None,
        validation_documents: dict[str, str] | None = None,
        native_root: Path | None = None,
    ) -> None:
        document = inputs_document(
            checkout=self.checkout,
            profile_root=native_root or self.native_root,
            manifest=self.manifest,
            route=self.provider.base_url,
            executable_path=OPENCODE,
            executable_sha256=OPENCODE_SHA256,
            executable_version=OPENCODE_VERSION,
            validation_commands=(
                validation_commands
                if validation_commands is not None
                else self.validation_commands
            ),
            validation_documents=validation_documents,
        )
        self.inputs_path.write_text(
            json.dumps(document, sort_keys=True), encoding="utf-8"
        )

    def _invoke(self, argv: list[str]) -> tuple[int, dict[str, Any]]:
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = cli.main(argv)
        text = buffer.getvalue().strip()
        payload = json.loads(text) if text else {}
        return code, payload

    def _pair_args(
        self, project_id: str, upstream: str, fork: str
    ) -> list[str]:
        return [
            "--checkout", str(self.checkout),
            "--inputs", str(self.inputs_path),
            "--profile", str(self.profile_path),
            "--project-id", project_id,
            "--upstream", upstream,
            "--fork", fork,
            "--branch", "main",
            "--state", str(self.state),
        ]

    def onboard(self, project_id: str, upstream: str, fork: str):
        return self._invoke(
            ["onboard", *self._pair_args(project_id, upstream, fork), "--json"]
        )

    def run(
        self,
        project_id: str,
        upstream: str,
        fork: str,
        *,
        endpoint: str | None = None,
        target: str | None = None,
        slice_review: bool = False,
        limits: dict[str, Any] | None = None,
        evidence_dir: Path | None = None,
    ):
        argv = ["run", *self._pair_args(project_id, upstream, fork)]
        if endpoint is not None:
            argv += ["--endpoint", endpoint]
        if target is not None:
            argv += ["--target", target]
        if slice_review:
            argv += ["--slice-review"]
        if limits is not None:
            argv += ["--limits", json.dumps(limits)]
        if evidence_dir is not None:
            argv += ["--evidence-dir", str(evidence_dir)]
        argv += ["--json"]
        return self._invoke(argv)

    def resume(
        self,
        project_id: str,
        upstream: str,
        fork: str,
        *,
        run_id: str | None = None,
        endpoint: str | None = None,
        evidence_dir: Path | None = None,
    ):
        argv = ["resume", *self._pair_args(project_id, upstream, fork)]
        if run_id is not None:
            argv += ["--run-id", run_id]
        if endpoint is not None:
            argv += ["--endpoint", endpoint]
        if evidence_dir is not None:
            argv += ["--evidence-dir", str(evidence_dir)]
        argv += ["--json"]
        return self._invoke(argv)

    def status(self, project_id: str):
        return self._invoke(
            [
                "status",
                "--project-id", project_id,
                "--state", str(self.state),
                "--json",
            ]
        )


def verified_review_pass(prompt: str) -> str:
    """Return scripted, candidate-specific review evidence for fixture obligations."""
    _, _, payload = prompt.partition('\n{\n')
    subject = json.loads("{\n" + payload)
    evidence = subject["evidence"]
    verified = {}
    for identifier in evidence.get("required_verifications", []):
        if identifier.startswith("KEEPER-"):
            verified[identifier] = {
                "old_assertion": next(
                    (line for line in evidence["knowledge"]["keepers"].splitlines() if identifier in line),
                    "new keeper",
                ),
                "new_assertion": next(
                    line for line in evidence["keeper_preservation"]["keepers"]["candidate_text"].splitlines()
                    if identifier in line
                ),
                "positive_observation": "The approved fixture check accepts the resolved file.",
                "negative_observation": "The approved fixture check rejects conflict markers.",
            }
        elif identifier == "knowledge:seams":
            verified[identifier] = "The accepted Seams entry records the app.txt integration point."
        elif identifier.startswith("fnd_"):
            finding = next(item for item in evidence["prior_findings"] if item["finding_id"] == identifier)
            verified[identifier] = (
                f"{finding['evidence']['finding']['location']} now meets "
                f"{finding['evidence']['finding']['closure_criterion']} on this candidate."
            )
        else:
            conflict = next(item for item in evidence["conflict_dispositions"]
                            if item["obligation_id"] == identifier)
            verified[identifier] = (
                f"Candidate blob {conflict['blob_sha256']} resolves both sides of the "
                "fixture conflict and is covered by the approved check."
            )
    return json.dumps({
        "schema_version": "1.0", "verdict": "pass", "findings": [], "limitations": [],
        "reviewed_candidate_commit": subject["candidate_commit"],
        "reviewed_candidate_tree": subject["candidate_tree"],
        "verified": verified,
    })


def cli_responder(
    *,
    feasibility: str,
    implementation_content: bytes = b"resolved\n",
    implementation_path: str = "app.txt",
    review: str | None = None,
    implementation_replies: list[str] | None = None,
    seen: dict[str, int] | None = None,
    block_implementation=None,
):
    """Build one scripted-provider responder for the connected scenarios."""

    from tests.runtime.test_role_authority import (
        latest_user_text,
        tool_results_after_user,
    )
    from tests.support.runtime_fixture import ToolCall, text_reply, tool_reply

    counters = seen if seen is not None else {}
    replies = list(implementation_replies or [])

    def responder(body):
        user_text = latest_user_text(body)
        results = tool_results_after_user(body)
        if "Implement this ForkSync assignment" in user_text or "follow-up for" in user_text:
            counters["implementation"] = counters.get("implementation", 0) + 1
            if block_implementation is not None:
                block_implementation()
            if not results:
                content = implementation_content
                if replies:
                    content = replies.pop(0).encode("utf-8")
                return tool_reply(
                    ToolCall(
                        id=f"call_write_{counters['implementation']}",
                        name="write",
                        arguments={
                            "path": implementation_path,
                            "content": content.decode("utf-8"),
                        },
                    )
                )
            return text_reply("Assignment complete.")
        if "read-only planning role" in user_text:
            counters["planning"] = counters.get("planning", 0) + 1
            return text_reply(feasibility)
        if "Independently review" in user_text:
            counters["review"] = counters.get("review", 0) + 1
            return text_reply(review if review is not None else verified_review_pass(user_text))
        return text_reply("ok")

    return responder
