# Contract: Invocation Data and Operation Results

## Dispatch text (exact composition)
```
<instruction body bytes, sha256 == frozen hash>
## Controller invocation
Batch: <batch_id>  Role: implement|accept  Purpose: implement|final|final_followup
Current checkpoint: <commit> (tree <tree>)        [implement]
Final candidate: <commit> (tree <tree>, parent <E>) [accept]
Batch state: <actual instruction-pair locator> (contains verbatim outstanding findings and evidence references)
<ACCEPT only: coverage evidence and authorized disposition guidance>
Respond normally, then end with exactly one fenced JSON object
<<<IMPLEMENT_RESULT_SCHEMA or ACCEPT_RESULT_SCHEMA>>>. No text after it.
```
The body bytes are frozen IMPLEMENT v3 / Alternative ACCEPT. The invocation
footer, result schema and locator together form a new effective prompt version;
retain its hash and exact submitted text. Do not claim the full envelope was
already tested. Regenerate batch-state per turn at the single locator the
body names. Keep verbatim ACCEPT findings once there and complete reports by
reference, rather than duplicating findings in a potentially oversized prompt.
The controller supplies the authoritative review purpose/scope and exact
required evidence IDs; the agent echoes them, never chooses a narrower scope.
The ACCEPT footer additionally requires addressing material validation and
coverage uncertainties (including lanes whose native evidence is incomplete
by runner design, recorded as limitations) and forbids inventing test
identities. This footer change is part of the effective prompt hash above;
historical prompt experiments did not establish the reliability of any
changed footer, and no such claim is made.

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
  "validation_recipe": {"path": "<absolute frozen n.py>", "argv_prefix": ["<python>", "<absolute frozen n.py>"], "command": "...", "environment": {}, "sha256": "..."},
  "runtime": {"executable_sha256": "...", "implement": {}, "accept": {}},
  "latest_validation": {"receipt_id": "...", "candidate_commit": "...", "candidate_tree": "...", "exit_code": 1, "execution_complete": true, "failure_observation_ids": ["unit-failure-0"], "coverage_changes": ["<difference ID>"], "limitations": ["<per-lane evidence limitation, if any>"], "observations_ref": "<absolute controller-derived observations path>", "raw_receipt_ref": "<absolute archive path>", "coverage_ref": "<absolute selection, failures, exclusions and difference details path>"},
  "reference_evidence": {"f0-full": {"candidate_commit": "...", "candidate_tree": "...", "applicable": true, "exit_code": 1, "failure_observation_ids": ["unit-failure-0"], "failures": [{"id": "unit-failure-0", "command_id": "unit", "test_identity": {"file": "...", "name": "..."}, "outcome": "failed"}], "archive": "<absolute archive path>"}},
  "review_followup": {"rejected_turn_id": "...", "code": "...", "message": "..."},
  "previous_implementation": "reports/<turn>.md",
  "previous_review": "reports/<review-turn>.md",
  "open_findings": [],
  "history": "<absolute history index path>",
  "budget": {"turns_used": 0, "turns_limit": 12, "validation_runs_used": 0},
  "execution_boundaries": "<explicit operator-owned restrictions>",
  "validation_environment": "<exact native invocation and cwd/environment guidance>",
  "boundaries": {"protected_paths": [".git/**", "<agent-inputs-dir>/**", "<recipe path>", "<validation authority>"], "git_mutations": "forbidden", "live_services": "forbidden"}
}
```
Use resolvable paths from the actual checkout, not paths relative to an
unspecified base. The `authority` and `validation_recipe` maps above follow
successful pilot inputs; controller-side hashes and canonical metadata remain
protected in the durable record, not a second authoritative agent map.
`history.json` indexes retained turns, reports and protected focused-command
evidence when the current native export supplies an explicit exit for a
correlated shell call. The evidence identifies the original turn and
observed admission and terminal workspace. Command-time source remains
unknown unless measured. Controller originals remain separate from verified disposable
agent-visible copies. Preserve original reports and raw receipts by identity;
never expose credentials or unrelated private evidence in the agent inputs.
Exact instructions and compact factual inputs, not preselected engineering
assignments, drive each role.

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
No file changes + `continue` with no new premise/useful remaining work = no-progress HOLD. Completed attributable changes are checkpointed even if the envelope is incomplete; the operation then remains HOLD.

## ACCEPT result (`forksync-accept-result/1`)
```json
{"schema_version": "forksync-accept-result/1", "verdict": "pass|findings|hold",
 "purpose": "final|final_followup|intermediate",
 "candidate_commit": "<shaped final>", "candidate_tree": "<tree>",
 "scope": "non-empty", "findings": [{"id": "F1", "requirement": "...", "owner": "...",
    "evidence": "...", "required_outcome": "...", "decisive_verification": "...", "blocking": true}],
 "missing_evidence": ["..."], "resolved_finding_ids": ["<controller-assigned prior finding id>"],
 "validation_dispositions": [{"receipt_id": "...", "observation_id": "...", "kind": "inherited_preexisting", "reference_receipt_id": "...", "reference_observation_id": "..."}],
 "coverage_dispositions": [{"receipt_id": "...", "coverage_id": "...", "command_id": "...", "replacement": {"file": "...", "name": "..."}, "assessment": "..."}],
 "knowledge_proposals": {"keepers": "...", "seams": "..."}}
```
Controller mechanical checks (semantic judgment remains ACCEPT's): exact
schema; `candidate_commit/tree` equal the shaped final candidate;
purpose and scope must equal the controller-dispatched purpose and scope
(promotion accepts only `final` or `final_followup` covering all mandatory
obligations); `pass` requires empty blocking findings, empty missing evidence
and explicit closure of every previously open blocking finding on the new
candidate. A missing finding from the response is not closure. Namespace
new finding IDs by source turn; preserve the verbatim agent finding and
controller identity. `findings` requires at least one actionable blocking
finding; reviewer session is distinct from all IMPLEMENT sessions. Bind the
result to its actual current turn, candidate, frozen authority and evidence
manifest; reject duplicate/malformed envelopes. The controller checks exact
references, not the correctness of prose. PASS never overrides the validation
gate: missing dispositions or unresolved gaps produce HOLD. See the validation
receipt contract for equivalent coverage and qualified retirement or
nonapplicability. Before a CAS intent exists, missing or invalid dispositions
and omitted finding closure keep the rejected result in history and set the
next operation to ACCEPT with the exact gate blocker. If an ACCEPT
needs a new in-scope focused check, retain its raw observation; no source
edits by ACCEPT. Knowledge proposals after shaping remain pending unless
applied, reshaped and accepted as part of the exact candidate.
