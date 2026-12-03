from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import stat

from ..errors import SecurityFailure


@dataclass(frozen=True)
class ExecutableIdentity:
    installation_path: str
    realpath: str
    sha256: str
    owner_uid: int
    size: int


def inspect_executable(path, *, maintained_roots, expected_sha256):
    requested = Path(os.path.abspath(Path(path).expanduser()))
    try:
        resolved = requested.resolve(strict=True)
        roots = tuple(
            Path(p).resolve(strict=True)
            for p in maintained_roots
        )
        if not roots or any(
            p.is_relative_to(root)
            for root in roots
            for p in (requested, resolved)
        ):
            raise SecurityFailure(
                "runtime is inside maintained repository",
                code="RUNTIME_PATH_UNTRUSTED",
                stage="runtime",
            )
        with resolved.open("rb") as stream:
            before = os.fstat(stream.fileno())
            if (
                not stat.S_ISREG(before.st_mode)
                or not os.access(resolved, os.X_OK)
            ):
                raise OSError("not an executable regular file")
            digest = sha256()
            for block in iter(
                lambda: stream.read(1024 * 1024), b""
            ):
                digest.update(block)
            after = os.fstat(stream.fileno())

        def stamp(s):
            return (
                s.st_dev, s.st_ino, s.st_size,
                s.st_mtime_ns, s.st_ctime_ns,
                s.st_uid, s.st_mode,
            )

        if (
            stamp(before) != stamp(after)
            or stamp(after) != stamp(resolved.stat())
            or requested.resolve(strict=True) != resolved
            or digest.hexdigest() != expected_sha256
        ):
            raise SecurityFailure(
                "runtime identity changed or hash mismatched",
                code="RUNTIME_IDENTITY_MISMATCH",
                stage="runtime",
            )
    except (OSError, RuntimeError) as exc:
        raise SecurityFailure(
            "runtime executable cannot be verified",
            code="RUNTIME_IDENTITY_UNAVAILABLE",
            stage="runtime",
        ) from exc

    return ExecutableIdentity(
        str(requested), str(resolved),
        digest.hexdigest(), before.st_uid, before.st_size,
    )
