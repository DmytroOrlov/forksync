# Phase 0 Research: Directed Maintenance (001)

Resolves the concrete implementation questions left open by `spec.md`. Product
direction, H1–H5 outcomes, prompt choice, and reuse boundaries are established
inputs and are not reopened. Reviewed source revision:
`bb9a35a33ad99617adbf589cffd92e6199f0e5aa` (code in `src/` is unchanged
between that revision and current HEAD; only docs Constitution/spec/prompts differ).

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
  Observe under one operator-configured absolute turn deadline, checking
  interrupts between bounded requests. Reuse current-turn parsing and
  quiescence rather than renewing the overall deadline on each observation.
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

## R2. Independent-runtime compatibility is probed, never assumed

- **Decision**: Ship `forksync directed probe --config <directed.json>` and
  gate the first real model dispatch of a batch on a probe receipt bound to
  {executable sha256/version, runtime config hash, role bindings}. The probe
  uses a controller-created scratch repository and checks, per boundary:
  `verify_executable`; `NativeProcess.start` handshake (`/api/info`
  version/pid/urls, unauthenticated 401, ready URL); `client.models()`
  contains both role bindings; `create_session` + readback identity
  (`session_identity`, permissions echoed-or-not recorded); one minimal
  prompt per role completing with current-turn envelope correlation and
  quiescence; interrupt acknowledgement followed by observed quiescence;
  `export_session` returns data. Synthetic tests inject a fake client and do
  not satisfy the probe.
- **Rationale**: User instruction: verify compatibility with the independent
  OpenCode runtime used for the next real run; do not infer it from historical
  synthetic tests. `NativeProcess.start` argv
  (`--tls-ca-mode=bundled serve --stdio --hostname 127.0.0.1 --port 0`,
  `native.py:1304`), the `/api/experimental/session/.../wait|export` paths,
  and permission-action semantics are executable-specific.
- **Alternatives**: Documenting endpoints as compatible — rejected as
  unsupported. A full runtime qualification program — rejected as
  disproportionate; the probe is limited to the exact calls the controller makes.

## R3. Directed native environment (no provider reconstruction)

- **Decision**: `prepare_directed_environment` creates a fresh private
  batch-owned instance root (0700: home/config/data/cache/state/tmp/work/logs), retained across restart, copies
  only operator-named regular config files (`runtime.config_files`, e.g.
  `opencode.json`) from an explicit `runtime.config_dir` outside the checkout
  into the instance config dir (0600, sha256 recorded; symlinks/non-regular
  files rejected), and sets instance-private `HOME`, XDG dirs,
  `OPENCODE_CONFIG_DIR`, `OPENCODE_DB`, `TMPDIR`, generated
  `OPENCODE_PASSWORD`, minimal explicit public tool `PATH`, no ambient proxy
  variables. Do not carry legacy disabling flags forward by assumption; check
  their actual effect and preserve applicable repository instructions, required
  tools and ordinary native validation. Use only approved isolation settings. If the operator names
  `runtime.auth_file`, it is copied opaque (0600, hash only recorded, content
  never logged) to the location the probe confirms. `trusted_config_document`
  and `prepare_native_environment` are not used.
- **Rationale**: OpenCode owns provider credentials/configuration
  (coordination §10); the controller must not rebuild provider settings or
  read ambient credentials implicitly. Explicit config files + optional
  explicit auth file make the frozen runtime identity auditable. Persist the
  batch instance, private connection reference and observed process identity
  before dispatch. Resume may reattach only to a verified matching owned
  runtime; otherwise establish old runtime/process-group and relevant writer
  quiescence before reopening the same durable session database. Unknown
  writer/launch outcome is HOLD. Use the existing process ownership checks;
  a session-level idle record is not proof that a different session or an
  unaccounted validation child cannot write.
- **Alternatives**: Reuse `prepare_native_environment` — rejected (requires
  `NativeProfile`, reconstructs provider). Ambient `~/.config/opencode` —
  rejected (unfrozen, mutable, unrecorded).

## R4. Session permissions: mechanical gates are authoritative

- **Decision**: Directed permission rules: deny-all base; `read **` allow
  (minus `.git/**`); IMPLEMENT only: `edit **` allow, then deny
  `.git/**`, the agent-inputs directory, and the validation recipe path;
  ACCEPT: no edit allow; both roles: bash-action allow (config
  `runtime.bash_action`, default `bash`) so project-native validation can run.
  The probe records whether the runtime echoes permissions and whether a
  harmless bash command actually executes; also verify actual ACCEPT edit denial and ordinary IMPLEMENT edit permission in the scratch repo, without claiming bash is sandboxed. A mismatch is
  `RUNTIME_PERMISSION_MODEL` HOLD, not silent adoption.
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
  (`forksync-implement-result/1` / `forksync-accept-result/1`, see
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
  explicit protected-path set (agent inputs, `.git`, recipe path) evaluated
  by the directed checkpoint step.
- **Alternatives**: Duplicate the logic in the directed package — rejected
  (two copies of a safety check). Ban the legacy methods — rejected
  (retained legacy tests still cover them).

## R7. Exact validation observation correlation

- **Decision**: Follow `contracts/validation-receipt.md`. The project recipe
  produces the compact exact observation inventory alongside existing native
  logs/reports and command receipts. The controller verifies identity,
  completeness, counts and policy; ACCEPT decides behavioral equivalence.
  Extend the OpenCode recipe output only as needed before a real run; validate
  extraction against the retained native archive first. No new runner or
  generic test-language abstraction.
- **Evidence**: `next-baseline/baseline-comparison-native.zip` in the H5
  closeout archive (same retained fork-comparison native receipt): 56 command
  records, 47 selected lanes, three failed lanes, eight failed tests. U0 and
  fork each had four E2E failures, but only one shared identity. Existing
  `commands.json` contains aggregate counts, `cleanup_errors`, native report
  selection metadata and log hashes. The actual test-level failures are in
  Bun logs and Playwright JSON; the existing compact pre-feature reference
  already records exact per-test identities, test blobs and failure messages.
  The old lane-only plan would permit a new E2E failure to borrow a different
  reference failure, and even a reference exclusion to substitute for an
  executed failure. Both contradict FR-012. An observed failed setup,
  cleanup failure, missing/zero selection, invalidated exclusion or receipt
  HOLD/error is not an inherited test failure.
- **Alternative rejected**: lane-wide red waiver, all-zero-only acceptance,
  parsing semantic test meaning in Python, or a duplicate test registry.
  Freeze actual reference observations and the operator's permitted
  disposition policy. For the first slice accept inherited red only by
  exact failure observation plus independent assessment, never by lane match.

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
  completeness + dispositions, open findings, destinations, protected state,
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
