# Implementation Plan: ForkSync v0.1 — Architecture and Control Flow (Proposal)

**Feature directory**: `specs/001-autonomous-fork-maintenance`

**Date**: 2026-12-04

**Revised**: 2026-12-04 (R01–R15 targeted correction).

**Approved**: 2026-12-04 by the operator; Tasks generation authorized.

**Spec**: [spec.md](spec.md) — SHA-256 `3472be24a85cb592271cd5c901f877fca400a8a653550b620ba29eafee02d3a5`

**Constitution**: [.specify/memory/constitution.md](../../.specify/memory/constitution.md) v2.0.0
— SHA-256 `c252880ff122629018a830da9f945ff40d47b3021cf95622d168c233ef821a7d`, retained without
amendment.

**Superseded V0 archive**:
[`design-history/pre-v01-2026-12-04/README.md`](../../design-history/pre-v01-2026-12-04/README.md)

**Status**: **Approved v0.1 architecture; Tasks generation authorized.** This plan does not by
itself authorize implementation, Analyze, inference, Git mutation, schema migration, historical
run, or acceptance. S00/S01 acceptance remains under Constitution 1.0.0.

## 1. Summary

ForkSync v0.1 is a small deterministic Python controller for autonomous fork maintenance. It
advances an accepted fork to a pinned upstream target, preserves approved customizations, runs
approved validation through the controller, obtains fresh independent review, and accepts only an
exact final-shaped candidate commit.

The design deliberately does not inherit the V0 proof of concept wholesale. It extracts the
proven mechanisms that serve the maintenance path and leaves the approximate 20,575-line,
32-table experiment behind. Source and draft snapshots live in Git; SQLite holds only the small
operational state needed for a run, its assignments, obligations, progress, and one pending
external effect.

The primary path is:

```text
onboard/accept checkpoint -> pin final target -> target-first endpoint assessment
  -> net-delta draft -> coherent assignments -> adapt
  -> final-shaped candidate -> controller validation -> fresh review
  -> repair or exact acceptance -> next interval or actionable HOLD
```

The same configured non-frontier model serves planning, implementation, and independent review.
The controller must autonomously choose meaningful endpoints for arbitrary accepted pairs and
pinned targets; it may adapt directly, decompose at the same endpoint, acquire bounded evidence,
or justify an earlier coherent endpoint. The verified 63-commit target is the operator-selected
first-acceptance fixture, not the endpoint-selection algorithm. The 852-commit interval is a later
ordinary measured run with its ultimate target supplied and no prescribed intermediate endpoint.

### 1.1 Delivery stages

The complete approved v0.1 contract in `spec.md` is unchanged. Delivery is organized into two
independently useful stages; Stage A is not full v0.1 convergence.

**Stage A — Directed ForkSync** delivers working maintenance on an operator-selected upstream
endpoint in at most four implementation slices:

- **S1 — T001–T008**: transition guard, shared compact primitives, native OpenCode boundary,
  trusted authority, sessions, role controls, and M1 acceptance.
- **S2 — T009–T012**: merge-tree/commit-tree engine, compact durable state, repository lock,
  pending effect, recovery, promotion CAS, and M2 acceptance.
- **S3 — T013–T019**: single-endpoint planning and feasibility assessment, coherent assignments,
  validation feedback, configurable slice review, bounded repair, progress, ordinary and initial
  acceptance, and usable CLI run/status/interrupt/resume/recover.
- **S4 — T020–T022**: first historical 63-commit fixture, actual accepted historical advance, and
  Stage A convergence.

The operator supplies the accepted pair, selected endpoint, and optionally a later ultimate target;
the ultimate target defaults to the selected endpoint. The planner evaluates the selected endpoint
and relevant final architecture before expensive implementation and may return an actionable HOLD
with rationale when the selected endpoint is unsuitable or wasteful. Stage A does not discover or
select alternative upstream endpoints, perform multi-batch fallback, or reassess a later target.
It must not introduce a temporary fixed-commit-count selector, scoring algorithm, alternate Git
engine, compatibility facade, or parallel database.

Stage A acceptance requires an actual independently accepted historical advance through the
ordinary product path using one approved non-frontier model across roles. HOLD is a legitimate
bounded operational result but not Stage A success. The 63-commit fixture is acceptance evidence,
not a hardcoded product assumption. If the operator selects another endpoint, retained provisional
commits and evidence are preserved; new endpoint drafts originate from the latest accepted pair,
and prior work is reusable only after applicability is re-established.

