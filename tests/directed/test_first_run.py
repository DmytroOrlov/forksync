"""First directed update through the public CLI with disposable fixtures."""

from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

from forksync import cli
from forksync.directed import controller, first_run, native, validation
from forksync.directed.state import DirectedStore, canonical, digest
from forksync.git_engine import GitRepository
from forksync.runtime import native as process_api
from tests.support.directed_fixture import CASE_IDENTITIES, DirectedFixture, implement, readiness, review


class Cwd:
    def __init__(self, path):
        self.path = str(path)

    def __enter__(self):
        self.previous = os.getcwd()
        os.chdir(self.path)

    def __exit__(self, *args):
        os.chdir(self.previous)


def run_cli(arguments, *, cwd, stdin_text="", with_checkout=True, terminal=False):
    stdout, stderr = StringIO(), StringIO()
    stream = StringIO(stdin_text)
    stream.isatty = lambda: terminal
    argv = ["directed", *arguments]
    if with_checkout and "--checkout" not in arguments:
        argv.extend(["--checkout", str(cwd)])
    with Cwd(cwd), redirect_stdout(stdout), redirect_stderr(stderr), \
            patch("sys.stdin", stream):
        code = cli.main(argv + ["--json"])
    return code, json.loads(stdout.getvalue()), stderr.getvalue()


def run_recipe_at(f, commit):
    f.repository.git("switch", "--detach", commit)
    try:
        environment = dict(os.environ, FIXTURE_PROFILE=str(f.profile))
        completed = subprocess.run([sys.executable, "script/n.py"], cwd=f.repository.path,
                                   env=environment, capture_output=True, text=True)
        archive = Path(completed.stdout.strip())
        if completed.returncode not in (0, 1) or not archive.is_file():
            raise AssertionError(completed.stdout + completed.stderr)
        return archive.read_bytes()
    finally:
        f.repository.switch("main")


def store(f):
    return DirectedStore(GitRepository.open(f.repository.path).layout)


def ref_absent(f, name):
    return f.repository.git("show-ref", "--verify", "--quiet", f"refs/heads/{name}", check=False).returncode != 0


