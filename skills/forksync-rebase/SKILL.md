---
name: forksync-rebase
description: Port fork behavior to a new upstream and check what users can still do.
metadata:
  opencode/autoinvoke: false
---

Start with the fork's code map, user scenarios, known failures and checks. Read original guides from the `fork` branch.

Compare the map with the target. A clean merge can miss a new caller. Reuse what works. Trace the user action where upstream changed a path or the evidence is incomplete. Check replacement and parallel paths. Move missing behavior and tests to the active code. Skip retired code. Regenerate derived files.

Use existing checks and expected results first. Preserve the original assertions. Add a focused check if a known error can pass. For concurrent work, identify operations by content. Check cancellation and late results where relevant. When shared setup can hide a failure, exercise new callers in a fresh process. Include affected build modes and negative controls.

Ordinary updates use focused checks only. Read the prepared local baseline before diagnosing a red test.

- For a known failure or flake, match the test, failing assertion or setup symptom, and relevant environment. Keep the actual exit. Record an approved skip as NOT_RUN. Reopen only the case whose premises changed.
- For a new or different failure, suspect a fork regression. If needed, run only that test in a separate clean checkout of the exact `onto` commit. Match the selector, fixtures, tools and conditions. Confirm the assertion ran on both sides.
- If the same failure reproduces, keep both exits and record the match for future updates. Continue. Never patch independent upstream defects or expand a skip. If upstream passes or fails differently, investigate and fix confirmed fork regressions. A timeout, missing test or failed setup alone cannot clear a regression.
- When no upstream equivalent exists, use a focused fork control. Report missing evidence. Reserve a full run for a named risk that narrower checks cannot resolve. Never retry for green.

Keep tests with the change they cover. Keep an empty commit for work already upstream. Build intermediate commits only if the project requires it.
