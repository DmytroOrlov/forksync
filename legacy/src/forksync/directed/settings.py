"""Confirmed local settings, independent of directed run history.

Operator-selected settings are the existing runtime/role/configuration,
validation-environment and limit values.  Scope, policy, references, sessions,
receipts and acceptance are deliberately not part of this record.
"""

from copy import deepcopy
import os
from pathlib import Path

from ..outcomes import ForksyncError
from ..runtime.native import identify_executable, verify_executable
from ..validation_recipe import validate_environment
from .config import normalize_limits, normalize_runtime, positive
from .state import digest, hold, protected_bytes


def settings_core_from_config(data):
    return {
        "runtime": deepcopy(data["runtime"]),
        "validation": {
            "environment": dict(data["validation"]["environment"]),
            "timeout_seconds": data["validation"]["timeout_seconds"],
        },
        "limits": deepcopy(data["limits"]),
    }


def _validate(settings, repository, *, expected_files=None):
    """Check local approval pins before reuse. Historical source metadata is inert."""
    try:
        validation = settings["validation"]
        validate_environment(validation["environment"])
        positive(validation["timeout_seconds"])
        normalize_limits(settings)
        runtime = settings["runtime"]
        normalize_runtime(runtime, repository.checkout)
        for role, expected_agent in (("implement", "build"), ("accept", "plan")):
            if runtime[role]["agent"] != expected_agent:
                raise ValueError(f"{role} role binding must use the native {expected_agent} agent")
        files = {}
        for name in runtime["config_files"]:
            path = Path(runtime["config_dir"]) / name
            files[name] = digest(protected_bytes(path))
        if expected_files is not None:
            spec = runtime["executable"]
            verify_executable(spec["path"], expected_sha256=spec["sha256"], expected_version=spec["version"],
                              maintained_roots=(repository.checkout,))
            if files.keys() != expected_files.keys():
                raise ValueError("configuration file set changed since the settings were approved")
            for name, checksum in files.items():
                if expected_files[name] != checksum:
                    raise ValueError(f"configuration file changed since the settings were approved: {name}")
        return files
    except (ForksyncError, OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        message = exc.message if isinstance(exc, ForksyncError) else str(exc)
        if expected_files is not None:
            hold("DIRECTED_SETTINGS_DRIFT", message,
                 "restore the approved local settings or use an explicit directed configuration")
        hold("DIRECTED_SETTINGS_INVALID", message,
             "check the existing OpenCode profile paths and independent executable")


def local_settings(store, repository):
    record = store.local_get("settings")
    if record is None:
        return None
    if (not isinstance(record, dict) or record.get("schema_version") != 1
            or not isinstance(record.get("settings"), dict) or not isinstance(record.get("config_files"), dict)):
        hold("DIRECTED_SETTINGS_DRIFT", "retained local settings are malformed",
             "use an explicit directed configuration or restore the retained settings")
    _validate(record["settings"], repository, expected_files=record["config_files"])
    return record


def propose_opencode(repository, executable, model):
    """Build an unapproved first-use proposal from an independent OpenCode installation."""
    home = Path.home()
    data = Path(os.environ.get("XDG_DATA_HOME") or home / ".local/share")
    profile = {
        "home": str(home),
        "xdg_data_home": str(data),
        "xdg_cache_home": os.environ.get("XDG_CACHE_HOME") or str(home / ".cache"),
        "xdg_state_home": os.environ.get("XDG_STATE_HOME") or str(home / ".local/state"),
        "database": os.environ.get("OPENCODE_DB") or str(data / "opencode/opencode.db"),
    }
    provider, slash, binding = model.partition("/")
    name, marker, variant = binding.partition("#")
    if not slash or not marker or not all((provider, name, variant)) or "#" in variant:
        hold("DIRECTED_SETTINGS_INVALID", "invalid OpenCode model", "use provider/model#variant")
    role = {"provider_id": provider, "model_id": name, "variant": variant}
    try:
        selected = identify_executable(executable, maintained_roots=(repository.checkout,))
    except ForksyncError as exc:
        hold("DIRECTED_SETTINGS_INVALID", exc.message, "select a trusted independent OpenCode executable outside the checkout")
    runtime = {
        "executable": {"path": str(selected.realpath), "sha256": selected.sha256, "version": selected.version},
        "profile": profile,
        # The owned instance gets a private config directory. Import no ambient files.
        "config_dir": str(selected.realpath.parent), "config_files": [],
        "implement": dict(role, agent="build"), "accept": dict(role, agent="plan"),
        "limits": {"quiescence_seconds": 120},
    }
    settings = {"runtime": runtime, "validation": {"environment": {}, "timeout_seconds": 7200}, "limits": {}}
    files = _validate(settings, repository)
    return {"schema_version": 1, "settings": settings, "config_files": files}
