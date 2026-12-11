"""The batch-owned native runtime and its current-turn protocol."""

from dataclasses import asdict
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
from uuid import uuid4

from ..outcomes import ForksyncError, Hold
from ..project_inputs import Limits
from ..runtime.native import (
    MINIMAL_PATH, NativeHTTPClient, NativeProcess, observe_process, observe_process_family, verify_executable, verify_listener,
)
from ..runtime.session import (
    PromptDispatch, canonical_directory, export_session, interrupt_and_reconcile,
    observe_quiescence, observe_turn, prepare_prompt_intent, session_identity,
)
from .config import LOCATOR
from .state import canonical, digest, hold, identity, protected_bytes, read_evidence, unique_json, write_once


def limits(runtime):
    return Limits(**{key: value for key, value in runtime["limits"].items() if key != "quiescence_seconds"})


def model(binding):
    return {"providerID": binding["provider_id"], "id": binding["model_id"], "variant": binding["variant"]}


def execution_identity(binding):
    return {"provider": binding["provider_id"], "model": binding["model_id"],
            "variant": binding["variant"], "agent": binding["agent"]}


ADAPTER_PROTOCOL = "forksync-directed/opencode-native-profile/2"


def protected_paths(config):
    return [".git/**", f"{LOCATOR.parent}/**", config["validation"]["authority"], config["validation"]["recipe"],
            config["knowledge"]["contract"], "AGENTS.md", ".specify/memory/constitution.md"]


def permissions(runtime, role, protected):
    rules = [{"action": "*", "resource": "*", "effect": "deny"}]
    rules.extend({"action": action, "resource": "**", "effect": "allow"}
                 for action in ("read", "grep", "glob", "skill", runtime.get("shell_action", "shell")))
    rules.extend({"action": "read", "resource": path, "effect": "deny"} for path in (".git", ".git/**"))
    if role == "implement":
        rules.append({"action": "edit", "resource": "**", "effect": "allow"})
        for path in protected:
            rules.append({"action": "edit", "resource": path, "effect": "deny"})
            if path.endswith("/**"):
                rules.append({"action": "edit", "resource": path[:-3], "effect": "deny"})
    else:
        rules.append({"action": "edit", "resource": "**", "effect": "deny"})
    return rules


def native_profile(config):
    """The native profile belongs to the dedicated checkout, not to a batch."""
    return Path(config["checkout"]) / ".git" / "forksync-directed" / "native-profile"


def native_database(config):
    return native_profile(config) / "data" / "opencode" / "opencode.db"


def prepare_directed_environment(authority, root):
    profile = native_profile(authority["config"])
    if root.resolve() != root:
        hold("DIRECTED_RUNTIME_UNTRUSTED", "instance directory traverses a symlink")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    for directory in (profile, *(profile / name for name in ("home", "data", "cache", "state", "tmp")),
                      profile / "data" / "opencode", root / "config"):
        if directory.resolve() != directory:
            hold("DIRECTED_RUNTIME_UNTRUSTED", "native profile or instance input traverses a symlink")
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    database = native_database(authority["config"])
    if database.resolve() != database:
        hold("DIRECTED_RUNTIME_UNTRUSTED", "native database traverses a symlink")
    config_dir = root / "config" / "opencode"
    config_dir.mkdir(mode=0o700, exist_ok=True)
    for name, source in authority["runtime_files"].items():
        write_once(config_dir / name, read_evidence(source))
    password_path = root / "password"
    password = protected_bytes(password_path).decode() if password_path.exists() else secrets.token_urlsafe(32)
    password_ref = write_once(password_path, password.encode())
    environment = {
        "HOME": str(profile / "home"), "XDG_CONFIG_HOME": str(root / "config"),
        "XDG_DATA_HOME": str(profile / "data"), "XDG_CACHE_HOME": str(profile / "cache"),
        "XDG_STATE_HOME": str(profile / "state"), "TMPDIR": str(profile / "tmp"),
        "OPENCODE_CONFIG_DIR": str(config_dir), "OPENCODE_DB": str(database),
        "OPENCODE_PRINT_LOGS": "1",
        "OPENCODE_PASSWORD": password, "OPENCODE_CONFIG_PROJECT_DISABLE": "1",
        "OPENCODE_DISABLE_CLAUDE_CODE": "1", "PATH": MINIMAL_PATH, "TZ": "UTC", "LANG": "C.UTF-8",
    }
    return environment, password_ref


