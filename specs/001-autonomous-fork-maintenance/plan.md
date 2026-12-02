# Implementation Plan: ForkSync Autonomous Fork Maintenance

**Branch**: `main` at `df542824fd23ce9e4d3fe076a0c7fa8948e653d9` (existing operator-authorized checkout; no branch action taken)  
**Feature directory**: `specs/001-autonomous-fork-maintenance`  
**Date**: 2026-12-02  
**Spec**: [spec.md](spec.md) — SHA-256 `0c9dbd8ec3f9ade7b2179c86a8718da4abaa2cea088fba4f85d9afeec33912c1`  
**Constitution**: [.specify/memory/constitution.md](../../.specify/memory/constitution.md) v1.0.0 — SHA-256 `fd1bbb41628e304359661102e4b041708480ece5341941ef4fa8a19591777028`  
**Input**: Approved specification with FR-001–FR-240, SC-001–SC-020, and Clarifications CL01–CL06.

**Planning status**: Architecture design only. P01–P08 and the targeted independent-Analyze remediation (A01–A10) are applied, including operator-directed R01 capability-proportionate preparation and calibration. No product scope change. This plan does not authorize or claim implementation, runtime probes, historical replay, acceptance, Analyze, Convergence, or a Git mutation.

## Summary

ForkSync is a small deterministic Python controller that owns durable state, Git transactions, evidence, assignments, validation, independent-review coordination, acceptance, and recovery. Models supply bounded engineering proposals, edits, and findings; they never become controller authority merely because their output is well-formed.

The architecture reduces the reasoning burden of every model-based role: deterministic source extraction, structured assignments, prepared first edits, explicit edit maps, bounded decisions, controller-run validation, structured findings, and fail-closed security gates. The same configured Terra Low profile is usable for planning, implementation, and review. A stronger model is optional configuration, never a prerequisite or hidden fallback.

The workflow is designed to remain useful as coding models improve: it does not encode the limitations of the current reference model into permanent state-machine stages, mandatory model-call counts, artificial slice-size ceilings, or fixed prompt verbosity. Mandatory engineering and operational guarantees never vary with model capability. The amount of semantic planning, decomposition, evidence interpretation, prompt preparation, feasibility checking, optional investigation, and corrective replanning is proportionate to the actual task, available evidence, demonstrated model capability, and engineering risk. One controller-owned workflow uses conditional work based on evidence and actual need, not multiple competing workflow engines.

Implementation is grouped into four buildable capability families: FS1 verified OpenCode execution adapter; FS2 durable project/state/Git transaction engine; FS3 evidence-driven semantic maintenance; FS4 adaptive maintenance and historical replay. The executable slice order is S00 foundation → S01 non-inference compatibility → S02 first authorized inference/security → S03 FS1 completion; S00 → S04 Git core → S05 promotion/recovery; S06 requires S00/S02/S04; S07 requires S03/S05/S06; S08 requires S07; S09 requires S08 and the applicable accepted foundations; S10 historical execution requires S09 plus frozen historical prerequisites; S11 implementation/reporting may proceed after S09 while historical acceptance is pending, but final Convergence requires all mandatory evidence including SC-019. FS2-foundation is the shared persistence owner required by FS1 dispatch/recovery; FS1 adapter work may proceed in parallel against that interface, but durable recovery is not accepted from an in-memory fake. The grouping is a dependency boundary, not authorization to create four oversized assignments; Tasks may split each slice only where workload, dependency, risk, or independent acceptance justifies it.

## Capability-Proportionate Preparation and Calibration (R01)

R01 is an operator-directed architectural refinement, distinct from the independent Analyze findings. It keeps ForkSync an autonomous fork-maintenance controller rather than a prompt factory or a permanent workaround for today's weaker models.

### Mandatory engineering and operational guarantees

These remain required independently of model name, benchmark score, confidence, or successful prior runs: operator ownership of product requirements and mandatory assertions; authorized Git operations; stable repository, runtime, project, and candidate identities; protected runtime execution and trust policy; transactional recovery and durable state; accepted checkpoint preservation; actual validation and real exit-code evidence; keeper and negative-assertion preservation; applicable independent acceptance; bounded resource consumption and termination; honest handling of unproven obligations. A more intelligent model does not establish that these guarantees have been satisfied.

### Capability-dependent cognitive assistance

Semantic planning, decomposition, evidence interpretation, prompt preparation, independent feasibility checking beyond sufficient evidence, optional investigative passes, and corrective replanning are proportionate to the task, evidence, demonstrated capability, and risk. Preserve the specification and CL06. Every implementation assignment still requires sufficient verified evidence, authorized scope, concrete edit locations, required invariants, decisive assertions, validation criteria, and a directly executable first substantive edit where technically justified. A simple assignment may satisfy these obligations through a concise deterministically prepared prompt; a complex assignment may require substantially more technical evidence and bounded planning.

Do not require a separate model call solely to assemble a prompt from established information, a separate model planning session where an adequate technical decision is already established, repeated independent semantic checks when existing applicable evidence is sufficient, or a separate model session for deterministic mechanical changes. Do not require the preparation role to implement the entire slice. Do not equate prompt length, planning iterations, or agent count with quality. Do not force the implementation agent to repeat established reasoning or produce unnecessary intermediate documentation. Logical workflow obligations are distinct from actual model invocations; several may be satisfied by one controller operation or one appropriate model-based planning session while preserving required independence and authority boundaries. Independent acceptance remains independent even when call count is reduced.

