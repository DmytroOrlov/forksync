# Feature Specification: ForkSync Autonomous Fork Maintenance

**Feature Branch**: `Existing operator-authorized branch (unchanged; no branch created)`

**Created**: 2026-12-02

**Status**: Draft

**Governing Constitution**: `ForkSync Constitution v1.0.0`

**Input**: User description: "Design a reusable autonomous fork-maintenance tool that
preserves approved fork behavior while continuously integrating evolving upstream
repositories using coding models with limited engineering capabilities, initially
GPT-6.1 Terra Low, targeting OpenCode, Splash, and mlx-dspark without hardcoding their
architectures."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Autonomous Upstream Integration (Priority: P1)

An operator registers an existing accepted fork, its upstream base, and a target upstream
revision, then starts maintenance. ForkSync autonomously plans, collects evidence, integrates
coherent upstream intervals, validates behavior, obtains independent review, repairs
failures, and advances accepted checkpoints until the pinned target is reached or a bounded
stop is justified. The operator does not confirm routine planning, evidence, implementation,
review, repair, or checkpoint stages.

**Why this priority**: This is the product's primary value: replacing the human-operated
coordinator while preserving approved fork behavior.

**Independent Test**: Using a synthetic Git fixture with an accepted fork, an upstream
history containing one conflict-free interval and one conflicting interval, and a declared
product contract, run maintenance to a pinned target. Verify that accepted checkpoints
advance, all mandatory keepers pass, and every checkpoint has exact source and evidence
identity. Separately, the protected-runtime historical replay scenario exercises the accepted
starting state, the Plan-selected pinned interval, and independent acceptance of a nontrivial
architecture-affecting advance; the synthetic fixture does not substitute for that replay.

**Acceptance Scenarios**:

1. **Given** an accepted fork, upstream base, and pinned target, **When** maintenance runs,
   **Then** ForkSync integrates coherent upstream intervals and advances accepted checkpoints
   without routine human confirmation.
2. **Given** an upstream interval with textual conflicts, **When** integration encounters
   those conflicts, **Then** ForkSync produces an evidence-backed adaptation and accepts it
   only after semantic validation and independent review.
3. **Given** a mechanically clean rebase that introduces a semantic regression, **When**
   validation runs, **Then** ForkSync detects the regression, repairs it, and does not accept
   the candidate until the approved behavior is preserved.
4. **Given** an indivisible upstream transition that exceeds the current implementation
   capability, **When** ForkSync plans the work, **Then** it decomposes the adaptation into
   coherent internal slices without accepting intermediate states that violate the product
   contract.
5. **Given** an upstream target that moves after the run starts, **When** the run continues,
   **Then** ForkSync remains pinned to the revision resolved at run start.
6. **Given** the accepted historical OpenCode starting state and a pinned upstream interval
   selected during Plan, **When** the benchmark executes through the protected runtime with the
   configured Terra Low model, **Then** ForkSync demonstrates an independently accepted upstream
   advance across at least one nontrivial architecture-affecting interval that preserves the
   product contract and behavioral keepers, with measured human intervention; a
   documentation-only change, generated migration plan, successful agent invocation, unaccepted
   candidate, or unsuccessful attempt does not satisfy this scenario.

---

### User Story 2 - Evidence-Driven Implementation Preparation (Priority: P1)

For every implementation or corrective execution, ForkSync automatically prepares a
self-contained assignment containing verified evidence, exact edit locations, applicable
decisions, invariants, required fixtures, existing assertions, positive and negative tests,
validation commands, and acceptance criteria. A fresh implementation session begins with the
prepared substantive edit rather than renewed repository discovery.

**Why this priority**: Prepared evidence and implementation-ready assignments are the primary
mechanism that lets a limited-capability model perform reliable work without an external
coordinator.

**Independent Test**: Create a fixture where an upstream API change breaks a fork-owned
caller. Prepare an implementation assignment and execute it in a fresh session. Verify that
the assignment contains the relevant sources and edit map, the first substantive action is
the prepared edit, a concrete local compile failure is resolved without a new coordinator
session, and a material architectural invalidation returns the work to bounded planning.

**Acceptance Scenarios**:

1. **Given** material uncertainty about an upstream API change, **When** evidence is
   collected, **Then** ForkSync gathers the old upstream, accepted fork, new upstream,
   conflicts, changed APIs, affected callers, architectural owners, tests, mandatory
   assertions, and prior findings before preparing implementation.
2. **Given** a prepared assignment, **When** a fresh implementation session starts, **Then**
   the first substantive action is the prepared edit, not broad discovery or renewed
   architectural planning.
3. **Given** a concrete local blocker such as a failed edit or compilation error, **When**
   the implementation agent investigates, **Then** it may resolve the blocker within its
   authorized scope, record the new evidence, and continue without another coordinator
   session.
4. **Given** new evidence that invalidates an established architectural decision, changes
   scope, or threatens a product invariant, **When** the blocker is recognized, **Then**
   ForkSync returns to bounded technical planning and prepares an updated assignment.
5. **Given** a mechanical or documentation-only change, **When** the change is planned,
   **Then** ForkSync prefers a deterministic patch or script over unnecessary model
   execution.

---

### User Story 3 - Verified Trusted Execution (Priority: P1)

An operator supplies the approved separately installed OpenCode runtime. ForkSync starts a
private authenticated loopback service, verifies runtime identity, process ownership,
authenticated TLS attestation, and the authorized execution profile before dispatch, and routes
all remote inference through the approved runtime and bundled CA policy. Missing, invalid,
non-bundled, or unauthorized configuration fails closed.

**Why this priority**: Autonomous maintenance is unsafe if candidate-controlled inputs can
expand trust, replace the runtime, or silently redirect inference.

**Independent Test**: Exercise positive and negative runtime controls: valid approved
binary, missing attestation, invalid attestation, non-bundled attestation, runtime identity
mismatch, candidate configuration or command-template override, unauthorized agent, model, or
reasoning variant, a runtime that cannot establish an essential pre-dispatch authorization
guarantee, and a post-execution identity mismatch. Verify that only the authorized combination
is dispatched, every deviation fails closed or is recorded as a security failure, and
process-local attestation is not treated as proof of actual inference-route behavior.

**Acceptance Scenarios**:

1. **Given** an approved runtime binary, **When** protected work begins, **Then** ForkSync
   verifies the process identity, ownership, version, and authenticated TLS attestation, and
   confirms before dispatch that the trusted configuration, registered command, applicable
   template, agent, model, and reasoning variant are authorized for the requested role.
2. **Given** missing, unsupported, invalid, or non-bundled attestation, or a runtime that
   cannot establish an essential pre-dispatch authorization guarantee, **When** ForkSync
   checks readiness, **Then** it fails closed for the affected mode, reports the concrete
   incompatibility, and does not perform protected work.
3. **Given** a migrating candidate that attempts to replace the runtime or override trusted
   provider, command, template, agent, model, reasoning variant, permission, or acceptance
   configuration, **When** the override is evaluated, **Then** ForkSync rejects it before
   inference is dispatched and does not expand the approved execution authority.
4. **Given** a supported inference path, **When** positive and negative route controls run,
   **Then** ForkSync demonstrates the supported trust boundary without claiming protection
   beyond that boundary and without representing process-local bundled CA attestation as proof
   of actual inference-route behavior.
5. **Given** a runtime that cannot safely distinguish enabled and disabled implementation
   profiles, **When** profile selection is requested, **Then** ForkSync uses an explicitly
   isolated trusted configuration or reports the concrete incompatibility rather than
   silently ignoring the selection.

---

### User Story 4 - Transactional Git Integration and Recovery (Priority: P1)

The deterministic controller owns authorized Git mutations. It performs genuine rebase-based
integration, records intent before external operations, creates recoverable checkpoints, and
reconciles ambiguous outcomes after interruption or restart. Coding agents and independent
reviewers never perform Git mutations.

**Why this priority**: Fork maintenance spans long-running external operations. Lost or
replayed Git operations can corrupt accepted state or publish unaccepted work.

**Independent Test**: Inject failures before, during, and after a rebase, then restart the
controller. Verify that every operation is classified as intended, started, accepted,
completed, failed, or ambiguous; no uncertain operation is blindly replayed; accepted
checkpoints remain recoverable; and unrelated branches remain untouched.

**Acceptance Scenarios**:

1. **Given** a clean starting state, **When** the controller begins a rebase, **Then** it
   verifies repository identity, acquires an exclusive lock, records intent, and creates
   recoverable checkpoint references before mutation.
2. **Given** an interruption during a Git operation, **When** the run resumes, **Then** the
   controller reconciles recorded intent with actual repository state before deciding whether
   to continue, retry, or roll back.
3. **Given** a completed assistant turn that did not complete the authorized slice, **When**
   acceptance is evaluated, **Then** the checkpoint does not advance.
4. **Given** an accepted checkpoint, **When** its record is inspected, **Then** it identifies
   the exact upstream base, fork source state, applicable product contract, runtime identity,
   validation evidence, and independent review evidence.
5. **Given** an unrelated branch or an unpublished candidate, **When** integration runs,
   **Then** the branch is not mutated and the candidate is not published.

---

### User Story 5 - Adaptive Capability Calibration (Priority: P2)

