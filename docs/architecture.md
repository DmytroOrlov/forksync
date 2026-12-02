# ForkSync Architecture — S00 Foundation

Status: S00 (T001–T013) is implemented and awaiting independent acceptance. This
document describes only the durable controller foundation. It does not claim
runtime readiness, autonomous maintenance, operational Git integration, or
historical acceptance.

## Scope

S00 provides:

- an installable, source-tree-runnable Python package and `forksync doctor` CLI;
- strict operator/project/run configuration authority and redacted snapshots;
- one durable SQLite owner with schema v1, WAL, foreign keys, and forward-only
  transactional migrations;
- content-addressed artifact storage;
- an external-operation journal;
- durable dispatch-attempt records and session-creation operation identity;
- repository-scoped lease primitives with explicit reconciliation;
- minimal project, run, runtime, execution-profile, and agent-session identity;
- contract and cross-process restart gates.

S00 deliberately does not implement OpenCode authorization/HTTP dispatch, runtime
launch or readiness, provider authentication, Git rebase/promotion, evidence
collection, assignments, validation/review, calibration, historical replay, or
autonomous maintenance.

## Module map

| Path | Responsibility |
| --- | --- |
| `src/forksync/cli.py` | Executable entry point and read-only `doctor` inspection. |
| `src/forksync/ids.py` | Canonical entity prefixes and SHA-256 content identities. |
| `src/forksync/errors.py` | Typed fail-closed errors and exit-code contract. |
| `src/forksync/config.py` | Global/project/run configuration validation and snapshots. |
| `src/forksync/state/db.py` | Single SQLite owner, schema v1, migrations, observations. |
| `src/forksync/state/repositories.py` | Project/run/config/runtime/session/dispatch records and guards. |
| `src/forksync/state/artifacts.py` | Content-addressed artifact publication and verified reads. |
| `src/forksync/state/journal.py` | Durable external-operation intent and transitions. |
| `src/forksync/state/locks.py` | Canonical resource keys and exclusive lease reconciliation. |
| `src/forksync/state/persistence.py` | Shared owner exposing transactions, repositories, artifacts, journal, leases. |

`Persistence` is the only production composition root. Runtime, Git, evidence,
and workflow slices must consume it rather than opening a second state owner.

## State ownership

- One SQLite database per controller state location. The default is
  `$FORKSYNC_STATE` or `~/.local/state/forksync/state.db`.
- Artifacts live under a controller-owned state-relative directory
  (`<state dir>/artifacts` by default). Artifact paths are derived from SHA-256,
  never supplied by callers.
- Every durable timestamp is UTC epoch milliseconds.
- Writes use `BEGIN IMMEDIATE`; reads use query-only connections. Connections are
  short-lived and closed deterministically. No SQLite transaction is held across
  an external request.
- `PRAGMA foreign_keys = ON` is enabled on every connection. Actual-file
  databases are verified to use WAL.
- `schema_meta` is the sole schema-version authority. `PRAGMA user_version` is
  not used.
- No ORM, event-sourcing framework, second database, or general repository
  framework is introduced.

### Schema v1

The physical S00 schema contains exactly:

1. `schema_meta`
2. `artifact`
3. `project`
4. `config_snapshot`
5. `run`
6. `operation`
7. `dispatch_attempt`
8. `lock_lease`
9. `runtime_installation` (minimum identity)
10. `execution_profile` (minimum identity)
11. `agent_session` (minimum identity)

Foreign-key closure is enforced. No active foreign key references a table that
does not exist in the physical schema. Minimal parent identity rows exist so
dispatch attribution does not require disabling foreign keys.

### Migration policy

- Initial schema version is `1`.
- Migrations are forward-only and transactional.
- Each migration is executed as individual statements inside an explicit
  transaction; `executescript` is not used for migrations.
- Before migrating an existing database, a backup is created with SQLite's
  backup API.
- A failing migration is rolled back and reports its failing version. The prior
  schema and data remain intact.
- Before `COMMIT`, the migration verifies the target authority, mandatory physical
  tables, foreign-key parent closure, SQLite integrity, and foreign-key validity.
  A reference to an absent parent is rejected even when no child rows exist.
- A post-`COMMIT` synchronization failure is reported as a distinct durable-state
  uncertainty with the committed version; it is never described as a rollback.
- A newer schema is refused before modification. `Database.transaction()` is the
  sole ordinary write boundary; it performs a read-only compatibility preflight,
  opens the internal connection, enters `BEGIN IMMEDIATE`, and rechecks the version
  inside the transaction. Public `connect()` exposes read-only access only;
  explicit public writable requests fail with a typed diagnostic.
- An unknown schema (tables without `schema_meta`, or an empty/invalid authority)
  is a fatal state failure.
- Initialization verification checks required tables, foreign-key parent closure,
  SQLite integrity, foreign-key violations, and WAL mode.

### Deferred fields and future owners

S00 does not create the full future domain schema. Deferred fields are added by
their owning slice through the same forward-only migration policy:

