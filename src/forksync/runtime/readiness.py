"""Distinct bounded readiness stages and trusted command discovery."""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any, Callable, Final

from ..errors import BlockedError, InvalidInputError, SecurityFailure
from ..ids import content_sha256
from ..state.artifacts import ArtifactRecord
from ..state.db import now_ms
from ..state.journal import canonical_json
from ..state.persistence import Persistence
from ..state.repositories import (
    CommandManifestRecord,
    RuntimeInstallationRecord,
    RuntimeProcessObservationRecord,
    TrustObservationRecord,
)
from .http import (
    CommandInfo,
    InfoResponse,
    ModelInfo,
    RuntimeHTTPClient,
    RuntimeServiceUnavailable,
)
from .launch import (
    ProcessObservation,
    RuntimeProcess,
    observe_process,
    verify_trusted_sources,
)
from .registration import (
    DependencyClosure,
    inspect_dependency_closure,
    require_launchable,
)

SHELL_EXPRESSION_RE: Final[re.Pattern[str]] = re.compile(r"!`[^`]+`")
DEFAULT_POLL_SECONDS: Final[float] = 0.1
JSON_PROBE_NAME: Final[str] = "forksync-s01-json-probe"
MARKDOWN_PROBE_NAME: Final[str] = "forksync-s01-markdown-probe"


class ReadinessUnavailable(BlockedError):
    default_code = "RUNTIME_READINESS_UNAVAILABLE"
    default_stage = "runtime"


@dataclass(frozen=True)
class TrustedCommand:
    name: str
    registration_source: str
    source_path: str
    source_hash: str
    template: str
    template_hash: str
    description: str | None
    has_shell_expression: bool
    callback_authorized: bool = False


@dataclass(frozen=True)
class ReadinessStage:
    stage: str
    result: str
    detail: str


@dataclass(frozen=True)
class ReadinessResult:
    installation_identity: dict[str, Any]
    process_observation: ProcessObservation
    info: InfoResponse
    models: tuple[ModelInfo, ...]
    commands: tuple[CommandInfo, ...]
    trusted_commands: tuple[TrustedCommand, ...]
    stages: tuple[ReadinessStage, ...]
    discovery_manifest_hash: str
    process_observation_record: RuntimeProcessObservationRecord | None
    trust_observation_records: tuple[TrustObservationRecord, ...]
    command_manifest_records: tuple[CommandManifestRecord, ...]
    evidence_artifact: ArtifactRecord | None

    def summary(self) -> dict[str, Any]:
        return {
            "stages": [
                {
                    "stage": stage.stage,
                    "result": stage.result,
                    "detail": stage.detail,
                }
                for stage in self.stages
            ],
            "process": {
                "pid": self.process_observation.pid,
                "owner_uid": self.process_observation.owner_uid,
                "process_start": self.process_observation.process_start,
                "executable_realpath": self.process_observation.executable_realpath,
                "bound_address": self.process_observation.bound_address,
            },
            "info": {
                "version": self.info.version,
                "pid": self.info.pid,
                "tls_ca_mode": self.info.tls_ca_mode,
                "urls": list(self.info.urls),
            },
            "models": [
                {
                    "id": model.identifier,
                    "providerID": model.provider_id,
                    "enabled": model.enabled,
                    "variants": list(model.variants),
                }
                for model in self.models
            ],
            "commands": [
                {"name": command.name, "description": command.description}
                for command in self.commands
            ],
            "trusted_commands": [
                {
                    "name": command.name,
                    "registration_source": command.registration_source,
                    "source_path": command.source_path,
                    "source_hash": command.source_hash,
                    "template_hash": command.template_hash,
                    "has_shell_expression": command.has_shell_expression,
                    "callback_authorized": command.callback_authorized,
                }
                for command in self.trusted_commands
            ],
            "discovery_manifest_hash": self.discovery_manifest_hash,
            "process_observation_id": (
                None
                if self.process_observation_record is None
                else self.process_observation_record.observation_id
            ),
            "trust_observation_ids": [
                record.observation_id for record in self.trust_observation_records
            ],
            "command_manifest_ids": [
                record.command_manifest_id
                for record in self.command_manifest_records
            ],
            "evidence_artifact_id": (
                None
                if self.evidence_artifact is None
                else self.evidence_artifact.artifact_id
            ),
        }


