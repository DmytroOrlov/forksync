### Human-oriented engineering

- Prefer the simplest complete working product path.
- File, module, class, function, method, parameter and variable names must communicate domain meaning and architectural responsibility where applicable.
- Keep the primary product flow readable from top to bottom.
- Explain non-obvious primitive values, units, origins and constraints.
- Explain the meaning and order of composite type elements when the type annotation does not communicate them.
- For example, tuple[str, str] representing a rename means (old_path, new_path). A composite return value containing changed, deleted and renamed paths must identify each element.
- Use meaningful names and concise comments. Avoid unnecessary types, wrappers and abstractions.
- Make it clear in the code why critical invariants, authority checks and persistence ordering exist.
- Ensure protected operations cannot bypass mandatory checks.
- Prefer simpler enforcement of required invariants over unnecessary compensating mechanisms without weakening guarantees.
- Keep tests readable as behavioral scenarios. Preserve decisive assertions.
- Apply these rules to new and currently modified code. Avoid repository-wide readability refactors outside the scope of the task.

Do not introduce a readability gate, naming checker, or additional framework solely to enforce these guidelines.

### Authority and status

- `.specify/memory/constitution.md` (2.0.0) is the active engineering constitution. It is retained without amendment for v0.1.
- `specs/001-autonomous-fork-maintenance/spec.md` is the approved v0.1 product contract. It does not by itself authorize implementation, Analyze, inference, Git mutation, historical acceptance, or production-source changes.
- `specs/001-autonomous-fork-maintenance/plan.md` is the approved v0.1 architecture and control-flow plan.
- `specs/001-autonomous-fork-maintenance/tasks.md` is the generated v0.1 task checklist. Tasks generation was authorized; Analyze and implementation gates remain separate.
- `src/` and `tests/` are the working V0 proof of concept. They are historical engineering evidence and selective extraction sources, not the v0.1 architecture and not a database migration input.
- `docs/architecture.md` and `docs/configuration.md` document the historical V0 proof of concept, not the v0.1 architecture.
- The V0 specification and planning artifacts are archived at `design-history/pre-v01-2026-12-04/README.md`. They are historical, not active obligations. S00/S01 acceptance and the evidence directories retain their original status under Constitution 1.0.0.
- Do not modify production sources, perform Git mutations, launch inference, or begin implementation before Analyze and the applicable implementation gates authorize the work.
- Flag material errors and conflicts rather than silently overriding requirements.

### Historical design indexes

- Pre-V0 extended architecture: `design-history/pre-v0-2026-12-03/README.md`. Consult it for a concrete extension, not as mandatory implementation debt.
- Pre-v0.1 V0 contract and planning: `design-history/pre-v01-2026-12-04/README.md`. Historical reference only.
