"""Prepare the first directed update from a clean prepared fork.

The operator confirms one concise plan covering the exact baseline, endpoint,
destination, retained settings, limits, validation and full contract scope.
No external run JSON, archive copying or separate init is needed.
"""

from copy import deepcopy
from pathlib import Path
import os
import re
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
from .settings import load_source, local_settings, remember_settings, same_settings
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
    """Resolve an unambiguous local commit abbreviation and pin its full OID."""
    if not isinstance(value, str) or not TARGET_ABBREVIATION.fullmatch(value.strip()):
        _invalid("DIRECTED_TARGET_INVALID", "target must be a local hexadecimal commit abbreviation",
                 "supply an unambiguous local commit ID (not a branch name or HEAD)")
    text = value.strip().lower()
    resolved = repository.run(["rev-parse", "--verify", "--end-of-options", text], allowed=(0, 1, 128))
    if resolved.returncode != 0:
        candidates = repository.run(["rev-parse", "--disambiguate=" + text], allowed=(0, 1)).stdout.decode().split()
        if candidates:
            _invalid("DIRECTED_TARGET_AMBIGUOUS",
                     "target abbreviation is ambiguous: " + ", ".join(candidates),
                     "supply a longer unambiguous local commit abbreviation")
        _invalid("DIRECTED_TARGET_INVALID", "target is not an unambiguous local commit",
                 "fetch or select an available local commit")
    full = resolved.stdout.decode("ascii", "replace").strip()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", full) or repository.object_type(full) != "commit":
        _invalid("DIRECTED_TARGET_INVALID", "target does not identify a local commit",
                 "supply an exact local commit ID")
    return full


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


def _prompt_line(prompt):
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


def confirm_plan(plan, *, approve):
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
    if approve:
        return
    answer = _prompt_line("Approve this exact plan? [y/N] ")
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


