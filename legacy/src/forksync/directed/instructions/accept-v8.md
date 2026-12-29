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

Compare the actual tracked knowledge_paths with frozen Keepers and Seams, source and decisive controls. Reject weakened obligations. Read proposals when present as untrusted leads, grouping equivalent lessons by judgment. For each disposition explain applied (cite changed passage and evidence), covered (cite accurate passage), rejected (why unsupported), or deferred (optional only, reason and next trigger). A missing material update, including your own late discovery, needs a blocking FINDINGS repair. Never edit. Reuse applicable readiness conclusions on the exact tree.

For a finding put trigger and observable consequence in evidence. Specify the smallest decisive verification. Add "runtime":true when closure depends on execution. When the project already emits stable, distinctive success lines, include them verbatim in an observations array on that finding, one per required control. Include negative controls. Check the actual producer and assertions first. Never pin a generic success message, counters without context, changing text or a guessed format.

Pin operations on the runtime finding when the applicable checks are known. Where ownership or checks must change, keep the behavioral controls and let IMPLEMENT supply the missing operations during repair.

Use operations to identify the project checks before closure. Example: [{"command":"python3 check.py","workdir":"client"},{"command":"python3 check.py --only refusal","workdir":"client","controls":[2]},{"lane":"unit"}]. Each entry names one direct foreground command (workdir defaults to checkout root) or one exact full-profile command ID. List only verified alternatives, including combined or isolated checks where applicable. Limit a check to specific observations with controls (positions starting at 1). Omission means all. Verify the actual producer and wrapper status. A guide, previous log or unrelated command with the right text proves nothing.

On PASS answer the original decisive_verification. Use candidate for source proof. For a runtime finding read its observations and sources in resolution_bases. Verify that every expected line actually distinguishes the required effect, including controls proposed by IMPLEMENT. Reject misleading or inadequate targets. Use current for direct checks you run here, a listed W key for an earlier check, or lane:<exact command id> for a completed profile command. Each expected line must occur verbatim in its selected output. For example {"basis":"current","explanation":"<why the observed effects settle the finding>"}. For mixed evidence use one source per line in order, e.g. ["lane:unit","current"]. Never supply your own expected lines at closure.

Only the frozen operations in resolution_bases qualify. Run commands separately with the listed workdir. Address failures and contradictory evidence even if one check passed. If observations or operations are empty, use the evidence-only handoff below for IMPLEMENT to identify the project results and run the checks. Inspect the command, source, environment, actual child outcome, limitations and whether the effect distinguishes the broken behavior. Require the affected native lane when an isolated check missed a failure. Reject unrelated, masked, interrupted or stale runs.

Obtain missing observations directly in this review whenever feasible. Use the string basis scheduled only at readiness for an identified lane that can supply the controls later. It defers the question. Verify actual execution at final and supply focused evidence for any gap. Compilation, preflight and aggregate counts cannot demonstrate runtime behavior. If only evidence is missing, return FINDINGS with the existing open ref in missing_evidence, or the local id for a new finding. Use ordinary findings for required edits. Recheck the linked followup. HOLD on unresolved premises or repetition.

Use history.json for earlier reports, focused_commands, failures and limitations. Prefer direct foreground checks. Preserve raw child exits through cleanup. A shell zero can mask failure. Report unknown exits and command-time source honestly. Keep credentials and private data out of inputs and output. Neither role may expand permitted red.

## Current invocation data

Current batch state:
node_modules/.forksync-inputs/batch-state.json