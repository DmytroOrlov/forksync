# Implementation Plan: ForkSync Autonomous Fork Maintenance (V0)

**Branch**: `main` (existing operator-authorized checkout; no branch action taken)
**Feature directory**: `specs/001-autonomous-fork-maintenance`
**Date**: 2026-12-03
**Spec**: [spec.md](spec.md) — SHA-256 `0fba60304fc16544e738ac6702152c68cbf45ff7e0c4c74d6498e67f4563f794`
**Constitution**: [.specify/memory/constitution.md](../../.specify/memory/constitution.md) v2.0.0 — SHA-256 `c252880ff122629018a830da9f945ff40d47b3021cf95622d168c233ef821a7d`
**Scope record**: [v0-scope-revision.md](v0-scope-revision.md)
**Input**: Active V0 contract FR-V0-001–FR-V0-096, SC-V0-001–SC-V0-013, and CL07.

**Planning status**: Documentation only. This plan authorizes no implementation, runtime probe,
inference, Git mutation, schema migration, test change, historical run, acceptance, Analyze, or
Convergence. S00 (T001–T013) and S01 (T046–T050) remain accepted under Constitution 1.0.0.

## 1. Summary

ForkSync V0 is a small deterministic Python controller for autonomous fork maintenance. It owns
project identity, durable state, Git transactions, assignment assembly, validation execution,
independent-review coordination, acceptance, and recovery. Models implement authorized work and
provide findings; they never become controller authority.

The product path is deliberately narrow:

```text
authorize and onboard
  -> pin target
  -> select coherent upstream endpoint (target-first)
  -> genuine rebase
  -> adapt only where needed
  -> controller validation
  -> fresh independent review
  -> repair or accept checkpoint
  -> repeat until target or legitimate HOLD
```

The simple sufficient workflow is the default. A deterministic assignment contains the exact
repository/target identity, scope, relevant changes and conflicts, approved behavior and
keepers, restrictions, validation commands, and acceptance requirements. The implementation
agent may inspect relevant source and choose the engineering solution inside that scope.
Additional planning, prepared edits, or independent feasibility layers are risk-based options,
not mandatory stages or separate model calls.

Target-first endpoint selection is part of the first real maintenance version. Two independent
workload controls remain: the upstream batch and the implementation assignment. No calibration
engine, learned capability profile, global route optimizer, registered-command framework,
implementation-focus hook, or historical replay engine is required for V0.

## 2. Technical Context

| Area | Context |
| --- | --- |
| Language/Version | Python 3.15.x. Standard library first. |
| Primary Dependencies | Python standard library: `sqlite3`, `tomllib`, `http.client`, `ssl`, `subprocess`, `pathlib`, `hashlib`, `json`, `unittest`. External: Git 2.x, an approved OpenCode V2 runtime outside maintained repositories, and an operator-approved provider configuration. No remote LLM SDK, orchestration framework, or third-party test framework. |
| Storage | One SQLite database in WAL mode for durable controller state and operation journal; content-addressed artifact directory for evidence, prompts, raw logs, transcripts, draft snapshots, and acceptance bundles; TOML for global/project configuration; JSON for contracts and structured findings. Existing S00 physical schema version 2 and interfaces are retained. |
| Testing | `unittest`; disposable synthetic Git fixtures; real small integration scenarios; protected-runtime observations; one historical demonstration run. A small reusable V0 gate runner may use `TestLoader`/`TestResult`; no per-slice evidence framework, text-output parser, test-module-per-feature rule, or target test count. |
| Target Platform | macOS arm64 for V0. Linux and Windows are not V0 success criteria. |
| Project Type | Command-line controller and long-running local orchestrator. No GUI. |
| Performance Goals | Bounded progress and termination. No per-turn full-history scan, no per-commit model call, no model call whose only purpose is activity or prompt assembly from established information. Total accepted progress and recurring cost matter more than time to first edit or individual model-call cost. |
| Constraints | One selected model across all model-based roles; controller-only Git; no worktrees; no push/force-push; no candidate-controlled execution authority; no shell interpolation of model or evidence text; no silent trust fallback; unsupported mechanisms denied. |
| Scale/Scope | Multiple isolated projects. OpenCode is the initial real benchmark. The approximately 852-commit range is an extended benchmark; the actual frozen interval is selected from Git evidence before the historical run. |

