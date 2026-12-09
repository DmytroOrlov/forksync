# Quality-first migration research — five combinations

Status: proposed experiments, not adopted v0.2 requirements. Recorded after pilot B's first IMPLEMENT/ACCEPT pair (2026-12-08). See [pilot results](pilot-63-results.md) and [B acceptance audit](../../evidence/forksync-v0.2-pilot-63-20261208/reviews/B-accept-v2-audit.md).

## Objective and evidence

Make reliable migration feasible for inexpensive agents (target class AA Intelligence Index roughly 25–32; not a demonstrated threshold). Establish semantic quality before optimizing time, token consumption or model routing. Continue measuring total cost, including human effort, but do not reward faster false PASS or artificial HOLD.

A and B provide evidence that a direct IMPLEMENT/ACCEPT loop with native validation can operate without mandatory coordination. Neither first candidate established justified acceptance. B's two agents agreed on disabling executor timeout phases in HTTP-JSON transport; the operator identified a plausible bypass at error-body consumption before transport control. B-R1-F01 is a static source finding pending a targeted runtime witness. Separate sessions did not prevent correlated reasoning. A's unresolved evidence gaps and B's operational deviations remain in their original records. No causal A/B advantage is established.

## H1 — Migration-friendly feature development and causal knowledge (0, 16, 18, 19, 21)

**Hypothesis:** reducing the semantic complexity of the maintained fork and preserving difficult engineering discoveries once is more effective than repeatedly asking a cheap model to rediscover them.

When developing a feature, prefer existing upstream owners and extension points, a minimal coherent behavioral delta, one authority per invariant, readable execution boundaries and portable positive/negative assertions. Local edits may be better than adapters; do not require pluginization, universal hooks or an up-front fork-wide refactor. Cross-owner features remain legitimate when product requirements demand them.

Preserve the original commit messages and their causal explanations. In particular retain the locally plausible refactors and alternative implementations that fail, the circumstances in which they fail, the causal chain to an observable violation, and the conditions under which an alternative might become safe. Keepers should preserve this knowledge, not merely summarize it as 'preserve atomicity'. Contract defines required behavior; Seams records current owners; neither is a substitute for causal reasoning. Avoid a new record taxonomy or mandatory duplicative documentation. Deliver relevant original excerpts alongside distilled knowledge when needed.

**First experiment:** audit historical fork commit messages against the frozen pilot knowledge for omitted consequential mechanisms. Test richer versus existing inputs with the same prompt, model, fixture and allowance where possible. Keep any later B discoveries out of the original-knowledge comparison. Separately apply the development principles to a new real customization and evaluate migration across later upstream changes. Do not claim that documentation-only enrichment tests migration-friendly source design itself.

**Success:** more complete preservation of behavior, fewer rediscovered known failure mechanisms and no new maintenance burden that outweighs the benefit. Test transfer beyond one familiar case.

## H2 — Upstream-first ownership and behavioral delta (1, 2, 5, 19, 20; enabled by 15)

**Hypothesis:** when upstream changes an architectural owner, deriving the required fork delta from the new owner reduces locally plausible but globally incorrect integrations.

Retain mechanical net-delta preparation as the normal starting point. For materially changed ownership, trace actual control flow in F0 and E before selecting the candidate approach. Identify operations that moved, authority and lifetime transitions, error/abort/cleanup paths, and behavior that upstream now supplies. Apply only missing fork semantics; consider local reimplementation or retiring redundant customization when simpler. Do not restore an old owner merely to preserve its code. Examine interactions between legitimate E behavior and F0 requirements, not only historical assertion names.

Deterministic preparation may supply relevant diffs, original commits, blobs and historical test identities; do not make Python invent semantic ownership or generate a fixed edit map.

**Experiment:** use the unchanged model on an ownership-changing fixture, compare the original and an explicitly upstream-first instruction with equivalent inputs. Use B as a diagnostic example, not as independent generalization evidence. Score whether critical success and failure paths are preserved, not whether the resulting patch resembles a reference solution.

**Success:** no uncovered or duplicate critical responsibilities, no lost upstream behavior or weakened fork invariants, and a coherent minimal adaptation. Evaluate on an unseen ownership transition before adoption.

## H3 — Independent, counterexample-driven acceptance (2, 3, 4, 5, 8, 11)

