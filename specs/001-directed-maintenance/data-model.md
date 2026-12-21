# Data Model: Directed Maintenance (001)

Minimal durable state. Location: `<git-common-dir>/forksync-directed/`
(`state.db`, `inputs/<batch_id>/`, `receipts/<batch_id>/<sha256>.json|log|zip`).
Agent-visible inputs live in the checkout at the configured ignored relpath
(default `node_modules/.forksync-inputs/`). Nothing below is stored in the
product tree or in the legacy v0.1 store.

## Entities

### Local state before a batch

The same private `state.db` contains `local_state(key, value_json)`. A first measurement can be active while there is no batch ID, no batch effect and no accepted pair.

| Key | Contents |
|---|---|
| `settings` | Confirmed runtime, roles, public environment, timeouts, limits and per-file digests. Preserve any historical source metadata as inert provenance. Scope, waivers, acceptance and sessions remain separate. |
| `measurement` | Current F0 intent and identities, process observations, streams, progress path, exit, release and receipt when available. |
| `measurement_history` | Prior attempts archived with their resolution when superseded. Retain the original files. |
| `evidence` | Index of verified baseline archives bound to commit, tree, recipe, digest and exit. |

The measurement directory is `local/measurements/<effect_id>/`. Content-addressed logs and ZIPs live under `local/artifacts/`. Raw measurement status is `pending`, `running`, `not_started`, `completed` or `incomplete`. Status combines that record with process and checkout observations to distinguish live, stopped and unresolved work. `recoverable` describes release. It cannot qualify an incomplete ZIP. See the [recovery paths](quickstart.md#pre-batch-measurement-recovery-versus-batch-resume).

The first target batch marks its frozen authority `internal_config=true`. A repeat records `repeat_from` with the accepted source batch ID. These allow resume by exact current batch ID. Only completed promotion establishes acceptance. A first-target timing deferral records frozen `f0_qualification` (status unmeasured, exact commit/tree, frozen recipe and guide hashes, exit null, required final exit zero). It is not a reference receipt. Status derives `validation_qualification` from actual retained final validation observations and archive identity; it is not persisted in the product tree.

### Batch (`batches`, one row per batch; at most one non-terminal)
| Field | Meaning |
|---|---|
| `batch_id` PK | Operator-independent id, e.g. `b-<date>-<rand>`; safe ref component |
| `project_id` | Operator project id from directed config |
| `status` | `active`, `hold`, `accepted`, `retired`. The last is terminal without acceptance |
| `authority_json` | Frozen canonical directed config (all of FR-003: U0/F0/E/T, branches, knowledge paths+hashes, recipe metadata, runtime binding, instructions, policy, limits) |
| `authority_sha256` | Hash of `authority_json`; re-verified on every entry |
| `destination_branch`, `destination_expected` | Destination ref and its F0 tip for the promotion CAS |
| `work_branch` | Checked-out engineering branch |
| `next_operation`, `runtime_identity_json` | Durable next operation and operator-selected frozen native profile/database, batch-owned instance directory, verified process identity and launch/connection evidence (private credential reference, not secret bytes in logs); survive controller restart |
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
finish/reconcile it before any new batch. `hold` preserves all rows/files. Only `accepted/done` and `retired/done` release the single unresolved slot. A writable locked open upgrades the legacy CHECK and index transactionally, preserving explicit rowids because the highest rowid selects the latest batch. Read-only opens never rebuild.

### Pending effect (`effects`; at most one `pending` per repository)
| Field | Meaning |
|---|---|
| `effect_id` PK, `batch_id`, `kind` | `destination_init`, `draft`, `activate`, `runtime_start`, `session_create`, `prompt`, `checkpoint`, `restore`, `shape`, `validation`, `promotion`, `return_checkout`, `retire` |
| `status` | `pending`, `completed`, `abandoned_not_dispatched` (unsent prompt, proven validation preparation or unused synchronous promotion at the exact old tip) |
| `intent_json` | Exact intended identity persisted **before** the external effect (FR-002) |
| `observed_json` | Actual observation used to reconcile/complete |
| `created_at`, `completed_at` | Ordering evidence |

Per-kind intent/observation:
- `retire` binds the batch and authority digest, work branch and checkpoint commit/tree, destination and F0, full accepted value and original byte digest (both null if absent), reason, prior operation and blocker. Preserve the blocker here before clearing it in the terminal batch. Retry from the exact clean source or clean destination with the work ref intact. Record the returned branch and commit atomically with `retired/done`. Consumption and all existing evidence remain unchanged.
- `prompt`: intent `{session_id, prompt_message_id, attempt_id, request_hash, role, purpose, anchor_commit}`.
  Completion requires the current-turn terminal observation, not the ack.
  `abandoned_not_dispatched` only on positive proof of non-admission (e.g.
  failure before sending or authoritative native rejection). Absence from
  history/inbox plus apparent idle does not alone settle a lost POST. A
  recovered durable matching prompt is observed without replay. If the old
  admission path could still run, or durable absence cannot be established,
  HOLD; do not mint a new prompt ID to bypass ambiguity.
- `runtime_start`/`session_create`: intent binds the operator-selected frozen native profile/database and batch-owned private instance
  directory, frozen config/executable and exact expected session
  identity. Preserve PID/start/UID/process-group and actual returned identity.
  Reuse that instance's durable session history across resume. Never replace
  it with a fresh empty database while an old turn may be pending.
- `checkpoint`: intent `{anchor_commit, observation_snapshot_sha256, changed_paths, protected_check}`.
  Persist exact written tree/commit and expected/intended refs before a
  dependent ref mutation. A dirty workspace is not itself attribution proof.
- `shape`: intent `{anchor, tree, parent=E}`; record observed created commit/details and exact old/new work ref before adopting. For new batches persist the content-addressed `candidate_recipe` metadata reference before adoption. Keep the protected copy under the batch inputs by shaped commit.
- `validation`: intent `{phase, candidate, recipe_sha256, argv_sha256, candidate_recipe, readiness_turn_id (new batches)}`;
  observed = receipt file refs + real exit.
- `promotion`: intent `{destination_ref, expected_old=F0, new_value=final_commit, gate_sha256, final_tree}`.
  Reconcile: obs==expected_old → not performed (re-gate before issuing);
  obs==new_value → complete this exact effect; anything else → HOLD.
- `draft`: intent `{U0, F0, E}`; observed draft tree/stages + retained provisional commit. `activate` records exact prior checkout and intended work ref; reconcile both. `return_checkout` records expected and intended branch/head after accepted CAS; switch with `--no-overwrite-ignore` using the actual post-CAS accepted tip, not the old F0 authority. Unknown state is HOLD, not destructive reset.
- `restore`: intent `{target_anchor, allowed_paths=observed turn paths, observation_snapshot_sha256}`.

### Turn (`turns`)
One row per dispatched model prompt: `turn_id`, `batch_id`, `effect_id`,
`role` (`implement|accept`), `purpose` (`implement|readiness|final|final_followup`),
`session_id`, `prompt_message_id`, `attempt_id`, `request_hash`,
requested binding vs actual `{provider, model, variant, agent}`,
`status` (`succeeded|failed|interrupted|incomplete`),
result-envelope JSON (parsed), raw `assistant_text` receipt ref,
native export receipt ref, tool-event count, started/finished, active seconds.
The optional protected `focused_commands` receipt links observations to the
prompt, assistant, call and workspace snapshots. An evidence-only continuation
adds a turn without a checkpoint. A same-candidate evidence followup binds
finding IDs and the new turn-to-receipt digest map in the review manifest.
Cancellation/interrupt acknowledgement alone never sets `succeeded`.

New batches freeze `review_before_validation=true` in authority. Record
the independent `readiness` turn on the shaped candidate and pinned recipe
before starting a full validation. The manifest links the readiness decision
by `readiness_turn_id`. Its PASS permits that run only. A retry on unchanged
source requires a fresh readiness decision on the red receipt and the new focused evidence. Preserve the earlier
turns and receipts. Only `final` or `final_followup` can bind the applicable
receipt to a promotion verdict. Resume keeps the order frozen at admission.

### Checkpoint (`checkpoints`)
`checkpoint_id`, `batch_id`, `seq`, `commit`, `tree`, `parent`, `kind`
(`draft|provisional|shaped_final`), `source_turn_id` (nullable for draft),
retained ref name. Operational history; final product history is the single
endpoint-parent commit only.

### Validation receipt (`validation_receipts` + files)
`receipt_id`, `batch_id`, `candidate_commit/tree`, `parent`,
`recipe_sha256`, `recipe_metadata_sha256` (exact prepared candidate invocation; preserve original F0 and every evolved invocation),
`exit_code` (int, or null = lost/incomplete), `execution_complete` (bool),
`writers_reconciled` (bool, independent of test completion),
`archive_ref/sha256`, `stdout_ref/sha256`, `stderr_ref/sha256`,
`workspace_before/after` observation hashes, operational blockers/limitations,
`created_at`. Retain actual invocation and native execution facts through these
receipts. Incomplete execution cannot promote; unresolved writers keep the
original effect pending. Reference evidence is retained once by hash and exact
source and actual recipe identity in frozen authority, with operator-approved applicability. Complete exact F0 remains required for explicit and repeat admission. The approved first-target-only timing deferral without a receipt requires green final validation and cannot bypass known red or recovery. No unconditional E/T receipt for either red policy. Distinct legitimate recipe bytes alone do not invalidate references. No silent authority rewrite.
The exact independent ACCEPT turn contains the red assessment, when needed,
bound to its candidate and evidence manifest; no new disposition table,
per-test coverage registry or full derived inventory is required. Historical
receipts remain unchanged; no automatic migration of obsolete active batch state.

The initial validation intent freezes the approved invocation in
`phase=preparing`. No run is charged yet. Only this explicit phase without
any process, stream link, execution observation or receipt permits recovery
as unlaunched. Recheck the original shutdown, Git and inputs. Preserve the
old effect and directory, record `launched=false` and abandon the preparation.
Repeat normal admission, including approval, disk and budget checks, with
a new effect ID. A failure during preparation can also close the unused
intent while the underlying conflict remains blocking.

After opening exclusive streams, commit `phase=launch_possible`, the run
charge and consumption of any interruption restart authorization together
before `Popen`. A crash from this point until the exit observation is
durable leaves an uncertain launch or exit, even with no recorded PID.

An in-flight validation intent may contain `validation_observation` with the
original wait exit (or null), error/child and lane observations, process and
prepared recipe identity, immutable stdout/stderr/archive references,
before/after workspace and after Git identity, cleanliness, observation time
and elapsed time. It is committed only after raw evidence is retained, before
the final `validation_receipt` reference. Recovery materializes the same
receipt from that observation, verifies the current workspace/Git and retained
digest identities, and never performs a second wait or launch. A legacy
intent with its linked receipt remains valid. An intent without a phase,
receipt or observation retains the lost-exit HOLD.

### Finding (`findings`)
`finding_id` (controller identity namespaced by ACCEPT turn and local ID),
`batch_id`, `source_turn_id`, `status` (`open|addressed|closed`), verbatim
payload JSON (requirement, owner, evidence, required outcome, decisive
verification, blocking flag), `created_at`, `addressed_by_turn_id`,
`closed_by_accept_turn_id`. IMPLEMENT can record addressed, never close.
Only explicit independent verification of the finding on the current final
candidate closes it; omission from a later report cannot close it. Retain
all historical results and reopen affected review when material premises change.

### Accepted state (`accepted_state`, at most one row per repository)
`project_id`, `accepted_upstream=E`, `accepted_fork=final_commit`,
`batch_id`, `contract/keepers/seams` hashes **as of the final tree**,
`updated_at`. Written only when the promotion effect completes FR-015
reconciliation. The next `directed init` defaults its accepted pair from here. If the first batch retired before any acceptance, use its frozen U0/F0 for both defaults and explicit mismatch checks. Retirement never writes this table.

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

### Decision origin and admission (T032)

The immutable prompt intent identifies the submitted bytes, attempt, role,
session, binding, manifest and approved authority. Mark possible submission
before POST. On lost acknowledgement observe only that attempt. Record
`initial_source` and `initial_report` before waiting for quiescence. Link
`terminal_observation` and the aggregate `terminal_report` before export.
Keep the quiet Git and workspace observations. Retain the first correlated
`terminal_export` and link subsequent distinct `export_reads` in order
before comparing them. Objects reach protected storage before their SQLite
references. Recheck every interrupted comparison against the original
observation. A matching prompt, attempt, request digest, assistant or idle
ID makes conflicting fields material. Only unrelated reads can be set
aside. Recheck older journals' `unmatched_exports` before using a later
read. Conflicting captures stay linked and block substitution.

`opencode-session/1` attributes the exact UTF-8 user text without
transformation. It records the ordered interval through the correlated idle,
assistant identities, completion, errors and part boundaries, content and
tool-state digests and actual terminal text parts. The LF report is diagnostic.
The last assistant must stop successfully. Its last substantive text part
after all tools must supply the complete decision. No other step can fill
in missing text. A completed compaction can follow. Earlier retries, tools,
synthetic continuations and compactions can precede a complete terminal answer.

A background shell must deliver its corresponding completion before the
decision. The first idle alone does not close an operation. Retain material
continuation after idle and reject the decision, even if a later unsolicited
answer is positive. Compare the live tail after export and writer reconciliation,
before another dispatch and at review and effect admission. On session
reuse, split the full export at the controller's recorded prompts. Replay
each earlier interval against its own source and known continuation.
Identical IDs alone cannot establish that the earlier readiness still
matches. Keep ordinary live reads bounded. An old aggregate-only review
cannot confer unused permission.

Link bounded history samples in `history_fragments` before comparison.
Each digest identifies the session, visible messages and recorded turn
count. Check every overlapping identity in its original order, including
when the page starts mid-turn. Fill absent positions from retained evidence
only for comparison with the original observation. The reconstructed
interval cannot supply a new decision. An additional full export at
shutdown must independently confirm omitted history. Recheck stored
fragments on restart and check prior overlaps in `unmatched_exports`
before authorizing further work. A material disagreement remains blocking
even when the next full export agrees with the original.

Separate requests can carry identical prompt bytes, particularly after
an empty provider failure. Check the message and attempt IDs of each
known prompt against its own record. The hash alone cannot distinguish
these attempts. When reusing a receipt, recheck its recorded readiness
decision against its original part boundaries. A stable history can
faithfully reproduce a previously overlooked competing decision.

#### Closing the private generation

1. Journal validation or promotion intent under the repository lock. For
   an operator stop between review and admission, use the same closure
   procedure if the unused permission might still be needed.
2. Read one SQLite snapshot for the owned session IDs in the selected
   OpenCode v2 database. Require an event sequence, no execution claim,
   pending wake, revert, inbox work or running job. Record file identity,
   sequence and last message ID per session. This uses `mode=ro` and reads
   no provider credentials or message bodies.
3. Check native quietness, writers, session identities and actual message
   intervals. Match each live tail to the opening snapshot. Under
   `decision_stops`, key the review turn and opening sample by the full
   generation identity. Commit this record before requesting shutdown.
4. Require the supervisor's matching stop request, clean exit and process
   group absence. Compare a new snapshot with the recorded opening one.
   Persist the matching observation or a blocking conflict. A crash can
   resume this comparison. A stopped generation cannot supply a missing
   opening sample. Never launch another server solely to verify a stop.
5. Recheck Git, the frozen invocation and remaining active time before
   child creation. Shutdown consumes active time and can shorten the
   validation timeout or prevent launch. Recompute the full promotion gate
   after closure, then check stop and active time again immediately before
   issuing CAS. Only a later authorized prompt requires
   a successor generation on the same database.

This depends on OpenCode committing each event sequence together with its
session projection, on durable wake and execution claims, and on exclusive
use of the batch sessions. Other sessions' events are irrelevant. A change
during closure can conservatively block an effect even when the new event
was bookkeeping. No shared profile write lock spans a Git or process call.

At promotion, an already observed exact CAS is reconciled first. The old
tip requires the current gate and a fresh check after intent, immediately
before mutation. Any third tip blocks. Expiry at the exact old tip can
retire an unused promotion intent so explicit batch retirement stays
available. A lost validation exit never qualifies for replay.

### Rejection and recovery records

The prompt intent charges its turn and freezes the exact invocation and
optional `recovery` link in one transaction. Each new decision records the
assistant, part, idle, grammar, byte interval and hashes. Complete the effect
together with the turn, observation references, result or `rejection` and
next operation. For attributable edits persist the checkpoint intent,
retain its commit and verify the work ref before exposing the deferred HOLD.
Unexpected changes stay in place without attribution.

A later gate rejection is keyed by original turn ID in batch `rejections`.
`revocations` preserves conflicting native evidence. A settled append can
be retired only after dropping the unused permission. Compare it again
on session reuse. A response for another dispatch stays in
`unmatched_exports` while the original request remains pending. A
contradiction inside the same execution cannot be replaced by a later read.

Each `directed-recovery/1` dispatch links the previous effect, turn,
observation digest, reason and material premise to the new attempt.
Empty provider retries carry their prior count. Ordinary reassessment
carries the spent correction through provider failures. A new UUID or
commit with the same tree cannot renew that allowance. The narrow
`stat-only/1` reconciliation retains the original status, blocker, effect
ID, observation digest and before/after workspace identities. It requires
an already valid result and verified source. It adds no model charge.

`stops` keeps the intervention history independently of the current
blocker. Status joins turn IDs to retained checkpoints and subsequent
attempts. Historical records missing independent part boundaries cannot
acquire them by rereading an export. They retain their original meaning.
