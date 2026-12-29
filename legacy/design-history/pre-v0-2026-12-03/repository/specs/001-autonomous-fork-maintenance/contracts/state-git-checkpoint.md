# Contract: Controller State, Git Transactions, and Checkpoints

**Status**: Design only. No Git mutation is authorized by this contract.  
**Owner**: `forksync/state/*`, `forksync/gitops/*`, `forksync/workflow/*`  
**Covers**: FR-001–FR-018, FR-146–FR-174, FR-225–FR-232; SC-004–SC-006, SC-019; CL03; P04, P05, P08.

## 1. State authority

The controller owns run/batch/slice/assignment state, the operation journal, repository-scoped leases, Git intent/observations, draft and candidate identity, validation/review acceptance binding, promotion, and recovery. No model, plugin, repository script, or candidate configuration writes controller state.

`state/persistence.py` is the shared durable interface. FS1 consumes it for dispatch attempts/journals; FS2 owns the production database and artifact store. No competing production database is created.

## 2. Identities and lifecycle

### Run

```text
created -> preflight -> planning -> integrating -> validating
        -> reviewing -> repairing -> accepting -> checkpointed
        -> next | complete
```

Blocked/terminal: `hold`, `interrupted`, `ambiguous`, `security_failure`, `failed`, `exhausted`.

`accepting` establishes promotion eligibility. It does not require the checkpoint row that promotion will create.

### Draft, candidate, and assignment

A conflicted rebase has no final candidate tree. The model distinguishes:

- **A. Immutable source evidence** from old upstream, accepted fork, and selected upstream Git objects.
- **B. Controller-owned draft state** — current HEAD, branch, rebase state, conflict paths, available index-stage blobs, and exact worktree snapshot hashes.
- **C. Committed candidate identity** — the final controller commit/tree used for final validation, review, and promotion.

```text
draft captured -> assignment version authorized -> edits
  -> controller stages/continues -> draft superseded
  -> committed candidate -> validating -> reviewing -> accepted | rejected
```

A conflict-repair assignment binds to an exact `draft_state`, not a nonexistent tree. An authorized edit changes the draft identity; it does not invalidate the whole logical assignment. Unexpected changes invalidate affected premises or HOLD.

A logical `assignment` may have multiple immutable `assignment_version` rows and multiple `assignment_turn` continuation/validation-feedback turns. `slice.active_assignment_id`/`assignment.active_version` selects the current version.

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

The controller lifecycle (`phase`) and the external execution result (`execution_outcome`) are separate. A reconciled attempt does not normally transition into `failed`; a `failed` phase is a definite pre-boundary dispatch failure, while an observed external failure is `execution_outcome=failed`. An ambiguous attempt remains recoverable through later observation.

Session creation is a distinct external operation with its own recoverable identity; record it before crossing the creation boundary, reconcile it, persist the actual session identity, and only then prepare the prompt/command attempt. A caller-supplied session ID is a correlation mechanism; idempotent repeated creation is not assumed. Each validation-feedback continuation has its own dispatch-attempt identity and admission identity and must not be satisfied by an earlier assistant turn or idle record. After a crash, `prepared` is not proof that no request was sent if the boundary may have been crossed. A `prepared` attempt whose external boundary definitely was not crossed is safe to dispatch after preconditions are rechecked; a `potentially_sent` attempt is never blindly replayed; an attempt whose boundary cannot be established is ambiguous.

### Checkpoint promotion

```text
eligible -> intent -> ref_created -> committed -> accepted
```

`failed`/`ambiguous` remain until reconciled.

## 3. Operation journal and ordering

Every external operation has a durable entry with intent, preconditions, expected old/new identities, observed state, and result. The controller writes **intent before any mutation**, including:

- backup ref creation;
- integration branch update;
- staging/commit;
- rebase continuation/abort;
- checkpoint-ref creation;
- rollback;
- session creation;
- prompt/command dispatch.

Correct ordering for an ordinary rebase:

1. Persist operation intent and preconditions.
2. Persist expected old/new branch/ref/HEAD identities.
3. Recheck the lease and process tree.
4. Create backup ref.
5. Execute rebase.
6. Observe and reconcile.
7. Persist result.

Do not create the backup ref or update the branch before the intent record. A SQLite transaction never makes Git atomic; do not hold a transaction open across Git/network calls.

## 4. Lease and process safety

- Resource key: verified repository identity plus canonical common-dir identity.
- One active mutating lease per resource; aliases resolve to the same resource.
- Lease records owner PID, process start, and observed child processes.
- Expiry or a dead controller PID alone does not authorize takeover.
- The lease remains effective until the previous owner and any surviving external child process are confirmed inactive or their operations are reconciled.
- Read-only `status`/`doctor` do not require the mutating lease.

## 5. Git topology and execution policy

Before mutation:

