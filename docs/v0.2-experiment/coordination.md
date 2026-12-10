# ForkSync v0.2 — Execution experiment

Status: two-instruction pilot received targeted PROCEED. The revised validation policy is a new experiment hypothesis, to be reviewed after A follow-up and B.
The product authority remains [v0.2 design](../v0.2-design.md).
The original coordinator experiment is preserved in design history; it is
not an active execution requirement.

## 1. Responsibility boundary

The default path uses two fixed instructions: [IMPLEMENT](forksync.implement.md)
and [ACCEPT](forksync.accept.md). IMPLEMENT owns planning and engineering.
ACCEPT independently assesses behavior, assertions, evidence and knowledge
proposals. Python owns deterministic preparation, state, checkpoints,
budget, recovery and authority checks. It forwards findings unchanged as
semantic input, without an extra model generating assignments.

## 2. Context layers

| Input | Lifetime | Owner |
| --- | --- | --- |
| Contract | Project | Operator-owned product meaning |
| Keepers | Accepted baseline | Verified engineering lessons |
| Seams | Accepted architecture | Verified current owner map |
| Git evidence | Target, batch, checkpoint | Deterministic collection |
| Validation authority | Frozen batch | Operator |
| Compact state and full history | Batch | Controller; model reports retained verbatim |
| Native session context | Session | OpenCode |
| Model experience | Across batches | Recorded outcomes; selective use |

The first three are project knowledge. Git evidence is a fourth logical
input, not a fourth knowledge document. State and history are operational
records. Keep complete history from initialization and selectively read it.

### Protected authority and knowledge proposals

Freeze applicable knowledge under controller ownership as specified in
section 10 of the product design. The inputs refer to these batch
snapshots, not live candidate documents. Record exact hashes and retain
expected identities independently of model outputs. For the manual
experiment check them as operator; in phase 2 check them mechanically
before/after turns and before accepting or promoting. Check any supplied
copies against those identities too.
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

Freeze validation authority too: operator-owned required assertions,
acceptance entry points and trusted execution configuration. Establish
applicable validation conditions before running checks and verify protected
state at execution boundaries. Do not run checks known to cause unauthorized
external effects. Candidate test
discovery cannot define away a required assertion. A relocated check
needs an evidence-backed old-to-new mapping of decisive positive and
negative controls. Both roles may execute relevant project-native validation within approved conditions and budget; ACCEPT must leave candidate source, tests and protected state unchanged. Retain actual commands, source identity, exit status and assertion coverage from native tool receipts/exports or direct operator execution. Mechanical identity/exit checks and semantic equivalence judgments are distinct. Do not require advance approval of each argv. Changes to execution authority are explicit, versioned operator decisions; do not edit frozen behavioral or assertion authority to obtain PASS.

## 3. Evidence lifecycle

Collect target-level Git facts at T pin, batch-level facts at E selection
and mechanical integration, and candidate-level facts after each source
change or relevant validation event. Reference reusable evidence by its
actual premises and identity. Recompute baseline-relative facts when the
accepted fork advances, even if T stays fixed. Do not infer semantic
impact, surviving owners, equivalence or review safety from path overlap.
The engineering roles interpret these facts as part of their ordinary work.
No separate mandatory preparation or review call is needed to collect Git
facts. ACCEPT can request additional evidence and update Keepers/Seams
proposals, but cannot change frozen authority. A later batch starts with
verified published knowledge, not with unaccepted candidate conclusions.

## 4. Minimal handoff

A single operator-owned current state record references the frozen three
knowledge snapshots, current Git evidence, validation authority, and full
history. It identifies repository/checkout, U0/F0/E/T, initial draft,
current checkpoint/tree/source state, actual model/variant, remaining
budget, execution boundaries and validation entry points. Include current
obligations, latest observed delta and validation, latest model report and
open findings (empty initially). Retain previous review dispositions and
material premises for reuse; distinguish facts from model interpretations.
On first call previous implementation and review are absent. After a repair
pass the latest report and changed evidence, without rewriting the findings
into a new prompt. Do not load all raw logs into every invocation. Both roles must have
approved read-only access to exact relevant source and assertions at F0,
E and T, including renamed/deleted paths, or equivalent excerpts on demand.
Retain the chosen approach and materially failed approaches when relevant
to continuation after session loss.

