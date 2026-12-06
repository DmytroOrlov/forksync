"""Initial checkpoint acceptance of a supplied imported pair (T016, T017).

Initial acceptance is the same acceptance mechanism an ordinary candidate goes
through - validation, independent review, frozen authority, promotion CAS,
checkpoint - applied to the exact commit the operator supplied.  These tests
check both the acceptance and the shape it must not take: no synthesized commit,
no integration branch, no draft, and no advance from a pair nobody accepted.
"""

from __future__ import annotations

import unittest

from forksync.project_inputs import KeeperObligation
from tests.support.s3_harness import S3Scenario


class InitialAcceptanceTests(unittest.TestCase):
    def test_accepts_the_exact_supplied_fork_commit(self) -> None:
        scenario = S3Scenario(testcase=self, planned_writes={})
        result = scenario.run(
            initial=True,
            initial_endpoint=scenario.fixture.imported_upstream,
        )

        self.assertEqual(result.status, "accepted", result.as_document())
        self.assertEqual(result.acceptance_kind, "initial")
        # The accepted candidate is the supplied fork commit itself: nothing was
        # committed on top of it to represent the import.
        self.assertEqual(result.candidate_commit, scenario.fixture.imported_fork)
        self.assertEqual(result.endpoint, scenario.fixture.imported_upstream)

        store = scenario.open_store()
        try:
            checkpoint = store.latest_checkpoint(scenario.project_id())
            self.assertIsNotNone(checkpoint)
            self.assertEqual(checkpoint.acceptance_kind, "initial")
            self.assertEqual(checkpoint.upstream_commit, scenario.fixture.imported_upstream)
            self.assertEqual(checkpoint.fork_commit, scenario.fixture.imported_fork)
            self.assertEqual(checkpoint.candidate_commit, scenario.fixture.imported_fork)
            self.assertEqual(checkpoint.parent_checkpoint_id, None)
        finally:
            store.close()

        # The accepted ref CAS moved from absent to the exact supplied commit.
        self.assertEqual(
            scenario.ref_value(f"refs/forksync/accepted/{scenario.project_id()}"),
            scenario.fixture.imported_fork,
        )
        # Initial acceptance never adopts a candidate branch: the fixture's
        # source branches remain, and the controller creates no integration branch.
        branches = set(scenario.branch_refs())
        self.assertIn("refs/heads/main", branches)
        self.assertIn("refs/heads/fork-line", branches)
        self.assertFalse(
            any(name.startswith("refs/heads/forksync/") for name in branches),
            branches,
        )

        # Only the review turn was spent: nothing was implemented, because the
        # work under acceptance was already in the supplied commit.
        self.assertEqual(len(scenario.provider_requests()), 1)
        workspace = scenario.workspace()
        self.assertEqual(workspace.branch, "main")
        self.assertEqual(workspace.head, scenario.fixture.imported_fork)
        self.assertTrue(workspace.clean)

    def test_ordinary_advance_from_an_unaccepted_pair_is_refused(self) -> None:
        scenario = S3Scenario(testcase=self)
        result = scenario.run(
            initial=True, target=scenario.fixture.target
        )

        # The import carries two upstream-side parents, so the maintained endpoint
        # is not determined by the repository alone; the product refuses to pick
        # one and refuses to migrate past a pair nobody accepted.
        self.assertEqual(result.status, "held")
        self.assertIn("MAINTENANCE_INITIAL_ENDPOINT_UNDETERMINED", result.reason)
        self.assertIn("upstream-side parents", result.reason)
        self.assertEqual(scenario.provider_requests(), [])

        store = scenario.open_store()
        try:
            self.assertIsNone(store.latest_checkpoint(scenario.project_id()))
        finally:
            store.close()
        self.assertIsNone(
            scenario.fixture.repository.ref_value(
                f"refs/forksync/accepted/{scenario.project_id()}"
            )
        )

    def test_refuses_an_endpoint_the_import_does_not_carry(self) -> None:
        scenario = S3Scenario(testcase=self, planned_writes={})
        result = scenario.run(
            initial=True,
            initial_endpoint=scenario.fixture.upstream_base,
        )

        # The accepted upstream commit itself cannot be the maintained endpoint:
        # that would claim an import that is not present in the history.
        self.assertEqual(result.status, "held")
        self.assertIn("not an upstream-side parent", result.reason)
        self.assertEqual(scenario.provider_requests(), [])
        self.assertIsNone(
            scenario.fixture.repository.ref_value(
                f"refs/forksync/accepted/{scenario.project_id()}"
            )
        )

    def test_keeper_coverage_absent_from_the_supplied_commit_blocks_acceptance(self) -> None:
        scenario = S3Scenario(
            testcase=self,
            planned_writes={},
            keeper_obligations=(
                KeeperObligation(
                    keeper_id="never-present", path="absent-keeper.sh"
                ),
            ),
        )
        result = scenario.run(initial=True)

        # Onboarding requires every approved keeper path to exist where the operator
        # says it does, so an approval that does not match the supplied pair stops
        # the run before review or promotion.
        self.assertIn(
            result.status,
            {"held", "rejected"},
            result.as_document(),
        )
        self.assertIsNone(
            scenario.fixture.repository.ref_value(
                f"refs/forksync/accepted/{scenario.project_id()}"
            )
        )
        self.assertEqual(scenario.provider_requests(), [])


if __name__ == "__main__":
    unittest.main()
