# ForkSync documentation

[Project overview](../README.md) · [Operator quickstart](../specs/001-directed-maintenance/quickstart.md) · [Trial index](../specs/001-directed-maintenance/research.md#trial-index)

Start with [the proposed next decision](directed-roadmap.md#27-december-2026-review-follow-up). Compare the [blind design memo](../design-history/product-design-memo-2026-12-27.md) with the [complete independent review](../design-history/product-architecture-review-2026-12-27.md). Its conclusions cover [unattended work](../design-history/product-architecture-review-2026-12-27.md#17-what-the-evidence-warrants-about-unattended-work) and [a blinded comparison](../design-history/product-architecture-review-2026-12-27.md#18-one-next-experiment). The [December 22 review](../design-history/product-architecture-review-2026-12-22.md) covers prompt recovery and the selected Git history.

## Operate a maintenance clone

| Task | Where to start |
|---|---|
| Prepare an OpenCode fork | [Installation and first run](../specs/001-directed-maintenance/quickstart.md#operator-quickstart-first-update-from-a-prepared-fork) · [Required files and settings](../specs/001-directed-maintenance/contracts/config.md#who-supplies-each-input) |
| Choose a delivery history | [Single commit or selected series](../specs/001-directed-maintenance/quickstart.md#select-the-delivery-history) · [Ownership and review](../specs/001-directed-maintenance/contracts/operation-results.md#functional-series) |
| Choose an upstream commit | [Compare endpoints](../specs/001-directed-maintenance/quickstart.md#try-endpoint-advice) · [What the comparison measures](endpoint-selection/README.md#what-the-command-measures) |
| Decide whether to measure the starting fork | [Baseline options](../specs/001-directed-maintenance/quickstart.md#baseline-evidence) · [Full validation and retries](../specs/001-directed-maintenance/quickstart.md#when-to-expect-the-full-run) |
| Audit the evidence for a repaired finding | [Runtime observations](../specs/001-directed-maintenance/quickstart.md#what-closes-a-runtime-finding) · [Citation rules](../specs/001-directed-maintenance/contracts/operation-results.md#runtime-citations-with-accept-v8) |
| Investigate a running or stopped command | [Check progress](../specs/001-directed-maintenance/quickstart.md#automatic-process-rechecks) · [Stop and check release](../specs/001-directed-maintenance/quickstart.md#stop-and-check-release) · [Recover a measurement](../specs/001-directed-maintenance/quickstart.md#pre-batch-measurement-recovery-versus-batch-resume) · [Resume a batch](../specs/001-directed-maintenance/quickstart.md#resume-a-held-update) |
| Continue after local delivery | [Verify delivery](../specs/001-directed-maintenance/quickstart.md#verify-the-result) · [Repeat from the accepted pair](../specs/001-directed-maintenance/quickstart.md#repeat-maintenance) · [Use new product commits](../specs/001-directed-maintenance/quickstart.md#next-update-after-product-commits) |
| Use an explicit configuration | [Configuration schema](../specs/001-directed-maintenance/contracts/config.md#schema) · [Initialize, run and resume](../specs/001-directed-maintenance/quickstart.md#running-and-recovering-a-batch) |

## Understand the directed workflow

**U0** is the upstream base of the starting fork **F0**. The operator
chooses the wanted upstream target **T**. The endpoint **E** is the commit
onto which this batch carries the fork changes. `run --target` uses E = T.
An explicit configuration can identify an earlier endpoint and retain T
as context. A successful batch records E and the delivered fork commit as
the next accepted pair.

The [Constitution](../.specify/memory/constitution.md) governs the project.
The [v0.2 design](v0.2-design.md) explains the product and its longer-term
direction. The [active specification](../specs/001-directed-maintenance/spec.md)
defines the current scope and success criteria.

| Reference | What it answers |
|---|---|
| [CLI](../specs/001-directed-maintenance/contracts/cli.md) | Which commands can write, what status reports and how to interpret exits |
| [Configuration](../specs/001-directed-maintenance/contracts/config.md) | Which inputs come from Git, the operator and OpenCode, and what stays frozen |
| [Operation results](../specs/001-directed-maintenance/contracts/operation-results.md) | How IMPLEMENT and independent ACCEPT report decisions and resolve findings |
| [Validation](../specs/001-directed-maintenance/contracts/validation-receipt.md) | What establishes execution, cleanup, retry eligibility and permission to assess a nonzero exit |
| [Data model](../specs/001-directed-maintenance/data-model.md) | What the journal stores and how writes survive interruption |
| [Scala development](scala-development.md) | How the proposed Scala workflow builds on the Python trials, from read-only status to a recoverable update |
| [Implementation plan](../specs/001-directed-maintenance/plan.md) · [Tasks](../specs/001-directed-maintenance/tasks.md) | Where the code lives and which engineering and product checks remain open |
| [Contributor instructions](../AGENTS.md) · [Testing](../specs/001-directed-maintenance/testing.md) | How to exercise the public workflow and separate scripted tests from native evidence |

## Experiments and archives

For real update outcomes, start with the [trial index](../specs/001-directed-maintenance/research.md#trial-index).
Read the [measures for a whole update](v0.2-design.md#measuring-product-outcomes-on-real-migrations)
alongside the [independent review of the accepted 9b31adad batch](../specs/001-directed-maintenance/research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21).
A single accepted batch can follow earlier unsuccessful attempts.

- [Independent review brief, December 27](reviews/2026-12-27/01-product.md) starts in a fresh conversation outside this project. Give the reviewer only the text of the first brief. After the first memo, send [the review assignment](reviews/2026-12-27/02-review.md). It separates product design, implementation, observed outcomes and earlier opinions.
- [December 27 Scala edit boundary](scala-edit-boundary-2026-12-27.md) connects earlier Python failures to the observed overwrite refusal, compares checkpoint guarantees and separates model repair from an unsafe continuation.
- [December 22 investigation](writer-admission-2026-12-22.md) separates the real pre-dispatch HOLD from a reproduced unsafe dispatch. The [reference experiment](writer-admission-review.md#reference-experiment) remains runnable.
- [9b31adad measurements](v0.2-experiment/9b31adad-evidence.md) preserve ownership counts, runtime controls, validation cost, history reconstruction and endpoint comparisons.
- [Endpoint selection](endpoint-selection/README.md) separates the available command from the proposed outer loop and links to the frozen research corpus.
- [OpenCode migration lessons](v0.2-experiment/opencode-migration-lessons.md) cover the assisted migration and a proposed experiment. [Ten-commit engineering notes](../specs/001-directed-maintenance/opencode-first-10.md) apply to an earlier pair.
- [Experimental coordination log](v0.2-experiment/coordination.md), [pilot results](v0.2-experiment/pilot-63-results.md), [quality hypotheses](v0.2-experiment/quality-hypotheses.md), [017 comparison](v0.2-experiment/post017-comparison.md) and [live 017](v0.2-experiment/live-017-autonomous-convergence.md) preserve dated observations. Paths under `evidence/` refer to private files excluded from Git.
- The [experimental coordinator](v0.2-experiment/forksync.coordinate.md) and its pilot instructions are historical. The controller uses [packaged instructions](../src/forksync/directed/instructions/) pinned by the [configuration contract](../specs/001-directed-maintenance/contracts/config.md).
- [Design history](../design-history/README.md) lists the original designs, V0 and v0.1 snapshots, early v0.2 decisions and the retrospective. Its [guide to old links](../design-history/README.md#reading-old-references) maps former repository paths to the archived files.
