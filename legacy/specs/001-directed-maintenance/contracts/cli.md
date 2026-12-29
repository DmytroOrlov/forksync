# Contract: Directed CLI (public entry points)

[Documentation index](../../../docs/README.md) · [Operator guide](../quickstart.md) · [Configuration](config.md) · [Status fields](#status-payload-minimum-keys)

Use `forksync status` or `forksync-scala status` to inspect the current
checkout. Both accept `--checkout PATH`, `--json` and the original
`directed status` spelling. The JSON command remains `directed status`.
Python's `forksync status --project-id ID` selects the legacy store.
Only this form accepts `--state` and `--limit`.

Once durable directed state exists, legacy mutating commands refuse the
repository under the same canonical lock. Read-only legacy commands remain available. Directed
maintenance uses its own journal and never imports the legacy database.

## Scala entry points

`forksync-scala run --target COMMIT [--upstream COMMIT] [--series OID,...|single] [--destination BRANCH] [--draft-only|--implement|--deliver]`
proposes local delivery when stdin is a terminal. With redirected stdin
the default is draft preparation only. Explicit modes take precedence.
`--draft-only` stops at checkpoint zero, `--implement` authorizes one
IMPLEMENT v8 turn and `--deliver` authorizes the full local update through
final acceptance and checkout return. All three require plan approval.
Enter declines the plan. No model request or ref change precedes approval.
`resume --run-id ID` follows only the recorded approval. Both commands
accept `--checkout PATH` and `--json`. Exit 1 indicates verified partial
progress, 3 a hold and 0 a delivered and returned update. Confirmation and
progress use stderr. JSON stdout contains one object.

New Scala plans display the [governing paths](config.md#scala-draft-authority)
under `preserve_from_f0` in JSON. At checkpoint zero, `draft.tree`,
`draft.clean` and `draft.conflicted_paths` describe the activated draft.
`draft.restored_from_f0` appears when restoration changed the merge result.
`draft.evidence` always describes the original Git merge.

Only a completed Scala delivery permits a further delivery approval in
the same clone. The new start branch must be the prior destination at its
accepted fork. Use the retained upstream endpoint as base. By default the
previous delivered series supplies the new references, or single mode stays
single. The new target is explicit. No operation pushes.

Use `forksync-scala status` for Scala journals. Inspect `authorization`,
`operation`, `turns`, `consumption`, `final_candidate`, `last_validation`,
`validation_phase`, `validation_exit`, `accepted` and `checkout_returned`
for a delivery. An accepted pair with return pending survives a failed
checkout. Keep the worktree and private evidence intact on hold.
A successful status read exits 0 even on hold. Check `stage`, `implementation`,
`possibly_billed`, `writer_released` and `checkpoints` for an approved turn.
A verified `review_required` result exits 1 with the checkout returned,
`candidate_ref`, `upstream_comparisons`, `assessment` and `review_scope`.
The original destination and accepted pair are unchanged. Only
`resume --run-id ID --review-reproduced SCOPE` on this stopped result can
grant permission for independent final review of the exact receipt and
comparisons. It cannot bypass the conditional delivery gate.

Delivery status reports `remaining_model_reservations` and
`remaining_validation_runs` after all reservations and charges, including
work still in flight. An uncapped limit has no numeric value. A
`DIRECTED_BUDGET` shortfall identifies the required model steps and
missing reservations. It does not override recovery of outstanding work.
When verification fails, `blocker` identifies the current problem and
`recorded_stop` retains any journaled diagnostic. The older reason is
evidence only. Neither field grants permission to continue.

Delivery status includes `timing` and per-turn `timing` in milliseconds.
Wall time runs from journal initialization through stop, including pauses
between invocations. Active time excludes verified pauses. Model duration
runs from the dispatch marker until terminal idle is observed. Release
waiting ends at verified shutdown. Focused times use native tool ran and
completed stamps. A background shell ID supplies no command duration.
Validation duration measures launch through wait. Lane times come from
the native report when supplied. No poll renews a limit. The commands
below describe the Python workflow.

## Commands

All directed commands accept `--checkout <path>`. Omitting it selects the current Git checkout root. Targets are hexadecimal local object IDs or unambiguous prefixes of at least four digits. A branch or tag name cannot redirect a target.

| Command | Effect |
|---|---|
| `recommend --target COMMIT [--upstream COMMIT] [--candidate COMMIT]... [--evidence-only] [--yes]` | Preview merges and optionally request one [advisory plan](#endpoint-advice). |
| `run --target COMMIT [--series OID,... or single]` | [Approve and run](#target-admission) a first or repeat update. Initialize the batch and continue through local delivery or HOLD. |
| `init --config PATH [--recover-measurement]` | Verify inputs, freeze authority, create or verify the destination at F0, retain the draft and activate the work branch. Stop before model dispatch. |
| `run --config PATH` | Run an initialized batch under its frozen configuration. |
| `status` | Read current activity, state, evidence and next action. A successful read can report a HOLD. |
| `interrupt` | Request a stop from the verified lock owner. Check [signal delivery and release](#foreground-run-and-resume) separately. |
| `resume --run-id ID` | Reconcile the current target batch. Ordinary resume can start writable engineering and continue through promotion. |
| `resume --config PATH [--run-id ID]` | Continue a configured batch using the original configuration and any authorized amendments. |
| `retire --run-id ID --reason TEXT` | Return from a clean, activated checkpoint to unchanged F0 after verified release. Preserve refs and history. Success is `retired/done` without acceptance. |
| `probe --config PATH` | Optional diagnostics in a scratch repository. Retain shutdown evidence. This grants no authority to run a batch. |

Use `forksync status` for the read-only check. Prefix the other rows with
`forksync directed`. Append `--json` for structured output or `--help` for
the complete syntax and aliases.

**Target runs** accept `--series OID,...`, `--destination BRANCH`, `--upstream COMMIT`,
`--scope TEXT`, `--mandatory-repair TEXT`, `--engineering-context PATH`
and `--yes`. First-use baseline options are `--measure-f0`,
`--f0-evidence ZIP` and `--recover-measurement`. The configuration path
uses its own inputs.

**Resume options** apply to the exact current batch. Keep `--config PATH`
for configured batches. Use the exact `--run-id ID` for target batches,
selected prompt recovery, reboot confirmation and either red-result action.

| Option | Effect and restrictions |
|---|---|
| `--engineering-context PATH` | [Supply engineering evidence](#engineering-evidence-and-progress). An identical digest is idempotent. |
| `--replace-model ROLE=provider/model#variant` | Record an authorized amendment for `implement` or `accept` and start a fresh session for that role. Repeat for the other role if needed. |
| `--recover-prompt EFFECT_ID` | [Bounded recovery](#bounded-recovery-of-a-sent-implement) of an acknowledged IMPLEMENT or its own checkpoint. No amendments or follow-on work. |
| `--confirm-reboot` | Only for that prompt recovery or an eligible [interrupted validation](#validation-recovery) after an actual reboot of this Mac. |
| `--retry-validation --engineering-context PATH` | Authorize one extra qualification on a stopped unchanged red candidate with new evidence after the autonomous retry. |
| `--review-inherited-red ZIP` | Request independent review of a complete red receipt against executed comparisons. No other amendment. |

Both red-result actions require no pending effect. See [evidence and approval rules](#engineering-evidence-and-progress).

A pending retirement blocks init, run and resume. Retry retire with the same ID and reason. Once retired, status reports the terminal outcome without acceptance and the identical current request returns it without cleanup. A different reason or stale ID is refused. Run and resume cannot reactivate the batch.

### Endpoint advice

The optional [prototype](../../../docs/endpoint-selection/README.md) takes the canonical lock, checks a clean branch, local ancestry and prior work, then previews merges using temporary Git objects. An explicit candidate must be on the integrated first-parent line of T strictly after U0. `--evidence-only` starts no runtime. The default path asks before sending the history, tracked authority and diffs to the selected provider. `--yes` requires locally retained settings for a model turn. Interactive advice alone does not save settings. The native plan session is scoped to read evidence in a private scratch directory. Existing runtime launch and shutdown records are retained under `.git/forksync-directed/probes/attempts`, independently of batch history. Protect this directory as it can contain private configuration, source and credentials.

Exit 0 with `evidence` returns the comparison alone. Exit 0 with `recommended` adds an advisory step and its exact endpoint, rationale and source references. Exit 3 with `blocked` reports a model obstacle with a null endpoint. Invalid or stale evidence can cause a controller HOLD. Run approval remains a separate decision.

### Target admission

`--series` takes one comma-separated list of distinct full local single-parent commit IDs, oldest first. The plan displays the exact ordered IDs. First use defaults to every commit in the linear fork-only interval U0..F0, in parent-to-child order. A nonlinear history requires explicit selection; it is never silently flattened. Repeat defaults to the previous delivered series when present and otherwise retains the previous single-commit mode. Use `--series single` to choose one net commit or one ID to retain a particular message and author. The explicit config equivalent is `reference_series`. Resume cannot change the approved order or membership.

`--checkout` selects the Git repository that ForkSync can change. In the first-update path, the [Git admission check](../quickstart.md#if-there-is-no-plan) runs before settings selection. A repository-local `core.hooksPath` causes `GIT_UNSUPPORTED_CONFIG` even with a clean index. Select a suitable ordinary checkout and keep the developer's hooks. The `no directed batch` status includes both the target command and the explicit init flow. A first target run initializes itself.

**Interactive first use.** Without retained settings, the [terminal flow](../quickstart.md#first-use-without-a-settings-file) offers a trusted executable and model. Discovery offers the resolved `opencode` on PATH only if both the requested and resolved paths are outside the maintenance checkout. An operator can always provide a trusted external path. The operator selects the executable before its version check and confirms the full plan before retention or execution of the update. An absent profile or invalid selection stops admission. Neither redirected input nor `--yes` authorizes executable discovery or selection. Without approved settings, these paths return `DIRECTED_SETTINGS_REQUIRED` before probing a binary.

At any unanswered admission prompt (base, executable, model or first/repeat plan approval), one Ctrl+C or verified SIGUSR1 interrupts the input read, including a partially supplied redirected line. Return HOLD with `DIRECTED_INTERRUPTED` (exit 3), release the lock, and start no new measurement or batch. Do not retain unapproved settings or update refs. The next invocation may retry the same target. Cancellation does not remove an already accepted pair. Restore the cooperative signal handler before leaving the prompt. A stop already requested before confirmation prevents approval even when the invocation uses `--yes`.

Both target paths use the ordinary initialization checks, one lock through activation and execution, and the same promotion gate. Both use `E = T`, include any mandatory repair in scope and require complete green validation and independent ACCEPT by default. Only a [separate authorization](#engineering-evidence-and-progress) permits review of an exact held red result on this path. Completed red routes to IMPLEMENT to check the fork delta. On the same tree the controller may repeat once after new successful focused evidence and an independent readiness decision about its relevance. Neither model role runs the complete profile.

- **First update.** With no batch and no accepted state, propose the clean branch tip as F0, a verified merge base as U0 and a separate local destination, default `forksync/maintenance`. Resolve multiple bases explicitly. Obtain [settings](config.md#who-supplies-each-input) and show the plan. Require confirmation or `--yes` before measurement or model work. Retain confirmed settings and bind the approved runtime file hashes to the bytes frozen for dispatch. Refuse drift before batch creation. Reuse complete exact baseline evidence. If absent, the approved plan explicitly defers initial F0 measurement, freezes `f0_qualification.status=unmeasured` (no exit or reference receipt), and requires complete green final validation and independent ACCEPT. `--measure-f0` or a named mandatory repair requests measurement if evidence is missing. Started incomplete measurements retain the existing recovery gate. A complete nonzero result requires an explicitly named mandatory repair. Freeze the internal configuration with `internal_config=true`.
- **Repeat.** Use `accepted_state.batch_id`, including after retirement of a later experiment. Verify the delivered chain above E, tip, tree, immediate parent, complete accepted validation (green or independently assessed permitted inherited red), cleanup, recipe and archive. Freeze the accepted reference again and record `repeat_from`. Retain the established destination and pair. Reject a different `--destination`, a different `--upstream` or any `--f0-evidence` or `--measure-f0`. Reuse authorized effective bindings. Do not inherit prior scope, exceptions, skip, sessions or notes. Explicit nonempty `--scope` preserves noninteractive repeat authorization. Otherwise obtain confirmation or `--yes`.

### Measurement before a batch

`status --json` reports `operation=measurement` and the observed state under `measurement.state`. Live work includes activity and a log path. No batch ID is available yet. Foreground measurement progress samples a bounded stderr tail for complete native recipe command announcements (`[lane] starting` and `[lane] exit=... test_ok=... ok=...`). Display the latest observed announcement, not a byte count. An unknown announcement remains unknown; a waiting line repeats the last recognized event without claiming new work. Refresh one line on a terminal, or emit plain notices on event changes and at most one unchanged waiting notice per 15 seconds when redirected. Preserve raw stdout and stderr, completion/cleanup evidence and the progress log. The measurement display does not determine qualification. Both explicit init and target admission check release. Unknown writers or outcomes block replacement and relaunch. For `stopped_incomplete`, verified exact evidence may supersede the attempt. `run --recover-measurement` authorizes a fresh attempt when no complete evidence can be reused, subject to the [incomplete ZIP limitation](../quickstart.md#pre-batch-measurement-recovery-versus-batch-resume). `init --config ... --recover-measurement` archives the safely stopped attempt and checks the explicit configuration's own evidence. It does not start another baseline measurement.

### Bounded recovery of a sent IMPLEMENT

Select the current batch and pending prompt by their journal IDs. A retry can finish its pending checkpoint. Once both are resolved a repeat returns HOLD without starting the next operation. Recovery reads the exact session within the native request and pagination bounds, without posting, waiting for a future turn or interrupting it. Export, attribution, writer checks and checkpoint gates still apply. No shape, validation, review or promotion runs in this mode.

Use `--confirm-reboot` only when the owner confirms that **this Mac** rebooted after dispatch. For a missing shutdown record the controller checks the local kernel boot time against elapsed time including sleep, the retained process start, launch and acknowledgement times, the exact batch launch and profile, and absence of the PID, group and conflicting shutdown records. A missing or contradictory observation holds. This evidence establishes only that the old generation ended. It records neither a clean exit nor a turn outcome.

The replacement launch and workspace digest stay inside the original intent. Recovery after readiness uses that same generation and retained database. Until a terminal observation is available even ordinary resume reads this interrupted generation's turn without waiting or sending an interrupt. Preserve the checkout and original effect on missing evidence. Ordinary resume can advance after reconciliation.

### Validation recovery

When a recipe stops between commands, ForkSync checks the actual nonzero exit, process groups, unchanged workspace and Git identity, and the bound archive, logs and launch trace. Each launch must have a matching completion and explicit cleanup. Pending commands must be distinct from launched commands. The diagnostic explains the stop to IMPLEMENT. Its wording does not select a recovery path.

When those checks and runtime quiescence succeed, the controller records cleanup and the handoff to IMPLEMENT together. The original incomplete receipt and consumed run remain in history. If the private runtime exited after the stop, a matching supervisor exit record and a verified later boot can establish that this runtime generation ended. This applies only to the pending validation after completed turns. Unresolved effects still block new work.

For a pending interrupted validation with a retained actual nonzero exit, ordinary `resume --run-id <batch>` can reconcile cleanup by checking the recorded process groups and an independently identified private temporary work root from the bound native archive against live process and file inventories. An unavailable inventory or remaining associated process stays on HOLD; ForkSync does not kill unrelated processes. A verified boot after the interruption (`--confirm-reboot`) is an optional alternative, never required when scoped cleanup is established. The incomplete receipt is retained, and the exact invocation, workspace, artifacts and independent readiness must still match. Restart the approved qualification on the same candidate, preserving consumption and frozen policy. A lost child exit or incomplete coverage is not turned into successful validation.

### Engineering evidence and progress

On target run or resume, an optional nonempty UTF-8 file supplies engineering evidence. A target run binds the note at batch creation so the first IMPLEMENT receives it. The lock protects copying, hashing and recording its resolved source and batch. A digest already submitted in this batch is idempotent. A sent prompt retains its original input and must reconcile before the note can trigger another IMPLEMENT. Checkpoint its edits first. A note present in the next IMPLEMENT manifest becomes consumed at dispatch. An abandoned unsent prompt leaves the note eligible. Resume after lost acknowledgement observes the same turn. Later IMPLEMENT and ACCEPT can read the retained files from `engineering_context` in batch-state.json.

Other pending effects retain their recovery path. An unperformed promotion observed at the exact old tip yields to reassessment. A completed CAS is reconciled and cannot be undone by adding context. Accepted or retired batches refuse new input. Context has no authority over policy, references, exclusions, model selection or acceptance. An unchanged shaped candidate can reuse its verified complete validation, and still needs a matching independent review.

For a stopped target batch, `--retry-validation` with a new engineering-context
note authorizes one additional qualification of the exact candidate and latest
complete red receipt after the autonomous retry was used. The original retry
and receipts remain retained. The authorization is bound to the validation
effect; the independent readiness review must assess the new focused evidence.
It does not change any frozen validation requirement or budget. Reusing the
note to authorize a new run is refused; use ordinary resume after interruption.

For a stopped complete red candidate, `--review-inherited-red ZIP` requests
independent final ACCEPT against retained executed comparison evidence without
another full profile. Select the exact batch and supply no other amendment.
The controller checks the exact clean candidate, completed receipt, writer
release and raw ZIP, retaining the comparison by digest in the review manifest.
Supply a regular, nonempty ZIP of at most 64 MiB with at most 256 MiB of
uncompressed entries. The archive must pass the integrity check.
This explicit authorization supersedes the exit-zero-only condition for that
candidate and receipt; it does not waive any observation, change the original
authority, close findings or direct a PASS. The reviewer must distinguish
all failures from fork regressions and missing coverage using actual applicable
executed evidence (focused comparisons can suffice). Otherwise HOLD/FINDINGS.
An accepted nonzero receipt retains its real exit and is eligible as the next
F0 reference. Future batches do not inherit the authorization.

After local promotion the batch may be accepted with `return_checkout` still pending. Resume with the same retained context digest, or without `--engineering-context`, to reconcile shutdown and checkout. A repeated retained receipt is idempotent even after acceptance; newly supplied context remains forbidden. This leaves the recorded CAS intact. A prior supervisor's obsolete foreign-holder error requires durable pre-stop proof, matching cleanup and group disappearance even for exit 143. Check for `done` and no pending effect.

Progress goes to stderr and `<git-common-dir>/forksync-directed/<batch-id>.progress.log`. Times are Unix seconds and elapsed command seconds. Native notices distinguish the timestamp in the latest observed message from poll time. A session tail outside the prompt boundary cannot establish attribution. A repeated timestamp, unavailable sample or idle event proves no writer cleanup. Private export spools stay with the runtime generation, including failed downloads. Only validated payloads become turn receipts.

### Decision diagnostics

`run`, `resume` and `status --json` expose the current `blocker` and
`next_action`, current checkpoint and expected and observed destination,
pending effect, retained native evidence, review count, validation and
release. Status observes without modifying state. `decisions` records
per-role duration, model, contract and normalization proof. `rejections`
links the original cause, contract, affected boundary, model-reported
objections, checkpoint, evidence paths, eligibility, subsequent recovery
and its outcome. `stops` survives later progress. `continuation_requests`
counts recorded continuation commands, not unique operators or updates.
Archives and model reports remain private local evidence.

A normalization event identifies the turn and form or ignored input echo.
`DIRECTED_REPORT_DEFECT` with `eligibility=clarify` keeps the operation in
IMPLEMENT. Progress labels each restricted turn and `pending_effect.recovery`
identifies its attempt. The attempt and outcome remain in `rejections`.
Each consumes a model turn. `DIRECTED_CLARIFICATION_EXHAUSTED` ends automatic
correction. `DIRECTED_CLARIFICATION_UNSAFE` requires reconciliation.
See [automatic report clarification](operation-results.md#automatic-report-clarification).

Other invalid results after completed work can prompt one authorized ordinary reassessment.
This can use shell tools, edit files in IMPLEMENT, consume turns and proceed
through validation and delivery. `DIRECTED_CORRECTION_EXHAUSTED` blocks
another unchanged attempt. A previous substantive rejection requires a
specific evidence-based resolution. See [recovery examples](../quickstart.md#resume-a-held-update).

For `DIRECTED_VETO_OPEN` inspect the resolution key and original report.
With [ACCEPT v8](operation-results.md#runtime-citations-with-accept-v8),
an invalid runtime citation keeps the blocking finding open. At readiness
it spends no validation. At final it preserves the completed receipt for
ordinary correction. No new CLI flag or permission to repeat a full run
is involved.

The private server closes before launching reviewed validation and before
promotion. A successor for final review uses the same session and profile.
`DIRECTED_FINALITY_UNKNOWN` means the controller cannot establish a stable
decision through shutdown. A changed native event cursor is a durable
conflict. A new read cannot erase it. A contradictory export likewise
stays linked in `pending_evidence`. A conflicting page is retained as
`conflicting_history`. A genuinely unrelated export or a consistent
fragment missing the current request permits another read without a second POST.

For a pending prompt, `pending_effect.sent` is the durable send boundary.
`false` means unsent with a reserved turn. `true` means possibly sent,
including after a lost acknowledgement. Neither value proves completion
or writer release. Session IDs from the activity check stay private.

For a pending validation, `pending_effect.phase` shows `preparing`,
`launch_possible` or `legacy`. Only `launch_possible=false` establishes
that the validation process could not have started. The preparing status
reports zero new runs and directs the owner to resume ordinary admission
after release. A possible launch without a durable exit remains pending
with `DIRECTED_VALIDATION_EXIT_LOST`. A reboot cannot substitute for a wait result.

### Foreground run and resume

`interrupt` reads the lock owner's PID and rechecks the process start time
and owner UID against the recorded identity before sending SIGUSR1. An
identity mismatch returns `security_failure` (exit 5) without sending a
signal. A successful request returns `status=signalled` (exit 0). This
confirms signal delivery only. Wait for the foreground controller to
reconcile pending work and report release before using the checkout.

The startup line gives the operation, Ctrl+C and batch. On a terminal, milestones end with a newline and can wrap. Only the live row is clipped and replaced. It can repeat the last sample after two seconds without an update. Redirected stderr uses plain timestamped lines and waiting notices after 15 seconds of silence. A native wait can refresh its message, job and shell sample about every ten seconds. Elapsed seconds use the invocation monotonic clock. The display thread never calls the server or changes the journal. Poll time, historical activity and evidence of fresh output are distinct.

Read the upstream interval as U0..E. Delivery size comes from the frozen selection. The draft conflict count is historical. Separate checkpoint lines identify saved work and reconstructed tips. The batch summary counts charged turns, journaled outcomes (including incomplete ones) and charged validation runs across invocations. A reservation can remain unsent. A request acknowledgement identifies the native user message, without establishing provider usage or completion. A lost acknowledgement leaves the request possibly sent.

IMPLEMENT reports repairs. ACCEPT can reconsider them. A recorded PASS can still fail a later gate. Validation start requires a launched child. Receipt reuse identifies evidence supplied again for review and preserves its actual exit. A completed local promotion can precede a HOLD during checkout return. Look for the final release line and check the [status fields](#status-payload-minimum-keys) if interrupted. On HOLD, run `forksync status --json` in the maintained checkout. Keep it exclusive while work is unknown or active. Evidence lives under `<git-common-dir>/forksync-directed/receipts/<batch-id>/`. Protect the journal, receipts and logs as private data.

Status and foreground progress use the session-scoped message listing. The exact prompt ID and both correlation fields are required to attribute progress. A missing embedded sessionID is allowed on that listing, as in terminal attribution; a conflicting sessionID is rejected. Unavailable observations include their typed reason. Both initial measurement and candidate validation show the latest complete recognized recipe command announcement from bounded stderr, with an explicit fallback if no command has been reported. These notices do not establish test success or writer quiescence.

One Ctrl+C or verified SIGUSR1 requests a stop for the rest of this invocation. Before approval, the unanswered prompts follow the immediate cancellation contract above. During approved work, acknowledgement precedes proof. Calls already in flight have their own bounds. Do not issue another prompt, validation launch or discretionary destination CAS after observing the request. Finish attributable checkpointing and record a completed CAS once. A stop can therefore return exit 3 with an accepted pair and checkout return still due.

For a HOLD from the loop, `blocker.stop_requested` records the request. `blocker.release.work` is `stopped`, `still running` or `unknown`. `blocker.release.runtime` is `stopped`, `not started`, `idle`, `active` or `unknown`. An idle runtime can be retained for recovery. A pending effect can outlive the process. These observations belong to this HOLD and remain historical in later status output. Check the current owner and activity separately.

During a controller writer check, an incomplete PID sample with no conflicting identity permits up to two additional read-only checks. The controller waits 50 and 100 ms respectively within the existing quiescence budget, reports the role, PID and attempt, and checks for interruption. Each pass reads session and job activity again and verifies the runtime identity, listener, database and process family. A previously unreadable child must be the positively verified idle helper with a matching start time when known, or both its PID and process group must be gone. A changed identity, persistent missing data or unverified writer prevents progress. Neither a missing PID sample nor a new child list proves shutdown.

An observed command outside the selected PTY cache can still be running during startup. Its PID and start identity are retained. The same controller waits for the command and its process group to exit. A later idle helper cannot substitute for that command. Extra group members or multiple direct children also block progress until a fresh inventory reconciles them. Each pass checks sessions and jobs before the process family. Before admission the controller uses the remaining quiescence budget from the original gate. After the terminal observation of an ordinary admitted prompt (including ordinary resume), positive job or process activity is still work belonging to the pending effect. The same foreground invocation keeps its lock and rechecks within fresh bounded inventories, using the original recorded whole-turn/active-time deadline if set. If it is null, `quiescence_seconds` does not end that wait. The next operation remains forbidden until all writers reconcile. Bounded recovery does not wait for future work. An ordinary release check does not start a new active wait; expiration of an explicit deadline with work still running returns `DIRECTED_WRITER_ACTIVE` with the existing pending effect rather than implicitly cancelling it. A positively identified PTY helper with running inventory or live descendants is observed work, not a malformed identity. Invalid PTY evidence, unavailable/contradictory identity and failed inventory remain blockers. Private reply contents stay out of the diagnostic. A terminal reply without a valid result envelope is still incomplete after the jobs drain; the existing attribution and checkpoint gates apply.

These checks never replay a prompt, validation run, cancellation or shutdown. In particular the controller never retries a PTY shutdown request under this rule. An operator stop takes priority over ordinary turn observation. The separate release report describes the later observation, which can differ from the failed admission sample.

The original prompt intent retains the session interrupt and each attempted job cancellation before its POST, including the observed response when available. A matching launch, exact role session and fresh running inventory are required. A descendant must lead back to that session. A 204 cannot clear a running job. After an explicit ordinary prompt stop, keep the lock for a bounded `quiescence_seconds` drain of observed jobs and processes, separate from the engineering deadline; do not repeat cancellation POSTs. If work is still running or unknown after the drain, HOLD with the original pending effect. Ordinary resume of an unresolved recorded stop authenticates the same generation, reconciles the prior request and can cancel a verified not-yet-attempted job, then drains and verifies shutdown. Return HOLD, even when release succeeds; a separate resume can reconcile the original terminal result and continue engineering. No recorded cancellation is replayed, including one with a lost response. Bounded selected-prompt recovery does not perform cancellation or wait for future work. Fresh writer checks and the existing supervisor shutdown proof govern release. Uncertain admission, nested recovery and bounded recovery can require retaining the runtime. A verified shutdown can reopen the same database to read a missing terminal result. Reboot evidence remains a separate rule.

The recipe receives SIGINT and owns its lane cleanup. Allow up to 25 seconds for cleanup and archive capture before escalation to the unreaped child's own group. Record observed independent groups and require native cleanup evidence even if those groups disappeared. Preserve an incomplete run and its real exit. Missing cleanup keeps validation pending and blocks automatic retry and promotion.

## Completion notifications

When both `TELEGRAM` (bot token) and `TELEGRAM_CHAT_ID` are set, `run` and
`resume` attempt one best-effort notification on return. This includes HOLD,
partial recovery, interruption and reported failure. Other commands do not
notify. Unset either variable to opt out.

The message can include the short host name, batch, phase, elapsed time,
exit and blocker codes, abbreviated candidate or checkpoint, last validation
exit and observed release state. It omits source, logs, model reports, full
paths and credentials. The CLI removes both variables from the environment
inherited by engineering and validation subprocesses of these commands and
stores neither setting in the batch.

Delivery waits at most seven seconds. Failure produces a warning on stderr
and leaves the journal and command result unchanged. Power loss, SIGKILL
or a network error can prevent delivery. Check `status` before recovery.
For [development](../testing.md#prerequisites), always unset both variables
in the parent shell and use dummy values only with a stubbed transport.

## Exit codes (reusing `cli.py` constants)

| Exit | Interpretation |
|---|---|
| 0 | Command succeeded. Check `accepted/done` for delivery. Reading a held state, requesting an interrupt, obtaining advice and retiring a batch can also succeed. |
| 1 | Partial success, including prepared init, completed probe or bounded prompt recovery. |
| 2 | Command or input failure. Argument parsing can exit here with usage on stderr before the JSON handler runs. |
| 3 | HOLD or a blocked recommendation. An accepted destination can still have checkout return pending. |
| 4 | Reserved by the shared CLI for invalid input. |
| 5 | Security violation. |
| 6 | Fatal error. |

With `--json` the command handler emits one result object on stdout. Read
`status`, `operation`, `blocker` and `next_action` where present. Diagnostics,
prompts and progress use stderr.

## Status payload (minimum keys)
The shape depends on the state. A fresh clone can return `status=hold`
and `detail` beginning with `no directed batch`, with no batch fields.
Pre-batch [measurement](#measurement-before-a-batch) has its own payload.
For an active batch `status` reports `partial` with `batch_status=active`.

A held repository lock takes priority over recovery and retirement advice,
even while the controller rewrites its owner metadata. A missing `owner`
does not prove release. If status cannot check the lock, keep the checkout
exclusive until ownership is verified.

Scala status checks ownership and journal evidence on both sides of its
live observations. If they change, it refreshes once unless that would
repeat a dispatched prompt poll. If it cannot confirm the result, it returns
`DIRECTED_STATUS_CHANGED` (exit 3). Retry status before acting. A successful
read does not reserve the checkout. The controller must acquire the lock
and verify admission again before changing anything.

| Batch fields | How to read them |
|---|---|
| `batch_id`, `status`, `operation`, `role`, `activity`, `owner` | The current batch, recorded next step and available activity or lock observations. |
| `accepted_upstream`, `accepted_fork`, `endpoint`, `ultimate_target` | The accepted pair, or starting pair before first delivery, and this batch's E and T. |
| `destination_branch`, `destination_tip`, `destination_expected`, `work_branch` | Observed destination and expected prior tip for compare-and-swap (CAS). |
| `reference_series`, `series_issue` | When selected, the frozen IDs and any unresolved ownership problem. `final_candidate.series` gives the resulting chain. |
| `current_checkpoint`, `checkpoint_count`, `final_candidate`, `open_findings` | Retained progress and shaped commit, tree and parent when available. The checkpoint count includes the draft and survives retirement. |
| `pending_effect_started_at` | Journaled start time for any pending effect, including retirement. Omitted when no effect is pending. |
| `pending_effect`, `blocker`, `next_action` | Pending kind and effect ID, last recorded problem and proposed next action. Validation adds `phase` and `launch_possible`. |
| `last_validation`, `validation_qualification` | When available, inspect `exit_code`, `execution_complete`, `writers_reconciled` and exact candidate identity. Raw file references live under `last_validation.archive`, `stdout` and `stderr`. |
| `consumption`, `decisions`, `rejections`, `stops` | Cumulative turns, validation runs and active seconds, with [decision and recovery history](#decision-diagnostics). |

For a dispatched prompt, status reads the verified runtime's messages once
using the existing request and pagination limits. It matches prompt, attempt
and request hash. `activity` gives the source, event and observation time
when known. This is a snapshot of the latest message, possibly stale.
An unavailable observation is unknown. Its current `activity.unavailable_reason`
is a diagnostic code separate from the last journaled `blocker`.
Separate `activity.session_inventory` observations report the number of
listed running native jobs and whether a session-matching shell was listed,
with its output size when known. A missing or unavailable listing does not
prove that a writer has exited. These are session observations, not proof
of prompt attribution. A pending validation instead reports its recorded
process observation, bounded recognized recipe announcement, and stderr size
and modification time when available. A matching PID generation is not an
exit observation, and no result is inferred from a missing or differing PID.
Other operations show the last recorded turn when available. Status reports
recorded checkpoint count (including the draft) and the pending effect's
creation time; a held repository lock is a warning not to start a second
controller, not proof that the recorded PID is still alive. Usage is journaled consumption. No prompt,
command, output or credentials are included in activity. Silence cannot
establish failure, completion or writer quiescence.

For main directed turn observation (not status), scan bounded descending
message pages through the exact current prompt ID rather than reading all
older history on every attempt. Preserve current-turn metadata, terminal and
quiescence checks and all original bounds. Full export and exact correlation
remain mandatory before completing a prompt or checkpointing its effects;
older conflicting identities cannot be ignored at that gate. Do not use the
partial history as complete export evidence. Probes/legacy observation retain
their existing full-history behavior.

After a persisted stop, the owned supervisor may retry transient read-only
HTTP failures/deadlines in its existing cleanup window without resending
stop, interrupt or job cancellation. Identity conflicts and positive writers
are not transport failures. Persistent unresolved verification still cannot
become a clean shutdown receipt.

### Local disk headroom

`forksync status` includes `disk` (timestamp, overall state and separate
`checkout` / `journal` observations: available, total, warning and reserve bytes).
The terminal summary shows `disk ok` at normal capacity. For low, warning
or unknown capacity it reports headroom for both paths. The paths can be
on the same filesystem, so never add their capacities. Sampling uses the local filesystem capacity API, not a
recursive directory scan. For each filesystem the warning is the smaller of
40 GiB and 20% of its capacity; the reserve is the smaller of 25 GiB and 10%.
Below the warning, new work may proceed with a warning. Below the reserve
(`DIRECTED_DISK_LOW`), or when capacity cannot be observed
(`DIRECTED_DISK_UNKNOWN`), new prompts, final recipe executions and F0
measurements are held before admission. Retry after confirmed safe space
recovery; do not change frozen recipe or qualification. A recorded possibly
sent prompt, observed validation receipt, checkpoint, promotion or release is
not gated on the reserve. A durably unsent prompt is checked before sending.
Status never stops a process, deletes a cache, or changes a batch state.

These heuristic caps are not a forecast of recipe peak use and do not guarantee
against exhaustion inside a running effect or on a separate recipe/cache
filesystem. No automatic deletion or cache sharing is authorized.
