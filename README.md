# ForkSync

ForkSync aims to make maintenance of software forks
economically practical through adaptive upstream integration
and model-assisted engineering.

## First update

The [OpenCode ten-commit trial](specs/001-directed-maintenance/quickstart.md#opencode-ten-commit-trial) uses a dedicated maintenance clone. The example assumes `~/git/forksync-opencode` is available for a new batch. Preserve any checkout with an unresolved batch and use a separate directory for an independent trial. Keep the development checkout and its hooks intact. Use the [installed console command](specs/001-directed-maintenance/quickstart.md#operator-quickstart-first-update-from-a-prepared-fork) from a clean, eligible ordinary checkout with the target available locally.

**First use.** The [interactive CLI](specs/001-directed-maintenance/quickstart.md#first-use-without-a-settings-file) proposes the native OpenCode build in the local clone's source repository, or the installed command on PATH. Select the executable and model, then approve the plan. No external settings file or historical experiment directory is required.

```sh
cd "$HOME/git/forksync-opencode" &&
"$HOME/git/forksync/.venv/bin/forksync" directed run --target 2a8604c --destination forksync/first-10
```

Check the repository, source, base, target, destination, roles, limits and scope in the plan before approving. At any unanswered selection or approval prompt, one Ctrl+C cancels immediately, releases the lock and starts no new maintenance work. Retry the same command when ready. After approval, request a stop and wait for the controller's release report.

After approval ForkSync reuses exact available F0 evidence or, on first use, records F0 as unmeasured and proceeds without the duplicate full initial run. Use `--measure-f0` when full baseline measurement is needed before engineering. The final exact candidate still requires complete green validation and independent ACCEPT. On a complete red profile, ordinary target updates return to IMPLEMENT to check the fork delta against upstream evidence. One retry on the same tree requires new successful evidence tied to the failure. Persistent red requires a material fork repair or a blocker. Neither model role runs the full profile or leaves background jobs. ForkSync generates a compact validation qualification from the actual receipt; subsequent updates reuse the accepted receipt automatically. Keep the maintenance checkout exclusive while work may still write. Ordinary OpenCode work can continue in other projects. Subsequent updates reuse settings and the accepted pair in the **same** repository.

ForkSync [rechecks process information and waits for short-lived commands](specs/001-directed-maintenance/quickstart.md#automatic-process-rechecks) inside the same run. If you see `Waiting for runtime child PID`, leave the command running. Successful delivery ends with `Accepted | work stopped | private runtime stopped`.

## Current design

The [ten-commit Mac trial](specs/001-directed-maintenance/research.md#ten-commit-trial-outcome-2026-12-18) ended in **HOLD** after 72 minutes. Two full validations used 85.2% of active time. They failed in different tests on the same candidate. The destination stayed at `fe50b73` and independent ACCEPT never ran. OpenCode's updated `dev` at `fb2bd8f` conditionally excludes both affected tabs tests from the required profile. Jump to latest remains required.

The [first Mac attempt](specs/001-directed-maintenance/research.md#operator-admission-failure-2026-12-17) stopped on repository-local `core.hooksPath` before the plan. The [first-use correction and runtime selection](specs/001-directed-maintenance/research.md#normal-opencode-runtime-selection-2026-12-17) have passed disposable exercises. The [unanswered-prompt cancellation defect](specs/001-directed-maintenance/research.md#cancellation-at-an-unanswered-first-use-prompt-2026-12-17) also stopped the operator. Cancellation is now covered by real terminal and redirected-input controls. See [recovery](specs/001-directed-maintenance/quickstart.md#pre-batch-measurement-recovery-versus-batch-resume) if an approved measurement stops.

The replacement clone has a new history of ForkSync operations. The [previous record](specs/001-directed-maintenance/research.md#t031-bounded-implement-recovery-2026-12-16) documents acceptance at `16d786e` on `c617e09` and a later HOLD at `309b440` toward `978d8a8` with F1 and F2 open. The old journal is unavailable at that path. Recovery from a backup is unverified.

T031, SC-005 and SC-006 remain open. A small trial can establish operability. Substantial wanted work, independent acceptance and actual effort without routine coordinator intervention are still required to establish usefulness. Weekly updates and completion within roughly half a day are practical targets.

See the [living design](docs/v0.2-design.md), [active specification](specs/001-directed-maintenance/spec.md) and [coordinator retrospective](design-history/forksync-decision-retrospective-2026-12-11.md#the-operator-could-not-reach-the-plan-2026-12-17).

## Existing implementation

Retain the demonstrated thin Git/runtime/lock/receipt/recovery path. Correct mandatory experimental cutoffs, validation evolution and readiness in place; no second controller or research prerequisite. Historical implementations and tests remain reference evidence except for applicable reused guarantees.

## Design history

- [v0.1 design and acceptance records](design-history/pre-v02-2026-12-07/README.md)
- [V0 design archive](design-history/pre-v01-2026-12-04/README.md)
- [Original extended design](design-history/pre-v0-2026-12-03/README.md)

Historical designs and acceptance records are reference material,
not active requirements or implementation instructions.

Historical source revisions remain available in Git history.
