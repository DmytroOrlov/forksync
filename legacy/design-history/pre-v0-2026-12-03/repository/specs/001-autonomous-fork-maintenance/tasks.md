# Tasks: ForkSync Autonomous Fork Maintenance

**Feature directory**: `specs/001-autonomous-fork-maintenance`
**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)
**Governing Constitution**: `.specify/memory/constitution.md` v1.0.0
**Status**: Tasks stage only. No implementation, runtime probe, inference, historical replay, acceptance, Analyze, Implement, or Convergence is authorized or claimed here.

## Prerequisites, Inputs, and Authorized Normalizations

### Verified planning inputs

| Input | Identity |
| --- | --- |
| Specification | `spec.md` SHA-256 `0c9dbd8ec3f9ade7b2179c86a8718da4abaa2cea088fba4f85d9afeec33912c1` |
| Constitution | `.specify/memory/constitution.md` v1.0.0 SHA-256 `fd1bbb41628e304359661102e4b041708480ece5341941ef4fa8a19591777028` |
| Accepted corrected Plan before independent Analyze | `plan.md` SHA-256 `13bc83ea37b4e1f4c16043ee0079434f4630aed7c346fa949d86a20fe741a950` (pre-remediation baseline) |
| Working Plan after targeted Analyze remediation and R01 | `plan.md` SHA-256 `536c40d488228eb765940a3387bd9ecb2cf4e781ac3c58f68e6cfd1ffac0f020`; only the targeted A01–A10/R01 corrections changed |
| Observed repository | Branch `main`; read-only observations only. The operator-supplied planning identity remains the reference; the working checkout is not reset or restored. |

The current working architecture files are the accepted planning input. The P01–P08 corrections are present. Staged Plan artifacts are not substituted for the working files. No index or Git state is modified by this task list.

**Read-only repository observation**: `git rev-parse HEAD` returned `04ff215bc9c56c6c5456fad3da3da43bad53917d` on `main` during Tasks generation. The operator-supplied reference remains `d5b808c7ad712796c6a76b597e231a2b19ee5756`; the observed commit is one commit ahead. The older Plan metadata reference `df542824fd23ce9e4d3fe076a0c7fa8948e653d9` was not restored. No branch, index, commit, reset, checkout, worktree, or feature-pointer mutation was performed.

### Authorized N01–N05 consistency normalizations (not implementation tasks)

These five corrections were applied to the planning documents before task generation. They do not mark any production behavior as implemented or accepted.

- **N01 — One shell policy.** `contracts/runtime-adapter.md` section 5 now requires a shell-free authorized template and an argument transport that cannot introduce shell interpolation. Section 6 distinguishes arbitrary inline evidence through the ordinary prompt endpoint from registered-command arguments, defines a conservative initial argument character allowlist that excludes backticks and shell-substitution behavior, rejects evidence stripping/corruption, and requires incompatibility/HOLD when registered-command execution is mandatory without verified safe transport. `research.md` D6 no longer permits a shell-bearing exception; the v1 protected policy is shell-free authorized registered commands only.
- **N02 — Dispatch attempts, session continuity, and terminal attribution.** `research.md` D7 now specifies a fresh session per independent role assignment with bounded continuation in the same implementation session, a durable attempt identity per request, pre-dispatch session state/admission identity, reconciled session creation, durable `potentially_sent` before the external boundary, safe dispatch only for a verified uncrossed `prepared` attempt, and ambiguity when the boundary cannot be established. `contracts/state-git-checkpoint.md` and `data-model.md` were synchronized without adding a new state engine.
- **N03 — Validation-definition adaptation without routine operator involvement.** `contracts/validation-acceptance.md` section 3 and the corresponding `data-model.md`/`plan.md` descriptions now separate stable operator-owned keeper semantics and policy from mutable revision-specific executable definitions. Controller activation of a revised definition requires scope/argv authorization, evidence of preserved keeper semantics, and applicable independent verification. Candidate output never authorizes a command. No validation DSL or policy framework is introduced.
- **N04 — Measurement identity.** `contracts/calibration.md` section 1 and `data-model.md` now admit a direct capability measurement only for the actual verified execution identity, not merely the requested model/profile. A mismatched or unknown actual identity is not a valid direct measurement.
- **N05 — Non-circular foundation and integration gates.** The Plan grouping and `contracts/runtime-adapter.md` now distinguish FS1 adapter-level acceptance from the complete FS3 validation-feedback-to-slice-acceptance scenario and the complete FS4 SC-017 workflow. FS1 acceptance does not depend on the FS3 acceptance engine or FS4 orchestration. No final obligation is weakened or removed.

### Operator-directed R01 refinement (not a finding, not implementation)

R01 distinguishes mandatory engineering/operational guarantees from capability-dependent cognitive assistance. Preparation may be minimal-sufficient for an established low-risk change with adequate evidence or expanded for an architecture-affecting change with missing material evidence; both paths preserve the same product guarantees and independent acceptance. Existing execution-profile, workflow, diagnostics, and calibration records carry the preparation-policy identity and coordination-cost measurements. R01 adds no workflow optimizer, policy-learning engine, agent role, adaptive budget, or implementation slice.

### Task-generation rules preserved by this inventory

- Tasks are organized by the eight specification user stories for traceability, but the **implementation-slice execution index** defines actual dependency order. Story heading order is not a mandate to implement in that order.
- A task is not an agent launch. A slice is the coherent implementation assignment; several checklist tasks are normally implemented, tested, and reviewed together.
- Every implementation and acceptance task is unchecked. No task result is final acceptance.
- Tests are mandatory under the specification and Constitution. The template's optional-tests language is not used as a waiver.
- Tests use the Python standard library and `unittest`. Commands are run from the repository root with `PYTHONPATH=src`.
- The approximate intelligence benchmark value 29 for GPT-6.1 Terra Low is contextual guidance only, not a measured ForkSync capability limit. No slice size, budget, model-call count, prompt length, or acceptance claim is derived from it. R01 makes preparation/planning/checking proportionate to evidence, task, demonstrated capability, and risk.
- Git mutations remain controller-owned. A coding agent or reviewer must not perform operational Git actions. Synthetic fixtures may be mutated only inside disposable test repositories.
- Schema is owned incrementally. A later slice that introduces a cited table/field/constraint adds its owning forward-only migration in `src/forksync/state/db.py`; the field-coverage table identifies the owner. No slice creates every future table upfront, disables foreign-key enforcement, or silently drops a canonical constraint.
- No task authorizes editing OpenCode, modifying the installed Spec Kit command set, or inventing `speckit.slice-review` or `speckit.slice-close-hold`.

## Format

`- [ ] Tnnn [P?] [USn?] Action and outcome with exact path; FRs; data-model citations; dependencies and acceptance obligations.`

- `[P]` marks a task that can proceed independently once its stated prerequisites are complete.
- `[USn]` is required only for user-story phase tasks.
- Setup, Foundational, and Polish tasks have no story label.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the installable Python package, test layout, and typed primitives used by every slice.

- [x] T001 Create the installable package skeleton and console entry point in `pyproject.toml`, `src/forksync/__init__.py`, `src/forksync/__main__.py`, and `src/forksync/cli.py`; implement `forksync --help` and a JSON-capable `doctor` placeholder with stable exit codes and no runtime or Git mutation. Add `tests/unit/test_cli.py`. FR-212, FR-220, FR-240; slice S00; no external prerequisites.
- [x] T002 Create the mandatory test layout and disposable Git fixture helper in `tests/__init__.py`, `tests/unit/__init__.py`, `tests/contract/__init__.py`, `tests/integration/__init__.py`, `tests/runtime/__init__.py`, `tests/historical/__init__.py`, `tests/fixtures/__init__.py`, and `tests/fixtures/git_repo.py`; the helper creates temporary repositories only under the test temporary directory and records the exact fixture path, branch, HEAD, and object format. FR-214, FR-227; slice S00; depends T001.
- [x] T003 Implement typed identifiers, content identities, and fail-closed error outcomes in `src/forksync/ids.py` and `src/forksync/errors.py`; use the stable prefixes and SHA-256 content identities defined in `data-model.md` and map the operator-interface error categories to exit codes. Add `tests/unit/test_ids.py` and `tests/unit/test_errors.py`. FR-217, FR-221; slice S00; depends T001.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Implement the FS2-foundation slice: the single durable persistence owner, artifact store, journal, dispatch-attempt records, leases, and minimal project/run identity required by every later slice.

**Checkpoint**: The foundation gate must pass before any user-story slice is accepted. Do not create a competing production database.

- [x] T004 Implement strict configuration loading and authority boundaries in `src/forksync/config.py`; global configuration may hold runtime profiles, limits, security policy, and calibration defaults but must not declare projects; project configuration is controller-owned and versioned; unknown keys, duplicate declarations, unredacted secrets, and unsupported trust overrides fail closed. Add `tests/unit/test_config.py`. FR-206, FR-213, FR-215; data-model.md `config_snapshot.scope`, `config_snapshot.project_id`, `config_snapshot.version`, `config_snapshot.content_hash`, `config_snapshot.redacted_json`, `project.active_config_id`; slice S00; depends T003.
- [x] T005 Implement the SQLite schema version, WAL connection, transaction context, forward-only migration infrastructure, and minimal foundation schema in `src/forksync/state/db.py` and `src/forksync/state/repositories.py`; refuse a newer schema, leave the prior file intact on migration failure, and cover durable write/restart read and rollback. S00 creates only `schema_meta`, `artifact`, `project` (including `created_at`/`updated_at`), `config_snapshot`, `run` (without the later checkpoint FK), `operation`, `dispatch_attempt`, `lock_lease`, and the minimum `runtime_installation`/`execution_profile`/`agent_session` identity records required by foundation foreign keys. Implement the necessary foreign-key dependency closure; SQLite must not contain active foreign keys referring to absent parent tables when foundation records are inserted or updated. Introduce genuinely required referenced identity tables or add the corresponding field/constraint through the later owning migration; never disable foreign-key enforcement or silently drop a canonical constraint. Do not create every future domain table upfront. Add `tests/unit/test_state_db.py`. FR-202, FR-215; data-model.md `schema_meta.version`, `schema_meta.applied_at`, `project.project_id`, `project.created_at`, `project.updated_at`, `run.run_id`, `run.status`, `run.phase`, `execution_profile.execution_profile_id`, `agent_session.session_id`; slice S00; depends T003, T004.
- [x] T006 Implement the content-addressed artifact store in `src/forksync/state/artifacts.py`; write by temp file, fsync, rename, then insert the metadata row; verify SHA-256 and size on read; treat missing/corrupt content as invalidating dependents; prune orphans only after a reference scan. Add `tests/unit/test_state_artifacts.py`. FR-121, FR-192; data-model.md `artifact.sha256`, `artifact.size`, `artifact.media_type`, `artifact.relative_path`, `evidence.artifact_id`, `assignment_version.prompt_artifact_id`; slice S00; depends T005.
- [x] T007 Implement the shared persistence interface in `src/forksync/state/persistence.py`; expose transactions, repositories, artifact references, and journal access without creating a second state owner; document that runtime, Git, evidence, and workflow consume this interface. Add `tests/contract/test_foundation_gate.py`. FR-146–FR-150; data-model.md `dispatch_attempt.attempt_id`, `operation.operation_id`; slice S00; depends T005, T006.
- [x] T008 Implement the external-operation journal in `src/forksync/state/journal.py`; record intent, preconditions, expected old/new identities, observed state, and result before and after external boundary operations; support intended/started/completed/failed/ambiguous classification, including a distinct `session_create` operation subject. Add `tests/unit/test_state_journal.py`. FR-150, FR-170, FR-171; data-model.md `operation.subject_type`, `operation.subject_id`, `operation.kind`, `operation.state`, `operation.intent_json`, `operation.preconditions_json`, `operation.expected_old_json`, `operation.expected_new_json`, `operation.observed_json`, `operation.result_json`; slice S00; depends T007.
- [x] T009 Implement durable dispatch-attempt records and session-creation-operation identity in `src/forksync/state/repositories.py`; record session creation as a distinct external operation before its boundary, reconcile it, persist the actual session identity and pre-dispatch session state, then persist the prompt/command attempt `prepared` and commit `potentially_sent` before the external boundary. S00 stores `assignment_id`/`assignment_version` as nullable correlation columns; the assignment FK is added by the S06 assignment migration so no active FK references an absent parent table. Record the controller phase separately from the external `execution_outcome`; a definite pre-boundary failure is `failed`, while an ambiguous/`potentially_sent` attempt remains recoverable through later observation and never becomes failed merely because evidence is pending. Preserve admission identity and prior-session state so a prior assistant turn cannot satisfy a later request, including same-session validation-feedback continuations. Add `tests/unit/test_state_dispatch_attempts.py`. FR-146–FR-155; N02; data-model.md `dispatch_attempt.attempt_id`, `dispatch_attempt.run_id`, `dispatch_attempt.assignment_id`, `dispatch_attempt.assignment_version`, `dispatch_attempt.session_id`, `dispatch_attempt.session_creation_operation_id`, `dispatch_attempt.role`, `dispatch_attempt.execution_profile_id`, `dispatch_attempt.kind`, `dispatch_attempt.request_hash`, `dispatch_attempt.requested_identity_json`, `dispatch_attempt.prior_session_state_json`, `dispatch_attempt.admission_identity_json`, `dispatch_attempt.phase`, `dispatch_attempt.execution_outcome`, `dispatch_attempt.prepared_at`, `dispatch_attempt.boundary_crossed_at`, `dispatch_attempt.observed_at`, `dispatch_attempt.http_status`, `dispatch_attempt.result_json`, `operation.subject_type`, `agent_session.session_id`, `agent_session.role`, `agent_session.status`; slice S00; depends T007, T008.
- [x] T010 Implement repository lease foundation and recovery primitives in `src/forksync/state/locks.py`; one active lease per resource key, alias-safe resolution, owner PID/start and child observations, and no takeover on expiry or dead PID alone. Add `tests/unit/test_state_locks.py`. FR-160, FR-174, FR-203; data-model.md `lock_lease.resource_key`, `lock_lease.project_id`, `lock_lease.run_id`, `lock_lease.owner_pid`, `lock_lease.owner_start`, `lock_lease.child_observations_json`, `lock_lease.acquired_at`, `lock_lease.expires_at`, `lock_lease.reconciled_at`, `lock_lease.status`; slice S00; depends T005.
- [x] T011 Implement minimal project/run repositories and the read-only `doctor` JSON envelope in `src/forksync/state/repositories.py` and `src/forksync/cli.py`; create stable project identity and a run record sufficient for real adapter tests, without claiming full project registration, target pinning, or checkpoint ownership. `project.created_at`/`project.updated_at` are persisted and covered. The later `run.start_checkpoint_id` FK is added by the S04 checkpoint-identity migration, not fabricated in S00. Add `tests/unit/test_state_repositories.py` and extend `tests/unit/test_cli.py`. FR-195–FR-199, FR-202, FR-206; data-model.md `project.project_id`, `project.human_id`, `project.active_config_id`, `project.status`, `project.created_at`, `project.updated_at`, `run.target_requested`, `run.target_pin`, `run.budget_snapshot_json`, `run.config_id`; slice S00; depends T005, T009.
- [x] T012 Implement the foundation acceptance gate in `tests/contract/test_foundation_gate.py` and `tests/integration/test_foundation_restart.py`; use actual temporary SQLite files to prove durable writes, restart reads, artifact integrity, transaction rollback, incompatible newer schema refusal, foreign-key closure with no active reference to an absent parent table, dispatch-phase durability including session-creation-operation identity, and exclusive-ownership primitives. The gate executes every S00 mandatory module listed in the test-module manifest; no aggregate wrapper may hide a missing or zero-selected module. FR-214, FR-215; slice S00; depends T005–T011.
- [x] T013 Document the foundation module boundaries, configuration authority, incremental schema/migration ownership, foreign-key closure policy, and no-second-state-owner rule in `docs/architecture.md` and `docs/configuration.md`; include the exact foundation test command, the complete S00 test-module manifest, and the evidence the gate must retain. FR-213, FR-220, FR-240; slice S00; depends T012.

**Checkpoint**: FS2-foundation is independently acceptable only when T012 passes against real files and T013 records the evidence contract.

---

## Phase 3: User Story 1 — Autonomous Upstream Integration (Priority: P1) 🎯

**Goal**: Run one controller-owned maintenance loop that selects coherent upstream intervals, integrates them, validates behavior, obtains independent review, repairs failures, and advances accepted checkpoints without routine human confirmation.

**Independent Test**: Use the synthetic fixture from `tests/integration/test_sc001_end_to_end.py`: an accepted fork, one conflict-free interval, one conflicting interval, and a declared product contract. Run to a pinned target and verify accepted checkpoint advancement, keeper preservation, exact source/evidence identity, zero routine human confirmations, and no unaccepted publication. The protected SC-017 workflow is a separate mandatory test; the synthetic fixture cannot substitute for it.

**Execution note**: This phase is presented first for story traceability. Its workflow tasks depend on slices S06/S07/S08 and must not be executed before those slices are independently accepted. See the slice index.

- [ ] T014 [US1] Implement coherent consecutive upstream candidate selection, target pinning, and bounded target-aware impact analysis in `src/forksync/maintenance.py`; consume the calibration lookahead (T079–T086) and select reachable coherent endpoints, never arbitrary cherry-picks, and never follow a moving target after pinning. A working but superseded intermediate architecture may be skipped as a fork-adaptation checkpoint when direct adaptation to a later coherent endpoint is more economical, while all upstream history through the selected endpoint is integrated by genuine rebase. Add `tests/unit/test_maintenance_selection.py`. FR-001, FR-002, FR-015, FR-024, FR-025, FR-028, FR-029; data-model.md `batch.start_upstream`, `batch.end_upstream`, `batch.status`, `batch.features_json`, `batch.budget_snapshot_json`, `run.target_pin`; slice S09; depends S06/S07/S08.
- [ ] T015 [US1] Implement the single controller-owned workflow state machine, typed outcomes, and high-level maintenance loop in `src/forksync/workflow/machine.py`, `src/forksync/workflow/outcomes.py`, and `src/forksync/maintenance.py`; unknown transitions fail closed; model output cannot cause a transition. Include bounded evidence acquisition and attempted engineering resolution before escalating unresolved uncertainty: a positive case where additional evidence resolves without operator intervention and a negative case where genuine product ambiguity remains HOLD; do not acquire more evidence when the existing evidence already establishes the resolution. Add `tests/unit/test_workflow_machine.py` and `tests/unit/test_workflow_outcomes.py`. FR-001, FR-011, FR-012, FR-013, FR-017, FR-153, FR-217; data-model.md `run.phase`, `run.status`, `run.escalation_reason`, `workflow_event.entity_type`, `workflow_event.entity_id`, `workflow_event.from_state`, `workflow_event.to_state`, `workflow_event.reason_code`, `workflow_event.evidence_id`; slice S09; depends T014.
- [ ] T016 [US1] Implement bounded repair/replanning/progress guards and termination conditions in `src/forksync/workflow/repair.py`; reject an identical failed assignment without new evidence or a changed strategy; distinguish preparation, implementation, overload, inefficiency, review, and infrastructure outcomes. Implement FR-013's bounded resolution path and genuine-product-ambiguity HOLD control. Add `tests/unit/test_workflow_guards.py`. FR-013, FR-016, FR-028, FR-052, FR-057, FR-190; data-model.md `finding.status`, `finding.closure_criterion`, `hold.status`, `hold.closure_evidence_id`; slice S09; depends T015.
- [ ] T017 [US1] Implement decomposition of an indivisible upstream transition into coherent internal slices, with separate batch and slice budgets and no automatic reduction of both after one failed implementation. Use target-aware route evidence: if a large interval contains manageable internal slices, an oversized individual assignment does not automatically shrink the batch; recalculate the route after accepted checkpoints or material evidence. Add `tests/integration/test_decomposition.py`. FR-016, FR-022, FR-025, FR-028; data-model.md `slice.ordinal`, `slice.kind`, `slice.status`, `slice.outcome`, `batch.status`; slice S09; depends T015.
- [ ] T018 [US1] Implement operational `run`, `status`, `interrupt`, `resume`, and `recover` command handling and actionable blocked-state reports in `src/forksync/cli.py`; status must identify the exact stage, unresolved obligation, initial-acceptance state, and next permitted recovery action without database inspection. Add `tests/integration/test_cli_operational.py`. FR-201, FR-208, FR-209, FR-221; SC-016; data-model.md `run.status`, `run.phase`, `hold.scope`, `hold.status`, `operation.state`; slice S09; depends T015, S04/S05.
- [ ] T019 [US1] Implement maintenance-policy gate evaluation and waiver handling in `src/forksync/workflow/machine.py` and `src/forksync/config.py`; evaluate optional gates, distinguish inapplicable from waived gates, require human authorization for waivers, and never let routine progression grant an exception. Implement operational final Convergence (FR-189) before reporting a migration accepted, using applicable run obligations only. Add `tests/unit/test_gate_policy.py`. FR-138–FR-144; data-model.md `config_snapshot.scope`, `config_snapshot.version`, `config_snapshot.content_hash`; slice S09; depends T015.
- [ ] T020 [US1] Implement upstream-equivalence analysis, redundant fork-adaptation retirement, and recurring integration-surface reporting in `src/forksync/evidence/collector.py` and `src/forksync/maintenance.py`; use target-aware evidence of surviving/replaced architecture owners and retain a fork implementation until equivalent upstream behavior is established. Distinguish a superseded intermediate implementation from a still-required fork behavior. Add `tests/integration/test_upstream_equivalence.py`. FR-004, FR-100, FR-101, FR-102; slice S09; depends S06.
- [ ] T021 [P] [US1] Implement the complete synthetic SC-001 end-to-end acceptance test in `tests/integration/test_sc001_end_to_end.py`; verify accepted checkpoint advancement, all applicable keepers/negative controls, exact source/evidence binding, zero routine human confirmations, no operational rebase before initial acceptance, and no unaccepted publication. Prove run Convergence blocks an unresolved applicable obligation and can pass with unrelated product-development SC-019 pending. FR-001–FR-018; SC-001; slice S09; depends S04–S08 and T014–T020.
- [ ] T022 [P] [US1] Implement the protected SC-017 complete-workflow test in `tests/runtime/test_sc017_protected_workflow.py`; use actual inference through the approved runtime with the configured Terra Low model across all model-based roles, verify no stronger coordinator and no silent model/variant/agent substitution, and report HOLD if the runtime or provider identity is unavailable. T022 is part of the S09 acceptance gate: it depends on S01–S08 and the applicable intra-S09 implementation tasks T014–T021, but must not depend on prior acceptance of S09. FR-036, FR-037, FR-233, FR-235; SC-017; slice S09; depends S01–S08, T014–T021; runtime prerequisite is mandatory.