### 2.1 Selected development profile (fixture, not product default)

The currently available local profile is a configurable development fixture:

| Field | Value |
| --- | --- |
| Provider ID | `splashNext` |
| Package | `aisdk:@ai-sdk/openai-compatible` |
| Base URL | `http://127.0.0.1:8002/v1` |
| Registration model ID | `qwen38-next-256k` |
| Provider model ID | `ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M` |
| Variant | `xhigh` |

The agent identity is operator-selected and recorded; no default agent name is hardcoded in the
core. The local loopback route must be explicitly authorized and verified. It does not establish
remote HTTPS provider-route trust. Remote routes remain unsupported in V0 until their actual
pre-dispatch and route-trust obligations are implemented and proven. Process-local bundled CA
requirements remain in force; no broader network-security claim follows from local success.

## 3. Constitution Check (v2.0.0)

*GATE: evaluated against the revised constitution before design; re-checked after the V0
design below.*

| Principle | Assessment |
| --- | --- |
| I. Product Contract Sovereignty | **PASS.** Active V0 requirements are explicit; only the operator authorized this revision. Deferred items are outside V0, not silently waived. |
| II. Evidence Before Implementation | **PASS.** Assignments contain scope, access, evidence or evidence paths, invariants, validations, and acceptance criteria. Implementation agents may investigate and choose solutions in scope. Blocking product/security/scope changes remain explicit. |
| III. Capability-Proportionate Engineering | **PASS.** The simple sufficient workflow is the default. Additional planning, prepared edits, or feasibility layers require a concrete reason. Same-model objective retained; no stronger coordinator or named model requirement. |
| IV. Deterministic Authority and Bounded Autonomy | **PASS.** Controller owns state, Git, validation, acceptance, recovery, and termination. Model output is bounded data. |
| V. Fail-Closed Security and Explicit Trust Boundaries | **PASS.** Trusted startup, config-source isolation, pre-dispatch profile/role authorization, current-turn attribution, identity verification, credential exclusion, and unsupported-mechanism denial are mandatory for the supported path. |
| VI. Transactional Integrity and Recoverability | **PASS.** Durable session creation, dispatch boundaries, Git intent, backups, draft/candidate identity, promotion, and ref/DB reconciliation are designed before mutation. |
| VII. Independent, Assertion-Preserving Acceptance | **PASS.** Controller-run validation, keeper integrity, fresh read-only review, bounded repair, and exact candidate binding remain mandatory. |
| VIII. Simplicity, Separation of Concerns, and Portability | **PASS.** One state owner, one Git owner, one runtime adapter, one workflow loop. Deferred mechanisms are not built speculatively. Existing physical schema is retained. |
| IX. Honest Measurement and Reproducibility | **PASS.** Basic outcomes distinguish observed/unavailable data. No invented reliability metrics or benchmark results. |
| X. Specification-Driven Governance | **PASS.** Spec, plan, tasks, data model, research, quickstart, checklist, and contracts are coherently revised. Historical S00/S01 acceptance retains its original constitution provenance. |

**Gate result:** PASS. No constitutional violation or waiver is requested. Complexity Tracking is
intentionally empty because the revision removes mechanisms rather than adding them.

## 4. Project Structure

### 4.1 Documentation

```text
specs/001-autonomous-fork-maintenance/
├── spec.md
├── plan.md
├── tasks.md
├── data-model.md
├── research.md
├── quickstart.md
├── v0-scope-revision.md
├── contracts/
│   ├── operator-interface.md
│   ├── runtime-adapter.md
│   ├── state-git-checkpoint.md
│   ├── evidence-assignment.md
│   ├── validation-acceptance.md
│   └── calibration.md          # retained filename; now basic outcomes/historical demonstration
└── checklists/
    └── requirements.md
```

