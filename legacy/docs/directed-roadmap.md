# Directed maintenance roadmap

[Scala delivery](../README.md#deliver-a-selected-update-locally-with-scala) · [Python guide](../specs/001-directed-maintenance/quickstart.md) · [Prepared fork](../specs/001-directed-maintenance/spec.md#what-makes-a-fork-prepared) · [Trial index](../specs/001-directed-maintenance/research.md#trial-index)

**Goal.** Deliver the update the operator requested without human coordination after approval. Preserve required fork behavior, legitimate upstream changes and the selected Git history. Measure the entire update, including failed attempts and later repairs.

## Current priority

Use the [interactive Scala delivery command](../README.md#deliver-a-selected-update-locally-with-scala)
in a fresh maintenance clone with the target already local. Check the
proposed setup, foreground checks, Client and Core output lists and
single validation allowance before approving. The project owns the
installation. The controller runs it at the activated checkpoint before
the first model request. The earlier helper and supplemental patch
belong to the historical exercise.

At each new dispatch, check the route to independent acceptance. Both
roles can see the remaining shared allowance and the cost of continuing.
Observe a real delivery through the returned checkout and the next plan.
Loopback acceptance and targeted project checks alone leave that outcome
open.

In the 28 December macOS arm64 loopback rehearsal, the complete
`cf8b0ef3` fork delta on `7a892a11` needed one approval. The frozen
recipe ran 110 AI tests successfully. Client and Core generated eight
changed files in one checkpoint. The next turn read the generated
registry and updated the candidate's lint check and comparison base.
This exercised the engineering handoff. Conflict repair, independent
review and the single full validation on a ready candidate remain open.

### 29 December 2026 on macOS arm64

The real `fdb54730` to `7a892a11` attempt stopped at IMPLEMENT 20 with
four unused shared reservations. It reached 20 checkpoints including
the draft and one generated revision. The 12 preflights executed zero
tests. The twentieth report identified missing observations for retired
terminal frames, a coalesced native response, Desktop startup and shared
telemetry during a backlog discard. Reopening showed the same engineering
stop with all 137 effects complete and all 20 writers released. Neither
independent review occurred. There was no full validation or promotion.

For future approvals the verified guide and recipe permit explicit
selection of existing project checks for these runtimes. Retain the
actual Web observer and a control that fails on stale output without a
reconnect. Check the native build early. Neither a green Wasm build nor
a headless startup trace demonstrates that the native plugin compiles or
can safely join an in-progress acquisition. Keep engineering observations
distinct from verified results on the final candidate. A reviewed plan
still needs an unassisted real delivery before claiming SC-005.

The [follow-up controls](scala-qualification.md#opencode-delivery-and-recovery-29-december)
exercised the five optional checks with the original recipe on independent
sources. Check available space after any local builds. In this profile the
full procedure requires 49 GiB free at entry, including the reserve.

## Earlier preparation gaps on 28 December (historical)

**28 December 2026 · Open.** Finish preparing the OpenCode fork itself.
A less capable model should be able to locate the code responsible for a
behavior and run its decisive test through `script/n.py` in a fresh clone.
Keep the preparation skill outside migration. Defer the paid attempt.

| What still gets in the way | Where the work belongs |
|---|---|
| The [offline rehearsal](scala-qualification.md#what-repeats-next-week) started with warm caches and hand-selected tools. Focused Cargo reuse is checkout-specific. | OpenCode should supply the CI-compatible environment on a supported Mac, reuse compatible work across clones and retire inactive cache data. Measure cold and repeat cost, including space. |
| The [focused list](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/docs/fork/validation.md#focused-approvals-for-forksync-scala) gives preflight and ten Bun commands. The original 42 checks omit browser behavior. The [58-entry preflight](scala-qualification.md#what-ran-and-what-it-proves) ran zero tests. [Web prerequisites](scala-qualification.md#web-prerequisites-and-actual-limits) were missing. | Exercise the actual Web build and browser behavior through the project recipe. Preserve existing coverage. Make the relevant command available under the approved procedure. |
| [Two archived observers](scala-qualification.md#archived-project-observers) live outside the five-commit ancestry. GitHub served the [pinned commit](https://github.com/DmytroOrlov/opencode/commit/d5a5880a76126c140a9ece1b9f8f295eb45b842b) on 28 December but had no `archive/fork-observers-d5a5880a` tag. | Make the reviewed inputs available to a fresh clone before verification. An existing local object cannot establish repeatability. |
| The [rehearsal helper](../projects/opencode/prepare.py) assembles project setup and [supplemental checks](../projects/opencode/recipe.patch). The latter use `HEAD~5` for lint comparisons. | Move reusable setup and checks into the fork. Compare against the approved endpoint. Keep the five-commit policy separate from the calculation of the base. |

For one-time work see the [OpenCode preparation and test guide](https://github.com/DmytroOrlov/opencode/blob/573d6dc78dadae0f99059f0c1c044aabab8ac41b/docs/fork/README.md)
on `codex/forksync-validation`. Its documentation changes leave the five
commits on `dev` intact. An existing approval still uses its own frozen inputs.

**Why restore this now?** The [10 December design](https://github.com/DmytroOrlov/forksync/blob/bb9a35a33ad99617adbf589cffd92e6199f0e5aa/docs/v0.2-design.md#L197-L205)
assigned locked installation and reuse to the project. The [13 December revision](https://github.com/DmytroOrlov/forksync/commit/a45d552b1324ceb33ed95b236c5847962e306494)
dropped that explicit wording while addressing [overly rigid recipe identity](https://github.com/DmytroOrlov/forksync/blob/a45d552b1324ceb33ed95b236c5847962e306494/design-history/forksync-decision-retrospective-2026-12-11.md#L114-L120).
The [earlier skill](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/.opencode/skills/migration-friendly-fork/SKILL.md)
focused on simplifying the fork. The [later description](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/.opencode/skills/migration-friendly-fork/SKILL.md#L1-L8)
recommended using it during porting. The maintainer has clarified the one-time boundary.
[Earlier acceptance](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/specs/017-migration-friendly-fork/evidence/g9-acceptance.md#L18-L22)
left future cost and weaker-model performance unproven.

---

**Earlier decisions and measurements.** Everything below records past priorities,
experiments and proposals. For the next action use [Current priority](#current-priority).

## 28 December 2026 on the original fork

**Defer the paid run.** The [macOS interruption exercise](scala-qualification.md#bounded-unattended-work-on-macos-28-december)
distinguished a stalled observer from a live Git writer and recovered
opposite Git results after controller exit. A known input rejection now
survives restart without allowing a launch.

[Offline preparation](scala-qualification.md#preparing-the-original-five-commits-28-december)
keeps F0, all five references and the original validation plan. A scripted
engineer used the installed Sol patch tool and approved project checks,
regenerated Client and Core and diagnosed real recipe drift. The exercise
left source repair, ownership and judgment open. The project still needs
a working Wasm toolchain to exercise the required browser behavior.

The rehearsal proposed qualifying the build and browser controls offline
before considering **one** fresh, separately authorized delivery with
`openai/gpt-6.2-sol-fast#low`. Measure the whole update, including setup, failures
and review. The previous [model comparison](reviews/2026-12-27/03-evidence.md#same-target-two-supervised-scala-trials)
used Fast only in the first run. No closed run should be resumed.

## 27 December 2026 offline result

The [OpenCode capability exercise](scala-qualification.md#opencode-capability-qualification)
reproduced the missing Core authority before model expenditure. With both
scripts approved, the original 903-commit inputs produced eight generated
files in one checkpoint. A scoped specimen reached independent acceptance
and local delivery. A second specimen with a green profile and no partial-body
stall observation could not close the native finding. The check depends on
the reviewer identifying the right behavior.

Keep the delivery core and the project-owned procedures. **Defer the paid
comparison.** The specimen deliberately excluded unrelated conflicts and most
of the production profile. The preparation and semantic review cost of the
complete five-commit update remains unknown. No production trial, editing
comparison or additional unattended work is authorized by this result.

## 27 December 2026 review follow-up

**Keep the Scala delivery core. First demonstrate that a compliant engineer can finish the work and that ACCEPT can verify it.** This is the maintainer's assessment of the [blind design](../design-history/product-design-memo-2026-12-27.md) and [full review](../design-history/product-architecture-review-2026-12-27.md). The earlier priorities are dated below. This proposal grants no permission to run a migration, retry a closed batch or start Persistent Codex.

Both [Scala attempts at the same target](reviews/2026-12-27/03-evidence.md#same-target-two-supervised-scala-trials) stopped before shaping. The Python acceptance and the scripted Scala delivery demonstrate different capabilities. Neither settles the cost of a complete weekly update. Preserve Git projection, durable dispatch, observed edits, independent review and conditional local delivery. The project owns generation and behavioral checks. The runtime owns editing semantics.

### 1. Prove the whole path on disposable inputs

Use one supervised development session with the pinned inputs, a local scripted provider and no live requests. Exercise the public Scala workflow from approval to evidence on the exact candidate. Make the following known obligations executable through the project's own tools. Prefer narrowly approved project commands over general shell access. Keep schema rules and build logic in the project. A longer checklist that only causes earlier holds would fail the product goal.

| Boundary | What the sources establish | What would demonstrate progress |
|---|---|---|
| Project operations | The [single procedure](../src/main/scala/forksync/Procedure.scala#L12-L48) was approved for Client. [Core](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/script/migration.ts#L29-L90) also writes schema and may create a migration and change the snapshot. | Identify the known missing operation before spending a turn. In the positive case generate and verify both sets of outputs without handoff. Keep unauthorized changes out of checkpoints. Open a disposable existing database through the normal registry twice. Verify cleanup and compaction backfill with no invented identities or repeated work. Removing either registration must break the corresponding check. |
| Historical source | [IMPLEMENT](../src/forksync/directed/instructions/implement-v8.md#L5) and [ACCEPT](../src/forksync/directed/instructions/accept-v8.md#L13) can need exact historical context. [Delivery diffs](../src/main/scala/forksync/DraftGit.scala#L364-L391) supply excerpts and object IDs. [Permissions](../src/main/scala/forksync/ImplementAuthority.scala#L141-L145) deny direct Git directory reads. | Demonstrate a read of required context outside the hunks at an approved revision, including a moved or deleted owner. Preserve read-only scope and deny an unrelated revision. |
| Verification | The [native admission check](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/docs/fork/validation.md#L76-L112) requires a locked build and linking outside the [focused commands](../src/main/scala/forksync/Focused.scala#L55-L82). A frozen recipe can also [lose eligibility](../src/main/scala/forksync/Review.scala#L26-L31) when the candidate recipe changes. | Run the linked probe against the exact candidate. Verify that ACCEPT can use the result. Distinguish silence followed by recovery from a stalled partial response that must leave the spare reply unused. Check that removing the decisive observation prevents closure. |

**Independent source checks.** The 42 entries in the starting [project plan](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/script/n.py#L55-L151) and the eleven recorded recipe grants contain no direct invocation of that native probe. This matters when native ownership changes and in the proposed comparison. The recorded hold occurred before final verification. The [Core check in the test suite](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/test/database-migration.test.ts#L241-L265) is Linux-only. Exercise the project check explicitly on macOS. The expected 81 modules come from these inputs only. The schema and snapshot blobs match between U0 and E and differ on F0.

**A check that can pass after losing its observer.** For `packages/core/test/session-runner.test.ts`, Git 2.56.1 reproduced one resolver conflict in each text merge with E first, U0 as base and the [third](https://github.com/DmytroOrlov/opencode/blob/79555354d82218828676bc05f2adf8c344a11dd5/packages/core/test/session-runner.test.ts#L8249-L8280) or [fourth](https://github.com/DmytroOrlov/opencode/blob/e2f624c978d2ac979d50cc790ca3fba5f99a1696/packages/core/test/session-runner.test.ts#L8269-L8308) reference last. In both `git merge-file -p --theirs` results the [negative title assertion](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/test/session-runner.test.ts#L1170-L1186) and empty array survived while the [only recorder](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/test/session-runner.test.ts#L380-L383) disappeared. Selecting E instead left uses of `alias` without the fork callback binding. These are textual reproductions. No runtime verdict follows. Show a legitimate resolution being observed, preserve fallback supersession in commit three and correlate telemetry with actual attempts in commit four.

### 2. Compare engineering approaches only after both can finish

[Section 18](../design-history/product-architecture-review-2026-12-27.md#18-one-next-experiment) proposes two fresh, blinded attempts with the same five commits, 903-commit upstream span, starting draft, runtime, model, effort, resources, permissions and acceptance safeguards. It changes both editing and historical navigation in B. A single pair could compare that bundle, but could not attribute a difference to either change.

**Recommended refinement.** Give both sides the same required historical access. Vary only the editing operation if the pinned runtime can actually offer a second safe option with the same model. Use the existing native patch path as A. Qualify B offline on the same long deletion, a stale input and a case requiring both sides. Defer both paid attempts if B requires another runtime or saves no measurable work.

If separately approved, run both on `openai/gpt-6.2-sol-fast#low` without Fast, with equivalent caches and separate disposable clones. The proposed limits per attempt are 16 reservations, one full validation and four active hours. These do not cap provider charges. Supply both engineers the required contract. Withhold the other run, earlier solutions and independent test answers. Stop on delivery, exhausted authority, unresolved effects, a material operator decision or deadline. Never resume the closed trials.

Judge the exact five diffs, full validation, independent acceptance and local return against the held-back checks, including the [moved Desktop owner](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/desktop/crates/session-view/src/host.rs). Count preparation, failed work, model usage, later repairs and human attention across the update. Keep unknown billing explicit. Comparable success favors the simpler interface. A shared semantic miss shifts attention to engineering and review. A false acceptance blocks qualification. An unrelated runtime failure leaves the comparison open. If B alone succeeds, trace the difference to work actually saved before adopting it. One pair cannot rank models or establish weekly reliability.

**Persistent Codex.** [Section 17](../design-history/product-architecture-review-2026-12-27.md#17-what-the-evidence-warrants-about-unattended-work) supports considering a bounded offline exercise. Use a normal supervised session for the first step. Before unattended operation, demonstrate the [independent stopping conditions](scala-edit-boundary-2026-12-27.md#proposed-first-exercise) on macOS with a stalled observer and a delayed Git writer. A verified failed action and an unknown effect need different recovery decisions. A [completed failure](../src/main/scala/forksync/DeliveryRun.scala#L113-L141) can block continuation even after release. A new action would require verified release, no unknown effects, its own identity and remaining authority. The recorded holds stay closed.

## 23 December 2026 priorities

**Status on 23 December 2026.** The supported workflow targets a prepared OpenCode fork on macOS. [FR-013](../specs/001-directed-maintenance/spec.md#functional-requirements) supports [automatic linear series selection](../specs/001-directed-maintenance/quickstart.md#select-the-delivery-history) and explicit single-commit delivery. [Disposable macOS checks](../specs/001-directed-maintenance/testing.md#ownership-qualification-on-macos) cover the ownership regressions below. A controlled real series migration and broader portability remain open. Existing batch approvals remain unchanged.

| Priority | Observable result |
|---|---|
| [December 23 assignment](#correct-writer-admission-first) | The approved update handles ordinary activity and recoverable interruptions without operator coordination. Every model request has one defensible permission to proceed. |
| [December 23 trial proposal](#preserve-progress-and-start-a-fresh-trial) | The operator can repeat the stopped experiment from a fresh clone and compare the outcome with the original attempt. |
| [Series delivery, 3A](#3a-reconstruct-functional-commits) | The selected series is delivered intact and the next update starts from the right upstream and fork tips. Manual history reconstruction disappears. |
| [Storage lifecycle, 3D](#3d-make-runtime-storage-attributable-and-reclaimable) | The operator can reclaim completed ForkSync-owned storage without losing ordinary OpenCode data or protected recovery evidence. |
| [Portability evidence](#support-another-fork) | A conventional second fork can use its own native procedure and chosen history without adopting OpenCode's project layout. |

The [previous roadmap](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/docs/directed-roadmap.md) and [experiment record](v0.2-experiment/9b31adad-evidence.md) preserve the earlier alternatives and measurements. Section numbers below keep the original work references stable.

## 4. Simplify decision ownership

### Correct writer admission first

**One assignment.** Let an approved update continue safely through ordinary concurrent OpenCode use and recoverable prompt interruptions. Use one decision for sending an exact request and for using its result after interruption. Remove the competing permissions in the same change. Keep OpenCode unchanged. No additional role, provider, project protocol or parallel controller is required.

The [real attempt](writer-admission-2026-12-22.md#what-survived-the-real-stop) held before sending. A [separate experiment](writer-admission-2026-12-22.md#reproduction-across-roles) sent requests on a negative last observation. A guard on future sends alone [failed on recovery](writer-admission-2026-12-22.md#what-a-local-fix-can-and-cannot-preserve). The first rejecting read did not retain the active session ID.

**23 December follow-up.** [The recorded peer](writer-admission-2026-12-22.md#recurrence-on-23-december-2026) was OpenCode memory maintenance. [1cbebdf](https://github.com/DmytroOrlov/forksync/commit/1cbebdf48b1595d15492b835044baf4ec9c3f322) disables the plugin for newly approved private servers. Qualify the fix on macOS with maintenance due. The [previous qualification](writer-admission-qualification-2026-12-22.md#native-evidence) already covered an injected peer and a busy second service. Require a positive control with the plugin active, then one first dispatch without maintenance or disruption to ordinary work.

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

**History reconstruction, automatic selection and mechanical ownership checks are implemented.** See the [disposable checks](../specs/001-directed-maintenance/testing.md#functional-series). Freeze the automatically discovered complete linear fork-only series or an explicit operator selection at approval. Require explicit intent for nonlinear histories. Its order, responsibilities, complete message bytes, author identities, dates and time zones govern delivery. Development commits and operational checkpoints do not determine the output count.

Adapt the net delta directly to the endpoint. Reconstruct the series from the completed tree. Use Git for paths and mixed transitions it can reproduce. IMPLEMENT resolves remaining hunks and new owners. Follow the tracked project's delivery-history policy and the established reference responsibilities for fixes, tests and documentation. Preserve deterministic ownership unless a justified transfer is required. Independent ACCEPT checks every parent-to-child diff at readiness. The [629 sole-owner paths out of 671](v0.2-experiment/9b31adad-evidence.md#product-history-and-operator-evidence) are one historical observation.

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

<a id="outstanding-ownership-qualification"></a>

#### Ownership qualification

The 23 December review compared [6103092b25](https://github.com/DmytroOrlov/opencode/commit/6103092b259606a936a1087c626b3e91bc4cd6db) and [09702da476](https://github.com/DmytroOrlov/opencode/commit/09702da476804856bcf381d68b2b5254044299bf) with the corrected history above. Both put the TLS native matrix and two service smoke scripts in slot 1. The corrected history puts them in slot 2. The first specimen has the identical final tree. The second also differs in three files unrelated to the misplaced scripts.

On published `b44eeb3`, a public run with scripted PASS decisions promoted the misplaced scripts, a TLS fixture in the revert and reversed package hunks. Only the last of five trees matched on the sampled paths. Earlier experiments also accepted a new document in a feature commit contrary to project policy.

**Mechanical result.** New approvals preserve matching Git transitions even when IMPLEMENT proposes different owners. All 640 sole-owner paths and 29 shared paths in the corrected tree reproduce without model assignments. Git supplies the intermediate versions of `packages/ai/package.json` directly. Historical slots [3, 4] would mislabel the two hunks in file order [4, 3]. For upstream edits, clean cumulative projections can supply intermediate versions when the result matches the checkpoint. The [qualification record](../specs/001-directed-maintenance/testing.md#ownership-qualification-on-macos) covers interrupted shaping, prior approvals, repeat maintenance, explicit single delivery and exact promotion.

**Semantic boundary.** An adapted path can change responsibility. A new document has no historical owner. IMPLEMENT applies the frozen contract and independent ACCEPT must block misplaced changes at readiness. The policy fixture caught and corrected the guide before validation. A mistaken semantic PASS remains possible. Git cannot establish that the reference itself is sound or interpret a project's prose.

**Still outstanding.** Separately authorize an ordinary five-commit target run without advance target-specific coaching. Inspect every intermediate commit, retained evidence and total effort. Retain the outcome regardless of success. The disposable checks used scripted decisions and did not run that migration.

### 3B. Keep meaningful milestones visible

[Foreground progress](../specs/001-directed-maintenance/contracts/cli.md#foreground-run-and-resume) keeps the draft, turns, repairs, delivery history, validation and local outcome in scrollback. Only the live observation changes in place. A HOLD identifies retained work, release state and a read-only next step. Compare the [historical example](v0.2-experiment/9b31adad-evidence.md#3b-keep-meaningful-milestones-visible) with the [disposable PTY captures](../specs/001-directed-maintenance/testing.md#foreground-milestones-on-macos). Operator experience on a real update remains to be observed.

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
