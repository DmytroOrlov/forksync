# ForkSync Goal

**Choose a prepared fork and an upstream commit. Start once and return to a clean local `result` branch and one report.** The owner should know what works, what changed and whether to use the branch for the next update. Keep the last accepted branch safe.

## What the owner receives

| Part | Design | Available today |
|---|---|---|
| Migration | One native OpenCode [`/goal`](goal.md) with one explicit [skill](skills/forksync-rebase/SKILL.md). OpenCode controls all rounds. Check the whole change before rebuilding history. | [One real run](experiments/mac.md#isolated-migration) delivered five local commits without hints. Internal delegation is off. |
| Project checks | The project tests the exact candidate. Scala records the outcome. | The CLI can run a trusted `JUDGE` script. Two fixtures support it. Focused checks retain native output and exits. The earlier OpenCode ZIP was checked manually. |
| Independent review | Required after migration. A **new root session** uses a separate review skill, no goal and no migration chat. It reads the frozen result and evidence. | The operator wrote the first report and recommended HOLD. [Automatic final review](experiments/opencode.md#final-review) is planned. |

[Optional help inside the goal](experiments/opencode.md#optional-help-inside-the-goal) can inform the migrator. It cannot replace the final review. A missing review leaves delivery incomplete.

**You decide whether to use the branch.** Read the [report](experiments/opencode.md#owner-report) yourself or share it with an external AI coordinator. Review ends with the report. No automatic feedback, repair, promotion or push. A review cannot change a recorded check result.

## One update

**Experimental.** Use a trusted local checkout with one merge base and a nonempty linear fork series. Use JDK 21+, sbt 2.1.4, Git 2.32+ and a POSIX shell. For session commands use a trusted OpenCode v2 CLI with native goals and a local authenticated service. Leave the installation and its permissions in place.

### Prepare the branch

The maintainer prepares the fork once. For each required user action, record the expected result, code location, known failures and decisive check. Use the tracked contract, map, test commands and failure policy at the fork tip. They must work in a fresh checkout. Check storage and permissions.

**Validation budget.** Establish the local baseline on clean upstream once. Document persistent failures and flakes separately with the test identity, symptom, command and conditions. Ordinary updates use focused checks of affected behavior. Zero full runs are required on the old base, old fork, selected upstream or candidate. A full suite is exceptional and needs a concrete unresolved risk that narrower checks cannot answer.

For a known matching failure, retain the actual outcome and continue. For a new or changed failure, suspect a fork regression. When needed, run only the disputed test on the clean selected upstream under equivalent conditions. If the same assertion fails the same way, record both exits as upstream evidence and continue. Investigate differences, inconclusive runs and fork-only checks. Repair confirmed fork regressions. Never hide failures with retries or broader skips. See the [migration skill](skills/forksync-rebase/SKILL.md).

**One project script for tests.** In a fresh checkout, put the script before the usual test command. It prepares a private environment from CI requirements and lockfiles, runs the command in the same directory with the original arguments and returns its exit status. Use the same file for individual tests and any exceptional full profile. Keep setup fixes and their self-tests in this file. Do not add wrapper scripts or separate self-test files.

**Select the check method before submission.** For CLI verification, set `JUDGE` to the absolute path of a trusted [external judge](#project-judge-contract). Keep it and its evidence private and outside the trial. For an authorized trial without a compatible script, use the submission-only command below. Submission alone cannot issue `VERIFIED`.

Run from the ForkSync root. Set `SOURCE` to the absolute path of the source checkout and `FORK` and `TARGET` to locally available revisions. Port the complete change directly to the chosen target. Never replay commits. A different target needs separate authorization. Use `skill` for the update. The CLI retains `control` for diagnostics and offline tests.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
sbt stage
cli="$PWD/target/universal/stage/bin/forksync-goal-scala"
umask 077
mkdir -p "$HOME/ForkSync-results"
work=$(mktemp -d "$HOME/ForkSync-results/update.XXXXXXXX")
arm="$work/update"
printf 'Use %s for status and recovery.\n' "$arm"
"$cli" prepare "$arm" "${SOURCE:?source checkout}" "${FORK:?fork tip}" "${TARGET:?upstream commit}" skill
```

Keep the lab outside both repositories. For now the operator must start the [private report](experiments/opencode.md#owner-report) and share its path before submission.

The preparation command reads `goal.md` and `skills/forksync-rebase/SKILL.md` from the current directory. Check the resolved IDs, expanded objective and skill in `plan.json`. Changed inputs need fresh preparation. The isolated `repo/` has no remote. Its input branches are `fork` and `onto`, with `result` initially at `fork`.

Keep the judge, other trials and credentials outside the model's checkout. Do not add private notes, a target map or advice from earlier attempts. A location boundary provides no sandbox.

### Submit once and observe

Choose the authorized `provider/model#variant` as `MODEL`. Check for saved sessions at this directory first. Choose **one** command and run it once. Never switch commands after submission.

For CLI verification, append any fixed judge arguments after `"$JUDGE"`. Keep the process running and save the output privately.

```sh
"$cli" start "$arm" "${MODEL:?authorized provider/model and effort}" "${JUDGE:?trusted project judge}"
```

For a trial with separate assessment, omit `JUDGE`. This command only submits. Use `status` to observe the session. Run `"$cli" history "$arm"` on the settled candidate and follow the [review plan](experiments/opencode.md#one-real-update).

```sh
"$cli" start "$arm" "${MODEL:?authorized provider/model and effort}"
```

Both forms probe and submit once. Of the CLI commands, only `start` requests model work. With a judge the CLI also observes the same goal and checks delivery automatically. It keeps judge arguments out of the session. A pending permission can keep the command waiting. Inspect the saved session before any recovery action.

<details>
<summary>Probe, session diagnostics and recovery</summary>

```sh
"$cli" probe "$arm"
```

The probe checks the clean starting state and waits for the location's built-in `opencode.config.skill` plugin to be active. Built-ins can appear in the registry during startup. Once ready, control accepts an empty registry and rejects any `forksync-rebase` entry. Skill mode requires one matching path and body. The launcher repeats these checks before submission.

If the plugin stays unavailable, check `opencode service status` and `opencode service get disabled`. When the service is disabled, separate calls can exit before plugins load. Keep one authenticated server alive for the trial. In a separate terminal run `unset TELEGRAM TELEGRAM_CHAT_ID` and `opencode serve --stdio --hostname 127.0.0.1 --port 0` with a fresh nonempty `OPENCODE_PASSWORD` in its environment. Supply the same password through the launcher's environment and export `FORKSYNC_OPENCODE_PORT` with the printed port. Repeat the probe. Keep passwords out of arguments, logs and Git. After the last session is idle, close the server's stdin and verify exit. If it stays up, stop only the temporary server you started. Unset both variables.

Both modes deny `skill`, `subagent` and `opencode_session_*` on all resources in this session. Keep unrelated skills installed. The [isolation notes](experiments/opencode.md#isolate-the-session) explain the limits. At `start`, the launcher records the returned ID, model selection and permissions in `session.json`. It checks the saved session and inspects the live Code Mode catalog in memory. `isolation.json` records source names and the check result without prompt text. Keep both files. After an interruption, inspect the saved session and pending requests. A failed submission may already have reached the service. Never resubmit an uncertain request.

```sh
"$cli" status "$arm"
```

Use `status` for diagnosis. An early read may precede delivery. An active goal can outlive a successful turn. Record any intervention. The launcher retries one unavailable goal lookup when a location reopens. It never retries submission. After interruption, inspect the recorded session. When settled, `"$cli" deliver "$arm" "$JUDGE"` with the original arguments runs verification again without submitting. Check the validation budget first.

Require `isolation: verified` for the saved and current snapshots. In each snapshot, `tool/execute` and `core/codemode` must appear together exactly once or both be absent. A clean current session cannot repair an inconsistent receipt. `historical` covers older receipts without a catalog check, including those with source names alone. `unavailable` means missing or unreadable evidence. `failed` indicates a mismatch or a restricted tool call. The settled transcript reports the first restricted tool found directly or inside `execute` as `restrictedTool`, even on historical reads.

Require `idle`, `kickoffVerified` and `executionVerified` all true. Check the saved selection against the authorization. The launcher checks the native goal ID, objective and skill attachment. Model verification covers only this session's assistant messages (`executionScope`). Each must have the selected model and a `content` array, with positive output tokens on at least one message. An empty array is valid. Later tokens cannot fill an earlier gap.

After the session settles, `observedLlmCalls` counts recorded Code Mode `llm()` calls by status. An empty object means none observed. `executeDetailsMissing: true` flags missing or malformed nested records. In [full Code Mode](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/codemode/tool.ts#L254-L274), a long `execute` can move to the background after two minutes by default. A [job ID alone](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/codemode/job.ts#L327-L337) supplies no tool history. Helper models and provider attempts remain unverified. Check the goal status, turn outcome and unfinished work separately. Record outside intervention as assistance.

</details>

### Decide whether to reuse it

**VERIFIED** (delivery exit 0) applies to the exact SHA, tree and checks reported by the trusted project script. The native goal must be complete, idle and successful with verified kickoff, isolation and execution. Missing Code Mode details or observed helper model calls block delivery.

Delivery checks the clean, checked-out branch, inputs, first parent, linear order, count, raw author lines and full messages. It invokes the judge and repeats the Git checks. The judge can reuse applicable evidence without rerunning suites. The plan, SHA and tree must stay fixed. A report covers only the stated commit and tree.

**HOLD** (nonzero delivery exit) names the failed action and gives the available cause and recheck command. A pause stops delivery before the script runs. Read the reason with `status`. A trial without a judge has no CLI verdict. Treat missing or interrupted verification as unverified.

**Review every stable candidate, including one on HOLD.** A later review can expose a missed regression on a verified SHA. Preserve the original verdict, actual exits, skips and assistance. Protect the last accepted checkout.

#### Project judge contract

Here `JUDGE` means a trusted external check of project evidence. The CLI does not start a second model. ForkSync runs `sh "$JUDGE" check REPO SHA [ARGS...]` in the judge's directory. `REPO` is absolute. Use committed inputs from `refs/heads/fork` and `refs/heads/onto` and the supplied full SHA. Keep test setup, commands and self-tests together in the project script. Check the complete change, each diff's responsibility, protected regressions and upstream behavior. Require intermediate builds only by project policy. Compare original coverage even when candidate tests pass. Only existing project rules can excuse failures. Keep the actual outcomes privately.

Judge the affected behavior on the exact result. Focused command output with its scope, identity, exit and cleanup is valid evidence. A full-profile archive is optional. Keep observed failures separate from the judge verdict. An applicable known failure or confirmed upstream match alone does not block delivery. A skip supplies no passing evidence. A shared timeout or exit code alone cannot establish a match.

On a fork regression or unresolved material gap, exit nonzero with the action, expected and observed behavior and reproduction details. On success, exit zero and emit just one JSON object with four strings. `result` and `tree` identify the commit and tree actually checked. `forkBehavior` and `upstreamBehavior` describe the independent checks and findings. Keep logs separate. The launcher combines stdout and stderr before reading JSON. See the [shipping judge](experiments/fixture.sh) and [shortcut judge](experiments/test-port.sh). The launcher checks the commit, tree and presence of both descriptions. The trusted project judge determines adequacy and must reject weakened tests, missing work and stale evidence.

#### Use it again

After you accept a verified branch, set `ACCEPTED` to its exact SHA. Bring a real descendant of the previous target into the accepted repository from a local source. Use a fresh directory for each update.

```sh
(
    set -eu
    test "$(git -C "$arm/repo" rev-parse result)" = "${ACCEPTED:?verified result SHA}"
    git -C "$arm/repo" fetch --no-tags --no-write-fetch-head "$SOURCE" "${NEXT:?next upstream commit}"
    test "$(git -C "$arm/repo" merge-base --all "$ACCEPTED" "$NEXT")" = "$(git -C "$arm/repo" rev-parse onto)"
    "$cli" prepare "$work/next" "$arm/repo" "$ACCEPTED" "$NEXT" skill
)
```

This only prepares the next update. A new authorized run needs its own checks and report under the policy at the accepted SHA.

## Offline checks

`sbt test` runs the [Git and transport controls](experiments/test.sh) without inference. The fixtures exercise `deliver DIR --offline JUDGE [ARGS...]` with scripted candidates and no session receipts. Keep these results separate from live delivery.

## Evidence and limits

The [isolated run](experiments/mac.md#isolated-migration) passed the full profile before the split. Two commands failed on the delivered commit with the same tree. Real reuse remains untested.

**Earlier OpenCode trials remain on HOLD.** [Five fixture runs](experiments/mac.md#shipping-fixture) passed with earlier instructions, including reuse. An unrelated implementation skill appeared in two fixture and all three real sessions. Its effect is unknown. Two clean candidates passed history and failed independent checks. The [observer review](experiments/mac.md#observer-review) stopped before dispatch. See the [trial plan](experiments/opencode.md#test-the-update).

Earlier Linux x64 checks with JDK 21 and Git 2.56.1 passed the staged controls, including both fixture schemas and ten negative cases. OpenCode 2.6.6 verified both kickoff paths with an unavailable model. Neither session produced model tokens.

The [native kickoff](https://github.com/DmytroOrlov/opencode/blob/8fb1df121209620b83c2620c9b2591a86b1d9dad/packages/core/src/plugin/goal.ts#L484-L495) uses a user message for a goal with attachments. Earlier control runs used a synthetic message. The [previous standalone project](legacy/) is excluded from this build.