**Stage A operational evidence** is retained from actual maintenance runs on real maintained
repositories so Stage B design uses observed Stage A maintenance behavior, not observations of
agents developing ForkSync. ForkSync development sessions and synthetic S1–S3 test sessions are
excluded from the Stage B operational corpus; ordinary development acceptance evidence remains
limited to the already required M1/M2/test evidence. For every actual Stage A maintenance run,
preserve all associated OpenCode session records, including failed, interrupted, abandoned, and
review sessions; native session exports, prompts, responses, and tool calls obtained through the
existing OpenCode listing/export APIs before ephemeral runtime state disappears; runtime logs and
available inference timings, token usage, and cost observations; correlations to the selected
endpoint, ultimate target, accepted baseline, assignments, and actual outcomes; actual validation
logs, findings, abandoned drafts, rollback, HOLD, and operator interventions. `RuntimeHTTPClient.
export_session()` in `src/forksync/runtime/http.py` is the extraction reference. Native records stay
local and credentials/authentication data are excluded; incomplete or unavailable observations are
explicitly identified. Do not add a duplicate session database, custom event-stream framework,
analytics platform, development-session collector, or automatic knowledge-extraction subsystem.
Offline analysis of retained operational records remains an external operator activity, not a
ForkSync runtime feature.

**Stage B — Autonomous ForkSync** completes the remaining approved v0.1 requirements: autonomous
target-first endpoint discovery and selection, bounded relevant history investigation,
architectural feasibility analysis, actual earlier-endpoint fallback, multi-batch execution,
reassessment of the original target, applicability-gated reuse of retained work, non-resetting run
budgets, and multi-batch recovery. It completes FR-V01-031–033 and SC-V01-019, including the
executable synthetic histories and the distinction between controller mechanics and real-model
semantic planning. The extended historical target remains
`9e65f320a08ceb93528a22d718a4b3504a6a09b5`; the full 852-commit run follows without an
operator-prescribed intermediate endpoint and remains non-prerequisite for the first usable
release.

Stage B reuses Stage A's permanent batch-processing path. Its provisional grouping is: autonomous
endpoint selection; multi-batch orchestration and recovery; actual operation and full v0.1
convergence. Do not specify numerous additional Stage B slices before Stage A experience exists.

### 1.2 Slice handoffs (independent delivery review)

S1 owns native authority, attributed turns, quiescence observations and native session export.
S2 owns disposable Git fixtures, mechanical source identity and bounded Git reads, durable
pending-effect records and Git reconciliation. S3 owns the single-endpoint controller, evidence
selection, acceptance policy and one recovery path: interrupt signals the verified active owner
without waiting for its repository lock; it is not a second state writer. Reuse the pending record
for model turns and uncertain validation effects. Replace legacy controller, projects and CLI
consumers together in S3 and retire superseded imports/tests before S4. Verify native operational
records are recoverable and exportable on success, HOLD and interruption before historical use.
Optional ultimate-target assessment uses verified ancestry and bounded source evidence within the
same feasibility planning path, not a second draft or mandatory additional planning turn.
Distinguish early infeasibility, observed interval overload and infrastructure/authority failure.
Keep run budget separate from endpoint and session identity. No new subsystem or slice is needed.

## 2. Technical Context

| Area | v0.1 context |
| --- | --- |
| Language | Python 3 standard library. No orchestration, HTTP-client, or test framework dependency. |
| External tools | Git (verified probe with 2.56.0), SQLite, and an independently installed OpenCode V2 executable. |
| Storage | Git objects and references for source/draft snapshots; one small SQLite database for operational state; no PoC schema migration. |
| Testing | Standard-library `unittest`, disposable Git repositories, real OpenCode process observations, and one real historical maintenance run. |
| Platform | Initial verified environment is macOS. Cross-platform portability is not a v0.1 acceptance criterion. |
| Scale | One active controller, one authorized checkout, one pinned target, and one configured model across roles per run. |
| Constraints | Controller-only Git; no automatic worktrees; no push or publication; no OS sandbox; no provider reconstruction; no configuration projection; no token/cost claim without runtime evidence. |

## 3. Ownership Boundaries

| Owner | Responsibility |
| --- | --- |
| Operator | Product authority; Contract approval; approval of behavioral, obligation, or authority changes; checkout authorization; profile and provider/model/variant selection; validation entry points; limits; final escalation decisions. Verified engineering Keeper/Seam updates do not require routine approval. |
| Deterministic controller | Canonical repository lock; run state; pending intent; target pin; endpoint evidence and mechanical verification; net-delta draft; provisional and final commits; temporary branch; ref CAS; validation execution; review coordination; acceptance; HOLD. |
| OpenCode | Providers; credentials; model definitions; inference; session context; compaction; native network trust. ForkSync does not reconstruct any of these. |
| Planner | Read-only analysis when separate planning is useful. It can inspect controller-provided source/evidence and request narrowly authorized Git-object or approved validation reads. It cannot edit, invoke arbitrary shell, mutate Git, or delegate unauthorized work. |
| Implementation agent | Approved reads and edits inside the assignment. It can inspect controller-provided source/evidence and request narrowly authorized Git-object or approved validation reads. It cannot stage, commit, rebase, reset, checkout, switch branches, create worktrees, mutate refs, invoke arbitrary shell, or reach external resources. |
| Reviewer | Fresh read-only review. It cannot edit, invoke Git or arbitrary shell, or change trusted state. |
| Validation entry points | Operator-approved executables run by the controller, with exact argv, working directory, exit code, raw output, and candidate identity preserved. |
| Git | Source of truth for source and draft objects, trees, commits, and accepted refs. |
| SQLite | Operational state only: project authority/checkpoint, run/target/endpoint attempts/branch, retained provisional work, assignment/attempt/session identity, obligations, progress, and one pending effect. |
| Contract / Keepers / Seams | Project-maintained behavioral obligations, failure mechanisms and decisive assertions, and current architectural seams. |

