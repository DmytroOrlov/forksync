# Contract: Native Validation Execution and Independent Assessment

## Invocation and evidence (FR-010)

The maintained project owns its validation procedure, native entrypoints,
exclusions and evidence. The controller resolves and freezes the approved
tracked recipe and invocation through `prepare_validation`/`verify_validation`.
Protect invocation metadata independently. Verify clean exact shaped candidate,
branch, commit/tree and protected state before and after execution. Invoke the
approved full entrypoint directly with argv, cwd and approved public environment.
Retain actual child exit, full stdout/stderr, raw native archive and their
identities. OpenCode already prints the archive path. Use that convention for
this integration; do not require an additional project protocol.

Use existing native operational records to bind completion and cleanup to the
actual invocation. For OpenCode this is a narrow read of existing `receipt.json`
and `commands.json`, not a test-report reader. Check exact source/recipe and
observed exit, explicit final completion status, a present empty pending list,
nonempty genuine completed command records, intact evidence and applicable
child/stability-server cleanup. Successful outer-process exit or group exit
alone does not establish reconciliation of separate native groups. The approved
full-mode recipe establishes its own execution scope; ACCEPT assesses its
material adequacy against frozen guidance and reference evidence. Do not infer
scope from AST/private declarations or reconstruct required command/test lists.

Positive writer reconciliation is a separate invariant from successful or
complete test execution. An incomplete receipt, missing command, absent pending
field, empty command list, contradictory state or missing cleanup evidence is
not proof that no native writer launched. Keep the original pending effect and
block replay, restore, further writes and promotion unless the actual relevant
writers are positively reconciled. A conclusively stopped incomplete run may
close the effect but cannot authorize promotion. Preserve lost exits, timeout,
interrupt and failed runs; no retry that replaces the original evidence.

## Acceptance and reference evidence (FR-011–012)

Retain sufficient applicable reference evidence by digest, exact source
identity and approved applicability. Retain the complete exact F0 measurement
and operator-approved admission disposition under the selected authority. A named
F0 repair may be mandatory work before ACCEPT under FR-011, not a waived failure.
Obtain E evidence for claims needing it; no unconditional E/T receipt at init
for either red policy. Do not require fresh full runs or new
serialization when retained evidence suffices. T is context unless qualified
for current E. Reference exclusions are not executed failures. Native logs may
omit passing identities; preserve that limitation rather than manufacture them.
ACCEPT uses raw reports, changed assertions/fixtures/entrypoints and focused
native checks to establish material coverage and explain every observed failure.
A matching name, file or historically red lane is not proof of equivalent
behavior or of a nonblocking inherited failure.

Exit 0 still requires independent final acceptance. Nonzero exit blocks unless
the run is complete, writers are reconciled, frozen policy expressly permits the
observed inherited-failure class, applicable executed reference evidence exists,
and the exact independent final ACCEPT explicitly explains the failures against
that evidence and establishes required behavior. Preserve the real nonzero exit.
An unresolved failure, missing mandatory execution/evidence or lost exit is not
waivable. No automatic blacklist expansion or weakened mandatory behavior.

The controller enforces actual execution, evidence identity, policy, current
finality and reported missing mandatory evidence. ACCEPT owns semantic adequacy.
We deliberately do not have machine proof that ACCEPT enumerated every failed
test or judged it correctly. Retain the explanation and native evidence for
review. No framework parsers, AST analysis, `observations.json`, specialized
finalization attestation, universal per-test inventory or disposition registry.
Optional precomputed summaries may aid the agent but are not promotion authority.
Do not relocate rejected machinery into a plugin/adapter or a second maintained
project registry. Expand only for a demonstrated material product need.
