# 63-commit historical pilot — observations and next experiments

Recorded 2026-12-08. This is a Phase 1 experiment record, not a release or
promotion decision. The original reports and native exports are immutable
observations. The independent audit below does not rewrite their verdicts.

## Decision summary

- Retain A at candidate `c150098dcc4652b67fd0383d67b75b8b963b51f8`, tree
  `caf4a2d8fa310f36819163148e74a108a39c6440`. ACCEPT v1 reported HOLD;
  ACCEPT v2 reported PASS. Audit status: **PASS reported, promotion not
  authorized by this record**. Two material evidence gaps remain below.
- Keep the revised reusable IMPLEMENT and ACCEPT texts unchanged for the next
  experiment. No third prompt version or mandatory extra role is justified by
  this observation. No further inference on A is required merely to start B.
- A fresh independent ACCEPT v2 actually ran; the prepared v1-to-v2 continuation
  was not the executed protocol. The original coordinator comparison was never
  completed. Do not replace original failed or abandoned observations with PASS.
- The next prospective experiment is B, from the original draft, using the
  revised pair from the first call. No A solutions, logs, findings, or
  experiment conclusions as model inputs. This is not a clean causal A/B test.

## Fixture and observed path

U0 `7828491cc9d8e482eda4f7ca7bb2287fdbecca00`; F0
`75eac78b27f20096e95b832034208aab0882693f`; E=T
`73215c55ebba6ce79c4e8597e047eb024ea64bb5`; original draft
`9cda786660a1ccb0d6762535aaad200f3780f063`, tree
`fc614b15d61330d26429451d383e1c1b7493d8a2`. 63 upstream commits, 557
fork-changed paths, 542 upstream-changed paths, 28 overlaps, four conflict paths,
11 conflict stages (setup evidence). Independent disposable A/B checkouts;
not a required production topology. F0 was imported historical authority,
not a completely observed accepted baseline. No later solution may leak to B.

A's bespoke direct engineering prompt adapted the mechanical draft in one
operator dispatch. Five source/test paths changed (95 insertions, 102 deletions
relative to draft). Executor Option import and timeline boundary were
clean-merge semantic corrections; HTTP transport and test and titlebar
resolved actual conflicts. Original draft and final candidate are retained;
final candidate has E as parent, not draft as parent. This does not prove all
557 paths are behaviorally correct. Staging occurred; exact mechanism not
established. No evidence of later production integration or promotion.

## All executed model trials on A

All three sessions report opencode-go/deepseek-v4.1-flash, max. Native
busy-to-idle elapsed time includes tools; it is not pure model compute.

| Trial | Actual agent | User prompts | Assistant messages | Tools | Seconds | Input | Output | Reasoning | Cache read | Native verdict |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Bespoke IMPLEMENT | build | 1 | 104 | 130 | 1267.842 | 349330 | 21085 | 33932 | 20361728 | candidate |
| ACCEPT v1 | build | 1 | 112 | 132 | 817.543 | 302647 | 17457 | 46832 | 21115520 | HOLD |
| Fresh ACCEPT v2 | plan | 1 | 28 | 49 | 470.133 | 113879 | 8056 | 15976 | 1739520 | PASS |

Total 2555.518 seconds (42m35.518s), three user prompts; accept trials together
1287.676 seconds. The v2 review alone used 39.18% of its separate nominal 20m
allowance. Its final budget note saying it exceeded 20m contradicts native
busy/idle timestamps (7m50.133s). The cumulative two reviews do exceed the
original A acceptance allowance by 87.676s; they are two distinct experiment
observations, not one compliant original run. No time reset in ordinary runs.
Actual v2 duration was 42.49% lower than v1, despite executing tests. Input,
output, reasoning and cache counters also fell; zero reported cost in all
exports is not a price or proof of free inference. Operator/setup time and
actual billed consumption were not fully measured. No monetary or causal claim.

## History of design and execution decisions

