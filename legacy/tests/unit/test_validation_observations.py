import io
import json
import unittest
import warnings
import zipfile
from pathlib import Path

from forksync.directed.state import digest
from forksync.directed.validation import extract_archive, read_emitted_archive

SOURCE = {"head": "a" * 40, "tree": "b" * 40}
RECIPE = "c" * 64


def make_archive(*, receipt_patch=None, commands=None, members=None, omit=()):
    log = b"native lane log\n"
    receipt = {"status": "NATIVE_PROFILE_RESULTS_COLLECTED", "source": SOURCE, "recipe_sha256": RECIPE,
               "exit": 0, "pending": []}
    if receipt_patch:
        receipt.update(receipt_patch)
    if commands is None:
        commands = [dict(id="unit", kind="bun", argv=["bun", "run", "test"], cwd="/workspace/repo",
                         environment={}, source=SOURCE, exit=receipt["exit"], cleanup_errors=[],
                         ok=receipt["exit"] == 0, test_ok=receipt["exit"] == 0,
                         log="logs/unit.log", sha256=digest(log))]
    all_members = {"logs/unit.log": log, **(members or {})}
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        if "receipt" not in omit:
            archive.writestr("receipt.json", json.dumps(receipt))
        if "commands" not in omit:
            archive.writestr("commands.json", json.dumps(commands))
        for name, contents in all_members.items():
            if name not in omit:
                archive.writestr(name, contents)
    return data.getvalue()


def extract(raw, **kwargs):
    return extract_archive(raw, SOURCE["head"], SOURCE["tree"], RECIPE, **kwargs)


