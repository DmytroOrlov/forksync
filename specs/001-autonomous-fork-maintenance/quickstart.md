# Quickstart: V0 Validation Scenarios

**Feature**: `001-autonomous-fork-maintenance`
**Status**: Documentation only. None of these commands has been run by this revision. They define
the executable validation obligations for V02–V07.

**References**: [spec.md](spec.md), [plan.md](plan.md), [data-model.md](data-model.md),
[runtime adapter](contracts/runtime-adapter.md),
[state/Git/checkpoint](contracts/state-git-checkpoint.md),
[evidence/assignment](contracts/evidence-assignment.md),
[validation/acceptance](contracts/validation-acceptance.md),
[outcomes](contracts/calibration.md), [operator interface](contracts/operator-interface.md).

## 1. Preconditions

- macOS arm64.
- Python 3.15.x available.
- Git available.
- An approved OpenCode V2 runtime outside maintained repositories. S01 development fixture:
  `/Users/do/.local/state/forksync/s01-runtime/installations/pinned/bin/opencode`,
  version `0.0.0-dev-202612022312`,
  SHA-256 `78eaa3c0f41a2abbe11614b3787cbaacdc099670fe9dd7c9f2a8fc5afc57ea58`.
- An explicitly selected compatible execution profile. Current local development fixture:
  provider `splashNext`, package `aisdk:@ai-sdk/openai-compatible`, base URL
  `http://127.0.0.1:8002/v1`, registration model `qwen38-next-256k`, provider model
  `ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M`, variant `xhigh`. The agent is
  operator-selected. This is not a product default.
- Explicit authorization for the local loopback route. Local success does not establish remote
  HTTPS provider-route trust. Remote routes are unsupported in V0.
- An explicitly authorized dedicated checkout for real maintenance. For historical validation,
  a separate authorized dedicated historical checkout. Do not create worktrees automatically.
- Synthetic Git fixtures for development and destructive recovery tests.
- No provider credentials in ForkSync configuration, prompts, evidence, or test environments.

Record for every scenario: command, cwd, OS/arch, Python/Git/runtime versions, runtime executable
hash, selected profile, source identity, exit code, raw output artifact, and unexecuted lanes.

## 2. Evidence Rules

- Preserve real exit codes; do not pipe through `tee`, `grep`, `head`, or a success-producing
  wrapper.
- Store stdout/stderr as content-addressed artifacts.
- Bind validation/review evidence to the exact candidate commit/tree.
- Separate observed, estimated, and unexecuted claims.
- A model PASS, checked task, HTTP 200/204, `tlsCaMode=bundled` alone, or completed assistant turn
  is not acceptance.
- Use inert sentinel files for security negative tests; no destructive or credential-exfiltration
  payloads.
- Real protected inference and historical observations must be recorded as observed evidence. A
  simulated transport cannot satisfy them.

## 3. Layer A — Synthetic Integration and Fault Injection

Layer A cannot satisfy the real-protected-runtime or historical portions of SC-V0-010/SC-V0-012.

### A1 — CLI, configuration, and preflight

```sh
python -m forksync doctor --json
python -m forksync init /path/to/synthetic/fork --id synthetic --config project.toml --json
python -m forksync plan synthetic --target refs/tags/fixture-target --json
python -m forksync status synthetic --json
```

Expected:

- `doctor` is read-only and reports schema, profile, runtime, target, lease, and unsupported-mode
  checks.
- `init` registers identity/repository fingerprint only; it does not fabricate a checkpoint or
  mutate the repository.
- `plan` resolves the target to an immutable pin.
- `status` does not mutate and reports the exact phase/next action.
- Invalid config/unknown key => exit 2; project declared in global config => rejected.
- Alias project path => rejected.
- Moving target after pin => not followed.
- Missing/ambiguous selected profile => fail closed, not a named fallback.

### A2 — Project identity, isolation, and concurrency

```sh
python -m forksync init /path/a --id project-a --json
python -m forksync init /path/b --id project-b --json
python -m forksync status project-a --json
```

