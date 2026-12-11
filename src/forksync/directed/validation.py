"""Execute the approved recipe and correlate factual native observations.

The maintained project owns execution and its native receipt shape
(``receipt.json``/``commands.json``, native logs and Playwright reports).
ForkSync derives the required lane inventory from the frozen recipe's own
declarations and extracts only factual observations — exact failures,
native counts, and whatever selection identities the native records
actually carry. Where a runner's log suppresses passing identities (Bun
``--only-failures``), that limitation is recorded explicitly; ForkSync never
invents an inventory, runs tests a second time, or requires the project to
implement a ForkSync-specific protocol. Semantic adequacy of the available
evidence belongs to independent ACCEPT.
"""

from io import BytesIO
import ast
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import signal
import stat
import subprocess
import time
from zipfile import BadZipFile, ZipFile

from ..outcomes import ForksyncError
from ..runtime.native import observe_process
from .state import canonical, digest, hold, identity, read_evidence, unique_json


def recipe_profile(recipe_bytes):
    """Derive the required inventory from the frozen recipe's declarations.

    ``PLAN``/``EXCLUSIONS``/``BASELINE_EXCLUSIONS`` are literal declarations
    in the project-owned recipe; setup IDs are the literal ``run()`` labels
    in its full-mode driver plus ``<lane>-inventory`` setups for Playwright
    lanes carrying baseline exclusions. The frozen bytes are parsed, never
    imported or executed. ``tools`` is filled in by ``freeze()`` from the
    qualified F0 reference receipt.
    """
    try:
        tree = ast.parse(recipe_bytes.decode("utf-8"))
    except (UnicodeDecodeError, SyntaxError) as exc:
        raise ValueError(f"frozen recipe declarations are not parseable: {exc}")
    declarations = {}
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in {"PLAN", "EXCLUSIONS", "BASELINE_EXCLUSIONS"}):
            try:
                declarations[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError) as exc:
                raise ValueError(f"frozen recipe declaration {node.targets[0].id} is not literal: {exc}")
    plan = declarations.get("PLAN")
    exclusions = declarations.get("EXCLUSIONS")
    baseline = declarations.get("BASELINE_EXCLUSIONS")
    if not isinstance(plan, list) or not plan or not isinstance(exclusions, list) or not isinstance(baseline, list):
        raise ValueError("frozen recipe must declare PLAN, EXCLUSIONS and BASELINE_EXCLUSIONS")
    commands = {}
    for lane in plan:
        if not isinstance(lane, dict) or not {"id", "cwd", "argv", "kind"} <= set(lane):
            raise ValueError("frozen recipe PLAN lane is malformed")
        if (not isinstance(lane["id"], str) or not lane["id"] or lane["id"] in commands
                or not isinstance(lane["cwd"], str) or not isinstance(lane["argv"], list)
                or lane["kind"] not in {"bun", "playwright", "generated", "rule-tests"}):
            raise ValueError("frozen recipe PLAN lane is malformed")
        commands[lane["id"]] = {"kind": lane["kind"], "cwd": lane["cwd"], "skips": []}
    for entry in baseline:
        if (not isinstance(entry, dict) or not {"lane", "path", "blob", "titles"} <= set(entry)
                or entry["lane"] not in commands):
            raise ValueError("frozen recipe BASELINE_EXCLUSIONS entry is malformed")
    setup = []
    full = next((node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "full"), None)
    if full is not None:
        for node in ast.walk(full):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "run"
                    and node.args and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str) and node.args[0].value not in setup):
                setup.append(node.args[0].value)
            if isinstance(node, ast.For) and isinstance(node.iter, (ast.List, ast.Tuple)):
                for item in node.iter.elts:
                    if (isinstance(item, ast.Tuple) and item.elts and isinstance(item.elts[0], ast.Constant)
                            and isinstance(item.elts[0].value, str) and item.elts[0].value not in setup):
                        setup.append(item.elts[0].value)
    for lane_id, lane in commands.items():
        if lane["kind"] == "playwright" and any(entry["lane"] == lane_id for entry in baseline):
            inventory = f"{lane_id}-inventory"
            if inventory not in setup:
                setup.append(inventory)
    return {"commands": commands, "setup": setup, "exclusions": baseline,
            "profile_exclusions": exclusions, "tools": {}}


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


