"""Prepare the first directed update from a clean prepared fork.

The operator confirms one concise plan covering the exact baseline, endpoint,
destination, retained settings, limits, validation and full contract scope.
No external run JSON, archive copying or separate init is needed.
"""

from copy import deepcopy
from pathlib import Path
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
from uuid import uuid4

from ..outcomes import ForksyncError
from ..runtime.native import observe_process, observe_process_family
from ..selected_endpoint import verify_endpoint_interval
from .config import DirectedConfig, _load, tracked_text
from .gitsteps import checked_tip
from .settings import load_source, local_settings, propose_opencode, remember_settings, same_settings
from .state import canonical, digest, hold, identity, protected_bytes, read_evidence, unique_json, write_once
from .validation import extract_archive, group_gone, read_emitted_archive
from ..validation_recipe import prepare_validation, resolve_validation, validate_environment


KNOWLEDGE = {
    "contract": "docs/fork/contract.md",
    "keepers": "docs/fork/keepers.md",
    "seams": "docs/fork/seams.md",
}
VALIDATION_AUTHORITY = "docs/fork/validation.md"
RECIPE = "script/n.py"
CONSTITUTION = ".specify/memory/constitution.md"
DEFAULT_DESTINATION = "forksync/maintenance"
TARGET_ABBREVIATION = re.compile(r"[0-9a-fA-F]{4,64}")


def _invalid(code, message, next_action="supply the missing or unambiguous choice"):
    hold(code, message, next_action)


def resolve_target_commit(repository, value):
    """Resolve an unambiguous local commit abbreviation by object ID, never a same-named ref."""
    if not isinstance(value, str) or not TARGET_ABBREVIATION.fullmatch(value.strip()):
        _invalid("DIRECTED_TARGET_INVALID", "target must be a local hexadecimal commit abbreviation",
                 "supply an unambiguous local commit ID (not a branch name or HEAD)")
    text = value.strip().lower()
    matches = repository.run(["rev-parse", "--disambiguate=" + text], allowed=(0, 1)).stdout.decode().split()
    objects = []
    for candidate in matches:
        candidate = candidate.strip().lower()
        if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", candidate):
            objects.append(candidate)
    objects = list(dict.fromkeys(objects))
    commits = [candidate for candidate in objects if repository.object_type(candidate) == "commit"]
    if not objects:
        _invalid("DIRECTED_TARGET_INVALID", "target is not a local commit object",
                 "fetch or select an available local commit by object ID")
    if len(objects) > 1:
        _invalid("DIRECTED_TARGET_AMBIGUOUS",
                 "target abbreviation is ambiguous among local objects: " + ", ".join(objects),
                 "supply a longer unambiguous local commit abbreviation")
    if len(commits) != 1:
        _invalid("DIRECTED_TARGET_INVALID", "target does not identify a local commit object",
                 "supply an exact local commit ID")
    return commits[0]


def merge_base_candidates(repository, fork, target):
    result = repository.run(["merge-base", "--all", fork, target], allowed=(0, 1))
    bases = list(dict.fromkeys(result.stdout.decode("ascii", "replace").split()))
    if result.returncode != 0 or not bases:
        _invalid("DIRECTED_BASE_MISSING", "no common base exists between the fork and target",
                 "select a target with shared history or prepare the expected fork state")
    for base in bases:
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", base) or repository.object_type(base) != "commit":
            _invalid("DIRECTED_BASE_INVALID", "the common base does not identify an exact commit")
    return bases


def _git_identity(repository):
    refs = repository.run(["for-each-ref", "--format=%(refname) %(objectname) %(symref)"]).stdout
    config = repository.run(["config", "--local", "--null", "--list"]).stdout
    return {"refs_sha256": digest(refs), "local_config_sha256": digest(config)}


def default_scope(knowledge=None, validation=None):
    knowledge = knowledge or KNOWLEDGE
    validation = validation or {"authority": VALIDATION_AUTHORITY, "recipe": RECIPE}
    return (
        f"Apply the full tracked fork contract ({knowledge['contract']}), keepers ({knowledge['keepers']}), "
        f"seams ({knowledge['seams']}), constitution ({CONSTITUTION}) and validation authority "
        f"({validation['authority']}) through the approved native recipe ({validation['recipe']}). "
        "Preserve legitimate upstream behavior and all required positive and negative assertions. "
        "Use the frozen validation policy without adding exclusions or waivers, complete applicable native "
        "validation on the exact shaped result and obtain independent final ACCEPT. Local delivery only; "
        "no remote publication."
    )


def _mandatory_repair_text(scope, repair):
    return (scope + "\nMANDATORY F0 REPAIR (FR-011): " + repair.strip()
            + ". The measured F0 receipt is not a PASS and the named defect must be resolved before final ACCEPT.")


def _cancel_admission():
    hold("DIRECTED_INTERRUPTED", "update cancelled before approval; no new maintenance work was started",
         "rerun directed run when ready")


def _prompt_line(prompt, *, interrupted):
    """A stop must unwind blocking input before any update effect is admitted.

    The run-wide signal handler only records intent so ongoing effects can
    reconcile. That is insufficient for an unanswered readline(). Raise once
    during the pre-approval prompt, then restore cooperative handling before
    releasing the repository lock or emitting the outcome.
    """
    previous = {signum: signal.getsignal(signum) for signum in (signal.SIGINT, signal.SIGUSR1)}
    waiting = True

    def cancel(signum, frame):
        nonlocal waiting
        if waiting:
            waiting = False
            _cancel_admission()
        # Repeated signals during unwinding still reach the run-wide handler.
        handler = previous[signum]
        if callable(handler):
            handler(signum, frame)

    try:
        for signum in previous:
            signal.signal(signum, cancel)
        if interrupted():
            _cancel_admission()
        answer = _read_prompt_line(prompt)
    finally:
        waiting = False
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    if interrupted():
        _cancel_admission()
    return answer


def _read_prompt_line(prompt):
    try:
        print(prompt, file=sys.stderr, end="", flush=True)
        stream = sys.stdin
        try:
            descriptor = stream.fileno()
        except (AttributeError, OSError, ValueError):
            return stream.readline()
        if not stream.isatty():
            import select
            ready, _, _ = select.select([descriptor], [], [], 0.05)
            if not ready:
                return ""
        return stream.readline()
    except (OSError, ValueError, AttributeError):
        return ""


DEFAULT_MODEL = "opencode-go/muse-ember-1.1#max"


