# Feature Specification: Directed Fork Maintenance

**Feature Branch**: `main`
**Feature Directory**: `specs/001-directed-maintenance`
**Created**: 2026-12-10
**Status**: Active directed feature; thin-controller correction specified, implementation and real-use evidence pending

**Input**: Deliver the smallest complete resumable ForkSync v0.2 path for one operator-selected endpoint, using the established two-operation native engineering loop. See [v0.2 design](../../docs/v0.2-design.md) and [thin-controller correction](../../docs/v0.2-experiment/coordination.md#thin-controller-correction-2026-12-11) and [standalone profile observation](../../docs/v0.2-experiment/coordination.md#standalone-profile-observation-and-delivery-correction-2026-12-11). The next wanted migration tests product usefulness; do not make further architecture work a prerequisite.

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
2. A complete nonzero native run retains its actual exit. It may be accepted only when frozen policy permits inherited failures and the exact independent final ACCEPT explains all observed failures against applicable candidate/reference evidence and establishes required behavior. Missing mandatory execution or a violated mandatory requirement is not waivable.
3. Lost exit, incomplete required execution, uncertain cleanup, a missing mandatory check, unresolved material coverage or failure blocks advancement. ACCEPT establishes the equivalence of changed assertions. The controller does not require or fabricate a machine-enumerated test inventory or per-test disposition registry.

### Edge Cases

- Dirty starting checkout; unsupported Git configuration/path type; wrong repo, branch or ancestry; second controller; protected input, recipe or runtime drift.
- Clean merges with indirect semantic effects; changes outside initial conflict paths; renamed/deleted assertions; no source change after a completed turn.
- Native session success with no valid operation result; earlier assistant turn mistaken for current; model/effort mismatch; ambiguous dispatch, interrupt or validation process state.
- Infrastructure interruption during draft creation, staging, checkpoint, shaping, full validation or destination CAS; later operator work must not be erased.
- Same test name with changed fixture/dependencies/environment; different failed tests in a historically red lane; complete red versus incomplete execution; changed skips/exclusions; native logs that omit passing identities. Preserve actual evidence and its limitations; no automatic waiver or invented test identity.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Support one operator-selected repository and ordinary maintenance checkout, accepted upstream/fork pair, distinct authorized local destination branch, strict descendant endpoint E and optional pinned descendant target T. Validate the identities and ancestry before mutating work. No automatic endpoint selection or remote publication.
- **FR-002**: Keep one canonical repository lock and one pending controller external effect per repository. Preserve exact effect intent, expected prior state and observations before execution; reconcile the actual outcome before dependent execution. All mutating paths must enforce authority and recovery gates.
- **FR-003**: Freeze exact project Contract, Keepers, Seams, validation authority, recipe bytes/invocation, applicable reference receipts required for the selected admission policy, runtime executable and selected native profile path identity, selected prompt versions, role/model and operator policy. Resolve project-configured paths deterministically; missing/ambiguous explicit configuration is HOLD. Protect the controller's originals, verify copies and metadata, and prevent operational inputs from entering the product tree.
- **FR-004**: Prepare the explicit-base mechanical net delta from U0/F0 to E, retain result tree, conflict stages, needed source objects and evidence, and keep the destination at its expected accepted tip during engineering. Supply read-only access to relevant U0/F0/E/T source and assertions, including renames and deletions.
- **FR-005**: Dispatch the selected fixed IMPLEMENT v3 and Alternative ACCEPT instructions with current factual state and relevant history. No mandatory planner, generated assignment, path allocation, coordinator, challenger, or summarization turn. IMPLEMENT chooses the engineering approach and may edit attributable unprotected product paths beyond textual conflicts. ACCEPT is independent and read-only with respect to product source/tests, Git and protected authority; focused native validation is allowed. No live user services or unapproved external effects.
- **FR-006**: Use an independent verified OpenCode executable outside the maintained checkout, with an operator-selected existing native profile and a privately owned temporary server. Retain the profile and exact session identities across recovery. The operator reserves the selected profile for the controller while its runtime or unresolved effects may use it; no other OpenCode process, scheduled automation or unresolved background job may compete for its writers. Do not require a checkout-owned profile, managed service, credential provisioning, or a successful scratch probe. A probe is optional diagnostics only; unresolved probe writers still block unsafe work. OpenCode alone manages provider authentication through its native interface; the controller does not read, copy, parse or freeze provider credential storage. Attribute each turn and tools to the exact requested/current session and prompt, actual role/model/effort and terminal observation. Native success alone is insufficient. Preserve raw exports and semantic reports once. Retain the available exact prompts, inputs, native session context, outcomes, tool records and full runtime logs for successful, failed, interrupted and incomplete attempts, including runtime probes. Preserve private native state if export is unavailable. Expose a retained diagnostics location on failure; do not destroy evidence during teardown or require another model call to recover it. Credentials and private raw diagnostics stay out of ordinary reports and agent inputs. Prevent old-turn results, unauthorized model changes or implementation context from satisfying independent final review. No claim of OS sandboxing.
- **FR-007**: The operator provides exclusive checkout write access to the controller and its admitted writer for as long as an unresolved operation may write, including during HOLD. After every completed file-changing model prompt, establish writer quiescence, protect inputs/refs/index, observe the attributable delta and retain its exact checkpoint. Preserve valid partial work. Verify the exact staged paths, staged tree, commit parent and observed result. The ownership premise provides neither OS containment nor detection of indistinguishable unauthorized concurrent writes.
- **FR-008**: Persist sufficient compact state, immutable history, source refs and receipts to continue after session or controller loss. Expose an actionable run/resume/status path, including expected identities, current checkpoint, pending effect, blocker, next action and consumption. Do not require database inspection to recover routine failures.
- **FR-009**: On interruption, establish the actual effect outcome and writer quiescence before retry, rollback or another write. Reconcile lost prompt acknowledgement with exact current turn; never blindly redispatch. Restore only attributable work to a known pre-turn anchor when permitted; unknown writes/effects or contradictory observations give HOLD with evidence preserved.
- **FR-010**: Use the same approved project recipe for controller and agents. Independently invoke the complete applicable native profile on the exact shaped result with the approved environment and prerequisites. Retain actual invocation, source/runtime/recipe identity, true exit, raw native evidence and its limitations. Project paths and invocation are configurable; the project owns test execution. No AST/private-declaration inspection, framework report parser, required project-specific ForkSync protocol, exhaustive inventory or duplicate validation runner. Recipe/coverage changes that affect required behavior need applicable evidence and explicit authority for weakened obligations.
- **FR-011**: Freeze the approved scope and sufficient applicable F0 evidence before migration as required by the selected authority. A complete exact F0 receipt remains required. The operator may explicitly admit a measured F0 for a bounded repair-and-maintenance batch, with a named existing defect assigned as mandatory work before final ACCEPT; this is not a F0 PASS or permission to waive the defect. Obtain relevant E evidence when required by a material behavior or failure-attribution claim or the selected authority. The inherited-red permission flag alone does not require an E/T archive at init: applicable executed F0 evidence may suffice for unchanged inherited failures. Bind all evidence used for final assessment to that review; material evidence changes invalidate affected assessment. Use the existing frozen-reference mechanism; no late-reference amendment workflow until a demonstrated need. Missing necessary evidence blocks acceptance. Retain original identities and hashes; never relabel historical evidence to another source. T supplies future context, not unconditional current obligations. Use T evidence for E only when applicability is established. Reuse sufficient retained evidence; acquire only missing material prerequisites, not mandatory fresh full-profile reference runs. Permission for inherited red requires actual applicable executed reference evidence.
- **FR-012**: Distinguish complete nonzero execution from incomplete execution, lost exit and unknown writer state. Independent ACCEPT accounts for observed failures and material evidence/coverage gaps using native reports, explicitly explains permitted inherited failures against candidate and reference evidence, and establishes preservation of required behavior. A red lane, matching test name or excluded test alone is not reference proof. Python enforces observed exit, completion, exact evidence identity, policy and final review binding. Permission for inherited red defaults to false. No mechanical per-test accounting, coverage-difference registry or parsing of semantic claims is required. This deliberately gives up machine proof of exhaustive failure enumeration; omission or misjudgment by the reviewer remains a semantic risk.

  Require positive evidence that all admitted validation writers are reconciled before resolving the pending effect. A stopped incomplete run cannot promote; a missing record, outer-process exit or timeout alone does not establish cleanup. Missing mandatory execution or required behavior is never an inherited-failure waiver. The independent reviewer may establish equivalent coverage or justified retirement under frozen authority without a controller-generated inventory.
- **FR-013**: Shape one final product commit with E as parent before final acceptance in this first delivery slice. Preserve operational checkpoint history separately. Verify final product tree, commit, parent and required knowledge changes; no post-review product or documentation edit becomes accepted silently. Optional functional multi-commit packaging is not required for this first slice; do not preclude it by coupling acceptance to incidental history shape.
- **FR-014**: Require a fresh independent final ACCEPT for every batch, including mechanical-only work; a targeted final follow-up may retain independent review context after repair. Bind verdict and evidence assessment to the exact candidate, frozen authority, current turn, controller-dispatched purpose/scope, applicable receipts and outstanding findings. PASS requires all applicable mandatory obligations and an explicit supported red assessment when FR-012 permits a nonzero result. Intermediate PASS cannot promote; plan-only/no verdict is incomplete; FINDINGS routes directly to IMPLEMENT; unresolved HOLD remains explicit.

  Before any promotion intent, a correctable review-evidence or finding-closure omission preserves the rejected result and returns to independent ACCEPT with the exact blocker. Reuse the unchanged candidate and sufficient receipt; do not repeat an unchanged unsuccessful premise.
- **FR-015**: One protected local promotion operation checks exact final review identity/purpose, observed complete applicable validation and actual exit, frozen exception permission and bound independent assessment for a nonzero result, no outstanding blocking findings or missing mandatory evidence, positive writer reconciliation, protected authority and expected destination tip. Persist intent, CAS, observe actual ref and durably reconcile the accepted pair and verified knowledge. Normal execution and resume share the gate for any new ref mutation; reconcile an already-performed CAS only as that effect. No bypass via legacy commands or resume.
- **FR-016**: Retain cumulative model/validation consumption and operator interventions; obey explicit operator limits without resetting them on retries or fallback. Initially use the configured role models (same model permitted); support safe operator-authorized continuation/model replacement after reconciliation. Automatic routing, capability scoring and speculative retry policies are excluded.
- **FR-017**: Retain necessary behavioral guarantees of reused Git, lock, recipe and native/recovery mechanisms. Keep or port decisive public-path controls for stale identity, ambiguous dispatch, unknown writers, ref CAS, rollback and actual validation outcomes. Replace assertions of obsolete implementation details; do not preserve them by retaining rejected mechanisms. Run affected checks and one applicable final regression gate, preserving real exits, unrelated historical failures and skips without repairing legacy infrastructure solely for green aggregates.
- **FR-018**: Record actual limits, human interventions and consumption. Stop correction once the minimal directed path is operational, preserves the critical behavioral controls and can present existing native evidence to independent ACCEPT. Proceed to the next wanted real migration; extend the controller only for a demonstrated material need or necessary mechanical invariant. Synthetic success does not establish autonomous reliability, recurring economics, full OpenCode qualification or F04 release closure.

### Key Entities

- **Batch authority**: pinned repository, destination, U0/F0/E/T, exact frozen inputs, runtime, models and policy.
- **Current checkpoint and final candidate**: recoverable Git state versus exact endpoint-shaped result eligible for final assessment.
- **Execution/validation record**: attributable operation, actual execution and raw evidence references, immutable independent reports and any policy-permitted red assessment bound to the exact run.
- **Pending effect**: one unresolved controller operation with expected pre-state and identity of its intended effect.
- **Accepted pair**: the verified upstream endpoint and exact accepted fork tip, recoverably associated with final acceptance and knowledge.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The public directed entry points complete a synthetic end-to-end run with exact final validation, independent final verdict and protected local CAS; the next run can use the accepted pair. A mechanical-only candidate also passes through the final gate.
- **SC-002**: Through the same public path, FINDINGS returns unchanged for repair and the corrected exact candidate is revalidated/reviewed. Stale or intermediate PASS, forbidden red, absent red assessment, explicitly unresolved mandatory evidence/failure, incomplete execution, uncertain cleanup or protected-state mismatch advances zero accepted refs. No claim that Python detects a semantically false explanation.
- **SC-003**: Deterministic interruption tests prove no duplicate dispatch after lost acknowledgement, no destructive restore with an unaccounted writer/unknown work, and correct reconciliation of old/intended/third ref states. Retain decisive pre-existing assertions for every reused or replaced critical mechanism.
- **SC-004**: The real native interface and project recipe are exercised with exact model/turn/runtime/candidate attribution and unmasked exits. Native and synthetic evidence are reported separately. Complete policy-permitted inherited-red and mandatory-blocking-red cases are distinguishable.
- **SC-005**: First-product usefulness is established only by a wanted real migration through this controller to an independently accepted local tip, with routine preparation, dispatch, finding handoff, validation and checkpointing requiring no bespoke operator scripts or operator-authored fixes. A justified HOLD demonstrates safety but does not satisfy this successful-migration criterion. Record hands-on effort, model/validation consumption and any repairs; use later actual maintenance to assess recurring economics.

## Assumptions and scope

- First delivery: a new directed v0.2 entry path, one repository, one ordinary checkout, one selected interval, one final product commit, local advancement, correction and restart. A strong model may implement the entire coherent slice. Do not restore v0.1's legacy orchestration or migrate its database as a prerequisite. Existing legacy tests remain engineering references unless replaced with reviewed equivalent scenarios.
- The proposed technical direction is standard-library Python, actual existing Git primitives/canonical lock, compact per-repository SQLite state separate from v0.1 records, retained refs and immutable receipt files, and a small adaptation to the current native OpenCode interface. Exact interfaces belong in the technical plan.
- OpenCode is the first maintained project, not a universal project layout or validation protocol. Its project-owned recipe is the intended native entrypoint. Establish the complete exact F0 measurement and operator-approved admission disposition before migration; FR-011 permits a named mandatory repair in the first batch without weakening final acceptance. Obtain applicable endpoint evidence before claims that need it; historical comparison and targeted TLS evidence alone are not whole-baseline qualification. F04 remains a separate release gate. Unrelated upstream or legacy test cleanup is not a development prerequisite.
- Optional functional multi-commit packaging, automatic model/endpoint selection, autonomous multi-batch progression, dashboards, extra reviewers and new research/calibration programs are deferred beyond this first slice. Retain agreed Phase 2 fallback and packaging boundaries; do not implement speculative compatibility machinery.
