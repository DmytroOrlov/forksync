# Developing ForkSync in Scala

**Goal.** From a prepared maintenance clone, the operator runs
`forksync-scala run --target <commit>`, approves the plan once and keeps
using OpenCode elsewhere. ForkSync delivers the selected commit series to
a local branch. The next update starts from that result. An interruption
preserves the work and leaves the operator able to continue without a
coordinator interpreting the journal.

**Scope.** This proposal records the starting point for the Scala work.
The [Scala CLI](../README.md#scala-cli) now supports local delivery. See
[qualification](scala-qualification.md) for what has been exercised. At
[`3144971`](https://github.com/DmytroOrlov/forksync/commit/31449714e9d20d157b5f0e892f7bf06b89217920)
Scala provides [read-only status](../README.md#scala-cli). Python runs and
resumes updates. The [Constitution](../.specify/memory/constitution.md)
and [directed specification](../specs/001-directed-maintenance/spec.md)
govern both implementations.

## Starting a local update

The [current CLI](../README.md#deliver-a-selected-update-locally-with-scala)
proposes a complete local update for interactive `run --target <commit>`.
The [recommended limits](scala-qualification.md#recommended-starting-settings)
apply by default on first delivery. Select `--draft-only` to stop at
checkpoint zero or `--implement` for one turn. Redirected stdin still
defaults to draft preparation and requires `--deliver` for full delivery.
`resume` cannot expand the recorded approval.

A prepared clone and a target should suffice to reach one informed approval.
Show the effective limits, possible charges and local branch movement.
Keep shell grants and log disclosure opt-in. Declining must leave refs
unchanged and send no model request. Preserve existing journal authority
and prevent old draft automation from silently authorizing paid work.

## What the Python runs taught us

The [trial index](../specs/001-directed-maintenance/research.md#trial-index)
records outcomes for different starting forks, targets and controller revisions.

| OpenCode update | Observed outcome | Consequence for Scala |
|---|---|---|
| 10 upstream commits | Independent acceptance in 47m03s with one full validation | Keep the direct path to the chosen target. |
| 16 commits | Two full validations failed. No delivery. | Use readiness review to catch issues before running the full suite. |
| 6,790 commits | Assisted acceptance, followed by [behavioral repairs](v0.2-experiment/opencode-migration-lessons.md) | Follow required behavior into new upstream implementations even when the old files still exist. |
| 290 commits | One unattended batch in 49m06s. Earlier attempts, later fixes and manual history reconstruction took additional work. | Measure the entire update. Shape the selected history before acceptance. |
| 599 commits to `e143468798` and a later update to `a258b4aceb` | Both stopped before the first IMPLEMENT request, after 18s and 139.2s respectively. | Check what starting the private service itself can trigger. Preserve the observation that blocked the request. |

In the [49-minute batch](v0.2-experiment/9b31adad-evidence.md#spend-the-validation-budget-where-it-changes-a-decision),
IMPLEMENT took 22m57s, independent review 4m03s and validation 21m37s.
Other controller work took 29 seconds. Prioritize fewer failed attempts,
repeated validations, interventions and repairs after delivery.
Actual provider charges and operator time were unknown.

## Keep the product in view

The [early designs](../design-history/README.md) added planning, model
calibration and specialist roles before a useful migration. The
[first direct run](../design-history/v02-direct-loop-2026-12-08/observation.md)
led to a simpler experiment with IMPLEMENT and independent ACCEPT.
The [decision retrospective](../design-history/forksync-decision-retrospective-2026-12-11.md#2-decision-register)
shows how complexity returned. After a proposed validation protocol was
rejected, the coordinator still asked for the same inventory. The next
implementation parsed Python syntax and added readers for specific test frameworks.

**When a mechanism creates more work, revisit the original requirement.**
Each new parser needed tests and review. Even perfect parsers would still
leave the question of whether the decisive assertion actually ran. The
project already knew how to run its checks. ForkSync could execute the
approved command and retain the exit status, cleanup record and evidence.
ACCEPT could assess whether the checks exercised the required behavior.
That division removed the need for the inventory.

Port the guarantees and reuse proven mechanisms selectively.
At the reviewed revision, production Scala comprised 1,903
lines in 15 files and the Python `directed` package comprised 11,031 lines
in 20 Python files. Their scopes differ. A useful simplification removes
a duplicated decision or an operator task while preserving its guarantee.

## One owner for each decision

| Owner | Responsibility |
|---|---|
| Operator | Choose scope, starting pair, target, history, runtime, model, budgets, validation authority and local destination. |
| Scala controller | Freeze approval, establish what may run next, preserve actual outcomes and reconcile interruptions. Use the same decisions in `run` and `resume`. |
| Git and SQLite | Git supplies exact historical files, the draft, checkpoints, commit identities and conditional ref update. SQLite records intent, consumption and completion. |
| OpenCode and IMPLEMENT | OpenCode owns authentication, tools and sessions. IMPLEMENT chooses the engineering approach, adapts the net fork changes to the target and repairs findings. |
| Maintained project | Supply the generators, native validation procedure and behavioral observers. |
| Independent ACCEPT | Review the shaped series for readiness, assess the final evidence and resolve material objections against the exact candidate. |

Start with these responsibilities in the existing sbt project. Introduce
module boundaries only where they clarify actual dependencies. Keep the
CLI and JSON as views of the result. The advice printed by `status`
cannot authorize a write.

The [original OpenCode rehearsal](scala-qualification.md#preparing-the-original-five-commits-28-december)
illustrates the boundary. A conflict label can expose a missing grant.
Only the approved project script may generate the files. A clean registry
still needs an upgrade through the actual consumer. If a necessary check
is missing from the sources, approval can supply its public text. IMPLEMENT
integrates it in a reviewable diff. A reviewer can schedule the check at
readiness and must cite fresh evidence on the final candidate. Keep the
project's schema, build and observation rules out of Scala.

Express decisions as pure functions over immutable Scala 3 enums and case
classes. Use opaque types for identities that are easy to confuse. Decode
JSON at storage and transport boundaries and preserve raw evidence.
Follow the [Scala guidance](../AGENTS.md) for Izumi BIO typed
failures, concurrency and interruption. Keep distage wiring at application
startup. Reserve ZIO STM for coupled in-memory updates that BIO primitives
cannot coordinate. Keep I/O outside STM. Exercise the GraalVM native
executable on the same public path as the JVM.

### A concrete recovery decision

The [status reader](https://github.com/DmytroOrlov/forksync/blob/31449714e9d20d157b5f0e892f7bf06b89217920/src/main/scala/forksync/Status.scala#L87)
represents a pending prompt with `sent: Boolean`. The
[Python writer](https://github.com/DmytroOrlov/forksync/blob/31449714e9d20d157b5f0e892f7bf06b89217920/src/forksync/directed/controller.py#L1793)
persists `sent=True` **before** HTTP POST. A crash on either side of the
POST can leave the same record. Preserve that ordering and express the
uncertainty in the Scala writer. One possible model is

```scala
enum PromptState:
  case Prepared(intent: PromptIntent)
  case PossiblyDispatched(intent: PromptIntent, admission: Admission)
  case Acknowledged(dispatch: Dispatch, acknowledgement: Acknowledgement)
  case Completed(result: TurnResult)
```

Under the repository lock, keep at most one unresolved external effect.
Reserve the exact request and charge the turn once. Recheck the workspace,
session, jobs, decisions, interruption and budget within the original
allowance. Only a fresh positive admission can move a prepared request
into `PossiblyDispatched`. Commit that state together with the admission
before sending. Only the caller that made the transition may issue the POST.

After restart, reconcile a possibly dispatched or acknowledged request by
its original identity. Never resend it. A later idle observation cannot
repair a recorded denial. Preserve ambiguous work in a bounded HOLD that
explains what survived, what may have run and what continuing could cost.
A checkpoint establishes which edits survived. The unresolved effect
determines what may happen next.

### Provider authentication failure

On 25 December 2026 a supervised delivery stopped at checkpoint zero.
OpenCode acknowledged the first IMPLEMENT prompt. Its next event was
`idle` with `outcome=failed` and `error.type=provider.auth`. The diagnostic
indicated an expired or revoked ChatGPT sign-in. Model discovery had
succeeded. Listing a model cannot establish that its credentials will refresh.

The verified transcript contained no assistant message. ForkSync recorded
one reservation, no edits, no validation and released writers. The source
and destination stayed at F0. Actual billing was unknown.

OpenCode recorded the message 552 ms after admission and the failure
247 ms later. The 120-second admission limit did not expire. ForkSync
reported 31 active seconds across preparation, execution and cleanup.
That clock starts after approval. The operator also waited at an earlier
prompt that looked like progress output. We lack a full wall-clock trace.

[Turn decoding](../src/main/scala/forksync/ImplementResult.scala) kept the
outcome and transcript hash but dropped the error type from the public
result. [Failure reporting](../src/main/scala/forksync/EngineeringTurn.scala)
reduced it to `native turn failed`. Neither the terminal nor `status --json`
explained how to recover. See the [current workaround](../README.md#deliver-a-selected-update-locally-with-scala).

**Current behavior and remaining limitation**

- Prompts say when input is needed and what Enter does.
- A verified `provider.auth` now produces a safe sign-in hint. Writer
  release requires separate verification. Plain and JSON status retain
  the reason. Keep raw provider responses private and count the reservation.
- Ordinary `resume` cannot replay a completed failed turn. After sign-in
  and verified release, a new attempt requires a fresh approval in a
  separate clone. Preserve the first batch and its consumption.

## From status to a real update

1. **Prepare a real Git draft.** In a disposable clone, identify the
   starting upstream and fork tips, show the selected series and destination,
   and request approval. Declining leaves refs unchanged and sends no
   request. Approval applies the net fork changes directly to the target
   and saves a recoverable checkpoint. Keep the source branch intact.
2. **Complete and recover an IMPLEMENT turn.** Use the native OpenCode
   executable with an isolated test profile and local scripted provider.
   Exercise the [memory maintenance incident](writer-admission-2026-12-22.md#recurrence-on-23-december-2026)
   on macOS with maintenance due. First observe a maintenance request in
   the control profile. Disable `home_memory` for the new private server
   only. Expect one IMPLEMENT request, zero maintenance requests and a
   usable second service. In separate trials, introduce a persistent peer
   at the last check (zero sends) and lose the acknowledgement after POST
   (one send total across restart). Inspect the retained edits.
3. **Deliver the selected history.** Reconstruct the series from the
   completed tree before readiness review. Return findings to IMPLEMENT.
   Run the approved full validation on the ready candidate. After repairs,
   repeat shaping and readiness and recheck which evidence still applies.
   Reuse sufficient evidence when only an explanation changes. Require
   independent final ACCEPT for the exact commit before advancing the
   local branch by compare-and-swap against its expected tip. Record the
   selected upstream endpoint and delivered tip as the next starting pair.
4. **Deliver an update the operator needs.** With separate operator approval, use a
   fresh maintenance clone and real model. For the [current OpenCode series](directed-roadmap.md#current-opencode-series),
   inspect all five parent-to-child diffs, order, responsibilities, full
   message bytes, authors, dates, time zones and final tree. Five is specific to this
   fork. Python already has [disposable series checks](../specs/001-directed-maintenance/testing.md#ownership-qualification-on-macos).
   Verify that a subsequent update starts from the delivered pair without
   manual history reconstruction.

Keep existing Python batches recoverable by Python under their frozen
approvals. Start Scala writes on new batches in separate checkouts.
Preserve read-only access to historical evidence. Defer automatic endpoint
selection, extra roles, provider management, production self-checks and
general workflow infrastructure until actual use exposes a need.

## How to review progress

Give the implementer a user outcome, its safety constraints and relevant
historical counterexamples. The coordinator owns the assumptions in that
assignment. An independent reviewer should ask three questions.

1. Which operator outcome or safety guarantee would we lose by removing this mechanism?
2. Where else can the same permission be granted?
3. Which wrong external action could still happen with every test green?

For example, interrupt immediately before and after the dispatch marker
and observe the actual POSTs. For delivery, change an intermediate commit
while keeping the final tree identical. These cases test the promises
the operator relies on. Prioritize independent review where a wrong
decision can send a request, lose work or move a branch. The
[review history](../design-history/product-architecture-review-2026-12-22.md#6-why-repeated-independent-reviews-failed)
shows how several reviewers can share the same mistaken premise.

Once the path works, stop expanding the controller and
[measure each requested update](v0.2-design.md#measuring-product-outcomes-on-real-migrations).
Include failed attempts, operator interventions and hands-on time, model
usage, repeated validations and defects found later. Record actual charges
when known. Distinguish autonomous local
delivery, assisted completion and safe HOLD. The first useful Scala release
delivers the approved update and its history without routine help after
approval, then supports the next update from that result.

### Detect slow work without repeating it

Measure each turn, focused check, wait for writers and validation lane when
native evidence exposes the boundaries. Keep supervisor wall time separate
from controller active time. Silence in one process says little about another.

Use the existing progress line and `status` to show elapsed time, last
observable change and remaining deadline. When recent completed runs match
the command, selection, recipe and environment, show the usual duration
alongside a slow check. Without a comparable sample, show the current facts.
Never launch a baseline run for timing.

History can trigger a warning. Only approved limits can expire work.
Repeated polls of the same job must neither renew its deadline nor rewrite
the journal. At expiry stop dependent work, allow bounded reconciliation
and retain unresolved work on HOLD. Silence cannot prove writer release or
authorize a resend. An external supervisor needs its own liveness check.
