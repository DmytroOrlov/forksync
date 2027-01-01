# OpenCode trial on macOS arm64

**HOLD.** [Two clean candidates](mac.md#opencode-fork) failed independent checks. The [observer review](mac.md#observer-review) stopped before dispatch. The [current CLI](../README.md#one-update) still needs an operator.

## Test the update

**Owner's test.** I select a working fork tip and the [upstream commit I need](https://github.com/DmytroOrlov/forksync/blob/a3ce1a09600a9df36c9145bd2952d7fb15e5fe34/docs/endpoint-selection/forksync-outer-loop-research-2026-12-19.md?plain=1#L5). I start once under my approved settings and leave. On return I can use the verified local `result` for work and for the next update.

| Decision | What the owner receives |
|---|---|
| Verified | A clean branch on the requested target. Its path, input IDs, SHA, tree and independent evidence for fork behavior, upstream behavior and history on that SHA. |
| HOLD | The last accepted branch stays safe. Retain the private candidate, if any. Report the failed action or missing evidence and a way to reproduce the problem. |

**Score autonomy separately.** Only a verified update without help passes. Record elapsed time, usage and all human work. Count target hints, required monitoring, permission replies, manual restarts, repairs and human acceptance decisions as assistance. A later audit can reject a result. It cannot supply missing work.

### Who does the work

- The **project maintainer** verifies the source outside the trial. The fork owns its contract, tests, validation and exception rules.
- The **ForkSync developer** works on the reusable [goal](../goal.md), [skill](../skills/forksync-rebase/SKILL.md), launcher and tests. Use fixtures and completed trials. Stay out of target analysis, execution and acceptance for a measured update.
- **OpenCode** finds the active paths during the goal. Keep what upstream already provides. Port the combined fork change once to the requested target. Skip retired code. Test the complete product before rebuilding history. Never replay commits, even as a fallback.
- **Independent review** checks delivery against the project policy on the exact clean tip. Keep the judge outside the session. Supply the trusted project judge at [start](../README.md#submit-once-and-observe). The launcher checks the session, history and fresh judge evidence together. Count any required manual review as assistance.

### Experiments

**Offline delivery.** `sbt test` uses scripted commits and a stub service. The [shipping comparison](test.sh) fixes the committer date so both modes use the same accepted SHA, base and next target. It keeps the good repeat and underpriced copy separate.

| Owner action | Before | With [delivery](../README.md#decide-whether-to-reuse-it) |
|---|---|---|
| Quote a member on the repeat | History matched. The separate judge printed the prior PASS before a generic shipping failure. Only the last mode exercised the error. | Both modes return VERIFIED for 2000 mills. Both return HOLD with `member expected 2000 mills, got 200 mills` and a recheck command for the bad tip. |
| Use Save As after a [shortcut migration](test-port.sh) | The merge left an addition under a retired path or missed the parallel implementation. Separate assertions checked the repair. | Both modes verify each repaired history. Changing the regression to match undo still passes the local lookup. The independent judge holds it for missing Save As coverage. |

The [original SDK file](mac.md#reading-the-fork-results) passed 34 of 36 tests on a candidate reporting 36 passes with edited tests. A project judge must protect the original behavior independently. A green count cannot establish that coverage. The shortcut control exercises this distinction without running the SDK.

The controls also hold missing or incomplete evidence, a stale SHA with an identical tree and a branch that moves during verification. They exercise [session isolation](#isolate-the-session) separately. No live model or autonomous update was measured.

**Model trials need explicit authorization.**

| Question | Test |
|---|---|
| Which mode works better? | Use the same small fixture in fresh sessions. Run control first, then skill. Keep inputs, objective, model, effort, permissions and checks fixed. The kickoff paths differ. Compare verified outcomes, assistance and time. Prefer control on a tie. |
| Can the owner leave? | Record the launcher, goal and skill versions in advance. Use the agreed mode, model, permissions, limits and checks. Use a fresh target chosen for the owner's work. Resolve IDs at launch. Use the documented setup and approved caches. Supply no target map, private notes, previous chats or candidate patches. Score the result as delivered. Record any access to outside help. |
| Can the owner update again? | Start fresh from the accepted SHA with a later upstream commit. Require the previous target as the new base. Use the same product and settings. Require another verified update without help. A successful `prepare` proves only that the inputs load. |

Use [old inputs](mac.md#inputs) for regression tests. After scoring, isolate the failure in the source, the check or ForkSync. Test one predicted change against the same case. Retain the first result. Test transfer on a fresh case.

<details>
<summary>Why start at the target and rebuild history last?</summary>

Compare the tested tree with the delivered tree. Review each change against the selected series. Only the project can require intermediate builds. The current `history` checks the original number of commits.

The [V2 migration](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/specs/009-v2-fork-migration/research.md?plain=1#L84) had 20 conflicting paths in one TLS commit and eight clean additions under a deleted package. [Replay](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/specs/016-upstream-contract-preservation/plan.md?plain=1#L115) can rewrite the same functions. Upstream fixed [Lab](../legacy/docs/endpoint-selection/forksync-outer-loop-research-2026-12-19.md?plain=1#L50) soon after a fork repair, then removed it.

[FR-V01-020](https://github.com/DmytroOrlov/forksync/blob/642fe2ac839d298f24c15b1f4510d2d1d421957c/specs/001-autonomous-fork-maintenance/spec.md?plain=1#L281) specified one draft. [Python](../legacy/src/forksync/git_engine.py#L1174) and [Scala](../legacy/src/main/scala/forksync/DraftController.scala#L192) used it. [G1](https://github.com/DmytroOrlov/forksync/commit/b372635f3dd0463db745811c6aa5bdd597afda38) required replay again. The [R2 issue](https://github.com/DmytroOrlov/forksync/commit/5d1b8861d4c3a3a0c0a82448cb86b933a44304bf) also affected the source. Commit 3 used `providerRequest` before commit 4 declared it.

In a local Git 2.56.1 example, two edits to one deleted file stopped rebase twice. One `git merge-tree` draft reported one conflict. Both kept an obsolete test. With both paths active, a clean merge missed the new path. No model ran.

</details>

## Isolate the session

The launcher restricts skill, agent and session tools for this session only. Check saved and live evidence in both modes. Registration alone does not prove skill use.

<details>
<summary>What the Mac checks proved</summary>

On macOS with `0.0.0-dev-202612221049`, the ordinary session exposed both `core/skill-guidance` and `tool/skill`, including guidance for an unrelated matching fixture skill. Denying `skill` alone removed both. A child created with `parentID` inherited the deny, but explicit empty child permissions restored both. Code Mode still advertised agent and cross-session tools. Denying `subagent` and `opencode_session_*` also removed those entry points. Ordinary sessions retained skill access afterward.

With two and three denies the source names matched. Only `GET /api/experimental/session/{id}/context/usage?includeText=true` showed the difference inside `core/codemode`. With permissions held fixed offline, advertising `tools.opencode.session.create` blocked submission. A project note mentioning it passed. On cold startup two built-ins appeared before `GET /api/plugin` showed active skill discovery.

With all three denies, `POST /api/session` matched the saved permissions. Both [modes](../README.md#submit-once-and-observe) passed with unrelated skills still registered. A disposable `POST /api/session/{id}/prompt` with `resume: false` and the inbox read agreed on the same objective, no control attachment and exactly the wrapped local skill in skill mode. No inference or native kickoff was tested here.

The installed build still advertises `llm()`. Its Code Mode implementation records calls under `execute` in `state.metadata.toolCalls`. A row can include a prompt preview and a requested model. ForkSync reads only the tool and status. A helper can retry, and a background job can leave only a job ID. The rows cannot establish the serving model or total provider requests.

These checks cover automatic discovery and tool exposure at observation time. They do not confine file reads, shell commands, separate API clients or subsequent permission edits. Keep the lab private. Check the transcript for unexpected work before comparing runs.

</details>

## Focused checks

For a new trial, take the checks and exception policy from the selected
fork tip. Apply the [same delivery test](../README.md#decide-whether-to-reuse-it)
to both modes. Keep observations from old runs outside the session.

<details>
<summary>Why the pilot is historical</summary>

The [pilot commands](https://github.com/DmytroOrlov/forksync/blob/4d7ba9f5d3296339962a227accf3c7be91398c3e/experiments/opencode.md#focused-checks)
reproduce [earlier results](mac.md#opencode-fork), including the single-case
check and the false pass after a test edit. They are not a current test plan.

**Repeated review error.** The AI coordinator missed the
[one-script rule](../legacy/specs/001-directed-maintenance/spec.md#opencode-on-macos)
in the Goal rewrite. It then accepted feature fixtures in a documentation
commit because the final tree matched. The next review counted launchers
and missed the separate self-test file. Compare each diff with its actual
responsibility, including tests.

</details>
