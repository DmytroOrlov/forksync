# ForkSync

ForkSync aims to make maintenance of software forks
economically practical through adaptive upstream integration
and model-assisted engineering.

## First update

Run ForkSync from the prepared fork. With the console command installed and the target available locally, the [December 17 OpenCode trial](specs/001-directed-maintenance/quickstart.md#opencode-ten-commit-trial) starts with an interactive plan.

```sh
cd ~/git/opencode
forksync directed run --target 2a8604c \
  --settings-source "$HOME/git/forksync-opencode" \
  --destination forksync/first-10
```

These options select the approved settings source and trial branch. Future updates keep the established destination. Inspect the baseline, destination, models, limits and scope before approval. Use `forksync directed status` to inspect work already in progress.

ForkSync prepares the inputs, obtains any missing baseline measurement, runs engineering and independent review, and advances a local branch only after acceptance. The operator can continue ordinary OpenCode work in other projects. Keep the maintenance checkout exclusive while work may still write.

## Current design

The [December 17 review](specs/001-directed-maintenance/research.md#first-update-verification-2026-12-17) supports starting the ten-commit trial. The real Mac run is still outstanding. Read the [recovery instructions](specs/001-directed-maintenance/quickstart.md#pre-batch-measurement-recovery-versus-batch-resume) if baseline measurement stops before a batch exists.

The earlier supervised checkout has its own history. Its last documented acceptance was `16d786e` on `c617e09`. The later attempt toward `978d8a8` remains on HOLD at `309b440` with F1 and F2 open in the [last recorded snapshot](specs/001-directed-maintenance/research.md#t031-bounded-implement-recovery-2026-12-16). Selecting its settings leaves that work untouched.

T031, SC-005 and SC-006 remain open. A small trial can establish operability. Substantial wanted work, independent acceptance and actual effort without routine coordinator intervention are still required to establish usefulness. Weekly updates and completion within roughly half a day are practical targets.

See the [living design](docs/v0.2-design.md), [active specification](specs/001-directed-maintenance/spec.md) and [coordinator retrospective](design-history/forksync-decision-retrospective-2026-12-11.md#the-coordinator-became-a-first-run-dependency-2026-12-17).

## Existing implementation

Retain the demonstrated thin Git/runtime/lock/receipt/recovery path. Correct mandatory experimental cutoffs, validation evolution and readiness in place; no second controller or research prerequisite. Historical implementations and tests remain reference evidence except for applicable reused guarantees.

## Design history

- [v0.1 design and acceptance records](design-history/pre-v02-2026-12-07/README.md)
- [V0 design archive](design-history/pre-v01-2026-12-04/README.md)
- [Original extended design](design-history/pre-v0-2026-12-03/README.md)

Historical designs and acceptance records are reference material,
not active requirements or implementation instructions.

Historical source revisions remain available in Git history.
