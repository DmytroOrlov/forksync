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
The body bytes are frozen IMPLEMENT v3 / Alternative ACCEPT. The invocation
footer, result schema and locator together form a new effective prompt version;
retain its hash and exact submitted text. Do not claim the full envelope was
already tested. Regenerate batch-state per turn at the single locator the
body names. Keep verbatim ACCEPT findings once there and complete reports by
reference, rather than duplicating findings in a potentially oversized prompt.
The controller supplies the authoritative review purpose/scope and exact
required evidence IDs; the agent echoes them, never chooses a narrower scope.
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
  "validation_recipe": {"path": "<absolute frozen n.py>", "argv_prefix": ["<python>", "<absolute frozen n.py>"], "command": "...", "environment": {}, "sha256": "..."},
  "runtime": {"executable_sha256": "...", "implement": {}, "accept": {}},
  "latest_validation": {"receipt_id": "...", "candidate_commit": "...", "candidate_tree": "...", "exit_code": 1, "execution_complete": true, "writers_reconciled": true, "raw_receipt_ref": "<absolute archive path>", "stdout_ref": "<absolute path>", "stderr_ref": "<absolute path>"},
  "reference_evidence": {"f0-full": {"candidate_commit": "...", "candidate_tree": "...", "applicable": true, "archive": "<absolute protected archive path>"}},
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

## ACCEPT result (`forksync-accept-result/2`)
```json
{"schema_version": "forksync-accept-result/2", "verdict": "pass|findings|hold",
 "purpose": "final|final_followup|intermediate",
 "candidate_commit": "<shaped final>", "candidate_tree": "<tree>",
 "scope": "non-empty", "findings": [{"id": "F1", "requirement": "...", "owner": "...",
    "evidence": "...", "required_outcome": "...", "decisive_verification": "...", "blocking": true}],
 "missing_evidence": ["..."], "resolved_finding_ids": ["<controller-assigned prior finding id>"],
 "validation_assessment": "<evidence-linked explanation; required for nonzero PASS, otherwise optional or null>",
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
Do not dispatch another turn on an unchanged unsuccessful premise. Focused
native observations remain raw turn evidence. Knowledge proposals after shaping
remain pending unless applied, reshaped and independently accepted on the exact
candidate. This is a result-format change, not a claim of verified reviewer quality.
