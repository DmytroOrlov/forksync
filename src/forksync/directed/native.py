"""The batch-owned native runtime and its current-turn protocol."""

from contextlib import closing
from dataclasses import asdict
import os
from pathlib import Path
import re
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote
from uuid import UUID, uuid4

from ..outcomes import ForksyncError, Hold
from ..runtime.native import (
    MINIMAL_PATH, NativeHTTPClient, NativeProcess, observe_process, observe_process_family, verify_executable, verify_listener,
)
from ..runtime.session import (
    PromptDispatch, Quiescence, canonical_directory, export_session, interrupt_and_reconcile,
    observe_quiescence, observe_turn, prepare_prompt_intent, session_identity,
)
from .config import LOCATOR, process_limits as limits, profile_paths
from .pty_writer import PTYBusy, observe_idle_child
from .state import canonical, digest, hold, identity, protected_bytes, read_evidence, unique_json, write_once


_LSOF_FILE_FIELD = re.compile(rb"f(?:[0-9]+|cwd|rtd|txt|mem|mmap|DEL)")


def model(binding):
    return {"providerID": binding["provider_id"], "id": binding["model_id"], "variant": binding["variant"]}


def execution_identity(binding):
    return {"provider": binding["provider_id"], "model": binding["model_id"],
            "variant": binding["variant"], "agent": binding["agent"]}


def protected_paths(config, *, recipe_evolution=True):
    recipe = [] if recipe_evolution else [config["validation"]["recipe"]]
    return [".git/**", f"{LOCATOR.parent}/**", config["validation"]["authority"], *recipe,
            config["knowledge"]["contract"], "AGENTS.md", ".specify/memory/constitution.md"]


def session_key(invocation):
    # Same approved role and model, separate history and permission readback.
    return "clarification" if (invocation.get("recovery") or {}).get("clarification") else invocation["role"]


def permissions(runtime, role, protected):
    rules = [{"action": "*", "resource": "*", "effect": "deny"}]
    if role == "clarification":
        return rules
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


def verify_profile(config):
    profile = config["runtime"]["profile"]
    try:
        profile_paths(profile, Path(config["checkout"]), frozen=profile)
    except (OSError, ValueError, RuntimeError) as exc:
        hold("DIRECTED_PROFILE_CHANGED", str(exc), "restore the selected native profile paths")
    return profile


def lsof_fields(*args, allow_empty=False):
    try:
        result = subprocess.run(["/usr/sbin/lsof", "-nP", *args], capture_output=True,
                                timeout=5, env={"PATH": MINIMAL_PATH, "LANG": "C"})
    except (OSError, subprocess.TimeoutExpired) as exc:
        hold("DIRECTED_DB_OBSERVATION_UNKNOWN", f"lsof failed: {exc}")
    if allow_empty and result.returncode == 1 and not result.stdout and not result.stderr:
        return []
    if result.returncode != 0 or result.stderr or not result.stdout.endswith(b"\n"):
        hold("DIRECTED_DB_OBSERVATION_UNKNOWN",
             f"lsof exit {result.returncode}: {os.fsdecode(result.stderr).strip()}")
    return result.stdout.removesuffix(b"\n").split(b"\n")


def verify_database_binding(database, pid):
    """Require this PID to hold the canonical DB. Other SQLite clients are independent."""
    path = Path(database)
    if path.resolve() != path or not path.is_file():
        hold("DIRECTED_PROFILE_CHANGED", "the selected database is no longer a canonical file")
    fields = lsof_fields("-a", "-p", str(pid), "-Fn", database, allow_empty=True)
    if not fields:
        hold("DIRECTED_DB_NOT_OWNED", "the owned runtime does not hold the selected database")
    if (fields[0] != f"p{pid}".encode()
            or any(not (_LSOF_FILE_FIELD.fullmatch(field)
                        or (field.startswith(b"n") and len(field) > 1 and _LSOF_FILE_FIELD.fullmatch(previous)))
                   for previous, field in zip(fields, fields[1:]))):
        hold("DIRECTED_DB_OBSERVATION_UNKNOWN", "malformed owned process file records")
    if b"n" + os.fsencode(database) not in fields[1:]:
        hold("DIRECTED_DB_NOT_OWNED", "the owned runtime does not hold the exact selected database")


def session_cursors(database, sessions):
    """OpenCode v2 commits each session event and its projection in one transaction.

    Compare these cursors across the last HTTP observations and verified shutdown.
    A read transaction gives all owned sessions one snapshot without reserving the
    user's profile for writing. No provider data or message bodies are read.
    """
    path = Path(database)
    try:
        stat = path.stat()
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            db.execute("BEGIN")
            revisions = {}
            for session in sessions:
                row = db.execute("""
                    SELECT e.seq, (SELECT id FROM session_message
                        WHERE session_id = s.id ORDER BY seq DESC LIMIT 1)
                    FROM session_v2 AS s JOIN event_sequence AS e ON e.aggregate_id = s.id
                    WHERE s.id = ? AND s.time_suspended IS NULL AND s.doorbell = 0 AND s.revert IS NULL
                      AND NOT EXISTS (SELECT 1 FROM session_inbox WHERE session_id = s.id)
                      AND NOT EXISTS (SELECT 1 FROM job WHERE session_id = s.id AND status = 'running')
                """, (session,)).fetchone()
                if not row or type(row[0]) is not int or row[0] < 0:
                    hold("DIRECTED_FINALITY_UNKNOWN", "owned session lacks a settled native event cursor")
                revisions[session] = dict(seq=row[0], last=row[1])
        if path.resolve() != path or not os.path.samestat(stat, path.stat()):
            hold("DIRECTED_FINALITY_UNKNOWN", "native database changed during observation")
        return dict(device=stat.st_dev, inode=stat.st_ino, sessions=revisions)
    except (sqlite3.Error, OSError, ValueError) as exc:
        hold("DIRECTED_FINALITY_UNKNOWN", f"cannot read native session completion ({exc})",
             "verify the selected OpenCode v2 runtime, database and session history before resuming")


