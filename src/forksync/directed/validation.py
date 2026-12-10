"""Execute the approved recipe and correlate factual native observations."""

from io import BytesIO
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import subprocess
import time
from zipfile import BadZipFile, ZipFile

from .state import canonical, digest, hold, identity, protected_bytes, unique_json


def read_profile(authority):
    blocks = re.findall(rb"^\x60\x60\x60forksync-validation-profile\n(.*?)^\x60\x60\x60[ \t]*$", authority, re.M | re.S)
    if len(blocks) != 1:
        raise ValueError("validation authority must contain one qualified forksync-validation-profile inventory")
    profile = unique_json(blocks[0])
    if not isinstance(profile, dict) or set(profile) != {"commands", "setup", "exclusions", "tools"}:
        raise ValueError("invalid qualified validation profile inventory")
    commands = profile["commands"]
    if not isinstance(commands, dict) or not commands or not isinstance(profile["tools"], dict):
        raise ValueError("missing independently qualified commands or tools")
    if not isinstance(profile["setup"], list) or any(not isinstance(key, str) or not key for key in profile["setup"]):
        raise ValueError("invalid setup inventory")
    if len(set(profile["setup"])) != len(profile["setup"]) or set(profile["setup"]) & commands.keys():
        raise ValueError("duplicate qualified commands")
    if not isinstance(profile["exclusions"], list):
        raise ValueError("invalid exclusion inventory")
    for command in commands.values():
        if not isinstance(command, dict) or set(command) != {"kind", "selection_sha256", "skips"}:
            raise ValueError("invalid qualified lane")
        if command["kind"] not in {"bun", "playwright", "indivisible"} or not isinstance(command["skips"], list):
            raise ValueError("invalid qualified lane kind or skips")
        if not re.fullmatch(r"[0-9a-f]{64}", command["selection_sha256"]):
            raise ValueError("missing qualified selection digest")
    return profile


def _members(archive):
    members = {}
    for item in archive.infolist():
        name = item.orig_filename
        path = PurePosixPath(name)
        if (name != item.filename or path.is_absolute() or str(path) != name or not path.parts
                or ".." in path.parts or "\\" in name or ":" in name or item.is_dir()
                or stat.S_IFMT(item.external_attr >> 16) not in {0, stat.S_IFREG} or name in members):
            raise ValueError(f"unsafe or duplicate archive member {name!r}")
        members[name] = item
    return members


def _count(value):
    if type(value) is not int or value < 0:
        raise ValueError("invalid native count")
    return value


def extract_archive(raw, profile, commit, tree, recipe_sha256, *, exit_code=None, observations=None):
    """Cross-check receipt-layer inventories against the frozen profile and native records."""
    gaps = []
    failures = {}
    result = dict(failures=failures, gaps=gaps, exclusions=[], selected_commands=[], exit_code=exit_code)
    try:
        with ZipFile(BytesIO(raw)) as archive:
            members = _members(archive)

            def load(name):
                return unique_json(archive.read(members[name]))

            def check_raw(name, expected):
                if digest(archive.read(members[name])) != expected:
                    raise ValueError(f"raw record hash differs for {name}")

            receipt = load("receipt.json")
            commands = load("commands.json")
            inventory = observations if observations is not None else load("observations.json")
            result["observations"] = inventory
            expected_lanes = profile["commands"]
            reported = inventory["expected_commands"]
            if not isinstance(reported, list) or sorted(reported) != sorted(expected_lanes):
                gaps.append("reported lanes differ from approved profile")
            if not isinstance(inventory["gaps"], list):
                raise ValueError("missing factual gap inventory")
            gaps.extend(inventory["gaps"])
            code = receipt["exit"]
            if result["exit_code"] is None:
                result["exit_code"] = code
            if (type(code) is not int or code < 0 or (exit_code is not None and exit_code != code)
                    or receipt["source"] != {"head": commit, "tree": tree}
                    or receipt["recipe_sha256"] != recipe_sha256
                    or receipt["status"] != "NATIVE_PROFILE_RESULTS_COLLECTED"
                    or receipt["pending"] != [] or receipt.get("error")
                    or receipt.get("invalidated_exclusions") or receipt.get("cleanup_errors")
                    or receipt.get("stability_server", {}).get("cleanup_errors")
                    or receipt.get("tools") != profile["tools"]):
                gaps.append("receipt identity, native completion, or tool identity differs")
            exclusions = receipt["baseline_exclusions"]
            result["exclusions"] = exclusions
            if exclusions != profile["exclusions"]:
                gaps.append("excluded coverage differs from the qualified profile")
            for item in inventory["failures"]:
                if (not isinstance(item["id"], str) or not item["id"] or item["id"] in failures
                        or item["command_id"] not in expected_lanes
                        or not isinstance(item["test_identity"], dict) or not item["test_identity"]
                        or item["outcome"] not in {"failed", "unexpected", "flaky"}
                        or not item["detail"] or not item["raw_locator"]):
                    raise ValueError("invalid failed observation")
                check_raw(item["raw_member"], item["raw_sha256"])
                failures[item["id"]] = item
            if not isinstance(commands, list):
                raise ValueError("missing native command records")
            seen = set()
            for command in commands:
                lane = command["id"]
                if lane in seen:
                    raise ValueError("duplicate native command")
                seen.add(lane)
                selected = expected_lanes.get(lane)
                if command["source"] != receipt["source"]:
                    gaps.append(f"{lane}: native command source differs")
                if (not isinstance(command["argv"], list) or not command["argv"]
                        or not all(isinstance(arg, str) for arg in command["argv"])
                        or not isinstance(command["cwd"], str) or not command["cwd"].startswith("/")
                        or not isinstance(command["environment"], dict)
                        or command["cleanup_errors"] != [] or command.get("timeout") or command.get("error")
                        or type(command["exit"]) is not int or command["exit"] < 0):
                    gaps.append(f"{lane}: execution or cleanup incomplete")
                check_raw(command["log"], command["sha256"])
                if selected is None:
                    if lane not in profile["setup"] or command["kind"] != "setup" or command["exit"] != 0:
                        gaps.append(f"{lane}: unexpected or unsuccessful prerequisite")
                    continue
                result["selected_commands"].append(lane)
                lane_failures = [item for item in failures.values() if item["command_id"] == lane]
                _check_lane(archive, members, command, selected, lane_failures, gaps, check_raw)
            if seen != set(expected_lanes) | set(profile["setup"]):
                gaps.append("native command selection is incomplete or unexpected")
            if (code == 0) != (not failures):
                gaps.append("native profile exit disagrees with observed failures")
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        gaps.append(f"incomplete native inventory: {exc}")
    return result


