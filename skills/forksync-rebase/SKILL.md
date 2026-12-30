---
name: forksync-rebase
description: Port a fork to a new upstream commit.
metadata:
  opencode/autoinvoke: false
---

Trace each user action through the target code. Check which paths still run and what upstream already provides. Inspect clean additions for obsolete code. Port missing behavior and tests to the active paths. Regenerate derived files. Use negative controls. Compare failures under equal conditions.

Keep an empty commit for work already upstream. Compare tree IDs before and after you rebuild the series.