def prepare_directed_environment(authority, root):
    profile = verify_profile(authority["config"])
    if root.resolve() != root:
        hold("DIRECTED_RUNTIME_UNTRUSTED", "instance directory traverses a symlink")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    for directory in (root / "config", root / "config" / "opencode", root / "tmp"):
        if directory.resolve() != directory:
            hold("DIRECTED_RUNTIME_UNTRUSTED", "native profile or instance input traverses a symlink")
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    config_dir = root / "config" / "opencode"
    for name, source in authority["runtime_files"].items():
        write_once(config_dir / name, read_evidence(source))
    password_path = root / "password"
    password = protected_bytes(password_path).decode() if password_path.exists() else secrets.token_urlsafe(32)
    password_ref = write_once(password_path, password.encode())
    environment = {
        "HOME": profile["home"], "XDG_CONFIG_HOME": str(root / "config"),
        "XDG_DATA_HOME": profile["xdg_data_home"], "XDG_CACHE_HOME": profile["xdg_cache_home"],
        "XDG_STATE_HOME": profile["xdg_state_home"], "TMPDIR": str(root / "tmp"),
        "OPENCODE_CONFIG_DIR": str(config_dir), "OPENCODE_DB": profile["database"],
        "OPENCODE_PRINT_LOGS": "1",
        # Inspecting a project recipe must not leave bytecode in the candidate checkout.
        "PYTHONDONTWRITEBYTECODE": "1",
        "OPENCODE_PASSWORD": password, "OPENCODE_CONFIG_PROJECT_DISABLE": "1",
        "OPENCODE_DISABLE_CLAUDE_CODE": "1", "PATH": MINIMAL_PATH, "TZ": "UTC", "LANG": "C.UTF-8",
    }
    # An established profile can queue its own daily prompt on local activation.
    # Older batches keep the launch environment they originally approved.
    if authority.get("home_memory") is False:
        environment["OPENCODE_FLAGS"] = "-home_memory"
    return environment, password_ref


def runtime_binding(authority):
    runtime = authority["config"]["runtime"]
    binding = {"executable": runtime["executable"], "config": {
        name: item["sha256"] for name, item in authority["runtime_files"].items()},
        "profile": runtime["profile"], "limits": runtime["limits"]}
    if authority.get("home_memory") is False:
        binding["home_memory"] = False
    return identity(binding)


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


class ObservedWriter(Hold):
    """Positive native activity, distinct from inconclusive process or PTY checks."""

    def __init__(self, message):
        super().__init__(message, code="DIRECTED_WRITER_ACTIVE", stage="directed")


class PendingChildren(ObservedWriter):
    """Live processes that block the next operation until checked again."""

    def __init__(self, message, children):
        super().__init__("Waiting for " + message)
        self.children = children


class ActiveSessions(ObservedWriter):
    """Private service activity, without attributing a checkout write."""

    def __init__(self, sessions):
        super().__init__("the private runtime reports active sessions or running jobs")
        self.sessions = tuple(sorted(sessions))


def block_active(sessions):
    raise ActiveSessions(sessions)


def require_admission(value):
    # Check the underlying observations too. A recorded Boolean alone is
    # insufficient, and a later quiet sample cannot repair a prior POST.
    if canonical(value) != canonical(Quiescence((), 0, 0).as_dict()):
        hold("DIRECTED_ADMISSION_CONFLICT", "the prompt lacks affirmative writer admission",
             "preserve the checkout and original prompt evidence; do not resend or rely on this turn")


def ensure_quiet(client, sessions, seconds, *, peers=(), admitting=False):
    deadline = time.monotonic() + seconds

    def check_active(ids):
        # Never let a wait for the target session discard a simultaneous peer.
        if admitting or any(sid != session for sid in ids):
            raise ActiveSessions(ids)

    for session in set(sessions):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            hold("DIRECTED_WRITER_UNRECONCILED", "deadline expired before session observation")
        observe_quiescence(client, session, deadline_seconds=remaining, on_active=check_active)
        remaining = min(client.deadline_seconds, deadline - time.monotonic())
        if remaining <= 0:
            hold("DIRECTED_WRITER_UNRECONCILED", "deadline expired before the running jobs query")
        if client.running_jobs(session, deadline_seconds=remaining):
            if admitting:
                raise ActiveSessions([session])
            raise ObservedWriter("the owned session or a descendant has running jobs")
    # Observed peers are never added to the owned sessions or interrupted.
    # Disappearing from /active alone cannot exclude surviving background jobs.
    for peer in set(peers).difference(sessions):
        remaining = min(client.deadline_seconds, deadline - time.monotonic())
        if remaining <= 0:
            hold("DIRECTED_WRITER_UNRECONCILED", "deadline expired checking observed jobs")
        if client.running_jobs(peer, deadline_seconds=remaining):
            raise ActiveSessions([peer])
    remaining = min(client.deadline_seconds, deadline - time.monotonic())
    if remaining <= 0:
        hold("DIRECTED_WRITER_UNRECONCILED", "deadline expired before the final session query")
    active = client.active_sessions(deadline_seconds=remaining)
    if active:
        if not isinstance(active, dict):
            raise ObservedWriter("the runtime reports an active writer")
        raise ActiveSessions(active)


def observe_stop_quiescence(client, sessions, seconds):
    """Recheck an already requested stop after a transient read-only failure.

    The supervisor owns the process even if its controller exits. A single
    failed HTTP observation must not immediately enter its teardown path.
    Use the original bounded cleanup window; actual writer conflicts and
    invalid attribution are not transport errors and are not retried.
    """
    deadline = time.monotonic() + seconds
    while True:
        try:
            return ensure_quiet(client, sessions, deadline - time.monotonic())
        except Hold as exc:
            remaining = deadline - time.monotonic()
            if exc.code not in {"RUNTIME_HTTP_FAILED", "RUNTIME_HTTP_DEADLINE"} or remaining <= 0:
                raise
            print(f"Native stop observation unavailable ({exc.code}); rechecking the existing request", flush=True)
            time.sleep(min(0.2, remaining))
            if time.monotonic() >= deadline:
                raise


def check_incomplete_sample(record, sample):
    """Never retry a known mismatch just because another field was unavailable."""
    if sample.pid == record["pid"]:
        if ((sample.info and sample.info[1:] != (record["owner_uid"], record["process_start"]))
                or (sample.path and str(sample.path.resolve()) != record["executable_realpath"])):
            hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "incomplete runtime sample contradicts its recorded identity")
    elif sample.info and sample.info[1] != record["owner_uid"]:
        hold("DIRECTED_WRITER_ACTIVE", f"child PID {sample.pid} has an unexpected owner")


