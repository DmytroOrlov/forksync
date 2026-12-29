"""Disposable Git repositories for the M2 mechanical gate.

Every repository is created beneath the platform temporary directory and is
never the ForkSync development checkout.  Git configuration and execution
environment are isolated per fixture.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

DEVELOPMENT_ROOT = Path(__file__).resolve().parents[2]
SYSTEM_TEMP_ROOT = Path(tempfile.gettempdir()).resolve()
WEIRD_PATH = b"path with\ttab\nand space.txt"
PATHSPEC_PATH = b"literal[abc]*?.txt"
PATHSPEC_DECOY = b"literalaZZ.txt"


class FixtureContainmentError(ValueError):
    """Raised when a fixture path escapes its disposable root."""


def _is_relative_to(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def _validate_disposable_root(root: Path) -> Path:
    resolved = root.resolve()
    if not _is_relative_to(resolved, SYSTEM_TEMP_ROOT):
        raise FixtureContainmentError(
            f"fixture root is not beneath the system temporary directory: {resolved}"
        )
    if _is_relative_to(resolved, DEVELOPMENT_ROOT):
        raise FixtureContainmentError(
            f"fixture root overlaps the development repository: {resolved}"
        )
    return resolved


class DisposableRepository:
    """One isolated repository plus byte-preserving fixture commands."""

    def __init__(self) -> None:
        self.root = _validate_disposable_root(
            Path(tempfile.mkdtemp(prefix="forksync-m2-"))
        )
        self.path = self.root / "repo"
        self.path.mkdir()
        self._environment = self._fixture_environment()
        self._commit_clock = 1_700_000_000
        self.git("init", "--initial-branch=main")
        self.git("config", "user.name", "ForkSync Fixture")
        self.git("config", "user.email", "fixture@forksync.invalid")

    def _fixture_environment(self) -> dict[str, str]:
        home = self.root / "home"
        config = home / ".config"
        config.mkdir(parents=True, exist_ok=True)
        return {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(home),
            "XDG_CONFIG_HOME": str(config),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_AUTHOR_NAME": "ForkSync Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@forksync.invalid",
            "GIT_COMMITTER_NAME": "ForkSync Fixture",
            "GIT_COMMITTER_EMAIL": "fixture@forksync.invalid",
            "GIT_CEILING_DIRECTORIES": str(self.root),
            "TMPDIR": str(self.root),
            "LC_ALL": "C",
        }

    def git(
        self,
        *arguments: str,
        input_bytes: bytes | None = None,
        check: bool = True,
    ) -> subprocess.CompletedProcess[bytes]:
        completed = subprocess.run(
            ["git", *arguments],
            cwd=self.path,
            env=self._environment,
            input=input_bytes,
            capture_output=True,
            check=False,
        )
        if check and completed.returncode != 0:
            raise AssertionError(
                f"fixture Git failed ({completed.returncode}): {arguments}\n"
                f"stdout={completed.stdout!r}\nstderr={completed.stderr!r}"
            )
        return completed

    def text(self, *arguments: str) -> str:
        return self.git(*arguments).stdout.decode("utf-8", "backslashreplace").strip()

    def write(self, relative: str | bytes, content: bytes) -> None:
        path = self.path / os.fsdecode(relative)
        resolved = path.resolve(strict=False)
        if not _is_relative_to(resolved, self.path):
            raise FixtureContainmentError(f"fixture write escapes repository: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def remove(self, relative: str | bytes) -> None:
        path = self.path / os.fsdecode(relative)
        path.unlink()

    def commit(self, message: str) -> str:
        self.git("add", "--all")
        self._commit_clock += 1
        stamp = f"@{self._commit_clock} +0000"
        environment = dict(self._environment)
        environment["GIT_AUTHOR_DATE"] = stamp
        environment["GIT_COMMITTER_DATE"] = stamp
        completed = subprocess.run(
            ["git", "commit", "-m", message],
            cwd=self.path,
            env=environment,
            capture_output=True,
            check=False,
        )
        if completed.returncode != 0:
            raise AssertionError(
                f"fixture commit failed: {completed.stderr!r}"
            )
        return self.rev_parse("HEAD")

    def switch(self, branch: str, *, create_from: str | None = None) -> None:
        if create_from is None:
            self.git("switch", branch)
        else:
            self.git("switch", "--force-create", branch, create_from)

    def rev_parse(self, revision: str) -> str:
        return self.text("rev-parse", revision)

    def ref_value(self, ref: str) -> str | None:
        completed = self.git("show-ref", "--verify", "--hash", ref, check=False)
        if completed.returncode == 0:
            return completed.stdout.decode("ascii").strip()
        if completed.returncode == 1:
            return None
        raise AssertionError(f"fixture ref observation failed: {completed.stderr!r}")

    def blob_at(self, commit: str, path: str | bytes) -> str:
        output = self.git("ls-tree", "-z", commit, "--", os.fsdecode(path)).stdout
        record = output.split(b"\x00", 1)[0]
        metadata = record.partition(b"\t")[0].split(b" ")
        if len(metadata) != 3:
            raise AssertionError(f"fixture path is absent: {path!r}")
        return metadata[2].decode("ascii")

    def hash_blob(self, content: bytes) -> str:
        return self.git("hash-object", "-w", "--stdin", input_bytes=content).stdout.decode("ascii").strip()

    def gc_prune_now(self) -> None:
        self.git("gc", "--prune=now")

    def object_exists(self, object_id: str) -> bool:
        return self.git("cat-file", "-e", object_id, check=False).returncode == 0

    def close(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def __enter__(self) -> "DisposableRepository":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()


@dataclass(frozen=True)
class MergeFixture:
    repository: DisposableRepository
    base: str
    endpoint_clean: str
    endpoint: str
    endpoint_mid: str
    target: str
    fork: str

    @property
    def original_branch(self) -> str:
        return "main"


def build_merge_fixture() -> MergeFixture:
    """Build a synthetic accepted pair plus clean and conflicted endpoints."""

    repository = DisposableRepository()
    repository.write("clean.txt", b"base clean\n")
    repository.write("conflict.txt", b"base conflict\n")
    repository.write("gone.txt", b"base gone\n")
    repository.write("rename-old.txt", b"base rename content\n")
    repository.write("pure-old.txt", b"pure rename content\n")
    repository.write("binary.bin", b"\x00base binary\n")
    repository.write(WEIRD_PATH, b"base weird\n")
    repository.write(PATHSPEC_PATH, b"literal pathspec base\n")
    repository.write(PATHSPEC_DECOY, b"pathspec decoy untouched\n")
    repository.write("sentinel.txt", b"unrelated sentinel\n")
    base = repository.commit("base")

    repository.switch("endpoint-clean", create_from=base)
    repository.write("clean.txt", b"endpoint clean\n")
    endpoint_clean = repository.commit("clean endpoint")

    repository.switch("endpoint-full", create_from=endpoint_clean)
    repository.write("conflict.txt", b"endpoint conflict\n")
    repository.remove("gone.txt")
    repository.remove("rename-old.txt")
    repository.write("rename-new.txt", b"endpoint rename content\n")
    repository.remove("pure-old.txt")
    repository.write("pure-new.txt", b"pure rename content\n")
    repository.write("binary.bin", b"\x00endpoint binary\n")
    repository.write(WEIRD_PATH, b"endpoint weird\n")
    endpoint = repository.commit("conflicted endpoint")

    repository.switch("endpoint-mid", create_from=endpoint)
    repository.write("mid.txt", b"earlier endpoint only\n")
    endpoint_mid = repository.commit("earlier endpoint in pinned interval")

    repository.switch("target", create_from=endpoint_mid)
    repository.write("target.txt", b"target only\n")
    target = repository.commit("ultimate target")

    repository.switch("fork-source", create_from=base)
    repository.write("conflict.txt", b"fork conflict\n")
    repository.write("gone.txt", b"fork gone modified\n")
    repository.write("rename-old.txt", b"fork rename modified\n")
    repository.write("pure-old.txt", b"fork pure modified\n")
    repository.write("binary.bin", b"\x00fork binary\n")
    repository.write(WEIRD_PATH, b"fork weird\n")
    fork = repository.commit("accepted fork")

    repository.switch("main", create_from=fork)
    if repository.rev_parse("HEAD") != fork:
        raise AssertionError("fixture original branch does not equal accepted fork")
    return MergeFixture(
        repository=repository,
        base=base,
        endpoint_clean=endpoint_clean,
        endpoint=endpoint,
        endpoint_mid=endpoint_mid,
        target=target,
        fork=fork,
    )
