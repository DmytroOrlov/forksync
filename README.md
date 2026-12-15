# ForkSync

ForkSync aims to make maintenance of software forks
economically practical through adaptive upstream integration
and model-assisted engineering.

## Current design

[v0.2 product and design baseline](docs/v0.2-design.md)

T027–T030 retain their completed engineering results. T031 delivered an assisted accepted local update at `16d786e`. The [acceptance record](specs/001-directed-maintenance/research.md#coordinator-acceptance-of-f4-evidence-2026-12-15) confirms the context-recovery fix and the independently verified F4 parity-test correction. The next local checkpoint contains the reviewed test change. Maintenance still points to the earlier accepted delivery. Unassisted usefulness (SC-005) remains to be established in real use. See the [quickstart](specs/001-directed-maintenance/quickstart.md) for the existing execution path, engineering context and progress output.

**Operator trial, December 15.** ForkSync shaped `aeaf4c5` on `978d8a8`. The [first native validation](specs/001-directed-maintenance/research.md#t031-first-validation-of-aeaf4c5-2026-12-15) stopped with exit 1 after 41 commands. Its effect remains pending. Preserve the receipt and reconcile cleanup before repair. The two failed checks and the variant drawer witness remain open. No independent ACCEPT or promotion has occurred for this candidate. See the [trial decision](specs/001-directed-maintenance/plan.md#operator-trial-2026-12-15).

The first independent use can be a smaller wanted update. Pick a manageable interval, let ForkSync carry internal slices and findings, and measure how often the operator must intervene. Completing the large trial is optional. Every delivered update still needs full final validation and independent ACCEPT. See [how to choose the interval and handle a HOLD](specs/001-directed-maintenance/quickstart.md#choosing-the-first-independent-update).

See the [living design](docs/v0.2-design.md), [active specification](specs/001-directed-maintenance/spec.md) and [first-use evidence](docs/v0.2-experiment/coordination.md#first-use-architecture-reconciliation--2026-12-13).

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