ForkSync automatically discovers and continuously calibrates the configured model's effective
engineering capability. It maintains separate adaptive budgets for upstream integration
batches and individual implementation slices, learns from accepted outcomes, and adjusts
batching, decomposition, repair, rollback, and retry behavior within bounded safety limits.

**Why this priority**: The initial model has limited engineering capability. Fixed workload
assumptions either overwhelm it or fragment work unnecessarily.

**Independent Test**: Run synthetic upstream histories with varying architectural coupling
and fault injection, plus controlled replay against an explicitly defined baseline. Verify that
batch and slice budgets adapt separately, an accepted manageable assignment can justify a
larger subsequent workload, established overload triggers decomposition or budget reduction, a
large batch is not reduced merely because one slice fails, infrastructure failures and slow
initial implementation alone do not shrink engineering estimates, transferred project
estimates are labeled, calibration persists with provider, model, reasoning, runtime, workflow,
profile, and project identity, and non-improving adaptation outcomes are reported.

**Acceptance Scenarios**:

1. **Given** accepted engineering outcomes and measured costs, **When** calibration updates,
   **Then** upstream batch and implementation slice budgets are adjusted separately.
2. **Given** a large upstream batch containing one oversized implementation slice, **When**
   the slice exceeds capability, **Then** ForkSync decomposes the slice without unnecessarily
   reducing the upstream batch.
3. **Given** slow implementation that nevertheless produces accepted progress, or an
   infrastructure failure, **When** diagnostics are evaluated, **Then** execution inefficiency
   or infrastructure failure is distinguished from insufficient engineering capability and
   engineering budgets are not automatically shrunk.
4. **Given** a transient broken upstream revision, **When** integration fails, **Then**
   ForkSync may select a later coherent revision rather than assuming difficulty is monotonic
   or forcing integration at every intermediate revision.
5. **Given** prior measurements from another project, **When** initial calibration is
   selected, **Then** transferred estimates are distinguished from directly measured
   capability.
6. **Given** a previously accepted manageable assignment, **When** the next batch and slice
   are planned, **Then** the measured outcome may justify a larger subsequent workload without
   requiring performance to improve monotonically across unrelated runs.
7. **Given** persisted calibration and a controlled replay against an explicitly defined
   baseline, **When** the adaptive strategy is evaluated, **Then** measurements remain
   associated with the actual execution profile and actual accepted progress and resource costs
   are reported, including cases where adaptation does not improve results.

---

### User Story 6 - Multi-Project Durable Operation (Priority: P2)

An operator manages multiple independent projects with stable identities, separate durable
state, reusable execution profiles, and project-specific contracts, test commands, workflow
profiles, runtime selection, and role-specific model or agent settings. Projects can be moved
on disk without losing history, subject to repository identity verification.

**Why this priority**: The tool must support OpenCode, Splash, mlx-dspark, and future projects
without hardcoding any project's architecture.

**Independent Test**: Register two projects, run maintenance on both, move one repository to a
new path, attempt concurrent mutation through a path alias, restart the process, and verify
state isolation, authorized estimate-only calibration transfer with provenance, identity
continuity, and actionable status reporting.

**Acceptance Scenarios**:

1. **Given** multiple registered projects, **When** maintenance runs, **Then** each project
   has separate durable state, findings, evidence, prompts, checkpoints, and project-scoped
   capability profiles; any transferred calibration is labeled as an estimate rather than a
   direct measurement.
2. **Given** a project moved to another filesystem location, **When** it is re-opened,
   **Then** its history is preserved after repository identity verification.
3. **Given** two paths that resolve to the same repository, **When** concurrent mutating
   operations are attempted, **Then** ForkSync prevents the second operation.
4. **Given** a status request, **When** a run is blocked, **Then** the report identifies the
   exact blocking stage, unresolved obligation, and next permitted recovery action.
5. **Given** a process or machine restart, **When** the operator resumes, **Then** durable
   state and accepted checkpoints are recoverable without direct database inspection.

---

### User Story 7 - OpenCode Commands and Spec Kit Governance (Priority: P2)

ForkSync executes actual registered OpenCode commands, supports plain prompts for projects
without Spec Kit, discovers commands, agents, and model capabilities dynamically, and
preserves applicable Spec Kit governance gates. It authorizes the trusted configuration,
command, template, agent, model, and reasoning variant before dispatch, verifies actual
execution identity afterward, and never silently substitutes another profile.

**Why this priority**: Registered command expansion and governance gates are required for
correct Spec Kit behavior; slash-prefixed plain prompts are not equivalent.

**Independent Test**: In a project with registered commands, invoke a registered command and
compare it with a slash-prefixed plain prompt. Exercise missing commands, plugin readiness,
command-specific agent overrides, fresh review sessions, and the Constitution's gate order.
Verify actual command expansion, readiness distinctions, gate evaluation, pre-dispatch
authorization, and post-execution model, reasoning, and agent identity.

**Acceptance Scenarios**:

1. **Given** a registered OpenCode command, **When** ForkSync invokes it, **Then** the command
   endpoint's registered-template mechanism performs argument expansion and applicable
   agent/model selection.
2. **Given** a slash-prefixed string sent as an ordinary prompt, **When** it is compared with
   the registered command, **Then** ForkSync does not treat the two as equivalent.
3. **Given** a project without Spec Kit, **When** maintenance runs, **Then** plain prompts are
   supported without requiring a Spec Kit command inventory.
4. **Given** process readiness, plugin readiness, and command registration readiness, **When**
   ForkSync checks the runtime, **Then** it distinguishes these states and does not assume a
   command is available before registration completes.
5. **Given** a completed assistant message, **When** acceptance inspects it, **Then** ForkSync
   verifies the actual model, reasoning variant, and agent, including command-specific
   overrides, as an additional control; any mismatch is recorded as a security failure and does
   not prove that the pre-dispatch authorization gate succeeded.

---

### User Story 8 - Implementation-Focus Profiles and Diagnostics (Priority: P3)

An operator can select an implementation agent and enable or disable implementation-focus
behavior independently for each model or execution profile. Focused profiles receive
implementation-first instructions only for the selected implementation role. Planning,
evidence interpretation, and independent review roles never receive those restrictions.

**Why this priority**: Some models exhibit excessive planning or exploration. Execution
behavior must be controlled without confusing it with engineering capability or leaking
instructions into review roles.

**Independent Test**: Exercise enabled and disabled profiles, command-template agent
overrides, planning/review roles, and a runtime that cannot distinguish profiles. Verify
instruction isolation, actual agent selection, diagnostic measurement, and concrete
incompatibility reporting.

**Acceptance Scenarios**:

1. **Given** an enabled implementation-focus profile, **When** the selected implementation
   agent runs, **Then** it receives the implementation-first instructions.
2. **Given** a disabled implementation-focus profile, **When** the implementation agent runs,
   **Then** it does not receive unintended implementation-first instructions.
3. **Given** planning, evidence interpretation, or independent review, **When** those roles
   run, **Then** implementation-first restrictions are not applied.
4. **Given** a command template that overrides the selected agent, **When** ForkSync validates
   the profile, **Then** it detects whether the requested focus behavior was actually applied.
5. **Given** slow implementation, **When** diagnostics are collected, **Then** they are treated
   as signals rather than automatic proof of procrastination, and engineering budgets are not
   shrunk solely because implementation began slowly.

---

### Edge Cases

- What happens when the approved runtime is missing, is replaced by a candidate build, or
  reports an unexpected version, ownership, or process identity?
- What happens when TLS attestation is missing, invalid, non-bundled, or only proves a
  process-local property rather than actual inference-route behavior?
- What happens when a registered command is requested before plugin readiness or before the
  command registry is populated?
- What happens when a project does not provide `speckit.implement` or an identical command
  inventory?
- What happens when command admission succeeds but completion is ambiguous after a connection
  interruption or controller restart?
- What happens when an upstream target branch moves after the run starts?
- What happens when an upstream revision is transiently broken but a later coherent revision
  resolves the incompatibility?
- What happens when a rebase is mechanically clean but semantic regressions occur without
  textual conflicts?
- What happens when a conflicting rebase is resolved mechanically but no semantic acceptance
  evidence exists?
- What happens when an indivisible upstream transition exceeds the current model's capability?
- What happens when a model completes its assistant turn but leaves the authorized slice
  incomplete?
- What happens when tests are relocated or adapted to new upstream APIs and their semantic
  assertions or negative controls are at risk?
- What happens when evidence is reused across candidates whose global SHA changed but whose
  relevant premises remain unchanged?
- What happens when evidence premises change but only part of the validation surface is
  affected?
- What happens when a candidate attempts to override trusted runtime, provider, command,
  agent, permission, or acceptance configuration?
- What happens when an implementation-focus profile is requested but the runtime cannot safely
  distinguish enabled and disabled profiles?
- What happens when the configured model, reasoning variant, or agent is silently substituted
  by a command override?
- What happens when two project paths alias the same repository, or a project is moved on
  disk?
- What happens when cost, token, time, retry, or resource safety limits are exhausted?
- What happens when a repair loop repeats the same finding, candidate state, or lack of
  progress?
- What happens when the product contract is absent or unapproved?
- What happens when an upstream defect pre-exists or a validation environment is unavailable?
- What happens when the available runtime cannot establish an essential pre-dispatch
  authorization guarantee for the requested role?
- What happens when mandatory historical fixtures or protected-runtime infrastructure for the
  representative OpenCode benchmark are unavailable?