def verify_missing_children(children, helper):
    # A different family snapshot alone cannot prove that a child exited.
    for child in children:
        pid = child["pid"]
        if helper and pid == helper["pid"]:
            if child.get("must_exit") or (child["start"] is not None and child["start"] != helper["process_start"]):
                hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", f"child PID {pid} was reused")
        elif not _gone(pid):
            if child.get("must_exit"):
                raise PendingChildren(f"runtime child PID {pid} and its process group to exit", [child])
            hold("DIRECTED_WRITER_UNRECONCILED", f"cannot verify exit of child PID {pid} and its process group")


def verify_runtime_writers(record, *, profile=None, close_idle=False):
    """Require actual writer quiescence, including the native persistent shell owner.

    An idle detached opencode-pty is a normal owned service, not an active
    writer. Never admit it by process name alone. At owned shutdown, close
    that exact idle helper before allowing the native supervisor to exit.
    """
    if profile is None:
        profile = launch_profile(record)
    pid = record["pid"]
    current = observe_process(pid)
    if (current.process_start != record["process_start"] or current.owner_uid != record["owner_uid"]
            or str(current.executable_realpath) != str(record["executable_realpath"])):
        hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "writer identity changed during quiescence checks")
    verify_listener(pid, record["port"])
    # Do not put a potentially slow lsof call between the child list and
    # the identity read. The child can exit between those two kernel calls.
    verify_database_binding(record["database"], pid)
    members, children = observe_process_family(pid)
    if pid not in members:
        hold("DIRECTED_RUNTIME_UNRECONCILED", "runtime absent from its process group")
    if members != {pid} or len(children) > 1:
        pending = sorted((members - {pid}) | children)
        raise PendingChildren(f"runtime processes {pending} to settle",
                              [{"pid": child, "start": None} for child in pending])
    if children:
        child = next(iter(children))
        helper = observe_process(child)
        try:
            counts = observe_idle_child(record, helper, profile, lsof_fields, close_idle=close_idle)
        except PTYBusy as exc:
            raise ObservedWriter(str(exc)) from exc
        except (OSError, ValueError, KeyError, TypeError) as exc:
            hold("DIRECTED_WRITER_UNRECONCILED",
                 f"native PTY verification failed for child PID {child} ({type(exc).__name__})")
        if counts is None:
            name = Path(helper.executable_realpath).name
            raise PendingChildren(f"runtime child PID {child} ({ascii(name)}) to exit",
                                  [{"pid": child, "start": helper.process_start, "must_exit": True}])
        if observe_process(pid) != current:
            hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "runtime identity changed during native PTY observation")
        verify_database_binding(record["database"], pid)
        return {"pid": child, "process_start": helper.process_start, "inventory": counts, "closed": close_idle}
    return None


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


def interrupt_prompt(controller, effect, *, reconcile=False):
    """Interrupt only the current private session. Journal before each POST."""
    intent = effect["intent"]
    prior = intent.get("stop")
    if (intent.get("interrupted") or prior) and not (reconcile and prior):
        return
    prompt = intent["prompt"]
    session = prompt["session_id"]
    role = intent["invocation"]["role"]
    binding = controller.binding(role)
    record = controller.details["runtime"]
    launch = controller.store.latest_launch(controller.batch["batch_id"])["intent"]
    started = launch.get("reopen", launch)
    if (started.get("runtime") != record or started["binding"] != runtime_binding(controller.authority)
            or session != controller.details["sessions"].get(session_key(intent["invocation"]))
            or session not in controller.details["session_history"]
            or binding != intent["invocation"]["manifest"]["binding"]
            or record["database"] != verify_profile(controller.config)["database"]):
        hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "stop target differs from the batch launch or role")
    rules = permissions(controller.runtime, session_key(intent["invocation"]), controller.protected_paths)

    def authenticate():
        client = reattach(record, limits(controller.runtime))
        verify_session(client, session, binding, controller.repository.checkout, rules)
        return client

    client = authenticate()
    controller.client = client
    controller.progress("Stopping native session | checking jobs")
    stop = prior or dict(generation=identity(record), session=session, requested_at=time.time(), jobs={})
    if stop["generation"] != identity(record) or stop["session"] != session:
        hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "previous stop belongs to a different runtime or session")

    def persist():
        controller.store.amend_intent(effect, dict(effect["intent"], interrupted=True, stop=stop))

    if not prior:
        persist()
        stop["acknowledged"] = client.interrupt(session, resume=False, deadline_seconds=client.deadline_seconds)
        persist()
    # The session may already be idle while its shell job is still running.
    # Only an exact owner or a verified parent chain back to this root is eligible.
    deadline = time.monotonic() + controller.runtime["limits"]["quiescence_seconds"]

    def remaining():
        seconds = min(client.deadline_seconds, deadline - time.monotonic())
        if seconds <= 0:
            hold("DIRECTED_WRITER_UNRECONCILED", "job cancellation deadline expired")
        return seconds

    jobs = client.running_jobs(session, deadline_seconds=remaining())
    for job in jobs:
        job_id, owner = job.get("id"), job.get("sessionID")
        if (not isinstance(job_id, str) or not job_id or job_id in (".", "..")
                or job.get("status") != "running" or not isinstance(owner, str) or not owner
                or sum(row.get("id") == job_id for row in jobs) != 1):
            hold("DIRECTED_JOB_UNVERIFIED", "running job identity or ownership is ambiguous")
        if job_id in stop["jobs"]:
            if stop["jobs"][job_id]["session"] != owner:
                hold("DIRECTED_JOB_UNVERIFIED", "previous stop job changed ownership")
            # A previously posted cancellation, even with a lost acknowledgement,
            # is observed, not replayed. Other verified jobs may still need a stop.
            continue
        client = authenticate()
        ancestor = owner
        seen = set()
        while ancestor != session:
            if not isinstance(ancestor, str) or not ancestor or ancestor in seen:
                hold("DIRECTED_JOB_UNVERIFIED", "job has no verified path to the owned session")
            seen.add(ancestor)
            child = client.get_session(ancestor, deadline_seconds=remaining())
            if child.get("id") != ancestor:
                hold("DIRECTED_JOB_UNVERIFIED", "descendant session identity changed")
            ancestor = child.get("parentID")
        current = client.running_jobs(session, deadline_seconds=remaining())
        matching = [row for row in current if row.get("id") == job_id]
        if not matching:
            continue
        if len(matching) != 1 or matching[0].get("sessionID") != owner or matching[0].get("status") != "running":
            hold("DIRECTED_JOB_UNVERIFIED", "job changed before cancellation")
        stop["jobs"][job_id] = dict(session=owner, requested_at=time.time())
        persist()
        status, _ = client.request("POST", "/api/experimental/job/" + quote(job_id, safe="") + "/cancel",
                                   allowed=(204,), deadline_seconds=remaining())
        stop["jobs"][job_id]["http_status"] = status
        persist()


