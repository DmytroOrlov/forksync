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

from ..outcomes import ForksyncError
from ..runtime.native import observe_process
from .state import canonical, digest, hold, identity, read_evidence, unique_json


def read_profile(authority):
    blocks = re.findall(rb"^\x60\x60\x60forksync-validation-profile\n(.*?)^\x60\x60\x60[ \t]*$", authority, re.M | re.S)
    if len(blocks) != 1:
        raise ValueError("validation authority must contain one qualified forksync-validation-profile inventory")
    profile = unique_json(blocks[0])
    required = {"commands", "setup", "exclusions", "tools"}
    if not isinstance(profile, dict) or not required <= set(profile) <= required | {"profile_exclusions"}:
        raise ValueError("invalid qualified validation profile policy")
    profile.setdefault("profile_exclusions", [])
    commands = profile["commands"]
    if not isinstance(commands, dict) or not commands or not isinstance(profile["tools"], dict):
        raise ValueError("missing independently qualified commands or tools")
    if not isinstance(profile["setup"], list) or any(not isinstance(key, str) or not key for key in profile["setup"]):
        raise ValueError("invalid setup inventory")
    if len(set(profile["setup"])) != len(profile["setup"]) or set(profile["setup"]) & commands.keys():
        raise ValueError("duplicate qualified commands")
    if not all(isinstance(profile[key], list) for key in ("exclusions", "profile_exclusions")):
        raise ValueError("invalid exclusion inventory")
    for command in commands.values():
        if not isinstance(command, dict) or set(command) not in ({"kind", "skips"}, {"kind", "skips", "strict_success"}):
            raise ValueError("invalid qualified lane")
        if command["kind"] not in {"bun", "playwright", "indivisible"} or not isinstance(command["skips"], list):
            raise ValueError("invalid qualified lane kind or skips")
        if "strict_success" in command and type(command["strict_success"]) is not bool:
            raise ValueError("invalid qualified lane strict_success")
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
    result = dict(failures=failures, gaps=gaps, exclusions=[], selected_commands=[], exit_code=exit_code, cleanup_verified=False, selection={})
    try:
        with ZipFile(BytesIO(raw)) as archive:
            members = _members(archive)

            def load(name):
                return unique_json(archive.read(members[name]))

            def check_raw(name, expected):
                if digest(archive.read(members[name])) != expected:
                    raise ValueError(f"raw record hash differs for {name}")

            receipt = load("receipt.json")
            command_bytes = archive.read(members["commands.json"])
            commands = unique_json(command_bytes)
            # The outer wrapper and its native lanes can own different groups.
            # Only the approved recipe can attest cleanup of the lanes it launched.
            stability = receipt.get("stability_server")
            finalization = receipt.get("native_finalization")
            expected_commands = set(profile["commands"]) | set(profile["setup"])
            recorded_ids = [command["id"] for command in commands] if isinstance(commands, list) else []
            finalized = (
                isinstance(commands, list)
                and isinstance(finalization, dict)
                and finalization == {"commands_sha256": digest(command_bytes),
                                     "stability_server_launched": stability is not None,
                                     "not_launched": sorted(expected_commands - set(recorded_ids))}
                and finalization["stability_server_launched"] is (stability is not None)
                and receipt.get("source") == {"head": commit, "tree": tree}
                and receipt.get("recipe_sha256") == recipe_sha256
                and receipt.get("cleanup_errors", []) == []
                and (stability is None or stability.get("cleanup_errors") == [])
                and all(command.get("cleanup_errors") == [] and command.get("source") == receipt["source"]
                        for command in commands)
            )
            if finalized:
                if archive.testzip() is not None:
                    raise ValueError("archive member failed ZIP integrity verification")
                if len(set(recorded_ids)) != len(recorded_ids):
                    raise ValueError("duplicate native command in finalization")
                for command in commands:
                    check_raw(command["log"], command["sha256"])
                result["cleanup_verified"] = True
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
            profile_exclusions = receipt.get("exclusions", [])
            result["exclusions"] = {"baseline": exclusions, "profile": profile_exclusions}
            if exclusions != profile["exclusions"] or profile_exclusions != profile.get("profile_exclusions", []):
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
                    if (lane not in profile["setup"] or command["kind"] != "setup" or command["exit"] != 0
                            or command.get("ok") is not True or command.get("test_ok") is not True):
                        gaps.append(f"{lane}: unexpected or unsuccessful prerequisite")
                    continue
                result["selected_commands"].append(lane)
                lane_failures = [item for item in failures.values() if item["command_id"] == lane]
                # A lane has exactly one selection basis: a genuine independent
                # discovery record, or an explicit native-report basis bound to
                # a hashed raw report. The latter is accounting over the actual
                # execution report, never a manufactured discovery record.
                discovery_map = inventory.get("discovery")
                report_map = inventory.get("native_reports", {})
                if not isinstance(discovery_map, dict) or not isinstance(report_map, dict):
                    raise ValueError("missing factual discovery/native-report inventory")
                if lane in discovery_map and lane in report_map:
                    raise ValueError(f"{lane}: both native discovery and native-report basis supplied")
                if lane in discovery_map:
                    discovery = discovery_map[lane]
                    check_raw(discovery["member"], discovery["sha256"])
                    discovered_doc = load(discovery["member"])
                    if discovered_doc["source"] != receipt["source"] or discovered_doc["command_id"] != lane:
                        raise ValueError(f"{lane}: native discovery belongs to a different source or lane")
                    discovered, report_basis = discovered_doc["identities"], None
                elif lane in report_map:
                    report_basis = report_map[lane]
                    if (not isinstance(report_basis, dict) or set(report_basis) != {"basis", "member", "sha256"}
                            or report_basis["basis"] != "native-report"):
                        raise ValueError(f"{lane}: native-report basis is not explicit")
                    check_raw(report_basis["member"], report_basis["sha256"])
                    discovered = None
                else:
                    raise ValueError(f"{lane}: missing native discovery or native-report basis")
                approved_filtered = set()
                if selected["kind"] == "bun":
                    for item in profile["exclusions"]:
                        if "test_identity" in item and item.get("command_id") == lane:
                            approved_filtered.add(identity(item["test_identity"]))
                        elif item.get("lane") == lane and "path" in item and "titles" in item:
                            approved_filtered.add(identity(
                                {"file": item["path"], "name": " > ".join(item["titles"])}))
                result["selection"][lane] = _check_lane(
                    archive, members, command, selected, discovered, lane_failures, gaps, check_raw,
                    report_basis=report_basis, approved_filtered=approved_filtered)
            discovery_map = inventory.get("discovery")
            report_map = inventory.get("native_reports", {})
            if (not isinstance(discovery_map, dict) or not isinstance(report_map, dict)
                    or set(discovery_map) & set(report_map)
                    or set(discovery_map) | set(report_map) != set(expected_lanes)):
                gaps.append("native discovery/native-report lanes differ from the approved profile")
            if seen != expected_commands:
                gaps.append("native command selection is incomplete or unexpected")
            if ((code == 0) != (not failures)
                    or "all_selected_commands_green" in receipt
                    and receipt["all_selected_commands_green"] is not (code == 0)):
                gaps.append("native profile exit disagrees with observed failures")
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        gaps.append(f"incomplete native inventory: {exc}")
    return result


