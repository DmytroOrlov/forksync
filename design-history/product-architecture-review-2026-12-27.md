# ForkSync independent product and architecture review

**Reviewed revision** [40c67fd](https://github.com/DmytroOrlov/forksync/tree/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef)  
**Review date** 27 December 2026  
**Decision** Retain the durable Scala delivery core. Replace the boundary between authorized engineering work, the coding runtime and project-owned operations. Do not start another controller rewrite.

The original blind design remains unchanged. This review identifies where the evidence changes my recommendation.

## 1. Executive conclusion

ForkSync has demonstrated something valuable. It can take substantial, genuinely difficult engineering work through independent review, repair, validation and conditional local delivery. It has also demonstrated that it can preserve work through failures that would make an ordinary coding-assistant session difficult to recover safely.

It has yet to demonstrate that a maintainer can routinely select an upstream target, approve the work, return to their own work and receive the desired result without coordinating the intervening engineering.

The most consequential discovery is that **a perfectly compliant engineering agent can be unable to complete an approved update from the moment the approval is recorded**.

The latest OpenCode migration provides a concrete example. The approved generation operation could regenerate Client outputs. A different, already-conflicted generated file belonged to Core. Its legitimate generator was outside that operation. The agent was instructed against manually merging generated files. The engineering capability required for completion was absent before the first paid engineering turn.

The Desktop editing failure was different. The necessary transformation was expressible through an available tool, although inconveniently. A controlled execution demonstrated it. The live model failed to construct the matching argument.

Those failures need different remedies. Treating both as evidence that the controller needs another general mechanism would repeat the design mistake this review was asked to investigate.

My recommendation is to put the product's remaining engineering effort into making an approved update **executable, independently verifiable and recoverable as a whole**. Preserve the protections whose removal has already produced concrete counterexamples. Remove duplicated interpretation and unnecessary representation work.

I would continue development. I would not yet authorize autonomous weekly delivery on the strength of the available evidence.

---

## 2. Scope, independence and evidentiary limits

I treated the product revision and the later [review assignment](https://github.com/DmytroOrlov/forksync/tree/9a2e478a6e563b0529eaa217441126d91a3b052f/docs/reviews/2026-12-27) as separate revisions.

I followed the requested order.

1. Read the brief, repository instructions, charter, product obligations, current contracts and implementation.
2. Inspected the Scala and Python paths, actual packaged instructions, permission rules, tests and external runtime sources.
3. Recorded predictions before opening `03-evidence.md`.
4. Examined the selected trials, historical decisions and competing explanations. Performed independent source and offline checks.
5. Developed my own conclusions about Figure 1.
6. Opened `04-prior-claims.md` and challenged those interpretations.

There was some unavoidable early exposure. The product sections of `docs/v0.2-design.md` and the specification's qualification material mention successful and assisted updates, admission problems and knowledge publication. One historical note in the operation contract mentioned stale scope. These affected what I knew before prediction. I kept the original blind memo separate throughout.

I verified the Git blob identities of all **381 manifest-listed files**, comprising 261 reviewed-revision files and 120 historical or external references. I inspected the implementation across its major operations and selected tests and historical sources in depth. This was not a line-by-line audit of every file.

I also retrieved additional pinned OpenCode source files to check actual project obligations, intermediate commits and implementation details absent from the packet.

In this report:

- **Recorded** means an observation in a dated trial or qualification record.
- **Reproduced** means a result I obtained independently in disposable offline work.
- **Derived** means a consequence of inspected code or policy.
- **Unknown** means the available evidence cannot settle it.

I did not run ForkSync, perform a migration, use Persistent mode, invoke a live model through the product, modify a user project or alter previous runs.

The principal limitations are the absence of private journals, original approvals, complete live transcripts, original provider requests, installed runtime images and complete validation archives. I could inspect the accepted `77c811b` source, but could not retrieve the earlier `dd61e047` candidate through the available GitHub source reader. The environment also did not provide the supported macOS arm64/GraalVM qualification platform. I distinguish historical test execution from my independent component probes accordingly.

## 3. Predictions recorded before the trial evidence

**27 December 2026 — recorded before opening `03-evidence.md` or `04-prior-claims.md`.**

| Prediction | Evidence that would reverse it | Subsequent assessment |
|---|---|---|
| ForkSync should outperform my blind proposal at preserving uncertain effects and recovering interrupted work. Its whole-delta integration and history projection should also reduce unnecessary replay. | A matched direct approach with equivalent recovery and history guarantees at lower cost, or evidence of duplicate effects and lost work despite those mechanisms. | Supported for several important failure classes. Comparative total cost remains open. |
| A valid prepared update should first encounter missing engineering capabilities, inaccessible evidence or a mismatch between the approved tools and required operations. | A substantial cold migration completing with the same restricted approvals and no intervention. | Strongly supported by the generation and verification boundaries. The first chronological stop need not be the most fundamental obstacle. |
| History reconstruction or report representation could strand otherwise useful work. | Reliable automatic delivery of absorbed, moved and mixed responsibilities without invented changes or operator reconstruction. | Supported by historical failures and current representational limits. |
| The most expensive hidden failure would be silent semantic drift through a moved or parallel owner, or a weakened negative test. | Repeated independent mutation and behavioral checks demonstrating preservation, with later costs concentrated elsewhere. | Supported as a real risk. The evidence does not establish that it dominates total spending. |

My initial success unit was the complete wanted update, including abandoned attempts and later repairs. I retained that definition.

---

## 4. Reconstructing the product from the user's side

### 4.1 What the maintainer actually buys

The desired outcome is an independently checked local fork at a chosen upstream revision. The user cares about behavior, legitimate upstream improvements, reviewable history, their own attention, the original work and the approved expenditure.

Several current requirements are implementation or project choices.

| User requirement | Current implementation choice |
|---|---|
| Select an upstream target | A local Git object, an admissible merge base and a dedicated ordinary clone |
| Authorize bounded engineering | A frozen OpenCode executable, profile, model, permissions, environment and several independent resource limits |
| Preserve fork behavior | Tracked Contract, Keepers, Seams, Constitution, validation guide and recipe |
| Obtain independently checked delivery | Separate OpenCode sessions using the same selected model, readiness review, full recipe and final review |
| Preserve reviewable history | A nonempty commit for every selected historical slot, unless an alternative series was explicitly selected |
| Return to other work | Exclusive checkout ownership, private writer service, process reconciliation and sufficient local machine capacity |

Most of these choices are defensible. Their cumulative cost determines whether the product serves the user.

### 4.2 First use

I traced the public Scala path through [README.md](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/README.md#L169-L431), `ForkSync.scala`, `DraftCli.scala`, `DraftController.prepare`, `DraftGit.select` and `DeliveryApproval.select`.

A genuinely prepared first use requires the following work.

1. Obtain or build the supported executable. The documented native build uses macOS arm64, GraalVM 25 and sbt.
2. Make a separate clean clone, bring the desired upstream objects into it and establish the correct fork source branch and base.
3. Supply the tracked project knowledge and recipe, including a free, ignored `node_modules/.forksync-inputs/` location.
4. Maintain a separately installed, trusted OpenCode executable, working provider credentials, existing profile/database and Python interpreter.
5. Prepare dependencies, tools, caches, disk capacity and process visibility.
6. Decide which project checks, public diagnostics, comparisons and generation operations to authorize.
7. Review the resolved target, selected series, destination, authority and limits.

The interface makes the target selection pleasantly small once these premises hold.

With terminal input, `forksync-scala run --target COMMIT` proposes delivery. Redirected input defaults to preparation unless the delivery mode is explicitly selected. Draft-only and single-IMPLEMENT approvals cannot later become delivery approvals through `resume`.

That last distinction is good. A user who approves inspection has not approved a migration.

The expensive preparation becomes especially apparent in the actual maintained project's [validation guide at F0](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/docs/fork/validation.md#L23-L66).

It requires working dependencies to be provisioned outside an active invocation. The disposable full validation cannot provision the engineering checkout. The guide also specifies Bash, Bun, Node, Rust tooling, cache and environment requirements. Several operations remain explicitly operator-owned.

The four principal fork documents alone contain approximately **19,400 whitespace-separated words and 152,000 characters** in the inspected source. The validation recipe adds roughly 78,000 characters. These are maintained engineering artifacts. They are also substantial inputs that someone must keep accurate.

A prepared Git repository and access to a coding assistant do not, on their own, provide this integration.

### 4.3 Ordinary successful update

Assume a prepared fork, a small upstream change, no unavailable operation and an adequate budget.

ForkSync should do the following.

**Preparation.** Resolve F0, the current fork, U0, the selected common upstream base, and E, the desired endpoint. Approve the complete plan. Persist it alongside the first effect intent in the repository's private SQLite journal.

**Draft.** Create or verify the local destination at F0. Apply the whole fork delta to E using Git's merge machinery. Retain the original merge tree, stages and messages. Restore the frozen governing paths from F0. Activate checkpoint zero on a separate work branch.

A clean Git index at this stage can still contain files with conflict markers.

**Engineering.** Supply the actual draft, historical changes, frozen authority, previous observations and outstanding findings to IMPLEMENT. Preserve attributable edits as provisional commits. Allow useful continuation within the approved limits.

**History.** Construct the requested series above E. Preserve author headers and raw messages, verify the connected chain and final tree, and expose every actual parent-to-child diff to the independent reviewer.

**Verification.** ACCEPT first judges readiness. After readiness passes, run the exact shaped candidate's recipe. Final ACCEPT assesses the actual evidence and the outstanding findings.

**Delivery.** Recheck the approved identity, exact series, receipt, accepted decision, writer release and destination. Conditionally update the local destination from F0 to the accepted tip. Return the checkout to that branch.

The successful return is a local Git result with retained evidence. It does not publish or install the application. A separately required packaged Desktop qualification remains separate.

This is a sound ordinary journey. Its main implementation is in [DeliveryRun.scala](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/src/main/scala/forksync/DeliveryRun.scala), `Delivery.operation`, `Series.scala` and `Admission.install`.

### 4.4 What happens next week

The repeat path is more restricted than the first-use description might suggest.

`DraftJournal.predecessor` requires a completed, accepted and returned Scala delivery in the same repository identity. `DraftGit.select` requires the current branch and tip to match the returned destination and accepted predecessor. The previous endpoint becomes the next upstream base.

This supports a valuable ordinary case. A second update can reuse the actual accepted pair, series references and prior receipt without rebuilding them manually.

It also creates a practical discontinuity. A maintainer who makes ordinary product commits after delivery has changed the baseline. The existing journal no longer represents that exact pair. The user must establish a new authoritative baseline through the appropriate fresh-checkout procedure.

Configuration reuse is incomplete. `DeliveryApproval.select` retains some previous caps and direct focused commands. Public tool bindings, recipe commands, diagnostic disclosure, upstream comparisons and generation settings come from the new environment.

That distinction is reasonable for authorization. Reconstructing the same configuration by hand each week is avoidable.

I would preserve fresh approval while presenting the last reviewed project configuration, its changed inputs and the permissions that need renewed confirmation.

### 4.5 The laptop and the budget

Default Scala delivery settings include:

| Limit | Meaning |
|---|---|
| 120 seconds | Admission and quiescence allowance |
| 3,600 seconds | Turn allowance |
| 16 reservations | Model turns, potentially containing multiple paid requests |
| Two full validations | Default maximum, reduced to one in the selected recent trials |
| 7,200 seconds | Full validation timeout |
| 18,000 seconds | Five hours of approved active time |

The foreground tool wait for newly approved focused commands can be 600,000 milliseconds. Individual runtime HTTP requests have separate limits.

A 255-second model turn therefore does not demonstrate a violation of the 120-second quiescence setting. Neither does that setting guarantee timely recovery from silent model behavior.

The active-time policy conservatively charges uncertain intervals. `Draft.launchLimit` reserves capacity for a later review before launching a full run. `repairLimit` prevents futile repair after the last red validation allowance is spent.

These are useful expenditure controls. They do not provide a monetary ceiling or guarantee that the laptop remains comfortable to use.

The [Scala qualification measurements](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/docs/scala-qualification.md#L399-L422) record about 361 MiB peak CLI RSS for one native three-commit fixture versus about 527 MiB for a separate JVM execution. Those measurements omit the practical question of simultaneous engineering, native builds, browser tests and the maintainer's own applications under representative load.

My blind memo's approximate four-hour interpretation remains an operating target. The current five-hour default is a different policy. Neither has sufficient whole-update cost evidence behind it.

---

## 5. Reconstructing the product from observable effects

### 5.1 A changed file reaching delivered history

The most instructive example is the Desktop file involved in the two recent trials.

The public delivery command eventually enters `ImplementRun`. `Invocation.scala` prepares protected inputs. `ImplementAuthority` binds the writer identity and policy. `OpenCode.scala` launches the private service.

The actual writer is OpenCode.

Its F0 [model policy](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/packages/core/src/tool/model-policy.ts#L10-L38) hides `edit` and `write` for the relevant GPT models, leaving `patch` among these three editing interfaces. Other models can receive the inverse selection.

I independently executed the policy from F0 and E with the selected model identifiers and reproduced that distinction.

This is a decision by the runtime. An explanation based on a model preferring patches would be premature.

#### Earlier Scala behavior

The earlier controller attempted to establish agreement between native edits and the resulting checkout.

At `66ba632`, `ImplementResult.scala` reconstructed edits from displayed differences. At `a198090`, `NativeEdits.scala` implemented substantial matching behavior independently of the external editor.

This addressed a real risk. An unrelated change can enter a stable terminal snapshot.

It also created a second interpretation of the editor's language. Differences in Unicode normalization, context matching, displayed output and operation semantics could strand legitimate work.

The older Add incident illustrates the consequence.

OpenCode accepted an Add on an existing 797-line file. Its [patch implementation](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/packages/core/src/tool/plugin/patch.ts#L112-L215) treated the Add as starting from empty text. It reported 178 additions. Git observed a deletion of 619 lines.

The controller rejected checkpoint admission after the writer had already finished. The model could no longer correct that turn.

#### Current Scala behavior

The reviewed revision makes a substantial architectural improvement.

The [private observer](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/src/main/resources/observe.mjs#L67-L138) checks the prepared native operation before permission. It checks all destinations together, including prior bytes, modes and whether an Add targets an absent path.

It records an intent tied to the session, assistant and tool call. Completion attaches the observed post-operation fingerprints.

[EditReceipts.scala](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/src/main/scala/forksync/EditReceipts.scala#L33-L107) then checks the inventory and the chain of changes against the exported calls and Git.

`ImplementRun.checkDelta` preserves the old interpretation for frozen approvals. New approvals use the observed-edit contract.

I independently exercised the observer with disposable files and simulated callbacks.

| Probe | Reproduced result |
|---|---|
| A multi-file Add including an existing destination | Rejected before recording permission for the operation |
| A later change inconsistent with the previous observation | Rejected |
| A same-path intervening write inside the observation window | The later bytes can become the observed result |

The third finding is an important trust limit. The observer remains dependent on exclusive ownership and a trusted runtime. It cannot establish the provenance of an indistinguishable concurrent write during its own observation interval.

That is a reasonable boundary for the proposed personal product, provided the premise is explicit.

#### What Python could establish

I checked `implementation_delta` in both the successful [946cf24 Python controller](https://github.com/DmytroOrlov/forksync/blob/946cf241486dd6f4d305ecc36a41e1547c6bc265/src/forksync/directed/controller.py#L1806-L1818) and the reviewed Python implementation, together with `gitsteps.py`.

Python relied on exclusive checkout ownership, protected-path checks and observed terminal Git state. It did not independently replay each native edit.

The recorded differential controls show that this admitted an unreported extra path and an extra trailing newline into checkpoints under deliberately violated ownership assumptions.

These are meaningful counterexamples to simply returning to the Python snapshot model. They do not establish that an actual migration suffered a foreign write.

**Decision:** retain the current observer and checkpoint guards. Let the runtime own editing semantics. Remove the older duplicated interpretation from new execution paths as compatibility obligations expire.

### 5.2 From checkpoint to the requested history

`Series.scala` performs more useful work than I expected from the blind brief.

It can reconstruct connected historical versions directly. Where appropriate, it independently projects each historical prefix against E using an explicit merge base. A conflicting intermediate is not fed into the following projection.

When mechanically established intermediate versions reproduce the final result, model assignments cannot displace them. For ambiguous adapted material, the series can receive whole-file, hunk or individual removed/added-line responsibility assignments.

The implementation verifies raw message and author preservation, sole parents, nonempty slots and the final tree.

#### A decisive reversal

The historical test in [`test_series.py`](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/tests/directed/test_series.py#L466-L542), together with `specs/001-directed-maintenance/testing.md`, provides unusually strong evidence.

On `b44eeb3`, deliberately wrong owner assignments and scripted passing reviewers allowed promotion. The first four commits differed on the sampled paths from the corrected history. The fifth matched.

The correction restored the TLS scripts and fixture to their feature commit. It also placed the utility dependency in slot three and the telemetry export in slot four, reversing their order in the file.

In the complete corrected specimen, 640 of 669 distinct paths had one historical owner. Twenty-nine had several. The corrected mechanism could reconstruct all five trees without assignments.

That is exactly the kind of mechanical work a controller should own.

It also demonstrates why a perfect final tree cannot establish a correct delivered history.

#### The remaining limitation

The final candidate is decomposed principally from the endpoint-to-final delta. A path whose change has disappeared from that delta cannot generally represent a required historical introduction and later removal through final-delta assignments.

Likewise, certain conflicting historical intermediates may need legitimate bytes that appear in neither E nor the final candidate.

Finally, every requested slot must be nonempty.

That is a serious representational constraint for a personal fork whose features will occasionally become redundant upstream.

For the current OpenCode project, the [five-commit contract](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/docs/fork/contract.md#L159-L173) explicitly requires documentation, TLS, resilience, telemetry and the external-directory revert in that order. The controller must respect it. It cannot silently collapse equivalent commits.

For a general product, absorbed responsibilities need an explicit, approved outcome. Fabricating a change merely to keep a historical slot populated would damage the requested history.

### 5.3 A reported validation reaching the actual execution

I traced the full path through `DeliveryRun.validate`, `Admission.charge`, `ValidationRun.execute`, `ValidationRun.receipt`, `Review.dispatch`, `ReviewEvidence.verify` and `DeliveryRun.decision`.

The controller:

- Checks a matching readiness approval for the shaped candidate.
- Records potential launch and charges the allowance before starting the process.
- Executes the protected candidate recipe.
- Retains actual process observations, exit, output and native archive.
- Checks source and recipe identity, command records, logs, cleanup and completion.
- Links the receipt to the exact candidate and review.

The project recipe remains the external owner of the actual checks.

At F0, OpenCode's `script/n.py` performs disposable checkout preparation, locked installation, command selection and native result collection. ForkSync verifies important execution properties and relies on independent review for semantic adequacy.

That division is appropriate.

I independently exercised the reviewed Python archive reader on synthetic in-memory ZIP receipts. I compared the result to the Scala receipt implementation.

| Synthetic receipt change | Python `extract_archive` | Current Scala checks |
|---|---|---|
| Consistent successful receipt | Complete | Compatible with completion |
| Contradictory nonzero command beneath zero receipt | Incomplete | Rejected as successful evidence |
| Explicit timeout | Incomplete | Incomplete |
| Cleanup error | Cleanup unverified | Rejected |
| Interruption flag alone with otherwise consistent success fields | Could still report complete | Prevents completion |
| `test_ok=false` despite nominal success | Could still report complete | Prevents green qualification |
| `log_truncated=true` alone | Could still report complete | Prevents completion |

The Python result concerns this specific extraction function. Other Python readers impose additional checks, especially when using bound runtime evidence. I found no basis for claiming a real false promotion from these probes.

Scala is stronger here.

There is still an unavoidable distinction between a complete execution and sufficient coverage. A self-consistent recipe can omit a relevant check. Even a perfectly verified archive cannot recover an assertion that the recipe never executed.

The later AI static errors on the successful 290-commit migration are an actual example.

### 5.4 Independent review and the limits of evidence

I read the packaged `implement-v8.md` and `accept-v8.md` bodies selected by `build.sbt`, together with the generated invocation material.

Their engineering expectations are generally good. The implementer should follow moved owners, preserve positive and negative witnesses and assess behavior across cancellation, cleanup and lifetime boundaries. ACCEPT should attempt to disprove preservation independently.

The implementation contains useful evidence controls.

`ReviewEvidence.scala` ties runtime findings to specific observations and authorized producers. A contradictory repeat invalidates the relevant evidence. A deferred readiness control requires an applicable planned producer. A report that claims a repair cannot independently close the finding it addresses.

These protections address actual historical mistakes.

They leave two important limitations.

First, the controller can enforce a finding only after somebody identifies it. A reviewer that misses a semantic regression can produce a structurally valid passing decision.

Second, an engineer can perform a meaningful check whose result does not fit the prescribed evidence representation. A project may have reliable assertions and dynamically varying output without stable distinctive success lines. The product should use existing native structured evidence where available and retain honest source and execution attribution where it is not.

I would preserve the distinction between an observed check and a claim about a check. I would reconsider the requirement to transcribe every decisive observation into the same representation.

### 5.5 What passing fixtures actually demonstrate

I inspected the outer Python fixtures that exercise Scala, as well as native and internal controls.

In `test_scala_delivery.py::test_ownership_evidence_and_repeat`, the fixture recipe launches real test subprocesses. One test asserts that trusted input is allowed and bad input refused. Another checks external-directory approval. Both emit the same success text.

Those are useful controls for producer attribution.

The scripted provider also reads the fixture state directly, supplies the correct replacement implementation, chooses the initial wrong responsibilities and later corrects them. The reviewer examines the actual generated diffs, but its decisions are still scripted.

The native control `test_patch_refused_before_any_write_and_corrected_in_same_prompt` constructs the required replacement programmatically. The generation and GPT campaign fixtures similarly supply important decisions.

The inherited-failure comparison fixture produces a width message and a failing exit. Its scripted decision compares the supplied tails. The underlying fixture does not establish that a real model can recognize equivalent root causes across differing systems.

The qualification results establish a functioning mechanical system under controlled answers. They provide far less information about the engineering ability needed to generate those answers.

The reported 163 successful Scala tests and separately passing external-process lock check are important. Their tested native image, identified by SHA-256 beginning `3946fcc9`, came from the implementation over `3d83123` before documentation finalization. I have kept that binary distinct from the review commit.

### 5.6 Interruption and the next authorized action

This is one of ForkSync's strongest areas.

`Admission.submit` places the durable possibly-dispatched marker before the request. Only the live operation that records that transition may perform the submission. A recovered reader cannot issue another request simply because the original result is absent.

`Admission.charge` follows the same principle for validation launch. `Admission.install` handles the old destination, already-promoted destination and unexpected third value separately.

`ImplementRun` records stop requests and cancellation attempts before acting. Writer release, process ownership and session history remain relevant after interruption.

The test suite includes cases for lost acknowledgement, a missing process identity, an archive without an observed wait, interrupted edits, an active descendant and recovery across 13 durable boundaries.

The historical rebooted IMPLEMENT is particularly persuasive. The [16 December record](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/specs/001-directed-maintenance/research.md#L541-L553) records three changed files recovered into one checkpoint, a verified failed terminal turn and no additional dispatch. The dispatch count remained 32. The result remained unfinished.

That is valuable recovery.

The current Scala path nevertheless makes some completed failures practically terminal. `EngineeringTurn.failure` and `DeliveryRun.runTurn` can preserve the failed turn while preventing normal progression. Repeated resume can return the same failure. The README describes circumstances requiring a fresh delivery in a different clone.

A completed failed request with verified writer release, no unknown effects and preserved attributable edits is materially different from an unresolved request.

I would retain the refusal to repeat uncertain effects. I would allow a new, separately identified engineering action at a verified checkpoint when the existing authorization and remaining budget actually cover it. If they do not, the user should be offered the smallest necessary extension of authority.

The current blanket practical consequence of starting another delivery can throw away much of the economic value of the recovery machinery.

---

## 6. The actual engineering interface and its contradictions

### 6.1 What the model can inspect

`DraftGit.initialEvidence` and `Invocation.scala` provide a useful index, batch state, retained history, changes, ordered references and actual candidate diffs.

For current delivery, the standard historical changes use three lines of context. Binary changes are represented by object identities. The endpoint-to-checkpoint delta exposes zero-context boundaries for ownership.

The role can read and search the candidate and protected inputs. Direct access to `.git` is denied. Shell access is absent by default.

The packaged instructions nevertheless ask the roles to inspect relevant exact historical source and assertions, including removed and renamed files, on demand.

The Scala path I traced does not provide a general authorized object reader corresponding to that expectation. Some required historical content will be present in the supplied patches. Other relevant unchanged context or prior binary contents may remain inaccessible.

This is a documentation and capability mismatch with a practical consequence. An otherwise diligent engineer may have to infer a missing historical premise or stop.

The smallest correction would be a read-only view of the already authorized Git objects. Git already owns those bytes.

### 6.2 What the model can execute

The active permission path is in `ImplementAuthority.scala`, `Delivery.scala`, `Focused.scala`, `OpenCode.scala` and `Review.scala`.

Both engineering and review use the same selected model in separate sessions. IMPLEMENT can edit permitted candidate files. ACCEPT is read-only. Focused shell commands must be expressly granted.

The supported command grammar includes limited direct grep and Python scripts and selected invocations through the frozen F0 recipe. The latter include constrained Bun tests, typechecks, Cargo tests and version or plan checks.

Evidence from an editing turn is useful for engineering. Current acceptance rules require stronger attribution on the unchanged shaped candidate. A frozen F0 wrapper can become ineligible for runtime closure when the candidate recipe has changed.

I verified the latter in `Review.qualifying` and the associated `ReviewHistoryTest`.

This is a defensible evidence rule, but the engineer must also have some way to obtain an eligible replacement observation.

### 6.3 An actual obligation that the interface cannot generally fulfill

The maintained project's [native admission guide](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/docs/fork/validation.md#L76-L112) specifies a consequential distinction.

- A completely silent response can recover through a second authenticated request.
- A response that has already supplied headers and part of a promised body must be refused after stalling, leaving the spare response unused.

The witness requires the actual native build and relevant observation harness. Its preparation includes locked builds and linking operations outside the ordinary focused grammar.

The project's `native-admission.rs` fixture checks the request counts and distinguishes a healthy retry from the required refusal.

The historical reversal removed the managed incomplete-body arm. The stall case could then consume the spare response and report success. A simpler closed-socket test still passed.

This is an excellent behavioral discriminator.

I checked the F0 validation recipe's 42-lane inventory. The separate native admission probe is not delivered automatically by that inventory.

Consequently, a maintenance change affecting the relevant native ownership can require an operation that neither role is approved to execute. The guide explicitly reserves unsupported operations to the operator and forbids tunnelling them through test scripts.

Here the honest outcome is a hold.

The user acquires the role of coordinating verification even though the migration may already be correct.

That is a product failure under the user's autonomy objective, including when every mechanical safeguard behaves correctly.

---

## 7. Historical evidence and the 99% ambition

### 7.1 Define the denominator first

I would use one wanted upstream update for one maintained fork as the unit.

The population should consist of consecutive ordinary updates identified in advance, with an explicit definition of the supported project, preparation and target cadence. Large catch-up migrations should remain visible as a separate stratum. A difficult update should never leave the population merely because an obstacle was discovered.

An autonomous success requires the approved behavior and requested history to reach independent local acceptance and delivery without subsequent coordination or repair.

I would preserve the individual batch verdicts inside that record. A failed trial, an assisted recovery and a later successful batch can all belong to one wanted update.

The [trial index](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/specs/001-directed-maintenance/research.md#L7-L26) contains eight named endpoint groups besides earlier experimental work. Three have recorded historical acceptance. None of these selected groups demonstrates every part of the complete unassisted journey under the stricter definition.

That is an evidence statement. It would be statistically inappropriate to convert this selected development history into a production success rate.

### 7.2 The journeys behind the headline outcomes

| Wanted update | Recorded observations | Whole-update interpretation |
|---|---|---|
| Ten commits to `2a8604c` | Earlier preparation gaps, an F0 measurement, failed validation, background work and further stopped attempts. A fresh baseline eventually accepted in 47m03s. | Demonstrates a successful ordinary-looking batch. The previous attempts and operator work remain chargeable. |
| Sixteen commits to `0440877` | 6,924 active seconds, seven turns and two complete red profiles. | Unfinished. The archive also contradicted an engineering summary about a Core failure. |
| `43c6f6d` | A nominally idle session still had a running job. | An important counterexample to trusting terminal session state alone. |
| 6,790 commits to `ac31884` | 24,137.9 active seconds, 23 IMPLEMENT and eight ACCEPT turns, six validations including one partial, final complete receipt red. | Assisted acceptance after operator-supplied comparison evidence. Later behavioral gaps were identified. |
| 290 commits to `9b31adad` | Several earlier stops. A later Python batch delivered in 2,946.1 seconds with two IMPLEMENT and three review turns. | Strong evidence of capable unattended engineering within one batch. Additional repairs and history reconstruction followed. |
| `e143468798` | First prompt unsent after 18.054 seconds. | Failure before engineering. Exact peer attribution at the first rejection remains uncertain. |
| `a258b4aceb` | First prompt unsent after 139.2 seconds. Recorded peer was archived memory maintenance. | Another failure before engineering. Qualification of the previous repair had tested a different proposition. |
| 903 commits to `7a892a11` | Both selected Scala trials stopped before shaping and full validation. | Useful retained work. No delivered result. |

The earlier trials also include assisted delivery and valuable interruption recovery. I have not counted each as another ordinary weekly migration.

### 7.3 The ten-commit success

The helper used by a passing early fixture had supplied preparation that the first operator could not reproduce through the advertised interface. That belongs in the cost record.

The earlier recorded F0 measurement took 1,827.95 seconds. A candidate validation took 1,673.38 seconds and returned red. A later stopped attempt took 4,316.5 active seconds.

The eventual accepted batch at `9c4d9e0` used a fresh fork baseline. It produced `c6b8f73` directly above E in 47m03s.

The four separately reported time components alone total approximately **2h57m**, before other engineering, setup, coordination and later activity. The baselines differed, so this is accumulated recorded work on the wanted update, rather than a single controlled runtime comparison.

The successful batch itself is instructive.

Readiness detected a stale recipe premise after an upstream dependency change. That justified a repair before the full run.

The same readiness turn also spent 541.64 seconds on a parity suite that subsequently ran unchanged for 552.26 seconds during full validation. No decisive uncertainty requiring early execution was recorded.

That represents about nine minutes of potential savings in a 47-minute successful batch. It is a concrete argument for exercising judgment about expensive repetition.

The final profile contained 60 command records, 29 baseline exclusions and two existing scoped omissions. Treating the batch as comprehensive product qualification would overstate what ran.

Source: [research.md, ten-commit observations and acceptance](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/specs/001-directed-maintenance/research.md#L670-L837).

### 7.4 The assisted large migration

The `ac31884` history shows how an ordinary representation problem can become an engineering bottleneck.

IMPLEMENT addressed eleven findings. One identifier had an extra `bd`. Both reviews had an `F2`, so suffix matching would have been unsafe.

The controller preserved the edits and rejected the ambiguous report. A separate stop involved two Git observations disagreeing about a byte-identical touched file.

Preserving the outstanding findings was correct. Making the engineer recover a long identifier or resolve a stat interpretation by hand was avoidable.

The subsequent assisted acceptance took approximately **6h42m of recorded active time**, with a final nonzero TUI result and operator involvement. Later inspection identified missed behavior in native admission, browser selection, event delivery and Rust AI.

The important result is that well-attributed, independently reviewed execution did not eliminate semantic escape.

Source: [research.md, `ac31884`](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/specs/001-directed-maintenance/research.md#L936-L1082).

### 7.5 The strongest successful example

The 290-commit OpenCode update is the strongest evidence against abandoning this product direction.

At `946cf24`, Python handled 1,208 changed upstream paths and twelve draft conflict paths. Ember max produced a candidate. Independent readiness found two HTTP defects. IMPLEMENT repaired them. A second readiness passed, the actual 41-lane profile completed successfully, and final ACCEPT supported delivery of `77c811b`.

I checked the [accepted source](https://github.com/DmytroOrlov/opencode/tree/77c811bea606711c3e7bee712cc48e617cae7b88) and the recorded integration explanation.

The decisive distinction involved a native body-reading path separated from the old common HTTP owner, and an exchange path that had bypassed admission retirement. The accepted source contains the repaired native handling and the admission route.

The historical first candidate was unavailable for my direct comparison. The exact before-and-after defect attribution therefore remains partly dependent on the dated record.

The engineering achievement is substantial.

| Successful batch measure | Recorded value |
|---|---:|
| IMPLEMENT | Approximately 1,377 s |
| Full validation | 1,297.096 s |
| Independent review | Approximately 243 s |
| Other controller work | Approximately 29 s |
| Total | 2,946.1 s |
| Input tokens | 511,533 |
| Output tokens | 53,566 |
| Reasoning tokens | 48,415 |
| Cache-read tokens | 39,522,956 |

The token categories should remain separate. The native cost field reporting zero does not establish a zero monetary cost.

The immediate previous identical-baseline hold consumed 1,486.3 seconds. Together with the successful batch, that establishes at least **4,432.4 seconds**, or approximately 1h14m, of active work. Earlier transport failures and recovery work also belong to the update. Some recorded durations are cumulative, so I would not blindly add them.

The follow-up matters just as much.

- Five AI static errors appeared during pre-push checks. They were subsequently reproduced on F0. The evidence supports a coverage gap, without attributing their introduction to the migration.
- The accepted runtime profile had executed 2,866 AI runtime tests without the omitted static check.
- Additional native and Web behavior work followed.
- History reconstruction produced a different tip.
- The green receipt cannot qualify the later reconstructed history and changed recipe.

The [historical evidence document](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/docs/v0.2-experiment/9b31adad-evidence.md#L7-L38) also records five knowledge proposals whose accepted tracked knowledge hashes remained unchanged. A new clone could not learn the resulting owner changes from that private journal.

This directly reinforces the need for project knowledge that travels with the delivered fork.

### 7.6 A recurrence traced to its original decision

The writer-admission history is unusually revealing.

The original directed implementation already had a strong ownership check followed by a narrower final observation. At historical revisions including `946cf24` and `d6a26a9`, a deliberately negative last admission observation could still be followed by a POST.

The recorded controlled experiment exercised every observation position across IMPLEMENT, readiness and final review. Earlier negative observations stopped execution. The last negative observation in each role reached the provider.

This was a genuine safety defect in the controller.

Changes `7816cc9` and `9d88399` introduced bounded rechecks, durable admission evidence and surviving-job treatment. These changes improved the decision about whether a request could safely be sent.

The next observed target still failed before engineering.

An archived home-memory maintenance session was busy on the private service for longer than the 120-second allowance. The later observation was associated with the exact peer. The earlier case had only temporal correlation at rejection.

The availability failure had a different cause. Activating the engineering runtime could itself start unrelated maintenance.

`1cbebdf` disabled that plugin for the private service. The current `OpenCode.scala` retains the corresponding launch policy. I also examined `test_scala_native_controls.py::test_due_maintenance`, including its independent service and positive control that consumes the same due watermark under a normal launch.

This is a better resolution than increasing a timeout indefinitely. Remove the unrelated work at its owner. Retain positive admission for any unexplained activity that remains.

The historical recurrence and qualification limits are documented in [writer-admission-2026-12-22.md](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/docs/writer-admission-2026-12-22.md).

---

## 8. Independent investigation of the 903-commit update

I treated these trials as two observations of the same starting problem.

| Input | Identity |
|---|---|
| U0 | `9b31adad77abef9b98e00ac0453dd05cc91c4e41` |
| F0 | `4ea53684b85af9b02e7492ddaf79a58c9c859d29` |
| E | `7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0` |
| Installed writer | SHA-256 beginning `bb11a7cc` |
| Initial conflicts | 38 paths, 51 blocks |
| Approved budget | 16 turn reservations and one full validation per trial |

The source checkout under maintenance and the installed engineering executable were separate objects.

### 8.1 What changed between the two runs

| Observation | Earlier | Later |
|---|---:|---:|
| Model | Sol Fast, low | Sol, low |
| Live wall time | 977.525 s | 2,080.587 s |
| Reserved turns | 7 | 11 |
| Retained engineering checkpoints | 6 | 10 |
| Retained paths with markers | 19 | 2 |
| Pending effects | 1 | 0 |
| Full validations | 0 | 0 |
| Final acceptance | None | None |
| Destination | F0 | F0 |

The earlier checkout additionally contained five unstaged changed files. Its working state and retained checkpoint were different.

The later run reconciled all 31 completed patches. It recorded 240 reads, 198 greps, twelve globs, three completed shell calls, three denied shell calls and one patch error.

The first candidate preflight failed on lint. Two subsequent preflights passed, running zero tests. Generation changed seven Client files and removed nine conflict blocks.

Focused Client and AI suites reported 46 and 110 passes. CLI reported thirteen passes and eight failures involving a startup parse error. Core checks did not execute. The evidence cannot establish the complete attribution of the eight CLI failures.

The selected pair consumed **50m58s of live wall time** before preparation and other attempts. Neither reached the point where the five-commit history, validation or final acceptance could be evaluated.

The controller, instructions and model selection changed together. The later run also used more time and turns. The difference in checkpoint counts cannot establish a causal improvement in autonomous completion.

### 8.2 Desktop — measurable mechanical burden

I independently reproduced the three-way comparison with Git 2.56.1, using E, U0 and F0 in that order and the full revision identifiers as labels.

| Reproduced observation | Result |
|---|---:|
| Initially conflicted non-Client paths compared | 31 |
| Conflict blocks | 42 |
| Blocks with one empty arm | 8 |
| Largest marker-inclusive blocks | 619, 300, 113 lines |
| Paths where both arm selections differ from copying the corresponding whole file | 26 |

The last result is especially significant. Simple whole-file replacement would often discard automatically merged material elsewhere in the same file.

For `packages/desktop/crates/session-view/src/lib.rs`, I reproduced the following:

- The merged file contains 797 lines.
- The E arm is empty.
- The F0 arm contains 616 lines.
- The complete region contains 619 lines and 32,526 bytes.
- Selecting the E arm yields 178 lines.
- The result has SHA-256 `3d6a211d043abee8c2e3353a7cc6a62f08424b85efe897fd09147c580831f24e`.

I compared the selected result directly to E. It retained the fork's `pub mod telemetry;` declaration.

I then exercised the relevant F0 [patch parser and matching logic](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/packages/util/src/patch.ts#L313-L383) in isolation using Node and plain-text dependency shims.

A complete exact deletion produced the 178-line result. The constructed patch argument required roughly 33 KB. A shortened synthetic deletion with a mismatching closing boundary failed. A matching prefix-only deletion left part of the file unresolved.

The recorded live proposal described 251 deletions. Its exact bytes were unavailable, so I cannot claim to have reproduced that precise request.

The essential distinction is established. The required result was expressive through the existing interface. The live model had to reproduce a long sequence of already available bytes.

There are other conceivable native strategies, including separate deletion and recreation. They introduce intermediate loss, mode and interruption considerations and still require the replacement content to be produced. A whole-file write also was not among the selected Sol editing tools.

**A correct byte transformation remains only half of this problem.**

I checked the [new Desktop owner](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/desktop/crates/session-view/src/host.rs) against F0.

Governing traits previously present in `lib.rs` have moved. The F0 `TelemetryHost` obligation cannot be established merely by retaining a module declaration. Composer construction also has a separately extracted owner.

A valid engineering result must preserve the new organization, reconnect the applicable fork behavior and verify that the implementation actually compiled and used by the application has the required behavior.

A short conflict choice can remove transcription work. It cannot make that decision.

### 8.3 Core — an authority problem present before engineering

The Core conflict is more consequential.

The saved `packages/core/src/database/migration.gen.ts` conflict contained 89 imports, repeated aliases and an 80-position array.

I extracted and executed the relevant [project renderer](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/script/migration.ts#L213-L221) in isolation, using the sorted module names from the supplied source.

| Registry | Modules | Reproduction |
|---|---:|---|
| U0 | 79 | Original bytes reproduced |
| F0 | 80 | Original bytes reproduced |
| E | 80 | Original bytes reproduced |
| Combined module set | 81 | Distinct rendered result |

The union contains both `compaction_identity` and `clear_env_secret`.

Neither one-sided conflict selection preserves both.

I also checked the actual migration implementations. The fork migration backfills compaction identity using retained or event evidence. The upstream migration empties the retained environment-secret table.

These are substantive behaviors.

#### Could the agent lawfully produce the proper result?

The current [Procedure.scala](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/src/main/scala/forksync/Procedure.scala#L12-L92) binds a single package, a particular generation command, pinned inputs, tools, allowed outputs and stage checks.

The approved package was Client, with 22 allowed outputs.

The project exposes a distinct Core `migration` script. Its [full generator](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/script/migration.ts#L29-L90) can regenerate the registry and schema and conditionally write a new migration and snapshot.

Its `--check` path verifies existing outputs without repairing them.

A writable source path, a model instruction and an authorized executable operation confer different capabilities.

The native editor could physically modify the Core file. The approved instructions prohibited hand-merging generated output. The Client operation could not run Core's generator. The focused command grammar did not supply the required independent operation.

The earliest decisive point was therefore **the formation of the approved work scope**.

The last useful recovery within that approval was to retain valid engineering work, report the exact missing operation and stop before spending resources on an impossible route. Under the current design there was no authorized way to expand that approval through normal continuation.

The later IMPLEMENT hold is a valid terminal decision. It does not explain why completion had already become unavailable.

### 8.4 A more dangerous Core outcome that the recorded stop avoided

An incorrect one-sided registry could plausibly survive several convincing tests.

I checked the [runtime migration implementation](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/src/database/migration.ts#L41-L68).

Fresh databases bootstrap the current schema and record migrations from the current registry. Existing databases with session tables go through `applyOnly` using the migration list.

I then checked the [migration test suite](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/test/database-migration.test.ts#L241-L265).

- The registry generation check is conditional on Linux.
- The bootstrap assertion compares the recorded count against `migrations.length`.
- The specific compaction and environment-secret tests supply their migration implementations directly.

An omitted registration can therefore leave both individual migration implementations correct. A fresh database can agree with the incomplete registry's own count. On the supported macOS environment, the Linux-only check does not supply the missing independent observation.

This produces a concrete code-derived failure hypothesis. An existing database might never receive a required migration even though the individual migration tests and bootstrap checks pass.

The discriminating check would exercise the normal registry against a disposable existing database containing both kinds of legacy data, verify both effects and the absence of fabricated identity, then repeat execution to establish idempotence. Removing either registration should make the corresponding observation fail.

I did not execute the database transitions or the full generator. This is a source-derived risk, separate from the observed migration outcome.

It is also the strongest reason to resist an apparently clever automatic conflict-selection feature as the general solution.

---

## 9. A behavior spanning several commits

I independently examined a harder history problem than the generated registry.

The F0 contract requires exactly five responsibilities above upstream. The actual references are:

| Slot | Reference | Responsibility |
|---|---|---|
| 1 | `a20c99d` | Documentation and maintenance scaffolding |
| 2 | `7b81eaa` | TLS policy, tests and verification tools |
| 3 | `7955535` | Long-running session resilience |
| 4 | `e2f624c` | Attempt-scoped generation telemetry |
| 5 | `4ea5368` | External-directory approval revert |

I compared `packages/core/test/session-runner.test.ts` at the intermediate references and the endpoint.

At slot two, the relevant file still agrees with the original upstream version.

At [slot three](https://github.com/DmytroOrlov/opencode/blob/79555354d82218828676bc05f2adf8c344a11dd5/packages/core/test/session-runner.test.ts#L8249-L8280), the resilience test stages a replacement fallback with a high variant. During preparation it supersedes that selection with a low variant, then permits execution to continue.

The assertions identify the original attempt and replacement, the selected low variant, two Step starts and the corresponding accepted attempt spans.

At [slot four](https://github.com/DmytroOrlov/opencode/blob/e2f624c978d2ac979d50cc790ca3fba5f99a1696/packages/core/test/session-runner.test.ts#L8269-L8308), telemetry observation is added to that same scenario. It expects two distinct telemetry attempt IDs.

The upstream endpoint adds another important behavioral observation. Its resolver records request kinds. A test verifies that an unavailable session model does not attempt to generate a title.

I independently ran textual three-way comparisons of the endpoint against the relevant slot-three and slot-four source versions. Both conflict at the resolver area. These comparisons are local text proxies for the history problem, rather than complete `merge-tree` executions.

Taking the fork resolver wholesale can remove the upstream recording of request kinds. The negative title assertion can then succeed against an empty observation list. Taking the upstream implementation wholesale can discard fork-specific model and catalog handling.

A proper solution must preserve all three dimensions.

1. Maintain the upstream recording and establish that the observer can actually record a legitimate resolution.
2. Preserve the supersession behavior, including the absence of a stale send or stale credit.
3. Correlate telemetry with the actual authorized attempts. Counting two IDs alone is weaker than correlating those IDs with the observed attempts.

The delivered history should introduce the resilience behavior and its evidence in slot three, then the telemetry extension in slot four. The reviewer should compare both intermediate diffs before validation.

An implementation could produce a perfect final file while putting all the relevant work into slot four. A final-tree behavioral test would not detect that violation.

Conversely, an apparently correct five-commit history can retain a vacuous negative assertion.

This is why I would preserve both mechanical history reconstruction and independent semantic review. Neither subsumes the other.

---

## 10. Comparison against my original design

### 10.1 Ordinary update with an absorbed change

My blind example contained Alice's `NO_COLOR` behavior and Ben's `--total` functionality. The target had acquired equivalent color handling and changed the input reader.

Under my original proposal, the system would test actual stdout and stderr behavior, establish whether Alice's change had become redundant, preserve that disposition under an explicitly authorized history policy and adapt Ben's feature to the new parser. The decisive result included quoted commas and the exact total `42.50`.

Current ForkSync has important advantages here.

Its net application avoids replaying every historical conflict. Its retention of the selected reference material and verified commit metadata is more concrete than my proposal. The existing projection mechanism should also automate much of Ben's responsibility assignment.

There is one consequential divergence.

Suppose Alice's change is entirely absorbed. No truthful surviving code or test delta belongs to her slot.

| Stage | My original design | Current ForkSync |
|---|---|---|
| Establish upstream equivalence | Behavioral comparison | Engineering and independent review |
| Preserve Alice's historical responsibility | Explicitly authorized absorbed disposition, potentially an empty commit | Selected slot must contain a change |
| Deliver Ben's adaptation | Preserve his actual delta | Preserve his actual delta if history construction succeeds |
| No remaining Alice delta | Finish under the approved absorbed-change policy | Assignment failure or a separately approved different series |

This is a product difference. It matters precisely because upstream adoption of personal improvements is desirable.

My proposal also assumed an implementation for this policy that does not exist. I cannot award it an execution success.

For the current OpenCode five-commit contract, both designs must stop if preserving truthful history would require an unauthorized policy change.

### 10.2 Changing just the assistant's capabilities

My original variant allowed a patch-only assistant while the coordinator ran approved project operations.

That still seems the correct separation.

The new evidence changes my assessment of how inexpensive it is. A patch-only interface can impose considerable work even with full repository access. The Desktop transformation proved that the model may have to reproduce tens of kilobytes for a mechanically known deletion.

I would now make the engineering runtime's actual offered operations an explicit compatibility consideration. I would avoid asking a general-purpose controller to implement an alternative patch interpreter.

If the assistant can only submit existing patch syntax and the project has no approved Core operation, my original proposal encounters the same Core failure.

### 10.3 The convincing harmful success

My blind synchronization example had a relocated orphan-recovery mechanism and a new parallel cleanup route that bypassed it.

Both designs can produce a clean merge and a green existing suite while losing the recoverable bytes.

Current ForkSync gives this case a better chance than I initially credited. Its packaged instructions explicitly require investigation of moved owners, clean merges, alternative paths and decisive controls.

Yet the existence of those instructions cannot establish that the agent found the bypass.

The historical HTTP owner move, the parity input retry and the potential Core registry omission supply three independent reasons to retain my original prediction.

A decisive verification would preserve the parallel behavior, demonstrate recovery of the original bytes and fail when only the parallel recovery path is removed. An ambiguous purge decision remains an operator decision under both designs.

### 10.4 What changed in my recommendation

| Blind design position | Position after the audit |
|---|---|
| Small durable coordinator | Retain, with substantially more respect for the existing effect-reconciliation work |
| Replay or adapt personal changes in isolation | Adopt ForkSync's single net integration plus independent historical projection |
| Independent behavioral verification | Retain, with stronger attention to exact candidate identity, actual producers and vacuous observations |
| Preserve absorbed responsibilities under explicit policy | Retain as a general product requirement. Recognize stricter project contracts |
| Use project-native build and test operations | Make their actual availability and scope an approval-time concern |
| Delegate edits to the coding assistant | Delegate editing semantics to the runtime and preserve pre-write observation |
| Stop on uncertain effects | Retain, while distinguishing uncertainty from a positively completed failed action |
| A roughly half-day operating envelope | Keep as a goal requiring measurement across the entire wanted update |

The named roles, checkpoint terminology and separation of engineering and review were mostly differences in expression.

The existing history algorithm, observer, durable submission decisions and conditional delivery provide real additional value.

My initial proposal was underdeveloped in those areas.

---

## 11. Portability and causal attribution

The installed coding runtime, model, maintained project and controller are independent variables even when OpenCode appears in two roles.

Here is how I would reason about changing each one.

| Controlled change | What should vary | What requires qualification |
|---|---|---|
| Change model while holding runtime and task fixed | Reasoning quality, tool usage, output limits, cost and potentially runtime tool selection | Actual supplied tools, edit construction, behavioral preservation, history decisions, review quality |
| Change offered editing tools while holding model and task fixed | Representation and transcription burden | Exact prior-byte protection, stale edits, interrupted writes, completion evidence, model success |
| Change runtime version while holding model and project fixed | Session protocol, tool selection, permission callbacks, terminal events and metadata | Admission, dispatch, observer integration, release, cancellation, exports and recovery compatibility |
| Change maintained project while holding runtime fixed | Knowledge, build system, generated artifacts, assertions and project operations | Preparation effort, authorization coverage, actual validation and the economics of repeat use |

The actual evidence supports a controlled comparison of specific runtime selection rules and several deterministic operations.

It does **not** support the conclusion that Ember is better at migration than Sol, that Fast caused the Add failure, or that Scala is responsible for a decline from the earlier successful Python batch.

The successful Python route used a different target, model, runtime build, permission surface, history requirement and project state.

The two Scala trials also changed several factors together.

### Four diagnoses that should remain separate

| Diagnosis | Concrete example | Discriminating evidence |
|---|---|---|
| Missing capability | Required Core generation unavailable under the approval | Inspect the actual operation inventory and authorized executable path |
| Unnecessary restriction | A legitimate command or verified project operation cannot be expressed by the focused grammar | A bounded, independently attributable execution under otherwise equal conditions |
| Poor engineering decision | Discarding an upstream observation because the fork version looks familiar | A negative control or source comparison demonstrating the lost behavior |
| Impossible instruction | Preserve generated integrity, avoid hand-merging, and repair an output without an authorized producer | Show that every authorized route leaves the required generated output unresolved |

The ordinary model burden combines several qualitatively different tasks.

The model must understand the project, find the actual owners and decide which behavior survives. Those are engineering problems.

It may also have to reproduce known deleted text, copy exact command strings, identify specific historical slots and restate evidence already held by Git, the runtime or the project.

Those are opportunities for delegation to existing deterministic owners.

The important optimization is to reduce the second group without accidentally automating the first.

---

## 12. Figure 1 — where the product lost sight of the goal

### 12.1 A clear example

The historical decision register D11–D12 in the [decision retrospective](https://github.com/DmytroOrlov/forksync/blob/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef/design-history/forksync-decision-retrospective-2026-12-11.md#L29-L30) describes a convincing instance.

A legitimate concern about knowing what validation ran led to normalized observations, independent inventories and framework discovery.

The project then acquired requirements to support those mechanisms.

An attempted simplification relocated the inventory reconstruction into Python AST inspection and framework-specific readers. Fixtures became coupled to literal recipe representation. A false exclusion interpretation still survived.

The intended independent discovery mechanisms could themselves trigger execution in the investigated Bun version.

The useful requirement was that the project execute the approved checks and retain trustworthy evidence of what happened.

The additional requirement to independently understand every recipe declaration did not survive removal of the machinery that created it.

Removing that interpretation was the right direction.

The history of display-based patch reconstruction followed a similar pattern. The current observer is a meaningful correction because it moves observation to the point where the actual effect occurs.

### 12.2 The strongest case for apparent complexity

Consider removing durable possibly-dispatched intent, writer reconciliation, exact receipt identity and conditional promotion.

An interrupted request might be resent. A still-running job might change a supposedly reviewed checkout. A stale acceptance could accompany another candidate. A destination that moved independently might be overwritten.

These are documented reachable problems.

The controlled negative-admission cases, lost-wait tests, historical reboot recovery and incorrect-history reversal give these protections a concrete purpose independent of the mechanisms themselves.

Git supplies atomic conditional ref operations. It does not own model requests, native jobs or receipt interpretation. The external runtime supplies sessions and effects. It does not own the user's requested Git history.

Some local coordination is therefore justified.

### 12.3 Applying the same test to my own recommendations

| Responsibility | Failure if removed | Appropriate owner | Test of necessity |
|---|---|---|---|
| Resolve edit intent and matching | Wrong or rejected edits | Existing editing runtime | Native match, stale-input and interrupted-write controls |
| Observe attributable effects | Unrelated work enters a checkpoint | Runtime observer plus ForkSync | Extra-path, changed-byte and incomplete-intent controls |
| Reconstruct historical versions | Plausible final tree with wrong responsibilities | Git and ForkSync | Historical prefix comparison and incorrect-owner reversal |
| Generate artifacts | Incorrect or incomplete derived files | Maintained project | Regenerate, independently check, verify actual consumer behavior |
| Execute and report tests | Missing or misrepresented executions | Project recipe | Real child failures, missing selections, cleanup and negative behavioral controls |
| Authorize operations and expenditure | Surprise writes, disclosure or charges | User and local controller | Attempt unauthorized operations and inspect the resulting state |
| Decide semantic adequacy | Green execution with lost behavior | Independent engineering reviewer | Blinded behavioral counterexamples and later repair history |

My own suggestion of checking project capabilities before expenditure is susceptible to Figure 1.

I would reject a universal planning language that attempts to discover every future engineering need. That would recreate the validation-inventory problem.

The limited useful question is whether known mandatory work already visible in the selected input has an authorized executable route.

For this migration, the generated Core path and existing project procedure are sufficient to ask that question. A general theory of all generated files is unnecessary.

---

## 13. Assessment of the earlier interpretations

I opened the supplied prior claims after completing the preceding independent assessment.

Several agree with my conclusions. Agreement alone adds little weight.

### Preserve the orchestration investment

The 22 December argument for incremental replacement is broadly persuasive. Its best support comes from the concrete history, interruption and recovery counterexamples.

I would retain those behaviors even if the implementation had been written yesterday at negligible cost.

I would challenge the stronger implication that preserving the existing division of engineering work is necessary. It has not demonstrated acceptable recurring coordination cost.

### Expand generation support

The evidence supports addressing the missing Core operation.

It does not justify a growing generalized ForkSync generation framework.

The Core generator already belongs to OpenCode, and it can write more than the conflicted registry. ForkSync needs an approved, bounded way to invoke a trustworthy project operation, verify its actual writes and associate the result with the correct candidate.

OpenCode should own which inputs, schema rules, optional outputs and native checks constitute correct generation.

### Add a compact conflict-choice tool

The mechanical savings are real. I reproduced them.

The applicability is limited because choosing an arm may hide relocated behavior, omit a migration or discard automatically merged changes.

I would first use a suitable existing native editing capability or a narrowly scoped, stale-input-checked Git operation. A new general conflict-resolution subsystem has insufficient evidence behind it.

### Treat checkpoints as evidence of progress

`Progress.blocked` distinguishes a new revision or stable new observation from unsupported repetition. This is useful expenditure protection.

A tracked knowledge change can be necessary engineering. It can also satisfy the mechanical progress rule without closing the central problem.

The later run's ten engineering checkpoints demonstrate retained activity and a substantial reduction in conflicted paths. They cannot establish proximity to correct delivery.

### Upgrade compatibility and ordinary editor errors

I checked the two narrower concerns in the companion.

`ImplementAuthority.decode` compares the observer digest with the bundled resource, while `DraftJournal.read` decodes previous batches. A future resource change could obstruct inspection of a previous `edit-1` approval.

This is a plausible upgrade risk. I have no two-build reproduction. Existing pre-observer compatibility tests do not settle it.

I also independently exercised the F0 `edit` matching logic with the em-dash normalization example. The matching transformation can produce unchanged bytes. In the simulated observer sequence, permission followed by an error left an unresolved intent and the subsequent edit was denied.

This deserves the normal distinction between a failed no-effect operation and an uncertain partial write. I did not establish the entire native recovery sequence. It cannot explain the Sol stop, because that model's inspected editing surface used `patch`.

Neither observation changes my main architectural decision.

---

## 14. Classifying the important shortcomings

| Finding | Classification | User consequence |
|---|---|---|
| Prompts expect historical source access beyond the supplied Scala evidence interface | Documentation and capability mismatch | The engineer may lack a required premise |
| Historical negative final admission could still authorize POST | Implementation defect, subsequently addressed | An unsafe request could proceed |
| Display-based and independently reconstructed edit semantics | Historical boundary defect, materially improved | Valid edits could strand completed work |
| Approved Client-only generation alongside a required Core generator | Current design and approval limitation | Completion can be impossible from initial approval |
| Native mandatory checks outside the available authorized route | Project integration limitation | A person must coordinate decisive verification |
| One nonempty commit per selected responsibility | Product design limitation for absorbed changes | A truthful update can be unrepresentable |
| Complete failed turns can require fresh delivery | Recovery design limitation | Retained engineering may be economically unusable |
| Green validation can omit relevant observations | Irreducible coverage risk with observed examples | A convincing acceptance can leave required behavior unverified |
| Comparative model ability, monetary costs and ordinary weekly success rate | Missing evidence | No reliable provider, cost or autonomy conclusion |

I would prioritize the first six according to how often they actually prevent a whole update. I would avoid turning this classification into a permanent defect inventory.

---

## 15. What I would build today with zero prior investment

I would choose a local, target-first maintenance product with three principal responsibilities.

**A durable local coordinator** owns the approved Git identities, isolated work, resource limits, attributable effects, retained checkpoints, independent decision identity and conditional local return.

**A replaceable engineering runtime** owns editing and engineering execution within the approved boundary. The engineer investigates semantic intent, adapts the project and interprets failures. An independent reviewer examines exact candidate behavior and history.

**The maintained project** owns its ordinary generators, builds, validation entrypoints and behavioral evidence. Project knowledge travels in the delivered repository.

The user selects the target, reviews the changed authorization and approves a bounded engineering job. Ordinary execution should then require no manual transfer of instructions between sessions.

The user still owns consequential decisions about changed scope, ambiguous behavior, additional expenditure, unsupported tools or acceptance of a specific pre-existing failure.

I would deliberately preserve the following existing ForkSync choices.

- Apply the net fork change against the target once.
- Use mechanically established historical projection wherever possible.
- Observe native edits before and after the effect.
- Retain exact, recoverable operation identity and uncertain outcomes.
- Obtain independent readiness before expensive validation.
- Require final assessment of the exact series and execution receipt.
- Advance the local destination conditionally.

I would change the approval boundary.

The approved project work should identify the actual executable operations that can achieve known obligations. Each operation should have a reviewed implementation, sufficiently restricted side effects, an identified source and an observable result.

A project may expose one existing command or several. The controller should avoid learning the project's internal schema-generation algorithm, application-specific lane structure or feature semantics.

A previously reviewed project setup should be reusable with explicit review of drift. The human should not repeatedly reconstruct literal command and environment configuration each week.

The model should have an appropriate read-only route to the already approved historical source. It should use native operations for mechanically known transformations wherever possible.

Finally, a verified completed action should be distinguishable from an unresolved action. The former can support another authorized action within the remaining original budget. The latter requires reconciliation or a preserved stop.

### Could this architecture still fail?

Yes.

A model could miss the native admission owner, weaken a negative assertion, choose the wrong conflict arm or construct an incorrect five-commit partition. The actual project generator could expose additional writes outside the approval. A provider could fail. A machine could lose power. A legitimate upstream defect could require an operator decision.

The proposed architecture reduces avoidable coordination and transcription. It does not guarantee engineering competence.

Some complexity moves into the project. Its operations and behavioral controls require maintenance. A runtime adapter must remain compatible with the editor actually installed. The operator must make a meaningful initial trust decision.

These costs belong in the product comparison.

---

## 16. How to reach that design from `40c67fd`

I considered four credible choices.

| Choice | Main benefit | Main cost and exposure | Decision |
|---|---|---|---|
| Continue the current approach with additional cases and checks | Lowest immediate disruption | More controller-specific permissions, project coupling and repeated engineering obstacles | Reject as the primary direction |
| Retain the Scala core and replace the engineering/project boundary | Preserves demonstrated recovery and history capabilities while addressing the actual approval gap | Requires compatible project operations, runtime qualification and careful migration of approvals | **Choose** |
| Rebuild from first principles | Opportunity for a smaller implementation and cleaner alternative interfaces | Requalification of dispatch, interruption, evidence, historical projection and delivery. Old approvals still need a safe interpretation | Defer unless the retained core prevents the chosen architecture |
| Use existing Git, coding assistant and project tools directly | Lowest infrastructure burden and greatest engineering flexibility | Human coordination, weaker durable recovery, less independent evidence and greater manual responsibility | Credible alternative for infrequent or simple maintenance |

I would keep one current production execution path. The Python implementation remains valuable as historical evidence, a behavioral comparison and a compatibility responsibility for existing runs. Maintaining two indefinitely expanding orchestration implementations would increase recurring qualification cost.

The transition should preserve the current Scala commit and validation proof boundaries. It should narrow the responsibility of the controller for interpreting engineering work and move project-specific execution to its existing owner.

I would not create another layer above IMPLEMENT and ACCEPT.

### The strongest case against my recommendation

A capable coding assistant using a normal isolated Git checkout and the project's existing tools may be cheaper and more effective than a restricted controller.

The successful Python batch provides some support for this argument. Broader native capabilities permitted useful engineering. The current restricted route spends substantial effort expressing and proving work that an engineer could otherwise do directly.

The strongest economic objection is that the remaining bottleneck may be semantic engineering itself. Repeated model investigation, maintaining the project knowledge and preparing reliable validation could dominate all controller overhead. A more elaborate authorization system might reduce flexibility while saving little total cost.

I take this seriously.

A fair comparison must retain equivalent guarantees or openly price the guarantees being surrendered. A manual Git workflow that does not reconcile a lost paid request, preserve independent evidence or protect conditional promotion is a different service.

### What would reverse my decision

I would favor a rebuild if the existing core repeatedly made it impossible to expose legitimate project operations or to recover closed work without modifying several unrelated approval, state and replay paths, and an alternative demonstrated equivalent guarantees at lower recurring cost.

I would favor direct tools if, over comparable consecutive updates, they produced equally reliable behavior and history with materially less total human attention and expenditure, including recovery and subsequent repairs.

The economic crossover should include:

- Preparation and recurring project integration.
- All successful and unsuccessful engineering attempts.
- Model consumption and actual billing.
- Validation time and duplicated execution.
- Laptop contention, storage and waits.
- Human diagnosis, instruction transfer and recovery.
- Later repairs, reconstruction and next-week preparation.
- Migration and regression exposure for the replacement.

Past implementation expenditure is sunk.

A replacement wins when its expected recurring savings over the realistic remaining use of the product exceed its migration, requalification and additional failure costs.

The present evidence cannot supply reliable numerical values for that comparison.

### Would this decision survive disappearance of the last two failures?

Yes.

Suppose the Desktop Add problem and the Core registry conflict never occurred again.

The historical evidence would still contain:

- Initial operator preparation unavailable through the previously tested interface.
- A live controller misclassifying a successfully recovered runtime turn.
- A report-representation failure stranding checkpointed engineering.
- Independent reviewers approving an insufficient parity witness.
- A successful profile omitting relevant static checks.
- Missing tracked transfer of discovered project knowledge.
- Actual difficulties delivering the requested intermediate history.
- Native checks whose ordinary execution remains operator-owned.

The recommendation addresses a recurring division of responsibility. It does not depend on either recent conflict remaining common.

---

## 17. What the evidence warrants about unattended work

### Unattended engineering on ForkSync itself

There is sufficient evidence to justify considering a separately authorized, strictly bounded offline engineering exercise using disposable fixtures and explicit stopping conditions.

There is insufficient evidence to authorize an open-ended Persistent development session, especially one empowered to interpret uncertain effects, change authority or initiate real migrations independently.

The recorded status races, writer release and successful recovery controls are encouraging. They do not establish unattended operational endurance across arbitrary failures.

### Autonomous delivery of a maintained fork

The evidence warrants confidence in useful unattended engineering within certain approved batches.

It also establishes that a mechanically correct local delivery pipeline exists under controlled conditions.

It does **not** establish 99% autonomous completion, reliable half-day completion, a satisfactory recurring operator burden or portability across providers and maintained projects.

The 290-commit acceptance is a real achievement. The 903-commit holds are real unfinished outcomes. Both belong in the decision.

Neither unattended development nor a live autonomous delivery is authorized by this review.

---

## 18. One next experiment

**I would fund one matched, blinded engineering experiment on the original 903-commit problem before extending the orchestration system further.**

The question is whether a usable engineering and project boundary removes enough avoidable work to make the current delivery core viable, or whether the dominant remaining cost lies in independent semantic engineering and historical reconstruction.

### Input

Use two fresh disposable copies of the original U0, F0 and E, the same recorded initial merge, the same five historical references, the same installed runtime image, the same model and effort, the same starting project knowledge and equivalent machine resources.

Use a separately approved, bounded experimental environment. Do not resume either previous run.

Both arms must have a lawful route to the actual Core and Client operations, independent native admission verification and the other mandatory project checks. Establish those premises before the comparison. Count the engineering and preparation required to make them available.

The difference between the arms should be the editing and evidence interface.

| Arm | Engineering interface |
|---|---|
| A | Current native patch surface and current style of evidence navigation |
| B | Existing suitable native editing operations or a bounded exact-source conflict selection, plus direct read-only access to the authorized historical objects |

Keep the underlying dispatch, checkpoint, independent review, validation and promotion safeguards identical.

Do not supply either engineer with the final Desktop source, rendered union, responsibility assignments, successful historical solutions or the review's substantive answers.

Use held-back behavioral checks, including the existing-database migration case, native stall versus silent response, moved Desktop ownership, superseded fallback attempts and all five intermediate history responsibilities.

Include negative controls that deliberately remove the key observation or registration in disposable variants. They establish that the checks can distinguish a convincing wrong answer.

### Limits and stopping conditions

Use the same 16 turn reservations, one full validation allowance and a common four-hour active limit per arm. Record preparation separately. Treat equivalent cache conditions, provider usage, operator attention and failed attempts as part of the comparison.

Stop an arm on verified delivery, exhausted authority, unresolved effects, a genuine out-of-scope decision or the time limit. Do not provide corrective hints or manual relay.

### Expected outcomes and decision

| Observed outcome | Interpretation | Action |
|---|---|---|
| Both arms complete correctly at comparable cost | The missing project capability was the more important constraint. The compact editing interface adds little demonstrated value. | Retain the existing editor and simplify project-operation approval. |
| B completes correctly while A spends its budget expressing known transformations or searching unavailable evidence | The representation burden materially impedes engineering. | Adopt the narrower improved interface while retaining the delivery core. |
| Both arms progress mechanically but fail the same held-back behavior or historical responsibility | Semantic engineering or review is the dominant remaining obstacle. | Stop adding controller machinery for editing. Reconsider the engineering runtime and the economics of automation. |
| Either arm claims delivery while failing a held-back decisive check | Existing acceptance is insufficient for the intended outcome. | Withhold autonomous-delivery qualification and correct the demonstrated verification weakness at its owner. |
| Both arms stop on uncertainty or unrelated runtime failures | The comparison is inconclusive about engineering capability. | Address the demonstrated execution boundary before drawing conclusions about model quality. |

This experiment would not prove 99% reliability. It would answer the more immediate investment question.

**My decision is to keep the proven delivery protections, change the engineering boundary and require evidence that the change improves a complete wanted update before expanding the product further.**
