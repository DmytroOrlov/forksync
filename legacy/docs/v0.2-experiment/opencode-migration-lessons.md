# OpenCode migration lessons and a proposed evidence experiment

**20 December 2026 · Research proposal.** The assisted update reached final ACCEPT. Later product review found gaps. The proposal below changes no controller behavior, approved scope, validation gates or runtime permissions.

**Recommendation.** Make it cheap to recover an old behavioral example when its implementation disappears, and to check who introduced a claim about a new implementation. Give IMPLEMENT and independent ACCEPT the same access to attributable source evidence. Leave the engineering route open.

## Which result was accepted?

The [trial record](../../specs/001-directed-maintenance/research.md#ac31884-assisted-acceptance-2026-12-20) records the final outcome after two earlier HOLDs. The interval spanned 1,847 first-parent commits plus 4,943 commits reachable through the [Rune import](https://github.com/DmytroOrlov/opencode/commit/e541d7aa7bc3b72a4f4f7eeebdbe7c6ca2fa5c65). ForkSync adapted the net effect of five private fork commits in one batch.

| Stage | OpenCode identity | What can be inferred |
| --- | --- | --- |
| Old upstream and fork | [U0](https://github.com/DmytroOrlov/opencode/commit/2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491) → [F0](https://github.com/DmytroOrlov/opencode/commit/61ff932d3683bba170ad61e32beefe02113d3bb9) | F0 was unmeasured. The later 2.5.0 tip has the same packages tree. |
| Target and accepted result | [E](https://github.com/DmytroOrlov/opencode/commit/ac31884e0c86bb879844f2832257c6fa8d503314) → [candidate](https://github.com/DmytroOrlov/opencode/commit/f1c5c1e8c9632129f584230718191eba0c0cfcc3) | The final inherited-failure decision belongs only to this candidate and its complete receipt. |
| Published series and documentation | [five commits](https://github.com/DmytroOrlov/opencode/commit/a94a293422cd7d71cb9a6a1b6ccb8ba8b122afb7) → [dev](https://github.com/DmytroOrlov/opencode/commit/7d7ed092acd5f351ad1beca49cc541146796b016) | Both share the candidate's packages tree. Validation infrastructure changed. Product priorities and owner hints were clarified after the run. |
| Subsequent product work | [interim repair](https://github.com/DmytroOrlov/opencode/compare/7d7ed092acd5f351ad1beca49cc541146796b016...9236d74a5beed82e624e57ed0742e60698d96ff5) → [full repair](https://github.com/DmytroOrlov/opencode/compare/7d7ed092acd5f351ad1beca49cc541146796b016...f23f318262af051aaf3c6e011accf586b575241e) | Separate work outside the accepted batch. The [engineering report](https://github.com/DmytroOrlov/opencode/blob/f23f318262af051aaf3c6e011accf586b575241e/docs/fork/repair-v264.md) records observations and open checks. The repair carries no inherited ACCEPT. |

The earlier [017 qualification](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/specs/017-migration-friendly-fork/evidence/g9-acceptance.md) established behavior preservation for four design changes. Their decisions remain identifiable in the candidate's TypeScript [config](https://github.com/DmytroOrlov/opencode/blob/f1c5c1e8c9632129f584230718191eba0c0cfcc3/packages/core/src/config/fallback.ts#L47), [tool publisher](https://github.com/DmytroOrlov/opencode/blob/f1c5c1e8c9632129f584230718191eba0c0cfcc3/packages/core/src/session/runner/publish-stream-event.ts#L759), [service probe](https://github.com/DmytroOrlov/opencode/blob/f1c5c1e8c9632129f584230718191eba0c0cfcc3/packages/client/src/service-probe.ts#L99) and [accepted decode state](https://github.com/DmytroOrlov/opencode/blob/f1c5c1e8c9632129f584230718191eba0c0cfcc3/packages/core/src/session/runner/step.ts#L193). The config and service probe have identical blobs at both ends. The journal does not establish that the [authoring skill](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/.opencode/skills/migration-friendly-fork/SKILL.md) was invoked. This trial cannot estimate the causal effect of 017.

## Where old evidence stopped being sufficient

Rune replaced Electron. Web now imports [shared Desktop code through WASM](https://github.com/DmytroOrlov/opencode/blob/ac31884e0c86bb879844f2832257c6fa8d503314/packages/desktop/apps/web/Cargo.toml#L22-L26). Rust AI appeared alongside TypeScript. Two different failures of path-based reasoning became visible.

| Signal | Observation | Decision it can inform |
| --- | --- | --- |
| Owner disappears | The [owner reader](../../src/forksync/directed/endpoints.py) resolved 54 distinct files in F0 and 45 in the accepted tree. All 5 S6 paths and 4 of 11 S2 paths disappeared. The four fork documents were unchanged. | Preserve the original topic and link to the old observation even when no exact path survives. |
| Owner survives | All 9 old S1 references still resolved. There were zero Rust AI files in F0 and 302 at E. | A second runtime can take responsibility for the same behavior. Let the model inspect new consumers and upstream entry points outside the fork diff. |
| Witness disappears | 118 fork-changed files present in F0 disappeared at E and stayed absent in the candidate. 33 names contained `.test.` or `.spec.`. The planned groups moved from 50 to 41, removing 12 and adding 3. | Compare what a check can observe. Browser actions, Desktop guardrails, example compilation and Rust AI tests establish different things. Count executed checks separately. |
| Explanation changes | IMPLEMENT turn 4 documented a sender limitation. ACCEPT turn 12 described it as pre-existing in F0. The relevant [guidance](https://github.com/DmytroOrlov/opencode/blob/f1c5c1e8c9632129f584230718191eba0c0cfcc3/packages/ai-rs/AGENTS.md#L26) was first added by the candidate. | Show the introduction diff next to the frozen requirement before accepting a claimed exception. A proposed divergence needs independent authority. |

The interim repair changed 62 package paths. The complete repair changed 73, all absent in F0. Of those 73, the migration had changed 30 relative to E, 40 existed at E and were untouched by the migration, and 3 first appeared in the repair. This includes support code and tests. File counts cannot establish defect counts or completeness.

A retrospective lookup of literal references to old fork paths in upstream changes found 67 files pointing to 28 old paths. The [health machine](https://github.com/DmytroOrlov/opencode/blob/ac31884e0c86bb879844f2832257c6fa8d503314/packages/desktop/crates/opencode-servers/src/health.rs#L277) and [picker](https://github.com/DmytroOrlov/opencode/blob/ac31884e0c86bb879844f2832257c6fa8d503314/packages/desktop/crates/opencode-pickers/src/lib.rs#L338) provide useful links. Only 8 of the 62 **interim** repair paths appeared in those results. Keep such links optional. The repaired files were used for retrospective comparison only.

## What belongs in the maintained project

The application can remove repeated decisions where the relevant facts originate. When choosing between equivalent designs, consider which one allows a caller to perform work without evidence or to reconstruct it incorrectly. Reuse an existing mechanism when it already enforces the behavior. Preserve a small contrast between a plausible failure and legitimate success where it helps.

| Boundary | Design opportunity | Portable observation |
| --- | --- | --- |
| Managed admission | Bind the service identity, grant and subsequent effects to the same checked acquisition. Keep discovery separate from authority. | Retire A, recover B at the same address and credentials. A sends nothing new, B becomes healthy and performs the intended operation. |
| Browser model exchange | Carry the intended slot from the actual input. Validate both destinations before either owner writes. | An unavailable opposite model causes zero writes. A hidden but available one can be exchanged. Reload and check the pair after a delayed earlier save. |
| Telemetry and compaction | Keep the originating server, attempt and publication identity through delivery. | A reconnect on B leaves A's measurements intact. An old completion cannot publish a new operation. The matching publication advances once. |
| Alternate senders | Put dispatch at the last responsible sender and obtain the actual final origin from the transport. | Check generation and both compaction APIs with a veto and with success. Compare a direct stream with a middleware rewrite and an HTTP redirect. |

The [current project contract](https://github.com/DmytroOrlov/opencode/blob/7d7ed092acd5f351ad1beca49cc541146796b016/docs/fork/contract.md#L3-L11) prioritizes verified TLS including native managed admission. Browser selection and telemetry remain required. Only extra native presentation parity for those two features is optional. Respect each project's permitted evidence methods. For example, [Rune](https://github.com/DmytroOrlov/opencode/blob/f23f318262af051aaf3c6e011accf586b575241e/packages/desktop/AGENTS.md#L22-L28) permits live observation and prohibits adding automated tests in that workspace. These decisions stay in OpenCode.

## Proposed ForkSync change

Start with one small addition to the [existing Git evidence](../v0.2-design.md#10-evidence-preparation-and-model-freedom). Test whether it improves the current [implementation](../../src/forksync/directed/instructions/implement-v5.md) and [review](../../src/forksync/directed/instructions/accept-v4.md) prompts before adding more instructions.

* At batch preparation, retain links from the **original** topic to its pinned sources and observations even if a candidate path lookup returns nothing. Surface relevant deleted or changed test entry points. Offer upstream references as leads, keeping the full source available. Use existing project metadata only where available.
* When inspecting a changed claim, make its F0, E and candidate versions cheap to compare. Separate operator-approved changes from project guidance written by the candidate. A changed comment is useful context. It cannot silently amend frozen scope.
* Reuse target and batch facts while their identities hold. Refresh candidate diffs and the affected execution evidence when the checkpoint changes. Keep this evidence accessible to both roles independently. The reviewer's investigation can go beyond the implementer's mapping.

An illustrative compact view for this jump follows. Details open on demand.

> **S6 · Browser selection** — All five old owner paths disappeared. Open the [old action](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/packages/app/component-tests/composer.spec.ts#L865-L869), [destination checks](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/packages/app/src/composer/selection.ts#L494-L497) and [ordering cases](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/packages/app/src/session/composer/selection.test.ts#L121-L173).
>
> **S1 · Transport** — All nine old paths remain. The Rust guidance about provenance first appeared in the candidate. Compare the [earlier behavior](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/packages/ai/test/http-timeout.test.ts#L1432-L1515) and the upstream implementation.

Keep the controller project-neutral. It can establish a file's origin and whether a command ran. The model decides whether a path is reachable, a replacement is equivalent, or a different observation is stronger. Keep [adaptive planning](../v0.2-design.md#9-rolling-planning-and-implementation-slices), full tools and one-pass completion available. No additional role, mandatory matrix, score, size cap, new persistent knowledge document or automatic HOLD follows from these signals.

## How to decide

Use this incident for development and diagnosis. For evaluation, preselect an ordinary new interval before inspecting its outcome. Compare the existing workflow with optional evidence retrieval at the same product revision, authority, validation environment, effort and budget within each model. Include both a smaller and a stronger model. Keep later fixes, reviewer answers and private cases out of both arms.

Score the first submitted candidate and independent review separately. Include a legitimate alternative solution. Track missed consequential outcomes, incorrect holds, operator interventions, elapsed time and model cost. Look for fewer misses across repeated comparisons while a stronger model can ignore the hints, change approach or finish in one pass. If baseline tools already do as well, retain them. Keep this comparison separate from the [earlier 017 study](post017-comparison.md) and from source architecture changes.

**Method and limits.** Exact paths were compared by Git object ID without rename inference. The literal-reference probe examined 7,536 new or modified entries present at E, skipping binary content, for repository-relative references to fork-changed files absent at E. Run figures and reviewer attribution come from the operator's earlier journal audit. No raw traces, credentials or private evaluation fixtures are included. No new model comparison or release certification was performed.
