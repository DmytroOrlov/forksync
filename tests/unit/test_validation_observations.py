import io
import json
import unittest
import warnings
import zipfile

from forksync.directed.state import digest
from forksync.directed.validation import extract_archive, read_emitted_archive


class ValidationObservationsTests(unittest.TestCase):
    def make_archive(self, kind, *, extra=None, corrupt=False, flaky=False, extra_lane=False, profile_exclusion=False):
        case = {"file": "tests/example.test.ts", "name": "suite > specific assertion"}
        if kind == "playwright":
            case = {"file": "tests/example.spec.ts", "project": "chromium", "title_path": ["suite", "specific assertion"]}
        profile = dict(commands={"profile": dict(kind=kind, skips=[])},
                       setup=[], exclusions=[], tools={})
        source = dict(head="a" * 40, tree="b" * 40)
        recipe = "c" * 64
        report = {"stats": {"expected": 0, "unexpected": int(not flaky), "flaky": int(flaky), "skipped": 0}}
        native_log = b"one failed observation from the native command"
        raw_report = json.dumps(report).encode()
        member, raw = ("native-report.json", raw_report) if kind == "playwright" else ("native.log", native_log)
        receipt = dict(status="NATIVE_PROFILE_RESULTS_COLLECTED", source=source, recipe_sha256=recipe,
                       exit=1, tools={}, baseline_exclusions=[], pending=[])
        command = dict(id="profile", kind=kind, selection=dict(identities=[case], missing=[], unexpected=[]),
                       log="native.log", sha256=digest(native_log), source=source, cleanup_errors=[], skips=[],
                       ok=False, test_ok=False, exit=0 if flaky else 1, argv=[kind, "test"], cwd="/workspace", environment={}, failure_ids=["one"],
                       counts={"pass": 0, "fail": 1})
        if kind == "playwright":
            command.update(stats=report["stats"], report={"member": member, "sha256": digest(raw)})
        failure = dict(id="one", command_id="profile", test_identity=case, outcome="flaky" if flaky else "failed",
                       detail="assertion failure",
                       raw_member=member, raw_locator="native result #1", raw_sha256="0" * 64 if corrupt else digest(raw))
        discovery = json.dumps(dict(source=source, command_id="profile", identities=[case])).encode()
        observations = dict(expected_commands=["profile"], failures=[failure], gaps=[],
                            discovery={"profile": dict(member="discovery.json", sha256=digest(discovery))})
        members = {"discovery.json": discovery}
        commands = [command]
        if extra_lane:
            other = dict(command, id="all-skipped", kind="bun", exit=0, counts={"pass": 0, "fail": 0, "skip": 1},
                         skips=[case], failure_ids=[])
            commands.append(other)
            profile["commands"]["all-skipped"] = dict(kind="bun", skips=[case])
            observations["expected_commands"].append("all-skipped")
            listed = json.dumps(dict(source=source, command_id="all-skipped", identities=[case])).encode()
            members["discovery-other.json"] = listed
            observations["discovery"]["all-skipped"] = dict(member="discovery-other.json", sha256=digest(listed))
        if profile_exclusion:
            receipt["exclusions"] = [{"lane": "unexpected omitted tests"}]
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            for name, value in (("receipt", receipt), ("commands", commands), ("observations", observations)):
                archive.writestr(name + ".json", json.dumps(value))
            archive.writestr("native.log", native_log)
            for name, contents in members.items():
                archive.writestr(name, contents)
            if kind == "playwright":
                archive.writestr("native-report.json", raw_report)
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
                self.assertEqual(list(result["failures"]), ["one"])
                self.assertEqual(result["failures"]["one"]["command_id"], "profile")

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
        self.assertEqual(result["failures"]["one"]["outcome"], "flaky")

    def test_accounted_red_lane_does_not_explain_all_skipped_lane_or_profile_exclusion(self):
        result = self.make_archive("bun", extra_lane=True, profile_exclusion=True)
        self.assertEqual(list(result["failures"]), ["one"])
        self.assertTrue(any("all-skipped" in gap for gap in result["gaps"]))
        self.assertTrue(any("excluded coverage" in gap for gap in result["gaps"]))
        self.assertEqual(result["exclusions"]["profile"], [{"lane": "unexpected omitted tests"}])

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
