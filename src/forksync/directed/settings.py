"""Confirmed local settings, independent of directed run history.

Operator-selected settings are the existing runtime/role/configuration,
validation-environment and limit values.  Scope, policy, references, sessions,
receipts and acceptance are deliberately not part of this record.
"""

from copy import deepcopy
import os
from pathlib import Path
from types import SimpleNamespace

from ..outcomes import ForksyncError
from ..runtime.native import identify_executable, verify_executable
from ..validation_recipe import validate_environment
from .config import _load
from .state import DirectedStore, canonical, digest, hold, identity, protected_bytes, unique_json


def _invalid(message, *, code="DIRECTED_SETTINGS_INVALID", next_action="select a valid trusted settings source"):
    hold(code, message, next_action)


def _core(data):
    return {
        "runtime": deepcopy(data["runtime"]),
        "validation": {
            "environment": dict(data["validation"]["environment"]),
            "timeout_seconds": data["validation"]["timeout_seconds"],
        },
        "limits": deepcopy(data["limits"]),
    }


def settings_core_from_config(config):
    """Only reusable settings from an already frozen directed config."""
    return _core(config)


def _extract_document(document):
    if not isinstance(document, dict):
        _invalid("settings source must be a JSON object")
    if "settings" in document and "runtime" not in document:
        document = document["settings"]
        if not isinstance(document, dict):
            _invalid("settings source has a malformed settings record")
    if "runtime" not in document:
        _invalid("settings source has no runtime settings")
    validation = document.get("validation", {})
    if not isinstance(validation, dict):
        _invalid("settings source validation block must be an object")
    return {
        "runtime": deepcopy(document["runtime"]),
        "validation": {
            "environment": deepcopy(validation.get("environment", {})),
            "timeout_seconds": validation.get("timeout_seconds", 7200),
        },
        "limits": deepcopy(document.get("limits", {})),
    }


def _synthetic_config(repository, extracted):
    zero = repository.layout.zero_object_id
    policy = {
        "allow_inherited_preexisting": False,
        "reference_receipts": [],
        "qualification": {
            "accepted_upstream": zero, "accepted_fork": zero, "endpoint": zero,
            "reference_receipt_ids": [], "approved_scope": "settings validation",
        },
    }
    return {
        "schema_version": 1,
        "project_id": "settings",
        "checkout": str(repository.checkout),
        "accepted_upstream": zero, "accepted_fork": zero,
        "endpoint": zero, "ultimate_target": zero,
        "destination_branch": "forksync/maintenance",
        "knowledge": {"contract": "docs/fork/contract.md", "keepers": "docs/fork/keepers.md",
                      "seams": "docs/fork/seams.md"},
        "validation": {
            "authority": "docs/fork/validation.md", "recipe": "script/n.py",
            "environment": extracted["validation"]["environment"],
            "timeout_seconds": extracted["validation"]["timeout_seconds"],
            "policy": policy,
        },
        "runtime": extracted["runtime"],
        "limits": extracted["limits"],
        "skip_implement": False,
    }


def _build_record(source_document, repository, *, source, expected_files=None,
                  error_code="DIRECTED_SETTINGS_INVALID", next_action="select a valid trusted settings source"):
    """Validate and retain only the reusable fields of one settings document."""
    try:
        extracted = _extract_document(unique_json(canonical(source_document)))
        validate_environment(extracted["validation"]["environment"])
        normalized = _load(_synthetic_config(repository, extracted), repository, None, None)
        runtime = normalized["runtime"]
        for role, expected_agent in (("implement", "build"), ("accept", "plan")):
            if runtime[role]["agent"] != expected_agent:
                raise ValueError(f"{role} role binding must use the native {expected_agent} agent")
        spec = runtime["executable"]
        verify_executable(spec["path"], expected_sha256=spec["sha256"], expected_version=spec["version"],
                          maintained_roots=(repository.checkout,))
        files = {}
        for name in runtime["config_files"]:
            path = Path(runtime["config_dir"]) / name
            files[name] = digest(protected_bytes(path))
    except ForksyncError as exc:
        _invalid(exc.message, code=error_code, next_action=next_action)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        _invalid(str(exc), code=error_code, next_action=next_action)
    if expected_files is not None:
        if not isinstance(expected_files, dict) or set(files) != set(expected_files):
            _invalid("configuration file set changed since the settings were approved",
                     code=error_code, next_action=next_action)
        changed = sorted(name for name, checksum in files.items() if expected_files.get(name) != checksum)
        if changed:
            _invalid("configuration file changed since the settings were approved: " + ", ".join(changed),
                     code=error_code, next_action=next_action)
    record = {"schema_version": 1, "settings": _core(normalized), "config_files": files, "source": source}
    return record


def _retained_record(record, repository):
    if (not isinstance(record, dict) or record.get("schema_version") != 1
            or not isinstance(record.get("settings"), dict) or not isinstance(record.get("config_files"), dict)):
        _invalid("retained local settings are malformed", code="DIRECTED_SETTINGS_DRIFT",
                 next_action="use an explicit directed configuration or restore the retained settings")
    return _build_record(record["settings"], repository,
                         source=record.get("source") or {"kind": "local"},
                         expected_files=record["config_files"],
                         error_code="DIRECTED_SETTINGS_DRIFT",
                         next_action="restore the approved local settings or use an explicit directed configuration")