class ValidationObservationsTests(unittest.TestCase):
    def test_complete_green_and_red_are_complete_with_cleanup(self):
        for exit_code in (0, 1):
            with self.subTest(exit_code=exit_code):
                result = extract(make_archive(receipt_patch={"exit": exit_code}), exit_code=exit_code)
                self.assertEqual(result, {"exit_code": exit_code, "execution_complete": True,
                                          "cleanup_verified": True, "gaps": []})

    def test_wrong_identity_or_exit_is_incomplete(self):
        cases = [
            make_archive(receipt_patch={"source": {"head": "d" * 40, "tree": "e" * 40}}),
            make_archive(receipt_patch={"recipe_sha256": "f" * 64}),
            make_archive(receipt_patch={"exit": 1}),
        ]
        for raw in cases:
            with self.subTest():
                result = extract(raw, exit_code=0)
                self.assertFalse(result["execution_complete"])
                self.assertFalse(result["cleanup_verified"])
                self.assertTrue(result["gaps"])

    def test_empty_absent_pending_and_missing_records_do_not_verify_cleanup(self):
        empty = extract(make_archive(commands=[]), exit_code=0)
        self.assertFalse(empty["execution_complete"])
        self.assertFalse(empty["cleanup_verified"])
        absent_pending = make_archive(receipt_patch={"pending": None})
        result = extract(absent_pending, exit_code=0)
        self.assertFalse(result["execution_complete"])
        self.assertFalse(result["cleanup_verified"])
        missing_receipt = extract(make_archive(omit=("receipt",)), exit_code=0)
        self.assertFalse(missing_receipt["execution_complete"])
        self.assertFalse(missing_receipt["cleanup_verified"])

    def test_nonempty_pending_does_not_establish_writer_cleanup(self):
        result = extract(make_archive(receipt_patch={"pending": ["later"], "exit": 1}), exit_code=1)
        self.assertFalse(result["execution_complete"])
        self.assertFalse(result["cleanup_verified"])

    def test_native_selection_gap_is_incomplete_but_cleanup_can_verify(self):
        for selection in ({"error": "Missing native report"}, {"missing": ["test"]}, {"unexpected": ["test"]}):
            with self.subTest(selection=selection):
                raw = make_archive(receipt_patch={"exit": 1}, commands=[dict(
                    id="unit", kind="playwright", argv=["bun", "test"], cwd="/workspace",
                    environment={}, source=SOURCE, exit=0, cleanup_errors=[],
                    selection=selection, log="logs/unit.log", sha256=digest(b"native lane log\n"))])
                result = extract(raw, exit_code=1)
                self.assertFalse(result["execution_complete"])
                self.assertTrue(result["cleanup_verified"])

    def test_corrupt_or_missing_log_and_duplicate_commands_do_not_verify_cleanup(self):
        corrupt = extract(make_archive(commands=[dict(
            id="unit", kind="bun", argv=["bun", "test"], cwd="/workspace", environment={}, source=SOURCE,
            exit=0, cleanup_errors=[], log="logs/unit.log", sha256="0" * 64)]), exit_code=0)
        self.assertFalse(corrupt["cleanup_verified"])
        self.assertTrue(corrupt["gaps"])
        missing = extract(make_archive(omit=("logs/unit.log",)), exit_code=0)
        self.assertFalse(missing["cleanup_verified"])
        duplicate = extract(make_archive(commands=[
            dict(id="unit", kind="bun", argv=["bun", "test"], cwd="/w", environment={}, source=SOURCE,
                 exit=0, cleanup_errors=[], log="logs/unit.log", sha256=digest(b"native lane log\n")),
            dict(id="unit", kind="bun", argv=["bun", "test"], cwd="/w", environment={}, source=SOURCE,
                 exit=0, cleanup_errors=[], log="logs/unit.log", sha256=digest(b"native lane log\n"))]),
            exit_code=0)
        self.assertFalse(duplicate["cleanup_verified"])
        self.assertTrue(duplicate["gaps"])

    def test_runtime_citation_requires_an_unambiguous_complete_lane_log(self):
        from tempfile import TemporaryDirectory
        from forksync.directed.state import write_once
        from forksync.directed.validation import validation_log

        with zipfile.ZipFile(io.BytesIO(make_archive())) as archive:
            command, = json.loads(archive.read("commands.json"))
        for raw in (make_archive(commands=[command, dict(command, id="other")]),
                    make_archive(receipt_patch={"interrupted": True})):
            with TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                receipt = dict(archive=write_once(root / "native.zip", raw),
                               execution_complete=True, writers_reconciled=True)
                ref = write_once(root / "receipt.json", json.dumps(receipt).encode())
                self.assertEqual(validation_log(ref, "unit"), b"native lane log\n")
                with self.assertRaises(ValueError):
                    validation_log(ref, "unit", bound=True)

    def test_stability_server_cleanup_must_be_completed_and_logged(self):
        server_log = b"server log\n"
        record = {"argv": ["bun", "serve"], "cwd": "/workspace", "exit_after_stop": 0,
                  "cleanup_errors": [], "sha256": digest(server_log)}
        for patch, members, expect_clean in (
            ({"stability_server": record}, {"logs/stability-server.log": server_log}, True),
            ({"stability_server": dict(record, cleanup_errors=["still running"])},
             {"logs/stability-server.log": server_log}, False),
            ({"stability_server": dict(record, sha256="0" * 64)},
             {"logs/stability-server.log": server_log}, False),
            ({"stability_server": record}, {}, False),
            ({"stability_server": dict(record, exit_after_stop=None)},
             {"logs/stability-server.log": server_log}, False),
            ({}, {"logs/stability-server.log": server_log}, False),
        ):
            with self.subTest(expect_clean=expect_clean):
                result = extract(make_archive(receipt_patch=patch, members=members), exit_code=0)
                self.assertEqual(result["cleanup_verified"], expect_clean)
        launched_without_record = extract(make_archive(commands=[dict(
            id="app-stability", kind="playwright", argv=["bun", "run", "test:stability"], cwd="/workspace",
            environment={}, source=SOURCE, exit=0, cleanup_errors=[], log="logs/unit.log",
            sha256=digest(b"native lane log\n"))]), exit_code=0)
        self.assertFalse(launched_without_record["cleanup_verified"])

    def test_unsafe_or_duplicate_members_are_rejected(self):
        for extra in ("../outside", "/absolute", "receipt.json"):
            with self.subTest(extra=extra):
                data = io.BytesIO(make_archive())
                with zipfile.ZipFile(data, "a") as archive:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", UserWarning)
                        archive.writestr(extra, b"fixture")
                result = extract(data.getvalue(), exit_code=0)
                self.assertTrue(result["gaps"])
                self.assertFalse(result["execution_complete"])

    def test_retained_archive_is_complete_clean_red_evidence(self):
        outer = Path(__file__).parents[2] / "evidence/opencode-baseline-20261209/fork-comparison-81a596630ae4.zip"
        with zipfile.ZipFile(outer) as archive:
            inner = archive.read("native-profile.zip")
        self.assertEqual(digest(inner),
                         "6d10430cf44248265a11142564d5ab1799f89e7fe3572d552dd21e8b8dd156ce")
        result = extract_archive(
            inner, "81a596630ae4d19ab4875177fe344b4e7e69b84a", "bbfed5fad6ef94eb6c0f21e95117a0c66ea3eeac",
            "b3e170b1fa8b9848f34aa96ea8403dcf9a2058b8b7bcd162fc5ada98f96d7b63", exit_code=1)
        self.assertEqual(result, {"exit_code": 1, "execution_complete": True,
                                  "cleanup_verified": True, "gaps": []})

    def test_emitted_zip_accepts_macos_tmp_alias_but_rejects_symlinks(self):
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