### 4.2 Implemented source (preserved)

```text
pyproject.toml
src/forksync/
├── cli.py
├── config.py
├── errors.py
├── ids.py
├── state/
│   ├── persistence.py
│   ├── db.py
│   ├── repositories.py
│   ├── journal.py
│   ├── locks.py
│   └── artifacts.py
└── runtime/
    ├── registration.py
    ├── identity.py
    ├── launch.py
    ├── readiness.py
    └── http.py
tests/
├── unit/ contract/ integration/ runtime/ historical/ fixtures/
```

S00/S01 production and test files are not refactored by this revision. S01's evidence runner is
retained as historical evidence, not copied as a pattern for new gates.

### 4.3 Planned V0 additions (only where a consumer exists)

```text
src/forksync/
├── projects.py               # project registration, repository fingerprint, target pin, lease binding
├── maintenance.py            # one controller loop and target-first endpoint selection
├── runtime/
│   ├── config_isolation.py   # trusted source inventory/projection for the ordinary prompt path
│   ├── authorization.py      # pre-dispatch profile/role/scope authorization; unsupported-mechanism denial
│   └── sessions.py           # session creation, dispatch, terminal attribution, identity verification
├── gitops/
│   ├── topology.py           # checkout/branch/identity/HEAD/ancestry preflight
│   ├── transaction.py        # intent -> rebase -> observe -> reconcile; staging/continue/commit
│   ├── draft.py              # conflict/draft capture
│   ├── checkpoint.py         # checkpoint refs and records
│   └── recovery.py           # crash classification and recovery
├── assignment/
│   └── builder.py            # deterministic assignment assembly from existing evidence
├── evidence/
│   └── collector.py          # changed paths, conflicts, owners, callers, keepers, deleted files
├── validation/
│   ├── policy.py             # operator-owned validation definitions
│   ├── runner.py             # exact argv, cwd, exit code, raw output
│   ├── keepers.py            # positive/negative assertion integrity
│   ├── review.py             # fresh read-only review
│   └── acceptance.py         # eligibility and promotion input
├── state/
│   └── promotion.py          # eligibility -> intent -> ref -> DB -> accepted
└── outcomes.py               # basic maintenance outcome record and simple adjustment inputs
```

No `calibration/`, `workflow/convergence.py`, `runtime/focus.py`, `assignment/planner.py`,
`assignment/proposal.py`, `assignment/feasibility.py`, or `historical replay` engine is created
for V0. If a later authorized scope needs them, they are introduced then with a concrete
consumer. Existing S01 `command_manifest` storage remains; V0 does not use registered commands.

**Structure decision:** One Python package with explicit owners. `state` is the only durable-state
owner; `runtime` is the only OpenCode adapter; `gitops` is the only Git mutation owner;
`maintenance.py` is the only orchestration loop. No module may create a second state store, Git
executor, acceptance authority, or workflow engine.

## 5. Architecture

### 5.1 Operator interface, configuration, and project identity

The CLI exposes `doctor`, `init`, `plan`, `run`, `status`, `interrupt`, `resume`, and `recover`.
Every command supports a machine-readable JSON envelope and stable exit codes. `init` registers
project identity and repository fingerprint only; it does not create a checkpoint or mutate the
repository. `plan` resolves an immutable target pin. `run` executes or continues the loop.

Configuration authority remains singular:

- global configuration holds runtime profiles, limits, security policy, and shared defaults; it
  must not declare projects;
- controller-owned project configuration is the sole persistent project authority selected by
  `project.active_config_id`; it holds contract location, validations, runtime/profile selection,
  and the authorized checkout/branch;
- run-specific inputs are immutable and cannot change trust policy, keeper semantics, or
  acceptance rules.

