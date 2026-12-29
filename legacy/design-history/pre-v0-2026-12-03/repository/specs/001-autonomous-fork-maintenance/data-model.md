# Data Model: ForkSync Autonomous Fork Maintenance

**Feature**: `001-autonomous-fork-maintenance`  
**Date**: 2026-12-02  
**Status**: Design only. P01–P08 and the targeted independent-Analyze remediation (A01–A10), including R01 proportionate preparation/calibration, are applied. No schema, migration, database, or production code is created by this plan.

## Storage model

- **One durable owner:** a single SQLite database in WAL mode, owned by the controller. No module creates a second database or a competing state store.
- **Incremental schema ownership:** production schema is introduced by the slice that owns the behavior, through one forward-only transactional migration policy. S00 creates only the foundation tables and the minimum referenced identity records needed by foundation operations. Later owners add their own tables and columns; T005 no longer creates every future domain table upfront.
- **Foundation schema (S00):** `schema_meta`, `artifact`, `project`, `config_snapshot`, `run`, `operation`, `dispatch_attempt`, `lock_lease`, plus minimum `runtime_installation`, `execution_profile`, and `agent_session` identity records required by dispatch foreign keys. S00 does not implement later runtime/Git/evidence/calibration behavior merely because a parent identity row exists.
- **Later schema ownership:** S01/S02 add remaining runtime, process, trust, command, profile, and session records/fields; S04/S05 add repository identity/path, batch, draft, candidate, checkpoint, promotion, and Git lifecycle tables/fields; S06/S07 add contract, keeper, evidence, proposal, assignment, validation, review, finding, and HOLD tables; S08 adds capability profiles, measurements, diagnostics, and transfer; S09 adds remaining workflow transition records. A later owning migration may add a deferred column and its constraint; it must not silently drop a canonical constraint.
- **Foreign-key closure:** SQLite must not contain an active foreign key referring to an absent parent table when foundation records are inserted or updated. A genuinely required referenced identity table is introduced in the foundation, or the corresponding field/constraint is added by its later owning migration. Foreign-key enforcement is never disabled.
- **Shared persistence boundary:** `state/persistence.py` exposes the durable interface used by runtime, Git, evidence, and workflow modules. FS1 consumes this interface; it must not create a temporary production database. Durable recovery is not accepted while backed only by an in-memory fake.
- **Large payloads:** evidence, prompts, raw logs, transcripts, exports, draft snapshots, and acceptance bundles are content-addressed files under the ForkSync state directory. SQLite stores metadata and content hashes.
- **Configuration authority:** global configuration contains runtime profiles, limits, security policy, and calibration defaults only. It does not declare projects. The controller-owned project configuration version is the sole persistent project authority; `project.active_config_id` points to the active immutable snapshot.
- **Schema version:** `schema_meta.version` is an integer. A newer database is refused by an older controller. Migrations are forward-only and transactional.
- **Time:** UTC epoch milliseconds for durable timestamps.
- **IDs:** opaque stable identifiers (`prj_`, `repo_`, `run_`, `chk_`, `cand_`, `draft_`, `bat_`, `slc_`, `asg_`, `asgv_`, `turn_`, `dsp_`, `op_`, `val_`, `rev_`, `fnd_`, `hld_`, `prom_`, `cap_`, `mea_`, `trn_`, `art_`). Content identities are SHA-256.

**Early dependency closure (S04–S07):** T064 introduces `batch`, `contract_version` and `checkpoint` storage, including the canonical constraints, and adds `run.start_checkpoint_id` once the parent exists. T068/T069 introduce draft/candidate storage. T071 owns promotion behavior and promotion storage, not initial checkpoint-table creation. T023 activates approved contract versions and imports keepers; T031 introduces `slice` and assignment storage before its first use. Defer only later-owned nullable references until their parent exists, with the owning migration adding the canonical constraint. Synthetic fixture records are explicitly scoped to isolated test databases and never authorize production acceptance. S09 consumes the existing batch storage; it does not recreate it. All foundation/S04/S05 fixture inserts must pass with foreign keys enabled.

## Entity catalog

### Identity, configuration, and runtime