### Two proportionate preparation paths

- **Minimal sufficient preparation:** for an established low-risk change with adequate evidence, assemble a concise self-contained implementation assignment deterministically. Do not launch additional semantic planning or checking sessions without a concrete reason.
- **Expanded preparation:** for an architecture-affecting change with missing material evidence, perform targeted acquisition and bounded semantic planning/checking until sufficient technical preparation exists.

Both paths require the same applicable product guarantees and independent acceptance. Required controls prove that adequate evidence avoids unnecessary model calls; trivial mechanical work requires no model-based preparation; complex work with missing material evidence does not bypass preparation; a short prompt is rejected if it omits a necessary invariant or negative assertion; an elaborate workflow does not receive a better capability outcome merely because it contains more checks or stages; failed preparation is distinguished from implementation overload; and different execution profiles retain distinguishable measurements.

### Coordination cost and policy identity

Existing execution diagnostics and accepted-work measurements distinguish, where supported: deterministic evidence acquisition; model-based planning; additional technical feasibility checking; prompt preparation; implementation; independent review; validation; repair and repeated preparation; and total cost per accepted scope. The controller does not optimize time to first edit, implementation speed, prompt length, or individual model cost in isolation. An apparently efficient implementation that requires expensive preparation or repeated corrective work may be more expensive overall. A concise assignment that preserves the same acceptance guarantees may be preferable to a more elaborate one.

Measurements use the immutable execution profile and its stable preparation-policy identity, plus the existing workflow identity, diagnostics, and calibration records. Measurements from materially different coordination strategies are not silently mixed. Unavailable token or monetary telemetry is recorded honestly, never invented. The existing conditional decisions, profile configuration, bounded planning, diagnostics, and adaptive batch/slice budgets are sufficient; no workflow optimizer, policy-learning engine, new agent role, third adaptive budget, or general plugin framework is introduced.

The implementation-focus hook remains explicitly selected by the operator. It is never silently enabled/disabled or inferred from a model name or benchmark. The controller does not silently change the model, reasoning variant, execution authority, or mandatory governance policy. Future simplification must remain possible without rewriting the Git, persistence, runtime, evidence, or acceptance owners; removing an explicit binding product or constitutional obligation still requires the existing human-authorization procedure.

R01 is applied only to existing owners: this plan's architectural principles/preparation/calibration; research D12/D14; `contracts/evidence-assignment.md` sufficient preparation and conditional planning/checking; `contracts/calibration.md` execution-profile/preparation-policy identity and total coordination cost; and T024, T027, T028, T030, T032, T035, T077, T081, T082, T084, T086, T101 plus their existing preparation/calibration tests. It creates no workflow optimizer, policy-learning engine, new agent role, third adaptive budget, general plugin framework, or mandatory implementation slice, and it does not expand S00 to implement speculative future behavior.

## Technical Context

| Area | Context |
| --- | --- |
| Language/Version | Python 3.15.2. Standard library first. |
| Primary Dependencies | Python standard library only at runtime: `sqlite3`, `tomllib`, `http.client`, `ssl`, `subprocess`, `pathlib`, `hashlib`, `json`, `unittest`. External: Git 2.56.0, an independently installed or controller-managed OpenCode V2 runtime outside maintained repositories, and the operator-approved model provider configuration. No remote LLM SDK or orchestration framework. |
| Storage | SQLite in WAL mode for durable controller state and operation journal; content-addressed artifact directory for evidence, prompts, logs, transcripts, draft snapshots, and acceptance bundles; shared `state/persistence.py` interface used by runtime/Git/evidence/workflow; TOML for operator/project configuration; JSON for contracts and structured model proposals. |
| Testing | `unittest` plus controlled synthetic Git fixtures; adapter contract tests against the real runtime; protected-runtime probes; calibration replay; historical OpenCode replay. Tests preserve real exit codes and do not mask failures through pipelines. |
| Target Platform | macOS arm64 for v1. Linux and Windows are not v1 success criteria. |
| Project Type | Command-line controller and long-running local orchestrator. No GUI. |
| Performance Goals | Bounded progress and termination, not a fixed latency target. No per-turn full-history scan; indexed state reads; bounded evidence bundles; no model call whose only purpose is activity or prompt assembly from established information. Total cost to the pinned target with accepted behavior matters more than time to first edit or individual model-call cost. Hard cost/time/token/retry limits remain safety controls, not capability measurements. |
| Constraints | One configured model across all model-based roles; controller-only Git mutations; no worktrees required; no push/force-push; no candidate-controlled execution authority; no shell interpolation of model or evidence text; no silent trust fallback. |
| Scale/Scope | Multiple independent projects. OpenCode is the initial real benchmark. The approximately 852-commit historical range is an extended benchmark; TLS trust/managed admission is the preferred candidate architecture-transition family, while the exact reachable interval is frozen from Git evidence before the run. |

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Pre-research assessment | Post-design assessment |
| --- | --- | --- |
| I. Product Contract Sovereignty | **PASS.** The plan preserves FR-001–240 and SC-001–020; no product requirement is reinterpreted or weakened. | **PASS.** Design derives from the specification; unresolved runtime facts remain obligations, not contract changes. |
| II. Evidence Before Implementation | **PASS.** Material source evidence is cited; unresolved runtime and historical facts are explicit. No implementation starts from this plan. | **PASS.** Contracts require evidence identities, applicability, and bounded pre-implementation checks. |
| III. Capability-Proportionate Engineering | **PASS.** The same Terra Low profile is usable for all roles; deterministic preparation reduces model burden; budgets adapt from measured outcomes. | **PASS.** Preparation, planning, checking, and decomposition scale with evidence/task/risk; mandatory guarantees do not vary with model capability; no fixed commit/token/prompt-length definition. |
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

