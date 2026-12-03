# Data Model: ForkSync Autonomous Fork Maintenance (V0)

**Feature**: `001-autonomous-fork-maintenance`
**Date**: 2026-12-03
**Status**: Design only for unimplemented V0 behavior. The S00/S01 physical schema is already
implemented at schema version 2. This revision creates no migration, table, or code.

## 1. Storage Model

- **One durable owner.** A single SQLite database in WAL mode, owned by the controller. No
  module creates a second database or competing state store.
- **Incremental schema ownership.** The physical schema is introduced by the milestone that
  owns the behavior, through one forward-only transactional migration policy. S00 created the
  foundation tables; S01 added runtime process/trust/command records. V0 adds only tables and
  columns with a concrete consumer.
- **Implemented baseline (schema version 2).** `schema_meta`, `artifact`, `project`,
  `config_snapshot`, `run`, `operation`, `dispatch_attempt`, `lock_lease`, `runtime_installation`,
  `execution_profile`, `agent_session`, `runtime_process_observation`, `trust_observation`, and
  `command_manifest`. These tables and interfaces are retained even where a V0 path does not use
  a field.
- **Shared persistence boundary.** `state/persistence.py` is the durable interface consumed by
  runtime, Git, evidence, validation, and maintenance. No temporary production store.
- **Large payloads.** Prompts, evidence excerpts, raw validation output, transcripts, exports,
  draft snapshots, and acceptance bundles are content-addressed files. SQLite stores metadata and
  content hashes.
- **Configuration authority.** Global configuration holds runtime profiles, limits, security
  policy, and shared defaults only. It does not declare projects. The controller-owned project
  configuration version selected by `project.active_config_id` is the sole persistent project
  authority.
- **Time and identity.** UTC epoch milliseconds for durable timestamps. Opaque stable IDs
  (`prj_`, `repo_`, `run_`, `bat_`, `draft_`, `cand_`, `chk_`, `asg_`, `dsp_`, `op_`, `val_`,
  `rev_`, `fnd_`, `hld_`, `prom_`, `out_`, `art_`). Content identities are SHA-256.
- **Foreign-key closure.** SQLite must not contain an active foreign key to an absent parent
  table when a record is inserted. A genuinely required parent table is introduced by its owning
  migration; enforcement is never disabled.

## 2. Entity Catalog

### 2.1 Implemented foundation (preserved)

