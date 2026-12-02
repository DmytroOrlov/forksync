import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from forksync.config import PreparedSnapshot
from forksync.ids import content_sha256
from forksync.state.persistence import Persistence

REPO_ROOT = Path(__file__).resolve().parents[2]


class FoundationRestartTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-restart-")
        self.root = Path(self.directory.name).resolve()
        self.state_path = self.root / "state.db"

    def tearDown(self):
        self.directory.cleanup()

    def test_new_process_recovers_durable_state_and_extends_it(self):
        persistence = Persistence(self.state_path).initialize()
        project = persistence.repositories.create_project("restart-project")
        redacted = "{}"
        prepared = PreparedSnapshot(
            scope="project",
            project_id=project.project_id,
            version=1,
            payload={},
            redacted_json=redacted,
            content_hash=content_sha256(redacted.encode()),
        )
        snapshot = persistence.repositories.create_config_snapshot(prepared)
        persistence.repositories.activate_config(project.project_id, snapshot.config_id)
        run = persistence.repositories.create_run(
            project.project_id, "main", snapshot.config_id
        )
        runtime = persistence.repositories.create_runtime_installation(
            installation_path="/runtime",
            realpath="/runtime",
            sha256="a" * 64,
            version="1.0",
        )
        profile = persistence.repositories.create_execution_profile(
            runtime.runtime_id,
            provider="provider",
            model="model",
            agent="implement",
            focus="enabled",
        )
        session_id = "restart-session"
        persistence.repositories.create_agent_session(
            run.run_id,
            profile.execution_profile_id,
            runtime.runtime_id,
            "implementation",
            session_id=session_id,
        )
        operation = persistence.journal.intend(
            run.run_id,
            "session_create",
            session_id,
            "session_create",
            intent={"session_id": session_id},
            preconditions={"run_id": run.run_id},
        )
        persistence.journal.start(operation.operation_id)
        persistence.journal.complete(
            operation.operation_id,
            observed={"session_id": session_id},
            result={"session_id": session_id},
        )
        attempt = persistence.repositories.prepare_dispatch(
            run.run_id,
            profile.execution_profile_id,
            session_id,
            role="implementation",
            kind="implementation",
            request_hash=content_sha256(b"restart request"),
            requested_identity={"model": "model"},
            prior_session_state={},
            admission_identity={"request": "admitted"},
        )
        persistence.repositories.mark_potentially_sent(attempt.attempt_id)
        artifact = persistence.artifacts.put_bytes(
            b"parent evidence", "text/plain"
        )
        resource = self.root / "repository"
        resource.mkdir()
        lease = persistence.leases.acquire(
            resource,
            project.project_id,
            run_id=run.run_id,
            owner_pid=100,
            owner_start="start-100",
        )

        child_script = """
import json
import sys
from forksync.state.persistence import Persistence

state_path, run_id, attempt_id, artifact_id, lease_id = sys.argv[1:]
persistence = Persistence(state_path)
version = persistence.verify()
run = persistence.repositories.get_run(run_id)
attempt = persistence.repositories.get_dispatch_attempt(attempt_id)
artifact = persistence.artifacts.get(artifact_id).decode("utf-8")
lease = persistence.leases.get(lease_id)
project = persistence.repositories.create_project("child-project")
child_artifact = persistence.artifacts.put_bytes(b"child evidence", "text/plain")
print(json.dumps({
    "schema_version": version,
    "run_id": run.run_id,
    "attempt_phase": attempt.phase,
    "attempt_outcome": attempt.execution_outcome,
    "artifact": artifact,
    "lease_owner": lease.owner_pid,
    "lease_status": lease.status,
    "child_project_id": project.project_id,
    "child_artifact_id": child_artifact.artifact_id,
}))
"""
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(REPO_ROOT / "src")
        completed = subprocess.run(
            [
                sys.executable,
                "-c",
                child_script,
                str(self.state_path),
                run.run_id,
                attempt.attempt_id,
                artifact.artifact_id,
                lease.lease_id,
            ],
            cwd=REPO_ROOT,
            env=environment,
            capture_output=True,
            text=True,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["run_id"], run.run_id)
        self.assertEqual(payload["attempt_phase"], "potentially_sent")
        self.assertEqual(payload["attempt_outcome"], "unknown")
        self.assertEqual(payload["artifact"], "parent evidence")
        self.assertEqual(payload["lease_owner"], 100)
        self.assertEqual(payload["lease_status"], "active")

        parent = Persistence(self.state_path).verify()
        self.assertEqual(parent, 1)
        reopened = Persistence(self.state_path)
        self.assertEqual(
            reopened.repositories.get_project(payload["child_project_id"]).human_id,
            "child-project",
        )
        self.assertEqual(
            reopened.artifacts.get(payload["child_artifact_id"]), b"child evidence"
        )
        self.assertEqual(
            reopened.repositories.get_dispatch_attempt(attempt.attempt_id).phase,
            "potentially_sent",
        )
        self.assertEqual(reopened.leases.get(lease.lease_id).owner_pid, 100)
