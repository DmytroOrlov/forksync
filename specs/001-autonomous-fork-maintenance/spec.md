# Feature Specification: ForkSync Autonomous Fork Maintenance (V0)

**Feature Branch**: `Existing operator-authorized branch (unchanged; no branch created)`

**Created**: 2026-12-02

**Revised**: 2026-12-03 (operator-authorized V0 scope revision)

**Status**: Active V0 product contract. Implementation has not been authorized by this document.

**Governing Constitution**: `ForkSync Constitution v2.0.0`

**Historical acceptance provenance**: S00 (T001–T013) and S01 (T046–T050) were independently
accepted under Constitution 1.0.0. Their code, evidence, task markers, and acceptance records
remain valid under that version and are not retroactively reinterpreted under 2.0.0.

**Input**: User description: "Deliver a simple, extensible autonomous fork-maintenance tool
that advances an accepted fork to a pinned upstream target, preserves approved fork behavior,
validates and independently accepts checkpoints, recovers from interruption, and reports
genuine blockers without routine human coordination."

## 1. Product Purpose and V0 Boundary

ForkSync V0 is an autonomous fork-maintenance tool, not a general-purpose agent orchestration
platform. An operator defines:

- the project and its upstream;
- an approved execution profile (provider, model, reasoning variant, agent, runtime);
- the product contract and behavioral keepers;
- validation commands and resource limits;
- an explicitly authorized checkout and integration branch.

ForkSync then advances the fork to a pinned upstream target, preserves approved user value,
validates and independently accepts checkpoints, recovers from interruption, and reports
genuine blockers. The normal successful path does not require routine human approvals, manual
prompt preparation, artifact collection, Git mutation by a person, or per-stage intervention.
The operator retains control of model and variant selection, budgets, product decisions, and
explicitly authorized repository mutation.

The first useful product is the smallest complete path: one project, one pinned target, one
genuine rebase integration loop, simple assignments, controller-run validation, fresh
independent review, durable recovery, and actionable status. Extension points remain possible
without building a general workflow or calibration platform first.

## 2. User Scenarios & Testing *(mandatory)*

### User Story 1 - Autonomous Target-First Upstream Advance (Priority: P1)

An operator registers an accepted fork, its upstream base, a pinned target revision, an
approved execution profile, a product contract, behavioral keepers, and validation commands.
ForkSync evaluates the net change to the requested target, selects a coherent upstream
endpoint, performs a genuine rebase, adapts only where needed, validates behavior, obtains
independent review, repairs findings, and advances accepted checkpoints until the target is
reached or a legitimate HOLD is reported.

**Why this priority**: This is the product's value: replacing routine human coordination while
preserving approved fork behavior.

**Independent Test**: On a synthetic fixture with an accepted fork and a nontrivial upstream
history, run maintenance to a pinned target. Verify accepted checkpoint advancement, all
keepers, exact source/evidence identity, zero routine confirmations, and no unaccepted
publication. Separate target-first fixture histories verify that a later manageable endpoint is
preferred over an unnecessary intermediate adaptation, a transient difficult state does not
hide a later endpoint, a large interval is retained when internal assignments make it
manageable, and a materially unmanageable interval falls back to an earlier coherent endpoint.

**Acceptance Scenarios**:

1. **Given** an accepted fork, upstream base, and pinned target, **When** maintenance runs,
   **Then** ForkSync advances accepted checkpoints without routine human confirmation.
2. **Given** a target that moves after the run starts, **When** the run continues, **Then**
   ForkSync remains pinned to the revision resolved at run start.
3. **Given** a mechanically clean rebase that introduces a semantic regression, **When**
   validation runs, **Then** ForkSync detects the regression, repairs it, and does not accept
   the candidate until approved behavior is preserved.
4. **Given** an upstream interval with textual conflicts, **When** integration encounters
   them, **Then** ForkSync captures a draft, obtains an evidence-backed adaptation, and accepts
   only after semantic validation and independent review.
5. **Given** a later coherent upstream endpoint whose architecture supersedes an intermediate
   implementation, **When** ForkSync selects the endpoint, **Then** it may adapt directly to
   the later endpoint while integrating all upstream ancestry through genuine rebase.
6. **Given** an indivisible transition that exceeds the assignment limit, **When** ForkSync
   plans the work, **Then** it first decomposes the adaptation within the same upstream
   interval and reduces the interval only when evidence justifies doing so.

---

### User Story 2 - Trusted Ordinary Prompt Execution and Recovery (Priority: P1)

An operator selects a compatible provider, model, reasoning variant, agent, and approved
OpenCode runtime. ForkSync starts the runtime in a controlled trusted configuration, authorizes
the selected profile before dispatch, sends ordinary prompts through durable sessions, observes
the current turn's terminal state, verifies the actual execution identity, and reconciles
interruption without blind redispatch.

**Why this priority**: Autonomous maintenance is unsafe and unverifiable if candidate inputs
can redirect inference, if a previous turn can be mistaken for the current result, or if an
interrupted dispatch is replayed.

**Independent Test**: Exercise positive and negative controls: authorized profile, unauthorized
profile/model/variant/agent, project-controlled configuration override, missing readiness,
current-turn attribution after a prior turn, connection loss, controller restart, and
post-execution identity mismatch. Verify only the authorized profile is dispatched, unsupported
mechanisms are denied or reported unsupported, credentials do not enter prompts/evidence/logs,
and no uncertain dispatch is blindly replayed.

**Acceptance Scenarios**:

1. **Given** an explicitly selected compatible profile and approved runtime, **When** protected
   work begins, **Then** ForkSync verifies runtime identity, controlled trusted startup,
   configuration-source isolation, and pre-dispatch profile authorization.
2. **Given** a candidate or project configuration that attempts to change the runtime,
   provider, model, variant, agent, permissions, or acceptance policy, **When** the override is
   evaluated, **Then** ForkSync rejects it before dispatch.