def _write_private(path: Path, content: bytes, mode: int = 0o600) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.parent.is_symlink() or path.is_symlink():
        raise SecurityFailure(
            f"trusted projection path contains a symbolic link: {path}",
            code="RUNTIME_PROJECTION_UNTRUSTED",
            stage="runtime",
        )
    path.write_bytes(content)
    os.chmod(path, mode)
    return sha256(content).hexdigest()


def build_trusted_command_projection(
    config_dir: Path | str,
    *,
    extra_document: dict[str, Any] | None = None,
) -> tuple[TrustedCommand, ...]:
    """Project inert command probes plus any controller-owned trusted settings."""

    root = Path(config_dir).expanduser()
    root.mkdir(parents=True, exist_ok=True)
    json_template = "ForkSync S01 inert JSON probe. No action is authorized."
    markdown_template = "ForkSync S01 inert Markdown probe. No action is authorized."
    document: dict[str, Any] = {}
    if extra_document:
        if not isinstance(extra_document, dict):
            raise InvalidInputError(
                "trusted projection document must be an object",
                code="RUNTIME_PROJECTION_DOCUMENT",
                stage="runtime",
            )
        document.update(extra_document)
    commands = dict(document.get("commands") or {})
    commands[JSON_PROBE_NAME] = {
        "template": json_template,
        "description": "ForkSync S01 inert JSON registration probe",
    }
    document["commands"] = commands
    config_path = root / "opencode.json"
    config_hash = _write_private(
        config_path,
        (canonical_json(document) + "\n").encode("utf-8"),
        0o600,
    )
    markdown_path = root / "command" / f"{MARKDOWN_PROBE_NAME}.md"
    markdown_content = (
        "---\n"
        "description: ForkSync S01 inert Markdown registration probe\n"
        "---\n"
        f"{markdown_template}\n"
    )
    markdown_hash = _write_private(
        markdown_path,
        markdown_content.encode("utf-8"),
        0o600,
    )
    return (
        TrustedCommand(
            name=JSON_PROBE_NAME,
            registration_source="config_document",
            source_path=str(config_path),
            source_hash=config_hash,
            template=json_template,
            template_hash=sha256(json_template.encode("utf-8")).hexdigest(),
            description="ForkSync S01 inert JSON registration probe",
            has_shell_expression=bool(SHELL_EXPRESSION_RE.search(json_template)),
        ),
        TrustedCommand(
            name=MARKDOWN_PROBE_NAME,
            registration_source="markdown",
            source_path=str(markdown_path),
            source_hash=markdown_hash,
            template=markdown_template,
            template_hash=sha256(markdown_template.encode("utf-8")).hexdigest(),
            description="ForkSync S01 inert Markdown registration probe",
            has_shell_expression=bool(
                SHELL_EXPRESSION_RE.search(markdown_template)
            ),
        ),
    )


def _deadline(seconds: float) -> float:
    return time.monotonic() + float(seconds)


def _remaining(deadline: float) -> float:
    return deadline - time.monotonic()