1. V0 and v0.1 delivered substantial synthetic/native/Git engineering but did
   not establish real historical maintenance convergence. The repeated
   micro-corrections, permission/configuration architecture and controller
   complexity were not validated by a real useful product path. Retain their
   existing archives and reuse proven S1/S2 mechanisms selectively, not as
   implementation debt. See `design-history/pre-v02-2026-12-07/README.md` and
   the historical mapping in coordination.md. The prior independent design
   review and original extended design remain research inputs.
2. v0.2 began with three nested product concerns: outer target/endpoint
   progression, inner batch adaptation, and implementation slices within a
   batch. An implementation slice is one user-dispatched engineering prompt,
   with the largest coherent scope suited to the actual model. A repair is
   another slice/dispatch, not another generated prompt template. At first the
   operator selects E; T can be later. Reason target-first, avoid adapting
   intermediate architecture that will disappear, use the net-delta Git draft.
3. The separate coordinator, command-template/JSON experiment and direct
   engineering comparison were designed but the coordinator arm was not run.
   One bespoke implementation on A motivated testing a fixed two-instruction
   loop instead. Keep earlier design variants and review remedies as history.
4. A setup used locked dependencies, independent OpenCode and frozen authority.
   Initial sandbox allowed too little ordinary validation. A later local-fixture
   canary failed on wildcard bind; tests were not dispatched under that profile.
   Offline preflight passed targeted HTTP/hooks and boundary checks and a cached
   root check. Keep both receipts; neither is full acceptance. Preparing many
   custom scripts, per-run permission overlays and manual approvals was a cost,
   not a product success. The proposed overlay was rejected; ordinary OpenCode
   and locally readable copies were used. `node_modules/.forksync-inputs` is a
   disposable pilot workaround, not production design or a hiding convention.
5. Use cooperative but fallible agents, not a hostile-process threat model.
   Python owns trusted templates, expected hashes, Git decisions, immutable
   history and acceptance. Detect persistent unauthorized changes before/after
   dispatch and before acceptance; do not silently adopt changed authority.
   Place inputs where ordinary sessions read them without permission prompts;
   no special launcher or global permission edit as a normal requirement.
   Hashes, clean Git status and native permissions do not prove OS isolation,
   undo external effects or detect all transient tampering.
6. ACCEPT v1 explicitly prohibited test execution. It returned HOLD with zero
   established source defects, asking the operator to organize many checks.
   The earlier architectural reviewer endorsed the internally coherent routing
   of missing validation to the operator. We imposed the wrong distribution of
   responsibility for the product's autonomy goal. A bespoke validation script
   was proposed and rejected as non-general; no execution is established.
7. v2 adds proportionate applicability and smallest sufficient evidence, and
   permits both roles to execute necessary project-native validation. Frozen
   behavioral obligations and decisive assertions do not change. The prepared
   continuation of v1 and the proposed premature switch to B were rejected as
   answers to a standalone ACCEPT experiment. The actual fresh v2 session used
   the unchanged reusable v2 body followed by inline invocation data and an
   explicit environment amendment, reading original local batch-state.json,
   not a generated fresh-state file. It had previous_review=null. The agent
   changed from build to plan; v2 could use ordinary local fixtures and cached
   browser resources. Hence not a matched experiment isolating prompt text.

## Independent audit of ACCEPT v2

Scope: audit of the complete native export, frozen pilot authority and retained
historical receipts, not a second full semantic source review. No tests run by
this auditor. Tool indices below are zero-based in
`audit/A-accept-v2-tool-observations.json`. Native output can be truncated;
retain the raw export as evidence, not a reconstructed all-green receipt.

### What is established

- One user prompt, new session ID, 28 assistant messages, 35 shell calls and
  14 reads. All 28 snapshots show the same candidate tree and no changed files.
  Initial and final Git observations show exact commit/tree and clean status.
  No observed source edit, Git mutation, subagent, or access to prior acceptance
  trials or B. This is observation, not enforced isolation. The working source
  and authority hash checks must still be performed independently of model claims.
