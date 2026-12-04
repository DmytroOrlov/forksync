# Feature Specification: ForkSync v0.1 — Autonomous Fork Maintenance

**Feature directory**: `specs/001-autonomous-fork-maintenance`

**Created**: 2026-12-04

**Revised**: 2026-12-04 (R01–R15 targeted correction).

**Approved**: 2026-12-04 by the operator; Tasks generation authorized.

**Status**: **Approved v0.1 product contract.** This document does not by itself authorize
implementation, Analyze, inference, Git mutation, or historical acceptance; those remain subject
to the applicable governance gates.

**Governing Constitution**: `.specify/memory/constitution.md` v2.0.0, retained without
amendment. No genuine contradiction with the v0.1 design was identified.

**Supersedes**: The V0 specification and associated planning artifacts, archived at
[`design-history/pre-v01-2026-12-04/README.md`](../../design-history/pre-v01-2026-12-04/README.md).
V0 documents are historical, not active v0.1 obligations.

**Historical provenance**: S00 (T001–T013) and S01 (T046–T050) were independently accepted under
Constitution 1.0.0. Their code, tests, evidence, task markers, and acceptance records remain
valid under that version. The V0 proof of concept remains historical engineering evidence; its
database is not a v0.1 migration input.

**Input**: Operator assignment of 2026-12-04: deliver a small, readable autonomous
fork-maintenance controller that advances an accepted fork to a pinned upstream target while
preserving approved customizations, using one configured non-frontier model across planning,
implementation, and independent review.

## 1. Product Purpose and Scope

ForkSync v0.1 is a small deterministic controller for autonomous fork maintenance. An operator
supplies a maintained project and its approved inputs. ForkSync advances the accepted fork to a
pinned target, preserves approved customizations, obtains controller-run validation and fresh
independent review, and accepts only an exact final-shaped candidate commit. When it cannot
establish a safe next step, it reports an actionable HOLD.

It is not a general agent-orchestration platform, calibration system, model-provider platform,
generalized sandbox, or historical fork-archaeology system. Infrastructure exists only where it
serves an actual maintenance run.

The first priority is one actual useful maintenance run, not infrastructure completeness. The
first release criterion is an independently accepted, nontrivial, architecture-affecting
historical advance using one approved non-frontier model across planning, implementation, and
review. The verified 63-commit target in section 7 is an operator-selected first-acceptance
fixture, not the product's endpoint-selection algorithm. v0.1 MUST independently select
meaningful endpoints for arbitrary operator-supplied accepted pairs and pinned targets. The first
historical fixture demonstrates useful real maintenance and reports the exact reached upstream,
distinguishing target reached from partial advancement or HOLD. The full 852-commit interval is a
subsequent measured ordinary run with its ultimate target supplied and no operator-prescribed
intermediate endpoint; it must not delay the first usable product.

**Supported scope**: Python standard library, Git, SQLite, and OpenCode V2; one active controller
and one explicitly authorized checkout per run; a temporary integration branch in the existing
checkout; trusted local engineering repositories and approved validation entry points; one
operator-provisioned native OpenCode profile; one small SQLite database plus Git objects and
references. Git and OpenCode V2 are binding v0.1 integration and security boundaries, not
provisional implementation preferences.

**Trust boundary**: v0.1 makes no containment claim against malicious upstream code or malicious
dependencies and does not implement an OS sandbox. Repository content, upstream changes, model
output, and candidate-controlled configuration are treated as potentially untrusted input, but
application-level role permissions are not operating-system isolation. Missing trust or
authority facts fail closed or produce HOLD.

## 2. User Scenarios & Testing *(mandatory)*

### User Story 1 - Autonomous Target-First Advance and Historical Acceptance (Priority: P1)

An operator registers the accepted pair, authorized checkout, pinned target, native OpenCode
profile, Contract/Keepers/Seams, validation entry points, and limits. ForkSync assesses the pinned
final target first, may adapt directly or select an earlier coherent endpoint with a concrete
rationale, adapts the fork, validates the exact final candidate, obtains fresh independent review,
and promotes an accepted checkpoint. The verified 63-commit target is only the first acceptance
fixture; it does not define the endpoint-selection algorithm.

**Why this priority**: A real historical advance proves that approved behavior is preserved while
the fork moves forward, and autonomous endpoint selection is the product behavior that must work
for arbitrary accepted pairs and pinned targets. It is the first release criterion.

**Independent Test**: Run the ordinary path on the verified pair and 63-commit target, and run the
target-first synthetic histories. Verify draft evidence, exact final candidate, keeper
preservation, controller validation, independent review, accepted checkpoint identity, exact
reached upstream, endpoint decisions, and an unchanged original fork branch.

**Acceptance Scenarios**:

1. **Given** the verified pair, pinned target, approved profile, and authorized checkout,
   **When** maintenance runs, **Then** it produces an independently accepted,
   architecture-affecting advance using the same non-frontier model across all roles, records the
   exact reached upstream, and distinguishes target reached from partial advancement or HOLD.
2. **Given** a target that moves after pinning, **When** the run continues, **Then** it stays on
   the revision resolved at run start.
3. **Given** a mechanically clean tree with a semantic regression, **When** validation and review
   run, **Then** the candidate is not accepted until behavior is restored and the exact
   replacement candidate is reviewed.
4. **Given** a final target whose direct adaptation is manageable, **When** ForkSync assesses it,
   **Then** it does not insert an unnecessary intermediate adaptation.
5. **Given** a transient difficult architecture followed by a manageable later endpoint, **When**
   ForkSync assesses the final target, **Then** the transient state does not hide the later
   endpoint.
6. **Given** genuine interval-level infeasibility, **When** an earlier coherent endpoint is
   justified, **Then** ForkSync selects and mechanically verifies that endpoint, preserves the
   abandoned attempt, and renews accepted progress toward the original pin.
7. **Given** an oversized assignment within a manageable interval, **When** ForkSync plans,
   **Then** it decomposes within the same endpoint rather than selecting an earlier endpoint
   solely to reduce conflicts.
8. **Given** a synthetic history that forces actual fallback, **When** the run continues, **Then**
   an accepted advance follows from the earlier endpoint; a model recommendation alone is
   insufficient.

### User Story 2 - Trusted Native OpenCode Execution (Priority: P1)

ForkSync starts the independently installed executable and native pipe-owned server, reads the
JSON ready URL, verifies literal loopback, authenticates the HTTP API, verifies the owned process,
and dispatches ordinary prompts with deterministic role-tool authority and exact current-turn
attribution.

**Why this priority**: A controller is unsafe if it reconstructs provider behavior, leaks
credentials, mistakes an earlier turn for the current result, or cannot enforce a read-only
reviewer boundary.