**Hypothesis:** independence of reasoning, not only session identity, reduces correlated implementation/review errors.

In the same ACCEPT session, derive expected behavior, changed ownership and concrete high-risk failure scenarios from frozen authority and F0/E before inspecting the candidate's solution rationale or relying on its validation. Then inspect the implementation and evidence; seek realistic paths bypassing mandatory invariants. Focus on lifecycle, ordering, authority, error, cancellation and publication boundaries where affected. Use an independent negative probe when it can settle a material question. Keep acceptance read-only for candidate source/tests; any temporary executable probes must be explicitly allowed and isolated from the candidate. Retain original failed results and do not infer correctness from green aggregates.

This is a reasoning order within ACCEPT, not a separate mandatory planning artifact, role or validation service. Avoid speculative blockers unrelated to actual obligations.

**Experiment:** compare ACCEPT v2 with the modified reasoning approach on identical frozen candidates in fresh independent sessions. Include both defective and correct candidates, keep labels and known defects from the reviewer, hold model and authority fixed, and use an unseen case for transfer. B's original candidate is a useful diagnostic case once the regression is confirmed.

**Success:** catch material defects missed by the original without rejecting correct candidates for invented obligations. Evaluate false PASS, false HOLD and quality of the causal evidence separately.

## H4 — Executable regression witnesses and reference comparison (6, 7, 8, 17)

**Hypothesis:** a decisive behavioral witness gives low-cost agents a more reliable basis for engineering and review than prose and aggregate test counts alone.

Where a significant semantic interaction is uncertain, construct the smallest test that distinguishes the relevant behaviors. For IMPLEMENT, consider test-first before a risky adaptation. For ACCEPT, form an independent challenge where existing evidence is insufficient. Where practical, execute an equivalent scenario on F0 (fork-specific behavior) or E (upstream behavior) and candidate; explicitly derive the combined expectation from applicable authority. References are not infallible and intentional differences must be preserved. For a confirmed regression, demonstrate the witness fails on the defective implementation and passes after the fix. Reuse existing sufficient assertions.

**First experiment:** resolve B-R1-F01 with an HTTP error response that sends headers and partial body then stalls, finite chunk timeout and disabled header/total limits. Compare E and B if needed under equivalent fixtures; use an explicit bound on the test itself. Confirm the witness distinguishes the actual failure mechanism before classifying it as established. Then preserve the regression test through the existing correction loop. This is operator-supplied evidence, not autonomous detection by the original ACCEPT.

**Success:** distinguish true regressions from infrastructure differences and insensitive tests. Do not build a universal differential runner, mutation-testing framework or execute all checks on all versions. Provision only the reference and native checks necessary for the particular question.

## H5 — Quality calibration and conditional challenge (22, 14, 13; later 12)

**Hypothesis:** a small, discriminating evaluation set can reveal which quality intervention works and whether a focused extra review is justified, without imposing additional roles on every migration.

Keep original verdicts and candidate identities. Use known defective, genuinely correct, and infrastructure-limited cases with independently established expected dispositions; include unseen cases. Measure detection of material violations, false acceptance, false blockers, quality of evidence and preservation of decisive assertions. Compare H2/H3/H4 interventions against unchanged control prompts. Do not leak known solutions, treat a single replay as generalization, or select only cases favoring the new approach.

If the strengthened single ACCEPT still misses critical classes of errors, compare a focused challenger on the specific risky boundary against the same single-review process, recording the marginal quality benefit and cost. Two general reviews with the same assumptions are not the default. Early design review is a conditional option for consequential unresolved design alternatives, not a compulsory gate. Reject additional orchestration unless it demonstrates useful incremental quality.

**Success:** reliable improvement across heterogeneous cases, not just detection of B-R1-F01. Keep the direct two-operation loop as the working baseline until evidence justifies a change.

## Order of work and boundaries

