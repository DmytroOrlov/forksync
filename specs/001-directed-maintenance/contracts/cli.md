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
| `forksync directed probe --config <directed.json> --checkout <path> [--json]` | Optional native diagnostics against a scratch repo, using the selected native profile and an owned temporary runtime. Reconcile earlier probe/batch writers before reuse; unresolved effects HOLD. Retain each attempt’s private diagnostics and actual shutdown evidence. A diagnostic PASS is not an init, dispatch, resume, model replacement or promotion prerequisite. No maintained-checkout mutation, no destination movement. |
| `forksync directed init --config <directed.json> --checkout <path> [--json]` | Acquire `RepositoryLock`, validate config+identities+ancestry (`verify_endpoint_interval`), freeze authority, snapshot knowledge at F0, `prepare_validation` at F0, create/verify destination at F0, run `prepare_draft`+provisional+retentions, activate work branch. No model dispatch. Refuses a new batch if a non-terminal batch exists; after accepted completion or explicit safe retirement, use the verified starting pair. Resume can finish interrupted init. Validate all identities and material prerequisites before mutating refs. |
| `forksync directed run --checkout <path> --target <commit> [--scope TEXT] [--settings-source PATH] [--destination BRANCH] [--upstream COMMIT] [--f0-evidence ZIP] [--mandatory-repair TEXT] [--recover-measurement] [--yes] [--engineering-context PATH] [--json]` | Authorize a fresh local update from the accepted pair, or on a clean prepared fork with no batch propose `F0 = current branch tip`, unique verified `U0 = merge-base` (resolved by unambiguous commit object ID, never a same-named ref), `E = T = target`, default separate destination `forksync/maintenance`. Validate/reuse retained local settings (one-time trusted settings source may be selected; prior checkout allowed) and exact F0 evidence. Print one concise plan covering baseline, endpoint, destination, roles, limits, validation, settings, evidence and full contract scope; require interactive confirmation or `--yes`, stopping before work otherwise. Missing F0 evidence is measured once with the approved recipe after approval; the measurement is observable via foreground progress, retained `progress.log` and `status` (`operation=measurement`). Incomplete measurement blocks; a stopped incomplete attempt needs explicit `--recover-measurement` for a fresh attempt or a verified exact `--f0-evidence` ZIP (prior evidence preserved), while unknown writers refuse both. Measured failure requires a named mandatory repair. Existing accepted-pair target runs reuse accepted evidence and keep `--scope` automation; changed destination, upstream rebinding and alternate `--f0-evidence` are rejected before work, while an explicit named mandatory repair is included in the frozen scope. Retained settings/evidence live in repository state, not run history, and accepted model replacements update effective approved bindings. `--checkout` defaults to the current Git checkout root. |
| `forksync directed resume --checkout <path> --run-id <batch> [--json]` | A repeat batch may resume from its own frozen authority without an external config. Require its exact latest ID. Ordinary configured batches still require their config. |
| `forksync directed run --config <directed.json> --checkout <path> [--json]` | Drive the batch loop (reconcile pending effect first): IMPLEMENT → checkpoint → useful continuation or final readiness → shape → full validation → ACCEPT → (findings→IMPLEMENT loop \| promotion). Stops at `accepted`, `hold`, or an explicit operator cap. |
| `forksync directed resume --config <directed.json> --checkout <path> [--run-id <id>] [--engineering-context PATH] [--replace-model implement=<provider/id#variant>] [--replace-model accept=...] [--json]` | Same code path as `run` after reconciling the pending effect. Config must match frozen authority except explicit model replacement, which is recorded as an amendment and creates a fresh session for that role. |
| `forksync directed resume --config <directed.json> --checkout <path> --run-id <batch> --recover-prompt <effect-id> [--confirm-reboot] [--json]` | Reconcile only this acknowledged IMPLEMENT and its own checkpoint under the repository lock. No model or context amendment. Return partial (1) or HOLD (3). |
| `forksync directed status --checkout <path> [--json]` | Read-only action report: batch, accepted pair, endpoint/target, destination tip vs expected, current checkpoint, final candidate, pending effect, open findings count, last validation summary (complete-nonzero vs incomplete distinguished), consumption, blocker/next action. If the lock is held by another process, reports the recorded owner without acquiring. |
| `forksync directed interrupt --checkout <path> [--json]` | Signal only the verified lock owner (process start + uid re-checked, as in legacy `interrupt`). Returns `signalled` (0) for delivery of the request. The foreground controller owns all reconciliation and release evidence. |
| `forksync directed retire --checkout <path> --run-id <exact-current-batch-id> --reason <nonempty-operator-reason> [--json]` | Use frozen authority under the repository lock. Return from the clean activated checkpoint to unchanged F0 after positive writer and owned shutdown reconciliation. Keep all refs and evidence. Success returns exit 0, `status=retired`, `operation=done`, `retirement_reason` and a separate init action. |