def _check_lane(archive, members, command, approved, failures, gaps, check_raw):
    lane = command["id"]
    kind = command["kind"]
    selection = command["selection"]
    identities = [identity(item) for item in selection["identities"]]
    failure_ids = [item["id"] for item in failures]
    failed_tests = [identity(item["test_identity"]) for item in failures]
    skipped_tests = [identity(item.get("test_identity", item)) for item in command["skips"]]
    raw_locations = {(item["raw_member"], identity(item["raw_locator"])) for item in failures}
    if (kind != approved["kind"] or not identities or len(identities) != len(set(identities))
            or identity(sorted(identities)) != approved["selection_sha256"]
            or selection["missing"] or selection["unexpected"] or selection.get("error")
            or command["skips"] != approved["skips"]
            or not set(failed_tests + skipped_tests) <= set(identities)
            or set(failed_tests) & set(skipped_tests)
            or len(failed_tests) != len(set(failed_tests)) or len(skipped_tests) != len(set(skipped_tests))
            or len(raw_locations) != len(failures)
            or sorted(command["failure_ids"]) != sorted(failure_ids)):
        gaps.append(f"{lane}: selection, skips, or failure inventory differs")
    zero_exit_with_observed_failure = False
    if kind == "bun":
        counts = command["counts"]
        observed = _count(counts["pass"]) + _count(counts["fail"]) + _count(counts.get("skip", 0))
        failed = counts["fail"]
        skipped = counts.get("skip", 0)
    elif kind == "playwright":
        report = command["report"]
        check_raw(report["member"], report["sha256"])
        stats = command["stats"]
        native = unique_json(archive.read(members[report["member"]]))["stats"]
        if stats != native:
            gaps.append(f"{lane}: report and native counts disagree")
        unexpected = _count(stats["unexpected"])
        flaky = _count(stats["flaky"])
        failed = unexpected + flaky
        # Playwright can report retries as flaky while returning exit zero.
        zero_exit_with_observed_failure = not unexpected and bool(flaky)
        skipped = _count(stats["skipped"])
        observed = _count(stats["expected"]) + failed + skipped
    elif kind == "indivisible":
        observed, skipped, failed = 1, 0, int(command["exit"] != 0)
    else:
        raise ValueError("unknown native command kind")
    exit_matches = (command["exit"] != 0) == bool(failed) or (
        command["exit"] == 0 and zero_exit_with_observed_failure)
    if (observed != len(identities) or skipped != len(command["skips"]) or failed != len(failures)
            or not exit_matches):
        gaps.append(f"{lane}: native counts or exit disagree with observation inventory")
    for failure in failures:
        expected = ({"file", "name"} if kind == "bun" else {"project", "file", "title_path"}
                    if kind == "playwright" else {"command"})
        raw_members = {command["log"]}
        if kind == "playwright":
            raw_members.add(command["report"]["member"])
        if set(failure["test_identity"]) != expected or failure["raw_member"] not in raw_members:
            gaps.append(f"{lane}: failed observation lacks exact native identity or evidence")


