# ForkSync Goal

Choose a local fork tip and a newer upstream commit. OpenCode's native `/goal` ports the combined fork changes to that target, tests them together and then reconstructs the series on a local `result` branch. The [goal](goal.md) defines what to preserve. The [rebase skill](skills/forksync-rebase/SKILL.md) follows a user's action through the new upstream, including callers outside the diff.

**Experimental.** With a trusted project judge, one start waits for the native goal and returns **VERIFIED** or **HOLD**. Offline controls exercise delivery. Unattended model execution remains unproven. See the [test for unattended use](experiments/opencode.md#test-the-update). Nothing is promoted or pushed automatically. Use a trusted local checkout with one merge base and a nonempty linear fork series.

## One update

Use JDK 21+, sbt 2.1.4, Git 2.32+ and a POSIX shell. For session commands use a trusted OpenCode v2 CLI with native goals and a local authenticated service. Leave the installation and its permissions in place.

### Prepare the branch

Use a prepared fork. Its tracked contract, code map, regression cases, validation commands and failure policy must work in a fresh checkout without earlier conversations or a particular migration tool. Use the versions at the fork tip. Check storage and permissions.

**One project script for tests.** In a fresh checkout, put the script before the usual test command. It prepares a private environment from CI requirements and lockfiles, runs the command in the same directory with the original arguments and returns its exit status. Use the same file for one test and the full profile. Keep setup fixes and their self-tests in this file. Do not add wrapper scripts or separate self-test files.

**Independent judge.** Before starting, set `JUDGE` to the absolute path of the project's trusted [check script](#decide-whether-to-reuse-it) outside the trial. Keep this copy, its reference checks and its evidence private. Use the policy at the selected fork tip. No judge means no verified delivery.

Run from the ForkSync root. Set `SOURCE` to the absolute path of the source checkout and `FORK` and `TARGET` to locally available revisions. Use the requested target directly. Choose an intermediate target only for independent product value or a demonstrated feasibility issue. A different target needs separate authorization. Choose `MODE=control` for the goal alone or `MODE=skill` to attach only `forksync-rebase`.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
sbt test
cli="$PWD/target/universal/stage/bin/forksync-goal-scala"
umask 077
mkdir -p "$HOME/ForkSync-results"
work=$(mktemp -d "$HOME/ForkSync-results/update.XXXXXXXX")
arm="$work/update"
printf 'Use %s for status and recovery.\n' "$arm"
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

Choose the authorized `provider/model#variant` as `MODEL`. Check for saved sessions at this directory first. Run once, appending any fixed judge arguments after `"$JUDGE"`. Keep the process running and read the report on return. To save it privately, append `> "$work/delivery.log" 2>&1` to the command.

```sh
"$cli" start "$arm" "${MODEL:?authorized provider/model and effort}" "${JUDGE:?trusted project judge}"
```

Only `start` requests model work. With a judge it probes, submits once and waits by reading the same native goal. It never sends the judge or its arguments to the session. It runs [delivery](#decide-whether-to-reuse-it) automatically. A pending permission or active goal can keep the command waiting. Treat an interrupted or missing decision as HOLD.

<details>
<summary>Probe, session diagnostics and recovery</summary>

```sh
"$cli" probe "$arm"
```

The probe checks the clean starting state and waits for the location's built-in `opencode.config.skill` plugin to be active. Built-ins can appear in the registry during startup. Once ready, control accepts an empty registry and rejects any `forksync-rebase` entry. Skill mode requires one matching path and body. The launcher repeats these checks before submission.

If the plugin stays unavailable, check `opencode service status` and `opencode service get disabled`. When the service is disabled, separate calls can exit before plugins load. Keep one authenticated server alive for the trial. In a separate terminal run `unset TELEGRAM TELEGRAM_CHAT_ID` and `opencode serve --stdio --hostname 127.0.0.1 --port 0` with a fresh nonempty `OPENCODE_PASSWORD` in its environment. Supply the same password through the launcher's environment and export `FORKSYNC_OPENCODE_PORT` with the printed port. Repeat the probe. Keep passwords out of arguments, logs and Git. After the last session is idle, close the server's stdin and unset both variables.

Both modes deny `skill`, `subagent` and `opencode_session_*` on all resources in this session. Keep unrelated skills installed. The [Mac checks](experiments/opencode.md#isolate-the-session) explain the limits. At `start`, the launcher records the returned ID, model selection and permissions in `session.json`. It checks the saved session and inspects the live Code Mode catalog in memory. `isolation.json` records source names and the check result without prompt text. Keep both files. After an interruption, inspect the saved session and pending requests. A failed submission may already have reached the service. Never resubmit an uncertain request.

```sh
"$cli" status "$arm"
```

Use **status** for diagnosis. Legacy `start` without a judge only submits. After interruption, inspect the recorded session. When settled, run `"$cli" deliver "$arm" "$JUDGE"` with the same judge arguments to recheck without submitting. An early read may precede delivery. An active goal can outlive a successful turn, including while a background tool waits for permission. Record any intervention. When a location reopens the launcher retries one unavailable goal lookup. It never retries submission.

Require `isolation: verified` for the saved and current snapshots. In each snapshot, `tool/execute` and `core/codemode` must appear together exactly once or both be absent. A clean current session cannot repair an inconsistent receipt. `historical` covers older receipts without a catalog check, including those with source names alone. `unavailable` means missing or unreadable evidence. `failed` indicates a mismatch or a restricted tool call. The settled transcript reports the first restricted tool found directly or inside `execute` as `restrictedTool`, even on historical reads.

Require `idle`, `kickoffVerified` and `executionVerified` all true. Check the saved selection against the authorization. The launcher checks the native goal ID, objective and skill attachment. Model verification covers only this session's assistant messages (`executionScope`). Each must have the selected model and a `content` array, with positive output tokens on at least one message. An empty array is valid. Later tokens cannot fill an earlier gap.

After the session settles, `observedLlmCalls` counts recorded Code Mode `llm()` calls by status. An empty object means none observed. `executeDetailsMissing: true` flags missing or malformed nested records. Helper models and provider attempts remain unverified. Review these gaps, goal status, turn outcome and unfinished work separately. Exclude runs with extra skill use, delegation or outside intervention from an isolated comparison.

</details>

### Decide whether to reuse it

**VERIFIED** (exit 0) identifies the local `result`, base, fork, target, SHA, tree and evidence. For a model run the goal must be complete, idle and successful with verified kickoff, isolation and session execution. Missing Code Mode details or observed helper model calls block delivery. The standalone `status` and `history` commands remain diagnostics.

Delivery checks the clean, checked-out branch, inputs, first parent, linear order, count, raw author lines and full messages. It runs the judge afresh and repeats the Git checks. The plan, SHA and tree must stay fixed. A report covers only the stated commit and tree.

**HOLD** (nonzero) names the failed action and gives the available cause and recheck command. Keep the candidate separate. Never resubmit an uncertain request. Preserve the last accepted checkout, private report, actual exits, skips, assistance and unresolved work. A recheck after repair is a new observation.

#### Project judge contract

ForkSync runs `sh "$JUDGE" check REPO SHA [ARGS...]` in the judge's directory. `REPO` is absolute. Use committed inputs from `refs/heads/fork` and `refs/heads/onto` and the supplied full SHA. Keep test setup, commands and self-tests together in the project script. Check the complete change, each diff's responsibility, protected regressions and upstream behavior. Require intermediate builds only by project policy. Compare original coverage even when candidate tests pass. Only existing project rules can excuse failures. Keep the actual outcomes privately.

On failure or a gap, exit nonzero with the action, expected and observed behavior and reproduction details. On success, exit zero and emit just one JSON object with four strings. `result` and `tree` identify the commit and tree actually checked. `forkBehavior` and `upstreamBehavior` describe the independent checks and findings. Keep other logs separate. See the [shipping judge](experiments/fixture.sh) and [shortcut judge](experiments/test-port.sh). The launcher checks identity and presence. The trusted project judge determines adequacy and must reject weakened tests, missing work and stale evidence.

#### Use it again

Use the reported SHA as `ACCEPTED`. Bring a real descendant of the previous target into the accepted repository from a local source. Use a fresh directory for each update.

```sh
(
    set -eu
    test "$(git -C "$arm/repo" rev-parse result)" = "${ACCEPTED:?verified result SHA}"
    git -C "$arm/repo" fetch --no-tags --no-write-fetch-head "$SOURCE" "${NEXT:?next upstream commit}"
    test "$(git -C "$arm/repo" merge-base --all "$ACCEPTED" "$NEXT")" = "$(git -C "$arm/repo" rev-parse onto)"
    "$cli" prepare "$work/next" "$arm/repo" "$ACCEPTED" "$NEXT" "$MODE"
)
```

This only prepares. For another authorized update, use the new arm, the policy at the accepted SHA and a fresh report. Require its own decision.

## First experiment

Run `sbt test` for offline transport and Git controls. Scripted results exercise `deliver DIR --offline JUDGE [ARGS...]` on labs without session receipts. Both modes repeat from the exact accepted SHA. Both hold a tenfold underprice and a weakened shortcut regression. A stub also exercises the single start command. No model runs. To prepare the same fixture for comparison, run the following.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
cli="$PWD/target/universal/stage/bin/forksync-goal-scala"
work=$(mktemp -d "${TMPDIR:-/tmp}/forksync-quotes.XXXXXXXX")
sh experiments/pair.sh "$work/pair"
arm="$work/pair/skill"
"$cli" probe "$arm"
"$cli" probe "$work/pair/control"
```

The copies have identical objectives. Only `skill` gets the private parent attachment. For an authorized comparison, [start](#submit-once-and-observe) one arm at a time with `JUDGE="$PWD/experiments/fixture.sh"` and argument `upstream`. Keep separate reports. After acceptance, set `MODE=${arm##*/}`, `SOURCE="$work/pair/input"` and `NEXT=$(git -C "$SOURCE" rev-parse next)`. [Prepare again](#use-it-again). For the separately authorized repeat use `"$work/next"` and judge arguments `next "$arm/repo"` with the previous arm still at its accepted SHA.

## Evidence and limits

**OpenCode remains on HOLD.** [Five fixture runs](experiments/mac.md#shipping-fixture) passed with earlier instructions, including reuse. An unrelated implementation skill appeared in two fixture and all three real sessions. Its effect is unknown. Two clean candidates passed history and failed independent checks. The [observer review](experiments/mac.md#observer-review) stopped before dispatch. See the [trial plan](experiments/opencode.md#test-the-update).

Earlier Linux x64 checks with JDK 21 and Git 2.56.1 passed the staged controls, including both fixture schemas and ten negative cases. OpenCode 2.6.6 verified both kickoff paths with an unavailable model. Neither session produced model tokens.

The launcher uses [session.command](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/packages/core/src/plugin/goal.ts#L483-L494) with `name=goal`. OpenCode delivers an unattached goal as a synthetic message and an attached goal as a user message. A comparison of these paths cannot isolate the effect of the skill prose. The [previous standalone project](legacy/) is excluded from this build.