There is one state owner and one Git mutation owner. No module may create a second database,
workflow engine, acceptance authority, or Git executor.

## 4. Control Flow

```text
maintain:
    acquire repository lock
    reconcile pending effect or HOLD
    onboard or load an accepted checkpoint
    pin final target

    while checkpoint.upstream != target:
        endpoint = target

        while endpoint budget remains:
            prepare draft from latest accepted pair to endpoint
            assess adaptation and determine coherent assignments

            if evidence justifies an earlier endpoint:
                preserve current attempt
                choose and verify earlier endpoint
                continue endpoint loop

            execute bounded adaptation and repair loop:
                persist intent
                execute and attribute current turn
                reconcile ambiguity or HOLD
                save attributable provisional work
                execute applicable closure checks
                return feedback to the implementation session
                perform optional slice review
                record verified progress

                when assignments are complete:
                    create final-shaped candidate
                    run final validation and fresh independent review

                    if accepted:
                        exit adaptation loop with exact candidate

                    if actionable findings and budget remains:
                        create repair assignment
                        continue adaptation loop

                    otherwise:
                        return bounded failure or HOLD

            if accepted:
                promote exact candidate
                update checkpoint
                break endpoint loop

            if evidence establishes interval-level overload:
                preserve current attempt
                choose and verify earlier endpoint
                continue endpoint loop

            otherwise:
                HOLD

        if endpoint budget exhausted:
            HOLD

    return accepted ref, reached upstream, pinned target and evidence
```

Rules that keep this implementable and bounded:

- The final target is always considered first, before expensive implementation.
- Early feasibility decisions are distinct from interval-level overload discovered during
  implementation. Do not exhaust the implementation budget before considering an obviously
  unsuitable transient architecture.
- Coherent slices are preferred over feature-by-feature microsteps; a slice may span features.
- An oversized assignment is decomposed at the same endpoint. An earlier endpoint requires a
  concrete engineering rationale, valid strict ancestry, and evidence that the intermediate
  adaptation helps reach the ultimate target rather than merely reducing conflicts.
- Commit count, file count, and conflict count do not by themselves justify shrinking the interval.
- Infrastructure failure and inefficient model behavior are not architectural overload.
- Endpoint selection is bounded; there is no route optimizer or fixed commit-count batch rule.
- Abandoned endpoint attempts retain their Git refs, provisional commits, assignments, and
  evidence. New endpoint drafts start from the latest accepted pair.
- The overall run budget does not reset on endpoint changes, retries, session changes, or
  intermediate checkpoint advancement. Per-assignment and endpoint bounds remain independent.
- The control flow may use explicit outcomes for accepted, actionable repair, evidence needed,
  interval-level overload, infrastructure failure, authorization failure, inconclusive result, and
  exhausted budget. No general state framework or comprehensive taxonomy is required.
- The named steps do not each need an abstraction. The main controller reads top to bottom.

### 4.1 Endpoint selection

1. Assess the pinned final target first, before expensive implementation.
2. Provide the model with the current accepted fork delta, net upstream changes, relevant
   deletions and renames, conflict evidence, Contract, Keepers, Seams, and access to targeted
   source evidence.
3. Let the model identify surviving or replaced architecture owners and decide whether direct
   adaptation to the final architecture is preferable.
4. Allow direct adaptation, coherent decomposition at the same endpoint, bounded evidence
   acquisition, or a proposal for an earlier endpoint.
5. For an earlier endpoint, provide bounded relevant upstream history and exact candidate commit
   identities. Require a concrete engineering rationale, including why the intermediate
   adaptation helps reach the ultimate target rather than merely producing fewer conflicts.
6. Mechanically verify strict forward ancestry, target bounds, candidate identity, applicable
   evidence, and non-repetition.
7. Consider meaningful alternatives within a bounded endpoint budget. Do not assume monotonic
   difficulty, use fixed commit-count batches, or require a model call per upstream commit.

The model performs semantic analysis. Python collects mechanical evidence, enforces workflow
constraints, and owns the final transition. No semantic analyzer, capability scoring engine, or
route optimizer is introduced.

## 5. Git Net-Delta Contract

### 5.1 Draft preparation

Exactly one draft mechanism is used:

```sh
git merge-tree --write-tree --messages -z \
  --merge-base="$ACCEPTED_UPSTREAM" \
  "$SELECTED_ENDPOINT" "$ACCEPTED_FORK"
```

- Exit 0: clean merge result.
- Exit 1: conflicted merge result.
- Any other exit: failure, not an empty or clean result.

No alternate rebase, cherry-pick, patch application, or second draft path may silently substitute.

