# Implementation Plan: Directed Fork Maintenance

**Branch**: `main` (active feature directory `001-directed-maintenance`) | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md) | **Data model**: [data-model.md](data-model.md) | **Contracts**: [contracts/](contracts/cli.md) | **Quickstart**: [quickstart.md](quickstart.md)

**Input**: Feature specification from `/specs/001-directed-maintenance/spec.md`; product baseline `docs/v0.2-design.md`; product-transition reuse decision in `docs/v0.2-experiment/coordination.md` (§Product transition 2026-12-10). Reviewed source revision `bb9a35a33ad99617adbf589cffd92e6199f0e5aa` (verified: `src/` unchanged between that revision and HEAD).

## Summary

Deliver one complete v0.2 vertical slice — a new directed entry path that takes one operator-selected endpoint in one ordinary maintenance checkout from accepted pair (U0/F0) to a protected local destination advancement, through: frozen authority, explicit-base mechanical net-delta draft with retained conflict evidence, direct IMPLEMENT v3 / independent Alternative ACCEPT turns against the independent OpenCode runtime, attributable checkpoints, finding-driven correction without operator-authored assignments, controller-run full native validation of the exact shaped (single endpoint-parent) final candidate, a single mandatory promotion gate, and intent-before-effect recovery shared by run and resume. Legacy v0.1 orchestration (assignments, feasibility planner, three-role native profile, assignment store) stays in the tree for its retained tests but is outside the active workflow; no manufactured legacy records, no database migration, no product-code changes during planning. Concrete choices (native adapter without `NativeProfile`, probe gating, result envelopes, exact observation-level validation correlation, branch topology, per-repository state) are resolved in `research.md` (R1–R10) and `contracts/`; remaining live prerequisites are listed under *Contradictions & prerequisites*.

## Technical Context

- **Language/Version**: Python ≥3.15 (`pyproject.toml` requires-python; dev env 3.15.2). Standard library only (`dependencies = []`); no new dependencies.
- **Primary Dependencies**: Existing modules only — `git_engine.GitRepository`, `store.RepositoryLock`, `runtime.native.NativeHTTPClient/NativeProcess/verify_executable`, `runtime.session` attribution core, `validation_recipe.prepare_validation/verify_validation`, `selected_endpoint.verify_endpoint_interval`, `outcomes` error types, `project_inputs.Limits`.
- **Storage**: New compact per-repository SQLite (stdlib `sqlite3`, WAL) at `<git-common-dir>/forksync-directed/state.db`; retained Git refs under `refs/forksync/retained/` (existing namespace); immutable write-once receipt files (`receipts/<batch>/<sha256>.*`). Frozen controller originals under `forksync-directed/inputs/<batch>/`; agent-visible inputs at the configured ignored in-checkout relpath.
- **Testing**: stdlib `unittest` (`PYTHONPATH=src:. python3 -m unittest discover -s tests -v`; pytest is not installed/required). Deterministic public-path tests with a scripted fake native client + fixture recipe; live compatibility is a separate operator-run probe, never inferred from synthetic tests.
- **Target Platform**: macOS operator workstation (native macOS OpenCode profile per coordination record); ordinary single checkout, no linked worktrees (`inspect_repository_layout` rejects them).
- **Project Type**: CLI (`forksync` console entry → additive `directed` subcommands).
- **Constraints**: One repository lock, ≤1 pending effect; intent before every protected external effect; recovery and normal paths share the promotion gate; preserve real validation exits; no OS-containment claims; no remote publication.
- **Scale/Scope**: One repo, one batch, one checkout, one endpoint-parent final commit per slice. Deferred explicitly: functional multi-commit packaging, automatic routing/endpoint selection, multi-batch autonomy, dashboards, extra reviewers.

## Constitution Check

*Gate result before Phase 0: **PASS** — no violations; no complexity justification required. Re-checked after Phase 1 (bottom of section): unchanged.*