| Entity | Key fields | V0 use and constraints |
| --- | --- | --- |
| `schema_meta` | `version` PK; `applied_at` | Forward-only schema version. Newer database refused by older controller. |
| `artifact` | `artifact_id` PK; `sha256`; `size`; `media_type`; `relative_path`; `created_at` | Content-addressed payload. Missing/corrupt content invalidates dependents. |
| `project` | `project_id` PK; `human_id` unique; `active_config_id` nullable FK; `status`; `created_at`; `updated_at` | Stable identity independent of path. Global configuration cannot declare projects. |
| `config_snapshot` | `config_id` PK; `scope` (`global`,`project`,`run`); `project_id` nullable; `version`; `content_hash`; `artifact_id` FK; `redacted_json`; `created_at` | Immutable. Project snapshot is the persistent project authority. Secrets redacted before persistence. |
| `run` | `run_id` PK; `project_id` FK; `target_requested`; `target_pin`; `status`; `phase`; `budget_snapshot_json`; `config_id` FK; `created_at`; `ended_at`; `escalation_reason` | `target_pin` is immutable. V03 adds nullable `start_checkpoint_id` FK once the checkpoint table exists. |
| `operation` | `operation_id` PK; `run_id` FK; `subject_type`; `subject_id`; `kind`; `state`; `intent_json`; `preconditions_json`; `expected_old_json`; `expected_new_json`; `observed_json`; `result_json`; `created_at`; `updated_at` | General external-operation journal for Git, dispatch, session creation, validation, artifact, and promotion. Identity fields immutable. |
| `dispatch_attempt` | `attempt_id` PK; `run_id` FK; `assignment_id` nullable correlation; `assignment_version` nullable correlation; `session_id` nullable FK; `session_creation_operation_id` nullable FK; `role`; `execution_profile_id` FK; `kind`; `request_hash`; `requested_identity_json`; `prior_session_state_json`; `admission_identity_json`; `phase`; `execution_outcome`; `prepared_at`; `boundary_crossed_at`; `observed_at`; `http_status`; `result_json` | One durable identity per actual dispatch. `phase` is controller lifecycle; `execution_outcome` is external result. `assignment_id` gains an FK only when the assignment table exists. |
| `lock_lease` | `lease_id` PK; `resource_key` unique; `project_id` FK; `run_id` nullable FK; `owner_pid`; `owner_start`; `child_observations_json`; `acquired_at`; `expires_at`; `reconciled_at`; `status` (`active`,`released`) | One active lease per repository resource. Expiry/dead PID alone does not authorize takeover. |
| `runtime_installation` | `runtime_id` PK; `installation_path`; `realpath`; `sha256`; `version`; `status`; `registered_at`; `dependency_closure_hash`; `source`; `owner_uid` | Stable installation identity, never a mutable candidate-build path. |
| `execution_profile` | `execution_profile_id` PK; `runtime_id` FK; `provider`; `model`; `variant` nullable; `agent`; `focus`; `status` | Immutable for a run. `focus` is retained because S00 requires the column; V0 stores the explicit selected setting but does not apply a focus hook. |
| `agent_session` | `session_id` PK; `run_id` FK; `execution_profile_id` FK; `runtime_id` FK; `role` (`planning`,`implementation`,`review`); `status`; requested/actual provider/model/variant/agent; `started_at`; `ended_at` | One fresh session per independent role assignment. Actual identity fields remain null until observed. |
| `runtime_process_observation` | `observation_id` PK; `runtime_id` FK; `run_id` nullable; `pid`; `owner_uid`; `process_start`; `executable_realpath`; `bound_address`; `tls_ca_mode`; `observed_at`; `result`; `evidence_artifact_id` | Launch evidence only; not capability or route proof. |
| `trust_observation` | `observation_id` PK; `runtime_id` FK; `process_observation_id` nullable FK; `run_id` nullable; `kind`; `expected`; `observed`; `result` (`pass`,`fail`,`unknown`); `evidence_artifact_id`; `created_at` | Attestation, process, config-source, and identity observations. |
| `command_manifest` | `command_manifest_id` PK; `runtime_id` FK; `execution_profile_id` FK; name/source/template/callback/agent/model/variant/role/argument fields; `status` | Retained S01 discovery storage. V0 does **not** execute registered commands and adds no V0 behavior here. |

### 2.2 V0 additions