## Clarifications

### Session 2026-12-02

- Q: How should strict cross-project isolation be reconciled with permitted reuse of relevant calibration measurements? → A: Isolate project-specific state, credentials, source evidence, prompts, findings, checkpoints, and directly measured capability records; permit deliberate reuse only of relevant capability observations through a compatible shared execution profile, recorded as provenance-labeled estimates rather than directly measured capability or project content, with positive and negative controls for both isolation and authorized transfer. (CL01; FR-210, SC-009; preserves FR-033, FR-211)
- Q: What reproducible adaptive behavior should replace the requirement that calibration maintain or improve accepted progress across runs? → A: Demonstrate independent batch and slice budget adjustment, a larger subsequent workload after an accepted manageable assignment, decomposition or budget reduction after established overload, no incorrect capability reduction from infrastructure failure or slow initial implementation alone, persistent profile-associated measurements, and controlled replay against an explicitly defined baseline reporting actual progress and costs, including non-improving cases; no algorithm, coefficients, or monotonic cross-run improvement is prescribed. (CL02; SC-008)
- Q: How should synthetic acceptance, protected-runtime execution, and historical OpenCode replay be distinguished for acceptance? → A: Synthetic integration and fault injection satisfy only synthetic criteria; actual inference through the protected runtime with the configured Terra Low model satisfies the protected-runtime criterion; historical replay must additionally demonstrate at least one independently accepted, nontrivial architecture-affecting upstream interval that preserves the product contract and keepers, with measured human intervention, from an accepted starting state and pinned history selected during Plan. An unsuccessful attempt or synthetic PASS cannot satisfy historical replay; unavailable mandatory fixtures leave it in HOLD. (CL03; SC-001, SC-017, SC-019, SC-010)
- Q: How must unauthorized runtime overrides be prevented rather than merely detected after execution? → A: Authorize the trusted configuration, registered command, applicable template, agent, model, and reasoning variant before dispatch; reject candidate-controlled overrides that would redirect inference or expand authority; fail closed when an essential pre-dispatch guarantee cannot be established; and use post-execution identity verification only as an additional control, with any unauthorized inference treated as a security failure. Process-local bundled CA attestation remains distinct from proof of actual inference-route behavior. (CL04; FR-112, FR-125, FR-136, FR-145, SC-007)
- Q: What do completed Specify and Clarify checklist items establish? → A: Specification quality and coverage of acceptance obligations only; they do not establish that runtime probes, autonomous historical replay, recovery, security controls, or product behavior have been executed, accepted, implemented, or converged. (CL05; checklist semantics)

- Q: Must a limited-capability coordinator reproduce the full implementation-ready code and reasoning quality of a stronger coordinator? → A: No. Preserve verified evidence, exact paths, architectural decisions, the complete edit map, assertions, and validation criteria. Prepare the first substantive executable edit with ready-to-apply code where technically justified; do not require advance implementation of every subsequent edit. Use deterministic source extraction and applicability checks where practical. Distinguish evidence or prompt-preparation failures from implementation overload. Preserve these requirements independently of the selected implementation-focus setting. (CL06; FR-066; clarifies FR-053, FR-058–078, FR-080, FR-093, and SC-011)

## Requirements *(mandatory)*

### Functional Requirements

#### Autonomous Maintenance and Product Preservation

- **FR-001**: ForkSync MUST accept an existing accepted fork, its upstream base, and a target
  upstream revision, and autonomously integrate changes until the pinned target is reached or
  a bounded termination condition is justified.
- **FR-002**: ForkSync MUST resolve a target specified as a commit SHA, tag, or branch to an
  immutable revision at run start and MUST NOT silently follow a moving upstream target.
- **FR-003**: ForkSync MUST prefer genuine Git rebase, preservation of existing
  implementations, and minimal semantic adaptation over reimplementing fork features from
  specifications.
- **FR-004**: ForkSync MUST reuse an upstream implementation when it demonstrably satisfies
  the approved product contract, and MUST retire a redundant fork implementation only after
  equivalent upstream behavior is established.
- **FR-005**: ForkSync MUST preserve legitimate upstream behavior unless a human-approved
  product contract explicitly requires otherwise.
- **FR-006**: ForkSync MUST detect and handle textual conflicts and semantic regressions that
  occur without textual conflicts.
- **FR-007**: ForkSync MUST NOT conflate a mechanically clean or resolved rebase with semantic
  acceptance.
- **FR-008**: ForkSync MUST require a clean starting state, repository identity verification,
  exclusive locking, and recoverable checkpoint references before mutating integration state.
- **FR-009**: ForkSync MUST preserve original fork provenance and recoverable accepted
  checkpoints throughout integration, rollback, and resume.
- **FR-010**: ForkSync MUST NOT mutate unrelated branches or publish unaccepted candidates.
- **FR-011**: Ordinary maintenance MUST NOT require human confirmation at individual
  planning, evidence collection, implementation, review, repair, or checkpoint stages.
- **FR-012**: Human intervention MUST be reserved for genuine product decisions, material
  contradictions that survive bounded investigation, missing mandatory infrastructure, or
  exhausted bounded recovery strategies.
- **FR-013**: Before escalating an uncertainty, ForkSync MUST automatically collect sufficient
  evidence and attempt to resolve it as an engineering decision within the approved product
  contract.
- **FR-014**: ForkSync MUST NOT silently weaken requirements to achieve completion.
- **FR-015**: ForkSync MUST account for non-monotonic integration difficulty and coherent
  multi-commit architectural transitions rather than forcing integration at every intermediate
  revision.
- **FR-016**: If an indivisible upstream transition exceeds current implementation capability,
  ForkSync MUST attempt to decompose its adaptation into coherent internal slices without
  accepting intermediate states that violate the product contract.
- **FR-017**: ForkSync MUST distinguish a completed assistant turn from a fully completed
  implementation slice.
- **FR-018**: ForkSync MUST NOT claim that a full historical range can be completed
  autonomously until actual acceptance evidence establishes it.

#### Capability Calibration and Adaptive Batching

- **FR-019**: ForkSync MUST automatically discover and continuously calibrate the configured
  coding model's effective engineering capability.
- **FR-020**: ForkSync MUST NOT infer manageable workload from model names, public
  intelligence benchmarks, or fixed commit, file, line, or token counts.
- **FR-021**: ForkSync MUST maintain separate adaptive budgets for upstream integration
  batches and individual implementation slices.
- **FR-022**: ForkSync MUST allow a large upstream batch to contain several independently
  manageable implementation slices and MUST NOT unnecessarily reduce the upstream batch when
  only an individual implementation assignment exceeds capability.
- **FR-023**: Capability planning MUST consider architectural impact, affected fork seams,
  dependencies, API changes, affected product contracts, conflict complexity, concurrency,
  security boundaries, coupled architectural owners, and required context.
- **FR-024**: ForkSync MUST select coherent consecutive upstream intervals rather than
  fixed-size commit groups or arbitrary cherry-picks.
- **FR-025**: ForkSync MUST prefer the largest coherent manageable batch and implementation
  slice while avoiding both excessive fragmentation and overwhelming the model.
- **FR-026**: ForkSync MUST learn from accepted changes, token consumption, execution
  duration, repair rounds, failed assertions, regressions, repeated findings, and observed
  lack of progress.
- **FR-027**: ForkSync MUST distinguish insufficient engineering capability from execution
  inefficiency, network failures, missing evidence, invalid architectural hypotheses, broken
  upstream states, infrastructure failures, and product contradictions.
- **FR-028**: ForkSync MUST automatically adjust batch boundaries, decompose implementation
  work, repair failures, roll back unsuccessful candidates, and retry within bounded budgets.
- **FR-029**: ForkSync MUST NOT assume that integration difficulty is monotonic across
  upstream history.
- **FR-030**: ForkSync MUST NOT require any specific adaptation algorithm, including
  AIMD-style adaptation; an equivalent adaptive mechanism MAY replace it if it preserves the
  required calibration behavior.
- **FR-031**: ForkSync MUST persist capability calibration across runs.
- **FR-032**: ForkSync MUST associate calibration measurements with the actual provider,
  model, reasoning variant, runtime identity, workflow identity, execution profile, and
  project characteristics.
- **FR-033**: ForkSync MUST be able to use relevant prior measurements to inform initial
  calibration for another project while distinguishing transferred estimates from directly
  measured capability.
- **FR-034**: ForkSync MUST NOT use model self-assessment as capability evidence.
- **FR-035**: Hard limits on cost, tokens, time, retries, and total resource consumption MUST
  remain legitimate safety and termination controls and MUST NOT be misrepresented as measured
  engineering capability.
- **FR-036**: The complete workflow MUST support using the same configured model for all
  model-based roles, including planning, evidence interpretation, prompt preparation,
  implementation, and independent review.
- **FR-037**: A more capable coordinator model MUST NOT be a prerequisite for the complete
  workflow.
- **FR-038**: Optional role-specific model assignments MAY be configured explicitly by the
  user, but ForkSync MUST NOT silently escalate to another model or reasoning variant.

#### Engineering Coordination and Evidence Acquisition

- **FR-039**: ForkSync MUST replace routine manual coordinator activities with automated
  mechanisms that organize evidence acquisition, technical planning, prompt preparation,
  implementation, validation, independent review, and targeted repair.