**Coordination rule:** The controller may satisfy several logical preparation obligations with one deterministic operation or one appropriate model-based planning/checking session. Independence and authority boundaries are preserved; call count is not a quality metric. Mandatory Git, persistence, runtime, evidence, validation, and acceptance owners remain unchanged if the cognitive assistance strategy is simplified later.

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
6. S01 waits through non-inference readiness: installation, process, authenticated info, plugin/model barrier, command registration, and non-inference API compatibility. It performs bounded plugin/model/command discovery through controlled isolated startup and trusted source projection; it does not load arbitrary candidate-controlled executable extensions merely to enumerate commands. S01 does not dispatch prompts or commands and does not claim protected inference.
7. S02 authorizes the requested role, effective config manifest, command registration source/callback, template, agent, model, reasoning variant, and focus setting before dispatch; exercises trusted configuration/executable-extension isolation and applicable pre-dispatch negative controls; and only then performs the first actual protected inference. Pre-dispatch authorization tests are separate from post-execution observations, so the first inference does not depend on an acceptance test that itself requires successful inference.
8. Creates a fresh session with a controller-generated ID per independent role assignment and role permissions. Session creation is a distinct durable external operation: record its authorized role/configuration/permissions/requested identity and recoverable operation identity before crossing the creation boundary; create and reconcile; persist the actual session identity and pre-dispatch session state. A caller-supplied ID is a correlation mechanism; idempotency is not assumed. An ambiguous creation outcome blocks prompt/command dispatch until reconciled. A logical implementation assignment may continue in the same session for bounded validation-feedback turns, each with its own durable dispatch-attempt, admission identity, and prior-session state. Planning/review dispatches do not require an implementation assignment.
9. Observes terminal evidence through `wait`, session state, messages, inbox, and export. HTTP 204/transport success is not terminal evidence. An earlier assistant turn or idle record cannot satisfy a later validation-feedback request.
10. Reconciles ambiguous dispatch using a `dispatch_attempt` whose controller phase and external `execution_outcome` are separate. Persist `prepared`, then `potentially_sent` before the prompt/command boundary. `prepared` with a definitely uncrossed boundary may be dispatched after precondition recheck; `potentially_sent` is never blindly replayed; unknown boundary state is `ambiguous` and remains recoverable through later observation. A reconciled attempt does not normally become failed; an observed external failure is an outcome, not a reconciliation phase.
11. Verifies actual assistant `agent`, `model`, and variant after execution as an additional control. A mismatch is a security failure. S03 completes focus isolation, registered-command expansion, provider-route positive/negative controls (including rejection of ambient system-added CA trust), adapter-level continuation, and the complete FS1 gate.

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

**Initial-checkpoint onboarding (S07).** S04 owns repository registration/identity/target resolution and controlled Git core; synthetic tests may construct explicitly scoped fixture F0 records. S05 owns generic promotion/recovery using a narrow eligibility interface; fixture eligibility is sufficient only for isolated promotion tests. S06 owns contract/keeper import and evidence/assignment preparation. S07 performs production initial acceptance using those existing owners: verify authorized repository identity, exact U0/F0 ancestry, committed tree, authorized checkout/branch, and lease; activate the approved contract and complete applicable keeper definitions; capture the exact existing fork commit/tree as the initial acceptance subject; import prior evidence only when applicability and provenance are established; perform targeted missing validation and independent review when evidence is insufficient; evaluate ordinary semantic eligibility; create the initial checkpoint through the existing durable promotion/ref/DB mechanism; and permit ordinary migration only after initial acceptance. A Git hash, existing ref, user-supplied F0, or agent PASS alone is not acceptance evidence. The initial candidate/checkpoint has no base/parent and never fabricates one; ordinary migration candidates still require an accepted base checkpoint. `init` remains registration; the authorized run/onboarding flow performs initial acceptance before ordinary rebase.

**Historical replay checkout (S10).** Read-only historical discovery is separate from controller-owned replay mutation. The operator may provide an explicitly authorized dedicated historical migration checkout; ForkSync verifies it and performs only authorized controller-owned replay mutations. Never use the operator's active development checkout as a destructive replay fixture, and do not automatically create Git worktrees. Read-only discovery does not authorize mutation. If the dedicated checkout or frozen historical prerequisites are unavailable, historical execution remains HOLD.

Promotion is staged separately: eligibility → durable intent with expected old/new refs → checkpoint ref → observed ref → SQLite checkpoint/run commit → accepted. There is no shared atomic transaction between Git and SQLite; an existing ref alone is not acceptance. A lease remains effective until the prior owner and surviving child processes are inactive or reconciled; expiry/dead PID alone is not takeover authority.

Git execution uses an isolated home/config, no shell, no hooks/signing/editors/autostash/submodule recursion, and no inherited credential/helper/external-driver execution. The minimal supported topology is rebase on the authorized checkout. `rerere` is disabled for ordinary acceptance or used only as a non-authoritative hint. Push/force-push remain disabled.

