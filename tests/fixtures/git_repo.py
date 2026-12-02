"""Disposable Git repository fixtures for ForkSync tests.

The helper never operates on the development repository. Every mutation is
confined to an explicitly supplied directory beneath the platform temporary
root, and Git configuration/environment is isolated per fixture.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

DEVELOPMENT_REPO_ROOT = Path(__file__).resolve().parents[2]
SYSTEM_TEMP_ROOT = Path(tempfile.gettempdir()).resolve()


class FixtureError(ValueError):
    """Base error for unsafe or invalid fixture requests."""


class FixtureContainmentError(FixtureError):
    """Raised when a fixture path escapes its disposable root."""


@dataclass(frozen=True)
class GitFixture:
    """Recorded identity of a disposable fixture repository."""

    root: Path
    path: Path
    branch: str
    head: str
    object_format: str

    def as_dict(self) -> dict[str, str]:
        return {
            "root": str(self.root),
            "path": str(self.path),
            "branch": self.branch,
            "head": self.head,
            "object_format": self.object_format,
        }


def _is_relative_to(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def _validate_root(root: Path | str) -> Path:
    supplied = Path(root).expanduser()
    if not supplied.exists() or not supplied.is_dir():
        raise FixtureContainmentError(
            f"fixture root must be an existing directory: {supplied}"
        )
    resolved = supplied.resolve()
    if not _is_relative_to(resolved, SYSTEM_TEMP_ROOT):
        raise FixtureContainmentError(
            f"fixture root is not beneath the system temporary directory: {resolved}"
        )
    if _is_relative_to(resolved, DEVELOPMENT_REPO_ROOT):
        raise FixtureContainmentError(
            f"fixture root overlaps the development repository: {resolved}"
        )
    if os.path.islink(supplied):
        raise FixtureContainmentError(
            f"fixture root must not be a symlink: {supplied}"
        )
    return resolved


def _fixture_environment(root: Path) -> dict[str, str]:
    home = root / ".fixture-home"
    xdg = home / ".config"
    xdg.mkdir(parents=True, exist_ok=True)
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(xdg),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_AUTHOR_NAME": "ForkSync Fixture",
        "GIT_AUTHOR_EMAIL": "fixture@forksync.invalid",
        "GIT_COMMITTER_NAME": "ForkSync Fixture",
        "GIT_COMMITTER_EMAIL": "fixture@forksync.invalid",
        "GIT_CEILING_DIRECTORIES": str(root),
        "LC_ALL": "C",
    }


def _run_git(
    args: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=cwd,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def create_git_repo(
    root: Path | str,
    name: str = "repo",
    *,
    initial_commit: bool = True,
) -> GitFixture:
    """Create a repository beneath ``root`` without touching any other path."""

    resolved_root = _validate_root(root)
    candidate_name = Path(name)
    if candidate_name.name != name or name in {"", ".", ".."}:
        raise FixtureContainmentError(f"invalid fixture repository name: {name!r}")

    candidate = (resolved_root / candidate_name).resolve(strict=False)
    if not _is_relative_to(candidate, resolved_root):
        raise FixtureContainmentError(
            f"fixture repository escapes its root: {candidate}"
        )
    if candidate == resolved_root:
        raise FixtureContainmentError("fixture repository must be a child directory")
    if candidate.exists():
        if (candidate / ".git").exists():
            raise FixtureError(
                f"refusing to reuse an existing repository: {candidate}"
            )
        if any(candidate.iterdir()):
            raise FixtureError(
                f"refusing to reuse a non-empty fixture directory: {candidate}"
            )
    if _is_relative_to(candidate, DEVELOPMENT_REPO_ROOT):
        raise FixtureContainmentError(
            f"fixture repository overlaps the development repository: {candidate}"
        )

    env = _fixture_environment(resolved_root)
    candidate.mkdir(parents=True, exist_ok=True)

    _run_git(["init", "--initial-branch=main"], cwd=candidate, env=env)
    _run_git(["config", "user.name", "ForkSync Fixture"], cwd=candidate, env=env)
    _run_git(
        ["config", "user.email", "fixture@forksync.invalid"],
        cwd=candidate,
        env=env,
    )

    if initial_commit:
        (candidate / "README.md").write_text(
            "# ForkSync disposable fixture\n", encoding="utf-8"
        )
        _run_git(["add", "README.md"], cwd=candidate, env=env)
        _run_git(
            ["commit", "-m", "fixture initial commit"],
            cwd=candidate,
            env=env,
        )

    branch = _run_git(["symbolic-ref", "--short", "HEAD"], cwd=candidate, env=env)
    head = _run_git(["rev-parse", "HEAD"], cwd=candidate, env=env)
    object_format = _run_git(
        ["rev-parse", "--show-object-format"], cwd=candidate, env=env
    )
    return GitFixture(
        root=resolved_root,
        path=candidate,
        branch=branch,
        head=head,
        object_format=object_format,
    )