def default_opencode(repository):
    """Suggest the native build in a local clone's source, or the installed command.

    The OpenCode build must stay outside the checkout that ForkSync is changing.
    Looking up a candidate does not execute it or approve its identity.
    """
    origin = os.fsdecode(repository.run(
        ["config", "--local", "--get", "remote.origin.url"], allowed=(0, 1)).stdout).rstrip("\n")
    candidates = []
    arch = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "x64", "amd64": "x64"}.get(
        platform.machine().lower())
    if origin and Path(origin).is_absolute() and arch:
        target = f"cli-{sys.platform}-{arch}"
        candidates.append(Path(origin) / "packages/cli/dist" / target / "bin/opencode")
    installed = shutil.which("opencode")
    if installed:
        candidates.append(Path(installed).absolute())
    for path in candidates:
        try:
            resolved = path.resolve(strict=True)
        except (OSError, RuntimeError):
            continue
        if (not path.is_relative_to(repository.checkout)
                and not resolved.is_relative_to(repository.checkout)
                and resolved.is_file() and os.access(resolved, os.X_OK)):
            return resolved
    return None


def first_settings(repository, *, approve, interrupted):
    """Never turn --yes or a pipe into consent to discover and run a binary."""
    if not approve and sys.stdin.isatty():
        candidate = default_opencode(repository)
        hint = f" [{candidate}]" if candidate else ""
        answer = _prompt_line(
            f"Trusted OpenCode executable to check with --version{hint}\n"
            "Enter its path, accept the displayed default, or import a settings file or checkout: ",
            interrupted=interrupted)
        if answer and (answer.strip() or candidate):
            path = Path(answer.strip() or candidate).expanduser()
            if path.is_dir() or not os.access(path, os.X_OK):
                return load_source(path, repository)
            choice = _prompt_line(f"OpenCode model for build and plan [{DEFAULT_MODEL}]: ",
                                  interrupted=interrupted)
            if choice:
                return propose_opencode(repository, path, choice.strip() or DEFAULT_MODEL)
    elif not approve:
        # Retain scripted path imports. Only interactive input may select a new executable.
        source = _prompt_line("Trusted settings file or previous checkout: ", interrupted=interrupted).strip()
        if source:
            return load_source(source, repository)
    _invalid("DIRECTED_SETTINGS_REQUIRED", "no approved local settings are retained",
             "run interactively without --yes to select OpenCode, or pass --settings-source PATH")


def confirm_plan(plan, *, approve, interrupted):
    """Print the plan and obtain one approval (or equivalent --yes authority)."""
    lines = [
        "ForkSync directed update plan",
        f"  Repository: {plan['repository']}",
        f"  Source branch: {plan.get('source_branch', '(recorded accepted fork)')} (kept intact)",
        f"  Baseline: U0={plan['baseline']['U0']} F0={plan['baseline']['F0']}",
        f"  Endpoint/Target: E={plan['endpoint']} T={plan['ultimate_target']}",
        f"  Local destination: {plan['destination_branch']}",
        f"  Roles: implement={plan['roles']['implement']} accept={plan['roles']['accept']}",
        f"  Limits: {plan['limits']}",
        f"  Runtime executable: {plan['runtime']['executable']}",
        f"  Runtime profile: {plan['runtime']['profile']}",
        f"  Configuration files: {plan['runtime']['config_dir']} {plan['runtime']['config_files']} "
        f"sha256={plan['runtime'].get('config_files_sha256', {})}",
        f"  Validation: authority={plan['validation']['authority']} recipe={plan['validation']['recipe']} "
        f"recipe_sha256={plan['validation'].get('recipe_sha256')} "
        f"environment={plan['validation'].get('environment', {})} "
        f"timeout_seconds={plan['validation'].get('timeout_seconds')} "
        f"allow_inherited_preexisting={plan['validation'].get('allow_inherited_preexisting', False)}",
        f"  Settings: reused={plan['settings']['reused']} "
        f"retention={plan['settings'].get('retention')} source={plan['settings'].get('source')}",
        f"  F0 evidence: {plan['f0_evidence']}",
        f"  Mandatory repair: {plan.get('mandatory_repair')}",
        f"  Full contract scope: {plan['scope']}",
    ]
    try:
        print("\n".join(lines), file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass
    if interrupted():
        _cancel_admission()
    if approve:
        return
    answer = _prompt_line("Approve this exact plan? [y/N] ", interrupted=interrupted)
    if answer.strip().lower() not in {"y", "yes"}:
        _invalid("DIRECTED_APPROVAL_REQUIRED",
                 "the proposed directed update was not approved; no work was started",
                 "review the plan and rerun to confirm, or pass --yes for explicit noninteractive authority")


def _validate_destination(repository, branch, source_branch, fork):
    if (not isinstance(branch, str) or not branch.strip() or branch.startswith(("-", "refs/"))
            or branch == "HEAD"
            or repository.run(["check-ref-format", f"refs/heads/{branch}"], allowed=(0, 1)).returncode):
        _invalid("DIRECTED_DESTINATION_INVALID", "proposed destination must be a valid local branch name")
    if branch == source_branch:
        _invalid("DIRECTED_DESTINATION_INVALID", "destination must be a separate local branch from the source branch")
    tip = checked_tip(repository, branch)
    if tip not in (None, fork):
        _invalid("DIRECTED_DESTINATION_MOVED", "proposed destination already points at a different commit",
                 "choose another --destination or reconcile the existing destination")


def _project_id(repository):
    name = repository.checkout.name
    return name if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) else "project"


def _evidence_state(store):
    value = store.local_get("evidence")
    if value is None:
        return []
    if (not isinstance(value, dict) or value.get("schema_version") != 1
            or not isinstance(value.get("records"), list)):
        _invalid("DIRECTED_EVIDENCE_INVALID", "retained local F0 evidence index is malformed",
                 "restore the retained evidence or supply a verified receipt")
    return value["records"]


def _remember_evidence(store, record):
    records = _evidence_state(store)
    identity_key = (record["commit"], record["tree"], record["recipe_sha256"], record["archive"]["sha256"])
    kept = [item for item in records if not (isinstance(item, dict) and (
        item.get("commit"), item.get("tree"), item.get("recipe_sha256"),
        (item.get("archive") or {}).get("sha256")) == identity_key)]
    kept.append(record)
    store.local_set("evidence", {"schema_version": 1, "records": kept})


def _verify_evidence_archive(raw, fork, tree, recipe_sha, *, expected_exit=None):
    result = extract_archive(raw, fork, tree, recipe_sha,
                             exit_code=expected_exit if expected_exit is not None else None)
    if (result["gaps"] or not result["execution_complete"] or not result["cleanup_verified"]
            or type(result["exit_code"]) is not int):
        detail = "; ".join(result["gaps"]) or "receipt is incomplete or its cleanup is unverified"
        _invalid("DIRECTED_EVIDENCE_INVALID",
                 "F0 evidence is invalid or does not match this exact commit, tree and recipe: " + detail,
                 "supply a complete verified native F0 receipt or let ForkSync measure F0")
    if expected_exit is not None and result["exit_code"] != expected_exit:
        _invalid("DIRECTED_EVIDENCE_INVALID", "retained F0 evidence exit differs from its recorded receipt")
    return result


