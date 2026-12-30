# OpenCode trial on macOS arm64

The [fork contract](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/docs/fork/contract.md) and validation guide at the original fork tip define success. Keep the project IDs, observer versions and findings in the experiment. The generic launcher needs only the two local revisions and the selected mode.

## Prepare with the goal and skill together

Build with `sbt test`. Run from the ForkSync root. The current [goal](../goal.md) is G2. The earlier G1 blocked generation. A directory containing just a goal cannot supply the skill. The launcher now reports a missing skill before creating the trial directory. This example freezes both inputs in a private directory and checks the attachment before dispatch.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
SOURCE="$HOME/git/opencode"
FORK=fdb5473095feda34d15863179d216645a0979a32
TARGET=7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0
cli="$PWD/target/universal/stage/bin/forksync-goal-scala"
umask 077
mkdir -p "$HOME/ForkSync-results"
work=$(mktemp -d "$HOME/ForkSync-results/opencode.XXXXXXXX")
arm="$work/real"
(
    set -eu
    git -C "$SOURCE" merge-base --all "$FORK" "$TARGET"
    git -C "$SOURCE" rev-list --left-right --count "$FORK...$TARGET"
    input="$work/input"
    mkdir -p "$input/skills/forksync-rebase"
    cp goal.md "$input/"
    cp skills/forksync-rebase/SKILL.md "$input/skills/forksync-rebase/"
    cd "$input"
    shasum -a 256 goal.md skills/forksync-rebase/SKILL.md
    "$cli" prepare "$arm" "$SOURCE" "$FORK" "$TARGET" skill
    cmp skills/forksync-rebase/SKILL.md "$arm/.opencode/skills/forksync-rebase/SKILL.md"
)
```

Expect `9b31adad77abef9b98e00ac0453dd05cc91c4e41`, five fork commits and 903 upstream commits. Compare the objective in `plan.json` with [G2C](mac.md#inputs). Supply any [local project notes](../README.md#prepare-the-branch) before dispatch. Earlier failures below are useful leads. Keep independent test code and results private.

## Check the observer version

The two original Web observers wait for an idle combobox. Upstream `c7b1bd2f6c` gives the field this role only when its list is open. On a disposable copy of the earlier candidate, verify the idle Prompt textbox in the form, open suggestions and check the expanded combobox controls the listbox. Close suggestions, blur, then find the textbox inside the form again.

A separate observer version needs owner authorization. Preserve both archive trees, all previous failures and every assertion. Review the prompt lookup and recipe references, exercise telemetry in both locales and reconnect on the copy, and freeze the tested bytes before use. Keep the model picker observer on the original archive. A failure to reach or satisfy the assertions blocks this route. In the [observer review](mac.md#observer-review) both prompt interactions worked but the exact terminal-rate assertion failed. Check the exact reviewed versions again at the delivered tip and in the full receipt. Diagnostic checks alone cannot qualify the update.

Use the installed OpenCode and the [submit and observe procedure](../README.md#submit-once-and-observe). Check the saved session, attached skill and actual assistant model through final idle. Keep each attempt separate.

Run `"$cli" history "$arm"` after the session goes idle. Check order, messages, author lines and the responsibility of every parent diff. All five reference messages lack a trailing LF. A subject match can hide a changed message.

## Intermediate and tip checks

Use a clean, independent checkout of each commit under review. Keep the test inputs and results outside the model's checkout. Run the following from the checkout root, with the Core checks at the recovery commit and again at the final tip. Run the SDK check on the input fork and candidate tip.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/core && python3 ../../script/n.py --extended bun run typecheck)
(cd packages/core && python3 ../../script/n.py --quick bun run test test/session-runner.test.ts test/session-step.test.ts test/session-runner-tool-events.test.ts)
(cd packages/sdk && python3 ../../script/n.py --extended bun run test test/embedded.test.ts)
```

