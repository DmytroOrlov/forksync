# Quickstart: Future Validation Scenarios

**Feature**: `001-autonomous-fork-maintenance`  
**Status**: Plan/design only. P01–P08 corrections applied. None of these commands has been run. They define the executable validation obligations for implementation and acceptance.

**References**: [plan.md](plan.md), [data-model.md](data-model.md), [runtime adapter](contracts/runtime-adapter.md), [state/Git/checkpoint](contracts/state-git-checkpoint.md), [evidence/assignment](contracts/evidence-assignment.md), [validation/acceptance](contracts/validation-acceptance.md), [calibration](contracts/calibration.md), [operator interface](contracts/operator-interface.md).

## 1. Preconditions

- macOS arm64.
- Python 3.15.2 available.
- Git 2.56.0 available.
- A separately installed, approved OpenCode V2 runtime. Development fixture:
  `/Users/do/git/opencode/packages/cli/dist/cli-darwin-arm64/bin/opencode`,
  version `0.0.0-dev-202612021305`,
  SHA-256 `d958945c93f76c69990710ef185fd350739e4673e6a16891249dd9438ddf13b7`.
- A configured Terra Low provider/model/reasoning variant selected unambiguously. The exact identity is discovered, not guessed.
- An explicitly authorized dedicated checkout for real migrations.
- Synthetic Git fixtures for development and destructive recovery tests.
- No provider credentials in ForkSync configuration or test environments.

Record for every scenario: command, cwd, OS/arch, Python/Git/runtime versions, runtime executable hash, source identity, exit code, raw output reference, and unexecuted lanes.

## 2. Evidence capture rules

- Preserve real exit codes; do not pipe through `tee`, `grep`, `head`, or a success-producing wrapper.
- Store stdout/stderr as content-addressed artifacts.
- Bind validation/review evidence to the exact candidate commit/tree.
- Separate observed, estimated, transferred, and unexecuted claims.
- A model PASS, checked task box, HTTP 200/204, or completed assistant turn is not acceptance.
- Use inert sentinel files for security negative tests; no destructive or credential-exfiltration payloads.

## 3. Layer A — Synthetic integration and fault injection

Layer A cannot satisfy SC-017 or SC-019.

### A1 — CLI, configuration, and preflight

```sh
python -m forksync doctor --json
python -m forksync runtime register /independent/path/opencode --profile terra-low --json
python -m forksync runtime verify --profile terra-low --json
python -m forksync init /path/to/synthetic/fork --id synthetic --json
python -m forksync plan synthetic --target refs/tags/fixture-target --json
python -m forksync status synthetic --json
```

Expected:

- FS2-foundation persistence interface is present before durable dispatch/recovery acceptance.
- `doctor` is read-only and reports runtime/config/schema/lease checks.
- runtime registration accepts an independent installation or controller copy, never a mutable candidate-build path.
- `init` registers identity without mutating the repository.
- `plan` resolves the target to an immutable pin.
- `status` never mutates state and reports the exact phase/next action.
- Invalid config/unknown key => exit 2; project declared in global config => rejected.
- Alias project path => rejected.
- Moving target after pin => not followed.

### A2 — Project identity, move, and concurrency

```sh
python -m forksync init /path/a --id project-a --json
python -m forksync init /path/b --id project-b --json
python -m forksync status project-a --json
```

Fixture steps:

1. Move the repository to a new path.
2. Re-open and verify history.
3. Create a symlink/alias to the same repository.
4. Attempt concurrent mutating runs.

Expected:

- Move preserves history after fingerprint verification.
- Alias resolves to the same repository and the second mutating lease is denied.
- No cross-project state/evidence/prompt/finding/checkpoint leakage.
- Authorized calibration transfer is estimate-only with provenance.

### A3 — Git rebase and crash recovery

Fixture: accepted fork with one conflict-free and one conflicting upstream interval.

```sh
python -m forksync run synthetic --target <pinned-target> --json
```

Fault injection points:

- before operation intent;
- after intent, before backup ref/branch update;
- during conflict resolution, with no final candidate tree;
- after draft capture, before/after an authorized conflict edit;
- after rebase, before DB update;
- after promotion intent, before checkpoint ref;
- after checkpoint ref, before DB row;
- after DB row, before accepted status;
- after validation, before review;
- old child still running after controller death/lease expiry;
- during rollback.

Expected:

- Every operation is `intended`, `started`, `completed`, `failed`, or `ambiguous`.
- Intent is persisted before backup ref/branch update.
- `HEAD == F0` is required before ordinary rebase; a clean branch on the wrong commit is rejected.
- An unresolved conflict has a draft state, not a fabricated candidate tree.
- An authorized first edit changes the draft without invalidating the whole logical assignment; unexpected change invalidates affected evidence/HOLD.
- Every dispatch attempt in `potentially_sent` is reconciled, never assumed not sent.
- No ambiguous operation is replayed.
- Checkpoint promotion reconciles ref created/DB missing and DB checkpoint/ref missing.
- Lease is not taken over while the prior owner/child is alive.
- Accepted checkpoints remain recoverable.
- Unrelated branches are not mutated.
- Dirty/unsupported topology or uncontrolled Git hooks/signing/drivers/autostash => HOLD.
- Push/force-push never occurs.

### A4 — Evidence, applicability, and assignment

Fixture: upstream API change breaks a fork-owned caller.

Expected:

- Deterministic collection gathers old/new source, conflicts, callers, owners, tests, keepers, prior findings.
- For a conflicted rebase, controller captures draft HEAD/rebase state/conflict paths/index blobs/worktree snapshot; no final candidate tree is required.
- Planning proposal contains affected contracts/keepers, edit map, first edit, validation plan, and a material feasibility statement.
- Mechanical path/hash/range checks and material technical feasibility are separately recorded; a structurally valid proposal is not assumed semantically valid.
- Exact source excerpts are extracted/inlined by the controller; Git blobs and worktree snapshots are distinguished; stale range/hash is rejected.
- The delivered prompt is self-contained with necessary inline excerpts; attachments alone do not require renewed discovery.
- First substantive implementation action is the prepared edit.
- Controller-mediated validation feedback: implementation requests/runs an approved definition, receives real exit code/diagnostics, corrects a failed test, performs the next edit, and completes the slice without arbitrary shell/human intervention.
- The validation-feedback turn stays in the same logical assignment/session; it does not create a new planning session, review, or slice.
- A concrete local compile/error blocker may be investigated within scope.
- Architectural invalidation returns to bounded planning/new assignment version.
- A mechanical/documentation-only change uses a deterministic patch without a model call.
- Whitespace/comment-only fake first edit is rejected.
- Insufficient evidence, preparation failure, invalid first edit, wrong architecture, implementation defect, overload, inefficiency, and review failure are classified separately.
- A token-only registered command is not accepted as a self-contained assignment; plain prompt is used unless the authorized template genuinely supports delivery.

### A5 — Validation, review, HOLD, and acceptance

Expected:

- 100% of applicable keepers and mandatory negative controls pass for an accepted checkpoint.
- Removed/weakened/renamed tests are rejected; aggregate green status is insufficient.
- Candidate-controlled validation command is rejected.
- Draft-target validation is feedback only; final eligibility requires the committed candidate tree.
- Fresh review is read-only and independent; `inconclusive` is not a pass.
- Critical finding opens HOLD; targeted closure reviews changed evidence only.
- Eligibility is computed before the checkpoint row exists.
- Promotion records durable intent/expected old-new refs before the checkpoint ref; ref and DB are reconciled separately.
- Existing ref alone is not acceptance; checkpoint row without ref is incomplete.
- Checkpoint advances only with exact candidate/tree, contract, runtime installation, validation, review, lease, and no open HOLD/ambiguity.
- Missing mandatory evidence is reported unproven.

### A6 — Calibration controlled replay (SC-008)

```sh
python -m forksync calibrate replay --fixtures tests/fixtures/calibration --baseline static-initial --json
```

