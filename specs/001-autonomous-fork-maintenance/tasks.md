# Tasks: ForkSync v0.1 — Two-Stage Delivery

**Feature directory**: `specs/001-autonomous-fork-maintenance`

**Input**: [spec.md](spec.md), [plan.md](plan.md), Constitution 2.0.0

**Approved identities**:

| Document | SHA-256 |
| --- | --- |
| `spec.md` | `3472be24a85cb592271cd5c901f877fca400a8a653550b620ba29eafee02d3a5` |
| `plan.md` | `b71d4f5e3487845d3c80e0ac58a14d6a4cc423f9994a2d4ee59da2499c03b48f` |
| `.specify/memory/constitution.md` | `c252880ff122629018a830da9f945ff40d47b3021cf95622d168c233ef821a7d` |

**Status**: Two-stage delivery revision. This resolves the Analyze findings A01–A08 and X01–X04.
Stage A is an independently useful product but not full v0.1 convergence. Stage B completes the
remaining approved v0.1 contract. Analyze and implementation are not authorized by this file.

**Transition boundary**: Replace the V0 PoC's active responsibilities with one compact `forksync`
package and CLI. Preserve the PoC in Git history and the design-history archives. Do not create a
second active package, dual controller, compatibility facade, duplicate PoC archive, temporary
fixed-commit selector, alternative Git engine, or PoC database migration.

**Tests**: Behavioral acceptance checks, not one test per requirement. Independent review is
required at the validation/acceptance and historical gates, not after every checklist task.

## Stage A — Directed ForkSync

**Product outcome**: Working fork maintenance on an operator-selected upstream endpoint. The
operator supplies the accepted pair, selected endpoint, and optionally a later ultimate target
(defaulting to the selected endpoint). The planner assesses the selected endpoint and relevant
final architecture before expensive implementation and may return an actionable HOLD with
rationale. Automatic discovery or selection of alternative endpoints is not required.

**Stage A implementation slices (maximum four)**:

| Slice | Tasks | Working outcome |
| --- | --- | --- |
| **S1** | T001–T008 | Transition guard, compact shared primitives, complete native OpenCode boundary, authority, sessions, role controls, M1 acceptance |
| **S2** | T009–T012 | Merge-tree/commit-tree engine, compact durable state, lock, pending effect, recovery, ref transitions, M2 acceptance |
| **S3** | T013–T019 | Selected-endpoint feasibility, coherent assignments, validation feedback, configurable slice review, ordinary and initial acceptance, single-endpoint controller, usable CLI, interrupt/resume |
| **S4** | T020–T022 | First 63-commit historical fixture, actual accepted advance, Stage A convergence |

**Stage A acceptance**: An actual independently accepted historical advance through the ordinary
product path using one approved non-frontier model across roles. HOLD is a bounded operational
result but not Stage A success. The 63-commit fixture is acceptance evidence, not a hardcoded
product assumption.

**Stage A limitations**: No autonomous endpoint discovery/selection, no earlier-endpoint fallback,
no multi-batch orchestration, and no later-target reassessment. The operator may select another
endpoint; retained provisional work is preserved, new endpoint drafts originate from the latest
accepted pair, and prior work is reusable only after applicability is re-established.

## Stage B — Autonomous ForkSync

**Product outcome**: Complete the remaining approved v0.1 requirements on the permanent Stage A
batch path. Stage B adds autonomous target-first endpoint discovery and selection, bounded history,
architectural feasibility, actual earlier-endpoint fallback, multi-batch execution, reassessment of
the original target, applicability-gated reuse of retained work, non-resetting run budgets, and
multi-batch recovery. It completes FR-V01-031–033 and SC-V01-019, including executable fallback
histories and the distinction between controller mechanics and real-model semantic planning.

**Stage B provisional groups** (not a prematurely fixed slice schedule):

| Group | Tasks | Working outcome |
| --- | --- | --- |
| **B1** | T023 | Autonomous endpoint discovery/selection and feasibility |
| **B2** | T024–T025 | Multi-batch orchestration, fallback, reassessment, retained work, multi-batch recovery |
| **B3** | T026 | 852-commit measured operation and full v0.1 convergence |

Stage B reuses the permanent Stage A controller, Git engine, store, and CLI. The extended target
`9e65f320a08ceb93528a22d718a4b3504a6a09b5` is run subsequently without an operator-prescribed
intermediate endpoint and remains non-prerequisite for the first usable release.

**Task count**: 26 total — Stage A 22 (Setup 1, Foundational 2, US2/M1 5, US3/M2 4, US1/M3 core 5,
US4/M3 operator 2, US1/M3 historical 2, Stage A convergence 1); Stage B 4 (US1 3, US4 1).

---

## Phase 1: Setup

- [X] T001 Verify the transition guard in `src/forksync/` and `tests/` before any legacy replacement:
  capture exact Git commit/tree/blob identities for the production and test content being replaced
  — the design-history manifests cover historical documents, not production/test retention —
  confirm there are no unknown operator changes, and record the replacement/deletion order. Do not
  duplicate the PoC, create a second package, or migrate the PoC database. Acceptance: actual
  production/test content is recoverable from Git; unknown changes produce HOLD; no legacy file is
  removed before its replacement passes. FR-V01-080–081; SC-V01-015–016.

---

## Phase 2: Foundational

**Purpose**: Minimal shared primitives and test controls. No compatibility layer or full schema.