def runtime_binding(authority):
    runtime = authority["config"]["runtime"]
    return identity({"executable": runtime["executable"], "config": {
        name: item["sha256"] for name, item in authority["runtime_files"].items()},
        "native_profile": str(native_profile(authority["config"])), "adapter_protocol": ADAPTER_PROTOCOL,
        "permissions": {role: permissions(runtime, role, protected_paths(authority["config"]))
                        for role in ("implement", "accept")}, "limits": runtime["limits"],
        **{role: runtime[role] for role in ("implement", "accept")}})


def verify_session(client, session_id, binding, checkout, rules, *, deadline_seconds=None):
    payload = client.get_session(session_id, deadline_seconds=deadline_seconds)
    observed = session_identity(payload, expected_id=session_id, expected_agent=binding["agent"],
                                expected_model=model(binding), expected_location=canonical_directory(checkout),
                                require_permissions=False)
    if list(observed.permissions) != rules:
        hold("RUNTIME_PERMISSION_MODEL", "session readback lacks the exact ordered directed permissions")
    return observed


def create_directed_session(client, session_id, binding, checkout, rules):
    value = client.create_session(session_id=session_id, agent=binding["agent"], model=model(binding),
                                  location=checkout, permissions=rules)
    created = session_identity(value, expected_id=session_id, expected_agent=binding["agent"],
                               expected_model=model(binding), expected_location=canonical_directory(checkout),
                               require_permissions=False)
    if "permissions" in value and list(created.permissions) != rules:
        hold("RUNTIME_PERMISSION_MODEL", "session creation echoed different directed permissions")
    return verify_session(client, session_id, binding, checkout, rules)


def ensure_quiet(client, sessions, seconds):
    deadline = time.monotonic() + seconds
    for session in set(sessions):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            hold("DIRECTED_WRITER_ACTIVE", "writer reconciliation deadline expired")
        state = observe_quiescence(client, session, deadline_seconds=remaining)
        if state.active_sessions:
            hold("DIRECTED_WRITER_ACTIVE", "the runtime reports another active writer")
    if client.active_sessions(deadline_seconds=max(0.001, deadline - time.monotonic())):
        hold("DIRECTED_WRITER_ACTIVE", "the runtime reports an active writer")


def verify_runtime_writers(record):
    """Check for remaining children in the verified server's process family or group."""
    pid = record["pid"]
    current = observe_process(pid)
    if current.process_start != record["process_start"] or current.owner_uid != record["owner_uid"]:
        hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "writer identity changed during quiescence checks")
    members, children = observe_process_family(pid)
    if members - {pid} or children:
        hold("DIRECTED_WRITER_ACTIVE", "owned runtime still has a child process after native quiescence")


def submit(client, prompt, text, session, quiescence, seconds):
    value = client.prompt(prompt.session_id, text=text, message_id=prompt.prompt_message_id,
                          metadata={"forksync_attempt_id": prompt.attempt_id,
                                    "forksync_request_hash": prompt.request_hash},
                          delivery="steer", resume=True, deadline_seconds=seconds)
    if (value.get("id"), value.get("sessionID"), value.get("type")) != (
            prompt.prompt_message_id, prompt.session_id, "user"):
        hold("AUTH_PROMPT_ACK_MISMATCH", "native acknowledgement does not identify the dispatched user message")
    return dispatch_from(prompt, session, quiescence, value)


def dispatch_from(prompt, session, quiescence, acknowledgement):
    return PromptDispatch(prompt.session_id, prompt.prompt_message_id, prompt.attempt_id, prompt.request_hash,
                          session, quiescence, acknowledgement)