**Checkpoint**: US1 synthetic behavior is independently testable at T021 only after S04–S08 are accepted. T022 is the protected-runtime claim; it cannot be satisfied by T021.

---

## Phase 4: User Story 2 — Evidence-Driven Implementation Preparation (Priority: P1)

**Goal**: Prepare self-contained, evidence-backed implementation assignments with a ready-to-apply substantive first edit where technically justified, then execute, validate, review, repair, and accept the resulting slice.

**Independent Test**: Use the fixture where an upstream API change breaks a fork-owned caller. Prepare an assignment, execute it in a fresh session, verify the first substantive action is the prepared edit, resolve a concrete compile/test failure through controller-provided feedback, complete the remaining edit map, bind final validation/review to the committed candidate, and return to bounded planning when material evidence invalidates the architecture.

**Execution note**: T023–T035 are slice S06 (preparation). T036–T045 are slice S07 (execution, validation, review, acceptance, initial onboarding). S07 depends on S03, S05, and S06; S04 is transitively required through S05/S06.

- [ ] T023 [US2] Implement import and normalization of approved contracts, keepers, and mutable seams without hardcoded filenames in `src/forksync/evidence/collector.py`; distinguish initial onboarding from ordinary maintenance, preserve exact source identity, import prior evidence only when applicability and provenance are established, and reject an absent or draft contract as acceptance authority. Add `tests/unit/test_contract_import.py`. FR-096, FR-103, FR-104, FR-105, FR-106, FR-107; data-model.md `contract_version.source_path`, `contract_version.content_hash`, `contract_version.version`, `contract_version.status`, `contract_version.approved_by`, `contract_version.approved_at`, `keeper.project_id`, `keeper.contract_id`, `keeper.semantic_id`, `keeper.polarity`, `keeper.status`, `keeper_validation.keeper_id`, `keeper_validation.validation_definition_id`, `keeper_validation.role`; slice S06; depends S00.
- [ ] T024 [US2] Implement deterministic changed-path, API, caller, owner, conflict, and test impact collection in `src/forksync/evidence/collector.py`; normalize paths and validate line ranges against actual pinned blobs or controller-captured snapshots. Collect current-stage completion evidence and missing next-stage inputs together where practical; optimize relevant context consumption rather than minimizing evidence-acquisition count; exclude irrelevant material while preserving necessary source evidence exactly; do not trigger redundant discovery when existing applicable evidence is sufficient; use deterministic extraction/assembly where possible. Add `tests/unit/test_evidence_collector.py`. FR-040, FR-042, FR-043, FR-045, FR-046, FR-047, FR-048, FR-050; data-model.md `evidence.evidence_id`, `evidence.project_id`, `evidence.run_id`, `evidence.kind`, `evidence.source_kind`, `evidence.source_sha`, `evidence.path`, `evidence.line_start`, `evidence.line_end`, `evidence.content_hash`, `evidence_scope.scope_type`, `evidence_scope.scope_value`, `evidence_dependency.reason`; slice S06; depends T023.
- [ ] T025 [US2] Implement the evidence store with provenance, limitations, applicability metadata, and distinct Git-blob/worktree-snapshot/draft sources in `src/forksync/evidence/store.py`; a model proposal is never stored as observed evidence. Add `tests/unit/test_evidence_store.py`. FR-048, FR-049, FR-050, FR-056; data-model.md `evidence.status`, `evidence.applicability_json`, `evidence.artifact_id`, `evidence.provenance`, `evidence.draft_state_id`; slice S06; depends T023.
- [ ] T026 [US2] Implement evidence applicability, conservative reuse, and affected-scope invalidation in `src/forksync/evidence/applicability.py`; reuse across changed candidate SHAs only when the relevant closure, contract, keepers, runtime assumptions, and validation environment remain applicable. Add `tests/unit/test_evidence_applicability.py` and `tests/integration/test_evidence_reuse.py`. FR-049, FR-050, SC-013; data-model.md `evidence_dependency.depends_on_evidence_id`, `evidence_dependency.reason`; slice S06; depends T024, T025.
- [ ] T027 [US2] Implement bounded planning dispatch and structured proposal validation in `src/forksync/assignment/planner.py` and `src/forksync/assignment/proposal.py`; launch semantic planning only where necessary, reject unknown fields/actions, paths outside scope, unknown evidence/keeper IDs, unsupported model/agent identities, and authority expansion. Do not require a separate model call solely to assemble a prompt or re-establish an adequate technical decision. Add `tests/unit/test_assignment_planner.py` and `tests/unit/test_assignment_proposal.py`. FR-041, FR-051, FR-052, FR-057; data-model.md `proposal.run_id`, `proposal.batch_id`, `proposal.session_id`, `proposal.dispatch_attempt_id`, `proposal.schema_version`, `proposal.proposal_json`, `proposal.validation_result`, `assignment_version.manifest_json`; slice S06; depends T025, S02.
- [ ] T028 [US2] Implement the independent material technical feasibility check in `src/forksync/assignment/feasibility.py`, separate from mechanical path/hash/range applicability; use existing sufficient evidence, deterministic checks, or a bounded independent check proportional to risk; do not require a second model pass for trivial mechanical changes or redundant checking when existing applicable evidence is sufficient, and record when a check is omitted and why. Add `tests/unit/test_assignment_feasibility.py`. FR-053, FR-054; data-model.md `proposal.validation_result`, `assignment_version.manifest_json`; slice S06; depends T025, S02.
- [ ] T029 [US2] Implement exact source/range extraction, first-edit applicability checks, and controller-owned inlining in `src/forksync/assignment/extract.py`; reject whitespace/comment-only or unrelated first edits and bind the first edit to the exact draft/candidate identity. Add `tests/unit/test_assignment_extract.py`. FR-058–FR-066; data-model.md `assignment_version.prompt_artifact_id`, `assignment_version.evidence_manifest_id`, `assignment_version.first_edit_artifact_id`, `assignment_version.draft_state_id`, `assignment_version.candidate_id`; slice S06; depends T026, T028.
- [ ] T030 [US2] Implement automatic self-contained inline prompt assembly in `src/forksync/assignment/prompt.py`; deterministically assemble a concise prompt for a simple assignment with adequate evidence and a more detailed prompt for a complex assignment with missing material evidence. Include exact scope/repository identity, sources/APIs, invariants, complete edit map, first edit, remaining work, positive/negative assertions, validation criteria, acceptance criteria, and permitted local investigation. A short prompt is rejected if it omits a necessary invariant or negative assertion; prompt length is not a quality metric. Prepared assignments are mandatory whether implementation-focus is enabled or disabled. Add `tests/unit/test_assignment_prompt.py`. FR-058–FR-065, FR-081, SC-011; data-model.md `assignment_version.manifest_json`, `assignment_turn.prompt_artifact_id`, `assignment_turn.kind`; slice S06; depends T029.
- [ ] T031 [US2] Implement immutable assignment versions, active-version selection, supersession, and the turn model in `src/forksync/assignment/planner.py` and `src/forksync/state/repositories.py`; a changed premise creates a new version and never mutates an old one. Introduce slice storage before creating assignments; use the existing batch table. Add `tests/unit/test_assignment_versions.py`. FR-066, FR-072, FR-077; data-model.md `assignment.assignment_id`, `assignment.slice_id`, `assignment.active_version`, `assignment.status`, `assignment.updated_at`, `assignment_version.assignment_id`, `assignment_version.version`, `assignment_version.planning_dispatch_attempt_id`, `assignment_version.superseded_by`, `assignment_version.accepted_at`, `assignment_turn.turn_id`, `assignment_turn.assignment_id`, `assignment_turn.version`, `assignment_turn.turn_index`, `assignment_turn.kind`, `assignment_turn.status`; slice S06; depends T030.
- [ ] T032 [US2] Implement the deterministic mechanical-patch path in `src/forksync/assignment/extract.py`; complete a reproducible mechanical or documentation-only change without a model call or model planning session and record the patch identity. Add `tests/integration/test_mechanical_patch.py`. FR-067, SC-015; slice S06; depends T029.
- [ ] T033 [US2] Implement conflict/draft assignment preparation in `src/forksync/assignment/planner.py` and `src/forksync/gitops/draft.py`; bind to the exact draft state, never require a nonexistent final tree, and preserve exact conflict-marked file content. Add `tests/integration/test_conflict_draft_assignment.py`. FR-042, FR-053, FR-068, FR-070; data-model.md `draft_state.kind`, `draft_state.base_checkpoint_id`, `draft_state.head_sha`, `draft_state.rebase_state`, `draft_state.conflict_paths_json`, `draft_state.index_state_json`, `draft_state.worktree_manifest_artifact_id`, `assignment_version.draft_state_id`; slice S06; depends T030, S04.
- [ ] T034 [US2] Implement negative controls for stale excerpt/path/hash, out-of-scope edits, missing dependencies, structurally valid but materially incorrect proposals, fake first edits, missing decisive negative assertions, irrelevant material included, altered necessary source evidence, and redundant discovery despite sufficient applicable evidence in `tests/integration/test_evidence_negative_controls.py`. FR-043, FR-045, FR-046, FR-047, FR-050, FR-053, FR-066, FR-076, FR-179; SC-011, SC-013; slice S06; depends T029–T033.
- [ ] T035 [US2] Implement the adversarial proposal-rejection and preparation-proportionality matrix, including unsupported action kinds, unknown evidence IDs, unknown keepers, candidate-controlled scope, attachment-only evidence that requires renewed discovery, a short prompt missing a necessary invariant/negative assertion, an elaborate workflow credited solely for more checks/stages, and insufficient material evidence misclassified as implementation overload, in `tests/integration/test_proposal_rejection.py`. FR-043, FR-045, FR-046, FR-047, FR-051, FR-053, FR-057; slice S06; depends T027, T028, T030.
- [ ] T036 [US2] Implement execution of a prepared assignment, substantive-first-edit enforcement, subsequent planned edits, complete planned-work accounting, and bounded local investigation in `src/forksync/assignment/planner.py`, `src/forksync/runtime/sessions.py`, and `src/forksync/validation/feedback.py`; a completed assistant turn is not a completed slice. Add a decisive local-investigation fixture: prepared first edit -> concrete compile/test/API blocker -> bounded in-scope investigation -> recorded evidence -> local correction -> subsequent edit -> completed logical assignment. A material architectural invalidation returns to bounded planning. A justified local blocker does not automatically require a new slice, independent review, or coordinator session; do not force application of a prepared decision after concrete evidence invalidates its premises. Add `tests/integration/test_assignment_execution.py` and `tests/integration/test_local_investigation.py`. FR-068–FR-074, FR-152; data-model.md `assignment_turn.kind`, `assignment_turn.status`, `assignment_version.status`; slice S07; depends S02/S03/S06.
- [ ] T037 [US2] Implement operator-owned validation policy and versioned executable definitions in `src/forksync/validation/policy.py`; controller activation of a revised definition requires scope/argv authorization, keeper-preservation evidence, and applicable independent verification; candidate-controlled commands are rejected and no validation DSL is introduced. Add `tests/unit/test_validation_policy.py`. FR-175, FR-181, FR-185; N03; data-model.md `validation_definition.project_id`, `validation_definition.contract_id`, `validation_definition.version`, `validation_definition.supersedes_validation_definition_id`, `validation_definition.argv_json`, `validation_definition.cwd`, `validation_definition.env_allowlist_json`, `validation_definition.timeout`, `validation_definition.expected_exit`, `validation_definition.assertion_selector`, `validation_definition.status`, `keeper_validation.role`; slice S07; depends T036.
- [ ] T038 [US2] Implement the validation runner in `src/forksync/validation/runner.py`; execute exact argv without a shell, preserve real exit codes and raw stdout/stderr artifacts, record cwd/env fingerprint/runtime identity, and reject zero-selected-test results for mandatory keepers. Use a fixture policy interface so the runner can be developed independently of T037's policy owner. Add `tests/unit/test_validation_runner.py`. FR-075, FR-175, FR-178; data-model.md `validation_run.target_kind`, `validation_run.candidate_id`, `validation_run.draft_state_id`, `validation_run.policy_artifact_id`, `validation_run.keeper_set_artifact_id`, `validation_run.argv_json`, `validation_run.cwd`, `validation_run.env_fingerprint`, `validation_run.exit_code`, `validation_run.stdout_artifact_id`, `validation_run.stderr_artifact_id`, `validation_run.result`, `validation_request.request_id`, `validation_request.assignment_id`, `validation_request.version`, `validation_request.turn_id`, `validation_request.validation_definition_id`, `validation_request.target_kind`, `validation_request.target_id`, `validation_request.status`, `validation_request.result_validation_id`; slice S07; depends T036.
- [ ] T039 [US2] Implement keeper-integrity and test-weakening controls in `src/forksync/validation/keepers.py`; green aggregate suites cannot hide a removed/weakened keeper, relocated tests require an old-to-new semantic mapping, and negative controls remain decisive. Add `tests/unit/test_validation_keepers.py`. FR-076, FR-179, FR-180, FR-181; data-model.md `keeper.semantic_id`, `keeper.polarity`, `keeper.status`, `keeper_validation.role`, `evidence.status`; slice S07; depends T037, T038.
- [ ] T040 [US2] Implement controller-mediated targeted validation feedback and bounded same-assignment continuation in `src/forksync/validation/feedback.py` and `src/forksync/runtime/sessions.py`; return actual exit status and diagnostic excerpts, continue in the same logical assignment/session, and never create a new planning session, review, or slice for a feedback turn. Preserve current-attempt attribution across same-session continuations. Add `tests/integration/test_validation_feedback.py` and the local-investigation continuation controls in `tests/integration/test_local_investigation.py`. FR-069–FR-074, FR-077; N02, N05; data-model.md `assignment_turn.kind`, `assignment_turn.dispatch_attempt_id`, `validation_request.request_id`, `validation_request.validation_definition_id`, `validation_request.result_validation_id`, `dispatch_attempt.kind`, `dispatch_attempt.phase`, `dispatch_attempt.execution_outcome`, `dispatch_attempt.session_id`; slice S07; depends T036–T039.
- [ ] T041 [US2] Implement fresh independent review and typed findings in `src/forksync/validation/review.py`; review is read-only, not the implementation session, structured, and cannot accept an exception; `inconclusive` is not a pass and a reviewer PASS is advisory. Add `tests/unit/test_validation_review.py`. FR-135, FR-183, FR-184, FR-191; data-model.md `review.candidate_id`, `review.review_session_id`, `review.verdict`, `review.findings_json`, `review.evidence_ids_json`, `finding.review_id`, `finding.validation_id`, `finding.obligation`, `finding.location`, `finding.evidence`, `finding.impact`, `finding.closure_criterion`, `finding.status`; slice S07; depends T038, T039, S03.
- [ ] T042 [US2] Implement the acceptance eligibility predicate and its narrow integration with promotion in `src/forksync/validation/acceptance.py` and `src/forksync/state/promotion.py`; bind to the committed candidate tree, approved contract, all keepers, review closure, runtime installation, current lease, and no blocking ambiguity/HOLD; eligibility does not require the future checkpoint row. Support `acceptance_kind=initial` with no base/parent checkpoint and `acceptance_kind=migration` with an accepted base; reject a fabricated parent or an ordinary candidate without an accepted base. Add `tests/unit/test_validation_acceptance.py`. FR-165, FR-177, FR-192, FR-193, FR-194; data-model.md `candidate.acceptance_kind`, `candidate.base_checkpoint_id`, `checkpoint.acceptance_kind`, `checkpoint.parent_checkpoint_id`, `checkpoint_promotion.eligibility_json`, `checkpoint.validation_bundle_id`, `checkpoint.review_bundle_id`, `validation_run.target_kind`, `review.verdict`; slice S07; depends T041, S05.
- [ ] T043 [US2] Implement corrective assignment preparation, targeted HOLD closure, and progress guards in `src/forksync/workflow/repair.py`; close only affected findings/evidence, keep unresolved findings open, and do not repeat a full initial review without cause. Add `tests/integration/test_hold_closure.py`. FR-186–FR-190; data-model.md `hold.project_id`, `hold.run_id`, `hold.scope`, `hold.findings_json`, `hold.status`, `hold.closure_evidence_id`, `finding.closed_at`; slice S07; depends T041, T042.
- [ ] T044 [US2] Implement a complete synthetic conflict and semantic-adaptation fixture in `tests/integration/test_semantic_adaptation_fixture.py`; cover a genuine conflicted rebase, semantic repair, keeper preservation, and committed-candidate acceptance without requiring a nonexistent final tree before repair. FR-163, FR-181; SC-002, SC-011; slice S07; depends T033, T040–T043.
- [ ] T045 [US2] Implement the FS3 acceptance gate in `tests/integration/test_fs3_acceptance_gate.py`; prove prepared-first-edit, failed-test feedback, local correction, subsequent edit, committed candidate, final applicable validation, fresh review, and promotion as one sequence, while distinguishing this from FS1 adapter acceptance and FS4 SC-017. Add production initial-checkpoint onboarding controls in `tests/integration/test_initial_checkpoint_onboarding.py`: import of an accepted starting state with applicable evidence; targeted missing validation/review; stale or weakened keeper evidence; unapproved product contract; initial checkpoint without a fabricated parent; rejection of an ordinary candidate without an accepted base; interrupted initial promotion and recovery; no operational rebase before initial acceptance. FR-175–FR-194; SC-002, SC-003, SC-004, SC-011, SC-018; N05; slice S07; depends T036–T044.

**Checkpoint**: US2 preparation is independently validatable at T034/T035. US2 execution/acceptance is independently validatable at T045 and requires S03/S05/S06 (S04 transitively).

---

## Phase 5: User Story 3 — Verified Trusted Execution (Priority: P1)

**Goal**: Launch an independent approved OpenCode runtime, verify installation/process/attestation/configuration identity, authorize the effective profile before dispatch, execute actual protected inference, and fail closed on every deviation.

**Independent Test**: Exercise the approved binary and the negative controls: missing/invalid/non-bundled attestation, process identity mismatch, candidate config or command-template override, unauthorized agent/model/variant, unenforceable permission, and post-execution identity mismatch. Verify only the authorized combination is dispatched and process-local CA attestation is never treated as route proof. The FS1 adapter gate is separate from the complete FS3 acceptance engine and the complete FS4 workflow.

**Execution note**: T046–T050 are slice S01 (non-inference compatibility). T051–T055/T057/T058/T060 plus cross-story T090/T094/T097/T098 are slice S02; T056/T059/T061/T100/T102/T103 are slice S03 (full adapter completion). The first actual inference is S02 after applicable pre-dispatch controls. An adapter incompatibility stops affected protected work before downstream implementation depends on it.