`state/persistence.py` journals intent/observation; recovery classifies intended, started, completed, failed, ambiguous, and reconciles before replay.

See [contracts/state-git-checkpoint.md](contracts/state-git-checkpoint.md).

### 4. Evidence collection and assignment preparation

Deterministic code collects:

- old upstream, accepted fork, and proposed upstream identities;
- changed paths, conflicts, renames, deletions, API/caller impacts, architecture owners, tests, keepers, and prior findings;
- cheap target-lookahead observations: meaningful reachable endpoints, surviving/replaced owners, APIs/callers, and net architecture-boundary changes;
- exact source excerpts and line ranges from pinned Git objects;
- for unresolved rebases, the exact draft state: HEAD, rebase state, conflict paths, index-stage blobs, and worktree snapshot hashes;
- dependency and applicability metadata.

Preparation is proportionate. **Minimal sufficient preparation** applies to an established low-risk change with adequate evidence: the controller assembles a concise self-contained assignment deterministically and does not launch additional semantic planning or checking sessions without a concrete reason. **Expanded preparation** applies to an architecture-affecting change with missing material evidence: targeted acquisition and bounded semantic planning/checking continue until sufficient technical preparation exists. Both paths preserve the same applicable product guarantees and independent acceptance. A separate model call is not required solely to assemble a prompt or to re-establish an adequate technical decision. Trivial mechanical changes require no model-based preparation. A short prompt is acceptable only if it contains every necessary invariant and negative assertion; prompt length is not a quality metric.

When semantic planning is necessary, the planning model receives a bounded evidence bundle and returns a structured proposal: affected contracts/keepers, architecture owners, edit map, decisions, feasibility, uncertainties, validation plan, slice decomposition, and a first-edit proposal. The controller extracts/inlines referenced source itself; the planner is not asked to reproduce large source fragments.

Two checks are separate:

1. **Deterministic integrity/mechanical applicability:** exact source/draft identity, paths, ranges, hashes, APIs, scope, first-edit preconditions.
2. **Material technical feasibility:** the selected architectural decision is consistent with relevant owners, APIs, callers, invariants, and dependencies. Use existing sufficient evidence, deterministic checks, or a bounded independent checking context as risk requires. Trivial mechanical changes do not require a second model pass; already sufficient applicable evidence does not trigger redundant discovery; a structurally valid proposal is not assumed semantically valid.

The assignment is self-contained with necessary source excerpts inlined, exact scope, contract/keeper IDs, edit map, first substantive ready-to-apply edit, subsequent locations/decisions, invariants, positive/negative assertions, validation commands, acceptance criteria, and permitted local investigation. Attachments may supplement but never replace material inline evidence or require renewed discovery. Only the first substantive edit is preimplemented where technically justified; subsequent edits require sufficient verified evidence, exact locations, decisions, invariants, and tests, not complete advance implementation. Deterministic mechanical changes may use full patches. A whitespace/comment-only "first edit" is rejected. Prepared assignments remain mandatory in both focus modes.

Delivery prefers a controller-prepared plain prompt for arbitrary evidence-bearing assignments. Registered command delivery is used only with a shell-free authorized template and an argument mechanism that genuinely carries the assignment; a safe opaque token alone is not a self-contained assignment. A required command without safe delivery is incompatible/HOLD. After prerequisite checks, the first substantive action is the prepared edit.

Implementation is shell/Git-denied. It receives real validation feedback through a controller-run approved definition and a bounded continuation in the same logical assignment/session. Initial assignment, validation-feedback turns, local investigation, and repair remain one logical assignment with multiple versions/turns; no new planning session, slice, or review is created. A concrete local compile/test/API blocker may be investigated within scope, recorded, corrected, and followed by the next planned edit without a new slice or coordinator session. If evidence invalidates the established architectural decision, scope, or invariant, return to bounded planning rather than requiring the agent to apply a patch after its premises are proven false. Intermediate draft tests are feedback, not final acceptance. Evidence insufficiency, invalid first edit, architectural invalidation, implementation defect, overload, inefficiency, preparation failure, and review failure are separate outcomes.

See [contracts/evidence-assignment.md](contracts/evidence-assignment.md).

### 5. Validation, independent review, and acceptance

Validation policy and keeper semantics are operator-owned. Executable validation definitions are candidate-independent and versioned; revision-appropriate definitions may be activated only after scope/argv authorization, evidence that keeper semantics are preserved, and applicable independent verification. A changed selector that preserves mandatory assertions and product behavior does not require routine human confirmation; a product change, weakened assertion, new execution authority, or unresolved contradiction uses the existing HOLD path. The controller executes exact argv in a controlled working directory, preserves exit codes and raw output, and records source/runtime/environment identities. Commands are not run through shell pipelines that can mask exit codes. Draft-target validation is feedback; final eligibility requires the committed candidate tree and revision-appropriate validation definitions.

Keepers preserve semantic obligations across changing upstream owners. Test counts, aggregate green suites, renamed tests, and text similarity do not prove preservation. The controller checks keeper identity, polarity, validation selector, and negative controls; relocated/adapted tests require an explicit old-to-new semantic mapping. Candidate-controlled validation commands or acceptance configuration are rejected.

Independent review uses a fresh review context with read-only permissions and a self-contained evidence bundle. Findings are structured. The reviewer's prose verdict is advisory; the controller decides.

