# Contract: Evidence Records and Implementation Assignments

**Status**: Design only.  
**Owner**: `forksync/evidence/*`, `forksync/assignment/*`  
**Covers**: FR-039–FR-078; SC-011, SC-013, SC-015; CL06; R01; P03, P04, P06, P08.

## 1. Evidence identity

Evidence is immutable. Git-object sources and controller-captured worktree snapshots remain distinct.

```json
{
  "schema_version": "1.0",
  "evidence_id": "evd_...",
  "project_id": "prj_...",
  "run_id": "run_...",
  "kind": "source_excerpt",
  "source_kind": "git_blob | git_diff | git_tree | worktree_snapshot | draft_state | validation_output | runtime_observation | model_proposal",
  "source_sha": "F0 or null",
  "draft_state_id": "draft_... or null",
  "path": "packages/core/src/example.ts",
  "line_start": 120,
  "line_end": 168,
  "content_hash": "sha256:...",
  "artifact_id": "art_...",
  "provenance": "git show F0:path | controller worktree snapshot draft_...",
  "applicability": {
    "paths": ["packages/core/src/example.ts"],
    "symbols": ["Example.run"],
    "contracts": ["contract_..."],
    "keepers": ["keeper_..."],
    "runtime": "runtime_...",
    "validation_env": "env_..."
  },
  "limitations": ["source-visible only; not runtime-tested"],
  "status": "observed",
  "created_at": 0
}
```

Rules:

- `source_kind` distinguishes Git blobs from worktree snapshots/drafts.
- A `model_proposal` is never `observed` evidence; it is an estimate/hypothesis until independently verified.
- `content_hash`/`artifact_id` must match stored bytes.
- `status` is `observed`, `estimated`, or `unexecuted`.
- `applicability` is a conservative declared closure, not universal dependency tracking.
- Unknown applicability triggers targeted revalidation or HOLD.

## 2. Deterministic collection and draft capture

The controller collects without model authority:

- repository identity, target pin, accepted checkpoint pair;
- old upstream, accepted fork, proposed upstream;
- `git diff --name-status`, renames, deletions, conflicts;
- changed paths/symbols, callers, architecture owners;
- contract/keeper IDs and validation definitions;
- prior findings, HOLD records, failed attempts;
- for target-aware selection, cheap deterministic evidence about pinned ancestry, meaningful reachable endpoints, changed paths, surviving/replaced owners, APIs/callers, dependencies, and net architecture-boundary changes;
- exact file/range excerpts from pinned Git objects;
- for an unresolved rebase: current HEAD, branch, rebase state, conflict paths, available index-stage blob identities, and exact worktree snapshot hashes.

Source excerpts are read from Git objects or controller-captured worktree snapshots, never from an unverified candidate-controlled file read. Paths are normalized/contained. Line ranges are validated against the actual blob/snapshot. A stale range/file invalidates the evidence.

## 3. Applicability, draft changes, and reuse

Reuse is allowed only when relevant premises remain:

- source closure/dependencies;
- contract/keeper identity;
- runtime assumptions;
- validation environment;
- candidate tree for direct behavioral evidence;
- draft identity for conflict-repair evidence.

The controller may reuse evidence across different global candidate SHAs when the affected closure is unchanged. It invalidates only the affected scope when premises change.

An authorized implementation edit changes the draft identity. The controller records the new draft and revalidates affected first-edit/next-edit premises; it does not invalidate the entire logical assignment merely because the agent performed its own authorized first edit. An unexpected path/content change invalidates the affected assignment evidence or HOLDs.

## 4. Planning proposal and semantic feasibility

The planning model returns a typed proposal:

```json
{
  "schema_version": "1.0",
  "proposal_id": "prop_...",
  "run_id": "run_...",
  "batch_id": "bat_...",
  "scope": {
    "target_kind": "draft|candidate",
    "target_id": "draft_... or cand_...",
    "authorized_paths": ["..."],
    "contract_ids": ["..."],
    "keeper_ids": ["..."]
  },
  "impact": {
    "architecture_owners": ["..."],
    "apis": ["..."],
    "callers": ["..."],
    "conflicts": ["..."],
    "uncertainties": ["..."]
  },
  "feasibility": {
    "decision": "...",
    "consistent_with": ["evd_..."],
    "risks": ["..."],
    "check_kind": "deterministic|bounded_independent_check"
  },
  "edit_map": [
    {
      "path": "packages/core/src/example.ts",
      "range": [120, 168],
      "decision": "Adapt the caller to the new API.",
      "evidence_ids": ["evd_..."],
      "validation_ids": ["val_..."],
      "first_edit": true
    }
  ],
  "first_edit": {
    "kind": "patch",
    "path": "packages/core/src/example.ts",
    "patch_artifact_id": "art_...",
    "preconditions": ["sha256:..."]
  },
  "slice_plan": [{ "ordinal": 1, "goal": "Adapt the affected caller", "edit_map_indexes": [0, 1] }],
  "validation_plan": ["keeper_...", "negative_..."],
  "remaining_uncertainty": ["..."]
}
```