Project identity combines a stable controller ID with a verified repository fingerprint. A path,
URL, or target SHA alone is insufficient. A repository-scoped alias-safe lease prevents
concurrent mutation. Multiple projects share global configuration only.

**No Spec Kit dependency.** A project may use Spec Kit as an extension. V0 governance is a small
explicit trusted policy expressed through ordinary assignments and approved validations. A
project requiring unsupported governance automation receives an actionable unsupported/HOLD
result.

### 5.2 Protected ordinary prompt execution (V02)

The V0 runtime path delivers ordinary prompts only. It does not call the registered-command
endpoint, expand command arguments, execute callbacks, load candidate plugins, apply
implementation-focus hooks, or honor project-controlled configuration overrides. A
slash-prefixed ordinary prompt is sent through the ordinary prompt endpoint and remains an
ordinary prompt.

Required sequence:

1. **Selected profile.** The operator explicitly selects runtime, provider, model, reasoning
   variant, agent, and role. Missing or ambiguous selection fails closed. No named model is a
   product default.
2. **Controlled launch.** Reuse S01 registration/launch/identity/readiness. Add trusted
   configuration-source inventory and projection for the ordinary prompt path. Candidate and
   project-controlled configuration must not affect the profile. Credentials remain in the
   approved runtime store and never enter prompts, snapshots, evidence, or ordinary logs.
3. **Pre-dispatch authorization.** Verify the installation/config manifest, selected profile,
   role, agent/model/variant, scope, permissions, and absence of unsupported mechanisms. An
   unauthorized override fails closed before dispatch.
4. **Session creation.** Record a distinct durable `session_create` operation before crossing the
   creation boundary. Reconcile it, then persist the actual session identity. An ambiguous
   creation blocks dispatch.
5. **Dispatch attempt.** Persist `prepared` with the reconciled session, role, requested
   identity, request hash, and prior session state; recheck authorization; commit
   `potentially_sent` before the network boundary. Never blindly replay an attempt whose
   boundary may have been crossed.
6. **Terminal attribution.** Observe the current turn through session/message/inbox/wait/export.
   HTTP success is not completion. An earlier assistant turn or idle record cannot satisfy a
   later request.
7. **Identity verification.** Verify actual provider/model/variant/agent after execution. A
   mismatch is a security failure and cannot advance a checkpoint.
8. **Interruption/recovery.** After controller or runtime restart, reconcile durable session and
   dispatch state before any new dispatch. An ambiguous attempt remains recoverable and blocks
   promotion until resolved.

Review sessions use the same supported prompt path with fresh, read-only permissions. If the
runtime cannot enforce read-only review or isolate the trusted profile, the affected mode fails
closed.

### 5.3 Git transaction and checkpoint engine (V03)

The controller owns every mutating Git command. Agents edit files; they do not stage, commit,
rebase, reset, checkout, switch branches, create worktrees, or mutate refs.

Ordinary topology:

```text
accepted pair (U0, F0) -> selected coherent upstream endpoint U1
integration branch at F0
git rebase --onto U1 U0
```

Before mutation the controller verifies the authorized dedicated checkout/integration branch,
repository fingerprint, clean tree, `HEAD == F0` for an accepted checkpoint, ancestry, target
pin, lease, required objects, and no in-progress operation. It records intent and expected
old/new identities before backup refs or branch updates.

During conflict, HEAD is not a final candidate tree. The controller captures an immutable draft:
HEAD, branch, rebase state, conflict paths, index-stage blobs, and worktree snapshot hashes.
The assignment binds to that draft. The controller stages/continues and records each Git action;
after rebase completion it commits the exact candidate tree. Final validation/review bind to the
committed candidate.

Promotion is staged: eligibility -> durable intent with expected old/new refs -> checkpoint ref
-> observed ref -> SQLite checkpoint/run commit -> accepted. There is no shared atomic
transaction between Git and SQLite; an existing ref alone is not acceptance. Rollback and
interruption recovery reconcile ref/DB boundaries before replay.

