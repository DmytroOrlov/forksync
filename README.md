# ForkSync

ForkSync carries the changes in a fork onto an upstream commit you choose.
It works in a dedicated local clone. OpenCode implements the update and a
separate session reviews it. ForkSync runs the project's full validation
and advances the local destination only after final acceptance.

- [Python CLI](#python-cli) runs, resumes and validates updates.
- [Scala CLI](#scala-cli) reports directed status and checks the native binary.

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

Use a prepared fork with the [tracked inputs](specs/001-directed-maintenance/contracts/config.md#who-supplies-each-input)
and the tools its validation recipe needs. Have a trusted OpenCode executable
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
forksync directed status --json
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
forksync directed status --json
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

### Scala build

On macOS arm64, use GraalVM 25 with sbt and `native-image` on PATH. From the repository root run

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
sbt test
./check-macos.sh
```

The script builds `target/native/forksync-probe` and runs the self-check.
To check the binary or inspect a maintenance clone without rebuilding, use

```sh
./target/native/forksync-probe self-check --json
./target/native/forksync-probe directed status --checkout "$HOME/git/forksync-opencode" --json
```

### What the commands check

**Self-check** reads Git HEAD, writes a pending prompt to a temporary SQLite
database, closes the writer and reopens the snapshot through the status reader.
It starts a shell in a PTY with `/usr/bin/script` and sends Ctrl+C once the
shell is ready. Success requires a SIGINT acknowledgement and shell exit code
42. The CLI checks that the shell has exited, removes the temporary files and
exits with code 0. The native binary reports `"runtime":"native"`.

This checks interrupt delivery inside the PTY only. It leaves the checkout's
journal alone and never starts OpenCode.

**Directed status** accepts `--checkout PATH` and `--json`. Omit the path
to discover the current checkout. Omit `--json` for a summary on stdout and
recovery guidance on stderr. A successful read exits 0 even when the update
is on hold. See the [status fields](specs/001-directed-maintenance/contracts/cli.md#status-payload-minimum-keys).

Status reads the existing journal without initializing or migrating it. It
closes the read transaction before checking live activity. A dispatched
prompt can trigger bounded GETs to the verified local runtime. Status never
launches OpenCode, dispatches a prompt, runs validation or advances a ref.
Continue to use the Python CLI for commands that change the checkout.

### Where to start reading

The [product contracts](src/test/scala/forksync/probe/StatusContractTest.scala)
exercise the CLI against disposable Git checkouts and SQLite journals.
[Main](src/main/scala/forksync/probe/Main.scala) runs one command with ZIO and
distage. [ForkSync](src/main/scala/forksync/probe/ForkSync.scala) coordinates
the read using the [Izumi BIO example](https://github.com/7mind/distage-example/tree/9ffb0066281c9b9233bb38966c5880c52e4dccf1/bifunctor-tagless)
style. The status result is `F[GitError | SnapshotError, Status]`.
