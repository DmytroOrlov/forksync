# ForkSync Constitution

<!--
Sync Impact Report
Version change: 1.0.0 -> 2.0.0 (MAJOR)
Modified principles:
  II. Evidence Before Implementation
  III. Capability-Proportionate Engineering
Modified sections:
  Development Workflow and Quality Gates (Implement step; Maintenance workflow)
  Definitions and Interpretation (Implementation agent)
Added principles/sections: none
Removed principles/sections: none
Reason: Operator-authorized V0 product-contract and governance revision. The prior text made
separate planning, exact edit maps, preimplemented first edits, and a strong counterfactual
preparation chain unconditional. That is backward-incompatible with the authorized simpler
default workflow, so the major version applies under the existing policy.
What changed: Principle II now requires evidence-grounded assignments with sufficient scope,
access, invariants, validations, and acceptance criteria, and permits the implementation agent
to investigate source and select the engineering solution in the same session. Additional
planning, independent feasibility reasoning, exact source inlining, complete edit maps, and
prepared first edits are risk-based options, not mandatory stages or separate model calls.
Principle III makes the simple sufficient workflow the default and requires a concrete reason
for additional cognitive scaffolding. The Terra Low reference model is removed as a workflow
requirement and retained only as a historical calibration reference.
What did not change: human product authority; deterministic Git and acceptance authority;
fail-closed security; transactional integrity and recovery; independent assertion-preserving
acceptance; bounded autonomy; honest evidence; simplicity; the same-configured-model objective;
and the prohibition on requiring a stronger coordinator.
Historical acceptance: S00 (T001-T013) and S01 (T046-T050) were accepted under Constitution
1.0.0. Their acceptance records, task markers, and evidence retain that provenance and are not
retroactively reinterpreted under 2.0.0.
Artifact impact: the active feature specification, plan, tasks, data model, research,
quickstart, requirement checklist, and applicable contracts are revised coherently for V0.
Template synchronization: no template edits were required. The governance templates resolve
the constitution at runtime and contain no hardcoded principle names or conflicting version
references.
Follow-up TODOs: none. No Spec Kit command, reviewer, or implementation session is launched by
this amendment.
-->

## Core Principles

### I. Product Contract Sovereignty

Human-approved product requirements, observable behavior, security guarantees, and
explicit exceptions are the authoritative product contract. Architecture, implementation
details, and integration mechanisms MUST be derived from technical evidence and MAY evolve
independently, provided the product contract is unchanged.

**Compliance criteria**:
- Only a human operator or human product owner MAY approve or change the product contract.
- A change that alters a requirement, observable behavior, security guarantee, mandatory
  assertion, or approved exception MUST have explicit human authorization and an updated
  contract before implementation.
- Agents and automated orchestration MUST NOT silently weaken, reinterpret, defer, or
  delete a product requirement, mandatory assertion, or security guarantee.
- Engineering decisions that preserve the contract MAY be made autonomously when supported
  by evidence and recorded in the implementation plan or a decision record.
- Product decisions and engineering decisions MUST be classified explicitly. When
  classification is unclear, the agent MUST first perform bounded evidence acquisition and
  technical reasoning. Classification escalation MUST occur only if a genuine product
  decision or material unresolved ambiguity remains after that bounded investigation. An
  agent MUST NOT resolve a product contradiction by silently changing or weakening the
  contract.
- A conflict between the product contract and technical convenience MUST be resolved in
  favor of the contract. If the contract is infeasible, the affected work enters HOLD and
  a human decides.
- Every requirement in the product contract MUST map to at least one acceptance assertion
  or to an explicitly approved non-testable exception.

**Rationale**: ForkSync operates autonomously across repositories. Without a stable,
human-owned statement of intended behavior, autonomous optimization can silently redefine
correctness.

**Evidence**: Approved contract and specification references; decision records
distinguishing product from engineering choices; requirement-to-assertion traceability;
change history showing human authorization for contract changes.

### II. Evidence Before Implementation

Technical decisions MUST be grounded in actual source code, verified APIs, relevant runtime
behavior, or other reproducible evidence. A hypothesis MUST NOT be presented as established
evidence.

**Compliance criteria**:
- The controller MUST establish the authorized repository, target, scope, product invariants,
  execution authority, relevant available evidence, and acceptance criteria before
  implementation.