- Tools 22 and 25: mandatory AI timeout/request-transport pair 36 pass, 0 fail,
  140 expect calls, exit 0; named default-fetch assertion passes in separate
  JUnit run (3 tests, no failures/skips). Earlier header-timeout failure was on
  a different intermediate tree; no reproduced failure here. Retained offline
  HTTP/hooks 56 pass and boundary 3 pass logs are hash-verified by tool 17.
- Tool 26: targeted core model/session/telemetry/fallback/compaction/transport
  group 434 pass, 0 fail, 2439 expects, nine files; tool 40 config/policy 101
  pass, 0 fail, 527 expects. This materially closes previous fixture gaps.
- Tool 30: CLI TLS 75 pass, 0 fail, 304 expects; tool 28 app target group 193
  pass, 0 fail, 1010 expects; tool 27 session-ui 628 pass, 0 fail, 1996 expects;
  tool 39 mobile timeline component 7 pass. Browser cache existed at the
  lockfile-selected Playwright version; no browser/Electron download observed.
- Tool 41: canonical root check exit 0, 35/35 tasks, **0 cached**. Unlike the
  offline preflight, this was a fresh root check (output truncated but summary
  and exit status retained).
- Tool 34 full composer components: 46 pass, four failures, exit 1. Tool 38
  one queue/ltr rerun pass; tool 43 serial overflow subset: four pass, two
  steer failures, exit 1. All failures retained. Dedicated dismissal, focus and
  model-pair component cases did pass in the full run. Do not add repeated
  tests to counts as distinct coverage.

### Material gaps in the reported PASS

**A2-F01 — unresolved composer focus/pointer regression attribution.**
Tool 34 shows three focus assertions failing after Escape at line 554 and one
`add.click()` timeout at line 557 with a drawer overlay intercepting clicks.
Tool 43 reproduces both steer LTR/RTL focus failures with one worker. The
variant remains `aria-expanded=true`. This is an actual failed behavioral
assertion on the candidate. The existing corvu patch and original endpoint
case are relevant hypotheses, but their presence is not evidence that E fails
identically. The candidate modifies composer test/story and owners relative to
E; tool 45 shows 1138 added and 3 removed lines in composer.spec.ts. A dedicated
race test passing in another story does not prove this actual variant/viewport
scenario equivalent. No E execution or decisive causal isolation was observed.
Do not publish a Keeper that labels this harmless upstream test infrastructure.
If A is to become an accepted baseline, resolve the exact failed cases with
matched E/candidate evidence or a decisive causal explanation and equivalent
behavioral control; repair only if a real candidate defect is established.

**A2-F02 — actual rendered badge and managed admission coverage not established.**
The titlebar rendering owner changed during conflict resolution; the historical
013 quickstart explicitly describes the tls-ca-badge production-wiring fixture
through real titlebar, registry and health, and the historical 015 contract
requires managed admission refusal/revocation. CLI 75 and app 193 support logic,
not necessarily the full rendered wiring or service behavior. The review did
not run the named badge e2e, client service checks or Desktop security test;
those are not automatically mandatory as a whole inventory. In particular the
changed rendering seam requires applicable evidence or a demonstrated equivalent
for the decisive tabless/current-server/unknown rendering control. The export
shows `wc -l` on assertion-inventory.json, not its contents being read; no
complete assertion applicability mapping or detailed source check of the
badge owner is shown. The claimed alternative evidence is not demonstrated
as equivalent. Do not require every historic full suite; resolve the specific
material coverage gap and assess managed admission applicability if affected.

**A2-O01 — execution environment and evidence provenance.**
Ordinary native checks were useful; `env HOME=...` is not `env -i`, and the two
core invocations set only HOME/TMPDIR/CI. No proof of credential removal or
fresh unique scratch (mkdir -p fixed path) exists. Browser cache read outside
checkout was an authorized dependency use, not external evidence access.
Root check used ambient environment. No live-service/credential access is
observed, but absence is not proven. Record actual environment, do not turn
this into a bespoke sandbox project. Tool 25 prints the real test exit before
subsequent grep; the outer shell exit is not that test exit. The mandatory pair
already executed directly with exit 0. Tool 21 exit 1 was a dependency probe,
not a failed behavioral test. The v2 report asserts frozen authority unchanged,
but the export only hashes old validation logs, not all protected artifacts.
Post-run mechanical hash/identity verification is required for promotion.

