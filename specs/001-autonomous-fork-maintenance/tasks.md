# Tasks: ForkSync Autonomous Fork Maintenance (V0)

**Feature directory**: `specs/001-autonomous-fork-maintenance`
**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md), [v0-scope-revision.md](v0-scope-revision.md)
**Governing Constitution**: `.specify/memory/constitution.md` v2.0.0
**Status**: Tasks stage only. This revision authorizes no implementation, runtime probe,
inference, historical run, Git mutation, schema migration, test change, acceptance, Analyze,
Implement, or Convergence.

**Planning identities**:

| Input | Identity |
| --- | --- |
| Specification | `spec.md` SHA-256 `ddee38859faae816a9342876ec1f9d2a2bf5c0b7003ec868104da0a7f26a6f1d` |
| Plan | `plan.md` SHA-256 `81ae79f2e7cd7eb897ec36271f974d0b9df7aa8a5c406d8beba23f4f46d8a728` |
| Data model | `data-model.md` SHA-256 `495ed0ec7e229f5a55b5ee5a07eeff309cc6d0d31e48fd14e02c63e12d22ed1c` |
| Constitution | `.specify/memory/constitution.md` v2.0.0 SHA-256 `c252880ff122629018a830da9f945ff40d47b3021cf95622d168c233ef821a7d` |

## 1. Accepted Implementation History (Preserved)

S00 (T001–T013) and S01 (T046–T050) were independently accepted under Constitution 1.0.0. The
task text, checkboxes, code, tests, evidence, and original acceptance provenance are unchanged.
Do not reset, rewrite, or reinterpret these acceptances under Constitution 2.0.0.

### S00 — Foundation (accepted)

- [x] T001 Create the installable package skeleton and console entry point in `pyproject.toml`, `src/forksync/__init__.py`, `src/forksync/__main__.py`, and `src/forksync/cli.py`; implement `forksync --help` and a JSON-capable `doctor` placeholder with stable exit codes and no runtime or Git mutation. Add `tests/unit/test_cli.py`. FR-212, FR-220, FR-240; slice S00; no external prerequisites.
- [x] T002 Create the mandatory test layout and disposable Git fixture helper in `tests/__init__.py`, `tests/unit/__init__.py`, `tests/contract/__init__.py`, `tests/integration/__init__.py`, `tests/runtime/__init__.py`, `tests/historical/__init__.py`, `tests/fixtures/__init__.py`, and `tests/fixtures/git_repo.py`; the helper creates temporary repositories only under the test temporary directory and records the exact fixture path, branch, HEAD, and object format. FR-214, FR-227; slice S00; depends T001.
- [x] T003 Implement typed identifiers, content identities, and fail-closed error outcomes in `src/forksync/ids.py` and `src/forksync/errors.py`; use the stable prefixes and SHA-256 content identities defined in `data-model.md` and map the operator-interface error categories to exit codes. Add `tests/unit/test_ids.py` and `tests/unit/test_errors.py`. FR-217, FR-221; slice S00; depends T001.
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

### S01 — Non-inference runtime compatibility (accepted)

These tasks were originally listed in Phase 5 / US3. Their IDs, acceptance status, and text are
preserved. S01 is non-inference compatibility only; it does not claim protected inference.

Forward-looking references to S02–S11 or the old S06/S07 slice names inside accepted task text
are historical planning context. The active destination for every unimplemented obligation is the
V0 milestone map in section 2 and the per-ID record in `v0-scope-revision.md`. Accepted task text
is not rewritten.