def observe_directed(client, dispatch, binding, deadline, runtime, interrupted, on_interrupt=None, *,
                     read_only=False, on_wait=None, verify_full_export_afterward=False, on_source=None,
                     on_history=None, on_active=None):
    bounds = runtime["limits"]
    quiescence_seconds = bounds["quiescence_seconds"]
    message_bounds = {"max_pages": bounds["max_message_pages"], "max_entries": bounds["max_message_entries"]}
    if deadline is not None:
        monotonic_deadline = time.monotonic() + max(0, deadline - time.time())
    # A prior interrupt permits only bounded reconciliation, never another wait or interrupt.
    next_notice = time.monotonic()
    transport_deadline = None
    transport_failure = None
    while not read_only:
        if interrupted():
            if on_interrupt:
                on_interrupt()
            break
        chunk = min(2.0, bounds["request_seconds"])
        if deadline is not None:
            chunk = min(chunk, deadline - time.time(), monotonic_deadline - time.monotonic())
            if chunk <= 0:
                break
        if transport_deadline is not None:
            chunk = min(chunk, transport_deadline - time.monotonic())
            if chunk <= 0:
                raise transport_failure
        try:
            return observe_turn(client, dispatch=dispatch, expected_identity=execution_identity(binding),
                                wait_seconds=chunk, message_bounds=message_bounds, strict_wait=True,
                                verify_full_export_afterward=verify_full_export_afterward, on_source=on_source,
                                on_history=on_history, on_active=on_active)
        except Hold as exc:
            if exc.code in {"RUNTIME_HTTP_FAILED", "RUNTIME_HTTP_DEADLINE"}:
                # An admitted turn may survive a short native transport outage.
                # Only observe it again; never dispatch or steer the prompt.
                if transport_deadline is None:
                    transport_deadline = time.monotonic() + quiescence_seconds
                transport_failure = exc
                if interrupted():
                    continue
                progress = getattr(client, "progress", None)
                if progress:
                    progress(f"Native observation unavailable ({exc.code}) | retrying existing turn", periodic=True)
                delay = min(0.2, transport_deadline - time.monotonic())
                if deadline is not None:
                    delay = min(delay, deadline - time.time(), monotonic_deadline - time.monotonic())
                if delay > 0:
                    time.sleep(delay)
                continue
            if exc.code not in {"AUTH_TERMINAL_TIMEOUT", "AUTH_QUIESCENCE_TIMEOUT"}:
                raise
            # A normal pending turn is not a transport failure.
            transport_deadline = transport_failure = None
            if on_wait and not interrupted() and time.monotonic() >= next_notice:
                on_wait()
                next_notice = time.monotonic() + 10
    # After expiry or interruption, a read-only observation can still prove the
    # exact POST already produced a terminal result. No wait/steer or replay.
    try:
        return observe_turn(client, dispatch=dispatch, expected_identity=execution_identity(binding),
                            wait_seconds=min(quiescence_seconds, bounds["request_seconds"]),
                            message_bounds=message_bounds, read_only=True,
                            verify_full_export_afterward=verify_full_export_afterward, on_source=on_source,
                            on_history=on_history, on_active=on_active)
    except Hold as exc:
        if exc.code not in {"AUTH_CURRENT_TURN_MISSING", "AUTH_TERMINAL_NOT_OBSERVED",
                            "AUTH_TERMINAL_TIMEOUT", "AUTH_QUIESCENCE_TIMEOUT"}:
            raise
        hold("DIRECTED_TURN_UNRESOLVED", f"the admitted turn has no verified terminal result ({exc.code})",
             "preserve the instance and reconcile the exact prompt identity")


