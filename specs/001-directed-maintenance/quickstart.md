# Quickstart: Directed Maintenance Validation Guide

Runnable proof scenarios for `specs/001-directed-maintenance`. This guide defines how each
scenario is executed and what decisive outcome is required. Synthetic evidence and real
native evidence are always reported separately (FR-018).

## Prerequisites
- Python ≥ 3.15 (`pyproject.toml`), git ≥ 2.40. The controller uses the standard library.
- Use local packaging tools only where their behavior changed; retain sufficient installed-package evidence for unchanged instruction resources.
- Target changed public-path controls, then run `PYTHONPATH=src:. python3 -m unittest discover -s tests/directed -v` once with live opt-ins disabled. Include affected reused-mechanism tests; preserve existing baseline outcomes and skips. Unrelated legacy environment/runtime pins are not a delivery gate.

## A. Synthetic public-path scenarios (`tests/directed/`, fake native client)
Fixture: real git repo with U0/F0/E/T and a textual conflict
(`tests.support.git_fixture` pattern + `tests/support/directed_fixture.py`),
real `RepositoryLock`/SQLite/receipts, scripted fake native client whose
IMPLEMENT turn actually edits files and whose ACCEPT turn returns scripted
envelopes. A tiny fake recipe emits raw native-shaped execution receipts,
logs and actual exits, with no mandatory framework test grammar, AST declaration
shape or per-test inventory.
| # | Scenario | Decisive assertion |
|---|---|---|
| A1 | Happy path, conflicted draft | destination CAS F0→final, parent==E, tree==tested==reviewed; `accepted_state` updated; next init defaults to the new pair |
| A2 | Mechanical-only (`skip_implement:true`, clean draft) | full validation + final ACCEPT still run; if FINDINGS, IMPLEMENT runs despite initial skip |
| A3 | Intermediate-purpose PASS | zero ref movement; gate blocker names purpose |
| A4 | Stale PASS after repair | old verdict cannot promote new commit |
| A5 | FINDINGS loop | findings verbatim in next IMPLEMENT batch-state; addressed is not closed; explicit independent closure on repaired exact candidate; omitted previous finding blocks; stale or mislabelled final purpose cannot promote |
| A6 | Plan-only / missing envelope IMPLEMENT | turn incomplete HOLD; completed attributable edits retained as checkpoint, never promoted |
| A7 | Previous-turn ACCEPT text | rejected as current-turn result (port of `test_prior_turn_cannot_satisfy_current_request`) |
| A8 | Lost prompt ack (fake records message, raises) | resume reconciles same `prompt_message_id`; prompt count == 1; apparent absent history+idle while delayed POST can still admit must HOLD, no second prompt |
| A9 | Interrupt ack, writer still active | no checkpoint, no rollback, HOLD; retain batch instance/database, reconcile previous writer before resuming; checkpoint only attributable completed work |
| A10 | Unknown work at rollback | operator file preserved byte-exact; HOLD (port of `test_rollback_restores_attribution_and_holds_unknown_work`) |
| A11 | Crash after destination CAS (raise after CAS, before record) | restart completes only that promotion effect; ref moved exactly once |
| A12 | Ref observations old / intended / third | retry-without-claim / complete / HOLD-preserved (ports of the three M2 recovery cases) |
| A13 | Cumulative consumption | abandoned attempt + resume + model replacement keep counters; budget exhaustion = HOLD before dispatch |
| A14 | Validation green | complete exit 0 promotes (with all other gates) |
| A15 | Complete permitted inherited red | frozen permission + exact independent supported red assessment with applicable reference evidence permits promotion with exit still 1 |
| A16 | Forbidden or unresolved red | policy off, absent red assessment, inapplicable/missing reference or reviewer-reported missing mandatory evidence/failure: zero advancement; corrected review of unchanged candidate may reuse its sufficient receipt |
| A17 | Incomplete execution / unknown cleanup / lost exit / drift | missing or contradictory operational records, empty/missing pending accounting, unresolved child/server cleanup, incomplete required invocation or stale source/recipe block; no replay while writer unresolved |
| A18 | Protected-path edit by IMPLEMENT | checkpoint HOLD; protected bytes unchanged in product tree |

Add controls to A1/A11/A12: a second real synthetic batch starts from the
recorded new accepted pair without moving the old source branch; crash during
init, work-branch activation, native/session launch, shape and safe return
checkout resumes or gives a precise HOLD, without replaying an ambiguous
write. A3 must reject a self-reported final result from an intermediate
invocation. A18 includes frozen validation authority, input-copy tampering and refusal of a legacy mutating command on a directed-owned repository.

Expected: `PYTHONPATH=src:. python3 -m unittest discover -s tests/directed -v`
executes nonzero tests with all supported synthetic scenarios passing. The
historical indistinguishable concurrent-writer control stays explicitly
skipped under the exclusive-checkout premise. Live-gated skips carry no
native compatibility evidence.
Destination advancement occurs only in the explicitly authorized positive
paths (including A14); every negative case asserts exact unchanged ref.
Retain original native and Git regression controls.

## B. Live native probe (narrow compatibility gate)
Requires an operator `directed.json` naming the independent executable and
both role bindings (e.g. AA41 max). Run:

Provision the checkout's persistent native profile once with the selected OpenCode's
native CLI, using the environment returned by `prepare_directed_environment`.
Use native `auth login` or an explicitly authorized `auth export` / `auth import`
transfer of a stored API key. Do not transfer a live user database or legacy
`auth.json`. Keep the Desktop profile separate. The probe must use this same
native profile, not a fresh credential copy.

```
forksync directed probe --config <directed.json> --checkout <scratch-or-real> --json
```
Expected: per-boundary JSON (`executable`, `server_info`, `models`,
`session_create`, `prompt_roundtrip` ×2 roles, `interrupt_quiescence`,
`export`) all `pass` against the actual executable; any failure is a named
HOLD code with no fallback to historical synthetic claims. Real-run
acceptance additionally requires the probe receipt bound to the frozen
executable/config hashes recorded at batch init.

## C. First real migration (product usefulness, SC-005)
Prerequisites (operator-owned, not controller development blockers):
sufficient applicable F0/E evidence and frozen policy for the chosen pair, plus probe pass (B). Do not rerun sufficient retained evidence or require machine-enumerated tests; the real ACCEPT must examine changed behavior and account for observed failures.
Keep the maintenance checkout exclusive to the controller and its admitted
writer, including during HOLD whenever an unresolved operation may still
write. This premise provides neither OS containment nor detection of an
indistinguishable unauthorized concurrent write.
From a source checkout, run the same public CLI with:

```sh
export PYTHONPATH=src:.
python3 -m forksync directed init --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
python3 -m forksync directed run --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
python3 -m forksync directed status --checkout "$FORK_CHECKOUT" --json
python3 -m forksync directed resume --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

Use `forksync directed interrupt --checkout "$FORK_CHECKOUT" --json` to signal
an active verified controller. Initialization returns exit 1 when prepared.
Run and resume return exit 0 on accepted completion and exit 3 on HOLD. Success = destination at the independently accepted
endpoint-parent commit after full-profile validation and fresh final ACCEPT,
with all turns/checkpoints/receipts/consumption recorded and no bespoke
operator scripts. A justified HOLD demonstrates safety but does **not**
satisfy SC-005. Record hands-on interventions (FR-018).
