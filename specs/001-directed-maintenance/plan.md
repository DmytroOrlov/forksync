# Implementation Plan: Directed Fork Maintenance

[Documentation index](../../docs/README.md) · [Specification](spec.md) · [Design](../../docs/v0.2-design.md) · [Data model](data-model.md) · [Testing](testing.md) · [Tasks](tasks.md#current-status)

## Summary

This plan covers one operator-selected upstream interval in a dedicated
maintenance checkout. The [controller loop](#flow-single-loop-controllerdrive_batch)
keeps implementation checkpoints separate from the delivered commit.
The [module map](#source-code-repository-root--concrete-file-map) describes
the current code. [Recovery phases](#long-running-directed-recovery-slice-2026-12-19)
and the [trial index](research.md#trial-index) distinguish tested mechanisms
from open product questions. [Dated handoffs](#implementation-history) follow the current plan.

The [accepted `9b31adad` run](research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21)
demonstrated one unassisted batch after earlier attempts. The review
documents behavioral gaps, a reported static check failure and knowledge
proposals absent from the delivered tree. T031, SC-005 and SC-006 remain open.

See the [post-migration roadmap](../../docs/directed-roadmap.md) for delivery status and exit tests. [Part 1](../../docs/directed-roadmap.md#1-improve-migration-quality) addresses Git evidence, tracked knowledge and finding closure within the existing directed loop.

## Part 1 design decisions

The four inventories already contain extracted owners. Separate topic, fork and candidate lists spent space twice and skipped endpoint-only files. Select distinct paths across competing groups before printing directory counts. Use changed owner stems and Git moves as leads. Avoid project rules, semantic inference and another model request.

The controller already permits tracked Keepers and Seams edits, verifies frozen copies and hashes the shaped documents again before CAS. Proposals stayed in reports because no role owned publication. Give IMPLEMENT the configured paths and ACCEPT the grouped proposals. Reuse evidence-linked review resolutions for short, attributable dispositions and for the original blocking questions. A prose reminder alone still permits silent omission. A separate knowledge store or post-review editor would split authority or invalidate the tested tree.

Distinguish behavior-dependent findings at origin. Link successful observations to their turn and resulting tree without claiming command-time source. Reuse the independent readiness judgment on unchanged premises. An explicitly scheduled check still needs final evidence. Keep semantic relevance with ACCEPT, including equivalent controls and source-decisive repairs. Reuse the existing evidence-only path and correction bounds.

## Runtime evidence after Part 1

The v6 menu answered whether any direct command succeeded and whether a
validation receipt existed. Neither identified the observation resolving
the original question. Keep one owner for each fact. The initial reviewer
specifies the decisive verification and, where available, exact stable
results emitted by the project. For a finding without such pins the
addressing IMPLEMENT turn may supply the expected lines. Freeze these
before the closing review. A reviewer allowed to select a quotation from
its own output could simply quote a successful build. The controller checks citations against
retained execution, using the existing resolution, focused receipts and
named commands in the qualified archive. Independent ACCEPT judges the
producer, coverage and equivalence.

The [v7 collision](testing.md#runtime-operation-regression) showed that
an exact result alone can come from several unrelated operations. With
[v8](contracts/operation-results.md#runtime-citations-with-accept-v8)
freeze the intended producers alongside the expected results. Keep the
original finding authoritative for each supplied field. Allow the latest
addressing IMPLEMENT turn to fill gaps during ordinary repair or evidence
follow-up. Compare literal argument vectors and checkout working directories
or exact lane IDs before crediting a line. Keep the selected receipt and
index. This uses the existing dispatch and decision boundaries.

Use the same check for first admission and replay. A focused check from
an editing turn has ambiguous ordering. Obtain any missing observations
in the existing review or on an unchanged evidence-only turn. Carry a
verified answer through the linked readiness review until explicitly
reopened or its premises change. A different candidate needs fresh review
and qualification. Keep the original correction limits and effect order.
No new role, persistent queue, parser for test results or project-specific
scenario vocabulary.

## Technical Context

- **Language/Version**: Python ≥3.15 (`pyproject.toml` requires-python; recorded development environment 3.15.2). Standard library only (`dependencies = []`); no new dependencies.
- **Primary Dependencies**: Existing modules only — `git_engine.GitRepository`, `store.RepositoryLock`, `runtime.native.NativeHTTPClient/NativeProcess/verify_executable`, `runtime.session` attribution core, `validation_recipe.prepare_validation/verify_validation`, `selected_endpoint.verify_endpoint_interval`, `outcomes` error types, `project_inputs.Limits`.
- **Storage**: Per-repository SQLite (stdlib `sqlite3`) at `<git-common-dir>/forksync-directed/state.db`; retained Git refs under `refs/forksync/retained/` (existing namespace); immutable write-once receipt files (`receipts/<batch>/<sha256>.*`). Frozen controller originals under `forksync-directed/inputs/<batch>/`; agent-visible inputs at the configured ignored in-checkout relpath.
- **Testing**: stdlib unittest, focused public-path controls and one applicable directed regression gate after the correction. Preserve evidence for unchanged reused mechanisms; do not rerun or repair unrelated legacy/live gates to obtain green aggregates. Live runtime compatibility is separate from synthetic evidence.
- **Target Platform**: macOS operator workstation (native macOS OpenCode profile per coordination record); ordinary single checkout, no linked worktrees (`inspect_repository_layout` rejects them).
- **Project Type**: CLI (`forksync` console entry → additive `directed` subcommands).
- **Constraints**: One repository lock, ≤1 pending effect; intent before every protected external effect; recovery and normal paths share the promotion gate; preserve real validation exits; no OS-containment claims; no remote publication.
- **Scale/Scope**: One repo, one batch, one checkout, one selected history per wanted update, multiple engineering slices as needed. Deferred: moving upstream base in an active batch, automatic routing/endpoint selection, multi-batch autonomy, dashboards, extra reviewers.

## Constitution Check

*The original design assessment is superseded for validation. The correction removes project-specific coupling and excessive semantic accounting; implementation evidence remains necessary for the retained mechanical gates.*

| Principle | Design compliance |
|---|---|
| I. Working Product, Proportionate Engineering | Single coherent vertical slice; reuses proven Git/lock/recipe/attribution mechanisms at their actual contracts; new code only where interfaces provably do not fit (native profile boundary, promotion predicate, validation defaults). No assignments/feasibility/three-role resurrection, no routing/DSL/speculative layers. |
| II. Authoritative Owners and Protected Inputs | Operator freezes scope, baseline, target/endpoint, runtime/models, optional caps and policy. Controller owns identity/state/ref CAS; IMPLEMENT owns engineering; ACCEPT owns semantic assessment. Protect `.git/**`, operational inputs, governing Contract/validation authority and applicable frozen root AGENTS.md/Constitution and exact original recipe copies/metadata. Candidate recipe source may evolve within authority; prepare/pin its exact final invocation separately. No unapproved policy reduction. |
| III. Durable, Attributable Effects | Actual `RepositoryLock` class + `GitRepository._require_lock` concrete-type/identity check; intent-before-effect with observed reconciliation for prompt/checkpoint/shape/validation/promotion/draft/destination effects; lost ack ≠ dispatched-and-lost vs absent ambiguity handled per-kind; interrupt ack never treated as quiescence (`observe_quiescence` required). |
| IV. Evidence Before Acceptance | Frozen native invocation, exact source and raw evidence, actual exits, positive completion/cleanup. Independent ACCEPT judges all observed failures and material gaps; nonzero PASS requires frozen permission and a bound explicit explanation. No machine-completeness claim. |
| V. Exact Final Result and Safe Continuation | Promotion = CAS `destination: F0 → final` only after the single gate, with exact before/after identities persisted; a verified chain rooted at E; accepted pair + knowledge hashes reconciled only on completed effect; cumulative consumption across retries/resets/model replacement; local-only advancement. |

Development gates: tests exercise the actual public directed path incl.
negative/restart cases; decisive pre-existing assertions retained for reused
mechanisms and ported for replaced harnesses ([test scenarios](testing.md#synthetic-public-path-scenarios)).

## Project Structure

### Documentation (this feature)
```text
specs/001-directed-maintenance/
├── spec.md            # requirements (existing)
├── plan.md            # this file
├── research.md        # implementation research and dated trials
├── data-model.md      # minimal durable state + invariants
├── quickstart.md      # first run, recovery, repeat use and explicit configuration
├── testing.md         # public scenarios A1–A18 and native qualification
├── opencode-first-10.md  # project evidence from the ten-commit trial
├── contracts/
│   ├── cli.md             # public entry points, exit codes, status payload
│   ├── config.md          # directed.json schema + validation rules
│   ├── operation-results.md  # dispatch composition, batch-state, result envelopes
│   └── validation-receipt.md # invocation, operational completion/cleanup and raw evidence
└── tasks.md           # current implementation and correction scope
```

### Source Code (repository root) — concrete file map

The [directed package](../../src/forksync/directed/) implements the workflow.

| Module | Responsibility |
|---|---|
| `cli.py`, `progress.py`, `telegram.py` | Parse [commands](contracts/cli.md), report progress and outcomes, and send optional completion notifications. |
| `first_run.py`, `settings.py`, `config.py` | Resolve commits and runtime settings, prepare and approve the plan, handle F0 evidence and freeze [configuration](contracts/config.md). |
| `endpoints.py`, `recommend.py` | Compare integrated endpoints and optionally request one advisory plan. |
| `git_evidence.py` | Prepare the source and path comparisons provided to engineering and review. |
| `state.py` | Persist batch and effect records, local settings, evidence references and accepted state. |
| `controller.py` | Initialize, drive and recover batches, check promotion, reconcile destination changes, retire and report status. |
| `series.py` | Validate the reference selection, determine ownership, reconstruct commits and verify the delivered chain at each gate. |
| `gitsteps.py` | Prepare the draft, activate the work branch, checkpoint changes, shape the candidate and return the checkout. |
| `native.py`, `pty_writer.py` | Start and supervise the private OpenCode server, verify the selected database, session state, process family, PTY helper and shutdown. |
| `results.py`, `recovery.py` | Build invocations, verify [operation results](contracts/operation-results.md), retain rejection history and determine bounded recovery options. |
| `instructions/` | Package IMPLEMENT, ACCEPT, retained prior versions and the optional recommendation prompt. |
| `validation.py`, `disk.py` | Check headroom before new work, execute the approved recipe and retain [native evidence](contracts/validation-receipt.md) including the actual exit and cleanup. |

**Shared modules and packaging**

| File | Change |
|---|---|
| `src/forksync/git_engine.py` | Extract `inspect_workspace_changes`/`stage_workspace_changes` (R6, minus scope check); `inspect_assignment`/`stage_assignment` delegate + re-apply scope. No signature/behavior change for legacy callers. |
| `src/forksync/cli.py` | Additive `directed` subparser registration; legacy mutating entry points refuse a directed-owned repository under the canonical lock. Legacy behavior elsewhere stays unchanged. |
| `pyproject.toml` | Package the exact default instruction resources; test that an installed package can read them. |

**Reused unchanged** (verified at `bb9a35a`): `store.RepositoryLock` (+`GitRepository._require_lock`); `git_engine` `prepare_draft`, `create_provisional_commit`, `retain_draft_objects`, `retain_stage_objects`, `retain_provisional`, `retain_candidate`, `observe`, `commit_details`, `update_ref_cas` (plus `verify_admission`, `activate_integration_branch`, `adopt_candidate_commit`, `rollback_to_anchor`, `OperationAuthority`, `DraftResult.as_evidence`); `selected_endpoint.verify_endpoint_interval`; `runtime.native.verify_executable/NativeHTTPClient/NativeProcess/observe_process`; `runtime.session.prepare_prompt_intent/observe_turn/observe_quiescence/interrupt_and_reconcile/export_session/session_identity`; `validation_recipe.prepare_validation/verify_validation`; `outcomes.*`; `candidate_validation` workspace-check/direct-child pattern (conceptually; directed runner in `validation.py` with operator timeout + uncapped file evidence).

**Explicitly not reused by the directed path** (left intact for legacy tests): `store.Store` schema + `_evidence_blockers`/`_promotion_blockers`, `maintenance.py`, `assignment_plan.py`, `review.py` legacy schema, `runtime.authority.NativeProfile/AuthorizedRole/canonical_permissions/prepare_native_environment/trusted_config_document`, `runtime.session.dispatch_prompt/prompt_and_observe/create_session` legacy wrappers, `candidate_validation.validate_candidate` defaults (600s cap, 64 KiB cap, all-zero acceptance).

The [directed fixture](../../tests/support/directed_fixture.py) exercises
the CLI with disposable Git repositories. It substitutes scripted native
session behavior and uses a fixture recipe. See the [testing guide](testing.md)
for the scenario matrix, native opt-in and limits of each check.

## Design

### Flow (single loop, `controller.drive_batch`)

For `run --target`, hold the repository lock from admission through execution. Before a first batch exists, reuse exact F0 evidence if present; otherwise first-use approval can defer measurement while requiring a complete green final run. Record any explicitly requested F0 measurement separately in [local state](data-model.md#local-state-before-a-batch). On repeats select the accepted batch by ID. Both paths construct the validated configuration and enter the ordinary initialization and promotion logic. Explicit `init --config` stops after activation.

1. Lock, verify exact repository, recorded batch authority, pending effect and
   current workspace; reconcile the recorded next operation before any new
   dispatch or mutation. Resume must finish an interrupted init as well as
   later stages. Verify controller originals and agent-visible copies before
   and after execution, and before acceptance/promotion.
2. Init: validate all starting identities/ancestry, authority, approved scope
   and reference evidence; no unaccounted legacy writer or pending external effect. Freeze project knowledge/validation authority,
   actual recipe metadata and instructions from F0. Ensure the destination at
   F0 by recorded CAS if absent, prepare/retain draft and provisional commit,
   record/activate work branch. The starting source branch remains untouched.
3. Verify the independent executable and actual native role bindings at the
   operation. Reuse the explicitly selected persistent native profile, not a
   managed service; persist batch-owned launch/session intent. An optional
   scratch probe has no dispatch or promotion authority. Reconcile earlier
   probe writers before admitting work.
   For new deliveries expose pinned historical Git blobs through the private
   OpenCode tool. When the [package grant](contracts/config.md#optional-generation-and-candidate-preflight)
   is selected, check the fork's generated conflict declarations before
   reserving IMPLEMENT. Release the writer and checkpoint its edits before
   executing the selected scripts in order on one isolated committed copy.
   Record each intent before launch and wait before inspecting that producer's
   delta. Persist the verified combined Git revision before applying bytes
   and conditionally advancing both work and retention refs. A lost wait
   stops execution. Recovery can finish adoption of an already pinned result.
   Prepare protected input copies and exact current prompt intent before POST;
   observe the actual current turn via bounded requests; no whole-turn expiry unless explicitly configured. Preserve exact optional deadlines across restart. Terminal idle can precede a shell job/process exit. Keep observing positively identified activity under that same deadline, not a new whole-turn limit derived from quiescence_seconds. Bound each fresh inventory and keep unknown evidence and release fail-closed; do not export or checkpoint until the full writer gate passes.
   Checkpoint all completed attributable unprotected changes, including
   incomplete operation results; never attribute arbitrary dirty paths.
   For an eligible rejection, use the same IMPLEMENT operation and prompt
   journal with a separate deny-all session. Keep the origin, field diagnosis
   and remaining allowance in the existing rejection and recovery records.
   The [report contract](contracts/operation-results.md#automatic-report-clarification)
   limits what a fresh decision can change. Ordinary engineering resumes only
   on its own authority.
   Whole-update readiness goes to shaping; justified continuation (including new attributable evidence) stays in IMPLEMENT without full validation; HOLD
   preserves the checkpoint. Skip the first IMPLEMENT only for an explicitly
   requested clean draft, never after FINDINGS.
4. Shape the approved history from the adaptation tree, including knowledge
   updates. Use the ordered reference IDs frozen at admission. Partition the
   E-to-checkpoint delta using exact mode and object transitions. Return gaps
   to IMPLEMENT. Build in a private index under the shape intent. Verify the
   full chain, raw metadata and tree before adopting the journaled tip.
   See [write ordering](data-model.md#invariants).
5. Pin the candidate recipe and retain original F0 metadata. Dispatch
   independent ACCEPT for `readiness`. Verify the fork delta, witnesses,
   changed procedures and exclusions under frozen authority. Route findings
   directly to IMPLEMENT. Review evidence-only repairs before any full run.
6. After readiness PASS, the controller runs the exact full invocation and
   retains actual execution, exit and cleanup evidence. Apply the
   [retry and reference policy](contracts/validation-receipt.md). The same reviewer checks
   the receipt, changed premises and outstanding findings under the full
   approved scope. Require explicit closure and preserve rejected candidates
   and reports. Reuse an applicable receipt for evidence-only follow-up.
   Keep original proposals and review their dispositions. Only tracked changes in the reviewed tree travel with delivery.
7. Verify the final gate, persist the expected and intended destination,
   close the private runtime and recheck the gate, stop and budget. Perform
   and observe compare-and-swap (CAS). In one SQLite transaction reconcile
   the effect, accepted pair and tracked knowledge hashes, then schedule
   checkout return. See [write ordering](data-model.md#invariants) for the
   crash boundary. The next batch starts from the recorded E and final tip.

Gate (`evaluate_promotion_gate`, the only authorization for a new destination
CAS): exact controller-dispatched final purpose/scope and actual independent
review turn, candidate commit/tree/parent, evidence manifest and frozen
inputs/runtime/qualification/policy; Contract and validation authority
unchanged; actual complete authorized validation, true exit, and for nonzero exit
permission under FR-011 plus explicit evidence-linked independent assessment,
no missing mandatory evidence or open blocking findings; positive writer reconciliation
and expected destination tip. Python does not prove semantic completeness. A different
tree or material evidence change invalidates affected review. Normal and
recovery CAS use the same gate; completion of a previously performed CAS
reconciles only that exact recorded effect.

### Recovery rules (shared by run/resume)
Recover from the durable next operation and one pending external effect,
including init, native launch/session creation, checkpoint/shape, validation
and return checkout. Observe actual retained identities before a dependent
write. Retain the selected native profile/session database and batch-owned process records. A lost POST
is not known unaccepted from absence in one history read plus idle; recover
exact durable turn or positive non-admission, otherwise HOLD. Reattach only
to a verified owned runtime; a fresh instance cannot prove old-writer
quiescence. Verify all relevant writers and unresolved native/validation
children before checkpoint, restore or promotion. Restore only attributed
work; unknown changes/effects remain preserved. Ref old/intended/third and
crash-after-CAS outcomes follow the data-model contract. Consumption and
prior evidence never reset.

### Integration constraints
1. **Native runtime ownership** — use the independent pinned executable, frozen operator-selected configuration and explicitly selected existing native profile (R1/R3). Use the proven `serve --stdio` lease, independent HTTP password, private per-instance config/TMPDIR and exact native HOME/data/cache/state/database. Preserve the actual state/refresh-lock domain. Verify the owned server's open database on macOS at launch and every live writer boundary. Keep unrelated service and sidecar users running. Do not touch managed service settings, attach to Desktop, copy credentials or require login/probe success. Actual model and session operations establish compatibility.
2. **Permission model vs validation** — legacy rules deny shell; directed requires it. R4: preserve actual ordered permission readback (including recovery/dispatch), native shell action and mechanical gates. Scratch-tool choreography is optional diagnostics, not an authority token.
3. **Legacy validation defaults vs spec** — 600s cap / 64 KiB cap / all-zero rule conflict with FR-010–012. Resolution: new directed runner; legacy untouched.
4. **Legacy promotion predicate** — `_evidence_blockers` cannot distinguish intermediate/final. Resolution: new single gate (R9); legacy store unused by directed path.
5. **Prompt bodies lack a result schema** — resolution: controller envelope footer (R5); exact body hashes frozen, full dispatch is a new effective prompt version. Models ignoring the footer produce incomplete results; preserve attributable work and do not accept.
6. **Native evidence boundary** — the removed AST, framework readers, inventories and disposition arrays remain removed. Reuse raw native receipts and minimal operational completion/cleanup checks. Adapt OpenCode's existing recipe to material target-native changes; no universal parser, second runner or required new protocol. Retain each actual recipe and receipt identity, independently assess applicability.
7. **Real-pair qualification** — retain the exact F0 identity, available complete measurement and operator-approved admission scope under the selected OpenCode authority. First-target-only deferral records unknown F0, preserves the original recipe and guide and grants no inherited-red permission by itself. Final evidence is generated from actual native results. FR-011 permits explicit bounded repair-and-maintenance admission with mandatory closure of a named F0 defect before ACCEPT. Omit the unconditional E/T archive prerequisite for both red policies; require relevant endpoint evidence when the authority or material claims need it. Keep the existing final gate for applicable red reference evidence, independent assessment, complete execution and exact CAS. The [receipt-bound comparison](contracts/cli.md#engineering-evidence-and-progress) authorizes independent assessment of that exact held candidate only. F04 and actual product delivery remain distinct.
8. **Destination branch** must be at F0 or creatable by the recorded init effect; existing branch at any other commit = init HOLD (operator action).

## Correction scope and stopping rule

The earlier thin-controller correction remains completed at its recorded source and evidence; do not reopen unrelated work. The first-use amendment is a targeted continuation of this feature, not a restart of T001–T026. Map the next coherent implementation slice to open tasks below; prove affected public behavior and preserve decisive negative/restart controls. Correct mandatory ceilings without changing legacy runtime contracts unnecessarily (an optional directed observation deadline may be distinct from the existing bounded request mechanism). Reuse the native recipe and candidate preparation path, independently assess coverage, and preserve original receipts. Explicit retirement uses the existing lock and one effect to reconcile the clean retained checkpoint, owned shutdown, frozen profile identities and safe return to unchanged F0. It releases the batch slot without changing acceptance or consumption. Stop controller expansion here. After independent review, separately authorize the wanted update under new frozen authority. Keep the experimental history intact and measure operator effort.

The observed selector stop required separate writer reconciliation on the pending receipt. The controller verifies the exact pre-launch stop against the immutable paired operational trace and cleanup evidence, then routes only to repair. The first complete run led to independent findings. Changed source and coverage required a further run. The accepted checkout returned through the journaled stop path including the retained launcher's exit 143. See R16 for the three profiles, acceptance, assistance and limitations.

## Long-running directed recovery slice (2026-12-19)

Phases 1–3 have [disposable verification](research.md#directed-recovery-hardening-2026-12-19).
The [ac31884 HOLD](research.md#ac31884-finding-id-hold-2026-12-19) predates
these changes in the installed controller. Continue to use the existing
single-effect journal, writer checks and independent final review.
T031, SC-005 and SC-006 remain open.

| Phase | Work | Decisive boundary |
| --- | --- | --- |
| 1 — durable final validation | Journal exact observed child exit and raw retained evidence before materializing/linking the receipt; recover after either crash cut. | Same effect/receipt and one validation execution; missing exit, changed evidence or drift still HOLD. |
| 2 — scale existing turn observation | Stop bounded polling at the exact current prompt page; still verify full export before semantic completion. | Older history does not consume current-turn polling budget; missing anchor, contradictory current/older export or oversized current turn cannot authorize a checkpoint. |
| 3 — stop and operator visibility | Recheck transient supervisor stop reads within original cleanup bound. Extend read-only status for independent job/shell observations, actual validation and held-lock warning. | No duplicate external requests, false quiescence, leaked private output, or mutation by status. |
| 4 — disposable real macOS checks (pending) | On the pinned native runtime and genuine macOS process identity/PTY handling, fault the controller during active prompt, stop and validation; simulate a lost reply; resume after confirmed reboot using the same retained state. Exercise another user session concurrently. | No duplicate prompt, lost checkpoint, foreign writer operation or premature promotion; document exact blockers and actual wait exit. Stop immediately if ownership evidence is unknown. |
| 5 — wanted-update endurance (pending) | Complete an ordinary wanted real update; observe a prolonged run, growing history, runtime/process inventory, disk and interruption/recovery cost. Record actual receipt and independent ACCEPT; no artificial 72-hour wait as a prerequisite. | Real accepted destination and bounded operator intervention; distinguish verified recovery from safe HOLD. |

The first three phases are bounded engineering, not a claim that every failure
recovers. A controller crash before the actual validation wait observation is
durable still loses that exit, even if the recipe generated a ZIP. A surviving
wait owner (if needed) must remain under the canonical lock and preserve real
process/cleanup evidence; investigate this at phase 4 before introducing a
second architecture. A killed native runtime with no attributable terminal
record, persistent stop-verification failures, and a lost checkout/database
remain unresolved recovery boundaries. A detached supervisor is not by
itself a leaked current writer: classify exact generations/inodes and owned
sessions, never kill by a displayed path or old PID. Entire-session export
memory and disk costs remain to be measured; do not raise bounds blindly or
drop original evidence. Preserve the existing policy for upstream defects
and full final validation.

### Finding reference follow-up

The [two-review HOLD](research.md#ac31884-finding-id-hold-2026-12-19)
led to [dispatch-scoped references](contracts/operation-results.md#finding-identities)
in both roles. The controller freezes the reference map in each new
invocation with open findings. Both initial parsing and final promotion
replay expand references before coverage and closure checks. Persisted
results use canonical IDs and original reports remain unchanged.

The [two-review regression](../../tests/directed/test_findings_loop.py)
covers the original typo, checkpoint preservation, lost acknowledgement,
resume with no second dispatch and independent final closure. Live
reliability with the selected model still needs observation.

### Disk headroom follow-up

The operator measured approximately 7,694 MiB of incremental Rust artifacts
in the active checkout's two debug trees and 5,536 MiB in an older toolchain
build tree. Do not add nested directory totals or equate logical artifacts
with guaranteed reclaimable APFS capacity. The [implemented disk guard](contracts/cli.md#local-disk-headroom) samples
the checkout and journal before new work. It allows outstanding evidence
reconciliation and never deletes files.

Measure peak growth and reuse cost in a disposable clone.
Classify retained evidence, pinned SDKs, disposable build output and shared
package caches by exact owner and lifetime; do not assume an old directory
name proves inactivity. Compare actual native lane results and elapsed time
before considering reducing debug info/incremental output, bounded cache
retention, or sharing compatible build artifacts. Protect cleanup and do not
weaken validation independence. Long-running disk growth and automatic
reclamation remain unimplemented; the admission reserve is not a hard quota.

## Implementation history

These dated decisions and handoffs describe their original revisions.
For a new update follow the [operator guide](quickstart.md).

**December 21 decision integrity.** Verify native ownership and continuing
applicability first. Decode one supported representation, then bind independent
review to controller-owned evidence through a short reference and purpose.
Keep bounded recovery with the original effect handlers. The
[write order](data-model.md#decision-origin-and-admission-t032) and
[operator guidance](quickstart.md#resume-a-held-update) govern new work.
Retain existing v5 instruction bytes and hashes for both roles. The
controller footer, grammar and review schema are versioned separately.
Historical trials and their frozen identities remain evidence of those runs.

**Follow-up to 9ac31f2.** Close the batch-owned server at each reviewed
effect boundary. Keep the existing supervisor, session identities and
intent journal. Check the per-session OpenCode v2 event cursor and work
state in read-only snapshots spanning live verification and shutdown.
Exercise the real supervisor, a post-observation wake, contradictory reads,
mixed claims and masked retries on disposable repositories. Retain the
current result schema and fix the whitespace handling within its grammar.

**Follow-up to 2087cca.** Reuse the native interval verifier to check
overlaps at page boundaries and in partial exports. Keep those observations
through restart. Share the competition check between extraction and
objection recovery. Preserve the private shutdown protocol, record the
validation charge with launch permission, and check remaining active time
at the last point before issuing a CAS.

**December 20 recovery work.** The [assisted ac31884 update](research.md#ac31884-assisted-acceptance-2026-12-20)
reached final ACCEPT. Subsequent product repair is outside that decision.
See the [evidence proposal](../../docs/v0.2-experiment/opencode-migration-lessons.md),
[recovery phases](#long-running-directed-recovery-slice-2026-12-19) and
[open tasks](tasks.md#long-run-recovery-slice-2026-12-19). The dated handoffs
below describe the original trials and their pinned inputs.

**2026-12-19 · Endpoint advice prototype.** Compare reusable work, actual merge conflicts and known subsequent replacements before admission. One optional native plan turn reads a private evidence snapshot. The operator owns selection. Exercise [the public command](quickstart.md#try-endpoint-advice) against the full wanted horizon. A smaller batch must close useful work or isolate a concrete feasibility problem. Test discovery, disjoint work, subsequent removal, owner changes without conflicts, invalid proposals and unchanged fork state. The human trial judges the proposed tradeoff.

**Small-scope acceptance, 2026-12-18.** The [new ten-commit trial](research.md#accepted-ten-commit-update-2026-12-18) delivered an independently accepted fork in 47m03s with Ember in both roles and one full green run. Preserve the [earlier held trial](research.md#ten-commit-trial-outcome-2026-12-18) as historical evidence. Use the [new product baseline workflow](quickstart.md#next-update-after-product-commits) for the next meaningful target. New instruction versions move project-native premise checks earlier and avoid unnecessary duplication of required profile lanes. Existing frozen batches keep their instruction bodies and order. No new migration or validation mechanism.

**Runtime correction status, 2026-12-14:** [FR-006](spec.md) requires ordinary user OpenCode work to remain available. Whole-profile exclusivity is superseded by the [causal finding](../../design-history/forksync-decision-retrospective-2026-12-11.md#shared-profile-exclusivity-displaced-user-work-2026-12-14). The [selected correction](research.md#selected-runtime-correction-and-execution-map-2026-12-14) retains the existing owned native stdio runtime and replaces profile-wide absence checks with positive owned-runtime/database/session/job/process-family/PTY checks. The installed pair sustained a concurrent session-tagged shell command through a disposable owned HOLD, recovery and shutdown on December 14. See the T031 measurements in R16. Preserve the pending effect, original frozen authority and writer guarantees while replacing the faulty premise. This remains T031 and continuation of the already-authorized batch, not another migration or planning program.

Retain the existing directed loop and demonstrated safety invariants. Default to the wanted target, useful internal slices, complete final native invocation and independent ACCEPT. Correct first-use discrepancies in the existing feature: mandatory experimental cutoffs and frozen recipe evolution, then the observed lifecycle/handoff/progress limitations where needed for real use. No new controller, mandatory planner or validation scheduler. The next wanted update tests usefulness.

The [December 14 operating boundary](spec.md#operator-outcome-and-first-use-boundary-2026-12-14) prioritizes the first useful accepted update and removal of manual message transfer. The December 14 correction started from the preserved pending turn and [local evidence](research.md#retained-export-and-current-inputs-2026-12-14). It covered file-backed export ingestion, coexistence, actual progress and return of unresolved findings to IMPLEMENT before full validation. App installation, fork-feature evolution, sleep/lid recovery and resource scheduling do not expand this slice. Weekly use and roughly half-day completion are practical targets, not hard caps. See R16 for the measured limits of this correction.

### Prepared OpenCode fork (2026-12-17)

**Historical setup for the [ten-commit operator trial](quickstart.md#opencode-ten-commit-trial).** The [first operator attempt](research.md#operator-admission-failure-2026-12-17) stopped before the plan. The December 16 instructions below concerned a repeat from `16d786e` in the supervised repository. The selected `dev-next-clean` tip `cff22b3` is a different fork baseline. Its tracked test already includes the reviewed F4 correction. Measure that exact source or reuse matching evidence. Keep development hooks intact. The old directory now contains a new clone without the previous journal. Use [interactive OpenCode selection](quickstart.md#first-use-without-a-settings-file) on current main, or import existing trusted settings. Preserve any historical backup. The earlier continuation instructions below require the original state.

Use a single interactive target run through the installed CLI with `E = T = 2a8604c`. Keep `dev-next-clean` at its original tip and deliver locally to `forksync/first-10` if accepted. Record the result, time and interventions, including any [incomplete archive recovery](research.md#first-update-verification-2026-12-17). A successful trial alone leaves the substantial-update and recurring-use questions open.

### Operator trial (2026-12-15)

The assisted delivery at `16d786e` on upstream `c617e09` remains the accepted pair. The [F4 correction](research.md#coordinator-acceptance-of-f4-evidence-2026-12-15) is separate from this history. The December 14 recovery plan below describes that earlier delivery.

The next supervised attempt targeted `978d8a8`. Its upstream diff touched 10,368 files and the initial draft reported 137 conflicted paths. This tests a large jump. It cannot tell us whether an ordinary weekly update needs supervision.

On December 15 at 12:57:37 and 12:57:52 UTC, OpenCode reported the same running shell job for the owned session. The session appeared inactive and the directory's running-shell list had no match. The controller had exited with `DIRECTED_WRITER_ACTIVE` after one dispatched IMPLEMENT request and no validation. Neither an empty list nor a cancellation acknowledgement proves exit. The [subsequent recovery](research.md#t031-checkpoint-recovered-2026-12-15) verified the job identity and owned processes, cleared the writer obstruction and retained the work.

The [same-export comparison](research.md#t031-rust-prerequisite-2026-12-15) confirmed the local tool reader fix. The operator supplied pinned Rust tools. The [first validation](research.md#t031-first-validation-of-aeaf4c5-2026-12-15) of the Desktop migration stopped between commands. The [following run](research.md#t031-findings-and-operator-handoff-2026-12-16) reconciled that effect, repaired the candidate and reached independent findings. The subsequent IMPLEMENT ended in failure. Recovery preserved the edits at `309b440` and cleared the pending effect.

### First independent cycle (2026-12-16)

Continuing the supervised migration was useful for exercising recovery and the real findings loop. That feedback is available. Completing it is optional under the [first-use boundary](spec.md#operator-outcome-and-first-use-boundary-2026-12-14). Continue toward `978d8a8` if the operator wants this specific update. The number of sunk turns and passing checks does not determine that choice.

1. Preserve [bounded recovery](research.md#t031-bounded-implement-recovery-2026-12-16) and the [disposable foreground measurements](research.md#t031-disposable-foreground-verification-2026-12-16). Installed native cancellation and complete project-lane release remain unverified.
2. For a switch, obtain explicit retirement authorization and use FR-019 once the batch is eligible. Retain work, receipts and findings. Verify the unchanged accepted pair and returned checkout. After delivery instead, start from the new accepted pair.
3. Choose a useful interval. From the accepted pair the [ten-commit comparison](https://github.com/anomalyco/opencode/compare/c617e0993708983edb469fef5508c0d023507d25...2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491) is present locally, with seven paths in common with the fork delta among 89 changed files. The operator decides its value. Do not substitute this target into the active batch.
4. Exercise repeat use from the prepared fork. Use the recorded accepted pair, tracked knowledge and recipe, exact complete F0 reference and unchanged authorized settings. Carry the one-input correction as mandatory work for this baseline. Use [the target form of run](quickstart.md#repeat-maintenance) with explicit scope. The operator should not reconstruct JSON or transfer receipts.
5. Hand off through the public CLI. Let ForkSync handle focused work, validation at whole-update readiness and independent findings. Count time and interventions. A coordinator rescue identifies a product defect to address before repeating the same experiment.

A smaller trial can establish first use. Claim SC-005 only for a substantial wanted update that actually qualifies. The outstanding client, TUI and Desktop evidence is required for the affected candidate. Reassess applicability on the chosen interval. F04 packaging and later economics do not gate this first run.

### Earlier T031 runtime correction (2026-12-14)

- Preserve ordinary RPC bounds and frozen config; give large native export its own file-backed transport using the existing authenticated loopback/watchdog and receipt semantics. Recover the original prompt with zero new prompt POSTs. Standard-library JSON decoding may still materialize the payload; transport streaming is not a constant-memory parsing claim.
- Apply the narrower ownership fact consistently across launch, reattach, observation, checkpoint/promotion, retirement and stop. Require a positive owned-process database binding and own writer reconciliation. Unrelated user service/database holders and unrelated jobs remain available. Do not add managed-service attachment, profile copying or a new runtime architecture.
- The retained supervisor still executes old Python code. Before requesting its stop, retain attributed own-writer quiescence and exact owned-helper closure. Handle only the source-identified obsolete foreign-holder failure with append-only reconciliation of this prior proof, unchanged failure receipt and actual owned-process disappearance. Never waive arbitrary nonzero exits or invent proof after death.
- Add optional `directed resume --engineering-context PATH` through the existing locked receipt/manifest/history path. Preserve and checkpoint pending work, then schedule IMPLEMENT at an effect-free boundary before a new full profile. Keep old reports immutable, consume context atomically with the new prompt intent, and make repeated batch-scoped digests idempotent. Context is engineering evidence, not policy or acceptance authority; pending effects/CAS are reconciled first.
- Expose real running progress through existing observation/validation/export points on stderr and a retained log, keeping JSON stdout valid and last native activity distinct from polling. Exercise affected positive/negative/restart controls, one applicable directed regression and a narrow real coexistence check. Then resume the real batch with its known findings and normally one complete native profile at whole-update readiness, followed by independent ACCEPT and authorized local CAS or a precise material HOLD.

The first public recovery exposed a conflict between blanket protected-path refusal and frozen F0 absence of root instructions. Admit only the observed restoration of that absence. A completed prompt that already hit this refusal can supply its original, reverified delta to the checkpoint path without revising the report. See R16 for affected tests and real identities.