- [x] T046 [US3] Implement independent runtime registration, executable/dependency-closure identity, and replacement detection in `src/forksync/runtime/registration.py` and `src/forksync/runtime/identity.py`; reject candidate-build paths and paths inside maintained repositories, and distinguish an unchanged restart from a replacement. This is non-inference compatibility work. Add `tests/runtime/test_runtime_identity.py`. FR-108, FR-116, FR-117; data-model.md `runtime_installation.installation_path`, `runtime_installation.realpath`, `runtime_installation.sha256`, `runtime_installation.version`, `runtime_installation.dependency_closure_hash`, `runtime_installation.source`, `runtime_installation.owner_uid`, `runtime_installation.registered_at`, `runtime_installation.status`; slice S01; depends S00.
- [x] T047 [US3] Implement controlled private loopback launch with an explicit environment allowlist, controller-owned isolated home, fresh random password, loopback bind, and process observation in `src/forksync/runtime/launch.py`; do not inherit arbitrary proxy/TLS/CA/runtime-injection variables. Add `tests/runtime/test_runtime_launch.py`. FR-111, FR-114; data-model.md `runtime_process_observation.observation_id`, `runtime_process_observation.runtime_id`, `runtime_process_observation.pid`, `runtime_process_observation.owner_uid`, `runtime_process_observation.process_start`, `runtime_process_observation.executable_realpath`, `runtime_process_observation.bound_address`, `runtime_process_observation.tls_ca_mode`, `runtime_process_observation.observed_at`, `runtime_process_observation.result`, `runtime_process_observation.evidence_artifact_id`; slice S01; depends T046.
- [x] T048 [US3] Implement distinct readiness stages and bounded plugin/model/command discovery for process, authenticated info, plugin/model barrier, and command registration in `src/forksync/runtime/readiness.py`; use controlled isolated startup and trusted source projection. Persist the trusted discovery manifest identity; authorization fields/behavior remain S02. Do not load arbitrary candidate-controlled executable extensions merely to discover available commands. An initially empty command registry is not a defect, and missing `speckit.implement` is not a runtime prerequisite. Add `tests/runtime/test_readiness.py`. FR-132, FR-133; data-model.md `command_manifest.name`, `command_manifest.status`, `execution_profile.status`; slice S01; depends T047.
- [x] T049 [US3] Implement the authenticated loopback HTTP client, `/api/info` verification, bundled-CA attestation handling, and supported non-inference endpoint contracts in `src/forksync/runtime/http.py`; use the actual protocol/source schemas and do not invent endpoint fields. Do not dispatch a prompt or command. Add `tests/runtime/test_http.py`. FR-110, FR-118, FR-146, FR-147; data-model.md `trust_observation.kind`, `trust_observation.expected`, `trust_observation.observed`, `trust_observation.result`, `trust_observation.evidence_artifact_id`; slice S01; depends T047.
- [x] T050 [US3] Implement the non-inference early compatibility gate in `tests/runtime/test_compatibility_gate.py`; establish authenticated startup, readiness, bounded plugin/model/command discovery, and non-inference API compatibility. Do not dispatch prompts or commands and do not claim protected inference. Record the exact runtime binary/version/hash and every unproven lane. If a required capability is missing, report the narrowest concrete blocker and stop. FR-225, FR-226; SC-017 not claimed; slice S01; depends T046–T049; runtime prerequisite: approved independent installation.
- [ ] T051 [US3] Implement full configuration-source and executable-extension isolation with trusted projection in `src/forksync/runtime/config_isolation.py`; inventory system/MDM, global config, global `.agents`/`.claude`, project/ancestor config, instructions, agents, skills, commands, plugins, MCP, provider/endpoint overrides, and runtime/TLS/proxy injection; sentinel sources must not load. This is a precondition for the first actual protected inference. Add `tests/runtime/test_config_isolation.py`. FR-112, FR-115, FR-120, FR-125, FR-127; P01; data-model.md `config_snapshot.scope`, `config_snapshot.content_hash`, `config_snapshot.redacted_json`, `trust_observation.kind`, `trust_observation.result`; slice S02; depends S01.
- [ ] T052 [US3] Implement pre-dispatch authorization of the effective profile, command manifest, template, agent, model, reasoning variant, focus setting, preparation policy, and role in `src/forksync/runtime/authorization.py`; a matching name or template hash alone is insufficient when a plugin/dynamic registration can replace the callback. Add `tests/runtime/test_authorization.py`. FR-112, FR-125, FR-128–FR-130, FR-145; data-model.md `command_manifest.command_manifest_id`, `command_manifest.runtime_id`, `command_manifest.execution_profile_id`, `command_manifest.registration_source`, `command_manifest.plugin_id`, `command_manifest.source_path`, `command_manifest.source_hash`, `command_manifest.template_hash`, `command_manifest.has_shell_expression`, `command_manifest.callback_authorized`, `command_manifest.configured_agent`, `command_manifest.configured_model`, `command_manifest.configured_variant`, `command_manifest.allowed_roles_json`, `command_manifest.argument_policy`, `execution_profile.execution_profile_id`, `execution_profile.runtime_id`, `execution_profile.provider`, `execution_profile.model`, `execution_profile.variant`, `execution_profile.agent`, `execution_profile.focus`, `execution_profile.preparation_policy`, `execution_profile.role_agents_json`, `execution_profile.command_allowlist_json`, `execution_profile.config_manifest_hash`, `execution_profile.limits_json`, `execution_profile.status`; slice S02; depends T051.
- [ ] T053 [US3] Implement the one shell policy in `src/forksync/runtime/authorization.py`: authorized templates are shell-free; initial registered-command arguments use a conservative explicit character allowlist excluding backticks and shell-substitution behavior; arbitrary evidence uses the ordinary prompt endpoint; evidence is never stripped/corrupted; a mandatory command without verified safe transport is incompatible/HOLD. Add `tests/runtime/test_command_safety.py` with an inert sentinel side-effect control. FR-120, FR-128; SC-014; N01; data-model.md `command_manifest.argument_policy`, `command_manifest.has_shell_expression`, `command_manifest.template_hash`; slice S02; depends T052.
- [ ] T054 [US3] Implement session creation, role permissions, distinct session-creation operation reconciliation, and dispatch-attempt ordering in `src/forksync/runtime/sessions.py`; record the authorized session-creation operation before its boundary, reconcile it, persist the actual session identity and pre-dispatch observation, then persist the prompt/command attempt `prepared` and `potentially_sent` before the network boundary. A caller-supplied ID is correlation only; idempotency is not assumed. Enforce planning/implementation/review permissions as defense-in-depth. Add `tests/runtime/test_sessions.py`. FR-146–FR-155, FR-157, FR-122; N02; data-model.md `agent_session.session_id`, `agent_session.run_id`, `agent_session.assignment_id`, `agent_session.assignment_version`, `agent_session.parent_session_id`, `agent_session.delegation_kind`, `agent_session.role`, `agent_session.execution_profile_id`, `agent_session.runtime_id`, `agent_session.requested_provider`, `agent_session.requested_model`, `agent_session.requested_variant`, `agent_session.requested_agent`, `agent_session.process_observation_id`, `agent_session.status`, `agent_session.started_at`, `agent_session.ended_at`, `agent_session.export_artifact_id`, `dispatch_attempt.session_creation_operation_id`, `dispatch_attempt.phase`, `dispatch_attempt.execution_outcome`, `dispatch_attempt.session_id`, `dispatch_attempt.command_manifest_id`, `dispatch_attempt.boundary_crossed_at`, `operation.subject_type`; slice S02; depends T052.
- [ ] T055 [US3] Implement current-attempt terminal attribution and bounded same-assignment continuation in `src/forksync/runtime/sessions.py` and `src/forksync/runtime/http.py`; preserve attribution across same-session validation-feedback continuations so an earlier assistant response or idle record cannot satisfy a later request; reconcile a `potentially_sent` attempt instead of replaying it; separate the controller phase from `execution_outcome`; classify an unestablishable boundary as ambiguous and keep it recoverable through later observation. Use inert/synthetic transport for pre-inference attribution controls; do not claim protected inference here. Add `tests/runtime/test_terminal_attribution.py`. FR-069–FR-074, FR-135, FR-136, FR-146–FR-155; N02, N05; data-model.md `dispatch_attempt.prior_session_state_json`, `dispatch_attempt.admission_identity_json`, `dispatch_attempt.phase`, `dispatch_attempt.execution_outcome`, `dispatch_attempt.boundary_crossed_at`, `dispatch_attempt.observed_at`, `agent_session.terminal_outcome`, `assignment_turn.kind`; slice S02; depends T054.
- [ ] T056 [US3] Implement implementation-focus profile controls in `src/forksync/runtime/focus.py`; focus is an operator-selected profile setting, applies only to the selected implementation agent, and is not inferred from model name/benchmark/speed. The reference hook uses the actual agent name `implement` and appends implementation-first system instructions through the existing OpenCode context hook; the user chooses whether it is enabled. Add `tests/runtime/test_focus.py`. FR-079–FR-090, SC-012; data-model.md `execution_profile.focus`; slice S03; depends T052.
- [ ] T057 [US3] Implement the first actual protected inference and post-execution assistant identity verification in `src/forksync/runtime/sessions.py`; verify actual provider/model/variant/agent against the authorized profile, record any mismatch as a security failure, and never treat post-execution detection as proof the pre-dispatch gate succeeded. This occurs only after T051–T055 and the applicable T058 pre-dispatch controls are established and exercised. Separate pre-dispatch authorization tests from post-execution observations; do not create a circular dependency where the first inference requires an acceptance test that itself requires successful inference. Add `tests/runtime/test_actual_inference.py`. FR-110, FR-112, FR-136; SC-007; data-model.md `agent_session.actual_provider`, `agent_session.actual_model`, `agent_session.actual_variant`, `agent_session.actual_agent`, `agent_session.terminal_outcome`; slice S02; depends T051–T055, T058; runtime prerequisite: approved runtime and authorized provider authentication.
- [ ] T058 [P] [US3] Implement applicable pre-dispatch security negative controls for missing/invalid/non-bundled attestation, process/endpoint mismatch, config-source sentinels, proxy/TLS/runtime-injection overrides, ambient system-added CA trust, credential leakage, and unauthorized profile/command/template/agent/model/variant/permission admission in `tests/runtime/test_security_controls.py`; use inert sentinels and controlled process-local test infrastructure only. These controls are exercised before the first actual protected inference and do not require successful inference. FR-113–FR-119, FR-121; SC-007; data-model.md `trust_observation.result`, `runtime_process_observation.bound_address`, `runtime_process_observation.tls_ca_mode`; slice S02; depends T051–T054.
- [ ] T059 [P] [US3] Implement registered-command expansion positive/negative controls and the ordinary slash-prefixed prompt negative control in `tests/runtime/test_command_expansion.py`; prove the two delivery mechanisms are distinguishable and that an argument-originated shell expression creates no sentinel side effect. FR-128, FR-129; SC-014; slice S03; depends T053, T054.
- [ ] T060 [US3] Implement dispatch-ambiguity and restart recovery against real temporary SQLite in `tests/runtime/test_dispatch_recovery.py`; cover `prepared` with definitely uncrossed boundary, `potentially_sent` with no terminal evidence, command HTTP 204 without terminal evidence, controller restart, runtime restart, unknown session outcome, and an ambiguous session-creation operation blocking prompt/command dispatch. Record `phase` and `execution_outcome` separately; prove an ambiguous attempt remains recoverable and does not become failed merely because evidence is pending. FR-148–FR-155; SC-005; data-model.md `dispatch_attempt.phase`, `dispatch_attempt.execution_outcome`, `dispatch_attempt.boundary_crossed_at`, `operation.state`; slice S02; depends T054, T055.
- [ ] T061 [US3] Implement the FS1 adapter acceptance gate in `tests/runtime/test_fs1_adapter_gate.py`; cover the 24 real adapter controls: independent registration/closure, replacement/restart identity, attestation failure, process mismatch, config isolation, proxy/TLS overrides, provider auth without leakage, distinct readiness, registered-command expansion, slash-prompt negative, shell sentinel, pre-dispatch profile/template/agent/model/variant authorization, actual Terra Low identity, protected inference, provider-route positive/negative controls including rejection of ambient system-added CA trust, planning/review permission denial, implementation scope restriction, focus isolation, actual assistant identity, unknown-command reconciliation, old-idle non-attribution, restart recovery, and adapter-level same-assignment continuation after controller feedback. Use inert controlled route-test infrastructure; do not install a test CA into the operator's ordinary trust environment or intercept real credentials. Explicitly exclude the complete FS3 acceptance engine and FS4 workflow. FR-225, FR-226; SC-005, SC-007, SC-012, SC-014, SC-017 partial; N05; slice S03; depends S01, S02, T056, T059; runtime prerequisite: approved independent runtime and Terra Low identity.

**Checkpoint**: S01 non-inference compatibility must pass before S02 first inference and S03 expansion. S03's FS1 gate is independently acceptable without S06/S07/S09; it is not the complete validation-feedback-to-slice-acceptance scenario.

---

## Phase 6: User Story 4 — Transactional Git Integration and Recovery (Priority: P1)

**Goal**: Own every operational Git mutation, perform genuine rebase-based integration on an authorized checkout, record durable intent before external actions, capture draft/conflict identity, create recoverable checkpoints, and reconcile interruption without blind replay.

**Independent Test**: Use disposable synthetic repositories with a clean interval, a genuine conflict, and injected failures before/during/after rebase and promotion. Verify exact intent ordering, draft capture, controller-owned staging/continue/abort/commit, ref/DB reconciliation, lease/child-process safety, rollback, no unrelated branch mutation, and no publication of unaccepted candidates.

**Execution note**: T062–T069 plus T087/T088/T092 are slice S04 (project identity and Git core). T070–T076 plus T089 are slice S05 (promotion, recovery, CLI, gate). S05 depends on S04.

- [ ] T062 [US4] Implement project registration, repository fingerprinting, project-path aliasing, and move verification in `src/forksync/projects.py`; a path, URL, or target SHA alone is insufficient. Add `tests/unit/test_projects.py`. FR-195–FR-200, FR-203; data-model.md `project.human_id`, `project.status`, `repository_identity.project_id`, `repository_identity.root_commit`, `repository_identity.remote_fingerprint`, `repository_identity.object_format`, `repository_identity.fingerprint_json`, `repository_identity.verified_at`, `project_path.path`, `project_path.canonical_path`, `project_path.is_primary`, `project_path.status`; slice S04; depends S00.
- [ ] T063 [US4] Implement immutable configuration snapshots and project/run identity separation in `src/forksync/config.py` and `src/forksync/state/repositories.py`; activating a project configuration is one transaction and no second project declaration source exists. Cover project-specific contract locations, validation command sets, workflow profiles, runtime selection, and role model/agent settings (FR-205) with explicit approved configuration; two projects may differ without cross-project leakage or silent substitution. Add `tests/unit/test_config_snapshots.py`. FR-199, FR-205, FR-206; data-model.md `config_snapshot.scope`, `config_snapshot.project_id`, `config_snapshot.version`, `config_snapshot.content_hash`, `config_snapshot.artifact_id`, `run.config_id`, `project.active_config_id`; slice S04; depends T062.
- [ ] T064 [US4] Implement target resolution and immutable pinning at run start in `src/forksync/projects.py` and `src/forksync/cli.py`; SHA, tag, and branch inputs resolve once and never silently follow a moving target. Introduce batch, contract_version and checkpoint storage and run.start_checkpoint_id FK before T065/T068; enforce the canonical constraints and exercise fixture inserts with foreign keys enabled. Add `tests/integration/test_target_pin.py`. FR-002, FR-168, FR-204; data-model.md `run.target_requested`, `run.target_pin`; slice S04; depends T063.
- [ ] T065 [US4] Implement Git topology preflight in `src/forksync/gitops/topology.py`; require the authorized checkout/integration branch, clean tree, expected repository identity, immutable target, ancestry, no in-progress operation, required objects, and no unrelated ref mutation. For ordinary migration require `HEAD == F0` and an accepted start checkpoint; for production initial onboarding (S07) verify the declared exact U0/F0 pair and committed tree without requiring a fabricated accepted checkpoint. Synthetic tests may construct explicitly scoped fixture F0 records. The later `run.start_checkpoint_id` FK belongs to the S04 checkpoint-identity migration (T064). Add `tests/integration/test_git_topology.py`. FR-008, FR-160, FR-161, FR-168; data-model.md `run.start_checkpoint_id`, `checkpoint.upstream_sha`, `checkpoint.fork_sha`, `checkpoint.tree_sha`, `checkpoint.ref_name`; slice S04; depends T064.
- [ ] T066 [US4] Implement controlled Git execution and intent-before-mutation journaling in `src/forksync/gitops/transaction.py` and `src/forksync/state/journal.py`; use explicit argv, isolated Git config/env, no hooks/signing/editors/autostash/submodule recursion/credential helpers, and record expected old/new refs before backup refs, branch updates, staging, rebase continuation, commit, abort, or rollback. Add `tests/integration/test_git_transaction.py`. FR-156, FR-170, FR-171; data-model.md `operation.subject_type`, `operation.subject_id`, `operation.kind`, `operation.state`, `operation.intent_json`, `operation.preconditions_json`, `operation.expected_old_json`, `operation.expected_new_json`, `operation.observed_json`, `operation.result_json`; slice S04; depends T065.
- [ ] T067 [US4] Implement genuine rebase, backup refs, and controlled branch updates in `src/forksync/gitops/transaction.py`; support the ordinary `rebase --onto U1 U0` topology only where preflight proves it valid and HOLD otherwise. Add `tests/integration/test_git_rebase.py`. FR-161, FR-163, FR-008; data-model.md `draft_state.kind`, `draft_state.head_sha`, `draft_state.branch`, `candidate.head_sha`, `candidate.tree_sha`; slice S04; depends T066.
- [ ] T068 [US4] Implement conflict/draft capture in `src/forksync/gitops/draft.py`; capture HEAD, branch, rebase state, conflict paths, index-stage blob identities, and exact worktree snapshot hashes; an unresolved rebase has no final candidate tree. Add `tests/integration/test_git_conflict.py`. FR-006, FR-042, FR-163; data-model.md `draft_state.kind`, `draft_state.base_checkpoint_id`, `draft_state.head_sha`, `draft_state.branch`, `draft_state.rebase_state`, `draft_state.conflict_paths_json`, `draft_state.index_state_json`, `draft_state.worktree_manifest_artifact_id`, `draft_state.status`, `draft_state.superseded_by`; slice S04; depends T067.
- [ ] T069 [US4] Implement controller-owned staging, rebase continuation, abort, semantic-repair commit provenance, and committed candidate identity in `src/forksync/gitops/transaction.py`; final validation/review bind to the exact committed candidate tree. Add `tests/integration/test_git_commit.py`. FR-157, FR-163, FR-164; data-model.md `candidate.run_id`, `candidate.batch_id`, `candidate.base_checkpoint_id`, `candidate.draft_id`, `candidate.head_sha`, `candidate.tree_sha`, `candidate.branch`, `candidate.status`, `candidate.untracked_manifest_json`; slice S04; depends T068.
- [ ] T070 [US4] Implement the checkpoint promotion eligibility interface in `src/forksync/state/promotion.py`; consume an explicit validated eligibility input through a narrow interface, test it with a fixture eligibility record, and do not invent the full FS3 semantic predicate in the Git owner. Fixture eligibility is sufficient only for isolated promotion tests; production initial acceptance is S07. Add `tests/unit/test_promotion_eligibility.py`. FR-165; data-model.md `checkpoint_promotion.state`, `checkpoint_promotion.eligibility_json`; slice S05; depends T069.
- [ ] T071 [US4] Implement the generic promotion sequence and ref/DB reconciliation in `src/forksync/state/promotion.py` and `src/forksync/gitops/checkpoint.py`; eligibility → intent with expected old/new refs → checkpoint ref → observed ref → SQLite checkpoint/run commit → accepted; existing ref alone is not acceptance. Support the initial-acceptance discriminator generically: an initial candidate/checkpoint has no base/parent and never fabricates one; an ordinary migration requires an accepted base. Consume the checkpoint and run-start FK storage established by T064; add promotion storage only, with valid foreign-key closure. Add `tests/integration/test_promotion.py`. FR-165, FR-170, FR-171; data-model.md `checkpoint_promotion.checkpoint_id`, `checkpoint_promotion.expected_old_ref`, `checkpoint_promotion.new_ref`, `checkpoint_promotion.intent_json`, `checkpoint_promotion.observed_json`, `checkpoint.project_id`, `checkpoint.run_id`, `checkpoint.acceptance_kind`, `checkpoint.parent_checkpoint_id`, `checkpoint.upstream_sha`, `checkpoint.fork_sha`, `checkpoint.tree_sha`, `checkpoint.contract_id`, `checkpoint.runtime_id`, `checkpoint.validation_bundle_id`, `checkpoint.review_bundle_id`, `checkpoint.ref_name`; slice S05; depends T070.
- [ ] T072 [US4] Implement rollback and crash recovery in `src/forksync/gitops/recovery.py`; preserve accepted checkpoints and rejected-candidate provenance, refuse loss of unknown user work, and reconcile interrupted backup/ref/rebase/staging/commit/promotion boundaries before replay. Add `tests/integration/test_git_recovery.py`. FR-009, FR-169, FR-171; SC-006; data-model.md `operation.state`, `draft_state.status`, `checkpoint_promotion.state`; slice S05; depends T071.
- [ ] T073 [US4] Implement lease and child-process safety in `src/forksync/state/locks.py`; an expired/dead-owner lease remains blocking until the prior process tree and external operations are inactive or reconciled. Add `tests/integration/test_leases.py`. FR-160, FR-174; SC-006; data-model.md `lock_lease.owner_pid`, `lock_lease.owner_start`, `lock_lease.child_observations_json`, `lock_lease.expires_at`, `lock_lease.reconciled_at`, `lock_lease.status`; slice S05; depends T072.
- [ ] T074 [US4] Implement operational `init`, `plan`, `status`, `interrupt`, `resume`, and `recover` Git lifecycle handling in `src/forksync/cli.py`; `init` remains registration only, `status` is read-only, `resume` refuses unresolved ambiguity, and `recover` accepts only recorded permitted actions. The authorized run/onboarding flow must perform production initial-checkpoint acceptance (S07) before ordinary rebase. Add `tests/integration/test_cli_lifecycle.py`. FR-201, FR-208, FR-209; SC-016; slice S05; depends T072.
- [ ] T075 [US4] Implement Git negative controls in `tests/integration/test_git_negative_controls.py`: `HEAD != F0` despite clean checkout, dirty tree, repository alias/concurrent run, project move mismatch, moving target after pin, unsupported topology, unexpected branch/ref change, controlled hooks/config/drivers/environment, ordinary candidate without an accepted base, initial checkpoint with a fabricated parent, and no publication of unaccepted candidates. FR-008, FR-160, FR-166, FR-168; SC-006; slice S05; depends T072.
- [ ] T076 [US4] Implement the FS2-Git acceptance gate and crash matrix in `tests/integration/test_fs2_git_gate.py`; cover interrupted backup/ref creation, rebase/continue/abort/commit, checkpoint ref created/DB missing, DB checkpoint/ref missing, interrupted initial promotion without a parent, old child alive after controller death, draft expected/unexpected change, candidate tree changed after validation, unrelated branch mutation, and rollback preserving accepted checkpoints. FR-156–FR-174; SC-006; slice S05; depends T072–T075.

**Checkpoint**: S04 establishes project identity and Git core. S05 establishes promotion/recovery/CLI acceptance; it does not claim FS3 semantic acceptance.

---

## Phase 7: User Story 5 — Adaptive Capability Calibration (Priority: P2)

**Goal**: Measure effective engineering capability from accepted outcomes, maintain separate batch and slice budgets, distinguish overload from infrastructure/inefficiency/preparation failure, and report reproducible calibration comparisons without requiring monotonic improvement.

**Independent Test**: Run fixed synthetic histories and a controlled replay against a static initial conservative baseline. Verify separate budget adaptation, growth after an accepted manageable assignment, decomposition after established overload without shrinking a valid batch, no reduction from infrastructure failure or slow first edit alone, persisted profile-associated measurements, stable runtime-installation identity across restart, and non-improving outcomes reported.

**Execution note**: This phase is slice S08. It depends on S07 acceptance records and S02 actual execution identity.