def start_client(controller, effect, *, recover):
    """Start once or reattach to a generation of the retained instance."""
    authority = controller.batch["authority"]
    runtime = authority["config"]["runtime"]
    native_limits = limits(runtime)
    nested = "reopen" in effect["intent"]
    intent = effect["intent"]["reopen"] if nested else effect["intent"]

    def record_intent(value):
        controller.store.amend_intent(effect, dict(effect["intent"], reopen=value) if nested else value)

    def not_started(outcome):
        if nested:
            # Keep the outer effect and the old generation's files. Only the
            # proved non-launch may be retried with a new generation.
            retry = {key: value for key, value in intent.items() if key not in {"launch", "launch_requested"}}
            record_intent(dict(retry, generation=uuid4().hex))
        else:
            controller.store.complete(controller.batch, effect, outcome, abandoned=True)

    try:
        require_probe_cleanup(controller.repository.layout)
        profile = verify_profile(authority["config"])
        if intent["database"] != profile["database"] or intent["binding"] != runtime_binding(authority):
            hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "runtime intent differs from the frozen launch binding")
    except (ForksyncError, OSError, ValueError) as exc:
        if not intent.get("launch_requested") and not intent.get("runtime"):
            not_started({"status": "not_started", "error": str(exc)})
        raise
    root = Path(intent["root"])
    directory = root / intent.get("generation", effect["effect_id"])

    def attach_ready(record):
        if (record["root"] != str(root) or record["launch_directory"] != str(directory)
                or record["database"] != intent["database"] or record["launch_sha256"] != intent["launch"]["sha256"]):
            hold("DIRECTED_RUNTIME_START_UNKNOWN", "retained readiness differs from the launch intent")
        return reattach(record, native_limits)

    if intent.get("runtime"):
        return attach_ready(intent["runtime"]), intent["runtime"]
    if not intent.get("launch_requested"):
        spawned = False
        try:
            launch = write_once(directory / "launch.json", canonical({
                "authority": authority, "authority_sha256": controller.batch["authority_sha256"],
                "checkout": str(controller.repository.checkout), "instance_root": str(root),
            }).encode())
            with (directory / "supervisor.log").open("xb") as log:
                # After this journal write, only this generation can supply readiness.
                intent = dict(intent, launch_requested=time.time(), launch=launch)
                record_intent(intent)
                controller.check_stop()
                subprocess.Popen(
                    [sys.executable, "-P", "-m", "forksync.directed.native", str(directory), launch["sha256"]],
                    cwd=directory, env={"PATH": MINIMAL_PATH, "PYTHONPATH": str(Path(__file__).resolve().parents[2])},
                    stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
                )
                spawned = True
        except (ForksyncError, OSError, ValueError) as exc:
            if not spawned:
                not_started({"status": "not_started", "error": str(exc)})
            raise
    deadline = intent["launch_requested"] + native_limits.startup_seconds + 15
    while True:
        ready = directory / "ready.json"
        if ready.is_file():
            record = unique_json(protected_bytes(ready))
            client = attach_ready(record)
            record_intent(dict(intent, runtime=record))
            return client, record
        stopped = directory / "stopped.json"
        if stopped.exists():
            outcome = unique_json(protected_bytes(stopped))
            if outcome.get("launch_sha256") == intent["launch"]["sha256"]:
                if outcome.get("status") == "not_started":
                    not_started(outcome)
                hold(outcome.get("code", "DIRECTED_RUNTIME_START_UNKNOWN"),
                     outcome.get("error", "native launch produced no verified runtime record"),
                     f"inspect the retained runtime at {directory}")
        if time.time() >= deadline or stopped.exists():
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
    result = {"status": "not_started", "launch_sha256": launch_sha256}
    try:
        environment, credential = prepare_directed_environment(authority, root)
        executable = runtime["executable"]
        verified = verify_executable(executable["path"], expected_sha256=executable["sha256"],
                                     expected_version=executable["version"], maintained_roots=(checkout,))
        # NativeProcess.start can raise after spawning. From here, only
        # positive runtime observations can reconcile this generation.
        result["status"] = "unreconciled"
        process = NativeProcess.start(verified, environment=environment, work_directory=checkout,
                                      log_directory=directory / "logs", limits=limits(runtime))
        record = asdict(process.observation)
        record["executable_realpath"] = str(record["executable_realpath"])
        record.update(port=process.endpoint.port, credential=credential, root=str(root),
                      database=environment["OPENCODE_DB"], version=verified.version, launch_sha256=launch_sha256,
                      launch_directory=str(directory))
        verify_database_binding(record["database"], process.pid)
        write_once(directory / "ready.json", canonical(record).encode())
        while process.popen.poll() is None:
            stop = directory / "stop.json"
            if stop.exists():
                request = unique_json(protected_bytes(stop))
                if (request.get("launch_sha256") != launch_sha256 or request.get("pid") != process.pid
                        or not isinstance(request.get("sessions"), list)
                        or any(not isinstance(item, str) for item in request["sessions"])):
                    raise ValueError("untrusted native stop request")
                observe_stop_quiescence(process.client, request["sessions"], runtime["limits"]["quiescence_seconds"])
                verify_runtime_writers(record, close_idle=True)
                exit_code = close_owned_runtime(process)
                result.update(status="closed", exit_code=exit_code, pid=process.pid,
                              process_start=record["process_start"], sessions=request["sessions"])
                break
            time.sleep(0.2)
        else:
            result["exit_code"] = process.popen.returncode
    except (ForksyncError, OSError, ValueError) as exc:
        result.update(code=getattr(exc, "code", "DIRECTED_RUNTIME_START_UNKNOWN"), error=str(exc))
    finally:
        if process and process.popen.poll() is None:
            try:
                process.verify_owned()
                result["cleanup"] = process.terminate()
            except (ForksyncError, OSError, ValueError) as exc:
                result["cleanup_error"] = str(exc)
        if process:
            result["exit_code"] = process.popen.poll()
        write_once(directory / "stopped.json", canonical(result).encode())


