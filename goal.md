Start from {{TARGET}}. Port the combined change from {{BASE}} to {{FORK}} once. Do not replay commits. Follow the fork tip's contract and validation guide. Test fork and upstream behavior together.

Then split the change into the original series on the target. Keep the tested tree, order, purpose, raw author lines and full messages. Review each diff. Verify the clean tip. Leave result checked out and ready for reuse. Report IDs, commands, failures and gaps. If blocked, keep the candidate.

Work only in this checkout. Move only the local result branch. No pushes, deployments, external writes, permission changes, secret access or weaker checks.
