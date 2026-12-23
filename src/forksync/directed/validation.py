"""Execute the approved recipe and check its operational receipt.

The maintained project owns execution and its native evidence. ForkSync
invokes the frozen recipe unchanged and retains the raw archive; the check
below reads only the recipe's existing operational records
(``receipt.json``/``commands.json``) to bind source/recipe identity, the
actual exit, affirmative completion and writer cleanup. It does not parse
test logs or framework reports, reconstruct lane/test inventories, or
require any project-specific ForkSync protocol. Whether the retained
evidence is semantically sufficient is independent ACCEPT's assessment.
"""

from io import BytesIO
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import subprocess
import tempfile
import time
from zipfile import BadZipFile, ZipFile

from ..outcomes import ForksyncError
from ..runtime.native import observe_process, observe_process_family
from .gitsteps import git_identity, git_matches
from .progress import recipe_notice
from .state import digest, hold, identity, protected_bytes, read_evidence, unique_json


def _members(archive):
    members = {}
    for item in archive.infolist():
        name = item.orig_filename
        path = PurePosixPath(name)
        if (name != item.filename or path.is_absolute() or str(path) != name or not path.parts
                or ".." in path.parts or "\\" in name or ":" in name or item.is_dir()
                or stat.S_IFMT(item.external_attr >> 16) not in {0, stat.S_IFREG} or name in members):
            raise ValueError(f"unsafe or duplicate archive member {name!r}")
        members[name] = item
    return members


def _paired_stop(receipt, commands, members, trace):
    """Account for every launch, including setup commands outside the pending plan."""
    pending = receipt.get("pending")
    error = receipt.get("error")
    if (receipt.get("status") != "HOLD" or receipt.get("interrupted")
            or receipt.get("all_selected_commands_green") or not isinstance(pending, list)
            or not isinstance(error, str) or not error.strip()):
        return False

    labels = [command["id"] for command in commands] + pending
    if (not all(isinstance(label, str) and label and label.splitlines() == [label] for label in labels)
            or len(set(labels)) != len(labels)):
        return False
    logs = {command["log"] for command in commands}
    if len(logs) != len(commands):
        return False
    if receipt.get("stability_server") is not None:
        if "logs/stability-server.log" in logs:
            return False
        logs.add("logs/stability-server.log")
    if logs != {name for name in members if name.startswith("logs/")}:
        return False

    lines = []
    for command in commands:
        if (type(command.get("test_ok")) is not bool or type(command.get("ok")) is not bool
                or command.get("interrupted")):
            return False
        label = command["id"]
        lines.extend([f"[{label}] starting",
                      f"[{label}] exit={command['exit']} test_ok={command['test_ok']} ok={command['ok']}"])
    # Account for lifecycle announcements, without prescribing diagnostic text.
    # Ambiguous bracket-prefixed lines still fail closed: an extra launch or
    # exit must never disappear among informational messages. Bind the entire
    # HOLD diagnostic (including continuation lines) to the retained trace.
    terminal = ("HOLD: " + error).encode().split(b"\n")
    is_announcement = lambda line: line.lstrip().startswith((b"[", b"HOLD:"))
    if any(is_announcement(line) for line in terminal[1:]) or not trace.endswith(b"\n"):
        return False
    observed = trace[:-1].split(b"\n")
    announcements = [line for line in observed if is_announcement(line)]
    if announcements != [line.encode() for line in lines] + terminal[:1]:
        return False
    start = observed.index(terminal[0])
    return observed[start:start + len(terminal)] == terminal


