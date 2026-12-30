---
name: forksync-rebase
description: Replay a fork on a new upstream and check what users can still do.
metadata:
  opencode/autoinvoke: false
---

Before moving result, read the contract and validation guide at the fork tip and any local project notes in the checkout's `.forksync/PROJECT.md`. Keep the notes private.

For each commit, name the user action it protects and a failure the old checks could miss. Follow the action on the target from each live entry point through the actual effect to what the user sees. Include new callers and unchanged files. Check what must stop on failure, cancellation or removal, what survives and what a late result can still change.

Compare both parent diffs even after a clean pick. Adapt the change to upstream, regenerate derived files and keep an empty commit for work already upstream. Test at the commit that introduces the behavior, before a later change or earlier test can mask a defect. Repair it there. Preserve independent work if a check is blocked.

On the clean tip, repeat the affected checks in fresh processes and relevant build modes. Exercise success and failure with competing work still active. Identify the intended operation by its content and observe the actual outcome. Compare failures under equivalent conditions and keep the original evidence.
