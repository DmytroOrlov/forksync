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
  tests.directed.test_prompt_admission \
  tests.directed.test_first_run.FirstRunTests.test_fresh_clone_selects_opencode_once_without_a_config_or_previous_journal \
  tests.directed.test_first_run.FirstRunTests.test_refusal_keeps_refs_and_never_measures_or_dispatches \
  tests.directed.test_first_run.FirstRunTests.test_interruption_and_resume_from_frozen_inputs_without_duplicate_work
```

[Prompt admission tests](../../tests/directed/test_prompt_admission.py)
inject one active peer at each observed read of an unsent IMPLEMENT,
readiness or final review. They check the original message ID, journal at
POST, validation count and destination. The mixed-session case keeps a
peer job running after both sessions disappear from the active list.
Restart cases cover interruption, lost acknowledgement and old negative
inventories. Git and SQLite are real. The scripted service cannot establish
which sessions a native OpenCode instance reports across services.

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

## Scala controller and process recovery

Run on macOS with GraalVM 25 and a compatible native OpenCode build.
Use absolute executable paths. The test harness creates its own Git
repositories, private profiles and loopback provider. Leave live probes off.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
sbt --batch --no-global testFull
sbt --batch --no-global GraalVMNativeImage/packageBin
export FORKSYNC_NATIVE_TEST="${FORKSYNC_OPENCODE:?set the absolute path to the trusted independent binary}"
export FORKSYNC_SCALA_TEST="$PWD/target/native/forksync-scala"
FORKSYNC_CRASH_CLASSPATH="$(sbt --batch --no-global 'Test/runMain forksync.TestClasspath' |
  sed -n 's/^FORKSYNC_CRASH_CLASSPATH=//p')"
test -x "$FORKSYNC_NATIVE_TEST" && test -x "$FORKSYNC_SCALA_TEST" &&
  test -n "$FORKSYNC_CRASH_CLASSPATH" || exit 1
export FORKSYNC_CRASH_CLASSPATH
PYTHONPATH=src:. .venv/bin/python -m unittest -v \
  tests.directed.test_scala_implement tests.directed.test_scala_delivery \
  tests.directed.test_scala_native_controls tests.directed.test_scala_campaign
```

[ControllerContracts](../../src/test/scala/forksync/DualContractTest.scala)
uses fresh in-memory state or managed Git and file-backed SQLite per case.
The [shared write tests](../../src/test/scala/forksync/WriteContract.scala)
reopen the store and check pending effects independently. The
[process tests](../../tests/directed/test_scala_native_controls.py)
halt a separate test JVM at durable boundaries, including saved terminal
history before writer release and the released checkpoint before Git
staging. Recovery preserves the original message and edit. The packaged
CLI finishes the delivery. The [draft controls](../../tests/directed/test_scala_implement.py)
compare the original merge and activated tree, exercise an incoming
directory collision and check resumed status. The [two-update scenario](../../tests/directed/test_scala_campaign.py)
uses terminal input and a GPT-shaped scripted loopback model to expose the
native patch tool. It checks every intermediate tree, preservation of a
deliberately absent instruction file and the second starting pair.
Only the test classpath includes the crash controller. Regenerate
the classpath after compiling changes. The classpath can point at versioned
sbt background job jars. The focused package test needs a public Node binary
on PATH in addition to the interpreter. The last-inventory fault injects a
peer only after the prepared cursor read and serves a recursive job on two
restarts. The store, native server, other HTTP operations and locks are real.

The Provided case cancels in the ordinary aggregate without an external
fixture. The Python harness owns a separate disposable checkout, holds its
real lock and passes `FORKSYNC_PROVIDED_CHECKOUT` to a forked test runner.
It checks the bytes and continued ownership, then releases the lock and
requires precisely the borrowed-lock assertion to fail. The Scala reader
only observes that checkout. Never supply an operator checkout.

### Disposable scale measurement

With the native exports above, run the opt-in workload separately from
other builds. It reports cumulative wall time at stderr milestones,
Git command counts through a PATH shim, logical bytes after each operation,
input hashes and the CLI's maximum resident set size. It also checks
the binary object, five-commit chain length, provider count, full run
count and two completed resumes. Point `FORKSYNC_SCALA_TEST` at another
locally built ForkSync executable to compare revisions.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
PYTHONPATH=src:. .venv/bin/python -m unittest -v tests.directed.scala_workload
```

### Cross-revision controls

The [Scala journal controls](../../tests/directed/test_scala_compatibility.py)
use the same isolated profiles and loopback provider. Build the previous CLI
in a disposable directory from a local archive of `49f0b20` using
`sbt --batch --no-global Universal/stage`. Keep the reviewed executable from
`2ebc9f5` separately. After the exports above run the following command
with those paths.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
export FORKSYNC_SCALA_PREVIOUS=/absolute/path/49f0b20/target/universal/stage/bin/forksync-scala
export FORKSYNC_SCALA_REVIEWED=/absolute/path/2ebc9f5/target/native/forksync-scala
export FORKSYNC_SCALA_BEFORE_BUDGET=/absolute/path/fb7eed9/target/native/forksync-scala
PYTHONPATH=src:. .venv/bin/python -m unittest -v tests.directed.test_scala_compatibility
```

The test kills its own process after reading a committed operation through
a separate SQLite connection. It checks status, repeated resume, immutable
history, conditional destination and independently approved maintenance.
The `fb7eed9` control creates a fresh journal with reverse-order proposals.
Check the original completed HOLD, the current verification failure and
zero additional sends. A second old journal has a readiness pass with no
remaining reservation. It must never launch the full profile. A missing
executable setting skips the corresponding cases.

