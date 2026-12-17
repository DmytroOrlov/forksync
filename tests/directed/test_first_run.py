"""First directed update through the public CLI with disposable fixtures."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import threading
import time
import unittest
from unittest.mock import patch

from forksync import cli
from forksync.directed import first_run, native
from forksync.directed.settings import load_source
from forksync.directed.state import DirectedStore, canonical, digest
from forksync.git_engine import GitRepository
from tests.support.directed_fixture import DirectedFixture, implement, review


class Cwd:
    def __init__(self, path):
        self.path = str(path)

    def __enter__(self):
        self.previous = os.getcwd()
        os.chdir(self.path)

    def __exit__(self, *args):
        os.chdir(self.previous)


def run_cli(arguments, *, cwd, stdin_text="", with_checkout=True):
    stdout, stderr = StringIO(), StringIO()
    argv = ["directed", *arguments]
    if with_checkout and "--checkout" not in arguments:
        argv.extend(["--checkout", str(cwd)])
    with Cwd(cwd), redirect_stdout(stdout), redirect_stderr(stderr), \
            patch("sys.stdin", StringIO(stdin_text)):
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


def prior_checkout_with_settings(f, destination):
    source = f.config_path
    repository = GitRepository.open(f.repository.path)
    record = load_source(source, repository)
    state = destination / ".git" / "forksync-directed"
    state.mkdir(parents=True)
    database = sqlite3.connect(state / "state.db")
    try:
        database.execute("CREATE TABLE local_state (key TEXT PRIMARY KEY, value_json TEXT NOT NULL)")
        database.execute("INSERT INTO local_state VALUES ('settings', ?)", (canonical(record),))
        database.commit()
    finally:
        database.close()
    return destination


def store(f):
    return DirectedStore(GitRepository.open(f.repository.path).layout)


def ref_absent(f, name):
    return f.repository.git("show-ref", "--verify", "--quiet", f"refs/heads/{name}", check=False).returncode != 0


class FirstRunTests(unittest.TestCase):
    def test_clean_first_run_reuses_prior_checkout_settings_then_second_update_without_source(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            prior = prior_checkout_with_settings(f, f.root / "prior-checkout")
            f.native.steps.extend([implement, review])
            original = first_run._execute_measurement
            measurements = []

            def measure(*args, **kwargs):
                measurements.append(args[4] if len(args) > 4 else None)
                return original(*args, **kwargs)

            with patch.object(first_run, "_execute_measurement", measure):
                code, first, progress = run_cli(
                    ["run", "--target", f.endpoint[:10], "--settings-source", str(prior), "--yes"],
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
            # The original settings source may go away after confirmation.
            for path in sorted(prior.rglob("*"), reverse=True):
                path.unlink() if path.is_file() else path.rmdir()
            prior.rmdir()
            f.config_path.unlink()
            f.native.steps.extend([implement, review])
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
            self.assertEqual(len(f.native.calls), 4)

    def test_interruption_and_resume_from_frozen_inputs_without_duplicate_work(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.native.steps.extend([implement, review])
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
                code, held, progress = run_cli(
                    ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path), "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, held)
            self.assertTrue(held["blocker"]["stop_requested"])
            self.assertEqual(held["consumption"]["validation_runs"], 0)
            self.assertEqual(len(measurements), 1)
            self.assertEqual(len(f.native.calls), 1)
            batch_id = held["batch_id"]
            destination = "forksync/maintenance"
            self.assertEqual(f.repository.ref_value(f"refs/heads/{destination}"), f.f0)
            self.assertIn(f"forksync directed resume --checkout {f.repository.path} --run-id {batch_id}",
                          held["blocker"]["next_action"])
            f.config_path.unlink()
            code, resumed, _ = run_cli(
                ["resume", "--run-id", batch_id],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 0, resumed)
            self.assertEqual(len(measurements), 1)
            self.assertEqual(len(f.native.calls), 2)
            self.assertEqual(resumed["consumption"]["validation_runs"], 1)
            tip = f.repository.ref_value(f"refs/heads/{destination}")
            self.assertEqual(f.repository.rev_parse(tip + "^"), f.endpoint)

    def test_refusal_keeps_refs_and_never_measures_or_dispatches(self):
        for stdin_text in ("n\n", ""):
            with self.subTest(answer=stdin_text), DirectedFixture(conflict=False, skip=True) as f:
                refs = f.repository.text("show-ref")
                with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("measured before approval")):
                    code, held, progress = run_cli(
                        ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path)],
                        cwd=f.repository.path, stdin_text=stdin_text, with_checkout=False)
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
                    ["run", "--target", "HEAD", "--settings-source", str(f.config_path), "--yes"],
                    cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 3, invalid)
                self.assertEqual(invalid["blocker"]["code"], "DIRECTED_TARGET_INVALID")
            tree = f.repository.rev_parse("HEAD^{tree}")
            unrelated = f.repository.git("commit-tree", tree, "-m", "unrelated root").stdout.decode().strip()
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("measured")):
                code, missing_base, _ = run_cli(
                    ["run", "--target", unrelated[:10], "--settings-source", str(f.config_path), "--yes"],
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
                    ["run", "--target", second[:10], "--settings-source", str(f.config_path), "--yes"],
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
            refs = f.repository.text("show-ref")
            for path in (corrupt_path, target_path, incomplete_path):
                with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("measured")):
                    code, refused, _ = run_cli(
                        ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path),
                         "--f0-evidence", str(path), "--yes"],
                        cwd=f.repository.path, with_checkout=False)
                self.assertEqual(code, 3, refused)
                self.assertEqual(refused["blocker"]["code"], "DIRECTED_EVIDENCE_INVALID")
                self.assertEqual(f.repository.text("show-ref"), refs)
                self.assertEqual(f.native.calls, [])
            f.native.steps.extend([implement, review])
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("remeasured")):
                code, accepted, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path),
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
            code, held, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path), "--yes"],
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
            measurement_count = len(list((f.repository.path / ".git" / "forksync-directed" / "local" / "measurements").iterdir()))
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("replayed measurement")):
                code, blocked, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path), "--yes"],
                    cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, blocked)
            self.assertEqual(blocked["blocker"]["code"], "DIRECTED_MEASUREMENT_INCOMPLETE")
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, [])
            self.assertEqual(len(list((f.repository.path / ".git" / "forksync-directed" / "local" / "measurements").iterdir())),
                             measurement_count)

    def test_settings_drift_blocks_reuse_without_dispatch(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            f.config["runtime"]["config_files"] = ["fixture-settings.json"]
            (f.root / "fixture-settings.json").write_text("{}")
            f.write_config()
            f.native.steps.extend([implement, review])
            code, first, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path), "--yes"],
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
            # A changed explicit source is also a changed choice, never adopted silently.
            (f.root / "fixture-settings.json").write_text("{}")
            changed = f.root / "changed-settings.json"
            f.config["validation"]["environment"] = {"FIXTURE_PROFILE": str(f.root / "other-profile.json")}
            changed.write_text(canonical(f.config))
            code, refused, _ = run_cli(
                ["run", "--target", f.target[:10], "--settings-source", str(changed), "--scope", "Changed"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, refused)
            self.assertEqual(refused["blocker"]["code"], "DIRECTED_SETTINGS_DRIFT")
            self.assertEqual(f.repository.ref_value(f"refs/heads/{destination}"), tip)
            self.assertEqual(f.native.calls, calls)

    def test_measured_failure_requires_named_mandatory_repair_without_waiver(self):
        with DirectedFixture(conflict=False, skip=True) as f:
            from tests.support.directed_fixture import CASE_IDENTITIES
            f.write_profile(failures=[CASE_IDENTITIES[0]])
            refs = f.repository.text("show-ref")
            code, held, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path), "--yes"],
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
            # Supplying the named repair reuses the retained measured evidence.
            from forksync.outcomes import Hold
            with patch.object(first_run, "_execute_measurement", side_effect=AssertionError("remeasured")), \
                    patch.object(DirectedStore, "create", side_effect=Hold(
                        "fixture stop after preparation", code="FIXTURE_STOP", stage="fixture")):
                code, stopped, _ = run_cli(
                    ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path),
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
            code, held, _ = run_cli(
                ["run", "--target", f.endpoint[:10], "--settings-source", str(f.config_path), "--yes"],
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
                ["run", "--target", f.target[:10], "--settings-source", str(f.config_path), "--yes"],
                cwd=f.repository.path, with_checkout=False)
            self.assertEqual(code, 3, refused)
            self.assertEqual(refused["blocker"]["code"], "DIRECTED_BATCH_EXISTS")
            self.assertEqual(f.batch()["batch_id"], batch_id)
            with store(f) as directed:
                self.assertEqual(directed.pending()["effect_id"], pending["effect_id"])
            self.assertEqual(f.repository.text("show-ref"), refs)
            self.assertEqual(f.native.calls, calls)
            self.assertEqual(f.repository.ref_value("refs/heads/forksync/maintenance"), f.f0)


if __name__ == "__main__":
    unittest.main()