def extract_archive(raw, commit, tree, recipe_sha256=None, *, exit_code=None, historical=False, launch_trace=None):
    """Check one native receipt archive's operational completion and cleanup.

    Only digest-pinned historical references supply their own recipe identity.
    Affirmative completion requires the
    recipe's own completed status, an explicitly empty pending list, no
    receipt error, and genuine command records with intact logs and
    explicit cleanup. A complete native red (nonzero exit) is complete.
    Cleanup is established only by positive per-record evidence: every
    launched record present with successful cleanup and intact log, plus a
    completed stability-server record when that server was launched (its
    retained log checked against its recorded digest). Missing records,
    absent/empty pending state as sole evidence, or missing cleanup fields
    never establish cleanup.
    """
    gaps = []
    result = {"exit_code": exit_code, "execution_complete": False, "cleanup_verified": False, "gaps": gaps}
    records_clean = False
    try:
        with ZipFile(BytesIO(raw)) as archive:
            members = _members(archive)
            if archive.testzip() is not None:
                raise ValueError("archive member failed ZIP integrity verification")
            receipt = unique_json(archive.read(members["receipt.json"]))
            commands = unique_json(archive.read(members["commands.json"]))
            code = receipt.get("exit")
            if result["exit_code"] is None:
                result["exit_code"] = code if type(code) is int else None
            if type(code) is not int or code < 0 or (exit_code is not None and code != exit_code):
                gaps.append("native exit is unknown or disagrees with the actual child exit")
            if receipt.get("source") != {"head": commit, "tree": tree}:
                gaps.append("receipt source identity differs")
            actual = receipt.get("recipe_sha256")
            if historical and recipe_sha256 is None and exit_code is None:
                result["recipe_sha256"] = recipe_sha256 = actual
            recipe_matches = (isinstance(actual, str) and re.fullmatch(r"[0-9a-f]{64}", actual)
                              and actual == recipe_sha256)
            if not recipe_matches:
                gaps.append("receipt recipe identity differs")
            pending = receipt.get("pending")
            complete_claim = (receipt.get("status") == "NATIVE_PROFILE_RESULTS_COLLECTED"
                              and isinstance(pending, list) and pending == []
                              and not receipt.get("error"))
            if not complete_claim:
                gaps.append("native execution is not affirmatively complete")
            if not isinstance(commands, list) or not commands:
                gaps.append("native command records are missing or empty")
                commands = commands if isinstance(commands, list) else []
            seen = set()
            records_clean = bool(commands)
            for command in commands:
                lane = command.get("id") if isinstance(command, dict) else None
                if not isinstance(lane, str) or not lane or lane in seen:
                    gaps.append("native command records are malformed or duplicated")
                    records_clean = False
                    continue
                seen.add(lane)
                if command.get("source") != receipt.get("source"):
                    gaps.append(f"{lane}: command source differs from the receipt")
                    records_clean = False
                # The recipe can time out a lane, reap it by signal and finish
                # the inventory. That exit and explicit cleanup prove release
                # but can never count as completed validation.
                timed_out = command.get("timeout") is True
                if timed_out:
                    gaps.append(f"{lane}: native command timed out")
                if (not isinstance(command.get("argv"), list) or not command["argv"]
                        or not all(isinstance(arg, str) for arg in command["argv"])
                        or not isinstance(command.get("cwd"), str) or not command["cwd"].startswith("/")
                        or not isinstance(command.get("environment"), dict)
                        or type(command.get("exit")) is not int or (command["exit"] < 0 and not timed_out)
                        or (command.get("timeout") and not timed_out) or command.get("error")):
                    gaps.append(f"{lane}: command execution is incomplete or malformed")
                    records_clean = False
                selection = command.get("selection")
                if isinstance(selection, dict) and any(selection.get(key) for key in ("error", "missing", "unexpected")):
                    gaps.append(f"{lane}: native selection is incomplete")
                if command.get("cleanup_errors") != []:
                    gaps.append(f"{lane}: cleanup is not explicitly established")
                    records_clean = False
                log = command.get("log")
                if (not isinstance(log, str) or log not in members
                        or digest(archive.read(members[log])) != command.get("sha256")):
                    gaps.append(f"{lane}: referenced log is missing or corrupt")
                    records_clean = False
            if type(code) is int and code == 0 and any(
                    isinstance(command, dict) and type(command.get("exit")) is int and command["exit"] != 0
                    for command in commands):
                gaps.append("a command recorded nonzero exit under a zero receipt exit")
            stability = receipt.get("stability_server")
            stability_clean = True
            log_member = "logs/stability-server.log"
            if stability is not None:
                if (not isinstance(stability, dict) or stability.get("cleanup_errors") != []
                        or type(stability.get("exit_after_stop")) is not int or log_member not in members
                        or digest(archive.read(members[log_member])) != stability.get("sha256")):
                    gaps.append("stability-server cleanup is not established")
                    stability_clean = False
            elif log_member in members or "app-stability" in seen:
                gaps.append("stability-server launch has no completed cleanup record")
                stability_clean = False
            evidence_intact = (records_clean and stability_clean and recipe_matches
                               and receipt.get("source") == {"head": commit, "tree": tree}
                               and type(code) is int and code >= 0 and (exit_code is None or code == exit_code))
            # The original receipt never infers cleanup from pending work.
            # Only reconciliation also has the controller's retained launch trace.
            if evidence_intact:
                if launch_trace is None:
                    result["cleanup_verified"] = pending == []
                elif type(exit_code) is int and exit_code > 0:
                    # A timed-out lane can leave a complete inventory without
                    # a between-command HOLD. Its timeout remains an execution gap.
                    lane_timeout = (complete_claim and not receipt.get("interrupted")
                                    and not receipt.get("all_selected_commands_green")
                                    and not any(command.get("interrupted") for command in commands)
                                    and any(command.get("timeout") is True for command in commands))
                    result["cleanup_verified"] = lane_timeout or _paired_stop(receipt, commands, members, launch_trace)
            result["execution_complete"] = bool(complete_claim and not gaps)
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError) as exc:
        gaps.append(f"incomplete native inventory: {exc}")
    return result


