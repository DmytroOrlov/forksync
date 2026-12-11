# ForkSync

ForkSync aims to make maintenance of software forks
economically practical through adaptive upstream integration
and model-assisted engineering.

## Current design

[v0.2 product and design baseline](docs/v0.2-design.md)

v0.2 has a directed controller implementation. The active [feature specification](specs/001-directed-maintenance/spec.md) and [thin-controller correction decision](docs/v0.2-experiment/coordination.md#thin-controller-correction-2026-12-11) define the remaining work. The next wanted real migration is the delivery test; no further preparatory architecture or calibration program is required.

The design baseline records the established product intent,
maintenance loops, engineering principles, and open questions.

The completed research series and its limitations are recorded in [quality hypotheses](docs/v0.2-experiment/quality-hypotheses.md#order-of-work-and-boundaries). The next real migration through the directed controller is the delivery experiment.
The [pilot observations](docs/v0.2-experiment/pilot-63-results.md), [confirmed transport reference](docs/v0.2-experiment/post017-comparison.md), and [live 017 observations](docs/v0.2-experiment/live-017-autonomous-convergence.md) retain experimental results and limitations. These are evidence, not migration-agent instructions. Raw native evidence is local under the ignored `evidence/` directory.

## Existing implementation

The directed entry path reuses selected native Git, runtime, lock and validation-recipe mechanisms. The current correction removes unneeded validation-specific machinery while retaining execution, independent acceptance and recovery guarantees. Historical v0.1 orchestration and its tests are retained as reference and for applicable reused behavior, not as additional v0.2 delivery requirements. A prior synthetic regression result is not real migration acceptance.

## Design history

- [v0.1 design and acceptance records](design-history/pre-v02-2026-12-07/README.md)
- [V0 design archive](design-history/pre-v01-2026-12-04/README.md)
- [Original extended design](design-history/pre-v0-2026-12-03/README.md)

Historical designs and acceptance records are reference material,
not active requirements or implementation instructions.

Historical source revisions remain available in Git history.
