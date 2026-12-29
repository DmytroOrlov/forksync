"""Decisive uniqueness and recovery constraints against the real repository journal."""

import unittest

from forksync.directed.state import DirectedStore
from forksync.outcomes import Hold
from forksync.store import RepositoryLock
from tests.support.git_fixture import DisposableRepository


class DirectedStateTests(unittest.TestCase):
    def test_transactions_preserve_the_single_unresolved_batch_and_effect(self):
        with DisposableRepository() as fixture, RepositoryLock.acquire(fixture.path) as lock:
            authority = {"config": {"project_id": "transaction-fixture"}}
            with DirectedStore(lock.layout, lock=lock) as store:
                batch = store.create("first", authority, {})
                with self.assertRaises(Hold) as collision:
                    store.create("second", authority, {})
                self.assertEqual(collision.exception.code, "DIRECTED_BATCH_EXISTS")
                first = store.begin(batch, "destination_init", {"old": None, "new": "exact-f0"})
                with self.assertRaises(Hold) as pending:
                    store.begin(batch, "activate", {"unexpected": True})
                self.assertEqual(pending.exception.code, "DIRECTED_PENDING_EFFECT")

            with DirectedStore(lock.layout, lock=lock) as reopened:
                recovered = reopened.pending()
                self.assertEqual(recovered["effect_id"], first["effect_id"])
                self.assertEqual(recovered["intent"], {"old": None, "new": "exact-f0"})
                self.assertEqual(recovered["status"], "pending")
                self.assertEqual(reopened.batch()["batch_id"], "first")