- [ ] T077 [US5] Implement capability-profile identity, separate budget persistence, and measurement records in `src/forksync/calibration/profiles.py`; key by stable execution profile and runtime installation, not PID/process instance, and include the immutable preparation-policy identity. Add `tests/unit/test_calibration_profiles.py`. FR-019, FR-031, FR-032, FR-035; N04; data-model.md `capability_profile.project_id`, `capability_profile.execution_profile_id`, `capability_profile.provider`, `capability_profile.model`, `capability_profile.variant`, `capability_profile.runtime_id`, `capability_profile.workflow_id`, `capability_profile.agent`, `capability_profile.focus`, `capability_profile.project_class`, `capability_profile.source_kind`, `capability_profile.batch_budget_json`, `capability_profile.slice_budget_json`, `capability_profile.sample_count`, `capability_profile.status`, `execution_profile.preparation_policy`, `capability_measurement.profile_id`, `capability_measurement.run_id`, `capability_measurement.batch_id`, `capability_measurement.slice_id`, `capability_measurement.diagnostics_id`, `capability_measurement.outcome`, `capability_measurement.accepted_progress`, `capability_measurement.duration_ms`, `capability_measurement.tokens_json`, `capability_measurement.cost_json`, `capability_measurement.coordination_cost_json`, `capability_measurement.repair_rounds`, `capability_measurement.failure_class`; slice S08; depends S07.
- [ ] T078 [US5] Implement measurement-identity admission in `src/forksync/calibration/profiles.py`; a direct measurement is admitted only when the actual verified execution identity matches the requested profile; mismatched or unknown actual identity remains unavailable/unknown. Add `tests/unit/test_measurement_identity.py`. FR-032, SC-008; N04; data-model.md `agent_session.actual_provider`, `agent_session.actual_model`, `agent_session.actual_variant`, `agent_session.actual_agent`, `capability_measurement.profile_id`; slice S08; depends T077.
- [ ] T079 [US5] Implement workload representation, target-aware bounded two-stage lookahead, and separate batch/slice budget selection in `src/forksync/calibration/adaptation.py`, `src/forksync/maintenance.py`, and `src/forksync/evidence/collector.py`; use seams, contracts, owners, API/caller impact, conflicts, dependencies, coupling, security/concurrency boundaries, evidence size, slice count, validation surface, and net target architectural impact. Stage 1 is cheap deterministic coarse investigation of pinned ancestry/meaningful endpoints, changed paths/seams, surviving/replaced owners, APIs/callers, dependencies, validation surface, and net architecture-boundary changes. Stage 2 is proportionate detailed evaluation of direct adaptation burden, coupled owners, plausible slices, keeper/security constraints, repeated adaptation/validation cost, uncertainty/evidence availability, and budget compatibility. Prefer target-first/newest-to-oldest; do not mandate one traversal algorithm, assume monotonic complexity, or terminate solely because an earlier intermediate looks oversized. Commit/file/token counts are features, never the sole estimate. Add `tests/unit/test_calibration_budgets.py` and `tests/integration/test_target_lookahead.py` with fixtures A–H. FR-021, FR-022, FR-023, FR-024, FR-025, FR-029; data-model.md `capability_profile.batch_budget_json`, `capability_profile.slice_budget_json`, `batch.budget_snapshot_json`, `execution_profile.preparation_policy`; slice S08; depends S07.
- [ ] T080 [US5] Implement bounded hold/grow/reduce policy, conservative unknown handling, deterministic tie-breaking, profile invalidation, and route recalculation after accepted checkpoints or material evidence in `src/forksync/calibration/adaptation.py`; no AIMD/fixed coefficient/ML predictor/global route optimizer is required. Add `tests/unit/test_calibration_adaptation.py`. FR-028, FR-029, FR-030; SC-008; data-model.md `capability_profile.status`, `capability_profile.source_kind`, `capability_measurement.failure_class`; slice S08; depends T079.
- [ ] T081 [US5] Implement separate failure classification and non-attribution in `src/forksync/calibration/adaptation.py` and `src/forksync/workflow/outcomes.py`; distinguish preparation failure, implementation defect, overload, execution inefficiency, review failure, infrastructure failure, transient upstream, and security failure. A failed preparation or a short prompt missing a necessary invariant is not implementation overload; an elaborate workflow is not credited merely for more stages. Add `tests/unit/test_failure_classification.py`. FR-026, FR-027, FR-092; data-model.md `execution_diagnostics.failure_class`, `execution_diagnostics.coordination_cost_json`, `capability_measurement.failure_class`; slice S08; depends T080.
- [ ] T082 [US5] Implement execution diagnostics collection in `src/forksync/calibration/profiles.py` and `src/forksync/runtime/focus.py`; record supported time/token observations before the first substantive edit, repeated reads/planning, planned-action completion, unresolved work, corrective rounds, accepted-slice cost, and explicit unavailable telemetry. Distinguish coordination cost for deterministic evidence acquisition, model-based planning, additional feasibility checking, prompt preparation, implementation, independent review, validation, repair/repeated preparation, and total cost per accepted scope; attribute it to the execution-profile/preparation-policy identity. Add `tests/unit/test_execution_diagnostics.py`. FR-091–FR-095; data-model.md `execution_diagnostics.run_id`, `execution_diagnostics.assignment_id`, `execution_diagnostics.assignment_version`, `execution_diagnostics.turn_id`, `execution_diagnostics.dispatch_attempt_id`, `execution_diagnostics.phase`, `execution_diagnostics.time_before_first_edit_ms`, `execution_diagnostics.tokens_before_first_edit`, `execution_diagnostics.repeated_reads`, `execution_diagnostics.repeated_planning_cycles`, `execution_diagnostics.planned_actions_completed`, `execution_diagnostics.unresolved_planned_actions`, `execution_diagnostics.corrective_rounds`, `execution_diagnostics.accepted_slice_cost_json`, `execution_diagnostics.coordination_cost_json`, `execution_diagnostics.unavailable_json`; slice S08; depends S07.
- [ ] T083 [US5] Implement calibration transfer with provenance and compatibility in `src/forksync/calibration/profiles.py`; transfer only relevant capability observations through a compatible shared execution profile, including the preparation-policy identity, label estimates, and never transfer source excerpts, prompts, findings, checkpoints, credentials, or project content. Add `tests/unit/test_calibration_transfer.py`. FR-033, FR-211; CL01; data-model.md `calibration_transfer.source_profile_id`, `calibration_transfer.recipient_profile_id`, `calibration_transfer.estimate_json`, `calibration_transfer.provenance`, `calibration_transfer.status`; slice S08; depends T077.
- [ ] T084 [US5] Implement the controlled calibration replay harness and fixed fixture histories in `src/forksync/calibration/replay.py`; compare the adaptive strategy with a static initial conservative baseline using the same validation/review policy and measurement method; compare minimal-sufficient and expanded preparation under equivalent acceptance; report accepted progress, avoided repeated adaptations, candidate investigation, preparation, implementation, repair, review, validation, total duration, human intervention, non-improving cases, lookahead cost, and coordination cost. A controlled forward-only comparison may supplement lookahead fixtures A–H; do not guarantee universal improvement or fabricate replay results. Add `tests/unit/test_calibration_replay.py` and `tests/integration/test_calibration_replay_fixtures.py`. FR-030; SC-008; data-model.md `capability_measurement`, `capability_profile`, `execution_diagnostics.coordination_cost_json`; slice S08; depends T079–T083.
- [ ] T085 [US5] Implement unmeasurable hard-limit reporting in `src/forksync/config.py` and `src/forksync/calibration/adaptation.py`; an unmeasurable cost/token/time limit is reported unsupported/blocked, is not advertised as effective, and does not become a mandatory default that prevents otherwise supported operation. Add `tests/unit/test_hard_limits.py`. FR-035; SC-008; slice S08; depends T079.
- [ ] T086 [US5] Implement the SC-008 calibration acceptance and negative-control report in `tests/integration/test_sc008_calibration.py`; prove independent budget adjustment, growth, decomposition, no shrink from infrastructure/slow first edit alone, persisted profile measurement across runtime restart, incompatible-transfer rejection, non-improving outcomes reported, distinguishable preparation-policy measurements, coordination cost recorded within existing diagnostics, lookahead fixtures A–H with avoided repeated adaptations/candidate investigation cost included, and no universal-superiority claim. FR-019–FR-038; SC-008; CL02; slice S08; depends T077–T085.

**Checkpoint**: SC-008 is a synthetic/controlled replay criterion. It does not establish SC-017 or SC-019.

---

## Phase 8: User Story 6 — Multi-Project Durable Operation (Priority: P2)

**Goal**: Support independent projects with stable identity, isolated durable state, reusable execution profiles, move verification, alias-safe leases, project-specific configuration, and actionable recovery.

**Independent Test**: Register two projects, run maintenance on both, move one repository, attempt concurrent mutation through a path alias, restart, and verify state isolation, estimate-only transfer, identity continuity, and actionable status without database inspection.

**Execution note**: Project identity tasks are in S04; lease/status tasks are in S05; role settings are in S02; end-to-end integration is in S09.

- [ ] T087 [US6] Implement multi-project state isolation and cross-project query guards in `src/forksync/state/repositories.py` and `src/forksync/projects.py`; cross-project access requires an explicit authorized transfer record and never selects raw prompts, evidence, findings, checkpoints, or direct measurements. Add `tests/integration/test_project_isolation.py`. FR-195, FR-210; SC-009; data-model.md `project.project_id`, `evidence.project_id`, `config_snapshot.project_id`, `capability_measurement.profile_id`; slice S04; depends T062.
- [ ] T088 [US6] Implement project move and identity continuity in `src/forksync/projects.py`; re-open verifies the fingerprint, updates the path, and preserves history. Add `tests/integration/test_project_move.py`. FR-196, FR-200; SC-009; data-model.md `project_path.path`, `project_path.canonical_path`, `project_path.status`; slice S04; depends T087.
- [ ] T089 [US6] Implement alias-safe exclusive ownership across projects in `src/forksync/state/locks.py`; two paths resolving to the same repository cannot mutate concurrently. Add `tests/integration/test_alias_lease.py`. FR-174, FR-203; SC-009; data-model.md `lock_lease.resource_key`, `lock_lease.project_id`, `lock_lease.status`; slice S05; depends T073, T087.
- [ ] T090 [US6] Implement project/profile-specific role model and agent settings in `src/forksync/config.py`; role-specific settings are explicit operator configuration and never a silent escalation. Cover project-specific runtime selection, role model/agent settings, workflow profiles, contract locations, and validation command sets (FR-205) with no silent substitution. Add `tests/unit/test_role_profiles.py`. FR-038, FR-082, FR-205; data-model.md `execution_profile.role_agents_json`, `project.active_config_id`; slice S02; depends T052.
- [ ] T091 [US6] Implement actionable blocked-state status and permitted recovery actions in `src/forksync/cli.py`; report the exact blocking stage, unresolved obligation, initial-acceptance state, next action, and unproven claims without exposing secrets or requiring database inspection. Add `tests/integration/test_status_recovery.py`. FR-208, FR-209; SC-016; data-model.md `run.status`, `run.phase`, `hold.scope`, `hold.status`; slice S09; depends T018, T074.
- [ ] T092 [US6] Implement project-scoped credential, prompt, and evidence isolation controls in `src/forksync/state/persistence.py` and `src/forksync/config.py`; credentials never enter config snapshots, evidence, prompts, or ordinary logs. Add `tests/integration/test_project_data_isolation.py`. FR-121, FR-207, FR-210; data-model.md `evidence.project_id`, `assignment_version.prompt_artifact_id`, `config_snapshot.redacted_json`; slice S04; depends T087.
- [ ] T093 [US6] Implement the multi-project end-to-end test in `tests/integration/test_multi_project.py`; register two projects, verify isolated state, authorized estimate-only transfer, move continuity, alias denial, restart recovery, and no cross-project leakage. Demonstrate two projects using different approved contract locations, validation command sets, workflow profiles, runtime selection, and role model/agent settings without cross-project leakage or silent substitution (FR-205), while preserving CL06 prepared assignments. FR-195–FR-211; SC-009; slice S09; depends T087–T092.

**Checkpoint**: SC-009 is synthetic multi-project evidence only. It does not establish protected-runtime or historical acceptance.

---

## Phase 9: User Story 7 — OpenCode Commands and Spec Kit Governance (Priority: P2)

**Goal**: Execute actual registered OpenCode commands when authorized and safe, distinguish them from slash-prefixed prompts, support plain prompts without Spec Kit, discover commands/agents/models dynamically, and preserve applicable governance gates.

**Independent Test**: In a project with registered commands, invoke a registered command and compare it with a slash-prefixed plain prompt; exercise missing commands, plugin readiness, command-specific agent overrides, fresh review sessions, and the Constitution gate order. Verify actual expansion, readiness distinctions, pre-dispatch authorization, post-execution identity, and no invented slice commands.

**Execution note**: Command discovery/override/fallback tasks are in S02; command expansion is in S03; review is in S07; governance end-to-end is in S09.

- [ ] T094 [US7] Implement dynamic command, agent, and model discovery without assuming `speckit.implement` exists or requiring a Spec Kit inventory in `src/forksync/runtime/readiness.py`; distinguish process, plugin, and command-registration readiness and bound discovery. Add `tests/runtime/test_command_discovery.py`. FR-132, FR-133, FR-134; slice S02; depends T048.
- [ ] T095 [US7] Implement Spec Kit governance gate order and optional-gate evaluation in `src/forksync/workflow/machine.py`; preserve Constitution → Specify → Clarify → Plan → Tasks → Analyze → Implement → independent slice review → targeted HOLD closure → final Convergence where applicable; distinguish inapplicable from waived gates and require human authorization for waivers. Add `tests/unit/test_spec_kit_gates.py`. FR-138–FR-144; slice S09; depends T019.
- [ ] T096 [US7] Implement fresh independent review session creation and read-only enforcement in `src/forksync/validation/review.py` and `src/forksync/runtime/sessions.py`; review cannot edit, shell, Git, or invoke Git-mutating scripts; reviewer PASS is advisory. Add `tests/runtime/test_review_session.py`. FR-135, FR-158, FR-184; data-model.md `review.review_session_id`, `review.verdict`, `agent_session.role`; slice S07; depends T041, T054.
- [ ] T097 [US7] Implement command-specific agent/model/variant override authorization in `src/forksync/runtime/authorization.py`; a command template that switches agent/model is authorized before dispatch and rejected if not explicitly allowed for the role. Add `tests/runtime/test_command_overrides.py`. FR-130, FR-145; data-model.md `command_manifest.configured_agent`, `command_manifest.configured_model`, `command_manifest.configured_variant`, `command_manifest.allowed_roles_json`; slice S02; depends T052.
- [ ] T098 [US7] Implement plain-prompt fallback and no-invented-slice-command behavior in `src/forksync/runtime/sessions.py`; a project without Spec Kit uses trusted plain prompts; missing `speckit.slice-review`/`speckit.slice-close-hold` is handled by the approved review role or bounded project-local definition, not invented runtime behavior. Add `tests/runtime/test_command_fallback.py`. FR-129, FR-134; slice S02; depends T094.
- [ ] T099 [US7] Implement the Spec Kit governance end-to-end test in `tests/integration/test_spec_kit_governance.py`; verify registered-command and plain-prompt paths, gate order, fresh review, targeted HOLD closure, and Convergence as applicable; verify slash-prefixed prompts are not treated as commands. FR-138–FR-144; SC-014, SC-018; slice S09; depends T095, T096, T098.

**Checkpoint**: SC-014 command-expansion evidence is established by T059/T061; T099 establishes governance integration, not historical acceptance.

---

## Phase 10: User Story 8 — Implementation-Focus Profiles and Diagnostics (Priority: P3)

**Goal**: Apply implementation-first instructions only to the selected implementation agent, support enabled/disabled profiles, prevent leakage into planning/review, and collect focus-specific diagnostics without automatically changing engineering budgets.

**Independent Test**: Exercise enabled and disabled profiles, planning/review roles, command-template agent overrides, and a runtime that cannot distinguish profiles. Verify instruction isolation, actual agent selection, diagnostic measurement, and concrete incompatibility reporting.

**Execution note**: Focus implementation/negative controls are in S03; diagnostics are in S08.

- [ ] T100 [US8] Implement implementation-focus enabled/disabled selection and hook isolation in `src/forksync/runtime/focus.py`; only the selected implementation agent receives implementation-first instructions; planning, evidence, and review never do. Add `tests/runtime/test_focus_isolation.py`. FR-079–FR-090; SC-012; slice S03; depends T056.
- [ ] T101 [US8] Implement focus-specific diagnostics in `src/forksync/calibration/profiles.py`; record supported time/tokens before first substantive edit, repeated reads/planning, planned-work completion, unresolved work, feedback/repair rounds, accepted-slice cost, coordination cost, and missing telemetry; diagnostics do not automatically modify budgets or the selected hook setting. Keep measurements distinguishable by execution profile, preparation policy, and focus setting. Add `tests/unit/test_focus_diagnostics.py`. FR-091–FR-095; data-model.md `capability_profile.focus`, `execution_diagnostics.time_before_first_edit_ms`, `execution_diagnostics.tokens_before_first_edit`, `execution_diagnostics.repeated_reads`, `execution_diagnostics.repeated_planning_cycles`, `execution_diagnostics.accepted_slice_cost_json`, `execution_diagnostics.coordination_cost_json`, `execution_diagnostics.unavailable_json`; slice S08; depends T082.
- [ ] T102 [US8] Implement focus incompatibility reporting in `src/forksync/runtime/focus.py`; if the runtime cannot distinguish enabled/disabled profiles, use an explicitly isolated trusted configuration or report `RUNTIME_FOCUS_INCOMPATIBLE` and fail closed. Add `tests/runtime/test_focus_incompatible.py`. FR-090; SC-012; slice S03; depends T100.
- [ ] T103 [P] [US8] Implement focus negative controls for global home, project/plugin, command-template agent override, and disabled-profile leakage in `tests/runtime/test_focus_negative_controls.py`. FR-086–FR-089; SC-012; slice S03; depends T056, T100.

**Checkpoint**: Focus is a behavior control, not capability evidence. T101 must not feed an automatic budget reduction.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Historical benchmark obligations, documentation, final Convergence evidence, and cross-cutting independence checks.

- [ ] T104 [P] Implement read-only historical interval discovery and freeze preparation in `src/forksync/calibration/replay.py`; select and record the actual reachable consecutive upstream interval, exact accepted starting upstream/fork pair, exact bounded benchmark endpoint separate from the extended target, source identities, and the unproven status of unreachable candidates. Read-only discovery only; no Git mutation and no authorization to mutate the active development checkout. Add only read-only freeze helpers here; do not modify shared replay-engine code before the S08 replay owner is complete. Add `tests/historical/test_historical_freeze.py` and the read-only discovery controls in `tests/historical/test_historical_checkout.py`. FR-231; SC-019; slice S10; optional early read-only input discovery/freeze preparation may run after S00 in parallel with S01–S09, but acceptance remains HOLD until S09 and runtime prerequisites; shared replay code remains owned by S08 and is serialized after the relevant earlier replay-owner work.
- [ ] T105 Implement historical contract/keeper/seam activation and derivative-contract policy in `src/forksync/evidence/collector.py` and `src/forksync/validation/policy.py`; activate the complete applicable contract or an explicitly approved derivative contract bound to a reproducible fixture; do not silently narrow the full fork contract to TLS and do not require completing the current feature 016 migration as a prerequisite. Add `tests/historical/test_historical_contract_activation.py`. FR-103–FR-107, FR-230, FR-231; SC-019; slice S10; depends T023, T104.
- [ ] T106 Implement historical revision-appropriate validation mapping and evidence-reuse applicability in `src/forksync/validation/policy.py`; do not assume final feature 016 test paths/commands exist or mean the same at the historical checkpoint; map semantic assertions to executable definitions. Add `tests/historical/test_historical_validation_mapping.py`. FR-181, FR-231; SC-019; N03; slice S10; depends T105.
- [ ] T107 Implement historical protected replay orchestration and acceptance bundle assembly in `src/forksync/maintenance.py` and `src/forksync/calibration/replay.py`; use the frozen benchmark endpoint, actual protected runtime, actual Terra Low identity, complete keepers, independent acceptance, and measured human intervention. Verify an explicitly authorized dedicated historical migration checkout; read-only discovery does not authorize mutation, the active development checkout is never a destructive replay fixture, and worktrees are not created automatically. Perform only authorized controller-owned replay mutations. Report HOLD rather than synthetic PASS when prerequisites are unavailable. Add `tests/historical/test_historical_replay.py` and the authorized-checkout verification/recovery controls in `tests/historical/test_historical_checkout.py`. FR-229–FR-239; SC-019; slice S10; depends T106, S09 T022, and an authorized dedicated historical checkout.
- [ ] T108 Implement historical acceptance reporting in `src/forksync/calibration/replay.py`; report demonstrated interval, accepted progress/architecture transitions, keepers, human interventions, prompt/implementation/review cost, repair rounds, unsuccessful/non-improving attempts, validation cost, and recurring integration surface. Report HOLD honestly when mandatory historical evidence is unavailable; an honest SC-019 HOLD is not successful acceptance and cannot authorize final Convergence PASS. Add `tests/historical/test_historical_acceptance.py`. FR-232; SC-010, SC-019; slice S10; depends T107.
- [ ] T109 [P] Implement operator documentation in `docs/operator-guide.md`, `docs/architecture.md`, `docs/security-boundary.md`, and `docs/maintenance-policy.md`; document configuration, CLI, recovery, trust boundary, unsupported modes, maintenance policy, and evidence obligations without hardcoded project architecture. FR-213, FR-220, FR-240; SC-020; slice S11; depends S09; historical acceptance may remain pending and must be documented as unproven.
- [ ] T110 Implement product-development final Convergence evidence reporting in `src/forksync/workflow/convergence.py`; verify every requirement/SC and mandatory evidence, accepted checkpoints, keeper coverage, unresolved HOLD/unproven obligations, and residual risk; do not accept merely because tasks are checked. Final Convergence must be capable of reporting HOLD and must not PASS while mandatory SC-019 remains unresolved. Add `tests/integration/test_final_convergence.py`. FR-189; SC-018, SC-020; slice S11; implementation depends S09 and may proceed while historical evidence is pending; the final PASS decision additionally requires all mandatory evidence including S10 historical acceptance.
- [ ] T111 Implement the quickstart executable-validation test in `tests/integration/test_quickstart.py`; exercise the exact CLI/config/status/run scenarios from `quickstart.md` where they are supported and report unexecuted lanes explicitly. FR-214; SC-020; slice S11; depends T109.
- [ ] T112 [P] Implement the project-independence architecture audit in `tests/unit/test_project_independence.py`; prove the orchestration core does not hardcode OpenCode, Splash, mlx-dspark, provider, model, benchmark, or machine-specific paths, and that project-specific contract/validation/workflow/runtime/role settings remain configuration. FR-240; slice S11; depends S09; historical acceptance not required for the audit.
- [ ] T113 [P] Implement the acceptance-evidence matrix and unproven-obligation report validation in `docs/acceptance-matrix.md` and `tests/unit/test_acceptance_matrix.py`; map FR/SC/CL/P/N/R obligations to evidence, distinguish observed/estimated/transferred/unexecuted, and reject fabricated or inferred passes. FR-222, FR-223, FR-224; SC-018; CL05; slice S11; depends S09; may report SC-019 as HOLD while historical evidence is pending.
- [ ] T114 Implement the development-bootstrap retirement check in `tests/integration/test_bootstrap_retirement.py`; verify the completed controller performs ordinary maintenance and the operator/trusted-script bootstrap is not a permanent dependency or acceptance exemption. FR-172, FR-173; slice S11; depends T110; may run while historical acceptance is pending, but cannot substitute for SC-019.
- [ ] T115 Implement the final acceptance-claims check in `tests/unit/test_acceptance_claims.py`; reject claims of full autonomy, full historical range, protected-runtime success, or security guarantees without the corresponding evidence. Reject final Convergence PASS while mandatory SC-019 is HOLD. FR-224, FR-235, FR-236, FR-238; SC-018; slice S11; depends T110, T113.

