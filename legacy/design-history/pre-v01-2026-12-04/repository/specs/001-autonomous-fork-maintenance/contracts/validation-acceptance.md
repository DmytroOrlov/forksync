# Contract: Validation, Independent Review, and Acceptance

**Status**: Design only. No V0 validation or review has been executed.
**Owner**: `forksync/validation/*`, `forksync/maintenance.py`
**Covers**: FR-V0-054–FR-V0-057, FR-V0-090–FR-V0-096; SC-V0-002–SC-V0-004, SC-V0-010,
SC-V0-012–SC-V0-013.

## 1. Acceptance Authority and Promotion

Acceptance is a controller predicate. It is distinct from checkpoint promotion:

1. **Eligibility** — the committed candidate and evidence satisfy the acceptance predicate.
2. **Durable promotion intent** — expected old/new refs, HEAD, checkpoint, candidate.
3. **Checkpoint-ref creation/reconciliation**.
4. **Committed SQLite checkpoint and run record**.
5. **Final accepted/promoted status**.

Eligibility does **not** require the checkpoint row that promotion will create. A model PASS,
checked task, Converged statement, green aggregate suite, or completed assistant turn is not
eligibility or acceptance.

Initial-checkpoint acceptance is a distinct first acceptance, not a normal migration child. The
candidate is marked `acceptance_kind=initial` and has no base checkpoint; the resulting checkpoint
is marked `acceptance_kind=initial` and has no parent. It still binds the exact existing fork
commit/tree, upstream/fork pair, approved contract, complete applicable keepers, evidence,
execution-profile identity, validation/review, and promotion identity. An ordinary
`acceptance_kind=migration` candidate requires an accepted base checkpoint. Never fabricate a
parent checkpoint or substitute a Git hash, existing ref, user-supplied F0, or agent PASS for
acceptance evidence. Real initial acceptance is V04; V03 fixture eligibility is test-only.

## 2. Keeper Model

A keeper is a stable semantic obligation:

```json
{
  "keeper_id": "keeper_...",
  "semantic_id": "K-TLS-01",
  "polarity": "negative",
  "description": "Requested/ambient/probe evidence is not accepted as effective trust.",
  "validation_definition_ids": ["val_..."],
  "source_assertions": ["..."],
  "status": "active"
}
```

Rules:

- Keeper semantics are stable across changing upstream owners.
- Test implementation, file location, fixture, command, and revision-appropriate validation may
  change; the semantic obligation may not.
- A relocated/adapted test requires an explicit old-to-new mapping and evidence that the decisive
  assertion and negative control remain.
- Test counts, aggregate green status, renamed suites, zero-selected tests, snapshots, and text
  similarity are not preservation proof.
- Positive and negative controls are mandatory where the keeper requires them.
- If upstream implements the same behavior, redundant fork code may be retired only after
  equivalent positive and negative keeper behavior is established.
- A deleted source path remains in applicability and keeper coverage; it is not silently dropped.

## 3. Validation Definitions and Targets

Definitions and policy are operator-owned; each executable definition version is
candidate-independent:

```json
{
  "validation_definition_id": "val_...",
  "version": 1,
  "argv": ["python", "-m", "unittest", "tests.integration.test_x"],
  "cwd": "/authorized/checkout",
  "env_allowlist": ["PATH", "HOME", "TMPDIR"],
  "timeout_seconds": 600,
  "expected_exit": 0,
  "assertion_selector": "test_x",
  "source": "approved contract"
}
```

Rules:

- Execute exact argv; no shell by default.
- Preserve real exit codes; no `tee`/`grep`/`head`/success wrapper.
- Record stdout/stderr artifacts, cwd, env fingerprint, profile identity, and source identity.
- Candidate-controlled validation commands or acceptance configuration are rejected.
- Draft-target validation is **feedback only**; final acceptance requires a `candidate` target
  and the exact committed tree.
- Missing/unexecuted mandatory validation remains unproven.
- The validation environment is scrubbed of provider credentials. It is not an OS sandbox;
  residual risk is recorded.
- Arbitrary maintained-project validation uses the approved argv/cwd/exit/raw output/policy. Do
  not build a universal test-framework output interpreter.

Revision-appropriate executable validation definitions may need to change when upstream moves,
renames, restructures, or deletes tests. Under an already approved maintenance policy, the
implementation or review context may propose a revised mapping. The controller may activate a new
definition version only after operator-authorized scope/argv approval, actual evidence of
preserved keeper semantics, and applicable independent assertion-preserving verification. A
candidate file or model output never directly authorizes an executable command. A changed
executable selector must not automatically require routine human approval when the mandatory
assertion, security policy, and product behavior are preserved. A genuine product requirement
change, weakened assertion, new execution authority, or unresolved semantic contradiction
requires the existing HOLD/human-authorization path. This is not a validation DSL or policy
framework.

## 4. Test-Weakening Controls

Reject:

- deleted keeper test/selector;
- weakened assertion or removed negative control;
- test command replaced by a narrower/zero-test selector;
- candidate-controlled test discovery/config excluding mandatory tests;
- generated fake logs/fabricated exit codes;
- test relocation without semantic mapping;
- aggregate suite pass that does not identify the keeper assertion;
- revision-inappropriate validation that no longer tests the semantic obligation;
- a deleted path silently removing an applicable validation or keeper.

Deterministic verification does not prove arbitrary program equivalence. Semantic review handles
residual equivalence.

## 5. Independent Review

Inputs: exact candidate diff/tree, approved contract/keepers, evidence bundle, validation
argv/results/raw logs, open findings/HOLD, relevant source excerpts, reviewer role/permissions.

