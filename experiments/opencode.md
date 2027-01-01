# OpenCode trial on macOS arm64

**Run one real update with the explicit skill after approval.** The [three earlier attempts](mac.md#opencode-fork) used control. Their traces contain `forksync-implement`. None tested this workflow.

## Test the update

**Owner's test.** I select a working fork tip and the [upstream commit I need](https://github.com/DmytroOrlov/forksync/blob/a3ce1a09600a9df36c9145bd2952d7fb15e5fe34/docs/endpoint-selection/forksync-outer-loop-research-2026-12-19.md?plain=1#L5). I start once under my approved settings and leave. On return I can use the verified local `result` for work and for the next update.

| Decision | What the owner receives |
|---|---|
| Verified | A clean branch on the requested target. Its path, input IDs, SHA, tree and independent evidence for fork behavior, upstream behavior and history on that SHA. |
| HOLD | The last accepted branch stays safe. Retain the private candidate, if any. Report the failed action or missing evidence and a way to reproduce the problem. |

**Score autonomy separately.** Only a verified update without help passes. Record elapsed time, usage and all human work. Count target hints, required monitoring, permission replies, manual restarts, repairs and human acceptance decisions as assistance. A later audit can reject a result. It cannot supply missing work.

### One real update

Use native `/goal` with exactly one attached [forksync-rebase](../skills/forksync-rebase/SKILL.md) skill. Keep `control` for offline tests.

1. **Use a prepared fork.** A maintainer uses a stronger model to record scenarios, code paths, expected results, known failures and checks. Reuse that work. Fix fork regressions at their source. Never patch independent upstream defects in the fork.
2. **Select the update.** Resolve the prepared tip and the owner's requested target at launch. Record their IDs, base, launcher, goal, skill, model, limits and check policy. Keep the judge outside the trial. Confirm how it will assess the exact candidate before spending model time.
3. **Start once.** Use the [operator procedure](../README.md#one-update). Check [isolation](#isolate-the-session) on this run. Supply no target map, earlier chats, private notes or candidate patches. The ForkSync developer does not guide the session.
4. **Port the whole change.** OpenCode starts with the project's map and checks. Investigate changed paths and gaps. Keep upstream improvements. Test the combined change on the selected target. Rebuild history last. Never replay commits.
5. **Assess the returned branch.** Apply the [project checks](#focused-checks) independently. Compare the delivered tree with the tree tested before the split. Record the decision and assistance separately. Preserve the first failure and the candidate. Never resubmit an uncertain request.
6. **Use it again.** For the next authorized update, start from the exact accepted SHA. The previous target must be the new base. Require an independent decision again. Successful preparation alone proves only that the inputs load.

All three earlier goals paused after successful turns. The launcher stops before the judge on a pause. Record the native reason and any pending action. Assess a useful candidate separately if authorized. Keep the original HOLD. Change the procedure only when an observation warrants it.

<details>
<summary>What offline delivery proved</summary>

**Offline delivery.** `sbt test` uses scripted commits and a stub service. The [shipping comparison](test.sh) fixes the committer date so both modes use the same accepted SHA, base and next target. It keeps the good repeat and underpriced copy separate.

| Owner action | Before | With [delivery](../README.md#decide-whether-to-reuse-it) |
|---|---|---|
| Quote a member on the repeat | History matched. The separate judge printed the prior PASS before a generic shipping failure. Only the last mode exercised the error. | Both modes return VERIFIED for 2000 mills. Both return HOLD with `member expected 2000 mills, got 200 mills` and a recheck command for the bad tip. |
| Use Save As after a [shortcut migration](test-port.sh) | The merge left an addition under a retired path or missed the parallel implementation. Separate assertions checked the repair. | Both modes verify each repaired history. Changing the regression to match undo still passes the local lookup. The independent judge holds it for missing Save As coverage. |

The [original SDK file](mac.md#reading-the-fork-results) passed 34 of 36 tests on a candidate reporting 36 passes with edited tests. A project judge must protect the original behavior independently. A green count cannot establish that coverage. The shortcut control exercises this distinction without running the SDK.

The controls also hold missing or incomplete evidence, a stale SHA with an identical tree and a branch that moves during verification. They exercise [session isolation](#isolate-the-session) separately. No live model or autonomous update was measured.

The [single-command test](test.sh) supplies a finished commit through a stub in control mode. It does not measure the model's ability to port a fork.

</details>

<details>
<summary>Why start at the target and rebuild history last?</summary>

Compare the tested tree with the delivered tree. Review each change against the selected series. Only the project can require intermediate builds. The current `history` checks the original number of commits.

The [V2 migration](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/specs/009-v2-fork-migration/research.md?plain=1#L84) had 20 conflicting paths in one TLS commit and eight clean additions under a deleted package. [Replay](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/specs/016-upstream-contract-preservation/plan.md?plain=1#L115) can rewrite the same functions. Upstream fixed [Lab](../legacy/docs/endpoint-selection/forksync-outer-loop-research-2026-12-19.md?plain=1#L50) soon after a fork repair, then removed it.

[FR-V01-020](https://github.com/DmytroOrlov/forksync/blob/642fe2ac839d298f24c15b1f4510d2d1d421957c/specs/001-autonomous-fork-maintenance/spec.md?plain=1#L281) specified one draft. [Python](../legacy/src/forksync/git_engine.py#L1174) and [Scala](../legacy/src/main/scala/forksync/DraftController.scala#L192) used it. [G1](https://github.com/DmytroOrlov/forksync/commit/b372635f3dd0463db745811c6aa5bdd597afda38) required replay again. The [R2 issue](https://github.com/DmytroOrlov/forksync/commit/5d1b8861d4c3a3a0c0a82448cb86b933a44304bf) also affected the source. Commit 3 used `providerRequest` before commit 4 declared it.

In a local Git 2.56.1 example, two edits to one deleted file stopped rebase twice. One `git merge-tree` draft reported one conflict. Both kept an obsolete test. With both paths active, a clean merge missed the new path. No model ran.

</details>

## Isolate the session

Use the existing session restrictions. Confirm the native goal ID, objective, model and exact attachment on the real run. Check saved and live permissions and recorded calls. A registry entry alone does not establish use. Keep automatic skill selection, delegation and other sessions disabled. Registration alone cannot establish use.

<details>
<summary>What the Mac checks proved</summary>

On macOS with `0.0.0-dev-202612221049`, the ordinary session exposed both `core/skill-guidance` and `tool/skill`, including guidance for an unrelated matching fixture skill. Denying `skill` alone removed both. A child created with `parentID` inherited the deny, but explicit empty child permissions restored both. Code Mode still advertised agent and cross-session tools. Denying `subagent` and `opencode_session_*` also removed those entry points. Ordinary sessions retained skill access afterward.

With two and three denies the source names matched. Only `GET /api/experimental/session/{id}/context/usage?includeText=true` showed the difference inside `core/codemode`. With permissions held fixed offline, advertising `tools.opencode.session.create` blocked submission. A project note mentioning it passed. On cold startup two built-ins appeared before `GET /api/plugin` showed active skill discovery.

With all three denies, `POST /api/session` matched the saved permissions. Both [modes](../README.md#submit-once-and-observe) passed with unrelated skills still registered. A disposable `POST /api/session/{id}/prompt` with `resume: false` and the inbox read agreed on the same objective, no control attachment and exactly the wrapped local skill in skill mode. No inference or native kickoff was tested here.

The installed build still advertises `llm()`. Its Code Mode implementation records calls under `execute` in `state.metadata.toolCalls`. A row can include a prompt preview and a requested model. ForkSync reads only the tool and status. A helper can retry, and a background job can leave only a job ID. The rows cannot establish the serving model or total provider requests.

These checks cover automatic discovery and tool exposure at observation time. They do not confine file reads, shell commands, separate API clients or subsequent permission edits. Keep the lab private. Check the transcript for unexpected work.

</details>

## Focused checks

Use the contract and validation guide at the selected fork tip. The [project procedure](https://github.com/DmytroOrlov/opencode/blob/dev/docs/fork/validation.md#qualification-points) defines the checks. Keep an independent copy of the original requirements and checks.

**Current integration gap.** The full profile prints a ZIP path. The [delivery command](../README.md#project-judge-contract) expects a trusted shell judge and JSON. The two fixture judges cannot assess OpenCode. Use a trusted external judge to verify the actual receipt, original coverage and commit responsibilities. A green count alone cannot establish these facts.

Keep one project test script. Check the [comparison base](https://github.com/DmytroOrlov/opencode/blob/dev/docs/fork/validation.md#static-and-generated-checks) against the target. After independent readiness review, run the full profile once on the exact clean candidate. Keep the receipt, logs and decision private. Apply the project's failure policy. If acceptance requires a person, record assisted review. If only an engineering trial is authorized, label it as such. It cannot establish autonomous delivery.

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
