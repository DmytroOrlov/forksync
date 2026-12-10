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
logs and Playwright reports remain authoritative. Add only a compact
`observations.json` output to the project's own recipe before the first real
run; it enumerates exact observed failures and execution gaps from these
native records. It must not rerun or change tests, introduce exclusions, or
change native exits. The current frozen recipe is not edited during a batch.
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

Gate rule: every failed observation has a unique valid nonblocking disposition
from the exact current final ACCEPT or the gate blocks. No unresolved gaps,
missing mandatory evidence or material open findings; raw nonzero exit remains
nonzero. Exact approved exclusions do not need repeated disposition. Focused
agent checks are retained with their actual source, argv, exit and evidential
scope; they supplement, never replace, the full final controller receipt.

## Qualified inventory consumed by the controller

Store one fenced block tagged `forksync-validation-profile` in the approved
validation-authority document at F0. It contains a JSON object with
`commands` (a map keyed by the exact selected lane IDs), `setup` (the exact
prerequisite command IDs), `exclusions` (the exact approved baseline exclusions),
and `tools` (the exact approved native tool identities). Each command entry
contains `kind` (`bun`, `playwright` or `indivisible`),
`selection_sha256` and `skips`. Compute the selection digest by hashing
each factual structured test identity as canonical JSON, sorting the resulting
hex digests, and hashing that canonical JSON array. Canonical JSON sorts keys,
uses compact separators, and escapes non-ASCII characters. For Bun the
structured identity is `{"file":"…","name":"…"}`. Playwright uses
`{"project":"…","file":"…","title_path":["…"]}`. An indivisible lane uses
`{"command":"…"}`. The inventory is qualified outside the batch and frozen
from F0. A candidate archive cannot supply or rewrite it.

The native command records carry factual `source` (head and tree),
`argv`, `cwd`, `environment`, `kind`, `exit`, `cleanup_errors`,
`log` and its `sha256`. Selected lanes additionally carry
`selection` with `identities`, `missing` and `unexpected`, the
recorded `skips` and `failure_ids`. Bun includes native `counts`;
Playwright includes native `stats` and the raw `report` member and hash.
The controller compares these records with `observations.json`, the raw
members and the independent inventory. These are factual additions to the
project's receipt output. The observed native exits and tests stay as invoked
by the project. Qualification must identify complete F0 and selected endpoint
or ultimate-target reference receipts.
