# OpenCode trial on macOS arm64

## Test the update

**I choose my fork and an upstream commit, start once and leave. On return I can decide from one report whether to use the local branch today and for my next update.** I can make this decision alone or share the report with an AI coordinator of my choice.

A useful report can explain a failed migration. Only a verified, reusable branch delivered without help demonstrates an unattended update. Record assistance in migration, checks and review separately.

**Follow a running update.** Start the owner report in the private work directory, outside the candidate. Give its path and a read-only command in the first update. At each phase change, record the time, latest result SHA and tree, last completed check, current work and any pending decision. During a long check, use existing observations to show the latest evidence or state that nothing has changed. Link to the final evidence here. Keep the same path throughout.

The goal can finish while independent checks continue. A previous run produced five local commits while the launcher branch stayed unchanged. Three migration profiles ran on drafts before the independent run on the final SHA. Label each run by role, SHA, tree and outcome. A matching tree alone cannot identify the tested commit.

### One real update

**Next experiment.** Run one migration on the prepared fork. After the run, the model operating the CLI performs the independent review itself. This tests the migration and gives the owner a real report. It does not test automatic review. The [three earlier attempts](mac.md#opencode-fork) used control and recorded `forksync-implement` in their transcripts. None tested the current workflow.

- **Before launch**, resolve the published fork tip, requested target and unique base. Record full IDs, launcher revision, goal and skill hashes, model, limits and available space. Keep an independent copy of the source contract, checks and exceptions for comparison. Use the [operator procedure](../README.md#one-update) with the approved check method.
- **During migration**, use one native `/goal` with only [forksync-rebase](../skills/forksync-rebase/SKILL.md) attached. Verify [isolation](#isolate-the-session) on this run. Let OpenCode use the prepared map, investigate changed or unknown paths and port the whole fork directly to the target. Test the combined tree before rebuilding history. Supply no target map, prior chats, hints or repairs. Never resubmit an uncertain request.
- **After execution**, preserve the original session outcome and any CLI verdict. Check the exact candidate independently. Compare the pre-split tested tree with the delivered tree. Keep the last accepted branch safe. Give the owner the [report](#owner-report) and stop. A finding does not trigger another run.

All three earlier goals paused after successful turns. A pause stops CLI verification before the project script runs. Record the reason and pending work. A stable candidate still merits review. If no candidate exists, show where progress stopped and how to inspect it. The initial `result` at the fork tip is not an update.

## Owner report

Lead with the user actions that work, fail or remain uncertain. Explain whether a problem prevents use or only limits it. Identify the last safe branch. Link to private evidence so the owner can read the summary without opening logs.

| Question | Evidence to include |
|---|---|
| What can I use? | Local path, branch, exact SHA and tree, source and target IDs, readiness for another update. |
| What changed for me? | For each risk, give the action, conditions, expected and observed results, impact, evidence and shortest reproduction. |
| Where did it start? | Distinguish a migration regression, an existing fork defect, an upstream defect and a failed observation. Mark uncertain causes explicitly. |
| What did the run prove? | Separate native goal state, turn outcome, CLI verdict or absence, actual checks and review advice. List gaps, interventions, time and measured usage for each role. |

**Example.** A probe timed out before it sent an interrupt because event storage was off. The owner still needs evidence about cancellation during fallback. Reporting that cancellation failed would invent a defect.

## Focused checks

Follow the [project guide](https://github.com/DmytroOrlov/opencode/blob/dev/docs/fork/README.md) at the selected fork SHA. Use its contract, map, regression cases and validation policy. Use these [earlier findings](mac.md#third-run-and-matched-checks) to interpret evidence. Verify current behavior before calling a past failure a regression.

| User action | What distinguished the earlier failures |
|---|---|
| Connect securely | The process test initialized trust before the PTY tests. A combined pass hid failure in a fresh process. Check admission and refusal before protected work. |
| Choose and stop a fallback | A title request changed request order. Edited SDK checks passed 36/36 while the originals passed 34/36. Identify the foreground by content. Include `embedded-recovery.test.ts` as well as `embedded.test.ts`. For interruption, see [K-REC-01](https://github.com/DmytroOrlov/opencode/blob/dev/docs/fork/keepers.md#k-rec-01--fallback-inside-the-retry-loop). |
| Use Web after an update | The development build missed a broken split build. The idle input was a textbox until the list opened. A leading quote from OCR did not establish a display defect. Check the served app and reconnect. |
| Read generation speed | 120 final tokens in two active seconds mean 60 tok/s even when text length doubles. After a 15 s gap, five late events on the same stream must not restore a stale rate. |
| Approve directory access | Preserve the Windows checks for the permission revert. A skipped case supplies no passing evidence. |

Check the [five responsibilities](https://github.com/DmytroOrlov/opencode/blob/dev/docs/fork/contract.md#5-delivery-history) in each parent diff. A matching tree once hid feature fixtures in the first commit. Keep fixtures and tests with each feature. Use `script/n.py` for all local tests, setup and self-tests. Verify `UPSTREAM_BASE` against the chosen target. Intermediate commits need not build.

Use [the project budget](https://github.com/DmytroOrlov/opencode/blob/dev/docs/fork/validation.md#qualification-points). After independent readiness review, run `python3 script/n.py --full` once on the exact clean candidate. Do not repeat a run the judge already performed. Audit the receipt and original coverage. Apply the [Mac failure policy](https://github.com/DmytroOrlov/opencode/blob/dev/docs/fork/validation.md#exclusions-and-reference-failures). Compare only a disputed check on clean upstream under the same conditions. Preserve actual failures and skips. Never patch independent upstream defects or broaden exclusions.

**Current limit.** The full profile prints a ZIP path. The [CLI check interface](../README.md#project-judge-contract) requires a trusted shell script and JSON. Neither fixture checks OpenCode. If there is no compatible script, use the authorized submission-only trial. Keep the assessment separate. Never turn a ZIP, a test count or reviewer advice into `VERIFIED`.

## Isolate the session

Confirm the native goal ID, objective, selected model and exact attachment. Check saved and live permissions and recorded calls. Keep automatic skill selection, delegation and other sessions disabled during migration. Registration alone does not show use. The restrictions do not isolate the filesystem or shell. See [status and recovery](../README.md#submit-once-and-observe).

## After this trial

- **Independent review.** Base the review instructions on the real report. In a separately authorized trial, give a fresh OpenCode session the same frozen candidate, original requirements and evidence. Use a separate review skill, no goal and no migration chat. The owner may select a stronger model. Compare which user risks it identifies, misses or invents. Give the reviewer read-only access to the candidate and evidence. It cannot overrule checks, resume migration or start repairs.
- **One owner start.** Let Scala run the authorized migration, project checks and independent review in order. The owner should receive the branch and report without copying evidence between sessions or asking a coordinator to interpret the result. Measure this on a real update.
- **Repeat use.** When the owner selects another update, start from the exact accepted SHA. The previous target must be the new base. Measure another real delivery and review. Preparation alone proves only that the inputs load.

## Historical evidence

The V2 replay hit 20 conflicting paths in one TLS commit and silently added eight files under a deleted package. See the [Python and Scala precedent](https://github.com/DmytroOrlov/forksync/blob/f7194d91ea08d254e0c7fbad86c5dee7e6065be2/experiments/opencode.md?plain=1#L47-L58).

[Mac trials and observer findings](mac.md) · [Offline delivery controls](https://github.com/DmytroOrlov/forksync/blob/f7194d91ea08d254e0c7fbad86c5dee7e6065be2/experiments/opencode.md?plain=1#L29-L45) · [Isolation on Mac without inference](https://github.com/DmytroOrlov/forksync/blob/f7194d91ea08d254e0c7fbad86c5dee7e6065be2/experiments/opencode.md?plain=1#L60-L77) · [Earlier reviews of commit ownership](https://github.com/DmytroOrlov/forksync/blob/f7194d91ea08d254e0c7fbad86c5dee7e6065be2/experiments/opencode.md?plain=1#L94-L99)