Two distinct checks:

1. **Deterministic evidence integrity and mechanical applicability** — schema, scope, path containment, source identities, line ranges, hashes, referenced APIs, first-edit preconditions, validation IDs.
2. **Material technical feasibility** — the selected architectural decision is consistent with relevant owners, APIs, callers, invariants, and dependencies. Use existing sufficient evidence, deterministic checks, or a bounded independent checking context as risk requires. Do not require a second model planning pass for trivial mechanical changes, and do not assume a structurally valid proposal is semantically valid.

Controller rejection reasons include stale source, out-of-scope path, unknown evidence/keeper, invalid first edit, unsupported action, or unresolved material contradiction.

### Sufficient preparation and conditional planning/checking

Preparation amount is proportionate to the actual task, available evidence, demonstrated model capability, and engineering risk. The mandatory guarantees are unchanged; only the cognitive assistance varies.

Path A — **minimal sufficient preparation**. For an established low-risk change with adequate evidence, assemble a concise self-contained assignment deterministically. Do not launch additional semantic planning or checking sessions without a concrete reason. This path still requires verified evidence, authorized scope, concrete edit locations, required invariants, decisive assertions, validation criteria, and a directly executable first substantive edit where technically justified.

Path B — **expanded preparation**. For an architecture-affecting change with missing material evidence, perform targeted acquisition and bounded semantic planning/checking until sufficient technical preparation exists. Do not bypass preparation because an earlier endpoint looked simple or because a model is assumed capable.

The same applicable product guarantees and independent acceptance apply in both paths. A separate model call is not required solely to assemble a prompt from already established information. A separate model planning session is not required where an adequate technical decision is already established. Repeated independent semantic checks are not required when existing applicable evidence is sufficient. Trivial mechanical work may use the deterministic path without model-based preparation. Complex work with missing material evidence may not skip preparation merely to reduce call count.

Failed preparation is distinguished from implementation overload. A concise prompt that omits a necessary invariant or negative assertion is rejected; an elaborate workflow does not receive a better capability outcome merely because it contains more checks or stages.

## 5. Assignment versions, turns, and delivery

A logical assignment has one or more immutable versions:

```json
{
  "schema_version": "1.0",
  "assignment_id": "asg_...",
  "version": 1,
  "slice_id": "slc_...",
  "target": {
    "kind": "draft|candidate",
    "id": "draft_... or cand_...",
    "repository_identity": "repo_...",
    "authorized_paths": ["..."],
    "contract_ids": ["..."],
    "keeper_ids": ["..."]
  },
  "evidence_manifest_id": "evm_...",
  "inline_evidence": [
    { "evidence_id": "evd_...", "path": "...", "range": [120, 168], "excerpt": "..." }
  ],
  "edit_map": ["..."],
  "first_edit": {
    "kind": "patch|code|deterministic_patch",
    "path": "packages/core/src/example.ts",
    "content_artifact_id": "art_...",
    "preconditions": ["sha256:..."]
  },
  "remaining_work": ["..."],
  "invariants": ["..."],
  "required_tests": ["..."],
  "validation_commands": ["..."],
  "acceptance_criteria": ["..."],
  "permitted_local_investigation": ["..."],
  "prohibited_actions": ["git", "shell", "network", "outside_scope_edit"]
}
```

Rules:

- All versions are retained. `assignment.active_version` / `slice.active_assignment_id` selects the current version. A new version supersedes; it never mutates an old version.
- A logical assignment may span multiple attributable `assignment_turn` rows: initial, validation feedback, local investigation, repair.
- The first substantive action after prerequisite checks is the prepared edit. A whitespace/comment-only or unrelated first edit is rejected.
- Only the first edit is ready-to-apply where technically justified; subsequent edits have sufficient verified evidence, exact locations, decisions, invariants, tests, and validation criteria but are not preimplemented.
- Prepared assignments remain mandatory in both implementation-focus modes, with proportionate preparation as defined above.
- The delivered prompt is **self-contained with necessary source excerpts inlined**. Attachments may supplement but must not replace material inline evidence or require renewed discovery.
- The prompt includes exact edit locations, first edit, remaining edit map, positive/negative assertions, validation criteria, and permitted investigation. A simple assignment may use a concise deterministically assembled prompt; a complex assignment may require substantially more technical evidence and bounded planning.
- A changed premise creates a new version or targeted evidence update. An authorized edit changes the draft, not the logical assignment.
- The implementation agent must complete the entire authorized slice.
- A justified local blocker does not automatically require a new slice, independent review, or coordinator session. If concrete evidence invalidates the established architectural decision, scope, or invariant, return to bounded planning; do not require the agent to apply a patch after its premises are proven false.

### Delivery policy

