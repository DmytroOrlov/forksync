# Quickstart: Directed Maintenance Validation Guide

Runnable proof scenarios for `specs/001-directed-maintenance`. This guide defines how each
scenario is executed and what decisive outcome is required. Synthetic evidence and real
native evidence are always reported separately (FR-018).

## Operator quickstart: first update from a prepared fork

**Already installed in `~/git/forksync/.venv`?** Skip installation. In a new terminal, activate it once with `source "$HOME/git/forksync/.venv/bin/activate"` to use `forksync` directly. The trial command below also works without activation.

For a first installation with `python` at 3.15 or later, create a project environment. This works with a Homebrew-managed interpreter that refuses a system install (`externally-managed-environment`). Leave that protection enabled.

```sh
python -m venv "$HOME/git/forksync/.venv" &&
"$HOME/git/forksync/.venv/bin/python" -m pip install --editable "$HOME/git/forksync" &&
"$HOME/git/forksync/.venv/bin/forksync" directed run --help
```

For a normal update, run `forksync directed run --target` with the local commit ID in the maintenance checkout. ForkSync finds its root. When settings are missing, it offers interactive OpenCode selection. Existing trusted settings files and checkout imports remain optional. See the [settings contract](contracts/config.md#who-supplies-each-input).

### Try endpoint advice

Use a clean maintenance clone with the prepared fork at its branch tip. Preserve any clone with an unresolved batch. This example compares the former 16-step target against a frozen later upstream horizon. It deliberately leaves the release candidates for ForkSync to discover. It requires both Git objects locally.

```sh
forksync directed recommend --target 43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c --candidate 0440877
```

Check U0 and F0 before approving the one planning turn. The historical example used `2a8604c` and `61ff932d`. The default model is Ember 1.1 max on interactive first use. The command can use retained settings or `--settings-source PATH`. Approval allows the selected provider to see the supplied history, documents and diffs. Use `--evidence-only` to stay local. Add `--json` for a machine-readable report on stdout. Keep that report outside the checkout and treat it as private. Progress and prompts go to stderr.

Inspect the comparison and the actual tradeoff. A useful early checkpoint should complete durable work and isolate a meaningful later task. A recommendation to cross a large reset should explain what would otherwise be discarded and how the implementation can be sliced. See [endpoint advice](../../docs/endpoint-selection/README.md) for column definitions and limits. No migration starts. If you later choose an earlier E, the normal `run --target E` treats E as that run's target. Use the existing explicit configuration path to carry a distinct ultimate T into engineering.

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

For a **new, independent trial** use the block below. It creates a fresh checkout, prints its path and supplies the [observations from the previous attempt](opencode-first-10.md) to both roles. The note carries no acceptance authority. The old branch, journal and runtime remain untouched.

```sh
(
  set -e
  fs="$HOME/git/forksync"
  source_repo="$HOME/git/opencode"
  base=fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7
  target=2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491
  test "$(git -C "$fs" branch --show-current)" = main
  git -C "$fs" pull --ff-only origin main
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

Use the selected path for the repository check in the plan. The prompts below apply to either clone. Use only one launch block.

### First use without a settings file

Update the ForkSync source once to use the published corrections. If an old invocation (commit `0aae342` or earlier) is still waiting at an unanswered executable-selection prompt, press Ctrl+D on an empty input line to decline selection and release the lock first. Updating the files does not repair a process already waiting on input. The existing editable installation picks up the new source on the next invocation.

```sh
git -C "$HOME/git/forksync" pull --ff-only
```

Run in the existing clone. A previous journal, external settings file, coordinator launcher and separate `init` are unnecessary.

```sh
cd "$HOME/git/forksync-opencode" &&
target=2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491 &&
(
  git cat-file -e "$target^{commit}" 2>/dev/null ||
  git fetch --no-tags --no-write-fetch-head --no-recurse-submodules "$HOME/git/opencode" "$target"
) &&
"$HOME/git/forksync/.venv/bin/forksync" directed run --target "$target" \
  --destination forksync/first-10
```

On the first interactive launch the CLI asks for the trusted OpenCode executable. In a local clone from `~/git/opencode`, the proposed path on arm64 macOS is `~/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode` if the direct native build exists. The path follows the local Git origin and [OpenCode's build output](https://github.com/DmytroOrlov/opencode/blob/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7/packages/cli/script/build.ts). It falls back to the resolved `opencode` on PATH. If no suitable default exists, enter the absolute path to the trusted native executable. The executable must be outside the maintained clone. No historical experiment artifact is a built-in default.

1. At `Trusted OpenCode executable to check with --version [...]`, press Enter to accept the displayed correct executable, or type the correct absolute path. The selected executable will be checked with `--version`.
2. At `OpenCode model for build and plan [opencode-go/muse-ember-1.1#max]:`, press Enter to accept the normal OpenCode Go model or enter another `provider/model#variant`. This model uses the Go subscription allowance. The free model may be available under another provider. Use the selected executable's `models` command to check actual availability.
3. At `Approve this exact plan? [y/N]`, review the plan against the table below. Answer `y` only if it matches. Answer `n` to decline.

**Cancel before approval.** At the executable, model, settings-source, merge-base or plan prompt, press Ctrl+C once. ForkSync returns `DIRECTED_INTERRUPTED` (exit 3), releases the repository lock and starts no new baseline measurement, batch or model work. The same applies to the repeat-update approval prompt. Run the same target command again when ready, rather than resuming a nonexistent new batch. From another terminal, `forksync directed interrupt` in the same checkout also cancels an unanswered prompt. A successful interrupt command confirms delivery; wait for the foreground command to return.

The plan shows independent build and plan roles, the existing HOME/XDG profile and database, no additional runtime configuration files, native tool discovery, a 7,200-second validation timeout and no optional batch or whole-turn caps. ForkSync captures the actual executable hash/version and rechecks them on reuse. Avoid rebuilding the selected executable during the update. `--yes` cannot select a new executable. Saved settings and explicit imports keep their existing behavior.

The object check runs in the clone. If missing there, the command requests only that object and its required history from the local source. If neither holds the target, fetch it into the clone from upstream and retry the same command.

```sh
git -C "$HOME/git/forksync-opencode" fetch --no-tags --no-write-fetch-head --no-recurse-submodules \
  https://github.com/anomalyco/opencode.git 2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491
```

**Approve only the expected plan.** Answer `y` to start. Declining leaves the plan unapproved and starts no measurement or model work. The explicit `--yes` option is for intentional noninteractive approval. The default destination without `--destination` is `forksync/maintenance`.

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

After approval, ForkSync retains the selected settings in this repository. Keep the executable, profile and referenced runtime files available. ForkSync reuses verified exact F0 evidence if present. Otherwise a new first-use plan proposes `F0 evidence: ... 'status': 'unmeasured' ... 'measurement_required': False` and explicitly defers the initial full-profile measurement (including its timing in the tracked validation guide). Qualification of the test infrastructure in fork history is not proof that today's exact F0 passed. The controller starts engineering without running the entire profile twice. Compare exact F0 in an independent disposable checkout only when necessary to resolve a material engineering uncertainty; do not touch the maintained checkout's refs/config. The final exact candidate must pass the full approved native profile, reconcile all writers and receive independent ACCEPT. There is no inherited-red waiver.

If a pre-engineering measurement is needed, use the same command with `--measure-f0`; existing exact evidence still takes precedence. An explicitly supplied `--f0-evidence ZIP` must be complete and exact. A complete nonzero result requires inspection and an explicit `--mandatory-repair` naming the defect and required outcome; a named repair with no baseline evidence also triggers F0 measurement. The controller retains actual evidence. A mandatory repair must be resolved before final acceptance. Started but incomplete measurements still require the existing reconciliation and explicit recovery; deferral does not bypass them.

`forksync directed status --json` includes the generated compact `f0_qualification` for an unmeasured first-use baseline (exact commit/tree, original recipe and validation guide hashes, unknown exit, required final exit zero) and `validation_qualification` once a final validation receipt exists (exact candidate commit/tree, recipe and frozen guide hashes, observed exit, completion, reconciled writers and archive digest). The durable journal retains the actual receipt. This summary is not a second receipt, a source-tree file or an acceptance verdict. Do not manufacture a PASS or change an already validated commit to embed its own result. There is no archive search outside the checkout.

While measuring F0, the foreground line names the latest command announced by the native recipe, for example `[packages-core] starting`. A waiting line repeats the last complete announcement; it is not a new test event or proof of child activity. An interactive terminal refreshes one line. Read the raw `stderr` next to the retained `progress.log` for the full recipe stream. No progress percentage or individual assertion is inferred.

**When to expect the full run**

1. IMPLEMENT continues while engineering work remains. It can checkpoint a useful slice or retain new evidence. No independent review or full profile is due for that slice.
2. Once the whole update is ready, independent ACCEPT reviews the shaped candidate, focused checks and exact recipe. Findings return to IMPLEMENT. Missing focused evidence can be supplied on the same candidate.
3. After readiness PASS, the controller runs the full profile. Only the controller launches it. The same reviewer checks the actual receipt and any changed premises against the whole approved scope, reusing the earlier assessment. Final PASS and protected local promotion are still required.

On an ordinary target run, a complete red result returns to IMPLEMENT. A fork repair requires review of the changed candidate and a new full result. If an upstream failure still blocks delivery under the approved scope, preserve the evidence and HOLD. Neither role repairs upstream defects.

An unchanged tree gets at most one retry. IMPLEMENT must supply a new successful focused command and explain how its result bears on the specific failure. Independent ACCEPT checks that evidence before the controller repeats the profile. A later request for evidence alone can reuse a sufficient green receipt.

If you set a model turn limit, leave one turn after readiness for the final verdict. When readiness uses the last available turn, the controller stops before spending a full run.

This order applies to new batches. Resume preserves the order frozen at admission. Ordinary target runs require green. Explicit configurations retain their [separate inherited-red rules](contracts/validation-receipt.md). See the [trial outcome](research.md#ten-commit-trial-outcome-2026-12-18) and the [earlier retry audit](research.md#full-profile-readiness-audit-2026-12-18).

During the update ForkSync switches this checkout to a work branch. Leave its files, Git refs and local config to the controller until release. Do not push the work branch with `--set-upstream` while a prompt is unresolved: even a push to a local clone adds a remote-tracking ref and branch configuration, which change the exact recorded Git identity. Keep the old HOLD checkout and its evidence if starting a fresh trial. You can continue ordinary OpenCode work in other projects. Watch the foreground terminal or use `forksync directed status` in another terminal in the same repository. Press Ctrl+C once to request a stop and wait for release information.

### Automatic process rechecks

**Leave the command running** when it reports `Waiting for owned writers | native activity observed`, `Waiting for runtime child PID … to exit` or `Waiting for runtime processes … to settle`. OpenCode can still have a command finishing before the first model turn or after a response. Before prompt admission ForkSync uses the bounded `quiescence_seconds` budget (120 seconds in the trial). After an ordinary prompt reports terminal idle, it continues observing positively running jobs/processes under the original optional whole-turn/active-time cap; without a cap it does not detach just because 120 seconds elapsed. Each inventory is still bounded. Press Ctrl+C once if you choose to stop a stalled job, then wait for the ownership-scoped release report. The controller does not shut down ordinary user OpenCode or automatically cancel merely because a job takes a long time. A persistent writer blocks the next operation; failed PTY verification or uncertain inventory can still produce HOLD. The [live-child incident](research.md#ordinary-runtime-child-during-first-use-2026-12-17) explains the old `owned child … could not be reconciled (ValueError)` message; the [modern-target incident](research.md#modern-target-trial-terminal-idle-with-running-job-2026-12-19) explains the distinct post-terminal wait correction.

If the foreground prints `Identity unavailable | child PID … | rechecking sessions and writers (1/2)` or the equivalent for the runtime, **let it continue**. ForkSync repeats the observations in the same command. It keeps the approved plan, current batch, native session and any existing prompt. This requires no operator action. A successful run returns to the local destination and prints `Accepted | work stopped | private runtime stopped`.

A HOLD ends that invocation; access to the original terminal is not evidence of job exit. `work stopped | private runtime idle` means the separate release check found no active work and retained the private server. Only `private runtime stopped` reports verified shutdown. A PID from an earlier sample may have exited or been reused. Never kill a PID from this message. For persistent unknowns or active work, keep that checkout exclusive and inspect `forksync directed status` there. See the [incident and test evidence](research.md#transient-process-identity-during-the-ten-commit-trial-2026-12-17).

During IMPLEMENT and ACCEPT, the display reports the most recent observed action and its age. If the observation is unknown, its reason is reported. A native command or a whole model turn may still be running. During candidate validation, the display uses the last complete native recipe announcement when available, just as during F0 measurement. The [live trial record](research.md#live-ten-commit-trial-and-progress-observability-2026-12-17) shows a successful IMPLEMENT and a red-to-repair-to-validation transition even when the earlier progress display reported unknown.

For a long update use `forksync directed status --json` from another terminal. Read the pending effect creation time, checkpoint count (the draft is provisional), last event time, separate session job/shell inventory, or validation process/recipe observation. These time-separated observations are not release proof. A matching shell can be listed when the jobs endpoint lists zero; a missing shell, unchanged output or vanished PID cannot establish completion or failure. When the repository lock is held, do not start a second controller. Keep the original checkout and its journal, selected executable and native database intact. If the controller disappears during final validation, resume only the exact recorded batch after release; a retained execution observation can reconstruct its receipt, but a lost actual exit still HOLDs.

### If there is no plan

From the maintenance clone used for this run, inspect it with `"$HOME/git/forksync/.venv/bin/forksync" directed status`. The reported Git refusal created no measurement to recover or batch to resume. An existing measurement or batch takes priority over a new attempt.

| Observation | Action |
|---|---|
| `GIT_UNSUPPORTED_CONFIG` naming `core.hookspath` | Verify the selected checkout. `git config --local --show-origin --get core.hooksPath` reads the local setting. Preserve development hooks. Use a separate, suitable ordinary clone. |
| `DIRECTED_INTERRUPTED` at a selection or plan prompt | The update was cancelled before approval. Retry the same target command once the foreground invocation exits. An earlier accepted pair is unchanged. |
| No dedicated clone exists | With a clean source on the intended branch, `git clone --no-hardlinks "$HOME/git/opencode" "$HOME/git/forksync-opencode"` creates one in an unused location. Preserve any existing directory and choose another unused path if needed. |
| `no directed batch` and the older suggestion to run `init` | Expected on a new clone. The target command handles initialization. This message establishes neither Git eligibility nor runtime readiness. |
| `prior checkout has no retained directed settings` or `DIRECTED_SETTINGS_REQUIRED` | Omit `--settings-source` and `--yes` and select OpenCode interactively, or use an existing trusted source. A Git clone carries tracked files and objects. It does not restore the directed journal, frozen evidence or local approvals. |
| The selected executable, version, profile, model or configuration differs | Stop before approval. Verify the intended runtime. Keep credentials with OpenCode. A probe config, receipt ZIP or private batch manifest cannot substitute for an approved settings choice. |

### Pre-batch measurement recovery versus batch resume

Use `forksync directed status --json` for the exact state, log path, next action and batch ID where applicable. A successful status command only means the state was read.

| Observation | Action |
|---|---|
| `operation=measurement` and `measurement.state=live` or `starting` | Wait for the foreground measurement or request a stop once. No batch exists yet. |
| `stopped_incomplete` with `recoverable=true` | Inspect the retained log. After confirming release, use the recovery command below or supply an independently verified exact F0 archive. Keep the same target and destination. |
| `DIRECTED_MEASUREMENT_UNRESOLVED`, unknown writers or missing exit proof | Keep the checkout exclusive. Inspect the reported evidence. Do not launch a replacement, edit the journal or clear the state. |
| A batch ID exists | Resolve the reported cause. Resume the exact current batch only when safe. Resume may continue through promotion. |
| Accepted with `return_checkout` pending | Resume the same batch to finish the return. Preserve the accepted result. |

For a stopped, recoverable measurement with no reusable receipt, authorize a fresh attempt explicitly. The previous attempt is retained.

```sh
forksync directed run --target 2a8604c --destination forksync/first-10 --recover-measurement
```

**Known limitation in `5e5b3a8`.** If the stopped recipe emitted an incomplete ZIP, the command above can return `DIRECTED_EVIDENCE_INVALID` before launching a new measurement. Safe process release and complete test evidence are separate facts. A [verified complete replacement ZIP](research.md#first-update-verification-2026-12-17) works after positive release. If you have one, supply its path with `--f0-evidence`. If you need to produce one, use the following only after verifying `stopped_incomplete`, no writers, the same clean F0 and the approved native environment. This fallback runs the full profile and counts as an intervention.

```sh
F0_ZIP="$(python script/n.py)" &&
  forksync directed run --target 2a8604c --destination forksync/first-10 --f0-evidence "$F0_ZIP"
```

The fallback continues only on exit zero. Keep the selected destination on every pre-batch retry, even when a printed recovery command omits it. Inspect a nonzero result and its archive before deciding on a named repair. Do not retry an unknown outcome. For an explicit configuration, `directed init --config` also requires positive release and explicit `--recover-measurement` to abandon a stopped incomplete attempt.

For a batch started with `--target`, use the exact resume command printed by the controller. If needed, set `BATCH_ID` to the current `batch_id` from status before using the command below. A batch created with `init --config` still needs its original configuration.

```sh
forksync directed resume --run-id "$BATCH_ID"
```

### Verify the trial result

```sh
forksync directed status --json
git status --short --branch
git show -s --format='%H %T %P' forksync/first-10
git rev-parse dev
```

Expect `accepted/done`, no blocker or pending effect, zero open findings, and a clean checkout on the destination. The result is **one local commit** carrying the integrated fork changes. Its sole parent is the full target above. Its commit and tree must match the final candidate and completed, reconciled, exit-zero validation. The source branch stays at F0. There is no push or application installation.

Record baseline and update time separately, hands-on minutes, model turns, validation runs, interventions and their causes, and the accepted SHA or precise HOLD. This small trial tests operability. It cannot by itself establish SC-005.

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

## B. Native runtime (optional diagnostics, not admission authority)

Select the independent executable outside the maintained checkout and the existing authorized native profile. `opencode --tls-ca-mode=bundled debug paths` reports the actual native paths; no managed service is required. Pin the executable hash/version and explicit `runtime.profile` paths. Keep the same native data/state/cache roots (including refresh locks), with private instance config and TMPDIR. Other projects can use the same profile. ForkSync verifies its own listener, exact open database, session and job inventory, process family and authenticated idle PTY helper. Do not copy credential stores or configure/login to a managed service.

Optional `forksync directed probe --config <directed.json> --checkout <path> --json` can diagnose native problems with retained evidence and clean shutdown. Do not run it merely to create a PASS receipt. Actual native session/role/model readback, attributed turn and writer reconciliation apply on real dispatch. The observed standalone-profile turn is recorded in coordination.md; it is not evidence of full product engineering or ACCEPT.

### Releasing an unaccepted batch (only with explicit authorization)

Read `forksync directed status --checkout "$checkout" --json`. Confirm the exact current ID, unchanged destination and clean work checkpoint. Resolve any earlier pending operation through its original recovery path. Leave other OpenCode services running. Resolve only ForkSync-owned writers.

```sh
forksync directed retire --checkout "$checkout" --run-id "$batch_id" --reason "$operator_reason" --json
```

If retirement is pending, reconcile the reported blocker and repeat that exact command. Preserve unknown files and all refs. A stop request alone cannot prove shutdown. Check for `retired/done` and the recorded reason before separately authorizing init. Init keeps the same project, destination and U0/F0, even if no accepted row exists. Omit instruction overrides to use IMPLEMENT v5 and ACCEPT v4. No model, validation or promotion runs during retirement.

## C. First real migration (product usefulness, SC-005)
### Repeat maintenance

From the clean accepted tip in the same repository, choose a local descendant of the accepted upstream. Supply a full ID or unambiguous abbreviation. A normal interactive repeat asks for plan approval.

```sh
forksync directed run --target "$TARGET"
```

The controller reuses the accepted delivery's exact green receipt, effective authorized models, profile, configuration and limits. It reloads tracked knowledge and the recipe at the accepted fork. A later retired experiment cannot supply a different baseline. No external JSON, previous settings source or separate init is needed.

For existing automation, an explicit nonempty `--scope` on a repeat authorizes that scope without another prompt. Use `--mandatory-repair` to include specific required work and `--engineering-context` for supporting evidence. The target path rejects destination changes, upstream rebinding, `--measure-f0` and alternate F0 archives on repeats. Repeat updates already avoid a second full F0 run by reusing the preceding green final receipt; the new deferral saves time for a first-use checkout without such a receipt. Changed settings or an exceptional policy require the explicit workflow within the recorded pair and destination constraints.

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
  git -C "$fs" pull --ff-only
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
    --destination forksync/next --settings-source "$HOME/git/forksync-opencode"
)
```

Approve only if U0 is the previous endpoint, F0 is the committed product tip, E=T is the new target, and the runtime, roles, recipe and scope are correct. The settings import carries executable, model, environment and limit choices, not accepted history or qualification. Retain the two useful project-specific lessons from the [review](opencode-first-10.md#accepted-update-review) in the product branch’s tracked seams when applicable, or supply the note with `--engineering-context "$fs/specs/001-directed-maintenance/opencode-first-10.md"` in the launch block as attributed evidence. If the old executable/configuration changed, select current trusted settings interactively instead of importing stale settings. The new F0 is unmeasured by default; choose `--measure-f0` when a new baseline measurement is materially useful. The exact final candidate still requires the complete green native profile and final ACCEPT. On success, push the new destination back to the development repository if wanted. Continue using the same accepted pair in the old maintenance journal only when the checkout is at its exact recorded accepted fork.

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

### Stop and check release

Watch the foreground `run` or `resume` terminal. The elapsed clock starts with this invocation. A waiting line may repeat the last observation. Press **Ctrl+C once** and leave the terminal open through the release report. After a prompt stop, the controller waits for positively observed jobs and owned processes to actually exit within the configured reconciliation window (normally 120 seconds), even if OpenCode already returned an acknowledgement. The engineering deadline does not shorten this cleanup window. From a second terminal, `forksync directed interrupt --checkout "$FORK_CHECKOUT" --json` can signal a verified active controller. Exit 0 from that command confirms signal delivery only.

- **Cancelled before approval** means the foreground command returned `DIRECTED_INTERRUPTED`. No new maintenance work or batch was started. Retry the same target command when ready. An older accepted batch can still appear in status.
- **Work stopped** means the controller verified release within its observation boundary. Check the separate runtime field for shutdown or a retained idle runtime. Inspect the pending effect and next action. Use the same authorized `directed resume` command above when ready. A missing terminal record can still HOLD.
- **Still running or unknown** means keep the checkout exclusive. Use `directed status` and the batch progress log. Inspect the owned session and descendant job inventory or the recipe's retained stderr, exit and lane cleanup evidence. Preserve unknown work and the checkout. For a recorded pending prompt stop, use ordinary `directed resume --run-id <batch-id>` to finish the same scoped stop; it returns HOLD with the observed release, without starting engineering or repeating attempted cancellation requests. If the runtime really is stopped, a further ordinary resume can reconcile the prompt. Once the controller exits, `directed interrupt` cannot reach detached work. Leave your other OpenCode sessions and service running.

A stop does not retire a batch. A completed destination update remains accepted even when checkout return needs resume. See the [release fields](contracts/cli.md#foreground-run-and-resume) and [disposable measurements](research.md#t031-disposable-foreground-verification-2026-12-16).

Initialization returns exit 1 when prepared.
Run and resume return exit 0 on accepted completion and exit 3 on HOLD. Success = destination at the independently accepted
endpoint-parent commit after full-profile validation and fresh final ACCEPT,
with all turns/checkpoints/receipts/consumption recorded and no bespoke
operator scripts. A justified HOLD demonstrates safety but does **not**
satisfy SC-005. Record hands-on interventions (FR-018).
