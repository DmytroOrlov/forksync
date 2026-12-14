# Phase 0 Research: Directed Maintenance (001)

Historical implementation research at `bb9a35a33ad99617adbf589cffd92e6199f0e5aa`, subsequent targeted corrections and first-use observations. Prior decision text is provenance; the living design and active specification determine current requirements. The first-use amendment supersedes mandatory whole-turn cutoffs and permanently protected candidate recipe source while retaining exact immutable controller originals and mechanical guarantees.

## R1. Native dispatch boundary without the legacy three-role profile

- **Decision**: Add a thin directed adapter (`directed/native.py`) that calls
  `NativeHTTPClient` directly (create/get session, prompt, wait, messages,
  active/inbox/permission, interrupt, export, models) and reuses the
  turn-attribution core of `runtime/session.py`
  (`prepare_prompt_intent`, `PromptIntent`/`PromptDispatch`,
  `session_identity(require_permissions=False)`, `observe_turn`,
  `observe_quiescence`, `interrupt_and_reconcile`, `export_session`).
  The adapter constructs `PromptDispatch` itself after
  session-identity verification + admission quiescence, then calls
  `observe_turn(client, dispatch=..., expected_identity={provider, model, variant, agent})`.
   Observe the exact dispatched turn via bounded native requests, checking interrupts and quiescence. An explicit optional whole-turn deadline is not renewed by observation; measurement-only operation has no mandatory semantic deadline.
  Before dispatch persist exact prompt intent. A lost POST may have been
  admitted; absence from history and idle alone never authorize redispatch.
- **Rationale**: `dispatch_prompt`, `prompt_and_observe`, and
  `session.create_session` require `NativeProfile` (exactly the
  `planning/implementation/review` roles, a loopback provider route, and
  reconstructed provider settings), `ProjectInputs`, and `AuthorizedRole`
  (`runtime/session.py:846`, `runtime/authority.py:150`). The directed product
  has two operations, OpenCode-owned provider configuration, and no
  loopback-only inference restriction (coordination §10). The valuable,
  proven part is current-turn attribution in `_terminal_turn`
  (`session.py:529`): prompt metadata correlation, terminal idle, identity
  stability, and rejection of prior turns.
- **Alternatives considered**: (a) Fabricate a `NativeProfile` with a dummy
  planning role — rejected: manufactures legacy authority the product does not
  have. (b) Rewrite `session.py` — rejected: risks the retained
  `test_session_protocol.py` behavior for no product gain. (c) Call the HTTP
  client only — rejected: would reimplement `_terminal_turn` attribution.

## R2. Native compatibility is observed at the actual operation

