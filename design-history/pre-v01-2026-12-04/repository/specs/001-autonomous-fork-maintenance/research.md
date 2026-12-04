# Research: ForkSync Autonomous Fork Maintenance (V0)

**Feature**: `001-autonomous-fork-maintenance`
**Date**: 2026-12-03
**Status**: Documentation only. No implementation, runtime probe, inference, historical replay,
or acceptance is claimed. S00/S01 evidence remains accepted under Constitution 1.0.0.

## 1. Purpose and Evidence Rules

This research supports the active V0 plan and task inventory. It uses the accepted S00/S01
implementation evidence, the active V0 specification, Constitution 2.0.0, the installed Spec Kit
definitions, and bounded source inspection of the available OpenCode V2 runtime.

Source-visible evidence is not runtime evidence. S01 established non-inference compatibility
only. The first actual protected inference, current-turn attribution, configuration isolation,
real onboarding, and historical acceptance remain unproven obligations.

## 2. Decision Summary

| ID | Decision | Status | Consequence |
| --- | --- | --- | --- |
| D1 | Python standard library, SQLite, TOML | Accepted | Minimal dependency and supply-chain surface; retain S00 owners. |
| D2 | One controller-owned maintenance loop | Accepted | No general workflow engine or second state authority. |
| D3 | OpenCode V2 ordinary prompt endpoint is the only V0 inference path | Accepted | No custom model transport or provider credentials in ForkSync. |
| D4 | Explicitly selected compatible execution profile | Accepted | Provider/model/variant/agent/runtime are operator configuration; no named model default. |
| D5 | Trusted startup, configuration-source isolation, and pre-dispatch authorization | Accepted with runtime obligation | Candidate/project overrides cannot redirect the protected profile; fail closed otherwise. |
| D6 | Ordinary prompts only; registered commands and command expansion deferred | Accepted | Slash-prefixed prompts remain ordinary; unsupported mechanisms are denied. |
| D7 | Fresh session per role assignment, durable session creation, dispatch phases, no blind replay | Accepted | Ambiguity blocks promotion; prior turns cannot satisfy later requests. |
| D8 | Genuine rebase on an authorized checkout; controller-only Git; no worktrees | Accepted | Recoverable, auditable integration without agent Git authority. |
| D9 | Draft identity during conflict; committed candidate identity for acceptance | Accepted | Conflict work does not require a nonexistent final tree. |
| D10 | Target-first endpoint selection with independent batch and assignment controls | Accepted | Avoid unnecessary intermediate adaptation; no calibration dependency. |
| D11 | Simple deterministic assignment; implementation agent may investigate and choose the solution | Accepted | No mandatory separate planning, complete edit map, feasibility layer, or prepared first edit. |
| D12 | Controller validation, fresh review, independent acceptance, basic outcomes | Accepted | Model PASS is insufficient; no capability-learning or replay engine required. |
| D13 | Historical validation is an ordinary maintenance run | Accepted with HOLD prerequisites | No separate replay engine; SC-V0-012 remains mandatory for final V0. |
| D14 | Same-user isolation is not an OS sandbox | Accepted | Supported boundary and residual risk are explicit. |

## 3. Detailed Decisions

### D1 — Python standard library, SQLite, and TOML

**Decision:** Implement the controller as a small Python 3.15 package using `sqlite3` for durable
state, `tomllib` for configuration, and standard-library HTTP/subprocess/hash/artifact
facilities. `state/persistence.py` remains the shared durable interface. No runtime third-party
dependency, ORM, orchestration framework, or third-party test framework is planned.

**Rationale:** The problem is deterministic orchestration, durable state, subprocess control, and
local HTTP. The standard library covers all of them and keeps the controller inspectable.

**Limitations:** SQLite concurrency is process-local and needs one owner plus leases. Typed record
validation is explicit. macOS is the V0 platform.

### D2 — One controller-owned maintenance loop

**Decision:** `maintenance.py` owns run state, target-first endpoint selection, typed outcomes,
bounded repair, checkpoint sequencing, and HOLD. Modules expose operations; they do not run
their own loops. Durable states are introduced only where interruption, uncertain external
effects, authority, or recovery require them.

**Rationale:** Multiple engines create competing state and ambiguous recovery. V0 does not need a
general workflow engine or a state for every reasoning action.

