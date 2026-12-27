# Which edit guarantees belong in ForkSync?

27 December 2026 · [Reviewed Scala sources](https://github.com/DmytroOrlov/forksync/commit/a5be658709dc864c20f3d2610ca38237b0302f44) · [Trial index](../specs/001-directed-maintenance/research.md#trial-index) · [Design questions](v0.2-design.md#directed-maintenance-architecture-review)

**The editor and the checkpoint verifier can disagree after a successful write.**
In the latest supervised trial one such disagreement stranded a whole turn.
The destination stayed safe. The operator still needed a coordinator to
understand a stop the model could no longer correct.

This note records evidence and a design question. It grants no runtime,
migration, recovery or publication authority. Earlier holds retain their
original meaning.

## How the problem accumulated

| Evidence | What the next design should learn |
|---|---|
| [Validation discovery, D11–D12](../design-history/forksync-decision-retrospective-2026-12-11.md#2-decision-register) | Reconstructing the project's command inventory moved work into an AST parser and framework readers. The project already owned execution. The controller still needed the real source, exit, cleanup and evidence. |
| [First use](../design-history/forksync-decision-retrospective-2026-12-11.md#the-coordinator-became-a-first-run-dependency-2026-12-17) | A helper prepared the exact inputs used by the passing test. An operator with a fresh journal could not do the same through the product. Count manual preparation and intervention in the outcome. |
| [Finding identity](../specs/001-directed-maintenance/research.md#ac31884-finding-id-hold-2026-12-19) and [Git stat refresh](../specs/001-directed-maintenance/research.md#ac31884-resumed-stat-only-hold-2026-12-19) | A mistyped ID really was ambiguous. Preserve the edits and the open findings. A separate pair of Git observations disagreed on a touched but byte-identical file. The latter needed one consistent observation. |
| [Report formatting and restart](../specs/001-directed-maintenance/research.md#9b31adad-implement-report-hold-2026-12-21) | A bare JSON object stopped a checkpointed turn. Three disposable resumes each sent new writable work. Separate recovery of a representation error from permission to perform another effect. |
| [Independent review](../specs/001-directed-maintenance/research.md#where-complexity-accumulated) and [architecture assessment](../design-history/product-architecture-review-2026-12-22.md#1-what-explains-the-repeated-failures) | Three Python modules grew from 4,123 to 4,904 lines in two repair rounds. Further counterexamples survived. The useful question is how many places decide one permission. Line count alone cannot answer it. |
| [Writer admission](writer-admission-2026-12-22.md#recurrence-on-23-december-2026) and [Scala controls](scala-qualification.md#findings-and-negative-controls) | Background maintenance could prevent dispatch. A distinct negative final admission could still allow a send. Suppressing unrelated activity on the private service and retaining a single positive dispatch decision addressed different problems. |
| [Provider authentication](scala-development.md#provider-authentication-failure) | A known model could still fail authentication. Preserve the actionable reason, release and reservation. A new paid dispatch needs its own authority. |
| [Scala qualification](scala-qualification.md#findings-and-negative-controls) | An empty list could mask a prior answer. Two vetoes with different questions could look identical. Preserve each fact and its origin when reducing evidence to a decision. |

## What worked in Python

[The 6,790-commit update](../specs/001-directed-maintenance/research.md#ac31884-assisted-acceptance-2026-12-20)
reached assisted acceptance after an inherited-failure review. Its last full
receipt remained red. Later inspection found behavioral gaps.
[The 290-commit update](v0.2-experiment/9b31adad-evidence.md#what-actually-happened)
delivered one commit in 49m06s without intervention after approval in that
batch. Readiness caught two defects. One complete 41-lane run and final
ACCEPT followed the repairs. History reconstruction and additional checks
came later.

Keep the direct target, repair loop, exact candidate validation, independent
review and conditional local advance. These successes do not measure the
reliability of Scala on another target with a different model, tool surface,
runtime build and five required commits before readiness.

## The observed Scala stop

The private operator summary for the [starting fork](https://github.com/DmytroOrlov/opencode/commit/4ea53684b85af9b02e7492ddaf79a58c9c859d29)
and [selected target](https://github.com/DmytroOrlov/opencode/commit/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0)
records 903 upstream commits and 38 conflicted paths. The previous trial
used 11 reservations and zero full validations. In the new trial a changed
lint entrypoint failed preflight, then two later plan checks passed.
Generation changed seven of 22 approved files, removed nine conflict blocks
and supplied the next turn's checkpoint. A separate Core import still hit
a conflict marker. Plan checks ran zero tests.

On turn seven the second of three edit calls used `Add File` on an existing
797-line Desktop file. The [tool description](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/packages/core/src/tool/patch.txt#L8-L13)
distinguishes creation and update. The [add implementation](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/packages/core/src/tool/plugin/patch.ts#L112-L126)
assumes an empty prior text. The tool reported 178 additions and no deletions.
The observed Git delta removed 619 lines. Matching output bytes cannot
establish that the operation checked the prior version.

[Checkpoint admission](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/src/main/scala/forksync/ImplementRun.scala#L415-L529)
rejected the change after verified writer release. Five files remained
unstaged. The draft, six edit checkpoints and the generated checkpoint
survived. The destination stayed at F0. Seven of 16 reservations and zero
of one full validations were used. There was no shaped candidate, readiness
review, final ACCEPT or promotion. The run is closed.

The [absent-path rule predates generation](https://github.com/DmytroOrlov/forksync/blob/49f0b2076155387007918a3726a6c4933e3f8026/src/main/scala/forksync/ImplementResult.scala#L223-L229).
`NativeEdits.scala` has the same blob at `a198090`, `ab05487` and `a5be658`.
There is no evidence that the generator introduced this rejection.

## Differential checks

[Python in the accepted run](https://github.com/DmytroOrlov/forksync/blob/946cf241486dd6f4d305ecc36a41e1547c6bc265/src/forksync/directed/controller.py#L1806-L1818)
and [Python at the reviewed revision](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/src/forksync/directed/controller.py#L1945-L1957)
have identical `implementation_delta` bodies. They rely on exclusive checkout
ownership, Git and protected-input checks, and a stable terminal snapshot.
[Scala also reconstructs the edits](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/src/main/scala/forksync/NativeEdits.scala#L35-L94).

| Same reconstructed file and synthetic tool evidence | Python checkpoint | Scala decoder |
|---|---|---|
| Add over the tracked path | Saved the replacement | Rejected existing path |
| Update deleting the exact 619 lines | Saved the replacement | Matched |
| Explicit whole-file write | Saved the replacement | Matched |
| Exact update plus an unreported extra path | Saved both | Rejected extra path |
| Exact update plus one unreported trailing newline | Saved observed bytes | Rejected changed result |

The last two rows deliberately violate the writer assumption before the
terminal snapshot. They show protection worth keeping. There is no evidence
of another writer in the real incident. A checkpoint carries no acceptance
authority. Explicit `write` also matched a different original plain file
in Scala. Permission to overwrite, proof of prior contents and agreement
with the final bytes are distinct claims.

**Two counterexamples survive advice to use Update.** Start with a single
line ending in LF. Use an update hunk with `-a-b` and `+plain`. Both sides
succeed on `a-b`. Try the same patch on `a—b` with an em dash. Separately,
use `a-b` and append one context line consisting of a single space to the
hunk. [OpenCode](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/packages/util/src/patch.ts#L313-L383)
produces `plain` plus LF in both cases.
[Scala](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/src/main/scala/forksync/NativeEdits.scala#L207-L240)
cannot locate the hunk. These are isolated algorithm examples.

**The tests select different tools.** The [generation fixture](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/tests/directed/test_scala_procedure.py#L121-L149)
writes through `write`. The [GPT fixture](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/tests/directed/test_scala_campaign.py#L99-L108)
chooses the correct operation before sending it. Running the
[tool selection policy](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/packages/core/src/tool/model-policy.ts#L10-L38)
from the previous starting fork, current starting fork and endpoint with
the two model IDs hid `patch` for Muse Ember and hid `edit` and `write`
for GPT-6.2 Sol Fast. The actual request inventory of each historical
binary would require its original export.

**Display limits leaked into evidence.** The [procedure runner](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/src/main/scala/forksync/ProcedureRunner.scala#L79-L85)
and [replay check](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/src/main/scala/forksync/Procedure.scala#L140-L149)
look for generation signals in 4,096-byte stream tails. In a synthetic
replay all five signals passed. Appending 5,000 bytes produced
`missing generated stages`. Prepending them passed. The supervised run
found every signal. Check retained evidence independently of the excerpt
shared with a model.

**Limits.** The incident numbers come from a sanitized summary. Source
checks matched its 82 digests. The comparative checks used a Linux
Python 3.13 fixture with process adapters, real Git and SQLite, the JVM
decoder and the TypeScript parser and derivation functions in Node with
minimal Result and BOM adapters for plain text. No Mac binary, provider
call or full historical migration was replayed in this comparison.

## What would resolve the design question?

Make OpenCode the single owner of patch interpretation. ForkSync needs
evidence of the authorized effect on a known base. Demonstrate which
observations justify each decision under [FR-006 through FR-009](../specs/001-directed-maintenance/spec.md#functional-requirements)
and the [Constitution](../.specify/memory/constitution.md).

- A rejected operation with proven zero effect should allow the model to correct it within the existing allowance. Show that a bad second operation cannot silently commit the first.
- A known, attributable change can be checkpointed provisionally. Route semantic concerns to engineering and independent review. Carry unresolved concerns forward to one final assessment on a safely completed candidate. Keep promotion separately gated.
- Unexplained writes, contradictory authority, uncertain writers or lost external outcomes still block dependent work. Preserve the evidence and never replay a possibly executed request.

Try these cases with a real native writer and scripted responses on an
unrelated project. Include restart, tamper and both editing surfaces.
Measure [whole-update effort](v0.2-design.md#measuring-product-outcomes-on-real-migrations),
especially coordinator interventions, repeated work, unresolved concerns
and later repairs. A green fixture cannot establish autonomous delivery.

## Before a persistent engineering session

The next input is the outcome of the edit-boundary change, including a
safe stop if that is how it ends. Keep the engineering session separate
from the migration it observes. Continuing the investigation grants no
permission to repeat a delivery, reissue a prompt or renew a budget.

### Three observations from the supervised trial

- Four samples of IMPLEMENT 4 had the same checkpoint and `Acknowledged`
  stage over 180.192 seconds. That turn took 217.461 seconds and produced
  a checkpoint. A two-minute limit on unchanged stages would have
  interrupted useful work. The 120-second limit applies
  to admission and some release checks. A model can work longer without a stage change.
- Two of sixteen live status reads reported `DIRECTED_STATUS_CHANGED`.
  Each next read showed work continuing. [Status checks ownership twice](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/src/main/scala/forksync/ForkSync.scala#L29-L50).
  Retry an unstable read within the original deadline. Never infer a
  terminal decision or authorize a write from that sample.
- The last live sample still showed an acknowledged prompt. After exit 3
  both terminal reads and the journal showed `DIRECTED_UNKNOWN_WORK` at
  checkpoint, with the writer released and an effect still pending.
  Preserve the last sample separately from the reconciled outcome.

### What can happen after an interrupt?

In a disposable repository a Git `reference-transaction` hook paused
`update-ref` at the prepared stage. The harness sent SIGINT to the JVM
alone, waited for [the interrupted wait](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/src/main/scala/forksync/NativeProcess.scala#L125-L160)
to end and closed the controller's lock descriptor. Both interrupted
cases reported `DIRECTED_INTERRUPTED`. Both still showed the old ref
with the inherited lock held. The harness then released the hook and
independently collected the child exit.

| Control | Git exit | Ref after release |
|---|---:|---|
| Ordinary completion | 0 | Advanced |
| Interrupted wait, hook allowed the transaction | 0 | Advanced |
| Interrupted wait, hook rejected the transaction | 128 | Unchanged |

The lock was free after all three exits. This was an isolated Linux JVM
check of `DraftTerminal` and `NativeProcess.writeGit` on GraalVM 25 with
Git 2.56.1. The [caller](https://github.com/DmytroOrlov/forksync/blob/a5be658709dc864c20f3d2610ca38237b0302f44/src/main/scala/forksync/DraftController.scala#L119-L134)
passes a stop check without a local time limit. Verify the public macOS
path with a delayed writer and a stalled observer before unattended use.
An interrupted wait alone cannot establish the outcome.

### Proposed first exercise

1. Use one finding from the next result, a disposable checkout, a scripted
   local provider and no live requests. Allow one hour including five
   minutes for closing. Reproduce the failure, simplify one decision and
   compare the original case with its negative control. Stop on repeated
   failure without new evidence. Record any unresolved issue once.
2. Save the session deadline and evidence location before work starts.
   Keep the [external deadline](scala-development.md#detect-slow-work-without-repeating-it)
   independent of status calls, output and the agent session. Try one
   read per minute with a 15-second limit per read. After two missed
   reads check observer and process health separately. A slow read or
   unchanged checkpoint alone cannot stop or restart a writer.
3. Interrupt the observer during a delayed write. On return recover the
   original deadline, run identity, spent budget and last durable intent.
   Reconcile the actual exit, lock, writers, journal and refs read-only.
   When five minutes remain, stop new work. If needed, send one interrupt
   to the verified controller and allow up to one minute for it to exit.
   Reserve the rest for read-only checks and handoff. Preserve an unknown
   outcome and its evidence if the wait or ownership is uncertain.
   Never send a second request to test whether the first one ran.
4. Require the healthy case to finish, the stalled case to return control
   on time and both interrupted outcomes to survive observation loss
   without duplicate effects. Keep one private handoff with the exact
   revision, checkpoint, outstanding work, measurements and next safe
   action. A later real migration needs its own explicit limits.
