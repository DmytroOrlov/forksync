# ForkSync architecture

Status: S00 (T001–T013) is independently accepted. S01 (T046–T050) implements
independent runtime registration, bounded dependency closure, controlled private
loopback launch, authenticated read-only HTTP, distinct readiness stages, trusted
command discovery, and the non-inference compatibility gate. S01 is not
self-accepted, and the actual pinned-runtime lane remains HOLD when the authorized
executable identity is unavailable.

V02 adds the protected ordinary-prompt path: explicit execution-profile selection,
trusted configuration-source isolation, pre-dispatch authorization, durable session
creation and dispatch attempts, current-turn attribution, post-execution identity
verification, ambiguity recovery, and the structured V02 gate. V02 is not
self-accepted. The actual protected-inference lane remains HOLD while the authorized
local provider endpoint is unavailable; V03 does not depend on V02 acceptance.

V03 adds the target-first controller-owned Git path: project/repository registration,
immutable target pinning, exclusive lease binding, topology preflight, genuine
rebase with backup refs and intent-before-mutation journaling, conflict/draft capture,
controller staging and continuation, committed candidate identity, fixture-scoped
checkpoint promotion, rollback, and ref/DB reconciliation. V03 fixture
checkpoints remain in a separate ref namespace and cannot seed production runs.

V04 connects those owners in `maintenance.maintain_checkpoint`. The controller
captures the initial pair or binds an accepted project checkpoint to a new run,
selects the endpoint, rebases, and dispatches a scoped assignment when Git stops
for conflict. It records an exact committed candidate, runs approved validation,
and obtains fresh independent review before promotion. Local repairs create an
immutable assignment revision and a new candidate with fresh evidence.
The deterministic lane uses a synthetic model at the HTTP boundary. The actual
Splash lane requires provider availability and observed reviewer tool enforcement.

## Scope

S00 provides:

- an installable, source-tree-runnable Python package and `forksync doctor` CLI;
- strict operator/project/run configuration authority and redacted snapshots;
- one durable SQLite owner with WAL, foreign keys, and forward-only transactional
  migrations;
- content-addressed artifact storage;
- an external-operation journal;
- durable dispatch-attempt records and session-creation operation identity;
- repository-scoped lease primitives with explicit reconciliation;
- minimal project, run, runtime, execution-profile, and agent-session identity;
- contract and cross-process restart gates.

S01 additionally provides:

- stable runtime installation identity with explicit `independent_install` and
  `controller_copy` provenance;
- executable and bounded dependency-closure manifests, private controller copies,
  replacement detection, and rejection of maintained-repository launch paths;
- controlled loopback launch with an explicit environment allowlist, isolated
  controller directories, a fresh process-memory password, process-group custody,
  and macOS libproc/`lsof` observations;
- authenticated read-only `/api/info`, `/api/model`, and `/api/command` access with
  bundled-CA attestation, literal-loopback transport, and no dispatch methods;
- separate installation, process, authenticated-info, plugin/model, and command
  registration readiness stages;
- trusted inert JSON and Markdown command probes and discovery evidence in the
  single persistence owner.

V02 additionally provides:

- strict V0 execution-profile fields for provider, registration model, provider
  modelID, reasoning variant, route, context/output bounds, tools, and role agents;
- controller-owned trusted projection of providers and role agents, plus an
  inventory of system/MDM, home, project, instruction, agent, skill, command,
  plugin, MCP, environment, and endpoint sources;
- pre-dispatch rejection of unauthorized profiles, roles, agents, models, variants,
  routes, permissions, candidate overrides, and unsupported mechanisms;
- durable `session_create` operations, `prepared`/`potentially_sent` dispatch
  ordering, current-turn terminal evidence, actual assistant identity verification,
  private prompt/terminal artifacts, and restart reconciliation without blind replay.

V02 deliberately does not implement registered-command execution, command argument
expansion, callbacks, plugin execution, focus hooks, remote provider routes, or
historical replay.

V03 additionally provides:

- repository fingerprint registration, alias-safe project paths, immutable target
  pins, and repository-scoped lease binding;
