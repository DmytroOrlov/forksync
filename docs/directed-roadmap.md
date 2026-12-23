# Directed maintenance roadmap

[Operator guide](../specs/001-directed-maintenance/quickstart.md) · [Active specification](../specs/001-directed-maintenance/spec.md) · [Independent product review](../design-history/product-architecture-review-2026-12-22.md) · [Trial index](../specs/001-directed-maintenance/research.md#trial-index)

**Goal.** Deliver the update the operator requested without human coordination after approval. Preserve required fork behavior, legitimate upstream changes and the selected Git history. Measure the entire update, including failed attempts and later repairs.

**Status on 23 December 2026.** The supported workflow targets a prepared OpenCode fork on macOS. [FR-013](../specs/001-directed-maintenance/spec.md#functional-requirements) supports [automatic linear series selection](../specs/001-directed-maintenance/quickstart.md#select-the-delivery-history) and explicit single-commit delivery. Disposable tests exercise the history mechanism. The ownership regressions below, a controlled real series migration and broader portability remain open. Existing batch approvals remain unchanged.

| Priority | Observable result |
|---|---|
| [Current assignment](#correct-writer-admission-first) | The approved update handles ordinary activity and recoverable interruptions without operator coordination. Every model request has one defensible permission to proceed. |
| [Next real observation](#preserve-progress-and-start-a-fresh-trial) | The operator can repeat the stopped experiment from a fresh clone and compare the outcome with the original attempt. |
| [Series delivery, 3A](#3a-reconstruct-functional-commits) | The selected series is delivered intact and the next update starts from the right upstream and fork tips. Manual history reconstruction disappears. |
| [Storage lifecycle, 3D](#3d-make-runtime-storage-attributable-and-reclaimable) | The operator can reclaim completed ForkSync-owned storage without losing ordinary OpenCode data or protected recovery evidence. |
| [Portability evidence](#support-another-fork) | A conventional second fork can use its own native procedure and chosen history without adopting OpenCode's project layout. |

The [previous roadmap](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/docs/directed-roadmap.md) and [experiment record](v0.2-experiment/9b31adad-evidence.md) preserve the earlier alternatives and measurements. Section numbers below keep the original work references stable.

## 4. Simplify decision ownership

### Correct writer admission first

**One assignment.** Let an approved update continue safely through ordinary concurrent OpenCode use and recoverable prompt interruptions. Use one decision for sending an exact request and for using its result after interruption. Remove the competing permissions in the same change. Keep OpenCode unchanged. No additional role, provider, project protocol or parallel controller is required.

The [real attempt](writer-admission-2026-12-22.md#what-survived-the-real-stop) held before sending. A [separate experiment](writer-admission-2026-12-22.md#reproduction-across-roles) sent requests on a negative last observation. A guard on future sends alone [failed on recovery](writer-admission-2026-12-22.md#what-a-local-fix-can-and-cannot-preserve). The identity behind the original activity remains unknown.

| Test through the public workflow | Required outcome |
|---|---|
| Clean run and ordinary work on another service | Existing successful path, no extra mandatory turns or validations. Other projects remain usable. |
| Transient activity with verified release | Recheck within the original allowance. Keep one deadline across reads and waits. Revalidate the exact request, decisions, workspace, Git state, identities, descendants, jobs, applicable budget and interruption. Send once in the same invocation. A disappearing session alone proves too little. |
| Negative, contradictory or unresolved observation | Withhold the affected request and dependent effects. Reach a bounded HOLD with protected work, the decisive private observation and a safe next action. Explain whether anything was sent and what continuing could cost. |
| Interrupted or unacknowledged request | Keep the durable distinction between unsent and possibly sent. Reconcile the original request without replay, lost work or budget reset. A recorded negative admission still blocks dependent authority. |

Apply these controls to IMPLEMENT, readiness and final ACCEPT. Verify actual outbound requests, validation launches, checkpoints and destination refs. Show a reversal that the checks catch. Use disposable Git and SQLite, then the unchanged native executable with an isolated profile and local scripted provider. Report which service boundaries the observations actually establish. The [review assignment](../design-history/product-architecture-review-2026-12-22.md#8-the-next-engineering-assignment) gives the full scope.

### Preserve progress and start a fresh trial

Preserve `b-a47068d8`, its clone, journal, logs and unshaped checkpoint `7446979682`. Keep that checkout exclusive while release is unresolved. Its first prompt remained unsent. The operator chose a fresh trial after correction. No automatic resume, retirement or migration of old authority.

In a separate clean maintenance clone, recheck F0 `6bf8b54212`, U0 `9b31adad77`, E = T `e143468798`, actual ForkSync build, executable, model, scope and recipe before approval. [The v2.6.7 tag is a different target](writer-admission-2026-12-22.md#what-survived-the-real-stop). Ensure safe separation from old writers. Preserve every outcome. A fresh batch repeats mechanical setup and cannot inherit acceptance or a charged intent.

For a separately authorized same-batch recovery, use the [original checkout and frozen records](../specs/001-directed-maintenance/quickstart.md#resume-a-held-update). Preserve the checkpoint, any uncheckpointed work, objections, charges and applicable evidence. Reconcile unresolved effects before any new write. Changed candidates require fresh qualification.

### Decide whether further replacement pays

Keep the existing lock, durable intents, process supervision, Git operations, checkpoints, validation and local compare-and-swap. Replace a complete responsibility when competing paths decide the same permission. Keep a local correction when it restores the guarantee with less machinery. The [alternative designs](../design-history/product-architecture-review-2026-12-22.md#7-repair-replace-the-core-or-rebuild) remain available for comparison if a real problem warrants it.

The [simplification candidates](../design-history/product-architecture-review-2026-12-22.md#5-what-i-would-remove-or-replace) are hypotheses. Preserve compatibility with unresolved batches, historical rejections and protected evidence. Count competing decisions removed, added obligations, interventions and whole-update cost. The proposed trial depends on the admission and recovery checks above. It does not depend on a broader redesign, a fixed reduction in code size, a new schema or endpoint research.

## 3. Reduce operator work

### 3A. Reconstruct functional commits

**History reconstruction and automatic selection implemented; semantic ownership qualification remains open.** See the [disposable checks](../specs/001-directed-maintenance/testing.md#functional-series). Freeze the automatically discovered complete linear fork-only series or an explicit operator selection at approval. Require explicit intent for nonlinear histories. Its order, responsibilities, complete message bytes, author identities, dates and time zones govern delivery. Development commits and operational checkpoints do not determine the output count.

Adapt the net delta directly to the endpoint. Reconstruct the series from the completed tree. Use Git evidence for clear ownership. IMPLEMENT resolves mixed hunks and new owners. Follow the tracked project's delivery-history policy and the established reference responsibilities for fixes, tests and documentation. Preserve deterministic ownership unless a justified transfer is required. Independent ACCEPT checks every parent-to-child diff at readiness. The [629 sole-owner paths out of 671](v0.2-experiment/9b31adad-evidence.md#product-history-and-operator-evidence) are one historical observation.

**Acceptance test.** Verify count, order, responsibilities, parent chain from E, original metadata and full message bytes including blank lines, trailers and final newlines. Require final tree equality including modes and binaries. Shape before readiness, validation and final ACCEPT. Promote the exact verified tip by local compare-and-swap. Interrupt and recover without losing the selected history.

**Prove the next update too.** [Earlier promotion](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/controller.py#L2754-L2766) recorded the candidate's parent as upstream. [Earlier repeat maintenance](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/config.py#L170-L176) checked the same relationship. In a five-commit series that parent is fork commit four. Record the verified pair **(selected endpoint E, delivered series tip)**. Start the next update from that pair. Verify the one-commit case and a different series length on another fork. A post-acceptance history rewrite leaves the delivered identity unqualified.

#### Current OpenCode series

The operator requires **exactly five commits** for the current fork. They cover validation infrastructure, the three current features and the external-directory revert. The table runs from oldest to newest. Subjects identify the reference commits. Each linked Git object supplies its complete message.

| Order | Reference | Original subject |
|---|---|---|
| 1 | [`6586a2a8c1`](https://github.com/DmytroOrlov/opencode/commit/6586a2a8c11817c383fff2b34c2afa4c75b36472) | `chore(validation): qualify native headless test infrastructure` |
| 2 | [`05fdd1cc5d`](https://github.com/DmytroOrlov/opencode/commit/05fdd1cc5d251d3ef34355c566b05b1a998dd817) | `feat(opencode): enforce verified TLS CA policy across V2 runtimes` |
| 3 | [`b16c06b085`](https://github.com/DmytroOrlov/opencode/commit/b16c06b085719c8156b08e78493c5f4913b59e1f) | `feat(session): make long-running agent turns resilient to failures` |
| 4 | [`fbd9073b95`](https://github.com/DmytroOrlov/opencode/commit/fbd9073b95ed5d262132b0ea926669f8881dfd82) | `feat(opencode): add attempt-scoped generation telemetry` |
| 5 | [`5b621b4efd`](https://github.com/DmytroOrlov/opencode/commit/5b621b4efd2b5cb66dea350cbf1d51b9ce8d4730) | `Revert "feat(core): stop asking for external directory access by default (#53585)"` |

The later [starting fork](https://github.com/DmytroOrlov/opencode/commit/6bf8b54212e22a5f171e639f1db08a9dec768323) has the same five responsibilities in order at `3278477fe9`, `e15cf1c949`, `1209e2be80`, `07302d02b6` and `6bf8b54212`. The five messages returned by GitHub match the reference messages. Verify raw Git objects for byte equality when reconstructing the series.

The corrected [starting fork](https://github.com/DmytroOrlov/opencode/commit/35da09bf207faae0124e794c4da0a8fb76ffb416) retains the same five responsibilities with references `a5f48f575a`, `555acd5386`, `5fc332a1b0`, `bf1bd4c752` and `35da09bf20`. The intended OpenCode policy places fork documentation, maintenance scaffolding and `script/n.py` in slot 1; product code, tests, fixtures and feature verification tools in their corresponding feature slots; and only the external-directory approval revert and its direct regression tests in slot 5. That policy belongs in the project's contract, not the generic migration skill or a ForkSync path rule.

#### Outstanding ownership qualification

The 23 December review compared real wrong reconstructions [6103092b25](https://github.com/DmytroOrlov/opencode/commit/6103092b259606a936a1087c626b3e91bc4cd6db) and [09702da476](https://github.com/DmytroOrlov/opencode/commit/09702da476804856bcf381d68b2b5254044299bf) with the corrected five-commit history above. Of 669 distinct changed paths in the corrected history, 640 have one reference owner and 29 have multiple owners. The wrong 610309 history places the TLS native matrix and two service smoke scripts in slot 1 rather than slot 2. The final tree is insufficient to detect this.

Public controller fixture experiments accepted those three incorrect assignments, an unrelated TLS path assigned to the revert, a new documentation path in a feature commit, and wrong assignments of two independent hunks of `packages/ai/package.json` with scripted PASS. The latter's historical slot hints [3,4] differ from its actual migrated hunk order [4,3]. A real semantic review may catch these, but the current mechanical verification does not. Prompt clarification preserves the existing grammar and informs both roles; it does not eliminate the false-promotion class.

**Next implementation outcome.** Protect mechanically attributable changes from silent reassignment; handle genuinely changed responsibilities and ambiguous hunks under the project's contract with existing IMPLEMENT/ACCEPT roles. Prefer deterministic Git evidence and fewer model decisions. Verify the original wrong and corrected intermediate histories and public run paths, including legitimate transfer on an unrelated fork, restart, single delivery and repeat. Previously approved batches retain their original authority. No OpenCode-specific rules in ForkSync, new role, or additional routine full validation. Only then qualify the real five-commit migration using an ordinary target run, without advance target-specific coaching. Retain its result regardless of success.

### 3B. Keep meaningful milestones visible

Show the current activity, last observed event, wait or block reason, retained evidence location and safe next action. Distinguish a charged turn, an actual request and verified release. See the [historical example](v0.2-experiment/9b31adad-evidence.md#3b-keep-meaningful-milestones-visible).

### 3C. Collect evidence and product measures

Use existing records for read-only collection. Separate HOLD, assisted recovery, independent local delivery and publication. Preserve privacy and report missing observations explicitly. [Collection scope](v0.2-experiment/9b31adad-evidence.md#3c-collect-evidence-and-product-measures).

### 3D. Make runtime storage attributable and reclaimable

**Open product defect, observed on 22 December 2026.** A private ForkSync OpenCode server still uses the selected profile's data, cache and state roots and database ([environment binding](https://github.com/DmytroOrlov/forksync/blob/af3655a8757a293bfa93492415b738ff5a6608e3/src/forksync/directed/native.py#L152-L156)). The operator encountered storage pressure and could not tell what could be removed without losing ordinary OpenCode history or maintenance recovery state. Their directory inventory contained databases, snapshots, command outputs, memory and a worktree from a separately requested OpenCode verification. It does not establish the byte cost or ownership of all those files, and that worktree is not evidence of a ForkSync-created worktree. Sharing an authenticated native profile must not make reclaiming ForkSync's storage depend on wiping the user's data.

The [earlier profile decisions](../design-history/forksync-decision-retrospective-2026-12-11.md#shared-profile-exclusivity-displaced-user-work-2026-12-14) explain why coexistence and native authentication matter. [Disk headroom](../specs/001-directed-maintenance/contracts/cli.md#local-disk-headroom) prevents some new work under pressure; it does not reclaim space or establish ownership. Do not repeat the rejected credential-copy or whole-profile-exclusivity designs.

**Required product outcome before routine repeated maintenance.** The operator can locate and measure the storage attributable to ForkSync, preserve or export the required evidence, then reclaim finished/retired ForkSync-owned native state and disposable artifacts through a documented, reliable, explicitly authorized procedure. Ordinary OpenCode sessions, authentication, memory and unrelated working trees remain intact and usable. Preserve unresolved batches and their existing frozen profile bindings; do not delete/rebind them or erase unknown work. Do not require a new paid request just to recover or purge evidence. A completed batch's required evidence and accepted pair must remain independently recoverable after reclamation.

**Qualify the smallest supported solution.** Measure attributable storage before/after a representative disposable batch and its cleanup, including interruption and retained evidence, while an unrelated native session remains usable. Prefer existing native lifecycle and storage interfaces; consider a separate persistent runtime data boundary only if supported native authentication and recovery make it simpler. No fourth OpenCode feature, raw credential/database copying, blanket deletion, recurring cleanup daemon, or new orchestration subsystem. Report any native retention that cannot safely be reclaimed. Keep the current real trial unchanged; this is a distinct lifecycle outcome, not a prerequisite for that trial.

## 1. Improve migration quality

### Part 1 implementation and measurements

Owner discovery, reviewed knowledge and finding closure have [fixture coverage](v0.2-experiment/9b31adad-evidence.md#part-1-implementation-and-measurements). In the next real result inspect changed owners, escaped defects and whether a fresh clone inherits verified lessons. Independent review must preserve both required fork behavior and legitimate upstream changes.

### Runtime operation attribution

[v8](../specs/001-directed-maintenance/contracts/operation-results.md#runtime-citations-with-accept-v8) binds evidence to the intended execution. ACCEPT judges whether that execution answers the behavioral question. Keep frozen instruction readers and existing protections. Defer further report expansion.

## 2. Make behavioral checks repeatable

### How to qualify the handoff

Use the project's [positive and negative controls](v0.2-experiment/9b31adad-evidence.md#how-to-qualify-the-handoff). Distinguish constructed output, real capture replay and actual execution against the candidate. Keep the approved profile and cleanup requirements. Reuse sufficient applicable evidence on unchanged premises. Record the reason for repeating a full run.

### Support another fork

The [review identified project assumptions](../design-history/product-architecture-review-2026-12-22.md#support-for-other-projects) in documentation paths, the required Spec Kit file, the ignored input location, Python launcher and archive format. Demonstrate portability with a conventional fork using its own approved command and behavioral authority. Retain execution identity, actual exit, cleanup, evidence and independent assessment. The [price library test](../tests/directed/test_series.py) runs Python assertions through the existing recipe and archive boundary. It retains the required instruction locator and constitution. Broader portability still needs real use. No fourth OpenCode feature is planned.

## Compare endpoints on the same history

The accepted `9b31adad77` batch used E = T. The [historical alternatives](v0.2-experiment/9b31adad-evidence.md#compare-endpoints-on-the-same-history) are read-only comparisons. No real intermediate run established optimality. Keep endpoint choice with the operator.

## Measure the whole update

Use the [product measures](v0.2-design.md#measuring-product-outcomes-on-real-migrations) and [historical cost record](v0.2-experiment/9b31adad-evidence.md#measure-the-whole-update). Count each requested update once after approval, including all attempts, operator effort, model and validation consumption and later defects. A successful batch can coexist with an assisted or incomplete update. Required manual reconstruction counts as intervention. The 99% objective remains unproven.