- An implementation assignment MUST contain enough information and access to perform its
  authorized work without relying on hidden conversations or assumptions.
- A capable implementation agent MAY investigate relevant source code, select an engineering
  solution, and implement it within that established scope in the same session.
- Separate planning, independent feasibility reasoning, exact source inlining, complete edit
  maps, and prepared first edits MAY be used when material uncertainty, complexity, risk, or
  observed model limitations justify them. They MUST NOT be unconditional stages or mandatory
  separate model calls.
- Known sufficient evidence MUST be reused. Mechanical changes SHOULD use direct deterministic
  operations where appropriate.
- A concrete contradiction, failed edit, compilation error, failed test, or missing API MAY be
  investigated and resolved within the authorized scope, with the new evidence and decision
  recorded, without another coordinator session or a rewritten assignment.
- If new evidence invalidates an established architectural decision, changes the authorized
  scope, threatens a product invariant, or changes acceptance criteria, the work MUST return to
  bounded replanning and an updated assignment.
- Unresolved product decisions, unauthorized scope expansion, material security uncertainty,
  and changes to mandatory product invariants MUST remain blocking.
- Evidence records MUST identify the command or source, working directory, relevant runtime and
  dependency versions, source revision, observed output, and date.

**Rationale**: Evidence-grounded decisions remain necessary because autonomous changes are
unsafe when justified by assumption. The amount of advance preparation is a risk-based choice,
not a mandatory pipeline. A sufficient assignment plus permitted same-session investigation
lets a capable agent act without hidden context, while unresolved product, security, and scope
questions still stop the work.

**Evidence**: Research and discovery artifacts; cited source and API evidence; assignments
showing authorized scope, access, invariants, validation, and acceptance criteria; reproducible
command logs; records of assumption-invalidating investigations and any revised assignment.

### III. Capability-Proportionate Engineering

Planning, evidence acquisition, implementation, and review MUST be scaled to the complexity
and risk of the work.

**Compliance criteria**:
- The default workflow MUST be the simplest sufficient workflow: an evidence-grounded
  assignment, implementation, validation, and independent review.
- Additional planning, decomposition, independent feasibility checking, prepared edits, extra
  model sessions, or other cognitive scaffolding MUST have a concrete justification such as
  material uncertainty, complexity, risk, a security boundary, or an observed model limitation.
  More stages, model calls, prompt length, or checks are not evidence of better capability.
- Work SHOULD be organized as the largest coherent implementation slice the configured model
  can complete reliably, because smaller slices multiply review overhead without necessarily
  reducing risk.
- Oversized assignments and excessive fragmentation into microsteps with redundant reviews
  MUST both be avoided.
- Execution profiles are operator-selected and configurable. A development fixture or
  historical calibration reference is not a product default, required runtime identity, or
  numerical intelligence threshold.
- The complete workflow MUST be able to operate using the same configured model across all
  model-based roles without requiring a stronger coordinator.
- Model, reasoning-variant, agent, or provider substitution MUST NOT occur silently. The
  authorized execution profile MUST remain the executed profile.
- Upstream batch and implementation-assignment workload scales MUST remain independent. A
  reduction or failure in one MUST NOT automatically reduce the other.
- Model capability MUST be established from measured engineering outcomes, not assumed from
  public benchmark scores or model names.
- Engineering capability MUST be distinguished from execution inefficiency, procrastination,
  and infrastructure failure when diagnosing outcomes.
- Workload adaptation MUST use measurable signals. Arbitrary execution-count or token
  ceilings MUST NOT substitute for measurement. Configurable hard limits on execution time,
  tokens, cost, retries, and total resource consumption remain legitimate safety and
  termination controls; such limits MUST NOT be misrepresented as measured engineering
  capability.
- Runtime identities, specific algorithms, and benchmark scores used during development
  MUST NOT become immutable architectural requirements.
- A stronger model MUST NOT be required to compensate for inadequate orchestration or
  assignment information.

**Rationale**: Capability assumptions drive slice size, review depth, and escalation policy.
Treating benchmark scores, arbitrary limits, or elaborate preparation pipelines as capability
evidence produces wasted review or unreliable execution. A simple sufficient workflow is the
default; scaffolding is added when a concrete reason exists.

**Evidence**: Slice-size decisions with rationale; measured outcome records; failure
classifications; justification for any additional planning or checking; adaptation decisions
tied to observed metrics; escalations showing orchestration defects were addressed before model
substitution.