- ordinary-topology preflight for authorized checkout/branch, accepted `(U0, F0)`
  pair, clean state, target ancestry, required objects, and no in-progress Git
  operation;
- isolated explicit-argv Git execution with no hooks, signing, editors, autostash,
  submodule recursion, credential helpers, or inherited Git configuration;
- genuine `git rebase --onto U1 U0`, backup refs, durable operation intent before
  every mutation, conflict draft capture, controller-owned staging/continuation, and
  committed candidate identity;
- target-first endpoint selection from net upstream change, owners, dependencies,
  conflicts, keepers, deleted paths, and coherent decomposition;
- fixture-only checkpoint eligibility and staged promotion (`eligible -> intent ->
  ref_created -> committed -> accepted`), rollback to backup, and ref/DB
  reconciliation.

V04 uses the same promotion ordering for initial acceptance and migration.
Checkout and branch registration, the current controller lease, and exact
candidate evidence are checked at the external effect boundaries.

## Module map

| Path | Responsibility |
| --- | --- |
| `src/forksync/cli.py` | Executable entry point and read-only `doctor` inspection. |
| `src/forksync/ids.py` | Canonical entity prefixes and SHA-256 content identities. |
| `src/forksync/errors.py` | Typed fail-closed errors and exit-code contract. |
| `src/forksync/config.py` | Global/project/run configuration validation and snapshots. |
| `src/forksync/state/db.py` | Single SQLite owner, schema v6, version-aware migrations, observations. |
| `src/forksync/state/repositories.py` | Project/run/config/runtime/session/dispatch and V03 Git/checkpoint records. |
| `src/forksync/state/artifacts.py` | Content-addressed artifact publication and verified reads. |
| `src/forksync/state/journal.py` | Durable external-operation intent and transitions. |
| `src/forksync/state/locks.py` | Canonical resource keys and exclusive lease reconciliation. |
| `src/forksync/state/persistence.py` | Shared owner exposing transactions, repositories, artifacts, journal, leases. |
| `src/forksync/state/promotion.py` | Durable evidence eligibility, staged checkpoint promotion, ref/DB reconciliation. |
| `src/forksync/projects.py` | Checkout and branch registration, target pin, lease custody, and accepted starting checkpoint. |
| `src/forksync/maintenance.py` | Single-transition controller flow and target-first selection. |
| `src/forksync/evidence/collector.py` | Net upstream changes, deletions, and relevant Git blobs. |
| `src/forksync/assignment/builder.py` | Exact draft/candidate prompts and immutable revisions. |
| `src/forksync/validation/` | Operator-owned keepers and argv, execution artifacts, read-only review, and acceptance evidence. |
| `src/forksync/gitops/topology.py` | Isolated Git argv, repository observation, topology preflight, manifests. |
| `src/forksync/gitops/transaction.py` | Backup ref, genuine rebase, draft continuation, candidate identity. |
| `src/forksync/gitops/draft.py` | Immutable conflict/worktree draft capture and scope checks. |
| `src/forksync/gitops/checkpoint.py` | Checkpoint ref creation and observation. |
| `src/forksync/gitops/recovery.py` | Interruption classification, rollback, promotion reconciliation. |
| `src/forksync/runtime/identity.py` | Executable path, hash, owner, size, and alias/containment identity checks. |
| `src/forksync/runtime/registration.py` | Approved installation registration, controller copies, closure manifests, replacement classification. |
| `src/forksync/runtime/launch.py` | Startup-source preflight, explicit environment, loopback launch, process custody, macOS observations. |
| `src/forksync/runtime/http.py` | Authenticated fixed-loopback HTTP client, response validation, and ordinary session/prompt operations. |
| `src/forksync/runtime/readiness.py` | Distinct bounded readiness stages, trusted command projection, discovery evidence. |
| `src/forksync/runtime/config_isolation.py` | Controller-owned provider/agent projection and configuration-source inventory. |
| `src/forksync/runtime/authorization.py` | Pre-dispatch role/profile/model/variant/route/permission authorization. |
| `src/forksync/runtime/sessions.py` | Protected session creation, dispatch attempts, current-turn attribution, and recovery. |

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