Fixture steps:

1. Create a symlink/alias to the same repository.
2. Attempt concurrent mutating runs.
3. Run both projects with different contracts/validations/profiles.

Expected:

- Alias resolves to the same repository and the second mutating lease is denied.
- No cross-project prompt, evidence, credential, finding, or checkpoint leakage.
- Different approved project settings do not leak or silently substitute.
- `status` is actionable without database inspection.

### A3 — Target-first selection fixtures

Fixture histories (combined where meaningful):

1. A0 → working A1 → A2, where A1 is superseded and direct A0→A2 adaptation is manageable.
2. Difficult intermediate revision followed by a coherent later endpoint.
3. Large interval with several manageable internal assignments.
4. Materially unmanageable interval with an earlier coherent fallback.
5. Any shortcut that would drop a keeper or security requirement.

Expected:

- Direct adaptation to A2 is selected; unnecessary A1 adaptation is avoided.
- Complete upstream ancestry through the selected endpoint is retained through genuine rebase.
- The large interval is retained when internal assignments make it manageable.
- The unmanageable interval falls back or decomposes only with interval-level evidence.
- No keeper/security requirement is sacrificed.
- No per-commit model call, fixed commit-count batch, or monotonic-complexity assumption.

### A4 — Git rebase, draft, and crash recovery

Fixture: accepted fork with one conflict-free and one conflicting upstream interval.

Fault points: before intent; after intent before backup ref; during conflict; after draft capture;
after rebase before DB update; after promotion intent before checkpoint ref; after ref before DB
row; after DB row before accepted; old child after controller death/lease expiry; during rollback.

Expected:

- Intent and expected old/new identities are persisted before mutation.
- `HEAD == F0` is required before ordinary rebase.
- A conflict has a draft, not a fabricated candidate tree.
- The controller stages/continues/commits; the agent never mutates Git.
- Ref-created/DB-missing and DB-checkpoint/ref-missing reconcile correctly.
- No ambiguous operation is replayed; accepted checkpoints remain recoverable.
- Unrelated branches are untouched; no publication, push, force-push, or worktree creation.
- Dirty/unsupported topology or uncontrolled hooks/signing/drivers/autostash => HOLD.

### A5 — Simple assignment, adaptation, validation, review, acceptance

Fixture: an upstream API change breaks a fork-owned caller; a second fixture weakens a keeper.

Expected:

- Contract/keeper import preserves exact source identity; a draft/unapproved contract is not
  acceptance authority.
- Deterministic evidence includes changed/deleted paths, conflicts, callers, owners, tests,
  keepers, prior findings, and draft/candidate identity.
- The assignment contains exact target identity, scope, changes/conflicts, keepers,
  restrictions, validation commands, and acceptance requirements.
- The implementation agent may inspect source and choose the solution; no mandatory separate
  planning session, complete edit map, feasibility layer, or prepared first edit.
- A materially changed premise creates a new immutable assignment revision.
- Controller validation executes exact approved argv/cwd, preserves real exit codes/raw output,
  rejects candidate-controlled commands, and detects a weakened/deleted/relocated keeper.
- Deleted files remain in applicability; uncertain applicability reruns validation.
- Validation-definition changes require operator authority and independent assertion-preserving
  approval.
- Fresh read-only review finds a concrete issue; bounded repair closes it without a full review
  repeat.
- A completed assistant turn with incomplete scope does not advance a checkpoint.
- Real initial acceptance uses `acceptance_kind=initial`, no base/parent, and exact U0/F0/tree,
  contract/keepers, validation/review, profile, and promotion identity. Ordinary migration
  requires an accepted base.
- No operational rebase occurs before initial acceptance.

### A6 — One loop, outcomes, CLI, and HOLD

Expected:

- The loop is authorize/onboard → pin → select → rebase → adapt → validate → review →
  repair/accept → repeat/HOLD.