### IV. Deterministic Authority and Bounded Autonomy

In the operational system, deterministic program logic MUST own orchestration state,
transaction boundaries, authorization, Git mutations, validation execution, and checkpoint
acceptance. During initial development, before the ForkSync controller exists, the human
operator and trusted deterministic scripts MAY perform these responsibilities under the same
authorization, evidence, Git, and acceptance rules. The completed ForkSync product MUST
perform ordinary maintenance autonomously. The bootstrap arrangement MUST be retired when
the controller is implemented and validated and MUST NOT become a permanent manual
dependency or an operational acceptance exemption.

**Compliance criteria**:
- Models MAY perform bounded engineering reasoning, planning, implementation, and review.
- Models MUST NOT have unrestricted authority over orchestration state or acceptance
  decisions.
- Every automated loop MUST define explicit progress criteria, recovery strategies, and
  bounded termination conditions before it starts. These conditions MAY include
  configurable hard limits on execution time, tokens, cost, retries, and total resource
  consumption; such limits are safety controls and MUST NOT be treated as capability
  measurements.
- Ordinary successful operation MUST NOT require repeated human confirmation.
- Human escalation MUST be limited to genuine product decisions, material unresolved
  contradictions that survive bounded investigation, missing mandatory infrastructure, or
  exhausted recovery strategies.
- Autonomous operation MUST NOT be confused with unrestricted execution authority. Every
  model action MUST remain within a controller-enforced scope.

**Rationale**: Separating deterministic authority from model reasoning prevents a plausible
model output from becoming an unverified state transition or repository mutation.

**Evidence**: Controller state-machine definitions; authorization checks; loop
configurations with progress and termination criteria; escalation records; audit logs
showing model actions bounded by controller policy.

### V. Fail-Closed Security and Explicit Trust Boundaries

All supported remote model communication MUST use the authorized execution runtime and its
verified network trust policy.

**Compliance criteria**:
- Certificate verification MUST NOT be silently bypassed.
- Trust policies MUST NOT be silently substituted.
- Inference backends and models MUST NOT be silently switched or downgraded to unauthorized
  alternatives.
- Execution infrastructure, trusted configuration, product contracts, and acceptance
  evidence MUST remain independent of mutable migration candidates.
- Credentials and sensitive execution data MUST be protected from accidental disclosure in
  logs, prompts, artifacts, and model output.
- Repository content, upstream changes, model outputs, and candidate-controlled
  configuration MUST be treated as potentially untrusted input.
- Application-level permissions MUST NOT be represented as a complete operating-system
  security sandbox.
- Security-sensitive assumptions MUST have executable positive and negative controls.
- A security control that cannot establish its required trust state MUST fail closed and
  stop the affected operation.

**Rationale**: ForkSync ingests untrusted repository content and executes autonomous model
work. Silent trust fallback would turn a convenience mechanism into an uncontrolled security
boundary.

**Evidence**: Runtime and trust-policy configuration; tests proving unauthorized endpoints,
models, and certificate bypasses are rejected; secret-handling tests; isolation boundaries;
threat-model documentation stating residual risk; negative controls for every claimed
security guarantee.

### VI. Transactional Integrity and Recoverability

Every accepted checkpoint MUST identify the exact accepted source state, applicable product
contracts, and validation evidence.

**Compliance criteria**:
- External operations MUST be recoverable across interruption, process failure, and machine
  restart.
- Operations MUST be classified as intended, started, accepted, completed, failed, or
  ambiguous.
- An operation whose previous outcome is unknown MUST NOT be blindly replayed. It MUST be
  reconciled first.
- Recoverable accepted states MUST be preserved.
- Unauthorized destructive or unrelated repository mutations MUST be prevented.
- Coding agents MUST NOT perform Git staging, commits, rebases, resets, checkout, branch
  changes, worktree creation, or reference mutations.
- Independent review agents MUST NOT invoke Git or scripts that invoke Git.
- Authorized Git mutations MUST be performed only by the deterministic controller or, during
  initial development, by the human operator or trusted deterministic scripts acting as the
  controller, under an explicitly operator-approved policy.
- Checkpoints and acceptance evidence MUST be durably recorded before dependent operations
  proceed.

**Rationale**: Fork maintenance spans long-running external operations and multiple
candidates. Without durable transaction semantics, interruption can corrupt state or replay
an operation with unknown side effects.