Acceptance separates **eligibility** from **promotion**. Eligibility depends on the actual committed candidate, approved contract, complete keepers, independent review closure, runtime installation, no blocking ambiguity/HOLD, and current lease; it does not require the checkpoint row that promotion will create. Promotion records durable intent and expected old/new refs before mutating Git, creates/observes the checkpoint ref, commits the SQLite checkpoint/run, and only then marks accepted. An existing ref alone is not acceptance. HOLD closure reviews changed evidence only. Final Convergence is a distinct mandatory gate.

Initial-checkpoint acceptance is a distinct first acceptance: `acceptance_kind=initial` has no base checkpoint or parent, but still binds the exact upstream/fork pair, committed tree, approved contract, complete keepers, evidence, runtime identity, validation/review, and promotion identity. An ordinary `acceptance_kind=migration` candidate requires an accepted base checkpoint. Never fabricate a parent checkpoint. A failure to establish initial acceptance blocks ordinary rebase and remains HOLD.

See [contracts/validation-acceptance.md](contracts/validation-acceptance.md).

### 6. Adaptive capability calibration

Capability profiles are keyed by the stable execution profile and runtime **installation** identity, not a PID/process instance. Provider, model, reasoning variant, workflow, preparation policy, agent, focus, and relevant project characteristics are part of identity. Batch and slice budgets are separate.

Workload scopes are represented by affected seams/contracts, architecture owners, API/caller impact, conflict complexity, dependency/coupling, security/concurrency boundaries, evidence/context size, slice count, validation surface, and the net architectural impact of the pinned ultimate target relative to the current accepted pair. Commit count is a feature, never the sole estimate.

Candidate selection optimizes the total cost of reaching the pinned target with accepted behavior, not merely the next reachable integration. It uses bounded two-stage lookahead. First, cheap deterministic coarse investigation identifies pinned ancestry and meaningful reachable endpoints, changed paths and fork seams, surviving/replaced architecture owners, APIs/callers, dependencies, validation surface, net changes at architecture boundaries, and evidence that intermediate implementations were replaced again. Second, proportionate detailed evaluation estimates direct adaptation burden, affected/coupled owners, plausible internal slices, keeper/security constraints, repeated adaptation/validation cost, uncertainty/evidence availability, and compatibility with current batch/slice budgets. Prefer target-first or newest-to-oldest investigation of meaningful endpoints; no traversal algorithm is mandated. Do not assume monotonic complexity or terminate solely because an earlier intermediate revision appears oversized; a later endpoint may be easier, and a working intermediate architecture may be skipped as a fork-adaptation checkpoint when its implementation has been superseded. All upstream history through the selected endpoint remains integrated through genuine rebase; no cherry-picking or discarding legitimate history. If the target is directly manageable, avoid unnecessary intermediate checkpoints and their planning/implementation/validation/review cost. If the direct transition is too coupled, choose a conservative earlier coherent checkpoint or justified internal decomposition. Recalculate the route after accepted checkpoints or material new evidence. Keep estimates distinct from measured capability. Do not build a universal architecture-version detector, exhaustive global route optimizer, or per-commit model-analysis service; expensive evaluation and trial integration are not performed once per upstream commit. A simple direct transition with sufficient evidence does not require a complex multistage search.

The initial strategy is a bounded, configurable policy:

- **Hold** when samples are insufficient, outcomes are mixed, or failure is preparation/evidence/infrastructure/transient-upstream/review.
- **Grow** after sufficient accepted evidence in the same feature class: accepted checkpoint/keepers, no established overload, completed planned work, stable profile, and a larger coherent scope that remains manageable. Growth selects scope, not a fixed commit/token number.
- **Reduce/decompose** on repeatable scope-attributable overload: incomplete authorized work, repeated scope-related repair, context exhaustion, or coupled validation failures. Decompose the slice; reduce the batch only when coupling/interval itself is the cause.
- **Unknown** capability uses the smallest coherent safe scope or declared conservative initial scope; it does not guess from names/benchmarks.
- **Invalidate** measurements when execution profile/runtime installation or relevant project characteristics change.
- **Transfer** only provenance-labeled estimates from a compatible shared profile; never project content or direct measurements.

Execution diagnostics record time/tokens before the first substantive edit, repeated reads/planning, planned-action completion, unresolved planned work, corrective/feedback rounds, accepted-slice cost, and coordination cost separately for deterministic evidence acquisition, model planning, additional feasibility checking, prompt preparation, implementation, independent review, validation, repair/repeated preparation, and total cost per accepted scope where supported. Unavailable metrics are explicit and never invented. Measurements are attributed to the immutable execution profile and its preparation-policy identity; materially different coordination strategies are not silently mixed. A hard limit that cannot be measured or conservatively enforced is reported unsupported/blocked, not advertised as effective. Time to first edit, prompt length, implementation speed, and individual model cost are not optimized in isolation.

A controlled replay compares this strategy with a static initial conservative baseline on the same fixtures and reports accepted progress, avoided repeated adaptations, candidate investigation, preparation, implementation, repair, review, validation, total duration, recurring cost, human intervention, and non-improving cases. Retain the existing SC-008 static conservative baseline; a controlled forward-only comparison may supplement the lookahead fixtures using equivalent starting conditions, product contract, keeper policy, target, and accounting, and must include the cost of lookahead itself. It may compare minimal-sufficient and expanded preparation under equivalent acceptance requirements. Do not require a universal superiority claim or fabricate replay results. Tasks select numeric defaults/fixture sizes; no AIMD, fixed coefficient, ML predictor, workflow optimizer, policy-learning engine, or third adaptive budget is required. Prompt/evidence context belongs within implementation workload estimation.

