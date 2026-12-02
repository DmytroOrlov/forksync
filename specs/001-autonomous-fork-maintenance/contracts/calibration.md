# Contract: Capability Measurement, Adaptation, and Historical Benchmark

**Status**: Design only. No measurement, replay, or historical acceptance has been executed.  
**Owner**: `forksync/calibration/*`, `forksync/maintenance.py`  
**Covers**: FR-019–FR-038, FR-225–FR-239; SC-008–SC-010, SC-017, SC-019; CL01–CL03; P07, P08.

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

Rules:

- `runtime_id` is the stable installation identity. PID/process start/restart do not invalidate measurements.
- A new runtime installation, executable/closure hash, provider/model/variant, workflow, profile, agent, focus, or relevant project class invalidates measured applicability for the affected scope.
- Project measurements are isolated. A transfer is a separate estimate record.
- Model self-assessment, names, public benchmarks, and fixed commit/file/line/token counts are not capability evidence.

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
- unavailable telemetry explicitly.

Unavailable metrics are `null` and reported. They are never estimated or invented.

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
- revision-appropriate keeper/validation availability.

Commit count may be a feature, never the sole estimate. A batch may contain several internally manageable slices. Intermediate product-invalid states are never accepted because one slice passes.

## 4. Candidate scope ordering and selection

The controller enumerates reachable, coherent consecutive upstream endpoints from the pinned history. It orders candidate batches by:

1. coherence/consecutiveness;
2. affected seam/contract risk;
3. coupling and validation surface;
4. currently available evidence/keeper coverage;
5. expected implementation slices;
6. safety/security boundaries.

It selects the largest coherent scope the current profile can plausibly handle, preserving the pinned ultimate target. It may skip a transiently broken intermediate revision only by selecting a later coherent endpoint with recorded evidence. It never cherry-picks arbitrary commits.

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

Growth means selecting a larger coherent scope, not blindly adding commits or exceeding a hard safety limit. An accepted manageable assignment can justify a larger subsequent workload; monotonic cross-run improvement is not required.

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

Invalidate measurements when execution profile/runtime installation or relevant project characteristics change, or evidence/validation premises no longer apply. Do not average incompatible profiles.

## 6. Non-attribution and hard limits

- Infrastructure/network/missing evidence/invalid architectural hypothesis/broken upstream/product contradiction are not implementation capability failures.
- Slow first edit alone does not reduce budgets.
- Preparation failure, invalid first edit, implementation defect, established overload, execution inefficiency, and review failure are distinct.
- A defective assignment does not automatically reduce implementation capability.
- Safety limits are not capability measurements.
- A hard cost/token/time limit that cannot be measured or conservatively enforced must not be advertised as effective. The controller reports the unsupported/blocked configuration and fails closed for that limit mode; it does not claim enforcement.

## 7. Controlled replay for SC-008

Baseline: static initial conservative policy using the same initial batch/slice scopes, never adapting, with the same validation/review policy.

Fixtures: manageable then larger coherent interval; oversized slice inside a valid batch; transient broken upstream; infrastructure failure; slow-but-accepted implementation; unchanged repeat; non-improving adaptation.

Report per run: accepted progress, scope changes, validation/repair cost, human interventions, duration/available tokens/cost, failure classification, and non-improving cases. Fixed fixtures/baseline, recorded seeds/conditions, stated experiment budget. Reproducible and non-vacuous; no monotonic performance requirement.

## 8. Calibration transfer

A transfer record contains source/recipient profile, estimate, provenance, compatibility (provider/model/variant/runtime installation/workflow/agent/focus), and status `estimate`. Rules:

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
6. evidence-reuse applicability and remaining unproven obligations.

A smaller approved derivative benchmark contract must be explicitly bound to its reproducible fork fixture and operator approval. Do not silently narrow the full historical fork contract. Do not declare the entire fork accepted because TLS keepers passed.

Do not assume final feature 016 test commands exist or mean the same at the historical checkpoint. Preserve semantic assertions while allowing revision-appropriate validation definitions. Reuse unaffected evidence only with demonstrated applicability.

The bounded replay command uses the frozen benchmark endpoint, not the extended target. If the exact interval, starting checkpoint, contract activation, or keeper evidence is unavailable, SC-019 remains **HOLD**. It is not replaced by a synthetic PASS. The absence does not block FS1–FS3. Do not fabricate results or request a stronger model to make the benchmark succeed.

Optional stronger-model experiments are reported separately and never substitute for Terra Low.

## 10. Positive and negative controls

Positive: accepted manageable outcome grows next coherent scope; overload decomposes; profile measurements persist across runtime restart; compatible transfer estimate; controlled replay reports non-improvement; frozen historical interval advances.

Negative: infrastructure/slow first edit/preparation failure reduces capability; fixed commit/token count as capability; incompatible transfer as direct measurement; synthetic checkpoint for SC-017/SC-019; extended target used as bounded replay endpoint; TLS-only keepers used to declare full fork acceptance; historical attempt without accepted advancement.