**Evidence**: Checkpoint schema including source and contract identities; durable operation
journal; idempotency and reconciliation tests; controller-only Git policy; agent sandbox
tests denying Git mutation; crash-recovery tests; audit trail of destructive-operation
authorization.

### VII. Independent, Assertion-Preserving Acceptance

Passing tests, completed assistant turns, checked task boxes, and model-generated PASS
statements are insufficient acceptance evidence by themselves.

**Compliance criteria**:
- Acceptance MUST verify actual behavior, production code, mandatory positive and negative
  assertions, genuine exit codes, and exact candidate identity.
- Historical assertions MUST NOT be weakened, removed, or replaced with semantically weaker
  coverage.
- Independent acceptance MUST use a fresh review context separate from the implementation
  context.
- A failed requirement MUST return the affected scope to HOLD.
- Targeted HOLD closure reviews MUST examine changed evidence and unresolved findings
  without unnecessarily repeating the entire initial review.
- Evidence MAY be reused, including across different candidates, only when its
  applicability remains established for the relevant source closure, dependencies, product
  contract, assertions, runtime assumptions, and validation environment. Explicit
  applicability evidence MUST be recorded, and evidence whose premises change MUST be
  invalidated for the affected scope.
- Missing mandatory evidence MUST remain explicitly unproven. It MUST NOT be inferred from
  unrelated passing checks.
- Acceptance records MUST distinguish verified behavior from claimed or unexecuted behavior.

**Rationale**: Models can produce plausible completion claims. Independent evidence whose
applicability to the candidate and affected scope is established is the only reliable basis
for accepting autonomous work.

**Evidence**: Acceptance records with candidate hashes and contract versions; command,
working-directory, and exit-code records; assertion-integrity diff checks; reviewer context
identifiers distinct from the implementer; HOLD register with findings and targeted closure
evidence; explicit list of unproven evidence.

### VIII. Simplicity, Separation of Concerns, and Portability

ForkSync MUST prefer existing proven mechanisms, minimal dependencies, and straightforward
implementations over speculative frameworks and abstractions.

**Compliance criteria**:
- The orchestration core MUST remain independent of particular maintained repositories,
  programming languages, build systems, and coding-model providers.
- Stable product requirements, mutable architecture mappings, execution adapters, validation
  profiles, and durable operational state MUST be separated.
- Duplicate authoritative owners, competing state machines, and unnecessary infrastructure
  MUST be avoided.
- The Python standard library SHOULD be used when it satisfies actual requirements, because
  it minimizes dependency and supply-chain surface.
- Additional dependencies and abstractions MUST have a concrete demonstrated benefit.
- Temporary development fixtures, machine-specific paths, and current upstream architecture
  MUST NOT be hardcoded into permanent product design.

**Rationale**: ForkSync must remain operable across heterogeneous upstream projects and
model providers. Accidental coupling makes the tool brittle and raises maintenance cost.

**Evidence**: Dependency decision records; architecture boundary checks; provider and
repository abstraction tests; portability validation on supported environments; review
findings confirming no hardcoded fixtures or machine paths.

### IX. Honest Measurement and Reproducibility

Measurement MUST reflect actual accepted engineering outcomes rather than model
self-assessments.

**Compliance criteria**:
- Reproducible evidence MUST be preserved for commands, working directories, runtime
  identities, source identities, exit codes, relevant logs, validation results, and
  limitations.
- Observed results MUST be distinguished from estimates, hypotheses, and unexecuted
  obligations.
- Failures, blocked validation, uncertain outcomes, and unsupported environments MUST be
  reported explicitly.
- Acceptance evidence MUST NOT be manufactured, and unsuccessful execution MUST NOT be
  concealed.
- Optimization MUST target total accepted engineering progress, recurring maintenance cost,
  and required human intervention rather than isolated token counts or agent-execution
  counts.
- Metric definitions and data-collection methods MUST be documented and stable enough to
  compare outcomes over time.

**Rationale**: Autonomous engineering fails dangerously when progress is measured by
activity or self-report. Reproducible outcome evidence is the basis for capability
assessment and process improvement.

**Evidence**: Metric definitions; evidence bundles; classification of claims as observed,
estimated, or unexecuted; failure and limitation reports; trend records tied to accepted
outcomes; audit samples verifying reported evidence against raw logs.

