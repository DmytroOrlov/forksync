# Directed maintenance after the 9b31adad migration

[Documentation](README.md) · [Independent migration review](../specs/001-directed-maintenance/research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21) · [Active implementation plan](../specs/001-directed-maintenance/plan.md) · [Product measures](v0.2-design.md#measuring-product-outcomes-on-real-migrations)

**Decision after the [December 22 stop](writer-admission-2026-12-22.md).** Keep the failed batch as evidence. The operator will start from scratch after a verified change. The first engineering priority is consistent writer admission in ForkSync. No fourth OpenCode feature, custom protocol or target-specific preparation. A broader controller replacement has to earn its place separately.

| Work | Published or measured | Next decision |
|---|---|---|
| [4. Decision ownership](#4-simplify-decision-ownership) | At [d6a26a96](https://github.com/DmytroOrlov/forksync/commit/d6a26a96ac3d8b3523596f19c9ed2efadc350bf1), the real attempt held before sending. A separate replay sent with negative admission on three paths. | **First.** [Challenge the diagnosis](writer-admission-review.md), close the unsafe path and qualify bounded recovery on unchanged OpenCode. |
| [1. Migration quality](#1-improve-migration-quality) | Owner discovery, reviewed knowledge and [v8 operation attribution](#runtime-operation-attribution) have scripted coverage. | Check actual owner discovery, discriminating controls and inherited knowledge on a delivered candidate. |
| [2. Behavioral checks](#2-make-behavioral-checks-repeatable) | [OpenCode ed5868ecbd](https://github.com/DmytroOrlov/opencode/commit/ed5868ecbd1ffa9b2ab99314715391c79a159b55) added the stable kit results. The recipe still has 42 lanes. | Separate constructed v8 evidence from [real capture replay](#how-to-qualify-the-handoff) and execution on the candidate. |
| [3. Operator effort](#3-reduce-operator-work) | Two earlier updates needed manual history reconstruction. A five-commit F0 is now available. Automatic series delivery remains open. | Keep [3A](#3a-reconstruct-functional-commits) as an independent product priority for any fork. Preserve exactly five commits for the current OpenCode series. |

**Next trial.** Follow the [fresh-start decision](#preserve-progress-and-start-a-fresh-trial). Keep [endpoint comparison](#compare-endpoints-on-the-same-history) read-only. Count the stopped attempt, manual reconstruction and subsequent fixes in the [whole update](#measure-the-whole-update). A run under today's single-commit FR-013 can test migration behavior. Only a delivered series can demonstrate 3A.

The [Constitution](../.specify/memory/constitution.md), [active requirements](../specs/001-directed-maintenance/spec.md) and each batch's frozen inputs remain authoritative. This plan changes no runtime, approved scope, release gate or recorded verdict.

**Runtime handoff update for new batches.** Use [v8 operation attribution](#runtime-operation-attribution) for the next controlled update. The earlier v7 plans and measurements below describe the starting point. The published producer already supplies the two lines. Keep their meaning and the selected entrypoints under project review.

## What actually happened

| Reference | Pinned value |
|---|---|
| ForkSync during the successful run | `946cf241486dd6f4d305ecc36a41e1547c6bc265` |
| ForkSync at the original planning review | [fde8a82](https://github.com/DmytroOrlov/forksync/commit/fde8a82b498ef824eba263fd3177c6a4698f3cca) |
| Historical U0 | `ac31884e0c86bb879844f2832257c6fa8d503314` |
| Historical F0 | `a19d5e2ca252ca51a1f1afb653d2ed9327329e69` |
| E = T | [9b31adad77](https://github.com/DmytroOrlov/opencode/commit/9b31adad77abef9b98e00ac0453dd05cc91c4e41) |
| Successful batch | `b-90346009978c4f468665e876bbb7d922` |
| First shape | `dd61e0472498125187e8a4dd6112b70a9129ce18` |
| Accepted C | [77c811bea6](https://github.com/DmytroOrlov/opencode/commit/77c811bea606711c3e7bee712cc48e617cae7b88), tree `14602161fb7630b9fd1dd6c4a69596cd0ed1acf1` |
| Maintained product before history reconstruction | [3c576b3cf4](https://github.com/DmytroOrlov/opencode/commit/3c576b3cf488942fa3de6a490fd67f08f169e081) |
| Reconstructed product observed on dev and test-9b31ad | [5b621b4efd](https://github.com/DmytroOrlov/opencode/commit/5b621b4efd2b5cb66dea350cbf1d51b9ce8d4730), five commits above E |

The target included 290 upstream commits, 1,208 changed paths, 666 fork paths, 64 shared paths and 12 draft conflict paths. The ordinary `run --target` invocation pinned a single endpoint directly. Two shapes, two IMPLEMENT and three review turns, one complete validation and 19 completed controller effects led to local delivery without intervention after approval. Both roles used `opencode-go/muse-ember-1.1#max` in independent sessions.

Readiness rejected the first shape. IMPLEMENT repaired two HTTP files (+5/−22). Readiness passed on C, then the controller ran the one complete 41-lane profile on C. All four setup commands and 41 lanes exited zero. Final ACCEPT assessed that same candidate and receipt. The two quick plan inspections ran zero tests. A second identical full run would have added no missing behavioral observation. The [receipt audit](../specs/001-directed-maintenance/research.md#execution-order-and-independent-audit-of-the-single-full-profile) records exact identities, cleanup and limitations.

Preserve the [earlier formatting HOLD](../specs/001-directed-maintenance/research.md#9b31adad-implement-report-hold-2026-12-21) separately. Its original null result, checkpoint and unaccepted proposal stay historical. All five successful-run decisions were fenced. Keep the independent bare JSON, competing decisions and late veto regression cases.

### Work already done in OpenCode

The operator encountered five TS2344 errors during pre-push after C. The selected profile had run 2,866 AI runtime tests without the AI static checks. Later targeted work reproduced the errors on F0 and observed the upstream controls passing. Full historical F0 remains unmeasured. Preserve that attribution and the original red observation.

- [Maintenance over 9b31adad](https://github.com/DmytroOrlov/opencode/blob/5b621b4efd2b5cb66dea350cbf1d51b9ce8d4730/docs/fork/history/maintenance-9b31ad.md) records Promise API and package corrections, native admission and served Web experiments, updated owners and the AI typecheck added to the 42-lane recipe.
- [Follow-up to fe9b7066](https://github.com/DmytroOrlov/opencode/blob/5b621b4efd2b5cb66dea350cbf1d51b9ce8d4730/docs/fork/history/review-fe9b7066.md) records legacy layer rejection, testing-only injection, the restored upstream client layout and cancellation through ZIP finalization. The four synthetic client edits gave 1, 4 and 0 conflicts across successive layouts. Keep that result scoped to those edits.
- [Reverse transport correction](https://github.com/DmytroOrlov/opencode/commit/3c576b3cf488942fa3de6a490fd67f08f169e081) isolates WebSocket hooks. Preserve both directions of independent nested HTTP and WebSocket requests and the separate same-generation replacement control. The tracked knowledge now describes them. The reviewed owner inventory resolved 165 paths across seven sections.
- The target fix in `packages/desktop/crates/session-view/src/genui/mod.rs` retained the same Git blob at E, C and the reconstructed product tip. That checks source retention only.

Treat the maintained product as a new baseline for a future wanted update. Follow [the next-update procedure](../specs/001-directed-maintenance/quickstart.md#next-update-after-product-commits) and verify the actual product tip and merge base. The historical receipt cannot qualify the changed recipe or the reconstructed tip. Keep full qualification, independent acceptance and packaged Desktop F04 distinct.

## 1. Improve migration quality

Use the existing IMPLEMENT → readiness → validation → final ACCEPT cycle. Test on deterministic, redistributable Git fixtures through the public path. Use the private archive locally when available. The examples below contain enough detail to construct the controls without it.

### 1A. Show new owners early

**Implemented and measured on a fixture.** Check which owners the next real IMPLEMENT actually reads before its first edit.

[Git evidence](../src/forksync/directed/git_evidence.py) compares U0, F0, E and the current checkpoint or shaped candidate C. The model can inspect full objects on demand. The bounded first view matters because the initial IMPLEMENT read stopped at line 313 of 346.

All three distinct retained navigation snapshots had 248 file rows for 225 unique paths, including all 64 shared changes. They showed the old `client/http.rs` twice and omitted `client/http/native.rs`, even once the repair changed it. One of 35 upstream-changed paths from the old owner map was missing, `opencode-servers/src/health.rs`. ACCEPT found the integration defects independently. The omission is observable. Its effect on model behavior remains unmeasured.

In a replay, looking for new files under the stem of a changed mapped file yielded three leads.

| Changed owner under `packages/desktop/crates/` | New child relative to its directory | What the history shows |
|---|---|---|
| `opencode-kit/src/client/http.rs` | `http/native.rs` | Native implementation needed a fork repair |
| `session-view/src/composer/view.rs` | `view/build.rs` | Composer assembly needed adaptation |
| `opencode-kit/src/model/preview.rs` | `preview/search.rs` | Useful negative control. A new module alone implies no required edit |

The delivered delta also added `packages/desktop/apps/desktop/src/workspace/servers/health/probe.rs` outside the old fork paths. A trial layout dropped duplicate path rows and added those four paths plus the omitted health owner. It used roughly 54 KB versus 58,120 bytes for the original. That was a layout estimate. A production version must preserve every topic association, including S1 and S5 for `runner/step.ts`.

- Prioritize changed and missing mapped owners, plausible successors even when the old file survives, and candidate changes outside the original fork delta. Use general path and Git facts. Keep hints distinct from proof of actual compiled ownership.
- Reuse file identities across topics and sections. Preserve bounded deterministic output, first-read usefulness, exact pins, four-way identities, honest omission counts and the route to full evidence. Keep changed assertions, deleted checks, new guidance, renamed files and ordinary clean merges visible. Keep unrelated large subtrees from consuming the view.
- Before engineering, use only facts already available at that checkpoint. No later repair, future T content beyond E in the four-tree comparison or accepted answer may leak into earlier decisions. Preserve original prompt evidence on resume.

**Exit test.** In a noisy fixture the new native owner is discoverable before the first edit even with E = C for that file. The repaired candidate shows its actual delta. The unchanged third child does not force work. Demonstrate the original shared-path coverage on the archived case or an equivalent fixture, retain multi-topic links and stay within existing budgets. Compare bytes, unique paths and omissions. No extra model request.

### 1B. Publish reviewed knowledge with the candidate

**Implemented with scripted clone coverage.** Audit the next accepted tree in a fresh clone without the journal.

Five turns left five `pending_knowledge` entries with four distinct proposal texts across Keepers and Seams. The final three repeated the same Seams proposal. All five tracked knowledge and authority hashes at C matched F0. A fresh clone could not learn the new native owner from the journal.

Use the existing [role instructions](../src/forksync/directed/instructions/), [result contract](../specs/001-directed-maintenance/contracts/operation-results.md) and [candidate checks](../src/forksync/directed/controller.py). Keep the original turn IDs, evidence and wording. Group identical text for presentation while retaining its origins. Let the reviewer decide semantic equivalence.

| Disposition | Evidence expected |
|---|---|
| Applied | Point to the relevant tracked candidate change and the evidence supporting it |
| Already covered | Identify the existing accurate passage |
| Rejected | Explain the contradiction, lack of support or inapplicability |
| Deferred | Give a concrete reason and next trigger. Only optional knowledge may remain deferred |

IMPLEMENT writes verified, material updates to candidate Keepers and Seams during engineering. Examples include the native/wasm split, the admission funnel, post-hook Splash endpoint selection and the distinction between an EmptyResponse continuation and a settled Step. Keep the original frozen copies, contract meaning, protected inputs and validation authority intact. Never copy proposal prose into a trusted file automatically.

Readiness compares the actual candidate documents with source and the frozen obligations, including previous negative controls. A missing required update returns through ordinary findings. Final ACCEPT verifies the exact reviewed tree. A material discovery first made during review follows the same repair loop. Changes after shaping require a new shape and applicable validation and acceptance. Optional late observations can be retained with reasons. No edit after acceptance silently acquires authority.

**Exit test.** Exercise repeated, conflicting, already covered, rejected, deferred, review-only and late proposals, and an empty proposal set. Demonstrate a fresh clone reading the new owner from the accepted commit without the previous journal. Preserve original evidence across restart, reject weakened obligations and avoid a mandatory extra turn, a second knowledge database or an automatic HOLD for every suggestion.

### 1C. Close the finding that was actually raised

**Mechanically checked in v7.** Relevance still depends on the original finding, the project checks and independent review.

The first review found a managed `/api/info` incomplete-body rule stranded in a wasm-only path and native `Server::exchange` bypassing admission retirement. The repair restored the native classification and the path `exchange → exchange_with_limit → exchange_admitted → exchange_with_limit_sync`. The next review cited source, preflight and compilation. Those facts support the repair but cannot demonstrate a one-request refusal after a body stall or the fate of a reply arriving after retirement.

- Carry the original requirement, trigger, owner, consequence, required outcome and `decisive_verification` through the existing finding ID, revision, history and focused-command links. Distinguish a source-decisive question from a required live observation.
- IMPLEMENT reports what ran, on which candidate and under which relevant conditions, the observed effect, raw child exit and limitations. Independent ACCEPT explains the evidence resolving each material objection and the equivalence of any substitute. Use the smallest discriminating check. Preserve prior failures and unknown exits.
- If only evidence is missing on unchanged premises, use the existing missing-evidence follow-up. Route a real implementation defect to repair. A consequential unresolved requirement prevents PASS. Do not classify arbitrary prose, path matches or test counts as proof. Use deterministic checks only for mechanical facts such as identity and references.

**Exit test.** With decisive original observations pinned, a compile-only response leaves the runtime finding outstanding. An applicable positive/negative pair can resolve it. A genuine source-only finding can still close from source. Stale, unrelated, interrupted or masked evidence cannot authorize a retry or promotion. Demonstrate unchanged-evidence reuse and changed-candidate invalidation. The ordinary successful path still needs only one applicable full profile.

### Part 1 implementation and measurements

The [navigation fixture](../tests/directed/test_git_evidence.py) builds real Git objects with 1,208 upstream changes, 666 fork changes and 64 shared paths. It recreates the selection pressure and three surviving-owner splits. It does not reproduce the historical blobs, commit sequence or conflict count.

| Fixture snapshot | Bytes | File rows | Distinct files | Distinct omitted | Shared shown | Children shown | Added probe shown |
|---|---:|---:|---:|---:|---:|---:|---|
| Original selector, draft | 49,505 | 287 | 251 | 1,559 | 64 | 0 | Absent from tree |
| New selector, draft | 48,346 | 297 | 297 | 1,513 | 64 | 3 | Absent from tree |
| Original selector, repaired | 49,505 | 287 | 251 | 1,560 | 64 | 0 | No |
| New selector, repaired | 48,316 | 297 | 297 | 1,514 | 64 | 3 | Yes |

Omissions are relative to the union of changed and mapped paths. Directory rows are separate. Original omissions here are computed from unique files, since the old sections counted duplicates. The first 32 KiB now includes the native child even at E = C for that path, moved checks and guidance. Search stays unchanged. File hints cannot prove compiled ownership. The historical 58,120 bytes and the earlier 54 KB estimate above remain separate observations.

The [Part 1 v6 roles](../specs/001-directed-maintenance/contracts/operation-results.md#evidence-linked-pass-with-accept-v6) used the existing review loop and resolutions. IMPLEMENT edits tracked candidate knowledge. ACCEPT checks dispositions, original findings and actual evidence. Only the reviewed tree travels through local delivery. [Scripted controller cases](../tests/directed/test_review_evidence.py) exercise fresh clone inheritance, late edits, unchanged follow-up and evidence limits.

### Runtime evidence follow-up

On `76e6f0f9` both a successful unrelated build and a green profile without
the requested observation advanced the fixture destination. [ACCEPT v7](../specs/001-directed-maintenance/contracts/operation-results.md#runtime-citations-with-accept-v7)
requires specific observed output. The original reviewer can pin controls.
When the finding lacks them, IMPLEMENT can propose them before independent
review. Scheduling leaves the question open. A
reviewer can obtain missing observations in the same turn or use the
existing evidence-only loop. No extra role, mandatory turn or full run.
See the [before and after cases](../specs/001-directed-maintenance/testing.md#runtime-citation-regression)
and the [producer boundary](../specs/001-directed-maintenance/research.md#runtime-observation-ownership-2026-12-22).

### What the two changes establish together

[ACCEPT v7](../src/forksync/directed/instructions/accept-v7.md) uses result version 5. It requires complete lines for runtime findings. [IMPLEMENT](../src/forksync/directed/instructions/implement-v7.md) can supply missing targets before the closing review. A line cited as `current` must identify exactly one eligible successful command on the unchanged candidate. A retained witness or named validation command must have its own matching output. The [matcher](../src/forksync/directed/results.py) compares literal lines. The progress filter for clock values does not normalize evidence.

The [Rust probe](https://github.com/DmytroOrlov/opencode/blob/3edb7b151e15e5fb1b5efc87fca0cec8b17f9208/script/observations/native-admission/main.rs#L50-L80) prints elapsed time before its assertions. The [Python observer](https://github.com/DmytroOrlov/opencode/blob/3edb7b151e15e5fb1b5efc87fca0cec8b17f9208/script/observations/native-admission/observe.py#L164-L208) prints varying request times before it checks the child, barriers and counts. A line copied from one successful run can fail on the next. The exact text from the same retained witness can still work.

**Independent replay at fbfb3256.** Two loopback captures used the tracked Python observer with a simulated client and different start delays. A temporary wrapper printed the proposed lines only after each observation returned successfully. A broken client retried after the partial body. The public controller ran in disposable Git repositories with scripted role/tool messages, real fixture validation and a Linux process adapter. Each HOLD below kept the original destination. Each ACCEPT advanced the fixture destination. The counts are validation runs.

| Finding and evidence | Outcome | Decision |
|---|---|---|
| Pin the two Python diagnostic lines and replay the same capture | ACCEPT · 1 | A matching capture is usable. |
| Keep those targets and repeat the same barriers with new timings | HOLD · 0 | Avoid volatile targets for a future command. |
| Script both proposed lines with exit zero | ACCEPT · 1 | Establish the positive fixture control independently of the observer. |
| Pin both proposed stable lines and replay each of the two new captures | ACCEPT · 1 per run | Keep variable diagnostics alongside stable outcomes. |
| Extra request on stall, observer exit 1 and no stall success line | HOLD · 0 | Keep the failed execution and both request counts. |
| Successful command missing the second line, or failed command containing both | HOLD · 0 each | Both content and successful execution matter. |
| Runtime finding without original lines, IMPLEMENT selects `Build complete`, scripted ACCEPT agrees | **ACCEPT · 1** | The roles chose insufficient evidence. The same compile against the pinned pair gave HOLD · 0 in a separate run. |
| Same behavioral request without the runtime flag, scripted reviewer cites only the candidate | **ACCEPT · 1** | Incorrect classification bypasses runtime evidence. |

The last two cases deliberately violate review guidance. They bound the guarantee of the checker. They do not estimate how often a model will make those mistakes. Preserve them as negative controls for role evaluation. Track who classified each finding, who chose its targets and whether a broken implementation could satisfy them. A generic build, observer startup or a global green result cannot answer a request about managed retry. Use source-only closure when the source actually decides the question.

Across 11 fixture runs, six advanced and five held. The replay checked the handoff and destination behavior. It did not execute the Rust product, a live model, the macOS profile or the historical migration. The [OpenCode observations](https://github.com/DmytroOrlov/opencode/blob/3edb7b151e15e5fb1b5efc87fca0cec8b17f9208/docs/fork/history/observations-5b621b4.md) describe separate product experiments on `5b621b4efd`.

### Runtime operation attribution

[ACCEPT v8](../specs/001-directed-maintenance/contracts/operation-results.md#runtime-citations-with-accept-v8) checks each expected line against its intended execution. A successful command reading a guide or old log can print every line. Its output cannot establish a different command's result. The [public regression](../specs/001-directed-maintenance/testing.md#runtime-operation-regression) also covers the reverse collision, where redundant correct observations previously prevented a decision.

The OpenCode reference supplied for the v8 handoff was `4dfc88d05a7d7913e215620d50d34e1f4ee9d0ac`. Verify actual owners and commands on the selected candidate. Pin both controls when applicable. Where the producer must move, let IMPLEMENT identify its successor before closing review. Inspect child status, cleanup, the selected build and the actual barriers. A printed line cannot establish those facts alone. The examples below are project guidance. ForkSync has no built-in command or scenario list.

### Part 1 delivery boundary

Preserve the frozen v7 handoff and the source-only path. Show the reviewer who classified the finding and selected the checks. Keep the original instruction bytes and checksums usable by retained batches. Version any changed packaged instructions and update the resources, compatibility tests and operator-facing contracts together. Preserve deterministic normalization, decision attribution, veto history, writer release, budgets, checkpoints and exact compare-and-swap promotion. Avoid a general evidence language or a wider controller state machine. Distinguish scripted contract tests from a real model's ability to find a defect.

## 2. Make behavioral checks repeatable

The [OpenCode guide](https://github.com/DmytroOrlov/opencode/blob/3edb7b151e15e5fb1b5efc87fca0cec8b17f9208/docs/fork/validation.md) now provides tracked launchers and preparation steps. The [measurements and reversals](https://github.com/DmytroOrlov/opencode/blob/3edb7b151e15e5fb1b5efc87fca0cec8b17f9208/docs/fork/history/observations-5b621b4.md) show what each covers. Reuse these checks. A bare `script/n.py --quick` inspects the plan. A focused invocation includes an explicit command. Neither supplies a complete candidate receipt.

### How to qualify the handoff

1. **Published producer.** The [tracked observer](https://github.com/DmytroOrlov/opencode/blob/ed5868ecbd1ffa9b2ab99314715391c79a159b55/script/observations/native-admission/observe.py) and [validation guide](https://github.com/DmytroOrlov/opencode/blob/ed5868ecbd1ffa9b2ab99314715391c79a159b55/docs/fork/validation.md) now provide both stable kit lines. Preserve detailed diagnostics and the actual command result independently.
2. **Reported product evidence.** The [implementation record](https://github.com/DmytroOrlov/opencode/blob/ed5868ecbd1ffa9b2ab99314715391c79a159b55/docs/fork/history/native-controls-3edb7b1.md) covers focused macOS runs. The implementer reports three successful repetitions per control. Removing the managed body classification gave two requests, a healthy answer, Rust exit 101, wrapper exit 1 and no stall line. Disconnect still passed. An interrupted combined run retained the earlier silent line with exit 130. Treat these as producer measurements. The timeout, Desktop run, full profile and migration ACCEPT remain outside that evidence.
3. **ForkSync, independent replay.** Use the [public fixture](../tests/directed/test_review_evidence.py) with both original targets pinned and with IMPLEMENT supplying the same pair when absent. Replay separate and combined successes, a missing line, an unrelated build, duplicate matches, a failed child, a stale candidate, interruption and the reversed product. A failed command cannot supply even a previously printed success. Check the destination, validation count and evidence after restart. Distinguish verbatim captures from constructed cases. No replay authorizes another candidate.
4. **Use the existing review loop.** On a new candidate check the applicable behavior directly during readiness or use a qualifying retained witness. Reserve `scheduled` for an identified lane that actually emits the controls. These focused observers are outside the current 42 lanes. A missing observation after a valid full run can use the existing evidence-only follow-up on unchanged premises. A changed candidate needs fresh qualification and independent final ACCEPT.
5. **Stop when the pair works.** Keep the two controls in project guidance. Require no new generic matcher, model role, unconditional validation lane or scenario registry in ForkSync. Record any ambiguity for independent review using existing evidence. Do not introduce a ForkSync-specific extension in OpenCode.

| Published complete output line | What must already have passed |
|---|---|
| `kit silent recovered requests=2` | Withhold the first headers through the deadline, authenticate exactly two requests and verify the healthy reply, identity and mode. |
| `kit stall refused requests=1 spare=unused` | Flush the headers and three promised body bytes, hold past the deadline, observe the expected refusal after exactly one authenticated request and leave a valid second response unused. |

From `packages/desktop`, follow the [native setup](https://github.com/DmytroOrlov/opencode/blob/3edb7b151e15e5fb1b5efc87fca0cec8b17f9208/docs/fork/validation.md#native-managed-service) and run these as separate foreground commands. Stop on failure. Use the combined group or both isolated forms. List the applicable alternatives under `operations` with `workdir` set to `packages/desktop`. The group covers both observations. In the order above use `"controls":[1]` for silent and `"controls":[2]` for stall. V8 accepts consistent repeats and retains the selected command indices.

```sh
python3 ../../script/n.py --extended cargo build --locked -p opencode-kit -p opencode-servers -p rune-core
python3 ../../script/n.py --quick bash ../../script/observations/native-admission/run.sh
```

Isolated alternatives after the same preparation

```sh
python3 ../../script/n.py --quick bash ../../script/observations/native-admission/run.sh --only silent
python3 ../../script/n.py --quick bash ../../script/observations/native-admission/run.sh --only stall
```

**Exit test.** Both correct repeats reach the validated fixture destination with one profile each. A broken or incomplete readiness claim cannot start validation. A scheduled claim missing at final review cannot promote. An evidence-only repair can reuse a still-applicable receipt. A changed tree requires fresh validation. The reviewer must reject targets that the broken control can satisfy even when they match exactly.

### What still needs product evidence

| Surface | Observed on the maintained product | Remaining work when applicable |
|---|---|---|
| Native retry | Removing body classification broke `stall` but `cut` still passed. A normal healthy probe took one request. | Keep the slow partial body and immediate close separate. A successful disconnect check cannot replace the stall. |
| Retired authority | In `same` and `rotate`, B completed before A was released. Held, queued and new A returned `AuthorityRetired`. A broken funnel retained the wire counts but changed the classification. | Require classification, ordering, zero new A traffic and continued B read, media and ticket access. Removing only the early check escaped the external oracle. Inspect synchronous entry when that guard moves. |
| Native lifecycle | Reducers and a read-only headless Desktop process exercised retries and replacement. A later acquisition can recover. | Keep windowed replacement, real concurrent waiters, live PTY retirement, SSE, upgrades and packaged F04 separate. Do not apply the single-probe request count across process acquisitions. |
| Served Web | The observer checked served assets, keyboard, pointer, touch, model pairs, variants, hidden and unavailable models, reload, failed writes, RTL, retry and localized painted telemetry. | Keep `identity`, `models` and `telemetry` distinct. Require the served build and actual path before claiming behavior. Check a broken product control before relying on a new success line. No Web production reversal was measured. |

Retain the AI static lane and the original parity, surface and export checks. A failing typecheck followed by passing runtime tests must remain red. Preserve actual child exit separately from process cleanup and the signal boundary at ZIP finalization. Keep both independent nested transport directions and the same-generation replacement control in focused coverage. Use synthetic services and no real credentials. Only the maintained project chooses which checks belong in its approved full profile.

**For each follow-up.** Run the same witness against a known broken control and a repaired candidate with the necessary production path active. Preserve the observation, exact command, scope, exit, skipped paths and cleanup. A clean checkout can repeat it without an engineer reconstructing a temporary driver. Select costly checks by applicability and obtain the required evidence on the actual candidate. No new waiver or compulsory broad build for every change.

### Spend the validation budget where it changes a decision

| Operation on the accepted run | Duration | Share of 49m06s |
|---|---:|---:|
| IMPLEMENT including tools | 22m57s | 46.7% |
| Independent reviews including tools | 4m03s | 8.2% |
| Complete native profile | 21m37s | 44.0% |
| Other controller work | 29s | 1.0% |

The exports contained 42 appearances of focused results, including two repeated log reads. The 40 distinct results had 30 zero and 10 nonzero exits, about 936 seconds already included in role time. Some shell wrappers returned zero despite failing children. Prefer direct foreground commands or preserved child status through cleanup. Do not grant a retry from a successful pipeline or a model summary.

After the HTTP repair, guardrails timed out at 120.42 s, took 241.084 s with the extended budget and later took 163.102 s inside the profile. First choose a realistic deadline. Then ask whether the focused repeat can affect readiness. The two focused durations total about six minutes, an upper bound on avoidable work in that instance. Earlier guardrails actually caught a size violation. Keep checks that change engineering decisions.

| Full-profile lane | Seconds |
|---|---:|
| CLI-RS machines deep | 545.267 |
| Desktop Cargo check | 164.988 |
| Desktop guardrails | 163.102 |
| Core | 71.580 |
| Rust AI | 67.154 |
| Client | 59.093 |
| CLI | 58.379 |

The retained `cli-rs-machines-deep` Bun log reported 15 passes. Its [plugin fixture](https://github.com/DmytroOrlov/opencode/blob/5b621b4efd2b5cb66dea350cbf1d51b9ce8d4730/packages/cli-rs/parity/machines/plugins.test.tsx) spent 273.5 s on plugin life, 73.5 s on manager keys, 61.8 s on manager views recovery and 54.1 s on diff viewer recovery. The first case alone used about 21% of full-profile time. The subsequent [CLI-RS breakdown](https://github.com/DmytroOrlov/opencode/blob/3edb7b151e15e5fb1b5efc87fca0cec8b17f9208/docs/fork/history/observations-5b621b4.md#cli-rs-cost) measured 287.1 s for 781 life paths, including 99.8 s of observations and 83.7 s of deliberate stalls. File reads took 0.45 s. The runs used different conditions. Cold dependency installation remains unknown. No safe speedup was demonstrated. Keep isolation and the negative timing controls. Revisit waits only with a signal that distinguishes late repaint and dropped input. Preserve path coverage, deep walks and fault controls. Adopt an optimization only with equivalent observations and measurable gains. Avoid editing unrelated upstream tests for a timing target.

## 3. Reduce operator work

**P1.** Start [3A](#3a-reconstruct-functional-commits) in parallel with the native handoff. [3B](#3b-keep-meaningful-milestones-visible) and [3C](#3c-collect-evidence-and-product-measures) do not gate it. Use existing records to show the finding, the origin of its targets, missing evidence and whether validation can be reused.

### 3A. Reconstruct functional commits

**P1 for any fork.** The operator selects the reference series for that fork. Its commits define the number, order, responsibilities and complete messages to deliver. The number of commits accumulated during development or migration has no bearing on the output count. Keep repository names, paths, feature lists and commit counts out of the shared algorithm.

Reconstruct the migrated tree on the selected upstream endpoint. Fold later fixes, tests and documentation into the commits whose behavior they support. Split changes within a file when responsibilities overlap. Preserve the entire resulting tree, including file modes and binary content. Read the full messages from the selected Git objects and preserve them byte for byte, including bodies, blank lines, trailers and final newlines. Preserve author identity, date and timezone. New parent or tree identities change commit IDs.

**Acceptance.** Verify the exact selected count and order, each commit’s scope, the original message bytes and author fields, and final tree equality. Never silently add, omit or combine selected commits. Shape the series before validation and final ACCEPT so both cover the actual delivered tip. Keep operational checkpoints separate.

[FR-013](../specs/001-directed-maintenance/spec.md#functional-requirements) currently implements a single commit above the endpoint. Series delivery requires updating ancestry checks, validation, independent review, restart and protected local advancement together. A single-commit result cannot satisfy a request for a longer series.

#### Current OpenCode series

The operator requires **exactly five commits** for the current fork. They cover validation infrastructure, the three current features and the external-directory revert. The table runs from oldest to newest. Subjects identify the reference commits. Each linked Git object supplies its complete message.

| Order | Reference | Original subject |
|---|---|---|
| 1 | [`6586a2a8c1`](https://github.com/DmytroOrlov/opencode/commit/6586a2a8c11817c383fff2b34c2afa4c75b36472) | `chore(validation): qualify native headless test infrastructure` |
| 2 | [`05fdd1cc5d`](https://github.com/DmytroOrlov/opencode/commit/05fdd1cc5d251d3ef34355c566b05b1a998dd817) | `feat(opencode): enforce verified TLS CA policy across V2 runtimes` |
| 3 | [`b16c06b085`](https://github.com/DmytroOrlov/opencode/commit/b16c06b085719c8156b08e78493c5f4913b59e1f) | `feat(session): make long-running agent turns resilient to failures` |
| 4 | [`fbd9073b95`](https://github.com/DmytroOrlov/opencode/commit/fbd9073b95ed5d262132b0ea926669f8881dfd82) | `feat(opencode): add attempt-scoped generation telemetry` |
| 5 | [`5b621b4efd`](https://github.com/DmytroOrlov/opencode/commit/5b621b4efd2b5cb66dea350cbf1d51b9ce8d4730) | `Revert "feat(core): stop asking for external directory access by default (#53585)"` |

The later [starting fork](https://github.com/DmytroOrlov/opencode/commit/6bf8b54212e22a5f171e639f1db08a9dec768323) has the same five responsibilities in order at `3278477fe9`, `e15cf1c949`, `1209e2be80`, `07302d02b6` and `6bf8b54212`. The five messages returned by GitHub match the reference messages. Verify raw Git objects for byte equality when reconstructing the series.

Keep the revert limited to its original purpose. Include subsequent observer changes in the appropriate commits above. They add no extra commits to the requested series.

**Historical evidence.** The earlier commits corresponding to these rows were `0362bceb02`, `48db27ae80`, `da4d07b9c9`, `e399d3e947`, `a19d5e2ca2` in order. 666 distinct historical paths and 671 reconstructed paths, 660 common, 11 new and six absent. Of the common paths, 629 had one historical owner. All 629 retained that same sole ordinal in the reference series, 93.7% of the 671 paths. The remaining 31 common paths had shared historical ownership. In the reconstructed inventory of the maintained product, 552 of those 629 paths retained F0 content or absence with no upstream change. These are path-level observations from this case. They do not establish hunk ownership for another migration.

### 3B. Keep meaningful milestones visible

The retained log showed two shapes, an independent rejection, repair, validation and final review. The operator's transcript preserved little beyond initialization, a transient identity recheck and completion. Make durable milestones readable in terminal history while keeping transient updates replaceable. Use the same retained facts as status and keep JSON stdout clean.

An illustrative terminal transcript follows. Counts appear only when established.

```text
Preparing update · 290 upstream commits
Engineering · 12 draft conflict paths
Independent readiness review · 2 blocking findings
Engineering · repairing findings
Readiness passed · starting validation
Validation · 41 selected checks
Final independent review
Accepted locally · 77c811bea6 · test-9b31ad
49m06s · 5 model turns · 1 full validation
2 findings resolved · 5 knowledge proposal records
```

Show current activity, last actual event, wait or block reason, retained evidence location and safe next action. A temporary unknown child identity recovered without intervention at about +14 s. Distinguish automatic rechecks from a stop requiring action. For HOLD explain what is saved, whether writers are released, what remains unknown and what resume would actually do. Never suggest replay while effects are unresolved. Check real TTY, redirected stderr, narrow terminals, cancellation and JSON consumers. Avoid printing sensitive tool output.

### 3C. Collect evidence and product measures

Provide a read-only diagnostic bundle from existing records. Include revision and tree identities, baseline, target, shaped candidates, effects and timing, review and finding history, applied and pending knowledge, focused evidence, receipts, cleanup, relevant logs and a manifest with hashes and explicit omissions. Keep original records immutable. Scope collection to the requested batch. Exclude credentials, unrelated sessions and private environment data. Identify sensitive source and chat content before sharing. Verify archive integrity and report the local path. Support the operator's optional `cpf <bundle-path>` handoff when requested and available. Missing clipboard tooling must leave a usable archive. No implicit upload.

**Exit test.** An operator can distinguish HOLD, assisted recovery, local acceptance and publication status, collect the evidence for both historical cases without modifying either, and identify missing cost or effort data. No hand-written per-run collector is required.

## 4. Simplify decision ownership

Use the [five architecture questions](v0.2-design.md#directed-maintenance-architecture-review) and [incident history](writer-admission-2026-12-22.md#where-the-project-repeated-itself). The immediate goal is that equivalent writer evidence leads to the same authorization on first use and recovery. The operator excludes changing OpenCode to simplify ForkSync. Use its existing supported observations. The previous SQLite finality experiment remains a model. It supplies no new authority to remove shutdown, event checks or independent review.

### Correct writer admission first

1. Freeze the [counterexamples](writer-admission-2026-12-22.md#reproduction-across-roles). Seek an [independent challenge](writer-admission-review.md) to the causal claims and proposed remedy. Require a failing baseline, positive control and a counterexample to the reviewer's own preferred design. Keep unrelated controller expansion separate.
2. Establish **one decision for a pending unsent prompt** at the existing call site. An idle requested session can coexist with a busy owned service. Never set the possibly-sent marker or POST on a negative, missing, expired or contradictory admission. Reuse the existing durable intent and exact prompt. Keep prior veto, authority, session, process, Git, disk and budget checks. Check retained admissions again when recovering or relying on a past turn. A change in representation cannot erase a veto.
3. Separate safety from recovery. First make every unsafe dispatch impossible under the stated observations. Then test which transient, well-formed observations can safely wait in the same invocation. Use one deadline bounded by the original quiescence allowance and remaining applicable budgets. Pass the remaining time through nested reads and sleeps. Never renew a prompt deadline or spend an extra turn on a poll. Preserve the distinct policy for ongoing work after dispatch.
4. Before sending after any wait, repeat the full applicable inventory and verify that previously observed activity has an adequate explanation or release proof. Check session and job descendants, inbox, approvals, process identity, PTYs, current decisions, checkpoint, files, refs and interruption. A disappearing ID alone cannot rule out writes or surviving children. Unexplained edits, identity conflicts, malformed evidence and unknown effects block action. Hold on unresolved activity by the deadline. Do not filter by a different directory, kill user sessions or reserve the entire profile.
5. Retain the rejecting read with the existing private evidence and link it to the effect, including time, scope, reason, available ownership evidence and remaining allowance. Distinguish observed activity from proven checkout writes. Show the operator the blocked action, send status, last protected checkpoint, whether a retry can spend a turn or repeat validation, evidence location and safe next action. Keep unrelated session content and credentials out of the report.

**Qualification for another controlled attempt.** Demonstrate the clean case, every changing read position across roles, prior-to-intent activity, confirmed unsent restart, lost acknowledgement, post-export and late veto, dirty checkout, surviving jobs, expiry and interruption. Prove no duplicate effects and no advancement on unresolved evidence. Exercise normal user activity on a separate service and activity on the owned server independently, with the unchanged executable, isolated profile and local scripted provider where supported. Test the actual supported process boundary. Document any remaining unobservable race and ownership assumption. A test on a stub alone cannot establish native coexistence. A change to the controller core, new OpenCode release or completed 3A is unnecessary for this bounded experiment.

### Preserve progress and start a fresh trial

| Existing evidence | Correct treatment |
|---|---|
| Real `b-a47068d8`, draft `7446979682`, prompt recorded unsent, local destination at F0 | Preserve the original clone, journal, refs, logs and diagnostic capture. Keep it exclusive while release is unresolved. No automatic resume, retirement or reinterpretation. There was no dispatched model work to carry over. |
| Same-batch recovery in a disposable copy or an explicitly authorized compatible batch | Re-read the frozen contract and reconcile any pending effect under the repository lock. Preserve checkpoint, identity, consumption, objections and exact applicable receipts. An unsent intent can cross the boundary once after rechecks. A possibly sent request requires reconciliation. A [negative stored admission](writer-admission-2026-12-22.md#what-a-local-fix-can-and-cannot-preserve) must block dependent authority even when the send was unique. Continue observing the real work without replay or destructive rollback. Never manufacture an acknowledgement or restore over unknown changes. |
| Completed work followed by a HOLD | Verify the last attributable checkpoint separately from uncheckpointed changes. A valid unchanged receipt may remain applicable. A changed candidate needs fresh qualification. Conflicting or incomplete evidence stays visible. Unsupported records must remain recoverable under their original version or hold explicitly. |
| Operator's fresh start | Use a separate, clean, dedicated clone, establish safe separation from old writers and approve a new plan. A new batch repeats mechanical setup. Do not import the old journal, charged intent, acceptance or validation authority. Record both attempts against the same wanted outcome. |

For a comparable retry recheck F0 `6bf8b54212`, U0 `9b31adad77`, target `e143468798`, executable and effective ForkSync build. The [tag is different](writer-admission-2026-12-22.md#what-survived-the-real-stop). Record intentional changes. Keep model, approved behavioral scope and recipe comparable. Preserve the evidence whatever the result. Separate controller progress, useful behavior, operator time and cost. Do not treat a manual restart as uninterrupted autonomy.

### Decide whether further replacement pays

The originally reviewed directed code had 9,414 Python lines with 3,009 in the controller. [v7](../specs/001-directed-maintenance/testing.md#runtime-citation-regression) moved from 9,595 to 9,775 directed lines. At [v8](../specs/001-directed-maintenance/testing.md#runtime-operation-regression), 19 modules have 9,896 lines and 344 function definitions including nested ones. The controller has 3,019 lines, results 1,304, first run 1,152 and native 1,126. Measured controller overhead was about 1% of the accepted run. The reason to simplify is to lower change cost and reduce inconsistent decisions. The suggested 4,000–5,000 directed lines, 500–800 controller lines and 400–600 result lines are exploratory estimates. A threefold cut has no evidence behind it. Avoid line quotas, test cuts and moving the same complexity elsewhere.

| Option | Experiment | Reason to reject |
|---|---|---|
| A. Consolidate in place, the default | Reuse current owners and delete the competing admission path. Compare a caller-side guard with one operation that returns the actual evidence used to admit the prompt. | Multiple places can still independently grant authority, or restart bypasses the rule. |
| B. Replace one decision at a time | In a disposable copy, derive a decision from the same observed facts and durable intent. Keep I/O at the existing boundaries. Replace a complete decision and remove its previous implementation in the same change. | Two engines, a translation layer, a parallel journal, more persistent states or no measurable reduction in decision paths. |
| C. Full rewrite | Compare its obligations on paper against A and B, including old effects and previously proven mechanisms. | No evidence currently justifies the migration and parallel maintenance cost. Do not start a second controller. |

In B, the smallest candidate is a side-effect-free decision over existing facts. It can request a bounded observation, explain a HOLD, authorize one named effect, or recognize completion. The existing executor still holds the lock, records intent before external work and reconciles the outcome before dependent work. Existing Git, process supervision, checkpoints, native validation, budget and exact local compare-and-swap stay with their owners. No permanent wrapper around two controllers. If there is no old path to delete, stop at A.

Only examine later decisions if the first comparison pays. Derive open findings and vetoes from ordered retained events where complete. Recompute receipt applicability and readiness from frozen identities where possible. Preserve irreducible facts such as possible dispatch, charges, contradictory observations, validation launch permission, native exit and ref outcomes. Inventory historic instruction versions by unresolved batch, diagnostic replay and archived use before retiring any reader. Retain frozen bytes and historical rejections. Delete no compatibility path on age alone.

The earlier small refactor on `76e6f0f9` applied to `fbfb3256`. [Review evidence](../tests/directed/test_review_evidence.py) and [grammar](../tests/directed/test_result_grammar.py) tests passed on both copies, 25 distinct tests under Python 3.13 with Linux process adapters. Review shared observation-prefix comparison, current versus historical evidence checks, recipe process handling and duplicated reports separately. Retain public prompt fields and distinct F0 and candidate exit policies. Those checks did not qualify macOS recovery.

**Decision test.** Use the same deterministic traces for A and B. Vary timing, duplicate and reorder observations and inject restarts around every effect. Include bare JSON, competing decisions, partial history, veto resolution, background work, interrupted shutdown, validation launch uncertainty, budget expiry and CAS before or after a lost acknowledgement. Compare actual sends, validation launches, journal and ref outcomes under recovery. Use explicit expected outcomes where the old controller is wrong. Reverse each proposed guard and demonstrate that the test fails. Count independent decision sites, durable states, transitions, files touched by a representative change, code removed across the repository, tests, operating cost and human interventions. Require zero extra mandatory turns or validations. Select B only if it preserves guarantees and demonstrably removes complexity. Keep A if it wins. No redesign is a prerequisite for measuring the next wanted update.

## Compare endpoints on the same history

The direct route reached T in one accepted batch. It remains the preferred working choice for this interval. The recommender did not select it. The following retrospective comparison uses the original 666 fork paths, segmented upstream comparisons and object-identity checks on repeated paths. The count before E is the number of upstream commits from U0 through E. The path columns count intersections with that fixed historical fork set on each side. A repeated path contributes to both columns.

| E | Commits through E | U0 → E paths | E → T paths | Repeated | Sum |
|---|---:|---:|---:|---:|---:|
| Direct `9b31adad77` | 290 | 64 | 0 | 0 | 64 |
| v2.6.5 `ef2f9ae1` | 53 | 37 | 40 | 13 | 77 |
| Before HTTP split `4a1cfcf7` | 96 | 47 | 37 | 20 | 84 |
| v2.6.6 `e3c3743b` | 108 | 51 | 31 | 18 | 82 |

The [native exchange change](https://github.com/DmytroOrlov/opencode/commit/f9bf6d189895b1e145e35870250403deed0bbfd3) arrived at position 97. No conflict count, actual intermediate fork delta, model cost or validation outcome for a split follows from this table. A second accepted endpoint usually adds a full engineering, review, validation and delivery cycle. This run's 1,297 s profile only measures one such cost.

Use the existing [endpoint comparison](endpoint-selection/README.md) now with complete Git history and a clean historical F0 maintenance branch. The archive's tree inventories alone cannot run a three-way preview. Do not use current dev, the accepted checkout or the historical HOLD. Verify the exact F0 before invoking the evidence-only command.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
test "$(git rev-parse HEAD)" = a19d5e2ca252ca51a1f1afb653d2ed9327329e69 &&
forksync directed recommend \
  --upstream ac31884e0c86bb879844f2832257c6fa8d503314 \
  --target 9b31adad77abef9b98e00ac0453dd05cc91c4e41 \
  --candidate ef2f9ae17919433a12d83d59501bf49108c1fffb \
  --candidate 4a1cfcf71a2ecfa5c8f511e741ba5a5a7a482b68 \
  --candidate e3c3743b1e6f91018000aa4c810be9871805cf83 \
  --evidence-only --json
```

Inspect actual conflicts, owner changes, removed or moved paths, changed-again work, deferred seams and the heuristic's own candidate. Preserve any disagreement with the table and explain differences in scope. Among these three splits v2.6.5 has the lowest peak overlap and least repeat exposure. If previews show a real advantage, propose a separately approved direct versus v2.6.5 trial with identical starting pair, T, model, obligations and comparable environments. Count both batches, all retries, repeated work, human effort and semantic outcomes. No automatic routing, fixed commit threshold, paid trial or requirement to wait for a larger interval follows.

## Measure the whole update

Keep the approved batch and the operator's complete intended update as separate units. Use four outcomes to choose the next iteration.

| Outcome | What to retain |
|---|---|
| Autonomy | Approval to local delivery, interventions, stops, resumes, manual repairs, earlier attempts, handoffs and history reconstruction |
| Behavior | Actual owners and decisive controls, retained upstream behavior, later defects, static checks, receipt applicability and release boundaries |
| Time and money | Wall and active time, tool time nested inside turns, full runs, model usage, known charges and quota impact with units and source |
| Human effort | Hands-on minutes for preparation, diagnosis, coordination, repairs, evidence collection and publication, separate from waiting |

The accepted run used 223 unique assistant messages, 218 tool-call finishes, five stop finishes and 254 tools. Reported token fields were 511,533 input, 53,566 output, 48,415 reasoning, 39,522,956 cache reads and zero cache writes. Retain each field separately. The native cost sum was zero. Actual billing, currency, subscription impact and hands-on minutes were unknown. The earlier 1,486.3 s HOLD plus the successful 2,946.1 s alone account for at least 4,432.4 s of active work. Preserve earlier failures and assistance in the whole-update record.

For the next wanted update, recheck the actual dev tip and merge base, the approved target, frozen recipe and applicable checks. Keep `9b31adad77` as the historical reference. Use a fresh dedicated clone and preserve all previous attempts, including the [December 22 stop](writer-admission-2026-12-22.md). Capture first-read owner discovery, material proposals inherited by a new clone, runtime findings missing a label or decisive target, corrective turns and late defects. Count every full run and record what justified any repeat. After delivery, inspect the exact result independently, try the applicable project checks and confirm a new clone inherits the verified knowledge. Record late findings beside the historical verdict. Distinguish local delivery, pre-push readiness and packaged release. Evaluate engineering capability, controller autonomy and semantic preservation separately. A single success cannot establish 99% useful autonomy.

**Defer** additional review roles, a generic test language, automatic endpoint routing, speculative JSON expansion, an unmeasured controller rewrite and a repeat of the same paid migration solely to improve statistics. Reopen a decision when a concrete failure, measured saving or demonstrated simplification warrants it.
