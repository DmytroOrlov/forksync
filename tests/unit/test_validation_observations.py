import io
import json
import unittest
import warnings
import zipfile

from forksync.directed.state import digest, identity
from forksync.directed.validation import extract_archive


class ValidationObservationsTests(unittest.TestCase):
    def make_archive(self, kind, *, extra=None, corrupt=False, flaky=False):
        case = {"file": "tests/example.test.ts", "name": "suite > specific assertion"}
        if kind == "playwright":
            case = {"file": "tests/example.spec.ts", "project": "chromium", "title_path": ["suite", "specific assertion"]}
        profile = dict(commands={"profile": dict(kind=kind, selection_sha256=identity([identity(case)]), skips=[])},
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
                       exit=0 if flaky else 1, argv=[kind, "test"], cwd="/workspace", environment={}, failure_ids=["one"],
                       counts={"pass": 0, "fail": 1})
        if kind == "playwright":
            command.update(stats=report["stats"], report={"member": member, "sha256": digest(raw)})
        failure = dict(id="one", command_id="profile", test_identity=case, outcome="flaky" if flaky else "failed",
                       detail="assertion failure",
                       raw_member=member, raw_locator="native result #1", raw_sha256="0" * 64 if corrupt else digest(raw))
        observations = dict(expected_commands=["profile"], failures=[failure], gaps=[])
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            for name, value in (("receipt", receipt), ("commands", [command]), ("observations", observations)):
                archive.writestr(name + ".json", json.dumps(value))
            archive.writestr("native.log", native_log)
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