def _check_lane(archive, members, command, approved, discovered, failures, gaps, check_raw,
                *, report_basis=None, approved_filtered=frozenset()):
    lane = command["id"]
    kind = command["kind"]
    selection = command["selection"]
    identities = identity_set(selection["identities"], kind)
    # With a genuine discovery record the executed inventory must match it
    # exactly. Without one (report_basis), the executed inventory is the
    # report-derived inventory and is validated against counts, exit, the
    # approved invocation and the frozen profile below; it is not compared
    # against a discovery record that does not exist.
    expected = identity_set(discovered, kind) if discovered is not None else identities
    basis_ok = True
    if discovered is None:
        report = command.get("report")
        if kind == "bun":
            basis_ok = (
                isinstance(report_basis, dict) and report_basis.get("basis") == "native-report"
                and isinstance(report, dict)
                and report.get("member") == report_basis.get("member")
                and report.get("sha256") == report_basis.get("sha256")
                and "--reporter=junit" in command["argv"]
                and any(arg.startswith("--reporter-outfile=") for arg in command["argv"]))
            if isinstance(report, dict) and report.get("member") == (report_basis or {}).get("member"):
                check_raw(report["member"], report["sha256"])
        elif kind == "playwright":
            basis_ok = (
                isinstance(report_basis, dict) and report_basis.get("basis") == "native-report"
                and isinstance(report, dict)
                and report.get("member") == report_basis.get("member")
                and report.get("sha256") == report_basis.get("sha256"))
        elif kind == "indivisible":
            basis_ok = (
                isinstance(report_basis, dict) and report_basis.get("basis") == "native-report"
                and identities == {identity({"command": lane})}
                and (report_basis or {}).get("member") == command["log"]
                and (report_basis or {}).get("sha256") == command["sha256"])
    failure_ids = [item["id"] for item in failures]
    failed_tests = [identity(item["test_identity"]) for item in failures]
    skipped_tests = [identity(item.get("test_identity", item)) for item in command["skips"]]
    raw_locations = {(item["raw_member"], identity(item["raw_locator"])) for item in failures}
    if (kind != approved["kind"] or not expected or identities != expected or not basis_ok
            or selection["missing"] or selection["unexpected"] or selection.get("error")
            or not set(failed_tests + skipped_tests) <= identities
            or set(failed_tests) & set(skipped_tests)
            or len(failed_tests) != len(set(failed_tests)) or len(skipped_tests) != len(set(skipped_tests))
            or len(raw_locations) != len(failures)
            or sorted(command["failure_ids"]) != sorted(failure_ids)):
        gaps.append(f"{lane}: selection, skips, or failure inventory differs")
    zero_exit_with_observed_failure = False
    filtered = _count(command["counts"].get("filtered", 0)) if kind == "bun" and isinstance(command.get("counts"), dict) else 0
    filtered_tests = selection.get("filtered", [])
    if filtered or filtered_tests:
        # Filtering removes cases from the executed inventory. Only the exact
        # positively established approved exclusions, with a matching native
        # filtered count, may be removed; any other filtering is a gap.
        filtered_ids = identity_set(filtered_tests, kind) if filtered_tests else set()
        if (kind != "bun" or filtered != len(filtered_tests) or not filtered_ids
                or filtered_ids & identities or filtered_ids != set(approved_filtered)):
            gaps.append(f"{lane}: native filtering is not accounted for by an approved exclusion")
    if kind == "bun":
        counts = command["counts"]
        if isinstance(command.get("report"), dict):
            check_raw(command["report"]["member"], command["report"]["sha256"])
        todo = _count(counts.get("todo", 0))
        observed = (_count(counts["pass"]) + _count(counts["fail"])
                    + _count(counts.get("skip", 0)) + todo)
        failed = counts["fail"]
        # Skips and todos are both selected-but-not-executed; the recipe
        # preserves which is which in each skips entry's outcome.
        skipped = counts.get("skip", 0) + todo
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
            or observed <= skipped or not exit_matches):
        gaps.append(f"{lane}: native counts or exit disagree with observation inventory")
    # An unsuccessful native lane needs its own executed red observations.
    # An unrelated lane being red cannot explain an unsuccessful lane.
    green = not failures
    if command.get("ok") is not green or command.get("test_ok") is not green:
        gaps.append(f"{lane}: native ok/test_ok disagrees with the accounted execution")
    for failure in failures:
        expected = ({"file", "name"} if kind == "bun" else {"project", "file", "title_path"}
                    if kind == "playwright" else {"command"})
        raw_members = {command["log"]}
        if kind == "playwright":
            raw_members.add(command["report"]["member"])
        elif kind == "bun" and isinstance(command.get("report"), dict):
            # Bun failure evidence may reference its verified JUnit report
            # (hash-checked above) as well as the console log.
            raw_members.add(command["report"]["member"])
        if set(failure["test_identity"]) != expected or failure["raw_member"] not in raw_members:
            gaps.append(f"{lane}: failed observation lacks exact native identity or evidence")


    return {"discovered": discovered, "executed": selection["identities"], "skipped": command["skips"],
            "basis": "discovery" if discovered is not None else "native-report",
            "passed": [item for item in selection["identities"] if identity(item) not in failed_tests + skipped_tests]}


