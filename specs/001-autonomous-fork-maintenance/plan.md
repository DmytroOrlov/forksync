# Implementation Plan: ForkSync Autonomous Fork Maintenance

**Branch**: `main` at `df542824fd23ce9e4d3fe076a0c7fa8948e653d9` (existing operator-authorized checkout; no branch action taken)  
**Feature directory**: `specs/001-autonomous-fork-maintenance`  
**Date**: 2026-12-02  
**Spec**: [spec.md](spec.md) — SHA-256 `0c9dbd8ec3f9ade7b2179c86a8718da4abaa2cea088fba4f85d9afeec33912c1`  
**Constitution**: [.specify/memory/constitution.md](../../.specify/memory/constitution.md) v1.0.0 — SHA-256 `fd1bbb41628e304359661102e4b041708480ece5341941ef4fa8a19591777028`  
**Input**: Approved specification with FR-001–FR-240, SC-001–SC-020, and Clarifications CL01–CL06.

**Planning status**: Architecture design only. P01–P08 correction pass applied; no product scope change. This plan does not authorize or claim implementation, runtime probes, historical replay, acceptance, Analyze, Convergence, or a Git mutation.

## Summary

ForkSync is a small deterministic Python controller that owns durable state, Git transactions, evidence, assignments, validation, independent-review coordination, acceptance, and recovery. Models supply bounded engineering proposals, edits, and findings; they never become controller authority merely because their output is well-formed.

The architecture reduces the reasoning burden of every model-based role: deterministic source extraction, structured assignments, prepared first edits, explicit edit maps, bounded decisions, controller-run validation, structured findings, and fail-closed security gates. The same configured Terra Low profile is usable for planning, implementation, and review. A stronger model is optional configuration, never a prerequisite or hidden fallback.

Implementation is grouped into four buildable slices: FS1 verified OpenCode execution adapter; FS2 durable project/state/Git transaction engine; FS3 evidence-driven semantic maintenance; FS4 adaptive maintenance and historical replay. FS2-foundation is the shared persistence owner required by FS1 dispatch/recovery; FS1 adapter work may proceed in parallel against that interface, but durable recovery is not accepted from an in-memory fake. FS3 consumes FS1+FS2; FS4 consumes FS3. The grouping is a dependency boundary, not authorization to create four oversized assignments; Tasks may split each slice only where workload, dependency, or risk justifies it.

## Technical Context

| Area | Context |
| --- | --- |
| Language/Version | Python 3.15.2. Standard library first. |
| Primary Dependencies | Python standard library only at runtime: `sqlite3`, `tomllib`, `http.client`, `ssl`, `subprocess`, `pathlib`, `hashlib`, `json`, `unittest`. External: Git 2.56.0, an independently installed or controller-managed OpenCode V2 runtime outside maintained repositories, and the operator-approved model provider configuration. No remote LLM SDK or orchestration framework. |
| Storage | SQLite in WAL mode for durable controller state and operation journal; content-addressed artifact directory for evidence, prompts, logs, transcripts, draft snapshots, and acceptance bundles; shared `state/persistence.py` interface used by runtime/Git/evidence/workflow; TOML for operator/project configuration; JSON for contracts and structured model proposals. |
| Testing | `unittest` plus controlled synthetic Git fixtures; adapter contract tests against the real runtime; protected-runtime probes; calibration replay; historical OpenCode replay. Tests preserve real exit codes and do not mask failures through pipelines. |
| Target Platform | macOS arm64 for v1. Linux and Windows are not v1 success criteria. |
| Project Type | Command-line controller and long-running local orchestrator. No GUI. |
| Performance Goals | Bounded progress and termination, not a fixed latency target. No per-turn full-history scan; indexed state reads; bounded evidence bundles; no model call whose only purpose is activity. Hard cost/time/token/retry limits remain safety controls, not capability measurements. |
| Constraints | One configured model across all model-based roles; controller-only Git mutations; no worktrees required; no push/force-push; no candidate-controlled execution authority; no shell interpolation of model or evidence text; no silent trust fallback. |
| Scale/Scope | Multiple independent projects. OpenCode is the initial real benchmark. The approximately 852-commit historical range is an extended benchmark; TLS trust/managed admission is the preferred candidate architecture-transition family, while the exact reachable interval is frozen from Git evidence before the run. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Pre-research assessment | Post-design assessment |
| --- | --- | --- |
| I. Product Contract Sovereignty | **PASS.** The plan preserves FR-001–240 and SC-001–020; no product requirement is reinterpreted or weakened. | **PASS.** Design derives from the specification; unresolved runtime facts remain obligations, not contract changes. |
| II. Evidence Before Implementation | **PASS.** Material source evidence is cited; unresolved runtime and historical facts are explicit. No implementation starts from this plan. | **PASS.** Contracts require evidence identities, applicability, and bounded pre-implementation checks. |
| III. Capability-Proportionate Engineering | **PASS.** The same Terra Low profile is usable for all roles; deterministic preparation reduces model burden; budgets adapt from measured outcomes. | **PASS.** FS1–FS4 are coherent, buildable boundaries; no fixed commit/token definition of capability. |
| IV. Deterministic Authority and Bounded Autonomy | **PASS.** Controller owns state, Git, validation, acceptance, and recovery; model output is proposal data. | **PASS.** Typed outcomes, bounded loops, and HOLD conditions are explicit. |
| V. Fail-Closed Security and Explicit Trust Boundaries | **PASS.** Pre-dispatch authorization, full config-source isolation, command/callback safety, and runtime installation identity are mandatory. | **PASS.** The supported same-user boundary and its residual limitations are explicit; unsupported modes fail closed. |
| VI. Transactional Integrity and Recoverability | **PASS.** Durable intent, operation journal, checkpoint refs, and reconciliation are designed before mutation. | **PASS.** Git and dispatch recovery matrices cover interruption before, during, and after external operations. |
| VII. Independent, Assertion-Preserving Acceptance | **PASS.** Acceptance requires deterministic validation, keeper preservation, and a fresh review context; model PASS text is insufficient. | **PASS.** Acceptance predicate binds candidate tree, contract, runtime, reviewers, and evidence. |
| VIII. Simplicity, Separation of Concerns, and Portability | **PASS.** Standard library, explicit modules, no framework, no duplicate state machine. | **PASS.** Project-specific behavior is configuration/contracts, not hardcoded architecture. |
| IX. Honest Measurement and Reproducibility | **PASS.** Observed, estimated, transferred, stale, and unexecuted states are distinct; non-improving adaptation is reportable. | **PASS.** Calibration and benchmark reporting distinguish actual outcomes from expectations. |
| X. Specification-Driven Governance | **PASS.** Plan artifacts precede Tasks; Clarify is complete; Analyze and Convergence remain separate gates. | **PASS.** Tasks must map to FR/SC/CL coverage; plan does not authorize implementation. |