def _bun_results(text, lane_cwd):
    """(identity, outcome) per printed Bun result line, in log order.

    Header lines name the current file; the trailing ``N tests reached/skipped``
    recap sections repeat names without file attribution and are ignored.
    """
    results = []
    current = None
    recap = False
    for line in text.splitlines():
        if re.match(r"^\d+ tests (failed|skipped):\s*$", line):
            recap = True
            continue
        if recap:
            continue
        header = re.match(r"^(\S+\.(?:ts|tsx|js|jsx|mts|cts|mjs|cjs)):\s*$", line)
        if header:
            current = header.group(1)
            continue
        result = re.match(r"^\((pass|fail|skip|todo)\)\s+(.+?)(?:\s+\[[^\]]*\])?\s*$", line)
        if result and current:
            joined = posixpath.normpath(posixpath.join(lane_cwd, current)) if lane_cwd not in ("", ".") \
                else posixpath.normpath(current)
            outcome = {"pass": "passed", "fail": "failed", "skip": "skipped", "todo": "todo"}[result.group(1)]
            results.append(({"file": joined.removeprefix("./"), "name": result.group(2)}, outcome))
    return results


def _playwright_results(report, lane_cwd):
    """(internal key, identity, outcome, detail) per test in a native JSON report."""
    results = []
    root_dir = report.get("config", {}).get("rootDir")

    def repo_file(spec_file):
        if not root_dir:
            raise ValueError("native Playwright report lacks rootDir")
        candidate = Path(root_dir) / spec_file
        for ancestor in [Path(root_dir), *Path(root_dir).parents]:
            try:
                relative = candidate.relative_to(ancestor).as_posix()
            except ValueError:
                continue
            if lane_cwd in ("", ".") or relative == lane_cwd or relative.startswith(lane_cwd.rstrip("/") + "/"):
                return relative
        raise ValueError("native Playwright report file is outside the lane checkout")

    def visit(suite, titles=()):
        for spec in suite.get("specs", []):
            for test in spec["tests"]:
                key = (test["projectName"], spec["file"], (*titles, spec["title"]))
                ident = {"project": test["projectName"], "file": repo_file(spec["file"]),
                         "title_path": [*titles, spec["title"]]}
                outcome = {"expected": "passed", "skipped": "skipped", "flaky": "flaky",
                           "unexpected": "failed"}.get(test.get("status"))
                if outcome is None:
                    raise ValueError("native Playwright report has an unknown test status")
                detail = ""
                if outcome in ("failed", "flaky"):
                    messages = []
                    for item in test.get("results", []):
                        for error in item.get("errors", []):
                            if error.get("message"):
                                messages.append(error["message"])
                        if item.get("error", {}).get("message"):
                            messages.append(item["error"]["message"])
                    detail = "\n".join(messages).strip()
                results.append((key, ident, outcome, detail))
        for child in suite.get("suites", []):
            visit(child, (*titles, child["title"]))

    for suite in report["suites"]:
        visit(suite)
    return results


def _rule_records(text):
    rules = [{"name": match.group(2), "outcome": "passed" if match.group(1) == "PASS" else "failed"}
             for match in re.finditer(r"^(PASS|FAIL)\s+(\S+)", text, re.M)]
    aggregate = re.search(r"test result:\s*\w+\.\s*(\d+) passed;\s*(\d+) failed;", text)
    counts = None
    if aggregate:
        counts = {"passed": int(aggregate.group(1)), "failed": int(aggregate.group(2))}
    return rules, counts


def _report_member(command, members):
    raw = (command.get("environment") or {}).get("PLAYWRIGHT_JSON_OUTPUT_FILE")
    if not raw:
        return None
    base = PurePosixPath(raw).name
    direct = f"reports/{base}"
    if direct in members:
        return direct
    matches = [name for name in members if name.endswith("/" + base)]
    return matches[0] if len(matches) == 1 else None