| Entity | Key fields | Relationships / constraints |
| --- | --- | --- |
| `project` | `project_id` PK; `human_id` unique; `active_config_id` FK nullable; `status`; `created_at`; `updated_at` | `human_id` is human-readable. `project_id` is stable and independent of path/target. Global config cannot declare projects. |
| `repository_identity` | `repository_id` PK; `project_id` FK unique; `root_commit`; `remote_fingerprint`; `object_format`; `first_seen_path`; `current_path`; `fingerprint_json`; `verified_at` | One repository identity per project. Fingerprint combines root commit, normalized remote, object format, and initial accepted checkpoint. Path or URL alone is insufficient. |
| `project_path` | `project_path_id` PK; `project_id` FK; `path`; `canonical_path`; `is_primary`; `last_verified_at`; `status` | Aliases resolve to one repository identity; one active primary path per project. |
| `config_snapshot` | `config_id` PK; `scope` (`global`,`project`,`run`); `project_id` nullable; `version`; `content_hash`; `artifact_id` FK; `redacted_json`; `created_at` | Immutable. `project.active_config_id` selects the active project snapshot. Run snapshots are immutable inputs. Secrets are redacted before persistence. |
| `runtime_installation` | `runtime_id` PK; `installation_path`; `realpath`; `sha256`; `version`; `dependency_closure_hash`; `source` (`independent_install`,`controller_copy`); `owner_uid`; `registered_at`; `status` | Stable installation identity. Never a mutable candidate-build path. A changed executable/closure requires re-registration and new trust evidence. |
| `runtime_process_observation` | `observation_id` PK; `runtime_id` FK; `run_id` nullable; `pid`; `owner_uid`; `process_start`; `executable_realpath`; `bound_address`; `tls_ca_mode`; `observed_at`; `result`; `evidence_artifact_id` | Launch observation only. PID/start time do not define capability-profile identity. |
| `trust_observation` | `observation_id` PK; `runtime_id` FK; `process_observation_id` nullable; `run_id` nullable; `kind`; `expected`; `observed`; `result` (`pass`,`fail`,`unknown`); `evidence_artifact_id`; `created_at` | Attestation, process ownership, config-source, route, command-safety, and focus observations. |
| `execution_profile` | `execution_profile_id` PK; `runtime_id` FK; `provider`; `model`; `variant`; `agent`; `focus`; `preparation_policy`; `role_agents_json`; `command_allowlist_json`; `config_manifest_hash`; `limits_json`; `status` | Immutable for a run. A changed runtime/model/variant/agent/focus/preparation policy/config manifest creates a new profile identity. `preparation_policy` is the stable declared coordination strategy identity; it does not add a workflow engine. |
| `command_manifest` | `command_manifest_id` PK; `runtime_id` FK; `execution_profile_id` FK; `name`; `registration_source` (`config_document`,`markdown`,`plugin`,`built_in`); `plugin_id` nullable; `source_path`; `source_hash`; `template_hash`; `has_shell_expression`; `callback_authorized`; `configured_agent`; `configured_model`; `configured_variant`; `allowed_roles_json`; `argument_policy` (`inline_plain_prompt`,`safe_token`,`none`); `status` | Authoritative pre-dispatch command provenance. `GET /api/command` is only a registration check. Dynamic/plugin registration must be represented. |
| `lock_lease` | `lease_id` PK; `resource_key` unique; `project_id` FK; `run_id` nullable; `owner_pid`; `owner_start`; `child_observations_json`; `acquired_at`; `expires_at`; `reconciled_at`; `status` | One active lease per repository resource. Expiry/dead PID alone does not authorize takeover; previous owner and surviving children must be inactive or reconciled. |

### Runs, drafts, candidates, assignments

