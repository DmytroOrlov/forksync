# Data Model: Directed Maintenance (001)

[Documentation index](../../docs/README.md) · [Write ordering](#invariants) · [Decision verification](#decision-origin-and-admission-t032) · [Recovery](quickstart.md#resume-a-held-update)

The private journal lives at `<git-common-dir>/forksync-directed/`.
It holds `state.db`, frozen `inputs/<batch_id>/` and content-addressed
`receipts/<batch_id>/`. The checkout also has disposable agent-visible
copies under the ignored `node_modules/.forksync-inputs/`. The controller
verifies these copies against its protected originals. A Git push cannot
transfer the journal or restore a batch in another clone.

The [SQLite schema](../../src/forksync/directed/state.py) has four tables.
`local_state` holds settings and pre-batch evidence. `batches` stores frozen
authority and evolving details. `effects` records intended and observed
operations. `accepted_state` holds the last delivered pair. Turns, checkpoints,
findings and validation references are nested records inside batch details.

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
| Column | Meaning |
|---|---|
| `batch_id` | Primary key, `b-` followed by 32 hexadecimal digits |
| `project_id` | Project from the approved configuration |
| `status` | `active`, `hold`, `accepted` or `retired` |
| `authority_json`, `authority_sha256` | Frozen configuration, protected document and instruction references, recipe, policy, runtime, limits and authority digest |
| `next_operation` | Durable next controller step |
| `details_json` | Current operational state and retained history |

The approved destination is `authority.config.destination_branch`.
The controller reads these fields from the decoded `details_json`.

| Keys | Meaning |
|---|---|
| `initial_branch`, `initial_destination`, `destination_expected`, `work_branch` | Starting branch, original destination tip if present, F0 expected for promotion and engineering branch |
| `draft`, `current_checkpoint`, `final_candidate` | Initial integration, current recoverable work and exact shaped candidate when available |
| `runtime`, `sessions`, `session_history` | Private generation, verified launch evidence and distinct role sessions |
| `admission_activity` (optional) | Private map of sessions observed active during admission, terminal observation or release. First sighting includes time, operation and pending effect ID when available. It confers no session ownership. |
| `turns`, `checkpoints`, `findings`, `pending_knowledge` | Attributed decisions, retained commits, review issues and proposals |
| `last_validation`, `validation_ref`, `final_review` | Applicable execution evidence and review when available |
| `consumption`, `amendments`, `blocker` | Cumulative turns, validation runs and active seconds, authorized changes and current HOLD |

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

The following summaries describe the facts bound by each operation. Some identities come from the frozen batch or an intermediate observation. See the [Git steps](../../src/forksync/directed/gitsteps.py) and [controller](../../src/forksync/directed/controller.py) for the serialized fields.

- `destination_init` records the branch, observed old value and intended F0 before creating a missing destination.
- `retire` binds the batch and authority digest, work branch and checkpoint commit/tree, destination and F0, full accepted value and original byte digest (both null if absent), reason, prior operation and blocker. Preserve the blocker here before clearing it in the terminal batch. Retry from the exact clean source or clean destination with the work ref intact. Record the returned branch and commit atomically with `retired/done`. Consumption and all existing evidence remain unchanged.
- `prompt` binds the session, prompt and attempt IDs, request hash, role, purpose and anchor commit.
  Persist `sent=false` with the reservation. Before sending, record activity
  from the private service before an internal wait can hide a peer. Check
  observed sessions and their descendant jobs again even after restart.
  Retain peers first seen while settling the response before another read
  can hide them. A peer gets no cancellation authority or open-ended wait.
  Before the first POST to a role session require empty message history.
  On reuse check the recorded dispatch boundaries.
  Repeat the read-only checks within one wait window bounded by quiescence,
  active time and the applicable turn deadline. Recheck prior decisions,
  session binding, workspace and Git identity. Record the affirmative
  inventory and `sent=true` together before POST. A crash from this point
  requires reconciliation of the same request. Both the dispatch intent
  and retained observation must show no active sessions, inbox items or
  pending approvals before a result can authorize work. A conflict blocks
  dependent actions, including reuse of an older completed review.
  An already completed destination update still reconciles by exact tip.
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
- `checkpoint` binds the prior checkpoint, observed workspace, source turn and work branch.
  Persist exact written tree/commit and expected/intended refs before a
  dependent ref mutation. A dirty workspace is not itself attribution proof.
- `shape` binds the old checkpoint, branch and series base E. A disposable index starts at E. The intent creation time fixes the committer timestamp. A retry before recording the new tip can recreate identical unreachable objects without changing the checkout. Persist the complete candidate and explicit ownership choices before retention or work-ref CAS. Recovery verifies the same candidate against the checkpoint tree and frozen series, accepts only the old or intended work tip, and checks the exact clean workspace. For new batches persist the content-addressed `candidate_recipe` metadata reference before adoption. Keep the protected copy under the batch inputs by shaped commit.
- `validation`: intent `{phase, candidate, recipe_sha256, argv_sha256, candidate_recipe, readiness_turn_id (new batches)}`;
  observed = receipt file refs + real exit.
- `promotion`: intent `{destination_ref, expected_old=F0, new_value=final_commit, gate_sha256, final_tree}`.
  Reconcile: obs==expected_old → not performed (re-gate before issuing);
  obs==new_value → complete this exact effect; anything else → HOLD.
- `draft` anchors F0 and uses the frozen U0/F0/E interval. Retain the draft tree, stages and provisional commit. `activate` records exact prior checkout and intended work ref; reconcile both. `return_checkout` records expected and intended branch/head after accepted CAS; switch with `--no-overwrite-ignore` using the actual post-CAS accepted tip, not the old F0 authority. Unknown state is HOLD, not destructive reset.
- `restore` limits recovery to the recorded anchor and attributed turn paths.

### Turn (`turns`)

A prompt in flight belongs to the pending effect. On completion the
controller appends a turn to `details.turns` and resolves the effect in
the same transaction. Each turn links the batch, effect, turn and prompt
identities, role, purpose, manifest, requested and actual bindings, request
hash, times and tool count. A recorded turn has `status=succeeded` or
`incomplete`. Consult the native observation for the original outcome.
The record retains the parsed result or null, decision metadata and
`report`, `export` and `observation` references.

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
`details.checkpoints` starts with `kind=draft` at sequence zero. Each
`kind=implement` entry identifies the source turn. Entries retain
`checkpoint_id`, `batch_id`, `seq`, `commit`, `tree`, `parent` and `retained_ref`.
Shaping updates `current_checkpoint` and `final_candidate` separately.
An optional `config.reference_series` pins the ordered Git objects. The draft step retains them under controller refs. For that selection `final_candidate.series` lists delivered IDs oldest first. The first has only E as parent and each later commit only its predecessor. The candidate and validation receipt always name the tip’s actual immediate parent. Without a series the one delivered commit has only E as parent.

### Validation receipt

The validation effect ID is the `receipt_id`. The pending intent links the
immutable receipt under `validation_receipt`. Batch details use
`validation_ref` and `last_validation`. The [receipt builder](../../src/forksync/directed/validation.py)
records the batch, candidate commit, tree and parent, recipe and metadata
digests, argv, working directory, process, actual exit, streams, archive,
before and after workspace hashes, gaps, timing and separate
`execution_complete` and `writers_reconciled` flags.

An unknown exit or incomplete execution blocks promotion. Unresolved writers
keep the original effect pending. The [reference policy](contracts/validation-receipt.md#acceptance-and-reference-evidence-fr-011012)
governs first-target measurement deferral, exact F0 reuse and assessment of
a complete nonzero result. Keep the source, recipe, digest and applicability
of each reference. A changed recipe alone cannot establish or disprove
applicability.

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
`payload` (requirement, owner, evidence, required outcome, decisive
verification, blocking flag), `created_at`, `addressed_by_turn_id`,
`closed_by_accept_turn_id`. IMPLEMENT can record addressed, never close.
Only explicit independent verification of the finding on the current final
candidate closes it; omission from a later report cannot close it. Retain
all historical results and reopen affected review when material premises change.

With ACCEPT v6 the invocation manifest derives `resolution_bases`, `proposal_digests`, `changed_knowledge` and `witnesses` from the shaped tree and existing history. The protected proposal index links exact text to each source turn and document. A successful review retains its explanations in the original result. Reconstruct the questions from that dispatch, including its short references. No mutable disposition table or new effect. Evidence-only requests for existing findings use canonical IDs in the parsed result. Reopening one on the same tree supersedes its earlier clearance for follow-up.

[ACCEPT v7](contracts/operation-results.md#runtime-citations-with-accept-v7)
keeps that layout. The original finding payload owns `runtime` and optional
`observations`. For runtime findings without pins the IMPLEMENT manifest
lists eligible IDs in `observation_requests`. Only the result linked by
`addressed_by_turn_id` can supply the alternative targets. Derive the
runtime entry in `resolution_bases` from these records at dispatch. The
closing reviewer cannot supply or revise the target lines. The dispatch
binds the checkout, allowed sources, exact earlier W links and the
applicable validation receipt. A source trace has
only the candidate basis. A scheduled answer cannot carry forward as
verified. Later explicit missing-evidence decisions reopen a readiness
answer even if a subsequent handoff concerns another ID. Use the latest
linked evidence for each reopened ID on this candidate and receipt. A
request made before validation cannot exclude the new receipt.

[ACCEPT v8](contracts/operation-results.md#runtime-citations-with-accept-v8)
adds `operations` to the same runtime question. The finding payload can
pin these independently of `observations`. A missing list permits
IMPLEMENT v8 to supply it for an addressed ID in `operation_requests`.
Freeze the derived lists and control associations in the existing manifest
before POST. No new journal record or mutation of the original finding.

The current review's focused evidence only exists after execution. Retain
the correlated export and focused receipt before linking the decision.
For a current citation, the decision records `focused_sha256` and zero-based
`command_indices` by canonical finding ID in cited line order. W citations
already have immutable indices and digests. A lane citation selects a
specific command in the receipt's existing archive. Reproduce the decision
from the retained native part and evidence on the normal gate and on
recovery. The existing receipt
check replays readiness as well. A prompt with a rejected result confers
no clearance. Only reconciliation of the destination CAS marks a finding
closed.

### Accepted state (`accepted_state`, at most one row per repository)
Keyed by `project_id`. The `value_json` object records `project_id`,
`accepted_upstream=E`, `accepted_fork=final_commit`, `batch_id`,
`knowledge` and `updated_at`. The controller hashes the tracked documents
in the final tree. Entries in `pending_knowledge` do not edit those documents
or automatically carry into the next baseline. IMPLEMENT writes verified changes before checkpointing. ACCEPT reviews them before validation and again at final judgment. See the historical [observed gap](research.md#p1--accumulated-knowledge-is-not-published-with-the-accepted-baseline).

The controller writes this row only when it reconciles the observed
promotion under FR-015. The next `directed init` defaults its accepted pair from here. If the first batch retired before any acceptance, use its frozen U0/F0 for both defaults and explicit mismatch checks. Retirement never writes this table.

### Immutable receipts (files)
Write-once (`O_EXCL`), content-addressed by sha256 under
`receipts/<batch_id>/`: turn exports, assistant texts, validation
stdout/stderr/archive copies. References store `{path, sha256}`.
Promotion-critical refs are re-hashed at the gate (mismatch = HOLD).

## Invariants

For a new promotion the controller checks final acceptance, journals the
expected and intended tips, closes the private runtime, repeats the gate,
checks stop and budget, then performs Git compare-and-swap. It reads back
the tip before committing the effect outcome, accepted pair, finding closure
and `return_checkout` step in one SQLite transaction. Git and SQLite commit
separately. A crash between them requires observing the ref on resume.
An exact new tip completes that intent once. The original tip requires
a fresh gate before any new write. Any third tip blocks promotion.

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

A new `DIRECTED_REPORT_DEFECT` can record `eligibility=clarify` and
`charged_turns` at rejection. Persist that outcome before the checkpoint,
then finish the checkpoint before admitting a correction. The session
creation intent records its permission slot. Keep the session ID in
`session_history` for finality even after releasing its slot. The prompt
manifest binds `recovery.clarification` (1 or 2), the originating turn
in `correction`, the immediately prior observation and a `report_anchor`
digest for immutable claims. On `fields/1` clarification dispatches only,
`report_fields` binds the originating observation digest, retained values
and requested corrections inside the hashed manifest. Both attempts use
the same original decision. A failed correction cannot supply new defaults.
The response fragment digest covers the model's actual reply. The result
digest covers the fully assembled and validated report.
Count reservations since rejection against
the two slots, including abandoned unsent prompts. A pending prompt keeps
its own number. Neither resume nor model substitution refreshes the count.
An empty provider failure inside clarification uses the remaining slot.
A completed correction can reference original command facts by turn ID.
The original status stays incomplete and its result stays null.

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