def local_settings(store, repository):
    """Return validated retained settings, or None when this repository has none."""
    record = store.local_get("settings")
    if record is None:
        return None
    validated = _retained_record(record, repository)
    validated["reused"] = True
    validated["retention"] = "local"
    return validated


def propose_opencode(repository, executable, model, *, expected_sha256=None):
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
        _invalid("invalid OpenCode model", next_action="use provider/model#variant")
    role = {"provider_id": provider, "model_id": name, "variant": variant}
    try:
        selected = identify_executable(executable, maintained_roots=(repository.checkout,),
                                       expected_sha256=expected_sha256)
    except ForksyncError as exc:
        _invalid(exc.message, next_action="select a trusted independent OpenCode executable outside the checkout")
    runtime = {
        "executable": {"path": str(selected.realpath), "sha256": selected.sha256, "version": selected.version},
        "profile": profile,
        # The owned instance gets a private config directory. Import no ambient files.
        "config_dir": str(selected.realpath.parent), "config_files": [],
        "implement": dict(role, agent="build"), "accept": dict(role, agent="plan"),
        "limits": {"quiescence_seconds": 120},
    }
    record = _build_record({"runtime": runtime}, repository, source={"kind": "opencode"},
                           next_action="check the existing OpenCode profile paths and independent executable")
    record["retention"] = "proposed"
    return record


def _from_checkout(path, repository):
    checkout = path.resolve(strict=True)
    git_dir = checkout / ".git"
    if git_dir.is_symlink() or not git_dir.is_dir():
        _invalid(f"settings source is not an ordinary checkout: {checkout}")
    state_root = git_dir / "forksync-directed"
    if state_root.is_symlink():
        _invalid("prior checkout directed state is a symlink")
    database = state_root / "state.db"
    if not database.is_file():
        _invalid(f"prior checkout has no retained directed settings: {checkout}")
    layout = SimpleNamespace(common_dir=git_dir, checkout=checkout)
    try:
        with DirectedStore(layout) as store:
            record = store.local_get("settings")
            if record is not None:
                validated = _retained_record(record, repository)
                validated["source"] = {"kind": "checkout", "path": str(checkout)}
                validated["retention"] = "selected"
                return validated
            batch = store.batch()
            if batch is None:
                _invalid(f"prior checkout has no retained directed settings: {checkout}")
            authority, details = batch["authority"], batch["details"]
            config = deepcopy(authority["config"])
            for amendment in details.get("amendments", []):
                role = amendment.get("role")
                if role in ("implement", "accept") and isinstance(amendment.get("new"), dict):
                    config["runtime"][role] = deepcopy(amendment["new"])
            extracted = {
                "runtime": config["runtime"],
                "validation": {
                    "environment": config.get("validation", {}).get("environment", {}),
                    "timeout_seconds": config.get("validation", {}).get("timeout_seconds", 7200),
                },
                "limits": config.get("limits", {}),
            }
            runtime_files = authority.get("runtime_files")
            expected = None
            if isinstance(runtime_files, dict) and runtime_files:
                expected = {name: ref["sha256"] for name, ref in runtime_files.items()
                            if isinstance(ref, dict) and isinstance(ref.get("sha256"), str)}
            record = _build_record(extracted, repository,
                                   source={"kind": "checkout", "path": str(checkout)},
                                   expected_files=expected,
                                   error_code="DIRECTED_SETTINGS_DRIFT",
                                   next_action="use an explicit directed configuration or refresh the settings source")
            record["retention"] = "selected"
            return record
    except ForksyncError:
        raise
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        _invalid(str(exc))


def load_source(path, repository):
    """Load reusable settings from an explicit directed config file or prior checkout."""
    try:
        candidate = Path(path).expanduser()
        if not candidate.is_absolute():
            candidate = Path.cwd() / candidate
        resolved = candidate.resolve(strict=True)
    except OSError:
        _invalid(f"settings source is unavailable: {path}")
    if resolved.is_dir():
        return _from_checkout(resolved, repository)
    if not resolved.is_file():
        _invalid(f"settings source is not a regular file or checkout directory: {resolved}")
    try:
        document = unique_json(protected_bytes(resolved))
    except (OSError, ValueError) as exc:
        _invalid(f"settings source is unreadable: {exc}")
    record = _build_record(document, repository,
                           source={"kind": "config", "path": str(resolved)})
    record["retention"] = "selected"
    return record


def remember_settings(store, record):
    """Persist confirmed settings locally; the selected source may then go away."""
    stored = {
        "schema_version": 1,
        "settings": record["settings"],
        "config_files": record["config_files"],
        "source": record.get("source") or {"kind": "local"},
    }
    existing = store.local_get("settings")
    if existing is None or canonical(existing) != canonical(stored):
        store.local_set("settings", stored)
    return stored


def same_settings(left, right):
    return (canonical(left["settings"]) == canonical(right["settings"])
            and canonical(left["config_files"]) == canonical(right["config_files"]))


def settings_identity(record):
    return identity({"settings": record["settings"], "config_files": record["config_files"]})