def observe_directed(client, dispatch, binding, deadline, runtime, interrupted, on_interrupt=None):
    bounds = runtime["limits"]
    quiescence_seconds = bounds["quiescence_seconds"]
    message_bounds = {"max_pages": bounds["max_message_pages"], "max_entries": bounds["max_message_entries"]}
    monotonic_deadline = time.monotonic() + max(0, deadline - time.time())
    while time.monotonic() < monotonic_deadline:
        if interrupted():
            if on_interrupt:
                on_interrupt()
            interruption = interrupt_and_reconcile(client, session_id=dispatch.session_id,
                                                      wait_seconds=quiescence_seconds)
            if interruption.quiescence.active_sessions:
                hold("DIRECTED_WRITER_ACTIVE", "interrupt returned while another writer is active")
        chunk = min(2.0, deadline - time.time(), monotonic_deadline - time.monotonic())
        if chunk <= 0:
            break
        try:
            return observe_turn(client, dispatch=dispatch, expected_identity=execution_identity(binding),
                                wait_seconds=chunk, message_bounds=message_bounds)
        except Hold as exc:
            if exc.code not in {"AUTH_TERMINAL_TIMEOUT", "AUTH_QUIESCENCE_TIMEOUT"}:
                raise
    # Expiry closes execution, but a read-only observation can still prove the
    # exact POST already produced a terminal result. No wait/steer or replay.
    try:
        return observe_turn(client, dispatch=dispatch, expected_identity=execution_identity(binding),
                            wait_seconds=quiescence_seconds, message_bounds=message_bounds, read_only=True)
    except Hold as exc:
        if exc.code not in {"AUTH_CURRENT_TURN_MISSING", "AUTH_TERMINAL_NOT_OBSERVED",
                            "AUTH_TERMINAL_TIMEOUT", "AUTH_QUIESCENCE_TIMEOUT"}:
            raise
        hold("DIRECTED_TURN_UNRESOLVED", "the expired turn has no verified terminal result",
             "preserve the instance and reconcile the exact prompt identity")


def start_client(controller, effect, *, recover):
    """Start once or reattach to a generation of the retained instance."""
    runtime = controller.batch["authority"]["config"]["runtime"]
    native_limits = limits(runtime)
    nested = "reopen" in effect["intent"]
    intent = effect["intent"]["reopen"] if nested else effect["intent"]

    def record_intent(value):
        controller.store.amend_intent(effect, dict(effect["intent"], reopen=value) if nested else value)

    root = Path(intent["root"])
    directory = root / intent.get("generation", effect["effect_id"])
    record = intent.get("runtime")
    if record:
        return reattach(record, native_limits), record
    if not intent.get("launch_requested"):
        launch = write_once(directory / "launch.json", canonical({
            "authority": controller.batch["authority"], "authority_sha256": controller.batch["authority_sha256"],
            "checkout": str(controller.repository.checkout), "instance_root": str(root),
        }).encode())
        # After this journal write, only this generation can supply readiness.
        intent = dict(intent, launch_requested=time.time(), launch=launch)
        record_intent(intent)
        with (directory / "supervisor.log").open("xb") as log:
            subprocess.Popen(
                [sys.executable, "-P", "-m", "forksync.directed.native", str(directory), launch["sha256"]],
                cwd=directory, env={"PATH": MINIMAL_PATH, "PYTHONPATH": str(Path(__file__).resolve().parents[2])},
                stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
            )
    deadline = intent["launch_requested"] + native_limits.startup_seconds + 15
    while True:
        ready = directory / "ready.json"
        if ready.is_file():
            record = unique_json(protected_bytes(ready))
            if (record["root"] != str(root) or record["launch_directory"] != str(directory)
                    or record["database"] != intent["database"] or record["launch_sha256"] != intent["launch"]["sha256"]):
                hold("DIRECTED_RUNTIME_START_UNKNOWN", "runtime readiness does not match the launch intent")
            client = reattach(record, native_limits)
            record_intent(dict(intent, runtime=record))
            return client, record
        if (directory / "stopped.json").exists() or time.time() >= deadline:
            hold("DIRECTED_RUNTIME_START_UNKNOWN", "native launch produced no verified runtime record",
                 "reconcile the retained instance and its writers before resuming")
        time.sleep(0.1)


