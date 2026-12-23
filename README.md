# ForkSync

ForkSync carries the changes in a fork onto an upstream commit you choose.
It works in a dedicated local clone. OpenCode implements the update and a
separate session reviews it. ForkSync runs the project's full validation
and advances the local destination only after final acceptance.

The current `directed` workflow targets a prepared OpenCode fork on macOS.
It preserves the linear fork-only commit series by default, including each
reference message and author. The approval plan lists the selected IDs.
[Choose a different history](specs/001-directed-maintenance/quickstart.md#select-the-delivery-history)
only when needed. The first delivered commit starts at the selected endpoint.
Repeat updates reuse the delivered series. The original source branch stays
in place. Publishing the result and installing the application are separate
operator decisions.

## First update

[Install ForkSync and prepare a clone](specs/001-directed-maintenance/quickstart.md#operator-quickstart-first-update-from-a-prepared-fork).
You need Python 3.15+, Git 2.40+, the fork's
[tracked inputs](specs/001-directed-maintenance/contracts/config.md#who-supplies-each-input)
and a trusted OpenCode installation outside the maintenance clone.

With the ForkSync environment active, run this in the clean maintenance
clone. If it has been used before, [check progress](#check-progress-or-resume)
first. Enter a commit ID available locally and a separate local branch name.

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

## Check progress or resume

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

### Automatic Telegram completion notifications

If both `TELEGRAM` and `TELEGRAM_CHAT_ID` are set, `run` and `resume`
attempt a completion notification, including on HOLD. Unset either to opt
out. [Notification details and development precautions](specs/001-directed-maintenance/contracts/cli.md#completion-notifications).

## Compare endpoints before an update

Use `forksync directed recommend --target "$target" --evidence-only` for a
local Git comparison. Omit `--evidence-only` to request one OpenCode
recommendation. Review what the provider receives in the
[example](specs/001-directed-maintenance/quickstart.md#try-endpoint-advice).
Selecting and approving the update remains a separate step.

## Current design

Start with the [documentation index](docs/README.md) for operator guides,
[CLI reference](specs/001-directed-maintenance/contracts/cli.md),
[requirements](specs/001-directed-maintenance/spec.md), implementation
contracts, tests and design history.

## Trial evidence

The [trial index](specs/001-directed-maintenance/research.md#trial-index)
distinguishes assisted deliveries, independent runs and held attempts.
The [latest reviewed update to `9b31adad`](specs/001-directed-maintenance/research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21)
delivered locally in 49m06s without intervention in that batch. Earlier
attempts needed help. The review identified missing behavioral checks, a
reported typecheck failure and lessons missing from the delivered fork.
Unattended reliability remains unproven.

## Design history

[Earlier designs and experiments](docs/README.md#experiments-and-archives)
preserve the evidence behind past decisions.
