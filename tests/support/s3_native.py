"""Shared S3 test fixtures: approved profile, knowledge documents and inputs.

These helpers build the operator-approved identities the S3 controller consumes.
They are test fixtures, not production provisioning; the real native executable
is verified separately by the S1 boundary tests.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from forksync.project_inputs import (
    ExecutableInput,
    Limits,
    NativeProfileInput,
    ProjectInputs,
    ValidationAuthority,
)
from forksync.runtime.authority import NativeProfile

S3_ROLES = {
    "planning": "forksync-planner",
    "implementation": "forksync-implementation",
    "review": "forksync-reviewer",
}

CONTRACT_TEXT = "# Contract\n\nThe fork preserves its approved customizations.\n"
KEEPERS_TEXT = "# Keepers\n\n- KEEPER-1: request-local timing is preserved.\n"
SEAMS_TEXT = "# Seams\n\n- The HTTP transport owns request timing.\n"


def build_profile(route: str = "http://127.0.0.1:8100/v1") -> NativeProfile:
    return NativeProfile(
        name="s3-scripted",
        provider_id="scripted",
        package="aisdk:@ai-sdk/openai-compatible",
        route=route,
        model_id="script-model",
        variant="xhigh",
        roles=dict(S3_ROLES),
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


def write_knowledge(root: Path) -> tuple[Path, dict[str, str]]:
    """Write the three approved knowledge documents and their manifest.

    Returns the manifest path and the exact document identities (path -> sha256
    of the bytes), which the caller freezes into the authority.
    """

    root.mkdir(parents=True, exist_ok=True)
    documents = {
        "contract": CONTRACT_TEXT,
        "keepers": KEEPERS_TEXT,
        "seams": SEAMS_TEXT,
    }
    entries = []
    identities: dict[str, str] = {}
    for kind, text in documents.items():
        path = root / f"{kind}.md"
        path.write_text(text, encoding="utf-8")
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        identities[kind] = digest
        entries.append({"kind": kind, "path": f"{kind}.md", "sha256": digest})
    manifest = root / "knowledge.json"
    manifest.write_text(
        json.dumps({"documents": entries}, sort_keys=True), encoding="utf-8"
    )
    return manifest, identities


def build_inputs(
    *,
    checkout: Path,
    profile: NativeProfile,
    manifest: Path,
    executable_path: Path,
    executable_sha256: str,
    executable_version: str,
    profile_root: Path,
    validation_commands: tuple[tuple[str, ...], ...] = (),
    native_root: Path | None = None,
) -> ProjectInputs:
    return ProjectInputs(
        location=checkout,
        executable=ExecutableInput(
            path=executable_path,
            sha256=executable_sha256,
            version=executable_version,
        ),
        profile=NativeProfileInput(
            name=profile.name,
            root=profile_root,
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
        validation=ValidationAuthority(commands=tuple(validation_commands)),
    )
