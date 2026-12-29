# Contract: Maintenance Outcomes, Simple Adaptation, and Historical Demonstration

**Status**: Design only. No V0 measurement or historical acceptance has been executed.
**Owner**: `forksync/outcomes.py`, `forksync/maintenance.py`
**Covers**: FR-V0-060–FR-V0-064, FR-V0-090–FR-V0-095; SC-V0-005–SC-V0-012; CL02, CL03, CL07.

This file retains its historical `calibration.md` filename to avoid a competing contract path.
Its V0 content is deliberately smaller than the former calibration subsystem.

## 1. Basic Outcome Record

A maintenance outcome is a basic observed record tied to the actual execution profile:

```json
{
  "outcome_id": "out_...",
  "run_id": "run_...",
  "batch_id": "bat_...",
  "assignment_id": "asg_...",
  "execution_profile_id": "exec_...",
  "provider": "splashNext",
  "model": "ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M",
  "variant": "xhigh",
  "runtime_id": "runtime_installation_...",
  "interval_start": "U0",
  "interval_end": "U1",
  "assignment_scope": {"kind": "rebase_adaptation", "paths": ["..."]},
  "accepted_progress": {
    "checkpoint_advanced": true,
    "keepers_passed": 12,
    "architecture_transitions": 1
  },
  "duration_ms": 0,
  "tokens": null,
  "cost_usd": null,
  "repair_attempts": 0,
  "human_interventions": 0,
  "failure_class": "none|preparation_failure|implementation_defect|implementation_overload|execution_inefficiency|review_failure|infrastructure|transient_upstream|security",
  "created_at": 0
}
```

Rules:

- Record only supported observations. Unavailable token/cost values are `null` and reported as
  unavailable; never estimate or invent them.
- Associate the outcome with the actual verified execution identity where available. A mismatched
  or unknown actual identity is not a valid profile-attributed outcome.
- Do not introduce capability profiles, a learning system, a third budget, or a replay engine.
- A concise assignment that preserves the same acceptance guarantees may be preferable to a more
  elaborate one. More stages, checks, agents, or prompt length are not evidence of better
  capability.
- Infrastructure failure, invalid preparation, and slow first edit are not implementation
  capability failures.

## 2. Simple Workload Controls

Two independent controls remain:

- **Upstream batch**: the coherent consecutive upstream interval selected for integration.
- **Implementation assignment**: the authorized work given to one implementation execution.

Workload features include affected fork seams/contracts, architecture owners, API/caller impact,
conflict count/nature, dependency changes, coupling, security/concurrency boundaries, evidence/
context size, number of internally manageable assignments, validation surface, deleted files, and
the net architectural impact of the pinned target relative to the accepted pair. Commit count is a
feature, never the sole estimate.

A batch may contain several internally manageable assignments. An oversized assignment does not
automatically shrink a valid batch. Intermediate product-invalid states are never accepted because
one assignment passes.

## 3. Target-First Selection

Selection starts from the pinned target:

- deterministic coarse evidence: pinned ancestry, meaningful reachable endpoints, changed paths,
  deleted files, fork seams, surviving/replaced owners, APIs/callers, dependencies, validation
  surface, net architecture-boundary changes;
- proportionate detailed evidence where needed: direct adaptation burden, coupled owners,
  plausible internal assignments, keeper/security constraints, repeated adaptation/validation
  cost, uncertainty, and compatibility with batch/assignment limits.

Prefer target-first/newest-to-oldest investigation of meaningful endpoints. No traversal algorithm
is mandated. Do not assume monotonic complexity or terminate solely because an earlier
intermediate appears oversized. A later endpoint may be easier, and a working intermediate
architecture may be skipped as a fork-adaptation checkpoint when its implementation has been
superseded.

All upstream history through the selected endpoint remains integrated through genuine rebase. No
cherry-picking. If the target is directly manageable, avoid unnecessary intermediate checkpoints
and their cost. If the direct transition is too coupled, choose a conservative earlier coherent
checkpoint or a justified internal decomposition. Recalculate after accepted checkpoints or
material new evidence. Do not build a universal architecture-version detector, exhaustive route
optimizer, or per-commit model-analysis service.

## 4. Simple Independent Adjustment

The initial policy is a small, understandable set of outcomes:

- **Hold** when evidence is insufficient, outcomes are mixed, failure is preparation/infrastructure/
  transient upstream/review, or the next scope is unclear.
- **Decompose** when a valid assignment is repeatedly too large or coupled; keep the batch when
  only the assignment is the cause.
- **Reduce the interval** only when interval-level coupling/evidence shows it is materially
  unmanageable, and select an earlier coherent endpoint.