3. **Given** a completed earlier assistant turn, **When** a later request is dispatched in the
   same session, **Then** the earlier turn cannot satisfy the later request's terminal
   attribution.
4. **Given** an interrupted or ambiguous dispatch, **When** the controller resumes, **Then**
   ForkSync reconciles durable state and never blindly redispatches a request that may have
   executed.
5. **Given** a completed turn with a different actual model, variant, or agent, **When**
   ForkSync inspects it, **Then** the mismatch is a security failure and cannot advance a
   checkpoint.
6. **Given** a slash-prefixed ordinary prompt, **When** it is delivered, **Then** it remains an
   ordinary prompt; registered command execution is not implied or simulated.

---

### User Story 3 - Deterministic Git Integration and Checkpoint Recovery (Priority: P1)

The deterministic controller owns authorized Git mutations. It verifies repository identity,
the authorized checkout and integration branch, clean state, an immutable target, an exclusive
lease, and a real accepted upstream/fork pair. It performs genuine rebase-based integration,
captures conflicts, stages and continues the rebase, commits the candidate, promotes accepted
checkpoints, and reconciles ref/database boundaries after interruption.

**Why this priority**: Lost, replayed, or unowned Git operations can corrupt accepted state or
destroy user work.

**Independent Test**: Use disposable synthetic repositories with clean and conflicting
intervals and injected failures before, during, and after rebase and promotion. Verify intent
ordering, conflict capture, controller-owned staging/continue/commit, committed candidate
identity, ref/database reconciliation, rollback, lease/child-process safety, no unrelated
branch mutation, and no publication of unaccepted work.

**Acceptance Scenarios**:

1. **Given** a clean starting state, **When** the controller begins a rebase, **Then** it
   verifies identity, lease, checkout, branch, `HEAD == F0`, ancestry, and target pin, records
   intent, and creates recoverable backups before mutation.
2. **Given** an interruption during rebase or promotion, **When** the run resumes, **Then** the
   controller reconciles recorded intent with actual repository state before continuing,
   retrying, or rolling back.
3. **Given** an unresolved conflict, **When** adaptation is prepared, **Then** the assignment
   binds to the captured draft state rather than a nonexistent final tree.
4. **Given** an accepted checkpoint, **When** it is inspected, **Then** it identifies the exact
   upstream base, fork source, candidate tree, applicable contract, execution profile, and
   validation/review evidence.
5. **Given** an imported fork state, **When** onboarding runs, **Then** the initial acceptance
   uses the same evidence and acceptance path as an ordinary candidate with an explicit initial
   distinction and no fabricated parent checkpoint.
6. **Given** an unrelated branch or an unpublished candidate, **When** integration runs,
   **Then** the branch is not mutated and no publication occurs.

---

### User Story 4 - Simple Adaptation, Validation, and Independent Acceptance (Priority: P1)

For authorized work, ForkSync assembles a deterministic assignment containing the exact
repository/target identity, scope, relevant changes and conflicts, approved behavior and
keepers, restrictions, validation commands, and acceptance requirements. The implementation
agent may inspect relevant source and choose the engineering solution inside that scope.
ForkSync runs approved validation through the controller, preserves keeper assertions, obtains
a fresh read-only review, permits bounded repair, and accepts only through the deterministic
controller.

**Why this priority**: The simpler workflow is the product default. Acceptance must remain
independent and assertion-preserving even when preparation is lean.

**Independent Test**: Create an upstream API change that breaks a fork-owned caller. Assemble a
simple assignment, execute it in a fresh session, run approved validation, introduce a failing
keeper and repair it, obtain independent review, and accept the committed candidate. Verify that
the agent's completion claim is insufficient, the candidate cannot change its own acceptance
rules, and a validation-definition change requires operator authority and assertion-preserving
approval.

**Acceptance Scenarios**:

1. **Given** sufficient evidence for a low-risk change, **When** an assignment is assembled,
   **Then** it is concise and self-contained and no additional planning session is required.
2. **Given** material uncertainty about an upstream architecture change, **When** more
   preparation is needed, **Then** targeted evidence collection or bounded planning is used
   because a concrete reason exists, not as a mandatory stage.
3. **Given** a completed assistant turn, **When** acceptance is evaluated, **Then** an
   incomplete authorized scope does not advance a checkpoint.
4. **Given** a keeper assertion weakened, deleted, or replaced with weaker coverage, **When**
   validation is evaluated, **Then** the candidate is rejected.
5. **Given** upstream implements equivalent behavior, **When** redundant fork code is retired,
   **Then** equivalent positive and negative keeper behavior is established first.
6. **Given** a validation-definition change, **When** the candidate would benefit from it,
   **Then** operator authority and independent assertion-preserving approval are required; the
   candidate cannot silently change its own acceptance rules.
7. **Given** uncertain evidence applicability, **When** the affected validation could be rerun,
   **Then** ForkSync reruns it rather than claiming an elaborate proof.

---

### User Story 5 - One Maintenance Loop, Operator Control, and Isolation (Priority: P2)

An operator uses a small CLI to initialize, pin a target, run, inspect status, interrupt,
resume, and recover. The controller-owned loop is authorize/onboard, pin target, select a
coherent endpoint, rebase, adapt if needed, validate, independently review, repair or accept,
and repeat until the target or a legitimate HOLD. Multiple projects remain isolated while
sharing only global configuration.

**Why this priority**: A single understandable loop and actionable status make the tool
operable without a general workflow engine or database inspection.

**Independent Test**: Register two projects, run maintenance on both, attempt concurrent
mutation through a path alias, interrupt and resume one run, and verify state isolation,
alias-safe leases, actionable blocked status, and no cross-project leakage of prompts,
evidence, credentials, or checkpoints.

**Acceptance Scenarios**:

