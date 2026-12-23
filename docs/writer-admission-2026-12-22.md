# Why a directed update stopped before its first prompt

22 December 2026 · [Roadmap and decisions](directed-roadmap.md#4-simplify-decision-ownership) · [External review brief and runnable control](writer-admission-review.md) · [Operator guidance](../specs/001-directed-maintenance/quickstart.md#resume-a-held-update)

**Disposition at [d6a26a96](https://github.com/DmytroOrlov/forksync/commit/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1).** Preserve the failed attempt. The operator chose a fresh trial after a meaningful correction. The shipped controller still has an inconsistent decision about when it may send a prompt. A small correction is feasible to test independently of any redesign. This record changes no software or acceptance decision.

## What survived the real stop

The operator approved batch `b-a47068d8` at upstream base `9b31adad77`, starting fork [6bf8b54212](https://github.com/DmytroOrlov/opencode/commit/6bf8b54212e22a5f171e639f1db08a9dec768323) and E = T = [e143468798](https://github.com/anomalyco/opencode/commit/e1434687982ae26bb507bd67f981fceaa8505902). Git counted five commits on the fork side and 599 upstream. The starting tree `7d4ab7f48356ce89c2d1d9a886adaabc0bcf7232` also belonged to the earlier `4dfc88d05a` reference. The commit series had changed. Record the actual identities even when trees match.

The destination name included “2.6.7”. The upstream [release commit](https://github.com/anomalyco/opencode/commit/e78283a2217c8c7501c5b45a4687ab1781f8e8c2) and [approved target](https://github.com/anomalyco/opencode/compare/e78283a2217c8c7501c5b45a4687ab1781f8e8c2...e1434687982ae26bb507bd67f981fceaa8505902) diverge at `2bf34b3e01`, with one release-only commit and 93 target-only commits. A like-for-like trial keeps the approved SHA. Testing the tag would be a separate choice.

The private diagnostic capture, progress output, durable prompt intent and later read-only samples establish the following sequence. Times are CET. Identifiers of other sessions and their content are omitted.

| Time | Observation | What it establishes |
|---|---|---|
| 14:02:39.8 | Destination initialization began | The local destination was created at F0. |
| 14:02:50–54 | Mechanical draft, activation and private runtime startup | One unshaped checkpoint at `74469796826cd7b8a8de9bcfca7cc546f59c79be`. |
| 14:02:56.411 | Metadata later showed a session in another directory became busy | Overlap in the selected database. Its identity at the failing API read is unknown. |
| 14:02:57.304 | First IMPLEMENT intent recorded | The journal counts one turn here, before transmission. |
| 14:02:57.859 | HOLD after 18.054 s, `DIRECTED_WRITER_ACTIVE`, “the runtime reports another active writer” | The controller recorded active work and retained the private runtime. No positive release proof. |
| 14:04:34.123 | The other session's idle timestamp | About 96 seconds after HOLD. A 120-second limit does not prove a retry would have succeeded. |
| 14:15:59 and 14:16:03 | Two diagnostic samples, four empty active inventories, no owned jobs, messages, inbox items or approvals, owned event sequence zero | Late snapshots cannot reconstruct the failing response or prove historical writer absence. |

The prompt remained pending with `sent=false`, no admission, no acknowledgement and no matching native prompt row. The destination still pointed to F0. There were zero ACCEPT turns and zero validations. One charged intent tells us nothing about provider billing. No model response, repository instruction or choice of model explains this pre-dispatch stop. The UI's release summary described a conservative runtime observation. It did not establish that an agent was editing the checkout.

**What we cannot attribute.** The rejecting read did not preserve the active identities. A session in the same database, a session reported active by the private service and a process writing the checkout are three different observations. An overlap is a lead. It cannot identify that session as the cause, establish a write, or justify ignoring an unidentified session. Ordinary work on a separate service remains allowed. The [December 14 decision](../specs/001-directed-maintenance/research.md#selected-runtime-correction-and-execution-map-2026-12-14) explicitly kept the entire active inventory of the owned service in scope.

## One incident and a different unsafe outcome

1. [Prompt preparation](https://github.com/DmytroOrlov/forksync/blob/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1/src/forksync/directed/controller.py#L1599-L1617) charges the turn and saves an unsent intent. Earlier checks can also run before that intent exists.
2. [Rechecking decisions](https://github.com/DmytroOrlov/forksync/blob/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1/src/forksync/directed/controller.py#L1403-L1411) requires quiet. [The native inventory](https://github.com/DmytroOrlov/forksync/blob/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1/src/forksync/directed/native.py#L209-L226) checks each recorded session, its jobs and a final server-wide read. An active peer at the first check produces the exact incident message. The next check has different wording. [The pre-dispatch caller](https://github.com/DmytroOrlov/forksync/blob/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1/src/forksync/directed/controller.py#L1044-L1128) propagates this observation immediately. Child-process rechecks and waiting after a terminal response follow separate policies.
3. [The common observation helper](https://github.com/DmytroOrlov/forksync/blob/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1/src/forksync/runtime/session.py#L305-L385) can return when the requested session has no activity, inbox or approvals. Its returned `quiescent` property can still be false because a peer is active. The helper exposes both facts.
4. [The final caller](https://github.com/DmytroOrlov/forksync/blob/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1/src/forksync/directed/controller.py#L1657-L1686) repeats this narrower observation, records it, crosses the durable possibly-sent boundary and submits without requiring a positive result. Thus a later negative observation can be ignored. This path was reproduced in a fixture. The real attempt took step 2 and stopped safely.

The safety defect is accepting a known negative admission. The availability issue is asking the operator to coordinate a potentially transient observation before any send. Fixing the first does not settle how long, or under which evidence, the second can safely wait. Polling also leaves a gap between a clean observation and an external action. The exclusive checkout and owned-session assumptions remain necessary.

## Recurrence on 23 December 2026

**Peer identified. Native verification pending.** The second update stopped with `DIRECTED_WRITER_ACTIVE` while OpenCode's daily memory maintenance was active. Both batches retained an unsent IMPLEMENT intent, an unshaped checkpoint, the destination at F0 and zero validation or ACCEPT turns.

The operator's read-only `session_v2` query returned `metadata.homeMemoryMaintenance=true`, a title matching `Memory maintenance` and an archive timestamp for both rows. On 23 December the query selected the exact peer recorded in `admission_activity` for the unsent request. On 22 December the query matched the observed session by its millisecond creation and busy timestamps. Its identity as a maintenance session is confirmed. The first rejection did not save an ID, so its link to the refusal remains probable. These fields identify the task. They cannot establish which client started it or whether any process wrote the checkout.

| Local time (CET) | 22 Dec · `b-a47068d8` | 23 Dec · `b-acd15d02` |
|---|---|---|
| F0 → approved target | `6bf8b54212` → `e143468798` | `975a732905` → `a258b4aceb` |
| Parentless session at the profile home created | 14:02:54.861 | 15:01:18 |
| ForkSync role session created | 14:02:56.194 | 15:01:19 |
| Other session busy → idle | 14:02:56.411 → 14:04:34.123 | 15:01:19 → 15:03:33 |
| Evidence at admission | No recorded peer ID. Temporal overlap only. | The journal identifies the home session for this unsent IMPLEMENT effect at 15:01:21.626. |
| HOLD since start / checkpoint | 18.054 s / `7446979682` | 139.2 s / `a2e60d1c02` |

The earlier collector's directory digest matches the profile home. The later read-only sample records it directly. The later session's idle timestamp falls about 131 seconds after the journal sighting, beyond the 120-second allowance. A later count of zero running jobs cannot establish continuous activity or release at the deadline. The second attempt reserved one turn at +18.6 s and recorded zero turns. Its release still reported active work. Billing for other activity is unknown. The transcript identifies the same OpenCode build, `0.0.0-dev-202612221049`. It does not identify the installed ForkSync revision.

### Why qualification passed

[7816cc9](https://github.com/DmytroOrlov/forksync/commit/7816cc969a67aec91ae0644b143dd2c636c70023) added bounded rechecks and durable permission to send. [9d88399](https://github.com/DmytroOrlov/forksync/commit/9d88399d8ea6d75330c236f779e07346316d23d9) kept track of surviving jobs and rejected unexpected role history. The [native matrix](writer-admission-qualification-2026-12-22.md#native-evidence) counted persistent private activity blocking dispatch as success. A separate service using the same database had its own active map. Leaving Desktop open alone does not explain either incident.

At the [reviewed main revision](https://github.com/DmytroOrlov/forksync/blob/0abb9724acc040b7129080526cdfca5fca3af113/src/forksync/directed/native.py#L232-L271), any active session on the private service can still block admission. The [controller](https://github.com/DmytroOrlov/forksync/blob/0abb9724acc040b7129080526cdfca5fca3af113/src/forksync/directed/controller.py#L1635-L1691) changed how long it waits and what survives interruption. Neither observation establishes a checkout write. The missing test was whether starting that service with an established profile could itself create unrelated work.

### Prevent the private server from starting personal maintenance

OpenCode's [home memory plugin](https://github.com/DmytroOrlov/opencode/blob/975a7329055342685c88326b622a574b61f8f396/packages/core/src/plugin/home-memory.ts#L71-L121) checks immediately on local activation. A fresh profile only records a starting time. After at least a day with eligible transcripts it can [create an archived root session at home and queue its own prompt](https://github.com/DmytroOrlov/opencode/blob/975a7329055342685c88326b622a574b61f8f396/packages/core/src/plugin/home-memory.ts#L147-L207). The two starts were about 25 hours apart. A successful rerun before the next daily check is weak evidence even if it reaches ACCEPT.

[1cbebdf](https://github.com/DmytroOrlov/forksync/commit/1cbebdf48b1595d15492b835044baf4ec9c3f322) freezes `home_memory=false` for new batches and sets `OPENCODE_FLAGS=-home_memory` for their private servers and scratch probes. This removes the plugin's personal workspace reference there. Desktop keeps its own environment. Old batches retain the original launch policy across resume. The writer checks still apply to any activity that actually appears.

**Verification so far.** A source replay with scripted storage, clock, Effect services and session calls queued one maintenance prompt on a dev build with work due. The [override](https://github.com/DmytroOrlov/opencode/blob/975a7329055342685c88326b622a574b61f8f396/packages/core/src/flag/resolve.ts#L14-L65) suppressed that prompt. Replaying the resulting activity through ForkSync with disposable Git, SQLite, a one-second window and scripted native responses gave HOLD before dispatch for the original policy, three controller requests and one fixture validation for the new policy, then HOLD before dispatch with another active peer. Six focused checks passed on Linux with platform adapters. These checks do not qualify the macOS executable.

**Decisive native check.** Use equivalent disposable profiles with maintenance due, eligible synthetic conversations and a loopback provider. Demonstrate a maintenance request in the control. With the new launch policy require zero maintenance requests, one timely IMPLEMENT dispatch and continued operation of a separate service. Keep blocking unexplained peers, surviving jobs and foreign role history. A missing control request makes the comparison inconclusive. Leave real profiles and previous batches untouched.

## When it appeared

| Revision | Evidence and limit |
|---|---|
| [3c41bed3, Dec 10](https://github.com/DmytroOrlov/forksync/blob/3c41bed380777121c53c1cf75fc0f5b6df78dbbd/src/forksync/directed/controller.py#L380-L402) | The first directed implementation already had the [strong check](https://github.com/DmytroOrlov/forksync/blob/3c41bed380777121c53c1cf75fc0f5b6df78dbbd/src/forksync/directed/native.py#L111-L124) followed by unchecked admission. Isolated original method bodies with scripted dependencies held on reads 1 and 2 and submitted on negative read 3. This dates the code defect. The first production occurrence remains unknown. |
| [733294f](https://github.com/DmytroOrlov/forksync/commit/733294f75227d3352489b3f2f2038d45896f1044), [2f2ab41](https://github.com/DmytroOrlov/forksync/commit/2f2ab41f838cdf921fafcfc6cc47e14de6ea5d88), [fcd4252](https://github.com/DmytroOrlov/forksync/commit/fcd425275e4d630c64fab1b34b24972c564a9472) | The checkout-specific profile gave way to the selected profile with exclusive reservation. The December 14 change allowed other database holders while preserving private-server checks. Moving to a shared profile did not introduce the inconsistent predicate. |
| [946cf241, Dec 21](../specs/001-directed-maintenance/research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21) | The successful `b-90346009` recorded five positive admissions. Its private runtime build was `202612202307`. That run never exercised a negative last observation. |
| [d6a26a96, Dec 22](https://github.com/DmytroOrlov/forksync/compare/946cf241486dd6f4d305ecc36a41e1547c6bc265...d6a26a96ac3d8b3523596f19c9ed2efadc350bf1) | The held batch used build `202612221049`. The two revisions share identical directed native, runtime native and session modules. The result below reproduces on both. The v8 evidence change and the newer binary are unnecessary to reproduce the logic error. |

## Reproduction across roles

The [executable control](writer-admission-review.md#reference-experiment) ran through public init and run in disposable repositories with real Git, SQLite and fixture validation. The native service and model replies were scripted. Linux used Python 3.13 and process adapters, outside the supported macOS environment. Each revision ran one clean control and eleven separate single-read injections. The fault was a well-formed active map containing one other session only during the chosen pending unsent prompt. The clean path determined the number of reads for each role.

| Pending request | Earlier positions producing HOLD | Last position producing a POST with negative admission | Validations on earlier HOLD |
|---|---|---|---|
| IMPLEMENT | 1, 2 | 3 | 0 |
| ACCEPT readiness | 1, 2, 3 | 4 | 0 |
| ACCEPT final | 1, 2, 3 | 4 | 1 |

On **each** revision the eight earlier stops preserved F0. All three negative admissions reached scripted acceptance and moved the fixture destination, as did the clean control. The assertion failed as intended at all three last positions. Position numbers describe this fixture only. No concurrent edits or real false promotions are inferred. These 24 runs establish reachability. They give no frequency estimate.

### What a local fix can and cannot preserve

Two disposable variations on the incident revision ran the same twelve cases each. Neither is shipped.

| Variation | Clean control | Eleven transient cases | Remaining limit |
|---|---|---|---|
| Require `quiet.quiescent` before marking a prompt possibly sent | Three positive admissions, one validation | All eleven held before the affected POST. The destination stayed at F0. | Protects future sends. The operator still has to intervene. |
| Repeat the checks for peer activity, then recheck identity, budget and work | Same | All eleven completed with three positive admissions and one validation each. | A nested read could exceed the proposed outer deadline. Clearance after activity needs a stronger ownership argument. |

Four focused fixture tests also passed on the second variation with a one-second test window. A persistent peer blocked sending. Recovery sent a confirmed unsent prompt once after clearance. An unexplained edit blocked dispatch and a post-export HOLD did not cause duplicate transmission. These tests do not qualify native service behavior or an upgrade.

**A counterexample to the simple guard.** In three additional disposable runs, the service accepted the first IMPLEMENT request and lost its acknowledgement. Set `f.native.ack_loss = "admitted"` before run in the reference experiment. Compare a clean run with injection on IMPLEMENT read 3. After `FIXTURE_LOST_ACK`, remove the injection, inspect the pending prompt and call `f.command("resume")` on the same fixture. Count the original message ID across both calls.

| Stored admission | Method used on resume | Actual result |
|---|---|---|
| Positive | New-send guard | Accepted, original request once, one validation |
| Negative | Original method | Accepted, original request once, one validation |
| Negative | New-send guard | Accepted, original request once, one validation |

All three initially preserved F0 and later moved the fixture destination. The method substitution used the same process and journal. This simulates a change of policy at recovery, without a binary restart. [The sent branch](https://github.com/DmytroOrlov/forksync/blob/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1/src/forksync/directed/controller.py#L1684-L1688) reconstructs a dispatch from recorded evidence. Avoiding duplicate POSTs alone does not make the original admission valid.

For a legacy negative record, keep observation and safe writer reconciliation available. Preserve the request, workspace and contradictory evidence. Block dependent authorization until the uncertainty is explicitly resolved. Never clear the sent marker, replay the request, silently convert the old observation to success or reset accepted history. The real unsent specimen is a distinct case. The [roadmap](directed-roadmap.md#preserve-progress-and-start-a-fresh-trial) separates those recovery decisions.

## Where the project repeated itself

The audit covered all 105 tracked Markdown files at the incident revision, including the archived specifications, retrospective, experiments, current contracts and packaged instructions. It used a full-text comparison by concern, followed by source and incident checks for the conclusions below. All 40 entries across the three historical snapshot manifests matched. The endpoint corpus describes commit history. It supplies no runtime observations. Historical requirements are evidence of previous intent. Current authority remains with the [charter](../.specify/memory/constitution.md), [specification](../specs/001-directed-maintenance/spec.md) and approved batch inputs.

### Decisions we reopened without enough justification

| Earlier decision | Recurrence | Consequence for the current plan |
|---|---|---|
| [D01, D08 and D11–D12](../design-history/forksync-decision-retrospective-2026-12-11.md#2-decision-register) record planning overhead, a proposed project protocol, then an attempt to reconstruct project policy through AST and runner-specific readers. [R7](../specs/001-directed-maintenance/research.md#r7-thin-native-execution-evidence-superseding-inventory-correlation) narrowed the integration. | The architecture proposal again made maintaining an OpenCode extension an option to simplify ForkSync. Runtime finality is a different engineering problem, but the maintenance cost would again fall on the fork. | **Scope drift.** Close that route. No fourth OpenCode feature, new API, plugin, database writer or special receipt format. Existing native checks and ordinary project maintenance stay useful. |
| [Dec 13, experimental limits](../design-history/forksync-decision-retrospective-2026-12-11.md) warned against turning a measurement into a requirement or making rescue of one batch the product objective. | Counting an assisted resume as an autonomous update, using a threefold cut as a target, or choosing an easier endpoint just to get a green run repeats that mistake. | **Decision risk.** Preserve all attempts. Treat code size, model rankings and elapsed time as observations. Measure useful delivery, interventions, behavior and cost. |
| [Dec 13, review premises](../design-history/forksync-decision-retrospective-2026-12-11.md) recorded three different recommendations without a new real run. [D14](../design-history/forksync-decision-retrospective-2026-12-11.md#2-decision-register) records a test that endorsed an incorrect cleanup criterion. | The v8 review established evidence attribution on scripted runs. The readiness recommendation exceeded that evidence. Neither the earlier success nor the reported v8 evidence matrix demonstrates the final negative read. | **Review drift.** Derive an independent failure prediction from the product contract. Vary when the same fact appears and check the external action. Require a test that fails under a deliberate reversal. |
| [Dec 14, shared profile](../design-history/forksync-decision-retrospective-2026-12-11.md#shared-profile-exclusivity-displaced-user-work-2026-12-14) removed a requirement to stop the user's ordinary service. | Treating a database peer as proof of a private-server writer, or treating every other session as harmless, would both discard the ownership boundary. | **Incorrect diagnosis corrected.** Keep the profile usable. Test a second service separately from an active peer on the owned server. No evidence that the old database-holder refusal returned. |

### Guarantees repeatedly implemented on just one path

- **Before sending.** [Pre-V0 §9](../design-history/pre-v0-2026-12-03/repository/specs/001-autonomous-fork-maintenance/contracts/runtime-adapter.md#9-ambiguous-dispatch-and-restart-recovery), [V0 §10](../design-history/pre-v01-2026-12-04/repository/specs/001-autonomous-fork-maintenance/contracts/runtime-adapter.md#10-ambiguous-dispatch-and-restart-recovery), [v0.1 FR-V01-062](../design-history/pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/spec.md) and the [first directed loop](../design-history/v02-direct-loop-2026-12-08/v0.2-design.md) already distinguish a prepared effect from an ambiguous one and require reconciliation. The current problem is enforcing one admission rule in normal operation and recovery. The old lifecycle machinery need not return.
- **Transient observations.** On December 17, a [missing process identity](../specs/001-directed-maintenance/research.md#transient-process-identity-during-the-ten-commit-trial-2026-12-17) and then a [live startup child](../specs/001-directed-maintenance/research.md#ordinary-runtime-child-during-first-use-2026-12-17) each led to corrections. December 22 is a third variation on requiring human help after an unresolved sample. A peer session carries different risks from an exiting child. The two earlier fixes did not cover that input. The [December 15](../specs/001-directed-maintenance/research.md#t031-terminal-turn-and-contradictory-job-evidence-2026-12-15) and [December 19](../specs/001-directed-maintenance/research.md#modern-target-trial-terminal-idle-with-running-job-2026-12-19) jobs followed dispatch. An empty activity map alone would have missed them.
- **Recovery and diagnostics.** [D16 in the original table](../design-history/forksync-decision-retrospective-2026-12-11.md#2-decision-register) lost native failure evidence. The [December 21 checkpoint](../design-history/forksync-decision-retrospective-2026-12-11.md#a-stored-checkpoint-was-mistaken-for-a-recovery-plan-2026-12-21) survived, while resuming could buy another writable turn. This incident preserved an unsent intent but lost the rejecting observation. Capture the decisive sample privately at the decision. A later status read cannot supply it. State the consequences of continuing in plain language.
- **Observations and authority.** The [pilot controls](v0.2-experiment/quality-hypotheses.md), [wrong finding ID](../specs/001-directed-maintenance/research.md#ac31884-finding-id-hold-2026-12-19), [missing fence](../specs/001-directed-maintenance/research.md#9b31adad-implement-report-hold-2026-12-21), [failed attempt and competing decisions](../specs/001-directed-maintenance/research.md#directed-decision-qualification-2026-12-21), [late veto and recovery](../specs/001-directed-maintenance/research.md#independent-review-of-2087cca-2026-12-21), [v7](../specs/001-directed-maintenance/testing.md#runtime-citation-regression) and [v8](../specs/001-directed-maintenance/testing.md#runtime-operation-regression) concern different facts. A syntactically valid answer, a successful stop, an eligible command or a matching line each proves only part of a decision. Keep the original negative cases. Normalization may change representation without guessing which finding, operation, author or outcome was intended.

### Work deliberately left open

- The [December 8 design](../design-history/v02-direct-loop-2026-12-08/v0.2-design.md) already envisaged functional commits. [Section 12](v0.2-design.md#12-batch-acceptance-and-product-commit-packaging) and FR-013 deliberately deliver one commit in the first slice. Manual reconstruction has a real recurring cost. [3A](directed-roadmap.md#3a-reconstruct-functional-commits) remains open and generic. This fork requires five complete messages in order. The new five-commit F0 does not implement automatic output shaping.
- The [accepted update](../specs/001-directed-maintenance/research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21) exposed stale knowledge, missed behavior and a push-hook failure. v8 narrows which execution may supply a line. It cannot guarantee that a reviewer selected a discriminating control. Use the actual candidate, positive and negative controls and independent semantic review. Avoid pre-solving an upcoming upstream change for the migration model.
- The [endpoint comparison](directed-roadmap.md#compare-endpoints-on-the-same-history) and [whole-update measures](directed-roadmap.md#measure-the-whole-update) remain distinct. This attempt used E = T and stopped before engineering. It supplies no comparison of intermediate endpoints or evidence for 99% autonomy.

## Why repeated reviews missed this

The [first-run test](https://github.com/DmytroOrlov/forksync/blob/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1/tests/directed/test_first_run.py#L225-L249) makes activity persist after an identity problem. It exercises refusal at an earlier gate. The successful migration saw clean inventories. Neither forces a change between the last two reads. The later reviews concentrated on attribution, validation, vetoes and interrupted effects. Those checks can pass while a caller ignores a negative value. The evidence supports a gap in coverage. It gives no basis to judge individual competence. The existing [AGENTS guidance](../AGENTS.md) already requires the original scenario and critical invariants.

The practical change is to check the implication at the actual write. For every POST, show the observed scope, how later contradictory facts were resolved and why exactly this effect was permitted once. Move a single event across adjacent reads, then crash before and after the journal write. Repeat for delivery and restart. Retain the shortest failing trace. An independent review earns its cost if it changes the decision, rules out a tempting unsafe change or supplies a reproducer that defeats a claimed guarantee.