**Initial acceptance.** `init` is registration only. The authorized onboarding flow uses the
same evidence and acceptance path as an ordinary candidate, with `acceptance_kind=initial`, no
parent checkpoint, and no fabricated base. It verifies the exact U0/F0 pair, committed tree,
authorized checkout/branch, lease, approved contract/keepers, targeted missing validation, and
independent review. Ordinary migration requires an accepted base checkpoint. A Git hash,
existing ref, or agent PASS alone is not acceptance.

No automatic worktree creation, agent Git mutation, unrelated branch change, loss of unknown
user work, or publication.

### 5.4 Target-first endpoint selection and two workload controls (V03)

Selection starts from the requested final target, not from the next commit or a fixed batch.

1. Resolve the immutable target pin.
2. Compute the net upstream change from the accepted upstream base to the target: changed paths,
   deleted files, renames, conflicts at the current fork base, surviving/replaced architecture
   owners, APIs/callers, dependencies, fork seams, keeper/validation surface, and security or
   concurrency boundaries.
3. Estimate direct adaptation to the target using those features. Prefer the target when the
   direct adaptation is manageable.
4. If one assignment is too large, first decompose into coherent implementation assignments
   within the same upstream interval. Batch and assignment remain independent controls: an
   oversized assignment MUST NOT automatically shrink a valid batch.
5. Only when evidence shows the interval itself is materially unmanageable, evaluate a bounded
   set of meaningful earlier coherent endpoints. Prefer the latest coherent manageable
   endpoint; do not assume monotonic difficulty or adapt at every intermediate revision.
6. Recalculate after an accepted checkpoint or material new evidence.

Outcomes are simple and explicit: `target_selected`, `assignment_decomposition`,
`earlier_endpoint_selected`, `needs_evidence`, `hold`. The evaluator is deterministic and
bounded; no learning algorithm, global route optimizer, per-commit model call, or complex score
is required. It may skip an unnecessary intermediate fork checkpoint, but never upstream
ancestry. Every accepted advance uses genuine rebase and retains the complete applicable upstream
history.

Acceptance fixtures combine into a small number of meaningful synthetic histories:

- later manageable endpoint vs unnecessary intermediate adaptation;
- transient difficult endpoint followed by a manageable later endpoint;
- large interval with coherent internal assignments;
- materially unmanageable interval with earlier coherent fallback;
- keeper/security preservation in every case.

### 5.5 Simple assignment and adaptation (V04)

The assignment builder consumes existing evidence and produces a deterministic record:

```json
{
  "assignment_id": "asg_...",
  "run_id": "run_...",
  "batch_id": "bat_...",
  "revision": 1,
  "target": {
    "kind": "draft|candidate|repository",
    "id": "draft_... or cand_... or repo_...",
    "repository_identity": "repo_...",
    "authorized_paths": ["..."],
    "checkout": "/authorized/checkout",
    "branch": "forksync/integration"
  },
  "change_summary": ["..."],
  "conflicts": ["..."],
  "contract_id": "contract_...",
  "keeper_ids": ["keeper_..."],
  "restrictions": ["no_git", "no_shell", "no_network", "outside_scope_edit"],
  "validation_command_ids": ["val_..."],
  "acceptance_requirements": ["..."]
}
```

The implementation assignment gives the agent enough information and access to perform the
authorized work. The agent may inspect relevant source and select the engineering solution
inside the scope. Additional planning or prepared edits are used only when a concrete reason
exists. The actual prompt is stored as an artifact and referenced from the assignment/dispatch
record; no separate database entity is introduced merely to name a reasoning step. A materially
changed premise creates a new immutable revision.

For an unresolved rebase, the target is the draft state; for a committed candidate or repair,
it is the candidate/repository identity. The controller, not the agent, owns staging,
continuation, commit, and candidate identity.

### 5.6 Validation, independent review, acceptance (V04)

Validation policy and keeper semantics are operator-owned. The controller executes exact
approved argv in a controlled working directory, preserves real exit codes and raw output, and
records source, profile, and environment identity. Commands are never run through shell
pipelines that mask exit codes. Final validation targets the committed candidate tree; draft
validation is feedback only.

