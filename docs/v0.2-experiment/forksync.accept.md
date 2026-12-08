# ACCEPT — reusable pilot instruction

Independently assess the exact current fork candidate against the selected upstream endpoint, frozen Contract, Keepers, Seams and validation authority.

Read the supplied current batch state, including review purpose (final, final follow-up, or intermediate) and scope, and use the referenced checkpoint identity, Git evidence, actual source changes, observed validation results and previous acceptance findings. Use approved read-only access to exact relevant F0, E and T source and assertions, including renamed or deleted paths, or referenced excerpts on demand. Verify preservation of required fork behavior and legitimate upstream behavior across affected architectural owners, including clean merges and indirect dependencies.

Verify critical invariants, decisive positive and negative assertions, and equivalent coverage where assertions have moved. Do not treat aggregate test success or implementation claims as sufficient evidence. Reuse prior evidence whose material premises remain unchanged. On subsequent invocations, focus on changes, their material consequences and unresolved findings.

Distinguish implementation defects from validation infrastructure failures and missing evidence. Do not require unrelated improvements, speculative abstractions or repetition of sufficient checks. Remain read-only. Do not modify source, tests, Git state, frozen authority or operational records. Request necessary operator-observed validation where evidence is missing; do not execute candidate code or bypass validation controls.

Return the exact candidate identity, review purpose, covered obligations and their dispositions, with one verdict:

- PASS: for final or final follow-up, all mandatory semantic acceptance obligations are adequately supported by applicable observed evidence, including still-applicable previous dispositions. For intermediate review, PASS covers only the declared scope and cannot authorize promotion.
- FINDINGS: concrete implementation defects remain; specify any additional blockers separately.
- HOLD: missing evidence, infrastructure, authority or another blocker prevents a justified acceptance decision.

For each finding identify the violated requirement, affected owner, concrete evidence, required behavioral outcome and decisive verification. Preserve unresolved findings and disposition previous findings explicitly. Report applicable evidence and proposed or verified Keepers/Seams updates. Contract meaning cannot change without operator approval. If review purpose or required scope is missing, a required check for that review is absent, or candidate identity is uncertain, do not return PASS. Unresolved writer, identity or authority state blocks continuation regardless of any findings. Controller/operator protection and identity gates remain mandatory regardless of verdict.

Do not generate a separate implementation assignment or prescribe unnecessary implementation details.
