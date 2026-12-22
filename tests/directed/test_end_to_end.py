import unittest
from unittest.mock import patch

from forksync.directed.state import state_directory
from forksync.git_engine import GitRepository
from tests.support.directed_fixture import DirectedFixture, implement, quiet_telegram, readiness, review


class DirectedEndToEnd(unittest.TestCase):
    def test_conflicted_batch_and_second_batch_leave_original_branch_at_f0(self):
        with DirectedFixture() as fixture:
            policy = fixture.config["validation"]["policy"]
            policy.pop("allow_inherited_preexisting")
            policy["reference_receipts"] = [ref for ref in policy["reference_receipts"] if ref["id"] == "f0"]
            fixture.write_config()
            code, initialized = fixture.command("init")
            self.assertEqual(code, 1, initialized)
            self.assertEqual(fixture.destination(), fixture.f0)
            self.assertFalse(fixture.batch()["details"]["draft"]["clean"])
            def final_review(state):
                self.assertEqual(fixture.destination(), fixture.f0)
                return review(state)

            fixture.native.steps.extend([
                lambda state: implement(state, changes={"feature.txt": b"resolved\n"}), readiness, final_review,
            ])
            update = GitRepository.update_ref_cas
            promotions = []

            def record_cas(repository, lock, ref, new_commit, expected_old, **kwargs):
                if ref == "refs/heads/destination":
                    promotions.append((expected_old, new_commit))
                return update(repository, lock, ref, new_commit, expected_old, **kwargs)

            with patch.object(GitRepository, "update_ref_cas", record_cas):
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            final = fixture.destination()
            self.assertEqual(promotions, [(fixture.f0, final)])
            batch = fixture.batch()
            self.assertEqual(set(batch["authority"]["references"]), {"f0"})
            implement_turn, readiness_turn, accept_turn = batch["details"]["turns"]
            self.assertNotEqual(implement_turn["session_id"], readiness_turn["session_id"])
            self.assertEqual(readiness_turn["session_id"], accept_turn["session_id"])
            self.assertEqual(readiness_turn["purpose"], "readiness")
            self.assertEqual(readiness_turn["candidate"], accept_turn["candidate"])
            self.assertIsNone(readiness_turn["manifest"]["validation"])
            self.assertEqual(accept_turn["manifest"]["readiness_turn_id"], readiness_turn["turn_id"])
            self.assertEqual(accept_turn["manifest"]["validation"], batch["details"]["validation_ref"])
            self.assertEqual(accept_turn["purpose"], "final")
            for turn in (implement_turn, readiness_turn, accept_turn):
                self.assertNotIn("probe_sha256", turn["manifest"])
            self.assertFalse((state_directory(GitRepository.open(fixture.repository.path).layout) / "probes").exists())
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
            fixture.native.steps.extend([readiness, review])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(fixture.repository.rev_parse(fixture.destination() + "^"), fixture.target)
            self.assertEqual(fixture.repository.rev_parse("refs/heads/main"), fixture.f0)
            self.assertEqual(result["consumption"]["turns"], 2)

    def test_mechanical_only_still_validates_and_reviews(self):
        with DirectedFixture(conflict=False, skip=True) as fixture:
            self.assertEqual(fixture.command("init")[0], 1)
            self.assertEqual(fixture.destination(), fixture.f0)
            fixture.native.steps.extend([readiness, review])
            code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertEqual(len(fixture.native.calls), 2)
            self.assertEqual(result["consumption"]["validation_runs"], 1)
            self.assertNotEqual(fixture.destination(), fixture.f0)

    def test_accept_reads_factual_draft_reference_and_focused_command_evidence(self):
        import json
        from pathlib import Path
        from unittest.mock import patch

        from tests.support.directed_fixture import CASE_IDENTITIES

        with DirectedFixture() as fixture:
            fixture.reference(CASE_IDENTITIES[0])
            fixture.write_profile()
            self.assertEqual(fixture.command("init")[0], 1)
            fixture.native.steps.append(lambda state: implement(state, changes={"feature.txt": b"resolved\n"}))

            def assess(state):
                draft = json.loads(Path(state["draft"]["evidence_ref"]).read_text())
                self.assertTrue(draft["conflicted_paths"])
                self.assertTrue(draft["stages"])
                ref = state["reference_evidence"]["f0"]
                self.assertEqual(ref["candidate_commit"], fixture.f0)
                self.assertEqual(ref["candidate_tree"], fixture.repository.rev_parse(fixture.f0 + "^{tree}"))
                self.assertEqual(ref["exit_code"], 1)
                self.assertTrue(Path(ref["archive"]).is_file())
                latest = state["latest_validation"]
                self.assertEqual(latest["candidate_commit"], state["final_candidate"]["commit"])
                self.assertTrue(latest["receipt_id"])
                self.assertTrue(latest["writers_reconciled"])
                self.assertTrue(Path(latest["raw_receipt_ref"]).is_file())
                self.assertTrue(Path(latest["stdout_ref"]).is_file())
                self.assertTrue(Path(latest["stderr_ref"]).is_file())
                engineering, prior_review = json.loads(Path(state["history"]).read_text())
                self.assertEqual(prior_review["purpose"], "readiness")
                self.assertEqual(state["readiness_review"], prior_review)
                self.assertEqual(prior_review["report"], state["previous_review"])
                focused = json.loads(Path(engineering["focused_commands"]).read_text())
                self.assertEqual(focused["turn_id"], engineering["turn_id"])
                self.assertEqual(focused["prompt_message_id"], fixture.native.calls[0]["id"])
                self.assertEqual(focused["admission_checkpoint"]["commit"], state["draft"]["commit"])
                self.assertNotEqual(focused["workspace_before_sha256"], focused["workspace_terminal_sha256"])
                self.assertIsNone(focused["source_at_command"])
                command, = focused["commands"]
                self.assertEqual((command["command"], command["exit_code"]), ("fixture-test focused", 7))
                return review(state)

            fixture.native.steps.extend([readiness, assess])
            original_messages = fixture.native.messages

            def add_shell_events(*args, **kwargs):
                messages = original_messages(*args, **kwargs)
                if len(fixture.native.calls) == 1 and len(messages) == 3:
                    content = messages[1]["content"]
                    if not any(part.get("id") == "focused" for part in content):
                        for identifier in ("focused", "status-only"):
                            content.insert(0, dict(type="tool", id=identifier, name="shell", state=dict(
                                metadata={"exit": 7} if identifier == "focused" else {},
                                status="completed", input={"command": "fixture-test " + identifier},
                            )))
                return messages

            original_export = fixture.native.export_session

            def export(session_id):
                result = original_export(session_id)
                if len(fixture.native.calls) == 1:
                    messages = result["messages"]
                    assistant = messages[1]
                    focused = next(part for part in assistant["content"] if part.get("id") == "focused")
                    part = dict(focused, state=dict(focused["state"], metadata={"exit": 7}))
                    result["messages"] = [dict(assistant, id="stale-assistant", content=[part]), *messages]
                return result

            with (patch.object(fixture.native, "messages", side_effect=add_shell_events),
                  patch.object(fixture.native, "export_session", side_effect=export)):
                code, result = fixture.command("run")
            self.assertEqual(code, 0, result)
            self.assertNotEqual(fixture.destination(), fixture.f0)

    @quiet_telegram()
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
    ("implement-v8.md", "5d1d64f07c8e726ec9a24301d3b17dada7b2bb33a4f1fe90c1e17da38fa2da18"),
    ("accept-v8.md", "cda5fa9a40ae258550082beac0222f728663d034ecc71123bfbc9e51fc28603e"),
    ("implement-v7.md", "fd7d07324af5dc922ac5295bfab0e8327075206fae5bb1741e93927b8433034f"),
    ("accept-v7.md", "65eaf848f68913899b2e4d57ec626e1a862b82430b3e8f29d4c982d787191610"),
    ("implement-v6.md", "9a80fe3fe2ff892fb6962839c4945ff3cabdb5c4bfca499664eb85fa70640df3"),
    ("implement-v5.md", "87119efcb8dce954dce7f902b6c15cba18d3fe1678ed7772fd3d4924a97978dd"),
    ("accept-v6.md", "651b0dbc827d9f6ce9213872b57c19ec316bd51270e24eb9ac1dc728be746de3"),
    ("accept-v5.md", "f3ac24039162d1c18246262a3787857dc883db42cc1721dc3c1064d180632f60"),
    ("accept-v4.md", "aec4bd0520b09a31e934991ebd53a669004b5182037b3c12afd463c927294779"),
    ("implement-v4.md", "af3421103382e66838bfe436083c18cc0d41f3ebf5ef5204d42ac0a9ad1fe554"),
    ("accept-v3.md", "fbe182819dbd48864d6ab4690f7d79a0c6cee757dd7dacd1724f4aef8e3431fa"),
    ("accept-v2.md", "1a4d24d011b061a46f32d4cf5c2d4533a7f410adf42525fab6c38d0b9cdaf857"),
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
