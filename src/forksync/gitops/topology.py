"""Authorized Git topology observation and isolated command execution."""

from __future__ import annotations

import hashlib
import os
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from ..errors import (
    BlockedError,
    InvalidInputError,
    RecoverableError,
    SecurityFailure,
)
from ..ids import content_sha256
from ..state.journal import canonical_json

GIT_TIMEOUT_SECONDS = 120
_UNSUPPORTED_MUTATION_MARKERS = (
    "rebase-merge",
    "rebase-apply",
    "MERGE_HEAD",
    "CHERRY_PICK_HEAD",
    "REVERT_HEAD",
)


class GitCommandError(BlockedError):
    default_code = "GIT_COMMAND_FAILED"
    default_stage = "git"


@dataclass(frozen=True)
class GitRepositoryObservation:
    path: Path
    root: Path
    git_dir: Path
    common_dir: Path
    branch: str | None
    head: str
    tree: str
    object_format: str
    root_commits: tuple[str, ...]
    remote_urls: tuple[str, ...]
    remote_fingerprint: str
    fingerprint_json: str
    fingerprint: str
    clean: bool
    status_entries: tuple[str, ...]
    in_progress: str | None


@dataclass(frozen=True)
class TopologyFacts:
    observation: GitRepositoryObservation
    accepted_upstream: str
    accepted_fork: str
    target_commit: str
    branch: str


def _git_root(path: Path | str) -> Path:
    supplied = Path(path).expanduser()
    try:
        resolved = supplied.resolve(strict=True)
    except OSError as exc:
        raise InvalidInputError(
            f"Git repository path does not exist: {supplied}",
            code="GIT_REPOSITORY_PATH",
            stage="git",
        ) from exc
    if not resolved.is_dir():
        raise InvalidInputError(
            f"Git repository path is not a directory: {resolved}",
            code="GIT_REPOSITORY_PATH",
            stage="git",
        )
    return resolved


def _environment(root: Path) -> dict[str, str]:
    git_dir = root / ".git"
    if not git_dir.is_dir():
        raise BlockedError(
            "only an ordinary checkout with a real .git directory is supported",
            code="GIT_UNSUPPORTED_WORKTREE_LAYOUT",
            stage="git",
            next_action="use the authorized dedicated checkout without linked worktrees",
        )
    controller_root = git_dir / "forksync-controller"
    home = controller_root / "home"
    config = home / ".config"
    hooks = controller_root / "empty-hooks"
    for directory in (home, config, hooks):
        directory.mkdir(parents=True, exist_ok=True)
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(config),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_EDITOR": "true",
        "GIT_SEQUENCE_EDITOR": "true",
        "GIT_MERGE_AUTOEDIT": "no",
        "GIT_PAGER": "cat",
        "LC_ALL": "C",
        "TMPDIR": str(controller_root),
    }


def _config_arguments(root: Path) -> list[str]:
    hooks = root / ".git" / "forksync-controller" / "empty-hooks"
    return [
        "-c",
        f"core.hooksPath={hooks}",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "tag.gpgsign=false",
        "-c",
        "rebase.autoStash=false",
        "-c",
        "submodule.recurse=false",
        "-c",
        "diff.external=",
        "-c",
        "credential.helper=",
        "-c",
        "gc.auto=0",
    ]