| Principle | Design compliance |
|---|---|
| I. Working Product, Proportionate Engineering | Single coherent vertical slice; reuses proven Git/lock/recipe/attribution mechanisms at their actual contracts; new code only where interfaces provably do not fit (native profile boundary, promotion predicate, validation defaults). No assignments/feasibility/three-role resurrection, no routing/DSL/speculative layers. |
| II. Authoritative Owners and Protected Inputs | Operator freezes scope/baseline/endpoint/runtime/models/budgets/policy in `directed.json`; controller owns identity/state/checkpoints/ref CAS; IMPLEMENT owns engineering; independent ACCEPT owns semantics. Protected set = `.git/**`, agent-inputs dir, frozen knowledge/validation authority and recipe path (candidate proposals to *project* knowledge paths are reviewable product changes; Contract delta blocks the gate). Metadata of the prepared validation invocation is hashed into frozen authority independently of `verify_validation`. |
| III. Durable, Attributable Effects | Actual `RepositoryLock` class + `GitRepository._require_lock` concrete-type/identity check; intent-before-effect with observed reconciliation for prompt/checkpoint/shape/validation/promotion/draft/destination effects; lost ack ≠ dispatched-and-lost vs absent ambiguity handled per-kind; interrupt ack never treated as quiescence (`observe_quiescence` required). |
| IV. Evidence Before Acceptance | Frozen recipe argv shared controller/agent; controller independently runs full profile on exact shaped final; real exits preserved; complete-nonzero ≠ incomplete; per-observation accounting against frozen executed reference observations + operator policy + exact ACCEPT dispositions; intermediate PASS cannot promote (purpose is a gate input). |
| V. Exact Final Result and Safe Continuation | Promotion = CAS `destination: F0 → final` only after the single gate, with exact before/after identities persisted; one endpoint-parent final commit; accepted pair + knowledge hashes reconciled only on completed effect; cumulative consumption across retries/resets/model replacement; local-only advancement. |

Development gates: tests exercise the actual public directed path incl.
negative/restart cases; decisive pre-existing assertions retained for reused
mechanisms and ported for replaced harnesses (quickstart §A).

## Project Structure

### Documentation (this feature)
```text
specs/001-directed-maintenance/
├── spec.md            # requirements (existing)
├── plan.md            # this file
├── research.md        # Phase 0 decisions R1–R10
├── data-model.md      # minimal durable state + invariants
├── quickstart.md      # executable acceptance scenarios A1–A18, probe, first real run
├── contracts/
│   ├── cli.md             # public entry points, exit codes, status payload
│   ├── config.md          # directed.json schema + validation rules
│   ├── operation-results.md  # dispatch composition, batch-state, result envelopes
│   └── validation-receipt.md # controller run, archive extraction, dispositions
└── tasks.md           # Phase 2 (not created by planning)
```

### Source Code (repository root) — concrete file map

**New package `src/forksync/directed/`** (exact responsibilities; no anticipatory interfaces):

| File | Responsibility (owns) |
|---|---|
| `__init__.py` | Public surface re-exports (`DirectedConfig`, `drive_batch`, `directed_status`, errors). |
| `config.py` | `DirectedConfig` load/validate (unknown-field rejection), canonical frozen form + sha256. Consumes `Limits`. Nothing else validates config. |
| `state.py` | `DirectedStore` (SQLite): batch/next operation, runtime instance identity, pending effect, turns, checkpoints, validation observations/dispositions, findings, accepted pair, amendments; immutable receipt helpers. No Git/native knowledge. |
| `instructions/implement-v3.md`, `instructions/accept-alternative.md` | Byte-exact packaged instruction bodies (sha256 in contracts/config.md; test asserts hashes). |
| `results.py` | Dispatch-text assembly, `batch-state.json`/`history.json` generation, IMPLEMENT/ACCEPT envelope parsing + mechanical checks (contracts/operation-results.md). No semantics. |
| `native.py` | `DirectedNativeRuntime`: `prepare_directed_environment`, server start/stop via `NativeProcess`, `wait_for_model` for both bindings, session create/verify (`session_identity`), mini-dispatch (admission quiescence → `client.prompt` → ack check → `PromptDispatch`), chunked `observe_turn`, `interrupt_and_reconcile`, `export_session`, and `probe_runtime`. The *only* directed consumer of `NativeHTTPClient`. |
| `gitsteps.py` | Directed Git sequencing over existing `GitRepository` ops: init/destination, draft retention, turn checkpoint, shaping (`create_provisional_commit`+adopt), safe restore to anchor with turn-path allowlist. Protected/unsafe checks live here. |
| `validation.py` | `run_full_profile` (direct child, file-backed streams, real exit, workspace before/after), native receipt and exact observation inventory cross-checks, disposition validity. Uses `prepare_validation/verify_validation`; no semantic parsing or aggregate-lane waiver. |
| `controller.py` | `init_batch`, `drive_batch` (run==resume core loop), pending-effect reconciliation per kind, `evaluate_promotion_gate` (single gate), promotion CAS + accepted-pair completion, status assembly, interrupt-event handling, SIGUSR1/SIGINT cooperation. |
| `cli.py` | Directed command handlers (`probe/init/run/resume/status/interrupt`) → payloads/exit codes; thin, no logic. |

**Modified existing files (minimal, additive where possible):**

