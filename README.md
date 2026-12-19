# ForkSync

ForkSync aims to make maintenance of software forks
economically practical through adaptive upstream integration
and model-assisted engineering.

Keep the customized fork advancing through upstream changes with its full
contract preserved and independently accepted. Use [endpoint advice](docs/endpoint-selection/README.md) to compare the
work required now with the risk of doing it twice.

## Compare endpoints before an update

From a clean maintenance clone, run `forksync directed recommend --target "$target"`
with the wanted upstream commit available locally. The prototype previews
merges and asks OpenCode for one recommendation. Add `--evidence-only` to
inspect the Git comparisons without a model. Both modes leave the fork branch
and destination unchanged. See the [OpenCode trial](specs/001-directed-maintenance/quickstart.md#try-endpoint-advice)
for a reproducible example.

## First update

Use a dedicated maintenance clone. The example assumes `~/git/forksync-opencode` is available for a new batch. Preserve any checkout with an unresolved batch and use a separate directory for an independent trial. Keep the development checkout and its hooks intact. Use the [installed console command](specs/001-directed-maintenance/quickstart.md#operator-quickstart-first-update-from-a-prepared-fork) from a clean, eligible ordinary checkout with the target available locally.

**First use.** The [interactive CLI](specs/001-directed-maintenance/quickstart.md#first-use-without-a-settings-file) proposes the native OpenCode build in the local clone's source repository, or the installed command on PATH. Select the executable and model, then approve the plan. No external settings file or historical experiment directory is required.

Select the wanted upstream commit and local destination first. Set the shell variables `target` and `destination` to those values. The current command uses that commit as both E and T.

```sh
: "${target:?Select the wanted upstream commit}" "${destination:?Select the local destination}" &&
cd "$HOME/git/forksync-opencode" &&
"$HOME/git/forksync/.venv/bin/forksync" directed run --target "$target" --destination "$destination"
```

Check the repository, source, base, target, destination, roles, limits and scope in the plan before approving. At any unanswered selection or approval prompt, one Ctrl+C cancels immediately, releases the lock and starts no new maintenance work. Retry the same command when ready. After approval, Ctrl+C requests a scoped stop; leave the controller running while cancelled jobs and their processes drain and shutdown is verified. If a recorded stop remains unresolved, resume the same batch to reconcile it before continuing. See [stop and check release](specs/001-directed-maintenance/quickstart.md#stop-and-check-release).

ForkSync reuses exact baseline evidence when available. Otherwise the first update can start with F0 unmeasured. Use `--measure-f0` for a full baseline check before engineering.

**What happens after approval**

1. IMPLEMENT works through as many slices as needed, retaining checkpoints and focused checks. Unfinished work stays with IMPLEMENT.
2. Independent ACCEPT reviews the whole shaped update and its validation recipe. Findings go back to IMPLEMENT before a full run.
3. After readiness PASS, the controller runs the full native profile on that exact candidate. Only the controller runs it. The same reviewer checks the actual results against the approved scope and prior review. Delivery requires a complete green profile, independent final PASS and the protected local branch update.

A complete red result returns to IMPLEMENT to check the fork delta. A single retry on the same tree requires new successful focused evidence and independent review of its relevance. See the [operator guide](specs/001-directed-maintenance/quickstart.md#opencode-ten-commit-trial) for retry and reuse rules.

Keep the maintenance checkout exclusive while work may still write. Ordinary OpenCode work can continue in other projects. Subsequent updates from the exact accepted tip in the **same** repository reuse settings, the accepted pair and its receipt. For new product commits, use the [new product baseline workflow](specs/001-directed-maintenance/quickstart.md#next-update-after-product-commits) in a fresh maintenance clone.

ForkSync [rechecks process information and waits for short-lived commands](specs/001-directed-maintenance/quickstart.md#automatic-process-rechecks) inside the same run. If you see `Waiting for runtime child PID`, leave the command running. Successful delivery ends with `Accepted | work stopped | private runtime stopped`.

## Current design

- [Living product and design baseline](docs/v0.2-design.md) describes the active two-loop design.
- [Active directed-maintenance specification](specs/001-directed-maintenance/spec.md) covers operator-approved endpoints and delivery.
- [Operator quickstart](specs/001-directed-maintenance/quickstart.md) covers the installed CLI, new product baselines and recovery.
- [Endpoint advice and outer-loop design](docs/endpoint-selection/README.md) covers the read-only collector, model decision, historical architecture changes and corner cases. Both the historical report and the frozen history corpus are linked there. The operator still selects E.

For a substantial new update, start with the actual current fork and the
wanted modern target. An earlier endpoint needs a demonstrated feasibility
reason or separate product value. The historic ten- and sixteen-commit
targets are trial evidence. In particular, the accepted ten-commit endpoint
`2a8604c` is already the upstream baseline of the later trials.

T031, SC-005 and SC-006 remain open. Substantial wanted work, independent
acceptance and actual effort without routine coordinator intervention are
still required to establish usefulness. Weekly updates and completion within
roughly half a day are practical targets.

## Trial evidence

The [modern-target trial on December 19](specs/001-directed-maintenance/research.md#modern-target-trial-terminal-idle-with-running-job-2026-12-19) selected upstream `43c6f6d` from `2a8604c`. The original invocation ended in HOLD after 54m13s with one IMPLEMENT, zero controller validations, an unchanged destination and a still-running focused job. The corrected foreground wait distinguishes positive ongoing work from missing reconciliation evidence and honors optional explicit limits; no acceptance of that migration is claimed.

The [successful ten-commit Mac trial](specs/001-directed-maintenance/research.md#accepted-ten-commit-update-2026-12-18) delivered accepted fork `c6b8f735` on upstream `2a8604c` in 47m03s, with Ember max in both roles, five model turns, one complete green native profile and no routine operator coordination. The operator pushed the accepted branch back to the local development repository. The next wanted update should use the operator's actual product commits and a meaningful new target. The [review and lessons](specs/001-directed-maintenance/opencode-first-10.md#accepted-update-review) distinguish native maintenance acceptance from release qualification and identify avoidable duplicate validation.

The [earlier ten-commit Mac trial](specs/001-directed-maintenance/research.md#ten-commit-trial-outcome-2026-12-18) ended in **HOLD** after 72 minutes. Two full validations used 85.2% of active time. They failed in different tests on the same candidate. The destination stayed at `fe50b73` and independent ACCEPT never ran. OpenCode's updated `dev` at `fb2bd8f` conditionally excludes both affected tabs tests from the required profile. Jump to latest remains required.

The [first Mac attempt](specs/001-directed-maintenance/research.md#operator-admission-failure-2026-12-17) stopped on repository-local `core.hooksPath` before the plan. The [first-use correction and runtime selection](specs/001-directed-maintenance/research.md#normal-opencode-runtime-selection-2026-12-17) have passed disposable exercises. The [unanswered-prompt cancellation defect](specs/001-directed-maintenance/research.md#cancellation-at-an-unanswered-first-use-prompt-2026-12-17) also stopped the operator. Cancellation is now covered by real terminal and redirected-input controls. See [recovery](specs/001-directed-maintenance/quickstart.md#pre-batch-measurement-recovery-versus-batch-resume) if an approved measurement stops.

The replacement clone has a new history of ForkSync operations. The [previous record](specs/001-directed-maintenance/research.md#t031-bounded-implement-recovery-2026-12-16) documents acceptance at `16d786e` on `c617e09` and a later HOLD at `309b440` toward `978d8a8` with F1 and F2 open. The old journal is unavailable at that path. Recovery from a backup is unverified.

The [coordinator retrospective](design-history/forksync-decision-retrospective-2026-12-11.md#the-operator-could-not-reach-the-plan-2026-12-17) records the earlier operating failures and design corrections.

## Existing implementation

Retain the demonstrated thin Git/runtime/lock/receipt/recovery path. Correct mandatory experimental cutoffs, validation evolution and readiness in place; no second controller or research prerequisite. Historical implementations and tests remain reference evidence except for applicable reused guarantees.

## Design history

- [v0.1 design and acceptance records](design-history/pre-v02-2026-12-07/README.md)
- [V0 design archive](design-history/pre-v01-2026-12-04/README.md)
- [Original extended design](design-history/pre-v0-2026-12-03/README.md)

Historical designs and acceptance records are reference material,
not active requirements or implementation instructions.

Historical source revisions remain available in Git history.
