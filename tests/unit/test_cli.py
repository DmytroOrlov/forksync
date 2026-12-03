import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from forksync.cli import main
from forksync.state.persistence import Persistence

REPO_ROOT = Path(__file__).resolve().parents[2]

VALID_TOML = """
[security]
require_bundled_ca = true
allow_system_config_hashes = []
require_read_only_review = true
require_controller_git = true
runtime_home = "state/runtime/home"

[limits]
max_wall_seconds = 86400
max_model_calls = 1000
max_retries = 3
max_cost_usd = 50

[runtime.profiles.terra-low]
executable = "/independent/path/opencode"
expected_version = "0.0.0-dev-202612021305"
expected_sha256 = "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
dependency_closure = "state/runtime/terra-low/closure.json"
model = "provider/model#variant"
agent = "implement"
focus = "enabled"
config_dir = "state/runtime/terra-low/config"
role_agents = { planning = "plan", implementation = "implement", review = "review" }
command_allowlist = ["speckit.plan", "speckit.tasks"]

[calibration]
strategy = "bounded-hold-grow-reduce"
min_samples = 3
allow_transfer = true
transfer_requires_compatible_profile = true
"""


class CliTests(unittest.TestCase):
    def test_help(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            with self.assertRaises(SystemExit) as raised:
                main(["--help"])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn("doctor", output.getvalue())

    def test_doctor_reports_unproven_runtime(self):
        with tempfile.TemporaryDirectory(prefix="forksync-cli-initial-") as directory:
            environment = {
                "FORKSYNC_CONFIG": str(Path(directory) / "missing-config.toml"),
                "FORKSYNC_STATE": str(Path(directory) / "missing-state.db"),
            }
            with mock.patch.dict(os.environ, environment):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    result = main(["doctor", "--json"])

        payload = json.loads(output.getvalue())
        self.assertEqual(result, 3)
        self.assertEqual(payload["exit_code"], result)
        self.assertEqual(payload["status"], "blocked")
        self.assertEqual(payload["schema_version"], "1.0")
        self.assertEqual(payload["command"], "doctor")
        self.assertTrue(payload["unproven"])
        self.assertEqual(payload["data"]["scope"], "foundation")
        self.assertNotEqual(payload["status"], "accepted")


class DoctorFoundationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-doctor-")
        self.root = Path(self.directory.name).resolve()
        self.state_path = self.root / "state.db"
        self.config_path = self.root / "config.toml"
        self.config_path.write_text(VALID_TOML, encoding="utf-8")

    def tearDown(self):
        self.directory.cleanup()

    def _run_json(self, *extra):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = main(
                [
                    "doctor",
                    "--json",
                    "--state",
                    str(self.state_path),
                    "--config",
                    str(self.config_path),
                    *extra,
                ]
            )
        return result, json.loads(output.getvalue())

    def test_missing_state_is_not_created(self):
        result, payload = self._run_json()
        self.assertFalse(self.state_path.exists())
        self.assertEqual(result, 3)
        self.assertEqual(payload["status"], "blocked")
        self.assertEqual(payload["data"]["state"]["status"], "missing")
        self.assertEqual(payload["data"]["config"]["status"], "ok")
        codes = {diagnostic["code"] for diagnostic in payload["diagnostics"]}
        self.assertIn("HOLD_STATE_NOT_INITIALIZED", codes)
        self.assertIn("HOLD_RUNTIME_NOT_IMPLEMENTED", codes)

    def test_existing_schema_is_observed_without_mutation(self):
        Persistence(self.state_path).initialize()
        before = hashlib.sha256(self.state_path.read_bytes()).hexdigest()
        before_stat = self.state_path.stat()
        result, payload = self._run_json()
        after = hashlib.sha256(self.state_path.read_bytes()).hexdigest()
        after_stat = self.state_path.stat()
        self.assertEqual(result, 3)
        self.assertEqual(payload["data"]["state"]["version"], 2)
        self.assertEqual(payload["data"]["state"]["journal_mode"], "wal")
        self.assertTrue(payload["data"]["state"]["foreign_keys"])
        self.assertEqual(payload["data"]["config"]["profiles"], ["terra-low"])
        self.assertEqual(before, after)
        self.assertEqual(before_stat.st_mtime_ns, after_stat.st_mtime_ns)
        self.assertEqual(list(self.root.glob("state.db.backup-*")), [])

    def test_newer_schema_is_refused_without_migration(self):
        Persistence(self.state_path).initialize()
        with Persistence(self.state_path).transaction() as connection:
            connection.execute("UPDATE schema_meta SET version = 3 WHERE version = 2")
        before = hashlib.sha256(self.state_path.read_bytes()).hexdigest()
        result, payload = self._run_json()
        self.assertEqual(result, 3)
        self.assertEqual(payload["data"]["state"]["status"], "incompatible")
        self.assertEqual(
            payload["data"]["state"]["code"], "SCHEMA_NEWER_THAN_CONTROLLER"
        )
        self.assertEqual(hashlib.sha256(self.state_path.read_bytes()).hexdigest(), before)
        self.assertEqual(list(self.root.glob("state.db.backup-*")), [])

    def test_invalid_configuration_is_invalid(self):
        self.config_path.write_text("[limits]\nmax_retries = -1\n", encoding="utf-8")
        result, payload = self._run_json()
        self.assertEqual(result, 2)
        self.assertEqual(payload["status"], "invalid")
        self.assertEqual(payload["data"]["config"]["status"], "invalid")
        self.assertFalse(self.state_path.exists())

    def test_missing_configuration_is_a_hold(self):
        self.config_path.unlink()
        result, payload = self._run_json()
        self.assertEqual(result, 3)
        codes = {diagnostic["code"] for diagnostic in payload["diagnostics"]}
        self.assertIn("HOLD_CONFIG_MISSING", codes)

    def test_json_does_not_leak_secret_fields(self):
        secret_config = VALID_TOML.replace(
            'agent = "implement"',
            'agent = "implement"\napi_key = "supersecret"',
            1,
        )
        self.config_path.write_text(secret_config, encoding="utf-8")
        result, payload = self._run_json()
        self.assertEqual(result, 2)
        self.assertNotIn("supersecret", json.dumps(payload))

    def test_module_entry_point_subprocess_json_and_exit_status(self):
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(REPO_ROOT / "src")
        environment["FORKSYNC_STATE"] = str(self.state_path)
        environment["FORKSYNC_CONFIG"] = str(self.config_path)
        completed = subprocess.run(
            [sys.executable, "-m", "forksync", "doctor", "--json"],
            cwd=REPO_ROOT,
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 3)
        self.assertNotIn("Traceback", completed.stderr)
        self.assertFalse(completed.stdout.startswith("ForkSync:"))
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["exit_code"], completed.returncode)
        self.assertEqual(payload["status"], "blocked")
        self.assertEqual(payload["data"]["state"]["status"], "missing")
        self.assertFalse(self.state_path.exists())

    def test_module_entry_point_human_output_matches_exit_code(self):
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(REPO_ROOT / "src")
        environment["FORKSYNC_STATE"] = str(self.state_path)
        environment["FORKSYNC_CONFIG"] = str(self.config_path)
        completed = subprocess.run(
            [sys.executable, "-m", "forksync", "doctor"],
            cwd=REPO_ROOT,
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 3)
        self.assertTrue(completed.stdout.startswith("ForkSync: blocked"))
        self.assertNotIn("Traceback", completed.stderr)
