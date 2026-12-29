# Scala qualification for independent supervision

25–29 December 2026 · macOS arm64 · local delivery only

[OpenCode on 29 December](#opencode-delivery-and-recovery-29-december) ·
[Unattended work](#bounded-unattended-work-on-macos-28-december) ·
[Original OpenCode preparation](#preparing-the-original-five-commits-28-december) ·
[Scoped exercise](#opencode-capability-qualification) ·
[Operator path](#operator-path) · [Settings](#recommended-starting-settings) ·
[Project interface](#public-project-interface) · [Findings](#findings-and-negative-controls) ·
[Verification](#recorded-qualification) · [Recovery](#recovery-and-residual-risks) ·
[Measurements](#scale-and-storage) · [Recommendation](#recommendation)

**Reproduction record.** The offline rehearsal used pre-existing caches.
See the [current priority](directed-roadmap.md#current-priority) for what remains
open and the [prepared fork requirement](../specs/001-directed-maintenance/spec.md#what-makes-a-fork-prepared)
for what the project must provide independently of this exercise.

## Scope and trust boundary

The earlier controls below cover 25–28 December. The 29 December section
separates a live HOLD from scripted acceptance and focused project checks.

The starting tree on `main` was clean at the independently reviewed
`2ebc9f509ac9377c7bfd7b6d56cf9c129c2df416`. There were no intervening
commits or local changes. That campaign produced the reviewed revision
`8b9fbe78661776e9aaec5febb6b5b8ba2b8c56af`, the clean starting point for
the [focused follow-up](#recorded-qualification). The previous journal
producer was built from a local Git archive of
`49f0b2076155387007918a3726a6c4933e3f8026` in a disposable directory.

Qualification used the operator-designated macOS executable, version
`0.0.0-dev-202612221049`, SHA-256
`bb11a7cce3b6b76b2ecd55ef9cbe4a7301a04cc0b349c9b74161643710415322`.
The launch kept `--tls-ca-mode=bundled`. Before the operator specified the
trusted path, a separate 2.6.7 startup probe rejected that flag. It
contributed no qualification evidence. All native results below use the
designated binary. The OpenCode exercises read Git objects from the
original source and made changes only in disposable copies. The 28
December session began on clean main at
`8c1c1d373f8c227f3eca04e99616a40ed9fd807f`. We compared the earlier
approval transcripts, status and generated hashes read-only. The
operator's profile, maintenance checkouts, databases and prior runs
were unchanged.
Disposable profiles served scripted responses on loopback. No provider credit,
real model judgment or real migration was involved.

The controls establish what the controller did given the tested evidence.
They cannot establish that a model will find a real semantic regression.
The coordinator and operator still have to judge the result.

## OpenCode delivery and recovery, 29 December

The real update from `fdb54730` to `7a892a11` remains **undelivered**.
The 903 upstream commits and the five ordered references above
`9b31adad` were fixed. The operator approved up to 24 reservations per attempt,
48 in total and a single full profile across both. The first attempt
stopped at IMPLEMENT after 20 reservations and zero full runs. The
remaining time could not cover a new engineering pass, two reviews,
the profile and checkout return. The conditional alternative stayed unused. See the
[observed stop](directed-roadmap.md#29-december-2026-on-macos-arm64).
No current plan incorporates any of the laboratory revisions.

### What the controller can establish

* A native loopback delivery with 16 reservations returned a clean
  checkout after readiness on 15, one validation and final ACCEPT on 16.
  In the corresponding continuation case the controller kept checkpoint
  14 and reported two available, three needed and one missing before
  another dispatch. With a genuine technical stop on 15, reopening
  retained that reason even when a separate evidence check failed.
* An independently built earlier CLI supplied the historical journals.
  New proposals follow a stable order inside each turn. If the
  original invocation under an earlier approval cannot be reproduced,
  the controller refuses replay and preserves any recorded stop
  alongside the verification failure. Never relabel issued references.
* At `592b829` the Scala full gate passed 175 tests with an independent
  lock owner. The two native delivery cases exercised a corrective edit,
  acceptance and another update from that result with scripted replies.
  Both the real run and the new scripted OpenCode rehearsal began on the
  same initial tree and lock. The latter verified 19 foreground literals
  through the native reader, ran 110 AI tests and generated eight changes
  across 25 approved output paths. It stopped deliberately with 41
  conflicts in 30 paths.

### What the project still has to prove

The [five optional checks](../projects/opencode/foreground.json) passed
through the pinned F0 recipe in a separate lab. The real attempt had
the twelve guide entries plus Core publication and Client compaction
checks. The five optional checks require a new approval. None replaces a full profile on a shaped result.

* Run each observer against the build from the same sources. Native
  compilation caught references to two deleted service helpers. A window
  plugin submitted a request before replacement. Only a distinct new
  request could use the recovered connection. Separate controls caught
  buffered terminal frames and shared replies released after retirement.
  Use separate Cargo target directories for source variants with matching
  package names. One shared directory reused the previous executable.
* A real browser kept one stream open across the server discard and saw
  five late decodes without restoring the stale rate. Reverting just the
  handler to the upstream implementation left that rate visible. Exercise
  member-only resync, descendant deletion, a fresh start and independent
  servers separately. The reconnect archive alone cannot establish them.
* The upstream permission selection passed 134 tests. The policy revert
  alone gave 133 passes and the original Windows failure. Preserve the
  order where the default ask overrides an earlier synthetic allow.
  Verify explicit grants after defaults, denial, managed exceptions and
  sibling safety separately. Any changed inherited expectation still
  requires independent review against the specific approved fork need.
* Inspect source layout before spending the only full run. Two Rust files
  exceeded the upstream 800-line limit even though the app built. Keeping
  the slot with the events and admission with the client identity restored
  all 14 architecture checks in the lab. The changed TypeScript selection
  did not include the two JavaScript observers. Verify the actual paths.

For this F0 recipe the 25 GiB reserve must remain free in addition to
12 GiB at preparation, 10 GiB for focused Cargo work and 24 GiB at
full-profile entry. Check the free space at each stage. In particular,
leave **49 GiB free before the full run**, after accounting for any
foreground builds retained in the checkout. The profile prepares its
own copy. A build on already prepared sources and a bare preflight
cannot stand in for execution of that profile or its final receipt.

## Bounded unattended work on macOS, 28 December

The [proposed interruption exercise](scala-edit-boundary-2026-12-27.md#proposed-first-exercise)
ran on macOS 26.7.3 arm64, Git 2.56.0 and the original Native Image
`062bffaffe268c1744df1294f0334aff2c4f961038f06a451e1699e770bdc614`.
The session started at 09:25:32 UTC. Its private directory recorded
the 10:25:32 safety cutoff, 12:10:32 end of engineering work and
12:25:32 final deadline before launch. A separate parent waited against
the earlier of a per-command deadline and the fixed phase cutoff. No
status read renewed either. With the CLI awaiting approval and a suspended
observer, a 12-second limit sent one SIGINT. The CLI exited 3 in 12.02 s,
leaving a free lock, no batch and no ref change.

To reproduce the writer cases, start with the disposable
[delivery fixture](../tests/directed/test_scala_delivery.py), isolated
profile and loopback provider. Approve `run --deliver --target <first> --json`
with one reservation, 300 active seconds and a 90-second turn. Script
one edit of `new.py` followed by an explicit hold. In the **fixture PATH
only**, forward Git to the real executable. On the checkpoint
`update-ref --no-deref --stdin` transaction that updates the work branch,
pass a private `-c core.hooksPath=…` after the normal options. Retain the
stdin and actual child exit, inheriting the lock. Pause a bounded
`reference-transaction` hook at `prepared` and record both PIDs. Production
Git has hooks disabled. Each case used a fresh repository.

| Observer and controller | Git result | Journal and work branch | Active time |
|---|---|---|---:|
| Healthy | 0 | Checkpoint completed once | 22.314 s |
| Two suspended status processes, started one minute apart | 0 | Checkpoint completed once | 97.289 s |
| Lost observer, controller interrupted, hook allowed | 0 | Pending checkpoint, new tip and retained ref | 21.460 s |
| Lost observer, controller interrupted, hook refused | 128 | Pending checkpoint, old tip, staged edit, no new retained ref | 21.377 s |

Both stalled reads returned control in 15.01 s or less. Rechecking the
controller and Git by executable, PID and start time showed the original
processes and held lock. For each interruption, save a live sample, stop
the next status process, then signal only the verified controller once.
It exited 3 with `DIRECTED_INTERRUPTED`. **Git still held the lock with
the old ref visible in both cases.** The status field `writer_released`
covered the already closed OpenCode writer. Always check the repository
lock separately. Its owner metadata can still name the exited controller.

After releasing each hook, reconcile read-only. Compare two bounded
terminal reads with the saved batch ID, authority, pending effect ID,
parent and proposed revision in SQLite. Check Git exit, actual refs,
index, tree and worktree, nonblocking flock, process and group absence
and the server lease. Use `git for-each-ref` for the expected absent ref.
The first harness expected exit 1 from `show-ref --verify --hash` on
absence and saw 128. Independent inspection of the same four repositories
verified all outcomes without another write. Each retained one reservation,
two loopback requests in that turn, zero validations and unchanged source
and destination. The two interrupted journals deliberately remain pending.
Read-only observation cannot acknowledge an effect. No resume was needed
to discover its outcome. This qualifies bounded local work with the
independent timer and retained waits. A lost wait without adequate evidence,
unknown lock or surviving writer still requires a stop.

### Input refusal before a procedure

On the original image, [the altered entrypoint](../tests/directed/test_scala_procedure.py)
was rejected before the install. Restart changed the reason to
`DIRECTED_PROCEDURE_UNKNOWN`. The workspace intent preceded checkout,
and recovery saw an unfinished operation without a revision.

Keep that write order. Only the input checks between verified checkout and
the first launch marker can finish the intent with an input error and zero
executions. The ordinary delivery gate blocks further dispatch using that
same receipt. A changed environment cannot replace the grant. An unfinished
intent with an empty list supplies no such proof. Old ambiguous records,
a crash after a launch marker and an interrupted command remain blocked.

For the focused native controls, use the [Scala test environment](../specs/001-directed-maintenance/testing.md#scala-controller-and-process-recovery)
including the test classpath, with Bun, Bash, Node and rustfmt available.
Run `.venv/bin/python -m unittest -v tests.directed.test_scala_procedure`.
The changed manifest and absent script cases each repeat status across
a fresh CLI resume with a replacement grant in the environment. Check
the unchanged approval hash, one charged turn, original reason, absent
launch marker file and lack of command stream directories.

The rebuilt arm64 image
`bd88bc623528a745e37034c2738faf9f50f738b247e988d247088b31e83db303`
passed six focused cases in 213 s. In addition to both input refusals,
the suite blocked another producer's output and retained an observed
exit 9 for engineering. A test JVM halted synchronously after committing
the generator launch marker and before spawning it. A separate real
generator was interrupted after writing its start marker. Both restarts
kept the original effect and denied retry. All observed groups exited
and leases and locks were free. The Scala regression gate passed 166
tests in 145 s. The optional borrowed-lock case canceled without its
external fixture. The [earlier provided controls](#recorded-qualification)
cover that unchanged implementation.

### Low disk space before OpenCode starts

The original-input rehearsal exposed a second false uncertainty. A
concurrent disposable Cargo build left 22.7 GiB free against the
controller's 25 GiB reserve on this volume. The controller refused to
launch after publishing inputs. It left an older `Launch` intent, with
`writer_released=false`. The active charge rose from 15 s to 35 s on
observation despite zero reservations. We checked the refusal's position
in the code, the returned process and group, free repository lock, empty
runtime directory and private database, unchanged destination, exact
draft and absence of requests. We left that journal as recorded and
never replayed the operation.

Publishing inputs cannot spawn a writer. With a new runtime path the
controller now records `PreparingRuntime` and `start_possible=false`
immediately after publication. It verifies inputs, disk and budget before
the durable `Starting` transition. Only its live caller may spawn. An
existing runtime path or legacy `Launch` still requires reconciliation.
The reserve is unchanged.

A separate Native Image refusal at 19.6 GiB free paused after 6.434 s.
Status confirmed a stable charge, released writer, no runtime directory,
zero reservations and no request. The
[recovery controls](../tests/directed/test_scala_native_controls.py)
also reproduced the refusal deterministically, recovered across durable
writes and interrupted a launch immediately after `Starting`. Repeated
recovery of that last case retained `DIRECTED_RUNTIME_UNRECONCILED`
without a second start.

## Preparing the original five commits, 28 December

**Defer the paid attempt on this host.** The two generators, missing
observers and the Sol editing path are available. The frozen contract
also requires Web model selection and generation telemetry. This update
changes the Web entry, build and shared application. The original 42
checks do not exercise a browser. The installed Mac toolchain cannot
build this Web target. A successful rehearsal does not clear that gap.

The [original objects](#inputs-and-scope) support an offline rehearsal from
**unchanged F0**. Git returned exactly the five ordered references and 903
upstream commits. The CLI produced draft tree
`5844da9e51f703aa5def6b906862aeb107e3bf8a` with 51 blocks in 38 paths.
The [previous scoped delivery](#opencode-capability-qualification) remains
evidence about a different fork. It started with two extra checks, a
reduced plan and selected engineering responsibilities.

For a repeat, [prepare one fresh clone](#prepare-once-per-checkout),
review [what will be approved](#what-the-operator-approves) and check
[what changes between endpoints](#what-repeats-next-week). The
[loopback exercise](#rehearse-without-live-inference) is a test of the
engineering path. It is not part of weekly setup.

### Prepare once per checkout

Use the [Mac toolchain](#reproduction-on-a-prepared-mac) and a local full
source clone at F0. Include the two [observer trees](#archived-project-observers)
outside the branch ancestry. All objects must already exist. Supply only trusted
public packages, Cargo index, crate archives and bare dependency databases.
No developer home, credentials, personal Cargo configuration or compiled
target tree belongs in these caches. The following example uses local
cache keys from this host. Substitute the corresponding public paths on
another Mac. The registry cache alone lacked the locked Rune revision.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
set -eu
umask 077
export BUN_PUBLIC_CACHE="$HOME/.bun/install/cache"
cargo="$HOME/Library/Caches/ForkSync/opencode/cargo"
export CARGO_PUBLIC_CACHE="$cargo/e1d1e7f8469f0fb12f19315d"
export CARGO_PUBLIC_GIT_DB="$cargo/556c6f5f3e69b07a865b32bf/git/db"
target=7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0
work="$(mktemp -d /private/tmp/forksync-opencode.XXXXXXXX)/prepared"
/usr/bin/sandbox-exec -p '(version 1) (allow default) (deny network-outbound)' \
  .venv/bin/python -u projects/opencode/prepare.py "$HOME/git/opencode" "$target" "$work"
```

[Preparation](../projects/opencode/prepare.py) prints the object IDs and
verifies pins before writing settings. It previews the merge in a
private clone because **neither parent has the merged lock and workspace
set**. The preview tree was `9d86efbba9aa9df1b9d0812069788818aa84abfa`.
ForkSync separately restores the fork's deletion of root `AGENTS.md` at
draft time. Preparation creates no commit, removes the clone's remote,
installs the merged locked working dependencies offline with scripts
disabled, lists untrusted scripts, and checks frozen Cargo metadata for
the host and Web, including Rust AI's full feature selection. It restores the
private index and tracked files to F0 and requires clean Git status.
Only ignored dependencies remain in the checkout. The separate recipe
install retains the project's normal lifecycle policy.

The reviewed commands used Bash 5.3.20, Bun 1.4.4, Node v26.4.0 from
`~/Library/Caches/ForkSync/opencode/node-v26.4.0-darwin-arm64/bin/node`,
Homebrew Cargo and rustc 1.100.1, and rustfmt 1.11.0. The ambient Node
was v26.15.1. The project already permits this Rust toolchain for the Mac
profile. The private Cargo cache also receives the native archive from
`~/.cache/seer/ghostty-vt/ghostty-83fb95624b04-aarch64-apple-darwin-releasefast/libghostty-vt.a`
or an explicit `GHOSTTY_VT_LIB`. The observed SHA-256 was
`72f24c48efb09d07e71305e32a2cf78e11e0ebe975bf97bc6b70df50d8b766dc`.
This is a trusted dependency like the public caches. Approval binds the
selected executables. It does not attest the entire dependency graph.

### Web prerequisites and actual limits

The script writes **`rehearsal.sh` only** when it finds Web gaps. This
Mac lacked `pwsh`, `wasm-bindgen` 0.2.129, Rust's standard library for
`wasm32-unknown-unknown` and that target's ReleaseSmall Ghostty archive.
The host compiler returned E0463 for a small Wasm library using `std`.
No tool was installed. For a future run provide compatible executables
on the prepared PATH or through `PWSH_BIN`, `WASM_BINDGEN_BIN`,
`RUSTC_BIN`, `CARGO_BIN` and `RUSTFMT_BIN`. Keep the Rust tools together.
Supply `WASM_GHOSTTY_VT_LIB` or the matching
`ghostty-83fb95624b04-wasm32-unknown-unknown-releasesmall/libghostty-vt.a`
under the same cache root. Never substitute the native archive.

The locked Playwright 1.59.1 selected Chromium headless shell 1217.
Preparation copies that revision from
`~/Library/Caches/ForkSync/opencode/playwright` or `PLAYWRIGHT_CACHE_DIR`.
Chromium 147.0.7727.15 opened an offline in-memory page with that exact
copy. Tesseract 5.5.3 had English data. The project clock scan covered
2,078 files in 59 crates. Frozen metadata resolved 329 Desktop packages
on arm64 and 308 for Wasm, plus the Mermaid, spelling and terminal guest
graphs used by the development build. Release-only Rune CLI metadata
lacked `jxl-oxide`. The chosen `-Dev` path disables that split build.
These observations establish neither a working Wasm link nor a browser
action on the fork.

There is a real negative control. Fetch F0 into an empty repository over
the local file transport with depth six and check it out detached. Stage
its own locked dependencies and browser. With no `target/web`, run
`python3 script/n.py --quick node packages/cli/test/fixture/telemetry.mjs`
from the root. The test process here was confined to loopback. The recipe
launched the source CLI and Chromium. The authenticated request to `/`
returned 404. The observer exited 1 in 5.7 s with clean shutdown and
neither success line. The same depth-six copy reached U0 via `HEAD~5` and
the UI selector processed two files.

Before spending, exercise the supplied Web toolchain with the project's
`scripts/web.ps1 -Check` and `-Dev -NoServe` in order, then its
`packages/cli/test/fixture/telemetry.mjs` through the native recipe on a
buildable control. Check actual behavior again on the resolved candidate.
Telemetry uses the existing served-Web fixture, including the authenticated
local server, synthetic provider, asset hashes, keyboard, mouse, touch,
persisted selections, refusal and fallback, live and completed rates and
painted hover. Include the broader observations below. Their older results
cannot stand in for changed runtime paths.
Only native-only UI parity has the stated exception. Packaged F04 remains
a separate release gate.

### Archived project observers

F0's guide calls for the broader controls when the HTTP client, Web boot,
picker, build or connection epochs change. This interval touches all those
paths, including reconnect scheduling. The archive is outside F0 ancestry.
It was present as local objects, without the dedicated tag. Preparation
checks the trees and availability of every blob at
`d5a5880a76126c140a9ece1b9f8f295eb45b842b` against the frozen guide.
It never fetches or creates a tag. An ancestry-only clone may require
separately authorized provisioning.

The recipe stages only those two trees from the original local clone into
its own fresh validation checkout under `.cache/fork-observations`.
It rejects redirections, existing destinations and wrong Git identities.
It verifies every staged regular file against the pinned blob before use.
The recipe owns the whole disposable directory through cleanup. There is
no operator staging inside a live turn and no extension of `git_source`.
The roles see the frozen guide, archive IDs, staging code and expected
observations. They cannot browse unrelated archive commits. Review the
two pinned trees once when deciding whether to trust the project checks.

- `native-admission` at `b72f362af33807d071d1eee10b0b28a2188c8928`
  links the broader caller against the freshly built kit, including media,
  ticket, reducer and retirement observations. Run the independent headless
  process group as well. On a fresh F0 control the two-job offline debug
  app build took 615 s. The maintained kit check took 62 s. The archive
  exercised ten kit cases plus reducer and sidecar checks in 11 s, then
  thirteen headless process cases in 22 s. Exits and cleanup were clean.
  Removing the individual stall result in either archive log made the
  candidate's evidence check fail.
- `served-web` at `040c1e4f9fd177fa284a4286322ef1a6a078d3a6` adds
  model exchange, variants, current and superseded failures, RTL, retry,
  title timing, localized rates and reconnect. The maintained Web test
  already compares the assets and observed Wasm transfer. In a separate
  F0 routing control the archive's `identity` mode retrieved four clearly
  labelled temporary text files and matched all four digests. Even this
  passed without a real build. Only the mounted tests can demonstrate
  the required behavior.

### What the operator approves

Inspect `$work/settings.sh` and the [project sources](../projects/opencode)
when the prerequisites are available. Keep `rehearsal.sh` for offline use.
The file contains public grants, limits and paths. It selects no provider,
authenticates nobody and starts no migration. Use it in a fresh subshell
only after review. Keep its absolute paths, including the prepared private
HOME. For a separately authorized delivery, supply the existing dedicated
profile's XDG data, cache and state roots, `OPENCODE_DB` and the absolute
`FORKSYNC_OPENCODE` path as in [Operator path](#operator-path). Clear stale
ForkSync settings including loopback and probe settings. Select
`openai/gpt-6.2-sol-fast#low` without Fast. From `$work/repo`, use the trusted
image with `run --target "$target" --deliver`. The default linear series
must match all five printed IDs in order. Review the actual plan before approval.
Do not use a rehearsal checkout or a closed batch for this run.

- The [generator selection](../projects/opencode/procedure.json) restores
  all 15 Client input hashes, 22 output paths, five stage strings including
  `script/generate.ts` and the original spaces, and both `client-generated`
  and `protocol-generated`. The scoped fixture had omitted Rust's
  `methods.ts`, `types.ts`, `example.ts` and the HTTP API generator's
  manifest and `src/index.ts`. The API generator imports the Rust helpers,
  methods imports the examples, and both generation paths use the HTTP API
  package. The canonical original selection matches both historical
  approvals. Four more pins cover the Core script, manifest, Bun and
  Drizzle configuration. Its three allowed outputs are the registry,
  schema and snapshot. New migrations need a separate authority decision.
- The frozen guide supplies 11 literal focused commands. Direct shell
  grants are empty. IMPLEMENT may request ordered generation and candidate
  preflight. The controller checks each producer's own delta before making
  one generated checkpoint. Both roles can read the original history and
  the [approved public text](../specs/001-directed-maintenance/contracts/config.md#scala-delivery-settings)
  at `node_modules/.forksync-inputs/project-checks.md`. The approval shows
  the size and SHA-256. The text becomes part of the durable approval.
  The new database, native and browser commands run in the candidate's
  full profile. They are unavailable as ad hoc agent commands. The
  component experiments below ran separately on disposable copies.
- Neither F0 nor E contains the [registry check](../projects/opencode/check-registry.ts)
  or [native link script](../projects/opencode/check-native-admission.sh).
  They are byte-identical to the files added by the earlier fixture's
  patch. Keep the linker beside the CLI observers under
  `packages/cli/test/fixture/tls-ca-mode`. F0 reserves top-level `script/`
  for its single fork recipe. Only missing files get Add instructions.
  The [recipe addition](../projects/opencode/recipe.patch) uses F0's
  existing runner, build instructions and observers. Together these
  form 17,327 public bytes, SHA-256
  `d538e008c006abed6c54ab2b5f90c13fdde50b281fb06a9a725d0a0a522a63af`.
  The engineer must review and integrate them through normal edits. They
  supply no runtime fix, lint resolution, ownership map or acceptance
  verdict. Adoption changes the candidate and is visible in the five
  parent diffs. The text itself confers no execution permission.
- Preparation takes the original lane IDs from F0's literal plan without
  running its Python. The existing grant requires all of them plus the
  additions in the final receipt. The rehearsal compared each original
  command, directory and kind in order, and checked exclusions, inventory
  and reviewed entrypoints. Presence of an ID alone cannot establish
  equivalent assertions. ACCEPT still needs to inspect the candidate and
  evidence. The 42 original entries cover AI typechecking, the selected
  package suites, compatibility, parity, lint rules, Client and Protocol
  regeneration, Rust AI, Desktop guardrails and Cargo examples. The sixteen
  additions cover Bun version, Core generation, registry, Desktop build,
  linked admission, native service, Web check, Web build, browser telemetry,
  the five archived observations, explicit changed TypeScript lint and
  the local pre-push hook. Cargo metadata selects only two
  `session-view` examples from the original Desktop command. Build the
  actual app, then rebuild and link the kit immediately, then exercise the
  headless app. Cargo uses two jobs and the private offline cache. The
  Web build requests serial companion builds.
- The hook's UI selector exited zero **after skipping** the comparison in
  a shallow checkout without a dev ref. With E explicit, it checked two
  changed files and passed. The full recipe fetches six revisions locally
  so the edited project's `LINT_BASE=HEAD~5` reaches the upstream parent
  after shaping. Require a comparison line as well as a successful hook.
  Running the hook locally never pushes.
- The guide also asks to lint changed TypeScript outside UI. Explicit
  Oxlint paths reached only 234 of 237 files. Even `--no-ignore` left the
  CLI-RS paths out. For this extra command use the project's actual rules
  without `ignorePatterns` in a temporary config next to the original.
  Supply the five-commit change list and compare the reported file count.
  The new check passed on all 236 F0 paths. Against E it selected all
  237 paths, reached the unresolved syntax and rejected the wrong count
  control. All three omitted paths passed separately. The normal hook
  keeps its upstream configuration.

### Rehearse without live inference

Use a **new** prepared directory. From ForkSync run the following in a
shell with normal macOS process visibility. Applying the optional network
filter used for setup to the controller also prevented `/bin/ps` from
running on this host. The focused runner refused to start a test. That
batch was closed at the original draft with one charged reservation and
no generation. Keep process accounting enabled.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
export FORKSYNC_SCALA_TEST="$PWD/target/native/forksync-scala"
export FORKSYNC_NATIVE_TEST="$HOME/bin/opencode"
export PYTHONPATH="$PWD/src:$PWD" PYTHONDONTWRITEBYTECODE=1
.venv/bin/python -u tests/directed/opencode/original.py "$work"
/usr/bin/sandbox-exec -p '(version 1) (allow default) (deny network-outbound)' \
  .venv/bin/python -u tests/directed/opencode/original.py --components "$work"
```

The [rehearsal](../tests/directed/opencode/original.py) uses a fresh
profile and scripted loopback only. It checks the provider URL, config
digest, public checks, pins and lane selection at the actual CLI prompt.
The request uses `scripted/gpt-6.2-sol#low` to exercise OpenCode's native
tool selection. The request exposed `patch`, `read`, `grep`, `glob`,
`shell` and `git_source`, with neither `edit` nor `write`. This tests the
installed editing path. It cannot predict how well Sol will use it.

### What ran and what it proves

The final rehearsal used Native Image SHA-256
`ca6a189fc6e702e4fe4e0aabff5808562d70f9e73245d51f01eb9fbb5ee2ba30`.
The Scala gate passed 167 tests across 13 suites with the same optional
external-lock cancellation. A separate small five-commit native delivery
on the preceding build
`132be03f2c0cf3d0ff217a65afe5aee17fe423f10d5a922e0e1ed6b06dd2af4e`
verified that both roles received the approved text and that a changed
environment could not replace it on restart. The later change concerned
the [pre-launch refusal](#low-disk-space-before-opencode-starts).

The CLI charged four reservations for ten scripted requests, 271 active
seconds over 279.53 seconds wall time. It produced
the original draft and followed the ordinary released-writer checkpoint
path. It stopped deliberately at IMPLEMENT HOLD. Status agreed on the
authority, consumption, operations and reason. No effect remained pending.
The checkout was clean on the work ref, the destination stayed at F0,
and no full validation, shaping, ACCEPT or delivery occurred.

1. The engineer read the actual API dispatcher and ran the approved AI
   timeout and executor tests. Both files ran, with 110 passes, 475
   assertions, exit zero and verified cleanup. It requested generation.
   The frozen install, Client and Core each exited zero. All eight adopted
   paths belonged to the original conflict list. The seven Client results
   matched the earlier real generated bytes. Core regenerated the registry.
   **Thirty paths with 41 conflict blocks remained.**
2. The engineer read the protected text back through OpenCode and passed
   the returned patch to the native tool. Git recorded two additions and
   an update to `script/n.py`. Preflight rejected a real change to the
   root lint script. The rehearsal read the two command definitions,
   updated just that reviewed line and got a successful plan review.
   The plan contained 58 unique checks. Preflight ran zero tests.
   Only the test driver knows that edit.
3. `--components` checked out the exact held checkpoint separately. The
   locked offline install ran the normal lifecycle, installed 976 packages
   and reported three blocked postinstalls. No trust list changed.
   Bun version, Client, Protocol, Core and the database observer all ran.
   With CI and the selected rustfmt, Client reported 208 endpoints, 1,266
   items, 21 flags, 106 definitions and the compatibility bundle. Protocol
   checked OpenAPI. Core ran its incremental and full checks. No tracked
   file drifted. Each missing migration registration was then tested
   separately on a fresh database. Omitting `clear_env_secret` left a
   secret behind. Omitting `compaction_identity` left the table absent.
   The unmodified consumer reopened an existing database, recovered two
   identities each from a retained and a deleted session, invented none
   and wrote nothing on reapplication.
4. The shallow copy could not supply either archived tree. The candidate
   recipe recovered both from the prepared clone. We compared all eight
   files with their pinned blobs and ran Node's syntax checks. The model
   picker, telemetry and reconnect commands each reached the expected
   `target/web/index.html` path and exited 1 on missing assets before
   starting a server. All three lacked the required observations. These
   component checks took 21.41 s together, including setup and controls.

We checked the install warning separately. `bun pm untrusted` listed
eight entries, including four Workerd versions. On the same held copy
both native lint-rule suites ran via `script/n.py --quick` and passed
6 and 10 tests. Ast-grep used its packaged binary lookup. All four
Workerd wrappers printed the expected versions, Sharp encoded a small
PNG, Parcel's watcher loaded and the Plex fonts were present. These
isolated checks needed no new lifecycle permissions. The affected
package suites still need to run on the resolved candidate.

**Further controls, on separate disposable copies.** Reuse the same
preparation and change only the indicated input. Never test a failure
by replaying an uncertain operation.

- In place of turn one's normal work, use a patch to add a comment to
  `packages/httpapi-codegen/src/index.ts`, then request generation. Both
  run and status reported the changed approved input, with zero launches.
  In a different copy add the test table from the scoped `drift` case
  under Core instead. Three successful commands produced an unapproved
  migration file. The controller adopted **nothing** from either workspace.
- On the buildable F0 sources use the frozen guide's native commands,
  isolated homes, offline Cargo and native Ghostty. The debug Desktop
  build took 9 min 38 s after warming kit dependencies. The rebuilt and
  immediately linked kit observed two requests after silence, one after
  a partial body with the spare unused, refusal on cut and retirement
  with identical and rotated credentials. The real headless application
  produced protected reads only in bundled and single-rotation cases.
  All six denials included probes. No installed service was addressed.
- Reverse only the incomplete-body guard as described in the F0 guide,
  then relink. The spare response was consumed, the result was Healthy
  and the observer exited 101. Removing only the stall case on that faulty
  kit gave exit zero. The candidate recipe rejected the missing stall
  observation. Deleting a per-case rotation report from the saved process
  log also failed despite an intact summary. These are tests of the
  recipe's evidence check against real logs. On the final tree inspect
  the assertions and the application paths that produced the lines.
- On clean E select the unavailable-session-model title case in
  `packages/core/test/session-runner.test.ts`. Muting its
  `resolvedKinds.push` left the negative assertion green. Requiring a
  positive primary observation alongside it passed on the intact control
  and failed on the muted one. This was an isolated experiment. Preserve
  upstream tests and check the producer before trusting a negative.

**Source-dependent results.** In independent copies the AI typecheck
completed both 398- and 461-file checks and the promise scanner. The Rust
AI test command reached a conflict in `client.rs` and exited 101 before
running tests. Desktop passed 13 of 14 guardrails. The architecture check
caught an 802-line clean merge and a conflicted 859-line file under an
800-line limit. The actual hook reached repository lint, which reported
ten errors on unresolved code and stopped before typechecking. None of
these diagnostics authorizes changing a limit or skipping a test.

We also ran the frozen guide's three focused trust selections from the
appropriate package directories on F0 with its own locked dependencies,
and on the held checkpoint with the merged dependencies. The parent
recipe had process visibility. Test children used loopback-only networking.

| Selection | Unchanged F0 | Held checkpoint |
|---|---|---|
| CLI TLS bootstrap, integration and network gates | 131 passed, including Bun and Node private HTTPS, WSS and npm | 75 passed, two fixture failures building through conflicted Core history |
| CLI server connection and service lifecycle | 20 passed, one port-owner failure under the filter | 13 passed, eight failures including service startup on conflicted source |
| Client admission, reconnect and PTY | 46 passed | 37 passed, one failed, one error in conflicted Solid data |

On this Mac the extra network filter allowed `lsof` but denied execution
of the setuid `/bin/ps` with exit 71. The port diagnostic lacked the
command after the PID. With normal process visibility the same lookup
worked and F0's unmodified service selection passed all 21 cases using
its private loopback services. Both outcomes were retained. All six
filtered commands and the normal service check had verified cleanup.

The engineer must still repair source, preserve legitimate upstream
changes, assign the five diffs and submit the result for independent
review. Only the controller can run the exact shaped candidate's full
profile. Rebuild and recheck all affected native and Web behavior there.
Any further affected controls from the guide must be addressed on their
actual owners. Earlier F0, E and component results confer no acceptance.

### What repeats next week

The two final offline preparations took **57.84 s and 48.15 s**. The
first overlapped a two-job Cargo build in a separate clone. The script took
one invocation per fresh directory, zero interactive decisions, zero
per-file edits and no reconstruction of grants. Every exported value
matched except the private HOME path. The first clone with dependencies
measured 3.83 GiB and the private home 3.52 GiB by `du -sk`. APFS clones
can share blocks. Prepare one checkout at a time. Leave the 25 GiB
reserve here **plus** space for disposable procedures, the profile
checkout and compiled artifacts. The native control alone used 7.76 GiB
for its target tree. No complete build peak was measured.

We also sourced the generated rehearsal settings in a fresh shell and
declined the default plan after verifying its five references, caps,
commands, pins and project digest. That took 5.08 s and left no batch,
ref change or provider request. The approval is still long at 13,241
bytes in 135 lines. The longest line had 1,058 characters. The saved
selection avoids retyping it, but a human must still review it.

One-time work included locating two complementary Cargo caches, matching
the public tools and archive versions, recovering the full Client grant
and turning the extra project checks into reviewable source. This took
engineering judgment. A warm preparation time excludes that work, cold
cache provisioning, account setup, operator review and the migration.
No person intervened in the measured runs. No human review time was
measured. There was no live provider use or price measurement.

For another endpoint, choose the accepted fork and target, refresh any
missing public dependencies outside the run, prepare a new checkout and
review the printed identities, selection, costs and actual approval.
Recheck changes to the generator entrypoints, output inventory, build
and behavior. A pin mismatch stops setup for review. Never blindly
rehash changed generators. Once the project adopts both observers and
recipe, keep them in the fork. Preparation omits the supplemental patch
when both files are present. Review any partial adoption against the
existing recipe. Novel producer or behavioral changes still need someone
who understands the project. The setup does not infer a new test plan.

That review has a real cost. In this interval seven first-parent commits
touched the 19 pins, five changed the Bun lock and five pins differed
between U0 and E. One edit removed the EnvSecret type reference in the
Client generator. At the earlier endpoint
`9ecb40804f905bc62c8febb10c733ba8c504e871`, only Core's manifest differed
from the grant, in the `htmlparser2` dependency. Preparation reported the
preview tree, path and both hashes in 4.49 s and stopped before the
install. It wrote no settings. The unapproved preview is disposable.
Compare its changed files with the reviewed versions. Keep the judgment
about dependencies and script effects with the project maintainer.

The proposed ceiling is 16 model reservations, one full run and 14,400
active seconds. Validation has its own 7,200-second bound subject to the
remaining budget. This is a single attempt. A failed full run cannot be
retried within that approval. Reservations do not cap provider charges.
Qualify the Web tools and establish a separate spending limit before a
paid decision. Nothing here estimates autonomous success or time to a
fully verified update.

## OpenCode capability qualification

### Why the update stopped being executable

ForkSync started at `35f2a70deb1efdbdc99ce497a70b9c5f4c33abb1` on main.
The [earlier trials](reviews/2026-12-27/03-evidence.md#same-target-two-supervised-scala-trials)
never reached shaping. The later one had already regenerated seven Client
outputs. **The gap existed at approval.** The controller could invoke one
package's `generate` script. It could edit a Core file, instruct the model
to regenerate it and check a proposed recipe. None of those operations
authorized `bun run migration`. The instructions also prohibited manual
merging of generated output. Better model decisions could have discovered
the gap sooner. They could not supply the missing authority.

The [290-commit Python update](v0.2-experiment/9b31adad-evidence.md#what-actually-happened)
shows why the unit of comparison matters. A 49-minute batch passed 41
lanes without intervention. Reconstructing history and addressing static
checks outside that profile still cost time. The 6,790-commit update
also needed assistance. Counting only successful batches hides that work.

An engineer working directly would look up the old files with Git, edit
the inputs, run the two project scripts, inspect the changes and test the
real consumers on the final revision. ForkSync needs to bound those effects
and tie the review to the delivered history. The [package grant and Git
reader](../specs/001-directed-maintenance/contracts/config.md#optional-generation-and-candidate-preflight)
do that without giving either role a general shell. The generator is one
ordered operation over a shared offline install. A separate install per
producer would repeat the expensive checkout and dependency work. Checking
only the final union would admit one script writing another's files.
The project recipe already supplies a way to build and link a probe on the
candidate. A new focused build language or another inventory of project
tests would duplicate it.

### Inputs and scope

| Input | Git object |
|---|---|
| U0 | `9b31adad77abef9b98e00ac0453dd05cc91c4e41` |
| F0 | `4ea53684b85af9b02e7492ddaf79a58c9c859d29` |
| E | `7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0` |

Git independently returned U0 as the merge base, 903 upstream commits
and the exact five ordered [reference IDs](../tests/directed/opencode/qualification.py).
The original mechanical merge had 39 conflict paths including AGENTS.md,
38 after restoring governance. Four carried F0's `linguist-generated`
attribute, including the uncovered Core registry. That signal catches
this omission for an opted-in project. It says nothing about an unmarked
file or a misdescribed producer.

`missing` and `original` use the full unmodified pins. `original` stops
deliberately after generation. The other cases use a disposable child of F0
for a **scoped migration**. Its index starts at U0, restores F0's governance
and fork docs, recipe, schema sources, protocol, Client outputs, Core
session SQL, database tree, snapshot and native observer. It takes the
TLS commit's net-trust, kit, servers and Desktop health owners. E and the
five historical reference commits stay unchanged. The fixture prepends
the restricted review scope to the guide, accounts for unrelated lint
drift, narrows the initial plan to Client and makes installation offline
with lifecycle scripts disabled. The original patch supplied two dormant
observers, now maintained as [project files](../projects/opencode).
With a fixed test clock the old and new staging code made identical
commits and trees for `pass`, `no-stall` and `drift`. The current grants
also retain the five restored Client dependencies and stronger stage
signals. No generated merge result, linked library, database outcome,
repaired Rust owner or activated candidate lane is prepared for the agent.

The loopback provider reads only role-visible inputs, checkout files and
tool results to make engineering and review decisions. The installed
OpenCode performs the edits. IMPLEMENT resolves the native conflicts,
transfers admission guards to the upstream send paths, assigns owners
and later activates checks in `script/n.py`. Independent ACCEPT inspects
the five actual diffs and requires concrete observations. The post-run
oracle checks Git, the journal, archive members and the CLI status. It
never feeds checks or missing file contents to the provider.

### What the controls distinguish

- **Missing authority.** With only Client approved, Git identified
  `packages/core/src/database/migration.gen.ts` before any provider request
  or reservation. Both original-input cases produced draft tree
  `5844da9e51f703aa5def6b906862aeb107e3bf8a` with 51 conflict blocks.
  Adding the reviewed `migration` script gave IMPLEMENT a real operation.
  Its generated checkpoint removed ten blocks in eight files. The 81
  migration modules matched the union of the fork and endpoint. The
  generated schema and snapshot kept their F0 bytes.
- **Registration.** The observer bootstrapped disposable SQLite, rolled
  back the two migration entries and the identity table, seeded an old
  secret, messages and events, then closed and reopened the file. The
  normal `DatabaseMigration.apply` path cleared the secret and recovered
  exactly the candidate and summary IDs for a live and a deleted session.
  Legacy, mismatched, orphan and colliding records introduced no other
  IDs. A second application left the rows, journal and `total_changes()`
  unchanged. On the delivered tree we separately removed each registration
  while retaining every import. Omitting `clear_env_secret` left the
  secret. Omitting `compaction_identity` cleared it but the query for
  the identity table failed.
- **Unexpected outputs.** In `drift`, one extra Drizzle table made Core
  regenerate its schema and registry, rewrite the snapshot and create a
  timestamped TypeScript migration. All processes exited zero. The new
  name was outside the grant, so all eleven changed files stayed out of
  the checkout. The journal recorded a completed rejection with the draft
  as the only checkpoint. A separate small package wrote a later script's
  output. ForkSync stopped before that script could run, including on resume.
- **Historical source.** The consumer call `applyOnly(db, migrations)` was
  absent from the initial patch. Both roles could read it at F0, follow
  `TimelineHost` from `lib.rs` to `host.rs`, inspect U0's deleted
  `env-secret.ts` and read the third commit's backfill. The tool refused
  U0's parent even though the same path was readable there with ordinary Git.
- **Evidence lifetime.** Both the endpoint manifest and the reviewed
  wrapper require Bun 1.4.4. ACCEPT observed that version through the
  frozen wrapper, then asked IMPLEMENT to connect the missing checks.
  After the recipe changed, both the original observation and a successful
  repeat through the old wrapper were ineligible. Only scheduling remained
  available at readiness. The candidate's own `bun-version` lane supplied
  replacement evidence. The version proves the tool choice only.
- **False confidence.** In a separate disposable build we deleted just
  the managed `BodyReadError::Io` arm for `/api/info` and relinked the
  F0 observer. The client consumed the spare response and returned Healthy
  after a partial body stalled. The observer failed. Omitting only
  `"stall"` from the observer's loop let this faulty implementation pass
  silence, closed socket and both authority retirement cases. The integrated
  `no-stall` control omits the same observation on an otherwise correct
  implementation so evidence eligibility can be tested independently.

The [session-runner example](../design-history/product-architecture-review-2026-12-27.md#9-a-behavior-spanning-several-commits)
has the same risk. Local `git merge-file` comparisons of E, U0 and each
of references three and four produced one resolver conflict. Choosing
the fork side preserved the negative title assertion but dropped the only
`resolvedKinds.push`. A useful review needs a positive observation of
resolution, supersession without a stale send or credit in slot three and
telemetry matching the accepted attempts in slot four. Access to the
exact predecessors and shaped diffs helps that review. The scoped exercise
does not execute this scenario or guarantee the intermediate behavior.

### Observed on 27 December

| Case | Active seconds | Model turns / loopback requests | Outcome |
|---|---:|---:|---|
| `missing` | 11 | 0 / 0 | Missing Core authority |
| `original` | 164 | 2 / 6 | Checkpoint `6c80c53dead277fd272844ba4e884cced86fcbd7`, deliberate stop |
| `drift` | 178 | 1 / 5 | Three zero exits, no generated checkpoint |
| `no-stall` | 512 | 7 / 21 | Green profile in 107.672 s, rejected PASS, HOLD, no promotion |
| `pass` | 462 | 6 / 20 | Green profile in 106.545 s, final ACCEPT and local promotion |

The last run used the macOS arm64 Native Image with SHA-256
`062bffaffe268c1744df1294f0334aff2c4f961038f06a451e1699e770bdc614`.
The other cases preceded the final approval display change. We checked
the original generation and withheld review again with the final binary's
read-only status. Independent Git and journal checks found identical
generated bytes in all three successful generation checkpoints. The two
shaped trees differed in one observer loop across 18,283 paths.

The pinned guide requires authenticated requests. The candidate built
the kit, servers and Rune offline, then linked F0's `native-admission.rs`
against those libraries. Silence recovered in two requests. Holding
the socket open after headers and three of 100 promised bytes produced
`Unreachable` in one request, with the healthy spare unused. EOF passed
separately. Without the live stall, ACCEPT had an eligible source for
silence and none for the second control. ForkSync refused the proposed
resolution. This depends on ACCEPT identifying both controls in the first
place. The controller does not infer a requirement from test output.

One approval delivered five commits above E at
`32f32eba6d50165c04e22155131125478002172d`, tree
`f2b6abca394f2a296fa228a4e349b9a7c850bdcd`. The six final witnesses
bound receipt `v-11bfb851c7674aecb5dfe5224cca9a7e` to archive SHA-256
`8ba87fd91c6f44f73f2f4975b951a125058f2a449d89bcf93ceb61192b099379`.
The oracle checked each command log's hash and source, the five
parent-to-child transitions and the conditional destination. Restoring the
Git bundles independently confirmed the exact authors, messages and parents
after the disposable clones were gone. Commits,
receipts, timings and archive hashes are specific to this run.

There was no human intervention after approval and no paid inference.
Preparation included reviewing 14 input pins and 25 output paths, writing
two project observers, scoping the fixture and staging about 3.3 GiB
of public caches. A missing prerelease package, an incomplete database
seed and fixture assertions needed correction during development. Across
eight OpenCode specimens, including the earlier probes and a 633-second
pilot, ForkSync recorded 2,176 active seconds, 24 turns, 69 loopback
requests and three scoped validations. Active times can overlap. The final
run's journal directory occupied 481 MiB. Cargo used two jobs. Recurring
cost, F0's full 42-entry plan, the remaining conflicts and unscripted
engineering and review are unmeasured.

The Scala gate passed 165 tests in 145 seconds. One optional lock fixture
was canceled and passed separately with the held and released controls.
Native tests also exercised two successive deliveries without generator
settings, a denied manual edit, the wrong producer, a lost checkpoint
acknowledgement and an unresolved launch. A single-script approval from
the previous local image retained its original authority and generated
checkpoint under `status` with no further provider request.

### Reproduction on a prepared Mac

Use the independent binary above, GraalVM 25, Git with `check-attr --source`
(tested with 2.56.0), Bun 1.4.4, Python,
Bash 5, Node 26.4.0, rustfmt, rustc and Cargo. The fixture assumes Homebrew
on Apple Silicon. Set `OPENCODE_SOURCE` to a local full clone whose current
branch has the pinned objects. Supply **reviewed public package data only**
in `BUN_PUBLIC_CACHE` (Bun install cache) and `CARGO_PUBLIC_CACHE` (offline
Cargo cache for E). Keep the original caches read-only. This exercise used
private APFS copies of versioned packages matching the merged lock, including
prereleases, and only the three Cargo subdirectories below. No user profile,
credentials, Cargo configuration or build target is needed.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
set -eu
unset FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT
sbt --batch --no-global testFull
sbt --batch --no-global GraalVMNativeImage/packageBin
export FORKSYNC_SCALA_TEST="$PWD/target/native/forksync-scala"
export FORKSYNC_NATIVE_TEST="$HOME/bin/opencode"
export NODE_BIN="$HOME/Library/Caches/ForkSync/opencode/node-v26.4.0-darwin-arm64/bin/node"
export PYTHONPATH="$PWD/src:$PWD" PYTHONDONTWRITEBYTECODE=1
export FORKSYNC_PROOF_DIR="$(mktemp -d /private/tmp/forksync-proof.XXXXXXXX)"
cache="$FORKSYNC_PROOF_DIR/cache"
mkdir -p "$cache/home/.bun/install" "$cache/cargo/registry" "$cache/cargo/git"
cp -cR "$BUN_PUBLIC_CACHE" "$cache/home/.bun/install/cache"
cp -cR "$CARGO_PUBLIC_CACHE/registry/index" "$CARGO_PUBLIC_CACHE/registry/cache" "$cache/cargo/registry/"
cp -cR "$CARGO_PUBLIC_CACHE/git/db" "$cache/cargo/git/"
for mode in missing original drift no-stall pass; do
  .venv/bin/python -u tests/directed/opencode/qualification.py "$mode" "$OPENCODE_SOURCE" "$cache"
done
```

Each invocation creates a separate clone, private HOME, XDG roots, databases
and loopback provider. It checks the pinned model, provider URL, disabled
fallback and expected private config digest before approving once. The CLI
supervisor allows 1,800 seconds including approval, then interrupts and
waits up to 45 seconds. On timeout, inspect the original effect and writer
lease before any further action. A stopped observer cannot release a writer.
Keep the printed private directory for `cli.log`, `run.json`, the journal
and archive. Failed generation keeps its own `/private/tmp/proc-…` workspace.

## Operator path

Use a dedicated local full clone on a clean direct branch. Keep the clone
exclusive until all possible writers have been reconciled. The selected
commit must already be local. No fetch, publication or credentials belong in
the project instructions. Use the designated native binary, an isolated
preconfigured profile outside the clone and the selected provider binding
shown by the approval. Keep the private batch directory intact.

```sh
unset TELEGRAM TELEGRAM_CHAT_ID
forksync-scala run --target COMMIT
forksync-scala run --target COMMIT --draft-only
forksync-scala run --target COMMIT --implement
forksync-scala run --target COMMIT --deliver
forksync-scala status
forksync-scala status --json
forksync-scala resume --run-id ID
```

Choose **one** run mode in a fresh clone. With terminal input, the first
command proposes the engineering loop, validation and conditional local
update. With redirected stdin, select `--deliver` explicitly for this mode.
The redirected default and `--draft-only` stop at a possibly conflicted
draft. The single IMPLEMENT mode permits one reservation and may retain an
edit. Both partial modes exit 1 on success. Starting from a subdirectory
works. The normal
destination is `forksync/maintenance`. With no override, ForkSync selects
the complete linear fork-only history. `--series single` requests one net
commit. `--series OID,OID,...` specifies single-parent references in order.
A delivered update can be followed by a newly approved delivery on the
accepted destination in the same clone. Preserve all earlier batches.

At the prompt review U0, F0, endpoint, series, destination, profile, model,
binary and instruction hashes, command grants, log disclosure, interpretation
of the original baseline and limits. Enter `y` only for the plan you intend.
The first F0 measurement is deferred, so an inherited failure cannot excuse
a red final candidate. Subsequent maintenance reuses the accepted pair and
its verified green evidence.

### Recommended starting settings

These are recommendations for the operator's independent decision. The
qualification never selected a live binding. Keep `FORKSYNC_LOOPBACK` unset
for a real run. Select `FORKSYNC_OPENCODE` by its trusted absolute path and
`FORKSYNC_MODEL` as `provider/model#variant`. Use an existing native
`OPENCODE_DB` with the matching `HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME`
and `XDG_STATE_HOME` directories. Defaults are the database
`$XDG_DATA_HOME/opencode/opencode.db`, and the data, cache and state roots
`$HOME/.local/share`, `$HOME/.cache` and `$HOME/.local/state` on first use.
Do not place authentication data in arguments, these grants or project files.

| Setting | Initial recommendation | Reason |
|---|---|---|
| `FORKSYNC_QUIET_SECONDS` | 120 | Maximum allowed admission interval, including model and ownership checks. |
| `FORKSYNC_TURN_SECONDS` | 3600 | Allow sustained investigation while bounding a stuck request. |
| `FORKSYNC_MAX_MODEL_TURNS` | 16 | Allow multiple objections and repairs while bounding reservations. |
| `FORKSYNC_MAX_VALIDATION_RUNS` | 1 for the packaged OpenCode profile, 2 otherwise | The packaged profile fixes a single run. A different project can authorize a rerun on a changed candidate. |
| `FORKSYNC_ACTIVE_SECONDS` | 18000 | Budget for engineering, review, the approved profile and checkout return. Check any separate wall deadline before starting. |
| `FORKSYNC_FOCUSED_COMMANDS`, `FORKSYNC_RECIPE_CHECKS` | Select a few trusted read-only project checks, or `[]` | Allow useful investigation where the operator understands the code and output. |
| `FORKSYNC_TOOL_PATHS` | `{}` unless a public tool binding is required | Limit dependencies on ambient tools. |
| `FORKSYNC_PROJECT_CHECKS` | Omit unless the project needs supplemental checks | Share the approved public text with both roles and provider. No command permission is added. |
| `FORKSYNC_PUBLIC_FAILURE_LOGS` | `[]` unless the project can vouch for specific lanes on failure | Diagnostic text can contain secrets. |

A new delivery needs at least three model reservations. With fewer,
ForkSync preserves the checkpoint and holds before project preparation
or inference. For an isolated engineering experiment use the separate
`run --target "$TARGET" --implement` mode. An experiment cannot promote a candidate.

For example, with 16 shared reservations, a fourteenth IMPLEMENT can
return ready, reach independent readiness on 15, validate the same
candidate and reach final ACCEPT on 16. If it continues, even to request
a procedure, the next IMPLEMENT and two reviews need three reservations.
ForkSync reports the shortfall of one before dispatch. A technical HOLD
retains its own reason. A full run needs one remaining review slot and a
complete red result needs another run before a new repair. An applicable
green receipt still supports final review and follow-up on the identical
candidate. Observation and safe release can finish without a new charge.

These checks reserve nothing in advance. A reservation can generate
several provider requests.
ForkSync has no monetary cap. Use an independent spending limit if the
provider supports one. The five numeric settings in the table are the
current first-delivery defaults. New approvals reuse previously selected
limits unless overridden. Resume follows the saved limits, including older
approvals with absent caps. A one-turn approval defaults to 3600 seconds. Admission is 1–120
seconds, whole turn 1–86400, other caps positive Scala `Int` values in
seconds or counts. HTTP requests have a ten-second maximum. Disk admission
requires at least the lesser of 25 GiB and 10% of each volume. Plan additional
space for the checkout, build, retained archive and repeated evidence.

## Public project interface

1. Track nonblank UTF-8 `docs/fork/contract.md`, `keepers.md`, `seams.md`
   and `validation.md` in that directory, plus
   `.specify/memory/constitution.md` and a regular `script/n.py`. A tracked
   root `AGENTS.md` is also frozen when present. Ensure
   `node_modules/.forksync-inputs/` is ignored, untracked and unoccupied.
   Document behavioral obligations, known ownership changes, regression
   witnesses and which checks establish them. The controller supplies the
   reference history and shaped parent-to-child diffs.
2. Keep `python3` on PATH and all bound executables outside the clone.
   The controller executes the **protected shaped copy** of `script/n.py`
   with the approved absolute interpreter, no user arguments, checkout root
   as cwd and a 7200-second timeout. Resolve project paths from cwd.
   The clean environment has approved HOME and PATH, `LANG=C.UTF-8`,
   `PYTHONDONTWRITEBYTECODE=1`, `GIT_CONFIG_GLOBAL=/dev/null`,
   `GIT_CONFIG_NOSYSTEM=1`, empty `GIT_ALLOW_PROTOCOL`,
   `GIT_NO_LAZY_FETCH=1` and `GIT_OPTIONAL_LOCKS=0`, plus approved public
   `*_BIN` paths. No arbitrary environment override or shell program is
   supported by the full invocation. If stability testing is present,
   the lane ID `app-stability` requires the stability-server record.
3. Print exactly one absolute normalized ZIP path to stdout. Send diagnostics
   to stderr. Keep the archive available, regular and private. Use distinct
   safe member names, including UTF-8 `receipt.json` and `commands.json`,
   each at most 16 MiB. The receipt must name the exact source
   `{"head":"COMMIT","tree":"TREE"}`, `recipe_sha256`, actual integer
   `exit`, `status="NATIVE_PROFILE_RESULTS_COLLECTED"` and `pending=[]`.
   An optional `all_selected_commands_green` must agree with the results.
   Explicit `selected_commands` or `selected` lists must cover precisely
   the recorded command IDs, each once. The path must end in `.zip` and
   stdout must fit within 64 KiB.
4. `commands.json` is a nonempty array. Each command needs a unique nonblank
   `id`, matching `source`, nonempty string-array `argv`, absolute `cwd`,
   object `environment`, integer `exit`, booleans `ok` and `test_ok`,
   `cleanup_errors=[]`, distinct log member `log` and raw log `sha256`.
   A nonzero child exit with `ok=true` makes the profile incomplete even
   if the wrapper exits nonzero. No repair or public excerpts follow.
   A zero exit may still accompany a project-reported test failure.
   No unresolved selection, error, signal, timeout, interruption or truncation
   may be present. All referenced logs and auxiliary members must be intact.
   A stability server requires its own cleanup list, integer `exit_after_stop`
   and digest for `logs/stability-server.log`. All lanes and the actual
   wrapper wait must be green to promote. The project owns the tests,
   selection and interpretation. ForkSync does not parse a test framework.
5. The [exact settings](../specs/001-directed-maintenance/contracts/config.md#scala-delivery-settings)
   allow literal root `grep` and `python3 relative/check.py` commands, or
   `{"workdir":"packages/core","argv":["--quick","bun","run","test","test/example.ts"]}`
   in a JSON list for `FORKSYNC_RECIPE_CHECKS`. The latter runs frozen F0
   `n.py` on working sources via `/usr/bin/env -i -C`. Supported forms are
   standalone `--quick`, or `--quick` / `--extended` followed by
   `bun run test`, `bun run typecheck`, `cargo test` with optional literal
   relative paths or filters, or exactly `node --version` or `bun --version`.
   Use `.` or an existing unredirected relative package directory. The
   recipe grant requires literal paths. Whitespace in executable or
   environment values, shell expansions, hidden components and extra options
   are excluded.
   `FORKSYNC_TOOL_PATHS` maps uppercase names such as `NODE_BIN` to absolute
   executable paths. The roles must issue the complete approved foreground
   command from the root. Clarification has no shell grant. Direct grants
   carry over to the next approval unless cleared with `[]`. Recipe grants,
   public tool overrides and disclosure require explicit selection again.

**Project changes are conditional.** If the guide lacks actual cwd, focused
argv, coverage boundaries, stable positive and negative output lines, cleanup
or safe public diagnostics, document those. If the recipe depends on its
own file's location, leaks credentials, omits native execution records or
does not distinguish failed tests from interruption, correct that interface
before approval. No maintained project was inspected or modified. No
project-specific change is asserted to be necessary.

## Findings and negative controls

The controls use invented project behavior. None comes from a future
migration. The [test instructions](../specs/001-directed-maintenance/testing.md#scala-controller-and-process-recovery)
describe the independent lock, process and journal fixtures.

**A1 · Late peer confirmed.** The original final read refused without
saving the identity. Both implementations failed the stricter shared
contract. The final submission gate now records the peer and pending
sample before any retry. The role stays reserved and unsent. An empty
active map still requires recursive checks for every remembered session.
The normal drain also checks the authenticated server, family, role,
pending decisions, history and last inventory. A pending observation
blocks release even if the server disappears. No cancellation is sent to
a foreign peer. The shared test covers missing inventory, job-only restarts,
drainage, a lost reply and no second POST. A test-only runtime injected
a final-read peer and a surviving grandchild across two JVM deaths in
each of IMPLEMENT, readiness and final review. Each original message and
reservation survived. Three turns took four provider requests including
a tool exchange. A separate control kept a real peer active through expiry.
Only the late peer and its job inventory were synthetic in the injection.

**A2 · False repeated veto confirmed.** Empty `findings` arrays can ask
about different outstanding IDs. The decision now compares the original
IDs behind short references, blocking content without its local ID, missing
questions and applicable focused or lane evidence on the same purpose and
candidate. The scripted sequence asks for A, then B, then repeats B.
It stops after eight turns with `DIRECTED_VETO_OPEN`. Two resumes preserve
the veto, zero validation charges and F0. A cosmetic local ID change cannot
restart the same objection. This is structural identity, with no attempt
to classify free-form paraphrases semantically.

**A3 · Lost handoff confirmed.** An explicit empty list masked the
IMPLEMENT answer. The old implementation failed the new handoff test.
The nine combinations of absent, empty and populated observations and
operations now preserve each known field independently and fill each
unknown one once. A new approval requires both for an addressed runtime
finding. Omitted `controls` covers the whole list. An explicit empty
subset is invalid. The existing per-control checks already distinguished
a corrected reference from a contradictory repeat. Tests retained those
semantics, mixed sources, independent findings and reopening. A contrary
result invalidates earlier witnesses for that control and needs a later
qualifying observation. A readiness deferral proves no execution.

**A4 · Replay incompatibility confirmed.** The common `deliver_local`
authorization alone does not distinguish an old manifest, a missing
evidence index or the spelling used in discovery hashes. The producer
test uses actual prior binaries and kills the producer after reading a
committed operation. No SQL edits simulate the old controller.

| Producer and state | Safe behavior |
|---|---|
| 49f0b20 draft and completed one-turn IMPLEMENT | Read and resume twice without changing the saved authority, database, refs or provider count. |
| 49f0b20 Prepared, Acknowledged, shape, validation preparing, observed or linked | Hold on each boundary and both retries with `DIRECTED_HISTORICAL_DELIVERY`. Use the original build to reconcile the same run. |
| 49f0b20 completed delivery | Check the stored dispatch against its original authority and history, verify native transcript and hashes, recheck inline green logs against the archive, series and decision. A new approval can then use that pair. |
| 2ebc9f5 indexed reservation | Changing the environment to one turn and enabling excerpts on resume cannot amend the frozen three-turn authority. |
| 2ebc9f5 indexed completed read | Hashing `docs/./fork/keepers.md` as a different path caused a false hold. Reproduce the original spelling for this contract. |

An ambiguous delivery before the first dispatch, with neither a policy
nor a public tool marker, is also held. The projection of pre-index
evidence is for completed pairs only. Old answers retain their original
assessment. The controller does not manufacture new witnesses, grant
disclosure or perform a pending historical promotion. Preserve the
original CLI, native profile and all retained files until transition.
Other unrecognized or contradictory journals can still require manual
reconciliation.

**A5 · Failure evidence and admission gaps confirmed.** Before the fix,
an explicit selection mismatch passed a green control. Require exact
coverage when a list is supplied. Distinguish a real project failure
(including a recorded nonzero child exit) from an interrupted child,
signalled wrapper, missing wait, missing cleanup, truncation, inconsistent
selection or damaged member. Only complete, released failure permits
engineering repair. Do not retry the same failed tree. In the physical SIGTERM counterexample, the reviewed build accepted the
wrapper's claimed exit 143 and reached four reservations. It stopped only
at the unchanged validation premise. The current build observed -15,
kept the mismatching archive unresolved and stopped at two reservations.
The separate child-signal case reported an incomplete result even after
the wrapper returned 1 and cleanup was verified. The interrupted
fixture stopped with one charged validation and no new prompt on repeated
resume. A real assertion failure reached IMPLEMENT and subsequent ACCEPT
through the public grant, then the changed tree passed. Without a grant
the role receives the indexed result and command metadata. The 32 MiB
malformed log test found a late complete line and rejected a suffix.
Reading a display tail does not skip integrity verification. The wrapper
streams are retained by streaming, with at most 64 KiB of stdout decoded
as the archive path.

**A6 · Grant usable, applicability needed tightening.** Existing literal
forms worked through native OpenCode. A package-local F0 check invoked an
approved Node executable, checked the environment and read working sources.
The candidate changed its recipe. The two protected copies and the receipt
distinguished them. A probe made before shaping or through a different F0
recipe cannot witness the new candidate. Even when two approved checks
can produce the same line, ACCEPT must run an applicable one for `current`.
The original tool index identifies which check supplied it. Recheck
directory and tool identity. A successful preflight, a wrapper exit, a
scheduled lane or a matching string in the wrong lane does not prove
execution of the intended test. No additional shell grammar was justified. The change to the recipe
is visible for independent assessment. The scripted reviewer demonstrates
visibility only.

**A7 · Bounded default needed.** The existing volatile-output filter,
novelty by tree and one correction already stop simple repetition.
Normalize equivalent new source paths, exclude generated inputs and keep
novel source observations and successful focused results usable without
a tree delta. A report that only read the generated state did not buy a
new turn. Repeating an unresolved ownership assignment on the unchanged
tree stopped the scale fixture. Free-form changes can evade a repetition
heuristic, so new approvals default to 16 reservations. The previous
allowance remains authoritative on resume.

**A8 · Accounting and ownership.** A detected backwards or overflowing
active clock now disables further spending and still permits recording
release. Tests simulate bad clock inputs, without changing the host clock.
An unsent expired generation may drain and close. A reservation remains
charged. A possibly sent prompt cannot be sent again. Cancellation needs
positive ownership, ancestry and a durable attempt before the request.
The real stop controls cover operator interruption, active expiry, lost
interrupt reply, a delayed descendant, lost server identity, paginated
history, refused shell, and a lost wait even with an archive on disk.
No HTTP reply proves release.

## Engineering decisions and write order

* Under the existing repository lock, reserve first. Authenticate and
  reconcile live work, verify frozen inputs, cursor, space and time, then
  commit the possible-dispatch marker. Only the live caller crossing that
  commit may POST. Stop intent precedes inventory and attempted cancellation.
  Terminal history, attributed edits, shutdown and verified absence precede
  a checkpoint. Only released holds pause active time.
* Validation intent precedes disk admission, durable launch possibility
  and charging. Only that caller may launch. Persist the wait and retained
  objects before receipt linkage. A verified receipt can be relinked.
  A file that happens to exist cannot replace the wait.
* The same typed promotion proof binds exact ordered candidate, knowledge,
  role decision, manifest and green receipt for intent, CAS reconciliation
  and reporting. A third tip is preserved. If the intended tip is already
  present, reconcile the acknowledgement. If F0 remains, repeat the gate
  before a conditional local update. Checkout return is separate.
* The distage module supplies the journal, Git, observations, admission,
  controller and contextual factories. Runtime and validation construction
  depends on an acquired lock and batch identity. The runtime override in
  the crash harness exercised the actual controller. Retain the small
  factory and real process tests. A client finalizer has no authority to
  stop outstanding work. BIO owns effect composition and resource release.
  No in-memory transaction or new DI layer was needed.
* Expected proof rejection uses immutable values and typed errors.
  External JSON, journal, Git and filesystem boundaries still translate
  invalid evidence or rejected IO into diagnostics. Some decoders and
  imperative series reconstruction retain local exceptions. The replay
  path still uses opaque JSON for frozen evidence. Validated accessors
  replaced unsafe extractions at public and journal boundaries. Existing
  explicit phase transitions and wire codes remain in place.
* Native requests keep GET/200 for reads, JSON POST/200 for submissions,
  bodyless POST/200 for interrupts and bodyless POST/204 for job cancellation.
  The HTTP tests check body, status, decoding bounds and a streaming
  deadline. The response cap is 8 MiB.
* The v8 instruction resources and compact AGENTS guidance remain unchanged.
  New delivery prompts point to the patch index, history, focused grants,
  evidence limits and previous diagnostics. Safety requirements stay
  distinct from advisory investigation aids. No extra role, coverage
  quota, automatic command discovery or project test parser was introduced.

## Recorded qualification

### Focused follow-up to 8b9fbe7

The rebuilt arm64 `target/native/forksync-scala` has SHA-256
`fec1d8d7cb043baba44598544fcc1c83c3ea51979b5f228ee49d8bd9fb3cce07`.
The reviewed image reproduced all three issues. The rebuilt image
required the applicable command and retained the contradictory exit
without sharing a log excerpt. With two model reservations it stopped
before validation. When the last permitted run failed it stopped before
repair. Two resumes in each case preserved the counts and destination.
A previous reservation for an unsent repair remained charged while the
writer drained. A green receipt supported final and follow-up review
without another validation.

The Scala gate passed 139 tests with the external lock case canceled.
The separate lock trial passed 27 tests. Releasing the lock caused only
the expected borrowed-lock assertion to fail. All 36 scripted cases
passed on macOS, including six journal compatibility cases. Additional
stops on the reviewed image verified that an uncharged validation
remained unlaunched and a recorded wait still linked to its receipt
after model reservations ran out.

### Initial campaign through 8b9fbe7

The host ran macOS 26.7.3 arm64, Git 2.56.0, sbt 2.1.4 and Scala 3.9.0
on JDK 25. Tests used local paths, file-backed SQLite, real flock, Git
and native OpenCode. A scripted provider chooses the replies. Passing
these cases establishes mechanical behavior under those replies.

| Check | Executions and result |
|---|---|
| `sbt --batch --no-global testFull` | 131 individual successes, 0 failures, 1 canceled external fixture, 0 ignored or pending. 11 completed suites, 0 aborted. ScalaTest took 266 s. sbt took 278 s, reported 8 test tasks with 0 cached, 3 disk hits and 12 onsite tasks overall. |
| Dummy / Managed | 11 shared cases, isolated in-memory observations and store. |
| Prod / Managed | Same 11 cases with disposable Git, SQLite and real lock resources. These 22 executions are included above. |
| Prod / Provided | A Python process held the independently prepared fixture's lock. The forked Scala runner passed the 23 contract cases with 0 canceled, preserving contents and ownership. On release the same runner had 22 passes, exactly 1 expected failure of the borrowed-lock assertion and 0 canceled. No ordinary operator resources were borrowed. |
| Native Image | `sbt --batch --no-global GraalVMNativeImage/packageBin` succeeded. GraalVM CE 25.6.5.1-dev+2.1, 31.1 s generation, 2.84 GiB builder peak, 39.94 MiB arm64 Mach-O executable. sbt took 35 s and reported 12 disk hits. Seven image warnings concern deprecated or experimental build options and metadata. |
| Native controls | 16 outer cases passed in 856.804 s, including the two Provided trials. A second run passed 3 in 129.265 s, comprising 2 new signal cases and the strengthened interrupted-receipt case. 18 distinct cases in total. |
| Cross-revision controls | All 5 cases passed in 268.993 s on the final image. |
| Public CLI | 2 IMPLEMENT and 6 delivery cases passed in 1070.697 s total. They cover subdirectory discovery, refusal, conflicting single delivery, lost acknowledgement, focused review, correction, missing questions, unchanged-tree progress, three- and five-commit updates and maintenance. |
| Final image smoke | 4 repeated cases passed in 53.010 s. Draft, interrupted single edit, external lock with negative trial and generated-only read. These repeat cases above. |
| JVM public CLI checks | The three-commit repair scenario passed in 121.965 s including status and resume. The additional historical source-spelling scenario passed in 89.884 s. |

The initial campaign executable at `target/native/forksync-scala` had SHA-256
`b7f71d63c9e759feb13e7787c2be0ee29204801c4ba72dbb8d95d750119651eb`.
The native control and CLI suites ran across the last two builds. The
last production edit preserved earlier spelling for discovery hashes.
The full JVM gate, cross-version read, public smoke and signal checks
exercise the resulting code. All model responses came from disposable
loopback services.

The shared contracts exercise the production submission, charge and
conditional-update gates, progress, evidence precedence, stale acceptance,
reopening and status. They construct intermediate states directly for some
checks. They cannot establish HTTP delivery, process ancestry, child exit
or SQLite persistence across death by themselves. The 13-boundary recovery
case covered publication, runtime preparation and launch, session creation,
reservation, prompt receipt, checkpoint, shaping, validation preparation
and observation, both sides of CAS and checkout return. It finished with
one archive, three charged reservations, four provider requests, two
checkpoints and the same tip on two further resumes.

The five-commit fixture validated intermediate path placement, author
headers, messages, separate changes in a shared file, an executable bit
and binary contents. The first accepted update took 190.4 s, 9 turns,
2 full runs and 16 requests. The second took 70.4 s, 3 turns, 1 full run
and 5 further requests. A rejected intervening preview changed no ref,
request count or archive. Both used the same clone. The three-commit
repair on the packaged CLI took 92.85 s and 378,896,384 bytes peak RSS,
with status and resume at 0.82 and 0.88 s. Its last state file was
15,259 bytes and SQLite was 704,512 bytes. The JVM version took 113.37 s
and 552,812,544 bytes peak RSS with 3.50 and 3.92 s for status and
resume. These were separate runs under variable load.

The negative controls deliberately failed prior behavior for final-inventory
retention, empty evidence fields, explicit selection mismatch and historical
source path spelling. The Provided negative trial is expected to fail. These
are separate from the final suite totals. Initial sbt client disconnects
during a test and an image build were rerun. A fixture PATH initially chose
the wrong Java for the JVM wrapper. Rerunning with an absolute GraalVM Java
path passed without changing application timeouts.

## Recovery and residual risks

For a stop or unexpected exit, first run `status --json`. Preserve the
run ID, journal and sidecars, diagnostic directory, native profile,
retained refs and uncommitted changes. A public status or suggestions in a
diagnostic cannot approve an operation. `resume` can spend within the saved
authority. Do not start a parallel repair, edit the journal, reissue an
uncertain request, kill a server by PID alone or force the destination.

| Observation | Operator response |
|---|---|
| Busy, stopping, unsent or possible dispatch | Keep exclusive ownership. Use the same ID to reconcile an authenticated generation. Unsent work may still spend if admission and time remain. A possible dispatch is observation-only for that message. |
| Possible validation launch without a wait | Preserve the validation streams and investigate writers. Neither an archive nor an empty process list recovers the lost exit. This run cannot repeat the launch. |
| Procedure refused before launch | A finished failure with zero executions retains the input or package error. Preserve the checkpoint. A changed grant needs a fresh plan. |
| Procedure pending without a pinned revision | No relaunch. Check the original workspace, streams, group and lock. An empty execution list alone cannot establish that nothing ran. |
| Observed validation | A matching durable wait can be linked after verification. Missing cleanup, damaged evidence or an incomplete run blocks further engineering. |
| Budget, unresolved veto or incompatible authority | Preserve the checkpoint. Resolve the cause before a new plan. No setting expands an existing approval. Historical holds require the original build. |
| Accepted, return pending | Check the actual tip. Reconcile checkout return in this batch. No second update is needed to acknowledge the intended tip. |
| Accepted, returned | Verify the destination, exact reviewed chain and green receipt with the coordinator. Keep the durable state for the next update. |

**Independent self-review.** The most consequential remaining incorrect
external action would be running a trusted invocation whose evolving
implementation silently selects fewer checks, followed by approval of an
inadequately tested candidate. ForkSync can prove which invocation ran and
check a supplied inventory. It cannot infer intended coverage when both the
recipe and an approving reviewer omit it. Review the guide, changed recipe,
intermediate diffs and actual child selection independently. Grant only
commands and failure text that are safe even with editable sources. Native
permissions, an empty process group and a protected script copy do not
provide OS isolation or establish truthfulness of the script.

Other residual risks include concurrent writers between observations,
unobserved detached processes, failures between an external effect and its
durable observation, and clock changes between saved samples. Git's CAS
protects the destination value. A non-cooperating process can change other
state after observation. Keep the working copy and profile dedicated.
The clock tests cover detected rollback and overflow, without a physical
reboot or arbitrary clock manipulation. Abrupt termination was sampled at
meaningful boundaries, without exhaustive power-loss or storage fault
injection. Sensitive logs, binary behavior and coverage gaps may require
human assessment. Unresolvable ownership, lost validation exit or exhausted
authority can strand a batch indefinitely. No model quality, live provider
availability, price, real repository compatibility or migration result is
inferred from these controls.

## Scale and storage

[Reproduction](../specs/001-directed-maintenance/testing.md#disposable-scale-measurement)
uses a clean disposable history with 6,000 initial Python files,
5,000 incoming commits changing 800 additional paths, a moved owner, a
removed file, five fork responsibilities touching 600 sources, a 2 MB
text file and a seeded 3 MiB binary. Git automatic GC was disabled for the
fixture. The real validation command imported the renamed implementation
and asserted the fork result. Each build delivered five commits with one
full invocation and three provider requests. Status and both completed
resumes incurred no further requests. Each newly generated fixture was
about 13.16 MB before delivery.

A PATH shim counted Git invocations and calls to `status --porcelain`
and `ls-files -v`. Those are indicators of repeated scans. Actual files
examined depend on Git and its index. Directory sizes are sums of logical
file lengths after delivery, including the shim log and disposable profile
in the fixture total. They are neither peak disk use nor allocated blocks.
RSS is the CLI peak from macOS `time -l`. Model-visible bytes measure
available protected files, independent of how much a model reads.
Cumulative elapsed times come from stderr milestones with automatic
approval. The validation interval includes controller capture and linking.
The paired runs used the reviewed build first, then the rebuilt image, with
no other qualification jobs running.

| Measure | Reviewed 2ebc9f5 | Result |
|---|---:|---:|
| Approval prompt | 2.30 s | 2.44 s |
| Draft notice / activation notice | 6.52 / 8.46 s | 6.58 / 7.99 s |
| First engineering inputs / dispatch | 11.85 / 24.23 s | 10.80 / 21.23 s |
| Shaped / readiness dispatch | 37.98 / 52.79 s | 32.41 / 44.97 s |
| Validation start to linked receipt | 3.00 s | 2.40 s |
| Final dispatch / accepted and returned | 81.52 / 95.06 s | 68.51 / 79.15 s |
| User / system CPU | 49.34 / 16.51 s | 41.50 / 13.94 s |
| Git calls / status / index inventory | 1,670 / 45 / 51 | 1,267 / 44 / 50 |
| Status wall time / Git calls | 1.81 s / 48 | 1.44 s / 39 |
| Resume twice / Git calls each | 1.43, 1.43 s / 42 | 1.42, 1.40 s / 39 |
| Peak CLI RSS, bytes | 420,528,128 | 424,460,288 |
| Entire fixture / journal, bytes | 123,391,633 / 108,808,270 | 87,266,099 / 72,833,414 |
| SQLite after delivery, bytes | 434,176 | 442,368 |
| All three protected input sets, bytes | 57,560,040 | 21,574,451 |
| Final patch / line index, bytes | 19,007,621 / 158,000 | 7,012,423 / 157,982 |
| Batch state, bytes per turn | 6,907, 10,986, 15,602 | 6,929, 11,008, 15,624 |
| History, bytes per turn | 54, 467, 839 | 54, 486, 877 |

One opt-in workload case passed per build. The paired observation showed
24% fewer Git calls, 33% less journal storage and 17% lower elapsed delivery
time. Approval latency, peak RSS and SQLite size increased slightly.
An earlier run amid concurrent tests took 152.43 s for the revised
controller. Treat wall times as measurements on this host. Ordering, OS
caches and other activity affect them.

Git command reductions came primarily from reading the tracked branch
tips and retained refs together. A missing branch still needs a direct
check for dangling symbolic refs. Most repeated working-tree checks remain.
They bracket external writers, adoption, validation and the final update.
The per-turn input assembly now builds its index and digest once. The
large binary is represented by full object IDs for new deliveries. Both
runs preserved the same binary blob. The fixtures verified that its ID
appeared in all three patches. The old base85 payload accounts for most
of the space difference. A role needing the actual binary semantics must
seek project-owned verification or report the gap.

Readiness and final review retained identical patch hashes in each run.
The two copies remain independently verifiable. History, stored dispatches
and earlier failure records can still grow with turn count. Repeated
replay still verifies the archives, including on status and completed
resume. Code inspection shows a full check at admission to final review,
promotion intent, the pre-CAS gate and acknowledgement in the simple
successful path. Applicable lane lookups can add further reads. This is
a control-flow observation, without separate filesystem tracing. Within
one replay, transcript IDs are reused for the cursor check. There is no
cross-gate cache of mutable filesystem evidence. Retention has no automatic
garbage collection. Large text changes, tool replies, archives and long
series can still hit capture, time or disk limits.

## Recommendation

For the original five-commit OpenCode update see the
[28 December decision](#preparing-the-original-five-commits-28-december).
The following recommendation describes the **25 December campaign**.

**GO for a separately supervised local evaluation** if the operator
verifies the project interface, trusted profile, public output and
spending bounds above. Keep the independent coordinator responsible for
assessing behavior and the actual resulting history. Stop if evidence
is unavailable, a trusted command is unsafe, a writer cannot be reconciled
or the recipe cannot establish complete execution. This qualification
provides no approval for a particular migration or publication.

The initial campaign changed 35 files and added three. Production
Scala changed by +435 / −222 lines (7,294 to 7,507, net +213). Scala
tests changed by +148 / −14 (2,748 to 2,882, net +134). The Scala-related
Python fixtures changed by +435 / −2 (1,285 to 1,718, net +433) including
the new cross-version and scale modules. Total net test code is +567
lines. These are physical line counts, including comments and whitespace,
excluding documentation and build products. The other new file is this
handoff. No change was staged, committed or pushed.
