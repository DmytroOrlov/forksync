# Contract: Evidence Records and Simple Implementation Assignments

**Status**: Design only. No V0 assignment or evidence module is implemented.
**Owner**: `forksync/evidence/*`, `forksync/assignment/*`
**Covers**: FR-V0-050–FR-V0-057, FR-V0-060; SC-V0-002–SC-V0-003, SC-V0-011; CL07.

## 1. Evidence Identity

Evidence is immutable. Git-object sources and controller-captured worktree snapshots remain
distinct.

```json
{
  "schema_version": "1.0",
  "evidence_id": "evd_...",
  "project_id": "prj_...",
  "run_id": "run_...",
  "kind": "source_excerpt",
  "source_kind": "git_blob | git_diff | git_tree | worktree_snapshot | draft_state | validation_output | runtime_observation",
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
    "deleted_paths": [],
    "symbols": ["Example.run"],
    "contracts": ["contract_..."],
    "keepers": ["keeper_..."],
    "runtime": "runtime_...",
    "profile": "exec_...",
    "validation_env": "env_..."
  },
  "limitations": ["source-visible only; not runtime-tested"],
  "status": "observed",
  "created_at": 0
}
```

Rules:

- `source_kind` distinguishes Git blobs from worktree snapshots/drafts.
- Model proposals are estimates/hypotheses, never `observed` evidence.
- `content_hash`/`artifact_id` must match stored bytes.
- `status` is `observed`, `estimated`, or `unexecuted`.
- Applicability is a conservative declared closure, not universal dependency tracking.
- Deleted paths remain in applicability and keeper checks.
- Unknown applicability triggers targeted rerun or HOLD, not an elaborate proof claim.

## 2. Deterministic Collection and Draft Capture

The controller collects without model authority:

- repository identity, target pin, accepted checkpoint pair;
- old upstream, accepted fork, selected upstream endpoint;
- `git diff --name-status`, renames, deletions, conflicts;
- changed paths/symbols, callers, architecture owners;
- contract/keeper IDs and validation definitions;
- prior findings, HOLD records, failed attempts;
- for target-first selection: cheap deterministic evidence about pinned ancestry, meaningful
  reachable endpoints, changed paths, surviving/replaced owners, APIs/callers, dependencies,
  deleted files, and net architecture-boundary changes;
- exact file/range excerpts from pinned Git objects;
- for an unresolved rebase: current HEAD, branch, rebase state, conflict paths, available
  index-stage blob identities, and exact worktree snapshot hashes.

Source excerpts are read from Git objects or controller-captured worktree snapshots, never from
an unverified candidate-controlled file read. Paths are normalized/contained. Line ranges are
validated against the actual blob/snapshot. A stale range/file invalidates the evidence.

## 3. Applicability and Reuse

Reuse is allowed only when relevant premises remain:

- source closure/dependencies, including deleted paths;
- contract/keeper identity;
- execution-profile/runtime assumptions;
- validation environment;
- candidate tree for direct behavioral evidence;
- draft identity for conflict-repair evidence.

The controller may reuse evidence across different global candidate SHAs when the affected
closure is unchanged. It invalidates only the affected scope when premises change. If
applicability is uncertain, rerun the affected validation.

An authorized implementation edit changes the draft identity. The controller records the new
draft and revalidates affected premises; it does not invalidate the entire logical assignment
merely because the agent edited an authorized path. An unexpected path/content change invalidates
the affected assignment evidence or HOLDs.

## 4. Optional Planning

Additional planning is not a mandatory stage. It MAY be used when a concrete reason exists:

- material uncertainty about upstream architecture or a fork seam;
- several interacting owners/APIs where a direct edit is not obvious;
- a security boundary or keeper whose preservation is unclear;
- observed model limitations on the authorized scope.

When used, planning returns a bounded technical decision, affected owners/APIs/keepers,
constraints, and unresolved questions. The controller does not require:

- a generalized proposal schema;
- a complete edit map for every change;
- an independent feasibility layer for every change;
- a ready-to-apply first edit;
- a separate model call solely to assemble a prompt from established information.

A structurally valid proposal is still not semantic acceptance. Validation and review remain
mandatory.

## 5. Simple Assignment

A deterministic assignment contains:

```json
{
  "schema_version": "1.0",
  "assignment_id": "asg_...",
  "run_id": "run_...",
  "batch_id": "bat_...",
  "revision": 1,
  "target": {
    "kind": "draft|candidate|repository",
    "id": "draft_... or cand_... or repo_...",
    "repository_identity": "repo_...",
    "repository_sha": "F0 or candidate HEAD",
    "checkout": "/authorized/checkout",
    "branch": "forksync/integration",
    "authorized_paths": ["..."],
    "contract_ids": ["..."],
    "keeper_ids": ["..."]
  },
  "change_summary": ["..."],
  "conflicts": ["..."],
  "restrictions": ["no_git", "no_shell", "no_network", "outside_scope_edit"],
  "validation_definition_ids": ["val_..."],
  "acceptance_requirements": ["..."],
  "permitted_local_investigation": ["relevant source read", "bounded in-scope correction"]
}
```