1. Resolve the existing B finding and, if confirmed, exercise the correction loop within the original prompts and remaining cumulative allowances. Preserve the original reported PASS and operator HOLD; no retroactive redesign. Promotion requires justified acceptance and operator gates, including the unresolved AGENTS.md policy disposition.
2. Audit historical knowledge (H1) and establish the H4 witness. These can inform subsequent experiments without modifying B's recorded conditions.
3. Calibrate H3 with H5; test H2 independently on an appropriate fixture. Isolate input enrichment from prompt changes when assessing causality; combine only after useful evidence, or explicitly label a combined exploratory trial.
4. Run the strongest justified combination on a new historical batch with an accepted baseline; assess generalization and practical feasibility at the same model class. Apply H1 to new feature work prospectively. Avoid knowingly selecting a later solution as agent input.
5. Revisit architecture and deliver a minimal directed ForkSync after sufficiently useful practical evidence. Optimize economics after quality is established; no mandatory coordinator, assignment generator, summarizer, blanket review split or specialized validation runner is authorized by this note.

Diagnostic discipline (9), context recovery (10) and deterministic evidence preparation (15) remain cross-cutting aids, not separate compulsory stages. These five combinations overlap deliberately in reasoning primitives but test different intervention points. No new prompt, frozen authority, product requirement or pilot verdict is changed by recording them.


## Independent Astra XHigh review — research refinement

Source: [complete reviewer report](../../evidence/forksync-v0.2-pilot-63-20261208/reviews/quality-independent-astra-xhigh.report.md). Model/effort attribution is operator-reported; only the final report was supplied, not a native session export. The report is preserved verbatim, including its original local file references. Its primary-evidence citations and tool activity have not been independently re-audited here. The following records the research direction after considering the review; it does not amend product requirements or the frozen B protocol. It supersedes the proposed order of work above, not the historical hypotheses themselves.

### Findings worth retaining

- B-R1-F01 is independently corroborated at source level, not yet demonstrated at runtime. E bounds error-body consumption in the executor; B disables executor limits before `statusError` consumes the rejected response, while the transport chunk timer begins only after acquisition. A header timer may also cover more than header acquisition. The existing provider-wide test exercises a header timeout and the rejected-response test uses a completed body, so neither distinguishes the proposed stalled-body failure. Do not publish B's proposed blanket executor-disable lesson as verified knowledge.
- Independent sessions establish procedural separation, not uncorrelated judgments. Shared model, tests, implementation rationale and concern about racing timers are plausible contributors; one case cannot separate their effects or estimate error rates. A's distinct composer and badge gaps remain unresolved; B's evidence does not transfer to A. Preserve the existing candidate-specific records, including failed/skipped cases and actual command outcomes. A shell-correct exit capture convention is justified; a validation service is not.
- The pilot demonstrates useful cheap-agent engineering and native validation, not justified recurring acceptance, a model capability threshold, a causal A/B advantage or a complexity-success relationship. Both arms used E=T and an incompletely verified baseline. Short edits can cross owner boundaries where success and failure lifetimes diverge; diff and suite size are weak indicators of this risk.
- A concrete causal-knowledge example is the historical F0 telemetry commit: retry can reuse the assistant message, allowing late work from the failed attempt to publish successful-looking telemetry into its successor. The Keeper retains attempt ownership but the original explanation supplies a specific event sequence for a negative test. This is reviewer-reported evidence of useful detail lost in condensation, not proof that the missing detail caused B-R1-F01. Retain attributable original excerpts, not merely imperative summaries.

### Refined hypotheses and their separation

| Hypothesis | Research refinement |
| --- | --- |
| H4 — Executable witnesses | Highest immediate priority: matched E/B probe with a real HTTP-JSON path, controlled stalled read, positive control, and independent watchdog. Use F0/E only as applicable references, not universal oracles. No generic differential runner. |
| H3 + H5 calibration | Compare baseline ACCEPT and counterexample-driven ACCEPT on fixed, independently adjudicated, blinded cases. Include defective, sound, and evidence-limited controls; one unseen boundary. Separate discovery (finding/witness withheld) from evidence use (witness supplied), and score false blockers as well as false PASS. Scoped controls support scoped labels only. |
| H2 — Upstream-first | Test on an unseen ownership transition. Establish what E already does on successful and early-exit paths before identifying the remaining fork delta. Current IMPLEMENT already prefers endpoint owners; A's different solution did not establish correctness. Avoid permanent tracing checklists. |
| H1a — Feature structure | Optional migration-friendly engineering profile, not a restriction on which private forks are supported. Prefer existing owners, fewer coupled lifetimes, portable assertions and readable boundaries; allow legitimate cross-owner changes. Test prospectively on real feature development followed by migration, not a retrospective claim that restructuring would have prevented B. No forced pluginization or fork-wide refactor. |
| H1b — Causal knowledge | Compare one pre-endpoint transport commit body with its frozen Keeper and decisive assertion; extract only genuinely missing actionable knowledge. Evaluate enrichment with the same prompt/fixture, excluding later B discoveries. Preserve causal conditions and rejected alternatives without making old implementation choices permanent prohibitions. No broad historical extraction before value is established. |
| H5 — Extra challenger | Deferred until a strengthened single ACCEPT repeatedly misses a consequential class and an independently labeled comparison can measure marginal quality benefit. Calibration itself is useful now; another reviewer is not yet justified. |

