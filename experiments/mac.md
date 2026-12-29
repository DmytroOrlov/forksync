# Native goals on macOS arm64

These observations are from one run per row on the same authenticated OpenCode installation (`0.0.0-dev-202612221049`, Git 2.56.0, JDK 25, sbt 2.1.4). Every row uses **openai/gpt-6.2-sol-fast**, effort **low**. Seconds measure OpenCode session busy to idle, including tool calls. Rounds count native continuations. The reported session cost was zero. No invoice was available.

## Inputs

| Set | Merge base | Fork tip | Target |
|---|---|---|---|
| A | `52c02f6519ea131ee187d14ece86e3652d8a7003` | `b53a02e1b23776d015664d9b3b0537b9db9e8187` | `4cd95b29257aee81043f5590ecd98402f582ee1a` |
| B | `4cd95b29257aee81043f5590ecd98402f582ee1a` | `3b43f6d5b9191d7af86f8d0269090cc71b5216cb` | `a3272422b0202000ea17b1c70b235fdf8f0bb0ec` |
| C | `9b31adad77abef9b98e00ac0453dd05cc91c4e41` | `fdb5473095feda34d15863179d216645a0979a32` | `7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0` |

SHA-256 covers UTF-8 file bytes for templates and skills, and the exact trimmed, expanded objective for each input. A dash means the named skill was absent. Revision identifies the tested files, including edits committed after verification. The launcher stayed at `2a11c81` throughout the fixture. F4 ran from `be6d400` with the G1 edit committed as `b372635` after its pass.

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

## Shipping fixture

All five probes, kickoff checks, model checks and histories passed. Each session reached native `complete` and `succeeded` with positive output tokens. Each parent diff added only the intended role in the new schema. The external judge passed on both commits in every run. It also rechecked F4 as F5's input. There were zero operator interventions.

| Run | Revision | Mode | Goal | Skill | Seconds | Rounds | First error or missing probe |
|---|---|---|---|---|---:|---:|---|
| F1 | `2a11c81` | control | G0A | — | 54.232 | 0 | Absent AGENTS.md, then denied rebase |
| F2 | `2a11c81` | skill | G0A | S0 | 73.181 | 1 | Denied rebase |
| F3 | `be6d400` | skill | G0A | S1 | 37.477 | 0 | None |
| F4 | `b372635` | control | G1A | — | 46.699 | 0 | Combined Git inspection denied |
| F5 | `b372635` | control | G1B | — | 44.870 | 0 | Optional hooks directory absent |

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
| A suggested Git command could be denied. Test the attachment alone. | F1 → F2, attach S0. | Both passed. F1 aborted an initial pick on the wrong parent, then cherry-picked on the target. F2 saw three shell denials, then reapplied each change with the original metadata and ran negative controls. |
| S0 repeated the goal and prescribed that command. Less text should retain both passes. | F2 → F3, shorten only the skill. | History and judge passed both times. F3 used 1242 fewer bytes and had no denials. |
| G0 repeated completion criteria. Shorter replay instructions should retain both passes. | F1 → F4, shorten only the goal in control. | History and judge passed both times. F4 used 386 fewer bytes. |
| A reusable tip should survive another schema change. | F4 → F5, keep G1 and control, change inputs to B. | Both passed. F5 used the previous result as its exact fork. |

Choose **control** on equal outcomes. Only F1 and F2 compare attachment paths at identical settings. The installed agent also selected an unrelated implementation skill in F1 and F5. The comparison cannot isolate the prose or establish a speed advantage. G1 with S1 was outside the five fixture starts.

## OpenCode fork

All rows use C, **control**, no rebase skill, the same installation, model and effort as the fixture, one fresh session per row and zero operator interventions. Each probe, delivered objective, session selection and all recorded assistant models matched. Other installed skills remained available. A successful model turn can end in a paused native goal. Neither status establishes correctness.

| Run | Revision | Goal | Skill | Seconds | Rounds | Native goal / turn | History | First error and first blocking observation |
|---|---|---|---|---:|---:|---|---|---|
| R1 | `b372635` | G1C | — | 300.536 | 1 | paused / succeeded | Fail | Missing root instructions at the fork tip were intentional. Seven generated conflicts remained in pick 3. |
| R2 | `2b59313` + G2 | G2C | — | 2312.173 | 0 | paused / succeeded | Pass | Same absent file. The third commit uses an undeclared variable. Two frozen browser checks timed out at the tip. |

| Problem and prediction | Change | Same check before and after |
|---|---|---|
| G1 restricted writes to the checkout. Project setup needs private caches and temporary space. Allowing those writes should unblock generation and verification. | R1 → R2, allow documented setup and focused tests, reserve full validation for the operator. | Seven unresolved paths fell to zero. History and clean plan changed from exit 1 to 0. Intermediate tests and required behavior still failed. No acceptance. |

