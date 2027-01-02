# Five OpenCode attempts, no branch ready for the next update

**2 January 2027 · HOLD. Keep the accepted fork at `18998bc090`.** Four of the last five real native-goal attempts produced a series that passed the recorded history checks. None qualified a replacement. None demonstrated a second real update from its accepted output. This is the measure on which progress has stalled.

The latest prototype caught a serious error before the owner switched. It also let the migration finish with a problem we had already reproduced on the previous target. **The migrator needed the same feedback that ForkSync gave the reviewer after the goal ended.**

## What the owner got

| Real attempt | What improved | What the owner still lacked |
|---|---|---|
| [R1](mac.md#opencode-fork) | Two commits prepared | Seven conflicts during the third change. No complete series. |
| [R2](mac.md#reading-the-fork-results) | Clean history, working standalone PTY and split Web build | Runner errors in commit 3, two browser timeouts and a stale rate. |
| [R3](mac.md#third-run-and-matched-checks) | Same runner selection passed 374/374. Rate calculation corrected. | Standalone PTY regressed, split build broke, browser checks still timed out, stale rate persisted. |
| [1 January](mac.md#isolated-migration) | One goal completed. Five commits matched the tested tree. | Device tests failed alone, focus was lost and the operator had to decide HOLD. Four full profiles. |
| 2 January | Separate check and review results, private report, durable candidate, zero full profiles recorded. | Same device setup failure, lost deletion, incomplete Web evidence and misplaced model tests. Checks and reviewer both advised HOLD. |

This series counts real OpenCode goals R1–R3 and the two January migrations. It excludes small fixtures, observer-only work and repairs to the input fork. [Five fixture trials included reuse](mac.md#shipping-fixture). Earlier systems [did deliver some updates](../legacy/specs/001-directed-maintenance/research.md#trial-index), including the ten-commit and 290-commit batches. One large assisted acceptance [needed substantial later repairs](../legacy/docs/v0.2-experiment/opencode-migration-lessons.md#where-old-evidence-stopped-being-sufficient). The [two 27 December attempts](../legacy/docs/reviews/2026-12-27/03-evidence.md#same-target-two-supervised-scala-trials) and [29 December attempt](../legacy/docs/scala-qualification.md#opencode-delivery-and-recovery-29-december) stopped before delivery.

Both January attempts used `openai/gpt-6.2-sol-fast#low`. Elapsed time fell from about 191 minutes to **72m06s**. The fork, target, automation and scope changed. The difference cannot be attributed to prompt wording. Independent commands took about 110 seconds and review 52 seconds. The migration occupied 4,111 seconds over six recorded rounds. Removing review would save little and lose useful findings.

## Recurring failures in one place

| What keeps happening | Earlier evidence | What happened on 2 January |
|---|---|---|
| A shared process hides missing setup | [PTY passed 24/24 with process tests but failed 0/8 alone](mac.md#third-run-and-matched-checks). [Devices then failed 0/11 despite 27/27 grouped](mac.md#what-repeated). | PTY passed 8/8 alone. **Devices again failed 0/11 alone**, despite 46/46 grouped. The host changed, the dependency survived. |
| A removed file returns, or its absence looks accidental | [R1–R3 stumbled on the intentionally absent root instructions](mac.md#opencode-fork). Earlier replay [revived files under a deleted package](opencode.md#historical-evidence). | The candidate silently inherited the upstream root `AGENTS.md`. Its own guide still requires deletion. Review hid that path. |
| The check stops measuring the user action | [Browser timeouts and OCR failures](mac.md#observer-review), then [green Web checks missed broken Escape → Enter](mac.md#new-evidence-and-limits). | The action is now exercised. The primary button label and the required observation diverged. Six zero exits missed the same marker. No reproduced keyboard failure this time. |
| A reconnect pass stands in for other recovery cases | [The December control](../legacy/docs/scala-qualification.md#what-the-project-still-has-to-prove) distinguished restarting from discarding stale data on an open stream. R2/R3 retained stale rates. [1 January covered late events](mac.md#new-evidence-and-limits). | Three earlier trees covered all four cases. Only restart ran on the delivered tree. Actual stale display remains unknown. |
| Correct history metadata hides misplaced changes | [R3 moved six observer files into validation](mac.md#third-run-and-matched-checks). | This time the same file spans commits 3 and 4. New model-only scenarios landed in telemetry. Per-file ownership looks unchanged. |
| The map lags behind upstream | [The old SDK testing export disappeared](mac.md#what-repeated). | The code moved to `packages/ai/test/lib/testing.ts`. The candidate's `seams.md` still points to `ai/src/testing.ts`. The old import failure was not reproduced. |
| A test count or model status overstates coverage | [R3's 36 SDK passes no longer covered the same concurrency](mac.md#third-run-and-matched-checks). On 1 January the same tree gave 65/65 and 63/65. | Goal complete, turn succeeded, nine final draft exits zero. Only seven covered their stated scope. 28/29 counts independent commands, including overlapping tests. |
| Delivery rules grow around the evidence format | [An unfenced report stopped review](../legacy/specs/001-directed-maintenance/research.md#trial-index). [Figure 1](../legacy/design-history/product-architecture-review-2026-12-27.md#12-figure-1--where-the-product-lost-sight-of-the-goal) describes inventory reconstruction. | The prototype parses Bun failures, scans test source, normalizes Python syntax and checks entire lockfiles. Four draft audit issues enter the final decision regardless of relevance. |
| The operator fills product gaps | [Earlier coordination](../legacy/design-history/product-architecture-review-2026-12-22.md#the-coordinator-repeatedly-became-part-of-the-product) and [232 polls on 1 January](mac.md#what-repeated). | A real report and two session records now exist. A clean unattended run, intervention count and real reuse remain unverified. The local launcher changes are outside the published revision. |

## Where this migration lost the result

The prepared fork [`18998bc090`](https://github.com/DmytroOrlov/opencode/commit/18998bc090c254ac42bf6432280b09ba6ed0e2e5) was five commits above `9b31adad77`. The [target](https://github.com/anomalyco/opencode/commit/5587ac380d8d590c2fa9ea99a008b441123be5cf) was 1,511 commits ahead of the base and 34 beyond the previous target. The private candidate was `aa96a081f17e`, tree `253002a8e962`. The saved parent chain starts at the target. The five author lines and messages agree by position. Nine draft records refer to that tree before the split.

### 1. Devices failed before pairing

The [upstream test](https://github.com/anomalyco/opencode/blob/5587ac380d8d590c2fa9ea99a008b441123be5cf/packages/server/test/devices-integration.test.ts#L196) and candidate share blob `df6211df04`. The fork guards route creation and listening. The device test starts both without initializing verified trust. Of 17 top-level server test files found by scanning for direct route creation or process start, this was the only one missing the fixture import. The process test loads it for the shared runtime.

The [existing warning](https://github.com/DmytroOrlov/opencode/blob/18998bc090c254ac42bf6432280b09ba6ed0e2e5/docs/fork/keepers.md#L19-L23) and [actual migration skill](../skills/forksync-rebase/SKILL.md) already called for fresh processes. No exported draft command names this test. Independent check 27 exposed the startup refusal in **0.761 seconds** of child time. The log shows the trust check rejecting startup in both route creation and listener admission. Check 28 combined seven files, including process and devices. That success cannot clear the standalone failure.

From `packages/server` on the prepared tree, the focused reproduction is

```sh
python3 ../../script/n.py --quick bun run test test/devices-integration.test.ts
```

The previous upstream passed 11/11. The new upstream changed pairing from words to tokens. There is no current upstream execution in either check set. The stack implicates the fork's test setup. Pairing and revocation remain unproven. Compare this file alone on the clean selected target if attribution is disputed. Keep the guard and refusal controls intact.

### 2. The reviewer could not see a lost deletion

The [fork map](https://github.com/DmytroOrlov/opencode/blob/18998bc090c254ac42bf6432280b09ba6ed0e2e5/docs/fork/seams.md#L153) explicitly preserves the deletion. Original commit 1 deletes the file. The candidate and [target](https://github.com/anomalyco/opencode/blob/5587ac380d8d590c2fa9ea99a008b441123be5cf/AGENTS.md) contain the identical root blob `096c6baf1c`. This is a confirmed contract regression missed by both verdicts. There is no evidence that these instructions affected this run.

```sh
for ref in fork onto result
do
  printf '%s\n' "$ref"
  git ls-tree "refs/heads/$ref" -- AGENTS.md
done
```

The local `Review.freeze` excludes instruction files from source and both patch sets. Keep their contents outside the review context. Give the reviewer the path, existence and blob ID for each revision. Package-specific instructions and ForkSync's own `AGENTS.md` are separate.

### 3. Web checks returned success with incomplete evidence

| Draft checks | Recorded | Nonzero exit | Zero with missing observations | Credited |
|---|---:|---:|---:|---:|
| Telemetry | 13 | 7 | 6 | 0 |
| Resume | 12 | 6 | 3 | 3 |
| Other checks | 94 | 34 | 0 | 60 |
| **All trees** | **119** | **47** | **9** | **63** |
| Of these, final tree only | 9 | 0 | 2 | 7 |

These are distinct combinations of tree, directory and arguments across 34 trees. The same incomplete signal recurred on successive trees. The 25 browser commands account for 1,295 of 2,437 recorded child-seconds. Durations may overlap. They do not measure avoidable wall time.

- **Keyboard.** The candidate's `served-web.mjs` lines 384–423 assert the exact live name and print it after reopening and pointer checks. The new name includes `Fixture / Alpha`. The [recipe](https://github.com/DmytroOrlov/opencode/blob/18998bc090c254ac42bf6432280b09ba6ed0e2e5/script/n.py#L192-L202) expects `Alpha` alone. The candidate guide documents the new name. All six zero exits missed just the primary marker, consuming 518 child-seconds. Preserve the live accessibility assertion. Emit a stable observation after both actions succeed.
- **Recovery.** The unfiltered driver passed on `838050b4`, `5a7ad455` and `0597cec7`. The final `restart` selector left out prefill, decode and deletion. The last three zero exits each missed those three observations. Recheck the unfiltered driver on the delivered build.
- **Model selection.** The reviewer correctly distinguished a successful exchange and a held fallback write from [cross-owner compensation](https://github.com/DmytroOrlov/opencode/blob/18998bc090c254ac42bf6432280b09ba6ed0e2e5/docs/fork/keepers.md#L732-L738). Start at A/B, exchange to B/A, choose primary C, then reject the old fallback write before commit. Require C/B. This case remains open. Also check pointer-opened fallback with a screen reader. Both `host.rs` and `split.rs` translate a composer return to the primary key in that branch. This is a static risk.
- **History.** In `served-web.mjs`, candidate commit 4 introduces `observeHeldFallback` and `observePairExchange`. The [history contract](https://github.com/DmytroOrlov/opencode/blob/18998bc090c254ac42bf6432280b09ba6ed0e2e5/docs/fork/contract.md#L165-L181) assigns model selection to commit 3. Both series already touched that file in both commits. Compare the actual additions in each parent diff.

From the repository root on the matching Web build, use the two existing focused commands. Check the required observations as well as the process exits.

```sh
python3 script/n.py --extended node packages/cli/test/fixture/telemetry.mjs
python3 script/n.py --extended node packages/cli/test/fixture/resume.mjs
```

## What the product code explains

These locations refer to the **local prototype** based on [`756ea849cbab`](https://github.com/DmytroOrlov/forksync/commit/756ea849cbab259939e4bd0f33b94d4c82d2cd22). The published revision alone cannot reproduce this run. Scala line numbers refer to the collected source under `src/main/scala/forksync/goal/`. This review publishes findings only.

| Finding | Mechanism and consequence |
|---|---|
| Feedback comes after the goal | `Draft.scala` 53–60 returns the exit and a log tail. The project’s focused mode reports the child outcome. `Update.assess` later invokes `Draft.verify` and `Evidence.focused` to read required observations. `Evidence.scala` 140–144 discovers newly added server hosts at delivery. The migrator could receive nine zeros and still leave three material gaps. |
| Recorded Mac exceptions have no direct route to a decision | `Update.scala` 38–51 imports ten historical shell/video comparison rows as context. Neither decision path uses those rows to recognize a still-applicable failure. Devices were absent from that table. Preserve the actual exit and apply the project's existing rule only when its premises match. |
| Comparison is narrower than the agreed policy | `Evidence.scala` 58–73 and 195–215 requires one Bun assertion with a specific diagnostic shape before automatic comparison. Eleven setup failures never reached that branch. Zero upstream commands were recorded. A matching setup error alone cannot clear the case. |
| Even an eligible match can be blocked globally | Both `Draft.scala` 136–146 and `Evidence.scala` 207–212 require an unchanged entire `bun.lock`. Commit 3 added two workspace dependencies. On this tree the equality test fails for every file. No comparison was actually rejected this way in this run. Establish equivalence for the affected dependencies and fixtures. Keep uncertainty explicit. |
| Old draft audit issues can block independently | `Draft.verify` accumulates malformed records before filtering by tree. `Update.assess` includes every issue in HOLD. Two records on earlier trees lacked a focused result and two locations were invalid. Preserve these facts. Separate missing proof for this delivery from superseded attempts, while keeping unresolved safety or cleanup failures visible. |
| Review sees less than the operator | `Review.scala` 26–74 and 230–233 supplies summaries and selected source. The original checks lacked the first TLS error, already in the log. The reviewer asked to confirm it. Reading one result diff, the contract and checks satisfies the minimum read test. That cannot prove comparison of both series. |
| Recovery and assistance need stronger evidence | `Main.scala` 334–385 checks the initial user message and assistant pages. This cannot exclude later hints. `Update.run` starts writing the report before reconnecting even with saved advice. A failed offline recovery could replace a completed report with an incomplete one. This is a code risk. No such loss was observed. |

### Which version ran

The launcher recorded a modified checkout, with no digest of the running build. The frozen objective matches the saved plan. Both skill hashes match the collected files. The objective asked for served telemetry and reconnect. The collected `Draft.scala` adds **unfiltered** reconnect, separate checks for each new server host and explicit comparison of observations. Its wording for zero exits with missing evidence also differs from the frozen issues.

The source timestamps for `Draft.scala`, `Evidence.scala`, `Update.scala` and the update tests follow the review by about four minutes. The report and patch were written later still. Timestamps corroborate the textual difference. They cannot establish the exact executable. The generic fresh-process instruction was present. The stronger wording has no demonstrated live result here.

The 15 reported `update` simulations cover important cases, including reuse, interrupted submissions and conflicting advice. In `experiments/test-update.py` the shared-host fixture uses an existing PTY host, the match uses an unchanged lock and the archive case tests a truncated ZIP. The price change from 2000 to 200 is checked by the older `deliver` path in `experiments/test.sh` lines 410–419. A passing test count leaves the new-host, changed-lock, valid red archive and pricing cases on the public update path unproven.

### What the report gets right and what it misses

The report keeps the accepted branch, local candidate, check result, advice and cleanup decision separate. It correctly recommends HOLD. A reader still cannot tell that the root file returned, whether the current upstream was actually tried, or whether all four audit issues matter to the delivered tree. Report the failing assertion or setup, explicitly say when no control ran and distinguish an unexecuted case from a failed product behavior.

## What would show progress

1. **Use the existing failed case first.** Feed the recorded zero exits with missing observations, new device host, returned root file and misplaced model changes through the public update tests. Show that each is visible before the candidate is frozen. Include a control that preserves the correct behavior. No new model run is needed to test this distinction.
2. **Let the project report completeness during migration.** Give the same one goal the selected checks, native exit, missing observations and relevant comparison while it can still act. Keep evidence of earlier failures. Preserve independent checks and one final read-only review. No second repair loop or routine full profile.
3. **Measure the next real outcome.** Record the exact launcher build and assistance. Start once, obtain a branch the owner can accept, then update from that exact branch after cleanup. Record owner time and repeat failures. A shorter HOLD is useful protection but leaves this outcome open.

## Evidence and limits

This is a review of saved artifacts. No migration or test suite was rerun. The export passed all 11,412 manifest hash checks. The candidate identifiers, saved plan, two distinct sessions, review request and answer agree. The review copy of the checks matches the original. All 29 independent logs agree with their hashes, child exits, counts and cleanup. One config test was skipped. The 48 recorded nonzero exits comprise 47 draft exits and one independent exit. They do not imply 48 product bugs.

Of 121 draft directories, 119 appear in the check table. Of those, 117 have matching output hash references. The export excluded the private Git directory containing the draft logs. It also clipped four large patches and omitted files at its size limit. Eight supplied commit objects reproduced their IDs directly. For the two scrubbed TLS messages, using the [original commit message](https://github.com/DmytroOrlov/opencode/commit/291bb56fe57ab113fdd4467f9da6c47e2a293e92) reproduced both pre-export SHA-256 hashes and both Git IDs. This verifies all ten commit identities, author lines, messages and parent links. The export cannot independently reconstruct every tree or session action. No cost, packaged Desktop release, resolution of F04 or cancellation after restart is established here.
