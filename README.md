# ForkSync

ForkSync aims to make maintenance of software forks
economically practical through adaptive upstream integration
and model-assisted engineering.

## Current design

[v0.2 product and design baseline](docs/v0.2-design.md)

T027–T030 retain their completed engineering results. T031 delivered an assisted accepted local update at `16d786e` on `c617e09`. This remains the latest confirmed accepted pair. The [earlier F4 review](specs/001-directed-maintenance/research.md#coordinator-acceptance-of-f4-evidence-2026-12-15) covers the one-input correction. The current trial also changed viewer synchronization.

**Next milestone, December 16.** Hand a wanted, manageable update to the operator through the [public CLI](specs/001-directed-maintenance/quickstart.md#choosing-the-first-independent-update). ForkSync should carry implementation, validation, review and repair while the operator continues ordinary OpenCode work. The supervised jump to `978d8a8` is optional. [Bounded recovery](specs/001-directed-maintenance/research.md#t031-bounded-implement-recovery-2026-12-16) resolved the failed IMPLEMENT and saved its three changes at `309b440`. There is no pending effect in that snapshot. F1 and F2 are still open. The batch remains on HOLD. [Foreground controls](specs/001-directed-maintenance/research.md#t031-disposable-foreground-verification-2026-12-16) passed on disposable workloads. Use [repeat maintenance](specs/001-directed-maintenance/quickstart.md#repeat-maintenance) to start from an accepted green delivery. Live cancellation and independent delivery still need evidence. See the [handoff decision](specs/001-directed-maintenance/plan.md#first-independent-cycle-2026-12-16).

A small first run can demonstrate operability. SC-005 still requires substantial wanted work delivered to an independently accepted local branch without bespoke routine coordination. Count every rescue and repeat, even when the eventual delivery succeeds.

See the [living design](docs/v0.2-design.md), [active specification](specs/001-directed-maintenance/spec.md) and [first-use evidence](docs/v0.2-experiment/coordination.md#first-use-architecture-reconciliation--2026-12-13). For the public first-update commands and one-time install, see the [operator quickstart](specs/001-directed-maintenance/quickstart.md#operator-quickstart-first-update-from-a-prepared-fork).

**First useful delivery:** complete a wanted update through engineering, focused checks, final native validation and independent ACCEPT without routine human copying between agents. The operator normally updates weekly and would welcome completion within half a day; this is a usefulness target, not a mandatory timeout. App installation, evolution of fork features between updates, sleep/lid recovery and new resource scheduling are outside this first delivery. See the scope above for the exact boundary and existing recovery guarantees.

The design baseline records the established product intent,
maintenance loops, engineering principles, and open questions.

The completed research series and its limitations are recorded in [quality hypotheses](docs/v0.2-experiment/quality-hypotheses.md#order-of-work-and-boundaries); it is evidence, not a new prerequisite.
The [pilot observations](docs/v0.2-experiment/pilot-63-results.md), [confirmed transport reference](docs/v0.2-experiment/post017-comparison.md), and [live 017 observations](docs/v0.2-experiment/live-017-autonomous-convergence.md) retain experimental results and limitations. These are evidence, not migration-agent instructions. Raw native evidence is local under the ignored `evidence/` directory.

## Existing implementation

Retain the demonstrated thin Git/runtime/lock/receipt/recovery path. Correct mandatory experimental cutoffs, validation evolution and readiness in place; no second controller or research prerequisite. Historical implementations and tests remain reference evidence except for applicable reused guarantees.

## Design history

- [v0.1 design and acceptance records](design-history/pre-v02-2026-12-07/README.md)
- [V0 design archive](design-history/pre-v01-2026-12-04/README.md)
- [Original extended design](design-history/pre-v0-2026-12-03/README.md)

Historical designs and acceptance records are reference material,
not active requirements or implementation instructions.

Historical source revisions remain available in Git history.