- [x] T046 [US3] Implement independent runtime registration, executable/dependency-closure identity, and replacement detection in `src/forksync/runtime/registration.py` and `src/forksync/runtime/identity.py`; reject candidate-build paths and paths inside maintained repositories, and distinguish an unchanged restart from a replacement. This is non-inference compatibility work. Add `tests/runtime/test_runtime_identity.py`. FR-108, FR-116, FR-117; data-model.md `runtime_installation.installation_path`, `runtime_installation.realpath`, `runtime_installation.sha256`, `runtime_installation.version`, `runtime_installation.dependency_closure_hash`, `runtime_installation.source`, `runtime_installation.owner_uid`, `runtime_installation.registered_at`, `runtime_installation.status`; slice S01; depends S00.
- [x] T047 [US3] Implement controlled private loopback launch with an explicit environment allowlist, controller-owned isolated home, fresh random password, loopback bind, and process observation in `src/forksync/runtime/launch.py`; do not inherit arbitrary proxy/TLS/CA/runtime-injection variables. Add `tests/runtime/test_runtime_launch.py`. FR-111, FR-114; data-model.md `runtime_process_observation.observation_id`, `runtime_process_observation.runtime_id`, `runtime_process_observation.pid`, `runtime_process_observation.owner_uid`, `runtime_process_observation.process_start`, `runtime_process_observation.executable_realpath`, `runtime_process_observation.bound_address`, `runtime_process_observation.tls_ca_mode`, `runtime_process_observation.observed_at`, `runtime_process_observation.result`, `runtime_process_observation.evidence_artifact_id`; slice S01; depends T046.
- [x] T048 [US3] Implement distinct readiness stages and bounded plugin/model/command discovery for process, authenticated info, plugin/model barrier, and command registration in `src/forksync/runtime/readiness.py`; use controlled isolated startup and trusted source projection. Persist the trusted discovery manifest identity; authorization fields/behavior remain S02. Do not load arbitrary candidate-controlled executable extensions merely to discover available commands. An initially empty command registry is not a defect, and missing `speckit.implement` is not a runtime prerequisite. Add `tests/runtime/test_readiness.py`. FR-132, FR-133; data-model.md `command_manifest.name`, `command_manifest.status`, `execution_profile.status`; slice S01; depends T047.
- [x] T049 [US3] Implement the authenticated loopback HTTP client, `/api/info` verification, bundled-CA attestation handling, and supported non-inference endpoint contracts in `src/forksync/runtime/http.py`; use the actual protocol/source schemas and do not invent endpoint fields. Do not dispatch a prompt or command. Add `tests/runtime/test_http.py`. FR-110, FR-118, FR-146, FR-147; data-model.md `trust_observation.kind`, `trust_observation.expected`, `trust_observation.observed`, `trust_observation.result`, `trust_observation.evidence_artifact_id`; slice S01; depends T047.
- [x] T050 [US3] Implement the non-inference early compatibility gate in `tests/runtime/test_compatibility_gate.py`; establish authenticated startup, readiness, bounded plugin/model/command discovery, and non-inference API compatibility. Do not dispatch prompts or commands and do not claim protected inference. Record the exact runtime binary/version/hash and every unproven lane. If a required capability is missing, report the narrowest concrete blocker and stop. FR-225, FR-226; SC-017 not claimed; slice S01; depends T046–T049; runtime prerequisite: approved independent installation.

## 2. V0 Scope Revision