def _execute_measurement(store, lock, repository, fork, tree, environment, timeout, interrupted):
    """Run the exact F0 native recipe with intent-before-effect and no replay."""
    prior = store.local_get("measurement")
    if isinstance(prior, dict):
        status = prior.get("status")
        if status == "pending":
            _invalid("DIRECTED_MEASUREMENT_UNRESOLVED",
                     "an earlier F0 measurement has no reconciled outcome; it is never replayed",
                     f"inspect the retained measurement at {prior.get('streams')} before explicit recovery")
        if status == "incomplete":
            _invalid("DIRECTED_MEASUREMENT_INCOMPLETE",
                     "an earlier incomplete F0 measurement blocks migration",
                     f"inspect the retained measurement at {prior.get('streams')}")
    observation = repository.observe()
    if observation.head != fork or observation.tree != tree or not observation.clean or observation.branch is None:
        _invalid("DIRECTED_START_DIRTY", "F0 measurement requires a clean checkout at the accepted fork tip",
                 "return the checkout to the clean fork tip before measuring")
    effect_id = uuid4().hex
    root = store.root / "local" / "measurements" / effect_id
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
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
        "recipe_sha256": recipe["sha256"],
        "recipe_metadata_sha256": identity(recipe),
        "argv": recipe["argv"],
        "cwd": str(repository.checkout),
        "streams": str(root),
        "started_at": time.time(),
    }
    # Intent is durable before any external invocation. A lost outcome blocks
    # replay because no second invocation is inferred from missing evidence.
    store.local_set("measurement", record)
    stdout_path, stderr_path = root / "stdout", root / "stderr"
    started = time.monotonic()
    code = None
    error = None
    child_gone = False
    lane_groups = []
    process = None
    child = None
    try:
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            if interrupted():
                record.update(status="not_started", error="measurement stopped before launch")
                store.local_set("measurement", record)
                hold("DIRECTED_INTERRUPTED", "stopped before launching the F0 measurement",
                     "rerun directed run to approve and measure F0")
            child = subprocess.Popen(recipe["argv"], cwd=str(repository.checkout), stdin=subprocess.DEVNULL,
                                     stdout=stdout, stderr=stderr, start_new_session=True,
                                     pass_fds=(lock._fd,))
            process = {"pid": child.pid, "pgid": child.pid, "started_at": time.time()}
            try:
                observed = observe_process(child.pid)
                process.update(process_start=observed.process_start, owner_uid=observed.owner_uid,
                               executable=str(observed.executable_realpath))
            except ForksyncError:
                pass
            record.update(process=process)
            store.local_set("measurement", record)
            while True:
                try:
                    code = child.wait(timeout=0.2)
                    if interrupted():
                        error = "measurement interrupted"
                    break
                except subprocess.TimeoutExpired:
                    if interrupted() or time.monotonic() - started >= timeout:
                        error = "measurement interrupted" if interrupted() else "measurement timed out"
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
            if lane_groups is None or not all(group_gone(pid) for pid in lane_groups):
                child_gone = False
    except ForksyncError:
        raise
    except (OSError, subprocess.TimeoutExpired) as exc:
        error = str(exc)
    finally:
        after = repository.observe()
        git_after = _git_identity(repository)
    stdout_data = stdout_path.read_bytes() if stdout_path.exists() else b""
    stderr_data = stderr_path.read_bytes() if stderr_path.exists() else b""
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
        "process": process,
        "stdout": _retain_artifact(store, stdout_data, "log"),
        "stderr": _retain_artifact(store, stderr_data, "log"),
        "archive": None,
        "gaps": [],
        "execution_complete": False,
        "cleanup_verified": False,
        "workspace_before_sha256": identity(before.snapshot()),
        "workspace_after_sha256": identity(after.snapshot()),
        "created_at": time.time(),
        "active_seconds": time.monotonic() - started,
        "observed_lane_groups": lane_groups if error else [],
    }
    if error:
        receipt["gaps"].append(error)
    if not child_gone or code is None:
        receipt["gaps"].append(error or "measurement exit or child cleanup is unknown")
    if receipt["workspace_before_sha256"] != receipt["workspace_after_sha256"] or not after.clean:
        receipt["gaps"].append("measurement did not preserve the exact workspace")
    if git_after != git_before:
        receipt["gaps"].append("measurement changed repository refs or local configuration")
    evidence_clean = False
    archive_raw = None
    try:
        path, = stdout_data.decode().splitlines()
        archive_raw = read_emitted_archive(Path(path))
        receipt["archive"] = _retain_artifact(store, archive_raw, "zip")
        if isinstance(code, int):
            verified = extract_archive(archive_raw, fork, tree, recipe["sha256"], exit_code=code)
            receipt["gaps"].extend(verified["gaps"])
            evidence_clean = verified["cleanup_verified"]
            receipt["execution_complete"] = verified["execution_complete"]
        else:
            receipt["gaps"].append("measurement has no durable child exit")
    except (OSError, ValueError) as exc:
        receipt["gaps"].append(f"measurement archive unavailable: {exc}")
    receipt["cleanup_verified"] = bool(child_gone and evidence_clean and code is not None)
    receipt["execution_complete"] = bool(receipt["execution_complete"] and not receipt["gaps"])
    receipt_ref = write_once(root / "receipt.json", canonical(receipt).encode())
    store.local_set("measurement", dict(record, status="incomplete", receipt=receipt, receipt_ref=receipt_ref))
    if interrupted() or error == "measurement interrupted":
        hold("DIRECTED_MEASUREMENT_INTERRUPTED",
             "the F0 measurement was interrupted before a complete verified receipt",
             f"inspect the retained measurement at {root}; an incomplete measurement blocks migration and is not replayed")
    if not (receipt["execution_complete"] and receipt["cleanup_verified"] and not receipt["gaps"]
            and isinstance(code, int)):
        detail = "; ".join(receipt["gaps"][:3]) or "measurement execution or cleanup is incomplete"
        hold("DIRECTED_F0_INCOMPLETE",
             f"the F0 measurement did not produce a complete verified receipt: {detail}",
             f"inspect retained logs and archive at {root}; an incomplete measurement blocks migration and is never replayed")
    source = {"kind": "measurement", "effect_id": effect_id, "path": str(root)}
    evidence = _new_evidence_record(store, fork, tree, recipe["sha256"], archive_raw, code, source)
    store.local_set("measurement", dict(record, status="completed", receipt=receipt, receipt_ref=receipt_ref,
                                        result={"exit_code": code, "execution_complete": True,
                                                "cleanup_verified": True}))
    return evidence, code