Keepers preserve semantic obligations across upstream changes. Counts, aggregate green suites,
renamed tests, snapshots, and text similarity do not prove preservation. Positive and negative
assertions are required where the keeper requires them. If upstream implements the same
behavior, redundant fork code may be retired only after equivalent keeper behavior is
established.

Applicability uses one simple mechanism: relevant source/dependency/contract/assertion/
environment identity, including deleted files. If applicability is uncertain, rerun the affected
validation. No elaborate proof system is introduced.

A validation-definition change requires operator authority and independent assertion-preserving
approval. A candidate cannot silently change its own acceptance rules.

Independent review uses a fresh read-only session, the exact candidate diff/tree, approved
contract/keepers, evidence, validation results, and open findings. The reviewer verdict is
advisory; the controller decides. A critical finding opens HOLD. Bounded repair prepares a new
assignment revision. Missing mandatory evidence remains unproven.

Eligibility is a controller predicate over the committed candidate, approved contract, complete
keepers, review closure, execution profile, lease, and absence of blocking ambiguity/HOLD. It
does not require the checkpoint row that promotion will create.

### 5.7 One maintenance loop, basic outcomes, and CLI (V05)

`maintenance.py` owns one loop with typed outcomes:

```text
authorize/onboard -> pin target -> select endpoint -> rebase -> adapt
  -> validate -> review -> repair|accept -> next|HOLD
```

Typed outcomes are limited to actionable categories: accepted, needs repair, needs evidence,
needs earlier endpoint, oversized assignment, oversized batch, infrastructure failure, security
failure, genuine product decision, HOLD. Unknown transitions fail closed. Model output cannot
cause a transition.

Basic outcome records are written when supported, associated with the actual execution profile
and selected interval/assignment:

- provider/model/variant/runtime;
- upstream interval and assignment scope;
- accepted progress and checkpoint;
- duration;
- available token/cost observations (null when unavailable);
- repair attempts and human interventions;
- concrete failure category.

Simple independent adjustments use observed outcomes: keep a valid batch while reducing an
oversized assignment; select an earlier endpoint only when interval-level evidence justifies it;
grow the next assignment or batch only after accepted manageable work in the same profile. No
learning algorithm, capability transfer, third budget, or comparative-superiority requirement.
Infrastructure failure, invalid preparation, and slow first edit are not treated as insufficient
engineering capability.

CLI `status` reports project/path verification, active run/target/phase, checkpoint, initial-
acceptance state, current interval/assignment, draft or candidate identity, exact blocking stage,
unresolved obligation, next permitted recovery action, dispatch/operation phase, lease state,
profile identity, and unproven claims without database inspection. Alias-safe leases prevent
concurrent mutation. Project-specific prompts, credentials, evidence, and checkpoints remain
isolated.

### 5.8 Real historical demonstration (V06)

Historical validation is an ordinary maintenance run, not a replay engine. It uses:

- a frozen, reproducible reachable consecutive upstream interval;
- an actually accepted starting upstream/fork pair;
- the complete approved contract/keepers applicable to the starting fork, or an explicitly
  approved derivative contract bound to a reproducible fork fixture;
- revision-appropriate executable validation definitions;
- an explicitly authorized dedicated historical checkout, verified by the controller;
- the operator-selected execution profile;
- independent acceptance through the ordinary path.

Read-only discovery may read an active development checkout but never authorizes destructive
mutation. The operator supplies the dedicated checkout; ForkSync does not automatically create
worktrees. The extended target and approximately 852-commit range are not automatic endpoints.
If mandatory inputs are unavailable, SC-V0-012 remains HOLD. It does not block implementation or
unrelated ordinary runs, but final V0 acceptance cannot PASS without it.

### 5.9 Documentation and final acceptance (V07)

