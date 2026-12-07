# ForkSync v0.2 — Coordination experiment

Status: experimental design, not an implementation specification.

The product authority remains [v0.2 design](../v0.2-design.md).

## 1. Responsibility boundary

The coordinator determines the next useful engineering action.

The implementer executes one prepared implementation prompt
using native OpenCode engineering capabilities.

The controller collects observable facts, dispatches model work,
retains outputs, accounts for resources, and creates operational
Git checkpoints.

The controller must not decide semantic workload size using
arbitrary complexity scores.

The coordinator does not modify maintained source or Git state.
Both roles preserve legitimate upstream behavior as well as frozen
fork obligations. Prefer stable upstream integration points and
minimize future maintenance effort, not merely the present diff.

Do not introduce separate mandatory planning, research,
preparation, assessment, or history-summarization calls.

## 2. Context layers

| Context | Lifetime | Consumption |
| --- | --- | --- |
| Contract | Project | Applicable product authority |
| Keepers | Project | Applicable engineering obligations and lessons |
| Seams | Accepted architecture | Current integration map |
| Compact batch state | Batch | Required on each coordination call |
| Complete batch history | Batch | Selective access when needed |
| Native session context | Session | Retain while applicable |
| Relevant model experience | Across batches | Selective, grounded in observed outcomes |

Complete history exists from batch initialization, including
before the first implementation attempt.

Its location is always known to the coordinator.

Reading the complete history is not mandatory. Do not impose
a separate prohibition on weaker models consulting it.

The compact state must remain sufficient to reconstruct the
applicable coordination context after session loss, with
references to retained evidence as necessary.

### Protected authority and knowledge proposals

Freeze applicable knowledge outside the candidate's change authority.
The five paths refer to these batch snapshots, not live editable
candidate documents. Record exact hashes before dispatch. For the
manual experiment check them as operator; in phase 2 check them
mechanically before/after turns and before accepting or promoting.
Also check trusted runtime/templates, operational records, and the
candidate's protected knowledge paths against the authorized state.
A conflict involving these documents must be resolved without changing
frozen authority. Missing, modified, or substituted protected artifacts
are a blocker: retain evidence, reconcile or restore safely, and do not
promote or continue with changed authority. Never silently overwrite
unknown operator changes.

Frozen Contract, Keepers, and Seams remain byte-identical during the
batch. History records and knowledge proposals are append-only; a
controller may verify old records by identity/hash and an append-only
file by exact preserved prefix, if that representation is used.
Current compact state is replaceable with version history. Keepers
may receive evidence-backed semantic-preserving updates, and Seams
may be revised for the accepted architecture. Such proposals are not
live authority and need independent acceptance before publication.
Contract meaning or weakened obligations require operator approval.
Exact hashes prove content identity, not semantic equivalence or OS
containment; test/assertion preservation remains an acceptance duty.
The final candidate and published knowledge must agree with the
verified result.

## 3. Logical coordinator inputs

Inputs are independent of the native command argument layout.

### Fixed batch context

- Maintained repository and applicable maintenance branch.
- Accepted upstream and accepted fork identities.
- Selected endpoint and ultimate target.
- Applicable Contract, Keepers, and Seams.
- Mechanical draft identity and relevant conflict evidence.
- Configured role models, variants, and available fallback.
- Frozen authority and independent runtime identities.
- Applicable operator constraints and resource limits.

### Current factual execution context

- Current operational checkpoint.
- Latest event and its outcome.
- Previous implementation prompt and actual response, if any.
- Exact before/after source identities and applicable delta.
- Observed validation results and available exit codes.
- Relevant native session, tool, and attempt records.
- Acceptance findings, when applicable.
- Actual model identity and observed resource consumption.
- Remaining enforceable resource budget.

### Current semantic context

- Compact architectural adaptation strategy.
- Progress and remaining obligations.
- Established architectural facts and relevant evidence references.
- Unsuccessful approaches and established reasons.
- Observed qualitative model performance, including relevant prior batches.
- Proposed knowledge updates, distinct from frozen obligations.

### Retained evidence

- Location of complete batch history.
- References to material source, validation, and execution evidence.
- Evidence provenance and applicability: tested source identity,
  relevant dependencies, assertions, command and execution conditions
  where observed. Reuse sufficient evidence only while its material
  premises remain applicable; recheck affected validation otherwise.

