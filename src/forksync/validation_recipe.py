"""Resolve the operator's project validation recipe for both maintenance roles.

This is a v0.2 preparation primitive, not a second test runner or the old v0.1
orchestration. The project owns its self-contained Python recipe. The controller
selects an exact baseline or shaped candidate commit and protects the resulting bytes and invocation
using its existing authority/reconciliation mechanisms.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
from typing import Mapping, Any

DEFAULT_RECIPE = "script/n.py"


def _git(repository: Path, *args: str) -> bytes:
    return subprocess.check_output(
        ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", "-C", str(repository), *args],
        stderr=subprocess.PIPE,
    )


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def prepare_validation(
    repository: Path,
    accepted_commit: str,
    input_dir: Path,
    validation: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Freeze one approved recipe and return native argv + shell presentation.

    `validation` is the operator's existing project validation configuration.
    Its optional `recipe` is a repository-relative Python file. Optional
    `environment` contains nonsecret recipe settings (e.g. explicit tool or
    cache paths), not runtime credentials. Read only the selected commit, never working bytes.
    Both callers use the returned argv from the checkout they intend to test.
    `input_dir` is the existing controller-owned batch input directory.
    """
    prepared, data = resolve_validation(repository, accepted_commit, input_dir, validation)
    destination = Path(prepared["argv"][-1])
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.is_symlink():
        raise ValueError("prepared recipe may not be a symlink")
    if destination.exists():
        if not destination.is_file() or destination.read_bytes() != data:
            raise ValueError("prepared recipe differs from the frozen authority; use a new input directory")
    else:
        with destination.open("xb") as file:
            file.write(data)
    return prepared


def validate_environment(settings: Any) -> dict[str, str]:
    """Validate nonsecret public recipe settings without changing interpreter authority."""
    if not isinstance(settings, Mapping):
        raise ValueError("validation.environment must be an object of nonsecret string settings")
    for key, value in settings.items():
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z_][A-Z0-9_]*", key) or not isinstance(value, str) or "\x00" in value:
            raise ValueError("invalid validation.environment setting")
        # Settings belong to the recipe, not the Python/Git loader or inherited user credentials.
        if key in {"PATH", "HOME", "TMPDIR", "ENV", "BASH_ENV"} or key.startswith(("PYTHON", "DYLD_", "LD_", "GIT_")):
            raise ValueError(f"validation.environment may not replace interpreter authority: {key}")
    return dict(settings)


def resolve_validation(repository: Path, accepted_commit: str, input_dir: Path,
                       validation: Mapping[str, Any] | None = None) -> tuple[dict[str, Any], bytes]:
    """Derive exact invocation and source without creating or repairing protected files."""
    validation = {} if validation is None else validation
    if not isinstance(validation, Mapping):
        raise ValueError("validation configuration must be an object")
    recipe = validation.get("recipe", DEFAULT_RECIPE)
    if not isinstance(recipe, str) or not recipe or "\x00" in recipe:
        raise ValueError("validation.recipe must name a repository-relative Python file")
    relative = PurePosixPath(recipe)
    if relative.is_absolute() or ".." in relative.parts or relative.suffix != ".py" or str(relative) != recipe:
        raise ValueError("validation.recipe must name a repository-relative Python file")
    settings = validate_environment(validation.get("environment", {}))
    repository = Path(repository).resolve(strict=True)
    # Resolve an exact commit, not an untrusted command-line option or moving ref.
    if not isinstance(accepted_commit, str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", accepted_commit):
        raise ValueError("accepted_commit must be an exact Git object ID")
    commit = _git(repository, "rev-parse", "--verify", accepted_commit + "^{commit}").decode().strip()
    row = _git(repository, "ls-tree", commit, "--", recipe).decode().rstrip("\n")
    if not row:
        raise FileNotFoundError(f"Approved validation recipe missing at {commit}: {recipe}")
    fields, name = row.split("\t", 1)
    mode, kind, oid = fields.split()
    if name != recipe or kind != "blob" or mode not in {"100644", "100755"}:
        raise ValueError("Approved validation recipe must be a regular tracked file")
    data = _git(repository, "cat-file", "blob", oid)
    compile(data, recipe, "exec")
    input_dir = Path(input_dir).resolve()
    destination = input_dir / "n.py"
    # One native command, shared by Python and the agent. No suite namespace.
    # env is only needed for explicitly configured public settings (POSIX runtime).
    argv = [sys.executable, str(destination)]
    if settings:
        argv = ["/usr/bin/env", *(f"{key}={value}" for key, value in sorted(settings.items())), *argv]
    return {
        "baseline": commit,
        "recipe": recipe,
        "blob": oid,
        "sha256": _sha256(data),
        "argv": argv,
        "command": shlex.join(argv),
    }, data


def verify_validation(prepared: Mapping[str, Any]) -> None:
    """The caller must also retain and verify the original prepared metadata."""
    path = Path(prepared["argv"][-1])
    if path.is_symlink() or not path.is_file() or _sha256(path.read_bytes()) != prepared["sha256"]:
        raise ValueError("frozen validation recipe changed")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    parser.add_argument("accepted_commit")
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("--config", type=Path, help="existing operator project JSON; reads its validation block")
    args = parser.parse_args()
    config = json.loads(args.config.read_text()) if args.config else {}
    prepared = prepare_validation(args.repository, args.accepted_commit, args.input_dir, config.get("validation"))
    print(json.dumps(prepared, indent=2))


if __name__ == "__main__":
    main()
