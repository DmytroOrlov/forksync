---
name: forksync-rebase
description: Adapt an ordered fork series to a selected upstream while preserving both sides' observable behavior.
metadata:
  opencode/autoinvoke: false
---

Use the pinned trees as evidence. Read the fork's contract and its native validation instructions at the original tip, even if upstream moved those files. For each local change, identify the behavior it owns and how upstream now implements the surrounding behavior. A renamed file or an already present feature is a reason to compare semantics.

Work on result. A useful starting point is a noninteractive git rebase --onto TARGET BASE with --reapply-cherry-picks and --empty=keep. Use the actual IDs from the objective. During rebase, ours is the new base plus prior replays. Preserve upstream changes and translate the intent of the replayed commit into the new interfaces, units or invariants. Inspect apparently clean applications too. Regenerate derived files by the project's procedure. Preserve an empty history slot if upstream already supplies that behavior.

Compare the two series with git range-diff and inspect changed parent diffs. Check the original author line, message and order, including intermediate responsibility. Exercise a case that would expose a lost fork behavior and a case that would expose a reverted upstream change. Prefer native checks and a discriminating negative control. When a check fails, compare under equivalent conditions before attributing it to upstream. Keep assertions intact.

Show the resulting SHA, what each check demonstrated and any remaining uncertainty. Leave the checkout and its input refs usable by the next maintainer.
