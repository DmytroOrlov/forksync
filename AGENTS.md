# ForkSync Goal

The owner selects a prepared fork and an upstream commit. One start should return a local branch for work and the next update, independent checks and a short report the owner can use alone.

For an authorized migration, submit one native OpenCode [`/goal`](goal.md) with one explicit [migration skill](skills/forksync-rebase/SKILL.md). OpenCode owns the rounds. Port the complete change to the chosen target. Never replay commits. Keep both instructions reusable and in English. Use the project's map, known failures and checks. Keep setup, behavior, checks and exceptions in the project.

[Independent review](README.md#what-the-owner-receives) requires a fresh root session, its own skill, no goal and no migration chat. Internal help is optional in the design and disabled today. Neither an internal opinion nor a test verdict replaces review. Report risks to the owner. Never send review findings back to the goal, start repairs, promote the branch or call a coordinator automatically.

Make long runs visible. Give the owner one private report path at startup. Update it at milestones and during long waits. Show the last change, current work and any decision needed. Never push to signal activity. Keep the actual outcomes on interruption. Never repeat an uncertain submission.

Follow the [current plan](experiments/opencode.md) and keep the [operator path](README.md) current. Test changes against a known counterexample and the whole user outcome. Preserve the cause and the check where the next agent will use them. Use [legacy/](legacy/) for history only.

Develop in this checkout. Unset TELEGRAM and TELEGRAM_CHAT_ID before development commands. Run `sbt test` for the staged Git controls. Keep test setup, commands and self-tests in [one project script](README.md#prepare-the-branch). Use only authorized model sessions. Keep labs outside source repositories. Never publish raw trial data, credentials, private logs or candidate forks. Report unresolved actions and owned leftovers.