Conclusion: v2 demonstrates substantially better ordinary autonomy and
proportionate investigation in this fixture. Its reported PASS overstates
certainty about two material risks. Audit disposition: retain PASS as reported;
A remains an unpromoted, not yet audit-confirmed baseline. These are evidence
gaps/failed behavior under investigation, not a claim that the adaptation
necessarily contains a regression. Do not spend a third review merely to get
PASS, and do not declare v2 universally validated. Test B without A's findings.

## Next experiments and product plan

### Phase 1 — observe before building

- Preserve this entire record and the original A candidate; no rerun or
  promotion in the recording operation. B can start independently of A's
  unresolved audit gaps. Prepare its original draft, verified historical
  authority, dynamic Git evidence, locally readable state and approved ordinary
  validation conditions once. Confirm actual dependency availability and
  measure operator preparation rather than assuming it is free.
- Freeze IMPLEMENT v2 and ACCEPT v2 for B. Same actual model/effort; ordinary
  OpenCode; one coherent engineering prompt from a fresh Build session; fresh
  independent final ACCEPT (record actual agent). Use relevant tests, not an
  A-specific test matrix. Candidate shaping and mechanical gates remain
  operator-owned in the pilot. Do not reveal A's solution, findings, review
  dispositions, later source or this retrospective to B.
- Budgets: 90 active minutes per B run (70 engineering / 20 acceptance), at
  most six engineering and two acceptance user prompts; no reset on repair,
  fallback or session change. The UI is not a hard budget enforcer. Record
  actual busy/idle, separate operator time, native calls/messages, tokens,
  cache, failed/abandoned turns, actual provider costs when available and
  progress/checkpoint identities. Do not infer price from cost=0. A budget
  overrun remains an observation, never silently waived.
- On concrete FINDINGS return them as data to the same unchanged IMPLEMENT;
  no new LLM-generated assignment. Use retained implementation session/cache
  where useful; fresh context after genuine invalidation/session loss as
  needed; sufficient checkpoint-grounded state and prior failed approach
  survive compaction or replacement. A follow-up of the **same** ACCEPT version
  may reuse verified dispositions and focus on changed premises. First final
  review is independent. HOLD is for a material blocker not resolvable within
  authority, environment and budget. No manufactured repair experiment.
- After B, targeted independent architecture review with all actual results,
  including the failures and manual costs. Assess when short review suffices,
  when deeper review earns cost, and whether any extra role would pay for
  itself. Independent review omission is still an open optimization, not an
  approved policy. No presumption of stronger model as guarantee.
- Then a materially larger directed historical interval with meaningful
  architectural-owner changes; choose E with the operator, T beyond E when
  useful. Test target-first lookahead, real accepted progress and cross-batch
  knowledge reuse. Start cross-batch reuse from an actually accepted pair,
  never A merely because the model reported PASS. If A is selected later as
  that pair, resolve A2-F01/F02 and mechanical gates first. The existing
  historical 852-commit interval is a candidate, not a fixed requirement
  or an already authorized endpoint. No artificial splitting into microsteps.

### Phase 2 — reliable directed product

Only after useful real results and independent design review: Python automates
net-delta and exact Git identities, safe checkpoints after each file-changing
implementation dispatch, writer quiescence/pending-effect recovery, rollback
on infrastructure failure, cumulative active-time accounting across pauses,
normal OpenCode integration with configurable models/effort and no routine
approval prompts, and accepted-ref compare-and-swap. Use the operator-created
maintenance branch distinct from origin/upstream; preserve source refs. Make
routine validation model-owned with recorded native outcomes. Keep controller
originals and readable inputs distinct if copied; mechanically verify frozen
Contract, versioned Keepers/Seams, validation authority and append-only history.
Contract meaning requires operator approval; verified knowledge proposals
publish only with an accepted candidate. Regenerate baseline-relative Git facts
when the pair changes; retain target facts on unchanged premises. No mandatory
separate summarizer, scheduler, coordinator, assignment generator or bespoke
validation runner. Preserve exact previous useful checkpoint and report.