Keep each exit, including timeouts. The [Mac comparison](mac.md) found an undeclared `providerRequest` at the third commit that the fourth commit supplied. The three-file run can time out before reaching the step test. At each of those two commits, run this additional check and confirm that it selects one test.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/core && python3 ../../script/n.py --quick bun run test test/session-step.test.ts -t '^settles stop on regular step with tool choice default$')
```

Check the SDK test itself on the clean candidate. The SDK command above runs the file in that checkout. Compare its Git blob with the pinned fork before accepting the result.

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

On a change, this check saves the original and exits 1. Run that test against the code and dependencies in each checkout. Keep the same SDK runtime and resolve relative imports from the SDK test directory. Record both outcomes. If the external test cannot run, report the gap and keep HOLD. In [R3](mac.md#third-run-and-matched-checks) the edited file passed 36/36. The original passed 34/36 on the same code.

Keep title generation active. Identify title and foreground requests by their content before injecting a foreground failure. Verify the actual fallback on the wire.

At the TLS commit and at the tip, check startup in a fresh process. A prior test in the same process can establish trust for the rest. Keep the standalone and combined results separate. Check the CLI Web entry and other server callers in fresh processes too.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/server && python3 ../../script/n.py --quick bun run test test/persistent-pty.test.ts)
(cd packages/server && python3 ../../script/n.py --quick bun run test test/process.test.ts)
(cd packages/server && python3 ../../script/n.py --quick bun run test test/process.test.ts test/persistent-pty.test.ts)
```

Check the split Web feature at the model picker change and at the tip. A development build can serve the browser fixtures while leaving that feature uncompiled. Keep each checkout's build products separate.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/desktop && python3 ../../script/n.py --extended pwsh -NoProfile -File scripts/web.ps1 -Check)
(cd packages/desktop && python3 ../../script/n.py --extended pwsh -NoProfile -File scripts/web.ps1 -Dev -NoServe)
```

## What would falsify success?

- Bundled TLS admits unverified work, explicit system trust breaks, or native Desktop accepts an unchecked service. Check retired terminal frames, coalesced replies and real startup.
- Retire the client during a partial download. Check the refusal reason, absence of a new request, removal of the partial file and preservation of a previous copy. A fresh client at the same address must still work.
- Web primary and fallback selection fails via mouse, keyboard or touch, or recovery silently selects the wrong model.
- Live or final generation telemetry goes stale. Keep one stream open across a 15-second gap. Verify resync and at least five late decodes on the same attempt. Test once during prefill before any generated text and once with an existing rate. Establish the attempt with two progress updates if a read was already pending. The percentage must clear too, and late events must never produce a rate for that discarded attempt. Check the next attempt. Delete a parent and check the child state even after navigation hides the display. Verify an unrelated session stays active.
- The estimate double-counts generated output. With a known final token count, vary the provisional character count and tool wait independently. At fixed active decode time, the corrected rate should stay the same.
- A frozen browser check cannot reach its assertion. Preserve both archive trees. Check the idle textbox and the expanded combobox with an active listbox separately. A diagnostic pass cannot replace a failed archive or justify a regression in accessibility.
- An inherited Windows check was weakened to hide a behavior change. The last matching permission rule wins. Test the order of default ask and explicit grants.

## Qualification

Read the project's [validation guide at the original tip](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/docs/fork/validation.md#qualification-points). Its `python3 script/n.py` is the project's own test runner. The bare `--quick` preflight executes zero tests. Check the selected base, command inventory, protected inputs and all affected behavior. A bounded receipt with pending commands must remain on HOLD.

Use the guide's Client `check:generated` command. Confirm that it selected the pinned `rustfmt`, ran the Rust generator and checked the diff. A direct `generate` can succeed using a host tool or skip Rust output when the tool is missing.

Only after independent readiness passes, run `python3 script/n.py --full` once on the same clean commit as the final focused checks. A blocked profile stays NOT_RUN. The original recipe needs 49 GiB free at full entry, including the reserve, after local build outputs. Check available space first. Keep build products tied to the right sources. A shared Cargo target once reused a different binary.

[Prior observations](../legacy/docs/scala-qualification.md#opencode-delivery-and-recovery-29-december) include a negative Web control and [five extra command selections](../legacy/projects/opencode/foreground.json). Use them as leads. Previous approvals and old lab passes cannot qualify this candidate. Report missing or skipped evidence, preserve existing release exclusions and never publish the target.
