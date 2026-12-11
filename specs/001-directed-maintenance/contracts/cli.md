# Contract: Directed CLI (public entry points)

One new public path, additive to the existing `forksync` CLI. Legacy commands
are not part of the directed workflow. Under the same canonical lock, legacy
mutating entry points refuse a directed-owned repository (durable directed
state exists); read-only legacy commands remain available. Do not import the
old database or provide another route to directed ref mutation. Preserve
legacy behavior for other repositories.

## Commands

| Command | Effect |
|---|---|
| `forksync directed probe --config <directed.json> --checkout <path> [--json]` | Verify executable, start the independent runtime against a scratch repo, check both role bindings (models, session create/readback, one minimal prompt per role, interrupt→quiescence, export). Uses the persistent checkout-owned OpenCode profile. Reconciles a prior probe or batch runtime before reuse; unresolved effects HOLD. Retains each attempt’s private diagnostics, including available native exports, prompts and logs, even on failure. The native database remains local in the profile. Reports the retained location. Only a successful probe writes the qualification receipt. No maintained-checkout mutation, no destination movement. |
| `forksync directed init --config <directed.json> --checkout <path> [--json]` | Acquire `RepositoryLock`, validate config+identities+ancestry (`verify_endpoint_interval`), freeze authority, snapshot knowledge at F0, `prepare_validation` at F0, create/verify destination at F0, run `prepare_draft`+provisional+retentions, activate work branch. No model dispatch. Refuses a new batch if a non-terminal batch exists; resume can finish interrupted init. Use the recorded accepted pair for later batches. Validate all identities and material prerequisites before mutating refs. |
| `forksync directed run --config <directed.json> --checkout <path> [--json]` | Drive the batch loop (reconcile pending effect first): IMPLEMENT → checkpoint → shape → full validation → ACCEPT → (findings→IMPLEMENT loop \| promotion). Stops at `accepted`, `hold`, or budget exhaustion. |
| `forksync directed resume --config <directed.json> --checkout <path> [--run-id <id>] [--replace-model implement=<provider/id#variant>] [--replace-model accept=...] [--json]` | Same code path as `run` after reconciling the pending effect. Config must match frozen authority except explicit model replacement, which is recorded as an amendment and creates a fresh session for that role. |
| `forksync directed status --checkout <path> [--json]` | Read-only action report: batch, accepted pair, endpoint/target, destination tip vs expected, current checkpoint, final candidate, pending effect, open findings count, last validation summary (complete-nonzero vs incomplete distinguished), consumption, blocker/next action. If the lock is held by another process, reports the recorded owner without acquiring. |
| `forksync directed interrupt --checkout <path> [--json]` | Signal only the verified lock owner (process start + uid re-checked, as in legacy `interrupt`). Never mutates state itself; the running controller reconciles. |

`run` and `resume` share one implementation (`drive_batch`); `resume` is not a
separate recovery-only path, satisfying FR-015's single-gate requirement.

## Exit codes (reusing `cli.py` constants)
`0` accepted/command succeeded · `1` partial (init/probe completed without
acceptance) · `2` failed · `3` hold (gate block, budget, reconciliation needed;
payload carries `blocker` + `next_action`) · `4` invalid input · `5` security
violation · `6` fatal. Every command emits one JSON object with `--json`
(statuses `accepted|hold|failed|security_failure|partial|signalled`), otherwise
a one-line summary. Return actionable errors; unexpected failures retain private diagnostics. Exit 0 means command succeeded, not necessarily a migration accepted (status/probe/init distinguish their actual outcomes).

## Status payload (minimum keys)
`batch_id, status, accepted_upstream, accepted_fork, endpoint,
ultimate_target, destination_branch, destination_tip, destination_expected,
work_branch, current_checkpoint{commit,tree}, final_candidate{commit,tree,parent}|null,
pending_effect{kind,effect_id}|null, open_findings, last_validation{receipt_id,
candidate_commit, exit_code, execution_complete, writers_reconciled, raw_receipt_ref}|null,
consumption{turns, validation_runs, active_seconds}, blocker|null, next_action`.