| Entity | Key fields | Relationships / constraints |
| --- | --- | --- |
| `run` | `run_id` PK; `project_id` FK; `target_requested`; `target_pin`; `start_checkpoint_id` FK nullable (added by S04 checkpoint-identity migration); `status`; `phase`; `budget_snapshot_json`; `config_id` FK; `created_at`; `ended_at`; `escalation_reason` | `target_pin` is immutable. One active lease. Initial imported state may have no start checkpoint until accepted. The deferred FK is added by its owning migration with valid closure. |
| `batch` | `batch_id` PK; `run_id` FK; `start_upstream`; `end_upstream`; `candidate_id` nullable; `status`; `features_json`; `budget_snapshot_json`; `created_at` | Coherent consecutive upstream interval. A batch may contain multiple slices. |
| `slice` | `slice_id` PK; `batch_id` FK; `draft_state_id` nullable; `candidate_id` nullable; `active_assignment_id` nullable; `ordinal`; `kind`; `status`; `outcome`; `created_at` | One logical assignment with multiple versions. `candidate_id` exists only after a committed candidate. |
| `draft_state` | `draft_id` PK; `run_id` FK; `batch_id` FK; `slice_id` nullable; `kind` (`rebase_conflict`,`semantic_repair`,`precommit`); `base_checkpoint_id` FK; `head_sha`; `branch`; `rebase_state`; `conflict_paths_json`; `index_state_json`; `worktree_manifest_artifact_id` FK; `status`; `superseded_by` nullable; `created_at` | Immutable captured draft identity while no final candidate tree exists. Worktree snapshots are controller-captured and content-addressed. |
| `candidate` | `candidate_id` PK; `run_id` FK; `batch_id` nullable; `acceptance_kind` (`initial`,`migration`); `base_checkpoint_id` nullable FK; `draft_id` nullable; `head_sha`; `tree_sha`; `branch`; `status`; `untracked_manifest_json`; `created_at` | Committed, reproducible candidate only. Final validation/review/acceptance bind to `tree_sha`. Enforceable discriminator: `acceptance_kind=initial` requires `base_checkpoint_id IS NULL`; `acceptance_kind=migration` requires an accepted base checkpoint. An initial candidate does not fabricate a parent checkpoint. |
| `assignment` | `assignment_id` PK; `slice_id` FK; `active_version`; `status`; `created_at`; `updated_at` | Logical assignment. All versions are retained; `active_version` identifies the current one. |
| `assignment_version` | `assignment_id` FK; `version`; `planning_dispatch_attempt_id` FK nullable; `draft_state_id` FK nullable; `candidate_id` FK nullable; `manifest_json`; `prompt_artifact_id` FK; `evidence_manifest_id` FK; `first_edit_artifact_id` FK; `status`; `created_at`; `accepted_at`; `superseded_by` nullable; composite PK (`assignment_id`,`version`) | Immutable version. Exactly one of `draft_state_id`/`candidate_id` is the target identity. A new version supersedes; it never mutates an old version. |
| `assignment_turn` | `turn_id` PK; `assignment_id` FK; `version`; `session_id` FK; `dispatch_attempt_id` FK; `turn_index`; `kind` (`initial`,`validation_feedback`,`local_investigation`,`repair`); `prompt_artifact_id`; `response_artifact_id`; `status`; `started_at`; `ended_at` | Multiple attributable turns/continuations within one logical assignment. A feedback turn does not create a new assignment, slice, planning session, or independent review. |
| `validation_request` | `request_id` PK; `assignment_id` FK; `version`; `turn_id` FK; `validation_definition_id` FK; `target_kind` (`draft`,`candidate`); `target_id`; `status`; `result_validation_id` nullable; `created_at` | Controller-validated request from an implementation turn. Approved definition only. |

### Evidence and planning

| Entity | Key fields | Relationships / constraints |
| --- | --- | --- |
| `evidence` | `evidence_id` PK; `project_id` FK; `run_id` nullable; `kind`; `source_kind` (`git_blob`,`git_diff`,`git_tree`,`worktree_snapshot`,`draft_state`,`validation_output`,`runtime_observation`,`model_proposal`); `source_sha` nullable; `draft_state_id` nullable; `path`; `line_start` nullable; `line_end` nullable; `content_hash`; `artifact_id` FK; `provenance`; `applicability_json`; `status` (`observed`,`estimated`,`unexecuted`); `created_at` | Git-object evidence and controller-captured worktree snapshots remain distinct in provenance. A source/hash/range mismatch invalidates the record. |
| `evidence_scope` | `evidence_id` FK; `scope_type`; `scope_value` | Indexed path/symbol/contract/keeper/runtime/validation scopes. |
| `evidence_dependency` | `evidence_id` FK; `depends_on_evidence_id` FK; `reason` | Conservative dependency edges. |
| `proposal` | `proposal_id` PK; `run_id` FK; `batch_id` nullable; `session_id` FK; `dispatch_attempt_id` FK; `schema_version`; `proposal_json`; `validation_result`; `created_at` | Model output stored as a proposal. Planning/review proposals do not require an implementation assignment. |