A pending retirement blocks init, run and resume. Retry retire with the same ID and reason. Once retired, status reports the terminal outcome without acceptance and the identical current request returns it without cleanup. A different reason or stale ID is refused. Run and resume cannot reactivate the batch.

All modes use Controller.drive and the same final promotion gate. A target run uses the ordinary initialization checks and retains one lock through activation and execution. It reads accepted_state.batch_id, even after retirement. The selected reference must be the accepted candidate's completed validation, with verified cleanup, exit zero and unchanged recipe and archive identities. Only this internal reference may come from the private Git directory. It is frozen again before the first batch effect. The new authority records repeat_from. Never inherit an old scope, skip, exception, active session or operator note.

### Bounded recovery of a sent IMPLEMENT

Select the current batch and pending prompt by their journal IDs. A retry can finish its pending checkpoint. Once both are resolved a repeat returns HOLD without starting the next operation. Recovery reads the exact session within the native request and pagination bounds, without posting, waiting for a future turn or interrupting it. Export, attribution, writer checks and checkpoint gates still apply. No shape, validation, review or promotion runs in this mode.

Use `--confirm-reboot` only when the owner confirms that **this Mac** rebooted after dispatch. For a missing shutdown record the controller checks the local kernel boot time against elapsed time including sleep, the retained process start, launch and acknowledgement times, the exact batch launch and profile, and absence of the PID, group and conflicting shutdown records. A missing or contradictory observation holds. This evidence establishes only that the old generation ended. It records neither a clean exit nor a turn outcome.

The replacement launch and workspace digest stay inside the original intent. Recovery after readiness uses that same generation and retained database. Until a terminal observation is available even ordinary resume reads this interrupted generation's turn without waiting or sending an interrupt. Preserve the checkout and original effect on missing evidence. Ordinary resume can advance after reconciliation.

### Engineering evidence and progress

On target run or resume, an optional nonempty UTF-8 file supplies engineering evidence. A target run binds the note at batch creation so the first IMPLEMENT receives it. The lock protects copying, hashing and recording its resolved source and batch. A digest already submitted in this batch is idempotent. A sent prompt retains its original input and must reconcile before the note can trigger another IMPLEMENT. Checkpoint its edits first. A note present in the next IMPLEMENT manifest becomes consumed at dispatch. An abandoned unsent prompt leaves the note eligible. Resume after lost acknowledgement observes the same turn. Later IMPLEMENT and ACCEPT can read the retained files from `engineering_context` in batch-state.json.

Other pending effects retain their recovery path. An unperformed promotion observed at the exact old tip yields to reassessment. A completed CAS is reconciled and cannot be undone by adding context. Accepted or retired batches refuse new input. Context has no authority over policy, references, exclusions, model selection or acceptance. An unchanged shaped candidate can reuse its verified complete validation, and still needs a matching independent review.

After local promotion the batch may be accepted with `return_checkout` still pending. Resume with the same retained context digest, or without `--engineering-context`, to reconcile shutdown and checkout. A repeated retained receipt is idempotent even after acceptance; newly supplied context remains forbidden. This leaves the recorded CAS intact. A prior supervisor's obsolete foreign-holder error requires durable pre-stop proof, matching cleanup and group disappearance even for exit 143. Check for `done` and no pending effect.