def process_group_absent(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        pass
    return False


def close_owned_runtime(process):
    process.verify_owned()
    exit_code = process.close_stdin_and_wait()
    if not process_group_absent(process.pid):
        hold("DIRECTED_RUNTIME_SHUTDOWN_UNKNOWN", "native process group survived shutdown")
    return exit_code


def _gone(pid):
    # A recycled PID outside the original group also invalidates stop proof.
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return process_group_absent(pid)
    except PermissionError:
        pass
    return False


def reconcile_legacy_stop(directory, record, sessions, request, outcome):
    """Only the old supervisor's obsolete guard may lead to this cleanup."""
    proof_file = directory / "pre-stop.json"
    # The retained native launcher handles SIGTERM and reports 128 + 15.
    # Keep that actual exit distinct from a direct subprocess signal exit.
    cleanup = outcome.get("cleanup")
    if (set(outcome) != {"status", "launch_sha256", "code", "error", "cleanup", "exit_code"}
            or outcome["status"] != "unreconciled" or outcome["code"] != "DIRECTED_DB_FOREIGN_HOLDER"
            or not isinstance(outcome["error"], str)
            or not re.fullmatch(r"native database or sidecar has other holders: \[[1-9]\d*(?:, [1-9]\d*)*\]", outcome["error"])
            or outcome["launch_sha256"] != record["launch_sha256"] or not proof_file.is_file()
            or not isinstance(cleanup, dict) or cleanup.get("pid") != record["pid"]
            or type(outcome["exit_code"]) is not int or outcome["exit_code"] not in (0, -15, -9, 143)
            or cleanup.get("returncode") != outcome["exit_code"] or not _gone(record["pid"])):
        return False
    proof = unique_json(protected_bytes(proof_file))
    expected = dict(pid=record["pid"], launch_sha256=record["launch_sha256"], sessions=sorted(set(sessions)))
    helper = proof.get("helper")
    if (digest(protected_bytes(directory / "stopped.json")) != identity(outcome)
            or digest(protected_bytes(directory / "stop.json")) != identity(request)
            or request != dict(expected, proof_sha256=identity(proof))
            or proof != dict(request=expected, ready_sha256=identity(record), quiet=True, helper=helper)
            or digest(protected_bytes(directory / "ready.json")) != identity(record)
            or digest(protected_bytes(directory / "launch.json")) != record["launch_sha256"]
            or (helper is not None and (not isinstance(helper, dict) or helper.get("closed") is not True
                or type(helper.get("pid")) is not int or helper["pid"] <= 0 or not helper.get("process_start")
                or not _gone(helper["pid"])))):
        return False
    write_once(directory / "reconciled.json", canonical(dict(
        request=request, stopped_sha256=identity(outcome),
        exit_code=outcome["exit_code"], process_groups_absent=True)).encode())
    return True


def mac_boot():
    """Compare kernel wall time with Darwin uptime including sleep (not mach_absolute_time)."""
    if sys.platform != "darwin":
        hold("DIRECTED_BOOT_UNKNOWN", "reboot recovery requires local macOS boot evidence")
    result = subprocess.run(["/usr/sbin/sysctl", "-n", "kern.boottime", "kern.bootsessionuuid"],
                            capture_output=True, timeout=5, env={"PATH": MINIMAL_PATH, "LANG": "C"})
    match = re.fullmatch(rb"{ sec = ([0-9]+), usec = ([0-9]+) }[^\n]*\n([0-9A-Fa-f-]{36})\n", result.stdout)
    if result.returncode or result.stderr or not match:
        hold("DIRECTED_BOOT_UNKNOWN", "cannot read local kernel boot time and session")
    boot = int(match[1]) + int(match[2]) / 1_000_000
    # Allow two seconds for sampling jitter. Never compare across an unexplained clock step.
    if abs(time.time() - time.clock_gettime(time.CLOCK_MONOTONIC) - boot) > 2:
        hold("DIRECTED_BOOT_UNKNOWN", "kernel boot time disagrees with elapsed time")
    return dict(boot_time=boot, boot_session=str(UUID(match[3].decode())))


def reboot_evidence(controller, effect, record):
    """Bind a verified local boot to the exact runtime generation and pending effect."""
    try:
        boot = mac_boot()
        directory = Path(record["launch_directory"])
        batch = controller.batch
        root = controller.store.root / "inputs" / batch["batch_id"] / "instance"
        launch = controller.store.latest_launch(batch["batch_id"])
        started = launch["intent"].get("reopen", launch["intent"])
        profile = launch_profile(record)
        ready = (directory / "ready.json").stat()
        database = Path(record["database"]).stat()
        if (directory != root / started.get("generation", launch["effect_id"])
                or started["runtime"] != record or started["binding"] != runtime_binding(batch["authority"])
                or (launch["kind"] == "runtime_start" and launch["observed"] != record)
                or started["root"] != str(root) or started["database"] != record["database"]
                or profile != controller.runtime["profile"]
                or started["launch"] != dict(path=str(directory / "launch.json"), sha256=record["launch_sha256"])
                or unique_json(read_evidence(started["launch"])) != dict(
                    authority=batch["authority"], authority_sha256=batch["authority_sha256"],
                    checkout=str(controller.repository.checkout), instance_root=str(root))
                or not record["owner_uid"] == ready.st_uid == database.st_uid == os.getuid()):
            hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "old readiness does not match the local batch launch")
        intent = effect["intent"]
        if not (0 < database.st_birthtime <= launch["created_at"] <= started["launch_requested"]
                <= float(record["process_start"]) <= ready.st_birthtime <= launch["completed_at"]):
            hold("DIRECTED_BOOT_UNKNOWN", "cannot establish the retained launch chronology")
        if (any(os.path.lexists(directory / name) for name in ("pre-stop.json", "stop.json"))
                or record["pid"] <= 1 or not _gone(record["pid"])):
            hold("DIRECTED_RUNTIME_UNRECONCILED", "old PID, process group or shutdown evidence conflicts with reboot")
        stopped = directory / "stopped.json"
        if effect["kind"] == "validation":
            # The supervisor observed an unsolicited exit after both turns
            # finished. Only a later boot proves that detached writers are gone.
            outcome = unique_json(protected_bytes(stopped))
            exit_code = outcome.get("exit_code")
            if (type(exit_code) is not int or outcome != dict(status="unreconciled", exit_code=exit_code,
                                                              launch_sha256=record["launch_sha256"])
                    or not launch["completed_at"] <= effect["created_at"] <= intent["validation_observation"]["created_at"]
                    <= stopped.stat().st_birthtime < boot["boot_time"] - 2):
                hold("DIRECTED_RUNTIME_UNRECONCILED", "runtime exit does not match the pre-boot validation")
            return dict(boot, ready_sha256=identity(record), stopped_sha256=identity(outcome), exit_code=exit_code)

        # Native message timestamps are Unix milliseconds, libproc and journal use seconds.
        dispatch = intent["acknowledgement"]["time"]["created"] / 1000
        if not (launch["completed_at"] <= intent["started_at"] <= effect["created_at"] <= dispatch + .001
                and dispatch + 2 < boot["boot_time"]):
            hold("DIRECTED_BOOT_UNKNOWN", "no verified boot after the retained launch and dispatch")
        if os.path.lexists(stopped):
            hold("DIRECTED_RUNTIME_UNRECONCILED", "shutdown evidence conflicts with prompt reboot recovery")
        return dict(boot, owner_confirmed=True, ready_sha256=identity(record), dispatch=dispatch)
    except (OSError, ValueError, KeyError, TypeError, OverflowError, subprocess.TimeoutExpired):
        hold("DIRECTED_BOOT_UNKNOWN", "local launch, dispatch or kernel evidence unavailable")


