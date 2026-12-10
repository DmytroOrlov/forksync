# Implementation Plan: Directed Fork Maintenance

**Branch**: `001-directed-maintenance` (setup-plan; working tree currently on `main`) | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md) | **Data model**: [data-model.md](data-model.md) | **Contracts**: [contracts/](contracts/cli.md) | **Quickstart**: [quickstart.md](quickstart.md)

**Input**: Feature specification from `/specs/001-directed-maintenance/spec.md`; product baseline `docs/v0.2-design.md`; product-transition reuse decision in `docs/v0.2-experiment/coordination.md` (§Product transition 2026-12-10). Reviewed source revision `bb9a35a33ad99617adbf589cffd92e6199f0e5aa` (verified: `src/` unchanged between that revision and HEAD).

## Summary

Deliver one complete v0.2 vertical slice — a new directed entry path that takes one operator-selected endpoint in one ordinary maintenance checkout from accepted pair (U0/F0) to a protected local destination advancement, through: frozen authority, explicit-base mechanical net-delta draft with retained conflict evidence, direct IMPLEMENT v3 / independent Alternative ACCEPT turns against the independent OpenCode runtime, attributable checkpoints, finding-driven correction without operator-authored assignments, controller-run full native validation of the exact shaped (single endpoint-parent) final candidate, a single mandatory promotion gate, and intent-before-effect recovery shared by run and resume. Legacy v0.1 orchestration (assignments, feasibility planner, three-role native profile, assignment store) stays in the tree for its retained tests but is outside the active workflow; no manufactured legacy records, no database migration, no product-code changes during planning. Concrete choices (native adapter without `NativeProfile`, probe gating, result envelopes, lane-level validation correlation, branch topology, per-repository state) are resolved in `research.md` (R1–R10) and `contracts/`; remaining live prerequisites are listed under *Contradictions & prerequisites*.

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
| II. Authoritative Owners and Protected Inputs | Operator freezes scope/baseline/endpoint/runtime/models/budgets/policy in `directed.json`; controller owns identity/state/checkpoints/ref CAS; IMPLEMENT owns engineering; independent ACCEPT owns semantics. Protected set = `.git/**`, agent-inputs dir, frozen knowledge copies, recipe path (candidate proposals to *project* knowledge paths are reviewable product changes; Contract delta blocks the gate). Metadata of the prepared validation invocation is hashed into frozen authority independently of `verify_validation`. |
| III. Durable, Attributable Effects | Actual `RepositoryLock` class + `GitRepository._require_lock` concrete-type/identity check; intent-before-effect with observed reconciliation for prompt/checkpoint/shape/validation/promotion/draft/destination effects; lost ack ≠ dispatched-and-lost vs absent ambiguity handled per-kind; interrupt ack never treated as quiescence (`observe_quiescence` required). |
| IV. Evidence Before Acceptance | Frozen recipe argv shared controller/agent; controller independently runs full profile on exact shaped final; real exits preserved; complete-nonzero ≠ incomplete; lane-level disposition accounting against frozen reference receipts + policy + ACCEPT listing; intermediate PASS cannot promote (purpose is a gate input). |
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
| `state.py` | `DirectedStore` (SQLite): batches, effects (single-pending enforcement), turns, checkpoints, validation receipts/dispositions, findings, accepted_state, amendments; immutable receipt write/read/hash-verify helpers. No Git/native knowledge. |
| `instructions/implement-v3.md`, `instructions/accept-alternative.md` | Byte-exact packaged instruction bodies (sha256 in contracts/config.md; test asserts hashes). |
| `results.py` | Dispatch-text assembly, `batch-state.json`/`history.json` generation, IMPLEMENT/ACCEPT envelope parsing + mechanical checks (contracts/operation-results.md). No semantics. |
| `native.py` | `DirectedNativeRuntime`: `prepare_directed_environment`, server start/stop via `NativeProcess`, `wait_for_model` for both bindings, session create/verify (`session_identity`), mini-dispatch (admission quiescence → `client.prompt` → ack check → `PromptDispatch`), chunked `observe_turn`, `interrupt_and_reconcile`, `export_session`, and `probe_runtime`. The *only* directed consumer of `NativeHTTPClient`. |
| `gitsteps.py` | Directed Git sequencing over existing `GitRepository` ops: init/destination, draft retention, turn checkpoint, shaping (`create_provisional_commit`+adopt), safe restore to anchor with turn-path allowlist. Protected/unsafe checks live here. |
| `validation.py` | `run_full_profile` (direct child, file-backed streams, real exit, workspace before/after), archive extraction + cross-checks, disposition validity. Uses `prepare_validation/verify_validation`. |
| `controller.py` | `init_batch`, `drive_batch` (run==resume core loop), pending-effect reconciliation per kind, `evaluate_promotion_gate` (single gate), promotion CAS + accepted-pair completion, status assembly, interrupt-event handling, SIGUSR1/SIGINT cooperation. |
| `cli.py` | Directed command handlers (`probe/init/run/resume/status/interrupt`) → payloads/exit codes; thin, no logic. |

**Modified existing files (minimal, additive where possible):**

