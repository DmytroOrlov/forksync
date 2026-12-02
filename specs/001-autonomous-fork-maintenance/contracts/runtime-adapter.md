# Contract: OpenCode Execution Runtime and Authorization

**Status**: Design only. Runtime behavior is not yet proven.  
**Owner**: `forksync/runtime/*`  
**Covers**: FR-108–FR-145; SC-007, SC-012, SC-014, SC-017; CL04; P01–P03, P08.

## 1. Runtime registration and identity

The controller owns two distinct identities:

- **Runtime installation identity** (`runtime_id`) is stable: installation source, installation path, realpath, executable SHA-256, version, dependency-closure hash, owner UID, registration status, and config manifest hash.
- **Process observation identity** is ephemeral: launch PID, process start time, executable realpath, bound address, `/api/info` PID/version/`tlsCaMode`, and observation time.

PID and process start time are launch evidence. They are not capability-profile identity and do not invalidate measurements after a normal restart.

### Registration procedure

1. Accept either an already independent approved runtime installation or a controller-managed pinned copy under ForkSync state, outside every maintained repository.
2. Never authorize a launch from a mutable candidate-build path, including the development fixture path inside the OpenCode repository.
3. Verify the executable hash, version, owner, and necessary dependency closure. A copied executable is not assumed standalone until its closure is verified.
4. Record the installation identity and provenance. A changed executable/closure requires explicit re-registration and new trust evidence.
5. Reverify the installation identity and the process observation before protected execution.
6. Distinguish an approved runtime restart (same installation) from unauthorized replacement (new installation/hash).

The executable identity must not be accidentally replaceable by a candidate build. The controller may hold an open descriptor or a controller-owned pinned copy to reduce replacement risk; this remains an FS1 obligation, not a proven guarantee.

## 2. Controlled launch environment

Start the runtime on loopback with a fresh random password:

```text
opencode --tls-ca-mode=bundled serve --hostname 127.0.0.1 --port <controller-selected>
```

Use an explicit environment allowlist. At minimum:

- `HOME=<controller-owned isolated runtime home>` (empty of candidate `.agents`, `.claude`, project config);
- `PATH=<minimal approved path>`;
- `TMPDIR=<controller-owned temp directory>`;
- `OPENCODE_SERVER_PASSWORD=<fresh random>`;
- `OPENCODE_CONFIG_DIR=<controller-owned trusted config directory>`;
- `OPENCODE_CONFIG_PROJECT_DISABLE=1`;
- `OPENCODE_DISABLE_PROJECT_CONFIG=1`;
- approved locale/timezone variables if required.

Do **not** blindly inherit:

- arbitrary `OPENCODE_*` config/model/provider/runtime injection variables;
- `OPENCODE_CONFIG`/`OPENCODE_CONFIG_CONTENT` unless explicitly authorized;
- `NODE_OPTIONS`, `BUN_OPTIONS`, `BUN_BE_BUN`, inspector/runtime injection settings;
- `SSL_CERT_FILE`, `SSL_CERT_DIR`, `NODE_EXTRA_CA_CERTS`, TLS bootstrap/CA override variables;
- `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY` or provider endpoint overrides;
- Git credential/helper variables that could execute external programs.

Provider authentication must remain available without logging or copying credentials into ordinary config/evidence. Use the runtime’s approved credential store or an operator-approved secret projection; verify it in FS1.

`OPENCODE_CONFIG_DIR` changes the global config directory, but it does **not** by itself exclude every global source. The inspected discovery source also derives global `.agents` and `.claude` roots from `global.home`. The controlled runtime home plus source inventory and sentinel controls are required.

The loopback transport is HTTP with Basic auth (`opencode`). `/api/info` `tlsCaMode` is process-local provider-CA evidence, not proof of the actual provider inference route.

## 3. Readiness stages

1. **Installation** — executable/closure identity and config manifest verified.
2. **Process** — child alive and bound to loopback.
3. **Authenticated info** — `/api/info` PID/version/`tlsCaMode` match.
4. **Plugin/model barrier** — plugin settlement and model availability.
5. **Command registration** — required names present after plugin readiness.
6. **Profile authorization** — effective config, command/template, agent, model, variant, focus, and role are authorized.
7. **Dispatch stability** — config manifest and command registration remain unchanged at the dispatch boundary.