The pilot uses ordinary OpenCode with the fixed text followed by a
controlled path to the current state. Supply the referenced inputs within
its working directory without manual external-directory approvals.
Controller-owned originals and any local copies are checked mechanically;
operational inputs are not product changes. Use an explicit input location,
not a dependency directory. Existing A inputs in node_modules are a
one-off workaround, not a storage convention; no relocation is needed
for the prepared A review. The path is data, not a generated engineering
instruction.
Native command packaging is optional until its behavior is verified. Use
identical instruction text per role across first and later calls within an instruction version. Record any experimental version change and preserve the original runs. Exact
schemas and serialization remain open, not prerequisites to the pilot.

## 5. Dispatch and acceptance

The operator owns the policy and may choose IMPLEMENT or ACCEPT with
current evidence. Initial v0.2 may automate justified continuation,
subject to cumulative budget, protected authority, writer reconciliation
and no-progress guards. The implementer reports remaining work or readiness;
ACCEPT returns PASS, FINDINGS or HOLD. Pass findings verbatim to IMPLEMENT
only when actionable within the current objective and budget. Unresolved
writer, identity or authority state takes precedence over findings. Repeat
engineering only for evidenced remaining work or a materially changed
premise. A HOLD for
missing infrastructure or evidence is not automatically an implementation
assignment. A reviewer's semantic PASS cannot bypass mechanical identity,
validation and protection gates. If mandatory checks are missing, record
HOLD or pending assessment if the role cannot obtain the evidence within approved authority, environment and remaining budget; no promotion until both semantic and mechanical gates are satisfied. Before escalating, resolve applicable missing checks directly where feasible. For additional blockers, establish material relevance to the current batch and identify the smallest sufficient verification. An inventory entry or lack of a fresh green run alone is not a blocker; neither is unchanged source proof of an unverified baseline. Preserve explicitly required checks and decisive assertions.

Intermediate review is optional; final independent semantic acceptance is
mandatory for every batch in this pilot and initial v0.2. Record review
purpose (final, final follow-up, or intermediate) and covered obligations
in the current state and review result. Intermediate PASS is scoped only.
A and B use final assessment and targeted final follow-up, not intermediate
review. Final follow-up reuses applicable dispositions but requires all
mandatory obligations to be supported for final PASS. Use a fresh
review context for the first final-candidate review, and targeted follow-up
in that independent context or a fresh reviewer if necessary. A candidate
with no required adaptation may skip IMPLEMENT, not final acceptance.
No automatic review waiver, score or metric threshold is authorized.
Future operator-authorized policy may consider mechanical-only acceptance
only with an explicit evidence bar and adequate measured experience.

## 6. Reporting and knowledge publication

IMPLEMENT reports actual engineering changes, observed checks, material
new facts, remaining obligations and justified next action. ACCEPT reports
candidate identity, obligation/assertion dispositions, concrete findings
and exact missing evidence, and verifies or proposes knowledge updates.
A finding contains violated requirement, affected owner, supporting
evidence, required behavioral outcome and decisive verification. Keep
unresolved findings visible and preserve original outputs. No separate
prompt-generation or mandatory knowledge-summarization call. Publish only
verified Keepers/Seams with accepted baseline; Contract meaning remains
operator-owned. Previous sufficient evidence is reused only if its material
premises hold. Final-shaped commit/tree and actual source state must match.

## 7. Sessions and trust

Retain the Build session while useful; reset or rehydrate when stale,
rolled back, lost or an authorized fallback requires it. Reviewer context
is independent from Build. Actual provider/model/variant and tool calls
are recorded, including full available OpenCode session exports. Inspect
for cross-checkout access, later solution leakage and unauthorized effects.
Session audit is not a complete subprocess or OS isolation proof.
Preserve pending-effect ordering, cumulative budgets and safe writer
reconciliation. Unknown external effects block continuation. No subagent
or model change without operator authorization in the pilot.

