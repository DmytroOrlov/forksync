# Contract: Operator Interface, Configuration, and Project Identity

**Status**: Design only. No CLI, parser, or implementation exists yet.  
**Owner**: `forksync/cli.py`, `forksync/config.py`, `forksync/projects.py`  
**Covers**: FR-195–FR-224, FR-240; SC-009, SC-016, SC-020; CL01, CL05; P01, P02, P08.

## 1. Command surface

| Command | Purpose | Mutates repository? | Mutates controller state? |
| --- | --- | --- | --- |
| `forksync doctor [--project ID] [--runtime PROFILE]` | Read-only preflight: config, runtime installation/process, readiness, target, contracts, schema, lease | No | No |
| `forksync init PATH --id ID [--config FILE]` | Register a project and repository identity only; no checkpoint is fabricated and no operational rebase occurs | No | Yes |
| `forksync runtime register PATH --profile ID [--copy] [--version V] [--sha256 H]` | Register an independent approved runtime or controller-managed pinned copy outside maintained repositories | No | Yes |
| `forksync runtime verify --profile ID` | Reverify installation/closure/process/config source identity | No | No |
| `forksync plan ID --target REF [--run-input FILE] [--runtime PROFILE]` | Create an immutable migration-run plan and target pin | No | Yes |
| `forksync run ID --target REF [--run-input FILE] [--runtime PROFILE]` | Execute or continue the controller loop | Controller-owned only | Yes |
| `forksync status ID [--run RUN]` | Read-only actionable status | No | No |
| `forksync interrupt ID [--run RUN]` | Request a bounded stop at the next safe boundary | Controller-owned only | Yes |
| `forksync resume ID [--run RUN]` | Reconcile and continue an interrupted run | Controller-owned only | Yes |
| `forksync recover ID [--run RUN] [--action ACTION]` | Explicit recovery for a recorded ambiguous/failed operation | Controller-owned only | Yes |
| `forksync calibrate replay --fixtures DIR --baseline static-initial` | Run the reproducible SC-008 controlled comparison | No | Experiment record only |

`runtime register` accepts an already independent installation or installs a controller-managed pinned copy under ForkSync state. It must verify the executable and necessary dependency closure. It never registers a mutable candidate-build path as the ordinary runtime.

`plan` resolves the target to an immutable pin. `run` never silently follows a moving target. `recover` requires a recorded operation and a permitted action; permitted actions include `reobserve`, `reconcile`, `recollect-evidence`, `resume-validation`, `targeted-close-hold`, and `rollback` where policy allows. It does not accept arbitrary Git commands.

`init` is registration only. The authorized `run`/onboarding flow performs production initial-checkpoint acceptance before any ordinary rebase: verify repository identity, exact U0/F0 ancestry, committed tree, authorized checkout/branch, and lease; activate the approved contract/keepers; capture the existing fork commit/tree as the initial acceptance subject; import prior evidence only with established applicability/provenance; perform targeted missing validation and independent review; evaluate eligibility; promote the initial checkpoint; then permit ordinary migration. The initial checkpoint has no parent and no fabricated base. An ordinary candidate requires an accepted base checkpoint.

## 2. Exit codes

| Code | Meaning | Machine status |
| --- | --- | --- |
| `0` | Completed; for `run`, requested accepted work complete | `success`/`accepted` |
| `2` | Invalid input/configuration/target/unsupported request | `invalid` |
| `3` | Blocked/HOLD; human decision or missing mandatory infrastructure | `blocked` |
| `4` | Interrupted/resumable; durable state | `interrupted` |
| `5` | Recoverable operational error | `recoverable_error` |
| `6` | Security failure; fail-closed | `security_failure` |
| `7` | Unrecoverable internal/state inconsistency | `fatal` |

A model PASS, completed turn, or HTTP success never changes these codes to success.

## 3. Machine-readable output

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
      "obligation": "FR-193",
      "next_action": "forksync recover opencode --run run_... --action recollect-evidence"
    }
  ],
  "evidence_refs": ["art_..."],
  "unproven": ["SC-019 historical replay"]
}
```

Rules: stable diagnostic codes; exact blocking stage (`preflight`, `runtime`, `config`, `evidence`, `git`, `implementation`, `validation`, `review`, `acceptance`, `promotion`, `recovery`); permitted next action; explicit unproven obligations; no secrets/provider credentials/session passwords/private prompts.

## 4. Error categories

| Category | Examples | Outcome |
| --- | --- | --- |
| `CONFIG_*` | Unknown key, invalid TOML, duplicate project declaration | exit 2 |
| `PROJECT_*` | Unknown project, identity mismatch, alias conflict | exit 2/3 |
| `RUNTIME_REGISTRATION_*` | Candidate path, unverifiable closure, changed installation | exit 6 |
| `RUNTIME_*` | Missing binary, process/attestation mismatch, readiness timeout | exit 6 |
| `CONFIG_SOURCE_*` | Unauthorized global `.agents`/`.claude`, system/MDM, config changed | exit 6 |
| `AUTH_*` | Unauthorized command/callback/template/agent/model/variant/override | exit 6 |
| `GIT_*` | Dirty state, HEAD != F0, unsupported topology, missing object | exit 3/5 |
| `DISPATCH_*` | `potentially_sent`/ambiguous, unknown session outcome | exit 3/5 |
| `EVIDENCE_*` | Missing/stale/invalid evidence, draft mismatch | exit 3 |
| `VALIDATION_*` | Failed keeper, weakened assertion, final validation on draft | exit 3 |
| `REVIEW_*` | Open critical finding, review not independent | exit 3 |
| `ACCEPTANCE_*` | Candidate not bound, contract not approved, promotion inconsistent | exit 3/6 |
| `CALIBRATION_*` | Incompatible profile, insufficient samples, unmeasurable hard limit | exit 3/5 |
| `STATE_*` | Schema mismatch, corrupt journal, inconsistent checkpoint | exit 7 |

Security failures are never downgraded.

## 5. Configuration authority

### Global configuration

Path: `$FORKSYNC_CONFIG` or `~/.config/forksync/config.toml` (operator-owned). Contains runtime profiles, limits, security policy, retention, and calibration defaults. It **must not declare projects**.

### Persistent project configuration

Path: controller state `state/projects/<project_id>/project.toml` (controller-owned). This is the sole persistent project authority. It references approved contract artifacts by pinned path/hash and holds project-specific test/workflow/runtime/role settings. `project.active_config_id` selects the active immutable version. Global project declarations are rejected.

### Run-specific inputs

CLI arguments plus optional `--run-input` JSON/TOML. Stored as a redacted immutable snapshot. Run inputs cannot change trust policy, keeper semantics, or acceptance rules.

### Global configuration sketch

```toml
[security]
require_bundled_ca = true
allow_system_config_hashes = []
require_read_only_review = true
require_controller_git = true
runtime_home = "state/runtime/home"

