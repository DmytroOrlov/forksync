"""Onboarding identity and frozen acceptance authority for one project.

Onboarding proves that what the operator *supplied* is what Git, the filesystem
and the durable store actually hold: the accepted upstream/fork pair, the
approved Contract/Keepers/Seams bytes, the selected executable, the approved
native profile and the checkout's instruction sources.  It then freezes those
identities in the store so no later candidate can weaken them.

Initial checkpoint acceptance is deliberately absent here: the ordinary
acceptance mechanism in ``candidate_validation``/``review`` performs it once
evidence exists.  There is no separate onboarding acceptance path.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from . import git_evidence
from .git_engine import GitRepository
from .knowledge import load_maintenance_knowledge
from .outcomes import Hold, SecurityViolation
from .project_inputs import ProjectInputs
from .runtime.authority import (
    authorize_profile,
    checkout_authority_inventory,
    load_native_profile,
    scan_checkout_authority,
)
from .runtime.native import verify_executable
from .store import FrozenAuthority, ProjectRecord, RepositoryLock, Store


@dataclass(frozen=True)
class OnboardingEvidence:
    """What onboarding actually observed, in evidence-safe form."""

    project_id: str
    checkout: str
    accepted_upstream_commit: str
    accepted_fork_commit: str
    fork_delta_paths: int
    fork_delta: tuple[dict[str, Any], ...]
    knowledge: dict[str, str]
    validation_commands: tuple[tuple[str, ...], ...]
    executable: dict[str, str]
    profile: dict[str, str]
    prior_checkpoint_id: str | None
    prior_accepted_ref: str | None
    pending_effect: dict[str, Any] | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "checkout": self.checkout,
            "accepted_upstream_commit": self.accepted_upstream_commit,
            "accepted_fork_commit": self.accepted_fork_commit,
            "fork_delta_paths": self.fork_delta_paths,
            "fork_delta": list(self.fork_delta),
            "knowledge": dict(self.knowledge),
            "validation_commands": [list(command) for command in self.validation_commands],
            "executable": dict(self.executable),
            "profile": dict(self.profile),
            "prior_checkpoint_id": self.prior_checkpoint_id,
            "prior_accepted_ref": self.prior_accepted_ref,
            "pending_effect": self.pending_effect,
        }


def freeze_acceptance_authority(
    inputs: ProjectInputs, knowledge: Mapping[str, str]
) -> FrozenAuthority:
    """Freeze the identities a candidate must never be able to weaken."""

    if not inputs.validation.commands:
        raise Hold(
            "no approved validation entry point was supplied for this project",
            code="ONBOARDING_VALIDATION_AUTHORITY_MISSING",
            stage="onboarding",
            next_action="approve the validation commands in project inputs",
        )
    profile_identity = {
        "name": inputs.profile.name,
        "provider": inputs.profile.provider_id,
        "model": inputs.profile.model_id,
        "variant": inputs.profile.variant,
    }
    for role, agent in inputs.profile.roles.items():
        profile_identity[f"role_{role}"] = agent
    return FrozenAuthority(
        contract_sha256=knowledge["contract"],
        keepers_sha256=knowledge["keepers"],
        seams_sha256=knowledge["seams"],
        profile_identity=profile_identity,
        constitution_version="2.0.0",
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
) -> dict[str, Any]:
    """Prove the accepted pair by ancestry and net delta, not by assertion.

    A supplied hash that merely *exists* is not authority: the fork must be a
    strict descendant of the accepted upstream and must contribute actual
    content, otherwise every later endpoint delta is measured against a
    baseline that carries no fork work at all.
    """

    upstream = repository.resolve_commit(accepted_upstream_commit)
    fork = repository.resolve_commit(accepted_fork_commit)
    if upstream == fork:
        raise SecurityViolation(
            "accepted upstream and accepted fork name the same commit",
            code="ONBOARDING_ACCEPTED_PAIR_INVALID",
            stage="onboarding",
        )
    if not repository.is_ancestor(upstream, fork):
        raise SecurityViolation(
            "accepted fork is not a descendant of the accepted upstream",
            code="ONBOARDING_ACCEPTED_PAIR_INVALID",
            stage="onboarding",
        )
    delta = git_evidence.delta_inventory(repository, upstream, fork)
    if not delta:
        raise Hold(
            "accepted fork contributes no net delta over the accepted upstream",
            code="ONBOARDING_ACCEPTED_PAIR_EMPTY",
            stage="onboarding",
            next_action="supply the accepted fork commit that carries the fork work",
        )
    return {
        "accepted_upstream_commit": upstream,
        "accepted_fork_commit": fork,
        "fork_delta": delta,
    }


def verify_checkout_instruction_sources(
    inputs: ProjectInputs,
) -> None:
    """Reject unapproved instruction or config sources inside the checkout.

    Directory-shaped sources (``.opencode``, ``.agents``, ``.claude``) are
    approved only by their exact inventory identity, so the operator is shown
    the identity that would have to be approved and nothing is inferred.
    """

    try:
        scan_checkout_authority(
            inputs.resolved_location,
            approved_instruction_hashes=inputs.approved_instruction_hashes,
            approved_directories=inputs.approved_instruction_directories,
        )
    except Hold as rejected:
        inventory = checkout_authority_inventory(inputs.resolved_location)
        raise Hold(
            f"{rejected.message}; approve exactly one of: "
            + ", ".join(f"{name}={value}" for name, value in sorted(inventory.items())),
            code=rejected.code,
            stage="onboarding",
            next_action=(
                "approve the reported file hash or directory inventory identity, "
                "or remove the source from the checkout"
            ),
        ) from rejected


def load_approved_knowledge(inputs: ProjectInputs) -> dict[str, str]:
    """Re-hash the approved Contract, Keepers and Seams documents."""

    knowledge = load_maintenance_knowledge(
        inputs.knowledge_manifest, authorized_root=inputs.resolved_location
    )
    return {document.kind: document.sha256 for document in knowledge.documents()}


def verify_selected_executable(inputs: ProjectInputs) -> dict[str, str]:
    """Hash and version the selected executable before any inference happens."""

    identity = verify_executable(
        inputs.executable.path,
        expected_sha256=inputs.executable.sha256,
        expected_version=inputs.executable.version,
        maintained_roots=(inputs.resolved_location,),
    )
    return {
        "path": str(inputs.executable.path),
        "sha256": identity.sha256,
        "version": identity.version,
    }


def verify_approved_profile(
    inputs: ProjectInputs, profile_path: Path | str
) -> dict[str, str]:
    """Require the selected profile to be the approved one, not a substitute.

    The profile document is loaded from its own private path and then matched
    field by field against the approved project inputs, so naming a model that
    exists somewhere else does not authorize a turn.
    """

    profile = load_native_profile(profile_path)
    authorize_profile(profile, inputs)
    return {
        "name": profile.name,
        "provider": profile.provider_id,
        "model": profile.model_id,
        "variant": profile.variant,
        "route": profile.route,
    }


def onboard(
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    *,
    project_id: str,
    inputs: ProjectInputs,
    profile_path: Path | str,
    accepted_upstream_commit: str,
    accepted_fork_commit: str,
) -> tuple[ProjectRecord, OnboardingEvidence]:
    """Verify identity, freeze authority and record the project durably."""

    pair = verify_accepted_pair(
        repository,
        accepted_upstream_commit=accepted_upstream_commit,
        accepted_fork_commit=accepted_fork_commit,
    )
    knowledge = load_approved_knowledge(inputs)
    executable = verify_selected_executable(inputs)
    profile_identity = verify_approved_profile(inputs, profile_path)
    verify_checkout_instruction_sources(inputs)
    authority = freeze_acceptance_authority(inputs, knowledge)
    project = store.register_project(
        lock,
        project_id,
        accepted_upstream_commit=pair["accepted_upstream_commit"],
        accepted_fork_commit=pair["accepted_fork_commit"],
        authority=authority,
    )
    if store.get_project(project_id).authority != authority.as_dict():
        raise SecurityViolation(
            "durable project authority differs from the identities onboarding froze",
            code="ONBOARDING_AUTHORITY_NOT_FROZEN",
            stage="onboarding",
        )
    checkpoint = store.latest_checkpoint(project_id)
    pending = store.pending_effect(project_id=project_id)
    evidence = OnboardingEvidence(
        project_id=project.project_id,
        checkout=str(project.layout().checkout),
        accepted_upstream_commit=pair["accepted_upstream_commit"],
        accepted_fork_commit=pair["accepted_fork_commit"],
        fork_delta_paths=len(pair["fork_delta"]),
        fork_delta=pair["fork_delta"],
        knowledge=knowledge,
        validation_commands=tuple(
            tuple(command) for command in inputs.validation.commands
        ),
        executable=executable,
        profile=profile_identity,
        prior_checkpoint_id=(
            None if checkpoint is None else checkpoint.checkpoint_id
        ),
        prior_accepted_ref=(
            None if checkpoint is None else checkpoint.accepted_ref
        ),
        pending_effect=(
            None
            if pending is None
            else {
                "operation_id": pending.operation_id,
                "operation_kind": pending.operation_kind,
                "status": pending.status,
            }
        ),
    )
    return project, evidence