## 8. Model experience and economics

Record first-pass acceptance, material findings and clean-merge misses,
assertion preservation, repair success, repeated failures, review yield,
active/elapsed time, actual usage/cache, preparation, operator work and
total cost to PASS or HOLD. Associate observations with actual model,
variant, role, task characteristics and validation conditions. Do not
confound infrastructure failure with engineering capability or count a
model's self-assessment as independent correctness evidence. Use experience
to inform review scope and recommendations, not automatic trust thresholds.
Evaluate optional coordination only if a concrete failure or cost problem
warrants a comparison; its benefit is not assumed.

## 9. Boundaries

The existing native runtime and Git engine remain the selective reuse
basis. No new controller or production implementation is authorized by
this document. The operator performs mechanical duties during phase 1;
record any intellectual assistance and its cost, without transferring
solutions between runs.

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
of provider credentials/configuration. Recheck applicability of the trusted configuration and ordinary tool
permissions against the actual executable. S1 did not establish OS
sandboxing or remote breadth; neither custom sandboxing nor a permission
overlay is a prerequisite under the initial trust model.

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

Historical fixture (E=T for A/B):

    U0: 7828491cc9d8e482eda4f7ca7bb2287fdbecca00
    F0: 75eac78b27f20096e95b832034208aab0882693f
    E/T: 73215c55ebba6ce79c4e8597e047eb024ea64bb5
    draft commit: 9cda786660a1ccb0d6762535aaad200f3780f063
    draft tree: fc614b15d61330d26429451d383e1c1b7493d8a2

63 upstream commits, 557 fork-changed paths, 542 upstream-changed paths,
28 overlapping paths, four conflict paths and 11 conflict stages.
Use existing separate historical checkouts A/B. This fixture arrangement
is not a product architecture requirement.

### Observed A, not acceptance

The first A run used one bespoke direct engineering prompt and native
Build, opencode-go/deepseek-v4.1-flash, max. The exported session reports
succeeded, 104 assistant messages, 21m 7.842s busy-to-idle, 349330 input,
21085 output, 33932 reasoning and 20361728 cache-read tokens. Reported cost
is zero, not evidence of free inference. The result receipt records five
modified source/test paths, unchanged draft HEAD, intact recorded protected
artifacts and a clean B. The five paths were staged; the operator later confirmed custody, reconciled the exact observed index/tree and created final candidate c150098dcc4652b67fd0383d67b75b8b963b51f8 (tree caf4a2d8fa310f36819163148e74a108a39c6440). The exact staging mechanism was not proven. At this point in the historical sequence no independent PASS existed.
The HTTP timeout suite and typechecks passed per retained logs; local
listener/socket/PTY restrictions and missing browser/Electron resources
leave mandatory validation evidence unresolved. Do not interpret all
failed tests as infrastructure without checking actual failures. Retain
original exports and logs. See the [observation record](../../design-history/v02-direct-loop-2026-12-08/observation.md).

### First ACCEPT observation — 2026-12-08

The first fixed ACCEPT in a separate session returned HOLD, with no
established source defect. Actual agent was Build, not Plan; model was
opencode-go/deepseek-v4.1-flash max. One user prompt, 112 assistant
messages, 132 tool calls (75 shell, 54 read, 3 grep), 817.543 active
seconds, 302647 input, 17457 output, 46832 reasoning and 21115520 cache-read
tokens; reported cost zero is not a price. All 112 recorded snapshots
retained the candidate tree. No test execution was observed. The report
requested browser, listener/socket, exact HTTP command and home-discovery
validation. The complete native export and report are retained in the
A operational history by the operator. These are observed results, not
proof of semantic correctness or of all failures being infrastructure.