- **FR-040**: ForkSync MUST use deterministic scripts for evidence collection and mechanical
  operations whenever practical.
- **FR-041**: ForkSync MUST use separate bounded planning and evidence-interpretation sessions
  where semantic reasoning is necessary.
- **FR-042**: Before implementation, ForkSync MUST automatically collect the relevant old
  upstream, accepted fork, and new upstream sources; actual conflicts; changed APIs; affected
  callers; architectural ownership; existing tests; mandatory assertions; and previous
  findings.
- **FR-043**: When material uncertainty remains, ForkSync MUST collect additional targeted
  evidence until a technically justified edit map exists and only concrete unresolved
  questions remain.
- **FR-044**: ForkSync MUST NOT delegate initial repository discovery or architectural
  solution selection to the implementation session.
- **FR-045**: ForkSync MUST anticipate evidence requirements at least one stage ahead and,
  where practical, combine evidence needed to validate the current stage with missing inputs
  for the next stage in one acquisition operation.
- **FR-046**: ForkSync MUST optimize model context consumption rather than minimizing the
  number of evidence acquisition operations.
- **FR-047**: ForkSync MUST process evidence economically without omitting material details
  and MUST NOT feed entire repositories, historical specifications, or oversized
  undifferentiated evidence bundles into every session.
- **FR-048**: ForkSync MUST automatically preserve source identities, file paths, relevant
  symbols, exact excerpts, and applicability information.
- **FR-049**: ForkSync MUST reuse sufficient evidence across stages, corrective iterations,
  and different candidates when the relevant source closure, dependencies, product contracts,
  assertions, runtime assumptions, and validation environment remain applicable.
- **FR-050**: ForkSync MUST record explicit evidence applicability, invalidate affected
  evidence when its premises change, and MUST NOT invalidate unrelated evidence merely because
  the global candidate SHA changed.
- **FR-051**: The evidence collector and controller MUST NOT misrepresent a model hypothesis
  as independently verified evidence.
- **FR-052**: Where a technical choice cannot be established deterministically, ForkSync MUST
  use bounded planning or independent checking before implementation.
- **FR-053**: ForkSync MUST independently verify material technical feasibility and
  consistency between proposed changes and actual source code before preparing an
  implementation assignment.
- **FR-054**: Independent acceptance review MUST supplement rather than replace preparation.
- **FR-055**: Ordinary maintenance MUST NOT require manual copy-paste bundles, manual prompt
  assembly, or an external ChatGPT coordinator.
- **FR-056**: ForkSync MUST record evidence provenance, applicability, limitations, and
  whether a claim is observed, estimated, or unexecuted.
- **FR-057**: ForkSync MUST NOT allow repeated architecture audits without new material
  evidence.

#### Evidence-Driven Implementation Prompt Preparation

- **FR-058**: ForkSync MUST automatically generate self-contained, implementation-ready
  prompts for every implementation and corrective execution, regardless of the configured
  model's strength or execution behavior.
- **FR-059**: Each implementation prompt MUST include the exact authorized scope and
  repository identity.
- **FR-060**: Each implementation prompt MUST include the current architecture, authoritative
  upstream owners, relevant APIs, signatures, and necessary source excerpts.
- **FR-061**: Each implementation prompt MUST include required observable behavior,
  invariants, known failure causes, and incompatible assumptions.
- **FR-062**: Each implementation prompt MUST include concrete edit locations and established
  implementation decisions.
- **FR-063**: Each implementation prompt MUST include required dependencies, fixtures,
  existing assertions to preserve, required positive and negative regression tests, exact
  applicable validation commands, and acceptance criteria.
- **FR-064**: Each implementation prompt MUST explicitly distinguish verified evidence,
  established implementation decisions, and remaining material uncertainty.
- **FR-065**: Necessary evidence MUST be inlined into the prompt so that a fresh session can
  execute without earlier conversations, manually attached evidence archives, or implicit
  historical knowledge.
- **FR-066**: ForkSync MUST prepare the first directly executable substantive edit,
  including the precise file, target region, dependencies, and ready-to-apply code or
  patch where technically justified. The edit MUST advance the actual authorized work,
  not merely satisfy an activity metric. Subsequent edits MUST have sufficient verified
  evidence, locations, decisions, invariants, and validation criteria, but MUST NOT
  require the coordinator to preimplement the entire slice. Full ready-to-apply patches
  remain appropriate for deterministic mechanical changes. The workflow MUST NOT assume
  that a limited-capability coordinator matches the reasoning or prompt quality of a
  stronger model. Preparation failures MUST be distinguished from implementation
  overload when diagnosing outcomes and adapting workloads.
- **FR-067**: For mechanical or documentation-only changes, ForkSync MUST prefer a
  deterministic patch or script over an unnecessary model execution.
- **FR-068**: After mandatory safety and prerequisite checks, the first substantive
  implementation action MUST be the prepared edit rather than renewed broad discovery,
  architectural planning, or re-verification of sufficient evidence.
- **FR-069**: After a successful edit, ForkSync MUST proceed to the targeted test or
  validation gate and the next planned implementation action.
- **FR-070**: ForkSync MUST allow targeted investigation when a concrete contradiction, failed
  edit, compilation error, failed test, missing API, or other genuine blocker appears.
- **FR-071**: The implementation agent MAY resolve a concrete local blocker within its
  authorized scope, record new evidence, and continue without another coordinator session or
  rewritten assignment.
- **FR-072**: If new evidence invalidates the established architectural decision, changes the
  authorized scope, or threatens a product invariant, ForkSync MUST return to bounded
  technical planning and prepare an updated assignment.
- **FR-073**: ForkSync MUST NOT prohibit necessary technical investigation or require applying
  a patch after its premises are proven false.
- **FR-074**: ForkSync MUST require completion of the entire authorized implementation slice
  rather than merely its first successful edit.
- **FR-075**: ForkSync MUST NOT mask real command exit codes through pipelines or wrapper
  scripts.
- **FR-076**: When migrating tests, ForkSync MUST require preservation of semantic assertions
  and negative controls, not merely successful test execution.
- **FR-077**: ForkSync MUST apply the same preparation discipline to initial implementation,
  regression repair, independent review findings, and HOLD closure.
- **FR-078**: The controller MUST automatically deliver prepared prompts through the
  configured execution adapter.

#### Configurable Implementation-First Execution

- **FR-079**: ForkSync MUST support configurable agent execution profiles for models that
  exhibit excessive planning, repetitive exploration, procrastination, or reluctance to perform
  prepared implementation work.
- **FR-080**: ForkSync MUST separate engineering capability calibration from
  execution-behavior controls.
- **FR-081**: ForkSync MUST always use evidence-driven implementation prompt preparation,
  whether implementation-focus mode is enabled or disabled.
- **FR-082**: The user MUST be able to select the implementation agent and enable or disable
  implementation-focus behavior independently for each model or execution profile.
- **FR-083**: ForkSync MUST reuse the existing OpenCode extension mechanism and behavior where
  compatible and MUST NOT introduce an unrelated agent framework.
- **FR-084**: The exact installation, isolation, and selection mechanism MUST be an
  architectural planning decision.
- **FR-085**: ForkSync MUST NOT silently modify the user's global OpenCode configuration.
- **FR-086**: ForkSync MUST NOT apply implementation-first restrictions to planning, evidence
  interpretation, or independent review roles.
- **FR-087**: ForkSync MUST validate the actual selected implementation agent and applicable
  hook behavior, including agent overrides introduced by registered command templates.
- **FR-088**: A requested implementation-focus mode MUST NOT silently become ineffective
  because the selected command uses another agent.
- **FR-089**: A disabled implementation-focus mode MUST NOT receive unintended
  implementation-first hook instructions.
- **FR-090**: If runtime capabilities cannot safely distinguish enabled and disabled
  profiles, ForkSync MUST use an explicitly isolated trusted configuration or report the
  concrete incompatibility.
- **FR-091**: ForkSync MUST collect execution-behavior measurements where supported by the
  actual runtime, including time and tokens before the first substantive edit, repeated reads,
  repeated planning without new evidence, planned-action completion, unresolved mandatory work
  at terminal completion, corrective iterations, and cost per accepted slice.
- **FR-092**: ForkSync MUST treat those measurements as diagnostic signals, not automatic
  proof of procrastination, and MUST distinguish justified investigation after a concrete
  blocker from unproductive exploration.
- **FR-093**: ForkSync MUST improve prompt preparation and execution strategy when inefficient
  behavior is established, and MUST NOT automatically shrink engineering budgets solely
  because implementation began slowly.
- **FR-094**: ForkSync MUST NOT silently enable or disable the user's selected
  implementation-focus mode.
- **FR-095**: ForkSync MUST measure implementation-focus profiles separately when comparing
  outcomes.

#### Product and Architecture Separation

- **FR-096**: ForkSync MUST maintain distinct authorities for human-approved product
  requirements and explicit exceptions; behavioral keepers, mandatory assertions, and
  validation obligations; mutable architectural mappings; and controller-owned acceptance
  evidence and transaction state.
- **FR-097**: Agents MAY adapt architecture mappings and test implementations but MUST NOT
  weaken approved observable behavior or mandatory assertions.
- **FR-098**: Product requirements MUST change only through explicit human authorization.
- **FR-099**: ForkSync MUST NOT repeat full historical specification audits for ordinary
  upstream updates.
