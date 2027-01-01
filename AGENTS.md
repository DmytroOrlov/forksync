# ForkSync Goal

The owner selects a prepared fork and an upstream commit. One start should return a local branch for work and the next update, independent checks and a short report the owner can use alone.

Keep the [migration goal](goal.md) and [skill](skills/forksync-rebase/SKILL.md) reusable and in English. For an authorized migration, submit one native OpenCode `/goal`. OpenCode controls its own rounds. The [planned review](README.md#what-the-owner-receives) uses a separate session without a goal. It explains risks to the owner. Review ends with delivery to the owner. Never feed findings back, start repairs or call a coordinator automatically.

The project owns its setup, behavior, checks and exceptions. Keep them out of the launcher and generic instructions. Keep verification results separate from advice and the owner's decision. Follow the [current plan](experiments/opencode.md) for the real trial.

Make long runs visible. Give the owner the private report path at startup. Update the same report at each milestone and during long waits. Show the last observed change, current work and any action needed. A private trial can leave main unchanged. Never push to signal activity.

Develop in this checkout. Unset TELEGRAM and TELEGRAM_CHAT_ID before development commands. Run `sbt test` for the staged Git controls. When preparing a fork, keep test setup, command execution and their self-tests in [one project script](README.md#prepare-the-branch). Use only authorized model sessions. Never publish trial data, credentials or candidate forks. Keep experiment directories outside source repositories. Report unresolved actions and owned leftovers.

Evaluate a change against a failing example and the original outcome. When a new piece of knowledge matters, change the artifact or test that uses it. Keep the [operator path](README.md) current. Use [legacy/](legacy/) for history only.
