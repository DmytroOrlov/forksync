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
| `next_operation`, `runtime_identity_json` | Durable next operation and batch-owned native instance directory/database, verified process identity and launch/connection evidence (private credential reference, not secret bytes in logs); survive controller restart |
| `draft_commit`, `draft_tree` | Provisional net-delta commit (parent = E) |
| `current_checkpoint_commit/tree` | Latest attributable checkpoint on the work branch |
| `final_candidate_commit/tree` | Shaped endpoint-parent candidate under review (null until shaped) |
| `implement_session_id`, `accept_session_id` | Current role sessions (distinct; recorded) |
| `consumption_json` | Cumulative turns, validation runs, active seconds, tokens (nulls allowed) |
| `amendments_json` | Append-only operator amendments (model replacement) with old/new values |
| `blocker_json` | Current HOLD code/message/next action (status output, FR-008) |

State transitions: `active -> hold` (any gate/reconciliation block; resumable),
`hold -> active` (reconciled on resume), `active -> accepted` (promotion effect
completed). The recorded safe return to destination may still be pending;
finish/reconcile it before any new batch. `hold` preserves all rows/files.

### Pending effect (`effects`; at most one `pending` per repository)
| Field | Meaning |
|---|---|
| `effect_id` PK, `batch_id`, `kind` | `destination_init`, `draft`, `activate`, `runtime_start`, `session_create`, `prompt`, `checkpoint`, `restore`, `shape`, `validation`, `promotion`, `return_checkout` |
| `status` | `pending`, `completed`, `abandoned_not_dispatched` (prompt only, see below) |
| `intent_json` | Exact intended identity persisted **before** the external effect (FR-002) |
| `observed_json` | Actual observation used to reconcile/complete |
| `created_at`, `completed_at` | Ordering evidence |

Per-kind intent/observation:
- `prompt`: intent `{session_id, prompt_message_id, attempt_id, request_hash, role, purpose, anchor_commit}`.
  Completion requires the current-turn terminal observation, not the ack.
  `abandoned_not_dispatched` only on positive proof of non-admission (e.g.
  failure before sending or authoritative native rejection). Absence from
  history/inbox plus apparent idle does not alone settle a lost POST. A
  recovered durable matching prompt is observed without replay. If the old
  admission path could still run, or durable absence cannot be established,
  HOLD; do not mint a new prompt ID to bypass ambiguity.
- `runtime_start`/`session_create`: intent binds the batch-owned private instance
  directory/database, frozen config/executable and exact expected session
  identity. Preserve PID/start/UID/process-group and actual returned identity.
  Reuse that instance's durable session history across resume. Never replace
  it with a fresh empty database while an old turn may be pending.
- `checkpoint`: intent `{anchor_commit, observation_snapshot_sha256, changed_paths, protected_check}`.
  Persist exact written tree/commit and expected/intended refs before a
  dependent ref mutation. A dirty workspace is not itself attribution proof.
- `shape`: intent `{anchor, tree, parent=E}`; record observed created commit/details and exact old/new work ref before adopting.
- `validation`: intent `{receipt_id, candidate_commit/tree, recipe_sha256, argv_sha256}`;
  observed = receipt file refs + real exit.
- `promotion`: intent `{destination_ref, expected_old=F0, new_value=final_commit, gate_sha256, final_tree}`.
  Reconcile: obs==expected_old → not performed (re-gate before issuing);
  obs==new_value → complete this exact effect; anything else → HOLD.
- `draft`: intent `{U0, F0, E}`; observed draft tree/stages + retained provisional commit. `activate` records exact prior checkout and intended work ref; reconcile both. `return_checkout` records expected and intended branch/head after accepted CAS; switch with `--no-overwrite-ignore` using the actual post-CAS accepted tip, not the old F0 authority. Unknown state is HOLD, not destructive reset.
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
`writers_reconciled` (bool, independent of test completion),
`selected_commands` (count), `archive_ref/sha256`, `stdout_ref/sha256`,
`stderr_ref/sha256`, `workspace_before/after` observation hashes,
`failures_json` (exact observation IDs and raw evidence references), `gaps_json`, `exclusions_json`, `created_at`.
Incomplete receipts retain observed execution without satisfying the promotion
gate. A receipt with unresolved writers keeps its validation effect pending.

### Disposition (`validation_dispositions`)
`receipt_id`, `observation_id`, `kind` (`inherited_preexisting`),
`reference_receipt_id`, `reference_observation_id`, `accept_turn_id`,
`policy_ref`. Written only from exact current ACCEPT, against actual executed
observations on both sides. Python validates identity and permission;
ACCEPT judges applicability (FR-012). Exclusions are separate recorded facts,
not dispositions for executed failures.

### Coverage dispositions

Each entry binds `coverage_id`, `receipt_id`, `command_id` and `assessment`
to the final review. It identifies a passing equivalent replacement or
quotes frozen authority for upstream-only retirement or nonapplicability.
Selection and coverage details are available through protected evidence
references. The promotion gate records the accepted dispositions.

### Finding (`findings`)
`finding_id` (controller identity namespaced by ACCEPT turn and local ID),
`batch_id`, `source_turn_id`, `status` (`open|addressed|closed`), verbatim
payload JSON (requirement, owner, evidence, required outcome, decisive
verification, blocking flag), `created_at`, `addressed_by_turn_id`,
`closed_by_accept_turn_id`. IMPLEMENT can record addressed, never close.
Only explicit independent verification of the finding on the current final
candidate closes it; omission from a later report cannot close it. Retain
all historical results and reopen dispositions on changed material premises.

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
2. At most one `pending` effect per repository (one active/held batch); intent persisted before effect; dependent effects only after reconciliation/observation. Record intermediate observed identities before dependent writes within a compound operation. Resume continues the recorded next operation, including incomplete init, not a fresh loop from IMPLEMENT.
3. Frozen authority and recipe metadata are hashed in `batches`; copies fed
   to agents are verified against those hashes at dispatch boundaries.
4. Consumption is append-only cumulative across retries, restarts, findings
   loops, and authorized model replacement (FR-016).
5. `accepted_state` changes only via a completed promotion effect whose
   observed ref equals its intent.
