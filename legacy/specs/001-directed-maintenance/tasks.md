# Tasks: Directed Fork Maintenance

[Documentation index](../../docs/README.md) · [Specification](spec.md) · [Plan](plan.md) · [Testing](testing.md) · [Trial index](research.md#trial-index)

## Current status

The [product review](../../design-history/product-architecture-review-2026-12-22.md) recommends one change across ordinary execution and recovery. The live series trial needs separate operator authorization.

- [ ] [Prompt admission](../../docs/directed-roadmap.md#correct-writer-admission-first). Verify safe continuation and preserved work across roles, interruptions and recovery with unchanged OpenCode.
- [x] [Functional history](../../docs/directed-roadmap.md#3a-reconstruct-functional-commits). Deliver the selected series and verify that the next update uses the correct upstream and tip. See [series tests](testing.md#functional-series) for the disposable evidence and limits.

### Migration quality and evidence

- [x] Part 1A. Prioritize changed owners, extraction leads, candidate additions and assertions within one bounded path view.
- [x] Part 1B. Publish verified candidate knowledge via IMPLEMENT and independent ACCEPT. Exercise late repair and fresh-clone inheritance.
- [x] Part 1C. Preserve original evidence questions and verify references through readiness and final review. See [tests](testing.md#roadmap-part-1) and [fixture measurements](../../docs/v0.2-experiment/9b31adad-evidence.md#part-1-implementation-and-measurements). Real-model usefulness remains open.
- [x] Reproduce the five runtime cases on `76e6f0f9`. Bind runtime answers to actual observations, retain source proof and reuse sufficient validation. Exercise [recovery and compatibility](testing.md#runtime-citation-regression) on disposable repositories.
- [ ] On a separately authorized project update, check which [stable project results](research.md#runtime-observation-ownership-2026-12-22) are available to pin and measure how well reviewers choose them. No migration or native recipe change is part of this controller correction.

T031 and [SC-005 and SC-006](spec.md#measurable-outcomes) remain open.
The [accepted `9b31adad` batch](research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21)
demonstrated unassisted delivery within one run. The [whole-update review](research.md#product-measurements-and-next-decisions)
also records earlier holds, missing behavioral checks and unknown operator time.

- [First-use work](#first-use-architecture-correction--2026-12-13-t027t030-completed-t031-open) records T027–T030 and the T031 handoffs.
- [Long-run recovery](#long-run-recovery-slice-2026-12-19) distinguishes disposable coverage and outstanding platform checks.
- [Decision integrity](#directed-decision-integrity-owner-assignment-december-21) records T032–T037. See [subsequent evidence and launch checks](research.md#evidence-and-launch-recovery-after-2087cca-2026-12-21).

The original tasks and dated handoffs below retain their historical status.
Use [current requirements](spec.md#functional-requirements) and the
[operator guide](quickstart.md) for new work. Scripted tests exercise the
public controller path. They cannot establish live compatibility or usability.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1–US4, all P1 in spec.md); Setup/Foundation/Polish have no label
- Field citations resolve to `data-model.md` as `` `Entity.field` ``; constraints are cited, not restated

## Path Conventions

- Single project: `src/forksync/directed/`, `tests/directed/`, `tests/support/`, `tests/unit/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and exact frozen instruction resources.

- [x] T001 [P] Create `src/forksync/directed/__init__.py` and byte-exact packaged resources `src/forksync/directed/instructions/implement-v3.md` + `accept-alternative.md` (copied from `docs/v0.2-experiment/forksync.{implement,accept}.md`, sha256 `382b5714…`/`e4fb4fbb…` per contracts/config.md) and declare them package data in `pyproject.toml`. Accept: hashes match contracts/config.md; `importlib.resources` read works from a built/installed package (asserted in T009).
- [x] T002 [P] Update the affected fixture recipe in `tests/support/directed_fixture.py` / `tests/support/directed_recipe.py` to emit native execution records, raw evidence and real exits without required AST shape, framework report grammar or per-test registry. Retain the actual Git/fake-native public-path harness. (FR-010, FR-012, FR-017)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared mechanisms every story needs. Completing this phase alone delivers nothing usable; continue into US1–US4 in the same run.

- [x] T003 [P] Narrow `src/forksync/directed/config.py` freeze to approved recipe/invocation, governing documents, applicable source-bound raw evidence and frozen operator policy (default deny inherited red). Delete `recipe_profile()` use, derived profile and reference inventory extraction. Preserve existing authority, identity and optional root AGENTS.md checks; no new parser configuration. (`Batch.authority_json`, `Batch.authority_sha256`; FR-003, FR-011–012)
- [x] T004 Implement `src/forksync/directed/state.py`: `DirectedStore` SQLite schema + transactions enforcing one non-terminal batch and ≤1 `pending` effect; batch transition `active→hold→active→accepted`; fields `` data-model.md Batch.batch_id ``, `` data-model.md Batch.project_id ``, `` data-model.md Batch.status ``, `` data-model.md Batch.destination_branch ``, `` data-model.md Batch.work_branch ``, `` data-model.md Batch.next_operation ``, `` data-model.md Batch.runtime_identity_json ``, `` data-model.md Batch.consumption_json ``, `` data-model.md Batch.amendments_json ``, `` data-model.md Batch.blocker_json ``; effects fields `` data-model.md Effect.effect_id ``, `` data-model.md Effect.batch_id ``, `` data-model.md Effect.kind `` (all kinds in data-model.md), `` data-model.md Effect.status ``, `` data-model.md Effect.intent_json ``, `` data-model.md Effect.observed_json ``, `` data-model.md Effect.created_at ``/`` data-model.md Effect.completed_at ``; write-once sha256 receipt files. Accept: second pending effect and second non-terminal batch are transactionally refused; intent persisted before effect completion is testable via T017 hooks. (FR-002, FR-008, FR-016)
- [x] T005 [P] Extract attributable staging in `src/forksync/git_engine.py`: add `inspect_workspace_changes`/`stage_workspace_changes` carrying the existing clean-index, unchanged-snapshot, unsafe-path, staged==observed, written-tree, and checkpoint-parent assertions **without** `path_is_authorized` scope; reimplement `inspect_assignment`/`stage_assignment` as scope-checking wrappers. Records `` data-model.md Checkpoint.checkpoint_id ``, `` data-model.md Checkpoint.batch_id ``, `` data-model.md Checkpoint.seq ``, `` data-model.md Checkpoint.commit ``, `` data-model.md Checkpoint.tree ``, `` data-model.md Checkpoint.parent ``, `` data-model.md Checkpoint.kind ``, `` data-model.md Checkpoint.source_turn_id ``, retained ref name in `` data-model.md Checkpoint ``. Accept: existing assignment/draft suites stay green unchanged (`tests/git/test_draft_engine.py`, assignment integration tests); new directed checkpoint (T011) uses the scope-free path. (FR-007, FR-017)
- [x] T006 Update `src/forksync/directed/results.py`: preserve exact instruction bodies/current-turn purpose/scope and history; expose compact raw evidence references and observed exit. Delete both disposition arrays, generated coverage/failure IDs and embedded derived inventories. Use the minimal revised ACCEPT envelope and explicit red assessment bound to the actual invocation/evidence. Preserve finding closure. (FR-005, FR-014)
- [x] T007 Implement `src/forksync/directed/native.py`: `prepare_directed_environment` + operator-selected existing native OpenCode profile and batch-owned instance retained across restart (R3: native CLI owns provider authentication; no credential copies or hashes) (reattach only to verified owned runtime; fresh instance cannot prove old-writer quiescence); `runtime_start`/`session_create`/`prompt` effects; exact ordered native permission readback at session creation, recovery and dispatch; mini-dispatch (admission quiescence → `client.prompt` → ack identity check → `PromptDispatch`); single absolute turn deadline across chunked `observe_turn` calls; `interrupt_and_reconcile`; `export_session`; `probe_runtime` per research R2/R4. Fields `` data-model.md Batch.runtime_identity_json ``, `` data-model.md Batch.implement_session_id ``, `` data-model.md Batch.accept_session_id ``, `` data-model.md Turn.turn_id ``, `` data-model.md Turn.batch_id ``, `` data-model.md Turn.effect_id ``, `` data-model.md Turn.session_id ``, `` data-model.md Turn.prompt_message_id ``, `` data-model.md Turn.attempt_id ``, actual binding `{provider, model, variant, agent}` in `` data-model.md Turn ``, `` data-model.md Turn.tool_event_count `` retained via export. Accept: fake-client round-trip in T002/T009; actual native behavior via the wanted operation; optional diagnostic T025 has no authority. (FR-006, FR-009)
- [x] T008 Narrow `src/forksync/directed/validation.py` to actual frozen invocation, raw streams/archive, source and recipe identity, true child exit, before/after workspace and affirmative operational completion/cleanup. Keep `ValidationReceipt` fields per data-model.md. Reuse the existing OpenCode receipt shape; no AST, extra receipt protocol or framework readers. A missing/empty command record or absent/nonempty pending list never proves cleanup. Unknown writer keeps the effect pending. (FR-010, FR-012)

**Checkpoint**: Foundation mechanisms exist and are unit/fixture-tested — not a deliverable; proceed directly to US1 in the same run.

---

## Phase 3: User Story 1 — Maintain an actual fork to a selected endpoint (Priority: P1)

**Goal**: Public directed path takes a valid pair to a protected destination CAS with exact final validation and fresh final ACCEPT; mechanical-only still passes the full gate; a second batch starts from the recorded accepted pair. (FR-001–FR-005, FR-013–FR-015; SC-001)

**Independent Test**: [test scenarios](testing.md#synthetic-public-path-scenarios) A1, A2 (happy half), A14 green, plus second-batch control (see the scenario addendum).

### Tests for User Story 1

- [x] T009 [P] [US1] Write `tests/directed/test_end_to_end.py`: A1 conflicted happy path, A2 mechanical-only (`skip_implement:true`, clean draft → validation + final ACCEPT still run), A14 green promotion, installed-package instruction-resource read (T001), and second consecutive batch from recorded accepted pair with the obsolete original source branch unmoved (destination-branch authority per research R10: `OperationAuthority.original_branch=destination_branch`). Assert destination moves only on promotion and `AcceptedState` fields (below) are recorded. (SC-001)
- [x] T010 [P] [US1] Write `tests/directed/test_promotion_gate.py`: A3 intermediate PASS rejected with zero ref movement, A4 stale PASS after changed candidate, changed destination tip, wrong parent/tree, protected-input/metadata tamper (A18 parts). Every negative asserts the exact destination ref is unchanged. (SC-002)

### Implementation for User Story 1

- [x] T011 [US1] Implement `src/forksync/directed/gitsteps.py`: init sequencing (verify identities/ancestry/cleanliness before any ref mutation; `destination_init` effect to ensure destination at F0; `prepare_draft`+provisional+`retain_draft_objects`/`retain_stage_objects`/`retain_provisional`; `activate` effect + work-branch activation; freeze knowledge/validation-authority/instructions/recipe metadata from F0; refuse unaccounted legacy writer/pending effect) and shaping (`shape` effect: `create_provisional_commit` parent=E, `retain_candidate`, adopt with exact old/new work-ref recorded). Fields `` data-model.md Batch.destination_expected ``, `` data-model.md Batch.draft_commit ``, `` data-model.md Batch.draft_tree ``, `` data-model.md Batch.current_checkpoint_commit ``/`` data-model.md Batch.current_checkpoint_tree `` (as `` data-model.md Batch.current_checkpoint_commit/tree ``), `` data-model.md Batch.final_candidate_commit ``/`` data-model.md Batch.final_candidate_tree `` (as `` data-model.md Batch.final_candidate_commit/tree ``), `` data-model.md Effect.kind `` values `destination_init|draft|activate|shape`. Accept: T009/T010 pass; destination untouched during engineering. (FR-001–FR-004, FR-013)
- [x] T012 [US1] Retain `src/forksync/directed/controller.py` directed loop and single normal/recovery promotion gate. Wire the narrow raw validation receipt and independent final review assessment through the existing protected CAS. Exact candidate/authority/turn, finding closure, completion, writer reconciliation, exception policy and expected ref remain mandatory. Preserve accepted-state reconciliation and next-batch behavior. (FR-013–015)
- [x] T013 [US1] Implement `src/forksync/directed/cli.py` and register `directed` subcommands in `src/forksync/cli.py` (`probe/init/run/resume/status/interrupt`; run≡resume core; status payload per contracts/cli.md; exit-code semantics incl. “exit 0 ≠ accepted”); in the same change, legacy **mutating** entry points (`onboard/run/resume/recover` handlers in `src/forksync/cli.py`) refuse a directed-owned repository under the canonical lock while read-only legacy commands and all legacy behavior on other repositories stay unchanged. Accept: CLI tests in T009 use only the directed commands; legacy-refusal asserted in T010; existing CLI suites stay green. (FR-008, FR-015)

**Checkpoint**: Retain US1's established public path. Co-implement the affected validation and promotion changes; no temporary bypass or rebuilding of already working phases.

---

## Phase 4: User Story 2 — Correct real findings without manual orchestration (Priority: P1)

**Goal**: ACCEPT FINDINGS are retained verbatim and handed unchanged to IMPLEMENT through the same public path; only explicit independent verification closes a blocking finding; incomplete/no-progress turns HOLD safely. (FR-005, FR-014; SC-002)

**Independent Test**: [test scenarios](testing.md#synthetic-public-path-scenarios) A5, A6, and A2 second half (FINDINGS after initial skip still dispatches IMPLEMENT).

### Tests for User Story 2

- [x] T014 [P] [US2] Write `tests/directed/test_findings_loop.py`: A5 verbatim handoff in batch-state (not rewritten prompt), addressed≠closed, omitted-previous-finding blocks, explicit closure on repaired exact candidate, stale/mislabelled-purpose rejection, A6 plan-only/missing-envelope IMPLEMENT (attributable edits checkpointed, operation incomplete HOLD, never promoted), A2 FINDINGS-after-skip dispatches IMPLEMENT, no-progress retry HOLDs. Assert rejected candidates/checkpoints/receipts retained. (SC-002)

### Implementation for User Story 2

- [x] T015 [US2] Implement findings retention/handoff in `src/forksync/directed/controller.py` + `src/forksync/directed/results.py`: namespace finding ids by ACCEPT turn (`` data-model.md Finding.finding_id ``), store verbatim payload fields `` data-model.md Finding.requirement ``, `` data-model.md Finding.owner ``, `` data-model.md Finding.evidence ``, `` data-model.md Finding.required_outcome ``, `` data-model.md Finding.decisive_verification ``, `` data-model.md Finding.blocking `` with `` data-model.md Finding.batch_id ``, `` data-model.md Finding.source_turn_id ``, `` data-model.md Finding.status ``, `` data-model.md Finding.created_at ``, `` data-model.md Finding.addressed_by_turn_id ``; IMPLEMENT repair turn may set addressed only. Accept: T014 verbatim/addressed assertions pass. (FR-005)
- [x] T016 [US2] Implement explicit independent closure in `src/forksync/directed/controller.py` gate path: a final/final-followup PASS closes a finding only via `resolved_finding_ids` naming it on the exact new candidate (`` data-model.md Finding.closed_by_accept_turn_id ``, status `closed` in `` data-model.md Finding.status ``); omission, IMPLEMENT repair claims, and self-reported final purpose from an intermediate invocation never close or promote; changed premises reopen dispositions/findings. Accept: T014 closure/omission purpose cases pass with zero ref movement on negatives. (FR-014, FR-015)

---

## Phase 5: User Story 3 — Resume safely after interruption (Priority: P1)

**Goal**: Interruption at any protected boundary resumes from durable next-operation + pending effect without duplicate dispatch, destructive restore, or lost consumption. (FR-002, FR-008, FR-009, FR-016; SC-003)

**Independent Test**: [test scenarios](testing.md#synthetic-public-path-scenarios) A8–A13 plus init/activate/runtime-start/session-create/shape/return-checkout crash controls (see the scenario addendum).

### Tests for User Story 3

- [x] T017 [P] [US3] Write `tests/directed/test_recovery.py` porting decisive scenarios from `tests/integration/test_m2_recovery.py` + `tests/runtime/test_session_protocol.py` onto the directed public path: crash during init/activate/native-launch/session-create/shape/return-checkout; A8 lost-ack (admitted → observed once; delayed-POST/absent-history+idle → HOLD, prompt count stays 1); A9 interrupt-ack with active writer (retained instance/DB reconciled before resume); A11 crash-after-CAS; A12 old/intended/third refs; A10 unknown-work/ignored-collision preservation; A13 cumulative consumption + `--replace-model` amendment across restart. (SC-003, FR-017)

### Implementation for User Story 3

- [x] T018 [US3] Implement durable reconciliation in `src/forksync/directed/controller.py` + `src/forksync/directed/native.py`: resume always continues `` data-model.md Batch.next_operation `` (including interrupted init — never a fresh loop from IMPLEMENT); per-kind effect reconciliation for `runtime_start|session_create|prompt|checkpoint|restore|shape|validation|promotion|return_checkout` (`` data-model.md Effect.kind ``); prompt `abandoned_not_dispatched` (`` data-model.md Effect.status ``) only on positive non-admission proof, otherwise HOLD with no new prompt id; reattach-or-quiesce owned runtime and verify *all* writers/validation children before checkpoint/restore/promotion; model replacement recorded in `` data-model.md Batch.amendments_json `` with cumulative `` data-model.md Batch.consumption_json `` never reset. Accept: T017 passes; delayed-admission case HOLDs with prompt count == 1. (FR-002, FR-009, FR-016)
- [x] T019 [US3] Implement interrupt + safe-restore path in `src/forksync/directed/controller.py`/`gitsteps.py`: SIGUSR1/SIGINT event checked between bounded native requests under the single turn deadline; on interrupt, `interrupt_and_reconcile` then quiescence proof before any checkpoint; restore only attributed observed-turn paths via `rollback_to_anchor` (`` data-model.md Effect.intent_json `` restore form), unknown work preserved byte-exact with HOLD. Accept: T017 A9/A10 cases pass; ack-alone never checkpoints or restores. (FR-007, FR-009)

---

## Phase 6: User Story 4 — Accept based on real evidence, not green counts (Priority: P1)

**Goal**: Preserve native execution facts and adequate independent semantic acceptance without deterministic test-level accounting. Complete permitted red remains nonzero; incomplete execution, forbidden red, unresolved mandatory evidence and unknown writers block. (FR-010–012, SC-004)

**Independent Test**: [test scenarios](testing.md#synthetic-public-path-scenarios) A14–A17 through the final gate, plus offline extractor validation against retained archives (no baseline rerun).

### Tests for User Story 4

- [x] T020 [P] [US4] Adapt `tests/directed/test_validation_gate.py` to [test scenarios](testing.md#synthetic-public-path-scenarios) A15–A17: complete permitted red with exact independent explanation and applicable executed reference preserves exit 1; forbidden red, absent explanation, stale review, reported unresolved evidence and incomplete execution advance zero refs. Preserve reference/identity/cleanup negative controls and reuse of sufficient unchanged receipt. No tests prescribing per-test extraction or generated IDs. (SC-002, SC-004)
- [x] T021 [P] [US4] Narrow `tests/unit/test_validation_observations.py` to actual execution receipt/evidence integrity and cleanup. Exercise retained original OpenCode archive as an offline witness, not as proof of current baseline qualification. Verify lost exit, empty/partial command records, absent/nonempty pending, corrupt evidence and unresolved stability-server cleanup cannot prove completion or writer reconciliation. Delete obsolete parser/AST/inventory fixtures. (FR-012, FR-017)

### Implementation for User Story 4

- [x] T022 [US4] Delete `recipe_profile`, framework-specific parsing, derived passing/coverage inventories and coverage-difference logic from `src/forksync/directed/validation.py`. Preserve only operational evidence facts and safe archive capture. Do not move removed code into another adapter. (FR-010–012)
- [x] T023 [US4] Replace both validation/coverage disposition validators in `src/forksync/directed/validation.py`, `controller.py` and `results.py` with the single existing promotion gate over actual complete execution, frozen permission and bound independent assessment. Nonzero is denied by default, and any allowed red retains its true exit; semantic sufficiency belongs to ACCEPT. Correctable review omission before CAS returns to ACCEPT on unchanged evidence. No per-test machine-completeness claim. (FR-011–015)

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Retained regressions, live-evidence separation, final verification. Synthetic completion does not claim qualification (FR-018) or SC-005.

- [x] T024 [P] Reuse sufficient evidence for unchanged Git, recipe, session, assignment/M2 mechanisms; run only affected retained behavioral controls. Preserve actual failures and skips. Do not repair unrelated legacy tests, change runtime pins or rerun full historical suites merely for green counts. (FR-017)
- [x] T025 [P] Retain optional native probe diagnostics and `require_probe_cleanup` (or equivalent). Remove PASS as an authority gate and synthetic receipt fabrication; preserve prior attempts and unresolved-writer refusal. No live probe rerun required. The observed standalone profile turn is separate from SC-004/005. (FR-006, FR-009)
- [x] T026 Final bounded verification: one applicable directed regression gate (`PYTHONPATH=src:. python3 -m unittest discover -s tests/directed -v`, live opt-ins disabled) plus missing affected controls in T024. Exercise the actual shared gate; record real selected count, outcomes, skips, exits and source identity, not a historical fixed count. Reuse unchanged packaging and other sufficient evidence. Resolve only actual regressions in the active path; preserve a specific HOLD if a material blocker remains. Stop correction when the minimal path is operational and proceed to the wanted interval once F0 and the operator runtime binding are established. (FR-017–018, SC-005)

The residual verification logs are under `evidence/directed-development/residual-08e03f7/`. Discovery ran 233 tests with two directed fixture failures and three skips (exit 1). Both corrected fixtures passed targeted reruns. The retained regression suites passed their applicable cases. T026 remains open under its aggregate exit criterion. The opted-out live probes and the historical indistinguishable concurrent-writer control retain their skip evidence.

---

## Correction execution order

One deletion-oriented change across T003/T006/T008/T012/T022/T023 and the affected fixtures and controls T002/T020/T021. Keep the working controller and unchanged closed tasks; no new Spec Kit phases, mandatory pre-implementation review or general research. Verify targeted behavioral controls as needed, then one applicable final gate (T024/T026). The standalone-profile correction reopens T003/T006/T007/T012/T025/T026: implement the selected profile with existing owned runtime; remove the mandatory probe PASS gate and its fixture dependencies; omit unconditional E/T receipts for deny-inherited-red admission. Keep F0 qualification, existing opt-in inherited-red checks, native cleanup and all independent promotion/recovery guarantees. Add decisive public-path negative controls for these changes. The optional probe, actual pair qualification and first wanted migration are distinct evidence, not a reason to extend synthetic infrastructure. Any concrete unresolved material blocker is reported with preserved evidence instead of another indefinite correction cycle.

**MVP boundary**: the existing minimal directed loop, exact final evidence/acceptance, safe recovery and protected local advancement. No speculative expansion, duplicate compatibility path, or mandatory test-report reader. Further work is driven by an observed material failure of actual use.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks. [USn] tasks are traceability groupings inside one run, not separate releases.
- Traceability identifies the required behavior, not a mandate to preserve obsolete fields or historical implementation details. The active Constitution, specification and contracts supersede removed requirements.
- The operator owns Git staging, commits, history and push. Preserve original evidence and decisive behavioral assertions; no broad repair for unrelated failures or new enforcement tooling.

<!-- DIRECTED-REGRESSION-52a74d61 -->
### Final exact-source regression (2026-12-11)

Controller source `52a74d6146dc5c8542b5b91d90cffe0a7d650fa1`, tree `378868ea32193823ac8ecf750492ca2aa3707999`, clean before and after. Python 3.15.2 on macOS, complete unittest discovery: **234 selected, 231 passed, 3 skipped, 0 failures/errors; actual exit 0**. Installed-wheel instruction verification and directed recovery/promotion controls passed. The original gate wrapper returned `REGRESSION_HOLD` solely because it expected the earlier 233-test count; do not reinterpret this as a test failure or overwrite the original receipt. All three skips retain their original reasons: live directed probe not opted in, historical indistinguishable concurrent-writer control outside the approved exclusive-writer premise, and legacy live M1 profile not provisioned. T026's regression evidence is closed; T025/live runtime qualification, real OpenCode receipt qualification, SC-005 and F04 were separate at that revision. The raw bundle SHA256 is `19c99d45a1a4dd1c504afa522e9119704d08768a1485173ddfdfd658bc010e7f`, log SHA256 `267f214f3782a49254b141e82f22c9822bcc32fc46901dce1e9c952e3623be57`, retained under `evidence/directed-development/final-gate-52a74d61/`. No full profile rerun is required to repair the count guard.

### Standalone-profile correction verification (2026-12-11)

The documentary correction is present at `2f2ab41f838cdf921fafcfc6cc47e14de6ea5d88` with the same controller source as `c3e9d1b1ef660dd0038ee727f6825dd14808f6c5` before this working-tree change. Final focused verification on Python 3.15.2 selected 17 tests, passed 16 and skipped the operator-opt-in live probe. The actual exit was 0. The public fixture reached exact final ACCEPT and destination CAS with only F0 evidence and without a scratch receipt. The ownership tests exercised the macOS holder observation, including a real supervisor and subprocess holding the selected database through each verified generation.

The initial focused run exposed a fixture directory collision with the Git harness's existing temporary HOME. The fixture now has dedicated external profile directories. On this macOS host, `lsof -Fp` returned file-descriptor records after PID records despite the PID-only field selection. The parser accepts those records while refusing warnings and unknown fields. A holder refusal before supervisor launch records positive non-launch so that releasing the profile permits a retry. Missing readiness after a possible launch remains unresolved. The ordinary scripted fixtures substitute the holder observation, while the launch, promotion and supervisor controls use real `lsof`. The original focused logs are retained with their actual exits.

The broader focused run exposed a separate fixture mismatch in the stopped-runtime recovery control. Most controls need only an opaque database file, but this control persists and reloads its synthetic native session through SQLite. It now selects a dedicated existing SQLite backing file before init. The corrected control passed in isolation and still verifies the original pending prompt, the same database across generations and zero replay.

The operator's F0 qualification is still open. The retained native archive `20eb765f9ac9d40421ba41555dbde5bebe1cc1fefab7147d9ea6275911e9ceef` recorded packages-cli exit -15 and 44 pending lanes. Complete F0 qualification under the selected native recipe and bind the durable pinned executable and existing profile before admitting the real interval. SC-004, SC-005 and F04 remain open.



Coordinator review of `b89418364d654c88eb5540613ccc275434855155`: both directed discovery attempts stopped without a recorded exit. The retained focused and interrupted logs contain individual outcomes for all 53 test methods (the single SQLite-fixture error was corrected and passed separately); they do not establish a completed discovery run. A recovery finding was reproduced by extending the stopped-runtime test: after successor readiness is journaled but before its identity is adopted into the batch, the live successor is misclassified as a foreign database holder by `runtime_stopped(old, sessions)`. Historical shutdown and current database availability are distinct facts. Verify the old shutdown from its retained stop record and absent process group; check current holders at actual launch, reattach, quiescence (including no connected runtime) and stop boundaries. The amended public recovery control failed before the correction and passed after it under Linux process-observation substitutions and a synthetic holder boundary, with the original prompt and no repost. Preserve the separate foreign-holder refusal before promotion with either a live or stopped runtime. Actual macOS verification of the correction and the completed directed regression remain pending; no task or success criterion is closed by this note.

The preceding regression adjudication remains valid for its recorded source only. The thin-controller correction reopens only the affected task markers above; T025 and T026 do not establish live acceptance or current regression success by themselves.

### Corrected directed regression adjudication (2026-12-11)

**PASS — engineering correction only.** Exact tested source: base `b89418364d654c88eb5540613ccc275434855155` plus the retained `tested.diff` SHA256 `32f55aaa3d3791c8dbd8c2783ba14eed80b74b83f609205a87f1413ac0502fb0`; the diff is byte-identical to the coordinator recovery correction and the before/after Git identities and diff match. Actual native macOS Python 3.15.2 command `PYTHONPATH=src:. python3 -m unittest discover -s tests/directed -v`: **53 selected, 51 passed, 2 skipped, 0 failures/errors; exit 0; 760.593 seconds**. The skips are the operator-opt-in live native probe and the historical indistinguishable concurrent-writer control outside the explicit exclusive-writer premise. Raw archive: `evidence/directed-development/final-gate-b8941836-recovery/forksync-final-regression-h7if6ce1.zip` (SHA256 `f66e523820e3b74152ef969cf00a613ae9c6bca43f5161cbcf238ee47a956370`); raw log SHA256 `1efa52e08e30a6925c31bbb50d0f3b6c5092e7f5f69999f21a11f272d3fb888a`. The archive contains the exact tested diff, report and complete regression log.

Close T003/T006/T007/T012/T024/T025/T026 for the corrected engineering scope. The directed suite covers F0-only admission with deny-red, rejection of missing/incomplete/wrong-source F0, retained opt-in endpoint evidence, exact final acceptance and protected CAS, absent scratch PASS with unresolved probe-writer refusal, real local supervisor and macOS holder observation, profile drift and foreign-holder refusal, and the corrected successor-readiness crash recovery with no prompt repost. The successor recovery uses a scripted native/holder boundary; the real local supervisor control is not a provider inference test. Prior sufficient unaffected evidence remains applicable; no additional regression or scratch probe is required for this correction. This documentary adjudication adds no executable change.

The actual standalone-profile model turn remains separate native evidence; it does not establish SC-004 or SC-005. The selected real migration remains unadmitted until applicable complete F0 qualification and operator-approved exact executable/profile/scope binding. The latest regression report observed the same available executable SHA256 `4f5b28145fb9ca47b41963726d3fcc8b24297b46867a5632de8d912ba8fa139e` as the successful standalone experiment. A durable independent copy is still required. An empty `probe_cleanup` list is only an inventory observation, not affirmative proof of absence of unresolved writers. Preserve controller admission checks. SC-004, SC-005 and F04 remain open. Stop controller development for now; exercise the wanted product path when admitted, and correct only material observed blockers.

### First-use admission correction — 2026-12-12

The complete measured F0 `93af6051eaedbfd21e82d66cdc6004f1597d5c21` (tree `0c42148410761f98577cb084fe738f9c248a2b11`) has a raw exit 1, complete execution and verified cleanup. Three residual upstream observations have applicable comparative evidence; the drawer failure is an unresolved mandatory behavior, not an inherited-red allowance. See the detailed 2026-12-12 coordination record. Proposed operator scope explicitly assigns that mandatory repair to the first real maintenance batch, with no final acceptance until resolved. This supersedes the earlier requirement to acquire another full reference merely because inherited red is allowed; it does not authorize a behavior waiver or a green F0 claim.

T003 admission correction and its affected validation controls require native focused verification: exact F0 remains mandatory for both policies; F0-only red may pass only with an applicable completed red reference and exact independent assessment; unrelated T cannot authorize red unless explicitly qualified. Keep the original completed regression evidence for unaffected paths. No new reference parser, schema, role, state machine, retry policy, full regression requirement or late-reference workflow. Do not close SC-004, SC-005 or F04 by this record.

### Native policy gate correction — 2026-12-12

The first native focused gate passed complete-F0 admission and F0-only final-red controls but failed both target-applicability branches with security exit 5. The fixture regenerated `<commit>.zip`, overwriting its retained green F0 archive. The controller correctly rejected the stale digest. Preserve the original green archive with `read_evidence` and `write_once` before generating the red T reference. Both original assertions remain: an unqualified T cannot authorize red promotion; an explicitly applicable T can, subject to all final gates. The corrected native method exited 0. Production code and the other two passed controls are unchanged; their evidence is reused. Original failed archive SHA256 `117e7011ba58fd6951fc045cd7967a19333a426f5f9585965cd23c1979a14191`. No new full regression or OpenCode qualification required for this fixture-only correction.

### First-use architecture correction — 2026-12-13 (T027–T030 completed; T031 open)

The original directed path has real engineering, receipts and safe HOLD evidence, not SC-005. See the first-use coordination and retrospective records. Keep the same feature; no new planning program or automatic current-batch rescue. Choose the largest coherent implementation slice after approval of the proposed architecture. Do not mark existing unaffected verification open.

- [x] T027 Correct directed resource semantics (`directed/config.py`, `controller.py`, `native.py` and the reused limits boundary). Optional null/absent whole-turn/model-turn/validation-run/active-time caps mean measurement only. Keep explicit caps cumulative, exact dispatch and mechanical watchdogs; test progress beyond former limits and ambiguous/expired explicit-limit recovery without redispatch. Do not change legacy behavior merely for consistency. (FR-016)
  Focused PASS on 2026-12-13. See research R12 for public-path controls, actual exits and the legacy setup limitation.
- [x] T028 Correct project recipe evolution at existing config/shape/validation/permission/result boundaries and demonstrate representative evolution with actual OpenCode source. Retain original frozen authority and F0 invocation, allow attributable equivalent recipe adaptation, pin candidate invocation before execution, validate each reference's own recorded source/recipe/hash and independent applicability. Test incidental manifest drift, material target harness change, tamper, missing coverage and exact final binding. No blanket hash waiver, new parser or full reference rerun merely for recipe identity. (FR-003, FR-010–015)
  Focused PASS on 2026-12-13. See R13 for 39 distinct passing controls, retained failed runs and the independent source-only witness. Actual target recipe engineering and full qualification remain in T031.
- [x] T029 Apply direct-to-target readiness in the existing instruction/input path; prove multiple continuation/checkpoints cause no full profile, useful evidence-only continuation is not forced to edit source, and a repair of the demonstrated drawer class needs a discriminating witness and applicable affected native lane. Preserve original frozen instruction bodies for retained batches; new version only for future authorized batch. Verify real child exits, provenance and focused evidence handoff, including a failed child followed by successful cleanup. Use current status/native observations for understandable live progress. (FR-005, FR-008, FR-010, FR-020)
  Focused PASS on 2026-12-13. See R14 for 17 passing controls, scripted handoff and the limits of the drawer evidence.
- [x] T030 If replacing the experimental batch is needed, implement the smallest explicit safe retirement in the existing locked lifecycle. Prove refusal with unknown writer/pending effect/moved destination; success preserves checkpoints/history/consumption, releases owned runtime and allows subsequent init without changing accepted pair. No deletion, fake acceptance or automatic new batch. (FR-019)
- [ ] T031 Run affected public-path positive/negative controls, preserve sufficient prior evidence and one applicable final directed regression gate. Demonstrate a separately authorized substantial wanted direct-to-target update under corrected native authority; record human hands-on effort, actual resource use, validation repetitions and reasons, and independent accepted tip or precise HOLD. No SC-005 claim from synthetic PASS or assisted rescue; F04 remains separate. (SC-001–006)
  **Historical 2026-12-14 HOLD during IMPLEMENT export**. R16 preserves the earlier profile conflict and its resolution. Retirement and successor init succeeded. Recover the same pending turn using the retained local export and corrected controller ingestion before resuming. Drawer causality, failed lanes and recipe exclusions remain unresolved. T031, SC-005, SC-006 and F04 stay open.

  **2026-12-14 15:56 CET evidence update:** the [latest R16 observation](research.md#retained-export-and-current-inputs-2026-12-14) retained the complete 4,846,636-byte native export privately with exact session/prompt matches. The controller has not imported it or cleared the pending effect. Current state, F0 destination, retained draft and the 101 recorded paths were preserved. Continue the same pending turn without redispatch; do not change frozen configuration merely to raise the response limit. The snapshot does not establish writer quiescence or coexistence.

  **First useful delivery scope:** apply the [operator clarification](spec.md#operator-outcome-and-first-use-boundary-2026-12-14) in this existing task. Remove routine human transfers between iterations; repair evidence ingestion and the native ownership boundary, and expose actual live progress under FR-020. Exercise affected guarantees, including unrelated OpenCode work remaining usable; reuse sufficient unchanged evidence and normally run one final native profile at whole-update readiness. Sleep/lid recovery, app installation, fork-feature evolution and resource scheduling are deferred. Do not open a new planning program or infer acceptance from the diagnostic export. The next real result must account for the already-open drawer, failed-lane and exclusion findings.

  **Selected execution slice, 2026-12-14:** follow the [source-grounded execution map](research.md#selected-runtime-correction-and-execution-map-2026-12-14) and [runtime correction plan](plan.md#earlier-t031-runtime-correction-2026-12-14): file-backed export; positive ownership of the existing native stdio runtime instead of whole-profile exclusivity; retained-old-supervisor reconciliation with proof persisted before stop; actual live CLI progress; optional idempotent engineering context to schedule another IMPLEMENT after the retained checkpoint and before premature validation. Verify affected negative/restart controls and real coexistence, then continue this same batch through the normal engineering/validation/independent ACCEPT loop. The implementation and verification update below supersedes this planning status. No task or success criterion is closed by choosing the correction.

**Historical 2026-12-14 product finding:** T031 also remained on HOLD for required coexistence with the user's normal OpenCode. Record and correct the whole-profile ownership assumption before claiming routine usefulness; preserve previous focused results and existing pending-effect safeguards. The [retrospective](../../design-history/forksync-decision-retrospective-2026-12-11.md#shared-profile-exclusivity-displaced-user-work-2026-12-14) explains the cause, impact and coordinator errors; [research](research.md#native-client-boundary-observation-2026-12-14) records the read-only boundary evidence. No runtime correction, live coexistence test or acceptance is claimed by this documentation patch.


  **T031 implementation update, December 14.** File-backed export, positive owned writer checks, legacy stop reconciliation, retained progress and optional resume context are implemented. The disposable installed-pair check kept a real user shell running across an owned HOLD, recovery and stop. See [R16](research.md#t031-implementation-and-measurements-2026-12-14) for scope and limits. The handoff records commands, test failures, corrections and live outcomes. The original turn was recovered without redispatch. The three profile exits were 1 (incomplete), 1 (complete with findings) and 0 (accepted). Independent ACCEPT closed F1–F4. The local destination is `16d786eb1e1681bfa8cedf62e92aff4f30f1ec18`, accepted/done. T031 remains open for unassisted usefulness and broader SC-006 evidence. F04 remains separate. See R16 for coordinator intervention and the parity witness limitation.

  **Coordinator review of published `fcd4252`:** all 26 published files match the handoff manifest. The recorded delivery and accepted ref are preserved. The [bounded follow-up](research.md#coordinator-review-of-delivered-t031-2026-12-14) keeps F4 assertion equivalence on coordinator HOLD pending exact candidate test/owner and review evidence; it does not reopen unrelated passed lanes or undo local acceptance. A separate small controller defect rejects the same already-consumed context before post-acceptance cleanup. A correction and focused controls are prepared; it is not yet corrected in `fcd4252`. Collect only the missing CLI-RS inputs and run the affected context controls. No fresh full profile, new migration or broader controller expansion is required for this review step.

  **Bounded follow-up, December 15:** the exact context-repeat patch is applied locally and its four affected public tests passed (64.875 seconds, exit 0). The accepted branch and journal are unchanged. This closes that small controller defect; publication in `f2553ed1e0e51aa36b3f9951d71e21ef75cbff0e` was independently verified by all four Git blob identities. It is not a new full-suite result. Exact CLI-RS source confirms that the retrying reader can hide a lost first input. [The next correction](research.md#bounded-t031-follow-up-review-2026-12-15) restores one Enter per action while preserving the strict status-flip assertion, with native positive/dropped-input controls and one affected parity lane. F4 stays on coordinator coverage HOLD pending those results; unrelated passed scopes and accepted history remain intact.

  **F4 local correction, December 15.** [R16 native evidence](research.md#t031-f4-native-parity-correction-2026-12-15) closes the coverage HOLD for the independently reviewed local patch. The old reader concealed the dropped Enter. The corrected reader sends one Enter and waits for both the status flip and unlocked selection. The final deep lane passed all 15 tests, exit 0. The accepted ref and journal remain unchanged. Integration is pending. T031 stays open, SC-005 remains unproven, and SC-006 and F04 retain separate scope.


  **Coordinator acceptance, December 15:** archive, source reconstruction, negative controls, readiness causality and final exits were independently verified; the exact local F4 correction is accepted with no further native rerun. The maintenance ref still contains the historical reader. [Integration](research.md#coordinator-acceptance-of-f4-evidence-2026-12-15) carries the verified correction into the next operator-selected wanted update through existing engineering context and normal IMPLEMENT/ACCEPT/promotion. No artificial same-endpoint batch or manual accepted-pair edit is required. The assisted result does not establish unassisted SC-005.

  **December 15 activation finding.** The operator-selected update to `978d8a812` retained draft `5c7e79d` before a HOLD with zero turns. [R16](research.md#t031-activation-exposed-previous-playwright-results-2026-12-15) identifies 12 exposed Playwright files after two ignore rulesets disappeared. Preserve them outside the checkout and reconcile the pending activation in the same batch. Draft conflicts, F4 integration, exact final validation and independent acceptance still require evidence. Keep T031 open.

  **December 15 IMPLEMENT hold.** Activation completed. [R16](research.md#t031-terminal-turn-and-contradictory-job-evidence-2026-12-15) records a terminal native turn, 179 changed tracked paths, contradictory background-job state and a separate incomplete result. Preserve and reconcile the existing attempt before choosing whether to continue or explicitly retire. Keep the accepted pair, writer checks, original report and F4 obligation intact. No new prompt, validation or acceptance is evidenced by this observation. T031 and SC-005 remain open.

  **December 15 recovery observation.** The [local helper stopped before cancellation](research.md#t031-recovery-stopped-before-cancellation-2026-12-15). The saved patch and matching F4 blob are partial evidence. Reconcile the same pending turn and verify the retained checkpoint before resuming engineering. Account for the 90 absent conflict paths during normal migration review. T031 remains open.

  **December 15 continuation.** The [original effect](research.md#t031-checkpoint-recovered-2026-12-15) closed at `891748a`. Resume retained `3497c4c`. Both the [proposal correction](research.md#t031-repeated-proposal-error-2026-12-15) and the [tool reader correction](research.md#t031-rust-prerequisite-2026-12-15) now have live evidence. The fourth IMPLEMENT reported a Rust prerequisite HOLD.

  **December 15, after Rust provisioning.** The [28th turn](research.md#t031-desktop-escape-2026-12-15) held at `a6dd2fc` with no pending effect. Establish the applicable drawer witness on the actual owner, preserving hover and no-hover, early Escape, nested dismissal, focus and overlay cleanup. Verify the reported Desktop changes in scope, preserve the F4 control and close any actual gaps. Full native validation and independent ACCEPT remain due. The accepted pair is unchanged. T031 and SC-005 stay open.

  **December 15, first validation of the new target.** [R16](research.md#t031-first-validation-of-aeaf4c5-2026-12-15) supersedes the earlier no-pending observation. The validation effect at `aeaf4c5` is pending with a known exit and unresolved cleanup. Verify the actual stop and all launched commands before recovery. Resolve the CLI-RS deep failure and client generation drift from their logs. Check variant focus after hovering fallback, including a no-Escape control. Require complete validation of the repaired tree and independent ACCEPT. No new exclusions. T031 and SC-005 stay open.

  **December 16, first independent cycle is next.** The [findings record](research.md#t031-findings-and-operator-handoff-2026-12-16) supersedes the pending-validation snapshot. Validation cleanup was reconciled. An IMPLEMENT prompt is pending after independent findings on `cbaf592`. Reconcile it before switching. Follow the [handoff decision](plan.md#first-independent-cycle-2026-12-16) for the first ordinary operator cycle. Completion of the large assisted migration is optional. For its delivery resolve F1 and F2, account for variant dismissal and demonstrate a complete successful profile and independent ACCEPT. Preserve the accepted pair until promotion. T031, SC-005 and SC-006 remain open.

  **December 16, repeat use.** [Reattachment failed before any jobs query](research.md#t031-prepared-fork-and-runtime-observation-2026-12-16). Identify the failed native check without replay or loss of work. Keep the fork ready between runs. Verify normal init can reuse accepted inputs without manual JSON assembly or evidence transfer, and rejects stale qualification. Exercise focused repair before whole-update readiness. Count any coordinator intervention. Keep T031 open.

  **December 16, after reboot.** [R16](research.md#t031-after-the-mac-restart-2026-12-16) identifies the failed check. The former runtime cannot be reattached after reboot. Recover the original prompt through its retained database with positive evidence for the previous generation and current writers. Preserve all work if terminal evidence is missing. No further supervised migration step is required to diagnose this defect.

  **December 16, bounded recovery.** [R16](research.md#t031-bounded-implement-recovery-2026-12-16) records one same-session recovery with terminal failure and verified export. The original effect is resolved. Checkpoint `309b440` preserves the three edits. No redispatch or new validation occurred. Keep T031 open with F1 and F2 unresolved and the accepted pair unchanged.

  **December 16, foreground control.** [Bounded recovery](research.md#t031-bounded-implement-recovery-2026-12-16) resolved the pending prompt. Keep the checkpoint and the accepted pair. [Foreground control](research.md#t031-foreground-control-2026-12-16) remains open under US3, FR-006, FR-009 and FR-020. Demonstrate one Ctrl+C, visible stop outcome, preserved progress and unaffected user work on disposable cases. A returned shell prompt or cancellation acknowledgement alone is insufficient. Keep the independent run and reuse of existing inputs as the milestone.

  **December 16, foreground slice verified on disposable cases.** [R16 measurements and limitations](research.md#t031-disposable-foreground-verification-2026-12-16) cover US3 and FR-006/007/009/015/020. One terminal Ctrl+C was acknowledged in 0.078 s and the private fixture child was reaped in 1.095 s. The unrelated process survived. Verified interrupt reached a separate validation lane in 0.589 s through reap. Missing archive evidence kept cleanup unknown and prevented rerun. Persistent 204 inventory blocked writes. No duplicate dispatch or CAS. Initial exit-1 failures exposed masked ACCEPT edits, an incomplete supervisor fixture and a status privacy sentinel collision. Preserving the specific failure, using the real controller and naming the relevant evidence fixed them. Focused reruns exited 0, with 50 distinct methods passing overall and one existing skip. Installed native release remains unverified. Keep T031 open for independent delivery and repeat use. No supervised work was resumed.

  **December 16, repeat path.** [Disposable evidence](research.md#t031-repeat-maintenance-2026-12-16) covers accepted-input reuse and refusal of stale inputs. Keep T031 open. Use an operator-selected update, record interventions and actual exits, and distinguish the first independent attempt from substantial independent acceptance.

  **December 17, first update from a prepared fork.** [First use and repair verification](research.md#first-update-verification-2026-12-17) cover the installed command contract, local settings, exact F0 admission, pre-batch recovery and accepted-pair reuse. The [first Mac attempt](research.md#operator-admission-failure-2026-12-17) failed before the plan. The former HOLD is a historical record after directory replacement. [Retry](quickstart.md#opencode-ten-commit-trial) from `cff22b3` in the existing clone. Record the withdrawn settings file and separate code patch as assistance. The [patch verification](research.md#first-use-patch-verification-2026-12-17) covers a fresh journal without a settings file, preserved development hooks, refusal, approval and reuse in a disposable environment. The [published default-selection correction](research.md#normal-opencode-runtime-selection-2026-12-17) removes the historical executable default. The live operator result remains open. Count any recovery intervention. T031, SC-005 and SC-006 remain open.

**December 17, unanswered prompt cancellation.** The operator's repeated Ctrl+C did not exit the first-use executable prompt. [Reproduction and correction](research.md#cancellation-at-an-unanswered-first-use-prompt-2026-12-17) exercise all first-use selections and first/repeat approval through the public CLI, plus remote interrupt of an incomplete redirected line. The affected foreground, first-run and repeat suites passed 39 tests on disposable Linux/Python 3.13. The actual Mac attempt still has no accepted update. Count the failed cancellation and retry as assistance. Keep T031, SC-005 and SC-006 open.

**December 18, first ten commits.** The [final journal and native reports](research.md#ten-commit-trial-outcome-2026-12-18) supersede the pending trial snapshot. The operator reached a provisional candidate and two complete red profiles. Independent ACCEPT never ran and the destination stayed at F0. Keep T031, SC-005 and SC-006 open. Use the next wanted update to measure delivery and intervention. Preserve the held batch and its original receipts.

**December 18, next independent cycle.** Exercise the [review order](../../docs/v0.2-design.md#8-maintenance-flow) on a new batch. Check that useful partial slices continue without review, independent findings reach IMPLEMENT before full validation, and an eligible unchanged-tree retry receives separate readiness review. Record full runs, their reasons, interventions and the actual delivery outcome. T031 remains open pending evidence from use.

**T031 modern-target update, December 19.** The [observed live-job HOLD](research.md#modern-target-trial-terminal-idle-with-running-job-2026-12-19) shows that terminal idle is not writer exit. Correct the ordinary admitted-turn wait to retain foreground ownership across positive activity without imposing the reconciliation timeout as an implicit whole-turn cap; preserve explicit limits, bounded recovery, stop, unknown-work and checkpoint/acceptance guards. The incomplete model envelope and apparently stalled focused core test are separate unresolved evidence, not a PASS or reason to select another endpoint. T031 and the real delivery/release criteria remain open.

### Long-run recovery slice (2026-12-19)

Completed on disposable fixtures, with [verification limits](research.md#directed-recovery-hardening-2026-12-19):

- [x] Journal the actual validation exit and immutable evidence before receipt creation. Exercise both persistence gaps, lost exit and drift.
- [x] Bound polling to the current prompt while retaining full export verification.
- [x] Recheck transient stop reads and report session, validation and lock activity through read-only status.
- [x] Guard new work on [disk headroom](contracts/cli.md#local-disk-headroom) while allowing pending recovery and checkpoints.
- [x] [Test](../../tests/directed/test_findings_loop.py) a rejected unknown finding, retained checkpoint, local tracking push after release and successful same-batch resume.
- [x] Reproduce the [stat-only assignment HOLD](research.md#ac31884-resumed-stat-only-hold-2026-12-19); derive tracked-worktree status from one content-aware observation and reconcile an exact completed retry proposal without another IMPLEMENT turn.
- [x] Reproduce [the ac31884 ID typo](research.md#ac31884-finding-id-hold-2026-12-19) across two reviews with overlapping local IDs. Bind [short references](plan.md#finding-reference-follow-up) to each dispatch and test lost acknowledgement, resume, stale and duplicate references and final closure.

**Open work**

- [ ] Exercise [phase 4 on macOS](plan.md#long-running-directed-recovery-slice-2026-12-19), including controller loss before durable wait evidence, reboot and ambiguous runtime teardown.
- [ ] Measure full export growth, disk headroom and cache reuse on macOS. Establish ownership and lifetime before cleanup or changes to the build profile.
- [ ] Complete phase 5 on a substantial wanted update. Record actual validation, independent final ACCEPT, destination, elapsed time and operator interventions. See the [observed result](research.md#exact-experiment-and-evidence) and [remaining evidence gaps](research.md#product-measurements-and-next-decisions).

### Directed decision integrity (owner assignment, December 21)

- [x] T032 Exercise false approvals through the CLI. Bind decisions to a verified native source and recheck continuing authority at admission and recovery.
- [x] T033 Qualify a deterministic versioned representation on that source. Replay the incident diagnostically and retain historical contracts.
- [x] T034 Bind the new review contract to an invocation reference, purpose, evidence and explicit outstanding objections.
- [x] T035 Keep rejection causes and bounded recovery durable, tighten unchanged-tree retry evidence and expose actionable dispositions.
- [x] T036 Qualify with isolated native experiments and repository regressions. Publish the verified changes. Leave operator migrations open.
- [x] T037 Reproduce the [9ac31f2 counterexamples](research.md#decision-finality-after-9ac31f2-2026-12-21).
  Preserve rejected objections and conflicting exports across resume,
  verify earlier readiness on session reuse, close the private generation
  before spending a run or advancing a ref, and exercise the real supervisor
  with isolated profiles. Reject masked retries and preserve finding instructions.