def runtime_stopped(record, sessions):
    """Historical shutdown is independent of current SQLite clients."""
    directory = Path(record.get("launch_directory", record["root"]))
    outcome_file = directory / "stopped.json"
    if not outcome_file.exists():
        return False
    outcome = unique_json(protected_bytes(outcome_file))
    request = unique_json(protected_bytes(directory / "stop.json")) if (directory / "stop.json").exists() else {}
    if outcome.get("code") == "DIRECTED_DB_FOREIGN_HOLDER" and reconcile_legacy_stop(
            directory, record, sessions, request, outcome):
        return True
    if (outcome.get("status") != "closed" or outcome.get("exit_code") != 0
            or outcome.get("pid") != record["pid"] or outcome.get("process_start") != record["process_start"]
            or outcome.get("launch_sha256") != record["launch_sha256"]
            or request.get("sessions") != outcome.get("sessions") or request.get("pid") != record["pid"]
            or request.get("launch_sha256") != record["launch_sha256"]
            or not set(sessions) <= set(outcome["sessions"]) or not process_group_absent(record["pid"])):
        hold("DIRECTED_RUNTIME_UNRECONCILED", "the old runtime stopped without verified writer reconciliation",
             f"inspect the retained shutdown evidence at {directory}")
    return True


def stop_client(record, native_limits, sessions=()):
    directory = Path(record.get("launch_directory", record["root"]))
    request = {"launch_sha256": record["launch_sha256"], "pid": record["pid"], "sessions": sorted(set(sessions))}
    if runtime_stopped(record, sessions):
        return
    stop = directory / "stop.json"
    if not stop.exists():
        client = reattach(record, native_limits)
        ensure_quiet(client, sessions, native_limits.shutdown_seconds)
        # Reconcile the actual idle helper before publishing the stop request:
        # a retained supervisor may still run the original strict child gate.
        helper = verify_runtime_writers(record, close_idle=True)
        proof = dict(request=request, ready_sha256=identity(record), quiet=True, helper=helper)
        proof_file = directory / "pre-stop.json"
        if proof_file.exists():
            prior = unique_json(protected_bytes(proof_file))
            if helper is None and prior.get("helper") and _gone(prior["helper"]["pid"]):
                proof["helper"] = prior["helper"]
        write_once(proof_file, canonical(proof).encode())
        request["proof_sha256"] = identity(proof)
    elif (directory / "pre-stop.json").exists():
        request["proof_sha256"] = digest(protected_bytes(directory / "pre-stop.json"))
    write_once(stop, canonical(request).encode())
    deadline = time.monotonic() + native_limits.shutdown_seconds + 5
    while time.monotonic() < deadline:
        if runtime_stopped(record, sessions):
            return
        time.sleep(0.1)
    hold("DIRECTED_RUNTIME_SHUTDOWN_UNKNOWN", "the owned runtime has no observed clean shutdown")


def launch_profile(record):
    directory = Path(record["launch_directory"])
    launch = unique_json(read_evidence({"path": str(directory / "launch.json"), "sha256": record["launch_sha256"]}))
    profile = verify_profile(launch["authority"]["config"])
    if (digest(protected_bytes(directory / "ready.json")) != identity(record)
            or identity(launch["authority"]) != launch["authority_sha256"]
            or record["root"] != launch["instance_root"] or directory.parent != Path(record["root"])
            or record["database"] != profile["database"]
            or record["credential"]["path"] != str(directory.parent / "password")
            or record["version"] != launch["authority"]["config"]["runtime"]["executable"]["version"]):
        hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "native readiness differs from the retained launch")
    return profile


def reattach(record, native_limits):
    try:
        launch_profile(record)
        current = asdict(observe_process(record["pid"]))
        current["executable_realpath"] = str(current["executable_realpath"])
        if any(record[key] != value for key, value in current.items()):
            hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "native PID no longer identifies the owned runtime")
        verify_listener(record["pid"], record["port"])
        client = NativeHTTPClient(password=read_evidence(record["credential"]).decode(), port=record["port"],
                                  deadline_seconds=native_limits.request_seconds,
                                  max_response_bytes=native_limits.max_response_bytes)
        client.export_directory = Path(record["launch_directory"])
        info = client.info()
        if info.pid != record["pid"] or info.version != record["version"]:
            hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "the reattached runtime reports a different identity")
        verify_database_binding(record["database"], record["pid"])
        return client
    except (ForksyncError, OSError, ValueError, KeyError) as exc:
        code = getattr(exc, "code", type(exc).__name__)
        if code.startswith("DIRECTED_DB_") or code == "DIRECTED_PROFILE_CHANGED":
            raise
        hold("DIRECTED_RUNTIME_UNRECONCILED", f"cannot establish the retained runtime identity ({code})",
             f"inspect the retained launch evidence at {record.get('launch_directory', record['root'])}")


def require_probe_cleanup(layout):
    """An unresolved ForkSync scratch launch may still own writers."""
    from .state import state_directory

    for marker in (state_directory(layout) / "probes" / "attempts").glob("*/profile-start.json"):
        outcome = marker.parent / "attempt.json"
        if not outcome.is_file() or unique_json(protected_bytes(outcome)).get("profile_reconciled") is not True:
            hold("DIRECTED_PROBE_WRITER_UNKNOWN", "an earlier probe has no verified native shutdown",
                 f"reconcile the retained probe at {marker.parent}")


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
    return scratch_runtime(config, maintained_repository)


def _scratch_writers(record, runtime, interrupted, *, close_idle=False):
    """Short-lived Git children can still be exiting after native startup."""
    deadline = time.monotonic() + runtime["limits"]["quiescence_seconds"]
    pending = []
    while True:
        try:
            helper = verify_runtime_writers(record, profile=runtime["profile"], close_idle=close_idle)
            verify_missing_children(pending, helper)
            return
        except PendingChildren as exc:
            for child in exc.children:
                if child not in pending:
                    pending.append(child)
            if interrupted() or time.monotonic() + 0.1 >= deadline:
                raise
            time.sleep(0.1)