Missing/unstable stages fail closed with the concrete stage.

## 4. Effective configuration source inventory

Inventory and resolve every source that can affect the authorized profile:

| Source | Required handling |
| --- | --- |
| System config (`/Library/Application Support/opencode`) | Detect; operator-authorize exact hash or fail closed |
| macOS managed preferences | Detect; operator-authorize exact hash or fail closed |
| Global config directory (`OPENCODE_CONFIG_DIR`) | Controller-owned trusted projection; hash manifest |
| Global home `.agents` | Controller-owned isolated home; sentinel must not load |
| Global home `.claude` | Controller-owned isolated home; sentinel must not load |
| Project/ancestor `opencode.json`/`opencode.jsonc` | Disable project discovery; sentinel must not load |
| Project/ancestor `.opencode` | Disable project discovery; sentinel command/agent/plugin/skill must not load |
| Project/ancestor `.agents`/`.claude` | Disable project discovery; sentinel must not load |
| Instructions (`AGENTS.md`, `CLAUDE.md`, equivalents) | Inventory; only authorized instruction sources may affect the profile |
| Agents, skills, commands, plugins | Inventory source, hash, registration source, and callback authority |
| MCP/extension/server configuration | Inventory/authorize or disable for protected mode |
| Provider/model/endpoint overrides | Explicitly authorized config only; no inherited ambient overrides |
| Executable/plugin/runtime injection | Blocked unless explicitly registered/authorized |

Project disabling makes the ancestor walk empty, but global sources are handled separately. `global: false` is an internal Config option and is not assumed exposed by the serve CLI. Use only source-confirmed switches; otherwise fail closed.

Before dispatch, record the trusted config manifest and source inventory. After readiness and again at the dispatch boundary, verify no watched/mutable source changed. If a watched source changes, re-authorize or fail closed; do not silently use the new configuration.

## 5. Command and callback authorization

`GET /api/command` returns only `name` and optional `description`. It cannot prove the template, agent, model, variant, callback, or registration source.

The controller maintains a `command_manifest` with:

- name, registration source (`config_document`, `markdown`, `plugin`, `built_in`), plugin ID if any;
- source path/hash, template hash, shell-expression presence;
- configured agent/model/variant;
- callback authorized flag;
- allowed roles and focus applicability;
- argument policy (`inline_plain_prompt`, `safe_token`, `none`).

Pre-dispatch authorization requires:

1. runtime installation/config manifest unchanged;
2. command name present in the actual registry;
3. registration source and callback identity match the trusted manifest;
4. no unexpected plugin/dynamic registration replaced the callback;
5. requested role/profile/agent/model/variant authorized;
6. template is shell-free or the command is an operator-authorized deterministic command with no untrusted arguments;
7. argument transport matches the policy.

Unexpected commands, registry changes, plugin-contributed replacements, delegated/subagent behavior, or unknown callbacks => fail closed. A matching name and template hash alone is insufficient when another registration mechanism can replace the callback.

Commands that spawn child/subagent sessions must have their delegation behavior authorized. Child sessions are observed, attributable to the parent, and subject to the same profile/identity checks.

## 6. Shell interpolation prevention

Inspected source (`packages/core/src/config/plugin/command.ts`):