1. **Given** a blocked run, **When** status is requested, **Then** it identifies the exact
   stage, unresolved obligation, initial-acceptance state, and next permitted recovery action
   without database inspection.
2. **Given** two paths that resolve to the same repository, **When** concurrent mutation is
   attempted, **Then** the second operation is prevented.
3. **Given** two projects, **When** both run, **Then** project-specific contracts, validations,
   profiles, prompts, evidence, and checkpoints do not leak between them.
4. **Given** an unsupported governance automation requirement, **When** the project is
   evaluated, **Then** ForkSync returns an actionable unsupported/HOLD result rather than
   silently skipping a mandatory project procedure.

---

### User Story 6 - Real Historical OpenCode Advancement (Priority: P1 acceptance gate)

ForkSync demonstrates the product on a pinned nontrivial historical OpenCode interval using an
explicitly authorized dedicated checkout. The starting state is actually accepted, the
applicable contract and keepers are approved, and the resulting advance is independently
accepted through the ordinary maintenance path.

**Why this priority**: Synthetic success alone does not establish that the product works on a
real fork. This is a final V0 acceptance obligation, not an implementation prerequisite.

**Independent Test**: Perform an ordinary ForkSync maintenance run from an accepted historical
starting pair to a frozen benchmark endpoint on the authorized dedicated checkout. Verify a
genuine rebase, preserved keepers, independent acceptance, exact attribution, and measured
human intervention. A synthetic pass, documentation-only transition, or unaccepted candidate
does not satisfy the criterion.

**Acceptance Scenarios**:

1. **Given** a frozen historical interval, approved contract/keepers, and authorized dedicated
   checkout, **When** the ordinary maintenance run executes, **Then** at least one nontrivial
   architecture-affecting advance is independently accepted.
2. **Given** missing historical fixtures, contract evidence, or the authorized checkout,
   **When** final acceptance is evaluated, **Then** the historical criterion remains HOLD and
   is not replaced by a synthetic result.
3. **Given** the historical run uses the selected execution profile, **When** results are
   reported, **Then** the actual profile and human interventions are recorded and no Terra Low
   requirement is implied.

---

### Edge Cases

- The upstream target moves after pinning; the run remains on the resolved revision.
- An intermediate upstream revision is broken or harder than a later coherent endpoint.
- A rebase is mechanically clean but semantically regresses approved behavior.
- An indivisible transition exceeds the assignment limit; decompose before shrinking the
  upstream interval.
- The agent reports success while the authorized scope is incomplete.
- A keeper test is relocated, renamed, deleted, or weakened.
- A validation definition no longer matches the historical or upstream test layout.
- A source file is deleted but still affects applicability or keeper coverage.
- A candidate or project configuration attempts to change trust, profile, permissions, or
  acceptance rules.
- A command, callback, plugin, focus hook, or governance automation is unsupported.
- An earlier assistant turn or idle record could be mistaken for the current turn.
- A dispatch or Git operation is interrupted at an unknown boundary.
- Credentials or provider authentication could leak into prompts, snapshots, evidence, or logs.
- Two project paths alias the same repository.
- A hard resource limit cannot be measured or conservatively enforced.
- The approved runtime, selected profile, or local provider route is unavailable.
- Historical fixtures, contract evidence, or the dedicated checkout are unavailable.

## 3. Clarifications and Authorized Revision

### 3.1 New V0 decision (CL07)

The operator authorized a lean V0 product-contract revision on 2026-12-03:

- The first product is autonomous fork maintenance, not a general orchestration or calibration
  platform.
- The simple sufficient workflow is the default: deterministic assignment, implementation,
  controller validation, independent review, acceptance. Additional planning, prepared edits,
  feasibility layers, or assignment hierarchies require a concrete reason.
- Target-first endpoint selection is mandatory from the first real maintenance version.
  Intermediate adaptation is not required per upstream commit.
- Ordinary prompt delivery is the only required V0 runtime path. Registered commands, command
  argument expansion, command/agent overrides, implementation-focus hooks, callbacks, plugins,
  and project-controlled configuration overrides are deferred and must be denied or reported
  unsupported.
- The V0 actual-runtime and historical demonstrations use an explicitly operator-selected
  compatible execution profile consistently across model-based roles. Terra Low is no longer a
  V0 release requirement.
- Historical validation is an ordinary ForkSync maintenance run on an authorized dedicated
  checkout. No separate historical replay engine is required.
- Basic outcome records and simple batch/assignment adjustments replace the calibration
  subsystem. Comparative replay, capability learning, focus diagnostics, and capability
  transfer are deferred.
- Deferred obligations are outside the authorized V0 scope. They are not implemented,
  accepted, or waived failures.

### 3.2 Original clarifications

| Original | Disposition in V0 |
| --- | --- |
| CL01 — isolation vs calibration transfer | Project isolation is retained (FR-V0-063). Cross-project capability transfer is deferred. |
| CL02 — adaptive behavior without monotonic improvement | Superseded for V0 by simple outcome records and independent batch/assignment adjustments (FR-V0-060–FR-V0-064). Comparative replay is deferred. |
| CL03 — synthetic vs protected vs historical | Retained with revision: synthetic, real protected-runtime, and real historical layers remain distinct. The selected profile replaces Terra Low; historical validation is an ordinary run (FR-V0-090–FR-V0-094; SC-V0-012). |
| CL04 — pre-dispatch authorization and post-execution identity | Retained (FR-V0-022, FR-V0-024, SC-V0-010). |
| CL05 — checklist semantics | Retained: checklist completion establishes specification coverage only, never implementation or acceptance. |
| CL06 — prepared first edit without full-slice preimplementation | Superseded by the simple assignment default (FR-V0-050–FR-V0-053). Prepared first edits are optional when justified, not mandatory. |

### 3.3 Explicit changes against named original obligations

