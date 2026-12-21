# Quickstart: Directed Maintenance Validation Guide

- **New update** — [install and run](#operator-quickstart-first-update-from-a-prepared-fork) or [compare endpoints](#try-endpoint-advice).
- **Running or held** — [check release](#stop-and-check-release), [resume a batch](#resume-a-held-update) or [recover a pre-batch measurement](#pre-batch-measurement-recovery-versus-batch-resume).
- **Delivered** — [verify the result](#verify-the-result), [repeat](#repeat-maintenance) or [use new product commits](#next-update-after-product-commits).
- **Development** — [validation scenarios](#prerequisites), [explicit configuration](#running-and-recovering-a-batch) and the [historical ten-commit trial](#opencode-ten-commit-trial).

## Operator quickstart: first update from a prepared fork

**Already installed in `~/git/forksync/.venv`?** Skip installation. In a new terminal, activate it once with `source "$HOME/git/forksync/.venv/bin/activate"` to use `forksync` directly. The launch block below also works without activation.

For a first installation with `python` at 3.15 or later, create a project environment. This works with a Homebrew-managed interpreter that refuses a system install (`externally-managed-environment`). Leave that protection enabled.

```sh
python -m venv "$HOME/git/forksync/.venv" &&
"$HOME/git/forksync/.venv/bin/python" -m pip install --editable "$HOME/git/forksync" &&
"$HOME/git/forksync/.venv/bin/forksync" directed run --help
```

Use an ordinary maintenance clone on the committed fork branch. Keep any
checkout with unresolved work intact. The example assumes macOS, Git 2.40+
and the [tracked fork inputs and trusted OpenCode profile](contracts/config.md#who-supplies-each-input).
If the clone already has a batch, [check status first](#resume-a-held-update).
For a new update, choose a local upstream commit and a separate destination
branch. To compare endpoints first, use [endpoint advice](#try-endpoint-advice).

```sh
cd "$HOME/git/forksync-opencode" &&
printf 'Upstream commit ID: ' && read -r target &&
printf 'Local destination branch: ' && read -r destination &&
"$HOME/git/forksync/.venv/bin/forksync" directed run \
  --target "${target:?}" --destination "${destination:?}"
```

Each fresh clone starts independently. For a new update the CLI prepares the plan without a separate `init` or JSON
file. Check the proposed fork tip (F0), its common upstream base (U0), the
selected endpoint and target (E = T), local destination and scope. Decline
unexpected choices. If Git cannot resolve the commit, fetch the intended
upstream history into this clone before retrying.

### First use without a settings file

1. **Executable.** Select a trusted native build outside the maintenance
   clone. For a local clone of `~/git/opencode` on Apple Silicon, ForkSync
   looks for [the native build](https://github.com/DmytroOrlov/opencode/blob/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7/packages/cli/script/build.ts)
   at `~/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode`, then
   checks PATH. Press Enter if the displayed path is correct or enter its
   absolute path. ForkSync checks `--version` and records the executable hash.
2. **Model.** Press Enter for `opencode-go/muse-ember-1.1#max` or supply
   another `provider/model#variant`. Use the selected executable's `models`
   command to check availability. The default uses the OpenCode Go allowance.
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

### Automatic process rechecks

ForkSync switches the maintenance checkout to a work branch. Keep its files,
Git refs and configuration exclusive to the controller and its admitted
writer. Ordinary OpenCode work can continue in other projects.

| Foreground observation | Meaning |
|---|---|
| `Waiting for runtime child PID` or `Identity unavailable` | Leave the command running. The controller [rechecks owned processes](research.md#ordinary-runtime-child-during-first-use-2026-12-17) in the same invocation. |
| `Waiting for owned writers` | [Terminal idle can precede job exit](research.md#modern-target-trial-terminal-idle-with-running-job-2026-12-19). Pre-dispatch quiescence is bounded, normally at 120 seconds. After a response, verified ongoing work can continue under any explicit turn or active-time limit. |
| `work stopped` and `private runtime idle` | Release was verified at the last HOLD. The private server was retained. Only `private runtime stopped` reports verified shutdown. |
| `Accepted` | [Verify the destination and receipt](#verify-the-result). |

Use `forksync directed status --json` from another terminal. Look for
`checkpoint_count` (including the draft), `pending_effect_started_at` and
the latest observed activity. A shell may still be listed when the jobs
endpoint lists zero running jobs. During validation, check the latest recipe
notice and process observation. Silence, a vanished PID or an unchanged
output size cannot establish completion. Never kill a process based on a
previous sample. See [the status contract](contracts/cli.md#status-payload-minimum-keys).

### Resume a held update

Run these checks from the **original maintenance checkout**. A clone or
pushed Git branch alone cannot restore the controller journal or receipts.

```sh
forksync directed status --json
git --no-optional-locks status --short --branch
git rev-parse HEAD
```

Use the current `batch_id`, `operation`, `owner`, `pending_effect`, `blocker`
and `next_action`. A lock owner or an active foreground command means wait.
A recorded release describes the last HOLD. Check for current writers before
acting. If work is still running or uncertain, keep the checkout exclusive
and follow [stop and check release](#stop-and-check-release).

| Observation | Next step |
|---|---|
| `DIRECTED_RESULT_INCOMPLETE`, no pending effect and work stopped | Check the rejection and report. Check that the clean work branch is at `current_checkpoint.commit` and the destination matches `destination_expected`. Ordinary resume authorizes one new judgment on the retained work. IMPLEMENT is writable. |
| `DIRECTED_ACCEPT_HOLD` or `DIRECTED_IMPLEMENT_HOLD` | Check the reported objection. Independent review needs a specific explanation tied to identified evidence to resolve it. A sufficient unchanged validation receipt can be reused. |
| `DIRECTED_DECISION_SUPERSEDED` | Preserve both answers. Only after a settled continuation, verified release and withdrawal of unused permission can a fresh reviewer address it. Follow the actual next action. |
| `DIRECTED_FINALITY_UNKNOWN` | Keep the batch sessions exclusive. Check the private shutdown and native session records. A changed event position or missing original observation blocks reuse of the decision. Repeating the vote cannot repair these facts. |
| `AUTH_ATTRIBUTION_AMBIGUOUS` with `conflicting_export` or `conflicting_history` | Preserve the original observation and the linked conflicting read in `pending_evidence`. A later clean export cannot authorize this attempt, even if the earlier page omitted the prompt. |
| Validation in `preparing` with `launch_possible=false` | Once the controller lock is free, resume the same batch. The recipe has not started. ForkSync rechecks shutdown and admission. A new run can then spend one validation allowance and lead to final review and delivery. |
| `DIRECTED_VALIDATION_EXIT_LOST` | Keep the checkout exclusive. Preserve the process and log evidence. ForkSync cannot replay a possible launch or infer its exit from an archive. This also applies to an older pending intent without a phase. |
| `DIRECTED_BUDGET_EXHAUSTED` before promotion | Check the actual destination. Expiry at the original tip prevents a new CAS. If the intent has cleared, explicit retirement remains available. Resume reconciles a CAS that already advanced the ref. |
| `DIRECTED_CORRECTION_EXHAUSTED` | Stop repeating the same request. Supply material new engineering evidence with `--engineering-context PATH` if appropriate or retire without acceptance once eligible. |
| `GIT_ASSIGNMENT_EMPTY` after an evidence-only retry proposal, no pending effect, work stopped | Do not touch the index or invent an edit. The [stale-stat correction](research.md#ac31884-resumed-stat-only-hold-2026-12-19) requires the exact valid decision, verifiable source, focused evidence and clean candidate. A missing original observation cannot be recreated. Independent review and actual green validation are still required. |
| Pending prompt or recorded stop | Preserve the original session and Git identity. [Reconcile that effect](#stop-and-check-release) before launching more work. Never resend the prompt manually. |
| Recipe stopped between commands | ForkSync returns the original evidence to IMPLEMENT after verifying cleanup. For an older HOLD, resume the same batch with the checkout, refs and local Git configuration intact. A repaired candidate still needs independent readiness, full validation and final ACCEPT. |
| Validation timed out | Check the recorded exit, gaps, logs and release. Keep the checkout exclusive while cleanup is unknown. Resume the same batch to check a pending timeout after the writers stop. The run stays charged and incomplete. IMPLEMENT must justify a repair before another full run. If the limit itself is inadequate, the frozen budget still applies. |
| Interrupted validation | Resume after release to reconcile the original evidence. If the actual child exit was lost, preserve the logs and investigate. A ZIP alone cannot establish that exit. If an interrupted validation retained its nonzero child exit, ordinary resume checks the original groups and isolated temporary work scope for live writers. Stop only confirmed remaining validation processes and retry resume; no host reboot is required when local cleanup is established. A verified reboot is an optional fallback (`--confirm-reboot`), not a prerequisite. Restart the exact independently approved qualification. No new migration or acceptance of incomplete coverage. |
| `DIRECTED_VALIDATION_DRIFT` | Read the changed component in the blocker: workspace, refs, or local Git configuration. A clean worktree does not establish unchanged refs or configuration. Preserve the journal and checkout; inspect the retained evidence and reverse only independently verified unintended changes. Hashes alone cannot identify or reconstruct the original entries. Do not fetch, push, change tracking configuration, or start replacement work while the effect remains unresolved. |
| `DIRECTED_DISK_LOW` or `DIRECTED_DISK_UNKNOWN` | Inspect [disk headroom](contracts/cli.md#local-disk-headroom) for both locations. They may share a volume. Free only confirmed unused space or restore access, then retry the blocked command. |
| No batch ID, `operation=measurement` | Follow [pre-batch recovery](#pre-batch-measurement-recovery-versus-batch-resume). |
| Accepted with `return_checkout` pending | Resume that batch to finish checkout return. Preserve the accepted destination. |

For a batch started with `--target`, once the reported condition allows
continuation, enter the exact ID from status. Resume can dispatch new work
and promote an eligible result. For a batch initialized with `--config`,
use the [original configuration](#running-and-recovering-a-batch).

```sh
printf 'Batch ID from directed status: ' && read -r batch_id &&
forksync directed resume --run-id "${batch_id:?}"
```

Read `rejections` in `status --json` for earlier failures, checkpoint
consequences, evidence paths and recovery outcomes. `stops` keeps the
recorded release at each intervention. Check current activity too.

New turns accept [three JSON forms](contracts/operation-results.md#representation-and-origin).
One terminal object after a blank line needs no human action. A missing
or ambiguous result after completed work is different. Both native profiles
can run shell commands. Ordinary resume can spend model resources, change
the checkout through engineering, run validation and advance the local
destination. The single reassessment allowance survives a restart. The
`--recover-prompt` option concerns a specified acknowledged IMPLEMENT or
its checkpoint. It cannot change a completed rejected result.

Existing historical HOLDs stay held. A rejected bare IMPLEMENT under the
old fence rule stays null, including its unapplied proposals. Only a
fresh authorized turn can submit a claim. A rejected or insufficiently
attributed historical ACCEPT cannot authorize a new effect. Sufficient
existing validation can still be reused. Leave the preserved `b-4ca084b1`
specimen untouched.

An empty terminal `provider.no-route` requires no assistant.
`provider.transport` permits at most one empty failed assistant. With
no visible text, tools, interruption, unresolved writer or change to
the checkout or Git state, the controller can retry immediately and after
10 seconds. Each dispatch consumes a new turn. On exhaustion
`DIRECTED_MODEL_UNAVAILABLE` survives restart. Use the reported command
with an authorized available `--replace-model 'role=provider/model#variant'`
if appropriate. An ordinary unchanged resume cannot reset this series.

For `implementation cites unknown findings`, the controller retains the
original report and rejects the claim. IDs must match the [dispatched set](contracts/operation-results.md#finding-identities)
exactly. Leave the report, journal and finding statuses intact. See the
[observed recovery boundary](research.md#ac31884-finding-id-hold-2026-12-19).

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

### If there is no plan

Check `forksync directed status` in the maintenance clone first. Resolve any existing measurement or batch before starting another update.

| Observation | Action |
|---|---|
| `GIT_UNSUPPORTED_CONFIG` naming `core.hookspath` | Verify the selected checkout. `git config --local --show-origin --get core.hooksPath` reads the local setting. Preserve development hooks. Use a separate, suitable ordinary clone. |
| `DIRECTED_INTERRUPTED` at a selection or plan prompt | The update was cancelled before approval. Retry the same target command once the foreground invocation exits. An earlier accepted pair is unchanged. |
| No dedicated clone exists | With a clean source on the intended branch, `git clone --no-hardlinks "$HOME/git/opencode" "$HOME/git/forksync-opencode"` creates one in an unused location. Preserve any existing directory and choose another unused path if needed. |
| `no directed batch` and the older suggestion to run `init` | Expected on a new clone. The target command handles initialization. This message establishes neither Git eligibility nor runtime readiness. |
| `DIRECTED_SETTINGS_REQUIRED` | Run in a terminal without `--yes` and select OpenCode interactively. A Git clone carries tracked files and objects. It does not restore the directed journal, frozen evidence or local approvals. |
| The selected executable, version, profile, model or configuration differs | Stop before approval. Verify the intended runtime. Keep credentials with OpenCode. A probe config, receipt ZIP or private batch manifest cannot substitute for an approved settings choice. |

### Pre-batch measurement recovery versus batch resume

Use `forksync directed status --json` for the exact state, log path, next action and batch ID where applicable. A successful status command only means the state was read.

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

### Stop and check release

Watch the foreground `run` or `resume` terminal. The elapsed clock starts with this invocation. A waiting line may repeat the last observation. Press **Ctrl+C once** and leave the terminal open through the release report. After a prompt stop, the controller waits for positively observed jobs and owned processes to actually exit within the configured reconciliation window (normally 120 seconds), even if OpenCode already returned an acknowledgement. The engineering deadline does not shorten this cleanup window. From a second terminal in the same checkout, `forksync directed interrupt --json` can signal a verified active controller. Exit 0 from that command confirms signal delivery only.

- **Cancelled before approval** means the foreground command returned `DIRECTED_INTERRUPTED`. No new maintenance work or batch was started. Retry the same target command when ready. An older accepted batch can still appear in status.
- **Work stopped** means the controller verified release within its observation boundary. Check the separate runtime field for shutdown or a retained idle runtime. Inspect the pending effect and next action. Use the [same batch ID](#resume-a-held-update) when ready. A missing terminal record can still HOLD.
- **Still running or unknown** means keep the checkout exclusive. Use `directed status` and the batch progress log. Inspect the owned session and descendant job inventory or the recipe's retained stderr, exit and lane cleanup evidence. Preserve unknown work and the checkout. For a recorded pending prompt stop, use ordinary `directed resume --run-id <batch-id>` to finish the same scoped stop; it returns HOLD with the observed release, without starting engineering or repeating attempted cancellation requests. If the runtime really is stopped, a further ordinary resume can reconcile the prompt. Once the controller exits, `directed interrupt` cannot reach detached work. Leave your other OpenCode sessions and service running.

A stop does not retire a batch. A completed destination update remains accepted even when checkout return needs resume. See the [release fields](contracts/cli.md#foreground-run-and-resume) and [disposable measurements](research.md#t031-disposable-foreground-verification-2026-12-16).

### Verify the result

```sh
forksync directed status --json
git --no-optional-locks status --short --branch
git show -s --format='%H %T %P' HEAD
```

For a completed target run, expect `status=accepted`, `operation=done`,
no blocker or pending effect and a clean checkout on the destination.
Match HEAD and its tree to `final_candidate` and `validation_qualification`.
Check complete execution, reconciled writers and exit zero. The delivered
commit has the selected endpoint as its sole parent. The source stays at F0.
A checkpoint count, readiness PASS or exit zero from `status` alone does
not establish delivery.

### Try endpoint advice

Use a clean maintenance clone with the prepared fork at its branch tip. Preserve any clone with an unresolved batch. This example compares the former 16-step target against a frozen later upstream horizon. It deliberately leaves the release candidates for ForkSync to discover. It requires both Git objects locally.

```sh
forksync directed recommend --target 43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c --candidate 0440877
```

Check U0 and F0 before approving the one planning turn. The historical example used `2a8604c` and `61ff932d`. The default model is Ember 1.1 max on interactive first use. The command uses local settings when available. Otherwise it asks for the executable and model for this turn. Approval allows the selected provider to see the supplied history, documents and diffs. Use `--evidence-only` to stay local. Add `--json` for a machine-readable report on stdout. Keep that report outside the checkout and treat it as private. Progress and prompts go to stderr.

Inspect the comparison and the actual tradeoff. A useful early checkpoint should complete durable work and isolate a meaningful later task. A recommendation to cross a large reset should explain what would otherwise be discarded and how the implementation can be sliced. See [endpoint advice](../../docs/endpoint-selection/README.md) for column definitions and limits. No migration starts. If you later choose an earlier E, the normal `run --target E` treats E as that run's target. Use the existing explicit configuration path to carry a distinct ultimate T into engineering.

## Prerequisites
- Python ≥ 3.15 (`pyproject.toml`), git ≥ 2.40. The controller uses the standard library.
- Use local packaging tools only where their behavior changed; retain sufficient installed-package evidence for unchanged instruction resources.
- Target changed public-path controls, then run `PYTHONPATH=src:. python3 -m unittest discover -s tests/directed -t . -v` once with live opt-ins disabled. Include affected reused-mechanism tests; preserve existing baseline outcomes and skips. Unrelated legacy environment/runtime pins are not a delivery gate.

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
| A2 | Mechanical-only (`skip_implement:true`, clean draft) | readiness review precedes full validation and final ACCEPT. FINDINGS still dispatches IMPLEMENT |
| A3 | Intermediate-purpose PASS | zero ref movement; gate blocker names purpose |
| A4 | Stale PASS after repair | old verdict cannot promote new commit |
| A5 | FINDINGS loop | findings verbatim in next IMPLEMENT batch-state; addressed is not closed; explicit independent closure on repaired exact candidate; omitted previous finding blocks; stale or mislabelled final purpose cannot promote |
| A6 | Plan-only / missing envelope IMPLEMENT | turn incomplete HOLD; completed attributable edits retained as checkpoint, never promoted |
| A6a | Unknown finding after an attributable edit | HOLD preserves the report and checkpoint. A fresh valid response, independent readiness, complete validation and final ACCEPT are required for promotion. See [the regression](../../tests/directed/test_findings_loop.py). |
| A7 | Previous-turn ACCEPT text | rejected as current-turn result (port of `test_prior_turn_cannot_satisfy_current_request`) |
| A8 | Lost prompt ack (fake records message, raises) | resume reconciles same `prompt_message_id`; prompt count == 1; apparent absent history+idle while delayed POST can still admit must HOLD, no second prompt |
| A9 | Interrupt ack, writer still active | no checkpoint, no rollback, HOLD; retain batch instance/database, reconcile previous writer before resuming; checkpoint only attributable completed work |
| A10 | Unknown work at rollback | operator file preserved byte-exact; HOLD (port of `test_rollback_restores_attribution_and_holds_unknown_work`) |
| A11 | Crash after destination CAS (raise after CAS, before record) | restart completes only that promotion effect; ref moved exactly once |
| A12 | Ref observations old / intended / third | retry-without-claim / complete / HOLD-preserved (ports of the three M2 recovery cases) |
| A13 | Cumulative consumption | abandoned attempt + resume + model replacement retain counters; measurement-only passes former ceilings; explicit cap exhausts before new dispatch; no lost-effect replay |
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

Expected: `PYTHONPATH=src:. python3 -m unittest discover -s tests/directed -t . -v`
executes nonzero tests with all supported synthetic scenarios passing. The
historical indistinguishable concurrent-writer control stays explicitly
skipped under the exclusive-checkout premise. Live-gated skips carry no
native compatibility evidence.
Destination advancement occurs only in the explicitly authorized positive
paths (including A14); every negative case asserts exact unchanged ref.
Retain original native and Git regression controls.

### Decision qualification on a disposable checkout

The ordinary discovery gate covers scripted sessions. The extra command
below exercises the actual selected executable and supervisor with disposable
settings, a loopback provider and no real provider credentials. It also
tests two simulated contradictory reads at the controller interface, kept
separate from the native behavior cases. Substitute the
absolute path of the approved binary. Keep the two Telegram variables
unset throughout development.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
PYTHONPATH=src:. PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0 \
  FORKSYNC_NATIVE_TEST=/absolute/path/to/opencode \
  .venv/bin/python -m unittest -v tests.directed.native_qualification
```

## B. Native runtime (optional diagnostics, not admission authority)

Leave the batch sessions to ForkSync. The private server will stop before
reviewed validation, restart for final review with the same sessions, and
stop again before promotion. Other sessions can continue. The qualified
OpenCode build exposes v2 session events, execution claims and pending
wakes in the selected database. Unsupported storage or uncertain shutdown
prevents dependent work. See the [closure checks](data-model.md#closing-the-private-generation).

Select the independent executable outside the maintained checkout and the existing authorized native profile. `opencode --tls-ca-mode=bundled debug paths` reports the actual native paths; no managed service is required. Pin the executable hash/version and explicit `runtime.profile` paths. Keep the same native data/state/cache roots (including refresh locks), with private instance config and TMPDIR. Other projects can use the same profile. ForkSync verifies its own listener, exact open database, session and job inventory, process family and authenticated idle PTY helper. Do not copy credential stores or configure/login to a managed service.

Optional `forksync directed probe --config <directed.json> --checkout <path> --json` can diagnose native problems with retained evidence and clean shutdown. Do not run it merely to create a PASS receipt. Actual native session/role/model readback, attributed turn and writer reconciliation apply on real dispatch. The observed standalone-profile turn is recorded in [the experiment log](../../docs/v0.2-experiment/coordination.md). That turn alone cannot establish full product engineering or ACCEPT.

### Releasing an unaccepted batch (only with explicit authorization)

Read `forksync directed status --checkout "$checkout" --json`. Confirm the exact current ID, unchanged destination and clean work checkpoint. Resolve any earlier pending operation through its original recovery path. Leave other OpenCode services running. Resolve only ForkSync-owned writers.

```sh
forksync directed retire --checkout "$checkout" --run-id "$batch_id" --reason "$operator_reason" --json
```

If retirement is pending, reconcile the reported blocker and repeat that exact command. Preserve unknown files and all refs. A stop request alone cannot prove shutdown. Check for `retired/done` and the recorded reason before separately authorizing init. Init keeps the same project, destination and U0/F0, even if no accepted row exists. Omit instruction overrides to use IMPLEMENT v5 and ACCEPT v4. No model, validation or promotion runs during retirement.

## C. First real migration (product usefulness, SC-005)

### Repeat maintenance

From the clean accepted tip in the same repository, choose a local descendant of the accepted upstream. Set `target` to the full ID or an unambiguous abbreviation. A normal interactive repeat asks for plan approval.

```sh
forksync directed run --target "${target:?}"
```

The controller reuses the accepted delivery's exact green receipt, effective authorized models, profile, configuration and limits. It reloads tracked knowledge and the recipe at the accepted fork. A later retired experiment cannot supply a different baseline. No external JSON or separate init is needed.

For existing automation, an explicit nonempty `--scope` on a repeat authorizes that scope without another prompt. Use `--mandatory-repair` to include specific required work and `--engineering-context` for supporting evidence. The target path rejects destination changes, upstream rebinding, `--measure-f0` and alternate F0 archives on repeats. Repeat updates already avoid a second full F0 run by reusing the preceding accepted final receipt (including independently assessed permitted inherited red); the new deferral saves time for a first-use checkout without such a receipt. Changed settings or an exceptional policy require the explicit workflow within the recorded pair and destination constraints.

### Next update after product commits

Reuse the delivered fork as a real development base. The [accepted ten-commit update](research.md#accepted-ten-commit-update-2026-12-18) has accepted fork `c6b8f73543c45938ebbc07257be615aa2c3166f6` and upstream `2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491`. Its receipt qualifies that exact tree.

In the development repository, create a product branch from the delivered `forksync/first-10` branch (the operator already pushed it to this local repository).

```sh
git -C "$HOME/git/opencode" switch -c product/next forksync/first-10
```

Develop, test and commit the wanted product changes there. Keep the fork contract, keepers, seams, constitution and validation authority aligned with those changes, including the actual native recipe. The old accepted branch and its journal need no mutation. After committing the product changes, run the following block. Enter a wanted upstream commit ID from the newer upstream history. The target must be a strict descendant of the accepted upstream and available locally or through the source repository/upstream.

```sh
(
  set -e
  fs="$HOME/git/forksync"
  source_repo="$HOME/git/opencode"
  branch=product/next
  base=2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491
  printf 'Next upstream target (commit ID): '
  read -r target
  test -n "$target"
  checkout=$(mktemp -d "$HOME/git/forksync-opencode-next.XXXXXX")
  git clone --no-hardlinks --branch "$branch" "$source_repo" "$checkout"
  cd "$checkout"
  git cat-file -e "$target^{commit}" 2>/dev/null ||
    git fetch --no-tags --no-write-fetch-head --no-recurse-submodules "$source_repo" "$target" ||
    git fetch --no-tags --no-write-fetch-head --no-recurse-submodules https://github.com/anomalyco/opencode.git "$target"
  target=$(git rev-parse --verify "$target^{commit}")
  test "$target" != "$base"
  test "$(git merge-base --all HEAD "$target")" = "$base"
  printf 'Maintenance checkout %s; product F0 %s\n' "$checkout" "$(git rev-parse HEAD)"
  "$fs/.venv/bin/forksync" directed run --target "$target" --upstream "$base" \
    --destination forksync/next
)
```

Approve only if U0 is the previous endpoint, F0 is the committed product tip, E=T is the new target, and the runtime, roles, recipe and scope are correct. Select the trusted executable and model in this clone. Retain the two useful project-specific lessons from the [review](opencode-first-10.md#accepted-update-review) in the product branch’s tracked seams when applicable, or supply the note with `--engineering-context "$fs/specs/001-directed-maintenance/opencode-first-10.md"` in the launch block as attributed evidence. The new F0 is unmeasured by default; choose `--measure-f0` when a new baseline measurement is materially useful. The exact final candidate still requires the complete green native profile and final ACCEPT. On success, push the new destination back to the development repository if wanted. Continue using the same accepted pair in the old maintenance journal only when the checkout is at its exact recorded accepted fork.

The same workflow applies if you reorganize the fork delta into product commits: preserve the intended fork behavior and verify the actual common base and resulting F0 before the new run. The old acceptance cannot certify a changed tree. If the common base differs, choose the actual verified one rather than asserting the previous endpoint.

### Choosing the first independent update

Use the [prepared-fork path](#operator-quickstart-first-update-from-a-prepared-fork) when there is no batch. Otherwise start from the recorded accepted pair after resolving outstanding work. Choose a wanted target T and normally use E = T. Inspect the actual diff, fork overlap and structural moves before freezing it. Around ten adjacent commits can be a useful first comparison. Select an earlier E only for a demonstrated feasibility reason or separate product value. Avoid turning every ten commits into a separate acceptance cycle.

Optionally [compare endpoints](#try-endpoint-advice) before selecting one. Operator approval and directed admission remain separate.

**When another update in this repository is on HOLD**, check status before starting. A pending prompt can still have writers. A job message can also mean the observation deadline expired. Check the owned session and descendant jobs and reconcile the original intent. Resume can dispatch further work and promote an eligible result. The [bounded recovery command](contracts/cli.md#bounded-recovery-of-a-sent-implement) applies only to an acknowledged IMPLEMENT prompt. To change targets, follow [explicit retirement](#releasing-an-unaccepted-batch-only-with-explicit-authorization) after reconciliation. Verify the accepted pair, worktree and new configuration before init. The [operator handoff](plan.md#first-independent-cycle-2026-12-16) separates this transition from the first independent run.

ForkSync should handle the internal steps, focused checks and repair of findings. The controller runs the full applicable profile after independent readiness PASS and applies the same retry and evidence rules described above. Correct target recipe drift under frozen obligations and retain actual reference and final recipe identities. No mandatory semantic budget applies.

### Running and recovering a batch

This section is for explicit `--config` users. It requires a qualified F0, approved scope and selected executable/profile. FR-011 permits bounded repair-and-maintenance admission with an explicitly named mandatory F0 repair, never an automatic waiver. No mandatory probe PASS or E/T archive merely because inherited red is permitted. Supply endpoint evidence where the authority or a material claim requires it. Missing evidence needed for actual acceptance remains blocking. Reuse sufficient retained evidence. Independent ACCEPT must examine changed behavior, resolve named mandatory work and account for observed failures.
Keep the maintenance checkout exclusive to the controller and its admitted
writer, including during HOLD whenever an unresolved operation may still
write. This premise provides neither OS containment nor detection of an
indistinguishable unauthorized concurrent write.

For a fresh explicit batch, initialize once and then run. For an existing batch, check status first. A HOLD ends the controller invocation. The native job may still be running. Resolve the recorded cause before resume, which can continue through delivery. Never start a second writer to fix the same checkout.

```sh
forksync directed init --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

Only after init reports a prepared batch (exit 1), start the run.

```sh
forksync directed run --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

For an existing batch, observe without dispatching work.

```sh
forksync directed status --checkout "$FORK_CHECKOUT" --json
```

To continue the same authorized update after reconciliation, use the original configuration.

```sh
forksync directed resume --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

If the interval is unsuitable, preserve the original checkout and session. Retirement requires the exact batch ID, an explicit reason, reconciled effects, a clean checkpoint and verified writer shutdown. Do not change a frozen endpoint in place. See [FR-019](spec.md) and the [CLI contract](contracts/cli.md).

When new engineering evidence calls readiness into question, supply it once on the same batch in place of plain resume.

```sh
forksync directed resume --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" \
  --run-id "$batch_id" --engineering-context "$note" --json
```

The note is plain UTF-8. Resubmitting identical bytes is safe. The controller reconciles existing effects and checkpoints attributable work before reassessment. Read the [CLI contract](contracts/cli.md#engineering-evidence-and-progress) for dispatch, CAS and terminal-state behavior. Watch stderr or the retained batch progress log. JSON stdout remains a single result.

Initialization returns exit 1 when prepared.
Run and resume return exit 0 on accepted completion and exit 3 on HOLD. Success = destination at the independently accepted
endpoint-parent commit after full-profile validation and fresh final ACCEPT,
with all turns/checkpoints/receipts/consumption recorded and no bespoke
operator scripts. A justified HOLD demonstrates safety but does **not**
satisfy SC-005. Record hands-on interventions (FR-018).

## Historical example

### OpenCode ten-commit trial

This is the historical ten-commit proof scenario. For current maintenance use
the actual accepted upstream base and committed product tip, and a wanted new
target. See [choosing the first independent update](#choosing-the-first-independent-update)
and [next update after product commits](#next-update-after-product-commits).

Use an ordinary maintenance clone. The examples use `~/git/forksync-opencode` when it has no pending batch. Leave `~/git/opencode` available for development with its local `core.hooksPath`. The trial creates and switches branches only in the maintenance clone. Do not delete or reclone a directory to clear a HOLD.

| Role | What belongs there |
|---|---|
| `~/git/opencode` | Original development checkout. It can supply a missing Git object. Its local hook configuration blocks direct ForkSync use. |
| `~/git/forksync-opencode` | Run here or select this checkout with `--checkout`. Each maintenance clone has its own journal and local destination. |
| OpenCode runtime | Use the existing native build in the original development checkout and the existing native profile. ForkSync's maintained repository is the clone. |

The [original trial](research.md#ten-commit-trial-outcome-2026-12-18) stopped on HOLD with F0 `fe50b73`. Preserve that checkout and its frozen inputs. The example below uses the revised `dev` at `fb2bd8f` for a separate first update.

It assumes a clean maintenance checkout with no active batch and the existing independent Mac executable and profile. The [native recipe](https://github.com/DmytroOrlov/opencode/blob/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7/script/n.py) checks Bash 5 or later, Bun 1.4.4 and Node v26.4.0. Its durable Node cache is outside the checkout. Admission records the identity of the newly selected executable, then verifies it on reuse. The [earlier experimental executable](../../docs/v0.2-experiment/coordination.md#native-validation-onboarding-and-first-use-boundary-2026-12-12) remains historical evidence.

To reproduce this historical trial with those exact inputs, use the block below. It creates a fresh checkout, prints its path and supplies the [observations from the previous attempt](opencode-first-10.md) to both roles. The note carries no acceptance authority. The old branch, journal and runtime remain untouched.

```sh
(
  set -e
  fs="$HOME/git/forksync"
  source_repo="$HOME/git/opencode"
  base=fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7
  target=2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491
  test "$(git -C "$source_repo" rev-parse refs/heads/dev)" = "$base"
  checkout=$(mktemp -d "$HOME/git/forksync-opencode-10.XXXXXX")
  printf 'Maintenance checkout %s\n' "$checkout"
  git clone --no-hardlinks --branch dev "$source_repo" "$checkout"
  cd "$checkout"
  test "$(git rev-parse HEAD)" = "$base"
  git cat-file -e "$target^{commit}" 2>/dev/null ||
    git fetch --no-tags --no-write-fetch-head --no-recurse-submodules "$source_repo" "$target" ||
    git fetch --no-tags --no-write-fetch-head --no-recurse-submodules https://github.com/anomalyco/opencode.git "$target"
  "$fs/.venv/bin/forksync" directed run --target "$target" --destination forksync/first-10 \
    --engineering-context "$fs/specs/001-directed-maintenance/opencode-first-10.md"
)
```

Use the selected path for the repository check in the plan. Follow the [first-use prompts](#first-use-without-a-settings-file) in that clone.

| Check the plan before approving | Expected value |
|---|---|
| Repository | The printed maintenance path for the independent trial, or the existing clean clone you selected |
| Source branch and fork tip F0 | `dev` at `fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7` |
| Initial recipe SHA256 | `1c4a349b2b0975d3c5973c45fee7eff7d9e50a8934cb2e6fbbb75ea370b62997` |
| Common upstream base U0 | `c617e0993708983edb469fef5508c0d023507d25` |
| Endpoint and target E = T | `2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491` |
| Local destination | `forksync/first-10` for the command above |
| Runtime and scope | Expected IMPLEMENT and ACCEPT models, limits, executable, profile, validation environment, full tracked fork obligations and local delivery only |

The [comparison](https://github.com/DmytroOrlov/opencode/compare/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7...2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491) has five fork commits and ten upstream commits. Receipts for earlier tips such as `cff22b3` or `fe50b73` cannot qualify the new F0. If the short ID is ambiguous, use the full target above. Decline a plan with an unexpected identity, model, budget or scope.

The [revised OpenCode recipe](https://github.com/DmytroOrlov/opencode/blob/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7/docs/fork/validation.md#L61-L76) can quarantine two exact tabs tests during full validation. The native receipt records applicability in `known_flaky_scope` and any omissions in `known_flaky_exclusions`. A change to the recorded platform, any of the 18 pinned files or a relevant lock resolution brings both tests back into scope. Focused runs keep the native selection. Jump to latest remains required.

### Verify the trial result

```sh
forksync directed status --json
git status --short --branch
git show -s --format='%H %T %P' forksync/first-10
git rev-parse dev
```

Expect `accepted/done`, no blocker or pending effect, zero open findings, and a clean checkout on the destination. The result is **one local commit** carrying the integrated fork changes. Its sole parent is the full target above. Its commit and tree must match the final candidate and completed, reconciled, exit-zero validation. The source branch stays at F0. There is no push or application installation.

Record baseline and update time separately, hands-on minutes, model turns, validation runs, interventions and their causes, and the accepted SHA or precise HOLD. This small trial tests operability. It cannot by itself establish SC-005.