Progress goes to stderr and `<git-common-dir>/forksync-directed/<batch-id>.progress.log`. Times are Unix seconds and elapsed command seconds. Native notices distinguish the timestamp in the latest observed message from poll time. A session tail outside the prompt boundary cannot establish attribution. A repeated timestamp, unavailable sample or idle event proves no writer cleanup. Private export spools stay with the runtime generation, including failed downloads. Only validated payloads become turn receipts.

### Foreground run and resume

The startup line gives the operation, Ctrl+C and batch. Interactive stderr updates one line, with waiting notices after two seconds without an update. Redirected stderr uses plain phase lines and waiting notices after 15 seconds of silence. A native wait can refresh its message, job and shell sample about every ten seconds. Elapsed seconds use the invocation monotonic clock. The display thread never calls the server or changes the journal. A notice can repeat the last sample. Poll time, historical activity and evidence of fresh output are distinct.

One Ctrl+C or verified SIGUSR1 requests a stop for the rest of this invocation. Acknowledgement precedes proof. Calls already in flight have their own bounds. Do not issue another prompt, validation launch or discretionary destination CAS after observing the request. Finish attributable checkpointing and record a completed CAS once. A stop can therefore return exit 3 with an accepted pair and checkout return still due.

For a HOLD from the loop, `blocker.stop_requested` records the request. `blocker.release.work` is `stopped`, `still running` or `unknown`. `blocker.release.runtime` is `stopped`, `not started`, `idle`, `active` or `unknown`. An idle runtime can be retained for recovery. A pending effect can outlive the process. These observations belong to this HOLD and remain historical in later status output. Check the current owner and activity separately.

The original prompt intent retains the session interrupt and each attempted job cancellation before its POST, including the observed response when available. A matching launch, exact role session and fresh running inventory are required. A descendant must lead back to that session. A 204 cannot clear a running job. Fresh writer checks and the existing supervisor shutdown proof govern release. Uncertain admission, nested recovery and bounded recovery can require retaining the runtime. A verified shutdown can reopen the same database to read a missing terminal result. Reboot evidence remains a separate rule.

The recipe receives SIGINT and owns its lane cleanup. Allow up to 25 seconds for cleanup and archive capture before escalation to the unreaped child's own group. Record observed independent groups and require native cleanup evidence even if those groups disappeared. Preserve an incomplete run and its real exit. Missing cleanup keeps validation pending and blocks automatic retry and promotion.

## Exit codes (reusing `cli.py` constants)
`0` accepted/command succeeded · `1` partial (init/probe completed without
acceptance) · `2` failed · `3` hold (gate block, budget, reconciliation needed;
payload carries `blocker` + `next_action`) · `4` invalid input · `5` security
violation · `6` fatal. Every command emits one JSON object with `--json`
(statuses `accepted|retired|hold|failed|security_failure|partial|signalled`), otherwise
a one-line summary. Return actionable errors; unexpected failures retain private diagnostics. Exit 0 means command succeeded, not necessarily a migration accepted (status/probe/init/retire distinguish their actual outcomes).

## Status payload (minimum keys)
`batch_id, status, operation, role|null, activity, accepted_upstream, accepted_fork, endpoint,
ultimate_target, destination_branch, destination_tip, destination_expected,
work_branch, current_checkpoint{commit,tree}, final_candidate{commit,tree,parent}|null,
pending_effect{kind,effect_id}|null, open_findings, last_validation{receipt_id,
candidate_commit, exit_code, execution_complete, writers_reconciled, raw_receipt_ref}|null,
consumption{turns, validation_runs, active_seconds}, blocker|null, next_action`.

For a dispatched prompt, status reads the verified runtime's messages once
using the existing request and pagination limits. It matches prompt, attempt
and request hash. `activity` gives the source, event and observation time
when known. This is a snapshot of the latest message, possibly stale.
An unavailable observation is unknown. Its current `activity.unavailable_reason`
is a diagnostic code separate from the last journaled `blocker`. Other operations show the last
recorded turn when available. Usage is journaled consumption. No prompt,
command, output or credentials are included in activity. Silence cannot
establish failure, completion or writer quiescence.