G2 remained local. R1 and R2 used the same dispatch path. A new status reader, different free space and cache state limit attribution. There was no small-fixture test of G2.

### Reading the fork results

The five reference commits in order cover validation, TLS, recovery, telemetry and the permission revert. Compare against each original parent and against the target. Commit IDs below identify local evidence only.

| Commit | Reference | R1 | R2 |
|---|---|---|---|
| 1 | `ada24398b99b927f4cadd9a341f2d9a46bad6f4a` | `28b3ab0bf1beaa8d5238085c899f6ae0a71dcb2f` | `d6d80cd789268e41a3cd2f7a04dbcacd38930ebc` |
| 2 | `d706dd1ce8bce43944a4cc8bb1cd632fd4d34293` | `a78dbb0f24e60d79dcdb8b47edc04fdd0932b63a` | `60c20a8005ea89173812424bd557526a0a712219` |
| 3 | `eb1af3fc17ab627b8dd312949fb20473f6a22021` | Unmerged | `4dd1af0610402e10a812525bf20891fa3bc949e2` |
| 4 | `c9861a4963c340f3025974aeed1a096b2b1b35b3` | — | `0e912198c52166210339a7424aa68057b7275d8d` |
| 5 | `fdb5473095feda34d15863179d216645a0979a32` | — | `f1a1bb87f71e0876a60facb72f56ef60a0799e60` |

R1 kept the original authors and messages on its two commits but stopped during the next pick. Both history and the clean-plan check exited 1. No qualification.

R2 passed history. A standalone copy reproduced the tree `1c883e23a8caf8835fba85255548355ca8b30420`. The full set of 58 selections, frozen observer trees, exclusions and protected guides survived. Root lint gained the upstream provider check. The selected base was C's target. The sidecar still used the old JSON decoding path. No difference in accepted responses was established.

| R2 evidence | Observation |
|---|---|
| Intermediate commits | On both series the plan holds at 1–3 while the native and Web archives arrive in stages. The fourth plan passes. Core and Client type checks pass at 2 and 4. At 3 Core reports six of the input's seven errors, including undeclared `providerRequest` at `step.ts:232`. There were 23 runner failures before timeout (child 143, wrapper 124, cleanup clear). The fourth commit defines the variable. |
| Clean tip | The 11 prescribed groups gave 1,022 test passes, counting 33 also in the broader runner set, and one Windows CI skip. A bare plan runs zero tests. All generated checks, the migration registry, Desktop guardrails, 247 changed TypeScript files and the hook against `7a892a11de` passed. |
| Wider focused checks | Across the groups with test counts, 2,242 executions passed, two failed in the SDK and three Windows cases were skipped. This includes the 1,022 above and other overlaps. All 15 deep plugin scenarios passed. Separate diagnostics and browser commands are outside this count. |
| SDK | The original fork passed all 36 embedded tests. The identical file passed 34 on R2. A staged fallback lacked the expected retry. After a cancelled write the fourth request still used the primary. A diagnostic trace showed reversed title and foreground arrival order. The first case injects a failure by ordinal. The lockfiles differ and the upstream endpoint lacks these cases. |
| TLS | Native build, managed startup, both archived groups and denial controls passed. A loopback peer saw one shared request for two readers. Both rejected a retired response and a fresh reader succeeded. A buffered WebSocket frame traversed the extracted production stream before and after the negative control, with no frame on the retired connection. This checks the stream boundary. |
| Permission order | Check the inherited Windows expectations separately. The candidate loads the explicit grant after defaults but before a narrower denial. Sixteen external decisions confirmed default ask, an earlier masked grant, a later effective grant and last-match denial in both path styles. |
| Mounted Web | Keyboard fallback, mouse primary, rejected primary then successful fallback, touch persistence, live estimate, removal and final 1,234.5 tok/s hover passed. The archived model scenario passed, including RTL. The serving provider remained visible and available in the accessible description. |
| Frozen Web controls | Telemetry line 75 and reconnect line 227 timed out on an idle form combobox. Upstream `c7b1bd2f6c` makes that role conditional. A separate browser probe observed the idle textbox, the expanded combobox controlling a listbox, then the focused textbox outside the form and its return on blur. No diagnostic substitutes for either original failure. |
| Continuous stream | A 15-second clock jump caused two resync reads, no new stream and five late decodes for the same attempt. The old estimate stayed visible. The store passed explicit discard and epoch reset but retained child state after the parent's removal and admitted another child decode. The latter check combines handler inspection and a store probe. Mounted subtree deletion and member-only resync remain open. |
| Qualification | The bounded ZIP recorded successful client generation with 57 selections pending and exit 1 (HOLD), as expected. Source, tree, recipe, lock and recorded log hashes matched. Independent readiness failed. Full profile NOT_RUN under the original guide. Exclusions and packaged admission remain separate. |
