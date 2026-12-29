# ForkSync

ForkSync carries the changes in a fork onto an upstream commit you choose.
It works in a dedicated local clone. OpenCode implements the update and a
separate session reviews it. ForkSync runs the project's full validation
and advances the local destination only after final acceptance.

- [Prepare the fork once](specs/001-directed-maintenance/spec.md#what-makes-a-fork-prepared). Keep the preparation skill out of migration. Run every local OpenCode test through `script/n.py`.
- [What still needs work](docs/directed-roadmap.md#current-priority) · [Documentation by task](docs/README.md)
- [Python CLI](#python-cli) runs, resumes and validates updates.
- [Scala CLI](#scala-cli) supports a local draft, one IMPLEMENT turn or an explicitly approved local delivery.

## Python CLI

The current `directed` workflow targets a prepared OpenCode fork on macOS.
It preserves the linear fork-only commit series by default, including each
reference message and author. The approval plan lists the selected IDs.
[Choose a different history](specs/001-directed-maintenance/quickstart.md#select-the-delivery-history)
only when needed. The first delivered commit starts at the selected endpoint.
Repeat updates reuse the delivered series. The original source branch stays
in place. Publishing the result and installing the application are separate
operator decisions.

### Install ForkSync

Use macOS, Python 3.15+ and Git 2.40+ with `git merge-tree --write-tree --merge-base`.
The examples use `python3.15`. If `python3 --version` reports 3.15 or later,
you can use `python3` instead.

**Already have `~/git/forksync`?** Skip the clone and go straight to
[Create the environment](#create-the-environment). Otherwise, get the CLI source once.

```sh
mkdir -p "$HOME/git" &&
git clone https://github.com/DmytroOrlov/forksync.git "$HOME/git/forksync"
```

#### Create the environment

Git does not include `.venv`. If `source` reports `no such file or directory`
for `.venv/bin/activate`, run this block from any directory. It installs
the CLI from your local ForkSync checkout and prints help without starting
a migration. The parentheses keep your current directory unchanged.

```sh
(
  cd "$HOME/git/forksync" &&
  python3.15 -m venv .venv &&
  .venv/bin/python -m pip install --editable . &&
  .venv/bin/forksync directed run --help
)
```

In this terminal and each new one, activate the environment and verify
that the command resolves to `~/git/forksync/.venv/bin/forksync`.

```sh
source "$HOME/git/forksync/.venv/bin/activate" &&
command -v forksync
```

You can also use `"$HOME/git/forksync/.venv/bin/forksync"` directly.
Recreating the CLI environment leaves an existing maintenance clone and
its batch history intact.

### First update

Check the [tracked inputs](specs/001-directed-maintenance/contracts/config.md#who-supplies-each-input)
and [current environment requirements](docs/directed-roadmap.md#current-priority).
Have a trusted OpenCode executable
outside the maintenance clone and a signed-in profile with model access.
When developing OpenCode in parallel, select a stable installation outside
the build output you replace. ForkSync proposes `opencode` on PATH and
accepts a trusted path you enter. Replacing the selected file can block
the next server start.

**Already have a maintenance clone?** Keep it and run the checks below in
that directory. Otherwise, with your local fork on the intended committed
branch, create a dedicated clone at an unused path. This example uses
`~/git/opencode` as the source.

```sh
git clone --no-hardlinks "$HOME/git/opencode" "$HOME/git/forksync-opencode"
```

Use your actual maintenance path in the first line. Keep this checkout
exclusive to ForkSync during the update.

```sh
cd "$HOME/git/forksync-opencode" &&
git --no-optional-locks status --short --branch &&
forksync status --json
```

On a fresh clone, expect a clean fork branch and `no directed batch`.
If a batch or measurement exists, [check progress or resume](#check-progress-or-resume).
Otherwise, run the following in the maintenance clone. Enter a locally
available upstream commit strictly after the fork’s upstream base on the
same line of history. Choose a separate local destination branch. The first
run needs no `init` or settings file. [Operator guide and troubleshooting](specs/001-directed-maintenance/quickstart.md#operator-quickstart-first-update-from-a-prepared-fork).

```sh
printf 'Upstream commit ID: ' && read -r target &&
printf 'Local destination branch: ' && read -r destination &&
forksync directed run --target "${target:?}" --destination "${destination:?}"
```

Select the executable and model, then check the proposed source, common
base, target, destination, runtime, scope and limits. Approval saves the
settings in this clone. A first run can defer measuring the starting fork
when no exact receipt exists. Add `--measure-f0` to require it.

IMPLEMENT can checkpoint partial work. Independent ACCEPT reviews the
whole candidate and its validation recipe, returning findings for repair.
Readiness PASS permits the controller to run the full profile. Final ACCEPT
reviews the actual result before the destination can advance.
[Check the delivered commit and receipt](specs/001-directed-maintenance/quickstart.md#verify-the-result).

### Check progress or resume

Run these read-only checks in the original maintenance clone. Keep its
journal, checkout, selected executable and OpenCode database intact.

```sh
forksync status
git --no-optional-locks status --short --branch
```

| Observation | Next step |
|---|---|
| Active controller or writers | Leave the checkout exclusive. To stop, press Ctrl+C once in the foreground and [wait for release](specs/001-directed-maintenance/quickstart.md#stop-and-check-release). |
| Measurement without a batch ID | Check [baseline recovery](specs/001-directed-maintenance/quickstart.md#pre-batch-measurement-recovery-versus-batch-resume). |
| HOLD with a batch ID or pending checkout return | [Read the blocker and reconcile the same batch](specs/001-directed-maintenance/quickstart.md#resume-a-held-update). Ordinary resume can edit files, spend model turns, run validation and advance the destination. |
| `accepted` and `done` | [Repeat from the accepted tip](specs/001-directed-maintenance/quickstart.md#repeat-maintenance) or [start from new product commits](specs/001-directed-maintenance/quickstart.md#next-update-after-product-commits). |

#### Automatic Telegram completion notifications

If both `TELEGRAM` and `TELEGRAM_CHAT_ID` are set, `run` and `resume`
attempt a completion notification, including on HOLD. Unset either to opt
out. [Notification details and development precautions](specs/001-directed-maintenance/contracts/cli.md#completion-notifications).

### Compare endpoints before an update

Use `forksync directed recommend --target "$target" --evidence-only` for a
local Git comparison. Omit `--evidence-only` to request one OpenCode
recommendation. Review what the provider receives in the
[example](specs/001-directed-maintenance/quickstart.md#try-endpoint-advice).
Selecting and approving the update remains a separate step.

### Current design

Start with the [documentation index](docs/README.md) for operator guides,
[CLI reference](specs/001-directed-maintenance/contracts/cli.md),
[requirements](specs/001-directed-maintenance/spec.md), implementation
contracts, tests and design history.

### Trial evidence

The [trial index](specs/001-directed-maintenance/research.md#trial-index)
distinguishes assisted deliveries, independent runs and held attempts.
The [latest reviewed update to `9b31adad`](specs/001-directed-maintenance/research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21)
delivered locally in 49m06s without intervention in that batch. Earlier
attempts needed help. The review identified missing behavioral checks, a
reported typecheck failure and lessons missing from the delivered fork.
Unattended reliability remains unproven.

### Design history

[Earlier designs and experiments](docs/README.md#experiments-and-archives)
preserve the evidence behind past decisions.

## Scala CLI

The Scala executable is named `forksync-scala` so it can run alongside the
Python `forksync` command. On macOS arm64, use GraalVM 25 with sbt and
`native-image` on PATH. From the ForkSync repository root, run

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
sbt --batch --no-global testFull
sbt --batch --no-global GraalVMNativeImage/packageBin
```

For a full update, go straight to [local delivery](#deliver-a-selected-update-locally-with-scala).
With terminal input, `run --target COMMIT` proposes a full local delivery.
With redirected stdin it proposes only a draft unless you add `--deliver`
or `--implement`. Choose the mode up front. `resume` cannot expand an
existing approval.

See the [Scala qualification notes](docs/scala-qualification.md) for verified
boundaries, resource measurements and remaining risks.

### Prepare a Scala draft

Use a **fresh, dedicated ordinary clone** on a clean local branch. Keep the
ForkSync source checkout separate. The upstream commit must already be local.
F0 must track the [project inputs](specs/001-directed-maintenance/contracts/config.md#who-supplies-each-input)
in `docs/fork/{contract,keepers,seams,validation}.md`,
`.specify/memory/constitution.md` and `script/n.py`. A tracked root
`AGENTS.md` is included when present. No settings file or provider is needed.

From the clone or a subdirectory, replace `COMMIT` with the target object ID
or a unique hexadecimal prefix of at least four digits.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
export PATH="$HOME/git/forksync/target/native:$PATH"
forksync-scala run --target COMMIT --draft-only
forksync-scala status
forksync-scala status --json
```

Review the exact plan on stderr. Enter `y` to approve local preparation only.
Enter, EOF or Ctrl+C at the prompt leaves the checkout unchanged. With
`--json` the result goes to stdout and confirmation is still required.
Use `--checkout PATH` to select a different checkout root. If Git finds
multiple merge bases, select one with `--upstream COMMIT`.

The default history is the complete linear U0..F0 series. For a nonlinear
fork or an explicit choice, use `--series OID,OID,...` with full single-parent
commit IDs in delivery order. One ID retains that commit's author and message.
`--series single` requests one net commit. This stage preserves the objects
and applies the whole delta once. It does not reconstruct the series.

Check the governing paths in the approval plan. Before activating the
draft, ForkSync preserves the contents and modes from F0 at those paths.
If F0 has no root `AGENTS.md`, the draft leaves it absent. The working
recipe, keepers and seams remain available for engineering changes.

**Exit 1 (`partial`)** means the work branch is active at checkpoint zero.
The provisional commit has the target as its sole parent. Both the original
source and the separate destination (`forksync/maintenance` by default,
overridable with `--destination BRANCH`) point to F0. A clean index can still
contain merge conflicts. Inspect `draft.conflicted_paths` in JSON for the
conflicts left at activation. When present, `draft.restored_from_f0` lists
the paths ForkSync restored. `draft.evidence` retains Git's original tree,
stages and messages with base64 path fields for lossless Git names.

**Exit 3 (`hold`)** means preparation stopped. Check `forksync-scala status`
in the same clone. Preserve unexpected work and wait for any active writer.
For an interrupted approval already recorded in the journal, use the exact
command shown by status, `forksync-scala resume --run-id ID`. Resume only
reconciles that preparation. Repeating it after activation verifies the same
draft. There is no implementation, validation, acceptance or publication.
F0 remains unmeasured.

### Approve one Scala IMPLEMENT turn

On macOS, start in a fresh clone as above. Keep the checkout exclusive,
including during recovery. Have an independent native OpenCode executable,
a configured native profile, an existing database, and `python3` on PATH.
The active draft must ignore `node_modules/.forksync-inputs/`. Leave this
location free for the protected inputs.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
forksync-scala run --target "$TARGET" --implement
forksync-scala status
forksync-scala status --json
forksync-scala resume --run-id "$RUN_ID"
```

Choose the executable and `provider/model#variant` when prompted, or set
`FORKSYNC_OPENCODE` and `FORKSYNC_MODEL` before running. Review the profile,
F0 inputs, limits and possible cost. Approving once authorizes the draft and
one potentially billable IMPLEMENT request with tool exchanges. OpenCode
manages credentials. Other projects can keep using their own services.
[Runtime settings](specs/001-directed-maintenance/contracts/config.md#scala-one-turn-settings)
include the isolated loopback option.

IMPLEMENT can read source and supplied Git changes and edit candidate files.
The private session has no shell. Full validation and independent acceptance
remain outstanding. F0 measurement is explicitly deferred with unknown exit.
The final full run must exit zero. Scala stops here without delivering history
or advancing either original branch.

After exit 1 inspect `git show HEAD` and the checkpoint list in JSON. A
file-changing turn adds checkpoint 1 above the draft. No edit leaves checkpoint
0 in place. Exit 3 can still include a saved edit. Check the blocker,
uncheckpointed paths, writer release and possible cost. Keep the diagnostic directory
private. Ctrl+C requests a stop. A delayed Git child
retains the lock until it exits. Wait for it before using the displayed resume
command. An unsent reservation may proceed within the original allowance.
Once dispatch is possible, recovery can only observe that same request. An
empty transcript can leave a permanent hold.

Git checks and journal commits are separate. Outside changes between the last
observation and a write can race the controller, especially when recovering an
existing work branch. Preserve unexpected edits and investigate any hold.
Scala and Python share the controller lock and recognize journal ownership.
Python refuses Scala state with instructions to use `forksync-scala status`.
Scala never upgrades draft-only authority or resumes Python batches.

### Deliver a selected update locally with Scala

Start on the original fork branch in a [dedicated clone](#prepare-a-scala-draft).
Have `forksync-scala` on PATH and a [configured native profile](#approve-one-scala-implement-turn).
Replace `COMMIT` with a local upstream commit ID or a unique hex prefix
of at least four characters.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID FORKSYNC_LOOPBACK
forksync-scala run --target COMMIT
```

For the prepared OpenCode fork on macOS arm64, use a fresh clone with no
installed dependencies. Look for `script/n.py --prepare`, the foreground
tests, Client and Core generation and **one** full validation in the plan.
Approve once with `y`. ForkSync checks the activated draft and runs the
frozen setup recipe before contacting the model. Allow public downloads
during setup. The project supplies the tools and locked dependencies.
Keep the checkout and private profile together. No helper or grant exports
are needed. See [current scope](docs/directed-roadmap.md#current-priority).

On first use, ForkSync prompts for the trusted OpenCode executable and
`provider/model#variant` if you have not supplied them. Enter accepts a
displayed suggestion or cancels a required selection. Check the resolved
path, model, profile, target, series, destination, limits and permissions
before answering `y`. At the final approval prompt, Enter declines.
For redirected input use `forksync-scala run --target COMMIT --deliver`.
Review the plan before sending the approval. Use `--draft-only` for local
preparation or `--implement` for a single engineering turn.

The [first delivery defaults](specs/001-directed-maintenance/contracts/config.md#scala-delivery-settings)
allow 120 seconds for admission, 3,600 seconds per turn, 16 model
reservations, two full validations (one for the packaged OpenCode procedure)
and 18,000 seconds of active time.
Each full validation has a 7,200-second timeout. Each reservation can
involve several paid requests. There is no monetary cap. Review the
effective limits on every approval.

In a delivery, IMPLEMENT and both independent reviews share the model
limit. Before a new turn the controller checks the shortest remaining
path. For example, with 16 reservations, a ready answer on turn 14 can
still leave readiness, validation and final ACCEPT. A request for more
engineering instead needs three reservations with only two left. The
controller stops before another request and keeps the checkpoint. These
counts assume success at each step. No one must declare readiness to fit.

ForkSync applies the net fork change once on the selected endpoint.
IMPLEMENT can repair a clean but behaviorally wrong merge. Operational
checkpoints remain reachable under `refs/forksync/retained/scala/`.
New approvals require the [private OpenCode edit observer](docs/scala-edit-boundary-2026-12-27.md#decision-for-new-approvals).
An invalid Add can be corrected in the same prompt. Preserve the checkout
and private evidence if an edit cannot be attributed after release.
On new deliveries IMPLEMENT and independent ACCEPT can use `git_source`
to read exact files at the approved base, fork, endpoint and selected
references, including deleted files. Review that disclosure before approval.

Outside a packaged procedure, agents default to no shell access. ForkSync runs the full
profile after readiness review. You can approve trusted read-only
[focused checks](specs/001-directed-maintenance/contracts/config.md#scala-delivery-settings)
in advance. Project scripts run with
the local account's privileges. A finding never adds command permissions.
For the reviewed OpenCode guide and recipe, a new plan may explicitly
include the [existing native and Web checks](projects/opencode/foreground.json).
The normal selection stays unchanged. Review the build and the observer
together. A stale binary can pass even when the source is broken.

For packages with reviewed generated files, the optional
[procedure approval](specs/001-directed-maintenance/contracts/config.md#optional-generation-and-candidate-preflight)
lets IMPLEMENT request an ordered set of project scripts or a candidate
plan check before readiness. Each script owns an exact set of output files.
ForkSync checks marked generated conflicts before the first turn and
checkpoints changes together only after every script succeeds within scope.
A candidate plan check runs zero tests. Use it to diagnose a changed
entrypoint or selection. ForkSync automatically checks the exact shaped
candidate before readiness and returns failures for correction. A plan
check cannot verify an executable used by the full run. Both roles can
compare the approved Bun and Rustfmt identities with the recipe. Final
review can also inspect the Rustfmt identity from the verified archive.
See the [OpenCode exercise](docs/scala-qualification.md#opencode-capability-qualification)
for the tested scope and limitations.

Use [delivery settings](specs/001-directed-maintenance/contracts/config.md#scala-delivery-settings)
to bind public tool paths or allow a specific foreground package check
through the frozen F0 recipe. The shaped candidate recipe has a separate
readable copy. Both roles can search `batch-state.json` and `history.json`
by field name and read a range of lines. The protected input directory contains
`changes-index.txt` with line numbers in `changes.patch`, including
zero-context ownership boundaries before shaping and the actual
parent-to-child diffs for review. New deliveries show object IDs for binary
changes. The original objects remain reachable through retained Git refs.
Each turn retains its own verified patch. On APFS, unchanged prefixes
can share storage through copy-on-write.

Only a complete failed execution with verified cleanup permits a repair.
By default the roles see command metadata, hashes and outcomes. Set
`FORKSYNC_PUBLIC_FAILURE_LOGS` only for command IDs whose failure output
can be sent to the provider. See the [disclosure limits](specs/001-directed-maintenance/contracts/config.md#scala-delivery-settings).
Never grant the model access to the private journal or runtime profile.

The controller reconstructs one nonempty commit per reference unless you
chose `--series single`. Independent ACCEPT reviews the actual diffs and
recipe. A readiness pass permits the full check. Ordinary delivery requires
independent final acceptance of the exact tip and a complete green execution
before the conditional local branch update. A changed tip requires a new check even with identical files.
The [Scala receipt requirements](specs/001-directed-maintenance/contracts/validation-receipt.md#scala-local-delivery)
describe what the project must produce.

Use `status --json` to see wall and active time, model and writer waits,
observed focused durations, remaining limits and native lane times. A slow
warning compares with the most recent comparable execution in this batch
or the previous accepted one. Missing observations stay unknown. Neither
silence nor timing history changes a deadline.

If a project has independently runnable upstream checks, approve
[limited comparisons](specs/001-directed-maintenance/contracts/config.md#targeted-upstream-comparisons)
with the plan. A complete failed profile can then lead to **review_required**
(exit 1). The original checkout has been returned and the reviewed series
is available at `candidate_ref`. The destination is still at F0. Inspect
`git log`, `last_validation`, `upstream_comparisons`, `assessment` and the
private evidence before using the exact command printed by status.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
forksync-scala resume --run-id "$RUN_ID" --review-reproduced "$SCOPE"
```

This authorizes independent final review of that exact result. It can
spend a model reservation. It cannot waive missing evidence or accept
the result by itself. Ordinary resume leaves a returned candidate in
place. Promotion still requires a supported final PASS, verified release
and unchanged evidence. The actual nonzero exit and assessment remain
available to the next update.

On interruption run `forksync-scala status` or `forksync-scala status --json`
first. Keep the checkout exclusive. For a recoverable hold follow the displayed
command in the same clone.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
forksync-scala resume --run-id "$RUN_ID"
```

**If a turn fails**, check `forksync-scala status --json`.
`Complete` means the controller finished recording the turn. The outcome
can still be `failed`. Check the blocker, `implementation.result`, pending
effect and writer release. A fresh verification failure can appear alongside
the original `recorded_stop`. Preserve both and never retry a possible send.
Keep private transcripts and diagnostics local.

For [`provider.auth`](docs/scala-development.md#provider-authentication-failure),
reconnect the provider in the same OpenCode profile. A completed failed
turn stays failed on `resume`. If writers are released, no effect is pending
and no edits need recovery, preserve the original clone and approve a fresh
delivery in another dedicated clone. Check the source, target and series
again. A new approval can incur charges.

An uncertain send or lost validation exit can block further action. Preserve
the private diagnostics under `.git/forksync-directed/`, including the
journal, sidecars and batch directory. A stop request and each attempted
cancellation are durable before transmission. Resume reconciles a recorded
stop before it can process another turn. If launch was possible and the
private generation cannot be identified, keep the checkout exclusive.
A missing PID cannot authorize another start. An accepted update with checkout return pending has
already moved the branch. Resume can finish returning to it. Exit 0 from
delivery means the checkout is back on the destination. Use the same
`COMMIT` to inspect the result and approve the next endpoint separately.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
git log --reverse --format=fuller COMMIT..HEAD
git diff COMMIT..HEAD
forksync-scala run --target NEXT_COMMIT
```

The next start pair is the previous upstream endpoint and delivered tip.
The original source branch stays intact. No command here pushes.

### Inspect an existing Python update

Run either status command from the maintenance clone or any subdirectory.
The example assumes the Python environment is active.

```sh
cd "$HOME/git/forksync-opencode"
forksync status
"$HOME/git/forksync/target/native/forksync-scala" status
```

Add `--json` for structured output or `--checkout PATH` to inspect another
checkout. Both commands also accept `directed status` for existing scripts.
Python's `status --project-id ID` reads the legacy store.

The first line shows the current operation and a short checkpoint ID when
available. On hold, stderr explains the blocker, any pending prompt and
the next action. Use `status --json` for full commit IDs, recorded evidence,
resource usage and disk measurements.
A successful read exits 0 even when the update is on hold. See the
[status fields](specs/001-directed-maintenance/contracts/cli.md#status-payload-minimum-keys).

Status reads the existing journal without initializing or migrating it. It
closes the read transaction before checking live activity. A dispatched
prompt can trigger bounded GETs to the verified local runtime. Status never
launches OpenCode, dispatches a prompt, runs validation or advances a ref.

### Where to start reading

The [draft](src/test/scala/forksync/DraftContractTest.scala) and
[status](src/test/scala/forksync/StatusContractTest.scala) tests exercise
the CLI against disposable Git checkouts and SQLite journals.
[Main](src/main/scala/forksync/Main.scala) runs one command with ZIO and
distage. [DraftController](src/main/scala/forksync/DraftController.scala)
shares one path for new and interrupted preparations. It commits intent
before Git, pins merge evidence and the provisional ID before retaining refs,
and verifies the switch before recording completion.
[ImplementRun](src/main/scala/forksync/ImplementRun.scala) reconciles the one
approved prompt and checkpoint. To repeat the
[opt-in recovery test](tests/directed/test_scala_implement.py) from the source
root with the project Python environment active, run

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
FORKSYNC_NATIVE_TEST="$(command -v opencode)" FORKSYNC_SCALA_TEST="$PWD/target/native/forksync-scala" \
  PYTHONPATH=src:. python -m unittest tests.directed.test_scala_implement
```

See [Scala controller and process recovery](specs/001-directed-maintenance/testing.md#scala-controller-and-process-recovery)
for the shared suites, external lock control, delivery and crash tests.

[ForkSync](src/main/scala/forksync/ForkSync.scala) coordinates
the read using the [Izumi BIO example](https://github.com/7mind/distage-example/tree/9ffb0066281c9b9233bb38966c5880c52e4dccf1/bifunctor-tagless)
style. The status result is `F[GitError | SnapshotError, Status]`.

The [Scala development proposal](docs/scala-development.md) explains which
lessons from Python guide the work on `run` and `resume`.
