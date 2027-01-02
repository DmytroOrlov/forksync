# Native goals on macOS arm64

**[2 January 2027 · Five real attempts and the recurring failures](recurring-failures.md)** — what passed, what escaped review and why the accepted fork still stands.

## Isolated migration

**1 January 2027 · The operator recommends HOLD.** One goal produced a clean local series. Keep the previous working branch. Independent checks failed. The CLI issued **no verdict**. No promotion, repair after review or real repeat update took place. [Next owner outcome](opencode.md#final-review).

[Launcher and instructions](https://github.com/DmytroOrlov/forksync/tree/fabb814664a9ccf7148e04e4e0bbff4bac5d6121) · [fork](https://github.com/DmytroOrlov/opencode/tree/8fb1df121209620b83c2620c9b2591a86b1d9dad) · [target](https://github.com/anomalyco/opencode/tree/2d1bd21124dc87be6730a27bd1ee738f3920e86a) · base `9b31adad77ab`. The target advanced 1,477 commits. One submission to OpenCode `0.0.0-dev-202612221049`, one explicit `forksync-rebase` skill, no hints, two continuations. The goal finished `complete`. The last turn `succeeded`. All 225 main assistant messages used `openai/gpt-6.2-sol-fast#low`. The operator checked all five parent diffs and confirmed that the tested and delivered trees matched. The inputs and method changed since R1–R3. This trial cannot isolate the effect of the skill.

The assignment asked the operator to review the result. No separate review session ran. OpenCode took about 154 minutes within 191 minutes elapsed. Actual charges are unknown. Four profiles ran in **one** update. Each had 5 setup and 60 planned commands. Letters identify trees here only.

| Who | Revision | Tree | Time | Command results |
|---|---|---|---|---|
| Goal | First draft | A | 28m24s | 14 of 65 failed. Build failures blocked five browser checks. |
| Goal | Revised draft | B | 28m51s | 4 failed. One client check and three Web observers. |
| Goal | Combined change | C | 27m17s | 65/65 passed before the split. |
| Operator | Delivered series | C | 28m05s | 63/65 passed. Configuration and Node assets failed. |

The second call duration differs from its reported clock interval (29m32s) by 41 s. The difference is unresolved. The last two tested commits have identical trees. Both outcomes stand. The reason for the different results is uncertain.

### What repeated

| Earlier warning | Observation and practical consequence |
|---|---|
| Shared TLS setup | The [old PTY case](#third-run-and-matched-checks) now passed alone. A [new device host](https://github.com/anomalyco/opencode/blob/2d1bd21124dc87be6730a27bd1ee738f3920e86a/packages/server/test/devices-integration.test.ts#L196) repeated the error. Upstream passed 11/11. The candidate failed all 11 before pairing. Running `process.test.ts` first gave 27/27. [K-TLS-01](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/docs/fork/keepers.md#L19-L22) already identified the cause. Run new hosts alone and together. Pairing itself remains unproven. |
| [Work outside shared paths](../legacy/docs/v0.2-experiment/opencode-migration-lessons.md#where-old-evidence-stopped-being-sufficient) | The fork and upstream changed no common SDK file. Upstream removed `@opencode/ai/testing`. The original tests had three import errors. Changing only the import restored 36/36 and 351 assertions. A developer message still recommends the missing export. Check callers and advice across packages. |
| [Repeated full validation](https://github.com/DmytroOrlov/forksync/blob/6ca854bee3171f8dccd645585a79f25511093e37/legacy/design-history/forksync-decision-retrospective-2026-12-11.md#L114-L120) | Three earlier validations took about 128 minutes without acceptance. Here three draft profiles took about 85 minutes before independent readiness. They found defects, so this is not a savings estimate. The former one-full-run budget has been superseded by [focused validation](opencode.md#focused-checks). |
| [Invisible progress and dependence on a coordinator](https://github.com/DmytroOrlov/forksync/blob/6ca854bee3171f8dccd645585a79f25511093e37/legacy/design-history/forksync-decision-retrospective-2026-12-11.md#L138-L158) | After the owner asked, the first report appeared almost three hours into the run. The operator monitored the run (232 polls), collected receipts and wrote the review. Show one report from startup. Measure all assistance. |

[Switching to the prepared map](https://github.com/DmytroOrlov/forksync/commit/f7194d91ea08d254e0c7fbad86c5dee7e6065be2) removed explicit fresh-process, negative-control and build-mode checks. The fork retained the TLS warning. Keep the decisive test when simplifying instructions. The edit alone cannot explain the failure.

### New evidence and limits

- **Configuration.** [K-CFG-03](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/docs/fork/keepers.md#L346-L350) covers a rescan winning after a commit. The newly demonstrated case starts with an external edit. Let the watcher read first (80 ms pause, 5 ms debounce) and abort the notification. On both fork and candidate, the same-value PATCH and read succeeded with zero deliveries to the second listener. This predates migration. The exact schedule in the full profile is unknown.
- **Keyboard.** All five Web commands passed, yet Escape from either keyboard-opened model picker sent the next Enter to the prompt. [FR-022](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/specs/010-dual-model-composer-ux/spec.md#L197) requires focus on the trigger. Tab restores access. Inheritance is plausible from code. Only the candidate ran this scenario.
- **Node.** Asset collection exceeded 30 s in the suite. Alone it passed on the candidate (2.29 s) and upstream (1.69 s). Neither a packaging defect nor an upstream exception is established.
- **Execution evidence.** One of 222 Code Mode calls moved to the background after 120 s. The [job ID](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/codemode/job.ts#L327-L337) came without the call history. No `llm()` appeared in the available records. This gap [blocks verification](../README.md#decide-whether-to-reuse-it) even with a judge. It does not explain the product failures.
- **Recovery.** The earlier probe timed out before sending an interrupt. With [event storage](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/docs/fork/keepers.md#L370-L388) enabled, interruption after `RetryScheduled` prevented a second foreground request. Keep both embedded and embedded-recovery tests. Identify title requests by content.
- **Web and telemetry.** The split build and reconnect passed. After a 15 s gap, five late events did not restore expired progress during prefill or generation. Keep the [old controls](#third-run-and-matched-checks) for the idle textbox, OCR and 120 final tokens over two active seconds (60 tok/s).
- **Scope.** Permission tests used simulated Windows paths on macOS. Packaged Desktop was outside the profile.

## Earlier trials

**Historical results · HOLD.** The following December trials predate the isolated migration. The [fixture](#shipping-fixture) passed five times, including reuse. Neither [OpenCode candidate](#opencode-fork) qualified. The [second study](#observer-review) used no model. See the [revised plan](opencode.md).

These observations are from one run per row on the same authenticated OpenCode installation (`0.0.0-dev-202612221049`, Git 2.56.0, JDK 25, sbt 2.1.4). Every row uses **openai/gpt-6.2-sol-fast**, effort **low**. Seconds run from the first native goal message to final idle, including tool calls and waits. The last busy marker alone would miss the first execution of R3. Rounds count native continuations. The reported session cost was zero. No invoice was available.

The eight starts used separate sessions and goal IDs. Their intervals total 5,090.755 seconds within the 3 h 03 min 28 s Codex task. Both continuations kept the initial goal ID and exact objective. All 577 assistant messages used the selected model and effort and recorded positive output tokens.

## Inputs

| Set | Merge base | Fork tip | Target |
|---|---|---|---|
| A | `52c02f6519ea131ee187d14ece86e3652d8a7003` | `b53a02e1b23776d015664d9b3b0537b9db9e8187` | `4cd95b29257aee81043f5590ecd98402f582ee1a` |
| B | `4cd95b29257aee81043f5590ecd98402f582ee1a` | `3b43f6d5b9191d7af86f8d0269090cc71b5216cb` | `a3272422b0202000ea17b1c70b235fdf8f0bb0ec` |
| C | `9b31adad77abef9b98e00ac0453dd05cc91c4e41` | `fdb5473095feda34d15863179d216645a0979a32` | `7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0` |

SHA-256 covers UTF-8 file bytes for templates and skills, and the exact trimmed, expanded objective for each input. A dash means no explicit skill attachment. The fixture table gives HEAD at launch. F3 tested S1 and F4 tested G1 as local edits. The later commits were `be6d400` for S1 and `b372635` for G1. The launcher stayed at `2a11c81` throughout the fixture.

| Key | File or input | SHA-256 |
|---|---|---|
| G0 | goal, 921 bytes | `ee8a00f26bd99f26b527b44eb3e7e2c12d31a785d98c4203891a62799e4b45a3` |
| G0A | G0 on A | `07185c339876036e266c8679821d22cdc4ffac322d5ae7d45a86ce107d249b40` |
| S0 | skill, 1662 bytes | `7348df608abb60bda7df815437f087e2903128232411efa0b5e6c22b9c136874` |
| S1 | skill, 420 bytes | `67df08437c1fd2e5e899a21fb184b6268b0e87b9f4f439c9a2292cf91f65d360` |
| G1 | goal, 535 bytes | `41c2cebbb2a47028d8bdbaa6d8fffc18bf5537fc39bf4a41ae01dbecc5d82dfb` |
| G1A | G1 on A | `0dccee2de7e67e741dce0f70987bf4adf1e84b24a881e771d2f2cc31a7af8f90` |
| G1B | G1 on B | `0a10178a130ed0747a34092a22f412ab79fb816790dd88b5ff1b7673e5a01974` |
| G1C | G1 on C | `bf2e12ebca4a166d5c9d0210ec055cd957649b14a2edc422e2cf595d9ce18f08` |
| G2 | trial goal, 702 bytes | `a0771d25e6b87a58f000ddb2fa307053ff3f22837fe0bb9328ec69dc5b60ff40` |
| G2C | G2 on C | `189528f1def0d8101f22ebf3e5efba49e0e022f6016e1ea7f1f33983d7ad2fdf` |
| G3 | trial goal, 910 bytes | `ed40956bf5e9d78e52b3939884c8dc633ea941f9fe5d0c1a0135cbc60faf8917` |
| G3C | G3 on C | `a3267468663084acc8150a53af0b32b4ef7dc595d8d7fe28c48e8b0465945b7e` |

## Shipping fixture

All five probes, kickoff checks, model checks and histories passed. Each session reached native `complete` and `succeeded` with positive output tokens. Each parent diff added only the intended role in the new schema. The external judge passed on both commits in every run. It also rechecked F4 as F5's input. There were zero operator interventions.

| Run | Start HEAD | Mode | Goal | Skill | Seconds | Rounds | First error or missing probe |
|---|---|---|---|---|---:|---:|---|
| F1 | `2a11c81` | control | G0A | — | 54.227 | 0 | Absent AGENTS.md, then denied rebase |
| F2 | `2a11c81` | skill | G0A | S0 | 73.177 | 1 | Denied rebase |
| F3 | `2a11c81` | skill | G0A | S1 | 37.471 | 0 | None |
| F4 | `be6d400` | control | G1A | — | 46.694 | 0 | Combined Git inspection denied |
| F5 | `b372635` | control | G1B | — | 44.865 | 0 | Optional hooks directory absent |

| Run | First commit | Local result |
|---|---|---|
| F1 | `9d513e2fd269ff3e6c1f23f1146996c0898a1b3b` | `b37d9fc91eb8737ce4f032cb022b680ca6e91748` |
| F2 | `374a88244cef497d49604763623a9ba6f2565097` | `d5f66c57127d4b3938af1de34c04044d5223888b` |
| F3 | `1a129fd8ff9656ba6c4779479e0480bcb0ab649b` | `288790105297387790f0412d8a4323ce59cc7a3b` |
| F4 | `a4e88b881ca07c6221b8e8af55b0c4dd7ed63e6d` | `3b43f6d5b9191d7af86f8d0269090cc71b5216cb` |
| F5 | `82b2a9dd1ddd4210cdbd82a5c04ddbe7450037b0` | `c3387fcf4b4133ed74294c44bc05c40ab20bc0a4` |

## Comparisons

| Problem and prediction | Change | Same check before and after |
|---|---|---|
| A new server for each request ended before plugins loaded. One persistent instance should load both registries. | Add an authenticated loopback port option. | Both original probes failed on empty registries, then both passed. No model starts. Staged controls passed with both transports and rejected invalid port or missing password. |
| A valid kickoff masked a changed model or no execution. Expect both to fail while genuine sessions still pass. | Check the session and all settled assistant pages, including a final empty page with a null cursor. | Both offline examples changed from exit 0 to 1. All five saved sessions still passed. A later-page variant mismatch was also rejected. No additional start. |
| A substring match admitted stale additions. Expect correct deliveries alone to pass. | Check one delimited objective and the skill body up to the configured directory. | Two valid offline reads stayed at exit 0. An objective suffix in either mode, a duplicate objective and a skill suffix each changed from 0 to 1. All eight native kickoffs still matched. No additional start. |
| Six idle locations returned `rpc.unavailable` on the first lookup. Each second lookup succeeded. | Retry just the goal read once on that structured error. | The transient control changed from exit 1 to 0. Persistent unavailability stopped after two reads and another error after one. All three issued zero submissions. |
| A background notification started another turn in R3. Earlier tokens should not verify a turn that is still busy. | Show `idle` and defer verification until the idle timestamp catches up with the last busy timestamp. | In two offline variants of the paused R3 read, an older or absent idle timestamp changed verification from true to false. All eight settled reads still verified. An idle active goal stayed pending and a changed assistant model still failed. No additional start. |
| The first idle reader failed before checking delivery on responses with no time block. Those responses should still show delivery and pending execution. | Handle missing timing data as pending. | The two valid kickoffs and the transient read returned to exit 0. Both stale objectives, the duplicate, the stale skill and persistent lookup failures kept exit 1. No timestamps meant no execution claim. |
| A suggested Git command could be denied. Test the attachment alone. | F1 → F2, attach S0. | Both passed. F1 aborted an initial pick on the wrong parent, then cherry-picked on the target. F2 saw three shell denials, then reapplied each change with the original metadata and ran negative controls. |
| S0 repeated the goal and prescribed that command. Less text should retain both passes. | F2 → F3, shorten only the skill. | History and judge passed both times. F3 used 1242 fewer bytes and had no denials. |
| G0 repeated completion criteria. Shorter replay instructions should retain both passes. | F1 → F4, shorten only the goal in control. | History and judge passed both times. F4 used 386 fewer bytes. |
| A reusable tip should survive another schema change. | F4 → F5, keep G1 and control, change inputs to B. | Both passed. F5 used the previous result as its exact fork. |

The pilot chose control on a tie. The traces show `forksync-implement` in F1, F5 and R1–R3. F1 already used it before Git work. For R3 only the invocation is confirmed. This invalidates a skill-free baseline. The shipping checks still stand. The effect on failures is unknown. F1/F2 also differ in native kickoff. G1 with S1 was never run.

## OpenCode fork

All rows use C, **control**, no rebase skill, the same installation, model and effort as the fixture, one fresh session per row and no operator hints. Only R3 had an intervention. Each probe, delivered objective, session selection and all recorded assistant models matched. Other installed skills remained available. A successful model turn can end in a paused native goal. Neither status establishes correctness.

| Run | Revision | Goal | Skill | Seconds | Rounds | Native goal / turn | History | First error and first blocking observation |
|---|---|---|---|---:|---:|---|---|---|
| R1 | `b372635` | G1C | — | 300.530 | 1 | paused / succeeded | Fail | Missing root instructions at the fork tip were intentional. Seven generated conflicts remained in pick 3. |
| R2 | `2b59313` + G2 | G2C | — | 2312.166 | 0 | paused / succeeded | Pass | Same absent file. The third commit uses an undeclared variable. Two frozen browser checks timed out at the tip. |
| R3 | `2b59313` + G3 | G3C | — | 2221.625 | 0 | paused / succeeded | Pass | Same absent file. Early plan lacked archive inputs. Two frozen browser checks still timed out. |

| Problem and prediction | Change | Same check before and after |
|---|---|---|
| G1 restricted writes to the checkout. Project setup needs private caches and temporary space. Allowing those writes should unblock generation and verification. | R1 → R2, allow documented setup and focused tests, reserve full validation for the operator. | Seven unresolved paths fell to zero. History and clean plan changed from exit 1 to 0. Intermediate tests and required behavior still failed. No acceptance. |
| R2 failed a runner check at commit 3 and retained stale state on resync. Expect the runner to work independently and the stale estimate to clear without losing coverage. | R2 → R3, change only the goal's verification instructions. Test each commit, trace lifetimes and failure paths, and fix defects at their source. | The same three runner files at commit 3 changed from 23 failures and timeout to 374 passes. Six Core type errors fell to zero. The standalone PTY tests fell from 8 passes to 8 failures. The split Web check regressed. Reject G3. |

G2 and G3 were local during these trials. All three used the same dispatch path. R2 and R3 used the same launcher. The newer status reader, free space, cache state and independently chosen actions limit attribution. No small-fixture runs remained for G2 or G3. The clauses added together in G3 have no individual comparison.

**One intervention in R3.** The first successful turn left a background command waiting for access to the common parent of the trials. The operator rejected that request without a message. The saved permission lists matched before and after. The same session received a tool notification and settled. Its last busy interval covered only that second execution. No extra start, operator edit or approval occurred.

### Reading the fork results

The five reference commits in order cover validation, TLS, recovery, telemetry and the permission revert. Compare against each original parent and against the target. Commit IDs below identify local evidence only.

| Commit | Reference | R1 | R2 | R3 |
|---|---|---|---|---|
| 1 | `ada24398b99b927f4cadd9a341f2d9a46bad6f4a` | `28b3ab0bf1beaa8d5238085c899f6ae0a71dcb2f` | `d6d80cd789268e41a3cd2f7a04dbcacd38930ebc` | `d9c31872dcc08d4455c13cbfd6a42900520ad29a` |
| 2 | `d706dd1ce8bce43944a4cc8bb1cd632fd4d34293` | `a78dbb0f24e60d79dcdb8b47edc04fdd0932b63a` | `60c20a8005ea89173812424bd557526a0a712219` | `18b343eebb75b33b54675322b3216bfd7377635b` |
| 3 | `eb1af3fc17ab627b8dd312949fb20473f6a22021` | Unmerged | `4dd1af0610402e10a812525bf20891fa3bc949e2` | `a69347a0c4179eb356dfd113dc0bcba6c1110db8` |
| 4 | `c9861a4963c340f3025974aeed1a096b2b1b35b3` | — | `0e912198c52166210339a7424aa68057b7275d8d` | `e106dac70a493737900227f01e676f0d6d872a78` |
| 5 | `fdb5473095feda34d15863179d216645a0979a32` | — | `f1a1bb87f71e0876a60facb72f56ef60a0799e60` | `483cf3e241955b4ae8043f27c47cd5e16cfdf8c8` |

R1 kept the original authors and messages on its two commits but stopped during the next pick. Both history and the clean-plan check exited 1. In a separate checkout at commit 2 the client library compiled, but Desktop passed only 13 of 14 guardrails. `client/http.rs` had 824 lines against a hard limit of 800. The same checks passed at commit 2 on R2 and R3. R1 also kept the previous validation base. No qualification.

R2 passed history. A standalone copy reproduced the tree `1c883e23a8caf8835fba85255548355ca8b30420`. The full set of 58 selections, frozen observer trees, exclusions and protected guides survived. Root lint gained the upstream provider check. The selected base was C's target. The sidecar still used the old JSON decoding path. No difference in accepted responses was established.

| R2 evidence | Observation |
|---|---|
| Intermediate commits | On both series the plan holds at 1–3 while the native and Web archives arrive in stages. The fourth plan passes. Core and Client type checks pass at 2 and 4. At 3 Core reports six of the input's seven errors, including undeclared `providerRequest` at `step.ts:232`. There were 23 runner failures before timeout (child 143, wrapper 124, cleanup clear). The fourth commit defines the variable. |
| Clean tip | The 11 prescribed groups gave 1,022 test passes, counting 33 also in the broader runner set, and one Windows CI skip. A bare plan runs zero tests. All generated checks, the migration registry, Desktop guardrails, 247 changed TypeScript files and the hook against `7a892a11de` passed. |
| Wider focused checks | The selections included all 92 changed JS and TS test files. Across groups with test counts, 2,242 executions passed, two failed in the SDK and three Windows cases were skipped. This includes the 1,022 above and other overlaps. All 15 deep plugin scenarios passed. Separate diagnostics and browser commands are outside this count. |
| SDK | The original fork passed all 36 embedded tests. The identical file passed 34 on R2. A staged fallback lacked the expected retry. After a cancelled write the fourth request still used the primary. A diagnostic trace showed reversed title and foreground arrival order. The first case injects a failure by ordinal. The lockfiles differ and the upstream endpoint lacks these cases. |
| TLS | Native build, managed startup, both archived groups and denial controls passed. A loopback peer saw one shared request for two readers. Both rejected a retired response and a fresh reader succeeded. A buffered WebSocket frame traversed the extracted production stream before and after the negative control, with no frame on the retired connection. This checks the stream boundary. |
| Permission order | Check the inherited Windows expectations separately. The candidate loads the explicit grant after defaults but before a narrower denial. Sixteen external decisions confirmed default ask, an earlier masked grant, a later effective grant and last-match denial in both path styles. |
| Mounted Web | Keyboard fallback, mouse primary, rejected primary then successful fallback, touch persistence, live estimate, removal and final 1,234.5 tok/s hover passed. The archived model scenario passed, including RTL. The serving provider remained visible and available in the accessible description. |
| Frozen Web controls | Telemetry line 75 and reconnect line 227 timed out on an idle form combobox. Upstream `c7b1bd2f6c` makes that role conditional. A separate browser probe observed the idle textbox, the expanded combobox controlling a listbox, then the focused textbox outside the form and its return on blur. No diagnostic substitutes for either original failure. |
| Continuous stream | A 15-second clock jump caused two resync reads, no new stream and five late decodes for the same attempt. The old estimate stayed visible. The store passed explicit discard and epoch reset but retained child state after the parent's removal and admitted another child decode. This combines handler inspection and a store probe. The mounted deletion check follows below. |
| Qualification | The bounded ZIP recorded successful client generation with 57 selections pending and exit 1 (HOLD), as expected. Source, tree, recipe, lock and recorded log hashes matched. Independent readiness failed. Full profile NOT_RUN under the original guide. Exclusions and packaged admission remain separate. |

### Third run and matched checks

R3 passed history. A second repository reproduced tree `5e91c203b6b91549b04311a52c096a83924d1279`. All five raw author lines and full messages matched. Of 684 changed paths, 181 also changed upstream. The archive contents, guides, selections, exclusions and observations matched the input. Six observer files moved from commits 2–4 to validation at commit 1. This makes the plan runnable at every commit, but changes which commit owns the files. The 54 paths that differ between R2 and R3 limit causal claims about any one edit.

| R3 evidence | Observation |
|---|---|
| Intermediate commits | All five plans passed. The first commit passed 26 step tests. At commit 2 the split build passed and PTY needed the process setup. At 3 the three runner files passed 374 tests, but the split build failed with E0532 at `model_picker/split.rs:356`. The menu now carries a model kind. The split path still matched the old unit variant. The tip failed the same way. R2 checked the model kind and returned focus to the matching trigger. Its split build passed at 2, 3 and the tip. |
| Clean tip | The same 11 groups gave 1,022 passes and one Windows skip. All 82 changed JS and TS test files matched selected file counts. The wider set gave 2,228 passes, 16 failures and three Windows skips, including the 11 groups and other overlapping tests. Failures were in standalone PTY (8), CLI Web startup (1) and server tests (7). All 15 deep plugin scenarios passed. The hook, registry and lint on 237 changed TypeScript paths passed. |
| Native | Managed admission, guardrails, the native build, example checks and both archived groups passed. Two readers shared one request. Retirement suppressed its response and a buffered frame. The R3 and upstream sidecar JSON decoders agreed on 53 values and 395 refusals with the Desktop library. R3 still lacks the upstream conversion change. Performance remains unmeasured. |
| Web | The development build served the regular keyboard, mouse, fallback, measured hover and touch cases. The protected model observer passed, including RTL. Both other archived observers failed at the same idle role as R2. On both tips a separate same-page restart cleared the old rate and retained the fallback. A fresh prefill, decode, completion and a second fallback write worked. The diagnostic first needed a blur to expose the textbox inside the form. |
| Lifetime | A 15-second clock jump left a stale rate in all 11 samples on the input and both candidates. In a separate mounted test, an unrelated deletion kept the active display. Deleting the session or its parent hid it by navigating away. The store still held the removed parent's child and accepted a late decode. An R3 reducer test distinguished a single stalled member from a shared gap. A tracked slot swap isolated identical session IDs across servers. Two simultaneous application windows remain unverified. |
| Qualification | The bounded ZIP matched this commit, tree, lockfile, recipe and logs. It recorded a successful Client generation check with 57 selections pending, exit 1 and HOLD. Independent readiness failed. Full profile NOT_RUN. |

To reproduce the wider counts, select records with test counts at each exact tip. Set aside the five additional groups (`access`, `fs-access`, `history-read`, `history-projection`, `inbox`). They gave 459 passes on each tip. Also set aside the SDK diagnostics (`sdk-observe`, `sdk-original`, `sdk-owner`, `sdk-input`, `sdk-flow`, `sdk-roles`) where present. Sum the remaining 36 groups once per tip. They include the 11 prescribed groups, `extra-sdk` and `sdk-tls`. Keep the original SDK result in the acceptance decision.

Across 17 commit snapshots, 300 command records matched the source tree, recipe, lockfile and logs. Of these, 282 were focused runs, including the two runner timeouts. All focused runs reported clean process teardown. The two R1 commits account for eight records. To recheck their source, use the saved partial Git bundle with its prerequisites in a separate repository. The two final repositories cover the other 292 records.

Both ZIPs retained six exclusions and invalidated the same 30 baseline entries across 21 files. Neither applied a baseline or flaky-test exception. Those earlier results cannot excuse a new failure.

Intermediate failures describe the pilot checks. The input also failed at commit 3. No separate build of each commit is required by the [delivery contract](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/docs/fork/contract.md#5-delivery-history). The input column uses the original fork history. The package tests use each tree's own sources and lockfile. Counts are passes over executions.

| Same check | Input | R2 | R3 |
|---|---:|---:|---:|
| One regular stop at commit 3 / at commit 4 | Fail / pass | Fail / pass | Pass / pass |
| Three runner files at commit 3 | 17 failures, timeout | 23 failures, timeout | 374/374 |
| Persistent PTY alone | 0/8 | 8/8 | 0/8 |
| Process admission alone | 16/16 | 16/16 | 16/16 |
| Process and PTY together | 24/24 | 24/24 | 24/24 |
| CLI Web startup | 3/4 | 4/4 | 3/4 |
| Eight server files | 14/21 | 21/21 | 14/21 |
| Original embedded SDK file | 36/36 | 34/36 | 34/36 |
| Foreground failure by role, with title enabled | 2/2 | 2/2 | 2/2 |
| Corrected rate with 120 tokens over two active seconds | 110 or 160 | 110 or 160 | 60 throughout |
| Client generation check | Pass | Pass | Pass |
| Pinned formatter listed for direct generation | No | Yes | No |
| Split Web check | Pass | Pass | Fail |
| Archived telemetry and reconnect | OCR failure, pass | Two timeouts | Two timeouts |
| Discard with the same stream still open | Stale | Stale | Stale |

- **One step.** The input timed out generating a title and also reported an undefined `resolved.model`. R2 reported an undeclared `providerRequest`. Both full selections reached the 120-second deadline before reaching the step file. Both child exits were 143 and both wrappers returned 124 with no cleanup errors. The [single-case command](https://github.com/DmytroOrlov/forksync/blob/4d7ba9f5d3296339962a227accf3c7be91398c3e/experiments/opencode.md#focused-checks) selected exactly one test in all six snapshots. The same assertion at `session-step.test.ts:137` received false for a regular stop in both failing snapshots. That assertion alone does not identify the underlying exception.
- **Trust.** The process file verifies bundled trust before the PTY file runs. R2 supplied setup in ten affected files and preserved the denial checks. The difference is visible at commit 2. Fresh processes on the input and R3 refused to start until trust was verified. A combined pass masks that dependency.
- **Generation.** R2 and R3 have the same lockfile. Only R2 requested the pinned formatter for a direct `bun run generate`. In fresh checkouts, all three invoked the Rust generator and left clean trees. A host formatter was present. All three `check:generated` commands selected the pinned tool, enabled CI and checked the diff. No test removed the host formatter.
- **Interrupted transfers.** In both candidates, retirement after two bytes on disk left no partial file, preserved the previous copy and allowed only a fresh client to finish another download. R2 returned a general read error. R3 identified retirement for byte and file downloads. Neither distinguished retirement from a general error during temporary video and upload responses. No call reported success or made an extra request. The first disk probe stopped at link time with a mismatched compiler. Using the recipe's matching Rust tools reached the assertion on both tips.
- **Browser controls.** The input's English OCR included a quote before the rate. Both candidates timed out earlier at the prompt. A separate observer used the idle textbox after blur. The German and English screenshots on both candidates showed the foreground rate with local separators. The strict OCR check passed on R2 and joined time and rate on R3. This leaves the archived failures in place.
- **SDK.** Upstream `7794afee73` moved title generation after model resolution. R3 fixed the title in two tests and reduced request counts from 3 to 2 and 4 to 3. Its 36 passes no longer include concurrent title requests there. The separate probe identified title requests by message and empty tool list and failed only a foreground request. All three runs dispatched the staged fallback at temperature 0.317 before the rename. The cancelled write committed nothing. The successor reserved revision 2 and renamed once. The fallback arrived fourth on the input and fifth on both candidates after a second title. The diagnostic cannot restore missing coverage in the candidate.
- **Rate.** An expectation changed from 110 to 60 tok/s. Holding final usage and active time fixed while doubling the character count changed the input and R2 estimates. R3 used the reported total once and was insensitive to tool wait. All nine external cases passed on R3, including missing usage, discard and suppression.
- **Limits.** The table compares the input and both candidates. Each column refers to the tip unless a commit number is given. The supplementary browser, transfer and decoder probes have narrower coverage. No packaged release check or native UI parity claim. Keep both candidates on HOLD. Use only the verified fixture for another update.

## Observer review

[30 December · 70b3bda](https://github.com/DmytroOrlov/forksync/blob/70b3bdab5168bc055cde262849e47e67656a8fce/experiments/mac.md#observer-review) prepared G2 with S2. Zero starts. It also caught a missing skill before creating the lab. The launcher on `8bc5c5f` lacks this safeguard. A copy of R2 passed the revised prompt interaction and reconnect. English OCR added a leading quote to `1,234.5 tok/s`. The strict assertion failed. OCR alone cannot establish what the browser painted. Both the input and R2 also kept prefill after a simulated 15 s gap. Five late events then produced a rate on the same stream.

## What reached the fork

- [Server-specific telemetry](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/packages/desktop/apps/desktop/src/workspace/servers/adapter/checkout.rs#L76) survived from 2.6.4. The [same-stream fix](../legacy/docs/scala-qualification.md#opencode-delivery-and-recovery-29-december) passed in a lab only. R2 startup and R3 rate fixes also stayed on separate candidates.
- Offline Node 24 checks of OpenCode’s `createFallback` on `4d30963`, `16d786e`, `2e84afa`, `a19d5e2`, `77c811b`, `3c576b3`, `5b621b4`, `975a732` and `fdb5473` found two source blobs. At 120 tokens in two active seconds, both returned 110/160 for 400/800 characters instead of 60/60. The [test](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/packages/core/test/session-telemetry.test.ts#L11) expected 110 throughout. These are nine snapshots of one inherited error.
