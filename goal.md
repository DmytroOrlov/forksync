Leave a clean local `result` branch on {{TARGET}} for independent review and reuse. Preserve required fork behavior and upstream improvements.

Port the whole change from {{BASE}} to {{FORK}} directly to the target. For a three-way draft use that base, target and fork tip. Never replay commits with rebase or cherry-pick.

Follow the fork tip's contract, validation guide and test policy. Keep the map, tests and commands current. Do not fix independent upstream defects, weaken checks or add exceptions.

Run the project's engineering checks on the combined change. Record the tested tree ID before splitting the change. Rebuild the original series with the same order, responsibilities, raw author lines and full messages. Review each parent diff. Verify the clean tip against the tested tree ID. Leave `result` checked out.

Report input IDs, result SHA, both tree IDs, commands, exits, failures, skips and gaps. If blocked, keep the candidate and explain why.

Use only this session and the attached skill. Do not delegate or call llm(). Keep Code Mode checks in the foreground. Allow time for setup and cleanup. Use documented setup, public dependencies, private caches and temporary workspaces for generation, builds and tests. Keep other writes in this checkout. Move only the local `result` branch. No pushes, deployments, permission changes or secret access.
