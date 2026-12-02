# Contract: Validation, Independent Review, and Acceptance

**Status**: Design only. No validation or review has been executed.  
**Owner**: `forksync/validation/*`, `forksync/workflow/*`  
**Covers**: FR-175–FR-194; SC-002–SC-004, SC-018; CL03, CL04; P03, P05.

## 1. Acceptance authority and promotion

Acceptance is a controller predicate. It is distinct from checkpoint promotion:

1. **Eligibility** — the committed candidate and evidence satisfy the acceptance predicate.
2. **Durable promotion intent** — expected old/new refs, HEAD, checkpoint, candidate.
3. **Checkpoint-ref creation/reconciliation**.
4. **Committed SQLite checkpoint and run record**.
5. **Final accepted/promoted status**.

Eligibility does **not** require the checkpoint row that promotion will create. A model PASS, checked task box, Converged statement, green aggregate suite, or completed assistant turn is not eligibility or acceptance.

## 2. Keeper model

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
- Test implementation, file location, fixture, command, and revision-appropriate validation may change; the semantic obligation may not.
- A relocated/adapted test requires an explicit old-to-new mapping and evidence that the decisive assertion and negative control remain.
- Test counts, aggregate green status, renamed suites, zero-selected tests, snapshots, and text similarity are not preservation proof.
- Positive and negative controls are mandatory where the keeper requires them.

## 3. Validation definitions and targets

Definitions are operator-owned and candidate-independent:

```json
{
  "validation_definition_id": "val_...",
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
- Record stdout/stderr artifacts, cwd, env fingerprint, runtime/process identity, and source identity.
- Candidate-controlled validation commands or acceptance configuration are rejected.
- Draft-target validation is **feedback only**; final acceptance requires a `candidate` target and the exact committed tree.
- Missing/unexecuted mandatory validation remains unproven.
- The validation environment is scrubbed of provider credentials. It is not an OS sandbox; residual risk is recorded.

## 4. Test weakening controls

Reject:

- deleted keeper test/selector;
- weakened assertion or removed negative control;
- test command replaced by a narrower/zero-test selector;
- candidate-controlled test discovery/config excluding mandatory tests;
- generated fake logs/fabricated exit codes;
- test relocation without semantic mapping;
- aggregate suite pass that does not identify the keeper assertion;
- revision-inappropriate validation that no longer tests the semantic obligation.

Deterministic verification does not prove arbitrary program equivalence. Semantic review handles residual equivalence.

## 5. Independent review

Inputs: exact candidate diff/tree, approved contract/keepers, evidence bundle, validation argv/results/raw logs, open findings/HOLD, relevant source excerpts, reviewer role/permissions.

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
      "obligation": "FR-081",
      "location": "path:line",
      "evidence": ["evd_..."],
      "impact": "Implementation-focus instructions can leak into review.",
      "closure_criterion": "Negative control shows no hook in review session."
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

## 6. Finding and HOLD closure

A finding is concrete: obligation, location, evidence, impact, closure criterion. Vague prose is rejected.

HOLD closure: re-read open findings/changed evidence; verify corrective candidate/tree; run affected keepers; obtain targeted review of changed areas/unresolved findings; close/reopen. Do not repeat the entire initial review without cause. Unresolved findings remain HOLD.

## 7. Acceptance/eligibility predicate

Eligibility is false if any of:

- candidate tree differs from validated tree;
- contract is draft/unapproved/superseded;
- a mandatory keeper/negative control is missing, weakened, unexecuted, or revision-inappropriate;
- validation exit code is nonzero, unknown, or masked;
- final validation targeted a draft, not the committed candidate;
- review has an open critical finding or `inconclusive` verdict;
- runtime installation/profile identity differs from the authorized profile;
- a dispatch attempt is `potentially_sent`/ambiguous, or an operation/session is unknown;
- evidence source identity/applicability is stale;
- an open HOLD or unproven mandatory obligation exists;
- the lease is not current or prior owner/children are unreconciled;
- promotion ref/DB identity cannot be reconciled;
- the candidate weakens a product contract, assertion, or security guarantee.

Eligibility does not require the checkpoint row. It requires the actual candidate/evidence state.

## 8. Promotion record

A promotion record contains:

- promotion ID, run, candidate, checkpoint ID (nullable until committed);
- eligibility evidence and bundle hashes;
- expected old/new refs and HEAD;
- operation intent/observation;
- DB commit identity/time;
- final state `eligible|intent|ref_created|committed|accepted|failed|ambiguous`;
- reconciliation evidence.

The checkpoint acceptance bundle contains: candidate commit/tree, upstream/fork identities, contract/version, keeper set and validation definitions, validation runs, review session/findings, runtime installation/profile identity, evidence manifest/applicability, HOLD closure, human interventions, and explicit unproven obligations.

An existing ref alone is not acceptance. A checkpoint row without a ref is incomplete. No shared atomicity between Git and SQLite.

## 9. Final Convergence

Final Convergence is a distinct mandatory gate:

- verifies every requirement/SC and mandatory evidence;
- verifies accepted checkpoints and keeper coverage;
- verifies no unresolved HOLD/unproven mandatory obligation;
- reports limitations/residual risk;
- does not accept solely because tasks are checked;
- does not claim deployment/publication.

## 10. Human intervention categories

Allowed: genuine product decision/contract change, material contradiction after bounded investigation, missing mandatory infrastructure, exhausted bounded recovery, explicit waiver, publication authorization. Not allowed as routine gates: confirming planning/evidence/implementation/review/repair/checkpoint, manual prompt/evidence assembly, ordinary state repair, approving model PASS.

## 11. Positive and negative controls

Positive: exact candidate passes all keepers; targeted repair closes a finding without unrelated revalidation; evidence reuse valid when premises unchanged; draft validation feedback leads to a corrected candidate and final acceptance.

Negative: green aggregate with removed keeper; candidate-controlled validation command; stale tree/evidence; review `inconclusive`; ambiguous dispatch; draft contract; missing mandatory evidence; draft validation presented as final acceptance; ref-only promotion.
