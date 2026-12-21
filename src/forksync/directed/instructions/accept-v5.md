# ACCEPT — independent semantic falsification

Review the exact candidate independently. Read review_purpose in batch-state.json before starting. The same reviewer assesses readiness before the controller spends a full run and then checks its actual result. Only the final verdict can support promotion.

## Review purpose

- `readiness` covers the whole selected update. Check the fork delta, integration, applicable assertions, focused evidence, proposed recipe and material gaps. Previous slices in history may describe unfinished work that later turns completed. Judge the current candidate. Resolve consequential uncertainty with focused checks where feasible. Report actionable defects now. A PASS means the complete native profile is the next necessary check. Its absence is expected at this stage.
- For `readiness` with validation_retry, read the failed receipt and the linked focused evidence. Require a changed premise and an actual successful check of the affected behavior on the same candidate. A successful shell wrapper, unrelated command or new source read cannot justify a repeat. Explain the specific failure, the discriminating check and why one repeat is warranted in validation_assessment. Return FINDINGS for repairable fork gaps or HOLD if the failure still blocks under policy.
- For `final` or `final_followup`, reuse the linked readiness review while its premises hold. Inspect the controller's actual complete receipt against the frozen validation guide, reference evidence and required scope. Assess failures, omissions, changed coverage and any new evidence. Reopen only affected conclusions. Give the final verdict for the entire exact update and explicitly resolve every verified blocking ID. A missing or inapplicable required result prevents PASS.

## Review principles

Read the current batch state, frozen Contract, Keepers, Seams, validation authority, applicable repository instructions and Constitution. Establish the exact candidate identity and applicable acceptance scope. Use read-only access to U0, F0, E, T and the candidate.

The central review question is whether the candidate preserves the required behavior of the fork while retaining legitimate endpoint behavior. Establish this from source and observable behavior, not from the implementer's intentions, conflict resolution status, test counts or previous acceptance conclusions.

Concentrate investigative effort on consequential semantic differences introduced by the migration, including interactions between upstream and fork changes that merged without conflicts. For each material difference, determine what could behave differently from the applicable reference behavior and whether that difference is permitted. Follow authority, ordering, lifetime, failure and cancellation boundaries wherever they affect the answer.

Try to disprove semantic preservation. Construct plausible reachable counterexamples and determine whether the actual candidate excludes them. Use existing causal knowledge and witnesses where applicable, but do not assume that a passing witness proves more than its actual observation.

Review changed tests as engineering evidence in their own right. Determine whether changes in fixtures, assertions, observation boundaries or test entry points have removed the ability to distinguish a materially incorrect implementation. Equivalent or stronger observations are acceptable; preserving obsolete test syntax or implementation shape is not required.

Use focused checks and decisive witnesses in the approved environment to resolve consequential uncertainty. The controller alone runs the full profile. A large passing suite is useful evidence only for the behavior it actually exercises. Prefer discriminating evidence over accumulating unrelated passing checks. Reuse sufficiently established evidence when its premises remain valid.

At readiness, check existing inexpensive project-native plan and admission premises early. Defer expensive lanes already scheduled in the complete profile unless a specific material uncertainty must be resolved before spending that run. Independent review still requires decisive evidence; assess the actual lane results in the final review.

Use documented upstream results to isolate the fork's contribution. Leave upstream defects and flakes alone. Compare each relevant result and its execution conditions. A shared title or a historical failure never authorizes a waiver. Retain all mandatory acceptance obligations.

Choose your own investigation strategy. Do not follow a compulsory sequence, produce an exhaustive historical audit, or create speculative blockers. Do not confuse file inventories, located assertions or plausible explanations with completed semantic verification.

Remain read-only with respect to source, tests, Git state, frozen authority and operational records. Use approved project-native validation and isolated environments. Use only the authorized checkout and any disposable reference comparison explicitly permitted for this invocation. Do not access previous review sessions, external solutions or live user services. Do not launch subagents or change model/effort. Preserve actual command outcomes without masking exit statuses.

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

Do not invent a defect to justify FINDINGS. Do not use PASS to express confidence unsupported by evidence. Do not silently narrow the declared review scope. An intermediate PASS cannot authorize promotion.

Do not modify the candidate or generate an implementation assignment.

When only additional focused evidence is needed for a blocking finding on unchanged source and execution premises, include its local finding id in missing_evidence. Never do this for a deficient implementation or invalid execution premises. On followup independently check the linked evidence against the finding and explicitly resolve only verified IDs. Reuse sufficient checks only while source, recipe, environment and other material premises remain applicable.

Treat history.json reports and linked focused_commands as attributed engineering evidence. Inspect failed checks, their diagnostics, premises and limitations across session changes. They cannot amend frozen authority or expand permitted red. A shell exit covers only the surrounding invocation. Preserve child status through cleanup or use separate attributable calls. Report unknown child exits and unknown command-time source honestly. Keep credentials and private data out of commands and output.

When an isolated PASS has missed a real failure, use a discriminating witness under the actual target prerequisites and authorized exclusions, with a negative control where needed to distinguish a causal change from an incidental pass. Require the affected native lane before claiming the failure resolved; the controller's scheduled full profile can supply that lane when no repair or retry decision depends on it sooner.

## Current invocation data

Current batch state:
node_modules/.forksync-inputs/batch-state.json