### Execution and dispatch

| Entity | Key fields | Relationships / constraints |
| --- | --- | --- |
| `agent_session` | `session_id` PK; `run_id` FK; `assignment_id` nullable; `assignment_version` nullable; `parent_session_id` nullable; `delegation_kind` (`none`,`subagent`,`command_child`); `role` (`planning`,`implementation`,`review`); `execution_profile_id` FK; `runtime_id` FK; `requested_provider`; `requested_model`; `requested_variant`; `requested_agent`; `actual_provider`; `actual_model`; `actual_variant`; `actual_agent`; `process_observation_id` FK; `status`; `terminal_outcome`; `started_at`; `ended_at`; `export_artifact_id` | Actual identities are nullable until observed. Planning/review sessions may have no assignment. Delegated/subagent sessions remain attributable to the parent and profile. Session creation is a distinct external operation; one implementation role assignment may have bounded continuation turns in the same session. |
| `dispatch_attempt` | `attempt_id` PK; `run_id` FK; `assignment_id` nullable; `assignment_version` nullable; `session_id` nullable; `session_creation_operation_id` nullable FK; `role`; `execution_profile_id` FK; `kind` (`planning`,`implementation`,`review`,`validation_feedback`,`command`); `request_hash`; `requested_identity_json`; `prior_session_state_json`; `admission_identity_json`; `command_manifest_id` nullable; `phase` (`prepared`,`potentially_sent`,`terminal_observed`,`ambiguous`,`reconciled`,`failed`); `execution_outcome` (`not_sent`,`admitted`,`completed`,`failed`,`unknown`); `prepared_at`; `boundary_crossed_at` nullable; `observed_at` nullable; `http_status`; `result_json` | One durable identity per actual dispatch attempt, including each validation-feedback request. S00 stores `assignment_id`/`assignment_version` as nullable correlation columns and defers their FK to the S06 assignment migration. S01 creates the `command_manifest` table for trusted discovery; S02 adds `dispatch_attempt.command_manifest_id` with its FK and the authorization fields/behavior. Session creation is a distinct external operation; reconcile it and persist the actual session identity before the prompt/command attempt. Persist `potentially_sent` before crossing the external boundary. `prior_session_state_json`/`admission_identity_json` distinguish the requested execution from previous completed turns. `phase` is controller lifecycle; `execution_outcome` is the external result. A `failed` phase is a definite pre-boundary failure; an observed external failure is `execution_outcome=failed`. An ambiguous attempt remains recoverable and does not become failed merely because evidence is pending. An intent alone is not proof that no request was sent; a `prepared` attempt whose boundary definitely was not crossed may be dispatched after precondition recheck. |
| `operation` | `operation_id` PK; `run_id` FK; `subject_type` (`git`,`dispatch`,`session_create`,`validation`,`artifact`,`promotion`); `subject_id`; `kind`; `state`; `intent_json`; `preconditions_json`; `expected_old_json`; `expected_new_json`; `observed_json`; `result_json`; `created_at`; `updated_at` | General external-operation journal. Git, session creation, and dispatch have specialized records; this links them. A session-creation operation is recorded and reconciled separately from the prompt/command dispatch attempt. |

### Validation, review, acceptance, promotion

