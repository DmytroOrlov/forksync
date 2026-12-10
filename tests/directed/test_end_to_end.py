import unittest

from tests.support.directed_fixture import DirectedFixture, implement, review


class DirectedEndToEnd(unittest.TestCase):
    def test_conflicted_batch_and_second_batch_leave_original_branch_at_f0(self):
        with DirectedFixture() as fixture:
            code, initialized = fixture.command("init")
            self.assertEqual(code, 1, initialized)
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertFalse(fixture.batch()["details"]["draft"]["clean"])
            fixture.native.steps.extend([lambda state: implement(state, changes={"feature.txt": b"resolved\n"}), review])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            final = fixture.destination()
            self.assertNotEqual(final, fixture.f0)
            self.assertEqual(fixture.repository.rev_parse(final + "^"), fixture.endpoint)
            self.assertEqual(fixture.repository.rev_parse(final + "^{tree}"), result["last_validation"]["candidate_tree"])
            self.assertEqual(result["last_validation"]["exit_code"], 0)
            self.assertEqual((result["accepted_upstream"], result["accepted_fork"]), (fixture.endpoint, final))
            self.assertEqual(fixture.repository.rev_parse("refs/heads/main"), fixture.f0)

            fixture.config.update(accepted_upstream=fixture.endpoint, accepted_fork=final, endpoint=fixture.target,
                                  skip_implement=True)
            fixture.frozen_references()
            fixture.write_config(omit_pair=True)
            code, result = fixture.command("init")
            self.assertEqual(code, 1, result)
            self.assertEqual(fixture.destination(), final)
            fixture.native.steps.append(review)
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(fixture.repository.rev_parse(fixture.destination() + "^"), fixture.target)
            self.assertEqual(fixture.repository.rev_parse("refs/heads/main"), fixture.f0)
            self.assertEqual(result["consumption"]["turns"], 1)

    def test_mechanical_only_still_validates_and_reviews(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            self.assertEqual(fixture.destination(), fixture.f0)
            fixture.native.steps.append(review)
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(len(fixture.native.calls), 1)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertNotEqual(fixture.destination(), fixture.f0)

    def test_installed_wheel_contains_exact_frozen_instructions(self):
        import os
        from pathlib import Path
        import shutil
        import subprocess
        import sys
        from tempfile import TemporaryDirectory

        source = Path(__file__).resolve().parents[2]
        clean_env = dict(os.environ, PYTHONPATH="", PYTHONNOUSERSITE="1")
        candidates = [sys.executable, *(shutil.which(name) for name in ("python3.11", "python3.12", "python3.13"))]
        builder = next((python for python in dict.fromkeys(candidates) if python and subprocess.run(
            [python, "-c", "import setuptools; assert int(setuptools.__version__.split('.')[0]) >= 68"],
            capture_output=True, env=clean_env).returncode == 0), None)
        self.assertIsNotNone(builder, "local setuptools >=68 is required for the offline wheel acceptance check")

        def run(argv, cwd, env=clean_env):
            completed = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            return completed

        with TemporaryDirectory(prefix="forksync-wheel-test-") as scratch:
            root = Path(scratch).resolve()
            tree = root / "build-source"
            tree.mkdir()
            shutil.copy2(source / "pyproject.toml", tree)
            shutil.copytree(source / "src", tree / "src", ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"))
            run([builder, "-c", "import setuptools.build_meta; setuptools.build_meta.build_wheel('../dist')"], tree)
            wheel, = (root / "dist").glob("*.whl")
            installation = root / "installed"
            run([sys.executable, "-m", "pip", "--isolated", "install", "--disable-pip-version-check",
                 "--no-index", "--no-deps", "--target", str(installation), str(wheel)], root)
            run([sys.executable, "-P", "-c", """
from hashlib import sha256
from importlib.resources import files
from pathlib import Path
import sys
import forksync.directed
assert Path(forksync.directed.__file__).resolve().is_relative_to(Path(sys.argv[1]))
for name, expected in (
    ("implement-v3.md", "382b5714b40a3727ccd00c1979c9e07c2da607613f4667a741f5bef943a240de"),
    ("accept-alternative.md", "e4fb4fbb15a1279e186d8377d3e354efe50c8a0646cf8aa4d64a797779de4e73"),
):
    assert sha256(files("forksync.directed").joinpath("instructions", name).read_bytes()).hexdigest() == expected
""", str(installation)], root, dict(clean_env, PYTHONPATH=str(installation)))

    def test_invalid_configuration_and_wrong_qualified_pair_never_initialize_destination(self):
        from copy import deepcopy
        import json

        with DirectedFixture() as fixture:
            for field in ("unexpected", "accepted_fork", "instructions"):
                with self.subTest(field=field):
                    config = deepcopy(fixture.config)
                    if field == "unexpected":
                        config[field] = True
                    elif field == "accepted_fork":
                        config[field] = fixture.endpoint
                    else:
                        config[field] = {"implement": {"sha256": "a" * 64}}
                    fixture.config_path.write_text(json.dumps(config))
                    code, result = fixture.command("init")
                    self.assertEqual(code, 3, result)
                    self.assertEqual(result["blocker"]["code"], "DIRECTED_CONFIG_INVALID")
                    self.assertEqual(fixture.repository.git("show-ref", "--verify", "--quiet",
                                                            "refs/heads/destination", check=False).returncode, 1)
                    self.assertEqual(fixture.repository.rev_parse("HEAD"), fixture.f0)
