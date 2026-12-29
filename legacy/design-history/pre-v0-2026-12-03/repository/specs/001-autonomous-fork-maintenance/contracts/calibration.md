# Contract: Capability Measurement, Adaptation, and Historical Benchmark

**Status**: Design only. No measurement, replay, or historical acceptance has been executed.  
**Owner**: `forksync/calibration/*`, `forksync/maintenance.py`  
**Covers**: FR-019–FR-038, FR-225–FR-239; SC-008–SC-010, SC-017, SC-019; CL01–CL03; R01; P07, P08.

## 1. Capability identity

A capability profile is keyed by the stable execution profile, not a process instance:

```json
{
  "profile_id": "cap_...",
  "project_id": "prj_...",
  "execution_profile_id": "exec_...",
  "provider": "provider",
  "model": "model",
  "variant": "variant",
  "runtime_id": "runtime_installation_...",
  "workflow_id": "workflow_...",
  "agent": "implement",
  "focus": "enabled",
  "project_class": "declared-characteristics",
  "source_kind": "measured",
  "batch_budget": {},
  "slice_budget": {},
  "sample_count": 0,
  "status": "active",
  "updated_at": 0
}
```

`execution_profile_id` resolves to the immutable execution profile, which includes the stable preparation-policy identity.

Rules:

- `runtime_id` is the stable installation identity. PID/process start/restart do not invalidate measurements.
- A direct capability measurement is admitted only for the actual verified execution identity recorded for the measured work, not merely the requested model/profile. A mismatched or unknown actual execution identity is not a valid direct measurement; the observation remains unavailable/unknown for that profile.
- The immutable execution profile includes the stable `preparation_policy` identity. Measurements from materially different coordination strategies are not silently mixed. Reuse the existing execution-profile, workflow, diagnostics, and calibration records; do not add a separate policy-learning subsystem just to label a policy.
- A new runtime installation, executable/closure hash, provider/model/variant, workflow, profile, preparation policy, agent, focus, or relevant project class invalidates measured applicability for the affected scope.
- Project measurements are isolated. A transfer is a separate estimate record.
- Model self-assessment, names, public benchmarks, and fixed commit/file/line/token counts are not capability evidence.
- Coordination cost is measured alongside capability. Prompt length, time to first edit, implementation speed, or individual model cost are not optimized in isolation; an efficient-looking implementation that requires expensive preparation or repeated repair may be more expensive overall.

## 2. Measurement and diagnostics

```json
{
  "measurement_id": "mea_...",
  "profile_id": "cap_...",
  "run_id": "run_...",
  "batch_id": "bat_...",
  "slice_id": "slc_...",
  "diagnostics_id": "dia_...",
  "outcome": "accepted|rejected|oversized|replan|infrastructure_failure|preparation_failure",
  "accepted_progress": {
    "checkpoint_advanced": true,
    "architecture_transitions": 1,
    "keepers_passed": 12
  },
  "duration_ms": 0,
  "tokens": null,
  "cost_usd": null,
  "coordination_cost_json": null,
  "repair_rounds": 0,
  "failure_class": "none|preparation_failure|implementation_defect|implementation_overload|execution_inefficiency|review_failure|infrastructure|transient_upstream|security",
  "human_interventions": 0,
  "created_at": 0
}
```

Execution diagnostics record, where supported:

- time and token observations before the first substantive edit;
- repeated reads/planning without new evidence;
- planned-action completion and unresolved planned actions;
- corrective/validation-feedback rounds;
- accepted-slice cost;
- coordination cost separately for deterministic evidence acquisition, model-based planning, additional technical feasibility checking, prompt preparation, implementation, independent review, validation, repair/repeated preparation, and total cost per accepted scope;
- unavailable telemetry explicitly.

Unavailable metrics are `null` and reported. They are never estimated or invented. Coordination cost is attributed to the execution-profile/preparation-policy identity under which it was incurred. A concise assignment that preserves the same acceptance guarantees may be preferable to a more elaborate assignment; the controller does not equate more stages, checks, agents, or prompt length with better capability.

## 3. Workload representation

Batch and slice scopes are represented by meaningful features:

- affected fork seams and contracts;
- architecture owners changed;
- API/caller impact;
- conflict count/nature;
- dependency changes;
- coupling between affected areas;
- security/concurrency boundaries;
- expected evidence/context size;
- number of independently manageable slices;
- validation surface;
- revision-appropriate keeper/validation availability;
- net architectural impact of the pinned ultimate target relative to the current accepted upstream/fork pair;
- evidence of replaced or superseded intermediate architectures;
- expected preparation/coordination cost, not only implementation size.

Commit count may be a feature, never the sole estimate. Prompt/evidence context size belongs within implementation workload estimation; it is not a third independent budget. A batch may contain several internally manageable slices. Intermediate product-invalid states are never accepted because one slice passes. Batch and slice budgets remain separate.

## 4. Candidate scope ordering and target-aware lookahead

The controller optimizes the total cost of reaching the pinned target with accepted behavior, not merely the next integration attempt. It enumerates reachable, coherent consecutive upstream endpoints from the pinned history and performs bounded two-stage candidate selection.

### Stage 1 — deterministic coarse investigation

Cheap deterministic observations over accumulated history identify:

- pinned ancestry and meaningful reachable endpoints;
- changed paths and relevant fork seams;
- surviving versus replaced architecture owners;
- APIs and callers;
- dependencies and validation surface;
- net changes at meaningful architecture boundaries;
- evidence that intermediate implementations were replaced again.

Cheap deterministic observations may inspect accumulated history. They must not require a model call or a trial migration per upstream commit.

### Stage 2 — proportionate detailed evaluation

For the plausible endpoints, estimate:

- direct adaptation burden;
- affected and coupled owners;
- plausible internal slice decomposition;
- mandatory keeper and security constraints;
- repeated adaptation and validation cost;
- uncertainty and evidence availability;
- compatibility with current batch and slice budgets.

Prefer target-first or newest-to-oldest investigation of meaningful endpoints. No particular traversal algorithm is mandated. Do not terminate candidate investigation solely because an earlier intermediate revision appears oversized. Do not assume monotonic complexity or use binary search as a general correctness assumption: a later endpoint may be easier despite containing more commits, and a working intermediate architecture may be skipped as a fork-adaptation checkpoint when its implementation has been superseded.

All upstream history through the selected reachable endpoint remains integrated through genuine rebase. Do not cherry-pick arbitrary upstream changes or discard legitimate upstream history. If the target is directly manageable, avoid unnecessary intermediate checkpoints and their planning, implementation, validation, and review costs. If the direct transition is too coupled, choose a conservative earlier coherent checkpoint or a justified internal decomposition.

Estimates remain distinct from measured capability. Recalculate the remaining route after accepted checkpoints or material new evidence. Do not build a universal architectural-version detector, exhaustive global route optimizer, or per-commit model-analysis service. The selection mechanism remains proportionate to actual architectural uncertainty; a simple direct transition with sufficient evidence does not require a complex multistage search.

## 5. Adaptation policy

The initial policy is a simple bounded, configurable **hold / grow / reduce** strategy. Tasks select numeric defaults and fixture sizes; no AIMD/fixed coefficient/ML predictor is required.

### Hold

- sample count insufficient for the feature class;
- outcomes mixed without a stable signal;
- failure is preparation/evidence/infrastructure/transient-upstream/review, not established overload;
- security/contract ambiguity;
- next scope not clearly larger/smaller.

### Grow

After sufficient accepted evidence in the same feature class:

- accepted candidate/checkpoint with all applicable keepers;
- no established overload;
- assignment completion without unresolved planned work or repeated scope-related repair;
- stable execution profile;
- next larger coherent scope remains internally manageable.

Target-aware evidence of avoided repeated adaptation is a favorable selection signal, not a prerequisite for ordinary budget growth.

Growth means selecting a larger coherent scope, not blindly adding commits or exceeding a hard safety limit. An accepted manageable assignment can justify a larger subsequent workload; monotonic cross-run improvement is not required. A later endpoint may be easier than an earlier one; do not infer difficulty from commit count alone.

### Reduce/decompose

Established overload means a repeatable scope-attributable signal, for example:

- incomplete authorized slice after a valid assignment;
- repeated scope-related repair/findings;
- context exhaustion attributable to assignment size;
- validation failures caused by coupled changes in one assignment;
- an indivisible transition that exceeds capability.

Decompose the slice; reduce the batch only when the coupling/interval itself is the cause. Do not shrink a valid batch because one internal slice failed.

### Unknown handling

Unknown capability/profile uses the smallest coherent safe scope or a declared conservative initial scope. It does not infer capability from model names or benchmarks. Insufficient evidence holds rather than guessing.

### Invalidate

Invalidate measurements when execution profile/runtime installation, preparation policy, or relevant project characteristics change, or evidence/validation premises no longer apply. Do not average incompatible profiles.

### Recalculate route

After an accepted checkpoint or material new evidence, recalculate the remaining route to the pinned target. A previously selected intermediate checkpoint is not retained merely because it was planned earlier. Do not treat the first plausible endpoint as a permanent commitment.

## 6. Non-attribution and hard limits

- Infrastructure/network/missing evidence/invalid architectural hypothesis/broken upstream/product contradiction are not implementation capability failures.
- Slow first edit alone does not reduce budgets.
- Preparation failure, invalid first edit, implementation defect, established overload, execution inefficiency, and review failure are distinct.
- Failed preparation is not implementation overload. A defective assignment does not automatically reduce implementation capability.
- A short prompt is not sufficient if it omits a necessary invariant or negative assertion; an elaborate workflow is not better merely because it contains more checks or stages.
- Safety limits are not capability measurements.
- A hard cost/token/time limit that cannot be measured or conservatively enforced must not be advertised as effective. The controller reports the unsupported/blocked configuration and fails closed for that limit mode; it does not claim enforcement.

## 7. Controlled replay for SC-008

Baseline: static initial conservative policy using the same initial batch/slice scopes, never adapting, with the same validation/review policy. Retain the static conservative baseline for SC-008.

Fixtures: manageable then larger coherent interval; oversized slice inside a valid batch; transient broken upstream; infrastructure failure; slow-but-accepted implementation; unchanged repeat; non-improving adaptation; minimal-sufficient versus expanded preparation under equivalent acceptance requirements; target-aware lookahead (fixtures A–H below); large accumulated history.

Report per run: accepted progress, scope changes, avoided repeated adaptations, candidate investigation, preparation, implementation, repair, independent review, validation, total duration, human interventions, available tokens/cost, failure classification, and non-improving cases. Also report, where supported, deterministic evidence acquisition, model-based planning, additional feasibility checking, prompt preparation, implementation, independent review, validation, repair/repeated preparation, total coordination cost per accepted scope, and the cost of lookahead itself. Fixed fixtures/baseline, recorded seeds/conditions, stated experiment budget. Reproducible and non-vacuous; no monotonic performance requirement. Do not assume a more elaborate candidate analysis pays for itself, and do not guarantee universal improvement.

### Target-aware lookahead fixtures

A. A0 → working A1 → A2, where A1 is superseded and direct A0-to-A2 adaptation is manageable. Verify actual avoidance of unnecessary A1 adaptation work, not merely an endpoint label.
B. Difficult intermediate revision followed by a coherent repair. The later endpoint remains eligible despite earlier difficulty.
C. Newest target too coupled. Select an earlier coherent checkpoint or justified internal decomposition.
D. Apparently cheaper endpoint violates mandatory behavior. Reject the unsupported shortcut or preserve the behavior through adaptation.
E. A large interval contains several manageable internal slices. An oversized individual assignment does not automatically shrink the batch.
F. Misleading release label, commit description, rename, or unrelated change. Selection uses actual owner/API/caller evidence.
G. Large accumulated synthetic history. Demonstrate bounded expensive investigation without a model call or trial migration per commit.
H. Persisted calibration reused on another history. Adapt to actual architectural impact, not a fixed weekly commit limit.

A controlled forward-only comparison may supplement these fixtures using equivalent starting conditions, product contract, keeper policy, target, and accounting. Keep adaptive batch and slice budgets separate; prompt/evidence context belongs within implementation workload estimation; do not create a third independent learning system.

## 8. Calibration transfer