**Independent Test**: Start the actual executable with private configuration and state. Verify
authenticated `/api/info`, PID match, bundled CA mode, unauthenticated rejection, and clean stdin
close. Exercise role-tool controls, same-session continuation, prior-turn attribution, model
mismatch, interruption, and restart reconciliation. No blind replay is allowed.

**Acceptance Scenarios**:

1. **Given** an approved native profile, **When** a protected implementation prompt runs,
   **Then** OpenCode performs inference through its own provider and credential ownership, and
   ForkSync records only the selected native identity and observed turn.
2. **Given** a planner or reviewer session, **When** it attempts an edit, Git mutation, shell
   execution, delegation, external access, or trusted-state change, **Then** runtime authority
   denies the action or the mode fails closed before dispatch.
3. **Given** an interrupted or ambiguous dispatch, **When** the controller resumes, **Then** it
   reconciles durable state and never blindly resends a request that may have executed.

### User Story 3 - Net-Delta Git and Behavior Preservation (Priority: P1)

The controller owns every Git mutation. It prepares exactly one net-delta draft with the
authorized `merge-tree` command, preserves conflict evidence, creates a provisional draft commit,
uses a temporary integration branch, retains objects through references, and creates the
final-shaped candidate before final validation and review. It preserves keeper semantics through
controller validation and independent review.

**Why this priority**: Lost, replayed, or unowned Git operations can corrupt accepted state or
destroy user work. Conflict evidence and keeper preservation are how the product keeps approved
behavior.

**Independent Test**: Use disposable repositories and the verified pair. Verify the exact
`merge-tree` invocation and exit interpretation, stage evidence, provisional parent, temporary
branch activation, pending-effect recovery, promotion compare-and-swap, keeper relocation, and
rejection of weakened coverage.

**Acceptance Scenarios**:

1. **Given** the accepted pair and selected endpoint, **When** draft preparation runs, **Then**
   exactly the authorized `merge-tree` command is used, with exit 0 as clean, exit 1 as
   conflicted, and any other exit as failure.
2. **Given** a conflicted result, **When** evidence is persisted, **Then** the result tree, exact
   `(path, mode, stage, object ID)` records, absent sides, typed messages, and related paths are
   preserved with stage 1 = accepted upstream, stage 2 = selected upstream, and stage 3 = accepted
   fork.
3. **Given** no unmerged index entries but an unresolved conflict obligation, **When** acceptance
   is evaluated, **Then** the candidate is not accepted.
4. **Given** a keeper relocated under an already approved entry point, **When** validation is
   evaluated, **Then** the keeper ID, old/new assertion mapping, and decisive positive and
   negative observations are recorded and the obligation is not weakened.

### User Story 4 - Operator Control and Actionable HOLD (Priority: P2)

An operator uses a small CLI to onboard, pin a target, run, inspect status, interrupt, resume, and
recover. Status identifies the exact stage, pending effect, obligation, candidate or draft
identity, budget state, and next permitted recovery action without database inspection.

**Why this priority**: A single understandable loop and actionable status make the product
operable without a general workflow engine.

**Independent Test**: Onboard a project, pin a target, run, interrupt during a model turn and a
Git effect, resume, force budget exhaustion, and inspect status. Verify alias-safe locking, one
active checkout, no cross-project leakage, and a HOLD not based on commit, file, or conflict count
alone.

**Acceptance Scenarios**:

1. **Given** a blocked or ambiguous run, **When** status is requested, **Then** it reports the
   exact stage, pending effect, obligation, budget state, and next permitted recovery action.
2. **Given** two paths resolving to one repository, **When** concurrent mutation is attempted,
   **Then** the second operation is prevented by the canonical lock.
3. **Given** infrastructure failure or inefficient model behavior, **When** the run is diagnosed,
   **Then** it is not described as architectural overload and the upstream interval is not
   silently reduced.

### Edge Cases

- The target moves after pinning.
- `merge-tree` exits 0 but the tree semantically regresses approved behavior.
- A draft contains conflict markers, binary choices, unfinished code, or a non-compiling state.
- Git has no unmerged entries but a conflict obligation has no verified disposition.
- A stage object is unreachable from retained trees, or a rename makes its historical path differ.
- The mechanical draft omits paths that still require adaptation (the 36 `packages/` paths
  observed in the full 852-commit interval).
- The final target replaces an architecture owner, or a transient difficult endpoint hides a
  manageable later one.
- A model proposes an earlier endpoint without a concrete rationale, with invalid ancestry, or
  repeatedly proposes the same endpoint.
- An oversized assignment is mistaken for an unsuitable upstream interval.
- A new endpoint draft is prepared from an unaccepted draft instead of the latest accepted pair.
- Endpoint changes reset the overall run budget or discard retained provisional work.
- A timeout or interrupt acknowledgement is mistaken for prompt failure or quiescence.
- An earlier assistant turn looks like the current turn's terminal result.
- Pre-dispatch authority is omitted because current-turn identity happens to match.
- A runtime falls back to an unauthorized model, title model, or compaction model.
- A reviewer can edit, invoke shell, mutate Git, or reach external resources despite policy.
- Branch activation or promotion is interrupted after a ref changed.
- An earlier writer or relevant validation process remains active or its effects are uncertain.
- The original fork branch has unknown user work or is not the accepted branch.
- A supplied starting pair, hash, ref, or model PASS is mistaken for an accepted checkpoint.
- A keeper is relocated, renamed, deleted, or replaced with weaker coverage.
- A verified keeper relocation or Seams update is unnecessarily blocked as a product decision.
- A validation entry point expands authority or is unavailable.
- The PoC database is present but is not a migration input.
- Feature-commit consolidation is requested after acceptance.

## 3. Requirements *(mandatory)*

### 3.1 Product Outcome and Supported Scope

- **FR-V01-001**: ForkSync MUST accept the approved project inputs and autonomously advance an
  accepted fork to the pinned target, preserving approved behavior, until an accepted checkpoint
  reaches the target or an actionable HOLD is established. Ordinary success MUST NOT require
  routine human confirmation at assignment, implementation, validation, review, repair, or
  acceptance.
- **FR-V01-002**: The same configured non-frontier model MUST suffice for planning,
  implementation, and independent review. ForkSync MUST NOT require a stronger coordinator or
  silently substitute an unauthorized model, agent, variant, or provider.
- **FR-V01-003**: The first priority MUST be an actual useful run, not infrastructure
  completeness. v0.1 MUST support one project, one pinned target, one authorized checkout, and
  one active controller per run, with a usable CLI for onboarding, pinning, run, status,
  interrupt, resume, and recovery.
- **FR-V01-004**: ForkSync MUST preserve current accepted behavior, not development history.
  Ordinary maintenance MUST use the latest accepted fork and relevant target sources; earlier
  fork versions are not mandatory inputs.
