"""Mechanical checks for the one approved net-delta draft mechanism."""

from __future__ import annotations

import os
import subprocess
import sys
import unittest

from forksync.git_engine import (
    ConflictStage,
    GitRepository,
    OperationAuthority,
    inspect_repository_layout,
    parse_merge_tree_output,
)
from forksync.outcomes import Hold, SecurityViolation
from forksync.store import RepositoryLock
from tests.support.git_fixture import (
    PATHSPEC_DECOY,
    PATHSPEC_PATH,
    WEIRD_PATH,
    build_merge_fixture,
)


class DraftEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fixture = build_merge_fixture()
        self.addCleanup(self.fixture.repository.close)
        self.repository = GitRepository.open(self.fixture.repository.path)
        self.lock = RepositoryLock.acquire(self.fixture.repository.path)
        self.addCleanup(self.lock.release)

    def authority(
        self,
        *,
        endpoint: str | None = None,
        target: str | None = None,
        attempt: str = "att_draft",
        branch: str = "main",
    ) -> OperationAuthority:
        return OperationAuthority(
            project_id="prj_draft",
            run_id="run_draft",
            attempt_id=attempt,
            checkout=self.fixture.repository.path,
            accepted_upstream=self.fixture.base,
            accepted_fork=self.fixture.fork,
            selected_endpoint=endpoint or self.fixture.endpoint,
            ultimate_target=target or self.fixture.target,
            original_branch="main",
            original_head=self.fixture.fork,
            expected_branch=branch,
            expected_head=self.fixture.fork,
        )

    def test_observation_uses_content_not_stale_index_stat_cache(self) -> None:
        checkout = self.fixture.repository
        path = checkout.path / "clean.txt"
        baseline = self.repository.observe()
        self.assertTrue(baseline.clean)
        index = checkout.path / ".git" / "index"
        index_before = index.read_bytes()
        stat = path.stat()
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 5_000_000_000))
        # Git can report a dirty stat cache even when porcelain reports no
        # content changes. Observation must not write the index to fix it.
        self.assertEqual(self.repository.run(["diff-files", "--quiet", "--"], allowed=(0, 1)).returncode, 1)
        self.assertEqual(self.repository.observe().snapshot(), baseline.snapshot())
        self.assertEqual(index.read_bytes(), index_before)

        checkout.write("clean.txt", b"changed content\n")
        dirty = self.repository.observe()
        self.assertFalse(dirty.clean)
        self.assertFalse(dirty.worktree_matches_index)
        self.assertEqual(dirty.changed_paths, (b"clean.txt",))
        checkout.git("add", "clean.txt")
        staged = self.repository.observe()
        self.assertFalse(staged.clean)
        self.assertFalse(staged.index_matches_head)
        self.assertTrue(staged.worktree_matches_index)
        checkout.write("clean.txt", b"second change\n")
        self.assertFalse(self.repository.observe().worktree_matches_index)

    def test_checkpoint_and_staging_recovery_do_not_walk_ignored_dependencies(self) -> None:
        from unittest.mock import patch

        checkout = self.fixture.repository
        (checkout.path / ".git" / "info" / "exclude").write_text("node_modules/\n")
        checkout.write("node_modules/cache/keep", b"ignored dependency bytes\n")
        checkout.write("conflict.txt", b"resolved conflict\n")
        before_refs = checkout.text("show-ref")
        run = self.repository.run

        def no_ignored_walk(arguments, **kwargs):
            if arguments[:3] == ["ls-files", "--others", "--ignored"]:
                self.fail("ordinary checkpoint walked the ignored dependency tree")
            return run(arguments, **kwargs)

        with patch.object(self.repository, "run", side_effect=no_ignored_walk):
            expected = self.repository.inspect_workspace_changes(self.lock, self.authority())
            self.assertEqual(expected.changed_paths, (b"conflict.txt",))
            prepared = self.repository.stage_workspace_changes(
                self.lock, self.authority(), expected
            )
            # A failed acknowledgement can leave exact staged work. The same
            # checkpoint observation must recover it without an ignored scan.
            recovered = self.repository.reconcile_workspace_staging(
                self.lock, self.authority(), expected.snapshot()
            )
        self.assertEqual(recovered.tree, prepared.tree)
        self.assertEqual(recovered.parent, self.fixture.fork)
        self.assertEqual(recovered.changed_paths, (b"conflict.txt",))
        self.assertEqual(checkout.text("show-ref"), before_refs)
        self.assertEqual((checkout.path / "node_modules/cache/keep").read_bytes(), b"ignored dependency bytes\n")
        self.assertEqual(checkout.text("show", f"{recovered.commit}:conflict.txt"), "resolved conflict")

    def test_rollback_observes_fresh_ignored_collision_before_restore(self) -> None:
        checkout = self.fixture.repository
        (checkout.path / ".git" / "info" / "exclude").write_text("target.txt/\n")
        before_refs = checkout.text("show-ref")
        self.assertTrue(self.repository.observe().clean)
        # This appeared after a normal workspace observation. A restore to
        # the target would replace the directory with a tracked file.
        checkout.write("target.txt/unknown", b"unknown ignored bytes\n")
        with self.assertRaises(Hold) as raised:
            self.repository.rollback_to_anchor(
                self.lock, self.authority(), self.fixture.target,
                (b"clean.txt", b"conflict.txt", b"gone.txt", b"rename-old.txt", b"rename-new.txt",
                 b"pure-old.txt", b"pure-new.txt", WEIRD_PATH, b"binary.bin", b"mid.txt", b"target.txt"),
            )
        self.assertEqual(raised.exception.code, "GIT_IGNORED_WORK_COLLISION")
        self.assertEqual((checkout.path / "target.txt/unknown").read_bytes(), b"unknown ignored bytes\n")
        self.assertEqual(checkout.text("show-ref"), before_refs)
        self.assertTrue(self.repository.observe().clean)

    def test_clean_draft_and_sole_endpoint_parent(self) -> None:
        authority = self.authority(
            endpoint=self.fixture.endpoint_clean,
            target=self.fixture.endpoint_clean,
            attempt="att_clean",
        )
        draft = self.repository.prepare_draft(self.lock, authority)
        self.assertEqual(draft.exit_code, 0)
        self.assertTrue(draft.clean)
        self.assertEqual(draft.stages, ())
        self.assertEqual(draft.messages, ())
        self.assertEqual(
            self.repository.object_type(draft.result_tree), "tree"
        )
        initial = self.repository.create_provisional_commit(
            self.lock, authority, draft.result_tree
        )
        self.assertEqual(initial.tree, draft.result_tree)
        self.assertEqual(initial.parents, (self.fixture.endpoint_clean,))

    def test_conflicted_draft_preserves_exact_stage_and_message_evidence(self) -> None:
        authority = self.authority()
        draft = self.repository.prepare_draft(self.lock, authority)
        self.assertEqual(draft.exit_code, 1)
        self.assertFalse(draft.clean)
        self.assertEqual(len(draft.stages), 13)
        self.assertEqual(len(draft.conflicted_paths), 5)
        self.assertEqual(
            draft.stage_numbers(b"conflict.txt"), (1, 2, 3)
        )
        self.assertEqual(draft.stage_numbers(b"gone.txt"), (1, 3))
        self.assertEqual(
            draft.stage_numbers(b"rename-old.txt"), (1, 3)
        )
        self.assertEqual(draft.stage_numbers(WEIRD_PATH), (1, 2, 3))
        self.assertEqual(draft.stage_numbers(b"binary.bin"), (1, 2, 3))

        for stage_number, revision in (
            (1, self.fixture.base),
            (2, self.fixture.endpoint),
            (3, self.fixture.fork),
        ):
            stage = next(
                item
                for item in draft.stages_for(b"conflict.txt")
                if item.stage == stage_number
            )
            self.assertEqual(stage.mode, "100644")
            self.assertEqual(
                self.repository.read_blob(stage.object_id),
                self.repository.read_blob(
                    self.fixture.repository.blob_at(revision, "conflict.txt")
                ),
            )

        message_types = {message.message_type for message in draft.messages}
        self.assertIn("Auto-merging", message_types)
        self.assertIn("CONFLICT (contents)", message_types)
        self.assertIn("CONFLICT (binary)", message_types)
        self.assertIn("CONFLICT (modify/delete)", message_types)
        content_message = next(
            message
            for message in draft.messages
            if message.message_type == "CONFLICT (contents)"
            and b"conflict.txt" in message.paths
        )
        self.assertIn("Merge conflict in conflict.txt", content_message.text)
        weird_messages = draft.messages_for(WEIRD_PATH)
        self.assertTrue(any(item.message_type == "Auto-merging" for item in weird_messages))
        self.assertTrue(
            any(item.message_type == "CONFLICT (contents)" for item in weird_messages)
        )
        self.assertTrue(
            any(WEIRD_PATH in item.paths for item in draft.messages)
        )

        rename = next(
            change
            for change in self.repository.changed_paths(
                self.fixture.base, self.fixture.endpoint
            )
            if change.kind == "renamed"
        )
        self.assertEqual(rename.previous_path, b"pure-old.txt")
        self.assertEqual(rename.path, b"pure-new.txt")
        self.assertEqual(
            self.fixture.repository.blob_at(self.fixture.base, b"pure-old.txt"),
            self.fixture.repository.blob_at(
                self.fixture.endpoint, b"pure-new.txt"
            ),
        )

        initial = self.repository.create_provisional_commit(
            self.lock, authority, draft.result_tree
        )
        self.assertEqual(initial.parents, (self.fixture.endpoint,))
        self.assertEqual(initial.tree, draft.result_tree)

    def test_malformed_or_inconsistent_merge_tree_output_fails_closed(self) -> None:
        tree = "a" * 40
        object_id = "b" * 40
        valid_clean = (tree + "\0\0").encode()
        self.assertEqual(parse_merge_tree_output(valid_clean, 0).result_tree, tree)
        valid_stage = (
            f"{tree}\0"
            f"100644 {object_id} 1\tconflict.txt\0"
            "\0"
            f"1\0conflict.txt\0CONFLICT (contents)\0content conflict\0"
        ).encode()
        self.assertEqual(len(parse_merge_tree_output(valid_stage, 1).stages), 1)

        cases = {
            "missing_NUL": (tree + "\0").encode(),
            "bad_tree": ("z" * 40 + "\0\0").encode(),
            "missing_separator": (
                tree + "\0" + f"100644 {object_id} 1\tpath\0"
            ).encode(),
            "truncated_message": (
                tree + "\0\0" + f"2\0path\0TYPE\0text\0"
            ).encode(),
            "bad_count": (
                tree + "\0\0" + f"1x\0path\0TYPE\0text\0"
            ).encode(),
            "bad_mode": (
                tree + "\0" + f"040000 {object_id} 1\tpath\0" + "\0"
            ).encode(),
            "bad_stage": (
                tree + "\0" + f"100644 {object_id} 4\tpath\0" + "\0"
            ).encode(),
            "clean_with_stage": (
                tree + "\0" + f"100644 {object_id} 1\tpath\0" + "\0"
            ).encode(),
            "extra_empty": (tree + "\0\0\0").encode(),
        }
        for label, output in cases.items():
            with self.subTest(label=label):
                with self.assertRaises(Hold):
                    parse_merge_tree_output(output, 0 if label == "clean_with_stage" else 1)
        with self.assertRaises(Hold) as raised:
            parse_merge_tree_output(valid_clean, 2)
        self.assertEqual(raised.exception.code, "GIT_MERGE_TREE_FAILED")

    def test_admission_rejects_wrong_state_and_unheld_lock(self) -> None:
        with self.assertRaises(SecurityViolation) as raised:
            self.repository.prepare_draft(True, self.authority())  # type: ignore[arg-type]
        self.assertEqual(raised.exception.code, "GIT_LOCK_NOT_HELD")

        class CallableProof:
            def require_held(self, layout) -> None:
                return None

        with self.assertRaises(SecurityViolation) as raised:
            self.repository.prepare_draft(CallableProof(), self.authority())
        self.assertEqual(raised.exception.code, "GIT_LOCK_NOT_HELD")

        with self.assertRaises(Hold) as raised:
            self.repository.prepare_draft(
                self.lock, self.authority(branch="not-main")
            )
        self.assertEqual(raised.exception.code, "GIT_BRANCH_MISMATCH")

        self.fixture.repository.write("sentinel.txt", b"unknown work\n")
        try:
            with self.assertRaises(Hold) as raised:
                self.repository.prepare_draft(self.lock, self.authority())
            self.assertEqual(raised.exception.code, "GIT_WORKSPACE_DIRTY")
        finally:
            self.fixture.repository.write("sentinel.txt", b"unrelated sentinel\n")

        with self.assertRaises(Hold) as raised:
            self.repository.prepare_draft(
                self.lock,
                OperationAuthority(
                    project_id="prj_draft",
                    run_id="run_draft",
                    attempt_id="att_bad_pair",
                    checkout=self.fixture.repository.path,
                    accepted_upstream=self.fixture.fork,
                    accepted_fork=self.fixture.fork,
                    selected_endpoint=self.fixture.endpoint,
                    ultimate_target=self.fixture.target,
                    original_branch="main",
                    original_head=self.fixture.fork,
                    expected_branch="main",
                    expected_head=self.fixture.fork,
                ),
            )
        self.assertEqual(raised.exception.code, "GIT_ACCEPTED_PAIR_INVALID")

    def test_linked_worktree_and_execution_config_are_rejected(self) -> None:
        linked = self.fixture.repository.root / "linked-worktree"
        self.fixture.repository.git(
            "worktree", "add", "--detach", str(linked), self.fixture.endpoint_clean
        )
        with self.assertRaises(Hold) as raised:
            inspect_repository_layout(linked)
        self.assertEqual(
            raised.exception.code, "GIT_UNSUPPORTED_WORKTREE_LAYOUT"
        )

        other = build_merge_fixture()
        self.addCleanup(other.repository.close)
        other.repository.git("config", "filter.evil.clean", "cat")
        with self.assertRaises(Hold) as raised:
            GitRepository.open(other.repository.path)
        self.assertEqual(raised.exception.code, "GIT_UNSUPPORTED_CONFIG")

    def test_otherwise_unreachable_stage_object_is_retained(self) -> None:
        authority = self.authority()
        draft = self.repository.prepare_draft(self.lock, authority)
        initial = self.repository.create_provisional_commit(
            self.lock, authority, draft.result_tree
        )
        self.repository.retain_draft_objects(
            self.lock, authority, draft, initial.commit
        )
        unreachable = self.fixture.repository.hash_blob(
            b"unreachable synthetic stage object\n"
        )
        all_objects = self.repository.run(
            ["rev-list", "--objects", "--all"]
        ).stdout
        self.assertNotIn(unreachable.encode("ascii"), all_objects)
        stage = ConflictStage(
            path=b"unreachable-stage",
            mode="100644",
            stage=3,
            object_id=unreachable,
        )
        retained = self.repository.retain_stage_objects(
            self.lock, authority, (stage,)
        )
        self.assertEqual(retained[0].object_id, unreachable)
        self.fixture.repository.gc_prune_now()
        self.assertTrue(self.fixture.repository.object_exists(unreachable))
        self.assertEqual(
            self.repository.ref_value(retained[0].ref), unreachable
        )
        after_gc = self.repository.run(
            ["rev-list", "--objects", "--all"]
        ).stdout
        self.assertIn(unreachable.encode("ascii"), after_gc)

    def test_literal_pathspec_filtering_does_not_match_decoy(self) -> None:
        output = self.repository.run(
            [
                "ls-tree",
                "-z",
                "--name-only",
                self.fixture.base,
                "--",
                os.fsdecode(PATHSPEC_PATH),
            ]
        ).stdout
        paths = {path for path in output.split(b"\x00") if path}
        self.assertEqual(paths, {PATHSPEC_PATH})
        self.assertNotIn(PATHSPEC_DECOY, paths)

    def test_effective_worktree_root_and_core_worktree_override_are_rejected(self) -> None:
        other = build_merge_fixture()
        self.addCleanup(other.repository.close)
        alternate = other.repository.root / "alternate"
        alternate.mkdir()
        other.repository.git("config", "core.worktree", str(alternate))
        with self.assertRaises((Hold, SecurityViolation)) as raised:
            GitRepository.open(other.repository.path)
        self.assertIn(
            getattr(raised.exception, "code", ""),
            {"GIT_UNSUPPORTED_CONFIG", "GIT_UNAUTHORIZED_CHECKOUT"},
        )
        with self.assertRaises(SecurityViolation) as raised:
            inspect_repository_layout(other.repository.path)
        self.assertEqual(raised.exception.code, "GIT_UNAUTHORIZED_CHECKOUT")

    def test_git_execution_does_not_consume_inherited_stdin(self) -> None:
        script = (
            "from forksync.git_engine import GitRepository\n"
            f"repo = GitRepository.open({str(self.fixture.repository.path)!r})\n"
            "result = repo.run(['hash-object', '--stdin'])\n"
            "print(result.returncode, result.stdout.decode().strip())\n"
        )
        environment = dict(os.environ)
        environment["PYTHONPATH"] = str(
            __import__("pathlib").Path(__file__).resolve().parents[2] / "src"
        )
        process = subprocess.Popen(
            [sys.executable, "-c", script],
            cwd=self.fixture.repository.path,
            env=environment,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            self.fail("Git execution consumed the inherited open stdin")
        stdout, stderr = process.communicate()
        self.assertEqual(process.returncode, 0, stderr)
        self.assertIn("0 ", stdout)

    def test_index_flags_and_late_config_are_rejected_at_boundary(self) -> None:
        other = build_merge_fixture()
        self.addCleanup(other.repository.close)
        repository = GitRepository.open(other.repository.path)
        lock = RepositoryLock.acquire(other.repository.path)
        self.addCleanup(lock.release)
        authority = OperationAuthority(
            project_id="prj_boundary",
            run_id="run_boundary",
            attempt_id="att_boundary",
            checkout=other.repository.path,
            accepted_upstream=other.base,
            accepted_fork=other.fork,
            selected_endpoint=other.endpoint,
            ultimate_target=other.target,
            original_branch="main",
            original_head=other.fork,
            expected_branch="main",
            expected_head=other.fork,
        )
        other.repository.git("update-index", "--assume-unchanged", "clean.txt")
        with self.assertRaises(Hold) as raised:
            repository.verify_admission(lock, authority, require_clean=True)
        self.assertEqual(raised.exception.code, "GIT_UNSUPPORTED_INDEX_FLAG")
        other.repository.git("update-index", "--no-assume-unchanged", "clean.txt")
        other.repository.git("config", "merge.evil.driver", "false")
        with self.assertRaises(Hold) as raised:
            repository.verify_admission(lock, authority, require_clean=True)
        self.assertEqual(raised.exception.code, "GIT_UNSUPPORTED_CONFIG")


if __name__ == "__main__":
    unittest.main()