| Deferred item | Future owner |
| --- | --- |
| `run.start_checkpoint_id` and checkpoint tables | S04 / T064 |
| `dispatch_attempt.command_manifest_id` and command manifest | S02 / T054 |
| `dispatch_attempt.assignment_id`/`assignment_version` foreign key and assignment tables | S06 |
| Full `runtime_installation` fields and behavior | S01 / T046 |
| Full `execution_profile` fields and behavior | S02 / T052 |
| `agent_session.process_observation_id`, assignment/delegation/export fields | S01/S02/S06 |
| Full Git alias/repository identity and crash recovery | S04/S05 |
| Evidence, validation, review, checkpoint, calibration tables | Later owning slices |

`config_snapshot.config_id` and `lock_lease.lease_id` use opaque controller UUIDs
because the accepted canonical prefix set does not define a prefix for them.
External OpenCode session identities remain opaque, separately attributable
values and are not forced into a controller prefix.

## Artifact ownership

Publication order is:

1. validate destination containment;
2. write a temporary file in the destination filesystem;
3. flush and `fsync` the file;
4. atomically rename into the SHA-256-derived destination;
5. synchronize directory metadata;
6. insert the metadata row through the single SQLite owner.

A failure before metadata insertion may leave an orphan content object; it must
never leave metadata referencing missing content. Registration revalidates the
pending SHA-256, size, media type, canonical content-derived path, and the actual
published bytes before creating any metadata row. Identical content is
deduplicated only when its media-type metadata agrees, including repeated
registration inside one transaction. Reads verify both exact size and SHA-256.
Missing, corrupt, noncanonical, or path-escaping content is an explicit integrity
or security failure.

S00 retains orphan content and refuses destructive pruning. `find_orphans()`
remains diagnostic. A missing or incomplete reference scan is rejected, and a
caller-supplied "complete" scan cannot authorize deletion before the full
reference model and a crash-safe cross-store deletion protocol exist. A no-op is
returned only when no deletion would be needed.

## External-operation ordering

The journal records controller decisions and facts; it does not execute external
operations.

1. `intended` is committed with operation identity, intent, preconditions, and
   expected old/new state before an external boundary.
2. `started` is recorded when the boundary is entered.
3. `completed`, `failed`, or `ambiguous` records the observed result.
4. An ambiguous operation may later become completed with attributable observed
   and result evidence, or definitively failed only when the persisted result
   explicitly declares `definitive: true` with `status: failed` (and no
   contradictory outcome). Timeout, pending, missing, false, or integer marker
   values do not resolve ambiguity. For ambiguous session creation, completion
   additionally requires a nonempty observed `session_id`, the same result
   `session_id`, and `status: created`. Recovery resolves the original operation ID.
5. Operation identity fields are immutable by trigger. Invalid transitions are
   rejected, and ordinary observation cannot overwrite terminal facts.

### Session creation and dispatch are distinct

Session creation has its own durable `operation` with
`subject_type='session_create'`. The actual session identity must be reconciled
and recorded before a prompt/command attempt can be prepared. Correlation uses
the specific top-level `observed.session_id` and `result.session_id` values; a
requested subject ID, a nested occurrence, or an arbitrary matching identity is
insufficient. Contradictory observed/result identities and unresolved
session-creation operations fail closed. Ambiguous session creation blocks
dispatch preparation and dispatch eligibility until the original operation is
recovered.

A `dispatch_attempt` lifecycle is:

```text
prepared
  -> failed (definite pre-boundary failure)
  -> potentially_sent
       -> terminal_observed -> reconciled
       -> ambiguous -> terminal_observed -> reconciled
```

`phase` is controller lifecycle; `execution_outcome` is the external result
(`not_sent`, `admitted`, `completed`, `failed`, `unknown`). `potentially_sent` is
committed before the external request boundary and is never treated as definitely
not sent. Dispatch role/kind must match the actual session role. Planning,
review, and implementation attempts use their own role sessions;
`validation_feedback` uses the implementation session.

`potentially_sent` rechecks session readiness, same-session unresolved attempts,
and the prior-session baseline inside the same write transaction that commits the
transition. A read-only eligibility check is diagnostic, not the authority.
Another send in the same session is blocked while a prior attempt is
`potentially_sent`, `ambiguous`, or `terminal_observed` but unreconciled.

Admission (`admitted`) is not terminal completion. Only a successful 2xx HTTP
response may be recorded through the admission API; error, redirect, and
informational responses are rejected and leave the attempt possibly-sent with an
unknown outcome. If admission is established without a stored HTTP response,
explicit current-attempt observation evidence is required. HTTP 204 records
admission only and leaves the attempt nonterminal. A known admitted fact is
preserved when the attempt later becomes ambiguous.

Terminal observation requires `completed` or definitively `failed`, plus
non-empty evidence correlated to the current attempt ID, request hash, session
ID, a new terminal observation identity, outcome, the applicable prior baseline,
and the stored admission identity whenever that identity is nonempty. Missing or
mismatched admission identity is rejected. Already-used terminal identities are
rejected. Reconciliation supplements rather than replaces the accepted terminal
evidence.

