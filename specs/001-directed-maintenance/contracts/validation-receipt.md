# Contract: Full-Profile Validation Observation and Dispositions

## Controller run (FR-010)
Verify the clean exact shaped candidate (head/tree/branch) before and after
(`GitRepository.observe`). Verify frozen recipe bytes **and independently
protected invocation metadata**. Invoke its no-argument argv directly from
the checkout with its approved public environment, stdin DEVNULL and file-backed
stdout/stderr. Preserve the actual child exit, process/cleanup outcome, argv,
cwd and full streams. Timeout is operator-configured; interruption, lost exit
or unaccounted writer is incomplete, never a test failure eligible for waiver.
Retain the emitted ZIP and raw streams by hash. Exactly one existing archive
path on stdout is required. No shell pipeline, evidence truncation or retry
that replaces the original result.

## Native receipt and complete observation inventory (FR-012)
The approved project recipe owns test execution **and factual observation
extraction**. ForkSync consumes a small receipt interface, not a test DSL or
another runner. For OpenCode the existing `receipt.json`, `commands.json`, raw
logs and Playwright reports remain authoritative. The recipe adds compact
`observations.json` and recipe-owned finalization evidence before qualification.
It derives failures and gaps from the existing native records and preserves
the selected tests, exclusions and native exits. Freeze the qualified recipe
for the batch.
The new output can first be verified offline against retained native archives;
qualify the approved recipe on the actual pair before relying on it. Old
reference archives can be used with a separately frozen, project-extracted
observation inventory bound by hash to the exact original archive. The
existing compact `reference-observations.json` is an example, not a waiver.
No need to rerun historical checks solely to change receipt serialization.

The project-specific recipe supplies one unambiguous `receipt.json`, `commands.json`
and `observations.json`; reject duplicate/unsafe member names and verify
referenced raw record hashes. For OpenCode cross-check:
- exact source head/tree, recipe SHA and controller child exit; require
  `status == NATIVE_PROFILE_RESULTS_COLLECTED`, no `error`, empty `pending`;
- exact unique expected versus executed selected lane IDs from the frozen
  approved profile (not merely a nonempty list); retain command argv/cwd/environment, source, logs, reports,
  selected tests, skips, exclusions and tool identities;
- setup, inventory, build prerequisites and process cleanup must be established.
  A failed setup, `timeout`, execution error, cleanup error (including the
  stability server), missing native report, zero selection, missing/unexpected
  selected cases, unresolved `invalidated_exclusions`, or mismatched counts
  is an execution/coverage gap, not an inherited test failure;
- require complete failure accounting for each failed selected command using
  native outcome counts and records. Keep Bun file + full test name and actual
  failure, Playwright project + repo-relative file + full title path + actual
  result/errors, and whole-command identity only for genuinely indivisible
  checks (not an aggregate test suite). A flaky/unexpected native result is
  still an observation. If exact failures cannot be accounted for, report a
  gap. No lane-level blanket disposition.

`observations.json` is factual, with `expected_commands` (selected lane IDs),
`failures` (one record per actual failed observation), and `gaps` (missing or
unresolved execution/coverage observations). Each failure has a unique
receipt-local `id`, `command_id`, exact `test_identity` (or an indivisible
command identity), native outcome, actual failure detail and a raw evidence
member/locator/digest. Selection/skip/exclusion evidence stays in native
records. Reconcile failure counts and IDs against those records; do not
interpret assertion meaning in Python. A normalized identity is a locator,
not a claim of equivalent behavior. Retain the original archive and inventory.
The first controller fixture emits this same factual interface; absence of
qualified real output is a real-run HOLD, not a development blocker.

Where the runner offers a genuine independent pre-execution listing, retain
it hashed in `observations.json.discovery` and reconcile it exactly with
execution. Where it does not — Bun 1.4.4 has no established independent
listing that does not execute test bodies — the lane instead carries an
explicit `observations.json.native_reports[<lane>] = {basis:
"native-report", member, sha256}` entry bound to its hashed raw native
report, and the executed inventory is derived from that report. This
native-report accounting is **not** proof of an independently enumerated
pre-execution inventory, and no discovery record may be manufactured by
copying execution results into one. Unknown or unapproved filtering of report
cases is a gap; only an exact approved exclusion, with a matching native
filtered count, may be removed from the selected inventory.

For a controller invocation, the recipe emits `receipt.json.native_finalization`
only after all launched native execution processes and their writers are
accounted for and stopped. Include `commands_sha256` for the exact
`commands.json` bytes, `not_launched` with the sorted IDs of any planned
setup commands or lanes positively known never to have launched, and
`stability_server_launched` as a boolean. Keep a cleanup record for each
launched command and, when launched, the stability server. An absent record
alone gives no evidence of non-launch. The controller verifies archive
integrity, command-log hashes, the finalization inventory, the outer
process exit and outer group quiescence before resolving the pending effect.
This cleanup evidence is independent of execution completeness or test
success. An incomplete but stopped run can clear the pending writer effect
and still hold. Historical reference receipts can establish factual coverage
and failures without proving cleanup of a current execution.