| Entity | Key fields | Relationships / constraints |
| --- | --- | --- |
| `contract_version` | `contract_id` PK; `project_id` FK; `source_path`; `content_hash`; `version`; `status` (`draft`,`approved`,`superseded`); `approved_by`; `approved_at` | Only approved contracts authorize acceptance. |
| `keeper` | `keeper_id` PK; `project_id` FK; `contract_id` FK; `semantic_id`; `polarity`; `description`; `status` | Stable semantics; implementation may change. |
| `keeper_validation` | `keeper_id` FK; `validation_definition_id` FK; `role` (`decisive`,`supporting`); composite PK | A keeper may have several definitions/negative controls. |
| `validation_definition` | `validation_definition_id` PK; `project_id` FK; `contract_id` FK; `version`; `supersedes_validation_definition_id` nullable; `argv_json`; `cwd`; `env_allowlist_json`; `timeout`; `expected_exit`; `assertion_selector`; `status` | Operator-owned policy and keeper semantics; executable versions are candidate-independent and activated only after scope/argv authorization and keeper-preservation evidence. A changed selector preserving keeper semantics does not require routine human approval. No shell interpolation. |
| `validation_run` | `validation_id` PK; `target_kind` (`draft`,`candidate`); `candidate_id` nullable; `draft_state_id` nullable; `policy_artifact_id` FK; `keeper_set_artifact_id` FK; `argv_json`; `cwd`; `env_fingerprint`; `exit_code`; `stdout_artifact_id`; `stderr_artifact_id`; `started_at`; `ended_at`; `result` | Draft validation is feedback; final acceptance requires a `candidate` target. Policy/keeper-set are immutable artifact references. |
| `review` | `review_id` PK; `candidate_id` FK; `review_session_id` FK; `verdict`; `findings_json`; `evidence_ids_json`; `created_at` | Fresh session, read-only. Raw payload retained; `finding` rows are its normalized projection. |
| `finding` | `finding_id` PK; `review_id` nullable; `validation_id` nullable; `obligation`; `location`; `evidence`; `impact`; `closure_criterion`; `status`; `created_at`; `closed_at` | Concrete defect/contradiction only. |
| `hold` | `hold_id` PK; `project_id` FK; `run_id` FK; `scope`; `findings_json`; `status`; `closure_evidence_id`; `created_at`; `closed_at` | Open HOLD blocks promotion. |
| `checkpoint_promotion` | `promotion_id` PK; `run_id` FK; `candidate_id` FK; `checkpoint_id` nullable; `state` (`eligible`,`intent`,`ref_created`,`committed`,`accepted`,`failed`,`ambiguous`); `eligibility_json`; `expected_old_ref`; `new_ref`; `intent_json`; `observed_json`; `created_at`; `updated_at` | Separates eligibility, intent, ref operation, DB commit, and final accepted status. |
| `checkpoint` | `checkpoint_id` PK; `project_id` FK; `run_id` FK; `acceptance_kind` (`initial`,`migration`); `parent_checkpoint_id` nullable; `upstream_sha`; `fork_sha`; `tree_sha`; `contract_id` FK; `runtime_id` FK; `validation_bundle_id`; `review_bundle_id`; `ref_name`; `created_at` | Accepted, committed record only. Bundle IDs are immutable artifact references, not separate tables. Existing ref alone is not acceptance. Enforceable discriminator: `acceptance_kind=initial` requires `parent_checkpoint_id IS NULL`; `acceptance_kind=migration` requires an accepted parent. The initial checkpoint's upstream/fork pair, approved contract, evidence, runtime identity, and promotion identity remain mandatory. |

### Calibration, diagnostics, artifacts

| Entity | Key fields | Relationships / constraints |
| --- | --- | --- |
| `capability_profile` | `profile_id` PK; `project_id` FK; `execution_profile_id` FK; `provider`; `model`; `variant`; `runtime_id` FK; `workflow_id`; `agent`; `focus`; `project_class`; `source_kind` (`measured`,`transferred`,`unknown`,`stale`); `batch_budget_json`; `slice_budget_json`; `sample_count`; `status`; `updated_at` | Runtime installation identity, not process-instance identity. The referenced immutable execution profile includes the stable `preparation_policy` identity, so measurements from materially different coordination strategies are not silently mixed. A direct measurement requires the actual verified execution identity, not merely the requested model/profile. Profile change or mismatched/unknown actual identity invalidates applicability. |
| `capability_measurement` | `measurement_id` PK; `profile_id` FK; `run_id` FK; `batch_id` nullable; `slice_id` nullable; `diagnostics_id` nullable; `outcome`; `accepted_progress`; `duration_ms`; `tokens_json`; `cost_json`; `coordination_cost_json`; `repair_rounds`; `failure_class`; `created_at` | Observed outcomes only. Unavailable metrics are null and reported. `coordination_cost_json` distinguishes deterministic evidence acquisition, model planning, additional feasibility checking, prompt preparation, implementation, independent review, validation, repair/repeated preparation, and total cost per accepted scope where supported. |
| `execution_diagnostics` | `diagnostics_id` PK; `run_id` FK; `assignment_id` nullable; `assignment_version` nullable; `turn_id` nullable; `dispatch_attempt_id` nullable; `phase`; `time_before_first_edit_ms`; `tokens_before_first_edit`; `repeated_reads`; `repeated_planning_cycles`; `planned_actions_completed`; `unresolved_planned_actions`; `corrective_rounds`; `accepted_slice_cost_json`; `coordination_cost_json`; `unavailable_json`; `failure_class`; `created_at` | Distinguishes preparation failure, implementation defect, established overload, execution inefficiency, and review failure. `coordination_cost_json` records the cost of the supporting orchestration itself; unavailable measurements remain explicit. |
| `calibration_transfer` | `transfer_id` PK; `source_profile_id` FK; `recipient_profile_id` FK; `estimate_json`; `provenance`; `status`; `created_at` | Estimate only; never direct measurement or project content. |
| `artifact` | `artifact_id` PK; `sha256`; `size`; `media_type`; `relative_path`; `created_at` | Content-addressed; path is state-relative. Missing/corrupt artifact invalidates dependents. |
| `workflow_event` | `event_id` PK; `run_id` FK; `entity_type`; `entity_id`; `from_state`; `to_state`; `reason_code`; `evidence_id` nullable; `created_at` | Audit log only; not a second state authority. |
| `schema_meta` | `version`; `applied_at` | Forward-only schema version. |