**Gate result:** PASS. No constitutional violation or waiver is requested. Complexity Tracking is intentionally empty.

## Project Structure

### Documentation

```text
specs/001-autonomous-fork-maintenance/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── operator-interface.md
│   ├── runtime-adapter.md
│   ├── state-git-checkpoint.md
│   ├── evidence-assignment.md
│   ├── validation-acceptance.md
│   └── calibration.md
├── checklists/
│   └── requirements.md
└── tasks.md                  # created by /speckit.tasks; NOT created here
```

### Source code

```text
pyproject.toml                # package metadata and console entry point
src/forksync/
├── cli.py                    # command parsing, output envelope, exit codes
├── config.py                 # global/project/run configuration loading and validation
├── errors.py                 # typed controller errors and fail-closed categories
├── ids.py                    # stable ID generation and content identities
├── projects.py               # project registration, identity, move verification
├── maintenance.py            # top-level controller loop
├── state/
│   ├── persistence.py        # shared durable interface used by all modules
│   ├── db.py                 # SQLite connection, transactions, schema version
│   ├── repositories.py       # typed state repositories
│   ├── journal.py            # operation intent/observation/reconciliation
│   ├── locks.py              # repository-scoped exclusive leases
│   ├── promotion.py          # eligibility/intent/ref/DB promotion
│   └── artifacts.py          # content-addressed artifact store
├── runtime/
│   ├── registration.py       # independent installation/closure identity
│   ├── identity.py           # installation and process observations
│   ├── launch.py             # controlled environment and loopback lifecycle
│   ├── config_isolation.py   # full source inventory and trusted projection
│   ├── readiness.py          # process/plugin/model/command readiness
│   ├── authorization.py      # command/callback/template/profile checks
│   ├── http.py               # authenticated loopback HTTP client
│   ├── sessions.py           # session creation, dispatch, observation
│   └── focus.py              # implementation-focus profile controls
├── gitops/
│   ├── topology.py           # ancestry, HEAD==F0, cleanliness, target resolution
│   ├── draft.py              # conflict/draft capture and identity
│   ├── transaction.py        # intent → rebase → observe → reconcile
│   ├── checkpoint.py         # candidate/checkpoint refs and records
│   └── recovery.py           # crash classification and recovery
├── evidence/
│   ├── collector.py          # deterministic source/impact extraction
│   ├── store.py              # evidence records and artifact references
│   └── applicability.py      # reuse, invalidation, dependency closure
├── assignment/
│   ├── planner.py            # bounded planning context orchestration
│   ├── proposal.py           # structured proposal validation
│   ├── feasibility.py        # material technical feasibility check
│   ├── extract.py            # exact source/range extraction from pinned objects/drafts
│   └── prompt.py             # self-contained inlined assignment assembly
├── validation/
│   ├── policy.py             # trusted validation definitions
│   ├── runner.py             # argv execution, exit codes, raw logs
│   ├── feedback.py           # controller-mediated validation continuation
│   ├── keepers.py            # semantic keeper integrity
│   ├── review.py             # fresh read-only review context
│   └── acceptance.py         # eligibility/acceptance predicate
├── calibration/
│   ├── profiles.py           # capability identity and measurement history
│   ├── adaptation.py         # bounded hold/grow/reduce strategy
│   └── replay.py             # controlled comparison and benchmark reporting
└── workflow/
    ├── machine.py            # one controller-owned state machine
    ├── outcomes.py           # typed transition outcomes
    ├── repair.py             # findings, repair, and progress guards
    └── convergence.py        # mandatory final Convergence

tests/
├── unit/
├── contract/
├── integration/
├── runtime/
├── historical/
└── fixtures/
```

**Structure decision:** A single Python package with explicit module boundaries. `state` is the only durable-state owner; `runtime` is the only OpenCode adapter; `gitops` is the only Git mutation owner; `workflow` is the only orchestration engine. No module may create a competing state store, Git executor, acceptance authority, or workflow engine. FS1 consumes the `state/persistence.py` interface; it must not create a temporary production database or claim durable recovery from an in-memory fake.

## Complexity Tracking

No constitutional violation, waiver, or unjustified complexity is requested. Complexity Tracking is intentionally empty.

## Ownership and Trust Boundaries

| Domain | Owns | Must not own |
| --- | --- | --- |
| Operator-owned contract and policy | Product contract approval, keeper semantics, trust policy, Git authorization, validation policy, maintenance policy, waivers | Routine state transitions, candidate edits, validation results |
| Controller-owned state | Projects, runs, candidates, checkpoints, evidence records, assignments, journal, locks, acceptance decisions | Product requirements, model reasoning |
| Mutable project state | Candidate source, architecture mappings, test implementations, fork integration surface | Trusted configuration, controller database, accepted evidence, checkpoint refs |
| Trusted execution environment | Approved runtime executable, trusted configuration, authorized commands/templates, provider authentication, role profiles | Candidate-controlled configuration, model output, repository content |
| Model outputs | Bounded proposals, planning decisions, edits, findings, explanations | Git mutations, state transitions, acceptance, trust expansion, arbitrary shell |

**Proposal rule:** Model output is parsed into a typed proposal record with an explicit schema version, scope, referenced evidence IDs, permitted action kind, and rejection reason. Unknown fields, unknown actions, paths outside scope, unknown evidence IDs, unsupported model/agent identities, or attempted authority expansion are rejected. A well-formed JSON object is still untrusted data.

**Development bootstrap:** During initial development, the human operator and trusted deterministic scripts may perform controller responsibilities under the Constitution’s bootstrap provision, with the same authorization, evidence, Git, and acceptance rules. This is temporary and is not an operational acceptance exemption or a permanent manual dependency.