def validate_dispositions(receipt, dispositions, authority):
    if not receipt["execution_complete"] or receipt["gaps"]:
        hold("DIRECTED_VALIDATION_INCOMPLETE", "the exact candidate lacks complete full-profile evidence")
    failures = receipt["failures"]
    accounted = set()
    policy = authority["config"]["validation"]["policy"]
    for item in dispositions:
        if not isinstance(item, dict) or set(item) != {
            "receipt_id", "observation_id", "kind", "reference_receipt_id", "reference_observation_id"
        } or any(not isinstance(value, str) for value in item.values()):
            hold("DIRECTED_DISPOSITION_INVALID", "malformed validation disposition")
        failed = item["observation_id"]
        reference = authority["references"].get(item["reference_receipt_id"], {})
        match = reference.get("failures", {}).get(item["reference_observation_id"])
        if (not policy["allow_inherited_preexisting"] or item["kind"] != "inherited_preexisting"
                or item["receipt_id"] != receipt["receipt_id"] or failed not in failures
                or failed in accounted or match is None or any(
                    match[key] != failures[failed][key] for key in ("command_id", "test_identity")
                )):
            hold("DIRECTED_DISPOSITION_INVALID", "a disposition lacks an exact executed reference failure")
        accounted.add(failed)
    if set(failures) != accounted:
        hold("DIRECTED_FAILURE_UNACCOUNTED", "the final ACCEPT did not account for each observed failure")


def group_gone(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        pass
    return False


def execute_recipe(controller, effect, interrupted, timeout):
    """The caller persisted the exact invocation and owns the canonical lock."""
    store, batch, repository = controller.store, controller.batch, controller.repository
    intent = effect["intent"]
    candidate = intent["candidate"]
    root = store.root / "receipts" / batch["batch_id"] / effect["effect_id"]
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    before = repository.observe()
    if before.snapshot() != intent["before"] or controller.git_identity() != intent["git_before"]:
        hold("DIRECTED_VALIDATION_DRIFT", "candidate changed before validation")
    started = time.monotonic()
    code = None
    error = None
    child_gone = True
    try:
        with (root / "stdout").open("xb") as stdout, (root / "stderr").open("xb") as stderr:
            child = subprocess.Popen(intent["argv"], cwd=intent["cwd"], stdin=subprocess.DEVNULL,
                                     stdout=stdout, stderr=stderr, start_new_session=True,
                                     pass_fds=(controller.lock._fd,))
            while True:
                try:
                    code = child.wait(timeout=0.2)
                    break
                except subprocess.TimeoutExpired:
                    if interrupted() or time.monotonic() - started >= timeout:
                        error = "interrupted or timed out; recipe cleanup has not been established"
                        try:
                            os.killpg(child.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        code = child.wait(timeout=5)
                        break
            child_gone = group_gone(child.pid)
    except (OSError, subprocess.TimeoutExpired) as exc:
        error = str(exc)
    finally:
        after = repository.observe()
    stdout_data = (root / "stdout").read_bytes()
    stderr_data = (root / "stderr").read_bytes()
    retain = lambda data, suffix: store.receipt(batch["batch_id"], data, suffix)
    receipt = dict(receipt_id=effect["effect_id"], batch_id=batch["batch_id"],
                   candidate_commit=candidate["commit"], candidate_tree=candidate["tree"], parent=candidate["parent"],
                   recipe_sha256=batch["authority"]["recipe"]["sha256"],
                   recipe_metadata_sha256=batch["authority"]["recipe_metadata_sha256"],
                   argv=intent["argv"], cwd=intent["cwd"], exit_code=code,
                   stdout=retain(stdout_data, "log"), stderr=retain(stderr_data, "log"),
                   archive=None, observations_ref=None, selected_commands=[], failures={}, gaps=[], exclusions=[],
                   workspace_before_sha256=identity(before.snapshot()), workspace_after_sha256=identity(after.snapshot()),
                   created_at=time.time(), active_seconds=time.monotonic() - started)
    if error or not child_gone or code is None:
        receipt["gaps"].append(error or "validation exit or child cleanup is unknown")
    if receipt["workspace_before_sha256"] != receipt["workspace_after_sha256"] or not after.clean:
        receipt["gaps"].append("validation did not preserve the exact workspace")
    if controller.git_identity() != intent["git_before"]:
        receipt["gaps"].append("validation changed repository refs or local configuration")
    try:
        path, = stdout_data.decode().splitlines()
        archive_path = Path(path)
        if archive_path.suffix != ".zip":
            raise ValueError("stdout did not identify a ZIP")
        raw = protected_bytes(archive_path)
        receipt["archive"] = retain(raw, "zip")
        evidence = extract_archive(raw, batch["authority"]["profile"], candidate["commit"], candidate["tree"],
                                   receipt["recipe_sha256"], exit_code=code)
        receipt["gaps"].extend(evidence["gaps"])
        for key in ("selected_commands", "failures", "exclusions"):
            receipt[key] = evidence[key]
        if "observations" in evidence:
            receipt["observations_ref"] = retain(canonical(evidence["observations"]).encode(), "json")
    except (OSError, ValueError) as exc:
        receipt["gaps"].append(f"validation archive unavailable: {exc}")
    receipt["execution_complete"] = not receipt["gaps"]
    receipt["writers_reconciled"] = child_gone and error is None and code is not None
    return receipt
