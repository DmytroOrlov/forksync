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