### Supported v1 trust boundary

- The controller launches an approved runtime **installation** (independent installation or controller-managed pinned copy) outside every maintained repository. It never uses a mutable candidate-build path for protected work.
- The runtime runs as a child process on loopback with a fresh random password over HTTP Basic auth (`opencode`). The loopback transport is HTTP on `127.0.0.1`; `/api/info` `tlsCaMode` is process-local provider-CA evidence, not proof of the actual inference route.
- The launch uses a controlled environment allowlist and a controller-owned isolated runtime home. Candidate project/ancestor config is disabled. Global config, global `.agents`, global `.claude`, system/MDM sources, instructions, agents, skills, commands, plugins, MCP, provider/endpoint overrides, TLS/CA/proxy overrides, and runtime injection variables are inventoried, authorized, or excluded. A matching command name is not callback authorization.
- The effective configuration manifest and command/callback registry are verified before readiness and again at the dispatch boundary. Watched/mutable source changes re-authorize or fail closed.
- Registered command templates are authorized from trusted source files before dispatch. Command listing alone is not authorization. Plugin/dynamic registrations and delegated/subagent execution remain attributable and authorized.
- Session permissions separate planning, implementation, and review roles. Implementation is shell/Git-denied; it receives validation feedback through a controller-mediated continuation within the same logical assignment. Permissions are application-level controls, not an OS sandbox.
- The controller, not the model, owns Git, validation, draft/candidate identity, acceptance, checkpoint promotion, and recovery.

### Explicitly outside the v1 boundary

- Protection from arbitrary malicious code executing as the same OS user with the same filesystem rights.
- Complete OS sandboxing of candidate tests or model tools.
- Confidentiality against the model provider, a compromised host, or a compromised execution environment.
- Native WSS, MCP, npm, Bun/SEA, Electron, or other connector trust lanes not exercised by the v1 runtime tests.
- Exactly-once command execution where the runtime exposes no idempotency or reconciliation evidence.
- Semantic program equivalence beyond the approved keeper/validation evidence standard.

If a protected mode cannot establish its required pre-dispatch or isolation guarantee, ForkSync fails closed for that mode and reports the concrete incompatibility. It does not silently fall back to a weaker mode.

## Architecture

### 1. Operator interface and durable state

The CLI exposes `doctor`, `init`, `runtime register`, `runtime verify`, `plan`, `run`, `status`, `interrupt`, `resume`, `recover`, and `calibrate replay`. Every command supports a machine-readable JSON envelope and stable exit codes.

Configuration authority is singular: global configuration holds runtime profiles, limits, security policy, and calibration defaults only; it cannot declare projects. Controller-owned project configuration is the sole persistent project authority, selected by `project.active_config_id`. Optional imported contracts are pinned and validated.

`state/persistence.py` is the shared durable interface. SQLite is the only durable state owner; content-addressed artifacts hold large evidence, prompts, logs, transcripts, draft snapshots, and acceptance bundles. A repository-scoped lease prevents concurrent mutation through path aliases. Project identity combines a controller-generated stable ID with a verified repository fingerprint; a path, URL, or target SHA alone is insufficient.

See [contracts/operator-interface.md](contracts/operator-interface.md) and [contracts/state-git-checkpoint.md](contracts/state-git-checkpoint.md).

### 2. Verified OpenCode execution adapter

The adapter:

1. Registers an already independent approved runtime installation or installs a controller-managed pinned copy outside maintained repositories. It verifies the executable, version, owner, and dependency closure; it never authorizes a mutable candidate-build path.
2. Separates the stable runtime installation identity from the ephemeral process observation. PID/process start are launch evidence, not capability-profile identity.
3. Starts the runtime with a fresh password, a controlled environment allowlist, a controller-owned isolated home, a trusted config directory, project config discovery disabled, and a controller-selected loopback port.
4. Verifies `/api/info` PID, version, and `tlsCaMode`; verifies process ownership, executable identity, loopback bind, and dependency closure; rejects missing, invalid, or non-bundled attestation.
5. Inventories all effective configuration sources: global config, global `.agents`/`.claude`, system/MDM, project/ancestor config, instructions, agents, skills, commands, plugins, MCP, provider/endpoint overrides, and runtime/CA/proxy injection. Unauthorized sources fail closed.
6. Waits through distinct readiness stages: installation, process, authenticated info, plugin/model barrier, command registration, profile authorization, dispatch stability.
7. Authorizes the requested role, effective config manifest, command registration source/callback, template, agent, model, reasoning variant, and focus setting before dispatch.
8. Creates a fresh session with a controller-generated ID and role permissions; dispatches one assignment/version per session where practical. Planning/review dispatches do not require an implementation assignment.
9. Observes terminal evidence through `wait`, session state, messages, inbox, and export. HTTP 204/transport success is not terminal evidence.
10. Reconciles ambiguous dispatch using a `dispatch_attempt` that persists `potentially_sent` before the external boundary; never blindly resends.
11. Verifies actual assistant `agent`, `model`, and variant after execution as an additional control. A mismatch is a security failure.

Loopback endpoints used: `/api/info`, `/api/command`, `/api/model`, `/api/session`, `/api/session/:id/command`, `/api/session/:id/prompt`, `/api/session/:id`, `/api/session/:id/message`, `/api/session/:id/inbox`, `/api/session/active`, `/api/experimental/session/:id/wait`, `/api/experimental/session/:id/export`, and `/api/session/:id/interrupt`.

**Configuration isolation:** `OPENCODE_CONFIG_DIR` selects the trusted config directory; both project-disable switches are set. A controller-owned isolated runtime home excludes global `.agents`/`.claude`. System/MDM sources are inventoried and authorized or rejected. Instructions, skills, agents, commands, plugins, MCP, and provider/endpoint overrides are inventoried. The adapter does not rely on `HOME`/`XDG_CONFIG_HOME` alone, and does not assume the internal `global:false` Config option is exposed by the CLI. The config manifest and command registry are rechecked at dispatch; watched/mutable changes re-authorize or fail closed.

**Command authorization:** `GET /api/command` exposes only `name`/`description`. The trusted manifest records registration source, plugin/callback identity, source/template hashes, agent/model/variant, shell-expression presence, allowed roles, and argument policy. A matching name/template hash is insufficient if a plugin or dynamic registration can replace the callback. Delegated/subagent behavior is authorized and attributable.