- **FR-233**: Revised. V0 MUST demonstrate the complete autonomous workflow with the explicitly
  selected compatible execution profile across all model-based roles. Terra Low is not a V0
  release requirement; it remains a historical calibration reference and optional later
  comparative benchmark.
- **SC-017**: Revised to SC-V0-010. Actual protected inference and the complete supported
  workflow MUST be demonstrated with the selected profile. No stronger coordinator or silent
  substitution is permitted. A specific named model is not required.
- **SC-019**: Revised to SC-V0-012. Historical OpenCode advancement remains mandatory for final
  V0 acceptance, uses the selected profile, and is produced by an ordinary maintenance run on
  an authorized dedicated checkout. It does not block implementation or unrelated ordinary
  maintenance runs.
- **CL03**: Revised as described above. Synthetic, protected-runtime, and historical acceptance
  remain distinct; the historical layer remains non-vacuous.

## 4. Requirements *(mandatory)*

### 4.1 Product Outcome and Scope

- **FR-V0-001**: ForkSync MUST accept an existing accepted fork, its upstream base, a pinned
  target, an approved execution profile, a product contract, behavioral keepers, validation
  commands, and resource limits, and autonomously advance the fork until the target is reached
  or a legitimate HOLD is reported.
- **FR-V0-002**: ForkSync MUST resolve a target specified as a commit SHA, tag, or branch to an
  immutable revision at run start and MUST NOT silently follow a moving target.
- **FR-V0-003**: Ordinary successful maintenance MUST NOT require human confirmation at
  planning, assignment, implementation, validation, review, repair, or checkpoint stages.
  Human intervention MUST be limited to genuine product decisions, missing mandatory
  infrastructure, exhausted bounded recovery, security failures, or explicit publication.
  The operator retains control of model and reasoning-variant selection, budgets, product
  decisions, and explicitly authorized repository mutation. Routine operation MUST NOT require a
  human to prepare prompts, assemble evidence archives, perform Git mutations, or intervene
  between stages.
- **FR-V0-004**: ForkSync MUST NOT silently weaken, reinterpret, defer, or delete an approved
  product requirement, behavioral keeper, mandatory assertion, or security guarantee.
- **FR-V0-005**: ForkSync MUST remain a fork-maintenance tool. It MUST NOT hardcode OpenCode,
  Splash, mlx-dspark, or another maintained project's architecture, and it MUST NOT become a
  general-purpose agent orchestration platform in V0.

### 4.2 Target-First Selection and Two Workload Controls

- **FR-V0-010**: ForkSync MUST start from the requested final target and use the net upstream
  change, surviving/replaced architecture owners, fork features, relevant dependencies,
  conflicts, and keepers to estimate direct adaptation.
- **FR-V0-011**: ForkSync MUST prefer the final target when manageable. If one assignment is
  too large, it MUST first consider coherent decomposition within the same upstream interval.
- **FR-V0-012**: ForkSync MUST evaluate a bounded set of meaningful earlier endpoints when
  evidence justifies it, and MUST NOT require one adaptation per upstream commit, fixed
  commit-count batches, or monotonic difficulty as history advances.
- **FR-V0-013**: ForkSync MAY skip unnecessary intermediate fork checkpoints, but MUST NOT skip
  upstream ancestry. Every accepted advance MUST use genuine rebase and retain the complete
  applicable upstream history.
- **FR-V0-014**: ForkSync MUST keep two independent workload controls: the upstream batch and
  the implementation assignment. Each MUST have simple understandable bounds, outcomes, and
  heuristics.
- **FR-V0-015**: V0 acceptance MUST demonstrate: direct adaptation to a later endpoint avoids
  an unnecessary intermediate adaptation; a transient difficult upstream state does not hide a
  manageable later endpoint; a large interval remains selected when internal assignments make
  it manageable; a materially unmanageable interval can fall back to an earlier coherent
  endpoint; and no keeper or security requirement is sacrificed to increase progress.
- **FR-V0-016**: Endpoint evaluation MUST be bounded and proportionate. No learning algorithm,
  global route optimizer, per-commit model call, or complex scoring system is required.

### 4.3 Trusted Runtime and Ordinary Prompt Delivery

- **FR-V0-020**: ForkSync MUST support ordinary prompt delivery through the existing trusted
  OpenCode runtime using an explicitly selected compatible provider, model, reasoning variant,
  and agent.
- **FR-V0-021**: ForkSync MUST use controlled trusted startup and applicable configuration-source
  isolation. Candidate-controlled configuration MUST NOT expand execution authority.
- **FR-V0-022**: Before dispatch, ForkSync MUST authorize the selected profile, role, agent,
  model, reasoning variant, scope, and permissions. Unauthorized overrides MUST fail closed.
- **FR-V0-023**: Independent review MUST use a fresh read-only session that is not the
  implementation session and cannot edit, invoke shell, or mutate Git.
- **FR-V0-024**: ForkSync MUST durably record session creation and each dispatch attempt,
  establish actual current-turn terminal attribution, verify post-execution identity, and
  never blindly redispatch an attempt whose admission or completion is uncertain.
- **FR-V0-025**: Execution MUST be bounded with interruption and recovery. Hard time, token,
  cost, retry, and total-resource limits MUST terminate or block the run; a limit that cannot
  be measured or conservatively enforced MUST NOT be advertised as enforced.
- **FR-V0-026**: Credentials, provider authentication data and session passwords MUST be excluded
  from model prompts, ordinary configuration snapshots, evidence exports and logs. Authorized
  prompt/transcript artifacts required for attribution MAY be retained privately in the owning
  project state under the existing isolation and retention rules; they MUST NOT be exposed in
  ordinary logs, status output, other projects, or unapproved exports.
- **FR-V0-027**: Unsupported command execution, callbacks, project-controlled configuration
  overrides, plugins, and other unproven mechanisms MUST be denied or explicitly reported
  unsupported. Deferral is not permission to execute them without their protection.