def identity_set(records, kind):
    fields = {"bun": {"file", "name"}, "playwright": {"project", "file", "title_path"},
              "indivisible": {"command"}}[kind]
    if not isinstance(records, list) or any(not isinstance(record, dict) or set(record) != fields for record in records):
        raise ValueError("missing exact native test identities")
    ids = {identity(record) for record in records}
    if len(ids) != len(records):
        raise ValueError("duplicated native test identity")
    return ids


def applicable_references(authority):
    config = authority["config"]
    qualified = config["validation"]["policy"]["qualification"].get("endpoint_applicable_reference_ids", [])
    return {key: ref for key, ref in authority["references"].items()
            if ref["candidate_commit"] in {config["accepted_fork"], config["endpoint"]} or key in qualified}


def _executed_inventory(facts):
    # Compare actual executed inventories. A native-report lane has no
    # discovery record to compare; its executed (report-derived) inventory is
    # the factual present set. Older stored selections may carry only
    # "discovered", which equalled executed under a discovery basis.
    return facts.get("executed") or facts.get("discovered") or []


def coverage_changes(selection, authority):
    """Compare source-specific factual inventories. ACCEPT judges equivalence."""
    changes = {}
    for lane, facts in selection.items():
        present = {identity(test) for test in _executed_inventory(facts)}
        skipped = {identity(test.get("test_identity", test)): test.get("test_identity", test)
                   for test in facts["skipped"]}
        approved_skips = {identity(test.get("test_identity", test))
                          for test in authority["profile"]["commands"][lane]["skips"]}
        known = {}
        reference_skipped = set()
        for reference_id, reference in applicable_references(authority).items():
            reference_lane = reference["selection"][lane]
            reference_skips = {identity(test.get("test_identity", test)) for test in reference_lane["skipped"]}
            reference_skipped |= reference_skips
            for test in _executed_inventory(reference_lane):
                test_id = identity(test)
                if test_id not in reference_skips:
                    entry = known.setdefault(test_id, (test, []))
                    entry[1].append(reference_id)
        for test_id, (test, references) in known.items():
            if test_id not in present:
                changes[f"{lane}:{test_id}"] = dict(kind="removed", command_id=lane, test_identity=test,
                                                    reference_receipt_ids=references)
        for test_id, test in skipped.items():
            # A skip is new only if the test actually executed in a reference,
            # or was neither skipped in a reference nor approved in the
            # profile. A test skipped in the reference itself and still
            # skipped is not newly skipped coverage.
            if test_id in known or (test_id not in approved_skips and test_id not in reference_skipped):
                changes[f"{lane}:{test_id}"] = dict(kind="new_skip", command_id=lane, test_identity=test,
                                                    reference_receipt_ids=known.get(test_id, (None, []))[1])
    return changes


