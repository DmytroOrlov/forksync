# ForkSync

ForkSync aims to make maintenance of software forks
economically practical through adaptive upstream integration
and model-assisted engineering.

## Current design

[v0.2 product and design baseline](docs/v0.2-design.md)

T027–T030 retain their completed engineering results. The [T031 record](specs/001-directed-maintenance/research.md#t031-implementation-and-measurements-2026-12-14) covers recovery of the large native export, checkpointing, live coexistence and subsequent engineering. See the [quickstart](specs/001-directed-maintenance/quickstart.md) for resume with optional engineering evidence and progress output. Only independent acceptance of the exact final update and local promotion establish delivery.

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
