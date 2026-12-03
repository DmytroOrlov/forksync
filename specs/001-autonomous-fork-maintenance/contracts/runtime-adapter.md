# Contract: OpenCode Runtime, Ordinary Prompt Delivery, and Authorization

**Status**: Design only. S01 non-inference compatibility is accepted; protected inference is not
proven. V0 does not use registered commands, callbacks, plugins, focus hooks, or command
overrides.
**Owner**: `forksync/runtime/*`
**Covers**: FR-V0-020–FR-V0-030, FR-V0-040; SC-V0-010; CL04, CL07.

## 1. Runtime Registration and Identity

The controller owns two distinct identities:

- **Runtime installation identity** (`runtime_id`): installation source, path, realpath,
  executable SHA-256, version, dependency-closure hash, owner UID, registration status, and
  config manifest hash. Stable across process restart.
- **Process observation identity**: launch PID, process start, executable realpath, bound
  address, `/api/info` PID/version/`tlsCaMode`, and observation time. Launch evidence only.

Registration:

1. Accept an already independent approved runtime installation or a controller-managed pinned
   copy under ForkSync state, outside every maintained repository.
2. Never authorize a launch from a mutable candidate-build path, including a path inside a
   maintained repository.
3. Verify executable hash, version, owner, and necessary dependency closure.
4. Record installation identity and provenance. A changed executable/closure requires explicit
   re-registration and new trust evidence.
5. Reverify installation and process identity before protected execution.
6. Distinguish an approved restart (same installation) from unauthorized replacement.

The development fixture path inside the OpenCode repository is not authorized for protected work
unless the operator moves/copies it to an approved independent location and re-registers it.

## 2. Selected Profile

The operator explicitly selects:

- runtime installation/profile;
- provider and provider package;
- registration model ID and provider model ID;
- reasoning variant;
- agent;
- role and permissions.

The profile is recorded in the run/config snapshot. No provider, model, variant, agent, base URL,
or machine path is a product default. Missing or ambiguous selection fails closed. Local loopback
authorization is explicit; it does not establish remote route trust. Remote routes are
unsupported until their actual pre-dispatch and route-trust obligations are implemented and
proven.

Current development fixture (configurable, not a product default):

- provider `splashNext`, package `aisdk:@ai-sdk/openai-compatible`;
- base URL `http://127.0.0.1:8002/v1`;
- registration model `qwen38-next-256k`;
- provider model `ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M`;
- variant `xhigh`;
- agent operator-selected.

Do not inspect or record credential values.

## 3. Controlled Launch Environment

Launch on loopback with a fresh random password:

```text
opencode --tls-ca-mode=bundled serve --hostname 127.0.0.1 --port <controller-selected>
```

Explicit environment allowlist, at minimum:

- `HOME=<controller-owned isolated runtime home>`;
- `PATH=<minimal approved path>`;
- `TMPDIR=<controller-owned temp directory>`;
- `OPENCODE_SERVER_PASSWORD=<fresh random>`;
- `OPENCODE_CONFIG_DIR=<controller-owned trusted config directory>`;
- `OPENCODE_CONFIG_PROJECT_DISABLE=1`;
- `OPENCODE_DISABLE_PROJECT_CONFIG=1`;
- approved locale/timezone variables if required.

Do not blindly inherit arbitrary `OPENCODE_*`, `OPENCODE_CONFIG_CONTENT`, `NODE_OPTIONS`,
`BUN_OPTIONS`, inspector/runtime injection, `SSL_CERT_FILE`, `SSL_CERT_DIR`,
`NODE_EXTRA_CA_CERTS`, TLS/CA overrides, proxy variables, provider endpoint overrides, or Git
credential/helper variables.

`OPENCODE_CONFIG_DIR` does not by itself exclude every global source; global `.agents`/`.claude`
derive from the home directory. The controlled home plus source inventory and sentinel controls
are required. Provider authentication must remain available without logging or copying
credentials into ordinary configuration, prompts, evidence, or logs.

The loopback transport is HTTP with Basic auth. `/api/info` `tlsCaMode` is process-local
provider-CA evidence, not proof of the actual provider inference route.

## 4. Readiness Stages

1. **Installation** — executable/closure identity and config manifest verified.
2. **Process** — child alive and bound to loopback.
3. **Authenticated info** — `/api/info` PID/version/`tlsCaMode` match.
4. **Plugin/model barrier** — plugin settlement and model availability. V0 does not load
   candidate-controlled executable extensions merely to enumerate commands.
5. **Profile authorization** — selected profile, role, agent/model/variant, scope, and
   permissions authorized.
6. **Dispatch stability** — config manifest remains unchanged at the dispatch boundary.

Missing/unstable stages fail closed with the concrete stage. S01 established non-inference
compatibility only; it did not dispatch prompts or commands.

## 5. Effective Configuration Source Inventory

