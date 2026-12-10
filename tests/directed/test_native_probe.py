"""Live compatibility, project qualification, and first migration are distinct.

The synthetic controller suites satisfy none of these live evidence requirements.
The live probe sends model requests only under explicit operator opt-in.
"""

import os
import unittest

from forksync.directed.config import DirectedConfig
from forksync.directed.controller import _lock
from forksync.directed.native import probe_runtime
from forksync.git_engine import GitRepository


class NativeProbeTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG") and
                         os.environ.get("FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT"),
                         "live native requests require operator config and checkout opt-in")
    def test_live_selected_executable_and_both_role_boundaries(self):
        checkout = os.environ["FORKSYNC_DIRECTED_LIVE_PROBE_CHECKOUT"]
        with _lock(checkout) as lock:
            repository = GitRepository.open(lock.layout.checkout)
            config = DirectedConfig.load(os.environ["FORKSYNC_DIRECTED_LIVE_PROBE_CONFIG"], repository)
            result = probe_runtime(config, repository)
        self.assertEqual(result["status"], "pass")
        self.assertEqual(len(result["checks"]), 9)
        self.assertEqual(set(result["checks"].values()), {"pass"})