- **Plain prompt** is preferred for arbitrary evidence-bearing assignments. It is controller-prepared and self-contained.
- **Registered command** is used only when the trusted template is shell-free and the argument policy is authorized. A safe opaque token alone does not convey a self-contained assignment; do not claim the command can resolve it unless the trusted template actually supports that.
- If a required registered command has no safe delivery mechanism, report incompatibility/HOLD. Do not claim command delivery succeeded when a plain prompt was used.
- Automatic attachments supplement, never replace, material inline evidence.
- Actual registered-command support and its positive/negative controls remain.

## 6. Controller-mediated validation feedback

Implementation sessions are shell-denied. The controller provides test/compiler feedback:

1. Agent performs the prepared first edit.
2. Agent may request an approved validation definition by ID, or the controller runs the next planned gate at the turn boundary.
3. Controller validates the request, logical assignment/version, and exact draft/candidate identity.
4. Controller runs the approved argv itself.
5. Controller returns actual exit code and necessary diagnostic excerpts.
6. Agent continues within the same logical assignment/session with local correction and remaining edits.

The feedback turn is an `assignment_turn` continuation. It does not create a new planning session, independent review, or implementation slice. Intermediate draft validation is feedback, not final acceptance.

The transport is bounded controller continuation to the same session at an assistant-turn boundary. Do not invent an unsupported in-turn callback or general tool server. If the runtime cannot safely support continuation, HOLD the mode.

## 7. Failure classification

| Outcome | Meaning | Next action |
| --- | --- | --- |
| `preparation_failure` | Evidence/edit map/feasibility insufficient or invalid | Targeted evidence or new assignment version |
| `invalid_first_edit` | Patch/code does not apply or is non-substantive | Re-prepare |
| `architectural_invalidation` | New evidence contradicts decision/scope/invariant | Bounded planning/new version |
| `implementation_defect` | Valid assignment, model failed the work | Targeted repair/retry |
| `implementation_overload` | Valid assignment exceeds capability | Decompose slice |
| `execution_inefficiency` | Slow/repetitive behavior without overload | Improve strategy; do not shrink engineering budget |
| `review_failure` | Review missed/incorrectly rejected | Targeted review/closure |
| `local_investigation` | Concrete blocker in scope | Agent investigates and continues |
| `infrastructure_failure` | Runtime/network/validation environment | Bounded recovery; no capability attribution |
| `security_failure` | Unauthorized inference/path/command/credential exposure | Fail closed; HOLD |

A failed implementation does not automatically reduce engineering capability. Preparation quality, implementation efficiency, and review quality are separate signals.

Where supported, record execution diagnostics for the assignment/version/turn: time and tokens before the first substantive edit, repeated reads/planning without new evidence, planned-action completion, unresolved planned actions, corrective/validation-feedback rounds, accepted-slice cost, and unavailable telemetry. Do not infer unavailable metrics or classify all failure as implementation capability.

## 8. Deterministic vs model work

- Deterministic: file/range extraction, content hashes, path containment, diff/conflict inventory, index/draft snapshot hashes, test selector discovery, mechanical patches, prompt assembly from established information, validation execution, evidence applicability checks.
- Model: impact interpretation, architecture decisions, edit design, non-mechanical code/patch authoring, review findings.
- The controller extracts and inlines source excerpts; the planner does not manually reproduce large source fragments.
- The controller must not require the planning model to preimplement the entire slice.
- Material feasibility checking is separate from mechanical applicability; trivial mechanical changes do not require a second model pass.
- A separate model session is not required for deterministic mechanical changes or to assemble a prompt from already established information.

## 9. Positive and negative controls

Positive:
- valid proposal produces an assignment whose first edit applies to the exact draft/candidate state;
- deterministic mechanical change uses a patch without a model call;
- controller runs a real validation, returns a failed test, agent corrects, subsequent edit succeeds, slice accepted without shell/human intervention;
- a conflict-repair assignment binds to a draft and reaches final committed acceptance;
- inline evidence is sufficient for a fresh session;
- adequate existing evidence produces a concise deterministic assignment without an unnecessary model planning/checking call;
- insufficient material evidence triggers targeted acquisition until a justified edit map exists;
- a concrete local blocker is investigated in scope, recorded, corrected, and the logical assignment completes; architectural invalidation returns to bounded planning.

Negative:
- stale line range/source hash => rejected;
- path outside scope => rejected;
- unknown evidence/keeper => rejected;
- missing/non-substantive first edit => rejected;
- model-proposed arbitrary shell/Git/action => rejected;
- assignment from a different draft/candidate => rejected;
- evidence reused with changed premises => invalidated;
- unexpected draft change => affected evidence invalidated/HOLD;
- registered command with unsafe template/token-only assignment => rejected or plain-prompt fallback;
- attachment-only evidence requiring renewed discovery => rejected;
- short prompt omits a necessary invariant or negative assertion => rejected;
- elaborate workflow with more checks/stages treated as better capability without evidence => rejected;
- irrelevant material included or necessary source evidence altered => rejected;
- redundant discovery launched despite already sufficient applicable evidence => rejected.
