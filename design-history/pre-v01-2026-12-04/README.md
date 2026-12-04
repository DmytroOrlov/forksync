# ForkSync — archived V0 specification and planning artifacts (2026-12-04)

**Historical reference only. Not active specification, instructions, implementation scope, or acceptance criteria.**

This archive preserves the V0 product contract and its associated planning artifacts immediately
before the v0.1 proposal. The archived files are byte-for-byte copies of the documents that were
active under Constitution 2.0.0. Their original content, checked task history, acceptance
provenance, and historical status are preserved. They are not rewritten, reset, or reinterpreted
by the v0.1 proposal.

The replacement v0.1 specification and architecture plan live in the normal feature directory:
`specs/001-autonomous-fork-maintenance/`. The v0.1 documents are proposals pending operator
approval, not implementation authorization.

## What remains authoritative

- `.specify/memory/constitution.md` — Constitution 2.0.0, retained without amendment. The v0.1
  design does not create a genuine contradiction with its principles.
- The existing evidence directories under `evidence/` — historical acceptance and verification
  evidence. Do not rewrite or replace them.
- `design-history/pre-v0-2026-12-03/` — the earlier pre-V0 extended-design archive. Preserve it
  unchanged.
- S00 (T001–T013) and S01 (T046–T050) acceptance under Constitution 1.0.0. Their task markers,
  code, tests, evidence, and provenance remain valid under that version. Archived V0 planning
  text does not retroactively reinterpret them.
- The working V0 proof-of-concept source and tests under `src/` and `tests/`. They are historical
  engineering evidence and a source of selectively proven mechanisms, not the v0.1 architecture.

## What this archive supersedes

The archived V0 contract, plan, tasks, data model, research, quickstart, contracts, checklist, and
scope-revision record are historical. Their obligations are not active v0.1 requirements. This
includes the V0 genuine-rebase requirements FR-V0-013 and FR-V0-041, which the v0.1 net-delta
strategy replaces.

The archive also records the design state that the v0.1 implementation must not inherit:

- the approximately 20,575-line proof-of-concept and its 32-table state model;
- genuine-rebase integration machinery;
- synthetic command discovery and projection;
- provider reconstruction and configuration projection;
- capability calibration configuration and replay machinery;
- redundant persistence adapters and the experimental schema.

The PoC source remains in place until a later authorized implementation change. The experimental
PoC database is not a v0.1 migration input. Preserve its evidence separately; do not import or
mutate it merely to bootstrap v0.1.

## Where to look

| Area | Archived reference |
| --- | --- |
| V0 product contract and success criteria | `repository/specs/001-autonomous-fork-maintenance/spec.md` |
| V0 architecture and milestones | `repository/specs/001-autonomous-fork-maintenance/plan.md` |
| V0 task inventory and S00/S01 acceptance history | `repository/specs/001-autonomous-fork-maintenance/tasks.md` |
| V0 schema and entities | `repository/specs/001-autonomous-fork-maintenance/data-model.md` |
| V0 research, quickstart, and requirement checklist | `repository/specs/001-autonomous-fork-maintenance/{research,quickstart}.md`, `checklists/requirements.md` |
| Git, checkpoint, recovery, runtime, assignment, validation, calibration contracts | `repository/specs/001-autonomous-fork-maintenance/contracts/` |
| V0 scope revision and original-task disposition | `repository/specs/001-autonomous-fork-maintenance/v0-scope-revision.md` |

## Archive provenance

`manifest.json` records the exact archived paths, original repository paths, sizes, SHA-256
digests, and Git blob SHA-1 identities. The source commit is recorded there as well. Copies were
verified byte-for-byte before the live V0 documents were replaced. No Git mutation was performed
to create this archive.

Do not include this archive in active Spec Kit execution, task completion, Analyze, Convergence,
or v0.1 acceptance. Revisit an archived mechanism only through current evidence and an explicit
operator decision; archival is not restoration.
