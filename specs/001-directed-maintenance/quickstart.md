# Quickstart: Directed Maintenance Validation Guide

Runnable proof scenarios for `specs/001-directed-maintenance`. This guide defines how each
scenario is executed and what decisive outcome is required. Synthetic evidence and real
native evidence are always reported separately (FR-018).

## Operator quickstart: first update from a prepared fork

One-time installation in the selected Python environment (Python >= 3.15):

```sh
python -m pip install --editable ~/git/forksync
```

No per-run `PYTHONPATH`, interpreter flag, environment export, coordinator script, hand-written JSON,
archive copy or separate init step is needed. From a clean prepared fork checkout root:

```sh
cd ~/git/opencode
forksync directed run --target <unambiguous-local-commit-abbrev>
```

`--target` accepts an unambiguous local commit abbreviation and resolves/pins its full commit
before showing the plan. If this repository has no retained approved settings yet, ForkSync asks
once for a trusted settings source (an existing directed config JSON path or a prior checkout with
approved directed state); `--settings-source PATH` supplies that choice directly. The selected
executable, profile, effective role bindings, configuration files, validation environment and
limits are validated and then retained locally so the old checkout/source may go away.

The concise plan shows the exact baseline (`U0`, current clean branch tip `F0`), full endpoint and
target (`E=T=target`), separate local destination (default `forksync/maintenance`; use
`--destination` to choose another unused/at-`F0` branch), roles, limits, validation authority and
recipe, reused settings and F0 evidence, and the full tracked Contract/Keepers/Seams validation
scope. Confirm with `y`; `--yes` is explicit noninteractive approval. Without approval nothing
starts. Ambiguous merge bases or missing choices are shown rather than guessed. The source branch
is left intact.

If no complete verified evidence for this exact `F0`, commit tree and `script/n.py` recipe is
already retained (or supplied with `--f0-evidence ZIP`), ForkSync runs the approved native F0
measurement after plan approval and retains its commit, tree, recipe, exit, completion and cleanup
evidence. Foreground output and `forksync directed status` report the live measurement and its
retained `progress.log` path. An incomplete measurement blocks migration and is never replayed. A
complete nonzero measurement requires an explicit named repair, for example
`--mandatory-repair "Fix the named F0 defect before final ACCEPT."`; it is not an automatic waiver.

### Pre-batch measurement recovery versus batch resume

Before a batch exists, `forksync directed resume --run-id ...` does not apply. Inspect
`forksync directed status`:

- A live measurement reports `operation=measurement` and its progress log. Wait for completion or
  press **Ctrl+C once** in the foreground run.
- A conclusively stopped incomplete measurement reports `DIRECTED_MEASUREMENT_INCOMPLETE` with
  `recoverable: true` and authoritative exit, lane-cleanup and workspace proof. Supply a verified
  exact F0 receipt with `--f0-evidence ZIP`, or explicitly authorize a fresh attempt after that
  stopped attempt (prior evidence is preserved in `measurement_history` and its retained
  directory):

  ```sh
  forksync directed run --target <same-unambiguous-commit-abbrev> --recover-measurement
  ```

  The same explicit `--recover-measurement` choice can accompany `directed init --config ...` to
  abandon a conclusively stopped pre-batch measurement before an explicit batch.
- Unknown writers, missing exit evidence, lingering lane groups or changed workspace identity are
  a `DIRECTED_MEASUREMENT_UNRESOLVED` HOLD. Neither `--recover-measurement` nor a replacement
  `--f0-evidence` ZIP clears unknown writers; keep the checkout exclusive and inspect the retained
  log before doing anything else.

After a batch has been created, use batch resume instead:

```sh
forksync directed status
forksync directed resume --run-id <batch-id>
```

Never start a second writer or re-run an ambiguous invocation. The status `next_action` and
progress log name the retained evidence and actionable next step.

## Prerequisites
- Python ≥ 3.15 (`pyproject.toml`), git ≥ 2.40. The controller uses the standard library.
- Use local packaging tools only where their behavior changed; retain sufficient installed-package evidence for unchanged instruction resources.
- Target changed public-path controls, then run `PYTHONPATH=src:. python3 -m unittest discover -s tests/directed -t . -v` once with live opt-ins disabled. Include affected reused-mechanism tests; preserve existing baseline outcomes and skips. Unrelated legacy environment/runtime pins are not a delivery gate.

