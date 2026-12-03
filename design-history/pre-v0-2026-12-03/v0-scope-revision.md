# V0 Scope Revision, Deferred Scope, and Traceability Record

**Feature**: `001-autonomous-fork-maintenance`
**Date**: 2026-12-03
**Authorization**: Operator-authorized product-contract and governance revision. This record is
not an implementation, acceptance, or Git event.
**Supersedes for planning**: the unimplemented portion of the Constitution 1.0.0 task inventory.
**Does not supersede**: accepted S00/S01 code, tests, evidence, task markers, or acceptance
provenance.

## 1. Baseline verification

| Artifact | Expected SHA-256 | Verified |
| --- | --- | --- |
| `spec.md` (pre-revision) | `0c9dbd8ec3f9ade7b2179c86a8718da4abaa2cea088fba4f85d9afeec33912c1` | Yes |
| `plan.md` (pre-revision) | `536c40d488228eb765940a3387bd9ecb2cf4e781ac3c58f68e6cfd1ffac0f020` | Yes |
| `data-model.md` (pre-revision) | `65c2c6155938a073332624af3fe11eaf783c195d48a117ed02c23413fbb796f0` | Yes |
| `constitution.md` (pre-revision) | `fd1bbb41628e304359661102e4b041708480ece5341941ef4fa8a19591777028` | Yes |

Task inventory before revision: 115 original task IDs. Accepted: T001–T013 (S00 foundation)
and T046–T050 (S01 non-inference runtime compatibility), 18 tasks total. The remaining 97 tasks
were unimplemented and are dispositioned below. No accepted marker was reset.

The task file had legitimately advanced through S00/S01 acceptance. That advancement is
preserved. The staged S01 implementation and test changes and their evidence were not modified by
this revision.

## 2. Constitution revision

Constitution 2.0.0 (MAJOR, amended 2026-12-03) modifies Principles II and III and the
development workflow's Implement and maintenance steps. It removes backward-incompatible
mandatory separate planning, exact edit maps, and prepared first edits; makes the simple
sufficient workflow the default; and removes Terra Low as a workflow/release requirement while
retaining the same-configured-model objective. Principles I and IV–X are preserved. Historical
S00/S01 acceptance remains under Constitution 1.0.0.

## 3. Authorized V0 product decisions

1. V0 is an autonomous fork-maintenance tool, not a general agent orchestration platform.
2. Target-first endpoint selection is mandatory from the first real maintenance version.
3. Ordinary prompt delivery through the existing trusted OpenCode runtime is the only required
   V0 runtime path. Registered commands, command expansion, command/agent overrides, callbacks,
   plugins, and focus hooks are deferred and must be denied or reported unsupported.
4. The selected compatible execution profile, not Terra Low, is used consistently across
   model-based roles for V0 runtime and historical demonstrations.
5. Simple deterministic assignments replace the compulsory planning/prepared-edit framework.
6. Validation is controller-run; review is fresh and read-only; acceptance remains independent
   and assertion-preserving.
7. Basic outcome records and simple independent batch/assignment adjustments replace the
   calibration subsystem.
8. Historical validation is an ordinary maintenance run on an authorized dedicated checkout,
   not a separate replay engine.
9. SC-V0-012 historical advancement remains mandatory for final V0 acceptance but does not
   block implementation or unrelated ordinary maintenance runs.

## 4. Milestones

| Milestone | Outcome |
| --- | --- |
| V02 | Minimal protected ordinary-prompt execution, authorization, terminal attribution, identity verification, and recovery. |
| V03 | Actual Git integration, controlled rebase/checkpoint recovery, and target-first endpoint selection with two workload controls. |
| V04 | Simple adaptation, controller validation, independent review, repair, and real initial/ordinary checkpoint acceptance. |
| V05 | Autonomous maintenance loop, basic outcome records, simple adaptation, operator CLI, status, and isolation. |
| V06 | Real historical OpenCode maintenance demonstration on an authorized dedicated checkout. |
| V07 | Concise operator documentation and final V0 acceptance, including honest HOLD behavior. |

## 5. Original task disposition

Statuses: **retained** (obligation preserved, possibly simplified), **consolidated** (folded
into a broader V0 task), **simplified** (same intent with less machinery), **deferred** (outside
V0), **superseded** (replaced by a different V0 mechanism).

