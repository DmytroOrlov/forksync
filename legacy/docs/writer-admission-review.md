# Writer admission experiment and archived review brief

The [incident investigation](writer-admission-2026-12-22.md) records the results of the [reference experiment](#reference-experiment). The [product review](../design-history/product-architecture-review-2026-12-22.md) assessed the recorded evidence. It did not run the experiments requested in the earlier brief. Follow the [roadmap](directed-roadmap.md) for current work.

<details>
<summary>Original review request for d6a26a96, retained for context</summary>

Act as an independent systems reviewer. Decide which change, if any, would justify a fresh operator-controlled migration. Challenge the incident diagnosis, the recovery proposal and the premise that new architecture would help. You may reject every proposal. Produce a decision with runnable evidence. You have no authority to change either maintained repository.

## Scope and working conditions

Use DmytroOrlov/forksync at `d6a26a96ac3d8b3523596f19c9ed2efadc350bf1`. Compare `946cf241486dd6f4d305ecc36a41e1547c6bc265`, which delivered a real update, and trace the relevant logic back to `3c41bed380777121c53c1cf75fc0f5b6df78dbbd`. Verify the pins. If a revision or a native environment is unavailable, identify the precise untested claim and continue with the remaining evidence. No private archive is required.

Work in disposable copies only. Respect AGENTS.md and the Constitution. In each shell unset TELEGRAM, TELEGRAM_CHAT_ID, FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG and FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT before development commands. No staging, commits, branches or pushes in maintained repositories. No live migration, paid provider, credential use, shared profile, original batch access, resume or process cleanup on the operator's machine. Local experiments may use temporary Git repositories, isolated SQLite, scripted actors and an isolated local OpenCode executable with a loopback provider. Leave existing product code and tests unchanged outside scratch copies.

The operator will restart from scratch after a meaningful correction. Preserve historical evidence and the ability to recover compatible existing work. No new OpenCode feature, service, endpoint, plugin, instrumentation requirement, custom receipt or fork-specific rule. Do not teach the model a solution to the next upstream change. The history requirement is generic. This fork selects exactly five ordered messages, including three features. Current FR-013 delivers one commit. Keep series implementation separate.

## First pass

Before reading the proposed remedies or comparing with the coordinator's conclusions, save a short prediction based on AGENTS.md, Constitution I–V, the directed specification including FR-006, FR-007, FR-009 and FR-015 through FR-017, and the source at the pinned revision. Record what would falsify each prediction. Treat the supplied reference experiment as another hypothesis. Design at least one independent oracle using actual outbound requests and raw observations. Keep your initial position in the report even if it changes.

The reported facts are these. A successful earlier run on `946cf241` sent five prompts with positive recorded admissions. On December 22 the operator approved a fresh directed run on `d6a26a96`, U0 `9b31adad77`, F0 `6bf8b54212`, E = T `e143468798`. That target differs from the v2.6.7 tag. The OpenCode build changed from `202612202307` to `202612221049`. The runtime used the operator's existing profile with a private server. A quiescence setting of 120 seconds applied. No model-turn, active-time or validation-count cap was configured. The process held after 18.054 seconds with DIRECTED_WRITER_ACTIVE and “the runtime reports another active writer”.

A mechanical draft existed at `7446979682`. The destination stayed at F0. The first IMPLEMENT intent was pending with sent=false, no admission, no acknowledgement, one charged turn, zero validations and no ACCEPT turns. The journal said awaiting dispatch. Metadata in the same database later showed another directory's session busy from 14:02:56.411 to 14:04:34.123 CET. Intent was recorded at 14:02:57.304 and HOLD at 14:02:57.859. The rejecting API payload was lost. Two samples about thirteen minutes later showed no owned messages, event sequence zero, no matching prompt, no owned jobs, inbox items or approvals, and four empty active inventories. Treat these as supplied observations. You cannot authenticate the archive or recover the missing response from them.

1. Define which resource the operator must keep exclusive. Distinguish a database holder, service-local activity, owned sessions and descendants, an actual checkout writer and an unknown effect. Explain the consequences if the API's scope differs from your assumption. Identify what a clean inventory cannot prove.
2. Trace every route capable of admitting a prompt, including recovery. Predict the observable effect for positive, negative, missing and conflicting facts. Separate the condition for safe refusal from the policy for waiting. Name the latest guaranteed safe stopping point and what survives power loss at each side of it.
3. Design your own public-path counterexample. Keep the payload constant and change its arrival time. Derive the expected outcome independently of the implementation. Observe actual calls and Git tips. Compare the two revisions under the same input. Identify the earliest demonstrated defect and separate it from any later change in exposure. Do not infer failure frequency from fixture counts.

## Challenge the proposed remedies

The coordinator suspects a mismatch between session-level completion and whole-service admission. Examine directed/controller.py, directed/native.py and runtime/session.py under src/forksync. Try to disprove this explanation and the claim that the shared profile caused a regression. Check the December 14 ownership decision in specs/001-directed-maintenance/research.md and the incidents on December 15, 17, 19 and 21. Distinguish a reasonable conservative stop from any unsafe transition. Find one important adjacent case the supplied test misses.

Compare three changes in isolated copies under the same traces.

- **A** requires affirmative final admission at the existing call site and otherwise holds immediately.
- **B** adds bounded read-only re-observation within the same unsent effect for justified transient cases. One budget covers nested reads, sleep and verification, subject to remaining limits and cancellation. Reconcile all relevant facts after waiting. Challenge the assumption that an active peer disappearing makes its earlier writes or descendants safe. If this cannot be established with existing observations, specify exactly where to hold.
- **C** replaces the whole admission decision with one small function deriving the next action from recorded facts while retaining the existing executor. Require removal of old authority in the same change. Reject a second decision engine, journal or permanent adapter. Compare against doing only A or B. A complete rewrite or a line reduction quota requires specific evidence of benefit.

Probe each of these questions where possible.

- Does the same activity before intent creation, at each subsequent inventory, after the last read, after export and before validation or promotion lead to justified behavior? Separate check-to-action gaps from violations visible at the decision. Include IMPLEMENT, readiness and final review. Distinguish already completed validation from a new launch.
- Can the unchanged native service reproduce the proposed scope? Test a separate service sharing the isolated database and a peer on the owned server independently. Include an owned descendant with a live job after the parent goes idle. If unavailable, keep native reachability unknown. A scripted API establishes only consumer behavior.
- What happens with persistent or oscillating activity, malformed replies, lost process identity, delayed reads, cancellation, a late explicit veto, changed files or refs, and budget expiry during the last wait? Can a wall-clock jump, nested timeout or restart reset the allowance?
- Crash before intent, after unsent intent, after the possibly-sent marker, after POST with lost acknowledgement, after a protected checkpoint and around validation and local Git compare-and-swap. Recover from the actual stored journal. Verify no duplicate sends, no unaccounted edit discarded, no silent budget reset and no reuse of invalidated evidence. Include an older pending prompt with negative recorded admission. A useful independent variant sets f.native.ack_loss = "admitted" in the old fixture, verifies FIXTURE_LOST_ACK after POST and calls resume on the retained journal with the proposed correction. Compare a positive-admission control and test whether a completed turn can carry the same defect into a later effect. Explain a safe disposition without retroactive approval.
- What should the operator see when send status, release and billing differ? Show a concrete message for this incident and another for unknown dispatch. Include the private evidence location and consequences of continuation.

## Deliverable

Lead with separate decisions on the observed stop, unsafe dispatch, safe automatic recovery, minimum correction for a fresh controlled trial and any broader redesign. Include the strongest contrary evidence and the decision it could change.

Give an ordered trace for each material counterexample with revision, source location, raw observation, pending status, actual POST count and IDs, validation launches, checkpoint, before/after destination, operator action and restart result. Include a clean control. Show a deliberate reversal that your test detects and the smallest case that defeats your preferred remedy. Supply the runnable reproducer and distinguish supplied facts, reproduced behavior, assumptions and unknowns.

Compare changed files, independent permissions, durable states, deleted code including displaced complexity, mandatory turns, repeated validation and human actions. Explain which old controls show the same failure family and which remain distinct. Recommend the smallest safe change, specify what to remove and list evidence that would reverse your recommendation. Identify which checks block this controlled trial and which matter only for stronger autonomy claims. Do not equate a test count, native success, model score or one successful migration with product readiness.

</details>

## Reference experiment

After recording your predictions, use this optional control to challenge your own test. It targets only the period between a pending unsent intent and transmission. It looks at the stored admission at the fixture POST hook. Verify the underlying requests independently. It cannot prove actual service scope, absence of checkout writes or safety between polls.

Save the Python block outside the repository as `admission.py`. In a disposable checkout at each pin, use the supported macOS project test environment, unset the four variables above and run `.venv/bin/python -I -B /absolute/path/to/admission.py` from the source root without optimization. The printed columns give zero-based request index, one-based injected position, read counts, CLI exit, blocker, recorded admissions, validation count and destination movement. The clean run has no injected position.

```python
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

for k in ("TELEGRAM", "TELEGRAM_CHAT_ID", "FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT",
          "FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG"):
    os.environ.pop(k, None)
sys.path[:0] = [str(Path.cwd() / "src"), str(Path.cwd())]
from tests.support.directed_fixture import DirectedFixture, implement, readiness, review


def pending(f):
    path = f.repository.path / ".git/forksync-directed/state.db"
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("SELECT intent_json FROM effects WHERE status='pending' AND kind='prompt'").fetchone()
    return json.loads(row[0]) if row else {}


def run(target=None, at=None):
    with DirectedFixture(conflict=False) as f:
        assert f.command("init")[0] == 1
        f.native.steps.extend([lambda s: implement(s, changes={"feature.txt": b"fixed"}), readiness, review])
        counts, admissions, events = [0, 0, 0], [], []

        def active(**kwargs):
            i = pending(f)
            if i and not i["sent"]:
                turn = len(f.native.calls)
                counts[turn] += 1
                if turn == target and counts[turn] == at:
                    events.append((turn, at))
                    return {"ses_unattributed": {"type": "running"}}
            return {}

        def posted():
            admissions.append(pending(f)["admission"]["quiescent"])

        f.native.after_post = posted
        with patch.object(f.native, "active_sessions", active):
            code, result = f.command("run")
        blocker = (result.get("blocker") or {}).get("code")
        print(target, at, counts, code, blocker, admissions, result["consumption"]["validation_runs"],
              f.destination() != f.f0, flush=True)
        assert events == ([] if target is None else [(target, at)])
        assert len(f.native.calls) == len(admissions)
        if target is None:
            assert code == 0 and len(admissions) == 3 and min(counts) > 0
        return counts, all(admissions)


counts, ok = run()
bad = []
for turn, count in enumerate(counts):
    for position in range(1, count + 1):
        if not run(turn, position)[1]:
            bad.append((turn, position))
assert ok and not bad, ("POST with negative admission", bad)
```