| File | Change |
|---|---|
| `src/forksync/git_engine.py` | Extract `inspect_workspace_changes`/`stage_workspace_changes` (R6, minus scope check); `inspect_assignment`/`stage_assignment` delegate + re-apply scope. No signature/behavior change for legacy callers. |
| `src/forksync/cli.py` | Additive `directed` subparser registration; legacy mutating entry points refuse a directed-owned repository under the canonical lock. Legacy behavior elsewhere stays unchanged. |
| `pyproject.toml` | Package the exact default instruction resources; test that an installed package can read them. |

**Reused unchanged** (verified at `bb9a35a`): `store.RepositoryLock` (+`GitRepository._require_lock`); `git_engine` `prepare_draft`, `create_provisional_commit`, `retain_draft_objects`, `retain_stage_objects`, `retain_provisional`, `retain_candidate`, `observe`, `commit_details`, `update_ref_cas` (plus `verify_admission`, `activate_integration_branch`, `adopt_candidate_commit`, `rollback_to_anchor`, `OperationAuthority`, `DraftResult.as_evidence`); `selected_endpoint.verify_endpoint_interval`; `runtime.native.verify_executable/NativeHTTPClient/NativeProcess/observe_process`; `runtime.session.prepare_prompt_intent/observe_turn/observe_quiescence/interrupt_and_reconcile/export_session/session_identity`; `validation_recipe.prepare_validation/verify_validation`; `outcomes.*`; `candidate_validation` workspace-check/direct-child pattern (conceptually; directed runner in `validation.py` with operator timeout + uncapped file evidence).

**Explicitly not reused by the directed path** (left intact for legacy tests): `store.Store` schema + `_evidence_blockers`/`_promotion_blockers`, `maintenance.py`, `assignment_plan.py`, `review.py` legacy schema, `runtime.authority.NativeProfile/AuthorizedRole/canonical_permissions/prepare_native_environment/trusted_config_document`, `runtime.session.dispatch_prompt/prompt_and_observe/create_session` legacy wrappers, `candidate_validation.validate_candidate` defaults (600s cap, 64 KiB cap, all-zero acceptance).

**Tests**: `tests/support/directed_fixture.py` (repo builder + scripted fake native client + fixture recipe/archive builder); `tests/directed/test_end_to_end.py`, `test_recovery.py`, `test_validation_gate.py`, `test_native_probe.py` (live-gated, skipped without operator env). Retained: `tests/git/test_draft_engine.py`, `tests/unit/test_validation_recipe.py`, `tests/runtime/test_session_protocol.py`, assignment/session legacy suites covering the `git_engine` refactor & reused attribution core.

**Structure Decision**: Flat legacy package stays; one new `directed` package
holds the whole slice. Injection seam for tests is a single factory callable
in `controller.drive_batch(..., native_factory=...)` returning a context
manager exposing `.client` + role bindings — production factory starts
`NativeProcess`; tests inject the fake. No other new abstractions.

## Design

### Flow (single loop, `controller.drive_batch`)
1. Lock, verify exact repository, recorded batch authority, pending effect and
   current workspace; reconcile the recorded next operation before any new
   dispatch or mutation. Resume must finish an interrupted init as well as
   later stages. Verify controller originals and agent-visible copies before
   and after execution, and before acceptance/promotion.
2. Init: validate all starting identities/ancestry, authority, approved scope
   and reference evidence; no unaccounted legacy writer or pending external effect. Freeze project knowledge/validation authority,
   actual recipe metadata and instructions from F0. Ensure the destination at
   F0 by recorded CAS if absent, prepare/retain draft and provisional commit,
   record/activate work branch. The starting source branch remains untouched.
3. Verify/probe actual independent runtime and role bindings before real
   dispatch. Persist batch-owned instance/database and launch/session intent.
   Prepare protected input copies and exact current prompt intent before POST;
   observe actual current turn and quiescence under the single deadline.
   Checkpoint all completed attributable unprotected changes, including
   incomplete operation results; never attribute arbitrary dirty paths.
   Readiness goes to shaping; justified continuation goes to IMPLEMENT; HOLD
   preserves the checkpoint. Skip the first IMPLEMENT only for an explicitly
   requested clean draft, never after FINDINGS.
4. Shape one endpoint-parent commit with the adaptation tree and approved
   knowledge updates. Record exact identities before adopting; retain history.
5. Run full frozen profile on that exact candidate; retain complete raw
   evidence and observation inventory. Incomplete validation blocks acceptance.