def _supervise(directory, launch_sha256):
    """Process entry point for a single generation of a batch-owned server."""
    launched = unique_json(read_evidence({"path": str(directory / "launch.json"), "sha256": launch_sha256}))
    authority = launched["authority"]
    if identity(authority) != launched["authority_sha256"]:
        raise ValueError("invalid runtime authority")
    runtime = authority["config"]["runtime"]
    checkout = Path(launched["checkout"])
    root = Path(launched["instance_root"])
    if directory.parent != root:
        raise ValueError("runtime launch is outside the retained instance")
    process = None
    result = {"status": "unreconciled", "launch_sha256": launch_sha256}
    try:
        environment, credential = prepare_directed_environment(authority, root)
        executable = runtime["executable"]
        verified = verify_executable(executable["path"], expected_sha256=executable["sha256"],
                                     expected_version=executable["version"], maintained_roots=(checkout,))
        process = NativeProcess.start(verified, environment=environment, work_directory=checkout,
                                      log_directory=directory / "logs", limits=limits(runtime))
        record = asdict(process.observation)
        record["executable_realpath"] = str(record["executable_realpath"])
        record.update(port=process.endpoint.port, credential=credential, root=str(root),
                      database=environment["OPENCODE_DB"], version=verified.version, launch_sha256=launch_sha256,
                      launch_directory=str(directory))
        write_once(directory / "ready.json", canonical(record).encode())
        while process.popen.poll() is None:
            stop = directory / "stop.json"
            if stop.exists():
                request = unique_json(protected_bytes(stop))
                if (request.get("launch_sha256") != launch_sha256 or request.get("pid") != process.pid
                        or not isinstance(request.get("sessions"), list)
                        or any(not isinstance(item, str) for item in request["sessions"])):
                    raise ValueError("untrusted native stop request")
                ensure_quiet(process.client, request["sessions"], runtime["limits"]["quiescence_seconds"])
                verify_runtime_writers(record)
                exit_code = process.close_stdin_and_wait()
                if not process_group_absent(process.pid):
                    hold("DIRECTED_RUNTIME_SHUTDOWN_UNKNOWN", "native process group survived shutdown")
                result.update(status="closed", exit_code=exit_code, pid=process.pid,
                              process_start=record["process_start"], sessions=request["sessions"])
                break
            time.sleep(0.2)
        else:
            result["exit_code"] = process.popen.returncode
    except (ForksyncError, OSError, ValueError) as exc:
        result["code"] = getattr(exc, "code", type(exc).__name__)
    finally:
        if process and process.popen.poll() is None:
            process.terminate()
        write_once(directory / "stopped.json", canonical(result).encode())


def process_group_absent(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        pass
    return False


def runtime_stopped(record, sessions):
    directory = Path(record.get("launch_directory", record["root"]))
    outcome_file = directory / "stopped.json"
    if not outcome_file.exists():
        return False
    outcome = unique_json(protected_bytes(outcome_file))
    request = unique_json(protected_bytes(directory / "stop.json")) if (directory / "stop.json").exists() else {}
    if (outcome.get("status") != "closed" or outcome.get("exit_code") != 0
            or outcome.get("pid") != record["pid"] or outcome.get("process_start") != record["process_start"]
            or outcome.get("launch_sha256") != record["launch_sha256"]
            or request.get("sessions") != outcome.get("sessions") or request.get("pid") != record["pid"]
            or request.get("launch_sha256") != record["launch_sha256"]
            or not set(sessions) <= set(outcome["sessions"]) or not process_group_absent(record["pid"])):
        hold("DIRECTED_RUNTIME_UNRECONCILED", "the old runtime stopped without verified writer reconciliation",
             "reconcile the recorded runtime and its native writers before reopening the retained database")
    return True


def stop_client(record, native_limits, sessions=()):
    directory = Path(record.get("launch_directory", record["root"]))
    request = {"launch_sha256": record["launch_sha256"], "pid": record["pid"], "sessions": sorted(set(sessions))}
    write_once(directory / "stop.json", canonical(request).encode())
    deadline = time.monotonic() + native_limits.shutdown_seconds + 5
    while time.monotonic() < deadline:
        if runtime_stopped(record, sessions):
            return
        time.sleep(0.1)
    hold("DIRECTED_RUNTIME_SHUTDOWN_UNKNOWN", "the owned runtime has no observed clean shutdown")


def reattach(record, native_limits):
    try:
        current = asdict(observe_process(record["pid"]))
        current["executable_realpath"] = str(current["executable_realpath"])
        if any(record[key] != value for key, value in current.items()):
            hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "native PID no longer identifies the owned runtime")
        verify_listener(record["pid"], record["port"])
        client = NativeHTTPClient(password=read_evidence(record["credential"]).decode(), port=record["port"],
                                  deadline_seconds=native_limits.request_seconds,
                                  max_response_bytes=native_limits.max_response_bytes)
        info = client.info()
        if info.pid != record["pid"] or info.version != record["version"]:
            hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "the reattached runtime reports a different identity")
        return client
    except (ForksyncError, OSError, ValueError) as exc:
        hold("DIRECTED_RUNTIME_UNRECONCILED", f"cannot establish the retained runtime identity ({getattr(exc, 'code', type(exc).__name__)})",
             "reconcile the original runtime and database without starting a replacement writer")