| Source | Required handling |
| --- | --- |
| System config | Detect; operator-authorize exact hash or fail closed |
| macOS managed preferences | Detect; operator-authorize exact hash or fail closed |
| Global config directory (`OPENCODE_CONFIG_DIR`) | Controller-owned trusted projection; hash manifest |
| Global home `.agents` | Controller-owned isolated home; sentinel must not load |
| Global home `.claude` | Controller-owned isolated home; sentinel must not load |
| Project/ancestor `opencode.json`/`opencode.jsonc` | Disable project discovery; sentinel must not load |
| Project/ancestor `.opencode` | Disable project discovery; sentinel command/agent/plugin/skill must not load |
| Project/ancestor `.agents`/`.claude` | Disable project discovery; sentinel must not load |
| Instructions (`AGENTS.md`, `CLAUDE.md`, equivalents) | Inventory; only authorized sources may affect the profile |
| Agents, skills, commands, plugins | Inventory source/hash; V0 does not execute candidate-controlled extensions |
| MCP/extension/server configuration | Inventory/disable for protected mode |
| Provider/model/endpoint overrides | Explicitly authorized config only |
| Executable/plugin/runtime injection | Blocked unless explicitly registered/authorized |

Before dispatch, record the trusted config manifest and source inventory. After readiness and
again at the dispatch boundary, verify no watched/mutable source changed. A watched change
re-authorizes or fails closed; it is never silently used.

## 6. Pre-Dispatch Authorization

For an ordinary prompt dispatch, require:

1. runtime installation/config manifest unchanged;
2. selected profile matches the approved run configuration;
3. role is authorized (implementation or review for V0; planning only if explicitly used);
4. agent/model/variant match the selected profile;
5. scope and permissions are enforceable;
6. no candidate/project override of trust, profile, permissions, or acceptance;
7. no unsupported mechanism is being requested.

Any mismatch fails closed before the prompt boundary. A matching label or post-execution check
alone is not pre-dispatch authorization.

## 7. Unsupported Mechanisms

V0 does **not** support:

- registered command execution (`POST /api/session/:id/command`);
- command argument expansion or shell-expression handling;
- command-specific agent/model/variant overrides;
- callbacks or plugin-provided command execution;
- project-controlled configuration overrides;
- implementation-focus hooks or profiles;
- general subagent/delegation behavior not explicitly required by the supported path;
- remote provider routes.

A requested unsupported mechanism MUST return an actionable unsupported/HOLD result. It MUST NOT
be approximated, silently skipped, or executed without its protection. A slash-prefixed ordinary
prompt is delivered through the ordinary prompt endpoint and is not treated as a command.

S01 `command_manifest` storage is retained but is not authorization to execute commands in V0.

## 8. Sessions, Roles, and Permissions

Session creation uses a controller-supplied ID as a correlation mechanism:

```json
{
  "id": "ses_...",
  "agent": "operator-selected",
  "model": {
    "providerID": "splashNext",
    "id": "qwen38-next-256k",
    "variant": "xhigh"
  },
  "permissions": [
    { "action": "read", "resource": "*", "effect": "allow" },
    { "action": "edit", "resource": "authorized/project/path/**", "effect": "allow" },
    { "action": "bash", "resource": "*", "effect": "deny" },
    { "action": "git", "resource": "*", "effect": "deny" }
  ]
}
```

Model.Ref.id is the registration ID (`qwen38-next-256k` in this fixture), not the provider modelID. Verify the provider-qualified registry entry, provider modelID, selected variant, and actual execution without substituting either identity. The permission example is illustrative, not a complete allowlist: use an effective deny-by-default role policy with only verified required actions enabled. Built-in trusted runtime/provider components are permitted; unapproved external or candidate extensions are not.

A caller-supplied ID is correlation, not proof of idempotency. Record a distinct
`session_create` operation before the creation boundary; reconcile and persist the actual session
identity; block dispatch while creation is ambiguous.

Intent:

| Role | Read | Edit | Shell | Git | Network |
| --- | --- | --- | --- | --- | --- |
| Planning (optional) | allow | deny | deny | deny | deny |
| Implementation | allow within candidate/draft | allow authorized paths | deny | deny | deny |
| Review | allow | deny | deny | deny | deny |

Permissions are defense-in-depth, not an OS sandbox. If the runtime cannot enforce read-only
review or deny shell/Git for a protected mode, that mode fails closed.

## 9. Dispatch Protocol

1. Record the distinct `session_create` operation with authorized role, configuration,
   permissions, and requested identity before crossing the creation boundary.
2. Create and reconcile the session; persist the actual session identity and pre-dispatch state.
3. Persist the prompt `dispatch_attempt` in `prepared` with session ID, role, requested identity,
   request hash, prior session state, and the assignment/revision correlation where applicable.
4. Recheck authorization/preconditions, then commit `potentially_sent` before crossing the
   network boundary.