### 5.2 Preserved evidence

The controller preserves:

- the result tree ID;
- exact conflict stage tuples `(path, mode, stage, object ID)`;
- absent sides;
- typed conflict messages;
- related paths.

Stage semantics are fixed: stage 1 = accepted upstream, stage 2 = selected upstream, stage 3 =
accepted fork. Stage object identity is not required to match the same path across renames. Two
historical records for `packages/app/src/composer/composer.lab.tsx`, for example, refer to
objects at different historical paths; that is valid evidence, not a contradiction.

The historical probe observed that every captured stage object ID occurred in at least one
retained base, endpoint, fork, or draft tree inventory. That is an observation, not a general
precondition. For any future draft, retain every stage object explicitly when it is not reachable
from the retained trees.

### 5.3 Provisional commit and temporary branch

The initial provisional draft commit is created with `git commit-tree`, using the result tree and
the selected endpoint as sole parent. Subsequent provisional slice commits may form a chain.
Expected ref identities are persisted before the temporary integration branch is activated.

The provisional tree may contain conflict markers, provisional binary choices, unfinished code, or
non-compiling intermediate states. It is a draft, never an accepted candidate. The original fork
branch remains unchanged. Source and draft objects are retained through controller-owned
references; SQLite does not duplicate all source content. The final-shaped candidate again has the
selected endpoint as sole parent, independent of any provisional slice chain.

### 5.4 Conflict obligations

The absence of Git unmerged index entries does not prove semantic resolution. Each conflict
obligation stays open until its disposition is verified with evidence. A clean `merge-tree` result
can still require adaptation because the mechanical draft is incomplete: historical manual
adaptation of the full 852-commit interval touched 36 `packages/` paths absent from the mechanical
draft. Those paths are not a claim about the first 63-commit interval.

### 5.5 Final candidate and promotion

After adaptation, the controller creates the final-shaped net-delta candidate commit with the
selected endpoint as sole parent BEFORE final validation and independent review. Acceptance names
that exact commit. A later commit with the same tree does not replace it. The approved Contract,
keeper obligations, validation authority, and profile identities are frozen independently of the
mutable candidate; a candidate cannot weaken its own acceptance rules. Verified Keepers/Seams
updates are promoted with the accepted checkpoint.

Promotion ordering:

```text
validation + independent review evidence durable
  -> pending promotion intent with expected old/new ref identities
  -> accepted-ref compare-and-swap
  -> observed ref identity
  -> SQLite checkpoint completion
  -> accepted
```

There is no shared atomic transaction between Git and SQLite. An existing ref alone is not
acceptance. On restart, reconcile the original pending promotion. An unexpected ref identity
produces HOLD. Never overwrite contradictory observations.

### 5.6 Feature-commit consolidation

Deferred from core v0.1. If later enabled, it is a separate post-maintenance operation that
preserves the exact accepted tree and does not invalidate or destroy the accepted functional
result or replace the accepted candidate identity.

### 5.7 Verified historical draft evidence

| Item | Verified value |
| --- | --- |
| Accepted upstream | `7828491cc9d8e482eda4f7ca7bb2287fdbecca00` |
| Accepted fork | `75eac78b27f20096e95b832034208aab0882693f` |
| First target | `73215c55ebba6ce79c4e8597e047eb024ea64bb5` |
| Extended target | `9e65f320a08ceb93528a22d718a4b3504a6a09b5` |
| First target | 63 upstream commits; exit 1; 4 conflicting paths; 11 stage records; tree `fc614b15d61330d26429451d383e1c1b7493d8a2`; provisional `5a10e16de1ad59ea296ac53315d902e36253bc65` observed; selected-endpoint parent verified |
| Extended target | 852 upstream commits; exit 1; 51 conflicting paths; 152 stage records; tree `44dc35bebe2d48b164bf40b630451a30eb29404a`; provisional `95a5ab024bbf649f60ff4f7ba0db649b25b6d1c7` observed; selected-endpoint parent verified |

First-target conflict paths: `AGENTS.md`,
`packages/ai/src/route/transport/http.ts`, `packages/ai/test/http-timeout.test.ts`,
`packages/app/src/shell/titlebar/titlebar.tsx`.

These are draft-preparation results, not semantic acceptance. The provisional commit SHAs are
observations: commit metadata, author, and timestamp can change commit identity even with an
identical tree and parent. The required verification is the result tree, selected-endpoint parent,
stage evidence, and conflict dispositions.

## 6. OpenCode Runtime and Authority

### 6.1 Execution boundary

OpenCode owns providers, credentials, model definitions, inference, session context, and
compaction. ForkSync selects an approved native provider/model/variant and trusted agents. It does
not extract credentials, reconstruct provider endpoints, infer model capabilities, synthesize
reasoning parameters, or build provider-specific request bodies.

Before inference, ForkSync authorizes runtime/profile identity, provider route, role, permissions,
provider/model/variant, and applicable trusted configuration. Candidate or ambient configuration
must not expand execution authority. Current-turn identity verification is an additional control,
not a substitute for pre-dispatch authorization.

