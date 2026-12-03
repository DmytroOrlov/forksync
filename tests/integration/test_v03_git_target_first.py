import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

from forksync.errors import BlockedError, InvalidInputError, SecurityFailure
from forksync.evidence.collector import (
    EndpointEvidence,
    collect_upstream_change,
    evidence_from_change,
)
from forksync.gitops import checkpoint as checkpoint_module
from forksync.gitops import transaction as transaction_module
from forksync.gitops.recovery import recover_run, rollback_to_backup
from forksync.gitops.topology import (
    is_ancestor,
    observation_of,
    preflight_rebase,
    ref_value,
    run_git,
)
from forksync.gitops.transaction import (
    continue_rebase,
    record_completed_rebase,
    start_rebase,
)
from forksync.maintenance import (
    TargetFirstRequest,
    WorkloadPolicy,
    create_batch_for_selection,
    create_initial_candidate,
    select_target_first,
)
from forksync.runtime.launch import observe_process
from forksync.projects import (
    acquire_repository_lease,
    pin_target,
    register_repository,
    require_owned_lease,
)
from forksync.state.locks import LeaseObservation, ProcessObservation
from forksync.state.persistence import Persistence
from forksync.state.promotion import (
    DEVELOPMENT_ROOT,
    PromotionContext,
    compute_eligibility,
    is_disposable_fixture_repository,
    promote_candidate,
    reconcile_promotion,
    resolve_acceptance_kind,
)
from tests.fixtures.configuration import create_project_run
from tests.fixtures.git_repo import create_git_repo


def git(repository: Path, *arguments: str) -> str:
    return run_git(repository, list(arguments)).stdout.strip()


def write_commit(repository: Path, relative: str, content: str, message: str) -> str:
    path = repository / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    git(repository, "add", "-A")
    git(repository, "commit", "-m", message)
    return git(repository, "rev-parse", "HEAD")


@dataclass
class Scenario:
    root: Path
    repository: Path
    persistence: Persistence
    fixture: object
    registration: object
    lease: object
    contract: object
    profile: object
    u0: str
    f0: str
    upstream: tuple[str, ...]
    target: str
    integration_branch: str = "fork/integration"


def build_clean_scenario(root: Path, name: str) -> Scenario:
    fixture_root = root / name
    fixture_root.mkdir()
    git_fixture = create_git_repo(fixture_root, "repo")
    repository = git_fixture.path
    u0 = write_commit(
        repository,
        "src/engine.py",
        "def process(x):\n    return x * 2\n",
        "U0 initial upstream",
    )
    git(repository, "checkout", "-b", "fork/integration")
    write_commit(
        repository,
        "src/fork_feature.py",
        "def fork_value():\n    return 41 + 1\n",
        "F0 fork behavioral customization",
    )
    f0 = git(repository, "rev-parse", "HEAD")
    git(repository, "checkout", "main")
    upstream = []
    upstream.append(
        write_commit(
            repository,
            "src/engine.py",
            "def process(x):\n    return x * 3\n",
            "U1 upstream engine adjustment",
        )
    )
    upstream.append(
        write_commit(
            repository,
            "src/engine.py",
            "def process(x):\n    return x * 4\n",
            "U2 transient upstream architecture",
        )
    )
    (repository / "src" / "engine.py").unlink()
    upstream.append(
        write_commit(
            repository,
            "src/core.py",
            "def process(x):\n    return x * 5\n",
            "U3 upstream module replacement",
        )
    )
    upstream.append(
        write_commit(
            repository,
            "src/core.py",
            "def process(x):\n    return x * 6\n",
            "U4 later coherent target",
        )
    )
    git(repository, "branch", "unrelated", u0)
    git(repository, "checkout", "fork/integration")
    scenario = _state_scenario(
        root / name,
        repository,
        "clean-" + name,
        u0,
        f0,
        tuple(upstream),
    )
    pin_target(
        scenario.persistence,
        scenario.fixture.run_id,
        repository,
        scenario.target,
    )
    return scenario


def build_conflict_scenario(root: Path, name: str) -> Scenario:
    fixture_root = root / name
    fixture_root.mkdir()
    git_fixture = create_git_repo(fixture_root, "repo")
    repository = git_fixture.path
    u0 = write_commit(
        repository,
        "src/engine.py",
        "def process(x):\n    return x * 2\n",
        "U0 initial upstream",
    )
    git(repository, "checkout", "-b", "fork/integration")
    write_commit(
        repository,
        "src/engine.py",
        "def process(x):\n    return x * 2 + 100\n",
        "F0 fork behavioral customization",
    )
    f0 = git(repository, "rev-parse", "HEAD")
    git(repository, "checkout", "main")
    upstream = []
    for index, factor in enumerate((3, 4, 5), start=1):
        upstream.append(
            write_commit(
                repository,
                "src/engine.py",
                f"def process(x):\n    return x * {factor}\n",
                f"U{index} upstream implementation change",
            )
        )
    git(repository, "branch", "unrelated", u0)
    git(repository, "checkout", "fork/integration")
    scenario = _state_scenario(
        root / name,
        repository,
        "conflict-" + name,
        u0,
        f0,
        tuple(upstream),
    )
    pin_target(
        scenario.persistence,
        scenario.fixture.run_id,
        repository,
        scenario.target,
    )
    return scenario


def _state_scenario(
    root: Path,
    repository: Path,
    human_id: str,
    u0: str,
    f0: str,
    upstream: tuple[str, ...],
) -> Scenario:
    persistence = Persistence(root / "state.db").initialize()
    fixture = create_project_run(persistence, human_id)
    runtime = persistence.repositories.create_runtime_installation(
        installation_path="/fixture/runtime",
        realpath="/fixture/runtime",
        sha256="a" * 64,
        version="fixture-1",
    )
    profile = persistence.repositories.create_execution_profile(
        runtime.runtime_id,
        provider="fixture-provider",
        model="fixture-model",
        agent="fixture-agent",
        focus="fixture",
    )
    contract = persistence.repositories.create_contract_version(
        fixture.project_id,
        source_path="contract.json",
        content_hash="b" * 64,
        version="1",
        status="approved",
        approved_by="operator-fixture",
        approved_at=1,
    )
    registration = register_repository(
        persistence, fixture.project_id, repository
    )
    lease = acquire_repository_lease(
        persistence,
        fixture.project_id,
        fixture.run_id,
        repository,
        owner_pid=os.getpid(),
        owner_start=observe_process(os.getpid()).process_start,
    )
    require_owned_lease(
        persistence,
        lease.lease_id,
        project_id=fixture.project_id,
        run_id=fixture.run_id,
        path=repository,
    )
    return Scenario(
        root=root,
        repository=repository,
        persistence=persistence,
        fixture=fixture,
        registration=registration,
        lease=lease,
        contract=contract,
        profile=profile,
        u0=u0,
        f0=f0,
        upstream=upstream,
        target=upstream[-1],
    )