| Original task(s) | Disposition | V0 task(s) / note |
| --- | --- | --- |
| T001–T013 | Accepted | S00 preserved unchanged under Constitution 1.0.0. |
| T014 | Retained/simplified | V010 target-first endpoint selection; batch control only, no calibration dependency. |
| T015 | Simplified/consolidated | V020 one maintenance loop; no general workflow engine. |
| T016 | Simplified/consolidated | V020 bounded repair/progress guards. |
| T017 | Retained/simplified | V010 coherent decomposition within the same interval. |
| T018 | Simplified | V021 CLI/status/recovery. |
| T019 | Simplified/deferred | V021 trusted policy subset; Spec Kit gate machinery and waivers deferred. |
| T020 | Retained/simplified | V013/V019 upstream-equivalence evidence and keeper retirement. |
| T021 | Retained/simplified | V023 synthetic autonomous end-to-end acceptance. |
| T022 | Retained with profile revision | V023 complete workflow through real protected inference using the selected profile, not Terra Low. |
| T023 | Retained/simplified | V013 contract/keeper import. |
| T024 | Retained/simplified | V013 deterministic impact/evidence collection. |
| T025 | Simplified | V013 evidence metadata in the existing artifact/store owners; no separate evidence subsystem. |
| T026 | Simplified | V013/V016 simple applicability and rerun-on-uncertainty. |
| T027 | Simplified/deferred | V014 optional bounded planning only when justified; generalized proposal schema deferred. |
| T028 | Deferred | Independent feasibility layer; review and validation provide the V0 check without a separate mandatory stage. |
| T029 | Simplified | V014 assignment target/evidence integrity without first-edit applicability machinery. |
| T030 | Simplified | V014 deterministic assignment assembly; no mandatory first edit or edit map. |
| T031 | Simplified | V014 immutable revised assignment on changed premises; no version hierarchy or turn model. |
| T032 | Deferred | Deterministic mechanical-patch specialist path; ordinary implementation covers V0. |
| T033 | Retained/simplified | V008 conflict/draft assignment target. |
| T034 | Consolidated | V019 negative controls for stale/out-of-scope/weak evidence. |
| T035 | Superseded/consolidated | V019 proposal-rejection matrix no longer applies; equivalent scope/evidence/keeper negatives retained. |
| T036 | Simplified | V015 implementation execution and complete-work accounting; no first-edit enforcement. |
| T037 | Simplified | V016 operator-owned validation policy and approved definitions. |
| T038 | Retained/simplified | V016 exact argv runner and raw outcomes. |
| T039 | Retained/simplified | V016 keeper-integrity controls. |
| T040 | Simplified | V015/V016 bounded controller feedback and repair. |
| T041 | Retained/simplified | V017 fresh read-only review and findings. |
| T042 | Retained/simplified | V018 acceptance eligibility and promotion binding. |
| T043 | Simplified | V017/V018 targeted finding closure and HOLD. |
| T044 | Consolidated | V019 conflict/semantic-adaptation fixture. |
| T045 | Consolidated | V018 onboarding + V019 FS3-equivalent gate. |
| T046–T050 | Accepted | S01 preserved unchanged under Constitution 1.0.0. |
| T051 | Retained/simplified | V001 trusted configuration-source isolation for the ordinary prompt path. |
| T052 | Simplified | V002 pre-dispatch profile/role/scope authorization; command/callback authorization deferred. |
| T053 | Deferred | Registered-command shell policy; registered commands unsupported in V0 and denied. |
| T054 | Retained/simplified | V003 session creation and dispatch ordering. |
| T055 | Retained/simplified | V003/V004 current-turn attribution and ambiguous reconciliation. |
| T056 | Deferred | Implementation-focus hook. |
| T057 | Retained with profile revision | V005 first real protected inference with the selected profile. |
| T058 | Simplified | V006 security negative controls for the supported path. |
| T059 | Deferred | Registered-command expansion controls. |
| T060 | Retained/simplified | V004 dispatch ambiguity and restart recovery. |
| T061 | Simplified | V006 supported-path adapter gate; no command/focus lanes. |
| T062 | Retained/simplified | V007 project registration/repository identity. |
| T063 | Simplified | V007/V021 immutable project/run configuration snapshots. |
| T064 | Retained | V007 target pin and checkpoint storage. |
| T065 | Retained | V007 Git topology preflight. |
| T066 | Retained | V008 controlled Git execution and intent journaling. |
| T067 | Retained | V008 genuine rebase and backups. |
| T068 | Retained | V008 draft/conflict capture. |
| T069 | Retained | V008 controller commit and candidate identity. |
| T070 | Retained/simplified | V009 eligibility interface with fixture support. |
| T071 | Retained | V009 promotion and ref/DB reconciliation. |
| T072 | Retained | V009/V012 rollback and crash recovery. |
| T073 | Retained | V007/V009 lease and child-process safety. |
| T074 | Simplified | V021 CLI lifecycle and recovery. |
| T075 | Consolidated | V012 Git negative controls. |
| T076 | Consolidated | V012 Git crash/gate scenarios. |
| T077–T078 | Deferred | Capability profiles and measurement-identity machinery. |
| T079 | Retained/simplified | V010 target-first endpoint evaluation and batch control. |
| T080 | Retained/simplified | V010/V022 simple hold/grow/reduce outcomes; no learning system. |
| T081 | Deferred | Detailed failure-classification subsystem; V022 records a simple category. |
| T082 | Deferred | Detailed execution diagnostics. |
| T083 | Deferred | Calibration transfer. |
| T084 | Deferred | Controlled calibration replay engine. |
| T085 | Retained/simplified | V022 hard-limit reporting. |
| T086 | Deferred | SC-008 calibration replay acceptance. |
| T087 | Retained/simplified | V021 project isolation. |
| T088 | Deferred | Project move. |
| T089 | Retained/simplified | V007/V021 alias-safe lease. |
| T090 | Simplified | V001 selected-profile configuration; role matrix deferred. |
| T091 | Retained/simplified | V021 actionable status. |
| T092 | Retained/simplified | V004 credential isolation. |
| T093 | Simplified | V023 multi-project isolation scenario. |
| T094 | Deferred | Dynamic command discovery use; S01 discovery evidence remains. |
| T095 | Deferred | Spec Kit gate-order engine. |
| T096 | Retained/simplified | V017 fresh review session. |
| T097 | Deferred | Command-specific overrides. |
| T098 | Simplified | V002/V003 plain-prompt default; command fallback machinery not needed. |
| T099 | Deferred | Spec Kit governance end-to-end. |
| T100–T103 | Deferred | Implementation-focus profiles, isolation, incompatibility, diagnostics. |
| T104 | Retained/simplified | V024 historical interval/starting-pair freeze, read-only. |
| T105 | Retained/simplified | V024 historical contract/keeper activation. |
| T106 | Retained/simplified | V024 revision-appropriate validation mapping. |
| T107 | Superseded | V025 ordinary maintenance run on the authorized historical checkout; no replay engine. |
| T108 | Retained/simplified | V025/V026 historical acceptance reporting. |
| T109 | Retained/simplified | V027 operator documentation. |
| T110 | Retained/simplified | V028 final V0 acceptance and HOLD behavior. |
| T111 | Retained/simplified | V027/V030 quickstart validation. |
| T112 | Retained/simplified | V029 project-independence audit. |
| T113 | Retained/simplified | V028 acceptance matrix and unproven obligations. |
| T114 | Retained/simplified | V028/V030 bootstrap-retirement and ordinary-controller check. |
| T115 | Retained/simplified | V028 acceptance-claims check. |