**Checkpoint**: Final Convergence is a development governance gate. It does not publish checkpoints, deploy the tool, or replace independent acceptance of each slice.

---

## Dependencies & Execution Order

### Primary dependency graph

```text
S00 Foundation
 ├─> S01 non-inference compatibility
 │    └─> S02 first authorized inference + pre-dispatch/security/session controls
 │         └─> S03 focus/command expansion/provider-route/FS1 gate
 └─> S04 Git core
      └─> S05 generic promotion/recovery

S06 preparation requires S00, S02, S04.
S07 execution/acceptance + production initial-checkpoint onboarding requires S03, S05, S06.
S08 calibration requires S07.
S09 workflow/SC-001/SC-017 requires S08 and the applicable earlier accepted foundations.
S10 historical execution requires S09 plus frozen historical prerequisites.
S11 implementation/reporting may proceed after S09 while historical acceptance is pending; final Convergence requires all mandatory evidence, including SC-019.
```

Additional constraints:

- S06 does not require S05 merely to prepare evidence or assignments.
- S05 does not require S06/S07 semantic acceptance implementation.
- Production initial-checkpoint onboarding belongs to S07, not S05; S05 supplies generic promotion/recovery and a fixture eligibility interface.
- S01 is non-inference only. The first actual protected inference is S02 after the applicable security preconditions are established and exercised.
- S09 SC-017 additionally requires the protected runtime and actual Terra Low identity.
- S10 read-only discovery/freeze preparation may be collected early, but historical execution and acceptance require S09 and an authorized dedicated historical checkout.
- S11 documentation/reporting implementation may proceed while SC-019 is HOLD; final Convergence cannot PASS without SC-019 evidence.

### Task and gate prerequisites

Distinguish four kinds of dependency:

- **Task prerequisite:** a producer implementation or interface exists.
- **Accepted-slice prerequisite:** the prerequisite slice has recorded independent acceptance evidence.
- **Gate prerequisite:** all mandatory modules and decisive evidence for the gate are present.
- **Optional early evidence collection:** read-only work that may run early but cannot establish acceptance.

T022 is part of the S09 acceptance gate. It depends on S01–S08 and the applicable intra-S09 implementation tasks T014–T021, but it must not depend on prior acceptance of S09 itself: the gate cannot require the acceptance it is establishing.

No task implies concurrent mutation of a shared authoritative source owner merely because two tasks belong to different stories. Serialize edits to the same owner and record the actual order.

### Story dependency order

| Story | Primary slices | Can be independently tested after |
| --- | --- | --- |
| US1 Autonomous Upstream Integration | S09 (with S04–S08) | T021 synthetic; T022 protected, as part of the S09 gate |
| US2 Evidence-Driven Implementation Preparation | S06, S07 | T034/T035 preparation; T045 acceptance incl. initial onboarding |
| US3 Verified Trusted Execution | S01, S02, S03 | T050 non-inference compatibility; T061 complete FS1 gate |
| US4 Transactional Git Integration and Recovery | S04, S05 | T076 FS2-Git gate |
| US5 Adaptive Capability Calibration | S08 | T086 SC-008 |
| US6 Multi-Project Durable Operation | S04, S05, S09 | T093 multi-project |
| US7 OpenCode Commands and Spec Kit Governance | S02, S03, S07, S09 | T099 governance end-to-end |
| US8 Implementation-Focus Profiles and Diagnostics | S03, S08 | T100/T103 and T101 |

### Within each story

- Write or extend the exact test file named in the task before claiming the implementation outcome.
- Models/repositories before services; services before CLI integration; contract/security tests before protected execution claims.
- Do not start a dependent slice until its declared prerequisite is satisfied; distinguish implementation readiness from accepted-slice status.
- Do not run an implementation agent against operational Git. Only the controller or the development bootstrap script may mutate an authorized disposable fixture.
- Do not rerun already accepted applicable tests solely because a new workflow stage begins.
- Do not claim planned test modules already exist or have passed.

### Parallel opportunities

- S00 and the read-only historical freeze T104 may proceed in parallel after T001–T013; T104 cannot mutate Git or establish SC-019 acceptance.
- S01 and S04 may proceed in parallel after S00 because the adapter and Git core share only the persistence interface.
- Within S06, T024/T025 can proceed after T023; T027/T028 can proceed after T025.
- Within S07, T037/T038 can proceed after T036; T041 can proceed after T038/T039.
- Within S08, T077/T079/T082 can proceed after S07; T084 requires T079–T083 and the fixtures.
- T021 and T022 are separate acceptance tests: synthetic and protected. They cannot substitute for each other. T022 is not delayed by a prior S09 acceptance decision.
- T104, T109, T112, and T113 may be prepared in parallel once their stated prerequisites exist, but no documentation or summary may be used as acceptance evidence.
- Shared replay code remains owned by S08 (`calibration/replay.py`); S10 historical orchestration is serialized after that owner. T104's early opportunity is read-only input discovery and freeze preparation only.

### Parallel examples by story

- **US1**: after S06/S07/S08 are implemented and accepted, T014 and T015 are sequential; T021 and T022 can run in parallel as separate synthetic and protected acceptance tests. Do not start T022 without the actual Terra Low runtime. T022 belongs to the S09 gate but does not require prior S09 acceptance.
- **US2**: after T023, T024 and T025 can proceed in parallel; after T025, T027 and T028 can proceed in parallel; after T036, T037 and T038 can proceed in parallel; T041 waits for T038/T039.
- **US3**: after S01, T051 and T052 are sequential; T058 (pre-dispatch controls) precedes T057 (first inference); T059 is an S03 command-expansion test. Do not claim S01 inference.
- **US4**: after T072, T073 and T074 can proceed in parallel; T075 and T076 remain serial because the gate consumes all negative controls.
- **US5**: after S07, T077, T079, and T082 can proceed in parallel; T084 waits for T079–T083; T086 waits for all calibration controls. T080 waits for T079; T082 does not wait for T080.
- **US6**: T087 and T088 are sequential identity tasks; T089/T090 can proceed in parallel because they touch different owners; T093 waits for all multi-project controls.
- **US7**: after T052, T094 and T097 can proceed in parallel; T095/T096/T098 can proceed in parallel where their owners differ; T099 waits for the governance integration.
- **US8**: T102 and T103 can proceed in parallel after T100; T101 waits for the diagnostics implementation in S08.
- **US1/US4:** do not treat tasks from different stories as permission to mutate `maintenance.py`, `state/repositories.py`, or `workflow/machine.py` concurrently; serialize by owner.

---

## Implementation-Slice Execution Index

This index is the authoritative execution order. A slice is a coherent implementation assignment, not a model session count. Several checklist tasks are normally implemented, tested, and reviewed together.

**Evidence output contract for every slice**: record the actual source identity (ref/SHA/tree), exact commands and working directories, real exit codes, stdout/stderr artifact identities, runtime/installation and process identity where applicable, negative-control results, review findings, applicable Constitution checks, and explicit unexecuted obligations. Evidence is stored through the controller-owned artifact/evidence owners; a task summary, model report, or checked box is not evidence. Independent acceptance must state the slice identifier, task IDs, candidate/source identity, decisive test command/results, and unproven scope.

### S00 — FS2-foundation: minimal durable controller foundation