def extract_archive(raw, profile, commit, tree, recipe_sha256, *, exit_code=None):
    """Extract factual observations from one project-native receipt archive.

    The archive carries only the recipe's existing records; ForkSync derives
    failures, available selection and counts from those native logs/reports
    and cross-checks them against the recipe-derived frozen inventory.
    """
    gaps = []
    failures = {}
    result = dict(failures=failures, gaps=gaps, exclusions=[], selected_commands=[],
                  exit_code=exit_code, cleanup_verified=False, selection={})
    try:
        with ZipFile(BytesIO(raw)) as archive:
            members = _members(archive)

            def load(name):
                return unique_json(archive.read(members[name]))

            def check_raw(name, expected):
                if digest(archive.read(members[name])) != expected:
                    raise ValueError(f"raw record hash differs for {name}")

            receipt = load("receipt.json")
            commands = unique_json(archive.read(members["commands.json"]))
            if not isinstance(commands, list):
                raise ValueError("missing native command records")
            if archive.testzip() is not None:
                raise ValueError("archive member failed ZIP integrity verification")
            expected_lanes = profile["commands"]
            code = receipt["exit"]
            if result["exit_code"] is None:
                result["exit_code"] = code
            if (type(code) is not int or code < 0 or (exit_code is not None and exit_code != code)
                    or receipt.get("source") != {"head": commit, "tree": tree}
                    or receipt.get("recipe_sha256") != recipe_sha256
                    or receipt.get("status") != "NATIVE_PROFILE_RESULTS_COLLECTED"
                    or receipt.get("pending") != [] or receipt.get("error")
                    or receipt.get("tools") != profile.get("tools", {})):
                gaps.append("receipt identity, native completion, or tool identity differs")
            baseline = receipt.get("baseline_exclusions")
            invalidated = receipt.get("invalidated_exclusions", [])
            profile_exclusions = receipt.get("exclusions", [])
            result["exclusions"] = {"baseline": baseline, "invalidated": invalidated,
                                    "profile": profile_exclusions}
            canon = lambda items: sorted(canonical(item) for item in items) if isinstance(items, list) else None
            if (not isinstance(baseline, list) or not isinstance(invalidated, list)
                    or canon(baseline + invalidated) != canon(profile["exclusions"])
                    or len({canonical(item) for item in baseline} & {canonical(item) for item in invalidated})
                    or profile_exclusions != profile.get("profile_exclusions", [])):
                gaps.append("excluded coverage differs from the recipe-declared policy")
            active_lanes = ({item["lane"] for item in baseline if isinstance(item, dict) and "lane" in item}
                            if isinstance(baseline, list) else set())
            by_id = {}
            seen = set()

            def add_failure(lane, ident, outcome, detail, member, locator):
                index = sum(1 for item in failures.values() if item["command_id"] == lane)
                failures[f"{lane}-failure-{index}"] = {
                    "id": f"{lane}-failure-{index}", "command_id": lane, "test_identity": ident,
                    "outcome": outcome, "detail": detail or outcome, "raw_member": member,
                    "raw_locator": locator, "raw_sha256": digest(archive.read(members[member]))}

            def lane_facts(kind, complete, limitations, executed, discovered, skipped, passed, counts):
                return {"kind": kind, "complete": complete, "limitations": limitations,
                        "executed": executed, "discovered": discovered, "skipped": skipped,
                        "passed": passed, "failed": [item["test_identity"] for item in failures.values()
                                                     if item["command_id"] == current_lane],
                        "counts": counts}

            for command in commands:
                lane = command["id"]
                if not isinstance(lane, str) or not lane or lane in seen:
                    raise ValueError("duplicate or malformed native command")
                seen.add(lane)
                by_id[lane] = command
                if command.get("source") != receipt.get("source"):
                    gaps.append(f"{lane}: native command source differs")
                sane = (isinstance(command.get("argv"), list) and bool(command["argv"])
                        and all(isinstance(arg, str) for arg in command["argv"])
                        and isinstance(command.get("cwd"), str) and command["cwd"].startswith("/")
                        and isinstance(command.get("environment"), dict)
                        and command.get("cleanup_errors") == [] and not command.get("timeout")
                        and not command.get("error")
                        and type(command.get("exit")) is int and command["exit"] >= 0)
                if not sane:
                    gaps.append(f"{lane}: execution or cleanup incomplete")
                check_raw(command["log"], command["sha256"])
                approved = expected_lanes.get(lane)
                if approved is None:
                    if (lane not in profile["setup"] or command.get("kind") != "setup"
                            or command.get("exit") != 0 or command.get("ok") is not True
                            or command.get("test_ok") is not True):
                        gaps.append(f"{lane}: unexpected or unsuccessful prerequisite")
                    continue
                result["selected_commands"].append(lane)
                current_lane = lane
                kind = approved["kind"]
                gaps_before = len(gaps)
                if command.get("kind") != kind:
                    gaps.append(f"{lane}: native command kind differs from the recipe declaration")
                log_text = archive.read(members[command["log"]]).decode(errors="replace")
                if kind == "bun":
                    parsed = _bun_results(log_text, approved["cwd"])
                    counts = command.get("counts") if isinstance(command.get("counts"), dict) else {}
                    cpass, cfail = _count(counts.get("pass", 0)), _count(counts.get("fail", 0))
                    cskip, ctodo = _count(counts.get("skip", 0)), _count(counts.get("todo", 0))
                    by_outcome = {name: [item for item, outcome in parsed if outcome == name]
                                  for name in ("passed", "failed", "skipped", "todo")}
                    if cfail != len(by_outcome["failed"]):
                        gaps.append(f"{lane}: identified Bun failures do not account for the native fail count")
                    if len(by_outcome["skipped"]) > cskip or len(by_outcome["todo"]) > ctodo:
                        gaps.append(f"{lane}: Bun skip/todo lines exceed native counts")
                    complete = len(by_outcome["passed"]) == cpass
                    if by_outcome["passed"] and not complete:
                        gaps.append(f"{lane}: Bun passing lines do not account for the native pass count")
                    limitations = [] if complete else [
                        f"passing identities unavailable: log lists {len(by_outcome['passed'])} of "
                        f"{cpass} passing tests (runner suppression such as --only-failures)"]
                    for ident in by_outcome["failed"]:
                        add_failure(lane, ident, "failed", f"Bun failure: {ident['name']}",
                                    command["log"], f"{ident['file']}::{ident['name']}")
                    if (command.get("exit") != 0) != (cfail > 0):
                        gaps.append(f"{lane}: Bun exit disagrees with native fail count")
                    if not by_outcome["passed"] and cpass == 0 and cfail == 0 and not by_outcome["skipped"]:
                        gaps.append(f"{lane}: zero Bun selection accounted")
                    skipped = ([{"test_identity": item, "outcome": "skipped"} for item in by_outcome["skipped"]]
                               + [{"test_identity": item, "outcome": "todo"} for item in by_outcome["todo"]])
                    facts = lane_facts(kind, complete, limitations, [item for item, _ in parsed],
                                       [item for item, _ in parsed] if complete else None,
                                       skipped, by_outcome["passed"] if complete else [],
                                       {"pass": cpass, "fail": cfail, "skip": cskip, "todo": ctodo})
                elif kind == "playwright":
                    lane_active = [item for item in baseline if isinstance(item, dict)
                                   and item.get("lane") == lane] if isinstance(baseline, list) else []
                    facts = _playwright_lane(archive, members, command, lane, approved, gaps,
                                             by_id, lane_active, add_failure)
                elif kind == "generated":
                    ident = {"command": lane}
                    if command.get("exit") != 0:
                        add_failure(lane, ident, "failed", log_text[-2000:].strip() or f"{lane} exited {command['exit']}",
                                    command["log"], lane)
                    facts = lane_facts(kind, True, [], [ident], [ident], [], [], {"command": 1})
                elif kind == "rule-tests":
                    rules, aggregate = _rule_records(log_text)
                    parsed_failed = [rule for rule in rules if rule["outcome"] == "failed"]
                    complete = (aggregate is not None and aggregate["passed"] == len(rules) - len(parsed_failed)
                                and aggregate["failed"] == len(parsed_failed) and bool(rules))
                    if aggregate is None:
                        gaps.append(f"{lane}: ast-grep aggregate counts are missing")
                    elif not complete:
                        gaps.append(f"{lane}: ast-grep rule records disagree with aggregate counts")
                    if (command.get("exit") != 0) != bool(parsed_failed):
                        gaps.append(f"{lane}: ast-grep exit disagrees with failed rules")
                    for rule in parsed_failed:
                        add_failure(lane, {"command": f"{lane}:{rule['name']}"}, "failed",
                                    f"ast-grep rule failed: {rule['name']}", command["log"], f"{lane}:{rule['name']}")
                    identities = [{"command": f"{lane}:{rule['name']}"} for rule in rules]
                    facts = lane_facts(kind, complete, [] if complete else ["ast-grep rule inventory incomplete"],
                                       identities, identities, [],
                                       [{"command": f"{lane}:{rule['name']}"} for rule in rules
                                        if rule["outcome"] == "passed"],
                                       {"pass": aggregate["passed"] if aggregate else 0,
                                        "fail": aggregate["failed"] if aggregate else 0})
                else:
                    raise ValueError("unknown recipe lane kind")
                lane_failed = any(item["command_id"] == lane for item in failures.values())
                if kind == "playwright":
                    exit_matches = (command.get("exit") == 0) == (facts["counts"].get("unexpected", 0) == 0)
                else:
                    exit_matches = (command.get("exit") == 0) == (not lane_failed)
                execution_ok = len(gaps) == gaps_before and exit_matches
                green = execution_ok and not any(item["command_id"] == lane for item in failures.values())
                if command.get("ok") is not green or command.get("test_ok") is not green:
                    gaps.append(f"{lane}: native ok/test_ok disagrees with the extracted execution")
                result["selection"][lane] = facts
            missing_lanes = set(expected_lanes) - seen
            if missing_lanes:
                gaps.append("native lane selection is incomplete: " + ", ".join(sorted(missing_lanes)))
            unexpected = seen - set(expected_lanes) - set(profile["setup"])
            if unexpected:
                gaps.append("unexpected native commands: " + ", ".join(sorted(unexpected)))
            required = set()
            for setup_id in profile["setup"]:
                base_lane = setup_id.removesuffix("-inventory")
                if setup_id.endswith("-inventory") and base_lane in expected_lanes:
                    if base_lane in active_lanes and base_lane in seen:
                        required.add(setup_id)
                else:
                    required.add(setup_id)
            if receipt.get("pending") == [] and not required <= seen:
                gaps.append("setup accounting is incomplete: " + ", ".join(sorted(required - seen)))
            if ((code == 0) != (not failures)
                    or "all_selected_commands_green" in receipt
                    and receipt["all_selected_commands_green"] is not (code == 0)):
                gaps.append("native profile exit disagrees with observed failures")
            # Cleanup is established from the recipe's own per-command records:
            # every launched record present, logs intact (checked above), all
            # cleanup records empty, and any stability server stopped cleanly.
            # A complete claim (empty pending) additionally requires every
            # expected lane/setup record; missing records are never proof of
            # non-launch. An incomplete but stopped run (pending lanes, all
            # launched records clean) verifies cleanup while still gapping.
            launched_clean = bool(
                all(command.get("cleanup_errors") == [] and command.get("source") == receipt.get("source")
                    for command in commands)
                and (receipt.get("stability_server") is None
                     or receipt["stability_server"].get("cleanup_errors") == []))
            complete_accounting = receipt.get("pending") != [] or (
                not (set(expected_lanes) - seen) and required <= seen)
            result["cleanup_verified"] = launched_clean and complete_accounting
            result["observations"] = {
                "expected_commands": list(expected_lanes), "failures": list(failures.values()),
                "gaps": gaps, "exclusions": result["exclusions"], "source": receipt.get("source"),
                "exit_code": result["exit_code"], "selection": result["selection"]}
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        gaps.append(f"incomplete native inventory: {exc}")
    return result