def validation_log(reference, lane, *, bound=False):
    """Look up one native log in an already qualified archive. Never infer test results from it."""
    receipt = unique_json(read_evidence(reference))
    if not receipt["execution_complete"] or not receipt["writers_reconciled"]:
        raise ValueError("incomplete validation")
    with ZipFile(BytesIO(read_evidence(receipt["archive"]))) as archive:
        # extract_archive checked unique IDs, source, exits, cleanup and
        # member digests before this exact archive could qualify.
        commands = unique_json(archive.read("commands.json"))
        for command in commands:
            if (command["id"] == lane and command["exit"] == 0 and not command.get("interrupted")
                    and command.get("ok") is True and command.get("test_ok") is True):
                if bound:
                    if (command.get("truncated") or command.get("incomplete")
                            or unique_json(archive.read("receipt.json")).get("interrupted")):
                        raise ValueError("incomplete validation observation")
                    if sum(c["log"] == command["log"] for c in commands) != 1:
                        raise ValueError("ambiguous validation log ownership")
                return archive.read(command["log"])
    raise ValueError("no successful validation command with this ID")


def interrupted_validation_cleanup(intent, receipt):
    """Prove the stopped invocation's groups and disposable workspace are unused.

    For legacy interrupted recipes, trust neither a missing parent PID nor
    incomplete lane records as cleanup. Use the bound native archive to
    identify the private root, then check live process groups, argv and
    open-file references. Never signal a process or record unrelated argv/files.
    """
    observation = intent["validation_observation"]
    groups = observation.get("lane_groups")
    if (not receipt.get("archive") or not isinstance(groups, list)
            or any(type(group) is not int or group <= 1 for group in groups)):
        return None
    groups = set(groups) | {receipt["process"]["pgid"]}
    try:
        with ZipFile(BytesIO(read_evidence(receipt["archive"]))) as archive:
            members = _members(archive)
            native = unique_json(archive.read(members["receipt.json"]))
            records = unique_json(archive.read(members["commands.json"]))
            if (archive.testzip() is not None or native.get("source") != {
                    "head": receipt["candidate_commit"], "tree": receipt["candidate_tree"]}
                    or native.get("recipe_sha256") != receipt["recipe_sha256"]
                    or native.get("exit") != receipt["exit_code"]
                    or not isinstance(records, list) or not records):
                return None
            # A disposable invocation places cwd and lane HOME beneath one
            # private temporary directory. A shared tmp/home is not a scope.
            paths = [Path(value) for record in records
                     for value in (record["cwd"], record["environment"]["HOME"])]
            if any(not path.is_absolute() or ".." in path.parts for path in paths):
                return None
            root = Path(os.path.commonpath([str(path.resolve()) for path in paths]))
            temporary_roots = {Path("/tmp").resolve(), Path(tempfile.gettempdir()).resolve()}
            checkout = Path(intent["cwd"]).resolve()
            if root.parent not in temporary_roots or checkout.is_relative_to(root) or root.is_relative_to(checkout):
                return None
        aliases = {str(root)}
        if root.is_relative_to(Path("/tmp").resolve()):
            aliases.add(str(Path("/tmp") / root.relative_to(Path("/tmp").resolve())))
        def references(value):
            return any(alias in value for alias in aliases)

        def capture(argv):
            result = subprocess.run(argv, capture_output=True, timeout=20,
                                    env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"})
            if result.returncode != 0 or result.stderr or not result.stdout:
                raise ValueError("process inventory incomplete")
            return os.fsdecode(result.stdout)

        def group_and_argv_users():
            users = set()
            output = capture(["/bin/ps", "-axww", "-o", "pid=,pgid=,command="])
            for line in output.splitlines():
                fields = line.split(maxsplit=2)
                if not fields:
                    continue
                pid, pgid = map(int, fields[:2])
                command = fields[2] if len(fields) == 3 else ""
                if pgid in groups or references(command):
                    users.add(int(pid))
            return users

        users = group_and_argv_users()
        # lsof can see cwd/open files of detached processes whose command
        # line no longer names the original test. Restrict to the job owner.
        pid = None
        for line in capture(["/usr/sbin/lsof", "-nP", "-a", "-u", str(os.getuid()), "-Fpn"]).splitlines():
            if line.startswith("p"):
                pid = int(line[1:])
            elif line.startswith("n") and references(line[1:]):
                if pid is None:
                    raise ValueError("file inventory lacks process identity")
                users.add(pid)
        users.update(group_and_argv_users())
        if users:
            hold("DIRECTED_VALIDATION_WRITER_UNKNOWN",
                 "interrupted validation still has associated processes: " + ", ".join(map(str, sorted(users))),
                 "inspect and stop only the identified validation processes, then resume")
        return dict(method="private_root_and_process_groups", root=str(root),
                    groups=sorted(groups), observed_at=time.time())
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError, subprocess.SubprocessError):
        return None