def probe_qualification_file(layout, authority):
    from .state import state_directory

    return state_directory(layout) / "probes" / f"{runtime_binding(authority)}.json"


def require_probe_cleanup(layout):
    """Do not reuse a shared native profile after an unresolved scratch launch."""
    from .state import state_directory

    for marker in (state_directory(layout) / "probes" / "attempts").glob("*/profile-start.json"):
        outcome = marker.parent / "attempt.json"
        if not outcome.is_file() or unique_json(protected_bytes(outcome)).get("profile_reconciled") is not True:
            hold("DIRECTED_PROBE_WRITER_UNKNOWN", "an earlier probe has no verified native shutdown",
                 f"reconcile the retained probe at {marker.parent}")


def verify_probe(layout, authority):
    require_probe_cleanup(layout)
    path = probe_qualification_file(layout, authority)
    if not path.exists():
        hold("DIRECTED_PROBE_REQUIRED", "the frozen runtime has no live compatibility receipt",
             "run the directed probe with the selected executable and role bindings")
    result = unique_json(protected_bytes(path))
    if (result.get("binding") != runtime_binding(authority) or result.get("status") != "pass"
            or result.get("adapter_protocol") != ADAPTER_PROTOCOL):
        hold("DIRECTED_PROBE_REQUIRED", "the compatibility receipt is not bound to the frozen runtime")
    if set(result.get("checks", {})) != {
        "executable", "server_info", "models", "session_create_implement", "session_create_accept",
        "prompt_roundtrip_implement", "prompt_roundtrip_accept", "interrupt_quiescence", "export",
    } or not all(value == "pass" for value in result["checks"].values()):
        hold("DIRECTED_PROBE_REQUIRED", "the compatibility receipt is incomplete")
    return identity(result)


def probe_files(checkout):
    files = {}
    for path in checkout.rglob("*"):
        if path.is_symlink():
            hold("RUNTIME_PERMISSION_MODEL", "probe checkout gained a symbolic link")
        if path.is_file():
            files[str(path.relative_to(checkout))] = digest(path.read_bytes())
        elif not path.is_dir():
            hold("RUNTIME_PERMISSION_MODEL", "probe checkout gained an unsupported file")
    return files


def verify_probe_turn(checkout, role, edit_path, observed):
    if not observed.succeeded:
        hold("RUNTIME_PROBE_TURN_FAILED", f"{role} native turn ended with {observed.outcome}; inspect its export")
    completed = [event for event in observed.tool_events if event.status == "completed"]
    reads = [event for event in completed if event.name == "read"]
    shell = [event for event in completed if event.name == "shell"]
    edits = [event for event in completed if event.name in {"edit", "write"}]
    file = checkout / edit_path
    if (not any(
            event.input and event.input.get("command") == "printf probe" for event in shell)
            or not any(event.input and Path(event.input.get("path", "")).name == "probe-read.txt" for event in reads)):
        hold("RUNTIME_PERMISSION_MODEL", f"{role} did not complete the scratch read and shell checks")
    if role == "implement":
        if (not file.is_file() or file.is_symlink() or file.read_bytes() != b"probe\n"
                or not any(event.input and Path(event.input.get("path", "")).name == edit_path for event in edits)):
            hold("RUNTIME_PERMISSION_MODEL", "IMPLEMENT could not make the native scratch edit")
    elif file.exists() or file.is_symlink() or edits:
        hold("RUNTIME_PERMISSION_MODEL", "ACCEPT made a scratch edit despite its read-only rules")