- Unknown transitions fail closed; repeated findings/lack of progress terminate.
- Basic outcomes record profile, interval/assignment, accepted progress, duration, available
  tokens/cost, repairs, human interventions, and failure category; unavailable values are null.
- A valid batch is not shrunk merely because one assignment is oversized.
- Infrastructure failure, invalid preparation, or slow first edit alone does not reduce the
  engineering estimate.
- Hard limits that cannot be measured/enforced are reported unsupported, not advertised.
- `status` identifies the exact stage, unresolved obligation, initial-acceptance state, and next
  permitted action.
- Unsupported governance automation yields actionable unsupported/HOLD, not silent skipping.

## 4. Layer B — Real Protected Runtime

Layer B requires actual inference through the approved runtime and the selected profile. It cannot
be satisfied by a simulated runtime.

### B1 — Trusted startup and configuration isolation (V02)

Fixture: candidate contains sentinel `opencode.json`, `.opencode/command/*.md`, plugin, agent,
skill, instruction, and `.agents`/`.claude` definitions. The runtime home contains sentinel global
`.agents`/`.claude`; system/MDM sentinels are staged where the platform permits. Environment
includes hostile proxy/TLS/CA/`OPENCODE_*`/runtime-injection values.

Expected:

- trusted config manifest/source inventory verified;
- isolated runtime home excludes global `.agents`/`.claude`;
- project/ancestor config disabled;
- sentinel commands/models/plugins/agents/skills/instructions/MCP are not loaded;
- unauthorized system/MDM config => fail closed;
- changing `HOME`/`XDG_CONFIG_HOME` alone is not accepted as isolation proof;
- host proxy/TLS/CA/runtime injection overrides are blocked or fail closed;
- config changes through dispatch re-authorize or fail closed;
- provider authentication remains available without logging/copying credentials.

### B2 — Pre-dispatch authorization and unsupported mechanisms (V02)

Expected:

- ordinary prompt role/profile/agent/model/variant/scope/permissions authorized before dispatch;
- candidate/project attempts to change runtime, provider, model, variant, agent, permissions, or
  acceptance policy are rejected before dispatch;
- registered command execution, command argument expansion, command/agent/model overrides,
  callbacks, plugins, and focus hooks are denied or reported unsupported;
- a slash-prefixed ordinary prompt is delivered as an ordinary prompt;
- unauthorized profile/model/variant/agent => fail closed;
- no matching-name or post-execution-only control is treated as pre-dispatch authorization.

### B3 — First real inference and attribution (V02)

```sh
python -m forksync run synthetic --target <pinned-target> --json
```

Expected:

- this is the first actual authorized ordinary-prompt inference through the selected profile;
- controlled trusted startup and pre-dispatch authorization are verified before it;
- actual provider/model/variant/agent is verified after execution;
- no silent substitution or fallback; no stronger coordinator required;
- a synthetic/simulated runtime does not satisfy the real-inference observation;
- a public HTTPS connectivity check, mocked attestation, or `tlsCaMode=bundled` alone is not
  provider-route proof;
- one real inference is recorded with exact identity and terminal attribution.

### B4 — Dispatch ambiguity and restart (V02)

Faults: drop connection before/after prompt dispatch; restart controller while the session is
running; restart runtime; session exists but outcome unknown; earlier turn present.

Expected:

- durable `dispatch_attempt` phase and `execution_outcome` recorded separately;
- session creation recorded/reconciled as a distinct operation; caller-supplied ID is
  correlation only; idempotency not assumed;
- `potentially_sent` persisted before the boundary;
- an earlier turn cannot satisfy a later request;
- an ambiguous attempt remains recoverable and does not become failed merely because evidence is
  pending;
- no blind resend; no checkpoint promotion on unknown execution;
- terminal evidence comes from current-turn session/messages/export;
- exactly-once is not claimed.

## 5. Layer C — Real Historical OpenCode Demonstration (SC-V0-012)

Layer C is mandatory for final V0 acceptance. It is not satisfied by Layer A or B.