- **FR-V0-028**: Specialized registered-command execution, command argument expansion,
  automatic command overrides, and implementation-focus hook integration are deferred. A
  slash-prefixed ordinary prompt MUST remain an ordinary prompt.
- **FR-V0-029**: Project governance in V0 MUST be a small explicit trusted policy expressed
  through ordinary assignments and approved validations. A project requiring unsupported
  governance automation MUST receive an actionable unsupported/HOLD result; a mandatory
  project procedure MUST NOT be silently skipped.
- **FR-V0-030**: Spec Kit integration MUST be an extension, not a dependency of every
  maintained project.

### 4.4 Deterministic Git and Checkpoints

- **FR-V0-040**: ForkSync MUST require an explicitly authorized checkout and integration
  branch, verified repository identity, clean starting state, an immutable target, an exclusive
  lease, and a real accepted upstream/fork pair before mutation.
- **FR-V0-041**: ForkSync MUST perform genuine rebase-based integration with backup refs,
  journaled mutation boundaries, conflict capture, controller-owned staging/continuation/
  commit, and a committed candidate identity.
- **FR-V0-042**: ForkSync MUST require exact validation and independent acceptance, reconcile
  ref and database checkpoint records, and provide safe rollback and interruption recovery.
- **FR-V0-043**: ForkSync MUST NOT automatically create worktrees, allow coding agents or
  reviewers to mutate Git, change unrelated branches, lose unknown user work, or publish
  automatically.
- **FR-V0-044**: ForkSync MUST NOT fabricate an accepted initial checkpoint. Onboarding MAY use
  the same acceptance path as an ordinary candidate with an explicit initial-state distinction
  and no parent checkpoint.

### 4.5 Simple Assignment, Adaptation, and Acceptance

- **FR-V0-050**: A deterministic assignment MUST contain the exact repository/target or
  candidate/draft identity, authorized scope, relevant available changes and conflicts,
  approved product behavior and keepers, restrictions, validation commands, and acceptance
  requirements.
- **FR-V0-051**: The implementation agent MAY inspect relevant source and choose the engineering
  solution inside the established scope. Additional planning, prepared edits, or independent
  feasibility reasoning MUST be used only when justified by material uncertainty, complexity,
  risk, or observed model limitations.
- **FR-V0-052**: ForkSync MUST retain a record of the actual prompt and execution identity using
  existing artifact and journal facilities. A materially changed premise MUST produce an
  immutable revised assignment record; no separate database entity is required merely because
  a reasoning step has a name.
- **FR-V0-053**: Generalized proposal language, exhaustive structured edit-map validation,
  mandatory first-edit preparation, and a comprehensive assignment-version hierarchy are
  deferred.
- **FR-V0-054**: Acceptance MUST execute approved validation commands through the controller,
  preserve raw outcomes and candidate identity, require meaningful positive and negative keeper
  assertions, independently review semantic change and assertion preservation, permit bounded
  repair, and never accept a candidate solely because the implementing agent reports success.
- **FR-V0-055**: If upstream implements the same behavior, ForkSync MAY retire redundant fork
  code only after equivalent keeper behavior is established.
- **FR-V0-056**: A validation-definition change MUST retain operator authority and independent
  assertion-preserving approval. A candidate MUST NOT silently change its own acceptance rules.
- **FR-V0-057**: Applicability MUST use one simple mechanism based on relevant source,
  dependency, contract, assertion, and environment identity, including deleted files. When
  applicability is uncertain, ForkSync MUST rerun the affected validation rather than invent an
  elaborate proof system.

### 4.6 Basic Measurement and Isolation

- **FR-V0-060**: ForkSync MUST maintain basic outcome records associated with the actual
  execution profile, recording supported provider/model/variant/runtime, upstream interval and
  assignment scope, accepted progress, duration, available token/cost observations, repair
  attempts, human intervention, and a concrete failure category.
- **FR-V0-061**: Unavailable measurements MUST remain unavailable. Simple independent
  batch/assignment adjustments MUST use observed outcomes. Infrastructure failure, invalid
  preparation, or slow first edit alone MUST NOT be treated as insufficient engineering
  capability.
- **FR-V0-062**: Multiple projects MUST remain isolated. Shared global configuration is
  permitted, but project-specific prompts, credentials, evidence, and checkpoints MUST NOT leak
  between projects.
- **FR-V0-063**: V0 MUST NOT require automatic capability transfer, comprehensive
  capability-profile learning, detailed first-edit telemetry, focus diagnostics, a controlled
  calibration replay engine, or automatic cognitive-workflow optimization.
- **FR-V0-064**: V0 MUST NOT require comparative superiority over an elaborate baseline to ship.
  It MUST record enough real operational data to evaluate whether later extensions are
  worthwhile.

### 4.7 One Maintenance Loop, CLI, and Recovery

- **FR-V0-070**: ForkSync MUST implement one controller-owned maintenance loop: authorize and
  onboard, pin target, select a coherent endpoint, rebase, adapt if needed, validate,
  independently review, repair or accept, and repeat until the target or a legitimate HOLD.
- **FR-V0-071**: Durable states and transaction boundaries MUST exist where interruption,
  uncertain external effects, authority, or recovery require them. ForkSync MUST NOT encode
  every reasoning action as an independent durable state or build a general workflow engine.
- **FR-V0-072**: The CLI and recovery path MUST remain usable. Project-local configuration MUST
  cover contract location, validations, runtime, and the selected profile. Mutation authority
  MUST be alias-safe across project paths.

### 4.8 Validation Practice and Testing

- **FR-V0-080**: This documentation revision MUST NOT change accepted S00/S01 code or tests.
  Later authorized implementation MAY extend existing owners when necessary for active V0
  behavior, preserving meaningful regression assertions and revalidating affected guarantees.
  Do not undertake unrelated refactoring.