## 6. Deferred scope

The following are explicitly outside the authorized V0 product scope. They are not
implemented, accepted, or waived failures:

- registered OpenCode command execution and argument expansion;
- command-specific agent/model/variant overrides and callbacks;
- implementation-focus profiles and diagnostics;
- general proposal schemas, exhaustive edit-map validation, mandatory first-edit preparation,
  and comprehensive assignment-version hierarchies;
- capability-profile learning, transfer, controlled calibration replay, and comparative
  superiority claims;
- detailed first-edit/repeated-read telemetry and automatic cognitive-workflow optimization;
- project move, extended benchmark metrics, and general governance automation;
- remote provider routes and broader network-security claims;
- automatic worktree creation, agent Git mutation, and automatic publication.

Unsupported mechanisms are denied or reported unsupported; deferral never authorizes executing
them without their protection.

## 7. Self-consistency check

| Check | Result |
| --- | --- |
| Active V0 requirements map to acceptance criteria | PASS — FR-V0 groups map to SC-V0-001–SC-V0-013 and milestone tasks. |
| No deferred prerequisite blocks V0 | PASS — target-first, ordinary prompts, Git/checkpoint, validation/review, loop, CLI, and historical run have no calibration/focus/command prerequisite. |
| Supported-path safety not weakened | PASS — runtime identity, trusted startup, pre-dispatch authorization, current-turn attribution, no blind redispatch, controller Git, keeper preservation, and independent acceptance remain mandatory. |
| No circular dependency | PASS — V02 adapter precedes V04/V05; V03 generic Git/promotion precedes V04 real eligibility; V04 precedes V05; historical follows V05. |
| Target-first available before first useful maintenance run | PASS — V03 delivers it before the V04/V05 ordinary maintenance path. |
| S00/S01 acceptance preserved | PASS — code, tests, task markers, and provenance untouched; 18 accepted tasks remain. |
| Historical validation non-vacuous | PASS — real accepted starting state, approved contract/keepers, pinned nontrivial interval, authorized checkout, independent acceptance, selected profile. |
| No production/schema/test change by this revision | PASS — documentation artifacts only. |
