# Contract: Controller State, Git Transactions, and Checkpoints

**Status**: Design only. No V0 Git mutation is authorized by this contract.
**Owner**: `forksync/state/*`, `forksync/gitops/*`, `forksync/maintenance.py`
**Covers**: FR-V0-040–FR-V0-044, FR-V0-070–FR-V0-072; SC-V0-003–SC-V0-004, SC-V0-012; CL07.

## 1. State Authority

The controller owns run/batch/assignment state, the operation journal, repository-scoped leases,
Git intent/observations, draft and candidate identity, validation/review acceptance binding,
promotion, and recovery. No model, plugin, repository script, or candidate configuration writes
controller state.

`state/persistence.py` is the shared durable interface. FS1/runtime consumes it for dispatch
attempts/journals; the state owners own the production database and artifact store. No competing
production database is created.

## 2. Identities and Lifecycle

### Run

```text
created -> preflight -> target_pinned -> selecting -> integrating
        -> adapting -> validating -> reviewing -> accepting
        -> checkpointed -> next | complete
```

Blocked/terminal: `hold`, `interrupted`, `ambiguous`, `security_failure`, `failed`, `exhausted`.

`accepting` establishes promotion eligibility. It does not require the checkpoint row that
promotion will create.

### Batch, draft, candidate, and assignment

A batch is a coherent consecutive upstream interval selected target-first. It may contain several
implementation assignments. A conflicted rebase has no final candidate tree:

- **A. Immutable source evidence** from old upstream, accepted fork, and selected upstream Git
  objects.
- **B. Controller-owned draft state** — current HEAD, branch, rebase state, conflict paths,
  available index-stage blobs, and exact worktree snapshot hashes.
- **C. Committed candidate identity** — the final controller commit/tree used for validation,
  review, and promotion.

```text
batch selected -> draft captured -> assignment revision authorized -> edits
  -> controller stages/continues -> draft superseded
  -> committed candidate -> validating -> reviewing -> accepted | rejected
```

A conflict-repair assignment binds to an exact `draft_state`, not a nonexistent tree. An
authorized edit changes the draft identity; it does not invalidate the whole logical assignment.
Unexpected changes invalidate affected premises or HOLD.

An `assignment` may have multiple immutable `assignment_revision` rows. A materially changed
premise creates a new revision. Existing `dispatch_attempt.assignment_id`/`assignment_version`
correlate attempts; there is no separate assignment-turn table.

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

The controller lifecycle (`phase`) and external execution result (`execution_outcome`) are
separate. A reconciled attempt does not normally transition into `failed`; a `failed` phase is a
definite pre-boundary failure, while an observed external failure is `execution_outcome=failed`.
An ambiguous attempt remains recoverable through later observation.

Session creation is a distinct external operation with its own recoverable identity. Record it
before the creation boundary, reconcile it, persist the actual session identity, and only then
prepare the prompt attempt. A caller-supplied session ID is correlation only; repeated-create
idempotency is not assumed. Each validation-feedback or repair request has its own dispatch
attempt and prior-session state and must not be satisfied by an earlier assistant turn.

### Checkpoint promotion

```text
eligible -> intent -> ref_created -> committed -> accepted
```

`failed`/`ambiguous` remain until reconciled.

## 3. Operation Journal and Ordering

Every external operation has a durable entry with intent, preconditions, expected old/new
identities, observed state, and result. The controller writes **intent before any mutation**,
including:

- backup ref creation;
- integration branch update;
- staging/commit;
- rebase continuation/abort;
- checkpoint-ref creation;
- rollback;
- session creation;
- prompt dispatch.

Correct ordering for an ordinary rebase:

1. Persist operation intent and preconditions.
2. Persist expected old/new branch/ref/HEAD identities.
3. Recheck the lease and process tree.
4. Create backup ref.
5. Execute rebase.
6. Observe and reconcile.
7. Persist result.

