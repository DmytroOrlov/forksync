# Feature Specification: Directed Fork Maintenance

**Feature Branch**: `main`
**Feature Directory**: `specs/001-directed-maintenance`
**Created**: 2026-12-10
**Status**: Draft for operator-approved planning

**Input**: Deliver the smallest complete resumable ForkSync v0.2 path for one operator-selected endpoint, using the established two-operation native engineering loop. See [v0.2 design](../../docs/v0.2-design.md) and the latest [decision and reuse boundary](../../docs/v0.2-experiment/coordination.md#product-transition-2026-12-10). The next wanted migration will test the product, not precede controller development as a manual experiment.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Maintain an actual fork to a selected endpoint (Priority: P1)

As an operator I select a known accepted fork/upstream pair, endpoint, local maintenance destination, project authority and independent runtime. ForkSync prepares the mechanical net delta, lets IMPLEMENT adapt it, shapes the final candidate, obtains native validation and fresh independent final ACCEPT, and advances the destination only when the complete acceptance gate succeeds.

**Independent Test**: Exercise the public directed entry point on a disposable repository and controlled native interface; then exercise it on the next wanted real interval. The local destination remains at its prior tip until exact final acceptance. A subsequent batch can use the newly recorded accepted pair.

**Acceptance Scenarios**:

1. Given a valid starting pair and descendant endpoint, when adaptation and final acceptance succeed, then the destination points to the accepted final commit, its exact tree is the tested/reviewed tree, and its parent is the selected endpoint.
2. Given mechanical integration with no additional engineering needed, when the final candidate is prepared, then full applicable validation and independent final acceptance are still mandatory.
3. Given an intermediate PASS, stale candidate verdict, changed frozen input, unaccounted writer, wrong parent/tree or changed destination tip, then no accepted ref advances.

### User Story 2 — Correct real findings without manual orchestration (Priority: P1)

As an operator I expect the controller to preserve rejected candidates and hand the actual ACCEPT findings and applicable evidence directly back to IMPLEMENT, rather than requiring me to write a new assignment or reconstruct the investigation.

**Independent Test**: A controlled session discovers a consequential problem, reports FINDINGS, implements a repair and independently reassesses the new candidate through the same public entry point.

**Acceptance Scenarios**:

1. Given actionable FINDINGS, then the controller retains the original report and rejected checkpoint and supplies the finding to the selected implementation operation unchanged, within the approved budget and authority.
2. Given a repair, then the previous final verdict cannot promote the new commit; the applicable final evidence and review must cover its new identity.
3. Given a plan-only native response or missing decision, then the operation remains incomplete; given a material unresolved blocker or a retry with no changed premise/useful remaining work, then the controller reports actionable HOLD rather than inventing completion or retrying indefinitely.

### User Story 3 — Resume safely after interruption (Priority: P1)

As an operator I can interrupt and resume a batch without redoing completed work, redispatching an ambiguous prompt, or destroying my own changes.

**Independent Test**: Inject interruptions at protected effect boundaries through the directed public entry points and resume from persisted state.

**Acceptance Scenarios**:

1. A lost dispatch acknowledgement does not create a second model turn; an interrupt acknowledgement with a live or unknown writer does not permit replay or rollback.
2. A checkpoint/ref mutation completed before a controller crash is reconciled from actual Git state without replaying the effect; an unexpected third ref identity gives HOLD.
3. Unknown workspace changes, ignored-path collisions or unknown external effects are preserved and block destructive recovery. Completed attributable work and cumulative consumption survive restart and authorized model changes.

### User Story 4 — Accept based on real evidence, not green counts (Priority: P1)

As an operator I can use the maintained project's actual native recipe and retain its true outcomes, including inherited failures, without turning Python into a semantic reviewer or making unrelated upstream cleanup a universal prerequisite.

**Independent Test**: Drive green, policy-permitted inherited red, candidate red, absent/zero-selection, lost-exit and changed-identity cases through the final acceptance path.

**Acceptance Scenarios**:

1. The controller executes the approved full profile on the exact final shaped candidate; both agents can execute appropriate native checks through the same frozen recipe.
2. A nonzero exit remains nonzero. A complete observed run can be accepted only when every failed observation is accounted for, each nonblocking disposition is applicable and explicitly permitted by policy, and required behavior is established. A violated mandatory requirement cannot be waived by a reference failure.
3. A missing check, unknown failure, invalidated exclusion, zero selection, lost result or unaddressed material red blocks acceptance; PASS cannot override the missing disposition. An equivalent assertion requires evidence of equivalent or stronger behavior under frozen policy.

### Edge Cases

- Dirty starting checkout; unsupported Git configuration/path type; wrong repo, branch or ancestry; second controller; protected input, recipe or runtime drift.
- Clean merges with indirect semantic effects; changes outside initial conflict paths; renamed/deleted assertions; no source change after a completed turn.
- Native session success with no valid operation result; earlier assistant turn mistaken for current; model/effort mismatch; ambiguous dispatch, interrupt or validation process state.
- Infrastructure interruption during draft creation, staging, checkpoint, shaping, full validation or destination CAS; later operator work must not be erased.
- Same test name with changed fixture/dependencies/environment; complete red profile versus incomplete execution; unknown skip/exclusion or selected-test inventory. Rejected and repaired evidence must remain distinct.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Support one operator-selected repository and ordinary maintenance checkout, accepted upstream/fork pair, distinct authorized local destination branch, strict descendant endpoint E and optional pinned descendant target T. Validate the identities and ancestry before mutating work. No automatic endpoint selection or remote publication.
- **FR-002**: Keep one canonical repository lock and one pending controller external effect per repository. Preserve exact effect intent, expected prior state and observations before execution; reconcile the actual outcome before dependent execution. All mutating paths must enforce authority and recovery gates.
- **FR-003**: Freeze exact project Contract, Keepers, Seams, validation authority, recipe bytes/invocation, applicable reference receipts, runtime identity, selected prompt versions, role/model and operator policy. Resolve project-configured paths deterministically; missing/ambiguous explicit configuration is HOLD. Protect the controller's originals, verify copies and metadata, and prevent operational inputs from entering the product tree.
- **FR-004**: Prepare the explicit-base mechanical net delta from U0/F0 to E, retain result tree, conflict stages, needed source objects and evidence, and keep the destination at its expected accepted tip during engineering. Supply read-only access to relevant U0/F0/E/T source and assertions, including renames and deletions.
- **FR-005**: Dispatch the selected fixed IMPLEMENT v3 and Alternative ACCEPT instructions with current factual state and relevant history. No mandatory planner, generated assignment, path allocation, coordinator, challenger, or summarization turn. IMPLEMENT chooses the engineering approach and may edit attributable unprotected product paths beyond textual conflicts. ACCEPT is independent and read-only with respect to product source/tests, Git and protected authority; focused native validation is allowed. No live user services or unapproved external effects.
- **FR-006**: Use an independent verified OpenCode runtime outside the maintained checkout. Attribute each turn and tools to the exact requested/current session and prompt, actual role/model/effort and terminal observation. Native success alone is insufficient. Preserve raw exports and semantic reports once. Prevent old-turn results, unauthorized model changes or implementation context from satisfying independent final review. No claim of OS sandboxing.
- **FR-007**: The operator provides exclusive checkout write access to the controller and its admitted writer for as long as an unresolved operation may write, including during HOLD. After every completed file-changing model prompt, establish writer quiescence, protect inputs/refs/index, observe the attributable delta and retain its exact checkpoint. Preserve valid partial work. Verify the exact staged paths, staged tree, commit parent and observed result. The ownership premise provides neither OS containment nor detection of indistinguishable unauthorized concurrent writes.
- **FR-008**: Persist sufficient compact state, immutable history, source refs and receipts to continue after session or controller loss. Expose an actionable run/resume/status path, including expected identities, current checkpoint, pending effect, blocker, next action and consumption. Do not require database inspection to recover routine failures.
- **FR-009**: On interruption, establish the actual effect outcome and writer quiescence before retry, rollback or another write. Reconcile lost prompt acknowledgement with exact current turn; never blindly redispatch. Restore only attributable work to a known pre-turn anchor when permitted; unknown writes/effects or contradictory observations give HOLD with evidence preserved.
- **FR-010**: Use the same approved project recipe for controller and agents. The controller independently invokes the complete applicable native profile on the exact final shaped result, with locked prerequisites and authorized public environment. Retain raw logs, real argv/cwd, source/runtime/tool identities, selection, exits, skips, exclusions and missing results. No additional suite namespace or generic test DSL. Recipe/coverage changes require independent qualification and explicit authority for weakened obligations.
- **FR-011**: Establish sufficient F0 and E reference evidence before relying on it for migration acceptance. T provides future context. Use T evidence for current obligations only when the operator's frozen qualification independently establishes applicability to E. Reference failures remain executed observations. Missing material prerequisites can block an actual run or promotion without blocking development of the controller.
- **FR-012**: Distinguish complete nonzero native execution from incomplete/missing execution, unexpected infrastructure and lost exit. Account for every failed selected observation and every unexplained gap in expected execution or coverage with a compact machine-correlatable disposition against its exact receipt and frozen policy. Approved unchanged exclusions and expected skips remain recorded without repeated adjudication. Missing mandatory evidence is not an inherited failure. Python checks complete accounting, identity and authorization of evidence/dispositions; independent ACCEPT judges materiality, semantic applicability, causality and assertion strength. Do not infer semantic correctness from names, counts or string matches.

  The recipe must positively account for all launched native writers before the controller resolves its pending validation effect. A stopped incomplete run still lacks acceptance evidence. Removed upstream-only coverage can be retired or deemed nonapplicable when independent ACCEPT justifies the decision against frozen authority. A disposition cannot waive a mandatory fork behavior or missing mandatory execution.
- **FR-013**: Shape one final product commit with E as parent before final acceptance in this first delivery slice. Preserve operational checkpoint history separately. Verify final product tree, commit, parent and required knowledge changes; no post-review product or documentation edit becomes accepted silently. Optional functional multi-commit packaging is not required for this first slice; do not preclude it by coupling acceptance to incidental history shape.
- **FR-014**: Require a fresh independent final ACCEPT for every batch, including mechanical-only work; a targeted final follow-up may retain the independent review context after repair. Bind verdict to exact candidate commit/tree, frozen authority, review purpose, applicable evidence and outstanding findings. PASS requires all applicable mandatory obligations and complete observation accounting with policy-permitted dispositions under FR-012. Intermediate PASS cannot promote; plan-only/no verdict is incomplete; FINDINGS routes directly to IMPLEMENT; unresolved HOLD remains explicit.

  Before any promotion intent exists, a correctable disposition or closure omission holds with the rejected review preserved and a new ACCEPT as the durable next operation. Pass the exact blocker to that reviewer and reuse the unchanged candidate and sufficient validation receipt.
- **FR-015**: One protected local promotion operation checks all mandatory mechanical gates, including exact final review identity/purpose, complete applicable validation, policy-permitted exception dispositions, no outstanding material findings, writer quiescence, authority and expected destination tip. Persist intent, CAS the destination, observe actual ref, and durably reconcile accepted upstream/fork pair and verified knowledge. Resume uses the same gate for any new ref mutation; recovery of an already-performed CAS completes only the corresponding durable record. No bypass via legacy command or resume.
- **FR-016**: Retain cumulative model/validation consumption and operator interventions; obey explicit operator limits without resetting them on retries or fallback. Initially use the configured role models (same model permitted); support safe operator-authorized continuation/model replacement after reconciliation. Automatic routing, capability scoring and speculative retry policies are excluded.
- **FR-017**: Keep existing accepted code/tests for reused Git, lock and recipe mechanisms. Preserve or port decisive native turn, stale identity, writer recovery, ref CAS and rollback controls when legacy interfaces are replaced. The new public path must prove negative cases, not just reuse green v0.1 suites. Do not restore old assignments/feasibility/obligation-table orchestration or adopt its state format merely for compatibility.
- **FR-018**: Record actual engineering and validation limits, human work and next-action evidence. No autonomous reliability, economic threshold, full OpenCode qualification or F04 packaged-release claim follows from synthetic tests or this scoped controller implementation.

### Key Entities

- **Batch authority**: pinned repository, destination, U0/F0/E/T, exact frozen inputs, runtime, models and policy.
- **Current checkpoint and final candidate**: recoverable Git state versus exact endpoint-shaped result eligible for final assessment.
- **Execution/validation record**: attributable prompt, actual observations, immutable reports and raw receipts, including exceptions and applicable dispositions.
- **Pending effect**: one unresolved controller operation with expected pre-state and identity of its intended effect.
- **Accepted pair**: the verified upstream endpoint and exact accepted fork tip, recoverably associated with final acceptance and knowledge.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The public directed entry points complete a synthetic end-to-end run with exact final validation, independent final verdict and protected local CAS; the next run can use the accepted pair. A mechanical-only candidate also passes through the final gate.
- **SC-002**: Through that same path, a controlled FINDINGS result is handed back unchanged, the corrected candidate is reshaped/reviewed, and a stale or intermediate PASS, an unaccounted failed observation, unresolved mandatory failure, incomplete receipt or protected-state mismatch advances zero accepted refs.
- **SC-003**: Deterministic interruption tests prove no duplicate dispatch after lost acknowledgement, no destructive restore with an unaccounted writer/unknown work, and correct reconciliation of old/intended/third ref states. Retain decisive pre-existing assertions for every reused or replaced critical mechanism.
- **SC-004**: The real native interface and project recipe are exercised with exact model/turn/runtime/candidate attribution and unmasked exits. Native and synthetic evidence are reported separately. Complete policy-permitted inherited-red and mandatory-blocking-red cases are distinguishable.
- **SC-005**: First-product usefulness is established only by a wanted real migration through this controller to an independently accepted local tip, with routine preparation, dispatch, finding handoff, validation and checkpointing requiring no bespoke operator scripts or operator-authored fixes. A justified HOLD demonstrates safety but does not satisfy this successful-migration criterion. Record hands-on effort, model/validation consumption and any repairs; use later actual maintenance to assess recurring economics.

## Assumptions and scope

- First delivery: a new directed v0.2 entry path, one repository, one ordinary checkout, one selected interval, one final product commit, local advancement, correction and restart. A strong model may implement the entire coherent slice. Do not restore v0.1's legacy orchestration or migrate its database as a prerequisite. Existing legacy tests remain engineering references unless replaced with reviewed equivalent scenarios.
- The proposed technical direction is standard-library Python, actual existing Git primitives/canonical lock, compact per-repository SQLite state separate from v0.1 records, retained refs and immutable receipt files, and a small adaptation to the current native OpenCode interface. Exact interfaces belong in the technical plan.
- OpenCode is the first maintained project, not the definition of a universal project layout. Its baseline is not fully qualified; its latest TLS badge fix was transferred to a working tree with targeted evidence, not a promotion. Qualify the actual pair and relevant reference/validation conditions before accepting a real migration. F04 remains a separate open packaged-release gate. Development and synthetic tests do not depend on making unrelated upstream tests green.
- Optional functional multi-commit packaging, automatic model/endpoint selection, autonomous multi-batch progression, dashboards, extra reviewers and new research/calibration programs are deferred beyond this first slice. Retain agreed Phase 2 fallback and packaging boundaries; do not implement speculative compatibility machinery.