### Schema v5

The physical schema after the V03 forward migrations contains exactly:

1. `schema_meta`
2. `artifact`
3. `project`
4. `config_snapshot`
5. `run`
6. `operation`
7. `dispatch_attempt`
8. `lock_lease`
9. `runtime_installation`
10. `execution_profile`
11. `agent_session`
12. `runtime_process_observation`
13. `trust_observation`
14. `command_manifest`
15. `repository_identity`
16. `project_path`
17. `contract_version`
18. `checkpoint`
19. `batch`
20. `draft_state`
21. `candidate`
22. `checkpoint_promotion`

`run.start_checkpoint_id` is added by the V03 promotion migration and references
`checkpoint`. `repository_identity` is keyed by project and stores the root commit,
remote fingerprint, object format, canonical fingerprint JSON, and verified path.
`project_path` resolves aliases to one canonical checkout while preserving one
primary path per project. `batch`, `draft_state`, and `candidate` model the coherent
upstream interval, immutable conflict draft, and committed candidate tree.
`checkpoint_promotion` records the staged eligibility/intent/ref/DB boundary.
`contract_version` and `checkpoint` are the required parent storage for promotion;
V03 creates approved contract fixtures and fixture checkpoints only.

`runtime_installation` retains the S00 identity columns and adds
`dependency_closure_hash`, `source` (`independent_install` or `controller_copy`),
and `owner_uid` as nullable migration columns. S00 rows remain explicitly
unverified legacy records: they are not approved runtime registrations and cannot
authorize a protected launch because they lack closure and provenance. New
approved registrations require all three fields at the repository boundary.
`source` and `owner_uid` are nullable only to preserve historical S00 rows without
fabricating their provenance.

`runtime_process_observation` records PID, owner UID, process-start identity,
executable realpath, loopback bound address, TLS CA mode, result, and optional
evidence. `trust_observation` records expected/observed/result facts for process
ownership, attestation, model inventory, command registration, and discovery
manifests. `command_manifest` records only trusted projected command sources; an
observed registry name that has no trusted source is not inserted as an authorized
template or callback. Unknown authorization facts remain `discovery_unapproved`,
`callback_authorized = 0`, an empty allowed-role list, and `argument_policy =
'none'`.

Foreign-key closure is enforced. No active foreign key references a table that
does not exist in the physical schema. `dispatch_attempt.command_manifest_id`
remains deferred to its S02 owning migration.

### Migration policy

- Supported schema version is `6`. Initialization migrates fresh files `0 -> 1 ->
  2 -> 3 -> 4 -> 5 -> 6` and existing files through the real forward migrations.
- Required physical schema verification is version-aware. Intermediate version
  checks only the tables owned through that version, so a fresh migration does not
  fail before later tables exist.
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
| `dispatch_attempt.command_manifest_id` and command-manifest authorization | Deferred; registered commands are unsupported in V0 |
| `maintenance_outcome` | V05 |

`config_snapshot.config_id` and `lock_lease.lease_id` use opaque controller UUIDs
because the accepted canonical prefix set does not define a prefix for them.
External OpenCode session identities remain opaque, separately attributable
values and are not forced into a controller prefix.

## S01 runtime registration, launch, HTTP, and readiness

### Registration and closure

- A launch identity is an approved installation row with explicit closure hash,
  source, owner UID, status, and exact executable SHA-256. Path prefixes, symbolic
  links, candidate-created directories, and copied bytes alone do not establish
  trust.
- `independent_install` accepts an already independent installation. The requested
  and resolved paths must both be outside every maintained root.
- `controller_copy` treats the authorized source as a copy input only. It verifies
  the source hash without executing it, inspects the bounded packaging closure,
  copies into a private controller-owned destination through a staging directory,
  verifies copied bytes and closure identity, checks containment and owner, and
  publishes atomically. It never overwrites an existing destination.