**Shell interpolation boundary:** Inspected source at `packages/core/src/config/plugin/command.ts` expands arguments before matching shell expressions with ``/!`([^`]+)`/g``. The v1 policy is shell-free authorized command templates only. Arbitrary evidence-bearing assignments use a self-contained plain prompt. A safe opaque token is used only where the authorized template genuinely implements that semantics; a token alone is not a self-contained assignment. No approximate interpreter; no unspecified shell exception. Unsafe required command => incompatible/HOLD.

A negative test uses an inert sentinel file and an argument-originated shell expression. It must prove no side effect. No destructive or credential-exfiltration payload is used.

**Roles, validation feedback, and focus:** Planning, implementation, and review sessions receive distinct permission rules. Review sessions are fresh, read-only, and prohibited from Git or Git-invoking scripts. Implementation is shell/Git-denied; it receives real validation feedback through a controller-run approved definition and a bounded continuation within the same logical assignment/session. A feedback turn does not create a new assignment, slice, planning session, or review. Implementation-focus is a trusted profile setting; the existing plugin/agent mechanism is reused. The first substantive prepared edit remains mandatory where technically justified regardless of focus setting. Positive/negative controls verify hook application/isolation. An unenforceable permission or feedback policy fails closed.

See [contracts/runtime-adapter.md](contracts/runtime-adapter.md).

### 3. Git transaction and checkpoint engine

The controller owns every mutating Git command. Agents edit files; they do not stage, commit, rebase, reset, checkout, switch branches, create worktrees, or mutate refs.

Ordinary integration uses genuine rebase on an explicitly authorized dedicated checkout and integration branch. Before mutation, the controller verifies repository identity, clean tree, `HEAD == F0` for the accepted fork checkpoint, ancestry, target pin, lease, and process-tree safety; records intent and expected old/new refs; then creates backup refs. A clean checkout on the right branch is insufficient if HEAD has moved. The ordinary topology is:

```text
accepted pair (U0, F0) -> proposed coherent upstream endpoint U1
integration branch at F0
git rebase --onto U1 U0
```

The illustrative command is not assumed valid for arbitrary topology. Merge commits, non-ancestor targets, upstream rewrites, missing objects, dirty state, unsupported checkout topology, ambiguous repository identity, or unreconciled prior owner/child processes enter HOLD.

During an unresolved rebase, HEAD is not the final candidate and no final tree exists. The controller captures an immutable **draft state**: HEAD, branch, rebase state, conflict paths, index-stage blob identities, and worktree snapshot hashes. Conflict-repair assignments bind to that draft; the controller stages/continues and records each Git action before execution. An authorized edit changes the draft identity; it does not invalidate the logical assignment. Unexpected changes invalidate affected evidence or HOLD.

After rebase completion and semantic repair, the controller commits the exact candidate tree. Final validation/review bind to that committed candidate; draft tests are feedback only. If the tree changes, affected evidence is invalidated. Untracked/generated files that affect validation are declared and committed or excluded; unknown dirty state blocks promotion.

Promotion is staged separately: eligibility → durable intent with expected old/new refs → checkpoint ref → observed ref → SQLite checkpoint/run commit → accepted. There is no shared atomic transaction between Git and SQLite; an existing ref alone is not acceptance. A lease remains effective until the prior owner and surviving child processes are inactive or reconciled; expiry/dead PID alone is not takeover authority.

Git execution uses an isolated home/config, no shell, no hooks/signing/editors/autostash/submodule recursion, and no inherited credential/helper/external-driver execution. The minimal supported topology is rebase on the authorized checkout. `rerere` is disabled for ordinary acceptance or used only as a non-authoritative hint. Push/force-push remain disabled.

`state/persistence.py` journals intent/observation; recovery classifies intended, started, completed, failed, ambiguous, and reconciles before replay.

See [contracts/state-git-checkpoint.md](contracts/state-git-checkpoint.md).

### 4. Evidence collection and assignment preparation

Deterministic code collects:

- old upstream, accepted fork, and proposed upstream identities;
- changed paths, conflicts, renames, deletions, API/caller impacts, architecture owners, tests, keepers, and prior findings;
- exact source excerpts and line ranges from pinned Git objects;
- for unresolved rebases, the exact draft state: HEAD, rebase state, conflict paths, index-stage blobs, and worktree snapshot hashes;
- dependency and applicability metadata.

The planning model receives a bounded evidence bundle and returns a structured proposal: affected contracts/keepers, architecture owners, edit map, decisions, feasibility, uncertainties, validation plan, slice decomposition, and a first-edit proposal. The controller extracts/inlines referenced source itself; the planner is not asked to reproduce large source fragments.

Two checks are separate:

1. **Deterministic integrity/mechanical applicability:** exact source/draft identity, paths, ranges, hashes, APIs, scope, first-edit preconditions.
2. **Material technical feasibility:** the selected architectural decision is consistent with relevant owners, APIs, callers, invariants, and dependencies. Use existing evidence, deterministic checks, or a bounded independent checking context as risk requires. Trivial mechanical changes do not require a second model pass; a structurally valid proposal is not assumed semantically valid.

The assignment is self-contained with necessary source excerpts inlined, exact scope, contract/keeper IDs, edit map, first substantive ready-to-apply edit, subsequent locations/decisions, invariants, positive/negative assertions, validation commands, acceptance criteria, and permitted local investigation. Attachments may supplement but never replace material inline evidence or require renewed discovery. Only the first edit is preimplemented where technically justified; deterministic mechanical changes may use full patches. A whitespace/comment-only "first edit" is rejected.

Delivery prefers a controller-prepared plain prompt for arbitrary evidence-bearing assignments. Registered command delivery is used only with a shell-free authorized template and an argument mechanism that genuinely carries the assignment; a safe opaque token alone is not a self-contained assignment. A required command without safe delivery is incompatible/HOLD. After prerequisite checks, the first substantive action is the prepared edit.

Implementation is shell/Git-denied. It receives real validation feedback through a controller-run approved definition and a bounded continuation in the same logical assignment/session. Initial assignment, validation-feedback turns, local investigation, and repair remain one logical assignment with multiple versions/turns; no new planning session, slice, or review is created. Intermediate draft tests are feedback, not final acceptance. Evidence insufficiency, invalid first edit, architectural invalidation, implementation defect, overload, inefficiency, and review failure are separate outcomes.

See [contracts/evidence-assignment.md](contracts/evidence-assignment.md).

### 5. Validation, independent review, and acceptance

Validation definitions are operator-owned and candidate-independent. The controller executes exact argv in a controlled working directory, preserves exit codes and raw output, and records source/runtime/environment identities. Commands are not run through shell pipelines that can mask exit codes. Draft-target validation is feedback; final eligibility requires the committed candidate tree and revision-appropriate validation definitions.

Keepers preserve semantic obligations across changing upstream owners. Test counts, aggregate green suites, renamed tests, and text similarity do not prove preservation. The controller checks keeper identity, polarity, validation selector, and negative controls; relocated/adapted tests require an explicit old-to-new semantic mapping. Candidate-controlled validation commands or acceptance configuration are rejected.

Independent review uses a fresh review context with read-only permissions and a self-contained evidence bundle. Findings are structured. The reviewer's prose verdict is advisory; the controller decides.

Acceptance separates **eligibility** from **promotion**. Eligibility depends on the actual committed candidate, approved contract, complete keepers, independent review closure, runtime installation, no blocking ambiguity/HOLD, and current lease; it does not require the checkpoint row that promotion will create. Promotion records durable intent and expected old/new refs before mutating Git, creates/observes the checkpoint ref, commits the SQLite checkpoint/run, and only then marks accepted. An existing ref alone is not acceptance. HOLD closure reviews changed evidence only. Final Convergence is a distinct mandatory gate.

See [contracts/validation-acceptance.md](contracts/validation-acceptance.md).

### 6. Adaptive capability calibration

Capability profiles are keyed by the stable execution profile and runtime **installation** identity, not a PID/process instance. Provider, model, reasoning variant, workflow, agent, focus, and relevant project characteristics are part of identity. Batch and slice budgets are separate.

Workload scopes are represented by affected seams/contracts, architecture owners, API/caller impact, conflict complexity, dependency/coupling, security/concurrency boundaries, evidence/context size, slice count, and validation surface. Commit count is a feature, never the sole estimate. Candidate batches are reachable coherent consecutive endpoints, ordered by coherence, seam/contract risk, coupling, evidence/keeper coverage, expected slices, and safety boundaries. A transiently broken intermediate revision may be skipped only by selecting a later coherent endpoint with recorded evidence.

The initial strategy is a bounded, configurable policy:

- **Hold** when samples are insufficient, outcomes are mixed, or failure is preparation/evidence/infrastructure/transient-upstream/review.
- **Grow** after sufficient accepted evidence in the same feature class: accepted checkpoint/keepers, no established overload, completed planned work, stable profile, and a larger coherent scope that remains manageable. Growth selects scope, not a fixed commit/token number.
- **Reduce/decompose** on repeatable scope-attributable overload: incomplete authorized work, repeated scope-related repair, context exhaustion, or coupled validation failures. Decompose the slice; reduce the batch only when coupling/interval itself is the cause.
- **Unknown** capability uses the smallest coherent safe scope or declared conservative initial scope; it does not guess from names/benchmarks.
- **Invalidate** measurements when execution profile/runtime installation or relevant project characteristics change.
- **Transfer** only provenance-labeled estimates from a compatible shared profile; never project content or direct measurements.

Execution diagnostics record time/tokens before the first substantive edit, repeated reads/planning, planned-action completion, unresolved planned work, corrective/feedback rounds, and accepted-slice cost where supported. Unavailable metrics are explicit. A hard limit that cannot be measured or conservatively enforced is reported unsupported/blocked, not advertised as effective.

A controlled replay compares this strategy with a static initial conservative baseline on the same fixtures and reports accepted progress, recurring cost, human intervention, and non-improving cases. Tasks select numeric defaults/fixture sizes; no AIMD, fixed coefficient, ML predictor, or separate adaptation engine is required.

See [contracts/calibration.md](contracts/calibration.md).

### 7. Controller workflow

One state machine owns the run. High-level loop:

```text
accepted checkpoint
  -> select coherent upstream interval
  -> collect impact evidence
  -> mechanical rebase
  -> classify adaptation need
  -> prepare coherent slices
  -> implement
  -> deterministic gates
  -> independent review
  -> targeted repair or acceptance
  -> update calibration
  -> next interval
  -> final Convergence