- **FR-100**: ForkSync MUST minimize the number and volatility of modified upstream owners.
- **FR-101**: ForkSync MUST prefer existing upstream owners and proven integration mechanisms
  and MUST avoid speculative abstractions introduced merely to reduce line counts.
- **FR-102**: ForkSync MUST track the recurring fork integration surface and identify
  opportunities to retire redundant adaptations.
- **FR-103**: ForkSync MUST support importing existing accepted `fork-contract.md`,
  `fork-keepers.md`, and `fork-seams.md` artifacts when available.
- **FR-104**: ForkSync MUST NOT require every maintained project to use those exact filenames
  or document formats.
- **FR-105**: ForkSync MUST distinguish initial project onboarding and contract normalization
  from routine incremental maintenance.
- **FR-106**: The absence of an accepted product contract MUST NOT authorize autonomous
  invention of product requirements.
- **FR-107**: Changes to contracts, keepers, or seams that affect observable behavior MUST be
  traceable and human-approved where product requirements change.

#### Execution Runtime and Network Trust

- **FR-108**: ForkSync MUST use an existing separately installed, verified, patched OpenCode
  V2 runtime as the initial coding-agent execution backend.
- **FR-109**: ForkSync MUST NOT implement its own remote model transport or require its own
  provider credentials.
- **FR-110**: All remote inference, including coordination, prompt preparation, review, and
  implementation, MUST use the approved OpenCode runtime and its verified bundled CA policy.
- **FR-111**: ForkSync MUST start a private authenticated loopback server with a fresh random
  password.
- **FR-112**: Before protected work and before any inference is dispatched, ForkSync MUST
  verify runtime identity, process ownership, authenticated TLS attestation, and that the
  trusted configuration, registered command, applicable template, agent, model, and reasoning
  variant are authorized for the requested role. If the runtime cannot establish an essential
  pre-dispatch authorization guarantee, ForkSync MUST fail closed for the affected mode and
  report the concrete incompatibility.
- **FR-113**: Missing, unsupported, invalid, or non-bundled attestation MUST fail closed.
- **FR-114**: ForkSync MUST NOT disable TLS verification or silently switch to system trust
  or another inference backend.
- **FR-115**: ForkSync MUST prevent the migrating candidate from replacing the execution
  runtime or overriding trusted provider, command, template, agent, model, reasoning variant,
  permission, execution profile, or acceptance configuration.
- **FR-116**: ForkSync MUST keep the execution runtime independent of the repository being
  migrated, including when migrating OpenCode itself.
- **FR-117**: The user MAY supply a path to an existing approved binary; ForkSync MUST
  establish a stable executable identity that cannot be accidentally replaced by candidate
  builds during migration.
- **FR-118**: ForkSync MUST distinguish process-local TLS attestation from proof of actual
  inference-route behavior and MUST validate the supported network path with positive and
  negative controls.
- **FR-119**: The security objective MUST prevent unauthorized trust expansion, including
  interception using ambient system-added CA certificates; ForkSync MUST NOT claim that
  bundled CA guarantees confidentiality against the model provider, compromised local
  execution environments, or every possible network threat.
- **FR-120**: ForkSync MUST treat candidate source, upstream changes, repository-controlled
  configuration, plugins, scripts, templates, and model output as potentially untrusted input.
- **FR-121**: ForkSync MUST protect credentials, provider authentication data, session
  credentials, prompts, and evidence against unauthorized disclosure.
- **FR-122**: ForkSync MUST NOT represent OpenCode tool permissions as a complete
  operating-system security sandbox.
- **FR-123**: ForkSync MUST explicitly define and test the supported execution trust
  boundary, and MUST fail closed for an affected operating mode when a necessary isolation
  guarantee cannot be established.
- **FR-124**: ForkSync MUST report concrete security limitations and unsupported operating
  modes rather than claiming unsupported protection.
- **FR-125**: ForkSync MUST NOT silently fall back to or accept an unauthorized model,
  reasoning variant, inference backend, trust policy, execution profile, command, template,
  agent, or permission. Candidate-controlled configuration or command overrides MUST NOT
  silently redirect inference or expand the approved execution authority.
- **FR-126**: ForkSync MUST validate runtime identity and the supported network path with
  executable positive and negative controls before protected work is accepted.
- **FR-127**: ForkSync MUST keep trusted configuration and execution infrastructure logically
  separate from mutable migration candidates.

#### OpenCode Commands and Spec Kit Integration

- **FR-128**: ForkSync MUST support actual registered OpenCode command execution rather than
  sending slash-prefixed strings as ordinary prompts.
- **FR-129**: ForkSync MUST support plain prompts for projects without Spec Kit.
- **FR-130**: ForkSync MUST reuse existing Spec Kit procedures and project-specific command
  templates wherever applicable.
- **FR-131**: ForkSync MUST NOT make the external Spec Kit Workflow Engine a mandatory runtime
  dependency unless planning establishes a concrete advantage.
- **FR-132**: ForkSync MUST discover commands, agents, and model capabilities dynamically.
- **FR-133**: ForkSync MUST distinguish process readiness, plugin readiness, and command
  registration readiness.
- **FR-134**: ForkSync MUST NOT assume every project provides `speckit.implement` or an
  identical command inventory.
- **FR-135**: ForkSync MUST support fresh independent sessions for acceptance reviews.
- **FR-136**: After execution, ForkSync MUST verify the actual model, reasoning variant, and
  agent used by completed assistant messages, including command-specific overrides, as an
  additional control. Post-execution detection of unauthorized inference MUST be treated as a
  security failure and MUST NOT be accepted as evidence that the pre-dispatch authorization
  gate succeeded.
- **FR-137**: ForkSync MUST NOT silently substitute another model or execution profile.
- **FR-138**: Where Spec Kit is applicable, ForkSync MUST preserve all applicable governance
  gates, including Clarify, Analyze, independent slice review, targeted slice-close-hold, and
  final Convergence.
- **FR-139**: ForkSync MUST respect the accepted Constitution's artifact and gate order:
  Constitution, Specify, Clarify, Plan, Tasks, Analyze, Implement, Independent slice review,
  Targeted HOLD closure when required, and Final Convergence.
- **FR-140**: ForkSync MUST NOT mechanically repeat an entire feature-development workflow for
  every upstream batch.
- **FR-141**: ForkSync MUST use an established human-approved maintenance policy to determine
  applicable gates and evidence reuse.
- **FR-142**: ForkSync MUST evaluate optional gates rather than silently omitting them and
  MUST distinguish an objectively inapplicable gate from a waived applicable gate.
- **FR-143**: Explicit waivers and exceptions MUST require human authorization.
- **FR-144**: Routine successful gate progression MUST NOT require repeated human approval.
- **FR-145**: ForkSync MUST authorize command-specific agent, model, reasoning-variant,
  template, and profile overrides before dispatch, including their interaction with
  implementation-focus profiles, and MUST reject overrides that are not explicitly authorized
  for the requested role.

#### Reliable Asynchronous Execution

- **FR-146**: ForkSync MUST distinguish admission, running execution, successful terminal
  completion, failed completion, and unknown outcomes.
- **FR-147**: HTTP success alone MUST NOT establish successful agent execution.
- **FR-148**: ForkSync MUST recover observations after connection interruptions or controller
  restarts.
- **FR-149**: ForkSync MUST never blindly redispatch a command whose admission or completion is
  uncertain.
- **FR-150**: ForkSync MUST persist sufficient state to reconcile ambiguous execution and Git
  transaction outcomes.
- **FR-151**: ForkSync MUST NOT assume that a new server process or session proves previous
  work did not execute.
- **FR-152**: ForkSync MUST detect incomplete work, missing required artifacts, failed
  validation, and unresolved mandatory requirements independently of the assistant's terminal
  outcome.
- **FR-153**: The controller MUST own recovery decisions and ensure that uncertain execution
  cannot advance an accepted checkpoint.
- **FR-154**: ForkSync MUST record admission identity or idempotency information where the
  runtime supports it and MUST report the concrete limitation where it does not.
- **FR-155**: ForkSync MUST require terminal execution evidence, not transport status, before
  considering an execution complete.

#### Git Ownership and Transactional Checkpoints

- **FR-156**: The deterministic controller MUST own authorized operational Git mutations.
- **FR-157**: Coding agents MUST NOT perform Git staging, commits, rebases, resets, checkout,
  branch changes, worktree creation, or reference mutations.
- **FR-158**: Independent reviewers MUST NOT perform Git operations or invoke scripts that
  perform them.
- **FR-159**: ForkSync MUST NOT require Git worktrees and MUST support an explicitly
  authorized dedicated checkout and integration branch.
- **FR-160**: ForkSync MUST require a clean starting state, repository identity verification,
  exclusive locking, and recoverable checkpoint references.
- **FR-161**: ForkSync MUST use genuine Git rebase as the ordinary integration mechanism.
- **FR-162**: ForkSync MAY evaluate rerere as a reusable conflict-resolution aid, but rerere
  MUST NOT be acceptance evidence.
- **FR-163**: ForkSync MUST handle mechanically clean and conflicting rebases without
  conflating conflict resolution with semantic acceptance.
- **FR-164**: ForkSync MUST preserve recoverable accepted checkpoints and original fork
  provenance.
- **FR-165**: ForkSync MUST bind every accepted checkpoint to its exact upstream base, fork
  source state, applicable product contract, runtime identity, and acceptance evidence.