## Relationships

```text
project 1---1 repository_identity
project 1---* project_path
project 1---0..1 active config_snapshot
run 1---* batch 1---* slice
slice 1---* assignment 1---* assignment_version
assignment 1---* assignment_turn
assignment_turn 1---0..1 validation_request
slice 0..1---* draft_state
draft_state 0..1---1 candidate (committed final candidate)
candidate 1---* validation_run
candidate 1---* review 1---* finding
candidate 1---* checkpoint_promotion 1---0..1 checkpoint
candidate 1---0..1 accepted base checkpoint (migration only; initial acceptance has none)
checkpoint 0..1---* child checkpoint (initial checkpoint has no parent)
runtime_installation 1---* runtime_process_observation
runtime_installation 1---* execution_profile 1---* command_manifest
execution_profile 1---* agent_session
agent_session 1---* dispatch_attempt
run 1---* hold
project 1---* capability_profile 1---* capability_measurement
assignment 1---0..1 execution_diagnostics
capability_profile 1---* calibration_transfer
artifact 1---* evidence / validation_run / review / agent_session / assignment_version
```

## Lifecycle transitions

### Run

`created → preflight → planning → integrating → validating → reviewing → repairing → accepting → checkpointed → next/complete`

Blocked/terminal: `hold`, `interrupted`, `ambiguous`, `security_failure`, `failed`, `exhausted`.

`accepting` means promotion eligibility is being established. It does not require the checkpoint row that promotion will create.

### Draft and candidate

`draft_state captured → assignment authorized → edits applied → controller stages/continues → draft superseded → committed candidate → validating → reviewing → accepted/rejected`

A draft can exist without a final tree. A candidate is created only when the controller commits the actual tree.

### Assignment and turn

`assignment prepared → version authorized → dispatched → turn active → validation feedback/local investigation → turn active → slice complete`

Multiple immutable versions may exist; `slice.active_assignment_id`/`assignment.active_version` selects the current one. A validation-feedback or local-investigation continuation stays within the same logical assignment/version and session unless a new architectural decision requires a new version. A justified local blocker does not create a new slice, review, or coordinator session; a material architectural invalidation returns to bounded planning.

### Dispatch attempt

The dispatch lifecycle is branching, and the external execution outcome is recorded separately from the reconciliation phase:

```text
prepared --pre-dispatch failure before boundary--> failed (execution_outcome=not_sent)

prepared --preconditions rechecked; potentially_sent committed--> potentially_sent
    --terminal evidence: completed or failed--> terminal_observed
        --attribution/identity/session reconciliation--> reconciled

potentially_sent --no terminal evidence or unknown boundary--> ambiguous
    --later observation resolves--> terminal_observed --> reconciled
    --unresolved--> ambiguous (HOLD; recoverable)
```

`potentially_sent` is persisted before the external request boundary. Session creation is a distinct external operation, reconciled and recorded with the actual session identity before the protected request. Each validation-feedback request has its own attempt identity and admission identity. After a crash, an attempt in `potentially_sent` is ambiguous until observed; `prepared` alone is not proof that no request was sent if the boundary may have been crossed. A `prepared` attempt whose boundary definitely was not crossed is safe to dispatch after preconditions are rechecked. A reconciled attempt does not normally transition into `failed`; `failed` is either a definite pre-boundary dispatch failure or an observed execution outcome. An ambiguous attempt remains recoverable through later observation.

