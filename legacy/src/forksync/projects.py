"""Project onboarding identity and frozen acceptance authority.

Onboarding verifies the operator-supplied accepted upstream/fork pair, loads and
verifies the exact approved Contract/Keepers/Seams bytes and the operator-approved
native profile, and freezes the acceptance authority that no mutable candidate
can weaken.  A supplied hash, ref or model PASS alone never establishes a
project; missing approval or authority fails closed.  Initial checkpoint
acceptance itself is performed by the controller through the ordinary mechanism
(T016); this module only identifies and freezes the inputs.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .git_engine import GitRepository
from .knowledge import (
    KnowledgeDocument,
    MaintenanceKnowledge,
    knowledge_identity,
    load_maintenance_knowledge,
)
from .outcomes import ForksyncError, Hold, SecurityViolation
from .project_inputs import ProjectInputs, verify_validation_documents
from .runtime.authority import (
    NativeProfile,
    authorize_profile,
    config_sha256,
    trusted_config_document,
)
from .store import FrozenAuthority, ProjectRecord, RepositoryLock, Store

# The governing Constitution version is part of the frozen acceptance authority;
# it is recorded, never invented by a candidate.
CONSTITUTION_VERSION = "2.0.0"


@dataclass(frozen=True)
class OnboardedProject:
    """The verified identity and frozen authority for one project."""

    project: ProjectRecord
    inputs: ProjectInputs
    profile: NativeProfile
    knowledge: MaintenanceKnowledge
    authority: FrozenAuthority

    @property
    def project_id(self) -> str:
        return self.project.project_id


def build_profile_identity(
    *, inputs: ProjectInputs, profile: NativeProfile
) -> dict[str, str]:
    """Bind the selected executable, profile, route and trusted configuration.

    ``FrozenAuthority.profile_identity`` accepts only string values, so the
    nested ``NativeProfile.identity()`` mapping is flattened into concise
    identifiers and digests.  This identity is frozen at onboarding; the native
    environment preparation re-verifies the actual executable bytes before any
    inference.
    """

    identity = {
        "profile_name": profile.name,
        "provider": profile.provider_id,
        "package": profile.package,
        "model": profile.model_id,
        "variant": profile.variant,
        "route": profile.route,
        "executable_path": str(inputs.executable.path),
        "executable_sha256": inputs.executable.sha256,
        "executable_version": inputs.executable.version,
        "config_sha256": config_sha256(trusted_config_document(profile)),
        "planning_agent": profile.roles["planning"],
        "implementation_agent": profile.roles["implementation"],
        "review_agent": profile.roles["review"],
    }

    if inputs.approved_instruction_hashes:
        instruction_hashes = json.dumps(dict(inputs.approved_instruction_hashes), sort_keys=True)
        identity["approved_instruction_hashes_sha256"] = hashlib.sha256(
            instruction_hashes.encode("utf-8")
        ).hexdigest()
    return identity


def build_frozen_authority(
    *,
    inputs: ProjectInputs,
    profile: NativeProfile,
    knowledge: MaintenanceKnowledge,
) -> FrozenAuthority:
    """Freeze Contract/Keepers/Seams, validation authority and profile identity.

    The frozen authority is independent of any mutable candidate: a candidate
    cannot remove obligations, lower validation requirements or silently alter
    the Contract or profile identity, because the store binds the candidate, run
    and checkpoint to this exact frozen identity.
    """

    return FrozenAuthority(
        contract_sha256=knowledge.contract.sha256,
        keepers_sha256=knowledge.keepers.sha256,
        seams_sha256=knowledge.seams.sha256,
        profile_identity=build_profile_identity(inputs=inputs, profile=profile),
        constitution_version=CONSTITUTION_VERSION,
        validation_authority={
            "commands": [list(command) for command in inputs.validation.commands],
            "documents": dict(inputs.validation.documents),
        },
    )


def verify_accepted_pair(
    repository: GitRepository,
    *,
    accepted_upstream_commit: str,
    accepted_fork_commit: str,
) -> dict[str, str]:
    """Verify the exact imported pair resolves and has the accepted topology.

    The accepted upstream must be a strict ancestor of the accepted fork: the
    fork has absorbed the upstream history up to that point.  A missing commit,
    an unrelated pair or a pair that has not actually diverged fails closed
    rather than being silently repaired.
    """

    upstream = repository.resolve_commit(accepted_upstream_commit)
    fork = repository.resolve_commit(accepted_fork_commit)
    if upstream == fork:
        raise SecurityViolation(
            "accepted upstream and fork commits must be distinct",
            code="ONBOARDING_ACCEPTED_PAIR_INVALID",
            stage="onboarding",
        )
    if not repository.is_ancestor(upstream, fork):
        raise Hold(
            "accepted upstream is not an ancestor of the accepted fork",
            code="ONBOARDING_ACCEPTED_PAIR_INVALID",
            stage="onboarding",
            next_action="supply a verified accepted upstream/fork pair",
        )
    return {"accepted_upstream": upstream, "accepted_fork": fork}


def onboard_project(
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    *,
    inputs: ProjectInputs,
    profile: NativeProfile,
    project_id: str,
    accepted_upstream_commit: str,
    accepted_fork_commit: str,
) -> OnboardedProject:
    """Verify inputs and register one project with its frozen authority.

    This is the actual v0.1 onboarding path.  It verifies the accepted pair,
    loads and verifies the exact knowledge bytes, authorizes the native profile
    against the operator inputs, freezes the acceptance authority and registers
    the project.  It does not perform initial checkpoint acceptance and does not
    build a separate onboarding acceptance subsystem.
    """

    # A project is exactly one authorized checkout.  The operator inputs, the
    # Git repository and the held canonical lock must all name it; otherwise
    # knowledge or validation authority could be borrowed from a different
    # repository and frozen against this one.
    if (
        repository.checkout != inputs.resolved_location
        or lock.layout.checkout != repository.checkout
    ):
        raise SecurityViolation(
            "operator inputs, Git repository and repository lock name different checkouts",
            code="ONBOARDING_CHECKOUT_MISMATCH",
            stage="onboarding",
        )

    checkpoint = store.latest_checkpoint(project_id)
    accepted_knowledge = checkpoint.review.get("accepted_knowledge") if checkpoint else None
    try:
        if accepted_knowledge:
            documents = {}
            for kind, identity in accepted_knowledge.items():
                text = checkpoint.review["keeper_preservation"][kind]["candidate_text"]
                documents[kind] = KnowledgeDocument(
                    kind, None, hashlib.sha256(text.encode("utf-8")).hexdigest(), text,
                )
                if documents[kind].sha256 != identity["sha256"]:
                    raise ValueError("retained knowledge hash mismatch")
            knowledge = MaintenanceKnowledge(**documents)
        else:
            manifest = inputs.knowledge_manifest.resolve(strict=True)
            knowledge = load_maintenance_knowledge(
                manifest, authorized_root=manifest.parent, excluded_root=repository.checkout,
            )
    except (ForksyncError, KeyError, ValueError, OSError, TypeError) as exc:
        raise Hold(
            "approved maintenance knowledge cannot be verified",
            code="ONBOARDING_KNOWLEDGE_UNVERIFIED",
            stage="onboarding",
            next_action="supply the exact approved Contract/Keepers/Seams bytes",
        ) from exc
    authorize_profile(profile, inputs)
    # A claimed validation-document digest is not authority; verify the actual
    # approved bytes before freezing anything against them.
    verify_validation_documents(
        inputs.validation, root=inputs.resolved_location
    )
    pair = verify_accepted_pair(
        repository,
        accepted_upstream_commit=accepted_upstream_commit,
        accepted_fork_commit=accepted_fork_commit,
    )
    authority = build_frozen_authority(
        inputs=inputs, profile=profile, knowledge=knowledge
    )
    if checkpoint is not None and authority.as_dict() != checkpoint.authority:
        raise Hold(
            "supplied execution authority differs from the accepted checkpoint",
            code="ONBOARDING_AUTHORITY_CONFLICT", stage="onboarding",
            next_action="restore the approved model profile and validation authority",
        )
    project_authority = (
        store.get_project(project_id).frozen_authority() if checkpoint else authority
    )
    project = store.register_project(
        lock,
        project_id,
        accepted_upstream_commit=pair["accepted_upstream"],
        accepted_fork_commit=pair["accepted_fork"],
        authority=project_authority,
    )
    return OnboardedProject(
        project=project,
        inputs=inputs,
        profile=profile,
        knowledge=knowledge,
        authority=authority,
    )


def knowledge_summary(knowledge: MaintenanceKnowledge) -> dict[str, Any]:
    """Evidence-safe identity of the three approved knowledge documents."""

    return {
        "identities": dict(knowledge_identity(knowledge)),
        "contract_path": str(knowledge.contract.path) if knowledge.contract.path else None,
        "keepers_path": str(knowledge.keepers.path) if knowledge.keepers.path else None,
        "seams_path": str(knowledge.seams.path) if knowledge.seams.path else None,
    }
