# ForkSync

ForkSync carries a fork's changes onto a selected upstream commit. It keeps
intermediate work in the maintenance clone and advances a local destination
only after project-native validation and independent review.

## First update

Use a clean, dedicated maintenance clone with the upstream commit available
locally. Follow the [installation and first-use guide](specs/001-directed-maintenance/quickstart.md#operator-quickstart-first-update-from-a-prepared-fork)
for macOS, Python 3.15+, Git 2.40+ and a trusted OpenCode executable.

If the clone already has a batch, [check its status](#check-progress-or-resume)
before starting anything. For a new update, run this from the maintenance
clone with the ForkSync environment activated.

```sh
printf 'Upstream commit ID: ' && read -r target &&
printf 'Local destination branch: ' && read -r destination &&
forksync directed run --target "${target:?}" --destination "${destination:?}"
```

Each fresh clone starts independently. Press Enter to accept the proposed
trusted OpenCode path and default model, or enter your own choices. ForkSync
checks the executable before showing the plan. Approving the plan saves the
settings in this clone for reuse. No configuration file is needed.

Check the source, base, target, destination, runtime, model, limits and scope
before approving. ForkSync reuses exact baseline evidence when available.
Otherwise the first update can start with an unmeasured baseline. Add
`--measure-f0` to require that measurement before engineering.

1. IMPLEMENT adapts the fork delta and retains checkpoints and focused checks.
2. Independent ACCEPT reviews the whole candidate and its recipe. Findings
   return to IMPLEMENT for repair.
3. After readiness PASS, the controller runs the full native profile on that
   candidate. Final ACCEPT checks the receipt and required behavior before
   the controller advances the destination. The source branch stays intact.

See [validation and retry rules](specs/001-directed-maintenance/quickstart.md#when-to-expect-the-full-run)
and [how to verify delivery](specs/001-directed-maintenance/quickstart.md#verify-the-result).

## Check progress or resume

Run these commands in the original maintenance clone. Keep its journal,
worktree, selected executable and OpenCode database intact.

```sh
forksync directed status --json
git --no-optional-locks status --short --branch
```

| What you see | What to do |
|---|---|
| Active controller or writers | Leave the checkout exclusive. To stop, press Ctrl+C once in the foreground and [wait for release](specs/001-directed-maintenance/quickstart.md#stop-and-check-release). |
| HOLD with a batch ID | [Check the blocker and resume the same batch](specs/001-directed-maintenance/quickstart.md#resume-a-held-update). Resume can run through local promotion. |
| F0 measurement without a batch | Follow [measurement recovery](specs/001-directed-maintenance/quickstart.md#pre-batch-measurement-recovery-versus-batch-resume). |
| Accepted and done | [Repeat from the accepted tip](specs/001-directed-maintenance/quickstart.md#repeat-maintenance) or [start from new product commits](specs/001-directed-maintenance/quickstart.md#next-update-after-product-commits). |

A rejected report can coexist with a retained checkpoint. Read the
reason, pending effect and release in `status` before acting. Ordinary
`resume` may start writable engineering, consume model turns, run validation
and promote. It cannot convert a rejected historical claim into approval.
See the [recovery rules](specs/001-directed-maintenance/quickstart.md#resume-a-held-update).

### Automatic Telegram completion notifications

If your shell already exports the OpenCode notification plugin's
`TELEGRAM` (bot token) and `TELEGRAM_CHAT_ID`, ForkSync uses the same settings.
With both present, every `directed run` or `directed resume` attempts one
best-effort notification when the command returns, including acceptance,
HOLD, partial recovery, interruption or a reported failure. It includes the
machine, batch and phase when known, elapsed command time, exit/blocker code
and observed release state. It does not send model reports, logs, source,
full checkout paths or credentials.

The credentials are removed from the environment inherited by the engineering
and validation subprocesses of these commands. No Telegram setting is stored
in the batch. `status` and other read-only operations do not notify. A delivery
failure is reported on stderr only, waits at most seven seconds, and never
alters the authoritative result or exit status. SIGKILL, power loss or a
dead network may prevent delivery. Use
`forksync directed status` before acting on a HOLD. To opt out for a command,
run it without either environment variable.

Directed test fixtures remove both variables before launching commands.
For development outside those fixtures, remove them in the parent process
or use `env -u TELEGRAM -u TELEGRAM_CHAT_ID <command>`. ForkSync cannot
distinguish an automated invocation from an operator using the same settings.

## Compare endpoints before an update

Run `forksync directed recommend --target "$target"` in a clean clone to
preview merges and request one OpenCode recommendation. Add `--evidence-only`
for local Git comparisons. The operator chooses the endpoint. See the
[example](specs/001-directed-maintenance/quickstart.md#try-endpoint-advice)
and [endpoint selection design](docs/endpoint-selection/README.md).

## Current design

- [Operator quickstart](specs/001-directed-maintenance/quickstart.md) and [CLI contract](specs/001-directed-maintenance/contracts/cli.md)
- [Product and design baseline](docs/v0.2-design.md) and [active specification](specs/001-directed-maintenance/spec.md)
- [Implementation plan](specs/001-directed-maintenance/plan.md) and [open recovery work](specs/001-directed-maintenance/tasks.md#long-run-recovery-slice-2026-12-19)

## Trial evidence

The [trial index](specs/001-directed-maintenance/research.md#trial-index)
distinguishes accepted updates, held checkpoints and disposable tests.
The [ten-commit update](specs/001-directed-maintenance/research.md#accepted-ten-commit-update-2026-12-18)
reached independent acceptance. The [6,790-commit update](specs/001-directed-maintenance/research.md#ac31884-assisted-acceptance-2026-12-20)
reached final ACCEPT after assisted recovery and an authorized review of
a red receipt. Later product review found regressions in replacement runtimes.
See the [migration lessons and proposed experiment](docs/v0.2-experiment/opencode-migration-lessons.md).
T031, SC-005 and SC-006 remain open.

## Design history

The [coordinator retrospective](design-history/forksync-decision-retrospective-2026-12-11.md),
[direct-loop experiments](docs/v0.2-experiment/coordination.md) and archived
[v0.1](design-history/pre-v02-2026-12-07/README.md),
[V0](design-history/pre-v01-2026-12-04/README.md) and
[original designs](design-history/pre-v0-2026-12-03/README.md) preserve the
reasoning behind earlier decisions. Use the active specification for current requirements.