def _lookup_local_evidence(store, fork, tree, recipe_sha):
    for record in _evidence_state(store):
        if not isinstance(record, dict):
            _invalid("DIRECTED_EVIDENCE_INVALID", "retained local F0 evidence record is malformed")
        if (record.get("commit"), record.get("tree"), record.get("recipe_sha256")) != (fork, tree, recipe_sha):
            continue
        archive = record.get("archive")
        if not isinstance(archive, dict) or not isinstance(archive.get("path"), str) or not isinstance(archive.get("sha256"), str):
            _invalid("DIRECTED_EVIDENCE_INVALID", "retained local F0 evidence archive reference is malformed")
        raw = read_evidence(archive)
        expected_exit = record.get("exit_code")
        if type(expected_exit) is not int:
            _invalid("DIRECTED_EVIDENCE_INVALID", "retained local F0 evidence has no recorded exit")
        _verify_evidence_archive(raw, fork, tree, recipe_sha, expected_exit=expected_exit)
        return record, raw
    return None


def _retain_artifact(store, data, suffix):
    return write_once(store.root / "local" / "artifacts" / f"{digest(data)}.{suffix}", data)


def _new_evidence_record(store, fork, tree, recipe_sha, raw, exit_code, source):
    archive = _retain_artifact(store, raw, "zip")
    record = {
        "id": "f0",
        "commit": fork,
        "tree": tree,
        "recipe_sha256": recipe_sha,
        "archive": archive,
        "exit_code": exit_code,
        "execution_complete": True,
        "cleanup_verified": True,
        "source": source,
        "retained_at": time.time(),
    }
    _remember_evidence(store, record)
    return record



def _group_absent(pid):
    return type(pid) is int and pid > 0 and group_gone(pid)


def _inspect_process(process):
    if not isinstance(process, dict) or type(process.get("pid")) is not int:
        return "unknown", "measurement process identity is unavailable"
    pid = process["pid"]
    try:
        observed = observe_process(pid)
    except ForksyncError as exc:
        if _group_absent(pid):
            return "gone", None
        return "unknown", f"process identity unavailable ({getattr(exc, 'code', type(exc).__name__)}); process group may remain"
    expected_start = process.get("process_start")
    expected_uid = process.get("owner_uid")
    expected_executable = process.get("executable")
    if (expected_start is not None and observed.process_start == expected_start
            and expected_uid is not None and observed.owner_uid == expected_uid):
        # The prepared invocation may exec through /usr/bin/env before the
        # recipe interpreter; stable process start and owner still bind it.
        return "live", {
            "pid": pid, "process_start": observed.process_start,
            "owner_uid": observed.owner_uid, "executable": str(observed.executable_realpath),
        }
    if _group_absent(pid):
        return "gone", None
    return "unknown", "recorded PID is reused or its identity differs while its process group remains"


def _measurement_log(record):
    root = record.get("streams")
    return str(Path(root) / "progress.log") if isinstance(root, str) else None


def measurement_state(record, repository=None, *, live_lock_owner=None):
    """Classify a retained measurement from durable receipt and current process evidence."""
    status = record.get("status")
    result = {
        "effect_id": record.get("effect_id"), "status": status,
        "log_path": record.get("progress_log") or _measurement_log(record),
        "target": record.get("target"), "repository": record.get("repository"),
        "commit": record.get("commit"), "tree": record.get("tree"),
        "recipe_sha256": record.get("recipe_sha256"), "recoverable": False,
    }
    if status in {"completed", "not_started"}:
        result["state"] = status
        return result
    process = record.get("process")
    if status == "pending":
        if live_lock_owner is not None:
            result.update(state="starting", owner=live_lock_owner)
        else:
            result.update(state="lost",
                          reason="measurement launch intent has no observed process or receipt")
        return result
    if status == "running":
        kind, detail = _inspect_process(process)
        if kind == "live":
            result.update(state="live", process=detail)
        elif kind == "gone":
            result.update(state="lost",
                          reason="measurement process ended without a durable receipt or exit observation")
        else:
            result.update(state="unknown_writer", reason=detail)
        return result
    if status == "incomplete":
        receipt = record.get("receipt") if isinstance(record.get("receipt"), dict) else {}
        reasons = []
        kind, detail = _inspect_process(process)
        if kind == "live":
            reasons.append(f"recorded measurement process is still live (pid {detail.get('pid')})")
        elif kind == "unknown":
            reasons.append(detail)
        elif process is None:
            reasons.append("measurement process identity was not recorded")
        if receipt.get("exit_observed") is not True or type(receipt.get("exit_code")) is not int:
            reasons.append("measurement exit was not durably observed")
        if receipt.get("safe_release") is not True:
            reasons.append("exit, lane cleanup and workspace identity were not positively established")
        groups = receipt.get("observed_lane_groups")
        if not isinstance(groups, list):
            reasons.append("observed lane groups were not retained")
        else:
            for pid in groups:
                if not _group_absent(pid):
                    reasons.append(f"observed lane group {pid} is still present or unknown")
        if isinstance(process, dict) and type(process.get("pid")) is int and not _group_absent(process["pid"]):
            reasons.append(f"measurement process group {process['pid']} is still present")
        if repository is not None:
            try:
                current = repository.observe()
                if not current.clean or identity(current.snapshot()) != receipt.get("workspace_after_sha256"):
                    reasons.append("checkout workspace differs from the stopped measurement snapshot")
                if receipt.get("git_after") != _git_identity(repository):
                    reasons.append("repository refs or local configuration differ from the stopped measurement")
            except (ForksyncError, OSError) as exc:
                reasons.append(f"workspace identity cannot be verified ({getattr(exc, 'code', type(exc).__name__)})")
        if reasons:
            result.update(state="unknown_incomplete", recoverable=False,
                          reason="; ".join(dict.fromkeys(reasons)))
        else:
            result.update(state="stopped_incomplete", recoverable=True)
        result["receipt"] = receipt
        return result
    result.update(state="unknown_incomplete", recoverable=False,
                  reason=f"unrecognized measurement state {status!r}")
    return result


def measurement_command(record):
    command = "forksync directed run"
    if isinstance(record.get("repository"), str) and record["repository"]:
        command += f" --checkout {record['repository']}"
    if isinstance(record.get("target"), str) and record["target"]:
        command += f" --target {record['target']}"
    return command + " --recover-measurement"


def _measurement_history(store):
    value = store.local_get("measurement_history")
    if value is None:
        return []
    if (not isinstance(value, dict) or value.get("schema_version") != 1
            or not isinstance(value.get("records"), list)):
        hold("DIRECTED_MEASUREMENT_HISTORY_INVALID",
             "retained measurement history is malformed",
             "inspect retained measurement files before starting new work")
    return list(value["records"])