### 6.2 Native process

Use the independently installed executable and native pipe-owned server:

```sh
opencode --tls-ca-mode=bundled serve --stdio \
  --hostname 127.0.0.1 --port 0
```

The controller reads the native JSON ready URL, verifies literal `127.0.0.1`, authenticates the
HTTP API, maintains and drains child streams, verifies owned process identity, and bounds startup
and shutdown. It must not adopt an unowned server merely because the port responds.

### 6.3 Private configuration and state

Use private native configuration/state locations and project-configuration disable. Supported
settings established from source include:

- `OPENCODE_CONFIG_DIR`
- `OPENCODE_DB`
- `OPENCODE_CONFIG_PROJECT_DISABLE`
- `OPENCODE_DISABLE_CLAUDE_CODE`

Native provisioning owns credentials. Do not build a configuration-projection framework. Do not
copy credentials or authentication data into model prompts, model-visible evidence, snapshots,
ordinary logs, status, or unapproved exports. Any provider route used by the native profile must
use OpenCode's verified native network trust policy; an unverified route produces HOLD. The first
supported provider route is the explicitly approved local route; the current preflight does not
imply broader remote-route support. The recorded executable path, version, and hash are preflight
evidence, not product defaults.

### 6.4 Effective role authority

Planner and reviewer are read-only. Implementation receives approved reads and edits. All agent
roles deny Git mutation, shell execution, unauthorized execution or delegation, external access,
and trusted-state modification. The controller runs approved executable checks separately.

Enforcement must be proven with the actual executable by a deterministic tool-catalog
positive/negative control or authoritative runtime denial evidence. A model saying it cannot edit
is not proof.

Between attributable, quiescent turns, replace the complete session permissions through native
`PATCH /api/session/:sessionID` (204), then verify the ordered rules and session identity by GET
before dispatch. No retroactive revocation is assumed. Deny `execute` in all protected roles;
disable the `opencode.tools` plugin and formatter. Prove direct-tool authority and old-scope
revocation on the selected executable. Native path rules are not an OS sandbox.

### 6.5 Model pinning and attribution

Pin the actual execution model and verify current-turn attribution. Avoid unauthorized fallback,
title-model, and compaction-model overrides. Pre-dispatch authorization remains the primary
control; current-turn verification is additional. An earlier assistant turn or idle record cannot
satisfy a later request. If the executed model, agent, variant, or provider differs from the
authorized profile, the turn is a security failure and cannot advance a checkpoint.

### 6.6 Verified preflight and its limits

The recorded preflight used:

- executable `/Users/do/.local/state/forksync/s01-runtime/installations/pinned/bin/opencode`;
- SHA-256 `78eaa3c0f41a2abbe11614b3787cbaacdc099670fe9dd7c9f2a8fc5afc57ea58`;
- version `0.0.0-dev-202612022312`;
- authenticated `/api/info` HTTP 200;
- reported PID matching the owned child;
- reported `tlsCaMode: bundled`;
- unauthenticated request HTTP 401;
- stdin close producing native process exit 0.

This proves native startup, authentication, and immediate child shutdown. It does not establish
inference, complete configuration isolation, effective tool restrictions, or descendant-process
containment. Those require separate executable evidence or remain HOLD. The first supported
provider route is the explicitly approved local route; no broader remote-route support follows
from this preflight. Effective runtime enforcement controls remain part of milestone 1.

## 7. Durable State and Recovery

### 7.1 Minimal records

SQLite stores only what the controller needs to resume or explain a run:

- project authority and accepted checkpoint;
- run, pinned target, endpoint attempts, temporary branch;
- retained provisional work and last safe provisional commit;
- assignment, attempt, and OpenCode session/message identity;
- unresolved obligations, findings, budgets, and progress;
- one outstanding external-operation intent with expected before/after identities;
- accepted final candidate, validation evidence, and review evidence.

Git stores source and draft snapshots. Do not duplicate all source content in SQLite.

### 7.2 Lock and pending intent

Use one canonical repository OS lock. One pending effect record is sufficient; do not build the old
general-purpose lease manager or operation-journal hierarchy. Persist intent before an external
effect and classify the operation as intended, started, completed, failed, or ambiguous; accepted
checkpoints are a separate durable state. Reconcile exact old/new ref identities and actual
model-turn evidence. Never overwrite contradictory observations. No dependent operation proceeds
while a pending promotion remains unreconciled. The overall run budget does not reset on endpoint
changes, retries, session changes, or intermediate checkpoint advancement; per-assignment and
endpoint bounds stay simple and independent.

### 7.3 Rollback, retry, and HOLD

Before rollback or retry, establish previous-turn quiescence, correct branch/anchor ownership, and
attribution of changes. Unknown changes or unresolved ownership produce actionable HOLD. Do not
advance while an earlier writer or relevant validation process remains active or its effects are
uncertain. This does not require a general process-management framework.

