# Contract: Operator Interface, Configuration, and Project Identity

**Status**: Design only. No V0 CLI or parser is implemented beyond the accepted S00/S01
foundation.
**Owner**: `forksync/cli.py`, `forksync/config.py`, `forksync/projects.py`
**Covers**: FR-V0-001–FR-V0-005, FR-V0-020–FR-V0-030, FR-V0-060–FR-V0-072, FR-V0-090–FR-V0-096;
SC-V0-001, SC-V0-010–SC-V0-013.

## 1. Command Surface

| Command | Purpose | Mutates repository? | Mutates controller state? |
| --- | --- | --- | --- |
| `forksync doctor [--project ID] [--profile ID]` | Read-only preflight: configuration, profile, runtime installation/process, readiness, schema, lease, unsupported-mode report | No | No |
| `forksync init PATH --id ID [--config FILE]` | Register project identity and repository fingerprint only; no checkpoint and no rebase | No | Yes |
| `forksync runtime register PATH --profile ID [--copy] [--version V] [--sha256 H]` | Explicit registration through the existing S01 owner | No | Yes |
| `forksync runtime verify --profile ID` | Reverify approved installation and closure | No | No |
| `forksync plan ID --target REF [--run-input FILE] [--profile ID]` | Create an immutable target pin and maintenance run plan | No | Yes |
| `forksync run ID --target REF [--run-input FILE] [--profile ID]` | Execute or continue the controller loop | Controller-owned only | Yes |
| `forksync status ID [--run RUN]` | Read-only actionable status | No | No |
| `forksync interrupt ID [--run RUN]` | Request a bounded stop at the next safe boundary | Controller-owned only | Yes |
| `forksync resume ID [--run RUN]` | Reconcile and continue an interrupted run | Controller-owned only | Yes |
| `forksync recover ID [--run RUN] [--action ACTION]` | Explicit recovery for a recorded ambiguous/failed operation | Controller-owned only | Yes |

There is no V0 `calibrate replay` command. Historical validation uses the ordinary `run`
command on an authorized dedicated checkout. Registered commands, command expansion, focus
selection, and calibration replay are unsupported V0 surfaces and must be reported as such.

`plan` resolves the target to an immutable pin. `run` never follows a moving target. `recover`
requires a recorded operation and a permitted action; permitted actions include `reobserve`,
`reconcile`, `recollect-evidence`, `resume-validation`, `targeted-close-hold`, and `rollback`
where policy allows. It does not accept arbitrary Git commands.

`init` is registration only. The authorized `run`/onboarding flow performs real initial
acceptance before any ordinary rebase: verify repository identity, exact U0/F0 ancestry,
committed tree, authorized checkout/branch, and lease; activate the approved contract/keepers;
capture the existing fork commit/tree as the initial subject; import prior evidence only with
established applicability/provenance; perform targeted missing validation and independent
review; evaluate eligibility; promote the initial checkpoint; then permit ordinary migration.
The initial checkpoint has no parent and no fabricated base. An ordinary candidate requires an
accepted base checkpoint.

## 2. Exit Codes

| Code | Meaning | Machine status |
| --- | --- | --- |
| `0` | Completed; for `run`, requested accepted work complete | `success`/`accepted` |
| `2` | Invalid input/configuration/target/unsupported request | `invalid` |
| `3` | Blocked/HOLD; human decision, missing mandatory infrastructure, or unsupported mechanism | `blocked` |
| `4` | Interrupted/resumable; durable state | `interrupted` |
| `5` | Recoverable operational error | `recoverable_error` |
| `6` | Security failure; fail-closed | `security_failure` |
| `7` | Unrecoverable internal/state inconsistency | `fatal` |

A model PASS, completed turn, checked task, or HTTP success never changes these codes to success.
An unsupported mechanism returns `blocked` (or `invalid` for a request that cannot be supported),
with an actionable next step; it is never silently ignored.

## 3. Machine-Readable Output

```json
{
  "schema_version": "1.0",
  "command": "status",
  "status": "blocked",
  "project_id": "prj_...",
  "run_id": "run_...",
  "exit_code": 3,
  "data": {},
  "diagnostics": [
    {
      "code": "HOLD_EVIDENCE_MISSING",
      "stage": "validation",
      "message": "Required keeper evidence is not available.",
      "obligation": "FR-V0-054",
      "next_action": "forksync recover opencode --run run_... --action recollect-evidence"
    }
  ],
  "evidence_refs": ["art_..."],
  "unsupported": ["registered_command_execution"],
  "unproven": ["SC-V0-012 historical acceptance"]
}
```

