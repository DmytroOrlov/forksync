# Research: ForkSync Autonomous Fork Maintenance

**Feature**: `001-autonomous-fork-maintenance`  
**Date**: 2026-12-02  
**Status**: Plan research complete as documentation. P01–P08 and the targeted independent-Analyze remediation (A01–A10) are applied, including the operator-directed R01 capability-proportionate preparation refinement. No product scope change. No runtime probe, implementation, historical replay, or acceptance claim.

## Purpose and evidence rules

This research resolves the material architectural choices needed for Tasks. It uses the approved specification, the accepted Constitution v1.0.0, the installed Spec Kit definitions/templates, and bounded source inspection of the available OpenCode V2 runtime.

Source-visible evidence is not runtime evidence. The available runtime smoke experiments established startup and authenticated `/api/info` only; they did not establish inference, command execution, terminal observation, or security controls. The historical feature 016 artifacts are DRAFT maintenance evidence, not active acceptance authority.

## Decision Summary

| ID | Decision | Status | Primary consequence |
| --- | --- | --- | --- |
| D1 | Python 3.15 standard library, SQLite, TOML | Accepted | Minimal dependency and supply-chain surface |
| D2 | One controller-owned workflow state machine | Accepted | No competing orchestration engines |
| D3 | OpenCode V2 is the only inference execution path | Accepted | No custom model transport or provider credentials |
| D4 | Full config-source isolation (global/system/home/project/plugin/instructions) + controlled launch environment | Accepted with runtime obligation | Candidate/global sources cannot silently expand authority if probes pass; otherwise fail closed |
| D5 | Command/callback/plugin authorization from trusted manifest, not `GET /api/command` alone | Accepted | Pre-dispatch authorization has actual registration/template/agent/model provenance |
| D6 | Shell-free registered-command templates; plain prompts for evidence-bearing assignments | Accepted | Argument-originated shell interpolation is prevented or the mode is incompatible |
| D7 | Fresh session per independent role assignment with bounded implementation continuation; durable attempt phase (`potentially_sent`); reconcile, never exactly-once | Accepted | Crash intent alone cannot prove non-send; prior turns cannot satisfy later attempts; ambiguity blocks promotion |
| D8 | Role session permissions + controller-mediated validation feedback + controller-only Git | Accepted with runtime obligation | Shell-denied implementation gets real feedback without arbitrary bash |
| D9 | Genuine rebase on an authorized checkout; HEAD==F0; no worktrees; controlled Git policy | Accepted | Recoverable, auditable integration without candidate Git authority |
| D10 | Draft identity during conflict; committed candidate identity for final acceptance; promotion separated | Accepted | Conflict work does not require a nonexistent final tree; ref/DB circularity removed |
| D11 | Content-addressed evidence store with Git-blob/worktree-snapshot provenance and applicability | Accepted | Evidence reuse is bounded and auditable |
| D12 | Structured proposal + proportionate preparation + prepared first edit + remaining edit map + inline evidence | Accepted | Terra Low is not required to reproduce full preparation; a concise deterministic assignment is valid when evidence is sufficient; mechanical checks are not semantic proof |
| D13 | Controller-run validation + fresh review + eligibility/intent/ref/DB promotion | Accepted | Model prose cannot accept work; promotion is recoverable |
| D14 | Bounded hold/grow/reduce calibration plus target-aware lookahead and coordination-cost measurement | Accepted | SC-008 is implementable without AIMD or monotonic performance; total cost to the pinned target matters |
| D15 | Historical replay uses a frozen reachable interval and complete applicable contract/keepers | Accepted with HOLD prerequisites | Extended target is separate; TLS-only keepers cannot declare full fork acceptance |
| D16 | FS1–FS4 coherent groups with FS2-foundation before FS1 recovery acceptance | Accepted | Buildable boundaries; no competing temporary production store |
| D17 | Spec Kit commands via adapter; external workflow engine optional | Accepted | Governance preserved without a mandatory workflow dependency |
| D18 | Same-user process isolation is not represented as an OS sandbox | Accepted | Supported boundary and residual risk are explicit |

## Detailed Decisions

### D1 — Python standard library, SQLite, and TOML

**Decision:** Implement the controller as a small Python 3.15 package using `sqlite3` for durable state and `tomllib` for configuration. Use `http.client`, `ssl`, `subprocess`, `pathlib`, `hashlib`, `json`, and `unittest` from the standard library. No runtime third-party dependency is planned. `state/persistence.py` is the shared durable interface consumed by runtime/Git/evidence/workflow; FS1 does not create a temporary production database.

**Rationale:** The problem is deterministic orchestration, durable state, subprocess control, and local HTTP. The standard library covers all of them. A small dependency surface reduces supply-chain and portability risk and keeps the controller inspectable. One persistence interface prevents FS1/FS2 from competing.

