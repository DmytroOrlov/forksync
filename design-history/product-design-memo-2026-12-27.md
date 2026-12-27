# Decision memo — Weekly maintenance of a personal fork

*Archive note, 27 December 2026.* The reviewer wrote this before receiving the project, implementation, trial record and previous recommendations. It responds to the [blind product brief](../docs/reviews/2026-12-27/01-product.md). The [subsequent review](product-architecture-review-2026-12-27.md) records the comparison. The assumptions and examples below belong to the initial proposal.

---

**Status** · Initial design, before reviewing the existing system.

**Recommendation** · Build a small, persistent local coordinator around Git, the project's existing tools and a replaceable coding assistant. Give it responsibility for completing an approved update, including verification and bounded repairs.

## 1. Two examples that determine the design

### Example A — An upstream improvement replaces a personal change

My fork of a reporting utility contains two commits.

- Alice's *Honor NO_COLOR* disables terminal colors.
- Ben's *Add --total* calculates a total for the report.

I approve revision T, request preservation of the commit series and authorize empty commits where upstream has completely absorbed a change.

T introduces native NO_COLOR support, corrects the parsing of quoted commas and reorganizes the report renderer. Alice's change appears redundant. Ben's conflicts.

The coordinator prepares an isolated candidate based on T. The assistant adapts Ben's change to the new renderer. Independent checks establish that native color suppression works on both output streams, quoted commas remain correctly parsed and the total for a known fixture is exactly 42.50.

I receive a locally built, tested branch with Alice's original authorship and message on an empty commit, followed by Ben's adapted commit. The report explains why Alice's implementation disappeared.

Next week the coordinator recognizes the previous equivalence decision, retains the color checks and avoids reconstructing obsolete code.

Change one assumption. The next available assistant can propose patches but cannot execute commands. The coordinator applies its proposals, runs the checks and returns failures automatically. The acceptance criteria remain identical. More exchanges may consume the budget. If they do, I receive an unfinished candidate with its evidence preserved.

### Example B — A convincing success causes data loss

My synchronization utility moves removed files into a recovery directory. Upstream T introduces a parallel cleanup stage.

The personal patch applies cleanly. The project builds, its test suite passes and the assistant reports success.

An independent fixture contains an orphaned file with known contents. After synchronization, the file has disappeared from both its original location and the recovery directory. The new cleanup stage bypassed my modification.

That observation invalidates the update.

The assistant can repair the new path under the existing authorization. Verification must demonstrate both recoverability and the continued operation of upstream's parallel cleanup.

Suppose T also introduces an explicit permanent-deletion option. My existing policy does not settle whether that option should override recovery. The coordinator preserves the candidate and asks me to choose between permitting an explicit exception and disabling that option.

Until I decide, my original fork remains usable and the update counts as unfinished. Next week, the recorded decision and regression fixture travel forward, or the unresolved question remains visible.

## 2. Requirements and assumptions

Requirements include an exact upstream target, protected original work, preservation of valued behavior and upstream improvements, optional history fidelity, independent verification, bounded expenditure and minimal human coordination. Publication and installation are excluded.

Assumptions are that the project can be built locally, important behavior can be expressed through representative checks, and at least one available assistant supports automated exchanges. I would validate these assumptions early.

Four hours is my initial interpretation of half a day. The 99% completion ambition is an empirical target.

## 3. Proposed operating model

The durable unit of work is an approved update recorded independently of any assistant conversation.

| Stage | Responsibility |
|---|---|
| Prepare | Record the original commit, exact target, personal changes, behavioral expectations and available resources. |
| Authorize | Present the proposed scope, history policy, permitted repairs, provider access and spending limits for approval. |
| Construct | Create an isolated working copy and replay the personal changes. Delegate uncertain adaptations to the assistant. |
| Verify | Independently build and exercise the exact candidate, compare relevant behavior against both starting versions and inspect the resulting history. |
| Repair | Feed concrete failures back to the assistant automatically, retaining attempts and enforcing cumulative limits. |
| Deliver | Expose the verified local branch, usable build, evidence, remaining uncertainty and next-update records. |

The coordinator owns execution, checkpoints, accounting and completion status. The assistant proposes technical changes and explains its reasoning. I retain authority over consequential changes in intended behavior, scope, expenditure and history policy.

Acceptance checks are maintained separately from candidate modifications. The assistant cannot silently weaken them to obtain a pass.

Every interrupted run retains its starting references, candidate, attempted changes, verification results and remaining budget. A replacement assistant can resume from that record. A changed target requires fresh validation.

CPU, memory and concurrency limits protect ordinary laptop use. Budget accounting reserves time and resources for final verification.

## 4. The strongest simpler alternative

Use Git worktrees, rebase or cherry-pick, recorded conflict resolutions, existing test commands and a coding assistant operating directly in the repository. Maintain a short checklist of personal behavior.

I would benchmark this approach first.

| Cost | Direct tools | Proposed coordinator |
|---|---|---|
| Preparation | Low | Higher, especially behavioral checks |
| Routine machine time | Potentially lower | Additional verification and bookkeeping |
| Failed attempts | Often require human intervention | Automated within a shared budget |
| Model consumption | Potentially lower | Additional diagnosis and repair exchanges |
| Human attention | Variable, including session handoffs | Primarily approval and genuine decisions |
| Later repairs | Depends heavily on review quality | Expected reduction from independent checks |
| Following weeks | Git reuse and personal knowledge | Reusable decisions, evidence and regression checks |
| Maintenance | Little additional machinery | Coordinator and provider adapters must be maintained |

I would compare cumulative cost across multiple weekly updates, including setup, every failed attempt, interruptions, machine occupancy, model charges, later repairs and maintenance. I would record elapsed time and active human attention separately.

The strongest argument against my recommendation is that the coordinator may become a second software project whose maintenance costs exceed the effort saved. Its accumulated behavioral assumptions can also become stale and systematically reject legitimate upstream improvements.

## 5. Guarantees worth paying for

I would prioritize four properties.

1. The original work remains recoverable without relying on the assistant.
2. Completion requires independent evidence tied to the exact delivered revision.
3. Authorization and cumulative spending limits survive retries, crashes and provider changes.
4. Every personal change has an accountable outcome, including adaptations, replacements and omissions.

I would accept additional machine time, occasional conservative stops and an initial investment in behavioral fixtures. I would explicitly disclose untested behavior and residual uncertainty.

## 6. Predictions and reversal criteria

My prediction is that silent behavioral regressions will produce the greatest cumulative cost, particularly when upstream changes responsibility boundaries while patches still apply cleanly.

To disprove it, classify failures across historical update replays and prospective runs. Include delayed discoveries and repair costs. If conflicts, infrastructure failures, provider limitations or coordinator maintenance consistently dominate, redirect investment accordingly.

Define ordinary updates before measuring them. Count every approved ordinary update in the denominator, including budget exhaustion, abandoned candidates and later-discovered repairs. Track completion without further coordination, elapsed time, human attention and defects discovered through subsequent updates.

I would reconsider the coordinator if direct tools achieve comparable reliability and attention costs, or if maintaining its checks consumes most of the savings. I would reconsider the four-hour target if reliable verification alone regularly exceeds it.

The proposed architecture is deliberately limited to persistent coordination, isolated Git operations, replaceable assistance and independent acceptance. Additional machinery must earn its place through measured failures.

Initial design recorded. Ready for the review materials.