Operator documentation covers configuration, the selected profile, CLI, recovery, trust
boundary, unsupported mechanisms, maintenance policy, and evidence obligations without
hardcoding a project architecture. Final V0 acceptance verifies every active requirement/SC,
keeper coverage, exact checkpoint attribution, security controls, target-first fixtures,
isolation, real historical evidence or honest HOLD, and explicit unproven obligations. Checked
tasks are not acceptance.

## 6. Milestones and Acceptance

| Milestone | Tasks | Acceptance focus |
| --- | --- | --- |
| V02 | V001–V006 | Ordinary prompt path: trusted startup/config isolation, pre-dispatch authorization, durable session/dispatch, current-turn attribution, actual identity, no blind redispatch, credential exclusion, unsupported-mechanism denial, one real protected inference. |
| V03 | V007–V012 | Project identity/target pin/lease, genuine rebase, draft/conflict, controlled commit, promotion/ref-DB recovery, target-first endpoint selection with two controls and five fixture behaviors. |
| V04 | V013–V019 | Contract/keeper import, simple evidence/assignment, implementation, controller validation, keeper preservation, fresh review, repair, real initial and ordinary checkpoint acceptance. |
| V05 | V020–V023 | One autonomous loop, basic outcomes, simple adjustments, CLI/status/recovery, multi-project isolation, synthetic end-to-end, and the complete supported workflow through real protected inference. |
| V06 | V024–V026 | Frozen historical inputs and authorized checkout, ordinary maintenance run, independently accepted advance or HOLD. |
| V07 | V027–V030 | Operator documentation, project-independence audit, final acceptance matrix and honest Convergence/HOLD behavior. |

**Earliest executable product milestone:** V02. It is not yet fork maintenance, but it is the
smallest real product path that can safely execute a protected prompt and recover from
interruption. **First accepted vertical transition:** V04, using real eligibility with the Git and runtime
owners; V05 adds the ordinary autonomous operator-facing maintenance loop.

## 7. Deferred Mechanisms

The following are not built, required, tested for V0 acceptance, or claimed:

- registered command execution, command argument expansion, command-specific overrides,
  callbacks, and plugin authorization;
- implementation-focus profiles, hooks, diagnostics, and incompatibility machinery;
- generalized proposal schemas, independent feasibility layers, exhaustive edit-map validation,
  mandatory first-edit preparation, and comprehensive assignment-version/turn hierarchies;
- capability profiles, measurement-identity admission, calibration transfer, controlled replay,
  comparative baseline superiority, and automatic cognitive-workflow optimization;
- detailed first-edit/repeated-read telemetry and focus-specific diagnostics;
- project move and extended benchmark metrics;
- remote provider routes and broader network-security claims;
- automatic worktree creation, agent Git mutation, and automatic publication.

Deferral is not permission to execute an unsupported mechanism without its protection. It must
be denied or reported unsupported with an actionable result.

## 8. Requirement Coverage

| Active requirements | Architecture owner | Milestone |
| --- | --- | --- |
| FR-V0-001–FR-V0-005 | maintenance, projects, acceptance | V03–V05 |
| FR-V0-010–FR-V0-016 | maintenance selection, evidence | V03 |
| FR-V0-020–FR-V0-030 | runtime, authorization, sessions, config | V02 |
| FR-V0-040–FR-V0-044 | projects, gitops, promotion | V03–V04 |
| FR-V0-050–FR-V0-057 | evidence, assignment, validation, review | V04 |
| FR-V0-060–FR-V0-064 | outcomes, maintenance, config | V05 |
| FR-V0-070–FR-V0-072 | maintenance, CLI, state | V05 |
| FR-V0-080–FR-V0-084 | test/gate practice | V02–V07 |
| FR-V0-090–FR-V0-096 | acceptance, historical run, documentation | V05–V07 |

