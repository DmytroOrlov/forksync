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
    failures = [
        dict(id=f"failure-{index}", command_id="unit", test_identity=identity,
             outcome="failed", detail="fixture assertion", raw_member="native.json",
             raw_locator=str(index), raw_sha256=hashlib.sha256(raw).hexdigest())
        for index, identity in enumerate(profile.get("failures", []))
    ]
    exit_code = int(bool(failures))
    source = dict(head=head, tree=tree)
    receipt = dict(status="NATIVE_PROFILE_RESULTS_COLLECTED", error=None, pending=[],
                   source=source, exit=exit_code, tools={}, baseline_exclusions=profile["exclusions"],
                   recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    selections = profile.get("executed_identities", profile["identities"])
    skips = profile.get("skips", [])
    discovered = json.dumps(dict(source=source, command_id="unit", identities=profile["identities"])).encode()
    commands = [dict(id="unit", kind="bun", source=source, exit=exit_code, cleanup_errors=[],
                     ok=not failures and len(selections) > len(skips),
                     test_ok=not failures and len(selections) > len(skips),
                     selection=dict(identities=selections, missing=[], unexpected=[]),
                     failure_ids=[item["id"] for item in failures],
                     counts=dict(fail=len(failures), skip=len(skips), **{"pass": len(selections) - len(failures) - len(skips)}), skips=skips,
                     log="native.json", sha256=hashlib.sha256(raw).hexdigest(),
                     argv=["fixture-test"], cwd=os.getcwd(), environment={})]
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
    observations = dict(expected_commands=["unit"], failures=failures, gaps=[],
                        discovery={"unit": dict(member="discovery.json", sha256=hashlib.sha256(discovered).hexdigest())})
    output = Path(os.environ["FIXTURE_PROFILE"]).parent / f"{head}.zip"
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("native.json", raw + b"corrupt" if profile.get("corrupt_command_log") else raw)
        archive.writestr("discovery.json", discovered)
        for name, value in (("receipt", receipt), ("commands", commands), ("observations", observations)):
            if name not in profile.get("omit_members", []):
                archive.writestr(f"{name}.json", json.dumps(value))
    print(output)
    return profile.get("actual_exit", exit_code)


if __name__ == "__main__":
    sys.exit(main())
