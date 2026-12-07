# ForkSync v0.1 architecture

Directed ForkSync is a small deterministic controller for autonomous fork
maintenance. It advances an accepted fork to a pinned upstream target, preserves
approved customizations, runs controller-owned validation and fresh independent
review, and accepts only an exact final-shaped candidate commit. When it cannot
establish a safe next step it reports an actionable HOLD.

This document describes the active v0.1 architecture (Stage A S1–S3). The
historical V0 proof of concept is archived under `design-history/` and is no
longer an active module.

## Scope and limits

- Python standard library, Git, SQLite and OpenCode V2 only.
- One active controller and one explicitly authorized checkout per run.
- No OS sandbox and no containment claim against malicious upstream code or
  dependencies. Repository content, model output and candidate-controlled
  configuration are untrusted input; missing trust or authority fails closed.
- No automatic worktrees, no push or publication, no provider reconstruction,
  no second database, no workflow framework, no generic command executor.

## Control flow

The primary path reads top to bottom in `maintenance.maintain`:

```text
verify operator inputs and acquire repository lock
reconcile existing pending effect or HOLD
onboard and accept initial checkpoint if necessary
pin supplied target and selected endpoint
prepare mechanical draft
assess feasibility with bounded relevant evidence
activate draft
perform coherent assignments in one implementation session
save attributable work and return closure-check feedback
perform optional independent slice review
create and adopt exact final-shaped candidate
validate and independently review it
repair within remaining budget, or promote exact candidate
preserve native records and report result
```

Stage A assesses the one operator-selected endpoint (and an optional later
ultimate target). It does not discover or select alternative endpoints; that is
Stage B.

## Module map

| Path | Responsibility |
| --- | --- |
| `src/forksync/cli.py` | Thin operator CLI: onboard, run, status, interrupt, resume, recover. Compact JSON outcomes and stable exit codes. |
| `src/forksync/maintenance.py` | The single-endpoint controller loop and native-turn orchestration. |
| `src/forksync/projects.py` | Onboarding identity: verify the accepted pair, freeze Contract/Keepers/Seams, validation authority and profile identity. |
| `src/forksync/selected_endpoint.py` | Selected-endpoint feasibility, planning prompt and mechanical interval verification. |
| `src/forksync/assignment_plan.py` | Coherent exact-path assignments and same-session feedback. |
| `src/forksync/git_evidence.py` | Bounded controller-owned Git evidence and narrowly structured evidence requests. |
| `src/forksync/candidate_validation.py` | Controller-run operator validation bound to the exact candidate. |
| `src/forksync/review.py` | Fresh independent review with strict structured findings. |
| `src/forksync/store.py` | Compact durable operational state, canonical repository lock and pending effects. |
| `src/forksync/git_engine.py` | Net-delta merge-tree/commit-tree engine and bounded byte-safe Git reads. |
| `src/forksync/outcomes.py` | Typed outcomes, HOLD, security and protocol violations. |
| `src/forksync/project_inputs.py` | Validated operator inputs: executable, profile, limits, knowledge manifest, validation authority. |
| `src/forksync/knowledge.py` | Approved Contract/Keepers/Seams loading and identity. |
| `src/forksync/runtime/native.py` | Native OpenCode process boundary: executable identity, owned server, authenticated HTTP. |
| `src/forksync/runtime/authority.py` | Trusted profile, pre-dispatch authorization and role permissions. |
| `src/forksync/runtime/session.py` | Protected session protocol, current-turn attribution and quiescence. |

## Durable state

Git owns source and draft snapshots; SQLite (`store.py`) owns only operational
state: project authority and accepted checkpoint, run/target/endpoint attempts,
retained provisional anchors, assignment and native-turn identity, obligations,
findings, progress, exact candidates and evidence, and one outstanding pending
external effect. There is no second database and no PoC schema migration.

One canonical repository OS lock (`RepositoryLock`) serializes mutation and
records a verifiable owner identity (PID, process start, executable realpath) so
an interrupt can signal only the verified active controller.

## Native execution boundary

OpenCode exclusively owns providers, credentials, model definitions, inference,
session context and compaction. ForkSync selects the approved provider/model/
variant and trusted agents, authorizes runtime/profile identity, role and
permissions before inference, and verifies current-turn attribution. One
implementation session is reused across assignments with replaced exact
permissions; independent slice and final reviews use fresh read-only sessions.

Each protected native turn is a single pending effect: the exact prompt intent is
persisted before dispatch, the actual observation is recorded, and the effect
completes only after quiescence and workspace attribution are established. A
missing acknowledgement is never permission to resend.

## Acceptance

Acceptance requires the exact candidate, controller validation, fresh independent
review, preserved keeper obligations, complete evidence and promotion
compare-and-swap. The approved Contract, keeper obligations, validation authority
and profile identities are frozen independently of the mutable candidate. Initial
acceptance of an imported fork and ordinary migration acceptance share the same
mechanism; the initial subject is the imported fork commit accepted in place, and
is not required to carry the migration candidate's sole-parent topology.

## CLI

```sh
# Register a project with its frozen acceptance authority.
forksync onboard --checkout /path/to/checkout --inputs project.json \
  --profile profile.json --project-id prj_demo \
  --upstream <accepted-upstream-sha> --fork <accepted-fork-sha> --branch main

# Run directed single-endpoint maintenance to the selected endpoint.
forksync run --checkout /path/to/checkout --inputs project.json \
  --profile profile.json --project-id prj_demo \
  --upstream <accepted-upstream-sha> --fork <accepted-fork-sha> \
  --endpoint <selected-endpoint-sha> --target <ultimate-target-sha> \
  --slice-review --evidence-dir /private/evidence

# Report actionable state without database inspection.
forksync status --project-id prj_demo

# Signal the verified active controller, resume, or reconcile a pending effect.
forksync interrupt --checkout /path/to/checkout
forksync resume  --checkout /path/to/checkout --inputs project.json --profile profile.json \
  --project-id prj_demo --upstream <sha> --fork <sha> --endpoint <sha>
forksync recover --checkout /path/to/checkout
```

Outcomes distinguish `target_reached`, `partial`, `failed` and `hold` with stable
exit codes. See `docs/configuration.md` for the explicit authority inputs.