**Success criteria:** SC-V0-001/003 → synthetic end-to-end and exact attribution; SC-V0-002 →
keeper integrity; SC-V0-004 → dispatch/Git recovery; SC-V0-005–009 → target-first fixtures;
SC-V0-010 → supported-path security and real protected inference; SC-V0-011 → status/isolation;
SC-V0-012 → historical run or honest HOLD; SC-V0-013 → CLI/docs/evidence.

## 9. Unresolved Technical Obligations

| Unknown | Impact | Narrowest check | Fail-closed behavior |
| --- | --- | --- | --- |
| Full trusted configuration-source inventory for the ordinary prompt path | Unauthorized global/project/system sources could alter the profile | Controlled isolated home/config, source inventory, sentinels, dispatch-boundary recheck | Fail closed; no weaker profile |
| Provider authentication under isolated configuration | First real inference could fail or leak credentials | Real inference with credential store/projection; no credential in logs/prompts | HOLD; never fall back to ambient config |
| Actual selected-profile identity | Cannot authorize or verify the V0 demonstration | Real inference; assistant identity fields | Fail closed; no named fallback |
| Current-turn terminal attribution | An earlier turn could be mistaken for a later result | Same-session continuation and restart fixtures; message/export observation | Ambiguous => HOLD; no checkpoint |
| Session-creation idempotency | Recovery may duplicate a session | Caller-supplied ID is correlation only; reconcile before dispatch | Ambiguous => HOLD; never repeat blindly |
| Local route authorization | Local success does not prove remote route trust | Explicit loopback authorization and route controls; do not claim remote trust | Remote unsupported; local only when authorized |
| Rebase topology across the historical interval | Rebase may be impossible on merges/rewrites/missing objects | Read-only ancestry probe; freeze interval; synthetic equivalent | HOLD unsupported topology |
| Historical contract/keeper/validation availability | SC-V0-012 could be vacuous | Freeze complete applicable set; authorized dedicated checkout | HOLD; no synthetic substitute |
| Deleted-file applicability | A deleted source may silently drop a keeper obligation | Include deletions in applicability; rerun affected validation | Uncertain => rerun; never silently waive |
| Unmeasurable hard limit | A limit could be advertised as enforced when it is not | Measure or conservatively enforce; otherwise report unsupported | Block the affected limit mode |

No unresolved item is represented as proven. Each becomes a V0 task, a test, or a HOLD
condition.

## 10. Acceptance Claims Remaining Unproven

- No V0 implementation task has been executed by this revision.
- No first real protected inference through the selected profile has been performed.
- No configuration-source isolation, pre-dispatch authorization, terminal attribution,
  ambiguous-dispatch recovery, or post-execution identity control has been exercised on the
  supported ordinary prompt path.
- No project registration, target pin, lease, rebase, draft capture, controller commit,
  promotion, rollback, or ref/DB reconciliation has been exercised for V0.
- No simple assignment, controller validation, keeper-preservation, fresh review, repair, or
  initial/ordinary checkpoint acceptance has been exercised for V0.
- No target-first fixture has demonstrated the five required behaviors.
- No autonomous synthetic end-to-end run, multi-project isolation, actionable HOLD, or CLI
  recovery scenario has been exercised for V0.
- No historical interval, contract/keeper set, revision-appropriate validation, authorized
  checkout, or independently accepted historical advance has been established.
- No basic outcome measurement, token/cost observation, or human-intervention record has been
  collected.
- No claim is made that deferred mechanisms are implemented, accepted, or waived failures.

These are explicit obligations, not inferred successes.

## 11. Readiness for Tasks

**Ready for Tasks.** The active V0 contract, architecture, data model, and milestones are
sufficient to decompose into coherent implementation slices. Tasks must preserve S00/S01
acceptance and must not reintroduce deferred mechanisms as prerequisites. The first slice after
S00/S01 is V02; target-first selection is delivered in V03 before the first useful maintenance
run; V04 supplies validation/review/acceptance; V05 supplies the autonomous loop; V06 supplies
the real historical demonstration; V07 supplies documentation and final acceptance. No task may
claim runtime, historical, recovery, security, or product acceptance from a checked box or a
model report.