See [contracts/calibration.md](contracts/calibration.md).

### 7. Controller workflow

One state machine owns the run. Operational final Convergence (FR-189) is mandatory and evaluates that run’s applicable obligations; product-development Convergence (including SC-019) is a distinct S11 gate. High-level loop:

```text
initial imported state
  -> production initial-checkpoint acceptance (S07, no fabricated parent)
  -> accepted checkpoint
  -> target-aware lookahead / select coherent upstream interval
  -> collect impact evidence
  -> mechanical rebase
  -> classify adaptation need
  -> prepare coherent slices proportionately
  -> implement
  -> deterministic gates
  -> independent review
  -> targeted repair or acceptance
  -> update calibration and coordination cost
  -> recalculate remaining route
  -> next interval
  -> operational final Convergence for this run (applicable run obligations only)
```

Typed outcomes include: accepted; needs targeted repair; needs more evidence; needs local investigation; needs architectural replanning; oversized slice; oversized/coupled batch; infrastructure failure; transient upstream defect; unresolved admission; genuine product decision; preparation failure; exhausted bounded recovery; security failure; HOLD.

A target-aware interval selection may deliberately skip a working but superseded intermediate architecture as a fork-adaptation checkpoint when direct adaptation to a later coherent endpoint is more economical, while still integrating all upstream history through genuine rebase. A simple direct transition with sufficient evidence does not invoke a complex multistage search.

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
6. revision-appropriate executable validation definitions and evidence-reuse applicability;
7. an explicitly authorized dedicated historical migration checkout.

Read-only discovery may read the operator's active development checkout but never authorizes destructive replay on it. The operator supplies the dedicated checkout; ForkSync verifies repository identity, exact U0/F0 ancestry, clean state, authorized branch, target pin, and lease. Do not automatically create Git worktrees. Only controller-owned, recorded replay mutations are permitted. A smaller approved derivative benchmark contract must be explicitly bound to a reproducible fork fixture and operator approval; it must not silently narrow the full historical fork contract. Do not declare the entire fork accepted because TLS keepers passed. Do not assume final feature 016 test commands exist or mean the same at the historical starting checkpoint. Preserve semantic assertions while allowing revision-appropriate validation definitions. Do not require completing the current 016 migration as a prerequisite.

The bounded replay uses the frozen benchmark endpoint, not `9e65f320a0...`. The extended target remains a separate extended benchmark. If the exact interval, contract activation, starting checkpoint, keeper evidence, revision-appropriate validation, or authorized dedicated checkout is unavailable, SC-019 remains **HOLD**; it is not replaced by a synthetic PASS or an unaccepted candidate. This does not block S00–S09 or S11 implementation/reporting work. Final Convergence must be capable of reporting HOLD; an honest SC-019 HOLD is not successful SC-019 acceptance and cannot authorize final Convergence PASS. No interval, checkpoint, or keeper result is fabricated, and no manual external factory of prompts/reviews is introduced to make the benchmark appear more elaborate.

## Proposed Implementation Grouping

| Group | Coherent outcome | Depends on | Required executable evidence |
| --- | --- | --- | --- |
| **FS1 — Verified OpenCode execution adapter** | S01 non-inference compatibility (registration/launch/identity/attestation/discovery); S02 trusted config isolation, pre-dispatch authorization, safe delivery, role permissions, session creation/dispatch ordering, first actual protected inference, dispatch recovery; S03 focus, registered-command expansion, provider-route controls, continuation, complete adapter gate. | FS2-foundation for durable dispatch/recovery acceptance; S01 work may proceed in parallel against the same persistence interface. S02 first inference requires the applicable S02 security preconditions. | S01 non-inference compatibility gate; S02 source/env/global-home sentinels, pre-dispatch denial controls, first actual inference and identity; S03 shell sentinel, focus isolation, route positive/negative controls, adapter-level continuation, ambiguous-dispatch recovery, complete FS1 gate. |
| **FS2 — Durable project/state/Git transaction engine** | S00 minimal foundation: shared persistence interface, incremental schema/migrations, artifacts, journal, dispatch attempts, session-creation operations, leases, minimum identity records; S04 project identity, target pin, Git core, draft/conflict; S05 generic promotion, rollback, crash recovery, CLI lifecycle, alias lease. | None before S00. S04 follows S00; S05 follows S04. S06 does not require S05; S05 does not require S06/S07 semantic acceptance. | Foundation contract/restart tests with real SQLite files; synthetic repository lifecycle; draft/conflict; crash matrix at external/DB boundaries; alias/child-process lease; promotion ref/DB reconciliation; project move. |
| **FS3 — Evidence-driven semantic maintenance** | S06 contract/keeper import, impact evidence, applicability, proportionate planning/feasibility, assignment versions/turns, prepared first edit, mechanical patches; S07 assignment execution, validation feedback, local investigation, independent review, repair, HOLD, eligibility, production initial-checkpoint onboarding. | S06 requires S00/S02/S04. S07 requires S03/S05/S06. | Synthetic fork-feature migration; conflict draft; keeper preservation; prepared-first-edit; failed-test feedback/correction; local investigation; exact candidate binding; evidence reuse; initial acceptance without fabricated parent; draft-vs-candidate acceptance. |
| **FS4 — Adaptive autonomous maintenance and historical replay** | S08 calibration, separate budgets, target-aware lookahead, coordination cost, diagnostics, bounded adaptation, replay; S09 complete workflow, SC-001/SC-017, multi-project/governance; S10 frozen historical interval and protected replay; S11 documentation/final Convergence. | S08 requires S07; S09 requires S08 and applicable earlier accepted foundations; S10 requires S09 plus frozen historical prerequisites; S11 implementation/reporting may proceed after S09 while historical acceptance is pending, but final Convergence requires SC-019. | SC-001 synthetic end-to-end; SC-008 controlled replay with lookahead and coordination cost; SC-017 protected runtime; SC-019 frozen historical interval on an authorized dedicated checkout or HOLD; benchmark/reporting; final Convergence PASS only with all mandatory evidence. |