def reconcile_validation_stop(effect, receipt):
    """Prove cleanup only. The original incomplete run remains ineligible."""
    intent = effect["intent"]
    observation = intent.get("validation_observation") or {}
    process = intent.get("process") or {}
    groups = observation.get("lane_groups")
    if (receipt["execution_complete"] or not receipt["archive"]
            or type(observation.get("exit_code")) is not int or observation["exit_code"] <= 0
            or observation.get("error") not in (None, "validation timed out") or observation.get("archive_error")
            or observation.get("child_gone") is not True or observation.get("workspace_after_clean") is not True
            or observation.get("workspace_after_sha256") != identity(intent["before"])
            or observation.get("git_after") != intent["git_before"]
            or process.get("pid") != process.get("pgid") or not isinstance(groups, list)
            or not all(type(pid) is int and pid > 1 and group_gone(pid) for pid in [process.get("pgid"), *groups])):
        return False
    evidence = extract_archive(read_evidence(receipt["archive"]), receipt["candidate_commit"],
                               receipt["candidate_tree"], receipt["recipe_sha256"], exit_code=receipt["exit_code"],
                               launch_trace=read_evidence(receipt["stderr"]))
    return evidence["cleanup_verified"]


def applicable_references(authority):
    config = authority["config"]
    qualified = config["validation"]["policy"]["qualification"].get("endpoint_applicable_reference_ids", [])
    return {key: ref for key, ref in authority["references"].items()
            if ref["candidate_commit"] in {config["accepted_fork"], config["endpoint"]} or key in qualified}


