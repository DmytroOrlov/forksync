# ForkSync documentation

## Operate a maintenance clone

[Prepare the fork once](../specs/001-directed-maintenance/spec.md#what-makes-a-fork-prepared).
Keep the preparation skill out of migration. Use `script/n.py` for every
local OpenCode test. See the [OpenCode preparation example](https://github.com/DmytroOrlov/opencode/blob/573d6dc78dadae0f99059f0c1c044aabab8ac41b/docs/fork/README.md).
For existing work use the CLI that owns the journal.

| CLI | Start | Check progress or recover |
|---|---|---|
| Scala | [Local delivery](../README.md#deliver-a-selected-update-locally-with-scala) | [Check a Scala update](../README.md#check-a-scala-update) |
| Python | [First update](../README.md#first-update) | [Progress and recovery](../README.md#check-progress-or-resume) · [Operator guide](../specs/001-directed-maintenance/quickstart.md) |

[CLI reference](../specs/001-directed-maintenance/contracts/cli.md) · [Inputs and approvals](../specs/001-directed-maintenance/contracts/config.md) · [Endpoint selection](endpoint-selection/README.md)

## Understand the directed workflow

Develop ForkSync in the source checkout. The dedicated maintenance clone
belongs to the fork being updated. Its local delivery approval leaves the fork unpublished.
Sharing ForkSync commits follows the development assignment.

- [Operator outcome](../specs/001-directed-maintenance/spec.md#operator-outcome-and-first-use-boundary-2026-12-14) · [Current priority](directed-roadmap.md#current-priority) · [Constitution](../.specify/memory/constitution.md)
- [Design](v0.2-design.md) · [Decisions](../specs/001-directed-maintenance/contracts/operation-results.md) · [Receipts](../specs/001-directed-maintenance/contracts/validation-receipt.md) · [Journal](../specs/001-directed-maintenance/data-model.md)
- [Contributor guidance](../AGENTS.md) · [Scala](scala-development.md) · [Plan](../specs/001-directed-maintenance/plan.md) · [Tasks](../specs/001-directed-maintenance/tasks.md) · [Tests](../specs/001-directed-maintenance/testing.md)

## Experiments and archives

Use these records to investigate a claim. A dated proposal or reproduction procedure grants no authority for a new update.

- [Trial index](../specs/001-directed-maintenance/research.md#trial-index) · [Scala qualification](scala-qualification.md) · [Whole-update measures](v0.2-design.md#measuring-product-outcomes-on-real-migrations) · [Accepted batch](v0.2-experiment/9b31adad-evidence.md)
- December 27 [blind design](../design-history/product-design-memo-2026-12-27.md) · [independent review](../design-history/product-architecture-review-2026-12-27.md) · [assignment](reviews/2026-12-27/02-review.md) · [edit boundary](scala-edit-boundary-2026-12-27.md)
- December 22 [review](../design-history/product-architecture-review-2026-12-22.md) · [writer admission](writer-admission-2026-12-22.md) · [reference experiment](writer-admission-review.md#reference-experiment)
- [Design history and retired paths](../design-history/README.md) · [OpenCode migration lessons](v0.2-experiment/opencode-migration-lessons.md) · [Earlier experiments](v0.2-experiment/) · [Endpoint research](endpoint-selection/README.md)
