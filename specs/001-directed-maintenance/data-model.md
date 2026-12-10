# Data Model: Directed Maintenance (001)

Minimal durable state. Location: `<git-common-dir>/forksync-directed/`
(`state.db`, `inputs/<batch_id>/`, `receipts/<batch_id>/<sha256>.json|log|zip`).
Agent-visible inputs live in the checkout at the configured ignored relpath
(default `node_modules/.forksync-inputs/`). Nothing below is stored in the
product tree or in the legacy v0.1 store.

## Entities

### Batch (`batches`, one row per batch; at most one non-terminal)
| Field | Meaning |
|---|---|
| `batch_id` PK | Operator-independent id, e.g. `b-<date>-<rand>`; safe ref component |
| `project_id` | Operator project id from directed config |
| `status` | `active`, `hold`, `accepted` |
| `authority_json` | Frozen canonical directed config (all of FR-003: U0/F0/E/T, branches, knowledge paths+hashes, recipe metadata, runtime binding, instructions, policy, limits) |
| `authority_sha256` | Hash of `authority_json`; re-verified on every entry |
| `destination_branch`, `destination_expected` | Destination ref and its F0 tip for the promotion CAS |
| `work_branch` | Checked-out engineering branch |
| `draft_commit`, `draft_tree` | Provisional net-delta commit (parent = E) |
| `current_checkpoint_commit/tree` | Latest attributable checkpoint on the work branch |
| `final_candidate_commit/tree` | Shaped endpoint-parent candidate under review (null until shaped) |
| `implement_session_id`, `accept_session_id` | Current role sessions (distinct; recorded) |
| `consumption_json` | Cumulative turns, validation runs, active seconds, tokens (nulls allowed) |
| `amendments_json` | Append-only operator amendments (model replacement) with old/new values |
| `blocker_json` | Current HOLD code/message/next action (status output, FR-008) |

State transitions: `active -> hold` (any gate/reconciliation block; resumable),
`hold -> active` (reconciled on resume), `active -> accepted` (promotion effect
completed). `hold` is a controller stop, not data loss: all rows/files remain.

### Pending effect (`effects`; at most one `pending` per batch)
| Field | Meaning |
|---|---|
| `effect_id` PK, `batch_id`, `kind` | `destination_init`, `draft`, `prompt`, `checkpoint`, `restore`, `shape`, `validation`, `promotion` |
| `status` | `pending`, `completed`, `abandoned_not_dispatched` (prompt only, see below) |
| `intent_json` | Exact intended identity persisted **before** the external effect (FR-002) |
| `observed_json` | Actual observation used to reconcile/complete |
| `created_at`, `completed_at` | Ordering evidence |

Per-kind intent/observation:
- `prompt`: intent `{session_id, prompt_message_id, attempt_id, request_hash, role, purpose, anchor_commit}`.
  Completion requires the current-turn terminal observation, not the ack.
  `abandoned_not_dispatched` only when the session is quiescent, message
  history is fully paginated, and the prompt id/metadata are absent.
- `checkpoint`: intent `{anchor_commit, observation_snapshot_sha256, changed_paths, protected_check}`.
- `shape`: intent `{tree, parent=E}`; observed = created commit + details.
- `validation`: intent `{receipt_id, candidate_commit/tree, recipe_sha256, argv_sha256}`;
  observed = receipt file refs + real exit.
- `promotion`: intent `{destination_ref, expected_old=F0, new_value=final_commit, gate_sha256, final_tree}`.
  Reconcile: obs==expected_old → not performed (re-gate before issuing);
  obs==new_value → complete this exact effect; anything else → HOLD.
- `draft`: intent `{U0, F0, E}`; observed draft tree/stages + provisional commit.
- `restore`: intent `{target_anchor, allowed_paths=observed turn paths, observation_snapshot_sha256}`.

### Turn (`turns`)
One row per dispatched model prompt: `turn_id`, `batch_id`, `effect_id`,
`role` (`implement|accept`), `purpose` (`implement|final|final_followup`;
ACCEPT `intermediate` exists only as a rejected-gate fixture value),
`session_id`, `prompt_message_id`, `attempt_id`, `request_hash`,
requested binding vs actual `{provider, model, variant, agent}`,
`status` (`succeeded|failed|interrupted|incomplete`),
result-envelope JSON (parsed), raw `assistant_text` receipt ref,
native export receipt ref, tool-event count, started/finished, active seconds.
Cancellation/interrupt acknowledgement alone never sets `succeeded`.

### Checkpoint (`checkpoints`)
`checkpoint_id`, `batch_id`, `seq`, `commit`, `tree`, `parent`, `kind`
(`draft|provisional|shaped_final`), `source_turn_id` (nullable for draft),
retained ref name. Operational history; final product history is the single
endpoint-parent commit only.

### Validation receipt (`validation_receipts` + files)
`receipt_id`, `batch_id`, `candidate_commit/tree`, `parent`,
`recipe_sha256`, `recipe_metadata_sha256` (frozen prepared metadata),
`exit_code` (int, or null = lost/incomplete), `execution_complete` (bool),
`selected_commands` (count), `archive_ref/sha256`, `stdout_ref/sha256`,
`stderr_ref/sha256`, `workspace_before/after` observation hashes,
`failures_json` (lane ids), `exclusions_json`, `created_at`.
A receipt with `execution_complete=false` is evidence of interruption only.

### Disposition (`validation_dispositions`)
`receipt_id`, `command_id` (lane), `kind` (`inherited_preexisting`|
`policy_excluded`), `reference_receipt_id` (nullable), `accept_turn_id`,
`policy_ref`. Written only from the ACCEPT result envelope referencing the
exact receipt; Python validates identity/policy membership, ACCEPT judges
applicability (FR-012).

### Finding (`findings`)
`finding_id` (from ACCEPT envelope), `batch_id`, `source_turn_id`,
`status` (`open|addressed`), verbatim payload JSON (requirement, owner,
evidence, required outcome, decisive verification, blocking flag),
`created_at`, `addressed_by_turn_id`. Closed only when a later ACCEPT final
result for a new candidate no longer lists it as blocking; the controller
never interprets closure semantically beyond identity bookkeeping.

### Accepted state (`accepted_state`, single row per repository)
`project_id`, `accepted_upstream=E`, `accepted_fork=final_commit`,
`batch_id`, `contract/keepers/seams` hashes **as of the final tree**,
`updated_at`. Written only when the promotion effect completes FR-015
reconciliation. The next `directed init` defaults its accepted pair from here.

### Immutable receipts (files)
Write-once (`O_EXCL`), content-addressed by sha256 under
`receipts/<batch_id>/`: turn exports, assistant texts, validation
stdout/stderr/archive copies, probe reports. DB rows store `{ref, sha256}`;
promotion-critical refs are re-hashed at the gate (mismatch = HOLD).

## Invariants
1. `RepositoryLock` (actual class from `store.py`) held for every mutating
   entry; `GitRepository._require_lock` type+identity checks apply unchanged.
2. At most one `pending` effect per batch; intent persisted before effect;
   dependent effects only after reconciliation/observation.
3. Frozen authority and recipe metadata are hashed in `batches`; copies fed
   to agents are verified against those hashes at dispatch boundaries.
4. Consumption is append-only cumulative across retries, restarts, findings
   loops, and authorized model replacement (FR-016).
5. `accepted_state` changes only via a completed promotion effect whose
   observed ref equals its intent.