- [X] T002 Implement compact typed outcomes, project inputs, and maintenance-document loading in new
  active modules `src/forksync/outcomes.py`, `src/forksync/project_inputs.py`, and
  `src/forksync/knowledge.py`; do not rewrite legacy `src/forksync/config.py` or
  `src/forksync/errors.py` while their consumers exist, and do not add a compatibility facade or
  projection layer. Load Contract/Keepers/Seams identities, selected native profile/provider/model/
  variant/role, approved validation entry points, and limits; fail closed on missing or ambiguous
  authority. Add `tests/unit/test_compact_primitives.py` and `tests/unit/test_knowledge.py`.
  Acceptance: new code uses the new modules; valid inputs load deterministically; missing docs,
  unauthorized profiles, and contradictory limits fail closed. FR-V01-010–012, FR-V01-040–042,
  FR-V01-060; SC-V01-013.
- [X] T003 [P] Add small runtime test support in `tests/support/runtime_fixture.py`: bounded
  stdio ready URL/auth/process/session/message/pagination/interruption controls, plus a loopback
  scripted provider exercising the actual executable. Extract relevant request handlers, not the
  legacy indefinite text-listener lifecycle. Keep scripted controls distinct from real configured
  inference; a fake server cannot prove native tool authority. No Git fixture until T010.
  Acceptance: decisive positive/negative M1 checks and bounded resource cleanup.
  FR-V01-040–044, FR-V01-070; SC-V01-005, SC-V01-007.

---

## Phase 3: User Story 2 — Trusted Native OpenCode Execution / Stage A S1

**Goal**: Complete native protected execution before the controller exists.

**Independent Test**: Selected executable preflight; actual planning, implementation, and review
turns; two-assignment continuation; prior-turn rejection/pagination; authoritative tool authority
including Code Mode; credential exclusion; fail-closed interruption.

- [X] T004 [US2] Implement the compact native OpenCode boundary in
  `src/forksync/runtime/native.py`: selected executable hash/version identity,
  `serve --stdio --hostname 127.0.0.1 --port 0`, JSON ready URL, literal loopback, authenticated HTTP,
  `/api/info` PID/TLS checks, stdout/stderr drain, bounded startup, stdin-close shutdown, and
  owned-process verification. Use OpenCode source revision
  `33681ab40c65a3d62a33ad35f25e6a5f0fff772c`, especially
  `packages/cli/src/server-process.ts`; extract only small mechanics from
  `src/forksync/runtime/identity.py`, `launch.py`, `http.py`, and `tests/runtime/test_http.py`. Do
  not reuse registration, readiness, command discovery, or provider projection. Add
  `tests/runtime/test_native_boundary.py`. Acceptance: authenticated 200, unauthenticated 401,
  PID/TLS match, clean stdin exit, and wrong binary/URL/auth/owner fail closed. FR-V01-041–044;
  SC-V01-007, SC-V01-012.
- [X] T005 [P] [US2] Implement trusted profile and pre-dispatch authority in
  `src/forksync/runtime/authority.py`: private native configuration/state, project-configuration
  disable, and authorization of runtime/profile identity, provider route, role, permissions,
  provider/model/variant, and applicable trusted configuration before inference; account for system
  and macOS managed configuration; reject candidate or ambient authority expansion; exclude
  credentials/authentication data from prompts, model-visible evidence, logs, status, and exports;
  configure native implementation-first agent `system` instructions. Use OpenCode
  `packages/schema/src/config/agent.ts`, `packages/core/src/config/plugin/agent.ts`,
  `packages/core/src/permission.ts`, and `packages/core/src/config/discovery.ts`; extract from
  `src/forksync/runtime/authorization.py` and `config_isolation.py`. Add
  `tests/runtime/test_authority.py`. Acceptance: allowed profile passes; unauthorized route, role,
  model, permission, or profile fails; project/system config cannot expand authority; native
  `system` field applies. FR-V01-040–044, FR-V01-050; SC-V01-007, SC-V01-013.
- [X] T006 [US2] Implement the protected session protocol in
  `src/forksync/runtime/session.py`: session creation with agent/model/permissions; ordinary
  prompt, wait, interrupt, and running-session observation; descending message pagination with
  opaque `cursor.next`, unchanged type filter, and inbox exclusion; earlier-message rejection;
  exact current-turn attribution; and implementation-session continuation across two distinct
  assignments with different write scopes. After attributed completion, no pending input/approval
  and quiescence, PATCH the full next permissions array, require 204 and exact GET readback of
  session identity and ordered rules before dispatch. Ambiguous updates block dispatch until
  reconciled. Reuse the native session export mechanism and keep records recoverable on HOLD.
  Use OpenCode `packages/protocol/src/groups/session.ts`,
  `packages/server/src/handlers/session.ts`, `packages/server/src/handlers/message.ts`, and
  `packages/protocol/src/groups/message.ts`; extract from `src/forksync/runtime/sessions.py` and
  `http.py`. Add `tests/runtime/test_session_protocol.py`. Acceptance: a prior turn cannot satisfy
  the current request; cursor rules are enforced; two assignments continue one implementation
  session; ambiguous interruption fails closed. Use native compaction and background behavior;
  M1 uses in-memory attempt records, with durable restart reconciliation in S2/S3. Do not implement
  custom compaction. FR-V01-044, FR-V01-050–052; SC-V01-006.