| Entity | Key fields | Constraints |
| --- | --- | --- |
| `repository_identity` | `repository_id` PK; `project_id` FK unique; `root_commit`; `remote_fingerprint`; `object_format`; `fingerprint_json`; `first_seen_path`; `current_path`; `verified_at` | One identity per project. Path or URL alone is insufficient. |
| `project_path` | `project_path_id` PK; `project_id` FK; `path`; `canonical_path`; `is_primary`; `last_verified_at`; `status` | Aliases resolve to one repository; one active primary path per project. |
| `batch` | `batch_id` PK; `run_id` FK; `start_upstream`; `end_upstream`; `selection_reason` (`target_selected`,`assignment_decomposition`,`earlier_endpoint_selected`); `status`; `candidate_id` nullable; `created_at` | Coherent consecutive upstream interval. May contain several assignments. `end_upstream` is the selected coherent endpoint, not an arbitrary commit batch. |
| `draft_state` | `draft_id` PK; `run_id` FK; `batch_id` FK; `kind` (`rebase_conflict`,`semantic_repair`,`precommit`); `base_checkpoint_id` FK; `head_sha`; `branch`; `rebase_state`; `conflict_paths_json`; `index_state_json`; `worktree_manifest_artifact_id` FK; `status`; `superseded_by` nullable; `created_at` | Immutable captured draft while no final candidate tree exists. |
| `candidate` | `candidate_id` PK; `run_id` FK; `batch_id` nullable FK; `upstream_sha`; `acceptance_kind` (`initial`,`migration`); `base_checkpoint_id` nullable FK; `draft_id` nullable; `head_sha`; `tree_sha`; `branch`; `status`; `untracked_manifest_json`; `created_at` | Committed, reproducible candidate. `initial` has no batch or base and no fabricated parent; `migration` requires a real batch and accepted base. `upstream_sha` records the exact U0 or U1. Final validation/review bind to `tree_sha`. |
| `assignment` | `assignment_id` PK; `run_id` FK; `batch_id` FK; `kind` (`rebase_adaptation`,`conflict_repair`,`validation_repair`,`review_repair`); `status`; `created_at` | Logical authorized work. A materially changed premise creates a new revision; no turn hierarchy. |
| `assignment_revision` | `assignment_id` FK; `revision`; `target_kind` (`draft`,`candidate`,`repository`); `draft_state_id` nullable FK; `candidate_id` nullable FK; `repository_sha` nullable; `scope_json`; `evidence_manifest_artifact_id` FK; `prompt_artifact_id` FK; `restrictions_json`; `validation_definition_ids_json`; `acceptance_requirements_json`; `status`; `created_at`; composite PK (`assignment_id`,`revision`) | Immutable revision. Exactly one target identity applies. Existing `dispatch_attempt.assignment_version` stores the revision number. |
| `contract_version` | `contract_id` PK; `project_id` FK; `source_path`; `content_hash`; `version`; `status` (`draft`,`approved`,`superseded`); `approved_by`; `approved_at` | Only an approved contract authorizes acceptance. |
| `keeper` | `keeper_id` PK; `project_id` FK; `contract_id` FK; `semantic_id`; `polarity` (`positive`,`negative`); `description`; `status` | Stable semantic obligation; implementation may change. |
| `keeper_validation` | `keeper_id` FK; `validation_definition_id` FK; `role` (`decisive`,`supporting`); composite PK | One keeper may have several decisive/supporting controls. |
| `validation_definition` | `validation_definition_id` PK; `project_id` FK; `contract_id` FK; `version`; `supersedes_validation_definition_id` nullable; `argv_json`; `cwd`; `env_allowlist_json`; `timeout`; `expected_exit`; `assertion_selector`; `status` | Operator-owned policy. Executable definitions are candidate-independent. No shell interpolation. A changed selector preserving keeper semantics requires independent assertion-preserving approval, not routine human confirmation. |
| `validation_run` | `validation_id` PK; `target_kind` (`draft`,`candidate`); `candidate_id` nullable FK; `draft_state_id` nullable FK; `validation_definition_id` FK; `policy_artifact_id` FK; `keeper_set_artifact_id` FK; `argv_json`; `cwd`; `env_fingerprint`; `exit_code`; `stdout_artifact_id`; `stderr_artifact_id`; `started_at`; `ended_at`; `result` | Draft validation is feedback only. Final acceptance requires a committed candidate target. Raw output retained. |
| `evidence` | `evidence_id` PK; `project_id` FK; `run_id` nullable FK; `kind`; `source_kind` (`git_blob`,`git_diff`,`git_tree`,`worktree_snapshot`,`draft_state`,`validation_output`,`runtime_observation`); `source_sha` nullable; `draft_state_id` nullable; `path`; `line_start` nullable; `line_end` nullable; `content_hash`; `artifact_id` FK; `provenance`; `applicability_json`; `status` (`observed`,`estimated`,`unexecuted`); `created_at` | Immutable observation. A model proposal is never stored as observed evidence. Deleted paths remain in applicability and keeper checks. |
| `review` | `review_id` PK; `candidate_id` FK; `review_session_id` FK; `verdict` (`pass`,`findings`,`security_failure`,`inconclusive`); `findings_json`; `evidence_ids_json`; `created_at` | Fresh read-only session, not the implementation session. Verdict advisory; controller decides. |
| `finding` | `finding_id` PK; `review_id` nullable FK; `validation_id` nullable FK; `obligation`; `location`; `evidence`; `impact`; `closure_criterion`; `status`; `created_at`; `closed_at` | Concrete defect/contradiction only. |
| `hold` | `hold_id` PK; `project_id` FK; `run_id` FK; `scope`; `findings_json`; `status`; `closure_evidence_id`; `created_at`; `closed_at` | Open HOLD blocks promotion. |
| `checkpoint_promotion` | `promotion_id` PK; `run_id` FK; `candidate_id` FK; `checkpoint_id` nullable; `state` (`eligible`,`intent`,`ref_created`,`committed`,`accepted`,`failed`,`ambiguous`); `eligibility_json`; `expected_old_ref`; `new_ref`; `intent_json`; `observed_json`; `created_at`; `updated_at` | Separates eligibility, intent, ref operation, DB commit, and acceptance. |
| `checkpoint` | `checkpoint_id` PK; `project_id` FK; `run_id` FK; `acceptance_kind` (`initial`,`migration`); `parent_checkpoint_id` nullable; `upstream_sha`; `fork_sha`; `tree_sha`; `contract_id` FK; `execution_profile_id` FK; `validation_bundle_id`; `review_bundle_id`; `ref_name`; `created_at` | Accepted, committed record only. Initial checkpoint has no parent; migration requires an accepted parent. An existing ref alone is not acceptance. |
| `maintenance_outcome` | `outcome_id` PK; `run_id` FK; `batch_id` nullable FK; `assignment_id` nullable FK; `execution_profile_id` FK; `interval_start`; `interval_end`; `accepted_progress_json`; `duration_ms`; `tokens_json` nullable; `cost_json` nullable; `repair_attempts`; `human_interventions`; `failure_class`; `created_at` | Basic observed record only. Unavailable token/cost values are null, never invented. No capability-profile or replay tables. |