A timeout does not prove a prompt failed or stopped. An interrupt acknowledgement does not prove
quiescence. Recovery means reconciliation to a known state or HOLD; it does not require automatic
resolution of every ambiguity. Conservative HOLD is acceptable for ambiguous cases; exhaustive
automatic crash recovery is not required. Do not use unconditional destructive cleanup.

### 7.4 PoC boundary

Do not migrate the experimental PoC database. Preserve its evidence separately. The existing
schema is historical and is not a v0.1 migration input.

## 8. Validation, Progress, and Acceptance

Assignments provide the exact draft or anchor identity, authorized scope, relevant
Contract/Keepers/Seams, mechanical Git evidence, available closure checks, and acceptance
criteria. Planner and implementer can inspect relevant latest accepted fork content, upstream
source, conflict stages, and targeted upstream history through controller-provided evidence and
narrowly authorized structured requests for Git-object reads or existing approved validation entry
points. They do not receive direct Git or arbitrary shell authority. Actual validation failures
and relevant observations return to the existing implementation session for concrete repair. No
generic command executor, tool framework, custom context hook, or semantic analyzer is added.
Implementation-first policy, optional verified first edits, proportionate slice review, and
non-compiling intermediate drafts remain allowed.

Validation binds to the exact final-shaped candidate, approved entry points, and actual results.
The controller verifies candidate identity and relevant source state before and after validation
and review, preserves command, working directory, exit code, raw output, profile, environment
identity, and date, and uses bounded execution. Commands are never run through shell pipelines
that mask exit codes. The controller does not advance while an earlier writer or relevant
validation process remains active or its effects are uncertain; no general process-management
framework is required.

Keepers preserve semantics, not old paths or selectors. Verified relocation under already approved
entry points records keeper ID, old/new assertion mapping, and decisive positive/negative
observations. Verified keeper relocation, equivalent assertion migration, changed test selectors
under existing execution authority, new independently verified keepers, and Seams updates do not
require routine human approval. A weaker or removed obligation, genuine product contradiction, or
expanded execution authority requires explicit human authorization. Keepers/Seams never silently
redefine the Contract or weaken existing obligations.

Progress uses repeated tree/failing-check identities, consecutive no-progress attempts, absolute
wall-time/turn/retry budgets, and bounded endpoint reconsideration. Meaningless edits and model
self-report do not reset no-progress. A closed conflict obligation, newly passing decisive check,
or independently closed finding is meaningful progress. Do not claim token/cost enforcement that
the runtime does not provide.

Acceptance requires the exact candidate, controller validation, fresh independent review, keeper
preservation, complete evidence, and ref CAS. The approved Contract, keeper obligations,
validation authority, and profile identities are frozen independently of the mutable candidate; a
candidate cannot weaken its own acceptance rules. Verified Keepers/Seams updates are promoted with
the accepted checkpoint. The reviewer verdict is advisory; the controller decides. A critical
finding opens HOLD. Bounded repair creates a new candidate with fresh evidence. Missing mandatory
evidence remains unproven. Targeted HOLD closure reviews examine changed evidence and unresolved
findings without repeating the entire initial review. Evidence reuse records applicability;
changed premises invalidate affected evidence. Independent review verifies the applicable
Constitution principles, and acceptance records state the Constitution version and any waiver.

The first historical interval contains a material HTTP timeout ownership change involving the AI
request executor, HTTP transport, timeout options, and tests. Preserve the approved fork's
request-local adaptive Splash idle timing, explicit deadlines, cancellation, compaction
calibration, and terminal observations. The 63-commit target is the operator-selected
first-acceptance fixture, not the endpoint-selection algorithm. Report the exact reached upstream
and distinguish target reached from partial advancement or HOLD. The 852-commit interval is a
subsequent ordinary measured run with its ultimate target supplied and no operator-prescribed
intermediate endpoint.

Focused historical checks located in the historical trees are not evidence for the v0.1 candidate:

```sh
# packages/ai
bun test --timeout 30000 --only-failures test/http-timeout.test.ts \
  test/request-transport.test.ts test/http-hooks.test.ts \
  test/compaction-http.test.ts test/promise.test.ts
bun run typecheck

# packages/core
bun run script/test.ts test/model-resolver.test.ts test/aisdk.test.ts \
  test/session-compaction-transport.test.ts test/session-model-request-hooks.test.ts
bun run typecheck
```

Applicable validation authority and the full relevant keeper obligations must be established, and
these commands must run against the exact candidate, before acceptance. Later 016 Keepers/Seams may
be supplied as explicitly recorded engineering assistance subject to operator approval. Do not
supply the completed later implementation diff or describe assisted reproduction as an unassisted
benchmark. The packaged Desktop release exception remains open.

## 9. PoC Extraction Map