- **Included tasks**: T001–T013.
- **Prerequisites**: None.
- **Coherent outcome**: An installable, testable Python controller with one SQLite durable owner, incremental schema/migration infrastructure, content-addressed artifacts, operation journal, dispatch-attempt records, session-creation operation records, repository leases, minimal project/run identity, minimum runtime/profile/session identity records needed by foundation tests, a read-only doctor/CLI foundation, and a meaningful foundation gate.
- **Exact S00 schema**: `schema_meta`, `artifact`, `project` (including `created_at`/`updated_at`), `config_snapshot`, `run` (later checkpoint FK deferred), `operation` (including `subject_type=session_create`), `dispatch_attempt` (including `phase`/`execution_outcome`; later `command_manifest_id` and assignment FK added by their owning migrations), `lock_lease`, and minimum `runtime_installation`/`execution_profile`/`agent_session` identity records. No future domain tables are created upfront; later owners add their tables/columns/constraints through the same forward-only migration policy. Foreign-key closure is enforced.
- **Primary owned paths**: `pyproject.toml`, `src/forksync/__init__.py`, `src/forksync/__main__.py`, `src/forksync/cli.py`, `src/forksync/config.py`, `src/forksync/errors.py`, `src/forksync/ids.py`, `src/forksync/state/persistence.py`, `src/forksync/state/db.py`, `src/forksync/state/repositories.py`, `src/forksync/state/journal.py`, `src/forksync/state/artifacts.py`, `src/forksync/state/locks.py`, `tests/unit/test_ids.py`, `tests/unit/test_errors.py`, `tests/unit/test_config.py`, `tests/unit/test_cli.py`, `tests/unit/test_state_db.py`, `tests/unit/test_state_artifacts.py`, `tests/unit/test_state_journal.py`, `tests/unit/test_state_dispatch_attempts.py`, `tests/unit/test_state_locks.py`, `tests/unit/test_state_repositories.py`, `tests/contract/test_foundation_gate.py`, `tests/integration/test_foundation_restart.py`.
- **Architecture owner**: `forksync/state/*` persistence owner, with `config.py`, `errors.py`, `ids.py`, and the minimal CLI.
- **Expected cross-owner changes**: None; this slice defines the interface later owners consume.
- **Requirements**: FR-146–FR-150, FR-195–FR-202, FR-206, FR-212–FR-215, FR-217, FR-220, FR-240; data-model storage model, `schema_meta`, `artifact`, `project`, `config_snapshot`, `run` foundation fields, `operation`, `dispatch_attempt`, `lock_lease`, minimum runtime/profile/session identity.
- **Complete decisive gate**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.unit.test_ids \
    tests.unit.test_errors \
    tests.unit.test_config \
    tests.unit.test_cli \
    tests.unit.test_state_db \
    tests.unit.test_state_artifacts \
    tests.unit.test_state_journal \
    tests.unit.test_state_dispatch_attempts \
    tests.unit.test_state_locks \
    tests.unit.test_state_repositories \
    tests.contract.test_foundation_gate \
    tests.integration.test_foundation_restart -v
  ```
- **Required negative controls**: incompatible newer schema, transaction rollback, missing/corrupt artifact, duplicate active lease, expired/dead-owner lease without reconciliation, dispatch attempt in `potentially_sent` without terminal evidence, ambiguous session creation blocking prompt/command dispatch, active foreign key to an absent parent table.
- **Runtime/historical prerequisites**: None.
- **Independent acceptance scope**: Foundation only. Durable writes/restart reads must use actual temporary SQLite files. No runtime, Git, inference, or historical claim.
- **Reusable evidence**: Schema/version/migration and transaction evidence, artifact-integrity records, dispatch-phase durability records, session-creation operation records, lease primitives, and the persistence interface contract are reusable by every later slice.

### S01 — FS1 non-inference compatibility

- **Included tasks**: T046–T050.
- **Prerequisites**: S00.
- **Coherent outcome**: Independent runtime installation/dependency-closure identity, controlled private loopback startup, authenticated process ownership and bundled-CA attestation, bounded plugin/model/command discovery through controlled isolated startup and trusted source projection, non-inference API compatibility, and concrete remaining compatibility blockers.
- **Primary owned paths**: `src/forksync/runtime/registration.py`, `src/forksync/runtime/identity.py`, `src/forksync/runtime/launch.py`, `src/forksync/runtime/readiness.py`, `src/forksync/runtime/http.py`, `tests/runtime/test_runtime_identity.py`, `tests/runtime/test_runtime_launch.py`, `tests/runtime/test_readiness.py`, `tests/runtime/test_http.py`, `tests/runtime/test_compatibility_gate.py`.
- **Architecture owner**: `forksync/runtime/*` adapter owner; consumes `state/persistence.py`.
- **Expected cross-owner changes**: Uses `state/persistence.py`, `state/repositories.py`, and `config.py`; does not create a temporary production database.
- **Requirements**: FR-108–FR-118, FR-132–FR-134, FR-225–FR-226; SC-007 partial; SC-017 not claimed.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.runtime.test_runtime_identity \
    tests.runtime.test_runtime_launch \
    tests.runtime.test_readiness \
    tests.runtime.test_http \
    tests.runtime.test_compatibility_gate -v
  ```
- **Required negative controls**: missing/invalid/non-bundled attestation, process identity mismatch, candidate-build path registration, missing runtime, wrong version/hash, command registry before plugin readiness, candidate-controlled executable extension loaded merely for discovery, absent `speckit.implement`.
- **Runtime/historical prerequisites**: Approved independent runtime outside maintained repositories. Provider authentication may be observed but is not exercised by inference in S01. If unavailable, report the narrowest compatibility blocker and stop protected work.
- **Independent acceptance scope**: Non-inference compatibility only. S01 must not dispatch prompts or commands and must not claim protected inference. It does not establish full config isolation, session permission enforcement, terminal attribution, provider-route behavior, focus isolation, or the complete FS1 adapter gate.
- **Reusable evidence**: Installation/closure identity, launch/process observations, `/api/info` attestation, readiness distinctions, and bounded non-inference discovery observations.

### S02 — FS1 authorization and sessions

- **Included tasks**: T051–T055, T057, T058, T060, T090, T094, T097, T098.
- **Prerequisites**: S01. The first actual protected inference occurs here, after the applicable trusted-config/executable-isolation, independent identity, attestation, authorization, session-permission, session-creation/dispatch-ordering, and pre-dispatch negative controls are established and exercised.
- **Coherent outcome**: Full configuration-source and executable-extension isolation, pre-dispatch authorization, shell-safe delivery, role-scoped sessions, distinct session-creation operation and durable dispatch attempts, current-attempt terminal attribution, actual identity verification, dispatch recovery, dynamic command discovery, explicit role settings, and the first actual protected inference.
- **Primary owned paths**: `src/forksync/runtime/config_isolation.py`, `src/forksync/runtime/authorization.py`, `src/forksync/runtime/sessions.py`, `src/forksync/runtime/readiness.py`, `src/forksync/runtime/http.py`, `src/forksync/config.py`, `tests/runtime/test_config_isolation.py`, `tests/runtime/test_authorization.py`, `tests/runtime/test_command_safety.py`, `tests/runtime/test_sessions.py`, `tests/runtime/test_terminal_attribution.py`, `tests/runtime/test_actual_inference.py`, `tests/runtime/test_security_controls.py`, `tests/runtime/test_dispatch_recovery.py`, `tests/runtime/test_command_discovery.py`, `tests/runtime/test_command_overrides.py`, `tests/runtime/test_command_fallback.py`.
- **Architecture owner**: `forksync/runtime/*` authorization/session owner; `config.py` for role/profile settings.
- **Expected cross-owner changes**: `state/repositories.py`, `state/journal.py`, `state/persistence.py`, `config.py`; no second runtime or state owner.
- **Requirements**: FR-108–FR-130, FR-136, FR-145–FR-155; SC-005, SC-007, SC-014 partial; N01, N02, P01, P03.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.runtime.test_config_isolation \
    tests.runtime.test_authorization \
    tests.runtime.test_command_safety \
    tests.runtime.test_command_discovery \
    tests.runtime.test_command_overrides \
    tests.runtime.test_command_fallback \
    tests.runtime.test_sessions \
    tests.runtime.test_terminal_attribution \
    tests.runtime.test_security_controls \
    tests.runtime.test_dispatch_recovery \
    tests.runtime.test_actual_inference \
    tests.unit.test_role_profiles -v
  ```
- **Required negative controls**: unauthorized global/project source, proxy/TLS/runtime-injection override, candidate command/template override, unknown callback, unsafe shell argument, credential leakage, planning/review edit/shell/Git attempt, `potentially_sent` without terminal evidence, ambiguous session creation blocking dispatch, old idle output for a new attempt, unknown command admission, unauthorized profile/command/template/agent/model/variant/permission pre-dispatch denial, ambient system-added CA trust rejection.
- **Runtime/historical prerequisites**: Approved independent runtime, authorized provider authentication, actual Terra Low identity for protected assertions. T058 pre-dispatch controls are exercised before T057 first inference. If unavailable, protected assertions remain HOLD; synthetic session/dispatch controls may still run.
- **Independent acceptance scope**: Authorization/session adapter controls and the first protected inference. It does not require the FS3 acceptance engine or FS4 workflow. S03 completes focus, command expansion, provider-route acceptance, continuation, and the FS1 gate.
- **Reusable evidence**: Config-source inventory, authorization matrix, command manifest, session/dispatch records, actual identity observations, and recovery classifications.

### S03 — FS1 focus, command expansion, and adapter gate

- **Included tasks**: T056, T059, T061, T100, T102, T103.
- **Prerequisites**: S02.
- **Coherent outcome**: Implementation-focus positive/negative isolation, registered-command expansion controls, and the complete FS1 adapter acceptance gate covering the 24 required adapter-level controls.
- **Primary owned paths**: `src/forksync/runtime/focus.py`, `src/forksync/runtime/sessions.py`, `tests/runtime/test_focus.py`, `tests/runtime/test_command_expansion.py`, `tests/runtime/test_fs1_adapter_gate.py`, `tests/runtime/test_focus_isolation.py`, `tests/runtime/test_focus_incompatible.py`, `tests/runtime/test_focus_negative_controls.py`.
- **Architecture owner**: `runtime/focus.py` and the adapter gate; `runtime/authorization.py` for command overrides.
- **Expected cross-owner changes**: `runtime/authorization.py`, `state/repositories.py`; no new focus framework.
- **Requirements**: FR-079–FR-090, FR-118–FR-119, FR-126, FR-128–FR-129, FR-225–FR-226; SC-012, SC-014, SC-017 partial; N05.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.runtime.test_focus \
    tests.runtime.test_command_expansion \
    tests.runtime.test_focus_isolation \
    tests.runtime.test_focus_incompatible \
    tests.runtime.test_focus_negative_controls \
    tests.runtime.test_fs1_adapter_gate -v
  ```
- **Required negative controls**: focus leakage into planning/review/disabled profile/global home, command-template agent override, slash-prefixed prompt treated as command, argument-originated shell sentinel, unsafe template, provider-route positive/negative failure, ambient system-added CA trust.
- **Runtime/historical prerequisites**: Approved independent runtime and actual Terra Low identity for the protected portions. Use inert controlled route-test infrastructure; do not install a test CA into the operator's ordinary trust environment or intercept real credentials. FS1 gate HOLD if an essential adapter control cannot be established.
- **Independent acceptance scope**: Complete FS1 adapter foundation. It does not require complete FS3 validation-feedback-to-slice acceptance or complete FS4 SC-017.
- **Reusable evidence**: Focus isolation records, command-expansion positive/negative evidence, adapter-gate evidence bundle, and any explicit unproven lanes.

### S04 — FS2-Git core: project identity and controlled integration

- **Included tasks**: T062–T069, T087, T088, T092.
- **Prerequisites**: S00.
- **Coherent outcome**: Stable project identity and move verification, immutable config snapshots (including FR-205 project-specific contract/validation/workflow/runtime/role settings), target pinning, topology preflight, controlled Git execution, genuine rebase, conflict/draft capture, controller-owned staging/continue/commit, project data isolation, and committed candidate identity. Synthetic tests may construct explicitly scoped fixture F0 records; production initial acceptance is S07.
- **Primary owned paths**: `src/forksync/projects.py`, `src/forksync/config.py`, `src/forksync/gitops/topology.py`, `src/forksync/gitops/transaction.py`, `src/forksync/gitops/draft.py`, `src/forksync/state/journal.py`, `tests/unit/test_projects.py`, `tests/unit/test_config_snapshots.py`, `tests/integration/test_target_pin.py`, `tests/integration/test_git_topology.py`, `tests/integration/test_git_transaction.py`, `tests/integration/test_git_rebase.py`, `tests/integration/test_git_conflict.py`, `tests/integration/test_git_commit.py`, `tests/integration/test_project_isolation.py`, `tests/integration/test_project_move.py`, `tests/integration/test_project_data_isolation.py`.
- **Architecture owner**: `forksync/projects.py` and `forksync/gitops/*`; `state/journal.py` for intent.
- **Expected cross-owner changes**: `state/repositories.py`, `state/persistence.py`, `cli.py`; no second Git executor.
- **Requirements**: FR-006, FR-008, FR-042, FR-156–FR-169, FR-195–FR-200, FR-203, FR-205, FR-207, FR-210; SC-009 partial.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.unit.test_projects \
    tests.unit.test_config_snapshots \
    tests.integration.test_target_pin \
    tests.integration.test_git_topology \
    tests.integration.test_git_transaction \
    tests.integration.test_git_rebase \
    tests.integration.test_git_conflict \
    tests.integration.test_git_commit \
    tests.integration.test_project_isolation \
    tests.integration.test_project_move \
    tests.integration.test_project_data_isolation -v
  ```
- **Required negative controls**: `HEAD != F0` for ordinary migration, dirty tree, alias/concurrent run, project move mismatch, moving target, unsupported topology, uncontrolled hooks/config/drivers, unexpected branch/ref change, draft changed unexpectedly, fabricated accepted F0 in a production path.
- **Runtime/historical prerequisites**: None; disposable synthetic Git repositories only.
- **Independent acceptance scope**: Project identity and Git core. It does not claim promotion/recovery acceptance or FS3 semantic acceptance.
- **Reusable evidence**: Repository fingerprints, topology preflight results, rebase/conflict draft identities, committed candidate tree identities, and controlled-Git policy records.

### S05 — FS2-Git promotion and recovery

- **Included tasks**: T070–T076, T089.
- **Prerequisites**: S04; T070's eligibility input is a fixture in S05 tests. The real FS3 eligibility predicate is supplied by S07 T042 after S05 exists. Production initial-checkpoint onboarding is S07, not S05.
- **Coherent outcome**: Generic eligibility → intent → checkpoint ref → observed ref → SQLite commit → accepted; ref/DB reconciliation, initial-acceptance discriminator support without a fabricated parent, rollback, lease/child-process safety, CLI lifecycle, crash matrix, alias-safe exclusive ownership, and no publication of unaccepted candidates.
- **Primary owned paths**: `src/forksync/state/promotion.py`, `src/forksync/gitops/checkpoint.py`, `src/forksync/gitops/recovery.py`, `src/forksync/state/locks.py`, `src/forksync/cli.py`, `tests/unit/test_promotion_eligibility.py`, `tests/integration/test_promotion.py`, `tests/integration/test_git_recovery.py`, `tests/integration/test_leases.py`, `tests/integration/test_cli_lifecycle.py`, `tests/integration/test_git_negative_controls.py`, `tests/integration/test_fs2_git_gate.py`, `tests/integration/test_alias_lease.py`.
- **Architecture owner**: `state/promotion.py` and `gitops/checkpoint.py`/`recovery.py`; `state/locks.py`; CLI lifecycle.
- **Expected cross-owner changes**: `state/repositories.py`, `validation/acceptance.py` (narrow input only), `workflow/machine.py`.
- **Requirements**: FR-009, FR-156–FR-174; SC-006, SC-009 partial; P05.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.unit.test_promotion_eligibility \
    tests.integration.test_promotion \
    tests.integration.test_git_recovery \
    tests.integration.test_leases \
    tests.integration.test_cli_lifecycle \
    tests.integration.test_git_negative_controls \
    tests.integration.test_alias_lease \
    tests.integration.test_fs2_git_gate -v
  ```
- **Required negative controls**: HEAD mismatch, dirty tree, ref created/DB missing, DB checkpoint/ref missing, interrupted rebase/continue/abort/commit, interrupted initial promotion without a parent, old child alive after controller death, stale lease, unexpected ref change, rollback losing unknown work, publication attempt, ordinary candidate without accepted base, initial checkpoint with fabricated parent.
- **Runtime/historical prerequisites**: None; synthetic fixtures only.
- **Independent acceptance scope**: Git transaction, promotion, and recovery. The eligibility input may be a fixture until S07 supplies the real predicate; this slice must not invent the FS3 predicate.
- **Reusable evidence**: Promotion intent/observation records, crash classifications, lease/child-process observations, rollback provenance, and checkpoint ref/DB reconciliation records.

### S06 — FS3 preparation: evidence, planning, and assignments

- **Included tasks**: T023–T035.
- **Prerequisites**: S00 for persistence, S02 for bounded planning dispatch, S04 for draft/conflict identity. S06 does not require S05.
- **Coherent outcome**: Deterministic impact/evidence collection, contract/keeper import (including initial onboarding with provenance-limited evidence import), applicability/reuse, proportionate minimal-sufficient or expanded preparation, bounded structured planning where necessary, material feasibility, exact source extraction, self-contained prompt assembly, first-edit applicability, mechanical patches, conflict assignments, and assignment versions.
- **Primary owned paths**: `src/forksync/evidence/collector.py`, `src/forksync/evidence/store.py`, `src/forksync/evidence/applicability.py`, `src/forksync/assignment/planner.py`, `src/forksync/assignment/proposal.py`, `src/forksync/assignment/feasibility.py`, `src/forksync/assignment/extract.py`, `src/forksync/assignment/prompt.py`, `tests/unit/test_contract_import.py`, `tests/unit/test_evidence_collector.py`, `tests/unit/test_evidence_store.py`, `tests/unit/test_evidence_applicability.py`, `tests/unit/test_assignment_planner.py`, `tests/unit/test_assignment_proposal.py`, `tests/unit/test_assignment_feasibility.py`, `tests/unit/test_assignment_extract.py`, `tests/unit/test_assignment_prompt.py`, `tests/unit/test_assignment_versions.py`, `tests/integration/test_evidence_reuse.py`, `tests/integration/test_mechanical_patch.py`, `tests/integration/test_conflict_draft_assignment.py`, `tests/integration/test_evidence_negative_controls.py`, `tests/integration/test_proposal_rejection.py`.
- **Architecture owner**: `forksync/evidence/*` and `forksync/assignment/*`; consumes draft/candidate identity from S04.
- **Expected cross-owner changes**: `runtime/sessions.py` for bounded planning dispatch; `gitops/draft.py` for draft identity; `state/repositories.py` for assignment records.
- **Requirements**: FR-039–FR-067, FR-081, SC-011, SC-013, SC-015; CL06; R01; P03, P04, P06.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.unit.test_contract_import \
    tests.unit.test_evidence_collector \
    tests.unit.test_evidence_store \
    tests.unit.test_evidence_applicability \
    tests.unit.test_assignment_planner \
    tests.unit.test_assignment_proposal \
    tests.unit.test_assignment_feasibility \
    tests.unit.test_assignment_extract \
    tests.unit.test_assignment_prompt \
    tests.unit.test_assignment_versions \
    tests.integration.test_evidence_reuse \
    tests.integration.test_mechanical_patch \
    tests.integration.test_conflict_draft_assignment \
    tests.integration.test_evidence_negative_controls \
    tests.integration.test_proposal_rejection -v
  ```
- **Required negative controls**: stale range/hash, path outside scope, unknown evidence/keeper, missing dependency, structurally valid but materially incorrect proposal, fake comment/whitespace-only first edit, missing decisive negative assertion, conflict assignment without a final tree, changed premises reused, short prompt missing a necessary invariant/negative assertion, elaborate workflow credited solely for more stages, redundant discovery despite sufficient evidence.
- **Runtime/historical prerequisites**: Bounded planning dispatch requires the S02 adapter; no actual Terra Low result is claimed by this slice.
- **Independent acceptance scope**: Preparation only. A well-formed proposal is not semantic acceptance; no production workflow is claimed fully autonomous.
- **Reusable evidence**: Evidence manifests, applicability closures, proposal/feasibility records, assignment versions, inlined prompts, first-edit preconditions, and mechanical-patch records.

### S07 — FS3 execution, validation, review, acceptance

- **Included tasks**: T036–T045, T096.
- **Prerequisites**: S03 adapter, S05 promotion interface, S06 preparation. S04 is transitively required through S05/S06.
- **Coherent outcome**: Execute a prepared assignment, enforce substantive first edit, support bounded local investigation, run controller-mediated validation, return real feedback, continue the same logical assignment, complete planned work, create a committed candidate, run approved revision-appropriate validation, preserve keepers/negative controls, obtain fresh independent review, repair findings, close HOLD, produce acceptance eligibility, and perform production initial-checkpoint onboarding before ordinary migration.
- **Primary owned paths**: `src/forksync/validation/policy.py`, `src/forksync/validation/runner.py`, `src/forksync/validation/feedback.py`, `src/forksync/validation/keepers.py`, `src/forksync/validation/review.py`, `src/forksync/validation/acceptance.py`, `src/forksync/workflow/repair.py`, `tests/unit/test_validation_policy.py`, `tests/unit/test_validation_runner.py`, `tests/unit/test_validation_keepers.py`, `tests/unit/test_validation_review.py`, `tests/unit/test_validation_acceptance.py`, `tests/integration/test_assignment_execution.py`, `tests/integration/test_validation_feedback.py`, `tests/integration/test_hold_closure.py`, `tests/integration/test_semantic_adaptation_fixture.py`, `tests/integration/test_fs3_acceptance_gate.py`.
- **Architecture owner**: `forksync/validation/*` and `workflow/repair.py`; consumes adapter/session and Git candidate/promotion owners.
- **Expected cross-owner changes**: `assignment/planner.py`, `runtime/sessions.py`, `state/repositories.py`, `state/promotion.py`, `gitops/transaction.py` (commit only via controller), `workflow/machine.py`.
- **Requirements**: FR-068–FR-078, FR-135, FR-158, FR-165, FR-175–FR-194; SC-002, SC-003, SC-004, SC-011, SC-018; R01; N03, N05.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.unit.test_validation_policy \
    tests.unit.test_validation_runner \
    tests.unit.test_validation_keepers \
    tests.unit.test_validation_review \
    tests.unit.test_validation_acceptance \
    tests.integration.test_assignment_execution \
    tests.integration.test_local_investigation \
    tests.integration.test_validation_feedback \
    tests.integration.test_hold_closure \
    tests.integration.test_semantic_adaptation_fixture \
    tests.integration.test_initial_checkpoint_onboarding \
    tests.integration.test_fs3_acceptance_gate \
    tests.runtime.test_review_session -v
  ```
- **Required negative controls**: green aggregate hiding a removed keeper, zero selected tests, weakened negative assertion, relocated test without semantic mapping, candidate-controlled acceptance config, unexpected candidate change, draft validation presented as final, reviewer PASS alone, inconclusive review, unresolved finding, ambiguous runtime/Git operation, insufficient evidence misclassified as overload, routine architecture/test adaptation incorrectly requiring human approval, interrupted initial promotion, initial checkpoint with fabricated parent, ordinary candidate without accepted base, operational rebase before initial acceptance.
- **Runtime/historical prerequisites**: S02/S03 adapter for real assignment execution and review sessions. If the adapter is incompatible, S07 protected execution is HOLD; synthetic validation/review controls may still run.
- **Independent acceptance scope**: Complete FS3 semantic implementation/acceptance using the FS1 adapter. It does not require the complete FS4 autonomous workflow or historical replay.
- **Reusable evidence**: Validation definitions/runs, keeper-preservation evidence, feedback/continuation records, review findings, HOLD closure records, acceptance eligibility bundles, and committed candidate bindings.

### S08 — FS4 calibration and diagnostics

- **Included tasks**: T077–T086, T101.
- **Prerequisites**: S07 accepted outcomes and S02 actual execution identity.
- **Coherent outcome**: Stable capability profiles with preparation-policy identity, actual-identity measurement admission, separate batch/slice budgets, target-aware bounded two-stage lookahead, hold/grow/reduce policy with route recalculation, failure classification, coordination-cost diagnostics, calibration transfer, controlled replay, hard-limit reporting, and focus-specific diagnostics.
- **Primary owned paths**: `src/forksync/calibration/profiles.py`, `src/forksync/calibration/adaptation.py`, `src/forksync/calibration/replay.py`, `src/forksync/evidence/collector.py` (coarse lookahead only), `src/forksync/maintenance.py` (lookahead interface only), `tests/unit/test_calibration_profiles.py`, `tests/unit/test_measurement_identity.py`, `tests/unit/test_calibration_budgets.py`, `tests/unit/test_calibration_adaptation.py`, `tests/unit/test_failure_classification.py`, `tests/unit/test_execution_diagnostics.py`, `tests/unit/test_calibration_transfer.py`, `tests/unit/test_calibration_replay.py`, `tests/unit/test_hard_limits.py`, `tests/unit/test_focus_diagnostics.py`, `tests/integration/test_target_lookahead.py`, `tests/integration/test_calibration_replay_fixtures.py`, `tests/integration/test_sc008_calibration.py`.
- **Architecture owner**: `forksync/calibration/*`; consumes acceptance outcomes and actual execution identity.
- **Expected cross-owner changes**: `workflow/outcomes.py`, `runtime/focus.py`, `state/repositories.py`, `config.py`, `evidence/collector.py` (coarse lookahead only), `maintenance.py` (lookahead interface only). Serialize shared-file edits with S09; S09 depends on S08.
- **Requirements**: FR-019–FR-038, FR-091–FR-095; SC-008; N04; R01; CL01, CL02; P08.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.unit.test_calibration_profiles \
    tests.unit.test_measurement_identity \
    tests.unit.test_calibration_budgets \
    tests.unit.test_calibration_adaptation \
    tests.unit.test_failure_classification \
    tests.unit.test_execution_diagnostics \
    tests.unit.test_calibration_transfer \
    tests.unit.test_calibration_replay \
    tests.unit.test_hard_limits \
    tests.unit.test_focus_diagnostics \
    tests.integration.test_target_lookahead \
    tests.integration.test_calibration_replay_fixtures \
    tests.integration.test_sc008_calibration -v
  ```
- **Required negative controls**: infrastructure failure or slow first edit reduces capability, fixed commit/token count treated as capability, incompatible transfer recorded as direct measurement, PID/restart invalidates profile, preparation-policy identities silently mixed, unmeasurable hard limit advertised as effective, focus diagnostics auto-shrink budget, superseded intermediate architecture adapted merely because reachable, per-commit model call/trial migration, lookahead cost omitted, short prompt accepted without invariant.
- **Runtime/historical prerequisites**: Actual identity evidence from S02/S07 for direct measurement; synthetic fixtures are acceptable for the controlled replay. No historical acceptance.
- **Independent acceptance scope**: SC-008 controlled calibration. It does not establish SC-017 or SC-019.
- **Reusable evidence**: Capability profiles, measurements, diagnostics, transfer records, replay fixtures/baseline, and failure classifications.

### S09 — FS4 workflow and full synthetic/protected integration

- **Included tasks**: T014–T022, T091, T093, T095, T099.
- **Prerequisites**: S08 and the applicable earlier accepted foundations; S04–S07 are transitively required. S09 SC-017 additionally requires S01–S03 and actual runtime/Terra Low.
- **Coherent outcome**: One controller-owned maintenance workflow that uses target-aware interval selection, prepares/executes/validates/reviews/repairs/accepts work, evaluates gates, reports actionable state, supports multi-project operation, and demonstrates SC-001 synthetic and SC-017 protected workflows. T022 is part of the S09 gate and does not depend on prior S09 acceptance.
- **Primary owned paths**: `src/forksync/maintenance.py`, `src/forksync/workflow/machine.py`, `src/forksync/workflow/outcomes.py`, `src/forksync/workflow/repair.py`, `src/forksync/cli.py`, `src/forksync/config.py`, `src/forksync/evidence/collector.py`, `tests/unit/test_maintenance_selection.py`, `tests/unit/test_workflow_machine.py`, `tests/unit/test_workflow_outcomes.py`, `tests/unit/test_workflow_guards.py`, `tests/unit/test_gate_policy.py`, `tests/unit/test_spec_kit_gates.py`, `tests/integration/test_decomposition.py`, `tests/integration/test_cli_operational.py`, `tests/integration/test_upstream_equivalence.py`, `tests/integration/test_sc001_end_to_end.py`, `tests/integration/test_status_recovery.py`, `tests/integration/test_multi_project.py`, `tests/integration/test_spec_kit_governance.py`, `tests/runtime/test_sc017_protected_workflow.py`.
- **Architecture owner**: `forksync/workflow/machine.py` as the single orchestration owner; `maintenance.py` and CLI integration.
- **Expected cross-owner changes**: all owners; no second orchestration engine.
- **Requirements**: FR-001–FR-018, FR-138–FR-144, FR-195–FR-211, FR-233–FR-237; SC-001, SC-009, SC-016, SC-017.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.unit.test_maintenance_selection \
    tests.unit.test_workflow_machine \
    tests.unit.test_workflow_outcomes \
    tests.unit.test_workflow_guards \
    tests.unit.test_gate_policy \
    tests.unit.test_spec_kit_gates \
    tests.integration.test_decomposition \
    tests.integration.test_cli_operational \
    tests.integration.test_upstream_equivalence \
    tests.integration.test_status_recovery \
    tests.integration.test_multi_project \
    tests.integration.test_spec_kit_governance \
    tests.integration.test_sc001_end_to_end -v
  PYTHONPATH=src python -m unittest tests.runtime.test_sc017_protected_workflow -v
  ```
- **Required negative controls**: moving target, non-coherent interval, oversized indivisible transition, repeated failed assignment without new evidence, routine human confirmation, gate waiver without authorization, stronger-model fallback, synthetic PASS substituted for SC-017, multi-project leakage, target-lookahead shortcut that violates mandatory behavior, operational rebase before initial acceptance.
- **Runtime/historical prerequisites**: SC-001 is synthetic only. SC-017 requires the approved protected runtime, actual Terra Low identity, and complete model-based roles; unavailable prerequisites => HOLD, not substitution. Historical SC-019 is not in this slice.
- **Independent acceptance scope**: Complete FS4 autonomous workflow synthetic and protected acceptance. It does not establish SC-019 historical advancement.
- **Reusable evidence**: Workflow transitions, batch/slice decisions, gate results, SC-001 evidence, SC-017 protected evidence, multi-project isolation, and actionable status records.

### S10 — Historical benchmark freeze, replay, and independent acceptance

- **Included tasks**: T104–T108.
- **Prerequisites**: S09 for protected execution; S08 replay owner for shared replay code; T104 read-only freeze preparation may run after S00 in parallel, but historical execution/acceptance waits for S09, an authorized dedicated historical checkout, and all historical inputs.
- **Coherent outcome**: A frozen, reproducible historical interval; an explicitly approved applicable contract/keeper set; revision-appropriate validation; verified authorized dedicated historical checkout; actual protected Terra Low execution with controller-owned replay mutations only; independently accepted upstream advancement; measured human intervention and engineering cost. If prerequisites are unavailable, SC-019 remains HOLD.
- **Primary owned paths**: `src/forksync/calibration/replay.py`, `src/forksync/evidence/collector.py`, `src/forksync/validation/policy.py`, `src/forksync/maintenance.py`, `tests/historical/test_historical_freeze.py`, `tests/historical/test_historical_checkout.py`, `tests/historical/test_historical_contract_activation.py`, `tests/historical/test_historical_validation_mapping.py`, `tests/historical/test_historical_replay.py`, `tests/historical/test_historical_acceptance.py`.
- **Architecture owner**: `calibration/replay.py` orchestration; `evidence/collector.py` and `validation/policy.py`; no new workflow engine.
- **Expected cross-owner changes**: validation, evidence, workflow, calibration, runtime; read-only Git evidence for discovery and controller-owned mutations only on the verified authorized dedicated historical checkout.
- **Requirements**: FR-181, FR-228–FR-239; SC-010, SC-019; P07; CL03.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.historical.test_historical_freeze \
    tests.historical.test_historical_checkout \
    tests.historical.test_historical_contract_activation \
    tests.historical.test_historical_validation_mapping \
    tests.historical.test_historical_replay \
    tests.historical.test_historical_acceptance -v
  ```
- **Required negative controls**: implementation-slice label treated as interval, extended target used as mandatory endpoint, TLS-only keepers declaring full fork acceptance, final feature 016 test paths assumed at the historical checkpoint, synthetic PASS, unaccepted candidate, documentation-only interval, failed attempt reported as success, active development checkout used as destructive fixture, automatic worktree creation, read-only discovery treated as mutation authority, honest HOLD reported as PASS.
- **Runtime/historical prerequisites**: Exact reachable consecutive interval, accepted starting upstream/fork pair, bounded benchmark endpoint, complete approved contract/keepers, revision-appropriate executable validation, an explicitly authorized dedicated historical checkout, and actual protected Terra Low execution. If unavailable, SC-019 remains HOLD and does not block S00–S09 or S11 implementation/reporting.
- **Independent acceptance scope**: Layer C historical advancement only after Layers A/B evidence exists. It does not mark the current unfinished OpenCode migration accepted.
- **Reusable evidence**: Frozen interval/start/endpoint identities, authorized-checkout verification, contract/keeper activation, revision-appropriate validation definitions, protected replay evidence, independent acceptance, human-intervention/cost measurements, and explicit unproven obligations.

### S11 — Documentation, final Convergence, and acceptance claims

- **Included tasks**: T109–T115.
- **Prerequisites**: S09 and applicable accepted evidence for implementation/reporting; final Convergence additionally requires all mandatory evidence including S10/SC-019. No task may claim acceptance from checked boxes. Documentation/reporting work may proceed while historical acceptance is pending; final Convergence must report HOLD rather than PASS.
- **Coherent outcome**: Operator documentation, architecture/security boundary, maintenance policy, acceptance matrix, quickstart validation, project-independence audit, bootstrap-retirement check, final Convergence report capable of HOLD, and honest unproven-obligation reporting.
- **Primary owned paths**: `docs/operator-guide.md`, `docs/architecture.md`, `docs/security-boundary.md`, `docs/maintenance-policy.md`, `docs/acceptance-matrix.md`, `src/forksync/workflow/convergence.py`, `tests/integration/test_final_convergence.py`, `tests/integration/test_quickstart.py`, `tests/integration/test_bootstrap_retirement.py`, `tests/unit/test_project_independence.py`, `tests/unit/test_acceptance_matrix.py`, `tests/unit/test_acceptance_claims.py`.
- **Architecture owner**: documentation owners and `workflow/convergence.py`; no new acceptance authority.
- **Expected cross-owner changes**: All; documentation must match actual evidence.
- **Requirements**: FR-172, FR-173, FR-189, FR-213, FR-214, FR-220, FR-222–FR-224, FR-235, FR-236, FR-238, FR-240; SC-018, SC-019, SC-020; CL05.
- **Decisive tests**:
  ```sh
  PYTHONPATH=src python -m unittest \
    tests.integration.test_final_convergence \
    tests.integration.test_quickstart \
    tests.integration.test_bootstrap_retirement \
    tests.unit.test_project_independence \
    tests.unit.test_acceptance_matrix \
    tests.unit.test_acceptance_claims -v
  ```
- **Required negative controls**: checked tasks treated as acceptance, model report treated as evidence, unproven historical/protected claim, final Convergence PASS while SC-019 is HOLD, hardcoded project architecture, permanent bootstrap dependency, secrets in docs/output.
- **Runtime/historical prerequisites**: None beyond the accepted evidence; unavailable mandatory evidence remains explicitly unproven.
- **Independent acceptance scope**: Final development Convergence and documentation. It does not publish or deploy checkpoints. It must report HOLD and withhold PASS while mandatory SC-019 or any other mandatory evidence remains unresolved.
- **Reusable evidence**: Final acceptance matrix, convergence report, quickstart results, independence audit, and bootstrap-retirement evidence.

---

## Requirement, Success-Criterion, and Governance Coverage

### Data-model field coverage

`data-model.md` remains the sole canonical definition of every field constraint. T005 owns the S00 foundation tables, primary/foreign keys, timestamps, enum value sets, and migration infrastructure; later slices add their own domain tables/columns/constraints through the same forward-only migration policy. The following task citations resolve each behaviorally constrained field to its actual implementing/exercising owner; a field added by a later migration cites that owner rather than T005.

| Entity | Fields cited to implementing tasks | Implementing task(s) |
| --- | --- | --- |
| `project` | `project.project_id`, `project.human_id`, `project.active_config_id`, `project.status`, `project.created_at`, `project.updated_at` | T005 (foundation table incl. timestamps), T011, T062, T087 |
| `repository_identity` | `repository_identity.repository_id`, `repository_identity.project_id`, `repository_identity.root_commit`, `repository_identity.remote_fingerprint`, `repository_identity.object_format`, `repository_identity.first_seen_path`, `repository_identity.current_path`, `repository_identity.fingerprint_json`, `repository_identity.verified_at` | T062 (S04 migration) |
| `project_path` | `project_path.project_path_id`, `project_path.project_id`, `project_path.path`, `project_path.canonical_path`, `project_path.is_primary`, `project_path.last_verified_at`, `project_path.status` | T062, T088 |
| `config_snapshot` | `config_snapshot.config_id`, `config_snapshot.scope`, `config_snapshot.project_id`, `config_snapshot.version`, `config_snapshot.content_hash`, `config_snapshot.artifact_id`, `config_snapshot.redacted_json`, `config_snapshot.created_at` | T005 (foundation table), T004, T063, T092 |
| `runtime_installation` | `runtime_installation.runtime_id`, `runtime_installation.installation_path`, `runtime_installation.realpath`, `runtime_installation.sha256`, `runtime_installation.version`, `runtime_installation.dependency_closure_hash`, `runtime_installation.source`, `runtime_installation.owner_uid`, `runtime_installation.registered_at`, `runtime_installation.status` | T005 (minimum identity record), T046 (S01 fields/behavior), T050 |
| `runtime_process_observation` | `runtime_process_observation.observation_id`, `runtime_process_observation.runtime_id`, `runtime_process_observation.run_id`, `runtime_process_observation.pid`, `runtime_process_observation.owner_uid`, `runtime_process_observation.process_start`, `runtime_process_observation.executable_realpath`, `runtime_process_observation.bound_address`, `runtime_process_observation.tls_ca_mode`, `runtime_process_observation.observed_at`, `runtime_process_observation.result`, `runtime_process_observation.evidence_artifact_id` | T047 (S01 migration), T058 |
| `trust_observation` | `trust_observation.observation_id`, `trust_observation.runtime_id`, `trust_observation.process_observation_id`, `trust_observation.run_id`, `trust_observation.kind`, `trust_observation.expected`, `trust_observation.observed`, `trust_observation.result`, `trust_observation.evidence_artifact_id`, `trust_observation.created_at` | T049 (S01 migration), T051 (S02 fields), T058 |
| `execution_profile` | `execution_profile.execution_profile_id`, `execution_profile.runtime_id`, `execution_profile.provider`, `execution_profile.model`, `execution_profile.variant`, `execution_profile.agent`, `execution_profile.focus`, `execution_profile.preparation_policy`, `execution_profile.role_agents_json`, `execution_profile.command_allowlist_json`, `execution_profile.config_manifest_hash`, `execution_profile.limits_json`, `execution_profile.status` | T005 (minimum identity record), T052 (S02 fields/behavior incl. preparation policy), T090 |
| `command_manifest` | `command_manifest.command_manifest_id`, `command_manifest.runtime_id`, `command_manifest.execution_profile_id`, `command_manifest.name`, `command_manifest.registration_source`, `command_manifest.plugin_id`, `command_manifest.source_path`, `command_manifest.source_hash`, `command_manifest.template_hash`, `command_manifest.has_shell_expression`, `command_manifest.callback_authorized`, `command_manifest.configured_agent`, `command_manifest.configured_model`, `command_manifest.configured_variant`, `command_manifest.allowed_roles_json`, `command_manifest.argument_policy`, `command_manifest.status` | T048 (S01 discovery manifest), T052 (S02 authorization fields/behavior), T053, T097 |
| `lock_lease` | `lock_lease.lease_id`, `lock_lease.resource_key`, `lock_lease.project_id`, `lock_lease.run_id`, `lock_lease.owner_pid`, `lock_lease.owner_start`, `lock_lease.child_observations_json`, `lock_lease.acquired_at`, `lock_lease.expires_at`, `lock_lease.reconciled_at`, `lock_lease.status` | T010, T073, T089 |
| `run` | `run.run_id`, `run.project_id`, `run.target_requested`, `run.target_pin`, `run.start_checkpoint_id`, `run.status`, `run.phase`, `run.budget_snapshot_json`, `run.config_id`, `run.created_at`, `run.ended_at`, `run.escalation_reason` | T005/T011 (foundation fields), T015, T054, T063, T064; `run.start_checkpoint_id` FK added by T064 (S04 migration), exercised by T065 |
| `batch` | `batch.batch_id`, `batch.run_id`, `batch.start_upstream`, `batch.end_upstream`, `batch.candidate_id`, `batch.status`, `batch.features_json`, `batch.budget_snapshot_json`, `batch.created_at` | T064 (S04 storage), T014 (S09 behavior), T079 |
| `slice` | `slice.slice_id`, `slice.batch_id`, `slice.draft_state_id`, `slice.candidate_id`, `slice.active_assignment_id`, `slice.ordinal`, `slice.kind`, `slice.status`, `slice.outcome`, `slice.created_at` | T031 (S06 storage), T017 |
| `draft_state` | `draft_state.draft_id`, `draft_state.run_id`, `draft_state.batch_id`, `draft_state.slice_id`, `draft_state.kind`, `draft_state.base_checkpoint_id`, `draft_state.head_sha`, `draft_state.branch`, `draft_state.rebase_state`, `draft_state.conflict_paths_json`, `draft_state.index_state_json`, `draft_state.worktree_manifest_artifact_id`, `draft_state.status`, `draft_state.superseded_by`, `draft_state.created_at` | T033, T068 |
| `candidate` | `candidate.candidate_id`, `candidate.run_id`, `candidate.batch_id`, `candidate.acceptance_kind`, `candidate.base_checkpoint_id`, `candidate.draft_id`, `candidate.head_sha`, `candidate.tree_sha`, `candidate.branch`, `candidate.status`, `candidate.untracked_manifest_json`, `candidate.created_at` | T067, T069 (S04 migration/behavior), T071 (promotion discriminator), T042, T045 (initial acceptance) |
| `assignment` | `assignment.assignment_id`, `assignment.slice_id`, `assignment.active_version`, `assignment.status`, `assignment.created_at`, `assignment.updated_at` | T031 |
| `assignment_version` | `assignment_version.assignment_id`, `assignment_version.version`, `assignment_version.planning_dispatch_attempt_id`, `assignment_version.draft_state_id`, `assignment_version.candidate_id`, `assignment_version.manifest_json`, `assignment_version.prompt_artifact_id`, `assignment_version.evidence_manifest_id`, `assignment_version.first_edit_artifact_id`, `assignment_version.status`, `assignment_version.created_at`, `assignment_version.accepted_at`, `assignment_version.superseded_by` | T029–T031, T033 |
| `assignment_turn` | `assignment_turn.turn_id`, `assignment_turn.assignment_id`, `assignment_turn.version`, `assignment_turn.session_id`, `assignment_turn.dispatch_attempt_id`, `assignment_turn.turn_index`, `assignment_turn.kind`, `assignment_turn.prompt_artifact_id`, `assignment_turn.response_artifact_id`, `assignment_turn.status`, `assignment_turn.started_at`, `assignment_turn.ended_at` | T031, T040, T055 |
| `validation_request` | `validation_request.request_id`, `validation_request.assignment_id`, `validation_request.version`, `validation_request.turn_id`, `validation_request.validation_definition_id`, `validation_request.target_kind`, `validation_request.target_id`, `validation_request.status`, `validation_request.result_validation_id`, `validation_request.created_at` | T038, T040 |
| `evidence` | `evidence.evidence_id`, `evidence.project_id`, `evidence.run_id`, `evidence.kind`, `evidence.source_kind`, `evidence.source_sha`, `evidence.draft_state_id`, `evidence.path`, `evidence.line_start`, `evidence.line_end`, `evidence.content_hash`, `evidence.artifact_id`, `evidence.provenance`, `evidence.applicability_json`, `evidence.status`, `evidence.created_at` | T024–T026, T092 |
| `evidence_scope` | `evidence_scope.evidence_id`, `evidence_scope.scope_type`, `evidence_scope.scope_value` | T024 |
| `evidence_dependency` | `evidence_dependency.evidence_id`, `evidence_dependency.depends_on_evidence_id`, `evidence_dependency.reason` | T024, T026 |
| `proposal` | `proposal.proposal_id`, `proposal.run_id`, `proposal.batch_id`, `proposal.session_id`, `proposal.dispatch_attempt_id`, `proposal.schema_version`, `proposal.proposal_json`, `proposal.validation_result`, `proposal.created_at` | T027, T028 |
| `agent_session` | `agent_session.session_id`, `agent_session.run_id`, `agent_session.assignment_id`, `agent_session.assignment_version`, `agent_session.parent_session_id`, `agent_session.delegation_kind`, `agent_session.role`, `agent_session.execution_profile_id`, `agent_session.runtime_id`, `agent_session.requested_provider`, `agent_session.requested_model`, `agent_session.requested_variant`, `agent_session.requested_agent`, `agent_session.actual_provider`, `agent_session.actual_model`, `agent_session.actual_variant`, `agent_session.actual_agent`, `agent_session.process_observation_id`, `agent_session.status`, `agent_session.terminal_outcome`, `agent_session.started_at`, `agent_session.ended_at`, `agent_session.export_artifact_id` | T054, T057, T096 |
| `dispatch_attempt` | `dispatch_attempt.attempt_id`, `dispatch_attempt.run_id`, `dispatch_attempt.assignment_id`, `dispatch_attempt.assignment_version`, `dispatch_attempt.session_id`, `dispatch_attempt.session_creation_operation_id`, `dispatch_attempt.role`, `dispatch_attempt.execution_profile_id`, `dispatch_attempt.kind`, `dispatch_attempt.request_hash`, `dispatch_attempt.requested_identity_json`, `dispatch_attempt.prior_session_state_json`, `dispatch_attempt.admission_identity_json`, `dispatch_attempt.command_manifest_id`, `dispatch_attempt.phase`, `dispatch_attempt.execution_outcome`, `dispatch_attempt.prepared_at`, `dispatch_attempt.boundary_crossed_at`, `dispatch_attempt.observed_at`, `dispatch_attempt.http_status`, `dispatch_attempt.result_json` | T009 (S00 foundation fields), T054 (S02 command-manifest FK/assignment correlation), T055–T060 |
| `operation` | `operation.operation_id`, `operation.run_id`, `operation.subject_type`, `operation.subject_id`, `operation.kind`, `operation.state`, `operation.intent_json`, `operation.preconditions_json`, `operation.expected_old_json`, `operation.expected_new_json`, `operation.observed_json`, `operation.result_json`, `operation.created_at`, `operation.updated_at` | T008, T009/T054 (`subject_type=session_create`), T066, T072 |
| `contract_version` | `contract_version.contract_id`, `contract_version.project_id`, `contract_version.source_path`, `contract_version.content_hash`, `contract_version.version`, `contract_version.status`, `contract_version.approved_by`, `contract_version.approved_at` | T064 (S04 storage), T023 (S06 activation), T105 |
| `keeper` | `keeper.keeper_id`, `keeper.project_id`, `keeper.contract_id`, `keeper.semantic_id`, `keeper.polarity`, `keeper.description`, `keeper.status` | T023, T039 |
| `keeper_validation` | `keeper_validation.keeper_id`, `keeper_validation.validation_definition_id`, `keeper_validation.role` | T023, T037, T039 |
| `validation_definition` | `validation_definition.validation_definition_id`, `validation_definition.project_id`, `validation_definition.contract_id`, `validation_definition.version`, `validation_definition.supersedes_validation_definition_id`, `validation_definition.argv_json`, `validation_definition.cwd`, `validation_definition.env_allowlist_json`, `validation_definition.timeout`, `validation_definition.expected_exit`, `validation_definition.assertion_selector`, `validation_definition.status` | T037, T106 |
| `validation_run` | `validation_run.validation_id`, `validation_run.target_kind`, `validation_run.candidate_id`, `validation_run.draft_state_id`, `validation_run.policy_artifact_id`, `validation_run.keeper_set_artifact_id`, `validation_run.argv_json`, `validation_run.cwd`, `validation_run.env_fingerprint`, `validation_run.exit_code`, `validation_run.stdout_artifact_id`, `validation_run.stderr_artifact_id`, `validation_run.started_at`, `validation_run.ended_at`, `validation_run.result` | T038, T042 |
| `review` | `review.review_id`, `review.candidate_id`, `review.review_session_id`, `review.verdict`, `review.findings_json`, `review.evidence_ids_json`, `review.created_at` | T041, T096 |
| `finding` | `finding.finding_id`, `finding.review_id`, `finding.validation_id`, `finding.obligation`, `finding.location`, `finding.evidence`, `finding.impact`, `finding.closure_criterion`, `finding.status`, `finding.created_at`, `finding.closed_at` | T041, T043 |
| `hold` | `hold.hold_id`, `hold.project_id`, `hold.run_id`, `hold.scope`, `hold.findings_json`, `hold.status`, `hold.closure_evidence_id`, `hold.created_at`, `hold.closed_at` | T043, T091 |
| `checkpoint_promotion` | `checkpoint_promotion.promotion_id`, `checkpoint_promotion.run_id`, `checkpoint_promotion.candidate_id`, `checkpoint_promotion.checkpoint_id`, `checkpoint_promotion.state`, `checkpoint_promotion.eligibility_json`, `checkpoint_promotion.expected_old_ref`, `checkpoint_promotion.new_ref`, `checkpoint_promotion.intent_json`, `checkpoint_promotion.observed_json`, `checkpoint_promotion.created_at`, `checkpoint_promotion.updated_at` | T070–T072 |
| `checkpoint` | `checkpoint.checkpoint_id`, `checkpoint.project_id`, `checkpoint.run_id`, `checkpoint.acceptance_kind`, `checkpoint.parent_checkpoint_id`, `checkpoint.upstream_sha`, `checkpoint.fork_sha`, `checkpoint.tree_sha`, `checkpoint.contract_id`, `checkpoint.runtime_id`, `checkpoint.validation_bundle_id`, `checkpoint.review_bundle_id`, `checkpoint.ref_name`, `checkpoint.created_at` | T064 (S04 storage), T071 (S05 promotion), T045 (initial acceptance) |
| `capability_profile` | `capability_profile.profile_id`, `capability_profile.project_id`, `capability_profile.execution_profile_id`, `capability_profile.provider`, `capability_profile.model`, `capability_profile.variant`, `capability_profile.runtime_id`, `capability_profile.workflow_id`, `capability_profile.agent`, `capability_profile.focus`, `capability_profile.project_class`, `capability_profile.source_kind`, `capability_profile.batch_budget_json`, `capability_profile.slice_budget_json`, `capability_profile.sample_count`, `capability_profile.status`, `capability_profile.updated_at` | T077 (S08 migration), T079, T082, T101; preparation policy inherited via `execution_profile.preparation_policy` (T052) |
| `capability_measurement` | `capability_measurement.measurement_id`, `capability_measurement.profile_id`, `capability_measurement.run_id`, `capability_measurement.batch_id`, `capability_measurement.slice_id`, `capability_measurement.diagnostics_id`, `capability_measurement.outcome`, `capability_measurement.accepted_progress`, `capability_measurement.duration_ms`, `capability_measurement.tokens_json`, `capability_measurement.cost_json`, `capability_measurement.coordination_cost_json`, `capability_measurement.repair_rounds`, `capability_measurement.failure_class`, `capability_measurement.created_at` | T077, T078, T081, T084 |
| `execution_diagnostics` | `execution_diagnostics.diagnostics_id`, `execution_diagnostics.run_id`, `execution_diagnostics.assignment_id`, `execution_diagnostics.assignment_version`, `execution_diagnostics.turn_id`, `execution_diagnostics.dispatch_attempt_id`, `execution_diagnostics.phase`, `execution_diagnostics.time_before_first_edit_ms`, `execution_diagnostics.tokens_before_first_edit`, `execution_diagnostics.repeated_reads`, `execution_diagnostics.repeated_planning_cycles`, `execution_diagnostics.planned_actions_completed`, `execution_diagnostics.unresolved_planned_actions`, `execution_diagnostics.corrective_rounds`, `execution_diagnostics.accepted_slice_cost_json`, `execution_diagnostics.coordination_cost_json`, `execution_diagnostics.unavailable_json`, `execution_diagnostics.failure_class`, `execution_diagnostics.created_at` | T082 (S08 migration), T101 |
| `calibration_transfer` | `calibration_transfer.transfer_id`, `calibration_transfer.source_profile_id`, `calibration_transfer.recipient_profile_id`, `calibration_transfer.estimate_json`, `calibration_transfer.provenance`, `calibration_transfer.status`, `calibration_transfer.created_at` | T083 |
| `artifact` | `artifact.artifact_id`, `artifact.sha256`, `artifact.size`, `artifact.media_type`, `artifact.relative_path`, `artifact.created_at` | T006 |
| `workflow_event` | `workflow_event.event_id`, `workflow_event.run_id`, `workflow_event.entity_type`, `workflow_event.entity_id`, `workflow_event.from_state`, `workflow_event.to_state`, `workflow_event.reason_code`, `workflow_event.evidence_id`, `workflow_event.created_at` | T015 |
| `schema_meta` | `schema_meta.version`, `schema_meta.applied_at` | T005 |

### Functional-requirement coverage

| Requirements | Primary tasks | Primary acceptance |
| --- | --- | --- |
| FR-001–FR-005 | T014, T015, T020, T021 | SC-001 |
| FR-006–FR-010 | T058, T065, T067–T069, T075, T076 | SC-006, SC-011 |
| FR-011–FR-014 | T015, T018, T019, T043 | SC-001, SC-003 |
| FR-015–FR-018 | T014–T017, T021 | SC-001 |
| FR-019–FR-025 | T014, T017, T077, T079, T080, T086 | SC-008 |
| FR-026–FR-030 | T014, T078, T080, T081, T084, T086 | SC-008 |
| FR-031–FR-035 | T077, T078, T083, T085 | SC-008 |
| FR-036–FR-038 | T022, T090, T115 | SC-017 |
| FR-039–FR-045 | T024, T027, T029, T030 | SC-011, SC-013 |
| FR-046–FR-051 | T024–T026, T030, T035 | SC-013 |
| FR-052–FR-057 | T016, T027, T028, T030, T035, T036 | SC-011 |
| FR-058–FR-066 | T029–T032, T034 | SC-011, SC-015 |
| FR-067–FR-074 | T031, T032, T036, T040, T043 | SC-011, SC-015 |
| FR-075–FR-078 | T036, T038–T040, T054 | SC-002, SC-011 |
| FR-079–FR-085 | T051, T056, T090, T100 | SC-012 |
| FR-086–FR-095 | T056, T058, T082, T100–T103 | SC-012 |
| FR-096–FR-100 | T019, T020, T023, T039, T043, T105 | SC-002 |
| FR-101–FR-107 | T019, T020, T023, T105 | SC-002, SC-019 |
| FR-108–FR-115 | T046, T047, T049, T051, T052, T057, T058, T061 | SC-007 |
| FR-116–FR-120 | T046, T051, T053, T058, T061 | SC-007 |
| FR-121–FR-127 | T006, T051, T054, T058, T092, T109, T115 | SC-007, SC-009 |
| FR-128–FR-135 | T048, T052, T059, T094, T095, T096, T098 | SC-014 |
| FR-136–FR-145 | T052, T057, T061, T095, T097, T099 | SC-007, SC-014 |
| FR-146–FR-155 | T009, T036, T045, T049, T054, T055, T060 | SC-005 |
| FR-156–FR-165 | T054, T056, T061, T065–T071, T096 | SC-004, SC-006 |
| FR-166–FR-174 | T064, T065, T066, T072–T075, T114 | SC-006 |
| FR-175–FR-182 | T037–T039, T041, T042, T044, T071, T081 | SC-002, SC-018 |
| FR-183–FR-194 | T041–T043, T045, T096, T110 | SC-002–SC-004, SC-018 |
| FR-195–FR-203 | T005, T011, T018, T062, T073, T074, T087–T089, T093 | SC-009 |
| FR-204–FR-211 | T054, T063, T083, T087, T090, T092, T093 | SC-008, SC-009 |
| FR-212–FR-224 | T001, T015, T018, T021, T022, T030, T036, T051, T076, T091, T109, T111, T113–T115 | SC-016, SC-020 |
| FR-225–FR-232 | T002, T050, T061, T065, T104–T108 | SC-010, SC-017, SC-019 |
| FR-233–FR-239 | T022, T104, T105, T107, T108, T112, T115 | SC-010, SC-017, SC-019 |
| FR-240 | T001, T013, T112 | SC-020 |

### Success-criterion coverage

| Criterion | Decisive task(s) | Evidence layer |
| --- | --- | --- |
| SC-001 | T021 | A synthetic |
| SC-002 | T039, T044, T045 | A/B |
| SC-003 | T043, T045 | A |
| SC-004 | T061, T071, T045 | A |
| SC-005 | T060, T061 | A/B |
| SC-006 | T072, T073, T076 | A |
| SC-007 | T057, T058, T061 | B |
| SC-008 | T077–T086 | A + controlled replay |
| SC-009 | T087–T093 | A |
| SC-010 | T108 | C |
| SC-011 | T030, T034, T045 | A/B |
| SC-012 | T100, T102, T103, T061 | A/B |
| SC-013 | T026, T034, T045 | A |
| SC-014 | T059, T061, T099 | A/B |
| SC-015 | T032, T034 | A |
| SC-016 | T018, T091 | A |
| SC-017 | T022 | B protected runtime |
| SC-018 | T045, T110, T113, T115 | A/B/C |
| SC-019 | T104–T108; T110/T115 final Convergence HOLD enforcement | C historical |
| SC-020 | T109, T111, T113, T115 | A/B/C |

### Clarification, correction, and normalization coverage

| Item | Tasks / status |
| --- | --- |
| CL01 isolation and estimate-only transfer | T083, T087, T092, T093 |
| CL02 adaptive behavior without monotonic improvement | T084, T086 |
| CL03 synthetic vs protected vs historical layers | T021, T022, T107, T108, T113 |
| CL04 pre-dispatch authorization and post-execution identity | T051, T052, T057, T058, T061 |
| CL05 checklist/task semantics do not establish implementation | T113; this task list remains unchecked |
| CL06 prepared first edit without full-slice preimplementation | T029–T031, T034, T035, T045 |
| R01 capability-proportionate preparation/calibration | T024, T027, T028, T030, T032, T035; T077, T081, T082, T084, T086, T101; Plan/R01, research D12/D14, evidence-assignment, calibration |
| P01 full config-source inventory/controlled environment/callback stability | T051, T052, T058 |
| P02 independent runtime installation/closure identity | T046, T047, T050 |
| P03 controller-mediated validation feedback | T040, T055 |
| P04 draft/conflict vs committed candidate identity | T033, T068, T069 |
| P05 eligibility/intent/ref/DB promotion ordering | T070–T072 |
| P06 semantic feasibility, literal inline evidence, shell-free delivery | T028–T030, T053 |
| P07 historical interval frozen from actual Git evidence | T104–T108 |
| P08 shared persistence, assignment turns, dispatch phases, diagnostics | T007, T009, T031, T040, T072, T082 |
| N01 one shell policy | T053 |
| N02 dispatch attempts/session continuity/terminal attribution | T009, T054, T055, T060 |
| N03 validation-definition adaptation | T037, T106 |
| N04 measurement identity | T077, T078 |
| N05 non-circular FS1/FS3/FS4 acceptance scopes | T045, T061, T022; slice index |
| A01–A10 independent Analyze remediation | C1/G2→T046–T050, T051–T058, T061; C2→T042/T045; I1/I2/A1→dependency graph and T022; I3→T009/T054/T055/T060; G1→test-module manifest; G3→T014/T017/T020/T079–T086; G4→T015/T016; G5→T024/T030/T035; G6→T063/T090/T093; U1→T005; U2/D1→T104–T108/T110/T115 |

### User-story coverage

| Story | Tasks | Independent test target |
| --- | --- | --- |
| US1 | T014–T022 | T021 synthetic; T022 protected |
| US2 | T023–T045 | T034/T035 preparation; T045 acceptance |
| US3 | T046–T061, T090, T094, T097, T098, T100, T102, T103 | T050 compatibility; T061 adapter gate |
| US4 | T062–T076, T087–T089, T092 | T076 FS2-Git gate |
| US5 | T077–T086, T101 | T086 SC-008 |
| US6 | T087–T093 | T093 multi-project |
| US7 | T094–T099 | T099 governance end-to-end |
| US8 | T100–T103, T101 | T100/T103 focus; T101 diagnostics |

### Mandatory runtime and historical obligations

| Obligation | Tasks | HOLD condition |
| --- | --- | --- |
| Independent runtime registration/closure | T046, T050 | Candidate-build path, unverifiable closure, or changed installation => HOLD |
| Controlled config/home isolation | T051, T058 | Unauthorized global/project/system source or unstable config => HOLD |
| Attestation/process/route controls | T049, T058, T061 | Missing/invalid/non-bundled attestation or route uncertainty => HOLD |
| Actual protected inference/Terra Low identity | T057, T061, T022 | S01 non-inference only; unavailable provider auth, unknown actual identity, or no inference => HOLD |
| Registered-command expansion/shell safety | T053, T059, T099 | Unsafe template/transport or no safe delivery => incompatibility/HOLD |
| Session permissions/validation feedback | T054, T055, T040, T061 | Unenforceable permission or unsafe continuation => HOLD |
| Focus isolation | T056, T100, T102, T103 | Runtime cannot distinguish profiles => `RUNTIME_FOCUS_INCOMPATIBLE`/HOLD |
| Dispatch/recovery | T009, T060, T061 | `potentially_sent` without terminal evidence or unknown boundary => HOLD |
| Historical interval/start pair/endpoint freeze | T104 | Unverifiable reachable interval or extended-target substitution => SC-019 HOLD |
| Authorized dedicated historical checkout | T104/T107 | Active development checkout, unverifiable authorization, or automatic worktree requirement => SC-019 HOLD |
| Historical contract/keeper activation | T105 | Draft/incomplete/derivative contract without approval => SC-019 HOLD |
| Revision-appropriate validation | T106 | Final feature 016 commands assumed rather than mapped => SC-019 HOLD |
| Historical protected replay | T107 | Runtime/Terra Low/historical fixtures or authorized dedicated checkout unavailable => SC-019 HOLD |
| Independent historical acceptance/reporting | T108 | Unaccepted candidate, unsuccessful attempt, or honest HOLD => SC-019 not accepted; final Convergence cannot PASS |

---

## Mandatory Test-Module Manifest and Decisive Commands

Every introduced or modified mandatory test module is executed by the applicable slice gate or an explicitly recorded targeted invocation. An aggregate wrapper gate counts only when actual module execution and decisive assertions are attributable. Mandatory skips, missing protected-runtime prerequisites, zero-selected tests, missing mandatory evidence, and nonzero or unknown exit codes cannot establish acceptance. Do not claim planned modules already exist or have passed.

The manifest is the authoritative per-slice module list. A task's named test path must resolve to a module in its slice manifest. If implementation adds or changes a mandatory module, add it here before claiming the gate. Do not rerun already accepted applicable tests solely because a new workflow stage begins.

| Slice | Mandatory test modules | Complete gate command |
| --- | --- | --- |
| S00 | `tests.unit.test_ids`, `tests.unit.test_errors`, `tests.unit.test_config`, `tests.unit.test_cli`, `tests.unit.test_state_db`, `tests.unit.test_state_artifacts`, `tests.unit.test_state_journal`, `tests.unit.test_state_dispatch_attempts`, `tests.unit.test_state_locks`, `tests.unit.test_state_repositories`, `tests.contract.test_foundation_gate`, `tests.integration.test_foundation_restart` | `PYTHONPATH=src python -m unittest tests.unit.test_ids tests.unit.test_errors tests.unit.test_config tests.unit.test_cli tests.unit.test_state_db tests.unit.test_state_artifacts tests.unit.test_state_journal tests.unit.test_state_dispatch_attempts tests.unit.test_state_locks tests.unit.test_state_repositories tests.contract.test_foundation_gate tests.integration.test_foundation_restart -v` |
| S01 | `tests.runtime.test_runtime_identity`, `tests.runtime.test_runtime_launch`, `tests.runtime.test_readiness`, `tests.runtime.test_http`, `tests.runtime.test_compatibility_gate` | `PYTHONPATH=src python -m unittest tests.runtime.test_runtime_identity tests.runtime.test_runtime_launch tests.runtime.test_readiness tests.runtime.test_http tests.runtime.test_compatibility_gate -v` |
| S02 | `tests.runtime.test_config_isolation`, `tests.runtime.test_authorization`, `tests.runtime.test_command_safety`, `tests.runtime.test_command_discovery`, `tests.runtime.test_command_overrides`, `tests.runtime.test_command_fallback`, `tests.runtime.test_sessions`, `tests.runtime.test_terminal_attribution`, `tests.runtime.test_security_controls`, `tests.runtime.test_dispatch_recovery`, `tests.runtime.test_actual_inference`, `tests.unit.test_role_profiles` | `PYTHONPATH=src python -m unittest tests.runtime.test_config_isolation tests.runtime.test_authorization tests.runtime.test_command_safety tests.runtime.test_command_discovery tests.runtime.test_command_overrides tests.runtime.test_command_fallback tests.runtime.test_sessions tests.runtime.test_terminal_attribution tests.runtime.test_security_controls tests.runtime.test_dispatch_recovery tests.runtime.test_actual_inference tests.unit.test_role_profiles -v` |
| S03 | `tests.runtime.test_focus`, `tests.runtime.test_command_expansion`, `tests.runtime.test_focus_isolation`, `tests.runtime.test_focus_incompatible`, `tests.runtime.test_focus_negative_controls`, `tests.runtime.test_fs1_adapter_gate` | `PYTHONPATH=src python -m unittest tests.runtime.test_focus tests.runtime.test_command_expansion tests.runtime.test_focus_isolation tests.runtime.test_focus_incompatible tests.runtime.test_focus_negative_controls tests.runtime.test_fs1_adapter_gate -v` |
| S04 | `tests.unit.test_projects`, `tests.unit.test_config_snapshots`, `tests.integration.test_target_pin`, `tests.integration.test_git_topology`, `tests.integration.test_git_transaction`, `tests.integration.test_git_rebase`, `tests.integration.test_git_conflict`, `tests.integration.test_git_commit`, `tests.integration.test_project_isolation`, `tests.integration.test_project_move`, `tests.integration.test_project_data_isolation` | `PYTHONPATH=src python -m unittest tests.unit.test_projects tests.unit.test_config_snapshots tests.integration.test_target_pin tests.integration.test_git_topology tests.integration.test_git_transaction tests.integration.test_git_rebase tests.integration.test_git_conflict tests.integration.test_git_commit tests.integration.test_project_isolation tests.integration.test_project_move tests.integration.test_project_data_isolation -v` |
| S05 | `tests.unit.test_promotion_eligibility`, `tests.integration.test_promotion`, `tests.integration.test_git_recovery`, `tests.integration.test_leases`, `tests.integration.test_cli_lifecycle`, `tests.integration.test_git_negative_controls`, `tests.integration.test_alias_lease`, `tests.integration.test_fs2_git_gate` | `PYTHONPATH=src python -m unittest tests.unit.test_promotion_eligibility tests.integration.test_promotion tests.integration.test_git_recovery tests.integration.test_leases tests.integration.test_cli_lifecycle tests.integration.test_git_negative_controls tests.integration.test_alias_lease tests.integration.test_fs2_git_gate -v` |
| S06 | `tests.unit.test_contract_import`, `tests.unit.test_evidence_collector`, `tests.unit.test_evidence_store`, `tests.unit.test_evidence_applicability`, `tests.unit.test_assignment_planner`, `tests.unit.test_assignment_proposal`, `tests.unit.test_assignment_feasibility`, `tests.unit.test_assignment_extract`, `tests.unit.test_assignment_prompt`, `tests.unit.test_assignment_versions`, `tests.integration.test_evidence_reuse`, `tests.integration.test_mechanical_patch`, `tests.integration.test_conflict_draft_assignment`, `tests.integration.test_evidence_negative_controls`, `tests.integration.test_proposal_rejection` | `PYTHONPATH=src python -m unittest tests.unit.test_contract_import tests.unit.test_evidence_collector tests.unit.test_evidence_store tests.unit.test_evidence_applicability tests.unit.test_assignment_planner tests.unit.test_assignment_proposal tests.unit.test_assignment_feasibility tests.unit.test_assignment_extract tests.unit.test_assignment_prompt tests.unit.test_assignment_versions tests.integration.test_evidence_reuse tests.integration.test_mechanical_patch tests.integration.test_conflict_draft_assignment tests.integration.test_evidence_negative_controls tests.integration.test_proposal_rejection -v` |
| S07 | `tests.unit.test_validation_policy`, `tests.unit.test_validation_runner`, `tests.unit.test_validation_keepers`, `tests.unit.test_validation_review`, `tests.unit.test_validation_acceptance`, `tests.integration.test_assignment_execution`, `tests.integration.test_local_investigation`, `tests.integration.test_validation_feedback`, `tests.integration.test_hold_closure`, `tests.integration.test_semantic_adaptation_fixture`, `tests.integration.test_initial_checkpoint_onboarding`, `tests.integration.test_fs3_acceptance_gate`, `tests.runtime.test_review_session` | `PYTHONPATH=src python -m unittest tests.unit.test_validation_policy tests.unit.test_validation_runner tests.unit.test_validation_keepers tests.unit.test_validation_review tests.unit.test_validation_acceptance tests.integration.test_assignment_execution tests.integration.test_local_investigation tests.integration.test_validation_feedback tests.integration.test_hold_closure tests.integration.test_semantic_adaptation_fixture tests.integration.test_initial_checkpoint_onboarding tests.integration.test_fs3_acceptance_gate tests.runtime.test_review_session -v` |
| S08 | `tests.unit.test_calibration_profiles`, `tests.unit.test_measurement_identity`, `tests.unit.test_calibration_budgets`, `tests.unit.test_calibration_adaptation`, `tests.unit.test_failure_classification`, `tests.unit.test_execution_diagnostics`, `tests.unit.test_calibration_transfer`, `tests.unit.test_calibration_replay`, `tests.unit.test_hard_limits`, `tests.unit.test_focus_diagnostics`, `tests.integration.test_target_lookahead`, `tests.integration.test_calibration_replay_fixtures`, `tests.integration.test_sc008_calibration` | `PYTHONPATH=src python -m unittest tests.unit.test_calibration_profiles tests.unit.test_measurement_identity tests.unit.test_calibration_budgets tests.unit.test_calibration_adaptation tests.unit.test_failure_classification tests.unit.test_execution_diagnostics tests.unit.test_calibration_transfer tests.unit.test_calibration_replay tests.unit.test_hard_limits tests.unit.test_focus_diagnostics tests.integration.test_target_lookahead tests.integration.test_calibration_replay_fixtures tests.integration.test_sc008_calibration -v` |
| S09 | `tests.unit.test_maintenance_selection`, `tests.unit.test_workflow_machine`, `tests.unit.test_workflow_outcomes`, `tests.unit.test_workflow_guards`, `tests.unit.test_gate_policy`, `tests.unit.test_spec_kit_gates`, `tests.integration.test_decomposition`, `tests.integration.test_cli_operational`, `tests.integration.test_upstream_equivalence`, `tests.integration.test_status_recovery`, `tests.integration.test_multi_project`, `tests.integration.test_spec_kit_governance`, `tests.integration.test_sc001_end_to_end`, `tests.runtime.test_sc017_protected_workflow` | Synthetic: `PYTHONPATH=src python -m unittest tests.unit.test_maintenance_selection tests.unit.test_workflow_machine tests.unit.test_workflow_outcomes tests.unit.test_workflow_guards tests.unit.test_gate_policy tests.unit.test_spec_kit_gates tests.integration.test_decomposition tests.integration.test_cli_operational tests.integration.test_upstream_equivalence tests.integration.test_status_recovery tests.integration.test_multi_project tests.integration.test_spec_kit_governance tests.integration.test_sc001_end_to_end -v`; protected: `PYTHONPATH=src python -m unittest tests.runtime.test_sc017_protected_workflow -v` |
| S10 | `tests.historical.test_historical_freeze`, `tests.historical.test_historical_checkout`, `tests.historical.test_historical_contract_activation`, `tests.historical.test_historical_validation_mapping`, `tests.historical.test_historical_replay`, `tests.historical.test_historical_acceptance` | `PYTHONPATH=src python -m unittest tests.historical.test_historical_freeze tests.historical.test_historical_checkout tests.historical.test_historical_contract_activation tests.historical.test_historical_validation_mapping tests.historical.test_historical_replay tests.historical.test_historical_acceptance -v` |
| S11 | `tests.integration.test_final_convergence`, `tests.integration.test_quickstart`, `tests.integration.test_bootstrap_retirement`, `tests.unit.test_project_independence`, `tests.unit.test_acceptance_matrix`, `tests.unit.test_acceptance_claims` | `PYTHONPATH=src python -m unittest tests.integration.test_final_convergence tests.integration.test_quickstart tests.integration.test_bootstrap_retirement tests.unit.test_project_independence tests.unit.test_acceptance_matrix tests.unit.test_acceptance_claims -v` |

Runtime tests require the approved independent runtime, provider authentication, and actual Terra Low identity. Historical tests require the frozen historical inputs and a verified authorized dedicated historical checkout. If a prerequisite is unavailable, record HOLD; do not substitute a stronger model, synthetic runtime, extended target, fabricated interval, active development checkout, or unaccepted candidate. An honest SC-019 HOLD does not authorize final Convergence PASS.

---

## Capability-Proportionate Execution Boundaries

S00–S11 remain provisional ownership and acceptance boundaries, not a prediction of future model capacity.

- A task is not a model invocation. A logical workflow stage is not necessarily a distinct model invocation.
- An implementation slice is not necessarily restricted to a fixed number of assistant turns.
- Do not fix future implementation capacity using current model benchmarks or assumed capabilities.
- Retain the smallest necessary foundation before the first real authorized runtime experiment; do not implement speculative FS3/FS4 abstractions during S00.
- Where later verified evidence establishes that adjacent tasks or provisional slices can be completed coherently in one implementation assignment without violating independence, dependencies, security, or acceptance, allow that grouping.
- Conversely, decompose genuinely oversized work.
- Do not introduce a new slice for R01, individual documentation corrections, or optional workflow measurements.
- Maintain meaningful independent acceptance obligations; avoid redundant review cycles that add no new evidence.
- The initial architecture must be useful for Terra Low but must not become harder to use as more capable models become available.

## Implementation Strategy

### First independently acceptable increment

S00 + S01. The foundation gate proves durable storage/artifact/journal/lease/migration behavior, and the non-inference compatibility gate proves the real adapter can start, attest, discover, and answer supported non-inference APIs. S01 does not infer or dispatch commands. This is the first usable foundation, not a directory/placeholder scaffold. It is not yet US1 autonomy.

### Adapter foundation increment

S02 + S03. S02 establishes config/executable-extension isolation, authorization, session permissions, session-creation/dispatch ordering, pre-dispatch negative controls, and the first actual protected inference; S03 completes current-attempt terminal attribution, focus isolation, command expansion, provider-route controls, and the FS1 adapter gate. If an essential adapter control fails, stop affected protected work before S06/S07 depend on it. FS1 acceptance does not require the FS3 acceptance engine or FS4 SC-017.

### Git and semantic increment

S04 + S05 + S06 + S07. Establish project identity, controlled rebase/conflict/candidate/promotion, evidence/assignment preparation, controller-mediated validation feedback, local investigation, keeper-preserving review, acceptance eligibility, and production initial-checkpoint onboarding. S07 produces the complete validation-feedback-to-candidate-acceptance sequence and performs initial acceptance before ordinary migration; S05 remains generic promotion/recovery.

### Adaptive and autonomous increment

S08 + S09. Add calibration, target-aware lookahead, coordination-cost diagnostics, the complete workflow, SC-001 synthetic acceptance, SC-017 protected acceptance, multi-project operation, and governance integration. SC-017 remains HOLD if actual Terra Low execution is unavailable.

### Historical increment

S10. Freeze the actual reachable interval and complete contract/keeper set, verify an authorized dedicated historical checkout, then perform the protected historical replay and independent acceptance. SC-019 remains HOLD if mandatory historical inputs, authorized checkout, or runtime are unavailable. The extended approximately 852-commit target is not the automatic endpoint.

### Final increment

S11. Documentation, quickstart validation, project-independence audit, bootstrap-retirement check, final Convergence evidence, and honest unproven-obligation reporting. Implementation/reporting may proceed after S09 while historical acceptance is pending; final Convergence must be capable of HOLD and cannot PASS while SC-019 is unresolved.

### MVP interpretation

The product-visible MVP is **US1 synthetic autonomy (T021)** only after S00–S09 are accepted. The earliest engineering MVP is **S00 + S01** (non-inference compatibility). Do not market S00/S01 as autonomous fork maintenance or protected inference, and do not use T021 to satisfy SC-017 or SC-019.

---

## Tasks-Stage Structural Validation

| Check | Result |
| --- | --- |
| Task IDs unique and sequential | PASS — 115 tasks, T001–T115, no duplicate or gap |
| Checklist format | PASS — every task starts `- [ ] Tnnn` with optional `[P]`/`[USn]` before the description |
| Story labels | PASS — labels only in US1–US8 phases; Setup, Foundational, and Polish have none |
| Story coverage | PASS — US1 9, US2 23, US3 16, US4 15, US5 10, US6 7, US7 6, US8 4; 25 non-story setup/foundational/polish tasks |
| Implementation-slice membership | PASS — 12 slices, every task in exactly one slice, no missing or duplicate membership |
| Primary dependency graph | PASS — S00→S01→S02→S03; S00→S04→S05; S06 requires S00/S02/S04; S07 requires S03/S05/S06; S08 requires S07; S09 requires S08; S10 requires S09 plus frozen prerequisites; S11 final Convergence requires all evidence; acyclic |
| Data-model citations | PASS — every `Entity.field` citation resolves to `data-model.md`; foundation vs later migration owners are distinguished, including `project.created_at`/`project.updated_at`; no active FK to an absent parent table is required |
| Initial acceptance | PASS — S07 production onboarding; `acceptance_kind=initial` has no base/parent; ordinary migration requires accepted base; no fabricated parent |
| FR coverage | PASS — FR-001–FR-240 all represented, including FR-013, FR-043/045/046/047, FR-070/071/073, FR-118/119/126, FR-205 |
| SC coverage | PASS — SC-001–SC-020 all represented; SC-019 HOLD blocks final Convergence PASS |
| CL/P/N/R coverage | PASS — CL01–CL06, P01–P08, N01–N05, R01 all represented |
| Negative controls | PASS — each slice names decisive negative controls and a gate |
| Test-module manifest | PASS — every slice has an explicit mandatory module list and complete command; planned modules are not claimed to exist/pass |
| First inference ordering | PASS — S01 non-inference; S02 first actual inference after pre-dispatch/session/security controls; no circular inference acceptance |
| Lookahead fixtures | PASS — A–H required for target-aware selection |
| Proportionate preparation | PASS — minimal-sufficient and expanded paths, negative controls, coordination cost within existing diagnostics, no new optimizer |
| Runtime/historical HOLD | PASS — runtime, provider/Terra Low, historical interval/contract/keeper, authorized dedicated checkout, and SC-019 HOLD conditions are explicit |
| Unchecked state | PASS — all 115 implementation/acceptance tasks remain unchecked |
| Git mutation | PASS — Tasks stage performed read-only Git observations only; no index, branch, commit, reset, checkout, worktree, or pointer mutation |

## Notes

- A checked task is not acceptance. Every slice requires independent review and recorded evidence. No implementation agent may accept its own slice.
- Each independently accepted slice must record the actual source identity, decisive test evidence, applicable Constitution checks, review findings, closure results, and explicit unexecuted obligations.
- Targeted HOLD closure checks changed evidence and unresolved findings only, unless changed premises invalidate additional evidence.
- No implementation task authorizes a contract change, a waiver, a Git mutation by a coding agent, or a model-controlled state transition.
- The development bootstrap may perform controller responsibilities only under the Constitution's temporary provision; it must not become a permanent dependency or acceptance exemption.
- Do not add `speckit.slice-review` or `speckit.slice-close-hold` to the installed command set during Tasks. Use the approved review role or a bounded trusted read-only procedure during development bootstrap.
- No task authorizes editing OpenCode or creating a runtime installation, production database, test result, or historical benchmark result during the Tasks stage.
- The final development Spec Kit Convergence gate is distinct from ForkSync's operational convergence implementation.
- If a task's exact boundary requires runtime evidence not yet available, the task remains a bounded prerequisite check; do not mark it ready for literal execution prematurely.
- R01 requires proportionate preparation: a concise deterministic assignment is valid when evidence is sufficient; expanded planning/checking is required when material evidence is missing. Do not add model calls merely to satisfy a logical obligation that one controller operation already satisfies.
- The test-module manifest is authoritative; a slice gate that omits a mandatory module, selects zero tests, skips mandatory tests, or has a nonzero/unknown exit code cannot establish acceptance.
- Reuse applicable accepted validation/review evidence. Do not add a redundant model review or repeat validation solely because a new workflow stage begins; repeat only when evidence is stale, premises changed, or the obligation is not already established.
- An honest SC-019 HOLD is not successful historical acceptance and cannot authorize final Convergence PASS.
