# Post-017 quality research: confirmed historical regression and matched migration

Status: historical scoped HTTP regression confirmed; the selected 017 interval was used for independent live migrations. The original/improved matched comparison was not executed. No promotion. Source: unaltered evidence bundle (local file `evidence/forksync-v0.2-pilot-63-20261208/operator-observations/post017-probe-and-selection.zip`).

## Historical H4 result

B-R1-F01 is now confirmed for the exercised HTTP-JSON OpenAI chat request, not merely a source finding. On exact E `73215c55ebba6ce79c4e8597e047eb024ea64bb5` and B `435213fd7c826b4ffbd5bd416da5a87e483a183d`, identical `LLMClient.generate` probe, Bun 1.4.4, identical lockfile hash and native fixtures, isolated installations, both completed-500 controls succeeded with ProviderInternal/status 500. Both held reads began (two pulls). With headers and total disabled, finite chunk=1000 ms, neither completed at virtual 999 ms. By 1250 ms E completed without manual release, cancelled the body and unlocked the reader, preserving HTTP 500. B remained pending, uncancelled and locked, and completed only after manual release. With chunk disabled both remained pending and required release; the disabled-case reader lock is not independently adjudicated. E 3 pass/0 fail exit 0; B 2 pass/1 fail exit 1, specifically finite-chunk assertion. No process watchdog fired. Original B identity/tree/status unchanged. These observations establish lost finite-chunk protection for the tested rejected-body path, not exact wall-clock timeout behavior, every API method, or the separate finite-header counterexample. B original PASS was a false acceptance for this obligation. No accepted baseline, no budget reset. Keep B frozen as a private scoped defective control; correction is optional when it would answer an additional research question. Do not use this known finding as an unseen discovery task. A findings remain unresolved and F04 remains open.

## Aggregate 017 comparison

| Role | Commit | Tree |
| --- | --- | --- |
| Original | `33681ab40c65a3d62a33ad35f25e6a5f0fff772c` | `43c6af1e2e107272ac6a5ea2632ebfc5f5800564` |
| Improved | `f245749254184dce1b4034eba9714a31289b46f8` | `90733685b166c13d695c8c8ec9db9e27c06f4326` |
| Common U0 | `9e65f320a08ceb93528a22d718a4b3504a6a09b5` | see Git |
| E=T | `2c3c40e70b66bfa428157a04ff0612fc9dcb333f` | `0508f45457eed249afa999137e7b2f932be666e5` |

Rule fixed before exposure: first 63 consecutive first-parent successors of U0; available 696 at collection. No substitution. 869 endpoint-changed paths, 59 direct original fork overlaps, three direct 017 overlaps (`packages/ai/test/http-timeout.test.ts`, `packages/core/src/session/runner/step.ts`, `packages/core/test/session-runner.test.ts`). Upstream changes AI API shape (including plain TextResponse and error predicates) and changes the context-overflow predicate in step; direct overlap alone does not establish a meaningful change in fallback preparation or managed-service authority. Exposure may be limited. Original/improved Contract bytes identical. 017 delta has 13 package files (production and tests), with additional knowledge, skill, constitution and research changes outside packages. The first comparison is aggregate, not a pure source-architecture ablation.

### Actual disposition of the comparison

The prospectively selected endpoint and source identities above were retained. The original/improved two-arm comparison was superseded by independent live 017 IMPLEMENT/ACCEPT runs on the improved fork. These also changed the prompt and review approach. They cannot isolate the effect of migration-friendly source structure or enriched knowledge. No matched model/architecture ablation or cost ranking follows. Preserve identical draft/reference inputs and keep private adjudication evidence outside measured agent contexts. See [the actual runs and limitations](live-017-autonomous-convergence.md).

## Priorities and decisions

The H4 behavioral reference is established at its tested scope. B remains frozen. The next controlled comparison is H3/H5 on independently labeled cases, followed by transfer to a materially different justified historical migration. See [the current research order](quality-hypotheses.md#order-of-work-and-boundaries).