def prepare_first_run(repository, store, lock, *, target, scope=None, settings_source=None,
                      destination=None, upstream=None, mandatory_repair=None, approve=False,
                      evidence=None, interrupted=lambda: False):
    """Discover inputs, obtain approval, retain settings/evidence and build config."""
    if store.batch() is not None:
        hold("DIRECTED_BATCH_EXISTS", "an existing directed batch needs reconciliation", "use directed status or resume")
    previous_measurement = store.local_get("measurement")
    if isinstance(previous_measurement, dict):
        if previous_measurement.get("status") == "pending":
            hold("DIRECTED_MEASUREMENT_UNRESOLVED",
                 "an earlier F0 measurement has no reconciled outcome; it is never replayed",
                 f"inspect the retained measurement at {previous_measurement.get('streams')} before explicit recovery")
        if previous_measurement.get("status") == "incomplete":
            hold("DIRECTED_MEASUREMENT_INCOMPLETE",
                 "an earlier incomplete F0 measurement blocks migration",
                 f"inspect the retained measurement at {previous_measurement.get('streams')}")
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
        answer = _prompt_line("Enter the verified common base U0 commit: ").strip()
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
        source_path = _prompt_line(
            "No approved local settings are retained. Enter a trusted settings source "
            "(directed config JSON or prior checkout path): ").strip()
        if not source_path:
            _invalid("DIRECTED_SETTINGS_REQUIRED",
                     "no approved local settings are retained and no trusted settings source was selected",
                     "pass --settings-source PATH once (a directed config JSON or prior checkout)")
        settings = load_source(source_path, repository)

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

    explicit_path = evidence
    explicit_evidence = None
    if explicit_path is not None:
        try:
            candidate = Path(explicit_path).expanduser()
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
    else:
        evidence_info = {"reused": False, "measurement_required": True, "commit": fork, "tree": tree,
                         "recipe": RECIPE, "recipe_sha256": recipe_sha,
                         "environment": env, "timeout_seconds": timeout}
        known_exit = None
    if known_exit is not None and known_exit != 0 and not (mandatory_repair and mandatory_repair.strip()):
        _invalid("DIRECTED_F0_REPAIR_REQUIRED",
                 f"the verified F0 evidence has exit {known_exit}; it requires an explicit named mandatory repair under FR-011",
                 "rerun with --mandatory-repair TEXT naming the mandatory F0 defect (no automatic waiver)")
    base_scope = explicit_scope
    scope_candidate = (_mandatory_repair_text(base_scope, mandatory_repair)
                       if (mandatory_repair and mandatory_repair.strip()) else base_scope)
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
    confirm_plan(plan, approve=approve)
    if interrupted():
        hold("DIRECTED_INTERRUPTED", "stopped before starting the first update", "rerun directed run to approve and start")
    remember_settings(store, settings)
    if explicit_evidence is not None:
        record = _new_evidence_record(store, fork, tree, recipe_sha, explicit_evidence["raw"],
                                      explicit_evidence["exit_code"], explicit_evidence["source"])
        evidence_record, exit_code = record, explicit_evidence["exit_code"]
    elif local_evidence is not None:
        record, _ = local_evidence
        evidence_record, exit_code = record, record["exit_code"]
    else:
        evidence_record, exit_code = _execute_measurement(
            store, lock, repository, fork, tree, env, timeout, interrupted)
        if exit_code != 0 and not (mandatory_repair and mandatory_repair.strip()):
            _invalid("DIRECTED_F0_REPAIR_REQUIRED",
                     f"the measured F0 receipt has exit {exit_code}; it requires an explicit named mandatory repair under FR-011",
                     "rerun with --mandatory-repair TEXT naming the mandatory F0 defect (no automatic waiver)")
    if interrupted():
        hold("DIRECTED_INTERRUPTED", "stopped before creating the directed batch",
             "rerun directed run; retained settings and verified F0 evidence will be reused")
    final_scope = (_mandatory_repair_text(explicit_scope, mandatory_repair)
                   if (mandatory_repair and mandatory_repair.strip()) else explicit_scope)
    reference = {
        "id": "f0",
        "path": evidence_record["archive"]["path"],
        "sha256": evidence_record["archive"]["sha256"],
        "candidate_commit": fork,
        "candidate_tree": tree,
    }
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
                "reference_receipts": [reference],
                "qualification": {
                    "accepted_upstream": base,
                    "accepted_fork": fork,
                    "endpoint": target,
                    "reference_receipt_ids": ["f0"],
                    "approved_scope": final_scope,
                },
            },
        },
        "runtime": runtime,
        "limits": settings["settings"]["limits"],
        "skip_implement": False,
    }
    try:
        data = _load(config, repository, None, None, retained=reference)
    except ForksyncError as exc:
        hold("DIRECTED_CONFIG_INVALID", exc.message, exc.next_action)
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        _invalid("DIRECTED_CONFIG_INVALID", str(exc))
    return DirectedConfig(data, None, True)