Expected:

- Batch and slice budgets are separate.
- Accepted manageable assignment can grow the next coherent scope.
- Established overload decomposes a slice without automatically shrinking a valid batch.
- Infrastructure failure and slow first edit alone do not reduce engineering estimates.
- Measurements persist and remain associated with the actual execution profile and runtime installation, not PID/restart.
- Diagnostics record time/tokens before first edit, repeated reads/planning, planned-action completion, unresolved work, corrective rounds, and accepted-slice cost where supported; unavailable metrics are explicit.
- Controlled replay reports accepted progress, resource costs, human intervention, and non-improving cases.
- No AIMD/fixed coefficient/prediction model is required.
- An unmeasurable hard limit is reported unsupported/blocked, not advertised as effective.

## 4. Layer B — Protected OpenCode runtime execution

Layer B uses actual inference through the approved runtime. It cannot be satisfied by a simulated runtime.

### B1 — Runtime identity and CA

```sh
python -m forksync runtime register /independent/path/opencode --profile terra-low --json
python -m forksync runtime verify --profile terra-low --json
python -m forksync doctor --runtime terra-low --json
```

Expected:

- installation is independent or a controller-managed pinned copy outside maintained repositories; the development fixture path inside the OpenCode repo is rejected for protected work;
- executable SHA-256/version/owner and dependency closure match;
- `/api/info` PID/version/`tlsCaMode=bundled` match;
- loopback bind is `127.0.0.1`;
- missing/invalid/non-bundled attestation => exit 6/fail closed;
- process ownership mismatch => exit 6;
- candidate rebuild/replacement is rejected; unchanged restart preserves installation/profile identity; unauthorized replacement requires re-registration/new trust evidence;
- a new PID/socket alone does not prove readiness or non-execution.

`/api/info` is process-local evidence; it is not represented as proof of the actual provider inference route.

### B2 — Configuration isolation

Fixture: candidate contains sentinel `opencode.json`, `.opencode/command/*.md`, plugin, agent, skill, instruction, and `.agents`/`.claude` definitions. The runtime home contains sentinel global `.agents`/`.claude`; system/MDM sentinels are staged where the platform permits. Environment includes hostile proxy/TLS/CA/`OPENCODE_*`/`NODE_OPTIONS`/`BUN_OPTIONS` values.

Expected:

- trusted config manifest hash and full source inventory verified;
- isolated runtime home excludes global `.agents`/`.claude`;
- project/ancestor config disabled;
- sentinel commands/models/plugins/agents/skills/instructions/MCP are not loaded;
- unauthorized system/MDM config => fail closed;
- changing `HOME`/`XDG_CONFIG_HOME` alone is not accepted as isolation proof;
- host proxy/TLS/CA/runtime injection overrides are blocked or fail closed;
- config manifest/registry change through dispatch => re-authorize or fail closed;
- user global config is not silently modified;
- provider authentication remains available without logging/copying credentials into config/evidence.

### B3 — Readiness and command registration

Expected:

- process/plugin/model/command readiness distinguished;
- command listing before plugin readiness does not prove readiness;
- required command inventory discovered dynamically;
- command registration source/callback/plugin identity authorized; unexpected/dynamic replacement fails closed;
- registration/config manifest stable through dispatch; watched-source change re-authorizes or fails closed;
- missing `speckit.implement` is not treated as a runtime defect;
- a project without Spec Kit uses trusted plain prompts.

### B4 — Registered command expansion and shell sentinel

Positive:

- an authorized shell-free command expands arguments and produces the expected prompt;
- registered command and slash-prefixed plain prompt produce distinguishable outcomes;
- a command with a genuinely supported delivery mechanism carries the assignment; otherwise plain prompt is used.

Negative:

- an inert argument-originated shell expression cannot create a sentinel file;
- an unsafe template/argument is rejected before dispatch or routed to plain prompt;
- a token-only argument is not claimed to carry a self-contained assignment;
- a required command with no safe delivery => incompatible/HOLD;
- no approximate command interpreter is used;
- no post-dispatch side effect is treated as prevention.

