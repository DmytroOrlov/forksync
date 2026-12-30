# ForkSync Goal

Choose a fork tip and an upstream commit. Get a clean local `result` that keeps both sides' behavior and can take the next update.

**Experimental.** Adapt the whole fork once on the target. Test it before you rebuild history. The CLI checks kickoff and history. The project checks behavior. Nothing is published.

The CLI sends the [goal](goal.md) and optional [skill](skills/forksync-rebase/SKILL.md) to OpenCode’s native `/goal`. These revised instructions await a [model trial](experiments/opencode.md#test-the-update).

## First experiment

Run here with JDK 21+, sbt 2.1.4, Git 2.32+ and a POSIX shell. For `probe`, `start` and `status`, use OpenCode v2 with native goals and a local authenticated service.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
sbt test
cli="$PWD/target/universal/stage/bin/forksync-goal-scala"
work=$(mktemp -d "${TMPDIR:-/tmp}/forksync-goal.XXXXXXXX")
sh experiments/pair.sh "$work/pair"
arm="$work/pair/control"
"$cli" probe "$arm"
"$cli" probe "$work/pair/skill"
```

<details>
<summary>If both skill registries stay empty</summary>

First check `opencode service status` and `opencode service get disabled`. With the background service disabled, each API call may start and stop its own server before plugins load. Keep one authenticated instance alive for the whole experiment. In a separate terminal run `unset TELEGRAM TELEGRAM_CHAT_ID` and `opencode serve --stdio --hostname 127.0.0.1 --port 0` with a fresh, nonempty `OPENCODE_PASSWORD` in its environment. Supply the same password through the environment of the launcher and export `FORKSYNC_OPENCODE_PORT` with the numeric port printed by the server. Repeat the probe. This selects only loopback and leaves service settings alone. Close the server's stdin after the last session is idle and unset both variables. Keep passwords out of arguments, logs and Git.

</details>

`sbt test` stages the CLI and tests Git and the judge offline. Both modes use one objective. The probe verifies the path and text of `.opencode/skills/forksync-rebase/SKILL.md` above the skill checkout and its absence in control. **Other skills remain available.** See the [isolation plan](experiments/opencode.md#isolate-the-session) before another comparison.

**Only `start` requests model work.** Use a trusted `opencode` on PATH. Set `MODEL` to the approved `provider/model` or `provider/model#variant`. Start once per directory.

```sh
"$cli" start "$arm" "${MODEL:?choose the authorized provider/model}"
"$cli" status "$arm"
```

`start` saves the session ID before dispatch. If interrupted, check `status` on that session. Do not resubmit an uncertain request. The service keeps normal access outside the lab.

- Require `kickoffVerified`. Check the native goal ID, exact objective and attachment text or absence. An early read can miss delivery.
- Wait for `idle: true` and a settled goal. Check pending permissions in OpenCode. Keep the judge and sibling labs private. Record interventions.
- Require `executionVerified`. Once idle and paused or complete, the launcher checks every assistant message for the selected model and requires positive output tokens on at least one.

For `rpc.unavailable`, the launcher retries only the goal lookup once. If it still fails, check the service and repeat `status` in the same lab.

```sh
"$cli" history "$arm"
sh experiments/fixture.sh check "$arm/repo" result upstream
```

`history` checks the input refs, clean branch, exact target parent, linear series, one commit per input commit, raw author lines and messages. The shipping fixture tests both commits.

After control settles, set `arm="$work/pair/skill"` for the second trial. To test reuse, select the verified arm and prepare another update in its mode.

```sh
git -C "$arm/repo" fetch --no-tags "$work/pair/input" refs/heads/next:refs/heads/next
"$cli" prepare "$work/repeat" "$arm/repo" result next "${arm##*/}"
```

After that trial settles, run `"$cli" history "$work/repeat"` and `sh experiments/fixture.sh check "$work/repeat/repo" result next "$arm/repo"`.

## Another fork

```sh
"$cli" prepare "$work/real" "$SOURCE" "$FORK" "$TARGET" control
```

Use a trusted local checkout with a unique merge base and a nonempty linear fork series. Preparation imports both histories into a new remote-free `repo/`, checks out `result` and saves the plan. The source stays intact. Check the fork tip's contract and setup first. The fixture goal blocks external caches needed by [OpenCode](experiments/mac.md#opencode-fork).

Use the same probe, start, status and history commands. Review each selected diff for ownership. Test the complete product on the exact clean tip. Only require intermediate behavior where the project or fixture specifies it. Keep unverified candidates separate. Save the plan, IDs and evidence before removing your own idle labs.

## Implementation boundary

The launcher uses [session.command](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/packages/core/src/plugin/goal.ts#L483-L494) with `name=goal` and an optional skill attachment. OpenCode starts an unattached goal as a synthetic message and an attached one as a user message. This comparison measures the two actual invocation paths. It cannot isolate the effect of the skill prose alone.

The build excludes both [previous controllers](legacy/).

## Evidence · 29–30 December 2026

[Five fixture runs](experiments/mac.md#inputs) passed with earlier instructions, including a repeat. A legacy implementation skill appeared in five of eight sessions. No isolated comparison established a winner.

**OpenCode remains on HOLD.** Two clean candidates passed `history`. Both retained stale telemetry and failed the original SDK tests. Neither reached full validation. The second study stopped before dispatch.

<details>
<summary>Earlier offline and transport checks</summary>

On Linux x64, JDK 21 and Git 2.56.1, `sbt clean test test` passed twice through the staged controls. Known candidates passed both schemas, including a second update from the first result. The judge rejected ten negative cases. With the official OpenCode 2.6.6 binary, both modes returned distinct native goal IDs and verified kickoffs, including the skill body in the attached arm. An intentionally unavailable model left both goals paused with zero model tokens. This tests transport only.

</details>
