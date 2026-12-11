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

## Native receipt and factual extraction (FR-012)
The approved project recipe owns test execution and its existing native
receipt shape. ForkSync consumes sufficient project-native evidence without
requiring the project to implement a ForkSync-specific protocol: no
`observations.json`, discovery inventory, reporter arguments or finalization
attestation are required from the recipe. For OpenCode the existing
`receipt.json`, `commands.json`, native logs and Playwright JSON reports are
authoritative; ForkSync derives failures, counts and available selection
from them and cross-checks against the recipe-derived frozen inventory
(below). Freeze the qualified recipe for the batch.
Retained archives in that original shape are verified offline by the same
extractor; they are correlation inputs for their exact source identity,
never relabelled to another source and never waivers.

The recipe supplies one unambiguous `receipt.json` and `commands.json` plus
native logs/reports; reject duplicate/unsafe member names and verify raw
log hashes. For OpenCode cross-check:
- exact source head/tree, recipe SHA and controller child exit; require
  `status == NATIVE_PROFILE_RESULTS_COLLECTED`, no `error`, empty `pending`
  for a complete run;
- exact unique expected versus executed selected lane IDs derived from the
  frozen recipe declarations (not merely a nonempty list); retain command
  argv/cwd/environment, source, logs, reports, exclusions and tool identities;
- setup, inventory, build prerequisites and process cleanup must be
  established from the recipe's own command records. A failed setup,
  `timeout`, execution error, cleanup error (including the stability
  server), missing native report, zero accounted selection, missing or
  unexpected selected cases, or mismatched counts is an execution gap, not
  an inherited test failure. Active baseline exclusions may legitimately
  differ per source: active + invalidated must partition the recipe policy,
  and a changed blob simply becomes eligible for execution again;
- require exact failure accounting for each failed selected command using
  native outcome counts and records. Keep Bun repository-relative file +
  full test name and actual failure line, Playwright project +
  repository-relative file + full title path + actual result/errors,
  per-rule identities for ast-grep suites (which report individual rule
  names), and whole-command identity only for genuinely indivisible checks.
  A flaky/unexpected native result is still an observation. If a counted
  failure cannot be identified exactly, report a material gap. No
  lane-wide inherited-failure waiver exists.

ForkSync's derived observations are factual: expected lane IDs, one record
per actual failed observation (unique receipt-local `id`, `command_id`,
exact `test_identity`, native outcome, detail, raw member/locator/digest),
available selection/skip identities, native counts, per-lane completeness
and explicit limitations, and gaps. A normalized identity is a locator, not
a claim of equivalent behavior. Retain the original archive.

Project-native evidence determines the attainable factual detail. Bun
``--only-failures`` logs do not list passing (or necessarily skipped)
identities; where a lane's log lists no passing lines for a nonzero pass
count, ForkSync records that limitation and the actual counts instead of
fabricating identities, requiring impossible discovery, or running tests a
second time. Independent ACCEPT examines material test, fixture and
entrypoint changes, missing coverage and decisive witnesses for such lanes;
aggregate green counts alone do not establish semantic preservation, and
unknown mandatory evidence remains blocking.

Cleanup uses the recipe's established synchronous records: a cleanup record
per launched command and, when launched, the stability server. For a
complete run the controller verifies all expected lane/setup records,
successful cleanup, intact logs, archive integrity, the actual outer exit
and outer group quiescence. No additional JSON attestation is required
merely for serialization. For incomplete or interrupted execution, missing
records are not proof of non-launch: if writer reconciliation is not
positively established from the launched records present, the original
pending effect is retained and replay, restore and promotion block. An
incomplete but stopped run (pending lanes, every launched record clean)
can clear the writer effect and still hold for incompleteness. Historical
reference receipts establish factual coverage and failures without proving
cleanup of a current execution.

A complete red profile has all required lanes accounted for and no
unresolved gaps, with the real nonzero exit preserved. Incomplete
execution, changed or unaccounted coverage, or inconsistent raw evidence
blocks promotion. Approved exact exclusions are recorded separately per
source; changed premises reopen their applicability. An exclusion is never
evidence of an executed failure.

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

Coverage differences compare actual source-specific inventories against F0
and applicable E references. Playwright reports, ast-grep records and Bun
logs that list every result support complete removed/newly-skipped
accounting; Bun lanes whose logs suppress passing identities support only
the narrower fact that a previously failing identity is now skipped, with
the limitation retained for ACCEPT. T contributes only where independently
qualified for E.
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

## Recipe-derived inventory consumed by the controller

No duplicated fenced inventory is required in project documentation.
At freeze, ForkSync parses (never imports or executes) the frozen recipe's
own literal declarations — `PLAN` lanes with id/cwd/kind, `EXCLUSIONS`
profile exclusions, `BASELINE_EXCLUSIONS` — plus the literal setup labels
in its full-mode driver and `<lane>-inventory` setups for Playwright lanes
carrying baseline exclusions. Approved tool identities are taken from the
qualified F0 reference receipt and frozen into batch authority. The derived
inventory is kept in existing frozen batch authority, not another
maintained registry, and frozen from F0. A candidate archive cannot supply
or rewrite it, and candidate results cannot redefine required lanes,
approved invocation or exclusions. The recipe's own entrypoint drift
protection (reviewed manifests/inventory checks in the recipe) is preserved
unchanged.

The native command records carry factual `source` (head and tree),
`argv`, `cwd`, `environment`, `kind`, `exit`, `cleanup_errors`,
`log` and its `sha256`. Bun lanes carry native console `counts`;
Playwright lanes carry native `stats` and their JSON report is a retained
archive member named by the recorded `PLAYWRIGHT_JSON_OUTPUT_FILE`
environment entry. ForkSync extracts from those existing records: Bun
`{"file":"…","name":"…"}` (repository-relative file, full nested name)
from printed result lines, Playwright
`{"project":"…","file":"…","title_path":["…"]}` (repository-relative file)
from the native report — reconciled against the recipe's genuine `--list`
inventory where baseline exclusions apply — per-rule `{"command":"<lane>:<rule>"}`
for ast-grep suites, and whole-command `{"command":"…"}` only for genuinely
indivisible checks. The observed native exits and tests stay as invoked by
the project. Qualification identifies complete F0 and applicable E
reference evidence in the original native shape.