S00 proves durable storage, correlation shape, and transition enforcement only.
It does not prove OpenCode event authenticity, transport-specific correlation,
admission, terminal attribution, or runtime reconciliation.

## Lease reconciliation

- One active lease per canonical resource key. Existing resources are identified
  by filesystem device/inode identity; pre-prefixed keys are rejected, dot
  components and symlink aliases resolve to the same identity, and unrelated or
  case-distinct directories are not conflated.
- A lease records the project/run, owner PID and process-start identity, child
  observations, acquisition/expiry/reconciliation times, and status. The run must
  belong to the same project.
- Expiry alone does not authorize acquisition. A dead owner PID alone does not
  authorize acquisition.
- All previously recorded child identities must be explicitly resolved. An omitted
  child is unknown, not inactive. PID reuse, conflicting process-start identities,
  unknown activity, surviving children, and unresolved external operations remain
  blocking. New observations supplement, but cannot erase, retained facts.
- Child observations are normalized by exact PID/process-start identity.
  Identical duplicates are deduplicated; contradictory activity observations for
  one identity become blocking unknown, independent of input ordering. An unknown
  process-start identity cannot positively resolve a previously active child.
- Before release or takeover, the same write transaction consults durable operation
  records and dispatch attempts for the lease run (or conservatively for the lease
  project when no run is recorded). Intended, started, ambiguous operations and
  potentially-sent, ambiguous, or terminal-observed-but-unreconciled attempts block.
  A caller's resolved boolean cannot override contradictory durable state.
- Normal owner release and recovery takeover share the same reconciliation checks
  and require an explicit `LeaseObservation`; there is no no-observation release.
  Normal release may occur while the legitimate owner is alive; recovery takeover
  additionally requires the prior owner to be safely inactive or reconciled.
  Legitimate reconciliation of the durable records permits later release or takeover.
- Wrong owners cannot release or reconcile.
- This is not full Git repository/common-directory identity resolution; that
  belongs to S04/S05.

## Configuration authority

Global configuration is operator-owned and may contain runtime profiles, limits,
security policy, and calibration defaults. It cannot declare projects.
Controller-owned project configuration is selected by `project.active_config_id`;
run inputs are immutable snapshots. Lower authorities may tighten security and
limits, but cannot expand trust, acceptance authority, limits, or calibration
transfer. See `docs/configuration.md`.

Configuration persistence revalidates canonical content at the repository
boundary; a matching hash alone is not authorization. Global snapshots are
validated directly. Project snapshots bind and validate their exact global parent.
Run snapshots bind exact global and project parent identities, validate against
the effective project policy, and freeze the effective run settings. Parent
references are stored in the canonical snapshot document, not reconstructed from
whichever configuration is current later. Parent artifact verification reads
through the caller's active transaction connection, so a parent created earlier in
the same transaction is visible. Mutable derived configuration views are not
authority: authorization is reconstructed from the fixed canonical bytes and
verified hash.

## S00 test gate and evidence contract

The exact complete S00 gate is:

```sh
PYTHONPATH=src python -m unittest \
  tests.unit.test_ids \
  tests.unit.test_errors \
  tests.unit.test_config \
  tests.unit.test_cli \
  tests.unit.test_state_db \
  tests.unit.test_state_artifacts \
  tests.unit.test_state_journal \
  tests.unit.test_state_dispatch_attempts \
  tests.unit.test_state_locks \
  tests.unit.test_state_repositories \
  tests.contract.test_foundation_gate \
  tests.integration.test_foundation_restart -v
```

All twelve modules must execute exactly once in the actual gate. No mandatory
skip, missing module, zero-selected test, unknown outcome, or masked nonzero exit
is acceptable. The contract module inspects loader discovery for every required
module, while actual execution evidence comes from the outer gate runner. The
final evidence must retain:

- repository root and actual source identity;
- Python executable/version and SQLite version;
- exact argv, working directory, environment-relevant paths, return code, raw
  stdout/stderr, executed test identities, counts, failures/errors/skips;
- SHA-256 source manifest for S00 production code, tests, `pyproject.toml`, and
  documentation;
- protected specification, plan, tasks, data-model, and Constitution identities;
- explicit unexecuted obligations and negative-control results.

Restart and durability evidence uses real temporary SQLite files and, for the
integration gate, a separate Python process. In-memory fakes cannot establish
recovery acceptance.

## Honest S00 limits

S00 does not establish: runtime compatibility/readiness, Terra Low inference,
provider authentication, OpenCode HTTP/command dispatch, registered-command
safety, complete project onboarding, target resolution, Git mutation/rebase,
checkpoint promotion, evidence collection, assignments, validation/review,
calibration, historical replay, autonomous maintenance, or Final Convergence.
`forksync doctor` therefore reports `blocked` with exit code `3` even when the
foundation database and configuration are healthy.
