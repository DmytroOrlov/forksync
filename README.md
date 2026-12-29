# ForkSync Goal

Choose a local fork tip and an upstream commit. OpenCode's native `/goal` replays the series on a local `result` branch. The experiment tests whether the same [English objective](goal.md) works better with a [rebase skill](skills/forksync-rebase/SKILL.md). The owner should be able to repeat the update from that result.

**Experimental.** The CLI prepares and submits a trial. It checks the submitted goal and Git history. Behavior needs a separate check. No automatic promotion or publication. Current scope is a trusted local Git checkout with one merge base and a nonempty linear fork series.

## First experiment

Use a JDK 21+, sbt 2.1.4, Git 2.32+ and a POSIX shell. Run from this directory. A working OpenCode v2 CLI with native goals and a local authenticated service is needed for `probe`, `start` and `status`.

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

If both probes repeatedly see an empty registry, check `opencode service status` and `opencode service get disabled`. With the background service disabled, each API call may start and stop its own server before plugins load. Keep one authenticated instance alive for the whole experiment. In a separate terminal run `unset TELEGRAM TELEGRAM_CHAT_ID` and `opencode serve --stdio --hostname 127.0.0.1 --port 0` with a fresh, nonempty `OPENCODE_PASSWORD` in its environment. Supply the same password through the environment of the launcher and export `FORKSYNC_OPENCODE_PORT` with the numeric port printed by the server. Repeat the probe. This selects only loopback and leaves service settings alone. Close the server's stdin after the last session is idle and unset both variables. Keep passwords out of arguments, logs and Git.

`sbt test` stages the program and exercises the external judge and Git controls without an LLM. The pair contains two independent copies of a tiny fork with the same objective. Only the skill copy receives a private parent `.opencode/skills/forksync-rebase/SKILL.md`. OpenCode discovers it outside Git. The control must have no skill with that ID.

**Only the following start command requests model work.** Use a trusted `opencode` on PATH and the approved provider/model, optionally with a #variant. Set `MODEL` to that exact string. Run once per prepared directory.

```sh
"$cli" start "$arm" "${MODEL:?choose the authorized provider/model}"
"$cli" status "$arm"
```

`start` saves the session ID before dispatch. It returns while OpenCode works. After interruption, inspect the same session with `status`. A failed request may already have reached OpenCode. Check for pending permissions there. Never blindly resubmit. The service retains its normal access and configuration. A directory boundary is not a sandbox.

`status` compares the session model with the saved selection and checks the native goal ID and the exact delivered objective. It checks the skill body and its directory in the OpenCode wrapper for `skill`, or the absence of an attachment for `control`. An early read can precede delivery. Recheck pending evidence.

When reopening an idle location, OpenCode may report `rpc.unavailable` while its goal plugin loads. The launcher retries that goal lookup once. It never retries session creation or submission. If the lookup still fails, check the local service and repeat `status` on the same directory.

Wait for both an idle session (`idle: true`) and a settled goal. An active goal can outlive a successful turn when a background tool waits for permission. Check that session's pending requests in OpenCode. Keep the judge and sibling trials out of scope. Record any intervention and check the same session again.

`executionVerified` stays false while the goal is active or the latest turn is still busy. Once idle and paused or complete, the launcher checks every assistant message against the saved model and requires positive output tokens on at least one. Require both `kickoffVerified` and `executionVerified` before reviewing the branch.

```sh
"$cli" history "$arm"
sh experiments/fixture.sh check "$arm/repo" result upstream
```

`history` checks the input refs, clean branch, exact target parent, linear series, raw author lines and messages. The separate quote judge checks behavior at both commits. To test another update from this result, bring the second endpoint into the disposable repository and prepare a new trial.

```sh
git -C "$arm/repo" fetch --no-tags "$work/pair/input" refs/heads/next:refs/heads/next
"$cli" prepare "$work/repeat" "$arm/repo" result next control
```

After starting and observing that trial, run `"$cli" history "$work/repeat"` and `sh experiments/fixture.sh check "$work/repeat/repo" result next "$arm/repo"`. This tests reuse within one project.

## Another fork

```sh
"$cli" prepare "$work/real" "$SOURCE" "$FORK" "$TARGET" control
```

Use locally available commits. Preparation creates a new directory containing a plan and a remote-free repository at `repo/`. It imports the two histories, leaves the source alone and checks out `result`. Read the contract and validation guide at the original fork tip. Check that the goal allows the required setup. The fixture goal limits writes to the checkout, which blocked generation in the [OpenCode trial](experiments/mac.md#opencode-fork).

Use the same probe, start, status and history commands. Compare each commit with its parent and its original counterpart. Test the changes at the commit that introduces them, including clean picks. A later commit can hide a broken intermediate state. Run the project's required checks on the same clean final commit, observing its readiness requirements. See the [OpenCode procedure](experiments/opencode.md).

Keep an unverified candidate separate from any accepted result. Reuse only a verified branch. Save the plan, exact commit IDs and evidence before removing any of your idle trial directories.

## Implementation boundary

The launcher uses [session.command](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/packages/core/src/plugin/goal.ts#L483-L494) with `name=goal` and an optional skill attachment. OpenCode starts an unattached goal as a synthetic message and an attached one as a user message. This comparison measures the two actual invocation paths. It cannot isolate the effect of the skill prose alone.

The [previous standalone project](legacy/) is a complete snapshot. Neither former controller is part of this build or the experiment.

## Evidence · 29 December 2026

On macOS arm64, both invocation paths passed the shipping judge, including every intermediate commit. The shorter goal passed in control and the shorter skill passed with the original goal. Use `control` on a tie. It also passed the second update from its verified result. See the [run table and limits](experiments/mac.md). To compare the other path, set `arm="$work/pair/skill"` after the first session is idle and checked, then use the same start, status and verification steps. For a repeat from that arm choose `skill` in the prepare command as well.

The [OpenCode trial](experiments/mac.md#opencode-fork) stopped short of acceptance. Two clean five-commit branches passed `history`. One had a broken intermediate commit. The other failed a split Web build, standalone startup tests and the original SDK controls. Both retained a stale live rate after a stream gap. Neither qualified for the full profile or reuse.

On Linux x64, JDK 21 and Git 2.56.1, `sbt clean test test` passed twice through the staged controls. Known candidates passed both schemas, including a second update from the first result. The judge rejected ten negative cases. With the official OpenCode 2.6.6 binary, both modes returned distinct native goal IDs and verified kickoffs, including the skill body in the attached arm. An intentionally unavailable model left both goals paused with zero model tokens. This tests transport only.