- **FR-V01-005**: Integration MUST use a temporary integration branch in the existing authorized
  checkout. The original fork branch MUST remain unchanged. v0.1 MUST NOT create automatic
  worktrees, automatically push or publish, claim containment against malicious upstream code or
  dependencies, or implement an OS sandbox. It operates on trusted local repositories and
  explicitly approved validation entry points; unknown trust states fail closed or HOLD.

### 3.2 Project Inputs and Maintained Knowledge

- **FR-V01-010**: ForkSync MUST accept the latest accepted upstream/fork pair, pinned target,
  authorized checkout, native OpenCode profile, selected provider/model/variant, approved
  validation entry points, and resource limits. A supplied starting pair is accepted only after
  the initial-checkpoint obligations below are verified.
- **FR-V01-011**: ForkSync MUST use three project documents: **Contract** (stable behavioral
  obligations; only the operator approves changes), **Keepers** (failure mechanisms, dangerous
  simplifications, and decisive positive/negative assertions), and **Seams** (current
  architectural owners and integration points).
- **FR-V01-012**: Keepers MUST be extended with independently verified engineering experience;
  Seams MUST be updated with accepted adaptations. Verified keeper relocation, equivalent
  assertion migration, a changed test selector under existing execution authority, a new
  independently verified keeper, and a Seams update MUST NOT require routine human approval.
  Changes to approved behavior, weakening or removal of mandatory obligations, genuine product
  contradictions, or expanded execution authority require explicit human authorization. Keepers
  and Seams MUST NOT silently redefine the Contract or weaken existing obligations. v0.1 MUST NOT
  require a semantic source analyzer, historical-document census, automated knowledge-extraction
  framework, or generalized feature registry.
- **FR-V01-013**: Onboarding MUST verify an imported starting upstream/fork pair, applicable
  approved behavioral obligations, exact source identity, and independent acceptance evidence.
  Applicable prior evidence MAY be reused where established; otherwise missing validation and
  fresh independent review MUST use the normal acceptance mechanism. A user-supplied pair, Git
  hash, ref, or model PASS alone MUST NOT establish an accepted checkpoint. No separate onboarding
  subsystem is required.

### 3.3 Git Net-Delta Integration and Accepted State

- **FR-V01-020**: ForkSync MUST replace genuine-rebase semantics, including superseded
  FR-V0-013 and FR-V0-041, with net-delta semantics. Draft preparation MUST use exactly one
  mechanism:

  ```sh
  git merge-tree --write-tree --messages -z \
    --merge-base="$ACCEPTED_UPSTREAM" \
    "$SELECTED_ENDPOINT" "$ACCEPTED_FORK"
  ```

  Exit 0 MUST mean a clean merge result, exit 1 a conflicted result, and any other exit a failure.
  No alternate rebase, cherry-pick, patch application, or second draft mechanism may silently
  substitute.
- **FR-V01-021**: ForkSync MUST preserve the result tree, exact conflict stage tuples
  `(path, mode, stage, object ID)`, absent sides, typed conflict messages, and related paths.
  Stage 1 MUST represent accepted upstream, stage 2 selected upstream, and stage 3 accepted fork.
  Stage object identity MUST NOT be required to match the same path across renames.
- **FR-V01-022**: ForkSync MUST create the initial provisional draft commit with `git commit-tree`,
  using the result tree and selected endpoint as sole parent, and MUST persist expected identities
  before activating the temporary branch. Subsequent provisional slice commits MAY form a chain.
  The provisional tree MAY contain conflict markers, provisional binary choices, unfinished code,
  and non-compiling intermediate states.
- **FR-V01-023**: The absence of Git unmerged index entries MUST NOT establish semantic conflict
  resolution. ForkSync MUST preserve explicit conflict obligations until each disposition is
  verified with evidence.
- **FR-V01-024**: ForkSync MUST retain source and draft objects through Git references and retain
  additional stage objects explicitly when they are not reachable from retained trees. It MUST
  NOT duplicate all source content in SQLite. All Git mutations MUST be controller-owned; agents
  and reviewers MUST NOT stage, commit, rebase, reset, checkout, switch branches, create
  worktrees, or mutate references.
- **FR-V01-025**: After adaptation, ForkSync MUST create the final-shaped net-delta candidate
  commit with the selected endpoint as sole parent BEFORE final validation and independent review,
  independent of any provisional slice chain. It MUST accept exactly that commit and MUST NOT
  replace it after acceptance merely because another commit has the same tree. Feature-commit
  consolidation is deferred; if later enabled, it MUST preserve the exact accepted tree and MUST
  NOT invalidate or destroy the accepted functional result.
- **FR-V01-026**: Promotion MUST use an accepted-ref compare-and-swap followed by SQLite
  completion. The accepted checkpoint MUST bind the exact upstream/fork pair, selected endpoint,
  final candidate commit and tree, project authority, frozen Contract/Keepers/Seams identities,
  execution profile, validation evidence, and independent review evidence. On restart, ForkSync
  MUST reconcile the original pending promotion; an unexpected ref identity MUST produce HOLD.
- **FR-V01-027**: The approved Contract, keeper obligations, validation authority, and profile
  identities MUST be frozen independently of the mutable migration candidate. A candidate MUST NOT
  weaken its own acceptance rules. Verified Keepers/Seams updates MUST be promoted with the
  accepted checkpoint.

### 3.4 Target-First Execution and Workload Control

- **FR-V01-030**: The controller MUST implement the maintenance flow below, readable from top to
  bottom; names and steps are illustrative and need not each become an abstraction.

  ```text
  maintain:
      acquire repository lock
      reconcile pending effect or HOLD
      onboard or load an accepted checkpoint
      pin final target

      while checkpoint.upstream != target:
          endpoint = target

          while endpoint budget remains:
              prepare draft from latest accepted pair to endpoint
              assess adaptation and determine coherent assignments

              if evidence justifies an earlier endpoint:
                  preserve current attempt
                  choose and verify earlier endpoint
                  continue endpoint loop

              execute bounded adaptation and repair loop:
                  persist intent
                  execute and attribute current turn
                  reconcile ambiguity or HOLD
                  save attributable provisional work
                  execute applicable closure checks
                  return feedback to the implementation session
                  perform optional slice review
                  record verified progress

                  when assignments are complete:
                      create final-shaped candidate
                      run final validation and fresh independent review

                      if accepted:
                          exit adaptation loop with exact candidate

                      if actionable findings and budget remains:
                          create repair assignment
                          continue adaptation loop

                      otherwise:
                          return bounded failure or HOLD

              if accepted:
                  promote exact candidate
                  update checkpoint
                  break endpoint loop

              if evidence establishes interval-level overload:
                  preserve current attempt
                  choose and verify earlier endpoint
                  continue endpoint loop

              otherwise:
                  HOLD

          if endpoint budget exhausted:
              HOLD

      return accepted ref, reached upstream, pinned target and evidence
  ```
