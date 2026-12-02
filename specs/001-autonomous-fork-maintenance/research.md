# Research: ForkSync Autonomous Fork Maintenance

**Feature**: `001-autonomous-fork-maintenance`  
**Date**: 2026-12-02  
**Status**: Plan research complete as documentation. P01–P08 correction pass applied; no product scope change. No runtime probe, implementation, historical replay, or acceptance claim.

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
| D7 | Fresh session per dispatch; durable attempt phase (`potentially_sent`); reconcile, never exactly-once | Accepted | Crash intent alone cannot prove non-send; ambiguity blocks promotion |
| D8 | Role session permissions + controller-mediated validation feedback + controller-only Git | Accepted with runtime obligation | Shell-denied implementation gets real feedback without arbitrary bash |
| D9 | Genuine rebase on an authorized checkout; HEAD==F0; no worktrees; controlled Git policy | Accepted | Recoverable, auditable integration without candidate Git authority |
| D10 | Draft identity during conflict; committed candidate identity for final acceptance; promotion separated | Accepted | Conflict work does not require a nonexistent final tree; ref/DB circularity removed |
| D11 | Content-addressed evidence store with Git-blob/worktree-snapshot provenance and applicability | Accepted | Evidence reuse is bounded and auditable |
| D12 | Structured proposal + semantic feasibility + prepared first edit + remaining edit map + inline evidence | Accepted | Terra Low is not required to reproduce full preparation; mechanical checks are not semantic proof |
| D13 | Controller-run validation + fresh review + eligibility/intent/ref/DB promotion | Accepted | Model prose cannot accept work; promotion is recoverable |
| D14 | Bounded hold/grow/reduce calibration with defined features/order/evidence/unknown handling | Accepted | SC-008 is implementable without AIMD or monotonic performance |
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

**Limitations:** System/MDM configuration remains a separate operator/admin source; detect and authorize or fail closed. Provider authentication under the isolated home/config must be verified. Same-user code could write controller state; that is outside the supported boundary. Runtime proof remains FS1.

### D5 — Command authorization from a trusted manifest

**Decision:** Maintain a controller-owned command manifest parsed from trusted sources. Each entry records name, registration source (`config_document`, `markdown`, `plugin`, `built_in`), plugin/callback identity, source/template hashes, configured agent/model/variant, shell-expression presence, allowed roles, focus applicability, and argument policy. Before dispatch, require trusted manifest, registration source/callback, registered name, authorized role/profile, effective agent/model/variant, safe template, safe delivery, and a stable registry/config manifest. Delegated/subagent behavior is authorized and attributable.

**Rationale:** `GET /api/command` returns only `name` and optional `description`; it does not expose the executable template, selected agent, model, callback, or registration source. A matching name/template hash cannot prove authorization when a plugin or other registration mechanism may replace the callback.

**Evidence:** `packages/core/src/config/plugin/command.ts` loads configured commands from config entries/Markdown, resolves agent/model, may switch session agent/model or create a child session, and transforms the command registry. `Command.Info` is name/description only.

**Alternatives considered:** Trusting command names; trusting the list plus post-execution identity; reimplementing template expansion. Rejected: the first two cannot prevent callback replacement, and the third duplicates runtime behavior.

**Limitations:** Markdown discovery follows symlinks. The trusted projection rejects symlinks/unexpected files. Plugin/dynamic registration and callback replacement require FS1 runtime proof. Config watcher/source changes must re-authorize or fail closed.

### D6 — Shell interpolation prevention

**Decision:** The v1 default is shell-free authorized command templates only. Arbitrary evidence-bearing assignments use a self-contained plain prompt. A registered command may carry an inline prompt or a safe token only where the authorized template genuinely implements that delivery. If the template/argument cannot be proven safe, use plain prompt delivery or mark the mode incompatible/HOLD. Any shell-bearing exception requires concrete technical justification and independent operator authorization. Never implement a second approximate command interpreter.

