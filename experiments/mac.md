# Native goals on macOS arm64

These observations are from one run per row on the same authenticated OpenCode installation (`0.0.0-dev-202612221049`, Git 2.56.0, JDK 25, sbt 2.1.4). Every row uses **openai/gpt-6.2-sol-fast**, effort **low**. Seconds measure OpenCode session busy to idle, including tool calls. Rounds count native continuations. The reported session cost was zero. No invoice was available.

## Inputs

| Set | Merge base | Fork tip | Target |
|---|---|---|---|
| A | `52c02f6519ea131ee187d14ece86e3652d8a7003` | `b53a02e1b23776d015664d9b3b0537b9db9e8187` | `4cd95b29257aee81043f5590ecd98402f582ee1a` |
| B | `4cd95b29257aee81043f5590ecd98402f582ee1a` | `3b43f6d5b9191d7af86f8d0269090cc71b5216cb` | `a3272422b0202000ea17b1c70b235fdf8f0bb0ec` |
| C | `9b31adad77abef9b98e00ac0453dd05cc91c4e41` | `fdb5473095feda34d15863179d216645a0979a32` | `7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0` |

SHA-256 covers UTF-8 file bytes for templates and skills, and the exact trimmed, expanded objective for each input. A dash means the named skill was absent. Revision identifies the tested files, including edits committed after verification. The launcher stayed at `2a11c81` throughout the fixture.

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