### C1 — Prerequisites and freeze

1. Select a reproducible reachable consecutive upstream interval from verified Git evidence.
2. Freeze the actually accepted starting upstream/fork pair.
3. Freeze a bounded benchmark endpoint separate from the extended target.
4. Activate the complete approved contract/keepers applicable to the starting fork, or an
   explicitly approved derivative contract bound to a reproducible fork fixture. Do not silently
   narrow the full contract.
5. Freeze revision-appropriate executable validation definitions. Do not assume final feature 016
   commands exist or mean the same at the historical checkpoint.
6. Record evidence-reuse applicability and remaining unproven obligations.
7. Verify an explicitly authorized dedicated historical migration checkout. Read-only discovery
   may read the active development checkout but never authorizes destructive replay on it. Do not
   automatically create worktrees.

If any prerequisite is unavailable, stop with HOLD. Do not substitute a synthetic result.

### C2 — Ordinary maintenance run

```sh
python -m forksync run opencode --target <frozen-benchmark-endpoint> --profile <selected> --json
```

Expected:

- actual ordinary-prompt execution through the protected runtime on the verified authorized
  dedicated checkout;
- the frozen reachable interval, not the extended target by default;
- genuine rebase and complete applicable upstream ancestry;
- actual product-contract and all applicable keeper preservation, not TLS-only coverage;
- controller validation, fresh independent review, bounded repair, and independent acceptance;
- measured human intervention;
- no documentation-only interval, migration plan, agent invocation, unaccepted candidate, or
  unsuccessful-attempt report counted as success;
- no destructive mutation of the active development checkout and no automatic worktree creation;
- no separate replay engine.

### C3 — Acceptance and reporting

Expected:

- exact candidate/tree, contract, execution profile, validation, review, and all applicable
  keepers bound;
- 100% of applicable keepers and negative controls pass;
- evidence bundles reproducible; unaffected evidence reuse demonstrated;
- human interventions classified and counted;
- accepted upstream progress/architecture transitions reported;
- unsuccessful/non-improving attempts reported, not hidden;
- full-range or full-fork acceptance claim absent unless evidence establishes it;
- final V0 PASS withheld if SC-V0-012 remains HOLD.

## 6. Acceptance-Layer Matrix

| Evidence | Layer A synthetic | Layer B real runtime | Layer C historical |
| --- | --- | --- | --- |
| SC-V0-001 autonomous advance | Yes | Yes (complete workflow) | Yes |
| SC-V0-002 keeper preservation | Yes | Yes | Yes |
| SC-V0-003 exact attribution | Yes | Yes | Yes |
| SC-V0-004 dispatch/Git recovery | Yes | Yes | Yes |
| SC-V0-005–SC-V0-009 target-first | Yes | Yes | Actual interval |
| SC-V0-010 supported-path security/real inference | Negative controls | Yes | Yes |
| SC-V0-011 status/isolation | Yes | No | No |
| SC-V0-012 historical advance | No | No | Yes |
| SC-V0-013 CLI/docs/evidence | Yes | Yes | Yes |

## 7. Claims Remaining Unproven Until Run

- No V02 protected launch, configuration isolation, pre-dispatch authorization, real inference,
  current-turn attribution, identity verification, or ambiguous-dispatch recovery.
- No V03 project identity, target pin, lease, rebase, draft, controller commit, promotion,
  rollback, or target-first fixture behavior.
- No V04 contract/keeper import, simple assignment, controller validation, keeper preservation,
  fresh review, repair, or real initial/ordinary checkpoint acceptance.
- No V05 autonomous loop, outcome record, simple adjustment, CLI status, or multi-project
  isolation.
- No V06 historical interval, contract/keeper activation, authorized checkout, or independently
  accepted historical advance.
- No V07 operator documentation validation, final acceptance matrix, or final V0 decision.
- No deferred mechanism is implemented, accepted, or waived.

Every item above is an implementation or acceptance obligation, not an inferred success.