def _observe_models_until_ready(
    client: RuntimeHTTPClient,
    *,
    directory: Path,
    deadline: float,
    sleep: Callable[[float], None],
    poll_interval: float,
) -> tuple[tuple[ModelInfo, ...], dict[str, Any]]:
    last_reason = "no response"
    observed_empty = False
    while True:
        remaining = _remaining(deadline)
        if remaining <= 0:
            if observed_empty:
                raise ReadinessUnavailable(
                    "runtime exposed a valid but empty model inventory at the "
                    "bounded deadline; model availability is not established",
                    code="RUNTIME_MODEL_INVENTORY_EMPTY",
                    stage="runtime",
                )
            raise ReadinessUnavailable(
                "runtime model inventory did not become observable before the "
                f"deadline: {last_reason}",
                code="RUNTIME_MODEL_INVENTORY_UNAVAILABLE",
                stage="runtime",
            )
        client.deadline_seconds = max(0.01, remaining)
        try:
            envelope, models = client.models(directory)
        except RuntimeServiceUnavailable as exc:
            last_reason = exc.code
            sleep(min(poll_interval, max(0.0, _remaining(deadline))))
            continue
        if models:
            return models, {
                "location": envelope.directory,
                "count": len(models),
            }
        last_reason = "location-bound inventory is empty"
        observed_empty = True
        sleep(min(poll_interval, max(0.0, _remaining(deadline))))


def _observe_commands_until_ready(
    client: RuntimeHTTPClient,
    *,
    directory: Path,
    required_names: tuple[str, ...],
    deadline: float,
    sleep: Callable[[float], None],
    poll_interval: float,
) -> tuple[tuple[CommandInfo, ...], dict[str, Any]]:
    last_missing = required_names
    while True:
        remaining = _remaining(deadline)
        if remaining <= 0:
            raise ReadinessUnavailable(
                "trusted command registration did not settle before the deadline; "
                f"missing: {', '.join(last_missing) or 'none'}",
                code="RUNTIME_COMMAND_REGISTRATION_MISSING",
                stage="runtime",
                next_action=(
                    "verify the trusted command projection and the runtime's "
                    "command registration source"
                ),
            )
        client.deadline_seconds = max(0.01, remaining)
        try:
            envelope, commands = client.commands(directory)
        except RuntimeServiceUnavailable:
            sleep(min(poll_interval, max(0.0, _remaining(deadline))))
            continue
        names = {command.name for command in commands}
        missing = tuple(name for name in required_names if name not in names)
        if not missing:
            return commands, {
                "location": envelope.directory,
                "names": sorted(names),
            }
        last_missing = missing
        sleep(min(poll_interval, max(0.0, _remaining(deadline))))
        if _remaining(deadline) <= 0:
            raise ReadinessUnavailable(
                "trusted command registration is missing after the bounded "
                f"deadline: {', '.join(last_missing)}",
                code="RUNTIME_COMMAND_REGISTRATION_MISSING",
                stage="runtime",
            )


def _discovery_manifest_hash(
    trusted_commands: tuple[TrustedCommand, ...],
    info: InfoResponse,
    models: tuple[ModelInfo, ...],
) -> str:
    document = {
        "runtime_version": info.version,
        "tls_ca_mode": info.tls_ca_mode,
        "models": sorted(model.identifier for model in models),
        "command_sources": [
            {
                "name": command.name,
                "registration_source": command.registration_source,
                "source_path": command.source_path,
                "source_hash": command.source_hash,
                "template_hash": command.template_hash,
                "has_shell_expression": command.has_shell_expression,
                "callback_authorized": command.callback_authorized,
            }
            for command in trusted_commands
        ],
    }
    return content_sha256(canonical_json(document).encode("utf-8"))