**Limitations:** The transition table must be complete. Unknown transitions fail closed.

### D3 — Ordinary OpenCode prompt endpoint is the only V0 inference path

**Decision:** All model work goes through the approved OpenCode V2 runtime using the ordinary
prompt endpoint. ForkSync does not implement provider transport, hold provider credentials, call
a remote model SDK, or execute registered commands in V0. Session creation, prompt dispatch,
terminal observation, and export use the supported runtime endpoints.

**Rationale:** The specification and Constitution make the runtime and its verified trust policy
the boundary. A second transport or command path would create an unverified route, credential
surface, or shell-interpolation risk.

**Evidence:** S01 established authenticated startup, `/api/info`, bounded discovery, and
non-inference compatibility. Source inspection established session/prompt/message/export
endpoints. S01 did not dispatch a prompt or command.

**Limitations:** Actual protected inference, current-turn attribution, and config isolation
remain V02 obligations. Remote routes are unsupported until their pre-dispatch and route-trust
obligations are implemented and proven.

### D4 — Explicitly selected compatible execution profile

**Decision:** The operator selects runtime, provider, model, reasoning variant, agent, and role.
The selection is recorded in the run/config snapshot. No provider, model, variant, agent, or
machine path is a product default. The local `splashNext` loopback profile is a development
fixture only.

**Rationale:** Model capability and provider configuration are operator decisions. Hardcoding a
named model would recreate the removed Terra Low release requirement and violate portability.

**Limitations:** The selected profile must be discovered and authorized unambiguously. A missing
or ambiguous profile fails closed. Local inference does not establish remote route trust.

### D5 — Trusted startup, configuration-source isolation, and pre-dispatch authorization

**Decision:** Launch the runtime with a controller-owned trusted config directory, project/
ancestor discovery disabled, a controller-owned isolated home, a controlled environment
allowlist, and a fresh server password. Inventory system/MDM, global, project/ancestor,
instruction, agent, skill, command, plugin, MCP, provider/endpoint, and runtime/TLS/proxy sources.
Before dispatch, authorize the selected profile, role, permissions, scope, and effective
configuration. Candidate or project-controlled overrides fail closed.

**Rationale:** S01 source evidence shows configuration discovery spans more than
`OPENCODE_CONFIG_DIR`; global `.agents`/`.claude` derive from the home directory. A matching
profile label is not proof of the effective configuration.

**Limitations:** System/MDM sources require operator authorization or fail closed. Provider
authentication under isolated config is a V02 proof obligation. Same-user code is outside the
supported boundary.

### D6 — Ordinary prompts only; registered commands and expansion deferred

**Decision:** V0 calls the ordinary prompt endpoint. It does not call the registered-command
endpoint, expand command arguments, execute command templates, authorize callbacks, load
candidate plugins, or apply implementation-focus hooks. A slash-prefixed string is an ordinary
prompt. Unsupported mechanisms are denied or reported unsupported.

**Rationale:** The inspected command path expands arguments before matching shell expressions
and can switch agent/model or create child sessions. V0 does not need that surface to deliver
autonomous fork maintenance. Deferral avoids an unproven shell/interpolation boundary.

**Limitations:** Projects that require registered-command governance receive an actionable
unsupported/HOLD result. They are not silently skipped. S01 command-manifest storage remains but
is not an execution authorization for V0.

### D7 — Sessions, dispatch attempts, attribution, and reconciliation

**Decision:** Create a fresh session per independent role assignment with a controller-supplied
correlation ID. Record session creation as a distinct durable operation before crossing its
boundary; reconcile and persist the actual session identity. For each prompt, persist `prepared`,
then commit `potentially_sent` before the network boundary. Observe the current turn, record the
external outcome separately from the controller phase, verify actual identity, and reconcile an
ambiguous attempt. Never blindly replay a request that may have executed.

**Rationale:** HTTP success is admission, not completion. A prior assistant turn or idle record
does not prove the current request completed. After a crash, intent alone does not prove
non-send.

**Limitations:** Exactly-once is not claimed. An ambiguous attempt remains recoverable and blocks
promotion until observed.

### D8 — Genuine rebase on an authorized checkout; no worktrees