## 3. Relationships

```text
project 1---1 repository_identity
project 1---* project_path
project 1---0..1 active config_snapshot
run 1---* batch 1---* assignment 1---* assignment_revision
batch 1---* draft_state
batch 0..1---0..1 candidate (initial candidate has no batch)
candidate 1---* validation_run
candidate 1---* review 1---* finding
candidate 1---* checkpoint_promotion 1---0..1 checkpoint
candidate 1---0..1 accepted base checkpoint (migration only)
checkpoint 0..1---* child checkpoint (initial checkpoint has no parent)
run 1---* hold
run 1---* maintenance_outcome
assignment_revision 1---0..* dispatch_attempt (by assignment_id/revision)
runtime_installation 1---* execution_profile 1---* agent_session
agent_session 1---* dispatch_attempt
project 1---* contract_version 1---* keeper 1---* keeper_validation
contract_version 1---* validation_definition
artifact 1---* evidence / validation_run / review / assignment_revision
```

`operation` is the general external-operation journal. `dispatch_attempt` and
`checkpoint_promotion` are specialized records linked by subject identity. `command_manifest`
remains an S01 discovery record and is not part of the V0 execution path.

## 4. Lifecycle Transitions

### Run

`created -> preflight -> target_pinned -> selecting -> integrating -> adapting -> validating ->
reviewing -> repairing -> accepting -> checkpointed -> next | complete`

Blocked/terminal: `hold`, `interrupted`, `ambiguous`, `security_failure`, `failed`, `exhausted`.
`accepting` establishes eligibility; it does not require the checkpoint row that promotion will
create.

### Batch

`selected -> rebasing -> adapting -> validating -> reviewing -> accepted | rejected | hold`

A batch is a coherent upstream interval. It may contain several assignments. Reducing an
assignment does not automatically reduce the batch. Selecting an earlier endpoint creates a new
batch selection, not a per-commit chain.

### Draft and candidate

`draft captured -> assignment revision authorized -> edits -> controller stages/continues ->
draft superseded -> committed candidate -> validating -> reviewing -> accepted | rejected`

A draft exists without a final tree. A candidate exists only after the controller commits the
actual tree.

### Assignment and revision

`assignment created -> revision authorized -> dispatched -> implementation / bounded repair ->
complete | needs evidence | needs earlier endpoint | hold`

A materially changed premise creates a new revision. Dispatch attempts and prior session state
provide attribution; there is no separate assignment-turn table.

### Dispatch attempt

```text
prepared --pre-dispatch failure before boundary--> failed (execution_outcome=not_sent)

prepared --preconditions rechecked; potentially_sent committed--> potentially_sent
    --terminal evidence: completed or failed--> terminal_observed
        --attribution/identity/session reconciliation--> reconciled

potentially_sent --no terminal evidence or unknown boundary--> ambiguous
    --later observation resolves--> terminal_observed --> reconciled
    --unresolved--> ambiguous (HOLD; recoverable)
```

`potentially_sent` is persisted before the external request boundary. Session creation is a
distinct operation. A `prepared` attempt whose boundary definitely was not crossed may be
dispatched after preconditions recheck; a `potentially_sent` attempt is never blindly replayed.

### Checkpoint promotion

