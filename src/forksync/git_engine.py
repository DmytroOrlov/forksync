"""Controller-owned Git observation, net-delta drafts, and exact ref effects.

The engine is deliberately narrower than a general Git command surface.  It
returns domain facts needed by the controller: repository identity, exact ref
and commit identities, byte-preserving path evidence, net-delta draft evidence,
and the small set of mutations the maintenance flow performs.

All commands use explicit argv and a byte-preserving subprocess boundary.  The
ambient Git environment is not inherited.
"""

from __future__ import annotations

import base64
import hashlib
import os
import re
import shutil
import stat
import subprocess
import tempfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any, Sequence

from .outcomes import Hold, SecurityViolation

GIT_TIMEOUT_SECONDS = 120
MAX_GIT_STDOUT_BYTES = 64 * 1024 * 1024
MAX_TREE_ENTRIES = 200_000
MAX_BLOB_BYTES = 4 * 1024 * 1024
MAX_CONTENT_IDENTITY_BYTES = 64 * 1024 * 1024
CONTROLLER_DIRECTORY = "forksync-controller"
RETENTION_NAMESPACE = "refs/forksync/retained"

_HEX_OBJECT_ID = re.compile(r"^[0-9a-f]{40}$|^[0-9a-f]{64}$")
_SUPPORTED_OBJECT_FORMATS = {"sha1": 40, "sha256": 64}
_SUPPORTED_STAGE_MODES = {"100644", "100755", "120000", "160000"}
_STAGE_MODE_TYPES = {
    "100644": "blob",
    "100755": "blob",
    "120000": "blob",
    "160000": "commit",
}
_IN_PROGRESS_MARKERS = (
    "rebase-merge",
    "rebase-apply",
    "MERGE_HEAD",
    "CHERRY_PICK_HEAD",
    "REVERT_HEAD",
    "BISECT_START",
    "sequencer",
    "index.lock",
)
_UNSUPPORTED_LOCAL_CONFIG_PATTERN = (
    r"^(filter\.|"
    r"diff\.external$|diff\..*\.command$|diff\..*\.textconv$|"
    r"merge\..*\.driver$|"
    r"core\.hookspath$|core\.fsmonitor$|core\.sshcommand$|core\.gitproxy$|"
    r"core\.worktree$|"
    r"core\.pager$|pager\.|sequence\.editor$|core\.editor$|"
    r"credential\.|gpg\.|"
    r"commit\.gpgsign$|tag\.gpgsign$|"
    r"submodule\.|include\.|includeif\.)"
)




def _git_hold(
    message: str,
    code: str,
    next_action: str | None = None,
    cause: BaseException | None = None,
) -> None:
    error = Hold(message, code=code, stage="git", next_action=next_action)
    if cause is not None:
        raise error from cause
    raise error


def _git_security(message: str, code: str, cause: BaseException | None = None) -> None:
    error = SecurityViolation(message, code=code, stage="git")
    if cause is not None:
        raise error from cause
    raise error

def encode_path(path: bytes) -> str:
    """Encode arbitrary Git path bytes losslessly for JSON evidence."""

    return base64.b64encode(path).decode("ascii")


def decode_path(value: str) -> bytes:
    try:
        return base64.b64decode(value.encode("ascii"), validate=True)
    except (ValueError, UnicodeEncodeError) as exc:
        raise Hold(
            "stored path evidence is not valid base64",
            code="STORE_EVIDENCE_INVALID",
            stage="store",
        ) from exc