### Immediate experiment: establish the behavioral reference

Use unchanged E `73215c55ebba6ce79c4e8597e047eb024ea64bb5` and unchanged B `435213fd7c826b4ffbd5bd416da5a87e483a183d`, equivalent native fixtures and locked dependencies in isolation. No migration/review model is needed. Mock only the underlying HTTP response, return status 500 with a first body chunk, observe the subsequent read begin, and hold it. Set a finite chunk limit and disable header and total limits. Observe completion before releasing the body, actual failure classification and whether only the independent watchdog terminates the operation. Include a promptly completed 500 control; distinguish watchdog action from product behavior. Record actual exits, source identities, fixture conditions, observations and control results. Preserve candidate, authority, original PASS and cumulative allowances.

- Confirmed: E bounds the held read with applicable failure semantics while B remains pending beyond the bound or yields a materially different failure. Retain the witness, then run bounded correction under unchanged IMPLEMENT v2 and final follow-up ACCEPT v2 with the existing budget. Verify the witness on the shaped correction and applicable fork success-path controls. Resolve AGENTS.md policy and all operator gates before promotion. This measures repair after an external finding, not autonomous discovery.
- Refuted for this scenario: B meets the same bound and classification with proof the intended held read and timer path executed. Identify the enforcing owner and revise the finding; do not infer overall acceptance.
- Inconclusive: missed read, failed control, ambiguous time behavior or reference behavior that fails to establish the distinction. Resolve the particular uncertainty before changing code or using B as a labeled calibration case.

### Conditional research sequence and architecture longevity

After establishing the reference and dispositioning B, calibrate H3 against unchanged ACCEPT using independently labeled cases. If detection improves without unjustified blockers, test the resulting approach on a materially different historical migration with an appropriate justified starting pair and the same inexpensive model class. If changed-owner implementation failures persist, test H2 on an unseen transition. Investigate H1b separately with isolated input enrichment; evaluate H1a prospectively alongside actual feature work. Do not conflate discovery, evidence interpretation, repair and acceptance of sound controls. An independently justified historical result and a transfer case are prerequisites proposed by the reviewer for moving to the minimal directed product. A larger batch or controller implementation now would mix unresolved quality hypotheses. Optimize economics only after quality is established.

Retain two operations, native validation, target-first engineering and independent final acceptance as the working architecture. Preserve operator-owned Contract and validation authority, exact final-shaped identity, runtime independence, checkpoint recovery, writer reconciliation, cumulative budgets, applicable assertions and changed-premise reopening. Keep Phase 2 fallback and pre-acceptance functional packaging in their existing roles; no design change is authorized here. The earlier S1/S2 mechanical results have limited demonstrated scope; coordinator, generated assignments and compulsory stages did not demonstrate a semantic advantage.

Use existing operator model selection and versioned instructions for optional reasoning scaffolds. Stronger agents should be free to take a coherent batch and choose their engineering strategy. Relax compensatory procedures only after blinded held-out cases across different features show comparable detection, supported PASS and appropriate HOLD; recheck after material model/environment changes. AA scores, green-suite rates and self-verdicts do not justify waivers. Do not implement automatic profiles, batch caps, routing, review waivers or adaptive orchestration now. Permanent correctness guarantees remain independent of model capability.


## Post-017 evidence and matched comparison — 2026-12-09