Rules:

- The assignment gives the agent enough information and access to perform the authorized work
  without hidden conversations or assumptions.
- The implementation agent MAY inspect relevant source and choose the engineering solution inside
  the scope.
- Only the authorized scope may be edited. Git, shell, network, and acceptance changes remain
  prohibited unless the role contract explicitly allows them.
- The actual prompt is stored as an artifact and referenced from the assignment revision and
  dispatch attempt.
- A materially changed premise creates a new immutable revision. Old revisions are retained.
- The implementation agent must complete the entire authorized scope; a completed assistant turn
  is not completion.
- A justified local blocker may be investigated and resolved in scope. If evidence invalidates
  the architecture, scope, product invariant, or security guarantee, return to a new revision or
  HOLD; do not apply a decision whose premises are false.

## 6. Delivery

- **Ordinary prompt** is the V0 delivery mechanism. It is controller-prepared and self-contained
  enough for the authorized work.
- **Registered command** delivery is unsupported in V0. A required registered command is
  reported unsupported/HOLD; do not approximate it with a slash-prefixed prompt.
- Attachments may supplement but must not replace material evidence or require renewed broad
  discovery.
- A slash-prefixed text remains an ordinary prompt.

## 7. Execution, Feedback, and Repair

Implementation sessions are shell/Git-denied. The controller provides validation feedback:

1. Agent performs authorized work.
2. The controller runs the next approved validation at the turn boundary or on a bounded
   request.
3. The controller validates the request, assignment/revision, and exact draft/candidate identity.
4. The controller runs the approved argv itself and records the exit code/raw output.
5. The controller returns actual exit status and necessary diagnostic excerpts to the same
   logical assignment/session.
6. The agent continues with local correction and remaining work.

A feedback or repair turn stays within the same logical assignment and does not create a new
slice, planning session, or independent review. Intermediate draft validation is feedback, not
final acceptance. If the runtime cannot safely support continuation, HOLD the mode; do not invent
an unsupported in-turn callback or tool server.

## 8. Failure Classification

| Outcome | Meaning | Next action |
| --- | --- | --- |
| `preparation_failure` | Evidence/scope insufficient or invalid | Targeted evidence or new revision |
| `architectural_invalidation` | New evidence contradicts decision/scope/invariant | Bounded planning/new revision |
| `implementation_defect` | Valid assignment, model failed the work | Targeted repair/retry |
| `implementation_overload` | Valid assignment exceeds assignment limit | Decompose the assignment |
| `execution_inefficiency` | Slow/repetitive behavior without overload | Improve strategy; do not shrink the engineering estimate |
| `review_failure` | Review missed/incorrectly rejected | Targeted review/closure |
| `local_investigation` | Concrete blocker in scope | Agent investigates and continues |
| `infrastructure_failure` | Runtime/network/validation environment | Bounded recovery; no capability attribution |
| `security_failure` | Unauthorized inference/path/command/credential exposure | Fail closed; HOLD |

A failed implementation does not automatically reduce engineering capability. Preparation
quality, implementation efficiency, and review quality are separate signals. Basic outcomes record
only supported observations; unavailable telemetry remains null.

## 9. Deterministic vs Model Work

- Deterministic: file/range extraction, content hashes, path containment, diff/conflict inventory,
  index/draft snapshot hashes, test selector discovery, prompt assembly from established
  information, validation execution, applicability checks, mechanical edits where a deterministic
  operation is clearly sufficient.
- Model: impact interpretation, architecture decisions, edit design, non-mechanical code
  authoring, review findings.
- The controller extracts/inlines necessary source; the implementation agent is not required to
  reconstruct hidden context.
- Material feasibility is established by evidence, validation, and review. A separate feasibility
  layer is not mandatory.
- A separate model session is not required for a deterministic mechanical change or to assemble a
  prompt from already established information.

## 10. Positive and Negative Controls

Positive:

- valid evidence produces an assignment whose scope/target applies to the exact draft/candidate;
- adequate existing evidence produces a concise deterministic assignment without an unnecessary
  planning/checking call;
- insufficient material evidence triggers targeted acquisition or a new revision;
- a concrete local blocker is investigated in scope, recorded, corrected, and the logical
  assignment completes;
- a deterministic mechanical change uses a direct deterministic operation;
- a conflict-repair assignment binds to a draft and reaches committed acceptance;
- controller validation feedback corrects a failed test without arbitrary shell or human
  intervention.

Negative:

- stale line range/source hash => rejected;
- path outside scope => rejected;
- unknown evidence/keeper => rejected;
- model-proposed arbitrary shell/Git/action => rejected;
- assignment from a different draft/candidate => rejected;
- evidence reused with changed premises => invalidated;
- deleted file omitted from applicability => rejected;
- unexpected draft change => affected evidence invalidated/HOLD;
- registered command with unsafe/unsupported delivery => unsupported or HOLD, not approximated;
- attachment-only evidence requiring renewed discovery => rejected;
- a short assignment omits a necessary invariant/keeper/validation => rejected;
- a model completion claim with incomplete scope => not accepted.