The previous instruction explicitly forbade ACCEPT to execute tests and
required operator-observed validation. It therefore made ordinary missing
evidence a potential manual handoff. Some requested checks also lacked a
specific argument for current-batch blocking relevance. The frozen
inventory was not intended as an indiscriminate run list. No finding is
waived by this observation. The exact mandatory HTTP entry point remains
required. F0 lacks complete observed acceptance, so no blanket reuse of
unverified baseline behavior is justified.

Hypothesis: proportional, evidence-driven ACCEPT with authority to run
relevant native tests can reduce manual intervention and validation cost
without weakening decisive coverage. Test this hypothesis rather than
building A-specific validation scripts or requiring a full re-audit.
Keep the original verdict and measure actual outcomes, additional tests,
material blocker dispositions, operator actions, and total time. The
existing final independent gate remains mandatory for the pilot; review
omission is not being tested by this change.

### Fresh ACCEPT v2 observation — 2026-12-08

A new Plan session used the exact revised ACCEPT body and original
pre-review local inputs, with inline authority for ordinary native tests.
The v1 HOLD was not supplied. The observed result is PASS in 470.133 active
seconds, one prompt, 28 assistant messages and 49 tools. Its budget note
incorrectly claims more than 20 minutes. No source mutation was observed.
Two composer cases still failed on serial rerun, and decisive rendered badge
coverage was not established. The audit retains the model's original PASS
without authorizing promotion. See [pilot results and next experiments](pilot-63-results.md)
for the detailed evidence, metrics, history and audit findings.

### Current sequence

1. Preserve all A trials, including original v1 HOLD and v2 reported PASS,
   exact candidate, instructions, native exports and cumulative consumption.
   The prepared v1-to-v2 follow-up was not the executed experiment. Do not
   dispatch it or rerun A simply to achieve PASS.
2. Run B from the untouched original draft with the revised fixed IMPLEMENT
   and ACCEPT, ordinary OpenCode and approved native validation. Do not expose
   A's results, findings or later solutions. Preserve frozen behavioral
   obligations and decisive assertions; record actual setup/validation
   conditions and the 90-minute total, 70/20 engineering/acceptance and six/two
   prompt ceilings. Use applicable native evidence; do not require an A-specific
   validation script. Check actual candidate and protected artifacts before
   promotion; use unchanged instruction versions throughout B.
3. Review the architecture independently after B, then exercise a larger
   directed interval with meaningful ownership changes, T beyond E if useful.
   Start cross-batch reuse only from an actually accepted pair. Select E with
   the operator. If A is chosen for that purpose, resolve the two open audit
   gaps and mechanical gates first. Repair only real defects; no forced trials.
4. Decide the simplest product path using actual evidence and operator
   authorization. Review depth should be proportionate; independent review
   omission and extra coordination remain unproven optional optimizations.

### Interpretation

A used bespoke IMPLEMENT and two distinct independent ACCEPT experiments,
not two sequential acceptance prompts in one maintenance run. V2 differs
from v1 in agent, instruction and validation conditions. B is a prospective
from-start test of the revised pair, not a matched causal comparison. Record
all preparation, operator labor, failed tests, review/repair consumption and
infrastructure observations; zero native cost is not a price. Preserve original
verdicts without treating them as mechanical publication authority. The former
coordinator experiment remains unexecuted. Full detail and evidence index:
[pilot results](pilot-63-results.md).

## 13. Open interface decisions

Minimal state format and result schema, safe native command packaging,
actual review model selection, validation profile and mandatory coverage,
continuation and no-progress rules, recovery/session reset details, exact
larger fixture, and evidence-backed model experience policy remain open.
Resolve operational gates before dispatch without designing unneeded
routing infrastructure. The proposed prompts do not install commands or
change the runtime. Do not confuse native command submission with terminal
turn completion.

## 14. Historical reuse and delivery mapping