**Rationale:** The inspected command implementation expands arguments before matching shell expressions. The actual source expression is ``/!`([^`]+)`/g``, not the mangled shell-error rendering in the planning input. An argument or evidence string containing ``!`...` `` can therefore become an executed shell fragment. The shell runs in the location directory with combined output inserted into the prompt.

**Evidence:** `packages/core/src/config/plugin/command.ts` `evaluateTemplate`: argument replacement, then `text.matchAll(shellRegex)`, `ChildProcess.make(shell, ...)`, output replacement. ``shellRegex = /!`([^`]+)`/g``.

**Alternatives considered:** Escaping backticks or `!` (fragile and may corrupt evidence); base64-encoding arguments (template will not decode them); blocking all registered commands (fails FR-128); writing a second interpreter (prohibited and unsafe).

**Limitations:** Some existing command templates may contain shell interpolation. They are not safe for untrusted arguments and are outside the v1 default; an exception requires concrete justification and independent authorization. A plain-prompt equivalent is preferred. The FS1 sentinel test must prove no side effect for an inert argument-originated expression.

### D7 — Fresh session per assignment and reconcile, not exactly-once

**Decision:** Create a fresh session with a controller-generated ID per dispatch where practical. Persist a `dispatch_attempt` with role, session, assignment/version (nullable for planning/review), requested profile, command/prompt identity, argument/template hashes, and phase. Persist `potentially_sent` before crossing the external boundary; after a crash, never infer “not sent” from an intent record. Observe through `wait`, session state, messages, inbox, and export. Reconcile ambiguity; never blindly resend. Do not promise exactly-once command execution.

**Rationale:** The command endpoint returns HTTP 204 with no caller-supplied message ID. The prompt endpoint accepts an optional client message ID and returns `SessionInbox.User`, but command admission has no equivalent. Fresh sessions and a durable attempt phase make attribution/reconciliation tractable.

**Evidence:** `packages/protocol/src/groups/session.ts` command/prompt/wait/messages/export; `packages/server/src/handlers/session.ts`; assistant message schema.

**Alternatives considered:** One long session (ambiguous attribution); resend after timeout (duplicate inference); intent-only recovery (cannot prove non-send); exactly-once claim (unsupported). Rejected.

**Limitations:** `session.wait` is experimental/process-local. After restart, terminal evidence comes from durable session/message/export. A `potentially_sent` attempt without terminal evidence blocks promotion.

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

**Decision:** The planning model returns a typed proposal with a material feasibility statement. The controller performs (1) deterministic integrity/mechanical applicability and (2) material technical feasibility (owners/APIs/callers/invariants/dependencies), using existing evidence, deterministic checks, or a bounded independent check proportional to risk. The controller extracts/inlines exact source. The assignment has immutable versions/multiple turns, a full edit map, first ready-to-apply substantive edit, remaining decisions/locations, invariants, positive/negative assertions, validation criteria, and controller-mediated validation feedback. Subsequent edits are not preimplemented. Deterministic mechanical changes may use full patches.

**Rationale:** CL06 allows Terra Low to avoid reproducing a stronger coordinator's full code preparation, but FR-053 still requires independent material feasibility. Mechanical applicability is not semantic correctness. Literal inline evidence makes the prompt self-contained. Shell-denied implementation needs controller-run feedback.

**Alternatives considered:** Treating path/hash/patch checks as sufficient feasibility (weakens FR-053); requiring a second model pass for trivial changes (overhead); requiring full slice preimplementation (contradicts CL06); attachment-only evidence (renewed discovery); arbitrary bash for test feedback (authority violation); token-only command delivery (not self-contained). Rejected.

**Limitations:** Material feasibility can still be wrong; validation/review remain mandatory. The first edit can be semantically wrong. The implementation agent must complete the slice with validation feedback, not necessarily within one assistant turn.

### D13 — Controller validation, fresh review, controller acceptance

**Decision:** The controller executes operator-owned validation definitions, records argv/cwd/exit/raw output, checks keeper integrity and negative controls, and obtains a fresh read-only review. Eligibility is a controller predicate over the committed candidate, approved contract, keepers, runtime installation, review closure, current lease, and no blocking ambiguity/HOLD. Eligibility does not require the checkpoint row. Promotion records intent/expected old-new refs before Git, creates/observes the ref, commits SQLite, then marks accepted. Draft validation is feedback only. Model PASS is never sufficient.

**Rationale:** Constitution VII/FR-175–194 require independent, assertion-preserving acceptance. Separating eligibility/intent/ref/DB/promotion resolves the circular predicate and external-operation ordering.

**Alternatives considered:** Trusting reviewer prose; aggregate green tests; reusing implementation session; weakening tests; requiring the checkpoint row for eligibility; atomic Git/SQLite promotion. Rejected.

**Limitations:** Review is model-based and can miss issues. Deterministic keepers/negative controls carry primary guarantees. Semantic equivalence is not claimed. Ref/DB promotion requires reconciliation.

### D14 — Bounded calibration against a static baseline

**Decision:** Keep separate batch and slice budgets keyed by stable execution profile/runtime installation. Workload scopes use features (seams/contracts, owners, APIs/callers, conflicts, dependencies/coupling, security/concurrency, evidence/context, slice count, validation surface). Candidate batches are reachable coherent consecutive endpoints ordered by coherence/risk/coupling/evidence/slices/safety. A configurable hold/grow/reduce policy grows only after sufficient accepted evidence in the same feature class, decomposes on repeatable scope-attributable overload, holds on unknown/mixed evidence, and invalidates on profile/installation change. Execution diagnostics record time/tokens before first edit, repeated reads/planning, planned-action completion, unresolved work, corrective rounds, and accepted-slice cost; unavailable metrics are explicit. Unmeasurable hard limits are reported unsupported/blocked. Controlled replay compares against a static conservative baseline, including non-improving outcomes.

**Rationale:** SC-008 requires adaptive behavior, not monotonic improvement. A defined workload representation, ordering, evidence threshold, and unknown rule make the strategy implementable without AIMD/ML.

**Alternatives considered:** AIMD requirement; ML predictor; token-only budgets; commit count as capability; assuming hard limits are enforced when unmeasurable. Rejected.

**Limitations:** Tasks select numeric defaults/fixture sizes. Model stochasticity means the replay reports distributions/actual outcomes, not guaranteed improvement. Some telemetry may be unavailable.

### D15 — Historical replay uses a frozen reachable interval, not an implementation-slice label

**Decision:** TLS trust/managed admission is the **preferred candidate architecture-transition family**, not an already established bounded upstream interval. A read-only Git evidence step must select a reproducible reachable consecutive upstream interval and freeze: exact accepted starting upstream/fork pair, exact benchmark endpoint (separate from extended target `9e65f320a08ceb93528a22d718a4b3504a6a09b5`), complete approved contract applicable to the starting fork, all applicable keepers, and revision-appropriate validation definitions. A smaller derivative contract must be explicitly bound to a reproducible fork fixture and operator approval; it cannot silently narrow the full contract.

**Rationale:** S2 is a feature 016 implementation-slice label, not a verified commit interval. Running the bounded replay against the extended target while using TLS-only keepers could accidentally become the full ~852-commit migration or under-validate unrelated fork features. A frozen interval plus complete applicable contract/keepers makes the benchmark reproducible and honest.

**Alternatives considered:** Treating S2 as the interval (invalid); using the extended target as the mandatory endpoint (too broad); TLS-only keepers for the whole fork (under-validation); documentation-only interval (insufficient); selecting after seeing results (prohibited).

**Limitations:** Exact interval/start/endpoint/contract/keeper evidence is not yet available; SC-019 remains HOLD and does not block FS1–FS3. Do not assume final feature 016 test commands exist or mean the same at the historical checkpoint. No historical result is claimed.

### D16 — FS1–FS4 implementation groups

**Decision:** FS1 verified runtime adapter; FS2 durable state/Git engine; FS3 evidence-driven semantic maintenance; FS4 adaptive maintenance/historical replay. FS2-foundation (shared persistence/schema/artifacts/journal/leases/dispatch attempts) lands before FS1 durable recovery acceptance. FS1 adapter work may proceed in parallel against the same persistence interface. FS3 depends on FS1+FS2; FS4 depends on FS3.

**Rationale:** These are coherent buildable outcomes with clear validation boundaries. FS1 cannot claim durable dispatch/recovery without FS2’s persistence owner, and FS1 must not create a competing temporary production database. An in-memory fake cannot establish durable recovery.

**Alternatives considered:** One monolithic slice (overload); one task per FR (fragmentation); FS1 with an in-memory fake claimed as durable recovery (invalid); runtime-only first with no state (cannot test recovery); state-only first with no adapter (cannot test protected execution). Rejected.

**Limitations:** Tasks may split a group where a coherent outcome remains. FS2 is internally sequenced foundation→Git. FS1 and FS2-foundation can proceed in parallel only through the shared interface, without duplicate owners.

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
- **Claiming a complete OS sandbox.** False for same-user execution.

## Remaining Research Obligations

All remaining unknowns are listed with their narrowest check and fail-closed behavior in [plan.md](plan.md#unresolved-technical-obligations). They are not unresolved product decisions. They are runtime, historical, and implementation evidence obligations for FS1–FS4.
