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

## Decision for new approvals

Use OpenCode's prepared edit permission and tool completion hooks in the
private server. OpenCode owns parsing, matching, formatting and operation
selection. ForkSync owns admission and the released result. Keep the old
reader solely for frozen approvals. Do not retry a closed turn.

| Wrong action | Owner and evidence |
|---|---|
| Add replaces an existing path, possibly after a valid first operation | The private adapter checks all native prepared destinations together before permission. Deny the call and explain how to update the existing file. |
| A second matcher rejects a valid edit or treats a display as proof | The adapter records actual bytes by digest and file modes around the native effect. ForkSync ties the observation to the exported call and checks the chain from Git. |
| A partial, unrelated or later write enters history | ForkSync requires complete evidence, release, the exact terminal delta, index and retained tree under the repository lock. Preserve contradictions without resending. |
| An attributable but incorrect change reaches the destination | IMPLEMENT carries work and failures forward. Independent ACCEPT owns unresolved objections and the final verdict on the exact validated series. |
| A diagnostic tail hides a completed stage | ForkSync checks entire authenticated streams. Only the bounded excerpt is disclosed. |

A stable final snapshot alone admitted both fault controls. Replaying a second
patch language rejected native matches. Neither provides the missing observation
at mutation time. Exclusive ownership and a trusted private runtime remain
necessary. A concurrent write indistinguishable from the native effect inside
its observation interval cannot be excluded. These controls do not sandbox
project code.

### What changed in Scala

The approval binds `forksync-scala/edit-1` and the SHA-256 of
[the private adapter](../src/main/resources/observe.mjs). Earlier approvals
keep their original prompt, digest and reader, including both forms of
`reports-3`. They cannot acquire the new semantics by resuming.

1. Under the checkout lock, verify the saved index snapshot and install the
   adapter only in the leased server's private configuration. Before charging
   or sending, require the observer's process, checkout and index identity.
2. OpenCode prepares its normal operations. The permission hook can narrow
   an existing grant. It checks every destination before the call writes.
   On first touch it compares the file with the index blob and mode, then
   uses the previous observation. A refused false Add can be corrected
   inside that prompt. Use one operation per path and split moves.
3. Before granting a write, sync its intent with session, assistant, call,
   paths, kinds and prior fingerprints. On completion attach the intent
   digest and observed results to the native tool metadata. Preserve the
   actual input and result together in the verified turn export.
4. After release [Scala](../src/main/scala/forksync/EditReceipts.scala)
   checks the two inventories, the chain from the anchor blobs, all final
   paths including net-zero changes, and the complete Git delta. Check again
   around staging and retention. Keep the existing index, tree, parent,
   protected-input and ref guards. Missing proof or an unpaired intent
   stops adoption. An incidental display difference has no vote.
5. The checkpoint preserves attributable work. Semantic findings and
   contrary checks still travel with the review history. Readiness, one
   green receipt for the exact candidate and independent final acceptance
   remain prerequisites for conditional local promotion.

Generation and replay now search the complete verified streams with a
bounded overlap. A match can cross a read boundary but cannot cross streams.
The first generated validation lane uses the same scanner. Only the existing
2,048-character operation excerpt goes to the roles. The maintained
project owns its generator, ordering, coverage and lint decisions.

### Qualification and one supervised outcome

The tested arm64 Native Image had SHA-256
`3946fcc954e13583ef4bb28ed3ba4b89bf95c215f4187ea7d30f0fdef5996130`.
It was built from the implementation over `3d83123` before the later
documentation changes, including `ed220b2`. GraalVM 25 ran 163 tests
successfully. The opt-in external lock case was canceled in the suite
and passed separately with a real owner and a negative trial.

* With the same installed OpenCode, the old controller stopped after
  replacement. The new one refused the entire multi-file false Add before
  even its first creation. The scripted correction retained the exact
  797-to-178-line replacement, a creation and both native matching examples.
  Another fixture verified the next prompt's anchor. Native write and edit
  also composed on one path.
* Incorrect prior bytes survived the attempted overwrite. Later byte
  changes and an extra file remained unstaged after restart. Missing proof,
  interrupted effects, changed modes, lost waits and uncertain dispatches
  stayed blocked. A five-commit fixture delivered through generation,
  preflight repair, validation and independent ACCEPT. A separate contrary
  check survived correction and restart and blocked promotion.
* The fresh migration stopped at an explicit IMPLEMENT hold after 11 of
  16 reservations and 34m41s wall time. It retained ten engineering
  checkpoints and one generated checkpoint above the draft. All 31
  completed patches reconciled. The first lint preflight failed, two
  later preflights passed and generation verified seven changed outputs.
  No live false Add was observed. The controlled refusal remains the
  evidence for that case.
* Two conflicts remained. The Core registry had 80 slots for 81 sorted
  modules. Each side omitted a required migration. The approved client
  operation could not run Core's generator. The CLI suite loaded, but
  startup failed before eight lifecycle assertions could be established.
  In Desktop a denied shell edit and a mismatched native Update left the
  619-line region intact. The approved edit surface had already demonstrated
  an exact replacement on that input in isolation.
* Four unstable status samples were superseded by terminal reads. The
  journal and Git agreed on release, no pending effect and an unchanged
  destination at F0. No shaped series, readiness, full validation or final
  review occurred. This checkpoint is for inspection only. A future design
  must account for Core's conditional schema and migration writes before
  authorizing generation. There is no authorization here to rerun.
