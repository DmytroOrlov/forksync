---
name: forksync-rebase
description: Port fork behavior to a new upstream and check what users can still do.
metadata:
  opencode/autoinvoke: false
---

Start with the fork's code map, user scenarios, known failures and checks. Read original guides from the `fork` branch.

Compare the map with the target. A clean merge can miss a new caller. Reuse what works. Trace the user action where upstream changed a path or the evidence is incomplete. Check replacement and parallel paths. Move missing behavior and tests to the active code. Skip retired code. Regenerate derived files.

Use existing checks and expected results first. Preserve the original assertions. Add a focused check if a known error can pass. For concurrent work, identify operations by content. Check cancellation and late results where relevant. Compare failures under equal conditions.

Keep tests with the change they cover. Keep an empty commit for work already upstream. Build intermediate commits only if the project requires it.