def promotion_context(
    scenario: Scenario,
    *,
    fixture_only: bool = True,
    accepted_base_checkpoint_id: str | None = None,
) -> PromotionContext:
    observation = observation_of(scenario.repository)
    return PromotionContext(
        repository_path=scenario.repository,
        branch=scenario.integration_branch,
        observed_head=observation.head,
        observed_tree=observation.tree,
        contract_id=scenario.contract.contract_id,
        execution_profile_id=scenario.profile.execution_profile_id,
        lease_id=scenario.lease.lease_id,
        fixture_only=fixture_only,
        fixture_basis="v03_integration_fixture" if fixture_only else None,
        accepted_base_checkpoint_id=accepted_base_checkpoint_id,
    )


def accept_initial(scenario: Scenario):
    candidate = create_initial_candidate(
        scenario.persistence,
        run_id=scenario.fixture.run_id,
        repository=scenario.repository,
        branch=scenario.integration_branch,
        upstream_sha=scenario.u0,
        fork_sha=scenario.f0,
    )
    promotion = promote_candidate(
        scenario.persistence,
        candidate_id=candidate.candidate_id,
        context=promotion_context(scenario),
    )
    return candidate, promotion


def prepare_clean_advance(root: Path, name: str):
    scenario = build_clean_scenario(root, name)
    initial_candidate, initial_promotion = accept_initial(scenario)
    evidence = evidence_from_change(
        collect_upstream_change(
            scenario.repository,
            scenario.u0,
            scenario.target,
            accepted_fork=scenario.f0,
        ),
        keeper_ids=("keeper-fork-value",),
        surviving_owners=("src/fork_feature.py",),
    )
    request = TargetFirstRequest(
        upstream_base=scenario.u0,
        accepted_fork=scenario.f0,
        target=scenario.target,
        target_evidence=evidence,
    )
    selection = select_target_first(request)
    batch = create_batch_for_selection(
        scenario.persistence, scenario.fixture.run_id, request, selection
    )
    facts = preflight_rebase(
        scenario.repository,
        authorized_path=scenario.registration.project_path.canonical_path,
        branch=scenario.integration_branch,
        accepted_upstream=scenario.u0,
        accepted_fork=scenario.f0,
        target=scenario.target,
        expected_fingerprint=scenario.registration.fingerprint,
        lease_owned=True,
    )
    return (
        scenario,
        initial_candidate,
        initial_promotion,
        request,
        selection,
        batch,
        facts,
    )


def clear_clean_advance(root: Path, name: str):
    (
        scenario,
        initial_candidate,
        initial_promotion,
        request,
        selection,
        batch,
        facts,
    ) = prepare_clean_advance(root, name)
    result = start_rebase(
        scenario.persistence,
        run_id=scenario.fixture.run_id,
        batch_id=batch.batch_id,
        base_checkpoint=initial_promotion.checkpoint,
        repository=scenario.repository,
        branch=scenario.integration_branch,
        target_commit=facts.target_commit,
    )
    return scenario, initial_candidate, initial_promotion, request, selection, result


class TargetFirstSelectionTests(unittest.TestCase):
    def _evidence(self, endpoint: str, count: int, **kwargs) -> EndpointEvidence:
        paths = tuple(f"module/{index:02d}.py" for index in range(count))
        return EndpointEvidence(
            endpoint=endpoint,
            changed_paths=paths,
            **kwargs,
        )

    def test_five_target_first_behaviors(self):
        target = "a" * 40
        earlier = "b" * 40
        older = "c" * 40
        with self.subTest("later manageable target avoids intermediate adaptation"):
            request = TargetFirstRequest(
                upstream_base="0" * 40,
                accepted_fork="1" * 40,
                target=target,
                target_evidence=self._evidence(
                    target, 4, keeper_ids=("keeper-a",)
                ),
                earlier_endpoints=(
                    self._evidence(earlier, 30),
                ),
            )
            selection = select_target_first(request)
            self.assertEqual(selection.outcome, "target_selected")
            self.assertEqual(selection.batch_end, target)
            self.assertEqual(selection.preserved_keepers, ("keeper-a",))

        with self.subTest("transient difficult state does not hide later target"):
            request = TargetFirstRequest(
                upstream_base="0" * 40,
                accepted_fork="1" * 40,
                target=target,
                target_evidence=self._evidence(target, 3),
                earlier_endpoints=(
                    self._evidence(
                        earlier,
                        40,
                        conflict_paths=tuple(f"conflict/{i}.py" for i in range(6)),
                        keeper_risk=True,
                    ),
                ),
            )
            selection = select_target_first(request)
            self.assertEqual(selection.outcome, "target_selected")
            self.assertEqual(selection.batch_end, target)

        with self.subTest("large interval stays selected through decomposition"):
            groups = tuple(
                tuple(f"module/{index:02d}.py" for index in range(start, start + 5))
                for start in (0, 5, 10)
            )
            request = TargetFirstRequest(
                upstream_base="0" * 40,
                accepted_fork="1" * 40,
                target=target,
                target_evidence=self._evidence(
                    target,
                    15,
                    coherent_groups=groups,
                    dependencies=("dep-a", "dep-b"),
                ),
            )
            selection = select_target_first(request)
            self.assertEqual(selection.outcome, "assignment_decomposition")
            self.assertEqual(selection.batch_end, target)
            self.assertEqual(len(selection.assignment_groups), 3)

        with self.subTest("materially unmanageable target falls back"):
            request = TargetFirstRequest(
                upstream_base="0" * 40,
                accepted_fork="1" * 40,
                target=target,
                target_evidence=self._evidence(target, 30),
                earlier_endpoints=(
                    self._evidence(older, 5, keeper_ids=("keeper-old",)),
                    self._evidence(earlier, 30),
                ),
            )
            selection = select_target_first(request)
            self.assertEqual(selection.outcome, "earlier_endpoint_selected")
            self.assertEqual(selection.batch_end, older)
            self.assertIn("target_interval_too_large", selection.reasons)
            self.assertEqual(selection.preserved_keepers, ("keeper-old",))

        with self.subTest("keepers and security are never sacrificed"):
            request = TargetFirstRequest(
                upstream_base="0" * 40,
                accepted_fork="1" * 40,
                target=target,
                target_evidence=self._evidence(
                    target,
                    3,
                    keeper_risk=True,
                    security_risk=True,
                ),
                earlier_endpoints=(
                    self._evidence(
                        older,
                        4,
                        keeper_ids=("keeper-safe",),
                        security_boundaries=("auth-boundary",),
                    ),
                ),
            )
            selection = select_target_first(request)
            self.assertEqual(selection.outcome, "earlier_endpoint_selected")
            self.assertEqual(selection.batch_end, older)
            self.assertEqual(selection.preserved_keepers, ("keeper-safe",))
            self.assertEqual(
                selection.preserved_security_boundaries, ("auth-boundary",)
            )
            unsafe_only = select_target_first(
                TargetFirstRequest(
                    upstream_base="0" * 40,
                    accepted_fork="1" * 40,
                    target=target,
                    target_evidence=self._evidence(
                        target, 3, security_risk=True
                    ),
                )
            )
            self.assertEqual(unsafe_only.outcome, "hold")
            unknown = select_target_first(
                TargetFirstRequest(
                    upstream_base="0" * 40,
                    accepted_fork="1" * 40,
                    target=target,
                    target_evidence=self._evidence(
                        target, 3, requires_evidence=("keeper semantics",)
                    ),
                )
            )
            self.assertEqual(unknown.outcome, "needs_evidence")

        with self.subTest("earlier endpoint evaluation is bounded"):
            many = tuple(
                self._evidence(f"{index:040x}", 4) for index in range(1, 7)
            )
            selection = select_target_first(
                TargetFirstRequest(
                    upstream_base="0" * 40,
                    accepted_fork="1" * 40,
                    target=target,
                    target_evidence=self._evidence(target, 30),
                    earlier_endpoints=many,
                    policy=WorkloadPolicy(max_earlier_endpoints=2),
                )
            )
            self.assertEqual(selection.outcome, "earlier_endpoint_selected")
            self.assertIn(selection.batch_end, {many[-1].endpoint, many[-2].endpoint})


