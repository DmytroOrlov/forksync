"""Behavioral checks for the compact durable store and canonical OS lock."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from forksync.git_engine import GitRepository
from forksync.outcomes import Hold, SecurityViolation
from forksync.store import (
    FrozenAuthority,
    RepositoryLock,
    Store,
)
from tests.support.git_fixture import build_merge_fixture


def _authority() -> FrozenAuthority:
    return FrozenAuthority(
        contract_sha256="a" * 64,
        keepers_sha256="b" * 64,
        seams_sha256="c" * 64,
        profile_identity={
            "name": "fixture-profile",
            "provider": "fixture",
            "model": "fixture-model",
            "variant": "fixture-variant",
        },
        constitution_version="2.0.0",
        validation_authority={"commands": [["python3", "-m", "unittest"]]},
    )


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = build_merge_fixture()
        self.addCleanup(self.fixture.repository.close)
        self.lock = RepositoryLock.acquire(self.fixture.repository.path)
        self.addCleanup(self.lock.release)
        self.repository = GitRepository.open(self.fixture.repository.path)
        self.store = Store(self.fixture.repository.root / "state.db")
        self.addCleanup(self.store.close)
        self.project = self.store.register_project(
            self.lock,
            "prj_store",
            accepted_upstream_commit=self.fixture.base,
            accepted_fork_commit=self.fixture.fork,
            authority=_authority(),
        )
        self.run = self.store.create_run(
            self.lock,
            self.repository,
            "run_store",
            project_id=self.project.project_id,
            pinned_target_commit=self.fixture.target,
            limits={"wall_seconds": 3600, "turns": 10, "retries": 2},
            original_branch="main",
        )
        self.attempt = self.store.start_endpoint_attempt(
            self.lock,
            self.repository,
            "att_store",
            run_id=self.run.run_id,
            endpoint_commit=self.fixture.endpoint,
        )

    def _effect(self, operation_id: str = "op_store_test"):
        return self.store.begin_effect(
            self.lock,
            project_id=self.project.project_id,
            run_id=self.run.run_id,
            attempt_id=self.attempt.attempt_id,
            candidate_id=None,
            operation_kind="test_effect",
            authority={"test": True},
            expected_before={"ref": "refs/forksync/test", "object": None},
            expected_after={"ref": "refs/forksync/test", "object": self.fixture.target},
            recovery={"action": "observe exact state"},
            operation_id=operation_id,
        )

    def test_reopen_preserves_exact_identities_and_one_effect(self) -> None:
        effect = self._effect()
        self.store.start_effect(self.lock, effect.operation_id)
        self.store.record_effect_observation(
            self.lock,
            effect.operation_id,
            {"observation": "first", "source": "writer"},
        )
        self.store.consume_run(self.lock, self.run.run_id, turns=2)
        path = self.store.path
        self.store.close()
        self.addCleanup(lambda: None)
        reopened = Store(path)
        attempt = reopened.get_attempt(self.attempt.attempt_id)
        pending = reopened.pending_effect(project_id=self.project.project_id)
        self.assertIsNotNone(pending)
        self.assertEqual(pending.operation_id, effect.operation_id)
        self.assertEqual(pending.status, "started")
        self.assertEqual(pending.expected_after["object"], self.fixture.target)
        self.assertEqual(pending.observations[0]["observation"], "first")
        self.assertEqual(attempt.endpoint_commit, self.fixture.endpoint)
        self.assertEqual(reopened.get_run(self.run.run_id).consumption["turns"], 2)
        reopened.close()

    def test_one_pending_effect_and_contradictions_are_preserved(self) -> None:
        effect = self._effect()
        with self.assertRaises(Hold) as raised:
            self._effect("op_store_second")
        self.assertEqual(raised.exception.code, "STORE_EFFECT_PENDING")
        self.store.record_effect_observation(
            self.lock,
            effect.operation_id,
            {"observed_ref": "refs/forksync/test", "object": self.fixture.fork},
            status="ambiguous",
        )
        self.store.record_effect_observation(
            self.lock,
            effect.operation_id,
            {"observed_ref": "refs/forksync/test", "object": self.fixture.target},
        )
        preserved = self.store.get_effect(effect.operation_id)
        self.assertEqual(len(preserved.observations), 2)
        self.assertEqual(
            preserved.observations[0]["object"], self.fixture.fork
        )
        self.assertEqual(
            preserved.observations[1]["object"], self.fixture.target
        )
        self.assertEqual(preserved.status, "ambiguous")
        with self.assertRaises(Hold):
            self._effect("op_store_third")
        self.store.record_effect_observation(
            self.lock,
            effect.operation_id,
            {"resolution": "manual"},
            status="completed",
        )
        replacement = self._effect("op_store_fourth")
        self.assertEqual(replacement.status, "intended")

    def test_alias_safe_lock_and_boolean_proof_rejected(self) -> None:
        alias = self.fixture.repository.root / "alias-repo"
        alias.symlink_to(self.fixture.repository.path)
        with self.assertRaises(Hold) as raised:
            RepositoryLock.acquire(alias)
        self.assertEqual(raised.exception.code, "LOCK_HELD")
        with self.assertRaises(SecurityViolation) as raised:
            self.store.begin_effect(
                True,  # type: ignore[arg-type]
                project_id=self.project.project_id,
                run_id=self.run.run_id,
                attempt_id=self.attempt.attempt_id,
                candidate_id=None,
                operation_kind="test_effect",
                authority={},
                expected_before={},
                expected_after={},
                recovery={},
            )
        self.assertEqual(raised.exception.code, "LOCK_NOT_HELD")
        self.lock.release()
        released = RepositoryLock.acquire(self.fixture.repository.path)
        released.release()
        with self.assertRaises(SecurityViolation):
            released.require_held()
        second = RepositoryLock.acquire(alias)
        second.release()

    def test_native_prompt_identity_and_observations_survive_restart(self) -> None:
        self.store.record_assignment(
            self.lock,
            "asn_prompt",
            attempt_id=self.attempt.attempt_id,
            scope_paths=(b"conflict.txt",),
        )
        model_effect = self.store.begin_effect(
            self.lock,
            project_id=self.project.project_id,
            run_id=self.run.run_id,
            attempt_id=self.attempt.attempt_id,
            candidate_id=None,
            operation_kind="model_turn",
            authority={"assignment": "asn_prompt"},
            expected_before={"prompt": "not dispatched"},
            expected_after={"prompt": "observation pending"},
            recovery={"action": "reconcile the acknowledged turn"},
        )
        intent = {
            "session_id": "ses_fixture",
            "prompt_message_id": "msg_fixture",
            "attempt_id": "try_fixture",
            "request_hash": "d" * 64,
        }
        self.store.record_prompt_intent(
            self.lock,
            "asn_prompt",
            intent,
            operation_id=model_effect.operation_id,
        )
        self.store.record_turn_dispatch(
            self.lock, "try_fixture", {"acknowledgement_type": "prompt"}
        )
        self.store.record_turn_observation(
            self.lock,
            "try_fixture",
            {
                "session_id": "ses_fixture",
                "prompt_message_id": "msg_fixture",
                "assistant_message_ids": ["msg_answer"],
                "outcome": "succeeded",
            },
            status="observed",
        )
        path = self.store.path
        self.store.close()
        reopened = Store(path)
        turn = reopened.get_native_turn("try_fixture")
        self.assertEqual(turn["session_id"], "ses_fixture")
        self.assertEqual(turn["prompt_message_id"], "msg_fixture")
        self.assertEqual(turn["request_hash"], "d" * 64)
        self.assertEqual(turn["status"], "observed")
        self.assertEqual(turn["operation_id"], model_effect.operation_id)
        self.assertEqual(len(turn["observations"]), 2)
        self.assertEqual(
            reopened.pending_effect().operation_id, model_effect.operation_id
        )
        self.assertEqual(
            turn["observations"][1]["assistant_message_ids"], ["msg_answer"]
        )
        reopened.close()

    def test_pinned_target_and_assignment_ownership_are_durable(self) -> None:
        second = self.store.start_endpoint_attempt(
            self.lock,
            self.repository,
            "att_store_second",
            run_id=self.run.run_id,
            endpoint_commit=self.fixture.endpoint_clean,
        )
        self.assertEqual(
            second.ultimate_target_commit, self.run.pinned_target_commit
        )
        with self.assertRaises(Hold) as raised:
            self.store.start_endpoint_attempt(
                self.lock,
                self.repository,
                "att_outside_target",
                run_id=self.run.run_id,
                endpoint_commit=self.fixture.fork,
            )
        self.assertEqual(raised.exception.code, "GIT_ENDPOINT_BEYOND_TARGET")
        self.store.record_assignment(
            self.lock,
            "asn_owned",
            attempt_id=self.attempt.attempt_id,
            scope_paths=(b"conflict.txt",),
        )
        with self.assertRaises(SecurityViolation) as raised:
            self.store.assignment_scope(
                "asn_owned",
                run_id=self.run.run_id,
                attempt_id=second.attempt_id,
            )
        self.assertEqual(
            raised.exception.code, "STORE_ASSIGNMENT_OWNERSHIP_MISMATCH"
        )
        with self.assertRaises(Hold) as raised:
            self.store.record_assignment(
                self.lock,
                "asn_owned",
                attempt_id=second.attempt_id,
                scope_paths=(b"conflict.txt",),
            )
        self.assertEqual(raised.exception.code, "STORE_ASSIGNMENT_CONFLICT")

    def test_pending_effect_blocks_another_run(self) -> None:
        effect = self._effect()
        with self.assertRaises(Hold) as raised:
            self.store.create_run(
                self.lock,
                self.repository,
                "run_other",
                project_id=self.project.project_id,
                pinned_target_commit=self.fixture.target,
                limits={"turns": 2},
                original_branch="main",
            )
        self.assertEqual(raised.exception.code, "STORE_EFFECT_PENDING")
        self.assertEqual(self.store.get_effect(effect.operation_id).status, "intended")

    def test_limits_do_not_reset_across_attempts(self) -> None:
        self.store.consume_run(self.lock, self.run.run_id, turns=4)
        second = self.store.start_endpoint_attempt(
            self.lock,
            self.repository,
            "att_store_second",
            run_id=self.run.run_id,
            endpoint_commit=self.fixture.endpoint_clean,
        )
        self.assertNotEqual(second.attempt_id, self.attempt.attempt_id)
        self.store.consume_run(self.lock, self.run.run_id, turns=2)
        run = self.store.get_run(self.run.run_id)
        self.assertEqual(run.consumption["turns"], 6)
        self.assertEqual(run.limits["turns"], 10)
        with self.assertRaises(Hold) as raised:
            self.store.consume_run(self.lock, self.run.run_id, turns=5)
        self.assertEqual(raised.exception.code, "RUN_BUDGET_EXHAUSTED")
        self.assertEqual(
            self.store.get_run(self.run.run_id).consumption["turns"], 11
        )


class UnknownSchemaTests(unittest.TestCase):
    def test_unknown_schema_holds_without_rewriting(self) -> None:
        with tempfile.TemporaryDirectory(prefix="forksync-store-schema-") as directory:
            path = Path(directory) / "unknown.db"
            connection = sqlite3.connect(path)
            connection.execute("CREATE TABLE unrelated(value TEXT)")
            connection.execute("INSERT INTO unrelated VALUES ('preserve')")
            connection.commit()
            connection.close()
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaises(Hold) as raised:
                Store(path)
            self.assertEqual(raised.exception.code, "STORE_SCHEMA_UNKNOWN")
            after = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(before, after)
            connection = sqlite3.connect(path)
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            value = connection.execute("SELECT value FROM unrelated").fetchone()[0]
            connection.close()
            self.assertEqual(tables, {"unrelated"})
            self.assertEqual(value, "preserve")

    def test_missing_one_effect_index_holds_without_rewriting(self) -> None:
        with tempfile.TemporaryDirectory(prefix="forksync-store-index-") as directory:
            path = Path(directory) / "index.db"
            store = Store(path)
            store.close()
            connection = sqlite3.connect(path)
            connection.execute("DROP INDEX one_unresolved_pending_effect")
            connection.commit()
            connection.close()
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaises(Hold) as raised:
                Store(path)
            self.assertEqual(raised.exception.code, "STORE_SCHEMA_UNSUPPORTED")
            after = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(before, after)
            connection = sqlite3.connect(path)
            indexes = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='index'"
                )
            }
            connection.close()
            self.assertNotIn("one_unresolved_pending_effect", indexes)

    def test_incompatible_version_holds_without_rewriting(self) -> None:
        with tempfile.TemporaryDirectory(prefix="forksync-store-version-") as directory:
            path = Path(directory) / "version.db"
            store = Store(path)
            store.close()
            connection = sqlite3.connect(path)
            connection.execute("UPDATE store_schema SET version = 999")
            connection.commit()
            connection.close()
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaises(Hold) as raised:
                Store(path)
            self.assertEqual(raised.exception.code, "STORE_SCHEMA_UNSUPPORTED")
            after = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(before, after)
            connection = sqlite3.connect(path)
            version = connection.execute(
                "SELECT version FROM store_schema"
            ).fetchone()[0]
            connection.close()
            self.assertEqual(version, 999)


if __name__ == "__main__":
    unittest.main()