- **FR-V01-031**: Endpoint selection MUST be autonomous and target-first. Before expensive
  implementation, ForkSync MUST assess the final target using the current accepted fork delta, net
  upstream changes, relevant deletions and renames, conflict evidence, Contract/Keepers/Seams, and
  targeted source evidence. The model MUST identify surviving or replaced architecture owners and
  determine whether direct adaptation to the final architecture is preferable. ForkSync MAY choose
  direct adaptation, coherent decomposition at the same endpoint, bounded evidence acquisition, or
  an earlier endpoint. For an earlier endpoint, ForkSync MUST provide bounded relevant upstream
  history and exact candidate commit identities, require a concrete engineering rationale that
  explains why the intermediate adaptation helps reach the ultimate target rather than merely
  producing fewer conflicts, and mechanically verify strict forward ancestry, target bounds,
  candidate identity, applicable evidence, and non-repetition. It MUST consider meaningful
  alternatives within a bounded endpoint budget and MUST NOT assume monotonic difficulty, use
  fixed commit-count batches, or require a model call per upstream commit. Python MUST collect
  mechanical evidence, enforce workflow constraints, and own the final transition; the model
  performs semantic analysis. No semantic analyzer, capability scoring engine, or route optimizer
  is required.
- **FR-V01-032**: Endpoint-selection acceptance MUST demonstrate, with a small number of executable
  synthetic histories, the behavioral intent of archived SC-V0-005 through SC-V0-009: direct later
  adaptation avoids unnecessary intermediate work; a transient difficult architecture does not
  hide a manageable later endpoint; a large interval remains selected when coherent assignments
  make it manageable; genuine interval-level infeasibility can cause autonomous selection of an
  earlier coherent endpoint followed by renewed accepted progress toward the original pin; and no
  keeper or security obligation is sacrificed. At least one fixture MUST force an actual fallback
  and subsequent accepted advancement, not merely inspect a model recommendation. The histories
  MUST distinguish an oversized assignment from an unsuitable upstream interval.
- **FR-V01-033**: Selecting another endpoint MUST preserve abandoned endpoint attempts through
  retained Git refs, provisional commits, and existing assignment/evidence records. ForkSync MUST
  NOT silently delete useful retained work. New endpoint drafts MUST be prepared from the latest
  accepted pair, not an unaccepted draft treated as a checkpoint. Prior edits, checks, decisions,
  and findings MAY be reused only when applicability is re-established; patches MUST NOT be blindly
  replayed and acceptance evidence MUST NOT be transferred across architectures. The overall run budget MUST NOT reset on endpoint changes,
  retries, session changes, or intermediate checkpoint advancement. Per-assignment and endpoint
  bounds MUST remain simple and independent. Early feasibility decisions MUST be distinguished
  from overload discovered during implementation, and an obviously unsuitable transient
  architecture MUST be considered before exhausting the implementation budget. The control flow
  SHOULD use explicit outcomes for accepted, actionable repair, evidence needed, interval-level
  overload, infrastructure failure, authorization failure, inconclusive result, and exhausted
  budget; no new framework or comprehensive state taxonomy is required.

### 3.5 OpenCode Execution Boundary

- **FR-V01-040**: OpenCode exclusively owns providers, credentials, model definitions, inference,
  native network trust, session context, and compaction. ForkSync MUST select the approved
  provider/model/variant and trusted agents, and MUST NOT extract credentials or reconstruct
  provider endpoints, model capabilities, reasoning parameters, or provider-specific request
  bodies. Any supported provider route MUST use OpenCode's native verified network trust policy;
  an unverified route fails closed or produces HOLD.
- **FR-V01-041**: ForkSync MUST support one operator-provisioned native OpenCode profile, without a
  profile-management platform, using the independently installed executable and native pipe-owned
  server:

  ```sh
  opencode --tls-ca-mode=bundled serve --stdio \
    --hostname 127.0.0.1 --port 0
  ```

  It MUST read the native JSON ready URL, verify literal loopback, authenticate the HTTP API,
  maintain and drain child streams, verify owned process identity, and bound startup and shutdown.
- **FR-V01-042**: ForkSync MUST use private native configuration and state locations and project-
  configuration disable. Supported settings established from source include
  `OPENCODE_CONFIG_DIR`, `OPENCODE_DB`, `OPENCODE_CONFIG_PROJECT_DISABLE`, and
  `OPENCODE_DISABLE_CLAUDE_CODE`. Native OpenCode provisioning owns credentials. Credentials and
  authentication data MUST NOT enter model prompts, model-visible evidence, ordinary logs, status,
  or unapproved exports. ForkSync MUST NOT build a configuration-projection framework.
- **FR-V01-043**: ForkSync MUST prove the trusted configuration boundary and effective role tool
  authority using the actual executable. Planner and reviewer sessions MUST be read-only;
  implementation receives only approved reads and edits. Agent Git mutations, shell execution,
  unauthorized execution or delegation, external access, and trusted-state modification MUST be
  denied or fail closed. The controller MUST run approved checks separately. Role-tool enforcement
  MUST be demonstrated by a deterministic tool-catalog positive/negative control or authoritative
  runtime denial evidence; a model saying it cannot edit is not proof.
- **FR-V01-044**: Before inference, ForkSync MUST authorize runtime/profile identity, provider
  route, role, permissions, provider/model/variant, and applicable trusted configuration.
  Candidate-controlled or ambient configuration MUST NOT expand execution authority. ForkSync MUST
  pin the actual execution model and verify current-turn attribution; current-turn verification is
  an additional control, not a substitute for pre-dispatch authorization. It MUST avoid
  unauthorized fallback, title-model, and compaction-model overrides. The first supported provider
  route is the explicitly approved local route; no broader remote-route support follows from the
  current preflight. Runtime preflight MAY establish startup, authentication, owned process
  identity, and immediate child shutdown; it MUST NOT be reported as establishing inference,
  complete configuration isolation, effective tool restrictions, or descendant-process
  containment. Effective runtime enforcement controls remain part of milestone 1.

### 3.6 Sessions and Weaker-Model Policy

- **FR-V01-050**: ForkSync MUST reuse implementation sessions across slices within a batch and use
  native compaction, including existing background behavior, unless a concrete problem requires
  otherwise. Planning sessions MAY be reused; a separate planning session MUST NOT be required
  for every simple assignment. Optional implementation-first instructions MUST use native agent
  configuration (the native `system` field; ordinary `session.prompt` has no per-prompt system
  field). Assignments SHOULD be evidence-rich, and prepared first edits SHOULD be used where the
  engineering solution is established. Repeated discovery MUST be avoided while targeted
  investigation remains permitted. v0.1 MUST NOT add Spec Kit runtime integration, custom
  context hooks, or custom compaction.