**Alternatives considered:** An orchestration framework, an ORM, a web framework, Pydantic-style validation, pytest, an external workflow engine, and an in-memory fake for durable recovery. Each adds a dependency, a second authority, or an invalid acceptance claim without a demonstrated need.

**Limitations:** SQLite concurrency is process-local and requires one state owner plus leases. The standard library lacks a full JSON-schema implementation; the controller must validate typed records explicitly. macOS is the v1 platform.

### D2 — One controller-owned workflow state machine

**Decision:** `workflow/machine.py` is the only orchestration engine. It owns run state, typed outcomes, transition guards, retry/repair bounds, and checkpoint promotion. Modules expose operations; they do not run their own loops.

**Rationale:** Multiple engines create competing state and ambiguous recovery. One state machine makes acceptance, HOLD, and termination auditable.

**Alternatives considered:** Per-subsystem state machines coordinated by callbacks; an event-sourced bus; a durable workflow framework. These increase reconciliation surface and duplicate authority. A workflow event table is retained only as an audit log, not as a second source of truth.

**Limitations:** The transition table must be kept complete. Unknown transitions fail closed rather than falling through.

### D3 — OpenCode V2 remains the only inference execution path

**Decision:** All model work goes through the approved OpenCode V2 runtime, registered as an independent installation or controller-managed pinned copy outside maintained repositories. ForkSync does not implement provider transport, hold provider credentials, or call a remote model SDK directly.

**Rationale:** The specification and Constitution make the runtime and its verified bundled CA policy the trust boundary. A second transport would create an unverified route and credential surface.

**Evidence:** Startup command and `/api/info` behavior from the preliminary experiments; protocol/session source; `POST /api/session`, prompt/command endpoints; assistant message identity fields.

**Alternatives considered:** Direct API calls, an SDK embedded in ForkSync, or a local model server. Rejected: they would bypass the approved runtime policy and duplicate execution/recovery logic.

**Limitations:** Exact provider/model/variant identity and actual inference remain unproven. The adapter must discover and explicitly authorize them; no similarly named fallback is allowed.

### D4 — Full configuration-source isolation and controlled launch environment

**Decision:** Launch the runtime with a controller-owned trusted config directory via `OPENCODE_CONFIG_DIR`, disable project/ancestor discovery with both project-disable switches, and run with a controller-owned isolated runtime home. Do not rely on `HOME`/`XDG_CONFIG_HOME` alone. Inventory and authorize/exclude every effective source: system/MDM, global config, global `.agents`, global `.claude`, project/ancestor `opencode.json[c]`, `.opencode`, `.agents`, `.claude`, instructions, agents, skills, commands, plugins, MCP, provider/endpoint overrides, and runtime/CA/proxy injection. Use an explicit launch-environment allowlist; block arbitrary `OPENCODE_*`, `NODE_OPTIONS`, `BUN_OPTIONS`, TLS/CA, proxy, credential/helper, and runtime injection variables. Sentinel controls cover each global/project source.

**Rationale:** Source inspection shows configuration discovery includes system, MDM preferences, global config, global `.agents`, global `.claude`, ancestor project files, `.opencode`, `.agents`, and `.claude`. `OPENCODE_CONFIG_DIR` changes the global config directory, but global `.agents`/`.claude` derive from `global.home`, and project disabling only empties the ancestor walk. Internal `global:false` is not assumed exposed by the CLI.

**Evidence:**
- `packages/cli/src/server-process.ts` passes `directory: OPENCODE_CONFIG_DIR`, `project: !truthy(OPENCODE_CONFIG_PROJECT_DISABLE ?? OPENCODE_DISABLE_PROJECT_CONFIG)`, `file: OPENCODE_CONFIG`, `content: OPENCODE_CONFIG_CONTENT`, and `claude`/instructions switches.
- `packages/core/src/config/discovery.ts` derives `globalDirectory`, `globalAgentsDirectory`, and `globalClaudeDirectory`; global sources are handled separately from the project walk.
- `packages/core/src/config.ts` documents `global:false`/`project:false`/`system` options; those are internal options, not automatically CLI-exposed.

**Alternatives considered:** Copying the user's global config into a temp dir (may carry overrides/secrets); changing HOME/XDG alone (does not stop system or prove isolation); patching the runtime (not justified before supported switches/sentinels are tested); ignoring global `.agents`/`.claude` (incomplete).

**Limitations:** System/MDM configuration remains a separate operator/admin source; detect and authorize or fail closed. Provider authentication under the isolated home/config must be verified. Same-user code could write controller state; that is outside the supported boundary. S01 establishes non-inference compatibility; the first actual inference in S02 occurs only after trusted configuration/executable-extension isolation and applicable pre-dispatch controls are exercised. Runtime proof remains FS1.

### D5 — Command authorization from a trusted manifest