`eligible -> intent -> ref_created -> committed -> accepted`

`failed`/`ambiguous` remain until reconciled. Eligibility is computed before the checkpoint row
exists. Initial acceptance uses the same sequence with `acceptance_kind=initial`, no parent, and
no fabricated base.

### Lease

`acquired -> active -> releasing -> released`

An expired or dead-owner lease remains blocking until the prior process tree and external
operations are inactive or reconciled. The implemented table supports `active` and `released`;
reconciliation is recorded through `reconciled_at` and the operation journal, not a third status.

## 5. Invariants

1. One active mutating lease per repository resource; aliases resolve to the same resource.
2. Only the controller mutates Git or promotes checkpoints. Model sessions cannot mutate Git or
   controller state.
3. An accepted checkpoint has exact upstream/fork/tree identities, approved contract,
   execution-profile identity, validation bundle, and independent review evidence. An initial
   checkpoint has no parent; an ordinary checkpoint has an accepted parent.
4. Final validation/review binds to a committed candidate tree. Draft validation is feedback.
5. An ambiguous operation or unknown session outcome blocks promotion.
6. Model output is untrusted data. Unknown scope, identity, path, or acceptance changes are
   rejected.
7. Evidence keeps source identity, content hash, provenance, applicability, and
   observed/estimated/unexecuted status. Deleted files remain in applicability checks.
8. Keeper semantics and negative controls cannot be weakened by relocation, deletion, renaming,
   or aggregate green status.
9. Project-specific state, credentials, source evidence, prompts, findings, and checkpoints are
   isolated. Shared global configuration does not contain project content.
10. A dispatch attempt's controller phase and external outcome are distinct. A reconciled attempt
    does not become failed merely because it was reconciled; an ambiguous attempt remains
    recoverable.
11. Runtime installation/config identity is verified before dispatch. Process restart does not
    change installation identity.
12. An unapproved or draft contract cannot authorize acceptance.
13. Missing/corrupt artifact content invalidates dependents.
14. Schema version is forward-only.
15. Checkpoint eligibility does not require the checkpoint row; an existing ref alone does not
    establish acceptance.
16. A dispatch attempt in `potentially_sent` is never assumed not sent.
17. Basic outcomes record only observed values; unavailable measurements remain null.

## 6. Transaction Boundaries

- **Config authority:** global/project snapshots are immutable; activating a project config
  updates `project.active_config_id` in one transaction. No second project declaration source.
- **Draft capture:** capture HEAD, rebase state, conflict/index identities, and worktree
  snapshot; write a durable `draft_state` and artifact references before preparing a
  conflict-repair assignment.
- **Session creation:** write the distinct `operation` (`subject_type=session_create`) with
  authorized role/configuration/permissions/requested identity; cross the creation boundary;
  observe/reconcile; persist the actual session identity and pre-dispatch state. Ambiguity blocks
  dispatch.
- **Dispatch:** write `dispatch_attempt` `prepared`; write `potentially_sent` and commit before
  the prompt network call; after the call, observe and record `execution_outcome`, then reconcile
  in a new transaction. Never hold a DB transaction across the call.
- **Git operation:** write intent/preconditions/expected old-new refs before any backup ref,
  branch update, staging, rebase continuation, commit, abort, or rollback.
- **Promotion:** compute eligibility and write `eligible`; write `intent`; perform the ref
  operation; observe; write `ref_created`; commit the checkpoint/run in a DB transaction; mark
  `accepted`. No shared atomicity between Git and SQLite.
- **Artifact write:** temp file, fsync, rename into content-addressed path, then insert the
  `artifact` row. Orphan diagnostics and conservative retention are supported; destructive pruning remains deferred.
- **Outcome write:** one `maintenance_outcome` transaction after an accepted checkpoint, repair
  decision, or terminal failure; unavailable fields are null.

## 7. Recovery Semantics

