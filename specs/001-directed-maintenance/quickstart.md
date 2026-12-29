# Directed maintenance operator guide

This guide covers Python. For Scala, see [local delivery](../../README.md#deliver-a-selected-update-locally-with-scala) or [progress and recovery](../../README.md#check-a-scala-update).

[Documentation index](../../docs/README.md) · [CLI reference](contracts/cli.md) · [Developer tests](testing.md)

| Situation | Start here |
|---|---|
| Preparing the fork once | [What to leave for the next engineer](spec.md#what-makes-a-fork-prepared) · [Current OpenCode gaps](../../docs/directed-roadmap.md#current-priority) |
| Preparing a clone | [Install and run](#operator-quickstart-first-update-from-a-prepared-fork) · [Compare endpoints](#try-endpoint-advice) · [Troubleshoot admission](#if-there-is-no-plan) |
| Considering a full run | [Baseline evidence](#baseline-evidence) · [Validation and retries](#when-to-expect-the-full-run) |
| Work in progress | [Read progress](#automatic-process-rechecks) · [Request a stop](#stop-and-check-release) |
| HOLD or interrupted command | [Recover a measurement](#pre-batch-measurement-recovery-versus-batch-resume) · [Resume the batch](#resume-a-held-update) · [Retire without acceptance](#releasing-an-unaccepted-batch-only-with-explicit-authorization) |
| Delivered update | [Verify the result](#verify-the-result) · [Check the remote](#check-where-a-branch-goes) · [Repeat](#repeat-maintenance) · [Use new product commits](#next-update-after-product-commits) |
| Custom settings | [Explicit configuration](#running-and-recovering-a-batch) · [Native diagnostics](#native-runtime-diagnostics) |

## Operator quickstart: first update from a prepared fork

Use macOS, Python 3.15+ and Git 2.40+ with `git merge-tree --write-tree --merge-base`.
The examples assume ForkSync source at `~/git/forksync` and a separate OpenCode
maintenance clone at `~/git/forksync-opencode`. Adjust these paths for your
machine. Run the installation block once from the ForkSync source root.
Use your Python 3.15+ executable in place of `python3` if necessary.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
python3 -m venv .venv &&
.venv/bin/python -m pip install --editable . &&
.venv/bin/forksync directed run --help
```

This keeps packages in the project environment, including on Homebrew.
In each new terminal, activate that environment before using the commands
below. Check the clone before starting work.

```sh
source "$HOME/git/forksync/.venv/bin/activate" &&
cd "$HOME/git/forksync-opencode" &&
git --no-optional-locks status --short --branch &&
forksync status --json
```

- Use a clean, ordinary clone on the committed fork branch. If you need to
  create one or local hooks block admission, see [if there is no plan](#if-there-is-no-plan).
  Leave any clone with unresolved work intact.
- Check the fork's [tracked inputs](contracts/config.md#who-supplies-each-input),
  including the project recipe and its tools. Have a trusted independent
  OpenCode executable, an existing authorized profile and the upstream
  commit available locally.
- On a fresh clone, expect `no directed batch`. If a measurement or batch
  exists, use its recovery or repeat path above. A successful `status`
  command only confirms that ForkSync read the state.

Choose a local upstream commit ID or an unambiguous hexadecimal prefix of
at least four characters. Use a separate destination branch, either new or
already at the fork tip. To compare targets first, see [endpoint advice](#try-endpoint-advice).
Check [notification settings](contracts/cli.md#completion-notifications)
before starting.

```sh
printf 'Upstream commit ID: ' && read -r target &&
printf 'Local destination branch: ' && read -r destination &&
forksync directed run --target "${target:?}" --destination "${destination:?}"
```

Each fresh clone starts independently. The CLI prepares the plan without a separate `init` or JSON file. Check the proposed fork tip (F0), its common upstream base (U0), the
selected endpoint and target (E = T), local destination and scope. Decline
unexpected choices. If Git cannot resolve the commit, fetch the intended
upstream history into this clone before retrying.

### First use without a settings file

1. **Executable.** Select a trusted native build outside the maintenance
   clone. ForkSync suggests the resolved `opencode` on PATH when available.
   Confirm the path or enter one explicitly. If you rebuild OpenCode in
   parallel, choose a separate installation outside your build output.
   ForkSync checks the version and records the digest directly at that
   path. A server restart after validation can require the same executable
   again. The controller neither copies the binary nor updates your PATH.
2. **Model.** Press Enter for `openai/gpt-6.2-sol-fast#low` or supply
   another `provider/model#variant`. Use the selected executable's `models`
   command to check availability. Check your provider allowance before approving.
3. **Approval.** Check the build and plan roles, executable, profile, database,
   recipe, limits and scope. The interactive defaults include a 7,200-second
   validation timeout and no whole-turn limit. The default destination is
   `forksync/maintenance`. Answer `y` to approve or `n` to decline.
   Noninteractive `--yes` requires settings already approved in this clone.

Before approval, Ctrl+C once cancels the prompt, releases the lock and
returns `DIRECTED_INTERRUPTED` (exit 3). Retry the same target command.
After approval, keep the recorded executable, profile and configuration
intact. See [stop and check release](#stop-and-check-release) for active work.

### Baseline evidence

ForkSync retains the approved settings locally. It reuses exact F0 evidence
when available. Otherwise the normal plan requests approval to defer the
initial full measurement. An unmeasured F0 has no known exit and cannot
justify waiving a failure. If a material uncertainty needs a comparison,
use an independent disposable checkout at the exact F0.

| Need | Option |
|---|---|
| A baseline run before engineering | `--measure-f0` runs the full profile if no reusable receipt exists. |
| Reuse an existing baseline archive | `--f0-evidence ZIP` requires complete evidence for the exact baseline. |
| Repair a measured baseline failure | `--mandatory-repair TEXT` names the defect and required outcome. It triggers measurement if evidence is missing. The repair must be resolved before acceptance. |

During measurement, the terminal shows the latest complete recipe notice,
such as `[packages-core] starting`. A repeated notice does not show new
activity. The raw `stderr` is next to the retained `progress.log`.
See [measurement recovery](#pre-batch-measurement-recovery-versus-batch-resume)
if interrupted. The [status fields](contracts/cli.md#status-payload-minimum-keys)
summarize the baseline and candidate qualifications. Keep the original
receipts in the journal.

### Select the delivery history

On a first target update, ForkSync selects every commit in the linear fork-only
interval U0..F0 automatically. Verify the ordered IDs in the approval plan.
No manual series list or commit count is needed. If the history contains merges,
select the intended single-parent reference commits explicitly or opt into one
net commit with `--series single`. Neither merging nor an empty responsibility
silently removes a selected slot. To choose a different series, add `--series`
with the full local reference IDs separated by commas in delivery order. A single
ID preserves that commit’s message and author. Use the top-level `reference_series`
array with [explicit configuration](contracts/config.md#schema); omission in an
explicit config still selects one net commit.

For the next controlled OpenCode trial use a fresh, exclusive, prepared
clone with this ForkSync build in a separate environment. Verify that the
active fork tip, base and wanted endpoint still match the approved trial.
For the [December series](../../docs/directed-roadmap.md#current-opencode-series)
trial against the proposed endpoint, start at the operator-approved clean
`dev` tip in a fresh clone. Fetch it before checking the following pins.
A release tag can refer to a different commit.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
f0=$(git rev-parse --verify HEAD) &&
test "$(git rev-parse --verify origin/dev)" = "$f0" &&
u0=9b31adad77abef9b98e00ac0453dd05cc91c4e41 &&
target=$(git rev-parse --verify 'e143468798^{commit}') &&
test -z "$(git status --porcelain)" &&
test "$(git rev-parse HEAD~5)" = "$u0" &&
test "$(git merge-base --all HEAD "$target")" = "$u0" &&
git log --reverse --format=fuller "$u0..$f0" &&
test "$(git rev-list --count "$u0..$f0")" = 5 &&
forksync directed run --target "$target" --destination forksync/series-trial
```

Check the five IDs in order, endpoint, destination, selected executable,
model, behavioral scope and validation terms before approving. Include
observer work with the appropriate responsibilities. Keep the final revert
limited to its original purpose. The five responsibilities are specific to
this fork; the automatic selection works with any linear series length. Do not select operational checkpoints
or use a prior PASS as proof of behavior.

ForkSync first migrates the net fork delta. It preserves matching reference
versions, including intermediate changes that Git can project cleanly onto
the endpoint. These take precedence over suggested owners for new approvals.
[IMPLEMENT](contracts/operation-results.md#functional-series) assigns new
files, resolves ambiguous changes and explains transfers of adapted paths.
Repeated unresolved ownership or an empty slot can hold the update.
Inspect `series_issue` and the retained reports. Resume under the
original approval. Keep the work branch and controller refs intact.
Independent ACCEPT reviews each reconstructed commit against its reference
and the project contract before full validation. An identical final tree
does not establish correct ownership. Known wrong assignments must block
readiness. Any change to the delivered history requires fresh qualification,
even on an identical tree.

### When to expect the full run

1. IMPLEMENT continues while engineering work remains. It can checkpoint a useful slice or retain new evidence. No independent review or full profile is due for that slice.
2. Once the whole update is ready, independent ACCEPT reviews the shaped candidate, focused checks and exact recipe. Findings return to IMPLEMENT. Missing focused evidence can be supplied on the same candidate.
3. After readiness PASS, the controller runs the full profile. Only the controller launches it. The same reviewer checks the actual receipt and any changed premises against the whole approved scope, reusing the earlier assessment. Final PASS and protected local promotion are still required.

On an ordinary target run, a complete red result returns to IMPLEMENT. A fork repair requires review of the changed candidate and a new full result. If an upstream failure still blocks delivery under the approved scope, preserve the evidence and HOLD. Neither role repairs upstream defects.

An unchanged tree gets at most one autonomous retry. IMPLEMENT must supply a new successful focused command and explain how its result bears on the specific failure. Use the approved operation directly in the affected working directory on a prepared candidate. A successful pipeline can hide an earlier failure. Independent ACCEPT selects the specific `retry_check` and explains the changed evidence before the controller repeats the profile. A later request for evidence alone can reuse a sufficient accepted receipt.

If the full red receipt is complete and actual focused reference comparisons
may establish the failures as inherited, prefer `forksync directed resume --run-id <id> --review-inherited-red <comparison.zip>` over another unchanged full run. This explicitly authorizes independent assessment, not automatic acceptance. The exact candidate and receipt are reused, and the independent reviewer must account for every observed failure and any material coverage gap. Do not combine it with retry or engineering-context amendments.

If the retry is spent but new evidence materially changes the qualification premise,
retain the batch and use `forksync directed resume --run-id <id> --retry-validation --engineering-context <new-note.md>`.
This is an explicit authorization for one more controller run on the exact red
candidate, subject to a fresh successful focused native check, independent
readiness and all existing budgets. The note must be new, and no effect may be
pending. Do not repeat this option without new evidence; after interruption use
ordinary resume. No waiver or automatic counter reset is implied.

If you set a model turn limit, leave one turn after readiness for the final verdict. When readiness uses the last available turn, the controller stops before spending a full run.

This order applies to new batches. Resume preserves the order frozen at admission. Ordinary target runs require green. Explicit configurations retain their [separate inherited-red rules](contracts/validation-receipt.md). See the [trial outcome](research.md#ten-commit-trial-outcome-2026-12-18) and the [earlier retry audit](research.md#full-profile-readiness-audit-2026-12-18).

### What closes a runtime finding

New batches use [ACCEPT v8](contracts/operation-results.md#runtime-citations-with-accept-v8).
The reviewer marks execution-dependent findings and can pin stable lines
that the project emits on success. Pin the actual foreground commands
and working directories or exact full-profile lane IDs for those controls.
When the lines or operations are unknown, IMPLEMENT can identify them
during repair. Check `resolution_bases` before running a probe. Use its
working directory directly, keeping each invocation separate. Repeated
matching checks are usable. Reading a guide or old log with identical
text cannot stand in for the specified check. A pending lane can justify waiting for
the profile. Final review must still cite the observed controls. For a
recovery rule, check what happened on both sides of the failure boundary.
A green build or lane alone leaves the question open.

The reviewer can run focused checks directly. For missing evidence alone
the reviewer can also return the original finding to IMPLEMENT for checks
on the unchanged candidate. Both paths reuse an applicable complete
receipt. A check from a turn that edited source is useful for engineering.
The reviewer needs an observation on the shaped candidate to close the
runtime question. Source-decisive findings can still close from source.

When auditing a delivery, compare the original question and any pinned
lines with the cited commands and actual output. Check that the selected
results are meaningful, especially if IMPLEMENT proposed them. Inspect
what emitted the lines, the assertions and the product path.
Earlier pinned instruction versions retain their original contracts.

### Choosing the first independent update

Start with the target you want. Inspect the diff, affected fork behavior,
structural moves and validation cost. Ten adjacent commits can be a useful
first comparison. Choose an earlier endpoint when it solves a specific
feasibility problem or delivers independent value. ForkSync handles internal
slices and repairs within a batch.

If the clone already has a HOLD, [reconcile it](#resume-a-held-update)
before starting anything. Changing a frozen target requires
[explicit retirement](#releasing-an-unaccepted-batch-only-with-explicit-authorization)
of the unaccepted batch once eligible.

### Try endpoint advice

With `target` set to the wanted upstream commit ID, preview the local
comparison from a clean maintenance clone. This command uses Git only.

```sh
forksync directed recommend --target "${target:?}" --evidence-only
```

To request one planning turn, omit `--evidence-only`. Check U0 and F0 before
approval. The selected provider can receive history, documents and diffs.
Without local settings you choose an executable and model for this turn.
Add `--candidate COMMIT` to compare an earlier integrated step. For example,
the historical comparison at U0 `2a8604c` and F0 `61ff932d` used
`--target 43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c` with
`--candidate 0440877`. These objects must
exist locally. Use `--json` for a machine-readable report on stdout. Keep
the report private and outside the checkout. Progress and prompts go to stderr.

Inspect the comparison and the actual tradeoff. A useful early checkpoint should complete durable work and isolate a meaningful later task. A recommendation to cross a large reset should explain what would otherwise be discarded and how the implementation can be sliced. See [endpoint advice](../../docs/endpoint-selection/README.md) for column definitions and limits. No migration starts. If you later choose an earlier E, the normal `run --target E` treats E as that run's target. Use the existing explicit configuration path to carry a distinct ultimate T into engineering.

### If there is no plan

Check `forksync status` in the maintenance clone first. Resolve any existing measurement or batch before starting another update.

| Observation | Action |
|---|---|
| `GIT_UNSUPPORTED_CONFIG` naming `core.hookspath` | Verify the selected checkout. `git config --local --show-origin --get core.hooksPath` reads the local setting. Preserve development hooks. Use a separate, suitable ordinary clone. |
| `DIRECTED_INTERRUPTED` at a selection or plan prompt | The update was cancelled before approval. Retry the same target command once the foreground invocation exits. An earlier accepted pair is unchanged. |
| No dedicated clone exists | With a clean source on the intended branch, `git clone --no-hardlinks "$HOME/git/opencode" "$HOME/git/forksync-opencode"` creates one in an unused location. Preserve any existing directory and choose another unused path if needed. |
| `no directed batch` on a fresh clone | Expected on a new clone. The target command handles initialization. This message establishes neither Git eligibility nor runtime readiness. |
| `DIRECTED_SETTINGS_REQUIRED` | Run in a terminal without `--yes` and select OpenCode interactively. A Git clone carries tracked files and objects. It does not restore the directed journal, frozen evidence or local approvals. |
| The selected executable, version, profile, model or configuration differs | Stop before approval. Verify the intended runtime. Keep credentials with OpenCode. A probe config, receipt ZIP or private batch manifest cannot substitute for an approved settings choice. |

## Monitor and recover an update

### Automatic process rechecks

ForkSync switches the maintenance checkout to a work branch. Keep its files,
Git refs and configuration exclusive to the controller and its admitted
writer. Ordinary OpenCode work can continue in other projects.

| Foreground observation | Meaning |
|---|---|
| `Waiting for runtime child PID` or `Identity unavailable` | Leave the command running. The controller [rechecks owned processes](research.md#ordinary-runtime-child-during-first-use-2026-12-17) in the same invocation. |
| `Waiting for private session activity to clear` | The prompt is unsent. Leave the controller running. It rechecks the private service, jobs, processes and checkout within the remaining allowance. |
| `Waiting for owned writers` | [Terminal idle can precede job exit](research.md#modern-target-trial-terminal-idle-with-running-job-2026-12-19). The usual 120-second quiescence limit is an upper bound for an observation. Some pre-dispatch checks can report activity immediately. After a response, verified ongoing work can continue under any explicit turn or active-time limit. |
| `work stopped` and `private runtime idle` | Release was verified at the last HOLD. The private server was retained. Only `private runtime stopped` reports verified shutdown. |
| `Accepted` | [Verify the destination and receipt](#verify-the-result). |

Use `forksync status --json` from another terminal. Look for
`checkpoint_count` (including the draft), `pending_effect_started_at` and
the latest observed activity. A shell may still be listed when the jobs
endpoint lists zero running jobs. During validation, check the latest recipe
notice and process observation. Silence, a vanished PID or an unchanged
output size cannot establish completion. Never kill a process based on a
previous sample. See [the status contract](contracts/cli.md#status-payload-minimum-keys).

For a pending prompt, check `pending_effect.sent` in the read-only status.
With `false`, one turn is reserved. After verified release, resume may send
that same request and incur model costs. With `true`, the prompt may already
have reached OpenCode. Resume reconciles its ID without resending. Later
turns may still cost money. Never infer release from this flag.

On `DIRECTED_ADMISSION_CONFLICT`, preserve the checkout and original
observations. A later idle service cannot authorize use of that response.
Keep the checkout exclusive while work is active or release is unknown.

### Stop and check release

Watch the foreground `run` or `resume` terminal. The elapsed clock starts with this invocation. A waiting line may repeat the last observation. Press **Ctrl+C once** and leave the terminal open through the release report. After a prompt stop, the controller waits for positively observed jobs and owned processes to actually exit within the configured reconciliation window (normally 120 seconds), even if OpenCode already returned an acknowledgement. The engineering deadline does not shorten this cleanup window. From a second terminal in the same checkout, `forksync directed interrupt --json` can signal a verified active controller. Exit 0 from that command confirms signal delivery only.

- **Cancelled before approval** means the foreground command returned `DIRECTED_INTERRUPTED`. No new maintenance work or batch was started. Retry the same target command when ready. An older accepted batch can still appear in status.
- **Work stopped** means the controller verified release within its observation boundary. Check the separate runtime field for shutdown or a retained idle runtime. Inspect the pending effect and next action. Use the [same batch ID](#resume-a-held-update) when ready. A missing terminal record can still HOLD.
- **Still running or unknown** means keep the checkout exclusive. Use `forksync status` and the batch progress log. Inspect the owned session and descendant job inventory or the recipe's retained stderr, exit and lane cleanup evidence. Preserve unknown work and the checkout. For a recorded pending prompt stop, use ordinary `directed resume --run-id <batch-id>` to finish the same scoped stop; it returns HOLD with the observed release, without starting engineering or repeating attempted cancellation requests. If the runtime really is stopped, a further ordinary resume can reconcile the prompt. Once the controller exits, `directed interrupt` cannot reach detached work. Leave your other OpenCode sessions and service running.

A stop does not retire a batch. A completed destination update remains accepted even when checkout return needs resume. See the [release fields](contracts/cli.md#foreground-run-and-resume) and [disposable measurements](research.md#t031-disposable-foreground-verification-2026-12-16).

### Pre-batch measurement recovery versus batch resume

Use `forksync status --json` for the exact state, log path, next action and batch ID where applicable. A successful status command only means the state was read.

| Observation | Action |
|---|---|
| `operation=measurement` and `measurement.state=live` or `starting` | Wait for the foreground measurement or request a stop once. No batch exists yet. |
| `stopped_incomplete` with `recoverable=true` | Inspect the retained log. After confirming release, use the recovery command below or supply an independently verified exact F0 archive. Keep the same target and destination. |
| `DIRECTED_MEASUREMENT_UNRESOLVED`, unknown writers or missing exit proof | Keep the checkout exclusive. Inspect the reported evidence. Do not launch a replacement, edit the journal or clear the state. |

If a batch exists, use [batch recovery](#resume-a-held-update) instead.
For a stopped, recoverable measurement with no reusable receipt, authorize
a fresh attempt explicitly. Set `target` and `destination` to the original
values if this is a new shell. The previous attempt is retained.

```sh
forksync directed run --target "${target:?}" --destination "${destination:?}" --recover-measurement
```

**Known limitation in `5e5b3a8`.** If the stopped recipe emitted an incomplete ZIP, the command above can return `DIRECTED_EVIDENCE_INVALID` before launching a new measurement. Safe process release and complete test evidence are separate facts. A [verified complete replacement ZIP](research.md#first-update-verification-2026-12-17) works after positive release. If you have one, supply its path with `--f0-evidence`. If you need to produce one, use the following only after verifying `stopped_incomplete`, no writers, the same clean F0 and the approved native environment. This fallback runs the full profile and counts as an intervention.

```sh
F0_ZIP="$(python script/n.py)" &&
  forksync directed run --target "${target:?}" --destination "${destination:?}" --f0-evidence "$F0_ZIP"
```

The fallback continues only on exit zero. Keep the selected destination on every pre-batch retry, even when a printed recovery command omits it. Inspect a nonzero result and its archive before deciding on a named repair. Do not retry an unknown outcome. For an explicit configuration, `directed init --config` also requires positive release and explicit `--recover-measurement` to abandon a stopped incomplete attempt.

### Resume a held update

Run these checks from the **original maintenance checkout**. A clone or
pushed Git branch alone cannot restore the controller journal or receipts.

```sh
forksync status --json
git --no-optional-locks status --short --branch
git rev-parse HEAD
```

Use the current `batch_id`, `operation`, `owner`, `pending_effect`, `blocker`
and `next_action`. A lock owner or an active foreground command means wait.
A recorded release describes the last HOLD. Check for current writers before
acting. If work is still running or uncertain, keep the checkout exclusive
and follow [stop and check release](#stop-and-check-release).

#### Prompt and decision issues

A local normalization costs no model turn. For new approvals, a correctable
IMPLEMENT report can trigger **automatic report clarification** after the
checkpoint. No action is needed while it runs. ForkSync sends the rejected
claim and field guidance to the same model binding in a session with all
tools denied. At most two turns are charged within the existing limits.
On new approvals the model confirms the retained report and supplies
only the requested corrections. ForkSync keeps the summary, ownership
assignments and valid notes for review. A changed claim can still stop
the batch. Existing batches keep their approved protocol. A valid first
report adds no clarification turn. A corrected claim still needs independent review. **Ordinary reassessment**
is separate and has the usual role permissions. Check `rejections` and
`pending_effect.recovery` before deciding whether to resume.

| Observation | Next step |
|---|---|
| `DIRECTED_CLARIFICATION_EXHAUSTED` | The report allowance is spent. Inspect the preserved reports. Supply material new engineering context if justified or retire without acceptance. Restart and model changes grant no more attempts. |
| `DIRECTED_CLARIFICATION_UNSAFE` or unexpected permission readback | Preserve the checkout and reconcile session permissions, tools and work before any new dispatch. |
| `DIRECTED_WRITER_ACTIVE` with a pending prompt | Keep the checkout exclusive. Check [current ownership and release](#stop-and-check-release). A counted turn or a pending prompt alone cannot tell you whether OpenCode received it. Preserve the journal and private logs. [The December 22 case](../../docs/writer-admission-2026-12-22.md) stopped before sending. A later empty inventory cannot establish that fact for a different batch. |
| Pending prompt or recorded stop | Preserve the original session and Git identity. [Reconcile that effect](#stop-and-check-release) before launching more work. Never resend the prompt manually. |
| `DIRECTED_RESULT_INCOMPLETE`, no pending effect and work stopped | Check the rejection and report. Check that the clean work branch is at `current_checkpoint.commit` and the destination matches `destination_expected`. Ordinary resume authorizes one new judgment on the retained work. IMPLEMENT is writable. |
| `DIRECTED_ACCEPT_HOLD` or `DIRECTED_IMPLEMENT_HOLD` | Check the reported objection. Independent review needs a specific explanation tied to identified evidence to resolve it. A sufficient unchanged validation receipt can be reused. |
| `DIRECTED_VETO_OPEN` | Check the named resolution and the [runtime evidence](#what-closes-a-runtime-finding). Once writers are released, ordinary resume allows a bounded independent correction. The reviewer can obtain missing observations in that turn. A new full run cannot repair a missing citation. |
| `DIRECTED_DECISION_SUPERSEDED` | Preserve both answers. Only after a settled continuation, verified release and withdrawal of unused permission can a fresh reviewer address it. Follow the actual next action. |
| `DIRECTED_FINALITY_UNKNOWN` | Keep the batch sessions exclusive. Check the private shutdown and native session records. A changed event position or missing original observation blocks reuse of the decision. Repeating the vote cannot repair these facts. |
| `AUTH_ATTRIBUTION_AMBIGUOUS` with `conflicting_export` or `conflicting_history` | Preserve the original observation and the linked conflicting read in `pending_evidence`. A later clean export cannot authorize this attempt, even if the earlier page omitted the prompt. |
| `DIRECTED_CORRECTION_EXHAUSTED` | Stop repeating the same request. Supply material new engineering evidence with `--engineering-context PATH` if appropriate or retire without acceptance once eligible. |
| `GIT_ASSIGNMENT_EMPTY` after an evidence-only retry proposal, no pending effect, work stopped | Do not touch the index or invent an edit. The [stale-stat correction](research.md#ac31884-resumed-stat-only-hold-2026-12-19) requires the exact valid decision, verifiable source, focused evidence and clean candidate. A missing original observation cannot be recreated. Independent review and actual green validation are still required. |

#### Validation and measurement issues

| Observation | Next step |
|---|---|
| No batch ID, `operation=measurement` | Follow [pre-batch recovery](#pre-batch-measurement-recovery-versus-batch-resume). |
| Validation in `preparing` with `launch_possible=false` | Once the controller lock is free, resume the same batch. The recipe has not started. ForkSync rechecks shutdown and admission. A new run can then spend one validation allowance and lead to final review and delivery. |
| `DIRECTED_VALIDATION_EXIT_LOST` | Keep the checkout exclusive. Preserve the process and log evidence. ForkSync cannot replay a possible launch or infer its exit from an archive. This also applies to an older pending intent without a phase. |
| Recipe stopped between commands | ForkSync returns the original evidence to IMPLEMENT after verifying cleanup. For an older HOLD, resume the same batch with the checkout, refs and local Git configuration intact. A repaired candidate still needs independent readiness, full validation and final ACCEPT. |
| Validation timed out | Check the recorded exit, gaps, logs and release. Keep the checkout exclusive while cleanup is unknown. Resume the same batch to check a pending timeout after the writers stop. The run stays charged and incomplete. IMPLEMENT must justify a repair before another full run. If the limit itself is inadequate, the frozen budget still applies. |
| Interrupted validation | Resume after release to reconcile the original evidence. If the actual child exit was lost, preserve the logs and investigate. A ZIP alone cannot establish that exit. If an interrupted validation retained its nonzero child exit, ordinary resume checks the original groups and isolated temporary work scope for live writers. Stop only confirmed remaining validation processes and retry resume; no host reboot is required when local cleanup is established. A verified reboot is an optional fallback (`--confirm-reboot`), not a prerequisite. Restart the exact independently approved qualification. No new migration or acceptance of incomplete coverage. |
| `DIRECTED_VALIDATION_DRIFT` | Read the changed component in the blocker: workspace, refs, or local Git configuration. A clean worktree does not establish unchanged refs or configuration. Preserve the journal and checkout; inspect the retained evidence and reverse only independently verified unintended changes. Hashes alone cannot identify or reconstruct the original entries. Do not fetch, push, change tracking configuration, or start replacement work while the effect remains unresolved. |

#### Resources and destination

| Observation | Next step |
|---|---|
| `DIRECTED_DISK_LOW` or `DIRECTED_DISK_UNKNOWN` | Inspect [disk headroom](contracts/cli.md#local-disk-headroom) for both locations. They may share a volume. Free only confirmed unused space or restore access, then retry the blocked command. |
| `DIRECTED_BUDGET_EXHAUSTED` before promotion | Check the actual destination. Expiry at the original tip prevents a new CAS. If the intent has cleared, explicit retirement remains available. Resume reconciles a CAS that already advanced the ref. |
| Accepted with `return_checkout` pending | Resume that batch to finish checkout return. Preserve the accepted destination. |

#### Resume the same batch

After resolving the blocker on a `--target` batch, enter the exact ID from status. Resume can dispatch new work
and promote an eligible result. For a batch initialized with `--config`,
use the [original configuration](#running-and-recovering-a-batch).

```sh
printf 'Batch ID from forksync status: ' && read -r batch_id &&
forksync directed resume --run-id "${batch_id:?}"
```

Read `rejections` in `status --json` for earlier failures, checkpoint
consequences, evidence paths and recovery outcomes. `stops` keeps the
recorded release at each intervention. Check current activity too.

New turns accept [three JSON forms](contracts/operation-results.md#representation-and-origin).
One terminal object after a blank line needs no human action. A missing
or ambiguous result after completed work is different. Both ordinary role sessions
can run shell commands. Ordinary resume can spend model resources, change
the checkout through engineering, run validation and advance the local
destination. The single reassessment allowance survives a restart. The
[`--recover-prompt` option](contracts/cli.md#bounded-recovery-of-a-sent-implement) concerns a specified acknowledged IMPLEMENT or
its checkpoint. It cannot change a completed rejected result.

#### Historical decisions and provider failures

Existing historical HOLDs stay held. A rejected bare IMPLEMENT under the
old fence rule stays null, including its unapplied proposals. Only a
fresh authorized turn can submit a claim. A rejected or insufficiently
attributed historical ACCEPT cannot authorize a new effect. Sufficient
existing validation can still be reused. Leave the preserved `b-4ca084b1`
specimen untouched.

During clarification, an empty provider failure uses the same two-turn allowance.
For ordinary calls, an empty terminal `provider.no-route` requires no assistant.
`provider.transport` permits at most one empty failed assistant. With
no visible text, tools, interruption, unresolved writer or change to
the checkout or Git state, the controller can retry immediately and after
10 seconds. Each dispatch consumes a new turn. On exhaustion
`DIRECTED_MODEL_UNAVAILABLE` survives restart. Use the reported command
with an authorized available `--replace-model 'role=provider/model#variant'`
if appropriate. An ordinary unchanged resume cannot reset this series.

For an unknown finding reference, the controller retains the
original report and rejects the claim. IDs must match the [dispatched set](contracts/operation-results.md#finding-identities)
exactly. A single mistyped full or short ID can trigger a request for a fresh
list. A bare local ID stays unresolved. Leave the report, journal and finding statuses intact. See the
[observed recovery boundary](research.md#ac31884-finding-id-hold-2026-12-19).

### Releasing an unaccepted batch (only with explicit authorization)

Run `forksync status --json` in the original clone. Confirm the
exact current ID, unchanged destination and clean work checkpoint. Resolve
any pending operation through its original recovery path. Leave other
OpenCode services running. Supply the confirmed `batch_id` and a nonempty
`operator_reason` only after authorizing retirement.

```sh
forksync directed retire --run-id "${batch_id:?}" --reason "${operator_reason:?}" --json
```

If retirement is pending, reconcile the reported blocker and repeat that exact command. Preserve unknown files and all refs. A stop request alone cannot prove shutdown. Check for `retired/done` and the recorded reason before separately authorizing init. Init keeps the same project, destination and U0/F0, even if no accepted row exists. New admissions use the [packaged defaults](contracts/config.md#schema) unless explicitly pinned. No model, validation or promotion runs during retirement.

## Delivery and the next update

### Verify the result

```sh
forksync status --json
git --no-optional-locks status --short --branch
git show -s --format='%H %T %P' HEAD
```

For a completed update, expect `status=accepted`, `operation=done`,
no blocker or pending effect and a clean checkout on the destination.
Match HEAD and its tree to `final_candidate` and `validation_qualification`.
Read the `%H %T %P` output as commit, tree and parent IDs. The first
delivered commit’s only parent must be E. For a series, compare
`git log --reverse --format='%H %T %P %s' "$target..HEAD"` (using E as
`target`) to `final_candidate.series`. Every successor must have just the
previous commit as parent. The validation parent is HEAD’s immediate
parent. Verify `destination_tip` and `accepted_fork` both match HEAD and
`accepted_upstream` matches E. On first delivery the separate source branch stays at F0. A repeat advances the established destination from the previous accepted tip.

Check complete execution, reconciled writers and the actual exit. The
ordinary target path requires zero. For a [permitted nonzero result](contracts/validation-receipt.md#permission-to-assess-a-nonzero-exit),
verify the permission, applicable references and independent assessment
of the retained failures. A prior exception cannot authorize the next batch.

A checkpoint count, readiness PASS or exit zero from `status` alone does
not establish delivery.

### Check the inherited lessons

Compare the delivered Keepers and Seams with F0 and the actual owners in HEAD. The default paths are `docs/fork/keepers.md` and `docs/fork/seams.md`. A fresh clone inherits those files. Proposals and rejected evidence stay in the original private journal. Avoid hand-editing the work branch.

For a review HOLD inspect the [resolution keys](contracts/operation-results.md#runtime-citations-with-accept-v8) and retained reports. A required documentation edit follows ordinary repair and validation. Keep later observations separate from the accepted verdict.

### Check where a branch goes

```sh
git remote get-url --push --all origin
git branch -vv
```

A filesystem path for `origin` points to another local repository. A push
there does not propagate to that repository's GitHub remote. Check the
recipient separately before any authorized publication. ForkSync itself
delivers locally. Setting upstream tracking can change Git refs and local
configuration, so leave them alone while an effect is unresolved.

If you already pushed after verified writer release, ordinary resume can
distinguish a change confined to `refs/remotes/` in new observations. Local
configuration changes (including those made by `push -u`), tags, local
branches and retained refs remain protected. Older observations contain
only the full refs digest and still require an exact match.

### Repeat maintenance

From the clean accepted tip in the same repository, choose a local descendant of the accepted upstream. Set `target` to the full ID or an unambiguous abbreviation. A normal interactive repeat asks for plan approval.

```sh
forksync directed run --target "${target:?}"
```

ForkSync selects the accepted batch even if a later experiment was retired.
The recorded endpoint becomes U0 and the delivered tip becomes F0. The
previous delivered commits become the next reference series automatically.
To change that choice, supply a new list or `--series single` for one net commit.
It reuses the accepted receipt with its real exit and assessment, effective
model bindings, profile, configuration and limits. It reads the tracked
knowledge and recipe at the delivered tip. A previously authorized nonzero
receipt can qualify that exact starting fork. The permission to accept a
failure does **not** carry over.

An explicit nonempty `--scope` authorizes a repeat without another prompt.
Use `--mandatory-repair` for specific required work and `--engineering-context`
for supporting evidence. Keep the recorded destination and upstream base.
Repeat runs reject `--measure-f0` and alternate F0 archives.

### Next update after product commits

A changed fork tip needs its own baseline. Leave the old maintenance clone
and its journal intact. Start a development branch from the delivered commit
in the development repository, make and test your changes, and commit the
updated project knowledge and validation recipe with them.

Use the previous delivery's `accepted_upstream` (E) as the expected U0
when the product commits build on that delivery. If you reorganized the
history, verify the intended common base first. Choose a later upstream
commit as T. Both IDs may be unambiguous hexadecimal prefixes.

With ForkSync active, run this block in a new terminal. It clones the
committed branch from `~/git/opencode` and leaves the shell in the new
clone. Make sure the wanted upstream history is available from that
repository. Check [notification settings](contracts/cli.md#completion-notifications)
before starting.

```sh
printf 'Committed product branch: ' && read -r branch &&
printf 'Expected upstream base ID: ' && read -r upstream &&
printf 'New upstream target ID: ' && read -r target &&
printf 'Local destination branch: ' && read -r destination &&
repo="$HOME/git/opencode" &&
fork=$(git -C "$repo" rev-parse --verify "refs/heads/${branch:?}") &&
checkout=$(mktemp -d "$HOME/git/forksync-opencode-next.XXXXXX") &&
printf 'Maintenance checkout: %s\n' "$checkout" &&
git clone --no-hardlinks --branch "$branch" "$repo" "$checkout" &&
cd "$checkout" &&
(
  set -e
  resolve_commit_id() {
    oid=$(git rev-parse --disambiguate="$1") || return 1
    if [ -z "$oid" ] || [ "$(git cat-file -t "$oid" 2>/dev/null)" != commit ]; then
      printf 'Expected one local commit for %s. Check the ID and upstream history.\n' "$1" >&2
      return 1
    fi
    printf '%s\n' "$oid"
  }
  base=$(resolve_commit_id "${upstream:?}")
  target=$(resolve_commit_id "${target:?}")
  git --no-optional-locks status --short --branch
  if [ "$(git rev-parse HEAD)" != "$fork" ]; then
    printf 'The product tip changed during cloning. Verify %s before retrying.\n' "$branch" >&2
    exit 1
  fi
  if [ "$target" = "$base" ]; then
    printf 'Choose a target newer than the expected base.\n' >&2
    exit 1
  fi
  bases=$(git merge-base --all HEAD "$target") || {
    printf 'Could not find a common base. Check the upstream history.\n' >&2
    exit 1
  }
  if [ "$bases" != "$base" ]; then
    printf 'Expected only %s. Git found these common bases\n%s\n' "$base" "$bases" >&2
    exit 1
  fi
  forksync directed run --checkout "$checkout" --upstream "$base" \
    --target "$target" --destination "${destination:?}"
)
```

If an ID is missing, fetch the intended upstream history from a trusted
source and recheck the IDs. If Git reports multiple common bases, inspect
the history and [select the base explicitly](contracts/cli.md#target-admission).
Approve only if the plan shows the new checkout, your product tip as F0,
the expected U0, the wanted E = T and the intended destination. The old
receipt cannot qualify a different tree. Add `--measure-f0` to the run
command if you need a measurement of the new baseline.

## Explicit configuration and diagnostics

### Running and recovering a batch

Set `DIRECTED_CONFIG` to the absolute path of the approved
[configuration file](contracts/config.md#schema) outside the checkout and
`FORK_CHECKOUT` to the maintenance clone. This workflow needs a qualified
F0, approved scope and selected executable and profile. Include any mandatory
baseline repair in that scope. Supply endpoint evidence where required by
the authority or a material claim. See the [reference rules](contracts/validation-receipt.md#acceptance-and-reference-evidence-fr-011012).

Keep the clone exclusive while ForkSync or its admitted writers may still
write, including during HOLD. This relies on operator control of the clone.
ForkSync cannot isolate an indistinguishable concurrent write.

For a fresh batch, initialize once. If a batch exists, check its status first.

```sh
forksync directed init --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

Only after init reports a prepared batch (exit 1), start the run.

```sh
forksync directed run --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

For an existing batch, observe without dispatching work.

```sh
forksync status --checkout "$FORK_CHECKOUT" --json
```

To continue the same authorized update after reconciliation, use the original configuration.

```sh
forksync directed resume --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

If the interval is unsuitable, preserve the original checkout and session. Retirement requires the exact batch ID, an explicit reason, reconciled effects, a clean checkpoint and verified writer shutdown. Do not change a frozen endpoint in place. See [FR-019](spec.md) and the [CLI contract](contracts/cli.md).

When new engineering evidence calls readiness into question, set `note` to a
nonempty UTF-8 file and `batch_id` to the current ID. Use the following
command in place of plain resume.

```sh
forksync directed resume --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" \
  --run-id "$batch_id" --engineering-context "$note" --json
```

Resubmitting identical bytes is safe. The controller reconciles existing effects and checkpoints attributable work before reassessment. Read the [CLI contract](contracts/cli.md#engineering-evidence-and-progress) for dispatch, CAS and terminal-state behavior. Watch stderr or the retained batch progress log. JSON stdout remains a single result.

Run and resume return exit 0 on accepted completion and exit 3 on HOLD.
[Verify the result](#verify-the-result) before using the destination.

### Native runtime diagnostics

Leave the batch sessions to ForkSync. The private server will stop before
reviewed validation, restart for final review with the same sessions, and
stop again before promotion. Other sessions can continue. The qualified
OpenCode build exposes v2 session events, execution claims and pending
wakes in the selected database. Unsupported storage or uncertain shutdown
prevents dependent work. See the [closure checks](data-model.md#closing-the-private-generation).

Select the independent executable outside the maintained checkout and the existing authorized native profile. `opencode --tls-ca-mode=bundled debug paths` reports the actual native paths; no managed service is required. Pin the executable hash/version and explicit `runtime.profile` paths. Keep the same native data/state/cache roots (including refresh locks), with private instance config and TMPDIR. Other projects can use the same profile. ForkSync verifies its own listener, exact open database, session and job inventory, process family and authenticated idle PTY helper. Do not copy credential stores or configure/login to a managed service.

Optional `forksync directed probe --config <directed.json> --checkout <path> --json` can diagnose native problems with retained evidence and clean shutdown. Do not run it merely to create a PASS receipt. Actual native session/role/model readback, attributed turn and writer reconciliation apply on real dispatch. The observed standalone-profile turn is recorded in [the experiment log](../../docs/v0.2-experiment/coordination.md). That turn alone cannot establish full product engineering or ACCEPT.

## Historical example

### OpenCode ten-commit trial

The [original attempt](research.md#ten-commit-trial-outcome-2026-12-18)
held at F0 `fe50b73`. A [separate run](research.md#accepted-ten-commit-update-2026-12-18)
from `fb2bd8f` delivered `c6b8f73` on `2a8604c` in 47m03s. The
[trial setup and commands](../../docs/v0.2-experiment/ten-commit-trial.md)
depend on those exact historical inputs. For a current update choose the
actual fork tip and [wanted endpoint](#choosing-the-first-independent-update).

### Verify the trial result

See the [recorded identities and verification commands](../../docs/v0.2-experiment/ten-commit-trial.md#verify-the-trial-result)
and the [engineering review](opencode-first-10.md#accepted-update-review).
