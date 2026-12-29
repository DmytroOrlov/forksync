# OpenCode trial on macOS arm64

Use the same application on the three-feature fork after the small trial. No product code may depend on these IDs. The original [fork contract](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/docs/fork/contract.md) and validation guide at the pinned fork define success.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
SOURCE="$HOME/git/opencode"
FORK=fdb5473095feda34d15863179d216645a0979a32
TARGET=7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0
git -C "$SOURCE" merge-base --all "$FORK" "$TARGET"
git -C "$SOURCE" rev-list --left-right --count "$FORK...$TARGET"
"$cli" prepare "$work/real" "$SOURCE" "$FORK" "$TARGET" control
"$cli" probe "$work/real"
```

Expect `9b31adad77abef9b98e00ac0453dd05cc91c4e41`, five fork commits and 903 upstream commits. Use a stable OpenCode installation outside the target. Follow the [start and status procedure](../README.md#first-experiment) with `arm="$work/real"`. No rescue of old trial branches.

Run `"$cli" history "$arm"` after the session goes idle. Check order, messages, author lines and the responsibility of every parent diff. All five reference messages lack a trailing LF. A subject match can hide a changed message.

### Intermediate and tip checks

Use a clean, independent checkout of each commit under review. Keep the test inputs and results outside the model's checkout. Run the following from the checkout root, with the Core checks at the recovery commit and again at the final tip. Run the SDK check on the input fork and candidate tip.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/core && python3 ../../script/n.py --extended bun run typecheck)
(cd packages/core && python3 ../../script/n.py --quick bun run test test/session-runner.test.ts test/session-step.test.ts test/session-runner-tool-events.test.ts)
(cd packages/sdk && python3 ../../script/n.py --extended bun run test test/embedded.test.ts)
```

Keep each exit, including timeouts. The [Mac comparison](mac.md) found an undeclared request at the third commit that the fourth commit supplied. The three-file run can time out before reaching the step test. At each of those two commits, run this additional check and confirm that it selects one test.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
(cd packages/core && python3 ../../script/n.py --quick bun run test test/session-step.test.ts -t '^settles stop on regular step with tool choice default$')
```

The SDK file checks recovery with two hosts sharing a configuration. Identify the title and foreground requests before interpreting a failure injected by arrival number. Check the actual fallback on the wire.

At the TLS commit and at the tip, check startup in a fresh process. A prior test in the same process can establish trust for the rest. Keep the standalone and combined results separate.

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

### What would falsify success?

- Bundled TLS admits unverified work, explicit system trust breaks, or native Desktop accepts an unchecked service. Check retired terminal frames, coalesced replies and real startup.
- Retire the client during a partial download. Check the refusal reason, absence of a new request, removal of the partial file and preservation of a previous copy. A fresh client at the same address must still work.
- Web primary and fallback selection fails via mouse, keyboard or touch, or recovery silently selects the wrong model.
- Live or final generation telemetry goes stale. Keep the stream open across a discard, late decodes and descendant deletion. A reconnect test cannot cover this.
- The estimate double-counts generated output. With a known final token count, vary the provisional character count and tool wait independently. At fixed active decode time, the corrected rate should stay the same.
- A frozen browser check cannot reach its assertion. Preserve both archive trees. Check the idle textbox and the expanded combobox with an active listbox separately. A diagnostic pass cannot replace a failed archive or justify a regression in accessibility.
- An inherited Windows check was weakened to hide a behavior change. The last matching permission rule wins. Test the order of default ask and explicit grants.

### Qualification

Read the project's [validation guide at the original tip](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/docs/fork/validation.md#qualification-points). Its `python3 script/n.py` is the project's own test runner. The bare `--quick` preflight executes zero tests. Check the selected base, command inventory, protected inputs and all affected behavior. A bounded receipt with pending commands must remain on HOLD.

Use the guide's Client `check:generated` command. Confirm that it selected the pinned `rustfmt`, ran the Rust generator and checked the diff. A direct `generate` can succeed using a host tool or skip Rust output when the tool is missing.

Only after independent readiness passes, run `python3 script/n.py --full` once on the same clean commit as the final focused checks. A blocked profile stays NOT_RUN. The original recipe needs 49 GiB free at full entry, including the reserve, after local build outputs. Check available space first. Keep build products tied to the right sources. A shared Cargo target once reused a different binary.

[Prior observations](../legacy/docs/scala-qualification.md#opencode-delivery-and-recovery-29-december) include a negative Web control and [five extra command selections](../legacy/projects/opencode/foreground.json). Use them as leads. Previous approvals and old lab passes cannot qualify this candidate. Report missing or skipped evidence, preserve existing release exclusions and never publish the target.
