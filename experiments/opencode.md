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

- The **OpenCode maintainer** verifies the source outside the trial. Keep known causes, regression tests and validation commands in the fork.
- The **ForkSync developer** works on the reusable [goal](../goal.md), [skill](../skills/forksync-rebase/SKILL.md), launcher and tests. Use fixtures and completed trials. Stay out of target analysis, execution and acceptance for a measured update.
- **OpenCode** finds the active paths during the goal. Keep what upstream already provides. Port the combined fork change once to the requested target. Skip retired code. Test the complete product before rebuilding history. Never replay commits, even as a fallback.
- **ForkSync** must report the result of independent project checks on the clean tip. Keep the judge outside the session. Leave migration decisions to OpenCode.

### Experiments

**Offline.** `sbt test` exercises [two dependent edits](test-port.sh). A clean addition survives under a deleted implementation. A clean merge misses a parallel one. The controls reject both mistakes, check ownership and compare tree IDs. The separate shipping judge still checks both commits. A [repeat with a tenfold price error](test.sh) passes `history` but fails the judge. These are scripted controls.

**Next test.** Without a model, test how the owner receives the decision. Use the same setup for both repeats. The owner must see which price is wrong without running the judge by hand. Accept the correct fixture. Require HOLD for the wrong price, weaker checks or missing evidence. Test [session isolation](#isolate-the-session) separately.

**Model trials need explicit authorization.**

| Question | Test |
|---|---|
| Which mode works better? | Use the same small fixture in fresh sessions. Run control first, then skill. Keep inputs, objective, model, effort, permissions and checks fixed. The kickoff paths differ. Compare verified outcomes, assistance and time. Prefer control on a tie. |
| Can the owner leave? | Record the launcher, goal and skill versions in advance. Use the agreed mode, model, permissions, limits and checks. Use a fresh target chosen for the owner's work. Resolve IDs at launch. Use the documented setup and approved caches. Supply no target map, private notes, previous chats or candidate patches. Score the result as delivered. Record any access to outside help. |
| Can the owner update again? | Start fresh from the accepted SHA with a later upstream commit. Require the previous target as the new base. Use the same product and settings. Require another verified update without help. A successful `prepare` proves only that the inputs load. |

Use [old inputs](mac.md#inputs) for regression tests. After scoring, isolate the failure in the source, the check or ForkSync. Test one predicted change against the same case. Retain the first result. Test transfer on a fresh case.

<details>
<summary>Why start at the target and rebuild history last?</summary>

Record the tested tree ID. Require the same ID after rebuilding the series. Review each diff against the [contract](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/docs/fork/contract.md#5-delivery-history). Require intermediate builds only by project policy. The current `history` requires the original series. Single-commit delivery needs separate support.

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

Use the contract and validation guide at the maintained fork tip. Check space and merge base. Apply the fixed procedure to the same clean SHA. Verify trust, model selection and recovery, live and final telemetry, then the full profile. Keep the [pilot](mac.md#inputs) evidence below for review outside the session.

**OpenCode on macOS.** Keep environment setup, command execution and their tests in one file, [`script/n.py`](https://github.com/DmytroOrlov/opencode/blob/dev/script/n.py). Use it for every local test. It selects compatible tools before running the command and leaves global installs alone. Run `python3 script/n.py --self-test` to check setup. A matching Node version once hid a private app binary that could not load the native module. Preserve the path check.

**Review the five commits.** Compare the first commit with upstream. Allow documentation, the approved documentation tools and `script/n.py`. Keep feature code, fixtures and tests with their feature. Keep only the permission revert and its checks last. Compare the final tree with the tested tree.

<details>
<summary>Source maintenance and observed failures</summary>

**Repeated review error.** The AI coordinator missed the [one-script rule](../legacy/specs/001-directed-maintenance/spec.md#opencode-on-macos) in the Goal rewrite. It later accepted two Web fixtures and a plugin test as documentation work because the final tree matched. The correction moved them but still counted launchers instead of files. `script/test_native.py` held six genuine tests. Keep those checks inside `n.py` under `--self-test`.

A [maintainer](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/.opencode/skills/migration-friendly-fork/SKILL.md) fixes the source outside the migration. For source defects, run the same check before and after repair. Keep the regression test in OpenCode. Update [the guide](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/docs/fork/README.md) only for changed requirements, code owners, failure cases (`K-TLS-01`, `K-TEL-01`) or commands.

| User action | Check on source and candidate |
|---|---|
| Start a service | Verify trust before protected work. Set up trust in each fresh PTY test process. Running the process test first hid missing setup. Preserve refusal and system trust cases. |
| Watch generation | With 120 final tokens and two active seconds, expect 60 tok/s for both 400 and 800 provisional characters. Vary tool wait. Count final usage once. |
| Resume after a pause | Test prefill (10% to 30%) and live decode separately. After a 15 s gap on one open stream, clear stale output. Five late events must not restore it. Delete a parent and check its children. Test fresh attempts and reconnect separately. |
| Choose models and recover | Select and save with mouse, keyboard and touch. Keep title generation active. Fail the foreground request by content and observe the fallback on the wire. Upstream `7794afee73` changed request order. |
| Read the completed rate | Check the painted value in English and German. Resolve the [OCR discrepancy](mac.md#observer-review) against the image. A wrong digit or locale must still fail. |

Preserve upstream behavior and both observer archives. Upstream `c7b1bd2f6c` uses a textbox in the idle form and an expanded combobox with a listbox after `/`. Check both and the return after blur. Verify an approved observer against correct and wrong output. Record its version. Keep one live slot in the composer unless the owner changes the contract.

Verify the maintained tip with the fixes and tests together. Record the accepted SHA with the evidence outside the tree. Missing required evidence blocks acceptance.

Use clean copies and the [fork validation guide](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/docs/fork/validation.md#qualification-points). Check actual TLS admission, retired frames and shared replies. Keep the Windows check. Test default ask after an earlier grant and an explicit grant after defaults. Retire a client during a partial download. Check the refusal reason, zero extra requests, partial file removal, previous copy and successful replacement client. Verify Client `check:generated` ran the pinned formatter, Rust generator and diff.

</details>

<details>
<summary>Core, SDK, TLS and Web commands from the pilot</summary>

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/core && python3 ../../script/n.py --extended bun run typecheck)
(cd packages/core && python3 ../../script/n.py --quick bun run test test/session-runner.test.ts test/session-step.test.ts test/session-runner-tool-events.test.ts)
(cd packages/sdk && python3 ../../script/n.py --extended bun run test test/embedded.test.ts)
```

Keep every exit. If the group times out, check that this selects one test.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/core && python3 ../../script/n.py --quick bun run test test/session-step.test.ts -t '^settles stop on regular step with tool choice default$')
```

Set `SOURCE` to the local fork, `FORK` to its prepared SHA and `work` to a private temporary directory. Compare the SDK test before accepting a pass.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(
    set -eu
    file=packages/sdk/test/embedded.test.ts
    original=$(git -C "$SOURCE" rev-parse --verify "${FORK}:$file")
    current=$(git rev-parse --verify "HEAD:$file")
    printf 'Fork %s, candidate %s\n' "$original" "$current"
    if [ "$current" != "$original" ]; then
        control=$(mktemp -d "$work/sdk.XXXXXXXX")
        git -C "$SOURCE" cat-file blob "$original" > "$control/embedded.test.ts"
        test "$(git hash-object --no-filters "$control/embedded.test.ts")" = "$original"
        printf 'HOLD until the original test is checked independently. File %s/embedded.test.ts\n' "$control"
        exit 1
    fi
)
```

If it changed, run the saved original in a separate copy with the same SDK dependencies and relative imports. Keep both outcomes. Missing evidence means HOLD. In [R3](mac.md#third-run-and-matched-checks), the edited file passed 36/36 and the original passed 34/36.

Run PTY and process tests separately, then together.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/server && python3 ../../script/n.py --quick bun run test test/persistent-pty.test.ts)
(cd packages/server && python3 ../../script/n.py --quick bun run test test/process.test.ts)
(cd packages/server && python3 ../../script/n.py --quick bun run test test/process.test.ts test/persistent-pty.test.ts)
```

Build both Web modes. Only `-Check` caught the outdated menu pattern at `model_picker/split.rs:356`. Use separate Cargo targets to avoid stale binaries.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/desktop && python3 ../../script/n.py --extended pwsh -NoProfile -File scripts/web.ps1 -Check)
(cd packages/desktop && python3 ../../script/n.py --extended pwsh -NoProfile -File scripts/web.ps1 -Dev -NoServe)
```

After independent readiness, run `python3 script/n.py --full` once on the same clean SHA. Check the recipe, free space (49 GiB at entry for the old recipe), actual coverage, exits and cleanup. A bare preflight runs zero tests. Pending checks mean HOLD. Retain release exclusions. Keep candidates private.

</details>