- **FR-V01-051**: Independent reviews MUST use fresh read-only sessions. Optional slice review MUST
  be configurable, enabled in the initial historical run, and able to review completed scope
  without requiring the entire draft to compile. Final independent review is mandatory.
- **FR-V01-052**: After rollback, a fresh implementation session MUST receive the restored anchor
  and failed-approach evidence. If a prior turn is ambiguous or active, ForkSync MUST reconcile
  before retrying and MUST NOT blindly resend.
- **FR-V01-053**: The controller MUST provide each assignment with exact draft or anchor identity,
  authorized scope, relevant Contract/Keepers/Seams, mechanical Git evidence, available closure
  checks, and acceptance criteria. Planner and implementer MUST have access to relevant latest
  accepted fork content, upstream source, conflict stages, and targeted upstream history without
  direct Git or arbitrary shell authority. Additional Git-object reads or existing approved
  validation entry points MUST use bounded controller-provided evidence and narrowly authorized
  structured requests. Actual validation failures and relevant observations MUST return to the
  existing implementation session for repair. v0.1 MUST NOT implement a generic command executor,
  tool framework, custom context hook, or semantic analyzer. Implementation-first policy, optional
  verified first edits, proportionate slice review, and non-compiling intermediate drafts MAY
  remain.

### 3.7 Durable State and Recovery

- **FR-V01-060**: ForkSync MUST use Git for source snapshots and SQLite for operational state.
  Minimal durable information MUST include project authority and accepted checkpoint; run,
  target, endpoint attempts, and temporary branch; retained provisional work; assignment, attempt,
  and OpenCode session/message identity; unresolved obligations, findings, budgets, and progress;
  and one outstanding external-operation intent with expected before/after identities.
- **FR-V01-061**: ForkSync MUST use one canonical repository OS lock and the pending record; it
  MUST NOT implement the old lease-manager or operation-journal hierarchy. Durable operations MUST
  be classified as intended, started, completed, failed, or ambiguous; accepted checkpoints are a
  separate durable state. ForkSync MUST persist intent before an external effect, reconcile exact
  old/new ref identities and actual model-turn evidence, and MUST NOT overwrite contradictory
  observations.
- **FR-V01-062**: Before rollback or retry, ForkSync MUST establish previous-turn quiescence,
  correct branch/anchor ownership, and attribution of changes. Unknown changes or unresolved
  ownership MUST produce actionable HOLD. ForkSync MUST NOT use unconditional destructive cleanup.
  A timeout MUST NOT prove a prompt failed or stopped, and an interrupt acknowledgement MUST NOT
  prove quiescence. Conservative HOLD is acceptable; exhaustive automatic crash recovery is not
  required.
- **FR-V01-063**: ForkSync MUST NOT migrate the experimental PoC database. PoC evidence MUST be
  preserved separately; the existing PoC schema is not a v0.1 migration input.

### 3.8 Validation, Progress, and Acceptance

- **FR-V01-070**: Validation MUST be tied to the exact final-shaped candidate, approved entry
  points, and actual results. The controller MUST verify exact candidate identity and relevant
  source state before and after validation and review, execute approved checks with real exit
  status and bounded execution, preserve raw output, and record candidate, command, working
  directory, profile, environment identity, and date. It MUST NOT advance while an earlier writer
  or relevant validation process remains active or its effects are uncertain. No general
  process-management framework is required. Evidence reuse MUST record applicability to the
  candidate; changed premises invalidate affected evidence.
- **FR-V01-071**: ForkSync MUST preserve keeper semantics, not necessarily old paths or selectors.
  Verified relocation under already approved executable entry points is permitted when keeper ID,
  old/new assertion mapping, and decisive positive/negative observations are recorded. Verified
  relocation, equivalent assertion migration, a changed test selector under existing execution
  authority, a new independently verified keeper, and a Seams update do not require routine human
  approval. A weaker or removed obligation, a genuine product contradiction, or expanded execution
  authority requires explicit human approval.
- **FR-V01-072**: ForkSync MUST use simple bounded progress tracking: repeated tree or failing-
  check identities, consecutive attempts without verified progress, absolute wall-time/turn/retry
  budgets, and bounded endpoint reconsideration. Meaningless edits and model self-report MUST NOT
  reset no-progress; a closed conflict obligation, newly passing decisive check, or independently
  closed finding IS meaningful progress.
- **FR-V01-073**: ForkSync MUST NOT claim enforcement of token or cost budgets unavailable from the
  actual runtime. Capability judgments MUST use observed engineering outcomes, not model names or
  public benchmark scores.
- **FR-V01-074**: Acceptance MUST require the exact candidate, controller validation, fresh
  independent review, keeper preservation, complete evidence, and promotion compare-and-swap. An
  agent completion claim, passing subset, or checked task box MUST NOT suffice. The accepted
  checkpoint MUST bind the exact candidate and tree, project authority, Contract/Keepers/Seams
  identities, execution profile, validation evidence, and review evidence. The acceptance record
  MUST state the governing Constitution version and identify any waiver.
- **FR-V01-075**: The first historical acceptance MUST use the verified 63-commit target as an
  operator-selected first-acceptance fixture, not as a product endpoint assumption. The interval
  contains a material change in HTTP timeout ownership involving the AI request executor, HTTP
  transport, timeout options, and tests. ForkSync MUST preserve the approved fork's request-local
  adaptive Splash idle timing, explicit deadlines, cancellation, compaction calibration, and
  terminal observations. It MUST report the exact reached upstream and distinguish reaching the
  requested target from partial advancement or HOLD. The full 852-commit interval is a subsequent
  measured ordinary run with its ultimate target supplied and no operator-prescribed intermediate
  endpoint; it MUST NOT delay the first usable product. Historical fixture details and SHA values
  are planning and acceptance evidence, not hardcoded product assumptions. Later 016
  Keepers/Seams MAY be supplied as explicitly recorded engineering assistance subject to operator
  approval; the completed later implementation diff MUST NOT be supplied, assisted reproduction
  MUST NOT be described as an unassisted benchmark, and the packaged Desktop release exception
  remains open. Focused historical checks located in historical trees MUST NOT be treated as
  executed against the v0.1 candidate until applicable authority is established and the exact
  checks run against that candidate.

### 3.9 Governance and Deferrals

- **FR-V01-080**: Feature-commit consolidation, automatic capability calibration, route
  optimization, historical fork archaeology, cross-project capability transfer, Spec Kit runtime
  integration, custom context hooks, a provider-management framework, a generalized sandbox,
  remote-provider breadth, automatic worktrees, automatic publication, and comprehensive
  ambiguous-state recovery are deferred. No empty abstractions, database fields, or interfaces may
  be created solely for them.