def _require_text(value: Any, *, label: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise SecurityViolation(
            f"{label} is missing or invalid", code="GIT_ARGUMENT_INVALID", stage="git"
        )
    return value


def _require_oid(value: Any, *, label: str) -> str:
    text = _require_text(value, label=label).lower()
    if not _HEX_OBJECT_ID.fullmatch(text):
        _git_security(f"{label} is not a full Git object id", "GIT_OBJECT_ID_INVALID")
    return text


def _require_ref(value: Any, *, label: str = "ref") -> str:
    ref = _require_text(value, label=label)
    if not ref.startswith("refs/") or ".." in ref or "@{" in ref or ref.endswith("."):
        _git_security(f"{label} is not a supported full reference name", "GIT_REF_INVALID")
    return ref


def _decode_display(value: bytes) -> str:
    return value.decode("utf-8", "backslashreplace")


@dataclass(frozen=True)
class RepositoryLayout:
    """Canonical ordinary-checkout identity used by the OS lock and store."""

    checkout: Path
    git_dir: Path
    common_dir: Path
    common_dev: int
    common_ino: int
    object_format: str

    @property
    def zero_object_id(self) -> str:
        return "0" * _SUPPORTED_OBJECT_FORMATS[self.object_format]

    def as_dict(self) -> dict[str, Any]:
        return {
            "checkout": str(self.checkout),
            "git_dir": str(self.git_dir),
            "common_dir": str(self.common_dir),
            "common_dev": self.common_dev,
            "common_ino": self.common_ino,
            "object_format": self.object_format,
        }


@dataclass(frozen=True)
class GitResult:
    arguments: tuple[str, ...]
    returncode: int
    stdout: bytes
    stderr: bytes

    def display_stderr(self) -> str:
        return _decode_display(self.stderr[-2000:])


@dataclass(frozen=True)
class ConflictStage:
    """One merge-tree conflict stage: (path, mode, stage, object id)."""

    path: bytes
    mode: str
    stage: int
    object_id: str


@dataclass(frozen=True)
class MergeMessage:
    """A typed merge-tree informational message and its exact related paths."""

    message_type: str
    paths: tuple[bytes, ...]
    text: str
    raw_type: bytes
    raw_text: bytes


@dataclass(frozen=True)
class DraftResult:
    """Net-delta merge-tree evidence, including absent conflict sides."""

    result_tree: str
    exit_code: int
    stages: tuple[ConflictStage, ...]
    messages: tuple[MergeMessage, ...]

    @property
    def clean(self) -> bool:
        return self.exit_code == 0

    @property
    def conflicted_paths(self) -> tuple[bytes, ...]:
        paths = {stage.path for stage in self.stages}
        paths.update(
            path
            for message in self.messages
            if message.raw_type.startswith(b"CONFLICT")
            for path in message.paths
        )
        return tuple(sorted(paths))

    def stages_for(self, path: bytes) -> tuple[ConflictStage, ...]:
        return tuple(stage for stage in self.stages if stage.path == path)

    def stage_numbers(self, path: bytes) -> tuple[int, ...]:
        return tuple(sorted(stage.stage for stage in self.stages_for(path)))

    def messages_for(self, path: bytes) -> tuple[MergeMessage, ...]:
        return tuple(message for message in self.messages if path in message.paths)

    def as_evidence(self) -> dict[str, Any]:
        return {
            "result_tree": self.result_tree,
            "exit_code": self.exit_code,
            "clean": self.clean,
            "conflicted_paths": [encode_path(path) for path in self.conflicted_paths],
            "stages": [
                {
                    "path": encode_path(stage.path),
                    "mode": stage.mode,
                    "stage": stage.stage,
                    "object_id": stage.object_id,
                }
                for stage in self.stages
            ],
            "messages": [
                {
                    "message_type": message.message_type,
                    "paths": [encode_path(path) for path in message.paths],
                    "text": message.text,
                }
                for message in self.messages
            ],
        }


@dataclass(frozen=True)
class CommitObservation:
    commit: str
    tree: str
    parents: tuple[str, ...]


@dataclass(frozen=True)
class TreeEntry:
    mode: str
    object_type: str
    object_id: str
    path: bytes


@dataclass(frozen=True)
class ChangedPath:
    """A byte-exact path change; rename retains both the old and new paths."""

    kind: str
    path: bytes
    previous_path: bytes | None = None


@dataclass(frozen=True)
class WorkspaceChange:
    record_type: bytes
    status: bytes
    path: bytes
    original_path: bytes | None = None


@dataclass(frozen=True)
class ContentIdentity:
    path: bytes
    kind: str
    mode: int | None
    sha256: str | None
    symlink_target: bytes | None


@dataclass(frozen=True)
class WorkspaceObservation:
    branch: str | None
    head: str
    tree: str
    changes: tuple[WorkspaceChange, ...]
    content_identity: tuple[ContentIdentity, ...]
    index_matches_head: bool
    worktree_matches_index: bool
    index_sha256: str
    status_sha256: str
    in_progress: tuple[str, ...]

    @property
    def clean(self) -> bool:
        return (
            not self.changes
            and self.index_matches_head
            and self.worktree_matches_index
            and not self.in_progress
        )

    @property
    def changed_paths(self) -> tuple[bytes, ...]:
        paths: set[bytes] = set()
        for change in self.changes:
            paths.add(change.path)
            if change.original_path is not None:
                paths.add(change.original_path)
        return tuple(sorted(paths))

    @property
    def unsafe_paths(self) -> tuple[bytes, ...]:
        return tuple(
            item.path
            for item in self.content_identity
            if item.kind in {"escape", "unreadable", "large", "other"}
        )

    def snapshot(self) -> dict[str, Any]:
        """Relevant workspace identity, including content of observed changed paths."""

        return {
            "branch": self.branch,
            "head": self.head,
            "tree": self.tree,
            "changes": [
                {
                    "record_type": change.record_type.decode("ascii", "replace"),
                    "status": change.status.decode("ascii", "replace"),
                    "path": encode_path(change.path),
                    "original_path": (
                        None
                        if change.original_path is None
                        else encode_path(change.original_path)
                    ),
                }
                for change in self.changes
            ],
            "index_matches_head": self.index_matches_head,
            "worktree_matches_index": self.worktree_matches_index,
            "index_sha256": self.index_sha256,
            "status_sha256": self.status_sha256,
            "content_identity": [
                {
                    "path": encode_path(item.path),
                    "kind": item.kind,
                    "mode": item.mode,
                    "sha256": item.sha256,
                    "symlink_target": (
                        None
                        if item.symlink_target is None
                        else encode_path(item.symlink_target)
                    ),
                }
                for item in self.content_identity
            ],
            "in_progress": list(self.in_progress),
        }


@dataclass(frozen=True)
class WorkspaceAssignment:
    observation: WorkspaceObservation
    changed_paths: tuple[bytes, ...]
    scope_paths: tuple[bytes, ...]
    scope_prefixes: tuple[bytes, ...]


@dataclass(frozen=True)
class OperationAuthority:
    """Durable identities bound to one read-only or mutating Git operation."""

    project_id: str
    run_id: str
    attempt_id: str
    checkout: Path
    accepted_upstream: str
    accepted_fork: str
    selected_endpoint: str
    ultimate_target: str
    original_branch: str
    original_head: str
    expected_branch: str
    expected_head: str


@dataclass(frozen=True)
class PreparedWorkspaceCommit:
    commit: str
    tree: str
    parent: str
    changed_paths: tuple[bytes, ...]


@dataclass(frozen=True)
class RefUpdate:
    ref: str
    expected_old: str | None
    new: str
    updated: bool
    returncode: int
    detail: str


@dataclass(frozen=True)
class RetentionRef:
    ref: str
    object_id: str
    object_type: str


def inspect_repository_layout(repository: Path | str) -> RepositoryLayout:
    """Resolve the one supported ordinary checkout and its filesystem identity."""

    supplied = Path(repository).expanduser()
    try:
        checkout = supplied.resolve(strict=True)
    except OSError as exc:
        _git_hold(f"authorized checkout is unavailable: {supplied}", "GIT_CHECKOUT_UNAVAILABLE", next_action="supply an existing authorized checkout", cause=exc)
    if not checkout.is_dir():
        _git_security(f"authorized checkout is not a directory: {checkout}", "GIT_UNAUTHORIZED_CHECKOUT")
    git_path = checkout / ".git"
    if git_path.is_symlink() or not git_path.is_dir():
        _git_hold("only an ordinary checkout with a real .git directory is supported", "GIT_UNSUPPORTED_WORKTREE_LAYOUT", next_action="use the dedicated authorized checkout without linked worktrees")
    if (git_path / "commondir").exists():
        _git_hold("linked worktrees are not supported", "GIT_UNSUPPORTED_WORKTREE_LAYOUT", next_action="use the dedicated authorized ordinary checkout")
    layout = _probe_layout(checkout)
    if layout.git_dir != (checkout / ".git").resolve():
        _git_hold("repository Git directory is not the authorized checkout .git directory", "GIT_UNSUPPORTED_WORKTREE_LAYOUT")
    if layout.common_dir != layout.git_dir:
        _git_hold("repository common directory differs from its Git directory", "GIT_UNSUPPORTED_WORKTREE_LAYOUT")
    return layout


def _probe_layout(checkout: Path) -> RepositoryLayout:
    git_dir_guess = checkout / ".git"
    _prepare_controller_directories(git_dir_guess)
    layout_for_env = RepositoryLayout(
        checkout=checkout,
        git_dir=git_dir_guess,
        common_dir=git_dir_guess,
        common_dev=0,
        common_ino=0,
        object_format="sha1",
    )
    absolute = _invoke(
        layout_for_env, ["rev-parse", "--absolute-git-dir"], allowed=(0,)
    ).stdout.strip()
    common = _invoke(
        layout_for_env, ["rev-parse", "--git-common-dir"], allowed=(0,)
    ).stdout.strip()
    bare = _invoke(
        layout_for_env, ["rev-parse", "--is-bare-repository"], allowed=(0,)
    ).stdout.strip()
    object_format = _invoke(
        layout_for_env, ["rev-parse", "--show-object-format"], allowed=(0,)
    ).stdout.strip()
    top_level_raw = _invoke(
        layout_for_env, ["rev-parse", "--show-toplevel"], allowed=(0,)
    ).stdout.strip()
    try:
        top_level = Path(os.fsdecode(top_level_raw)).resolve(strict=True)
    except OSError as exc:
        _git_hold("effective Git worktree root cannot be resolved", "GIT_REPOSITORY_LAYOUT", cause=exc)
    if top_level != checkout:
        _git_security("effective Git worktree root differs from the authorized checkout", "GIT_UNAUTHORIZED_CHECKOUT")
    try:
        git_dir = Path(os.fsdecode(absolute)).resolve(strict=True)
        common_raw = Path(os.fsdecode(common))
        common_dir = (
            common_raw.resolve(strict=True)
            if common_raw.is_absolute()
            else (checkout / common_raw).resolve(strict=True)
        )
    except OSError as exc:
        _git_hold("repository Git storage cannot be resolved", "GIT_REPOSITORY_LAYOUT", cause=exc)
    if bare != b"false":
        _git_hold("bare repositories are not supported", "GIT_UNSUPPORTED_REPOSITORY")
    format_name = object_format.decode("ascii", "replace")
    if format_name not in _SUPPORTED_OBJECT_FORMATS:
        _git_hold(f"unsupported Git object format: {format_name}", "GIT_UNSUPPORTED_OBJECT_FORMAT")
    try:
        identity = common_dir.stat()
    except OSError as exc:
        _git_hold("repository common directory identity cannot be observed", "GIT_REPOSITORY_LAYOUT", cause=exc)
    return RepositoryLayout(
        checkout=checkout,
        git_dir=git_dir,
        common_dir=common_dir,
        common_dev=identity.st_dev,
        common_ino=identity.st_ino,
        object_format=format_name,
    )


def _prepare_controller_directories(git_dir: Path) -> None:
    root = git_dir / CONTROLLER_DIRECTORY
    for name in ("home", "empty-hooks", "tmp"):
        (root / name).mkdir(parents=True, exist_ok=True)
    (root / "home" / ".config").mkdir(parents=True, exist_ok=True)


def _controller_environment(layout: RepositoryLayout) -> dict[str, str]:
    root = layout.common_dir / CONTROLLER_DIRECTORY
    _prepare_controller_directories(layout.git_dir)
    environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(root / "home"),
        "XDG_CONFIG_HOME": str(root / "home" / ".config"),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_EDITOR": "true",
        "GIT_SEQUENCE_EDITOR": "true",
        "GIT_MERGE_AUTOEDIT": "no",
        "GIT_PAGER": "cat",
        "GIT_CEILING_DIRECTORIES": str(layout.checkout.parent),
        "GIT_DISCOVERY_ACROSS_FILESYSTEM": "0",
        "LC_ALL": "C",
        "TMPDIR": str(root / "tmp"),
        "GIT_AUTHOR_NAME": "ForkSync Controller",
        "GIT_AUTHOR_EMAIL": "controller@forksync.invalid",
        "GIT_COMMITTER_NAME": "ForkSync Controller",
        "GIT_COMMITTER_EMAIL": "controller@forksync.invalid",
    }
    return environment


def _config_arguments(layout: RepositoryLayout) -> list[str]:
    hooks = layout.common_dir / CONTROLLER_DIRECTORY / "empty-hooks"
    return [
        "-c",
        f"core.hooksPath={hooks}",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.autocrlf=false",
        "-c",
        "core.safecrlf=false",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "tag.gpgsign=false",
        "-c",
        "credential.helper=",
        "-c",
        "diff.external=",
        "-c",
        "merge.verifySignatures=false",
        "-c",
        "gc.auto=0",
        "-c",
        "maintenance.auto=false",
        "-c",
        "advice.detachedHead=false",
    ]