def group_gone(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return True
    except PermissionError:
        pass
    return False


def read_emitted_archive(path):
    if not path.is_absolute() or ".." in path.parts or path.suffix != ".zip":
        raise ValueError("stdout did not identify an absolute ZIP")
    parent = path.parent
    temporary_alias = Path("/tmp")
    if parent.is_relative_to(temporary_alias):
        parent = temporary_alias.resolve(strict=True) / parent.relative_to(temporary_alias)
    if parent.resolve(strict=True) != parent:
        raise ValueError("validation archive has an untrusted parent")
    directory = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(descriptor, "rb") as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                raise ValueError("validation archive is not a regular file")
            data = stream.read()
            after = os.fstat(stream.fileno())
            current = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
            stamp = lambda info: (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
            if stamp(before) != stamp(after) or stamp(after) != stamp(current):
                raise ValueError("validation archive changed while being captured")
            return data
    finally:
        os.close(directory)


def check_validation_identity(workspace_changed, expected_git, actual_git, context, *, released=False):
    git_changed = not git_matches(expected_git, actual_git, released=released)
    if not workspace_changed and not git_changed:
        return
    changed = ["workspace"] if workspace_changed else []
    if git_changed:
        differences = []
        if isinstance(expected_git, dict) and isinstance(actual_git, dict):
            for key, label in (("refs_sha256", "Git refs"), ("local_config_sha256", "local Git configuration")):
                if expected_git.get(key) != actual_git.get(key):
                    differences.append(f"{label} (expected {expected_git.get(key)}, observed {actual_git.get(key)})")
        changed.extend(differences or ["Git identity record"])
    hold("DIRECTED_VALIDATION_DRIFT", f"{context}: changed " + "; ".join(changed))


def preparing_validation(effect):
    """Only an explicit pre-launch record proves the recipe could not have run."""
    if not effect or effect.get("kind") != "validation":
        return False
    intent = effect["intent"]
    return (intent.get("phase") == "preparing" and not
            {"process", "streams", "validation_observation", "validation_receipt"}.intersection(intent))


def execute_recipe(controller, effect, interrupted, timeout):
    """The caller persisted the exact invocation and owns the canonical lock."""
    store, batch, repository = controller.store, controller.batch, controller.repository
    intent = effect["intent"]
    root = store.root / "receipts" / batch["batch_id"] / effect["effect_id"]
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    before, recipe = controller.check_validation_launch(effect)
    code = None
    error = None
    child_gone = False
    lane_groups = []
    last_size = 0
    last_stderr_size = 0
    notice = None
    try:
        with (root / "stdout").open("xb") as stdout, (root / "stderr").open("xb") as stderr:
            controller.check_stop()
            remaining = controller.budget("validation_runs")
            if remaining is not None:
                timeout = min(timeout, remaining)
            store.authorize_validation_launch(batch, effect)
            started = time.monotonic()
            child = subprocess.Popen(intent["argv"], cwd=intent["cwd"], stdin=subprocess.DEVNULL,
                                     stdout=stdout, stderr=stderr, start_new_session=True,
                                     pass_fds=(controller.lock._fd,))
            process = {"pid": child.pid, "pgid": child.pid, "started_at": time.time()}
            try:
                observed = observe_process(child.pid)
                process.update(process_start=observed.process_start, owner_uid=observed.owner_uid,
                               executable=str(observed.executable_realpath))
            except ForksyncError:
                # A fast exit can make the process identity unavailable. Its
                # actual wait result and recipe cleanup evidence remain required.
                pass
            store.amend_intent(effect, dict(effect["intent"], process=process, streams=str(root)))
            controller.progress.milestone(f"Validation started | candidate {intent['candidate']['commit'][:10]}")
            while True:
                try:
                    code = child.wait(timeout=0.2)
                    if interrupted():
                        error = "validation interrupted"
                    break
                except subprocess.TimeoutExpired:
                    stderr_size = os.fstat(stderr.fileno()).st_size
                    size = os.fstat(stdout.fileno()).st_size + stderr_size
                    latest = recipe_notice(root / "stderr", stderr_size) if stderr_size != last_stderr_size else None
                    last_stderr_size = stderr_size
                    if latest is not None and latest != notice:
                        notice = latest
                        controller.progress(f"Validation | {notice}")
                    elif notice:
                        controller.progress(f"Validation waiting | last recipe: {notice}", periodic=True)
                    else:
                        activity = "output grew" if size > last_size else "waiting for output"
                        controller.progress(f"Validation | no recipe command reported yet | {activity} | {size} bytes",
                                            periodic=True)
                    last_size = size
                    if interrupted() or time.monotonic() - started >= timeout:
                        error = "validation interrupted" if interrupted() else "validation timed out"
                        controller.progress(f"{error} | waiting for recipe cleanup")
                        # Lanes can lead separate sessions. Observe them, but
                        # only the recipe owns their signalling and cleanup.
                        try:
                            _, children = observe_process_family(child.pid)
                            lane_groups = [pid for pid in children if os.getpgid(pid) == pid]
                        except (ForksyncError, OSError):
                            lane_groups = None
                        child.send_signal(signal.SIGINT)
                        try:
                            # Allow the recipe's two five-second escalation
                            # windows plus server cleanup and archive capture.
                            code = child.wait(timeout=25)
                        except subprocess.TimeoutExpired:
                            # This direct child has not been reaped. Its private
                            # group cannot have been recycled while we own it.
                            if child.poll() is None and os.getpgid(child.pid) == child.pid:
                                os.killpg(child.pid, signal.SIGKILL)
                            code = child.wait(timeout=5)
                        break
            child_gone = group_gone(child.pid)
            if lane_groups is None or not all(group_gone(pid) for pid in lane_groups):
                child_gone = False
    except (OSError, subprocess.TimeoutExpired) as exc:
        if preparing_validation(effect):
            raise
        error = str(exc)
    finally:
        after = repository.observe()
    stdout_data = protected_bytes(root / "stdout")
    stderr_data = protected_bytes(root / "stderr")
    retain = lambda data, suffix: store.receipt(batch["batch_id"], data, suffix)
    archive = None
    archive_error = None
    try:
        path, = stdout_data.decode().splitlines()
        archive = retain(read_emitted_archive(Path(path)), "zip")
    except (OSError, ValueError) as exc:
        archive_error = f"validation archive unavailable: {exc}"
    # Keep the actual wait result and the already-retained raw artifacts
    # together, before parsing the archive or writing the final receipt. An
    # interrupted controller can materialize that same receipt but cannot
    # reconstruct a lost wait result, or substitute changed logs or archives.
    observation = dict(exit_code=code, error=error, child_gone=child_gone, lane_groups=lane_groups,
                       process=effect["intent"].get("process"), recipe_metadata_sha256=identity(recipe),
                       stdout=retain(stdout_data, "log"), stderr=retain(stderr_data, "log"),
                       archive=archive, archive_error=archive_error,
                       workspace_before_sha256=identity(before.snapshot()),
                       workspace_after_sha256=identity(after.snapshot()), workspace_after_clean=after.clean,
                       git_after=git_identity(repository), created_at=time.time(),
                       active_seconds=time.monotonic() - started)
    store.amend_intent(effect, dict(effect["intent"], validation_observation=observation))
    return receipt_from_observation(controller, effect)


def receipt_from_observation(controller, effect):
    """Finish the same validation, without launching or reading mutable output."""
    intent = effect["intent"]
    candidate = intent["candidate"]
    observation = intent["validation_observation"]
    if (observation["process"] != intent.get("process")
            or observation["workspace_before_sha256"] != identity(intent["before"])):
        hold("DIRECTED_VALIDATION_STALE", "retained execution observation differs from its invocation")
    # Check all retained evidence before it can be linked to the completed
    # effect. No current path emitted on stdout is opened again on resume.
    read_evidence(observation["stdout"])
    read_evidence(observation["stderr"])
    code = observation["exit_code"]
    error = observation["error"]
    child_gone = observation["child_gone"]
    # The receipt describes the invocation bound before execution, even if
    # the approved recipe copy was subsequently tampered with. The controller
    # re-verifies that invocation after retaining the receipt, before progress.
    receipt = dict(receipt_id=effect["effect_id"], batch_id=effect["batch_id"],
                   candidate_commit=candidate["commit"], candidate_tree=candidate["tree"], parent=candidate["parent"],
                   recipe_sha256=intent["recipe_sha256"], recipe_metadata_sha256=observation["recipe_metadata_sha256"],
                   argv=intent["argv"], cwd=intent["cwd"], exit_code=code,
                   process=observation["process"], stdout=observation["stdout"], stderr=observation["stderr"],
                   archive=observation["archive"], gaps=[], execution_complete=False, writers_reconciled=False,
                   workspace_before_sha256=observation["workspace_before_sha256"],
                   workspace_after_sha256=observation["workspace_after_sha256"],
                   created_at=observation["created_at"], active_seconds=observation["active_seconds"])
    if error:
        receipt["observed_lane_groups"] = observation["lane_groups"]
    if error or not child_gone or code is None:
        receipt["gaps"].append(error or "validation exit or child cleanup is unknown")
    if receipt["workspace_before_sha256"] != receipt["workspace_after_sha256"] or not observation["workspace_after_clean"]:
        receipt["gaps"].append("validation did not preserve the exact workspace")
    if observation["git_after"] != intent["git_before"]:
        receipt["gaps"].append("validation changed repository refs or local configuration")
    cleanup_verified = False
    if observation["archive_error"]:
        receipt["gaps"].append(observation["archive_error"])
    elif receipt["archive"] is not None:
        raw = read_evidence(receipt["archive"])
        # Only an actual child wait supplies the exit, never the archive.
        if code is None:
            receipt["gaps"].append("validation has no durable child exit")
        else:
            evidence = extract_archive(raw, candidate["commit"], candidate["tree"],
                                       receipt["recipe_sha256"], exit_code=code)
            receipt["gaps"].extend(evidence["gaps"])
            cleanup_verified = evidence["cleanup_verified"]
            receipt["execution_complete"] = evidence["execution_complete"]
    receipt["writers_reconciled"] = child_gone and cleanup_verified and code is not None
    if not receipt["writers_reconciled"]:
        receipt["gaps"].append("native lane or outer process cleanup has not been established")
    receipt["execution_complete"] = bool(receipt["execution_complete"] and not receipt["gaps"])
    return receipt