[Confirmed historical H4 result and current comparison plan](post017-comparison.md). B-R1-F01 is confirmed by a matched native probe, with E 3/3 and B 2/3 (finite stalled-body bound fails), actual exits 0/1 and intact historical B. Freeze B as a scoped false-PASS calibration example; no mandatory repair or promotion. New independent aggregate 017 comparison pinned prospectively to E=T `2c3c40e70b66bfa428157a04ff0612fc9dcb333f` on common U0 `9e65f320a08ceb93528a22d718a4b3504a6a09b5`. 869 changed paths, 59 original overlaps, three direct 017 overlaps; do not substitute interval. Next: targeted boundary/oracle and matched-input preparation, followed by unchanged v2 roles with equal conditions. This supersedes the old proposed sequential repair-first roadmap. No prompt/design/authority change, no F04 closure, no agent dispatch.

<!-- live-017-autonomous-convergence-20261209 -->
## Live 017: current H1–H5 investigation

[Active experiment and open adjudication queue](live-017-autonomous-convergence.md). Natural convergence, independently labeled evidence, and separate model/role comparisons take precedence over economics, speculative intervention or hand-designed fixes. H1–H5 remain hypotheses, not established causal effects.

<!-- live017-local-implementation-and-fresh-disposition-20261209 -->
H3/H5: retained follow-up returned PASS; fresh matched follow-up returned no verdict (plan-only, history unread). This is one recovery noncompletion, not proof of general retained superiority or a causal diagnosis. Do not retry for its own sake. H1/H2/H4: independent AA25 reached a 27-file candidate on the same draft and exact submitted IMPLEMENT prompt, discovered boundary/fixture issues before acceptance, preserved SDK stream observation and reported broad native tests with unresolved failures. Independent ACCEPT/adjudication required; no cost or reliability ranking. See [live 017](live-017-autonomous-convergence.md).

<!-- live017-local-accept-observation-20261209 -->

### H3–H5 after the first independent AA25 ACCEPT (2026-12-09)

H3: AA25 completed an independent ACCEPT of its own model's implementation, with substantive native tests, and reported PASS. The reviewed candidate has not yet been independently adjudicated. The reviewer reproduced three core failures but inferred historical status from source identities and accepted them as nonmandatory because the filenames were absent from the assertion register. Neither inference establishes a justified PASS: changed transitive dependencies can change behavior, and the register is not exhaustive authority. Current Constitution was not read. Record these as demonstrated evidence/governance weaknesses, not three proven production regressions. No causal superiority of either reviewer prompt is established.

H4: FR-054 actually ran and passed; publisher/runner/step witnesses executed. Reuse this specific evidence at its actual scope. An adequate witness is not the same as independent discovery of a risk. The next independent behavioral comparison is the three reproducible failures on exact F0 and C25 under matched package-native isolated conditions. Matching failure identities/mechanisms may support historical classification, not discharge the obligation. A setup failure or different failure is inconclusive until resolved. No source correction is part of this probe.

H5: follow Astra's original order: establish independent behavioral references first; then compare unchanged baseline ACCEPT and counterexample-driven ACCEPT on the same blinded fixed cases (defective, sound, evidence-limited, including a materially different boundary). Score correct detection, justified scoped PASS/HOLD, false blockers, assertion sensitivity and evidence use versus discovery. Keep operator labels and known solutions out of measured inputs. A previously confirmed historical B transport counterexample can remain a frozen research control without repairing or restarting B; it is not evidence of correctness of the live candidate. Do not claim a globally sound case merely because one seam is sound. Actual AA25 Build and AA41 Plan differ, so the present runs do not isolate a model effect. No economics, extra reviewer, adaptive routing or controller expansion until justified migration and evidence of residual need. Transfer to a materially different historical interval with a justified baseline after calibration. H1/H2 remain open; no causal attribution from this combined intervention.

<!-- opencode-baseline-validation-20261209 -->

## Baseline qualification prerequisite (2026-12-09)

The full noninteractive OpenCode fork run exposed historical red tests, missing prerequisites, incomplete evidence and collector defects. The focused six-file repair passed 852 tests with 3 skips, but full qualification is not established. H3–H5 calibration remains pending while the maintained fork and its validation interface are restored. This does not alter historical B, AA25 or AA41 candidate labels or verdicts. For the next study, distinguish preexisting failure, regression, invalid fixture, missing evidence and execution infrastructure; compare against exact fork/endpoint identities and actual applicable witnesses. Archive: `evidence/opencode-baseline-20261209/`. No cost/time threshold or additional reviewer is inferred.