def _invoke(
    layout: RepositoryLayout,
    arguments: Sequence[str],
    *,
    allowed: tuple[int, ...] = (0,),
    timeout: int = GIT_TIMEOUT_SECONDS,
    max_stdout_bytes: int = MAX_GIT_STDOUT_BYTES,
    input_bytes: bytes | None = None,
    scratch_objects: Path | None = None,
    index_file: Path | None = None,
) -> GitResult:
    if not isinstance(arguments, (list, tuple)) or not arguments:
        _git_security("Git invocation requires explicit non-empty argv", "GIT_ARGUMENT_INVALID")
    argv = list(arguments)
    for argument in argv:
        if not isinstance(argument, str) or "\x00" in argument:
            _git_security("Git argv values must be NUL-free strings", "GIT_ARGUMENT_INVALID")
    executable = shutil.which("git")
    if executable is None:
        _git_hold("Git executable is unavailable", "GIT_UNAVAILABLE")
    command = [
        executable,
        "--literal-pathspecs",
        *_config_arguments(layout),
        *argv,
    ]
    environment = _controller_environment(layout)
    if index_file is not None:
        environment["GIT_INDEX_FILE"] = str(index_file)
    if scratch_objects is not None:
        environment["GIT_OBJECT_DIRECTORY"] = str(scratch_objects)
    try:
        completed = subprocess.run(
            command,
            cwd=layout.checkout,
            env=environment,
            input=input_bytes,
            stdin=subprocess.DEVNULL if input_bytes is None else None,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        _git_hold(f"Git command timed out after {timeout}s: {' '.join(argv)}", "GIT_COMMAND_TIMEOUT", next_action="observe the repository state before retrying", cause=exc)
    except OSError as exc:
        _git_hold(f"Git command could not be started: {exc}", "GIT_COMMAND_UNAVAILABLE", cause=exc)
    if len(completed.stdout) > max_stdout_bytes:
        _git_hold(f"Git output exceeded {max_stdout_bytes} bytes: {' '.join(argv)}", "GIT_OUTPUT_TOO_LARGE")
    result = GitResult(
        arguments=tuple(argv),
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )
    if completed.returncode not in allowed:
        detail = _decode_display(completed.stderr[-2000:]).strip()
        raise Hold(
            f"Git command failed: {' '.join(argv)} (exit {completed.returncode})"
            + (f": {detail}" if detail else ""),
            code="GIT_COMMAND_FAILED",
            stage="git",
            next_action="inspect the recorded operation and repository state",
        )
    return result


class GitRepository:
    """A validated ordinary checkout with isolated, byte-preserving Git access."""

    def __init__(self, layout: RepositoryLayout) -> None:
        self.layout = layout
        self._reject_unsupported_configuration()

    @classmethod
    def open(cls, repository: Path | str) -> "GitRepository":
        return cls(inspect_repository_layout(repository))

    @property
    def checkout(self) -> Path:
        return self.layout.checkout

    def _require_lock(self, lock: Any) -> None:
        from .store import RepositoryLock

        if not isinstance(lock, RepositoryLock):
            _git_security("the repository lock proof is not the actual controller lock", "GIT_LOCK_NOT_HELD")
        lock.require_held(self.layout)

    def _reject_unsupported_configuration(self) -> None:
        completed = _invoke(
            self.layout,
            [
                "config",
                "--local",
                "--name-only",
                "--get-regexp",
                _UNSUPPORTED_LOCAL_CONFIG_PATTERN,
            ],
            allowed=(0, 1),
        )
        if completed.returncode == 0:
            names = sorted(
                line.strip()
                for line in completed.stdout.decode("utf-8", "replace").splitlines()
                if line.strip()
            )
            if names:
                raise Hold(
                    "repository-local Git configuration is not authorized: "
                    + ", ".join(names[:10]),
                    code="GIT_UNSUPPORTED_CONFIG",
                    stage="git",
                    next_action=(
                        "keep development settings intact and use a separate clean clone "
                        "without these local settings. Preserve existing work and directed history"
                    ),
                )

    def _reject_unsupported_index_flags(self) -> None:
        verbose = self.run(["ls-files", "-v", "-z"], allowed=(0, 1))
        if verbose.returncode == 0:
            for record in verbose.stdout.split(b"\x00"):
                if record and record[:1].islower():
                    _git_hold("repository index contains assume-unchanged entries", "GIT_UNSUPPORTED_INDEX_FLAG", next_action="clear unsupported assume-unchanged flags")
        tagged = self.run(["ls-files", "-t", "-z"], allowed=(0, 1))
        if tagged.returncode == 0:
            for record in tagged.stdout.split(b"\x00"):
                if record.startswith(b"S "):
                    _git_hold("repository index contains skip-worktree entries", "GIT_UNSUPPORTED_INDEX_FLAG")

    def run(
        self,
        arguments: Sequence[str],
        *,
        allowed: tuple[int, ...] = (0,),
        max_stdout_bytes: int = MAX_GIT_STDOUT_BYTES,
    ) -> GitResult:
        return _invoke(
            self.layout,
            arguments,
            allowed=allowed,
            max_stdout_bytes=max_stdout_bytes,
        )

    def resolve_object(self, value: str) -> str:
        expected = _require_oid(value, label="object")
        completed = self.run(
            ["rev-parse", "--verify", "--end-of-options", expected],
            allowed=(0, 1),
        )
        if completed.returncode != 0:
            _git_hold(f"required Git object is not present: {expected}", "GIT_OBJECT_MISSING", next_action="supply the exact authorized object before integration")
        resolved = completed.stdout.strip().decode("ascii", "replace")
        if resolved != expected:
            _git_security(f"Git object identity is not exact: supplied {expected}, resolved {resolved}", "GIT_OBJECT_IDENTITY_MISMATCH")
        return resolved

    def resolve_commit(self, value: str) -> str:
        expected = _require_oid(value, label="commit")
        resolved = self.resolve_object(expected)
        if self.object_type(resolved) != "commit":
            _git_hold(f"required Git object is not a commit: {expected}", "GIT_OBJECT_TYPE_UNSUPPORTED")
        return resolved

    def tree_of(self, commit: str) -> str:
        exact = self.resolve_commit(commit)
        output = self.run(["rev-parse", f"{exact}^{{tree}}"]).stdout.strip()
        return _require_oid(output.decode("ascii", "replace"), label="tree")

    def commit_details(self, commit: str) -> CommitObservation:
        exact = self.resolve_commit(commit)
        payload = self.run(["cat-file", "commit", exact]).stdout
        return self._parse_commit(exact, payload)[0]

    def commit_objects(self, commits: Sequence[str]):
        """Read exact commit objects together, delimiting arbitrary messages by byte length."""
        ids = [_require_oid(oid, label="commit").encode() for oid in commits]
        raw = _invoke(self.layout, ["cat-file", "--batch"], input_bytes=b"\n".join(ids) + b"\n")
        stream = BytesIO(raw.stdout)
        for oid in ids:
            fields = stream.readline().split()
            if len(fields) != 3 or fields[:2] != [oid, b"commit"]:
                _git_hold(f"missing or invalid commit {oid.decode()}", "GIT_COMMIT_EVIDENCE_INVALID")
            payload = stream.read(int(fields[2]))
            if stream.read(1) != b"\n":
                _git_hold("incomplete Git commit object", "GIT_COMMIT_EVIDENCE_INVALID")
            yield self._parse_commit(oid.decode(), payload)

    @staticmethod
    def _parse_commit(exact: str, payload: bytes) -> tuple[CommitObservation, bytes, bytes]:
        header, separator, message = payload.partition(b"\n\n")
        if not separator:
            _git_hold("Git commit object is malformed", "GIT_COMMIT_EVIDENCE_INVALID")
        tree: str | None = None
        parents: list[str] = []
        for line in header.splitlines():
            if line.startswith(b"tree "):
                tree = line[5:].decode("ascii", "replace")
            elif line.startswith(b"parent "):
                parents.append(line[7:].decode("ascii", "replace"))
        if tree is None:
            _git_hold("Git commit tree identity is missing", "GIT_COMMIT_EVIDENCE_INVALID")
        return CommitObservation(
            commit=exact,
            tree=_require_oid(tree, label="commit tree"),
            parents=tuple(
                _require_oid(parent, label="parent commit") for parent in parents
            ),
        ), header, message

    def object_type(self, object_id: str) -> str:
        exact = _require_oid(object_id, label="object")
        completed = self.run(["cat-file", "-t", exact], allowed=(0, 1))
        if completed.returncode != 0:
            _git_hold(f"required Git object is not present: {exact}", "GIT_OBJECT_MISSING")
        return completed.stdout.strip().decode("ascii", "replace")

    def ref_value(self, ref_name: str) -> str | None:
        ref = _require_ref(ref_name)
        completed = self.run(
            ["show-ref", "--verify", "--quiet", ref], allowed=(0, 1)
        )
        if completed.returncode == 1:
            return None
        resolved = self.run(
            ["rev-parse", "--verify", "--end-of-options", ref], allowed=(0,)
        ).stdout.strip()
        return _require_oid(
            resolved.decode("ascii", "replace"), label="ref object"
        )

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        base = self.resolve_commit(ancestor)
        tip = self.resolve_commit(descendant)
        completed = self.run(
            ["merge-base", "--is-ancestor", base, tip], allowed=(0, 1)
        )
        return completed.returncode == 0

    def _content_identity(
        self, changes: Sequence[WorkspaceChange]
    ) -> tuple[ContentIdentity, ...]:
        paths: set[bytes] = set()
        for change in changes:
            paths.add(change.path)
            if change.original_path is not None:
                paths.add(change.original_path)
        identities: list[ContentIdentity] = []
        for path in sorted(paths):
            text = os.fsdecode(path)
            components = text.split("/")
            if text.startswith("/") or any(
                component in {"", ".", ".."} for component in components
            ):
                identities.append(
                    ContentIdentity(path, "escape", None, None, None)
                )
                continue
            parent = (self.checkout / text).parent.resolve(strict=False)
            try:
                parent.relative_to(self.checkout)
            except ValueError:
                identities.append(
                    ContentIdentity(path, "escape", None, None, None)
                )
                continue
            leaf = parent / components[-1]
            try:
                metadata = leaf.lstat()
            except FileNotFoundError:
                identities.append(
                    ContentIdentity(path, "missing", None, None, None)
                )
                continue
            except OSError:
                identities.append(
                    ContentIdentity(path, "unreadable", None, None, None)
                )
                continue
            mode = stat.S_IMODE(metadata.st_mode)
            if stat.S_ISLNK(metadata.st_mode):
                try:
                    target = os.fsencode(os.readlink(leaf))
                except OSError:
                    identities.append(
                        ContentIdentity(path, "unreadable", mode, None, None)
                    )
                    continue
                identities.append(
                    ContentIdentity(path, "symlink", mode, None, target)
                )
            elif stat.S_ISREG(metadata.st_mode):
                if metadata.st_size > MAX_CONTENT_IDENTITY_BYTES:
                    identities.append(
                        ContentIdentity(path, "large", mode, None, None)
                    )
                    continue
                try:
                    content = leaf.read_bytes()
                except OSError:
                    identities.append(
                        ContentIdentity(path, "unreadable", mode, None, None)
                    )
                    continue
                identities.append(
                    ContentIdentity(
                        path,
                        "file",
                        mode,
                        hashlib.sha256(content).hexdigest(),
                        None,
                    )
                )
            elif stat.S_ISDIR(metadata.st_mode):
                identities.append(
                    ContentIdentity(path, "directory", mode, None, None)
                )
            else:
                identities.append(
                    ContentIdentity(path, "other", mode, None, None)
                )
        return tuple(identities)

    def observe(self) -> WorkspaceObservation:
        branch_result = self.run(
            ["symbolic-ref", "--short", "-q", "HEAD"], allowed=(0, 1)
        )
        branch = (
            branch_result.stdout.strip().decode("utf-8", "backslashreplace")
            if branch_result.returncode == 0
            else None
        )
        head = _require_oid(
            self.run(["rev-parse", "HEAD"]).stdout.strip().decode("ascii", "replace"),
            label="HEAD commit",
        )
        tree = self.tree_of(head)
        status_output = self.run(
            [
                "status",
                "--porcelain=v2",
                "-z",
                "--untracked-files=all",
                "--ignored=no",
                "--no-renames",
            ]
        ).stdout
        changes = parse_porcelain_status(status_output)
        index_matches = (
            self.run(
                ["diff-index", "--cached", "--quiet", "HEAD", "--"], allowed=(0, 1)
            ).returncode
            == 0
        )
        # Porcelain status refreshes cached stat data in memory and compares
        # content. With GIT_OPTIONAL_LOCKS=0 that refresh is not persisted;
        # a separate diff-files can therefore report a touched-but-identical
        # file as changed. Use the worktree column of the same observation,
        # retaining the distinction between staged, unstaged and untracked.
        worktree_matches = all(
            change.record_type in {b"?", b"!"}
            or (change.record_type in {b"1", b"2"} and len(change.status) == 2
                and change.status[1:] == b".")
            for change in changes
        )
        index_bytes = self.run(
            ["ls-files", "--stage", "-z"], max_stdout_bytes=MAX_GIT_STDOUT_BYTES
        ).stdout
        in_progress = tuple(
            marker
            for marker in _IN_PROGRESS_MARKERS
            if (self.layout.git_dir / marker).exists()
        )
        return WorkspaceObservation(
            branch=branch,
            head=head,
            tree=tree,
            changes=changes,
            content_identity=self._content_identity(changes),
            index_matches_head=index_matches,
            worktree_matches_index=worktree_matches,
            index_sha256=hashlib.sha256(index_bytes).hexdigest(),
            status_sha256=hashlib.sha256(status_output).hexdigest(),
            in_progress=in_progress,
        )

    def ignored_path_collisions(
        self,
        paths: Sequence[bytes],
    ) -> tuple[bytes, ...]:
        """Observe ignored collisions immediately before a destructive restore.

        Ordinary workspace snapshots do not contain ignored files; avoid
        walking dependency caches at every observation and checkpoint.
        """
        requested = set(paths)
        if not requested:
            return ()
        ignored_output = self.run(
            ["ls-files", "--others", "--ignored", "--exclude-standard", "-z"],
            max_stdout_bytes=MAX_GIT_STDOUT_BYTES,
        ).stdout
        collisions = {
            ignored
            for ignored in ignored_output.split(b"\x00")
            if ignored
            if any(
                ignored == path
                or ignored.startswith(path + b"/")
                or path.startswith(ignored + b"/")
                for path in requested
            )
        }
        return tuple(sorted(collisions))

    def staged_paths(self) -> tuple[bytes, ...]:
        output = self.run(
            [
                "diff",
                "--cached",
                "--name-status",
                "-z",
                "--no-renames",
                "HEAD",
                "--",
            ]
        ).stdout
        return tuple(
            sorted(
                {
                    path
                    for entry in parse_name_status(output)
                    for path in (entry.path, entry.previous_path)
                    if path is not None
                }
            )
        )

    def index_tree(self) -> str:
        return _require_oid(
            self.run(["write-tree"]).stdout.strip().decode("ascii", "replace"),
            label="index tree",
        )

    def changed_paths(
        self, old_commit: str, new_commit: str, *, detect_renames: bool = True
    ) -> tuple[ChangedPath, ...]:
        old = self.resolve_commit(old_commit)
        new = self.resolve_commit(new_commit)
        arguments = [
            "diff-tree",
            "--no-commit-id",
            "--name-status",
            "-r",
            "-z",
            "--no-ext-diff",
            "--no-textconv",
        ]
        if detect_renames:
            arguments.append("-M")
        arguments.extend([old, new])
        return parse_name_status(self.run(arguments).stdout)

    def tree_entries(self, commit_or_tree: str, *, max_entries: int = MAX_TREE_ENTRIES) -> tuple[TreeEntry, ...]:
        value = _require_oid(commit_or_tree, label="tree-ish")
        object_type = self.object_type(value)
        if object_type == "commit":
            tree = self.tree_of(value)
        elif object_type == "tree":
            tree = value
        else:
            _git_hold(f"object is not a commit or tree: {value} ({object_type})", "GIT_OBJECT_TYPE_UNSUPPORTED")
        output = self.run(["ls-tree", "-r", "-z", "--full-tree", tree]).stdout
        entries: list[TreeEntry] = []
        for record in output.split(b"\x00"):
            if not record:
                continue
            metadata, separator, path = record.partition(b"\t")
            parts = metadata.split(b" ")
            if not separator or len(parts) != 3 or not path:
                _git_hold("Git tree inventory is malformed", "GIT_TREE_EVIDENCE_INVALID")
            mode, object_type_name, object_id = parts
            entries.append(
                TreeEntry(
                    mode=mode.decode("ascii", "replace"),
                    object_type=object_type_name.decode("ascii", "replace"),
                    object_id=_require_oid(
                        object_id.decode("ascii", "replace"), label="tree entry"
                    ),
                    path=path,
                )
            )
            if len(entries) > max_entries:
                _git_hold(f"Git tree inventory exceeds {max_entries} entries", "GIT_OUTPUT_TOO_LARGE")
        return tuple(entries)

    def read_blob(self, object_id: str, *, max_bytes: int = MAX_BLOB_BYTES) -> bytes:
        exact = _require_oid(object_id, label="blob")
        if self.object_type(exact) != "blob":
            _git_hold(f"required object is not a blob: {exact}", "GIT_OBJECT_TYPE_UNSUPPORTED")
        size_output = self.run(["cat-file", "-s", exact]).stdout.strip()
        try:
            size = int(size_output.decode("ascii"))
        except (UnicodeDecodeError, ValueError) as exc:
            _git_hold(f"Git blob size could not be observed: {exact}", "GIT_BLOB_EVIDENCE_INVALID", cause=exc)
        if size < 0 or size > max_bytes:
            _git_hold(f"Git blob exceeds the {max_bytes} byte evidence bound: {exact}", "GIT_OUTPUT_TOO_LARGE")
        content = self.run(
            ["cat-file", "blob", exact], max_stdout_bytes=max_bytes
        ).stdout
        if len(content) != size:
            _git_hold(f"Git blob size and content disagree: {exact}", "GIT_BLOB_EVIDENCE_INVALID")
        return content

    def path_exists_in_commit(self, commit: str, path: bytes) -> bool:
        exact = self.resolve_commit(commit)
        completed = self.run(
            ["ls-tree", "-z", exact, "--", os.fsdecode(path)], allowed=(0,)
        )
        return bool(completed.stdout.rstrip(b"\x00"))

    def verify_admission(
        self,
        lock: Any,
        authority: OperationAuthority,
        *,
        require_clean: bool,
    ) -> WorkspaceObservation:
        """Bind the effect to durable identity and the actual held lock."""

        self._require_lock(lock)
        current_layout = inspect_repository_layout(self.checkout)
        if current_layout != self.layout:
            _git_security("effective repository layout changed since construction", "GIT_REPOSITORY_IDENTITY_MISMATCH")
        self._reject_unsupported_configuration()
        self._reject_unsupported_index_flags()
        if authority.checkout.resolve(strict=True) != self.checkout:
            _git_security("operation checkout is not the authorized repository", "GIT_UNAUTHORIZED_CHECKOUT")
        upstream = self.resolve_commit(authority.accepted_upstream)
        fork = self.resolve_commit(authority.accepted_fork)
        endpoint = self.resolve_commit(authority.selected_endpoint)
        target = self.resolve_commit(authority.ultimate_target)
        if upstream == fork or not self.is_ancestor(upstream, fork):
            _git_hold("accepted upstream is not an ancestor of the accepted fork", "GIT_ACCEPTED_PAIR_INVALID", next_action="supply the verified accepted upstream/fork pair")
        if endpoint == upstream or not self.is_ancestor(upstream, endpoint):
            _git_hold("selected endpoint is not a strict descendant of accepted upstream", "GIT_ENDPOINT_NOT_DESCENDANT", next_action="select an endpoint inside the pinned upstream interval")
        if endpoint != target and not self.is_ancestor(endpoint, target):
            _git_hold("selected endpoint is not at or before the pinned ultimate target", "GIT_ENDPOINT_BEYOND_TARGET", next_action="select an endpoint within the pinned target interval")
        if not self.is_ancestor(upstream, target):
            _git_hold("pinned ultimate target is not a descendant of accepted upstream", "GIT_TARGET_NOT_DESCENDANT")
        observation = self.observe()
        if observation.in_progress:
            raise Hold(
                "repository has an unsupported in-progress operation: "
                + ", ".join(observation.in_progress),
                code="GIT_OPERATION_IN_PROGRESS",
                stage="git",
                next_action="recover or abort the existing operation before retrying",
            )
        if observation.branch != authority.expected_branch:
            raise Hold(
                f"current branch {observation.branch!r} is not the authorized "
                f"branch {authority.expected_branch!r}",
                code="GIT_BRANCH_MISMATCH",
                stage="git",
                next_action="restore the exact authorized branch before retrying",
            )
        if observation.head != authority.expected_head:
            _git_hold("HEAD does not equal the authorized commit", "GIT_HEAD_MISMATCH", next_action="restore the exact authorized checkpoint before retrying")
        original_ref = self.ref_value(f"refs/heads/{authority.original_branch}")
        if original_ref != authority.original_head:
            _git_security("the original fork branch is not at its immutable original commit", "GIT_ORIGINAL_BRANCH_MOVED")
        if require_clean and not observation.clean:
            _git_hold("repository workspace is not clean", "GIT_WORKSPACE_DIRTY", next_action="preserve or remove unknown work before retrying")
        return observation

    def preview_conflicts(self, upstream: str, endpoint: str, fork: str) -> tuple[bytes, ...]:
        """Use the draft merge strategy without leaving preview objects in the fork."""
        for commit in (upstream, endpoint, fork):
            _require_oid(commit, label="preview commit")
        with tempfile.TemporaryDirectory() as temporary:
            objects = Path(temporary).resolve()
            (objects / "info").mkdir()
            source = os.fsencode(self.layout.common_dir / "objects")
            if b"\n" in source:
                raise ValueError("unsupported newline in Git object directory")
            (objects / "info" / "alternates").write_bytes(source + b"\n")
            result = _invoke(self.layout, [
                "merge-tree", "--write-tree", "--messages", "-z",
                f"--merge-base={upstream}", endpoint, fork,
            ], allowed=(0, 1), scratch_objects=objects)
            return parse_merge_tree_output(result.stdout, result.returncode).conflicted_paths

    def prepare_draft(self, lock: Any, authority: OperationAuthority) -> DraftResult:
        self.verify_admission(lock, authority, require_clean=True)
        draft = self.project_tree(lock, authority.accepted_upstream, authority.selected_endpoint, authority.accepted_fork)
        self.validate_draft_objects(draft)
        return draft

    def project_tree(self, lock, base, endpoint, fork) -> DraftResult:
        """Merge one cumulative delta without touching the checkout, index or refs."""
        self._require_lock(lock)
        result = self.run(["merge-tree", "--write-tree", "--messages", "-z",
                           f"--merge-base={base}", endpoint, fork], allowed=(0, 1))
        return parse_merge_tree_output(result.stdout, result.returncode)

    def validate_draft_objects(self, draft: DraftResult) -> None:
        if self.object_type(draft.result_tree) != "tree":
            _git_hold("merge-tree result object is not a tree", "GIT_DRAFT_TREE_INVALID")
        seen: set[tuple[bytes, int]] = set()
        for stage in draft.stages:
            key = (stage.path, stage.stage)
            if key in seen:
                _git_hold("merge-tree contains duplicate conflict stage records", "GIT_DRAFT_EVIDENCE_INVALID")
            seen.add(key)
            expected_type = _STAGE_MODE_TYPES.get(stage.mode)
            if expected_type is None:
                _git_hold(f"unsupported conflict stage mode: {stage.mode}", "GIT_OBJECT_TYPE_UNSUPPORTED")
            if self.object_type(stage.object_id) != expected_type:
                _git_hold(f"conflict stage object type does not match mode {stage.mode}", "GIT_OBJECT_TYPE_UNSUPPORTED")

    def write_object(self, lock, kind: str, data: bytes) -> str:
        self._require_lock(lock)
        result = _invoke(self.layout, ["hash-object", "-w", "-t", kind, "--stdin"], input_bytes=data)
        return _require_oid(result.stdout.strip().decode("ascii"), label=kind)

    def series_trees(self, lock, endpoint, changes):
        """Apply exact mode/object entries in a disposable index. Never stage the checkout."""
        self._require_lock(lock)
        with tempfile.TemporaryDirectory(dir=self.layout.common_dir / CONTROLLER_DIRECTORY / "tmp") as tmp:
            index = Path(tmp) / "index"
            _invoke(self.layout, ["read-tree", endpoint], index_file=index)
            for entries in changes:
                # Remove before adding so file/directory replacements work in either direction.
                data = b"".join(mode + b" " + oid + b"\t" + path + b"\0"
                                for path, (mode, oid) in sorted(entries.items(), key=lambda item: item[1][0]))
                _invoke(self.layout, ["update-index", "-z", "--index-info"], input_bytes=data, index_file=index)
                tree = _invoke(self.layout, ["write-tree"], index_file=index).stdout.strip()
                yield _require_oid(tree.decode("ascii"), label="series tree")

    def create_provisional_commit(
        self, lock: Any, authority: OperationAuthority, result_tree: str
    ) -> CommitObservation:
        self.verify_admission(lock, authority, require_clean=True)
        tree = _require_oid(result_tree, label="result tree")
        if self.object_type(tree) != "tree":
            _git_hold("draft result is not a tree", "GIT_DRAFT_TREE_INVALID")
        output = self.run(
            [
                "commit-tree",
                tree,
                "-p",
                authority.selected_endpoint,
                "-m",
                "ForkSync provisional net-delta draft",
            ]
        ).stdout.strip()
        commit = self.resolve_commit(output.decode("ascii", "replace"))
        observation = self.commit_details(commit)
        if observation.tree != tree or observation.parents != (authority.selected_endpoint,):
            _git_hold("provisional commit does not have the exact tree and sole endpoint parent", "GIT_PROVISIONAL_COMMIT_INVALID")
        return observation

    def retain_object(
        self,
        lock: Any,
        ref_name: str,
        object_id: str,
        *,
        expected_type: str | None = None,
    ) -> RetentionRef:
        self._require_lock(lock)
        ref = _require_ref(ref_name)
        if not ref.startswith(RETENTION_NAMESPACE + "/"):
            _git_security("retention ref is outside the controller retention namespace", "GIT_REF_NAMESPACE_UNSUPPORTED")
        exact = _require_oid(object_id, label="retained object")
        object_type = self.object_type(exact)
        if expected_type is not None and object_type != expected_type:
            _git_hold(f"retained object type {object_type!r} is not {expected_type!r}", "GIT_OBJECT_TYPE_UNSUPPORTED")
        existing = self.ref_value(ref)
        if existing is None:
            result = self.update_ref_cas(
                lock,
                ref,
                exact,
                None,
                require_commit=(object_type == "commit"),
            )
            if not result.updated:
                _git_hold(f"retention ref could not be created: {ref}", "GIT_RETENTION_CONFLICT")
        elif existing != exact:
            _git_hold(f"retention ref already names a different object: {ref}", "GIT_RETENTION_CONFLICT")
        return RetentionRef(ref=ref, object_id=exact, object_type=object_type)

    def retain_draft_objects(
        self,
        lock: Any,
        authority: OperationAuthority,
        draft: DraftResult,
        draft_commit: str,
    ) -> tuple[RetentionRef, ...]:
        namespace = (
            f"{RETENTION_NAMESPACE}/{authority.project_id}/"
            f"{authority.run_id}/{authority.attempt_id}"
        )
        retained = [
            self.retain_object(lock, f"{namespace}/base", authority.accepted_upstream),
            self.retain_object(lock, f"{namespace}/endpoint", authority.selected_endpoint),
            self.retain_object(lock, f"{namespace}/fork", authority.accepted_fork),
            self.retain_object(lock, f"{namespace}/draft", draft_commit),
        ]
        retained.extend(
            self.retain_stage_objects(lock, authority, draft.stages)
        )
        return tuple(retained)

    def retain_stage_objects(
        self,
        lock: Any,
        authority: OperationAuthority,
        stages: Sequence[ConflictStage],
    ) -> tuple[RetentionRef, ...]:
        """Retain every distinct stage object even when no tree reaches it."""

        namespace = (
            f"{RETENTION_NAMESPACE}/{authority.project_id}/"
            f"{authority.run_id}/{authority.attempt_id}/stages"
        )
        retained: list[RetentionRef] = []
        for object_id in sorted({stage.object_id for stage in stages}):
            mode = next(
                stage.mode for stage in stages if stage.object_id == object_id
            )
            retained.append(
                self.retain_object(
                    lock,
                    f"{namespace}/{object_id}",
                    object_id,
                    expected_type=_STAGE_MODE_TYPES[mode],
                )
            )
        return tuple(retained)

    def retain_provisional(
        self,
        lock: Any,
        authority: OperationAuthority,
        commit_id: str,
        *,
        sequence: int,
    ) -> RetentionRef:
        namespace = (
            f"{RETENTION_NAMESPACE}/{authority.project_id}/"
            f"{authority.run_id}/{authority.attempt_id}/provisional"
        )
        return self.retain_object(
            lock,
            f"{namespace}/{sequence:04d}-{commit_id}",
            commit_id,
            expected_type="commit",
        )

    def retain_candidate(
        self,
        lock: Any,
        authority: OperationAuthority,
        candidate_id: str,
        commit_id: str,
    ) -> RetentionRef:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", candidate_id):
            _git_security("candidate identity is not a safe ref component", "GIT_REF_INVALID")
        namespace = (
            f"{RETENTION_NAMESPACE}/{authority.project_id}/"
            f"{authority.run_id}/{authority.attempt_id}/candidates"
        )
        return self.retain_object(
            lock,
            f"{namespace}/{candidate_id}",
            commit_id,
            expected_type="commit",
        )

    def update_ref_cas(
        self,
        lock: Any,
        ref_name: str,
        new_commit: str,
        expected_old: str | None,
        *,
        require_commit: bool = True,
    ) -> RefUpdate:
        self._require_lock(lock)
        ref = _require_ref(ref_name)
        new = (
            self.resolve_commit(new_commit)
            if require_commit
            else self.resolve_object(new_commit)
        )
        old = (
            None
            if expected_old is None
            else _require_oid(expected_old, label="expected old ref object")
        )
        check = self.run(["check-ref-format", ref], allowed=(0, 1))
        if check.returncode != 0:
            _git_security(f"Git reference name is not supported: {ref}", "GIT_REF_INVALID")
        old_value = old or ("0" * len(new))
        completed = self.run(
            ["update-ref", "--no-deref", ref, new, old_value], allowed=(0, 1)
        )
        if completed.returncode == 0:
            return RefUpdate(
                ref=ref,
                expected_old=old,
                new=new,
                updated=True,
                returncode=0,
                detail="",
            )
        return RefUpdate(
            ref=ref,
            expected_old=old,
            new=new,
            updated=False,
            returncode=completed.returncode,
            detail=completed.display_stderr(),
        )

    def activate_integration_branch(
        self,
        lock: Any,
        authority: OperationAuthority,
        branch: str,
        provisional_commit: str,
        *,
        allow_original_branch: bool = False,
    ) -> WorkspaceObservation:
        self.verify_admission(lock, authority, require_clean=True)
        _require_text(branch, label="temporary integration branch")
        if (
            branch == authority.original_branch
            and not allow_original_branch
        ) or branch.startswith("refs/"):
            _git_security("temporary integration branch is not a supported local branch", "GIT_BRANCH_UNSUPPORTED")
        ref = f"refs/heads/{branch}"
        if self.run(["check-ref-format", ref], allowed=(0, 1)).returncode != 0:
            _git_security(f"temporary integration branch name is invalid: {branch}", "GIT_BRANCH_UNSUPPORTED")
        commit = self.resolve_commit(provisional_commit)
        existing = self.ref_value(ref)
        if existing is not None and existing != commit:
            _git_hold("temporary integration branch already names a different commit", "GIT_BRANCH_CONFLICT", next_action="reconcile the existing temporary branch before retrying")
        try:
            if existing is None:
                self.run(
                    [
                        "switch",
                        "--no-overwrite-ignore",
                        "--create",
                        branch,
                        commit,
                    ]
                )
            else:
                self.run(["switch", "--no-overwrite-ignore", branch])
        except Hold as exc:
            if "untracked" in exc.message or "overwrite" in exc.message:
                _git_hold("native checkout refused to overwrite ignored untracked work", "GIT_IGNORED_WORK_COLLISION", next_action="preserve or relocate the ignored work before switching", cause=exc)
            raise
        observation = self.observe()
        if (
            observation.branch != branch
            or observation.head != commit
            or not observation.clean
            or self.ref_value(ref) != commit
        ):
            _git_hold("temporary branch activation did not produce the expected checkout", "GIT_BRANCH_ACTIVATION_INCOMPLETE")
        return observation

    def adopt_candidate_commit(
        self,
        lock: Any,
        authority: OperationAuthority,
        candidate_commit: str,
    ) -> WorkspaceObservation:
        observation = self.verify_admission(lock, authority, require_clean=True)
        commit = self.resolve_commit(candidate_commit)
        details = self.commit_details(commit)
        if details.tree != observation.tree:
            _git_hold("candidate tree differs from the current integration tree", "GIT_CANDIDATE_TREE_MISMATCH")
        ref = f"refs/heads/{authority.expected_branch}"
        result = self.update_ref_cas(lock, ref, commit, observation.head)
        if not result.updated:
            _git_hold("candidate adoption CAS did not advance the integration branch", "GIT_CANDIDATE_ADOPTION_CONFLICT")
        final = self.observe()
        if (
            final.branch != authority.expected_branch
            or final.head != commit
            or final.tree != observation.tree
            or not final.clean
        ):
            _git_hold("candidate adoption did not preserve the verified workspace", "GIT_CANDIDATE_ADOPTION_INCOMPLETE")
        return final

    def inspect_workspace_changes(
        self, lock: Any, authority: OperationAuthority
    ) -> WorkspaceObservation:
        observation = self.verify_admission(lock, authority, require_clean=False)
        if not observation.index_matches_head:
            _git_hold("the index already differs from HEAD before assignment attribution", "GIT_INDEX_NOT_CLEAN", next_action="reconcile the existing staged work before retrying")
        paths = observation.changed_paths
        unsafe = set(observation.unsafe_paths) & set(paths)
        if unsafe:
            raise Hold(
                "assignment touches an unsupported or unreadable path: "
                + ", ".join(_decode_display(path) for path in sorted(unsafe)),
                code="GIT_ASSIGNMENT_UNSAFE_PATH",
                stage="git",
            )
        if not paths:
            _git_hold("assignment produced no workspace changes", "GIT_ASSIGNMENT_EMPTY", next_action="perform an attributable change or record a finding")
        return observation

    def inspect_assignment(
        self,
        lock: Any,
        authority: OperationAuthority,
        scope_paths: Sequence[bytes],
        *,
        scope_prefixes: Sequence[bytes] = (),
    ) -> WorkspaceAssignment:
        observation = self.inspect_workspace_changes(lock, authority)
        paths = observation.changed_paths
        for path in paths:
            if not path_is_authorized(path, scope_paths, scope_prefixes):
                _git_security(f"assignment changed an unauthorized path: {_decode_display(path)}", "GIT_ASSIGNMENT_SCOPE")
        return WorkspaceAssignment(
            observation=observation,
            changed_paths=tuple(sorted(paths)),
            scope_paths=tuple(scope_paths),
            scope_prefixes=tuple(scope_prefixes),
        )

    def stage_assignment(
        self,
        lock: Any,
        authority: OperationAuthority,
        expected: WorkspaceAssignment,
    ) -> PreparedWorkspaceCommit:
        paths = expected.observation.changed_paths
        if expected.changed_paths != paths or any(
            not path_is_authorized(path, expected.scope_paths, expected.scope_prefixes)
            for path in paths
        ):
            _git_security("assignment staging exceeds its authorized scope", "GIT_ASSIGNMENT_SCOPE")
        return self.stage_workspace_changes(lock, authority, expected.observation)

    def stage_workspace_changes(
        self,
        lock: Any,
        authority: OperationAuthority,
        expected: WorkspaceObservation,
    ) -> PreparedWorkspaceCommit:
        observation = self.verify_admission(lock, authority, require_clean=False)
        if observation.snapshot() != expected.snapshot():
            _git_hold("workspace identity changed between admission and staging", "GIT_ASSIGNMENT_STATE_CHANGED")
        self.inspect_workspace_changes(lock, authority)
        self.run(["add", "--all", "--", *map(os.fsdecode, expected.changed_paths)])
        return self.reconcile_workspace_staging(lock, authority, expected.snapshot())

    def reconcile_workspace_staging(
        self, lock: Any, authority: OperationAuthority, expected: dict[str, Any]
    ) -> PreparedWorkspaceCommit:
        observation = self.verify_admission(lock, authority, require_clean=False)
        paths = observation.changed_paths
        if (
            not expected["index_matches_head"]
            or not paths
            or observation.unsafe_paths
            or not observation.worktree_matches_index
            or observation.snapshot()["content_identity"] != expected["content_identity"]
        ):
            _git_hold("staged workspace differs from the admitted content", "GIT_ASSIGNMENT_STATE_CHANGED")
        staged = self.run(
            [
                "diff",
                "--cached",
                "--name-status",
                "-z",
                "--no-renames",
                "HEAD",
                "--",
            ]
        ).stdout
        staged_paths = {
            path
            for entry in parse_name_status(staged)
            for path in (entry.path, entry.previous_path)
            if path is not None
        }
        if staged_paths != set(paths):
            _git_security("staged assignment changes differ from the attributable workspace changes", "GIT_ASSIGNMENT_SCOPE")
        tree = _require_oid(
            self.run(["write-tree"]).stdout.strip().decode("ascii", "replace"),
            label="assignment tree",
        )
        if tree == observation.tree:
            _git_hold("assignment tree equals the current anchor tree", "GIT_ASSIGNMENT_EMPTY")
        commit = self.resolve_commit(
            self.run(
                [
                    "commit-tree",
                    tree,
                    "-p",
                    observation.head,
                    "-m",
                    "ForkSync attributable provisional assignment",
                ]
            )
            .stdout.strip()
            .decode("ascii", "replace")
        )
        details = self.commit_details(commit)
        if details.tree != tree or details.parents != (observation.head,):
            _git_hold("assignment commit does not have the exact tree and parent", "GIT_ASSIGNMENT_COMMIT_INVALID")
        return PreparedWorkspaceCommit(
            commit=commit,
            tree=tree,
            parent=observation.head,
            changed_paths=tuple(sorted(paths)),
        )

    def rollback_to_anchor(
        self,
        lock: Any,
        authority: OperationAuthority,
        target_commit: str,
        allowed_paths: Sequence[bytes],
        *,
        allowed_prefixes: Sequence[bytes] = (),
    ) -> WorkspaceObservation:
        observation = self.verify_admission(lock, authority, require_clean=False)
        target = self.resolve_commit(target_commit)
        committed_paths = {
            path
            for entry in self.changed_paths(observation.head, target)
            for path in (entry.path, entry.previous_path)
            if path is not None
        }
        if observation.head == target:
            committed_paths = set()
        affected = committed_paths | set(observation.changed_paths)
        for path in sorted(affected):
            if not path_is_authorized(path, allowed_paths, allowed_prefixes):
                raise SecurityViolation(
                    "rollback would affect an unattributed path: "
                    f"{_decode_display(path)}",
                    code="GIT_ROLLBACK_UNKNOWN_CHANGE",
                    stage="git",
                    next_action="preserve the unknown work and reconcile ownership",
                )
        unsafe = set(observation.unsafe_paths) & affected
        if unsafe:
            raise Hold(
                "rollback target contains an unsupported or unreadable path: "
                + ", ".join(_decode_display(path) for path in sorted(unsafe)),
                code="GIT_ROLLBACK_UNSUPPORTED_PATH",
                stage="git",
            )
        collisions = self.ignored_path_collisions(tuple(affected))
        if collisions:
            raise Hold(
                "rollback would overwrite ignored untracked work: "
                + ", ".join(_decode_display(path) for path in collisions[:10]),
                code="GIT_IGNORED_WORK_COLLISION",
                stage="git",
            )
        for path in sorted(affected):
            if self.path_exists_in_commit(target, path):
                self.run(
                    [
                        "restore",
                        f"--source={target}",
                        "--staged",
                        "--worktree",
                        "--",
                        os.fsdecode(path),
                    ]
                )
            else:
                tracked = self.run(
                    ["ls-files", "--error-unmatch", "--", os.fsdecode(path)],
                    allowed=(0, 1),
                ).returncode == 0
                if tracked:
                    self.run(
                        ["rm", "--cached", "--ignore-unmatch", "--", os.fsdecode(path)]
                    )
                self._remove_attributable_worktree_path(path)
        restored_tree = self.tree_of(target)
        index_tree = self.run(["write-tree"]).stdout.strip().decode("ascii", "replace")
        if index_tree != restored_tree:
            _git_hold("rollback index does not equal the safe anchor tree", "GIT_ROLLBACK_INCOMPLETE")
        current = self.observe()
        if current.branch != authority.expected_branch or current.head != observation.head:
            _git_hold("rollback branch identity changed unexpectedly", "GIT_ROLLBACK_INCOMPLETE")
        if not current.worktree_matches_index or current.in_progress:
            _git_hold("rollback workspace does not match the restored index", "GIT_ROLLBACK_INCOMPLETE")
        if observation.head != target:
            result = self.update_ref_cas(
                lock, f"refs/heads/{authority.expected_branch}", target, observation.head
            )
            if not result.updated:
                _git_hold("rollback ref CAS did not move the temporary branch", "GIT_ROLLBACK_REF_CONFLICT")
        final = self.observe()
        if final.branch != authority.expected_branch or final.head != target or not final.clean:
            _git_hold("rollback did not produce the exact safe anchor state", "GIT_ROLLBACK_INCOMPLETE")
        return final

    def _remove_attributable_worktree_path(self, path: bytes) -> None:
        text = os.fsdecode(path)
        components = text.split("/")
        if text.startswith("/") or any(
            component in {"", ".", ".."} for component in components
        ):
            _git_security("rollback path is not a relative Git path", "GIT_ROLLBACK_PATH_ESCAPE")
        parent = (self.checkout / text).parent.resolve(strict=False)
        try:
            parent.relative_to(self.checkout)
        except ValueError as exc:
            _git_security("rollback parent path escapes the authorized checkout", "GIT_ROLLBACK_PATH_ESCAPE", cause=exc)
        leaf = parent / components[-1]
        if leaf.is_symlink() or leaf.is_file():
            leaf.unlink()
        elif leaf.exists():
            _git_hold(f"rollback refuses to remove a non-file path: {_decode_display(path)}", "GIT_ROLLBACK_INCOMPLETE")


def path_is_authorized(
    path: bytes,
    exact_paths: Sequence[bytes],
    prefixes: Sequence[bytes] = (),
) -> bool:
    return path in set(exact_paths) or any(path.startswith(prefix) for prefix in prefixes)


def parse_porcelain_status(output: bytes) -> tuple[WorkspaceChange, ...]:
    fields = output.split(b"\x00")
    if fields and fields[-1] == b"":
        fields.pop()
    changes: list[WorkspaceChange] = []
    index = 0
    while index < len(fields):
        record = fields[index]
        index += 1
        if not record:
            _git_hold("Git workspace status contains an empty record", "GIT_STATUS_EVIDENCE_INVALID")
        if record.startswith(b"1 "):
            parts = record.split(b" ", 8)
            if len(parts) != 9 or not parts[8]:
                _git_hold("Git workspace status record is malformed", "GIT_STATUS_EVIDENCE_INVALID")
            changes.append(
                WorkspaceChange(
                    record_type=b"1", status=parts[1], path=parts[8]
                )
            )
        elif record.startswith(b"2 "):
            parts = record.split(b" ", 9)
            if len(parts) != 10 or not parts[9] or index >= len(fields):
                _git_hold("Git rename status record is malformed", "GIT_STATUS_EVIDENCE_INVALID")
            original = fields[index]
            index += 1
            changes.append(
                WorkspaceChange(
                    record_type=b"2",
                    status=parts[1],
                    path=parts[9],
                    original_path=original,
                )
            )
        elif record.startswith(b"u "):
            parts = record.split(b" ", 10)
            if len(parts) != 11 or not parts[10]:
                _git_hold("Git unmerged status record is malformed", "GIT_STATUS_EVIDENCE_INVALID")
            changes.append(
                WorkspaceChange(
                    record_type=b"u", status=parts[1], path=parts[10]
                )
            )
        elif record.startswith(b"? "):
            if not record[2:]:
                _git_hold("Git untracked status path is empty", "GIT_STATUS_EVIDENCE_INVALID")
            changes.append(
                WorkspaceChange(record_type=b"?", status=b"?", path=record[2:])
            )
        elif record.startswith(b"! "):
            changes.append(
                WorkspaceChange(record_type=b"!", status=b"!", path=record[2:])
            )
        else:
            _git_hold("Git workspace status record is unsupported", "GIT_STATUS_EVIDENCE_INVALID")
    return tuple(changes)


def parse_name_status(output: bytes) -> tuple[ChangedPath, ...]:
    fields = output.split(b"\x00")
    if fields and fields[-1] == b"":
        fields.pop()
    changes: list[ChangedPath] = []
    index = 0
    while index < len(fields):
        status = fields[index]
        index += 1
        if not status or not fields:
            _git_hold("Git name-status evidence is malformed", "GIT_DIFF_EVIDENCE_INVALID")
        code = status[:1]
        if code in (b"R", b"C"):
            if index + 1 >= len(fields):
                _git_hold("Git rename/copy evidence is truncated", "GIT_DIFF_EVIDENCE_INVALID")
            previous = fields[index]
            current = fields[index + 1]
            index += 2
            if not previous or not current:
                _git_hold("Git rename/copy path is empty", "GIT_DIFF_EVIDENCE_INVALID")
            changes.append(
                ChangedPath(
                    kind="renamed" if code == b"R" else "copied",
                    path=current,
                    previous_path=previous,
                )
            )
        else:
            if index >= len(fields):
                _git_hold("Git name-status path is missing", "GIT_DIFF_EVIDENCE_INVALID")
            path = fields[index]
            index += 1
            if not path:
                _git_hold("Git name-status path is empty", "GIT_DIFF_EVIDENCE_INVALID")
            kind = {
                b"A": "added",
                b"D": "deleted",
                b"M": "modified",
                b"T": "type_changed",
                b"U": "unmerged",
            }.get(code)
            if kind is None:
                _git_hold(f"unsupported Git diff status: {_decode_display(status)}", "GIT_DIFF_EVIDENCE_INVALID")
            changes.append(ChangedPath(kind=kind, path=path))
    return tuple(changes)


def parse_merge_tree_output(output: bytes, exit_code: int) -> DraftResult:
    """Parse the verified Git 2.56 NUL format without regex over message prose."""

    if exit_code not in (0, 1):
        _git_hold(f"merge-tree returned unsupported exit status {exit_code}", "GIT_MERGE_TREE_FAILED", next_action="inspect the merge-tree failure before retrying")
    if not output or not output.endswith(b"\x00"):
        _git_hold("merge-tree output is truncated or not NUL-terminated", "GIT_DRAFT_EVIDENCE_INVALID")
    fields = output[:-1].split(b"\x00")
    if len(fields) < 2 or not fields[0]:
        _git_hold("merge-tree output has no result tree", "GIT_DRAFT_EVIDENCE_INVALID")
    try:
        result_tree = _require_oid(
            fields[0].decode("ascii", "replace"), label="merge-tree result tree"
        )
    except SecurityViolation as exc:
        _git_hold("merge-tree result tree identity is malformed", "GIT_DRAFT_EVIDENCE_INVALID", cause=exc)
    index = 1
    stages: list[ConflictStage] = []
    while index < len(fields) and fields[index] != b"":
        stages.append(_parse_conflict_stage(fields[index]))
        index += 1
    if index >= len(fields):
        _git_hold("merge-tree conflict records are not separated from messages", "GIT_DRAFT_EVIDENCE_INVALID")
    index += 1
    messages: list[MergeMessage] = []
    while index < len(fields):
        if fields[index] == b"":
            _git_hold("merge-tree output contains an unexpected empty message record", "GIT_DRAFT_EVIDENCE_INVALID")
        raw_count = fields[index]
        index += 1
        if not raw_count.isdigit():
            _git_hold("merge-tree message path count is not decimal", "GIT_DRAFT_EVIDENCE_INVALID")
        count = int(raw_count)
        if count <= 0 or count > MAX_TREE_ENTRIES:
            _git_hold("merge-tree message path count is outside the supported bound", "GIT_DRAFT_EVIDENCE_INVALID")
        if index + count + 2 > len(fields):
            _git_hold("merge-tree message group is truncated", "GIT_DRAFT_EVIDENCE_INVALID")
        paths = tuple(fields[index : index + count])
        index += count
        raw_type = fields[index]
        raw_text = fields[index + 1]
        index += 2
        if any(not path for path in paths) or not raw_type or not raw_text:
            _git_hold("merge-tree message group contains an empty field", "GIT_DRAFT_EVIDENCE_INVALID")
        messages.append(
            MergeMessage(
                message_type=_decode_display(raw_type),
                paths=paths,
                text=_decode_display(raw_text),
                raw_type=raw_type,
                raw_text=raw_text,
            )
        )
    draft = DraftResult(
        result_tree=result_tree,
        exit_code=exit_code,
        stages=tuple(stages),
        messages=tuple(messages),
    )
    if exit_code == 0 and stages:
        _git_hold("merge-tree reported a clean merge with conflict stage records", "GIT_DRAFT_EVIDENCE_INCONSISTENT")
    if exit_code == 1 and not stages and not any(
        message.raw_type.startswith(b"CONFLICT") for message in messages
    ):
        _git_hold("merge-tree reported a conflict without conflict evidence", "GIT_DRAFT_EVIDENCE_INCONSISTENT")
    return draft


def _parse_conflict_stage(record: bytes) -> ConflictStage:
    metadata, separator, path = record.partition(b"\t")
    parts = metadata.split(b" ")
    if not separator or not path or len(parts) != 3:
        _git_hold("merge-tree conflict stage record is malformed", "GIT_DRAFT_EVIDENCE_INVALID")
    mode_raw, object_raw, stage_raw = parts
    mode = mode_raw.decode("ascii", "replace")
    if mode not in _SUPPORTED_STAGE_MODES:
        _git_hold(f"merge-tree conflict stage mode is unsupported: {mode}", "GIT_OBJECT_TYPE_UNSUPPORTED")
    try:
        stage = int(stage_raw.decode("ascii"))
    except (UnicodeDecodeError, ValueError) as exc:
        _git_hold("merge-tree conflict stage number is not decimal", "GIT_DRAFT_EVIDENCE_INVALID", cause=exc)
    if stage not in (1, 2, 3):
        _git_hold(f"merge-tree conflict stage number is unsupported: {stage}", "GIT_DRAFT_EVIDENCE_INVALID")
    try:
        object_id = _require_oid(
            object_raw.decode("ascii", "replace"), label="conflict stage object"
        )
    except SecurityViolation as exc:
        _git_hold("merge-tree conflict stage object identity is malformed", "GIT_DRAFT_EVIDENCE_INVALID", cause=exc)
    return ConflictStage(path=path, mode=mode, stage=stage, object_id=object_id)