### Checkpoint promotion

`eligible → intent → ref_created → committed → accepted`

`failed`/`ambiguous` are terminal until reconciled. Eligibility is computed before the checkpoint row exists.

Initial-checkpoint acceptance uses the same promotion sequence with `candidate.acceptance_kind=initial` and `checkpoint.acceptance_kind=initial`, no parent checkpoint, and no fabricated base. The candidate still binds the exact existing fork commit/tree, upstream/fork pair, approved contract, evidence, runtime identity, and promotion identity. A Git hash, existing ref, user-supplied F0, or agent PASS alone is not acceptance evidence. Ordinary migration candidates require an accepted base checkpoint; initial acceptance is the only exception.

### Lease

`acquired → active → releasing → released` or `expired_unreconciled`.

An expired/dead-owner lease remains blocking until the previous owner’s process tree and external operations are reconciled.

## Invariants

1. One active mutating lease per repository resource; aliases resolve to the same resource.
2. Only the controller mutates Git or promotes checkpoints. Model sessions cannot mutate Git or controller state.
3. An accepted checkpoint has exact upstream/fork/tree identities, approved contract, runtime installation identity, validation bundle, and independent review evidence. An initial checkpoint has no parent and no fabricated base; an ordinary checkpoint has an accepted parent.
4. Final validation/review binds to a committed candidate tree. Draft validation is feedback only.
5. An ambiguous operation or unknown session outcome blocks promotion.
6. Model output is a proposal; unknown fields/actions/paths/evidence IDs are rejected.
7. Evidence keeps source identity, content hash, provenance, applicability, and observed/estimated/unexecuted status. Git blobs and worktree snapshots are distinguished.
8. Keeper semantics and negative controls cannot be weakened by test relocation, deletion, renaming, or aggregate green status.
9. Project-specific state, credentials, source evidence, prompts, findings, checkpoints, and direct measurements are isolated. Calibration transfers are estimates with provenance, not project content.
10. A capability measurement is associated with the actual execution profile and runtime installation, not a process instance. The immutable execution profile includes the stable preparation-policy identity.
11. Coordination cost is recorded against the actual preparation policy/profile and accepted scope; unavailable measurements remain explicit and are never invented.
12. A dispatch attempt's controller phase and external execution outcome are distinct. A reconciled attempt does not become failed merely because it was reconciled, and an ambiguous attempt remains recoverable through later observation.
13. Runtime installation identity/config manifest is verified before dispatch; a changed executable/config is a new identity. Process restart does not invalidate measurements.
14. Command dispatch requires trusted manifest + registration source/callback + registered name + authorized role/profile + safe template/arguments + stable config.
15. An unapproved or draft contract cannot authorize acceptance.
16. Missing/corrupt artifact content invalidates dependents.
17. Schema version is forward-only.
18. Checkpoint eligibility does not require the checkpoint row; existing ref alone does not establish acceptance.
19. A dispatch attempt in `potentially_sent` is never assumed not sent.

## Transaction boundaries

- **Config authority:** global/project snapshots are immutable; activating a project config updates `project.active_config_id` in one transaction. No second project declaration source.
- **Draft capture:** capture HEAD, rebase state, conflict/index identities, and worktree snapshot; write a durable `draft_state` and artifact references before preparing a conflict-repair assignment.
- **Session creation:** write the distinct `operation` (`subject_type=session_create`) with authorized role/configuration/permissions/requested identity; cross the creation boundary; observe/reconcile; persist the actual session identity and pre-dispatch session state. An ambiguous creation outcome blocks prompt/command dispatch until reconciled.
- **Dispatch:** write `dispatch_attempt` `prepared`; write `potentially_sent` and commit before the prompt/command network call; after the call, observe and record `execution_outcome`, then reconcile in a new transaction. Never hold a DB transaction across the call.
- **Git operation:** write intent/preconditions/expected old-new refs before any backup ref, branch update, staging, rebase continuation, commit, abort, or rollback.
- **Promotion:** compute eligibility and write `checkpoint_promotion` `eligible`; write `intent` with expected old/new ref; perform the ref operation; observe; write `ref_created`; commit the checkpoint/run in a DB transaction; mark `accepted`. Initial acceptance uses the same ordering without a parent checkpoint or fabricated base. No shared atomicity between Git and SQLite.
- **Artifact write:** temp file, fsync, rename into content-addressed path, then insert `artifact` row. Orphans are pruned only after a reference scan.
- **HOLD/lease:** state changes and lease updates are explicit transactions.

