# Contract: Invocation Data and Operation Results

## Dispatch text (exact composition)
```
<instruction body bytes, sha256 == frozen hash>
## Controller invocation
Batch: <batch_id>  Role: implement|accept  Purpose: implement|final|final_followup
Current checkpoint: <commit> (tree <tree>)        [implement]
Final candidate: <commit> (tree <tree>, parent <E>) [accept]
Outstanding findings (verbatim, do not rewrite): <JSON array or []>
Batch state: <agent_input_relpath>
Respond normally, then end with exactly one fenced JSON object
<<<IMPLEMENT_RESULT_SCHEMA or ACCEPT_RESULT_SCHEMA>>>. No text after it.
```
The instruction bodies are the frozen IMPLEMENT v3 / Alternative ACCEPT
texts. The batch-state file is regenerated for every turn
(schema below). ACcept findings are supplied both verbatim in the dispatch
and by reference in batch-state; ACCEPT reports are retained verbatim as
receipts and supplied to the next IMPLEMENT by reference + verbatim findings
array (unchanged, FR-005/US2).

## Batch-state (`<agent_input_relpath>`, generated `batch-state.json`)
```json
{
  "schema_version": 1, "batch_id": "...", "role": "implement|accept", "purpose": "...",
  "repository": {"checkout": "...", "work_branch": "...", "head": "..."},
  "accepted_upstream": "...", "accepted_fork": "...", "endpoint": "...", "ultimate_target": "...",
  "draft": {"commit": "...", "tree": "...", "clean": true, "conflicted_paths": [], "evidence_ref": "<receipt>"},
  "current_checkpoint": {"commit": "...", "tree": "...", "parent": "..."},
  "final_candidate": {"commit": "...", "tree": "...", "parent": "<E>"} ,
  "frozen_inputs": {
    "contract": {"input_path": "knowledge/contract.md", "sha256": "..."},
    "keepers": {"input_path": "knowledge/keepers.md", "sha256": "..."},
    "seams": {"input_path": "knowledge/seams.md", "sha256": "..."},
    "validation": {"recipe_input_path": "validation/n.py", "argv": ["<python>", "<abs inputs n.py>"], "command": "...", "sha256": "..."},
    "runtime": {"executable_sha256": "...", "implement": {}, "accept": {}}
  },
  "latest_validation": {"receipt_id": "...", "candidate_commit": "...", "exit_code": 1, "execution_complete": true, "failures": ["packages-core"]},
  "previous_implementation": {"turn_id": "...", "report_ref": "reports/<turn>.md", "status": "continue"},
  "outstanding_findings": [],
  "history_ref": "history.json",
  "budget": {"turns_used": 0, "turns_limit": 12, "validation_runs_used": 0},
  "boundaries": {"protected_paths": [".git/**", "<agent-inputs-dir>/**", "<recipe path>"], "git_mutations": "forbidden", "live_services": "forbidden"}
}
```
`history.json` (controller-owned, in the same protected inputs dir) carries
turn summaries, actual bindings, checkpoint identities, and report refs for
selective rehydration after session loss. It is never part of the product tree.

## IMPLEMENT result (`forksync-implement-result/1`)
```json
{"schema_version": "forksync-implement-result/1", "status": "ready_for_acceptance|continue|hold",
 "summary": "non-empty", "remaining_obligations": ["..."], "findings_addressed": ["<finding_id>"],
 "blockers": ["..."], "knowledge_proposals": {"keepers": "...", "seams": "..."}}
```
Controller checks: schema exact, status enum, non-empty summary;
`hold` requires reasons; `findings_addressed` entries must reference open
findings. A `succeeded` native turn with no valid envelope, or `ready`
with unaddressed open findings, is *incomplete* (HOLD), never acceptance.
No file changes + `continue` with no new premise = no-progress HOLD.

## ACCEPT result (`forksync-accept-result/1`)
```json
{"schema_version": "forksync-accept-result/1", "verdict": "pass|findings|hold",
 "purpose": "final|final_followup|intermediate",
 "candidate_commit": "<shaped final>", "candidate_tree": "<tree>",
 "scope": "non-empty", "findings": [{"id": "F1", "requirement": "...", "owner": "...",
    "evidence": "...", "required_outcome": "...", "decisive_verification": "...", "blocking": true}],
 "missing_evidence": ["..."],
 "validation_dispositions": [{"receipt_id": "...", "command_id": "packages-core", "kind": "inherited_preexisting"}],
 "knowledge_proposals": {"keepers": "...", "seams": "..."}}
```
Controller mechanical checks (semantic judgment remains ACCEPT's): exact
schema; `candidate_commit/tree` equal the shaped final candidate;
`purpose` recorded verbatim (promotion accepts only `final` or
`final_followup`); `pass` requires empty blocking findings and empty
`missing_evidence`; `findings` requires ≥1 finding; reviewer session ≠ every
IMPLEMENT session of the batch. A `pass` never overrides the controller's
validation/disposition gate (FR-014): gate failure after PASS = HOLD with the
gate blockers as next action.