**Decision:** Maintain a controller-owned command manifest parsed from trusted sources. Each entry records name, registration source (`config_document`, `markdown`, `plugin`, `built_in`), plugin/callback identity, source/template hashes, configured agent/model/variant, shell-expression presence, allowed roles, focus applicability, and argument policy. Before dispatch, require trusted manifest, registration source/callback, registered name, authorized role/profile, effective agent/model/variant, safe template, safe delivery, and a stable registry/config manifest. Delegated/subagent behavior is authorized and attributable.

**Rationale:** `GET /api/command` returns only `name` and optional `description`; it does not expose the executable template, selected agent, model, callback, or registration source. A matching name/template hash cannot prove authorization when a plugin or other registration mechanism may replace the callback.

**Evidence:** `packages/core/src/config/plugin/command.ts` loads configured commands from config entries/Markdown, resolves agent/model, may switch session agent/model or create a child session, and transforms the command registry. `Command.Info` is name/description only.

**Alternatives considered:** Trusting command names; trusting the list plus post-execution identity; reimplementing template expansion. Rejected: the first two cannot prevent callback replacement, and the third duplicates runtime behavior.

**Limitations:** Markdown discovery follows symlinks. The trusted projection rejects symlinks/unexpected files. Plugin/dynamic registration and callback replacement require FS1 runtime proof. Config watcher/source changes must re-authorize or fail closed.

### D6 — Shell interpolation prevention

**Decision:** The v1 default and implemented protected policy are shell-free authorized command templates only. Arbitrary evidence-bearing assignments use a self-contained plain prompt. A registered command may carry an inline prompt only where the authorized shell-free template genuinely implements that delivery; initial registered-command arguments use a conservative explicit character allowlist that excludes backticks and any substitution behavior that could introduce executable shell interpolation. If the template/argument cannot be proven safe, use plain prompt delivery or mark the mode incompatible/HOLD. Do not strip or corrupt evidence to fit the transport. Never implement a second approximate command interpreter.

