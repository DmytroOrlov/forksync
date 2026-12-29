# OpenCode trial on macOS arm64

Use the same application on the three-feature fork after the small trial. No product code may depend on these IDs. The original [fork contract](https://github.com/DmytroOrlov/opencode/blob/fdb5473095feda34d15863179d216645a0979a32/docs/fork/contract.md) and validation guide at the pinned fork define success.

```sh
SOURCE="$HOME/git/opencode"
FORK=fdb5473095feda34d15863179d216645a0979a32
TARGET=7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0
git -C "$SOURCE" merge-base "$FORK" "$TARGET"
git -C "$SOURCE" rev-list --left-right --count "$FORK...$TARGET"
"$cli" prepare "$work/real" "$SOURCE" "$FORK" "$TARGET" skill
```

Expect `9b31adad77abef9b98e00ac0453dd05cc91c4e41`, five fork commits and 903 upstream commits. Check the selected order, messages, author lines and responsibility of each parent diff. Use a stable OpenCode installation outside the target. No rescue of old trial branches.

**What would falsify success?**

- Bundled TLS admits unverified work, explicit system trust breaks, or native Desktop accepts an unchecked service. Check retired terminal frames, coalesced replies and real startup.
- Web primary and fallback selection fails via mouse, keyboard or touch, or recovery silently selects the wrong model.
- Live or final generation telemetry goes stale. Keep the stream open across a discard, late decodes and descendant deletion. A reconnect test cannot cover this.
- An inherited Windows check was weakened to hide a behavior change. The last matching permission rule wins. Test the order of default ask and explicit grants.

Read the project's `docs/fork/validation.md` at the original tip. Its `python3 script/n.py` is the project's own test runner. The bare `--quick` preflight executes zero tests. Use focused checks and the full profile on the exact clean commit before claiming real success. The original recipe needs 49 GiB free at full entry, including the reserve, after local build outputs. Check available space first. Keep build products tied to the right sources. A shared Cargo target once reused a different binary.

[Prior observations](../legacy/docs/scala-qualification.md#opencode-delivery-and-recovery-29-december) include a negative Web control and [five extra command selections](../legacy/projects/opencode/foreground.json). Use them as leads. Previous approvals and old lab passes cannot qualify this candidate. Report missing or skipped evidence, preserve existing release exclusions and never publish the target.