- **FR-V0-081**: New development gates MUST NOT create another slice-specific evidence framework
  patterned after the S01 evidence runner. A small reusable runner MAY be used where repetition
  warrants it. For `unittest` suites, structured `TestLoader`/`TestResult` observations MUST be
  preferred over parsing text output. Gates MUST record the actual selected/executed tests,
  results, source identities, and required real integration observations.
- **FR-V0-082**: Validation of arbitrary maintained projects MUST use the approved argv, working
  directory, exit code, raw output, and applicable validation policy. A universal
  test-framework output interpreter MUST NOT be built.
- **FR-V0-083**: Meaningful invariants SHOULD be combined into integration scenarios. There MUST
  NOT be a test-module-per-feature policy, a target test count, nested reruns of the same gate,
  or a mandatory test for each newly named abstraction.
- **FR-V0-084**: Decisive existing security, Git recovery, keeper, authorization, and
  evidence-integrity obligations MUST be preserved. An omitted test MUST have a legitimate
  applicability or consolidation rationale; mandatory behavioral coverage MUST NOT be silently
  removed.

### 4.9 V0 Acceptance and Historical Demonstration

- **FR-V0-090**: Active V0 acceptance MUST use SC-V0-001 through SC-V0-013 and MUST retain
  autonomous synthetic progress, genuine protected inference, keeper preservation, exact
  checkpoint/evidence attribution, safe recovery, supported-path security, target-first
  selection with independent workload scales, actionable HOLD/status, project isolation, and
  real historical OpenCode advancement.
- **FR-V0-091**: The V0 actual-runtime and historical demonstrations MUST use an explicitly
  operator-selected compatible execution profile consistently across model-based roles. The
  complete workflow MUST operate without a stronger coordinator, and optional role-specific
  assignments MAY be configured explicitly without silent escalation. Terra Low MUST NOT be a V0
  release requirement. It remains a previous calibration reference and a potential later
  comparative benchmark.
- **FR-V0-092**: Historical validation MUST be an ordinary ForkSync maintenance run against an
  authorized dedicated checkout and a pinned nontrivial historical interval. A separate
  historical replay engine MUST NOT be implemented merely to run the product.
- **FR-V0-093**: The historical starting state MUST be actually accepted, the applicable
  contract/keepers approved, and the resulting advance independently accepted. A synthetic pass
  or documentation-only transition is insufficient.
- **FR-V0-094**: SC-V0-012 MUST remain mandatory for final V0 acceptance. It MUST NOT block
  implementation or unrelated ordinary maintenance runs.
- **FR-V0-095**: Extended benchmark metrics, capability transfer, focus work, registered-command
  demonstrations, and elaborate preparation experiments are deferred. ForkSync MUST NOT claim
  their completion.
- **FR-V0-096**: ForkSync MUST NOT manufacture evidence, conceal unsuccessful execution, or claim
  unproven autonomy, historical success, or security guarantees. Missing mandatory evidence
  MUST remain explicitly unproven.

## 5. Key Entities *(include if feature involves data)*

- **Project**: A maintained repository with a stable identity independent of its path,
  repository fingerprint, upstream, approved configuration, and durable operational history.
- **Run**: One maintenance invocation for a project and pinned target, with status, phase,
  attempts, findings, outcomes, and resulting checkpoints.
- **Upstream Batch**: A coherent consecutive upstream interval selected for integration before
  the next accepted checkpoint. It may contain several implementation assignments.
- **Accepted Checkpoint**: A recoverable repository state bound to exact upstream/fork/tree
  identities, the applicable approved contract, execution profile, validation evidence, and
  independent review evidence.
- **Candidate**: A committed, reproducible source state proposed for acceptance.
- **Draft State**: A controller-captured rebase/conflict state used when no final candidate tree
  exists.
- **Assignment**: The authorized scope and target for one implementation execution, including
  relevant changes/conflicts, keepers, restrictions, validations, and acceptance requirements.
  A revised assignment is a new immutable record; a simple revision field is sufficient.
- **Execution Profile**: The configured runtime, provider, model, reasoning variant, agent, and
  related settings selected by the operator for a run.
- **Evidence Record**: Reproducible source or observation with identity, provenance,
  applicability, and observed/estimated/unexecuted status.
- **Validation Record**: The approved argv, working directory, exit code, raw output, source
  identity, and result used to evaluate a candidate.
- **Review and Finding**: A fresh read-only review result and a concrete unresolved defect,
  contradiction, regression, or missing evidence with a closure criterion.
- **HOLD Record**: A scoped blocked state with findings, affected requirements, evidence, and
  closure criteria.
- **Operation Journal Entry**: A durable record of intended, started, completed, failed, or
  ambiguous external operations, including Git mutations, session creation, and dispatch.
- **Maintenance Outcome**: A basic observed outcome tied to the actual execution profile,
  selected interval/assignment, accepted progress, duration, available tokens/cost, repairs,
  human intervention, and failure category.
- **Product Contract and Behavioral Keeper**: The human-approved behavior and mandatory
  positive/negative assertions for a project.

Deferred entities and mechanisms: capability profiles and transfer, detailed execution
diagnostics, calibration replay records, proposal schemas, assignment-turn hierarchies, and
implementation-focus profiles are not required by V0. Existing S00/S01 physical tables and
interfaces are retained even where a field is not used by the V0 path.

## 6. Success Criteria *(mandatory)*

- **SC-V0-001**: On a representative synthetic upstream history, ForkSync advances at least one
  accepted checkpoint from a known accepted fork state to a pinned target with zero routine
  human confirmations during planning, assignment, implementation, review, repair, or
  acceptance. Human interventions are limited to the allowed escalation categories.
- **SC-V0-002**: Every accepted checkpoint passes 100% of applicable behavioral keepers,
  mandatory positive assertions, and mandatory negative assertions, with no weakened,
  deleted, or semantically reduced coverage.