| Proven mechanism to extract | Source of experience | v0.1 use |
| --- | --- | --- |
| Bounded HTTP and exact current-turn observation | `runtime/http.py`, `runtime/sessions.py` | Native OpenCode process API and turn attribution. |
| Descending message pagination followed by opaque `cursor.next` without repeating order | `runtime/http.py`, `runtime/sessions.py` | Bounded session/message observation. |
| Session/message identity, interruption, and quiescence handling | `runtime/sessions.py` | Durable attempt identity and safe retry. |
| Executable hashing and owned-process verification | `runtime/identity.py`, `runtime/launch.py` | Trusted native startup and shutdown. |
| Guarded Git execution and byte-safe conflict evidence | `gitops/` | Controller-owned net-delta draft and evidence. |
| Exact candidate validation and structured review parsing | `validation/` | Controller validation and findings. |
| Ref CAS and intent-before-effect reconciliation | `state/promotion.py`, `state/journal.py` | One pending effect and exact ref transitions. |

Archive, do not inherit: genuine-rebase machinery, synthetic command discovery/projection,
provider reconstruction, calibration configuration, redundant persistence adapters, and the
32-table experimental schema. Source presence or a synthetic test does not by itself prove a
mechanism; executable evidence is required.

## 10. Implementation Milestones

The three technical milestones remain; delivery status is split across the two stages.

| Milestone | Stage A | Stage B |
| --- | --- | --- |
| 1. Native OpenCode execution | Complete in S1 (T004–T008): trusted profile, pre-dispatch authorization, protected turns, attribution, role restrictions, interruption. | No remaining native-runtime work unless Stage A evidence exposes a defect. |
| 2. Git and durable state | Complete in S2 (T009–T012): `merge-tree`/`commit-tree`, conflict evidence, provisional commits, one pending intent, recovery, CAS. | Reuse; add only multi-batch recovery and retained-endpoint behavior. |
| 3. Complete controller | S3–S4 (T013–T022): selected-endpoint feasibility, coherent sequential assignments, validation, review, repair, progress, ordinary and initial acceptance, usable CLI, first 63-commit historical acceptance, Stage A convergence. | Complete autonomous endpoint selection, earlier-endpoint fallback, multi-batch orchestration, target reassessment, applicability-gated reuse, non-resetting budgets, and full v0.1 convergence. |

Stage A is an independently useful product, not full v0.1 convergence. Stage B completes the
remaining approved contract without replacing the Stage A path.

## 11. Constitution Check (v2.0.0)

| Principle | Assessment |
| --- | --- |
| I. Product Contract Sovereignty | **PASS.** This spec is a proposal; only the operator can approve the v0.1 contract, project Contract changes, or behavioral/authority changes. Initial checkpoint acceptance, frozen acceptance authority, and autonomous verified Keeper/Seam updates preserve product sovereignty. |
| II. Evidence Before Implementation | **PASS.** Assignments carry exact draft/anchor identity, authorized scope, relevant knowledge documents, mechanical evidence, checks, and acceptance criteria. Planner/implementer inspect controller-provided evidence without Git or arbitrary shell; validation failures return to the implementation session; unresolved product/security/scope questions block. |
| III. Capability-Proportionate Engineering | **PASS.** One configured non-frontier model across roles; simple assignments are the default; extra planning/edits are justified. Stage A uses an operator-selected endpoint and four coherent slices; Stage B adds autonomous endpoint selection with model semantic analysis within controller evidence and budgets. No scoring engine or route optimizer. Batch and assignment controls remain independent. |
| IV. Deterministic Authority and Bounded Autonomy | **PASS.** Stage A may HOLD on an unsuitable selected endpoint; Stage B lets the model propose endpoints, but the controller mechanically verifies ancestry, bounds, candidate identity, evidence, and non-repetition and owns the final transition. Controller owns locks, state, Git, validation, acceptance, budgets, and HOLD. |
| V. Fail-Closed Security and Explicit Trust Boundaries | **PASS.** Pre-dispatch runtime/profile/route/role/permission/model authorization, private config/state, role-tool authority, credential exclusion, current-turn verification as an additional control, and explicit no-sandbox/no-containment limits. The first supported route is the approved local route. |
| VI. Transactional Integrity and Recoverability | **PASS.** Durable intent before effect, exact ref reconciliation, one pending effect, retained abandoned attempts, non-resetting run budget, promotion CAS, conservative HOLD, and active-writer/validation uncertainty blocking. Simplifying the old journal/lease hierarchy does not remove recoverability. |
| VII. Independent, Assertion-Preserving Acceptance | **PASS.** Controller validation, keeper integrity, verified relocation/autonomous engineering updates without routine approval, fresh read-only review, bounded repair, exact candidate binding, frozen acceptance authority, and conflict dispositions rather than a required historical provisional SHA. |
| VIII. Simplicity, Separation of Concerns, and Portability | **PASS.** One state owner, one Git owner, one runtime boundary, one controller loop. OpenCode owns providers; ForkSync does not hardcode a provider or maintained-repository architecture. |
| IX. Honest Measurement and Reproducibility | **PASS.** Actual results, exact identities verified before/after validation, unavailable measurements left unavailable, provisional SHA treated as observation, no token/cost claim without runtime evidence. |
| X. Specification-Driven Governance | **PASS.** Spec Kit governs the repository. v0.1 does not integrate Spec Kit into the product runtime. Tasks generation is authorized; Clarify where applicable, Analyze, independent review, targeted HOLD closure, final Convergence, and implementation authorization remain separate gates. |