The current compact state must distinguish observed facts
from model assessments.

Do not treat an implementer's success claim as observed validation.

## 4. Proposed native command arguments

The following five-path interface is a candidate for the experiment,
not a finalized runtime API.

| Placeholder | Required argument |
| --- | --- |
| $1 | Contract path |
| $2 | Keepers path |
| $3 | Seams path |
| $4 | Current batch state path |
| $5 | Complete batch history path |

All five paths are required, including the history directory
on the initial call.

The latest implementation report is referenced from the batch
state and retained in complete history.

It does not require a separate positional argument.

A single manifest could later replace these paths if that
simplifies the actual implementation.

## 5. First and subsequent calls

The following structures illustrate information flow.
They are not finalized serialization schemas.

### Initial call

    previous_event:
      kind: initial_draft

    previous_implementation: null

    current_checkpoint: <draft checkpoint>
    strategy: null

The coordinator establishes the initial strategy and selects
the first implementation slice, ACCEPTANCE, or HOLD.

### After a completed implementation prompt

    previous_event:
      kind: implementation_completed

    previous_implementation:
      prompt_path: <retained exact prompt>
      response_path: <retained actual response>
      before_commit: <pre-attempt checkpoint>
      after_commit: <post-attempt checkpoint>
      delta_reference: <observed source changes>
      validation_reference: <observed validation>
      telemetry_reference: <available execution evidence>

A completed prompt that changed source files receives an
operational Git checkpoint before the next coordination call.

If no files changed, retain the same checkpoint and record
the attempt without creating an empty commit.

A completed prompt may be semantically unsuccessful.
A changed source tree does not justify a progress claim. Preserve
useful partial results and classify actual progress separately from
completion status. Never lower acceptance standards to avoid repairs.

An interrupted attempt is not automatically equivalent to
a completed prompt. Apply the separate recovery policy.

### After unsuccessful acceptance

The latest event identifies the acceptance result and its
concrete findings.

Do not invent a new implementation result for this event.

The coordinator decides whether to continue implementation
or return HOLD.

## 6. Compact state updates and history

The controller retains each previous state version and exact
model output in complete history.

The coordinator receives current facts and the previous compact
semantic state.

Its normal response supplies the updated strategy, progress
assessment, remaining obligations, and relevant lessons.

The controller combines these with factual execution data
to produce the next current state.

No separate summarization prompt is required.

Preserve sufficient original evidence to audit or challenge
the compact representation.

Full history includes coordination decisions, implementation
prompts, responses, attempts, source identities, validation
results, available telemetry, failures, and state versions.

Storage layout and serialization are still open. Do not
introduce multiple competing state authorities.

Record intent before each external operation and reconcile its actual
outcome before a dependent operation. Phase 1 uses an operator-owned
record; phase 2 uses a canonical repository lock and durable pending
effect with safe recovery. Do not replay an unknown native turn or
Git operation solely because no completed history entry exists.
Preserve cross-batch model observations from phase 1; phase 2 exposes
relevant prior experience, with no mandatory extra summarization call.
More advanced automation is phase 3.

## 7. Proposed coordinator output

A compact JSON object is a candidate for the first experiment.

    {
      "action": "IMPLEMENT",
      "assessment": "...",
      "progress": "meaningful",
      "progress_evidence": ["..."],
      "strategy": "...",
      "remaining_obligations": ["..."],
      "lessons": ["..."],
      "knowledge_proposals": ["..."],
      "reason": "...",
      "implementation_prompt": "..."
    }

Allowed actions are IMPLEMENT, ACCEPTANCE, and HOLD.

For IMPLEMENT, the output contains the complete English
implementation prompt.

For ACCEPTANCE or HOLD, implementation_prompt is null.

Candidate progress values are not_applicable (initial call),
meaningful, none, and uncertain. Assess net evidenced progress:
resolved obligations, decisive checks passing without weakened
assertions, closed findings, retained useful partial work, or new
material architectural knowledge. A commit, self-report, or repeated
failing check alone is not enough. Do not claim confirmed progress
when uncertain. The exact counting policy remains experimental.

