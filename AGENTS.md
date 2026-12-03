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

The active Constitution and V0 specification are authoritative for implementation. Flag material errors and conflicts rather than silently overriding requirements.

Extended historical architecture is indexed at design-history/pre-v0-2026-12-03/README.md. Consult it for a concrete extension, not as mandatory implementation debt.

Do not introduce a readability gate, naming checker, or additional framework solely to enforce these guidelines.