## A. Synthetic public-path scenarios (`tests/directed/`, fake native client)
Fixture: real git repo with U0/F0/E/T and a textual conflict
(`tests.support.git_fixture` pattern + `tests/support/directed_fixture.py`),
real `RepositoryLock`/SQLite/receipts, scripted fake native client whose
IMPLEMENT turn actually edits files and whose ACCEPT turn returns scripted
envelopes. A tiny fake recipe emits raw native-shaped execution receipts,
logs and actual exits, with no mandatory framework test grammar, AST declaration
shape or per-test inventory.
| # | Scenario | Decisive assertion |
|---|---|---|
| A1 | Happy path, conflicted draft | destination CAS F0→final, parent==E, tree==tested==reviewed; `accepted_state` updated; next init defaults to the new pair |
| A2 | Mechanical-only (`skip_implement:true`, clean draft) | full validation + final ACCEPT still run; if FINDINGS, IMPLEMENT runs despite initial skip |
| A3 | Intermediate-purpose PASS | zero ref movement; gate blocker names purpose |
| A4 | Stale PASS after repair | old verdict cannot promote new commit |
| A5 | FINDINGS loop | findings verbatim in next IMPLEMENT batch-state; addressed is not closed; explicit independent closure on repaired exact candidate; omitted previous finding blocks; stale or mislabelled final purpose cannot promote |
| A6 | Plan-only / missing envelope IMPLEMENT | turn incomplete HOLD; completed attributable edits retained as checkpoint, never promoted |
| A7 | Previous-turn ACCEPT text | rejected as current-turn result (port of `test_prior_turn_cannot_satisfy_current_request`) |
| A8 | Lost prompt ack (fake records message, raises) | resume reconciles same `prompt_message_id`; prompt count == 1; apparent absent history+idle while delayed POST can still admit must HOLD, no second prompt |
| A9 | Interrupt ack, writer still active | no checkpoint, no rollback, HOLD; retain batch instance/database, reconcile previous writer before resuming; checkpoint only attributable completed work |
| A10 | Unknown work at rollback | operator file preserved byte-exact; HOLD (port of `test_rollback_restores_attribution_and_holds_unknown_work`) |
| A11 | Crash after destination CAS (raise after CAS, before record) | restart completes only that promotion effect; ref moved exactly once |
| A12 | Ref observations old / intended / third | retry-without-claim / complete / HOLD-preserved (ports of the three M2 recovery cases) |
| A13 | Cumulative consumption | abandoned attempt + resume + model replacement retain counters; measurement-only passes former ceilings; explicit cap exhausts before new dispatch; no lost-effect replay |
| A14 | Validation green | complete exit 0 promotes (with all other gates) |
| A15 | Complete permitted inherited red | frozen permission + exact independent supported red assessment with applicable reference evidence permits promotion with exit still 1 |
| A16 | Forbidden or unresolved red | policy off, absent red assessment, inapplicable/missing reference or reviewer-reported missing mandatory evidence/failure: zero advancement; corrected review of unchanged candidate may reuse its sufficient receipt |
| A17 | Incomplete execution / unknown cleanup / lost exit / drift | missing or contradictory operational records, empty/missing pending accounting, unresolved child/server cleanup, incomplete required invocation or stale source/recipe block; no replay while writer unresolved |
| A18 | Protected-path edit by IMPLEMENT | checkpoint HOLD; protected bytes unchanged in product tree |

Add controls to A1/A11/A12: a second real synthetic batch starts from the
recorded new accepted pair without moving the old source branch; crash during
init, work-branch activation, native/session launch, shape and safe return
checkout resumes or gives a precise HOLD, without replaying an ambiguous
write. A3 must reject a self-reported final result from an intermediate
invocation. A18 includes frozen validation authority, input-copy tampering and refusal of a legacy mutating command on a directed-owned repository.

Expected: `PYTHONPATH=src:. python3 -m unittest discover -s tests/directed -t . -v`
executes nonzero tests with all supported synthetic scenarios passing. The
historical indistinguishable concurrent-writer control stays explicitly
skipped under the exclusive-checkout premise. Live-gated skips carry no
native compatibility evidence.
Destination advancement occurs only in the explicitly authorized positive
paths (including A14); every negative case asserts exact unchanged ref.
Retain original native and Git regression controls.

