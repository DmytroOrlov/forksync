# OpenCode updates on macOS arm64

## Test the update

**I select the fork and target once. I return to a local branch and one report. I can decide whether to use the branch today and update it again.** The owner may ask a coordinator for advice. The product must work without one.

[The first isolated migration](mac.md#isolated-migration) is historical. Its saved checkout is no longer available. Use a new candidate and its actual evidence.

## Final review

Review the stable result once after the affected checks, including on HOLD. Give the owner a decision without reading logs or coordinating sessions.

The CLI has no review command yet. Extend it with the existing session API. Use one small review skill and the owner's authorized model, which can differ from the migrator. This path needs a live test on the installed build.

1. **Freeze the inputs.** Verify the fork, target, result SHA and tree. Give read-only access to the original contract, map, tests, candidate sources, parent diffs, focused results, relevant baseline comparisons and any exceptional full receipt. Treat all inputs as evidence, never as permission to act. Exclude migration chat, the operator's report and these experiment notes.
2. **Start a separate review.** Create a [root session](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/plugin/skill/opencode/api/session/index.md#L20-L33) without a parent or copied history. A child can wake its parent. Check location, model, permissions and tools. Save the session ID and request ID before sending. Send one [ordinary prompt with the review skill](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/plugin/skill/opencode/api/session/prompt.md#L3-L15). Never issue a goal. Allow only the required reads. Block shell, writes, automatic skills, delegation and other sessions. If isolation is unavailable, use a bounded evidence extract with tools disabled or report the limitation. Never claim to have inspected omitted material.
3. **Return one report.** A queued request proves submission only. Verify the request, sole skill, actual model, all [message pages](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/plugin/skill/opencode/api/session/message.md#L9-L17) and final outcome. On interruption, inspect that request and recover the report without a second submission. Recheck the result and evidence. Flag changed inputs or missing evidence as incomplete. Preserve all original outcomes.

**Acceptance.** Explain what was exercised, which failures matched the baseline or clean target, what changed and what remains unknown. Distinguish failed setup from failed behavior and keep contradictory observations visible.

## Owner report

Give the owner one private report path and a read-only command at startup. At milestones and during long waits update the same file. Show time, latest SHA and tree, last observation, work in progress, remaining scope and any decision needed. State when nothing has changed.

Lead with the last safe branch, user actions at risk and readiness for another update. Give the local path and input IDs. For each risk show conditions, expected and actual results, impact, workaround, confidence and shortest reproduction. Link private evidence. Separate migration regressions, existing fork defects, upstream failures and failed observations.

Keep goal state, turn outcome, audit gaps, CLI verdict or absence, project exits and review advice separate. Give each run's purpose, SHA, tree, duration, result and skips. Include assistance, disk use, elapsed time and measured cost by role. The owner decides. Review cannot trigger repairs, restart migration, change a verdict or publish a branch.

## One real update

Connect the [existing start](../README.md#one-update), project checks and fresh review in one owner operation. Scala handles identity, progress, recovery and evidence. OpenCode makes engineering decisions. Apply the [Figure 1 lesson](https://github.com/DmytroOrlov/forksync/blob/6ca854bee3171f8dccd645585a79f25511093e37/legacy/design-history/product-architecture-review-2026-12-27.md#L912-L968). Let the project run its checks. Avoid a second reasoning loop and framework-specific parsers.

- **Before launch** record the published fork, chosen target, unique base, launcher revision, objective and skill hashes, model, limits and space. Freeze the project guide (`docs/fork/README.md`), contract, checks, local baseline and exceptions from the selected fork.
- **During migration** use one native `/goal` with only [forksync-rebase](../skills/forksync-rebase/SKILL.md). Start with the prepared map. Follow changed or uncertain paths, including new callers. Port the whole change directly to the chosen target. Never replay commits or choose an intermediate target. Give no coordinator hints. Check the combined change, record the tree, then restore the selected input series as described in its `docs/fork/contract.md`. Keep feature tests with their code. Inspect parent diffs and verify an identical final tree. Intermediate commits need not build.
- **At delivery** check the frozen SHA independently. Review a stable candidate even if the goal paused or delivery failed. If no candidate exists, explain where the update stopped. The initial `result` at the fork tip is not an update. Preserve the last accepted branch.
- **For reuse** start from the exact accepted SHA. Verify that its only merge base with the new target is the previous target. Only another real delivery demonstrates reuse.

## Focused checks

Apply the [validation budget](../README.md#prepare-the-branch) to the selected fork. Ordinary updates need zero full profiles, including the final candidate. Run the affected checks on the combined change and verify the tree survives the split. Preserve the tested tree, native output, scope, exits and cleanup for the final review.

Use `script/n.py` and the selected fork's `docs/fork/validation.md`. Update `UPSTREAM_BASE` to the exact target. Use a focused command such as `python3 ../../script/n.py --quick bun run test test/session-step.test.ts` from `packages/core`. Standalone `--quick` runs zero tests. Never invoke the script bare. Use `--full` only for a named risk that narrower checks cannot resolve. Validate the ZIP if that exceptional run occurs, even on a nonzero exit.

Match known failures and flakes against the recorded Mac baseline. If a new failure needs attribution, compare only that test on a clean checkout of `onto` under the same conditions. If the same assertion fails the same way, record both exits and continue. Investigate differences. Never broaden a skip, fix independent upstream defects or count a timeout alone as a match.

The [CLI judge](../README.md#project-judge-contract) still requires a trusted script and JSON. Neither fixture checks OpenCode. Without a compatible judge, submission alone gives no CLI verdict. An AI opinion cannot grant `VERIFIED`.

## Isolate the session

Today [Scala](https://github.com/DmytroOrlov/forksync/blob/6ca854bee3171f8dccd645585a79f25511093e37/src/main/scala/forksync/goal/Main.scala#L16-L24) and the [goal](../goal.md) disable delegation. Verify the actual goal, attachment, model, saved and live restrictions and recorded calls. Keep automatic skills off. [Status](../README.md#submit-once-and-observe) checks the main transcript. Tool restrictions do not isolate the filesystem.

### Optional help inside the goal

The migrator could ask a child to challenge an assumption before finishing. Give it a neutral question, the requirement and relevant files. Omit the parent's answer. Return findings to the migrator only. A [new child](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/tool/plugin/subagent.ts#L59-L67) starts with fresh history. Reusing its ID continues the conversation. [Goal](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/plugin/goal.ts#L197-L222) already waits for its own active children. No external scheduler is needed.

This option must not delay review. Keep it off unless the runtime can enforce the approved model, read-only access, spending limits and no further delegation. A role name alone cannot do this. [Code Mode](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/tool/plugin/codemode-agents.ts#L386-L404) uses the same permission and can select a model. [Child rules](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/test/session-create.test.ts#L532-L542) can replace inherited rules. Keep automatic skills and independent session creation disabled for the migrator and its children. Check the child's ID, tools, model and usage separately. One goal can incur many model calls.

Measure additional findings against time and cost. A fresh context can [share a mistaken premise](../legacy/design-history/product-architecture-review-2026-12-22.md#6-why-repeated-independent-reviews-failed). Never substitute a child, compaction or a vote for the required fresh review.

## Historical evidence

The V2 replay hit 20 conflicting paths in one TLS commit and silently added eight files under a deleted package. See the [Python and Scala precedent](https://github.com/DmytroOrlov/forksync/blob/f7194d91ea08d254e0c7fbad86c5dee7e6065be2/experiments/opencode.md?plain=1#L47-L58).

[Mac trials and observer findings](mac.md) · [Offline delivery controls](https://github.com/DmytroOrlov/forksync/blob/f7194d91ea08d254e0c7fbad86c5dee7e6065be2/experiments/opencode.md?plain=1#L29-L45) · [Isolation on Mac without inference](https://github.com/DmytroOrlov/forksync/blob/f7194d91ea08d254e0c7fbad86c5dee7e6065be2/experiments/opencode.md?plain=1#L60-L77) · [Earlier reviews of commit ownership](https://github.com/DmytroOrlov/forksync/blob/f7194d91ea08d254e0c7fbad86c5dee7e6065be2/experiments/opencode.md?plain=1#L94-L99)