**Decision:** Use genuine `git rebase --onto U1 U0` on an explicitly authorized dedicated
checkout and integration branch. Verify repository identity, clean state, `HEAD == F0`, ancestry,
immutable target, exclusive lease, required objects, and no in-progress operation. Record intent
and expected old/new identities before backup refs or branch updates. Use isolated Git config/
environment with no hooks/signing/editors/autostash/submodule recursion/credential helpers. Do
not create worktrees automatically. Push/force-push remain disabled.

**Rationale:** The product contract requires genuine rebase and recoverable checkpoints.
Worktrees add lifecycle and cleanup risk. Intent-before-mutation is necessary for recovery.

**Limitations:** Merge commits, upstream rewrites, non-ancestor targets, missing objects, dirty
state, or unsupported topology enter HOLD.

### D9 — Draft and candidate identity

**Decision:** An unresolved rebase has no final tree. Capture an immutable draft: HEAD, branch,
rebase state, conflict paths, index-stage blobs, and worktree snapshot hashes. Bind repair
assignments to the draft. After controller staging/continuation and semantic repair, commit the
exact candidate tree. Final validation and review bind to that tree. If the tree changes,
affected evidence is invalidated.

**Rationale:** Requiring a final tree before conflict repair is impossible; validating a mutable
worktree cannot prove the accepted commit.

**Limitations:** Draft snapshots can be large but are content-addressed. Unknown dirty state
blocks promotion.

### D10 — Target-first endpoint selection and two controls

**Decision:** Start from the pinned final target. Compute the net upstream change, changed paths/
deleted files, conflicts, surviving/replaced owners, APIs/callers, dependencies, fork seams,
keepers, validation surface, and security/concurrency boundaries. Prefer direct adaptation when
manageable. If one assignment is too large, decompose within the same interval before reducing
the interval. Evaluate a bounded set of meaningful earlier coherent endpoints only when
interval-level evidence justifies it. Keep batch and assignment controls independent. Recalculate
after accepted checkpoints or material evidence.

**Rationale:** Adapting to every intermediate upstream architecture can add cost for an
implementation that a later commit supersedes. Non-monotonic difficulty means a transient broken
or hard endpoint must not hide a manageable later endpoint.

**Alternatives rejected:** One adaptation per upstream commit; fixed commit-count batches;
monotonic-complexity assumptions; binary search as a general rule; per-commit model calls or
trial migrations; a global route optimizer or learning system.

**Limitations:** The evaluator is deterministic and bounded by available changed-path/owner/
keeper evidence. Uncertainty may require targeted evidence or an earlier coherent endpoint.
Commit count is a feature, never the sole estimate.

### D11 — Simple deterministic assignment

**Decision:** Assemble a deterministic assignment with exact repository/target or draft/candidate
identity, authorized scope, relevant changes/conflicts, approved behavior/keepers, restrictions,
validation commands, and acceptance requirements. The implementation agent may inspect relevant
source and choose the engineering solution inside the scope. Additional planning, prepared edits,
or independent feasibility reasoning require a concrete reason. Record the actual prompt artifact
and execution identity. A materially changed premise creates a new immutable revision.

**Rationale:** The prior mandatory separate planning/first-edit pipeline was the infrastructure-
first trajectory the operator rejected. Evidence-grounded scope plus same-session investigation
is sufficient for capable agents and preserves product/security blocking boundaries.

**Alternatives rejected:** Mandatory self-contained prepared prompt with complete edit map;
mandatory ready-to-apply first edit; a separate feasibility layer for every change; a
comprehensive assignment-version hierarchy; a database entity per reasoning step.

**Limitations:** A concise assignment can still be insufficient if it omits a necessary
invariant, keeper, or validation. Review and validation remain mandatory. A material product or
security uncertainty returns to bounded replanning or HOLD.

### D12 — Controller validation, fresh review, independent acceptance, basic outcomes

**Decision:** The controller executes exact approved argv, preserves real exit codes and raw
output, checks keeper semantics and negative controls, obtains a fresh read-only review, permits
bounded repair, and computes eligibility over the committed candidate. Promotion is staged
eligibility → intent → ref → DB → accepted. Basic outcomes record supported profile, interval,
assignment, progress, duration, tokens/cost when available, repairs, human interventions, and a
simple failure category.

**Rationale:** Model prose cannot accept work. Independent, assertion-preserving evidence remains
mandatory even when preparation is lean. Basic outcomes are enough to evaluate later extensions;
a calibration replay engine is not required to ship V0.