- **FR-V01-081**: The implementation MUST selectively extract proven PoC mechanisms, not inherit
  the PoC architecture. It MUST NOT claim a mechanism is proven merely because source or a
  synthetic test exists. Obsolete genuine-rebase machinery, synthetic command discovery/projection,
  provider reconstruction, calibration configuration, redundant persistence adapters, and the
  existing schema MUST remain historical and MUST NOT become v0.1 foundations. Spec Kit remains
  repository governance, not a runtime dependency. No Tasks, Analyze, implementation, Git
  mutation, inference, or historical acceptance is authorized until operator approval and the
  applicable governance gates. ForkSync MUST NOT manufacture evidence, conceal unsuccessful
  execution, or claim unproven autonomy, historical success, or security guarantees.

## 4. Key Entities

- **Project authority**: Approved project identity, upstream, checkout, profile, validation entry
  points, limits, and maintenance-document identities.
- **Contract / Keepers / Seams**: Stable behavioral obligations; accumulated failure mechanisms,
  dangerous simplifications, and decisive assertions; current architectural owners and
  integration points.
- **Accepted checkpoint**: Exact upstream/fork pair, selected endpoint, final candidate commit and
  tree, project authority, frozen Contract/Keepers/Seams identities, profile, validation evidence,
  and review evidence.
- **Run**: One maintenance invocation with pinned target, accepted baseline, endpoint attempts,
  temporary branch, status, budgets, obligations, and evidence. The overall run budget does not
  reset on endpoint or session changes.
- **Endpoint attempt**: A preserved proposed or selected upstream endpoint, including its draft,
  provisional commits, evidence, rationale, and verification result.
- **Net-delta draft**: `merge-tree` result tree, conflict stage evidence, absent sides, typed
  messages, related paths, and the initial provisional commit.
- **Conflict obligation**: An unresolved conflict or semantic disposition that remains open until
  verified, even with no unmerged index entries.
- **Provisional commit**: The initial provisional draft commit has the selected endpoint as sole
  parent; subsequent provisional slice commits may form a chain. A provisional commit is not an
  accepted candidate.
- **Final-shaped candidate**: Controller-created net-delta commit with the selected endpoint as
  sole parent, created before final validation and review; acceptance binds this exact commit.
- **Assignment and attempt**: Authorized scope, controller-provided evidence, restrictions,
  validations, acceptance requirements, exact session/message identity, terminal attribution, and
  validation feedback.
- **Pending external intent**: One durable record of an intended effect with expected before/after
  identities, reconciled after interruption.
- **Progress record**: Repeated tree/failing-check identities, no-progress attempts, budgets,
  endpoint reconsideration, and verified meaningful progress.
- **Validation record / finding**: Exact command, working directory, exit code, raw output,
  candidate identity, result, reviewer context, and closure criterion.
- **HOLD**: Actionable blocked state with stage, obligation, evidence, and next permitted recovery
  action.

## 5. Success Criteria *(mandatory)*

- **SC-V01-001**: The starting pair is verified as an accepted checkpoint with applicable approved
  behavioral obligations, exact source identity, and independent acceptance evidence; a supplied
  pair, hash, ref, or model PASS alone is insufficient. An ordinary run from that checkpoint to the
  operator-selected 63-commit fixture produces at least one nontrivial, architecture-affecting
  advance independently accepted with the same configured non-frontier model across planning,
  implementation, and review. The exact candidate and evidence are recorded, the exact reached
  upstream is reported, target reached is distinguished from partial advancement or HOLD, no
  stronger coordinator is required, and the original fork branch is unchanged.
- **SC-V01-002**: For the verified first target, draft evidence verifies the result tree
  `fc614b15d61330d26429451d383e1c1b7493d8a2`, selected-endpoint parent
  `73215c55ebba6ce79c4e8597e047eb024ea64bb5`, exact stage evidence, absent sides, typed messages,
  related paths, and conflict obligations with their recorded dispositions, including open
  obligations. The recorded 4 conflicting paths and 11 stage records are the applicable historical
  observation. The provisional commit
  `5a10e16de1ad59ea296ac53315d902e36253bc65` is recorded as an observation, not a required future
  reproducible SHA; commit metadata, author, and timestamp can change commit identity even with
  identical tree and parent. Any tree or stage difference is explained as an environment or
  Git-version difference and does not by itself establish semantic acceptance.
- **SC-V01-003**: The final-shaped candidate is created before final validation and independent
  review with the selected endpoint as sole parent; acceptance names that exact commit; a later
  commit with the same tree does not replace it; promotion compare-and-swap and restart
  reconciliation are demonstrated.
- **SC-V01-004**: No-unmerged-entry drafts with unresolved conflict obligations are not accepted.
  Every conflict obligation has a verified disposition and evidence; positive and negative
  controls show open obligations block acceptance.
- **SC-V01-005**: Deterministic tool-catalog positive/negative control or authoritative runtime
  denial proves that planner and reviewer sessions cannot edit, mutate Git, invoke shell, delegate
  unauthorized work, reach external resources, or modify trusted state, while implementation can
  perform only approved reads and edits. A model's self-report is not proof.
- **SC-V01-006**: Current-turn attribution distinguishes an earlier turn; interrupted or ambiguous
  dispatch is reconciled with no blind resend; model/agent/variant/provider mismatch fails closed;
  timeout and interrupt acknowledgement are not proof of failure or quiescence.
- **SC-V01-007**: Before inference, runtime/profile identity, provider route, role, permissions,
  provider/model/variant, and applicable trusted configuration are authorized; candidate or
  ambient configuration cannot expand authority; credentials and authentication data are absent
  from prompts, model-visible evidence, ordinary logs, status, and unapproved exports. Actual
  executable preflight records executable hash, version, authenticated `/api/info` HTTP 200, owned
  PID match, `tlsCaMode = bundled`, unauthenticated HTTP 401, and exit 0 on stdin close. Private
  configuration/state and project-configuration disable are verified. The first supported route
  is the explicitly approved local route; no broader remote-route support is claimed. Missing or
  mismatched facts produce HOLD; the preflight is not reported as proof of inference, complete
  configuration isolation, effective tool restrictions, or descendant containment.
- **SC-V01-008**: Assignments provide exact draft or anchor identity, authorized scope, relevant
  Contract/Keepers/Seams, mechanical Git evidence, available closure checks, and acceptance
  criteria; planner and implementer can inspect relevant source and structured evidence without
  direct Git or arbitrary shell authority; actual validation failures return to the existing
  implementation session for repair. Every applicable keeper and decisive positive/negative
  assertion passes for the accepted candidate. Relocations record keeper ID, old/new assertion
  mapping, and observations. A weaker obligation, removed obligation, genuine product
  contradiction, or expanded execution authority is rejected without explicit human approval.