| File | Change |
|---|---|
| `src/forksync/git_engine.py` | Extract `inspect_workspace_changes`/`stage_workspace_changes` (R6, minus scope check); `inspect_assignment`/`stage_assignment` delegate + re-apply scope. No signature/behavior change for legacy callers. |
| `src/forksync/cli.py` | Additive `directed` subparser registration delegating to `directed.cli`. Legacy parser/commands untouched. |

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
1. Lock → load+verify frozen authority (hash) → open repo → reconcile pending effect if any (per-kind, data-model.md) → verify executable+config identity (probe receipt required before first *real* dispatch; config-hash change ⇒ re-probe) → verify protected inputs (knowledge copies, recipe bytes, prepared-metadata hash, instruction hashes).
2. `init` (once): destination ensure-at-F0 effect → `verify_endpoint_interval` → `prepare_draft` (explicit `accepted_upstream` merge-base preserved) → provisional commit (parent E) → retentions → `activate_integration_branch(work_branch)` → snapshot knowledge@F0 + `prepare_validation`@F0 into controller inputs.
3. IMPLEMENT turn (unless frozen `skip_implement`): write protected agent inputs (`batch-state.json`, knowledge copies, `n.py`, reports/, history) → prompt effect (`prepare_prompt_intent`) → dispatch (R1/R4) → chunked observe → envelope parse → quiescence+protected check → checkpoint if changes (R6; unchanged+ready ⇒ proceed from anchor; unchanged+continue ⇒ no-progress HOLD) → next.
4. Shape: `create_provisional_commit(tree)` (parent E) → retain → adopt into work branch → final candidate.
5. Controller full validation on final candidate → receipt+extraction (or incomplete HOLD).
6. ACCEPT final (fresh session first time; targeted `final_followup` may reuse the ACCEPT session after repair): envelope → gate.
7. Gate pass ⇒ promotion effect (persist intent incl. gate digest) → `update_ref_cas(destination, final, expected_old=F0)` → observe → complete effect + `accepted_state(E, final, knowledge hashes of final tree)` → switch checkout to destination (recorded, best-effort after completion; failure = status note, not un-acceptance).
   Findings ⇒ retain verbatim, mark addressed only by a repair turn ⇒ loop to 3 (budget-checked). HOLD/incomplete ⇒ batch `hold` with blocker+next_action; resume re-enters at 1.

Gate (`evaluate_promotion_gate`, the *only* promotion authorization; recovery
reuses it for any new CAS, never for completing an already-performed one):
exact final purpose + fresh ACCEPT identity (≠ IMPLEMENT sessions) + candidate
commit/tree/parent + frozen authority untouched + Contract-hash unchanged +
complete validation with every failure validly dispositioned + no open
blocking findings + writer quiescent + destination still at expected tip +
probe/executable/config identities current. Intermediate/stale PASS,
missing/undispositioned evidence, or protected drift ⇒ blocker code, zero ref movement.

### Recovery rules (shared by run/resume)
Lost ack: reconcile by prompt id/metadata in session history; found ⇒ observe
that turn; provably absent+quiescent ⇒ `abandoned_not_dispatched` (new intents
only with a new message id); ambiguous ⇒ HOLD. Interrupt ack with live/unknown
writer ⇒ no replay/rollback. Crash-after-CAS ⇒ complete exact effect (A11).
Third ref identity ⇒ HOLD preserved. Unknown workspace work ⇒ preserved,
blocks restore/checkpoint/promotion (A10). Consumption never resets (A13).

### Contradictions & prerequisites (precise; none reopen product decisions)
1. **Legacy native profile vs directed runtime** — `NativeProfile` demands 3 roles + loopback provider + reconstructed settings; incompatible by design. Resolution: R1/R3 adapter + explicit operator config. *Prerequisite for real runs:* operator supplies `config_dir`+`config_files` (+`auth_file` if needed) such that the imported executable resolves and can call both bindings — established by the probe, not assumed.
2. **Permission model vs validation** — legacy rules deny shell; directed requires it. Resolution: R4 (bash allow; mechanical gates authoritative; probe verifies action semantics/echo).
3. **Legacy validation defaults vs spec** — 600s cap / 64 KiB cap / all-zero rule conflict with FR-010–012. Resolution: new directed runner; legacy untouched.
4. **Legacy promotion predicate** — `_evidence_blockers` cannot distinguish intermediate/final. Resolution: new single gate (R9); legacy store unused by directed path.
5. **Prompt bodies lack a result schema** — resolution: controller envelope footer (R5); body hashes frozen. Risk accepted & fail-closed: models ignoring the footer produce *incomplete*, detected deterministically.
6. **Recipe archive schema** — extractor spec grounded in the retained fork-comparison archive (fields enumerated in R7). *Prerequisite:* the next real run's `n.py` must emit the same `receipt.json`/`commands.json` fields; extractor fail-closed otherwise (incomplete, never inferred).
7. **Real-pair qualification** — OpenCode F0 baseline is not fully qualified and F04 remains open (coordination); controller development/synthetic tests do not depend on making upstream green (FR-011). *Prerequisite for SC-005 only:* operator-qualified F0/E reference receipts + policy for the chosen pair.
8. **Destination branch** must be at F0 or creatable by the recorded init effect; existing branch at any other commit = init HOLD (operator action).
9. Setup-plan reports branch `001-directed-maintenance`; the working tree is on `main` and `spec.md` says `main`. Planning made no branch/history changes; implementation should use the existing feature dir without renaming history.

## Constitution Check (post-design re-evaluation)
Same table as above, re-verified against `research.md`/`data-model.md`/`contracts/`:
design adds no roles, routing, DSL, or bypass paths; the single gate is shared
by normal and recovery mutation; protected-operation bypass is structurally
impossible (`controller.py` is the only `update_ref_cas(destination)` caller
and it is gate+intent guarded). **Result: PASS, no justified violations.**

## Complexity Tracking
No violations to justify. Deliberately avoided: generic validation DSL,
second test runner, universal transaction engine, speculative packaging/routing
interfaces, legacy-record manufacturing.
