"""Independent runtime registration and bounded dependency-closure identity.

A copied executable is never trusted merely because it is a copy. The closure
manifest records every material adjacent file, content identity, mode, and the
bounded platform linkage observations that were actually available.
"""

from __future__ import annotations

import json
import os
import platform
import secrets
import shutil
import stat
import subprocess
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any, Final

from ..errors import BlockedError, InvalidInputError, SecurityFailure
from ..ids import validate_sha256
from ..state.db import now_ms
from ..state.journal import canonical_json
from ..state.repositories import (
    RUNTIME_APPROVED_STATUS,
    Repositories,
    RuntimeInstallationRecord,
)

MANIFEST_VERSION: Final[int] = 1
PLATFORM_DEPENDENCY_PREFIXES: Final[tuple[str, ...]] = (
    "/usr/lib/",
    "/System/Library/",
    "/System/iOSSupport/",
)
MAX_LINKAGE_DEPTH: Final[int] = 8
MAX_LINKAGE_FILES: Final[int] = 128
PACKAGING_POLICIES: Final[dict[str, dict[str, Any]]] = {
    "bun_compiled": {
        "package_prefix": "@opencode/cli-",
        "source": "packages/cli/script/build.ts",
        "embedded": (
            "application bundle, plugin runtime modules, native PTY/watcher/Iroh "
            "bindings, and the compiled models snapshot"
        ),
        "required_adjacent": ("package.json",),
    },
    "node_sea": {
        "package_prefix": "@opencode/cli-node-",
        "source": "packages/cli/script/build-node.ts",
        "embedded": "seaAssetMap assets, application archive, and compiled bundle",
        "required_adjacent": ("package.json",),
    },
    "synthetic_script": {
        "package_prefix": "",
        "source": "deterministic S01 fixture",
        "embedded": "test fixture only; never valid for the native runtime lane",
        "required_adjacent": ("package.json",),
    },
}
EXECUTABLE_MODE: Final[int] = 0o700
METADATA_MODE: Final[int] = 0o644
COPY_CHUNK: Final[int] = 1024 * 1024
TOOL_TIMEOUT_SECONDS: Final[int] = 15


@dataclass(frozen=True)
class ClosureFile:
    relative_path: str
    sha256: str
    size: int
    mode: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "relative_path": self.relative_path,
            "sha256": self.sha256,
            "size": self.size,
            "mode": self.mode,
        }


@dataclass(frozen=True)
class DependencyClosure:
    root: str
    executable_relative_path: str
    executable_sha256: str
    executable_size: int
    executable_mode: int
    package_metadata: dict[str, Any] | None
    files: tuple[ClosureFile, ...]
    platform_dependencies: tuple[dict[str, Any], ...]
    non_system_dependencies: tuple[dict[str, Any], ...]
    signature: dict[str, Any] | None
    file_description: str | None
    format: str
    document: dict[str, Any]
    canonical_json: str
    closure_hash: str

    @property
    def version(self) -> str | None:
        if self.package_metadata is None:
            return None
        version = self.package_metadata.get("version")
        return version if isinstance(version, str) and version else None


@dataclass(frozen=True)
class CopiedInstallation:
    installation_path: str
    realpath: str
    sha256: str
    version: str
    owner_uid: int
    closure: DependencyClosure


def _stamp(value: os.stat_result) -> tuple[int, ...]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
        value.st_uid,
        value.st_mode,
    )


def hash_file(path: Path) -> tuple[str, int, os.stat_result]:
    digest = sha256()
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise SecurityFailure(
                f"runtime closure member is not a regular file: {path}",
                code="RUNTIME_CLOSURE_NOT_REGULAR",
                stage="runtime",
            )
        for block in iter(lambda: stream.read(COPY_CHUNK), b""):
            digest.update(block)
        after = os.fstat(stream.fileno())
    if _stamp(before) != _stamp(after):
        raise SecurityFailure(
            f"runtime closure member changed while hashing: {path}",
            code="RUNTIME_IDENTITY_MISMATCH",
            stage="runtime",
        )
    return digest.hexdigest(), before.st_size, before