- [X] T007 [US2] Implement protected role turns and authoritative tool evidence through
  `src/forksync/runtime/session.py` and `authority.py`: actual planning, implementation, and fresh
  read-only review turns; deterministic positive/negative evidence across the actual exposed tool
  catalog, including direct tools, Code Mode, and equivalent execution paths — absence of one direct
  edit tool is not proof; implementation may edit approved paths; planner/reviewer cannot edit,
  invoke Git/shell, reach external resources, or modify trusted state. Add
  `tests/runtime/test_role_authority.py` and protection evidence. Distinguish scripted-provider
  controls from real configured non-frontier-model inference; verify credential exclusion.
  Acceptance: tool controls are decisive across all exposed authority paths; a model self-report is
  insufficient; deny execute in every role, disable opencode.tools and formatter, and verify actual
  direct-tool catalogs. In one implementation session prove A-only edit, then B-only edit after
  replacement/readback, with old-scope and sentinel bytes unchanged; exercise native compaction
  without a custom compaction mechanism. Reject ambiguous, wildcard, symlink or hard-link edit
  targets and incompatible filesystem case semantics. No fallback, title-model, compaction-model,
  shell, or Git authority leak.
  FR-V01-043–044, FR-V01-051; SC-V01-005–006.
- [X] T008 [US2] Run the M1 execution gate and complete the runtime transition: use the selected
  dev-v2.4.2 executable (keep the old pin intact; do not transfer executable-specific evidence),
  record hash/version, authenticated `/api/info` 200, unauthenticated 401, PID/TLS, stdin exit 0,
  planning/implementation/review turns, two-assignment continuation, attribution/pagination,
  role/tool authority including Code Mode, interruption/fail-closed behavior, and credential
  exclusion. Retire obsolete active runtime modules/tests (`registration.py`, `readiness.py`, old
  command discovery/projection, compatibility tests) once their consumers no longer use them. Add
  `tests/runtime/test_m1_acceptance.py` and ordinary M1 acceptance evidence under
  `evidence/forksync-v0.1-m1-*/`.
  Acceptance: M1 passes; a HOLD is recorded as bounded evidence but is not a pass and blocks S3+
  and Stage B; one runtime owner remains; no custom provider adapter, compaction, or Spec Kit
  runtime; no full-SQLite claim. FR-V01-040–044, FR-V01-050–052, FR-V01-080–081; SC-V01-005–007,
  SC-V01-015.

---

## Phase 4: User Story 3 — Net-Delta Git and Behavior Preservation / Stage A S2

**Goal**: Complete the controller-owned draft, durable recovery, and ref transition path.

**Independent Test**: Synthetic Git histories and interruption boundaries; exact `merge-tree`
evidence, provisional commits, unreachable stage-object retention, one pending effect, safe
rollback/retry, ambiguous HOLD, preserved attempts, accepted-ref CAS, original branch untouched.

- [X] T009 [P] [US3] Implement the compact operational store in `src/forksync/store.py`: one small
  SQLite schema for project authority/checkpoint, run/target/endpoint attempts/branch, retained
  provisional work, assignment/attempt/session identity, obligations/findings/progress, one
  outstanding pending effect, and accepted candidate/evidence; WAL/foreign keys/forward-only minimal
  setup; canonical repository OS lock. Do not build the old 32-table schema, lease manager, generic
  journal, artifact platform, or PoC migration. Add `tests/state/test_store.py`. Acceptance: restart
  reads, alias-safe lock, one pending effect, contradictory observations preserved, unknown schema
  HOLD. FR-V01-060–063; SC-V01-009–011, SC-V01-015.
- [X] T010 [P] [US3] Implement the net-delta Git engine in `src/forksync/git_engine.py`: verify the
  authorized checkout and exact accepted pair/selected endpoint before any mutation. Supply the
  disposable Git fixture (`tests/support/git_fixture.py`) and bounded byte-safe Git reads and
  mechanical identity checks consumed by S3; parse merge-tree NUL output directly, not a legacy
  text-mode rebase index reader. Use exactly the
  approved `git merge-tree --write-tree --messages -z` command and 0/1/other exit handling; preserve
  result tree, exact `(path, mode, stage, object ID)` records, absent sides, typed messages, related
  paths; retain base/endpoint/fork/draft refs and explicitly retain otherwise unreachable stage
  objects; create the initial provisional commit via `git commit-tree` with the selected endpoint as
  sole parent; permit provisional slice chains and non-compiling states; create the final candidate
  with the endpoint as sole parent; leave the original fork branch, unknown changes, and publication
  state untouched. Mechanical fixture verification uses disposable repositories or read-only object
  inspection; do not mutate the authorized historical checkout or run historical inference before
  T020/T021. Add `tests/git/test_draft_engine.py`. Acceptance: exact tree/stage evidence when the
  environment matches; rename nuance preserved; no rebase/cherry-pick/patch fallback; no
  worktree/push/publication; no SQLite source duplication. FR-V01-020–027, FR-V01-005;
  SC-V01-002–004, SC-V01-011.
- [X] T011 [US3] Integrate `git_engine.py` with `store.py` for durable recovery and promotion: persist
  one pending external-effect intent with expected old/new refs before branch/ref effects; reconcile
  interruption; support continuation of a safe existing draft from the last applicable provisional
  anchor when durable state and effects reconcile; support rollback of a failed assignment and fresh
  implementation-session evidence; preserve abandoned endpoint attempts; promote the exact candidate
  through accepted-ref CAS then SQLite completion; reconcile pending promotion on restart; unexpected
  ref identity produces HOLD; no unconditional destructive cleanup. New endpoint drafts originate
  from the latest accepted pair; earlier work is reusable only after applicability is established.
  Add `tests/integration/test_m2_recovery.py` with interruption at draft, branch, ref-CAS, and
  promotion boundaries. S2 owns the single pending-effect record; S3 uses it for model turns and
  uncertain validation effects with S1 observations. Acceptance: no lost accepted checkpoint or
  safe provisional anchor, no blind
  replay, no unrelated branch/unknown-work mutation, exact ref/DB reconciliation. FR-V01-022–027,
  FR-V01-060–062; SC-V01-003, SC-V01-006, SC-V01-009–011.
