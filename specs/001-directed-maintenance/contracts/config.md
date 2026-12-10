# Contract: Directed Configuration (`directed.json`)

Operator-owned file **outside** the maintained checkout. Unknown fields are
rejected (same discipline as `load_project_inputs`). Everything below is
frozen into batch authority at `init`; resume with a different file is HOLD
unless the only difference is an explicit `--replace-model` amendment.

## Schema
```json
{
  "schema_version": 1,
  "project_id": "opencode",
  "checkout": "/absolute/path/to/maintenance-checkout",
  "accepted_upstream": "<U0 oid>",
  "accepted_fork": "<F0 oid>",
  "endpoint": "<E oid, strict descendant of U0>",
  "ultimate_target": "<T oid, optional; defaults to endpoint>",
  "original_branch": "main",
  "destination_branch": "forksync/maintenance",
  "work_branch": null,
  "knowledge": {
    "contract": "docs/fork/contract.md",
    "keepers": "docs/fork/keepers.md",
    "seams": "docs/fork/seams.md"
  },
  "validation": {
    "recipe": "script/n.py",
    "environment": {"BASH_BIN": "/abs/bash"},
    "timeout_seconds": 7200,
    "policy": {
      "reference_receipts": [
        {"id": "f0-full", "path": "/abs/receipt-archive.zip", "sha256": "<hex>", "candidate_commit": "<F0>"}
      ],
      "approved_exclusions": [
        {"command_id": "packages-core", "reason": "operator-approved scope note"}
      ]
    }
  },
  "runtime": {
    "executable": {"path": "/abs/opencode", "sha256": "<hex>", "version": "<ver>"},
    "config_dir": "/abs/opencode-config",
    "config_files": ["opencode.json"],
    "auth_file": null,
    "bash_action": "bash",
    "implement": {"agent": "Build", "provider_id": "opencode-go", "model_id": "muse-ember-1.1-free", "variant": "max"},
    "accept": {"agent": "Plan", "provider_id": "opencode-go", "model_id": "muse-ember-1.1-free", "variant": "max"},
    "limits": {"startup_seconds": 20, "request_seconds": 30, "turn_seconds": 1800, "shutdown_seconds": 10, "quiescence_seconds": 120, "max_prompt_bytes": 131072, "max_response_bytes": 2097152}
  },
  "instructions": {
    "implement": {"path": "<packaged default>", "sha256": "382b5714b40a3727ccd00c1979c9e07c2da607613f4667a741f5bef943a240de"},
    "accept": {"path": "<packaged default>", "sha256": "e4fb4fbb15a1279e186d8377d3e354efe50c8a0646cf8aa4d64a797779de4e73"}
  },
  "agent_input_relpath": "node_modules/.forksync-inputs/batch-state.json",
  "skip_implement": false,
  "limits": {"max_model_turns": 12, "max_validation_runs": 6, "max_active_seconds": null}
}
```

## Validation rules (init, fail-closed HOLD/SecurityViolation)
- OIDs are exact 40/64-hex; `verify_endpoint_interval` ancestry must hold;
  U0 ancestor-of F0 and U0 != F0 (`verify_admission` re-checks every operation).
- Checkout is an ordinary checkout (`inspect_repository_layout`); config
  checkout, lock layout, and repository checkout must agree.
- Knowledge paths are repo-relative, tracked at F0, regular UTF-8 files;
  snapshots taken from F0 blobs, hashed, frozen. Missing/ambiguous = HOLD.
- `validation.recipe` rules are those of `prepare_validation` (regular
  tracked `.py` at F0; no silent fallback from an explicit invalid path).
  `environment` keys obey `prepare_validation` restrictions (no PATH/HOME/
  PYTHON*/GIT_* authority overrides). Prepared **metadata**
  `{baseline, recipe, blob, sha256, argv, command}` is copied into frozen
  authority and hashed independently — `verify_validation` checks bytes
  against supplied metadata, so the metadata itself is protected by the
  batch hash + controller-originals check (FR-003).
- Executable path absolute + outside checkout; `verify_executable` must
  match sha256/version (also re-verified per runtime start).
- Role bindings: agent/provider/model/variant non-empty strings; same model
  for both roles is permitted. Agent names are **not** assumed — the probe
  confirms them against the selected executable.
- `agent_input_relpath` must resolve inside the checkout, below an ignored
  directory (verified with `git check-ignore` / observation at init and
  before each dispatch); otherwise HOLD.
- Instruction paths default to packaged copies (`directed/instructions/`);
  any override must be a regular file outside the product tree whose sha256
  equals the configured value.
- Limits are positive; `max_model_turns`/`max_validation_runs` are required
  (explicit operator budget, FR-016); `max_active_seconds` optional.
- Reference receipts: regular files, sha256 + candidate binding verified at
  init; they are correlation inputs only, never waivers (FR-011).
