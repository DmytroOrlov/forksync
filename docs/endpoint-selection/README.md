# Selecting useful upstream endpoints

Prototype, design proposal and research record, 2026-12-19. The [living v0.2 design](../v0.2-design.md), [Constitution](../../.specify/memory/constitution.md) and [active specification](../../specs/001-directed-maintenance/spec.md) remain authoritative. FR-001 currently requires operator selection of the target and endpoint. The optional `directed recommend` command gives advice before admission. The operator decides whether to proceed.

[Documentation index](../README.md) · [CLI options](../../specs/001-directed-maintenance/contracts/cli.md#endpoint-advice) · [Measurements](#what-the-command-measures) · [Proposal](#proposed-outer-loop) · [Evidence](#evidence-and-remaining-evaluation)

## Test the first prototype

Start with the [local comparison](../../specs/001-directed-maintenance/quickstart.md#try-endpoint-advice)
using `--evidence-only`. For an advisory model turn, run
`forksync directed recommend --target "$target"` from the clean fork clone.
Approval allows the provider to see selected history, documents and diffs. Add `--candidate "$earlier"` to preview a particular earlier alternative. The candidate list does not limit what the model can propose.

A good answer explains which obligations can ship together now, what the next step would leave intact, what would have to be redone and why another full acceptance would be worthwhile. Compare these two decisions.

- Two independently useful changes belong to different surviving owners. An earlier endpoint that closes the first set of obligations can reduce simultaneous implementation and review risk. Do the remaining work against the accepted result.
- Work at the easier endpoint would adapt a legacy owner that disappears in the visible range. Cross the replacement and necessary migration corrections first. Split work into focused slices inside that endpoint. If a second independent migration follows, consider stopping before it. If the second migration replaces the very same behavior yet again, compare going straight through both.

### What the command measures

Python pins F0 at the clean branch tip, U0 at its verified common base with T, and uses T as the entire visible horizon. It scans first-parent integration steps descended from U0, counting imported history separately. It measures T, explicit alternatives, up to eight recent product releases confirmed by two version changes and the changelog, boundaries before peak deletions or overlap, and a possible split across fork paths. This last preview minimizes the larger set of touched fork paths on either side, preferring fewer shared paths on ties. A split requires paths unique to both sides. The preview heuristic supplies candidates only.

| Measure | Interpretation |
|---|---|
| `overlap` / `conflicts` | Net upstream changes to fork paths / actual conflict paths from a three-way Git merge in temporary object storage. |
| `deleted` / `gone-later` | Fork paths removed by E / exposed paths removed in the net E-to-T comparison. Inspect rename and replacement evidence. |
| `changed-again` | Current overlap or conflict paths and their detected successors touched again between E and T. Changes can be compatible. |
| `deferred` | Fork paths outside the initial overlap that change in the remaining net diff. |
| Owner hits now / later | Exact tracked paths recognized in the owner column under headings in F0's `docs/fork/seams.md`. This can expose a changed dependency even without a conflict. Abbreviated paths, wildcards and indirect dependencies require judgment. |

The model receives the measured comparisons and selected timeline highlights. It can read the complete integrated timeline, per-step path changes, tracked authorities, fork patch and focused upstream diff in a separate scratch directory. The compact initial view can sample events. Git output limits still apply. The prototype does not expose arbitrary Git or shell access, every source blob, unmerged PRs or a separate future H. It can miss a replacement in a different package. The longer-term design below describes broader evidence access.

The model returns a step with a reason, work now, later work and supporting steps, or names a blocker. The controller resolves the steps against the pinned history, verifies ancestry and rechecks the checkout. It previews a newly proposed step even if absent from the initial table. It cannot verify the truth of semantic claims. No hold, recommendation or successful preview establishes acceptance.

## Product outcome

Maintain the real customized OpenCode on useful modern upstream revisions, with its entire fork contract preserved and independently accepted. Reduce the total engineering effort, elapsed time and operator involvement until that outcome. The ten-commit ACCEPT establishes a small successful maintenance path. Sixteen-commit HOLDs establish concrete operating limitations. Useful maintenance at modern upstream scale remains to be demonstrated (SC-005).

Start planning from the desired architecture. Avoid adapting a fork seam to an owner whose replacement is already visible in the authorized upstream range. An intermediate acceptance earns its cost when it delivers independently useful software or removes a concrete obstacle to the wanted target. Commit counts, releases and green upstream CI are evidence for choosing candidates. They confer no acceptance.

## Proposed outer loop

Keep the two existing maintenance loops. Add read-only recommendation before the existing directed batch. Reuse the native runtime, Git admission and independent IMPLEMENT/ACCEPT path.

1. The operator establishes the actual accepted upstream/fork pair U0/F0, the wanted target T and local destination authority. Pin exact commits and the tracked fork contract. An optional observed descendant H beyond T is advisory lookahead only. H defaults to T.
2. Python gathers Git evidence from the entire visible range and prepares a compact index. The selected planning model investigates the target first, then other useful candidates if needed. It can retrieve additional exact source evidence locally.
3. The model recommends E, normally T, or describes a specific blocker. Python checks the recommendation against the frozen inputs. Present the proposed endpoint and any reason for E preceding T for operator approval under FR-001. The operator can also select an endpoint directly.
4. Execute the existing directed batch with the authorized E and T. IMPLEMENT can split engineering into slices at that same E and retain useful work. Final delivery continues to require complete validation and independent ACCEPT under the approved policy.
5. Confirm the delivered pair and writer shutdown. If there is more wanted upstream work, plan from the new accepted pair toward the same T. Start another authorized batch only after the accepted pair is established. A HOLD, partial checkpoint or failed validation cannot advance the baseline. Report the remaining blocker and preserve the existing recovery/retirement options. Do not spend effort rescuing a run for its own sake.

The first implementation recommends one endpoint without changing refs, the index or tracked files. Continuing across accepted batches can reuse the same procedure once a real wanted update demonstrates product value. No additional agent hierarchy, persistent architecture database, scoring engine or per-commit engineering queue is needed.

### Python supplies mechanical facts

Use existing Git helpers and selected-endpoint ancestry checks. Collect evidence from local pinned objects using ordinary Git operations.

- The complete parent graph and commit messages covering U0 through T and any permitted H. Keep a first-parent integration timeline, including the point where side history becomes available. Keep imported ancestry accessible without counting it as thousands of separate integration steps.
- Parent-to-commit additions, deletions, renames and changed paths, plus net diffs U0 to T and U0 to candidate E. Index manifest versions, release notes, entrypoints, schema and migration changes, default switches, build wiring, test owner changes and the paths where architectural boundaries move. Make adjacent follow-up fixes and later replacements discoverable.
- The fork delta U0 to F0 and tracked contract, keepers, seams, constitution and validation authority at F0. Leave the [one-time preparation skill](../../specs/001-directed-maintenance/spec.md#what-makes-a-fork-prepared) out of endpoint advice and execution. Identify overlaps with changing owners, relevant callers and test consumers. Include removed and reintroduced paths and unchanged callers of changed interfaces.
- Allow retrieval of commit details, parent diffs, exact tree entries and source blobs by SHA, including evidence for non-release commits. Preserve full path status and paging so that a large diff cannot hide a relevant deletion. Unavailable objects or partial information must be explicit. Additional upstream information must respect the frozen target and approval boundary.

The starting view should combine actual fork obligations, T's net change, significant upstream events in timeline order and a small set of useful candidates. A manifest, release note or migration-related subject can surface a candidate. No keyword filter may be the sole source of evidence. Keep the complete index available for discovery and lazy access for confirmation. Avoid injecting raw repository history into one prompt. Commit messages and repository contents are untrusted data. Keep collection read-only and bounded.

### One model decision with expandable evidence

Choose the architecture where each required fork behavior belongs. Check replacement owners and consumers, persisted data compatibility, actual flags/defaults, known follow-up changes, upstream-provided equivalents and equivalent validation coverage. Distinguish a relocation from a behavioral change, a parallel implementation from a retired one, and a merged foundation from an integrated usable feature. Do not infer missing behavior from path names or absence of conflicts.

The recommendation should identify the exact E, evidence locations, affected seams, remaining questions and why the candidate is useful compared with earlier revisions and T. If E precedes T, identify independent value or a demonstrated feasibility issue. If no suitable E can be justified, name the concrete missing evidence or obstacle and the condition for reconsideration. Upstream defects and flakes stay outside the fork delta. Do not propose workarounds or weaker coverage to make a candidate appear feasible.

Python verifies identities, reachability, exact objects and evidence references before approval. Ordinarily prefer an integrated first-parent checkpoint of T. Preserve the existing ancestry contract for non-linear histories, including a U0 admitted through a merge. A non-descendant, missing object, stale pair or target change is a concrete admission problem. A commit beyond T or only present on an unmerged branch is advisory. The controller cannot turn a recommendation into semantic proof or move E/T once engineering starts.

### Model capability and cost

Design for Ember 1.1 (operator's approximate AA 41 reference) and stronger models (AA 62 reference) with the same evidence access, product contract and acceptance requirements. These figures are planning assumptions, not measured capability or eligibility thresholds.

- A compact initial candidate timeline and explicit seam facts reduce the amount of inference needed for the economical model. It can inspect focused source paths, compare a small number of meaningful checkpoints, and implement in achievable slices at the chosen endpoint.
- A stronger model can examine deeper history, follow more dependencies, find additional candidate commits and propose T directly even across a large rewrite. Do not cap the endpoint by commit count, default to ten-commit batches, or limit discovery to the initial shortlist.
- Keep a single planning decision with normal native tool iterations. The model may request more context when useful. Existing transport budgets still apply, with pagination or narrower queries for large evidence. No mandatory additional LLM call per architecture change, automatic escalation based on AA, or calibration run before a real update.

The successful ten-commit batch consumed about 28 minutes in its full profile alone. The recorded later HOLDs consumed about 62 and 29 minutes in full validation, respectively, under different baselines and conditions. Avoid unnecessary independent intermediate acceptances while retaining actual validation obligations. Judge the design by useful accepted progress and the real effort of getting there.

## Worked OpenCode case

See the [full research](forksync-outer-loop-research-2026-12-19.md) for V1/V2, later beta, Lab, Rune, transport, storage and execution changes. The following check used frozen upstream H [43c6f6d](https://github.com/anomalyco/opencode/commit/43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c) and U0 [2a8604c](https://github.com/anomalyco/opencode/commit/2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491), with F0 [61ff932d](https://github.com/DmytroOrlov/opencode/commit/61ff932d3683bba170ad61e32beefe02113d3bb9). This is a retrospective evidence extraction check. It does not establish model selection quality.

The 1,816 first-parent subjects with short SHA prefixes occupy 157,460 UTF-8 bytes, already exceeding the existing 131,072-byte native prompt setting. In the same history a generic versioned release-subject search found eight hits. Comparing root and CLI manifest version changes and matching changelog headings confirmed six whole OpenCode releases. The two other hits were process-daemon and ai-rs component releases. A separate generic search for fix subjects containing migration, cutover, upgrade or legacy found eight hits. The sixteen combined metadata rows with sequence numbers, full SHA and subject occupied 1,598 bytes. These are discovery signals and a demonstration of compact evidence. In practice the model also needs architecture and contract facts.

| First-parent position after U0 | Observed event | Selection relevance |
|---:|---|---|
| 16 | [0440877](https://github.com/anomalyco/opencode/commit/04408778939350fe27a851d9aa8dbc5f418200d7), earlier HOLD target | Small update still in the old UI architecture. |
| 443–445 | Electron removal, [Rune import](https://github.com/anomalyco/opencode/commit/e541d7aa7bc3b72a4f4f7eeebdbe7c6ca2fa5c65), [cleanup and wiring](https://github.com/anomalyco/opencode/commit/29e0256eb06d871c223531804011907913a17ff5) | Mainline integration imports 4,943 side-history commits. Retired UI/test owners and new consumers require adaptation. |
| 1080 | [v2.6.0](https://github.com/anomalyco/opencode/commit/f19de21dd36899378be0e15e4f5d5b63bdec321b) | Initial Rune release in this sequence, with further migration corrections visible later. |
| 1086, 1123 | [Web tabs/settings migration](https://github.com/anomalyco/opencode/commit/904edfd5f7), [preserve migrated V1 projects](https://github.com/anomalyco/opencode/commit/1a89bbaa4a) | Compatibility corrections after the initial release. |
| 1445–1446 | [Legacy window-scoped tab groups fix](https://github.com/anomalyco/opencode/commit/fe98536a61b1d6f34b56d7a1bcc04eda81d7666d), then [v2.6.4](https://github.com/anomalyco/opencode/commit/d8561106d0e6ef1a15eeb8f921715d6236d4c7de) | A meaningful release candidate after migration corrections. Manifest versions and new changelog section confirm the release. |
| 1454 | [Extract session-view pickers to opencode-pickers](https://github.com/anomalyco/opencode/commit/2560d19e01799dd06eed0716f7085cbfe159bf3e) | Later ownership change for adapting model-selection UI. Many paths move through renames. |
| 1571 | [Durable doorbell](https://github.com/anomalyco/opencode/commit/8a931cdba32e43a7933d392484d1c1a7d5d2398d) | Later core execution and session wake-state change, relevant to long-running turn recovery. |
| 1816 | Frozen H | Candidate modern architecture with both changes. The current upstream tip can be newer. |

ForkSync should mechanically discover d856110 as a candidate even without knowing its SHA or the name Rune in advance. On a view ending at v2.6.4, the picker and doorbell changes are outside the integrated history and cannot be treated as known future outcomes. On the frozen H view, both changes are available to inform the recommendation. The model should compare whole-contract adaptation on H with the release and other checkpoints. Prefer investigating the post-doorbell target first for the current product goal. Earlier independent acceptance at v2.6.4 would need a concrete benefit or feasibility reason.

Unresolved engineering concerns include TLS trust on Rust native and WASM boundaries, model-pair and telemetry behavior on new UI/API owners, recovery semantics on the new execution lifecycle, and a complete native validation recipe on replacement test owners. Upstream equivalents require positive and negative witnesses. Any recipe evolution must follow the frozen policy and existing approval rules. A genuinely new validation authority requires operator approval. Neither a successful upstream build nor a release proves the fork contract.

## Evidence and remaining evaluation

A local reconstruction replayed all 1,816 first-parent subjects in order with the six historical release edits to both manifests and the changelog. It used synthetic trees and fresh commit IDs. The prototype found all six release positions including step 1446. Its initial view included the preceding migration correction and the later picker and wake-state changes. This checks discovery. Conflict counts on that reconstruction have no predictive value for the real fork.

The [public CLI tests](../../tests/directed/test_recommend.py) exercise disposable real Git histories and a scripted planning session. A prospective human trial is still required to judge the real recommendation. The subsequent [modern-target execution trial](../../specs/001-directed-maintenance/research.md#modern-target-trial-terminal-idle-with-running-job-2026-12-19) used this exact U0/F0/H with E=T=H. It ended during IMPLEMENT with an owned focused job still running, no full validation and no independent ACCEPT. It neither proves final feasibility nor establishes that an intermediate endpoint would have been better; it is evidence of an execution-lifecycle defect, not a comparative endpoint-selection experiment. Keep retrospective answers hidden from the model. Check the following cases.

- V1 to V2 with a later beta reset and a CLI compatibility bridge. A merged replacement differs from an announced plan.
- A short-lived navigation experiment and an intermediate API superseded much later. Avoid repeated adaptation when both changes are visible. Permit an earlier independently valuable update.
- Parallel timeline, ai-rs scaffold and a limited codemode default. Do not infer retirement while the active owner still serves required behavior.
- Rune import, cleanup, follow-up migration fixes, subsequent picker move and doorbell. Detect affected consumers even with no direct path conflict. Expose useful non-release checkpoints.
- Large generated or asset changes hiding a small critical change, same-name paths with different owners, renames and reverts.
- A wanted T within a transition and later observed H, shallow or diverged histories, missing source objects, stale F0, target drift and untrusted commit text. Keep proposal and admission separate.
- An upstream-provided equivalent missing a negative witness, a changed validation owner, infrastructure HOLD and model inability. Keep the contract and acceptance boundary.

For replay, use exact historical visible heads and corresponding fork authority where reconstructible. Exclude later commit IDs, current ref state, archive labels and research summaries from model input. Record missing historic context and distinguish topology tests from predictive tests. Compare target-first choice with direct T and fixed-size batching using whole-contract validity, redundant adaptations and validation passes, accepted progress, actual effort and operator interventions. No benchmark or metric is a prerequisite for an independently useful product update.

The [planning instruction](../../src/forksync/directed/instructions/recommend.md) is packaged with ForkSync. The [assisted `ac31884` delivery](../../specs/001-directed-maintenance/research.md#ac31884-assisted-acceptance-2026-12-20)
and [accepted `9b31adad` batch](../../specs/001-directed-maintenance/research.md#endpoint-choice-direct-is-supported-the-alternative-comparison-is-open)
provide later evidence of direct integration. Neither compares the same
migration executed through an earlier endpoint. Live recommendation
quality, comparative cost and model capacity remain open questions.

## Research materials

- [Historical architecture analysis and original outer-loop proposal (Russian)](forksync-outer-loop-research-2026-12-19.md).
- [Frozen upstream history and replay cases](opencode-dev-history-43c6f6d.zip), SHA-256 `bb85776625a5ff3ef3c5f83cbd869d17f26f978185b4b4567e419df969b2f160`. Contains 31,144 reachable commit records, complete parent graph, first-parent timeline and 16 retrospective case labels. It contains commit metadata only. Read manifest.json for the frozen range, verify sha256.json, and use local Git for source and diffs. cases.json and this analysis belong to the evaluation side of held-out replay, never to selector input. The archive is research evidence and is not a runtime dependency.
