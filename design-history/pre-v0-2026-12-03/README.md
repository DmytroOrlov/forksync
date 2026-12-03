# ForkSync — archived pre-V0 design (2026-12-03)

**Historical reference only. Not active specification, instructions, implementation scope, or acceptance criteria.**

This archive preserves the complete design immediately before the lean V0 revision, including Constitution 1.0.0, the 240 original functional requirements, 20 success criteria, the 115-task inventory, the Plan, research, data model, quickstart, checklist, and all six contracts. The historical S00/S01 acceptance provenance is retained; archived design does not establish implementation or acceptance of unimplemented features.

The authoritative active documents remain in the repository's normal `.specify/` and `specs/001-autonomous-fork-maintenance/` paths. Never overwrite those with this archive. Do not include archived tasks in active Spec Kit execution or convergence. The current Constitution 2.0.0 remains authoritative.

## Where to look

| Area | Historical reference |
| --- | --- |
| Registered commands, shell-safe expansion, callbacks, focus, remote trust | `repository/specs/001-autonomous-fork-maintenance/contracts/runtime-adapter.md` |
| Advanced preparation, feasibility, proposals, assignment versions | `repository/specs/001-autonomous-fork-maintenance/contracts/evidence-assignment.md` |
| Capability measurement, transfer, comparative replay, target-aware lookahead | `repository/specs/001-autonomous-fork-maintenance/contracts/calibration.md` |
| CLI, profiles, project move, governance | `repository/specs/001-autonomous-fork-maintenance/contracts/operator-interface.md` |
| Git, checkpoint transactions, recovery | `repository/specs/001-autonomous-fork-maintenance/contracts/state-git-checkpoint.md` |
| Keeper preservation and acceptance | `repository/specs/001-autonomous-fork-maintenance/contracts/validation-acceptance.md` |
| Original schema, architecture and tasks | `repository/specs/001-autonomous-fork-maintenance/{data-model,plan,tasks,research,spec}.md` |

`v0-scope-revision.md` is the original revision/traceability record; it describes original task dispositions, not a future release commitment. Refer to the live version for any subsequent amendments.

## Extension policy

Revisit a deferred idea only when real maintenance experience or an explicit operator request establishes a need. Recheck the current architecture, runtime APIs, evidence, costs and Constitution before adopting it. Prefer the smallest extension solving the demonstrated problem. Do not restore the former compulsory workflow or all historical requirements as a package. Restrictions on Git mutations, worktrees, publication and trust are not relaxed by archiving. Target-first selection and independent batch/assignment controls already belong to V0 and are not deferred.

## Provenance

The 14 historical documents were recovered from `forksync-s01-close-s02-input-xdbxmitx.zip` and matched against the old Git blob prefixes in the operator's V0 revision diff. The full SHA-256 and Git blob SHA-1 values are recorded in `manifest.json`. The revision record was reconstructed from its addition hunk and matched its reported SHA-256. No Git operations were performed. This is a design archive, not a source-code or runtime-state backup.
