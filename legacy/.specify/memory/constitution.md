# ForkSync Constitution

Active v0.2 charter. Historical constitutions, experiments and superseded implementation requirements are evidence, not current requirements.

## Core Principles

### I. Working Product, Proportionate Engineering

Prefer the simplest complete working maintenance path. Choose the largest coherent development slice the selected development model can complete, with planning and review proportional to risk. Reuse mechanisms at their demonstrated boundaries and retain behavioral guarantees, not their incidental implementation. Do not add or retain machinery unless it addresses an observed material product problem or a necessary mechanical invariant that cannot be enforced more simply. A conceivable failure, an old requirement, an elaborate synthetic test or an independent review recommendation does not establish practical need. If repeated corrections compensate for an unsuitable assumption or grow complexity without solving the underlying problem, reconsider and remove the assumption rather than add another compensating mechanism. Do not restore legacy orchestration, add speculative roles, routing, abstractions or mandatory research stages. Use meaningful names and explain critical ownership, invariants and persistence ordering. Stop controller development when the minimal directed path is operational; further expansion requires observed material need from actual use.

### II. Authoritative Owners and Protected Inputs

The operator owns scope, baseline, endpoint, runtime/model selection, budgets, behavioral and validation authority, and permission to advance a destination. The maintained project owns its native engineering and validation procedures. The controller owns deterministic invocation, actual execution evidence, identity, state, checkpoints and ref mutations. IMPLEMENT owns engineering; independent ACCEPT owns semantic assessment, including failure attribution, coverage sufficiency and equivalence. Keep project integration a thin configurable interface: invoke the approved entrypoint and retain its existing native evidence. Do not make a project's private implementation, test framework or specialized ForkSync protocol part of the controller contract. Agents must not redefine frozen obligations, mutate controller records or acquire promotion authority. Protect exact inputs and reconcile mutations; do not claim OS containment from permissions or hashes.

### III. Durable, Attributable Effects

Use one canonical repository lock and at most one unresolved controller external-effect intent per repository. Persist intent before the effect and reconcile the actual outcome before issuing a dependent effect. Preserve exact before/after identities and prior evidence. A lost acknowledgement, timeout, interruption acknowledgement or native success status is not proof of a completed semantic operation or a quiescent writer. Unknown writes or external effects block replay, rollback and promotion. Never erase unknown work. Normal and recovery paths must share mandatory gates.

### IV. Evidence Before Acceptance

Preserve required fork and legitimate upstream behavior and decisive positive/negative assertions. Use project-native validation and exact source/runtime/authority attribution. A green count, model summary, intermediate PASS, plan-only turn or stale verdict is not acceptance. Retain actual exits, native evidence, known missing/skipped execution and evidence limitations. Independent ACCEPT must explicitly account for observed failures and material gaps against applicable reference evidence and frozen policy. No automatic inherited-failure waiver, blacklist expansion or weakening of mandatory behavior. Missing execution, lost exit and unresolved writers cannot be waived. Machine proof that a reviewer enumerated every failing test is not required: Python enforces mechanical evidence identity, completion, permission and finality, not the completeness or truth of semantic reasoning.

### V. Exact Final Result and Safe Continuation

Only the controller may advance the authorized local destination, using compare-and-swap against its expected prior tip after independent final acceptance of the exact shaped result and complete applicable evidence. Changed material premises invalidate affected evidence. Maintain recoverable source checkpoints and immutable execution history separately from user-facing history. Record cumulative consumption across retries, resets and authorized fallback. Do not silently lose work, replay ambiguous effects, or publish remotely without authority.

## Development and quality gates

Use Spec Kit to record requirements, invariants, a concise design and decisive behavioral scenarios, not to preserve superseded decisions. Prefer existing native Git/OpenCode interfaces and the standard library. Test critical changed paths through actual public controller operations, including negative and restart cases. Replace obsolete implementation-specific assertions when retiring a mechanism; preserve the underlying guarantee and historical evidence. Run proportionate targeted checks and one applicable final regression gate; reuse sufficient unchanged evidence. Do not repeatedly re-run suites, repair unrelated legacy failures, change historical pins, or demand new evidence merely to make aggregate counts or task markers green. A material blocker is a bounded HOLD with preserved work and evidence, not an instruction for indefinite repair. Synthetic fixtures cannot prove real usefulness; demonstrate the next wanted migration and measure total operator and model effort. Do not add compliance tooling or a new reporting process to enforce these principles.

## Governance

Active approved specifications and the operator-approved v0.2 design define scope subject to this Constitution. Retire incompatible active requirements and their dependent tests together; keep original historical evidence unchanged. Historical experiments inform engineering but do not authorize implementation or establish future reliability. Change these principles only with explicit operator approval and a compatibility rationale. This charter alone does not authorize a migration, remote publication or packaged release.

**Version**: 1.1.0 | **Ratified**: Pending operator adoption | **Last Amended**: 2026-12-11