## B. Native runtime (optional diagnostics, not admission authority)

Select the independent executable outside the maintained checkout and the existing authorized native profile. `opencode --tls-ca-mode=bundled debug paths` reports the actual native paths; no managed service is required. Pin the executable hash/version and explicit `runtime.profile` paths. Keep the same native data/state/cache roots (including refresh locks), with private instance config and TMPDIR. Other projects can use the same profile. ForkSync verifies its own listener, exact open database, session and job inventory, process family and authenticated idle PTY helper. Do not copy credential stores or configure/login to a managed service.

Optional `forksync directed probe --config <directed.json> --checkout <path> --json` can diagnose native problems with retained evidence and clean shutdown. Do not run it merely to create a PASS receipt. Actual native session/role/model readback, attributed turn and writer reconciliation apply on real dispatch. The observed standalone-profile turn is recorded in coordination.md; it is not evidence of full product engineering or ACCEPT.

### Releasing an unaccepted batch (only with explicit authorization)

Read `forksync directed status --checkout "$checkout" --json`. Confirm the exact current ID, unchanged destination and clean work checkpoint. Resolve any earlier pending operation through its original recovery path. Leave other OpenCode services running. Resolve only ForkSync-owned writers.

```sh
forksync directed retire --checkout "$checkout" --run-id "$batch_id" --reason "$operator_reason" --json
```

If retirement is pending, reconcile the reported blocker and repeat that exact command. Preserve unknown files and all refs. A stop request alone cannot prove shutdown. Check for `retired/done` and the recorded reason before separately authorizing init. Init keeps the same project, destination and U0/F0, even if no accepted row exists. Omit instruction overrides to use IMPLEMENT v4 and ACCEPT v2. No model, validation or promotion runs during retirement.

## C. First real migration (product usefulness, SC-005)
### Repeat maintenance

Use this after an accepted green update with the checkout clean at that tip. The target must be a locally available full commit ID descending from the accepted upstream. Supplying scope authorizes local delivery after the normal gate. Include any mandatory baseline repair in this text. When a verified correction already exists, pass its engineering note with `--engineering-context PATH` so both roles can reuse the evidence.

```sh
forksync directed run --checkout "$FORK_CHECKOUT" --target "$TARGET" --scope "$APPROVED_SCOPE"
```

The controller uses the accepted batch's profile, effective role bindings, executable, configuration, validation settings and limits. It reads the tracked knowledge and recipe at the accepted fork. It creates a new work branch and starts IMPLEMENT. No new JSON, archive transfer or separate init is required. For changed settings, additional reference inputs, exceptions, a different interval policy or a nonzero baseline result, use explicit configuration.

If interrupted, inspect `forksync directed status --checkout "$FORK_CHECKOUT"`. For a recoverable repeat batch use `forksync directed resume --checkout "$FORK_CHECKOUT" --run-id "$BATCH_ID"`. Repeating run with a new target cannot replace unresolved work. Retiring another batch remains a separate operator decision.

### Choosing the first independent update

Start from the latest accepted pair. Choose a wanted target T and normally use E = T. Inspect the actual diff, fork overlap and structural moves before freezing it. Around ten adjacent commits can be a useful first comparison. Select an earlier E only for a demonstrated feasibility reason or separate product value. Avoid turning every ten commits into a separate acceptance cycle.