A transfer record contains source/recipient profile, estimate, provenance, compatibility (provider/model/variant/runtime installation/workflow/preparation policy/agent/focus), and status `estimate`. Rules:

- Transfer only relevant observations through a compatible shared execution profile.
- Preserve provenance; label estimate, not direct measurement.
- Never transfer source excerpts, private prompts, findings, checkpoints, credentials, or project content.
- Recipient may use it for initial calibration; it must not overwrite direct measurements.
- Positive: authorized compatible transfer appears as estimate. Negative: incompatible/unapproved transfer rejected; project content absent.

## 9. Historical OpenCode benchmark

### Layers

- **A. Synthetic** — deterministic integration/fault injection; cannot satisfy SC-017/SC-019.
- **B. Protected runtime** — actual inference with configured Terra Low; cannot be simulated.
- **C. Historical** — independently accepted OpenCode advancement; cannot be satisfied by an attempt, plan, invocation, or unaccepted candidate.

### Historical inputs

- upstream base `7828491cc9d8e482eda4f7ca7bb2287fdbecca00`;
- historical fork tip `75eac78b27f20096e95b832034208aab0882693f`;
- extended upstream target `9e65f320a08ceb93528a22d718a4b3504a6a09b5`;
- feature 016 historical maintenance evidence as candidate contract source, currently DRAFT;
- TLS/admission as the **preferred candidate architecture-transition family**, not an already established bounded upstream interval.

The extended target is not automatically the mandatory benchmark endpoint. The benchmark must select a reproducible reachable consecutive upstream interval using actual historical Git evidence. Freeze before execution:

1. exact accepted starting upstream/fork pair;
2. exact benchmark target (separate from the extended target);
3. complete approved contract applicable to the chosen starting fork;
4. all applicable keepers, including other fork features affected by the interval;
5. revision-appropriate executable validation definitions;
6. evidence-reuse applicability and remaining unproven obligations;
7. an explicitly authorized dedicated historical migration checkout, verified by the controller; the operator's active OpenCode development checkout is never a destructive replay fixture, and ForkSync does not automatically create worktrees.

Read-only historical discovery and controller-owned replay mutation are separate. Discovery does not authorize mutation. A smaller approved derivative benchmark contract must be explicitly bound to its reproducible fork fixture and operator approval. Do not silently narrow the full historical fork contract. Do not declare the entire fork accepted because TLS keepers passed.

Do not assume final feature 016 test commands exist or mean the same at the historical checkpoint. Preserve semantic assertions while allowing revision-appropriate validation definitions. Reuse unaffected evidence only with demonstrated applicability.

The bounded replay command uses the frozen benchmark endpoint, not the extended target. If the exact interval, starting checkpoint, contract activation, keeper evidence, revision-appropriate validation, or authorized dedicated historical checkout is unavailable, SC-019 remains **HOLD**. It is not replaced by a synthetic PASS or an unaccepted candidate. The absence does not block S00–S09 or implementation/reporting work in S11, but it does block final Convergence PASS. Do not fabricate results, require a stronger model, or introduce a manual external factory of prompts and reviews to make the benchmark succeed.

Optional stronger-model experiments are reported separately and never substitute for Terra Low.

## 10. Positive and negative controls

Positive: accepted manageable outcome grows next coherent scope; overload decomposes; profile measurements persist across runtime restart; compatible transfer estimate; controlled replay reports non-improvement; minimal-sufficient and expanded preparation both satisfy equivalent acceptance; lookahead avoids a superseded intermediate checkpoint where direct adaptation is manageable; frozen historical interval advances on an authorized dedicated checkout.

Negative: infrastructure/slow first edit/preparation failure reduces capability; fixed commit/token count as capability; incompatible transfer as direct measurement; synthetic checkpoint for SC-017/SC-019; extended target used as bounded replay endpoint; TLS-only keepers used to declare full fork acceptance; historical attempt without accepted advancement; a working but superseded intermediate architecture adapted merely because it is reachable; a short prompt accepted without a necessary invariant/negative assertion; an elaborate workflow credited solely for more stages; measurements from different preparation policies silently mixed; lookahead cost omitted from the comparison; active development checkout used as a destructive historical fixture.
