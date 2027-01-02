# ForkSync development

Keep this file limited to standing development practices. Document product requirements, architecture, plans and progress elsewhere. Use `legacy/` for historical reference only.

- Work in the current checkout. Keep temporary test workspaces outside source repositories.
- Unset `TELEGRAM` and `TELEGRAM_CHAT_ID` before running development commands.
- Write reusable agent instructions in English. Keep the README current when user-facing behavior changes.
- Run `sbt test` for code changes. For bug fixes, cover the original failure and verify the affected user workflow.
- Use only authorized model sessions. Never publish credentials, private logs, raw trial data or candidate forks.
- Report what you verified, what remains unresolved and any temporary resources left behind.
