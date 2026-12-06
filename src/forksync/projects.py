"""Onboarding identity and durable acceptance authority (T013).

The onboarding step turns operator claims into durable facts.  A supplied hash,
ref or model name is never sufficient by itself: every identity used for acceptance
is re-derived from the repository, the approved documents and the verified executable,
and then frozen into the project's ``FrozenAuthority`` row.  After onboarding a
candidate cannot weaken its own acceptance rules, because promotion compares the
mutable candidate against this frozen record.

Initial acceptance is deliberately *not* implemented here.  This module only
identifies and freezes the inputs that make it possible; ``maintenance.py`` runs
the ordinary acceptance mechanism against the supplied pair.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .git_engine import GitRepository, RepositoryLayout, inspect_repository_layout
from .knowledge import load_maintenance_knowledge
from .outcomes import Hold, SecurityViolation
from .project_inputs import KeeperObligation, ProjectInputs
from .runtime.authority import (
    NativeProfile,
    authorize_profile,
    directory_source_identity,
    inspect_ambient_sources,
    require_ambient_isolation,
    scan_checkout_authority,
)
from .runtime.native import verify_executable
from .store import (
    FrozenAuthority,
    ProjectRecord,
    RepositoryLock,
    Store,
    accepted_ref_for,
)

CONSTITUTION_VERSION = "2.0.0"

# Configuration sources a maintained repository may legitimately carry.  Each
# must be approved by exact identity in project inputs before protected use.
DIRECTORY_SOURCES = (".opencode", ".agents", ".claude")


@dataclass(frozen=True)
class OnboardingReceipt:
    """What onboarding proved, in the order the product relies on it.

    ``pair`` is the verified accepted upstream/fork pair; ``checkout_authority``
    lists the configuration sources approved by identity; ``prior_evidence``
    describes durable work that already exists so a later run can continue or
    recover instead of starting over.
    """

    project: ProjectRecord
    pair: dict[str, str]
    executable_identity: dict[str, Any]
    knowledge: dict[str, str]
    checkout_authority: tuple[str, ...]
    prior_evidence: dict[str, Any]
    keeper_obligations: tuple[KeeperObligation, ...]
    validation_authority: tuple[tuple[str, ...], ...]
    review_mode: str


def verify_checkout_identity(
    checkout: Path, *, common_dir: Path | None = None
) -> RepositoryLayout:
    """Resolve one ordinary checkout and reject an unsafe alias or layout."""

    layout = inspect_repository_layout(checkout)
    if common_dir is not None and layout.common_dir != common_dir:
        raise SecurityViolation(
            "checkout resolves to a different repository than the registered one",
            code="PROJECT_REPOSITORY_MISMATCH",
            stage="project",
        )
    return layout


def require_checkout_quiescence(
    repository: GitRepository, *, expected_branch: str, expected_head: str
) -> None:
    """Require a clean, branch-exact checkout before controller work.

    The controller never adopts or discards operator work it did not create, so
    an unexpected branch, a dirty workspace or an in-progress operation is a HOLD
    naming what must change first.
    """

    observation = repository.observe()
    if observation.in_progress:
        raise Hold(
            "repository has an in-progress operation: "
            + ", ".join(observation.in_progress),
            code="PROJECT_OPERATION_IN_PROGRESS",
            stage="project",
            next_action="complete or abort the in-progress Git operation",
        )
    if observation.branch != expected_branch:
        raise Hold(
            f"checkout is on branch {observation.branch!r}, not the original fork "
            f"branch {expected_branch!r}",
            code="PROJECT_BRANCH_UNEXPECTED",
            stage="project",
            next_action="restore the original fork branch",
        )
    if observation.head != expected_head:
        raise Hold(
            "checkout HEAD is not the accepted fork commit",
            code="PROJECT_HEAD_UNEXPECTED",
            stage="project",
            next_action="restore the accepted fork commit before running",
        )
    if not observation.clean:
        raise Hold(
            "checkout carries changes the controller did not create",
            code="PROJECT_CHECKOUT_DIRTY",
            stage="project",
            next_action="commit, stash or discard the changes in a separate step",
        )


def approved_checkout_authority(inputs: ProjectInputs) -> tuple[str, ...]:
    """Approve the checkout's own configuration sources by exact identity.

    A maintained fork legitimately carries ``.opencode`` (S1-D-01): onboarding
    accepts only the directory identity the operator recorded, and reports every
    source it had to approve so status can show the approval set without
    database inspection.
    """

    scan_checkout_authority(
        inputs.resolved_location,
        approved_instruction_hashes=inputs.approved_instruction_hashes,
    )
    approved: list[str] = []
    for name in DIRECTORY_SOURCES:
        path = inputs.resolved_location / name
        if path.is_dir():
            approved.append(f"directory {name}: {directory_source_identity(path)}")
    for relative, digest in sorted(inputs.approved_instruction_hashes.items()):
        approved.append(f"file {relative}: {digest}")
    return tuple(approved)


def approved_ambient_authority(inputs: ProjectInputs) -> tuple[str, ...]:
    """Require ambient configuration to be absent or explicitly approved."""

    sources = inspect_ambient_sources(
        home=Path.home(),
        config_directory=inputs.resolved_location / ".config" / "forksync",
    )
    require_ambient_isolation(sources, approved=inputs.approved_ambient)
    return tuple(
        f"{source.kind} {source.path}: {source.state}"
        for source in sources
        if source.state != "absent"
    )


def verify_accepted_pair(
    repository: GitRepository,
    *,
    accepted_upstream: str,
    accepted_fork: str,
    pinned_target: str | None = None,
) -> dict[str, str]:
    """Prove the supplied pair is a real forward pair, not a re-stated hash."""

    upstream = repository.resolve_commit(accepted_upstream)
    fork = repository.resolve_commit(accepted_fork)
    if upstream == fork or not repository.is_ancestor(upstream, fork):
        raise Hold(
            "the supplied pair is not a forward upstream/fork pair in this repository",
            code="PROJECT_PAIR_INVALID",
            stage="project",
            next_action="supply the accepted upstream commit the fork already contains",
        )
    pair = {"accepted_upstream": upstream, "accepted_fork": fork}
    if pinned_target is None:
        return pair
    target = repository.resolve_commit(pinned_target)
    if not repository.is_ancestor(upstream, target):
        raise Hold(
            "the pinned target is not a descendant of the accepted upstream",
            code="PROJECT_TARGET_NOT_DESCENDANT",
            stage="project",
            next_action="pin a target inside the accepted upstream interval",
        )
    pair["pinned_target"] = target
    return pair


def knowledge_identities(inputs: ProjectInputs) -> dict[str, str]:
    """Load the three maintained documents and return their exact identities."""

    knowledge = load_maintenance_knowledge(
        inputs.knowledge_manifest, authorized_root=inputs.resolved_location
    )
    return {document.kind: document.sha256 for document in knowledge.documents()}


def verify_keeper_obligations(
    repository: GitRepository,
    *,
    fork_commit: str,
    obligations: tuple[KeeperObligation, ...],
) -> tuple[KeeperObligation, ...]:
    """Require every approved keeper path to exist at the accepted fork commit."""

    if not obligations:
        raise Hold(
            "project inputs name no keeper obligations to preserve",
            code="ONBOARD_KEEPERS_MISSING",
            stage="project",
            next_action="approve the keeper obligations the fork must preserve",
        )
    for obligation in obligations:
        if not repository.path_exists_in_commit(
            fork_commit, obligation.path.encode("utf-8")
        ):
            raise Hold(
                f"keeper {obligation.keeper_id} is absent at the accepted fork commit: "
                f"{obligation.path}",
                code="ONBOARD_KEEPER_PATH_MISSING",
                stage="project",
                next_action=(
                    "approve the current keeper path or record an approved relocation"
                ),
            )
    return obligations


def require_validation_entry_points(inputs: ProjectInputs) -> None:
    """Every approved entry point must be an absolute executable the operator owns."""

    if not inputs.validation.commands:
        raise Hold(
            "project inputs approve no validation entry point",
            code="ONBOARD_VALIDATION_ENTRY_MISSING",
            stage="project",
            next_action="approve the executable entry point that decides acceptance",
        )
    for command in inputs.validation.commands:
        executable = Path(command[0])
        if not executable.is_absolute():
            raise Hold(
                f"validation entry point is not an absolute path: {command[0]}",
                code="ONBOARD_VALIDATION_ENTRY_UNAPPROVED",
                stage="project",
                next_action="approve an absolute operator-owned executable",
            )
        if not executable.is_file() or not executable.stat().st_mode & 0o111:
            raise Hold(
                f"validation entry point is not an executable file: {command[0]}",
                code="ONBOARD_VALIDATION_ENTRY_UNAPPROVED",
                stage="project",
                next_action="approve an existing executable entry point",
            )


def freeze_authority(
    inputs: ProjectInputs,
    *,
    profile: NativeProfile,
    knowledge: Mapping[str, str],
) -> FrozenAuthority:
    """Freeze Contract/Keepers/Seams, validation and profile identity.

    ``profile_identity`` comes from the loaded profile, so a candidate editing
    ``opencode.json`` inside the checkout cannot move the profile its
    acceptance evidence was produced with.
    """

    for kind in ("contract", "keepers", "seams"):
        if knowledge.get(kind) is None:
            raise SecurityViolation(
                f"maintained document identity is missing: {kind}",
                code="ONBOARD_KNOWLEDGE_INCOMPLETE",
                stage="project",
            )
    return FrozenAuthority(
        contract_sha256=knowledge["contract"],
        keepers_sha256=knowledge["keepers"],
        seams_sha256=knowledge["seams"],
        # Flat, string-valued identity: the store requires every profile identity
        # value to be text, so the per-role agents are recorded under their own
        # keys instead of nesting a mapping the acceptance checks cannot judge.
        profile_identity={
            "name": profile.name,
            "provider": profile.provider_id,
            "package": profile.package,
            "route": profile.route,
            "model": profile.model_id,
            "variant": profile.variant,
            **{
                f"agent_{role}": agent for role, agent in profile.roles.items()
            },
        },
        constitution_version=CONSTITUTION_VERSION,
        validation_authority={
            "commands": [
                list(command) for command in inputs.validation.commands
            ],
            "documents": dict(inputs.validation.documents),
            "timeout_seconds": inputs.validation.timeout_seconds,
        },
    )


def register_onboarding(
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    *,
    project_id: str,
    inputs: ProjectInputs,
    profile: NativeProfile,
    accepted_upstream: str,
    accepted_fork: str,
    original_branch: str,
    pinned_target: str | None = None,
) -> OnboardingReceipt:
    """Verify everything above, then register the project durably.

    Re-running with the same identities is idempotent because the store returns
    the existing project; re-running with different identities is a HOLD rather
    than a silent re-registration.
    """

    require_validation_entry_points(inputs)
    authorize_profile(profile, inputs)
    layout = verify_checkout_identity(inputs.resolved_location)
    if repository.layout != layout:
        raise SecurityViolation(
            "repository identity differs from the authorized checkout",
            code="PROJECT_REPOSITORY_MISMATCH",
            stage="project",
        )
    pair = verify_accepted_pair(
        repository,
        accepted_upstream=accepted_upstream,
        accepted_fork=accepted_fork,
        pinned_target=pinned_target,
    )
    require_checkout_quiescence(
        repository,
        expected_branch=original_branch,
        expected_head=pair["accepted_fork"],
    )
    knowledge = knowledge_identities(inputs)
    executable = verify_executable(
        inputs.executable.path,
        expected_sha256=inputs.executable.sha256,
        expected_version=inputs.executable.version,
        maintained_roots=(inputs.resolved_location,),
    )
    checkout_sources = approved_checkout_authority(inputs)
    ambient = approved_ambient_authority(inputs)
    obligations = verify_keeper_obligations(
        repository,
        fork_commit=pair["accepted_fork"],
        obligations=inputs.keeper_obligations,
    )
    authority = freeze_authority(inputs, profile=profile, knowledge=knowledge)
    project = store.register_project(
        lock,
        project_id,
        accepted_upstream_commit=pair["accepted_upstream"],
        accepted_fork_commit=pair["accepted_fork"],
        authority=authority,
    )
    return OnboardingReceipt(
        project=project,
        pair=pair,
        executable_identity={
            "requested_path": str(executable.requested_path),
            "realpath": str(executable.realpath),
            "sha256": executable.sha256,
            "version": executable.version,
            "owner_uid": executable.owner_uid,
            "size": executable.size,
        },
        knowledge=knowledge,
        checkout_authority=checkout_sources + ambient,
        prior_evidence=prior_evidence(store, repository, project),
        keeper_obligations=obligations,
        validation_authority=tuple(inputs.validation.commands),
        review_mode=inputs.review_mode,
    )


def verify_registered_onboarding(
    store: Store,
    lock: RepositoryLock,
    repository: GitRepository,
    *,
    project_id: str,
    inputs: ProjectInputs,
    profile: NativeProfile,
    original_branch: str,
) -> OnboardingReceipt:
    """Re-verify a project that was already onboarded, without restating its pair.

    A resumed or later run must not need the original import commits again, but
    it also must not skip verification: the durable project row supplies the pair,
    and everything that acceptance depends on - checkout identity, quiescence,
    maintained documents, executable, configuration approvals and keeper coverage
    at the current accepted fork commit - is re-derived here.  Keeper coverage is
    checked against the latest checkpoint when there is one, because that is where
    the maintained behavior lives now.
    """

    require_validation_entry_points(inputs)
    authorize_profile(profile, inputs)
    layout = verify_checkout_identity(inputs.resolved_location)
    if repository.layout != layout:
        raise SecurityViolation(
            "repository identity differs from the authorized checkout",
            code="PROJECT_REPOSITORY_MISMATCH",
            stage="project",
        )
    project = store.get_project(project_id)
    if repository.checkout != Path(project.checkout_path):
        raise SecurityViolation(
            "the registered project's checkout is not the authorized location",
            code="PROJECT_REPOSITORY_MISMATCH",
            stage="project",
        )
    pair = {
        "accepted_upstream": project.accepted_upstream_commit,
        "accepted_fork": project.accepted_fork_commit,
    }
    require_checkout_quiescence(
        repository,
        expected_branch=original_branch,
        expected_head=project.accepted_fork_commit,
    )
    knowledge = knowledge_identities(inputs)
    verify_executable(
        inputs.executable.path,
        expected_sha256=inputs.executable.sha256,
        expected_version=inputs.executable.version,
        maintained_roots=(inputs.resolved_location,),
    )
    checkout_sources = approved_checkout_authority(inputs)
    ambient = approved_ambient_authority(inputs)
    checkpoint = store.latest_checkpoint(project.project_id)
    coverage_commit = (
        checkpoint.fork_commit if checkpoint is not None
        else project.accepted_fork_commit
    )
    obligations = verify_keeper_obligations(
        repository,
        fork_commit=coverage_commit,
        obligations=inputs.keeper_obligations,
    )
    return OnboardingReceipt(
        project=project,
        pair=pair,
        executable_identity={
            "requested_path": str(inputs.executable.path),
            "sha256": inputs.executable.sha256,
            "version": inputs.executable.version,
        },
        knowledge=knowledge,
        checkout_authority=checkout_sources + ambient,
        prior_evidence=prior_evidence(store, repository, project),
        keeper_obligations=obligations,
        validation_authority=tuple(inputs.validation.commands),
        review_mode=inputs.review_mode,
    )


def prior_evidence(
    store: Store, repository: GitRepository, project: ProjectRecord
) -> dict[str, Any]:
    """Summarize durable state a later run must respect, read-only."""

    checkpoint = store.latest_checkpoint(project.project_id)
    effect = store.pending_effect(project_id=project.project_id)
    accepted_ref = accepted_ref_for(project.project_id)
    return {
        "accepted_ref": accepted_ref,
        "accepted_ref_present": repository.ref_value(accepted_ref) is not None,
        "initial_acceptance_required": checkpoint is None,
        "accepted_checkpoint": (
            None
            if checkpoint is None
            else {
                "checkpoint_id": checkpoint.checkpoint_id,
                "acceptance_kind": checkpoint.acceptance_kind,
                "upstream_commit": checkpoint.upstream_commit,
                "fork_commit": checkpoint.fork_commit,
                "candidate_commit": checkpoint.candidate_commit,
            }
        ),
        "unresolved_effect": (
            None
            if effect is None
            else {
                "operation_id": effect.operation_id,
                "operation_kind": effect.operation_kind,
                "status": effect.status,
            }
        ),
    }