Do not create the backup ref or update the branch before the intent record. A SQLite transaction
never makes Git atomic; do not hold a transaction open across Git/network calls.

## 4. Lease and Process Safety

- Resource key: verified repository identity plus canonical common-dir identity.
- One active mutating lease per resource; aliases resolve to the same resource.
- Lease records owner PID, process start, and observed child processes.
- Expiry or a dead controller PID alone does not authorize takeover.
- The lease remains effective until the previous owner and any surviving external child process
  are confirmed inactive or their operations are reconciled.
- Read-only `status`/`doctor` do not require the mutating lease.

## 5. Git Topology and Execution Policy

Before mutation:

- checkout is the explicitly authorized dedicated checkout;
- current branch is the authorized integration branch;
- HEAD equals the accepted fork checkpoint `F0` for ordinary migration;
- worktree is clean (`git status --porcelain=v2` empty);
- repository identity matches the registered fingerprint;
- target is an immutable commit;
- accepted pair `(U0, F0)` is known and real;
- `U0` is an ancestor of `F0`;
- selected endpoint `U1` is a coherent upstream endpoint;
- `U0` is an ancestor of `U1` for an ordinary rebase;
- no in-progress rebase/merge/cherry-pick/revert/am state exists;
- required objects are present;
- no unrelated ref will be mutated.

Controlled Git execution:

- explicit argv, no shell;
- isolated `HOME`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`;
- empty `core.hooksPath` and `--no-verify` where applicable;
- `commit.gpgsign=false`, `tag.gpgsign=false`;
- `rebase.autoStash=false`, `submodule.recurse=false`;
- `GIT_EDITOR=true`, `GIT_SEQUENCE_EDITOR=true`, `GIT_TERMINAL_PROMPT=0`;
- disable external diff/textconv/clean/smudge/filter drivers not explicitly authorized;
- do not inherit credential helpers or arbitrary Git config/env;
- minimal supported topology: no submodule updates, no automatic editor, no hooks, no signing,
  no autostash.

Unsupported topology enters HOLD: merge commits that cannot be rebased coherently, upstream
rewrites, non-ancestor targets, missing objects, dirty/unknown tree, ambiguous identity, or an
unauthorized checkout.

Production initial-checkpoint onboarding uses the same identity/ancestry/checkout/lease checks
without requiring a previously accepted F0 checkpoint: it verifies the declared exact U0/F0 pair
and committed tree, then creates the initial checkpoint through the normal promotion mechanism.
Synthetic V03 tests may use explicitly scoped fixture F0 records; that does not make them
accepted production checkpoints.

## 6. Rebase and Conflict Protocol

Illustrative operation:

```text
accepted checkpoint (U0, F0)
integration branch at F0
git rebase --onto U1 U0
```

The command is not assumed valid for arbitrary topology.

During conflict:

1. Capture exact draft state: HEAD, branch, rebase state, conflict paths, index-stage blobs,
   worktree snapshot hashes.
2. Persist draft state and artifact references.
3. Prepare a conflict-repair assignment bound to that draft, with target identity checked against
   the actual file state.
4. Agent edits conflict-marked files; controller validates authorized paths and captures the
   changed draft.
5. Controller stages files and continues the rebase, recording intent before each Git action.
6. If new evidence invalidates the architectural decision, return to a new assignment revision
   or HOLD; do not merely invalidate the logical assignment.
7. After rebase completes, commit semantic repairs as controller-known commits with provenance
   trailers.
8. Create the final candidate identity and bind validation/review to its exact tree.

Intermediate draft validation is feedback. Final acceptance requires a committed candidate.

## 7. Target-First Batch Selection

The batch is not a fixed commit count. Selection starts from the pinned target and uses the net
upstream change, surviving/replaced owners, APIs/callers, dependencies, conflicts, keepers, and
deleted files to estimate direct adaptation.

- Prefer the target when manageable.
- If one assignment is too large, decompose inside the same interval.
- Reduce the upstream interval only when interval-level evidence shows it is materially
  unmanageable.
- Evaluate a bounded set of meaningful earlier coherent endpoints; prefer the latest manageable
  endpoint.
- Do not require one adaptation per upstream commit or assume monotonic difficulty.
- Recalculate after an accepted checkpoint or material new evidence.

Skipping an intermediate fork adaptation is permitted; skipping upstream ancestry is not. Every
accepted advance uses genuine rebase and retains the complete applicable upstream history.

## 8. Candidate Identity and Validation Binding

- `candidate.head_sha`/`tree_sha` identify a committed, reproducible candidate.
- Final validation/review bind to that tree.
- Draft validation binds to `draft_state_id` and is feedback only.
- If the final tree changes after validation, affected evidence is invalidated before promotion.
- Untracked/generated files that affect validation are declared in `untracked_manifest_json`;
  unknown dirty state blocks promotion.
- The candidate may be rejected; branch reset/rollback is controller-owned and recorded.

## 9. Checkpoint Eligibility, Intent, and Promotion

### Eligibility (before any checkpoint row exists)

Eligibility is true only when:

- exact committed candidate/tree is current;
- `acceptance_kind` is valid: `initial` has no base/parent and no fabricated parent; `migration`
  has an accepted base checkpoint;
- contract is approved;
- all applicable keepers and negative controls pass;
- independent review has no open critical finding;
- execution-profile identity is current;
- no blocking ambiguity/HOLD exists;
- lease is still owned by this run;
- validation/review/evidence identities are current.

Eligibility does **not** require the checkpoint row that promotion will create.

### Initial-checkpoint onboarding (V04)

`init` remains registration only. The authorized onboarding flow uses the same evidence and
acceptance path as an ordinary candidate:

1. verify authorized repository identity, exact U0/F0 ancestry, committed tree, authorized
   checkout/branch, and lease;
2. activate the approved contract and complete applicable keeper definitions;
3. capture the exact existing fork commit/tree as the initial acceptance subject;
4. import prior evidence only when applicability and provenance are established;
5. perform targeted missing validation and independent review when existing evidence is
   insufficient;
6. evaluate ordinary semantic eligibility;
7. create the initial checkpoint through the existing durable promotion/ref/DB mechanism;
8. permit ordinary migration only after initial acceptance.

A candidate with `acceptance_kind=initial` has no accepted base checkpoint and no fabricated
parent; its upstream/fork pair, approved contract, evidence, applicable execution-profile
identity, and promotion identity remain mandatory. A candidate with `acceptance_kind=migration`
requires an accepted base checkpoint. The initial checkpoint has no parent. The first operational
rebase occurs only after initial acceptance.

### Promotion sequence

1. Compute eligibility and persist `checkpoint_promotion` in `eligible` with the eligibility
   evidence.
2. Persist `intent` with expected old/new refs and HEAD.
3. Perform the checkpoint-ref operation.
4. Observe the actual ref and commit/tree.
5. Persist `ref_created` with expected/observed identities.
6. In one SQLite transaction, insert the checkpoint/run records and mark `committed`.
7. Mark `accepted` only after the DB commit and ref observation agree.

There is no shared atomic transaction between Git and SQLite. An existing ref alone does not
establish acceptance. A checkpoint row without a ref is incomplete. Reconcile ref/DB with exact
expected old/new identities. Initial acceptance follows the same sequence with
`acceptance_kind=initial`, no parent checkpoint, and no base checkpoint; ordinary migration
requires an accepted parent.

## 10. Recovery Matrix

| Phase | Observation | Action |
| --- | --- | --- |
| Before intent | No intent, no mutation | Safe to retry after preconditions |
| Intent, before backup ref | No ref/branch change | Recheck; create backup or abandon |
| Backup ref, before rebase | Ref exists, HEAD F0 | Verify ref; continue or abort |
| Rebase started | Rebase state; HEAD/index draft | Capture draft; continue only with valid assignment |
| Conflict | Unmerged paths | Draft repair assignment; controller stages/continues |
| Rebase completed, DB not updated | New HEAD/tree; operation started | Reconcile; record candidate; proceed |
| Abort interrupted | Rebase state partial; HEAD maybe restored | Verify against backup; HOLD if unknown |
| Promotion intent, no ref | No ref; intent exists | Safe to retry ref only after rechecking eligibility/lease |
| Initial promotion intent, no ref | No ref; intent exists; no parent expected | Recheck initial eligibility/lease; retry ref only; never fabricate a parent |
| Ref created, DB missing | Ref exists; no checkpoint row | Reconcile exact commit/tree; insert only with valid eligibility; otherwise HOLD |
| DB checkpoint, ref missing | Row exists; ref missing | Promotion incomplete; repair or HOLD |
| Session-creation operation ambiguous | Creation operation durable; actual session unknown | Reconcile before any prompt; never blindly repeat; ambiguous => HOLD |
| Ordinary candidate without accepted base | `acceptance_kind=migration`; no accepted base | Reject; complete initial acceptance or supply a valid accepted base |
| Old child still running | Lease expired/dead owner; child alive | Do not acquire; terminate/reconcile child first |
| Candidate tree changed | Tree mismatch | Invalidate validation/review; re-run affected gates |
| Draft changed unexpectedly | Unauthorized path/content change | Invalidate assignment evidence; HOLD/security review |
| Unrelated branch/ref changed | Ref fingerprint differs | Security/state failure; HOLD |
| Target moved | Pin differs from current ref | Continue on the pin; do not silently follow |

## 11. Rollback

- Rollback is controller-owned and recorded before execution.
- The pre-operation backup ref is the ordinary rollback target.
- `git reset --hard`/branch reset is permitted only on the authorized integration branch, after
  recording intent and preserving the rejected candidate ref.
- Never delete backup/checkpoint refs needed by accepted evidence.
- Never reset unrelated branches.
- A rollback that would lose unknown user work is refused.

## 12. Rerere

`rerere` is disabled for ordinary acceptance by default. If inspected, a recorded resolution is
mechanical information only; it never proves semantic correctness and never substitutes for
validation/review.

## 13. Synthetic Fixtures and Publication

- Deterministic test code may perform explicitly authorized local Git mutations inside disposable
  synthetic fixtures. This does not authorize coding agents or independent reviewers to invoke
  Git.
- Push and force-push are disabled by default. Publication requires explicit human authorization.
  A local accepted checkpoint is not published.

## 14. Historical Replay Checkout

Read-only historical discovery and controller-owned historical mutation are separate:

- Discovery may read the operator's development checkout, but that checkout is never used as a
  destructive historical fixture.
- The operator supplies an explicitly authorized dedicated historical checkout. ForkSync verifies
  repository identity, exact U0/F0 ancestry, clean state, authorized branch, target pin, and lease
  before any mutation.
- ForkSync does not automatically create worktrees. Read-only discovery does not authorize
  mutation.
- Historical validation uses the ordinary maintenance loop, not a separate replay engine.
- Only controller-owned, recorded operations may mutate the authorized historical checkout.
  Push/force-push remain disabled.
- If the authorized checkout, exact reachable interval, accepted starting pair, contract/keepers,
  or revision-appropriate validation are unavailable, the historical obligation remains HOLD.

## 15. Crash Tests

Required V0 scenarios:

- ref created/DB missing and DB checkpoint/ref missing;
- old child still running after controller death/lease expiry;
- backup ref created before/after intent;
- rebase started/conflict/continued/aborted at each boundary;
- staging/commit interrupted;
- promotion intent/ref/DB boundaries, including initial acceptance without a parent;
- draft changed expectedly vs unexpectedly;
- candidate tree changed after validation;
- unrelated branch/ref mutation attempt;
- target moved after pin.