class V03GitIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-v03-")
        self.root = Path(self.directory.name).resolve()

    def tearDown(self):
        self.directory.cleanup()

    def test_clean_direct_rebase_target_first_ancestry_behavior_and_promotion(self):
        scenario = build_clean_scenario(self.root, "clean")
        initial_candidate, initial_promotion = accept_initial(scenario)
        self.assertEqual(initial_promotion.checkpoint.acceptance_kind, "initial")
        self.assertIsNone(initial_promotion.checkpoint.parent_checkpoint_id)
        self.assertTrue(
            initial_promotion.checkpoint.ref_name.startswith(
                "refs/forksync/fixture-checkpoints/"
            )
        )
        self.assertEqual(
            scenario.persistence.repositories.get_run(
                scenario.fixture.run_id
            ).start_checkpoint_id,
            initial_promotion.checkpoint.checkpoint_id,
        )
        self.assertEqual(
            resolve_acceptance_kind(None, None),
            "initial",
        )
        self.assertEqual(
            resolve_acceptance_kind(
                "migration", initial_promotion.checkpoint
            ),
            "migration",
        )
        with self.assertRaises(BlockedError):
            resolve_acceptance_kind("migration", None)
        with self.assertRaises(BlockedError):
            resolve_acceptance_kind("initial", initial_promotion.checkpoint)
        with self.assertRaises(InvalidInputError):
            scenario.persistence.repositories.create_candidate(
                scenario.fixture.run_id,
                upstream_sha=scenario.u0,
                acceptance_kind="migration",
                head_sha=scenario.f0,
                tree_sha=git(scenario.repository, "rev-parse", "HEAD^{tree}"),
                branch=scenario.integration_branch,
            )

        change = collect_upstream_change(
            scenario.repository,
            scenario.u0,
            scenario.target,
            accepted_fork=scenario.f0,
        )
        self.assertIn("src/core.py", change.changed_paths)
        self.assertIn("src/engine.py", change.deleted_paths)
        self.assertEqual(change.conflict_candidates, ())
        evidence = evidence_from_change(
            change,
            keeper_ids=("keeper-fork-value",),
            surviving_owners=("src/fork_feature.py",),
        )
        transient_endpoint = scenario.upstream[1]
        request = TargetFirstRequest(
            upstream_base=scenario.u0,
            accepted_fork=scenario.f0,
            target=scenario.target,
            target_evidence=evidence,
            earlier_endpoints=(
                EndpointEvidence(
                    endpoint=transient_endpoint,
                    changed_paths=tuple(
                        f"transient/{index}.py" for index in range(20)
                    ),
                    keeper_risk=True,
                ),
            ),
        )
        selection = select_target_first(request)
        self.assertEqual(selection.outcome, "target_selected")
        self.assertEqual(selection.batch_end, scenario.target)
        self.assertNotEqual(selection.batch_end, transient_endpoint)
        batch = create_batch_for_selection(
            scenario.persistence, scenario.fixture.run_id, request, selection
        )
        self.assertEqual(batch.selection_reason, "target_selected")

        unrelated_before = ref_value(
            scenario.repository, "refs/heads/unrelated"
        )
        fork_head_before = git(scenario.repository, "rev-parse", "HEAD")
        self.assertEqual(fork_head_before, scenario.f0)
        facts = preflight_rebase(
            scenario.repository,
            authorized_path=scenario.registration.project_path.canonical_path,
            branch=scenario.integration_branch,
            accepted_upstream=scenario.u0,
            accepted_fork=scenario.f0,
            target=scenario.target,
            expected_fingerprint=scenario.registration.fingerprint,
            lease_owned=True,
        )

        original_run_git = transaction_module.run_git

        def checked_git(repository, arguments, **kwargs):
            if arguments and arguments[0] == "update-ref":
                operations = scenario.persistence.journal.list_for_run(
                    scenario.fixture.run_id
                )
                self.assertTrue(
                    any(
                        operation.kind == "backup_ref"
                        and operation.state in {"intended", "started"}
                        for operation in operations
                    )
                )
            if arguments[:2] == ["rebase", "--onto"]:
                operations = scenario.persistence.journal.list_for_run(
                    scenario.fixture.run_id
                )
                self.assertTrue(
                    any(
                        operation.kind == "rebase"
                        and operation.state == "started"
                        for operation in operations
                    )
                )
            return original_run_git(repository, arguments, **kwargs)

        with mock.patch.object(
            transaction_module, "run_git", side_effect=checked_git
        ):
            result = start_rebase(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                batch_id=batch.batch_id,
                base_checkpoint=initial_promotion.checkpoint,
                repository=scenario.repository,
                branch=scenario.integration_branch,
                target_commit=facts.target_commit,
            )
        self.assertEqual(result.status, "completed")
        self.assertIsNotNone(result.candidate)
        fork_head_after = result.head_after
        self.assertNotEqual(fork_head_after, fork_head_before)
        self.assertEqual(
            ref_value(scenario.repository, result.backup_ref),
            fork_head_before,
        )
        self.assertEqual(
            ref_value(scenario.repository, "refs/heads/unrelated"),
            unrelated_before,
        )
        for upstream_commit in scenario.upstream:
            self.assertTrue(
                is_ancestor(
                    scenario.repository, upstream_commit, fork_head_after
                )
            )
        self.assertTrue(
            is_ancestor(scenario.repository, scenario.u0, fork_head_after)
        )
        self.assertEqual(
            git(scenario.repository, "rev-parse", "HEAD^{tree}"),
            result.candidate.tree_sha,
        )

        behavior = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                "import sys; sys.path.insert(0, 'src'); "
                "import fork_feature, core; "
                "print(fork_feature.fork_value(), core.process(2))",
            ],
            cwd=scenario.repository,
            env={
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "PYTHONPATH": str(scenario.repository / "src"),
            },
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(behavior.stdout.strip(), "42 12")

        original_checkpoint_git = checkpoint_module.run_git

        def checked_checkpoint_git(repository, arguments, **kwargs):
            if arguments and arguments[0] == "update-ref":
                operations = scenario.persistence.journal.list_for_run(
                    scenario.fixture.run_id
                )
                self.assertTrue(
                    any(
                        operation.subject_type == "promotion"
                        and operation.state in {"intended", "started"}
                        for operation in operations
                    )
                )
            return original_checkpoint_git(repository, arguments, **kwargs)

        with mock.patch.object(
            checkpoint_module, "run_git", side_effect=checked_checkpoint_git
        ):
            migration = promote_candidate(
                scenario.persistence,
                candidate_id=result.candidate.candidate_id,
                context=promotion_context(
                    scenario,
                    accepted_base_checkpoint_id=(
                        initial_promotion.checkpoint.checkpoint_id
                    ),
                ),
            )
        self.assertEqual(migration.checkpoint.acceptance_kind, "migration")
        self.assertEqual(
            migration.checkpoint.parent_checkpoint_id,
            initial_promotion.checkpoint.checkpoint_id,
        )
        self.assertEqual(
            migration.checkpoint.fork_sha, result.candidate.head_sha
        )
        self.assertEqual(
            migration.checkpoint.tree_sha, result.candidate.tree_sha
        )
        self.assertEqual(
            ref_value(scenario.repository, migration.checkpoint.ref_name),
            result.candidate.head_sha,
        )
        with scenario.persistence.read_connection() as connection:
            checkpoints = connection.execute(
                "SELECT acceptance_kind, upstream_sha FROM checkpoint "
                "WHERE run_id = ? ORDER BY created_at",
                (scenario.fixture.run_id,),
            ).fetchall()
            batches = connection.execute(
                "SELECT end_upstream FROM batch WHERE run_id = ?",
                (scenario.fixture.run_id,),
            ).fetchall()
        self.assertEqual(
            [row["acceptance_kind"] for row in checkpoints],
            ["initial", "migration"],
        )
        self.assertEqual(len(batches), 1)
        self.assertEqual(batches[0]["end_upstream"], scenario.target)
        self.assertNotIn(
            transient_endpoint,
            {row["upstream_sha"] for row in checkpoints},
        )
        self.assertEqual(
            scenario.persistence.repositories.get_run(
                scenario.fixture.run_id
            ).start_checkpoint_id,
            initial_promotion.checkpoint.checkpoint_id,
        )
        worktrees = git(scenario.repository, "worktree", "list", "--porcelain")
        self.assertEqual(worktrees.count("worktree "), 1)

    def test_conflicting_rebase_captures_draft_and_controller_continues(self):
        scenario = build_conflict_scenario(self.root, "conflict")
        initial_candidate, initial_promotion = accept_initial(scenario)
        change = collect_upstream_change(
            scenario.repository,
            scenario.u0,
            scenario.target,
            accepted_fork=scenario.f0,
        )
        self.assertEqual(change.conflict_candidates, ("src/engine.py",))
        request = TargetFirstRequest(
            upstream_base=scenario.u0,
            accepted_fork=scenario.f0,
            target=scenario.target,
            target_evidence=evidence_from_change(
                change, keeper_ids=("keeper-fork-value",)
            ),
        )
        selection = select_target_first(request)
        self.assertEqual(selection.outcome, "target_selected")
        batch = create_batch_for_selection(
            scenario.persistence, scenario.fixture.run_id, request, selection
        )
        facts = preflight_rebase(
            scenario.repository,
            authorized_path=scenario.registration.project_path.canonical_path,
            branch=scenario.integration_branch,
            accepted_upstream=scenario.u0,
            accepted_fork=scenario.f0,
            target=scenario.target,
            expected_fingerprint=scenario.registration.fingerprint,
            lease_owned=True,
        )
        fork_head_before = git(scenario.repository, "rev-parse", "HEAD")
        result = start_rebase(
            scenario.persistence,
            run_id=scenario.fixture.run_id,
            batch_id=batch.batch_id,
            base_checkpoint=initial_promotion.checkpoint,
            repository=scenario.repository,
            branch=scenario.integration_branch,
            target_commit=facts.target_commit,
        )
        self.assertEqual(result.status, "conflict")
        self.assertIsNone(result.candidate)
        self.assertIsNotNone(result.draft)
        draft = result.draft
        self.assertEqual(json.loads(draft.conflict_paths_json), ["src/engine.py"])
        self.assertEqual(draft.rebase_state, "rebase-merge")
        stages = json.loads(draft.index_state_json)["src/engine.py"]
        self.assertEqual([entry["stage"] for entry in stages], ["1", "2", "3"])
        with scenario.persistence.read_connection() as connection:
            candidate_count = connection.execute(
                "SELECT COUNT(*) FROM candidate WHERE run_id = ?",
                (scenario.fixture.run_id,),
            ).fetchone()[0]
        self.assertEqual(candidate_count, 1)
        conflict_text = (scenario.repository / "src" / "engine.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("<<<<<<< HEAD", conflict_text)
        captured = json.loads(
            scenario.persistence.artifacts.get(
                draft.worktree_manifest_artifact_id
            ).decode("utf-8")
        )
        entry = next(
            item for item in captured["entries"] if item["path"] == "src/engine.py"
        )
        self.assertEqual(
            entry["sha256"],
            hashlib.sha256(conflict_text.encode("utf-8")).hexdigest(),
        )

        (scenario.repository / "src" / "engine.py").write_text(
            "def process(x):\n    return x * 5 + 100\n", encoding="utf-8"
        )
        with self.assertRaises(SecurityFailure) as unauthorized:
            continue_rebase(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                batch_id=batch.batch_id,
                base_checkpoint=initial_promotion.checkpoint,
                rebase_operation_id=result.operation_id,
                draft=draft,
                repository=scenario.repository,
                branch=scenario.integration_branch,
                target_commit=facts.target_commit,
                authorized_paths=["src/other.py"],
            )
        self.assertEqual(
            unauthorized.exception.code, "DRAFT_UNAUTHORIZED_CHANGE"
        )
        original_run_git = transaction_module.run_git

        def checked_git(repository, arguments, **kwargs):
            operations = scenario.persistence.journal.list_for_run(
                scenario.fixture.run_id
            )
            if arguments and arguments[0] == "add":
                self.assertTrue(
                    any(
                        operation.kind == "stage_conflicts"
                        and operation.state == "started"
                        for operation in operations
                    )
                )
            if arguments[:2] == ["rebase", "--continue"]:
                self.assertTrue(
                    any(
                        operation.kind == "rebase_continue"
                        and operation.state == "started"
                        for operation in operations
                    )
                )
            return original_run_git(repository, arguments, **kwargs)

        with mock.patch.object(
            transaction_module, "run_git", side_effect=checked_git
        ):
            continued = continue_rebase(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                batch_id=batch.batch_id,
                base_checkpoint=initial_promotion.checkpoint,
                rebase_operation_id=result.operation_id,
                draft=draft,
                repository=scenario.repository,
                branch=scenario.integration_branch,
                target_commit=facts.target_commit,
                authorized_paths=["src/engine.py"],
            )
        self.assertEqual(continued.status, "completed")
        self.assertIsNotNone(continued.candidate)
        self.assertEqual(
            scenario.persistence.repositories.get_draft_state(
                draft.draft_id
            ).status,
            "resolved",
        )
        self.assertEqual(
            continued.candidate.draft_id, draft.draft_id
        )
        self.assertTrue(
            is_ancestor(
                scenario.repository, scenario.target, continued.head_after
            )
        )
        self.assertNotEqual(continued.head_after, fork_head_before)
        self.assertEqual(
            (scenario.repository / "src" / "engine.py").read_text(
                encoding="utf-8"
            ),
            "def process(x):\n    return x * 5 + 100\n",
        )
        behavior = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                "import sys; sys.path.insert(0, 'src'); "
                "import engine; print(engine.process(2))",
            ],
            cwd=scenario.repository,
            env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(behavior.stdout.strip(), "110")
        migration = promote_candidate(
            scenario.persistence,
            candidate_id=continued.candidate.candidate_id,
            context=promotion_context(
                scenario,
                accepted_base_checkpoint_id=(
                    initial_promotion.checkpoint.checkpoint_id
                ),
            ),
        )
        self.assertEqual(migration.checkpoint.acceptance_kind, "migration")
        self.assertEqual(
            migration.checkpoint.parent_checkpoint_id,
            initial_promotion.checkpoint.checkpoint_id,
        )
        self.assertEqual(
            ref_value(scenario.repository, migration.checkpoint.ref_name),
            continued.candidate.head_sha,
        )

    def test_unsafe_topology_and_mutation_authority_are_rejected(self):
        scenario = build_clean_scenario(self.root, "unsafe")
        initial_candidate, initial_promotion = accept_initial(scenario)
        def_refs = git(
            scenario.repository,
            "for-each-ref",
            "--format=%(refname) %(objectname)",
        )
        allowed = dict(
            authorized_path=scenario.registration.project_path.canonical_path,
            branch=scenario.integration_branch,
            accepted_upstream=scenario.u0,
            accepted_fork=scenario.f0,
            target=scenario.target,
            expected_fingerprint=scenario.registration.fingerprint,
            lease_owned=True,
        )
        dirty_path = scenario.repository / "unknown-work.txt"
        dirty_path.write_text("unknown user work\n", encoding="utf-8")
        with self.assertRaises(BlockedError) as dirty:
            preflight_rebase(scenario.repository, **allowed)
        self.assertEqual(dirty.exception.code, "HOLD_GIT_DIRTY")
        dirty_path.unlink()
        with self.assertRaises(BlockedError) as unleased:
            preflight_rebase(
                scenario.repository, **{**allowed, "lease_owned": False}
            )
        self.assertEqual(unleased.exception.code, "HOLD_GIT_LEASE_REQUIRED")
        with self.assertRaises(SecurityFailure) as fingerprint:
            preflight_rebase(
                scenario.repository,
                **{**allowed, "expected_fingerprint": "0" * 64},
            )
        self.assertEqual(
            fingerprint.exception.code, "GIT_REPOSITORY_IDENTITY_MISMATCH"
        )
        unauthorized = self.root / "not-the-checkout"
        unauthorized.mkdir()
        with self.assertRaises(SecurityFailure) as checkout:
            preflight_rebase(
                scenario.repository,
                **{**allowed, "authorized_path": unauthorized},
            )
        self.assertEqual(
            checkout.exception.code, "GIT_UNAUTHORIZED_CHECKOUT"
        )
        self.assertEqual(
            git(
                scenario.repository,
                "for-each-ref",
                "--format=%(refname) %(objectname)",
            ),
            def_refs,
        )
        self.assertIsNone(
            ref_value(scenario.repository, "refs/forksync/backups")
        )

        git(scenario.repository, "checkout", "main")
        with self.assertRaises(BlockedError) as branch:
            preflight_rebase(scenario.repository, **allowed)
        self.assertEqual(branch.exception.code, "HOLD_GIT_BRANCH")
        git(scenario.repository, "checkout", "fork/integration")
        git(
            scenario.repository,
            "commit",
            "--allow-empty",
            "-m",
            "unexpected fork head",
        )
        with self.assertRaises(BlockedError) as head:
            preflight_rebase(scenario.repository, **allowed)
        self.assertEqual(head.exception.code, "HOLD_GIT_HEAD_NOT_FORK")
        git(scenario.repository, "reset", "--hard", scenario.f0)
        self.assertEqual(
            git(scenario.repository, "rev-parse", "HEAD"), scenario.f0
        )

        with self.assertRaises(BlockedError) as repeated_initial:
            create_initial_candidate(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                repository=scenario.repository,
                branch=scenario.integration_branch,
                upstream_sha=scenario.u0,
                fork_sha=scenario.f0,
            )
        self.assertEqual(
            repeated_initial.exception.code,
            "HOLD_INITIAL_ACCEPTANCE_ALREADY_EXISTS",
        )
        run_git(
            scenario.repository,
            ["config", "--local", "filter.evil.clean", "false"],
        )
        with self.assertRaises(BlockedError) as unsupported_config:
            preflight_rebase(scenario.repository, **allowed)
        self.assertEqual(
            unsupported_config.exception.code,
            "HOLD_GIT_UNSUPPORTED_CONFIG",
        )
        run_git(
            scenario.repository,
            ["config", "--local", "--unset", "filter.evil.clean"],
        )

        start_batch = scenario.persistence.repositories.create_batch(
            scenario.fixture.run_id,
            start_upstream=scenario.u0,
            end_upstream=scenario.target,
            selection_reason="target_selected",
        )
        head_before_start = git(scenario.repository, "rev-parse", "HEAD")
        scenario.persistence.leases.release(
            scenario.lease.lease_id,
            owner_pid=scenario.lease.owner_pid,
            owner_start=scenario.lease.owner_start,
            observation=LeaseObservation(
                owner_pid=scenario.lease.owner_pid,
                owner_start=scenario.lease.owner_start,
                owner_active=False,
                external_operations_resolved=True,
            ),
        )
        with self.assertRaises(BlockedError) as unauthorized_start:
            start_rebase(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                batch_id=start_batch.batch_id,
                base_checkpoint=initial_promotion.checkpoint,
                repository=scenario.repository,
                branch=scenario.integration_branch,
                target_commit=scenario.target,
            )
        self.assertEqual(
            unauthorized_start.exception.code, "HOLD_GIT_LEASE_REQUIRED"
        )
        self.assertEqual(
            git(scenario.repository, "rev-parse", "HEAD"), head_before_start
        )
        self.assertIsNone(ref_value(scenario.repository, "refs/forksync/backups"))

        interval_scenario = build_clean_scenario(
            self.root, "endpoint-interval"
        )
        interval_initial_candidate, interval_initial_promotion = accept_initial(
            interval_scenario
        )
        git(interval_scenario.repository, "checkout", "-b", "off-interval", interval_scenario.u0)
        off_interval = write_commit(
            interval_scenario.repository,
            "off-interval.txt",
            "outside the pinned target interval\n",
            "off-interval commit",
        )
        git(
            interval_scenario.repository,
            "checkout",
            interval_scenario.integration_branch,
        )
        off_batch = interval_scenario.persistence.repositories.create_batch(
            interval_scenario.fixture.run_id,
            start_upstream=interval_scenario.u0,
            end_upstream=off_interval,
            selection_reason="earlier_endpoint_selected",
        )
        with self.assertRaises(BlockedError) as outside:
            start_rebase(
                interval_scenario.persistence,
                run_id=interval_scenario.fixture.run_id,
                batch_id=off_batch.batch_id,
                base_checkpoint=interval_initial_promotion.checkpoint,
                repository=interval_scenario.repository,
                branch=interval_scenario.integration_branch,
                target_commit=off_interval,
            )
        self.assertEqual(
            outside.exception.code, "HOLD_ENDPOINT_OUTSIDE_TARGET"
        )
        self.assertEqual(
            git(interval_scenario.repository, "rev-parse", "HEAD"),
            interval_scenario.f0,
        )
        self.assertIsNone(
            ref_value(interval_scenario.repository, "refs/forksync/backups")
        )

        production_scenario = build_clean_scenario(
            self.root, "production-authority"
        )
        production_candidate = create_initial_candidate(
            production_scenario.persistence,
            run_id=production_scenario.fixture.run_id,
            repository=production_scenario.repository,
            branch=production_scenario.integration_branch,
            upstream_sha=production_scenario.u0,
            fork_sha=production_scenario.f0,
        )
        with self.assertRaises(BlockedError) as production:
            promote_candidate(
                production_scenario.persistence,
                candidate_id=production_candidate.candidate_id,
                context=promotion_context(
                    production_scenario, fixture_only=False
                ),
            )
        self.assertEqual(production.exception.code, "PROMOTION_NOT_ELIGIBLE")
        self.assertIn(
            "candidate_validation_and_review_required",
            production.exception.diagnostic.message,
        )
        with production_scenario.persistence.read_connection() as connection:
            failed = connection.execute(
                "SELECT state FROM checkpoint_promotion WHERE candidate_id = ?",
                (production_candidate.candidate_id,),
            ).fetchone()
            checkpoint_count = connection.execute(
                "SELECT COUNT(*) FROM checkpoint WHERE run_id = ?",
                (production_scenario.fixture.run_id,),
            ).fetchone()[0]
        self.assertEqual(failed["state"], "failed")
        self.assertEqual(checkpoint_count, 0)
        self.assertFalse(is_disposable_fixture_repository(DEVELOPMENT_ROOT))
        self.assertEqual(
            git(scenario.repository, "worktree", "list", "--porcelain").count(
                "worktree "
            ),
            1,
        )

    def test_interruption_rollback_lease_safety_and_ref_db_reconciliation(self):
        with self.subTest("interrupted conflicting rebase rolls back safely"):
            scenario = build_conflict_scenario(self.root, "interrupted")
            initial_candidate, initial_promotion = accept_initial(scenario)
            request = TargetFirstRequest(
                upstream_base=scenario.u0,
                accepted_fork=scenario.f0,
                target=scenario.target,
                target_evidence=evidence_from_change(
                    collect_upstream_change(
                        scenario.repository,
                        scenario.u0,
                        scenario.target,
                        accepted_fork=scenario.f0,
                    )
                ),
            )
            selection = select_target_first(request)
            batch = create_batch_for_selection(
                scenario.persistence,
                scenario.fixture.run_id,
                request,
                selection,
            )
            facts = preflight_rebase(
                scenario.repository,
                authorized_path=scenario.registration.project_path.canonical_path,
                branch=scenario.integration_branch,
                accepted_upstream=scenario.u0,
                accepted_fork=scenario.f0,
                target=scenario.target,
                expected_fingerprint=scenario.registration.fingerprint,
                lease_owned=True,
            )
            result = start_rebase(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                batch_id=batch.batch_id,
                base_checkpoint=initial_promotion.checkpoint,
                repository=scenario.repository,
                branch=scenario.integration_branch,
                target_commit=facts.target_commit,
            )
            self.assertEqual(result.status, "conflict")
            recovered = recover_run(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                repository=scenario.repository,
                branch=scenario.integration_branch,
            )
            self.assertEqual(recovered.status, "rebase_in_progress")
            self.assertEqual(recovered.backup_head, scenario.f0)
            self.assertIsNotNone(recovered.backup_ref)
            unknown_edit = scenario.repository / "unexpected-note.txt"
            unknown_edit.write_text("user edit during conflict\n", encoding="utf-8")
            with self.assertRaises(BlockedError) as unknown_draft:
                rollback_to_backup(
                    scenario.persistence,
                    run_id=scenario.fixture.run_id,
                    repository=scenario.repository,
                    branch=scenario.integration_branch,
                    backup_ref=recovered.backup_ref,
                    backup_head=recovered.backup_head,
                    reason="simulated controller interruption",
                )
            self.assertEqual(
                unknown_draft.exception.code,
                "HOLD_ROLLBACK_UNKNOWN_DRAFT_CHANGES",
            )
            self.assertTrue(unknown_edit.exists())
            self.assertEqual(
                observation_of(scenario.repository).in_progress,
                "rebase-merge",
            )
            unknown_edit.unlink()
            rollback = rollback_to_backup(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                repository=scenario.repository,
                branch=scenario.integration_branch,
                backup_ref=recovered.backup_ref,
                backup_head=recovered.backup_head,
                reason="simulated controller interruption",
            )
            self.assertTrue(rollback.aborted_rebase)
            self.assertEqual(rollback.head, scenario.f0)
            self.assertEqual(
                git(scenario.repository, "rev-parse", "HEAD"), scenario.f0
            )
            self.assertEqual(
                scenario.persistence.repositories.get_checkpoint(
                    initial_promotion.checkpoint.checkpoint_id
                ),
                initial_promotion.checkpoint,
            )
            self.assertEqual(
                ref_value(
                    scenario.repository,
                    initial_promotion.checkpoint.ref_name,
                ),
                scenario.f0,
            )
            with scenario.persistence.read_connection() as connection:
                self.assertEqual(
                    connection.execute(
                        "SELECT COUNT(*) FROM checkpoint WHERE run_id = ?",
                        (scenario.fixture.run_id,),
                    ).fetchone()[0],
                    1,
                )
            with scenario.persistence.transaction() as connection:
                connection.execute(
                    "UPDATE lock_lease SET expires_at = ? WHERE lease_id = ?",
                    (1, scenario.lease.lease_id),
                )
            with self.assertRaises(BlockedError) as taken:
                acquire_repository_lease(
                    scenario.persistence,
                    scenario.fixture.project_id,
                    scenario.fixture.run_id,
                    scenario.repository,
                    owner_pid=os.getpid() + 1,
                    owner_start="other-owner",
                )
            self.assertEqual(taken.exception.code, "LEASE_HELD")
            child_active = scenario.persistence.leases.reconcile(
                scenario.lease.lease_id,
                LeaseObservation(
                    owner_pid=scenario.lease.owner_pid,
                    owner_start=scenario.lease.owner_start,
                    owner_active=False,
                    children=(
                        ProcessObservation(
                            pid=os.getpid(),
                            process_start="child-start",
                            active=True,
                        ),
                    ),
                    external_operations_resolved=True,
                ),
            )
            self.assertFalse(child_active.released)
            self.assertTrue(
                any(reason.startswith("child_active") for reason in child_active.reasons)
            )
            released = scenario.persistence.leases.reconcile(
                scenario.lease.lease_id,
                LeaseObservation(
                    owner_pid=scenario.lease.owner_pid,
                    owner_start=scenario.lease.owner_start,
                    owner_active=False,
                    children=(
                        ProcessObservation(
                            pid=os.getpid(),
                            process_start="child-start",
                            active=False,
                        ),
                    ),
                    external_operations_resolved=True,
                ),
            )
            self.assertTrue(released.released)
            self.assertEqual(
                ref_value(
                    scenario.repository,
                    initial_promotion.checkpoint.ref_name,
                ),
                scenario.f0,
            )

        with self.subTest("promotion intent without ref is safe to retry"):
            scenario, _, initial_promotion, _, _, result = clear_clean_advance(
                self.root, "intent-advance"
            )
            context = promotion_context(
                scenario,
                accepted_base_checkpoint_id=(
                    initial_promotion.checkpoint.checkpoint_id
                ),
            )
            eligibility = compute_eligibility(
                scenario.persistence, result.candidate, context
            )
            self.assertTrue(eligibility.eligible, eligibility.reasons)
            promotion = (
                scenario.persistence.repositories.create_checkpoint_promotion(
                    scenario.fixture.run_id,
                    result.candidate.candidate_id,
                    state="intent",
                    eligibility=eligibility.payload,
                    expected_old_ref=None,
                    new_ref=(
                        "refs/forksync/fixture-checkpoints/"
                        f"{scenario.fixture.project_id}/intent-only"
                    ),
                    intent={"test": "promotion intent without ref"},
                )
            )
            reconciled = reconcile_promotion(
                scenario.persistence, promotion.promotion_id, context=context
            )
            self.assertEqual(reconciled.status, "retry_ref")
            self.assertIsNone(reconciled.checkpoint)

        with self.subTest("completed rebase before candidate row is reconciled"):
            (
                scenario,
                _,
                initial_promotion,
                _,
                _,
                batch,
                facts,
            ) = prepare_clean_advance(self.root, "rebase-db-gap")
            with mock.patch.object(
                scenario.persistence.repositories,
                "create_candidate",
                side_effect=RuntimeError("simulated crash before candidate row"),
            ):
                with self.assertRaises(RuntimeError):
                    start_rebase(
                        scenario.persistence,
                        run_id=scenario.fixture.run_id,
                        batch_id=batch.batch_id,
                        base_checkpoint=initial_promotion.checkpoint,
                        repository=scenario.repository,
                        branch=scenario.integration_branch,
                        target_commit=facts.target_commit,
                    )
            recovered = recover_run(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                repository=scenario.repository,
                branch=scenario.integration_branch,
            )
            self.assertEqual(recovered.status, "rebased_but_unrecorded")
            candidate = record_completed_rebase(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                batch_id=batch.batch_id,
                base_checkpoint=initial_promotion.checkpoint,
                repository=scenario.repository,
                branch=scenario.integration_branch,
                target_commit=facts.target_commit,
            )
            self.assertEqual(
                candidate.head_sha,
                git(scenario.repository, "rev-parse", "HEAD"),
            )
            self.assertTrue(
                is_ancestor(
                    scenario.repository,
                    scenario.target,
                    candidate.head_sha,
                )
            )

        with self.subTest("unexpected user commit blocks rebase recovery"):
            (
                scenario,
                _,
                initial_promotion,
                _,
                _,
                batch,
                facts,
            ) = prepare_clean_advance(self.root, "unexpected-commit")
            with mock.patch.object(
                scenario.persistence.repositories,
                "create_candidate",
                side_effect=RuntimeError("simulated crash before candidate row"),
            ):
                with self.assertRaises(RuntimeError):
                    start_rebase(
                        scenario.persistence,
                        run_id=scenario.fixture.run_id,
                        batch_id=batch.batch_id,
                        base_checkpoint=initial_promotion.checkpoint,
                        repository=scenario.repository,
                        branch=scenario.integration_branch,
                        target_commit=facts.target_commit,
                    )
            recorded = recover_run(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                repository=scenario.repository,
                branch=scenario.integration_branch,
            )
            self.assertEqual(recorded.status, "rebased_but_unrecorded")
            user_commit = write_commit(
                scenario.repository,
                "user-change.txt",
                "unexpected user work\n",
                "unexpected user commit",
            )
            after_commit = recover_run(
                scenario.persistence,
                run_id=scenario.fixture.run_id,
                repository=scenario.repository,
                branch=scenario.integration_branch,
            )
            self.assertEqual(after_commit.status, "hold_unattributed_head")
            with self.assertRaises(BlockedError) as unattributed_rollback:
                rollback_to_backup(
                    scenario.persistence,
                    run_id=scenario.fixture.run_id,
                    repository=scenario.repository,
                    branch=scenario.integration_branch,
                    backup_ref=recorded.backup_ref,
                    backup_head=recorded.backup_head,
                    reason="unexpected user commit must be preserved",
                )
            self.assertEqual(
                unattributed_rollback.exception.code,
                "HOLD_ROLLBACK_UNATTRIBUTED_HEAD",
            )
            with self.assertRaises(BlockedError) as unrecoverable:
                record_completed_rebase(
                    scenario.persistence,
                    run_id=scenario.fixture.run_id,
                    batch_id=batch.batch_id,
                    base_checkpoint=initial_promotion.checkpoint,
                    repository=scenario.repository,
                    branch=scenario.integration_branch,
                    target_commit=facts.target_commit,
                )
            self.assertEqual(
                unrecoverable.exception.code,
                "HOLD_GIT_REBASE_RECORD_MISSING",
            )
            self.assertEqual(
                git(scenario.repository, "rev-parse", "HEAD"), user_commit
            )
            self.assertEqual(
                (scenario.repository / "user-change.txt").read_text(
                    encoding="utf-8"
                ),
                "unexpected user work\n",
            )

        with self.subTest("ref created before DB checkpoint is recovered"):
            scenario, initial_candidate, initial_promotion, request, selection, result = (
                clear_clean_advance(self.root, "ref-recovery")
            )
            context = promotion_context(
                scenario,
                accepted_base_checkpoint_id=(
                    initial_promotion.checkpoint.checkpoint_id
                ),
            )
            with mock.patch.object(
                scenario.persistence.repositories,
                "commit_promotion_checkpoint",
                side_effect=RuntimeError("simulated crash before DB commit"),
            ):
                with self.assertRaises(RuntimeError):
                    promote_candidate(
                        scenario.persistence,
                        candidate_id=result.candidate.candidate_id,
                        context=context,
                    )
            promotion = (
                scenario.persistence.repositories.find_promotion_for_candidate(
                    result.candidate.candidate_id
                )
            )
            self.assertEqual(promotion.state, "ref_created")
            self.assertIsNone(promotion.checkpoint_id)
            self.assertEqual(
                ref_value(scenario.repository, promotion.new_ref),
                result.candidate.head_sha,
            )
            with scenario.persistence.read_connection() as connection:
                self.assertEqual(
                    connection.execute(
                        "SELECT COUNT(*) FROM checkpoint WHERE run_id = ?",
                        (scenario.fixture.run_id,),
                    ).fetchone()[0],
                    1,
                )
            recovered = reconcile_promotion(
                scenario.persistence, promotion.promotion_id, context=context
            )
            self.assertEqual(recovered.status, "recovered")
            self.assertEqual(
                recovered.checkpoint.fork_sha, result.candidate.head_sha
            )
            self.assertEqual(
                recovered.checkpoint.parent_checkpoint_id,
                initial_promotion.checkpoint.checkpoint_id,
            )
            self.assertEqual(recovered.promotion.state, "accepted")
            self.assertEqual(
                ref_value(scenario.repository, promotion.new_ref),
                result.candidate.head_sha,
            )
            with scenario.persistence.read_connection() as connection:
                self.assertEqual(
                    connection.execute(
                        "SELECT COUNT(*) FROM checkpoint WHERE run_id = ?",
                        (scenario.fixture.run_id,),
                    ).fetchone()[0],
                    2,
                )

            run_git(scenario.repository, ["update-ref", "-d", promotion.new_ref])
            missing = reconcile_promotion(
                scenario.persistence, promotion.promotion_id, context=context
            )
            self.assertEqual(missing.status, "hold_missing_ref")
            self.assertEqual(
                missing.checkpoint.checkpoint_id,
                recovered.checkpoint.checkpoint_id,
            )
            self.assertEqual(missing.promotion.state, "ambiguous")
            with scenario.persistence.read_connection() as connection:
                self.assertEqual(
                    connection.execute(
                        "SELECT COUNT(*) FROM checkpoint WHERE run_id = ?",
                        (scenario.fixture.run_id,),
                    ).fetchone()[0],
                    2,
                )
            self.assertEqual(
                scenario.persistence.repositories.get_run(
                    scenario.fixture.run_id
                ).start_checkpoint_id,
                initial_promotion.checkpoint.checkpoint_id,
            )


if __name__ == "__main__":
    unittest.main()
