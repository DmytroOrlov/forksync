# ForkSync documentation

[Product and CLI](../README.md) · [Current priority](directed-roadmap.md#current-priority) · [Active specification](../specs/001-directed-maintenance/spec.md)

**Prepare the fork once.** Start with [what a prepared fork provides](../specs/001-directed-maintenance/spec.md#what-makes-a-fork-prepared).
The maintainer simplifies the fork for a less capable model and makes its tests runnable.
See the [OpenCode maintenance guide](https://github.com/DmytroOrlov/opencode/blob/573d6dc78dadae0f99059f0c1c044aabab8ac41b/docs/fork/README.md) on the documentation branch.

**Migrate the prepared fork.** Leave the preparation skill out. Use the
[tracked inputs and approvals](../specs/001-directed-maintenance/contracts/config.md#who-supplies-each-input).
For OpenCode, use `script/n.py` even for a single test.

## Operate a maintenance clone

| Task | Where to start |
|---|---|
| Start an update | [Scala delivery](../README.md#deliver-a-selected-update-locally-with-scala) · [Python quickstart](../specs/001-directed-maintenance/quickstart.md) |
| Define the update | [Endpoint](endpoint-selection/README.md#what-the-command-measures) · [History](../specs/001-directed-maintenance/quickstart.md#select-the-delivery-history) · [Baseline](../specs/001-directed-maintenance/quickstart.md#baseline-evidence) |
| Inspect or recover | [Progress, stop and recovery by situation](../specs/001-directed-maintenance/quickstart.md) · [CLI reference](../specs/001-directed-maintenance/contracts/cli.md) |
| Check delivery and continue | [Verify](../specs/001-directed-maintenance/quickstart.md#verify-the-result) · [Repeat](../specs/001-directed-maintenance/quickstart.md#repeat-maintenance) · [After new commits](../specs/001-directed-maintenance/quickstart.md#next-update-after-product-commits) |

## Understand the directed workflow

[U0 and F0](v0.2-design.md#3-maintenance-vocabulary) are the accepted upstream
and fork commits. The operator chooses target T. The batch delivers onto
endpoint E, normally T. The next update starts from E and the accepted result.

The [Constitution](../.specify/memory/constitution.md) governs the project.
The [design](v0.2-design.md) explains the choices. The [specification](../specs/001-directed-maintenance/spec.md)
defines current obligations. The [roadmap](directed-roadmap.md#current-priority) distinguishes remaining gaps from delivered behavior.

- **Inputs and effects** · [Configuration](../specs/001-directed-maintenance/contracts/config.md) · [Decisions](../specs/001-directed-maintenance/contracts/operation-results.md) · [Validation](../specs/001-directed-maintenance/contracts/validation-receipt.md) · [Journal](../specs/001-directed-maintenance/data-model.md)
- **Development** · [Contributor guidance](../AGENTS.md) · [Scala](scala-development.md) · [Plan](../specs/001-directed-maintenance/plan.md) · [Tasks](../specs/001-directed-maintenance/tasks.md) · [Tests](../specs/001-directed-maintenance/testing.md)

## Experiments and archives

Use these records to investigate a claim. A dated proposal or reproduction procedure grants no authority for a new update.

- [Trial index](../specs/001-directed-maintenance/research.md#trial-index) · [Scala qualification](scala-qualification.md) · [Whole-update measures](v0.2-design.md#measuring-product-outcomes-on-real-migrations) · [Accepted batch](v0.2-experiment/9b31adad-evidence.md)
- December 27 [blind design](../design-history/product-design-memo-2026-12-27.md) · [independent review](../design-history/product-architecture-review-2026-12-27.md) · [assignment](reviews/2026-12-27/02-review.md) · [edit boundary](scala-edit-boundary-2026-12-27.md)
- December 22 [review](../design-history/product-architecture-review-2026-12-22.md) · [writer admission](writer-admission-2026-12-22.md) · [reference experiment](writer-admission-review.md#reference-experiment)
- [Design history and retired paths](../design-history/README.md) · [OpenCode migration lessons](v0.2-experiment/opencode-migration-lessons.md) · [Earlier experiments](v0.2-experiment/) · [Endpoint research](endpoint-selection/README.md)
