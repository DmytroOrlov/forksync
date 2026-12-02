# ForkSync Configuration — S00 Foundation

This document defines the configuration authority implemented in S00. It does
not describe runtime launch, provider authentication, or model discovery, which
are not implemented.

## Authority

| Authority | Owner | Path/selection |
| --- | --- | --- |
| Global | Operator | `$FORKSYNC_CONFIG` or `~/.config/forksync/config.toml` |
| Project | Controller | Immutable `config_snapshot` selected by `project.active_config_id` |
| Run | Controller | Immutable redacted `config_snapshot` |

Global configuration may hold runtime profiles, limits, security policy, and
calibration defaults. It must not declare projects or project configuration.

Project configuration is controller-owned and versioned. Run inputs are stored as
an immutable redacted snapshot. Run/project configuration cannot expand trust or
acceptance authority. There is no silent model or runtime fallback: a profile
reference must resolve to a declared global profile.

## Global schema

The accepted operator sketch is:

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

These values are illustrative. They are not production defaults for a particular
repository, runtime, model, or operator.

Validation is strict:

- all four global sections are required;
- unknown keys are rejected;
- duplicate TOML declarations are rejected by `tomllib`;
- `project`/`projects` declarations in global configuration are rejected;
- security hashes must be lowercase SHA-256 values;
- state-relative paths (`runtime_home`, `dependency_closure`, `config_dir`) must
  not be absolute or contain `..`;
- runtime executables must be absolute;
- profile names, models, agents, focuses, roles, command names, and hash fields
  are explicitly validated;
- `allow_transfer = true` requires
  `transfer_requires_compatible_profile = true`;
- secret-bearing keys and private-key values are rejected; operator provider
  credentials are neither read nor stored.

`runtime_home` is a state-relative runtime-home declaration for the future runtime
owner. S00 does not create or launch it.

### Retention

The accepted sketch does not define retention keys. S00 therefore does not invent
a retention schema and does not enforce retention. Retention ownership remains a
later configuration/retention slice; unknown `[retention]` keys are rejected
until that authority is defined.

## Project and run overrides

Project and run snapshots may contain only:

```toml
[security]   # stricter-only subset of the global keys
[limits]     # values at or below the effective parent limits
[calibration]# stricter-only evidence/transfer settings
profile = "declared-profile-name"
```

They may not:

- add trusted security hashes;
- disable required bundled CA, read-only review, or controller Git;
- relocate `runtime_home`;
- raise a wall/model/retry/cost limit above its parent;
- reduce calibration sample requirements;
- enable calibration transfer when the parent disabled it;
- weaken compatible-profile transfer;
- reference an undeclared runtime profile;
- add unknown sections such as acceptance rules.

Run overrides are checked against the effective project authority, not only the
global authority, so a run cannot raise a project-tightened limit. A supplied
project-parent payload is itself validated against global authority before use;
moving a weakening into the parent argument is rejected. Authorization is
reconstructed from the fixed canonical global bytes, so mutating an exposed
derived payload or profile view cannot change a later authorization result.

## Snapshots

Configuration snapshots are stored as canonical redacted JSON documents:

```json
{
  "snapshot_schema": "1.0",
  "scope": "global|project|run",
  "project_id": null,
  "version": 1,
  "parents": {"global_config_id": "...", "project_config_id": "..."},
  "settings": {},
  "overrides": {}
}
```

- keys are sorted; separators are compact; UTF-8 encoding is used;
- content hash = SHA-256 of the exact canonical document bytes;
- the same bytes are published through the artifact store and referenced by
  `config_snapshot.artifact_id`;
- `config_snapshot.redacted_json` contains the same canonical JSON;
- `content_hash`, scope, project identity, and version are persisted;
- project documents bind exactly one global parent;
- run documents bind exact global and project parents, store validated run
  overrides, and freeze the effective run settings;
- persistence revalidates canonical content, payload/JSON agreement, scope,
  project, parent references, secrets, and parent authority before publishing any
  artifact or metadata. A matching hash alone is not proof of authorization;
- parent snapshot artifact bytes and metadata are verified through the caller's
  active transaction connection. A global, project, and run chain created in one
  outer transaction is visible without a second metadata connection; ordinary
  committed reads still use a short-lived read-only connection;
- records without the versioned snapshot document are not promoted to trusted
  authority.

Project activation is atomic: only a project-scoped snapshot belonging to the
same project can become `project.active_config_id`. Cross-project and wrong-scope
activation is rejected. Snapshot rows are never mutated in place. Run creation
requires a validated run snapshot; existing run snapshots continue to bind their
recorded parent identities even after a project activates a newer version. A
run's configuration identity is fixed at creation; the persistence API exposes no
authority-changing update.

## State paths

| Item | Selection |
| --- | --- |
| State database | `forksync doctor --state PATH`, `$FORKSYNC_STATE`, or `~/.local/state/forksync/state.db` |
| Artifact root | `<state directory>/artifacts` by default |
| Global configuration | `forksync doctor --config PATH`, `$FORKSYNC_CONFIG`, or `~/.config/forksync/config.toml` |

`forksync doctor` never creates a missing state database and never migrates a
newer or incompatible database. It reports observed schema/configuration facts
and explicit unproven runtime obligations, returning exit code `3` while the
runtime and later product obligations remain unproven.

## Verification

```sh
PYTHONPATH=src python -m unittest tests.unit.test_config -v
PYTHONPATH=src python -m unittest tests.unit.test_cli -v
```

The complete S00 gate and evidence requirements are documented in
`docs/architecture.md`.
