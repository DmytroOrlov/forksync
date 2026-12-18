# OpenCode engineering evidence for the ten-commit update

This note applies to F0 `fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7` and target `2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491` from U0 `c617e0993708983edb469fef5508c0d023507d25`. The previous attempt used F0 `fe50b73` and ended on HOLD. Its observations can guide focused checks. Only the current approved inputs and evidence govern this update.

## Engineering observations

- At the target, `packages/codemode/package.json` has blob `020e437e6bef73d9b376fb7a6f0a845348f51416` after the psychoscript update to 0.16.0. The F0 recipe's `review_plan` checks the manifest against `REVIEWED` before tests. Compare the entry point, dependencies and actual test selection before adapting the candidate recipe. Preserve the review check and coverage.
- In the earlier integration, running `bun run test test/machine-link.test.ts` through the focused recipe from `packages/server` exposed missing initialization of the fork's verified TLS CA policy. Five cases passed and twenty failed. Initializing bundled trust in that fixture yielded 25 passes. Verify the current initialization path and the affected behavior while preserving certificate verification.

## Interpreting the native results

- The first profile failed `jump to latest lands on stable final rows after offscreen growth` when the bottom spacer intercepted the click. A focused repeat and the 28-case stability lane then passed. The reference observations in `docs/fork/validation.md` also passed. This case remains required. An isolated pass cannot qualify a red profile.
- The second profile failed two Chromium tabs tests during `openFileLauncher` setup before either ⌘W assertion. The current guide documents `F0-20261218-open-file-launcher`. Check the actual recipe and receipt fields `known_flaky_scope` and `known_flaky_exclusions`. The two exact tests may be omitted only while the project’s platform, blob and dependency checks apply. `NOT_RUN_KNOWN_FLAKY` records an omission. Focused mode still runs the tests. Other failures remain in scope.

These observations grant no waiver and establish no current PASS. Keep the investigation limited to the fork delta. Preserve the actual exits and relevant diagnostics for independent review.

## Accepted update review

On 2026-12-18 a fresh clone at F0 `fb2bd8f` used ForkSync `9c4d9e0` with Ember max for both build and independent plan. It delivered `c6b8f73543c45938ebbc07257be615aa2c3166f6` (tree `75d883c1194cd37fbec594d4e87493be451a2478`, only parent `2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491`). See the [measured evidence and limitations](research.md#accepted-ten-commit-update-2026-12-18). The following review concerns this exact update and cannot qualify a later one.

**Engineering.** The upstream interval contained ten commits touching 89 paths (+2,829/-919 lines). The mechanical fork delta carried through cleanly; seven original overlapping paths received semantic review. Only two files needed engineering beyond that draft (+6/-1):

- Server machine-link exercises the real route graph, which reads verified TLS CA state. The new target's test file lacked explicit fixture initialization, as did F0's file. IMPLEMENT observed 20 failures out of 25 on the isolated candidate test even though the full server lane passed. It added the existing sibling-file `verifyTlsCaMode("bundled")` pattern; the replay passed 25/25 and the reviewer independently observed 25/25 isolated and 32/32 paired. No assertion, runtime trust policy or production route changed. This repairs fork-dependent test isolation; it does not fix an upstream defect.
- The codemode manifest changed upstream from psychoscript 0.15.0 to 0.16.0 with scripts unchanged. Focused passthrough bypassed the recipe's `review_plan`. The first independent review demonstrated the full profile would abort before executing any lane. F1 required reviewing the changed premise and appending only the exact new manifest blob to `REVIEWED`. IMPLEMENT did so. The second readiness passed and full validation executed every selected lane. No lane, exclusion, failure interpretation or recipe command changed.

The coordinator independently checked both upstream manifest versions and their exact blobs; only the dependency version changed. Applying the displayed engineering edits to the retrieved target server test and the verified F0 recipe reproduces Git blob IDs `1f17dff0e96180c8d7c11ad149acd7e0b0a0290f` and `9ea3cf5300a64ad206cb4984958bb497990f1abc`. The latter also reproduces the final recorded recipe SHA256 `5248d2d10da5affa57e4aac929538281fc8133c505e018d839b62fea89632f8b`. No further source edits appear in the engineering delta.

**Review of semantic preservation.** The archived separate ACCEPT session examined the actual shaped candidate, including clean overlaps:

| Concern | Archived decisive review evidence |
|---|---|
| Identity-token header selection vs fork timeout/telemetry | Source comparison retained both concerns; 77 resolver/identity tests passed. |
| Revert-by-place vs compaction Ended/Published | Both client handlers retained; 83 client tests passed. |
| Protocol/client generated artifacts vs removal of Google flag | Both generated agreement checks passed, with clean tree. |
| Codemode interrupted result and psychoscript update | 104 focused relevant tests passed; manifest premise closed through F1; full codemode lane green. |
| Structured refusals as content-filter | Reviewer traced runner/step/publisher failure handling; AI and core focused lanes passed. |
| Titlebar/tab strip, navigation and TLS badge | Props and affected fork-owned UI reviewed; app typecheck and 100 focused unit tests passed; selected browser lanes green. |
| Machine link and CLI parity | Isolated server test passed as above; independent plugin compatibility and deep machines focused tests passed. |

This is evidence from the archived model review and receipts. The external review does not independently certify all 592 paths of the remaining fork delta, or all code at either endpoint, from a redacted bundle. See the exact scope and exclusions in the [record](research.md#accepted-ten-commit-update-2026-12-18).

**Knowledge worth carrying to the next OpenCode update.** When a test constructs the real server routes and reaches server-info, the fixture must establish the fork's verified CA mode within that file. Use an isolated native test for that premise; a full lane can conceal cross-file coupling. When upstream changes a reviewed manifest, GUI test inventory or introduces a new test-bearing manifest, inspect the native recipe's existing plan prerequisites on the exact candidate before spending expensive checks. Update reviewed blobs only after confirming the actual entry points, dependencies and coverage; leave the review check intact. These are candidates for the operator's tracked `docs/fork/seams.md` as part of the next product baseline. No new global validation gate or manifest automation is needed.

The earlier HOLDs require no rescue to use this result. The coordinator concurs with the native maintenance ACCEPT on the supplied evidence. F04 and other explicitly unexecuted scopes remain open. The actionable next experiment is a wanted larger endpoint from the accepted fork plus actual product commits using the [fresh-clone workflow](quickstart.md#next-update-after-product-commits).
