import os
import tempfile
import unittest
from pathlib import Path

from forksync.errors import BlockedError, InvalidInputError, SecurityFailure
from forksync.gitops.topology import run_git
from forksync.runtime.launch import observe_process
from forksync.projects import (
    acquire_repository_lease,
    pin_target,
    register_repository,
    require_owned_lease,
    verify_repository,
)
from forksync.state.persistence import Persistence
from tests.fixtures.configuration import create_project_run
from tests.fixtures.git_repo import create_git_repo


class ProjectRegistrationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="forksync-projects-")
        self.root = Path(self.directory.name).resolve()
        self.persistence = Persistence(self.root / "state.db").initialize()
        self.fixture = create_project_run(self.persistence, "project-registration")
        self.git = create_git_repo(self.root, "repository")

    def tearDown(self):
        self.directory.cleanup()

    def test_repository_identity_and_alias_resolve_to_one_project(self):
        registered = register_repository(
            self.persistence, self.fixture.project_id, self.git.path
        )
        self.assertEqual(registered.identity.root_commit, self.git.head)
        self.assertTrue(registered.project_path.is_primary)
        alias = self.root / "repository-alias"
        alias.symlink_to(self.git.path, target_is_directory=True)
        resolved = verify_repository(
            self.persistence, self.fixture.project_id, alias
        )
        self.assertEqual(resolved.identity, registered.identity)
        self.assertEqual(
            resolved.project_path.canonical_path,
            str(self.git.path.resolve()),
        )
        self.assertEqual(
            len(self.persistence.repositories.list_project_paths(
                self.fixture.project_id
            )),
            1,
        )

    def test_repository_mismatch_and_primary_path_swap_are_rejected(self):
        register_repository(
            self.persistence, self.fixture.project_id, self.git.path
        )
        other = create_git_repo(self.root, "other-repository")
        run_git(other.path, ["checkout", "--orphan", "other-root"])
        run_git(other.path, ["rm", "-rf", "--cached", "."])
        (other.path / "different-root.txt").write_text(
            "different repository lineage\n", encoding="utf-8"
        )
        run_git(other.path, ["add", "different-root.txt"])
        run_git(other.path, ["commit", "-m", "different root"])
        with self.assertRaises(SecurityFailure):
            verify_repository(
                self.persistence, self.fixture.project_id, other.path
            )

    def test_target_pin_is_immutable_and_requires_a_real_commit(self):
        registered = register_repository(
            self.persistence, self.fixture.project_id, self.git.path
        )
        first = pin_target(
            self.persistence, self.fixture.run_id, self.git.path, self.git.head
        )
        self.assertEqual(first, self.git.head)
        self.assertEqual(
            pin_target(
                self.persistence, self.fixture.run_id, self.git.path, first
            ),
            first,
        )
        run_git(self.git.path, ["commit", "--allow-empty", "-m", "later"])
        later = run_git(self.git.path, ["rev-parse", "HEAD"]).stdout.strip()
        with self.assertRaises(InvalidInputError) as raised:
            pin_target(
                self.persistence, self.fixture.run_id, self.git.path, later
            )
        self.assertEqual(raised.exception.code, "RUN_TARGET_PIN_IMMUTABLE")
        with self.assertRaises(BlockedError) as missing:
            pin_target(
                self.persistence,
                self.fixture.run_id,
                self.git.path,
                "0" * len(registered.observation.head),
            )
        self.assertEqual(missing.exception.code, "GIT_OBJECT_MISSING")

    def test_lease_binds_project_run_and_alias_safely(self):
        register_repository(
            self.persistence, self.fixture.project_id, self.git.path
        )
        alias = self.root / "repository-alias"
        alias.symlink_to(self.git.path, target_is_directory=True)
        lease = acquire_repository_lease(
            self.persistence,
            self.fixture.project_id,
            self.fixture.run_id,
            self.git.path,
            owner_pid=os.getpid(),
            owner_start=observe_process(os.getpid()).process_start,
        )
        self.assertEqual(
            require_owned_lease(
                self.persistence,
                lease.lease_id,
                project_id=self.fixture.project_id,
                run_id=self.fixture.run_id,
                path=alias,
            ),
            lease,
        )
        with self.assertRaises(BlockedError) as raised:
            acquire_repository_lease(
                self.persistence,
                self.fixture.project_id,
                self.fixture.run_id,
                alias,
                owner_pid=os.getpid() + 1,
                owner_start="other-owner",
            )
        self.assertEqual(raised.exception.code, "LEASE_HELD")


if __name__ == "__main__":
    unittest.main()
