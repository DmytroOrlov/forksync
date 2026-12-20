"""Operator-facing endpoint advice on real Git graphs and a scripted native session."""

import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from forksync.directed import native
from forksync.directed.state import canonical
from forksync.runtime.native import ProcessObservation
from tests.directed.test_first_run import run_cli
from tests.support.directed_fixture import DirectedFixture


def run(f, *extra, target=None):
    return run_cli(["recommend", "--target", target or f.target, *extra], cwd=f.repository.path)


def snapshot(r):
    return (r.text("show-ref"), r.text("rev-parse", "HEAD"), r.text("status", "--porcelain"),
            (r.path / ".git/index").read_bytes(), r.text("count-objects", "-v"))


def reply(step=1, basis="independent_value"):
    return dict(step=step, basis=basis, why="usable feature before second change",
                now="preserve feature behavior and verify conflict", later="defer unrelated change", evidence=[1, 2])


class RecommendTests(unittest.TestCase):
    def test_release_after_migration_and_later_replacement(self):
        with DirectedFixture() as f:
            r = f.repository
            r.switch("upstream")
            r.write("component/version.txt", b"9.0.0")
            r.commit("chore(component): release 9.0.0")
            r.write("state.txt", b"preserve existing settings\n")
            r.commit("fix: migrate old settings")
            for path in ("package.json", "packages/cli/package.json"):
                r.write(path, b'{\n  "version": "4.1.3"\n}\n')
            r.write("CHANGELOG.md", b"## v4.1.3 - release\n")
            released = r.commit("publish product")
            r.remove("feature.txt")
            r.write("other/owner.txt", b"entirely new implementation\n")
            f.target = r.commit("replace old feature")
            r.switch("main")
            before = snapshot(r)
            with patch.object(native.NativeProcess, "start", side_effect=AssertionError("unexpected model")):
                code, answer, _ = run(f, "--evidence-only")
            self.assertEqual(code, 0, answer)
            report = answer["comparison"]
            self.assertEqual(report["releases"], [dict(step=5, version="4.1.3", commit=released)])
            earlier, last = report["comparisons"][-2:]
            self.assertEqual(earlier["conflicts"], ["feature.txt"])
            self.assertEqual(earlier["removed_later"], ["feature.txt"])
            self.assertEqual(last["removed"], ["feature.txt"])
            self.assertEqual(last["changed_again"], [])
            self.assertEqual(snapshot(r), before)
            self.assertFalse((r.path / ".git/forksync-directed/state.db").exists())
            _, prefix, _ = run(f, "--evidence-only", target=released)
            self.assertEqual(prefix["comparison"]["comparisons"][-1]["removed_later"], [])
            self.assertNotIn(f.target, canonical(prefix))

    def test_split_without_release_and_rename_not_misreported_as_deletion(self):
        with DirectedFixture() as f:
            r = f.repository
            r.write("later.txt", b"fork\n")
            r.write(".gitignore", b"node_modules/\nlocal-cache/\n")
            r.commit("fork second feature")
            r.switch("upstream")
            r.git("mv", "feature.txt", "renamed.txt")
            r.git("mv", ".gitignore", ".base-ignore")
            r.commit("move the first feature")
            r.write("later.txt", b"independent upstream change\n")
            f.target = r.commit("independent work")
            r.switch("main")
            code, answer, _ = run(f, "--candidate", f.endpoint, "--evidence-only")
            self.assertEqual(code, 0, answer)
            previews = answer["comparison"]["comparisons"]
            self.assertEqual(previews[0]["moved_later"], {"feature.txt": "renamed.txt"})
            self.assertEqual(previews[0]["removed_later"], [])
            earlier = next(item for item in previews if item["reason"] == "split fork paths")
            self.assertEqual(earlier["deferred"], ["later.txt"])
            self.assertEqual(earlier["changed_again"], [])
            self.assertEqual(earlier["moved"], {".gitignore": ".base-ignore"})

    def test_documented_owner_can_change_without_a_fork_path_conflict(self):
        with DirectedFixture() as f:
            r = f.repository
            r.switch("common", create_from=f.u0)
            r.write("packages/core/src/wake.ts", b"before")
            common = r.commit("earlier execution owner")
            r.switch("product", create_from=common)
            r.write("docs/fork/seams.md", b"### S5 - Recovery\n| wake | `core/src/wake.ts` | caller |\n")
            r.commit("document recovery obligation")
            r.switch("common")
            r.write("packages/core/src/wake.ts", b"after")
            f.target = r.commit("replace wake state")
            r.switch("product")
            code, answer, _ = run(f, "--evidence-only")
            self.assertEqual(code, 0, answer)
            preview = answer["comparison"]["comparisons"][-1]
            self.assertEqual((preview["overlap"], preview["conflicts"]), ([], []))
            self.assertEqual(preview["seams"]["S5 - Recovery"]["now"], ["packages/core/src/wake.ts"])

    def test_side_history_cannot_be_selected_and_dirty_input_cannot_be_planned(self):
        with DirectedFixture() as f:
            r = f.repository
            r.switch("side", create_from=f.u0)
            r.write("side.txt", b"side")
            side = r.commit("side history")
            r.switch("upstream")
            r.git("merge", "--no-ff", "-m", "integrate", side)
            f.target = r.rev_parse("HEAD")
            r.switch("main")
            _, data, _ = run(f, "--evidence-only")
            self.assertEqual((data["comparison"]["steps"], data["comparison"]["commits"]), (3, 4))
            for candidate in [side, f.u0, f.f0]:
                code, answer, _ = run(f, "--candidate", candidate, "--evidence-only")
                self.assertEqual(code, 3)
                self.assertEqual(answer["blocker"]["code"], "DIRECTED_CANDIDATE_INVALID")
            r.write("unknown", b"work")
            self.assertEqual(run(f, "--evidence-only")[1]["blocker"]["code"], "DIRECTED_START_DIRTY")

    def test_one_native_plan_read_only_with_no_batch_or_promotion(self):
        with DirectedFixture() as f:
            def respond(sid, *, text, message_id, metadata, **kwargs):
                session = f.native.sessions[sid]
                self.assertEqual(session["agent"], "plan")
                self.assertEqual(session["permissions"], [
                    dict(action="*", resource="*", effect="deny"),
                    dict(action="read", resource="evidence/**", effect="allow")])
                folder = Path(session["location"]["directory"]) / "evidence"
                self.assertIn(f.f0, text)
                self.assertIn("compete for attention", text)
                self.assertEqual((folder / "seams.md").read_bytes(), r.git("show", f.f0 + ":docs/fork/seams.md").stdout)
                self.assertEqual(len((folder / "timeline.jsonl").read_text().splitlines()), 2)
                user = dict(type="user", id=message_id, sessionID=sid, metadata=metadata)
                f.native.history[sid] = [
                    user, dict(type="assistant", id="ans", time={"completed": 1}, finish="stop",
                               agent="plan", model=session["model"],
                               content=[dict(type="text", text="\x60\x60\x60json\n" + canonical(reply()) + "\n\x60\x60\x60")]),
                    dict(type="idle", id="idle", outcome="succeeded")]
                return user

            r = f.repository
            before = snapshot(r)
            process = SimpleNamespace(client=f.native, observation=ProcessObservation(42, 1, "start", f.executable),
                                      endpoint=SimpleNamespace(port=1234), pid=42)
            with patch.object(native.NativeProcess, "start", return_value=process) as launch, \
                 patch.object(native, "verify_runtime_writers"), \
                 patch.object(native, "close_owned_runtime", return_value=0) as shutdown, \
                 patch.object(f.native, "prompt", side_effect=respond) as send:
                with f.interactive_profile():
                    code, data, _ = run_cli(["recommend", "--target", f.target], cwd=r.path,
                                            terminal=True, stdin_text=f"{f.executable}\nfixture/reviewer#max\ny\n")
            self.assertEqual(code, 0, data)
            self.assertEqual(data["status"], "recommended")
            self.assertEqual(data["recommendation"]["endpoint"], f.endpoint)
            self.assertEqual(data["comparison"]["comparisons"][-1]["commit"], f.endpoint)
            self.assertEqual(snapshot(r), before)
            self.assertFalse((r.path / ".git/forksync-directed/state.db").exists())
            self.assertTrue(json.loads((Path(data["diagnostics"]) / "attempt.json").read_text())["profile_reconciled"])
            for action in (launch, send, shutdown):
                action.assert_called_once()

    def test_refusal_and_pending_batch_never_launch_or_replace_the_active_work(self):
        with DirectedFixture() as f, patch.object(native.NativeProcess, "start") as launch:
            f.retain_settings()
            code, data, _ = run(f)
            self.assertEqual((code, data["blocker"]["code"]), (3, "DIRECTED_INTERRUPTED"))
            self.assertEqual(f.command("init")[0], 1)
            before = snapshot(f.repository)
            code, data, _ = run(f, "--yes")
            self.assertEqual((code, data["blocker"]["code"]), (3, "DIRECTED_BATCH_EXISTS"))
            self.assertEqual(snapshot(f.repository), before)
            launch.assert_not_called()

    def test_rejects_unjustified_or_unknown_steps_and_rechecks_the_fork(self):
        with DirectedFixture() as f:
            f.retain_settings()
            with patch.object(native, "scratch_runtime") as planner:
                for response in [reply(0), reply(3), reply(True), reply(1, "target"), reply(2, "feasibility"),
                                 dict(reply(), evidence=[3]), dict(reply(), why="")]:
                    planner.return_value = canonical(response), "private"
                    code, data, _ = run(f, "--yes")
                    self.assertEqual(code, 3, data)
                    self.assertEqual(data["blocker"]["code"], "DIRECTED_ADVICE_INVALID")
                planner.return_value = canonical(reply(None, "blocked")), "private"
                code, data, _ = run(f, "--yes")
                self.assertEqual((code, data["status"]), (3, "blocked"))
                self.assertIsNone(data["recommendation"]["endpoint"])

                def changed(*args, **kwargs):
                    f.repository.write("new", b"changed")
                    f.repository.commit("operator advanced")
                    return canonical(reply(2, "target")), "private"
                planner.side_effect = changed
                code, data, _ = run(f, "--yes")
                self.assertEqual(data["blocker"]["code"], "DIRECTED_ADVICE_STALE")