def archive_measurement(store, record, resolution):
    """Preserve an old attempt in immutable local history before replacing its slot."""
    history = _measurement_history(store)
    history.append(dict(record, archived_at=time.time(), resolution=resolution))
    store.local_set("measurement_history", {"schema_version": 1, "records": history})
    store.local_delete("measurement")


def _require_released_measurement(record, repository):
    state = measurement_state(record, repository)
    if state["state"] in {"live", "starting", "pending"}:
        code = "DIRECTED_MEASUREMENT_ACTIVE" if state["state"] in {"live", "starting"} else "DIRECTED_MEASUREMENT_UNRESOLVED"
        message = ("an F0 measurement is still running" if state["state"] in {"live", "starting"}
                   else "an earlier F0 measurement launch has no reconciled outcome")
        action = (f"wait for the foreground measurement to finish or press Ctrl+C once, then inspect directed status and {state['log_path']}"
                  if state["state"] in {"live", "starting"} else
                  f"inspect directed status and retained logs at {state['log_path']}; the ambiguous launch is not replayed")
        hold(code, message, action)
    if state["state"] in {"lost", "unknown_writer"}:
        hold("DIRECTED_MEASUREMENT_UNRESOLVED",
             f"an earlier F0 measurement outcome or writer is unknown: {state.get('reason')}",
             f"keep the checkout exclusive and inspect directed status and retained logs at {state['log_path']}; no fresh attempt or replacement evidence is accepted")
    if state["state"] == "unknown_incomplete":
        hold("DIRECTED_MEASUREMENT_UNRESOLVED",
             f"an earlier F0 measurement lacks positive release proof: {state.get('reason')}",
             f"keep the checkout exclusive and inspect directed status and retained logs at {state['log_path']}; no fresh attempt or replacement --f0-evidence is accepted until cleanup is established")
    return state


def require_measurement_clear_for_mutation(store, repository, *, recover=False):
    """Refuse explicit init/repeat mutations while a pre-batch measurement is unresolved."""
    record = store.local_get("measurement")
    if not isinstance(record, dict):
        return
    state = measurement_state(record, repository)
    if state["state"] in {"completed", "not_started"}:
        return
    state = _require_released_measurement(record, repository)
    if state["state"] == "stopped_incomplete":
        if recover:
            archive_measurement(store, record, "operator-authorized-fresh-attempt")
            return
        hold("DIRECTED_MEASUREMENT_INCOMPLETE",
             "an earlier stopped pre-batch measurement needs explicit recovery before mutating the repository",
             f"inspect retained logs at {state['log_path']}; rerun with --recover-measurement to authorize abandoning it, or resolve it with {measurement_command(record)}")


def _reusable_measurement_receipt(record, fork, tree, recipe_sha):
    if (record.get("commit"), record.get("tree"), record.get("recipe_sha256")) != (fork, tree, recipe_sha):
        return None
    receipt = record.get("receipt")
    if not isinstance(receipt, dict):
        return None
    archive = receipt.get("archive")
    if not isinstance(archive, dict) or not isinstance(archive.get("path"), str) or not isinstance(archive.get("sha256"), str):
        return None
    exit_code = receipt.get("exit_code")
    if type(exit_code) is not int:
        return None
    raw = read_evidence(archive)
    _verify_evidence_archive(raw, fork, tree, recipe_sha, expected_exit=exit_code)
    return raw, exit_code


# The native OpenCode recipe announces command boundaries on stderr. Do not
# echo arbitrary recipe output (which can be private or contain terminal codes).
_MEASUREMENT_NOTICE = re.compile(
    rb"\[[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}\] "
    rb"(?:starting|exit=(?:None|-?[0-9]{1,10}) test_ok=(?:True|False) ok=(?:True|False))"
)


def _measurement_notice(path, size):
    """Latest complete recognized recipe announcement in a bounded stderr tail."""
    try:
        with path.open("rb") as stream:
            offset = max(0, size - 8192)
            stream.seek(offset)
            tail = stream.read(size - offset)
    except OSError:
        return None
    if offset:
        # The tail may begin partway through an unrelated line.
        tail = tail.partition(b"\n")[2]
    for line in reversed(tail.split(b"\n")[:-1]):
        if _MEASUREMENT_NOTICE.fullmatch(line):
            return line.decode("ascii")
    return None


class _MeasurementProgress:
    def __init__(self, root, effect_id, interrupted):
        self.path = root / "progress.log"
        self.started = time.monotonic()
        self.last = 0.0
        self.stderr_size = 0
        self.notice = None
        self.tty = False
        try:
            self.tty = sys.stderr.isatty()
        except (AttributeError, OSError, ValueError):
            pass
        self.interval = 2 if self.tty else 15
        self(f"Measurement F0 | Ctrl+C to stop | {effect_id} | log {self.path}", permanent=True)

    def waiting(self, stderr_path, stderr_size):
        if stderr_size != self.stderr_size:
            self.stderr_size = stderr_size
            notice = _measurement_notice(stderr_path, stderr_size)
            if notice is not None and notice != self.notice:
                self.notice = notice
                self(f"Measurement | {notice}")
                return
        if time.monotonic() - self.started - self.last >= self.interval:
            detail = f"last recipe: {self.notice}" if self.notice else "no recipe command reported yet"
            self(f"Measurement waiting | {detail}")

    def __call__(self, message, *, permanent=False):
        elapsed = time.monotonic() - self.started
        self.last = elapsed
        line = f"+{elapsed:.1f}s {message}"
        try:
            flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW
            with os.fdopen(os.open(self.path, flags, 0o600), "a") as log:
                log.write(f"{time.time():.3f} {line}\n")
        except OSError:
            pass
        try:
            if self.tty:
                if not permanent:
                    try:
                        width = os.get_terminal_size(sys.stderr.fileno()).columns or 80
                    except (AttributeError, OSError, ValueError):
                        width = 80
                    line = line[:max(1, width - 1)]
                line = "\r\033[K" + line + ("\n" if permanent else "")
            else:
                line += "\n"
            print(line, file=sys.stderr, end="", flush=True)
        except (OSError, ValueError):
            pass