```

Typed outcomes include: accepted; needs targeted repair; needs more evidence; needs local investigation; needs architectural replanning; oversized slice; oversized/coupled batch; infrastructure failure; transient upstream defect; unresolved admission; genuine product decision; exhausted bounded recovery; security failure; HOLD.

A batch/slice may target a controller-captured draft during conflict resolution/repair; final acceptance always targets the committed candidate. A logical assignment may span an initial turn, validation-feedback turns, local investigation, and repair without creating a new slice/planning/review context. Intermediate draft validation is feedback.

A mechanically clean interval may bypass implementation only when evidence establishes that no adaptation is needed; it never bypasses validation or acceptance. Repair loops have explicit progress and termination conditions. Repeating an identical failed assignment without new evidence or a changed strategy is prohibited. Promotion is a separate `eligible → intent → ref_created → committed → accepted` sequence; eligibility never depends on the checkpoint row it is about to create.

### 8. Spec Kit integration

ForkSync supports actual registered OpenCode commands when authorized and safe, and trusted plain prompts when not. The ForkSync project currently registers `speckit.constitution`, `speckit.specify`, `speckit.clarify`, `speckit.plan`, `speckit.tasks`, `speckit.analyze`, `speckit.implement`, `speckit.checklist`, and `speckit.converge`. It does not currently register `speckit.slice-review` or `speckit.slice-close-hold`; those are supported where a project actually configures them. Missing `speckit.implement` is not a runtime defect.

The external Spec Kit workflow engine is not a mandatory runtime dependency. Its workflow does not wire Clarify, Analyze, independent slice review, HOLD closure, or Convergence, so ForkSync does not assume the workflow engine implements its governance policy. Where a project lacks a slice-review or close-hold command, ForkSync uses the approved review role with a trusted plain prompt or a minimal project-local command definition; it does not invent runtime support. ForkSync distinguishes full Spec Kit development from the narrower approved maintenance workflow.

### 9. Historical OpenCode replay

The historical benchmark uses three distinct acceptance layers:

- **Layer A** — synthetic integration and fault injection.
- **Layer B** — actual protected-runtime execution with the configured Terra Low model.
- **Layer C** — independently accepted historical OpenCode advancement.

Historical candidate inputs are the feature 016 maintenance artifacts associated with the historical fork tip `75eac78b27f20096e95b832034208aab0882693f`; the hashes below are working-tree content identities and must be re-bound to historical blob identities before acceptance. The supplied static evidence confirms upstream base `7828491cc9d8e482eda4f7ca7bb2287fdbecca00` is an ancestor of the extended target `9e65f320a08ceb93528a22d718a4b3504a6a09b5`; fork provenance commits are `89d58e32b3`, `e3bf79ba28`, `f77f69205a`, and `75eac78b27`:

- `/Users/do/git/opencode/specs/016-upstream-contract-preservation/maintenance/fork-contract.md` — SHA-256 `c4473be0493286b89ad67ea14231f1a1994c2018406ce7ca3b86dd9fc9012f4b`;
- `/Users/do/git/opencode/specs/016-upstream-contract-preservation/maintenance/fork-keepers.md` — SHA-256 `2587cc3f47e45f5aca6d001de9d4384fd484677a68716b5b5d1dc4030c24bc6f`;
- `/Users/do/git/opencode/specs/016-upstream-contract-preservation/maintenance/fork-seams.md` — SHA-256 `9796a5fccf367a09583c4b17a54c7928f25392a1ee6828913f6cf38edc9b2017`.

These artifacts are DRAFT and not active authority. The paths are development evidence, not production constants. TLS trust/managed admission is the **preferred candidate architecture-transition family**, not an already established bounded upstream interval. S2 is a feature 016 implementation slice label, not a verified consecutive upstream commit range.

Before a run, a read-only Git evidence step must select and freeze:

1. the exact reproducible reachable consecutive upstream interval;
2. the exact accepted starting upstream/fork pair;
3. the exact benchmark target, separate from the extended target;
4. the complete approved contract applicable to that starting fork;
5. all applicable keepers, including other fork features affected by the interval;
6. revision-appropriate executable validation definitions and evidence-reuse applicability.

A smaller approved derivative benchmark contract must be explicitly bound to a reproducible fork fixture and operator approval; it must not silently narrow the full historical fork contract. Do not declare the entire fork accepted because TLS keepers passed. Do not assume final feature 016 test commands exist or mean the same at the historical starting checkpoint. Preserve semantic assertions while allowing revision-appropriate validation definitions.

The bounded replay uses the frozen benchmark endpoint, not `9e65f320a0...`. The extended target remains a separate extended benchmark. If the exact interval, contract activation, starting checkpoint, or keeper evidence is unavailable, SC-019 remains **HOLD**; it is not replaced by a synthetic PASS. This does not block FS1–FS3. No interval, checkpoint, or keeper result is fabricated.

## Proposed Implementation Grouping

| Group | Coherent outcome | Depends on | Required executable evidence |
| --- | --- | --- | --- |
| **FS1 — Verified OpenCode execution adapter** | Runtime registration/launch, installation/process identity, config-source isolation, readiness, command/callback authorization, safe delivery, role permissions, validation feedback, focus, dispatch/observation/recovery. | FS2-foundation for durable dispatch/recovery acceptance; adapter work may proceed in parallel against the same persistence interface. | Runtime adapter contract tests; actual protected inference; source/env/global-home sentinels; shell sentinel; focus isolation; validation feedback; ambiguous-dispatch recovery. |
| **FS2 — Durable project/state/Git transaction engine** | Internal foundation: shared persistence interface, SQLite schema, artifacts, journal, leases, dispatch attempts; then project identity, target pin, draft/Git transaction, checkpoint promotion, rollback, crash recovery, CLI lifecycle. | None. `FS2-foundation` lands before FS1 recovery acceptance; `FS2-Git` follows. | Foundation contract tests; synthetic repository lifecycle; draft/conflict; crash matrix at external/DB boundaries; alias/child-process lease; promotion ref/DB reconciliation; project move. |
| **FS3 — Evidence-driven semantic maintenance** | Impact evidence, draft/Git-object evidence, architecture mapping, structured planning, semantic feasibility, assignment versions/turns, first edit, validation feedback, implementation, independent review, repair, HOLD, acceptance. | FS1, FS2. | Synthetic fork-feature migration; conflict draft; keeper preservation; prepared-first-edit; failed-test feedback/correction; exact candidate binding; evidence reuse; draft-vs-candidate acceptance. |
| **FS4 — Adaptive autonomous maintenance and historical replay** | Calibration, separate budgets, scope ordering, diagnostics, bounded adaptation, complete workflow, calibration replay, frozen historical interval, Convergence. | FS3. | SC-001 synthetic end-to-end; SC-008 controlled replay; SC-017 protected runtime; SC-019 frozen historical interval or HOLD; benchmark reporting. |

FS1 and FS2 are not fully independent. FS2-foundation is the shared durable owner required by FS1 dispatch/recovery; FS1 must not create a competing temporary production database, and durable recovery is not accepted on an in-memory fake. FS1 adapter work may proceed in parallel once the persistence interface exists. FS3 must not duplicate state/runtime/Git owners. FS4 must not create a second workflow engine. Tasks may split a group only where a coherent outcome remains buildable and independently validatable; do not create one task per FR.

## Unresolved Technical Obligations

| Unknown | Impact | Available evidence | Narrowest required check | Blocked obligation | Fail-closed / fallback |
| --- | --- | --- | --- | --- | --- |
| Full effective-config source inventory | Global `.agents`/`.claude`, system/MDM, instructions, skills, agents, commands, plugins, MCP, provider/endpoint overrides can affect the profile | `discovery.ts` derives global config, `.agents`, `.claude` from `global.config`/`global.home`; `server-process.ts` exposes only some switches; internal `global:false` not assumed exposed | Controlled isolated home + trusted config + project disable + source inventory + sentinels for every source; verify config manifest before/after readiness and at dispatch | FR-112, FR-115, FR-125, FR-145, SC-007 | Fail closed for protected modes; no silent weaker profile |
| Controlled launch environment | Inherited proxy/TLS/CA/runtime/config overrides can redirect trust or execution | Source-confirmed env switches; ambient env risks | Explicit allowlist; block arbitrary `OPENCODE_*`, proxy, TLS/CA, NODE/BUN, credential/helper, runtime injection | FR-108–FR-127, SC-007 | Fail closed; no ambient inheritance |
| Runtime independent of candidate builds | A path inside the maintained repo can be overwritten by a candidate build | Development fixture is inside OpenCode repo | Independent install or controller copy outside repo; verify executable + dependency closure; never launch candidate path | FR-116, FR-117, SC-017 | Reject/re-register; HOLD |
| Runtime installation vs process identity | PID/start churn would invalidate measurements or hide replacement | `/api/info` PID; installation hash | Separate stable installation/closure identity from process observation; restart unchanged vs replacement controls | FR-032, FR-117, SC-008 | Replacement requires new trust evidence; restart preserves profile |
| Command/callback/plugin/dynamic provenance | A matching name/template hash can be replaced by another registration mechanism | `GET /api/command` only name/description; plugin/dynamic command source | Manifest registration source/plugin/callback; registry stability through dispatch; delegated/subagent authorization | FR-128, FR-130, FR-145 | Reject unknown callback/registration; plain prompt; HOLD |
| Shell interpolation through arguments | Argument-origin shell expression executes before prompt | ``shellRegex = /!`([^`]+)`/g``; expansion before shell | Shell-free templates only; inert sentinel; no token-only self-contained claim | FR-120, FR-145, SC-007 | Reject unsafe template/argument; plain prompt; incompatible mode |
| Session permission + validation feedback | Shell-denied implementation still needs test/compiler feedback; review must be read-only | `session.create` permissions; prompt continuation endpoints | Real allow/deny/review tests; controller-run approved validation + bounded same-assignment continuation | FR-069–FR-074, FR-157, FR-158, FR-179, FR-184 | Fail closed if enforcement/feedback unsupported |
| Dispatch attempt phase/terminal evidence | Command endpoint has no caller message ID; HTTP 204 is not completion; crash can lose “not sent” proof | `session.command` NoContent; prompt `SessionInbox.User`; wait/messages/export | Persist `potentially_sent` before boundary; drop connection/restart; reconcile; never resend | FR-146–FR-155, SC-005 | Ambiguous => HOLD; no checkpoint |
| Draft/conflict identity | Unresolved rebase has no final tree; conflict-marked file content is not a Git blob | Git rebase/index/worktree source; synthetic conflict fixture | Capture draft HEAD/rebase/index/conflict/worktree snapshot; bind assignment; validate final committed candidate | FR-042, FR-053, FR-068, FR-070, SC-011 | No final tree => draft; no final acceptance |
| Checkpoint promotion ordering and ref/DB reconciliation | Eligibility, ref, and DB cannot be one atomic transaction; circular predicate | Git refs + SQLite; promotion source | Eligibility before checkpoint row; intent before ref; expected old/new; reconcile ref created/DB missing and DB/ref missing | FR-165, SC-004, SC-006 | Existing ref alone not acceptance; ambiguity => HOLD |
| Lease/child process safety | Expired lease/dead controller PID does not prove children inactive | Process observation; lease design | Hold lease until owner + surviving child inactive/reconciled; child-running crash test | FR-160, FR-174, SC-006 | No concurrent mutation until reconciled |
| Controlled Git execution boundary | Hooks/signing/drivers/editor/autostash/submodule/config/env can alter behavior | Git 2.56 behavior; repo config | Isolated Git config, no hooks/signing/editor/autostash/submodule recursion; explicit argv; controlled env | FR-156–FR-171, SC-006 | Unsupported policy/topology => HOLD |
| Material technical feasibility | Mechanical applicability is not semantic feasibility | Evidence/API/caller sources; bounded planning | Deterministic consistency checks or bounded independent check proportional to risk | FR-053, SC-011 | Reject/needs evidence; no false “verified” |
| Literal inline evidence and delivery | Attachments/token-only command do not make a self-contained prompt | FR-065; prompt/command source | Controller extracts/inlines material excerpts; plain prompt preferred; shell-free command only with real delivery | FR-058–FR-068, SC-011 | Incompatible command => plain prompt or HOLD |
| Actual Terra Low identity and provider auth | Cannot authorize/verify required profile; isolated config may lose auth | `/api/model`, assistant messages; runtime credential store | Dynamic unambiguous selection; real inference; credential source without logging secrets | FR-108–FR-112, FR-136, SC-017 | Fail closed; no named fallback |
| Process-local CA attestation vs route proof | `/api/info` does not prove provider traffic path | `server-info.ts`; process TLS source | Positive/negative route controls; actual inference | FR-118, FR-126, SC-007 | Do not claim route; HOLD |
| Focus hook actual application/isolation | Requested focus may be ineffective or leak via global sources/command override | Plugin source matches `event.agent`; command callback can switch | Hook marker; planning/review/global-home/disabled negatives; command override | FR-087–FR-090, SC-012 | Fail closed if profile indistinguishable |
| Git topology across historical range | Rebase may fail on merges/rewrites/missing objects | Historical pins; no replay | Read-only ancestry/topology probe; synthetic equivalent; freeze interval | FR-161, FR-168, FR-169, SC-019 | HOLD unsupported topology |
| Historical contract/interval/complete keeper evidence | SC-019 cannot be claimed from an implementation-slice label or TLS-only keepers | Feature 016 artifacts DRAFT; pins; candidate commands | Select exact reachable consecutive interval; freeze start/endpoint/contract/all keepers; revision-appropriate validation | FR-231, SC-019 | HOLD; no synthetic/partial PASS |
| Validation environment confinement | Candidate tests execute code; same-user access remains | Spec excludes OS sandbox | Minimal env/no provider creds; explicit residual risk | FR-121–FR-123 | No sandbox claim; fail closed for required confinement |
| Diagnostics/token-cost/hard limits | Some telemetry unavailable; unmeasurable limit cannot be enforced | Session/assistant optional fields | Record available diagnostics; unavailable explicit; unsupported hard limit blocked | FR-091–FR-095, FR-232, SC-008 | Do not invent metrics or claim enforcement |
| macOS process ownership | Runtime identity could be spoofed | `/api/info` PID; OS process table | Compare PID/UID/start/executable | FR-112, SC-007 | Fail closed |
| Session create idempotency | Recovery may duplicate sessions | `session.create` optional `id` | Duplicate-create probe | FR-146, FR-149 | Ambiguous => HOLD |
| Exact candidate tree incl. untracked/generated | Validation could bind to a different tree | Git tree; worktree | Clean-tree; declared manifest; post-validation recheck | FR-165, FR-177, SC-004 | Reject/invalidate |

No unresolved item is represented as proven. Each becomes an executable FS1–FS4 obligation or a HOLD condition.

## Requirement-Family Coverage

| Requirements | Architecture owner | Contract | Primary validation |
| --- | --- | --- | --- |
| FR-001–FR-018 | workflow, gitops, validation, acceptance | state-git-checkpoint; validation-acceptance | SC-001–SC-006; synthetic integration |
| FR-019–FR-038 | calibration | calibration | SC-008, SC-017; controlled replay |
| FR-039–FR-057 | evidence | evidence-assignment | SC-013; evidence reuse/invalidation |
| FR-058–FR-078 | assignment, execution | evidence-assignment; runtime-adapter | SC-011, SC-015; prepared-first-edit tests |
| FR-079–FR-095 | runtime/focus, config | runtime-adapter; operator-interface | SC-012; focus positive/negative |
| FR-096–FR-107 | config, projects, workflow | operator-interface; state-git-checkpoint | Contract/state tests; keeper mapping |
| FR-108–FR-127 | runtime, authorization, config isolation | runtime-adapter | SC-007, SC-017; security controls |
| FR-128–FR-145 | runtime adapter, Spec Kit integration | runtime-adapter; operator-interface | SC-014, SC-017; command expansion/identity |
| FR-146–FR-155 | runtime sessions, dispatch attempts, state journal | runtime-adapter; state-git-checkpoint | SC-005; dispatch-attempt recovery |
| FR-156–FR-174 | gitops, state | state-git-checkpoint | SC-006; crash/recovery matrix |
| FR-175–FR-194 | validation, review, acceptance, workflow | validation-acceptance | SC-002–SC-004, SC-018; keeper/review tests |
| FR-195–FR-211 | projects, state, config | operator-interface; state-git-checkpoint | SC-009; multi-project/move tests |
| FR-212–FR-224 | CLI, workflow, errors | operator-interface | SC-016, SC-020; CLI/status/exit codes |
| FR-225–FR-239 | runtime adapter, calibration, historical replay | runtime-adapter; calibration; quickstart | SC-010, SC-017, SC-019 |
| FR-240 | module boundaries/config | all contracts | Portability/independence review |

**Success criteria:** SC-001/SC-004/SC-006 → FS2/FS3 synthetic; SC-002/SC-003/SC-018 → validation/review; SC-005 → adapter recovery; SC-007 → runtime security; SC-008 → calibration replay; SC-009 → project isolation; SC-010/SC-019 → historical benchmark; SC-011/SC-013/SC-015 → evidence/assignment; SC-012 → focus; SC-014 → command adapter; SC-016 → operator/status; SC-017 → protected runtime; SC-020 → complete CLI.

**Clarifications:** CL01 → FR-210/SC-009 and calibration transfer; CL02 → SC-008 and calibration; CL03 → SC-001/SC-017/SC-019 and historical replay; CL04 → FR-112/125/136/145 and runtime authorization; CL05 → plan/checklist semantics; CL06 → FR-066, assignment first-edit scope, and SC-011.

**Plan corrections:** P01 → full config-source inventory/controlled environment/callback stability; P02 → independent runtime installation/closure identity; P03 → controller-mediated validation feedback; P04 → draft/conflict vs committed candidate identity; P05 → eligibility/intent/ref/DB promotion ordering and Git execution policy; P06 → semantic feasibility, literal inline evidence, shell-free delivery; P07 → historical interval frozen from actual Git evidence, full applicable contract/keepers; P08 → shared persistence interface, assignment versions/turns, dispatch-attempt phases, diagnostics/adaptation.

## Acceptance Claims Remaining Unproven

- No source code, schema migration, CLI, or test suite has been implemented.
- No OpenCode runtime launch, independent installation/closure verification, TLS/CA attestation, readiness, command expansion, or inference has been executed.
- No actual Terra Low model identity, provider authentication under isolated config, or provider-route behavior has been established.
- No global `.agents`/`.claude`, system/MDM, project/ancestor, plugin/dynamic command, instruction, skill, MCP, or environment sentinel has been executed.
- No registered-command shell sentinel, callback-stability, session-permission, or controller-mediated validation-feedback control has been executed.
- No ambiguous dispatch, `potentially_sent` recovery, terminal observation, or restart reconciliation has been exercised.
- No draft/conflict capture, conflict-repair assignment, rebase continuation, or draft-to-candidate transition has been exercised.
- No Git rebase, checkpoint eligibility/intent/ref/DB promotion, rollback, child-process lease, or crash recovery has been exercised.
- No synthetic end-to-end maintenance, keeper preservation, independent review, or HOLD closure has been exercised.
- No calibration replay, diagnostics classification, or SC-008 comparison has been run.
- No historical OpenCode interval has been independently accepted; the full contract/keeper set, exact start pair, and frozen benchmark endpoint remain prerequisites.
- No multi-project isolation, move, alias-lock, or cross-project transfer control has been exercised.
- No performance, cost, token, or human-intervention measurement has been collected.

These are explicit obligations, not inferred successes.

## Readiness for Tasks

**Ready for Tasks with explicit HOLD conditions.** The architecture, state model, contracts, and validation guide are sufficiently specified to decompose into coherent implementation slices. Tasks must preserve the FS2-foundation → FS1 recovery and FS1/FS2 → FS3 → FS4 dependency ordering, map work to the requirement families above, and carry every unresolved obligation as a test or HOLD condition.

Tasks must not claim runtime, historical, recovery, draft/promotion, or security acceptance. The first implementation slice must establish the shared persistence foundation and FS1 runtime adapter controls before protected autonomous work is treated as available.
