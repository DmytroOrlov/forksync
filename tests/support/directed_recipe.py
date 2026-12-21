"""Synthetic project-native validation recipe, copied into disposable Git fixtures.

Emits the maintained project's original native receipt shape only:
``receipt.json`` + ``commands.json`` + a Bun-style native log. No special
declaration structure: the controller checks only operational completion
and cleanup from these records.
"""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile


def main():
    profile = json.loads(Path(os.environ["FIXTURE_PROFILE"]).read_text())
    if profile.get("announce"):
        import time
        print("private diagnostic sentinel\n[fixture-unit] starting", file=sys.stderr, flush=True)
        time.sleep(0.5)
    if profile.get("slow_lane"):
        import time

        marker = Path(profile["slow_lane"])
        lane = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
        try:
            print("[fixture-slow] starting", file=sys.stderr, flush=True)
            marker.write_text(str(lane.pid))
            lane.wait()
        except KeyboardInterrupt:
            lane.terminate()
            code = lane.wait(timeout=3)
            marker.with_suffix(".exit").write_text(json.dumps([code, time.monotonic()]))
            if not profile.get("archive_on_stop"):
                return 130
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], text=True).strip()
    source = dict(head=head, tree=tree)
    identities = profile["identities"]
    failures = profile.get("failures", [])
    skips = profile.get("skips", [])
    todos = [item["test_identity"] for item in skips
             if isinstance(item, dict) and item.get("outcome") == "todo"]
    ordinary_skips = [item for item in skips if item not in
                      [{"test_identity": ident, "outcome": "todo"} for ident in todos]]
    omitted = profile.get("omit_identity_lines", [])
    lines = []
    files = []
    for ident in identities:
        if ident["file"] not in files:
            files.append(ident["file"])
    for name in files:
        lines.append(f"{name}:")
        for ident in [item for item in identities if item["file"] == name]:
            if ident in omitted:
                continue
            if ident in failures:
                if not profile.get("hide_failure_lines"):
                    lines.append(f"(fail) {ident['name']} [0.01ms]")
            elif ident in ordinary_skips:
                lines.append(f"(skip) {ident['name']} [0.01ms]")
            elif ident in todos:
                lines.append(f"(todo) {ident['name']} [0.01ms]")
            elif not profile.get("suppress_pass_lines"):
                lines.append(f"(pass) {ident['name']} [0.01ms]")
    counts = {"pass": len(identities) - len(failures) - len(skips), "fail": len(failures),
              "skip": len(ordinary_skips)}
    if todos:
        counts["todo"] = len(todos)
    lines += [f" {counts['pass']} pass", f" {counts['fail']} fail", f" {counts['skip']} skip"]
    if todos:
        lines.append(f" {len(todos)} todo")
    lines.append(f"Ran {len(identities)} tests across {len(files)} files.")
    log_bytes = ("\n".join(lines) + "\n").encode()
    exit_code = int(bool(failures) or bool(profile.get("stop_before_lanes")))
    command = dict(id="unit", kind="bun", argv=["bun", "run", "test"], cwd=os.getcwd(),
                   environment={}, source=source, exit=exit_code, cleanup_errors=[],
                   ok=not failures and counts["pass"] > 0 and not profile.get("stop_before_lanes"),
                   test_ok=not failures and counts["pass"] > 0 and not profile.get("stop_before_lanes"),
                   counts=counts, log="logs/unit.log", sha256=hashlib.sha256(log_bytes).hexdigest())
    commands = [] if profile.get("stop_before_lanes") or profile.get("omit_commands") else [command]
    if profile.get("command_patch") and commands:
        commands[0].update(profile["command_patch"])
    if profile.get("setup_commands"):
        commands = [dict(command, id=label, kind="setup", argv=argv, log=f"logs/{label}.log")
                    for label, argv in profile["setup_commands"]]
    receipt = dict(status="NATIVE_PROFILE_RESULTS_COLLECTED", pending=["unit"] if profile.get("stop_before_lanes") else [],
                   source=source, exit=exit_code, tools={}, exclusions=[],
                   baseline_exclusions=[], invalidated_exclusions=[],
                   all_selected_commands_green=not failures and not profile.get("stop_before_lanes"),
                   recipe_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    receipt.update(profile.get("receipt_patch", {}))
    output = Path(os.environ["FIXTURE_PROFILE"]).parent / f"{head}.zip"
    with zipfile.ZipFile(output, "w") as archive:
        if not profile.get("omit_log_member"):
            logs = [record["log"] for record in commands] if profile.get("setup_commands") else ["logs/unit.log"]
            for log in logs:
                archive.writestr(log, log_bytes + b"corrupt" if profile.get("corrupt_command_log") else log_bytes)
        for name, value in (("receipt", receipt), ("commands", commands)):
            if name not in profile.get("omit_members", []):
                archive.writestr(f"{name}.json", json.dumps(value))
    if profile.get("trace"):
        print(profile["trace"], file=sys.stderr)
    print(output)
    return profile.get("actual_exit", exit_code)


if __name__ == "__main__":
    sys.exit(main())