FS1 and FS2 are not fully independent. FS2-foundation is the shared durable owner required by FS1 dispatch/recovery; FS1 must not create a competing temporary production database, and durable recovery is not accepted on an in-memory fake. FS1 S01 work may proceed in parallel once the persistence interface exists; S02 first inference occurs only after the applicable security preconditions are established and exercised. FS3 must not duplicate state/runtime/Git owners. FS4 must not create a second workflow engine. Tasks may split a group only where a coherent outcome remains buildable and independently validatable; do not create one task per FR. A task is not a model invocation, and a logical workflow stage is not necessarily a distinct model invocation.

Acceptance scopes are non-circular. S01 acceptance is non-inference compatibility only. S02 covers the first protected inference and the pre-dispatch/session/dispatch controls that must exist before it. S03 covers focus, registered-command expansion, provider-route positive/negative controls, adapter-level continuation, and the complete FS1 adapter gate; it does not require the complete FS3 validation-feedback-to-slice-acceptance scenario or the complete FS4 SC-017 workflow. FS3 acceptance requires complete semantic implementation and acceptance using that adapter, including production initial-checkpoint onboarding in S07. FS4 acceptance requires the complete autonomous workflow with the configured Terra Low model. No final acceptance obligation is waived.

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
| Initial-checkpoint acceptance without a base or parent | An imported fork state has no prior accepted checkpoint; requiring one is circular; fabricating one is invalid | Existing U0/F0 ancestry, committed tree, contract/keeper import, S07 eligibility/promotion | Verify identity/ancestry/tree/checkout/lease; activate approved contract/keepers; import applicable evidence only; targeted validation/review; explicit `acceptance_kind=initial`; no parent | FR-103–FR-107, FR-165, SC-004, SC-019 | Missing contract/keeper/evidence/identity => HOLD; ordinary rebase blocked until initial acceptance |
| Target-aware architectural lookahead | Adapting to the next reachable endpoint may add cost for a superseded intermediate architecture; a later endpoint may be easier | Pinned ancestry, changed paths/owners/APIs/callers, validation surface, replacement evidence | Bounded deterministic coarse investigation plus proportionate detailed evaluation; no per-commit model call/trial migration; recalculate after accepted checkpoints | FR-024–FR-029, SC-008 | Oversized/coupled direct transition => earlier coherent checkpoint or decomposition; uncertainty => HOLD |
| Coordination-cost and preparation-policy identity | A concise workflow may be cheaper overall; mixing materially different coordination strategies corrupts measurements | Existing execution profile, workflow identity, diagnostics, calibration records | Immutable preparation policy in the execution profile; phase-attributed coordination cost; unavailable telemetry explicit | FR-026, FR-032, FR-091–FR-095, SC-008 | Do not invent metrics or claim an unmeasured policy is better |
| Lease/child process safety | Expired lease/dead controller PID does not prove children inactive | Process observation; lease design | Hold lease until owner + surviving child inactive/reconciled; child-running crash test | FR-160, FR-174, SC-006 | No concurrent mutation until reconciled |
| Controlled Git execution boundary | Hooks/signing/drivers/editor/autostash/submodule/config/env can alter behavior | Git 2.56 behavior; repo config | Isolated Git config, no hooks/signing/editor/autostash/submodule recursion; explicit argv; controlled env | FR-156–FR-171, SC-006 | Unsupported policy/topology => HOLD |
| Material technical feasibility | Mechanical applicability is not semantic feasibility | Evidence/API/caller sources; bounded planning | Deterministic consistency checks or bounded independent check proportional to risk | FR-053, SC-011 | Reject/needs evidence; no false “verified” |
| Literal inline evidence and delivery | Attachments/token-only command do not make a self-contained prompt | FR-065; prompt/command source | Controller extracts/inlines material excerpts; plain prompt preferred; shell-free command only with real delivery | FR-058–FR-068, SC-011 | Incompatible command => plain prompt or HOLD |
| Actual Terra Low identity and provider auth | Cannot authorize/verify required profile; isolated config may lose auth | `/api/model`, assistant messages; runtime credential store | Dynamic unambiguous selection; real inference; credential source without logging secrets | FR-108–FR-112, FR-136, SC-017 | Fail closed; no named fallback |
| Process-local CA attestation vs route proof | `/api/info` does not prove provider traffic path | `server-info.ts`; process TLS source | Positive/negative route controls; actual inference | FR-118, FR-126, SC-007 | Do not claim route; HOLD |
| Focus hook actual application/isolation | Requested focus may be ineffective or leak via global sources/command override | Plugin source matches `event.agent`; command callback can switch | Hook marker; planning/review/global-home/disabled negatives; command override | FR-087–FR-090, SC-012 | Fail closed if profile indistinguishable |
| Git topology across historical range | Rebase may fail on merges/rewrites/missing objects | Historical pins; no replay | Read-only ancestry/topology probe; synthetic equivalent; freeze interval | FR-161, FR-168, FR-169, SC-019 | HOLD unsupported topology |
| Historical contract/interval/complete keeper evidence | SC-019 cannot be claimed from an implementation-slice label or TLS-only keepers | Feature 016 artifacts DRAFT; pins; candidate commands | Select exact reachable consecutive interval; freeze start/endpoint/contract/all keepers; revision-appropriate validation; verify an explicitly authorized dedicated historical checkout | FR-231, SC-019 | HOLD; no synthetic/partial PASS; never use the active development checkout destructively |
| Validation environment confinement | Candidate tests execute code; same-user access remains | Spec excludes OS sandbox | Minimal env/no provider creds; explicit residual risk | FR-121–FR-123 | No sandbox claim; fail closed for required confinement |
| Diagnostics/token-cost/hard limits | Some telemetry unavailable; unmeasurable limit cannot be enforced | Session/assistant optional fields | Record available diagnostics; unavailable explicit; unsupported hard limit blocked | FR-091–FR-095, FR-232, SC-008 | Do not invent metrics or claim enforcement |
| macOS process ownership | Runtime identity could be spoofed | `/api/info` PID; OS process table | Compare PID/UID/start/executable | FR-112, SC-007 | Fail closed |
| Session creation reconciliation and idempotency | Recovery may duplicate sessions; a caller-supplied ID is source-confirmed but repeated-create idempotency is not established | `session.create` optional `id`; distinct external operation journal | Record/reconcile session creation before prompt/command dispatch; use the ID only for correlation where runtime behavior supports it; never blindly repeat | FR-146, FR-149 | Ambiguous creation => HOLD; no prompt/command dispatch |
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