def _playwright_lane(archive, members, command, lane, approved, gaps, by_id, active_entries, add_failure):
    def incomplete(limitations):
        return {"kind": "playwright", "complete": False, "limitations": limitations,
                "executed": [], "discovered": None, "skipped": [], "passed": [], "failed": [],
                "counts": {}}

    member = _report_member(command, members)
    if member is None:
        gaps.append(f"{lane}: missing native Playwright report")
        return incomplete(["native Playwright report unavailable"])
    try:
        report = unique_json(archive.read(members[member]))
    except (ValueError, KeyError) as exc:
        gaps.append(f"{lane}: unreadable native Playwright report: {exc}")
        return incomplete(["native Playwright report unreadable"])
    stats = command.get("stats")
    if stats != report.get("stats"):
        gaps.append(f"{lane}: report and native stats disagree")
        stats = report.get("stats", {})
    try:
        parsed = _playwright_results(report, approved["cwd"])
    except (ValueError, KeyError, TypeError) as exc:
        gaps.append(f"{lane}: native Playwright report cannot be inventoried: {exc}")
        return incomplete(["native Playwright report inventory unavailable"])
    executed = [ident for _, ident, _, _ in parsed]
    skipped = [ident for _, ident, outcome, _ in parsed if outcome == "skipped"]
    passed = [ident for _, ident, outcome, _ in parsed if outcome == "passed"]
    for _, ident, outcome, detail in parsed:
        if outcome in ("failed", "flaky"):
            add_failure(lane, ident, "unexpected" if outcome == "failed" else "flaky", detail,
                        member, f"{ident['project']}::{ident['file']}::{' > '.join(ident['title_path'])}")
    try:
        counts = {"expected": _count(stats.get("expected", 0)), "unexpected": _count(stats.get("unexpected", 0)),
                  "flaky": _count(stats.get("flaky", 0)), "skipped": _count(stats.get("skipped", 0))}
    except (ValueError, AttributeError):
        gaps.append(f"{lane}: native Playwright stats are malformed")
        return incomplete(["native Playwright stats unavailable"])
    if len(parsed) != sum(counts.values()) or len(skipped) != counts["skipped"]:
        gaps.append(f"{lane}: Playwright report counts differ from native stats")
    if (command.get("exit") != 0) != (counts["unexpected"] > 0):
        gaps.append(f"{lane}: Playwright exit disagrees with unexpected count")
    discovered = executed
    basis = "native-report"
    inventory_command = by_id.get(f"{lane}-inventory")
    if active_entries and inventory_command is None:
        gaps.append(f"{lane}: baseline exclusions require the native inventory setup")
    elif inventory_command is not None:
        inventory_member = _report_member(inventory_command, members)
        if inventory_member is None:
            gaps.append(f"{lane}: missing native inventory report")
        else:
            try:
                inventory = _playwright_results(unique_json(archive.read(members[inventory_member])),
                                                 approved["cwd"])
            except (ValueError, KeyError, TypeError) as exc:
                gaps.append(f"{lane}: native inventory report cannot be inventoried: {exc}")
                inventory = None
            if inventory is not None:
                # The recipe's genuine --list inventory bounds selection:
                # expected = inventoried tests minus this lane's active
                # baseline exclusions, reconciled exactly with execution.
                active_keys = {(item.get("project"), item.get("file"), tuple(item.get("titles", [])))
                               for item in active_entries}
                inventory_keys = {key for key, _, _, _ in inventory}
                if not active_keys <= inventory_keys:
                    gaps.append(f"{lane}: baseline exclusion no longer matches the native inventory")
                selected_keys = inventory_keys - active_keys
                executed_keys = {key for key, _, _, _ in parsed}
                if executed_keys != selected_keys:
                    gaps.append(f"{lane}: executed selection differs from the native inventory")
                discovered = [ident for key, ident, _, _ in inventory if key in selected_keys]
                basis = "inventory+report"
    return {"kind": "playwright", "complete": True, "limitations": [], "executed": executed,
            "discovered": discovered, "skipped": skipped, "passed": passed,
            "failed": [ident for _, ident, outcome, _ in parsed if outcome in ("failed", "flaky")],
            "counts": counts, "basis": basis}