def _execute_measurement(store, lock, repository, fork, tree, environment, timeout, interrupted,
                         *, target=None):
    """Run the exact F0 native recipe with durable intent, observable progress and no replay."""
    prior = store.local_get("measurement")
    if isinstance(prior, dict) and prior.get("status") != "not_started":
        _require_released_measurement(prior, repository)
        if prior.get("status") == "completed":
            hold("DIRECTED_MEASUREMENT_UNRESOLVED", "a completed measurement record already exists",
                 "inspect directed status before starting another measurement")
    observation = repository.observe()
    if observation.head != fork or observation.tree != tree or not observation.clean or observation.branch is None:
        _invalid("DIRECTED_START_DIRTY", "F0 measurement requires a clean checkout at the accepted fork tip",
                 "return the checkout to the clean fork tip before measuring")
    effect_id = uuid4().hex
    root = store.root / "local" / "measurements" / effect_id
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    progress = _MeasurementProgress(root, effect_id, interrupted)
    try:
        recipe = prepare_validation(repository.checkout, fork, root,
                                    {"recipe": RECIPE, "environment": environment, "timeout_seconds": timeout})
    except (OSError, ValueError, TypeError, ForksyncError) as exc:
        _invalid("DIRECTED_INPUT_MISSING", f"tracked {RECIPE} could not be prepared from F0: {exc}",
                 "prepare the tracked native recipe at the prepared fork tip")
    before = repository.observe()
    git_before = _git_identity(repository)
    record = {
        "schema_version": 1,
        "status": "pending",
        "effect_id": effect_id,
        "commit": fork,
        "tree": tree,
        "target": target,
        "repository": str(repository.checkout),
        "recipe_sha256": recipe["sha256"],
        "recipe_metadata_sha256": identity(recipe),
        "argv": recipe["argv"],
        "cwd": str(repository.checkout),
        "streams": str(root),
        "progress_log": str(progress.path),
        "started_at": time.time(),
    }
    # Intent is durable before any external invocation. A lost outcome blocks
    # replay because no second invocation is inferred from missing evidence.
    store.local_set("measurement", record)
    stdout_path, stderr_path = root / "stdout", root / "stderr"
    started = time.monotonic()
    code = None
    error = None
    spawned = False
    child_gone = False
    lane_groups = []
    process = None
    child = None
    try:
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            if interrupted():
                record.update(status="not_started", error="measurement stopped before launch",
                              finished_at=time.time())
                store.local_set("measurement", record)
                progress("Measurement stopped before launch", permanent=True)
                hold("DIRECTED_INTERRUPTED", "stopped before launching the F0 measurement",
                     "rerun directed run to approve and measure F0")
            child = subprocess.Popen(recipe["argv"], cwd=str(repository.checkout), stdin=subprocess.DEVNULL,
                                     stdout=stdout, stderr=stderr, start_new_session=True,
                                     pass_fds=(lock._fd,))
            spawned = True
            process = {"pid": child.pid, "pgid": child.pid, "started_at": time.time()}
            try:
                observed = observe_process(child.pid)
                process.update(process_start=observed.process_start, owner_uid=observed.owner_uid,
                               executable=str(observed.executable_realpath))
            except ForksyncError:
                pass
            record.update(status="running", process=process)
            store.local_set("measurement", record)
            progress(f"Measurement running | pid {child.pid} | log {progress.path}")
            while True:
                try:
                    code = child.wait(timeout=0.2)
                    if interrupted():
                        error = "measurement interrupted"
                    break
                except subprocess.TimeoutExpired:
                    progress.waiting(stderr_path, os.fstat(stderr.fileno()).st_size)
                    if interrupted() or time.monotonic() - started >= timeout:
                        error = "measurement interrupted" if interrupted() else "measurement timed out"
                        progress(f"{error} | checking process and lane release", permanent=True)
                        try:
                            _, children = observe_process_family(child.pid)
                            lane_groups = [pid for pid in children if os.getpgid(pid) == pid]
                        except (ForksyncError, OSError):
                            lane_groups = None
                        child.send_signal(signal.SIGINT)
                        try:
                            code = child.wait(timeout=25)
                        except subprocess.TimeoutExpired:
                            if child.poll() is None and os.getpgid(child.pid) == child.pid:
                                os.killpg(child.pid, signal.SIGKILL)
                            code = child.wait(timeout=5)
                        break
            child_gone = group_gone(child.pid)
    except ForksyncError:
        raise
    except (OSError, subprocess.TimeoutExpired) as exc:
        error = str(exc)
    finally:
        after = repository.observe()
        git_after = _git_identity(repository)
    stdout_data = stdout_path.read_bytes() if stdout_path.exists() else b""
    stderr_data = stderr_path.read_bytes() if stderr_path.exists() else b""
    workspace_preserved = (identity(before.snapshot()) == identity(after.snapshot()) and after.clean)
    git_preserved = git_after == git_before
    own_group_absent = bool(spawned and child_gone)
    lanes_observed = lane_groups is not None
    lanes_absent = bool(lanes_observed and all(_group_absent(pid) for pid in lane_groups))
    safe_release = bool(spawned and type(code) is int and own_group_absent and lanes_absent
                        and workspace_preserved and git_preserved)
    receipt = {
        "receipt_id": effect_id,
        "batch_id": "local-f0-measurement",
        "candidate_commit": fork,
        "candidate_tree": tree,
        "recipe_sha256": recipe["sha256"],
        "recipe_metadata_sha256": identity(recipe),
        "argv": recipe["argv"],
        "cwd": str(repository.checkout),
        "exit_code": code,
        "exit_observed": type(code) is int,
        "process": process,
        "stdout": _retain_artifact(store, stdout_data, "log"),
        "stderr": _retain_artifact(store, stderr_data, "log"),
        "archive": None,
        "gaps": [],
        "execution_complete": False,
        "cleanup_verified": False,
        "archive_cleanup_verified": False,
        "process_cleanup_verified": safe_release,
        "safe_release": safe_release,
        "spawned": spawned,
        "process_group_absent": own_group_absent,
        "observed_lane_groups": lane_groups,
        "lane_groups_observed": lanes_observed,
        "lane_groups_absent": lanes_absent,
        "workspace_before_sha256": identity(before.snapshot()),
        "workspace_after_sha256": identity(after.snapshot()),
        "workspace_preserved": workspace_preserved,
        "git_before": git_before,
        "git_after": git_after,
        "git_preserved": git_preserved,
        "created_at": time.time(),
        "active_seconds": time.monotonic() - started,
        "progress_log": str(progress.path),
    }
    if error:
        receipt["gaps"].append(error)
    if not own_group_absent or type(code) is not int:
        receipt["gaps"].append(error or "measurement exit or child cleanup is unknown")
    if not lanes_observed:
        receipt["gaps"].append("observed measurement lane inventory is unknown")
    elif not lanes_absent:
        receipt["gaps"].append("an observed measurement lane group remains")
    if not workspace_preserved:
        receipt["gaps"].append("measurement did not preserve the exact workspace")
    if not git_preserved:
        receipt["gaps"].append("measurement changed repository refs or local configuration")
    archive_clean = False
    archive_raw = None
    try:
        path, = stdout_data.decode().splitlines()
        archive_raw = read_emitted_archive(Path(path))
        receipt["archive"] = _retain_artifact(store, archive_raw, "zip")
        if isinstance(code, int):
            verified = extract_archive(archive_raw, fork, tree, recipe["sha256"], exit_code=code)
            receipt["gaps"].extend(verified["gaps"])
            archive_clean = verified["cleanup_verified"]
            receipt["archive_cleanup_verified"] = archive_clean
            receipt["execution_complete"] = verified["execution_complete"]
        else:
            receipt["gaps"].append("measurement has no durable child exit")
    except (OSError, ValueError) as exc:
        receipt["gaps"].append(f"measurement archive unavailable: {exc}")
    receipt["cleanup_verified"] = bool(archive_clean and safe_release)
    receipt["execution_complete"] = bool(receipt["execution_complete"] and receipt["cleanup_verified"]
                                         and not receipt["gaps"] and isinstance(code, int))
    receipt_ref = write_once(root / "receipt.json", canonical(receipt).encode())
    completed_record = None
    if receipt["execution_complete"]:
        source = {"kind": "measurement", "effect_id": effect_id, "path": str(root)}
        evidence = _new_evidence_record(store, fork, tree, recipe["sha256"], archive_raw, code, source)
        completed_record = dict(record, status="completed", process=process, receipt=receipt,
                                receipt_ref=receipt_ref, finished_at=time.time(),
                                result={"exit_code": code, "execution_complete": True,
                                        "cleanup_verified": True, "safe_release": True})
        store.local_set("measurement", completed_record)
        progress(f"Measurement complete | exit {code} | cleanup verified | log {progress.path}", permanent=True)
        return evidence, code
    record.update(status="incomplete", process=process, receipt=receipt, receipt_ref=receipt_ref,
                  finished_at=time.time(), safe_release=safe_release)
    store.local_set("measurement", record)
    if error:
        progress(f"Measurement incomplete | {error} | exit {code} | safe_release={safe_release} | log {progress.path}",
                 permanent=True)
    else:
        progress(f"Measurement incomplete | exit {code} | safe_release={safe_release} | log {progress.path}",
                 permanent=True)
    if interrupted() or error == "measurement interrupted":
        action = (f"inspect retained logs at {progress.path}; rerun {measurement_command(record)} to authorize a fresh attempt after the stopped measurement"
                  if safe_release else
                  f"keep the checkout exclusive and inspect retained logs at {progress.path}; no fresh attempt or replacement evidence is accepted while process, lane cleanup or workspace proof is unknown")
        hold("DIRECTED_MEASUREMENT_INTERRUPTED",
             "the F0 measurement was interrupted before a complete verified receipt", action)
    detail = "; ".join(receipt["gaps"][:3]) or "measurement execution or cleanup is incomplete"
    if safe_release:
        hold("DIRECTED_F0_INCOMPLETE",
             f"the F0 measurement did not produce a complete verified receipt: {detail}",
             f"inspect retained logs at {progress.path}; authorize a fresh attempt with {measurement_command(record)}, or supply a verified exact --f0-evidence ZIP")
    hold("DIRECTED_MEASUREMENT_UNRESOLVED",
         f"the F0 measurement is incomplete and writer release is not positively established: {detail}",
         f"keep the checkout exclusive and inspect retained logs at {progress.path}; no fresh attempt or replacement evidence is accepted until cleanup is proven")