- **Decision**: `directed probe` is optional diagnostics, with retained outcomes and positive writer reconciliation. Remove its PASS prerequisite from dispatch, resume, model replacement, invocation manifests and promotion. Actual verified executable, native model availability, exact session and permission readback, current-turn observation and positive writer quiescence remain mandatory. Retire synthetic probe receipt fabrication and tests of that gate.
- **Evidence and rationale**: The standalone-profile observation in [coordination.md](../../docs/v0.2-experiment/coordination.md#standalone-profile-observation-and-delivery-correction-2026-12-11) recorded a successful attributed real model turn using the existing native profile. A prior diagnostic falsely blocked on `opencode-go` connection count; its native provider mapped to integration `opencode`. `ModelResolver.prepare` selects `provider.integrationID ?? providerID`; configured provider/model settings may also authorize inference. A scratch PASS cannot prove present authorization. Do not replace it with another readiness token or impose per-provider credential counting. Keep optional probe diagnostics and unresolved-writer interlock, not proof of acceptance.

## R3. OpenCode owns the selected native profile; ForkSync owns its server

**Disposition, 2026-12-14:** Whole-profile exclusivity and standalone-only integration below describe the current implementation and its retained recovery constraints. They are superseded as product requirements by FR-006; ordinary user OpenCode work must continue. See the [cause and consequences](../../design-history/forksync-decision-retrospective-2026-12-11.md#shared-profile-exclusivity-displaced-user-work-2026-12-14) and [latest observation](#native-client-boundary-observation-2026-12-14). Do not bypass existing guards or mutate frozen batches from this documentation correction.

- **Decision**: Use the verified existing profile with native HOME and XDG data/cache/state roots and absolute existing database, recorded as `runtime.profile`. Freeze those public path identities and selected configuration file bytes; use private instance config and TMPDIR plus a generated HTTP password. The successful experiment used exactly this separation. Keep the existing `NativeProcess.start` argv and `start_client`/`_supervise` journal, exact process identity, session attribution and retained database. Never create a fresh empty database to recover an unresolved turn. No managed service, Desktop attachment, credential store copying, parsing, hashing or provisioning logic. Ordinary native credential refresh is not configuration drift.
- **Ownership limit**: OpenCode starts automations even in standalone mode; shared database support is not proof of safe concurrent product use. Managed servers run orphan-claim restart recovery; unregistered servers do not. `credential.ts` uses shared state-root refresh locks; do not isolate that root while sharing the database. This first delivery assumes the operator reserves the selected profile and has no pending jobs or enabled scheduled work that could write during the batch. On macOS inspect actual database/sidecar holders with `lsof` before opening the profile and when establishing writer quiescence: refuse observed foreign holders or inconclusive observations, never terminate them. The owned server must open the exact database. Preserve positive shutdown and no old unresolved probe/instance writers. These checks do not establish OS containment, a general multi-controller lease or absence of hidden background work. Do not introduce a concurrent-profile orchestration design.
- **Implementation boundary**: Resolve/validate public paths at configuration admission, retain the same identities through resume, use existing write-once instance config/password and bounded owned-process checks. No second profile implementation or automatic migration of obsolete active batch state. Keep private logs and session exports; never collect the entire user database. The successful diagnostic did not establish full engineering permissions or a real migration; exercise the actual directed path next.

## R4. Session permissions: mechanical gates are authoritative

- **Decision**: Directed permission rules: deny-all base; `read **` allow
  (minus `.git/**`); IMPLEMENT only: `edit **` allow, then deny
   `.git/**`, agent inputs and frozen governing authority/controller originals; candidate recipe source may evolve within frozen obligations (first-use correction, FR-010);
  ACCEPT: explicit edit denial; both roles: native `shell` action allowed so
  project-native validation can run.
  Require exact ordered session permission readback at creation, recovery and
  dispatch. Optional diagnostics may exercise tools; actual read-only ACCEPT
  and attributable IMPLEMENT behavior are established by native observations
  and protected-state checks. A mismatch is `RUNTIME_PERMISSION_MODEL` HOLD.
  No claim of shell sandboxing.
- **Rationale**: Legacy `canonical_permissions` denies `execute/shell/bash/...`
  (`authority.py:421`, `DENIED_ACTIONS`), which would block the mandatory
  native validation the product requires. Under the cooperative-agent trust
  model (design §10) permissions are advisory; protected-input checks,
  checkpoint attribution, and the promotion gate are the enforcement.
- **Alternatives**: Legacy ruleset verbatim — rejected (breaks validation).
  No permissions at all — rejected (loses the advisory boundary and the
  ACCEPT no-edit signal).

## R5. Operation-result envelope (instruction bodies unchanged)

- **Decision**: Dispatch text = byte-exact instruction body (IMPLEMENT v3
  sha256 `382b5714…`, Alternative ACCEPT sha256 `e4fb4fbb…`, verified against
  `docs/v0.2-experiment/forksync.{implement,accept}.md` at planning time) +
  a controller invocation block carrying factual identities (batch, role,
  purpose, checkpoint/candidate, findings verbatim, budget) + the requirement
  to end with exactly one fenced JSON result object
  (`forksync-implement-result/1` / `forksync-accept-result/2`, see
  `contracts/operation-results.md`). Missing, malformed, stale, or
  contradictory envelopes are *incomplete*, never success. ACCEPT `pass`
  requires purpose `final|final_followup`, candidate commit+tree equal to the
  shaped final candidate, and a reviewer session distinct from every
  IMPLEMENT session of the batch.
- **Rationale**: "Native success without the required current-turn operation
  result is incomplete." The frozen prompt files contain no machine result
  schema; a controller-appended factual footer (like the existing
  batch-state locator already in those files) adds correlation without
  changing the tested instruction bodies. Any future body change is a new
  instruction version with a new frozen hash. The complete dispatch including the new footer is a new effective version and has its own hash; the prior experiment tested only the original bodies. Bind result purpose/scope to the invocation; explicitly close prior findings by independent review.
- **Alternatives**: Parse free text by keywords — rejected (semantic string
  matching). New prompt versions — rejected (reopens established prompt
  decisions; see coordination product-transition note).

## R6. Checkpoint extraction from assignment staging, without the scope allowlist

- **Decision**: Refactor `git_engine.py` minimally: add
  `inspect_workspace_changes(lock, authority)` and
  `stage_workspace_changes(lock, authority, expected)` containing the exact
  current checks — index equals HEAD before staging, unchanged observation
  snapshot before staging, unsafe-path rejection, staged-paths == observed
  paths, verified written tree, checkpoint parent == observed HEAD — minus
  the predeclared `path_is_authorized` scope check.
  `inspect_assignment`/`stage_assignment` become thin wrappers that add the
  scope check back, preserving legacy signatures and tests.
- **Rationale**: User instruction: extract the behavior, remove the
  predeclared product-path restriction, do not manufacture assignments.
  Protected/unsafe/unknown-work checks remain in the directed path via an
   explicit protected-path set (agent inputs, `.git`, frozen governing authority/controller originals) evaluated by the directed checkpoint step. The candidate recipe implementation itself is proposed to become attributable project source, not immutable controller authority.
- **Alternatives**: Duplicate the logic in the directed package — rejected
  (two copies of a safety check). Ban the legacy methods — rejected
  (retained legacy tests still cover them).

## R7. Thin native execution evidence (superseding inventory correlation)

- **Decision**: Preserve the exact approved native invocation, true exit, source identity and raw evidence. The project owns execution; ACCEPT reads native reports and explains actual failures and material gaps. Python only establishes operational completion, intact evidence, positive writer reconciliation, frozen policy and current final acceptance binding. No mandatory AST/profile extraction, test-framework readers, passing inventory or per-test/coverage disposition registry. Use the original OpenCode receipt and command records for the small operational check; do not modify OpenCode for a ForkSync protocol.
- **Evidence**: The historical `81a59663` native archive contains 56 command records, 47 selected lanes, exit 1, eight failures in three lanes. U0 and fork each had four E2E failures, only one shared identity. The native records support independent comparison; omitted passing identities are a limitation, not a reason to invent an inventory. Prior synthetic completeness and AST-based replacements incurred substantial complexity without establishing migration usefulness.
- **Risk and tradeoff**: Exact machine enumeration of all failed tests is retired. ACCEPT must account for observed failures with applicable reference evidence and establish required behavior. Python does not grant a waiver based on a red lane, identity match or exclusion and cannot verify semantic completeness of a review. An incomplete run, lost exit or unresolved writer remains blocking. Inherited red is opt-in; actual nonzero exits remain nonzero. Retain the original archives and all historical observations. No fresh full-profile rerun solely for serialization or inventory collection.

## R8. Durable state: compact per-repository SQLite + refs + immutable files

- **Decision**: New store under `<git-common-dir>/forksync-directed/`:
  `state.db` (SQLite WAL, tables in `data-model.md`), `inputs/<batch>/`
  frozen controller originals, agent-visible inputs inside the checkout at
  the configured ignored relpath, and write-once `receipts/<batch>/` files
  named by sha256. One non-terminal batch and at most one pending effect per repository (enforced transactionally); retain next operation and native-instance identity so resume cannot accidentally start over.
  The legacy `store.Store` schema and `_evidence_blockers` are not used by
  the directed path.
- **Rationale**: FR-008/FR-015 and the verified reuse boundary: preserve
  intent-before-effect and observed-ref reconciliation invariants, not the
  assignment-driven schema.
- **Alternatives**: Reuse legacy store with manufactured records — rejected
  explicitly by the reuse decision.

## R9. Promotion gate replaces `_evidence_blockers`

- **Decision**: One function `evaluate_promotion_gate` in
  `directed/controller.py` collects blockers (identities, purpose, validation
  completion and policy-permitted red assessment, open findings, destination/protected state,
  writer quiescence, budget/authority). Normal promotion and resume share it
  for any *new* ref mutation. Recovery of an already-performed CAS completes
  only that exact recorded effect (obs == intended) without re-promoting.
  Legacy `_evidence_blockers` (`store.py:4494`) does not distinguish
  intermediate from final acceptance and is not reused.
- **Rationale**: Constitution III/V; spec FR-014/FR-015; SC-002 negative cases.

## R10. Branch topology and recurrence

- **Decision**: The authorized maintenance destination is the protected
  accepted tip for each batch. On first init, after checking all identities,
  ancestry, clean checkout and operator authority, ensure the destination
  exists at F0 (record the creation effect if needed); the starting source
  branch, if different, is left unchanged. Engineering uses a separate work
  branch. Set `OperationAuthority.original_branch=destination_branch` and
  `original_head=F0` for that batch, with expected branch/head set to the
  actual authorized work location. The existing `verify_admission` protects
  the destination throughout engineering. Promotion CAS moves F0 to final
  only after the single gate. Reconcile the accepted pair before the recorded
  safe return to destination. Never restore an obsolete original branch to
  F0 for a later batch. Next init uses the recorded E/final as U0/F0, with
  explicit inputs required to agree. `run_id=batch_id` and exact attempt IDs
  retain the existing Git retention namespaces.
- **Rationale**: A dedicated local maintenance branch stays unchanged during
  engineering; recurring maintenance must start from its actual newly
  accepted tip. The old three-branch assumption pinned a historical original
  branch to every future F0. Reuse `verify_admission` without that assumption.

## R3 follow-up — observed native shell owner (2026-12-12)

The first actual IMPLEMENT turn reached native idle but exposed a detached, directly owned `opencode-pty` protocol-9 daemon. An empty runtime child inventory is not equivalent to writer quiescence. Retain the exact server/profile and check both native pipe and PTY inventories, daemon registration, process-family identity and actual database holders. An owned idle daemon may remain alive between turns. Unknown children, live processes, unverified inventory or identity drift remain HOLD. At existing owner shutdown, reconcile the idle daemon before publishing the supervisor stop request; this also supports a retained supervisor running the former strict child check. Native shutdown must be observed, not inferred from acknowledgement. This does not establish OS containment or support concurrent users of the native profile. The native shell IPC is a runtime-specific interface, not a maintained-project validation protocol. No new probe or full regression is required solely to repeat sufficient unchanged evidence.

## R10 follow-up — defer ignored-path observation to destructive recovery (2026-12-12)

First live batch `b-1dafc8474bb348139c09a155547684ef`: archive `forksync-native-writer-result-rto1y_fr.zip`, SHA256 `c6caf857b6514079f19caa53e4f715a50ab8901df3fc536a0c05135af5a310a5`. Four native PTY correction controls passed; the live runtime writer check succeeded and the sole Husky config addition was removed, restoring the exact admitted digest. The original IMPLEMENT result was retained as incomplete because it cited unknown findings. Its five changed files entered pending checkpoint `ce81b75207ff4729b54c3c2ed931a00c`; Git `ls-files --others --ignored --exclude-standard -z` then exited -2 (SIGINT). Destination and anchor were unchanged, one model turn, zero final validation runs. The enclosing retry archive has stale earlier logs and a refused reapplication at already-published `7b396937`; do not interpret its exit 1 as a failed PTY correction. The reported cumulative active_seconds 4753.933 is not a measured model-inference duration; pending-effect wall time may include operator HOLD time.

`GitRepository.observe()` enumerated ignored dependency trees even though the serialized workspace identity, cleanliness, exact staging and checkpoint comparison did not consume the list. Only destructive rollback consumed it. Move the identical ignored collision scan and equal/ancestor/descendant check into `ignored_path_collisions()` immediately before rollback; an empty affected set needs no scan. Preserve tracked and untracked status, changed-content identity, index/HEAD checks, protected authority and the native `switch --no-overwrite-ignore` boundary. No change to snapshot schema, existing batch authority, journal, ref mutation or independent acceptance. Do not remove or move ignored dependency directories merely to appease checkpoint. The signal exit establishes interrupted enumeration, not a measured cause or duration of all latency on macOS.

Local Git controls on the exact source blobs: 15 passed (draft engine, two existing ignored collision witnesses and literal-path rollback). New staging/reconciliation witness fails on the old unconditional ignored enumeration. The fresh rollback-collision witness fails when its collision guard is removed in a disposable repo. Both pass after restoring the corrected code. Reuse the existing native PTY and policy evidence; no repeated full controller regression or reference validation. Resume the recorded checkpoint through the public CLI; the expected malformed-result HOLD must preserve that checkpoint before another IMPLEMENT turn. Final candidate validation and independent acceptance remain outstanding.

## R11. First-use architecture reconciliation (2026-12-13; proposed)

Keep the established two-operation direct loop, exact final acceptance and recovery. Source at `2c9de82cf48d8de97752c1b8fb7fdc89e144c8a3` demonstrates the actual discrepancies: mandatory `config.py` budgets and `Limits.wait_seconds=1800`, `controller.py` turn deadline and source-delta-only continuation, `config.freeze` equality of historical receipt recipe with F0 recipe, `native.protected_paths` protection of candidate recipe source, and `init` requiring accepted/done. This conflicts with quality-first design §13, useful evidence-only progress, and the wanted target as product unit.

The next upstream commit after E (`0edead793ce21867354fe50385dd4f853beddb3e`) changes AI devDependencies, not its test script. The project `review_plan` rejects whole-manifest drift. Real target harness changes still need engineering; do not simply disable all review. Proposed owner boundary: freeze obligations/configured entrypoint/environment and original evidence; allow equivalent project recipe adaptation, pin the candidate invocation at shape, bind every receipt to its own actual source/recipe, and independently assess applicability and coverage. Reuse `prepare_validation`/`verify_validation` and native execution. No mandatory reference requalification solely for changed recipe bytes, AST, coverage parser or separate scheduler. Do not treat user authorization as permission to relax required coverage.

See the coordination record for first-use receipts, the three Astra reviews and superseded premises. The next experiment uses direct-to-target slices and normally one final profile; repeated final validation is justified only by material change. No claim that the entire target is already feasible. Proposed lifecycle/feedback/observability changes remain unimplemented. No silent modification of the retained batch or historical evidence.

## R12. T027 directed resource semantics (2026-12-13)

New batches freeze absent or null count, active-time and whole-turn caps as null. The prompt journal retains either null or the original absolute deadline derived from the shorter applicable duration. POST and observation remain bounded. Directed wait propagates unrelated native failures. Legacy process limits are unchanged. Omission on resume matches a frozen historical 1800-second default, while explicit null or a different value cannot remove it. An explicit 1800 and the old default are indistinguishable in normalized authority. Either retains 1800. Reconcile pending effects before admitting new work. Controller-accounted active seconds can include unresolved-effect intervals and cannot measure inference or operator labor separately.

Focused PASS from clean `b984afc` (only Spec Kit tooling differed from `a45d552`). Evidence in `~/git/forksync-v02-live-inputs/t027-resource-semantics/`. Initial controls exited 1 with five failures. An isolated starting-source run also exited 1, reproducing the 1900-second unresolved turn and rejection of a shorter turn than request bound. The public progress control exited 0 after 27 turns and seven distinct validated trees with retained receipts and independent final review. Nine other resource tests and nine recovery tests each passed in groups exiting 0. These include uncapped lost acknowledgement, interrupt with an active writer, expired read-only reconciliation, cumulative model replacement and completed CAS beyond the active cap. An additional crash test exposed new session creation after an expired runtime launch (exit 1). Four final admission checks exited 0 after rechecking the budget before session creation and validation.

The reused boundary group exited 1 with five passing controls and two errors. A truthy unconfigured supervisor mock also failed on starting source. Explicit busy and idle observations now exercise refusal and clean shutdown with null wait (exit 0). The historical native class setup rejected a changed executable pin. Its unchanged fake HTTP method passed separately without that class setup (exit 0). No live qualification or pin change. T028 still needs candidate recipe evolution and exact evidence binding. T029–T031 and SC-005, SC-006 and F04 remain open.

**Retained interruption follow-up (2026-12-13).** At clean `be5509b74820957236f10cd5bbd7d7701bc6e7e9`, an uncapped pending prompt with a recorded interruption, an idle writer and only the admitted user message re-entered ordinary polling on resume. The new public recovery control failed immediately on the first wait (exit 1). Resume now passes the journaled interruption to the existing bounded read-only observation path. Missing terminal evidence returns `DIRECTED_TURN_UNRESOLVED` with the exact pending effect and edit preserved. No repeat interrupt, POST, checkpoint or restore occurs. Terminal attribution and writer quiescence remain required. The new control and the existing active-writer then successful interrupted-turn reconciliation control passed together (exit 0). Commands, logs, exits and patches are in `~/git/forksync-v02-live-inputs/t027-resource-semantics/retained-interruption/`.

**Independent adjudication, 2026-12-13.** T027 PASS for the focused engineering scope. The coordinator verified all 283 listed member hashes in `forksync-t028-input-pnzlibec.zip` (SHA256 `2081f6a6b09236431f29ce16ae463bda4d3cf370087830bd52df1352b6d40cc4`). Published source and test changes match the final admission patch (SHA256 `de5c34694bf6c03ee984c64cfcc8f156d878029c326b7d7d906f9dae97fdfaa7`) and retained-interruption verification patch. The last interruption negative exited 1 before correction and both affected recovery controls exited 0 afterward. Individual .command files and intermediate standalone Python snapshots were absent from the collection. Retained logs, exits, exact published changes and controls support focused closure. The historical executable-pin setup error remains separate. This adjudication reuses that evidence.

## R13. T028 project-native recipe evolution (2026-12-13)

Starting HEAD `4ea8bcbf59474844cda3284d2c5c02a767557957`, tree `fc28d48fcc4275dc0e041258e689ed03b49d6d7f`. New frozen authorities record `recipe_evolution: true`. Markerless batches keep the previous permissions and F0 invocation. The editable project path is distinct from both the protected original and the exact regular tracked recipe prepared for each shaped commit. Shape journals the canonical metadata reference before adoption. Read-only resolution checks the reference against Git, the configured path and original interpreter/environment. The validation effect, receipt, ACCEPT manifest and promotion gate bind the same invocation. Resume preserves actual execution evidence and cannot repair a missing recorded input or invent an exit.

The operator must explicitly authorize equivalent native execution changes within frozen behavioral obligations, assertions, exclusions and execution permissions in the next scope. Preserve historical measurement documents as written. Each approved archive retains its own recorded recipe hash and source, even for an externally supplied recipe. ACCEPT judges applicability and equivalence, including dependencies, harness, selections and execution conditions. Mechanical checks cannot detect every semantic omission or provide OS containment.

**Independent OpenCode source witness.** Reused the coordinator's reported disposable source checks from `forksync-t028-native-witness.zip` (SHA256 `63f71c068ae148c10bd6e64adb621594cbf4041b087a15ea5b72822e531b36c4`, patch `d2c252fb362607ee9d41a9a40b8d76694fb5b77288f816fdf4a4b7bfc358d469`). At F0 `93af6051eaedbfd21e82d66cdc6004f1597d5c21`, script/n.py blob `a7673377e45ab92cc806b15d0733d2ebe707da2b`, SHA256 `e574a832c3c976dca23b32895e6a7fef0cf4a6bde67819cd34702c625036cdb2`, 36 of 43 REVIEWED entries guarded whole manifests. The witness recipe `89f86f53e853a96ce33dda0f3f5910219a45b7f6da0cc70326f9c55fa883357f` signs relevant script and setup fields. Both passed F0 review. Only the evolved guard tolerated dependency-only and version drift. Changed test commands, root lifecycle, actual target component harness, added GUI paths and the new S3 manifest remained blocking. PLAN, exclusions, runtime pins and other blob guards were unchanged. GUI evidence covered inventory paths only. The kit was unavailable in Downloads here. No witness installation or native suite run.

**Still open.** T031 must engineer and qualify the wanted target `c617e0993708983edb469fef5508c0d023507d25`, tree `55126f7089e34e82b47d5f654cb3705ccd030ffa`, including Lab, isolation and parallelism changes, GUI wrapper and new paths, ordinary artifact tests and core sharding. Preserve the live-service and credential prohibitions. T029–T031, SC-005, SC-006 and F04 remain open. The held real experiment remains unaccepted and untouched.

**Focused controller PASS.** Evidence in `~/git/forksync-v02-live-inputs/t028-recipe-evolution/`. Before implementation the two new public controls exited 1 with `DIRECTED_FREEZE_FAILED` and `DIRECTED_PROTECTED_PATH`. Both passed after correction (exit 0). Across the affected runs 39 distinct tests passed, including 11 new controls. The initial identities group exited 1 because the test expected exit 3 for a stale archive digest. The controller correctly returned security failure 5. The wrong-source case passed in that group. The corrected digest control and resumed candidate-copy CAS control passed together (exit 0). All other after groups exited 0.

In the disposable fixture, real Python executions reported their own file digests. Scripted independent review rejected omitted cases, then verified the repair on a second candidate. Both invocation references, logs and archives remained distinct, and only the reviewed repair promoted. Shape recovery reused its exact commit and metadata with one execution. Missing, invalid, redirected or altered inputs, wrong invocation, lost exit and unknown cleanup blocked progress. A self-modifying prepared recipe left the real exit and archive available without replay. The affected gate also covered historical permissions, original authority, endpoint applicability and review-envelope retry. This exercises controller behavior with scripted model responses.

> Independent adjudication, 2026-12-13. T028 PASS for the focused engineering scope. The coordinator verified all 63 listed member SHA256 checksums in t028-recipe-evolution.zip (SHA256 642dcb072c9d582fc9e9ee50d681b4be4897770ee71d322101a6d719f8096e15). The retained final.diff (SHA256 f403897f4e5b858e4c1170e44246d3ac428da924e6611987158b50bffed13f4e) applies to 4ea8bcbf59474844cda3284d2c5c02a767557957 and reproduces all 14 files of published f3aa86434fdccba2064ac1aca51d2a68547e9e08 byte for byte. Raw command/log/exit records confirm 39 distinct successful test methods, including 11 new controls; both decisive before-controls fail and pass after correction. The retained identities failure was an incorrect test expectation for the correct stale-digest security exit 5; the corrected expectation passed. Review used retained evidence and source assertions without rerunning suites. Intermediate first-after sources were reconstructed and transient fixture child archives were not separately retained in full. Scripted ACCEPT and the reused source-only OpenCode witness do not establish live semantic qualification, a real accepted migration, SC-005, SC-006 or F04.

## R14. T029 whole-update readiness and evidence handoff (2026-12-13)

New batches default to IMPLEMENT v4 and ACCEPT v2. Frozen explicit and omitted versions preserve the original authority and pending prompt. IMPLEMENT can continue with a changed premise, a new correlated source read or diagnostic and concrete obligations. The controller checks observed differences and retains reports. The roles judge materiality. Source checkpoints remain separate from evidence-only turns. A reviewer can identify evidence-only findings through local IDs in `missing_evidence`. The same candidate can return to fresh independent review with new evidence and the verified complete receipt. The normal promotion gate still requires explicit closure.

Both before-controls failed on `f3aa8643` with `DIRECTED_NO_PROGRESS` (unittest exit 1) and passed after correction. The final groups passed 17 distinct methods (7 new, 10 existing, all groups exit 0). Two source slices and a source read led to one validation. Other controls checked lost acknowledgement and fresh session handoff, repeated claims, stale review, tampering, read-only activity and installed instruction hashes. A real failed child reported lane exit 1 while successful cleanup left shell exit 0. The linked diagnostic retains the reported lane failure and the observed outer shell exit; structured `child_exit_code` and command-time source remain unknown.

Evidence is in `~/git/forksync-v02-live-inputs/t029-readiness-handoff/` and its sibling ZIP. Scripted native sessions and disposable repositories demonstrate controller behavior and drawer guidance only. No live model judgment, verified drawer repair or target qualification. T030, T031, SC-005, SC-006 and F04 remain open. The historical batch remains untouched and unaccepted.

> Independent adjudication, 2026-12-13. T029 PASS for the focused engineering scope. The coordinator verified the received t029-readiness-handoff.zip SHA256 0b670f7a3cf164f3bc22c483fac774158c8d2e226a2e689ace5d0518eef7b204, all 87 listed member checksums and ZIP CRC. The retained final.diff (SHA256 5befeabf23af9ddf44dc3acadcf60336b1641da842b19e31c676e9bf79a70a8f) applies to f3aa86434fdccba2064ac1aca51d2a68547e9e08 and reproduces all 15 files of published 3d0d7017fe5fa69d4c291b24149b35028c37504a byte for byte. Raw command/log/exit records from the three final groups confirm 17 distinct successful test methods, including 7 new controls. Both decisive before-controls fail on unchanged production code, pass with the identical test file after correction, and pass again in the final readiness module. Per-run snapshots and source manifests are retained; final-group production bytes match the published source. Source review found no blocking defect in the changed instruction, continuation, evidence handoff, status or promotion paths. The failed-child control retains outer shell exit 0 and the reported lane exit 1 while leaving structured child_exit_code and command-time source unknown. Review reused retained execution evidence without rerunning suites. Scripted native turns, fixture compatibility and drawer guidance do not establish live model judgment, a real drawer repair, target-native qualification, an accepted migration, SC-005, SC-006 or F04. T030 and T031 remain open.

## R15. T030 explicit unaccepted retirement (2026-12-13)

Focused engineering PASS from `f5430a2fa49fda04df2d7021178beec1a07e9537`. Switching branches alone leaves the unresolved batch slot occupied. Under the canonical lock, `directed retire` binds the exact current ID, reason, authority, clean checkpoint, destination F0, original accepted value and prior operation/blocker before shutdown or switch. A request may outlive its process. Reconcile the owned stop without unconditional reattachment and verify current database and sidecar holders even after confirmed shutdown. Recovery admits only the original clean source or unchanged clean destination with source refs intact. The transaction completes the effect and records retired/done without charging HOLD time or writing acceptance. The first batch can lack an accepted row, so later init checks even omitted U0/F0 against frozen authority. The locked legacy rebuild preserves explicit rowids for latest-batch selection and checks foreign keys. Injected failure after drop rolled back.

The supplied `capture.py run` recorded the two original public controls failing on the missing command (before, exit 1) and passing unchanged (first-after, exit 0, test file SHA256 `79e14dfba3cffdde27cc7b0a0023008def3b7f16b09b58f322035bc5651802e7`). The retries and negatives groups exited 0. `python3 -m unittest -v tests.directed.test_retirement tests.directed.test_recovery.RecoveryTests.test_crash_after_cas_and_exact_old_or_third_ref` exited 0 with nine passes. `python3 -m unittest discover -s tests/directed -t . -v` exited 0 in 1608.475 seconds. Of 97 selected, 95 distinct methods passed, including eight new controls. The opt-in live probe and historical indistinguishable concurrent writer test skipped. No repeated counts. See `t030-safe-retirement.zip`, `runs/final-directed/output.log` SHA256 `55ced89b58fd809a70627d6c2e503b66c658f9bc4b6a1413ace80ab098a3af97` and per-run command, exit and source records.

Read-only discovery initially missed the checkout by prefix. The supplied collector with `--checkout /Users/do/git/forksync-opencode` found the historical HOLD and exact source inputs (both exits 0). A second database and sidecar holder was observed alongside the recorded PID. Reconcile before any separately authorized operation. No historical batch mutation or fresh quiescence claim. Disposable Git, local processes and scripted turns establish no live judgment, drawer fix or target qualification. Stop controller expansion pending independent review and the wanted direct-to-target use. T031, SC-005, SC-006 and F04 remain open.

### Independent adjudication of T030, 2026-12-13

T030 PASS for its focused engineering scope. The coordinator independently checked the supplied `t030-safe-retirement.zip` SHA256 `a9fd5ccc832dfc3de4411ca7f4904843a8365c8c717d2d08c5c2ce2dd5b3e158`, all 2,860 listed member checksums and ZIP CRC. The retained `final.diff` SHA256 `e1d95c3df5a30d21bc388f63143fed74e9a34fb5e4f4820b7f9652cceff63b94` applied to exact parent `f5430a2fa49fda04df2d7021178beec1a07e9537` and reproduced all 14 files of published `e39a18c4372f5c48f3b03a627ba35f5f04ea835c` byte for byte. Retained commands, raw logs, exits and per-run snapshots confirm the same two public before-controls fail on the missing command and pass unchanged afterward. Final discovery selected 97 methods: 95 distinct passes, including eight new retirement controls, and two explicit skips; exit 0. All seven changed production/test files at that gate match publication; only research and task records changed afterward. No test suite was rerun for this review.

Source and negative-assertion review found no blocking defect in exact-ID/reason binding, owned shutdown and current-holder reconciliation, same-intent recovery, clean source/destination checks, terminal refusal, accepted-pair preservation or the locked SQLite rowid/history-preserving migration and rollback. The opted-out live probe and historical indistinguishable concurrent-writer control remain skipped. Scripted turns and disposable-process controls establish neither live model judgment nor target-native qualification, drawer repair or a useful accepted migration.

The next-input collection supplies the selected 330 F0 and 335 target source files without omissions in that set. Its additional native profile holder is an observed operational blocker requiring fresh owner/quiescence reconciliation, not a reason to expand the controller. Stop controller development here. The next separately authorized slice is one substantial wanted new batch with endpoint equal to ultimate target `c617e0993708983edb469fef5508c0d023507d25`, preserving the exact U0/F0 pair, native authority, mandatory drawer repair, final candidate validation, independent ACCEPT and local CAS. Reuse sufficient F0 and controller evidence. Record hands-on work and actual consumption; do not count an assisted rescue or safe HOLD as SC-005. No historical batch operation occurred in this review. T031, SC-005, SC-006 and F04 remain open.

## R16. T031 OpenCode profile handoff (2026-12-13)

**Operational HOLD before retirement.** On ForkSync `5eaf1823adef01313ae1c93ab274589cd95b4246`, the verified r2 preparer exited 0. It retained U0, F0 and all three digest-checked references and prepared E=T `c617e0993708983edb469fef5508c0d023507d25`. Both holder observations matched the recorded runtime's launch evidence, start, executable and UID for PID 75263. Desktop 2.5.1's CLI (PID 32545, UID 501, started 19:16:11 CET) also held the database, WAL and SHM. The read-only ownership check raised `DIRECTED_DB_FOREIGN_HOLDER` (Python exit 1). No lifecycle mutation was attempted. Public status before and after was byte-identical. Batch `b-1dafc8474bb348139c09a155547684ef` remains held at `f1379ae5f2e0408f5560fdc3f6a8e4b80d1c3661`, destination at F0, accepted state absent.

The operator must release the Desktop server normally. Recheck current holders and launch identity before using the prepared retirement command. The public status explains the historical incomplete turn but identifying the separate profile conflict required macOS inspection. No human duration or usability verdict was supplied. No new turns, validation, rescue or promotion occurred. See `~/git/forksync-v02-live-inputs/t031-direct-to-target.zip` for the commands, observations and handoff.

SC-006 has supporting controls for uncapped progress, explicit budgets and reconciliation (R12), recipe identities and mismatch rejection (R13), multiple slices with one validation, evidence-only progress and failed-child retention (R14), and ambiguous retirement refusal and successor init with the original pair (R15, 95 passes and two skips). Equivalent coverage on the actual migrated recipe and the real lifecycle remain unobserved. Keep SC-006 open. T031 and SC-005 lack an independently accepted useful update. F04 remains separate and open.

### Continuation, 2026-12-14

**HOLD on native export, directed run exit 3.** ForkSync `d5cc1ae22da71e7b1070016f642cd186ba3b8838` matches the earlier documentation patch. The previous HOLD ZIP (`5e5b46cc23e691f6671c5859b2a857c822c25fdf9d47c46a3ef7006e8fe542de`) remains intact. The private 0600 configuration matched `9da93fd5d77411e45178b53e7a113772c5b4dcf74c57abd08e882dc3aeba0498`.

OpenCode Desktop 2.5.1 defaults to keeping its server running after quit. The GUI was absent, yet the registered 127.0.0.1 listener still held the profile. From the separate ChatGPT coordinator, the verified Desktop CLI's native `service stop` exited 0. Only the launch-verified historical runtime remained. The exclusive guard passed. Retirement exited 0 with six checkpoints and prior consumption retained, F0 unchanged and no accepted state. The empty-holder guard passed. Init exited 1 (partial) for `b-127047bbfb544e9894ed333a956618e3` at the original pair and E=T. This handoff required finding and stopping the background service separately. Human hands-on time and actual cost are unknown.

One IMPLEMENT turn used opencode-go/muse-ember-1.1-free, max, build. Run wall time was 5321.65 seconds. Successor consumption including initiation was 5342.77 active seconds and zero full profiles. No replay, coordinator repair, ACCEPT (plan) or promotion occurred. The terminal workspace records 101 paths against draft `e91cdfaf92687711e3a255f65e1ef7f80685c9c6`. The model reported readiness. The controller saved the report but the GET for `ses_9583bc2a7e384f27bde70a689e0ed267` export exceeded 2097152 bytes (controller.py 638–641, runtime/native.py 638). A read-only repeat confirmed the failure. The paginated messages ended idle. Effect `c7b56dabf5e24b11b6c58d64f4d18071` remains pending. Preserve the runtime and edits. The next action is to enable bounded evidence collection for this same session before same-batch recovery without redispatch.

The drawer closed before and after the tooltip edit. No decisive causal witness exists. Composer passed 52/52 after fixture changes. App components failed 1/419 and built E2E failed 34/834. CLI-RS parity and stability also failed. Inherited-red claims and exclusion changes remain unadjudicated. See `~/git/forksync-v02-live-inputs/t031-direct-to-target-continuation.zip` for the report, patch, selected diagnostics and exit evidence.

R12–R15 still support the correction controls. This run adds real retirement, fresh init with preserved pair and progress beyond the former wait limit. SC-006 remains open because the failed-child handoff stopped at export and equivalent final recipe coverage and readiness scheduling remain undemonstrated here. T031 and SC-005 remain open without an accepted update. F04 is separate. There is no accepted tip for a human trial.

### Native client boundary observation, 2026-12-14

**Read-only evidence, not recovery or acceptance.** Supplied `t031-native-client-boundary-9y64i2ut(1).zip`, SHA256 `6ee4c34394b88e87f8fa7581f9d0e3c0362389a64fa0e2fbecc23bc830759292`; ZIP CRC and both member checksums verified. `observations.json` SHA256 `9cfa467ca0039c1b4776b5cb60f84d4a68224c34285e76f24fae733e8d62fd50`. Observation time: 2026-12-14 09:39:35-36 UTC (10:39 CET). Controller HEAD `58cf5d834284f08e34f36b60508b5e65125145d6`; maintained checkout HEAD `e91cdfaf92687711e3a255f65e1ef7f80685c9c6`.

The retained runtime returned 12 authenticated GET/200 responses with bundled CA policy and no policy refusal. The selected journal projection stayed `hold/implement`, pending `sent=true`, with zero accepted rows. HEAD and the hashes of 101 attributed paths matched the terminal snapshot; the selected journal and workspace observations agreed before/after. The nonempty Git status was retained only as a digest, so this does not establish a clean checkout or prove the entire journal unchanged.

The collector could not read native service registration at its environment-selected path (`FileNotFoundError`); the resolved path itself was not recorded. This neither proves that no native service exists elsewhere nor establishes service attachment. Empty session/job/terminal observations are partial inventories: `drain_proven=false`, `production_acceptance=false`. No new model turns, native exports or lifecycle mutations occurred. The existing export blocker was not retested or cleared.

**Product finding.** The [causal retrospective](../../design-history/forksync-decision-retrospective-2026-12-11.md#shared-profile-exclusivity-displaced-user-work-2026-12-14) records why exclusive ownership of the selected user profile violates required coexistence. R3's exclusivity/standalone-only assumptions and R16's instruction to release Desktop are retained historical implementation/incident evidence, superseded as normal product prerequisites by corrected FR-006. This finding is additional to the pending export HOLD, not a claim that the missing service registration caused that HOLD. Preserve the existing effect/session and frozen authority; changing `max_response_bytes` in a resume config still raises `DIRECTED_CONFIG_DRIFT`. T031, SC-005, SC-006 and F04 remain open.

### Retained export and current inputs, 2026-12-14

**Read-only collection; controller HOLD remains.** The operator supplied `forksync-t031-inputs.zip`, SHA256 `ebbffad5e25f539694edf26f766ab9d2b133b8bda133d86f466534c026bb2669`. Collection ran at 14:56:48–49 UTC (15:56 CET). The coordinator verified ZIP CRC, the seven bundled frozen document/instruction hashes, and the six controller source hashes. Those source blobs match GitHub `45f3b4e28439df2011cf386b5ef51d1d644589b2`; the collector recorded that HEAD and an empty controller working-tree status. `summary.json` SHA256 is `d6fc307cd3d63dcac87c3d484c2bb5bd6e727a533f31303870b4fe4f555eb4f1`.

- **Preserved identities:** batch `b-127047bbfb544e9894ed333a956618e3` remains `hold/implement`, effect `c7b56dabf5e24b11b6c58d64f4d18071` remains pending and sent, and accepted rows remain zero. The selected logical controller state agreed before/after. HEAD and the retained draft remain `e91cdfaf92687711e3a255f65e1ef7f80685c9c6`; destination remains F0 `93af6051eaedbfd21e82d66cdc6004f1597d5c21`. All 101 retained terminal paths matched, with no mismatch; before/after Git and sampled content observations agreed. These are endpoint observations, not proof of continuous writer quiescence.
- **Frozen inputs:** authority remains `63e1b39dfe7e282c39ddbc375664d1d531c1aa67005597e7015e7c4871996e3e`; the private config matched `9da93fd5d77411e45178b53e7a113772c5b4dcf74c57abd08e882dc3aeba0498`. The original prompt/report and governing project documents/instructions were present and digest-checked. They were not rewritten to adopt these repository documentation clarifications.
- **Native boundary:** the collector bound the retained launch, executable hash, UID/process start, listener and authenticated `/api/info` to runtime PID 5222, port 54669, version `0.0.0-dev-202612111624`, bundled CA policy. Process identity agreed after collection. The recorded default registration path `/Users/do/.local/state/opencode/service.json` was absent. This is evidence about that path only, not absence of other user clients or proof of a supported shared-service lifecycle.
- **Actual API and export:** the running service supplied its API description and exact-session export over authenticated GET. The selected API projection, `native-api.json`, has SHA256 `bfc2bb7b4700eb2bba3a752319c1d68680ef4419319394b3acab2bb254d4c785`; the complete API response's canonical hash is `7b4153e01a73d5e4a2a8095e395503e78332f1609073f1ca6702608ad4d17f4a`. The collector recorded HTTP 200 and complete transport of **4,846,636 bytes**, export SHA256 `3a548bb0b460514f07aa3b488532dcc98c1a9fdd3d058ae279a477dfe0421bf9`. JSON parsed; session `ses_9583bc2a7e384f27bde70a689e0ed267`, prompt `msg_f2a90d81a24d4efc86e0a8c8e8a03493`, attempt and request hash matched. It contains 572 messages: 568 assistant, one user, one synthetic, one system and one idle. Message counts/idle do not establish turn completion or drain.
- **Local retention and limits:** the raw export remains only at `/Users/do/Downloads/forksync-t031-6SkunN/private/native-export.json`. The coordinator received its transport/structural observations, not raw session text or tool output. The diagnostic reader used a separate 64 MiB collection bound; the frozen controller bound remains 2,097,152 bytes. No controller receipt was imported, effect completed, checkpoint made, model prompt submitted, profile run or service lifecycle action performed.

**Continuation boundary.** Work continues in the existing Mac environment with access to `/Users/do/git/forksync-opencode`, controller state, retained native runtime and private config/evidence. Verify their current availability and identities before an action; the snapshot is dated evidence. Use the retained export and confirmed native contract to repair ingestion of the same pending turn without redispatch or silent authority changes. Confirm the native mechanism for required ordinary OpenCode coexistence rather than treating export recovery as its proof. Expose actual progress in the existing CLI/native path. Drawer causality, failed native lanes, recipe exclusions/equivalence, final native validation and independent ACCEPT remain open. T031, SC-005, SC-006 and separate F04 remain open.

### Selected runtime correction and execution map, 2026-12-14

**Decision, not implementation evidence.** The coordinator inspected the supplied current controller sources/API projection and the native source before preparing the executor task. Continue the same pending batch on the Mac after one coherent controller correction. Keep the existing owned native `serve --stdio` runtime and selected user profile; replace the mistaken profile-wide exclusivity premise with positive ownership of the runtime and its writers. This avoids a new attachment architecture and preserves the retained session. Live compatibility of the installed native pair/profile remains a required check, not an established fact.

**Native basis and limit.** At OpenCode source `93af6051eaedbfd21e82d66cdc6004f1597d5c21`, [standalone.ts](https://github.com/DmytroOrlov/opencode/blob/93af6051eaedbfd21e82d66cdc6004f1597d5c21/packages/cli/src/services/standalone.ts) starts a leased stdio server with its own HTTP password and extends the existing environment. [server-process.ts](https://github.com/DmytroOrlov/opencode/blob/93af6051eaedbfd21e82d66cdc6004f1597d5c21/packages/cli/src/server-process.ts) confines managed registration/incumbent handling to service mode. [persistent-pty/index.ts](https://github.com/DmytroOrlov/opencode/blob/93af6051eaedbfd21e82d66cdc6004f1597d5c21/packages/core/src/persistent-pty/index.ts) supplies a fresh UUID per server to the [daemon transport](https://github.com/DmytroOrlov/opencode/blob/93af6051eaedbfd21e82d66cdc6004f1597d5c21/packages/core/src/persistent-pty/daemon.ts), whose runtime directory, owner connection and handoff are specific to that server. A shared state root does not imply one shared PTY daemon. The live API projection confirms session export, session/descendant job filtering and location-scoped shell/output GET contracts. It does not establish the exact executable's source-build provenance or concurrent compatibility. Native connection helpers that can start/replace a service must not be treated as read-only probes.

**File-backed export.** `runtime/native.py:NativeHTTPClient._request` currently accumulates and bounds every response, including export. Keep ordinary response limits and frozen configuration; implement a dedicated evidence-file path with the existing authenticated literal-loopback connection, absolute request watchdog and truthful HTTP failures. Validate the native envelope and exact attribution with existing decoders/receipts. Preserve the inner native payload receipt semantics; the retained HTTP envelope has a different byte identity. Standard-library JSON decoding may still allocate the whole payload. Partial I/O, malformed content, attribution mismatch or unknown workspace change retains the pending effect. Read-only export GETs are allowed; recovery emits no new prompt POSTs.

**Narrow ownership across all call sites.** Correct `directed/native.py`, its controller gates and `gitsteps.return_checkout` consistently. Live writer gates require positive PID/start/UID/executable/listener and selected canonical database binding, owned session/inbox/job descendants, process-family and exact authenticated PTY reconciliation. The whole active inventory of the private owned server is in its boundary; unrelated user-service holders are not. Preserve the canonical checkout lock, one unresolved effect, protected inputs/refs and exact CAS. Unknown owned children/jobs, unverified helper state or unknown checkout writes still block dependent mutation. Stop only attributable ForkSync resources. Historical stop proof does not become invalid merely because a successor or user service now holds the database.

**Retained supervisor failure mechanism.** Source inspection of `directed/native.py:_supervise` identifies an additional path that has not been induced on the real retained process. The already-running Python supervisor retains old code after files are edited. With another profile holder, its old check can raise `DIRECTED_DB_FOREIGN_HOLDER`; cleanup can then terminate its runtime while `stopped.json` remains `unreconciled`, without successful-stop-only top-level PID/start/session fields. PID/return code may instead be nested under `cleanup`, and the true exit may be signal-driven. Before publishing `stop.json`, persist immutable exact launch/readiness/session identity, positive own-writer quiescence and successful exact-helper closure. Only this obsolete-guard outcome can use an append-only reconciliation binding that prior proof, original stop request, unchanged failure/cleanup receipt and observed disappearance of the same owned family/helper. Missing prior proof, PID reuse, a different failure or unknown child remains unresolved. Never infer pre-stop quiescence after death or overwrite the original receipt. Prove the old-supervisor/new-controller case in a controlled fixture before a real stop.

**Known findings must reach a new engineering turn.** The retained report declares `ready_for_acceptance` despite the still-open drawer, failed-lane and exclusion findings. `controller.finish_turn` stores `next_operation="shape"` in `attributable_delta`; `gitsteps.checkpoint` advances to it. Adding text only to a future invocation would therefore fail to schedule the required IMPLEMENT. Add optional `directed resume --engineering-context PATH`: retain/hash plain UTF-8 evidence under the existing lock, queue it while the pending effect is reconciled, preserve/checkpoint the old turn, then schedule IMPLEMENT at an effect-free boundary before new shape/validation. Keep the old report and frozen authority unchanged. Bind consumption atomically to the new prompt intent; pre-dispatch abandonment retains eligibility, while lost acknowledgement recovers the same invocation. Repeating the same batch-scoped digest, including after consumption, is idempotent. Never supersede another pending effect or undo an observed CAS; reject newly supplied context for accepted/retired batches. The note remains available to independent ACCEPT and cannot waive findings, exclusions or policy. This is one optional input in the existing loop, not a new mandatory stage or semantic classifier. The flag is not present in the reviewed implementation.

**Progress and decisive execution.** Use existing native/validation/export observation points to emit real activity and bounded waiting notices on stderr and a retained log; preserve JSON stdout and distinguish last native activity from poll time. No dashboard or repeated whole-history side poller. Focused controls must cover large export with zero redispatch, unrelated user work allowed versus own-writer drift refused, old-supervisor reconciliation and its missing-proof negatives, context restart/idempotence/pending-effect ordering, and progress with truthful exits. Reuse sufficient prior evidence, run one applicable directed regression, and perform one narrow live coexistence check with an attributable harmless unrelated session/job while preserving the user's service. Then resume the existing batch with the retained engineering findings through normal IMPLEMENT, focused checks/checkpoints, whole-update native validation, independent ACCEPT and authorized local CAS or an evidenced material HOLD. No real controller recovery, new model turn, coexistence test, profile execution or acceptance occurred in this coordinator source review. T031, SC-005, SC-006 and separate F04 remain open.
