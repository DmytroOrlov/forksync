# Contract: Invocation Data and Operation Results

## Scala draft evidence

Before creating checkpoint zero, the controller uses a private Git index
for any [F0 restorations](config.md#scala-draft-authority). It verifies
the governing entries against F0 and every other entry against the raw
merge. It pins the raw merge evidence, the provisional commit and any
restoration in the draft intent before publishing refs and activating the
work branch. A distinct raw merge tree has its own retained ref. Recovery
checks the same tree relationships. The role sees the unresolved paths
at checkpoint zero in `draft.conflicted_paths` and the original stages
under `git_evidence`.

## Scala one-turn boundary

The Scala entry point uses the packaged v8 body and the IMPLEMENT footer
below. The protected locator includes frozen F0 files, the initial history,
merge stages, missing stages and a Git patch with expanded source context.
Private native messages and decision proof stay with the journal. A single
reservation covers all tool exchanges. The positive admission and possible
dispatch marker commit together before the only permitted prompt POST.
Recovery after that commit can never send. A valid report and a checkpoint
are separate outcomes. Incomplete evidence or a reported hold can coexist
with saved, verified edits. There is no clarification or ACCEPT in this mode.

## Scala delivery

The delivery approval binds each invocation to a purpose, checkpoint,
instruction, session, model, protected input hashes and exact prompt.
At publication the controller records the private directory and file
identities before an exclusive rename. After verified release the same
directory moves to the turn's private archive. This frees the shared locator
before dependency tools or the next invocation use it.

New Scala runtime approvals specify `input_format: multiline-json/1`.
The protected state and history use multiple lines so the native reader
can page through large records. Keys have a reproducible order with large
inventories last. Approvals without this marker keep their original bytes
and prompt. The journal and authority hashes use their existing encoding.

Each delivery regenerates the Git patch for every turn. On filesystems
that support cloning, the controller can clone the previous private patch
into staging, compare it with the new bytes and rewrite the changed tail.
The files have separate identities. A fresh exclusive write handles
filesystems without cloning. The same complete hash check precedes
publication in both cases.

The Scala v8 footer points to `batch-state.json`, `history.json` and
`changes.patch`. ACCEPT receives the ordered reference and actual commit
diffs. Its session is separate from IMPLEMENT and resumes across verified
generations. The decision must follow the last tool in the successful final
assistant. Whitespace, diagnostic output and unrelated idle messages grant
no authority. A malformed decision may still leave a verified checkpoint.

For new Scala series approvals, a `continue` report may include provisional
`owners`. They remain in the recorded decision and confer no authority to
shape history. Supply complete assignments for new or ambiguous changes
on `ready_for_acceptance`. The controller supplies `previous_owners`.

Scala uses the owners, finding refs, restricted clarification and v8
citations below. By default use exact verified lanes for project checks.
Optional [approved direct checks](config.md#scala-delivery-settings) can
supply `current` or a W reference from an unchanged turn on the same
candidate. Inspect `history.json` for the native message digest, command
index, output and shell exit. Child exit and command-time source are
unknown. For current approvals, each cited command must itself apply to
the shaped recipe. An ordinary alternative cannot make a different F0
recipe eligible. The first qualifying check keeps its original index.
A command in a finding grants no permission. A question with no
applicable evidence remains open. A review correction on unchanged evidence
reuses the applicable receipt.

A running or background shell cannot witness completion. After idle,
verify session, jobs, peers, process family and the complete history before
closing the private generation. A strict continuation preserves both
exports, invalidates the answer and prevents checkpointing. Ownership
and absence still need independent verification.

Under reports-4 and reports-5 a failed foreground call can retain a shell ID on native
interruption. Only the approved command, a durable cancellation for that
session, an explicit interruption error and interrupted terminal idle
together identify this case. Keep the command incomplete. A stopped turn
can retain earlier verified edits only after normal writer reconciliation.
Never treat this as a successful check or resend the prompt.

In a Scala `comparison` turn, ACCEPT reviews all remaining final questions
using `upstream_comparisons` and the candidate receipt. Verdict
`reproduced` requires the ordinary PASS fields, explicit assessment and
finding resolutions. It permits returning the candidate for operator
review only. A plain PASS cannot replace that decision. Only a separate
`final` PASS with the exact `review_authorization` in the manifest can
support conditional promotion of that nonzero receipt.

## Dispatch text (exact composition)

Ordinary engineering and review use the following composition.
[Restricted clarification](#automatic-report-clarification) has its own
report-only prompt. ForkSync validates the confirmed result with the
ordinary IMPLEMENT schema.

The [invocation builder](../../../src/forksync/directed/results.py) combines
the frozen [instruction body](config.md#schema) with the following footer.
The diagram shows the two possible identity lines. Each dispatch uses one.

```
<instruction body bytes, sha256 == frozen hash>
## Controller invocation
Batch: <batch_id>  Role: implement|accept  Purpose: implement|readiness|final|final_followup
Current checkpoint: <commit> (tree <tree>)        [implement]
Final candidate: <commit> (tree <tree>, parent <immediate parent>) [accept]
Batch state: <actual instruction-pair locator> (contains verbatim outstanding findings and evidence references)
<guidance for the dispatched purpose, available evidence and frozen policy>
<allowed decisions and concrete fenced example under forksync-text/2>
```
The body bytes are the frozen versions from the configuration contract. The invocation
footer, result schema and locator together form a new effective prompt version;
retain its hash and exact submitted text. Regenerate batch-state per turn at the single locator the
body names. Keep verbatim ACCEPT findings once there and complete reports by
reference, rather than duplicating findings in a potentially oversized prompt.
The controller supplies the authoritative review purpose/scope and exact
required evidence IDs. ACCEPT must assess the whole dispatched scope, not choose
or transcribe it into the result. The recorded invocation and frozen authority
own its identity; the reviewer echoes the exact purpose and a short reference to this dispatch.
ACCEPT reads the native evidence, addresses all observed failures and material
coverage uncertainties, and explains any policy-permitted inherited red against
applicable reference evidence. No generated inventory of tests or coverage IDs.
Keep full evidence in protected referenced files, not embedded inventories.
The revised footer/result envelope has its own effective prompt identity;
the historical instruction bodies remain unchanged and do not prove its reliability.

## Representation and origin

New dispatches record `representation_version=forksync-text/2`. Only the
[verified native decision part](../data-model.md#decision-origin-and-admission-t032)
is eligible. Use a single terminal triple-backtick fence with optional
lowercase `json`, one standalone object, or explanatory prose, a blank
line and the complete object. LF and CRLF, JSON whitespace, nested values,
ordinary explanatory braces and blank lines inside JSON are supported.
A fence starts on its own line. The first formal opening owns the remainder.
A JSON object after an inline label still counts as a competing opening.
Whitespace between its opening brace and the first key can include line
breaks. Moving a key to another line cannot hide an earlier decision.
A competing object, incomplete fence or trailing prose prevents a decision.
Scan the terminal assistant's substantive text parts with LF separators
for earlier formal openings, including an opening brace in one part and
the first quoted key in the next. This scan can only reject competition.
Decode the complete decision solely from the last eligible part. Diagnostic
JSON in an earlier tool step is outside this grammar.

Decode once with unique keys, valid Unicode and finite JSON values, up to
4 MiB in the selected part. Apply identical field checks to every spelling,
including negative results. Keep the exact original bytes, zero-based
half-open UTF-8 byte interval within the part, fragment digest, form and
canonical result digest. Local normalization consumes no turn. A missing
version denotes the historical fence contract. Replaying a historical report
with a different version is diagnostic only and never grants authority.

## Batch-state (at the instruction-pair locator, generated `batch-state.json`)

This abbreviated final review illustrates the fields. The controller
supplies real paths, bindings, digests and the exact evidence available
to the role. `review_purpose` is null on IMPLEMENT. Only ACCEPT receives
`review_ref` and `evidence_bases`.

```json
{
  "schema_version": 1, "batch_id": "...", "role": "accept",
  "repository": "/absolute/checkout", "work_branch": "...",
  "review_scope": "<full approved scope>", "review_purpose": "final",
  "review_ref": "R123456abcdef", "evidence_manifest_sha256": "<full manifest hash>",
  "evidence_bases": ["candidate", "authority", "recipe", "validation"],
  "objections": {}, "git_evidence": "<absolute path to git-evidence.txt>",
  "U0": "...", "F0": "...", "E": "...", "T": "...",
  "allow_inherited_preexisting": false,
  "remaining_obligations": [],
  "validation_retry": null,
  "readiness_review": {"turn_id": "...", "role": "accept", "purpose": "readiness", "status": "succeeded", "request_hash": "...", "report": "<path>", "candidate": {"commit": "...", "tree": "...", "parent": "<immediate parent>"}},
  "draft": {"commit": "...", "tree": "...", "clean": true, "conflicted_paths": [], "evidence_ref": "<absolute draft evidence path>"},
  "current_checkpoint": "<commit>", "current_tree": "<tree>",
  "final_candidate": {"commit": "...", "tree": "...", "parent": "<immediate parent>"} ,
  "authority": {
    "fork-contract.md": "<absolute protected input path>",
    "fork-keepers.md": "<absolute protected input path>",
    "fork-seams.md": "<absolute protected input path>",
    "validation-authority.md": "<absolute protected input path>",
    "constitution.md": "<absolute protected input path>"
  },
  "validation_recipe": {"path": "<absolute prepared recipe for this invocation>", "argv_prefix": ["<python>", "<absolute prepared recipe>"], "command": "...", "environment": {}, "sha256": "..."},
  "runtime": {"executable_sha256": "...", "implement": {}, "accept": {}},
  "latest_validation": {"receipt_id": "...", "candidate_commit": "...", "candidate_tree": "...", "exit_code": 0, "execution_complete": true, "writers_reconciled": true, "raw_receipt_ref": "<absolute archive path>", "stdout_ref": "<absolute path>", "stderr_ref": "<absolute path>"},
  "reference_evidence": {"f0-full": {"candidate_commit": "...", "candidate_tree": "...", "applicable": true, "archive": "<absolute protected archive path>"}},
  "review_followup": null,
  "previous_implementation": "<absolute path to IMPLEMENT report>",
  "previous_review": "<absolute path to readiness report>",
  "open_findings": [],
  "history": "<absolute history index path>",
  "budget": {"turns": 2, "validation_runs": 1, "active_seconds": 120, "max_model_turns": null, "max_validation_runs": null, "max_active_seconds": null},
  "execution_boundaries": "<explicit operator-owned restrictions>",
  "validation_environment": "<exact native invocation and cwd/environment guidance>",
  "boundaries": {"protected_paths": [".git/**", "<agent-inputs-dir>/**", "<validation authority>"], "git_mutations": "forbidden", "live_services": "forbidden"}
}
```
The example shows ACCEPT with a receipt. For new batches,
`remaining_obligations` carries the last successful IMPLEMENT turn's remaining
work. Before the first full run on a candidate, `latest_validation` is null.
When set, `validation_retry` identifies the previous red receipt by
`receipt_id`, the IMPLEMENT turn by `turn_id` and the visible evidence path
by `focused_commands`. Its `checks` maps local C references to zero-based
command indices and digests of the compared facts. A focused check may come from an earlier IMPLEMENT
slice on the same candidate and receipt since the last review. Check the
affected behavior against those observations.
At final review, `readiness_review` links the applicable turn in the history.
The controller sets `allow_inherited_preexisting` from the frozen policy or
the [authorization for this exact red receipt](cli.md#engineering-evidence-and-progress).
In the latter case `inherited_red_review` includes the comparison path.
A deferred first measurement appears as `f0_qualification`. It supplies
no PASS or FAIL for F0.

For new batches, both roles receive `original_recipe` with F0 metadata and a protected readable copy at `path`. IMPLEMENT receives the configured working path in `validation_recipe`, using the original interpreter and environment. Its bytes may change during engineering, so no dispatch hash represents command-time source. Restore valid regular source before use. ACCEPT receives the pinned invocation with `metadata_sha256` and a readable `source_copy` for comparison. Its manifest includes the exact `candidate_recipe` metadata reference. Each `reference_evidence` entry includes its own recorded `recipe_sha256`. The latest validation retains its own `argv`, `recipe_sha256` and `recipe_metadata_sha256` across repairs. Authorities without the evolution marker retain the original protected project path and F0-only invocation.

Use resolvable paths from the actual checkout, not paths relative to an
unspecified base. The `authority` and `validation_recipe` maps above follow
successful pilot inputs; controller-side hashes and canonical metadata remain
protected in the durable record, not a second authoritative agent map.
`history.json` indexes retained turns, reports and protected focused-command
evidence. Match the terminal assistant and tool call to the current turn.
Retain available shell diagnostics even without a structured exit. The
`exit_code` from tool metadata has `exit_scope=shell`. An unobserved
`child_exit_code` remains null even if output reports a lane failure.
Use native reports for child results. Source reads link path and output
digest to the report without copying file contents. Admission checkpoint
and terminal workspace observations leave `source_at_command` unknown. Controller originals remain separate from verified disposable
agent-visible copies. Preserve original reports and raw receipts by identity;
never expose credentials or unrelated private evidence in the agent inputs.
Exact instructions and compact factual inputs, not preselected engineering
assignments, drive each role.

For both roles, `knowledge_proposals` is required. Use `{}` for no proposals.
The only allowed keys are `keepers` and `seams`. Each present value is one
non-blank string without NUL. Combine related notes in that string. Lists and
nested objects fail the result check. A proposal alone cannot amend frozen
knowledge or satisfy an outstanding obligation.

### Functional series

For a selected series, the invocation binds `reference_series` in delivery order. IMPLEMENT sees unresolved paths in `needs_owners` with 1-based reference slots as hints, any `series_issue` and `previous_owners`. On `ready_for_acceptance` it may supply an `owners` object keyed by repository-relative path. Supply unresolved assignments and applicable previous explicit choices for the resulting E-to-checkpoint delta, including new files. The project's approval-bound history policy governs responsibility. The hint arrays list historical slots, not the order of hunks.

`previous_owners` is input only. New series IMPLEMENT dispatches bind its
canonical JSON digest as `previous_owners_sha256` in the manifest before
submission. A ready result with an explicit `owners` object can redundantly
echo that exact input map. Record `ignored_input_echo` in the decision proof
and omit the echo from the decoded decision. Keep the complete original
fragment and digest. Only `owners` supplies assignments. A changed echo,
duplicate key, another unexpected field or a missing dispatch digest still
blocks the result. No prior rejection is reinterpreted.

For new approvals the controller uses the Git versions when the path's reference transitions connect from E to the checkpoint, including modes. A sole owner's identical file is also preserved if its mode and blob match. Where E diverged, a contiguous series permits projecting each relevant prefix independently onto E. A conflict on that path or a different final entry prevents using the projection. Matching versions take precedence over any proposed assignment. The retained proposals in `previous_owners` describe what IMPLEMENT requested. Inspect the actual commits for the result. Older approvals retain their original override rules.

- An integer assigns an unresolved path to one slot. An adapted path with one historical owner defaults to that slot. If the architecture requires a transfer, assign it explicitly and explain why in the IMPLEMENT summary.
- `[1,2]` assigns two zero-context Git diff hunks to separate slots. Within a hunk use a nested list for each deleted then added line, e.g. `[[1,1,2]]` for one deletion and two additions. Regular text only. Assign binary changes as whole files.
- `"reference"` explicitly keeps earlier mixed-path versions where the reference starts at the same mode and blob as E and transitions connect. The last reference owner takes the migrated version.

Unassigned or invalid changes and empty slots return to IMPLEMENT before readiness. Repeating the same unresolved issue on the same tree holds. ACCEPT independently inspects each parent-to-child diff in `final_candidate.series`, including automatically assigned paths, against its reference and the project policy. Misplaced changes are blocking readiness findings even when the final tree matches. A correction that changes only ownership still requires fresh readiness, validation and final review on the new tip.

### Git navigation and candidate knowledge

`git_evidence` compares only U0, F0, E and the current checkpoint or shaped C. The first line contains the pins. File rows end with the literal path and four object IDs in that order (null for absence). An optional leading topic string or list preserves F0 Seams associations. Each file appears once. Group omissions count distinct members absent from the whole view. Groups and directory totals overlap. The view includes exact Git commands for omitted paths, modes and hunks. Stem children and rename candidates are leads. Establish actual owners from source and behavior.

The v6–v8 bodies receive checkout-relative `knowledge_paths` and a `proposals` path (null when empty). The index groups exact text under K keys with all originating turns and proposed documents. Number the first appearance of each distinct text in turn order, sorting the document keys within each turn as in the journal. An earlier invocation that assigned different keys remains unverifiable. Never renumber its evidence. Treat it as untrusted evidence. IMPLEMENT writes verified material changes before shaping, retaining established controls and respecting protected paths. ACCEPT compares actual candidate passages with frozen originals and source. A required correction, including one discovered at final review, is a blocking finding. Optional suggestions can be deferred with a reason and next trigger.

### Finding identities

ACCEPT assigns an ID such as `F2` within its own review. The controller
prefixes it with the source review turn ID. In each subsequent dispatch,
`open_findings[].id` contains the full `<review_turn_id>:<local_id>`.
Two reviews can each have an `F2`. These are separate obligations.

For new prompts, copy the short `open_findings[].ref` from the current
batch-state, for example `T5.2`. The first number denotes the dispatch
within the batch. The second is the position in the sorted list of open
canonical IDs. The manifest freezes the one-to-one map before submission.
Full IDs remain valid. The raw report is preserved and the parsed result
uses canonical IDs. Earlier prompts without a map accept only full IDs.
An interrupted dispatch keeps its exact map through reconciliation.
A fresh turn assigns new references.

- IMPLEMENT lists exact dispatched IDs in `findings_addressed`. A readiness
  claim must cover every outstanding blocking ID, including those marked
  addressed that still await independent closure.
- ACCEPT lists exact dispatched IDs in `resolved_finding_ids` only after
  verifying them. A new finding's `id` and the corresponding evidence-only
  entry in `missing_evidence` use that review's local ID.
- With ACCEPT v6–v8, `open_findings` also shows the original candidate and latest addressing turn. Put trigger and consequence in `evidence`. Set optional boolean `runtime` true when an observation is required. If the source is now sound but the witness is missing, return FINDINGS with the existing short ref or full ID in `missing_evidence`, without creating a duplicate. The controller expands the reference and keeps the question open. New local IDs should be distinct from open references.
- Unknown, stale and duplicate references reject the result, including a
  short and full ID for one item. Only the narrow transcription case below
  can request a fresh list automatically.
  The controller never infers an ID from its suffix or repairs a typo. See
  [the observed two-review case](../research.md#ac31884-finding-id-hold-2026-12-19).

## Automatic report clarification

1. Verify the native source, terminal boundaries, ordered permissions,
   attribution and workspace as usual. Apply the existing JSON grammar and
   exact input-echo rule first. Never search for another answer after a
   parsing failure. Preserve every rejection with its own native evidence.
2. On new approvals with independent readiness, consider only one decoded
   IMPLEMENT object with explicit `ready_for_acceptance`, a nonblank summary,
   no substantive blockers or remaining obligations, and no unexpected keys.
   A missing schema tag, missing or wrongly typed empty list, or malformed
   `knowledge_proposals` can qualify. A conflicting schema, unknown proposal
   key, missing judgment, proposed runtime controls, non-object ownership map,
   duplicate, split or competing decision, HOLD or evidence gap cannot.
   A review verdict always requires independent ACCEPT with the actual
   evidence. No review permission can be produced by a format turn.
3. Require complete blocking claims or one mistyped full or short reference
   in place of one blocking ID. A bare local ID, duplicate alias or omitted
   claim fails. Send the original decision, original reference map, current
   IDs and finding text, checkpoint, receipt ID if any, required shape and
   field diagnostics as data in the prompt. For a mistyped reference,
   require the complete corrected list using current refs or full IDs.
   Otherwise resolve valid original refs using the original map and keep
   the exact claims. Never select an ID from its suffix.
   If the complete prompt exceeds the approved bound, stop before submission.
4. Use the approved IMPLEMENT binding in a separate session with exactly
   `[{"action":"*","resource":"*","effect":"deny"}]`. Check readback at
   creation, admission, reconciliation, interruption and finality. Reject
   tool events even on a native success. Require the exact prior workspace
   and Git identity. A permission or writer failure stops the operation.
5. Parse the fresh response from its own terminal part under ordinary rules.
   With `fields/1`, require explicit `ready_for_acceptance` and corrections
   for the requested fields. For example, if only the empty obligation
   list was malformed, the complete reply can be
   `{"status":"ready_for_acceptance","remaining_obligations":[]}`.
   A model can instead veto with `{"status":"hold","blockers":["reason"]}`.
   The historical boolean marker still requires a complete report.
6. For a confirmation, assemble the result from the frozen dispatch and
   the corrected fields. Retain the summary, owners, valid proposals and
   optional finding claims. Accept identical echoes. Reject attempts to
   change a retained field or introduce a new one. A malformed note under
   one key requires correction only under that key. Omitting it leaves it
   invalid. A valid sibling stays in the independent review even if absent
   from the reply. Validate the whole result again. No new runtime controls,
   changed decision or continuation. A new HOLD remains a veto. Only the
   newly confirmed and validated result can propose knowledge or mark
   findings addressed. Actual command evidence remains with its original
   producer. Recheck unchanged premises, novelty when required, command
   identity and outputs before use. Independent review alone closes findings.
   A changed candidate requires fresh qualification, including history-only
   changes. An unchanged one can reuse a verified full receipt.

## IMPLEMENT result (`forksync-implement-result/1`)
```json
{"schema_version": "forksync-implement-result/1", "status": "ready_for_acceptance",
 "summary": "Resolved the integration conflict and checked admission.", "remaining_obligations": [], "findings_addressed": [],
 "blockers": [], "knowledge_proposals": {"seams": "The endpoint owns admission."}}
```
Controller checks: schema exact, status enum, non-empty summary;
`hold` requires reasons; `findings_addressed` entries must reference open
findings. A `succeeded` native turn with no valid envelope, or `ready_for_acceptance`
with unaddressed open blocking findings or remaining mandatory obligations, is *incomplete*. HOLD unless eligible for the restricted clarification above. A repair claim is not closure; retain the finding until independent verification.
Use `continue` for a useful partial slice with no blocker. List concrete
`remaining_obligations`. Keep checkpoints and new observations available to
the next IMPLEMENT turn. A continuation schedules neither ACCEPT nor the
full profile. `ready_for_acceptance` requests independent review of the
whole selected update after known repairs and focused checks. Preserve
attributable checkpoints even when the result envelope is incomplete.

Without an edit, explain the changed premise in `summary`, list remaining
obligations and supply a new correlated observation. Neither a new call ID
nor a shell exit alone establishes progress. The roles judge relevance.

For a blocking defect limited to missing evidence, ACCEPT includes the local
finding ID in `missing_evidence` on FINDINGS. IMPLEMENT can provide new
observations in one or more turns and address the assigned IDs. On the same
candidate, every blocking finding must qualify. Before validation, send the new
evidence back for readiness review. After validation, recheck the complete
receipt, exact invocation and workspace before reuse. The followup includes `findings`
and `evidence` keyed by turn ID. Independent final ACCEPT must assess the
evidence, unchanged material premises and explicit closure. Changes to
source or procedure require fresh applicable validation. Hold on unresolved
environment drift. Approval of new red remains outside both roles.

### Controls for an addressed runtime finding

With IMPLEMENT v7 or v8, for an addressed runtime finding **without** its own
observations, supply the project result lines that independent ACCEPT
should verify. This optional extension is enabled only on dispatches with
eligible findings. An example result fragment follows.

```json
{"findings_addressed":["T2.1"],"observations":{"T2.1":["recovered requests=2","refused requests=1 spare=unused"]}}
```

Keys use the current short refs or full IDs. They must be distinct after
expansion and included in `findings_addressed`. Each list contains distinct
nonblank single lines. No substitution for a pinned observation is allowed.
Use the actual results for an evidence-only turn. For variable output,
obtain the results on the unchanged candidate and give their exact lines
in the addressing report. The latest addressing turn supplies the proposal
when the original has no pins. An expectation alone proves no execution.

With IMPLEMENT v8, supply missing `operations` in a separate map using
the same addressed-ID rules. The controller requests only fields absent
at origin. A finding can supply either field, both or neither. Supply
all missing fields together on the latest addressing turn. For example,
with the lines above already pinned, include the following fragment.

```json
{"findings_addressed":["T2.1"],"operations":{"T2.1":[{"command":"python3 check.py","workdir":"client"},{"command":"python3 check.py --only refusal","workdir":"client","controls":[2]},{"lane":"unit","controls":[1]}]}}
```

## ACCEPT result (`forksync-accept-result/6`)

```json
{"review_ref":"R123456abcdef","purpose":"readiness","verdict":"hold",
 "findings":[],"missing_evidence":["Cleanup after a failed child has no witness."],
 "resolved_finding_ids":[],"validation_assessment":null,"knowledge_proposals":{}}
```

The controller owns the version. Copy the actual `review_ref` and purpose
from this invocation. The reference is R plus the first 12 hex digits of
the full manifest digest. That manifest includes a fresh turn ID, purpose,
scope, exact commit, tree and parent, recipe, evidence, objections and
authority. Its full identity and applicability are verified separately.
The short reference cannot grant permission by itself.

Supply all fields shown. Use `pass`, `findings` or `hold`. Every PASS
requires a specific evidence-linked `validation_assessment`. HOLD needs
nonempty missing evidence or a substantive explanation in that field.
Each finding has a local `id`, `requirement`, `owner`, `evidence`,
`required_outcome`, `decisive_verification` and boolean `blocking`.

A prior substantive HOLD is an outstanding objection. The controller
includes its ID, source turn, report digest and reasons in `objections`.
When an otherwise identifiable negative claim fails schema validation,
retain its objection while keeping the result null and ignoring proposals.
For objection detection only, trim and case-fold negative verdicts and
statuses. For instance, `HOLD` remains invalid. Carry its missing evidence,
blockers or assessment to the next review. Never normalize a positive
spelling into approval.
An ambiguous formal answer requires independent resolution of the whole
report. The controller never selects a winner from competing claims.
Only an independent PASS can resolve it. Include a `resolutions` object
keyed by each outstanding ID. Each value cites one dispatched
`evidence_bases` entry and explains why it resolves that objection.
For example, `{"V3":{"basis":"validation","explanation":"The retained unit lane records cleanup after child exit in the failure case."}}`.
A corrected interpretation can cite an existing receipt. Neither a fresh
dispatch nor a source change erases an unresolved objection. The controller
checks the reference and the presence of the explanation. ACCEPT judges its merit.

### Runtime citations with ACCEPT v8

The v8 body selects result version 6. Keep the [v7 resolution format
and lifecycle](#runtime-citations-with-accept-v7). The following rules
replace line-only matching and the uniqueness requirement for `current`.

On a `runtime:true` finding, pin `operations` when known. Use an array
like the value under `T2.1` above. Inspect the producer before naming it.
Leave uncertain ownership to IMPLEMENT. The closing reviewer can select
evidence only within the frozen operations in `resolution_bases`.

- Each operation has a literal direct `command` with optional `workdir`
  (default checkout root), or a `lane` containing the exact native command ID.
  The command is data. ForkSync never runs text from a finding.
- Optional `controls` lists positions in the known `observations` starting
  at 1. Omission covers all. Cover every position. List verified alternatives
  explicitly, including combined and isolated forms. Use narrow associations
  when a command exercises only some controls.
- `current` and W require the same argument vector and working directory.
  Ordinary quoting and spacing can vary within the direct-command syntax.
  Relative directories start at the checkout. Absolute paths must resolve
  inside it. Each cited line must occur in that command's successful output.
  An unrelated command with identical output is irrelevant.
- For `current` take the first qualifying index per control in receipt order.
  W selects its exact index. In the cited receipt a failed, incomplete or
  contradictory check for the same selected control blocks the claim.
  A failed repeat of a declared operation in the closing turn blocks
  the claim even when it cites W or a lane.
  Keep all raw attempts. Review discrepancies across turns and diagnostics
  independently. No arbitrary output parser decides equivalence.
- `lane:<id>` must be allowed for each selected control and have its own
  successful [verified log](validation-receipt.md#runtime-evidence-for-a-blocking-finding).
  Scheduling never establishes an observation. Missing lines or operations
  require the existing evidence handoff before closure.

A pinned operation cannot be silently replaced when ownership changes.
Pin stable entrypoints and leave the operation open if the repair must
establish a successor. Check replacements against the original question.
If no approved route applies, keep the finding open.

#### Focused recipe commands

For newly frozen v8 pairs with `recipe_operations`, append literal focused
arguments to this turn’s `validation_recipe.command`. Keep preparation and
cleanup separate. The dispatch manifest binds the exact interpreter, approved
environment (including any `/usr/bin/env` arguments) and path. Ordinary commands
retain literal matching. Other environment prefixes and shell chains do not qualify.

IMPLEMENT can declare the intended check using its working path. ForkSync
renders it in `resolution_bases` with the verified candidate invocation before
review. A check pinned by ACCEPT follows a relocated protected copy only for
the same Git blob. Leave the operation open at origin if the recipe must change.
Arguments, control positions and working directory still apply. Only an unchanged
turn on the exact candidate and receipt can provide a W. Neither a declaration
nor matching output establishes command-time source or a child exit.

Final ACCEPT can reuse readiness without another check. A failed, incomplete
or contradictory repeat blocks that reuse, including on promotion recovery.
Reassessment needs evidence after the contradiction. A previously frozen batch
without the marker keeps its original rules.

### Runtime citations with ACCEPT v7

The v7 body selects result version 5. The envelope, review reference,
knowledge dispositions and V objections keep their earlier meanings. On
PASS answer every `resolution_bases` key, with a nonempty `explanation`.
List all verified blocking refs in `resolved_finding_ids`, including those
with an applicable readiness answer. For a source-decisive finding, trace
the candidate and use the string basis `candidate`.

For a runtime finding set `"runtime":true` at origin. When the project
already emits distinctive, stable result lines, pin those exact lines in
the finding's optional `observations` array. Use one per required control.
Do not guess future output. When the original has no lines, use the
[observations supplied by IMPLEMENT](#controls-for-an-addressed-runtime-finding)
for this repair. The original `decisive_verification` still governs.
A closing reviewer cannot choose its own targets from the output it just saw.

A runtime entry in `resolution_bases` identifies the expected results
and available sources before dispatch. For example, at final review
the reviewer might see

```json
{"T5.1":{"sources":["current","lane"],"observations":["recovered requests=2","refused requests=1 spare=unused"]}}
```

Select one source for all observations or a list of sources in the same
order as the observations. For example, if the unit lane only recorded
the first control and the reviewer ran the second directly, the PASS
would include

```json
{
  "resolutions": {
    "T5.1": {
      "basis": ["lane:unit", "current"],
      "explanation": "The two barriers isolate recovery before headers from refusal after the incomplete body. The second fixture still held the spare reply."
    }
  }
}
```

| Listed source | What qualifies |
|---|---|
| `current` | Each expected line identifies exactly one eligible direct command in this ACCEPT turn. |
| A listed `W` key | The exact command in the linked focused receipt. A check from a turn that edited the candidate cannot qualify. Inspect the command, working directory, child status and actual output in history. |
| `lane` | Use `lane:<exact commands.json id>` at final review. The named successful command's retained log must contain the selected lines. See [receipt requirements](validation-receipt.md#runtime-evidence-for-a-blocking-finding). |
| `scheduled` | Only as the entire basis at readiness. Identify the expected lane and why it is safe to wait. It permits the profile and leaves the question open. |

Every expected line must occur verbatim, including whitespace, in its
selected output. If the list is empty, request the missing observations
through FINDINGS. For an execution gap, obtain focused observations during
review or use the existing evidence-only handoff. A bare `validation`,
absent target, missing output or incomplete control set gives
`DIRECTED_VETO_OPEN` on attempted closure. The existing correction limit
applies.

For a finding explicitly reopened on this receipt, use a current check
or the new evidence linked to that finding. The receipt still qualifies
the candidate but cannot by itself answer the reopened question. Keep
earlier handoffs for other IDs separate. A request made before validation
does not exclude a later qualifying lane.

ACCEPT must inspect the producer and assess actual behavior, assertion
quality, path selection, equivalence and command-time source. Reject weak
targets, including a generic build message suggested by IMPLEMENT. Even
an exact match cannot prove that the selected assertions are adequate.

### Evidence-linked PASS with ACCEPT v6

The frozen v6 review body retains result version 4 and its string bases. Earlier dispatches without `resolution_bases` retain their own contract. On PASS answer each listed key with one allowed basis and a nonempty explanation, alongside any V objections. No extra field for an empty set. For example, a readiness decision could include

```json
{"resolutions":{"K1":{"basis":"applied","explanation":"Seams lists the sender selected by the new native entry point."},"T3.1":{"basis":"W2.1","explanation":"The loopback probe on the repaired tree recovered before headers but refused after headers with one send."}}}
```

- **K keys** use `applied` (cite changed passage and supporting evidence), `covered` (cite accurate existing text), `rejected` (give reason) or `deferred` (optional only, explain why and when to revisit). Applied requires a changed Keepers or Seams hash. For a new proposal introduced in this PASS use its document key, `keepers` or `seams`, unless its text is already indexed. ACCEPT judges semantic equivalence and accounts for each material point in combined text.
- **Finding refs** require the original decisive observation or a justified equivalent. Explain source, premises, trigger, observed effect, actual exits and limitations. Use `candidate` for a source-decisive trace. Runtime findings exclude that basis. `current` requires a successful direct observation in this review. A W key identifies a successful focused command by turn, receipt digest, zero-based index and fact digest. The turn must end on this tree. Inspect the admission checkpoint, edit ordering and actual output. Shell success cannot prove a child result, command-time source or relevance.
- **Scheduling** allows `scheduled` only at readiness. Identify the lane and why waiting is sufficient. Final review needs an actual observation, such as `validation` with the precise result from the bound receipt. Use focused checks for gaps. An evidence-only follow-up offers W references from the linked new evidence for that question. Reuse other applicable readiness explanations and dispositions on the same candidate. Still list every verified blocking ID in `resolved_finding_ids`. The reviewer must reopen conclusions invalidated by changed premises.

Missing or invalid answers give `DIRECTED_VETO_OPEN` under ordinary bounded correction. Python checks references and mechanical facts. ACCEPT judges whether a command actually demonstrates the required effect and whether the documentation preserves the obligation.

### Readiness and final authority

For new batches the controller dispatches two kinds of review to the same
independent role under the full approved scope.

- `readiness` evaluates the shaped update, focused witnesses and exact
  recipe against the frozen requirements. The pending full profile is
  expected. PASS permits the controller to run it. A retry requires a
  separate decision that the new evidence addresses the actual failure.
  With `validation_retry`, explain the failed check, new witness and reason
  for the one repeat in `validation_assessment`. A PASS for this retry
  must include `retry_check` set to one exact key from `validation_retry.checks`,
  for example `"C1"`. Omit it on other results.
- `final` or `final_followup` checks the actual receipt and changed premises.
  Reuse applicable semantic conclusions. Account for all outstanding findings,
  failures and material coverage gaps. Only this review can authorize promotion
  subject to the remaining mechanical checks.

The controller verifies the exact schema. The reference and purpose must match the dispatch for this exact shaped candidate. The
recorded scope must equal the approved scope. Both readiness and final
`pass` require empty blocking findings, empty missing evidence and explicit
resolution of each open blocking ID on the exact candidate. A missing finding from the response is not closure. Namespace
new finding IDs by source turn; preserve the verbatim agent finding and
controller identity. `findings` requires at least one actionable blocking
finding; reviewer session is distinct from all IMPLEMENT sessions. Bind the
result to its actual current turn, candidate, frozen authority and evidence
manifest; reject duplicate/malformed envelopes. The controller checks exact
identity and permission, not the correctness or exhaustive enumeration of
semantic claims. For a final PASS with a nonzero exit, require a complete reconciled run,
permission from frozen policy or the exact receipt authorization,
applicable executed reference evidence and a nonempty
`validation_assessment` explaining the observed failures, reference evidence
and preservation of required behavior. ACCEPT must address each observed
failure and material gap; do not parse the prose or require synthetic IDs.
An explicitly unresolved mandatory obligation blocks PASS; a lost exit or
incomplete execution is never an inherited-red exception. Correctable review
evidence/closure omissions before CAS preserve the rejected result and return
to ACCEPT with the exact blocker, reusing sufficient unchanged evidence.
An authorized ordinary reassessment can reuse sufficient review work
on the same candidate and validation. It must give a new judgment. The
controller preserves the original rejection, reports and terminal evidence.
`history.json` includes earlier causes, any superseding assistant text,
recovery links and the later outcomes. The prompt names the prior cause. New invocations record
the expected schema version. Retained v3 invocations still require exact candidate commit, tree and purpose. Retained v2 invocations (without that marker)
still require their original exact scope echo; no history or frozen authority
is rewritten. Focused native observations remain raw turn evidence. Only knowledge in the accepted tree is published. This is a result-format change, not a claim of verified reviewer quality.

### First real ACCEPT observation (2026-12-13)

This record describes the transition from result schema v2 to v3. Its
recovery instructions applied at the time. Use [current batch recovery](../quickstart.md#resume-a-held-update)
and the contract retained for the actual dispatch today.

Batch `b-1dafc8474bb348139c09a155547684ef`, archive `forksync-checkpoint-result-t8vyq_wz.zip` SHA256 `7325f81e02c240008b9bf7d61e9c7fc6b8c503cc7beea426ffb0854e55e5b9c1`. Native checkpoint controls passed 2/2; the first implementation delta was retained, its envelope corrected in a subsequent turn, and candidate `71261cda96109604217db71c8840d05eeecbf45d` (tree `e0b31d63e868745faeb64cc8a559d9793c2094de`, parent E) shaped. Full native receipt SHA256 `1c6472e0059951be0d023678247cb7e1595d33831c9b59c498941ce60f4ba5bd`: 57 commands, complete, raw exit 1, writers reconciled, no gaps. ACCEPT returned the correct candidate/tree and a real blocking codemode finding, but abbreviated the full approved scope; v2 rejected the result as `DIRECTED_REVIEW_STALE`. Scope transcription is redundant with the controller-owned dispatch and frozen authority and has now obstructed actual engineering. V3 retires only the redundant echo, not the exact candidate, purpose, independent session, prompt/observation, frozen scope/authority, evidence, findings or final gate checks. A shortened narrative is not permission to narrow obligations. The old report remains incomplete, not an admitted finding or PASS. Resume ACCEPT with the retained candidate and receipt, then continue the established correction loop. No full validation rerun solely for result format, no journal edits, no new reference waiver. The drawer witness and three additional red titles remain to be adjudicated under the original scope; F04 remains open.