def prepare_first_run(repository, store, lock, *, target, scope=None, settings_source=None,
                      destination=None, upstream=None, mandatory_repair=None, approve=False,
                      evidence=None, recover_measurement=False, measure_f0=False, interrupted=lambda: False):
    """Discover inputs, obtain approval, recover/retain evidence and build validated config."""
    if store.batch() is not None:
        hold("DIRECTED_BATCH_EXISTS", "an existing directed batch needs reconciliation", "use directed status or resume")
    observation = repository.observe()
    if observation.branch is None:
        _invalid("DIRECTED_SOURCE_BRANCH_REQUIRED", "the prepared fork must be on a local source branch",
                 "check out the prepared fork branch before starting the first update")
    if not observation.clean or observation.head is None:
        _invalid("DIRECTED_START_DIRTY", "the prepared fork checkout must be clean at its branch tip",
                 "commit or preserve your changes before starting the first update")
    source_branch, fork = observation.branch, observation.head
    tree = observation.tree
    target = resolve_target_commit(repository, target)
    bases = merge_base_candidates(repository, fork, target)
    if upstream is not None:
        selected = resolve_target_commit(repository, upstream)
        if selected not in bases:
            _invalid("DIRECTED_BASE_INVALID", "--upstream is not a unique verified common base of the fork and target",
                     "choose one of the common bases listed in the status or resolve the history")
        base = selected
    elif len(bases) == 1:
        base = bases[0]
    else:
        try:
            print("Multiple common bases exist between F0 and target:", file=sys.stderr)
            for candidate in bases:
                print(f"  {candidate}", file=sys.stderr)
            print(file=sys.stderr, flush=True)
        except (OSError, ValueError):
            pass
        answer = _prompt_line("Enter the verified common base U0 commit: ", interrupted=interrupted).strip()
        if not answer:
            _invalid("DIRECTED_BASE_AMBIGUOUS",
                     "the unique common base is ambiguous: " + ", ".join(bases),
                     "supply --upstream with one of the verified common bases")
        try:
            selected = resolve_target_commit(repository, answer)
        except ForksyncError:
            _invalid("DIRECTED_BASE_INVALID", "the selected common base is not a local commit")
        if selected not in bases:
            _invalid("DIRECTED_BASE_INVALID", "the selected commit is not one of the common bases")
        base = selected
    if base == fork or not repository.is_ancestor(base, fork):
        _invalid("DIRECTED_PAIR_INVALID", "the accepted fork must strictly descend from the common base U0")
    try:
        verify_endpoint_interval(repository, base_upstream=base, endpoint=target, target=target)
    except ForksyncError as exc:
        hold("DIRECTED_PAIR_INVALID", exc.message, exc.next_action or "select a descendant endpoint")
    destination = DEFAULT_DESTINATION if destination is None else destination
    _validate_destination(repository, destination, source_branch, fork)
    for path in (*KNOWLEDGE.values(), VALIDATION_AUTHORITY, CONSTITUTION):
        try:
            tracked_text(repository, fork, path)
        except (OSError, ValueError) as exc:
            _invalid("DIRECTED_INPUT_MISSING", f"required tracked OpenCode {path} is missing or invalid: {exc}",
                     "prepare the tracked fork authority at the prepared fork tip")
    if scope is not None and not str(scope).strip():
        _invalid("DIRECTED_SCOPE_REQUIRED", "supply a nonempty --scope for the update")
    explicit_scope = scope if scope is not None else default_scope()
    if mandatory_repair is not None and not str(mandatory_repair).strip():
        _invalid("DIRECTED_REPAIR_REQUIRED", "a named mandatory F0 repair must be nonempty")

    retained = local_settings(store, repository)
    selected_source = None
    if settings_source is not None:
        selected_source = load_source(settings_source, repository)
        if retained is not None:
            if not same_settings(retained, selected_source):
                _invalid("DIRECTED_SETTINGS_DRIFT",
                         "the selected settings source differs from this repository's retained local settings",
                         "use an explicit directed configuration for changed settings")
            settings = retained
        else:
            settings = selected_source
    elif retained is not None:
        settings = retained
    else:
        settings = first_settings(repository, approve=approve, interrupted=interrupted)

    runtime = settings["settings"]["runtime"]
    env = settings["settings"]["validation"]["environment"]
    timeout = settings["settings"]["validation"]["timeout_seconds"]
    validate_environment(env)
    try:
        recipe_plan, _ = resolve_validation(repository.checkout, fork, store.root / "local" / "plan-recipe",
                                            {"recipe": RECIPE, "environment": env, "timeout_seconds": timeout})
    except (OSError, ValueError, TypeError, ForksyncError) as exc:
        _invalid("DIRECTED_INPUT_MISSING", f"tracked {RECIPE} could not be prepared from F0: {exc}",
                 "prepare the tracked native recipe at the prepared fork tip")
    recipe_sha = recipe_plan["sha256"]

    previous_measurement = store.local_get("measurement")
    if not isinstance(previous_measurement, dict):
        previous_measurement = None
    stopped_incomplete = None
    if previous_measurement is not None:
        mstate = measurement_state(previous_measurement, repository)
        if mstate["state"] in {"pending", "starting", "lost", "live", "unknown_writer", "unknown_incomplete"}:
            _require_released_measurement(previous_measurement, repository)
        if mstate["state"] == "stopped_incomplete":
            stopped_incomplete = previous_measurement

    explicit_evidence = None
    if evidence is not None:
        try:
            candidate = Path(evidence).expanduser()
            if not candidate.is_absolute():
                candidate = Path.cwd() / candidate
            resolved = candidate.resolve(strict=True)
            raw = protected_bytes(resolved)
        except (OSError, ValueError) as exc:
            _invalid("DIRECTED_EVIDENCE_INVALID", f"F0 evidence source is unreadable: {exc}",
                     "supply a readable verified native F0 receipt")
        verified = _verify_evidence_archive(raw, fork, tree, recipe_sha)
        explicit_evidence = {
            "raw": raw, "sha256": digest(raw), "source": {"kind": "file", "path": str(resolved)},
            "exit_code": verified["exit_code"],
        }
    local_evidence = None
    if explicit_evidence is None:
        local_evidence = _lookup_local_evidence(store, fork, tree, recipe_sha)

    recovery_plan = None
    measurement_resolution = None
    reusable_payload = None
    if stopped_incomplete is not None:
        prior_log = measurement_state(stopped_incomplete, repository).get("log_path")
        if explicit_evidence is not None:
            recovery_plan = {"action": "external-verified-evidence", "prior_effect_id": stopped_incomplete.get("effect_id"),
                             "prior_log": prior_log}
            measurement_resolution = "superseded-by-verified-f0-evidence"
        elif local_evidence is not None:
            recovery_plan = {"action": "retained-verified-evidence", "prior_effect_id": stopped_incomplete.get("effect_id"),
                             "prior_log": prior_log}
            measurement_resolution = "superseded-by-retained-f0-evidence"
        else:
            reusable_payload = _reusable_measurement_receipt(stopped_incomplete, fork, tree, recipe_sha)
            if reusable_payload is not None:
                recovery_plan = {"action": "reused-complete-receipt", "prior_effect_id": stopped_incomplete.get("effect_id"),
                                 "prior_log": prior_log}
                measurement_resolution = "reused-verified-measurement-receipt"
            elif recover_measurement:
                recovery_plan = {"action": "fresh-attempt", "prior_effect_id": stopped_incomplete.get("effect_id"),
                                 "prior_log": prior_log}
                measurement_resolution = "operator-authorized-fresh-attempt"
            else:
                retry_command = (f"forksync directed run --checkout {repository.checkout} "
                                 f"--target {target} --recover-measurement")
                hold("DIRECTED_MEASUREMENT_INCOMPLETE",
                     "an earlier stopped F0 measurement needs explicit operator recovery before migration",
                     f"inspect retained logs at {prior_log}; rerun with {retry_command} to authorize a fresh attempt, or supply a verified exact --f0-evidence ZIP")

    # Missing evidence is not a green result. The operator can approve deferral
    # of initial measurement only; any known failure and interrupted attempt
    # still follows the existing measurement/repair/recovery rules.
    defer_f0 = (explicit_evidence is None and local_evidence is None and reusable_payload is None
                and stopped_incomplete is None and not (measure_f0 or recover_measurement or mandatory_repair)
                and (previous_measurement is None or previous_measurement.get("status") == "not_started"))
    if explicit_evidence is not None:
        evidence_info = {"reused": True, "source": explicit_evidence["source"], "commit": fork, "tree": tree,
                         "recipe_sha256": recipe_sha, "exit_code": explicit_evidence["exit_code"],
                         "execution_complete": True, "cleanup_verified": True}
        known_exit = explicit_evidence["exit_code"]
    elif local_evidence is not None:
        record, _ = local_evidence
        evidence_info = {"reused": True, "source": record.get("source"), "commit": fork, "tree": tree,
                         "recipe_sha256": recipe_sha, "exit_code": record["exit_code"],
                         "execution_complete": True, "cleanup_verified": True,
                         "archive": record["archive"]}
        known_exit = record["exit_code"]
    elif reusable_payload is not None:
        raw, exit_code = reusable_payload
        evidence_info = {"reused": True,
                         "source": {"kind": "measurement-recovery", "effect_id": stopped_incomplete.get("effect_id")},
                         "commit": fork, "tree": tree, "recipe_sha256": recipe_sha,
                         "exit_code": exit_code, "execution_complete": True, "cleanup_verified": True}
        known_exit = exit_code
    elif defer_f0:
        evidence_info = {"reused": False, "measurement_required": False, "status": "unmeasured",
                         "commit": fork, "tree": tree, "recipe_sha256": recipe_sha,
                         "validation_authority_sha256": digest(tracked_text(repository, fork, VALIDATION_AUTHORITY)),
                         "exit_code": None, "required_final_exit": 0,
                         "timing": "defer F0; compare only if materially necessary"}
        known_exit = None
    else:
        evidence_info = {"reused": False, "measurement_required": True, "commit": fork, "tree": tree,
                         "recipe": RECIPE, "recipe_sha256": recipe_sha,
                         "environment": env, "timeout_seconds": timeout,
                         "log_directory": str(store.root / "local" / "measurements")}
        known_exit = None
    if recovery_plan is not None:
        evidence_info["recovery"] = recovery_plan
    if known_exit is not None and known_exit != 0 and not (mandatory_repair and mandatory_repair.strip()):
        _invalid("DIRECTED_F0_REPAIR_REQUIRED",
                 f"the verified F0 evidence has exit {known_exit}; it requires an explicit named mandatory repair under FR-011",
                 "rerun with --mandatory-repair TEXT naming the mandatory F0 defect (no automatic waiver)")
    base_scope = explicit_scope
    scope_candidate = (_mandatory_repair_text(base_scope, mandatory_repair)
                       if (mandatory_repair and mandatory_repair.strip()) else base_scope)
    if defer_f0:
        scope_candidate += (
            "\nF0 TIMING (FR-011): The operator approves deferral of the initial full F0 measurement, "
            "including any such timing requirement in the tracked validation guide. F0 has no observed pass or fail. "
            "Use exact F0 comparisons only when needed to resolve a material uncertainty; never infer or waive "
            "a preexisting failure. Full exact final native validation must exit zero with complete execution and "
            "verified cleanup, followed by independent final ACCEPT. Preserve every other validation obligation."
        )
    plan = {
        "kind": "first_update",
        "repository": str(repository.checkout),
        "source_branch": source_branch,
        "baseline": {"U0": base, "F0": fork},
        "endpoint": target,
        "ultimate_target": target,
        "destination_branch": destination,
        "roles": {"implement": runtime["implement"], "accept": runtime["accept"]},
        "limits": {"batch": settings["settings"]["limits"], "runtime": runtime["limits"]},
        "runtime": {
            "executable": runtime["executable"],
            "profile": runtime["profile"],
            "config_dir": runtime["config_dir"],
            "config_files": runtime["config_files"],
            "config_files_sha256": settings["config_files"],
        },
        "validation": {
            "authority": VALIDATION_AUTHORITY,
            "recipe": RECIPE,
            "recipe_sha256": recipe_sha,
            "environment": env,
            "timeout_seconds": timeout,
            "allow_inherited_preexisting": False,
        },
        "knowledge": dict(KNOWLEDGE),
        "scope": scope_candidate,
        "settings": {
            "reused": bool(retained is not None),
            "source": settings.get("source"),
            "retention": settings.get("retention", "selected"),
        },
        "f0_evidence": evidence_info,
        "mandatory_repair": mandatory_repair.strip() if mandatory_repair else None,
    }
    confirm_plan(plan, approve=approve, interrupted=interrupted)
    if interrupted():
        hold("DIRECTED_INTERRUPTED", "stopped before starting the first update", "rerun directed run to approve and start")
    remember_settings(store, settings)
    if stopped_incomplete is not None:
        if reusable_payload is not None:
            raw, exit_code = reusable_payload
            evidence_record = _new_evidence_record(
                store, fork, tree, recipe_sha, raw, exit_code,
                {"kind": "measurement-recovery", "effect_id": stopped_incomplete.get("effect_id")})
            evidence_record_exit = exit_code
        elif explicit_evidence is not None:
            evidence_record = _new_evidence_record(store, fork, tree, recipe_sha, explicit_evidence["raw"],
                                                   explicit_evidence["exit_code"], explicit_evidence["source"])
            evidence_record_exit = explicit_evidence["exit_code"]
        elif local_evidence is not None:
            evidence_record, _ = local_evidence
            evidence_record_exit = evidence_record["exit_code"]
        else:
            evidence_record = None
            evidence_record_exit = None
        archive_measurement(store, stopped_incomplete, measurement_resolution)
    elif explicit_evidence is not None:
        evidence_record = _new_evidence_record(store, fork, tree, recipe_sha, explicit_evidence["raw"],
                                               explicit_evidence["exit_code"], explicit_evidence["source"])
        evidence_record_exit = explicit_evidence["exit_code"]
    elif local_evidence is not None:
        evidence_record, _ = local_evidence
        evidence_record_exit = evidence_record["exit_code"]
    else:
        evidence_record = None
        evidence_record_exit = None
        if previous_measurement is not None and previous_measurement.get("status") == "not_started":
            archive_measurement(store, previous_measurement, "abandoned-not-started")
        elif previous_measurement is not None and previous_measurement.get("status") == "completed":
            hold("DIRECTED_EVIDENCE_INVALID", "the completed measurement has no reusable retained evidence",
                 "inspect retained measurement files before starting another update")
    if evidence_record is None and not defer_f0:
        evidence_record, exit_code = _execute_measurement(
            store, lock, repository, fork, tree, env, timeout, interrupted, target=target)
        if exit_code != 0 and not (mandatory_repair and mandatory_repair.strip()):
            _invalid("DIRECTED_F0_REPAIR_REQUIRED",
                     f"the measured F0 receipt has exit {exit_code}; it requires an explicit named mandatory repair under FR-011",
                     "rerun with --mandatory-repair TEXT naming the mandatory F0 defect (no automatic waiver)")
    else:
        exit_code = evidence_record_exit
    if interrupted():
        hold("DIRECTED_INTERRUPTED", "stopped before creating the directed batch",
             "rerun directed run; retained settings and any verified F0 evidence will be reused")
    reference = ({
        "id": "f0",
        "path": evidence_record["archive"]["path"],
        "sha256": evidence_record["archive"]["sha256"],
        "candidate_commit": fork,
        "candidate_tree": tree,
    } if evidence_record is not None else None)
    config = {
        "schema_version": 1,
        "project_id": _project_id(repository),
        "checkout": str(repository.checkout),
        "accepted_upstream": base,
        "accepted_fork": fork,
        "endpoint": target,
        "ultimate_target": target,
        "destination_branch": destination,
        "knowledge": dict(KNOWLEDGE),
        "validation": {
            "authority": VALIDATION_AUTHORITY,
            "recipe": RECIPE,
            "environment": env,
            "timeout_seconds": timeout,
            "policy": {
                "allow_inherited_preexisting": False,
                "reference_receipts": [reference] if reference else [],
                "qualification": {
                    "accepted_upstream": base,
                    "accepted_fork": fork,
                    "endpoint": target,
                    "reference_receipt_ids": ["f0"] if reference else [],
                    "approved_scope": scope_candidate,
                    **({"f0_measurement": "deferred"} if defer_f0 else {}),
                },
            },
        },
        "runtime": runtime,
        "limits": settings["settings"]["limits"],
        "skip_implement": False,
    }
    try:
        data = _load(config, repository, None, None, retained=reference, allow_deferred=defer_f0)
    except ForksyncError as exc:
        hold("DIRECTED_CONFIG_INVALID", exc.message, exc.next_action)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        _invalid("DIRECTED_CONFIG_INVALID", str(exc))
    return DirectedConfig(data, None, True, approved_runtime_files=settings["config_files"])