- `$ARGUMENTS`/positional placeholders are expanded into the template;
- the expanded text is matched with ``shellRegex = /!`([^`]+)`/g``;
- matching fragments execute through the shell in the location directory;
- combined output replaces the fragment before the prompt is sent.

Contract:

1. **Registered-command mode** uses shell-free authorized templates only.
2. **Argument transport:** either an inline controller-prepared prompt or, for commands that genuinely require it, a safe opaque token whose semantics are implemented by the authorized template. A token alone does not convey a self-contained assignment; do not claim the command can resolve it unless the trusted template actually supports that.
3. **Plain prompt mode** is preferred for arbitrary evidence-bearing assignments. It is self-contained and never passes through command-template shell interpolation.
4. **No approximate interpreter:** do not reimplement expansion to “check” it.
5. **Incompatible mode:** if a required registered command has no safe delivery mechanism, HOLD.
6. **Evidence integrity:** do not silently strip backticks/shell-like text from source evidence.

Negative control: an inert sentinel command with `$ARGUMENTS` and an inert argument-originated shell expression that would create a sentinel file. The sentinel must remain absent. Positive control: an authorized shell-free command still expands arguments and executes as a registered command.

## 7. Session roles, permissions, and validation feedback

Session creation uses a controller-generated ID and:

```json
{
  "id": "ses_...",
  "agent": "implement",
  "model": { "providerID": "provider", "id": "model", "variant": "variant" },
  "permissions": [
    { "action": "read", "resource": "*", "effect": "allow" },
    { "action": "edit", "resource": "authorized/project/path/**", "effect": "allow" },
    { "action": "bash", "resource": "*", "effect": "deny" },
    { "action": "git", "resource": "*", "effect": "deny" }
  ]
}
```

Exact action/resource names are runtime facts. Intent:

| Role | Read | Edit | Shell | Git | Network |
| --- | --- | --- | --- | --- | --- |
| Planning | allow | deny | deny | deny | deny |
| Implementation | allow within candidate/draft | allow authorized paths | deny | deny | deny |
| Review | allow | deny | deny | deny | deny |

Permissions are defense-in-depth, not an OS sandbox. If the runtime cannot enforce read-only review or deny shell/Git for a protected mode, that mode fails closed.

### Controller-mediated validation feedback

Implementation sessions remain shell-denied. They obtain test/compiler feedback through the controller:

1. The agent performs the prepared first edit.
2. The agent may request an approved validation definition by ID, or the controller runs the next planned gate after the turn.
3. The controller validates the request, logical assignment/version, and exact current draft/candidate identity.
4. The controller runs the approved argv itself and records exit code/raw output.
5. The controller returns actual exit status and necessary diagnostic excerpts to the same logical implementation assignment/session.
6. The agent continues with local correction and remaining edits.

Transport: bounded controller continuation to the same session via the prompt endpoint (steer/queue) at an assistant-turn boundary, with observation of the next terminal turn. If the runtime cannot safely support this, use a bounded turn-boundary continuation within the same assignment; do not create a new planning session, independent review, or slice. Do not invent an unsupported in-turn callback or general tool server.

A logical assignment may span multiple attributable turns and feedback continuations. Intermediate draft validation is feedback, not final acceptance evidence.

## 8. Dispatch protocol

For each dispatch attempt:

1. Persist `dispatch_attempt` in `prepared` with run, role, session ID (if known), assignment/version (nullable for planning/review), requested identity, request hash, and command manifest.
2. Persist `potentially_sent` and commit **before** crossing the external request boundary.
3. Create a fresh session if needed (`POST /api/session`) with the controller ID and role permissions. A repeated create with the same ID is expected to be idempotent; verify before relying on it.
4. Dispatch one of:
   - `POST /api/session/:id/prompt` with text and optional client message ID; response `data: SessionInbox.User`;
   - `POST /api/session/:id/command` with `name` and safe arguments; response HTTP 204.
5. Persist the HTTP outcome. HTTP success is admission/transport, not completion.
6. Observe:
   - `POST /api/experimental/session/:id/wait`;
   - `GET /api/session/:id`;
   - `GET /api/session/:id/message`;
   - `GET /api/session/:id/inbox`;
   - `GET /api/experimental/session/:id/export`.
7. Require terminal evidence: idle/outcome plus assistant message(s) with `agent`, `model`, `finish`, `time.completed`, and available tokens/cost.
8. Verify actual identity against the authorized profile. Mismatch is `AUTH_EXECUTION_IDENTITY_MISMATCH`.

The command endpoint has no caller-supplied message ID. Do not promise exactly-once command execution.

## 9. Ambiguous dispatch and restart recovery

| Observation | Classification | Action |
| --- | --- | --- |
| `prepared`, boundary definitely not crossed | `prepared` | Recheck preconditions; dispatch once |
| `potentially_sent`, no terminal evidence | `ambiguous` | Observe; never resend |
| Request sent, terminal evidence present | `terminal_observed` | Reconcile and proceed |
| Connection lost before/after response | `ambiguous` | Observe; if unknown, HOLD |
| Session has assistant/tool output | likely executed | Reconcile; never infer non-execution from new PID |
| Controller restarted | unknown until observed | Reverify runtime/process; observe durable session |
| Session missing but attempt may have been sent | `ambiguous` | HOLD; do not invent a new session |

An attempt in `potentially_sent` is never assumed not sent. Unknown execution blocks checkpoint promotion.

## 10. Implementation-focus profiles

- Focus is a profile setting, never inferred from model name/benchmark/speed.
- Reuse the existing compatible plugin/agent mechanism.
- The plugin matches the actual agent name.
- Focused implementation sessions receive implementation-first instructions only for the selected implementation agent.
- Planning, evidence, and review sessions never receive them.
- A disabled profile must not inherit the hook through global `.agents`/`.claude`, project config, plugin, or command override; controlled home, config projection, and sentinel controls enforce this.
- Command templates that switch agent/model are authorized before dispatch.
- Positive control: a test hook writes a nonce for the selected agent. Negative controls: planning/review, disabled profile, and global-home sentinel do not.
- First substantive prepared edit remains mandatory where technically justified regardless of focus setting.
- If the runtime cannot distinguish profiles, `RUNTIME_FOCUS_INCOMPATIBLE`; fail closed.

## 11. Runtime trust evidence

Record:

- installation identity, executable/closure hashes, version, source;
- process observation, PID/UID/start, loopback bind, `/api/info` PID/version/`tlsCaMode`;
- trusted config manifest and full source inventory, including global `.agents`/`.claude`;
- system/MDM authorization;
- command/callback manifest and registration stability;
- positive/negative runtime, route, config, command, shell, and focus controls.

A server answering on the expected port is not readiness or trust. A requested mode, public HTTPS probe, UI badge, or process health check is not authenticated trust evidence.

## 12. Execution diagnostics

Where supported, record time and token observations before the first substantive edit, repeated reads/planning, planned-action completion, unresolved planned work, corrective rounds, and accepted-slice cost. Record unavailable telemetry explicitly. Diagnostics classify:

- planning/preparation failure;
- implementation defect;
- established implementation overload;
- execution inefficiency;
- review failure;
- infrastructure failure;
- security failure.

A hard cost limit that cannot be measured or conservatively enforced must not be advertised as effective; report the unsupported/blocked configuration.

## 13. Required executable controls

- approved independent installation/copy, never candidate-build path;
- executable/closure replacement, unchanged-installation restart, unauthorized replacement;
- missing/invalid/non-bundled attestation;
- process ownership mismatch;
- global `.agents`/`.claude`, project/ancestor, plugin, dynamic command, instruction, skill, MCP, and env sentinels;
- system/MDM unauthorized source;
- config change through dispatch;
- unauthorized command/callback/template/agent/model/variant/override;
- shell expression in argument => no side effect;
- review edit/bash/git => denied or fail closed;
- focus enabled/disabled/planning/review => isolation;
- actual Terra Low inference => identity verified;
- command HTTP 204 without terminal evidence => ambiguous;
- restart => reconcile, no blind replay;
- controller-mediated validation feedback: first edit, real validation, failure feedback, correction, subsequent edit, slice acceptance;
- process-local CA attestation => not route proof;
- unmeasurable hard limit => explicit blocked/unsupported behavior.

## 14. Compatibility failures

Explicit HOLD/fail-closed conditions:

- runtime cannot be installed/verified outside the maintained repository;
- dependency closure cannot be verified;
- controlled home still loads global `.agents`/`.claude` or unauthorized sources;
- system/MDM config cannot be inventoried/authorized;
- config source changes during dispatch;
- command/plugin/dynamic callback provenance cannot be authorized;
- command template requires shell interpolation for untrusted arguments;
- session permissions cannot deny shell/Git or enforce read-only review;
- controller-mediated validation feedback cannot be supported safely;
- terminal execution evidence cannot be obtained;
- actual model/variant/agent/focus cannot be verified;
- bundled CA/route controls cannot be established;
- provider authentication unavailable under isolated config.
