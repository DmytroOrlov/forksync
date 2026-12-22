# ForkSync design history

For current work use the [documentation index](../docs/README.md),
[Constitution](../.specify/memory/constitution.md) and
[directed specification](../specs/001-directed-maintenance/spec.md).

The snapshots below preserve the wording, task status and authority in
effect at the time. A reference to a “current” version or a pending action
inside a snapshot belongs to that snapshot.

## Snapshots

| Date | Archive | Contents |
|---|---|---|
| 2026-12-03 | [Pre-V0](pre-v0-2026-12-03/README.md) · [Manifest](pre-v0-2026-12-03/manifest.json) | Original design, Constitution 1.0.0, contracts and scope revision |
| 2026-12-04 | [V0](pre-v01-2026-12-04/README.md) · [Manifest](pre-v01-2026-12-04/manifest.json) | Product contract, plan, tests and earlier acceptance history |
| 2026-12-07 | [v0.1](pre-v02-2026-12-07/README.md) · [Manifest](pre-v02-2026-12-07/manifest.json) | Configuration, architecture, Constitution 2.0.0 and S1/S2 records |
| 2026-12-07 | [Independent review](v02-independent-review-2026-12-07.md) | Product cost, responsibility for coordination and evidence quality |
| 2026-12-08 | [First direct run](v02-direct-loop-2026-12-08/observation.md) | Move from a separate coordinator to direct engineering and review |
| From 2026-12-11 | [Decision retrospective](forksync-decision-retrospective-2026-12-11.md) | Decisions, observed failures and later corrections |
| 2026-12-22 | [Independent product and architecture review](product-architecture-review-2026-12-22.md) | What to retain, what to simplify, prompt admission and delivery of the selected history |

## Reading old references

Some relative links assume the original repository layout. The independent
review also contains workstation paths ending in `:line`. Those line numbers
refer to the reviewed versions and may differ from the surviving copies.
Use these references to locate the relevant material.

| Reference in an archived document | Preserved material |
|---|---|
| V0 Constitution | [Constitution 2.0.0](pre-v02-2026-12-07/repository/.specify/memory/constitution.md), also identified by the [V0 manifest](pre-v01-2026-12-04/manifest.json) |
| V0 validation and acceptance | [Original contract](pre-v01-2026-12-04/repository/specs/001-autonomous-fork-maintenance/contracts/validation-acceptance.md) |
| v0.1 feature directory | [Specification](pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/spec.md) · [Plan](pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/plan.md) · [S1](pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/acceptance-s1.json) · [S2](pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/acceptance-s2.json) |
| Early v0.2 design and pilot | [Design after review](v02-direct-loop-2026-12-08/v0.2-design.md) · [Coordination protocol](v02-direct-loop-2026-12-08/coordination.md) · [Coordinator prompt](v02-direct-loop-2026-12-08/forksync.coordinate.md) |

For later results, see the [experimental log](../docs/v0.2-experiment/coordination.md)
and [directed trial index](../specs/001-directed-maintenance/research.md#trial-index).
Local evidence directories and native session exports are outside the repository.
