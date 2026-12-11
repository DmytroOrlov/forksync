"""Synthetic project-native validation recipe, copied into disposable Git fixtures."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile


def main():
    profile = json.loads(Path(os.environ["FIXTURE_PROFILE"]).read_text())
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], text=True).strip()
    raw = json.dumps(profile).encode()
    # Synthetic native report (the real recipes parse actual Bun JUnit /
    # Playwright JSON; this fixture only needs hashed raw evidence).
    report_bytes = json.dumps(dict(identities=profile["identities"])).encode()
    report_sha256 = hashlib.sha256(report_bytes).hexdigest()
    failure_member = "native-report.xml" if profile.get("failure_evidence") == "report" else "native.json"
    failure_sha256 = report_sha256 if failure_member == "native-report.xml" else hashlib.sha256(raw).hexdigest()
    failures = [
        dict(id=f"failure-{index}", command_id="unit", test_identity=identity,
             outcome="failed", detail="fixture assertion", raw_member=failure_member,
             raw_locator=str(index), raw_sha256=failure_sha256)
        for index, identity in enumerate(profile.get("failures", []))
    ]
    exit_code = int(bool(failures))
    source = dict(head=head, tree=tree)
    receipt = dict(status="NATIVE_PROFILE_RESULTS_COLLECTED", error=None, pending=[],
                   source=source, exit=exit_code, tools={}, baseline_exclusions=profile["exclusions"],
                   recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    selections = profile.get("executed_identities", profile["identities"])
    filtered = profile.get("filtered_identities", [])
    if filtered:
        selections = [item for item in selections if item not in filtered]
    skips = profile.get("skips", [])
    todos = [item for item in skips if isinstance(item, dict) and item.get("outcome") == "todo"]
    ordinary_skips = [item for item in skips if item not in todos]
    counts = dict(fail=len(failures), skip=len(ordinary_skips),
                  **{"pass": len(selections) - len(failures) - len(skips)})
    if todos:
        counts["todo"] = len(todos)
    if filtered:
        counts["filtered"] = len(filtered)
    selection = dict(identities=selections, missing=[], unexpected=[])
    if filtered:
        selection["filtered"] = filtered
    argv = ["fixture-test"]
    native_report = profile.get("basis") == "native-report"
    if native_report:
        argv += ["--reporter=junit", "--reporter-outfile=/tmp/native-report.xml"]
    discovered = json.dumps(dict(source=source, command_id="unit", identities=profile["identities"])).encode()
    commands = [dict(id="unit", kind="bun", source=source, exit=exit_code, cleanup_errors=[],
                     ok=not failures and len(selections) > len(skips),
                     test_ok=not failures and len(selections) > len(skips),
                     selection=selection,
                     failure_ids=[item["id"] for item in failures],
                     counts=counts, skips=skips,
                     log="native.json", sha256=hashlib.sha256(raw).hexdigest(),
                     argv=argv, cwd=os.getcwd(), environment={})]
    if native_report and not profile.get("omit_report"):
        commands[0]["report"] = dict(member="native-report.xml", sha256=report_sha256)
    receipt.update(profile.get("receipt_patch", {}))
    commands[0].update(profile.get("command_patch", {}))
    if profile.get("stop_before_lanes"):
        commands = []
    receipt["native_finalization"] = dict(
        commands_sha256=hashlib.sha256(json.dumps(commands).encode()).hexdigest(),
        stability_server_launched="stability_server" in receipt,
        not_launched=["unit"] if profile.get("stop_before_lanes") else [],
    )
    if profile.get("finalization_patch"):
        receipt["native_finalization"].update(profile["finalization_patch"])
    if profile.get("omit_commands"):
        commands = []
    if native_report:
        # No discovery record is manufactured from the execution result: the
        # lane's only basis is its explicit hashed native report.
        observations = dict(expected_commands=["unit"], failures=failures, gaps=[], discovery={},
                            native_reports={"unit": dict(basis="native-report", member="native-report.xml",
                                                          sha256=report_sha256)})
    else:
        observations = dict(expected_commands=["unit"], failures=failures, gaps=[],
                            discovery={"unit": dict(member="discovery.json", sha256=hashlib.sha256(discovered).hexdigest())})
    output = Path(os.environ["FIXTURE_PROFILE"]).parent / f"{head}.zip"
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("native.json", raw + b"corrupt" if profile.get("corrupt_command_log") else raw)
        if native_report:
            if not profile.get("omit_report_member"):
                archive.writestr("native-report.xml",
                                 report_bytes + b"corrupt" if profile.get("corrupt_report") else report_bytes)
        else:
            archive.writestr("discovery.json", discovered)
        for name, value in (("receipt", receipt), ("commands", commands), ("observations", observations)):
            if name not in profile.get("omit_members", []):
                archive.writestr(f"{name}.json", json.dumps(value))
    print(output)
    return profile.get("actual_exit", exit_code)


if __name__ == "__main__":
    sys.exit(main())