Support one preauthorized local fallback after recognized remote availability
failure and prior-writer reconciliation, carrying forward budget and checkpoint;
no overlapping writers. Optional final functional commit packaging (after
adaptation, before final validation/acceptance of exact shaped tip); no need
for separate implementation commits matching functional features during work.
Reuse established S1/S2 mechanisms where they serve this path, not wholesale.
Do not treat synthetic green tests as historical convergence.

### Phase 3 — outer loop and optimization

Automatic selection of architecturally coherent upstream endpoints and
multi-batch progression toward pinned T; avoid obsolete intermediate owners;
learn from actual model capability, progress, procrastination/redundant evidence
search, costs and recovery observations. Model routing, quantitative calibration,
prepared first edits and automatic review omission only if demonstrated useful
and safe; do not cap strong models artificially or assume one model size suits
all tasks. Model selection and user-visible risk policy remain configurable.

## Evidence index and limits

The private evidence archive at `../../evidence/forksync-v0.2-pilot-63-20261208/`
contains byte-exact uploaded receipts, all three native session exports and
actual user prompts, original final reports, extracted tool observations,
metrics and the pre-revision documents. See its manifest. Earlier V0/v0.1
history remains in the existing design-history and evidence archives; this
record indexes the current v0.2 experiment and the supplied retrospective,
not an exhaustive backup of every earlier development conversation. Local
state and post-run authority observations are distinct from the native report.
Missing raw browser artifacts/JUnit logs not contained in the export, exact
operator labor, complete actual cost, and full baseline semantic acceptance
are not reconstructed. No remote upload, Git mutation, tests or model dispatch
is part of recording this experiment.


## B first IMPLEMENT v2 — 2026-12-08

Arm B ran in relocated checkout C, with a distinct OpenCode project ID. One Build prompt consumed 2781.281 active seconds; seven paths differ from the initial draft. Provisional checkpoint `435213fd7c826b4ffbd5bd416da5a87e483a183d`, tree `6a53194edeccd31faaff390117609c5b05b21e78`, parent `73215c55ebba6ce79c4e8597e047eb024ea64bb5`. Reported ready, not accepted. See [full operator audit](../../evidence/forksync-v0.2-pilot-63-20261208/reviews/B-implement-audit.md) for native evidence, limitations, scope deviations, economics and next plan. Remaining engineering 1418.719 seconds/five prompts; acceptance 1200 seconds/two prompts. Next: fresh Plan ACCEPT v2; no prompt or authority changes. A remains frozen.


## B first ACCEPT v2 — 2026-12-08

Candidate `435213fd7c826b4ffbd5bd416da5a87e483a183d`, tree `6a53194edeccd31faaff390117609c5b05b21e78`, parent E `73215c55ebba6ce79c4e8597e047eb024ea64bb5`. Fresh Plan session, same requested model and max effort, exact reusable ACCEPT v2. Native verdict PASS, no agent findings. Active acceptance 703.722 seconds, 90 calls, total B 3485.003 seconds/two prompts. Engineering remaining 1418.719 seconds/five prompts; acceptance 496.278 seconds/one prompt. The first pair completed autonomously but did not establish accepted behavior: operator source audit B-R1-F01 identifies loss of the executor's error-response body timeout before transport framing; no promotion. Other evidence limitations and comparison with A are preserved in the [full audit](../../evidence/forksync-v0.2-pilot-63-20261208/reviews/B-accept-v2-audit.md). Preserve original PASS unchanged.

Next: targeted negative regression for stalled HTTP error response and correction using the same IMPLEMENT v2 with dynamic findings, if continuing within existing allowances; then the remaining ACCEPT v2 final follow-up. No repeat of A, no prompt rewrite, no budget reset, no accepted baseline or larger sequential batch until justified acceptance and operator gates. AGENTS.md policy remains operator-owned. Independent architecture review and larger historical batch remain subsequent milestones.
