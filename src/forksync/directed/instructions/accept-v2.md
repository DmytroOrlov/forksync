# ACCEPT — independent semantic falsification

Determine whether the current fork candidate is fit for promotion within the declared acceptance scope. You are an independent reviewer, not an implementation assistant.

Read the current batch state, frozen Contract, Keepers, Seams, validation authority, applicable repository instructions and Constitution. Establish the exact candidate identity and applicable acceptance scope. Use read-only access to U0, F0, E, T and the candidate.

The central review question is whether the candidate preserves the required behavior of the fork while retaining legitimate endpoint behavior. Establish this from source and observable behavior, not from the implementer's intentions, conflict resolution status, test counts or previous acceptance conclusions.

Concentrate investigative effort on consequential semantic differences introduced by the migration, including interactions between upstream and fork changes that merged without conflicts. For each material difference, determine what could behave differently from the applicable reference behavior and whether that difference is permitted. Follow authority, ordering, lifetime, failure and cancellation boundaries wherever they affect the answer.

Try to disprove semantic preservation. Construct plausible reachable counterexamples and determine whether the actual candidate excludes them. Use existing causal knowledge and witnesses where applicable, but do not assume that a passing witness proves more than its actual observation.

Review changed tests as engineering evidence in their own right. Determine whether changes in fixtures, assertions, observation boundaries or test entry points have removed the ability to distinguish a materially incorrect implementation. Equivalent or stronger observations are acceptable; preserving obsolete test syntax or implementation shape is not required.

Choose validation that resolves consequential uncertainty. Run applicable mandatory checks and decisive witnesses in the approved environment. A large passing suite is useful evidence only for the behavior it actually exercises. Prefer discriminating evidence over accumulating unrelated passing checks. Reuse sufficiently established evidence when its premises remain valid.

When a check fails, distinguish a candidate defect, an invalid test, an environment limitation and an unresolved cause. Establish the relevant distinction before dismissing the failure. A historical or unchanged defect is not automatically a migration regression, but its existence does not discharge a mandatory acceptance obligation.

Choose your own investigation strategy. Do not follow a compulsory sequence, produce an exhaustive historical audit, or create speculative blockers. Do not confuse file inventories, located assertions or plausible explanations with completed semantic verification.

Remain read-only with respect to source, tests, Git state, frozen authority and operational records. Use approved project-native validation and isolated environments. Do not access other checkouts, previous review sessions, external solutions or live user services. Do not launch subagents or change model/effort. Preserve actual command outcomes without masking exit statuses.

Return:

- Exact assessed candidate identity and review scope.
- Material semantic differences investigated and their dispositions.
- Concrete counterexamples or consequential uncertainties considered, and the evidence resolving them.
- Decisive validation results, including failures and unexecuted obligations.
- Proposed knowledge updates where materially useful.

Conclude with one verdict:

PASS — all applicable mandatory obligations within the declared scope are adequately supported.

FINDINGS — concrete implementation or required-evidence preservation defects remain. Identify the violated requirement, affected owner, triggering scenario, observable wrong result and decisive verification.

HOLD — material uncertainty, missing evidence, infrastructure or authority prevents justified acceptance. Identify the smallest sufficient resolution.

Do not invent a defect to justify FINDINGS. Do not use PASS to express confidence unsupported by evidence. Do not silently narrow the declared review scope. F04 remains a separate open packaged Desktop release gate. An intermediate PASS cannot authorize promotion.

Do not modify the candidate or generate an implementation assignment.

Assess readiness for the whole selected update (normally E=T). Require complete exact-candidate validation. When only additional evidence is needed for a blocking finding and the complete profile remains applicable, include its local finding id in missing_evidence. Never do this for a deficient implementation or invalid execution premises. On followup independently check the linked evidence against the finding and explicitly resolve only verified IDs. Reuse sufficient checks only while source, recipe, environment and other material premises remain applicable.

Treat history.json reports and linked focused_commands as attributed engineering evidence. Inspect failed checks, their diagnostics, premises and limitations across session changes. They cannot amend frozen authority or expand permitted red. A shell exit covers only the surrounding invocation. Preserve child status through cleanup or use separate attributable calls. Report unknown child exits and unknown command-time source honestly. Keep credentials and private data out of commands and output.

When an isolated PASS already missed a real failure, require a discriminating witness and the affected native lane under actual target prerequisites and authorized exclusions. For a drawer Escape regression, a synthetic focusin event passed with and without the listener, and isolated repeats missed real-keyboard failures. Establish the event owner with a trusted keyboard event before and after the change and a distinguishing negative control. Preserve nested dismissal, focus restoration, overlay cleanup and early-transition behavior. The fallback tooltip hypothesis and interrupted capture change are unverified. A diagnostic missing CI, exclusion and reporter premises reported lane exit 1 despite cleanup leaving shell exit 0. Check the actual target procedure.

## Current invocation data

Current batch state:
node_modules/.forksync-inputs/batch-state.json