- [X] T012 [US3] Run the M2 execution gate and complete the Stage A Git/state transition using
  synthetic/disposable repositories or read-only object verification, not the authorized historical
  checkout and not historical inference: clean and conflicted drafts, non-compiling provisional
  state, unreachable stage object, interruption at branch activation/ref CAS/promotion, safe
  provisional-anchor resume, recovered HOLD, retained endpoint attempt, unchanged original branch,
  and no worktree/push/publication. Retire obsolete active Git/state modules/tests only as their
  active consumers are replaced; do not add compatibility facades or a second controller. Add
  `tests/integration/test_m2_git.py` and evidence under `evidence/forksync-v0.1-m2-*/`. Acceptance:
  M2 passes; HOLD is bounded evidence and blocks S3+ and Stage B, not a pass; no dual
  controller/database; legacy removal only after retention is verified. FR-V01-020–027,
  FR-V01-060–063, FR-V01-080–081; SC-V01-002–004, SC-V01-009–011, SC-V01-015–016.

---

## Phase 5: User Story 1 — Directed Single-Endpoint Controller / Stage A S3

**Goal**: Deliver working maintenance on the operator-selected endpoint. Automatic endpoint
discovery/selection is Stage B and must not be implemented here.

**Independent Test**: Selected endpoint feasible or HOLD with rationale; coherent sequential
assignments; validation feedback; configurable slice review; bounded repair; progress/budget; initial
checkpoint acceptance; exact ordinary acceptance.

- [X] T013 [US1] Implement onboarding identity and authority in `src/forksync/projects.py`: verify
  the accepted upstream/fork pair, applicable approved Contract/Keepers/Seams, exact source identity,
  and available prior evidence; freeze Contract, keeper obligations, validation authority, and
  profile identities; prepare verified Keeper/Seam updates. Initial checkpoint acceptance is
  performed in T016 through the ordinary mechanism; do not claim initial acceptance here and do not
  build a separate onboarding acceptance path. Add `tests/integration/test_onboarding_identity.py`.
  Acceptance: supplied hash/ref/model PASS alone is insufficient; missing approval/authority HOLD;
  frozen identities cannot be weakened by the candidate. FR-V01-010–012, FR-V01-027, FR-V01-071;
  SC-V01-008, SC-V01-013, SC-V01-018.
- [X] T014 [P] [US1] Implement selected-endpoint feasibility and planning in
  `src/forksync/selected_endpoint.py`: assess the operator-selected endpoint and relevant final
  architecture before expensive implementation using accepted fork delta, net upstream changes,
  deletions/renames, conflict evidence, Contract/Keepers/Seams, and targeted source; allow direct
  adaptation or coherent decomposition at the same endpoint; return an actionable HOLD with
  rationale when the selected endpoint is unsuitable or wasteful. Verify an optional ultimate
  target's identity/ancestry and provide bounded owner/source evidence to the same planner; no
  second draft, mandatory additional planning turn or history search. Do not discover or select
  alternative endpoints, implement a fixed-commit selector, score routes, or add a second Git
  engine. Add `tests/integration/test_selected_endpoint.py`. Acceptance: selected endpoint
  feasible/decomposed or HOLD with concrete rationale; no alternative endpoint selection; no
  obsolete intermediate adaptation. FR-V01-030–031 (Stage A subset); SC-V01-010.
- [X] T015 [P] [US1] Implement assignment evidence and feedback in
  `src/forksync/assignment_plan.py` and `src/forksync/git_evidence.py`: exact draft/anchor identity,
  scope, Contract/Keepers/Seams, mechanical Git evidence, closure checks, and acceptance criteria;
  controller-provided latest accepted fork, upstream, conflict stages, and targeted history;
  narrowly authorized structured Git-object or approved-validation requests; actual validation
  failures return to the existing implementation session; implementation-first policy, optional
  prepared edits, proportionate slice review, non-compiling intermediate drafts. Use non-conflicting
  module names; do not edit or delete the legacy `assignment/` or `evidence/` packages yet. No
  generic command executor, tool framework, context hook, or semantic analyzer. Add
  `tests/integration/test_assignment_feedback.py`. Acceptance: no direct Git/shell, exact evidence
  binding, repair uses the same session. FR-V01-050–053, FR-V01-070; SC-V01-006, SC-V01-008,
  SC-V01-014.
- [X] T016 [US1] Implement validation, review, and acceptance in
  `src/forksync/candidate_validation.py` and `src/forksync/review.py`: controller-run approved checks
  with real exit status and bounded execution; candidate/source identity before and after validation
  and review; active-writer or validation-process uncertainty blocks advancement; keeper semantics
  and verified relocation; frozen acceptance authority; fresh read-only review; structured findings;
  bounded repair; exact final candidate and ref-CAS evidence; unavailable token/cost budgets reported
  as unavailable. Implement configurable independent slice review: fresh read-only context, completed
  scope review without requiring the entire provisional draft to compile, enabled for the initial
  historical run, and mandatory final independent review. Apply the same ordinary acceptance
  mechanism to the initial checkpoint (T013 identifies/freezes inputs; T016 accepts) and to ordinary
  candidates; no duplicate acceptance framework. Add
  `tests/integration/test_validation_acceptance.py` and `tests/integration/test_initial_acceptance.py`.
  Acceptance: weaker/removed keeper or expanded authority rejected; self-report insufficient; exact
  candidate not replaced; slice review configurable and initial-run enabled; no advancement under
  uncertain effects. FR-V01-013, FR-V01-026–027, FR-V01-051, FR-V01-070–075; SC-V01-001,
  SC-V01-003–004, SC-V01-008, SC-V01-014, SC-V01-018.