def _safe_relative(value: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute() or ".." in candidate.parts or not candidate.parts:
        raise SecurityFailure(
            f"runtime closure contains an unsafe relative path: {value}",
            code="RUNTIME_CLOSURE_PATH",
            stage="runtime",
        )
    return candidate


def _outside_roots(path: Path, maintained_roots: tuple[Path, ...]) -> None:
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise SecurityFailure(
            f"runtime path cannot be resolved: {path}",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        ) from exc
    for root in maintained_roots:
        try:
            maintained = root.resolve(strict=True)
        except OSError as exc:
            raise SecurityFailure(
                f"maintained root cannot be resolved: {root}",
                code="RUNTIME_IDENTITY_UNAVAILABLE",
                stage="runtime",
            ) from exc
        if path.is_relative_to(root) or resolved.is_relative_to(maintained):
            raise SecurityFailure(
                "runtime launch path is inside a maintained repository",
                code="RUNTIME_PATH_UNTRUSTED",
                stage="runtime",
            )


def _run_tool(argv: list[str]) -> tuple[int, str]:
    try:
        completed = subprocess.run(
            argv,
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=TOOL_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return -1, f"unavailable: {exc}"
    return completed.returncode, completed.stdout.strip()


def executable_format(path: Path) -> str:
    try:
        with path.open("rb") as stream:
            magic = stream.read(4)
    except OSError:
        return "unavailable"
    if magic in {
        b"\xcf\xfa\xed\xfe",
        b"\xce\xfa\xed\xfe",
        b"\xca\xfe\xba\xbe",
        b"\xfe\xed\xfa\xcf",
    }:
        return "mach-o"
    if magic.startswith(b"#!"):
        return "script"
    return "other"


def _linkage_observations(
    executable: Path,
    *,
    root: Path,
    format: str,
    maintained_roots: tuple[Path, ...],
    seen: set[Path] | None = None,
    depth: int = 0,
) -> tuple[
    tuple[dict[str, Any], ...],
    tuple[dict[str, Any], ...],
    tuple[ClosureFile, ...],
    list[str],
]:
    if format != "mach-o":
        return (), (), (), []
    if depth > MAX_LINKAGE_DEPTH:
        return (), (), (), ["dynamic dependency recursion exceeded its bound"]
    seen = set() if seen is None else seen
    resolved_executable = executable.resolve(strict=True)
    if resolved_executable in seen:
        return (), (), (), []
    seen.add(resolved_executable)
    if len(seen) > MAX_LINKAGE_FILES:
        return (), (), (), ["dynamic dependency closure exceeded its file bound"]
    code, output = _run_tool(["/usr/bin/otool", "-L", str(executable)])
    if code != 0:
        return (
            (),
            (),
            (),
            [f"otool -L unavailable with status {code}: {output[:400]}"],
        )
    platform_dependencies: list[dict[str, Any]] = []
    non_system: list[dict[str, Any]] = []
    extra_files: list[ClosureFile] = []
    unresolved: list[str] = []
    root_resolved = root.resolve()
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    for line in lines[1:]:
        reference = line.split(" (compatibility version", 1)[0].strip()
        if not reference:
            continue
        if reference.startswith("@rpath/") or reference.startswith("@loader_path/"):
            unresolved.append(f"unresolved dynamic dependency: {reference}")
            continue
        if any(
            reference.startswith(prefix)
            for prefix in PLATFORM_DEPENDENCY_PREFIXES
        ):
            platform_dependencies.append(
                {"path": reference, "resolution": "platform_shared_cache"}
            )
            continue
        candidate = Path(reference)
        try:
            resolved = candidate.resolve(strict=True)
        except OSError:
            unresolved.append(f"non-system dynamic dependency is absent: {reference}")
            continue
        if any(
            resolved.is_relative_to(maintained.resolve(strict=True))
            for maintained in maintained_roots
        ):
            unresolved.append(
                f"non-system dynamic dependency is inside a maintained repository: "
                f"{reference}"
            )
            continue
        try:
            resolved.relative_to(root_resolved)
        except ValueError:
            unresolved.append(
                f"non-system dynamic dependency is outside the installation: "
                f"{reference}"
            )
            continue
        digest, size, value = hash_file(resolved)
        relative = resolved.relative_to(root_resolved).as_posix()
        extra_files.append(
            ClosureFile(
                relative_path=relative,
                sha256=digest,
                size=size,
                mode=stat.S_IMODE(value.st_mode),
            )
        )
        non_system.append(
            {
                "path": reference,
                "relative_path": relative,
                "sha256": digest,
                "resolution": "bundled",
            }
        )
        nested = _linkage_observations(
            resolved,
            root=root,
            format=executable_format(resolved),
            maintained_roots=maintained_roots,
            seen=seen,
            depth=depth + 1,
        )
        platform_dependencies.extend(nested[0])
        non_system.extend(nested[1])
        extra_files.extend(nested[2])
        unresolved.extend(nested[3])
    return (
        tuple(platform_dependencies),
        tuple(non_system),
        tuple(extra_files),
        unresolved,
    )


def _package_metadata(
    executable: Path,
) -> tuple[dict[str, Any] | None, Path | None]:
    candidates = [executable.parent / "package.json", executable.parent.parent / "package.json"]
    for candidate in candidates:
        if candidate.is_file() and not candidate.is_symlink():
            try:
                payload = json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                return None, candidate
            if isinstance(payload, dict):
                return payload, candidate
    return None, None


def inspect_dependency_closure(
    executable: Path | str,
    *,
    maintained_roots: list[Path | str] | tuple[Path | str, ...] | None = None,
) -> DependencyClosure:
    """Inspect only the executable and its explicitly bounded material closure.

    This is a concrete packaging observation, not a claim of exhaustive
    dependency closure. Unresolved linkage material is a HOLD.
    """

    path = Path(executable).expanduser()
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise SecurityFailure(
            f"runtime executable cannot be resolved: {path}",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        ) from exc
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise SecurityFailure(
            f"runtime executable is missing or not executable: {resolved}",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        )
    roots = tuple(Path(root).expanduser() for root in (maintained_roots or ()))
    package, package_path = _package_metadata(resolved)
    if package_path is not None:
        root = package_path.parent
        if not resolved.is_relative_to(root):
            raise BlockedError(
                "runtime package metadata is outside the installation root",
                code="RUNTIME_CLOSURE_PATH",
                stage="runtime",
            )
    else:
        root = resolved.parent
    executable_relative_path = resolved.relative_to(root).as_posix()
    format = executable_format(resolved)
    digest, size, value = hash_file(resolved)
    platform_dependencies, non_system, linkage_files, unresolved = (
        _linkage_observations(
            resolved,
            root=root,
            format=format,
            maintained_roots=roots,
        )
    )
    if unresolved:
        raise BlockedError(
            "runtime dependency closure contains unresolved material: "
            + "; ".join(unresolved),
            code="RUNTIME_DEPENDENCY_UNRESOLVED",
            stage="runtime",
            next_action="identify and verify every non-system dependency before registration",
        )

    files: list[ClosureFile] = [
        ClosureFile(
            relative_path=executable_relative_path,
            sha256=digest,
            size=size,
            mode=stat.S_IMODE(value.st_mode),
        )
    ]
    if package_path is not None and package is not None:
        package_digest, package_size, package_value = hash_file(package_path)
        files.append(
            ClosureFile(
                relative_path=package_path.relative_to(root).as_posix(),
                sha256=package_digest,
                size=package_size,
                mode=stat.S_IMODE(package_value.st_mode),
            )
        )
    files.extend(linkage_files)

    code, description = _run_tool(["/usr/bin/file", "-b", str(resolved)])
    file_description = description if code == 0 else None
    signature: dict[str, Any] | None = None
    if format == "mach-o":
        code, details = _run_tool(
            ["/usr/bin/codesign", "-dv", "--verbose=4", str(resolved)]
        )
        if code == 0:
            parsed: dict[str, Any] = {}
            for line in details.splitlines():
                if "=" in line:
                    key, item = line.split("=", 1)
                    key = key.strip()
                    item = item.strip()
                    if key in {"Identifier", "Format", "Signature", "CDHash", "TeamIdentifier"}:
                        parsed[key.lower()] = item
            verify_code, _ = _run_tool(
                ["/usr/bin/codesign", "--verify", "--strict", str(resolved)]
            )
            parsed["verify_status"] = verify_code
            signature = parsed

    package_name = (
        None if package is None else package.get("name")
    )
    packaging_policy: dict[str, Any] | None = None
    if format == "script":
        policy_name = "synthetic_script"
        policy = PACKAGING_POLICIES[policy_name]
        packaging_policy = {
            "name": policy_name,
            "source": policy["source"],
            "embedded": policy["embedded"],
            "required_adjacent": list(policy["required_adjacent"]),
            "native_runtime_eligible": False,
        }
    elif isinstance(package_name, str):
        for policy_name in ("bun_compiled", "node_sea"):
            policy = PACKAGING_POLICIES[policy_name]
            if package_name.startswith(str(policy["package_prefix"])):
                packaging_policy = {
                    "name": policy_name,
                    "source": policy["source"],
                    "embedded": policy["embedded"],
                    "required_adjacent": list(policy["required_adjacent"]),
                    "native_runtime_eligible": True,
                }
                break
    if packaging_policy is None:
        raise BlockedError(
            "runtime packaging format is not established for the observed "
            f"package metadata: {package_name!r}",
            code="RUNTIME_PACKAGING_UNKNOWN",
            stage="runtime",
            next_action=(
                "establish the packaging owner and required adjacent material "
                "before executing this executable"
            ),
        )

    document = {
        "manifest_version": MANIFEST_VERSION,
        "platform": platform.system().lower(),
        "format": format,
        "file_description": file_description,
        "executable": {
            "relative_path": executable_relative_path,
            "sha256": digest,
            "size": size,
            "mode": stat.S_IMODE(value.st_mode),
        },
        "files": [item.to_dict() for item in sorted(files, key=lambda item: item.relative_path)],
        "package_metadata": package,
        "packaging": packaging_policy,
        "linkage": {
            "platform_dependencies": list(platform_dependencies),
            "non_system_dependencies": list(non_system),
            "bounded": True,
        },
        "signature": signature,
        "bounded_observation": (
            "executable, package metadata, bundled non-system linkage members, "
            "and macOS platform dylibs resolved by the shared cache"
        ),
    }
    encoded = canonical_json(document)
    return DependencyClosure(
        root=str(root),
        executable_relative_path=executable_relative_path,
        executable_sha256=digest,
        executable_size=size,
        executable_mode=stat.S_IMODE(value.st_mode),
        package_metadata=package,
        files=tuple(sorted(files, key=lambda item: item.relative_path)),
        platform_dependencies=tuple(platform_dependencies),
        non_system_dependencies=tuple(non_system),
        signature=signature,
        file_description=file_description,
        format=format,
        document=document,
        canonical_json=encoded,
        closure_hash=sha256(encoded.encode("utf-8")).hexdigest(),
    )


def verify_closure(closure: DependencyClosure, root: Path | str) -> None:
    installation_root = Path(root).expanduser()
    try:
        resolved_root = installation_root.resolve(strict=True)
    except OSError as exc:
        raise SecurityFailure(
            f"runtime installation root cannot be resolved: {installation_root}",
            code="RUNTIME_CLOSURE_UNAVAILABLE",
            stage="runtime",
        ) from exc
    if installation_root.is_symlink():
        raise SecurityFailure(
            "runtime installation root must not be a symbolic link",
            code="RUNTIME_CLOSURE_SYMLINK",
            stage="runtime",
        )
    observed: list[ClosureFile] = []
    for expected in closure.files:
        relative = _safe_relative(expected.relative_path)
        candidate = resolved_root / relative
        current = candidate
        while current != resolved_root and current != current.parent:
            if current.is_symlink():
                raise SecurityFailure(
                    f"runtime closure path contains a symbolic link: {candidate}",
                    code="RUNTIME_CLOSURE_SYMLINK",
                    stage="runtime",
                )
            current = current.parent
        try:
            candidate.resolve(strict=True).relative_to(resolved_root)
        except (OSError, ValueError) as exc:
            raise SecurityFailure(
                f"runtime closure path escapes the installation: {candidate}",
                code="RUNTIME_CLOSURE_PATH",
                stage="runtime",
            ) from exc
        if not candidate.is_file():
            raise SecurityFailure(
                f"runtime closure member is missing: {candidate}",
                code="RUNTIME_CLOSURE_MISSING",
                stage="runtime",
            )
        digest, size, value = hash_file(candidate)
        mode = stat.S_IMODE(value.st_mode)
        if (digest, size, mode) != (
            expected.sha256,
            expected.size,
            expected.mode,
        ):
            raise SecurityFailure(
                f"runtime closure member identity changed: {candidate}",
                code="RUNTIME_IDENTITY_MISMATCH",
                stage="runtime",
            )
        observed.append(
            ClosureFile(
                relative_path=expected.relative_path,
                sha256=digest,
                size=size,
                mode=mode,
            )
        )
    rebuilt = dict(closure.document)
    rebuilt["files"] = [
        item.to_dict() for item in sorted(observed, key=lambda item: item.relative_path)
    ]
    encoded = canonical_json(rebuilt)
    if sha256(encoded.encode("utf-8")).hexdigest() != closure.closure_hash:
        raise SecurityFailure(
            "runtime dependency closure hash does not match the installation",
            code="RUNTIME_CLOSURE_HASH_MISMATCH",
            stage="runtime",
        )


def _copy_member(source: Path, destination: Path, mode: int) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(
        f".{destination.name}.copy-{secrets.token_hex(8)}"
    )
    try:
        with source.open("rb") as reader, temporary.open("wb") as writer:
            shutil.copyfileobj(reader, writer, COPY_CHUNK)
            writer.flush()
            os.fsync(writer.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink(missing_ok=True)


def verify_installation_owner(root: Path | str, owner_uid: int) -> None:
    resolved = Path(root).resolve(strict=True)
    if resolved.stat().st_uid != owner_uid:
        raise SecurityFailure(
            "runtime installation is not owned by the expected controller user",
            code="RUNTIME_OWNER_MISMATCH",
            stage="runtime",
        )
    for path in resolved.rglob("*"):
        if path.is_symlink():
            raise SecurityFailure(
                f"runtime installation contains a symbolic link: {path}",
                code="RUNTIME_CLOSURE_SYMLINK",
                stage="runtime",
            )
        if path.is_file() and path.stat().st_uid != owner_uid:
            raise SecurityFailure(
                f"runtime installation member has a foreign owner: {path}",
                code="RUNTIME_OWNER_MISMATCH",
                stage="runtime",
            )


def controller_copy_installation(
    source_executable: Path | str,
    *,
    destination: Path | str,
    expected_sha256: str,
    maintained_roots: list[Path | str] | tuple[Path | str, ...],
    expected_version: str | None = None,
) -> CopiedInstallation:
    """Copy an explicitly authorized pinned executable into private state.

    The source path is a copy input only. It is never executed or registered as
    an installation target.
    """

    validate_sha256(expected_sha256)
    source = Path(source_executable).expanduser()
    roots = tuple(Path(root).expanduser() for root in maintained_roots)
    if not roots:
        raise InvalidInputError(
            "at least one maintained root is required",
            code="RUNTIME_MAINTAINED_ROOTS",
            stage="runtime",
        )
    try:
        source_resolved = source.resolve(strict=True)
    except OSError as exc:
        raise SecurityFailure(
            f"authorized copy source cannot be resolved: {source}",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        ) from exc
    digest, _, _ = hash_file(source_resolved)
    if digest != expected_sha256:
        raise SecurityFailure(
            "authorized copy source identity changed before copy",
            code="RUNTIME_SOURCE_HASH_MISMATCH",
            stage="runtime",
        )

    source_closure = inspect_dependency_closure(
        source_resolved, maintained_roots=roots
    )
    if source_closure.executable_sha256 != expected_sha256:
        raise SecurityFailure(
            "copy source closure disagrees with the authorized executable hash",
            code="RUNTIME_CLOSURE_HASH_MISMATCH",
            stage="runtime",
        )
    version = source_closure.version
    if expected_version is not None and version != expected_version:
        raise BlockedError(
            "pinned package metadata version does not match the authorized version",
            code="RUNTIME_VERSION_MISMATCH",
            stage="runtime",
        )
    if version is None:
        raise BlockedError(
            "runtime package metadata does not declare a version",
            code="RUNTIME_VERSION_UNAVAILABLE",
            stage="runtime",
        )

    destination_path = Path(destination).expanduser()
    if destination_path.is_symlink():
        raise SecurityFailure(
            "controller copy destination must not be a symbolic link",
            code="RUNTIME_DESTINATION_UNTRUSTED",
            stage="runtime",
        )
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    _outside_roots(destination_path.parent, roots)
    if destination_path.exists():
        raise SecurityFailure(
            "controller copy destination already exists",
            code="RUNTIME_DESTINATION_EXISTS",
            stage="runtime",
        )

    staging = destination_path.parent / (
        f".{destination_path.name}.staging-{secrets.token_hex(8)}"
    )
    try:
        staging.mkdir(mode=0o700)
        executable_target = staging / source_closure.executable_relative_path
        _copy_member(
            source_resolved,
            executable_target,
            source_closure.executable_mode,
        )
        for expected in source_closure.files:
            if expected.relative_path == source_closure.executable_relative_path:
                continue
            if expected.relative_path == "package.json":
                origin = _package_source(source_resolved)
                if origin is None:
                    raise SecurityFailure(
                        "package metadata disappeared during copy",
                        code="RUNTIME_CLOSURE_MISSING",
                        stage="runtime",
                    )
            else:
                origin = Path(source_closure.root) / expected.relative_path
            _copy_member(origin, staging / expected.relative_path, expected.mode)

        staged_digest, _, _ = hash_file(executable_target)
        if staged_digest != expected_sha256:
            raise SecurityFailure(
                "copied executable bytes do not match the authorized identity",
                code="RUNTIME_IDENTITY_MISMATCH",
                stage="runtime",
            )
        staged_closure = inspect_dependency_closure(
            executable_target, maintained_roots=roots
        )
        if staged_closure.closure_hash != source_closure.closure_hash:
            raise SecurityFailure(
                "copied dependency closure does not match the source closure",
                code="RUNTIME_CLOSURE_HASH_MISMATCH",
                stage="runtime",
            )
        verify_closure(staged_closure, staging)
        for directory in (staging, staging.parent):
            descriptor = os.open(directory, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        os.rename(staging, destination_path)
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)

    final_executable = destination_path / source_closure.executable_relative_path
    final_closure = inspect_dependency_closure(
        final_executable, maintained_roots=roots
    )
    if final_closure.closure_hash != source_closure.closure_hash:
        raise SecurityFailure(
            "published installation closure does not match the authorized closure",
            code="RUNTIME_CLOSURE_HASH_MISMATCH",
            stage="runtime",
        )
    verify_closure(final_closure, destination_path)
    verify_installation_owner(destination_path, os.getuid())
    return CopiedInstallation(
        installation_path=str(destination_path),
        realpath=str(final_executable.resolve(strict=True)),
        sha256=expected_sha256,
        version=version,
        owner_uid=os.getuid(),
        closure=final_closure,
    )


def _package_source(executable: Path) -> Path | None:
    for candidate in (
        executable.parent / "package.json",
        executable.parent.parent / "package.json",
    ):
        if candidate.is_file() and not candidate.is_symlink():
            return candidate
    return None


def write_closure_manifest(closure: DependencyClosure, path: Path | str) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(
        f".{destination.name}.{secrets.token_hex(8)}.tmp"
    )
    try:
        with temporary.open("w", encoding="utf-8") as stream:
            stream.write(closure.canonical_json)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink(missing_ok=True)
    return destination


def classify_runtime(
    record: RuntimeInstallationRecord,
    *,
    executable: Path | str,
    closure: DependencyClosure,
) -> str:
    if (
        record.status != RUNTIME_APPROVED_STATUS
        or record.source is None
        or record.owner_uid is None
        or record.dependency_closure_hash is None
    ):
        return "legacy_unverified"
    try:
        resolved = Path(executable).expanduser().resolve(strict=True)
    except OSError:
        return "missing_executable"
    if record.realpath != str(resolved):
        return "replaced_target"
    if record.sha256 != closure.executable_sha256:
        return "changed_executable"
    if record.dependency_closure_hash != closure.closure_hash:
        return "changed_closure"
    return "unchanged"


def require_launchable(
    record: RuntimeInstallationRecord,
    *,
    executable: Path | str,
    closure: DependencyClosure,
    owner_uid: int | None = None,
) -> str:
    classification = classify_runtime(
        record, executable=executable, closure=closure
    )
    if classification == "legacy_unverified":
        raise BlockedError(
            "runtime installation is an unverified legacy identity record; "
            "explicit re-registration is required before launch",
            code="RUNTIME_LEGACY_IDENTITY_UNVERIFIED",
            stage="runtime",
            next_action="register the approved installation explicitly",
        )
    if classification == "missing_executable":
        raise SecurityFailure(
            "registered runtime executable is missing",
            code="RUNTIME_EXECUTABLE_MISSING",
            stage="runtime",
        )
    if classification == "replaced_target":
        raise SecurityFailure(
            "runtime installation target was replaced; re-registration is required",
            code="RUNTIME_TARGET_REPLACED",
            stage="runtime",
        )
    if classification == "changed_executable":
        raise SecurityFailure(
            "runtime executable changed; re-registration is required",
            code="RUNTIME_EXECUTABLE_CHANGED",
            stage="runtime",
        )
    if classification == "changed_closure":
        raise SecurityFailure(
            "runtime dependency closure changed; re-registration is required",
            code="RUNTIME_CLOSURE_CHANGED",
            stage="runtime",
        )
    expected_owner = os.getuid() if owner_uid is None else owner_uid
    if record.owner_uid != expected_owner:
        raise SecurityFailure(
            "runtime installation owner UID changed",
            code="RUNTIME_OWNER_MISMATCH",
            stage="runtime",
        )
    verify_closure(closure, Path(record.installation_path))
    verify_installation_owner(record.installation_path, expected_owner)
    return classification


def register_independent_installation(
    repositories: Repositories,
    *,
    executable: Path | str,
    maintained_roots: list[Path | str] | tuple[Path | str, ...],
    expected_sha256: str | None = None,
    expected_version: str | None = None,
    owner_uid: int | None = None,
) -> RuntimeInstallationRecord:
    roots = tuple(Path(root).expanduser() for root in maintained_roots)
    if not roots:
        raise InvalidInputError(
            "at least one maintained root is required",
            code="RUNTIME_MAINTAINED_ROOTS",
            stage="runtime",
        )
    path = Path(executable).expanduser()
    _outside_roots(path, roots)
    closure = inspect_dependency_closure(path, maintained_roots=roots)
    if expected_sha256 is not None:
        validate_sha256(expected_sha256)
        if closure.executable_sha256 != expected_sha256:
            raise SecurityFailure(
                "independent installation executable hash mismatched",
                code="RUNTIME_IDENTITY_MISMATCH",
                stage="runtime",
            )
    version = closure.version
    if version is None:
        raise BlockedError(
            "independent installation does not declare a package version",
            code="RUNTIME_VERSION_UNAVAILABLE",
            stage="runtime",
        )
    if expected_version is not None and version != expected_version:
        raise BlockedError(
            "independent installation version does not match the authorized version",
            code="RUNTIME_VERSION_MISMATCH",
            stage="runtime",
        )
    resolved = path.resolve(strict=True)
    verify_closure(closure, closure.root)
    actual_owner = owner_uid if owner_uid is not None else os.getuid()
    verify_installation_owner(resolved.parent, actual_owner)
    return repositories.create_runtime_installation(
        installation_path=closure.root,
        realpath=str(resolved),
        sha256=closure.executable_sha256,
        version=version,
        status=RUNTIME_APPROVED_STATUS,
        dependency_closure_hash=closure.closure_hash,
        source="independent_install",
        owner_uid=actual_owner,
    )


def register_controller_copy(
    repositories: Repositories,
    *,
    source_executable: Path | str,
    destination: Path | str,
    expected_sha256: str,
    maintained_roots: list[Path | str] | tuple[Path | str, ...],
    expected_version: str | None = None,
) -> RuntimeInstallationRecord:
    copied = controller_copy_installation(
        source_executable,
        destination=destination,
        expected_sha256=expected_sha256,
        maintained_roots=maintained_roots,
        expected_version=expected_version,
    )
    return repositories.create_runtime_installation(
        installation_path=copied.installation_path,
        realpath=copied.realpath,
        sha256=copied.sha256,
        version=copied.version,
        status=RUNTIME_APPROVED_STATUS,
        dependency_closure_hash=copied.closure.closure_hash,
        source="controller_copy",
        owner_uid=copied.owner_uid,
    )


def observe_source_identity(
    path: Path | str,
    *,
    maintained_roots: list[Path | str] | tuple[Path | str, ...],
) -> dict[str, Any]:
    """Record an authorized copy input without treating it as an installation."""

    source = Path(path).expanduser()
    digest, size, value = hash_file(source.resolve(strict=True))
    roots = tuple(Path(root).expanduser() for root in maintained_roots)
    inside = any(
        source.resolve(strict=True).is_relative_to(root.resolve(strict=True))
        for root in roots
    )
    return {
        "path": str(source),
        "realpath": str(source.resolve(strict=True)),
        "sha256": digest,
        "size": size,
        "owner_uid": value.st_uid,
        "inside_maintained_root": inside,
        "observed_at": now_ms(),
    }