**Targeted Analyze remediation:** A01/C1/G2 → S01 non-inference compatibility and S02 first inference; A02/I1/I2/I3 → dispatch/session creation/dependency ordering; A03/U1 → incremental S00 foundation; A04/G1 → complete executable test-module manifest; A05/C2 → S07 production initial-checkpoint onboarding; A06/I3 → distinct session creation and branching dispatch lifecycle; A08/U2/D1 → historical checkout separation and final Convergence HOLD; A10/G3 → target-aware lookahead. R01 → capability-proportionate preparation and coordination-cost measurement.

## Acceptance Claims Remaining Unproven

- No source code, schema migration, CLI, or test suite has been implemented.
- No OpenCode runtime launch, independent installation/closure verification, TLS/CA attestation, readiness, command expansion, or inference has been executed.
- No actual Terra Low model identity, provider authentication under isolated config, or provider-route behavior has been established.
- No global `.agents`/`.claude`, system/MDM, project/ancestor, plugin/dynamic command, instruction, skill, MCP, or environment sentinel has been executed.
- No registered-command shell sentinel, callback-stability, session-permission, or controller-mediated validation-feedback control has been executed.
- No ambiguous dispatch, `potentially_sent` recovery, terminal observation, or restart reconciliation has been exercised.
- No draft/conflict capture, conflict-repair assignment, rebase continuation, or draft-to-candidate transition has been exercised.
- No Git rebase, checkpoint eligibility/intent/ref/DB promotion, rollback, child-process lease, or crash recovery has been exercised.
- No synthetic end-to-end maintenance, keeper preservation, independent review, HOLD closure, local investigation, or production initial-checkpoint onboarding has been exercised.
- No calibration replay, diagnostics classification, target-aware lookahead, preparation-policy comparison, coordination-cost attribution, or SC-008 comparison has been run.
- No historical OpenCode interval has been independently accepted; the full contract/keeper set, exact start pair, frozen benchmark endpoint, revision-appropriate validation, and authorized dedicated historical checkout remain prerequisites. An honest SC-019 HOLD cannot authorize final Convergence PASS.
- No multi-project isolation, move, alias-lock, project-specific FR-205 configuration, or cross-project transfer control has been exercised.
- No performance, cost, token, coordination-cost, or human-intervention measurement has been collected.

These are explicit obligations, not inferred successes.

## Readiness for Tasks

**Ready for Tasks with explicit HOLD conditions.** The architecture, state model, contracts, and validation guide are sufficiently specified to decompose into coherent implementation slices. Tasks must preserve the S00 → S01 → S02 → S03 and S00 → S04 → S05 ordering; S06 requires S00/S02/S04; S07 requires S03/S05/S06; S08 requires S07; S09 requires S08 and applicable earlier accepted foundations; S10 historical execution requires S09 plus frozen prerequisites; S11 implementation/reporting may proceed after S09 while historical acceptance is pending, but final Convergence requires all mandatory evidence including SC-019. Map work to the requirement families above and carry every unresolved obligation as a test or HOLD condition.

Tasks must not claim runtime, historical, recovery, draft/promotion, initial-acceptance, or security acceptance. The first implementation slice must establish the minimal shared persistence foundation; S01 must remain non-inference compatibility; the first actual inference must not precede the applicable S02 security preconditions.