6. Fresh final ACCEPT (targeted final follow-up may retain independent review
   context) with exact purpose/scope, candidate, authority, evidence references
   and outstanding findings. Explicitly close old findings; new actionable
   findings go verbatim to IMPLEMENT; plan-only, contradictory, stale or
   missing result is incomplete. Keep knowledge proposals pending if not in
   the final reviewed tree. Preserve all rejected candidates and receipts.
7. Single final promotion gate; persist CAS intent, perform and observe CAS,
   atomically reconcile accepted pair and verified knowledge. Record safe
   return to destination separately; no unrecorded checkout mutation. Next
   batch starts from recorded E/final; old source branch need not move.

Gate (`evaluate_promotion_gate`, the only authorization for a new destination
CAS): exact controller-dispatched final purpose/scope and actual independent
review turn, candidate commit/tree/parent, evidence manifest and frozen
inputs/runtime/qualification/policy; Contract and validation authority
unchanged, full required profile complete, every failed selected observation
accounted for with an applicable policy-permitted disposition, no unresolved
coverage/cleanup/authority gaps, explicit independent closure of blocking
findings, actual writer quiescence and expected destination tip. A different
tree or material evidence change invalidates affected review. Normal and
recovery CAS use the same gate; completion of a previously performed CAS
reconciles only that exact recorded effect.

### Recovery rules (shared by run/resume)
Recover from the durable next operation and one pending external effect,
including init, native launch/session creation, checkpoint/shape, validation
and return checkout. Observe actual retained identities before a dependent
write. Retain the batch-owned native instance/session database. A lost POST
is not known unaccepted from absence in one history read plus idle; recover
exact durable turn or positive non-admission, otherwise HOLD. Reattach only
to a verified owned runtime; a fresh instance cannot prove old-writer
quiescence. Verify all relevant writers and unresolved native/validation
children before checkpoint, restore or promotion. Restore only attributed
work; unknown changes/effects remain preserved. Ref old/intended/third and
crash-after-CAS outcomes follow the data-model contract. Consumption and
prior evidence never reset.

### Contradictions & prerequisites (precise; none reopen product decisions)
1. **Legacy native profile vs directed runtime** — `NativeProfile` demands 3 roles + loopback provider + reconstructed settings; incompatible by design. Resolution: R1/R3 adapter + explicit operator config. *Prerequisite for real runs:* operator supplies `config_dir`+`config_files` (+`auth_file` if needed) such that the imported executable resolves and can call both bindings — established by the probe, not assumed.
2. **Permission model vs validation** — legacy rules deny shell; directed requires it. Resolution: R4 (bash allow; mechanical gates authoritative; probe verifies action semantics/echo).
3. **Legacy validation defaults vs spec** — 600s cap / 64 KiB cap / all-zero rule conflict with FR-010–012. Resolution: new directed runner; legacy untouched.
4. **Legacy promotion predicate** — `_evidence_blockers` cannot distinguish intermediate/final. Resolution: new single gate (R9); legacy store unused by directed path.
5. **Prompt bodies lack a result schema** — resolution: controller envelope footer (R5); exact body hashes frozen, full dispatch is a new effective prompt version. Models ignoring the footer produce incomplete results; preserve attributable work and do not accept.
6. **Recipe archive schema** — current OpenCode commands are aggregate lane records, not exact failure accounting. R7 and the validation contract require a compact project-produced observation inventory. Implement controller against that factual interface; verify the OpenCode extraction offline on retained archives and qualify the approved recipe before real migration. Do not alter the frozen recipe in a batch.
7. **Real-pair qualification** — OpenCode F0 baseline is not fully qualified and F04 remains open (coordination); controller development/synthetic tests do not depend on making upstream green (FR-011). *Prerequisite for SC-005 only:* operator-qualified F0/E reference receipts + policy for the chosen pair.
8. **Destination branch** must be at F0 or creatable by the recorded init effect; existing branch at any other commit = init HOLD (operator action).
9. The working tree is on `main`; use the existing active feature directory without renaming history. Setup-plan's feature name is not authority to switch Git branches.

## Constitution Check (post-design re-evaluation)
Same table as above, re-verified against `research.md`/`data-model.md`/`contracts/`:
design adds no roles, routing, DSL, or bypass paths; the single gate is shared
by normal and recovery mutation; the design requires one gate- and intent-guarded destination CAS path. Actual bypass resistance, writer reconciliation and exact observation accounting remain implementation acceptance obligations, not proven by a plan. **Design ready for task generation; implementation evidence pending.**

## Complexity Tracking
No violations to justify. Deliberately avoided: generic validation DSL,
second test runner, universal transaction engine, speculative packaging/routing
interfaces, legacy-record manufacturing.