### X. Specification-Driven Governance

ForkSync MUST use Spec Kit to maintain coherent product specifications, architecture plans,
implementation tasks, and acceptance records.

**Compliance criteria**:
- The constitution MUST be limited to durable engineering principles.
- Product-specific requirements MUST live in feature specifications.
- Architecture choices MUST live in plans.
- Implementation details MUST live in tasks and code.
- Every applicable Spec Kit governance gate MUST be evaluated, including Clarify, Analyze,
  independent slice review, targeted HOLD closure, and final Convergence.
- Explicit exceptions and waivers MUST require human authorization.
- Routine gate progression and evidence reuse MAY be automated under approved policy.
- A complete feature-development workflow MUST NOT be repeated for ordinary maintenance when
  a narrower contract-preserving workflow is sufficient.
- Governance artifacts MUST reference the constitution version under which they were
  produced.

**Rationale**: Stable governance and versioned specifications keep product intent, technical
decisions, and acceptance evidence traceable as the system evolves.

**Evidence**: Specification, plan, task, and acceptance records; gate results; waiver
register with human approvals; maintenance workflow definition; constitution-version
references in planning and acceptance artifacts.

## Definitions and Interpretation

- **Product contract**: The human-approved set of requirements, observable behavior,
  security guarantees, and explicit exceptions that defines acceptable product outcomes.
- **Candidate**: A specific source revision and associated artifacts proposed for acceptance.
- **Checkpoint**: A durable record binding an accepted source state to its applicable
  product contract and validation evidence.
- **Accepted state**: A candidate and evidence set admitted by the deterministic controller
  under the acceptance policy. Acceptance does not imply deployment or completion of future
  work.
- **HOLD**: A blocked state entered when a mandatory requirement, assertion, security
  guarantee, or evidence obligation is unmet or contradicted. Work in HOLD MUST NOT be
  reported as accepted.
- **Evidence**: Reproducible observations such as command output, exit codes, source
  identities, runtime identities, logs, test results, and reviewed code state. Assertions,
  estimates, and model claims are not evidence unless independently verified.
- **Implementation agent**: The model or agent that performs an authorized coding assignment
  within established scope and does not hold acceptance authority.
- **Independent review agent**: A review context that did not perform the implementation
  under review and does not invoke Git.
- **Deterministic controller**: The non-model role that owns orchestration state,
  authorization, Git mutations, validation execution, and checkpoint acceptance. It is
  normally performed by deterministic program logic. During initial development, the human
  operator and trusted deterministic scripts MAY perform the role under the same rules; this
  is a temporary bootstrap arrangement, not the eventual operational architecture.
- **Authorized execution runtime**: The execution environment and network trust policy
  approved for remote model communication.
- **Convergence**: The final Spec Kit gate that verifies current behavior and evidence
  against the specification, plan, tasks, and constitution.
- **Waiver**: A human-authorized, scoped, and recorded exception to a specific governance
  requirement. A waiver does not silently amend the product contract or this constitution.

## Development Workflow and Quality Gates

ForkSync uses the Spec Kit artifact chain in this governance order:
Constitution → Specify → Clarify → Plan → Tasks → Analyze → Implement →
Independent slice review → Targeted HOLD closure when required → Final Convergence. Each
artifact MUST be versioned and traceable to the candidate it describes.

### Required gate sequence

1. **Specify**: Capture the product contract without architectural prescription.
2. **Clarify**: Resolve ambiguities with a human. Unresolved product decisions block
   planning.
3. **Plan**: Include a Constitution Check covering every applicable principle. A violation
   MUST be removed or covered by a human-authorized waiver. Complexity Tracking documents a
   violation; it does not authorize one.
4. **Tasks**: Map every task to requirements and acceptance assertions, including negative
   tests. No task may authorize contract changes or agent-performed Git mutations. The
   completed task inventory is the input to Analyze.
5. **Analyze**: Evaluate the specification, plan, and completed task inventory before
   implementation authorization. Check cross-artifact consistency. Constitution conflicts
   are critical.
6. **Implement**: Use a proportionate, self-contained assignment containing the authorized
   scope, relevant evidence or source access, product invariants, execution authority,
   validation commands, and acceptance criteria. The implementation agent MAY investigate
   relevant source and choose the engineering solution within that scope. Additional planning,
   independent feasibility reasoning, exact source inlining, edit maps, and prepared edits are
   used only when justified. Broad discovery unrelated to the authorized work is not repeated.