def identity_set(records, kind):
    fields = {"bun": {"file", "name"}, "playwright": {"project", "file", "title_path"},
              "generated": {"command"}, "rule-tests": {"command"}, "indivisible": {"command"}}[kind]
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
    return facts.get("executed") or facts.get("discovered") or []


def coverage_changes(selection, authority):
    """Compare actual source-specific inventories where they are complete.

    Complete lanes (Playwright reports, ast-grep records, Bun logs that list
    every passing test) support removed/newly-skipped accounting. Bun lanes
    whose logs suppress passing identities support only the narrower fact
    that a previously failing identity is now skipped; the remaining
    limitation is for ACCEPT to examine in test/entrypoint changes.
    """
    changes = {}
    commands = authority["profile"]["commands"]
    for lane, facts in selection.items():
        kind = commands.get(lane, {}).get("kind", facts.get("kind"))
        skipped = {identity(test.get("test_identity", test)): test.get("test_identity", test)
                   for test in facts.get("skipped", [])}
        if kind == "bun" and not facts.get("complete", facts.get("discovered") is not None):
            known_failures = {}
            for reference_id, reference in applicable_references(authority).items():
                reference_lane = reference["selection"].get(lane, {})
                for ident in reference_lane.get("failed", []):
                    known_failures.setdefault(identity(ident), (ident, []))[1].append(reference_id)
            for test_id, test in skipped.items():
                if test_id in known_failures:
                    changes[f"{lane}:{test_id}"] = dict(kind="new_skip", command_id=lane, test_identity=test,
                                                        reference_receipt_ids=known_failures[test_id][1])
            continue
        present = {identity(test) for test in _executed_inventory(facts)}
        approved_skips = {identity(test.get("test_identity", test))
                          for test in commands.get(lane, {}).get("skips", [])}
        known = {}
        reference_skipped = set()
        for reference_id, reference in applicable_references(authority).items():
            reference_lane = reference["selection"].get(lane, {})
            reference_skips = {identity(test.get("test_identity", test))
                               for test in reference_lane.get("skipped", [])}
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