**Rationale:** The inspected command implementation expands arguments before matching shell expressions. The actual source expression is ``/!`([^`]+)`/g``, not the mangled shell-error rendering in the planning input. An argument or evidence string containing ``!`...` `` can therefore become an executed shell fragment. The shell runs in the location directory with combined output inserted into the prompt.

**Evidence:** `packages/core/src/config/plugin/command.ts` `evaluateTemplate`: argument replacement, then `text.matchAll(shellRegex)`, `ChildProcess.make(shell, ...)`, output replacement. ``shellRegex = /!`([^`]+)`/g``.

**Alternatives considered:** Escaping backticks or `!` (fragile and may corrupt evidence); base64-encoding arguments (template will not decode them); blocking all registered commands (fails FR-128); writing a second interpreter (prohibited and unsafe).

**Limitations:** Some existing command templates may contain shell interpolation. They are not safe for untrusted arguments and are outside the v1 protected policy; use a plain prompt or HOLD. A plain-prompt equivalent is preferred. The FS1 sentinel test must prove no side effect for an inert argument-originated expression.

### D7 — Fresh session per role assignment, bounded continuation, and reconcile — not exactly-once

**Decision:** Create a fresh session with a controller-generated ID per independent role assignment. A logical implementation assignment may continue in the same implementation session for bounded validation-feedback turns; each validation-feedback request has its own durable `dispatch_attempt` identity and admission identity. A planning/review dispatch may have no assignment. Record enough pre-dispatch session state and admission identity to distinguish the newly requested execution from previous completed turns; an earlier assistant response or idle record must never satisfy terminal completion for a later request.

Session creation is a distinct external operation: record its authorized role, configuration, permissions, requested identity, and recoverable controller operation identity before crossing the creation boundary; create and reconcile; persist the actual session identity and applicable pre-dispatch session observation; and block prompt/command dispatch while the creation outcome is ambiguous. A caller-supplied session ID is source-confirmed by `POST /api/session`; idempotent repeated creation is not established, so the ID is used for reconciliation only where runtime behavior supports it. Never blindly repeat a potentially executed creation request.

For the prompt/command attempt itself, persist `prepared` with the reconciled session ID, role, assignment/version where applicable, requested identity, request hash, command manifest, admission identity, and prior session state; recheck authorization/preconditions; then persist `potentially_sent` before crossing the prompt/command boundary. The controller phase and external execution outcome are separate: `prepared`, `potentially_sent`, `terminal_observed`, `ambiguous`, `reconciled`, and definite pre-boundary `failed` are lifecycle phases; `execution_outcome` records `not_sent`, `admitted`, `completed`, `failed`, or `unknown`. A `prepared` attempt whose boundary definitely was not crossed is safe to dispatch after preconditions are rechecked; a `potentially_sent` attempt is never blindly replayed; an attempt whose boundary cannot be established is ambiguous and remains recoverable through later observation. A reconciled attempt does not normally transition into failed. Observe through `wait`, session state, messages, inbox, and export. Do not promise exactly-once command execution.

**Rationale:** The command endpoint returns HTTP 204 with no caller-supplied message ID. The prompt endpoint accepts an optional client message ID and returns `SessionInbox.User`, but command admission has no equivalent. Fresh sessions, a separate session-creation operation, and a durable attempt phase make attribution/reconciliation tractable. The source schema confirms a caller-supplied session ID is accepted; it does not establish idempotency.

**Evidence:** `packages/protocol/src/groups/session.ts` `session.create` payload accepts optional `id`, plus command/prompt/wait/messages/export; `packages/server/src/handlers/session.ts`; assistant message schema. OpenCode historical revision `75eac78b27f20096e95b832034208aab0882693f`.

**Alternatives considered:** One long session for every role (ambiguous attribution); resend after timeout (duplicate inference); intent-only recovery (cannot prove non-send); assuming repeated create with the same ID is idempotent (not established); exactly-once claim (unsupported). Rejected.

**Limitations:** `session.wait` is experimental/process-local. After restart, terminal evidence comes from durable session/message/export. A `potentially_sent` attempt without terminal evidence blocks promotion. A previous assistant turn in the same continuation session cannot satisfy a later attempt's terminal attribution. An ambiguous session-creation outcome blocks prompt/command dispatch until reconciled.

### D8 — Role session permissions plus controller-only Git

**Decision:** Create role-specific sessions with `Permission.Ruleset` intent: planning and review read-only; implementation may edit authorized paths but may not invoke shell, Git, or network; review may not edit/write/shell/Git. Implementation receives real validation feedback only through the controller: an approved validation definition is run by the controller against the exact draft/candidate, and the result is returned as a bounded continuation in the same logical assignment/session. Verify actual tool enforcement/inheritance and continuation in FS1. Treat permissions as defense-in-depth, not an OS sandbox.

**Rationale:** `session.create` accepts permissions; the last matching rule wins. Shell-denied implementation still needs compiler/test feedback. A controller-run validation plus same-assignment continuation preserves the authority boundary without arbitrary bash or a second orchestrator.

**Alternatives considered:** Prompt-only restrictions; `--auto`; assuming path separation is a sandbox; enabling arbitrary bash; creating a new planning/review session for every validation. Rejected.

**Limitations:** Exact action/resource names, path-scoped enforcement, and continuation transport are unverified. If review cannot be read-only, implementation can invoke shell/Git, or feedback cannot be safely continued, the affected mode fails closed.

### D9 — Rebase on an authorized checkout, no worktrees

**Decision:** Use genuine `git rebase --onto U1 U0` on an authorized dedicated checkout/integration branch. Verify clean state, repository identity, `HEAD == F0`, ancestry, target pin, lease, and prior owner/child-process safety. Record intent and expected old/new identities **before** creating backup refs/updating branches. Execute, observe, reconcile, then persist. Do not create worktrees automatically. Use isolated Git config/env with no hooks/signing/editors/autostash/submodule recursion/credential helpers. Disable rerere for acceptance. Push/force-push remain disabled.

**Rationale:** The spec requires genuine rebase, recoverable checkpoints, and controller-only Git. Intent-before-mutation and HEAD identity are required for recovery. Worktrees add lifecycle/cleanup risk.

**Alternatives considered:** Upstream-first transplant (one-time feature 016 strategy; not ordinary ForkSync rebase), cherry-pick (loses interval topology), worktrees (unnecessary), direct branch reset (destructive), inherited Git config/hooks (non-deterministic).

**Limitations:** Merge commits, upstream rewrites, non-ancestor targets, missing objects, and unsupported Git policy enter HOLD. The illustrative command is not assumed valid for arbitrary topology.

### D10 — Candidate identity is the controller commit/tree

**Decision:** Distinguish immutable source evidence, controller-captured draft state (HEAD/rebase/index/conflict/worktree snapshot), and committed candidate identity. Conflict/repair assignments bind to a draft; final validation/review bind to the committed candidate tree. If the tree changes, affected evidence is invalidated. Untracked/generated files that affect validation are declared and committed or excluded; unknown dirty state blocks promotion. Promotion is eligibility → intent → ref → DB → accepted, not one atomic Git/SQLite operation.

**Rationale:** An unresolved rebase has no final tree; claiming one would block the edits needed to create it. Validating a mutable worktree cannot prove the accepted commit. A draft identity supports conflict work; a committed tree supports final acceptance.

**Alternatives considered:** Requiring the final tree before conflict repair (impossible); validating the worktree and committing later (evidence mismatch); treating a ref as acceptance (circular); shared Git/SQLite atomicity (false). Rejected.

**Limitations:** Draft snapshots can be large but are content-addressed. Generated artifacts outside the tree are hashed/applicability-bound. Final acceptance still requires the committed candidate.

### D11 — Content-addressed evidence with explicit applicability

**Decision:** Store evidence payloads as content-addressed artifacts and metadata in SQLite. Record source kind (Git blob/diff/tree, worktree snapshot, draft state, validation output, runtime observation, model proposal), source SHA or draft ID, path/range where applicable, content hash, provenance, applicability, limitations, and observed/estimated/unexecuted status. Reuse only when source closure, dependencies, contract/keeper identity, runtime assumptions, validation environment, and draft/candidate premise remain applicable.

**Rationale:** Large logs/excerpts do not belong in SQLite. Content addressing makes integrity/reuse auditable. Git blobs and worktree snapshots have different provenance and must remain distinguishable. A conservative declared closure plus changed-path impact is sufficient.

**Alternatives considered:** Storing all evidence in SQLite (bloat), re-collecting everything (wasteful), vector DB/retrieval service (unnecessary), assuming SHA equality proves applicability (false), treating a worktree snapshot as a Git blob (false provenance).

**Limitations:** Unknown applicability triggers revalidation/HOLD. An authorized edit changes draft identity; affected premises are revalidated without invalidating the whole logical assignment. Unexpected changes invalidate affected evidence.

### D12 — Structured proposal, prepared first edit, remaining edit map

**Decision:** Preparation is proportionate to the actual task, available evidence, demonstrated model capability, and engineering risk. Two proportionate paths exist within one contract. **Minimal sufficient preparation** uses a concise deterministically assembled assignment when an established low-risk change already has adequate evidence; it does not launch additional semantic planning or checking sessions without a concrete reason. **Expanded preparation** performs targeted acquisition and bounded semantic planning/checking for an architecture-affecting change with missing material evidence. Both paths require verified evidence, authorized scope, concrete edit locations, required invariants, decisive assertions, validation criteria, and a directly executable first substantive edit where technically justified.

The planning model, when semantic reasoning is necessary, returns a typed proposal with a material feasibility statement. The controller performs (1) deterministic integrity/mechanical applicability and (2) material technical feasibility (owners/APIs/callers/invariants/dependencies), using existing evidence, deterministic checks, or a bounded independent check proportional to risk. The controller extracts/inlines exact source and may assemble the prompt deterministically from established information; a separate model call solely to assemble a prompt is not required. The assignment has immutable versions/multiple turns, a full edit map, first ready-to-apply substantive edit, remaining decisions/locations, invariants, positive/negative assertions, validation criteria, and controller-mediated validation feedback. Subsequent edits are not preimplemented. Deterministic mechanical changes may use full patches and require no model-based preparation.

**Rationale:** CL06 allows Terra Low to avoid reproducing a stronger coordinator's full code preparation, but FR-053 still requires independent material feasibility. Mechanical applicability is not semantic correctness. Literal inline evidence makes the prompt self-contained. Shell-denied implementation needs controller-run feedback. More orchestration is not automatically better: a stronger model may need fewer planning sessions, larger assignments, less detail, fewer checks, and fewer repairs. The mandatory engineering guarantees do not vary with model capability; the cognitive assistance does. A short prompt is acceptable only if it preserves every necessary invariant and negative assertion.

**Alternatives considered:** Treating path/hash/patch checks as sufficient feasibility (weakens FR-053); requiring a second model pass for trivial changes (overhead); requiring a model planning session where an adequate decision already exists; requiring a separate model call only to assemble a prompt; requiring full slice preimplementation (contradicts CL06); attachment-only evidence (renewed discovery); arbitrary bash for test feedback (authority violation); token-only command delivery (not self-contained); equating prompt length or number of stages with quality. Rejected.

**Limitations:** Material feasibility can still be wrong; validation/review remain mandatory. The first edit can be semantically wrong. The implementation agent must complete the slice with validation feedback, not necessarily within one assistant turn. A concise assignment can be insufficient if it omits a necessary invariant or negative assertion. Failed preparation must be distinguished from implementation overload. The workflow remains adjustable as models improve because mandatory Git/persistence/runtime/evidence/acceptance owners are separate from the amount of cognitive assistance.

### D13 — Controller validation, fresh review, controller acceptance

**Decision:** The controller executes operator-owned validation definitions, records argv/cwd/exit/raw output, checks keeper integrity and negative controls, and obtains a fresh read-only review. Eligibility is a controller predicate over the committed candidate, approved contract, keepers, runtime installation, review closure, current lease, and no blocking ambiguity/HOLD. Eligibility does not require the checkpoint row. Promotion records intent/expected old-new refs before Git, creates/observes the ref, commits SQLite, then marks accepted. Draft validation is feedback only. Model PASS is never sufficient. Production initial-checkpoint onboarding belongs to S07: an `acceptance_kind=initial` candidate has no accepted base/parent and never fabricates one; ordinary migration candidates require an accepted base. `init` remains registration only, and ordinary rebase waits for initial acceptance.

**Rationale:** Constitution VII/FR-175–194 require independent, assertion-preserving acceptance. Separating eligibility/intent/ref/DB/promotion resolves the circular predicate and external-operation ordering.

**Alternatives considered:** Trusting reviewer prose; aggregate green tests; reusing implementation session; weakening tests; requiring the checkpoint row for eligibility; atomic Git/SQLite promotion. Rejected.

**Limitations:** Review is model-based and can miss issues. Deterministic keepers/negative controls carry primary guarantees. Semantic equivalence is not claimed. Ref/DB promotion requires reconciliation. Initial acceptance still requires the approved contract, complete applicable keepers, evidence, runtime identity, and independent review; a Git hash or existing ref alone is insufficient.

### D14 — Bounded calibration against a static baseline

**Decision:** Keep separate batch and slice budgets keyed by stable execution profile/runtime installation and the immutable preparation-policy identity. Workload scopes use features (seams/contracts, owners, APIs/callers, conflicts, dependencies/coupling, security/concurrency, evidence/context, slice count, validation surface, net target architectural impact). Candidate selection is a bounded two-stage lookahead: cheap deterministic coarse investigation of pinned ancestry, meaningful endpoints, changed paths/seams, surviving/replaced owners, APIs/callers, dependencies, validation surface, and net architecture-boundary changes; then proportionate detailed evaluation of direct adaptation burden, coupled owners, plausible slices, keeper/security constraints, repeated adaptation/validation cost, uncertainty, and budget compatibility. Prefer target-first or newest-to-oldest investigation of meaningful endpoints; no traversal algorithm is mandated. Do not assume monotonic complexity or terminate solely because an intermediate revision looks oversized. All upstream history through the selected endpoint is integrated by genuine rebase; no cherry-picking. Recalculate the remaining route after accepted checkpoints or material evidence.

A configurable hold/grow/reduce policy grows only after sufficient accepted evidence in the same feature class, decomposes on repeatable scope-attributable overload, holds on unknown/mixed evidence, and invalidates on profile/installation/preparation-policy change. Execution diagnostics record time/tokens before first edit, repeated reads/planning, planned-action completion, unresolved work, corrective rounds, accepted-slice cost, and coordination cost separately for deterministic evidence acquisition, model planning, additional feasibility checking, prompt preparation, implementation, independent review, validation, repair/repeated preparation, and total cost per accepted scope; unavailable metrics are explicit. A concise assignment that preserves the same acceptance guarantees may be preferable to a more elaborate one. Unmeasurable hard limits are reported unsupported/blocked. Controlled replay compares against a static conservative baseline, including non-improving outcomes, and may compare minimal-sufficient versus expanded preparation and target-aware lookahead under equivalent acceptance requirements, reporting avoided repeated adaptations, candidate investigation, total duration, and the cost of lookahead itself.

**Rationale:** SC-008 requires adaptive behavior, not monotonic improvement. A defined workload representation, target-aware ordering, evidence threshold, coordination-cost measurement, and unknown rule make the strategy implementable without AIMD/ML. Optimizing total cost to the pinned target avoids adapting to working but superseded intermediate architectures.

**Alternatives considered:** AIMD requirement; ML predictor; token-only budgets; commit count as capability; adapting to the next reachable intermediate merely because it is reachable; assuming monotonic difficulty or binary search as a general rule; per-commit model calls or trial migrations; a universal architecture-version detector; a global route optimizer; a third independent learning system; optimizing prompt length or time to first edit in isolation; assuming hard limits are enforced when unmeasurable. Rejected.

**Limitations:** Tasks select numeric defaults/fixture sizes. Model stochasticity means the replay reports distributions/actual outcomes, not guaranteed improvement, and lookahead may not pay for itself. Some telemetry may be unavailable. The lookahead remains bounded and proportionate; a simple direct transition does not require a complex multistage search.

### D15 — Historical replay uses a frozen reachable interval, not an implementation-slice label

**Decision:** TLS trust/managed admission is the **preferred candidate architecture-transition family**, not an already established bounded upstream interval. A read-only Git evidence step must select a reproducible reachable consecutive upstream interval and freeze: exact accepted starting upstream/fork pair, exact benchmark endpoint (separate from extended target `9e65f320a08ceb93528a22d718a4b3504a6a09b5`), complete approved contract applicable to the starting fork, all applicable keepers, revision-appropriate validation definitions, and an explicitly authorized dedicated historical migration checkout. Read-only discovery does not authorize mutation; the active development checkout is never a destructive replay fixture, and worktrees are not created automatically. A smaller derivative contract must be explicitly bound to a reproducible fork fixture and operator approval; it cannot silently narrow the full contract.

**Rationale:** S2 is a feature 016 implementation-slice label, not a verified commit interval. Running the bounded replay against the extended target while using TLS-only keepers could accidentally become the full ~852-commit migration or under-validate unrelated fork features. A frozen interval plus complete applicable contract/keepers makes the benchmark reproducible and honest.

**Alternatives considered:** Treating S2 as the interval (invalid); using the extended target as the mandatory endpoint (too broad); TLS-only keepers for the whole fork (under-validation); documentation-only interval (insufficient); selecting after seeing results (prohibited); destructively replaying on the operator's active development checkout or automatically creating worktrees (unauthorized).

**Limitations:** Exact interval/start/endpoint/contract/keeper evidence and an authorized dedicated historical checkout are not yet available; SC-019 remains HOLD and does not block S00–S09 or S11 implementation/reporting. Do not assume final feature 016 test commands exist or mean the same at the historical checkpoint. No historical result is claimed. An honest HOLD cannot authorize final Convergence PASS.

### D16 — FS1–FS4 implementation groups

**Decision:** FS1 verified runtime adapter, split into S01 non-inference compatibility and S02 first authorized inference plus pre-dispatch controls, with S03 completing focus, command expansion, provider-route acceptance, continuation, and the FS1 gate; FS2 durable state/Git engine, split into S00 foundation, S04 Git core, and S05 promotion/recovery; FS3 evidence-driven semantic maintenance, split into S06 preparation and S07 execution/acceptance; FS4 adaptive maintenance/historical replay. FS2-foundation lands before FS1 durable recovery acceptance. FS1 adapter work may proceed in parallel against the same persistence interface. S06 requires S00/S02/S04 and does not require S05. S07 requires S03/S05/S06. S08 requires S07. S09 requires S08. S10 requires S09 plus frozen historical prerequisites. S11 implementation/reporting may proceed after S09 while historical acceptance is pending; final Convergence requires all mandatory evidence including SC-019. Production initial-checkpoint onboarding is S07, not S05.

**Rationale:** These are coherent buildable outcomes with clear validation boundaries. FS1 cannot claim durable dispatch/recovery without FS2’s persistence owner, and FS1 must not create a competing temporary production database. An in-memory fake cannot establish durable recovery. S01 must not claim protected inference before trusted configuration, authorization, session permissions, and dispatch ordering exist; the first actual inference belongs to S02 after those preconditions are exercised. Initial acceptance needs contract import (S06), eligibility (S07), and promotion (S05), so it cannot be a prerequisite for those owners.

**Alternatives considered:** One monolithic slice (overload); one task per FR (fragmentation); FS1 with an in-memory fake claimed as durable recovery (invalid); runtime-only first with no state (cannot test recovery); attempting protected inference in S01 before security preconditions (circular/unsafe); production initial onboarding in S05 before contract/eligibility owners exist (circular). Rejected.

**Limitations:** Tasks may split a group where a coherent outcome remains. FS2 is internally sequenced S00→S04→S05. S06 does not require S05; S05 does not require S06/S07 semantic acceptance. S11 can prepare documentation/reporting while SC-019 is HOLD but cannot pass final Convergence.

### D17 — Spec Kit commands are adapter capabilities, not a workflow dependency

**Decision:** Use actual registered commands where authorized and safe; use trusted plain prompts otherwise. Do not require the external workflow engine. Support `slice-review` and `slice-close-hold` where a project configures them; do not invent them. Preserve the Constitution gate order and the narrower maintenance policy.

**Rationale:** The ForkSync project-local inventory has the nine core commands but not the two slice commands. The installed workflow does not wire Clarify/Analyze/slice review/HOLD closure/Convergence. The Spec Kit workflow engine is not necessary for the controller's state machine.

**Alternatives considered:** Requiring the workflow engine (extra dependency/authority); assuming every project has `speckit.implement`; treating slash-prefixed prompts as commands. Rejected.

**Limitations:** Command availability and template safety vary by project; the adapter must discover and fail closed or use plain prompts.

### D18 — Same-user isolation is not an OS sandbox

**Decision:** State explicitly that v1 does not protect against arbitrary malicious code executing as the same OS user. The supported boundary covers candidate-controlled configuration, command templates, model/agent selection, trust fallback, Git authority, evidence integrity, and credential handling. Modes requiring stronger isolation fail closed or remain unsupported.

**Rationale:** The specification already says application permissions are not an OS sandbox and excludes compromised local environments. Claiming otherwise would weaken the security contract.

**Alternatives considered:** Claiming filesystem path separation/hashes are a sandbox; adding a macOS sandbox dependency without a demonstrated requirement; running untrusted tests with provider credentials. Rejected.

**Limitations:** Candidate tests execute code. The validation environment is scrubbed of provider credentials, but same-user filesystem access remains. This is documented as residual risk, not a hidden guarantee.

## Evidence Inventory

| Evidence | Identity / source | What it establishes | What it does not establish |
| --- | --- | --- | --- |
| Approved spec | `spec.md` SHA-256 `0c9dbd...12c1` | Product contract, FR/SC, CL01–CL06 | Runtime behavior |
| Constitution | `.specify/memory/constitution.md` SHA-256 `fd1bbb...7028` | Governance principles | Implementation |
| Runtime binary | `/Users/do/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode`, version `0.0.0-dev-202612021305`, SHA-256 `d958945c...13b7` | Available development runtime fixture | Protected launch (inside maintained repo); actual inference/command execution |
| `/api/info` | Preliminary smoke evidence | PID/version/`tlsCaMode=bundled` reported | Provider route behavior |
| Command source | `packages/core/src/config/plugin/command.ts` | Config/Markdown commands, plugin transform, argument expansion, shell interpolation, agent/model switch, child session | Runtime expansion/callback result |
| Discovery source | `packages/core/src/config/discovery.ts` | System/MDM, global config, global `.agents`/`.claude`, ancestor/project `.opencode`/`.agents`/`.claude` sources | Supported CLI flags beyond inspected env |
| Server process | `packages/cli/src/server-process.ts` | `OPENCODE_CONFIG_DIR`, project-disable env, config file/content, claude/instructions switches | Actual full-source isolation success |
| Command schema | `packages/schema/src/command.ts` | `GET /api/command` only name/description | Template/agent/model/callback/registration source |
| Session protocol | `packages/protocol/src/groups/session.ts` | Create/prompt/command/wait/messages/export; command 204; prompt admission | Terminal semantics without runtime test |
| Session messages | `packages/schema/src/session-message.ts` | Assistant `agent`, `model`, `finish`, `tokens`, time fields | Actual model identity |
| Permissions | `packages/schema/src/permission.ts`, `session.ts` | Ruleset and last-match-wins description | Actual tool enforcement/inheritance |
| Historical contract | feature 016 `maintenance/fork-contract.md` etc. | Candidate full fork contract/keepers/seams | Active authority; DRAFT |
| Historical S2 contract | feature 016 `contracts/s2-tls-admission-pty.md` | Candidate TLS/admission keeper detail | A verified bounded upstream interval; full-fork acceptance |
| Historical path inventory | feature 016 `changed-path-disposition.json` | 557 changed paths, 147 overlapping upstream paths, S2 implementation-slice labels | Upstream commit endpoints; conflict counts; benchmark interval boundary |
| Historical static scope | Feature 016 plan/research | Approximately 852 upstream commits and four fork provenance commits | Demonstrated capability or accepted progress |
| Historical interval selection | Read-only Git evidence required | Exact reachable consecutive start/endpoint, accepted pair, full applicable keepers | Not yet established; SC-019 HOLD |

## Rejected Alternatives

- **Worktrees as the ordinary integration mechanism.** Not required, extra lifecycle and cleanup risk; a dedicated checkout is simpler.
- **Event sourcing or a general workflow framework.** Adds a second state authority and reconciliation surface.
- **A vector database or retrieval service.** Evidence is structured and bounded; deterministic path/source queries suffice.
- **A general plugin framework.** Reuse the existing OpenCode plugin/agent mechanism.
- **A custom model transport or SDK.** Bypasses the approved runtime/trust boundary.
- **AIMD or fixed coefficients as requirements.** Not mandated; the adaptation strategy is configurable and empirically evaluated.
- **One task per FR.** Fragmentation without coherent outcomes.
- **Trusting command names or `GET /api/command`.** Insufficient for pre-dispatch authorization.
- **Token-only registered command delivery.** Not self-contained unless the authorized template implements it.
- **One model call per preparation obligation.** Assembles or rechecks information that deterministic code or already sufficient evidence can establish.
- **Treating more stages/checks/prompt length as better capability.** Coordination has a cost; equivalence must be measured.
- **Per-commit model analysis or trial migration.** Unbounded expensive investigation over hundreds/thousands of commits.
- **Adapting to the next reachable intermediate architecture by default.** May add planning/implementation/validation cost for a superseded endpoint.
- **Launching from a candidate build path.** Runtime replacement risk.
- **In-memory fake claimed as durable recovery.** Invalid acceptance claim.
- **Treating an implementation-slice label as a historical commit interval.** Under-validated / extended-target confusion.
- **Declaring the full fork accepted from TLS keepers alone.** Incomplete keeper coverage.
- **Requiring a final candidate tree before conflict repair.** Impossible during an unresolved rebase.
- **Treating Git ref creation and SQLite checkpoint commit as atomic.** They are separate systems.
- **Using an in-memory fake to claim durable recovery.** Invalid acceptance.
- **Ignoring global `.agents`/`.claude` because project config is disabled.** Incomplete isolation.
- **Escaping/stripping evidence to avoid shell interpolation.** Corrupts evidence and is fragile; use safe transport or plain prompts.
- **Synthetic success for historical replay.** Prohibited; HOLD instead.
- **Destructive historical replay on the active development checkout or automatic worktrees.** Unauthorized; use a verified dedicated checkout.
- **Treating an honest SC-019 HOLD as successful acceptance.** It cannot authorize final Convergence PASS.
- **Claiming a complete OS sandbox.** False for same-user execution.

## Remaining Research Obligations

All remaining unknowns are listed with their narrowest check and fail-closed behavior in [plan.md](plan.md#unresolved-technical-obligations). They are not unresolved product decisions. They are runtime, historical, and implementation evidence obligations for FS1–FS4.