def validate_coverage_dispositions(receipt, dispositions, authority):
    changes = receipt["coverage_changes"]
    accounted = set()
    for item in dispositions:
        common = {"coverage_id", "receipt_id", "command_id", "assessment"}
        if (not isinstance(item, dict) or set(item) not in (
                common | {"replacement"}, common | {"kind", "authority_document", "authority_excerpt"})):
            hold("DIRECTED_COVERAGE_UNACCOUNTED", "review supplied an invalid coverage disposition")
        change = item["coverage_id"]
        lane = item["command_id"]
        if (not isinstance(change, str) or not isinstance(lane, str)
                or change not in changes or change in accounted or item["receipt_id"] != receipt["receipt_id"]
                or not isinstance(item["assessment"], str) or not item["assessment"].strip()):
            hold("DIRECTED_COVERAGE_UNACCOUNTED", "review disposition does not identify exact coverage and receipt")
        if "replacement" in item:
            if item["replacement"] not in receipt["selection"].get(lane, {}).get("passed", []):
                hold("DIRECTED_COVERAGE_UNACCOUNTED", "review lacks an exact passing replacement")
        else:
            loss = changes[change]
            excerpt = item["authority_excerpt"]
            document = item["authority_document"]
            documents = authority["documents"]
            references = authority["references"]
            if (item["kind"] not in ("retired", "nonapplicable")
                    or lane != loss["command_id"] or loss["kind"] != "removed"
                    or not loss["reference_receipt_ids"] or any(
                        references[key]["candidate_commit"] == authority["config"]["accepted_fork"]
                        for key in loss["reference_receipt_ids"])
                    or document not in ("fork-contract.md", "fork-keepers.md", "fork-seams.md", "validation-authority.md")
                    or not isinstance(excerpt, str) or not excerpt.strip()
                    or excerpt not in read_evidence(documents[document]).decode()):
                hold("DIRECTED_COVERAGE_UNACCOUNTED", "retirement requires removed upstream-only coverage and frozen authority")
        accounted.add(change)
    if accounted != set(changes):
        hold("DIRECTED_COVERAGE_UNACCOUNTED", "independent review did not account for removed or newly skipped coverage")