**When another update is on HOLD**, check status before starting. A pending prompt can still have writers. A job message can also mean the observation deadline expired. Check the owned session and descendant jobs and reconcile the original intent. Resume can dispatch further work and promote an eligible result. It has no reconcile-only switch. To change targets, follow [explicit retirement](#releasing-an-unaccepted-batch-only-with-explicit-authorization) after reconciliation. Verify the accepted pair, worktree and new configuration before init. The [operator handoff](plan.md#first-independent-cycle-2026-12-16) separates this transition from the first independent run.

ForkSync should handle the internal steps, focused checks and repair of findings. Run the full applicable profile at final readiness and repeat only when the evidence is invalidated. Correct target recipe drift under frozen obligations and retain actual reference and final recipe identities. No mandatory semantic budget applies.

### Running and recovering a batch

Prerequisites (operator-owned, not controller development blockers):
complete exact F0 measurement and operator-approved admission scope for the chosen pair, and the operator-selected executable/profile (B). FR-011 permits bounded repair-and-maintenance admission with an explicitly named mandatory F0 repair, never an automatic waiver. No mandatory probe PASS or E/T archive merely because inherited red is permitted. Supply endpoint evidence where the authority or a material claim requires it. Missing evidence needed for actual acceptance remains blocking. Do not rerun sufficient retained evidence or require machine-enumerated tests; the real ACCEPT must examine changed behavior, resolve named mandatory work and account for observed failures.
Keep the maintenance checkout exclusive to the controller and its admitted
writer, including during HOLD whenever an unresolved operation may still
write. This premise provides neither OS containment nor detection of an
indistinguishable unauthorized concurrent write.

From the ForkSync source checkout, use these commands according to the current state. For a fresh update, initialize once and then run. For an existing batch, check status first. A HOLD ends the controller invocation. The native job may still be running. Resolve the recorded cause before resume, which can continue through delivery. Never start a second writer to fix the same checkout.

```sh
PYTHONPATH=src:. python3 -m forksync directed init --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

Only after init reports a prepared batch (exit 1), start the run.

```sh
PYTHONPATH=src:. python3 -m forksync directed run --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

For an existing batch, observe without dispatching work.

```sh
PYTHONPATH=src:. python3 -m forksync directed status --checkout "$FORK_CHECKOUT" --json
```

To continue the same authorized update after reconciliation, use the original configuration.

```sh
PYTHONPATH=src:. python3 -m forksync directed resume --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" --json
```

If the interval is unsuitable, preserve the original checkout and session. Retirement requires the exact batch ID, an explicit reason, reconciled effects, a clean checkpoint and verified writer shutdown. Do not change a frozen endpoint in place. See [FR-019](spec.md) and the [CLI contract](contracts/cli.md).

When new engineering evidence calls readiness into question, supply it once on the same batch in place of plain resume.

```sh
PYTHONPATH=src:. python3 -m forksync directed resume --config "$DIRECTED_CONFIG" --checkout "$FORK_CHECKOUT" \
  --run-id "$batch_id" --engineering-context "$note" --json
```

The note is plain UTF-8. Resubmitting identical bytes is safe. The controller reconciles existing effects and checkpoints attributable work before reassessment. Read the [CLI contract](contracts/cli.md#engineering-evidence-and-progress) for dispatch, CAS and terminal-state behavior. Watch stderr or the retained batch progress log. JSON stdout remains a single result.

### Stop and check release

Watch the foreground `run` or `resume` terminal. The elapsed clock starts with this invocation. A waiting line may repeat the last observation. Press **Ctrl+C once** and leave the terminal open through the release report. From a second terminal, `forksync directed interrupt --checkout "$FORK_CHECKOUT" --json` can signal a verified active controller. Exit 0 from that command confirms signal delivery only.

- **Work stopped** means the controller verified release within its observation boundary. Check the separate runtime field for shutdown or a retained idle runtime. Inspect the pending effect and next action. Use the same authorized `directed resume` command above when ready. A missing terminal record can still HOLD.
- **Still running or unknown** means keep the checkout exclusive. Use `directed status` and the batch progress log. Inspect the owned session and descendant job inventory or the recipe's retained stderr, exit and lane cleanup evidence. Preserve unknown work and reconcile the cause before continuing. Once the controller exits, `directed interrupt` cannot reach detached work. Leave your other OpenCode sessions and service running.

A stop does not retire a batch. A completed destination update remains accepted even when checkout return needs resume. See the [release fields](contracts/cli.md#foreground-run-and-resume) and [disposable measurements](research.md#t031-disposable-foreground-verification-2026-12-16).

Initialization returns exit 1 when prepared.
Run and resume return exit 0 on accepted completion and exit 3 on HOLD. Success = destination at the independently accepted
endpoint-parent commit after full-profile validation and fresh final ACCEPT,
with all turns/checkpoints/receipts/consumption recorded and no bespoke
operator scripts. A justified HOLD demonstrates safety but does **not**
satisfy SC-005. Record hands-on interventions (FR-018).