- The closure manifest records the executable, package metadata, packaging policy,
  bundled non-system linkage members, modes, content hashes, signature
  observations, and explicitly bounded macOS platform dependencies resolved by the
  shared cache. `/usr/local/lib` is not a trusted platform prefix. Non-system
  linkage is verified recursively within a bounded depth/file budget; dependencies
  outside the installation or inside a maintained repository are rejected.
  Unresolved `@rpath`/`@loader_path` material is a HOLD; `otool` observations alone
  are not claimed as exhaustive closure.
- Packaging policy is established from the applicable current build owner:
  `build.ts` produces a Bun-compiled executable with embedded application/plugin/
  native assets and an adjacent `package.json`; `build-node.ts` produces a Node SEA
  executable with embedded `seaAssetMap` assets and an adjacent `package.json`.
  Unknown native packaging is a HOLD. Adjacent source maps and unrelated build
  artifacts are not treated as required runtime material.
- A changed executable, changed closure, replaced installation target, missing
  executable, owner mismatch, or unverified legacy S00 row is distinguished and
  refused for launch. Replacement requires explicit re-registration; the prior
  approved identity is not silently mutated.

### Launch and process custody

- Version/help discovery and serving use the registered absolute realpath.
- The child environment is constructed from an explicit allowlist. It does not
  inherit ambient provider keys, proxy variables, TLS/CA overrides, `NODE_OPTIONS`,
  `BUN_OPTIONS`, `BUN_BE_BUN`, `DYLD_*`, or arbitrary `OPENCODE_*` settings.
- A fresh startup environment is explicitly created per process. Existing
  directories are never adopted, chmodded, or silently reused. Owner, canonical
  containment, private modes, symlinks, HOME emptiness, exact trusted projection
  files, and the absence of unexpected executable configuration are verified
  before launch. The trusted source hashes are rechecked before discovery evidence
  is persisted.
- Isolated HOME, XDG, temporary, config, state, and working directories are
  controller-owned. A fresh cryptographically random password is passed only in the
  child environment; it is never placed in argv, logs, config artifacts, or
  evidence.
- Launch reloads the current durable registration and rejects a stale or superseded
  dataclass snapshot. It re-verifies the approved executable hash, realpath,
  installation containment, owner, closure, and outside-maintained-root boundary
  immediately before spawn and in version discovery.
- The launched command is `serve --hostname 127.0.0.1 --port <controller-selected>`
  with `--tls-ca-mode=bundled`.
- macOS process observations use libproc for PID, UID, process start, and
  executable path, and `lsof` for listeners. The only accepted listener is exactly
  `127.0.0.1:<port>`; wildcard, external IPv4, unspecified IPv6, and any second
  non-loopback listener on the protected port are rejected. A server on the
  expected port is not readiness; the observed process must be the owned child.
- Synthetic script fixtures use an explicitly probed interpreter executable. The
  native lane never receives an interpreter exception.
- Termination is limited to the owned process group and verifies process-start
  identity before signalling. Successful termination requires establishing that
  the group is inactive. A surviving child, unknown ownership, or an already
  exited leader with a live group is a persistent cleanup blocker. There is no
  `pkill`, `killall`, or process-name pattern matching.

### Authenticated HTTP and readiness

- The HTTP client is fixed to the literal `127.0.0.1` host, uses Basic auth
  `opencode:<password>`, ignores proxy environment settings, never follows
  redirects, and does not expose arbitrary URL fetching, prompt dispatch, command
  dispatch, or mutation methods. A request-local watchdog and chunked deadline
  checks bound connection, headers, and body; continuous slow data cannot extend a
  request past its deadline. Duplicate JSON object keys are rejected.
- Models are keyed by provider-qualified identity `(providerID, id)`. A distinct
  `modelID` is preserved. The same registration id in two providers is valid;
  duplicates within one provider are rejected. `id`, `modelID`, and `providerID`
  are not required to be arbitrarily equal.
- `/api/info` must report the owned PID, the registered version, and mandatory
  `tlsCaMode = "bundled"`. Missing, system, unknown, or malformed attestation
  fails. A wrong-password probe must be rejected before readiness is claimed.
- `/api/model` and `/api/command` are location-bound. The returned directory must
  equal the authorized isolated fixture location. Model inventories may be
  transiently empty or return 503 while plugins settle; discovery polls to a
  bounded monotonic deadline. An inventory that remains empty is an explicit HOLD,
  distinct from claimed model availability.
