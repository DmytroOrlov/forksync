# Contract: Full-Profile Validation Observation and Dispositions

## Controller run (FR-010)
For the exact shaped final candidate only: verify workspace is the clean
candidate (head/tree/branch) before and after (`GitRepository.observe`);
`verify_validation` byte-checks the frozen recipe copy; run the frozen
prepared `argv` directly with `cwd=<checkout>`, stdin DEVNULL, file-backed
stdout/stderr (no pipeline, no exit masking), timeout from frozen
`validation.timeout_seconds` (no controller-imposed 10-minute cap; operator
value required). `interrupted`/timeout leaves `exit_code=null` or
process-group-uncertain = incomplete. Raw stdout/stderr and the emitted ZIP
archive are retained as immutable receipt files (sha256 + byte counts, no
64 KiB evidence cap).

The recipe's stdout must contain exactly one existing `.zip` archive path
line; zero or multiple candidate paths = incomplete observation.

## Archive extraction (minimum correlation, FR-012)
Read only `receipt.json` and `commands.json` from the archive (zip members
validated: no absolute/`..` paths; other members are retained unopened).
Cross-checks, all fail-closed to *incomplete*:
- `receipt.source.head == candidate_commit` and `receipt.source.tree == candidate_tree`
- `receipt.recipe_sha256 == frozen recipe sha256`
- `receipt.exit == controller child exit_code` (null child exit = incomplete)
- every `commands[]` record has integer `exit`; `receipt.pending` empty
- selected commands = records with `kind != "setup"`; count ≥ 1 (zero = incomplete)
- `receipt.exclusions[]` and `receipt.baseline_exclusions[]` retained verbatim in the observation

Failure identity = command record `id` where
`exit != 0 or ok == false or test_ok == false`. Recorded observation:
```json
{"receipt_id": "...", "candidate_commit": "...", "candidate_tree": "...",
 "exit_code": 1, "execution_complete": true, "selected_commands": 47,
 "failures": ["packages-core", "app-components", "app-e2e"],
 "exclusions": [{"lane": "...", "status": "NOT_RUN_GUI", "reason": "..."}],
 "baseline_exclusions": [{"lane": "...", "file": "...", "titles": ["..."], "reason": "..."}],
 "archive_sha256": "...", "stdout_sha256": "...", "stderr_sha256": "..."}
```
`exit_code != 0` with `execution_complete=true` is **complete red**, a
distinct state from incomplete. The native exit is never rewritten
(policy-permitted acceptance records the real nonzero exit alongside).

## Disposition validity (mechanical half; ACCEPT owns semantics)
A disposition `{receipt_id, command_id, kind, reference_receipt_id}` is
mechanically valid iff:
1. `command_id` ∈ candidate receipt `failures`;
2. kind `inherited_preexisting`: same command failed in the referenced
   reference receipt (its `commands.json`) **or** appears in its
   `baseline_exclusions` with matching `lane`; reference receipt candidate
   binding matches its frozen binding;
3. kind `policy_excluded`: `command_id` ∈ frozen
   `validation.policy.approved_exclusions` with a reason, and (if it appears
   in the candidate receipt `exclusions[]`) the records do not contradict;
4. the exact candidate's ACCEPT result lists this disposition in
   `validation_dispositions` (its semantic applicability judgment).

Gate rule: any failure without a valid disposition, any gap in
`failures/exclusions/selected`, or `execution_complete=false` blocks
promotion. An ACCEPT `pass` cannot override this; missing mandatory
evidence is not an inherited failure. Agents may run focused native checks
through the same frozen recipe during their turns; only the controller run
above counts for promotion.
