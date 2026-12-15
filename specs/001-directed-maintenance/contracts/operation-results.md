# Contract: Invocation Data and Operation Results

## Dispatch text (exact composition)
```
<instruction body bytes, sha256 == frozen hash>
## Controller invocation
Batch: <batch_id>  Role: implement|accept  Purpose: implement|final|final_followup
Current checkpoint: <commit> (tree <tree>)        [implement]
Final candidate: <commit> (tree <tree>, parent <E>) [accept]
Batch state: <actual instruction-pair locator> (contains verbatim outstanding findings and evidence references)
<ACCEPT only: actual full-run exit, applicable raw evidence references and frozen exception policy>
Respond normally, then end with exactly one fenced JSON object
<<<IMPLEMENT_RESULT_SCHEMA or ACCEPT_RESULT_SCHEMA>>>. No text after it.
```
The body bytes are the frozen versions from the configuration contract. The invocation
footer, result schema and locator together form a new effective prompt version;
retain its hash and exact submitted text. Do not claim the full envelope was
already tested. Regenerate batch-state per turn at the single locator the
body names. Keep verbatim ACCEPT findings once there and complete reports by
reference, rather than duplicating findings in a potentially oversized prompt.
The controller supplies the authoritative review purpose/scope and exact
required evidence IDs. ACCEPT must assess the whole dispatched scope, not choose
or transcribe it into the result. The recorded invocation and frozen authority
own its identity; the result echoes the exact purpose and candidate.
ACCEPT reads the native evidence, addresses all observed failures and material
coverage uncertainties, and explains any policy-permitted inherited red against
applicable reference evidence. No generated observation/coverage IDs or arrays.
Keep full evidence in protected referenced files, not embedded inventories.
The revised footer/result envelope has its own effective prompt identity;
the historical instruction bodies remain unchanged and do not prove its reliability.

## Batch-state (at the instruction-pair locator, generated `batch-state.json`)
```json
{
  "schema_version": 1, "batch_id": "...", "role": "implement|accept",
  "repository": "/absolute/checkout", "work_branch": "...",
  "review_scope": "<controller-owned full or targeted scope>", "review_purpose": "null for IMPLEMENT; final|final_followup for ACCEPT",
  "U0": "...", "F0": "...", "E": "...", "T": "...",
  "draft": {"commit": "...", "tree": "...", "clean": true, "conflicted_paths": [], "evidence_ref": "<absolute draft evidence path>"},
  "current_checkpoint": "<commit>", "current_tree": "<tree>",
  "final_candidate": {"commit": "...", "tree": "...", "parent": "<E>"} ,
  "authority": {
    "fork-contract.md": "<absolute protected input path>",
    "fork-keepers.md": "<absolute protected input path>",
    "fork-seams.md": "<absolute protected input path>",
    "validation-authority.md": "<absolute protected input path>",
    "constitution.md": "<absolute protected input path>"
  },
  "validation_recipe": {"path": "<absolute prepared recipe for this invocation>", "argv_prefix": ["<python>", "<absolute prepared recipe>"], "command": "...", "environment": {}, "sha256": "..."},
  "runtime": {"executable_sha256": "...", "implement": {}, "accept": {}},
  "latest_validation": {"receipt_id": "...", "candidate_commit": "...", "candidate_tree": "...", "exit_code": 1, "execution_complete": true, "writers_reconciled": true, "raw_receipt_ref": "<absolute archive path>", "stdout_ref": "<absolute path>", "stderr_ref": "<absolute path>"},
  "reference_evidence": {"f0-full": {"candidate_commit": "...", "candidate_tree": "...", "applicable": true, "archive": "<absolute protected archive path>"}},
  "review_followup": {"rejected_turn_id": "...", "code": "...", "message": "..."},
  "previous_implementation": "reports/<turn>.md",
  "previous_review": "reports/<review-turn>.md",
  "open_findings": [],
  "history": "<absolute history index path>",
  "budget": {"turns": 0, "validation_runs": 0, "active_seconds": 0, "max_model_turns": null, "max_validation_runs": null, "max_active_seconds": null},
  "execution_boundaries": "<explicit operator-owned restrictions>",
  "validation_environment": "<exact native invocation and cwd/environment guidance>",
  "boundaries": {"protected_paths": [".git/**", "<agent-inputs-dir>/**", "<validation authority>"], "git_mutations": "forbidden", "live_services": "forbidden"}
}
```
The recipe example shows ACCEPT. For new batches, both roles receive `original_recipe` with F0 metadata and a protected readable copy at `path`. IMPLEMENT receives the configured working path in `validation_recipe`, using the original interpreter and environment. Its bytes may change during engineering, so no dispatch hash represents command-time source. Restore valid regular source before use. ACCEPT receives the pinned invocation with `metadata_sha256` and a readable `source_copy` for comparison. Its manifest includes the exact `candidate_recipe` metadata reference. Each `reference_evidence` entry includes its own recorded `recipe_sha256`. The latest validation retains its own `argv`, `recipe_sha256` and `recipe_metadata_sha256` across repairs. Authorities without the evolution marker retain the original protected project path and F0-only invocation.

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