In the native controls, keep the provider on loopback. The completion
window tests select the Sol tool family and inspect the actual requests
on the way to turn 14. With the same 16 reservations and observations,
readiness can still lead to validation and final acceptance. Continuing
instead must leave the last checkpoint untouched and disclose the
one-reservation shortfall. A technical HOLD with budget left remains a
different failure. These tests do not assess the model's judgment.

## OpenCode engineering and independent acceptance

Follow the [macOS reproduction](../../docs/scala-qualification.md#opencode-capability-qualification)
for an offline, opt-in exercise of the real five references. The public CLI
must detect the uncovered Core conflict before dispatch, let both ordinary
roles read exact historical files and refuse a different revision. Require
both project generators under one approval. Reject a newly created migration
outside the inventory without applying even the allowed changes. The scoped
delivery must bind the live partial-response and existing-database controls
to the final candidate and refuse a green profile missing the stalled response.
Remove each registration separately on disposable copies of the accepted tree.

## Focused recipe evidence

Run `tests.directed.test_recipe_operations` and `tests.directed.test_runtime_sources`
with the scripted setup above. The store runs the issued commands, real assertions
and full archive recipe in disposable Git. Session messages, interruptions and
the pre-CAS fault are scripted. Removing the new freeze marker reproduces
the original environment rejection. Suppressing a contrary child result only
until CAS tests recovery independently. The [OpenCode examples](../../tests/directed/test_runtime_sources.py)
use dispatched prefixes and published focused arguments with constructed
output. They do not execute OpenCode or establish observer behavior.

## Foreground milestones on macOS

On 23 December 2026, the [3B scenario](../../docs/directed-roadmap.md#3b-keep-meaningful-milestones-visible) reproduced the [lost history](../../docs/v0.2-experiment/9b31adad-evidence.md#3b-keep-meaningful-milestones-visible) on `cc972028`. A successful update with two reconstructed histories, a rejection and a repair left just two progress lines. The same scenario now shows the rejected tip, the repair, the second review and which commit reached the local destination.

These are real stderr PTY captures with JSON on a separate stream. The baseline ran from an archive of the commit. Each scenario used a disposable Git repository and SQLite journal, a scripted native service, fixture processes and a local Python recipe. No provider, live profile, real migration or publication was involved. Only progress is shown. Approval text, test instrumentation and some intermediate lines are omitted. Carriage return and erase-line replace the current row. The examples show the surviving logical lines without visual wrapping. Times and object IDs belong to each run.

### Repair and successful delivery

Before, at 80 columns

```text
+0.0s DESTINATION_INIT | Ctrl+C to stop | b-5a47f18911b54e7f9df9cb280bfcd88b
+26.7s Accepted | work stopped | private runtime stopped
```

After, at 38 columns. All 43 discarded frames fit in 37 columns. Each run made five scripted prompt calls and ran one full validation.

```text
+0.0s DESTINATION_INIT | Ctrl+C to stop | b-d0299af77b5e45b7979d32f3c8eb2119
+0.0s Upstream f86886c533..6a2fbbd875 | delivery: series of 2
+0.0s Evidence (Git common dir) | forksync-directed/receipts/b-d0299af77b5e45b7979d32f3c8eb2119
+2.8s Draft checkpoint 61f2bdca16 | conflict paths: 1
+4.0s IMPLEMENT | turn 1 reserved
+4.3s IMPLEMENT | request acknowledged
+5.9s IMPLEMENT reports ready for acceptance
+8.7s Checkpoint saved 2b5b31eeab
+11.1s Delivery history reconstructed | commits: 2 | tip 552f7b22f0
+11.7s ACCEPT readiness | turn 2 reserved
+12.1s ACCEPT readiness | request acknowledged
+12.8s ACCEPT readiness | findings: 1 (1 blocking) | repair requested
+13.1s IMPLEMENT repair | turn 3 reserved
+13.4s IMPLEMENT repair | request acknowledged
+14.6s IMPLEMENT reports ready for acceptance | 1 addressed, pending review
+17.1s Checkpoint saved fa225b469e
+19.3s Delivery history reconstructed | commits: 2 | tip 2aa42912f5
+19.5s ACCEPT readiness reconsideration | turn 4 reserved
+19.9s ACCEPT readiness reconsideration | request acknowledged
+20.7s ACCEPT readiness reconsideration | PASS recorded
+21.4s Validation started | candidate 2aa42912f5
+21.8s Validation complete | exit 0 | candidate 2aa42912f5
+22.1s ACCEPT final follow-up | turn 5 reserved
+22.5s ACCEPT final follow-up | request acknowledged
+23.3s ACCEPT final follow-up | PASS recorded
+24.5s Promoted locally 2aa42912f5 | findings closed: 1
+24.9s Batch | turns charged: 5 | turns recorded: 5 | validation runs charged: 1
+24.9s Accepted | work stopped | private runtime stopped
```

### Lost acknowledgement, long wait and recovery

Before, the HOLD and the next invocation left these excerpts.

```text
+0.6s HOLD | work unknown | private runtime idle | FIXTURE_LOST_ACK
+0.6s Keep checkout exclusive. Inspect directed status and private logs.
+13.6s Accepted | work stopped | private runtime stopped
```

In the updated run, the fixture had received one request. The controller lacked the acknowledgement. The next invocation observed that same message. The fixture counted three calls across both invocations, including both ACCEPT turns.

```text
+0.3s IMPLEMENT | turn 1 reserved
+0.7s Batch | turns charged: 1 | turns recorded: 0 | validation runs charged: 0
+0.7s HOLD | work unknown | private runtime idle | FIXTURE_LOST_ACK
+0.7s Retained checkpoint e22e0bc655 | open findings: 0 | pending: prompt
+0.7s Request possibly sent | resume checks original without resending
+0.7s Keep checkout exclusive. Inspect directed status and private logs.
+0.7s Next in the maintained checkout: forksync directed status --json
+0.1s Recovering prompt | IMPLEMENT
+0.1s IMPLEMENT | checking possibly sent request without resending
+1803.6s IMPLEMENT reports ready for acceptance
+1806.5s Checkpoint saved e5b2bb3359
+1815.3s Promoted locally 11c3e9a1ef | findings closed: 0
+1815.7s Batch | turns charged: 3 | turns recorded: 3 | validation runs charged: 1
+1815.7s Accepted | work stopped | private runtime stopped
```

The wait test advanced the wall and monotonic clocks twice by 901 seconds. The second sample lost attribution. These are **live row excerpts**, before and after respectively, clipped here before the session inventory or reason. Neither poll occupied a permanent line.

```text
+901.1s IMPLEMENT waiting | last prompt observed (901s ago)
+1802.1s IMPLEMENT waiting | last unknown [AUTH_CURRENT_TURN_MISSING] (unavailable)
+901.1s IMPLEMENT waiting | last prompt observed (901s old at poll)
+1802.1s IMPLEMENT waiting | activity unknown | last prompt observed at 1798020546.593
```

### Interruption and release

A real Ctrl+C on a controlling PTY during a slow read produced the first two lines before the change. The second group shows the updated run. Stop acknowledgement took 0.104 s. The private child was reaped after 1.104 s, before the release report. An unrelated fixture process remained alive. The pending prompt survived, the destination stayed at F0 and the CLI returned 3.

```text
+0.6s Stopping | checking release
+1.7s HOLD | work stopped | private runtime stopped | DIRECTED_TURN_UNRESOLVED

+0.5s IMPLEMENT | request acknowledged
+0.7s Stopping | checking release
+1.7s Batch | turns charged: 1 | turns recorded: 0 | validation runs charged: 0
+1.7s HOLD | work stopped | private runtime stopped | DIRECTED_TURN_UNRESOLVED
+1.7s Retained checkpoint e0cabef161 | open findings: 0 | pending: prompt
+1.7s Request acknowledged | resume checks original without resending
+1.7s Next in the maintained checkout: forksync directed status --json
```

A separate interruption during writer admission reserved a turn with **zero** native prompt calls. After release, resume used the original request ID. A stop at validation intent produced no validation start line and consumed no validation run.

```text
+0.5s Batch | turns charged: 1 | turns recorded: 0 | validation runs charged: 0
+0.5s HOLD | work stopped | private runtime stopped | DIRECTED_INTERRUPTED
+0.5s Retained checkpoint f38ee87633 | open findings: 0 | pending: prompt
+0.5s Request unsent | after release, resume may send it and incur costs
+0.5s Next in the maintained checkout: forksync directed status --json
```

### Failed validation and receipt reuse

Before, the failed case retained only the startup and HOLD lines. The updated run showed the failed recipe, unsuccessful repair and retained checkpoint. The destination stayed at F0.

```text
+17.8s HOLD | work stopped | private runtime idle | DIRECTED_NO_PROGRESS

+9.5s Validation started | candidate 518397c668
+9.9s Validation failed | exit 1 | candidate 518397c668
+11.5s IMPLEMENT incomplete | DIRECTED_NO_PROGRESS
+11.5s HOLD | work stopped | private runtime idle | DIRECTED_NO_PROGRESS
+11.5s Retained checkpoint 518397c668 | open findings: 0 | pending: none
+11.5s Next in the maintained checkout: forksync directed status --json
```

The unchanged-candidate case supplied a focused witness after a final review finding. The test compares the original receipt and Git evidence before allowing the follow-up. Four native calls, one validation. The first two lines are the entire baseline progress history for the run.

```text
+0.0s SHAPE | Ctrl+C to stop | b-8bc852eb0dc34df487b6b828c78794c0
+31.2s Accepted | work stopped | private runtime stopped

+4.4s Validation started | candidate dd4e77f65f
+4.8s Validation complete | exit 0 | candidate dd4e77f65f
+6.3s ACCEPT final | findings: 1 (1 blocking) | repair requested
+7.7s IMPLEMENT reports ready for acceptance | 1 addressed, pending review
+8.4s Validation receipt reused for review | exit 0 | candidate dd4e77f65f
+9.2s ACCEPT final follow-up | PASS recorded
+10.6s Promoted locally dd4e77f65f | findings closed: 1
+10.9s Accepted | work stopped | private runtime stopped
```

### Write ordering and checks

The foreground controller reports reservations after the prompt intent commits and acknowledgements after the matching native response is journaled. A send boundary alone cannot confirm dispatch. The recipe start follows process creation and recording. Completed turns, checkpoints, reconstructed tips and promotion follow the existing effect transaction. A review PASS leaves the promotion gate in force. The HOLD report follows the saved stop and uses separate work and runtime observations. The display thread only repaints the latest sample and acknowledges stop requests. No new evidence, polling or persistence contract governs continuation.

The seven [foreground PTY checks](../../tests/directed/test_milestones.py) passed in 120.887 s with Python 3.15.3. The narrow-terminal case passed again with an explicit check on every discarded frame. To reproduce in an independent test environment, use the prerequisites above and run the following from the source root.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
PYTHONPATH=src:. python -m unittest -v \
  tests.directed.test_milestones \
  tests.directed.test_foreground.ForegroundTests.test_ctrl_c_during_slow_read \
  tests.directed.test_foreground.ForegroundTests.test_stop_after_validation_intent_does_not_launch \
  tests.directed.test_prompt_admission.PromptAdmission.test_interrupt_during_automatic_recheck_preserves_the_unsent_request \
  tests.directed.test_readiness.ReadinessTests.test_missing_witness_can_close_only_by_fresh_review_on_original_receipt
```

A separate targeted regression run passed 29 tests in 219.029 s. Neither run had failures or skips. These 36 distinct tests cover scripted controller behavior. Full discovery and live runtime qualification were outside this check.

| Coverage | Result |
|---|---|
| Transport recovery, stop diagnostics and foreground observation | 16 passed. Redirected notices remained plain and throttled, a mismatched session supplied no attributed activity, and transport retries preserved the original request. |
| Status activity, long recovery and first-run display | 7 passed. Missing inventory stayed unknown, the redirected stall retained event and poll times, and measurement and validation notices excluded private diagnostic text. |
| Validation recovery, reconsideration, context resume and incomplete IMPLEMENT | 6 passed. A lost exit blocked replay. An observed receipt survived restart. The original objection still required a valid resolution. Recovery after ref advancement avoided another dispatch. Attributable work reached a checkpoint before HOLD. |

## Functional series

Run the public CLI scenarios with disposable Git, SQLite, scripted native
sessions and real validation subprocesses. For the four OpenCode object
cases, point `FORKSYNC_SERIES_OBJECTS` at a local Git object directory
containing the histories ending at `5b621b4efd`, `6bf8b54212`, `35da09bf20`,
`6103092b25`, `09702da476` and `77c811bea6`. The disposable repository reads
it as an alternate. Without it those four cases skip. The fixture executes
only its own recipe.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
FORKSYNC_SERIES_OBJECTS="$HOME/git/opencode/.git/objects" PYTHONPATH=src:. \
  .venv/bin/python -m unittest -v tests.directed.test_series
```

First-run tests exercise omitted `--series` for a complete three-commit
linear history, automatic single-reference selection, explicit single
delivery, and nonlinear history rejection before any model call followed by
explicit single delivery. Verify the automatically selected order and the
subsequent accepted pair. Fresh-product-baseline coverage checks the full
two-commit delivery rather than requiring the tip's immediate parent to be E.

In the earlier 23 December 2026 bounded qualification, the series suite and the first-run,
repeat, Git evidence and result grammar suites passed 62 distinct scenarios
(including one rerun after updating the expected delivery chain). Two
optional complete OpenCode object tests were skipped. The live measurement
interruption test failed waiting for its lane marker on both the published
baseline and the changed code. Tests ran on Linux/Python 3.13 with a test-only
macOS process/filesystem adapter, not the supported macOS runtime. Exact
commit objects from the corrected OpenCode dev confirmed automatic discovery
of all five ordered IDs without executing product code. No paid model, full
product validation or real migration ran. The ownership counterexamples
remained open at that point. See the [subsequent checks](#ownership-qualification-on-macos).

Check raw author headers and full message bytes independently with
`git cat-file`. Compare each parent and the checkpoint, validation, review
and delivered tree and tip. Exercise interrupted object creation, lost
destination CAS acknowledgement, wrong raw metadata, wrong ancestry,
wrong tree, stale review, same-tree ownership repair and repeat delivery.
The unrelated Python price library runs its own assertions via the configured
recipe and archive boundary. The five-commit CLI case uses real reference
objects against a small synthetic migration. Offline specimens check the
full historical trees, including the earlier one-commit migration. These
checks do not qualify live model judgment or product behavior.

### Ownership qualification on macOS

On 23 December 2026, the [series tests](../../tests/directed/test_series.py)
used Apple Silicon macOS 26.7.3, Python 3.15.3 and Git 2.56.0. Both Telegram
variables and live probe settings were unset. The specimens are local Git
objects. No paid model, OpenCode product validation or real update ran.

**Regression result.** Across 130 distinct tests, 129 passed and one was
skipped. The series suite passed all 17 cases, including four with local
OpenCode objects and the seven-commit case run separately. First run passed
39, including the measurement interruption that failed under the Linux
adapter. Promotion passed 12 and decision recovery passed six. Repeat, Git
evidence, result grammar and Git draft engine passed 28 combined. Recovery
passed 27 with the existing indistinguishable-concurrent-writer test skipped
under the exclusive-checkout premise. These totals exclude the baseline
reversal and superseded test runs.

| Check | Observed result |
|---|---|
| Public reversal on published `b44eeb3` | With readiness and final ACCEPT scripted to PASS, the controller promoted after one validation. The first four commits differed from the corrected history on the sampled paths. The fifth matched. |
| Same public input after correction | The three verification scripts and TLS fixture land in slot 2. The package gains the utility dependency in slot 3 and the telemetry export in slot 4, the reverse of their order in the file. All five sampled trees match. Three turns, one validation. |
| Complete corrected history | All five tree IDs match `35da09bf20` and its predecessors without assignments. Of 669 distinct paths, 640 have a sole owner and 29 have multiple owners. Whole-file, hunk and nested line proposals cannot displace the actual intermediate versions. |
| Complete incorrect histories | `6103092b25` differs from the correction only in the first tree. `09702da476` also differs throughout in `docs/fork/contract.md`, `docs/fork/validation.md` and `packages/ai-rs/AGENTS.md`. Reconstruction against the corrected references repairs the three scripts and preserves each specimen's final bytes. |
| Independent fork | A clean upstream edit between two changes survives both projected versions. The rewritten dispatch entry moves from the reader to the backend as requested. A conflicting assignment for the unchanged feature cannot move it. Three turns, one validation. |
| Seven-commit fork with a clean final merge | The slot 2 projection conflicts even though slot 7 removes the conflicting change. IMPLEMENT sees the unresolved path with hints [2, 7]. The delivered path keeps the upstream version until slot 7. |
| New guide with no reference | Independent readiness compares the actual diff with the approved contract, blocks the feature placement and requires a new series on the same tree. The guide moves to slot 1 before the only validation. The first test script omitted final closure of the finding and correctly held at promotion. Explicit closure passed. |
| Faults and compatibility | Changing only the first written tree blocks adoption. An interrupted prefix rebuilds identically. A recorded shape and a completed destination CAS resume without duplicate effects. A simulated earlier approval retains explicit owner precedence. Repeat starts from the endpoint and delivered tip. |

**Write ordering.** The shape intent binds the checkpoint and proposed owners.
The controller builds the trees in a disposable index and reads the written
commits back in one batch. It checks every intended tree, the final checkpoint,
the parent chain and raw metadata before recording the complete candidate.
Only then can the work ref move. The tip binds the earlier trees through
its parent hashes. Readiness, the validation receipt, final review and the
destination compare-and-swap all identify that same candidate. The retained
turn still records the original proposal, including any superseded assignments.

**Measured cost against `b44eeb3`.** The five production files changed by
+95/−49 lines, net +46. `series.py` grew from 195 to 236 lines. The separate
override pass in `reconstruct` is gone. Counting Python `if`, conditional
expressions, `for` and `except` nodes in `ownership` and `reconstruct` together
gives 21 before and 27 after. The price is a more complex resolver and one
frozen authority flag for compatibility. No new role, result field, controller
phase or table was added.

The corrected history already needed zero assignments on the baseline.
The improvement there is that a proposal cannot undo the Git result.
The shifted mixed path in the independent fork goes from one required
assignment to zero. The earlier `77c811bea6` specimen still needs 11.
The three full ownership specimens require zero additional prefix merges.
For divergent paths the resolver uses at most one `merge-tree` and one
tree diff per relevant slot per inventory or shape. Each merge starts
at the original base and E. Only affected paths are cached for that pass.

**Limits.** Projection needs connected entries or a contiguous reference
chain with clean results for the path at every relevant prefix and an exact
final mode and object. An unchanged sole-owner file also matches directly.
The resolver keys paths literally. A rename may therefore need an explicit
assignment. It cannot recover changes absent from the net delta or prove
ownership of individual lines inside an unmatched file. IMPLEMENT may split
such a file by hunk or by line. A mistaken reference or a semantic PASS
contrary to policy can still give the wrong history. The [real run](../../docs/directed-roadmap.md#ownership-qualification)
still needs separate authorization.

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
| A1 | Happy path, conflicted draft | destination CAS F0→final, first parent==E, tree==tested==reviewed; `accepted_state` updated; next init defaults to the new pair |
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

### Runtime citation regression

The [CLI regression](../../tests/directed/test_review_evidence.py) starts
each case with `DirectedFixture(conflict=False, skip=True)`. The first
review raises the same runtime finding, IMPLEMENT repairs `feature.txt`,
readiness claims closure and final review confirms it if reached.
The command results are scripted. The controller, validation child,
journal, Git repository and destination check are real.

The original five cases ran before the production edits on
`76e6f0f9ce4d065b2152d60fa4da8b6dc3811c9b`. Numbers count candidate
validations. Every HOLD below is exit 3 with `DIRECTED_VETO_OPEN` and
the destination still at F0. ACCEPT is exit 0 with the destination
advanced to the validated commit.

| Readiness and final evidence | Baseline v6 | New v7 |
|---|---|---|
| Current, no command | HOLD 0 | HOLD 0 |
| Current, failed probe | HOLD 0 | HOLD 0 |
| Current, successful compile reporting `Build complete` | ACCEPT 1 | HOLD 0 |
| Current, successful probe reporting both controls, expected output unspecified | ACCEPT 1 | HOLD 0 |
| Scheduled unit coverage, then `validation` and “The unit lane passed.” without the observation | ACCEPT 1 | HOLD 1 |
| Same successful probe, expected result supplied by the addressing IMPLEMENT turn | — | ACCEPT 1 |

Baseline F0 was `16d962a282ad`. The promoted tips in rows 3–5 were
`ca3c5312d90f`, `4b7b4ba62fed` and `3c619ba595bb`. The two successful
commands in rows 3 and 4 have identical mechanical qualifications.
ForkSync cannot infer the distinguishing effects from the original prose.
Row 6 supplies the missing expectation without another turn. A closing
reviewer quoting the build message on its own still gets HOLD.

Also exercise original controls that cannot be replaced during repair,
one missing control, an observed child failure under shell success,
interruption, a different working directory, an editing turn, evidence
for an earlier candidate, and missing evidence across successive handoffs.
Check the exact unit log, a different command ID, a negative test status
under exit zero, combined lane and focused results, unchanged receipt
reuse, fresh validation after an edit, lost acknowledgement and replay
with altered evidence before an unperformed CAS. Source findings
retain a candidate-only route. The
[producer limitations](research.md#runtime-observation-ownership-2026-12-22)
apply to these results.

**Implementation cost against `76e6f0f9`.** Counting physical lines in
`src/forksync/directed/*.py`, including comments and blanks, gives
9,595 → 9,775. Function definitions, including nested functions, went
from 335 to 339. The increase is in result processing (+159 lines),
native log access (+16) and version selection (+5). The controller
remains at 3,019 lines. Combined instruction bytes went from 15,418
to 17,262. The existing dispatch and decision carry additional evidence
fields. There is no new database table, controller state, effect or
mandatory model turn.

**Local verification on macOS, Python 3.15.3.** Ran the full directed
discovery in groups with isolated test processes, up to nine workers
for the 308 cases outside the review evidence module. That group had
304 passes, two skips and two init failures during instruction updates.
The recipe-source and promotion-reconciliation failures passed serially
with the final instruction bytes. A separate pair of review regressions
exposed stale handoff selection during development. Both passed after
scoping the evidence by finding, candidate and receipt. Including the
19 review evidence cases, combined coverage was **325 passes and two
skips across 327 distinct tests**. The live native probe was disabled.
The historical indistinguishable concurrent-writer case remains skipped
under exclusive checkout ownership. The three shared modules above
passed 36/36, validation archive checks 10/10 and journal recovery 1/1.
No live provider, project migration or OpenCode modification was involved.

### Runtime operation regression

The reviewed baseline `00ebc12101c6809054ae2c52d788b7d9ec266b4a` differs
from the local `main` at `c41937c4f1183e091f96ab3dcc5a307461ef7c7f`
only in the roadmap. Before editing production code, ran the stock fixture
with both lines pinned on v7. Then ran it with [v8 operation bindings](contracts/operation-results.md#runtime-citations-with-accept-v8).
The [test](../../tests/directed/test_runtime_sources.py) creates a tracked
guide, prior log, stock implementation and assertion driver. Exact
depletion succeeds. Over-ordering must leave stock unchanged. The broken
variant actually fails the refusal assertion. The local subprocess output
and status enter scripted tool messages. Decisions are scripted. Git,
the controller, fixture validation child, receipts and CAS are real.

Every HOLD was exit 3, `DIRECTED_VETO_OPEN`, four model turns, zero
validations and destination `16d962a282ad191b6e8661abc1cff6f98dcdf236`
(F0). Every hash is an exit 0 ACCEPT after five turns and one validation,
with destination equal to that run's exact validated commit. The first
turn adds the disposable project. Commit IDs vary between runs.

| Commands in closing readiness | v7 destination | v8 destination |
|---|---|---|
| Guide | `2ae77ea7fd8b5003f7fc964dcde848357ced7b91` | HOLD |
| Prior log | `c06e6a551f8a9944043a70be648d6edcea97f70d` | HOLD |
| Guide and failed refusal | `1e8142b8069b792e3edc07fece9ddf89a46deb8c` | HOLD |
| Guide and both isolated checks | HOLD | `6107baf9f254bbee9cbee5c0ef879a0e139f2c94` |
| Group and both isolated checks | HOLD | `6f1f4c04cce6eca280ce396403eac18852e132f8` |
| Group | `506ae3132b80847ef1fa22f630b0cd0c98e077e2` | `4e8cc5f3e812ff1828be65d2c04743ed7b41df5c` |
| Both isolated checks | `15c3d1ec4fc09e34202be2facdf2ca692881f0d3` | `edc655d1c831c0fab0e969ab010b1b17a678671d` |
| Group twice | — | `3cacbe290f657b03b59ef1b79f175b181791018a` |

Each successful v8 check selects the first qualifying index per control.
The same module exercises retained W and named lane collisions, missing
or substituted operations and frozen v7 duplicate rejection through
resume. The OpenCode examples use constructed messages with dynamic
diagnostics and the supplied invocation shapes. They cover exit 130
after a successful first line and a reversal with reported child exit
101 and wrapper exit 1. They do not execute the maintained project.

The opt-in `NativeQualification.test_runtime_operation` uses the real
local shell tool and a scripted loopback provider. A read and an exact-line
check on `feature.txt` both return `fork`. Only the latter is declared.
The first PASS must leave the fixture at F0 without a run. Resume must
retain that rejection and accept only after the actual check and one
validation. This qualifies tool attribution only.

A further public control caught an earlier v8 attempt that allowed a W
success to hide the same operation failing during closing review. Check
current failures before resolving even a retained citation. A separate
in-memory comparison of 16,105 ordered receipts (zero through four calls
from eleven outcomes) checked first qualifying indices and failures
against a symbolic expectation. It did not exercise the controller.

**Implementation cost.** Physical lines in `src/forksync/directed/*.py`
including comments and blanks went from 9,775 to 9,896. Function
definitions including nested functions went from 339 to 344.
`results.py` changed from 1,193 lines and 25 functions to 1,304 and 30.
`controller.py` stayed at 3,019 lines and 85 functions. Both versions use
the same 12 next operations including `done` and the same four SQLite
tables. New fields live in existing JSON records. The active instruction
pair went from 17,262 to 19,311 bytes. No extra mandatory turn, effect,
validation or storage migration.

**Local verification on macOS, Python 3.15.3.** Directed discovery
ran in isolated processes, with the new module run separately. Combined
coverage was 337 passes and two skips across 339 distinct tests. Checked
the result names against discovery. The live provider probe stayed off
and the historical concurrent-writer case assumes stronger protection
than exclusive checkout ownership. During the gate the W conflict above
prompted a targeted correction. Rechecked affected focused, lane, recovery
and collision cases on the final implementation. The shared validation
archive, recipe, session protocol and Git draft modules passed 47/47.

The separate native attribution test passed with OpenCode
`0.0.0-dev-202612221049`, SHA256
`bb11a7cce3b6b76b2ecd55ef9cbe4a7301a04cc0b349c9b74161643710415322`.
Python reported subprocess resource warnings during the supervised test.
The controller recorded shutdown and the reported PIDs were absent on
inspection afterward. No paid provider, product build or migration was
used. This test predicts neither live reviewer judgment nor product safety.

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

## Bounded report clarification

### Field confirmation, 2026-12-23

On `9c1fd90`, a model correcting only `remaining_obligations: ""` could
drop or replace a valid `seams` proposal. The readiness questions then
omitted the original note. Removing the last period from a 1,678-character
summary instead stopped the batch on the first correction.

With `fields/1`, the five-commit CLI regression in
`test_compact_confirmation_retains_summary_ownership_and_review_question`
confirms readiness and supplies the list. All eleven assignments and the
exact summary survive. Readiness receives K1. Explicit deletion and
replacement attempts stop before validation. A separate two-note case
keeps the valid sibling through an unsuccessful first correction. The
original rejected turn remains incomplete.

The following local comparison used five runs per revision, the supplied
December 23 IMPLEMENT report, disposable five-commit Git repositories,
scripted OpenCode responses and a fixture validation subprocess. Commands
ran on Linux with Python 3.13 and a test adapter for macOS process and
filesystem APIs. The first and last revisions were interleaved. Times
cover the public run command and exclude fixture setup.

| Controller | Turns | Validations | Total prompt bytes | Median seconds (range) |
|---|---:|---:|---:|---:|
| `613e848` | 3 | 1 | 44,793 | 5.04 (4.04–5.77) |
| `9c1fd90` | 3 | 1 | 44,793 | 5.87 (4.51–6.58) |
| `fields/1` | 3 | 1 | 44,793 | 4.77 (4.22–6.43) |

A separate run per protocol injected the list defect into the supplied
report. Both needed four turns and one validation. Clarification prompt
bytes fell from 3,834 to 3,409. The scripted fenced response fell from
2,470 to 72 bytes. These measurements cover ForkSync prompt text and
response bytes only. They establish neither speedup nor provider token
counts, price or model behavior. Native qualification below records the
earlier full-report implementation. The updated loopback case needs the
incident executable to qualify the compact reply on macOS.

### Baseline and scope

On 2026-12-23, before changing production code at `613e848`, we ran
`directed init` and `directed run` on three disposable Git conflicts. Each IMPLEMENT
edited `feature.txt` and declared readiness. Omitting `knowledge_proposals`,
returning `{"keepers":["note"]}` there, or using `remaining_obligations:""`
each gave `DIRECTED_RESULT_INCOMPLETE` after one turn, draft plus saved edit,
zero validation runs and destination F0. The missing field produced the
generic expected-fields list. Recovery required operator intervention and
could send another writable turn even though the edit was already saved.

The December 23 incident is operator-supplied evidence. Batch
`b-1d29954778534565a99d2c20f7a5ddac` stopped after 2,989.5 seconds,
report SHA256 `da1e6e49955c185236292673a0464afc6a909d2dcd67ef4668e3de3a37a9f4b0`,
checkpoint `3c9312e639bd3fa86df0aa077bd79959e71dbc3b`, before shaping,
readiness, validation or final review. The synthetic five-commit control
with eleven assignments and an exact empty input echo already succeeded
in three turns and one validation at baseline (`c44b51f` included).
No historical journal or migration was opened or replayed.

### Native boundary

The local OpenCode source under `packages/core` separates Code Mode
children from ordinary prompts. `src/tool/plugin/codemode-agents.ts` and
`src/codemode/agents.ts` show bounded schema diagnostics, a single reminder,
durable child history and tool-free generation for schema correction.
The runner's `src/session/runner/{llm,step,publish-stream-event}.ts` and
`test/{codemode-agents-e2e,session-runner}.test.ts` distinguish model
attempts, visible output and interruption with outstanding work.
The ordinary prompt in `packages/protocol/src/groups/session.ts` and
`packages/server/src/handlers/session.ts` has no child `structured_output`
or tool-choice switch. Transient generation lacks the recorded user
message needed for lost-acknowledgement recovery. Use the ordinary
attributable prompt and an isolated session with a deny-all permission
snapshot. See the [report contract](contracts/operation-results.md#automatic-report-clarification).

Before implementation, a loopback probe offered shell, edit, write, read,
glob, grep and skill under ordinary permissions. With deny-all it offered
no tools and rejected unsolicited background shell, write and execute.
The supervised public CLI qualification repeated the comparison using
`~/bin/opencode` version `0.0.0-dev-202612221049`, SHA256
`bb11a7cce3b6b76b2ecd55ef9cbe4a7301a04cc0b349c9b74161643710415322`.
It used disposable homes, profiles, databases, Git repositories, a scripted
loopback provider and real fixture validation subprocesses.

| Provider case | Requests | Charged turns | Checkpoints | Validations | Destination |
| --- | ---: | ---: | ---: | ---: | --- |
| Fenced proposal array, fresh bare correction | 4 | 4 | 1 | 1 | `c03f65067e1cae6c436c832a1417857cc4530bc1` |
| Unsolicited tool calls during clarification | 3 | 2 | 1 | 0 | unchanged F0 `16d962a282ad191b6e8661abc1cff6f98dcdf236` |

Both cases started at that F0. Restricted requests advertised zero tools.
The native export recorded all six calls (foreground and background
shell, write, edit, subagent and execute) with `executed=false` and
an unavailable-tool error. No probe files or edits appeared. OpenCode
asked for another generation within that turn. ForkSync retained the
tool events, stopped work and held with `DIRECTED_CLARIFICATION_UNSAFE`.
The limit counts ForkSync dispatches. Physical provider requests can
exceed that count. This verifies the selected runtime's permission
boundary, without claiming OS containment or real model success rates.
Python emitted ResourceWarning during detached supervisor launches. A
post-test process check found none of the three reported PIDs remaining.

### Public CLI results

Git IDs below are abbreviated from disposable runs. A correction created
no checkpoint. Each delivery required independent review and the exact
validated destination. F0 denotes that fixture's original destination.

| Scenario | Turns | Validations | Observed result |
| --- | ---: | ---: | --- |
| Five-commit reconstruction and subsequent update | 3 each | 1 each | `e8734bb034` then `e1bd800e26` |
| Exact ownership echo | 3 | 1 | Original assignments retained, `75649864b8` |
| Bare or fenced ordinary decisions | 3 each | 1 each | No extra dispatch |
| Missing proposals, crash after reservation, wrong list type, valid report | 5 | 1 | Same message ID on restart, saved edit `939355f580`, destination `1ef654144f` |
| Two reviews, mistyped ID, lost clarification acknowledgement | 7 | 1 | No duplicate POST, eleven findings independently closed, `ea5cf1c3ae` |
| Two reviews sharing local F2, bare F2 claim | 4 | 0 | Both open, second edit retained, F0 |
| Evidence-only follow-up | 5 | 1 | Original grep evidence and receipt reused, `fad7687712` |
| Repair changes validated tree | 6 | 2 | New checkpoint `edadcb7e80`, new receipt, `163e704363` |
| Two invalid corrections or two empty provider failures | 3 | 0 | Exhausted, F0, no writable fallback |
| Interrupted before first correction POST | 3 charged, 2 sent | 0 | Abandoned reservation counted, F0 |
| Interrupted after admission with no terminal answer | 2 | 0 | Single stop, read-only resume, checkpoint `8c55cd2160`, F0 |
| Unknown key, malformed HOLD, contradiction, duplicate, open obligation or absent judgment | 1 each | 0 | No correction, F0 |
| Changed summary or fresh veto during correction | 2 each | 0 | HOLD, F0 |
| Prior approval, turn limit of one or permission drift | 1 each | 0 | Saved edit retained, F0 |
| Unrelated Python fork, lost destination CAS acknowledgement | 3 | 1 | Actual project checks, reconciled `b432ec590a` |

The final focused gate passed 27 methods. Two earlier selections passed
15 and 9 with overlap, including stale references, missing evidence,
same-tree ownership reassignment, older approvals, ordinary provider
retry, equivalent representations and the unrelated fork. These were
targeted checks. Full discovery was outside this gate. Reproduce the final gate from
the source root with the isolated native fixture enabled.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
FORKSYNC_NATIVE_TEST="$HOME/bin/opencode" PYTHONPATH=src:. python3 -m unittest -v \
  tests.directed.test_clarification \
  tests.directed.test_result_grammar.ResultGrammar \
  tests.directed.native_qualification.NativeQualification.test_clarification_permissions \
  tests.directed.test_findings_loop.FindingsLoopTests.test_two_reviews_typo_then_short_refs_survive_lost_ack_and_final_recheck \
  tests.directed.test_findings_loop.FindingsLoopTests.test_finding_refs_are_exact_unique_and_invocation_scoped \
  tests.directed.test_recovery.RecoveryTests.test_session_create_and_runtime_launch_reconcile_exact_existing_instance \
  tests.directed.test_series.SeriesTests.test_first_run_discovers_linear_fork_series_and_reuses_delivery \
  tests.directed.test_series.SeriesTests.test_series_input_echo_preserves_assignments_and_original_report \
  tests.directed.test_review_evidence.ReviewEvidenceTests.test_profile_omission_reopens_original_question_and_reuses_receipt \
  tests.directed.test_decision_recovery.DecisionRecovery.test_existing_null_claim_cannot_supply_a_proposal_or_authorization \
  tests.directed.test_decision_recovery.DecisionRecovery.test_provider_series_survives_crash_after_rejection
```

## Real updates

A real migration requires a separately approved target and scope. Use the
[operator workflow](quickstart.md) and verify the exact delivered commit,
parent, tree and receipt. Include prior attempts, holds, operator effort and
subsequent defects in the [whole-update assessment](../../docs/v0.2-design.md#measuring-product-outcomes-on-real-migrations).
See the [trial index](research.md#trial-index) for recorded outcomes.