Strategy, remaining obligations, and lessons should describe the
current compact state, preserving material prior knowledge rather
than requiring the controller to semantically merge lists. The
knowledge_proposals field records proposed verified knowledge changes
or candidates for verification; it grants no authority to publish.
The exact fields and representation remain experimental.

The controller retains the output and does not rewrite
its engineering decisions.

The final output contract, malformed-output handling, and
state-update semantics still require design verification.

## 8. Implementation handoff

The implementation prompt should identify the intended useful
result, applicable obligations, relevant evidence, and
verification expectations, including fork and upstream preservation.
Use applicable retained evidence. Where a concrete first edit is
known and useful to the selected model, include it; do not require
expensive preparatory research or prohibit necessary investigation.

The implementation model should have freedom to investigate
dependencies and choose appropriate technical solutions.

It should report actual changes, checks performed, outcomes,
remaining problems, and useful new architectural discoveries
as part of the ordinary implementation response.

Do not add a separate mandatory reporting prompt.

The controller must retain the original response and
independently observable source and execution facts.
Final acceptance uses frozen obligations, exact final candidate
identity, decisive positive and negative assertions, semantic
conflict disposition, observed validation and applicable evidence.
Knowledge updates are accepted only with verified preservation of
baseline obligations. A fresh reviewer is not a substitute for facts.

The exact reusable implementation template, required report
fields, and validation evidence collection remain open.

## 9. Session policy

The current proposal uses separate persistent coordinator and
implementation sessions within a batch.

Both may use the same configured model.

Prefer native OpenCode context retention, compaction, and
provider caching when available.

Do not reset context mechanically after a fixed number of prompts.

A fresh session may be needed when previous context no longer
applies, a failed approach anchors reasoning, or the model changes.

Following rollback, do not continue with context that incorrectly
assumes reverted source changes still exist.

A fresh fallback session with a checkpoint-grounded handoff
is a proposed default, not a verified universal requirement.

Final independent acceptance uses a fresh session.

Persist the compact strategy and relevant evidence independently
of native session survival.

## 10. Established native OpenCode findings

These observations were verified in retained source from the
previous native runtime investigation.

Relevant OpenCode source:

- packages/core/src/config/plugin/command.ts
- packages/core/src/session/command.ts

The configuration plugin loads Markdown commands from both
command/ and commands/ directories under applicable config sources.

Markdown frontmatter and content define the native command.

evaluateTemplate() supports positional placeholders and
the aggregate ARGUMENTS placeholder.

The highest numbered positional placeholder consumes all
remaining parsed arguments.

Missing positional arguments become empty strings.

The command implementation performs shell interpolation
after substituting command arguments.

Consequently, native command arguments must not be populated
with arbitrary unsanitized evidence or log text.

Prefer controlled paths for the proposed experiment and verify
the actual template behavior before relying on it.

Do not claim the path-based interface alone establishes
a complete security boundary.

The command may switch the current session agent or model
according to its configuration. An agent's configured model
may override the session model.

Explicit subagent:false avoids selecting subagent execution
through the command configuration.

The session command path invokes the registered native command
and preserves its supplied session identity.

Prior investigation identified native command-listing and
session-command APIs. Their exact transport contract and
completion semantics must be checked against the executable
used for the experiment.

Command submission success is not proof of model completion.

No new provider adapter or template engine is justified
by these observations.

Reuse the v0.1 S1 research on native process startup/ownership,
readiness and authentication, session continuation, exact turn
completion and actual model/variant attribution. The loopback server
API and inference provider route are distinct; do not reintroduce a
loopback-only inference restriction. Keep the executable independent
of the maintained candidate, and preserve native OpenCode ownership
of provider credentials/configuration. Recheck applicability of the
trusted configuration and permission boundary against the actual
executable. S1 did not establish OS sandboxing or remote breadth.

## 11. Known OpenCode knowledge locations

Operator-confirmed files:

    /Users/do/git/opencode-rebase/specs/
      016-upstream-contract-preservation/maintenance/
        fork-contract.md
        fork-keepers.md
        fork-seams.md

These are existing project knowledge documents.

Their applicability to a selected historical baseline must
be established before use.

In particular, later Seams or engineering lessons can expose
a solution that was not available at the historical starting
point.