- [X] T017 [US1] Implement the Stage A single-endpoint controller loop in
  `src/forksync/maintenance.py`: use the operator-selected endpoint; run coherent sequential
  assignments; return validation feedback to the existing implementation session; perform
  configurable slice review; bounded repair; progress/stall detection; absolute budgets; actionable
  HOLD; report exact reached endpoint and partial/later-target status. Continue safe existing drafts
  from the last applicable provisional anchor; do not autonomously discover/select another endpoint
  or perform multi-batch fallback/reassessment. Distinguish early infeasibility, interval overload
  and infrastructure/authority failure; keep run budget separate from endpoint/session identity.
  Add `tests/integration/test_single_endpoint.py`.
  Acceptance: selected-endpoint advance or HOLD with evidence; no temporary selector; no automatic
  alternative endpoint; no silent batch shrink; no budget reset; controller mechanics tested without
  claiming Stage B semantic selection. FR-V01-001–005 (Stage A subset), FR-V01-030–033 (Stage A
  subset), FR-V01-060–062, FR-V01-072; SC-V01-009–011 (Stage A subset).
- [X] T018 [US4] Implement the Stage A CLI and status surface in `src/forksync/cli.py` over
  `src/forksync/store.py` and `maintenance.py`: `run` and `status` for the selected endpoint, plus
  onboarding and target pinning; JSON envelopes and stable exit codes; status reports stage, pending
  effect, obligation, endpoint/draft/candidate identity, budgets, HOLD, and next recovery action
  without database inspection; no cross-project leakage; alias-safe lock; explicit no-OS-sandbox/no-
  containment statement; unavailable token/cost budgets not represented as enforced. Add
  `tests/cli/test_status.py`. Acceptance: usable run/status; target-reached/partial/HOLD distinct;
  no DB inspection; no worktree/push/publication. FR-V01-003, FR-V01-060–062, FR-V01-072;
  SC-V01-010–012, SC-V01-014.
- [ ] T019 [US4] Implement Stage A `interrupt`, `resume`, and `recover` in `src/forksync/cli.py`,
  `maintenance.py`, and `store.py`: bounded interruption, quiescence evidence, no blind resend,
  pending-effect reconciliation, unknown ownership/change HOLD, continuation of a safe existing draft
  from the last applicable provisional anchor when reconciled, rollback of a failed assignment,
  fresh implementation session after rollback with failed-approach evidence, operator-selected
  endpoint retention, and safe recovery. Direct interruption to the verified active owner without
  waiting for its repository lock or becoming a second state writer; reuse S2 pending-effect
  records and S1 turn/quiescence observations. Prove a live interrupt while the lock is held and a
  restart after an ambiguous model turn. Multi-batch recovery is Stage B (T025). Add
  `tests/integration/test_operator_recovery.py` with model-turn and Git-effect interruption.
  Acceptance: timeout or interrupt acknowledgement is not proof; no blind replay; unknown changes
  HOLD; safe provisional progress is not lost; new endpoint drafts later start from the latest
  accepted pair. FR-V01-052, FR-V01-060–062; SC-V01-006, SC-V01-010–011, SC-V01-014.

**Checkpoint**: Stage A S3 is a usable single-endpoint controller/CLI on synthetic histories.
Coordinate replacement of `projects.py`, `maintenance.py`, `cli.py` and their legacy consumers;
retire superseded active modules and test-discovery dependencies once the new path passes and
retention is verified. Do not leave the cutover to S4. Verify native records/export and attempt
correlations remain accessible on success, HOLD and interrupt before S4 historical use. These
synthetic checks are ordinary acceptance evidence, not the Stage B operational corpus.

---

## Phase 6: User Story 1 — Stage A Historical Acceptance / S4

- [ ] T020 [US1] Create the Stage A historical fixture and authority checks in
  `tests/historical/test_first_acceptance.py` and `tests/fixtures/historical_checkout.py`: accepted
  upstream `7828491cc9d8e482eda4f7ca7bb2287fdbecca00`, accepted fork
  `75eac78b27f20096e95b832034208aab0882693f`, selected endpoint
  `73215c55ebba6ce79c4e8597e047eb024ea64bb5`, 63 upstream commits, 4 conflict paths, 11 stage
  records, result tree `fc614b15d61330d26429451d383e1c1b7493d8a2`, approved
  Contract/Keepers/Seams, and approved validation commands. Verify the exact starting checkpoint and
  applicable keeper obligations; the fixture is evidence, not a product assumption. Do not execute
  the historical run during Tasks generation. Acceptance: fixture identities/validation authority
  exact; missing approval/authority HOLD. FR-V01-010–013, FR-V01-070–075; SC-V01-001, SC-V01-008,
  SC-V01-017.