### B5 — Implementation-focus isolation

Expected:

- enabled implementation agent receives focus instructions;
- disabled implementation profile does not;
- planning/evidence/review never receive focus instructions;
- global `.agents`/`.claude`, project/plugin, and command-template agent overrides are accounted for and authorized;
- test hook marker proves actual application or isolation;
- runtime that cannot distinguish profiles => concrete incompatibility/HOLD.

### B6 — Actual Terra Low inference

```sh
python -m forksync run synthetic --target <pinned-target> --runtime terra-low --json
```

Expected:

- actual inference through the approved runtime;
- actual provider/model/variant/agent identity verified after execution;
- no silent substitution or fallback;
- complete workflow with the same configured model across all model-based roles;
- no stronger coordinator required;
- synthetic/ simulated runtime does not satisfy SC-017.

### B7 — Dispatch ambiguity and restart

Faults:

- drop connection before/after command dispatch;
- restart controller while session is running;
- restart runtime;
- command HTTP 204 without terminal evidence;
- session exists but outcome unknown.

Expected:

- durable `dispatch_attempt` with `prepared`/`potentially_sent`/`terminal_observed` phases;
- `potentially_sent` persisted before the external boundary; after a crash, intent alone is not proof of non-send;
- ambiguous outcome observed/reconciled;
- no blind resend;
- no checkpoint promotion on unknown execution;
- terminal evidence from session/messages/export;
- planning/review dispatches do not require an implementation assignment;
- exactly-once is not claimed.

## 5. Layer C — Historical OpenCode replay (SC-019)

Layer C is mandatory for historical acceptance. It is not satisfied by Layer A or B.

### C0 — Prerequisites

1. Treat TLS trust/managed admission as the **preferred candidate architecture-transition family**, not an established bounded interval. Feature 016 S2 is an implementation-slice label, not a verified commit range.
2. Use read-only Git evidence to select a reproducible reachable consecutive upstream interval.
3. Freeze the exact accepted starting upstream/fork pair. Candidate pins are base `7828491cc9...` and fork tip `75eac78b27...`, but neither is accepted until verified and independently checkpointed.
4. Freeze the exact benchmark endpoint, separate from the extended target `9e65f320a0...`. The extended target is not automatically the bounded replay endpoint.
5. Activate the complete approved contract applicable to the starting fork, or explicitly approve a smaller derivative contract bound to a reproducible fork fixture and operator approval. Do not silently narrow the full contract.
6. Freeze all applicable keepers, including other fork features affected by the actual interval. TLS/admission is a candidate family, not the whole acceptance set.
7. Freeze revision-appropriate executable validation definitions. Do not assume final feature 016 test commands exist or mean the same at the historical checkpoint.
8. Record evidence-reuse applicability and every remaining unproven obligation.

Illustrative TLS/admission commands from the final feature 016 state (not executed; they may not exist or have identical meaning at the frozen checkpoint):

```sh
(cd packages/cli && bun run test \
  test/tls-ca-mode.test.ts \
  test/tls-ca-mode.integration.test.ts \
  test/tls-ca-mode.network-gates.test.ts \
  test/server-connection.test.ts \
  test/standalone.test.ts \
  test/service-lifecycle.test.ts)
(cd packages/server && bun run ../core/script/test.ts test/process.test.ts)
(cd packages/client && bun test --timeout 5000 \
  test/service-decision.test.ts \
  test/service-reconnect.test.ts)
(cd packages/sdk && bun run ../core/script/test.ts --timeout=5000 test/tls-ca-attestation.test.ts)
```

These are candidate evidence, not a frozen keeper set. The benchmark contract must map each semantic assertion to a revision-appropriate executable definition.

If any prerequisite is unavailable, stop with HOLD. Do not substitute a synthetic PASS.

### C1 — Imported contract and starting checkpoint

Expected:

- complete applicable contract version/hash approved and recorded;
- all applicable keepers and seams imported with exact source identities;
- starting checkpoint independently accepted with keeper evidence;
- no fabricated accepted checkpoint from a Git hash;
- no claim that the entire fork or the current unfinished OpenCode migration is accepted.

### C2 — Historical replay

```sh
python -m forksync run opencode --target <frozen-benchmark-endpoint> --runtime terra-low --json
```

Expected:

- actual registered/plain-prompt execution through the protected runtime;
- the frozen reachable consecutive interval, not the extended target by default;
- actual product-contract and all applicable keeper preservation, not TLS-only coverage;
- independent acceptance of the advanced checkpoint;
- measured human intervention;
- no documentation-only interval, migration plan, agent invocation, unaccepted candidate, or unsuccessful-attempt report counted as success.

### C3 — Independent acceptance and reporting

Expected:

- exact candidate/tree, contract, runtime installation, validation, review, and all applicable keepers bound;
- 100% of applicable keepers and negative controls pass;
- evidence bundles reproducible; unaffected evidence reuse demonstrated;
- human interventions classified and counted;
- accepted upstream progress/architecture transitions reported;
- unsuccessful/non-improving attempts reported, not hidden;
- full-range or full-fork acceptance claim absent unless evidence establishes it.

### C4 — HOLD conditions

SC-019 remains HOLD if:

- the full or explicitly approved derivative contract is not activated;
- the complete applicable keeper set is not established;
- the starting checkpoint cannot be independently accepted;
- the exact reachable interval, start pair, or benchmark endpoint cannot be frozen;
- final-state test commands are assumed rather than revision-appropriate;
- the protected runtime or Terra Low inference is unavailable;
- required historical fixtures are missing;
- the run produces no accepted advancement;
- only a plan/invocation/unaccepted candidate exists.

HOLD is a valid outcome. Synthetic PASS, the extended target by default, TLS-only acceptance, and a fabricated interval are not.

## 6. Acceptance-layer matrix

| Evidence | Layer A synthetic | Layer B protected runtime | Layer C historical |
| --- | --- | --- | --- |
| SC-001 synthetic checkpoint | Yes | No | No |
| SC-005 dispatch recovery | Yes | Yes | Yes |
| SC-006 Git recovery | Yes | No | Yes (real topology) |
| SC-007 security controls | Negative controls | Actual runtime controls | Actual runtime + historical |
| SC-008 calibration replay | Yes | Optional actual measurements | Actual benchmark measurements |
| SC-009 multi-project | Yes | No | No |
| SC-011 prepared first edit | Yes | Yes | Yes |
| SC-012 focus isolation | Yes | Yes | Yes |
| SC-014 command expansion | Yes | Yes | Yes |
| SC-017 actual Terra Low workflow | No | Yes | Yes |
| SC-019 historical advancement | No | No | Yes |
| SC-020 complete CLI/tests | Yes | Yes | Yes |

## 7. Claims that remain unproven until run

- No independent runtime registration/closure verification or protected launch/attestation/inference.
- No global `.agents`/`.claude`, system/MDM, project/ancestor, plugin/dynamic command, instruction, skill, MCP, or environment sentinel.
- No callback-stability, config-stability, command expansion/shell sentinel, or focus isolation.
- No session permission enforcement or controller-mediated validation feedback.
- No `dispatch_attempt` `potentially_sent`/terminal observation/ambiguous recovery.
- No draft/conflict capture, conflict-repair assignment, rebase continuation, or draft-to-candidate transition.
- No Git rebase, checkpoint eligibility/intent/ref/DB promotion, rollback, child-process lease, or crash recovery.
- No synthetic end-to-end.
- No keeper preservation/review/HOLD closure.
- No calibration replay/diagnostics classification.
- No historical complete contract activation, reachable interval freeze, full applicable keeper set, or accepted advance.
- No multi-project/move/alias/lock.
- No cost/token/human-intervention measurements.
- No CLI/schema/migrations.

Every item above is an implementation or acceptance obligation, not an inferred success.