- **FR-166**: ForkSync MUST NOT mutate unrelated branches or publish unaccepted candidates.
- **FR-167**: Push and force-push MUST be disabled by default.
- **FR-168**: ForkSync MUST pin the target upstream revision at run start and MUST NOT silently
  follow a moving target.
- **FR-169**: ForkSync MUST recover safely after interruptions during external Git operations.
- **FR-170**: ForkSync MUST NOT assume a transactional state store makes an external Git
  operation atomic; it MUST provide a recoverable operation protocol that distinguishes
  recorded intent, actual execution, and reconciled outcome.
- **FR-171**: ForkSync MUST classify operations as intended, started, accepted, completed,
  failed, or ambiguous, and MUST reconcile an unknown outcome before replay.
- **FR-172**: During initial development, the human operator and trusted deterministic scripts
  MAY temporarily perform controller responsibilities under the Constitution's development
  bootstrap provision.
- **FR-173**: The development bootstrap provision MUST NOT become an operational acceptance
  exemption or a permanent manual dependency.
- **FR-174**: ForkSync MUST prevent concurrent mutating operations against the same repository,
  including path aliases that resolve to the same Git repository.

#### Validation and Independent Acceptance

- **FR-175**: The controller MUST execute and record mandatory validation independently of
  model claims.
- **FR-176**: Model-generated PASS text, checked task boxes, and Converged statements MUST NOT
  advance accepted checkpoints.
- **FR-177**: ForkSync MUST bind acceptance evidence to the exact candidate, runtime, and
  applicable contract identities.
- **FR-178**: ForkSync MUST preserve actual command arguments, working directories, exit
  codes, source identities, and relevant raw logs.
- **FR-179**: ForkSync MUST validate required negative assertions and MUST prevent silent test
  weakening, deletion, or replacement with weaker coverage.
- **FR-180**: ForkSync MUST verify critical guarantees against actual production source and
  relevant negative tests.
- **FR-181**: When tests are relocated or adapted to new upstream APIs, ForkSync MUST
  demonstrate preservation of their semantic assertions.
- **FR-182**: ForkSync MUST distinguish infrastructure blockers, unexecuted obligations,
  pre-existing upstream defects, migration-induced regressions, and verified success.
- **FR-183**: ForkSync MUST use independent initial acceptance and targeted finding closure.
- **FR-184**: Fresh review contexts MUST NOT depend on the implementing agent's private
  assumptions or unverified completion claims.
- **FR-185**: ForkSync MUST avoid repeating already sufficient validation when evidence remains
  applicable.
- **FR-186**: When a requirement fails, ForkSync MUST return the affected area to HOLD.
- **FR-187**: When closing HOLD, ForkSync MUST review the changes and unresolved findings
  rather than unnecessarily repeating the whole initial review.
- **FR-188**: ForkSync MUST automatically prepare corrective implementation assignments for
  concrete findings.
- **FR-189**: ForkSync MUST perform mandatory final Convergence before accepting a completed
  migration.
- **FR-190**: ForkSync MUST bound repair loops and detect repeated findings, repeated candidate
  states, and lack of progress.
- **FR-191**: ForkSync MUST NOT claim that independent sessions of the same model provide
  infallible or statistically independent judgments; it MUST combine model-based review with
  deterministic validation and explicit acceptance policy.
- **FR-192**: ForkSync MUST retain acceptance evidence with the accepted checkpoint so later
  reviews can determine whether evidence reuse remains valid.
- **FR-193**: Missing mandatory evidence MUST remain explicitly unproven and MUST NOT be
  inferred from unrelated passing checks.
- **FR-194**: ForkSync MUST NOT accept a candidate that weakens an approved product contract,
  mandatory assertion, or security guarantee.

#### Multi-Project Operation and State

- **FR-195**: ForkSync MUST support multiple independent projects with separate durable state
  and reusable execution profiles.
- **FR-196**: A project MUST have a stable identity independent of its current filesystem path
  or target revision.
- **FR-197**: ForkSync MUST support human-readable project identifiers such as `opencode`,
  `splash`, and `mlx-dspark`.
- **FR-198**: ForkSync MUST track repository identity, upstream identity, accepted
  upstream/fork checkpoint pairs, run identities, attempts, agent sessions, findings,
  validation evidence, prepared prompts, and learned capability profiles.
- **FR-199**: ForkSync MUST keep project identity, migration-run identity, and capability
  profile identity distinct.
- **FR-200**: ForkSync MUST support moving a registered repository to another filesystem
  location without losing its history, subject to repository identity verification.
- **FR-201**: ForkSync MUST support initialization, doctor/preflight, planning, execution,
  status, interruption, resume, and explicit recovery.
- **FR-202**: ForkSync MUST persist state across process and machine restarts.
- **FR-203**: ForkSync MUST prevent concurrent mutating operations against the same repository,
  including path aliases.
- **FR-204**: ForkSync MUST support a target specified as a commit SHA, tag, or branch,
  resolved to an immutable revision at run start.
- **FR-205**: ForkSync MUST allow project-specific contract locations, test commands, workflow
  profiles, runtime selection, and role-specific model and agent settings.
- **FR-206**: ForkSync MUST separate global runtime configuration, persistent project
  configuration, and run-specific inputs.
- **FR-207**: ForkSync MUST keep credentials out of exported evidence, ordinary logs, and
  persisted prompts.
- **FR-208**: ForkSync MUST provide actionable status and failure reports that identify the
  exact blocking stage, unresolved obligation, and next permitted recovery action.
- **FR-209**: ForkSync MUST NOT require users to inspect internal databases or manually repair
  ordinary operational state.
- **FR-210**: ForkSync MUST isolate project-specific durable state, credentials, source
  evidence, prompts, findings, checkpoints, and directly measured capability records so that
  they do not leak into another project. ForkSync MAY deliberately reuse relevant capability
  observations for initial calibration through a compatible shared execution profile as
  permitted by FR-033 and FR-211, but MUST NOT silently transfer source excerpts, private
  prompts, repository-specific findings, or other project content. Transferred values MUST
  retain provenance, MUST remain labeled as estimates, and MUST NOT be recorded as directly
  measured capability in the recipient project.
- **FR-211**: ForkSync MUST distinguish transferred calibration estimates from directly
  measured capability for each project.

#### CLI, Configuration, and Operational Quality

- **FR-212**: ForkSync MUST deliver a working tested command-line interface.
- **FR-213**: ForkSync MUST provide documented configuration for operators.
- **FR-214**: ForkSync MUST provide reproducible automated integration tests.
- **FR-215**: ForkSync MUST provide recovery behavior that is testable after interruption.
- **FR-216**: ForkSync MUST produce actual end-to-end acceptance evidence for the complete
  workflow.
- **FR-217**: ForkSync MUST use a deterministic orchestration core with structured model
  outputs and MUST NOT allow model-controlled state transitions.
- **FR-218**: ForkSync MUST NOT require a human to prepare, edit, transfer, or assemble
  intermediate artifacts that ForkSync can produce itself.
- **FR-219**: ForkSync MUST keep execution runtime, mutable migration state, trusted
  configuration, and migrating candidate logically separate.
- **FR-220**: ForkSync MUST avoid heavyweight orchestration frameworks, unnecessary
  dependencies, and duplicated workflow engines.
- **FR-221**: ForkSync MUST report failures, blocked validation, uncertain outcomes, and
  unsupported environments explicitly.
- **FR-222**: ForkSync MUST NOT manufacture acceptance evidence or conceal unsuccessful
  execution.
- **FR-223**: ForkSync MUST NOT present an unverified hypothesis as established evidence.
- **FR-224**: ForkSync MUST NOT claim full autonomy, successful integration, or capability
  without evidence that satisfies the applicable acceptance criteria.

#### Development Evidence and Benchmark

- **FR-225**: ForkSync MUST convert the remaining preliminary OpenCode runtime obligations
  into executable doctor and integration-test obligations.
- **FR-226**: ForkSync MUST NOT claim those obligations have passed until runtime evidence
  establishes them.
- **FR-227**: Development, controlled regressions, and destructive failure testing MUST use
  synthetic Git fixtures.
- **FR-228**: Real fork migrations MUST require an explicitly authorized dedicated checkout.
- **FR-229**: The historical OpenCode migration involving approximately 852 upstream commits
  and three cross-cutting fork features MUST be treated as a representative benchmark, not a
  prerequisite for implementing ForkSync.
- **FR-230**: ForkSync MUST NOT require completing the current OpenCode migration before
  implementing ForkSync and MUST import accepted contracts and keepers when available.
- **FR-231**: The benchmark MUST use a reproducible accepted starting state, pinned upstream
  history, an explicit product contract, and independent acceptance criteria, and MUST
  demonstrate at least one nontrivial architecture-affecting interval that requires preservation
  or adaptation of an existing fork feature. The precise interval, executable keeper set, and
  starting checkpoint are selected during Plan from verified available evidence.
- **FR-232**: ForkSync MUST measure actual human interventions, accepted upstream progress,
  accepted architecture transitions, model and reasoning variant usage, prompt preparation
  cost, implementation and review cost, execution inefficiency, repair rounds, repeated
  findings, unsuccessful integration attempts, validation cost, and recurring fork integration
  surface.
