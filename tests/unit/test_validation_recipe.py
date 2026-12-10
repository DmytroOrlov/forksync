"""Exercise the shared validation invocation without depending on OpenCode."""
from pathlib import Path
import json
import os
import subprocess
import sys
import tempfile
import unittest

from forksync.validation_recipe import prepare_validation, verify_validation


class ValidationRecipeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        self.recipe = self.repo / "script/n.py"
        self.recipe.parent.mkdir()
        self.recipe.write_text('import sys, os, json\nprint(json.dumps([sys.argv[1:], os.getcwd(), os.getenv("TOOL_BIN")]))\nsys.exit(7 if "fail" in sys.argv else 0)\n')
        self.git("add", ".")
        self.git("commit", "-qm", "accepted")
        self.accepted = self.git("rev-parse", "HEAD").strip()
        self.inputs = self.root / "batch inputs"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True)

    def test_frozen_default_and_exact_argv(self):
        # Candidate source cannot replace the accepted recipe, even when it
        # has its own same-name script. The caller may test another checkout.
        self.recipe.write_text('raise RuntimeError("candidate")\n')
        prepared = prepare_validation(self.repo, self.accepted, self.inputs)
        verify_validation(prepared)
        target = self.root / "candidate"
        target.mkdir()
        argv = prepared["argv"] + ["bun", "test", "a b", "; not a shell", "fail"]
        result = subprocess.run(argv, cwd=target, capture_output=True, text=True)
        self.assertEqual(result.returncode, 7)
        self.assertEqual(json.loads(result.stdout)[:2], [argv[-5:], str(target)])
        self.assertEqual(prepare_validation(self.repo, self.accepted, self.inputs), prepared)

    def test_explicit_override_and_public_settings(self):
        other = self.repo / "tools/check.py"
        other.parent.mkdir()
        other.write_bytes(self.recipe.read_bytes())
        self.git("add", ".")
        self.git("commit", "-qm", "alternate recipe")
        accepted = self.git("rev-parse", "HEAD").strip()
        prepared = prepare_validation(self.repo, accepted, self.inputs, {"recipe": "tools/check.py", "environment": {"TOOL_BIN": "/a b/tool"}})
        self.assertEqual(prepared["recipe"], "tools/check.py")
        result = subprocess.check_output(prepared["argv"], cwd=self.repo, text=True)
        self.assertEqual(json.loads(result)[2], "/a b/tool")
        import shlex
        self.assertEqual(shlex.split(prepared["command"]), prepared["argv"])

    def test_no_silent_fallback_and_protected_snapshot(self):
        with self.assertRaises(FileNotFoundError):
            prepare_validation(self.repo, self.accepted, self.inputs, {"recipe": "missing.py"})
        with self.assertRaises(ValueError):
            prepare_validation(self.repo, self.accepted, self.inputs, {"recipe": "../outside.py"})
        with self.assertRaises(ValueError):
            prepare_validation(self.repo, self.accepted, self.inputs, {"environment": {"PYTHONPATH": "/outside"}})
        prepared = prepare_validation(self.repo, self.accepted, self.inputs)
        (self.inputs / "n.py").write_text("print('tampered')\n")
        with self.assertRaises(ValueError):
            verify_validation(prepared)
        with self.assertRaises(ValueError):
            prepare_validation(self.repo, self.accepted, self.inputs)


if __name__ == "__main__":
    unittest.main()
