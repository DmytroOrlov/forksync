# Tasks: Directed Fork Maintenance

**Input**: Design documents from `/specs/001-directed-maintenance/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included — required by spec FR-017/SC-001–SC-004 and quickstart §A. Synthetic tests use a scripted fake native client; they never count as live-runtime evidence (FR-018).

**Organization**: Grouped by user story for traceability. **All four P1 stories together are the initial usable product**; no story or phase is an independently deliverable MVP. The first coherent implementation run executes T001–T026 as one slice; phase checkpoints are validation gates, not delivery stops.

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
- [x] T002 [P] Create test support `tests/support/directed_fixture.py` (real-git U0/F0/E/T builder reusing `tests/support/git_fixture.py` pattern; scripted fake native client implementing the `NativeHTTPClient` subset used by `directed/native.py` with hooks for lost-ack, delayed admission, active-writer, and scripted file edits/verdicts; fixture recipe emitting the original native `receipt.json`/`commands.json` plus native log) and `tests/directed/__init__.py`. Accept: fixture builds a conflicted merge repo and a green fake turn end-to-end in a smoke test inside T009.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared mechanisms every story needs. Completing this phase alone delivers nothing usable; continue into US1–US4 in the same run.

- [x] T003 [P] Implement `src/forksync/directed/config.py`: `DirectedConfig` load/validate/freeze per contracts/config.md (unknown fields rejected; exact OIDs; accepted pair defaulted from `AcceptedState` with explicit values required to agree; qualification binding; single instruction-pair locator `node_modules/.forksync-inputs/batch-state.json`; `Limits` mapped by actual `project_inputs.Limits` field names with `quiescence_seconds` separate; `skip_implement` only for explicitly requested initially-clean draft). Persists `` data-model.md Batch.authority_json `` and `` data-model.md Batch.authority_sha256 ``. Accept: invalid/ambiguous config, wrong-pair, and drifted-resume configs fail closed with HOLD codes in T009 tests. (FR-001, FR-003, FR-011, FR-016)
- [x] T004 Implement `src/forksync/directed/state.py`: `DirectedStore` SQLite schema + transactions enforcing one non-terminal batch and ≤1 `pending` effect; batch transition `active→hold→active→accepted`; fields `` data-model.md Batch.batch_id ``, `` data-model.md Batch.project_id ``, `` data-model.md Batch.status ``, `` data-model.md Batch.destination_branch ``, `` data-model.md Batch.work_branch ``, `` data-model.md Batch.next_operation ``, `` data-model.md Batch.runtime_identity_json ``, `` data-model.md Batch.consumption_json ``, `` data-model.md Batch.amendments_json ``, `` data-model.md Batch.blocker_json ``; effects fields `` data-model.md Effect.effect_id ``, `` data-model.md Effect.batch_id ``, `` data-model.md Effect.kind `` (all kinds in data-model.md), `` data-model.md Effect.status ``, `` data-model.md Effect.intent_json ``, `` data-model.md Effect.observed_json ``, `` data-model.md Effect.created_at ``/`` data-model.md Effect.completed_at ``; write-once sha256 receipt files. Accept: second pending effect and second non-terminal batch are transactionally refused; intent persisted before effect completion is testable via T017 hooks. (FR-002, FR-008, FR-016)
- [x] T005 [P] Extract attributable staging in `src/forksync/git_engine.py`: add `inspect_workspace_changes`/`stage_workspace_changes` carrying the existing clean-index, unchanged-snapshot, unsafe-path, staged==observed, written-tree, and checkpoint-parent assertions **without** `path_is_authorized` scope; reimplement `inspect_assignment`/`stage_assignment` as scope-checking wrappers. Records `` data-model.md Checkpoint.checkpoint_id ``, `` data-model.md Checkpoint.batch_id ``, `` data-model.md Checkpoint.seq ``, `` data-model.md Checkpoint.commit ``, `` data-model.md Checkpoint.tree ``, `` data-model.md Checkpoint.parent ``, `` data-model.md Checkpoint.kind ``, `` data-model.md Checkpoint.source_turn_id ``, retained ref name in `` data-model.md Checkpoint ``. Accept: existing assignment/draft suites stay green unchanged (`tests/git/test_draft_engine.py`, assignment integration tests); new directed checkpoint (T011) uses the scope-free path. (FR-007, FR-017)
- [x] T006 Implement `src/forksync/directed/results.py`: dispatch assembly (frozen body + controller footer; full submitted text hashed as the new effective prompt version), per-turn `batch-state.json`/`history.json` generation at the single locator, IMPLEMENT/ACCEPT envelope parsing with controller-dispatched purpose/scope echo checks (agent never chooses narrower scope or purpose). Fields `` data-model.md Turn.role ``, `` data-model.md Turn.purpose ``, `` data-model.md Turn.status ``, `` data-model.md Turn.request_hash ``, result-envelope JSON in `` data-model.md Turn ``. Accept: malformed/duplicate/stale envelopes parse as incomplete, never success, in T014 tests. (FR-005, FR-014)
- [x] T007 Implement `src/forksync/directed/native.py`: `prepare_directed_environment` + batch-owned instance retained across restart (reattach only to verified owned runtime; fresh instance cannot prove old-writer quiescence); `runtime_start`/`session_create`/`prompt` effects; exact ordered native permission readback at session creation, recovery and dispatch; mini-dispatch (admission quiescence → `client.prompt` → ack identity check → `PromptDispatch`); single absolute turn deadline across chunked `observe_turn` calls; `interrupt_and_reconcile`; `export_session`; `probe_runtime` per research R2/R4. Fields `` data-model.md Batch.runtime_identity_json ``, `` data-model.md Batch.implement_session_id ``, `` data-model.md Batch.accept_session_id ``, `` data-model.md Turn.turn_id ``, `` data-model.md Turn.batch_id ``, `` data-model.md Turn.effect_id ``, `` data-model.md Turn.session_id ``, `` data-model.md Turn.prompt_message_id ``, `` data-model.md Turn.attempt_id ``, actual binding `{provider, model, variant, agent}` in `` data-model.md Turn ``, `` data-model.md Turn.tool_event_count `` retained via export. Accept: fake-client round-trip in T002/T009; live behaviour only via probe (T025). (FR-006, FR-009)
- [x] T008 Implement `src/forksync/directed/validation.py` core runner: verify clean exact candidate before/after, verify recipe bytes **and** independently hashed invocation metadata, run frozen argv directly (file-backed streams, real child exit, process/cleanup outcome, no retry replacing results, exactly one stdout archive path), then extract/cross-check the native `receipt.json`+`commands.json` records (native logs/Playwright reports) against the recipe-derived frozen inventory; cleanup from the recipe's own per-command records, no project ForkSync protocol. Fields `` data-model.md ValidationReceipt.receipt_id ``, `` data-model.md ValidationReceipt.batch_id ``, `` data-model.md ValidationReceipt.candidate_commit/tree `` (`` data-model.md ValidationReceipt.candidate_commit ``/`` data-model.md ValidationReceipt.candidate_tree ``), `` data-model.md ValidationReceipt.parent ``, `` data-model.md ValidationReceipt.recipe_sha256 ``, `` data-model.md ValidationReceipt.recipe_metadata_sha256 ``, `` data-model.md ValidationReceipt.exit_code ``, `` data-model.md ValidationReceipt.execution_complete ``, `` data-model.md ValidationReceipt.selected_commands ``, archive/stdout/stderr refs+sha256 in `` data-model.md ValidationReceipt ``, workspace before/after hashes in `` data-model.md ValidationReceipt ``, `` data-model.md ValidationReceipt.failures_json ``, `` data-model.md ValidationReceipt.gaps_json ``, `` data-model.md ValidationReceipt.exclusions_json ``, `` data-model.md ValidationReceipt.created_at ``. Accept: fixture archive round-trip in T009/T021; incomplete ≠ complete-red distinguished in status. (FR-010, FR-012)

**Checkpoint**: Foundation mechanisms exist and are unit/fixture-tested — not a deliverable; proceed directly to US1 in the same run.

---

## Phase 3: User Story 1 — Maintain an actual fork to a selected endpoint (Priority: P1)

**Goal**: Public directed path takes a valid pair to a protected destination CAS with exact final validation and fresh final ACCEPT; mechanical-only still passes the full gate; a second batch starts from the recorded accepted pair. (FR-001–FR-005, FR-013–FR-015; SC-001)

**Independent Test**: quickstart A1, A2 (happy half), A14 green, plus second-batch control (quickstart §A addendum).

### Tests for User Story 1

- [x] T009 [P] [US1] Write `tests/directed/test_end_to_end.py`: A1 conflicted happy path, A2 mechanical-only (`skip_implement:true`, clean draft → validation + final ACCEPT still run), A14 green promotion, installed-package instruction-resource read (T001), and second consecutive batch from recorded accepted pair with the obsolete original source branch unmoved (destination-branch authority per research R10: `OperationAuthority.original_branch=destination_branch`). Assert destination moves only on promotion and `AcceptedState` fields (below) are recorded. (SC-001)
- [x] T010 [P] [US1] Write `tests/directed/test_promotion_gate.py`: A3 intermediate PASS rejected with zero ref movement, A4 stale PASS after changed candidate, changed destination tip, wrong parent/tree, protected-input/metadata tamper (A18 parts). Every negative asserts the exact destination ref is unchanged. (SC-002)

### Implementation for User Story 1

- [x] T011 [US1] Implement `src/forksync/directed/gitsteps.py`: init sequencing (verify identities/ancestry/cleanliness before any ref mutation; `destination_init` effect to ensure destination at F0; `prepare_draft`+provisional+`retain_draft_objects`/`retain_stage_objects`/`retain_provisional`; `activate` effect + work-branch activation; freeze knowledge/validation-authority/instructions/recipe metadata from F0; refuse unaccounted legacy writer/pending effect) and shaping (`shape` effect: `create_provisional_commit` parent=E, `retain_candidate`, adopt with exact old/new work-ref recorded). Fields `` data-model.md Batch.destination_expected ``, `` data-model.md Batch.draft_commit ``, `` data-model.md Batch.draft_tree ``, `` data-model.md Batch.current_checkpoint_commit ``/`` data-model.md Batch.current_checkpoint_tree `` (as `` data-model.md Batch.current_checkpoint_commit/tree ``), `` data-model.md Batch.final_candidate_commit ``/`` data-model.md Batch.final_candidate_tree `` (as `` data-model.md Batch.final_candidate_commit/tree ``), `` data-model.md Effect.kind `` values `destination_init|draft|activate|shape`. Accept: T009/T010 pass; destination untouched during engineering. (FR-001–FR-004, FR-013)
- [x] T012 [US1] Implement `src/forksync/directed/controller.py` core loop `drive_batch` + `init_batch`: lock, authority/originals verification, next-operation execution, IMPLEMENT (or explicit initial skip) → checkpoint → shape → validation (T008) → fresh final ACCEPT → single `evaluate_promotion_gate` → `promotion` effect (persist intent incl. gate hash, CAS via `update_ref_cas`, observe) → complete effect writing `` data-model.md AcceptedState.project_id ``, `` data-model.md AcceptedState.accepted_upstream ``, `` data-model.md AcceptedState.accepted_fork ``, `` data-model.md AcceptedState.batch_id ``, final-tree contract/keepers/seams hashes in `` data-model.md AcceptedState ``, `` data-model.md AcceptedState.updated_at `` → recorded `return_checkout` effect (switch with `--no-overwrite-ignore` to actual post-CAS tip). Accept: T009 green incl. second batch; T010 negatives move zero refs. (FR-013–FR-015)
- [x] T013 [US1] Implement `src/forksync/directed/cli.py` and register `directed` subcommands in `src/forksync/cli.py` (`probe/init/run/resume/status/interrupt`; run≡resume core; status payload per contracts/cli.md; exit-code semantics incl. “exit 0 ≠ accepted”); in the same change, legacy **mutating** entry points (`onboard/run/resume/recover` handlers in `src/forksync/cli.py`) refuse a directed-owned repository under the canonical lock while read-only legacy commands and all legacy behavior on other repositories stay unchanged. Accept: CLI tests in T009 use only the directed commands; legacy-refusal asserted in T010; existing CLI suites stay green. (FR-008, FR-015)

**Checkpoint**: US1 synthetic path works through the real final gate — still not deliverable alone; US2–US4 continue in the same run. Co-implement the gate and its validation prerequisites (T008/T012/T022/T023, with T020/T021 tests as needed) rather than temporarily weakening the gate to obtain US1 PASS. A not-yet-supported gate condition must fail closed. No test-only promotion bypass.

---

## Phase 4: User Story 2 — Correct real findings without manual orchestration (Priority: P1)

**Goal**: ACCEPT FINDINGS are retained verbatim and handed unchanged to IMPLEMENT through the same public path; only explicit independent verification closes a blocking finding; incomplete/no-progress turns HOLD safely. (FR-005, FR-014; SC-002)

**Independent Test**: quickstart A5, A6, and A2 second half (FINDINGS after initial skip still dispatches IMPLEMENT).

### Tests for User Story 2

- [x] T014 [P] [US2] Write `tests/directed/test_findings_loop.py`: A5 verbatim handoff in batch-state (not rewritten prompt), addressed≠closed, omitted-previous-finding blocks, explicit closure on repaired exact candidate, stale/mislabelled-purpose rejection, A6 plan-only/missing-envelope IMPLEMENT (attributable edits checkpointed, operation incomplete HOLD, never promoted), A2 FINDINGS-after-skip dispatches IMPLEMENT, no-progress retry HOLDs. Assert rejected candidates/checkpoints/receipts retained. (SC-002)

### Implementation for User Story 2

- [x] T015 [US2] Implement findings retention/handoff in `src/forksync/directed/controller.py` + `src/forksync/directed/results.py`: namespace finding ids by ACCEPT turn (`` data-model.md Finding.finding_id ``), store verbatim payload fields `` data-model.md Finding.requirement ``, `` data-model.md Finding.owner ``, `` data-model.md Finding.evidence ``, `` data-model.md Finding.required_outcome ``, `` data-model.md Finding.decisive_verification ``, `` data-model.md Finding.blocking `` with `` data-model.md Finding.batch_id ``, `` data-model.md Finding.source_turn_id ``, `` data-model.md Finding.status ``, `` data-model.md Finding.created_at ``, `` data-model.md Finding.addressed_by_turn_id ``; IMPLEMENT repair turn may set addressed only. Accept: T014 verbatim/addressed assertions pass. (FR-005)
- [x] T016 [US2] Implement explicit independent closure in `src/forksync/directed/controller.py` gate path: a final/final-followup PASS closes a finding only via `resolved_finding_ids` naming it on the exact new candidate (`` data-model.md Finding.closed_by_accept_turn_id ``, status `closed` in `` data-model.md Finding.status ``); omission, IMPLEMENT repair claims, and self-reported final purpose from an intermediate invocation never close or promote; changed premises reopen dispositions/findings. Accept: T014 closure/omission purpose cases pass with zero ref movement on negatives. (FR-014, FR-015)

---

## Phase 5: User Story 3 — Resume safely after interruption (Priority: P1)

**Goal**: Interruption at any protected boundary resumes from durable next-operation + pending effect without duplicate dispatch, destructive restore, or lost consumption. (FR-002, FR-008, FR-009, FR-016; SC-003)

**Independent Test**: quickstart A8–A13 plus init/activate/runtime-start/session-create/shape/return-checkout crash controls (§A addendum).

### Tests for User Story 3

- [x] T017 [P] [US3] Write `tests/directed/test_recovery.py` porting decisive scenarios from `tests/integration/test_m2_recovery.py` + `tests/runtime/test_session_protocol.py` onto the directed public path: crash during init/activate/native-launch/session-create/shape/return-checkout; A8 lost-ack (admitted → observed once; delayed-POST/absent-history+idle → HOLD, prompt count stays 1); A9 interrupt-ack with active writer (retained instance/DB reconciled before resume); A11 crash-after-CAS; A12 old/intended/third refs; A10 unknown-work/ignored-collision preservation; A13 cumulative consumption + `--replace-model` amendment across restart. (SC-003, FR-017)

### Implementation for User Story 3

- [x] T018 [US3] Implement durable reconciliation in `src/forksync/directed/controller.py` + `src/forksync/directed/native.py`: resume always continues `` data-model.md Batch.next_operation `` (including interrupted init — never a fresh loop from IMPLEMENT); per-kind effect reconciliation for `runtime_start|session_create|prompt|checkpoint|restore|shape|validation|promotion|return_checkout` (`` data-model.md Effect.kind ``); prompt `abandoned_not_dispatched` (`` data-model.md Effect.status ``) only on positive non-admission proof, otherwise HOLD with no new prompt id; reattach-or-quiesce owned runtime and verify *all* writers/validation children before checkpoint/restore/promotion; model replacement recorded in `` data-model.md Batch.amendments_json `` with cumulative `` data-model.md Batch.consumption_json `` never reset. Accept: T017 passes; delayed-admission case HOLDs with prompt count == 1. (FR-002, FR-009, FR-016)
- [x] T019 [US3] Implement interrupt + safe-restore path in `src/forksync/directed/controller.py`/`gitsteps.py`: SIGUSR1/SIGINT event checked between bounded native requests under the single turn deadline; on interrupt, `interrupt_and_reconcile` then quiescence proof before any checkpoint; restore only attributed observed-turn paths via `rollback_to_anchor` (`` data-model.md Effect.intent_json `` restore form), unknown work preserved byte-exact with HOLD. Accept: T017 A9/A10 cases pass; ack-alone never checkpoints or restores. (FR-007, FR-009)

---

## Phase 6: User Story 4 — Accept based on real evidence, not green counts (Priority: P1)

**Goal**: Exact per-observation validation accounting; complete nonzero exits preserved when every failure has a valid policy-permitted independent disposition; gaps/incomplete/missing evidence block. (FR-010–FR-012; SC-004)

**Independent Test**: quickstart A14–A17 through the final gate, plus offline extractor validation against retained archives (no baseline rerun).

### Tests for User Story 4

- [x] T020 [P] [US4] Write `tests/directed/test_validation_gate.py`: A15 exact executed inherited failure permits promotion with exit still 1; different failed test in same historically-red lane, reference exclusion substituted for executed failure, A16 two-failures-one-disposition and candidate-red block; A17 setup/cleanup failure, receipt HOLD/error, missing lane/report, zero selection, selection gap, invalidated exclusion, missing inventory, lost exit, stale receipt, recipe/metadata drift all block as incomplete/gap — none waivable as inherited. Assert status distinguishes complete-nonzero from incomplete. (SC-002, SC-004)
- [x] T021 [P] [US4] Write `tests/unit/test_validation_observations.py`: extractor unit tests over native-shape fixture archives and the retained real archive (exact Bun/Playwright failure identities from native logs/reports, counts reconcile, limitations recorded; duplicate/unsafe zip members and hash mismatches rejected). No live OpenCode baseline run required. (FR-012, FR-017)

### Implementation for User Story 4

- [x] T022 [US4] Extend `src/forksync/directed/validation.py` accounting: exact lane sets derived from the frozen recipe declarations, available selection from native logs/reports at each source (with explicit limitations where the runner suppresses identities), and coverage differences against applicable F0/E evidence; per-observation failure records (whole-command identity only for genuinely indivisible checks, per-rule identities for ast-grep suites); setup/build/cleanup/pending/exclusion-partition/count mismatches recorded as gaps in `` data-model.md ValidationReceipt.gaps_json `` (never inherited failures); failures in `` data-model.md ValidationReceipt.failures_json `` keyed by receipt-local observation id, exclusions kept separate in `` data-model.md ValidationReceipt.exclusions_json ``. Accept: T020/T021 pass; Python performs no semantic test interpretation. (FR-010–FR-012)
- [x] T023 [US4] Implement disposition validity + gate wiring in `src/forksync/directed/validation.py`/`controller.py`: each failed observation needs a unique disposition (`` data-model.md Disposition.receipt_id ``, `` data-model.md Disposition.observation_id ``, `` data-model.md Disposition.kind `` = `inherited_preexisting`, `` data-model.md Disposition.reference_receipt_id ``, `` data-model.md Disposition.reference_observation_id ``, `` data-model.md Disposition.accept_turn_id ``, `` data-model.md Disposition.policy_ref ``) citing an *actual executed* matching reference observation, permitted by frozen policy+qualification, and listed by the exact current ACCEPT. Account for coverage differences through independently assessed equivalence or frozen-authority support for upstream-only retirement or nonapplicability. Before CAS, correctable omissions return to ACCEPT on the same receipt. Exclusions are separate and PASS cannot override missing accounting. Accept: T020 A15/A16/A17 decisive cases pass; real nonzero exit preserved in receipt and status. (FR-011, FR-012, FR-014, FR-015)

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Retained regressions, live-evidence separation, final verification. Synthetic completion does not claim qualification (FR-018) or SC-005.

- [x] T024 [P] Run retained mechanism suites unchanged — `tests/git/test_draft_engine.py`, `tests/unit/test_validation_recipe.py`, `tests/runtime/test_session_protocol.py`, plus assignment/M2 suites covering the T005 refactor — via `PYTHONPATH=src:. python3 -m unittest discover -s tests -v` (excluding live-gated probe tests), and fix regressions introduced by this slice, without unrelated repairs or weakened assertions. Preserve exact pre-existing failures if encountered; report unresolved applicable gates rather than claiming green. Accept: retained regression guarantees supported; record actual exit and any unresolved blockers.
- [ ] T025 [P] Add live-gated `tests/directed/test_native_probe.py` (skips unless operator env supplies executable/config; exercises T007 `probe_runtime` per-boundary checks incl. ACCEPT edit-denial and IMPLEMENT edit in scratch repo) and record in its module docstring that probe/qualification/first-real-migration are distinct delivery evidence, never satisfied by T009–T023 synthetic results. Accept: skipped-with-reason locally; fails closed (named HOLD code) when env is supplied but boundaries mismatch.
- [x] T026 Final verification in `specs/001-directed-maintenance/quickstart.md` terms: full `tests/directed` discovery selects a nonzero number of tests and exits 0 with A1–A18 passing and destination movement only in authorized positive cases; grep confirms directed code manufactures no legacy records (no imports of `maintenance`/`assignment_plan`/`Store` schema from `src/forksync/directed/`); installed-package instruction read re-verified. Accept: evidence reported with synthetic vs live clearly separated; SC-005 left explicitly to the first real migration.

The residual verification logs are under `evidence/directed-development/residual-08e03f7/`. Discovery ran 233 tests with two directed fixture failures and three skips (exit 1). Both corrected fixtures passed targeted reruns. The retained regression suites passed their applicable cases. T026 remains open under its aggregate exit criterion. The opted-out live probes and the historical indistinguishable concurrent-writer control retain their skip evidence.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks all stories. Not a deliverable checkpoint.
- **User Stories (Phases 3–6)**: all depend on Foundational and, in the single implementation run, on the preceding story's controller work (US2 findings loop and US3 recovery build on US1's loop; US4 gate hardening builds on US1's gate). Execute sequentially US1 → US2 → US3 → US4 within the run; do not stop after any single story.
- **Polish (Phase 7)**: depends on US1–US4.

### User Story Dependencies

- **US1 (P1)**: after Foundational; establishes init/loop/promotion spine.
- **US2 (P1)**: after US1 loop exists; independently testable via T014 once T015/T016 land.
- **US3 (P1)**: after US1; T018/T019 harden the same controller/native paths.
- **US4 (P1)**: after US1 gate + T008 runner; T022/T023 complete exact accounting.

### Within Each User Story

- Tests written first and failing (template rule), then implementation; each story's checkpoint is a validation gate inside the single run, not a shipping boundary.

### Parallel Opportunities

- T001 ∥ T002 (disjoint files); T003 ∥ T005 (config vs git_engine); per-story test pairs T009∥T010, T020∥T021, and T024∥T025 across stories once their fixtures/core exist. Controller/state/native/validation implementation tasks are sequential (shared files).

---

## Parallel Example: User Story 4

```bash
# Launch together (disjoint test files, after T008 fixture exists):
Task: "T020 [P] [US4] Write tests/directed/test_validation_gate.py (A14–A17)"
Task: "T021 [P] [US4] Write tests/unit/test_validation_observations.py (extractor units)"
```

---

## Implementation Strategy

### One coherent run (authoritative for this feature)

1. Complete Phase 1 (Setup) + Phase 2 (Foundational).
2. Continue **without stopping** through US1 → US2 → US3 → US4 to Phase 7.
3. Validate at each phase checkpoint using that story's quickstart scenarios; a checkpoint failure returns work to that story's implementation tasks, it does not ship a partial product.

**Suggested MVP scope**: none smaller than the full slice — template “MVP = US1 only” is explicitly superseded by the feature direction (all four P1 stories constitute the initial usable product; US1 alone lacks findings correction, recovery hardening, and exact accounting).

### Incremental validation (not delivery)

1. Setup + Foundational → fixture/unit mechanisms exercised by T009 scaffolding.
2. US1 → A1/A2/A14 + second-batch + gate negatives (T009/T010).
3. US2 → A5/A6 findings loop (T014).
4. US3 → A8–A13 recovery (T017).
5. US4 → A15–A17 exact accounting (T020/T021).
6. Polish → retained regressions + synthetic/live separation (T024–T026); SC-005 only via a later real migration.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks. [USn] tasks are traceability groupings inside one run, not separate releases.
- Requirement traceability: each implementation task cites its FRs; each test task cites its SC/quickstart scenarios. Field constraints are cited to data-model.md by `Entity.field`; tasks add narrowing only where stated (e.g. T018 positive-non-admission rule restates the canonical `` data-model.md Effect.status `` constraint for `abandoned_not_dispatched`).
- Avoid: legacy record manufacturing, second validation runner/DSL, lane-level waivers, self-reported purpose/scope, prompt-id reminting to bypass ambiguity, moving an obsolete original branch for later batches.
- Keep all development changes in the working tree; the operator owns Git staging, commits, history and push. Verify new behavioral tests fail for the intended reason before the corresponding fix, where applicable.

<!-- DIRECTED-REGRESSION-52a74d61 -->
### Final exact-source regression (2026-12-11)

Controller source `52a74d6146dc5c8542b5b91d90cffe0a7d650fa1`, tree `378868ea32193823ac8ecf750492ca2aa3707999`, clean before and after. Python 3.15.2 on macOS, complete unittest discovery: **234 selected, 231 passed, 3 skipped, 0 failures/errors; actual exit 0**. Installed-wheel instruction verification and directed recovery/promotion controls passed. The original gate wrapper returned `REGRESSION_HOLD` solely because it expected the earlier 233-test count; do not reinterpret this as a test failure or overwrite the original receipt. All three skips retain their original reasons: live directed probe not opted in, historical indistinguishable concurrent-writer control outside the approved exclusive-writer premise, and legacy live M1 profile not provisioned. T026's regression evidence is closed; T025/live runtime qualification, real OpenCode receipt qualification, SC-005 and F04 remain separate. The raw bundle SHA256 is `19c99d45a1a4dd1c504afa522e9119704d08768a1485173ddfdfd658bc010e7f`, log SHA256 `267f214f3782a49254b141e82f22c9822bcc32fc46901dce1e9c952e3623be57`, retained under `evidence/directed-development/final-gate-52a74d61/`. No full profile rerun is required to repair the count guard.

