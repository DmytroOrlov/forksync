# Independent product and architecture review

22 December 2026 · [Reviewed revision `ad71d493`](https://github.com/DmytroOrlov/forksync/commit/ad71d49395db43d1ee993e248583a009bb4a015f) · [Current roadmap](../docs/directed-roadmap.md) · [Incident evidence](../docs/writer-admission-2026-12-22.md)

**Scope.** The reviewer inspected the repository, Git history, tests and migration records. The experiments below come from those records. The reviewer ran no tests or migrations and changed no software. This edited record preserves the reviewer's recommendations and counterarguments. It does not approve implementation, relax a frozen contract or establish readiness for another migration.

**Question.** Does ForkSync lose sight of an affordable, autonomous fork update when a local obstacle becomes a general mechanism and subsequent reviews check only compliance with that mechanism?

[Findings](#1-what-explains-the-repeated-failures) · [Product evidence](#2-what-the-migrations-actually-establish) · [Proposed architecture](#3-the-smallest-coherent-architecture) · [Alternatives](#7-repair-replace-the-core-or-rebuild) · [Proposed assignment](#8-the-next-engineering-assignment) · [Success measure](#9-how-i-would-judge-progress-toward-99)

## Recommendation

**Keep ForkSync as a directed maintenance product. Replace its orchestration core incrementally, retaining the proven Git, persistence, execution and recovery mechanisms.**

One approved update should involve two engineering roles, project-native validation and controller-owned delivery of the operator-selected Git history.

Simplify model reports and leave engineering judgment with the reviewers. Remove competing authorization paths and redundant state. Isolate historical recovery procedures and assumptions specific to OpenCode.

**The next engineering assignment should be to replace prompt admission and reconciliation with one authoritative operation that works across normal execution, interruption and recovery.** It must eliminate the demonstrated unsafe dispatch, tolerate safely recoverable transient activity without human intervention, and preserve the operator's ordinary OpenCode usage. Complete this through the existing public workflow, using unchanged OpenCode.

Then prioritize functional history delivery. Another successful single-commit migration would still leave recurring manual product work.

I would reject both a complete rewrite and another open-ended cycle of controller hardening.

## 1. What explains the repeated failures

**The project has repeatedly lost sight of the product outcome during decomposition.** Two other problems also explain failures.

ForkSync keeps trying to encode engineering judgment in controller checks while several call sites independently decide the same mechanical permission.

| Problem | Repository evidence | Consequence |
|---|---|---|
| Unnecessary requirements | Historical assignment planning, validation inventories, credential copying, settings transfer and profile exclusivity | Engineering effort creates obligations that the original product didn't need |
| Inconsistent mechanical authority | The latest writer-admission defect, previous decision-finality and validation-launch defects | Additional checks coexist without establishing one reliable permission to act |
| Insufficient semantic verification | Accepted migrations subsequently required behavioral repairs | A mechanically correct controller can still deliver an incorrect fork |

The [decision retrospective](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/design-history/forksync-decision-retrospective-2026-12-11.md) provides particularly strong evidence for the first problem. D11–D12 describe a proposed validation protocol, its rejection, and the subsequent attempt to reconstruct substantially the same information through Python AST and framework-specific readers.

The proposed mechanism changed twice while the original burden on the project remained.

Removing that requirement saved a reported 767 lines across implementation and tests. This is a useful precedent for simplifying an existing responsibility.

### Evidence against the diagnosis

I inspected the original directed implementation at `3c41bed` as well as the requested revision. The inconsistent writer-admission decision already existed in the first directed controller.

Since then, 57 commits have touched `directed/controller.py`. The defect survived them.

The defect predates the later growth. Divided ownership is a plausible reason repeated reviews overlooked it.

There is also genuine irreducible complexity. Real observations include background jobs surviving terminal replies, lost acknowledgements, contradictory decisions, incomplete validation, and useful edits surviving failed reports. Removing their safeguards would produce a smaller, less trustworthy product.

Aim for **fewer independent decisions about the same fact** while retaining all necessary evidence.

## 2. What the migrations actually establish

| Migration | Demonstrated outcome | Important limitation |
|---|---|---|
| 10 commits | Independent delivery in 47m03s, five turns, one full validation | Small engineering delta and earlier unsuccessful preparation |
| 16 commits | Useful independent review and repair | Two complete red profiles, no delivery |
| 6,790 commits | Substantial engineering capability, 31 turns, 6h42m recorded active time | Human assistance, six validation attempts, final complete receipt red, subsequently discovered behavioral gaps |
| 290 commits | Independent batch delivery in 49m06s, five turns, one green profile | Earlier failed attempts, missing behavioral witnesses, static-check problems, manual history reconstruction |
| 599 commits | Mechanical draft successfully created | HOLD after 18 seconds before the first prompt was sent |

Sources include the [trial record](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/specs/001-directed-maintenance/research.md#L7), [large migration assessment](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/specs/001-directed-maintenance/research.md#L1058), [latest accepted migration review](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/specs/001-directed-maintenance/research.md#L1585) and [December 22 incident](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/docs/writer-admission-2026-12-22.md).

These trials support five conclusions.

- Affordable models have demonstrated enough engineering capability to justify continuing the product.
- Direct adaptation to the selected target is a viable strategy. Commit count is a poor proxy for difficulty.
- Independent review has demonstrated real value.
- Neither unattended reliability nor semantic preservation has been established consistently.
- The current product does not yet deliver the complete requested output.

The last point matters. Two migrations required manual history reconstruction. Even perfect execution of today's directed specification would leave that work with the operator.

### Economics

The successful 290-commit batch is particularly informative.

| Activity | Time | Share |
|---|---:|---:|
| IMPLEMENT, including tools | 22m57s | 46.7% |
| Independent review, including tools | 4m03s | 8.2% |
| Full validation | 21m37s | 44.0% |
| Other controller work | 29s | 1.0% |

A dramatically smaller Python controller would save very little execution time on this successful path.

The economic justification for simplification is fewer failed attempts, fewer interventions, fewer repeated validations, lower maintenance cost and fewer escaped defects.

The earlier formatting HOLD and subsequent success alone consumed approximately **74 minutes**. Actual provider charges and hands-on operator time remain unknown. The reported zero model cost cannot establish economic sustainability.

[Whole-update measurements](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/specs/001-directed-maintenance/research.md#L1994)

## 3. The smallest coherent architecture

The proposed unit of work is the **wanted update**, including all attempts needed to deliver it. A batch currently shapes a single commit under FR-013.

| Stage | Owner and outcome |
|---|---|
| Approval | The operator authorizes the update. ForkSync freezes inputs, runtime and selected reference history. |
| Draft | Git applies the net fork delta to the selected target. |
| Engineering | IMPLEMENT adapts the fork. ForkSync checkpoints attributable edits. Continue engineering until the whole update is ready. |
| History | Shape the operator-selected functional series and verify the resulting tree. This is proposed functionality. |
| Readiness | Independent ACCEPT reviews the shaped candidate. Material findings return to IMPLEMENT. |
| Validation | Run the approved project procedure on that exact candidate. Repairable failures return to engineering under the frozen policy. |
| Final review | Independent ACCEPT assesses the candidate and evidence. Unresolved findings require repair or a reasoned HOLD. |
| Delivery | ForkSync advances the authorized local Git ref with compare-and-swap. |

After repairs, recheck the shape, readiness and applicability of retained evidence before relying on it again.

Every operation can also produce a bounded HOLD when authority, safety, evidence or engineering capability genuinely prevents continuation.

This preserves the useful part of the [active design](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/docs/v0.2-design.md#L314). The substantial change concerns responsibility and state ownership.

### A. The controller establishes what ran and what may run next

The controller has seven responsibilities.

- Freezing operator choices and exact inputs.
- Preparing Git evidence and retaining reachable source objects.
- Executing authorized operations and recording actual outcomes.
- Establishing writer release and execution identity.
- Preserving checkpoints, outstanding objections and resource consumption.
- Deciding whether another operation is mechanically permissible.
- Advancing the authorized destination once.

It should have no independent opinion about whether a particular architectural adaptation is correct.

### B. IMPLEMENT owns engineering

Give it the original fork delta, target architecture, required behavior, relevant historical knowledge, current checkpoint and unresolved findings.

Let it choose the engineering strategy and useful slice size.

A capable model may finish the adaptation in one invocation. A weaker model may need several checkpoints. Neither should have to satisfy an elaborate planning protocol before doing useful work.

A malformed report must never erase attributable engineering work. An unambiguous representation error should be recoverable locally. A genuinely incomplete judgment may require a bounded new assessment within existing authority.

### C. ACCEPT owns independent semantic judgment

Keep both readiness and final assessment within the existing independent role.

This is one area where I would resist aggressive simplification. In the 290-commit migration, readiness found two actual native HTTP integration defects before full validation. In the sixteen-commit migration, it exposed missing application contexts.

These are valuable outcomes.

The reviewer should concentrate on plausible behavioral regressions, changed owners, lost assertions, evidence gaps and legitimate upstream improvements. It must explicitly resolve consequential objections.

### D. The maintained project owns behavioral evidence

The most important long-term investment is **reusable evidence capable of distinguishing correct behavior from plausible incorrect implementations**.

The large migration illustrates why. Rust AI appeared as a parallel implementation while existing TypeScript owners survived. Some historical paths disappeared entirely. Existing owner references and green checks could therefore coexist with missing functionality.

[OpenCode migration lessons](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/docs/v0.2-experiment/opencode-migration-lessons.md)

ForkSync should provide relevant source comparisons, invoke approved native procedures and preserve their evidence. Independent engineering judgment must determine applicability and equivalence.

The product should accumulate verified lessons in the delivered fork where appropriate. No knowledge-summarization role or target-specific preparation is necessary.

### E. Functional history is part of the delivered product

The current distinction between operational checkpoints and product history is correct. The single-commit delivery assumption leaves recurring work with the operator.

Freeze the operator-selected reference series at approval. Use its commits as the authority for responsibilities, order, complete message bytes, author identity and dates.

Adapt the net delta directly to the target, then reconstruct the functional series from the completed adaptation.

Git can handle unambiguous ownership mechanically. IMPLEMENT can resolve shared files, mixed hunks and new owners. ACCEPT reviews the resulting responsibilities.

The controller would verify the exact series, ancestry, metadata and final tree equality before validation.

The [historical ownership analysis](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/docs/directed-roadmap.md#L248-L274) supports this approach. In the examined reconstruction, 629 of 671 paths retained the same sole historical owner. That is promising evidence for reducing model work, although it establishes no universal ownership rule.

For OpenCode, deliver exactly the selected five commits. Other forks select their own series.

The accepted pair affects the following update. [Promotion](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/controller.py#L2764) records the candidate's immediate parent as the next accepted upstream. [Repeat maintenance](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/config.py#L171-L176) also requires that relationship.

With five commits, the immediate parent is another fork commit. The accepted pair must record the selected upstream endpoint and the **tip of the verified series**.

Reconstruction after acceptance would leave the delivered identity unqualified. Shape first, then validate and accept the actual tip.

## 4. Essential guarantees and accidental requirements

| Preserve | Delete, relax or replace |
|---|---|
| Frozen operator scope and behavioral authority | Mandatory repository document names and layouts |
| Independent execution identity and reviewer judgment | Model repetition of facts the controller already possesses |
| Exact source, command, exit, cleanup and evidence attribution | Generic reconstruction of project test semantics |
| One repository lock and one unresolved external effect | Multiple independently maintained accounts of the current permission |
| Recoverable checkpoints and preserved unknown work | Historical recovery exceptions embedded permanently in the normal loop |
| Explicit resolution of material objections | Formal disposition machinery for every optional knowledge proposal |
| Positive writer reconciliation | Exclusive ownership of the user's entire OpenCode profile |
| Exact final candidate, applicable validation and local CAS | Single-commit delivery as a permanent product constraint |
| Cumulative operator-selected budgets | Arbitrary universal engineering limits or unlimited retries |
| Honest HOLD with actionable diagnostics | Routine operator involvement for safely recoverable transient conditions |

The [Constitution](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/.specify/memory/constitution.md) is largely sound. Its most important instruction is already the first principle. The implementation and review process have repeatedly failed to apply it consistently.

### Essential write ordering

I would preserve the following invariant throughout any restructuring.

1. Acquire the repository lock and establish current authority.
2. Persist the exact intended external effect and expected prior state.
3. Establish positive permission immediately before the effect.
4. Persist the boundary at which external execution becomes possible.
5. Execute once and retain the actual observation.
6. Reconcile the outcome before authorizing dependent work.

A prepared prompt, a possibly dispatched prompt and a completed prompt are genuinely different states. The same applies to validation preparation, possible launch and a known child exit.

For Git promotion, an observed intended new tip permits reconciliation. The original tip requires the full current authorization before a new CAS. A third tip blocks advancement.

The existing [directed store](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/state.py#L256-L311) and [promotion implementation](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/controller.py#L2706) already provide useful foundations.

## 5. What I would remove or replace

These are candidates with different levels of evidence. Only prompt admission belongs in the [next assignment](#8-the-next-engineering-assignment).

The directed implementation contains 9,896 Python lines, including a 3,019-line controller and a 1,304-line results module. Size is useful diagnostic context, but I would establish no line-count target.

### Prompt admission and recovery

The latest incident exposes a precise architectural failure.

- [`ensure_quiet()`](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/native.py#L209) rejects other active sessions.
- [`observe_quiescence()`](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/runtime/session.py#L323) can return when the requested session is idle while its returned `quiescent` property remains false.
- [`Controller.prompt()`](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/controller.py#L1657) stores that result, marks the request possibly sent and submits it without requiring affirmative admission.
- Recovery reconstructs the dispatch from the same retained observation.

The real December 22 attempt stopped before sending at an earlier check. The separate scripted reproduction demonstrated that moving the same negative observation to the final read could permit dispatch and eventual promotion.

These are different outcomes. The evidence does not establish that the user's other active session caused the real stop.

Delete the competing authority. One operation should establish whether this exact prompt may be sent, retain the evidence supporting that decision and enforce its applicability during recovery.

### Model reports

[`results.py`](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/results.py#L121) now manages findings, proposal dispositions, witnesses, operation alternatives, observation lines, resolution bases, command indices, review references and several historical representations.

Since the successful migration revision, that file alone gained a net 401 lines.

Some additions prevent real misattribution. However, the controller is approaching the boundary where it tries to specify a miniature language for behavioral verification.

The repository already demonstrates its limitations. A reviewer can omit the runtime classification, select a weak target or agree with insufficient evidence. Correctly matching a line to an operation does not establish that the relevant assertion was meaningful.

[Runtime evidence experiments](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/docs/directed-roadmap.md#L146)

I would stop expanding this machinery. For new instructions, minimize required output to the decision, actionable findings, outstanding obligations and evidence-backed resolutions. Generate mechanical references from controller-owned facts.

Retain exact execution attribution and existing binding protections where required. Retire representation-specific machinery only when its underlying protection survives a simpler implementation. Preserve frozen historical readers as needed.

### Redundant operational state

Inspect [`finish_turn()`](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/controller.py#L2075), [`drive()`](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/controller.py#L2853) and [`git_step()`](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/gitsteps.py#L153).

- Derive previous role reports from retained turns. `build_invocation()` already does this.
- Reference the final review by its retained turn identity and remove the duplicate mutable copy if all required evidence survives.
- Derive completed validation information from its protected receipt and effect wherever possible.
- Calculate readiness and receipt applicability against exact current premises.
- Separate historical recovery procedures such as `recover_stat_only_hold()` and `recover_instruction_removal()` from ordinary execution.
- Retire obsolete `review_before_validation` and `recipe_evolution` branches when compatibility with outstanding frozen batches permits.

Keep irreducible historical facts, including contradictory observations, charged attempts, launch permissions, explicit amendments, unresolved work and interrupted effects.

A new event-sourcing framework would be unnecessary.

### Support for other projects

The reviewed roadmap understates this product gap.

Five conventions still tie the implementation to its first project.

- [OpenCode-specific documentation and recipe paths](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/first_run.py#L33).
- A mandatory [Spec Kit Constitution](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/config.py#L386-L394).
- An ignored [`node_modules/.forksync-inputs`](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/config.py#L43) location, enforced by [the locator check](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/results.py#L651-L660).
- A [Python validation recipe](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/validation_recipe.py#L77-L110).
- A specific [ZIP, receipt, command and conditional stability-server structure](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/src/forksync/directed/validation.py#L91).

Even the [shared test fixture](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/tests/support/directed_fixture.py#L28) manufactures these assumptions.

Configurable filenames alone do not make this architecture applicable to arbitrary forks.

Keep OpenCode as one supported project configuration. Make the common boundary an operator-approved native invocation, frozen behavioral authority, protected working inputs, actual execution evidence and independently assessed coverage.

A conventional fork with an existing test command should not need to adopt OpenCode's repository conventions or implement a ForkSync reporting protocol.

### Legacy orchestration

The repository still contains the earlier `maintenance.py`, assignment machinery, older store and legacy CLI alongside directed maintenance.

I would stop developing that product path, isolate the shared lock and recovery protections, and retire unused orchestration after accounting for outstanding historical work.

The directed path still depends on the older store for the repository lock and checks for unresolved legacy effects.

## 6. Why repeated independent reviews failed

The reviews have frequently been competent at finding defects within their assigned scope. The scope itself has been the problem.

### They inherited the same premises

The [December 13 retrospective](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/design-history/forksync-decision-retrospective-2026-12-11.md#L114) records three recommendations that changed materially without a new migration. The decisive change was the withdrawal of an inappropriate experimental constraint.

Independent sessions provide limited independence when everyone accepts the same mistaken problem definition.

### They tested the mechanism more thoroughly than the outcome

A persistent busy writer test establishes that an early refusal works. It says little about what happens when activity appears between two consecutive checks.

Likewise, a correct JSON parser establishes that one interpretation is consistent. It does not show that the model discovered a missing compiled implementation.

The [review of `2087cca`](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/specs/001-directed-maintenance/research.md#L1483) is revealing. All twelve previous independent checks passed. Seven new cases exposed failures across five groups.

The recurring error was treating closure of the previous counterexample set as evidence of architectural completeness.

### Successful delivery became a misleading proxy

The 6,790-commit migration demonstrated substantial engineering ability. Its acceptance did not establish complete preservation.

The 290-commit migration demonstrated a successful unattended batch. Its selected profile omitted relevant static checks, some required runtime evidence remained incomplete, and verified architectural knowledge failed to travel with the delivered commit.

Those distinctions should determine whether additional engineering is worthwhile.

### The coordinator repeatedly became part of the product

Manual evidence collection, interpreting HOLDs, supplying context, repairing validation infrastructure and reconstructing history all concealed real product costs.

A controller that requires an experienced external coordinator to finish ordinary updates has failed the autonomy objective, even when every individual decision is defensible.

## 7. Repair, replace the core, or rebuild?

| Option | Strongest argument | Main risk | Decision |
|---|---|---|---|
| Continue repairing | Lowest immediate disruption. Existing machinery has delivered real updates. | Every correction can add another path, state and interaction. | Appropriate for isolated defects with genuinely local ownership. |
| Incrementally replace the orchestration core | Removes competing decisions while retaining proven effects, evidence and recovery. | Can become an elaborate second engine if poorly scoped. | **Recommended.** |
| Rebuild the product | Opportunity to design around arbitrary forks and functional history from the beginning. | Relearns native execution, Git identity, recovery and semantic failure lessons at substantial cost. | Reject for now. |

The distinction between repair and replacement is important.

I would replace a complete responsibility when its existing implementation has multiple competing owners. I would keep a working mechanism when one correction restores its invariant.

I would not authorize a parallel controller, universal state machine, new journal or wholesale conversion to a different architecture.

### Strongest counterargument

Perhaps the current architecture is fundamentally adequate, and reliability primarily depends on better project validation and model performance.

There is substantial evidence for this position. Controller overhead is small. Independent readiness has found meaningful defects. The strongest semantic failures would survive a perfectly implemented controller.

That is exactly why I would limit core replacement to demonstrated structural problems. Improving Python architecture alone will never establish 99% useful autonomy.

## 8. The next engineering assignment

> **Make an approved directed update proceed safely through ordinary concurrent OpenCode activity and recoverable prompt interruptions without requiring an operator to coordinate dispatch.**
>
> Replace the competing prompt-admission decisions with one authoritative implementation shared by ordinary execution and recovery. Preserve the existing runtime, Git, journal, validation and promotion mechanisms. Remove superseded decision paths in the same change.
>
> Establish safety from the authorized checkout, owned service, session and descendant activity, protected workspace, exact prompt, prior decisions and applicable budgets. Preserve normal user OpenCode activity outside ForkSync's ownership.
>
> Automatically reobserve safely recoverable transient conditions within the original allowance. Preserve the exact pending request and consumption. An unresolved writer, contradictory evidence or ambiguous dispatch remains a protected HOLD.
>
> Demonstrate the complete behavior through the public controller using disposable repositories, real Git and SQLite, and the unchanged native OpenCode executable with an isolated local scripted provider. No migration, paid model call, maintained-fork modification or new OpenCode protocol is required.

### Definition of done

| Scenario | Required outcome |
|---|---|
| Clean operation | Existing successful path completes with no additional mandatory turns or validation |
| Transient activity with established release | Same invocation continues automatically, sending the original prompt once |
| Negative final observation | No unauthorized POST, validation or promotion |
| Persistent or unexplained activity | Bounded HOLD with protected work and decisive diagnostic evidence |
| Lost acknowledgement | Reconcile the original request without replay |
| Previously recorded negative admission | Preserve and reconcile the evidence without granting dependent authority |
| Ordinary activity on another service | User work remains usable |
| Interruption around dispatch | Restart preserves the distinction between unsent and possibly sent |

Apply these cases across IMPLEMENT, readiness and final review. Observe actual outbound requests and resulting refs. Include a counterexample that defeats the proposed solution.

A simple final boolean guard is insufficient. The [existing recovery experiment](https://github.com/DmytroOrlov/forksync/blob/ad71d49395db43d1ee993e248583a009bb4a015f/docs/writer-admission-2026-12-22.md#L70) already demonstrates why. Conversely, observing an active peer disappear cannot by itself prove that it left no writes or descendants.

The implementation agent should explain any remaining native observation limitation and stop there. No requirement to make every hypothetical failure automatically recoverable.

The defect affects permission to send every model request. Fixing it is a prerequisite for trusting subsequent product experiments. It also provides a small, meaningful test of whether responsibility replacement can reduce complexity.

I would explicitly exclude the roadmap's wider architecture comparison, endpoint research, further result-schema expansion and history implementation from this assignment.

## 9. How I would judge progress toward 99%

Use one denominator throughout the product's development.

**An approved wanted update counts as autonomously successful when it delivers the required, independently accepted local result and selected history without further human coordination or repair.**

Count every attempt against that update. Preserve subsequent behavioral discoveries against its original outcome.

Use existing records to measure four outcomes.

1. Correct autonomous deliveries.
2. Escaped behavioral defects and unresolved evidence gaps.
3. Total operator hands-on time.
4. Total model and validation consumption, including failed attempts.

Keep assisted completion and safe HOLD visible as distinct outcomes. Never improve the autonomy statistic by weakening acceptance.

The next substantial product milestone after dispatch correction should be an update that delivers the operator-selected functional series, preserves verified knowledge across a fresh clone, and needs no manual reconstruction. A separate conventional fork should establish whether the claimed generic architecture actually works.

**The central recommendation is to reduce the number of things ForkSync must understand.** Let Git establish source and history, OpenCode perform engineering, projects establish observable behavior, independent review judge preservation, and the controller establish exactly what happened and what may safely happen next.

That division is sufficiently small to maintain and sufficiently strong to pursue the actual product.