## IMPLEMENT result (`forksync-implement-result/1`)
```json
{"schema_version": "forksync-implement-result/1", "status": "ready_for_acceptance|continue|hold",
 "summary": "non-empty", "remaining_obligations": ["..."], "findings_addressed": ["<finding_id>"],
 "blockers": ["..."], "knowledge_proposals": {"keepers": "...", "seams": "..."}}
```
Controller checks: schema exact, status enum, non-empty summary;
`hold` requires reasons; `findings_addressed` entries must reference open
findings. A `succeeded` native turn with no valid envelope, or `ready`
with unaddressed open blocking findings or remaining mandatory obligations, is *incomplete* (HOLD), never acceptance. A repair claim is not closure; retain the finding until independent verification.
Use `continue` for justified remaining engineering, including evidenced new knowledge without source edit. No full profile on continuation; `ready_for_acceptance` covers the whole selected update, not isolated green repeats or an untested hypothesis. Retain attributable checkpoints even with incomplete result. Unchanged unsuccessful or unsupported premises HOLD. Handoff relevant retained tool results with provenance, not a cleanup shell's exit as a native child result. Authorized additional engineering facts travel through current invocation inputs, not edited history. Candidate recipe evolution uses exact prepared invocation references and retained original authority/delta; no new semantic result schema or mandatory reviewer.

Without an edit, explain the changed premise in `summary`, list remaining
obligations and supply a new correlated observation. Neither a new call ID
nor a shell exit alone establishes progress. The roles judge relevance.

For a blocking defect limited to missing evidence, ACCEPT includes the local
finding ID in `missing_evidence` on FINDINGS. IMPLEMENT can provide new
observations in one or more turns and address the assigned IDs. On the same
candidate, every blocking finding must qualify. Recheck the complete receipt,
exact invocation and workspace before reuse. The followup includes `findings`
and `evidence` keyed by turn ID. Independent final ACCEPT must assess the
evidence, unchanged material premises and explicit closure. Changes to
source or procedure require fresh applicable validation. Hold on unresolved
environment drift. Approval of new red remains outside both roles.

## ACCEPT result (`forksync-accept-result/3`)
```json
{"schema_version": "forksync-accept-result/3", "verdict": "pass|findings|hold",
 "purpose": "final|final_followup|intermediate",
 "candidate_commit": "<shaped final>", "candidate_tree": "<tree>",
 "findings": [{"id": "F1", "requirement": "...", "owner": "...",
    "evidence": "...", "required_outcome": "...", "decisive_verification": "...", "blocking": true}],
 "missing_evidence": ["..."], "resolved_finding_ids": ["<controller-assigned prior finding id>"],
 "validation_assessment": "<evidence-linked explanation; required for nonzero PASS, otherwise optional or null>",
 "knowledge_proposals": {"keepers": "...", "seams": "..."}}
```
Controller mechanical checks (semantic judgment remains ACCEPT's): exact
schema; `candidate_commit/tree` equal the shaped final candidate;
purpose must equal the controller-dispatched purpose. The controller's
recorded invocation scope must equal the frozen approved scope (promotion
accepts only `final` or `final_followup` covering all mandatory obligations); `pass` requires empty blocking findings, empty missing evidence
and explicit closure of every previously open blocking finding on the new
candidate. A missing finding from the response is not closure. Namespace
new finding IDs by source turn; preserve the verbatim agent finding and
controller identity. `findings` requires at least one actionable blocking
finding; reviewer session is distinct from all IMPLEMENT sessions. Bind the
result to its actual current turn, candidate, frozen authority and evidence
manifest; reject duplicate/malformed envelopes. The controller checks exact
identity and permission, not the correctness or exhaustive enumeration of
semantic claims. For nonzero PASS, require a complete reconciled run, frozen
inherited-red permission, applicable executed reference evidence and a nonempty
`validation_assessment` explaining the observed failures, reference evidence
and preservation of required behavior. ACCEPT must address each observed
failure and material gap; do not parse the prose or require synthetic IDs.
An explicitly unresolved mandatory obligation blocks PASS; a lost exit or
incomplete execution is never an inherited-red exception. Correctable review
evidence/closure omissions before CAS preserve the rejected result and return
to ACCEPT with the exact blocker, reusing sufficient unchanged evidence.
Do not dispatch another turn on an unchanged unsuccessful premise. On an
envelope-only HOLD, reuse sufficient retained review work on the exact same
candidate and validation; preserve the rejected report and reissue an actual
independent result, not a fabricated corrected result. New invocations record
the expected schema version. Retained v2 invocations (without that marker)
still require their original exact scope echo; no history or frozen authority
is rewritten. Focused native observations remain raw turn evidence. Knowledge proposals after shaping
remain pending unless applied, reshaped and independently accepted on the exact
candidate. This is a result-format change, not a claim of verified reviewer quality.

### First real ACCEPT observation (2026-12-13)

Batch `b-1dafc8474bb348139c09a155547684ef`, archive `forksync-checkpoint-result-t8vyq_wz.zip` SHA256 `7325f81e02c240008b9bf7d61e9c7fc6b8c503cc7beea426ffb0854e55e5b9c1`. Native checkpoint controls passed 2/2; the first implementation delta was retained, its envelope corrected in a subsequent turn, and candidate `71261cda96109604217db71c8840d05eeecbf45d` (tree `e0b31d63e868745faeb64cc8a559d9793c2094de`, parent E) shaped. Full native receipt SHA256 `1c6472e0059951be0d023678247cb7e1595d33831c9b59c498941ce60f4ba5bd`: 57 commands, complete, raw exit 1, writers reconciled, no gaps. ACCEPT returned the correct candidate/tree and a real blocking codemode finding, but abbreviated the full approved scope; v2 rejected the result as `DIRECTED_REVIEW_STALE`. Scope transcription is redundant with the controller-owned dispatch and frozen authority and has now obstructed actual engineering. V3 retires only the redundant echo, not the exact candidate, purpose, independent session, prompt/observation, frozen scope/authority, evidence, findings or final gate checks. A shortened narrative is not permission to narrow obligations. The old report remains incomplete, not an admitted finding or PASS. Resume ACCEPT with the retained candidate and receipt, then continue the established correction loop. No full validation rerun solely for result format, no journal edits, no new reference waiver. The drawer witness and three additional red titles remain to be adjudicated under the original scope; F04 remains open.