def run_git(
    repository: Path | str,
    arguments: Sequence[str],
    *,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run explicit Git argv with an isolated environment and no shell."""

    root = _git_root(repository)
    if not isinstance(arguments, (list, tuple)) or not arguments:
        raise InvalidInputError(
            "Git invocation requires explicit non-empty argv",
            code="GIT_ARGV",
            stage="git",
        )
    if not all(isinstance(argument, str) for argument in arguments):
        raise InvalidInputError(
            "Git argv values must be strings",
            code="GIT_ARGV",
            stage="git",
        )
    environment = _environment(root)
    command = ["git", *_config_arguments(root), *arguments]
    try:
        completed = subprocess.run(
            command,
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RecoverableError(
            f"Git command timed out after {GIT_TIMEOUT_SECONDS}s: {' '.join(arguments)}",
            code="GIT_COMMAND_TIMEOUT",
            stage="git",
            next_action="inspect the repository state before retrying",
        ) from exc
    except OSError as exc:
        raise RecoverableError(
            f"Git command could not be started: {exc}",
            code="GIT_COMMAND_UNAVAILABLE",
            stage="git",
        ) from exc
    if check and completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise GitCommandError(
            "Git command failed: "
            f"{' '.join(arguments)} (exit {completed.returncode})"
            + (f": {detail[-1000:]}" if detail else ""),
            code="GIT_COMMAND_FAILED",
            stage="git",
            next_action="inspect the recorded operation and repository state",
        )
    return completed


def _output(
    repository: Path | str, arguments: Sequence[str], *, check: bool = True
) -> str:
    return run_git(repository, arguments, check=check).stdout.strip()


def resolve_commit(repository: Path | str, revision: str) -> str:
    if not isinstance(revision, str) or not revision.strip():
        raise InvalidInputError(
            "Git revision must be non-empty",
            code="GIT_REVISION",
            stage="git",
        )
    completed = run_git(
        repository,
        ["rev-parse", "--verify", f"{revision}^{{commit}}"],
        check=False,
    )
    if completed.returncode != 0:
        raise BlockedError(
            f"required Git commit is not present: {revision}",
            code="GIT_OBJECT_MISSING",
            stage="git",
            next_action="fetch or authorize the exact target before integration",
        )
    return completed.stdout.strip()


def tree_of(repository: Path | str, revision: str) -> str:
    return _output(repository, ["rev-parse", f"{revision}^{{tree}}"])


def ref_value(repository: Path | str, ref_name: str) -> str | None:
    completed = run_git(
        repository, ["rev-parse", "--verify", "--quiet", ref_name], check=False
    )
    if completed.returncode != 0:
        return None
    return completed.stdout.strip()


def is_ancestor(
    repository: Path | str, ancestor: str, descendant: str
) -> bool:
    completed = run_git(
        repository,
        ["merge-base", "--is-ancestor", ancestor, descendant],
        check=False,
    )
    if completed.returncode not in (0, 1):
        detail = (completed.stderr or completed.stdout).strip()
        raise GitCommandError(
            "ancestry could not be observed"
            + (f": {detail[-500:]}" if detail else ""),
            code="GIT_ANCESTRY_UNAVAILABLE",
            stage="git",
        )
    return completed.returncode == 0


def unsupported_local_config(repository: Path | str) -> tuple[str, ...]:
    """Return local Git configuration that could execute or rewrite content."""

    completed = run_git(
        repository,
        [
            "config",
            "--local",
            "--get-regexp",
            (
                r"^(filter\.|diff\.|credential\.|core\.hookspath$|"
                r"merge\..*\.driver$|submodule\.|rebase\.|"
                r"commit\.gpgsign$|tag\.gpgsign$)"
            ),
        ],
        check=False,
    )
    if completed.returncode != 0:
        return ()
    return tuple(
        sorted(line for line in completed.stdout.splitlines() if line.strip())
    )


def conflicted_paths(repository: Path | str) -> tuple[str, ...]:
    completed = run_git(
        repository, ["diff", "--name-only", "--diff-filter=U", "-z"], check=False
    )
    if completed.returncode != 0:
        return ()
    return tuple(sorted(path for path in completed.stdout.split("\0") if path))


def unmerged_index(repository: Path | str) -> dict[str, list[dict[str, str]]]:
    completed = run_git(repository, ["ls-files", "-u", "-z"], check=False)
    if completed.returncode != 0:
        return {}
    entries: dict[str, list[dict[str, str]]] = {}
    for record in completed.stdout.split("\0"):
        if not record:
            continue
        metadata, separator, path = record.partition("\t")
        parts = metadata.split(" ")
        if not separator or len(parts) != 3:
            continue
        mode, object_id, stage = parts
        entries.setdefault(path, []).append(
            {"mode": mode, "sha": object_id, "stage": stage}
        )
    return {path: sorted(items, key=lambda item: item["stage"]) for path, items in entries.items()}


def observation_of(repository: Path | str) -> GitRepositoryObservation:
    root = _git_root(repository)
    git_dir = Path(_output(root, ["rev-parse", "--absolute-git-dir"])).resolve()
    common_raw = _output(root, ["rev-parse", "--git-common-dir"])
    common_dir = Path(common_raw)
    if not common_dir.is_absolute():
        common_dir = (root / common_dir).resolve()
    branch_result = run_git(root, ["symbolic-ref", "--short", "-q", "HEAD"], check=False)
    branch = branch_result.stdout.strip() if branch_result.returncode == 0 else None
    head = _output(root, ["rev-parse", "HEAD"])
    tree = _output(root, ["rev-parse", "HEAD^{tree}"])
    object_format = _output(root, ["rev-parse", "--show-object-format"])
    root_commits = tuple(
        sorted(
            line
            for line in _output(root, ["rev-list", "--max-parents=0", "HEAD"]).splitlines()
            if line
        )
    )
    remote_result = run_git(
        root, ["config", "--get-regexp", r"^remote\..*\.url$"], check=False
    )
    remote_urls: list[str] = []
    if remote_result.returncode == 0:
        for line in remote_result.stdout.splitlines():
            _, _, value = line.partition(" ")
            if value:
                remote_urls.append(value)
    remote_urls.sort()
    fingerprint_payload: dict[str, Any] = {
        "object_format": object_format,
        "remote_urls": remote_urls,
        "root_commits": list(root_commits),
    }
    fingerprint_json = canonical_json(fingerprint_payload)
    fingerprint = content_sha256(fingerprint_json.encode("utf-8"))
    remote_fingerprint = content_sha256(canonical_json(remote_urls).encode("utf-8"))
    status_output = _output(
        root, ["status", "--porcelain=v2", "--untracked-files=all"]
    )
    status_entries = tuple(
        line for line in status_output.splitlines() if line
    )
    in_progress = next(
        (
            marker
            for marker in _UNSUPPORTED_MUTATION_MARKERS
            if (git_dir / marker).exists()
        ),
        None,
    )
    return GitRepositoryObservation(
        path=root,
        root=root,
        git_dir=git_dir,
        common_dir=common_dir,
        branch=branch,
        head=head,
        tree=tree,
        object_format=object_format,
        root_commits=root_commits,
        remote_urls=tuple(remote_urls),
        remote_fingerprint=remote_fingerprint,
        fingerprint_json=fingerprint_json,
        fingerprint=fingerprint,
        clean=not status_entries,
        status_entries=status_entries,
        in_progress=in_progress,
    )


def preflight_rebase(
    repository: Path | str,
    *,
    authorized_path: Path | str,
    branch: str,
    accepted_upstream: str,
    accepted_fork: str,
    target: str,
    expected_fingerprint: str,
    lease_owned: bool,
) -> TopologyFacts:
    """Verify the ordinary authorized rebase topology before any mutation."""

    observation = observation_of(repository)
    authorized = Path(authorized_path).expanduser().resolve()
    if authorized != observation.root:
        raise SecurityFailure(
            "checkout path is not the authorized repository root",
            code="GIT_UNAUTHORIZED_CHECKOUT",
            stage="git",
            next_action="use the explicitly registered checkout path",
        )
    if not lease_owned:
        raise BlockedError(
            "the controller does not own the repository lease",
            code="HOLD_GIT_LEASE_REQUIRED",
            stage="git",
            next_action="acquire the exclusive repository lease for this run",
        )
    if observation.fingerprint != expected_fingerprint:
        raise SecurityFailure(
            "repository fingerprint differs from the registered identity",
            code="GIT_REPOSITORY_IDENTITY_MISMATCH",
            stage="git",
        )
    if observation.branch != branch:
        raise BlockedError(
            f"integration branch {observation.branch!r} is not authorized {branch!r}",
            code="HOLD_GIT_BRANCH",
            stage="git",
            next_action="check out the authorized integration branch",
        )
    if observation.head != accepted_fork:
        raise BlockedError(
            "HEAD does not equal the accepted fork checkpoint",
            code="HOLD_GIT_HEAD_NOT_FORK",
            stage="git",
            next_action="restore the integration branch to the accepted fork state",
        )
    if not observation.clean:
        raise BlockedError(
            "repository worktree is dirty; integration cannot start",
            code="HOLD_GIT_DIRTY",
            stage="git",
            next_action="preserve or remove unknown work before retrying",
        )
    if observation.in_progress is not None:
        raise BlockedError(
            f"repository already has an in-progress operation: {observation.in_progress}",
            code="HOLD_GIT_OPERATION_IN_PROGRESS",
            stage="git",
            next_action="recover or abort the existing operation before retrying",
        )
    risky_config = unsupported_local_config(observation.root)
    if risky_config:
        raise BlockedError(
            "repository-local Git configuration is not authorized: "
            + ", ".join(risky_config[:10]),
            code="HOLD_GIT_UNSUPPORTED_CONFIG",
            stage="git",
            next_action="remove hooks, filters, diff/merge drivers, credential helpers, or signing overrides",
        )
    for revision, label in (
        (accepted_upstream, "accepted upstream base"),
        (accepted_fork, "accepted fork checkpoint"),
        (target, "requested target"),
    ):
        resolve_commit(observation.root, revision)
    target_commit = resolve_commit(observation.root, target)
    if not is_ancestor(observation.root, accepted_upstream, accepted_fork):
        raise BlockedError(
            "accepted upstream base is not an ancestor of the accepted fork",
            code="HOLD_GIT_ACCEPTED_PAIR",
            stage="git",
            next_action="supply the real accepted upstream/fork pair",
        )
    if not is_ancestor(observation.root, accepted_upstream, target_commit):
        raise BlockedError(
            "target is not a descendant of the accepted upstream base",
            code="HOLD_GIT_TARGET_NOT_DESCENDANT",
            stage="git",
            next_action="pin an ordinary fast-forward upstream endpoint",
        )
    return TopologyFacts(
        observation=observation,
        accepted_upstream=resolve_commit(observation.root, accepted_upstream),
        accepted_fork=resolve_commit(observation.root, accepted_fork),
        target_commit=target_commit,
        branch=branch,
    )


def worktree_manifest(repository: Path | str) -> dict[str, Any]:
    root = _git_root(repository)
    listed = run_git(
        root, ["ls-files", "-z", "--cached", "--others"]
    ).stdout
    entries: list[dict[str, Any]] = []
    for relative in sorted(set(listed.split("\0")) - {""}):
        working_path = root / relative
        if working_path.is_symlink():
            entries.append({
                "path": relative, "present": True, "kind": "symlink",
                "target": os.readlink(working_path),
            })
            continue
        candidate = working_path.resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise SecurityFailure(
                f"worktree path escapes the repository: {relative}",
                code="GIT_WORKTREE_PATH_ESCAPE",
                stage="git",
            ) from exc
        if not candidate.exists():
            entries.append({"path": relative, "present": False})
            continue
        metadata = candidate.stat()
        if not stat.S_ISREG(metadata.st_mode):
            entries.append(
                {
                    "path": relative,
                    "present": True,
                    "kind": "non_regular",
                    "mode": stat.S_IMODE(metadata.st_mode),
                }
            )
            continue
        content = candidate.read_bytes()
        entries.append(
            {
                "path": relative,
                "present": True,
                "kind": "file",
                "mode": stat.S_IMODE(metadata.st_mode),
                "size": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
        )
    return {"entries": entries}