5. Dispatch `POST /api/session/:id/prompt` with text. Do not call the command endpoint.
6. Persist the HTTP outcome. HTTP success is admission/transport, not completion.
7. Observe the current turn through session state, messages, inbox, wait, and export.
8. Require terminal evidence for the current attempt: idle/outcome plus assistant message(s) with
   `agent`, `model`, `finish`, `time.completed`, and available tokens/cost.
9. Verify actual identity against the selected profile. A mismatch is
   `AUTH_EXECUTION_IDENTITY_MISMATCH` and a security failure.
10. Reconcile attribution and record the external execution outcome separately from the
    controller phase.

An earlier assistant turn or idle record cannot satisfy a later prompt dispatch. Each validation
feedback or repair request has its own attempt identity. Exactly-once is not claimed.

## 10. Ambiguous Dispatch and Restart Recovery

`dispatch_attempt.phase` tracks controller lifecycle; `execution_outcome` records the external
result:

```text
prepared --pre-dispatch failure before boundary--> failed (execution_outcome=not_sent)

prepared --preconditions rechecked; potentially_sent committed--> potentially_sent
    --terminal evidence: completed or failed--> terminal_observed
        --attribution/identity/session reconciliation--> reconciled

potentially_sent --no terminal evidence or unknown boundary--> ambiguous
    --later observation resolves--> terminal_observed --> reconciled
    --unresolved--> ambiguous (HOLD; recoverable)
```

- `failed` as a phase is a definite controller-side failure before the external boundary.
- An observed external failure is `execution_outcome=failed` under `terminal_observed` or
  `reconciled`.
- An ambiguous attempt remains recoverable; it does not become failed merely because evidence is
  pending.
- A `prepared` attempt whose boundary definitely was not crossed may be dispatched after
  preconditions are rechecked.
- A `potentially_sent` attempt is never blindly replayed.
- Unknown execution blocks checkpoint promotion.

| Observation | Phase | Execution outcome | Action |
| --- | --- | --- | --- |
| `prepared`, boundary definitely not crossed | `prepared` | `not_sent` | Recheck; dispatch once |
| `prepared`, pre-dispatch failure | `failed` | `not_sent` | Record; prepare a new attempt |
| `potentially_sent`, no terminal evidence | `ambiguous` | `unknown` | Observe; never resend |
| Terminal evidence present | `terminal_observed` | `completed`/`failed` | Reconcile and proceed/repair |
| Connection lost before/after response | `ambiguous` | `unknown` | Observe; if unknown, HOLD |
| Session creation interrupted | unknown | unknown | Reconcile before any prompt; HOLD if ambiguous |
| Controller/runtime restarted | unknown until observed | `unknown` | Reverify process; observe durable session |

## 11. Runtime Trust Evidence

Record:

- installation identity, executable/closure hashes, version, source;
- process observation, PID/UID/start, loopback bind, `/api/info` PID/version/`tlsCaMode`;
- selected profile and actual assistant identity;
- trusted config manifest and full source inventory, including global `.agents`/`.claude`;
- system/MDM authorization;
- positive/negative config, authorization, dispatch, and identity controls.

A server answering on the expected port is not readiness or trust. A requested mode, public HTTPS
probe, UI badge, process health check, or `tlsCaMode=bundled` alone is not authenticated trust or
route evidence.

## 12. Required Executable Controls

V02:

- approved independent installation/copy, never candidate-build path;
- executable/closure replacement and unchanged-installation restart;
- controlled private loopback startup, fresh password, isolated home/config, trusted source
  projection;
- authenticated `/api/info`, process ownership, loopback bind, bundled-CA attestation;
- global `.agents`/`.claude`, project/ancestor, instruction, agent, skill, plugin, MCP, system/
  MDM, and environment sentinels;
- missing/invalid/non-bundled attestation and process mismatch;
- unauthorized profile/agent/model/variant/role/override pre-dispatch denial;
- unsupported registered command/callback/plugin/focus request denial;
- slash-prefixed prompt remains ordinary;
- durable session creation and dispatch ordering;
- current-turn attribution; earlier turn does not satisfy later request;
- first real protected inference and actual identity;
- connection loss/restart => reconcile, no blind replay;
- credential absence from prompts/evidence/logs;
- if the runtime cannot establish a required guarantee, fail closed.

V03–V05 use this path for implementation and review sessions. No additional command/focus lane
is required.

## 13. Compatibility Failures

Explicit HOLD/fail-closed conditions:

- runtime cannot be installed/verified outside the maintained repository;
- trusted configuration/executable-extension isolation is not established;
- system/MDM config cannot be inventoried/authorized;
- config source changes during dispatch;
- selected profile is missing/ambiguous or actual identity mismatches;
- session permissions cannot deny shell/Git or enforce read-only review;
- current-turn terminal evidence cannot be obtained;
- an ambiguous dispatch/session creation cannot be reconciled;
- the local loopback route is not explicitly authorized/verified;
- a remote route is required (unsupported in V0);
- a registered command/callback/plugin/focus mechanism is required (unsupported in V0);
- provider authentication is unavailable under isolated configuration;
- an unmeasurable hard limit is required.
