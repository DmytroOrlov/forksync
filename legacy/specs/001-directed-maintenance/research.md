# Directed maintenance research and trial record

[Documentation index](../../docs/README.md) · [Operator guide](quickstart.md) · [Current scope](spec.md) · [Open work](tasks.md#long-run-recovery-slice-2026-12-19)

Historical implementation research at `bb9a35a33ad99617adbf589cffd92e6199f0e5aa`, subsequent targeted corrections and first-use observations. Prior decision text is provenance; the living design and active specification determine current requirements. The first-use amendment supersedes mandatory whole-turn cutoffs and permanently protected candidate recipe source while retaining exact immutable controller originals and mechanical guarantees.

## Trial index

Read each outcome against its own source, batch and evidence. The same
endpoint can have several attempts. Use the [whole-update measures](../../docs/v0.2-design.md#measuring-product-outcomes-on-real-migrations)
when comparing results. Dated commands and recovery decisions below refer
to the state observed at the time.

| OpenCode trial | Recorded outcome |
|---|---|
| [Later Scala trial to `7a892a11`, 27 December](../../docs/reviews/2026-12-27/03-evidence.md#same-target-two-supervised-scala-trials) | Explicit IMPLEMENT hold after 11 reservations with two paths still conflicted. Ten engineering checkpoints and one generated above the draft. No pending effect, full validation or delivery. [Qualification and controls](../../docs/scala-edit-boundary-2026-12-27.md#qualification-and-one-supervised-outcome). |
| [Scala delivery to `7a892a11`, 27 December](../../docs/scala-edit-boundary-2026-12-27.md#the-observed-scala-stop) | Generation and candidate plan checks succeeded. An existing-file overwrite stopped checkpoint admission on turn seven. Five files preserved, zero full validations, no delivery. Includes separate Python and Scala controls. |
| [Repeated pre-dispatch stop at `a258b4aceb`](../../docs/writer-admission-2026-12-22.md#recurrence-on-23-december-2026) | `b-acd15d02` held at +139.2 s. First IMPLEMENT unsent. The recorded peer was an archived OpenCode memory maintenance session. The new private launch policy in `1cbebdf` awaits native verification with maintenance due. |
| [First attempt at `e143468798`](../../docs/writer-admission-2026-12-22.md) | Batch `b-a47068d8` held after 18.054 seconds with its first prompt unsent. A [separate replay](../../docs/writer-admission-2026-12-22.md#reproduction-across-roles) exposed inconsistent writer admission on two revisions. The operator selected a fresh trial after correction. |
| [Accepted `9b31adad` update](#independent-review-of-the-accepted-9b31adad-update-2026-12-21) | Batch `b-90346009…` delivered `77c811b` in 49m06s with one green full profile and no post-approval intervention. Earlier attempts count toward the [whole update](#product-measurements-and-next-decisions). See [residual findings](#migration-code-quality-and-residual-findings). |
| [Earlier IMPLEMENT report at `9b31adad`](#9b31adad-implement-report-hold-2026-12-21) | A valid JSON object without a Markdown fence stopped review after checkpointing. Includes the three `resume` experiments and separate decision attribution controls. |
| [6,790 commits to `ac31884`](#ac31884-assisted-acceptance-2026-12-20) | Assisted final ACCEPT after the [finding ID](#ac31884-finding-id-hold-2026-12-19) and [stat-only](#ac31884-resumed-stat-only-hold-2026-12-19) HOLDs. Later product review found gaps. |
| [Modern target `43c6f6d`](#modern-target-trial-terminal-idle-with-running-job-2026-12-19) | The terminal session still had a running job. See [stop reconciliation](#modern-target-follow-up-stop-and-resume-2026-12-19). |
| [Sixteen commits to `0440877`](#sixteen-commit-product-baseline-trial-2026-12-18) | HOLD after two complete red profiles. |
| [Ten commits to `2a8604c`](#accepted-ten-commit-update-2026-12-18) | Independent acceptance in 47m03s after one green full profile. [An earlier attempt](#ten-commit-trial-outcome-2026-12-18) held on a different fork baseline. |
| [Earlier runtime and first-use work](#r16-t031-opencode-profile-handoff-2026-12-13) | Assisted delivery, interrupted work and [bounded recovery](#t031-bounded-implement-recovery-2026-12-16). |

### Engineering evidence by topic

- **Runtime findings** — [observation ownership and producer boundary](#runtime-observation-ownership-2026-12-22) and [public-path counterexamples](testing.md#runtime-citation-regression).
- **Initial architecture** — [native dispatch](#r1-native-dispatch-boundary-without-the-legacy-three-role-profile), [state](#r8-durable-state-compact-per-repository-sqlite--refs--immutable-files) and [branch topology](#r10-branch-topology-and-recurrence).
- **First use** — [resource limits](#r12-t027-directed-resource-semantics-2026-12-13), [recipe evolution](#r13-t028-project-native-recipe-evolution-2026-12-13), [readiness](#r14-t029-whole-update-readiness-and-evidence-handoff-2026-12-13), [retirement](#r15-t030-explicit-unaccepted-retirement-2026-12-13) and [operator admission](#first-update-verification-2026-12-17).
- **Long runs** — [disposable recovery tests](#directed-recovery-hardening-2026-12-19), [transport failure](#empty-terminal-transport-failure-after-repair-2026-12-21) and [remaining platform checks](plan.md#long-running-directed-recovery-slice-2026-12-19).
- **Decisions** — [qualification](#directed-decision-qualification-2026-12-21), [finality after 9ac31f2](#decision-finality-after-9ac31f2-2026-12-21), [review of 2087cca](#independent-review-of-2087cca-2026-12-21) and [follow-up fixes](#evidence-and-launch-recovery-after-2087cca-2026-12-21).
- **Product review** — [Git evidence for runtime changes](#git-evidence-for-runtime-changes-2026-12-20), [endpoint choice](#endpoint-choice-direct-is-supported-the-alternative-comparison-is-open), [full profile audit](#execution-order-and-independent-audit-of-the-single-full-profile) and [architecture follow-up](#controller-architecture-delivery-worked-simplification-remains-a-goal).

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


### T031 implementation and measurements, 2026-12-14

The RPC limit remains 2 MiB for this batch. The export GET streams into a private generation file under the same absolute watchdog. A short Content-Length, invalid envelope or mismatch with terminal session, attempt, request, assistant sequence, model, idle record or report leaves intent unresolved. Decoding and canonical receipt serialization still use memory proportional to the document. The original private 4,846,636-byte envelope matched the recorded prompt and report. Re-observation found all 101 changed paths and the exact terminal snapshot. These observations establish neither continuous quiescence nor acceptance.

The selected DB is shared storage. A holder of the DB, WAL or SHM has no implied ownership of the maintenance checkout. The live gate checks the owned PID, start, UID, executable, launch, listener and open database alongside owned active sessions, inboxes, approvals, descendant jobs and the OS family. An admitted helper still needs authenticated protocol-9 idle evidence. The retained supervisor may fail its obsolete holder check before recording normal top-level stop fields, then terminate its own process in finally. Publish a digest-bound pre-stop receipt only after owned quiescence and exact helper closure, then the request. Only the specific old failure with matching nested cleanup PID and exit, unchanged evidence and absent original groups can produce a separate immutable reconciliation. A synthetic supervisor exercised this failure with another DB holder, including refusal without proof or with changed sessions, PID presence or an unrelated error. Historical shutdown survives a live successor.

The installed Desktop 2.5.1 service was absent. Normal installed startup succeeded. The Desktop server and the pinned 0.0.0-dev-202612111624 stdio server held the same selected database with different authenticated endpoints and distinct PTY service locks. In two disposable repositories a real session-tagged shell command on Desktop grew from 8 to 16 to 32 to 36 bytes across owned launch, rejection of a live owned shell, reattachment after its exit and owned shutdown. Both commands and owned runtime and supervisor exited 0. Both test sessions were removed. The user service remained live. This measures native shell coexistence, without model inference or testing every background-job kind. The unrelated shell ran via the shell API. The descendant-job refusal also has controlled coverage.

Queued context uses the existing batch, receipt and prompt manifest. Pending sent intent carries the binding until completion atomically records it in history. A checkpoint precedes reassessment. A completed local CAS takes precedence. The same note remains available to independent review. Progress samples at most the newest message page and a bounded shell output fragment during waiting. Only timestamps, event labels, counts and sizes are displayed. The export receipt, validation and promotion gates remain independent of this display.

The macOS Python 3.15.3 gate `PYTHONPATH=src:. python3 -m unittest discover -s tests/directed -v` exited 0 in 1407.479 seconds. Of 99 methods, 97 passed and two were skipped (the opt-in native probe and the historical indistinguishable-writer scenario). This gate predates the narrow instruction-deletion correction below. The separate native HTTP method passed in isolation after its unrelated class setup refused a historical binary hash. A focused supervisor run crossed a fixture/source change and returned unreconciled. With consistent timeout fields in the synthetic clients, the stop and successor tests exited 0. The handoff retains the actual failed and corrected runs.

A final read-only preflight using the corrected transport matched the private envelope byte for byte. The first public resume exited 3 after durably recording the original native payload, observation, report and focused receipts without a new prompt. The observed `DIRECTED_PROTECTED_PATH` concerned only root `AGENTS.md`. U0 tracked it, F0 removed it, and the draft contained E's blob `66dd0879cd3526e7c96ad40d5a3d2539f7e5521f`. The retained implementation removed it. The existing config contract requires that exact absence. The original completed effect and incomplete controller turn remain immutable. Admission now recognizes only an unstaged deletion with missing content and no frozen root instructions. Resume rechecks matching completed intent, receipts, tools, Git state, terminal workspace, frozen inputs and writers before the existing checkpoint path. The unchanged candidate authority gate still forbids an addition.

Four affected public checks passed after the correction (73.548 seconds, exit 0). They covered the retained refusal and recovery including changed-work refusal, absent-root addition, other protected inputs and post-terminal writes. Only these affected controls needed repetition. Resuming the same note checkpointed the original 101 paths at `5755ed237445d8f5fb60ceab614001b64c2bf1fe` and dispatched distinct IMPLEMENT `b608274e2347477aa552710e0197d957` with zero full validations at dispatch. The active-seconds counter includes time since the prior charge while intent was pending, so it overstates hands-on model time.

Reassessment reported readiness without another source change. Shape produced `33e35994e127d361bacf99087adaf9dff6a9411c`, tree `b1f4466dfa38b8e8d5a1028664080e5ebd686e7b`, parent E. The first profile child exited 1 and the controller exited 3 with `DIRECTED_VALIDATION_WRITER_UNKNOWN`. The archive (SHA256 `c22b1d525fe1c52e7c9cbdb67a408e623e49b3a010eae25ac59e3de462dfc9fc`) recorded 55 commands. packages-core, packages-sdk and cli-rs-machines-deep exited 1. After app-e2e-inventory exited 0 the pinned recipe reported that a baseline exclusion selector no longer matched. app-e2e, app-service-worker and app-stability remained pending. None of this qualifies as a complete run or an inherited-red disposition.

The recipe checks selectors between a completed inventory and the first pending launch. Its operational stderr has paired start and exit events for all 55 records followed by that exact stop. Recheck the immutable trace, all source and recipe bindings, log coverage and digests, cleanup results, absent outer group, quiet runtime and unchanged workspace and Git identity. Only this pre-launch case may record separate cleanup evidence over the original incomplete receipt and return to IMPLEMENT. An unchanged tree cannot advance on that receipt. No test-output interpretation or exclusion change is authorized by this recovery.

Three focused validation controls exited 0 in 158.683 seconds. The controller reconciled the original incomplete effect and dispatched IMPLEMENT. Removing four stale baseline selectors changed the recipe and tree. Profile two on `16e4a15f7be38330ded7eef0aa0c6fd296f534fe` completed 60 commands, exit 1 (CLI-RS, E2E, stability). The first ACCEPT had malformed knowledge proposals. Resume reused that review and the same validation. Independent review `74e8b94a6b0a4ef4ba098ec6488a99e2` raised F1–F4 on drawer causality, E2E, stability and CLI-RS. IMPLEMENT checkpointed a drawer witness at `956d9e03a003f608559dc00e0d2fe1e1bdf621f5` then requested broader inherited-red permission after targeted T comparisons. The coordinator supplied an attributed second note citing existing repair authority and the required passing outcomes. No permission changed.

IMPLEMENT repaired platform keyboard fixtures and palette synchronization, TUI plugin persistence and toggle handling, changed the parity witness and removed 13 exclusions. Those material changes required profile three. On `16d786eb1e1681bfa8cedf62e92aff4f30f1ec18`, tree `caf8b5947395cfecd7706f915a5b725bf25510ad`, parent E, all 60 commands exited 0. Independent ACCEPT `759c1f6fc4d84f5cb832fbd4a49c14dd` closed all four findings on receipt `225bf6cf402e40cfb3a41a910acd0c59`. No inherited-red disposition was used. One review limitation remains. ACCEPT considered the retrying parity harness equivalent because it observes a status flip and described retries as locked-only. The loop actually polls for a flip and can press Enter up to 20 times without a lock check. A single dropped input could escape that witness. No additional post-acceptance edits were made.

Local CAS advanced forksync/maintenance from F0. Return checkout initially held because the prior supervisor recorded the obsolete holder error with nested and outer exit 143 (128 + SIGTERM), distinct from direct -15. The same controlled stop scenario with handled SIGTERM accepted 143 and refused 142 (exit 0, 7.063 seconds). Only this observed code was added under the existing exact guard and proof conditions. Resume without new context appended reconciliation, returned the clean checkout and exited 0. The user service remained alive. The journal shows accepted/done, one accepted row, no pending effect.

Eight model turns including the retained one used opencode-go/muse-ember-1.1-free max, build and plan. The profiles took 1168.13, 1697.15 and 1622.42 seconds. Charged active time ended at 71980.74 seconds including prior waiting. Human hands-on time and token costs are unknown. The accepted update required coordinator-assisted recovery and follow-up. This establishes a local delivery. It leaves unassisted SC-005, broader SC-006 evidence, recurring economics and F04 open.

### Coordinator review of delivered T031, 2026-12-14

**Publication and integrity.** The operator pushed ForkSync `fcd425275e4d630c64fab1b34b24972c564a9472`. All 26 changed published files match the supplied SHA256 manifest. `t031-runtime-correction-c409b1be04f8.zip`, SHA256 `5e6675bd787f0a69faaa7e077a5fc7c92b5a8607aee5678e9263bb96147af0b0`, passed CRC and all 17 listed member hashes. The patch hash is `0945edd022c855d74b114d830d2c07477cc11dd82fed12250d1a6786c4bace0e`. This verifies the published controller against the reviewed handoff; it does not imply remote publication of the maintained result.

**Supported delivery.** The structured before/after evidence consistently records the preserved original prompt, zero duplicate recovery dispatches, accepted/done with one accepted row and no pending effect, final commit `16d786eb1e1681bfa8cedf62e92aff4f30f1ec18`, tree `caf8b5947395cfecd7706f915a5b725bf25510ad`, and sole parent E=T `c617e0993708983edb469fef5508c0d023507d25`. The final validation projection has 60 unique commands, all actual exits 0 and cleanup complete; these are commands, not a count of individual tests. The final ACCEPT identity and candidate match. Raw native profile logs/archive, the full ACCEPT explanation and maintained candidate source are not in this handoff, so this is not an independent reread of every semantic closure. The supplied state records are dated observations, not fresh inspection of the Mac.

**Controller review and preserved checks.** Source and negative-test review found no additional blocker in file-backed export attribution, positive own-runtime checks, retained-supervisor reconciliation, exact frozen-absence AGENTS restoration or the narrow inventory-stop cleanup recovery. Unknown owned writers and incomplete validation remain ineligible; the original failed stop and incomplete profile receipts remain unchanged. `directed.log` contains 99 methods, 97 passed and two skipped, actual exit 0 against an earlier source state. Later restoration, inventory/validation and handled-SIGTERM corrections have their affected passing controls. Do not describe the 97-pass gate as a new full regression of final `fcd4252`. The installed-pair live shell witness shows unrelated output continuing across owned HOLD/recovery/shutdown with separate helpers; broader native job/inference compatibility remains outside that observation.

**Bounded F4 follow-up.** Preserve the recorded ACCEPT verdict and advanced ref, but reopen coordinator assessment of CLI-RS assertion equivalence. The handoff itself states that the accepted test can press Enter up to 20 times without verifying the lock while ACCEPT explained retries as locked-only. The original F0/target parity reader sends one Enter for a toggle; frozen validation authority records the related wrong on/off outcome and forbids retrying failures away. The stated explanation therefore does not establish equivalent detection of a dropped first input. This is an evidence/coverage HOLD for F4, not proof that production currently drops input, failure of all 60 commands, or authority to rewrite accepted history. Obtain the exact candidate parity test, relevant readiness/toggle fixture and owner, the original assertion, the F4/final ACCEPT passages and any existing one-press-after-readiness witness. Reuse sufficient existing evidence; no new full profile is justified at this collection step.

**Consumed-context repeat defect.** At `directed/controller.py:drive_batch`, the accepted-batch/observed-CAS rejection occurs before reading and deduplicating the context digest. Thus the exact same resume command can fail with `DIRECTED_ACCEPTED` before a pending `return_checkout` reaches normal recovery. The live handoff worked around this by dropping the flag; the final continuation test explicitly expects that refusal. This contradicts the planned idempotence of a retained receipt. The prepared correction distinguishes known receipt from new amendment, verifies the retained bytes and batch, and lets a repeated receipt reach the unchanged driver. New post-acceptance input remains forbidden. Source review and isolated admission checks cover accepted cleanup/done and observed CAS; public-fixture initialization in the coordinator sandbox was blocked by process-identity observation, so no Mac integration PASS is claimed. The prepared public tests exercise both interrupted return and lost acknowledgement after CAS without another prompt/profile or changed tip. This correction is not in `fcd4252`; it needs only the affected Mac controls.

**Next action and scope.** Apply the small context-repeat correction and collect the exact missing CLI-RS evidence from the existing Mac checkout/journal. Do not resume the already-done migration, reset/rewrite the accepted branch, edit frozen authority, create another batch, stop the user's service or repeat full native profiles for this follow-up. The three recorded profiles total 4487.71 seconds (about 74 minutes 48 seconds) and had distinct material premises. Charged time includes waiting; actual hands-on effort and recurring economics remain unknown. T031, unassisted SC-005, broader SC-006 and separate F04 remain open. `cpf` exit 127 affected clipboard delivery only; the original archive is valid.


### Bounded T031 follow-up review, 2026-12-15

**Verified follow-up input.** `t031-review-followup.zip`, SHA256 `6e28f9c91c27a65fee006fc279559cfebff86c8c0684cc082f98e65ee7991857`, passed ZIP CRC and all 529 hash-listed files (530 archive members including the manifest); the collector reports no errors. All 512 selected source files also match their recorded Git-source SHA256 provenance. The evidence includes the exact accepted CLI-RS/TUI source, F0/target counterparts, original F1–F4 report, final ACCEPT explanation and retained CLI-RS command logs. No new full native profile was run.

**Consumed-context correction: focused PASS and publication.** The applied four-file patch is byte-identical to the coordinator's prepared correction. Four public-path context/recovery tests passed on the Mac with Python 3.15, actual exit 0, `Ran 4 tests in 64.875s`; log SHA256 `48880e4060f47599d732f04e863cea95edf5623c23ba3976979153d9bf030e0d`. These cover accepted checkout return, observed CAS with lost acknowledgement, new context at promotion and large pending export followed by context. Repeated retained context finishes recovery without another dispatch/profile or changed tip; different post-acceptance content remains refused. This is sufficient for the affected correction; do not repeat it or describe it as a new full controller suite. The supplied Mac observation records the patch as local and unstaged. During this review GitHub main advanced from `89248eef9b42a12e2339bbb8e6f58844e5998a73` to operator-published `f2553ed1e0e51aa36b3f9951d71e21ef75cbff0e`. That commit has exactly the four correction files, and all four Git blob identities match the verified patch bytes. The affected controller defect is therefore corrected and published; the existing Mac test evidence applies without another run.

The maintained checkout remains clean on `refs/heads/forksync/maintenance` at `16d786eb1e1681bfa8cedf62e92aff4f30f1ec18`. The selected journal remains accepted/done with no pending effect and frozen authority `63e1b39dfe7e282c39ddbc375664d1d531c1aa67005597e7015e7c4871996e3e`; its before/after logical snapshot hash is unchanged (`01631043f860082fe79747a946c6b9bb39c74874543d86a3ab4931007e95ee8a`). These are retained Mac observations, not remote inspection of current runtime state.

**F4: confirmed coverage gap, not an observed dropped native input.** In accepted `packages/cli-rs/parity/machines/plugins.test.tsx`, `actManager` emits up to 20 Enter presses for one shared-machine toggle and stops on a status flip. It does not inspect the dialog lock. The ACCEPT statement that it re-presses only while locked is therefore unsupported. `DialogSelect.submit()` and `trigger()` themselves reject locked input before calling the dialog's toggle handler, so ordinary locked Enter cannot be assumed to enter the new `pendingToggle` branch. Do not turn that branch into an unverified production-failure claim.

An isolated deterministic execution of the actual extracted `actManager` body demonstrates the coverage difference: with the first toggle input dropped, the accepted driver passes after two presses; the prepared single-input driver fails after one. Both pass a normal single toggle. The prepared driver also rejects a cosmetic row change with no status flip, retaining the stronger accepted observation predicate. The F0/target row-inequality predicate accepts that cosmetic change and must not be restored. This source-boundary control uses synthetic input/frame observation and is not native OpenTUI validation. Its recorded JSON SHA256 is `71c459d1e3f9318a436134c6a934df060a2251c59a42b7c7ef3cc4093009f80d`.

**Selected correction and remaining gate.** Start with the one-file test correction: remove the press-until-flip retry loop, keep the exact on/off flip predicate and send one Enter per machine action. The prepared native controls open a fresh real app/manager first; one control checks a normal single input, the other swallows only its first toggle Enter and forwards any later key. The latter must reject the old retrying driver and pass only when the reader reports the lost input without retry. Reuse unchanged `plugins.json`, Rust reader, xfail sets and production behavior. If native execution demonstrates that the next action arrives before the previous action unlocks, synchronize that demonstrated completion boundary at its existing owner; do not preemptively add a queue, fixed delay or test-only production API. `active` may change before plugin cleanup finishes, while the dialog unlocks in `finally`, so observing the status flip alone is not assumed to prove readiness.

Apply and validate in an isolated checkout of the accepted commit. Run the new native controls against the old driver to retain the discriminating failure, then run the affected `parity:machines:deep` lane once on the final correction (the original 13 titles plus two controls). A concrete changed failure may justify focused follow-up; it does not justify repeating all 60 profile commands. Independent review must inspect the exact final patch, input-count assertions, native exits and any changed readiness boundary. F4 remains a bounded coordinator coverage HOLD until that evidence is available. The accepted batch, destination ref, frozen authority and recorded ACCEPT remain unchanged; this follow-up does not authorize a new batch, post-acceptance amendment, remote runtime publication or manual destination advancement. T031/unassisted SC-005, broader SC-006 and separate F04 retain their existing scope.

### T031 F4 native parity correction, 2026-12-15

The old reader passed the normal toggle but resolved after the control swallowed the first Enter (exit 1). The one-Enter reader with only the status check passed both controls but failed two deep tests, the manager keys paths and fault trials (13 passed, 2 failed, exit 1). A fresh double toggle passed. Tracing the shared sequence `open toggle toggle escape` reproduced the race. The off row appeared before unlock, and `DialogSelect.submit` ignored the second Enter while locked. The highlight returned with the row still off.

The test now sends one Enter and waits within the existing deadline for both a changed inactive marker and the selected `parity.life` row's highlight. `DialogSelect` paints that background only for an unlocked selection. The corrected trace passed 108 selected sequences with all 176 manager submits unlocked. Only `packages/cli-rs/parity/machines/plugins.test.tsx` changed in the final clone. The runtime, shared fixture, Rust reader, xfails and fault trials are unchanged.

With tracing removed, `bun run parity:machines:deep` passed the 13 retained titles and both controls on Bun 1.4.4 and OpenTUI 0.9.13 (15 passed, 0 failed, exit 0, 635.233 seconds). The evidence at `/Users/do/git/forksync-v02-live-inputs/t031-f4-one-input/evidence` includes the intermediate failures and final log SHA256 `ae7ad572013f3a7820c36c8375e097f85d88b01c9f2e360f172b0ed6aa65708d`. The final reader SHA256 is `12ea0cbeb52d2905b3d0efc753fab8dab804d52df80a1aa944172b67fb9409c1`. The local `candidate.patch` SHA256 is `3739568ba9d3e20be38f74e1d6705e7c1e3afbb5c6ec30ce39ea817b0e700122`.

Independent read-only review verified the exact patch, controls, readiness trace, exits and unchanged accepted state. This closes the F4 coverage HOLD for the local correction only. Maintenance still points to `16d786e` with its original reader and historical ACCEPT. The snapshots match, including authority and all 26 completed effects. No new migration or publication occurred. T031 remains open. This assisted correction cannot establish SC-005, and SC-006 and F04 remain separate.


### Coordinator acceptance of F4 evidence, 2026-12-15

The coordinator independently verified `t031-f4-one-input-e34ec81dc8d7.zip` (SHA256 `0b424aa843371a699145620d572c938e29277ee2bb5532a75d4a06537c2bbdd2`): CRC and all 21 selected file hashes match. All seven command logs and six referenced patch hashes match their records. Applying each patch separately to the retained accepted source reconstructs its recorded reader hash; the final reconstructed reader equals the archived source and Git blob `7438697a489e27e8ae599583a644a1faa1e32c16`. The published ForkSync documentation at `f01013fc62bbfc247e92d253927bc9f35aea4386` matches the supplied `docs.patch` exactly.

**F4 correction accepted on its verified local source.** Source review confirms the positive readiness relation: `DialogSelect` marks a row active only while it is selected and unlocked; an inactive row has transparent background, and the title is its direct TextRenderable child. The added readiness condition waits for completion of the preceding action while retaining one Enter and the real status flip. It is a fixture-specific observable, not a new production readiness API. The native negative control fails the old reader for the intended resolved-promise reason. The corrected trace contains 108 sequences and 176 unlocked submits; the uninstrumented final log contains all 13 retained titles plus both controls, 15 passed/0 failed/25 assertions, actual exit 0. The two original timeouts did not retain their individual paths; the later trace proves the reproduced mechanism without claiming to reconstruct both original paths. Independent source and evidence reviews found no remaining F4 blocker. No further validation run is needed to accept this exact correction.

**Integration remains distinct from verification.** The accepted maintenance ref is still `16d786e`, and the local patch has not been promoted or published as maintained code. The two current snapshots match, with accepted/done, no pending effects and unchanged authority. The source change affects only the parity reader/tests; it does not introduce a new production implementation. Preserve the accepted result and the reviewed patch.

For the next operator-selected wanted upstream update, carry the exact correction and its native evidence into the existing IMPLEMENT loop through `resume --engineering-context` after that new batch is initialized. Apply or adapt it on the admitted work branch, preserving the one-input, actual-transition and owner-readiness assertions. The existing final validation/ACCEPT/promotion path then includes it in the next result. Do not repeat the closed F4 work simply to manufacture a new PASS. The current terminal batch refuses new context; `verify_endpoint_interval` requires a strict upstream advance; recorded accepted-pair checks also reject silently replacing the maintenance baseline. Thus a manual destination edit or an artificial same-endpoint batch is not the integration path. This does not add a controller feature or a prerequisite experiment. A new endpoint remains an operator scope decision; none is selected by this review. SC-005 remains a question for the next real unassisted use, with SC-006 and F04 retaining their existing scope.

### T031 activation exposed previous Playwright results, 2026-12-15

The operator selected `978d8a81248b2697a2645fe486473c443de76be8` as E and T. The controller retained draft `5c7e79dcfac4477b27732a8c4f2ed6cd15ea1d6a` on that parent. Init exited 3 at `GIT_BRANCH_ACTIVATION_INCOMPLETE` with zero model turns and zero validation runs. The accepted pair remained `c617e09` and `16d786e`. Batch `b-7eb66f1756ea463a945047677eab67c6` has pending activation `ccf60abea962450383d1ced8f182aad5`. The first handoff only showed the checkpoint, which cannot identify which post-switch condition failed.

The follow-up `activation-978d8a812-fbc01de4.zip` (SHA256 `774b7748c0c324d86362d556415d5bbb88e51ebcfe40c34e6af44dca32aa4e60`) established the actual branch, work tip, retained tip, HEAD, tree, parent and maintenance tip. The index matched HEAD, tracked files matched the index and there was no operation marker. All 12 changes were untracked Playwright results (3,389,857 bytes). Eight were under `packages/app` and four under `packages/session-ui`. Neither the accepted fork, the draft nor E tracked these files. Each path matched a rule in the former package-level `.gitignore`. Both ignore files disappeared in the draft and E. An ignored file can therefore become visible after a successful switch without the switch writing it. An empty tracked diff does not establish a clean workspace.

A separate fixture reproduced stale stat metadata with empty porcelain status and a nonzero diff-files exit. The Mac showed the opposite combination. Refreshing the index cannot address these 12 untracked files. The draft's 137 conflict paths are independent engineering work for IMPLEMENT. They do not authorize discarding local outputs.

For this recovery, preserve only the observed files outside the checkout with exact metadata checks and a private manifest of hashes and identities obtained before moving them. The original handoff did not hash untracked contents. Reconcile interrupted moves against that manifest, refuse changed or additional work and require the controller's clean checkout and unchanged refs. Use public resume on the original pending activation with the reviewed F4 context. Keep the guards and ignore policy intact. Never infer permission to move arbitrary previously ignored files. No acceptance, automatic recovery, SC-005 or F04 claim follows from the activation evidence.

### T031 terminal turn and contradictory job evidence (2026-12-15)

The earlier Playwright obstruction was cleared and activation completed. The [large trial](plan.md#operator-trial-2026-12-15) stopped during the first IMPLEMENT. At 13:26:26 UTC, two reads and an unchanged journal snapshot confirmed one acknowledged pending prompt, no recorded terminal workspace or report, and zero full validations. The work tip was still draft `5c7e79d`, with 179 tracked paths changed relative to that draft and no untracked files. Maintenance remained at `16d786e`. The private observation archive has SHA256 `ae9e15e57ef1ad73e5b4782da4b42ed9780cfad8e50fd5ce245735dd00a874aa`.

The native transcript matched the attempt, request, session and model identity and ended in success. It contained 671 assistant messages and 746 tool events, including 486 completed shell calls. The matching command occurred once, at tool index 43. The session job inventory and persisted row still reported running. The row's last recorded update was 120,002 ms after creation. The exact shell lookup returned 404 twice. Both checks of the same verified native helper found 25 exited pipe records and zero PTY records. The writer guard still blocked. No exact process exit follows from a completed tool call, a missing shell record or an empty running list.

The combined assistant text also failed the first-turn result parser with `DIRECTED_RESULT_INCOMPLETE`. The cause within the report is unresolved. Compare the original report with the final message for diagnosis only. Preserve the original export and report. For a safely attributable incomplete IMPLEMENT, the existing controller can checkpoint the delta before exposing the deferred HOLD. Do not count a checkpoint as acceptance or dispatch the original prompt again.

Recheck the exact generation and owned processes under the lock before any operator-authorized cancellation. The [native handler](https://github.com/DmytroOrlov/opencode/blob/93af6051eaedbfd21e82d66cdc6004f1597d5c21/packages/server/src/handlers/job.ts) discards the return value of [job cancellation](https://github.com/DmytroOrlov/opencode/blob/93af6051eaedbfd21e82d66cdc6004f1597d5c21/packages/core/src/job.ts#L558). An absent live entry can leave the saved row running after HTTP 204. Require fresh job, session, process and workspace checks. Preserve conflicting evidence without retrying blindly or editing either database. No cancellation, checkpoint or retirement has been observed on the Mac yet.

Local Git confirmed that `2a8604c` is ten commits from the accepted upstream on the path to the large target. Seven of its 89 paths overlap the accepted fork delta. Path overlap does not predict the conflict count or justify changing frozen authority. Select the next interval only after resolving the held attempt.

### T031 recovery stopped before cancellation (2026-12-15)

At 13:49:51 UTC the local recovery helper saved a 2,687,976-byte binary patch against draft `5c7e79d` covering 179 tracked paths. All 137 draft conflict paths changed. Ninety were absent at their original locations and the other 47 contained no opening or closing conflict marker lines. The reviewed F4 test blob matched. These observations do not establish behavioral preservation. In particular, the missing paths require assessment against upstream moves and fork obligations.

The helper exited 2 before requesting cancellation or creating an implementation checkpoint. The original prompt remains pending. The exception at `runtime/session.py:968` was reproduced with the original helper and the real `NativeHTTPClient.messages` method. The helper forwarded configuration keys `max_message_pages` and `max_message_entries` as keyword arguments. The client expects `max_pages` and `max_entries`. The production controller already performs this translation in `directed/native.py`. A test double accepting arbitrary keywords hid the error.

The corrected local helper checks the previous patch digest before cancellation. With the actual Python client and simulated HTTP responses, a 687-message fixture crossed four pages, preserved the incomplete result and reached a retained checkpoint without a second prompt. A changed patch prevented cancellation. HTTP 204 with the job still listed prevented checkpointing and repeat cancellation. Live recovery and the cause of the original report rejection remain unverified.

### T031 checkpoint recovered (2026-12-15)

The recovery that began at 14:07:17 UTC preserved the same patch and workspace digests as the first backup. The targeted job cancellation returned HTTP 204. Subsequent observation found zero running jobs in scope, and the normal writer checks passed. The original command exit remains unknown. Do not count that command as a successful check.

The original prompt was reconciled once. The controller retained local checkpoint `891748a917546754c37c59e76dd0dfc5cf2ade56` (tree `0a30db997e56f7bdd09993dd74c69ade101fa2df`, parent `5c7e79d`). The private recovery ZIP has SHA256 `e2105a8e34f723c220b7f885032e25ad16ac6b5b17a6944e8ce61b4595a749ab`. The maintenance tip stayed at `16d786e`. The batch had one recorded turn, no pending effect, zero validations and a deferred `DIRECTED_RESULT_INCOMPLETE` HOLD before the next IMPLEMENT.

Both the combined report and the last assistant message alone had one JSON fence and failed the value or shape check. Restricting parsing to that final message would still fail. The archive does not identify a rejected field. Keep the original report and parser checks. The existing resume path supplies the checkpoint, prior report, history and result schema to the next turn.

A public CLI fixture exercised resume with the same engineering context and a malformed ready result after workspace edits. A new IMPLEMENT invocation in the same session saw the original report and checkpoint. Correcting the result without further edits reached one fixture validation, independent review and acceptance. A second invalid response held before validation with the checkpoint and destination unchanged. These fixtures used simulated native sessions. Real engineering readiness, validation and acceptance are still open.

### T031 repeated proposal error (2026-12-15)

The next observation (ZIP SHA256 `4579bbdee9b02cf2296c4c0ca85b3b3e2ce5fa8b7a5847a03ccd638f7b58408a`) retained a second IMPLEMENT checkpoint `3497c4cc35a912150a6e1fa5de78aacf51e07e40` on `891748a`. The F4 reader still matched the reviewed blob. Two incomplete turns, zero validations, no pending effect and maintenance at `16d786e` were recorded.

Both the pre-resume status and the new HOLD reported `expected fields '', optional 'keepers seams'`. In `directed/results.py` this identifies the outer shape check for `knowledge_proposals`. A non-object or an unexpected key can produce it. The archive omits the raw reports, so the exact values remain unknown. The generated example showed only `{}` and the diagnostic omitted the field name. Repeating the same instructions cost another turn without resolving the error.

The local correction explains the [existing format](contracts/operation-results.md) in both invocation footers and names the field on rejection. It leaves the frozen bodies, original reports, parser acceptance rules and promotion checks intact. Both the correction and the continuation are still awaiting live confirmation. This documentation change ships no controller code.

All 26 selected controller tests passed with simulated native sessions. In a separate zsh fixture, continuation after two malformed reports retained both turns and reached one validation and independent acceptance. A further malformed report held before validation. A changed controller source prevented dispatch. Repeating the launcher after the batch advanced sent no new request. These checks establish the recovery path only. The live candidate still needs engineering assessment, full validation and independent review.

### T031 tool output and Desktop work (2026-12-15)

Observation ZIP SHA256 `ea8b8592fb61d2167bb8a08928a40ab7030ae46afb6da269c03710a1e397dd53` confirms the local proposal correction. The first two reports had four and two unsupported keys respectively. The third IMPLEMENT consumed the correction, passed parsing and requested continuation with six obligations and no declared blockers. With no edit and eleven tool events, the controller held on `DIRECTED_NO_PROGRESS`. The checkpoint remains `3497c4c`, maintenance remains `16d786e`, and there are no pending effects or validation runs.

The selected [OpenCode message schema](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/schema/src/session-message.ts) places completed tool text in `state.content`. The [shell](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/core/src/tool/plugin/shell.ts) separates capture from an optional notice. ForkSync read only the older output fields and errors. This can discard a source read or leave a shell exit with no observation. Both cases reproduced in public CLI tests. The ZIP contains the focused receipt digest but omits the native payload. Compare the unchanged progress predicate on the original receipt and a private extraction from the correlated export before applying the local correction. Keep the recorded turn immutable. Counting calls, exit notices or model claims would admit empty repeats.

The fixture recovered source digests and shell output, retained unknown child exits, and reached one validation and separate ACCEPT. A notice alone or changed controller source prevented the launcher from dispatching. Of 29 controller tests, 28 passed. The wheel installation test stopped because the fixture used Python 3.12 and the project requires 3.15. The built archive independently matched all four instruction digests and the proposed reader. Live extraction and migration remain unconfirmed.

IMPLEMENT identified unfinished Rust Desktop work. At the selected endpoint [the transcript dispatcher](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/desktop/crates/opencode-kit/src/model/transcript.rs#L687) defaults to an unhandled event and [fallback_model](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/desktop/crates/session-view/src/pickers/mod.rs#L407) resolves a default choice. Check the candidate against the frozen behavior. The [Desktop toolchain](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/desktop/rust-toolchain.toml) pins Rust 1.99.1. The model reported missing Cargo and rustc. Check the terminal, controller launch path and native recipe separately. A missing executable on the controller's minimal PATH cannot establish machine-wide absence or justify a validation exclusion.

### T031 Rust prerequisite (2026-12-15)

The local comparison in observation ZIP SHA256 `4d6c651b6eb37fb19bd21bdb1e0965dc2630e889d8f9a3d064553ae497cb49c6` used the same correlated third-turn export. The original reader retained nine shell exits with zero captures and zero reads. The corrected reader retained nine captures and two read digests. The unchanged progress check switched from false to true. The original journal entry remains intact. The fourth IMPLEMENT consumed the new context, recorded two shell outputs and explicitly returned HOLD. The draft stays at `3497c4c`, maintenance at `16d786e`, with no pending effect and no validation run.

The shell and controller launch paths and the inspected standard locations supplied no Cargo, rustc or rustup. The checkout pins 1.99.1. The candidate recipe cites the previously absent toolchain and lack of install authority in its `NOT_RUN_TOOLCHAIN` entries. These entries cannot prove coverage for required behavior now owned by Rust. Repeating the same prompt cannot supply a compiler. Changing the operator shell PATH alone also misses the running service and the recipe's isolated environment.

The proposed operator action provisions the [pinned SDK](https://blog.rust-lang.org/2026/10/15/Rust-1.99.1/) in private batch storage outside both repositories. Use [separate Rust and Cargo homes](https://rust-lang.github.io/rustup/installation/) and the existing focused argv to check versions, compile and link a small executable, and read the locked Desktop workspace metadata. Exact native project checks remain due against the resulting source. Keep frozen instructions, configuration, approved coverage and the historical exclusions intact. Neither SDK presence nor workspace metadata establishes a successful build or an accepted update.

The launcher fixture used simulated macOS tools, Rust and OpenCode sessions with a disposable repository and real controller. A bad installer digest, incorrect compiler version, changed controller reader or link failure prevented dispatch. The fixture retained the link failure exit and reused the installation on a successful retry. At that point the actual Mac installation, Desktop compilation, migration and SC-005 remained unproven.

### T031 Desktop Escape (2026-12-15)

The operator supplied the Rust run archive (SHA256 `3a355771db27d56d6f19c42f07d9afc6e9a5c9d70098c9ccc18e20e39627086c`). Its six manifest entries matched their lengths, hashes and CRCs. The isolated 1.99.1 toolchain passed the focused recipe probes, including a linked executable and offline locked metadata for 64 workspace members. The operator separately installed Homebrew Rust 1.100.1. No global toolchain switch was needed.

One resume took 2,817.96 seconds, including preparation. Turns 5–27 completed and turn 28 returned HOLD with no new tool observations. All 24 manifests included the toolchain note, yet the early reports still described the compiler as unavailable. Delivery of context alone did not establish its use. Turn 25 credited Homebrew tooling with exposing real errors in the new Rust code including match coverage, borrowing and a misplaced trait method. Turn 27 reported locked check and Clippy on four affected crates with the pinned compiler. Its five recorded shell exits were zero. This export contains summaries and exit counts, insufficient to independently verify every command, source premise or behavior.

The retained checkpoint is `a6dd2fc` on the way to `978d8a8`. The reader blob still matches the reviewed F4 correction. The last report describes telemetry, fallback selection and persistence, TLS display and trust work as complete. Independent assessment remains due. The journal shows no pending effect, zero validation runs and no ACCEPT. The accepted maintenance tip is still `16d786e`.

**Avoid carrying the old failure mechanism across owners.** On F0 a tooltip could intercept Escape before the drawer. Dispatching focusin alone missed the fault. The new [Desktop](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/desktop/README.md) uses Rune. Its [narrow picker](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/desktop/crates/session-view/src/pickers/view.rs#L17) and [key dispatch](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/desktop/apps/desktop/src/shell/input/keys.rs#L130) precede the generic Escape fallback for an open picker. The [menu transitions](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/desktop/crates/session-view/src/pickers/menu.rs#L187) distinguish effort returning to the trigger from model returning to the composer. Check the actual candidate, including any surviving browser path and the fork's fallback chip.

Use the existing app observation interface under [Desktop instructions](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/desktop/AGENTS.md#L22). With a name and a code the pinned [script parser](https://github.com/anomalyco/rune/blob/7f79ff64b1c61a83908bd2aa3c9f1c1c55dfa117/crates/rune/src/tooling/script.rs#L398) generates a key press and release. [Event routing](https://github.com/anomalyco/rune/blob/7f79ff64b1c61a83908bd2aa3c9f1c1c55dfa117/crates/rune/src/tooling/events.rs#L202) enters [physical_key_input](https://github.com/anomalyco/rune/blob/7f79ff64b1c61a83908bd2aa3c9f1c1c55dfa117/crates/rune/src/runtime/input/physical.rs#L204). This can exercise the application keyboard path without driving the operator's window. It cannot certify OS delivery or browser event trust. The previous generic suggestion to run Cargo tests does not apply in this workspace.

Compare actual open state, one early Escape and a matched run omitting only Escape. Inspect the active layer, focus and remaining overlays. Verify nested behavior where reached and confirm the fallback hover target exists before crediting hover coverage. Missing controls, indistinguishable states or an unverified equivalent remain gaps. The proposed operator observation has yet to run on the Mac. No new exclusion, controller mode or change of acceptance authority follows from this investigation. This assisted run cannot establish SC-005.

### T031 first validation of aeaf4c5 (2026-12-15)

The operator supplied the Escape run archive (SHA256 `e9741c1bf759963fdbd5d1ade28c821dc69c461c9bb1189967b3fced96589f63`). All eleven manifest entries matched size, SHA256 and CRC. The run lasted 1,540 seconds. Initial Desktop build failed with exit 101 because the linker could not find `ghostty-vt`. The wrapper recorded zero scenes. IMPLEMENT turn 29 reported reusing a warm cache, adding optional fixture config and observing fallback and nested dismissal. One of its 27 recorded shell exits was 1. The export lacks the corresponding command and scene outputs. Preserve the distinction between an earlier failed attempt and later successful execution.

**Witness mismatch.** The F0 witness hovers the fallback chip, focuses the variant trigger and opens its drawer by keyboard. The new report describes opening fallback and returning focus to the prompt. Those are different paths. Check the narrow effort trigger, hover and no-hover, early single Escape, focus restoration, overlay cleanup and a matched no-Escape control. Retain sufficient nested evidence. A successful model-picker observation alone cannot close this obligation.

The new candidate is `aeaf4c564322b38858500ca8e7791a68c3821c84`, tree `8cd2b441df11006109b38f25ad30dfa09eb2bbac`, parent `978d8a81248b2697a2645fe486473c443de76be8`. The first validation took 1,036.59 seconds and exited 1. Of 41 commands, 39 reported success. CLI-RS machines deep reported 14 passes and one failure. The reviewed F4 reader still matches. Identify the actual failing case before attributing a regression. The final recorded command was client-generated, exit 1. The native archive digest is `c2b48e3d683546f5f8e848ee245ae9ac5bb943c29c99191c6513bb4b062cdd81`. The controller retained an incomplete receipt and stopped with `DIRECTED_VALIDATION_WRITER_UNKNOWN`. The accepted tip remains `16d786e`.

**Conditional recovery.** The endpoint's [client check](https://github.com/anomalyco/opencode/blob/978d8a81248b2697a2645fe486473c443de76be8/packages/client/package.json) runs generation before comparing tracked outputs. This can change the disposable validation copy and trigger the recipe's source guard after a command ended. The supplied summary omits the native HOLD reason, individual cleanup arrays and launch trace. Check the retained recipe, receipt and logs on the operator's Mac. Keep the effect pending on an unexplained start, ambiguous cleanup, identity drift or different stop. When cleanup is proved, record it separately and return to engineering. Retain the original red and incomplete receipt. An unchanged candidate cannot use it to enter review. Repair the underlying causes, keep the generated-source guard, verify focused checks and complete the applicable native profile on the repaired tree.

The proposed local controller correction extends the existing between-command check. Disposable repository controls exercised successful recovery, unmatched starts, wrong lane, overlap, cleanup error, corrupt log, live process group and unchanged candidate. These controls do not establish that the real run stopped at the predicted guard. The Mac result and independent acceptance remain outstanding.

### T031 findings and operator handoff (2026-12-16)

The December 15 operator archive (SHA256 `9ab0c2d5e880052e33bf0095d07072195d8492437b7098090434f9488e705be7`) passed CRC and all 14 manifest length and digest checks. All six files in [04bed3c](https://github.com/DmytroOrlov/forksync/commit/04bed3c69bec61be6f8a9a47c6dabaafbceea4a7) match the compared controller and test sources. Publication of the controller changes leaves the local maintenance destination unchanged.

The first native receipt stopped because client-generated changed tracked source in the disposable checkout. Its only pending lane was protocol-generated. Cleanup was separately reconciled for 41 commands. The original receipt remains incomplete. Turn 30 repaired generated outputs and synchronized viewer highlighting and observation. The reader diff retains one Enter and the dropped-input negative control. The new candidate `cbaf5925f3d4c0d8758ff7087ba3a34fb55cee85` has parent `978d8a8`. Its second profile completed 42 commands in 1,091 seconds with exit 1 and reconciled writers. Both generated checks and CLI-RS deep (15/15) passed. Forty commands succeeded.

Independent ACCEPT returned findings. F1 covers three client failures in contender acquisition, credential rotation and successor handling. F2 covers two TUI Home prepend failures in the shared frame wait. Earlier green runs do not determine whether test synchronization or product behavior is responsible. Preserve endpoint, recruitment, signal, pagination, mount-count and visible-frame assertions. For this target the scope permits no inherited red. Keep the earlier variant-focus question visible in review. The exported fallback and flyout observations do not independently show the narrow variant-trigger path. This is an evidence limitation separate from the two recorded findings.

The journal counted 32 turns, including one pending IMPLEMENT prompt, 31 recorded reports, two validation runs and 37,677 active seconds. The last invocation took 4,140 seconds. These are distinct measures. Hands-on minutes were not measured. The accepted pair remains `16d786e` on `c617e09`. The last reported HOLD was DIRECTED_WRITER_ACTIVE. In [ensure_quiet](https://github.com/DmytroOrlov/forksync/blob/04bed3c69bec61be6f8a9a47c6dabaafbceea4a7/src/forksync/directed/native.py#L156) the same message can follow an exhausted deadline before the jobs query or a positive job response. This snapshot proves neither current activity nor quiescence. Check live evidence before intervening. Preserve the intent and any changes. [Retirement](https://github.com/DmytroOrlov/forksync/blob/04bed3c69bec61be6f8a9a47c6dabaafbceea4a7/src/forksync/directed/controller.py#L136) rejects an unresolved prompt. Resume can run beyond recovery.

The assisted run has demonstrated the handoff from repair to validation to independent findings and back to engineering. It has not demonstrated unattended delivery. Requiring every supervised finding to be solved before ordinary first use would keep the coordinator in the loop. Prioritize a wanted operator-run update as soon as the current checkout can be safely released or returned after acceptance. Use existing commands and measure what the operator still has to do. See the [decision](plan.md#first-independent-cycle-2026-12-16).

### T031 prepared fork and runtime observation (2026-12-16)

**Prepared inputs.** The operator supplied Contract, Keepers, Seams and validation authority under `docs/fork/`. All four match the retained T031 input bytes. The validation guide records pre-feature commit `fd9d85672251febfe17bd90eb7c36d1c8fb74144` adding the recipe and guide on `9e65f32`. This is provenance, distinct from today's accepted pair. The supplied `script/n.py` supports focused native argv and the full committed-HEAD profile. Its SHA256 starts with `e574a832`, different from the accepted F0 recipe `267d9c3e`. Read the tracked version from the actual accepted commit. Never overwrite it with an illustrative archive. No new baseline run follows from this comparison.

**Repeat use gap.** [Init](https://github.com/DmytroOrlov/forksync/blob/8040911ecc66cc402ba0d289a82894e1647bc6bf/src/forksync/directed/controller.py#L38) already recovers the accepted pair. [Configuration](https://github.com/DmytroOrlov/forksync/blob/8040911ecc66cc402ba0d289a82894e1647bc6bf/src/forksync/directed/config.py#L181) still requires a matching qualification with explicit pair, endpoint, scope and receipt IDs. [Freeze](https://github.com/DmytroOrlov/forksync/blob/8040911ecc66cc402ba0d289a82894e1647bc6bf/src/forksync/directed/config.py#L261) reads tracked inputs and verifies exact reference archives. This trial used external preparation. Reuse existing facts on the normal path while keeping decisions about target, scope, exceptions and promotion with the operator.

**Why two profiles ran.** The incomplete run on `aeaf4c5` consumed 1,036.6 seconds. Turn 30 reported focused verification after regenerating CLI-RS outputs and changing viewer synchronization. It returned `ready_for_acceptance` with no remaining obligations. [The controller](https://github.com/DmytroOrlov/forksync/blob/8040911ecc66cc402ba0d289a82894e1647bc6bf/src/forksync/directed/controller.py#L854) therefore shaped a new final candidate and ran the same recipe on `cbaf592` for 1,091.0 seconds. The incomplete first result could never qualify the second tree. The trigger was reported whole-update readiness. No evidence establishes a separate architectural reason for an early full run. The report did not establish the outstanding variant-focus witness. Keep known obligations in focused work before declaring readiness. The two new independent findings appeared after that declaration. Do not schedule a further full run merely to diagnose them.

**Observation at 09:03:57 UTC.** The historical blocker was DIRECTED_WRITER_ACTIVE. One sample reached [reattach](https://github.com/DmytroOrlov/forksync/blob/8040911ecc66cc402ba0d289a82894e1647bc6bf/src/forksync/directed/native.py#L541) and returned DIRECTED_RUNTIME_UNRECONCILED. The helper retained only the outer code and exited before checking jobs. No current job, exit or quiet state was established. The acknowledged prompt remained pending, with three tracked path differences from checkpoint `cbaf592` and destination `16d786e`. Pending records controller uncertainty about an effect. It does not establish unfinished user work. Preserve the original prompt and changes. Distinguish a failed observation from a positive active-job result in operator status. No redispatch or release on this evidence.

The proposed interval is present locally with 2,829 insertions and 919 deletions. Overlap includes the lockfile, application translations, generated client types, Solid data, the model resolver and its test, and protocol OpenAPI. Seven common paths do not establish conflict count or permission to run. The large trial remains optional.

### T031 after the Mac restart (2026-12-16)

The operator confirmed a reboot. At 10:36:06 and 10:36:11 UTC the retained launch profile verified, the original process group was absent, the original process could not be verified and none of the pre-stop, stop or stopped records existed. Both samples failed at [reattach](https://github.com/DmytroOrlov/forksync/blob/13576457bafc5d7fcd117e373da2f2360b7cc357/src/forksync/directed/native.py#L544) with RUNTIME_PROCESS_UNVERIFIED. The old DIRECTED_WRITER_ACTIVE journal entry describes a previous observation. Neither sample queried jobs. The per-request bound was 30 seconds, the quiescence bound 120 seconds and the whole-turn limit unset. No two-hour wait applies here.

The [supervisor](https://github.com/DmytroOrlov/forksync/blob/13576457bafc5d7fcd117e373da2f2360b7cc357/src/forksync/directed/native.py#L314) starts in its own process session and can outlive the CLI. A reboot ends the old processes but can prevent the supervisor from writing shutdown evidence. With no stopped record, runtime_stopped returns false. Controller.connect then tries the old PID before it can reach the existing same-database reopen path. Waiting for that PID cannot recover the turn. The prompt was acknowledged and three tracked paths differed from the checkpoint. Neither terminal report nor terminal workspace had been recorded.

Recover the exact sent prompt only after establishing that the prior generation ended and checking current writer ownership. Preserve the pending work on ambiguity. No duplicate dispatch, invented successful shutdown or automatic next migration step. A missing PID alone cannot prove a reboot. The [existing recovery test](https://github.com/DmytroOrlov/forksync/blob/13576457bafc5d7fcd117e373da2f2360b7cc357/tests/directed/test_recovery.py#L510) covers a verified stop. The missing-stop case remains open.

Local Git confirmed the expected parent and tree of `fd9d856` and its two paths. The accepted recipe and all four tracked documents match the retained authority, and the F0 archive hash matches. Between the two candidate profiles eight paths changed, seven generated CLI-RS outputs and one parity test, with 395 insertions and 45 deletions.

### T031 bounded IMPLEMENT recovery (2026-12-16)

A disposable CLI run with an acknowledged edit, a terminated fixture process and no supervisor stop reproduced exit 3 with RUNTIME_PROCESS_UNVERIFIED and one dispatch. The bounded resume path now checks the selected prompt and its own checkpoint under the existing lock. Owner confirmation applies to this Mac after dispatch. Legacy launches have no saved boot UUID. The local kernel boot time, elapsed clock including sleep, ownership, file birth times, matching launch and readiness receipts, native acknowledgement and absent PID and group must agree. The current boot session and workspace digest travel with the nested launch intent. No shutdown receipt is synthesized.

Disposable controls covered a crash after successor readiness, a running child job, a crash before checkpoint, a repeat after success, incompatible scope, same boot, conflicting shutdown evidence, changed readiness and profile, missing terminal evidence, a subsequent edit and a protected path. A successful recovery kept one dispatch and added one checkpoint. A missing terminal preserved the original effect through bounded and ordinary resume with no wait or interrupt. The ownership premise in FR-007 still applies.

**Live result.** The retained process started December 15 at 11:15:35 UTC and the native acknowledgement was created at 22:26:35 UTC. This Mac booted December 16 at 08:45:48 UTC. Before recovery, status separated RUNTIME_PROCESS_UNVERIFIED from historical DIRECTED_WRITER_ACTIVE. The frozen identities and three unstaged paths matched across observations. There were no staged or untracked changes.

One bounded resume on December 16 returned exit 3, DIRECTED_TURN_INCOMPLETE. The same database and session yielded an exact terminal **failed**. Export matched, the report and 21 tool events were retained, and owned sessions, descendant jobs and writers reconciled. The effect completed with an incomplete IMPLEMENT result. No pending effect or operator interrupt remained. The single retained checkpoint `309b440ee137149b388187cae343a37dcc24f0fa` has parent `cbaf5925f3d4c0d8758ff7087ba3a34fb55cee85`. The two client service tests and TUI session-home test matched their three pre-recovery SHA256 values. The checkout was clean. The private runtime verified and was quiet after recovery. User OpenCode was left alone.

Dispatches stayed at 32, recorded turns rose from 31 to 32, and validation runs stayed at two. The existing cumulative active-time counter rose from 37,677.1 to 86,461.2 seconds because it charges elapsed pending time across downtime. The bounded invocation itself logged 9.3 seconds to HOLD. No additional shape, validation, review or promotion ran. F1 and F2 remain open and the accepted fork remains `16d786e`. Further engineering requires a separate decision.

The recovery module ran 23 tests (one pre-existing skip), adjacent controls ran 13 and the final focused run covered seven including the added protected-path case. Each command exited 0. These runs overlap.

### T031 foreground control (2026-12-16)

The operator needs to see whether maintenance is still consuming laptop resources and stop it immediately from the running terminal. The earlier impression of a two-hour hang and the invisible lifetime of the private runtime both matter. Report elapsed time for the current invocation separately from the historical counter that included downtime.

At [6735cb7](https://github.com/DmytroOrlov/forksync/commit/6735cb7cbc484bc3375c45f8cdba90c81a791f49), SIGINT and directed interrupt (SIGUSR1) set a consumable flag. The native wait loop can interrupt a session. Its acknowledgement cannot establish shell or descendant exit. The [December 15 job observation](#t031-checkpoint-recovered-2026-12-15) showed the value of rechecking native jobs and owned processes. Validation has its own child and cleanup path. The terminal must distinguish a stop request, verified release and uncertain or surviving work. Closing the controlling CLI alone does not stop a detached supervisor. Avoid process-name kills or stopping the user's OpenCode service.

Two isolated controls using the pushed controller found actionable failures. Raising either signal during the final gate still called a simulated destination CAS once. No real ref was mutated. In ensure_quiet an expired deadline before running_jobs produced the positive running-job message with zero inventory calls. Preserve the stop up to new effect boundaries, including immediately before a fresh destination update. Reconcile a completed update. Distinguish unknown inventory from observed activity. These checks do not establish end-to-end terminal behavior on macOS.

### T031 disposable foreground verification (2026-12-16)

**Scope.** Clean main already pointed to documentation commit `3fba033` over reviewed code `6735cb7`. No fetch or branch change. Read only the approved recipe blob at `16d786e` in the maintained repository. Its SHA256 matched `267d9c3e6673fc4245528688c11ced0a49f194fda2fec926a5d5738302c00c85`. The recipe gives independent command groups two five-second cleanup windows and can also own a server. ForkSync allows 25 seconds for those paths and archive capture before outer escalation. No live recipe, service, model, batch or user session participated.

**Foreground.** Run and resume now display batch, phase and Ctrl+C immediately after batch selection. A display thread acknowledges a persistent stop flag during slow I/O. Only the lock owner observes or changes effects. Native timestamps stay distinct from polling and elapsed invocation time. Redirected stalled samples kept the same old timestamp, printed waiting, omitted private content and retained a private progress log. A terminal message can precede job exit. The controller waits for positive activity to drain within the quiescence budget and accepts a stop during that wait. A persistent row gives HOLD.

**Observed results.** Disposable Git repositories, SQLite journals and real local processes exercised the public CLI with ScriptedNative. Times are individual monotonic observations, not latency guarantees.

| Control | Result |
|---|---|
| Isolated controlling PTY, one Ctrl+C during a 0.9 second read | First run acknowledged in 0.026 s and reaped the private fixture process in 1.018 s. Later run measured 0.078 s and 1.095 s. The child exited 0 and the unrelated process was still alive before teardown. One JSON result, exit 3. One dispatch and one session interrupt. The original edit and nonterminal prompt survived. |
| Verified directed interrupt during independent validation | Signal command exited 0. From command launch to lane reap took 0.591 s initially and 0.589 s later. The recipe terminated its separate session leader (−15), reaped it and exited 130. The group was absent. No native archive proved all cleanup, so release remained unknown and validation pending on exit 3. Resume also held without another launch. Interrupt after controller exit returned 3. |
| Session and descendant job | Changed session prevented either POST. Changed job owner prevented cancellation. Missing queries gave unknown. A persistent running row after 204 or a lost reply blocked checkpoint and promotion, including on resume. A repeated signal did not repeat the request. A drained control preserved the edit in a checkpoint and closed the fixture runtime. |
| Restart and promotion | Verified shutdown and confirmed reboot remained separate. Missing terminal evidence allowed only bounded reads of the same prompt. Active writer, checkpoint crash, lost acknowledgement and completed CAS controls preserved effects. Stops at gate and durable intent made zero destination writes before exit. A performed update was recorded once. Each authorized continuation reached exit 0 with one total destination CAS, one ACCEPT dispatch and one validation. Stopping at validation intent launched nothing. Normal conflicted and subsequent batches also passed. |

**Test accounting.** Used `PYTHONPATH=src:. python3.15 -B -m unittest`. Counts overlap across commands. The 24 recovery tests exited 1 with one existing skip for an indistinguishable unauthorized concurrent writer and two failures in the same ACCEPT-edit test. The generic stop obscured DIRECTED_REVIEW_EDITED. Giving the recorded failure precedence and retaining attributable checkpoint cleanup fixed both subcases. The four focused recovery and waiting checks exited 0. Seventeen adjacent resource, local supervisor, shared database, PTY, validation, promotion and end-to-end tests exited 1 with one error. The supervisor fixture's SimpleNamespace lacked check_stop. Using the actual Controller fixed it and the two-test supervisor and lane run exited 0.

The initial four foreground tests and the later seven-test foreground run exited 0. The two-test stall and read-only status command exited 1. The stall control passed. The word “private” in generic next-action text collided with the status privacy sentinel. The action now names the relevant job inventory or lane evidence. The unchanged privacy assertion passed on focused rerun (exit 0). The two terminal-job and shared-profile checks exited 0. Across these commands 50 distinct test methods passed after corrections and one was skipped. Git diff whitespace check exited 0.

**Limit.** The process exits and PTY input were real. The HTTP inventory, controller session and cancellation responses were simulated. This does not qualify installed OpenCode cancellation, prove total OS containment or establish real project lane release. An unverified writer still blocks changes. Leave the supervised HOLD, checkpoint `309b440`, F1/F2 and accepted `16d786e` untouched. Independent delivery and repeat use remain open.

### T031 repeat maintenance (2026-12-16)

A retired experiment can be the last journal row while an earlier acceptance still owns the current fork and its complete validation. Using the latest configuration would reuse an obsolete endpoint or an unrelated scope. Select the accepted batch by ID, verify the completed effect and archive against that delivery and require new operator scope. The standard external-input rule excludes paths under the checkout, including retained archives in .git. Keep that rule for external JSON. Only the controller's exact verified internal archive may bypass the external-path check. Continue to verify content digests and freeze a private copy.

Disposable public-path controls used real Git and SQLite, scripted OpenCode and simulated macOS process identity and writer checks on Linux. Cases included a single target invocation, retirement followed by lost acknowledgement and exact resume, corrupt evidence, changed runtime inputs and Ctrl+C before validation. The first corruption assertion read the wrong result field. The focused rerun verified DIRECTED_EVIDENCE_CHANGED in diagnostics. No live maintenance effect was issued. T031 and SC-005 still need real operator evidence.

### First update verification (2026-12-17)

**Decision before operator use.** Proceed with the [ten-commit trial](quickstart.md#opencode-ten-commit-trial). The [actual Mac attempt](#operator-admission-failure-2026-12-17) below supersedes the checkout and settings assumptions. The first-use implementation is [483ee85](https://github.com/DmytroOrlov/forksync/commit/483ee851b2eb6f371e05f41e9bb69c57d62bd71c). The [repair](https://github.com/DmytroOrlov/forksync/compare/483ee851b2eb6f371e05f41e9bb69c57d62bd71c...5e5b3a8229fb8a5204a21307dfb2252e61590081) is `5e5b3a8`. The [coordinator retrospective](../../design-history/forksync-decision-retrospective-2026-12-11.md#the-coordinator-became-a-first-run-dependency-2026-12-17) records the failed handoff that preceded both.

**Real source, read-only checks.** GitHub [compared the two tips](https://github.com/DmytroOrlov/opencode/compare/cff22b357b78121d994a355a0809b5ac9a731cbf...2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491) with merge base `c617e09`. The fork has five commits. Upstream has ten commits, 89 changed files, 2,829 insertions and 919 deletions. The [fork](https://github.com/DmytroOrlov/opencode/tree/cff22b357b78121d994a355a0809b5ac9a731cbf/docs/fork) contains the four tracked knowledge and validation documents. The constitution and native recipe are present. The [CLI-RS reader](https://github.com/DmytroOrlov/opencode/blob/cff22b357b78121d994a355a0809b5ac9a731cbf/packages/cli-rs/parity/machines/plugins.test.tsx) is blob `7438697a489e27e8ae599583a644a1faa1e32c16`. The one-input correction is present. Preserve it and its negative controls. The earlier instruction to apply the correction concerned the older fork.

**Independent review.** Rechecked the five previously reproduced failures against the pushed repair. Real Git, SQLite and subprocesses ran in disposable Linux repositories under Python 3.13.5 with Linux process observation in place of the macOS APIs. The native client and project recipe were scripted. All 16 first-run cases, five repeat cases and the slow-read foreground control passed across the targeted runs. The live-status child initially lost the adapter when it replaced `PYTHONPATH`. That case passed after loading the adapter in the test interpreter's environment. No product file was patched for these runs.

| Finding at `483ee85` | Observed at `5e5b3a8` |
|---|---|
| Runtime file changed between plan and freeze | Changing the file after measurement caused `DIRECTED_FREEZE_FAILED` before batch creation, ref movement or model work. |
| Measurement looked abandoned while live. Ctrl+C blocked target recovery and explicit init could change refs. | Live status reported activity. Ordinary init and unapproved replay held with unchanged refs. Recovery after a stopped attempt without a ZIP and replacement with verified evidence worked. Unknown writer tests held. See the remaining case below. |
| Repeat dropped explicit choices | Conflicting destination, base and alternate evidence were refused. A named mandatory repair reached the frozen scope. |
| A hex-named ref redirected the request | A matching object prefix selected the intended commit. Ref-only names were refused. |
| An authorized replacement caused spurious settings drift | The next update used the amended ACCEPT model. An additional run with a later retired experiment also selected the earlier acceptance and effective binding. |

**Independent trial shape.** A separate disposable fork with five local commits and ten upstream commits used `dev-next-clean`, the public interactive CLI and `forksync/first-10`. A second checkout supplied settings from an older journal on HOLD without a `local_state` table. Its database digest and refs stayed unchanged. The trial reached `accepted/done` with one IMPLEMENT and one ACCEPT, zero open findings, no pending effect and a clean destination. The validated commit had the requested sole parent. The source branch and both sides' selected file contents were preserved. This verifies the shape of the trial with synthetic commits. It does not establish OpenCode compatibility.

**Remaining recovery case.** The [native recipe](https://github.com/DmytroOrlov/opencode/blob/cff22b357b78121d994a355a0809b5ac9a731cbf/script/n.py#L877-L896) can emit an incomplete ZIP on interruption. A disposable recipe that wrote such an archive after SIGINT reached `stopped_incomplete` with `recoverable=true`. [Receipt reuse](https://github.com/DmytroOrlov/forksync/blob/5e5b3a8229fb8a5204a21307dfb2252e61590081/src/forksync/directed/first_run.py#L839-L874) validated that archive before considering the fresh-attempt flag. `--recover-measurement` returned `DIRECTED_EVIDENCE_INVALID`. No refs moved and no model ran. A separately measured, complete archive for the same clean F0 supplied with `--f0-evidence` reached acceptance. This is a fail-closed recovery limitation. Count the fallback as manual work. Preserve the original attempt and never bypass unknown release.

**Reported separately by the implementation agent.** The Mac directed suite reported 138 passes, two existing skips and one slow-read PTY timeout out of 141. The agent reported the same timeout on the earlier baseline and verified an installed wheel in a temporary environment. A passing Linux PTY control does not resolve the Mac result. The operator's actual checkout, executable, authentication, native F0 and final profiles, independent review, interruption behavior and local delivery still need real evidence. No live run, acceptance, resource savings or closure of SC-005, SC-006 or F04 is inferred.

### Operator admission failure (2026-12-17)

**Observed on the Mac.** Python 3.15.3 was available. Homebrew rejected the system editable install with `externally-managed-environment`. Installation succeeded in `~/git/forksync/.venv`. The operator removed the old maintenance directory and reused its path for a `git clone --no-hardlinks` from the development checkout. An upstream fetch advanced `upstream/dev` from `c617e09` to `dacbfbc`. The target appears in the supplied history. Check the object in the repository doing the work.

The operator ran `directed run --target 2a8604c` in `~/git/opencode` on `dev-next-clean` with the replacement clone as `--settings-source` and `forksync/first-10` as destination. The [Git check](https://github.com/DmytroOrlov/forksync/blob/5e5b3a8229fb8a5204a21307dfb2252e61590081/src/forksync/git_engine.py#L651-L679) stopped on repository-local `core.hookspath`. This attempt never reached settings selection, approval, F0 measurement, branch creation or model dispatch. No recovery flag applies to this refusal.

**Second obstacle inferred from the clone and reproduced separately.** An ordinary clone has a new local Git configuration. It does not copy `.git/forksync-directed/state.db`. The [settings reader](https://github.com/DmytroOrlov/forksync/blob/5e5b3a8229fb8a5204a21307dfb2252e61590081/src/forksync/directed/settings.py) requires actual retained settings or a usable batch for directory import. The earlier [checkpoint and findings](#t031-bounded-implement-recovery-2026-12-16) are historical. Directory replacement was neither retirement nor a verified transfer. Preserve any available backup separately. No assumption about recoverability is justified.

**Independent reproduction and retry.** On Linux with Python 3.13, real Git, SQLite and subprocesses, a simulated OpenCode client, fixture recipe and Linux process observation, the original command returned `GIT_UNSUPPORTED_CONFIG`. A local clone lacked that setting. Its own path as source returned `DIRECTED_SETTINGS_INVALID`. Omitting the source and giving no answer returned `DIRECTED_SETTINGS_REQUIRED`. A mismatched executable digest stopped before work. With the proposed settings structure and fixture executable, profile and paths, both zsh and bash reached the expected plan. Declining started no work. The shell exercise covered a missing target fetched by full ID from the local repository and a target already present.

A separate confirmed run with five fork commits, ten upstream commits and the fixture recipe environment reached `accepted/done` with one IMPLEMENT and one independent ACCEPT. Validation matched the delivered commit. The target was its sole parent, the source branch stayed at F0, the destination was clean and the development repository's refs and local configuration stayed unchanged.

**Result.** The human first-use attempt failed. The coordinator proposed a separate settings file, which the operator rejected as a repeat of the same dependency. That handoff is withdrawn. The [retrospective](../../design-history/forksync-decision-retrospective-2026-12-11.md#the-operator-could-not-reach-the-plan-2026-12-17) records why. The five controller repairs stand. T031, SC-005 and SC-006 remain open.

### First use patch verification (2026-12-17)

**Separate delivery.** The operator requested documentation only on main. The proposed `forksync-first-use.patch` applies to the source at `c0bd6be`, unchanged from `5e5b3a8`. SHA256 `58a3fa83986b39c57a25aedd36b9fb4455fc062c4ac7d771971708f0e735fa45`. Checked application on clean copies of all seven affected files and compared their resulting contents byte for byte with the tested files. The separate patch was subsequently integrated by the operator at `6f447870fa2d6577991f6fcb92339f7e20e6a818`.

**Changed behavior in the patch.** The first interactive target run can select an installed OpenCode executable and model, derive the existing profile and propose defaults. It needs no previous journal, external settings document or launcher. It checks the [known independent executable](../../docs/v0.2-experiment/coordination.md#native-validation-onboarding-and-first-use-boundary-2026-12-12) against its recorded digest before running it. An alternative requires interactive selection. The operator reviews the exact configuration in the plan. The existing controller retains settings only upon confirmation. The Git guard still refuses local hooks and recommends a separate clean clone. The empty status hint includes the target command.

**Tests of the new route.** Real terminal input through a PTY in zsh and bash exercised the [documented command](quickstart.md#first-use-without-a-settings-file) on disposable repositories with a fixture executable on PATH. Both reached the plan without a settings file. Refusal started no work. The scenarios covered target retrieval from the local source and an already present target. A separate five-fork and ten-upstream exercise completed with one IMPLEMENT and one ACCEPT, matching validation, a clean local destination with the target as sole parent, and unchanged source refs and configuration. A new regression case also exercised the pinned suggestion, confirmation, retention and repeat use. Controls refused implicit `--yes` setup, a changed binary at the pinned path, an executable inside the checkout and an absent database. No database was created for the operator.

**Test limits.** The first-run, repeat and end-to-end suites ran on Linux with Python 3.13, Linux process observation, synthetic model sessions and fixture recipes. All 27 behavioral tests passed. The remaining wheel test failed because the test interpreter had no pip. A separate offline build and pip target installation for Python 3.15 succeeded. The installed sources and four instruction hashes matched and the command help loaded under 3.13. This does not establish execution under 3.15. The real Mac profile, executable, authentication, actual validation, model work and delivery remain unverified. Count installation recovery, the withdrawn handoff and applying a separate patch as assistance when measuring independent use.

### Normal OpenCode runtime selection (2026-12-17)

**Operator observation.** The first-use prompt on the integrated patch proposed the pinned experimental executable under `~/git/forksync-v02-live-inputs`. The operator wanted the usual native build in `~/git/opencode`. The experiment was useful evidence but its path and hash did not belong in first-use defaults. The operator also explicitly authorized publishing this correction to main.

**Correction.** The selection reads the maintained clone's local origin. For an absolute local origin it checks the native build at `packages/cli/dist/cli-<platform>-<arch>/bin/opencode`, matching the [selected OpenCode build script](https://github.com/DmytroOrlov/opencode/blob/cff22b357b78121d994a355a0809b5ac9a731cbf/packages/cli/script/build.ts). For the operator's clone this is a build in the separate original development checkout. Fall back to the resolved installed command on PATH. Neither path may select a file in the maintained checkout. If no candidate exists, the operator selects a trusted executable explicitly. There is no special executable or SHA from the experiment. Preserve existing executable hashing, version checks, confirmation, retention and drift refusal. Existing confirmed settings are not rewritten by discovery.

**Verification.** The first-run and repeat suites ran 24 behavioral cases using the same disposable Git, SQLite, Linux/Python 3.13 process observation and synthetic native sessions as above. Twenty-three passed in the suite. The remaining case initially mocked the shared command lookup for Git too. After correcting that test harness it passed on a focused rerun. The fresh-clone scenario exercised a local source build, an obsolete executable at the experimental path and a competing PATH executable. It selected the source build, declined safely, accepted and reused settings on the next target. The additional fallback control resolved a symlink, ignored a candidate inside the maintained checkout and returned no suggestion when both sources were absent. No live Mac run is claimed.

### Cancellation at an unanswered first-use prompt (2026-12-17)

**Operator observation.** The earlier invocation displayed the experimental executable default on the new maintenance clone. The operator pressed Ctrl+C repeatedly without returning to the shell. The latest published default-discovery correction at `0aae342` did not yet address cancellation. Neither the input log nor the previous Git refusal demonstrates a started measurement or model turn. At an old process still waiting on an empty input line, Ctrl+D lets the read return and selection fail. Pulling the correction only changes the next invocation.

**Cause and correction.** The controller's run-wide SIGINT and SIGUSR1 handlers intentionally record stop intent rather than raising an exception through an in-flight effect. The newly introduced admission prompts used a blocking stdin.readline() under that handler. Python retries interrupted I/O if the handler returns normally. The stop flag was checked only after the read, so an unanswered prompt could hold the repository lock indefinitely. Scope immediate typed cancellation to the blocking pre-approval read. Restore the prior handlers in a finally block and check pending stop intent before approval, including on the repeat path. The existing effect reconciliation and active-work stop behavior stay in place. Return `DIRECTED_INTERRUPTED`, exit 3, with an action to rerun the target.

**Verification.** A real controlling-terminal test against unmodified `0aae342` reproduced the unanswered executable prompt failing to exit within four seconds of one terminal Ctrl+C. The corrected public CLI tests cover executable and model selection, choosing between ambiguous merge bases, first and repeat plan approval, verified interrupt at a plan, and verified interrupt of partially written redirected settings input. They check one typed result, unchanged Git refs and status, no new settings, F0 evidence, measurement or batch, no new pending effect and actual lock reacquisition within the test deadline. For a completed prior batch they preserve its state. Use a regular file for stderr so a full PTY output buffer cannot confound the cancellation result. No answer or Enter is sent to the waiting prompt.

The affected test_foreground, test_first_run and test_repeat suites completed 39 tests in 111.406 seconds, exit 0, on Linux with Python 3.13, disposable real Git and SQLite, fixture OpenCode and simulated macOS process observation. This includes the existing slow-read and active-work interruption tests. The earlier known macOS/Python 3.15 PTY harness timeout is not independently resolved by this Linux run. No full directed suite rerun, native Mac signal qualification, model credits, real baseline measurement or accepted migration is claimed. T031, SC-005 and SC-006 remain open. See the [retrospective](../../design-history/forksync-decision-retrospective-2026-12-11.md#cancellation-did-not-cancel-an-unanswered-prompt-2026-12-17).

### OpenCode Go model default (2026-12-17)

The actual Mac executable reached the first-update plan with the earlier free-model default. The operator's local `opencode models` output lists `opencode-go/muse-ember-1.1` and `opencode/muse-ember-1.1-free`, but not `opencode-go/muse-ember-1.1-free`. At the operator's request, new interactive proposals now default to the normal Go model, retaining the max variant and separate build and plan agents. It uses the Go allowance. Do not rewrite previously confirmed settings or frozen batch bindings. The operator may still choose another available model explicitly. No model dispatch is needed to verify the first-use default.

### First live F0 progress display (2026-12-17)

The operator supplied the live first-update terminal transcript and measurement progress log. The latter reached 1,416 seconds with 4,346 bytes of recipe output and no observed completion. The plan used the explicitly selected normal Go model. The controller repeatedly displayed the byte count even though the exact tracked recipe emits command-start and command-exit announcements on stderr. This was an observability gap, not evidence of a stalled or failed test. The display now samples those existing announcements and refreshes one terminal line. An unrecognized recipe stays at unknown activity or the last observed announcement. Preserve both original streams and the same execution, stop and receipt gates. Do not interrupt or restart the ongoing Mac measurement for this presentation-only correction.

### First-use validation timing and generated qualification (2026-12-17)

The first Mac run exposed the cost of a full pre-engineering F0 validation, followed by another full run after shaping, even when the actual update needs no failure-attribution comparison. The operator requested avoiding that duplicate work and automatic, compact source-bound qualification rather than coordinator-supplied inputs or searching unrelated archives.

The OpenCode infrastructure commit `51d7dd4658f20e61bc5ba959a8d6375ce9c4c702` (`chore(validation): qualify native headless test infrastructure`) is useful historical context, not a complete green receipt of the later source `cff22b357b78121d994a355a0809b5ac9a731cbf`. The tracked validation authority at that source still requires pre-engineering F0 measurement, and its recorded prior measurement concerns an earlier source/recipe and nonzero exit. Do not relabel it as a current PASS. The operator-approved first-target plan now explicitly changes only this timing requirement if exact native evidence is absent. It records unknown baseline exit, original recipe and authority hashes, and requires green complete final validation and independent ACCEPT. No new external config, tracked receipt file, random archive lookup, post-validation product commit edit or late-reference ingestion workflow. Generated qualification metadata belongs to the exact frozen batch and retained native receipt. Requests for an explicit complete baseline (`--measure-f0`), known F0 failures, and incomplete/unknown prior attempts retain their existing gates. Repeat updates already reuse the accepted exact final receipt; this change does not claim additional baseline-run savings on those repeats.

Verification on the materialized `bc06b5125f1cac45038ec9b9ae25052c06253110` source plus the focused changes: first-run, repeat, end-to-end and foreground selection, 48 tests in 128.887 seconds, 47 passed; one installed-wheel test could not install in the available Python 3.13 fixture venv (no pip). A separate run built the wheel with the available Python 3.12 tooling but could not install it because package metadata requires Python >=3.15. No packaging changes or successful installed-wheel test claimed. The two subsequently strengthened behavioral scenarios (measured/unmeasured interrupted batch resume, measured-red retry without a flag) passed in 8.386 seconds. Real Git/SQLite and fixture OpenCode on Linux; macOS process observation adapted in the fixture environment. Fresh default admission completed with no initial measurement, one complete final validation, exact independent acceptance, then repeat reuse. Known red, unresolved measurement writers, explicit-config attempts to synthesize deferral, and attempted red promotion were refused. The live Mac run and its journal remain untouched. Actual model behavior, time saved on the native profile and SC-005/SC-006 remain unverified.

### Ten-commit Mac trial: background full rerun triggered HOLD (2026-12-17)

Operator-provided diagnostic ZIP `forksync-hold-ae32058a-20261217T153040Z.zip`, captured with source `bfdae731fe9fc3feca59f5c346eca6e1115e2efc` installed after the original frozen first-use plan. The originally admitted full F0 measurement completed green at commit `cff22b357b78121d994a355a0809b5ac9a731cbf`, tree `48fc7644c661a945473d64396ba0559012aceccb`, recipe SHA256 `267d9c3e6673fc4245528688c11ced0a49f194fda2fec926a5d5738302c00c85`, retained ZIP SHA256 `87fccc7815790b398a3bdb75605b4a1915ce768bcfeb051d4404efb2cc58034c`, exit 0, complete and cleaned up, 1827.95s. The ten-commit migration to `2a8604c` merged cleanly. IMPLEMENT reported only a reviewed codemode-manifest hash adaptation in `script/n.py` and focused checks. One controller final validation of candidate `531a849f5d45ce7f6a610a2a1a181b254e039460`, tree `ab7903dc140f6f0fc1240c9c4c9e55604f1a4244`, completed with exit 1, no gaps and reconciled writers after 1673.38s. The ACCEPT model reported one SDK timeout; isolated and whole SDK-lane checks passed, 59/59 on the latter. This classification is the model's reported engineering observation, not independently verified raw native test output in this bundle.

The controller then dispatched ACCEPT although the ordinary target policy required green. The reviewer launched the entire same candidate recipe in a shell job in the background and ended with an interim report, not the required verdict. Its native session was idle while the job was running. Both diagnostic samples show the same live owned shell job `sh_2848ed2aa001AXW6BaQ5kWdfw1` and actual Bun/Node/Chromium descendants. After the configured 120-second quiescence budget the controller correctly refused writer release (`DIRECTED_WRITER_ACTIVE`), but the workflow had wasted a further full profile and stopped instead of resolving the red result. No final ACCEPT or promotion was recorded. Candidate and destination remained distinct. The later operator `git push --set-upstream` to the local source clone also changed the remote-tracking ref and branch configuration; measured current Git digests differ from the pending review intent. Do not silently treat those as agent edits or reset them during an active job. The operator elected to restart in a new clean clone and keep the old evidence.

Correction: ordinary first/repeat targets with green-required policy route complete red directly to IMPLEMENT to diagnose the actual affected lane. The same candidate can be revalidated exactly once by the controller with new successful focused evidence and a ready result, not by inventing a source edit. Further red on that tree requires a real repair or explicit blocker. Model invocation guidance unequivocally reserves full profiles for the controller, requires foreground focused completion and the terminal result schema, and disallows background jobs. This does not mechanically sandbox shell commands. Explicit-config policy, writer reconciliation and exact green promotion remain intact.

The companion OpenCode patch targets the unchanged guide blob `6041b952ad9eaef7c392898b3e1ad4ecb0128b72` at infrastructure commit `51d7dd4658f20e61bc5ba959a8d6375ce9c4c702` and F0 `cff22b3`: record the actual source-bound historical green observation, make the initial measurement deferral and controller-owned final profile active project policy, and retain dated historical findings without labeling the rewritten fork green. No recipe, product source, test or blacklist changes. The next trial uses the patched prepared fork and no coordinator-generated config.

Verification of the correction: 48 selected first-run, repeat, foreground and behavioral end-to-end tests passed (130.604 seconds, Linux Python 3.13, disposable real Git/SQLite, fixture OpenCode, adapted macOS process observation). The installed-wheel-specific check was excluded because the available environment lacks required Python 3.15. After clarifying remaining retry availability in the prompt and the updated guide timing wording, two focused first-use and intermittent-red scenarios passed (11.464 seconds). Cases include automatic green retry and association to the unchanged candidate, persistent red refusing another unchanged-tree retry, missing positive focused evidence refusing promotion, and normal first-use/repeat receipt reuse. Actual Mac trial, native model compliance and time savings remain unverified. No changes to the live old checkout, runtime, refs or journal. The diagnostic handoff now uses the operator's `cpf <bundle-path>` convention.

## Transient process identity during the ten-commit trial (2026-12-17)

**Observed on the Mac.** The operator approved the plan from `dev` at `fe50b73` with U0 `c617e09`, target `2a8604c` and destination `forksync/first-10`. The source history has five fork commits and ten upstream commits from U0. The plan deferred the first F0 measurement. At about ten seconds the foreground command returned `RUNTIME_PROCESS_UNVERIFIED`, reporting an unavailable identity for PID 27171 and `work stopped | private runtime idle`. The transcript shows no stop request. The first line names the initial operation. It cannot establish the exact failing phase, the owner of that PID, whether a model was called or whether the server later exited. The earlier running-job HOLD concerned a different batch.

**Reproduced on 8aa0f3f.** A disposable child exited after the process list was sampled but before its identity could be read. One incomplete sample ended the controller invocation. The later release check found no current writers and reported an idle server. A missing executable path for the server also triggered the immediate blocker. The combined ten-commit regression with both faults failed on the old version as well. These are sufficient explanations for a premature HOLD. The Mac transcript alone cannot distinguish the two.

**Correction.** Check the database before enumerating children to avoid a slow external call between listing a child and reading its identity. Distinguish incomplete native information from conflicting identity. In the controller's read-only writer check, allow two short rechecks within the original budget, including session and job activity. A missing child needs positive idle helper identification or evidence that both PID and process group are absent. Retain unresolved child observations through the release check. Never retry a dispatch, shutdown, validation launch or ref mutation on this basis. The [CLI contract](contracts/cli.md) describes unknown and active outcomes.

**Verification.** In one public interactive target run on a fresh clone with ten synthetic upstream commits and no input config, the server path was temporarily unreadable and a child disappeared at each of three boundaries. One server, two model fixture calls, one final validation, independent ACCEPT, the expected target parent, unchanged source branch, destination checkout and exit-zero server shutdown completed in that invocation. Additional tests covered a busy session appearing on recheck, persistent missing identity, conflicting server start time and a live child absent from a later list. No human continuation was used in the success scenario.

The final selection covered 89 tests across first use, foreground, recovery, native probes, writer checks, repeat and end-to-end behavior. 87 passed and two were skipped (live model opt-in and the historical indistinguishable writer). The Linux Python 3.13 test harness adapted process observation, file birth times and lsof location/field conventions outside the product. Two further PTY tests requiring Unix sockets could not run in this sandbox. The installed-wheel test requires the supported Python environment and was outside the selection. Real macOS process behavior, live model work and acceptance of the actual ten commits remain unverified. The old maintenance clone and private server were left untouched.

## Ordinary runtime child during first use (2026-12-17)

On the second attempt from `fe50b73` to `2a8604c`, the operator saw `DIRECTED_WRITER_ACTIVE` after 8.2 seconds with `owned child 28171 could not be reconciled (ValueError)`. The subsequent release check reported stopped work and an idle private server. The transcript gives neither the child's executable nor the installed ForkSync commit. It does not prove which operation raised the exception or whether the old server later exited.

On `892f8cd`, a real, live, same-owner subprocess outside the PTY cache reproduced the exact error class and wording. The old path called `Path.relative_to` for every single child, including ordinary commands. That raised before PTY verification. The exception handler stripped the reason and stopped the controller. Retrying missing identity samples could never reach this case because the process identity was available.

The controller now distinguishes an ordinary running command from a candidate PTY service using the observed executable and owner. It waits under the existing deadline, retains the observed PID and start time, and requires exit of both the command and its group. Process inventories and session activity are sampled again inside the original run. PTY candidates still require the existing file, digest, ownership, protocol and inventory checks. No command is admitted by name. No service shutdown or model turn is retried.

**Verification.** The ten-commit public CLI test started a real non-PTY child of the fixture server, kept it alive through the first process inventory and let its parent reap it. One interactive invocation then reached the accepted destination, with one private server, two fixture model calls, one final validation and shutdown at exit zero. No manual continuation, repeated dispatch or initial full-profile measurement occurred. Negative cases covered a persistent child, a newly active session, Ctrl+C, PID reuse, a malformed service response and a same-named executable outside the cache even during shutdown.

Across the selected first-run, native, foreground, recovery, repeat, PTY and end-to-end checks, 90 tests passed and two were skipped (the opt-in live probe and the historical indistinguishable writer). Linux Python 3.13 used the process, file-time and lsof adaptations described above. The selection excluded the two socket-dependent PTY cases unavailable in this sandbox and the installed-wheel test. The real Mac trial and live model behavior remain unverified.

## Live ten-commit trial and progress observability (2026-12-17)

The read-only diagnostic bundle collected during batch `b-d8211130…` confirms the executing source `dd05712`, the approved F0 at `fe50b73` and E=T at `2a8604c`. It records the following elapsed times since the plan was approved.

| Event | Elapsed seconds |
|---|---:|
| Transient child identity recheck | 10.6 |
| First IMPLEMENT dispatch | 11.4 |
| First IMPLEMENT terminal success | 324.4 |
| First candidate validation | 329.8 |
| Complete red validation, exit 1 | 2088.1 |
| Focused IMPLEMENT dispatch | 2088.9 |
| Focused IMPLEMENT terminal success | 2226.3 |
| Second candidate validation | 2227.1 |
| Last log observation in bundle | 2708.0 |

F0 remained unmeasured. No pre-batch full validation or manual resume occurred. The first candidate validation took approximately 29 minutes 18 seconds and recorded complete execution and writer reconciliation. Both candidate validation attempts were on the same recorded candidate; the controller admitted a retry after the second IMPLEMENT turn. The bundle does not contain the actual first validation archive or its failing assertions. It confirms the repair transition, but cannot establish the substance of the focused evidence independently. At capture there was no blocker, the second validation effect was pending, the destination still pointed at F0, and independent ACCEPT had not run. The selected real model and native profile had admitted two IMPLEMENT turns successfully.

The earlier foreground `last unknown (unavailable)` was misleading. The bundle includes two successful scoped queries of the last 20 native messages, with completed reads, shell calls, an edit and a write. The session was idle by capture. This is retrospective evidence, not a recording of the failed activity reads during IMPLEMENT. Inspection found that the progress path required an embedded sessionID even though the exact terminal attribution path accepts its omission on an already scoped message listing. Thus a valid current prompt could be invisible to the progress display. The correction uses the same correlation rule, rejects conflicting identity, and displays the unavailable reason instead of collapsing it into unexplained unknown. Candidate validation now uses the same bounded complete recipe-notice parser as initial measurement. Both display changes leave actual turn, validation, cleanup and acceptance gates untouched.

Verification of the display corrections: 57 tests passed across the first-run, repeat, foreground and behavioral end-to-end suites (Linux Python 3.13, disposable Git/SQLite, adapted native process reads). Coverage includes native message records without sessionID, explicit conflicting session/request IDs, preservation of the event's actual timestamp, a complete final validation displaying a recipe command without arbitrary stderr, and the previous single-run ten-commit recovery scenario. The installed-wheel case was outside this selection. These changes are for subsequent invocations; the ongoing Mac run was left alone.

## Full-profile readiness audit (2026-12-18)

The ten-commit snapshot for `b-d8211130…` shows F0 unmeasured, a 1,757.7 s complete red run on candidate `8f5d386`, about 139 s of IMPLEMENT and a second validation pending on the same tree `d868cdb`. The snapshot lacks the failed native report and the two implementation reports with their command evidence. It proves neither that the model had exhausted useful work nor that the retry was wasteful. No final result can be inferred.

An isolated check of [the retry decision at dd05712](https://github.com/DmytroOrlov/forksync/blob/dd05712f833b536125f1c8ec50f54a2385c43a63/src/forksync/directed/controller.py#L1220-L1235) reproduced a separate defect, also present at `1c05515`. With an already verified red receipt supplied to the decision, a successful `pwd` with new output passed. A previously observed successful command plus a new unrelated read also passed. The code tested success and novelty separately and never connected either to the failed behavior. The second retry on the same tree was correctly refused. These were synthetic examples. Nothing in the captured session establishes that the real model used those commands.

The cost belongs to the whole wanted update. Record the reason for each repeat alongside the existing turn and receipt evidence. A full run is justified when its outcome is needed for the next decision after useful focused work is complete. Requiring another coordinator or asking the operator to examine the journal on every retry would defeat the documented first-use goal.

### What actually precedes completion

At `9181de7` the controller [shapes the candidate and schedules validation](https://github.com/DmytroOrlov/forksync/blob/9181de785c2be135895234f7937341f9b71cf72d/src/forksync/directed/gitsteps.py#L130-L163) before the first independent assessment of this candidate. The ordinary green-required path [routes a complete red result to IMPLEMENT](https://github.com/DmytroOrlov/forksync/blob/9181de785c2be135895234f7937341f9b71cf72d/src/forksync/directed/controller.py#L1488-L1497). A complete green result opens independent ACCEPT. A final PASS still requires protected local promotion, checkout and release before success is reported.

| Cause | What the controller does at this revision | Evidence |
|---|---|---|
| A green candidate fails semantic review and requires code changes | Shape a different candidate and run the profile again | [Independent closure test](https://github.com/DmytroOrlov/forksync/blob/9181de785c2be135895234f7937341f9b71cf72d/tests/directed/test_findings_loop.py#L81-L120) |
| A green candidate only lacks a focused witness | Bind new evidence to the same candidate and reuse the original receipt for review | [Evidence-only test](https://github.com/DmytroOrlov/forksync/blob/9181de785c2be135895234f7937341f9b71cf72d/tests/directed/test_readiness.py#L135-L170) |
| The profile is red and IMPLEMENT declares the same tree ready again | Allow one repeat if the mechanical retry predicate passes | [First-run test](https://github.com/DmytroOrlov/forksync/blob/9181de785c2be135895234f7937341f9b71cf72d/tests/directed/test_first_run.py#L442-L486) |

The last row describes the live snapshot. Earlier semantic review could avoid some repeats in the first row. It could not have prevented the observed transition on its own.

The public `directed run --target` path reproduced the retry defect in a disposable repository with real Git and SQLite, a scripted native session and a controlled recipe. After a complete red result, the only observed shell command in the next turn was `pwd`. Its actual output and exit 0 plus a summary of `Ready.` admitted a second full invocation. With the fixture set to produce a green second result and independent PASS, that run reached local acceptance. Substituting a failing command blocked the repeat after one invocation. Four existing scenarios covering findings with edits, evidence-only followup, intermediate review rejection and the retry limit passed on Linux with Python 3.13 and adapted macOS process observation. This checks scheduling and evidence handling only.

**Why a selective retry needs an explicit policy decision.** The [project recipe at F0](https://github.com/DmytroOrlov/opencode/blob/fe50b73cfd109323ceb1c6b996d093f659edad24/script/n.py#L873-L882) computes one exit from all selected commands. Its [focused mode](https://github.com/DmytroOrlov/opencode/blob/fe50b73cfd109323ceb1c6b996d093f659edad24/script/n.py#L899-L915) returns a child exit in the caller's working directory. It cannot issue a replacement qualification for a subset. In synthetic archives the [receipt verifier](https://github.com/DmytroOrlov/forksync/blob/9181de785c2be135895234f7937341f9b71cf72d/src/forksync/directed/validation.py#L90-L124) rejected both a duplicate command ID and a nonzero command under an aggregate zero exit. The next update also relies on the accepted receipt. Changing a shell heuristic cannot safely combine those outcomes or decide whether the original failure remains material.

## Ten-commit trial outcome (2026-12-18)

**HOLD.** The final journal and both native archives resolve the [pending second run](#full-profile-readiness-audit-2026-12-18). ForkSync `dd05712` spent 4,316.5 active seconds on batch `b-d8211130…`. It retained provisional commit `8f5d386` (tree `d868cdb`) on target `2a8604c`. The destination stayed at `fe50b73`. F0 remained unmeasured. Independent ACCEPT never ran. The controller reported work stopped, private runtime idle and no pending effect.

The first IMPLEMENT turn adapted the reviewed codemode manifest after the psychoscript bump and initialized bundled TLS verification in the machine-link fixture. The isolated fixture went from 5 passes and 20 failures to 25 passes. Both full runs then used the same candidate, recipe, lockfile and tools. Each completed with exit 1, verified cleanup and 59 of 60 command records green.

| Full profile | Active seconds | App E2E | App stability |
|---|---:|---|---|
| First | 1,757.7 | 818/818 passed | 27/28 passed. The bottom spacer intercepted the Jump to latest click. |
| Second | 1,921.2 | 816/818 passed. Two tests timed out opening the file launcher. | 28/28 passed |

Between runs, IMPLEMENT passed the exact Jump to latest case and then all 28 stability tests. The retry record links that turn to the first receipt. The [weak retry check](#full-profile-readiness-audit-2026-12-18) remains a separate issue. The actual retry had relevant evidence. The third turn reproduced one launcher timeout in three focused cases and returned HOLD. The two profiles consumed **85.2%** of active time. The second alone cost 32 minutes before any independent review.

### What the focused comparison established

A separate traced comparison ran the same three Chromium cases once per tree with zero retries. The tabs pair used two workers and stability used one. Both trees passed two of three cases, but different tests timed out.

| Case | F0 `fe50b73` | Candidate `8f5d386` |
|---|---|---|
| Keep the session tab after ⌘W (line 1903) | Passed | Setup timeout |
| Close it after ⌘W has rested (line 1916) | Setup timeout | Passed |
| Jump to latest after offscreen growth (line 369) | Passed | Passed |

Both timeouts occurred in [openFileLauncher](https://github.com/DmytroOrlov/opencode/blob/fe50b73cfd109323ceb1c6b996d093f659edad24/packages/app/e2e/utils/side-panel.ts#L5-L10) waiting for the Open file menu item, before the shortcut assertions. This reproduces the setup symptom on F0. The comparison cannot establish a shortcut regression, a root cause or full qualification. OpenCode's [separate 50 observations](https://github.com/DmytroOrlov/opencode/blob/984b7431ca0edaa3fec893ea450276d8384a536e/docs/fork/validation.md#L61-L76) document both setup failures on F0 and only the second on clean upstream. Jump to latest passed all five times on each reference.

### What changes at the new fork tip

Comparing the Git trees of `fe50b73` and [`fb2bd8f`](https://github.com/DmytroOrlov/opencode/commit/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7) shows only `script/n.py` and `docs/fork/validation.md` changed. [`984b743`](https://github.com/DmytroOrlov/opencode/commit/984b7431ca0edaa3fec893ea450276d8384a536e) introduced a temporary full-profile quarantine for those two exact Chromium tests. Focused runs still execute them. The receipt records each omitted case as `NOT_RUN_KNOWN_FLAKY`. The entire test is omitted, so the profile provides no evidence about its shortcut assertions.

The [scope check](https://github.com/DmytroOrlov/opencode/blob/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7/script/n.py#L762-L798) depends on the tree under test. At the infrastructure commit itself, `workspace.ts` and `mock-server.ts` differ from the pinned versions. At `fb2bd8f` all 18 blobs and the relevant lock resolutions match on the recorded macOS 26.7.3 arm64 platform. The ten upstream commits change none of those blobs. Their lockfile change preserves the checked subset. A mismatch reopens both tests. Review material changes outside the checked paths separately.

Applying only that selection rule to the archived inventories leaves 816 E2E cases, including 75 in the same tabs file, and all 28 stability cases. It removes both observed failures from the second selection. **The first failure remains blocking.** This calculation cannot change either receipt or predict a green run.

For the same endpoint, the [codemode manifest](https://github.com/DmytroOrlov/opencode/blob/2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491/packages/codemode/package.json) at blob `020e437` still falls outside [the reviewed set](https://github.com/DmytroOrlov/opencode/blob/fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7/script/n.py#L208). The candidate's machine-link fixture change also remains outside the new tip.

Keep the held batch as evidence. For the next wanted update, use its own approved source and recipe. Reuse the project evidence, limit repairs to the fork delta and retain the requirement for one complete green final profile and independent ACCEPT. Measure time to an accepted branch and operator intervention across the whole update.

## Independent readiness before full validation (2026-12-18)

The [ten-commit trial](#ten-commit-trial-outcome-2026-12-18) paid for two full profiles before any independent review. The [new sequence](../../docs/v0.2-design.md#8-maintenance-flow) gives ACCEPT two decisions on the same candidate. First it assesses whether a full run is warranted. Then it assesses the returned evidence. The [engineering note for the next trial](opencode-first-10.md) carries forward observations without granting a waiver.

In a disposable repository with real Git and SQLite, a scripted native session completed 14 implementation slices and six rounds of findings and repairs. Seven readiness reviews led to one full fixture run, one final verdict and a local delivery. An exhausted model-turn budget stopped the controller before it spent a run with no reviewer turn left. A successful focused observation from an earlier repair slice on the same candidate and receipt remained available to the reviewer.

The [earlier pwd reproduction](#full-profile-readiness-audit-2026-12-18) now reaches a separate review decision. A scripted reviewer rejected the unrelated command. A repeated observation plus a new source read failed the mechanical check. An empty retry assessment also blocked a second run. Python verifies evidence and permission. It cannot determine whether a new command exercised the failed behavior or whether two failures have the same cause. The ordinary target path still requires a complete green result.

The final directed regression and directed-state checks on Linux and Python 3.13 used temporary process, file-time and path adaptations outside the repository. Of 169 selected tests, 167 passed. The opt-in live probe and a historical concurrency test were skipped. Two other tests could not create Unix sockets. The normal installed-wheel test lacked pip in that interpreter and the host lacked the required Python 3.15. A separate offline installation with the Python version check overridden matched 38 package files and all five pinned instructions. These checks cover controller behavior. The real macOS update, operator time and rate of unattended delivery remain unmeasured.

## Accepted ten-commit update (2026-12-18)

**Outcome.** The operator discarded the previous failed clone, cloned the development fork anew at `fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7`, approved one interactive `directed run --target 2a8604c --destination forksync/first-10` and received `Accepted | work stopped | private runtime stopped`. ForkSync was at `9c4d9e088db4fa927d541f82cb6a25e867b09b39`. The native OpenCode executable was the ordinary Mac arm64 CLI build. Both roles used `opencode-go/muse-ember-1.1#max` with separate build/plan sessions. The operator pushed the destination to its local origin (the development repository); the accepted state, branch and origin matched in the collected evidence, and the source branch stayed at F0.

Batch `b-0440338292eb40b1a9b42aac0fcd0db9` migrated U0 `c617e0993708983edb469fef5508c0d023507d25` to E=T `2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491`. The final fork commit is `c6b8f73543c45938ebbc07257be615aa2c3166f6` (tree `75d883c1194cd37fbec594d4e87493be451a2478`, sole parent E). Five turns, one full profile, no manual coordinator, no resume loop or operator-authored in-batch repair. This is the first successful independent operator ten-commit trial, not a claim of arbitrary-scale migration or recurring economics.

### Actual effort and bottleneck

| Work | Active time | Share |
|---|---:|---:|
| 2 IMPLEMENT turns | 4m40s | 9.9% |
| 2 readiness and 1 final ACCEPT turns | 14m19s | 30.4% |
| 1 complete native validation | 27m38s | 58.7% |
| Other controller work | 26s | 0.9% |
| Total | 47m03s | 100% |

The first IMPLEMENT completed the mechanical migration plus a necessary server fixture repair. The first readiness (~13m16s) independently found one blocking execution-premise gap F1: an upstream dependency bump made the native recipe's reviewed manifest set stale. The second IMPLEMENT (~21s) updated that exact blob after review. Second readiness (~28s) passed. Full validation ran once and the final follow-up (~35s) assessed the exact receipt and closed F1. The [engineering review](opencode-first-10.md#accepted-update-review) covers the actual semantic evidence and two-file engineering delta.

The same first readiness spent **541.64 seconds** on `bun run parity:machines:deep` (15 passed); its unchanged required lane then took 552.26 seconds in the full native profile. This is a concrete candidate for avoiding ~9 minutes (19% of this run) without removing a single required test. No specific unresolved parity counterexample requiring that result before authorization was recorded. In contrast, the isolated server test and independent recipe review resolved real material concerns before a potentially costly run. Do not cut native coverage or remove independent review. No financial savings established: provider metadata reports 172 assistant messages, 371,646 input, 35,850 output, 22,233 reasoning and 19,708,680 cache-read tokens (provider categories, not necessarily disjoint or billable). Reported cost was zero; actual subscription/credit cost and human hands-on minutes were not measured.

The small change to the existing packaged instructions (IMPLEMENT v5, ACCEPT v4) asks for existing cheap native admission/plan checks early and for costly lanes already scheduled in the full profile to be deferred unless a material uncertainty must be resolved first. The earlier specific drawer failure reminder is condensed to its transferable evidence principle. No extra preflight runner, gate, retry path, required artifact or model escalation. Old pinned instruction bodies remain available for frozen batches. The ~9-minute opportunity is a hypothesis until the revised prompts are exercised on real wanted work.

### Exact final acceptance and independent evidence review

The supplied `forksync-accepted-04403382-20261218T175310Z-82195b.zip` has SHA256 `03105e6cdb64ef02f71d635c791a301db49e331d81eb00fec0ebc9790d51eb97`. All 33 members listed in its manifest were independently rehashed and matched; no collection gaps. The controller receipt, completed validation effect, review and promotion bind the same exact commit/tree, parent, approved policy and final recipe SHA256 `5248d2d10da5affa57e4aac929538281fc8133c505e018d839b62fea89632f8b`. The review records preserve unchanged source/index/worktree; the complete native receipt records equal before/after workspace identities and reconciled writers. Native exit 0, execution complete, all 60 command records exit 0 (10 setup + 50 planned lanes), ok/test_ok true with no cleanup errors, no missing lanes or pending commands. The final review closed the only blocking ID before the local ref promotion.

| Native selected profile evidence | Count |
|---|---:|
| Bun reported pass / fail / skip counters (not whole-suite totals for sharded lanes) | 15,246 / 0 / 38 |
| Playwright passing / unexpected / flaky / skipped | 1,539 / 0 / 0 / 0 |
| Active baseline exclusions | 29 |
| Known-flaky omissions under existing blob/lock/platform scope | 2 |
| Invalidated baseline exclusion (TUI test executed green) | 1 |

The two omitted tabs tests remain omitted, not passes. No new waiver or exclusion was added in the migration. The selected profile does not qualify packaged Desktop F04, separate GUI/toolchain/live/performance checks or full build/pack/release scope. F0 was unmeasured under the approved timing deferral (`allow_inherited_preexisting=false`); no F0 pass or inherited-red waiver is claimed. The previous Jump to latest failure was still in scope and the entire selected stability lane passed.

**Coordinator verdict: concur with ACCEPT within the approved maintenance scope.** Independent checks compared exact identities, all collected evidence hashes, command statuses, coverage/omission inventory, review transitions and engineering patches. Verified the published source manifest change and reconstructed both engineering blob identifiers and the final recipe digest. Model tool excerpts report focused outcomes; some shell wrapper exits alone cannot independently establish a child exit. The collector had checked raw archive/log hashes, but this ZIP has redacted excerpts, structured command receipts, numstats and engineering/recipe diffs rather than all source and raw native logs. It is not an independent full-source audit or re-execution of OpenCode. No unsupported full release or baseline claims.

### Next product cycle

Use the accepted tree as a development base, form wanted product commits and keep the tracked fork authority aligned with actual behavior. A new clean ordinary clone of that product branch selects a new F0. Its verified common base with a wanted later upstream commit is U0 (normally the previous endpoint); choose E=T and approve that new scope. Import settings from the completed clone if the executable/configuration is still trusted and unchanged. Do not import the old exact-tree acceptance as proof for modified product commits. The [operator workflow](quickstart.md#next-update-after-product-commits) uses existing admission, no adopted-pair mechanism. In the old journal a repeat still requires the exact accepted fork; corrected HOLD advice now points to the supported fresh-clone path rather than an impossible configuration override.

Measure the next real cycle by whether wanted product changes reach a new Accepted tip, intervention and actual effort including validation. Retain unchanged safety and native coverage. SC-005 (substantial wanted update), SC-006 (all correction controls), T031 and F04 are not closed by this small result alone. Do not spend a separate cycle merely saving historical runs or satisfying a ten-commit quota.

**ForkSync change verification.** The new product-baseline integration scenario uses real Git and SQLite and scripted native turns: initial acceptance, a committed product change, same-journal refusal preserving refs/history, then a fresh clone with settings-only import, changed F0 unmeasured, one profile and a new accepted commit whose sole parent is the new upstream. The source branch and original accepted state remain intact. The corrected guidance for changed destination/upstream is also exercised. On Linux/Python 3.13 with the scratch macOS process-observation adapter, the initial 58-test readiness/repeat/retirement/first-run selection had 55 passes: two previously reproduced environment-dependent failures (live measurement marker and retirement fixture) and one obsolete drawer-specific prompt assertion. The latter was replaced with the transferable discriminating-witness, negative-control, lane and shell-exit principles plus exact frozen prompt preservation. The subsequent selection of 21 actual relevant tests (readiness, repeat, new baseline/refusal, retirement and end-to-end) passed, including the revised evidence test; an invalid test method name in the first invocation was corrected in the second. An offline wheel build verified all seven packaged instruction files byte-for-byte and against their pinned digests. No native macOS/Python 3.15 installation or live rerun of Ember with the new instructions was performed. No validation gate or acceptance condition changed.

## Sixteen-commit product-baseline trial (2026-12-18)

**HOLD, not acceptance.** Batch `b-ade21dfa831c4a6496ec14731060d081` used ForkSync [3c3f643](https://github.com/DmytroOrlov/forksync/commit/3c3f6435e3021cfba33d000d9327a0274e5f3926), Ember max in both roles, a fresh clone at product F0 `424e36e` (same tree `75d883c` as the preceding Accepted result), U0 `2a8604c` and E=T `0440877`. The bundle manifest and authority digest matched; it contains selected redacted evidence, not an independently executed native test run. The clean pushed work checkpoint is `05ceb54c9816dcb5372f60acac66c907252dbb00` (tree `6d4be9a1e0bfa8abe5027b87cf7942757a0dbf7c`, sole parent E). Original and destination refs stayed at F0. No final ACCEPT or promotion occurred.

The selected upstream interval touched 149 paths (+9,592/-883 lines), including experimental roles, media and environment secrets. IMPLEMENT resolved nine conflicts and repaired the roles adapter's variant-selection protocol, TLS test initialization and Composer lab context. The first readiness review independently found that the shared SessionPreview/RestoredComposer paths still lacked required contexts (16 containment and five activity-chip failures). Repair at the existing harness owners and focused review followed: 22/22 combined tests, 52/52 composer and 34/34 related component tests passed. Both full profiles passed all 420 selected app component tests. The engineering diff from the draft has 19 paths (+172/-140); the recipe changes only two reviewed manifest admissions. This is materially useful independent readiness, not an extra acceptance mechanism. The evidence does not certify the entire fork or release scope.

| Exact checkpoint profile | Active seconds | Observed red |
|---|---:|---|
| First | 1,766.0 | TUI: five renderer frame predicate timeouts; 59/60 command records green |
| One unchanged-tree retry | 1,956.1 | Core: nonzero lane with an actual Session.create test failure; app E2E: 817/818 passed; 58/60 command records green |

Both executions were complete with reconciled writers, exit 1, identical candidate and recipe. TUI passed focused and in the retry. The E2E failure is a third `openFileLauncher` setup timeout at tabs.spec.ts:1945 outside the two exact approved quarantines; the comparable third-title F0 failure was not established. The existing two-title quarantine and stale TUI exclusion already appear in the preceding Accepted receipt. The final IMPLEMENT claimed the core lane had no test failures, but the archived log excerpt/index actually records `(fail) Session.create > repeat Session.create on the same location spawns no git` (test/session-create.test.ts). The native recipe's existing `bun_counts` uses the last match per counter, and the Core wrapper emits multiple child shard summaries. The last-shard count is not a whole-lane count; the real nonzero exit was correctly preserved. No root cause for that test failure was established. Correct that reporting at the native recipe owner, not with a second parser in ForkSync. No basis for a new exclusion, automatic retry, or red acceptance on this scope.

Total 6,924 active seconds: 3,171 model turns (seven), 3,722 controller validation (two), 31 other. 428 tool events and 412 assistant messages; provider metadata reports 575,031 input, 73,509 output, 49,224 reasoning and 64,526,896 cache-read tokens (not a billing statement). The earlier 47-minute Accepted run used one full profile. There was no manual model steering in this run. The last published change did not change the retry or green-final policy: the final HOLD was correct, while its generic operator-facing message hid the structured model blockers already in the journal. Surface those as attributed claims, not verified diagnoses. Do not resume merely to salvage this historical run. SC-005 remains open.

The CLI now displays bounded, escaped IMPLEMENT-reported blockers and the retained report path on this exact completed HOLD; `directed status --json` exposes the same attributed report reference and complete blocker strings. It reads the existing journal; it does not dispatch, repeat, waive, amend or promote anything.

Verification: 29 readiness, findings-loop and validation-gate tests passed in 144.8 seconds on Linux with the existing process-observation adapter, including a real Git/SQLite fixture for attributed HOLD output, full JSON evidence, terminal escaping and unchanged destination. No live macOS/Ember run was repeated.

### Long-turn native observation (reported batch `b-d565795a2bef47528447274297db1261`)

A later operator run reported `RUNTIME_RESPONSE_TOO_LARGE` after 2,058.7 seconds, with work stopped and the private runtime idle. The exact old error text identifies the ordinary HTTP-body byte bound, not a network timeout or the separately streamed export. The specific endpoint was not recorded in that report. Inspection found that native message reads requested 200 full messages per page regardless of the existing 2 MiB default response bound. Reproduce this condition using real loopback HTTP: retry the still-unread cursor at a smaller page size, retain the reduced size, preserve the original byte, page, entry and deadline bounds; a single oversized item still blocks. The error names the endpoint without its query and reports received/allowed bytes. Separately, for an already-admitted active prompt, transient local HTTP observation failures may repeat observation of that same prompt within the existing quiescence allowance; no replay, new model request, policy change or continuation after an operator stop. Provider connection recovery belongs to OpenCode; this is not evidence that Wi-Fi handover caused the reported HOLD.

Verification: five real loopback pagination tests, eight transport/recovery tests (including an admitted run with two failed observations and no duplicated model prompts), and four existing integration scenarios covering accepted delivery, lost acknowledgement, terminal deadline reconciliation and large export passed. The controller tests used Linux with the existing process-observation adapter; no actual Mac Wi-Fi handover or live provider run was performed.


## Modern-target trial: terminal idle with running job (2026-12-19)

**HOLD, not acceptance.** The read-only diagnostic ZIP `forksync-modern-hold-9d6df37d-20261219T131309Z.zip` (SHA256 `ac682367fef40bf8bcba86b5beb38919079c6aa7acd14615e27591766a2d9a29`) contains journal records, native session export, two job/shell samples, process observations and worktree diffs. ForkSync was `3885860d703aef0552e6d5d2a64941a1beb4bc22`; batch `b-9d6df37dea8b42958a44ba81c34b0242` used U0 `2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491`, F0 `61ff932d3683bba170ad61e32beefe02113d3bb9` and E=T `43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c` (the [modern endpoint study](../../docs/endpoint-selection/README.md#worked-opencode-case)). The destination `forksync/modern-43c6f6d` stayed at F0. Only the provisional net-delta draft checkpoint `9d6be7b5fb27f1a2a81318ba2519703477a2d750` (tree `9af8f50a0be38cef66ea24117a5ce0e28376f3f4`, sole parent E) was recorded. Worktree changes are not an accepted or final candidate; F0 remained unmeasured under the approved timing deferral.

- One admitted IMPLEMENT, no controller validation or ACCEPT; the journal's recorded active time was 3,252.99 seconds (54m13s). The prompt effect was still pending, sent and acknowledged; all whole-turn and batch caps were null. The progress log switched from turn observation to waiting for owned writers at about +3,133s, then returned `DIRECTED_WRITER_ACTIVE` after another 120s. `stop_requested=false`, `work=still running`, `runtime=active`. The controller process no longer held the lock. No operator stop was recorded.
- The exported terminal assistant message claimed conflict resolution and passing core typechecks, but explicitly reported a focused core test command still running in the background and promised to continue with remaining tests and final JSON later. The next native record was idle/succeeded. This is a model claim and an incomplete result envelope, not proof of semantic completion. The shell tool record itself was completed with metadata status **running**, not a child exit. The frozen invocation explicitly required foreground focused commands and waiting for the real exit/cleanup, not background work or interim terminal replies.
- Both independent diagnostic samples reported an empty active-session map and the same running job and shell ID for the owned session. The final actual process sample still showed the private OpenCode server, its PTY helper, the recipe Python wrapper and three Bun descendants; the innermost Bun had been alive about 51m20s with 57m55s accumulated CPU. This corroborates a live process rather than only a stale native row. The command exercised aisdk, session-step, session-compaction and session-projector tests. The samples were collected about 19 minutes after the CLI HOLD. Neither final test exit nor the cause of the apparent stall was established. The archive is diagnostic evidence, not a live observation or a recovery receipt; it cannot establish that the process is running now.

**Causal finding and correction.** The shell was still active after the model's terminal response, so writer reconciliation correctly blocked checkpointing. But an ordinary unbounded prompt reused the 120s quiescence allowance as a total positive-work wait in `Controller.require_quiet`. Consequently ForkSync abandoned foreground coordination while its owned work continued, despite no operator limit or stop. This differs from missing inventory, a failed identity check, or a truly exhausted explicit resource budget. Return of the shell prompt does not imply that the private runtime or its detached jobs stopped. Normal user OpenCode work outside the owned checkout must remain available.

Keep the existing single pending prompt, lock, exact persisted deadline and writer gate. During ordinary post-terminal waiting, each fresh positive job/process sample starts another bounded inventory after a short poll delay, without a new prompt or a new work budget. An explicit deadline, stop, ambiguous/unavailable evidence or bounded recovery still blocks as before; release checks do not start a new active wait. Never cancel an owned command merely because it outlives the quiescence window. No change to frozen instructions, provider/session identity, attribution, checkpoint, readiness, validation or promotion authority. Once writers drain, read/export the exact terminal result; an interim message without the required JSON remains incomplete. Preserve attributable edits through the existing checkpoint path before returning the actual incomplete-result HOLD, not ACCEPT. Do not fabricate a successful focused exit or auto-steer an unresolved prompt.

**Operator consequence.** Do not kill the user's unrelated OpenCode, reset the worktree or launch a new batch to fix this. The original checkout remains exclusive until fresh writer evidence permits continuation. Normal resume with the same recorded batch observes the original pending prompt; bounded selected-prompt recovery remains read-only and will not wait for future work. If a job requires an operator stop, use the scoped cooperative stop and inspect the release result. If the result envelope is incomplete after safe reconciliation, continue the engineering from the retained checkpoint/evidence without repeating established work. A real final green profile and independent ACCEPT are still required. The trial does not yet establish SC-005, SC-006 or F04, nor whether an intermediate endpoint is preferable. No automatic retry or new exemption for the apparently stalled tests.

**ForkSync correction verification.** On Linux/Python 3.13.5 with a scratch-only `/proc` adapter for the macOS process identity/family interface, the 31-test foreground/resource/transport/findings regression selection passed (98.634s). A separate seven-test selection for startup child/PTY/process identity and explicit-deadline/interrupt recovery passed (14.754s). The public directed scenarios exercise real disposable Git repositories, SQLite pending effects and scripted native responses: observed job activity beyond the reconciliation budget with no whole-turn cap completes in the same invocation; explicit whole-turn and active-time caps preserve the unresolved prompt without cancellation; unavailable inventory stays unknown/HOLD; a delayed incomplete envelope preserves an attributable checkpoint without launching validation; original Ctrl+C, cancellation, and release/identity controls remain decisive. Compilation succeeded. No native macOS/Python 3.15 or live OpenCode/provider rerun was performed. The 38 passing cases are focused regression evidence, not proof of completion of the modern-target run.


### Modern-target follow-up: stop and resume (2026-12-19)

The operator resumed batch `b-9d6df37dea8b42958a44ba81c34b0242` on the corrected controller, requested Ctrl+C around +14.5s, and the command returned at +18.0s with `HOLD | work still running | private runtime active | DIRECTED_WRITER_ACTIVE`. The operator then deleted the unresolved checkout and terminated the remaining supervisor PID 50514 manually; the subsequent pathname-filtered process list was empty. This establishes loss of the journal and disappearance from that filtered list, not verified shutdown of every descendant. The post-resume stop journal and HTTP responses were not retained; the exact cancellation outcome cannot be reconstructed.

The controller had a second defect: the stop/release path rejected a positive writer sample immediately after cancellation, even though a 204 is not proof of exit. A recorded stop also suppressed all subsequent cancellation reconciliation, including jobs never attempted before an interrupted inventory. The fix keeps the lock for a bounded cleanup drain independent of the engineering deadline. A verified PTY helper with live descendants or a running inventory is positive work; invalid evidence remains a blocker. Ordinary resume of an unfinished recorded stop verifies the same generation and resumes cancellation inventory and drain without replay of any attempted POST. It may cancel a verified not-yet-attempted job, not a foreign job. Successful release returns HOLD with the original effect for separate prompt reconciliation. A still-live or unverified process after the bounded drain remains HOLD; do not delete the checkout or claim success, edit native state, or kill unrelated processes. No change to OpenCode or acceptance authority.

**Verification.** The final focused selection ran 25 tests in 57.789s on Linux/Python 3.13 with a scratch-only process identity/family adapter; all passed. It covered a live shell job after terminal idle on run and on resume of the older HOLD, delayed native job and PTY drain after cancellation (including a lost cancellation response), continued cleanup of a saved stop with interrupted inventory, refusal to replay attempted POSTs, rejection of changed session/job identity, explicit resource caps, unavailable inventory, incomplete terminal reports, verified stop before a separate checkpoint recovery, startup child checks and transport recovery. Compilation passed. Two additional PTY tests requiring actual Unix sockets were blocked by the execution sandbox; do not count them as passed. No actual macOS/OpenCode replay or proof that an uninterruptible native child can be stopped was available.

## Directed recovery hardening (2026-12-19)

The recovery changes were developed separately from the run on
`8c9e1739610db6fda44b3f59c71fee2fed7a03df`. The [subsequent HOLD snapshot](#ac31884-finding-id-hold-2026-12-19)
records that original controller revision. It cannot establish how the new
recovery code behaves on the operator's Mac.

- Persist the actual validation wait observation and immutable evidence before
  constructing and linking the receipt. Recover the original receipt without
  starting another recipe after either persistence cut; retain HOLD on conflicting
  evidence or binding drift. The window before the durable actual exit observation
  remains unresolved. Archived status is never a substitute for wait.
- Bound routine native polling to the exact current prompt's message interval;
  retain mandatory, fully correlated native export before authority-bearing
  completion. Missing/contradictory identity is not acceptance.
- Retry only transient read failures during an already journaled stop and only
  within its existing bound; do not repeat the stop effect. Status independently
  describes job inventory, shell output and validation process/stream observations
  without asserting writer release or revealing raw output.

Verification is on disposable Git/SQLite fixtures, loopback protocol tests and
local subprocesses under Linux/Python 3.12, with scratch-only macOS identity
adapters where required. Native message paging (11), transport recovery (9),
supervisor stop lost-read scenario (1), validation receipt fault controls and
recipe-tamper recheck (4), foreground independent-lane interrupt (1) and public
status scenarios (3) passed. The 37-case validation/promotion/recipe selection
initially had two errors: one post-execution copied-recipe tamper regression
corrected and rechecked, and one subprocess adapter inheritance failure rechecked
with an inherited adapter. The broader recovery/foreground/readiness selection
(58 cases) was not green in this environment: one skipped and 13 failure/error
records (including two subtests of one case); reboot cases hit
macOS-specific filesystem/process assumptions, and foreground children did not
inherit the first adapter. The entire 21-case foreground selection subsequently
passed with the inherited process adapter, including actual subprocess interrupts.
Do not interpret this as a production-platform pass.
The Linux adapters are not part of the product. Actual macOS/Python 3.15,
crash-before-observation, persistent ambiguous runtime teardown, full export
resource growth and wanted-update endurance are still unqualified (see plan
phases 4–5). No acceptance or validation policy was relaxed.

## ac31884 finding ID HOLD (2026-12-19)

**HOLD at IMPLEMENT.** The collected batch `b-48947b02e43247cf8bc1930788928cbd`
ran on ForkSync [8c9e173](https://github.com/DmytroOrlov/forksync/commit/8c9e1739610db6fda44b3f59c71fee2fed7a03df).
The upstream interval from `2a8604c` to `ac31884` contained 6,790 commits.
F0 was unmeasured. Both `dev` and `test-ac31884` remained at `61ff932d`.

| Observation at collection | Evidence |
|---|---|
| Work | 13,207.5 recorded active seconds, 15 turns (13 IMPLEMENT and two independent readiness reviews), 13 journaled checkpoints including the draft |
| Review | First review raised eight blocking findings. IMPLEMENT marked those eight addressed. The second review raised three more, on picker exchange, send admission and stale sidecar observations. All eleven still required independent closure. |
| Worktree | Clean at [82d3aaad](https://github.com/DmytroOrlov/opencode/commit/82d3aaad2ad762898be7542f74927734b417789d), tree `d00f64dabf960f00bb8866326f245856e1d072e9`. Its parent `d797eb5c` was the previously shaped candidate. |
| Release | The last prompt and checkpoint effects completed. No pending effect or observed lock owner. The controller reported work stopped and its private runtime idle. |
| Delivery | Zero controller validation runs, no readiness PASS, final ACCEPT or promotion. The published work branch preserves a provisional checkpoint. |

The last report requested `ready_for_acceptance`. Comparing its
`findings_addressed` with the dispatched `open_findings` gives ten exact
matches. The first review's `F2` acquired an extra `bd` in its turn ID.
Both reviews had a local `F2`, so matching the suffix would be ambiguous.
The controller rejected the claim with `DIRECTED_RESULT_INCOMPLETE` and
preserved the attributable changes before surfacing the HOLD. None of the
claims in that invalid result changed the finding states.

The operator's local tracking push occurred after the HOLD. A later GitHub
push made the same checkpoint visible in the fork. Neither push carries
the controller journal. [Recovery](quickstart.md#resume-a-held-update)
uses the original checkout and batch. A fresh IMPLEMENT result must cite
the correct IDs, followed by review of the actual candidate, complete green
validation and independent final ACCEPT. This snapshot establishes no later
resume outcome.

**Provenance.** The supplied HOLD archive had SHA256
`06527f7cdb371cc249dc58300132ab01392ace386ca661d7f298ee14127fd41e`.
All 150 manifest entries matched their SHA256 values. Its evidence index
reported 123 verified references. The journal and Git observations were stable
across collection. The private archive, global OpenCode database and credentials
are outside this repository.

**Regression scope.** [The disposable regression](../../tests/directed/test_findings_loop.py)
at [994ea24](https://github.com/DmytroOrlov/forksync/commit/994ea24e380c7768eca9b5c96da9ec29bb164b77)
uses an unknown reference with an empty finding set. It exercises checkpoint
preservation, local tracking push after release, evidence reuse and a fresh
response through validation and promotion. It does not exercise two review
rounds reusing the same local IDs. The [subsequent regression and short
references](plan.md#finding-reference-follow-up) cover that case in a
disposable repository. The original live HOLD remains a separate observation.

## ac31884 resumed stat-only HOLD (2026-12-19)

The same batch resumed on ForkSync `56e9843b`; IMPLEMENT cited all eleven
findings with valid identities. Three complete controller-owned validations
ran, with cleanup reconciled. All three exited 1. The new shaped checkpoint
[`f1c5c1e8`](https://github.com/DmytroOrlov/opencode/commit/f1c5c1e8c9632129f584230718191eba0c0cfcc3)
has sole parent `ac31884`; relative to the previous HOLD, only six added
lines in `packages/server/src/fetch.ts` differ.

| Native receipt | Candidate | Seconds | Red lanes |
|---|---|---:|---|
| `06a527a2` | `cba3ca9b` | 1259.2 | client, tui |
| `66e43e30` | `cba3ca9b` | 1430.5 | core, server, cli-rs-machines-deep |
| `b991a2f9` | `f1c5c1e8` | 1324.4 | sdk, tui |

The second red profile led to a fork-specific server TLS verification fix;
the server lane passed in the third profile. Evidence-only IMPLEMENT turn
22 (`7520c5ad5a3a49d39656fa96bcc65796`) recorded focused SDK/TUI outcomes
and requested the existing same-tree retry. It returned
`ready_for_acceptance`, no blockers, and all eleven addressed findings.
Raw focused evidence shows SDK 27/27 and 59/59 green and the TUI home file
17/17 green, but both full TUI focused runs in turn 22 had one failure
each. The report's additional 1902/1902 full TUI pass was actually in
turn 18, on the earlier candidate `cba3ca9b`. The current reviewer must
not treat that pass as fresh evidence on `f1c5c1e8`. The shell pipelines
also returned zero despite failing child tests; retained test output and
the receipt, not shell status alone, establish outcomes. A focused pass
does not establish full-profile acceptance or prove failures are upstream.

The terminal prompt effect recorded identical before/after branch, HEAD,
tree, index identity, empty porcelain status and no content changes or
operation markers. The sole difference was
`worktree_matches_index: true → false`. With optional locks disabled,
`git status` sees identical content after an in-memory stat refresh while
the separate `git diff-files --quiet` can return 1 because that refresh was
not persisted. A disposable touched-but-identical file reproduces the
contradiction; the controller wrongly attempted assignment attribution and
raised `GIT_ASSIGNMENT_EMPTY`. The later collected Git probes were clean.

The correction uses the worktree column of the same porcelain observation,
without writing the index. A narrowly scoped resume path reconciles the
completed evidence-only turn when the exact clean candidate, completed
effect, report, focused evidence and red validation receipt still match.
It retains the original incomplete classification and blocker as
reconciliation metadata, does not resend IMPLEMENT, and invokes the
ordinary same-tree retry gate and independent readiness review.
Dirty work, tampered evidence, a rejected readiness review or a consumed
retry cannot authorize validation or promotion. No test coverage or full
profile acceptance obligation is removed.

At this HOLD the journal recorded 19,388.5 active seconds, 22 turns, 14
checkpoints, three validations, 11 findings awaiting final closure and
no pending effect. Source and destination remained at `61ff932d`.
The three validations accounted for 4,014.1 seconds of the 6,181.0-second
resume (65%); CLI-RS machines deep alone consumed 558–635 seconds per
profile. These measurements support targeted engineering checks and
cache work, not removing mandatory lanes from final validation.
One same-tree retry remains on the new candidate. Final ACCEPT and
promotion are still unobserved.

**Provenance:** Incremental archive SHA256
`d52ae4ae323a68b4bc0b0b46552a02322d3a267bc390d7c165df2b8f6a531add`;
90 manifest entries verified, 63 new verified references and 123
references to the preceding verified bundle. The journal and checkout
were stable during collection. The [Git regression](../../tests/git/test_draft_engine.py)
and [directed recovery regression](../../tests/directed/test_first_run.py)
use disposable repositories, not the live macOS runtime.

**Verification:** The targeted Git and directed regressions pass, including
recovery after a tracking-ref update, refusal of dirty work or changed
evidence, and an independent readiness HOLD without another validation.
The broader 107-test Linux fixture run had 101 successes, one existing
skip and five failures/errors. All five reproduce at the unmodified
`56e9843b` baseline in this environment (measurement subprocess, reboot
and runtime/database observation); no live macOS qualification follows
from this run.

## ac31884 assisted acceptance (2026-12-20)

This updates the [December 19 observation](#ac31884-resumed-stat-only-hold-2026-12-19).
The operator's subsequent journal audit for the same batch and the final
`accepted — done` result establish completion. The destination
[`test-ac31884`](https://github.com/DmytroOrlov/opencode/commit/f1c5c1e8c9632129f584230718191eba0c0cfcc3)
contains the accepted candidate. F0 was unmeasured.

| Observation | Recorded outcome |
| --- | --- |
| Work | 24,137.9 recorded active seconds, 23 IMPLEMENT and 8 ACCEPT turns, 14 checkpoints including the draft |
| Readiness | Turn 12 raised eight blockers. Turn 14 found three residual cases. Turn 17 passed readiness. |
| Validation | Six runs, five complete and one partial. The last complete receipt recorded exit 1 with a red `packages-tui` lane among 45 entries. |
| Disposition | Operator supplied comparison evidence and authorized inherited-failure review. Independent final follow-up passed at turn 31 on the same candidate. The original exit remains red. |

The [published product series](https://github.com/DmytroOrlov/opencode/commit/a94a293422cd7d71cb9a6a1b6ccb8ba8b122afb7)
has the same packages tree, `195c49d1405772555bcbdda004d7acd717a6980e`,
and different validation infrastructure. The receipt cannot be transferred
to a later recipe or repair. Later review identified missed behaviors in
managed admission, browser selection, event delivery and Rust AI.
The operator's hands-on time was not measured. This assisted recovery
leaves T031, SC-005 and SC-006 open. See the
[retrospective and proposed evidence experiment](../../docs/v0.2-experiment/opencode-migration-lessons.md).

## Git evidence for runtime changes (2026-12-20)

The [assisted acceptance](#ac31884-assisted-acceptance-2026-12-20)
exposed two independent gaps. An old check may live outside every documented
owner, and a second implementation may appear while every original owner
survives. A third risk is mistaking a new explanation for an approved exception.

Both roles now receive a pointer in `batch-state.json` to a bounded
`git-evidence.txt` receipt. The four pins are U0, F0, E and C. C is the
dispatch checkpoint for IMPLEMENT and the shaped candidate for ACCEPT.
Future T remains separate. Four read-only tree inventories suffice without
walking history or repeating merge previews. The invocation manifest binds
the digest. A new dispatch replaces the same locator name, while pending
dispatch recovery uses the recorded invocation and historical receipts survive.

The view ranks upstream directories by exact-path churn, resolves original
topics against F0, independently highlights test-like paths in the fork delta
and prioritizes changed AGENTS.md files in E to C. Each section reports
omissions. Full object IDs distinguish absence from identical content.
Use the pinned Git commands for arbitrary paths and exact hunks. A new line
can describe an old limitation. Determine actual behavior and permission
independently against the applicable frozen contract. No signal changes
scope, validation policy, F0 qualification, findings or promotion.

A read-only local diagnostic on the four historical trees above found
all 33 missing test-like paths in the fork section, including 10 private
additions. None belonged to the resolved F0 map. S6 retained zero of five
paths at C and S1 retained nine of nine. The directory view showed 302
additions in Rust AI and 4,839 additions, 439 removals and three edits in
Desktop. The E to C hunk for Rust AI guidance added line 26 in an existing
file (0d9fddf9 to 0639c54c). The view occupied 55,640 bytes. Five local
preparations took 134–166 ms each (median 139 ms), including Git reads
and serialization, excluding receipt publication and model consumption.
This diagnostic used Git object reads only. It did not replay the migration.

For the next authorized wanted update, distinguish first-submission misses,
independent catches, escaped defects and false holds. Use existing records
for operator minutes, full-profile repeats and total effort through repair.
Record unknowns explicitly. These local controls establish discoverability
only. T031, SC-005 and SC-006 remain open.

## Recovered native transport error misclassified as HOLD (2026-12-21)

The target `9b31adad` run on ForkSync `bb514b5e` stopped after
1,497.7 seconds with `DIRECTED_TURN_INCOMPLETE` despite a successful
native turn. The retained export has one intermediate `provider.transport`
error (WebSocket data timeout), 160 subsequent assistant messages, 232
completed tool events and a final `stop` assistant with a valid
`ready_for_acceptance` envelope. Its correlated terminal idle outcome is
`succeeded`. The journal committed the attributed work at provisional
checkpoint `5a9e0bead4`; the original source and destination were unchanged.
No full validation or independent ACCEPT had run.

The fault was ForkSync's reduction of all historical assistant errors into
a terminal failure. The runtime already recovered within the same prompt;
ordering another prompt or requesting operator intervention is not recovery.
Treat an earlier failed attempt as retained evidence, not a failed turn,
when the same attributed turn reaches successful idle after a non-error
final assistant. A failed/interrupted idle or contradictory final assistant
error still fails. Prompt correlation, identity, terminal completion,
quiescence, export, checkpoint, result and acceptance gates are unchanged.
The original incomplete record remains immutable; ordinary resume can reuse
the already recorded checkpoint and report.

The retained native export reproduces the old classification and parses as
ready for independent acceptance with the corrected classifier, without
replaying a paid model or a Git mutation. The regression exercises both
terminal classification and the normal controller flow through readiness,
validation and final acceptance. This is a real autonomy failure: the
controller must not undo the executor's demonstrated recovery. The result
is not evidence that the actual migration has passed validation or ACCEPT.

## Empty terminal transport failure after repair (2026-12-21)

The same run resumed, completed IMPLEMENT and independent readiness, and
retained one complete red native profile (core, SDK and server lanes).
A subsequent IMPLEMENT reported focused recovery evidence on the unchanged
candidate. The next readiness call ended after 1.7 seconds with
`provider.transport` (WebSocket closed with code 1006), one empty failed
assistant record, no tool events, a correlated failed idle and verified
quiescence. Its effect was completed, with an unchanged workspace and no
pending effect. The 2,413.3-second foreground HOLD therefore followed
successful engineering, not 40 minutes of failed model work.

Reuse the existing bounded provider retry path for this empty terminal
transport failure. Keep the failed turn/export, exact Git/workspace checks,
writer reconciliation and budgets. A new correlated model turn can consume
provider resources even without visible output from the previous call; do
not replay an unresolved request or retry a turn after text or tool work.
The retained transcript reproduces eligibility, while negative controls
reject partial text, tool work, multiple assistant attempts, interruption
and unrelated errors. Target and current upstream WebSocket transport and
pool blobs were identical; no specific upstream correction for this
incident was established. The actual full validation and final ACCEPT
remain outstanding; the 99% autonomous outcome is not established.

## 9b31adad IMPLEMENT report HOLD (2026-12-21)

**Observed on the operator's Mac.** The operator approved
`forksync directed run --target 9b31adad77 --destination test-9b31ad`.
Batch `b-4ca084b1910b461089adf8077e13a861` used `opencode-go/muse-ember-1.1#max`
with `build` for IMPLEMENT and `plan` for ACCEPT. The archive records a clean
ForkSync source checkout at [31f9f6b](https://github.com/DmytroOrlov/forksync/commit/31f9f6b162ea4a29f71fbcd14720a4a011fd39b2).
The code references and replay below use that revision.

| Boundary | Evidence at collection |
|---|---|
| Input | U0 `ac31884e0c86bb879844f2832257c6fa8d503314`, F0 `a19d5e2ca252ca51a1f1afb653d2ed9327329e69`, E = T `9b31adad77abef9b98e00ac0453dd05cc91c4e41`. F0 measurement deferred. |
| Work | Draft `2545783790eb90e553b7a7d892f01bf364a55b23` had 12 conflicted paths. The controller recorded 27 path changes and a clean worktree at checkpoint `c5d652ccd98dd24abf380a54af2bb0a03a78bc68`, tree `339ce71aeb9514ec82f8a034efd23c2e9a16cff3`. |
| Native turn | 167 `tool-calls` assistant messages followed by one `stop` assistant. 212 tool events, 43 text parts, no assistant error. Correlated idle `succeeded` and confirmed quiescence. |
| Journal | All seven effects completed, including prompt and checkpoint. No pending effect or lock owner observed. One charged IMPLEMENT. The batch recorded 1,486.3 active seconds. Work stopped, private runtime idle. |
| Disposition | `DIRECTED_RESULT_INCOMPLETE`, turn `incomplete`, `result=null`. No proposal was applied. No candidate was shaped. Readiness, controller validation and final ACCEPT had not run. Both `dev` and `test-9b31ad` still pointed at F0. |

The terminal reported `one terminal fenced JSON result is required` and
`Next: review the retained evidence`. The final assistant ended with one
bare `forksync-implement-result/1` object requesting `ready_for_acceptance`.
The [prompt footer](https://github.com/DmytroOrlov/forksync/blob/31f9f6b162ea4a29f71fbcd14720a4a011fd39b2/src/forksync/directed/results.py#L567-L571)
asked for a fence and displayed the field layout without one. The original
report reproduced the rejection. Wrapping only the final object in a JSON
fence on a copy passed the [same IMPLEMENT parser and field checks](https://github.com/DmytroOrlov/forksync/blob/31f9f6b162ea4a29f71fbcd14720a4a011fd39b2/src/forksync/directed/results.py#L54-L126)
with the proposed `seams` text intact. The [R5 contract](#r5-operation-result-envelope-instruction-bodies-unchanged)
required the fence. Rejection preceded the IMPLEMENT field checks.

The claim still needed review. For example, the focused recipe reported
exit 1 for `packages/client`, `bun run check:generated`. The shell continued
through a Git status pipeline and returned 0. A later green check ran in
`packages/protocol`. These observations establish neither a candidate defect
nor a successful rerun of the client check. They did not cause this HOLD.

**Separate runs at this target.** The evidence covers at least four stops
across three batches. Batch `b-ad015ece` had an unresolved validation writer
or process exit on a different F0. Batch `b-a8720e15` first encountered a
[recovered transport error](#recovered-native-transport-error-misclassified-as-hold-2026-12-21)
and later an [empty failed readiness call](#empty-terminal-transport-failure-after-repair-2026-12-21).
Here the native turn succeeded without any transport error. Counting all
four as one failure mode would hide the different recovery decisions.

### What the replay established

The public CLI ran against disposable Git repositories and journals with
`ScriptedNative` and a fixture recipe on Linux, Python 3.13, using a test
adapter for macOS process observation. The incident replay preserved the
report bytes, assistant text boundaries and finish reasons. It substituted
one fixture edit for the private migration. No live batch was resumed.

* Three independent runs from the same reproduced HOLD each dispatched a
  fresh writable IMPLEMENT on `resume`. A corrected report left the tree
  unchanged, repeating the bare answer held again, and another edit changed
  the candidate tree. The original turn stayed `incomplete`. Its exact
  rejection was absent from the next prompt and cleared from current batch
  details after progress. The original report remained available.
* The selected 56 existing tests passed. A separate 19-case experiment
  found eight differences from the proposed criteria below. It counted the
  incident once and varied the final review in 18 controls after successful
  fixture validation.

| Input to the experiment | Result on `31f9f6b` | Cases |
|---|---|---:|
| Bare IMPLEMENT, bare final ACCEPT, or a diagnostic JSON block in an earlier step before a valid final PASS | HOLD | 3 |
| PASS in a failed or tool-calling assistant followed by an empty final assistant, or a fenced result split across attempts | Local test destination advanced | 3 |
| Bare HOLD with missing evidence followed by fenced PASS in the same final message | Local test destination advanced | 1 |
| Export moved the text to an earlier assistant while preserving assistant IDs and aggregate text | Local test destination advanced | 1 |
| Normal final PASS or a valid final PASS after an empty failed attempt | Local test destination advanced | 2 |
| Empty result, two fences, trailing text, duplicate key, wrong candidate or purpose, explicit HOLD, terminal error or failed idle | Destination unchanged | 9 |

The five disputed advances were synthetic. Their reachability on the live
provider remains open. The operator's branch never advanced in this incident.
The mixed bare/fenced case tests a proposed ambiguity rule. The historical
contract recognized only the fenced result.

[Turn classification](https://github.com/DmytroOrlov/forksync/blob/31f9f6b162ea4a29f71fbcd14720a4a011fd39b2/src/forksync/runtime/session.py#L623-L696)
uses the last assistant for terminal failure but joins text across all
assistants. [Export verification](https://github.com/DmytroOrlov/forksync/blob/31f9f6b162ea4a29f71fbcd14720a4a011fd39b2/src/forksync/runtime/session.py#L1261-L1273)
compares that aggregate. Both [initial parsing](https://github.com/DmytroOrlov/forksync/blob/31f9f6b162ea4a29f71fbcd14720a4a011fd39b2/src/forksync/directed/controller.py#L1654)
and [review verification](https://github.com/DmytroOrlov/forksync/blob/31f9f6b162ea4a29f71fbcd14720a4a011fd39b2/src/forksync/directed/controller.py#L2142)
consume the same text. Substituting only `_terminal_turn` from `bb514b5`
blocked the failed-attempt PASS but also rejected the genuine recovered
transport turn from the earlier batch. Both versions classified the real
`4ca084b1` native turn as successful.

A local experiment separating the terminal source and accepting either
representation met all 19 proposed checks. It did not exercise historical
batch recovery or establish live runtime behavior. No implementation or
contract change was adopted. See the [coordinator retrospective](../../design-history/forksync-decision-retrospective-2026-12-11.md#a-stored-checkpoint-was-mistaken-for-a-recovery-plan-2026-12-21)
for the disputed assumptions and open review.

**Provenance.** The private archive `forksync-hold-4ca084b1-20261221T135804Z.zip`
had SHA256 `b9fe1d4458d853cc0b7143061f613795ddb90f92d234b89ba5a373463e014ab7`.
All 15 receipt digests matched. Turn `d522eaf25a2d4e0580ddfeed07b5ba55`
had report SHA256 `0c7e1f3d389e6e17d9bbec4158cdeaced16aff40b50608f4eac9d25db546f8c5`.
The operator reserved the checkout and journal for a future recovery test.

## Directed decision qualification (2026-12-21)

The earlier [9b31adad report HOLD](#9b31adad-implement-report-hold-2026-12-21)
remains historical evidence. This qualification used the supplied terminal
bytes and disposable repositories. The original checkout, database and
migration were left untouched. The reviewed implementation was `31f9f6b`.
The development tip `79266f9` added the incident documentation. Before
changing the gate, new public CLI tests against that implementation produced
23 failing attribution and continuation subcases and four further failures
covering mixed decisions, bare implementation and both unsupported re-votes.

### Exact response

The supplied 3,464 UTF-8 bytes had SHA-256
`6309ddabb699929da56186af6b101dd8b5b47ac8ea57599fc9d31dbb0e32f65e`.
The old fence contract returned `DIRECTED_RESULT_INCOMPLETE` on both the
terminal response and a synthetic aggregate. Fencing the whole response
also failed. Fencing only the object reproduced the claim.

The new paragraph form identified bytes `[1994,3464)` with SHA-256
`705acdc14f0c56d2efe1803cd0ae5648fa0ccd467cd725f01af75095f4493c14`.
All fields compared equal, including the seams proposal. A separate
`--target` run used that exact terminal text in a synthetic interval of
168 assistants, 43 text parts, 212 tools and three synthetic events.
A disposable edit reached the retained tree and local destination after
IMPLEMENT, independent readiness, one complete green fixture profile and
final ACCEPT. No format-only request was issued. The historical database
cannot supply missing independent part boundaries. A disposable legacy
null claim remained rejected through resume and supplied no proposal.

### Failure matrix

The before column combines the reproduced CLI failures above with the
owner's historical native and masked-exit experiments. The after column
uses the current controller. A blocked readiness case launched zero
unauthorized children. A blocked final case preserved the real fixture
destination and original accepted pair.

| Condition | Before | After |
|---|---|---|
| Failed transport assistant with PASS, then empty stop | Advanced | Empty terminal result rejected |
| PASS and read call, then empty stop | Advanced | No decision from tool step |
| Fence split across a read or a length continuation | Advanced in both | Both incomplete |
| Decision split across independent parts | Advanced | Incomplete, no joining |
| Final length, tool-calls, empty finish, interrupted, content-filter or unknown finish | Advanced | Ineligible source |
| PASS, idle, background wake and HOLD | Advanced | Earlier permission withdrawn in immediate and delayed cases |
| HOLD, idle, unsolicited PASS | Earlier negative held | Both retained, no permission from unsolicited output |
| Material append after export or intent, at readiness or final | Advanced | Prelaunch stop or unchanged CAS tip, fresh independent review required |
| Identical aggregate relocated between assistants | Advanced | Conflicting export retained, prompt stays pending |
| Completed tool exported running | Advanced | Execution mismatch blocks progress |
| Different actual user text with unchanged metadata | Advanced | Correlation rejected |
| Bare objection competing with fenced approval | Advanced in mixed case | Both orders and duplicate decisions rejected |
| Unexplained PASS after readiness or final HOLD | Advanced | Outstanding veto blocks both. An explicit supported explanation can reuse the receipt |
| Shell zero hiding a failed child under a pipeline or command chain | A second full run could start | One full run retained. Masked checks and unbound citations cannot authorize a repeat |
| Earlier diagnostic JSON or failed assistant followed by a complete decision | False HOLD in competing-text controls | Eligible terminal answer used |
| Bare IMPLEMENT or final ACCEPT | False HOLD | Accepted with the ordinary three controller turns and one run |

Duplicate keys, malformed values, missing fields, trailing prose, stale
references, wrong purpose, candidate, scope or model, ambiguous closure,
lost exits and unresolved writers remain negative controls. Controller
recovery retained the original prompt across lost acknowledgements and
crashes at initial capture, export, checkpoint and correction intent.
The expected old destination requires the full current gate. The intended
new value reconciles once. A third value blocks. Tests also injected
activity inside validation preflight before child creation.

### Native and repository evidence

The [opt-in native procedure](testing.md#decision-qualification-on-a-disposable-checkout)
used OpenCode `0.0.0-dev-202612202307`, SHA-256
`77af6ff6836135ba090a07c3ebaf36687553dc0c8706baf719ca6b210d8ff5af`.
Both test methods passed. The controller method exercised ten cases
through the real HTTP session and export interfaces. A temporary isolated
profile and loopback scripted provider supplied the replies. Fixture
supervision replaced normal installation startup and reattachment. No
recorded message or export was edited. Initial fixture runs exposed a
disconnect race and a missing ordinary final reply for the bare IMPLEMENT
control. Flushing the SSE delta, observing it before disconnection and
correcting the script made the intended sequences reproducible.

| Native scenario | Provider requests | CLI exit |
|---|---:|---:|
| Disconnect, read step, read split, length split | 4 each | 3 each |
| Tool-calls finish without a call | 3 | 3 |
| Immediate and delayed background completion | 5 each | 3 each |
| Earlier diagnostic JSON | 4 | 0 |
| Bare IMPLEMENT and bare final ACCEPT | 3 each | 0 each |

The ordinary gate used Python 3.15 with Telegram and live provider opt-ins
disabled. Methods from unittest discovery ran in isolated processes.
The first 314 methods included 281 directed, 20 shared session and 13
Git draft tests. Six failed on the first pass. The evidence comparison
was still being implemented, two first-use tests imported an intermediate
objection signature, the paging fixture lacked actual prompt text, the
safety guard blocked a verified instruction-removal checkpoint and an
unrelated export was treated as conflicting execution. Each passed after
correction. Six later controls ran separately. Across the final inventory,
285 of 287 directed methods passed, including four deterministic grammar
methods and 18 decision-source and recovery methods. Two existing skips
concern the live operator profile and a concurrent writer violating
exclusive ownership. All 33 shared methods passed. Counts include focused
reruns once per method. Native qualification is separate.

The run demonstrates protocol behavior, recovery and local delivery on
fixtures. It provides no Ember success frequency, pricing, project semantic
qualification or evidence of 99% autonomous delivery. The next unit of
measurement is a real approved wanted update, including any assistance
and subsequent defects. Keep the assisted ac31884 outcome and the later
reported omissions visible.

## Decision finality after 9ac31f2 (2026-12-21)

The review exposed a flaw in the admission argument. Even checking ACCEPT
last leaves time for another native event before launch or CAS. An idle
HTTP reply does not exclude future work. The existing supervisor can end
the authorized writer, but its clean exit alone says nothing about work
completed between the final read and that exit.

At OpenCode `a19d5e2c`, the [event transaction](https://github.com/DmytroOrlov/opencode/blob/a19d5e2ca252ca51a1f1afb653d2ed9327329e69/packages/core/src/bus.ts#L403-L471)
updates the projection and aggregate sequence together. The
[session drain protocol](https://github.com/DmytroOrlov/opencode/blob/a19d5e2ca252ca51a1f1afb653d2ed9327329e69/packages/core/src/session/doorbell.ts#L9-L28)
persists pending wakeups and execution claims across restarts. These
properties support [closing the private generation](data-model.md#closing-the-private-generation).
Only ForkSync may dispatch to these sessions and write the checkout.
If another party can independently restart an owned session, the shared
database and HTTP API cannot enforce this guarantee. Such use needs an
exclusive session mechanism or an isolated runtime. Unsupported storage
blocks the operation. Ordinary work in other sessions can continue.

### Counterexamples

The [controller tests](../../tests/directed/test_decision_integrity.py)
reconstruct the reported cases from their descriptions on disposable Git
repositories. The prior column records local failures at `9ac31f2`.

| Case | Prior behavior | Corrected behavior |
|---|---|---|
| Inline label, indented HOLD, then fenced or bare PASS | Both advanced | Both incomplete. JSON whitespace leaves the objection visible |
| ACCEPT continues while IMPLEMENT is being checked | Child started or destination advanced | Zero launches at readiness. At final review the single existing run remains and the destination stays at F0 |
| Same prompt and assistant IDs with a different request hash and HOLD | A clean reread advanced on resume | Conflicting read retained. Resume refuses without a new dispatch |
| Earlier readiness rewritten inside the final export | Advanced with the original readiness ID | Prior interval differs. Review cannot authorize delivery |
| Competing claims or HOLD with invalid seams, followed by unexplained PASS | Both advanced on resume | Rejected result stays null. An outstanding objection blocks the second vote |
| Real `grep` on a missing file followed by shell negation | Exit 2 then shell exit 0 led to two full runs | Negated command ineligible. Only one run |
| Open finding aliases | Lost role instructions | Both the required fields and the current short IDs appear once |

An additional upgrade test simulated a completed old prompt whose
contradictory read was still under `unmatched_exports`. Rechecking pending
prompts alone allowed the old permission to advance the branch. Checking
completed effects before admission stopped that case as well. A genuinely
unrelated read can still recover without POST, including when a short
message page needs a full export. The crash cases cover a linked read
before comparison and a terminated writer before stop confirmation.

The supplied [exact response](#exact-response) again produced the old
incomplete classification and the same new paragraph range, digest and
fields. The disposable replay used synthetic earlier messages, three
controller turns and one validation. The historical null result and
checkpoint remain untouched.

### Native evidence and limits

The [isolated procedure](testing.md#decision-qualification-on-a-disposable-checkout)
used OpenCode `0.0.0-dev-202612202307`, SHA-256
`77af6ff6836135ba090a07c3ebaf36687553dc0c8706baf719ca6b210d8ff5af`.
The session test checked the native last message and showed that creating
an unrelated session left its cursor unchanged. All 15 CLI cases used the
real launch supervisor, listener, database binding, HTTP client, stop and
successor, a local scripted provider and a fixture validation process.

* The earlier ten native cases retained their outcomes. Diagnostic JSON,
  bare IMPLEMENT and bare final ACCEPT delivered. The other seven held,
  including both real background shell wakeups.
* Two competing forms and malformed negative proposals held. A fresh
  unexplained PASS on resume hit `DIRECTED_VETO_OPEN` in all three.
* In two cases the harness submitted an extra authenticated request after
  the last live checks and waited for an actual HOLD and idle before
  shutdown. The controller detected changed events at both boundaries.
  Run and resume returned `DIRECTED_FINALITY_UNKNOWN`, with zero or one
  prior validations, unchanged destination and no pending effect. The
  initial harness omitted the run ID on resume. The corrected checks
  verified the actual batch.

Separately, two adapter fault injections changed a copy of the export
returned to the controller while the real server retained its original
history. Both blocked on run and resume with `AUTH_ATTRIBUTION_AMBIGUOUS`.
The experiment provides no evidence of spontaneous export corruption.
Stopping and restarting the server adds startup time and a changed cursor
can conservatively reject bookkeeping. The checks do not measure Ember,
real project acceptance or the 99% autonomy objective.

### Regression gate

The first pass covered 329 discovered methods in isolated processes.
Four tests assumed one generation, an exit without a final observation,
or a legacy validation journal with an active server. Their updated
fixtures check the exact successor and original stop records, distinguish
exit alone from verified closure, and reproduce the old journal before
testing recovery. All four passed on focused reruns. Three additional
methods exercise incomplete pages, an already completed old vote and
expiry of the active-time cap during shutdown. The expiry test initially
observed an extra launch. Charging time again at admission prevented it.

Across the final inventory, 297 directed methods passed, including five
grammar methods and ten decision integrity methods. Two existing skips
require an operator profile or violate exclusive checkout ownership.
All 20 shared session and 13 Git draft methods passed. This counts each
method once across the gate and targeted runs. Native qualification above
is separate. No real migration ran.

## Independent review of 2087cca (2026-12-21)

**Disposition.** Withhold approval for unattended promotion. A separate, operator-approved local experiment can still measure useful work if its output is independently checked before use. The [experiment proposal](../../docs/v0.2-experiment/coordination.md#proposed-next-update-2026-12-21) records the limits. No live migration was run in this review.

### Where complexity accumulated

Physical lines including comments and blanks, counted at the historical record and after each repair series. Paths below are relative to `src/forksync/directed/`.

| File | 79266f9 | 9ac31f2 | 2087cca |
| --- | ---: | ---: | ---: |
| controller.py | 2,460 | 2,752 | 2,891 |
| results.py | 575 | 844 | 890 |
| native.py | 1,088 | 1,088 | 1,123 |
| Total | 4,123 | 4,684 | 4,904 |

These files grew by 781 lines (18.9%) in two rounds of reliability work. At `2087cca`, Python files under `src/forksync` totaled 25,295 lines, including 9,250 in directed maintenance and 1,152 in its first_run.py. Directed tests totaled 10,356 lines separately. The controller file contained 64 method definitions. Size alone cannot diagnose fragility or individual performance.

The controller coordinates model dispatch, interpretation of session history, runtime shutdown, validation, recovery, budgets and Git promotion. One concrete interaction explains the concern. Stopping the private writer addressed late decisions, but added a fallible shutdown step after recording validation intent and before launching the recipe. Recovery can now encounter an unresolved validation during that step.

### Independent results and remaining risks

All 12 prior independent checks passed unchanged, including nine previously failing cases. A disposable replay of the [archived report](#9b31adad-implement-report-hold-2026-12-21) with adapted session metadata reproduced the report bytes and all result fields, including seams. The fixture completed in three turns and one validation. This establishes handling of the original formatting failure. The historical null result remains unchanged.

Of 16 new checks, nine controls passed and seven cases failed across five groups. In five cases both the local destination and accepted fork advanced. Two stopped with no way forward through the tested commands. Priorities describe consequences under the tested conditions. They do not estimate how often Ember or OpenCode produces those conditions.

| Risk | Reproduction and observed result | Evidence and relevance |
| --- | --- | --- |
| P0, partial history (2) | At 200 messages a changed readiness assistant blocked promotion. At 201 only its prompt fell outside the page. A clean export replaced the contradictory page and promotion succeeded. In a second case a partial export containing the earlier assistant and idle initially held, then a clean read on resume advanced without another model request. | Injected inconsistent adapter responses with production pagination. No spontaneous corruption observed. Missing context must not erase conflicts between known IDs. |
| P0, competing decision (1) | One assistant supplied a labelled HOLD followed by a fenced PASS. Splitting the first object just after its opening brace changed HOLD to acceptance with identical newline-joined text. | Synthetic part boundary. Check competing claims across boundaries without assembling a positive result across parts. |
| P1, rejected objection (1) | Uppercase HOLD with an assessment reporting a failed required negative test and empty missing_evidence was rejected. Resume sent no objection and accepted an unexplained PASS. Lowercase hold kept the veto open. | Plausible model formatting variation, reproduced with scripted text. Preserve the objection while leaving the rejected result null. |
| P1, prelaunch recovery (2) | Injected controller loss immediately before or after stopping the server, before confirmation. Zero recipe launches, one charged validation, repeated DIRECTED_VALIDATION_EXIT_LOST on resume. Retire required reconciliation. | Simulated interruption. Distinguish proven preparation from possible execution. Never infer a safe retry from a missing PID or exit. |
| P1, active budget (1) | Simulated 121 seconds elapsing inside the last receipt check under a 120-second cap. The new Git CAS still succeeded. | Simulated clock. The historical run had no active cap. Distinguish issuing a new CAS from reconciling an existing one. |

The earlier late HOLD following PASS was reachable on real OpenCode with a scripted provider. The [native qualification above](#decision-finality-after-9ac31f2-2026-12-21) records the fix. Independent controls with temporary SQLite WAL tables and a simulated runtime blocked changed owned-session sequences even with unchanged last IDs, tolerated unrelated activity and recovered after interruption before promotion.

The independent project run recorded 323 passes, two skips and seven environment failures out of 332 methods. Linux with Python 3.13.5 and macOS compatibility shims lacked the required socket permissions, pip for the wheel test and case-insensitive filesystem behavior. This review did not repeat the 15 native CLI scenarios on the supported host. Keep these results separate from the author's qualification.

### Why reconsider the repair cycle

Successive reviews found interactions outside the previous list even as all previous counterexamples passed. That pattern supports reviewing ownership and the number of recoverable states. It gives no basis for blaming the implementers. Treating every injected fault as an equal blocker for any controlled experiment would keep expanding the controller without measuring whether the product delivers a correct update. Retain the failures as regression evidence and assess their consequences separately from their reachability.

## Evidence and launch recovery after 2087cca (2026-12-21)

The supplied `forksync_review_2087cca.py` ran unchanged under Python 3.15.3
on macOS, with disposable repositories and Telegram variables unset.
At `2087cca`, nine controls passed and seven checks failed. Five failures
advanced both destination and accepted fork. Two left an unlaunched
validation charged and pending. The 200/201 comparison used ForkSync's
pagination client. The contradictory data came from the test adapter.

| Case | At 2087cca | Corrected behavior |
|---|---|---|
| Readiness prompt drops off the page, its changed assistant is still visible | HOLD at 200, acceptance at 201 | Both block. A consistent partial page can deliver. |
| Only earlier contradictory readiness messages arrive in an export | Missing turn, then acceptance on resume | The conflict survives a clean reread. No prompt replay. |
| Earlier inline negative object split after its opening brace, identical LF report | Later PASS wins | The competing claim blocks the decision and leaves an objection. |
| Uppercase HOLD with an assessment | An unexplained later PASS wins | The result remains null. Independent review sees the reason. Missing resolution blocks. |
| Controller loss before or after stopping the server | Zero launches, one charged run, lost exit | Zero charges during preparation. Resume verifies the stop and admits one validation under ordinary gates. |
| Active time expires inside last receipt verification | Destination advanced past the cap | No new CAS. At the unchanged old tip the controller closes the unused intent. |

### Additional controls

The [controller tests](../../tests/directed/test_decision_integrity.py)
exercise a single contradictory page on the first observation or at
shutdown, a crash between linking and checking it, and an export containing
only one earlier assistant. A consistent earlier fragment permits recovery
of the dispatched prompt. The partial-history comparison reuses the full
interval projection, including role/model identity, parts, finish and tool
state. It cannot authorize execution. A fresh full read must still pass.

The first fix exposed two more boundary cases. A retained successful
readiness parse from the old grammar could still authorize promotion
after an upgrade. The upgrade test isolated this by preserving the old
parse, validation and final vote and resuming before promotion. Rechecking
the recorded readiness decision blocked the mutation without another
model or validation run. Conversely, two retries after an empty provider
failure can have identical IMPLEMENT prompt bytes. Treating the request
hash as unique rejected these legitimate attempts. Known prompts now
require their own message ID, attempt ID, text and hash. An unrelated ID
cannot appropriate a known attempt.

The [launch tests](../../tests/directed/test_validation_gate.py) cover
both sides of the stop, exclusive streams already created, changed native
state during the interruption, loss immediately after launch authorization,
legacy intents missing a phase and actual child-exit loss. The first
three allow one launch. Changed native state prevents a launch. The last
three retain the charge and forbid replay. The budget check also covers
resume and retirement. Recovery of a destination already at the exact
new tip still reconciles the recorded CAS even after budget expiry.

### Historical incident

The [original terminal specimen](#directed-decision-qualification-2026-12-21)
still yields `DIRECTED_RESULT_INCOMPLETE` under the historical fence
contract. The 3,464-byte text under `forksync-text/2` yields
`ready_for_acceptance` at `[1994,3464)` with every field intact, including
`seams`. An isolated target run using that exact text, synthetic earlier
history (168 assistants, 43 text parts and 212 tools in total), a disposable
edit, scripted reviews and a fixture recipe delivered in three turns and
one validation. The historical batch remains untouched. Its null result
and checkpoint carry no new validation or promotion permission.


## Independent review of the accepted 9b31adad update (2026-12-21)

**Disposition.** The controlled real experiment proposed in
[coordination](../../docs/v0.2-experiment/coordination.md#proposed-next-update-2026-12-21)
has now delivered autonomously on the installed, later ForkSync revision
`946cf241486dd6f4d305ecc36a41e1547c6bc265`. This is positive product evidence,
not a general unattended-acceptance qualification. Retain the historical
counterexamples and the original b-4ca084b1 HOLD. Do not reinterpret its rejected
decision or change its checkpoint. The accepted update has consequential
behavioral-evidence and knowledge-publication gaps and a reported push-hook
failure. No new implementation, waiver, retry or release is authorized by this
record.

### Exact experiment and evidence

| Item | Observed identity or outcome |
|---|---|
| Batch | `b-90346009978c4f468665e876bbb7d922` |
| ForkSync | `946cf241486dd6f4d305ecc36a41e1547c6bc265`, clean source snapshot matching the collected remote main |
| U0 | `ac31884e0c86bb879844f2832257c6fa8d503314` |
| F0 | `a19d5e2ca252ca51a1f1afb653d2ed9327329e69` |
| E = T | `9b31adad77abef9b98e00ac0453dd05cc91c4e41` |
| C | [`77c811bea606711c3e7bee712cc48e617cae7b88`](https://github.com/DmytroOrlov/opencode/commit/77c811bea606711c3e7bee712cc48e617cae7b88), sole parent E, tree `14602161fb7630b9fd1dd6c4a69596cd0ed1acf1` |
| Runtime | OpenCode `0.0.0-dev-202612202307`, executable SHA-256 `77af6ff6836135ba090a07c3ebaf36687553dc0c8706baf719ca6b210d8ff5af` |
| Roles | `opencode-go/muse-ember-1.1#max`, build and plan, two independent sessions, not diverse models |
| Source / destination | Source dev retained at F0. New local test-9b31ad advanced to C; return-checkout effect observed that destination. The separately collected checkout was on dev. |
| Outcome | accepted/done; 19 completed effects; no pending effect, HOLD, resume, or operator intervention within this run after approval |
| Archive | Operator-supplied `forksync-migration-90346009-20261221T205143Z.zip`; all 366 entries in its SHA-256 manifest verified, 367 archive members, no collection warnings |

The plan deferred the initial full F0 measurement explicitly under FR-011,
required final exit zero and disallowed inherited-failure permission. Neither
F0 PASS nor F0 FAIL is established. The operator subsequently published
[test-9b31ad](https://github.com/DmytroOrlov/opencode/tree/test-9b31ad);
the remote commit was independently checked against C. The operator's
transcript records a failed pre-push hook followed by an explicit
`--no-verify` push. ForkSync only performed authorized local delivery.
The successful publication is not evidence of successful pre-push checks.
Preserve the original archive locally; use the operator's `cpf <bundle-path>`
convention when handing off new bundles. No archive, private session transcript,
or credential material is published with this historical record.

### Endpoint choice: direct is supported; the alternative comparison is open

There was exactly **one endpoint**, not two: two shaped candidates and multiple
checkpoints were internal to the same directed batch. The first-use
`directed run --target` path sets both endpoint and ultimate_target to the
operator's approved target in
[first_run.py](https://github.com/DmytroOrlov/forksync/blob/946cf241486dd6f4d305ecc36a41e1547c6bc265/src/forksync/directed/first_run.py#L1023-L1029).
The endpoint recommender did not participate in this run.

| Net Git facts | Count |
|---|---:|
| U0..T upstream commits | 290 |
| Paths changed by upstream | 1,208 (1,033 in Desktop) |
| Paths changed by the original fork, U0..F0 | 666 |
| Paths changed on both sides | 64 |
| Actual draft conflict paths | 12 |
| Full profiles executed | 1 |

E=T is the minimum possible number of endpoints and the observed route
converged: no intermediate accepted baseline was needed. The reviewer supports
the operator-approved direct choice for this experiment. The outcome also
supports direct-first economics: a fully accepted intermediate batch would
normally introduce another engineering/readiness/validation/final-review
cycle. The final profile here cost 1,297.096 s. This is a measured cost of
this profile, not a prediction for every intermediate endpoint. Neither the
globally cheapest route nor the best recommendation was proved; no alternative
endpoint preview or actual split migration was measured.

[The existing heuristic](https://github.com/DmytroOrlov/forksync/blob/946cf241486dd6f4d305ecc36a41e1547c6bc265/src/forksync/directed/endpoints.py)
uses first-parent history, net diffs, previews of three-way conflicts,
removed/moved paths, current owners, exposures changed again or deferred,
release boundaries, and a split minimizing maximum exposed fork paths and
repeat exposure. These are useful navigation and rework indicators, not
semantic cost or risk estimates. A clean merge or non-overlapping path can
still lose behavior: the native HTTP owner split in this very update is a
counterexample. There is no basis for a universal commit-count cutoff.

**Follow-up experiment, not a requirement to wait for a longer upstream
range.** In a separate clean F0 checkout with the complete original history,
compare the same U0/F0/T now through the existing evidence-only recommendation
path. Example (from that fresh F0 checkout, not the completed or held checkout):

```sh
forksync directed recommend --upstream ac31884e0c86bb879844f2832257c6fa8d503314 --target 9b31adad77abef9b98e00ac0453dd05cc91c4e41 --evidence-only --json
```

Inspect the target and several valid first-parent alternatives (release
boundary, before an ownership cutover, independent split; use repeatable
`--candidate` for additional commit IDs). Compare overlap, conflicts,
changed-again paths, deferred seams and actual old/new code owners. This
collects local Git evidence without an OpenCode turn or a migration. It
requires complete history and a matching clean baseline, which the archive's
four tree snapshots and aggregate patches do not supply. It has not been run
in this review. Do not retrospectively use the published C as the old F0.

If the previews make an intermediate route plausible, propose a separately
approved controlled comparison from the same F0 to the same final T with
equal behavioral obligations, comparable runtime/model/recipe and retained
work. For a split, count all intermediate batches, profiles, repeated
adaptation, human time, cost, and final semantic evidence. Accept independent
endpoints only through ordinary gates; do not loosen a gate to make the
comparison cheaper. Do not make multiple endpoint experiments mandatory for
every real update or add an automatic router. The unanswered research
question is total cost and quality at comparable coverage, not fewer
conflicting files in each sub-batch.

### Execution order and independent audit of the single full profile

| Operation | Active seconds | Result |
|---|---:|---|
| IMPLEMENT 1 | 942.720 | 146 tools; ready_for_acceptance |
| Shape 1 | — | `dd61e0472498125187e8a4dd6112b70a9129ce18`, tree `29ba7a1983a8fd223c373b4c9557796fdf688e2d` |
| Readiness 1 | 191.695 | 83 tools; two blocking findings |
| IMPLEMENT 2 | 434.400 | 11 tools; fixes addressed both findings |
| Shape 2 | — | C, second shaped candidate; repair diff against shape 1 confined to two files (+5/-22) |
| Readiness 2 | 20.921 | 5 tools; PASS on C, explicitly readiness only |
| Full validation | 1297.096 | Exact C; complete exit 0 |
| Final ACCEPT | 29.975 | 9 tools; PASS on the same C and receipt |
| Remaining overhead | about 29.304 | Git, runtime/session lifecycle, effects and promotion |
| Total | **2946.111** | **49 min 6 s**; 5 dispatched model turns, 1 charged full validation |

The first readiness was turn `ecbdb26a4b0e4b1ca21ddb6e74601ac2`.
The independent reviewer rejected a source-decisive loss of the managed
native HTTP guards before any full profile was launched. The two
`n.py --quick` no-command checks on shape 1 and C explicitly reported
"Preflight only" and "No tests run." They reviewed a 41-lane plan; they
are neither a first nor a second full profile. Other focused invocations
performed engineering checks and are not full-profile receipts.

Turn `ba49e9bb54de4f80a6bd626196955873` supplied readiness PASS after the
repair, on the exact C commit/tree/parent. The validation effect
`86061f5578624d50a5ee3eca6ce23bd9` binds that readiness ID, C, the approved
invocation and recipe. At both validation and promotion, before/after
SQLite device/inode and last-event/sequence observations of each owned
session were equal across verified private-server shutdown. The server was
restarted for final assessment without another engineering turn.

| Receipt audit | Independent observation |
|---|---|
| Native archive | SHA-256 `fd9ff2c832353a01e960d9af871430ccbbee0a733bdf10ead3d7480cdfb4f469`, verified; ZIP integrity passed |
| Recipe | F0 and C actual `script/n.py` both SHA-256 `3db8bd9fc9f4dea9b541b8ee0434af981035bb7e60f04ceb77c12929eed6a2a9`; candidate/authority checks matched |
| Validation authority | F0 and C both SHA-256 `6a66e0ea166e0e4d9b3619e578bf83529372d0a6a54f0affbde7e367058577a5` |
| Commands | 4 setup (init, fetch, exact checkout, frozen install), 41 selected lanes; all 45 recorded raw exits zero, every command source identity matches receipt, all 45 log hashes verified |
| Completion | execution_complete=true, pending=[], gaps=[], no command interruptions or cleanup errors, writers_reconciled=true, same before/after workspace digest |
| Scope | SELECTED_NATIVE_PROFILE_GREEN; six frozen NOT_RUN categories, no baseline exclusions or known-flaky quarantine, no new waiver |
| Final review | `fb5abba120f0452f8b7d581045c9628a`, same C and readiness ID; bound receipt, no validation_retry; inspected rather than edited candidate and checked clean state |
| Promotion | `75b83fadabeb4a629dcc18be15cc7847` bound to final review, receipt and closed finding IDs, local CAS from expected F0 to C; actual tip observed |

**Scheduling verdict: justified and correct.** This was the intended
one-full-profile path, not suppression of a required second profile or reuse
of a green result from the earlier defective candidate. No full F0 profile
was required upfront under the explicitly approved timing amendment; no
observed full-profile failure needed inherited attribution. The second
readiness's loose closing reference to F0 does not override that recorded
authority. The one full profile was executed only after the independently
reviewed repairs, and final judgment and promotion identify the same exact
tree and premises. There was no post-review source or recipe change.
A repeat of that unchanged successful profile would have consumed more
resources without curing its missing witnesses. FR-010/011/014, the
Constitution and existing gates call for applicable evidence, not repetition
for its own sake. Reuse the exact complete receipt for a separately approved
unchanged-candidate reassessment if all its material premises still hold;
new code, recipe, environment or material coverage premises must receive
the applicable new validation and independent final judgment.

**Semantic verdict is separate and incomplete.** The first readiness
explicitly requested a native stall-body runtime witness and specified a
source trace and observable retirement failure for the second finding. The later
readiness and final review closed them from source tracing, compile and
aggregate evidence without observing those decisive runtime scenarios.
This does not establish that a second identical full profile was needed.
It establishes that focused evidence and semantic acceptance were
insufficient. The previous green receipt and original ACCEPT are historical
facts, not permission to claim every required behavior verified.

### Migration code quality and residual findings

The four complete path/mode/blob inventories and aggregate patches allowed
comparison of U0, F0, T and C, not just the 12 explicit conflicts. 600 of
602 fork-only changed paths (including unchanged deletions) preserve F0
identity; 1,142 of 1,144 upstream-only changed paths preserve T identity.
All 64 shared changes require merged treatment. No path of the original
net fork delta disappeared from the result's changed-path set; C has
669 fork-delta paths. The two non-identical fork-only paths are picker pair
and parse_stream, accommodating a moved parsing helper. The two additional
fork changes to upstream-only paths are native HTTP and composer build;
health/probe is a new extracted file. No unmodified-on-both-sides path was
unexpectedly changed. A signed line-multiset comparison of original and
migrated net patches finds meaningful differences to inspect in 18 files
(including generated text and relocations); this is a navigation aid, not
semantic equivalence. The narrowly scoped repair, non-overlapping path
identity, and preservation of upstream additions are strong implementation
quality indicators.

| Seam | Code review and observed evidence |
|---|---|
| Git and API generation | Narrow net-delta integration; generated client/protocol/CLI compatibility checks green. |
| Request routing and Splash | Fork adaptive timing set from post-hook model endpoint on primary/compaction; preserve response provenance and body-cancel scope finalizer in later provider owner. Check the actual compiled sender, not textual reuse. |
| Recovery and settlement | Endpoint EmptyResponse continuation accounts for an extra primary preparation/request/resolution, not an extra Step.Started settlement. Updated precise request/scope/span expectations retain recovery-tool and single-execution controls. |
| Picker and telemetry | Adapted to ProviderOps/ComposerOps and native owner's new assembly functions; extracted small helpers for 800-line architecture cap instead of wholesale rewrite. Browser keyboard/touch/hidden/off/RTL, save ordering and live telemetry observations remain incomplete on C. |
| Rust AI | `cargo test -p opencode-ai --all-features` green in the native profile. No broader runtime or release inference. |
| TypeScript AI | 2,866 runtime tests green; public typing and export-surface checks reported red at push. |
| Desktop | Guardrails 14/14 and affected crates/examples Cargo check green. Neither is a native behavioral test or an actual packaged/served browser qualification. F04 stays open. |

#### P1 — Native TLS/admission closure lacks the decisive witnesses

The first independent reviewer found *two actual source integration defects*
on shape 1. They would have survived a conflict-only review:

* The upstream native/wasm HTTP split left the fork's managed
  `/api/info` incomplete-body classification in the wasm-only implementation
  under a dead native cfg. The live native implementation instead used generic
  read-failure classification; post-header timeout could enter the retry/absence
  path rather than observed refusal.
* Native `Server::exchange()` called the synchronous implementation directly,
  bypassing the pre-send and post-completion admission retirement gate.

The second IMPLEMENT restored the funnel
`exchange -> exchange_with_limit -> exchange_admitted -> exchange_with_limit_sync`
with pre/post retirement checks in
[http.rs](https://github.com/DmytroOrlov/opencode/blob/77c811bea606711c3e7bee712cc48e617cae7b88/packages/desktop/crates/opencode-kit/src/client/http.rs),
and the native managed `/api/info` body-IO-to-Dropped arm before the generic
read-failure arm in
[http/native.rs](https://github.com/DmytroOrlov/opencode/blob/77c811bea606711c3e7bee712cc48e617cae7b88/packages/desktop/crates/opencode-kit/src/client/http/native.rs).
The resulting source is consistent with the intended refusal and retirement
semantics. No remaining concrete counterexample was reproduced in this
review; do not invent a post-repair failure.

However, the review explicitly requested a real managed native post-header
stall witness and identified the stale-completion consequence of the bypass.
A pre-header silence success/recovery control follows from the tracked
K-TLS-02/03 boundary, not an additional explicit request in the finding.
The observed
engineering/readiness checks and final profile do not exercise those cases
on the compiled Rust HTTP sender. The green TypeScript client PTY frame
witness is valuable but is a different seam. The later reviews closed findings
from source and general compile/guardrail/client results, overclaiming
runtime corroboration. No new runtime test was executed during this audit.
This is material because TLS and managed admission are the highest-priority
contract behavior; it is an acceptance-evidence gap, not a demonstrated
remaining code regression.

Run the discriminating existing/minimal native witnesses at the exact C with
synthetic local services and no real credentials/provider traffic: contrast
pre-header silence and post-header body stall (request count and refusal),
and release a reply from retired grant A after B is admitted (including
same-address/credential recovery; check unused old authority and positive
new-grant effects). Assess the applicable native and Web/wasm send boundaries; do not treat the approved native-only UI omission
or packaged F04 deferral as an exemption for required served Web model-pair
and telemetry behavior. Retain real observed outputs and independent
assessment. If a witness uncovers a defect, repair under separately approved
scope and validate the new candidate. Do not weaken tests or expand exclusions.

#### P1 — Static qualification is red despite a green selected profile

The operator's push transcript reports five TS2344 errors in
`packages/ai/test/promise-surface.types.ts` and
`packages/ai/test/promise-parity.types.ts:100`. Source attribution:

* [index.ts:74-76](https://github.com/DmytroOrlov/opencode/blob/77c811bea606711c3e7bee712cc48e617cae7b88/packages/ai/src/index.ts#L74)
  exposes `Layer.Layer<Services>` in public Promise `ClientOptions`.
* [index.ts:101-106](https://github.com/DmytroOrlov/opencode/blob/77c811bea606711c3e7bee712cc48e617cae7b88/packages/ai/src/index.ts#L101)
  omits http/webSocket but leaves internal dispatch options; the
  [GenerationDispatch](https://github.com/DmytroOrlov/opencode/blob/77c811bea606711c3e7bee712cc48e617cae7b88/packages/ai/src/route/generation.ts)
  accept member is an Effect.
* `adaptSseDiagnosticSink` is exported from the Promise entry point
  at index.ts:540-541 but not from the corresponding Effect export
  surface, a source-supported explanation of the export parity error.
  The full parity diagnostic was truncated in the supplied push transcript;
  exact attribution of that compiler error has not been independently run.

Those code defects were introduced by the prior fork and their source blobs
are unchanged F0 to C. Only package.json changed under packages/ai; larger
locked dependencies/tool environment can still affect actual type checking.
They are not an established new migration regression or an upstream defect.
Exact F0 exit on the same toolchain has not been observed. The full selected
profile was legitimately scoped by the frozen recipe:
[script/n.py:172-174](https://github.com/DmytroOrlov/opencode/blob/77c811bea606711c3e7bee712cc48e617cae7b88/script/n.py#L172)
explicitly excludes full typecheck/lint/build/pack. The successful focused
typecheck was for packages/core, not packages/ai. The pre-push script invokes
`bun run check`; the reported package typecheck detected the failures in
roughly 1.86 s. Thus the selected profile's green exit and the observed push
failure can both be true. C is not established static/release-green.

Targeted F0/C package typechecks on the exact same locked toolchain are
sufficient to resolve the inheritance question; no automatic full F0 rerun
is needed. Fix the prior fork's Promise/Effect boundary under appropriate
approved scope, preserving internal dispatch, recorder/sink functionality
and the public-surface/parity assertions. Evaluate cheap project-owned
static/API checks for applicable native scope (including affected semantic
dependents); do not add an independent validator DSL or force an unrelated
global release build on every migration. New approved recipe/policy
changes must not rewrite the recorded historical receipt or grant a
retroactive waiver.

#### P1 — Accumulated knowledge is not published with the accepted baseline

Five attributed `pending_knowledge` entries survive in the journal. Among
them are verified discoveries about SessionModelRequest.provider, Splash,
EmptyResponse, the native/wasm HTTP split, gate funnel, managed body
classification, composer build, picker traits, parse_short_selection and
health/probe. But all five tracked knowledge/authority document hashes of
the accepted state equal F0. In particular
[seams.md at C](https://github.com/DmytroOrlov/opencode/blob/77c811bea606711c3e7bee712cc48e617cae7b88/docs/fork/seams.md)
does not record the newly compiled native HTTP owner. The runtime reports
contain the useful corrections; a fresh clone of C does not inherit them.

[controller.py](https://github.com/DmytroOrlov/forksync/blob/946cf241486dd6f4d305ecc36a41e1547c6bc265/src/forksync/directed/controller.py#L2147)
appends proposals; final acceptance checks and records candidate knowledge
hashes. Existing checks permit candidate Keepers/Seams changes without
changing frozen snapshots, but the observed workflow did not turn these
verified lessons into tracked candidate documents. This is a gap against
the design's published-knowledge lifecycle, a recurring cost and correctness
risk rather than a claim of journal loss. For long-lived maintenance and
99% autonomy, work must accumulate across accepted baselines.

Use existing IMPLEMENT to materialize material, evidence-backed Keepers/Seams
updates during engineering and existing independent ACCEPT to verify the shaped
candidate documents together with code at readiness and final review. Keep immutable frozen inputs,
contract meaning and validation authority separate. A late proposal is not
silent permission to edit the accepted tree. Resolve how an ACCEPT-only
discovery reaches the next candidate through the existing loop; avoid a new
mandatory summarization role, live knowledge database or duplicate
documentation authority. Confirm in a fresh-clone follow-up that new owners
are read from the delivered baseline, preserving old lessons and assertions.

#### P2 — Focused execution economics and lost child exits

The native exports contain 42 focused-result appearances including two
duplicated log readings. Counting distinct recorded results gives 40
(30 zero, 10 nonzero); about 936 s of reported command time, not an extra
wall-clock category. Several failing children were wrapped in shell
pipelines/tail/echo commands reporting shell exit zero. The adapter properly
records shell status only; this run did not use those masked statuses to
authorize a second full profile. Preserve actual child status and source,
using direct foreground invocation or existing trustworthy native evidence,
rather than parsing arbitrary model text as authority. The earlier retry
protections remain justified.

After the two-file HTTP repair the focused guardrail invocation with
`--quick` timed out at 120.42 s and was repeated with `--extended` for
241.084 s, then guardrails ran in the complete profile for 163.102 s.
Use known suitable timeouts, and choose the focused check that distinguishes
the concrete defect instead of repeating broad checks with insufficient
limits. Avoid duplicating the final profile when its lane will establish
the same premise after readiness; do not defer a decisive behavioral witness
that is needed to justify readiness. Earlier guardrails did identify an
actual file-size failure and the extraction repair, so do not eliminate
useful focused checks indiscriminately.

### Controller architecture: delivery worked; simplification remains a goal

The successful run exercises draft, two shaped candidates, attributable
checkpoints, finding-driven repair, decision-source checks, writer quiescence,
runtime shutdown before effects, a single charged complete validation, final
receipt review, and CAS. Both session event sets were unchanged at the two
stop boundaries. At +12.5 s a transient child identity was unavailable; by
+14.2 s the IMPLEMENT dispatch was observed. No operator recovery was
required. The retained progress log contains actual operations; preserve
clear human-readable phase, progress, wait/block reason, and safe next
action in the terminal, not merely a machine code. This is an observed
successful normal path, not universal ownership or recovery qualification.
All five terminal decisions were fenced JSON in this run. Bare-JSON and
competing/late-decision regression specimens remain necessary; no claim
that a live model exercised those faults here.

Do not infer that the controller is already optimally designed simply
because one migration completed, or that a fourth round of expanding
point fixes is needed. At the measured revision controller.py is 3,009
lines, results.py 903, native.py 1,126 and first_run.py 1,152. Supporting
ordinary execution accounted for only about 29.3 s (1% of active time);
the strongest reasons to simplify are reliability, maintainability,
human readability of state and source, and recurring development/review
cost, not speculative wall-clock savings. Answer the existing
[five architecture questions](../../docs/v0.2-design.md#directed-maintenance-architecture-review)
using this result:

1. **Essential guarantees.** Protected baseline/authority; attributable
   actual decisions and known writer release; decisive behavioral evidence
   and real validation results; recoverable intent/checkpoint history,
   exact independently accepted candidate and one authorized local CAS.
2. **Wrong level.** Reconstructing native execution identity/finality from
   text, overlapping exports, HTTP polls, SQLite and external process
   lifecycles adds interacting recovery states. Human-readable and
   machine-readable statuses should reflect the same durable evidence.
   Proof of native result finality is not proof of semantic correctness.
3. **OpenCode ownership.** Evaluate immutable dispatch-bound result and
   event-finality evidence, native idempotent dispatch and quiescence/seal
   semantics that exclude late output/writers. A typed result envelope
   must not regress tolerance of equivalent formatting. Since the same
   project controls both ends, prototype the smallest native contract that
   can *replace* reconstruction, not another parallel orchestration layer.
4. **States to remove.** Only after a replacement establishes the exact
   behavior of old public-path controls (lost acknowledgement, conflicting
   history, late negative, interrupted writer, stop/restart, unknown
   release), inventory what duplicate observations, parsing, shutdown
   reconciliation and transient phases can be retired. Retain necessary
   Git/validation intents, immutable evidence and CAS recovery. Compare
   state counts, line/call-path complexity, test surface, operator-visible
   explanations, cost of change and recovery outcomes. No particular
   rewrite or native API is yet selected.
5. **Semantic completeness.** Use frozen contract/keepers and actual
   compiled/served owners, discriminating positive/negative assertions,
   affected native/static checks, verified learned seams, and independent
   challenge. A controller cannot mechanically infer correctness from a
   green aggregate or force truth by stricter JSON. Improve the project-owned
   proof and acceptance process without a general-purpose semantic DSL.

### Product measurements and next decisions

Of the 49 min 6 s, 22 min 57 s were IMPLEMENT (~46.7%), 4 min 3 s
ACCEPT (~8.2%), 21 min 37 s full validation (~44.0%), and ~29 s the
remaining overhead. Model turns include their tool/command times; do not
add diagnostic durations to them. Largest native lanes:

| Lane | Seconds |
|---|---:|
| CLI-RS parity machines deep | 545.267 |
| Desktop Cargo check | 164.988 |
| Desktop guardrails | 163.102 |
| Core | 71.580 |
| Rust AI | 67.154 |
| Client | 59.093 |
| CLI | 58.379 |

The CLI-RS lane alone is about 42% of full validation. Investigate project
performance and equivalent/reusable applicability evidence before altering
its selection. Neither long duration nor a later green count allows
waiving a required witness.

Deduplicated native exports record 223 assistant messages (218 tool-calls
finish, five stop), 254 tools, cache.read 39,522,956, input 511,533, output
53,566, reasoning 48,415, cache.write zero. These are reported fields,
not independently determined billable usage. All reported per-message
costs were zero; currency, actual monetary charge, subscription quota
impact and hands-on operator minutes are unknown.

| Product outcome | Assessment |
|---|---|
| Autonomy within this approved batch | Delivered unassisted |
| Entire wanted update | Not unassisted; previous attempts/HOLDs at this target remain part of the product history. The prior identical-baseline 1,486.3 s HOLD plus this 2,946.1 s success alone account for at least 4,432.4 s active. Do not erase the other attempts, assistance, research or verification. |
| Behavioral preservation | Strong path retention and useful independent repair; exact native and served-Web evidence gaps remain, plus static/API failure |
| Local delivery vs publication | Local gate completed; operator separately encountered red push-time checks and bypassed them for experimental publication |
| Time/cost and human effort | This batch measured; whole-update elapsed time, actual money, and hands-on minutes unknown, not zero |
| 99% objective | Not established by one successful run or by the prior synthetic qualification |

**Recommended order for a decision, not a new mandatory process.** First
obtain the two decisive TLS witnesses and applicable served-Web observations;
establish targeted F0/C typecheck and correct the fork-owned public API
defect under approved scope. Make verified Keepers/Seams travel with the
next accepted baseline. Evaluate focused-check selection, trustworthy
child exit and native lane economics. Obtain the historical endpoint
alternative previews now and decide whether a paid controlled split
comparison is warranted. Continue measuring complete real wanted updates.
In parallel as an architecture review, evaluate which existing mechanisms
can genuinely be removed via OpenCode ownership and a simpler readable
controller. Decide based on guarantee preservation, failure recoverability,
and measured development/operation costs. Do not patch an ever-growing list
of hypothetical corner cases merely to declare the next experiment ready;
equally, do not waive observed defects or missing mandatory proof.

**Review boundary.** This audit re-read source, full patches/tree
inventories, archive manifests, original model/command evidence, validation
receipt and published identity. It did not run a new model, test or real
migration, compare actual intermediate endpoint executions, reproduce the
reported Mac typecheck, or change any OpenCode source, runtime, accepted
result, historical HOLD or branch. The proposed follow-ups require their
ordinary scoped authorization. The documentation record alone grants none.

## Runtime observation ownership (2026-12-22)

On `76e6f0f9ce4d065b2152d60fa4da8b6dc3811c9b`, a readiness resolution
using `current` needed some successful direct check. A scheduled answer
needed another resolution at final, where `validation` could cite the
whole profile. The controller correctly preserved both approvals.
Neither identified the effect that made the repair acceptable. See the
[five public CLI outcomes](testing.md#runtime-citation-regression).

A trial fix required the closing reviewer to quote a line of actual output.
It still promoted when that reviewer quoted `Build complete` verbatim.
That experiment used the original unpinned runtime finding and a repaired
fixture. The result established a provenance check and exposed a circular
decision about relevance.

**Decision.** Freeze expected observations before the closing review.
Prefer distinctive, stable results in the original finding. Where those
are unavailable, the IMPLEMENT turn addressing that ID can identify the
results. This accommodates a new check developed during repair or actual
variable output in an evidence-only turn. Reject substitutions for original
pins. Reuse the frozen manifest, finding ID, addressing turn, resolution
and native receipts. Independent ACCEPT selects the actual sources and
assesses whether the results meet the original decisive verification.
See [write ordering](data-model.md#finding-findings).

The controller compares literal complete lines without learning any test
syntax. Matching a result from a different source tree, a failed check or
an unexecuted plan supplies no permission. A matching line from an eligible
command establishes occurrence only. A weak target chosen at origin, a
mistaken engineering proposal accepted by the reviewer, a program printing
a success message without testing, an invisible source substitution or a
wrapper hiding a failed child can still mislead. The controller cannot
infer these semantics from arbitrary output. The original reviewer also
owns whether the question needs execution at all.

### Minimal OpenCode integration proposal

The existing recipe fields consumed here identify the candidate, commands,
exits, cleanup and log bytes. They do not establish which assertion emitted
a line, that both barriers were reached, that a particular scenario ran
without skips, or which product artifact it exercised. The supplied
OpenCode dev reference `3edb7b151e15e5fb1b5efc87fca0cec8b17f9208`
identifies reusable native and served Web checks. No inspection, execution
or change of that checkout is claimed here.

First reuse any distinctive stable results already emitted by those
checks. If absent, have the project print a distinct, stable result line
**after** each control has actually succeeded, both in focused output
and in the corresponding existing lane log when selected. Keep dynamic
diagnostics and the real failing child status separately. Omit the
success line for a skipped, interrupted, listing-only or failed check.

- For the native `silent` example, require reaching the pre-header barrier,
  recovery and exactly two requests.
- For `stall`, require the post-header partial-body barrier, one request,
  observed refusal and the valid next response still unused.
- For served Web checks, the producer should establish the served build
  identity and the actual exercised path before reporting success.

These are project examples. ForkSync needs no scenario list or new command
syntax. For stronger attribution than literal lines, the project would
need to retain assertion-level executed outcomes, artifact identity and
actual child status tied to the command in its existing evidence. No
such producer attestation or native decision protocol is assumed here.

## Runtime operation ownership (2026-12-22)

The [public reproduction](testing.md#runtime-operation-regression) distinguishes
four facts. The project defines the behavior, the original finding or
addressing turn names an operation for each control, the retained execution
records what actually ran and independent ACCEPT judges whether it answers
the question. The missing relationship in v7 was between the second and
third facts. An unambiguous output line could come from a guide. Running
the correct check as well made that line ambiguous.

Keep the operation with the question in the existing dispatch. Matching
literal shell arguments after safe tokenization tolerates spacing and
quoting. A command string alone loses the package directory. An executable
name loses script, selector and wrapper arguments. Guessing from names,
excluding file readers or removing examples from the guide cannot identify
the producer. Letting the closing reviewer select a new producer from
successful output would leave the original circular decision in place.
A second execution service or a new project report would duplicate evidence
already available for this distinction.

The [v8 contract](contracts/operation-results.md#runtime-citations-with-accept-v8)
allows explicit alternatives. A named lane uses the existing command ID
within the pinned recipe and qualified receipt. Review actual lane contents
and implementation changes. The controller cannot establish executable
resolution, shell aliases, environment equivalence, intermediate edits,
assertion provenance, unreported skips, hidden child failures or deliberately
misleading output. A project may print the right line for the wrong reason.
A weak target and weak operation selected together can still pass if
independent review agrees. Preserve negative controls and inspect whether
a broken product could generate the same evidence.
