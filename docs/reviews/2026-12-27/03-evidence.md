# Evidence for an independent review · 27 December 2026

Open after recording the predictions in [the review assignment](02-review.md). The reference implementation is [ForkSync `40c67fd`](https://github.com/DmytroOrlov/forksync/tree/40c67fd926cc19f4ae0588bcf4aa8818cdb0c2ef). The measured trials, source inspections and controlled examples below have different evidentiary value. No action on a previous run is authorized.

## What was measured

| Case | Result and limits | Record |
|---|---|---|
| First use and the ten-commit update | Earlier fixtures supplied some setup. The first operator encountered gaps, including a stop during a background full rerun. The history contains a later acceptance. Count the route to that acceptance. | [First use](../../../design-history/forksync-decision-retrospective-2026-12-11.md#the-coordinator-became-a-first-run-dependency-2026-12-17) · [Trial record](../../../specs/001-directed-maintenance/research.md#accepted-ten-commit-update-2026-12-18) |
| `ac31884` | 6,790 upstream commits. Assisted acceptance with a red full receipt after inherited-failure review. Earlier stops included finding identity and Git observations. The record distinguishes the passing batch from operator work. | [Assisted outcome](../../../specs/001-directed-maintenance/research.md#ac31884-assisted-acceptance-2026-12-20) |
| Python to `9b31adad` | 290 upstream commits, 12 conflict paths, Ember max. The accepted batch took 49m06s without intervention after approval. Two IMPLEMENT turns, three reviews, one green 41-lane profile. Later work included history reconstruction and AI static errors seen on pre-push, also reproduced on the starting fork. The runtime profile had omitted that static check. | [Measurements and follow-up](../../v0.2-experiment/9b31adad-evidence.md#what-actually-happened) · [Whole update](../../../specs/001-directed-maintenance/research.md#independent-review-of-the-accepted-9b31adad-update-2026-12-21) |
| Admission before engineering | Two distinct targets stopped before the first prompt was sent. One recorded peer was an archived memory maintenance session. | [Admission evidence](../../writer-admission-2026-12-22.md) |
| Scala to `7a892a11` | The two selected trials below both ended before shaping and full validation. Separate fixtures reached delivery. | [First stop in this pair](../../scala-edit-boundary-2026-12-27.md#the-observed-scala-stop) · [Later qualification](../../scala-edit-boundary-2026-12-27.md#qualification-and-one-supervised-outcome) |

This is a selected history. The [trial index](../../../specs/001-directed-maintenance/research.md#trial-index) includes other attempts. The [whole-update measures](../../v0.2-design.md#measuring-product-outcomes-on-real-migrations) define the operating ambition. There is no representative sample here from which to estimate a long-run rate.

## Same target, two supervised Scala trials

The maintained repository was [OpenCode](https://github.com/DmytroOrlov/opencode). It was also the engineering runtime. The installed writer was held fixed across these two trials. The checked-out software and the running executable are separate objects.

| Shared input | Identity |
|---|---|
| U0, common base | [`9b31adad77abef9b98e00ac0453dd05cc91c4e41`](https://github.com/DmytroOrlov/opencode/commit/9b31adad77abef9b98e00ac0453dd05cc91c4e41) |
| F0, fork tip | [`4ea53684b85af9b02e7492ddaf79a58c9c859d29`](https://github.com/DmytroOrlov/opencode/commit/4ea53684b85af9b02e7492ddaf79a58c9c859d29) |
| E, chosen endpoint | [`7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0`](https://github.com/DmytroOrlov/opencode/commit/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0) |
| Fork commits in order | `a20c99d65f95ac3fbdece582b452654cec17890b`, `7b81eaa909250b67ed1099283d420ab26b945dde`, `79555354d82218828676bc05f2adf8c344a11dd5`, `e2f624c978d2ac979d50cc790ca3fba5f99a1696`, F0 |
| Upstream span and initial draft | 903 commits, 38 paths with 51 conflict blocks, identical draft tree |
| Installed OpenCode SHA-256 | `bb11a7cce3b6b76b2ecd55ef9cbe4a7301a04cc0b349c9b74161643710415322` |
| Approved work | Same focused grants and Client generation procedure, 16 turn reservations and one full validation available per trial |

| Observation | Earlier | Later |
|---|---:|---:|
| Model | `openai/gpt-6.2-sol-fast#low` | `openai/gpt-6.2-sol-fast#low` |
| Live wall time | 977.525 s | 2,080.587 s |
| Turn reservations used | 7 | 11 |
| Retained engineering checkpoints | 6 | 10 |
| Draft and generated checkpoints | 1 + 1 | 1 + 1 |
| Paths with markers in the last retained tree | 19 | 2 |
| Pending effects at stop | 1 | 0 |
| Full validations / final ACCEPT dispatches | 0 / 0 | 0 / 0 |
| Terminal reason | `DIRECTED_UNKNOWN_WORK` | `DIRECTED_IMPLEMENT_HOLD` |
| Destination | F0 | F0 |

Correction on 28 December. The original approval transcripts and recorded status agree that only the earlier run selected Fast. The earlier table repeated its model ID in the later column.

The earlier checkout had five additional unstaged changed files and 16 paths with markers. The table compares retained trees. Both writers released. The later run had one approval, no manual intervention and no resume. The controller, instructions and Fast selection changed together. Neither trial establishes the marginal effect of any one change. Live time excludes preparation. Provider request counts and charges are unknown.

**Earlier sequence.** The writer accepted an Add on an existing 797-line Desktop file and reported 178 additions. Git recorded a 619-line deletion. Checkpoint admission then rejected the effect. The saved work stopped before that turn.

**Later sequence.** The first preflight failed on lint. The next two passed their plan checks, which ran zero tests. Client generation retained seven changed files. Of the recorded tools, 240 reads, 198 greps, 12 globs, 31 patches and three shell calls completed. One patch errored and three shell calls were denied. No live false Add was recorded. All 31 completed patches reconciled. The focused Client and AI suites reported 46 and 110 passes. CLI reported 13 passes and eight failures with a startup parse error. Core checks did not run. Attribution of all eight failures remains open. The model returned a hold on turn 11. Neither the final series nor the independent assessment of a deliverable exists.

**Observation timing.** Four of 34 later status samples returned `DIRECTED_STATUS_CHANGED`. The last periodic sample still showed `Acknowledged` and an unreleased writer. Terminal reads showed `Complete`, release and a hold. One turn occupied about 255 seconds. Compare what each configured time limit actually measures. The 120-second quiescence setting is not a measurement of model silence.

## What the controls actually exercised

The [qualification record](../../scala-edit-boundary-2026-12-27.md#qualification-and-one-supervised-outcome) reports 163 successful Scala tests and one opt-in lock case canceled in the suite, then passed separately. The tested macOS arm64 image came from the implementation before the documentation was finalized. Its SHA-256 was `3946fcc954e13583ef4bb28ed3ba4b89bf95c215f4187ea7d30f0fdef5996130`. Treat the published revision and the tested binary as distinct identities.

- A controlled multi-file Add with an existing destination was refused before any file changed. A scripted correction in the same engineering turn achieved the 797-to-178 replacement. A separate [native control](../../../tests/directed/test_scala_native_controls.py#L400-L443) supplies exact text programmatically. These trials establish that the writer can perform a specified edit. The live model had to construct its own argument.
- A five-commit fixture reached validation, independent acceptance and delivery with scripted decisions. Negative controls include changed bytes, extra files and missing proof. [Earlier differential checks](../../scala-edit-boundary-2026-12-27.md#differential-checks) include foreign changes that reached Python checkpoints. Distinguish exposure under the fixture conditions from an observed loss during a real migration.
- [OpenCode tool selection at F0](https://github.com/DmytroOrlov/opencode/blob/4ea53684b85af9b02e7492ddaf79a58c9c859d29/packages/core/src/tool/model-policy.ts#L11-L38) was evaluated separately. Among `patch`, `edit` and `write`, the result was `patch` for `gpt-6.2-sol` and `gpt-6.2-sol-fast`, and `edit` plus `write` for `muse-ember-1.1`. The complete provider request was unavailable. This measures a runtime selection rule. No same-task randomization of model and tool occurred.

## Two unresolved paths and independent checks

**Desktop.** For the same path in each revision, supply E, U0 and F0 in that order to `git merge-file -p` on temporary copies. Use the three full revision IDs in order as `-L` labels to reproduce marker bytes. Normal conflict exit codes can be nonzero. Compare the output to separate `-p --ours` and `-p --theirs` calls with the same input order. Here “ours” means E. Neither selection is a recommendation.

For [session-view/src/lib.rs](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/desktop/crates/session-view/src/lib.rs), the 797 lines contain an empty E arm, 616 F0 lines and three marker lines in a 32,526-byte block. The later live Update proposed 251 deletions for the 619-line region. Matching failed. Selecting the E arm yields 178 lines with SHA-256 `3d6a211d043abee8c2e3353a7cc6a62f08424b85efe897fd09147c580831f24e`, retaining a fork telemetry declaration relative to E. Matching a fixture does not establish correct behavior across the other files.

The same comparison using Git 2.56.1 on all 31 initially conflicted paths outside the seven conflicted Client outputs found 42 blocks, eight with one empty arm. The largest blocks contained 619, 300 and 113 lines including markers. On 26 paths both comparisons differed from copying the corresponding whole file. This is a byte comparison. It gives no count of semantically safe automatic resolutions.

**Core.** In `packages/core/src/database/migration.gen.ts` the saved conflict contained 89 imports, repeated aliases and an 80-position array. U0 had 79 modules. F0 added `compaction_identity`, E added `clear_env_secret`. Each side has 80, the union has 81. The [project renderer](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/script/migration.ts#L213-L221) reproduced all three original registries from their sorted module names. Neither one-sided result matched the rendered union. The isolated renderer test did not run the [full generator](https://github.com/DmytroOrlov/opencode/blob/7a892a11de97f9a2db8b9b3c63c5974ca91b0cd0/packages/core/script/migration.ts#L29-L90), test database transitions or verify CLI recovery.

The approved [procedure](../../../src/main/scala/forksync/Procedure.scala) targeted Client with 22 allowed outputs. Its instructions prohibit hand-merging generated files. Core's generator can also write schema and conditionally create migration and snapshot files. Distinguish a writable path, an instruction to the model and an approved executable operation.

## Provenance and limits

The pair was compared from two operator summaries using `pins.json`, `identities.json`, `result.json`, `verification.json` and `timeline.jsonl`, plus `controls.json`, `boundary.json` and `review.json` in the later summary. This public extract omits raw archives, local paths, private journals and live transcripts. Counts that require those artifacts are reported observations. The Git inputs, source references and method above permit separate source checks. The trial summaries are not a full transcript of the model's decisions.