- **FR-233**: ForkSync MUST demonstrate the complete autonomous workflow with the configured
  Terra Low model across all model-based roles.
- **FR-234**: Optional stronger-model experiments MUST be reported separately.
- **FR-235**: ForkSync MUST NOT define success as merely producing migration plans, invoking
  agents, integrating trivial documentation-only changes, producing an unaccepted candidate, or
  reporting an unsuccessful attempt.
- **FR-236**: ForkSync MUST NOT claim that the full historical range can be completed
  autonomously until actual acceptance evidence establishes it.
- **FR-237**: ForkSync MUST deliver a functioning autonomous fork-maintenance tool that
  demonstrably advances accepted upstream checkpoints while preserving required behavior and
  automatically performing the engineering coordination and evidence-driven implementation
  work that previously required a human-operated external coordinator.
- **FR-238**: ForkSync MUST NOT invent benchmark results or make unsupported claims about the
  capabilities of Terra Low.
- **FR-239**: Temporary development fixtures, preliminary runtime identities, and current
  upstream architecture MUST NOT become permanent product constraints.

#### Cross-Cutting Project Independence

- **FR-240**: ForkSync MUST NOT hardcode the architecture of OpenCode, Splash, mlx-dspark, or
  any other maintained project into the orchestration core; project-specific behavior MUST be
  supplied through product contracts, architecture mappings, workflow profiles, and
  configuration.

### Key Entities *(include if feature involves data)*

- **Project**: A maintained repository with a stable human-readable identity, repository
  identity, upstream identity, accepted checkpoints, configuration, and durable operational
  history.
- **Repository Identity**: The verified identity of a Git repository, independent of its
  current filesystem path, used to prevent aliasing and accidental cross-project operations.
- **Upstream Source**: The accepted upstream base and the pinned target revision from which
  integration work is derived.
- **Accepted Checkpoint**: A recoverable, independently accepted repository state bound to
  exact upstream and fork source identities, the applicable product contract, runtime
  identity, and validation evidence.
- **Migration Run**: One invocation of maintenance for a project and pinned upstream target,
  with its own identity, attempts, sessions, findings, evidence, and outcome.
- **Upstream Batch**: A coherent consecutive upstream interval selected for integration before
  the next accepted checkpoint.
- **Implementation Slice**: A coherent unit of engineering work assigned to one implementation
  execution within a batch.
- **Candidate**: A specific source revision and associated artifacts proposed for acceptance.
- **Execution Profile**: A configured combination of runtime, model, reasoning variant, agent,
  implementation-focus setting, and related execution behavior.
- **Capability Profile**: The measured engineering capability of a model and execution profile,
  including separate batch and slice budgets and transfer provenance.
- **Calibration Transfer**: A provenance-labeled capability estimate derived from another
  project through a compatible shared execution profile, explicitly distinguished from directly
  measured capability and never containing source excerpts, private prompts,
  repository-specific findings, or other project content.
- **Evidence Record**: Reproducible observations with source identity, applicability,
  provenance, limitations, and observed/estimated/unexecuted status.
- **Implementation Prompt**: A self-contained assignment containing verified evidence,
  decisions, uncertainties, edit locations, tests, validation commands, and acceptance
  criteria.
- **Agent Session**: A distinct model execution context with its own identity, agent, model,
  reasoning variant, admission state, terminal state, and observations.
- **Validation Record**: The commands, working directories, exit codes, source identities,
  raw logs, assertions, and results used to evaluate a candidate.
- **Finding**: A concrete unresolved defect, contradiction, regression, missing evidence, or
  review result that requires correction or a HOLD decision.
- **HOLD Record**: A scoped blocked state with findings, affected requirements, evidence, and
  closure criteria.
- **Operation Journal Entry**: A durable record of intended, started, completed, failed, or
  ambiguous external operations, including Git mutations and model executions.
- **Maintenance Policy**: A human-approved policy that determines applicable gates, evidence
  reuse, and escalation boundaries for routine maintenance.
- **Product Contract**: The human-approved requirements, observable behavior, security
  guarantees, and explicit exceptions for a project.
- **Behavioral Keeper**: A mandatory positive or negative assertion that protects approved
  observable behavior.
- **Architecture Mapping**: A mutable description of current upstream owners, APIs,
  dependencies, and integration seams.
- **Fork Integration Surface**: The recurring set of fork-owned changes and adaptations that
  must be maintained across upstream updates.
- **Trust Attestation**: The verified evidence that the approved runtime, process identity,
  and supported network trust policy are in effect.
- **Runtime Identity**: The stable identity of the approved execution runtime, including its
  executable identity, version, process ownership, and trust state.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a representative synthetic upstream history, ForkSync advances at least one
  accepted checkpoint from a known accepted fork state to a pinned upstream target with zero
  human confirmations during routine planning, evidence collection, implementation, review,
  repair, or checkpoint acceptance. This synthetic criterion establishes neither
  protected-runtime inference nor historical replay acceptance and MUST NOT be used to satisfy
  SC-017 or SC-019.
- **SC-002**: Every accepted checkpoint passes 100% of applicable behavioral keepers,
  mandatory positive assertions, and mandatory negative assertions, with no weakened,
  deleted, or semantically reduced coverage.
- **SC-003**: In a successful representative run, 100% of human interventions are limited to
  the allowed escalation categories, and no routine stage requires repeated human approval.
- **SC-004**: 100% of accepted checkpoints identify the exact upstream base, fork source
  state, product contract, runtime identity, and validation evidence in a form that can be
  independently reproduced.
- **SC-005**: Fault-injection tests show zero blind redispatches of commands with uncertain
  admission or completion, and every ambiguous execution is reconciled before a checkpoint
  can advance.
- **SC-006**: Interrupted Git operations recover to a known state with zero lost accepted
  checkpoints and zero mutations to unrelated branches.
- **SC-007**: Security positive and negative controls reject, before dispatch, missing,
  invalid, or non-bundled attestation; incorrect runtime or process identity; unauthorized
  trusted configuration, command, template, agent, model, or reasoning variant; and
  candidate-controlled trust or execution overrides in 100% of tested cases. Post-execution
  identity verification detects any actual model, reasoning, or agent mismatch as a security
  failure, and process-local bundled CA attestation is not represented as proof of actual
  inference-route behavior.
- **SC-008**: Reproducible calibration acceptance tests demonstrate adaptive behavior without
  requiring monotonic improvement across unrelated runs: upstream batch and implementation
  slice budgets are maintained and adjusted independently; an accepted manageable assignment
  can justify a larger subsequent workload; established overload triggers appropriate
  decomposition or budget reduction; infrastructure failures and slow initial implementation
  alone do not incorrectly reduce engineering capability estimates; measurements persist across
  runs and remain associated with the actual execution profile; and a controlled replay
  compares the adaptive strategy with an explicitly defined baseline and reports actual
  accepted progress and resource costs, including cases where adaptation does not improve
  results. The optimization objective remains maximizing accepted progress while minimizing
  total recurring integration cost and human intervention, not uniform workload or monotonic
  cross-run performance. Exact metric definitions, fixtures, experiment budgets, and evaluation
  methodology are specified during Plan and MUST be reproducible and non-vacuous; no algorithm,
  fixed coefficient, or prediction model is prescribed.
- **SC-009**: Multi-project tests demonstrate strict isolation of project-specific state,
  credentials, source evidence, prompts, findings, checkpoints, and directly measured
  capability records. Positive and negative controls verify that unauthorized cross-project
  access or transfer is rejected, while deliberate reuse of relevant capability observations
  through a compatible shared execution profile is permitted only as a provenance-preserving
  estimate and never as directly measured capability or project content. A moved repository
  retains its history after identity verification.
- **SC-010**: The representative benchmark reports the demonstrated historical interval,
  actual human interventions, accepted upstream progress, accepted architecture transitions,
  model and reasoning usage, prompt preparation cost, implementation and review cost, execution
  inefficiency, repair rounds, unsuccessful or non-improving attempts, validation cost, and
  recurring integration surface.
- **SC-011**: A fresh implementation session performs the prepared first substantive edit
  without renewed broad discovery in 100% of prepared-prompt acceptance tests.
- **SC-012**: Implementation-focus tests show the instructions are applied only to the selected
  implementation agent and never to planning, evidence interpretation, or independent review.
- **SC-013**: Evidence reuse tests show valid carry-forward across changed candidate SHAs when
  relevant premises remain applicable, and invalidation only for the affected scope when
  premises change.
- **SC-014**: Registered command execution and ordinary slash-prefixed prompt delivery produce
  distinguishable outcomes in the positive and negative command-expansion tests.
- **SC-015**: Mechanical and documentation-only fixture changes are completed by deterministic
  patches or scripts without unnecessary model execution in 100% of applicable tests.
- **SC-016**: 100% of tested blocked runs produce an actionable status report identifying the
  exact stage, unresolved obligation, and next permitted recovery action.
- **SC-017**: The complete workflow is demonstrated through the approved protected runtime
  using actual inference with the same configured Terra Low model across all model-based roles,
  with no stronger coordinator required and no silent model, reasoning-variant, or agent
  substitution. Synthetic fixtures, simulated runtimes, or post-execution identity checks alone
  do not satisfy this criterion.
- **SC-018**: Every reported success is traceable to reproducible acceptance evidence, and
  every missing mandatory obligation is reported as unproven rather than inferred.