class FirstRunTests(unittest.TestCase):
    # Keep an ordinary command alive through the first writer inventory. The
    # server reaps it when the test releases one byte, or on fixture teardown.
    server_with_child = """
import subprocess, sys
db = open(sys.argv[1])
child = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.buffer.read()"],
                         stdin=subprocess.PIPE, start_new_session=True)
print(1, flush=True)
sys.stdin.buffer.read(1)
child.stdin.close()
child.wait()
sys.stdin.buffer.read()
"""

    def run_target(self, f, *, seconds=3):
        f.config["runtime"]["limits"]["quiescence_seconds"] = seconds
        f.retain_settings()
        return run_cli(["run", "--target", f.endpoint[:10],
                        "--destination", "forksync/first-10", "--yes"], cwd=f.repository.path)

    def test_ten_commits_finish_in_one_run_despite_transient_process_reads(self):
        with DirectedFixture(conflict=False) as f:
            f.server_script = self.server_with_child
            original = f.repository.path
            f.repository.switch("upstream")
            for number in range(3, 11):
                f.repository.write("next.txt", f"revision {number}\n".encode())
                target = f.repository.commit(f"upstream {number}")
            f.repository.switch("main")
            f.retain_settings()
            clone = f.root / "maintenance"
            f.repository.git("clone", "--no-hardlinks", "--branch", "main", str(original), str(clone))
            f.repository.path = clone
            shutil.rmtree(original)
            self.assertEqual(f.repository.text("rev-list", "--count", f"{f.u0}..{target}"), "10")
            f.config_path.unlink()
            profile = f.config["runtime"]["profile"]
            environment = {key.upper(): value for key, value in profile.items() if key != "database"}
            environment.update(OPENCODE_DB=profile["database"], FIXTURE_PROFILE=str(f.profile))
            f.native.steps.extend([implement, readiness, review])
            family = native.observe_process_family
            vanished = {}
            missing_runtime = []
            startup_child = []

            def observe(pid):
                if not missing_runtime:
                    missing_runtime.append(pid)
                    with patch.object(process_api, "_pid_path", return_value=None):
                        return process_api.observe_process(pid)
                return process_api.observe_process(pid)

            def inventory(pid):
                if startup_child and not vanished:
                    f.server_script = DirectedFixture.server_script
                    process = f.native_processes[pid]
                    process.stdin.write(b"x")
                    process.stdin.flush()
                    deadline = time.monotonic() + 3
                    while family(pid)[1] and time.monotonic() < deadline:
                        time.sleep(0.01)
                members, children = family(pid)
                if children:
                    if not startup_child:
                        startup_child.extend(children)
                    return members, children
                # Exercise startup, IMPLEMENT completion and independent review.
                turns = len(f.native.calls)
                if turns not in vanished:
                    # Return a stale kernel listing for a real, already reaped PID.
                    with subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True) as child:
                        vanished[turns] = child.pid
                    return members, {child.pid}
                return members, children

            with patch.dict(os.environ, environment), patch.object(native, "observe_process", observe), \
                    patch.object(native, "observe_process_family", inventory):
                code, result, progress = run_cli(
                    ["run", "--target", target[:10], "--destination", "forksync/first-10"],
                    cwd=clone, with_checkout=False, stdin_text=f"{f.executable}\n\ny\n", terminal=True)
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertEqual(len(startup_child), 1)
            self.assertIn(f"Waiting for runtime child PID {startup_child[0]}", progress)
            self.assertTrue(native._gone(startup_child[0]))
            self.assertIn(f"runtime PID {missing_runtime[0]}", progress)
            self.assertEqual(set(vanished), {0, 1, 2, 3})
            for pid in vanished.values():
                self.assertIn(f"child PID {pid}", progress)
            self.assertNotIn("HOLD", progress)
            self.assertIn("Accepted | work stopped | private runtime stopped", progress)
            self.assertEqual((len(f.native_processes), len(f.native.calls)), (2, 3))
            self.assertTrue(all(process.poll() == 0 for process in f.native_processes.values()))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertEqual(result["accepted_upstream"], target)
            self.assertEqual(result["destination_tip"], result["accepted_fork"])
            self.assertEqual(result["f0_qualification"]["status"], "unmeasured")
            self.assertEqual(f.repository.text("branch", "--show-current"), "forksync/first-10")
            self.assertEqual(f.repository.rev_parse("HEAD^"), target)
            self.assertEqual(f.repository.rev_parse("main"), f.f0)
            self.assertEqual((clone / "next.txt").read_text(), "revision 10\n")

    def test_pending_startup_child_never_permits_early_dispatch_or_shutdown(self):
        for scenario in ("persistent", "session", "stop", "reused"):
            with self.subTest(scenario=scenario), DirectedFixture(conflict=False) as f:
                f.server_script = self.server_with_child
                observations = []

                def observe(pid):
                    sample = process_api.observe_process(pid)
                    if pid in f.native_processes:
                        return sample
                    observations.append(pid)
                    if scenario == "reused" and len(observations) > 1:
                        return replace(sample, process_start="recycled")
                    if scenario == "stop" and len(observations) == 2:
                        signal.raise_signal(signal.SIGINT)
                    return sample

                def sessions(**kwargs):
                    return ["ses_busy"] if scenario == "session" and observations else []

                with patch.object(native, "observe_process", observe), \
                        patch.object(f.native, "active_sessions", sessions), \
                        patch("forksync.directed.pty_writer.request") as request:
                    code, result, progress = self.run_target(f, seconds=0.4)
                self.assertEqual(code, 3)
                self.assertIn(f"Waiting for runtime child PID {observations[0]}", progress)
                self.assertEqual(result["blocker"]["stop_requested"], scenario == "stop")
                if scenario == "reused":
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_RUNTIME_IDENTITY_CHANGED")
                else:
                    self.assertEqual(result["blocker"]["release"]["work"], "still running")
                    if scenario == "session":
                        self.assertIn("active writer", result["blocker"]["message"])
                self.assertEqual(f.native.calls, [])
                self.assertEqual(result["destination_tip"], f.f0)
                self.assertEqual(result["consumption"]["validation_runs"], 0)
                request.assert_not_called()
                native.stop_client.assert_not_called()

    def test_invalid_pty_evidence_is_not_a_waitable_command(self):
        with DirectedFixture(conflict=False) as f:
            f.server_script = self.server_with_child
            with patch.object(native, "observe_idle_child", side_effect=ValueError("private reply")):
                code, result, progress = self.run_target(f)
            self.assertEqual(code, 3)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_WRITER_UNRECONCILED")
            self.assertEqual(result["blocker"]["release"]["work"], "unknown")
            self.assertNotIn("private reply", str(result) + progress)
            self.assertNotIn("Waiting for runtime child", progress)
            self.assertEqual(f.native.calls, [])

    def test_missing_runtime_path_rechecks_activity_before_first_dispatch(self):
        with DirectedFixture(conflict=False) as f:
            missing = []

            def transient(pid):
                if not missing:
                    missing.append(pid)
                    with patch.object(process_api, "_pid_path", return_value=None):
                        return process_api.observe_process(pid)
                return process_api.observe_process(pid)

            def sessions(**kwargs):
                return ["ses_busy"] if missing else []

            with patch.object(native, "observe_process", transient), \
                    patch.object(f.native, "active_sessions", sessions):
                code, result, progress = self.run_target(f)
            self.assertEqual(code, 3)
            self.assertIn(f"runtime PID {missing[0]}", progress)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_WRITER_ACTIVE")
            self.assertEqual(result["blocker"]["release"]["work"], "still running")
            self.assertEqual(f.native.calls, [])

    def test_unavailable_runtime_is_bounded_and_never_admits_work(self):
        with DirectedFixture(conflict=False) as f:
            def unavailable(pid):
                with patch.object(process_api, "_pid_path", return_value=None):
                    return process_api.observe_process(pid)

            with patch.object(native, "observe_process", side_effect=unavailable) as observe:
                code, result, _ = self.run_target(f)
            self.assertEqual(code, 3)
            self.assertEqual(result["blocker"]["code"], "RUNTIME_PROCESS_UNVERIFIED")
            self.assertEqual(result["blocker"]["release"]["work"], "unknown")
            self.assertEqual(observe.call_count, 6)  # Three reads each for admission and release.
            self.assertEqual(f.native.calls, [])
            self.assertEqual(result["destination_tip"], f.f0)

    def test_changed_runtime_start_with_missing_path_is_not_retried(self):
        with DirectedFixture(conflict=False) as f:
            def changed(pid):
                with patch.object(process_api, "_pid_path", return_value=None), \
                        patch.object(process_api, "_bsd_info", return_value=(pid, os.getuid(), "changed")):
                    return process_api.observe_process(pid)

            with patch.object(native, "observe_process", changed):
                code, result, progress = self.run_target(f)
            self.assertEqual(code, 3)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_RUNTIME_IDENTITY_CHANGED")
            self.assertNotIn("rechecking sessions", progress)
            self.assertEqual(f.native.calls, [])

    def test_child_missing_from_next_inventory_still_needs_exit_proof(self):
        with DirectedFixture(conflict=False) as f:
            family = native.observe_process_family
            child = os.getpid()  # An independently live PID that a new family listing omits.
            first = True

            def inventory(pid):
                nonlocal first
                if first:
                    first = False
                    return {pid}, {child}
                return family(pid)

            def transient(pid):
                if pid == child:
                    with patch.object(process_api, "_pid_path", return_value=None):
                        return process_api.observe_process(pid)
                return process_api.observe_process(pid)

            with patch.object(native, "observe_process_family", inventory), \
                    patch.object(native, "observe_process", transient):
                code, result, _ = self.run_target(f)
            self.assertEqual(code, 3)
            self.assertEqual(result["blocker"]["code"], "DIRECTED_WRITER_UNRECONCILED")
            self.assertEqual(result["blocker"]["release"]["work"], "unknown")
            self.assertEqual(f.native.calls, [])
            self.assertEqual(result["destination_tip"], f.f0)

    def test_fresh_clone_selects_opencode_once_without_a_config_or_previous_journal(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            original = f.repository.path
            original_config = original / ".git/config"
            f.repository.git("config", "core.hooksPath", ".husky/_")
            before = original_config.read_bytes(), f.repository.text("show-ref")
            args = ["run", "--target", f.endpoint[:10], "--destination", "forksync/first-10"]
            code, hold, _ = run_cli(args, cwd=original, with_checkout=False)
            self.assertEqual((code, hold["blocker"]["code"]), (3, "GIT_UNSUPPORTED_CONFIG"))
            self.assertIn("separate clean clone", hold["next_action"])
            clone = f.root / "maintenance"
            f.repository.git("clone", "--no-hardlinks", str(original), str(clone))
            f.repository.path = clone
            self.assertFalse((clone / ".git/forksync-directed/state.db").exists())
            f.config_path.unlink()
            profile = f.config["runtime"]["profile"]
            home = Path(profile["home"])
            sha = digest(f.executable.read_bytes())
            built = original / "packages/cli/dist" / f"cli-{sys.platform}-arm64/bin/opencode"
            built.parent.mkdir(parents=True)
            f.executable.rename(built)
            # A stale experimental copy and another installed executable must not
            # displace the native build in the original checkout.
            obsolete = home / "git/forksync-v02-live-inputs/opencode-4f5b28145fb9ca47"
            obsolete.parent.mkdir(parents=True)
            obsolete.write_text("#!/bin/sh\nexit 99\n")
            obsolete.chmod(0o700)
            installed = home / "bin/opencode"
            installed.parent.mkdir()
            installed.write_text("#!/bin/sh\nexit 98\n")
            installed.chmod(0o700)
            environment = {key.upper(): value for key, value in profile.items() if key != "database"}
            environment.update(OPENCODE_DB=profile["database"], FIXTURE_PROFILE=str(f.profile),
                               PATH=str(installed.parent) + os.pathsep + os.environ["PATH"])
            with patch.dict(os.environ, environment), patch.object(first_run.platform, "machine", return_value="arm64"):
                code, missing, _ = run_cli(args + ["--yes"], cwd=clone, with_checkout=False, terminal=True)
                self.assertEqual((code, missing["blocker"]["code"]), (3, "DIRECTED_SETTINGS_REQUIRED"))
                code, held, plan = run_cli(args, cwd=clone, stdin_text="\n\nn\n", with_checkout=False, terminal=True)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_APPROVAL_REQUIRED"))
                self.assertIn(str(built), plan)
                self.assertNotIn(str(obsolete), plan)
                self.assertNotIn(str(installed), plan)
                self.assertIn(profile["database"], plan)
                self.assertIn("OpenCode model for build and plan [opencode-go/muse-ember-1.1#max]", plan)
                self.assertNotIn("muse-ember-1.1-free", plan)
                self.assertIn("'status': 'unmeasured'", plan)
                self.assertIn("'measurement_required': False", plan)
                self.assertIn("F0 TIMING (FR-011)", plan)
                self.assertEqual(f.native.calls, [])
                self.assertTrue(ref_absent(f, "forksync/first-10"))
                with store(f) as journal:
                    self.assertIsNone(journal.local_get("settings"))
                    self.assertIsNone(journal.local_get("measurement"))
                f.native.steps.extend([implement, readiness, review])
                code, accepted, _ = run_cli(args, cwd=clone, stdin_text="\n\ny\n", with_checkout=False, terminal=True)
                self.assertEqual(code, 0, accepted)
                self.assertEqual(accepted["accepted_upstream"], f.endpoint)
                self.assertEqual(accepted["consumption"]["validation_runs"], 1)
                qualification = accepted["f0_qualification"]
                self.assertEqual(qualification["status"], "unmeasured")
                self.assertEqual(qualification["commit"], f.f0)
                self.assertEqual(qualification["tree"], f.repository.text("rev-parse", f.f0 + "^{tree}"))
                self.assertIsNone(qualification["exit_code"])
                self.assertEqual(qualification["required_final_exit"], 0)
                receipt = accepted["validation_qualification"]
                self.assertEqual(receipt["commit"], accepted["accepted_fork"])
                self.assertEqual(receipt["exit_code"], 0)
                self.assertTrue(receipt["execution_complete"])
                self.assertTrue(receipt["writers_reconciled"])
                self.assertEqual(receipt["archive_sha256"], accepted["last_validation"]["archive"]["sha256"])
                first_batch = f.batch()
                self.assertEqual(first_batch["authority"]["references"], {})
                with store(f) as journal:
                    self.assertIsNone(journal.local_get("measurement"))
                    self.assertIsNone(journal.local_get("evidence"))
                    runtime = journal.local_get("settings")["settings"]["runtime"]
                    self.assertEqual(runtime["executable"]["sha256"], sha)
                    self.assertEqual(runtime["executable"]["path"], str(built.resolve()))
                    self.assertEqual(runtime["config_files"], [])
                    self.assertEqual(runtime["implement"]["agent"], "build")
                    self.assertEqual(runtime["accept"]["agent"], "plan")
                    for role in ("implement", "accept"):
                        self.assertEqual(runtime[role]["provider_id"], "opencode-go")
                        self.assertEqual(runtime[role]["model_id"], "muse-ember-1.1")
                        self.assertEqual(runtime[role]["variant"], "max")
                f.native.steps.extend([implement, readiness, review])
                code, repeated, _ = run_cli(["run", "--target", f.target[:10], "--yes"],
                                            cwd=clone, with_checkout=False)
                self.assertEqual(code, 0, repeated)
                self.assertEqual(repeated["accepted_upstream"], f.target)
                self.assertEqual(repeated["destination_branch"], "forksync/first-10")
                self.assertNotIn("f0_qualification", repeated)
                self.assertEqual(repeated["consumption"]["validation_runs"], 1)
                self.assertEqual(f.batch()["authority"]["repeat_from"], first_batch["batch_id"])
                reference, = f.batch()["authority"]["references"].values()
                self.assertEqual(reference["candidate_commit"], accepted["accepted_fork"])
                self.assertEqual(reference["exit_code"], 0)
            f.repository.path = original
            self.assertEqual((original_config.read_bytes(), f.repository.text("show-ref")), before)

    def test_unmeasured_f0_cannot_promote_red_candidate(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.write_profile(failures=[CASE_IDENTITIES[0]])
            f.native.steps.extend([implement, readiness, implement])
            f.retain_settings()
            code, held, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_NO_PROGRESS")
            self.assertEqual(held["f0_qualification"]["status"], "unmeasured")
            self.assertEqual(held["validation_qualification"]["exit_code"], 1)
            self.assertTrue(held["validation_qualification"]["execution_complete"])
            self.assertEqual(f.repository.ref_value("refs/heads/forksync/maintenance"), f.f0)
            self.assertEqual(f.batch()["authority"]["references"], {})
            self.assertEqual(held["consumption"]["validation_runs"], 1)
            self.assertEqual([t["purpose"] for t in f.batch()["details"]["turns"]],
                             ["implement", "readiness", "implement"])
            with store(f) as journal:
                self.assertIsNone(journal.local_get("measurement"))
                self.assertIsNone(journal.local_get("evidence"))

    def test_retained_red_review_accepts_only_independent_exact_evidence(self):
        from zipfile import ZipFile
        for outcome in ("accept", "reject", "no assessment", "invalid archive", "dirty"):
            with self.subTest(outcome=outcome), DirectedFixture(conflict=False, skip=True) as f:
                f.write_profile(failures=[CASE_IDENTITIES[0]])
                f.native.steps.extend([implement, readiness, implement])
                f.retain_settings()
                code, held, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--yes"],
                    cwd=f.repository.path, with_checkout=False)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS"))
                evidence = f.config_path.with_name("comparison.zip")
                if outcome == "invalid archive":
                    evidence.write_text("not a zip")
                else:
                    with ZipFile(evidence, "w") as archive:
                        archive.writestr("comparison.log", f"Fixture comparison of {f.endpoint}: affected test failed.")
                if outcome == "dirty":
                    f.repository.write("feature.txt", b"unknown edit\n")
                def independent(state):
                    self.assertTrue(state["allow_inherited_preexisting"])
                    self.assertEqual(state["final_candidate"], held["final_candidate"])
                    self.assertEqual(state["latest_validation"]["receipt_id"], held["last_validation"]["receipt_id"])
                    self.assertEqual(Path(state["inherited_red_review"]["comparison"]).read_bytes(), evidence.read_bytes())
                    if outcome == "reject":
                        return review(state, verdict="hold", missing_evidence=["Not proven inherited"])
                    return review(state, validation_assessment=None if outcome == "no assessment" else
                                  "Exact comparable reference and failing behavior confirmed; no fork contribution.")

                if outcome not in ("invalid archive", "dirty"):
                    f.native.steps.append(independent)
                with patch.object(controller, "execute_recipe", side_effect=AssertionError("unnecessary full run")):
                    code, result, _ = run_cli(
                        ["resume", "--run-id", held["batch_id"], "--review-inherited-red", str(evidence)],
                        cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 0 if outcome == "accept" else 3, result)
                self.assertEqual(f.batch()["details"]["last_validation"], held["last_validation"])
                self.assertEqual(f.batch()["details"]["consumption"]["validation_runs"], 1)
                self.assertEqual(f.batch()["authority"]["references"], {})
                self.assertFalse(f.batch()["authority"]["config"]["validation"]["policy"]["allow_inherited_preexisting"])
                self.assertEqual(f.repository.ref_value("refs/heads/forksync/maintenance"),
                                 held["final_candidate"]["commit"] if outcome == "accept" else f.f0)
                if outcome == "accept":
                    approved = f.batch()["details"]["inherited_red_review"]
                    self.assertEqual(f.batch()["details"]["final_review"]["manifest"]["inherited_red_review"], approved)
                    # Acceptance, not a fabricated green exit, qualifies the next F0.
                    f.write_profile()
                    f.native.steps.extend([implement, readiness, review])
                    code, repeat, _ = run_cli(["run", "--target", f.target, "--scope", "Preserve fork"],
                                              cwd=f.repository.path, with_checkout=False)
                    self.assertEqual(code, 0, repeat)
                    reference, = f.batch()["authority"]["references"].values()
                    self.assertEqual(reference["exit_code"], 1)
                    self.assertEqual(reference["candidate_commit"], held["final_candidate"]["commit"])
                    self.assertEqual(repeat["consumption"]["validation_runs"], 1)
                elif outcome == "no assessment":
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_VALIDATION_ASSESSMENT_MISSING")

    def test_evidence_only_red_retry_with_touched_content_identical_file(self):
        for legacy, outcome in ((False, "accept"), (True, "accept"), (True, "reject"),
                                (True, "dirty"), (True, "altered evidence")):
            with self.subTest(legacy=legacy, outcome=outcome), DirectedFixture(conflict=False) as f:
                f.write_profile(failures=[CASE_IDENTITIES[0]])
                def repair(state):
                    self.assertEqual(state["latest_validation"]["exit_code"], 1)
                    f.write_profile()
                    result, changes = implement(state)
                    result["summary"] = "Focused failed lane passed; same tree can be independently reviewed."
                    return result, changes

                def touch_during_focused_check():
                    if len(f.native.calls) != 3:
                        return
                    path = f.repository.path / "feature.txt"
                    stat = path.stat()
                    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))
                    sid = f.native.calls[-1]["sessionID"]
                    f.native.history[sid][-2]["content"].insert(0, dict(
                        type="tool", id="focused-check", name="shell", state=dict(
                            status="completed", input={"command": "fixture-test failed-lane"},
                            metadata={"exit": 0}, output="affected lane passed")))

                def retry_review(state):
                    self.assertEqual(state["review_purpose"], "readiness")
                    self.assertEqual(state["budget"]["validation_runs"], 1)
                    self.assertIsNotNone(state["validation_retry"])
                    witness = json.loads(Path(state["history"]).read_text())[-1]
                    if legacy:
                        self.assertEqual(witness["reconciliation"]["blocker"]["code"], "GIT_ASSIGNMENT_EMPTY")
                        self.assertEqual(witness["reconciliation"]["original_status"], "incomplete")
                    if outcome == "reject":
                        return review(state, verdict="hold", missing_evidence=["Retry lacks decisive evidence"])
                    return readiness(state)

                f.native.after_post = touch_during_focused_check
                f.native.steps.extend([implement, readiness, repair, retry_review, review])
                observe = GitRepository.observe

                def old_observer(repository):
                    result = observe(repository)
                    return replace(result, worktree_matches_index=repository.run(
                        ["diff-files", "--quiet", "--"], allowed=(0, 1)).returncode == 0)

                if legacy:
                    with patch.object(GitRepository, "observe", old_observer):
                        code, held, _ = self.run_target(f)
                    self.assertEqual((code, held["blocker"]["code"]), (3, "GIT_ASSIGNMENT_EMPTY"))
                    self.assertEqual(len(f.native.calls), 3)
                    old_turn = f.batch()["details"]["turns"][-1]
                    self.assertEqual(old_turn["status"], "incomplete")
                    # An operator may publish the retained branch while held.
                    f.repository.git("update-ref", "refs/remotes/origin/retained", held["current_checkpoint"]["commit"])
                    if outcome == "dirty":
                        f.repository.write("feature.txt", b"unknown edit\n")
                    elif outcome == "altered evidence":
                        Path(old_turn["focused_commands"]["path"]).write_text("{}")
                    code, result, _ = run_cli(["resume", "--run-id", held["batch_id"]], cwd=f.repository.path)
                    recovered = f.batch()["details"]["turns"][2]
                    if outcome in {"dirty", "altered evidence"}:
                        expected = "GIT_WORKSPACE_DIRTY" if outcome == "dirty" else "DIRECTED_EVIDENCE_CHANGED"
                        self.assertEqual((code, result["blocker"]["code"]), (3, expected))
                        self.assertEqual(len(f.native.calls), 3)
                        self.assertEqual(recovered["status"], "incomplete")
                        self.assertEqual(result["consumption"]["validation_runs"], 1)
                        continue
                    self.assertEqual(recovered["reconciliation"]["original_status"], "incomplete")
                    self.assertEqual(recovered["effect_id"], old_turn["effect_id"])
                    self.assertEqual(recovered["focused_commands"], old_turn["focused_commands"])
                    self.assertEqual(recovered["report"], old_turn["report"])
                    if outcome == "reject":
                        self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_ACCEPT_HOLD"))
                        self.assertEqual(len(f.native.calls), 4)
                        self.assertEqual(result["consumption"]["validation_runs"], 1)
                        self.assertEqual(f.repository.ref_value("refs/heads/forksync/first-10"), f.f0)
                        continue
                else:
                    code, result, _ = self.run_target(f)

                self.assertEqual(code, 0, result)
                self.assertEqual(result["consumption"]["validation_runs"], 2)
                self.assertEqual(result["consumption"]["turns"], 5)
                self.assertEqual(len(f.native.calls), 5)
                self.assertEqual([turn["purpose"] for turn in f.batch()["details"]["turns"]],
                                 ["implement", "readiness", "implement", "readiness", "final"])
                self.assertEqual(result["validation_qualification"]["exit_code"], 0)

    def test_red_profile_routes_to_focused_repair_and_controller_rechecks_once(self):
        for green_on_retry in (True, False):
            with self.subTest(green_on_retry=green_on_retry), DirectedFixture(conflict=False, skip=True) as f:
                f.write_profile(failures=[CASE_IDENTITIES[0]])
                seen_candidates = []

                def repair(state):
                    self.assertEqual(state["latest_validation"]["exit_code"], 1)
                    seen_candidates.append(state["current_checkpoint"])
                    if green_on_retry:
                        f.write_profile()
                    result, changes = implement(state)
                    result["summary"] = f"Focused failed-lane check passed on retry {len(seen_candidates)}"
                    if green_on_retry:
                        result.update(status="continue", remaining_obligations=["Assess the failed-lane evidence"])
                    return result, changes

                def summarize(state):
                    self.assertEqual(state["remaining_obligations"], ["Assess the failed-lane evidence"])
                    result, changes = implement(state)
                    result["summary"] = "The affected lane passed under the restored prerequisites."
                    return result, changes

                def after_post():
                    if seen_candidates and len(f.native.calls) == 3:
                        sid = f.native.calls[-1]["sessionID"]
                        if f.native.sessions[sid]["agent"] != "build":
                            return
                        message = f.native.history[sid][-2]
                        message["content"].insert(0, dict(type="tool", id=f"focused-{len(seen_candidates)}", name="shell",
                            state=dict(status="completed", input={"command": "fixture-test failed-lane"},
                                       metadata={"exit": 0}, output=f"affected lane passed {len(seen_candidates)}")))

                def retry_readiness(state):
                    self.assertEqual(state["latest_validation"]["exit_code"], 1)
                    self.assertEqual(state["budget"]["validation_runs"], 1)
                    self.assertEqual(state["current_checkpoint"], seen_candidates[0])
                    self.assertEqual(state["validation_retry"]["receipt_id"], state["latest_validation"]["receipt_id"])
                    witness = json.loads(Path(state["history"]).read_text())[2]
                    self.assertEqual(state["validation_retry"]["turn_id"], witness["turn_id"])
                    self.assertEqual(state["validation_retry"]["focused_commands"], witness["focused_commands"])
                    return readiness(state)

                f.native.after_post = after_post
                f.native.steps.extend([implement, readiness, repair])
                if green_on_retry:
                    f.native.steps.append(summarize)
                f.native.steps.extend([retry_readiness, review if green_on_retry else repair])
                f.retain_settings()
                code, result, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--yes"],
                    cwd=f.repository.path, with_checkout=False)
                turns = f.batch()["details"]["turns"]
                purposes = [turn["purpose"] for turn in turns]
                for turn in turns:
                    prompt = Path(turn["prompt"]["path"]).read_text()
                    self.assertIn("Migrate only the fork delta", prompt)
                    self.assertIn("Never debug, fix or request fixes for upstream defects or flakes", prompt)
                self.assertEqual(result["consumption"]["validation_runs"], 2)
                self.assertEqual(len(f.batch()["details"]["same_tree_validation_retries"]), 1)
                if green_on_retry:
                    self.assertEqual(code, 0, result)
                    self.assertEqual(purposes, ["implement", "readiness", "implement", "implement", "readiness", "final"])
                    self.assertEqual(result["accepted_fork"], seen_candidates[0])
                    self.assertEqual(result["validation_qualification"]["exit_code"], 0)
                else:
                    self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS"))
                    self.assertEqual(purposes, ["implement", "readiness", "implement", "readiness", "implement"])
                    self.assertEqual(f.repository.ref_value("refs/heads/forksync/maintenance"), f.f0)

    def test_operator_can_qualify_retained_red_candidate_once_without_resetting_retry(self):
        for outcome in ("accept", "reject", "red", "dirty", "interrupted"):
            with self.subTest(outcome=outcome), DirectedFixture(conflict=False, skip=True) as f:
                f.write_profile(failures=[CASE_IDENTITIES[0]])

                def focused(state):
                    result, changes = implement(state)
                    result["summary"] = f"Affected native lane passed under changed prerequisites, observation {len(f.native.calls)}"
                    return result, changes

                def focused_event():
                    if len(f.native.calls) not in (3, 6, 8):
                        return
                    sid = f.native.calls[-1]["sessionID"]
                    f.native.history[sid][-2]["content"].insert(0, dict(
                        type="tool", id=f"focused-{len(f.native.calls)}", name="shell",
                        state=dict(status="completed", input={"command": "fixture-test failed-lane"},
                                   metadata={"exit": 0}, output=f"affected lane passed {len(f.native.calls)}")))

                f.native.after_post = focused_event
                f.native.steps.extend([implement, readiness, focused, readiness, focused])
                code, held, _ = self.run_target(f)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_NO_PROGRESS"))
                details = f.batch()["details"]
                original_retries = details["same_tree_validation_retries"]
                red = details["last_validation"]
                candidate = details["final_candidate"]
                note = f.config_path.with_name("retry-context.md")
                note.write_text("New independent paired checks: affected lane passed on this tree; "
                                "authorize one further complete qualification without any waiver.")
                if outcome == "dirty":
                    f.repository.write("feature.txt", b"unknown edit\n")

                def assess(state):
                    self.assertEqual(state["current_checkpoint"], candidate["commit"])
                    if outcome == "accept":
                        f.write_profile()
                    elif outcome == "interrupted":
                        f.write_profile(receipt_patch=dict(status="HOLD", exit=1, pending=["later"]),
                                        actual_exit=1)
                    return focused(state)

                def independent(state):
                    self.assertEqual(state["validation_retry"]["operator_approval"]["receipt_id"], red["receipt_id"])
                    if outcome == "reject":
                        return review(state, verdict="hold", missing_evidence=["Premise not established"])
                    return readiness(state)

                f.native.steps.extend([assess, independent, review if outcome in {"accept", "interrupted"} else focused])
                args = ["resume", "--run-id", held["batch_id"], "--retry-validation", "--engineering-context", str(note)]
                if outcome == "interrupted":
                    execute = controller.execute_recipe

                    def interrupted(ctrl, effect, stopped, timeout):
                        execute(ctrl, effect, stopped, timeout)
                        obs = dict(effect["intent"]["validation_observation"], error="validation interrupted")
                        ctrl.store.amend_intent(effect, dict(effect["intent"], validation_observation=obs))
                        return validation.receipt_from_observation(ctrl, effect)

                    with patch.object(controller, "execute_recipe", side_effect=interrupted):
                        code, result, _ = run_cli(args, cwd=f.repository.path)
                    self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_VALIDATION_WRITER_UNKNOWN"))
                    cancelled = result["last_validation"]
                    self.assertEqual(result["consumption"]["validation_runs"], 3)
                    self.assertEqual(len(f.native.calls), 7)
                    self.assertIsNotNone(result["pending_effect"])
                    resume = ["resume", "--run-id", held["batch_id"]]
                    with patch.object(controller, "execute_recipe", side_effect=AssertionError("duplicate validation")):
                        code, still_held, _ = run_cli(resume, cwd=f.repository.path)
                        self.assertEqual((code, still_held["blocker"]["code"]), (3, "DIRECTED_VALIDATION_WRITER_UNKNOWN"))
                        with patch.object(native, "mac_boot", return_value=dict(boot_time=cancelled["created_at"] - 1,
                                                                                 boot_session="old")):
                            code, still_held, _ = run_cli(resume + ["--confirm-reboot"], cwd=f.repository.path)
                        self.assertEqual((code, still_held["blocker"]["code"]), (3, "DIRECTED_BOOT_UNKNOWN"))
                    self.assertEqual(f.batch()["details"]["last_validation"], cancelled)
                    f.write_profile()
                    proof = dict(method="private_root_and_process_groups", root="/tmp/isolated",
                                 groups=[123], observed_at=time.time())
                    with patch.object(controller, "interrupted_validation_cleanup", return_value=proof), \
                         patch.object(native, "mac_boot", side_effect=AssertionError("reboot is not required")):
                        code, result, _ = run_cli(resume, cwd=f.repository.path)
                    self.assertEqual(code, 0, result)
                    self.assertEqual(result["consumption"]["validation_runs"], 4)
                    self.assertEqual(result["accepted_fork"], candidate["commit"])
                    self.assertEqual(len(f.native.calls), 8)
                    self.assertEqual(f.batch()["details"]["same_tree_validation_retries"], original_retries)
                    with store(f) as journal:
                        original = journal.effect(cancelled["receipt_id"])
                        self.assertEqual(original["status"], "completed")
                        self.assertFalse(original["observed"]["execution_complete"])
                        self.assertEqual(original["observed"]["interrupted_cleanup"], proof)
                        restarted = journal.effect(result["last_validation"]["receipt_id"])
                        self.assertEqual(restarted["intent"]["restart_of"], cancelled["receipt_id"])
                    continue
                code, result, _ = run_cli(args, cwd=f.repository.path)
                after = f.batch()["details"]
                self.assertEqual(after["same_tree_validation_retries"], original_retries)
                if outcome == "dirty":
                    self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_WORKSPACE_CHANGED"))
                    self.assertEqual(len(f.native.calls), 5)
                    continue
                self.assertIn("consumption", result, result)
                self.assertEqual(result["consumption"]["validation_runs"], 2 if outcome == "reject" else 3, result.get("blocker"))
                if outcome == "accept":
                    self.assertEqual(code, 0, result)
                    self.assertEqual(result["accepted_fork"], candidate["commit"])
                    self.assertEqual(after["last_validation"]["exit_code"], 0)
                else:
                    self.assertEqual((code, result["blocker"]["code"]), (3, "DIRECTED_ACCEPT_HOLD" if outcome == "reject" else "DIRECTED_NO_PROGRESS"), result.get("blocker"))
                    self.assertEqual(f.repository.ref_value("refs/heads/forksync/first-10"), f.f0)
                if outcome == "red":
                    code, repeated, _ = run_cli(args, cwd=f.repository.path)
                    self.assertEqual((code, repeated["blocker"]["code"]), (3, "DIRECTED_RETRY_SCOPE"))
                    self.assertEqual(len(f.native.calls), 8)
                if outcome != "reject":
                    with store(f) as journal:
                        effect = journal.effect(after["last_validation"]["receipt_id"])
                        self.assertEqual(effect["intent"]["operator_validation_retry"]["receipt_id"], red["receipt_id"])

    def test_retry_requires_new_success_and_independent_review_of_relevance(self):
        for scenario, expected in (("old success", "DIRECTED_NO_PROGRESS"),
                                   ("unrelated", "DIRECTED_ACCEPT_HOLD"),
                                   ("unexplained pass", "DIRECTED_VALIDATION_ASSESSMENT_MISSING")):
            with self.subTest(scenario=scenario), DirectedFixture(conflict=False) as f:
                f.write_profile(failures=[CASE_IDENTITIES[0]])
                repeated = scenario == "old success"

                def propose_retry(state):
                    result, changes = implement(state)
                    result["summary"] = "The working directory is correct. Please retry."
                    return result, changes

                def record_checks():
                    turn = len(f.native.calls)
                    if turn != 3 and not (repeated and turn == 2):
                        return
                    sid = f.native.calls[-1]["sessionID"]
                    parts = f.native.history[sid][-2]["content"]
                    parts.insert(0, dict(type="tool", id=f"pwd-{turn}", name="shell", state=dict(
                        status="completed", input={"command": "pwd"}, metadata={"exit": 0},
                        output=str(f.repository.path))))
                    if repeated and turn == 3:
                        # The read is new, but the successful shell observation is unchanged.
                        parts.insert(1, dict(type="tool", id="read", name="read", state=dict(
                            status="completed", input={"path": "feature.txt"}, output="fork")))

                def assess_retry(state):
                    self.assertEqual(state["review_purpose"], "readiness")
                    self.assertEqual(state["latest_validation"]["exit_code"], 1)
                    repair = json.loads(Path(state["history"]).read_text())[-1]
                    observed, = json.loads(Path(repair["focused_commands"]).read_text())["commands"]
                    self.assertEqual((observed["command"], observed["exit_code"]), ("pwd", 0))
                    if scenario == "unexplained pass":
                        return review(state, validation_assessment=" ")
                    return review(state, verdict="hold", missing_evidence=["No check exercised the failed unit case"])

                f.native.after_post = record_checks
                f.native.steps.extend([implement, readiness, propose_retry, assess_retry])
                code, held, _ = self.run_target(f)
                self.assertEqual((code, held["blocker"]["code"]), (3, expected))
                self.assertEqual(len(f.native.calls), 3 if repeated else 4)
                self.assertEqual(held["consumption"]["validation_runs"], 1)
                self.assertEqual(held["last_validation"]["exit_code"], 1)
                self.assertEqual(f.repository.ref_value("refs/heads/forksync/first-10"), f.f0)

    def test_explicit_config_cannot_declare_unmeasured_f0(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            config = json.loads(f.config_path.read_text())
            policy = config["validation"]["policy"]
            policy["reference_receipts"] = []
            policy["qualification"]["reference_receipt_ids"] = []
            policy["qualification"]["f0_measurement"] = "deferred"
            f.config_path.write_text(json.dumps(config))
            refs = f.repository.text("show-ref")
            code, held = f.command("init")
            self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_CONFIG_INVALID"))
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, [])

    def test_first_use_requires_a_trusted_external_executable_and_existing_profile(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            home = f.root / "fresh-home"
            marker = f.root / "executed"
            outside = f.root / "selected-opencode"
            outside.write_text(f'#!/bin/sh\ntouch "{marker}"\necho 9.8.7\n')
            outside.chmod(0o700)
            inside = f.repository.path / ".git/unsafe"
            inside.symlink_to(outside)
            args = ["run", "--target", f.endpoint]
            database = home / ".local/share/opencode/opencode.db"
            with patch.dict(os.environ, HOME=str(home), OPENCODE_DB="", XDG_DATA_HOME="",
                            XDG_CACHE_HOME="", XDG_STATE_HOME=""):
                code, held, _ = run_cli(args, cwd=f.repository.path, stdin_text=f"{inside}\n\ny\n",
                                        with_checkout=False, terminal=True)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_SETTINGS_INVALID"))
                self.assertFalse(marker.exists())
                for path in (database.parent, home / ".cache", home / ".local/state"):
                    path.mkdir(parents=True)
                answer = f"{f.executable}\nfixture/editor#max\nn\n"
                code, held, _ = run_cli(args, cwd=f.repository.path, stdin_text=answer,
                                        with_checkout=False, terminal=True)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_SETTINGS_INVALID"))
                self.assertFalse(database.exists())
                database.touch()
                code, held, plan = run_cli(args, cwd=f.repository.path, stdin_text=answer,
                                           with_checkout=False, terminal=True)
                self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_APPROVAL_REQUIRED"))
                self.assertIn("'model_id': 'editor'", plan)
                self.assertIn(str(database), plan)
                self.assertEqual(f.native.calls, [])

    def test_default_opencode_falls_back_to_resolved_path_without_selecting_managed_files(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            repo = GitRepository.open(f.repository.path)
            external = f.root / "bin/opencode"
            external.parent.mkdir()
            external.symlink_to(f.executable)
            with patch.dict(os.environ, PATH=str(external.parent) + os.pathsep + os.environ["PATH"]):
                self.assertEqual(first_run.default_opencode(repo), f.executable.resolve())
            # An unavailable local build falls back to the same installed command.
            f.repository.git("remote", "add", "origin", str(f.root / "source"))
            repo = GitRepository.open(f.repository.path)
            real_which = first_run.shutil.which
            def installed_opencode(path):
                return lambda name, *args, **kwargs: path if name == "opencode" else real_which(name, *args, **kwargs)
            with patch.object(first_run.shutil, "which", side_effect=installed_opencode(str(external))):
                self.assertEqual(first_run.default_opencode(repo), f.executable.resolve())
            internal = f.repository.path / ".git/opencode"
            internal.symlink_to(f.executable)
            with patch.object(first_run.shutil, "which", side_effect=installed_opencode(str(internal))):
                self.assertIsNone(first_run.default_opencode(repo))
            with patch.object(first_run.shutil, "which", side_effect=installed_opencode(None)):
                self.assertIsNone(first_run.default_opencode(repo))

    def test_measured_first_run_reuses_local_settings_and_receipt_on_second_update(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.native.steps.extend([implement, readiness, review])
            original = first_run._execute_measurement
            measurements = []

            def measure(*args, **kwargs):
                measurements.append(args[4] if len(args) > 4 else None)
                return original(*args, **kwargs)

            with patch.object(first_run, "_execute_measurement", measure):
                f.retain_settings()
                code, first, progress = run_cli(
                    ["run", "--target", f.endpoint[:10], "--measure-f0", "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, first)
            self.assertEqual(len(measurements), 1)
            destination = "forksync/maintenance"
            final = f.repository.ref_value(f"refs/heads/{destination}")
            self.assertIsNotNone(final)
            self.assertEqual(f.repository.rev_parse(final + "^"), f.endpoint)
            self.assertEqual(f.repository.rev_parse("refs/heads/main"), f.f0)
            self.assertEqual((first["accepted_upstream"], first["accepted_fork"]), (f.endpoint, final))
            self.assertEqual(f.batch()["authority"]["config"]["accepted_upstream"], f.u0)
            self.assertEqual(f.batch()["authority"]["config"]["accepted_fork"], f.f0)
            self.assertTrue(f.batch()["authority"]["internal_config"])
            self.assertIn("Full contract scope", progress)
            self.assertIn(f.endpoint, progress)
            self.assertIn(destination, progress)
            with store(f) as directed:
                retained = directed.local_get("settings")
                evidence = directed.local_get("evidence")
                self.assertEqual(retained["schema_version"], 1)
                self.assertIsInstance(retained["config_files"], dict)
                self.assertEqual(evidence["records"][0]["commit"], f.f0)
                self.assertTrue(evidence["records"][0]["execution_complete"])
                self.assertTrue(evidence["records"][0]["cleanup_verified"])
            first_id = f.batch()["batch_id"]
            f.config_path.unlink()
            f.native.steps.extend([implement, readiness, review])
            with patch.object(first_run, "_execute_measurement", measure):
                code, second, _ = run_cli(
                    ["run", "--target", f.target[:10], "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, second)
            self.assertEqual(len(measurements), 1)
            next_tip = f.repository.ref_value(f"refs/heads/{destination}")
            self.assertEqual(f.repository.rev_parse(next_tip + "^"), f.target)
            self.assertEqual(second["accepted_upstream"], f.target)
            self.assertEqual(second["accepted_fork"], next_tip)
            self.assertEqual(f.batch()["authority"]["repeat_from"], first_id)
            self.assertEqual(f.repository.rev_parse("refs/heads/main"), f.f0)
            self.assertEqual(len(f.native.calls), 6)

    def test_interruption_and_resume_from_frozen_inputs_without_duplicate_work(self):
        for measure_first in (False, True):
            with self.subTest(measure_first=measure_first), DirectedFixture(conflict=False, skip=True) as f:
                f.native.steps.extend([implement, readiness, review])
                original_measure = first_run._execute_measurement
                measurements = []

                def measure(*args, **kwargs):
                    measurements.append(1)
                    return original_measure(*args, **kwargs)

                begin = DirectedStore.begin
                interrupted = []

                def stop_at_validation(directed, batch, kind, intent):
                    effect = begin(directed, batch, kind, intent)
                    if kind == "validation" and not interrupted:
                        interrupted.append(effect["effect_id"])
                        signal.raise_signal(signal.SIGINT)
                    return effect

                with patch.object(first_run, "_execute_measurement", measure), \
                        patch.object(DirectedStore, "begin", stop_at_validation):
                    f.retain_settings(source={"kind": "config", "path": str(f.config_path)})
                    code, held, progress = run_cli(
                        ["run", "--target", f.endpoint[:10], *(["--measure-f0"] if measure_first else []), "--yes"],
                        cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 3, held)
                self.assertTrue(held["blocker"]["stop_requested"])
                self.assertEqual(held["consumption"]["validation_runs"], 0)
                self.assertEqual(len(measurements), int(measure_first))
                self.assertEqual(len(f.native.calls), 2)
                batch_id = held["batch_id"]
                destination = "forksync/maintenance"
                self.assertEqual(f.repository.ref_value(f"refs/heads/{destination}"), f.f0)
                self.assertIn(f"forksync directed resume --checkout {f.repository.path} --run-id {batch_id}",
                              held["blocker"]["next_action"])
                with store(f) as journal:
                    historical = journal.local_get("settings")
                frozen = f.batch()["authority"]
                f.config_path.unlink()
                code, resumed, _ = run_cli(
                    ["resume", "--run-id", batch_id],
                    cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 0, resumed)
                with store(f) as journal:
                    self.assertEqual(journal.local_get("settings"), historical)
                self.assertEqual(f.batch()["authority"], frozen)
                self.assertEqual(len(measurements), int(measure_first))
                self.assertEqual(len(f.native.calls), 3)
                self.assertEqual(resumed["consumption"]["validation_runs"], 1)
                self.assertEqual("f0_qualification" in resumed, not measure_first)
                tip = f.repository.ref_value(f"refs/heads/{destination}")
                self.assertEqual(f.repository.rev_parse(tip + "^"), f.endpoint)

    def test_refusal_keeps_refs_and_never_measures_or_dispatches(self):
        for stdin_text in ("n\n", ""):
            with self.subTest(answer=stdin_text), DirectedFixture(conflict=False, skip=True) as f:
                refs = f.repository.text("show-ref")
                with f.interactive_profile(), patch.object(first_run, "_execute_measurement", side_effect=AssertionError("measured before approval")):
                    code, held, progress = run_cli(
                        ["run", "--target", f.endpoint[:10]],
                        cwd=f.repository.path, terminal=True, stdin_text=f"{f.executable}\n\n{stdin_text}", with_checkout=False)
                self.assertEqual(code, 3, held)
                self.assertEqual(held["blocker"]["code"], "DIRECTED_APPROVAL_REQUIRED")
                self.assertEqual(f.repository.text("show-ref"), refs)
                self.assertEqual(f.native.calls, [])
                self.assertTrue(ref_absent(f, "forksync/maintenance"))
                self.assertIn("Baseline:", progress)
                self.assertIn(f.endpoint, progress)
                self.assertIn("forksync/maintenance", progress)
                self.assertIn("Limits:", progress)
                self.assertIn("Validation:", progress)
                self.assertIn("Full contract scope:", progress)
                with store(f) as directed:
                    self.assertIsNone(directed.local_get("settings"))

    def test_retired_options_are_absent_and_rejected(self):
        for command in ("run", "recommend"):
            with redirect_stdout(StringIO()) as help_text, self.assertRaises(SystemExit) as result:
                cli.main(["directed", command, "--help"])
            self.assertEqual(result.exception.code, 0)
            self.assertNotIn("--settings", help_text.getvalue())
            for option in ("--settings", "--settings-source"):
                with redirect_stderr(StringIO()) as errors, self.assertRaises(SystemExit) as result:
                    cli.main(["directed", command, "--target", "abcdef0", option, "old.json"])
                self.assertEqual(result.exception.code, 2)
                self.assertIn(option, errors.getvalue())

    def test_redirected_selection_and_yes_never_discover_or_probe(self):
        with DirectedFixture() as f, patch.object(first_run, "default_opencode") as discover, \
                patch("forksync.directed.settings.identify_executable") as probe:
            for command in ("run", "recommend"):
                for options in ([], ["--yes"]):
                    code, held, _ = run_cli([command, "--target", f.endpoint, *options], cwd=f.repository.path,
                                            terminal=bool(options), stdin_text=f"{f.executable}\n\ny\n")
                    self.assertEqual((code, held["blocker"]["code"]), (3, "DIRECTED_SETTINGS_REQUIRED"))
            discover.assert_not_called()
            probe.assert_not_called()

    def test_missing_and_ambiguous_inputs_hold_before_work(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            refs = f.repository.text("show-ref")
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("measured")):
                code, missing, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--yes"],
                    cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 3, missing)
                self.assertEqual(missing["blocker"]["code"], "DIRECTED_SETTINGS_REQUIRED")
                code, invalid, _ = run_cli(
                    ["run", "--target", "HEAD", "--yes"],
                    cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 3, invalid)
                self.assertEqual(invalid["blocker"]["code"], "DIRECTED_TARGET_INVALID")
            tree = f.repository.rev_parse("HEAD^{tree}")
            unrelated = f.repository.git("commit-tree", tree, "-m", "unrelated root").stdout.decode().strip()
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("measured")):
                code, missing_base, _ = run_cli(
                    ["run", "--target", unrelated[:10], "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, missing_base)
            self.assertEqual(missing_base["blocker"]["code"], "DIRECTED_BASE_MISSING")
            # A criss-cross history has two verified common bases; do not guess.
            base = f.u0

            def commit(parents, message):
                args = ["commit-tree", tree]
                for parent in parents:
                    args.extend(["-p", parent])
                return f.repository.git(*args, input_bytes=message.encode()).stdout.decode().strip()

            left, right = commit([base], "left"), commit([base], "right")
            first = commit([left, right], "first cross")
            second = commit([right, left], "second cross")
            f.repository.git("branch", "prepared", first)
            f.repository.switch("prepared")
            before = f.repository.text("show-ref")
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("measured")):
                code, ambiguous, _ = run_cli(
                    ["run", "--target", second[:10], "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, ambiguous)
            self.assertEqual(ambiguous["blocker"]["code"], "DIRECTED_BASE_AMBIGUOUS")
            self.assertEqual(f.repository.text("show-ref"), before)
            self.assertEqual(f.native.calls, [])
            self.assertTrue(ref_absent(f, "forksync/maintenance"))

    def test_invalid_and_incomplete_evidence_is_refused_and_valid_evidence_is_reused(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            valid = run_recipe_at(f, f.f0)
            valid_path = f.root / "valid-f0.zip"
            valid_path.write_bytes(valid)
            target_archive = run_recipe_at(f, f.endpoint)
            target_path = f.root / "target-f0.zip"
            target_path.write_bytes(target_archive)
            f.write_profile(stop_before_lanes=True)
            incomplete = run_recipe_at(f, f.f0)
            incomplete_path = f.root / "incomplete-f0.zip"
            incomplete_path.write_bytes(incomplete)
            corrupt_path = f.root / "corrupt-f0.zip"
            corrupt_path.write_bytes(b"not a native receipt archive")
            f.write_profile()
            f.retain_settings()
            refs = f.repository.text("show-ref")
            for path in (corrupt_path, target_path, incomplete_path):
                with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("measured")):
                    code, refused, _ = run_cli(
                        ["run", "--target", f.endpoint[:10],
                         "--f0-evidence", str(path), "--yes"],
                        cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 3, refused)
                self.assertEqual(refused["blocker"]["code"], "DIRECTED_EVIDENCE_INVALID")
                self.assertEqual(f.repository.text("show-ref"), refs)
                self.assertEqual(f.native.calls, [])
            f.native.steps.extend([implement, readiness, review])
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("remeasured")):
                code, accepted, _ = run_cli(
                    ["run", "--target", f.endpoint[:10],
                     "--f0-evidence", str(valid_path), "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, accepted)
            self.assertEqual(f.repository.rev_parse(f.repository.ref_value("refs/heads/forksync/maintenance") + "^"),
                             f.endpoint)
            with store(f) as directed:
                record, = directed.local_get("evidence")["records"]
                self.assertEqual(record["source"]["kind"], "file")
                self.assertEqual(record["exit_code"], 0)

    def test_interrupted_measurement_blocks_migration_and_is_never_replayed(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            marker = f.root / "lane.pid"
            f.write_profile(slow_lane=str(marker))
            refs = f.repository.text("show-ref")
            threads = []
            failures = []

            def interrupt():
                deadline = time.monotonic() + 20
                while not marker.exists() or not marker.stat().st_size:
                    if time.monotonic() > deadline:
                        failures.append("measurement lane never started")
                        return
                    time.sleep(0.02)
                os.kill(os.getpid(), signal.SIGINT)

            sender = threading.Thread(target=interrupt, daemon=True)
            sender.start()
            f.retain_settings()
            code, held, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--measure-f0", "--yes"],
                cwd=f.repository.path, with_checkout=False)
            sender.join(timeout=5)
            self.assertEqual(failures, [])
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_MEASUREMENT_INTERRUPTED")
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertTrue(ref_absent(f, "forksync/maintenance"))
            self.assertEqual(f.native.calls, [])
            lane = int(marker.read_text())
            self.assertTrue(marker.with_suffix(".exit").exists())
            self.assertTrue(native.process_group_absent(lane))
            with store(f) as directed:
                measurement = directed.local_get("measurement")
                self.assertEqual(measurement["status"], "incomplete")
                self.assertFalse(measurement["receipt"]["execution_complete"])
                self.assertTrue(measurement["receipt"]["safe_release"])
                self.assertTrue(measurement["receipt"]["process_cleanup_verified"])
            measurement_count = len(list((f.repository.path / ".git" / "forksync-directed" / "local" / "measurements").iterdir()))
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("replayed measurement")):
                code, blocked, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, blocked)
            self.assertEqual(blocked["blocker"]["code"], "DIRECTED_MEASUREMENT_INCOMPLETE")
            self.assertIn("--recover-measurement", blocked["blocker"]["next_action"])
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, [])
            self.assertEqual(len(list((f.repository.path / ".git" / "forksync-directed" / "local" / "measurements").iterdir())),
                             measurement_count)

    def test_settings_drift_blocks_reuse_without_dispatch(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.config["runtime"]["config_files"] = ["fixture-settings.json"]
            (f.root / "fixture-settings.json").write_text("{}")
            f.native.steps.extend([implement, readiness, review])
            f.retain_settings()
            code, first, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, first)
            destination = "forksync/maintenance"
            tip = f.repository.ref_value(f"refs/heads/{destination}")
            calls = list(f.native.calls)
            (f.root / "fixture-settings.json").write_text('{"changed": true}')
            code, held, _ = run_cli(
                ["run", "--target", f.target[:10], "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_SETTINGS_DRIFT")
            self.assertEqual(f.repository.ref_value(f"refs/heads/{destination}"), tip)
            self.assertEqual(f.native.calls, calls)

    def test_measured_failure_requires_named_mandatory_repair_without_waiver(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.write_profile(failures=[CASE_IDENTITIES[0]])
            refs = f.repository.text("show-ref")
            f.retain_settings()
            code, held, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--measure-f0", "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_F0_REPAIR_REQUIRED")
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, [])
            self.assertTrue(ref_absent(f, "forksync/maintenance"))
            with store(f) as directed:
                record, = directed.local_get("evidence")["records"]
                self.assertEqual(record["exit_code"], 1)
                self.assertTrue(record["execution_complete"])
                self.assertTrue(record["cleanup_verified"])
                measurement = directed.local_get("measurement")
                self.assertEqual(measurement["status"], "completed")
            code, retry, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual((code, retry["blocker"]["code"]), (3, "DIRECTED_F0_REPAIR_REQUIRED"))
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, [])
            # Supplying the named repair reuses the retained measured evidence.
            from forksync.outcomes import Hold
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("remeasured")), \
                    patch.object(DirectedStore, "create", side_effect=Hold(
                        "fixture stop after preparation", code="FIXTURE_STOP", stage="fixture")):
                code, stopped, _ = run_cli(
                    ["run", "--target", f.endpoint[:10],
                     "--mandatory-repair", "Repair the named fixture assertion before final ACCEPT.", "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, stopped)
            self.assertEqual(stopped["blocker"]["code"], "FIXTURE_STOP")
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, [])

    def test_pending_run_is_not_replaced_retired_or_adopted(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.native.ack_loss = "admitted"
            f.native.steps.append(implement)
            f.retain_settings()
            code, held, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, held)
            batch = f.batch()
            batch_id = batch["batch_id"]
            pending = None
            with store(f) as directed:
                pending = directed.pending()
            self.assertIsNotNone(pending)
            self.assertEqual(pending["kind"], "prompt")
            calls = list(f.native.calls)
            refs = f.repository.text("show-ref")
            code, refused, _ = run_cli(
                ["run", "--target", f.target[:10], "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, refused)
            self.assertEqual(refused["blocker"]["code"], "DIRECTED_BATCH_EXISTS")
            self.assertEqual(f.batch()["batch_id"], batch_id)
            with store(f) as directed:
                self.assertEqual(directed.pending()["effect_id"], pending["effect_id"])
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, calls)
            self.assertEqual(f.repository.ref_value("refs/heads/forksync/maintenance"), f.f0)

    def test_approved_runtime_config_drift_after_measurement_is_refused(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            external = f.root / "fixture-settings.json"
            external.write_text("{}")
            f.config["runtime"]["config_files"] = ["fixture-settings.json"]
            f.retain_settings()
            approved_sha = digest(external.read_bytes())
            f.native.steps.extend([implement, readiness, review])
            original = first_run._execute_measurement

            def measured(*args, **kwargs):
                result = original(*args, **kwargs)
                external.write_text('{"changed": true}')
                return result

            refs = f.repository.text("show-ref")
            with patch.object(first_run, "_execute_measurement", side_effect=measured):
                code, held, progress = run_cli(
                    ["run", "--target", f.endpoint[:10], "--measure-f0"],
                    cwd=f.repository.path,
                    stdin_text="y\n", with_checkout=False)
            self.assertEqual(code, 3, held)
            self.assertEqual(held["blocker"]["code"], "DIRECTED_FREEZE_FAILED")
            self.assertIn("fixture-settings.json", held["blocker"]["message"])
            self.assertIn(approved_sha, progress)
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, [])
            self.assertTrue(ref_absent(f, "forksync/maintenance"))
            with store(f) as directed:
                self.assertIsNone(directed.batch())
                retained = directed.local_get("settings")
                self.assertEqual(retained["config_files"]["fixture-settings.json"], approved_sha)
                self.assertEqual(directed.local_get("measurement")["status"], "completed")

            external.write_text("{}")
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("remeasured")):
                code, accepted, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, accepted)
            self.assertEqual(len(f.native.calls), 3)
            tip = f.repository.ref_value("refs/heads/forksync/maintenance")
            self.assertEqual(f.repository.rev_parse(tip + "^"), f.endpoint)
            authority = f.batch()["authority"]
            self.assertEqual(authority["runtime_files"]["fixture-settings.json"]["sha256"], approved_sha)

    def test_final_validation_displays_native_recipe_command(self):
        with DirectedFixture(conflict=False) as f:
            f.write_profile(announce=True)
            f.native.steps.extend([implement, readiness, review])
            code, result, progress = self.run_target(f)
            self.assertEqual(code, 0, result.get("blocker"))
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertIn("Validation | [fixture-unit] starting", progress)
            self.assertNotIn("private diagnostic sentinel", progress)
            self.assertNotIn("Measurement |", progress)

    def test_measurement_progress_uses_complete_command_notices_and_one_terminal_line(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "stderr"
            display = StringIO()
            display.isatty = lambda: True
            with redirect_stderr(display), patch.object(first_run.time, "monotonic", return_value=100) as clock:
                progress = first_run._MeasurementProgress(root, "fixture", lambda: False)
                path.write_bytes(b"private diagnostic sentinel\n[packages-core] starting")
                clock.return_value = 102
                progress.waiting(path, path.stat().st_size)
                self.assertIn("no recipe command reported yet", display.getvalue())
                with path.open("ab") as stream:
                    stream.write(b"\n")
                progress.waiting(path, path.stat().st_size)
                self.assertIn("Measurement | [packages-core] starting", display.getvalue())
                clock.return_value = 103
                progress.waiting(path, path.stat().st_size)
                self.assertEqual(progress.path.read_text().count("[packages-core] starting"), 1)
                clock.return_value = 104
                progress.waiting(path, path.stat().st_size)
                self.assertIn("Measurement waiting | last recipe: [packages-core] starting", progress.path.read_text())
                # The sample must retain exit and test/cleanup observations,
                # but never display arbitrary stderr or a partial next notice.
                with path.open("ab") as stream:
                    stream.write(b"[packages-core] exit=1 test_ok=False ok=False\n"
                                 b"[packages-cli] start")
                progress.waiting(path, path.stat().st_size)
                progress("Measurement complete | exit 1", permanent=True)
                self.assertIn("[packages-core] exit=1 test_ok=False ok=False", progress.path.read_text())
                self.assertNotIn("private diagnostic sentinel", display.getvalue() + progress.path.read_text())
                self.assertNotIn("packages-cli", display.getvalue() + progress.path.read_text())
                self.assertNotIn("bytes output", display.getvalue() + progress.path.read_text())
                self.assertEqual(display.getvalue().count("\n"), 2)
                self.assertIn("\r\033[K", display.getvalue())
                self.assertIn(b"private diagnostic sentinel", path.read_bytes())

    def test_measurement_progress_throttles_plain_waiting_notices(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "stderr"
            path.write_bytes(b"[locked-install] starting\n")
            display = StringIO()
            with redirect_stderr(display), patch.object(first_run.time, "monotonic", return_value=100) as clock:
                progress = first_run._MeasurementProgress(root, "fixture", lambda: False)
                progress.waiting(path, path.stat().st_size)
                clock.return_value = 110
                progress.waiting(path, path.stat().st_size)
                self.assertNotIn("Measurement waiting", display.getvalue())
                clock.return_value = 115
                progress.waiting(path, path.stat().st_size)
                self.assertIn("Measurement waiting | last recipe: [locked-install] starting", display.getvalue())
                self.assertNotIn("\r", display.getvalue())
                self.assertEqual(progress.path.read_text().count("Measurement waiting"), 1)

    def test_measurement_live_status_and_explicit_recovery_after_interrupt(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            marker = f.root / "lane.pid"
            f.write_profile(slow_lane=str(marker))
            root = Path(__file__).resolve().parents[2]
            environment = dict(os.environ, PYTHONPATH=str(root / "src"))
            self.assertTrue({"TELEGRAM", "TELEGRAM_CHAT_ID"}.isdisjoint(environment))
            f.retain_settings()
            child = subprocess.Popen(
                [sys.executable, "-m", "forksync", "directed", "run",
                 "--checkout", str(f.repository.path), "--target", f.endpoint[:10], "--measure-f0",
                 "--yes", "--json"],
                cwd=f.repository.path, env=environment,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                deadline = time.monotonic() + 30
                while (not marker.exists() or not marker.stat().st_size) and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(marker.exists() and marker.stat().st_size)
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    with store(f) as directed:
                        measurement = directed.local_get("measurement")
                    if isinstance(measurement, dict) and measurement.get("status") == "running":
                        break
                    time.sleep(0.02)
                self.assertEqual(measurement["status"], "running")
                code, live, _ = run_cli(["status"], cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 0, live)
                self.assertEqual(live["operation"], "measurement")
                self.assertIn(live["status"], {"partial", "active"})
                self.assertEqual(live["activity"]["event"], "running")
                self.assertEqual(live["measurement"]["state"], "live")
                log_path = Path(live["measurement"]["log_path"])
                self.assertTrue(log_path.is_file())
                self.assertIn("Measurement F0", log_path.read_text())
                self.assertIn("log ", log_path.read_text())
                deadline = time.monotonic() + 4
                while "[fixture-slow] starting" not in log_path.read_text() and time.monotonic() < deadline:
                    time.sleep(.02)
                child.send_signal(signal.SIGINT)
                stdout, stderr = child.communicate(timeout=40)
                self.assertIn("Measurement | [fixture-slow] starting", stderr)
                self.assertIn("Measurement | [fixture-slow] starting", log_path.read_text())
                self.assertNotIn("bytes output", stderr + log_path.read_text())
                self.assertEqual((log_path.parent / "stderr").read_bytes(), b"[fixture-slow] starting\n")
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait(timeout=5)
            self.assertEqual(child.returncode, 3, stdout + stderr)
            interrupted = json.loads(stdout)
            self.assertEqual(interrupted["blocker"]["code"], "DIRECTED_MEASUREMENT_INTERRUPTED")
            code, stopped, _ = run_cli(["status"], cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, stopped)
            self.assertEqual(stopped["status"], "hold")
            self.assertEqual(stopped["operation"], "measurement")
            self.assertEqual(stopped["measurement"]["state"], "stopped_incomplete")
            self.assertTrue(stopped["measurement"]["recoverable"])
            self.assertIn("--recover-measurement", stopped["next_action"])
            self.assertTrue(ref_absent(f, "forksync/maintenance"))
            refs = f.repository.text("show-ref")
            code, refused = f.command("init")
            self.assertEqual(code, 3, refused)
            self.assertEqual(refused["blocker"]["code"], "DIRECTED_MEASUREMENT_INCOMPLETE")
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, [])

            f.write_profile()
            f.native.steps.extend([implement, readiness, review])
            code, recovered, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--recover-measurement", "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, recovered)
            with store(f) as directed:
                history = directed.local_get("measurement_history")["records"]
                self.assertEqual(len(history), 1)
                self.assertEqual(history[0]["status"], "incomplete")
                self.assertEqual(history[0]["resolution"], "operator-authorized-fresh-attempt")
                self.assertTrue((Path(history[0]["streams"]) / "receipt.json").is_file())
                self.assertEqual(directed.local_get("measurement")["status"], "completed")
            self.assertEqual(len(list((f.repository.path / ".git" / "forksync-directed" /
                                      "local" / "measurements").iterdir())), 2)
            self.assertEqual(len(f.native.calls), 3)
            tip = f.repository.ref_value("refs/heads/forksync/maintenance")
            self.assertEqual(f.repository.rev_parse(tip + "^"), f.endpoint)

    def test_valid_f0_zip_recovers_stopped_measurement_without_replay(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            remote = f.root / "backup.git"
            f.repository.git("init", "--bare", str(remote))
            f.repository.git("remote", "add", "origin", str(remote))
            marker = f.root / "lane.pid"
            f.write_profile(slow_lane=str(marker))
            # Use the existing foreground interruption pattern.
            def interrupt():
                deadline = time.monotonic() + 20
                while not marker.exists() or not marker.stat().st_size:
                    if time.monotonic() > deadline:
                        return
                    time.sleep(0.02)
                os.kill(os.getpid(), signal.SIGINT)
            f.retain_settings()
            sender = threading.Thread(target=interrupt, daemon=True)
            sender.start()
            code, held, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--measure-f0", "--yes"],
                cwd=f.repository.path, with_checkout=False)
            sender.join(timeout=5)
            self.assertEqual(code, 3, held)
            with store(f) as directed:
                self.assertTrue(directed.local_get("measurement")["receipt"]["safe_release"])
            f.repository.git("push", "origin", "main")
            f.write_profile()
            archive = run_recipe_at(f, f.f0)
            archive_path = f.root / "verified-f0.zip"
            archive_path.write_bytes(archive)
            f.native.steps.extend([implement, readiness, review])
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("replayed measurement")):
                code, accepted, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--f0-evidence", str(archive_path), "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, accepted)
            with store(f) as directed:
                history = directed.local_get("measurement_history")["records"]
                self.assertEqual(history[0]["resolution"], "superseded-by-verified-f0-evidence")
                self.assertIsNone(directed.local_get("measurement"))
                evidence, = directed.local_get("evidence")["records"]
                self.assertEqual(evidence["source"]["kind"], "file")
                self.assertEqual(evidence["commit"], f.f0)
            self.assertEqual(len(f.native.calls), 3)
            tip = f.repository.ref_value("refs/heads/forksync/maintenance")
            self.assertEqual(f.repository.rev_parse(tip + "^"), f.endpoint)

    def test_unknown_measurement_writer_blocks_recovery_and_replacement_evidence(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            marker = f.root / "lane.pid"
            f.write_profile(slow_lane=str(marker))
            def interrupt():
                deadline = time.monotonic() + 20
                while not marker.exists() or not marker.stat().st_size:
                    if time.monotonic() > deadline:
                        return
                    time.sleep(0.02)
                os.kill(os.getpid(), signal.SIGINT)
            f.retain_settings()
            sender = threading.Thread(target=interrupt, daemon=True)
            sender.start()
            with patch.object(first_run, "group_gone", return_value=False):
                code, held, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--measure-f0", "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            sender.join(timeout=5)
            self.assertEqual(code, 3, held)
            with store(f) as directed:
                measurement = directed.local_get("measurement")
                self.assertEqual(measurement["status"], "incomplete")
                self.assertFalse(measurement["receipt"]["safe_release"])
                self.assertFalse(measurement["receipt"]["process_cleanup_verified"])
            f.write_profile()
            archive_path = f.root / "verified-f0.zip"
            archive_path.write_bytes(run_recipe_at(f, f.f0))
            refs = f.repository.text("show-ref")
            calls = list(f.native.calls)
            code, status_payload, _ = run_cli(["status"], cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, status_payload)
            self.assertEqual(status_payload["blocker"]["code"], "DIRECTED_MEASUREMENT_UNRESOLVED")
            self.assertEqual(status_payload["measurement"]["state"], "unknown_incomplete")
            self.assertFalse(status_payload["measurement"]["recoverable"])
            for arguments in (
                ["run", "--target", f.endpoint[:10], "--yes"],
                ["run", "--target", f.endpoint[:10], "--f0-evidence", str(archive_path), "--yes"],
                ["run", "--target", f.endpoint[:10], "--recover-measurement", "--yes"],
            ):
                code, refused, _ = run_cli(arguments, cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 3, refused)
                self.assertEqual(refused["blocker"]["code"], "DIRECTED_MEASUREMENT_UNRESOLVED")
                self.assertEqual(f.repository.text("show-ref"), refs)
                self.assertEqual(f.native.calls, calls)
            code, refused = f.command("init")
            self.assertEqual(code, 3, refused)
            self.assertEqual(refused["blocker"]["code"], "DIRECTED_MEASUREMENT_UNRESOLVED")
            self.assertEqual(f.repository.text("show-ref"), refs)
            with store(f) as directed:
                self.assertEqual(directed.local_get("measurement")["status"], "incomplete")
                self.assertIsNone(directed.local_get("measurement_history"))

    def test_repeat_rejects_changed_choices_before_work_and_honors_repair(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.native.steps.extend([implement, readiness, review])
            f.retain_settings()
            code, first, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, first)
            destination = "forksync/maintenance"
            tip = f.repository.ref_value(f"refs/heads/{destination}")
            accepted_batch = f.batch()
            evidence_zip = accepted_batch["details"]["last_validation"]["archive"]["path"]
            refs = f.repository.text("show-ref")
            calls = list(f.native.calls)
            for arguments, code_name in (
                (["--measure-f0", "--yes"], "DIRECTED_F0_MEASURE_SCOPE"),
                (["--destination", "forksync/other", "--yes"], "DIRECTED_DESTINATION_CHANGED"),
                (["--upstream", f.u0, "--yes"], "DIRECTED_UPSTREAM_CHANGED"),
                (["--f0-evidence", evidence_zip, "--yes"], "DIRECTED_EVIDENCE_CHANGED"),
                (["--destination", "forksync/other", "--mandatory-repair",
                  "Repair baseline defect #777", "--yes"], "DIRECTED_DESTINATION_CHANGED"),
            ):
                with self.subTest(arguments=arguments):
                    code, refused, _ = run_cli(
                        ["run", "--target", f.target[:10], *arguments],
                        cwd=f.repository.path, with_checkout=False)
                    self.assertEqual(code, 3, refused)
                    self.assertEqual(refused["blocker"]["code"], code_name)
                    if code_name in {"DIRECTED_DESTINATION_CHANGED", "DIRECTED_UPSTREAM_CHANGED"}:
                        self.assertIn("fresh clone", refused["blocker"]["next_action"])
                    self.assertEqual(f.repository.text("show-ref"), refs)
                    self.assertEqual(f.native.calls, calls)
                    self.assertEqual(f.batch()["batch_id"], accepted_batch["batch_id"])
                    self.assertEqual(f.repository.ref_value(f"refs/heads/{destination}"), tip)
                    self.assertTrue(ref_absent(f, "forksync/other"))

            f.native.steps.extend([implement, readiness, review])
            code, accepted, _ = run_cli(
                ["run", "--target", f.target[:10], "--mandatory-repair",
                 "Repair baseline defect #777", "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, accepted)
            scope = f.batch()["authority"]["config"]["validation"]["policy"]["qualification"]["approved_scope"]
            self.assertIn("Repair baseline defect #777", scope)
            self.assertIn("MANDATORY F0 REPAIR (FR-011)", scope)
            self.assertEqual(f.repository.ref_value(f"refs/heads/{destination}") != tip, True)
            self.assertEqual(f.repository.rev_parse(f.repository.ref_value(f"refs/heads/{destination}") + "^"),
                             f.target)
            self.assertTrue(ref_absent(f, "forksync/other"))
            self.assertEqual(len(f.native.calls), len(calls) + 3)

    def test_product_commits_start_a_new_baseline_without_rebinding_acceptance(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            original = f.repository.path
            f.native.steps.extend([implement, readiness, review])
            f.retain_settings()
            code, first, _ = run_cli(
                ["run", "--target", f.endpoint, "--yes"],
                cwd=original, with_checkout=False)
            self.assertEqual(code, 0, first)
            accepted_batch = f.batch()
            with store(f) as journal:
                accepted = journal.accepted(accepted_batch["project_id"])

            f.repository.switch("product", create_from=first["accepted_fork"])
            f.repository.write("product.txt", b"new product behavior\n")
            product = f.repository.commit("New product behavior")
            refs = f.repository.text("show-ref")
            calls = list(f.native.calls)
            code, refused, _ = run_cli(["run", "--target", f.target, "--yes"],
                                       cwd=original, with_checkout=False)
            self.assertEqual((code, refused["blocker"]["code"]), (3, "DIRECTED_START_DIRTY"))
            self.assertIn("fresh clone of this branch", refused["blocker"]["next_action"])
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, calls)
            self.assertEqual(f.batch()["batch_id"], accepted_batch["batch_id"])

            clone = f.root / "next-maintenance"
            f.repository.git("clone", "--no-hardlinks", "--branch", "product", str(original), str(clone))
            f.repository.path = clone
            try:
                f.native.steps.extend([implement, readiness, review])
                with f.interactive_profile():
                    code, second, _ = run_cli(
                        ["run", "--target", f.target, "--upstream", f.endpoint,
                         "--destination", "forksync/next"],
                        cwd=clone, terminal=True, stdin_text=f"{f.executable}\nfixture/editor#max\ny\n", with_checkout=False)
                self.assertEqual(code, 0, second)
                self.assertEqual(second["accepted_upstream"], f.target)
                # Fresh product baseline includes both fork-only commits by default.
                self.assertEqual(f.batch()["authority"]["config"]["reference_series"],
                                 [first["accepted_fork"], product])
                series = second["final_candidate"]["series"]
                self.assertEqual(len(series), 2)
                self.assertEqual(f.repository.rev_parse(series[0] + "^"), f.target)
                self.assertEqual(f.repository.rev_parse(series[1] + "^"), series[0])
                self.assertEqual(second["accepted_fork"], series[1])
                for reference, delivered in zip([first["accepted_fork"], product], series, strict=True):
                    original_raw = f.repository.git("cat-file", "commit", reference).stdout
                    delivered_raw = f.repository.git("cat-file", "commit", delivered).stdout
                    self.assertEqual(original_raw.split(b"\n\n", 1)[1], delivered_raw.split(b"\n\n", 1)[1])
                self.assertEqual(second["f0_qualification"]["commit"], product)
                self.assertEqual(second["f0_qualification"]["status"], "unmeasured")
                self.assertEqual(second["consumption"]["validation_runs"], 1)
                self.assertEqual(f.batch()["authority"]["references"], {})
                self.assertEqual((clone / "product.txt").read_bytes(), b"new product behavior\n")
                self.assertEqual(f.repository.rev_parse("refs/heads/product"), product)
            finally:
                f.repository.path = original
            self.assertEqual(f.repository.text("show-ref"), refs)
            with store(f) as journal:
                self.assertEqual(journal.accepted(accepted_batch["project_id"]), accepted)

    def test_target_resolves_commit_object_id_not_same_named_ref(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            refs = f.repository.text("show-ref")
            prefix = f.endpoint[:7]
            f.repository.git("branch", prefix, f.target)
            f.retain_settings()
            code, plan_refused, progress = run_cli(
                ["run", "--target", prefix],
                cwd=f.repository.path, stdin_text="n\n", with_checkout=False)
            self.assertEqual(code, 3, plan_refused)
            self.assertEqual(plan_refused["blocker"]["code"], "DIRECTED_APPROVAL_REQUIRED")
            self.assertIn(f"E={f.endpoint}", progress)
            self.assertNotIn(f"E={f.target}", progress)
            self.assertEqual(f.native.calls, [])
            # A branch-only hex name is not a commit object ID.
            branch_only = "deadbeef"
            while f.repository.git("rev-parse", "--disambiguate=" + branch_only,
                                   check=False).stdout.strip():
                branch_only = branch_only[:-1] + format((int(branch_only[-1], 16) + 1) % 16, "x")
            f.repository.git("branch", branch_only, f.target)
            before = f.repository.text("show-ref")
            code, refused, _ = run_cli(
                ["run", "--target", branch_only, "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, refused)
            self.assertEqual(refused["blocker"]["code"], "DIRECTED_TARGET_INVALID")
            self.assertEqual(f.repository.text("show-ref"), before)
            self.assertEqual(f.native.calls, [])

    def test_effective_model_binding_from_accepted_amendment_is_reused(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.native.steps.extend([implement, readiness, readiness, review])
            begin = DirectedStore.begin
            interrupted = []

            def stop_at_validation(directed, batch, kind, intent):
                effect = begin(directed, batch, kind, intent)
                if kind == "validation" and not interrupted:
                    interrupted.append(effect["effect_id"])
                    signal.raise_signal(signal.SIGINT)
                return effect

            with patch.object(DirectedStore, "begin", stop_at_validation):
                f.retain_settings()
                code, held, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, held)
            batch_id = held["batch_id"]
            code, accepted, _ = run_cli(
                ["resume", "--run-id", batch_id, "--replace-model", "accept=fixture/alternate#max"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, accepted)
            self.assertEqual(accepted["consumption"]["validation_runs"], 1)
            reviews = [t for t in f.batch()["details"]["turns"] if t["role"] == "accept"]
            self.assertEqual([(t["purpose"], t["manifest"]["binding"]["model_id"]) for t in reviews],
                             [("readiness", "reviewer"), ("readiness", "alternate"), ("final", "alternate")])
            with store(f) as directed:
                retained = directed.local_get("settings")
                self.assertEqual(retained["settings"]["runtime"]["accept"]["model_id"], "reviewer")
            f.native.steps.extend([implement, readiness, review])
            code, next_update, _ = run_cli(
                ["run", "--target", f.target[:10], "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, next_update)
            self.assertEqual(f.batch()["authority"]["config"]["runtime"]["accept"]["model_id"], "alternate")
            with store(f) as directed:
                retained = directed.local_get("settings")
                self.assertEqual(retained["settings"]["runtime"]["accept"]["model_id"], "alternate")
            destination = f.repository.ref_value("refs/heads/forksync/maintenance")
            self.assertEqual(f.repository.rev_parse(destination + "^"), f.target)


if __name__ == "__main__":
    unittest.main()