Review session:

- fresh context, not implementation;
- read-only permissions;
- no Git or Git-invoking scripts;
- no provider credentials/private assumptions;
- structured output only.

```json
{
  "schema_version": "1.0",
  "verdict": "pass|findings|security_failure|inconclusive",
  "findings": [
    {
      "obligation": "FR-V0-054",
      "location": "path:line",
      "evidence": ["evd_..."],
      "impact": "A keeper assertion was weakened.",
      "closure_criterion": "The decisive positive and negative assertions pass again."
    }
  ],
  "limitations": ["..."],
  "reviewed_candidate_tree": "tree_..."
}
```

Rules:

- Verdict is advisory; controller decides.
- Critical/security finding blocks eligibility.
- `inconclusive` is not a pass.
- Fresh context is a control, not statistical independence.
- Reviewer cannot weaken the contract or accept an exception.
- Reviewer cannot edit, invoke shell, or mutate Git.
- Reviewer PASS alone is not acceptance.

## 6. Finding and HOLD Closure

A finding is concrete: obligation, location, evidence, impact, closure criterion. Vague prose is
rejected.

HOLD closure: re-read open findings/changed evidence; verify corrective candidate/tree; run
affected keepers; obtain targeted review of changed areas/unresolved findings; close/reopen. Do
not repeat the entire initial review without cause. Unresolved findings remain HOLD.

## 7. Acceptance/Eligibility Predicate

Eligibility is false if any of:

- candidate tree differs from validated tree;
- an `acceptance_kind=initial` candidate has a base checkpoint or a fabricated parent, or an
  `acceptance_kind=migration` candidate lacks an accepted base checkpoint;
- contract is draft/unapproved/superseded;
- a mandatory keeper/negative control is missing, weakened, unexecuted, or revision-inappropriate;
- a deleted source path removes applicable coverage;
- validation exit code is nonzero, unknown, or masked;
- final validation targeted a draft, not the committed candidate;
- review has an open critical finding or `inconclusive` verdict;
- execution-profile identity differs from the authorized/selected profile;
- a dispatch attempt is `potentially_sent`/ambiguous, or an operation/session is unknown;
- evidence source identity/applicability is stale;
- an open HOLD or unproven mandatory obligation exists;
- the lease is not current or prior owner/children are unreconciled;
- promotion ref/DB identity cannot be reconciled;
- the candidate weakens a product contract, assertion, or security guarantee.

Eligibility does not require the checkpoint row. It requires the actual candidate/evidence state.

## 8. Promotion Record

A promotion record contains:

- promotion ID, run, candidate, acceptance kind (`initial` or `migration`), checkpoint ID
  (nullable until committed);
- eligibility evidence and bundle hashes;
- expected old/new refs and HEAD;
- operation intent/observation;
- DB commit identity/time;
- final state `eligible|intent|ref_created|committed|accepted|failed|ambiguous`;
- reconciliation evidence.

The checkpoint acceptance bundle contains: candidate commit/tree, upstream/fork identities,
contract/version, keeper set and validation definitions, validation runs, review session/findings,
execution-profile identity, evidence manifest/applicability, HOLD closure, human interventions,
and explicit unproven obligations.

An existing ref alone is not acceptance. A checkpoint row without a ref is incomplete. No shared
atomicity between Git and SQLite.

## 9. Final Acceptance and Historical Evidence

Two scopes are distinct:

- **Operational acceptance** for each run evaluates the requested target and applicable run
  contract, keepers, validation, review, security, and unresolved operations. It does not depend
  on unrelated historical benchmark evidence.
- **Final V0 acceptance** additionally verifies every active FR/SC, keeper coverage, exact
  checkpoint attribution, target-first fixtures, supported-path security, project isolation, and
  SC-V0-012 historical evidence or an honest HOLD.

Final V0 acceptance:

- verifies every requirement/SC and mandatory evidence;
- verifies accepted checkpoints and keeper coverage;
- verifies no unresolved HOLD/unproven mandatory obligation;
- reports limitations/residual risk;
- reports deferred scope explicitly;
- does not accept solely because tasks are checked;
- does not PASS while SC-V0-012 is HOLD;
- does not claim deployment/publication or deferred mechanisms.

## 10. Human Intervention Categories

Allowed: genuine product decision/contract change, material contradiction after bounded
investigation, missing mandatory infrastructure, exhausted bounded recovery, unsupported project
requirement, explicit waiver, publication authorization. Not allowed as routine gates: confirming
assignment/implementation/review/repair/checkpoint, manual prompt/evidence assembly, ordinary
state repair, approving model PASS.

## 11. Positive and Negative Controls

Positive: exact candidate passes all keepers; targeted repair closes a finding without unrelated
revalidation; evidence reuse is valid when premises unchanged; draft validation feedback leads to
a corrected candidate and final acceptance; an imported accepted starting state with applicable
evidence becomes the initial checkpoint without a fabricated parent; targeted missing
validation/review closes an insufficient initial evidence set; a validation-definition change
preserves the decisive assertion and receives independent approval.

Negative: green aggregate with removed keeper; candidate-controlled validation command; stale
tree/evidence; review `inconclusive`; ambiguous dispatch; draft contract; missing mandatory
evidence; draft validation presented as final acceptance; ref-only promotion; stale or weakened
keeper evidence used for initial acceptance; unapproved product contract used for onboarding;
initial checkpoint with a fabricated parent; ordinary candidate accepted without an accepted base;
operational rebase before initial acceptance; interrupted initial promotion treated as accepted;
deleted file silently dropping applicable keeper coverage; final PASS while SC-V0-012 is HOLD.