- Command registration polls a bounded deadline for the trusted inert JSON and
  Markdown probes. Initial emptiness is not a defect; a missing required probe
  after the deadline is a precise HOLD. `speckit.implement` is not a prerequisite.
  Additional legitimate built-in commands are observations, not a failure.
- Wrong-password rejection is part of the successful readiness obligation. The
  registered version is authoritative. Process/executable/listener identity and the
  trusted source hashes are re-observed before successful evidence is persisted.
- Observed command names never authorize execution. S01 records trusted source
  files, hashes, template identities, harmless templates, and unapproved discovery
  status only; all S01 manifests remain `discovery_unapproved` with no callback or
  argument authorization.

### S01 limitations

S01 non-inference compatibility was exercised successfully through the production
registration, launch, HTTP, and readiness owners against the operator-authorized
pinned executable. The approved controller copy is retained in private controller
state outside both maintained repositories; a rebuilt source does not overwrite it.
The actual gate remains explicitly HOLD whenever the operator pin is absent,
changed, or cannot be verified.

S01 does not establish protected inference, provider-route trust, Terra Low actual
execution identity, complete configuration-source isolation, session permissions,
registered-command execution or argument safety, current-turn terminal
attribution, focus behavior, ambiguous-runtime reconciliation, or complete FS1
acceptance.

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

S00 does not establish the S01 runtime guarantees, and S01 does not establish:
protected inference, Terra Low execution identity, provider-route trust, complete
configuration isolation, session permissions, command execution, terminal
attribution, focus behavior, or runtime reconciliation. S00 additionally does not
establish: runtime compatibility/readiness, Terra Low inference,
provider authentication, OpenCode HTTP/command dispatch, registered-command
safety, complete project onboarding, target resolution, Git mutation/rebase,
checkpoint promotion, evidence collection, assignments, validation/review,
calibration, historical replay, autonomous maintenance, or Final Convergence.
`forksync doctor` therefore reports `blocked` with exit code `3` even when the
foundation database and configuration are healthy.

## V03 Git path and fixture boundary

The V03 integration demonstration is:

```sh
PYTHONPATH=src python -m unittest tests.integration.test_v03_git_target_first -v
```

It creates disposable repositories beneath the system temporary root and exercises
the production `gitops`/`promotion` path, not a test-only Git implementation:

- target-first selection from the pinned final target, with the requested target
  evaluated before any earlier coherent endpoint;
- repository fingerprint registration, immutable target pin, alias-safe lease, and
  ordinary topology preflight;
- `git rebase --onto U1 U0` with a journaled intent, backup ref, genuine upstream
  ancestry, and no intermediate fork checkpoint;
- conflict draft capture with index-stage identities and worktree hashes before an
  authorized edit; controller staging and continuation after the edit;
- committed candidate identity bound to the selected upstream endpoint and accepted
  base;
- fixture-scoped promotion and ref/DB reconciliation, rollback to the backup ref,
  lease/child safety, and preservation of accepted checkpoint refs.

The promotion seam requires `fixture_only=True`, the explicit
`v03_integration_fixture` basis, and a repository beneath the system temporary root.
A non-fixture request reports `production_acceptance_requires_v04` and creates no
checkpoint ref or accepted checkpoint. V03 does not claim real initial acceptance,
keeper validation, behavioral acceptance, or independent review.

## V04 demonstration

Run the deterministic transition from the repository root.

```sh
PYTHONPATH=src python3 -m unittest tests.integration.test_v04_acceptance.V04AcceptanceTests.test_synthetic_model_complete_transition
```

The structured gate also runs repair and rejection scenarios. The real-only
option uses the retained approved OpenCode installation, a reachable Splash
route at `127.0.0.1:8002`, and the explicitly supplied
`FORKSYNC_V02_PROVIDER_API_KEY` environment variable.

```sh
PYTHONPATH=src python3 -m tests.support.v0_gate --milestone V04 --actual-only
```

The gate exits with code 3 when protected inference or actual reviewer tool
enforcement remains on HOLD.