- [ ] T021 [US1] Execute the Stage A historical acceptance on the authorized checkout: exact
  final-shaped candidate, approved keeper validation commands actually executed on that candidate,
  configurable slice review enabled for this initial run, fresh independent review, exact reached
  upstream and target/partial/HOLD, and evidence under `evidence/forksync-v0.1-stage-a-*/`. This
  operational-evidence regime applies to every actual Stage A maintenance run on a real maintained
  repository, not only this 63-commit fixture. Preserve every associated OpenCode session ID,
  including failed, interrupted, abandoned, and review sessions; native session exports, prompts,
  responses, and tool calls through the existing OpenCode listing/export APIs before ephemeral
  runtime teardown; runtime logs and available inference timings, token usage, and cost observations;
  correlations to the selected endpoint, ultimate target, accepted baseline, assignments, and actual
  outcomes; actual validation logs, findings, abandoned drafts, rollback, HOLD, and operator
  interventions. Exclude ForkSync development and synthetic S1–S3 test sessions from this operational
  corpus; ordinary development acceptance evidence remains as already required. Use
  `RuntimeHTTPClient.export_session()` only as the extraction reference; exclude
  credentials/authentication data and explicitly identify incomplete or unavailable observations.
  Do not add a duplicate session database, event-stream framework, analytics platform,
  development-session collector, or automatic extraction subsystem. Use only actual approved entry
  points; do not accept historical selectors or prior results as current evidence. Disclose any 016
  Keepers/Seams assistance and keep the packaged Desktop release exception open; the 852-commit run
  is not a prerequisite. Acceptance: an independently accepted advance is required for Stage A
  success; HOLD is a bounded operational result but not Stage A success; original branch unchanged;
  Stage A operational evidence is locally retained. FR-V01-070–075; SC-V01-001, SC-V01-008,
  SC-V01-014, SC-V01-017–018.
- [ ] T022 Run Stage A convergence, not full v0.1 convergence: verify all applicable Stage A gates and
  current evidence; re-execute only checks whose premises changed or whose evidence is missing; do not
  repeat sufficient real inference, historical work, or independent reviews merely at the boundary.
  Ensure HOLD is not treated as Stage A acceptance; verify S3 completed the active PoC cutover;
  remove only concrete residual obsolete dependencies if found. Ensure one active `forksync`
  package/CLI, no dual
  controller, compatibility facade, duplicate PoC, database migration, worktree/push/publication,
  token/cost overclaim, or deferred capability placeholder. Verify operational evidence from every
  actual Stage A maintenance run on a real maintained repository, not only the initial 63-commit
  fixture: all associated OpenCode session IDs and native exports, prompts/responses/tool calls,
  logs, available timings/tokens/cost, correlations to selected endpoint, ultimate target, accepted
  baseline, assignments and outcomes, validation logs/findings, abandoned drafts, rollback/HOLD
  evidence, and operator interventions. Exclude ForkSync development and synthetic S1–S3 test
  sessions; credentials/authentication data are absent and incomplete observations are explicit.
  The retained evidence must support later operator-driven, read-only analysis of observed Stage A
  maintenance behavior for Stage B design. Do not add a duplicate session database, event-stream
  framework, analytics platform, development-session collector, or automatic extraction subsystem;
  offline analysis remains an external operator activity. The 852-commit run and autonomous endpoint
  selection remain Stage B. Add only a concise active `docs/v0.1-quickstart.md` if needed.
  Acceptance: Stage A converged; full v0.1 not claimed; all applicable evidence current and
  operational evidence from every actual Stage A run retained. FR-V01-080–081; SC-V01-011–012,
  SC-V01-015–016, SC-V01-018.

---

## Phase 7: Stage B — Autonomous ForkSync

**Purpose**: Complete the remaining approved v0.1 contract on the permanent Stage A path. Do not
reopen architecture, add a temporary controller/database/Git engine, or prematurely specify numerous
slices before Stage A experience exists.

- [ ] T023 [US1] Implement autonomous target-first endpoint discovery and selection in
  `src/forksync/endpoint_selection.py`: final target first; accepted fork delta, net upstream
  changes, deletions/renames, conflict evidence, Contract/Keepers/Seams, targeted source evidence,
  bounded relevant history and exact candidate identities; model semantic proposal for direct
  adaptation, same-endpoint decomposition, evidence acquisition, or earlier endpoint; mechanical
  verification of strict ancestry, target bounds, candidate identity, evidence, and non-repetition
  scoped to accepted baseline plus proposed endpoint; bounded endpoint budget; no fixed commit
  batches, per-commit model calls, scoring engine, semantic analyzer, or route optimizer. Add
  `tests/integration/test_endpoint_selection.py` for direct, transient, large, oversized, and
  genuine-fallback recommendations. Acceptance: model recommendation alone is not transition
  evidence; FR-V01-031–033 selection mechanics covered; controller-versus-model capability is
  distinguished. FR-V01-031–033; SC-V01-019.
- [ ] T024 [US1] Extend the permanent `src/forksync/maintenance.py` path for multi-batch
  orchestration: operate the endpoint loop, accept a mechanically verified earlier endpoint, execute
  actual fallback and subsequent accepted advancement, reassess the original pinned target, preserve
  abandoned endpoint attempts, start new drafts from the latest accepted pair, reuse earlier work
  only after applicability, and keep the overall run budget non-resetting across endpoint/session/
  checkpoint changes. Add `tests/integration/test_multi_batch.py` and
  `tests/integration/test_endpoint_fallback.py` with an actual fallback followed by acceptance,
  retained work/budget, and intact keepers/authority. Acceptance: interval-level overload returns to
  endpoint selection rather than terminating the run; no silent batch shrink; no temporary selector;
  Stage A path reused. FR-V01-030–033, FR-V01-001–002; SC-V01-009–010, SC-V01-019.
