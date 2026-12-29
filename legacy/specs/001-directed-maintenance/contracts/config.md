# Contract: Directed Configuration (`directed.json`)

The schema below describes the resolved inputs. The [target command](cli.md#commands) builds them internally. The operator approves the exact plan. An external `directed.json` is needed for the explicit `--config` workflow only. Keep that file outside the maintained checkout. The explicit loader rejects unknown fields and checks the configuration against the frozen authority on resume. Use the supported model amendment for an authorized role change.

## Scala draft authority

New Scala approvals bind `preserve_from_f0` to `docs/fork/contract.md`,
`docs/fork/validation.md`, root `AGENTS.md` and
`.specify/memory/constitution.md`. These paths keep their F0 Git entries,
including an absent root instruction file. A directory collision that
would discard other files stops preparation before activation. Keepers,
seams and the working validation recipe can evolve under the frozen rules.
Earlier approvals without this field retain their original merge behavior.

## Scala one-turn settings

A fresh `--implement` plan freezes the selected absolute executable
(`FORKSYNC_OPENCODE`), version, digest, `FORKSYNC_MODEL=provider/model#variant`,
the existing HOME, XDG data/cache/state roots and OPENCODE_DB with the
first-use defaults below. The private build session disables home memory,
project configuration, shell access and subagents. Validation uses the
tracked default recipe and guide, the external Python interpreter, no
environment overrides and a 7200-second limit. This stage never executes it.

`FORKSYNC_QUIET_SECONDS` (1–120, default 120) covers admission from runtime
readiness through dispatch. `FORKSYNC_TURN_SECONDS` (1–86400, default 3600)
bounds the whole turn from the same origin. The earlier deadline governs
dispatch. Each HTTP request has a 10-second maximum. In a throwaway profile
only, select a scripted provider with `FORKSYNC_MODEL=scripted/script-model#xhigh`
and `FORKSYNC_LOOPBACK=http://127.0.0.1:PORT/v1`. Resume uses saved values.

New `--implement` and delivery approvals freeze `edit_contract` as
`forksync-scala/edit-1` and `observer_sha256` as the packaged private
OpenCode adapter digest. No operator plugin setting is needed. The server
must expose its prepared edit permissions and completed tool results.
An Add over a present file is refused before writing. IMPLEMENT can retry
with Update in the same prompt. Unexplained changes, incomplete write
evidence and unresolved writers block checkpointing. Keep the private
turn directories with the journal. Earlier approvals retain their saved
[edit semantics](../../../docs/scala-edit-boundary-2026-12-27.md#decision-for-new-approvals).

## Scala delivery settings

Interactive delivery and `--deliver` use the native settings above for both roles and separate
sessions. The approval includes both v8 instruction digests, the ordered
permissions, protected files and the actual recipe interpreter and environment.
The first plan defers F0 measurement and records its exit as unknown.
On repeat, verify and reuse the receipt for the exact accepted fork tip.
Neither path requires a full profile on the new upstream before IMPLEMENT.
Run the full profile on the shaped candidate after independent readiness.

Scala requires a complete green receipt and independent final ACCEPT for
ordinary delivery. No environment setting or ordinary resume authorizes
a new nonzero result. The [review requirement](validation-receipt.md#review-of-a-reproduced-failure)
separates a usable local candidate from an accepted update.

`FORKSYNC_MAX_MODEL_TURNS`, `FORKSYNC_MAX_VALIDATION_RUNS` and
`FORKSYNC_ACTIVE_SECONDS` are optional positive integers.
`FORKSYNC_TURN_SECONDS` is optional and has the range 1–86400.
The first delivery defaults to 16 model reservations, two full validation
launches (one for the packaged OpenCode procedure) and 18,000 seconds of active time. Admission defaults to 120 seconds
and a whole turn to 3,600 seconds. Each full invocation has a 7,200-second
timeout. A reservation can involve multiple tool exchanges and provider
calls. There is no monetary cap. New approvals reuse prior explicit limits
unless overridden and supply the defaults for absent caps.
Resume always uses the existing approval. Changing settings cannot raise its
limits, add shell permissions or authorize log disclosure. A recorded hold
with released writers pauses active time. Unknown time after controller loss counts conservatively.
After publishing inputs for a new generation, the controller records
`PreparingRuntime` with `start_possible=false`. A refusal there consumes
no reservation and a recorded stop pauses the budget. Only the live
transition to `Starting` can spawn OpenCode. Preserve uncertainty for an
older `Launch`, an existing generation or a missing startup acknowledgement.
Startup, per-request, admission, reconciliation and shutdown bounds remain
in force. The private generation disables home memory. Other services retain
their own settings. The controller never switches models automatically.

Model reservations are shared. New local deliveries use the
`forksync-scala/reports-5` contract. Both roles receive a
`completion_budget` in the dispatched batch state and a summary in the
prompt. The counts include the requested turn, follow the shortest path
from this checkpoint and assume no new findings. An unchanged candidate
can reuse applicable evidence. Corrections may invalidate it. Every
`continue`, including a procedure request, needs another engineering turn.
Earlier approvals keep their exact input and prompt bytes. Reports 4
introduced the completion budget. Reports 5 also puts the current purpose,
remaining work, open findings and applicable tool identities before long
procedure histories in `batch-state.json`. Prepared projects supply the
literal foreground strings through `approved_commands`. Copy them exactly,
including the environment. The prompt no longer repeats that list.

A new full validation needs an unused model reservation for final ACCEPT.
A complete red result needs an unused validation run before an automatic
repair can start. ForkSync preserves the checkpoint and evidence on hold.
Reconciliation remains possible. An exhausted validation allowance still
permits review of an applicable green receipt within the model and time
limits. ForkSync takes no future reservation in advance.

New local delivery approvals include a private read-only OpenCode tool,
`git_source`, for IMPLEMENT and ACCEPT. Give it the full approved base,
fork, endpoint or selected reference ID and a repository-relative path.
Git reads the blob directly, without checkout filters or replacement
objects. A symlink returns its stored text. The response includes the
blob size, SHA-256, byte offset, data (UTF-8 or base64) and, when needed,
the next byte offset. The local limit is 16 MiB per blob and five seconds
per read. The plan binds the tool digest. Earlier approvals keep their
original tool set. These reads expose historical content to the approved
provider even when it no longer exists in the candidate.

For optional focused evidence, set `FORKSYNC_FOCUSED_COMMANDS` to a JSON
array such as `["grep -x generation shared"]`. The default is an empty
list. On repeat, use `[]` to clear the previous list. Both ordinary roles
receive the exact grants shown in the plan. Clarification receives none.
The history tool and focused grants use direct tools with Code Mode disabled.
Only approve trusted, read-only foreground checks from the checkout root.
The supported forms are literal `grep` and `python3 path/to/check.py` with
single ASCII spaces. Each token matches `[a-zA-Z0-9_./:@+-]+`. A grep grant
needs at least one argument. Python requires a relative path ending in
`.py` immediately after `python3`. That path cannot start with a dash or
end in a file named `n.py`. No token can start with a slash or contain a
path component beginning with a dot or named `node_modules`. Shell syntax
and wildcards are excluded.
The scripts run with the operator's privileges and may change during
engineering. Inspect them before granting access. The controller does
not infer safe commands from model output.

A delivery can also approve individual checks via `FORKSYNC_RECIPE_CHECKS`.
The value is a JSON list of literal working directories and argument arrays.
After checking the project guide and package scripts, select only the
entries needed for the planned run. New prompts ask the shell tool to wait
600,000 ms with background execution off. Choose commands whose execution
and cleanup fit that window. A shell ID indicates a pending job. A model
report cannot establish its exit or extend the original turn deadline.

```json
[
  {"workdir":".","argv":["--quick"]},
  {"workdir":"packages/core","argv":["--quick","bun","run","test","test/example.test.ts"]}
]
```

The example test path is illustrative. Use an existing package and test.
An explicit list replaces the defaults. For the matching packaged guide
and original F0 recipe only, the list can include the
[reviewed OpenCode commands](../../../projects/opencode/foreground.json).
Each entry is eligible only in its stated directory with all arguments in
order. The selected plan still needs approval. Reading a project guide or
changing the working recipe cannot authorize a command.

Use `--native-admission` for the Kit observer. For managed Desktop, first
build the locked native app, then run the service observer. For mounted Web,
build Wasm with `-Dev -NoServe` before invoking the telemetry observer. Check
the actual child outcomes, current build and independent controls. Preserve
the archived checks. When a build will exceed the foreground wait, use the
corresponding scheduled lanes and inspect their real execution at final
review. A lane that lacks a decisive assertion cannot cover the risk.
For this [specific recipe](../../../docs/scala-qualification.md#opencode-delivery-and-recovery-29-december),
account for the checkout's build products before relying on the full
profile. Its separate workspace needs 24 GiB above the 25 GiB reserve
at entry. A launch can consume the approved run even if setup fails.

The generally accepted arguments are a standalone quick preflight or a quick or
extended invocation of `bun run test`, `bun run typecheck`, `cargo test`,
`node --version` or `bun --version`. Only literal relative test paths or
filters are supported. Use the same literal token alphabet as above. Each
relative path or filter must have nonempty components and cannot start
with a dash. The checkout root can be selected as `.`. Package directories
must already exist with no symlink redirection. No additional flags or
shell expansions. The native
shell grant is the literal command at the root. When preparation is approved,
only its verified public executable bindings are filled in after approval.
It uses `/usr/bin/env -i -C` with the selected directory, public environment,
absolute interpreter and frozen F0 recipe. The check sees current working
sources. A shell exit records the wrapper result. Child exit and command-time
source remain unknown. Preflight alone cannot witness a control. Only the
controller invokes the full shaped recipe. A check through a different F0
recipe remains useful for investigation. It cannot witness a control on a
candidate whose recipe has changed. Only unchanged, already shaped sources
qualify for focused citations.

For tools outside the recipe's default locations, `FORKSYNC_TOOL_PATHS`
accepts a JSON object such as `{"NODE_BIN":"/absolute/path/to/node"}`.
Keys must match `[A-Z][A-Z0-9_]*_BIN`. Each value must identify an absolute executable
outside the editable checkout. The resolved paths and SHA-256 digests are
part of approval. These overrides
and recipe checks must be selected afresh for a new batch. Use a simple
absolute PATH without spaces for recipe checks. Never put secrets into
these settings or the command. Approve only trusted local code.

For optional project checks absent from the source revisions, supply public
UTF-8 **text** in `FORKSYNC_PROJECT_CHECKS` at delivery approval. The displayed
length and SHA-256 cover the exact text, including trailing newlines. Both
roles may read `project-checks.md` alongside the frozen inputs and disclose
it to the provider. The journal binds those bytes for the entire batch.
This grants no command, changes no tracked file and cannot replace F0
obligations. Review additions to the candidate recipe and checks in the
ordinary parent diffs and validation evidence. Omit the variable unless
sharing the text is intended.

### Optional generation and candidate preflight

For a new Scala delivery with the [reviewed OpenCode guide](../../../projects/opencode/validation.sha256),
the CLI proposes the guide's literal checks, the [packaged procedure](../../../projects/opencode/procedure.json)
and at most one full validation. Use a fresh clone and simple absolute
paths. The approval includes public downloads and project build hooks.
After activation, ForkSync checks the live F0 recipe, lock, [setup inputs](../../../projects/opencode/prepare-inputs.json)
and procedure pins. It records launch intent before running `script/n.py --prepare`
once at checkpoint zero. The recipe owns installation and reuse. Its public
tool paths and hashes bind the exact foreground permissions before the first
reservation. Keep the private HOME under `XDG_CACHE_HOME/forksync`. An
unknown wait stops the run. Resume cannot repeat that launch.

With a reports-5 procedure, `procedure_tools` gives IMPLEMENT and ACCEPT
the approved Bun and Rustfmt paths and SHA-256 hashes. Setup output,
private logs and other tool hashes stay outside that projection. A
diagnostic preflight is optional. The controller still checks the shaped
commit automatically before readiness. Only a complete validation whose
archive records the matching Rustfmt identity can expose its `path` and
`sha256` under `latest_validation.tools.rustfmt`. This distinction lets the
engineer repair the selector before validation and the reviewer inspect
the actual observation afterward.

For other projects, opt in with `FORKSYNC_PROCEDURE`, a JSON object with
all five fields below. Existing approvals keep their original grants.

| Field | Operator selection |
| --- | --- |
| `workdir` | One checkout-relative Bun package directory |
| `inputs` | SHA-256 map for reviewed entrypoints, including the root and package manifests, generator scripts and any nested dispatcher |
| `outputs` | Exact checkout-relative file names, including generated manifests |
| `signals` | Required literal stage markers in generation output and the first listed validation lane's log |
| `lanes` | Required validation lane IDs, generation first |

The optional `script` names a literal package script (default `generate`).
For another producer, add an `additional` array. Each entry has `workdir`,
`script`, `outputs`, `signals` and `lanes`. The top-level `inputs` map
must pin every package manifest. Include each reviewed script and dispatcher.
Use disjoint exact output paths. The plan shows the complete ordered command
list. No arguments, new commands or wildcard paths come from the agent.
The OpenCode selection pins both producers and requires the starting
fork's full plan in the receipt. The older
[scoped exercise](../../../tests/directed/opencode/qualification.py) uses
only a subset for its deliberately reduced specimen.

Fresh grants reserve these outputs for the controller. After drafting and
before the first reservation, Git checks actual conflicts against F0's
`linguist-generated` attribute. A marked path missing from the inventory
stops with `DIRECTED_GENERATION_REQUIRED`. This check is deliberately
limited to opted-in projects and their declared paths. It cannot infer
an unmarked obligation or prove a script produces the right bytes.

For manual procedures set `BUN_BIN` and `RUSTFMT_BIN` in `FORKSYNC_TOOL_PATHS`. Review the tool
identities, scripts, output list and diagnostics disclosure before approval.
Only approve trusted code. The scripts run under your account. The disposable
copy and private environment do not provide OS containment. The candidate
recipe must expose the same rustfmt on its private PATH and record its
resolved path and SHA-256 in `tools.rustfmt` in the native receipt.

IMPLEMENT can add `"operation":"generate"` or `"operation":"preflight"` to
a `continue` result. Neither changes role permissions. The controller first
verifies native attribution, release and the edit checkpoint. It journals
each possible launch before executing on a separate committed copy.
Generation uses `bun install --frozen-lockfile --ignore-scripts --offline`
from the local Bun cache, then `bun run <script>` in each approved package
with `CI=1`. A changed pinned input or missing approved package script
stops before the install. The finished procedure records its reason in
`issue` with zero executions. The same approval cannot authorize the
changed inputs on resume. An unfinished record without a verified
revision remains uncertain even when it contains no execution receipt.

ForkSync compares the working copy before and after each producer,
including ignored paths.
An unexpected output after a verified exit and release ends the operation
with `DIRECTED_GENERATION_OUTPUT`. Inspect the retained private workspace.
No earlier producer's changes are adopted either. New file names outside
the inventory, including timestamped migrations, require a new decision.
Only the verified combined delta can enter the checkout.
ForkSync stores its Git objects before
applying it and conditionally updates the work and retention refs together.
A lost ref acknowledgement can be reconciled. A lost wait blocks relaunch.

Preflight uses a protected copy of the current commit's `script/n.py --quick`.
It runs zero tests and costs no validation slot. The shaped candidate must
also pass before independent readiness. Frozen F0 checks remain separate.
The next invocation carries `procedure_results` including at most 2048
characters of diagnostic output per operation. The controller checks signals
against each producer's complete verified streams and the full log for its
first declared generated lane. A request, no-op or plan
check alone cannot fund a continuation. A verified edit or genuinely new
eligible observation is required. A hold remains terminal.

### Validation log disclosure

`FORKSYNC_PUBLIC_FAILURE_LOGS` accepts a JSON array such as `["unit"]`.
It defaults to `[]` on every new approval. Select at most four distinct
command IDs matching `[a-zA-Z0-9._-]{1,100}`. For each complete red run
both roles and their provider may receive the final 4096 original bytes of
each named failing log. Malformed UTF-8 is replaced for display. Earlier
failure excerpts remain available on later turns of that batch. The setting
does not expose the wrapper streams, arbitrary ZIP members or command
environment values. Approve only logs that are public even on failure,
including tracebacks. Command arguments, paths, selection metadata, approved
environment settings, project files and focused output must also be public.

### Targeted upstream comparisons

Optionally supply `FORKSYNC_UPSTREAM_CHECKS` at plan time. Approve only
public, trusted direct checks that can run in a clean checkout of E and
whose process and children finish together. Each lane ID must be unique
and explicitly listed in `FORKSYNC_PUBLIC_FAILURE_LOGS`. For example, a
project with a stand-alone check on upstream could use

```json
[{"lane":"unit","workdir":".","argv":["/usr/bin/python3","tests/unit.py"],"seconds":120}]
```

Use a literal absolute executable outside the candidate, literal arguments
and a relative working directory inside E. The controller resolves and
hashes the executable. It uses the approved validation environment, a local
detached checkout of E borrowing Git objects and no fork recipe or model
command. The timeout must be 1–7200 seconds and is capped by remaining
active time. Only failed operations with a grant can run, once each per
batch. The comparison never replaces candidate validation. Both roles
and their provider may see the command and last 4096 bytes of each
comparison stream. Retain the complete streams privately.

A check that needs other tools or setup can use an independently reviewed
external executable that owns that procedure and cleanup. Do not select
an operation that changes upstream files or leaves a service running.
The controller verifies the checkout before and after each wait. If it
cannot establish completion, selection, comparable evidence or required
behavior, promotion remains blocked. Only the exact returned result can
receive separate review permission. These grants are absent by default
and are never inherited from the environment on resume.

## Who supplies each input

A [prepared fork](../spec.md#what-makes-a-fork-prepared) supplies the results
of one-time preparation. Keep the preparation skill out of the input set and
the runtime. Use `script/n.py` for every OpenCode test, including focused checks.

| Source | Inputs for a first OpenCode update |
|---|---|
| Operator and Git | Clean current source branch and F0, verified merge base U0, requested local target object, proposed local destination, approved scope and any mandatory repair. |
| Tracked fork | `docs/fork/{contract,keepers,seams,validation}.md`, `.specify/memory/constitution.md`, root `AGENTS.md` if present and `script/n.py`. |
| Trusted settings | Independent executable, profile, OpenCode config directory and files, role bindings, public validation environment, timeouts and limits. |
| Controller | Packaged instructions, work branch, exact evidence and its identities, validated configuration, immutable copies and journal. |

The target workflow uses this checkout's approved settings or asks the operator to select OpenCode interactively. Approval saves the choices in the local journal. A fresh checkout starts independently. Use a full `--config` for custom inputs. The default validation timeout is 7,200 seconds. Unset optional caps impose no cutoff.

Verify executable identity and version before plan approval. On reuse, check the selected profile and configuration file hashes. Freeze the exact bytes matching the approved digests. Historical source paths are provenance only. Resume checks the batch's frozen authority and still requires its live runtime dependencies.

**First-use defaults.** An interactive operator may select OpenCode directly. The [proposal](../quickstart.md#first-use-without-a-settings-file) uses absolute existing HOME and XDG profile locations with the standard data, cache and state defaults. The database is `OPENCODE_DB` when set, otherwise `opencode/opencode.db` under the data root. The native instance uses its private configuration directory. Additional runtime files default to none. The proposed model is editable and defaults to `openai/gpt-6.2-sol-fast#low` for separate build and plan sessions. Propose the external executable from PATH when available or accept an explicit path. Capture its observed digest and version upon selection, and retain all existing drift checks. Internal record, validation and promotion contracts remain intact.

For repeat use in the same repository, select the actual accepted delivery, including its effective authorized model replacements. Reconcile retained role bindings against the original and effective accepted bindings. Refresh after approval. Refuse unrelated drift. Ordinary OpenCode activity can continue in other projects under the [owned runtime boundary](../spec.md#operator-outcome-and-first-use-boundary-2026-12-14).

## Schema

Optional top-level `reference_series` is a nonempty JSON array of distinct full local single-parent commit IDs in delivery order. Their objects bind responsibilities, author headers and full messages. They may come from an earlier equivalent history. The approved U0/F0 still defines the migration delta. Omit the field for one net commit. Resume requires the original selection. See [target admission](cli.md#target-admission).

This example is a template for `init --config`. Replace placeholders,
absolute paths, hashes and model bindings with verified values. The
`qualification` block repeats the exact previous pair and chosen endpoint.
Its reference IDs must match the supplied archives. For E different from T,
use `endpoint_applicable_reference_ids` only for target receipts that the
operator has established also apply at E.

Omit `instructions` to use the packaged [IMPLEMENT v8](../../../src/forksync/directed/instructions/implement-v8.md)
and [ACCEPT v8](../../../src/forksync/directed/instructions/accept-v8.md)
on new batches. The explicit digests below pin those bodies. The
[controller's result schema](operation-results.md) has its own version.
Omitting a pin during resume retains the original choice.

```json
{
  "schema_version": 1,
  "project_id": "opencode",
  "checkout": "/absolute/path/to/maintenance-checkout",
  "accepted_upstream": "<U0 oid, optional after first accepted batch>",
  "accepted_fork": "<F0 oid, optional after first accepted batch>",
  "endpoint": "<E oid, strict descendant of U0>",
  "ultimate_target": "<T oid, optional; defaults to endpoint>",
  "destination_branch": "forksync/maintenance",
  "work_branch": null,
  "knowledge": {
    "contract": "docs/fork/contract.md",
    "keepers": "docs/fork/keepers.md",
    "seams": "docs/fork/seams.md"
  },
  "validation": {
    "authority": "docs/fork/validation.md",
    "recipe": "script/n.py",
    "environment": {"BASH_BIN": "/abs/bash"},
    "timeout_seconds": 7200,
    "policy": {
      "allow_inherited_preexisting": false,
      "reference_receipts": [
        {"id": "f0-full", "path": "/abs/f0-archive.zip", "sha256": "<hex>", "candidate_commit": "<F0>", "candidate_tree": "<F0 tree>"}
      ],
      "qualification": {"accepted_upstream": "<U0>", "accepted_fork": "<F0>", "endpoint": "<E>", "reference_receipt_ids": ["f0-full"], "approved_scope": "<operator-approved actual scope and any remaining permitted evidence limits>"}
    }
  },
  "runtime": {
    "executable": {"path": "/abs/opencode", "sha256": "<hex>", "version": "<ver>"},
    "profile": {"home": "/abs/home", "xdg_data_home": "/abs/home/.local/share", "xdg_cache_home": "/abs/home/.cache", "xdg_state_home": "/abs/home/.local/state", "database": "/abs/home/.local/share/opencode/opencode.db"},
    "config_dir": "/abs/opencode-config",
    "config_files": ["opencode.json"],
    "shell_action": "shell",
    "implement": {"agent": "build", "provider_id": "opencode-go", "model_id": "muse-ember-1.1", "variant": "max"},
    "accept": {"agent": "plan", "provider_id": "opencode-go", "model_id": "muse-ember-1.1", "variant": "max"},
    "limits": {"startup_seconds": 20, "request_seconds": 30, "wait_seconds": null, "shutdown_seconds": 10, "quiescence_seconds": 120, "max_prompt_bytes": 131072, "max_response_bytes": 2097152, "max_message_pages": 50, "max_message_entries": 10000, "log_tail_bytes": 65536}
  },
  "instructions": {
    "implement": {"path": "<packaged default>", "sha256": "5d1d64f07c8e726ec9a24301d3b17dada7b2bb33a4f1fe90c1e17da38fa2da18"},
    "accept": {"path": "<packaged default>", "sha256": "cda5fa9a40ae258550082beac0222f728663d034ecc71123bfbc9e51fc28603e"}
  },
  "skip_implement": false,
  "limits": {"max_model_turns": null, "max_validation_runs": null, "max_active_seconds": null}
}
```

## Validation rules (init, fail-closed HOLD/SecurityViolation)
- OIDs are exact 40/64-hex; `verify_endpoint_interval` ancestry must hold;
  U0 ancestor-of F0 and U0 != F0 (`verify_admission` re-checks every operation).
- Checkout is an ordinary checkout (`inspect_repository_layout`); config
  checkout, lock layout, and repository checkout must agree.
- The operator reserves the checkout for the controller and its admitted
  writer for as long as an unresolved operation may write, including during
  HOLD. This premise provides neither OS containment nor detection of
  indistinguishable unauthorized concurrent writes.
- Knowledge and validation-authority paths are repo-relative, tracked at F0,
  regular UTF-8 files; snapshots taken from F0 blobs, hashed, frozen. Include
  applicable Constitution and repository instructions as accepted authority;
  preserve the actual governing candidate instructions separately. The
  Constitution is mandatory. A root `AGENTS.md` present at F0 is frozen and
  protected exactly; a root `AGENTS.md` intentionally absent at F0 stays
  absent — no placeholder authority document is manufactured, and a candidate
  addition is an unauthorized protected-path change. Missing or ambiguous
  required authority = HOLD. The maintained checkout and destination
  must initially identify F0; after acceptance use the recorded accepted pair
  (explicit values must agree), not the historical original branch.
- Freeze the regular tracked F0 recipe at the authorized path via `prepare_validation`; environment restrictions remain (no PATH/HOME/PYTHON*/GIT_* override). IMPLEMENT may adapt recipe source under frozen validation authority. At shape prepare and protect candidate metadata `{baseline, recipe, blob, sha256, argv, command}` at the same path. Preserve original metadata and each invocation separately. `verify_validation` checks bytes, not semantic sufficiency. No fallback from invalid explicit path; no mutation of controller copies or silent weakening.
- Provider authentication belongs to OpenCode. `runtime.profile` selects the already authorized native profile using absolute canonical `home`, `xdg_data_home`, `xdg_cache_home`, `xdg_state_home` and `database`. These are public path identities, not credential data; XDG roots are the parents of the native application directories. Obtain the actual paths with the selected executable's `debug paths` (no server needed). Require existing database and directories outside the maintained checkout; reject changed/resolved path identities and `:memory:`. Do not create a missing database/profile or inspect credential contents. Freeze the exact paths and retain them on restart. Use private per-instance config/TMPDIR and generated HTTP password, not the managed service registration/password. OpenCode may update its own profile; do not hash/copy its database. Reserve only the maintained checkout for the admitted writer. The owned server must hold the selected database. Other holders may continue ordinary work. Verify the owned session, jobs, process family and helper before dependent writes. No managed service or authorization transfer is a prerequisite.

- [Decision closure](../data-model.md#closing-the-private-generation) requires
  read-only access to the selected OpenCode v2 event and session metadata
  for owned session IDs. Hold on unsupported storage, missing cursors or
  database replacement. Never write the native database or inspect unrelated
  session content.
- Executable path absolute + outside checkout; `verify_executable` must
  match sha256/version (also re-verified per runtime start).
- Role bindings use the native OpenCode agent IDs `build` and `plan` for the
  roles shown. Both roles may use the same model. Actual native model and
  session operations check the configured bindings. Session creation, recovery
  and dispatch require exact ordered permission readback. Probe PASS is never
  required for dispatch or promotion.
- The selected exact instruction pair uses
  `node_modules/.forksync-inputs/batch-state.json`. Use that single locator
  for this pair; verify its parent is ignored, has no tracked/unknown content
  collision and resolves within the checkout without symlink traversal. A
  different project locator requires an approved matching instruction version,
  not a contradictory second locator in a footer. Do not require this layout
  for every project.
- New admissions default to IMPLEMENT v8 and ACCEPT v8 above. Explicit
  pins and retained authorities can select earlier packaged bodies. The
  [runtime citation rules](operation-results.md#runtime-citations-with-accept-v8)
  follow the frozen ACCEPT version. IMPLEMENT v7
  (`fd7d07324af5dc922ac5295bfab0e8327075206fae5bb1741e93927b8433034f`)
  and ACCEPT v7
  (`65eaf848f68913899b2e4d57ec626e1a862b82430b3e8f29d4c982d787191610`)
  retain the earlier line-only contract. IMPLEMENT v6
  (`9a80fe3fe2ff892fb6962839c4945ff3cabdb5c4bfca499664eb85fa70640df3`)
  and ACCEPT v6
  (`651b0dbc827d9f6ce9213872b57c19ec316bd51270e24eb9ac1dc728be746de3`)
  remain available, as do IMPLEMENT v5
  (`87119efcb8dce954dce7f902b6c15cba18d3fe1678ed7772fd3d4924a97978dd`),
  ACCEPT v5 (`f3ac24039162d1c18246262a3787857dc883db42cc1721dc3c1064d180632f60`)
  and IMPLEMENT v3
  (`382b5714b40a3727ccd00c1979c9e07c2da607613f4667a741f5bef943a240de`)
  or earlier ACCEPT versions, including v2
  (`1a4d24d011b061a46f32d4cf5c2d4533a7f410adf42525fab6c38d0b9cdaf857`)
  and Alternative ACCEPT
  (`e4fb4fbb15a1279e186d8377d3e354efe50c8a0646cf8aa4d64a797779de4e73`).
  On resume an omitted version resolves from that batch's original config.
  Preserve the exact frozen bodies, authority and pending dispatch bytes.
- Instruction paths default to packaged copies (`directed/instructions/`);
  any override must be a regular file outside the product tree whose sha256
  equals the configured value.
- New approvals freeze `report_clarification="fields/1"` in controller
  authority. The historical boolean `true` requires a full replacement
  report. Absence of the marker retains the original recovery path.
  There is no operator setting, extra model or separate resource budget.
  Each clarification uses the selected IMPLEMENT binding under a
  single deny-all session rule. See [report clarification](operation-results.md#automatic-report-clarification).
- Optional explicit resource limits are positive when set; absent/null means measurement only (FR-016). Existing explicit numeric caps retain their meaning. `runtime.limits.wait_seconds` is an optional whole-turn cap, distinct from request and reconciliation bounds. The original prompt deadline (also limited by any remaining active-time cap) governs ordinary waiting for positively observed jobs/processes after terminal idle. A null deadline permits continued observation; `quiescence_seconds` bounds each fresh reconciliation, not the total lifetime of observed work. Startup, bounded recovery, stop/release and unknown evidence retain their bounded gates. No silent mutation of retained frozen config.
- The required project-specific inputs are the governing knowledge/validation
  paths, one approved tracked recipe and sufficient applicable native evidence
  for the selected scope. Explicit configuration retains the complete exact F0
  receipt requirement. Only the normal first `run --target` plan may approve initial
  F0 deferral when no exact receipt is available; frozen internal
  `qualification.f0_measurement="deferred"` is not an explicit-config input.
  The ordinary target path records unknown status and requires complete green final validation.
  It neither authorizes inherited red nor bypasses pre-batch recovery. Explicit bounded repair-and-maintenance
  admission may name a measured F0 defect as mandatory work before final ACCEPT, not
  as an allowed failure. E/T receipts are required when the selected authority or a
  material claim requires them, not by the inherited-red flag alone. Missing material
  evidence prevents acceptance. The [separate review authorization](cli.md#engineering-evidence-and-progress)
  for an exact held red receipt leaves this frozen configuration intact. Existing configuration names and identity records may
  be reused; environment and timeout overrides are optional. Use the existing
  native evidence location convention (OpenCode prints its archive path).
  `allow_inherited_preexisting` defaults to false; enabling it requires frozen
  guidance and applicable executed reference evidence.
- Retain original reference files with verified digests, exact source identities
  and operator-approved applicability to the actual pair/E. Existing explicit
  reference identities/qualification may be retained; do not add a duplicated
  inventory or require users to hand-transcribe facts already verified from raw
  evidence. A target reference is future context unless independently qualified
  for E. Obtain only missing material evidence, not mandatory new full runs.
  Scope and evidence are authority, not waivers. Freeze the resolved invocation,
  documents and raw references. Do not derive a profile from private recipe
  declarations, configure an AST/parser language, parse framework reports or
  require a new project output protocol. The existing approved recipe owns its
  native entrypoints and exclusions.
- Reuse native mechanical limits, not its mandatory 1800-second whole-turn default. In measurement-only mode use bounded observations without arbitrary whole-turn expiry. Explicit deadlines remain cumulative, not renewed by polling chunks.
- `skip_implement` applies only to an explicitly requested initially clean
  draft. It skips neither independent readiness review nor final review.
  FINDINGS still dispatches IMPLEMENT.
- The controller freezes `review_before_validation` for all new batches.
  Previously admitted batches keep their earlier order on resume. This is
  internal state. The operator supplies no additional setting.
- Copy the approved packaged instruction resources into frozen inputs; include
  them in the installed package (`pyproject.toml` package data). The experimental
  files in docs retain exact historical provenance, not a second runtime owner.