def validate_dispositions(receipt, dispositions, authority):
    if not receipt["execution_complete"] or receipt["gaps"]:
        hold("DIRECTED_VALIDATION_INCOMPLETE", "the exact candidate lacks complete full-profile evidence")
    failures = receipt["failures"]
    accounted = set()
    policy = authority["config"]["validation"]["policy"]
    references = applicable_references(authority)
    for item in dispositions:
        if not isinstance(item, dict) or set(item) != {
            "receipt_id", "observation_id", "kind", "reference_receipt_id", "reference_observation_id"
        } or any(not isinstance(value, str) for value in item.values()):
            hold("DIRECTED_DISPOSITION_INVALID", "malformed validation disposition")
        failed = item["observation_id"]
        reference = references.get(item["reference_receipt_id"], {})
        match = reference.get("failures", {}).get(item["reference_observation_id"])
        strict = bool(failed in failures and authority.get("profile", {}).get("commands", {})
                      .get(failures[failed]["command_id"], {}).get("strict_success"))
        if (strict or not policy["allow_inherited_preexisting"] or item["kind"] != "inherited_preexisting"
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


def read_emitted_archive(path):
    if not path.is_absolute() or ".." in path.parts or path.suffix != ".zip":
        raise ValueError("stdout did not identify an absolute ZIP")
    parent = path.parent
    temporary_alias = Path("/tmp")
    if parent.is_relative_to(temporary_alias):
        parent = temporary_alias.resolve(strict=True) / parent.relative_to(temporary_alias)
    if parent.resolve(strict=True) != parent:
        raise ValueError("validation archive has an untrusted parent")
    directory = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(descriptor, "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("validation archive is not a regular file")
            data = stream.read()
            after = os.fstat(stream.fileno())
            current = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
            stamp = lambda info: (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
            if stamp(before) != stamp(after) or stamp(after) != stamp(current):
                raise ValueError("validation archive changed while being captured")
            return data
    finally:
        os.close(directory)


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
    child_gone = False
    cleanup_verified = False
    try:
        with (root / "stdout").open("xb") as stdout, (root / "stderr").open("xb") as stderr:
            child = subprocess.Popen(intent["argv"], cwd=intent["cwd"], stdin=subprocess.DEVNULL,
                                     stdout=stdout, stderr=stderr, start_new_session=True,
                                     pass_fds=(controller.lock._fd,))
            process = {"pid": child.pid, "pgid": child.pid, "started_at": time.time()}
            try:
                observed = observe_process(child.pid)
                process.update(process_start=observed.process_start, owner_uid=observed.owner_uid,
                               executable=str(observed.executable_realpath))
            except ForksyncError:
                # A fast exit can make the process identity unavailable. Its
                # actual wait result and recipe cleanup evidence remain required.
                pass
            store.amend_intent(effect, dict(effect["intent"], process=process, streams=str(root)))
            while True:
                try:
                    code = child.wait(timeout=0.2)
                    break
                except subprocess.TimeoutExpired:
                    if interrupted() or time.monotonic() - started >= timeout:
                        error = "interrupted or timed out; recipe cleanup has not been established"
                        try:
                            os.kill(child.pid, signal.SIGINT)
                        except ProcessLookupError:
                            pass
                        try:
                            code = child.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            os.killpg(child.pid, signal.SIGKILL)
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
                   process=effect["intent"].get("process"),
                   stdout=retain(stdout_data, "log"), stderr=retain(stderr_data, "log"),
                   archive=None, observations_ref=None, selected_commands=[], failures={}, gaps=[], exclusions=[],
                   selection={}, coverage_changes={},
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
        raw = read_emitted_archive(Path(path))
        receipt["archive"] = retain(raw, "zip")
        evidence = extract_archive(raw, batch["authority"]["profile"], candidate["commit"], candidate["tree"],
                                   receipt["recipe_sha256"], exit_code=code)
        receipt["gaps"].extend(evidence["gaps"])
        cleanup_verified = evidence["cleanup_verified"]
        for key in ("selected_commands", "failures", "exclusions", "selection"):
            receipt[key] = evidence[key]
        if not evidence["gaps"]:
            receipt["coverage_changes"] = coverage_changes(receipt["selection"], batch["authority"])
        if "observations" in evidence:
            receipt["observations_ref"] = retain(canonical(evidence["observations"]).encode(), "json")
    except (OSError, ValueError) as exc:
        receipt["gaps"].append(f"validation archive unavailable: {exc}")
    receipt["writers_reconciled"] = child_gone and cleanup_verified and code is not None
    if not receipt["writers_reconciled"]:
        receipt["gaps"].append("native lane or outer process cleanup has not been established")
    receipt["execution_complete"] = not receipt["gaps"]
    return receipt