A complete red profile has all required observations and no unresolved gaps,
with the real nonzero exit preserved. Incomplete execution, changed or
unaccounted coverage, or inconsistent raw evidence blocks promotion. Approved
unchanged exact exclusions and expected skips are recorded separately; changed
premises reopen their applicability. An exclusion is never evidence of an
executed failure.

## Disposition validity (mechanical half; ACCEPT owns semantics)
A disposition `{receipt_id, observation_id, kind, reference_receipt_id,
reference_observation_id}` must cite one exact candidate failure, not just
its lane. For `inherited_preexisting`, the frozen policy must permit that
class and the referenced frozen receipt must contain an **actual executed**
matching failure observation of that identity (same test, not merely same
command). Bind both observations and their raw evidence, reference candidate,
recipe/runtime and approved scope. ACCEPT assesses whether the failure,
assertions, dependencies and environment are genuinely comparable and whether
required behavior remains established. Matching identity is only mechanical
correlation. An excluded/skipped test cannot serve as a failed reference.
An invalid or changed test requires equivalent approved evidence or repair;
no model may grant itself an exclusion or waive a mandatory requirement.

Coverage differences compare the actual source-specific executed inventories
(and their skipped/todo identities) against F0 and applicable E references.
For lanes with genuine discovery the executed inventory is first reconciled
against that discovery; for native-report lanes the report-derived executed
inventory is the compared set. T contributes only where independently qualified for E.
For each difference, cite the exact `receipt_id`, `coverage_id` and
`command_id`. To establish equivalent coverage, give a `replacement` native
test identity that passed in the named candidate lane and explain equivalence
in `assessment`. For removed upstream-only coverage, `kind` may instead be
`retired` or `nonapplicable`, with an `authority_document`, an exact
`authority_excerpt` and an independent `assessment` explaining its application.
Mandatory fork behavior, newly skipped coverage and gaps in mandatory
execution cannot be retired under this rule.

Gate rule: every failed observation has a unique valid nonblocking disposition
from the exact current final ACCEPT or the gate blocks. No unresolved gaps,
missing mandatory evidence or material open findings; raw nonzero exit remains
nonzero. Exact approved exclusions do not need repeated disposition. Focused
agent checks supplement the full controller receipt. Retain explicit native
command exits from correlated current-turn evidence and describe which
source observations bound the turn. A tool status alone supplies no exit,
and intermediate source may be unknown.

## Qualified inventory consumed by the controller

Store one fenced block tagged `forksync-validation-profile` in the approved
validation-authority document at F0. It contains a JSON object with
`commands` (a map keyed by the exact selected lane IDs), `setup` (the exact
prerequisite command IDs), `exclusions` (the exact approved baseline exclusions),
optional `profile_exclusions`, and `tools` (the exact approved native tool
identities). Each command entry contains `kind` (`bun`, `playwright` or
`indivisible`) and `skips`, plus optional `strict_success` for a mandatory
command obligation whose failure cannot be dispositioned as inherited
preexisting. Where a runner provides an independent listing, retain the
factual selection per source and lane in hashed
`observations.json.discovery` records and reconcile discovery with execution
exactly. Where it does not (Bun 1.4.4, qualified as such), retain instead the
explicit native-report selection basis above; the controller validates the
report-derived inventory, native counts (preserving pass/fail/skip/todo and
filtered-out distinctions), failures, skips and exit against the approved
invocation (for Bun, the native JUnit reporter arguments) and this frozen
profile. For Bun the structured identity is `{"file":"…","name":"…"}` with
the full nested test name. Playwright uses
`{"project":"…","file":"…","title_path":["…"]}` with a repository-relative
file. A genuinely indivisible lane uses its actual `{"command":"…"}` identity.
The inventory is qualified outside the batch and frozen from F0. A candidate
archive cannot supply or rewrite it, and candidate results cannot redefine
required lanes, approved invocation or exclusions.

The native command records carry factual `source` (head and tree),
`argv`, `cwd`, `environment`, `kind`, `exit`, `cleanup_errors`,
`log` and its `sha256`. Selected lanes additionally carry
`selection` with `identities`, `missing` and `unexpected`, the
recorded `skips` and `failure_ids`. Bun includes native `counts` and the raw
JUnit `report` member+hash; Bun failure evidence may reference that verified
report as well as the log. Playwright includes native `stats` and the raw
`report` member and hash. The controller compares these records with
`observations.json`, the raw members and, where present, the independent
discovery inventory. These are factual additions to the project's receipt
output. The observed native exits and tests stay as invoked by the project.
Qualification identifies complete F0 and applicable E reference evidence.
