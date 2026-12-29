- Follow the [Constitution](.specify/memory/constitution.md). Start from the [operator outcome](specs/001-directed-maintenance/spec.md#operator-outcome-and-first-use-boundary-2026-12-14). Distinguish approved scope from [limits and recovery goals inherited from a trial](design-history/forksync-decision-retrospective-2026-12-11.md#d16-experimental-measurements-became-incorrect-product-constraints--2026-12-13).
- For work on project preparation or validation, use the [prepared fork requirement](specs/001-directed-maintenance/spec.md#what-makes-a-fork-prepared). Keep the one-time preparation skill out of migration.
- Test the original user scenario and required guarantees. Explain critical invariants and write ordering.
- Run `unset TELEGRAM TELEGRAM_CHAT_ID` in each shell before any development command, including tests and CLI checks. Use dummy values only with a stubbed transport.
- Never pass or return `null` in Scala. Use `Option` for absence.
- In Scala, prefer `for` unless `flatMap` reads more naturally.
- Model domain decisions with immutable case classes and enums. Decode external data at the boundary. Keep raw JSON for opaque evidence and serialization.
- Use BIO typed errors for expected failures. Translate exceptions at interoperability boundaries. Preserve unexpected defects and interruption.
- Use Izumi BIO (`Concurrent2`, `Fork2`, `Temporal2`, `Primitives2`) for Scala concurrency. Do not use Java concurrency primitives. Use ZIO STM only when BIO primitives cannot coordinate the required atomic in-memory updates. Keep I/O outside transactions.
- Keep one executable source of truth for each decision,
  limit and invariant. Derive approval, execution, persistence
  and reporting from it.
- Make invalid domain states unrepresentable where practical.
  Avoid partial extraction unless totality is locally evident.
  Use explicit stable codes and transition semantics for
  persisted and public contracts. Never depend on enum
  ordinal or toString for business decisions or wire formats.
- Use distage to wire replaceable external dependencies and
  manage their lifecycles. Keep domain logic independent of
  infrastructure and transport representations.
- Write shared behavioral contract suites for applicable
  in-memory and production implementations using distage-testkit.
  Separate implementation selection from resource ownership
  (Scene.Managed / Scene.Provided). Test pure logic once and
  platform guarantees against real resources.
- Prefer deterministic fixtures and expecting, scripted or
  fail-if-called doubles. Assert observable outcomes and
  diagnostics. Assert call counts only when they are part
  of the contract. Preserve failure details in assertions.