7. **Independent slice review**: Use a fresh review context and verify actual behavior,
   assertions, and candidate identity.
8. **Targeted HOLD closure when required**: Review changed evidence and unresolved findings
   only. Scope that still fails remains in HOLD.
9. **Final Convergence**: Verify all requirements and mandatory evidence. No mandatory
   evidence may remain unproven.

### Development bootstrap

During initial development, ForkSync itself does not yet exist. The human operator and
trusted deterministic scripts MAY temporarily perform deterministic-controller
responsibilities under the same authorization, evidence, Git mutation, and acceptance
principles. This provision is a development-time governance arrangement, not the eventual
operational workflow. The completed ForkSync product MUST perform ordinary maintenance
autonomously. The bootstrap provision MUST be retired when the controller is implemented and
validated and MUST NOT become a permanent manual dependency or an operational acceptance
exemption.

### Evidence and gate results

- Every gate MUST record its inputs, outputs, candidate identity, commands, working
  directories, exit codes, reviewer identity or context, result, and limitations.
- A PASS result MUST come from the gate's verification logic or an independent reviewer, not
  from the implementing model.
- Unproven evidence MUST be reported as unproven, never as passing.
- Evidence MAY carry forward to a different candidate when the relevant source closure,
  dependencies, product contract, assertions, runtime assumptions, and validation
  environment remain applicable. Reuse MUST record explicit applicability evidence.
  Evidence MUST be invalidated for the affected scope when its premises change. Unrelated
  validations MUST NOT be required solely because the global candidate SHA changed.

### Maintenance workflow

- Ordinary maintenance that preserves the product contract MAY use a narrower workflow:
  change request, impact classification, proportionate self-contained assignment,
  implementation, validation, independent review, and acceptance. A separate planning
  session, exact edit map, or prepared first edit is not required unless a concrete reason
  justifies it.
- The narrower workflow MUST still enforce Principles II, IV, V, VI, VII, and IX.
- If maintenance changes product behavior, security guarantees, or mandatory assertions, it
  MUST return to the full specification workflow.

### Waivers and automation

- A waiver record MUST identify the principle, scope, justification, human approver, date,
  and review or expiry condition.
- Waivers are scoped exceptions by default. A permanent exception requires a constitution
  amendment.
- Routine gate progression and evidence reuse MAY be automated under approved policy.
- Automated progression MUST NOT grant waivers, change the product contract, or accept
  missing mandatory evidence.

## Governance

### Supremacy

This constitution governs how ForkSync work is performed. The human-approved product
contract governs what is built. The constitution takes precedence over conflicting
implementation convenience, agent preferences, and generated plans. If the constitution and
a product contract conflict irreconcilably, neither agents nor automated orchestration may
resolve the conflict; the affected work stops and a human decides whether to amend the
contract or the constitution.

### Amendment procedure

1. Obtain explicit human authorization.
2. Document the rationale, affected principles, and impact on specifications, plans,
   templates, tests, workflows, and acceptance records.
3. Select the semantic version increment defined below.
4. Update this constitution and all affected governance artifacts consistently.
5. Update the version and amendment date in the same change.
6. Communicate the amendment through the repository source of truth used by operators and
   agents.

### Versioning policy

- **MAJOR**: A backward-incompatible removal or redefinition of a principle or governance
  obligation.
- **MINOR**: A new principle or section, or materially expanded guidance.
- **PATCH**: A clarification, wording correction, typo fix, or other non-semantic
  refinement.
- The version line and dates MUST be updated with every amendment.

### Compliance review

- Every plan MUST include a Constitution Check with an explicit assessment of each
  applicable principle.
- Every independent review MUST verify the principles applicable to its scope.
- Every acceptance record MUST state the constitution version and identify any waiver.
- A violation of a MUST requirement is a critical finding and blocks acceptance.
- An unjustified violation, or a requirement that cannot be verified with available
  evidence, MUST place the affected scope in HOLD.
- Final Convergence MUST report the principles checked and every unresolved gap.
- Compliance evidence MUST be retained with the acceptance record so that later reviews can
  determine whether evidence reuse remains valid.

**Version**: 2.0.0 | **Ratified**: 2026-12-02 | **Last Amended**: 2026-12-03
