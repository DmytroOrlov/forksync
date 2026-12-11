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
  "accepted_upstream": "<U0 oid, optional after first accepted batch>",
  "accepted_fork": "<F0 oid, optional after first accepted batch>",
  "endpoint": "<E oid, strict descendant of U0>",
  "ultimate_target": "<T oid, optional; defaults to endpoint>",
  "destination_branch": "forksync/maintenance",
  "work_branch": null,
  "knowledge": {
    "contract": "docs/fork/contract.md",
    "keepers": "docs/fork/keepers.md",
    "seams": "docs/fork/seams.md"
  },
  "validation": {
    "authority": "docs/fork/validation.md",
    "recipe": "script/n.py",
    "environment": {"BASH_BIN": "/abs/bash"},
    "timeout_seconds": 7200,
    "policy": {
      "allow_inherited_preexisting": true,
      "reference_receipts": [
        {"id": "f0-full", "path": "/abs/f0-archive.zip", "sha256": "<hex>", "candidate_commit": "<F0>", "candidate_tree": "<F0 tree>"},
        {"id": "e-full", "path": "/abs/e-archive.zip", "sha256": "<hex>", "candidate_commit": "<E>", "candidate_tree": "<E tree>"}
      ],
      "qualification": {"accepted_upstream": "<U0>", "accepted_fork": "<F0>", "endpoint": "<E>", "reference_receipt_ids": ["f0-full", "e-full"], "approved_scope": "<operator-approved actual scope and any remaining permitted evidence limits>"}
    }
  },
  "runtime": {
    "executable": {"path": "/abs/opencode", "sha256": "<hex>", "version": "<ver>"},
    "config_dir": "/abs/opencode-config",
    "config_files": ["opencode.json"],
    "auth_file": null,
    "shell_action": "shell",
    "implement": {"agent": "build", "provider_id": "opencode-go", "model_id": "muse-ember-1.1-free", "variant": "max"},
    "accept": {"agent": "plan", "provider_id": "opencode-go", "model_id": "muse-ember-1.1-free", "variant": "max"},
    "limits": {"startup_seconds": 20, "request_seconds": 30, "wait_seconds": 1800, "shutdown_seconds": 10, "quiescence_seconds": 120, "max_prompt_bytes": 131072, "max_response_bytes": 2097152, "max_message_pages": 50, "max_message_entries": 10000, "log_tail_bytes": 65536}
  },
  "instructions": {
    "implement": {"path": "<packaged default>", "sha256": "382b5714b40a3727ccd00c1979c9e07c2da607613f4667a741f5bef943a240de"},
    "accept": {"path": "<packaged default>", "sha256": "e4fb4fbb15a1279e186d8377d3e354efe50c8a0646cf8aa4d64a797779de4e73"}
  },
  "skip_implement": false,
  "limits": {"max_model_turns": 12, "max_validation_runs": 6, "max_active_seconds": null}
}
```

## Validation rules (init, fail-closed HOLD/SecurityViolation)
- OIDs are exact 40/64-hex; `verify_endpoint_interval` ancestry must hold;
  U0 ancestor-of F0 and U0 != F0 (`verify_admission` re-checks every operation).
- Checkout is an ordinary checkout (`inspect_repository_layout`); config
  checkout, lock layout, and repository checkout must agree.
- The operator reserves the checkout for the controller and its admitted
  writer for as long as an unresolved operation may write, including during
  HOLD. This premise provides neither OS containment nor detection of
  indistinguishable unauthorized concurrent writes.
- Knowledge and validation-authority paths are repo-relative, tracked at F0,
  regular UTF-8 files; snapshots taken from F0 blobs, hashed, frozen. Include
  applicable Constitution and repository instructions as accepted authority;
  preserve the actual governing candidate instructions separately. The
  Constitution is mandatory. A root `AGENTS.md` present at F0 is frozen and
  protected exactly; a root `AGENTS.md` intentionally absent at F0 stays
  absent — no placeholder authority document is manufactured, and a candidate
  addition is an unauthorized protected-path change. Missing or ambiguous
  required authority = HOLD. The maintained checkout and destination
  must initially identify F0; after acceptance use the recorded accepted pair
  (explicit values must agree), not the historical original branch.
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
- Role bindings use the native OpenCode agent IDs `build` and `plan` for the
  roles shown. Both roles may use the same model. The probe confirms the
  configured bindings against the executable. Session creation, recovery and
  dispatch require exact ordered permission readback.
- The selected exact instruction pair uses
  `node_modules/.forksync-inputs/batch-state.json`. Use that single locator
  for this pair; verify its parent is ignored, has no tracked/unknown content
  collision and resolves within the checkout without symlink traversal. A
  different project locator requires an approved matching instruction version,
  not a contradictory second locator in a footer. Do not require this layout
  for every project.
- Instruction paths default to packaged copies (`directed/instructions/`);
  any override must be a regular file outside the product tree whose sha256
  equals the configured value.
- Limits are positive; `max_model_turns`/`max_validation_runs` are required
  (explicit operator budget, FR-016); `max_active_seconds` optional.
- Reference receipts: regular files, hashes and exact candidate commit/tree
  verified at init, in the recipe's original native shape. Required lanes
  and exclusions are derived at freeze from the frozen recipe's own
  declarations; approved tool identities are taken from the qualified F0
  reference receipt. They are correlation inputs only, never waivers.
  Operator qualification must bind the actual starting pair, E and applicable
  references/approved scope; absent material qualification blocks a real
  dispatch or promotion. Exact unchanged exclusions remain in frozen recipe,
  authority and receipt, not a second lane blacklist in config.
  A target receipt is future context unless the operator independently
  qualifies its inventory for E and lists its ID under the optional
  `qualification.endpoint_applicable_reference_ids`. F0 and applicable
  endpoint evidence are required even when other target receipts are supplied.
- Map the native limits to existing `project_inputs.Limits` by its actual field
  names; `quiescence_seconds` is a separate directed observation bound. The
  turn deadline and budget are cumulative, never renewed by observation chunks.
- `skip_implement` applies only to an explicitly requested initially clean
  draft; any FINDINGS must dispatch IMPLEMENT. It never skips final review.
- Copy the approved packaged instruction resources into frozen inputs; include
  them in the installed package (`pyproject.toml` package data). The experimental
  files in docs retain exact historical provenance, not a second runtime owner.