- **SC-V01-009**: Progress tracking uses repeated tree/failing-check identities, no-progress
  attempts, wall-time/turn/retry budgets, and bounded endpoint reconsideration. The overall run
  budget does not reset on endpoint changes, retries, session changes, or intermediate checkpoint
  advancement; per-assignment and endpoint bounds remain simple and independent. Meaningless edits
  and self-report do not reset no-progress; closed conflict obligations, newly passing decisive
  checks, or independently closed findings do. Abandoned endpoint attempts retain their refs,
  provisional commits, assignments, and evidence.
- **SC-V01-010**: Every blocked, ambiguous, infrastructure-failed, authorization-failed,
  inconclusive, or budget-exhausted run produces an actionable HOLD or explicit bounded outcome
  with stage, pending effect, obligation, evidence, and next recovery action. The control flow
  distinguishes accepted, actionable repair, evidence needed, interval-level overload,
  infrastructure failure, authorization failure, inconclusive result, and exhausted budget without
  creating a general state framework. Infrastructure failure or inefficient model behavior is not
  reported as architectural overload.
- **SC-V01-011**: The original fork branch remains unchanged; no automatic worktree, push, or
  publication occurs; only the authorized checkout and temporary branch are mutated; the canonical
  lock prevents concurrent mutation through aliases.
- **SC-V01-012**: Documentation and status explicitly state that v0.1 has no OS sandbox and makes no
  containment claim against malicious upstream code or dependencies. No test, report, or status
  output claims otherwise.
- **SC-V01-013**: The three maintenance documents use the stated authority split; Contract changes
  and changes to approved behavior, mandatory obligations, or execution authority require explicit
  human authorization; verified keeper relocation, equivalent assertion migration, changed test
  selectors under existing authority, new independently verified keepers, and Seams updates do not
  require routine human approval. Keepers/Seams never silently redefine the Contract or weaken
  obligations. No semantic analyzer, historical census, automated extraction framework, or
  generalized registry is required.
- **SC-V01-014**: The CLI supports onboarding, target pinning, run, status, interrupt, resume, and
  recovery; status is actionable without database inspection; the first real historical interval
  can be exercised early through the ordinary path.
- **SC-V01-015**: No PoC database migration is performed; PoC evidence is preserved separately; the
  PoC schema is not a v0.1 migration input; extracted mechanisms and obsolete mechanisms are
  explicitly identified.
- **SC-V01-016**: Deferred capabilities are not required, implemented as empty placeholders, or
  claimed. Feature-commit consolidation, if later performed, preserves the exact accepted tree and
  does not invalidate or destroy the accepted result. Spec Kit remains governance, not runtime.
- **SC-V01-017**: Any 016 Keepers/Seams assistance is disclosed and operator-approved; no completed
  later implementation diff is supplied; assisted reproduction is not described as an unassisted
  benchmark; the packaged Desktop release exception remains open.
- **SC-V01-018**: Exact candidate identity and relevant source state are verified before and after
  validation and review; no advancement occurs while an earlier writer or relevant validation
  process remains active or its effects are uncertain; approved Contract, keeper obligations,
  validation authority, and profile identities are frozen independently of the candidate; a
  candidate cannot weaken its own acceptance rules. No evidence is manufactured or concealed;
  missing mandatory evidence remains unproven; unavailable token/cost measurements are not claimed
  as enforced; source presence or a synthetic test alone does not establish a mechanism as proven.
- **SC-V01-019**: Target-first endpoint selection is demonstrated on a small number of executable
  synthetic histories. Direct adaptation to a manageable later target avoids unnecessary
  intermediate work; a transient difficult architecture does not hide a manageable later endpoint;
  a large interval remains selected when coherent assignments make it manageable; genuine
  interval-level infeasibility causes autonomous selection of an earlier coherent endpoint followed
  by accepted progress toward the original pin; at least one fixture forces actual fallback and
  subsequent acceptance, not merely a model recommendation; no keeper or security obligation is
  sacrificed; oversized assignments are distinguished from unsuitable upstream intervals. The
  controller mechanically verifies ancestry, bounds, candidate identity, evidence, and
  non-repetition. The model performs semantic analysis; no semantic analyzer, capability scoring
  engine, or route optimizer is used.

### 5.1 Acceptance coverage

| Success criterion | Requirements |
| --- | --- |
| SC-V01-001 | FR-V01-001–004, FR-V01-013, FR-V01-030–032, FR-V01-074–075 |
| SC-V01-002 | FR-V01-020–022 |
| SC-V01-003 | FR-V01-022–027, FR-V01-074 |
| SC-V01-004 | FR-V01-023, FR-V01-071 |
| SC-V01-005 | FR-V01-040–043 |
| SC-V01-006 | FR-V01-044, FR-V01-052, FR-V01-061–062 |
| SC-V01-007 | FR-V01-041–042, FR-V01-044 |
| SC-V01-008 | FR-V01-053, FR-V01-070–071, FR-V01-074 |
| SC-V01-009 | FR-V01-031–033, FR-V01-072 |
| SC-V01-010 | FR-V01-001, FR-V01-031–033, FR-V01-044, FR-V01-062 |
| SC-V01-011 | FR-V01-005, FR-V01-024, FR-V01-030, FR-V01-060–061 |
| SC-V01-012 | FR-V01-005, FR-V01-044 |
| SC-V01-013 | FR-V01-010–012 |
| SC-V01-014 | FR-V01-003, FR-V01-031, FR-V01-050–051, FR-V01-072 |
| SC-V01-015 | FR-V01-060, FR-V01-063, FR-V01-081 |
| SC-V01-016 | FR-V01-025, FR-V01-050, FR-V01-080–081 |
| SC-V01-017 | FR-V01-075 |
| SC-V01-018 | FR-V01-027, FR-V01-043, FR-V01-070, FR-V01-073, FR-V01-075, FR-V01-081 |
| SC-V01-019 | FR-V01-030–033 |

## 6. Assumptions and Limits

- The operator has approved the project authority, Contract, Keepers, Seams, validation entry
  points, checkout, profile, provider/model/variant, and limits. Missing approval blocks the
  affected operation. The starting pair becomes an accepted checkpoint only after initial
  acceptance evidence is verified.
- Maintained repositories are trusted local engineering environments. v0.1 does not protect
  against malicious upstream code, malicious dependencies, or a compromised operator environment.
- OpenCode owns provider credentials, model definitions, network trust, inference, session context,
  and compaction. The selected provider/model/variant is configurable and not a product default.
- One native OpenCode profile is available. Profile management, remote-provider breadth, and
  configuration projection are out of scope. The first supported provider route is the explicitly
  approved local route.
- The initial verified environment is macOS with the Python 3 standard library, Git 2.56.0,
  SQLite, and the pinned OpenCode executable. Cross-platform portability is not a v0.1 acceptance
  criterion.
