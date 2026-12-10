# Quickstart: Directed Maintenance Validation Guide

Runnable proof scenarios for `specs/001-directed-maintenance`. Implementation
belongs to the following task phase; this guide defines how each scenario is
executed and what decisive outcome is required. Synthetic evidence and real
native evidence are always reported separately (FR-018).

## Prerequisites
- Python ≥ 3.15 (`pyproject.toml`), git ≥ 2.40. Standard library only.
- Run tests: `PYTHONPATH=src:. python3 -m unittest discover -s tests -v`
  (unittest; no pytest dependency).
- Retained-mechanism suites must stay green throughout:
  `tests.git.test_draft_engine`, `tests.unit.test_validation_recipe`,
  `tests.runtime.test_session_protocol`.

## A. Synthetic public-path scenarios (`tests/directed/`, fake native client)
Fixture: real git repo with U0/F0/E/T and a textual conflict
(`tests.support.git_fixture` pattern + `tests/support/directed_fixture.py`),
real `RepositoryLock`/SQLite/receipts, scripted fake native client whose
IMPLEMENT turn actually edits files and whose ACCEPT turn returns scripted
envelopes. A tiny fake Python recipe emits a fixture archive
(`receipt.json`/`commands.json` modeled on the retained OpenCode archive).

| # | Scenario | Decisive assertion |
|---|---|---|
| A1 | Happy path, conflicted draft | destination CAS F0→final, parent==E, tree==tested==reviewed; `accepted_state` updated; next init defaults to the new pair |
| A2 | Mechanical-only (`skip_implement:true`, clean draft) | full validation + final ACCEPT still run; promotion succeeds |
| A3 | Intermediate-purpose PASS | zero ref movement; gate blocker names purpose |
| A4 | Stale PASS after repair | old verdict cannot promote new commit |
| A5 | FINDINGS loop | findings verbatim in next IMPLEMENT dispatch + batch-state; findings retained; repair produces new shaped candidate, revalidated, re-reviewed |
| A6 | Plan-only / missing envelope IMPLEMENT | turn incomplete HOLD; no checkpoint promotion |
| A7 | Previous-turn ACCEPT text | rejected as current-turn result (port of `test_prior_turn_cannot_satisfy_current_request`) |
| A8 | Lost prompt ack (fake records message, raises) | resume reconciles same `prompt_message_id`; prompt count == 1 |
| A9 | Interrupt ack, writer still active | no checkpoint, no rollback, HOLD; after quiescence, partial work checkpointed |
| A10 | Unknown work at rollback | operator file preserved byte-exact; HOLD (port of `test_rollback_restores_attribution_and_holds_unknown_work`) |
| A11 | Crash after destination CAS (raise after CAS, before record) | restart completes only that promotion effect; ref moved exactly once |
| A12 | Ref observations old / intended / third | retry-without-claim / complete / HOLD-preserved (ports of the three M2 recovery cases) |
| A13 | Cumulative consumption | abandoned attempt + resume + model replacement keep counters; budget exhaustion = HOLD before dispatch |
| A14 | Validation green | complete exit 0 promotes (with all other gates) |
| A15 | Inherited red, complete | exit stays 1 in receipt/status; disposition (in reference + policy + ACCEPT-listed) permits promotion **without falsifying exit** |
| A16 | Candidate red, undispositioned | gate blocks; ACCEPT PASS cannot override |
| A17 | Zero-selection / lost exit / stale receipt / recipe drift | each blocks as *incomplete*, distinct from complete red |
| A18 | Protected-path edit by IMPLEMENT | checkpoint HOLD; protected bytes unchanged in product tree |

Expected: `python3 -m unittest tests.directed -v` → all pass; destination ref
moves only in A1/A2/A5/A15 cases.

## B. Live native probe (narrow compatibility gate)
Requires an operator `directed.json` naming the independent executable and
both role bindings (e.g. AA41 max). Run:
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
qualified F0/E reference receipts for the chosen pair, approved validation
policy for any inherited lanes, probe pass (B).
Run `directed init`, then `directed run`; on HOLD use `directed status` /
`directed resume`. Success = destination at the independently accepted
endpoint-parent commit after full-profile validation and fresh final ACCEPT,
with all turns/checkpoints/receipts/consumption recorded and no bespoke
operator scripts. A justified HOLD demonstrates safety but does **not**
satisfy SC-005. Record hands-on interventions (FR-018).