Distinguish historically applicable knowledge from assistance
provided using later engineering experience.

Do not copy later completed adaptation code into an experiment
intended to evaluate independent adaptation.

## 12. First experiment

The known candidate is the historical 63-commit interval:

    accepted_upstream:
      7828491cc9d8e482eda4f7ca7bb2287fdbecca00

    accepted_fork:
      75eac78b27f20096e95b832034208aab0882693f

    selected_endpoint:
      73215c55ebba6ce79c4e8597e047eb024ea64bb5

    previously_observed_draft_tree:
      fc614b15d61330d26429451d383e1c1b7493d8a2

The historical mechanical draft had four conflicting paths.

These retained observations are not proof of the current
checkout state or semantic adaptation feasibility.

Before executing the real experiment, establish applicable frozen
knowledge, net-delta draft, independent runtime and exact source state,
model choice, trust boundary, and the minimal evidence collection
procedure. Record operation intents and observed outcomes, protection
checks, and applicable validation. The final acceptance quality is
not optional in the manual experiment.

Evaluate:

- Quality of coordination and prepared prompts.
- Useful progress per implementation attempt.
- Ability to preserve partial work and adapt remaining work.
- Duplicate investigation and time before useful changes.
- Whether a prepared first edit improves total accepted-batch cost.
- Legitimate upstream behavior and recurring maintenance surface.
- Combined coordination and implementation resource consumption.
- Quality of validation and independent acceptance.
- Actual operator involvement.

The synthetic command test and the historical maintenance
experiment answer different questions.

Neither constitutes acceptance of a new controller.

## 13. Open interface decisions

The next design discussion must complete the interaction
between coordinator input/output and implementation input/output
using the first two iterations of a real batch.

Resolve particularly:

- Whether the five-path interface is sufficient in practice.
- Which state information must be inline versus referenced.
- The implementation prompt and completion-report contract.
- Reliable observation of actual execution and validation.
- How the coordinator verifies useful partial progress.
- Malformed output and no-progress handling.
- Session retention, reset, and fallback.
- Native tool access and the engineering trust boundary.

Do not interpret this list as implementation tasks.

## 14. Historical reuse and delivery mapping

The [product baseline](../v0.2-design.md#18-delivery-phases) defines
the three delivery phases. This index identifies historical sources,
not additional requirements or a new implementation plan.

- [Original extended design](../../design-history/pre-v0-2026-12-03/repository/specs/001-autonomous-fork-maintenance/spec.md): FR-005 (upstream preservation), FR-100–102 (maintenance surface), FR-115–117 (independent runtime), FR-019–038 (model experience), FR-079–095 (implementation-first), FR-191 (limits of review independence).
- [V0 specification](../../design-history/pre-v01-2026-12-04/repository/specs/001-autonomous-fork-maintenance/spec.md): FR-V0-054 and FR-V0-057 (acceptance and evidence applicability).
- [v0.1 specification](../../design-history/pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/spec.md): FR-V01-012, 026–027 (knowledge/authority and promotion), 020–025 (net-delta), 040–044 and 050–053 (runtime), 060–062 (pending effects/locking/recovery), 070–074 (validation, preservation, progress and acceptance).
- [S1 acceptance](../../design-history/pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/acceptance-s1.json) and [S2 acceptance](../../design-history/pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/acceptance-s2.json): historical evidence for selective reuse of runtime/native.py, runtime/session.py, runtime/authority.py, git_engine.py and store.py with applicable regression scenarios. Original M1 HOLD and synthetic-only S2 acceptance limitations remain. No historical semantic acceptance is established.

Phase 1 uses the useful invariants manually, including frozen authority,
net-delta, evidence applicability and exact acceptance. Phase 2 automates
these and the recovery/runtime mechanisms, and provides prior model
experience as relevant context. Phase 3 considers automatic outer-loop
selection and evidence-driven optimization. Implementation-first
preparation may be tried already in phase 1 when justified; measure
combined cost and acceptance quality, not just first-edit latency.

Do not restore fixed edit maps, required completion of obsolete slices,
mandatory research phases, artificial complexity scoring, universal
workflow infrastructure, or blanket shell restrictions. Reuse is
selective, not a reinstatement of all archived requirements.
