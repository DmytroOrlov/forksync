"""Assignment evidence and same-session feedback (T015).

An assignment carries the exact anchor identity, the authorized literal edit
scope, the relevant evidence, obligations, closure checks and acceptance
criteria.  Edit scope uses the S1 exact-path permission model; actual validation
failures and unresolved findings return to the same implementation session.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from forksync.assignment_plan import (
    Assignment,
    build_assignment_prompt,
    build_assignments,
    build_feedback_prompt,
)
from forksync.outcomes import SecurityViolation


class AssignmentPlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="forksync-asn-")
        self.addCleanup(self.temp.cleanup)
        # validate_edit_path compares resolved leaf paths, so the checkout must
        # itself be fully resolved (macOS temporary roots are symlinks).
        self.checkout = Path(self.temp.name).resolve()
        (self.checkout / "src").mkdir()
        (self.checkout / "src" / "a.ts").write_text("a\n", encoding="utf-8")
        (self.checkout / "src" / "b.ts").write_text("b\n", encoding="utf-8")

    def _plan(self, *paths):
        return [
            {
                "title": "Adapt the transport seam",
                "edit_paths": list(paths),
                "acceptance_criteria": "Preserve the keeper.",
                "closure_checks": ["typecheck"],
            }
        ]

    def test_builds_exact_path_assignment(self) -> None:
        assignments = build_assignments(
            self._plan("src/a.ts"),
            checkout=self.checkout,
            anchor_commit="c" * 40,
        )
        self.assertEqual(len(assignments), 1)
        self.assertEqual(assignments[0].edit_paths, (b"src/a.ts",))
        self.assertEqual(assignments[0].title, "Adapt the transport seam")

    def test_rejects_path_traversal(self) -> None:
        with self.assertRaises(SecurityViolation):
            build_assignments(
                self._plan("../escape.ts"),
                checkout=self.checkout,
                anchor_commit="c" * 40,
            )

    def test_rejects_wildcard_prefix(self) -> None:
        # Arbitrary startswith prefixes are not granted; only literal paths.
        with self.assertRaises(SecurityViolation):
            build_assignments(
                self._plan("src/*"),
                checkout=self.checkout,
                anchor_commit="c" * 40,
            )

    def test_rejects_missing_parent_directory(self) -> None:
        with self.assertRaises(SecurityViolation):
            build_assignments(
                self._plan("does/not/exist.ts"),
                checkout=self.checkout,
                anchor_commit="c" * 40,
            )

    def test_prompt_binds_anchor_paths_and_criteria(self) -> None:
        assignment = Assignment(
            assignment_id="asn_001",
            title="Adapt",
            edit_paths=(b"src/a.ts",),
            acceptance_criteria="Preserve the keeper.",
            closure_checks=("typecheck",),
        )
        prompt = build_assignment_prompt(
            assignment,
            anchor_commit="abc123",
            endpoint_commit="def456",
        )
        self.assertIn("abc123", prompt)
        self.assertIn("src/a.ts", prompt)
        self.assertIn("Preserve the keeper.", prompt)
        self.assertIn("typecheck", prompt)

    def test_feedback_prompt_carries_validation_and_findings(self) -> None:
        assignment = Assignment(
            assignment_id="asn_001",
            title="Repair",
            edit_paths=(b"src/a.ts",),
            acceptance_criteria="Fix it.",
            closure_checks=(),
        )
        prompt = build_feedback_prompt(
            assignment=assignment,
            anchor_commit="abc123",
            validation={
                "status": "failed",
                "results": [
                    {
                        "argv": ["bun", "test"],
                        "exit_code": 1,
                        "stdout": "",
                        "stderr": "assertion failed",
                        "timed_out": False,
                    }
                ],
            },
            findings=[
                {
                    "obligation": "KEEPER-1",
                    "location": "src/a.ts",
                    "evidence": ["timing owner removed"],
                    "impact": "keeper weakened",
                    "closure_criterion": "restore timing",
                }
            ],
        )
        self.assertIn("bun", prompt)
        self.assertIn("assertion failed", prompt)
        self.assertIn("KEEPER-1", prompt)
        self.assertIn("restore timing", prompt)


if __name__ == "__main__":
    unittest.main()