- the checkout is the explicitly authorized dedicated checkout;
- the current branch is the authorized integration branch;
- HEAD equals the accepted fork checkpoint `F0` (a clean checkout on the right branch is insufficient);
- the worktree is clean (`git status --porcelain=v2` empty);
- repository identity matches the registered fingerprint;
- target is an immutable commit;
- accepted pair `(U0, F0)` is known;
- `U0` is an ancestor of `F0`;
- proposed `U1` is a coherent upstream endpoint;
- `U0` is an ancestor of `U1` for an ordinary rebase;
- no in-progress rebase/merge/cherry-pick/revert/am state exists;
- required objects are present;
- no unrelated ref will be mutated.

Controlled Git execution:

- use explicit argv, no shell;
- isolated `HOME`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`;
- empty `core.hooksPath` and `--no-verify` where applicable;
- `commit.gpgsign=false`, `tag.gpgsign=false`;
- `rebase.autoStash=false`, `submodule.recurse=false`;
- `GIT_EDITOR=true`, `GIT_SEQUENCE_EDITOR=true`, `GIT_TERMINAL_PROMPT=0`;
- disable external diff/textconv/clean/smudge/filter drivers not explicitly authorized;
- do not inherit credential helpers or arbitrary Git config/env;
- minimal supported topology: no submodule updates, no automatic editor, no hooks, no signing, no autostash.

Unsupported topology enters HOLD: merge commits that cannot be rebased coherently, upstream rewrites, non-ancestor targets, missing objects, dirty/unknown tree, ambiguous identity, or an unauthorized checkout.

Production initial-checkpoint onboarding uses the same identity/ancestry/checkout/lease checks without requiring a previously accepted F0 checkpoint: it verifies the declared exact U0/F0 pair and committed tree, then creates the initial checkpoint through the normal promotion mechanism. Synthetic S04 tests may use explicitly scoped fixture F0 records; that does not make them accepted production checkpoints.

## 6. Rebase and conflict protocol

Illustrative operation:

```text
accepted checkpoint (U0, F0)
integration branch at F0
git rebase --onto U1 U0
```

The command is not assumed valid for arbitrary topology.

During conflict:

1. Capture exact draft state: HEAD, branch, rebase state, conflict paths, index-stage blobs, worktree snapshot hashes.
2. Persist draft state and artifact references.
3. Prepare a conflict-repair assignment bound to that draft, with first-edit preconditions checked against the actual file state.
4. Agent edits conflict-marked files; controller validates authorized paths and captures the changed draft.
5. Controller stages files and continues rebase, recording intent before each Git action.
6. If new evidence invalidates the architectural decision, return to bounded planning; do not merely invalidate the logical assignment.
7. After rebase completes, commit semantic repairs as controller-known commits with provenance trailers.
8. Create the final candidate identity and bind validation/review to its exact tree.

Intermediate draft validation is feedback. Final acceptance requires a committed candidate.

## 7. Candidate identity and validation binding

- `candidate.head_sha`/`tree_sha` identify a committed, reproducible candidate.
- Final validation/review bind to that tree.
- Draft validation binds to `draft_state_id` and is feedback only.
- If the final tree changes after validation, affected evidence is invalidated before promotion.
- Untracked/generated files that affect validation are declared in `untracked_manifest_json`; unknown dirty state blocks promotion.
- The candidate may be rejected; branch reset/rollback is controller-owned and recorded.

## 8. Checkpoint eligibility, intent, and promotion

### Eligibility (before any checkpoint row exists)

Eligibility is true only when:

- exact committed candidate/tree is current;
- `acceptance_kind` is valid: `initial` has no base/parent and no fabricated parent; `migration` has an accepted base checkpoint;
- contract is approved;
- all applicable keepers and negative controls pass;
- independent review has no open critical finding;
- runtime installation/profile identity is current;
- no blocking ambiguity/HOLD exists;
- lease is still owned by this run;
- validation/review/evidence identities are current.

Eligibility does **not** require the checkpoint row that promotion will create.

### Initial-checkpoint onboarding (S07)

Production initial acceptance belongs to S07 and uses the existing contract, evidence, validation, review, eligibility, and promotion owners. S04 owns repository registration/identity/target resolution and controlled Git core; its synthetic tests may construct explicitly scoped fixture F0 records. S05 owns generic promotion/recovery with a narrow eligibility interface; a fixture eligibility record is sufficient only for isolated promotion tests. S06 owns contract/keeper import and evidence/assignment preparation. S07 integrates initial acceptance into the authorized run/onboarding flow before ordinary rebase.

Production onboarding:

1. verifies authorized repository identity, exact U0/F0 ancestry, committed tree, authorized checkout/branch, and lease;
2. activates the approved contract and complete applicable keeper definitions;
3. captures the exact existing fork commit/tree as the initial acceptance subject;
4. imports prior evidence only when applicability and provenance are established;
5. performs targeted missing validation and independent review when existing evidence is insufficient;
6. evaluates ordinary semantic eligibility;
7. creates the initial checkpoint through the existing durable promotion/ref/DB mechanism;
8. permits ordinary migration only after initial acceptance.

A candidate with `acceptance_kind=initial` has no accepted base checkpoint and no fabricated parent; its upstream/fork pair, approved contract, evidence, applicable runtime identity, and promotion identity remain mandatory. A candidate with `acceptance_kind=migration` requires an accepted base checkpoint. The initial checkpoint has no parent. `init` remains registration only; the first operational rebase occurs only after initial acceptance.

### Promotion sequence

1. Compute eligibility and persist `checkpoint_promotion` in `eligible` with the eligibility evidence.
2. Persist `intent` with expected old/new refs and HEAD.
3. Perform the checkpoint-ref operation.
4. Observe the actual ref and commit/tree.
5. Persist `ref_created` with expected/observed identities.
6. In one SQLite transaction, insert the checkpoint/run records and mark `committed`.
7. Mark `accepted` only after the DB commit and ref observation agree.

There is no shared atomic transaction between Git and SQLite. An existing ref alone does not establish acceptance. A checkpoint row without a ref is incomplete. Reconcile ref/DB with exact expected old/new identities. Initial acceptance follows the same sequence with `acceptance_kind=initial`, no parent checkpoint, and no base checkpoint; ordinary migration requires an accepted parent.

## 9. Recovery matrix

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
| Session-creation operation ambiguous | Creation operation durable; actual session unknown | Reconcile before any prompt/command; never blindly repeat; ambiguous => HOLD |
| Ordinary candidate without accepted base | `acceptance_kind=migration`; no accepted base | Reject; complete initial acceptance or supply a valid accepted base |
| Old child still running | Lease expired/dead owner; child alive | Do not acquire; terminate/reconcile child first |
| Candidate tree changed | Tree mismatch | Invalidate validation/review; re-run affected gates |
| Draft changed unexpectedly | Unauthorized path/content change | Invalidate assignment evidence; HOLD/security review |
| Unrelated branch/ref changed | Ref fingerprint differs | Security/state failure; HOLD |

## 10. Rollback

- Rollback is controller-owned and recorded before execution.
- The pre-operation backup ref is the ordinary rollback target.
- `git reset --hard`/branch reset is permitted only on the authorized integration branch, after recording intent and preserving the rejected candidate ref.
- Never delete backup/checkpoint refs needed by accepted evidence.
- Never reset unrelated branches.
- A rollback that would lose unknown user work is refused.

## 11. Rerere

`rerere` is disabled for ordinary acceptance by default. If inspected, a recorded resolution is mechanical information only; it never proves semantic correctness and never substitutes for validation/review.

## 12. Synthetic fixtures and publication

- Deterministic test code may perform explicitly authorized local Git mutations inside disposable synthetic fixtures. This does not authorize coding agents or independent reviewers to invoke Git.
- Push and force-push are disabled by default. Publication requires explicit human authorization. A local accepted checkpoint is not published.

## 13. Historical replay checkout

Read-only historical discovery and controller-owned historical replay mutation are separate:

- Discovery may read the operator's development checkout, but that checkout is never used as a destructive replay fixture.
- The operator supplies an explicitly authorized dedicated historical migration checkout. ForkSync verifies its repository identity, exact U0/F0 ancestry, clean state, authorized branch, target pin, and lease before any mutation.
- ForkSync does not automatically create worktrees. Read-only discovery does not authorize mutation.
- Only controller-owned, recorded replay operations may mutate the authorized historical checkout. Push/force-push remain disabled.
- If the authorized checkout, exact reachable interval, accepted starting pair, contract/keepers, or revision-appropriate validation are unavailable, historical execution remains HOLD.

## 14. Crash tests

Required:

- ref created/DB missing and DB checkpoint/ref missing;
- old child still running after controller death/lease expiry;
- backup ref created before/after intent;
- rebase started/conflict/continued/aborted at each boundary;
- staging/commit interrupted;
- promotion intent/ref/DB boundaries, including initial acceptance without a parent;
- draft changed expectedly vs unexpectedly;
- candidate tree changed after validation;
- unrelated branch/ref mutation attempt.

## 15. Requirement mapping

- FR-001–018: run/batch/checkpoint loop, decomposition, non-monotonic difficulty.
- FR-146–155: durable dispatch attempts, session-creation reconciliation, ambiguity, recovery.
- FR-156–174: Git ownership, rebase, refs, checkpoints, recovery, aliases, historical replay checkout.
- FR-225–232: historical acceptance checkout and replay.
- SC-004: exact checkpoint identity.
- SC-005: no blind redispatch.
- SC-006: interrupted Git recovery, no unrelated branch mutation.
- SC-019: authorized historical checkout and independently accepted advancement.
- P04: draft vs candidate identity.
- P05: eligibility/intent/ref/DB/promotion ordering.
- P08: persistence interface and dispatch-attempt lifecycle.
- Initial acceptance: S07 onboarding with no fabricated base/parent; ordinary migration still requires accepted base.