## Recovery semantics

| Condition | Detection | Action |
| --- | --- | --- |
| Missing/corrupt artifact | Hash/size mismatch or missing file | Invalidate dependents; re-collect or HOLD |
| Stale evidence | Source/runtime/contract/validation/draft premise changed | Invalidate affected scope only; targeted revalidation |
| Draft changed expectedly by authorized edit | Draft manifest changed at authorized path | Record new draft identity; keep logical assignment; revalidate affected evidence |
| Draft changed unexpectedly | Unauthorized path/content change | Invalidate assignment evidence; HOLD/security review |
| Git operation interrupted | rebase state, operation `started`, ref mismatch | Observe HEAD/index/rebase/refs; classify; continue/abort/rollback only after recording |
| Ref created, DB missing | Promotion `ref_created`/ref exists, no checkpoint | Reconcile expected old/new ref; insert only with valid eligibility; otherwise HOLD |
| DB checkpoint, ref missing | Checkpoint row exists, ref missing | Promotion incomplete; repair or HOLD |
| Dispatch `potentially_sent` | No terminal observation | Observe session/messages/export; phase `ambiguous`; HOLD; never resend; later observation may resolve to `terminal_observed` then `reconciled` |
| Dispatch `prepared`, crash | Boundary may have been crossed | Treat as ambiguous until observed; dispatch once only when the boundary definitely was not crossed and preconditions recheck |
| Session creation interrupted | Session-create operation identity exists; session ID durable or unknown | Reconcile by controller/user-supplied correlation ID before any prompt/command; ambiguous => HOLD; never blindly repeat |
| Initial promotion interrupted | Promotion intent/ref/DB boundary incomplete; no parent checkpoint expected | Reconcile expected old/new ref and exact candidate tree; insert only with valid initial eligibility; otherwise HOLD; never fabricate a parent |
| Ordinary candidate without accepted base | Candidate `acceptance_kind=migration` but no accepted base checkpoint | Reject; require initial acceptance first or a valid accepted base |
| Session outcome unknown after restart | Session exists, no terminal record | Observe durable session; if unknown, HOLD |
| Runtime restarted | New process observation, same installation | Reverify process; prior sessions still reconciled; measurements remain valid |
| Runtime replaced | Installation hash/closure changed | Require registration/authorization and new trust evidence; HOLD affected work |
| Lease owner dead | PID/start mismatch | Confirm process tree/children inactive or reconcile operations before acquiring |
| Project moved | Path mismatch, fingerprint match | Re-verify identity; update path; preserve history |
| Candidate tree changed after validation | Tree hash mismatch | Invalidate validation/review; re-run affected gates |
| Draft contract | Contract status not approved | Refuse acceptance; HOLD |

## Isolation and retention

- Project rows are keyed by `project_id`; cross-project queries require an explicit transfer record and never select raw prompts/evidence.
- Calibration transfer stores only estimate, provenance, profile compatibility, and source profile identity.
- Raw transcripts/logs are retained with checkpoint/run evidence until the retention policy expires. Acceptance evidence for accepted checkpoints is retained.
- Credentials are never stored in `config_snapshot`, evidence, prompts, or logs. Provider authentication remains in the approved runtime’s credential store or an operator-approved secret projection.

## Schema/version handling

- Initial schema version is `1`; each later owning migration increments `schema_meta.version` forward-only.
- Production schema is owned incrementally: S00 creates the foundation tables and minimum referenced identity records; each later slice adds its own tables/columns/constraints in a forward-only migration owned by that slice.
- Every migration is forward-only, with a pre-migration backup and post-migration integrity check.
- A migration failure leaves the previous file intact and reports the exact failing version.
- A migration never leaves an active foreign key referencing an absent parent table. It creates a genuinely required parent identity table or defers the field/constraint to the later owning migration; it never disables foreign-key enforcement or silently drops a canonical constraint.
- The controller refuses a newer schema version.
- No ORM, event sourcing, or general repository framework.
