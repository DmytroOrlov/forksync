---
name: forksync-rebase
description: Port fork behavior to a new upstream and check what users can still do.
metadata:
  opencode/autoinvoke: false
---

Read any private notes in `.forksync/PROJECT.md`. For each user action, trace every live entry point on the target through the actual effect to what the user sees. Include replacements, parallel implementations and unchanged callers. Keep what upstream already provides. Move missing behavior and tests to their new owners. Regenerate derived files.

Find a failure the old checks could miss. Exercise cancellation, removal and late results with competing work still active. Identify the intended operation by content. Use negative controls, fresh processes and relevant build modes. Compare failures under equal conditions and keep the evidence.

When splitting the tested change, compare each diff with its original responsibility. Keep an empty commit for work already upstream. Require intermediate builds only by project policy.