Rules: stable diagnostic codes; exact blocking stage (`preflight`, `runtime`, `config`,
`profile`, `evidence`, `git`, `implementation`, `validation`, `review`, `acceptance`,
`promotion`, `recovery`); permitted next action; explicit unsupported modes; explicit unproven
obligations; no secrets, provider credentials, session passwords, or private prompts.

## 4. Error Categories

| Category | Examples | Outcome |
| --- | --- | --- |
| `CONFIG_*` | Unknown key, invalid TOML, duplicate project declaration | exit 2 |
| `PROJECT_*` | Unknown project, identity mismatch, alias conflict | exit 2/3 |
| `PROFILE_*` | Missing/ambiguous provider/model/variant/agent/runtime selection | exit 2/3 |
| `RUNTIME_REGISTRATION_*` | Candidate path, unverifiable closure, changed installation | exit 6 |
| `RUNTIME_*` | Missing binary, process/attestation mismatch, readiness timeout | exit 6 |
| `CONFIG_SOURCE_*` | Unauthorized global/system/MDM/project source, config changed | exit 6 |
| `AUTH_*` | Unauthorized profile/agent/model/variant/role/override | exit 6 |
| `UNSUPPORTED_*` | Registered command, callback, plugin, focus, command override, unsupported governance | exit 2/3 |
| `GIT_*` | Dirty state, HEAD != F0, unsupported topology, missing object | exit 3/5 |
| `DISPATCH_*` | `potentially_sent`/ambiguous, unknown session outcome | exit 3/5 |
| `EVIDENCE_*` | Missing/stale/invalid evidence, draft mismatch | exit 3 |
| `VALIDATION_*` | Failed keeper, weakened assertion, final validation on draft | exit 3 |
| `REVIEW_*` | Open critical finding, review not independent | exit 3 |
| `ACCEPTANCE_*` | Candidate not bound, contract not approved, promotion inconsistent | exit 3/6 |
| `LIMIT_*` | Unmeasurable/unenforceable hard limit | exit 3 |
| `STATE_*` | Schema mismatch, corrupt journal, inconsistent checkpoint | exit 7 |

Security failures are never downgraded.

## 5. Configuration Authority

### Global configuration

Path: `$FORKSYNC_CONFIG` or `~/.config/forksync/config.toml` (operator-owned). Contains runtime
profiles, limits, security policy, retention, and shared defaults. It **must not declare
projects** or contain project-specific prompts, evidence, credentials, or checkpoints.

### Persistent project configuration

Path: controller state `state/projects/<project_id>/project.toml` (controller-owned). This is the
sole persistent project authority. It references approved contract artifacts by pinned
path/hash and holds project-specific validation commands, runtime/profile selection, authorized
checkout/branch, and permitted local recovery policy. `project.active_config_id` selects the
active immutable version. Global project declarations are rejected.

### Run-specific inputs

CLI arguments plus optional `--run-input` JSON/TOML. Stored as a redacted immutable snapshot. Run
inputs cannot change trust policy, keeper semantics, selected profile outside the approved
configuration, or acceptance rules.

### Global configuration sketch

```toml
[security]
require_bundled_ca = true
allow_system_config_hashes = []
require_read_only_review = true
require_controller_git = true
runtime_home = "state/runtime/home"
allow_remote_routes = false

[limits]
max_wall_seconds = 86400
max_model_calls = 1000
max_retries = 3
# Optional cost limit: set only when the selected route can enforce it.
# max_cost_usd = 50

[runtime.profiles.local-fixture]
executable = "/independent/path/opencode"
expected_version = "0.0.0-dev-202612022312"
expected_sha256 = "78eaa3c0f41a2abbe11614b3787cbaacdc099670fe9dd7c9f2a8fc5afc57ea58"
dependency_closure = "state/runtime/local-fixture/closure.json"
provider = "splashNext"
model = "ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-Coder-GGUF:IQ1_M"
registration_model = "qwen38-next-256k"
variant = "xhigh"
agent = "operator-selected"
base_url = "http://127.0.0.1:8002/v1"
route_authorization = "local-loopback-explicit"
package = "aisdk:@ai-sdk/openai-compatible"
role_agents = { implementation = "build", review = "plan" } # illustrative; explicitly approve actual agent IDs
config_dir = "state/runtime/local-fixture/config"
```