- **SC-019**: Historical OpenCode replay, using an accepted starting state and a pinned
  upstream history selected during Plan from verified available evidence, demonstrates at least
  one nontrivial architecture-affecting interval that requires preservation or adaptation of an
  existing fork feature and produces an independently accepted upstream advance. The
  demonstrated advance MUST be produced through the configured Terra Low model and MUST include
  actual product-contract and behavioral-keeper preservation, independent acceptance evidence,
  and measured human intervention. A documentation-only interval, generated migration plan,
  successful agent invocation, unaccepted candidate, or merely reporting an unsuccessful
  attempt does not satisfy this criterion. The full approximately 852-commit range is a valuable
  extended benchmark, not an unconditional requirement, and this criterion does not mark the
  current unfinished OpenCode migration accepted. This is an acceptance obligation, not a
  prerequisite for implementing ForkSync. If mandatory historical fixtures or runtime
  infrastructure are unavailable, the obligation remains in HOLD and MUST NOT be replaced by a
  synthetic PASS.
- **SC-020**: The delivered tool provides a working CLI, documented configuration, reproducible
  automated integration tests, recovery behavior, and actual end-to-end acceptance evidence.

## Assumptions

- Each maintained project has, or will receive through explicit onboarding, a human-approved
  product contract, behavioral keepers, and architecture mappings. The absence of an accepted
  contract blocks autonomous invention of product requirements.
- The approved separately installed OpenCode V2 runtime is available. Authenticated loopback
  startup, TLS attestation, and parts of model and command discovery are established by
  preliminary evidence; reliable completion observation, ambiguous-dispatch reconciliation,
  and trusted configuration isolation remain unresolved obligations to be verified.
- The initial development and operating environment is macOS with Python 3.15.2 available.
  Cross-platform support is not a v1 success criterion unless later authorized.
- A real fork migration uses an explicitly authorized dedicated checkout and integration
  branch. Synthetic Git fixtures are used for development, regression, and destructive
  failure testing.
- Provider credentials and network access are supplied to the approved runtime, not to
  ForkSync itself.
- The same configured model may serve all model-based roles. Optional role-specific model
  assignments are explicit operator choices.
- The historical OpenCode migration is representative benchmark context, not a prerequisite
  for building ForkSync and not evidence that the full range is autonomously achievable.
- The precise historical replay interval, executable keeper set, and accepted starting
  checkpoint are selected during Plan from verified available evidence. If mandatory historical
  fixtures or protected-runtime infrastructure are unavailable, the affected acceptance
  obligation remains in HOLD and is not replaced by a synthetic PASS.
- Authorized calibration transfer uses a compatible shared execution profile and remains a
  provenance-labeled estimate; it never transfers project content or becomes a direct capability
  measurement in the recipient project.
- Target repositories provide a Git history, an upstream base, and an accepted fork state.
  The tool may verify repository identity and reject unsafe or ambiguous starting conditions.
- Push and force-push remain disabled by default. Publishing accepted work requires explicit
  human authorization.
- OpenCode tool permissions are application-level controls, not a complete operating-system
  sandbox.
- A runtime that cannot safely distinguish enabled and disabled implementation-focus profiles
  may require an isolated trusted configuration or may be reported as incompatible.
- The remaining preliminary runtime obligations are unresolved until executable evidence
  establishes them. They are not treated as passed requirements or accepted benchmark results.
- During Plan, remaining OpenCode API details and runtime assumptions are resolved with
  focused source and runtime evidence only where material to implementation. Another broad
  manual exploratory phase is not required merely to begin planning.

## Planning Inputs and Preliminary Evidence (Non-Binding)

This section preserves material distinctions between product requirements, provisional
architecture preferences, established preliminary evidence, and unresolved technical
obligations. Nothing in this section is a binding product requirement or a claim of completed
verification. The observations distinguish source-confirmed capabilities from runtime-tested
behavior and do not establish the unresolved obligations listed below.

### Established Preliminary Evidence

The following development fixtures were established during preliminary source and runtime
evidence collection. They are not permanent production requirements.

- Available patched OpenCode V2 executable:
  `/Users/do/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode`.
- Observed version: `0.0.0-dev-202612021305`.
- Observed SHA-256:
  `d958945c93f76c69990710ef185fd350739e4673e6a16891249dd9438ddf13b7`.
- Repository HEAD recorded during source evidence collection:
  `acf1a7a990536387955fed052ab2b87988dd4404`.
- Collected relevant source files matched historical fork revision
  `75eac78b27f20096e95b832034208aab0882693f`.
- Observed successful startup with
  `opencode --tls-ca-mode=bundled serve --hostname 127.0.0.1 --port PORT`, using
  `OPENCODE_SERVER_PASSWORD` for a fresh random server password and Basic authentication with
  username `opencode`.
- Authenticated `GET /api/info` returned a matching process PID, the expected version, and
  `tlsCaMode` equal to `bundled`.
- The available CLI help did not expose the historical `run --command` option.

Source inspection established the following relevant API operations:

```text
GET  /api/info
GET  /api/command
GET  /api/model
POST /api/session
POST /api/session/:id/command
POST /api/session/:id/prompt
GET  /api/session/:id
GET  /api/session/:id/inbox
GET  /api/session/active
POST /api/experimental/session/:id/wait
GET  /api/experimental/session/:id/export
POST /api/session/:id/interrupt
```

The command endpoint accepts `name` and `text`, with `name` excluding the leading slash. The
inspected session command handler delegates through the existing command mechanism, including
argument expansion and applicable agent/model selection. Ordinary prompt dispatch does not
perform slash-command expansion. The command endpoint returns HTTP 204, which is not terminal
execution evidence. Ordinary prompt admission supports a client message ID; command admission
had no equivalent exposed client message ID in the inspected version.

Project-scoped discovery was exercised with the `location[directory]` query parameter. The
returned project location matched the intended directory.

Observed readiness behavior:

- Command listing does not itself await plugin activation, while model listing awaits the
  plugin readiness barrier.
- An initial probe observed an empty command registry, then successful plugin readiness, then
  eight registered commands.
- Both temporary JSON-configured and Markdown-configured probe commands registered
  successfully.
- In the existing OpenCode project, observed Spec Kit commands included
  `speckit.slice-review` and `speckit.slice-close-hold`.
- `speckit.implement` was not registered in that observed context.
- The preliminary probe incorrectly made its presence a prerequisite and stopped before
  model selection or inference. This absence does not demonstrate a command-dispatch defect.

### Unresolved Technical Obligations

The following obligations were not established by the preliminary experiments and MUST be
converted into executable doctor and integration-test obligations during planning and
implementation:

- Actual end-to-end command expansion through the running binary.
- A negative control comparing ordinary slash-prefixed prompt delivery against registered
  command execution.
- Exact configured Terra Low provider, model, and reasoning variant identity.
- Successful real inference through the selected protected runtime path.
- Actual agent selection and effective implementation-focus hook behavior.
- Reliable terminal execution detection.
- Ambiguous-dispatch reconciliation.
- Safe isolation of trusted runtime configuration from candidate-controlled configuration.

These obligations remain unproven until executable evidence establishes them. No claim in
this specification should be read as evidence that they already passed.

### Provisional Architecture Preferences

The following are planning inputs, not immutable product requirements. A simpler technically
justified mechanism may replace any of them if it preserves all product requirements.

- Python standard-library implementation.
- Durable state and operation journal using SQLite.
- TOML operator and project configuration.
- Direct OpenCode V2 HTTP API adapter.
- Separate trusted runtime installation.
- Adaptive workload calibration with the initial strategy and coefficients selected during
  Plan; no specific algorithm, fixed coefficient, or prediction model is mandated.
- Project-specific validation profiles.
- Controller-owned evidence collection and acceptance.

### Scope Boundaries and Deferred Items

- This specification does not prescribe exact class names, database tables, schemas,
  configuration keys, or module boundaries.
- Architecture implementation, production code, and the final implementation task inventory
  are deferred to Plan and Tasks.
- ForkSync will not implement its own remote model transport or require its own provider
  credentials.
- ForkSync will not silently modify the user's global OpenCode configuration.
- Git worktrees are not required.
- Push and force-push are disabled by default.
- Completing the current OpenCode migration is not a prerequisite for implementing ForkSync.
- Synthetic integration and fault-injection acceptance do not establish protected-runtime
  inference or historical OpenCode replay acceptance.
- Historical replay acceptance is limited to the demonstrated interval selected during Plan;
  the full 852-commit historical range is not claimed to be autonomously completable until
  acceptance evidence establishes it.
- Windows and Linux support are not claimed as v1 success criteria.
- A graphical user interface is not required.
- Users are not required to inspect internal databases or manually repair ordinary
  operational state.
- The external Spec Kit Workflow Engine is not a mandatory runtime dependency.
- OpenCode tool permissions are not represented as a complete operating-system sandbox.
- ForkSync does not claim confidentiality against the model provider, compromised local
  execution environments, or every possible network threat.
- Independent sessions of the same model are not claimed to provide infallible or
  statistically independent judgment.
- No material product ambiguity remains after the 2026-12-02 Clarify session. Remaining
  uncertainties are technical obligations, the Plan-selected historical replay interval and
  fixtures, and preliminary runtime questions to be resolved during Plan and executable
  verification. Specification coverage does not establish implementation, runtime, benchmark,
  recovery, or security acceptance.
