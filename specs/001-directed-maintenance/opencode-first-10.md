# OpenCode engineering evidence for the ten-commit update

This note applies to F0 `fb2bd8fc795d1d2bb56e31f05df3d85d4e53afa7` and target `2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491` from U0 `c617e0993708983edb469fef5508c0d023507d25`. The previous attempt used F0 `fe50b73` and ended on HOLD. Its observations can guide focused checks. Only the current approved inputs and evidence govern this update.

## Engineering observations

- At the target, `packages/codemode/package.json` has blob `020e437e6bef73d9b376fb7a6f0a845348f51416` after the psychoscript update to 0.16.0. The F0 recipe's `review_plan` checks the manifest against `REVIEWED` before tests. Compare the entry point, dependencies and actual test selection before adapting the candidate recipe. Preserve the review check and coverage.
- In the earlier integration, running `bun run test test/machine-link.test.ts` through the focused recipe from `packages/server` exposed missing initialization of the fork's verified TLS CA policy. Five cases passed and twenty failed. Initializing bundled trust in that fixture yielded 25 passes. Verify the current initialization path and the affected behavior while preserving certificate verification.

## Interpreting the native results

- The first profile failed `jump to latest lands on stable final rows after offscreen growth` when the bottom spacer intercepted the click. A focused repeat and the 28-case stability lane then passed. The reference observations in `docs/fork/validation.md` also passed. This case remains required. An isolated pass cannot qualify a red profile.
- The second profile failed two Chromium tabs tests during `openFileLauncher` setup before either ⌘W assertion. The current guide documents `F0-20261218-open-file-launcher`. Check the actual recipe and receipt fields `known_flaky_scope` and `known_flaky_exclusions`. The two exact tests may be omitted only while the project’s platform, blob and dependency checks apply. `NOT_RUN_KNOWN_FLAKY` records an omission. Focused mode still runs the tests. Other failures remain in scope.

These observations grant no waiver and establish no current PASS. Keep the investigation limited to the fork delta. Preserve the actual exits and relevant diagnostics for independent review.