The profile is a configurable development fixture, never a hardcoded product default. The
`registration_model` and provider `model` are distinct identifiers; both are recorded. The sketch
is the target V0 config, not a claim the accepted S00 parser accepts these keys today. V001 must
retain strict authority and old profile compatibility, make unsupported hard-limit modes explicit,
and use role-specific approved agents with the same selected model by default. The
operator may select a different compatible profile. Remote routes are unsupported until their
pre-dispatch and route-trust obligations are implemented and proven.

### Project configuration sketch

```toml
project_id = "prj_..."
human_id = "opencode"
path = "/authorized/checkout/opencode"
checkout = "/authorized/checkout/opencode"
integration_branch = "forksync/integration"
repository_fingerprint = "repo_..."
contract = "state/projects/prj_.../contract.md"
keepers = "state/projects/prj_.../keepers.json"
runtime_profile = "local-fixture"
validation_commands = ["state/projects/prj_.../validation.toml"]
```

Project-specific contract locations, validation command sets, runtime/profile selection, and
authorized checkout/branch are explicit configuration. Two projects may use different approved
settings without cross-project leakage or silent substitution. Project configuration cannot
silently change trust policy, keeper semantics, or acceptance rules.

Numeric limits are safety controls, not capability measurements. A hard limit that cannot be
measured or conservatively enforced is reported as unsupported/blocked; it is not advertised as
effective.

## 6. Profile Selection

1. Require an explicit runtime, provider, model, reasoning variant, and agent for the run.
2. Record the requested and actual values. Do not infer a profile from a model name, benchmark,
   speed, or a previous project.
3. Reject a missing or ambiguous profile before protected work.
4. A changed profile requires explicit operator configuration and a new run/profile identity.
5. A local loopback profile requires explicit route authorization and verification. It does not
   establish remote route trust.

## 7. Project Identity and Move

`init` resolves the path, verifies Git worktree/common-dir/object format, records repository
fingerprint, assigns a stable `project_id`, and writes controller-owned project config. It does
not mutate the repository. Duplicate human IDs, aliases, and unverifiable identities are refused.

Project move is deferred in V0. A moved repository is reported as unsupported/HOLD until a later
authorized scope verifies the fingerprint and updates the path. A path/URL/target SHA alone is
insufficient.

## 8. Status and Recovery Reporting

`status` returns project/path verification; active run/target/phase/checkpoint; initial-
acceptance state; current batch/assignment/revision; draft or candidate identity; exact blocking
stage; unresolved obligations/HOLD/findings; next permitted action; dispatch/operation phase;
session-creation/dispatch reconciliation state; runtime/profile/config-source status; lease/
child-process status; unsupported modes; and unproven claims.

It does not require database inspection and does not expose secrets/private prompts.

## 9. Intervention Boundary

Routine onboarding, target-first selection, assignment, implementation, validation, review,
repair, and checkpoint acceptance do not require confirmation. Human intervention is reserved
for genuine product decisions, surviving contradictions, missing mandatory infrastructure,
exhausted recovery, explicit waivers/contract changes, publication authorization, and
unsupported project requirements. The CLI must not require manual prompt/evidence assembly or
ordinary state repair.

## 10. Negative Controls

- Unknown config key/field rejected.
- Project declared in global config rejected.
- Missing/ambiguous profile rejected; no named fallback.
- Candidate/alias path rejected.
- Runtime path inside maintained repo rejected.
- `status` never mutates.
- `resume` refuses unresolved ambiguity.
- Candidate config is not trusted configuration.
- Unauthorized global/system/MDM/instruction/plugin/host environment override rejected.
- Registered command, callback, plugin, focus, and command-override requests are reported
  unsupported or denied, never silently executed.
- Unmeasurable hard limit reported unsupported.
- `init` does not fabricate a checkpoint or perform an operational rebase.
- An initial acceptance candidate without a base/parent is accepted only through the authorized
  onboarding flow; an ordinary candidate without an accepted base is rejected.
- A historical run verifies the dedicated checkout before mutation; the active development
  checkout is not used destructively and worktrees are not created automatically.
- Machine output contains no secrets.
- Human-readable success cannot contradict JSON/exit code.
