# ForkSync v0.2 — Execution experiment

**Historical experiment log.** The [current specification](../../specs/001-directed-maintenance/spec.md)
and [living design](../v0.2-design.md) govern new work. The pilot prompts
below preserve earlier experiments. The controller uses [packaged instructions](../../specs/001-directed-maintenance/contracts/config.md#schema).

- [Original pilot](#12-first-experiment) · [Historical reuse](#14-historical-reuse-and-delivery-mapping) · [Product transition](#product-transition-2026-12-10)
- [First live batch](#first-live-batch--candidate-validation-and-independent-review-2026-12-13) · [First-use reconciliation](#first-use-architecture-reconciliation--2026-12-13)
- [December 21 proposal](#proposed-next-update-2026-12-21) · [Executed update and subsequent review](../../specs/001-directed-maintenance/research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21)

Paths under `evidence/` refer to local material excluded from Git.

## 1. Responsibility boundary

The pilot used two fixed instructions, [IMPLEMENT](forksync.implement.md)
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

### Disposition of the historical pilot

The A and B trials and original reports are retained in [pilot results](pilot-63-results.md). Neither is authorized for promotion; B is a frozen defective control after the confirmed native witness. No further historical B repair is required. The current research order is maintained in [quality hypotheses](quality-hypotheses.md#order-of-work-and-boundaries).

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

Arm B ran in relocated checkout C, with a distinct OpenCode project ID. One Build prompt consumed 2781.281 active seconds; seven paths differ from the initial draft. Provisional checkpoint `435213fd7c826b4ffbd5bd416da5a87e483a183d`, tree `6a53194edeccd31faaff390117609c5b05b21e78`, parent `73215c55ebba6ce79c4e8597e047eb024ea64bb5`. Reported ready, not accepted. See full operator audit (local file `evidence/forksync-v0.2-pilot-63-20261208/reviews/B-implement-audit.md`) for native evidence, limitations, scope deviations, economics and next plan. Remaining engineering 1418.719 seconds/five prompts; acceptance 1200 seconds/two prompts. The subsequent fresh Plan ACCEPT v2 is recorded below. A remains frozen.


## B first ACCEPT v2 — 2026-12-08

Candidate `435213fd7c826b4ffbd5bd416da5a87e483a183d`, tree `6a53194edeccd31faaff390117609c5b05b21e78`, parent E `73215c55ebba6ce79c4e8597e047eb024ea64bb5`. Fresh Plan session, same requested model and max effort, exact reusable ACCEPT v2. Native verdict PASS, no agent findings. Active acceptance 703.722 seconds, 90 calls, total B 3485.003 seconds/two prompts. Engineering remaining 1418.719 seconds/five prompts; acceptance 496.278 seconds/one prompt. The first pair completed autonomously but did not establish accepted behavior: operator source audit B-R1-F01 identifies loss of the executor's error-response body timeout before transport framing; no promotion. Other evidence limitations and comparison with A are preserved in the full audit (local file `evidence/forksync-v0.2-pilot-63-20261208/reviews/B-accept-v2-audit.md`). Preserve original PASS unchanged.

The subsequent matched witness confirmed B-R1-F01; B remains frozen. See [the confirmed observation](post017-comparison.md). The original allowances above are historical, not limits for current trials.


## Proposed quality-first research after B

See [five quality-first migration hypotheses](quality-hypotheses.md) for the active research order and evidence criteria. The hypotheses are not adopted implementation requirements.


## Independent quality-first architecture review — Astra XHigh

Original independent report (local file `evidence/forksync-v0.2-pilot-63-20261208/reviews/quality-independent-astra-xhigh.report.md`) and [research refinements](quality-hypotheses.md#independent-astra-xhigh-review--research-refinement) retained. Reviewer identity/effort is operator-reported; final report only, native export not supplied. Review supports the direct two-operation architecture and independently corroborates the static B-R1-F01 mechanism, not runtime reproduction. Preserve historical A/B results, original B PASS and operator HOLD; no promotion, prompt/authority/design changes or budget reset.

The independent review recommended a matched E/B probe before any repair. That probe was completed and B was frozen; the [confirmed result](post017-comparison.md) supersedes the repair proposal.

Quality research: H4 first; H3 with blinded H5 calibration (discovery versus supplied-witness use); H2 on unseen ownership transitions; H1 split into feature structure and causal knowledge, with one targeted historical transport commit/keeper/assertion comparison before wider extraction. Migration-friendly engineering is an optional usage profile, not a restriction on existing forks. Additional reviewer deferred pending demonstrated residual need. Retain permanent guarantees and permit optional scaffolds through existing model choice/versioned instructions; empirical held-out quality, not AA alone, governs any relaxation. No new automatic capability machinery. Transfer to a materially different historical batch after justified baseline and quality calibration; then minimal directed product when supported by evidence. These are research recommendations, not new v0.2 requirements. No probe has been executed by this documentation step.


## Post-017 evidence and matched comparison — 2026-12-09

[Confirmed H4 result and live 017 selection](post017-comparison.md): B-R1-F01 is independently demonstrated. B remains a scoped false-PASS control. The original/improved comparison plan was superseded by independent live 017 arms; see [the actual runs](live-017-autonomous-convergence.md).

<!-- live-017-autonomous-convergence-20261209 -->
## Current decision — live 017 autonomous convergence

[Active research record and coordinator boundary](live-017-autonomous-convergence.md). This supersedes prior proposals to manually repair the Muse candidate or revive historical B. Findings route to unchanged IMPLEMENT; independent adjudication is private, AA=25 remains blind, and no promotion is authorized.

<!-- live017-local-implementation-and-fresh-disposition-20261209 -->
Fresh ACCEPT plan-only noncompletion is recorded in [live 017](live-017-autonomous-convergence.md). Native success is not an operation verdict. No bespoke continuation or new orchestration entity is adopted. Preserve failed result; use the existing controller's operation-completion boundary; investigate effective role permissions/instructions if noncompletion recurs during necessary review. The independent first ACCEPT of AA25 was subsequently executed and is recorded below. Preserve arm isolation and do not hand-repair candidate code.

<!-- live017-local-accept-observation-20261209 -->

### AA25 ACCEPT execution and operator disposition

The independent AA25 review of 908886b4 / aa6e1a2e completed and reported PASS. Actual native agent was Build, not Plan; fresh session identity and actual model splashA3b/qwen4-a3b xhigh are in the archived export. The batch state read by the reviewer still named Muse. The measured worktree remained clean, but this is not evidence of enforced read-only permissions. Keep the actual execution mode separate from the intended mode. Do not retroactively change the run identity or repair the candidate for research. Preserve agent verdict separately from independently justified operator disposition. No promotion is authorized. No additional role, retry prompt, mandatory fresh-session fallback, or reviewer is established by this observation. Native completion and test counts do not establish operation correctness; applicable obligations and assertion strength still determine acceptance.

<!-- opencode-baseline-validation-20261209 -->

## OpenCode baseline repair and project validation knowledge (2026-12-09)

The actual maintained fork F0 is `f245749254184dce1b4034eba9714a31289b46f8`, not upstream U0 or an experimental candidate. Its full 47-lane headless/source run had 10 problematic outcomes; six fixture/harness corrections passed focused validation (852 pass, 3 skip, 0 fail) at tree `e9a7119cb9ac5e83e1a88df1b81e24d36c80cbd1` and were applied to the original checkout. Full baseline remains NOT QUALIFIED. Raw logs, commands, plans, exact patch, and one-time scripts: `evidence/opencode-baseline-20261209/`. No experiment promotion or retroactive acceptance. Remaining failures and collector defects require targeted closure. The permanent headless runner has not been qualified.

OpenCode active documentation is `docs/fork/{contract,keepers,seams,validation}.md`; prior feature-016 paths are historical locators. For future projects use explicit configuration of semantic knowledge locations and native validation commands, not this directory convention. Existing experimental inputs stay frozen; old pinned pilot scripts are historical, not a live project discovery contract. Fixed-case H3/H5 calibration may proceed using independently established controls; qualify the baseline before a new full migration. Preserve already collected research observations, without inventing a validator role, additional acceptance agent, or blanket full-suite requirement for every intermediate batch.

<!-- native-validation-profile-20261210 -->
### OpenCode native macOS profile decision

Native macOS is the selected ordinary OpenCode environment; no recurring Docker/Rancher/Linux VM requirement. Pure U0 `9e65f320a0` had 41/47 zero-exit lanes in the full initial profile. A focused diagnostic with Bun 1.4.4, real Bash 5.3.20 via private PATH, real lsof/ps, isolated test state and headless Playwright recorded Core shell 662 pass/0 fail, CLI port 3/0, TUI Find 7/1, one component failure, E2E 2/36 and stability 28/11 with a disclosed webServer.cwd correction. No upstream production/test assertion changes. This establishes the value of environment normalization, not a qualified profile or permission to waive remaining failures. See candidate recipe (local file `evidence/opencode-baseline-20261209/macos-profile-candidate.md`).

The controller-owned executable recipe in the [design baseline](../v0.2-design.md#project-validation-execution) replaces agent-side environment reconstruction. Keep project-local dependency ownership and configured knowledge locations. The full applicable profile remains a promotion gate. GUI/platform exclusions require reasons; unresolved red tests remain unresolved.


<!-- opencode-prefork-comparison-81a596630ae4 -->
## OpenCode pre-feature validation comparison (2026-12-10)

Consolidated fork `81a596630ae4d19ab4875177fe344b4e7e69b84a` (tree `bbfed5fad6ef94eb6c0f21e95117a0c66ea3eeac`) preserves the pre-fold tree and all 22
verified repair/knowledge files. Final focused Core typecheck and recorded runner
passed. The pre-feature reference is `fd9d85672251febfe17bd90eb7c36d1c8fb74144` (45/47 lanes green, five observed
failures); the consolidated infrastructure/Spec Kit parent is
`9e98c47b6a39c040f6dadf7749cca4588f96c5e8`. The recipe bytes are unchanged
(SHA256 `b3e170b1fa8b9848f34aa96ea8403dcf9a2058b8b7bcd162fc5ada98f96d7b63`). The reference and the fork use the same
resolved controller invocation, native tool identities and macOS platform.
No new upstream fixture repair, blacklist entry or failure waiver was introduced
by this comparison.

The full fork profile recorded 44/47
green lanes, native exit 1. Non-green lanes:
packages-core, app-components, app-e2e. Exact commands, test observations,
native logs and the reference comparison are retained in
`evidence/opencode-baseline-20261209/fork-comparison-81a596630ae4.zip`.
Known failures remain observations, not automatic PASS or permanent exclusions.
Compare affected semantics and changed premises before declaring an accepted
baseline. Excluded GUI/platform/artifact lanes and F04 are not certified.
Do not repeat the reference or full comparison just to obtain a greener run.
H3/H5 fixed-case calibration is the next research task after dispositioning the
comparison; historical A/B/AA25/AA41 inputs and verdicts remain unchanged.

<!-- h3-01-results-and-h5-02-20261210 -->

### H3-01 result and next decision (2026-12-10)

Both unchanged ACCEPT v2 and Alternative ACCEPT found the independently established B-R1-F01 on exact historical B `435213fd7c826b4ffbd5bd416da5a87e483a183d` / `6a53194edeccd31faaff390117609c5b05b21e78`, within Item 1 HTTP execution. Both original submitted prompts match the dispatch receipt. Muse Ember 1.1 max (operator AA41 estimate) was used in two separate sessions, but both ran sequentially in arm01, not the prepared independent directories. The v2 session was Build (`ses_d9ee26379ffeEuqRR7tbYjleb6`), 212.837 active seconds; Alternative was Plan (`ses_d9ede951effeie11Yq6AJ50QVF`), 235.776 seconds. Both read the same current batch state and retained the same tracked candidate tree; no observed other-session access. First removed its scratch probes; ignored-artifact equivalence not established. Mode and checkout deviations prevent a clean causal prompt comparison. No repeat is needed just to restore the experimental design.

Both independently traced the disabled executor body limits and exercised a new scratch probe, without the operator H4 witness or prior review verdict. V2 observed pending at 3502 ms with headers disabled and chunk 1000 ms, and a header-limit positive control settled at 1010 ms. Its probe reports observations and intentionally exits 0, not a passing behavioral assertion. Full AI 2325 pass/29 skip/0 fail; fresh relevant test commands support the finding; an additional verbose pipeline did not preserve its inner exit. Alternative used a read-start barrier and virtual clock, first hit a missing effect dependency in scratch, corrected the link, then observed noncompletion beyond 20 virtual minutes with disabled headers and wrong phase/classification with default headers (2 assertion failures, exit 1). Both identify the independently confirmed defect; Alternative's probe is more discriminating on the wrong phase. Neither ran the matched E probe again; reuse the established historical H4 comparison. Do not generalize the finding to loss of every total timeout. Do not turn either proposed old split-owner design into current Keepers. No promotion, B correction, fresh repetition, or extra reviewer. The experiment supports independent discovery at this scoped boundary with both prompts, not causal superiority, full acceptance reliability, or an economic ranking. AA41 is now the primary practical model; AA25 remains a fallback-specific question, not a mandatory duplicate. The operator reports AA41 is currently cheaper than the prior AA25 usage; price/total cost not independently measured here.

Next: H5-02 uses the exact current OpenCode snapshot `81a596630ae4d19ab4875177fe344b4e7e69b84a` / `bbfed5fad6ef94eb6c0f21e95117a0c66ea3eeac`, upstream U0 `9e65f320a08ceb93528a22d718a4b3504a6a09b5`. This is a scoped current-server TLS badge presentation control, not a new migration: F0=C, E=T=U0. The prior matched full profile reported all 14 TLS badge browser identities passed (operator onboarding, archived exact reference SHA256 6d10430cf44248265a11142564d5ab1799f89e7fe3572d552dd21e8b8dd156ce); no blanket label that all badge semantics or the whole fork are correct. Use the same frozen native recipe (SHA256 b3e170b1fa8b9848f34aa96ea8403dcf9a2058b8b7bcd162fc5ada98f96d7b63) in two independent fresh Plan sessions with identical scopes and model, only the original ACCEPT prompt varies (common batch-state locator). Prior outcome, private reference, comparison and known labels are not agent inputs. Both independently execute the applicable keeper with the recipe, and assess assertion meaning and other applicable focused evidence. This tests evidence use, scoped acceptance/false blockers and actual agent recipe adoption, not unseen migration discovery. Any new finding must be adjudicated rather than penalized automatically. No full profile rerun, new blacklist, source edits or additional implementation role. Full baseline remains unqualified and F04 open. Proceed toward transfer after sufficient evidence, not a growing benchmark matrix; outstanding baseline prerequisites remain for a new full migration. Archive the actual H5-02 runs separately when received. This research record documents the decision; it does not claim the new preparation or agent dispatch has completed.

<!-- h5-02-reference-location-20261210 -->

H5-02 preparation does not require a research archive at one particular filesystem path. Verify the original SHA256 directly or as an embedded native archive where available; otherwise retain the already documented scoped observation from onboarding and mark the reference as not reverified. The latter supports a scoped recipe/adoption review, not strict sound-control scoring until the prior reference is reconciled. Neither the archived observation nor the operator label is agent input. Candidate, recipe, authority and runtime identity gates remain mandatory. The old pre-feature reference is provenance for prior comparison, not a necessary Git object for reviewing this fixed current snapshot against U0. The consolidated infrastructure/Spec Kit commit is 9e98c47b6a39c040f6dadf7749cca4588f96c5e8. No full test rerun, source edit, exception or promotion is implied.

<!-- h5-02-result-and-adjudication-20261210 -->

### H5-02 — current fork badge calibration and recipe adoption (2026-12-10)

Frozen candidate 81a596630ae4d19ab4875177fe344b4e7e69b84a, tree bbfed5fad6ef94eb6c0f21e95117a0c66ea3eeac. E=T=U0 9e65f320a08ceb93528a22d718a4b3504a6a09b5. This is not a new migration. Both fresh independent Plan sessions used Muse max (AA41), different prepared project IDs/checkouts, exact original prompt hashes, same frozen authority and recipe b3e170b1fa8b9848f34aa96ea8403dcf9a2058b8b7bcd162fc5ada98f96d7b63. Native snapshots show no tracked changes. Both agents executed actual built headless TLS badge 14/14 and focused owner unit tests 54/54, with explicit exit 0. v2 first masked a unit exit with a pipeline but repeated unpiped with exit 0; App typecheck 2573 files clean. Alternative did not run typecheck; both did not separately establish development/compiled parity and native standalone smoke. No global qualification or F04 closure.

Original verdicts: v2 PASS; Alternative FINDINGS. Preserve both without retrospective rewriting. Alternative independently challenged the very same green keeper: legacy sidebarOrganize 'projects' maps to 'consolidated' in dev/local desktop, not 'customize'; actual ProjectLanding/EmptyProjects has no layout.home.setFocused binding, so opening general Settings can capture an absent stored key instead of the resolved server. v2 noticed the missing binding but inferred harmlessness from the vertical badge guard and the purported coverage of test 12; that does not establish Settings capture after switching to horizontal. Direct source chain and feature 013 context contract support a material unverified obligation. The prior archive is verified but its 14/14 does not independently label this whole scope sound. Source-level finding must be dynamically reproduced as required by feature 013. No claim of verified false PASS or defect repair before the diagnostic result. A private diagnostic, not a measured agent input, adds a separate explicit customize scenario preserving the legacy test; only upon reproduction at the actual badge assertion does it try the existing Home model's focused-context publication pattern in EmptyProjects and run the full badge suite and App typecheck on the disposable copy. No candidate, frozen authority, measured state, or maintained source edits. The new evidence tests the precise causal chain, not the full baseline.

Provisional decision: real model use of n.py established for ACCEPT (including fresh Plan); IMPLEMENT integration not tested. Prefer Alternative as the next practical ACCEPT if the distinguishing counterexample is confirmed; this is not statistical superiority or a mandate for two reviewers. H3-01 both detected real transport defect, H5-02 may distinguish test-branch evidence use. No further historical B work or AA25 duplicate. Do not expand architecture; complete only the needed baseline repair/qualification before a full migration. A corrected diagnostic is scoped evidence, not a repaired baseline or permission to promote. Raw reports, exact preparation and diagnostic records remain under evidence/forksync-v0.2-h3-20261210/h5-02.

<!-- h5-02-diagnostic-closure-fix-20261210 -->

H5-02 first operator probe was inconclusive: the new diagnostic captured the Node-side constant A in a browser page.evaluate closure (ReferenceError). No branch or badge failure was observed; no owner correction ran. Preserve the original receipt and logs. Diagnostic v2 passes A explicitly as an evaluation argument at both health observations, checks the actual EmptyProjects loading target and Browse projects control, and records the final badge value at the failed assertion. No change to measured candidates, authority, prior verdicts or recipe. Reuse existing Chromium cache; a fresh disposable checkout still requires its own locked install. No new agent invocation.

<!-- h5-02-confirmed-and-next-correction-20261210 -->

### H5-02 independently adjudicated (2026-12-10)

The pair is no longer a sound control. The identical green 14/14 badge and 54/54 unit results did not establish branch reachability. ACCEPT v2 issued a false scoped PASS; Alternative identified a real contract violation and the weak witness. On exact `81a596630ae4d19ab4875177fe344b4e7e69b84a` plus one additive diagnostic test, explicit customize Home reached the real EmptyProjects branch with healthy bundled Server A and an absent stored key. Settings rendered CA:UNKNOWN instead of CA:BUNDLED (exit 1). A separately tested operator-proposed owner correction produced CA:BUNDLED, all 15 badge cases passed, and App typecheck passed (2,573 files). All four command-log digests and both patch digests in the proof archive were checked. Original measured sessions and maintained source were unchanged; earlier inconclusive probe remains archived. The positive control does not establish global correctness or all channel/runtime obligations. No automatic promotion.

Operational decision: provisionally use Alternative ACCEPT as the single independent reviewer for the next real maintenance cycle; retain both prompt versions and the limits of this small comparison. Do not add a challenger, repeat B, or duplicate on AA25. Both reviewers successfully used the new native recipe in Plan. Next, run one separate AA41 IMPLEMENT v3 correction on the current pinned snapshot with the actual Alternative finding and independently reproduced test-only witness. The tested operator fix and other arm's report remain private. This measures correction and evidence-use with the recipe, not blind discovery or migration. A subsequent independent scoped ACCEPT can evaluate the corrected behavior. The new baseline remains unqualified: prior recorded-runner, composer/focus, mobile timeline and test-equivalence questions remain open, as do full qualification and F04. No new exclusions. No third role or fresh infrastructure project.

<!-- H5-02-CORRECTION-IMPLEMENT -->
### H5-02: supplied-evidence correction (AA41)

IMPLEMENT v3, fresh Build, same frozen recipe and known H5-02-F01 report plus operator-reproduced negative witness; private solution withheld. Session `ses_d9ea19b45ffe3FppjB6p72xrZ3`, exact checkpoint `a726be323a2e22029bde54f329f134a0b9da537a` (tree `a0bca3f649e5bbdb95753ca417a72783eeda1747`), parent `81a596630ae4d19ab4875177fe344b4e7e69b84a`. Changed only `home/projects/landing.tsx` and `e2e/regression/tls-ca-badge.spec.ts`: publish existing resolved project-start connection through Layout's transient focused API, clear on unmount, additive explicit-customize branch witness. Original 14 cases retained. Native export: 15 browser pass, 62 focused unit pass, App typecheck 2,573 files, exit 0 for each on same final tree. Actual implementation evidence, not independent acceptance. No new migration, no full qualification, no promotion. Evidence-use and recipe invocation demonstrated; scoped correction ACCEPT remains pending. Raw export SHA256 `88cc6c7aaed1fd5ac59f3d34b4f104c9a15144e59b4a314fd24261c7f14960ea`; evidence `evidence/forksync-v0.2-h3-20261210/h5-02/correction-implementation/`.

<!-- H5-02-CORRECTION-ACCEPT -->
### H5-02 correction reviewed (2026-12-10)

AA41 max, fresh Plan, exact Alternative prompt, checkpoint `a726be323a2e22029bde54f329f134a0b9da537a`, tree `a0bca3f649e5bbdb95753ca417a72783eeda1747`, parent `81a596630ae4d19ab4875177fe344b4e7e69b84a`. Reported scoped PASS. Native logs independently support closure of the reproduced EmptyProjects capture defect: the branch-sensitive witness passes, 62 focused units and App typecheck pass. Original 15-case suite actually returned 14 pass / 1 fail, exit 1. The old legacy `projects` seed enters consolidated overview Home under dev; the failure snapshot shows Recent sessions, and the unchanged overview machine persists fallback 4096 instead of absent 4999. It is not evidence of failure in the corrected EmptyProjects branch. Two additional diagnostic runs failed the same assertion; one used a pipeline with falsely reported `PIPE_EXIT:0`, so that command's exit is not trusted. Preserve these observations, the actual PASS report, and the raw export SHA256 `4d33b408471f6334f4bcae946cd282927cd3087c83ec5f5d82f95b09a6c2aa50` in `evidence/forksync-v0.2-h3-20261210/h5-02/correction-accept/`. Do not turn this into a green suite, a full baseline PASS or an independent blind sound-control result. Both agents used the frozen native recipe successfully. The subsequent fixture consolidation is a separate operator action: retain the original test title with the branch-sensitive body and all behavioral assertions, no blacklist or extra reviewer. The existing correction commit remains immutable. Further migration depends on baseline qualification; F04 stays open.

<!-- H5-02-KEEPER-CONSOLIDATED -->
The operator consolidated the duplicated branch witness into the original keeper identity, preserving the other 13 cases and stronger assertions. Exact product/test tree `9e4c30568512a912f2f416e7f128a2424991fba2`: 14/14, native exit 0; log SHA256 `890dc19ca59fe85e1b52555ab144d348a65a42b12a8325ec5cb365c7595be811`. The independently reviewed production blob is unchanged. Applied exact product/test delta and causal notes to main OpenCode working tree at `81a596630ae4d19ab4875177fe344b4e7e69b84a`; prospective tree including docs `d9928458b774be71439339042d74107dab895648`. No commit, full baseline qualification, promotion or release acceptance. Proceed to the open baseline questions, not another reviewer calibration.

## Product transition (2026-12-10)

Two Astra XHigh reviews of `bb9a35a33ad99617adbf589cffd92e6199f0e5aa` recommended combining transfer testing with delivery and then identified the concrete reuse boundary. The operator-reported reviewer inspected selected local evidence and source/test scenarios, not an executed controller regression suite. Preserve both original reports under `evidence/forksync-v0.2-product-review-20261210/`; their judgments are not proof of compatibility of reused code.

The current direction is to prepare the first complete directed v0.2 vertical slice now. The next wanted materially different upstream interval is its real product test; another manually coordinated migration is no longer a prerequisite for controller development. The actual starting pair, required reference evidence, validation policy and independent runtime remain prerequisites for a real accepted migration. Current OpenCode working-tree correction and 14/14 targeted badge evidence are not full baseline qualification; F04 remains open. Stop dedicated H1-H5 calibration unless a concrete product failure creates a decision-changing question. Use the existing migration-friendly fork changes, skill and causal knowledge in normal engineering. H1/H2 causal benefits and generalized reviewer reliability remain unproven.

Working pair: exact IMPLEMENT v3 and Alternative ACCEPT bodies from native correction sessions `ses_d9ea19b45ffe3FppjB6p72xrZ3` and `ses_d9e994eccffeii4YWfVXV69Fme`. Their SHA256 values, respectively, are `382b5714b40a3727ccd00c1979c9e07c2da607613f4667a741f5bef943a240de` and `e4fb4fbb15a1279e186d8377d3e354efe50c8a0646cf8aa4d64a797779de4e73`. The standalone instruction files now hold these exact submitted bodies (including the batch-state locator, without a fabricated trailing newline). Previous prompt files remain in the pinned history. A minimal structured result/correlation interface may be needed for reliable controller consumption; treat any actual instruction change as a new version, not as already-tested text. AA41 max is the first operational choice on current evidence and operator economics; AA25 is a fallback question, not a repeated experiment or development-model ceiling.

Reuse decision, verified against the pinned ForkSync source:

- Reuse `RepositoryLock.acquire` with the actual lock class and `GitRepository` operations `prepare_draft`, `create_provisional_commit`, `retain_draft_objects`, `retain_stage_objects`, `retain_provisional`, `retain_candidate`, `observe`, `commit_details`, `update_ref_cas` where their authority contract applies; keep the explicit-base merge-tree and exact identities. `OperationAuthority` is an existing Git operation input, not a reason to retain legacy run/assignment tables. The current engine imports the concrete lock from `store.py` and validates it against repository layout.
- Extract attributable checkpoint behavior from `inspect_assignment`/`stage_assignment`: index equals anchor before staging, no unsafe/unknown/protected paths, unchanged observation before staging, exact observed delta equals staged paths, exact written tree and parent. Remove the predeclared product path restriction from the new path; do not broaden permission to edit protected inputs. Preserve rollback/ignored collision and original-ref checks. Do not fake assignments.
- Reuse `verify_endpoint_interval`, `DraftResult.as_evidence`, `verify_executable`, `prepare_prompt_intent`, and compatible `NativeHTTPClient`, `observe_turn`, `observe_quiescence`, interrupt/export and process observations. `dispatch_prompt` currently requires legacy `NativeProfile`, `ProjectInputs` and `AuthorizedRole`; adapt the actual native request and verification boundaries rather than reconstruct the old three-role policy. Verify the installed OpenCode interface and actual writer behavior before claiming runtime compatibility.
- Use a small separate v0.2 per-repository SQLite state, retained Git refs and immutable receipt files. Preserve intent-before-effect and observed ref reconciliation, not the legacy store schema. The old `_evidence_blockers` predicate does not distinguish final from intermediate PASS. Normal and recovery paths share a new protected final gate. A CAS already performed before a crash is reconciled as that exact intended effect, never a new promotion based on stale acceptance.
- Keep `prepare_validation`/`verify_validation`; the latter only checks recipe bytes against supplied metadata. Protect the invocation metadata independently. Reuse exact-workspace and direct child-exit observation where applicable from `candidate_validation.py`; its old capped logs, fixed ten-minute maximum and all-zero rule are not the new policy. OpenCode's current `n.py` full run emits a ZIP path and raw exit; `receipt.json`, `commands.json`, native logs and applicable test inventories are factual evidence. Do not make Python infer behavioral equivalence or add a general test DSL. The exact minimal observation/disposition correlation is a technical-plan decision.
- Leave `maintenance.py`'s mandatory feasibility/assignment plan, old `assignment_plan.py` and legacy acceptance formats out of the active v0.2 path. No dummy records or migration of old operational databases as a prerequisite. Preserve existing tests of directly reused mechanisms; port the decisive native and recovery scenarios into tests of the new public path.

First slice: one selected endpoint, one ordinary checkout, one batch/checkpoint, exact frozen inputs, direct IMPLEMENT/ACCEPT with finding feedback, full final native validation, one endpoint-parent final product commit, protected local CAS and restart/reconciliation. Use stronger models to develop ForkSync. Explicit operator-authorized model continuation after reconciliation and cumulative limits remain safety requirements; automatic routing and optional multi-commit packaging are not first-slice deliverables. No automatic remote publication. Technical choices, specifications and code remain subject to operator approval. The next real accepted migration, not synthetic green tests, establishes first-product usefulness; measure all human interventions and consumption.

## Thin-controller correction (2026-12-11)

The operator-selected correction follows Astra's focused review and follow-up. The prior implementation iterations introduced mandatory machine-correlatable test dispositions, a specialized project receipt and then private recipe AST inspection. These mechanisms did not establish real migration usefulness. Retire them rather than generalize or move them. The restored OpenCode recipe (`2bcdbd5f9826b1eb812c1b46ef646084ee492922`, recipe SHA256 `b3e170b1fa8b9848f34aa96ea8403dcf9a2058b8b7bcd162fc5ada98f96d7b63`) remains unchanged. The historical eight-failure archive demonstrates available native evidence, not qualification of the new F0.

The active Constitution, FR-010–018 and thin validation/result contracts supersede the earlier observation/disposition-correlation requirement. Python owns actual invocation, raw evidence identity, completion and affirmative writer reconciliation, frozen policy, exact current-turn/final-candidate binding and protected advancement. Independent ACCEPT accounts for observed failures, reference applicability, changed decisive assertions and material gaps. A policy-permitted complete nonzero result needs a bound explicit independent explanation and retains its real exit. We deliberately give up machine proof of exhaustive per-test enumeration; this residual semantic risk is explicit, not solved by another parser. Unknown writer state keeps its effect pending; no bypass of the final gate or automatic exclusions.

Keep IMPLEMENT v3 and Alternative ACCEPT body identities, existing direct loop, protected Git/lock/state/runtime and recovery mechanisms. Simplify only the affected footer, evidence and gate. Preserve historical verdicts, source identities, test receipts and evidence limitations. No new project protocol, AST or framework adapter, invented inventory, separate registry or repeat of H1–H5. Do not repair unrelated legacy runtime pin failures or rerun sufficient historical validation.

Complete the bounded correction, exercise the decisive public-path controls and one applicable regression gate, then use the existing native probe and the next operator-selected real interval with sufficient applicable reference evidence. Record actual operator intervention and consumption. Further architectural growth needs a demonstrated material product need or a necessary mechanical invariant; do not treat synthetic green counts, task completion or review approval as a substitute for a useful accepted migration. This is a design/scope decision, not proof of implementation, new baseline qualification or release acceptance. F04 remains separate.

## Directed delivery scope correction — independent second opinion (2026-12-11)

**Disposition:** keep the existing directed controller and reduce `001-directed-maintenance` in place. Return to targeted requirements/plan correction, not a new feature, architecture, research program or unchanged `/speckit.implement`. The operator agreed to this direction and requested Astra XHigh's second opinion; the coordinator adopts the conclusions below after that review. This supersedes the preceding direction to make a successful scratch probe a prerequisite for the wanted migration. It records a scope decision and outstanding investigation, not an amended implementation contract, task completion, new source qualification, migration authorization, or formal ratification of Constitution 1.1.0.

Reviewed ForkSync revision: `733294f75227d3352489b3f2f2038d45896f1044`. See the [decision retrospective](../../design-history/forksync-decision-retrospective-2026-12-11.md), [Constitution](../../.specify/memory/constitution.md), and the [current feature](../../specs/001-directed-maintenance/spec.md). Astra reported inspecting the pinned ForkSync and OpenCode revisions locally; its second opinion was supplied by the operator. It did not inspect private runtime traces or the unapplied `forksync-directed-completion.patch`. The coordinator's preliminary patch inspection found an ordinary `git apply --check` failure and concerns about preparation and authorization. Leave that patch unapplied; no obligation to salvage its implementation. Neither review establishes live compatibility or current regression success. The historical `52a74d6146dc5c8542b5b91d90cffe0a7d650fa1` regression (231 passes, three skips, exit 0) remains evidence for that exact source and applicable unchanged mechanisms only.

### Why change direction

The product removes recurring human fork-maintenance work, not merely implementation tasks. V0 and V0.1 were abandoned after locally reasonable mechanisms became requirements, generated further mechanisms and tests, and consumed development without demonstrating useful maintenance. V0.2 now shows the same specific failure mode in native profile provisioning and mandatory probe qualification: Desktop reportedly works, but no real IMPLEMENT turn has completed through the controller. A correct implementation of an unsuitable requirement does not resolve that problem. Keep concrete protection against lost acknowledgements, unknown writers, lost work and interrupted ref updates; those have a direct bearing on which action is safe next. Do not confuse those guarantees with incidental profile location, scratch-tool choreography or the timing of unrelated evidence.

### Decisions and coordinator-owned questions

Resolve only the following decision-changing questions before preparing the corrective slice. They are not assignments to an implementation agent or a new mandatory research phase.

1. **Native runtime / FR-006: remove the checkout-owned profile mandate, not necessarily the profile.** Keep the independent pinned executable outside the candidate, operator-authorized provider/model, attributable independent sessions, permission readback, protected inputs, retained diagnostics and recoverable writer ownership. Native OpenCode alone manages provider credentials. A reported `401 api_key_expired` establishes failure of one request, not the active Desktop account; the reported `EINVAL: invalid argument, kqueue` does not establish why native login failed. Client/server pairing and model listing are not provider authorization. `directed/native.py` (`prepare_directed_environment`, `ensure_quiet`, process ownership/shutdown) and OpenCode `packages/cli/src/services/server-connection.ts`, native auth commands and `services/site/src/docs/content/cli/providers.mdx` are the relevant boundaries. Establish which exact server, profile and account the selected executable actually uses, and whether an ordinary native, operator-authorized setup enables the owned server to complete a real turn. Prefer retaining the existing profile if that is the simplest working route. Do not attach to Desktop as a drop-in substitution: server-wide activity checks and owned-process shutdown have different premises. Obtain only missing local observations, with credentials and raw auth diagnostics kept private; no credential-store copying/parsing, synthesized login UI, or speculative provisioning machinery. The real attributed IMPLEMENT response is the decisive live observation once admission permits.

2. **Reference evidence / FR-003, FR-011: separate admission from final assessment without weakening authority.** The current `directed/config.py:freeze` requires complete F0 and applicable E/T receipts at initialization, while resume rejects changed frozen inputs. Removing the check alone would leave no sound way to admit later evidence. Freeze exact U0/F0/E/T, source and validation obligations, recipe/invocation, authorized scope and exception policy. Honor the selected OpenCode `docs/fork/validation.md` pre-migration F0 qualification requirement; identify actual applicable retained evidence and obtain only the missing material F0 observations before migration. Relevant executed E evidence (or T evidence with established applicability) must support the claims that require it, especially inherited-failure attribution, before final acceptance; a complete E archive is not an unconditional pre-IMPLEMENT gate unless the selected authority requires it. Bind later evidence by exact identity and digest to the existing final review manifest (`directed/results.py`); material changes invalidate affected assessment. Preserve original identities and private raw evidence. Do not relabel historical `81a59663` receipts, targeted keeper evidence or `review_plan()` success as qualification of the selected F0. Preserve default denial of inherited red and the independent explanation requirement for permitted complete nonzero execution. Coordinator must inventory actually available evidence, authority, source/recipe/runtime applicability and missing claims; do not run all references again by default.

3. **Scratch probe: diagnostic only; retire its PASS as an authority gate.** A two-turn scratch probe costs model turns, prescribes unrelated tool actions, and can pass its ACCEPT case merely because no edit occurs. A stored PASS does not prove present provider authorization. Review the current call sites of `verify_configured_probe` in `directed/controller.py` (including `evaluate_promotion_gate`), `native.py:verify_probe`, the `probe_sha256` final manifest binding in `results.py`, CLI/contracts and synthetic fixture receipt creation in `tests/support/directed_fixture.py`. Remove dependent dispatch, resume and promotion PASS prerequisites and obsolete tests of that prerequisite; preserve probe attempts and historical receipts as diagnostic evidence, explicit probe opt-in if retained, and `require_probe_cleanup` or its equivalent unresolved-writer interlock. A probe with unknown shutdown still blocks reuse. Preserve per-operation executable identity, actual session/role/permissions, current-turn terminal attribution, protection of inputs/refs, checkpoint and reconciliation. Test that a missing diagnostic PASS cannot block an otherwise authorized real turn, that unresolved probe writers do block, and that absent or stale independent final ACCEPT cannot advance the ref. Do not substitute another synthetic readiness token.

4. **Spec Kit consistency and validation: narrow the correction; no generalization project.** Check the [specification](../../specs/001-directed-maintenance/spec.md), [plan](../../specs/001-directed-maintenance/plan.md), [research decisions](../../specs/001-directed-maintenance/research.md), [configuration contract](../../specs/001-directed-maintenance/contracts/config.md), [CLI contract](../../specs/001-directed-maintenance/contracts/cli.md), [quickstart](../../specs/001-directed-maintenance/quickstart.md), data model and affected tasks/fixtures. Correct FR-003/006/011 and their dependent clauses, manifest/schema and probe wording only where needed; replace obsolete implementation-specific assertions with behavioral controls. Do not regenerate the backlog, reopen unaffected work or silently rewrite historic verification. Keep the current narrow OpenCode completion/cleanup check in `directed/validation.py` for this migration. Astra identified the actual reason: native `script/n.py` starts separate process groups and exit 1 can mean red or incomplete execution; its recorded cleanup result and pending lanes matter. The literal `app-stability` / `logs/stability-server.log` inference duplicates project knowledge, but no live orphan was demonstrated by D14. Defer changing that bounded integration unless a concrete blocker or an equally safe native simplification warrants it. No new adapter, project protocol, AST/report parser or changes to OpenCode just to satisfy a controller abstraction. ACCEPT, not Python, owns semantic failure attribution and coverage sufficiency. Coordinator must independently map affected requirements, code, contracts, negative controls and applicable prior evidence before delegating.

### Actual inputs and limits of the current evidence

Operator-selected interval (not a qualified baseline or permission to publish):

- U0 `9e65f320a08ceb93528a22d718a4b3504a6a09b5`; F0 `73e3cecd761bd48e81a21734f5950cb4ca2c26ee`.
- E `edc7fad96b83c9a7ec1c0f44fee10b0dafea2602`; T `c617e0993708983edb469fef5508c0d023507d25`.
- Dedicated OpenCode checkout; destination `forksync/maintenance`. Do not use or mutate the operator's main checkout as the controller's workspace.
- The supplied `maintenance-native-probe.json` actually binds E and T both to `c617e099...`, has no reference receipts, denies inherited red and explicitly authorizes scratch runtime probe only. It is not a real migration configuration. Do not change its scope/endpoint or invent receipts to make initialization pass. Prepare the wanted-interval configuration only with the actual applicable authority and evidence.
- The native probe config selects `opencode-go/muse-ember-1.1-free`, `max`, `build` for IMPLEMENT and `plan` for ACCEPT; 12 model turns and six validation runs. Reconcile the actual runtime binding with the authorized real-run configuration rather than silently inheriting scratch settings. The exact owned server's authorization and the selected F0's qualification remain open. SC-004 and SC-005 remain open; F04 is a separate packaged Desktop gate.

### Next slice and stopping rule

After the coordinator resolves the material evidence gaps above, prepare one coherent correction from the existing public `directed init/run` path to a real, attributed IMPLEMENT result on the wanted draft. Select the largest coherent slice the development model can complete (Terra Low, AA Intelligence Index approximately 29, is the sizing reference, not an artificial ceiling). Include the exact evidence, causal failure, necessary edits, negative controls and acceptance boundary in the executor prompt. Prefer a reviewed mechanical patch for purely documentary changes. Do not delegate primary investigation or design selection. Retain the existing Git draft, journal, finding handoff, checkpoint, validation and promotion mechanisms where applicable. Verify changed critical paths and one applicable regression gate; reuse sufficient unchanged evidence. A bounded, evidenced HOLD preserves work but is not successful delivery.

The immediate milestone is a terminal, attributable real IMPLEMENT turn with any changes durably checkpointed, writers reconciled and destination still at F0. A legitimate one-time native operator authorization is setup, not a bespoke migration launcher. Then exercise the existing shape, native validation, independent ACCEPT and local expected-old-tip CAS path; fix only a concrete blocker encountered there. Retain exact source/runtime/authority, complete native execution and true exit, applicable reference evidence, closed blocking findings, fresh final candidate/evidence-bound ACCEPT, cumulative budgets and crash reconciliation. Unknown writers, missing required execution or lost exit block advancement. No manual engineering by the operator and no remote publication without authority. First-product usefulness closes only with the wanted independently accepted local tip (SC-005), not the first turn, probe, a green suite or a safe HOLD. Record hands-on effort and actual model/validation consumption. Subsequent real maintenance, not another speculative development phase, determines recurring economic value and justifies further controller changes.

No code, test, task status, historical evidence, Constitution adoption marker or migration authorization is changed by this record. The next action is coordinator-owned, targeted evidence collection and an aligned corrective artifact, not a new general Astra review or launch of the old completion patch.

## Standalone profile observation and delivery correction (2026-12-11)

**Observed, not a migration PASS.** Original `forksync-standalone-profile-1c81b7u_.zip`, SHA256 `4611accd5356dca4629c3e07335e88d4f73b5fc107dd70c70907bb43f34c7a81`, contains `report.json` with `OBSERVED_STANDALONE_PROFILE_TURN`. ForkSync `c3e9d1b1ef660dd0038ee727f6825dd14808f6c5`; selected CLI resolved inside the main OpenCode checkout, so an independent byte-identical diagnostic copy was used (SHA256 `4f5b28145fb9ca47b41963726d3fcc8b24297b46867a5632de8d912ba8fa139e`, version `0.0.0-dev-202612111624`). That differs from the prior probe-only binding `3b6dee27...`; the successful diagnostic copy was removed and is not a migration executable. The operator keeps managed service disabled; do not re-enable it. Earlier diagnostic refusals requiring a live Desktop server, using a checkout-local executable, or requiring a connection whose integration ID matched the provider ID were diagnostic-script errors, not evidence of failed native authorization.

The actual existing database was `/Users/do/.local/share/opencode/opencode.db`, with native HOME `/Users/do`, XDG bases `/Users/do/.local/share`, `/Users/do/.cache`, `/Users/do/.local/state`. Use those roots, private instance config/TMPDIR, the existing bounded environment, and the independent `serve --stdio` process. The real selected `opencode-go/muse-ember-1.1-free#max` provider mapped to `integrationID: opencode`, one stored credential, no reported `needs_auth`, no `OPENCODE_API_KEY` in shell or child. `ModelResolver.prepare` resolves the native integration and merges configured settings. Do not count credential entries to authorize inference. The independent scratch build/plan sessions had exact readbacks; one build prompt completed with matching prompt/attempt/request and terminal idle, zero tools; ACCEPT context did not change. Shutdown exit 0, process group absent, no database holders before/after, managed registration/config files unchanged, dedicated checkout/destination unchanged at F0. Neither actual engineering edits, full role tool permissions, ACCEPT inference, supervisor restart continuity on this profile nor final validation/promotion were exercised. Preserve existing guards; test changed paths rather than demand another diagnostic turn. Native shared-state scheduling and recovery make concurrent use a distinct risk: reserve this profile as in revised R3; no background jobs/automations; verify actual holders; never stop a foreign server. No OS containment claim.

**Correction:** replace mandatory isolated checkout profile with explicitly selected existing native profile; retire mandatory scratch PASS and dependent fixtures/manifest field while retaining unresolved-writer interlocks. Preserve existing runtime supervisor, protected authority, independent session/turn evidence, checkpoints, native validation and CAS. No credential adapter or automatic provisioning. Correct FR-003/006/011 and dependent artifacts in place. The first wanted migration denies inherited red; remove its unconditional E/T archive precondition. Retain the existing opt-in red path and its frozen applicable E/T references rather than implement a late-evidence amendment before that need occurs. This narrows the earlier proposed reference-timing correction to the actual first delivery; evidence required by the maintained project's authority or a material acceptance claim is not waived. F0 qualification remains open: native ZIP SHA256 `20eb765f9ac9d40421ba41555dbde5bebe1cc1fefab7147d9ea6275911e9ceef`, exact F0/tree and recipe, three completed test lanes; packages-cli signal exit -15, 44 pending, qualification NOT_ESTABLISHED. Prior partial results stay retained. Use the existing native recipe for the missing qualification; no E run merely to satisfy initialization. The next coherent development slice implements the revised public path and affected behavioral controls; after qualification and explicit executable/config binding, exercise the wanted interval. No migration or source qualification is authorized by this note; SC-004, SC-005 and F04 remain open.

## Native validation onboarding and first-use boundary (2026-12-12)

**Status: measured, not fully qualified.** This record supersedes the *current-status* statements of the preceding December 11 observation, not its historical outcomes. The maintained project owns `docs/fork/validation.md` and `script/n.py`; this coordination record retains the cross-repository evidence, decisions, and failed approaches. Do not infer a change of scope, a nonblocking exception, or migration authority from recording an observation. The source profile is native headless macOS arm64; packaged Desktop F04 is separate. The operator's goal is autonomous maintenance of OpenCode, not general upstream test repair or repeated controller development.

### Controller and native runtime: already exercised boundaries

- Scope correction `c3e9d1b1ef660dd0038ee727f6825dd14808f6c5`, implementation `b89418364d654c88eb5540613ccc275434855155`, and the recovery correction published in `ac949591ec4e129f2b49abcdac397f1371756dfe`. Earlier isolated-profile/auth-copy assumptions were retired in favor of the explicitly selected existing native profile. A registered service file does not mean a running service; provider ID need not equal integration ID. `opencode-go` maps to integration `opencode`. Do not require login, credential export/import, a managed service, or a scratch PASS. The owner keeps the service disabled. The original successful standalone observation above is build inference only, with distinct build/plan session readbacks, not a successful ACCEPT inference or actual engineering turn.
- The initial recovery correction exposed a real bug: a historical stopped generation was required to have no current database holders, even when its valid successor had already opened the same database. Keep historical stop evidence separate from current holder observation. Preserve launch/recovery ownership, foreign-holder refusal, writer reconciliation, and exact final CAS. The actual macOS Python 3.15.2 regression at `b8941836` plus the retained `tested.diff` ran 53 selected, 51 pass, 2 skip, exit 0 (760.593s); source diff identity before and after `32f55aaa3d3791c8dbd8c2783ba14eed80b74b83f609205a87f1413ac0502fb0`. The later published code was independently matched to the tested changes. Skips: opt-in live probe and indistinguishable concurrent writer outside the exclusive-checkout premise. The ZIP is `forksync-final-regression-h7if6ce1.zip`, SHA256 `f66e523820e3b74152ef969cf00a613ae9c6bca43f5161cbcf238ee47a956370`. Do not infer a native product migration or rerun this regression merely for documentation.
- The selected independent executable was subsequently pinned at `~/git/forksync-v02-live-inputs/opencode-4f5b28145fb9ca47`, SHA256 `4f5b28145fb9ca47b41963726d3fcc8b24297b46867a5632de8d912ba8fa139e`, version `0.0.0-dev-202612111624` (operator confirmation); verify it again at actual admission. The old probe-only config and executable `3b6dee27...` do not authorize migration. Keep the existing profile exclusively reserved, private config/TMPDIR and stdin-owned standalone runtime; no foreign process termination or OS sandbox claim. No further probe or controller redesign is justified merely by onboarding documentation.

### Exact source and evidence history

U0 remains `9e65f320a08ceb93528a22d718a4b3504a6a09b5`. The original infrastructure-only experimental commit `fd9d85672251febfe17bd90eb7c36d1c8fb74144`, tree `8fb3b97ddb1bf91a6905aefe49b904ca749a1738`, was reported verified locally by the implementation agent. Historical original recipe SHA256 `b3e170b1fa8b9848f34aa96ea8403dcf9a2058b8b7bcd162fc5ada98f96d7b63`. The historical pre-feature full reference (`opencode-prefork-validation-zozg1322.zip`, SHA256 `b8757b8273f57ddaef9bc141ea009899cf9704497547c5b5ef9aa394d7c86e4a`, as recorded in the existing validation guide) measured 47 directions, 45 green and five failed tests, exit 1. Its original archive was not reopened for this addendum; retain the historical record and do not relabel it.

The published pre-fork point `3982c042b6c6550c8e2a183190f34d6e405cc4a3` adds engineering documents/Spec Kit and validation infrastructure, not upstream product or test edits. It is not the historical two-file commit. Focused correction `b97d03f11ae69aac896f9b08828f8aad08eae01a` was created on dev by the agent before operator review, although full execution was deferred. This was unnecessary for focused checks and disregarded the operator's control over staging/amend/history; a candidate commit had previously been authorized for a different separate-worktree full-run plan. Do not repeat the mistake or disable Git hooks to commit on the operator's behalf. The operator consolidated it into `7bee4849149b161793ecdd4138c80e8e4fc01057` with the identical candidate tree, then reapplied the four functional fork commits. The resulting `6c4dbd312a92ccdc4b9c742ddd3669295bdc5b93` differed from the earlier `73e3cecd761bd48e81a21734f5950cb4ca2c26ee` in only `script/n.py` and `docs/fork/validation.md`, verified against complete Git trees. Test-only repairs `ef7acb66d4eeb3f167d1ec5f53178930ee80c5f1` and `93af6051eaedbfd21e82d66cdc6004f1597d5c21` changed five test files plus the existing guide; production, recipe, lock and blacklist unchanged. The latter is the latest measured F0, **not an automatically accepted baseline**.

| Original receipt | Commit / tree | Commands green / total | Reported test passes / failed results | Raw exit |
| --- | --- | ---: | ---: | ---: |
| Early interrupted F0, `20eb765f...` | `73e3cecd...` / `c6286eeb...` | partial, 44 pending, CLI -15 | not a complete measurement | 1 |
| `opencode-native-profile-kj55upzj.zip` | `73e3cecd761bd48e81a21734f5950cb4ca2c26ee` / `c6286eeb2b02096955002b944bea14ec8f2d5bb0` | 51/56 | 25231 / 19 | 1 |
| `opencode-native-profile-0azt4j_e.zip` | `7bee4849149b161793ecdd4138c80e8e4fc01057` / `f6810f4d1f30a467409d1e34b5db55ebe2d93ef8` | 56/57 | 24505 / 4 | 1 |
| `opencode-native-profile-cvqsiche.zip` | `6c4dbd312a92ccdc4b9c742ddd3669295bdc5b93` / `289c19b7b8351657d38ca8307080464b2678e101` | 54/57 | 25261 / 12 | 1 |
| `opencode-native-profile-_co2mi5h.zip` (original inner ZIP of final bundle) | `93af6051eaedbfd21e82d66cdc6004f1597d5c21` / `0c42148410761f98577cb084fe738f9c248a2b11` | 54/57 | 25269 / 4 | 1 |

All four complete archives: `NATIVE_PROFILE_RESULTS_COLLECTED`, qualification `NOT_ESTABLISHED`, zero pending, 47 baseline exclusions active, none invalidated, zero recorded command cleanup errors, all command log SHA256 values independently matched. Counts are sums of Bun pass/fail and Playwright expected/unexpected (Desktop includes three module-initialization errors in the earlier failure count), not a coverage percentage or a controlled product-only comparison. All 47 selected directions finished. The corrected full profiles used identical Bash 5.3.20, Bun 1.4.4 and Node 26.4.0 executable hashes; upstream and F0 have intentionally different locked dependency/source identities. Preserve the native raw exit; a separate permitted-red assessment must never turn it into exit 0.

Archive SHA256, verified from the actual bytes (all local evidence; keep original names, not fabricated receipts):

- Early incomplete F0: `20eb765f9ac9d40421ba41555dbde5bebe1cc1fefab7147d9ea6275911e9ceef` (retained in `forksync-next-evidence-i8bpkns4.zip`).
- `opencode-native-profile-kj55upzj.zip`: `5f9b38c62e03f80bdc69fdbc63fb1183270955abd0b4f136ae7695fe8efa3e30`.
- `opencode-native-profile-0azt4j_e.zip`: `6255e7a7af79525eb96fe0c0323353b0c548ba85609e74cd6bbe175aa8f09b78`.
- `opencode-native-profile-cvqsiche.zip`: `0dfe7506269e2a38b852ea51cd270ff3838c27212e8d2d3ec6a73691e2ac5e0e`.
- `forksync-f0-final-wbe_3fcg.zip`: `afae66ae6d4e27bd89f797309e18d56a4c4df21684ab5927f917c7ff2a059e5c`; contains local repo state, original `opencode-native-profile-_co2mi5h.zip` SHA256 `0666332a700fbf03374ab5d4a0f46fffaf9460b2ef00ae1d49696aaedf58334c`, and four focused Automation logs (including negative control). Only the original inner ZIP is a native full receipt, not the enclosing bundle.
- `forksync-residual-reference-gtg5taab.zip`: `3b016f1365c657a9c967e13542aed43e92adcaa98de8d102e23f43eb811c1677`; focused evidence only, exact clean `7bee4849` before/after, not a full receipt.

Local evidence retention location: `~/git/forksync-v02-live-inputs/qualification-20261212/`. The accompanying private evidence bundle supplies the available original archives, an exact copy of the final inner native ZIP, and supplied focused logs; historical archive references not available here remain references, not newly created evidence. Do not publish private raw logs, profile data, or local diagnostic files. The operator may retain the archives outside Git. Do not edit the original receipts.

### Causal findings and rejected alternatives

**Infrastructure.** The old `n.py` accepted Node 26.12.0 or 26.4.0 and copied a pinned checkout-local Node only when its cache existed. The dedicated checkout lacked that cache; receipt recorded Node 26.12.0 and no `pinned_node_sha256`. Four mandatory TLS C2/C3 tests failed at the version guard before proving the assertions. This was a latent portability defect, not a newly established product regression. Corrected recipe SHA256 `e574a832c3c976dca23b32895e6a7fef0cf4a6bde67819cd34702c625036cdb2`: exact v26.4.0 via verified `NODE_BIN`, durable external cache, or version-checked PATH; incompatible explicit override refuses before expensive execution. The full recipe records selected path/version/hash; no global install or SEA build just to acquire Node. The locked Electron package (44.9.1) was trusted but the cache install left no `dist/`/`path.txt`, reproducing three import-time errors. Do not infer that all blocked postinstalls were Electron or that unit tests require windows. Conditionally run the locked package's own `install.js` once before tests using selected Node, then verify binary presence; no window launch, fake Electron, blanket lifecycle trust or extra exclusion. These corrections passed both full profiles: final CLI 632 pass, 9 skip, 0 fail (including the four mandatory formerly blocked tests), Desktop 616 pass, 6 skip, 0 fail. Existing noninteractive scope and blacklist retained. No further `n.py` work justified by these defects.

**Test corrections, all without production edits.** The project guide records exact causal details, original focused outcomes and accepted changes. Key mechanisms to preserve:

- `machine-path.test.ts`: an unchanged upstream default-allow test used real permission service and never answered the restored `external_directory * ask` (K-PERM-01); first remote read parked. Do not restore wildcard allow or fake the permission service. Revised witness denies an actual write (`DeclinedError`, unchanged bytes, zero remaining requests), grants the actual scoped `gpu:/work/*` request via `always`, and performs read/write/shell with exact content/output and exactly two asks. Remote qualified resource and native permission ordering matter.
- `session-runner-recorded.test.ts`: diagnostic traces reached dispatch and generation claim, then the graph's platform executor used the refusing fetch rather than the recorded cassette. Its retry slept on TestClock; longer timeout would not fix routing. Replace both graph `llmClient` and `requestExecutor` bindings with the existing recorded fixture, retaining real sender/generation claim, cassette at final fetch, exact event sequence and single attempt span/token/ancestry assertions. No provider credentials or rerecording. Original diagnostic and final logs retained.
- `automation.test.ts`: extra fiber hops made fixed yields insufficient, and the timeout clock could move before plugin activation entered. Latch synchronizes activation. **Rejected correction:** `advance()` in `test/lib/clock.ts` repeatedly increases virtual time 500ms until a condition becomes true (15s *real* bound); this can allow a run late by arbitrarily many virtual seconds. Identical final assertions did not preserve timing. `93af6051` instead uses existing `trackSleeps`, bounded real macrotask observation `untilReal`, no virtual advancement after the exact deadline, explicit virtual clock equality and original pending-ID/runCount/outcome checks. The negative-control log records both targeted tests failing (exit 1) at frozen deadlines; the agent reports temporarily adding 5s to each scheduler wait, then reverting. The exact temporary mutated source is not in the bundle; production `automation.ts` is unchanged in published diff. Retained post-revert file logs: 52/52 twice, 156/156 under three repeats; final whole Core suite 8341 pass, 34 skip, zero fail. The full result closes the repeated Core failures. Keep frozen deadlines, not a general retry helper or arbitrary sleep/timeout increases.
- `new-session.spec.ts`: upstream assumed one Tab from primary model to Send; fallback chip legitimately adds a stop. Assert the new actual keyboard sequence, then the same Send focus and color/token assertions, not direct `.focus()` or removal of a control. Both previously failing cases pass in final full profile.
- `component-tests/composer.spec.ts`: initial failures were mobile drawer overlay intercepting attachment click, or Escape while opening not closing the picker. Added transition and focus observations before Escape, overlay absence before click; original geometry, scrolling, focus and menu assertions preserved. Focused 52/52 passed, ltr pair repeats 6/6, but an interim RTL queue run was 5/6, and the final full profile still fails one LTR queue case. Do not label the correction complete merely from focused green. See residual finding below. Existing two early dismissal guards still execute successfully; they do not establish real keyboard Escape after focus admission. Never force-click, globally disable animation, remove overlay, drop focus assertions or call a known bad product behavior a fixture-only issue without evidence.

**Other historical failures and evidence mistakes.** Earlier full pre-fork had multiline paste at 390 RTL and 1280 LTR, the same clipboard assertion; they also failed focused before the fork, but did not fail either corrected F0 run. Earlier historical slash-after-worktree and plugin-manager ordinary keys failures each had passing focused observations; neither is an approved exception. Old F0 steer-after-event-reconnect failed, later full runs passed without a correction. Corrected F0 command-palette recent ordering failed (fresh and busy sessions reversed after `/api/session` refresh); one focused whole-file run also failed, isolated 10/10 passed, latest full F0 passed. Core order/merge/test blobs unchanged but surrounding code changed: a store-refresh recency race is only a hypothesis. Do not declare it fixed or waive it automatically if it recurs. The separate Settings search focus failure in both focused whole-file runs (20/22 and 21/22) was omitted from the initial summary; it is already an exact scoped exclusion in `BASELINE_EXCLUSIONS`, so focused passthrough intentionally executes it while the full profile does not. No new blacklist entry is needed. Earlier shell commands with trailing `echo`/`tail` could mask outer exit even when inner logs record failure; preserve true exits, not final shell-command success. A wrong-cwd direct CLI-RS Bun test was harness misuse, not product evidence. `typecheck:e2e` remains a separately reported red historical diagnostic baseline, not a new green claim or a reason to waive a newly required type check.

### Final residual dispositions (no blanket waiver)

Latest F0 has four failed tests in three lanes: CLI-RS deep 12/13, App Components 403/404, App E2E 812/814; all other selected commands green. The final focused comparison was deliberately bounded: frozen install exit 0; upstream queue LTR toolbar 6 repeats / 2 workers / zero retries, 6 pass exit 0; upstream deep plugin fault-recovery exact title 2 repetitions, 1 pass / 1 fail, exit 1. Do not repeat either to search for a preferred outcome.

| Exact observation | What evidence establishes | Disposition / reopening boundary |
| --- | --- | --- |
| `[chromium-touch-scroll] e2e/regression/mobile-timeline-scroll.spec.ts` iPhone 13 `reaches the start without a gap or release jump after earlier output shrinks`, line 235, nonempty reversed painted-prompt issues | Same assertion before fork and across all three complete F0 measurements; same test blob `781ca4c612dc14cf852a2ad0208f80427502eb48`. | Established preexisting observation, not an automatic waiver of Contract §46 touch behavior. No upstream repair in onboarding. Reconsider if timeline/scroll/fixture/dependency/gesture premise changes or a different assertion fails. |
| Same project/file, `returns Home after streaming replaces the touch target (touchEnd)`, line 777, `Reading 20.` viewport ratio 0 | Same observation before fork and on F0, including older historical reference. | Same limited disposition; do not equate matching title with matched behavior or waive mandatory fork witnesses. |
| `packages/cli-rs/parity/machines/plugins.test.tsx`, `the plugin manager's keys recover from a dropped, repeated or swapped action`, check line 557 | F0 trace `open toggle escape toggle: closedOff + toggle: expected -/?/off, got -/?/on`; pre-fork focused failed trace `open internal internal escape open toggle escape toggle: closedOff + toggle: expected -/?/off, got -/?/on`. Same test blob `90cf47c2dda68f07f2e13e0d3f37699dd19473e7` and decisive wrong transition, different full prefix. Earlier complete profiles passed the fault scenario; historical ordinary keys failure was not by itself sufficient evidence. | Actual upstream reproduction establishes intermittence and that the wrong transition is not unique to the fork, not identical root cause or arbitrary parity waiver. Candidate attribution must compare exact transition, relevant fixtures/runtime and mandatory behavior; other transitions, lost work or changed scope reopen. |
| `[components] packages/app/component-tests/composer.spec.ts`, `scrolls overflowing controls beside fixed queue actions in ltr`, line 566 | Final F0 Escape followed by failed `toBeFocused`, `aria-expanded="true"`, not merely slow overlay removal. The previous focus/transition correction passed many focused cases, but did not eliminate the observed failure. `ComposerEditorSelect` function is unchanged from pre-fork; test geometry/control row changed (fallback controls). Pre-fork targeted 6/6 PASS, not a reproduction of F0 failure. | **Unresolved F0 finding**. Do not claim inherited upstream or approve a nonblocking exception from six passes. Contract §46 requires usable focus/control behavior. Narrow next investigation to actual Escape dispatch/focus/drawer state and exact relevant witness; no full battery merely to see if it passes. A documented explicit scope decision must preserve mandatory behavior; no silent waiver. |

### Stop rules and remaining admission decisions

The main coordination failure was starting full qualification on F0 before establishing the corrected upstream premise and accepting partial/focused evidence as if it closed the full profile. The useful paired comparison was `7bee4849` / `6c4dbd31`, not a comparison to the old Node/Electron run. The last full F0 at `93af6051` proves the test repairs in whole context and leaves a specific residual issue. A one-hour unattended native run is acceptable when it supplies a genuinely missing full receipt; human cycles repairing unrelated failures and repeatedly launching full suites to seek green are not. Focused work need not be committed; the operator decides history. Preserve exact source and true exits. Do not repeat the pre-fork profile, the unchanged final F0, controller regression, runtime probe, or residual comparison just to manufacture success.

The current controller at `ac949591` still requires a complete exact F0 receipt in `directed/config.py:freeze`; `extract_archive` binds commit/tree/recipe and checks completion/cleanup. Its opt-in inherited-red path additionally requires complete E or applicable T receipt at init, even when actual F0 evidence is sufficient for a particular unaffected inherited failure. `applicable_references()` already includes F0; final acceptance still needs explicit independent assessment and exact evidence. This is a concrete remaining policy mismatch with the intended use of accumulated evidence, not a reason to order another full endpoint run automatically. Reconsider the blanket E/T prerequisite against the actual failure and endpoint delta; preserve evidence required for a material endpoint behavior/attribution claim and all missing-execution/writer/finality gates. The current FR-011, quickstart, config and tests must change together if this requirement is retired. No amendment or policy change is authorized by this documentation. No new test parser, broad exception DSL, retry layer, late-evidence machinery or generic framework inventory is needed solely to document these observations.

The operator still must approve the applicable F0 disposition and validation scope, including any permitted inherited nonzero result. A known upstream failure is not intrinsically safe. The unresolved drawer result is the remaining concrete qualification finding; the exact full F0 receipt is retained and should not be relabelled to a later documentation-only commit. Keep the current measured OpenCode HEAD intact while recording this history in ForkSync. A deferred project-guide addendum may be incorporated at the next appropriate source/authority revision; under current exact-identity rules a documentation-only commit would also change the F0 identity, so do not trigger another full profile merely to attach this record. No change to OpenCode source or validation authority is implied by this note.

Wanted interval unchanged: E `edc7fad96b83c9a7ec1c0f44fee10b0dafea2602`, T `c617e0993708983edb469fef5508c0d023507d25`. Last state bundle confirms main OpenCode `dev` at `93af6051`, ForkSync `main` at `ac949591`, dedicated `~/git/forksync-opencode` HEAD and `forksync/maintenance` still at old `73e3cecd`. Check exact refs and existing controller state before any operator-authorized baseline update. Do not move refs here. Bind the real directed config to the approved baseline, exact original native receipt, pinned executable/profile, public tool settings and selected policy; retain separate IMPLEMENT and ACCEPT contexts, complete actual candidate validation and destination CAS. SC-004/005 and F04 remain open. Constitution 1.1.0 remains pending operator adoption; no ratification by this record.

## First live batch — terminal turn, native child and indirect Git config mutation (2026-12-12)

Batch `b-1dafc8474bb348139c09a155547684ef`, pending prompt `649a66e86ed24e1f8203998762789777`, checkpoint `f3a8fe8ad94d01b97b8557a0d5f9133257b8cb25`. Original recovery archive SHA256 `5095f8f5988770a554cb0f178099ac4221097108a9bf3016c1e9d9d4e31d80e8`. Real build/Muse Ember max prompt reached succeeded idle with zero active sessions, inbox items or approvals, 74 tool events, one turn, 762.642 active seconds, zero final validation runs; five uncheckpointed files, destination unchanged. The single child was detached `opencode-pty` PID 75365, parent server 75263, same observed service lock and socket before/after. The old no-child gate falsely blocked the legitimate native service. Source: OpenCode `packages/core/src/persistent-pty/daemon.ts`, `packages/process-daemon/src/{protocol,client,service}.rs`; native CLI `list` covers PTY only, not shell pipes. Verify both modes; never kill unknown or active jobs. The raw direct `bun install --frozen-lockfile` (not the approved recipe passthrough) ran `prepare: husky`, installing `core.hooksPath=.husky/_`. The prospective removal digest exactly matched the recorded Git config digest `61fc7955b92434d078c004c3d43ce2bad95608f221d5f4e006df0378bcdca283`; refs unchanged. Restore only that exact attributable key under writer and repository checks; do not broaden Git admission. The terminal JSON also lists prose in `findings_addressed` with no open IDs and puts controller/F04 stages in `remaining_obligations`. Retain the original report and use the existing incomplete-result checkpoint/recovery path, not a fabricated valid result. Clarify the generated invocation footer for future turns (frozen instruction body unchanged). Agent reports component 8/8 and AI promise 32/32 focused; drawer causal claim remains subject to independent review (instrumented output itself did not consistently reproduce the lost Escape). No final acceptance, native repair PASS or SC-005 is claimed by this record.

## First live batch — candidate validation and independent review (2026-12-13)

Batch `b-1dafc8474bb348139c09a155547684ef`. The first live
IMPLEMENT delta survived the native writer and Git configuration HOLDs.
The retained checkpoint `82c6a8b53e81efa9d09ab0bf0a4cfde485feaf09`
was reused by a second IMPLEMENT turn that corrected the terminal
envelope without new product edits.

The native writer correction at `7b396937` passed four focused macOS
controls. The subsequent checkpoint interruption exposed unnecessary
enumeration of ignored dependencies in every workspace observation.
Move that enumeration to its actual rollback consumer, preserving
fresh ignored-collision detection before destructive restoration.
Both affected macOS controls passed in 5.386 seconds.

Evidence: `forksync-checkpoint-result-t8vyq_wz.zip`, SHA256
`7325f81e02c240008b9bf7d61e9c7fc6b8c503cc7beea426ffb0854e55e5b9c1`.

The controller shaped candidate
`71261cda96109604217db71c8840d05eeecbf45d`,
tree `e0b31d63e868745faeb64cc8a559d9793c2094de`,
with exact parent E `edc7fad96b83c9a7ec1c0f44fee10b0dafea2602`.
The complete native profile executed 57 commands in 2425.697 seconds,
raw exit 1, no execution gaps, writers reconciled, workspace preserved.
Receipt `2b2118640b7b4224b0ef087b0d743774`,
archive SHA256
`1c6472e0059951be0d023678247cb7e1595d33831c9b59c498941ce60f4ba5bd`.
The approved recipe and 47 baseline exclusions were unchanged.

The actual independent ACCEPT found a cross-file fork/upstream
interaction missed by the mechanical merge: NextSessionTimeline
omits scriptDiffs while the upstream projection default changed
from true to false. The mandatory full_codemode component test
failed both in the complete run and in focused verification.
This is concrete evidence of the value of semantic independent
review, not yet a completed correction loop.

The full app-components lane passed 404/404 including the mandatory
drawer title; CLI-RS plugin-manager lane passed. The drawer causal
witness still requires adjudication. Two historical iPhone scroll
failures require applicable evidence; palette and tabs passed focused
checks but failed in the complete profile. The stability timeout
remains unresolved; the attempted focused stability rerun lacked
the required harness. Do not convert these observations into
additional inherited-red waivers.

ACCEPT v2 correctly rejected its shortened scope echo despite the
correct candidate and a substantive blocking finding. The duplicated
3555-character scope transcription was an unsuitable requirement:
the controller already owns the exact scope, frozen authority,
invocation and evidence manifest. Retire this echo in v3, preserving
all candidate, purpose, independence, evidence and promotion gates.
Retain the rejected v2 report unchanged. The operation-results
contract records this decision and compatibility boundary.

The operator's subsequent terminal transcript confirms all four
affected ACCEPT controls passed natively on macOS in 71.807 seconds,
including stale candidate/narrowed dispatch rejection, retained v2
schema identity and reuse of validation after envelope rejection.
The existing batch was resumed; its resulting outcome is not yet
established by this record.

At the preceding HOLD: three model turns, one complete validation,
8083.739 recorded active seconds. This counter includes time associated
with unresolved effects and HOLD and is not pure model inference time.
Destination remained at measured F0 `93af6051`.
Do not rerun sufficient evidence on an unchanged candidate.

Product assessment: actual native engineering, validation and
substantive independent review have now been exercised. SC-004 has
material live evidence; final inherited-red adjudication remains
open. SC-005 is not established: correction handoff, independent final
acceptance and promotion remain to be demonstrated, and this first
attempt required bespoke operator recovery and controller repairs.
Record those costs rather than treating them as ordinary product
operation. F04 remains separate and open.

Complete the current batch before a consolidated Astra review unless
a new material systemic blocker prevents continuation. Review the
accumulated changes and negative guarantees, actual operator burden
and remaining removable mechanisms, not speculative architecture.
A subsequent routine maintenance interval must demonstrate whether
the product removes the manual work that motivated it.


## First real batch: interrupted correction loop and measured economics — 2026-12-13

### Recorded state, not an acceptance claim

Batch `b-1dafc8474bb348139c09a155547684ef`; U0 `9e65f320a08ceb93528a22d718a4b3504a6a09b5`; measured F0 `93af6051eaedbfd21e82d66cdc6004f1597d5c21`; E `edc7fad96b83c9a7ec1c0f44fee10b0dafea2602`; T `c617e0993708983edb469fef5508c0d023507d25`. The controlled `directed interrupt` targeted the verified active owner of pending IMPLEMENT effect `375e3503d25242cf87b3712a634a86b4`. The final observed CLI exit was 3, status HOLD, `DIRECTED_TURN_INCOMPLETE`, next operation IMPLEMENT, no pending effect and no controller owner. The dedicated checkout is clean on checkpoint `f1379ae5f2e0408f5560fdc3f6a8e4b80d1c3661` (tree `222cdf000b4bca18613e167007bf5269b0089fa9`), child of last fully measured candidate `0938047a7d7bf42d5ce399d978b08b5e01efd63b`. The new checkpoint is not a validated candidate; partial interrupted work was preserved. Destination still equals F0. Five findings are not closed (four addressed, one open); two additional missing-evidence observations in the latest ACCEPT report are not discharged. SC-005 and F04 remain open. No promotion, manual journal rewrite, new init or budget extension is authorized by this record.

ForkSync HEAD observed in both final bundles: `7c01b8897de3f5aa5519b024b85d79d32a428f67`, tree `09640411d953e56d1d89f28a315eed39b67cef3e`. The actual working tree also has the ACCEPT v3 correction (controller/results, fixture/promotion tests, contract) and a modified coordination document; HEAD alone does not identify all executed source. The four native acceptance-envelope controls passed in 71.807s, exit 0. Preserve these exact results; do not repeat them solely because documentation or history changes.

### Actual validation cost and progress

Durations below are journal validation-effect elapsed times, not model latency or operator effort. All three ran different candidate identities. First and third archives were inspected directly: each has 57 commands, raw exit 1, empty pending list, no cleanup errors in commands, and every command log SHA256 verified. The second full run's complete/cleanup result and title dispositions are recorded in retained ACCEPT and journal; the original middle native ZIP is not included in the two latest uploaded bundles and has not been independently rehashed in this review.

| Run | Candidate | Validation effect | Elapsed | Evidence and disposition |
|---|---|---|---:|---|
| 1 | `71261cda96109604217db71c8840d05eeecbf45d` | `2b2118640b7b4224b0ef087b0d743774` | 2425.962 s | 54/57 commands green. Drawer component lane 404/404; deterministic codemode failure; app-e2e and app-stability red. Native archive SHA256 `1c6472e0059951be0d023678247cb7e1595d33831c9b59c498941ce60f4ba5bd`. |
| 2 | `1e28cc5509d70bc179f27427a748a6c43b022e80` | `666196e817264558b77d12884b54769a` | 2648.602 s | Restored scriptDiffs; removed drawer listener; changed witness. ACCEPT reported 57 commands, exit 1, no pending/cleanup. Codemode and earlier palette/tabs/stability titles green; drawer steer/ltr fails, unexplained server timeouts. Controller validation evidence JSON SHA256 `1decb2d17f430f32a66d8273a752f2aa182bfca85b897f83b2b729664473ce2b`. |
| 3 | `0938047a7d7bf42d5ce399d978b08b5e01efd63b` | `81b88e20dbfb47b7a8636ad2745d7b56` | 2597.806 s | 53/57 commands green. Listener restored with expanded selector, still fails two RTL toolbar titles. Codemode, server and stability green. Native archive SHA256 `c66363b24c22f60b56c8df768bcf33234343e38e7514da2bb3f8efb7e8bc9264`. |

Total validation-effect elapsed: 7672.370 s (2 h 7 min 52 s), of which 5246.408 s (87 min 26 s) occurred after the ACCEPT-envelope correction. Replacement ACCEPT took 35.135 s (three tool events) and reused the previous investigation. Ten of twelve model turns and three of six full validation runs are consumed; the final controller `active_seconds` counter is 14456.082 s, but includes earlier unresolved-effect/HOLD time and must not be reported as pure inference or human labor. Human hands-on time, financial cost and recurring unattended economic value are not measured. No guarantee of a one-pass routine migration follows from the successful recovery or synthetic tests.

The latest profile's measured command durations: CLI-RS machines deep 655.9 s; app-e2e 517.7 s; packages-cli 245.1 s; packages-core 208.9 s; app-components 186.9 s; packages-server 180.2 s; packages-tui 173.5 s. The directly relevant entire app-components lane took about 3.1 minutes; the full profile took about 43.3 minutes. This is a real opportunity to separate engineering iteration from final acceptance, not permission to omit mandatory tests from final acceptance. The native recipe, rather than the controller or model latency, dominates these two correction rounds. The profile may take a similar duration in later normal work under the unchanged recipe. Exact time savings from alternatives are not yet measured.

### Findings and causal limits

- Codemode defect found by independent ACCEPT: fork story helper `packages/session-ui/src/timeline-next/stories/session-timeline.tsx` omitted `scriptDiffs` when upstream changed its default from true to false. The wiring was restored with fork telemetry retained; both subsequent complete profiles pass session-ui-components. This is genuine migration progress, not merely envelope repair.
- The mandatory drawer failure remains. First candidate had one full component-lane PASS but did not isolate its listener's effect. A synthetic focusin-dispatched Escape witness passed with and without the listener. Removing the listener led to real-keyboard steer/ltr failure despite isolated 3/3 success. Restoring the listener led to focused 18/18 PASS but the third full component lane still failed none/rtl and queue/rtl with `aria-expanded=true` and inactive trigger after one real Escape. Neither restoration nor removal is established as a robust solution. The exact scope requires a decisive witness, real keyboard behavior, focus, overlay cleanup, early-dismiss guards and no inherited-red waiver for this finding.
- The interrupted turn `5568ae2a0f644e9397675bc255b91b40` rejected its own Solid `on()` deferral hypothesis. Its retained partial report claims instrumentation observed listener registration without closure and a later document listener seeing `defaultPrevented=true`; it proposes document capture and dropping the defaultPrevented gate. These observations narrow investigation but do not establish the responsible handler, correct event ordering, negative control or full-lane PASS. Inspect checkpoint delta `0938047a..f1379ae5`, actual focused evidence JSON SHA256 `0e9ec502c60a9b6e57e597d862cc488467eb996ed8f6710d78a100c0a0a6ebee`, and the actual owning code before adopting the partial change. No production correctness claim from the interrupted report.
- Latest raw red: Core `Project.resolve > reuses git discovery until git metadata changes` (6 spawns vs 3), CLI-RS `the plugin manager's keys follow the shared fixture`, two composer RTL titles, session-queue `a steer stops projecting its selection after an event stream reconnect`, and two previously observed iPhone-13 mobile scroll titles. Distinguish the latest CLI-RS title/path from the exact earlier permitted title; the reviewer described a matching terminal mismatch family, which is not automatic authorization. Palette/tabs/stability and server passed in run 3, but rotating unexplained failures remain a material issue. Unchanged relevant blobs or isolated green repeats do not establish causal inheritance. The latest two unattributed core/queue observations remain missing evidence; no new waiver is approved.

### Incident ledger and accountability

Earlier onboarding and real-run blockers remain in the existing tasks, research, operation-results contract and coordination history. Do not lose the original failed evidence: native profile selection/ownership and detached PTY (idle child was incorrectly classified as active writer); pinned Node/Electron prerequisites; F0 residual red and explicit repair admission; documentation patch context and test fixture overwriting retained F0 (coordinator errors); missing F0 Git objects (rev-parse did not prove existence); foreign DB holder correctly refused; raw installer changed Husky Git config (exact digest restored); malformed IMPLEMENT result; redundant ignored dependency enumeration during checkpoint (SIGINT, not proof of all latency); redundant ACCEPT scope echo (new v3 removes it while retaining frozen dispatch authority); hidden progress from capture_output; repeated full runs on inadequately verified drawer hypotheses. Keep each failure associated with the evidence, not a generic claim that all were product defects or all are solved. Current recovery demonstrates safe preservation under controlled interruption, but manual interventions and unresolved validation still fail the successful autonomous migration criterion.

### Decision pending focused independent review (not a new requirement yet)

Do not repeat full F0/E/T or candidate validation on unchanged source, raise budgets, reinitialize, or edit the journal. Before any next full candidate run, require a credible, bounded engineering result on the actual drawer path and a valid full affected component lane; investigate the remaining red dispositions using the existing native entrypoints and prerequisites. This is a proposed operating correction, not a new machine inventory or mandatory generalized dependency graph. The one full final profile on a genuinely ready candidate remains required. Additional complete profiles may be justified by new defects or changed premises, but automatic readiness plus an isolated PASS was empirically inadequate. Evaluate the smallest correction to instructions/feedback/entrypoints or controller boundaries first; do not launch a redesign or remove independent acceptance. Use Astra XHigh now for a narrowly scoped product/economic review of observed results and the minimal next step. Separate one-time onboarding costs from recurring migration costs; measure actual operator interventions, validated result, validation runs and wall time on a later wanted ordinary migration. No recurring-performance guarantee is supported today.

### Evidence identities

Original archives (retain, do not regenerate or relabel):

- `forksync-checkpoint-result-t8vyq_wz.zip`: SHA256 `7325f81e02c240008b9bf7d61e9c7fc6b8c503cc7beea426ffb0854e55e5b9c1` (first full candidate).
- `forksync-live-progress-_8502946.zip`: SHA256 `b3093ea60211cc1a18e7f8f51337d55537319346dd27fcf6c4aceabd0d997d7d` (live two-sample journal and validation timings).
- `forksync-accept-a6zn_n_6.zip`: SHA256 `4dbde3c5f53fdb393aded7c462f85d3cb1bf8fe9d837ad5ff86327fefac3812d` (native correction tests, controlled HOLD, nested batch evidence).
- `forksync-first-real-batch-prz76ehy.zip`: SHA256 `3ef1a9ce89cbb027b30acb925fbabcead6591b3809a3c3baab728095959bc52e` (same final batch state, turns/reports, latest native profile and candidate delta).

The final two bundles agree on checkpoint, candidate, findings, consumption, final receipt hash and clean maintenance checkout. The controller's public status also records no active owner and no pending effect. This is evidence of a safely halted experiment, not a PASS. The original local middle receipt and interrupted focused diagnostic should be available via retained controller evidence; verify their exact bytes when they become material to the next decision. No additional test execution is needed to establish this incident record.

## Astra XHigh technical feasibility review and stopping decision — 2026-12-13

Review source: `astra-technical-feasibility-review-20261213.md`, exact operator-supplied text SHA256 `05cd994168fd8a01ed225c60744ca9a6745bead4b8836b71a7c62b946d52f61b`. Reviewed controller `ba371e8cb7ae962ac32ebe73320d537da97684a4`. The reviewer reports read-only inspection of the local checkpoint, actual installed Corvu/Kobalte/Solid distributions, native receipt, retained session export and failed Playwright recordings. The coordinator rechecked the final batch summary and latest native archive (`c66363b24c22f60b56c8df768bcf33234343e38e7514da2bb3f8efb7e8bc9264`) and published controller source; the local video frames and private diagnostic export were not independently inspected by the coordinator. No new tests or accepted candidate result follow from this review.

- Drawer: the interrupted capture-phase change at `f1379ae5f2e0408f5560fdc3f6a8e4b80d1c3661` is not a defensible ready solution. Astra's stronger hypothesis is a competing fork fallback tooltip, active on mobile unlike the primary model and variant controls. Both reviewed failing recordings show the Fallback tooltip appearing/fading as the drawer opens. Kobalte DismissableLayer can consume Escape during its presence lifecycle, separately from Corvu. The diagnostic observed two document-bubble callbacks with defaultPrevented false then true; it did not establish the actual first preventing caller. Corvu dialog dismissal is enabled by open/content presence, not by completion of its opening snap point. Reject further indiscriminate capture/ignore-defaultPrevented work: it risks stealing nested Escape ownership and duplicating dismissal. A proposed minimal experiment is mobile-inactive fallback Tooltip using the existing mobile accessor, preserving desktop tooltip, accessibility, geometry and four-control behavior; adopt only with a trusted real-keyboard before/after witness that establishes the preventing owner and a distinguishing negative control. Preserve the fork's Corvu early-opening/closing transition patch and nested-dismissal/focus guards. Do not label the hypothesis proven or remove the listener until the causal comparison supports endpoint-native handling.
- Affected-lane procedure: the verified latest app-components run collected 406 cases, excluded one applicable exact browser-pane keyboard title, observed all 405 selected, 403 expected, two unexpected, zero skipped/flaky, exit 1, no cleanup errors, 186.926 s. The interrupted diagnostic omitted the exclusion, CI and JSON reporter and cannot substitute for that lane. Existing frozen n.py passthrough is sufficient for a materially comparable engineering check if dependencies/browser are prepared through the recipe, child CI=1 and report destination are passed using inner /usr/bin/env (remove PLAYWRIGHT_BUILD for components), workers=2/retries=0, and exact active exclusion is checked against current working content and premises. Retain real exits, native inventory/report, current delta and writer cleanup. Full mode differs in disposable checkout, preceding workload, exclusions, process-group supervision and receipt; do not call focused evidence the full final receipt. See review section 3 for exact commands and limitations.
- Latest CLI-RS observation is outside the frozen narrow waiver: approved title is recovery from dropped/repeated/swapped action, `open toggle escape toggle`, `closedOff + toggle`, expected `-/?/off`, got `-/?/on`; latest shared-fixture title, `open toggle escape open`, `closedOff + open`, expected `list/show/off`, got `list/show/on`. Coordinator confirmed latter in latest native log. Core discovery spawn count (6 vs 3) and session-queue reconnect missing Agent-changed notice also remain unresolved and not inherited by assertion. Both iPhone-13 observations remain conditionally assessable only on exact applicable evidence and preserved mandatory behavior; no additional broad reference run or waiver is approved.
- Continuation: the existing role-specific `--replace-model` records an amendment and starts a fresh role session, preserving prior reports/findings and frozen inputs. `wait_seconds=1800` limits the entire engineering turn, including verification. Ten of twelve model turns consumed; one IMPLEMENT and one ACCEPT remain, not a correction round. Relevant new advisory is not an existing invocation field. Prior focused command summaries retain surrounding shell exit, not necessarily the failed child exit or source identity at execution; the interrupted diagnostic finished cleanup/status with exit 0 while reporting lane exit 1. Astra recommends exposing existing relevant retained tool outputs with provenance only if this becomes a repeated material obstacle; no generic parser or automatic routing.
- Coordinator source check: `directed/cli.py:12–23` exposes probe/init/run/resume/status/interrupt only. `_config_for_init()` in `directed/controller.py:37–46` refuses a subsequent init unless latest batch is accepted/done. Thus parking this HOLD does not by itself enable the next ordinary batch in this checkout. A genuine operator-authorized decision to retire an unaccepted batch would require a safe terminal lifecycle path (preserve history and exact checkpoint, unchanged destination/accepted pair, reconcile pending effects and writers, no fake acceptance or state deletion). This is a verified limitation, not approval to implement a new subsystem; decide whether retirement is wanted first.

Decision recommendation (not operator authorization): stop further automatic spending on this first attempt now. It already demonstrated substantial recovery and semantic-review usefulness but not SC-005; successful assisted rescue would not retrospectively establish unattended recurring economics. Keep current HOLD, all ten turns, three full receipts, findings and preserved checkpoint. Do not immediately run another model, broaden waiver, increase budgets, reset state, or run another full profile. If the operator values completion of this particular endpoint independently of the experiment, consider a separately authorized, bounded maintenance attempt using the now available causal evidence rather than rediscovery; disclose its human/advisory cost and distinguish it from autonomous qualification. Retain V0.2 pending a subsequent ordinary wanted maintenance assessment under a legitimately established starting pair. The current measured-red F0 is not a clean accepted baseline. F04 remains separate and open.

## Operator clarification: product discovery precedes optimization — 2026-12-13

The operator explicitly rejects treating experimental model-turn counts, validation-run counts and arbitrary engineering-duration limits as hard product stopping criteria during the current quality-discovery phase. Record actual consumption, but do not optimize it by preventing necessary productive work. Comparative optimization becomes meaningful once the compared strategies reliably deliver acceptable quality.

This clarification supersedes the coordinator's earlier recommendations based on two remaining turns, three remaining validation allowances and a single 30-minute engineering turn. Those numbers remain historical facts about the implemented configuration, not valid reasons to abandon engineering or conclude that the product cannot succeed.

At published revision f15d22ca5cd339a23b304098a0953090c993de51, project_inputs.Limits defaults wait_seconds to 1800; directed/controller.py persists an absolute prompt deadline and enforces required positive model-turn and validation-run caps; directed/native.py stops ordinary turn observation at expiry and may return DIRECTED_TURN_UNRESOLVED. These are real implementation constraints, not established provider limitations. No observed failure in the first batch has been attributed conclusively to expiry of that deadline.

Correct the inappropriate mandatory engineering bounds rather than merely raising their values. Preserve distinct necessary request, startup, shutdown, writer-reconciliation and evidence-integrity guarantees. Preserve consumption accounting. Review FR-016, configuration contracts, implementation and dependent behavioral controls together before further product qualification. This record does not silently amend the retained batch authority or claim that the correction has been implemented.

The purpose of the first real batch is to discover and evaluate product deficiencies, not rescue that particular batch. Do not make completion, abandonment or its remaining experimental budget the product objective. Ask the operator which observed operational costs and limitations are acceptable before selecting further development. Material questions include unattended validation duration, repeated expensive validation, engineering readiness, progress visibility, difficult-repair continuation, evidence handoff and safe retirement of unsuccessful attempts.

The first experiment has not established SC-005. It has established useful recovery and semantic-review behavior and exposed concrete deficiencies. Neither declare V0.2 successful nor abandon it merely because the first experiment remains HOLD. Decide necessary corrections against the original product goal. Do not authorize another run or new subsystem from this record alone.

## First-use architecture reconciliation — 2026-12-13

Reviewed published `main` `2c9de82cf48d8de97752c1b8fb7fdc89e144c8a3`, tree `652ffc1bd69a49e50464647fabed7054812800f9`. The 18 commits on Zurich calendar days 11–13 December (first `15fcbd6d`, last `2c9de82c`) show validation-protocol growth then deletion, native-profile and writer/recovery fixes, measured-F0 admission, real first-use findings, and documentation of economic limits. Preserve the historical commits and exact test/source evidence; this is an additive architecture amendment, not rewriting their recorded outcomes. Constitution 1.1.0 formal ratification remains pending. Its product/proportionate-engineering principles already address the failure pattern; no new governance layer is needed.

**Evidence and review correction.** Original third Astra XHigh review `astra-validation-granularity-review-20261213.md`, exact supplied text SHA256 `7291cff19a6b4ebb38d0eeeb430bd5f698f21196529a1b3ef2329b2781737e49` (retained with local first-use evidence). First memo treated remaining turns as an economic stopping premise; technical follow-up independently identified the plausible fallback-tooltip Escape owner and incomplete affected-lane/handoff evidence; third review withdrew the artificial limits premise and identified direct-to-target and recipe drift. Same controller architecture, no intervening accepted migration. This shows sensitivity to coordinator framing and insufficient challenge of already-governing premises, not proof of a general model limitation. Preserve useful source-grounded findings and explicitly reject the unjustified stopping rationale. Coordinator remains accountable for checking the product objective and governing documents before each assignment and review.

**Verified mismatch.** Original design §13 already required quality-first measurement without artificial comparison cutoffs; operator reiterated that these limits are not hard delivery criteria and confirmed full validation is acceptable predominantly at the end of a substantial wanted update (potentially 1,000 commits). Current required turn/run caps, default 1800-second whole-turn wait and source-edit-only continuation are implementation/design discrepancies. No observed first-batch failure is conclusively caused by the 30-minute expiry. Measure actual costs, keep necessary mechanical request/reconciliation safety, and compare economics after acceptable quality; no universal retry count or unlimited unsuccessful repetition.

The selected interval had ten upstream commits; Astra reports U0→T has 696. Coordinator independently checked next commit `0edead793ce21867354fe50385dd4f853beddb3e` (parent E): `packages/ai/package.json` adds Standard Schema devDependencies, not a changed test script. Exact F0 `script/n.py:803–816` rejects unrecognized whole-file blobs. Choosing E for that reason allowed incidental recipe constraints to dictate the product boundary. Material T drift (harness, tests, packages) reported by Astra still needs actual engineering; neither the count nor existing Git mechanics establishes semantic feasibility of the full interval. The three complete profiles within one batch took 7672.370 s, with repeated readiness on distinct candidates, not a mandatory full run per slice. Preserve all failure/cleanup evidence, do not infer that one full run is guaranteed after every possible repair.

**Proposed architecture amendment.** Normally E=T, useful internal checkpoints without full profiles, full exact-candidate validation at credible final readiness and independent ACCEPT. Freeze behavioral and validation authority and original evidence; separate executable project recipe evolution from authority change. Permit equivalent target-native recipe adaptation by IMPLEMENT, pin the exact candidate invocation before controller execution, verify each reference's own source/recipe and assess applicability rather than demand equality with final recipe. Retain exact F0 measurement and final gate; no broader inherited-red waiver. Reuse native focused execution with affected prerequisites, not another readiness controller. Preserve model/session replacement with sufficient retained results, truthful child exits, evidence-only progress, and ordinary live status. A safe operator-authorized unaccepted terminal path is proposed because current `init` only allows accepted/done. No moving bases inside a batch, automatic routing, scheduler, duplicate parser or speculative redesign.

These corrections amend the living design/spec/contracts/plan and open only affected work. Recipe evolution, retirement and handoff details are proposed architecture for operator review, not new approval to weaken coverage or mutate current batch. No new tests or production code are changed by this record. Current checkpoint `f1379ae5`, F0 destination `93af6051`, ten turns, three validation receipts, HOLD, unresolved drawer/other red and SC-005/F04 remain unchanged. Do not save or abandon this particular batch as a goal; use it to establish the necessary product corrections. No fourth general Astra review is required. Next implementation and wanted target require the normal authorization and verified prerequisites.

## Independent handoff (2026-12-17)

The [December 17 handoff](../../specs/001-directed-maintenance/plan.md#prepared-opencode-fork-2026-12-17) used `cff22b3`. The [later ten-commit example](ten-commit-trial.md) used a different F0. The [first operator attempt](../../specs/001-directed-maintenance/research.md#operator-admission-failure-2026-12-17) stopped on local Git configuration in the development repository. The earlier assisted acceptance at `16d786e` and supervised HOLD toward `978d8a8` belong to a journal no longer present at its previous path. The replacement clone is the maintenance checkout. The [replacement settings handoff](../../design-history/forksync-decision-retrospective-2026-12-11.md#the-operator-could-not-reach-the-plan-2026-12-17) repeated the original dependency and was withdrawn. The [CLI correction](../../specs/001-directed-maintenance/research.md#normal-opencode-runtime-selection-2026-12-17) supports first use without an external file and uses the original source build by default. Both code and documentation are now published. The [retrospective](../../design-history/forksync-decision-retrospective-2026-12-11.md#the-coordinator-became-a-first-run-dependency-2026-12-17) explains why the coordinator's preparation script was withdrawn. [Verification and outstanding evidence](../../specs/001-directed-maintenance/research.md#first-update-verification-2026-12-17) distinguish the disposable exercise from the real delivery.

## Proposed next update (2026-12-21)

**Original proposal.** A subsequent [controlled run](../../specs/001-directed-maintenance/research.md#exact-experiment-and-evidence)
delivered on ForkSync `946cf24`. The original held batch remained intact.
The recommendations below record the decisions that preceded that run.

Pause a fourth round of point fixes driven solely by the [independent review backlog](../../specs/001-directed-maintenance/research.md#independent-review-of-2087cca-2026-12-21). The earlier recommendation to defer even a controlled trial gave synthetic and observed failures equal weight. The open false-acceptance cases still block trust in unattended promotion. This proposal authorizes no run, waiver, publication or implementation change.

### 1. Measure one controlled update

Use ForkSync `2087cca` for comparability, the original trusted OpenCode build `0.0.0-dev-202612202307` and `opencode-go/muse-ember-1.1#max` if available. Record any differences. Use a fresh dedicated maintenance clone at F0 `a19d5e2ca252ca51a1f1afb653d2ed9327329e69`, with U0 `ac31884e0c86bb879844f2832257c6fa8d503314` and target `9b31adad77abef9b98e00ac0453dd05cc91c4e41` available locally. Keep exclusive control of that checkout and its batch sessions.

Leave [the original HOLD](../../specs/001-directed-maintenance/research.md#9b31adad-implement-report-hold-2026-12-21), batch `b-4ca084b1910b461089adf8077e13a861`, checkpoint `c5d652cc` and its unapplied proposal intact. Do not resume or reinterpret it for this experiment.

```sh
forksync directed run --target 9b31adad77 --destination test-9b31ad
```

Check the displayed baseline, target, local destination and frozen validation policy before approving. The controller can advance the disposable local destination. Keep it unpublished. Preserve the journal, observations, receipts, checkpoints and final status on every outcome. On HOLD record the cause, the suggested next action and any assistance actually needed. On ACCEPT independently check decision consistency and behavioral coverage on the exact delivered candidate before using it. Record review time and any defects. This extra check applies to the experiment only.

### 2. Review the full directed loop

Use the [five design questions](../v0.2-design.md#directed-maintenance-architecture-review) against the new outcome and earlier trials. For every failure distinguish observed operator impact, native reproduction, simulated faults and conditions outside the approved configuration. Include cases where validation or review missed required behavior.

### 3. Decide what to change

Apply the [architecture comparison](../v0.2-design.md#choosing-how-much-of-the-controller-to-keep). Record what can be removed, what must remain protected, and why the selected change addresses the dominant observed obstacle. A failed trial is evidence for this decision too.

### 4. Choose the next priority from product outcomes

Capture the [four measures](../v0.2-design.md#measuring-product-outcomes-on-real-migrations) from the start of the trial. Include prior attempts when evaluating the complete wanted update, keeping per-version results distinguishable. A successful rerun cannot erase earlier intervention. Use total effort, cost, autonomy and verified behavior to select the next change.
