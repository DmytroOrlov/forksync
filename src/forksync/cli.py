from __future__ import annotations

import argparse
import json
import os
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from .config import load_global_config
from .errors import (
    STATUS_BY_EXIT_CODE,
    ExitCode,
    ForkSyncError,
)
from .state.db import Database

DEFAULT_STATE_PATH = Path("~/.local/state/forksync/state.db")
STATE_ENV_VAR = "FORKSYNC_STATE"


def _diagnostic(
    code: str,
    stage: str,
    message: str,
    *,
    next_action: str | None = None,
    obligation: str | None = None,
) -> dict:
    payload = {"code": code, "stage": stage, "message": message}
    if next_action is not None:
        payload["next_action"] = next_action
    if obligation is not None:
        payload["obligation"] = obligation
    return payload


def _error_diagnostic(error: ForkSyncError) -> dict:
    return error.diagnostic.to_dict()


def _outcome(codes: list[int]) -> tuple[str, int]:
    if int(ExitCode.SECURITY) in codes:
        exit_code = int(ExitCode.SECURITY)
    elif int(ExitCode.FATAL) in codes:
        exit_code = int(ExitCode.FATAL)
    elif int(ExitCode.INVALID) in codes:
        exit_code = int(ExitCode.INVALID)
    elif int(ExitCode.RECOVERABLE) in codes:
        exit_code = int(ExitCode.RECOVERABLE)
    elif int(ExitCode.INTERRUPTED) in codes:
        exit_code = int(ExitCode.INTERRUPTED)
    else:
        exit_code = int(ExitCode.BLOCKED)
    return STATUS_BY_EXIT_CODE[exit_code], exit_code


def _state_path(state_path: str | Path | None) -> Path:
    if state_path is not None:
        return Path(state_path).expanduser()
    configured = os.environ.get(STATE_ENV_VAR)
    return Path(configured).expanduser() if configured else DEFAULT_STATE_PATH.expanduser()


def doctor_result(
    *,
    state_path: str | Path | None = None,
    config_path: str | Path | None = None,
) -> dict:
    diagnostics: list[dict] = []
    codes: list[int] = []
    data: dict = {"scope": "foundation"}

    state = _state_path(state_path)
    data["state_path"] = str(state)
    data["config_path"] = str(
        Path(config_path).expanduser()
        if config_path is not None
        else Path(os.environ.get("FORKSYNC_CONFIG", "~/.config/forksync/config.toml")).expanduser()
    )

    try:
        config = load_global_config(config_path, missing_ok=True)
    except ForkSyncError as error:
        diagnostics.append(_error_diagnostic(error))
        codes.append(int(error.exit_code))
        data["config"] = {"status": "invalid", "path": data["config_path"]}
    else:
        if config is None:
            diagnostics.append(
                _diagnostic(
                    "HOLD_CONFIG_MISSING",
                    "configuration",
                    "Global operator configuration is not present.",
                    next_action="Provide the operator-owned global configuration.",
                )
            )
            codes.append(int(ExitCode.BLOCKED))
            data["config"] = {"status": "missing", "path": data["config_path"]}
        else:
            data["config"] = {
                "status": "ok",
                "path": str(config.source_path),
                "content_hash": config.content_hash,
                "profiles": sorted(config.profiles),
                "limits": asdict(config.limits),
                "security": asdict(config.security),
                "calibration": asdict(config.calibration),
            }

    if not state.exists():
        diagnostics.append(
            _diagnostic(
                "HOLD_STATE_NOT_INITIALIZED",
                "state",
                "Controller state database has not been initialized.",
                next_action=(
                    "Initialize the state database through the controller "
                    "initialization owner."
                ),
            )
        )
        codes.append(int(ExitCode.BLOCKED))
        data["state"] = {"status": "missing", "path": str(state)}
    else:
        try:
            observation = Database(state).observe()
        except ForkSyncError as error:
            diagnostics.append(_error_diagnostic(error))
            codes.append(int(error.exit_code))
            data["state"] = {
                "status": "incompatible",
                "path": str(state),
                "code": error.code,
            }
        except Exception as error:  # Doctor must not emit a traceback on stdout.
            diagnostics.append(
                _diagnostic(
                    "STATE_OBSERVATION_FAILED",
                    "state",
                    f"State database could not be observed: {error}",
                    next_action="Inspect state storage without mutating it.",
                )
            )
            codes.append(int(ExitCode.FATAL))
            data["state"] = {"status": "unreadable", "path": str(state)}
        else:
            data["state"] = observation

    diagnostics.append(
        _diagnostic(
            "HOLD_RUNTIME_NOT_IMPLEMENTED",
            "runtime",
            "Protected runtime readiness has not been established.",
            obligation="SC-007",
            next_action="Complete and validate the runtime adapter.",
        )
    )
    codes.append(int(ExitCode.BLOCKED))

    status, exit_code = _outcome(codes)
    return {
        "schema_version": "1.0",
        "command": "doctor",
        "status": status,
        "project_id": None,
        "run_id": None,
        "exit_code": exit_code,
        "data": data,
        "diagnostics": diagnostics,
        "evidence_refs": [],
        "unproven": [
            "Protected runtime readiness",
            "Autonomous maintenance",
            "SC-019 historical replay",
            "Operational rebase",
            "Complete project onboarding",
        ],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="forksync")
    commands = parser.add_subparsers(dest="command", required=True)

    doctor = commands.add_parser(
        "doctor",
        help="Inspect controller readiness without mutation",
    )
    doctor.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
    )
    doctor.add_argument(
        "--state",
        dest="state_path",
        metavar="PATH",
        help="state database path (default: FORKSYNC_STATE or user state directory)",
    )
    doctor.add_argument(
        "--config",
        dest="config_path",
        metavar="PATH",
        help="global configuration path (default: FORKSYNC_CONFIG or user config directory)",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "doctor":
        result = doctor_result(
            state_path=args.state_path,
            config_path=args.config_path,
        )
        if args.json_output:
            print(json.dumps(result, sort_keys=True))
        else:
            print(f"ForkSync: {result['status']}")
            for diagnostic in result["diagnostics"]:
                print(f"[{diagnostic['code']}] {diagnostic['message']}")
                if diagnostic.get("next_action"):
                    print(f"  Next: {diagnostic['next_action']}")
        return result["exit_code"]

    raise AssertionError("Unhandled command")