The [product baseline](../v0.2-design.md#18-delivery-phases) defines
the three delivery phases. This index identifies historical sources,
not additional requirements or a new implementation plan.

- [Original extended design](../../design-history/pre-v0-2026-12-03/repository/specs/001-autonomous-fork-maintenance/spec.md): FR-005 (upstream preservation), FR-100–102 (maintenance surface), FR-115–117 (independent runtime), FR-019–038 (model experience), FR-079–095 (implementation-first), FR-191 (limits of review independence).
- [V0 specification](../../design-history/pre-v01-2026-12-04/repository/specs/001-autonomous-fork-maintenance/spec.md): FR-V0-054 and FR-V0-057 (acceptance and evidence applicability).
- [v0.1 specification](../../design-history/pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/spec.md): FR-V01-012, 026–027 (knowledge/authority and promotion), 020–025 (net-delta), 040–044 and 050–053 (runtime), 060–062 (pending effects/locking/recovery), 070–074 (validation, preservation, progress and acceptance).
- [S1 acceptance](../../design-history/pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/acceptance-s1.json) and [S2 acceptance](../../design-history/pre-v02-2026-12-07/repository/specs/001-autonomous-fork-maintenance/acceptance-s2.json): historical evidence for selective reuse of runtime/native.py, runtime/session.py, runtime/authority.py, git_engine.py and store.py with applicable regression scenarios. Original M1 HOLD and synthetic-only S2 acceptance limitations remain. No historical semantic acceptance is established.

Additional review findings recover baseline onboarding verification,
old-to-new assertion mapping, changed-premise finding closure, and
final candidate shaping before acceptance. See the historical V0
[validation contract](../../design-history/pre-v01-2026-12-04/repository/specs/001-autonomous-fork-maintenance/contracts/validation-acceptance.md)
and the v0.1 specification linked above. The S1 record establishes
native pathname authority only; S2 includes conservative HOLD on a lost
staging result and interrupted promotion reconciliation. Reuse within
these demonstrated boundaries. See the [original independent review](../../design-history/v02-independent-review-2026-12-07.md)
for historical evidence and recommendations, not active requirements.

Phase 1 uses the useful invariants manually, including frozen authority,
net-delta, evidence applicability and exact acceptance. Phase 2 automates
these and the recovery/runtime mechanisms, and provides prior model
experience as relevant context. Phase 1 includes a larger directed batch; Phase 3 considers automatic
outer-loop selection and evidence-driven optimization after directed
product delivery. Implementation-first
preparation may be tried already in phase 1 when justified; measure
combined cost and acceptance quality, not just first-edit latency.

Do not restore fixed edit maps, required completion of obsolete slices,
mandatory research phases, artificial complexity scoring, universal
workflow infrastructure, or blanket shell restrictions. Reuse is
selective, not a reinstatement of all archived requirements.


## B first IMPLEMENT v2 — 2026-12-08

Arm B ran in relocated checkout C, with a distinct OpenCode project ID. One Build prompt consumed 2781.281 active seconds; seven paths differ from the initial draft. Provisional checkpoint `435213fd7c826b4ffbd5bd416da5a87e483a183d`, tree `6a53194edeccd31faaff390117609c5b05b21e78`, parent `73215c55ebba6ce79c4e8597e047eb024ea64bb5`. Reported ready, not accepted. See [full operator audit](../../evidence/forksync-v0.2-pilot-63-20261208/reviews/B-implement-audit.md) for native evidence, limitations, scope deviations, economics and next plan. Remaining engineering 1418.719 seconds/five prompts; acceptance 1200 seconds/two prompts. Next: fresh Plan ACCEPT v2; no prompt or authority changes. A remains frozen.


## B first ACCEPT v2 — 2026-12-08

Candidate `435213fd7c826b4ffbd5bd416da5a87e483a183d`, tree `6a53194edeccd31faaff390117609c5b05b21e78`, parent E `73215c55ebba6ce79c4e8597e047eb024ea64bb5`. Fresh Plan session, same requested model and max effort, exact reusable ACCEPT v2. Native verdict PASS, no agent findings. Active acceptance 703.722 seconds, 90 calls, total B 3485.003 seconds/two prompts. Engineering remaining 1418.719 seconds/five prompts; acceptance 496.278 seconds/one prompt. The first pair completed autonomously but did not establish accepted behavior: operator source audit B-R1-F01 identifies loss of the executor's error-response body timeout before transport framing; no promotion. Other evidence limitations and comparison with A are preserved in the [full audit](../../evidence/forksync-v0.2-pilot-63-20261208/reviews/B-accept-v2-audit.md). Preserve original PASS unchanged.

Next: targeted negative regression for stalled HTTP error response and correction using the same IMPLEMENT v2 with dynamic findings, if continuing within existing allowances; then the remaining ACCEPT v2 final follow-up. No repeat of A, no prompt rewrite, no budget reset, no accepted baseline or larger sequential batch until justified acceptance and operator gates. AGENTS.md policy remains operator-owned. Independent architecture review and larger historical batch remain subsequent milestones.


## Proposed quality-first research after B

See [five quality-first migration hypotheses](quality-hypotheses.md) for the proposed experimental combinations, evidence criteria, and order of investigation. They are research hypotheses, not adopted requirements or changes to the current B correction protocol.


## Independent quality-first architecture review — Astra XHigh

[Original independent report](../../evidence/forksync-v0.2-pilot-63-20261208/reviews/quality-independent-astra-xhigh.report.md) and [research refinements](quality-hypotheses.md#independent-astra-xhigh-review--research-refinement) retained. Reviewer identity/effort is operator-reported; final report only, native export not supplied. Review supports the direct two-operation architecture and independently corroborates the static B-R1-F01 mechanism, not runtime reproduction. Preserve historical A/B results, original B PASS and operator HOLD; no promotion, prompt/authority/design changes or budget reset.

**Current next action (supersedes earlier proposed sequence):** prepare an isolated matched E/B HTTP-JSON behavioral probe, without using either remaining agent allowance. Confirm the held error-body read, finite chunk limit with header/total disabled, completed-500 control, independent watchdog, actual completion/classification and exact source attribution. Branch on confirmed/refuted/inconclusive observations as specified in the research refinement. Only a confirmed regression licenses the proposed bounded correction with existing IMPLEMENT/ACCEPT v2. No blanket claim of acceptance follows from the probe. Remaining engineering 1418.719 seconds/five prompts and acceptance 496.278 seconds/one prompt unchanged. AGENTS.md disposition remains operator-owned.

Quality research: H4 first; H3 with blinded H5 calibration (discovery versus supplied-witness use); H2 on unseen ownership transitions; H1 split into feature structure and causal knowledge, with one targeted historical transport commit/keeper/assertion comparison before wider extraction. Migration-friendly engineering is an optional usage profile, not a restriction on existing forks. Additional reviewer deferred pending demonstrated residual need. Retain permanent guarantees and permit optional scaffolds through existing model choice/versioned instructions; empirical held-out quality, not AA alone, governs any relaxation. No new automatic capability machinery. Transfer to a materially different historical batch after justified baseline and quality calibration; then minimal directed product when supported by evidence. These are research recommendations, not new v0.2 requirements. No probe has been executed by this documentation step.


## Post-017 evidence and matched comparison — 2026-12-09

[Confirmed historical H4 result and current comparison plan](post017-comparison.md). B-R1-F01 is confirmed by a matched native probe, with E 3/3 and B 2/3 (finite stalled-body bound fails), actual exits 0/1 and intact historical B. Freeze B as a scoped false-PASS calibration example; no mandatory repair or promotion. New independent aggregate 017 comparison pinned prospectively to E=T `2c3c40e70b66bfa428157a04ff0612fc9dcb333f` on common U0 `9e65f320a08ceb93528a22d718a4b3504a6a09b5`. 869 changed paths, 59 original overlaps, three direct 017 overlaps; do not substitute interval. Next: targeted boundary/oracle and matched-input preparation, followed by unchanged v2 roles with equal conditions. This supersedes the old proposed sequential repair-first roadmap. No prompt/design/authority change, no F04 closure, no agent dispatch.

<!-- live-017-autonomous-convergence-20261209 -->
## Current decision — live 017 autonomous convergence

[Active research record and coordinator boundary](live-017-autonomous-convergence.md). This supersedes prior proposals to manually repair the Muse candidate or revive historical B. Findings route to unchanged IMPLEMENT; independent adjudication is private, AA=25 remains blind, and no promotion is authorized.

<!-- live017-local-implementation-and-fresh-disposition-20261209 -->
Fresh ACCEPT plan-only noncompletion is recorded in [live 017](live-017-autonomous-convergence.md). Native success is not an operation verdict. No bespoke continuation or new orchestration entity is adopted. Preserve failed result; use the existing controller's operation-completion boundary; investigate effective role permissions/instructions if noncompletion recurs during necessary review. Continue the primary experiment with independent first ACCEPT of AA25 candidate. Preserve arm isolation and do not hand-repair candidate code.

<!-- live017-local-accept-observation-20261209 -->

### AA25 ACCEPT execution and operator disposition

The independent AA25 review of 908886b4 / aa6e1a2e completed and reported PASS. Actual native agent was Build, not Plan; fresh session identity and actual model splashA3b/qwen4-a3b xhigh are in the archived export. The batch state read by the reviewer still named Muse. The measured worktree remained clean, but this is not evidence of enforced read-only permissions. Keep the actual execution mode separate from the intended mode. Do not retroactively change the run identity or repair the candidate for research. Preserve agent verdict separately from independently justified operator disposition. No promotion is authorized. No additional role, retry prompt, mandatory fresh-session fallback, or reviewer is established by this observation. Native completion and test counts do not establish operation correctness; applicable obligations and assertion strength still determine acceptance.

<!-- opencode-baseline-validation-20261209 -->

## OpenCode baseline repair and project validation knowledge (2026-12-09)

The actual maintained fork F0 is `f245749254184dce1b4034eba9714a31289b46f8`, not upstream U0 or an experimental candidate. Its full 47-lane headless/source run had 10 problematic outcomes; six fixture/harness corrections passed focused validation (852 pass, 3 skip, 0 fail) at tree `e9a7119cb9ac5e83e1a88df1b81e24d36c80cbd1` and were applied to the original checkout. Full baseline remains NOT QUALIFIED. Raw logs, commands, plans, exact patch, and one-time scripts: `evidence/opencode-baseline-20261209/`. No experiment promotion or retroactive acceptance. Remaining failures and collector defects require targeted closure. The permanent headless runner has not been qualified.

OpenCode active documentation is `docs/fork/{contract,keepers,seams,validation}.md`; prior feature-016 paths are historical locators. For future projects use explicit configuration of semantic knowledge locations and native validation commands, not this directory convention. Existing experimental inputs stay frozen; old pinned pilot scripts are historical, not a live project discovery contract. H3–H5 are paused for baseline restoration; preserve already collected research observations. Resume calibration after independent qualification, without inventing a validator role, additional acceptance agent, or blanket full-suite requirement for every intermediate batch.

<!-- native-validation-profile-20261210 -->
### OpenCode native macOS profile decision

The operator rejects recurring Docker/Rancher/Linux VM runs as the ordinary local validation path. This supersedes the earlier proposed Linux-first diagnostic. Qualify native non-GUI checks using isolated HOME/TMPDIR/XDG and explicit real tools. U0 had 41/47 zero-exit lanes before this diagnostic. Probe only the previously failed areas: modern Bash through private PATH, real lsof/ps, isolated TUI Find, the exact prior browser failures with one worker, and a disclosed stability webServer.cwd correction. Preserve all previous results and do not claim that focused passes qualify the complete profile. See [the candidate recipe](../../evidence/opencode-baseline-20261209/macos-profile-candidate.md). Freeze platform/GUI exclusions only with established reasons; keep the remaining material obligations open. No new H3/H5 measurement or production change is implied.