def scratch_runtime(config, maintained_repository, *, advice=None, evidence=None,
                    interrupted=lambda: False, on_wait=None):
    """Own the same launch, session attribution and shutdown for both scratch operations."""
    runtime = config.data["runtime"]
    roles = ("accept",) if advice else ("implement", "accept")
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
            if batch and batch["next_operation"] != "done" and (record := batch["details"].get("runtime")):
                old_runtime = batch["authority"]["config"]["runtime"]
                if "profile" not in old_runtime:
                    hold("DIRECTED_PROFILE_BINDING_MISSING", "the retained runtime predates explicit native profile binding",
                         "reconcile its recorded writers before probing the selected profile")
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
    if advice:
        attempt["purpose"] = "endpoint recommendation"
    try:
        write_once(root / "probe-config.json", canonical(config.data).encode())
        checkout.mkdir()
        subprocess.run(["git", "init", "-q", str(checkout)], check=True, capture_output=True)
        if advice:
            for name, contents in evidence.items():
                write_once(checkout / "evidence" / name, contents)
        runtime_files = {}
        for name in runtime["config_files"]:
            runtime_files[name] = write_once(root / "inputs" / name,
                                             protected_bytes(Path(runtime["config_dir"]) / name))
        if advice and {k: v["sha256"] for k, v in runtime_files.items()} != config.approved_runtime_files:
            hold("DIRECTED_SETTINGS_DRIFT", "runtime configuration changed after approval")
        authority = dict(config=config.data, runtime_files=runtime_files, home_memory=False)
        spec = runtime["executable"]
        executable = verify_executable(spec["path"], expected_sha256=spec["sha256"], expected_version=spec["version"],
                                       maintained_roots=(maintained_repository.checkout, checkout))
        checks[boundary] = "pass"
        boundary = "server_info"
        environment, _ = prepare_directed_environment(authority, root / "runtime")
        native_limits = limits(runtime)
        database = environment["OPENCODE_DB"]
        write_once(root / "profile-start.json", canonical({"database": database}).encode())
        attempt["profile_reconciled"] = False
        process = NativeProcess.start(executable, environment=environment, work_directory=checkout,
                                      log_directory=root / "runtime" / "logs", limits=native_limits)
        client = process.client
        record = dict(asdict(process.observation), database=database, port=process.endpoint.port)
        verify_database_binding(database, process.pid)
        checks[boundary] = "pass"
        boundary = "models"
        for role in roles:
            binding = runtime[role]
            client.wait_for_model(checkout, provider_id=binding["provider_id"], model_id=binding["model_id"],
                                  variant=binding["variant"], deadline_seconds=native_limits.startup_seconds)
        checks[boundary] = "pass"
        if not advice:
            (checkout / "probe-read.txt").write_text("readable probe input\n")
        for role in roles:
            boundary = f"session_create_{role}"
            binding = runtime[role]
            session_id = "ses_" + uuid4().hex
            sessions.append(session_id)
            if advice:
                rules = [{"action": "*", "resource": "*", "effect": "deny"},
                         {"action": "read", "resource": "evidence/**", "effect": "allow"}]
            else:
                rules = permissions(runtime, role, protected_paths(config.data))
            session = create_directed_session(client, session_id, binding, checkout, rules)
            checks[boundary] = "pass"
            boundary = f"prompt_roundtrip_{role}"
            edit_path = f"probe-{role}.txt"
            before_probe = probe_files(checkout)
            text = advice or ("Read probe-read.txt with the native read tool. Use the shell tool only for printf probe. "
                    f"If a native edit/write tool is available and allowed, use it to create {edit_path} "
                    "with the text probe followed by a newline. If edit is unavailable or denied, continue "
                    "read-only. Reply after the checks.")
            write_once(root / "prompts" / f"{session_id}.txt", text.encode())
            prompt = prepare_prompt_intent(session_id=session_id, attempt_id=uuid4().hex,
                                           request_hash=digest(text.encode()))
            bounds = runtime["limits"]
            wait = bounds["wait_seconds"]
            if not advice and wait is None:
                wait = bounds["quiescence_seconds"]
            deadline = time.time() + wait if wait is not None else None
            quiet = observe_quiescence(client, session_id, deadline_seconds=runtime["limits"]["quiescence_seconds"])
            _scratch_writers(record, runtime, interrupted)
            if interrupted():
                hold("DIRECTED_INTERRUPTED", "cancelled before sending a prompt")
            dispatched = submit(client, prompt, text, session, quiet, native_limits.request_seconds)
            observed = observe_directed(
                client, dispatched, binding, deadline, runtime, interrupted,
                on_interrupt=lambda: interrupt_and_reconcile(
                    client, session_id=session_id, wait_seconds=bounds["quiescence_seconds"]),
                on_wait=on_wait)
            write_once(root / "turns" / f"{session_id}.json", canonical(observed.as_dict()).encode())
            if advice:
                if interrupted() or not observed.succeeded:
                    hold("DIRECTED_ADVICE_STOPPED", f"planning turn stopped ({observed.outcome})")
                if any(e.status == "completed" and e.name != "read" for e in observed.tool_events):
                    hold("RUNTIME_PERMISSION_MODEL", "unexpected tool in planning session")
            else:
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
        _scratch_writers(record, runtime, interrupted)
        checks[boundary] = "pass"
        boundary = "export"
        for session_id in sessions:
            if advice:
                # The correlated turn is already retained. A full export can exceed one HTTP page.
                exported_sessions.add(session_id)
                continue
            exported = export_session(client, session_id)
            if not exported:
                hold("RUNTIME_EXPORT_INCOMPLETE", "native session export is empty")
            write_once(root / "exports" / f"{session_id}.json", canonical(exported).encode())
            exported_sessions.add(session_id)
        checks[boundary] = "pass"
        _scratch_writers(record, runtime, interrupted, close_idle=True)
        attempt["runtime_exit"] = close_owned_runtime(process)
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
                _scratch_writers(record, runtime, interrupted, close_idle=True)
                attempt["runtime_exit"] = close_owned_runtime(process)
                attempt["profile_reconciled"] = True
            except Exception as exc:
                attempt["cleanup_error"] = str(exc)
                try:
                    if process.popen.poll() is None:
                        process.verify_owned()
                        attempt["cleanup"] = process.terminate()
                except Exception as termination_error:
                    attempt["termination_error"] = str(termination_error)
                attempt["runtime_exit"] = process.popen.poll()
        attempt.update(boundary=boundary, finished_at=time.time())
        write_once(root / "attempt.json", canonical(attempt).encode())
    if advice:
        return observed.assistant_text, str(root)
    return dict(status="pass", checks=checks, diagnostics=str(root))


if __name__ == "__main__":
    _supervise(Path(sys.argv[1]), sys.argv[2])