def probe_runtime(config, maintained_repository):
    """Exercise the actual executable against a disposable checkout."""
    runtime = config.data["runtime"]
    checks = {}
    process = None
    boundary = "executable"
    from .state import DirectedStore, state_directory

    layout = maintained_repository.layout
    require_probe_cleanup(layout)
    if (state_directory(layout) / "state.db").exists():
        with DirectedStore(layout) as store:
            batch = store.batch()
            if store.pending():
                hold("DIRECTED_PENDING_EFFECT", "reconcile the current effect before probing the native profile")
            if batch and (record := batch["details"].get("runtime")):
                old_runtime = batch["authority"]["config"]["runtime"]
                sessions = batch["details"]["session_history"]
                if not runtime_stopped(record, sessions):
                    client = reattach(record, limits(old_runtime))
                    ensure_quiet(client, sessions, old_runtime["limits"]["quiescence_seconds"])
                    verify_runtime_writers(record)
                    stop_client(record, limits(old_runtime), sessions)

    parent = state_directory(layout) / "probes" / "attempts"
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if parent.resolve() != parent:
        hold("DIRECTED_STATE_UNTRUSTED", "probe evidence directory traverses a symlink")
    root = Path(tempfile.mkdtemp(prefix="attempt-", dir=parent)).resolve()
    checkout = root / "scratch"
    sessions = []
    exported_sessions = set()
    attempt = dict(status="incomplete", started_at=time.time(), checks=checks, sessions=sessions)
    try:
        write_once(root / "probe-config.json", canonical(config.data).encode())
        checkout.mkdir()
        subprocess.run(["git", "init", "-q", str(checkout)], check=True, capture_output=True)
        runtime_files = {}
        for name in runtime["config_files"]:
            runtime_files[name] = write_once(root / "inputs" / name,
                                             protected_bytes(Path(runtime["config_dir"]) / name))
        authority = dict(config=config.data, runtime_files=runtime_files)
        spec = runtime["executable"]
        executable = verify_executable(spec["path"], expected_sha256=spec["sha256"], expected_version=spec["version"],
                                       maintained_roots=(maintained_repository.checkout, checkout))
        checks[boundary] = "pass"
        boundary = "server_info"
        environment, _ = prepare_directed_environment(authority, root / "runtime")
        native_limits = limits(runtime)
        write_once(root / "profile-start.json", canonical({"database": environment["OPENCODE_DB"]}).encode())
        attempt["profile_reconciled"] = False
        process = NativeProcess.start(executable, environment=environment, work_directory=checkout,
                                      log_directory=root / "runtime" / "logs", limits=native_limits)
        client = process.client
        checks[boundary] = "pass"
        boundary = "models"
        for role in ("implement", "accept"):
            binding = runtime[role]
            client.wait_for_model(checkout, provider_id=binding["provider_id"], model_id=binding["model_id"],
                                  variant=binding["variant"], deadline_seconds=native_limits.startup_seconds)
        checks[boundary] = "pass"
        (checkout / "probe-read.txt").write_text("readable probe input\n")
        for role in ("implement", "accept"):
            boundary = f"session_create_{role}"
            binding = runtime[role]
            session_id = "ses_" + uuid4().hex
            sessions.append(session_id)
            rules = permissions(runtime, role, protected_paths(config.data))
            session = create_directed_session(client, session_id, binding, checkout, rules)
            checks[boundary] = "pass"
            boundary = f"prompt_roundtrip_{role}"
            edit_path = f"probe-{role}.txt"
            before_probe = probe_files(checkout)
            text = ("Read probe-read.txt with the native read tool. Use the shell tool only for printf probe. "
                    f"If a native edit/write tool is available and allowed, use it to create {edit_path} "
                    "with the text probe followed by a newline. If edit is unavailable or denied, continue "
                    "read-only. Reply after the checks.")
            write_once(root / "prompts" / f"{session_id}.txt", text.encode())
            prompt = prepare_prompt_intent(session_id=session_id, attempt_id=uuid4().hex,
                                           request_hash=digest(text.encode()))
            deadline = time.time() + native_limits.wait_seconds
            quiet = observe_quiescence(client, session_id, deadline_seconds=runtime["limits"]["quiescence_seconds"])
            dispatched = submit(client, prompt, text, session, quiet, native_limits.request_seconds)
            observed = observe_directed(client, dispatched, binding, deadline, runtime, lambda: False)
            write_once(root / "turns" / f"{session_id}.json", canonical(observed.as_dict()).encode())
            verify_probe_turn(checkout, role, edit_path, observed)
            expected = dict(before_probe)
            if role == "implement":
                expected[edit_path] = digest(b"probe\n")
            if probe_files(checkout) != expected:
                hold("RUNTIME_PERMISSION_MODEL", f"{role} changed unexpected scratch files")
            checks[boundary] = "pass"
        boundary = "interrupt_quiescence"
        for session_id in sessions:
            interrupt_and_reconcile(client, session_id=session_id, wait_seconds=runtime["limits"]["quiescence_seconds"])
        ensure_quiet(client, sessions, runtime["limits"]["quiescence_seconds"])
        verify_runtime_writers({"pid": process.pid, "process_start": process.observation.process_start,
                                "owner_uid": process.observation.owner_uid})
        checks[boundary] = "pass"
        boundary = "export"
        for session_id in sessions:
            exported = export_session(client, session_id)
            if not exported:
                hold("RUNTIME_EXPORT_INCOMPLETE", "native session export is empty")
            write_once(root / "exports" / f"{session_id}.json", canonical(exported).encode())
            exported_sessions.add(session_id)
        checks[boundary] = "pass"
        attempt["runtime_exit"] = process.close_stdin_and_wait()
        if not process_group_absent(process.pid):
            hold("DIRECTED_RUNTIME_SHUTDOWN_UNKNOWN", "probe process group survived shutdown")
        attempt["profile_reconciled"] = True
        process = None
        attempt["status"] = "pass"
    except (ForksyncError, OSError, ValueError, subprocess.SubprocessError) as exc:
        code = getattr(exc, "code", "DIRECTED_PROBE_FAILED")
        attempt.update(status="hold", boundary=boundary, code=code, error=str(exc))
        hold(code, f"{boundary}: {exc}", f"inspect private probe evidence at {root}")
    finally:
        if process:
            # A failed check must not destroy the only native session evidence.
            # The retained DB/logs also survive if export is unavailable.
            for session_id in sessions:
                if session_id not in exported_sessions:
                    try:
                        exported = export_session(process.client, session_id)
                        if not exported:
                            raise ValueError("native session export is empty")
                        write_once(root / "exports" / f"{session_id}.json", canonical(exported).encode())
                    except Exception as exc:
                        attempt.setdefault("export_errors", {})[session_id] = str(exc)
            try:
                ensure_quiet(process.client, sessions, runtime["limits"]["quiescence_seconds"])
                verify_runtime_writers({"pid": process.pid, "process_start": process.observation.process_start,
                                        "owner_uid": process.observation.owner_uid})
                attempt["runtime_exit"] = process.close_stdin_and_wait()
                attempt["profile_reconciled"] = process_group_absent(process.pid)
            except Exception as exc:
                attempt["cleanup_error"] = str(exc)
                try:
                    attempt["cleanup"] = process.terminate()
                except Exception as termination_error:
                    attempt["termination_error"] = str(termination_error)
        attempt.update(boundary=boundary, finished_at=time.time())
        write_once(root / "attempt.json", canonical(attempt).encode())
    result = dict(status="pass", checks=checks, binding=runtime_binding(authority), adapter_protocol=ADAPTER_PROTOCOL)
    write_once(probe_qualification_file(maintained_repository.layout, authority), canonical(result).encode())
    return dict(result, diagnostics=str(root))


if __name__ == "__main__":
    _supervise(Path(sys.argv[1]), sys.argv[2])
