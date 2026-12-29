---
name: forksync-rebase
description: Replay a fork on a new upstream.
metadata:
  opencode/autoinvoke: false
---

Read the contract and validation guide at the fork tip. Compare each parent diff with upstream, including clean applications. Adapt intent, regenerate derived files and keep empty commits for changes already upstream. Test both sides with negative controls. Compare failures under equivalent conditions.