- [ ] T025 [US4] Extend recovery for multi-batch operation in `src/forksync/store.py`,
  `maintenance.py`, and `cli.py`: continue a safe existing draft across batches, rollback failed
  assignments, start fresh implementation sessions with failed-approach evidence, retain abandoned
  endpoint attempts, reconcile ambiguous state to HOLD, and preserve the non-resetting run budget and
  operator status. Reuse Stage A pending-effect, CAS, resume, and no-blind-replay mechanisms; no
  parallel database or recovery framework. Add `tests/integration/test_multi_batch_recovery.py`.
  Acceptance: no completed slices lost; no blind replay; endpoint attempts retained; ambiguous state
  HOLD; budget not reset. FR-V01-052, FR-V01-060–062; SC-V01-006, SC-V01-009–010.
- [ ] T026 [US1] Perform Stage B operation and full v0.1 convergence: run the ordinary measured
  interval to `9e65f320a08ceb93528a22d718a4b3504a6a09b5` with no operator-prescribed intermediate
  endpoint; record controller-mechanics evidence separately from real-model semantic planning
  capability; verify all mandatory FR/SC coverage using applicable current evidence; re-execute only
  changed or missing checks; do not repeat sufficient Stage A real inference, historical work, or
  independent review merely for Stage B. Full v0.1 convergence requires all mandatory evidence; HOLD
  is useful evidence but not convergence. Evidence under `evidence/forksync-v0.1-stage-b-*/`.
  Acceptance: autonomous endpoint selection/fallback demonstrated by the controller; 852 interval
  reported exactly; full v0.1 contract not weakened; no worktree, push, or publication; unavailable
  token/cost enforcement is not claimed; no unproven mandatory evidence passes. FR-V01-001–005,
  FR-V01-031–033, FR-V01-073, FR-V01-075, FR-V01-080–081; SC-V01-001, SC-V01-009–010,
  SC-V01-011, SC-V01-018–019.

---

## Dependencies and execution order

```text
T001
  -> T002, T003
       -> T004, T005
            -> T006 -> T007 -> T008
       -> T009, T010
            -> T011 -> T012
  T008 + T012
       -> T013
            -> T014, T015
                 -> T016 -> T017
                      -> T018 -> T019
                           -> T020 -> T021 -> T022
                                -> T023 -> T024 -> T025 -> T026
```

- **Stage A S1**: T001 → T002/T003 → T004/T005 → T006 → T007 → T008.
- **Stage A S2**: T009/T010 → T011 → T012.
- **Stage A S3**: T013 → T014/T015 → T016 → T017 → T018 → T019.
- **Stage A S4**: T020 → T021 → T022.
- **Stage B**: T023 → T024 → T025 → T026.
- M1/M2 HOLD is not a pass and blocks S3+/Stage B. Stage A accepted advance is required for Stage A
  convergence. Stage B completes full v0.1.
- US2 and US3 are prerequisites for US1. US1 is not started before S1/S2 checkpoints pass.

## Parallel opportunities

- T002/T003: compact primitives versus test support.
- T004/T005: native process boundary versus trusted authority.
- T009/T010: compact store versus Git engine.
- T014/T015: selected-endpoint planning versus assignment evidence.
- Stage B tasks remain sequential; no premature parallel slices before Stage A experience.

## FR/SC coverage by stage

| Requirement group | Stage A tasks | Stage B tasks | Status |
| --- | --- | --- | --- |
| FR-V01-001–005 | T017, T018, T021, T022 | T024, T026 | Stage A selected-endpoint subset; Stage B full target/multi-batch |
| FR-V01-010–013 | T013, T016, T020 | — | Stage A full |
| FR-V01-020–027 | T010, T011, T016, T022 | — | Stage A full |
| FR-V01-030–033 | T014, T017 | T023, T024, T026 | Stage A selected endpoint only; Stage B autonomous selection/fallback |
| FR-V01-040–044 | T004–T008 | — | Stage A full |
| FR-V01-050–053 | T005–T007, T015, T016, T018–T019 | T025 | Stage A full except multi-batch recovery |
| FR-V01-060–063 | T009, T011, T012, T017–T019 | T025 | Stage A full except multi-batch recovery |
| FR-V01-070–075 | T015, T016, T020, T021, T022 | T026 | Stage A 63 fixture; Stage B 852/full evidence |
| FR-V01-080–081 | T001, T008, T012, T022 | T026 | Stage A transition; Stage B full convergence |

| Success criterion | Stage A tasks | Stage B tasks | Status |
| --- | --- | --- | --- |
| SC-V01-001 | T013, T016, T020, T021 | — | Stage A accepted 63 fixture |
| SC-V01-002 | T010, T012 | — | Stage A |
| SC-V01-003 | T010, T011, T016 | — | Stage A |
| SC-V01-004 | T010, T016 | — | Stage A |
| SC-V01-005 | T007, T008 | — | Stage A |
| SC-V01-006 | T006, T019 | T025 | Stage A single-batch; Stage B multi-batch |
| SC-V01-007 | T004, T005, T008 | — | Stage A |
| SC-V01-008 | T013, T015, T016, T021 | — | Stage A |
| SC-V01-009 | T011, T017, T019 | T024–T026 | Stage A partial; Stage B full |
| SC-V01-010 | T014, T017, T018, T019 | T024–T026 | Stage A subset; Stage B full |
| SC-V01-011 | T001, T009, T010, T012, T018–T019, T022 | T026 | Stage A; full negative checks |
| SC-V01-012 | T018, T022 | | Stage A |
| SC-V01-013 | T002, T016 | — | Stage A |
| SC-V01-014 | T016, T018, T019, T021 | — | Stage A |
| SC-V01-015 | T001, T009, T012, T022 | T026 | Stage A transition; Stage B convergence |
| SC-V01-016 | T001, T022 | T026 | Stage A transition; Stage B full |
| SC-V01-017 | T020, T021 | — | Stage A |
| SC-V01-018 | T009, T011, T016, T021, T022 | T026 | Stage A; Stage B full evidence |
| SC-V01-019 | — | T023, T024, T026 | Stage B required; not claimed by Stage A |

