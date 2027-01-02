Leave a clean local `result` branch on {{TARGET}} for independent review and reuse. Preserve required fork behavior and upstream improvements.

Port the whole change from {{BASE}} to {{FORK}} directly to the target. For a three-way draft use that base, target and fork tip. Never replay commits with rebase or cherry-pick.

Follow the fork tip's contract, validation guide and test policy. Keep the map, tests and commands current. Do not fix independent upstream defects, weaken checks or add exceptions.

Reuse the baseline of local failures and flaky tests established once on clean upstream. Run focused checks for affected behavior on the combined change. The default is zero full runs on the old base, old fork, selected upstream and candidate. Reserve a full run for a specific unresolved risk that narrower checks cannot resolve. Never rerun just to get a pass.

If the test, failure and relevant conditions match the baseline, keep the actual outcome and continue. Reopen only changed cases. Suspect a fork regression for any new failure. When its origin is unclear, run only the disputed test on the clean selected upstream under equivalent conditions. If the same assertion fails the same way, record both failures and exits, classify it as upstream and continue. Otherwise investigate the difference and fix confirmed fork regressions. A shared timeout or exit code alone cannot establish a match. Report any gaps.

Use a separate clean checkout of `onto` for comparisons. Keep the original checks and record reusable findings in the project's failure notes without private logs.

Record the tested tree ID before splitting the change. Rebuild the original series with the same order, responsibilities, raw author lines and full messages. Review each parent diff. Verify the clean tip against the tested tree ID. Leave `result` checked out.

Report input IDs, result SHA, both tree IDs, commands, exits, failures, skips and gaps. If blocked, keep the candidate and explain why.

Use only this session and the attached skill. Do not delegate or call llm(). Keep Code Mode checks in the foreground. Allow time for setup and cleanup. Use documented setup, public dependencies, private caches and temporary workspaces for generation, builds and tests. Keep other writes in this checkout. Move only the local `result` branch. No pushes, deployments, permission changes or secret access.
