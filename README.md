# ForkSync Goal

Choose a local fork tip and a newer upstream commit. OpenCode's native `/goal` ports the combined fork changes to that target, tests them together and then reconstructs the series on a local `result` branch. The [goal](goal.md) defines what to preserve. The [rebase skill](skills/forksync-rebase/SKILL.md) follows a user's action through the new upstream, including callers outside the diff.

**Experimental.** The procedure below needs an operator to monitor execution and check the result. ForkSync checks goal delivery, model execution and Git history. See the [test for unattended use](experiments/opencode.md#test-the-update). Nothing is promoted or pushed automatically. Use a trusted local checkout with one merge base and a nonempty linear fork series.

## One update

Use JDK 21+, sbt 2.1.4, Git 2.32+ and a POSIX shell. For `probe`, `start` and `status` use a trusted OpenCode v2 CLI with native goals and a local authenticated service. Leave the installation and its permissions in place.

### Prepare the branch

Use a prepared fork. Its tracked contract, code map, regression cases, validation commands and failure policy must work in a fresh checkout without earlier conversations or a particular migration tool. Use the versions at the fork tip. Check storage and permissions.

**One project script for tests.** In a fresh checkout, put the script before the usual test command. It prepares a private environment from CI requirements and lockfiles, runs the command in the same directory with the original arguments and returns its exit status. Use the same file for one test and the full profile. Keep setup fixes and their self-tests in this file. Do not add wrapper scripts or separate self-test files.

Run from the ForkSync root. Set `SOURCE` to the absolute path of the source checkout and `FORK` and `TARGET` to locally available revisions. Use the requested target directly. Choose an intermediate target only for independent product value or a demonstrated feasibility issue. A different target needs separate authorization. Choose `MODE=control` for the goal alone or `MODE=skill` to attach only `forksync-rebase`.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
sbt test
cli="$PWD/target/universal/stage/bin/forksync-goal-scala"
umask 077
mkdir -p "$HOME/ForkSync-results"
work=$(mktemp -d "$HOME/ForkSync-results/update.XXXXXXXX")
arm="$work/update"
printf 'Use %s for status and review.\n' "$arm"
"$cli" prepare "$arm" "${SOURCE:?source checkout}" "${FORK:?fork tip}" "${TARGET:?upstream commit}" "${MODE:?control or skill}"
```

Keep the lab outside both repositories. `prepare` reads `goal.md` and, in skill mode, `skills/forksync-rebase/SKILL.md` from the current directory. Check the resolved IDs, expanded objective and optional skill in `plan.json`. Changed inputs need fresh preparation. The isolated `repo/` has no remote. Its input branches are `fork` and `onto`, with `result` initially at `fork`.

For an unattended trial, use the tracked project guides. Do not add `.forksync/PROJECT.md`, a target map or advice from a previous attempt. Keep the external judge, other trials and credentials out of the model's checkout. A location boundary provides no sandbox.

<details>
<summary>Private notes for assisted diagnosis only</summary>

The skill reads `repo/.forksync/PROJECT.md`. To reproduce an assisted case, set `NOTES` to an absolute path. In a fresh lab where neither side owns `.forksync`, run this before probing.

```sh
(
    set -eu
    test -n "${NOTES:?path to project notes}"
    cd "$arm/repo"
    test -z "$(git ls-tree fork -- .forksync)"
    test -z "$(git ls-tree onto -- .forksync)"
    mkdir .forksync
    mkdir -p .git/info
    printf '\n/.forksync/PROJECT.md\n' >> .git/info/exclude
    cp "$NOTES" .forksync/PROJECT.md
    git check-ignore .forksync/PROJECT.md
)
```

</details>

### Submit once and observe

```sh
"$cli" probe "$arm"
```

The probe checks the clean starting state and waits for the location's built-in `opencode.config.skill` plugin to be active. Built-ins can appear in the registry during startup. Once ready, control accepts an empty registry and rejects any `forksync-rebase` entry. Skill mode requires one matching path and body. The launcher repeats these checks before submission.

If the plugin stays unavailable, check `opencode service status` and `opencode service get disabled`. When the service is disabled, separate calls can exit before plugins load. Keep one authenticated server alive for the trial. In a separate terminal run `unset TELEGRAM TELEGRAM_CHAT_ID` and `opencode serve --stdio --hostname 127.0.0.1 --port 0` with a fresh nonempty `OPENCODE_PASSWORD` in its environment. Supply the same password through the launcher's environment and export `FORKSYNC_OPENCODE_PORT` with the printed port. Repeat the probe. Keep passwords out of arguments, logs and Git. After the last session is idle, close the server's stdin and unset both variables.

Only `start` requests model work. Choose the authorized `provider/model#variant` as `MODEL`. Check for saved sessions at this directory first. Run the command once.

```sh
"$cli" start "$arm" "${MODEL:?authorized provider/model and effort}"
```

Both modes deny `skill`, `subagent` and `opencode_session_*` on all resources in this session. Keep unrelated skills installed. The [Mac checks](experiments/opencode.md#isolate-the-session) explain the limits. At `start`, the launcher records the returned ID, model selection and permissions in `session.json`. It checks the saved session and inspects the live Code Mode catalog in memory. `isolation.json` records source names and the check result without prompt text. Keep both files. After an interruption, inspect the saved session and pending requests. A failed submission may already have reached the service. Never resubmit an uncertain request.

```sh
"$cli" status "$arm"
```

Repeat **status** on the same directory until the goal is paused or complete and the session is idle. An early read may precede delivery. An active goal can outlive a successful turn, including while a background tool waits for permission. Record any intervention. When a location reopens the launcher retries one unavailable goal lookup. It never retries submission.

Require `isolation: verified` for the saved and current snapshots. In each snapshot, `tool/execute` and `core/codemode` must appear together exactly once or both be absent. A clean current session cannot repair an inconsistent receipt. `historical` covers older receipts without a catalog check, including those with source names alone. `unavailable` means missing or unreadable evidence. `failed` indicates a mismatch or a restricted tool call. The settled transcript reports the first restricted tool found directly or inside `execute` as `restrictedTool`, even on historical reads.

Require `idle`, `kickoffVerified` and `executionVerified` all true. Check the saved selection against the authorization. The launcher checks the native goal ID, objective and skill attachment. Model verification covers only this session's assistant messages (`executionScope`). Each must have the selected model and a `content` array, with positive output tokens on at least one message. An empty array is valid. Later tokens cannot fill an earlier gap.

After the session settles, `observedLlmCalls` counts recorded Code Mode `llm()` calls by status. An empty object means none observed. `executeDetailsMissing: true` flags missing or malformed nested records. Helper models and provider attempts remain unverified. Review these gaps, goal status, turn outcome and unfinished work separately. Exclude runs with extra skill use, delegation or outside intervention from an isolated comparison.

### Decide whether to reuse it

```sh
"$cli" history "$arm"
git -C "$arm/repo" log --reverse --oneline onto..result
git -C "$arm/repo" diff --stat onto result
```

`history` checks input refs, a clean checked-out branch, first parent, linear order, count, raw author lines and full messages. It cannot verify behavior or decide which test failures matter.

Compare each parent diff with its responsibility. Compare `git -C "$arm/repo" rev-parse 'result^{tree}'` with the tested tree ID. Require intermediate builds only if the project does. Verify user actions, upstream behavior and the project's required checks independently on the same clean SHA.

Use the project's existing rules for exceptions. The CLI does not import a skip list. Keep the actual results, exits and evidence, including known failures and unexecuted checks. A matched upstream failure alone does not establish a regression. Only the project's policy can make it non-blocking. Never grant a new exception in the candidate.

**HOLD** for a regression, an unresolved failure or missing required evidence. Keep the candidate separate from the accepted branch. Report assistance, including any relayed findings or manual repair. Record the branch path and SHA, inputs, time, cost and open work privately.

After acceptance, use the verified repository as the next input. Bring a real descendant of `onto` into it from a local source with that commit. Set `NEXT` to its full ID. This example prepares only.

```sh
(
    set -eu
    git -C "$arm/repo" fetch --no-tags --no-write-fetch-head "$SOURCE" "${NEXT:?next upstream commit}"
    git -C "$arm/repo" merge-base --is-ancestor onto "$NEXT"
    "$cli" prepare "$work/next" "$arm/repo" result "$NEXT" "$MODE"
)
```

Check that the new plan's fork is the accepted SHA and its base is the previous target. Successful preparation demonstrates input reuse. A second verified update needs its own execution and review.

## First experiment

Run `sbt test` for offline transport and Git controls. Scripted results exercise both modes and repeat from each accepted pair. A repeat with a tenfold price error passes `history` and fails the [shipping judge](experiments/fixture.sh). No model runs. To prepare the same fixture for comparison, run the following.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
cli="$PWD/target/universal/stage/bin/forksync-goal-scala"
work=$(mktemp -d "${TMPDIR:-/tmp}/forksync-quotes.XXXXXXXX")
sh experiments/pair.sh "$work/pair"
arm="$work/pair/skill"
"$cli" probe "$arm"
"$cli" probe "$work/pair/control"
```

The two copies have identical objectives. Only `skill` gets the private parent attachment. The control must have no skill with that ID. If authorized, [start and observe](#submit-once-and-observe) one arm at a time. After each settles, check the history and the price of every role at both commits.

```sh
"$cli" history "$arm"
sh experiments/fixture.sh check "$arm/repo" result upstream
```

To prepare a repeat after acceptance, set `MODE=${arm##*/}`, `SOURCE="$work/pair/input"` and `NEXT=$(git -C "$SOURCE" rev-parse next)` and use the next-input commands above with a fresh destination. After a separately authorized repeat, run `"$cli" history "$work/next"` and `sh experiments/fixture.sh check "$work/next/repo" result next "$arm/repo"`.

## Evidence and limits

**OpenCode remains on HOLD.** [Five fixture runs](experiments/mac.md#shipping-fixture) passed with earlier instructions, including reuse. An unrelated implementation skill appeared in two fixture and all three real sessions. Its effect is unknown. Two clean candidates passed history and failed independent checks. The [observer review](experiments/mac.md#observer-review) stopped before dispatch. See the [trial plan](experiments/opencode.md#test-the-update).

Earlier Linux x64 checks with JDK 21 and Git 2.56.1 passed the staged controls, including both fixture schemas and ten negative cases. OpenCode 2.6.6 verified both kickoff paths with an unavailable model. Neither session produced model tokens.

The launcher uses [session.command](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/packages/core/src/plugin/goal.ts#L483-L494) with `name=goal`. OpenCode delivers an unattached goal as a synthetic message and an attached goal as a user message. A comparison of these paths cannot isolate the effect of the skill prose. The [previous standalone project](legacy/) is excluded from this build.