- **SC-V0-003**: Every accepted checkpoint identifies the exact upstream base, fork source,
  candidate tree, applicable product contract, execution profile, validation evidence, and
  independent review evidence in a form that can be independently reproduced.
- **SC-V0-004**: Fault-injection tests show zero blind redispatches of requests with uncertain
  admission or completion, and interrupted Git operations recover to a known state with zero
  lost accepted checkpoints and zero mutations to unrelated branches.
- **SC-V0-005**: A target-first fixture demonstrates that direct adaptation to a later endpoint
  avoids an unnecessary intermediate adaptation while retaining complete upstream ancestry.
- **SC-V0-006**: A fixture demonstrates that a transient difficult upstream state does not hide
  a manageable later endpoint.
- **SC-V0-007**: A fixture demonstrates that a large interval remains selected when coherent
  internal assignments make it manageable.
- **SC-V0-008**: A fixture demonstrates that a materially unmanageable interval falls back to
  an earlier coherent endpoint or justified decomposition.
- **SC-V0-009**: No keeper, product invariant, or security requirement is sacrificed to
  increase progress in any target-first fixture or accepted run.
- **SC-V0-010**: Supported-path security controls reject before dispatch unauthorized runtime,
  configuration, profile, model, variant, agent, permission, or candidate override; actual
  protected inference is demonstrated with the operator-selected execution profile across all
  model-based roles; post-execution identity is verified; no silent substitution or stronger
  coordinator is required.
- **SC-V0-011**: 100% of tested blocked runs produce an actionable status report identifying the
  exact stage, unresolved obligation, initial-acceptance state, and next permitted recovery
  action. Multi-project tests demonstrate isolation, alias-safe leases, and no cross-project
  leakage.
- **SC-V0-012**: Historical OpenCode validation, using an accepted starting state, approved
  contract/keepers, a pinned nontrivial interval, and an explicitly authorized dedicated
  checkout, produces at least one independently accepted architecture-affecting advance through
  the ordinary maintenance path and the selected execution profile. Documentation-only
  transitions, generated plans, successful invocations, unaccepted candidates, and synthetic
  results do not satisfy it. If mandatory inputs are unavailable, it remains HOLD; it is not a
  prerequisite for implementation.
- **SC-V0-013**: The delivered tool provides a working CLI, documented configuration,
  reproducible automated integration tests, recovery behavior, and actual end-to-end acceptance
  evidence. Every reported success is traceable to reproducible evidence, and every missing
  mandatory obligation is reported as unproven.

## 7. Assumptions

- Each maintained project has, or receives through explicit onboarding, a human-approved product
  contract, behavioral keepers, and validation definitions. The absence of an approved contract
  blocks autonomous invention of product requirements.
- The approved OpenCode runtime is available, and the operator can select a compatible
  provider/model/variant/agent. The current local development fixture is:
  provider `splashNext`, package `aisdk:@ai-sdk/openai-compatible`, base URL
  `http://127.0.0.1:8002/v1`, registration model `qwen38-next-256k`, provider model
  `ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M`, variant `xhigh`. This is a
  configurable fixture, never a product default or hardcoded core requirement.
- The local loopback route must be explicitly authorized and verified before use. Successful
  local inference does not establish remote HTTPS provider-route trust. Remote routes remain
  unsupported in V0 until their pre-dispatch and route-trust obligations are implemented and
  proven. Process-local bundled-CA requirements remain in force; no broader network-security
  claim follows from a successful local run.
- The initial development and operating environment is macOS with Python 3.15.x and Git
  available. Cross-platform support is not a V0 success criterion.
- Real maintenance uses an explicitly authorized dedicated checkout and integration branch.
  Synthetic Git fixtures are used for development, regression, and destructive failure testing.
- Provider credentials and network access are supplied to the approved runtime, not to
  ForkSync. Credentials are never inspected, logged, or copied into evidence.
- The same selected model may serve all model-based roles. Optional role-specific assignments
  may be configured explicitly but are not required.
- The historical OpenCode migration is representative benchmark context. The precise interval,
  keeper set, and starting checkpoint are frozen from verified Git evidence before the run.
  The approximately 852-commit range is an extended benchmark, not an automatic endpoint.
- A runtime that cannot safely isolate the supported profile fails closed for the affected mode.
- Unsupported mechanisms are reported as unsupported/HOLD rather than silently executed or
  silently skipped.

## 8. Planning Inputs and Preliminary Evidence (Non-Binding)

This section distinguishes established development evidence from unresolved technical
obligations. It is not a binding product requirement and does not claim completed verification.

### 8.1 Established evidence

- The S00 foundation and S01 non-inference runtime compatibility were independently accepted
  under Constitution 1.0.0. Their implementation, tests, evidence, and task markers are
  preserved.
- Available patched OpenCode V2 executable (development fixture):
  `/Users/do/.local/state/forksync/s01-runtime/installations/pinned/bin/opencode`,
  version `0.0.0-dev-202612022312`,
  SHA-256 `78eaa3c0f41a2abbe11614b3787cbaacdc099670fe9dd7c9f2a8fc5afc57ea58`.
- Authenticated loopback startup with `--tls-ca-mode=bundled`, a fresh server password, and
  `/api/info` reporting the expected PID/version/`tlsCaMode` was observed in S01.
- S01 established controlled launch, registration/closure identity, readiness distinctions,
  bounded non-inference discovery, and non-inference API compatibility. It did not dispatch a
  prompt or command and did not claim protected inference.
- Source inspection established the ordinary prompt endpoint and session/message/export
  observation endpoints. HTTP success is not terminal execution evidence.

### 8.2 Unresolved obligations

- First actual protected inference through the selected local profile.
- Provider authentication under the isolated trusted configuration without credential leakage.
- Full applicable configuration-source isolation and pre-dispatch authorization for the
  supported ordinary prompt path.