The operator authorized a lean V0 revision on 2026-12-03. The authoritative per-ID disposition
of every unimplemented original task is in
[v0-scope-revision.md](v0-scope-revision.md#5-original-task-disposition). Summary:

| Original tasks | Disposition | V0 destination |
| --- | --- | --- |
| T014, T017, T020 | Retained/simplified | V010, V013/V019 |
| T015, T016 | Simplified/consolidated | V020 |
| T018, T019 | Simplified/deferred | V021; Spec Kit gate machinery deferred |
| T021, T022 | Retained with profile revision | V023 |
| T023–T026 | Retained/simplified | V013 |
| T027, T028 | Simplified/deferred | V014; independent feasibility layer deferred |
| T029–T031 | Simplified | V014 |
| T032 | Deferred | Deterministic mechanical-patch specialist path |
| T033 | Retained/simplified | V008 |
| T034, T035 | Consolidated/superseded | V019 |
| T036 | Simplified | V015 |
| T037–T039 | Retained/simplified | V016 |
| T040 | Simplified | V015/V016 |
| T041 | Retained/simplified | V017 |
| T042 | Retained/simplified | V018 |
| T043 | Simplified | V017/V018 |
| T044, T045 | Consolidated | V018/V019 |
| T051 | Retained/simplified | V001 |
| T052 | Simplified | V002 |
| T053 | Deferred | Registered-command shell policy |
| T054, T055 | Retained/simplified | V003 |
| T056 | Deferred | Implementation-focus hook |
| T057 | Retained with profile revision | V005 |
| T058 | Simplified | V006 |
| T059 | Deferred | Registered-command expansion |
| T060, T061 | Retained/simplified | V004, V006 |
| T062–T069 | Retained/simplified | V007–V008 |
| T070–T073 | Retained/simplified | V009/V007 |
| T074–T076 | Simplified/consolidated | V021, V012 |
| T077–T078 | Deferred | Capability profiles/measurement identity |
| T079–T080 | Retained/simplified | V010, V022 |
| T081–T084 | Deferred | Detailed diagnostics, transfer, replay engine |
| T085 | Retained/simplified | V022 |
| T086 | Deferred | SC-008 calibration replay |
| T087 | Retained/simplified | V021 |
| T088 | Deferred | Project move |
| T089 | Retained/simplified | V007/V021 |
| T090 | Simplified | V001 |
| T091 | Retained/simplified | V021 |
| T092 | Retained/simplified | V004 |
| T093 | Simplified | V023 |
| T094–T095 | Deferred | Command discovery use, Spec Kit gate order |
| T096 | Retained/simplified | V017 |
| T097–T099 | Deferred | Command overrides, fallback machinery, Spec Kit governance e2e |
| T100–T103 | Deferred | Implementation-focus profiles/diagnostics |
| T104–T106 | Retained/simplified | V024 |
| T107 | Superseded | V025 ordinary maintenance run; no replay engine |
| T108 | Retained/simplified | V025/V026 |
| T109 | Retained/simplified | V027 |
| T110–T111, T113–T115 | Retained/simplified | V028–V030 |
| T112 | Retained/simplified | V029 |

Deferred items are outside the authorized V0 scope. They are not implementation failures and
must not be reintroduced as V0 prerequisites. Unsupported mechanisms must be denied or reported
unsupported.

## 3. Format

`- [ ] Vnnn [P?] [USn?] Action and outcome with exact path; active FRs; milestone; dependencies
and acceptance obligations.`

- `[P]` marks a task that can proceed independently once its stated prerequisites are complete.
- `[USn]` is used for active user-story work.
- A task is not a model invocation. A milestone is a coherent implementation and acceptance
  boundary, not a required number of assistant turns.
- Tests are mandatory. Decisive invariants may be combined into milestone integration scenarios;
  there is no test-module-per-feature rule and no target test count.

## 4. V0 Task Inventory

### Milestone V02 — Minimal protected prompt execution and recovery

**Included tasks**: V001–V006.
**Acceptance outcome**: The supported ordinary-prompt path can be authorized, dispatched,
observed, identity-verified, interrupted, and recovered without blind redispatch. This is the
earliest executable product milestone, not yet fork maintenance.

- [x] V001 [US3] Implement the selected execution-profile configuration and trusted
  configuration-source isolation for the ordinary prompt path in `src/forksync/config.py` and
  `src/forksync/runtime/config_isolation.py`; require an explicitly selected provider, model,
  variant, agent, and runtime profile; record the actual selected values; do not hardcode a
  product default; inventory system/MDM, global, project/ancestor, instruction, agent, skill,
  command, plugin, MCP, provider/endpoint, and environment sources; candidate/project overrides
  must not affect the protected profile. Extend `tests/unit/test_config.py` and
  `tests/runtime/test_v02_protected_path.py`. FR-V0-020–FR-V0-022, FR-V0-026–FR-V0-027;
  data-model.md `execution_profile`, `config_snapshot`, `trust_observation`; depends S01.
- [x] V002 [US3] Implement pre-dispatch authorization and unsupported-mechanism denial in
  `src/forksync/runtime/authorization.py`; authorize the ordinary prompt role, selected profile,
  agent/model/variant, scope, and permissions; reject candidate-controlled trust, profile,
  permission, or acceptance overrides; explicitly deny registered-command execution, command
  argument expansion, argument/agent/model overrides, callbacks, plugin-provided execution, and
  implementation-focus hooks; a slash-prefixed string remains an ordinary prompt. Extend
  `tests/runtime/test_v02_protected_path.py`. FR-V0-022, FR-V0-027–FR-V0-028; depends V001.
- [x] V003 [US3] Implement session creation, durable dispatch attempts, current-turn terminal
  attribution, and post-execution identity verification in `src/forksync/runtime/sessions.py`;
  record `session_create` as a distinct operation before its boundary; persist the actual session
  identity; persist `prepared` and `potentially_sent` before the prompt boundary; observe the
  current turn; record actual provider/model/variant/agent; an earlier turn or idle record must
  not satisfy a later request; a mismatch is a security failure. Extend
  `tests/runtime/test_v02_protected_path.py` plus focused unit tests using the existing S00
  repositories. FR-V0-022–FR-V0-024, FR-V0-026; data-model.md `agent_session`,
  `dispatch_attempt`, `operation`; depends V002.
- [x] V004 [US3] Implement dispatch ambiguity, restart recovery, and credential exclusion in
  `src/forksync/runtime/sessions.py` and the existing state owners; reconcile a
  `potentially_sent` attempt and an interrupted session creation; never blindly redispatch;
  block checkpoint advance on an unknown outcome; ensure credentials, server passwords, and
  private prompts are absent from ordinary logs, public evidence exports, configuration snapshots,
  and error output; retain only authorized project-private prompt evidence. Extend
  `tests/runtime/test_v02_protected_path.py`. FR-V0-024–FR-V0-026; SC-V0-004; depends V003.
- [ ] V005 [US3] Execute and record the first actual protected ordinary-prompt inference using
  the operator-selected compatible local fixture if available; verify pre-dispatch
  authorization, controlled trusted startup, actual identity, and terminal attribution; record
  the exact profile and runtime identity; do not inspect credentials; do not claim remote route
  trust; if the runtime or profile is unavailable, report HOLD rather than substitute a
  simulated result. Add the real integration observation to
  `tests/runtime/test_v02_protected_path.py`. FR-V0-020–FR-V0-026; SC-V0-010 partial; depends
  V001–V004. Before the first real request, establish all applicable pre-dispatch controls,
  including effective role permissions, exact local route, and enforceable resource limits.
- [x] V006 [US3] Implement the small structured V0 gate runner in `tests/support/v0_gate.py`
  using `unittest.TestLoader`/`TestResult`; record the selected module and test identifiers,
  result, source identity, and required real integration observations without parsing text
  output. Run the V02 gate: configuration isolation, pre-dispatch denial, ordinary prompt
  dispatch, current-turn attribution, actual identity, ambiguous/restart recovery, credential
  exclusion, unsupported-mechanism denial, and the real inference observation. Update
  `docs/architecture.md` only if the implemented boundary needs correction. FR-V0-080–FR-V0-084;
  milestone V02; depends V001–V005.

**V02 acceptance**: The gate reports the actual selected tests and results. The real inference
observation is present, or the protected claim is HOLD. Synthetic transport alone does not
satisfy the real-inference portion.

### Milestone V03 — Git integration, checkpoint recovery, and target-first selection

**Included tasks**: V007–V012.
**Acceptance outcome**: A genuine rebase can be selected from the final target, executed,
captured during conflict, committed by the controller, promoted, and recovered after
interruption. Target-first behavior is demonstrated before the first useful maintenance run.

- [ ] V007 [US4] Implement project registration, repository identity/path, target pinning, and
  lease binding in `src/forksync/projects.py`; verify repository fingerprint, authorized
  checkout and integration branch, clean state, immutable target, and alias-safe exclusive
  lease; add the forward-only migration for `repository_identity` and `project_path`. Add
  `tests/unit/test_projects.py`; extend `tests/integration/test_v03_git_target_first.py`.
  FR-V0-040, FR-V0-072; data-model.md `repository_identity`, `project_path`, `run`;
  depends S00.
- [ ] V008 [US4] Implement Git topology preflight, controlled execution, genuine rebase,
  backup refs, conflict/draft capture, controller-owned staging/continuation/commit, and
  committed candidate identity in `src/forksync/gitops/topology.py`,
  `transaction.py`, and `draft.py`; support only the ordinary rebase topology, with explicit
  argv, isolated Git config/environment, no hooks/signing/editors/autostash/submodule
  recursion/credential helpers, and intent before every mutation; add the forward-only
  migration for `batch`, `draft_state`, `candidate`, and their required `checkpoint` and
  `contract_version` parent storage (no production acceptance yet). Extend
  `tests/integration/test_v03_git_target_first.py`. FR-V0-040–FR-V0-043; data-model.md
  `batch`, `draft_state`, `candidate`, `operation`; depends V007.
- [ ] V009 [US4] Implement checkpoint eligibility input, promotion, ref/DB reconciliation,
  rollback, and crash recovery in `src/forksync/state/promotion.py`,
  `src/forksync/gitops/checkpoint.py`, and `src/forksync/gitops/recovery.py`; sequence
  eligibility → intent → ref → observed ref → SQLite commit → accepted; preserve accepted
  checkpoints; never lose unknown user work; add the forward-only migration for `checkpoint_promotion` and `run.start_checkpoint_id`;
  reuse V008 checkpoint storage. Extend
  `tests/integration/test_v03_git_target_first.py`. FR-V0-041–FR-V0-044; SC-V0-004;
  data-model.md `checkpoint`, `checkpoint_promotion`; depends V008.
- [ ] V010 [US1] Implement target-first endpoint selection and the two independent workload
  controls in `src/forksync/maintenance.py` and `src/forksync/evidence/collector.py`; start from
  the pinned target, compute net upstream change, surviving/replaced owners, APIs/callers,
  dependencies, conflicts, keepers, and deleted files; prefer direct adaptation when
  manageable; decompose internally before reducing the interval; evaluate a bounded set of
  earlier coherent endpoints only when interval evidence justifies it; consume supplied verified
  keeper/semantic evidence in V03 fixtures, using the real V013 import and V05 outcomes only
  when available. Unknown semantics require bounded investigation, not guessed feasibility. Produce
  `target_selected`, `assignment_decomposition`, `earlier_endpoint_selected`, `needs_evidence`,
  or `hold`; no per-commit model call, learning algorithm, or global route optimizer. Extend
  `tests/integration/test_v03_git_target_first.py` with the five required target-first fixture
  behaviors. FR-V0-010–FR-V0-016; SC-V0-005–SC-V0-009; data-model.md `batch`,
  `maintenance_outcome` (optional input from V05, not a V03 table dependency); depends V007.
- [ ] V011 [US4] Implement the initial-acceptance discriminator and generic onboarding path in
  `src/forksync/state/promotion.py` and `src/forksync/maintenance.py`; support
  `acceptance_kind=initial` with no base and no fabricated parent, and `migration` with an
  accepted base; use fixture eligibility only for isolated V03 promotion tests; do not claim a
  real initial checkpoint before V018. Extend
  `tests/integration/test_v03_git_target_first.py`. FR-V0-044; data-model.md `candidate`,
  `checkpoint`; depends V009.
- [ ] V012 [US4] Implement the V03 gate in `tests/integration/test_v03_git_target_first.py`:
  genuine clean and conflicting rebases, `HEAD != F0`/dirty/alias/unrelated-branch negatives,
  draft capture, controller commit, interrupted rebase and promotion, ref-created/DB-missing and
  DB/ref-missing reconciliation, rollback preserving accepted checkpoints, lease/child safety,
  and the five target-first fixture behaviors. FR-V0-040–FR-V0-044, FR-V0-010–FR-V0-016;
  SC-V0-004–SC-V0-009; milestone V03; depends V007–V011.

**V03 acceptance**: Synthetic Git and target-first evidence only. No real protected inference,
keeper acceptance, or historical claim is made here.

### Milestone V04 — Simple adaptation, validation, review, and checkpoint acceptance

**Included tasks**: V013–V019.
**Acceptance outcome**: A genuine conflict/adaptation receives a simple assignment, controller
validation, fresh independent review, bounded repair, and a real accepted initial or ordinary
checkpoint. No prepared-first-edit or full planning framework is required.

- [ ] V013 [US2] Implement contract/keeper import, deterministic impact evidence, and simple
  applicability in `src/forksync/evidence/collector.py`; import approved contract versions and
  keeper semantics without hardcoded filenames; collect old/new source, changed paths, deleted
  files, conflicts, callers, owners, tests, keepers, prior findings, and draft identity; store
  evidence metadata with the existing artifact owner; applicability uses source/dependency/
  contract/assertion/environment identity including deletions; uncertain applicability reruns
  the affected validation. Activate V008 `contract_version` storage and add `keeper` and
  `evidence`; V016 owns `keeper_validation` after `validation_definition` exists. Extend `tests/integration/test_v04_acceptance.py`.
  FR-V0-050, FR-V0-057; data-model.md `contract_version`, `keeper`, `keeper_validation`,
  `evidence`; depends V008.
- [ ] V014 [US2] Implement the deterministic simple assignment builder in
  `src/forksync/assignment/builder.py`; include exact repository/target or candidate/draft
  identity, authorized scope, relevant changes/conflicts, approved behavior/keepers,
  restrictions, validation commands, and acceptance requirements; store the actual prompt as an
  artifact; create an immutable new revision when a premise materially changes; allow the
  implementation agent to inspect source and choose the engineering solution; do not require a
  separated planning session, complete edit map, feasibility layer, or prepared first edit. Add
  the forward-only migration for `assignment` and `assignment_revision`. Extend
  `tests/integration/test_v04_acceptance.py`. FR-V0-050–FR-V0-053; depends V013.
- [ ] V015 [US2] Implement implementation execution, complete-work accounting, and bounded
  repair in `src/forksync/maintenance.py` and `src/forksync/runtime/sessions.py`; use the
  supported ordinary prompt path; a completed assistant turn is not a completed scope; allow
  bounded local investigation and correction inside the authorized scope; if evidence
  invalidates the decision or scope, return to a new assignment revision; do not require a
  first-edit pattern. Extend `tests/integration/test_v04_acceptance.py`. FR-V0-051–FR-V0-054;
  depends V014.
- [ ] V016 [US2] Implement operator-owned validation policy, exact argv execution, and keeper
  integrity in `src/forksync/validation/policy.py`, `runner.py`, and `keepers.py`; execute
  approved argv/cwd without a shell, preserve real exit codes and raw output, reject
  candidate-controlled commands and zero-selected mandatory keeper selectors, include deleted
  files in applicability, and require operator authority plus independent assertion-preserving
  approval for a validation-definition change. Add the forward-only migration for
  `validation_definition`, `validation_run`, and `keeper_validation`. Extend
  `tests/integration/test_v04_acceptance.py`. FR-V0-054–FR-V0-057; SC-V0-002; depends V013.
- [ ] V017 [US2] Implement fresh independent read-only review, typed findings, HOLD, and
  targeted repair in `src/forksync/validation/review.py`; the review session is not the
  implementation session, cannot edit, invoke shell, or mutate Git; the verdict is advisory; a
  critical/security finding or inconclusive result is not a pass; close only affected findings
  and keep unresolved findings open. Add the forward-only migration for `review`, `finding`, and
  `hold`. Extend `tests/integration/test_v04_acceptance.py`. FR-V0-054; SC-V0-002–SC-V0-003;
  depends V015, V016.
- [ ] V018 [US2] Implement acceptance eligibility and real initial/ordinary checkpoint
  onboarding in `src/forksync/validation/acceptance.py` and
  `src/forksync/state/promotion.py`; bind eligibility to the committed candidate, approved
  contract, all keepers, review closure, execution profile, lease, and no blocking ambiguity;
  perform real initial acceptance with `acceptance_kind=initial`, no fabricated parent, exact
  U0/F0/tree identity, approved contract/keepers, targeted missing validation/review, and the
  existing promotion mechanism; reject an ordinary migration candidate without an accepted
  base; permit ordinary rebase only after initial acceptance. Extend
  `tests/integration/test_v04_acceptance.py`. FR-V0-044, FR-V0-054–FR-V0-057; SC-V0-002–
  SC-V0-003; depends V009, V011, V016, V017.
- [ ] V019 [US2] Implement the V04 gate in `tests/integration/test_v04_acceptance.py`: a
  genuine conflicting rebase, semantic adaptation, keeper preservation, weak/deleted/relocated
  keeper negatives, deleted-file applicability, candidate-controlled validation rejection,
  validation-definition change approval, fresh review, bounded repair, exact candidate binding,
  and real initial plus ordinary checkpoint acceptance. FR-V0-050–FR-V0-057; SC-V0-002–
  SC-V0-003; milestone V04; depends V013–V018.

**V04 acceptance**: Real initial acceptance and ordinary checkpoint promotion on synthetic
repositories. No real protected inference claim is added by this milestone alone.

### Milestone V05 — Autonomous loop, basic adaptation, and operator CLI

**Included tasks**: V020–V023.
**Acceptance outcome**: One controller-owned loop advances a synthetic fork autonomously through
the real supported runtime, reports actionable HOLD/status, keeps projects isolated, and records
basic outcomes without a calibration engine.

- [ ] V020 [US1] Implement the single controller-owned maintenance loop and typed outcomes in
  `src/forksync/maintenance.py`; sequence authorize/onboard → pin target → select endpoint →
  rebase → adapt → validate → review → repair/accept → next/HOLD; reject unknown transitions;
  bound repair loops and detect repeated findings or lack of progress; do not encode every
  reasoning action as a durable state or build a general workflow engine. Extend
  `tests/integration/test_v05_loop.py`. FR-V0-001–FR-V0-004, FR-V0-070–FR-V0-071;
  SC-V0-001; depends V018, V010.
- [ ] V021 [US6] Implement the operator CLI lifecycle and actionable status in
  `src/forksync/cli.py`; support init, plan, run, status, interrupt, resume, recover, and thin
  runtime register/verify commands reusing accepted S01 registration;
  `status` reports the exact stage, unresolved obligation, initial-acceptance state, current
  interval/assignment, lease, profile, and next permitted action without database inspection;
  enforce project isolation and alias-safe mutation; return exit 3/HOLD for unsupported
  governance automation or missing mandatory infrastructure. Extend
  `tests/integration/test_v05_loop.py`. FR-V0-003, FR-V0-062, FR-V0-070–FR-V0-072;
  SC-V0-011; depends V020.
- [ ] V022 [US5] Implement basic maintenance outcomes and simple independent adjustments in
  `src/forksync/outcomes.py`; record supported profile, interval, assignment scope, accepted
  progress, duration, available token/cost, repair attempts, human interventions, and failure
  category; unavailable values remain null; keep a valid batch when only an assignment is
  oversized; select an earlier endpoint only on interval-level evidence; grow only after
  accepted manageable work; enforce or honestly report hard limits. Add the forward-only
  migration for `maintenance_outcome`. Extend `tests/integration/test_v05_loop.py`.
  FR-V0-060–FR-V0-064; depends V020.
- [ ] V023 [US1] Implement the V05 gate in `tests/integration/test_v05_loop.py` with two
  distinct evidence legs: a synthetic autonomous end-to-end run (no real inference required)
  and a complete supported workflow run through the real runtime and selected profile. Verify
  target-first selection, keeper preservation, controller validation/review/acceptance, zero
  routine human confirmations, actionable HOLD, multi-project isolation, and basic outcome
  records. A simulated runtime cannot satisfy the protected leg; synthetic evidence cannot
  satisfy the historical layer. FR-V0-001–FR-V0-016, FR-V0-060–FR-V0-072; SC-V0-001–SC-V0-011;
  milestone V05; depends V019–V022.

**V05 acceptance**: The synthetic product path is complete. Historical acceptance is not claimed.

### Milestone V06 — Real historical OpenCode demonstration

**Included tasks**: V024–V026.
**Acceptance outcome**: The ordinary product path is exercised on a frozen, nontrivial historical
OpenCode interval on an authorized dedicated checkout, producing an independently accepted
advance or an honest HOLD.

- [ ] V024 [US1] Implement read-only historical input freeze and authorized-checkout
  verification in `src/forksync/maintenance.py`; select and record the reachable consecutive
  upstream interval, actually accepted starting upstream/fork pair, bounded benchmark endpoint
  separate from the extended target, complete approved contract/keepers or an explicitly
  approved derivative contract, revision-appropriate validation definitions, evidence-reuse
  applicability, and the dedicated checkout identity; do not mutate Git or treat read-only
  discovery as mutation authority; do not create worktrees. Extend
  `tests/historical/test_v06_historical.py`. FR-V0-092–FR-V0-093; depends V023.
- [ ] V025 [US1] Execute the ordinary historical maintenance run in
  `src/forksync/maintenance.py` on the verified dedicated checkout using the selected profile;
  perform genuine rebase, adaptation if needed, controller validation, fresh independent
  review, repair, and checkpoint acceptance through the existing path; record exact interval,
  starting/ending identities, keepers, human interventions, duration, available tokens/cost,
  repairs, and failure category; never use a replay engine, synthetic substitute, or the active
  development checkout destructively. Extend `tests/historical/test_v06_historical.py`.
  FR-V0-090–FR-V0-095; SC-V0-012; depends V024.
- [ ] V026 [US1] Implement the V06 gate and historical report in
  `tests/historical/test_v06_historical.py`; independently accept the produced advance or report
  HOLD with the exact missing prerequisite; reject a documentation-only transition, generated
  plan, successful invocation, unaccepted candidate, or synthetic pass; record measured human
  intervention and the actual execution profile. FR-V0-090–FR-V0-095; SC-V0-012; milestone V06;
  depends V025.

**V06 acceptance**: SC-V0-012 is established or honestly HOLD. An honest HOLD does not authorize
final V0 acceptance PASS.

### Milestone V07 — Operator documentation and final V0 acceptance

**Included tasks**: V027–V030.
**Acceptance outcome**: The tool is operable and documented; final V0 acceptance reports every
active requirement, the real evidence, and every unproven obligation.

- [ ] V027 Implement concise operator documentation and quickstart validation in
  `docs/operator-guide.md`, `docs/architecture.md`, `docs/security-boundary.md`, and
  `docs/maintenance-policy.md`; document configuration, selected profile, CLI, recovery, trust
  boundary, unsupported mechanisms, maintenance policy, and evidence obligations without
  hardcoded project architecture. Add `tests/integration/test_v07_acceptance.py` quickstart
  checks. FR-V0-003, FR-V0-072, FR-V0-080–FR-V0-084; SC-V0-013; depends V023.
- [ ] V028 Implement the final V0 acceptance matrix and Convergence/HOLD report in
  `docs/acceptance-matrix.md` and `src/forksync/maintenance.py` or an existing CLI path; verify
  every FR-V0/SC-V0, accepted checkpoints, keeper coverage, target-first fixtures, security
  controls, isolation, and mandatory historical evidence; distinguish observed, estimated, and
  unexecuted obligations; do not PASS while SC-V0-012 or any other mandatory evidence is
  unresolved; do not accept checked tasks or model reports as evidence. Extend
  `tests/integration/test_v07_acceptance.py`. FR-V0-090–FR-V0-096; SC-V0-013; depends V023
  for implementation; final PASS requires accepted V026 evidence.
- [ ] V029 Implement the project-independence and no-deferred-prerequisite audit in
  `tests/unit/test_project_independence.py`; prove the core does not hardcode OpenCode, Splash,
  mlx-dspark, a provider/model, a benchmark, or machine-specific paths; prove V0 does not depend
  on calibration, focus, registered commands, or a replay engine. FR-V0-005, FR-V0-063,
  FR-V0-095; depends V023.
- [ ] V030 Implement the V07 gate in `tests/integration/test_v07_acceptance.py`: documented
  configuration and CLI, quickstart scenarios actually supported, project independence,
  unproven-obligation reporting, bootstrap retirement/ordinary-controller operation, and the
  final acceptance decision. Final PASS requires all mandatory evidence including SC-V0-012.
  FR-V0-080–FR-V0-096; SC-V0-013; milestone V07; depends V027–V029.

## 5. Dependencies and Execution Order

```text
S00 (accepted) -> S01 (accepted) -> V02 (V001–V006)
                                   |
                                   v
V03 (V007–V012) -------------------+----> V04 (V013–V019) -> V05 (V020–V023)
                                                                   |
                                                                   v
                                                         V06 (V024–V026)
                                                                   |
                                                                   v
                                                         V07 (V027–V030)
```

- V02 has no Git dependency. It completes the minimal protected prompt path.
- V03 has no model dependency; synthetic Git and target-first fixtures are deterministic.
- V04 requires V02 for implementation/review sessions and V03 for draft/candidate/promotion.
- V05 requires V04 and V02. V06 requires V05 and the frozen historical inputs plus the authorized
  dedicated checkout.
- V07 requires V05 for implementation/reporting; final PASS requires V06/SC-V0-012 or an honest
  HOLD that withholds PASS.

Within V02, V001 precedes V002/V003; V004 follows V003; V005 follows V001–V004; V006 consumes all.
Within V03, V007 → V008 → V009; V010 can start after V007; V011 follows V009; V012 consumes all.
Within V04, V013 → V014 → V015; V016 can start after V013; V017 follows V015/V016; V018 follows
V009/V011/V016/V017; V019 consumes all.
Within V05, V020 → V021/V022; V023 consumes V019–V022.
Within V06, V024 → V025 → V026.
Within V07, V027/V028/V029 may proceed after V023; V030 consumes those results and the
actual V026 result or explicit historical HOLD. Only final PASS requires accepted V026 evidence.

Do not reintroduce a deferred mechanism as a prerequisite. Do not treat a task as a model call
count. Do not mutate a shared owner concurrently without serializing the actual edits.

## 6. Test and Gate Policy

- S00/S01 accepted test modules remain intact. Their accepted evidence and S00 documentation
  remain the historical record; this revision does not rewrite them.
- New V0 gates use `tests/support/v0_gate.py` (`TestLoader`/`TestResult`) to record exact selected
  tests, results, source identity, and required real integration observations. Do not parse
  human-readable unittest output into a classification system.
- V0 gate modules are milestone scenarios, not one module per feature:
  - `tests/runtime/test_v02_protected_path.py`;
  - `tests/integration/test_v03_git_target_first.py`;
  - `tests/integration/test_v04_acceptance.py`;
  - `tests/integration/test_v05_loop.py`;
  - `tests/historical/test_v06_historical.py`;
  - `tests/integration/test_v07_acceptance.py`.
- Focused unit tests may be added where a small deterministic invariant is clearer than a large
  scenario, but no target test count, test-module-per-feature rule, or nested rerun is required.
- Arbitrary maintained-project validation uses approved argv, cwd, exit code, raw output, and
  policy. Do not build a universal test-framework output interpreter.
- Combine meaningful invariants into integration scenarios. Keep decisive security, Git
  recovery, keeper, authorization, and evidence-integrity negatives. An omitted test must have
  an applicability or consolidation rationale.
- Real protected inference and historical observations must be recorded as observed evidence.
  Simulated transport, `tlsCaMode=bundled` alone, HTTP 204, a model PASS, or a checked box does
  not establish real inference or historical acceptance.

## 7. Coverage

### Functional requirements

| Active requirements | Tasks | Primary acceptance |
| --- | --- | --- |
| FR-V0-001–FR-V0-005 | V020, V021, V029 | SC-V0-001, SC-V0-013 |
| FR-V0-010–FR-V0-016 | V010, V012, V023 | SC-V0-005–SC-V0-009 |
| FR-V0-020–FR-V0-030 | V001–V006 | SC-V0-010 |
| FR-V0-040–FR-V0-044 | V007–V009, V011, V018 | SC-V0-003, SC-V0-004 |
| FR-V0-050–FR-V0-057 | V013–V019 | SC-V0-002, SC-V0-003 |
| FR-V0-060–FR-V0-064 | V022 | SC-V0-011 |
| FR-V0-070–FR-V0-072 | V020, V021 | SC-V0-001, SC-V0-011 |
| FR-V0-080–FR-V0-084 | V006, V030 | SC-V0-013 |
| FR-V0-090–FR-V0-096 | V026, V028, V030 | SC-V0-012, SC-V0-013 |

### Success criteria

| Criterion | Decisive task(s) | Layer |
| --- | --- | --- |
| SC-V0-001 | V023 | Synthetic + real protected runtime |
| SC-V0-002 | V016, V017, V019 | Synthetic |
| SC-V0-003 | V018, V019, V023 | Synthetic |
| SC-V0-004 | V004, V009, V012 | Synthetic |
| SC-V0-005–SC-V0-009 | V010, V012, V023 | Synthetic target-first fixtures |
| SC-V0-010 | V005, V006, V023 | Real protected runtime |
| SC-V0-011 | V021, V023 | Synthetic multi-project |
| SC-V0-012 | V024–V026 | Real historical |
| SC-V0-013 | V027–V030 | Documentation + evidence |

### Clarifications, corrections, and deferred scope

| Item | Tasks / status |
| --- | --- |
| CL07 V0 revision | This inventory and `v0-scope-revision.md` |
| CL01 isolation | V021; transfer deferred |
| CL02 simple outcomes | V022; replay deferred |
| CL03 synthetic/protected/historical layers | V023, V026, V028 |
| CL04 pre-dispatch authorization/identity | V002–V006 |
| CL05 checklist semantics | V028, V030 |
| CL06 simple assignment default | V014–V015 |
| FR-233/SC-017/SC-019 revision | V005, V023, V025–V026 |
| Deferred focus/commands/calibration | Not in active tasks; must not block V0 |

## 8. Structural Validation

| Check | Result |
| --- | --- |
| Accepted history preserved | PASS — 18 original tasks remain checked with original text and provenance. |
| New task IDs unique and sequential | PASS — V001–V030, no duplicate or gap. |
| Every unimplemented original task dispositioned | PASS — `v0-scope-revision.md` §5 covers T014–T045 and T051–T115; §2 summarizes. |
| Active requirement coverage | PASS — All 56 defined FR-V0 requirements (sparse numbering) mapped to tasks and SC-V0-001–SC-V0-013. |
| Deferred prerequisites absent | PASS — no V0 task requires calibration, focus, registered commands, command expansion, or a replay engine. |
| Target-first before useful maintenance | PASS — V010/V012 precede V020/V023. |
| Security and recovery preserved | PASS — V001–V006, V007–V009, V012, V018. |
| Historical acceptance non-vacuous | PASS — V024–V026 require real accepted inputs and advance; HOLD withholds final PASS. |
| Test practice simplified | PASS — milestone scenarios and a small structured runner; no per-feature module rule or output parser. |
| No implementation/Git change by this revision | PASS — documentation only. |

## 9. Notes

- A checked task is not acceptance. Every milestone requires independent review and recorded
  evidence. No implementation agent may accept its own work.
- Preserve S00/S01 code, tests, evidence, and task markers. Do not retroactively reinterpret
  their acceptance under Constitution 2.0.0.
- A task is not a model invocation. Use the largest coherent implementation assignment that
  the selected model can complete reliably.
- Do not add mandatory planning, prepared first edits, feasibility layers, proposal schemas, or
  assignment-turn hierarchies merely because the old plan named them.
- Do not claim deferred mechanisms are implemented, accepted, or waived failures.
- Unsupported mechanisms must be denied or reported unsupported with an actionable result.
- An honest SC-V0-012 HOLD is not historical acceptance and cannot authorize final V0 PASS.
- No task authorizes a contract change, a waiver, a Git mutation by a coding agent, an automatic
  worktree, an automatic publication, or a model-controlled state transition.