| Condition | Detection | Action |
| --- | --- | --- |
| Missing/corrupt artifact | Hash/size mismatch or missing file | Invalidate dependents; re-collect or HOLD |
| Stale evidence | Source/profile/contract/validation/draft premise changed | Invalidate affected scope only; rerun affected validation |
| Deleted source path | Path absent in target tree | Keep in applicability/keeper check; rerun or HOLD if coverage is unclear |
| Draft changed by authorized edit | Draft manifest changed at authorized path | Record new draft identity; keep logical assignment; revalidate affected evidence |
| Draft changed unexpectedly | Unauthorized path/content change | Invalidate assignment evidence; HOLD/security review |
| Git operation interrupted | Rebase state, operation `started`, ref mismatch | Observe HEAD/index/rebase/refs; classify; continue/abort/rollback only after recording |
| Ref created, DB missing | Promotion `ref_created`/ref exists, no checkpoint | Reconcile expected old/new ref; insert only with valid eligibility; otherwise HOLD |
| DB checkpoint, ref missing | Checkpoint row exists, ref missing | Promotion incomplete; repair or HOLD |
| Dispatch `potentially_sent` | No terminal observation | Observe session/messages/export; phase `ambiguous`; HOLD; never resend; later observation may resolve |
| Dispatch `prepared`, crash | Boundary may have been crossed | Treat as ambiguous until observed; dispatch once only when the boundary definitely was not crossed and preconditions recheck |
| Session creation interrupted | Session-create operation exists; session ID durable or unknown | Reconcile before any prompt; ambiguous => HOLD; never blindly repeat |
| Initial promotion interrupted | Promotion intent/ref/DB boundary incomplete; no parent expected | Reconcile exact candidate tree; insert only with valid initial eligibility; never fabricate a parent |
| Ordinary candidate without accepted base | `acceptance_kind=migration` but no accepted base | Reject; require initial acceptance or a valid accepted base |
| Session outcome unknown after restart | Session exists, no terminal record | Observe durable session; if unknown, HOLD |
| Runtime restarted | New process observation, same installation | Reverify process; prior sessions still reconciled; measurements remain valid |
| Runtime replaced | Installation hash/closure changed | Require re-registration and new trust evidence |
| Lease owner dead | PID/start mismatch | Confirm process tree/children inactive or reconcile operations before acquiring |
| Candidate tree changed after validation | Tree hash mismatch | Invalidate validation/review; rerun affected gates |
| Draft contract | Contract status not approved | Refuse acceptance; HOLD |

## 8. Isolation and Retention

- Rows are keyed by `project_id`; cross-project queries require an explicit authorization record.
  V0 provides no capability-transfer path.
- Raw transcripts/logs are retained with checkpoint/run evidence until the retention policy
  expires. Acceptance evidence for accepted checkpoints is retained.
- Credentials are never stored in `config_snapshot`, evidence, prompts, or logs. Provider
  authentication remains in the approved runtime's credential store or an operator-approved
  secret projection.
- `maintenance_outcome` contains only supported observations. Unavailable token/cost data is
  null and reported as unavailable.

## 9. Schema/Version Handling

- Current implemented schema version is `2`.
- No migration is created by this documentation revision.
- V03 adds repository identity/path, batch, draft, candidate, checkpoint, promotion, and the
  `run.start_checkpoint_id` column. V008 introduces the required checkpoint and contract_version
  parent storage in the same migration as draft/candidate; V009 adds promotion and the run FK.
  Fixture eligibility cannot create production acceptance.
- V04 adds assignment/revision, keeper, validation, evidence, review, finding, and HOLD storage;
  it activates the existing contract_version storage. Introduce keeper_validation in V016,
  after both referenced parents exist.
- V05 adds `maintenance_outcome`.
- Every migration is forward-only, with a pre-migration backup and post-migration integrity
  check. A failure leaves the previous file intact and reports the exact failing version.
- A migration never leaves an active foreign key referencing an absent parent table. It creates
  a required parent identity table or defers the field/constraint to the later owning migration;
  it never disables foreign-key enforcement or silently drops a canonical constraint.
- The controller refuses a newer schema version.
- No ORM, event sourcing, capability-profile schema, calibration replay schema, or general
  repository framework is introduced for V0.

## 10. Deferred Physical Entities

The following are not created for V0 because no V0 behavior consumes them:

- capability profiles, capability measurements, diagnostics, and calibration transfer;
- calibration replay/experiment records;
- proposal records and assignment-turn hierarchy;
- implementation-focus profile records beyond the retained S00 `execution_profile.focus` field;
- command-manifest authorization fields/behavior beyond the S01 discovery record;
- project-move history and extended benchmark metric tables.

A later authorized scope introduces them with a concrete consumer and a forward-only migration.