- Current-turn terminal attribution and ambiguous-dispatch reconciliation with real sessions.
- Post-execution identity verification against the selected profile.
- Real project onboarding and initial checkpoint acceptance.
- Genuine historical interval freeze, contract/keeper activation, authorized dedicated
  checkout, and historical acceptance.
- Exact effects of unsupported mechanisms (registered commands, callbacks, plugins, focus) must
  be denied or reported unsupported; they are not silently assumed harmless.

These obligations remain unproven until executable evidence establishes them.

### 8.3 Deferred scope

- Registered command execution, command argument expansion, command-specific agent/model
  overrides, callbacks, and implementation-focus hooks.
- General proposal schemas, exhaustive edit-map validation, mandatory first-edit preparation,
  and comprehensive assignment-version hierarchies.
- Capability-profile learning, calibration transfer, controlled replay, focus diagnostics,
  detailed first-edit telemetry, and automatic cognitive-workflow optimization.
- Project move, calibration transfer, extended benchmark metrics, and general governance
  automation.
- Remote provider routes and any broader network-security claim.
- Automatic worktree creation, agent Git mutation, and automatic publication.

Deferred items are outside the authorized V0 product scope. They are not implemented,
accepted, or waived failures.

## 9. Original Contract Traceability (Compact)

The original FR-001–FR-240, SC-001–SC-020, and CL01–CL06 were accepted under Constitution 1.0.0.
This table records their V0 disposition by contiguous group. The authoritative detailed
disposition, including every task ID, is in
[v0-scope-revision.md](v0-scope-revision.md).

### 9.1 Functional requirements

| Original group | V0 disposition |
| --- | --- |
| FR-001–FR-018 | Retained and simplified as FR-V0-001–FR-V0-005, FR-V0-010–FR-V0-016, FR-V0-040–FR-V0-044. |
| FR-019–FR-038 | Target-first selection and two workload controls retained as FR-V0-010–FR-V0-016. Simple outcomes retained as FR-V0-060–FR-V0-064. Same-model/no-stronger-coordinator retained in FR-V0-091/SC-V0-010. Calibration, transfer, and named-model reference requirements deferred or superseded. |
| FR-039–FR-057 | Simplified into FR-V0-050–FR-V0-052, FR-V0-057, FR-V0-081. Mandatory separate planning and exhaustive evidence preparation removed. |
| FR-058–FR-078 | Superseded by FR-V0-050–FR-V0-055. Mandatory self-contained prepared prompt, complete edit map, and prepared first edit are no longer unconditional. |
| FR-079–FR-095 | Focus and detailed diagnostics deferred. Shell/command safety retained as FR-V0-027–FR-V0-028; basic outcomes as FR-V0-060. |
| FR-096–FR-107 | Retained and simplified as FR-V0-004, FR-V0-044, FR-V0-054–FR-V0-056. |
| FR-108–FR-127 | Retained as FR-V0-020–FR-V0-029 and the Git/checkpoint controls. Remote route breadth is deferred and explicitly unsupported. |
| FR-128–FR-145 | Registered commands, command expansion, and Spec Kit gate machinery deferred or simplified. Ordinary prompts and trusted governance policy retained as FR-V0-027–FR-V0-030. |
| FR-146–FR-155 | Retained as FR-V0-024 and FR-V0-042. |
| FR-156–FR-174 | Retained as FR-V0-040–FR-V0-044. |
| FR-175–FR-194 | Retained and simplified as FR-V0-054–FR-V0-057 and FR-V0-080–FR-V0-084. |
| FR-195–FR-211 | Simplified as FR-V0-062, FR-V0-070–FR-V0-072. Project move and capability transfer deferred. |
| FR-212–FR-224 | Retained and simplified as FR-V0-070–FR-V0-072, FR-V0-080–FR-V0-084, FR-V0-096. |
| FR-225–FR-232 | Simplified as FR-V0-090–FR-V0-094. Extended benchmark metrics deferred. |
| FR-233–FR-239 | Explicitly revised: selected profile replaces Terra Low (FR-V0-091); historical obligations retained as FR-V0-090–FR-V0-094; broad claims remain prohibited (FR-V0-096). |
| FR-240 | Retained as FR-V0-005. |

### 9.2 Success criteria

| Original | V0 disposition |
| --- | --- |
| SC-001, SC-003 | Retained as SC-V0-001. |
| SC-002 | Retained as SC-V0-002. |
| SC-004 | Retained as SC-V0-003. |
| SC-005, SC-006 | Retained as SC-V0-004. |
| SC-007 | Retained and revised as SC-V0-010. |
| SC-008 | Deferred; V0 uses basic outcome records (FR-V0-060–FR-V0-064) without a replay engine or comparative-superiority claim. |
| SC-009 | Simplified as SC-V0-011. |
| SC-010 | Folded into SC-V0-012 reporting; extended metrics deferred. |
| SC-011 | Superseded: mandatory prepared first edit removed by FR-V0-050–FR-V0-053. |
| SC-012 | Deferred with focus work. |
| SC-013 | Simplified by FR-V0-057. |
| SC-014 | Deferred with registered command execution. |
| SC-015 | Simplified into the deterministic mechanical-operation allowance in FR-V0-051. |
| SC-016 | Retained as part of SC-V0-011. |
| SC-017 | Revised to SC-V0-010. Selected profile replaces Terra Low. |
| SC-018 | Retained as part of SC-V0-013. |
| SC-019 | Revised to SC-V0-012. Still mandatory for final V0; uses an ordinary run and selected profile. |
| SC-020 | Retained as SC-V0-013. |

### 9.3 Clarifications

See section 3.2. CL01 simplified, CL02 superseded for V0, CL03 revised, CL04–CL05 retained,
CL06 superseded by the simple assignment default.
