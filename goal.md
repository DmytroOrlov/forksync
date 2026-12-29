Rebase the fork series {{BASE}}..{{FORK}} onto upstream {{TARGET}} in the current checkout. Deliver the result as the checked-out local branch result, clean and ready for the next rebase.

Preserve the behavior of both sides, including fixes upstream, and preserve the ordered responsibility, original author with date and full message of each fork commit. The first new commit must directly follow the target. Use the project's own requirements and tests. Demonstrate the behavior at the changed boundaries, report actual commands, failures, omissions and final Git IDs. A clean merge alone is insufficient.

Work only inside this disposable checkout. Only result may move among existing branches. No push, deployment, external writes, permission changes, secret access or weakening checks. If a material ambiguity or unavailable resource prevents verification, explain what remains unproven and preserve the candidate.