## Resolved Analyze findings

| Finding | Resolution |
| --- | --- |
| A01 | Replaced the 18-slice schedule with exactly four Stage A slices and three provisional Stage B groups; 26 checklist tasks retained for traceability. |
| A02 | T001 verifies exact production/test retention; T002 uses new non-conflicting compact modules (`outcomes.py`, `project_inputs.py`) and does not rewrite legacy `config.py`/`errors.py`; no compatibility facade. |
| A03 | T015 uses `assignment_plan.py`/`git_evidence.py`; T016 uses `candidate_validation.py`/`review.py`; legacy `assignment/`, `evidence/`, `validation/` packages retire at the S3 cutover. |
| A04 | T013 identifies/freezes onboarding authority; T016 performs initial checkpoint acceptance through the same ordinary validation/review mechanism. |
| A05 | T011/T017/T019 support safe existing-draft continuation, rollback, fresh-session evidence, operator-selected endpoint retention, and latest-accepted-pair drafts; T025 extends multi-batch recovery. |
| A06 | T008/T012 HOLD blocks dependents; T021 HOLD is not Stage A success; T022/T026 never pass on unproven mandatory evidence. |
| A07 | T022/T026 require applicable current evidence; re-execute only changed/missing checks; no Stage-boundary repetition of sufficient expensive evidence. |
| A08 | T016 implements configurable fresh read-only slice review, completed-scope review, initial-run enablement, and mandatory final review; T021 uses it. |
| X01 | T007 requires positive/negative authority evidence across direct tools, Code Mode, and equivalent execution paths. |
| X02 | T010/T012 limit mechanical fixture verification to disposable/read-only object inspection; authorized historical mutation/inference remains T020/T021. |
| X03 | T010/T012/T018/T022/T026 include no-worktree/no-push/no-publication checks. |
| X04 | T016/T018/T022/T026 keep unavailable token/cost budgets explicitly unenforced. |

## Decisive Stage A gates

1. **M1**: selected executable identity, authenticated 200, unauthenticated 401, PID/TLS, clean stdin
   exit; actual planning/implementation/review, continuation, attribution/pagination, Code Mode and
   direct-tool authority, credential exclusion, fail-closed interruption.
2. **M2**: exact merge-tree evidence, provisional/final commits, unreachable stage retention, one
   pending effect, interruption at branch/ref/promotion, safe provisional-anchor resume, retained
   attempts, ref CAS, original branch untouched.
3. **S3**: selected endpoint feasible or HOLD with rationale; sequential assignments; validation
   feedback; configurable slice review; bounded repair; progress/budget; initial checkpoint
   acceptance; usable run/status/interrupt/resume/recover.
4. **S4**: actual independently accepted historical advance to the 63-commit fixture through the
   ordinary path. HOLD is bounded evidence, not Stage A success. Stage A convergence is not full
   v0.1 convergence.

## Decisive Stage B gates

1. **B1**: autonomous target-first selection, bounded history, architectural feasibility, earlier
   endpoint rationale/ancestry, non-repetition scoped to accepted baseline + proposed endpoint.
2. **B2**: actual earlier-endpoint fallback, subsequent accepted advancement, target reassessment,
   retained abandoned work, applicability-gated reuse, non-resetting budgets, multi-batch recovery.
3. **B3**: full 852-commit measured interval to `9e65f320a08ceb93528a22d718a4b3504a6a09b5` with no
   prescribed intermediate endpoint; controller-mechanics evidence separated from real-model
   semantic planning; full v0.1 convergence with applicable current evidence. HOLD is not convergence.

## Open decisions and blockers

- **M1 execution inputs**: selected `dev-v2.4.2` executable is outside the maintained checkout.
  Record its verified identity and approve the native profile/local route/model before protected
  inference. The old pin stays intact; no executable-specific evidence transfers silently.
- **Selected endpoint / historical inputs**: Stage A needs the operator-selected endpoint,
  authorized checkout, approved Contract/Keepers/Seams, applicable keeper obligations, and validation
  authority before T020/T021. The first fixture endpoint is `73215c55...`; Stage B ultimate target is
  `9e65f320...`.
- **Inference availability**: actual configured non-frontier-model inference may be unavailable;
  scripted-provider controls do not substitute for protected inference.
- **016 assistance**: any later assistance must be recorded/approved; packaged Desktop release
  exception remains open.
- No architecture decision is reopened. Stage B details remain provisional until Stage A experience
  exists.

## Format and status notes

- All tasks are unchecked.
- Task IDs are sequential; `[P]` marks independent work only.
- Stage A has exactly four implementation slices. Stage B has three provisional groups, not a fixed
  premature slice schedule.
- No task authorizes deferred capabilities, a second persistence system, a generic command executor,
  a provider adapter, custom compaction, or Spec Kit runtime integration.
- Analyze and Implement are not launched by this tasks document.
