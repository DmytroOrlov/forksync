# Contract: Native Validation Execution and Independent Assessment

[Operator guide](../quickstart.md#when-to-expect-the-full-run) · [Launch and write order](#launch-and-write-order) · [Timeout and release](#timeout-and-release) · [Nonzero exits](#permission-to-assess-a-nonzero-exit)

## Scala local delivery

The Scala controller runs the candidate's protected copy of `script/n.py`
from the checkout with the approved interpreter and environment. The
procedure must print a single absolute ZIP path to stdout. The archive must
contain `receipt.json`, `commands.json` and the referenced command logs.
Source is the exact `head` and `tree`. Require the actual recipe SHA-256,
exit, explicit completion, empty pending list and cleanup records described
below. The initial deferred F0 exit remains unknown. Ordinary Scala delivery requires
exit zero. See the receipt-bound review below for a reproduced failure.

The journal stores preparation before charging, launch possibility together
with the charge, and the actual wait and immutable evidence before receipt
linkage. Only a durable observation permits rebuilding that link. A lost
wait, outstanding process group or unresolved native cleanup blocks
replay and promotion. After release, repair a failed check on a changed
premise. The same failed tree cannot spend another full run. Only a new
readiness pass can authorize execution on a repaired candidate.

A signal number, a truncation flag or an unrecognized interruption value
rules out a green result. Positive lane evidence requires exit zero and
both `ok` and `test_ok` true. Every archive member must pass integrity
checks. Retained archive and stream objects live under their SHA-256
names in `.git/forksync-directed/<batch-id>/`. The current Scala
`verified_logs` index stores each successful lane's log name, byte count
and digest. For each requested control ForkSync compares the complete
line against the original member bytes, then checks the producer digest.
The role sees the pinned observations and eligible sources per control in
`resolution_bases`. Raw logs stay private except for explicitly approved
[public failure excerpts](config.md#scala-delivery-settings). Excerpts are
diagnostics and never establish a control. A display limit never determines
whether a line was produced.

A complete nonzero exit requires an actual failed lane. A command claiming
`ok=true` must have exited zero. A contradictory claim makes the profile
incomplete even when the wrapper reports failure and cleanup is verified.
Keep the wait and archive without repair or failure excerpts. The project
reports `test_ok` separately. A zero exit can still accompany a failed test.
An interrupted, timed out, signalled, truncated or inconsistent execution
cannot authorize another turn. If the receipt supplies `selected_commands`
or `selected`, each must list exactly the unique command IDs in
`commands.json`. The project owns the interpretation of individual tests
and expected selection.
A command's `selection` must have no reported error, missing or unexpected
items. An absent inventory supplies no additional coverage proof.

### Review of a reproduced failure

Scala supports [separate review](#permission-to-assess-a-nonzero-exit)
under FR-011 and FR-012 for [approved comparisons](config.md#targeted-upstream-comparisons).
Existing approvals keep their promotion rules. A complete failed profile
retains successful sibling lanes for their specific controls. The failed
lane never supplies a positive witness.

1. After a complete failed profile, reuse applicable evidence from clean
   upstream E. If missing, the controller runs only the affected check on
   E in an isolated checkout under the approved procedure. Retain both
   sources, commands, exits and failures. Compare the actual failing
   assertion, selection, fixtures and environment.
   A matching lane name or a timeout is insufficient. A pass on E or
   inconsistent outcomes leave the failure open for diagnosis.
2. Record a matching failure as **reproduced on upstream**. Finish the
   remaining checks and repair fork regressions. Neither model may expand
   exclusions, weaken coverage or change the tree just to trigger a rerun.
   Missing execution, uncertain cleanup and gaps in required behavior block
   acceptance even if an upstream failure also exists.
3. If only reproduced failures remain, retain the complete reviewed series
   at a named local ref. Verify writer release and return the checkout.
   Show that ref and the remaining comparisons in `status` from the existing
   journal and native evidence. Keep the destination and accepted pair
   unchanged. No separate exception file is required. Green runs need no
   extra operator decision.
4. Ask the operator to review only the new exceptions. Bind explicit
   permission to the exact candidate, receipt and comparisons. Independent
   final ACCEPT must account for all failures before the conditional update.
   Reuse the unchanged profile and preserve its nonzero exit. The next batch
   can reuse an accepted receipt and assessment without inheriting permission.

The comparison intent precedes creation of the isolated checkout and
process launch. A missing wait remains unresolved and forbids replay.
The full receipt, clean E identity, exact comparison inputs, raw stream
digests, observed exits, cleanup and independent assessment determine the
scope shown by status. A return intent precedes switching to the original
source. A matching explicit authorization precedes reactivating the work
branch. Both switches are reconciled by observing the actual branch, tip,
index and retained refs. Final review and conditional promotion recheck
the original evidence. The accepted receipt keeps its observed exit.

## Invocation and evidence (FR-010)

Freeze the validation authority, authorized recipe path, environment and original F0 recipe. At shaping use `prepare_validation` and `verify_validation` to pin the exact candidate recipe and retain both sets of metadata. IMPLEMENT may adapt the tracked recipe within that authority. Preserve the protected controller copies.

A selected series must be complete before readiness. Record its tip, exact tree and immediate parent for validation. The first commit’s parent identifies the selected endpoint. Changing an intermediate commit changes the tip and requires a fresh readiness decision, full execution and final ACCEPT even if the tree is unchanged.

For new batches, independent ACCEPT first reviews the whole shaped update and the exact recipe against the frozen guide. Route actionable findings to IMPLEMENT. Only readiness PASS permits a full candidate run, including for a clean mechanical draft. The controller alone runs the full profile. Verify the exact clean candidate and protected state before and after execution. Retain the actual child exit, streams, raw native archive and identities. On final review, ACCEPT checks that receipt and reassesses affected conclusions. Reuse an applicable receipt when only a result envelope or supporting evidence needs correction.

Use existing native operational records to bind completion and cleanup to the
actual invocation. For OpenCode this is a narrow read of existing `receipt.json`
and `commands.json`, not a test-report reader. Check exact source/recipe and
observed exit, explicit final completion status, a present empty pending list,
nonempty genuine completed command records, intact evidence and applicable
child/stability-server cleanup. Successful outer-process exit or group exit
alone does not establish reconciliation of separate native groups. The approved
full-mode recipe establishes its own execution scope; ACCEPT assesses its
material adequacy against frozen guidance and reference evidence. Do not infer
scope from AST/private declarations or reconstruct required command/test lists.

Positive writer reconciliation is a separate invariant from successful or
complete test execution. An incomplete receipt, missing command, absent pending
field, empty command list, contradictory state or missing cleanup evidence is
not proof that no native writer launched. Keep the original pending effect and
block replay, restore, further writes and promotion unless the actual relevant
writers are positively reconciled. A conclusively stopped incomplete run may
close the effect but cannot authorize promotion. Preserve lost exits, timeout,
interrupt and failed runs; no retry that replaces the original evidence.

### Runtime evidence for a blocking finding

The full receipt qualifies the exact invocation. [ACCEPT v8](operation-results.md#runtime-citations-with-accept-v8)
also requires the exact lane ID to be authorized for each cited control
before closing review. A successful sibling lane with identical text
cannot substitute. Reject a shared log path with ambiguous command
ownership. An interrupted receipt or an explicitly truncated or incomplete
command log also supplies no observation. The frozen recipe and independent review establish what the
lane ID means. The controller does not infer a focused command from a
lane name or the reverse.

For [ACCEPT v7](operation-results.md#runtime-citations-with-accept-v7)
a claim about a particular runtime observation needs its own citation.
With expected result lines frozen before review, the reviewer can cite
one or more named commands in that receipt. ForkSync opens the protected archive
by digest, looks up the exact command ID and checks exit zero, positive
`ok` and `test_ok`, no interruption and exact line membership in its
verified log. The ordinary receipt checks already establish the command's
source, timeout, log hash and cleanup. A lane can supply part of the proof
when focused checks supply the other required observations. Whole receipt
success, a reference ZIP or a different command's log cannot fill a gap.

No test grammar, coverage inference or new native report is involved.
Only the project can establish that a line comes from an executed
assertion on the intended product path. If no stable result was known at
origin, IMPLEMENT can identify it when addressing the finding or run the
focused checks and supply the actual lines in the evidence-only loop.
Keep the receipt on unchanged premises and recheck it before reuse.
This does not change red policy or authorize another launch.

### Launch and write order

Before creating the child, require [verified shutdown](../data-model.md#closing-the-private-generation)
of the private generation that supplied readiness. A later authorized
review resumes its session in a new generation. This does not consume an
extra model turn or validation allowance.

The initial intent records `phase=preparing` with no run charged. Shutdown,
input verification and opening exclusive output files belong to preparation.
Commit `phase=launch_possible` and the run charge together immediately
before process creation. Preserve any interrupted-run linkage until that
commit. A crash during preparation permits rechecking shutdown, abandoning
the unused intent and repeating ordinary admission under a fresh effect ID.
Preserve any old stream directory. Once launch is possible, absence of a PID,
empty streams or an emitted archive cannot prove that the child never ran.
Without a durable outcome, keep that effect pending and block replay. Apply
the same conservative rule to older intents without a phase.

After the actual child wait and collection of process/cleanup observations,
retain stdout, stderr and the raw archive by digest, then journal their exact
references, observed exit, before/after workspace and Git identities in the
pending validation effect before materializing the final receipt. A resume
with this observation but no linked receipt reconstructs the same receipt
from retained evidence, with the original observation time and consumption;
it does not reread mutable output paths or launch another validation. Reject
changed evidence or drift since the observation. This closes the receipt
materialization/linking crash windows, **not** loss of the original wait
result before the observation was durable. Such loss remains
`DIRECTED_VALIDATION_EXIT_LOST`; never infer a wait result from the archive.

### Timeout and release

A native lane can time out and still record a real signal exit, intact log
and explicit cleanup. Retain the timeout as an execution gap. If the controller
deadline instead interrupts the recipe mid-record, check the actual nonzero exit,
the bound private workspace and process groups using the interruption recovery
checks. Missing proof keeps the effect pending. Commit verified cleanup and the
handoff to IMPLEMENT together, leaving the incomplete receipt and consumed run
in place. For both fresh and recovered timeouts, proceed automatically when
the repair turn and another validation run fit the remaining budgets. Only an
operator interruption can restart the same approved invocation. A timeout
requires a repaired candidate, applicable readiness, complete validation and
independent final ACCEPT.

Record the full and non-remote refs hashes from one Git listing. Compare the
full identity through the write. A subsequent tracking update can be ignored
only after positive writer release, with an exact non-remote digest, local
configuration and workspace. For prompts the quiescent terminal snapshot must
match the full admission identity. For validation the retained exit and native
cleanup evidence must establish release. After waiting for quiescence, recheck
the workspace and Git identity before closing a stopped validation or admitting
repair or restart. A legacy full hash must still match exactly.
Tests exercise pushes to a disposable local remote across recovery
and reject changes during writes, changes to tags or configuration, and
missing release evidence.

### Evidence for a repeat on an unchanged tree

Link the prior complete red receipt, exact candidate, IMPLEMENT turn and
focused evidence to the next readiness dispatch. Compare observations
on the tree by command, working directory, output and outcome. Ignore
new call IDs and common clock, date and elapsed-time changes. A repeated
summary cannot cancel genuinely new observed evidence.

A native shell exit describes the shell. Preserve raw output and unknown
`child_exit_code` and `source_at_command` as such. A known child failure,
an incomplete command or a pipeline or command chain with unknown child
status cannot be selected as a passing check. No project log parser can
supply an authoritative exit here. The reviewer selects an eligible
`retry_check` and assesses the actual source, working directory, affected
operation, changed premise and relationship to the failure. A successful
check in a different package by itself resolves nothing. The controller
can verify the citation and eligibility. Semantic relevance, invisible
intermediate changes and wrapper behavior remain review limitations.

An unchanged tree gets one autonomous retry. Preserve every full receipt.
Further qualification needs explicit `--retry-validation` and new context
for that exact candidate and receipt. No new waiver follows from a focused
check. Historical validation order and permissions stay frozen.

## Before a first batch

The first target run normally reuses exact available evidence or explicitly defers initial F0 measurement in its approved plan. Without exact evidence, `--measure-f0` or a named mandatory repair invokes the approved F0 recipe under the repository lock. Record intent in [local state](../data-model.md#local-state-before-a-batch) before launch. Verify the observed exit, process and observed lane release, workspace, Git identities and native archive. The final candidate still needs its own validation. A released process can leave an unusable ZIP. A complete measurement can have a nonzero exit. Neither condition is a green result. See [recovery and its current limitation](../quickstart.md#pre-batch-measurement-recovery-versus-batch-resume).

## Acceptance and reference evidence (FR-011–012)

Retain sufficient applicable reference evidence by digest, exact source
identity and approved applicability. Retain any complete exact F0 measurement
and operator-approved admission disposition under the selected authority. Only
a new approved first-target plan can defer measurement; the frozen authority
records `f0_qualification` with exact source, recipe and guide identity, unknown
exit and required final exit zero. No reference receipt is synthesized. Known
red, incomplete or unresolved measurements are not bypassed. A named
F0 repair may be mandatory work before ACCEPT under FR-011, not a waived failure.
Obtain E evidence for claims needing it; no unconditional E/T receipt at init
for either red policy. Do not require fresh full runs or new
serialization when retained evidence suffices. T is context unless qualified
for current E. Reference exclusions are not executed failures. Native logs may
omit passing identities; preserve that limitation rather than manufacture them.
ACCEPT uses raw reports, changed assertions/fixtures/entrypoints and focused
native checks to establish material coverage and explain every observed failure.
A matching name, file or historically red lane is not proof of equivalent
behavior or of a nonblocking inherited failure.

Verify each reference against actual source, archive digest and its own recorded recipe identity; not the final recipe hash. Preserve any complete F0 evidence and require evidence of applicability for materially different procedures. If F0 is unmeasured, perform only necessary material comparisons in a disposable independent checkout using the frozen source/recipe. ACCEPT reviews changed native entrypoints, coverage and exclusions; no automatic requalification solely for different legitimate recipe bytes and no new parser/inventory. The final receipt must match the exact pinned candidate invocation.

A compact `validation_qualification` status view is generated from the retained receipt (candidate/source identities, recipe and frozen guide hashes, exit/completion/writer observations, archive hash). It does not itself qualify execution or replace the raw receipt. Exit 0 still requires independent final acceptance. On the ordinary first or repeat target path, complete nonzero validation returns to IMPLEMENT. Keep the red receipt. For the one possible retry on that tree, require a new successful shell observation. Independent ACCEPT checks whether the affected native command really passed and explains any decision to retry in `validation_assessment`. The controller requires a new readiness PASS before repeating the profile. A second red on that tree needs a material repair or a blocker. Bind the final green receipt to independent final ACCEPT.

When OpenCode reports only a shell status, restrict retry evidence to one
direct program with literal arguments. Exclude shell negation, pipelines,
chains, redirections, substitutions and shell wrappers. Keep the actual
command, working directory, output, shell status and any contrary child
metadata. A zero shell status cannot establish an unknown child exit,
the source at execution, or the relevance of the command. Independent
review must assess the selected observation against the failed lane.

### Permission to assess a nonzero exit

Under an explicit inherited-failure policy a nonzero exit blocks unless
the run is complete, writers are reconciled, frozen policy expressly permits the
observed inherited-failure class, applicable executed reference evidence exists,
and the exact independent final ACCEPT explicitly explains the failures against
that evidence and establishes required behavior. Preserve the real nonzero exit.
An unresolved failure, missing mandatory execution/evidence or lost exit is not
waivable. No automatic blacklist expansion or weakened mandatory behavior.

In Python, a held complete red candidate can receive explicit, receipt-bound authorization
for the same independent final gate with focused executed comparison evidence
(`resume --review-inherited-red ZIP`). The source/recipe identity and actual
semantic applicability of the comparison require independent review: the
controller verifies its bytes and binds the approval to the unchanged candidate,
retained receipt and original authority, not to individual framework cases.
The real exit, complete execution, cleanup, independent assessment and finding
closure remain mandatory; an approval is not a waiver. Repeat admission uses
the actual accepted receipt and assessment, not a fabricated green measurement.

The controller enforces actual execution, evidence identity, policy, current
finality and reported missing mandatory evidence. ACCEPT owns semantic adequacy.
We deliberately do not have machine proof that ACCEPT enumerated every failed
test or judged it correctly. Retain the explanation and native evidence for
review. No framework parsers, AST analysis, `observations.json`, specialized
finalization attestation, universal per-test inventory or disposition registry.
Optional precomputed summaries may aid the agent but are not promotion authority.
Do not relocate rejected machinery into a plugin/adapter or a second maintained
project registry. Expand only for a demonstrated material product need.