- One active controller and one authorized checkout are used per run. Multiple projects may be
  registered sequentially; concurrent mutation of one repository is prevented by the canonical
  lock.
- The verified historical pair, first target, and extended target in section 7 are reachable. The
  63-commit target is the operator-selected first-acceptance fixture, not the endpoint-selection
  algorithm. The 852-commit run supplies its ultimate target and no operator-prescribed
  intermediate endpoint.
- Endpoint selection is autonomous for arbitrary accepted pairs and pinned targets. The model
  performs semantic analysis; the controller verifies mechanical constraints and owns the final
  transition.
- Verified keeper relocation, equivalent assertion migration, changed test selectors under
  existing authority, new independently verified keepers, and Seams updates do not require routine
  human approval. Behavioral, obligation, or authority changes do.
- Focused historical checks were located in historical trees but not executed against the proposed
  candidate. Validation authority and full keeper obligations must be established before
  acceptance.
- Later 016 Keepers/Seams may be supplied as recorded assistance subject to operator approval. No
  completed later implementation diff is supplied; assisted reproduction is not an unassisted
  benchmark; the packaged Desktop release exception remains open.
- Token and cost measurements may be unavailable; v0.1 records only actual runtime observations and
  does not claim unavailable enforcement.
- Feature-commit consolidation is deferred and, if later performed, preserves the exact accepted
  tree without invalidating the accepted result.

## 7. Verified Historical Evidence

These are verified draft-preparation results and planning/acceptance evidence, not semantic
acceptance and not hardcoded product assumptions.

| Item | Verified value |
| --- | --- |
| Accepted upstream | `7828491cc9d8e482eda4f7ca7bb2287fdbecca00` |
| Accepted fork | `75eac78b27f20096e95b832034208aab0882693f` |
| First target | `73215c55ebba6ce79c4e8597e047eb024ea64bb5` |
| Extended target | `9e65f320a08ceb93528a22d718a4b3504a6a09b5` |
| Git version | 2.56.0 |
| First target | 63 upstream commits; exit 1; 4 conflicting paths; 11 stage records; tree `fc614b15d61330d26429451d383e1c1b7493d8a2`; provisional `5a10e16de1ad59ea296ac53315d902e36253bc65` observed; selected-endpoint parent verified |
| Extended target | 852 upstream commits; exit 1; 51 conflicting paths; 152 stage records; tree `44dc35bebe2d48b164bf40b630451a30eb29404a`; provisional `95a5ab024bbf649f60ff4f7ba0db649b25b6d1c7` observed; selected-endpoint parent verified |
| Stage object reachability | The historical probe observed that all captured stage IDs occurred in at least one retained base, endpoint, fork, or draft tree inventory. This is an observation, not a general precondition; future unreachable stage objects must be retained explicitly. |
| Rename nuance | Two stage records for `packages/app/src/composer/composer.lab.tsx` are at different historical paths; stage identity need not match the same path across renames |
| Adaptation scope | Historical manual adaptation of the full 852-commit interval touched 36 `packages/` paths absent from the mechanical draft; the draft is not the full adaptation scope |

The first historical fixture is an operator-selected acceptance fixture. The 852-commit run uses
the ultimate target and no operator-prescribed intermediate endpoint. The historical provisional
commit SHAs are observations; commit metadata, author, and timestamp can change commit identity
even with identical tree and parent.

First-target conflict paths: `AGENTS.md`,
`packages/ai/src/route/transport/http.ts`, `packages/ai/test/http-timeout.test.ts`,
`packages/app/src/shell/titlebar/titlebar.tsx`.

The first interval contains a material HTTP timeout ownership change involving the AI request
executor, HTTP transport, timeout options, and tests. Preserve request-local adaptive Splash idle
timing, explicit deadlines, cancellation, compaction calibration, and terminal observations.

Focused historical checks were located but not executed against the proposed candidate:

```sh
# packages/ai
bun test --timeout 30000 --only-failures test/http-timeout.test.ts \
  test/request-transport.test.ts test/http-hooks.test.ts \
  test/compaction-http.test.ts test/promise.test.ts
bun run typecheck

# packages/core
bun run script/test.ts test/model-resolver.test.ts test/aisdk.test.ts \
  test/session-compaction-transport.test.ts test/session-model-request-hooks.test.ts
bun run typecheck
```

## 8. Supersession and Material Changes

The archived V0 spec, plan, tasks, data model, research, quickstart, contracts, checklist, and
scope-revision record remain byte-for-byte historical. They are not active obligations and must not
enter active task execution or convergence.

Constitution 2.0.0 is retained. The v0.1 simplifications—one pending external effect, conservative
HOLD, and no exhaustive automatic crash recovery—retain the Constitution's recoverability
requirement rather than weakening it. S00/S01 acceptance remains under Constitution 1.0.0 and is
not retroactively reinterpreted.

| V0 obligation or design | v0.1 disposition |
| --- | --- |
| Genuine-rebase integration, including FR-V0-013/FR-V0-041 | Replaced by net-delta semantics and exactly one `merge-tree` draft mechanism. |
| Archived V0 contract | The archived V0 specification contains 56 numbered functional requirements (numbering extends to FR-V0-096 with gaps) and 13 success criteria; superseded by this compact v0.1 set and archived for history. |
| PoC 32-table schema and approximately 20,575-line implementation | Not inherited; selective extraction and minimal state only; no PoC database migration. |
| General planning/evidence hierarchy, calibration, route optimization, focus, provider reconstruction, configuration projection | Deferred or removed; no empty abstractions or fields. |
| Named Terra Low or other model requirement | Removed; one configured non-frontier model must suffice. |
| Separate historical replay engine | Not required; ordinary run on authorized checkout. |
| 63-commit target as the endpoint-selection algorithm | Not a product assumption; it is the operator-selected first-acceptance fixture. Autonomous target-first selection is mandatory. |
| 852-commit interval as first historical acceptance | Deferred to a subsequent ordinary measured run with its ultimate target supplied and no operator-prescribed intermediate endpoint; first acceptance uses the 63-commit fixture. |
| Feature-commit consolidation | Optional post-maintenance operation; deferred and tree-preserving. |
| Broad containment or OS-sandbox claim | Explicitly not claimed; trusted local repositories and approved checks only. |
| Detailed Tasks before approval | Not generated; this is a proposal pending operator authorization. |

## 9. Approval Status

The operator approved this specification and the architecture plan on 2026-12-04 and authorized
Tasks generation. Implementation, Analyze, inference, Git mutation, schema migration, and
historical acceptance remain subject to the applicable governance gates. Tasks generation does
not authorize production-source changes.

Constitution 2.0.0 remains active, the V0 PoC remains historical engineering evidence, the V0
planning artifacts remain archived, and the pre-V0 archive and evidence directories remain
untouched.