[limits]
max_wall_seconds = 86400
max_model_calls = 1000
max_retries = 3
max_cost_usd = 50

[runtime.profiles.terra-low]
executable = "/independent/path/opencode"
expected_version = "0.0.0-dev-202612021305"
expected_sha256 = "d958945c93f76c69990710ef185fd350739e4673e6a16891249dd9438ddf13b7"
dependency_closure = "state/runtime/terra-low/closure.json"
model = "provider/model#variant"
agent = "implement"
focus = "enabled"
config_dir = "state/runtime/terra-low/config"
role_agents = { planning = "plan", implementation = "implement", review = "review" }
command_allowlist = ["speckit.plan", "speckit.tasks", "speckit.analyze"]

[calibration]
strategy = "bounded-hold-grow-reduce"
min_samples = 3
allow_transfer = true
transfer_requires_compatible_profile = true
```

### Project configuration sketch

```toml
project_id = "prj_..."
human_id = "opencode"
path = "/authorized/checkout/opencode"
repository_fingerprint = "repo_..."
contract = "state/projects/prj_.../contract.md"
keepers = "state/projects/prj_.../keepers.json"
runtime_profile = "terra-low"
workflow_profile = "standard-maintenance"
validation_commands = ["state/projects/prj_.../validation.toml"]
role_settings = { planning = "plan", implementation = "implement", review = "review" }
role_models = { planning = "provider/model#variant", implementation = "provider/model#variant", review = "provider/model#variant" }
```

Project-specific contract locations, validation command sets, workflow profiles, runtime selection, and role model/agent settings are explicit configuration. Two projects may use different approved settings without cross-project leakage or silent substitution. These settings remain subject to trusted configuration and approval rules; project configuration cannot silently change trust policy, keeper semantics, or acceptance rules.

Numeric limits are safety controls, not capability measurements. A hard limit that cannot be measured or conservatively enforced is reported as unsupported/blocked; it is not advertised as effective.

## 6. Runtime registration

1. Accept an independent approved installation or `--copy` into controller state outside maintained repositories.
2. Verify executable SHA-256/version/owner and dependency closure.
3. Reject paths inside a maintained repository or a mutable candidate build.
4. Record installation identity, source, closure hash, registration time, and config manifest.
5. Reverify before each run.
6. A changed installation requires explicit re-registration and new trust evidence. An unchanged restart preserves profile/measurements; a replacement does not.

## 7. Project identity and move

`init` resolves the path, verifies Git worktree/common-dir/object format, records repository fingerprint, assigns a stable `project_id`, and writes controller-owned project config. It does not mutate the repository. Duplicate human IDs, aliases, and unverifiable identities are refused.

A move verifies the fingerprint, updates `project_path`, and preserves history. A path/URL/target SHA alone is insufficient.

## 8. Status and recovery reporting

`status` returns project/path verification; active run/target/phase/checkpoint; initial-acceptance state before ordinary migration; current batch/slice/assignment/version/turn; draft or candidate identity; exact blocking stage; unresolved obligations/HOLD/findings; next permitted action; dispatch/operation phase; session-creation/dispatch reconciliation state; runtime installation/process and config source status; lease/child-process status; unproven claims.

It does not require database inspection and does not expose secrets/private prompts.

## 9. Intervention boundary

Routine planning/evidence/implementation/review/repair/checkpoint does not require confirmation. Human intervention is reserved for genuine product decisions, surviving contradictions, missing mandatory infrastructure, exhausted recovery, waivers/contract changes, and publication authorization. The CLI must not require manual prompt/evidence assembly or ordinary state repair.

## 10. Negative controls

- Unknown config key/field rejected.
- Project declared in global config rejected.
- Candidate/alias path rejected.
- Runtime path inside maintained repo rejected.
- `status` never mutates.
- `resume` refuses unresolved ambiguity.
- Candidate config is not trusted configuration.
- Unauthorized global `.agents`/`.claude`, system/MDM, instruction, plugin, or host env override is rejected/fail closed.
- Unmeasurable hard limit reported unsupported.
- `init` does not fabricate a checkpoint or perform an operational rebase.
- An initial acceptance candidate without a base/parent is accepted only through the authorized onboarding flow; an ordinary candidate without an accepted base is rejected.
- A dedicated historical checkout is verified before replay mutation; the active development checkout is not used destructively and worktrees are not created automatically.
- Machine output contains no secrets.
- Human-readable success cannot contradict JSON/exit code.
