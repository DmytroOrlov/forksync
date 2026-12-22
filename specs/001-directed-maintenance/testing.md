# Testing directed maintenance

[Documentation index](../../docs/README.md) · [Operator guide](quickstart.md) · [Acceptance criteria](spec.md#measurable-outcomes)

## Prerequisites

Run development commands from the ForkSync source root on macOS with
[the project environment installed](quickstart.md#operator-quickstart-first-update-from-a-prepared-fork).
Follow [AGENTS.md](../../AGENTS.md). In **every development shell**, unset
both Telegram variables before running any command. Use dummy values only
with a stubbed transport. Keep live profile checks disabled for scripted runs.

To check first use and recovery in disposable repositories, run these
public CLI scenarios. They cover approval, a refusal with unchanged refs,
and recovery without duplicate work.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
PYTHONPATH=src:. .venv/bin/python -m unittest -v \
  tests.directed.test_first_run.FirstRunTests.test_fresh_clone_selects_opencode_once_without_a_config_or_previous_journal \
  tests.directed.test_first_run.FirstRunTests.test_refusal_keeps_refs_and_never_measures_or_dispatches \
  tests.directed.test_first_run.FirstRunTests.test_interruption_and_resume_from_frozen_inputs_without_duplicate_work
```

Choose focused tests for the changed behavior and affected shared mechanisms.
For a full directed regression run, use discovery from the same root.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
PYTHONPATH=src:. .venv/bin/python -m unittest discover -s tests/directed -t . -v
```

Report the actual run, failures and skips. Keep prior evidence for unchanged
package resources and historical runtime pins. Scripted sessions establish
controller behavior. Native compatibility and real product usefulness need
separate evidence.

## Related regression tests

Select the suites that cover the behavior you changed. Only the first
module below runs under discovery rooted at `tests/directed`.

| Module | When to run it |
|---|---|
| [Native probe](../../tests/directed/test_native_probe.py) | Profile selection, process ownership or probe cleanup changes. Scripted checks run by default. The live test sends model requests and requires explicit approval and both live probe variables. |
| [Validation recipe](../../tests/unit/test_validation_recipe.py) | Changes to the shared recipe, frozen inputs, invocation arguments or overrides. |
| [Session protocol](../../tests/runtime/test_session_protocol.py) | Changes to session identity, prompt attribution or terminal observations. |
| [Git draft engine](../../tests/git/test_draft_engine.py) | Changes to the net fork delta, conflict stages or draft construction. |

To run all four modules with live requests disabled, use the project environment.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
PYTHONPATH=src:. .venv/bin/python -m unittest -v \
  tests.directed.test_native_probe tests.unit.test_validation_recipe \
  tests.runtime.test_session_protocol tests.git.test_draft_engine
```

## Synthetic public-path scenarios

The [fixture](../../tests/support/directed_fixture.py) creates a disposable
Git repository with U0/F0/E/T and optional conflicts. It uses the real
repository lock, SQLite journal and receipts. A scripted native client makes
edits in IMPLEMENT and returns controlled decisions in ACCEPT. A tiny fake recipe emits raw native-shaped execution receipts,
logs and actual exits, with no mandatory framework test grammar, AST declaration
shape or per-test inventory.

| # | Scenario | Decisive assertion |
|---|---|---|
| A1 | Happy path, conflicted draft | destination CAS F0→final, parent==E, tree==tested==reviewed; `accepted_state` updated; next init defaults to the new pair |
| A2 | Mechanical-only (`skip_implement:true`, clean draft) | readiness review precedes full validation and final ACCEPT. FINDINGS still dispatches IMPLEMENT |
| A3 | Intermediate-purpose PASS | zero ref movement; gate blocker names purpose |
| A4 | Stale PASS after repair | old verdict cannot promote new commit |
| A5 | FINDINGS loop | findings verbatim in next IMPLEMENT batch-state; addressed is not closed; explicit independent closure on repaired exact candidate; omitted previous finding blocks; stale or mislabelled final purpose cannot promote |
| A6 | Plan-only / missing envelope IMPLEMENT | turn incomplete HOLD; completed attributable edits retained as checkpoint, never promoted |
| A6a | Unknown finding after an attributable edit | HOLD preserves the report and checkpoint. A fresh valid response, independent readiness, complete validation and final ACCEPT are required for promotion. See [the regression](../../tests/directed/test_findings_loop.py). |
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

### Roadmap Part 1

[Git navigation](../../tests/directed/test_git_evidence.py) uses real disposable Git objects with 1,208 upstream paths, 666 fork paths and 64 shared paths. Check the pre-repair snapshot against its own pins, then the repaired delta. [Review evidence](../../tests/directed/test_review_evidence.py) covers grouped proposals, fresh clone inheritance, a late required repair, original-ID follow-up, scheduled versus actual execution, masked child status and v5 resume. These scripted observations exercise controller decisions. They cannot qualify a real sender or predict reviewer judgment.

**Local verification against d9833bf plus Part 1.** Python 3.15.3 discovery ran 314 directed cases in isolated groups of up to four, with nine processes. The first pass had 307 passes, two documented skips and five failures. Two red-assessment corrections exposed a missing `findings` key in report-only follow-up. Preserve linked evidence across correction and handle absent finding IDs. Three timing-sensitive cases passed serially without changed deadlines (F0 recovery, terminal idle stop and readiness transport retry). The serial check passed all eight cases including both corrected assessments, both additional witness cases and the original repair control. Combined coverage was 314 passes and two skips across 316 distinct directed cases. The three shared modules outside directed discovery passed 36/36.

### Scenario addendum

For A1, A11 and A12, a second disposable batch starts from the
recorded new accepted pair without moving the old source branch; crash during
init, work-branch activation, native/session launch, shape and safe return
checkout resumes or gives a precise HOLD, without replaying an ambiguous
write. A3 must reject a self-reported final result from an intermediate
invocation. A18 includes frozen validation authority, input-copy tampering and refusal of a legacy mutating command on a directed-owned repository.

Discovery must execute tests and pass the supported scenarios. The
historical indistinguishable concurrent-writer control stays explicitly
skipped under the exclusive-checkout premise. Live-gated skips carry no
native compatibility evidence.
Destination advancement occurs only in the explicitly authorized positive
paths (including A14); every negative case asserts exact unchanged ref.
Retain original native and Git regression controls.

### Decision qualification on a disposable checkout

The ordinary discovery gate covers scripted sessions. The extra command
below exercises the actual selected executable and supervisor with disposable
settings, a loopback provider and no real provider credentials. It also
tests two simulated contradictory reads at the controller interface, kept
separate from the native behavior cases. Substitute the
absolute path of the approved binary. Keep the two Telegram variables
unset throughout development.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
PYTHONPATH=src:. PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0 \
  FORKSYNC_NATIVE_TEST=/absolute/path/to/opencode \
  .venv/bin/python -m unittest -v tests.directed.native_qualification
```

## Real updates

A real migration requires a separately approved target and scope. Use the
[operator workflow](quickstart.md) and verify the exact delivered commit,
parent, tree and receipt. Include prior attempts, holds, operator effort and
subsequent defects in the [whole-update assessment](../../docs/v0.2-design.md#measuring-product-outcomes-on-real-migrations).
See the [trial index](research.md#trial-index) for recorded outcomes.