**Limitations:** Review is model-based and can miss issues; deterministic keepers carry the
primary guarantee. Some telemetry is unavailable and remains null.

### D13 — Historical validation is an ordinary run

**Decision:** Freeze a reproducible reachable historical interval, an actually accepted starting
pair, the complete approved contract/keepers, revision-appropriate validation definitions, and
an explicitly authorized dedicated checkout. Run the ordinary ForkSync maintenance path with the
selected profile. Do not build a replay engine or use the active development checkout
destructively. If mandatory inputs are unavailable, SC-V0-012 remains HOLD.

**Rationale:** The product must be demonstrated on a real fork, not a benchmark-only subsystem.
An ordinary run tests the actual product path and avoids duplicate orchestration.

**Limitations:** The exact interval/contract/keepers/validation and authorized checkout are not
yet established. HOLD is honest and withholds final V0 PASS.

### D14 — Same-user isolation is not an OS sandbox

**Decision:** State explicitly that V0 does not protect against arbitrary malicious code running
as the same OS user. The supported boundary covers candidate/project configuration, profile
selection, trust fallback, dispatch attribution, Git authority, evidence integrity, and
credential handling. Stronger isolation is unsupported and fails closed.

**Rationale:** OpenCode permissions are application-level controls. Claiming OS sandboxing would
weaken the security contract.

**Limitations:** Candidate validation executes code. The validation environment is scrubbed of
provider credentials, but same-user filesystem access remains residual risk.

## 4. Evidence Inventory

| Evidence | Identity / source | Establishes | Does not establish |
| --- | --- | --- | --- |
| Accepted V0 specification | `spec.md` SHA-256 `0fba6030...f794` | Active product contract | Implementation |
| Constitution 2.0.0 | `.specify/memory/constitution.md` SHA-256 `c252880f...1a7d` | Governance principles | Runtime behavior |
| S00 acceptance | T001–T013, Constitution 1.0.0 | Foundation persistence/artifact/journal/lease behavior | Runtime inference |
| S01 acceptance | T046–T050, Constitution 1.0.0 | Registration, controlled launch, authenticated info, readiness, bounded discovery, non-inference API compatibility | Protected inference, config isolation, terminal attribution |
| Runtime binary | `/Users/do/.local/state/forksync/s01-runtime/installations/pinned/bin/opencode`, version `0.0.0-dev-202612022312`, SHA-256 `78eaa3c0...ea58` | Accepted independent S01 installation; reverify before protected use | Protected inference or remote route trust |
| `/api/info` | S01 evidence | PID/version/`tlsCaMode=bundled` | Actual provider route behavior |
| Session/prompt source | OpenCode protocol/handlers inspected during planning | Ordinary prompt and observation endpoints | Actual inference or current-turn attribution |
| Command source | `packages/core/src/config/plugin/command.ts` | Argument expansion and shell-expression risk | Safe command delivery; V0 does not use it |
| Historical feature 016 artifacts | DRAFT maintenance evidence | Candidate contract/keeper source | Active authority or accepted interval |

## 5. Rejected Alternatives

- A general workflow engine, event sourcing, or a state per reasoning action.
- A separate planning model call, complete edit map, feasibility layer, or prepared first edit
  as unconditional stages.
- A mandatory named model or stronger coordinator.
- A calibration/learning/replay subsystem before the first useful maintenance run.
- Registered commands and command argument expansion in V0.
- Implementation-focus profiles and hooks in V0.
- A custom model transport, SDK, or provider credentials in ForkSync.
- Worktrees as the ordinary integration mechanism.
- Per-commit model analysis or trial migration.
- Adapting to the next reachable intermediate architecture by default.
- A universal test-output interpreter or another slice-specific evidence runner.
- Treating a model PASS, checked task, HTTP 204, or synthetic result as acceptance.
- Destructive historical replay on the active development checkout.
- Claiming an OS sandbox or remote route trust from local success.
- Treating deferred obligations as implemented, accepted, or waived failures.

## 6. Remaining Obligations

All unresolved items are runtime, Git, validation, or historical evidence obligations listed in
[plan.md](plan.md#9-unresolved-technical-obligations). They are not unresolved product decisions.
No unresolved item is represented as proven.
