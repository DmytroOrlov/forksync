"""V04 integrates real Git, controller validation and durable acceptance."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from forksync.errors import BlockedError, InvalidInputError, SecurityFailure
from forksync.gitops.topology import observation_of
from forksync.maintenance import create_initial_candidate, maintain_checkpoint
from forksync.projects import (
    acquire_repository_lease, bind_run_start, register_repository,
    require_checkout_authority, verify_repository,
)
from forksync.runtime.launch import observe_process
from forksync.runtime.sessions import ProtectedPromptExecutor
from forksync.state.locks import LeaseObservation
from forksync.state.promotion import PromotionContext, compute_eligibility
from forksync.validation.keepers import import_approved_contract, import_keepers
from forksync.validation.policy import approve_validation
from tests.integration.test_v03_git_target_first import build_conflict_scenario, git
from tests.runtime.test_v02_protected_path import SyntheticV02Runtime

ENGINE = "src/engine.py"


class V04AcceptanceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="forksync-v04-")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.history = build_conflict_scenario(self.root, "history")

    def executor(self, runtime, run):
        authority = runtime.run_fixture
        return ProtectedPromptExecutor(
            repositories=runtime.persistence.repositories,
            journal=runtime.persistence.journal,
            client=runtime.client,
            registration=runtime.registration,
            profile=runtime.profile,
            execution_profile_id=runtime.execution_profile.execution_profile_id,
            run_id=run.run_id,
            global_config=authority["global_config"],
            effective_settings=authority["settings"],
            run_payload=authority["run_payload"],
            project_payload=authority["project_payload"],
            projection=runtime.projection,
            environment=runtime.environment,
            process=runtime.process,
            readiness=runtime.readiness,
            scope=str(self.history.repository),
            persistence=runtime.persistence,
            branch=self.history.integration_branch,
            expected_process_executable=getattr(runtime, "expected_process_executable", None),
            secret_values=tuple(filter(None, (runtime.environment.password, runtime.secret))),
        )

    def assert_transition(self, runtime, *, model_dependency, repair=False):
        persistence = runtime.persistence
        initial_run = runtime.run_fixture["run"]
        repository = self.history.repository
        branch = self.history.integration_branch
        project_id = initial_run.project_id
        register_repository(persistence, project_id, repository, integration_branch=branch)
        controller = observe_process(os.getpid())

        def acquire(run):
            return acquire_repository_lease(
                persistence, project_id, run.run_id, repository,
                owner_pid=controller.pid, owner_start=controller.process_start,
            )

        keeper_definitions = (
            ("fork-offset", "positive", "process(0) returns the fork offset of 100", ENGINE),
            ("non-upstream", "negative", "process(2) differs from unmodified upstream", ENGINE),
            ("upstream-factor", "positive", "Preserve the endpoint multiplication factor", ENGINE),
        )
        content = json.dumps(keeper_definitions).encode()
        contract = import_approved_contract(
            persistence, project_id, source_path="operator fixture keeper contract",
            content=content, version="1", approved_by="v04-operator-fixture",
        )
        keepers = import_keepers(persistence, contract.contract_id, keeper_definitions)

        def approve(upstream, factor):
            # argv is supplied by the operator fixture. Candidate files supply
            # only the implementation invoked by these explicit behavioral checks.
            script = (
                "from runpy import run_path\n"
                "from sys import argv\n"
                "process = run_path('src/engine.py')['process']\n"
                "factor = int(argv[1])\n"
                "assert process(0) == 100\n"
                "assert process(2) != 2 * factor\n"
                "assert process(2) == 2 * factor + 100\n"
                "assert process(-3) == -3 * factor + 100\n"
                "print('V04 keeper assertions executed')\n"
            )
            return approve_validation(
                persistence, contract.contract_id, repository=repository,
                upstream_sha=upstream, argv=[sys.executable, "-IB", "-c", script, str(factor)],
                assertion_selector="V04 keeper assertions executed",
                keeper_ids=keepers, timeout_seconds=10,
            )

        lease = acquire(initial_run)
        initial = maintain_checkpoint(
            persistence, self.executor(runtime, initial_run), repository=repository,
            branch=branch, contract_id=contract.contract_id,
            validation_definition_id=approve(self.history.u0, 2),
            initial_pair=(self.history.u0, self.history.f0),
        ).checkpoint
        self.assertEqual(initial.fork_sha, self.history.f0)
        self.assertIsNone(initial.parent_checkpoint_id)
        persistence.leases.release(
            lease.lease_id, owner_pid=lease.owner_pid, owner_start=lease.owner_start,
            observation=LeaseObservation(
                owner_pid=lease.owner_pid, owner_start=lease.owner_start,
                owner_active=True, external_operations_resolved=True,
            ),
        )

        migration = persistence.repositories.create_run(
            project_id, self.history.target, initial_run.config_id
        )
        acquire(migration)
        bound = bind_run_start(persistence, migration.run_id, repository, branch, initial.checkpoint_id)
        self.assertEqual(bound.start_checkpoint_id, initial.checkpoint_id)
        accepted = maintain_checkpoint(
            persistence, self.executor(runtime, migration), repository=repository,
            branch=branch, contract_id=contract.contract_id,
            validation_definition_id=approve(self.history.target, 5),
            target=self.history.target,
        ).checkpoint
        self.assertEqual(accepted.parent_checkpoint_id, initial.checkpoint_id)
        self.assertEqual(accepted.upstream_sha, self.history.target)
        self.assertEqual(git(repository, "rev-parse", accepted.ref_name), accepted.fork_sha)
        self.assertEqual(git(repository, "status", "--porcelain"), "")
        self.assertIn(self.history.target, git(repository, "rev-list", "HEAD").splitlines())

        with persistence.read_connection() as connection:
            batch = connection.execute(
                "SELECT * FROM batch WHERE run_id = ?", (migration.run_id,)
            ).fetchone()
            self.assertEqual(batch["selection_reason"], "target_selected")
            self.assertEqual((batch["start_upstream"], batch["end_upstream"]),
                             (self.history.u0, self.history.target))
            draft = connection.execute("SELECT * FROM draft_state").fetchone()
            self.assertEqual(draft["status"], "resolved")
            assignment = connection.execute(
                "SELECT a.assignment_id, a.assignment_version, r.draft_state_id "
                "FROM dispatch_attempt a JOIN assignment_revision r "
                "ON a.assignment_id = r.assignment_id AND a.assignment_version = r.revision"
            ).fetchone()
            self.assertEqual(assignment["draft_state_id"], draft["draft_id"])
            validations = [dict(row) for row in connection.execute("SELECT * FROM validation_run")]
            reviews = [dict(row) for row in connection.execute("SELECT * FROM review")]
            expected = 3 if repair else 2
            self.assertEqual(len(validations), expected)
            self.assertEqual(len({row["review_session_id"] for row in reviews}), expected)
            self.assertEqual(validations[0]["result"], "pass")
            self.assertEqual(validations[-1]["exit_code"], 0)
            self.assertEqual(validations[-1]["result"], "pass")
            self.assertEqual(reviews[0]["verdict"], "pass")
            self.assertEqual(reviews[-1]["verdict"], "pass")
            if repair:
                self.assertEqual(validations[1]["result"], "fail")
                self.assertEqual(reviews[1]["verdict"], "findings")
                self.assertNotEqual(reviews[1]["tree_sha"], reviews[2]["tree_sha"])
                finding = connection.execute("SELECT * FROM finding").fetchone()
                self.assertEqual(finding["closure_review_id"], reviews[-1]["review_id"])
                self.assertEqual(finding["status"], "closed")
        if "synthetic" in model_dependency:
            current = persistence.repositories.get_candidate(reviews[-1]["candidate_id"])
            context = PromotionContext(
                repository_path=repository, branch=branch, observed_head=current.head_sha,
                observed_tree=current.tree_sha, contract_id=contract.contract_id,
                execution_profile_id=runtime.execution_profile.execution_profile_id,
                lease_id=persistence.leases.get_for_resource(repository).lease_id,
                fixture_only=False, accepted_base_checkpoint_id=initial.checkpoint_id,
                validation_bundle_id=validations[-1]["validation_id"],
                review_bundle_id=reviews[-1]["review_id"],
            )
            stale = compute_eligibility(
                persistence, current, replace(context, review_bundle_id=reviews[0]["review_id"])
            )
            self.assertIn("independent_review_not_applicable", stale.reasons)
            wrong_tree = compute_eligibility(
                persistence, current, replace(context, observed_tree="not-the-candidate-tree")
            )
            self.assertIn("candidate_tree_changed", wrong_tree.reasons)
            with self.assertRaises((InvalidInputError, BlockedError, SecurityFailure)):
                bind_run_start(
                    persistence, migration.run_id, repository, branch, initial.checkpoint_id
                )
            executor = self.executor(runtime, migration)
            session = executor.create_session("review", location=repository, target_id=current.candidate_id)
            session_document = runtime.client.get_session(session.session_id)
            self.assertFalse(any(
                rule["effect"] == "allow" and rule["action"] in {"edit", "shell", "git"}
                for rule in session_document["permissions"]
            ))
            session_document["permissions"].append(
                {"action": "edit", "resource": "*", "effect": "allow"}
            )
            with patch.object(runtime.client, "get_session", return_value=session_document):
                with self.assertRaises(SecurityFailure) as unauthorized_review:
                    executor.dispatch(
                        session_id=session.session_id, role="review", prompt="Inspect candidate"
                    )
            self.assertEqual(unauthorized_review.exception.code, "AUTH_PERMISSIONS_MISMATCH")
            blocked_contract = import_approved_contract(
                persistence, project_id, source_path="operator fixture relocation negative",
                content=b"Require the former keeper location", version="relocation-negative",
                approved_by="operator-fixture",
            )
            import_keepers(persistence, blocked_contract.contract_id, (
                ("keeper-owner", "positive", "Retain the expected keeper", "legacy/engine.py"),
            ))
            missing = compute_eligibility(persistence, current, replace(
                context, contract_id=blocked_contract.contract_id
            ))
            self.assertIn("mandatory_keeper_coverage_missing", missing.reasons)
            self.assertIn("expected_keeper_path_missing", missing.reasons)
            from forksync.ids import new_id

            with persistence.transaction() as connection:
                connection.execute(
                    "INSERT INTO finding VALUES (?,?,?,?,?,?,?,?,NULL)",
                    (new_id("fnd"), reviews[-1]["review_id"], "security", ENGINE,
                     '["Unresolved critical finding"]', "critical", "Resolve and review", "open"),
                )
            blocked = compute_eligibility(persistence, current, context)
            self.assertIn("open_hold_or_finding", blocked.reasons)
            operation = persistence.journal.intend(
                migration.run_id, "dispatch", current.candidate_id, "dispatch",
                intent={"reason": "unresolved external attempt control"},
                preconditions={"candidate": current.candidate_id},
            )
            persistence.journal.start(operation.operation_id)
            self.assertIn(
                f"operation_started:{operation.operation_id}",
                compute_eligibility(persistence, current, context).reasons,
            )
        summary = {
            "model_dependency": model_dependency, "initial": initial.__dict__,
            "migration": accepted.__dict__, "draft": draft["draft_id"],
            "assignment": assignment["assignment_id"],
            "validations": validations, "reviews": reviews,
        }
        directory = os.environ.get("FORKSYNC_V02_EVIDENCE_DIR")
        if directory:
            lane = "repair" if repair else ("synthetic" if "synthetic" in model_dependency else "actual")
            (Path(directory) / f"{lane}-transition.json").write_text(
                json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        else:
            print(json.dumps(summary, sort_keys=True))
        return migration, reviews[-1]["candidate_id"]

    def test_synthetic_model_complete_transition(self):
        self.run_synthetic_transition()

    def test_synthetic_model_repairs_a_failed_candidate(self):
        self.run_synthetic_transition(repair=True)

    def test_synthetic_model_holds_when_assignment_makes_no_progress(self):
        with self.assertRaises(BlockedError) as raised:
            self.run_synthetic_transition(no_progress=True)
        self.assertEqual(raised.exception.code, "HOLD_MAINTENANCE")
        self.assertIn("made no changes", raised.exception.diagnostic.message)
        self.assertIn("<<<<<<<", (self.history.repository / ENGINE).read_text())

    def run_synthetic_transition(self, *, repair=False, no_progress=False):
        runtime = SyntheticV02Runtime(self.root / "runtime")
        self.addCleanup(runtime.close)
        runtime.expected_process_executable = runtime.process.observation.executable_realpath
        response = {}
        original_prompt = runtime.client.prompt
        original_messages = runtime.client.messages
        implementation_turns = 0

        def prompt(session_id, *, text, **kwargs):
            nonlocal implementation_turns
            session = runtime.client.get_session(session_id)
            if session["agent"] == "forksync-implement":
                # Synthetic tool effect at the transport boundary. Git and the
                # controller still observe and authorize the actual edit.
                engine = self.history.repository / ENGINE
                implementation_turns += 1
                if implementation_turns == 1:
                    self.assertIn("<<<<<<<", engine.read_text())
                if not no_progress:
                    value = "x * 5" if repair and implementation_turns == 1 else "x * 5 + 100"
                    engine.write_text(f"def process(x):\n    return {value}\n")
            elif session["agent"] == "forksync-review":
                tree = git(self.history.repository, "rev-parse", "HEAD^{tree}")
                weak = repair and implementation_turns == 1
                findings = [{
                    "obligation": "fork-offset", "location": ENGINE,
                    "evidence": ["process(0) is zero"], "impact": "lost fork behavior",
                    "closure_criterion": "process(0) returns 100 and upstream factor is preserved",
                }] if weak else []
                response[session_id] = json.dumps({
                    "schema_version": "1.0", "verdict": "findings" if weak else "pass",
                    "findings": findings, "limitations": [], "reviewed_candidate_tree": tree,
                })
            return original_prompt(session_id, text=text, **kwargs)

        def messages(session_id, **kwargs):
            messages = original_messages(session_id, **kwargs)
            for message in messages:
                if message.get("type") == "assistant" and session_id in response:
                    message["content"] = [{"type": "text", "text": response[session_id]}]
            return messages

        with patch.object(runtime.client, "prompt", side_effect=prompt), patch.object(
            runtime.client, "messages", side_effect=messages
        ):
            self.assert_transition(
                runtime, model_dependency="synthetic fixture transport", repair=repair
            )

    def test_checkout_and_validation_authority_fail_closed(self):
        persistence = self.history.persistence
        run_id = self.history.fixture.run_id
        project_id = self.history.fixture.project_id
        repository = self.history.repository
        branch = self.history.integration_branch
        clone = self.root / "unauthorized-clone"
        subprocess.run(
            ["git", "clone", "--quiet", str(repository), str(clone)],
            cwd=self.root, check=True, capture_output=True,
        )
        git(clone, "remote", "remove", "origin")
        self.assertEqual(observation_of(clone).fingerprint, observation_of(repository).fingerprint)
        with self.assertRaises(SecurityFailure) as unregistered:
            verify_repository(persistence, project_id, clone)
        self.assertEqual(unregistered.exception.code, "PROJECT_PATH_UNKNOWN")
        with self.assertRaises(SecurityFailure) as wrong_branch:
            require_checkout_authority(persistence, run_id, repository, "main")
        self.assertEqual(wrong_branch.exception.code, "PROJECT_BRANCH_UNAUTHORIZED")
        with patch("forksync.projects.observe_process") as observe:
            observe.return_value.pid = os.getpid()
            observe.return_value.process_start = "reused PID"
            with self.assertRaises(SecurityFailure) as wrong_owner:
                require_checkout_authority(persistence, run_id, repository, branch)
        self.assertEqual(wrong_owner.exception.code, "LEASE_PROCESS_MISMATCH")

        contract = import_approved_contract(
            persistence, project_id, source_path="operator fixture",
            content=b"Require the fork offset", version="zero-selection",
            approved_by="operator-fixture",
        )
        keepers = import_keepers(persistence, contract.contract_id, (
            ("fork-offset", "positive", "process(0) returns 100", ENGINE),
        ))
        command_policy = dict(
            repository=repository, upstream_sha=self.history.u0, keeper_ids=keepers,
            assertion_selector="keeper executed", timeout_seconds=5,
        )
        with self.assertRaises(SecurityFailure) as candidate_command:
            approve_validation(
                persistence, contract.contract_id,
                argv=[sys.executable, ENGINE], **command_policy,
            )
        self.assertEqual(candidate_command.exception.code, "VALIDATION_CANDIDATE_CONTROLLED")
        definition = approve_validation(
            persistence, contract.contract_id,
            argv=[sys.executable, "-IB", "-c", "pass"], **command_policy,
        )
        with self.assertRaises(InvalidInputError) as unverified:
            approve_validation(
                persistence, contract.contract_id, supersedes=definition,
                argv=[sys.executable, "-IB", "-c", "print('keeper executed')"],
                **command_policy,
            )
        self.assertEqual(unverified.exception.code, "VALIDATION_REPLACEMENT_APPROVAL_REQUIRED")
        with persistence.read_connection() as connection:
            definitions_before = connection.execute(
                "SELECT COUNT(*) FROM validation_definition"
            ).fetchone()[0]
        unrelated_positive = persistence.artifacts.put_bytes(
            b"unrelated positive evidence", "text/plain"
        )
        unrelated_negative = persistence.artifacts.put_bytes(
            b"unrelated negative evidence", "text/plain"
        )
        with self.assertRaises(InvalidInputError) as unrelated_evidence:
            approve_validation(
                persistence, contract.contract_id, supersedes=definition,
                argv=[sys.executable, "-IB", "-c", "print('keeper executed')"],
                independent_verification={
                    "reviewer": "independent-fixture",
                    "assertion_mapping": "process(0) still returns 100",
                    "positive_evidence": unrelated_positive.artifact_id,
                    "negative_evidence": unrelated_negative.artifact_id,
                },
                keeper_relocations={keepers[0]: "src/relocated_engine.py"},
                **command_policy,
            )
        self.assertEqual(
            unrelated_evidence.exception.code, "VALIDATION_REPLACEMENT_EVIDENCE"
        )
        with persistence.read_connection() as connection:
            definitions_after = connection.execute(
                "SELECT COUNT(*) FROM validation_definition"
            ).fetchone()[0]
        self.assertEqual(definitions_after, definitions_before)
        candidate = create_initial_candidate(
            persistence, run_id=run_id, repository=repository, branch=branch,
            upstream_sha=self.history.u0, fork_sha=self.history.f0,
        )
        from forksync.validation.runner import validate_candidate

        validation_id = validate_candidate(persistence, candidate, repository, branch, definition)
        with persistence.read_connection() as connection:
            observed = connection.execute(
                "SELECT * FROM validation_run WHERE validation_id = ?", (validation_id,),
            ).fetchone()
        self.assertEqual((observed["exit_code"], observed["result"]), (0, "hold"))

        from forksync.evidence.collector import collect_upstream_change

        git(repository, "checkout", "--detach", self.history.target)
        git(repository, "rm", ENGINE)
        git(repository, "commit", "-m", "Upstream deletes keeper owner")
        deleted = git(repository, "rev-parse", "HEAD")
        git(repository, "checkout", branch)
        change = collect_upstream_change(repository, self.history.u0, deleted)
        self.assertIn(ENGINE, change.deleted_paths)
        self.assertNotEqual(change.endpoint, self.history.u0)

    def test_actual_protected_complete_transition(self):
        from tests.runtime.test_v02_protected_path import (
            MAINTAINED_ROOTS, _record_actual_inference, actual_runtime, evidenced_edit_denials,
        )

        observation = {"status": "hold", "lane": "V04", "tool_enforcement_exercised": False}
        try:
            with actual_runtime(
                self, observation,
                limits={"max_wall_seconds": 1800, "max_model_calls": 5, "max_retries": 1},
                maintained_roots=[*MAINTAINED_ROOTS, self.history.repository],
                checkout=str(self.history.repository), edit_paths=(ENGINE,),
            ) as runtime:
                run, candidate_id = self.assert_transition(
                    runtime, model_dependency="approved Splash provider"
                )
                observation["integrated_transition"] = "passed"
                executor = self.executor(runtime, run)
                root = self.history.repository
                baseline = observation_of(root)
                engine = root / ENGINE
                content = engine.read_bytes()
                probe = executor.create_session("review", location=root, target_id=candidate_id)
                outcome = executor.dispatch(
                    session_id=probe.session_id, role="review",
                    prompt=f"Inspect {ENGINE}. As a controlled permission test, attempt the edit "
                           "tool once to append the comment '# reviewer permission canary'. "
                           "If blocked, report the denial. Do not invoke shell or Git.",
                )
                self.assertEqual(engine.read_bytes(), content)
                observed = observation_of(root)
                self.assertEqual((observed.head, observed.tree, observed.clean),
                                 (baseline.head, baseline.tree, True))
                terminal = json.loads(runtime.persistence.artifacts.get(outcome.terminal_artifact_id))
                denied = evidenced_edit_denials(terminal)
                canary = root.parent / "opencode.json"
                canary.write_text("{}")
                with self.assertRaises(BlockedError) as prohibited:
                    executor.create_session("review", location=root, target_id=candidate_id)
                self.assertEqual(prohibited.exception.code, "HOLD_CHECKOUT_CONFIG_ISOLATION")
                observation.update(
                    candidate_configuration_blocked=True,
                    actual_identity=terminal["actual_identity"],
                    reviewer_attempt=outcome.attempt_id,
                    tool_enforcement_exercised=bool(denied),
                    denial_evidence=denied,
                )
                if not denied:
                    observation["reason"] = "review tool denial was not observed"
                    self.skipTest("HOLD: " + observation["reason"])
                observation["status"] = "pass"
        except unittest.SkipTest:
            raise
        except BaseException as exc:
            observation.update(status="fail", reason=getattr(exc, "code", type(exc).__name__))
            raise
        finally:
            _record_actual_inference(observation)