**Gate result**: PASS. No constitutional violation or waiver is requested. No amendment is
required. Stage A convergence is not full v0.1 convergence; Stage B must complete the remaining
approved contract before full release.

Three apparent tensions are resolved without weakening the Constitution:

- **Recovery vs. one pending effect.** Principle VI requires recoverable external operations, not
  an exhaustive automatic recovery engine. Durable intent, exact ref reconciliation, and
  conservative HOLD preserve recoverability while replacing the old lease/journal hierarchy.
- **Provider independence vs. the OpenCode boundary.** Principle VIII prohibits coupling the
  orchestration core to a particular provider. OpenCode is the execution boundary; the selected
  provider/model/variant remains native configuration, and ForkSync does not reconstruct provider
  behavior.
- **Model semantic endpoint selection vs. deterministic authority.** The model performs semantic
  analysis and may propose an earlier endpoint, but it does not own the transition. The controller
  supplies bounded evidence, verifies ancestry/bounds/identity/non-repetition, enforces budgets,
  and promotes only an accepted exact candidate. This preserves Principle IV's deterministic
  authority.

If implementation evidence reveals a genuine contradiction not resolved here, the affected work
stops and the operator decides whether to amend the plan, contract, or Constitution.

## 12. Risks and Unresolved Items

- Effective pre-dispatch authorization and role-tool enforcement have not yet been proven with the
  actual executable for every role; a model's claim is not evidence.
- Runtime preflight proves startup, authentication, and immediate shutdown only. Inference,
  complete configuration isolation, effective tool restrictions, and descendant containment remain
  unproven until separately exercised.
- The focused historical checks have not been executed against the proposed candidate. Their
  selectors and keeper obligations must be validated before acceptance.
- Git-version differences can change draft tree, stage identities, or provisional commit identity.
  The provisional SHA is an observation; required verification is tree, parent, stage evidence, and
  conflict dispositions. Any tree/stage difference from the verified probe must be explained, not
  silently accepted.
- Stage A's configured non-frontier model ability to complete the 63-commit historical interval is
  unproven until the actual run. Stage B's semantic endpoint-selection capability is separately
  unproven until the executable synthetic fallback histories and the 852-commit measured run.
- Initial checkpoint acceptance evidence for the supplied historical pair is not yet established
  in the v0.1 candidate.
- Detecting an earlier writer or relevant validation process whose effects are uncertain may
  require conservative HOLD; no general process-management framework is planned.
- The 016 packaged Desktop release exception remains open and is not closed by this proposal.
- v0.1 has no OS sandbox and makes no containment claim against malicious upstream code or
  dependencies; the authorized checkout is a trusted engineering environment.
- Token and cost budgets may be unavailable; the product must not claim enforcement it cannot
  observe.
- The experimental PoC database is not a migration input and must remain separate from v0.1
  operational state.

No unresolved product-contract contradiction was found. The main open items are executable
evidence, operator approvals, and historical-run results, not conflicting requirements.

## 13. Approval Gates

1. Operator approval was recorded on 2026-12-04, including any required Clarify decisions; Tasks
   generation is authorized.
2. Detailed Tasks are generated under Constitution 2.0.0 and then analyzed before implementation.
3. Implementation is authorized only after the applicable governance gates.
4. Stage A: the native execution path, pre-dispatch authorization, and effective role enforcement
   are exercised before the single-endpoint controller claims protected maintenance.
5. Stage A: initial checkpoint acceptance for the supplied historical pair is verified.
6. Stage A: the usable single-endpoint controller and CLI gates pass, including selected-endpoint
   feasibility, validation feedback, configurable slice review, resume/interrupt, and bounded HOLD.
7. Stage A: the first historical 63-commit run uses one approved non-frontier model and produces an
   independently accepted advance. HOLD is recorded as a bounded operational result but does not
   pass Stage A.
8. Stage B: autonomous target-first endpoint selection and the full FR-V01-031–033 / SC-V01-019
   synthetic histories pass, including an actual earlier-endpoint fallback and subsequent accepted
   advancement.
9. Stage B: the extended target `9e65f320a08ceb93528a22d718a4b3504a6a09b5` runs as a subsequent
   ordinary measured interval with no operator-prescribed intermediate endpoint.
10. Stage B: targeted HOLD closure and full v0.1 Convergence verify all mandatory evidence using
    applicable current evidence; sufficient work is not repeated merely at the stage boundary.
11. Final acceptance records the exact candidate, stage, evidence, limitations, and any unproven
    obligations.

This plan is not implementation authorization. Until Analyze and the applicable implementation
gates authorize work, the V0 PoC remains historical engineering evidence, the V0 planning artifacts
remain archived, and production sources, historical evidence, and the pre-V0 archive remain
untouched.