- **Grow** only after accepted manageable work in the same profile and a larger coherent scope
  that remains manageable.
- **Unknown** uses the smallest coherent safe scope or a declared conservative initial scope; it
  does not guess from model names or benchmarks.
- **Invalidate** outcome applicability when the execution profile or relevant project
  characteristics change.
- **Recalculate** the route after an accepted checkpoint or material evidence.

Growth means selecting a larger coherent scope, not blindly adding commits or exceeding a hard
safety limit. Monotonic cross-run improvement is not required. A later endpoint may be easier than
an earlier one.

## 5. Non-Attribution and Hard Limits

- Infrastructure/network/missing evidence/invalid architectural hypothesis/broken upstream/product
  contradiction are not implementation capability failures.
- Slow first edit alone does not reduce engineering estimates.
- Preparation failure, implementation defect, established overload, execution inefficiency, and
  review failure are distinct.
- A defective assignment does not automatically reduce implementation capability.
- Safety limits are not capability measurements.
- A hard cost/token/time/limit that cannot be measured or conservatively enforced must not be
  advertised as effective. Report the unsupported/blocked configuration and fail closed for that
  limit mode.

## 6. Deferred Measurement Work

The following are outside V0:

- capability profiles and capability-profile learning;
- measurement-identity admission machinery beyond recording the actual profile on an outcome;
- calibration transfer;
- controlled replay, static baseline comparison, and comparative-superiority claims;
- detailed first-edit/repeated-read telemetry;
- focus-specific diagnostics;
- automatic optimization of the cognitive workflow.

V0 records enough real operational data to evaluate whether a later extension is worthwhile. It
does not need to prove superiority over an elaborate baseline to ship.

## 7. Historical Demonstration

Historical validation is an ordinary maintenance run, not a separate replay product.

Layers:

- **A. Synthetic** — deterministic integration/fault injection; cannot satisfy SC-V0-012.
- **B. Real protected runtime** — actual ordinary-prompt inference with the selected profile;
  cannot be simulated.
- **C. Historical** — independently accepted historical advancement on an authorized dedicated
  checkout; cannot be satisfied by an attempt, plan, invocation, or unaccepted candidate.

Historical inputs are frozen before execution:

1. exact reproducible reachable consecutive upstream interval;
2. actually accepted starting upstream/fork pair;
3. exact bounded benchmark endpoint, separate from the extended target;
4. complete approved contract applicable to the starting fork, or an explicitly approved
   derivative contract bound to a reproducible fork fixture;
5. all applicable keepers, including other fork features affected by the interval;
6. revision-appropriate executable validation definitions and evidence-reuse applicability;
7. an explicitly authorized dedicated historical checkout, verified by the controller.

Read-only discovery may read an active development checkout but never authorizes destructive
replay on it. ForkSync does not automatically create worktrees. The extended approximately
852-commit target is not automatically the benchmark endpoint. Do not declare the entire fork
accepted because one keeper family passed. Do not assume final feature 016 test commands exist or
mean the same at the historical checkpoint.

If the exact interval, starting checkpoint, contract activation, keeper evidence,
revision-appropriate validation, authorized checkout, or selected-profile inference is
unavailable, SC-V0-012 remains **HOLD**. It is not replaced by a synthetic PASS or an unaccepted
candidate. The absence does not block V02–V05 or V07 implementation/reporting, but it blocks final
V0 acceptance PASS. Do not fabricate results, require a stronger model, or introduce a manual
external factory of prompts/reviews to make the benchmark succeed.

The historical report records the demonstrated interval, accepted progress/architecture
transitions, keepers, human interventions, prompt/implementation/review cost where available,
repair rounds, unsuccessful/non-improving attempts, validation cost, recurring integration
surface, and unresolved obligations. Unavailable metrics remain null.

## 8. Positive and Negative Controls

Positive: accepted manageable outcome allows a larger coherent scope; overload decomposes an
assignment without shrinking a valid batch; outcome records persist across runtime restart;
historical run advances on an authorized dedicated checkout; target-first selection avoids a
superseded intermediate checkpoint where direct adaptation is manageable; infrastructure failure
does not reduce the engineering estimate.

Negative: infrastructure/slow first edit/preparation failure reduces capability; fixed commit/
token count used as capability; synthetic checkpoint substituted for SC-V0-010/SC-V0-012; extended
target used as the bounded benchmark endpoint; one keeper family used to declare full fork
acceptance; historical attempt without accepted advancement; a working but superseded intermediate
architecture adapted merely because it is reachable; active development checkout used as a
destructive historical fixture; final V0 PASS while SC-V0-012 is HOLD.