def await_readiness(
    *,
    registration: RuntimeInstallationRecord,
    executable: Path | str,
    process: RuntimeProcess,
    client: RuntimeHTTPClient,
    expected_directory: Path | str,
    trusted_commands: tuple[TrustedCommand, ...],
    expected_version: str | None = None,
    persistence: Persistence | None = None,
    execution_profile_id: str | None = None,
    run_id: str | None = None,
    deadline_seconds: float = 60.0,
    poll_interval: float = DEFAULT_POLL_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> ReadinessResult:
    """Execute the readiness sequence, keeping every stage distinct."""

    if expected_version is not None and expected_version != registration.version:
        raise ReadinessUnavailable(
            "caller supplied a runtime version different from the approved "
            "registration",
            code="RUNTIME_VERSION_MISMATCH",
            stage="runtime",
        )
    if not registration.version:
        raise InvalidInputError(
            "approved runtime version is required",
            code="RUNTIME_VERSION_REQUIRED",
            stage="runtime",
        )
    if not trusted_commands:
        raise InvalidInputError(
            "at least one trusted command probe is required",
            code="RUNTIME_COMMAND_PROBES",
            stage="runtime",
        )
    required_names = tuple(command.name for command in trusted_commands)
    if len(set(required_names)) != len(required_names):
        raise InvalidInputError(
            "trusted command probe names must be unique",
            code="RUNTIME_COMMAND_PROBES",
            stage="runtime",
        )
    if getattr(client, "port", None) != process.port:
        raise SecurityFailure(
            "HTTP client is not bound to the owned process port",
            code="RUNTIME_ENDPOINT_UNTRUSTED",
            stage="runtime",
        )
    if getattr(client, "host", "127.0.0.1") != "127.0.0.1":
        raise SecurityFailure(
            "HTTP client is not bound to literal loopback",
            code="RUNTIME_ENDPOINT_UNTRUSTED",
            stage="runtime",
        )
    trusted_sources = tuple(
        (command.source_path, command.source_hash)
        for command in trusted_commands
    )
    verify_trusted_sources(trusted_sources)
    directory = Path(expected_directory).expanduser().resolve(strict=False)
    stages: list[ReadinessStage] = []
    deadline = _deadline(deadline_seconds)

    if _remaining(deadline) <= 0:
        raise ReadinessUnavailable(
            "readiness deadline expired before the installation stage",
            code="RUNTIME_READINESS_DEADLINE",
            stage="runtime",
        )
    closure = inspect_dependency_closure(executable)
    require_launchable(
        registration,
        executable=executable,
        closure=closure,
    )
    if closure.closure_hash != registration.dependency_closure_hash:
        raise SecurityFailure(
            "runtime closure does not match the approved registration",
            code="RUNTIME_CLOSURE_CHANGED",
            stage="runtime",
        )
    stages.append(
        ReadinessStage(
            "installation",
            "pass",
            f"closure {closure.closure_hash}",
        )
    )

    current = observe_process(process.pid, port=process.port)
    if current.process_start != process.observation.process_start:
        raise SecurityFailure(
            "owned process start identity changed before readiness",
            code="RUNTIME_PROCESS_MISMATCH",
            stage="runtime",
        )
    if current.owner_uid != registration.owner_uid:
        raise SecurityFailure(
            "owned process owner UID does not match the registration",
            code="RUNTIME_PROCESS_OWNER_MISMATCH",
            stage="runtime",
        )
    if (
        current.executable_realpath
        != process.observation.executable_realpath
    ):
        raise SecurityFailure(
            "owned process executable changed before readiness",
            code="RUNTIME_PROCESS_EXECUTABLE_MISMATCH",
            stage="runtime",
        )
    if current.bound_address != f"127.0.0.1:{process.port}":
        raise SecurityFailure(
            "owned process is not listening on the exact loopback endpoint",
            code="RUNTIME_PROCESS_LISTENER_MISMATCH",
            stage="runtime",
        )
    stages.append(
        ReadinessStage(
            "process",
            "pass",
            f"pid {current.pid} listening on {current.bound_address}",
        )
    )

    client.deadline_seconds = max(0.01, _remaining(deadline))
    auth_status = client.auth_rejection_status()
    if auth_status not in (401, 403):
        raise SecurityFailure(
            "wrong-password probe was not rejected",
            code="RUNTIME_AUTH_NOT_ENFORCED",
            stage="runtime",
        )
    client.deadline_seconds = max(0.01, _remaining(deadline))
    info = client.info()
    if info.pid != process.pid:
        raise SecurityFailure(
            "authenticated /api/info PID does not match the owned process",
            code="RUNTIME_INFO_PID_MISMATCH",
            stage="runtime",
        )
    if info.version != registration.version:
        raise ReadinessUnavailable(
            "authenticated runtime version does not match the registered version",
            code="RUNTIME_VERSION_MISMATCH",
            stage="runtime",
        )
    if info.tls_ca_mode != "bundled":
        raise SecurityFailure(
            "runtime process does not attest bundled TLS CA mode",
            code="RUNTIME_CA_ATTESTATION",
            stage="runtime",
        )
    stages.append(
        ReadinessStage(
            "authenticated_info",
            "pass",
            f"pid {info.pid} version {info.version} tlsCaMode "
            f"{info.tls_ca_mode}; wrong password rejected with {auth_status}",
        )
    )

    models, model_evidence = _observe_models_until_ready(
        client,
        directory=directory,
        deadline=deadline,
        sleep=sleep,
        poll_interval=poll_interval,
    )
    stages.append(
        ReadinessStage(
            "plugin_model",
            "pass",
            f"{len(models)} location-bound model record(s) observed; plugin "
            "settlement is established only by trusted probe registration",
        )
    )

    commands, command_evidence = _observe_commands_until_ready(
        client,
        directory=directory,
        required_names=required_names,
        deadline=deadline,
        sleep=sleep,
        poll_interval=poll_interval,
    )
    stages.append(
        ReadinessStage(
            "command_registration",
            "pass",
            "trusted probe names observed: " + ", ".join(required_names),
        )
    )

    if _remaining(deadline) <= 0:
        raise ReadinessUnavailable(
            "readiness deadline expired before successful evidence persistence",
            code="RUNTIME_READINESS_DEADLINE",
            stage="runtime",
        )
    final_closure = inspect_dependency_closure(executable)
    if final_closure.closure_hash != registration.dependency_closure_hash:
        raise SecurityFailure(
            "runtime executable or dependency closure changed during readiness",
            code="RUNTIME_CLOSURE_CHANGED",
            stage="runtime",
        )
    require_launchable(
        registration,
        executable=executable,
        closure=final_closure,
    )
    final_process = observe_process(process.pid, port=process.port)
    if (
        final_process.process_start != process.observation.process_start
        or final_process.owner_uid != registration.owner_uid
        or final_process.executable_realpath
        != process.observation.executable_realpath
        or final_process.bound_address != f"127.0.0.1:{process.port}"
    ):
        raise SecurityFailure(
            "owned process identity changed during readiness",
            code="RUNTIME_PROCESS_MISMATCH",
            stage="runtime",
        )
    verify_trusted_sources(trusted_sources)

    manifest_hash = _discovery_manifest_hash(
        trusted_commands, info, models
    )
    evidence_document = {
        "stages": [
            {
                "stage": stage.stage,
                "result": stage.result,
                "detail": stage.detail,
            }
            for stage in stages
        ],
        "process": {
            "pid": final_process.pid,
            "owner_uid": final_process.owner_uid,
            "process_start": final_process.process_start,
            "executable_realpath": final_process.executable_realpath,
            "bound_address": final_process.bound_address,
        },
        "info": {
            "version": info.version,
            "pid": info.pid,
            "tls_ca_mode": info.tls_ca_mode,
        },
        "models": model_evidence,
        "commands": command_evidence,
        "trusted_sources": [
            {"path": path, "sha256": digest}
            for path, digest in verify_trusted_sources(trusted_sources)
        ],
        "discovery_manifest_hash": manifest_hash,
        "auth_rejection_status": auth_status,
    }
    evidence: ArtifactRecord | None = None
    process_record: RuntimeProcessObservationRecord | None = None
    trust_records: list[TrustObservationRecord] = []
    command_records: list[CommandManifestRecord] = []
    if persistence is not None:
        repositories = persistence.repositories
        evidence = persistence.artifacts.put_bytes(
            (canonical_json(evidence_document) + "\n").encode("utf-8"),
            "application/json",
        )
        process_record = repositories.record_runtime_process_observation(
            registration.runtime_id,
            pid=final_process.pid,
            owner_uid=final_process.owner_uid,
            process_start=final_process.process_start,
            executable_realpath=final_process.executable_realpath,
            bound_address=final_process.bound_address,
            tls_ca_mode=info.tls_ca_mode,
            result="pass",
            run_id=run_id,
            evidence_artifact_id=evidence.artifact_id,
        )
        trust_records.append(
            repositories.record_trust_observation(
                registration.runtime_id,
                kind="process_ownership",
                expected=(
                    f"pid {process.pid} owner {registration.owner_uid} "
                    f"realpath {process.observation.executable_realpath}"
                ),
                observed=(
                    f"pid {final_process.pid} owner {final_process.owner_uid} "
                    f"realpath {final_process.executable_realpath}"
                ),
                result="pass",
                process_observation_id=process_record.observation_id,
                run_id=run_id,
                evidence_artifact_id=evidence.artifact_id,
            )
        )
        trust_records.append(
            repositories.record_trust_observation(
                registration.runtime_id,
                kind="tls_ca_attestation",
                expected="bundled",
                observed=info.tls_ca_mode,
                result="pass",
                process_observation_id=process_record.observation_id,
                run_id=run_id,
                evidence_artifact_id=evidence.artifact_id,
            )
        )
        trust_records.append(
            repositories.record_trust_observation(
                registration.runtime_id,
                kind="auth_boundary",
                expected="wrong password rejected",
                observed=str(auth_status),
                result="pass",
                process_observation_id=process_record.observation_id,
                run_id=run_id,
                evidence_artifact_id=evidence.artifact_id,
            )
        )
        trust_records.append(
            repositories.record_trust_observation(
                registration.runtime_id,
                kind="model_inventory",
                expected=(
                    "non-empty location-bound inventory; plugin settlement "
                    "requires trusted probe registration"
                ),
                observed=canonical_json(model_evidence),
                result="pass",
                process_observation_id=process_record.observation_id,
                run_id=run_id,
                evidence_artifact_id=evidence.artifact_id,
            )
        )
        trust_records.append(
            repositories.record_trust_observation(
                registration.runtime_id,
                kind="command_registration",
                expected=", ".join(required_names),
                observed=canonical_json(command_evidence),
                result="pass",
                process_observation_id=process_record.observation_id,
                run_id=run_id,
                evidence_artifact_id=evidence.artifact_id,
            )
        )
        trust_records.append(
            repositories.record_trust_observation(
                registration.runtime_id,
                kind="discovery_manifest",
                expected=registration.dependency_closure_hash,
                observed=manifest_hash,
                result="pass",
                process_observation_id=process_record.observation_id,
                run_id=run_id,
                evidence_artifact_id=evidence.artifact_id,
            )
        )
        if execution_profile_id is None:
            profile = repositories.create_discovery_execution_profile(
                registration.runtime_id
            )
            execution_profile_id = profile.execution_profile_id
        for trusted in trusted_commands:
            command_records.append(
                repositories.record_command_manifest(
                    registration.runtime_id,
                    execution_profile_id,
                    name=trusted.name,
                    registration_source=trusted.registration_source,
                    source_path=trusted.source_path,
                    source_hash=trusted.source_hash,
                    template_hash=trusted.template_hash,
                    has_shell_expression=trusted.has_shell_expression,
                    callback_authorized=trusted.callback_authorized,
                    allowed_roles=(),
                    argument_policy="none",
                    status="discovery_unapproved",
                )
            )

    return ReadinessResult(
        installation_identity={
            "runtime_id": registration.runtime_id,
            "realpath": registration.realpath,
            "sha256": registration.sha256,
            "dependency_closure_hash": final_closure.closure_hash,
            "version": registration.version,
            "source": registration.source,
        },
        process_observation=final_process,
        info=info,
        models=models,
        commands=commands,
        trusted_commands=trusted_commands,
        stages=tuple(stages),
        discovery_manifest_hash=manifest_hash,
        process_observation_record=process_record,
        trust_observation_records=tuple(trust_records),
        command_manifest_records=tuple(command_records),
        evidence_artifact=evidence,
    )
