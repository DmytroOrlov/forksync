import io
import json
import unittest
import warnings
import zipfile
from pathlib import Path

from forksync.directed.state import canonical, digest
from forksync.directed.validation import extract_archive, read_emitted_archive


class ValidationObservationsTests(unittest.TestCase):
    def make_archive(self, kind, *, extra=None, corrupt=False, flaky=False, extra_lane=False, profile_exclusion=False):
        # Native shapes only: receipt/commands plus a Bun log or a Playwright
        # JSON report. No observations.json, discovery or finalization.
        source = {"head": "a" * 40, "tree": "b" * 40}
        recipe = "c" * 64
        profile = {"commands": {"profile": {"kind": kind, "cwd": ".", "skips": []}},
                   "setup": [], "exclusions": [], "profile_exclusions": [], "tools": {}}
        receipt = {"status": "NATIVE_PROFILE_RESULTS_COLLECTED", "source": source, "recipe_sha256": recipe,
                   "exit": 1, "tools": {}, "exclusions": [], "baseline_exclusions": [],
                   "invalidated_exclusions": [], "pending": [], "all_selected_commands_green": False}
        members = {}
        if kind == "bun":
            log = (b"tests/example.test.ts:\n(fail) suite > specific assertion [0.01ms]\n"
                   b" 0 pass\n 1 fail\n 0 skip\nRan 1 tests across 1 file.\n")
            members["logs/profile.log"] = log
            command = dict(id="profile", kind="bun", argv=["bun", "run", "test"], cwd="/workspace",
                           environment={}, source=source, cleanup_errors=[], exit=1, ok=False, test_ok=False,
                           counts={"pass": 0, "fail": 1, "skip": 0}, log="logs/profile.log",
                           sha256="0" * 64 if corrupt else digest(log))
        else:
            status = "flaky" if flaky else "unexpected"
            results = [{"status": "failed", "errors": [{"message": "assertion failure"}]}]
            if flaky:
                results.append({"status": "passed", "errors": []})
            report = {"config": {"rootDir": "/tmp/repo"},
                      "suites": [{"title": "", "specs": [], "suites": [{"title": "suite", "specs": [{
                          "file": "tests/example.spec.ts", "title": "specific assertion",
                          "tests": [{"projectName": "chromium", "status": status,
                                     "expectedStatus": "passed", "results": results}]}]}]}],
                      "stats": {"expected": 0, "unexpected": int(not flaky), "flaky": int(flaky), "skipped": 0}}
            members["reports/profile.json"] = json.dumps(report).encode()
            members["logs/profile.log"] = b"playwright lane log\n"
            command = dict(id="profile", kind="playwright", argv=["bun", "run", "test:e2e"], cwd="/workspace",
                           environment={"PLAYWRIGHT_JSON_OUTPUT_FILE": "/tmp/evidence/reports/profile.json"},
                           source=source, cleanup_errors=[], exit=0 if flaky else 1, ok=False, test_ok=False,
                           stats=report["stats"], log="logs/profile.log",
                           sha256=digest(members["logs/profile.log"]))
        commands = [command]
        if extra_lane:
            skipped_log = b"tests/example.test.ts:\n(skip) suite > specific assertion [0.01ms]\n 0 pass\n 0 fail\n 1 skip\n"
            members["logs/all-skipped.log"] = skipped_log
            commands.append(dict(id="all-skipped", kind="bun", argv=["bun", "test"], cwd="/workspace",
                                 environment={}, source=source, cleanup_errors=[], exit=0, ok=False,
                                 test_ok=False, counts={"pass": 0, "fail": 0, "skip": 1},
                                 log="logs/all-skipped.log", sha256=digest(skipped_log)))
            profile["commands"]["all-skipped"] = {"kind": "bun", "cwd": ".", "skips": []}
        if profile_exclusion:
            receipt["exclusions"] = [{"lane": "unexpected omitted tests"}]
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("receipt.json", json.dumps(receipt))
            archive.writestr("commands.json", json.dumps(commands))
            for name, contents in members.items():
                archive.writestr(name, contents)
            if extra:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    archive.writestr(extra, b"fixture")
        return extract_archive(data.getvalue(), profile, source["head"], source["tree"], recipe, exit_code=1)

    def test_counts_and_exact_native_test_identities(self):
        for kind in ("bun", "playwright"):
            with self.subTest(kind=kind):
                result = self.make_archive(kind)
                self.assertEqual(result["gaps"], [])
                self.assertEqual(result["exit_code"], 1)
                self.assertTrue(result["cleanup_verified"])
                self.assertEqual(len(result["failures"]), 1)
                failure = next(iter(result["failures"].values()))
                self.assertEqual(failure["command_id"], "profile")
                if kind == "bun":
                    self.assertEqual(failure["test_identity"],
                                     {"file": "tests/example.test.ts", "name": "suite > specific assertion"})
                else:
                    self.assertEqual(failure["test_identity"],
                                     {"project": "chromium", "file": "tests/example.spec.ts",
                                      "title_path": ["suite", "specific assertion"]})

    def test_unsafe_duplicate_members_and_raw_digest_mismatch(self):
        for extra, corrupt in (("../outside", False), ("/absolute", False), ("receipt.json", False), (None, True)):
            with self.subTest(extra=extra, corrupt=corrupt):
                result = self.make_archive("bun", extra=extra, corrupt=corrupt)
                self.assertTrue(result["gaps"])
                self.assertFalse(result["failures"])

    def test_playwright_flaky_observation_can_retain_lane_exit_zero_and_profile_exit_one(self):
        result = self.make_archive("playwright", flaky=True)
        self.assertEqual(result["gaps"], [])
        self.assertEqual(result["exit_code"], 1)
        failure = next(iter(result["failures"].values()))
        self.assertEqual(failure["outcome"], "flaky")

    def test_accounted_red_lane_does_not_explain_all_skipped_lane_or_profile_exclusion(self):
        result = self.make_archive("bun", extra_lane=True, profile_exclusion=True)
        self.assertEqual(len(result["failures"]), 1)
        self.assertTrue(any("all-skipped" in gap for gap in result["gaps"]))
        self.assertTrue(any("excluded coverage" in gap for gap in result["gaps"]))
        self.assertEqual(result["exclusions"]["profile"], [{"lane": "unexpected omitted tests"}])

    def test_retained_archive_extracts_eight_exact_failures(self):
        # Offline distinguishing witness: the retained full F0 archive made by
        # the original lean recipe (no observations/finalization extensions).
        outer = Path(__file__).parents[2] / "evidence/opencode-baseline-20261209/fork-comparison-81a596630ae4.zip"
        with zipfile.ZipFile(outer) as archive:
            inner = archive.read("native-profile.zip")
        self.assertEqual(digest(inner),
                         "6d10430cf44248265a11142564d5ab1799f89e7fe3572d552dd21e8b8dd156ce")
        with zipfile.ZipFile(io.BytesIO(inner)) as archive:
            receipt = json.loads(archive.read("receipt.json"))
            recorded = json.loads(archive.read("commands.json"))

        def lane_cwd(cwd):
            return cwd.split("/repo/", 1)[1] if "/repo/" in cwd else cwd

        profile = {"commands": {}, "setup": [c["id"] for c in recorded if c["kind"] == "setup"],
                   "exclusions": receipt["baseline_exclusions"],
                   "profile_exclusions": receipt["exclusions"], "tools": receipt["tools"]}
        for command in recorded:
            if command["kind"] != "setup":
                profile["commands"][command["id"]] = {"kind": command["kind"], "cwd": lane_cwd(command["cwd"]),
                                                      "skips": []}
        result = extract_archive(inner, profile, receipt["source"]["head"], receipt["source"]["tree"],
                                 receipt["recipe_sha256"], exit_code=1)
        self.assertEqual(result["gaps"], [])
        self.assertEqual(result["exit_code"], 1)
        self.assertTrue(result["cleanup_verified"])
        self.assertEqual(len(result["selected_commands"]), 47)
        expected = [
            {"file": "packages/core/test/session-runner-recorded.test.ts",
             "name": "SessionRunnerLLM recorded > executes one recorded prompt through the recorded HTTP transport"},
            {"project": "components", "file": "packages/app/component-tests/composer.spec.ts",
             "title_path": ["scrolls overflowing controls beside fixed steer actions in ltr"]},
            {"project": "components", "file": "packages/app/component-tests/composer.spec.ts",
             "title_path": ["scrolls overflowing controls beside fixed none actions in rtl"]},
            {"project": "components", "file": "packages/app/component-tests/composer.spec.ts",
             "title_path": ["scrolls overflowing controls beside fixed steer actions in rtl"]},
            {"project": "chromium", "file": "packages/app/e2e/regression/new-session.spec.ts",
             "title_path": ["keeps the user message grey for a managed worktree"]},
            {"project": "chromium", "file": "packages/app/e2e/regression/new-session.spec.ts",
             "title_path": ["keeps the user message grey for the main root written with Windows case and separators"]},
            {"project": "chromium-touch-scroll", "file": "packages/app/e2e/regression/mobile-timeline-scroll.spec.ts",
             "title_path": ["iPhone 13", "reaches the start without a gap or release jump after earlier output shrinks"]},
            {"project": "chromium-touch-scroll", "file": "packages/app/e2e/regression/mobile-timeline-scroll.spec.ts",
             "title_path": ["iPhone 13", "returns Home after streaming replaces the touch target (touchEnd)"]},
        ]
        self.assertEqual(sorted(canonical(item["test_identity"]) for item in result["failures"].values()),
                         sorted(canonical(item) for item in expected))
        core = result["selection"]["packages-core"]
        self.assertFalse(core["complete"])
        self.assertTrue(core["limitations"])
        self.assertTrue(result["selection"]["packages-desktop"]["complete"])

    def test_emitted_zip_accepts_macos_tmp_alias_but_rejects_symlinks(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory(dir="/tmp") as tmp:
            root = Path(tmp)
            item = root / "valid.zip"
            item.write_bytes(b"fixture archive")
            self.assertEqual(read_emitted_archive(item), b"fixture archive")
            leaf = root / "linked.zip"
            leaf.symlink_to(item)
            with self.assertRaises(OSError):
                read_emitted_archive(leaf)
            parent = root / "linked-directory"
            parent.symlink_to(root, target_is_directory=True)
            with self.assertRaises(ValueError):
                read_emitted_archive(parent / item.name)
