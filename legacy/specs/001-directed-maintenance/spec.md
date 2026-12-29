# Feature Specification: Directed Fork Maintenance

**Feature Branch**: `main`
**Feature Directory**: `specs/001-directed-maintenance`
**Created**: 2026-12-10
**Status**: Active directed feature

[Documentation index](../../docs/README.md) · [Design](../../docs/v0.2-design.md) · [Scenarios](#user-scenarios--testing-mandatory) · [Requirements](#functional-requirements) · [Outcomes](#measurable-outcomes)

The operator selects the wanted upstream update. ForkSync normally integrates
it in one batch with E = T. The controller owns execution and local delivery.
IMPLEMENT owns engineering and independent ACCEPT evaluates the exact result.

**Qualification.** T027–T030 have focused implementation evidence.
T031, SC-005 and SC-006 remain open. The [trial index](research.md#trial-index)
separates the early assisted delivery, the small independent update and the
larger trials. The [accepted `9b31adad` batch](research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21)
completed without intervention after approval. Earlier attempts, remaining
behavioral gaps and unknown hands-on effort limit the whole-update claim.

## What makes a fork prepared

**Product requirement · 28 December 2026.** A maintainer, coordinator or
strong model uses the project's single preparation skill **once**, outside
ForkSync. The result should be easy to update with a less capable model.
Keep each customization close to the upstream code that owns the decision.
Remove duplicate logic. Leave a short route from the user's action to its
owner, a regression that catches a plausible mistake and a working command.
Make the exact working directory and arguments easy to find. The next agent
must be able to use the approved command without reconstructing the setup.

**During migration the skill is absent by design.** Keep project skill
discovery off. Neither IMPLEMENT nor ACCEPT may load, invoke or depend on
the preparation skill. They use the approved project inputs, exact available
commands and current evidence. Maintain these outputs as upstream evolves.
Weekly updates must work without the original coordinator or conversation.

### OpenCode on macOS

Use one project script, `script/n.py`, for **every local test**, from one file
to the full profile. Encode the relevant CI jobs, manifests and locks once.
Given an authorized source of dependencies, the script must work with empty
project caches, supply missing tools and substitute compatible private versions
when macOS tools are too new or too old. Leave global installs and credentials
alone. Preserve upstream assertions, selection, exits and real failures.

Keep installs isolated. Reuse verified downloads and compatible build work
across fresh clones. Refresh changed inputs. Bound disk use and reclaim only
owned, inactive data. A cache hit never establishes a passing result.
ForkSync controls permissions, invocation, evidence and local delivery.
OpenCode owns the environment and tests. Independent ACCEPT judges coverage.

**How to tell.** Without the skill, previous checkout or chat, can another
engineer find and run an affected test, see a real failure and verify the
fix? Try a conflicting system tool, a second clone and a changed dependency.
Compare hands-on work, downloads, builds and retained space. Do this during
preparation. Keep the ordinary migration free of extra setup gates.
[Current gaps and evidence](../../docs/directed-roadmap.md#current-priority).

## Directed decisions and recovery

For every new dispatch, establish [native origin and freshness](data-model.md#decision-origin-and-admission-t032)
before accepting a [versioned result](contracts/operation-results.md).
An explanation followed by a blank line and a complete object needs no
extra turn. Competing or split decisions confer no permission. Preserve
both native observations and the exact rejected claim through later progress.
Splitting an earlier claim across text parts of the same terminal assistant
must never hide it from the competition check. Positive authority still
requires one complete eligible part.

For new approvals, distinguish equivalent spelling, report defects, missing
engineering and unsafe claims. Normalize proven equivalents locally. After
saving attributable edits, request a [restricted corrected report](contracts/operation-results.md#automatic-report-clarification)
only for an explicit IMPLEMENT readiness claim with a correctable defect.
Allow at most two charged attempts including empty failures and abandoned
reservations. No ordinary writable fallback. Require a fresh confirmation
or HOLD. The controller keeps valid content, including each valid knowledge
proposal, and requests only defective fields. Require full validation of the
assembled report, unchanged engineering claims and all independent gates.
Retain historical decisions under the rules frozen for their dispatches.
See [qualification results](testing.md#bounded-report-clarification).

Allow another read after a transport failure, an unrelated response or a
consistent fragment missing the current dispatch. Check the visible portion
of each earlier decision even if pagination omitted its prompt. Preserve
contradictions across fallback, session reuse and restart.
Before each readiness-authorized launch and destination CAS, establish the
end of the private generation and unchanged session events across the last
live observation and shutdown. An ordinary user session in another project
can continue using the same profile.

Require an independent evidence-linked resolution of each prior objection.
Competing formal claims and a negative decision with invalid proposals or casing
remain objections even though the rejected result grants no authority.
Reconsideration may use applicable existing receipts. Only an observed,
discriminating focused check and specific independent assessment can support
the single autonomous retry on an unchanged red tree. Keep operator
amendments, inherited-red rules, full coverage and delivery gates intact.

Distinguish validation preparation from possible execution. Only proven
preparation can be abandoned without a charge and admitted again under
the ordinary gates. Recheck the active-time cap after the last receipt
check before any new destination CAS. Reconcile a completed CAS even if
the allowance has expired.

The CLI must explain the affected role, retained work, remaining risk,
actual disposition and consequences of the next action. Recheck every
recommendation under the repository lock. An unresolved POST, unknown
writer, contradictory execution or lost exit cannot be retried as a report
defect. Exercise these rules through disposable public commands and the
isolated native adapter. The next real update remains operator-owned.

## Prepared fork and repeat use (2026-12-17)

An operator with a prepared OpenCode fork can select the target through the installed CLI, choose trusted runtime settings once and approve the proposed local update. ForkSync assembles the configuration, reuses exact baseline evidence or records the approved measurement or deferral, and enters the existing controller. Requiring a coordinator script or manual preparation of run JSON for this case is a usability defect. Each fresh maintenance checkout must work independently even after deletion of the previous checkout. Select the executable and model interactively, then retain approved settings only in the current checkout.

The [first operator attempt](research.md#operator-admission-failure-2026-12-17) exposed a gap before the plan. A prepared source tree, an eligible maintenance checkout and a trusted runtime are separate facts. Preserve the developer's Git hooks. When settings are absent, the intended first-use path should let the operator select and approve the missing runtime choices without authoring a file or requiring a coordinator. The [published correction](research.md#normal-opencode-runtime-selection-2026-12-17) proposes the existing local OpenCode build or installed command and retains the approved settings. See the [subsequent trial evidence](research.md#trial-index) for actual deliveries and limitations.

After acceptance the recorded pair governs subsequent targets in that repository, including when an authorized inherited failure retained its nonzero exit. Keep approval, scope and evidence specific to the update. Show an actionable distinction between measurement recovery before a batch and resume after creation. See [US1 verification](research.md#first-update-verification-2026-12-17) for the remaining incomplete-archive limitation.

## Operator outcome and first-use boundary (2026-12-14)

- Remove routine human coordination: the model/controller loop carries engineering, findings, evidence and repairs forward without the operator copying messages between agents or starting a new coordinator session for every iteration. Deliver a substantial wanted update to an independently accepted local branch. T031 has delivered an assisted accepted local update. No unassisted end-to-end run has yet established SC-005 or ordinary-use experience.
- Keep the fork ready between updates. On repeat use the operator chooses the wanted target and authorizes scope and local delivery. Reuse the recorded accepted pair, tracked project knowledge and native recipe, applicable receipt and unchanged approved settings. A routine update should require no hand-built configuration, repackaged evidence or coordinator prompt. Surface only missing or changed decisions. Preserve exact target binding and explicit authority (FR-003/011/015).
- Treat any recurring need to interpret the controller journal, recover ordinary native work manually or pass findings between agents as a ForkSync usability defect. Correct the demonstrated cause in the normal path. Preserve ambiguous work and make a genuine HOLD actionable. Measure each intervention, including assistance that eventually succeeds.
- For the first independent run, choose a wanted interval that fits the actual fork and available model. Consider roughly ten adjacent upstream commits as a starting example. Check the size of the diff, changes to fork behavior and validation cost. A merge or package move can dominate the count. Within the batch the model takes the largest coherent step it can finish and check, then continues from evidence. The operator should not assign slices or relay results.
- A supervised attempt may stop once it identifies an actionable obstacle. Its completion is not a prerequisite for independent use. Preserve outstanding work and reconcile any pending effect before switching batches (FR-019). A small practice run alone does not establish SC-005.
- The operator normally updates weekly and would welcome completion within roughly half a day. Treat that as a usefulness and recurring-cost target, not an automatic timeout, mandatory new budget or permission to lower quality.
- Ordinary engineering work and user OpenCode sessions must remain usable on the same laptop (FR-006). New CPU/resource scheduling is not required for this first version. Actual running work, latest observable activity and reasons for waiting must be visible through existing CLI/native observations (FR-020).
- The operator should be able to see whether ForkSync is consuming resources and reclaim the laptop with one Ctrl+C in the running terminal. An unanswered pre-approval prompt must cancel immediately and release the lock without starting new work. Once work may have external effects, the stop must preserve reconciliation and verify release. Keep ordinary maintenance in the foreground from the operator's perspective. English is the working language for prompts, product messages, logs, reports and documentation. Preserve raw native evidence verbatim.
- Use `continue` for useful slices. `ready_for_acceptance` requests independent review of the entire selected update after known repairs and focused checks. Only independent readiness PASS on the shaped candidate and pinned recipe authorizes the controller to start the full candidate profile. The final review then checks the actual results against the complete approved scope. No early candidate profile runs.
- Before repeating, explain what changed and why the retained result cannot cover the final candidate. Reuse sufficient evidence for evidence-only review. On an unchanged red tree require the specific failed check, a new successful run of the affected native lane and an explanation of the intermittent failure. An unrelated command, a shell wrapper's success or a readiness declaration alone cannot justify the expense. Require independent review of the evidence before the controller retries. Allow at most one autonomous retry per tree. An additional qualification requires [explicit authorization with new evidence](contracts/cli.md#engineering-evidence-and-progress) under existing budgets (FR-010, FR-011, FR-018).
- Detect a genuine inability to finish to the required quality and report a concrete actionable HOLD. Keep correctable findings and useful next engineering steps inside the authorized loop. A tool that routinely stops without accepted updates has not established usefulness (US2/SC-005).
- The result ends at the accepted branch. Further build/install/application launch automation is outside this delivery. Fork-feature evolution occurs between upstream updates and is outside the maintenance batch. Sleep and accidental lid-close recovery are desirable later, not first-version gates; existing interruption, retained-work and no-ambiguous-replay guarantees remain required.

These clarifications guide the existing feature. They do not rewrite the retained batch's frozen authority/instructions or authorize a new batch, replay, guard removal or promotion.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Maintain an actual fork to a selected endpoint (Priority: P1)

As an operator I approve a proposed first baseline or use my recorded accepted pair. I choose the target and authorize the local destination, project obligations and runtime. ForkSync prepares the mechanical net delta, lets IMPLEMENT adapt it, shapes the final candidate, obtains independent readiness review, runs native validation and obtains independent final ACCEPT, and advances the destination only when the complete acceptance gate succeeds.

**Independent Test**: Exercise the public directed entry point on a disposable repository and controlled native interface; then exercise it on the next wanted real interval. The local destination remains at its prior tip until exact final acceptance. A subsequent batch can use the newly recorded accepted pair.

**Acceptance Scenarios**:

1. Given a valid starting pair and descendant endpoint, when adaptation and final acceptance succeed, then the destination points to the accepted final commit, its exact tree is the tested/reviewed tree, and the first delivered commit has the selected endpoint as its only parent.
2. Given mechanical integration with no additional engineering needed, when the final candidate is prepared, then independent readiness review, full applicable validation and independent final acceptance are still mandatory.
3. Given an intermediate PASS, stale candidate verdict, changed frozen input, unaccounted writer, wrong parent/tree or changed destination tip, then no accepted ref advances.
4. Given the user's OpenCode is doing ordinary work in another project, when ForkSync runs in its dedicated checkout and encounters HOLD, recovery or termination, then unrelated user sessions remain usable without closing/restarting their service or reserving their whole profile; ForkSync retains exact prompt attribution, no ambiguous replay and its own-writer reconciliation. R16 records the tested installed-pair shell scenario and its limits.
5. Given a clean prepared fork without a batch, when the operator declines the plan or the runtime file bytes differ at freeze, no model is dispatched and no destination or work ref is changed.
6. Given a stopped incomplete measurement, require positive writer release before accepting replacement evidence or authorizing a fresh attempt. Unknown release blocks target runs and explicit initialization.
7. Given a repeat update, reject conflicting destination, base or replacement evidence before work. Carry named mandatory repairs into the approved scope and use the accepted delivery's effective model bindings.
8. Given a useful partial slice with outstanding work, retain its checkpoint or new evidence and continue IMPLEMENT. Dispatch neither ACCEPT nor full validation until the entire selected update is ready for review.

### User Story 2 — Correct real findings without manual orchestration (Priority: P1)

As an operator I expect the controller to preserve rejected candidates and hand the actual ACCEPT findings and applicable evidence directly back to IMPLEMENT, rather than requiring me to write a new assignment or reconstruct the investigation.

**Independent Test**: A controlled session discovers a consequential problem, reports FINDINGS, implements a repair and independently reassesses the new candidate through the same public entry point.

**Acceptance Scenarios**:

1. Given actionable FINDINGS, the controller retains the original report and rejected checkpoint and supplies the finding unchanged to the next IMPLEMENT with applicable evidence, within frozen authority and any explicit operator cap.
2. Given a repair, then the previous final verdict cannot promote the new commit; the applicable final evidence and review must cover its new identity.
3. Given a plan-only native response or missing decision, then the operation remains incomplete; given a material unresolved blocker or a retry with no changed premise/useful remaining work, then the controller reports actionable HOLD rather than inventing completion or retrying indefinitely.
4. Given ordinary actionable findings within frozen authority and an available useful repair step, then the loop carries the retained evidence into that repair and reassessment without requiring the operator to relay messages or construct another assignment. Existing intermediate failures alone do not establish the material blocker in scenario 3.
5. Given an unchanged upstream failure, preserve the evidence and apply frozen policy. Neither role investigates its root cause or assigns a fix. Check comparable outcomes individually in both directions, since equal pass counts can hide a regression.
6. Given an owner split in a large clean delta, the bounded Git view should expose plausible parallel owners before repair. Show each selected file once with all mapped topics and its four identities. No inferred edit, later solution or T-only content belongs in that comparison.
7. IMPLEMENT records verified material lessons in tracked candidate Keepers or Seams. ACCEPT checks those documents against source and frozen controls. Account for proposals with reasons, including review-only discoveries. A required late edit returns through repair, shaping and applicable validation. Verify publication in a clone without journal access.
8. Keep the original decisive question through repair. Require independent evidence-linked explanations for blocking findings. Distinguish source proof from runtime observations, pending profile work and evidence-only follow-up. Reuse sufficient unchanged evidence and preserve earlier failures.
9. Given a runtime finding with project results pinned at origin, reject a successful unrelated command, a partial control set or a scheduled lane that omitted a required result. Allow the reviewer to obtain a missing observation on the same candidate without repeating a complete qualification. Without original pins, require IMPLEMENT to identify the project results before closing review. Require independent assessment of their relevance in both cases.
10. Given the same lines in a guide, an old log and a behavioral check, require the intended command and directory or named lane for each control. Preserve original pins. IMPLEMENT can supply missing operations before review. Unrelated output neither satisfies nor disqualifies a check. Reuse repeated successful evidence deterministically and retain failures and conflicts.

### User Story 3 — Resume safely after interruption (Priority: P1)

As an operator I can interrupt and resume a batch without redoing completed work, redispatching an ambiguous prompt, or destroying my own changes.

**Independent Test**: Send one Ctrl+C through an isolated foreground terminal at unanswered first-use and repeat-update prompts. Verify the command exits without Enter, releases the lock, preserves refs and prior state, and starts no new work. Exercise verified remote interrupt on a waiting prompt including incomplete redirected input. Send Ctrl+C through an isolated foreground terminal during a slow observation. Measure acknowledgement and actual child exit separately, keep an unrelated process alive and resume from persisted state. Exercise the same request through the verified lock owner and interrupt at protected effect boundaries.

**Acceptance Scenarios**:

1. A lost dispatch acknowledgement does not create a second model turn; an interrupt acknowledgement with a live or unknown writer does not permit replay or rollback.
2. A checkpoint/ref mutation completed before a controller crash is reconciled from actual Git state without replaying the effect; an unexpected third ref identity gives HOLD.
3. Unknown workspace changes, ignored-path collisions or unknown external effects are preserved and block destructive recovery. Completed attributable work and cumulative consumption survive restart and authorized model changes.
4. When the operator presses Ctrl+C during a foreground run, acknowledge the stop promptly, stop admitting new work, interrupt the owned work and show whether resources were released. Cover active model work, descendant jobs and validation. Preserve ordinary user OpenCode sessions. Reconcile an already performed ref update without repeating it.
5. On return to the shell, report whether owned work stopped, is still running or could not be verified. Keep unresolved work visible and provide a concrete stop or recovery action. An idle private runtime and a running migration are different states. A historical HOLD cannot establish current activity.
6. A second signal cannot repeat an external cancellation or prevent evidence capture. Missing job inventory is unknown. A still-running row after cancellation blocks further writes. A recipe exit alone cannot prove cleanup of independent lanes.
7. After a long wait, the operator can read the approved interval and delivery size, draft conflicts, turn outcomes, retained work, repair and review history, validation and any local promotion in terminal scrollback. Keep one live row for observations. Show uncertainty, the last attributable event when available and a safe read-only action on HOLD. Keep JSON stdout independent. See the [PTY qualification](testing.md#foreground-milestones-on-macos).

### User Story 4 — Accept based on real evidence, not green counts (Priority: P1)

As an operator I can use the maintained project's actual native recipe and retain its true outcomes, including inherited failures, without turning Python into a semantic reviewer or making unrelated upstream cleanup a universal prerequisite.

**Independent Test**: Drive green, policy-permitted inherited red, candidate red, absent/zero-selection, lost-exit and changed-identity cases through the final acceptance path.

**Acceptance Scenarios**:

1. Controller runs the exact pinned target-native full invocation on the final shaped candidate; both roles use existing focused native execution as applicable. Continuation/checkpoint schedules no full profile.
2. A complete nonzero native run retains its actual exit. It may be accepted only when FR-011 permits review of that result and independent final ACCEPT explains all observed failures against applicable candidate/reference evidence and establishes required behavior. Missing mandatory execution or a violated mandatory requirement is not waivable.
3. Lost exit, incomplete required execution, uncertain cleanup, a missing mandatory check, unresolved material coverage or failure blocks advancement. ACCEPT establishes the equivalence of changed assertions. The controller does not require or fabricate a machine-enumerated test inventory or per-test disposition registry.

### Edge Cases

- Dirty starting checkout; unsupported Git configuration/path type; wrong repo, branch or ancestry; second controller; protected input, invocation identity or runtime drift; legitimate candidate recipe evolution versus weakened authority.
- Clean merges with indirect semantic effects; changes outside initial conflict paths; renamed/deleted assertions; no source change after a completed turn.
- Native session success with no valid operation result; earlier assistant turn mistaken for current; model/effort mismatch; ambiguous dispatch, interrupt or validation process state.
- Infrastructure interruption during draft creation, staging, checkpoint, shaping, full validation or destination CAS; later operator work must not be erased.
- Same test name with changed fixture/dependencies/environment; different failed tests in a historically red lane; complete red versus incomplete execution; changed skips/exclusions; native logs that omit passing identities. Preserve actual evidence and its limitations; no automatic waiver or invented test identity.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Support one operator-selected repository and ordinary checkout, accepted upstream/fork pair, authorized local destination, wanted T and E (normally E = T). Earlier independent acceptance requires demonstrated feasibility or separate product value. Verify exact identities/ancestry before mutation. No automatic endpoint selection, moving base within a batch or remote publication. Optional [endpoint advice](contracts/cli.md#endpoint-advice) may compare earlier and later work and recommend a verified integrated step or identify a blocker before admission. It never authorizes an update or changes the accepted pair.
- **FR-002**: Keep one canonical repository lock and one pending controller external effect per repository. Preserve exact effect intent, expected prior state and observations before execution; reconcile the actual outcome before dependent execution. All mutating paths must enforce authority and recovery gates.
- **FR-003**: Freeze exact governing Contract, Keepers, Seams, validation authority, configured recipe path/environment and original F0 recipe/invocation, applicable original references, runtime/profile, instructions, role/model and operator policy. Resolve paths deterministically. Protect controller copies/metadata and operational inputs. Candidate recipe source may evolve under FR-010; pin its exact invocation at shape. Missing/ambiguous authority or unauthorized mutation remains HOLD.
- **FR-004**: Prepare the explicit-base mechanical net delta from U0/F0 to E, retain result tree, conflict stages, needed source objects and evidence, and keep the destination at its expected accepted tip during engineering. Supply read-only access to relevant U0/F0/E/T source and assertions, including renames and deletions.
  For Scala delivery both ordinary roles can read exact Git blobs outside
  diff context at the approved base, fork, endpoint and selected references.
  Reject arbitrary revisions, including reachable parents outside that set.
- **FR-005**: Dispatch the selected frozen IMPLEMENT and ACCEPT instructions (new defaults IMPLEMENT v8 and ACCEPT v8) with current factual state and relevant history. No mandatory planner, generated assignment, path allocation, coordinator, challenger, or summarization turn. IMPLEMENT chooses the engineering approach and may edit attributable unprotected product paths beyond textual conflicts. ACCEPT is independent and read-only with respect to product source/tests, Git and protected authority; focused native validation is allowed. No live user services or unapproved external effects.
  Where an update needs generated files, one approval may reserve disjoint
  output sets for several project scripts. Detect uncovered declared
  generated conflicts before model expenditure. Adopt the verified combined
  result only after each producer stays within its own grant. Earlier
  approvals retain their original scope.
- **FR-006**: Preserve the verified runtime/source boundary and exact profile/session identities across recovery while allowing the user's normal OpenCode work on the same laptop. Routine init, work, HOLD, resume and retirement must not require closing user OpenCode, stopping its service or exclusively reserving the whole user profile. Limit lifecycle operations to attributable ForkSync work; unrelated user sessions and jobs must remain usable. Keep the existing private server independently leased and verify its database binding and own writers. Establish a supported native integration without inventing a second orchestration layer or weakening writer/identity checks. Do not require copied credentials, new credential provisioning or a successful scratch probe. A probe is optional diagnostics only; unresolved probe writers still block unsafe work. OpenCode alone manages provider authentication through its native interface; the controller does not read, copy, parse or freeze provider credential storage. Attribute each turn and tools to the exact requested/current session and prompt, actual role/model/effort and terminal observation. Native success alone is insufficient. Preserve raw exports and semantic reports once. Retain the available exact prompts, inputs, native session context, outcomes, tool records and full runtime logs for successful, failed, interrupted and incomplete attempts, including runtime probes. Preserve private native state if export is unavailable. Expose a retained diagnostics location on failure; do not destroy evidence during teardown or require another model call to recover it. Credentials and private raw diagnostics stay out of ordinary reports and agent inputs. Prevent old-turn results, unauthorized model changes or implementation context from satisfying independent final review. No claim of OS sandboxing. Before a cancellation, reauthenticate the batch generation and session and confirm the same running job and owner in fresh inventory. Require verified ancestry for a descendant. Close only the proven quiet batch runtime when recovery permits.
- **FR-007**: The operator provides exclusive checkout write access to the controller and its admitted writer for as long as an unresolved operation may write, including during HOLD. After every completed file-changing model prompt, establish writer quiescence, protect inputs/refs/index, observe the attributable delta and retain its exact checkpoint. Preserve valid partial work. Verify the exact staged paths, staged tree, commit parent and observed result. The ownership premise provides neither OS containment nor detection of indistinguishable unauthorized concurrent writes. Preserve edits and incomplete receipts across an operator stop. Check the stopped workspace before attributing a later terminal observation.
- **FR-008**: Persist sufficient compact state, immutable history, source refs and receipts to continue after session or controller loss. Expose an actionable run/resume/status path, including expected identities, current checkpoint, pending effect, blocker, next action and consumption. Do not require database inspection to recover routine failures.
- **FR-009**: On interruption, establish the actual effect outcome and writer quiescence before retry, rollback or another write. Reconcile lost prompt acknowledgement with exact current turn; never blindly redispatch. Restore only attributable work to a known pre-turn anchor when permitted; unknown writes/effects or contradictory observations give HOLD with evidence preserved. Keep one stop request effective through bounded cleanup, including observation of positively running jobs and PTY descendants after cancellation. Ordinary resume of a recorded unresolved stop continues that same stop before any new engineering; return the verified release or precise HOLD, never replay an attempted cancellation. Record session and job requests before sending them. Preserve ambiguous responses for read-only reconciliation. Recheck actual sessions, jobs, process family, database binding and PTY state before claiming release. Retain validation as incomplete if interrupted, with its actual exit and separate cleanup evidence.
- **FR-010**: Use the existing project-owned recipe for [focused and full checks](#opencode-on-macos). IMPLEMENT adapts consequential native drift under frozen coverage and runs proportionate native checks. Use decisive evidence and the affected native lane where isolated checks have missed a real failure. At shaping pin the exact candidate recipe, authorized path, argv, environment and metadata. Retain the original and delta. Independent ACCEPT judges semantic preservation, witnesses and equivalent coverage before the controller runs the full profile. Retain actual source, runtime, recipe identity, child exit and cleanup. Weakened obligations or expanded exclusions need explicit operator authority. Use the existing runner and native reports.
- **FR-011**: Freeze the approved scope and sufficient applicable F0 evidence before migration as required by the selected authority. Reuse a complete exact F0 receipt when available. On a new first-target run only, if there is no such receipt, the operator-approved plan may explicitly supersede the selected authority’s timing requirement and defer the full initial measurement. Freeze the exact F0 commit/tree and original recipe/guide hashes with status unmeasured, no exit or synthetic receipt; do only material F0 comparisons as needed. In this case full exact final native validation must complete green with verified cleanup and independent final ACCEPT. No inherited-red policy is permitted by default at deferred admission. A stopped batch with a clean unchanged candidate and complete red receipt may receive an explicit receipt-bound operator authorization for independent review of applicable executed comparison evidence. This supersedes only the exit-zero condition for that candidate and receipt, never authorizes acceptance itself or waives unproven failures. Explicit-config admission and repeat receipt reuse retain their exact F0 requirements. An accepted complete nonzero receipt with its independent assessment qualifies the next F0 without remeasurement. Known red and incomplete or unresolved measurements remain subject to the existing repair/recovery gates. The operator may explicitly admit a measured F0 for a bounded repair-and-maintenance batch, with a named existing defect assigned as mandatory work before final ACCEPT; this is not a F0 PASS or permission to waive the defect. Obtain relevant E evidence when required by a material behavior or failure-attribution claim or the selected authority. The inherited-red permission flag alone does not require an E/T archive at init: applicable executed F0 evidence may suffice for unchanged inherited failures. Bind all evidence used for final assessment to that review; material evidence changes invalidate affected assessment. Use the existing frozen-reference mechanism or the receipt-bound review authorization for a held complete red candidate. Hash and retain the raw comparison evidence in the final review manifest; no new framework-specific inventory. Missing necessary evidence blocks acceptance. Retain original source and recipe identities and archive hashes; compare actual applicability, not equality with the final recipe hash. Never relabel historical evidence. T supplies future context, not unconditional current obligations. Use T evidence for E only when applicability is established. Reuse sufficient retained evidence; acquire only missing material prerequisites, not mandatory fresh full-profile reference runs. Permission for inherited red requires actual applicable executed reference evidence. On the ordinary target path return a complete red result to IMPLEMENT. Preserve the receipt. An unchanged tree may receive one autonomous controller retry only after a new successful shell observation and independent readiness review explaining its relevance to the specific failure in `validation_assessment`. A known upstream failure that still blocks delivery requires HOLD. Neither role runs the full profile.
- **FR-012**: Distinguish complete nonzero execution from incomplete execution, lost exit and unknown writer state. Independent ACCEPT accounts for observed failures and material evidence/coverage gaps using native reports, explicitly explains permitted inherited failures against candidate and reference evidence, and establishes preservation of required behavior. A red lane, matching test name or excluded test alone is not reference proof. Python enforces observed exit, completion, exact evidence identity, policy and final review binding. Permission for inherited red defaults to false. No mechanical per-test accounting, coverage-difference registry or parsing of semantic claims is required. This deliberately gives up machine proof of exhaustive failure enumeration; omission or misjudgment by the reviewer remains a semantic risk.

  Require positive evidence that all admitted validation writers are reconciled before resolving the pending effect. A stopped incomplete run cannot promote; a missing record, outer-process exit or timeout alone does not establish cleanup. Missing mandatory execution or required behavior is never an inherited-failure waiver. The independent reviewer may establish equivalent coverage or justified retirement under frozen authority without a controller-generated inventory.
- **FR-013**: Freeze the ordered operator-selected reference commits at approval. Keep the direct migration from U0/F0 to E. Before readiness, validation and final ACCEPT, reconstruct one nonempty commit per reference above E, preserving each responsibility, raw author identity, timestamp, zone, encoding and complete message bytes. For new approvals, preserve mechanically reproducible reference transitions against conflicting assignments and check every written tree before adopting the candidate. IMPLEMENT assigns new and ambiguous changes and explains transfers of adapted paths under the tracked project's delivery-history policy and reference responsibilities. Independent ACCEPT checks each parent-to-child diff and behavior, blocking misplaced changes at readiness. Require the exact linear chain, the complete migrated tree including modes and binary content, and the same reviewed, tested and promoted tip. Keep operational checkpoints separate. A history change requires fresh qualification. On a first target run automatically select the entire linear U0..F0 series, requiring explicit selection for nonlinear histories. Support explicit single-commit delivery and retain previously approved delivery modes on repeat and resume. Record (E, delivered tip) on promotion and verify it on repeat.
- **FR-014**: Every new batch, including mechanical-only work, uses independent ACCEPT for readiness and final review. Preserve the earlier order when resuming older frozen batches. Bind each verdict to the exact candidate, frozen authority, current turn, dispatched purpose and scope, applicable evidence and findings. Readiness PASS authorizes validation only. For final PASS, check the actual receipt and any changed premises, reuse applicable semantic work and cover all mandatory obligations. Require an explicit supported red assessment where FR-012 permits a nonzero result. FINDINGS returns to IMPLEMENT. A missing verdict is incomplete. An unresolved blocker requires HOLD.

  Before any promotion intent, a correctable review-evidence or finding-closure omission preserves the rejected result and returns to independent ACCEPT with the exact blocker. Reuse the unchanged candidate and sufficient receipt; do not repeat an unchanged unsuccessful premise.

  With ACCEPT v8 require [specific observations and their intended operations](contracts/operation-results.md#runtime-citations-with-accept-v8) for runtime findings. Freeze both before closing review. A matching line from another operation grants no permission, even on the right candidate. At readiness allow scheduling only as a deferral. Preserve the original finding, decisive verification and any pinned observations across repair, review, qualification, further evidence requests and restart. Require independent verification on the applicable candidate before delivery. A source-decisive finding can close by tracing the actual candidate. The reviewer owns classification, relevance and the adequacy of the controls.
- **FR-015**: One protected local promotion operation checks exact final review identity/purpose, observed complete applicable validation and actual exit, applicable FR-011 permission and bound independent assessment for a nonzero result, no outstanding blocking findings or missing mandatory evidence, positive writer reconciliation, protected authority and expected destination tip. Persist intent, CAS, observe actual ref and durably reconcile the accepted pair and verified knowledge. Normal execution and resume share the gate for any new ref mutation; reconcile an already-performed CAS only as that effect. No bypass via legacy commands or resume. Check stop intent after gate evaluation and immediately before CAS. A stopped, unperformed intent remains subject to the full gate on resume.
- **FR-016**: Record cumulative actual consumption and interventions across retries, fallback and pauses. In quality-first operation no mandatory model-turn, validation-run, active-time or whole-turn cap; honor optional explicit operator limits cumulatively. Preserve mechanical request/startup/shutdown/reconciliation bounds and native watchdogs. After an ordinary admitted turn reports terminal idle, positively observed native jobs or owned processes still belong to that turn: continue observing under the original explicit turn/active-time deadline (unbounded when absent), keeping the pending effect and repository lock. Each fresh inventory remains bounded; opaque or contradictory evidence, startup, bounded recovery and release retain fail-closed reconciliation limits. No automatic cancellation, redispatch or attribution before positive quiescence. Support operator-authorized model replacement with sufficient retained evidence. No automatic routing, capability score or speculative retry policy.
- **FR-017**: Retain necessary behavioral guarantees of reused Git, lock, recipe and native/recovery mechanisms. Keep or port decisive public-path controls for stale identity, ambiguous dispatch, unknown writers, ref CAS, rollback and actual validation outcomes. Replace assertions of obsolete implementation details; do not preserve them by retaining rejected mechanisms. Run affected checks and one applicable final regression gate, preserving real exits, unrelated historical failures and skips without repairing legacy infrastructure solely for green aggregates.
- **FR-018**: Measure cost across the entire wanted update. Normally run one complete final profile after independent readiness review. Repeat only under FR-010 and FR-011. Record actual human effort, consumption, causes of repeats and accepted result. Stop correcting scaffolding without demonstrated product need. A safe HOLD or assisted rescue is not SC-005; synthetic tests do not establish recurring economics or F04.

- **FR-019** Explicit retirement requires the exact latest unaccepted batch ID and a nonempty operator reason. Under the repository lock, journal one intent before shutdown or checkout change. Require an activated clean checkpoint, unchanged destination F0 and accepted state, reconciled effects, quiet writers and verified profile release. Preserve the work branch, checkpoint refs, frozen authority, findings, receipts, history and consumption. Only the identical request can recover from the recorded source or returned destination. Finish as `retired/done` without acceptance. A separately authorized init must use the unchanged pair.
- **FR-020**: Reuse existing CLI/status/native observations to expose the current operation, actual model/tool/command activity when observable, latest observed event/time, and an explicit waiting or blocked reason when known. Make ongoing output or a usable retained-log location available; disclose unavailable/stale observations without inventing activity or completion percentages. Do not leave a long-running invocation silently indistinguishable from a hung process. A new dashboard or monitoring subsystem is not required. Supply relevant retained diagnostic/tool results and authorized new engineering facts to later invocations with provenance, distinguishing native child exits from surrounding shell exits and unknown command-time source. Evidence-backed new knowledge can justify continuation without gratuitous source edits; unchanged unsuccessful premises HOLD. Do not expose credentials, rewrite frozen authority, or add a mandatory reviewer. Show batch, operation and Ctrl+C at startup. Use invocation elapsed time independent of cumulative consumption. Refresh one terminal line or print bounded plain notices when redirected. Acknowledge stopping even during a slow observation and distinguish work release from runtime shutdown in the result. Cancel blocking pre-approval input on one Ctrl+C or verified interrupt without starting new maintenance work. Preserve the cooperative stop and reconciliation boundary after approval.

### Key Entities

- **Batch authority**: pinned repository, destination, U0/F0/E/T, selected reference IDs in order, exact frozen inputs, runtime, models and policy.
- **Current checkpoint and final candidate**: recoverable Git state versus exact endpoint-shaped result eligible for final assessment.
- **Execution/validation record**: attributable operation, actual execution and raw evidence references, immutable independent reports and any policy-permitted red assessment bound to the exact run.
- **Pending effect**: one unresolved controller operation with expected pre-state and identity of its intended effect.
- **Accepted pair**: the verified upstream endpoint and exact accepted fork tip, recoverably associated with final acceptance and knowledge.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The public directed entry points complete a synthetic end-to-end run with exact final validation, independent final verdict and protected local CAS; the next run can use the accepted pair. A mechanical-only candidate also passes through the final gate.
- **SC-002**: Through the same public path, FINDINGS returns unchanged for repair and the corrected exact candidate is revalidated/reviewed. Stale or intermediate PASS, forbidden red, absent red assessment, explicitly unresolved mandatory evidence/failure, incomplete execution, uncertain cleanup or protected-state mismatch advances zero accepted refs. No claim that Python detects a semantically false explanation.
- **SC-003**: Deterministic interruption tests prove no duplicate dispatch after lost acknowledgement, no destructive restore with an unaccounted writer/unknown work, and correct reconciliation of old/intended/third ref states. Retain decisive pre-existing assertions for every reused or replaced critical mechanism.
- **SC-004**: The real native interface and project recipe are exercised with exact model/turn/runtime/candidate attribution and unmasked exits. Native and synthetic evidence are reported separately. Complete policy-permitted inherited-red and mandatory-blocking-red cases are distinguishable.
- **SC-005**: Establish preliminary usefulness through a substantial wanted real update to an independently accepted local tip, without bespoke routine operator orchestration or operator-authored repairs. Record actual hands-on effort, consumption and reasons for repeats. A safely held/assisted result is not this criterion. Optimize quality-equivalent strategies only after quality is established; later ordinary migrations establish recurring economics.

- **SC-006 (proposed correction controls)**: Useful slices and readiness findings schedule no full profiles. The first independent readiness PASS permits one final profile. A sufficient unchanged receipt supports evidence-only follow-up. Measurement-only survives former cutoffs while explicit caps and mechanical reconciliation remain effective. Recipe evolution preserves distinct historical identities, rejects mismatched execution and requires equivalent final coverage. Retirement permits subsequent init without accepted-pair mutation and refuses ambiguous effects. Handoff preserves relevant failed-child evidence and does not require meaningless edits. Test affected public paths; no current compliance claim.

## Assumptions and scope

- First delivery: a new directed v0.2 entry path, one repository, one ordinary checkout, one selected interval, one selected delivery history, local advancement, correction and restart. A strong model may implement the entire coherent slice. Do not restore v0.1's legacy orchestration or migrate its database as a prerequisite. Existing legacy tests remain engineering references unless replaced with reviewed equivalent scenarios.
- The implementation uses standard-library Python, actual existing Git primitives/canonical lock, compact per-repository SQLite state separate from v0.1 records, retained refs and immutable receipt files, and a small adaptation to the current native OpenCode interface. Exact interfaces belong in the technical plan.
- OpenCode is the first maintained project, not a universal project layout or validation protocol. Its project-owned recipe is the intended native entrypoint. Establish the exact F0 source, any available measured evidence and operator-approved admission disposition before migration (including an explicit first-target timing deferral if applicable); FR-011 permits a named mandatory repair in the first batch without weakening final acceptance. Obtain applicable endpoint evidence before claims that need it; historical comparison and targeted TLS evidence alone are not whole-baseline qualification. F04 remains a separate release gate. Unrelated upstream or legacy test cleanup is not a development prerequisite.
- Automatic model/endpoint selection, autonomous multi-batch progression, dashboards, extra reviewers and new research/calibration programs are deferred beyond this first slice. Retain agreed Phase 2 fallback and packaging boundaries; do not implement speculative compatibility machinery.
