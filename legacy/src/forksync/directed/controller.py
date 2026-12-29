"""One durable directed loop for initialization, engineering and promotion."""

from contextlib import ExitStack, contextmanager, nullcontext
import os
from pathlib import Path
from io import BytesIO
from zipfile import BadZipFile, ZipFile
import signal
import time
from uuid import uuid4

from ..git_engine import GitRepository
from ..outcomes import ForksyncError, Hold
from ..runtime.native import ProcessIdentityUnavailable, observe_process
from ..runtime.session import (check_continuation, export_session, material_tail, observe_quiescence,
                               prepare_prompt_intent, verify_export, verify_messages)
from ..selected_endpoint import verify_endpoint_interval
from ..store import RepositoryLock
from ..validation_recipe import prepare_validation, resolve_validation, verify_validation
from . import native
from .config import DirectedConfig, LOCATOR, freeze, tracked_text, verify_originals
from .disk import describe_disk, observe_disk, require_disk
from .gitsteps import (checked_tip, exact_workspace, git_authority, git_identity, git_matches, git_step,
                       ref, retirement_position)
from .progress import Progress, recipe_notice, turn_label
from .recovery import (CLARIFICATION_LIMIT, MODEL_RETRY_DELAYS, MODEL_UNAVAILABLE, REPORT_DEFECT,
                       next_recovery, prior_rejection, rejection, rejection_history, resume_action)
from .results import (build_invocation, check_locator, check_retry, focused_command_outcomes, new_observations,
                      clarified_sources, native_result, objections, publish_inputs, REVIEW_VERSIONS)
from .series import verify_delivery
from .state import DirectedStore, canonical, digest, hold, identity, read_evidence, unique_json
from .validation import (applicable_references, check_validation_identity, execute_recipe, interrupted_validation_cleanup,
                         preparing_validation, receipt_from_observation, reconcile_validation_stop)


INIT_OPERATIONS = {"destination_init", "draft", "activate"}
GIT_OPERATIONS = INIT_OPERATIONS | {"checkpoint", "shape", "restore", "return_checkout"}


def _retryable_empty_provider_turn(observation):
    """Retry a correlated terminal provider failure only before visible work."""
    source = observation.source
    if (observation.outcome != "failed" or observation.tool_events or observation.assistant_text
            or source.get("unsettled_background") or source.get("continuation")
            or any(row["type"] != "assistant" or any(part["type"] != "text" for part in row["parts"])
                   for row in source["messages"])):
        return False
    if observation.terminal_error_type == "provider.no-route":
        return not observation.assistant_message_ids
    # A transport close can itself create one empty failed assistant record.
    # This is a new bounded turn, never a replay of an unresolved prompt.
    error = source.get("error")
    return (observation.terminal_error_type == "provider.transport"
            and (not observation.assistant_message_ids or
                 (len(observation.assistant_message_ids) == 1 and source.get("finish") == "error"
                  and isinstance(error, dict) and error.get("type") == "provider.transport")))


def _lock(checkout):
    observation = observe_process(os.getpid())
    return RepositoryLock.acquire(checkout, owner_identity={
        "process_start": observation.process_start, "owner_uid": observation.owner_uid,
    })


def _config_for_init(path, repository, store, *, target=None, scope=None, approve=False,
                     destination=None, upstream=None, series=None,
                     mandatory_repair=None, evidence=None, interrupted):
    latest = store.batch()
    if latest and (latest["status"] not in {"accepted", "retired"} or latest["next_operation"] != "done"):
        pending = store.pending()
        if pending and pending["kind"] == "retire":
            hold("DIRECTED_RETIRE_PENDING", "retirement is pending", RETIRE_RETRY)
        hold("DIRECTED_BATCH_EXISTS", "an existing directed batch needs reconciliation", "use directed resume")
    accepted = store.accepted(latest["project_id"]) if latest else None
    if target is not None:
        if not accepted or store.pending():
            hold("DIRECTED_ACCEPTED_REQUIRED", "repeat use requires a completed local acceptance and no pending effect")
        from .first_run import _mandatory_repair_text, confirm_plan, default_scope, resolve_target_commit
        full_target = resolve_target_commit(repository, target)
        explicit_scope = scope is not None
        if explicit_scope and not str(scope).strip():
            hold("DIRECTED_SCOPE_REQUIRED", "supply a nonempty --scope for the update")
        latest_config = latest["authority"]["config"]
        if destination is not None and destination != latest_config["destination_branch"]:
            hold("DIRECTED_DESTINATION_CHANGED",
                 "an accepted-pair update keeps the recorded destination branch",
                 "keep the recorded destination, or start a fresh clone of the desired fork branch")
        if upstream is not None:
            selected_upstream = resolve_target_commit(repository, upstream)
            if selected_upstream != accepted["accepted_upstream"]:
                hold("DIRECTED_UPSTREAM_CHANGED",
                     "an accepted-pair update cannot rebind the recorded accepted upstream",
                     "select the recorded accepted upstream, or start a fresh clone of the intended fork branch")
        if evidence is not None:
            hold("DIRECTED_EVIDENCE_CHANGED",
                 "an accepted-pair update uses the recorded accepted validation receipt; --f0-evidence is not accepted",
                 "use an explicit directed configuration for alternate evidence")
        if mandatory_repair is not None and not str(mandatory_repair).strip():
            hold("DIRECTED_REPAIR_REQUIRED", "a named mandatory repair must be nonempty")
        accepted_batch = store.batch(accepted["batch_id"])
        accepted_config = accepted_batch["authority"]["config"] if accepted_batch else latest_config
        effective_scope = scope if explicit_scope else default_scope(
            accepted_config.get("knowledge"), accepted_config.get("validation"))
        if mandatory_repair and str(mandatory_repair).strip():
            effective_scope = _mandatory_repair_text(effective_scope, mandatory_repair)
        config = DirectedConfig.repeat(repository, store, accepted, latest, full_target, effective_scope, series)
        observation = repository.observe()
        if observation.branch is None or not observation.clean:
            hold("DIRECTED_START_DIRTY",
                 "the accepted-pair update requires a clean checkout at the recorded accepted fork",
                 "preserve any local changes and check out the exact accepted fork on a local branch before retrying")
        if observation.head != config.data["accepted_fork"]:
            hold("DIRECTED_START_DIRTY",
                 "the clean source branch differs from the recorded accepted fork",
                 "for a new product-commit baseline, start a fresh clone of this branch or check out the recorded accepted fork")
        from .settings import local_settings, settings_core_from_config
        retained = local_settings(store, repository)
        effective_core = settings_core_from_config(config.data)
        original_core = settings_core_from_config(accepted_batch["authority"]["config"]
                                                  if accepted_batch else config.data)
        refresh_bindings = False
        if retained is not None:
            def without_bindings(core):
                return {
                    "runtime": {key: value for key, value in core["runtime"].items()
                                if key not in {"implement", "accept"}},
                    "validation": core["validation"],
                    "limits": core["limits"],
                }

            if canonical(without_bindings(retained["settings"])) != canonical(without_bindings(effective_core)):
                hold("DIRECTED_SETTINGS_DRIFT",
                     "retained local settings differ from the accepted update settings",
                     "use an explicit directed configuration for changed settings")
            for role in ("implement", "accept"):
                retained_binding = retained["settings"]["runtime"][role]
                if (retained_binding != original_core["runtime"][role]
                        and retained_binding != effective_core["runtime"][role]):
                    hold("DIRECTED_SETTINGS_DRIFT",
                         f"retained {role} role binding differs from the accepted delivery",
                         "use an explicit directed configuration for changed settings")
            refresh_bindings = canonical(retained["settings"]) != canonical(effective_core)
            runtime_files = (accepted_batch["authority"].get("runtime_files")
                             if accepted_batch else latest["authority"].get("runtime_files"))
            if isinstance(runtime_files, dict) and retained["config_files"] != {
                    name: ref["sha256"] for name, ref in runtime_files.items()}:
                hold("DIRECTED_SETTINGS_DRIFT",
                     "configuration files differ from the retained accepted settings",
                     "restore the approved configuration files or use an explicit directed configuration")
        runtime = config.data["runtime"]
        reference = ((accepted_batch["details"].get("last_validation") if accepted_batch else None)
                     or latest["details"].get("last_validation") or {})
        plan = {
            "kind": "repeat_update",
            "reference_series": config.data.get("reference_series"),
            "repository": str(repository.checkout),
            "source_branch": "(recorded accepted fork)",
            "baseline": {"U0": config.data["accepted_upstream"], "F0": config.data["accepted_fork"]},
            "endpoint": full_target,
            "ultimate_target": config.data["ultimate_target"],
            "destination_branch": config.data["destination_branch"],
            "roles": {"implement": runtime["implement"], "accept": runtime["accept"]},
            "limits": {"batch": config.data["limits"], "runtime": runtime["limits"]},
            "runtime": {
                "executable": runtime["executable"], "profile": runtime["profile"],
                "config_dir": runtime["config_dir"], "config_files": runtime["config_files"],
                "config_files_sha256": {name: ref.get("sha256") for name, ref in
                                         (accepted_batch["authority"].get("runtime_files", {})
                                          if accepted_batch else latest["authority"].get("runtime_files", {})).items()},
            },
            "validation": {
                "authority": config.data["validation"]["authority"],
                "recipe": config.data["validation"]["recipe"],
                "protocol": "accepted pair recipe",
                "environment": config.data["validation"]["environment"],
                "timeout_seconds": config.data["validation"]["timeout_seconds"],
                "allow_inherited_preexisting": config.data["validation"]["policy"]["allow_inherited_preexisting"],
            },
            "knowledge": config.data["knowledge"],
            "scope": effective_scope,
            "settings": {
                "reused": True,
                "retention": "local" if retained else "accepted history",
            },
            "f0_evidence": {
                "reused": True,
                "source": "accepted validation receipt",
                "commit": config.data["accepted_fork"],
                "tree": repository.tree_of(config.data["accepted_fork"]),
                "exit_code": reference.get("exit_code"),
                "execution_complete": reference.get("execution_complete"),
                "cleanup_verified": reference.get("writers_reconciled"),
            },
            "mandatory_repair": mandatory_repair.strip() if mandatory_repair else None,
        }
        # Existing explicit --scope automation remains noninteractive; an
        # inferred full-contract update asks once for the plan approval.
        confirm_plan(plan, approve=True if explicit_scope else approve, interrupted=interrupted)
        if interrupted():
            hold("DIRECTED_INTERRUPTED", "stopped before starting the next update",
                 "rerun directed run when ready")
        if refresh_bindings and retained is not None:
            store.local_set("settings", {**retained, "settings": effective_core})
        return config, latest
    if latest and latest["status"] == "retired" and accepted is None:
        # The first batch has no accepted row. Its frozen U0 still binds later init.
        accepted = latest["authority"]["config"]
    config = DirectedConfig.load(path, repository, accepted)
    if latest and (
        config.data["project_id"] != latest["project_id"]
        or config.data["destination_branch"] != latest["authority"]["config"]["destination_branch"]
    ):
        hold("DIRECTED_DESTINATION_CHANGED", "later batches must use the recorded project and destination")
    return config, latest


def _read_context(engineering_context):
    path = Path(engineering_context).resolve(strict=True)
    data = path.read_bytes()
    if not data.decode("utf-8").strip() or b"\0" in data:
        hold("DIRECTED_CONTEXT_INVALID", "engineering context must be nonempty UTF-8 text")
    return path, data


def init_batch(checkout, config_path, *, check_legacy=None, target=None, scope=None,
               engineering_context=None, interrupted=None,
               destination=None, upstream=None, series=None, mandatory_repair=None, evidence=None,
               approve=False, recover_measurement=False, measure_f0=False):
    signals = _interrupt_event() if interrupted is None else nullcontext(interrupted)
    with signals as interrupted, _lock(checkout) as lock:
        repository = GitRepository.open(lock.layout.checkout)
        if check_legacy is None:
            from ..cli import _state_path, check_legacy_effects
            check_legacy_effects(lock, _state_path(None))
        else:
            check_legacy(lock, repository)
        with DirectedStore(lock.layout, lock=lock) as store:
            native.require_probe_cleanup(repository.layout)
            if target is not None and store.batch() is None:
                if store.db.execute("SELECT 1 FROM accepted_state LIMIT 1").fetchone():
                    hold("DIRECTED_ACCEPTED_CHANGED", "accepted state exists without a recorded batch",
                         "inspect the repository state before starting a new update")
                from .first_run import prepare_first_run
                config = prepare_first_run(
                    repository, store, lock, target=target, scope=scope,
                    destination=destination, upstream=upstream, series=series,
                    mandatory_repair=mandatory_repair, approve=approve, evidence=evidence,
                    recover_measurement=recover_measurement, measure_f0=measure_f0,
                    interrupted=interrupted)
                previous = None
            else:
                if measure_f0:
                    hold("DIRECTED_F0_MEASURE_SCOPE", "--measure-f0 is for first use before batch creation; repeat updates use the accepted final receipt")
                from .first_run import require_measurement_clear_for_mutation
                require_measurement_clear_for_mutation(store, repository, recover=recover_measurement)
                config, previous = _config_for_init(
                    config_path, repository, store, target=target, scope=scope, approve=approve,
                    destination=destination, upstream=upstream, series=series,
                    mandatory_repair=mandatory_repair, evidence=evidence, interrupted=interrupted)
            values = config.data
            fork, upstream = values["accepted_fork"], values["accepted_upstream"]
            for key in ("accepted_fork", "accepted_upstream", "endpoint", "ultimate_target"):
                if repository.resolve_commit(values[key]) != values[key]:
                    hold("DIRECTED_SOURCE_INVALID", f"{key} must identify the exact commit")
            if upstream == fork or not repository.is_ancestor(upstream, fork):
                hold("DIRECTED_PAIR_INVALID", "the accepted upstream must be a strict ancestor of the fork")
            verify_endpoint_interval(repository, base_upstream=upstream, endpoint=values["endpoint"],
                                     target=values["ultimate_target"])
            observation = repository.observe()
            if not observation.branch or observation.head != fork or not observation.clean:
                hold("DIRECTED_START_DIRTY", "init requires a clean checkout at the accepted fork")
            batch_id = f"b-{uuid4().hex}"
            destination = values["destination_branch"]
            destination_tip = checked_tip(repository, destination)
            if destination_tip not in (None, fork) or (previous and destination_tip != fork):
                hold("DIRECTED_DESTINATION_MOVED", "the destination does not match the accepted fork")
            work = values["work_branch"] or f"forksync/directed/{batch_id}"
            if work in (destination, observation.branch) or checked_tip(repository, work) is not None:
                hold("DIRECTED_WORK_BRANCH_COLLISION", "the work branch is already in use")
            visible = previous["details"]["visible"] if previous else {}
            check_locator(repository, visible)
            # Check the initial branch before the first possible destination mutation.
            from ..git_engine import OperationAuthority
            starting = OperationAuthority(values["project_id"], batch_id, batch_id, repository.checkout,
                                          upstream, fork, values["endpoint"], values["ultimate_target"],
                                          observation.branch, fork, observation.branch, fork)
            repository.verify_admission(lock, starting, require_clean=True)
            try:
                authority = (freeze(config, repository, store.root / "inputs" / batch_id, store=store)
                             if config.repeat_from else
                             freeze(config, repository, store.root / "inputs" / batch_id))
            except (OSError, ValueError, TypeError, KeyError, SyntaxError) as exc:
                hold("DIRECTED_FREEZE_FAILED", str(exc))
            details = dict(config_path=str(Path(config_path).resolve()) if config_path else None,
                           initial_branch=observation.branch, initial_destination=destination_tip,
                           destination_expected=fork, work_branch=work, visible=visible, findings={}, turns=[],
                           checkpoints=[], sessions={}, session_history=[], amendments=[], pending_knowledge=[],
                           runtime=None, consumption={"turns": 0, "validation_runs": 0, "active_seconds": 0.0})
            if engineering_context is not None:
                path, data = _read_context(engineering_context)
                details["engineering_context"] = {
                    digest(data): dict(batch_id=batch_id, source=str(path), receipt=store.receipt(batch_id, data, "md"))
                }
            if target is not None and interrupted():
                hold("DIRECTED_INTERRUPTED", "stopped before creating a new batch")
            batch = store.create(batch_id, authority, details)
            controller = Controller(repository, lock, store, batch, interrupted)
            # Keep the lock and stop signal across activation and the first prompt.
            with controller.progress:
                return controller.drive(initializing=target is None)


@contextmanager
def _interrupt_event():
    requested = False

    def mark(signum, frame):
        nonlocal requested
        requested = True

    previous = {signum: signal.signal(signum, mark) for signum in (signal.SIGUSR1, signal.SIGINT)}
    try:
        yield lambda: requested
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


RETIRE_RETRY = "retry directed retire with the same run ID and reason"
NEXT_INIT = "use directed init for a separately authorized batch"


def retire_batch(checkout, run_id, reason):
    with _lock(checkout) as lock, DirectedStore(lock.layout, lock=lock) as store:
        batch = store.batch()
        if not batch or run_id != batch["batch_id"]:
            hold("DIRECTED_BATCH_UNKNOWN", "retirement requires the exact current batch ID")
        if not reason.strip():
            hold("DIRECTED_REASON_REQUIRED", "retirement requires a nonempty reason")
        details, config = batch["details"], batch["authority"]["config"]
        repository = GitRepository.open(lock.layout.checkout)
        if batch["status"] == "retired":
            if details["retirement_reason"] != reason:
                hold("DIRECTED_REASON_CHANGED", "the recorded retirement reason differs", NEXT_INIT)
            return _status(repository, batch, store.accepted(batch["project_id"]), None)
        if batch["status"] == "accepted":
            hold("DIRECTED_ALREADY_ACCEPTED", "an accepted batch cannot be retired")
        pending = store.pending()
        if pending and (pending["kind"] != "retire" or pending["batch_id"] != run_id):
            hold("DIRECTED_PENDING_EFFECT", "reconcile the existing effect before retirement", "use directed resume")
        checkpoint = details.get("current_checkpoint")
        if (batch["next_operation"] in INIT_OPERATIONS or not details.get("work_branch")
                or not isinstance(checkpoint, dict) or not checkpoint.get("commit") or not checkpoint.get("tree")):
            hold("DIRECTED_CHECKPOINT_REQUIRED", "retirement requires an activated work branch and recorded checkpoint",
                 "reconcile initialization with directed resume")
        if "profile" not in config["runtime"]:
            hold("DIRECTED_PROFILE_BINDING_MISSING", "no frozen native profile for retirement")
        if config["checkout"] != str(repository.checkout) or details["destination_expected"] != config["accepted_fork"]:
            hold("DIRECTED_RETIRE_CHANGED", "checkout or destination expectation differs from frozen authority")
        accepted_json = store.accepted_json(batch["project_id"])
        accepted = unique_json(accepted_json) if accepted_json is not None else None
        if accepted_json is not None and (not isinstance(accepted, dict) or any(
                accepted.get(k) != config[k] for k in ("accepted_upstream", "accepted_fork"))):
            hold("DIRECTED_ACCEPTED_CHANGED", "accepted pair differs from frozen authority")
        intent = dict(batch_id=run_id, authority_sha256=batch["authority_sha256"], reason=reason,
                      work_branch=details["work_branch"], checkpoint=checkpoint, destination=config["destination_branch"],
                      fork=config["accepted_fork"], accepted=accepted, prior_operation=batch["next_operation"],
                      accepted_sha256=digest(accepted_json.encode()) if accepted_json is not None else None,
                      prior_blocker=details.get("blocker"))
        if pending and canonical(pending["intent"]) != canonical(intent):
            hold("DIRECTED_RETIRE_CHANGED", "retirement reason or recorded premises differ", RETIRE_RETRY)
        verify_originals(batch["authority"])
        native.require_probe_cleanup(repository.layout)
        profile = native.verify_profile(config)
        runtime = details["runtime"]
        if runtime and runtime["database"] != profile["database"]:
            hold("DIRECTED_PROFILE_CHANGED", "runtime differs from the frozen profile")
        controller = Controller(repository, lock, store, batch)
        check_locator(repository, details["visible"])
        retirement_position(controller, intent, allow_destination=bool(pending))
        effect = pending or store.begin(batch, "retire", intent)

        # A published request may outlive the process. Reconcile its durable
        # outcome before attempting any further checkout operation.
        if runtime:
            if not (Path(runtime.get("launch_directory", runtime["root"])) / "stop.json").exists():
                controller.require_quiet()
            native.stop_client(runtime, native.limits(controller.runtime), details["session_history"])
        store.require_accepted(batch["project_id"], intent["accepted_sha256"])
        check_locator(repository, details["visible"])
        if not retirement_position(controller, intent, allow_destination=bool(pending)):
            repository.run(["switch", "--no-overwrite-ignore", intent["destination"]])
        if not retirement_position(controller, intent, allow_destination=True):
            hold("DIRECTED_WORKSPACE_CHANGED", "retirement did not return to the destination", RETIRE_RETRY)
        check_locator(repository, details["visible"])
        native.verify_profile(config)
        batch.update(status="retired", next_operation="done")
        details.pop("blocker", None)
        details["retirement_reason"] = reason
        # Cleanup is outside the engineering budget, including elapsed HOLD time.
        store.complete(batch, effect, dict(branch=intent["destination"], commit=intent["fork"]))
        return _status(repository, batch, accepted, None)


def drive_batch(checkout, config_path, *, run_id=None, replace_model=(), engineering_context=None,
                recover_prompt=None, confirm_reboot=False, interrupted=None, retry_validation=False,
                review_inherited_red=None):
    signals = _interrupt_event() if interrupted is None else nullcontext(interrupted)
    with signals as interrupted, _lock(checkout) as lock, DirectedStore(lock.layout, lock=lock) as store, ExitStack() as stack:
        repository = GitRepository.open(lock.layout.checkout)
        batch = store.batch(run_id)
        latest = store.batch()
        if batch is None or batch["batch_id"] != latest["batch_id"]:
            hold("DIRECTED_BATCH_UNKNOWN", "the requested batch is not the current batch")
        controller = Controller(repository, lock, store, batch, interrupted)
        stack.enter_context(controller.progress)
        if batch["status"] == "retired":
            hold("DIRECTED_RETIRED", "this batch retired without acceptance", NEXT_INIT)
        pending = store.pending()
        if pending and pending["kind"] == "retire":
            hold("DIRECTED_RETIRE_PENDING", "retirement is pending", RETIRE_RETRY)
        if confirm_reboot and recover_prompt is None and (
                run_id != batch["batch_id"] or not pending or pending["kind"] != "validation"
                or preparing_validation(pending) or batch["next_operation"] != "validation" or engineering_context is not None
                or replace_model or retry_validation):
            hold("DIRECTED_RECOVERY_SCOPE", "confirm reboot only for a selected prompt or the exact pending validation")
        selected = None
        if recover_prompt is not None:
            selected = store.effect(recover_prompt)
            if (run_id != batch["batch_id"] or engineering_context is not None or replace_model
                    or not selected or selected["batch_id"] != run_id or selected["kind"] != "prompt"
                    or selected["intent"]["invocation"]["role"] != "implement"
                    or selected["intent"]["sent"] is not True or not selected["intent"].get("acknowledgement")
                    or batch["status"] == "accepted"):
                hold("DIRECTED_RECOVERY_SCOPE", "select the exact acknowledged IMPLEMENT and batch without amendments")
            attempt = selected["intent"]["prompt"]["attempt_id"]
            if selected["status"] == "pending":
                if not pending or pending["effect_id"] != recover_prompt or batch["next_operation"] != "implement":
                    hold("DIRECTED_RECOVERY_SCOPE", "the selected prompt is not pending")
            elif (selected["status"] != "completed" or batch["next_operation"] != "checkpoint"
                  or (batch["details"].get("attributable_delta") or {}).get("turn_id") != attempt
                  or (pending and (pending["kind"] != "checkpoint"
                                  or pending["intent"]["source_turn_id"] != attempt))):
                hold("DIRECTED_RECOVERY_SCOPE", "no pending prompt or checkpoint for this request")
        frozen = batch["authority"]["config"]
        if "profile" not in frozen["runtime"] and batch["status"] != "accepted":
            hold("DIRECTED_PROFILE_BINDING_MISSING", "the active batch predates explicit native profile binding",
                 "retain the original batch and reconcile its recorded runtime and effects with the operator")
        pair = {key: frozen[key] for key in ("accepted_upstream", "accepted_fork")}
        if config_path is None:
            if run_id != batch["batch_id"] or not (
                    batch["authority"].get("repeat_from") or batch["authority"].get("internal_config")):
                hold("DIRECTED_CONFIG_REQUIRED", "supply --config or the exact --run-id for a --target batch")
            config = DirectedConfig(frozen)
        else:
            config = DirectedConfig.load(config_path, repository, pair, frozen=frozen)
        if config.data != frozen:
            # An explicit replacement may also be reflected in the caller's config.
            amended = unique_json(canonical(frozen))
            bindings = {role: controller.binding(role) for role in ("implement", "accept")}
            bindings.update(controller.parse_replacements(replace_model))
            for role, binding in bindings.items():
                amended["runtime"][role] = binding
            if config.data != amended:
                hold("DIRECTED_CONFIG_DRIFT", "resume configuration differs from its frozen authority")
        if review_inherited_red is not None:
            if (run_id != batch["batch_id"] or pending or replace_model or engineering_context is not None
                    or recover_prompt or confirm_reboot or retry_validation):
                hold("DIRECTED_INHERITED_REVIEW_SCOPE", "select the exact held batch with no other amendment or pending effect")
            controller.authorize_inherited_red_review(review_inherited_red)
        if retry_validation and (engineering_context is None or run_id != batch["batch_id"]
                                 or pending or replace_model or recover_prompt):
            hold("DIRECTED_RETRY_SCOPE", "select the held batch with new --engineering-context and no pending effect or other amendment")
        if engineering_context is not None:
            path, data = _read_context(engineering_context)
            notes = controller.details.get("engineering_context", {})
            if retry_validation:
                controller.authorize_validation_retry(digest(data))
            if digest(data) not in notes:
                if batch["status"] == "accepted":
                    hold("DIRECTED_ACCEPTED", "engineering context cannot amend an accepted batch")
                if (pending and pending["kind"] == "promotion"
                        and checked_tip(repository, frozen["destination_branch"]) == pending["intent"]["new_value"]):
                    controller.drive()
                    hold("DIRECTED_ACCEPTED", "the recorded CAS already advanced the destination")
                notes = controller.details.setdefault("engineering_context", {})
                notes[digest(data)] = dict(batch_id=batch["batch_id"], source=str(path),
                                           receipt=store.receipt(batch["batch_id"], data, "md"))
                store.save(batch)
            else:
                # A repeated receipt is not an amendment. Allow the same
                # command to reconcile an observed CAS and finish checkout return.
                note = notes[digest(data)]
                if note["batch_id"] != batch["batch_id"] or read_evidence(note["receipt"]) != data:
                    hold("DIRECTED_CONTEXT_INVALID", "retained engineering context differs")
        # Status is read-only. Only a command that can actually continue
        # the batch records operator involvement or carries forward a legacy
        # parser diagnosis before a new blocker can replace it.
        details = batch["details"]
        if batch["status"] != "accepted":
            if details["turns"] and not pending:
                last = details["turns"][-1]
                if not last.get("rejection") and last["status"] == "incomplete":
                    reason = prior_rejection(details, last)
                    details.setdefault("rejections", {}).setdefault(last["turn_id"], reason)
            if batch["status"] == "hold" or run_id or selected:
                details["continuation_requests"] = details.get("continuation_requests", 0) + 1
                store.save(batch)
        return controller.drive(replacements=replace_model, selected=selected, confirm_reboot=confirm_reboot)


def _session_inventory(client, prompt, runtime, checkout):
    """Separate session-scoped observations; neither is a writer-release check."""
    result = dict(source="native session inventory", running_jobs=None,
                  shell_output_bytes=None, shell_observation="unknown")
    try:
        jobs = client.running_jobs(prompt["session_id"],
                                   deadline_seconds=min(2, runtime["limits"]["request_seconds"]))
        result["running_jobs"] = len(jobs)
    except (ForksyncError, OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    try:
        size = client.shell_activity(checkout, prompt["session_id"])
        if size is None:
            result["shell_observation"] = "no matching shell listed"
        elif type(size) is int and size >= 0:
            result.update(shell_observation="matching shell listed", shell_output_bytes=size)
    except (ForksyncError, OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    result["polled_at"] = time.time()
    return result


def _prompt_activity(batch, intent, client=None, *, include_inventory=False):
    """Best-effort read of the current prompt only. Never establish writer state here."""
    if not intent["sent"]:
        return dict(source="journal", event="awaiting dispatch")
    prompt = intent["prompt"]
    runtime = batch["authority"]["config"]["runtime"]
    inventory = None

    def observed(**activity):
        if inventory is not None:
            activity["session_inventory"] = inventory
        return activity

    try:
        client = client or native.reattach(batch["details"]["runtime"], native.limits(runtime))
        if include_inventory:
            inventory = _session_inventory(client, prompt, runtime, batch["authority"]["config"]["checkout"])
        messages = client.messages(prompt["session_id"], latest_page=True, deadline_seconds=min(2, runtime["limits"]["request_seconds"]),
                                   max_pages=runtime["limits"]["max_message_pages"],
                                   max_entries=runtime["limits"]["max_message_entries"])
        activity = None
        last_event = None
        for message in messages:
            stamp = message.get("time") or {}
            event = stamp.get("completed", stamp.get("created"))
            if type(event) in (int, float):
                last_event = event / 1000
            kind = message.get("type")
            if kind == "user":
                metadata = message.get("metadata") or {}
                last_event = event / 1000 if type(event) in (int, float) else None
                # The verified session-scoped message route may omit sessionID
                # (as in terminal attribution). Explicit disagreement still fails.
                if (message.get("sessionID") in (None, prompt["session_id"])
                        and message.get("id") == prompt["prompt_message_id"]
                        and metadata.get("forksync_attempt_id") == prompt["attempt_id"]
                        and metadata.get("forksync_request_hash") == prompt["request_hash"]):
                    activity = "prompt observed"
                else:
                    activity = None
            elif activity and kind == "idle":
                activity = "idle observed"
                break
            elif activity and kind == "assistant":
                activity = "assistant message"
                for part in message.get("content") or ():
                    if part.get("type") == "tool":
                        name = part.get("name")
                        label = "shell" if name == runtime["shell_action"] else (
                            name if name in ("read", "write", "edit", "grep", "glob") else "tool")
                        status = part["state"]["status"]
                        activity = label + (" " + status if status in ("completed", "running", "error", "pending") else "")
        if activity:
            return observed(source="native messages", event=activity, last_event_at=last_event, polled_at=time.time())
        if messages and not any(m.get("type") == "user" for m in messages):
            return observed(source="session tail", event="prompt outside latest page", last_event_at=last_event,
                            polled_at=time.time())
    except (ForksyncError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        cause = exc.__context__ if getattr(exc, "code", None) == "DIRECTED_RUNTIME_UNRECONCILED" else None
        return observed(source="native messages", event="unknown", polled_at=time.time(),
                        unavailable_reason=getattr(cause or exc, "code", type(exc).__name__))
    return observed(source="native messages", event="unknown", polled_at=time.time(),
                    unavailable_reason="AUTH_CURRENT_TURN_MISSING")


def _validation_activity(root, batch, pending):
    """Read only the recorded process and bounded native recipe announcements."""
    intent = pending["intent"]
    if preparing_validation(pending):
        return dict(source="native validation", event="preparing, recipe not launched", polled_at=time.time(),
                    process_observation="not launched")
    result = dict(source="native validation", event="outcome unknown", polled_at=time.time(),
                  process_observation="unknown")
    process = intent.get("process")
    if process and type(process.get("pid")) is int:
        result["recorded_pid"] = process["pid"]
        try:
            current = observe_process(process["pid"])
            if (current.process_start == process.get("process_start")
                    and current.owner_uid == process.get("owner_uid")
                    and os.getpgid(current.pid) == process.get("pgid")):
                # A shebang using env can exec the interpreter after initial
                # launch observation. Report the difference, never a release.
                same_executable = str(current.executable_realpath) == process.get("executable")
                result.update(event="recorded process observed", process_observation=(
                    "identity matched" if same_executable else "generation matched; executable differs"))
            else:
                result["process_observation"] = "identity differs"
        except (ForksyncError, OSError, ValueError):
            pass
    # The stream path comes from the journaled launch, not a recipe-provided pathname.
    stderr = root / "receipts" / batch["batch_id"] / pending["effect_id"] / "stderr"
    try:
        if intent.get("streams") == str(stderr.parent) and stderr.resolve() == stderr and stderr.is_file():
            stat = stderr.stat()
            result.update(stderr_path=str(stderr), stderr_bytes=stat.st_size, stderr_modified_at=stat.st_mtime)
            if notice := recipe_notice(stderr, stat.st_size):
                result["last_recipe_notice"] = notice
    except (OSError, RuntimeError):
        pass
    return result


def _status(repository, batch, accepted, pending, *, owner=None, activity=None):
    if batch is None:
        return {"status": "hold", "detail": "no directed batch",
                "next_action": "run forksync directed run --target COMMIT or use directed init --config PATH"}
    details, config = batch["details"], batch["authority"]["config"]
    accepted = accepted or config
    operation = batch["next_operation"]
    validation = details.get("last_validation")
    role = operation if operation in ("implement", "accept") else None
    if not activity and details["turns"]:
        last = details["turns"][-1]
        activity = dict(source="last recorded turn", event=f"{last['role']} {last['status']}",
                        observed_at=last["finished_at"])
    activity = activity or dict(source="journal", event="unknown")
    result = dict(operation=operation, role=role, activity=activity,
                batch_id=batch["batch_id"], status=batch["status"], accepted_upstream=accepted["accepted_upstream"],
                accepted_fork=accepted["accepted_fork"], endpoint=config["endpoint"], ultimate_target=config["ultimate_target"],
                destination_branch=config["destination_branch"], destination_tip=repository.ref_value(ref(config["destination_branch"])),
                destination_expected=details["destination_expected"], work_branch=details["work_branch"],
                current_checkpoint=details.get("current_checkpoint"), final_candidate=details.get("final_candidate"),
                pending_effect={key: pending[key] for key in ("kind", "effect_id")} if pending else None,
                open_findings=sum(item["status"] != "closed" for item in details["findings"].values()),
                last_validation=validation, consumption=details["consumption"],
                blocker=details.get("blocker"), next_action=(details.get("blocker") or {}).get("next_action", operation),
                detail=(details.get("blocker") or {}).get("message", operation), owner=owner)
    if config.get("reference_series"):
        result.update(reference_series=config["reference_series"], series_issue=details.get("series_issue"))
    result.update(rejections=list(rejection_history(details)), stops=details.get("stops", []),
                  continuation_requests=details.get("continuation_requests", 0),
                  runtime_sha256=config["runtime"]["executable"]["sha256"],
                  review_turns=sum(t["role"] == "accept" for t in details["turns"]),
                  decisions=[dict(turn_id=t["turn_id"], purpose=t["purpose"], role=t["role"],
                                  model=t["manifest"]["binding"], contract=t.get("result_schema_version"),
                                  seconds=t["active_seconds"], decision=t.get("decision"))
                             for t in details["turns"]])
    if pending and pending["kind"] == "prompt":
        result["pending_effect"]["sent"] = pending["intent"]["sent"]
        if recovery := pending["intent"]["invocation"].get("recovery"):
            result["pending_effect"]["recovery"] = recovery
        result["pending_evidence"] = {key: value for key, value in pending["intent"].items()
                                      if key in {"initial_source", "initial_report", "terminal_observation",
                                                 "terminal_export", "conflicting_observation", "conflicting_export",
                                                 "conflicting_messages", "continuation"}}
    if fragment := details.get("conflicting_history"):
        result.setdefault("pending_evidence", {})["conflicting_history"] = fragment
    if pending and pending["kind"] == "validation":
        preparing = preparing_validation(pending)
        result["pending_effect"].update(phase=pending["intent"].get("phase", "legacy"), launch_possible=not preparing)
        if preparing:
            result["next_action"] = ("Keep the checkout exclusive. Resume to verify shutdown and repeat admission "
                                     "before spending a validation run.")
    if result["rejections"] and result["blocker"]:
        reason = result["rejections"][-1]
        if reason["code"] == result["blocker"]["code"]:
            if (not pending and (result["blocker"].get("release") or {}).get("work") == "stopped"
                    and reason.get("grammar") == "legacy-fenced" and reason["classification"] == "invalid_result"):
                result["next_action"] = resume_action(batch, reason["role"], reason)
            result["detail"] = (f"{reason['role'].upper()} {reason['purpose']} ended after {reason['seconds']:.1f}s"
                                f" | {reason['boundary']} | {reason['message']}")
    if (batch["status"] == "hold" and not pending and
            (result["blocker"] or {}).get("code") == "DIRECTED_IMPLEMENT_HOLD" and details["turns"]):
        last = details["turns"][-1]
        reported = last.get("result") or {}
        if last["role"] == "implement" and reported.get("status") == "hold" and reported.get("blockers"):
            # This is the model's attributed explanation, not an independent disposition.
            result["implementation_hold"] = dict(turn_id=last["turn_id"], report=last["report"],
                                                  reported_blockers=reported["blockers"])
    if details.get("inherited_red_review"):
        result["inherited_red_review"] = details["inherited_red_review"]
    if "f0_qualification" in batch["authority"]:
        result["f0_qualification"] = batch["authority"]["f0_qualification"]
    if validation and validation.get("recipe_sha256"):
        # Derived from the retained native receipt, never from test names or
        # a historical claim in the project guide.
        result["validation_qualification"] = {
            "commit": validation["candidate_commit"], "tree": validation["candidate_tree"],
            "recipe_sha256": validation["recipe_sha256"], "exit_code": validation["exit_code"],
            "execution_complete": validation["execution_complete"],
            "writers_reconciled": validation.get("writers_reconciled", False),
            "archive_sha256": (validation.get("archive") or {}).get("sha256"),
            "validation_authority_sha256": batch["authority"]["documents"].get("validation-authority.md", {}).get("sha256"),
        }
    if batch["status"] == "retired":
        reason = details["retirement_reason"]
        result.update(retirement_reason=reason, next_action=NEXT_INIT,
                      detail=f"retired without acceptance ({reason}). {NEXT_INIT}")
    elif pending and pending["kind"] == "retire":
        result.update(next_action=RETIRE_RETRY, retirement_reason=pending["intent"]["reason"])
    return result


def activity_event(activity):
    event = activity.get("unavailable_reason", activity["event"])
    if inventory := activity.get("session_inventory"):
        jobs = inventory["running_jobs"]
        jobs = "unknown" if jobs is None else jobs
        event += f"; native jobs listed={jobs}; {inventory['shell_observation']}"
        if inventory["shell_output_bytes"] is not None:
            event += f" ({inventory['shell_output_bytes']} bytes)"
    if activity.get("last_recipe_notice"):
        event += f"; last recipe: {activity['last_recipe_notice']}"
    return event


def status(checkout):
    repository = GitRepository.open(checkout)
    from .state import state_directory
    root = state_directory(repository.layout)
    result = _read_status(checkout, repository)
    # A repository without a journal still has its canonical Git directory.
    observation = observe_disk(repository.checkout, root if root.is_dir() else repository.layout.git_dir)
    result["disk"] = observation
    result["detail"] += " | " + describe_disk(observation)
    return result


def _read_status(checkout, repository):
    from .state import state_directory
    if not (state_directory(repository.layout) / "state.db").exists():
        return _status(repository, None, None, None)
    with DirectedStore(repository.layout) as store:
        with store.db:
            store.db.execute("BEGIN")
            batch = store.batch()
            if batch is None:
                from .first_run import measurement_command, measurement_state
                measurement = store.local_get("measurement")
                settings = store.local_get("settings")
                evidence = store.local_get("evidence")
                result = _status(repository, None, None, None)
                result.update(activity=None, last_validation=None, pending_effect=None,
                              consumption={"turns": 0, "validation_runs": 0, "active_seconds": 0.0},
                              open_findings=0)
                evidence_count = len(evidence.get("records", [])) if isinstance(evidence, dict) else 0
                if isinstance(measurement, dict):
                    owner = RepositoryLock.read_owner_without_lock(checkout)
                    state = measurement_state(measurement, repository, live_lock_owner=owner)
                    state_name = state["state"]
                    details = {
                        "state": state_name, "status": state.get("status"),
                        "effect_id": state.get("effect_id"), "commit": state.get("commit"),
                        "tree": state.get("tree"), "recipe_sha256": state.get("recipe_sha256"),
                        "target": state.get("target"), "log_path": state.get("log_path"),
                        "recoverable": state.get("recoverable", False),
                    }
                    if state_name in {"live", "starting"}:
                        result.update(
                            status="active", operation="measurement",
                            activity={"source": "native measurement",
                                      "event": "running" if state_name == "live" else "starting",
                                      "pid": (state.get("process") or {}).get("pid"),
                                      "started_at": measurement.get("started_at"), "polled_at": time.time(),
                                      "log_path": state.get("log_path")},
                            detail=(f"F0 measurement {state_name} | log {state.get('log_path')}"),
                            next_action="wait for the foreground measurement to finish, or press Ctrl+C once in the foreground run",
                            owner=owner, measurement=details, settings_retained=settings is not None,
                            evidence_records=evidence_count)
                    elif state_name in {"pending", "lost", "unknown_writer", "unknown_incomplete"}:
                        reason = state.get("reason") or "measurement launch outcome is unknown"
                        message = (f"an F0 measurement is unresolved: {reason}")
                        action = (f"keep the checkout exclusive; inspect directed status and retained logs at {state.get('log_path')}; "
                                  "the ambiguous launch is not replayed and no replacement evidence or fresh attempt is accepted")
                        if state_name == "unknown_incomplete":
                            action = (f"keep the checkout exclusive and inspect retained logs at {state.get('log_path')}; "
                                      "no fresh attempt or replacement --f0-evidence is accepted until process, lane cleanup and workspace release are positively established")
                        result.update(status="hold", operation="measurement", detail=message, next_action=action,
                                      activity={"source": "native measurement", "event": "unknown",
                                                "unavailable_reason": state_name, "polled_at": time.time(),
                                                "log_path": state.get("log_path")},
                                      blocker={"code": "DIRECTED_MEASUREMENT_UNRESOLVED", "stage": "directed",
                                               "message": message, "next_action": action},
                                      measurement=details, owner=owner, settings_retained=settings is not None,
                                      evidence_records=evidence_count)
                    elif state_name == "stopped_incomplete":
                        receipt = state.get("receipt") or {}
                        details.update(exit_code=receipt.get("exit_code"),
                                       safe_release=True, recoverable=True,
                                       receipt_ref=measurement.get("receipt_ref"))
                        action = (f"inspect retained logs at {state.get('log_path')}; rerun "
                                  f"{measurement_command(measurement)} to authorize a fresh attempt, or supply a verified exact --f0-evidence ZIP")
                        message = "an earlier stopped F0 measurement needs explicit operator recovery before migration"
                        result.update(status="hold", operation="measurement", detail=message, next_action=action,
                                      activity={"source": "native measurement", "event": "stopped",
                                                "observed_at": measurement.get("finished_at"),
                                                "log_path": state.get("log_path")},
                                      blocker={"code": "DIRECTED_MEASUREMENT_INCOMPLETE", "stage": "directed",
                                               "message": message, "next_action": action},
                                      measurement=details, owner=owner, settings_retained=settings is not None,
                                      evidence_records=evidence_count)
                    else:
                        result.update(detail="confirmed local settings retained; no directed batch",
                                      next_action="run forksync directed run --target <commit>",
                                      activity={"source": "last recorded measurement", "event": state_name,
                                                "observed_at": measurement.get("finished_at"),
                                                "log_path": state.get("log_path")},
                                      measurement=details, settings_retained=settings is not None,
                                      evidence_records=evidence_count)
                elif settings is not None:
                    result.update(detail="confirmed local settings retained; no directed batch",
                                  next_action="run forksync directed run --target <commit>",
                                  settings_retained=True, evidence_records=evidence_count)
                return result
            accepted = store.accepted(batch["project_id"])
            pending = store.pending()
        activity = None
        if pending and pending["kind"] == "prompt":
            activity = _prompt_activity(batch, pending["intent"], include_inventory=True)
        elif pending and pending["kind"] == "validation":
            activity = _validation_activity(store.root, batch, pending)
        result = _status(repository, batch, accepted, pending, activity=activity,
                         owner=RepositoryLock.read_owner_without_lock(checkout))
        if pending and pending["kind"] == "retire":
            result["detail"] = f"retirement pending. {RETIRE_RETRY}"
        elif batch and batch["status"] != "retired":
            checkpoint = (result["current_checkpoint"] or {}).get("commit", "none")
            usage = result["consumption"]
            activity = result["activity"]
            next_step = result["next_action"]
            if result["owner"] and pending:
                # An inherited validation descriptor may retain the lock after
                # controller exit. It is a lock-owner hint, not a live PID proof.
                next_step = "repository lock held; do not start another controller"
            elif result["blocker"]:
                next_step = f"{result['detail']} → {next_step}"
            elif pending and not preparing_validation(pending):
                next_step = "observe or reconcile the pending effect before resuming"
            event = activity_event(activity)
            if pending:
                result["pending_effect_started_at"] = pending["created_at"]
            result["checkpoint_count"] = len(batch["details"]["checkpoints"])
            if result["owner"] and pending:
                result["next_action"] = next_step
            result["detail"] = (
                f"{result['operation']} | {activity['source']}: {event} | checkpoint {checkpoint} | "
                f"pending {pending['kind'] if pending else 'none'} | {usage['turns']} turns, "
                f"{usage['validation_runs']} validations, {usage['active_seconds']:.1f}s recorded | "
                f"next {next_step}")
        return result


class Controller:
    def __init__(self, repository, lock, store, batch, interrupted=lambda: False):
        self.repository = repository
        self.lock = lock
        self.store = store
        self.batch = batch
        self.details = batch["details"]
        self.authority = batch["authority"]
        self.config = self.authority["config"]
        self.runtime = self.config["runtime"]
        self.interrupted = interrupted
        self.client = None
        self.checked_fragments = set()
        self.interval_ids = {}
        self.progress = Progress(store.root, batch, interrupted)
        pending = self.store.pending()
        self.charged_at = (self.details.get("charged_at", time.time()) if pending else time.time())
        # A resume retains the admission order frozen with the original batch.
        self.review_before_validation = self.authority.get("review_before_validation") is True
        self.recipe_evolution = self.authority.get("recipe_evolution") is True
        self.protected_paths = native.protected_paths(self.config, recipe_evolution=self.recipe_evolution)

    @staticmethod
    def json_bytes(value):
        return canonical(value).encode()

    def waiting(self, intent, client):
        activity = _prompt_activity(self.batch, intent, client)
        if self.interrupted():
            return
        session = intent["prompt"]["session_id"]
        extra = "jobs and shell unavailable"
        try:
            jobs = client.running_jobs(session, deadline_seconds=min(2, self.runtime["limits"]["request_seconds"]))
            extra = f"running jobs={len(jobs)}, shell unavailable"
            if self.interrupted():
                return
            size = client.shell_activity(self.repository.checkout, session)
            extra = f"running jobs={len(jobs)}, " + (f"shell output={size} bytes" if size is not None else "no matching shell")
        except (ForksyncError, OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        self.progress.waiting(intent["invocation"]["role"], activity, extra)

    def context_pending(self):
        # sent=true binds the immutable manifest in the outstanding intent.
        # Completion moves that same binding to history in one transaction.
        consumed = {key for turn in self.details["turns"] if turn["role"] == "implement"
                    for key in turn["manifest"].get("engineering_context", {})}
        return bool(self.details.get("engineering_context", {}).keys() - consumed)

    def check_commit(self, value):
        commit = self.repository.commit_details(value["commit"])
        if commit.tree != value["tree"] or commit.parents != (value["parent"],):
            hold("DIRECTED_COMMIT_MISMATCH", "commit does not have the exact journaled tree and sole parent")

    def candidate_knowledge(self, commit):
        hashes = {}
        try:
            for name, path in self.authority["sources"].items():
                data = tracked_text(self.repository, commit, path)
                checksum = digest(data)
                if name not in {"fork-keepers.md", "fork-seams.md"} and checksum != self.authority["documents"][name]["sha256"]:
                    hold("DIRECTED_PROTECTED_PATH", f"candidate changes frozen authority at {path}")
                hashes[name] = checksum
            # An intentionally absent root instruction file at F0 stays absent:
            # a candidate addition is an unauthorized authority document, not a
            # placeholder to freeze retroactively. An existing file is handled
            # by the loop above (including deletion via tracked_text).
            if ("AGENTS.md" not in self.authority["sources"]
                    and self.repository.run(["ls-tree", "-z", commit, "--", "AGENTS.md"]).stdout):
                hold("DIRECTED_PROTECTED_PATH", "candidate adds unauthorized root AGENTS.md absent at the accepted fork")
            if self.recipe_evolution:
                # Shaping and promotion verify the candidate's own tracked blob.
                return hashes
            recipe = self.authority["recipe"]
            source = self.repository.run(["ls-tree", "-z", commit, "--", recipe["recipe"]]).stdout
            if not any(source.startswith(mode + b" blob " + recipe["blob"].encode() + b"\t")
                       for mode in (b"100644", b"100755")):
                hold("DIRECTED_PROTECTED_PATH", "candidate changes the approved recipe")
        except (OSError, ValueError) as exc:
            hold("DIRECTED_PROTECTED_PATH", str(exc))
        return hashes

    def charge_time(self):
        now = time.time()
        self.details["consumption"]["active_seconds"] += max(0.0, now - self.charged_at)
        self.charged_at = now
        self.details["charged_at"] = now

    def prompt_git_matches(self, intent):
        # A terminal snapshot is recorded only after the native turn is quiet.
        # Its full identity must match admission before tracking drift is safe.
        if "terminal_git" in intent and not git_matches(intent["git_before"], intent["terminal_git"]):
            return False
        return git_matches(intent["git_before"], git_identity(self.repository),
                           released="terminal_git" in intent and "terminal_workspace" in intent)

    def budget(self, key=None):
        self.charge_time()
        counts, caps = self.details["consumption"], self.config["limits"]
        if caps["max_active_seconds"] is not None and counts["active_seconds"] >= caps["max_active_seconds"]:
            hold("DIRECTED_BUDGET_EXHAUSTED", "the batch active-time budget is exhausted")
        cap = caps[{"turns": "max_model_turns", "validation_runs": "max_validation_runs"}[key]] if key else None
        if cap is not None and counts[key] >= cap:
            hold("DIRECTED_BUDGET_EXHAUSTED", f"the batch {key} budget is exhausted")
        remaining = caps["max_active_seconds"]
        return None if remaining is None else remaining - counts["active_seconds"]

    def check_disk(self):
        observation = require_disk(self.repository.checkout, self.store.root)
        if observation["state"] == "warning":
            self.progress(describe_disk(observation), permanent=True)

    def complete(self, effect, next_operation, observed, *, accepted=None):
        self.charge_time()
        self.batch["next_operation"] = next_operation
        self.store.complete(self.batch, effect, observed, accepted=accepted)
        self.progress.completed(effect, observed, self.details)

    def binding(self, role):
        return next((entry["new"] for entry in reversed(self.details["amendments"]) if entry["role"] == role),
                    self.runtime[role])

    def parse_replacements(self, replacements):
        bindings = {}
        for replacement in replacements:
            role, sep, value = replacement.partition("=")
            provider, slash, binding = value.partition("/")
            model, hashmark, variant = binding.partition("#")
            if (role not in ("implement", "accept") or not sep or not slash or not hashmark
                    or not all((provider, model, variant)) or role in bindings):
                hold("DIRECTED_MODEL_REPLACEMENT_INVALID", "use role=provider/model#variant once for each role")
            bindings[role] = dict(agent=self.binding(role)["agent"], provider_id=provider, model_id=model, variant=variant)
        return bindings

    def replace_models(self, replacements):
        if self.batch["next_operation"] in {"done", "promotion", "return_checkout"}:
            hold("DIRECTED_MODEL_REPLACEMENT_INVALID", "model replacement requires a pending engineering or review turn")
        self.require_quiet()
        for role, new in self.parse_replacements(replacements).items():
            old = self.binding(role)
            if old != new:
                self.details["amendments"].append(dict(role=role, old=old, new=new, at=time.time()))
                self.details["sessions"].pop(role, None)
                if role == "implement":
                    self.details["sessions"].pop("clarification", None)
                if role == "accept" and self.review_before_validation and self.batch["next_operation"] == "validation":
                    self.batch["next_operation"] = "accept"
        self.store.save(self.batch)

    def check_stop(self):
        if self.interrupted():
            hold("DIRECTED_INTERRUPTED", "operator stopped before the next operation",
                 "use directed resume to continue the same batch")

    def connect(self):
        record = self.details["runtime"]
        if record and native.runtime_stopped(record, self.details["session_history"]):
            self.client = None
        elif self.client is None and record:
            self.client = native.reattach(record, native.limits(self.runtime))
        return self.client

    def remember_child(self, child):
        children = self.details.setdefault("unverified_children", [])
        for prior in children:
            if prior["pid"] == child["pid"]:
                if prior["start"] and child["start"] and prior["start"] != child["start"]:
                    hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", f"child PID {child['pid']} was reused")
                if child["start"]:
                    prior.update(child)
                return
        children.append(child)

    def remember_activity(self, sessions):
        # Activity can first appear while settling a sent turn. Persist it
        # before another read can go idle. Only session_history grants ownership.
        activity = self.details.setdefault("admission_activity", {})
        new = set(sessions).difference(activity)
        if new:
            pending = self.store.pending()
            for sid in new:
                activity[sid] = dict(at=time.time(), operation=self.batch["next_operation"],
                                     effect_id=pending["effect_id"] if pending else None)
            self.store.save(self.batch)

    def require_quiet(self, *, wait_for_writers=False, writer_deadline=None, releasing=False, wait_for_stop=False,
                      until=None):
        native.verify_profile(self.config)
        client = self.connect()
        if client:
            seconds = self.runtime["limits"]["quiescence_seconds"]
            record = self.details["runtime"]
            # Two short backoffs let a just-exited child be reaped without
            # waiting out a full model deadline. Never replay a side effect.
            rechecks = 0
            waiting_for_children = False
            # Before admission and during recovery, reconciliation is bounded.
            # After an ordinary terminal observation, positively observed work
            # is still part of the admitted turn, not a quiescence failure.
            deadline = time.monotonic() + seconds if until is None else until
            if writer_deadline is not None:
                writer_monotonic_deadline = time.monotonic() + max(0, writer_deadline - time.time())

            def writer_wait_remaining():
                if writer_deadline is None:
                    return float("inf")
                return min(writer_deadline - time.time(), writer_monotonic_deadline - time.monotonic())
            while True:
                fresh_inventory = False
                try:
                    if until is not None:
                        seconds = until - time.monotonic()
                    native.ensure_quiet(client, self.details["session_history"],
                                        min(seconds, 3) if self.interrupted() and not wait_for_stop else seconds,
                                        peers=self.details.get("admission_activity", ()), admitting=until is not None)
                    helper = native.verify_runtime_writers(record)
                    native.verify_missing_children(self.details.get("unverified_children", ()), helper)
                    self.details.pop("unverified_children", None)
                    return
                except ProcessIdentityUnavailable as exc:
                    native.check_incomplete_sample(record, exc)
                    role = "runtime" if exc.pid == record["pid"] else "child"
                    if role == "child":
                        self.remember_child({"pid": exc.pid, "start": exc.info[2] if exc.info else None})
                    delay = 0.05 * (rechecks + 1)
                    if rechecks >= 2 or (self.interrupted() and not wait_for_stop) or deadline - time.monotonic() <= delay:
                        raise
                    rechecks += 1
                    self.progress(f"Identity unavailable | {role} PID {exc.pid} | "
                                  f"rechecking sessions and writers ({rechecks}/2)")
                except native.PendingChildren as exc:
                    # Startup commands and tool descendants can outlive the
                    # HTTP response. Stay in this gate, even before turn one.
                    for child in exc.children:
                        self.remember_child(child)
                    if (releasing or self.interrupted()) and not wait_for_stop:
                        raise
                    # Probe promptly, then limit expensive OS inventories to
                    # twice per second, reserving time for the last check.
                    delay = 0.5 if waiting_for_children else 0.05
                    if wait_for_writers:
                        if writer_wait_remaining() <= 0:
                            raise
                        fresh_inventory = True
                    else:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0.05:
                            raise
                        delay = min(delay, remaining - 0.025)
                    self.progress(exc.message, periodic=waiting_for_children)
                    waiting_for_children = True
                except native.ObservedWriter as exc:
                    peer = False
                    if isinstance(exc, native.ActiveSessions):
                        self.remember_activity(exc.sessions)
                        peer = any(sid not in self.details["session_history"] for sid in exc.sessions)
                    if not wait_for_stop and (not wait_for_writers or releasing or self.interrupted()
                                              or writer_wait_remaining() <= 0):
                        raise
                    # A stop acknowledgement cannot clear a job. A peer cannot
                    # claim the admitted turn's unbounded owned-work allowance.
                    if wait_for_stop or peer:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0.05:
                            raise
                        delay = min(0.5, remaining - 0.025)
                        self.progress("Stopping | waiting for owned jobs to exit" if wait_for_stop else
                                      "Waiting for private session activity to clear", periodic=True)
                    else:
                        fresh_inventory = True
                        self.progress("Waiting for owned writers | native activity observed", periodic=True)
                        delay = 0.5
                if wait_for_writers:
                    delay = min(delay, max(0, writer_wait_remaining()))
                time.sleep(delay)
                if fresh_inventory:
                    deadline = time.monotonic() + self.runtime["limits"]["quiescence_seconds"]
                seconds = deadline - time.monotonic()
                if not wait_for_stop:
                    self.check_stop()

    def ensure_runtime(self, role, pending, key):
        next_operation = self.batch["next_operation"]
        prior = self.details["runtime"]
        stopped = prior is not None and native.runtime_stopped(prior, self.details["session_history"])
        recovering_launch = pending is not None and pending["kind"] == "runtime_start"
        if stopped and pending and pending["kind"] == "session_create":
            self.reopen_runtime(pending, prior)
        elif not prior or recovering_launch or stopped:
            fresh = pending is None
            if fresh:
                root = self.store.root / "inputs" / self.batch["batch_id"] / "instance"
                pending = self.store.begin(self.batch, "runtime_start", dict(root=str(root), database=self.runtime["profile"]["database"],
                                           binding=native.runtime_binding(self.authority), previous_runtime=prior))
            self.check_stop()
            self.client, record = native.start_client(self, pending, recover=not fresh)
            if prior:
                self.details.setdefault("runtime_history", []).append(prior)
            self.details["runtime"] = record
            self.complete(pending, next_operation, record)
            pending = None
        client = self.connect()
        if key in self.details["sessions"]:
            if pending:
                hold("DIRECTED_SESSION_ALIAS", "session creation overlaps an existing session")
            return
        self.check_stop()
        binding = self.binding(role)
        until = self.await_admission(creating_session=True)
        rules = native.permissions(self.runtime, key, self.protected_paths)
        if pending is None:
            # A recovered launch may already have consumed the active budget.
            self.budget("turns")
            session_id = "ses_" + uuid4().hex
            pending = self.store.begin(self.batch, "session_create", dict(session_id=session_id, role=role,
                                       session_key=key, binding=binding, permissions=rules, location=self.config["checkout"],
                                       requested=False))
        intent = pending["intent"]
        session_id = intent["session_id"]
        if intent["binding"] != binding or intent["permissions"] != rules or intent["role"] != role:
            hold("DIRECTED_SESSION_IDENTITY_CHANGED", "session creation intent conflicts with current authority")
        if intent["requested"]:
            try:
                session = native.verify_session(client, session_id, binding, self.repository.checkout, rules)
            except (ForksyncError, KeyError) as exc:
                if getattr(exc, "code", None) == "RUNTIME_PERMISSION_MODEL":
                    raise
                hold("DIRECTED_SESSION_CREATE_UNKNOWN", f"cannot reconcile session creation ({getattr(exc, 'code', 'missing')})")
        else:
            self.check_stop()
            client.wait_for_model(self.repository.checkout, provider_id=binding["provider_id"],
                                  model_id=binding["model_id"], variant=binding["variant"],
                                  deadline_seconds=self.runtime["limits"]["startup_seconds"],
                                  interrupted=self.interrupted)
            self.check_stop()
            self.store.amend_intent(pending, dict(intent, requested=True))
            if self.interrupted():
                self.store.complete(self.batch, pending, {"requested": False}, abandoned=True)
                self.check_stop()
            session = native.create_directed_session(client, session_id, binding, self.repository.checkout, rules)
        if session_id in self.details["session_history"]:
            hold("DIRECTED_SESSION_ALIAS", "the role session duplicates a recorded session")
        self.details["sessions"][key] = session_id
        self.details["session_history"].append(session_id)
        self.complete(pending, next_operation, session.as_dict())
        return until

    def reopen_runtime(self, pending, prior, *, reboot=None):
        if not prior or (not reboot and not native.runtime_stopped(prior, self.details["session_history"])):
            hold("DIRECTED_RUNTIME_UNRECONCILED", "the prior writer has no verified stop")
        # Keep the enclosing session-create or prompt effect unresolved. The
        # nested launch preserves the same database and the original admission.
        intent = pending["intent"]
        if "reopen" not in intent:
            self.store.amend_intent(pending, dict(intent, reopen={
                "root": prior["root"], "database": prior["database"], "generation": uuid4().hex,
                "binding": native.runtime_binding(self.authority),
                "previous_runtime": prior,
                **({"reboot": reboot} if reboot else {}),
            }))
        client, record = native.start_client(self, pending, recover=True)
        self.client = client
        self.details.setdefault("runtime_history", []).append(prior)
        self.details["runtime"] = record
        self.store.save(self.batch)
        return client

    def prompt_client(self, pending, prompt, role, bounded, confirm_reboot):
        intent = pending["intent"]
        prior = self.details["runtime"]
        reopen = intent.get("reopen", {})
        reboot = reopen.get("reboot")
        if bounded or reboot:
            invocation = intent["invocation"]
            ack = intent["acknowledgement"]
            manifest = invocation["manifest"]
            if (role != "implement" or not intent["sent"] or intent.get("writer_contract") != "exclusive_checkout"
                    or manifest["binding"] != self.binding(role) or manifest["authority_sha256"] != self.batch["authority_sha256"]
                    or manifest["checkpoint"] != self.details["current_checkpoint"]
                    or intent["anchor_commit"] != self.details["current_checkpoint"]["commit"]
                    or prompt.session_id != self.details["sessions"][native.session_key(invocation)]
                    or prompt.session_id not in self.details["session_history"]
                    or prompt.attempt_id != invocation["turn_id"] or prompt.request_hash != digest(read_evidence(invocation["prompt"]))
                    or (ack.get("type"), ack.get("id"), ack.get("sessionID")) != ("user", prompt.prompt_message_id, prompt.session_id)
                    or not self.prompt_git_matches(intent)):
                hold("DIRECTED_RECOVERY_SCOPE", "dispatch or checkout differs from the selected IMPLEMENT")
            check_locator(self.repository, invocation["visible"])
        # Journal proof and the pre-reopen workspace with the launch, before spawning.
        # A crash after readiness must adopt that same generation, even on ordinary resume.
        if reboot or (confirm_reboot and not reopen and not native.runtime_stopped(prior, self.details["session_history"])):
            old = reopen.get("previous_runtime", prior)
            proof = native.reboot_evidence(self, pending, old)
            authority = git_authority(self, self.details["work_branch"], intent["anchor_commit"])
            workspace = self.repository.verify_admission(self.lock, authority, require_clean=False)
            if not workspace.index_matches_head:
                hold("DIRECTED_UNKNOWN_WORK", "staged changes predate reboot reconciliation")
            proof["workspace_sha256"] = identity(workspace.snapshot())
            if reboot and (reboot != proof or reopen["root"] != old["root"] or reopen["database"] != old["database"]
                           or prior not in (old, reopen.get("runtime"))):
                hold("DIRECTED_UNKNOWN_WORK", "reboot evidence, runtime or workspace changed during recovery")
            reboot = proof
            client = self.connect() if prior != old else None
        else:
            client = self.connect()
        if client is None:
            self.check_stop()
            client = self.reopen_runtime(pending, prior, reboot=reboot)
        return client, reboot

    def current_messages(self, observed, *, through=None, until=None):
        limits = self.runtime["limits"]
        return self.client.messages(observed["session_id"], through_message_id=through or observed["prompt_message_id"],
                                    max_pages=limits["max_message_pages"], max_entries=limits["max_message_entries"],
                                    deadline_seconds=self.read_seconds(until))

    def boundary(self, turn):
        revoke = self.details.get("revocations", {}).get(turn["turn_id"], {})
        return revoke.get("boundary", turn.get("boundary"))

    def known_continuation(self, turn):
        revoked = self.details.get("revocations", {}).get(turn["turn_id"], {})
        reference = revoked.get("continuation") or turn.get("continuation")
        return unique_json(read_evidence(reference)) if reference else []

    def verify_fragment(self, messages, session, *, export_session_id=None, through=None):
        """Check shared identities even if neither end of an interval is visible.

        Substitute the observed slots in the retained interval and use the same
        material comparison as full reads. This can only disqualify a decision.
        No reconstructed interval is ever returned as evidence of completion.
        """
        if not messages:
            return
        turns = [t for t in self.details["turns"][:through] if t["session_id"] == session and t.get("boundary")]
        # Distinct attempts can carry byte-identical prompts. Each known
        # prompt must match its own dispatch, even if its hash is shared.
        prompts = {t["prompt_message_id"] for t in turns}
        attempts = {t["attempt_id"] for t in turns}
        hashes = {t["request_hash"] for t in turns}
        positions = {}
        for i, message in enumerate(messages):
            mid = message.get("id")
            metadata = message.get("metadata")
            if mid not in prompts and isinstance(metadata, dict):
                attempt, request = metadata.get("forksync_attempt_id"), metadata.get("forksync_request_hash")
                if (isinstance(attempt, str) and attempt in attempts) or (isinstance(request, str) and request in hashes):
                    hold("AUTH_ATTRIBUTION_AMBIGUOUS", "a recorded dispatch appears under another message ID")
            positions[mid] = i
        previous = -1
        for turn in turns:
            # Keep just the immutable IDs in memory. A long reused session
            # need not reload unrelated reports on every bounded poll.
            ref = turn["observation"]
            observed = None
            if ref["sha256"] not in self.interval_ids:
                observed = unique_json(read_evidence(ref))
                self.interval_ids[ref["sha256"]] = [
                    turn["prompt_message_id"], *(m["id"] for m in observed["source"]["messages"]),
                    observed["idle_message_id"]]
            tail = self.known_continuation(turn)
            ids = self.interval_ids[ref["sha256"]] + [m["id"] for m in tail]
            shared = [positions[mid] for mid in ids if mid in positions]
            if not shared:
                continue
            if (len(positions) != len(messages) or shared != sorted(shared) or shared[0] <= previous
                    or export_session_id is not None and export_session_id != session):
                hold("AUTH_ATTRIBUTION_AMBIGUOUS", "overlapping session history changed identity or order")
            previous = shared[-1]
            observed = observed or unique_json(read_evidence(ref))
            sample = [messages[i] for i in shared]
            if len(shared) < len(ids):
                original = unique_json(read_evidence(turn["export"]))["messages"]
                retained = {m.get("id"): m for m in original + tail}
                sample = [messages[positions[mid]] if mid in positions else retained[mid] for mid in ids]
            try:
                actual = verify_messages(sample, observed, allow_continuation=True)
            except ForksyncError:
                hold("AUTH_ATTRIBUTION_AMBIGUOUS", "partial history contradicts the recorded dispatch")
            if actual != tail:
                hold("AUTH_ATTRIBUTION_AMBIGUOUS", "recorded continuation changed")

    def check_recorded_fragment(self, evidence):
        if evidence["sha256"] in self.checked_fragments:
            return
        try:
            self.verify_fragment(**unique_json(read_evidence(evidence)))
        except ForksyncError:
            self.details["conflicting_history"] = evidence
            raise
        self.checked_fragments.add(evidence["sha256"])

    def record_fragment(self, messages, session):
        """Link a bounded sample before comparing it or fetching more history."""
        if not messages or not any(t["session_id"] == session and t.get("boundary") for t in self.details["turns"]):
            return
        # A later dispatch cannot turn an old sample into evidence about it.
        raw = self.json_bytes(dict(session=session, messages=messages, through=len(self.details["turns"])))
        fragments = self.details.setdefault("history_fragments", {})
        key = digest(raw)
        if key not in fragments:
            fragments[key] = self.store.receipt(self.batch["batch_id"], raw)
            self.store.save(self.batch)
        self.check_recorded_fragment(fragments[key])

    def verify_history(self, messages, session, prompt_id, *, full=True):
        """A later full export must reproduce the dispatch intervals it subsumes."""
        positions = {}
        for index, message in enumerate(messages):
            mid = message.get("id")
            if mid in positions:
                hold("AUTH_ATTRIBUTION_AMBIGUOUS", "duplicate native message identity in full export")
            positions[mid] = index
        end = positions.get(prompt_id) if prompt_id is not None else len(messages)
        if end is None:
            hold("AUTH_CURRENT_TURN_MISSING", "current dispatch missing from full export")
        for turn in reversed(self.details["turns"]):
            if turn["session_id"] != session or turn["prompt_message_id"] == prompt_id or not turn.get("boundary"):
                continue  # aggregate-only history cannot authorize an effect
            start = positions.get(turn["prompt_message_id"])
            if start is None and not full:
                # The bounded API page may end inside the preceding interval.
                self.record_fragment(messages[:end], session)
                return False
            if start is None or start >= end:
                hold("AUTH_ATTRIBUTION_AMBIGUOUS", "recorded dispatch missing or reordered in full export")
            observed = unique_json(read_evidence(turn["observation"]))
            tail = verify_messages(messages[start:end], observed, allow_continuation=True)
            if tail != self.known_continuation(turn):
                hold("AUTH_ATTRIBUTION_AMBIGUOUS", "unaccounted native work between dispatches")
            end = start
        return True

    def overlaps_dispatch(self, exported, observation):
        # A match on any specific identity makes the remaining fields assertions
        # to verify. In particular a wrong hash cannot erase a contradictory vote.
        ids = {observation["prompt_message_id"], observation["idle_message_id"], *observation["assistant_message_ids"]}
        ids.update(m["id"] for m in observation["source"]["messages"] if m.get("id"))
        prior = {turn["prompt_message_id"] for turn in self.details["turns"]
                 if turn["session_id"] == observation["session_id"] and turn.get("boundary")}
        for message in exported["messages"]:
            mid = message.get("id")
            metadata = message.get("metadata")
            if (mid in ids or (isinstance(metadata, dict) and (
                    metadata.get("forksync_attempt_id") == observation["attempt_id"]
                    or mid not in prior and metadata.get("forksync_request_hash") == observation["request_hash"]))):
                return True
        return False

    def verify_unmatched(self, evidence, observed):
        exported = unique_json(read_evidence(evidence))
        if self.overlaps_dispatch(exported, observed):
            hold("AUTH_ATTRIBUTION_AMBIGUOUS", "a previously unmatched export identifies this dispatch")
        self.verify_fragment(exported["messages"], observed["session_id"],
                             export_session_id=exported.get("info", {}).get("id") or "")

    def fresh_decisions(self, *, closing=False, until=None):
        """Reconcile the latest dispatch per session, including other roles' tails."""
        self.require_quiet(until=until)
        latest = {t["session_id"]: t for t in self.details["turns"] if t.get("boundary")}
        ends = {}
        for turn in sorted(latest.values(), key=lambda t: t is self.details["turns"][-1]):
            session = turn["session_id"]
            key = turn["turn_id"]
            revoked = self.details.get("revocations", {}).get(key)
            if revoked and not revoked.get("retired"):
                hold(revoked["code"], revoked["message"])
            if self.client is None:
                continue  # close_decisions still requires the recorded opening sample
            current = turn is self.details["turns"][-1]
            boundary = self.boundary(turn)
            if current or closing:
                native.verify_session(self.client, session, turn["manifest"]["binding"], self.repository.checkout,
                                      native.permissions(self.runtime, native.session_key(turn), self.protected_paths),
                                      deadline_seconds=self.read_seconds(until))
            messages = self.current_messages(turn, through=None if current or closing else boundary, until=until)
            settled = {}
            try:
                positions = [i for i, message in enumerate(messages) if message.get("id") == boundary]
                if len(positions) != 1:
                    hold("AUTH_ATTRIBUTION_AMBIGUOUS", "the retained native boundary is missing or duplicated")
                if current or closing:
                    observed = unique_json(read_evidence(turn["observation"]))
                    tail = verify_messages(messages, observed, allow_continuation=True)
                    complete = self.verify_history(messages, session, turn["prompt_message_id"], full=False)
                    known = self.known_continuation(turn)
                    if tail[:len(known)] != known:
                        hold("AUTH_ATTRIBUTION_AMBIGUOUS", "recorded continuation changed")
                    if tail != known:
                        check_continuation(tail, observed)
                        settled = dict(continuation=self.store.receipt(self.batch["batch_id"], self.json_bytes(tail)),
                                       boundary=tail[-1]["id"])
                        hold("DIRECTED_DECISION_SUPERSEDED", "session continued after the recorded decision")
                    if closing and not complete:
                        # Do not extend paged history limits for long sessions.
                        # The native full export is the independent backstop.
                        exported = export_session(self.client, session)
                        messages = exported["messages"]
                        if (exported.get("info", {}).get("id") != session
                                and not self.overlaps_dispatch(exported, observed)):
                            self.verify_fragment(messages, session, export_session_id=exported.get("info", {}).get("id") or "")
                            raise Hold("received an unrelated session during shutdown",
                                       code="AUTH_CURRENT_TURN_MISSING", stage="runtime")
                        self.verify_history(messages, session, turn["prompt_message_id"])
                        if verify_export(exported, observed, allow_continuation=True) != tail:
                            hold("AUTH_ATTRIBUTION_AMBIGUOUS", "native history changed at shutdown")
                    ends[session] = messages[-1]["id"]
                else:
                    self.record_fragment(messages[:positions[0]+1], session)
                    if material_tail(messages[positions[0]+1:]):
                        hold("DIRECTED_DECISION_SUPERSEDED", "another role session continued after its last dispatch")
            except ForksyncError as exc:
                # Missing transport is retryable. Only contradictory evidence
                # or observed execution can revoke a recorded decision.
                if exc.stage == "runtime":
                    raise
                evidence = self.store.receipt(self.batch["batch_id"], self.json_bytes(messages))
                self.details.setdefault("revocations", {})[key] = dict(exc.as_dict(), evidence=evidence, **settled)
                self.store.save(self.batch)
                raise
        return ends

    def close_decisions(self):
        """Stop the only authorized producer before Popen or CAS, including on resume."""
        record = self.details["runtime"]
        sessions = self.details["session_history"]
        if not record or record["database"] != native.verify_profile(self.config)["database"]:
            hold("DIRECTED_FINALITY_UNKNOWN", "no verified runtime for this decision")
        key = identity(record)
        stops = self.details.setdefault("decision_stops", {})
        turn_id = self.details["turns"][-1]["turn_id"]
        if key not in stops:
            if native.runtime_stopped(record, sessions):
                hold("DIRECTED_FINALITY_UNKNOWN", "the prior shutdown lacks a final session observation")
            before = native.session_cursors(record["database"], sessions)
            ends = self.fresh_decisions(closing=True)
            if self.client is None:
                hold("DIRECTED_FINALITY_UNKNOWN", "runtime stopped before the final live observation")
            # The opening sample must survive controller loss before the stop
            # request. A stopped generation can never supply a new opening sample.
            stops[key] = dict(turn_id=turn_id, before=before)
            if any(before["sessions"][sid]["last"] != mid for sid, mid in ends.items()):
                stops[key]["conflict"] = dict(observed_ends=ends)
            self.store.save(self.batch)
        proof = stops[key]
        if proof["turn_id"] != turn_id or proof.get("conflict"):
            hold("DIRECTED_FINALITY_UNKNOWN", "the recorded decision boundary changed")
        self.progress("Closing private runtime | verifying final session events")
        native.stop_client(record, native.limits(self.runtime), sessions)
        if not native.runtime_stopped(record, sessions):
            hold("DIRECTED_RUNTIME_SHUTDOWN_UNKNOWN", "cannot establish end of the admitted writer")
        self.client = None
        after = native.session_cursors(record["database"], sessions)
        if after != proof["before"]:
            proof["conflict"] = after
            self.store.save(self.batch)
            hold("DIRECTED_FINALITY_UNKNOWN", "native events changed across the final observation and shutdown")
        if "after" not in proof:
            proof["after"] = after
            self.store.save(self.batch)

    def retire_unused_permission(self, blocker):
        """Only a settled append can go back to review. Never strand an unused CAS on expiry."""
        turn = self.details["turns"][-1]
        revoke = self.details.get("revocations", {}).get(turn["turn_id"])
        reassess = blocker["code"] == "DIRECTED_DECISION_SUPERSEDED"
        if reassess and (not revoke or not revoke.get("continuation") or revoke.get("retired")):
            return
        if turn["role"] != "accept" or self.batch["next_operation"] not in {"accept", "validation", "promotion"}:
            return
        pending = self.store.pending()
        if pending:
            if pending["kind"] != "promotion":
                return  # ambiguous validation launch cannot be abandoned here
            intent = pending["intent"]
            if (intent["expected_old"] != self.details["destination_expected"]
                    or intent["destination_ref"] != ref(self.config["destination_branch"])
                    or intent["gate"]["review"] != turn["turn_id"]
                    or checked_tip(self.repository, self.config["destination_branch"]) != intent["expected_old"]):
                return
        if reassess:
            reason = rejection(turn, blocker)
            self.details.setdefault("rejections", {})[turn["turn_id"]] = reason
            self.details["final_review"] = None
            self.batch["next_operation"] = "accept"
            revoke["retired"] = True
            blocker["next_action"] = resume_action(self.batch, "accept", reason)
        if pending:
            self.store.complete(self.batch, pending, {"unchanged_tip": intent["expected_old"]}, abandoned=True)

    def record_interval(self, effect, source, text):
        """Freeze part ownership at first idle, even across interrupted polling."""
        intent = effect["intent"]
        if intent.get("conflicting_observation") or intent.get("conflicting_export"):
            hold("AUTH_ATTRIBUTION_AMBIGUOUS", "conflicting native evidence requires reconciliation")
        batch_id = self.batch["batch_id"]
        if first := intent.get("initial_source"):
            original = unique_json(read_evidence(first))
            tail = original.pop("continuation", [])
            current = source.copy()
            if (current.pop("continuation", [])[:len(tail)] != tail or current != original
                    or digest(text.encode()) != intent["initial_report"]["sha256"]):
                conflict = self.store.receipt(batch_id, self.json_bytes(source))
                self.store.amend_intent(effect, dict(intent, conflicting_observation=conflict))
                hold("AUTH_ATTRIBUTION_AMBIGUOUS", "execution source changed after its initial observation")
        else:
            report = self.store.receipt(batch_id, text.encode(), "md")
            initial = self.store.receipt(batch_id, self.json_bytes(source))
            self.store.amend_intent(effect, dict(intent, initial_source=initial, initial_report=report))

    def capture_source(self, effect, observation):
        """Link the initial source before any export or wait that could replace it."""
        batch_id = self.batch["batch_id"]
        intent = effect["intent"]
        data = observation.as_dict()
        observed = self.store.receipt(batch_id, self.json_bytes(data))
        report = intent["initial_report"]
        if "terminal_observation" in intent:
            prior = unique_json(read_evidence(intent["terminal_observation"]))
            original_tail = prior["source"].pop("continuation", [])
            current = dict(data["source"])
            tail = current.pop("continuation", [])
            if (any(prior.get(k) != data.get(k) for k in prior.keys() | data.keys()
                    if k not in ("quiescence", "admission", "source"))
                    or prior["source"] != current or tail[:len(original_tail)] != original_tail):
                self.store.amend_intent(effect, dict(intent, conflicting_observation=observed))
                hold("AUTH_ATTRIBUTION_AMBIGUOUS", "execution source changed after its initial observation")
            observed = intent["terminal_observation"]
        elif "terminal_report" in intent:
            hold("DIRECTED_SOURCE_MISSING", "historical capture retained only the aggregate, without independent boundaries")
        else:
            self.store.amend_intent(effect, dict(intent, terminal_report=report, terminal_observation=observed))
        if effect["intent"].get("conflicting_observation") or effect["intent"].get("conflicting_export"):
            hold("AUTH_ATTRIBUTION_AMBIGUOUS", "conflicting native evidence requires reconciliation")
        return report, observed

    def completed_prompt(self, turn):
        effect = self.store.effect(turn["effect_id"])
        if (not effect or effect["kind"] != "prompt" or effect["status"] != "completed"
                or effect["batch_id"] != self.batch["batch_id"]):
            hold("DIRECTED_REVIEW_STALE", "missing the original completed prompt effect")
        return effect

    def verify_admission(self, effect, observed):
        value = effect["intent"].get("admission")
        active = value.get("active_sessions") if isinstance(value, dict) else None
        if active and isinstance(active, list):
            self.remember_activity(sid for sid in active if isinstance(sid, str))
        native.require_admission(value)
        dispatch = unique_json(read_evidence(observed)).get("admission")
        native.require_admission(dispatch.get("admission_quiescence") if isinstance(dispatch, dict) else None)

    def read_seconds(self, until):
        seconds = self.runtime["limits"]["request_seconds"]
        if until is None:
            return seconds
        self.check_stop()
        remaining = until - time.monotonic()
        if remaining <= 0:
            hold("DIRECTED_WRITER_UNRECONCILED", "writer admission window expired before dispatch")
        return min(seconds, remaining)

    def await_admission(self, pending=None, *, creating_session=False, until=None):
        """Only repeat read-only checks, never the intent, turn charge or POST."""
        intent = pending["intent"] if pending else None
        deadline = intent["deadline"] if intent else None
        allowance = self.runtime["limits"]["quiescence_seconds"]
        remaining = self.budget()
        if remaining is not None:
            allowance = min(allowance, remaining)
        if deadline is not None:
            allowance = min(allowance, deadline - time.time())
        # The first positive activity starts one wait window. Carry it across
        # session creation and turn reservation. Neither buys a fresh retry.
        limit = time.monotonic() + allowance
        waited = until is not None
        until = min(until, limit) if waited else limit
        while True:
            self.check_stop()
            try:
                if creating_session:
                    self.require_quiet(until=until)
                else:
                    self.fresh_decisions(until=until)
                if waited:
                    self.budget()
                    verify_originals(self.authority)
                    check_locator(self.repository, self.details["visible"])
                    self.check_disk()
                if self.client is None:
                    hold("DIRECTED_RUNTIME_IDENTITY_CHANGED", "private service stopped before dispatch")
                if not intent:
                    self.read_seconds(until)
                    return until if waited else None
                session_id = intent["prompt"]["session_id"]
                binding = intent["invocation"]["manifest"]["binding"]
                rules = native.permissions(self.runtime, native.session_key(intent["invocation"]), self.protected_paths)
                session = native.verify_session(self.client, session_id, binding, self.repository.checkout, rules,
                                                deadline_seconds=self.read_seconds(until))
                # Reused sessions were checked against their recorded boundaries
                # above. The only valid history before our first POST is empty.
                if (not any(turn["session_id"] == session_id for turn in self.details["turns"])
                        and self.client.messages(session_id, latest_page=True, deadline_seconds=self.read_seconds(until))):
                    hold("AUTH_ATTRIBUTION_AMBIGUOUS", "unexpected messages before the first prompt in the role session")
                quiet = observe_quiescence(self.client, session_id, deadline_seconds=until - time.monotonic(),
                                          on_active=native.block_active)
                native.require_admission(quiet.as_dict())
                self.read_seconds(until)
                return session, quiet
            except native.ActiveSessions as exc:
                self.remember_activity(exc.sessions)
                left = until - time.monotonic()
                if left <= 0.025 or self.interrupted():
                    raise
                self.progress("Waiting for private session activity to clear | prompt not sent | auto-rechecking",
                              periodic=waited)
                waited = True
                time.sleep(min(0.25, left / 2))

    def prompt(self, role, pending, *, bounded=False, confirm_reboot=False):
        native.require_probe_cleanup(self.repository.layout)
        native.verify_profile(self.config)
        until = None
        if pending is None or pending["kind"] != "prompt":
            if pending is None:
                # A repair of incomplete execution needs another full run.
                # Check after closing the old effect, including on resume.
                prior = self.details.get("last_validation")
                if role == "implement" and prior and not prior["execution_complete"]:
                    self.budget("validation_runs")
                self.budget("turns")
                self.check_disk()
            key = native.session_key(dict(role=role, recovery=next_recovery(self, role)))
            self.check_stop()
            if (pending and pending["kind"] == "session_create"
                    and pending["intent"].get("session_key", role) != key):
                # New operator context superseded a pending clarification.
                self.ensure_runtime(role, pending, pending["intent"].get("session_key", role))
                return
            until = self.ensure_runtime(role, pending, key)
            self.check_stop()
            self.budget("turns")
            until = self.await_admission(until=until)
            # Reconciled startup/session effects must not admit a new turn
            # when disk headroom has been lost in the meantime.
            self.check_disk()
            anchor = self.details["current_checkpoint"]
            base = exact_workspace(self.repository, self.details["work_branch"], anchor["commit"], anchor["tree"])
            invocation = build_invocation(self, role, uuid4().hex, self.binding(role))
            session_id = self.details["sessions"][native.session_key(invocation)]
            prompt = prepare_prompt_intent(session_id=session_id, attempt_id=invocation["turn_id"],
                                           request_hash=invocation["prompt"]["sha256"])
            remaining = self.budget("turns")
            start = self.charged_at
            wait = self.runtime["limits"]["wait_seconds"]
            duration = min((value for value in (wait, remaining) if value is not None), default=None)
            deadline = None if duration is None else start + duration
            self.details["consumption"]["turns"] += 1
            pending = self.store.begin(self.batch, "prompt", dict(invocation=invocation, prompt=prompt.as_dict(),
                                       anchor_commit=anchor["commit"], before=base.snapshot(),
                                       git_before=git_identity(self.repository), sent=False, started_at=start, deadline=deadline))
            self.progress.milestone(f"{turn_label(invocation)} | turn {self.details['consumption']['turns']} reserved")
        intent = pending["intent"]
        if (not bounded and intent.get("stop") and "reopen" not in intent
                and not native.runtime_stopped(self.details["runtime"], self.details["session_history"])):
            hold("DIRECTED_STOP_PENDING", "reconcile the previously requested private runtime stop")
        invocation = intent["invocation"]
        if role == "accept" and self.recipe_evolution and not intent["sent"]:
            self.shaped_recipe(self.details["final_candidate"])
            if invocation["manifest"].get("candidate_recipe") != self.details["candidate_recipe"]:
                hold("DIRECTED_EVIDENCE_STALE", "the review invocation has a different recipe")
        if role != invocation["role"]:
            hold("DIRECTED_PROMPT_ROLE_CHANGED", "the pending prompt belongs to a different role")
        prompt = prepare_prompt_intent(**intent["prompt"])
        binding = invocation["manifest"]["binding"]
        if (prompt.session_id != self.details["sessions"].get(native.session_key(invocation))
                or prompt.attempt_id != invocation["turn_id"]
                or invocation.get("recovery") != invocation["manifest"].get("recovery")
                or prompt.request_hash != digest(read_evidence(invocation["prompt"]))
                or binding != self.binding(role) or identity(invocation["manifest"]) != invocation["manifest_sha256"]
                or invocation["manifest"]["authority_sha256"] != self.batch["authority_sha256"]):
            hold("AUTH_ATTRIBUTION_AMBIGUOUS", "prompt does not match the authorized invocation")
        client, reboot = self.prompt_client(pending, prompt, role, bounded, confirm_reboot)
        intent = pending["intent"]
        if not intent["sent"]:
            # A durably unsent prompt may be held, but never gate observation
            # or reconciliation of a possibly admitted prompt on disk space.
            self.check_disk()
            if self.repository.observe().snapshot() != intent["before"] or not self.prompt_git_matches(intent):
                hold("DIRECTED_UNKNOWN_WORK", "checkout or Git state changed before prompt admission")
            deadline = intent["deadline"]
            if self.interrupted() or (deadline is not None and time.time() >= deadline):
                self.charge_time()
                self.store.complete(self.batch, pending, {"sent": False}, abandoned=True)
                hold("DIRECTED_PROMPT_NOT_DISPATCHED", "prompt was stopped before dispatch")
            if recovery := invocation.get("recovery"):
                access = ("tools denied" if recovery.get("clarification") else
                          "ordinary shell access, model usage and possible edits or validation")
                self.progress.milestone(f"{recovery['action']} | {role.upper()} | prior {recovery['code']} | {access}")
            publish_inputs(self.repository, self.details["visible"], invocation["visible"])
            self.details["visible"] = invocation["visible"]
            self.store.save(self.batch)
            session, quiet = self.await_admission(pending, until=until)
            text = read_evidence(invocation["prompt"]).decode()
            if "\0" in text or len(text.encode()) > self.runtime["limits"]["max_prompt_bytes"]:
                hold("DIRECTED_PROMPT_TOO_LARGE", "the frozen invocation exceeds the prompt bound")
            if self.repository.observe().snapshot() != intent["before"] or not self.prompt_git_matches(intent):
                hold("DIRECTED_UNKNOWN_WORK", "checkout or Git state changed at writer admission")
            request_seconds = self.runtime["limits"]["request_seconds"]
            if deadline is not None:
                request_seconds = min(request_seconds, deadline - time.time())
            if request_seconds <= 0 or self.interrupted():
                self.charge_time()
                self.store.complete(self.batch, pending, {"sent": False}, abandoned=True)
                hold("DIRECTED_PROMPT_NOT_DISPATCHED", "the turn stopped before prompt admission")
            intent = dict(intent, sent=True, admission=quiet.as_dict(), writer_contract="exclusive_checkout")
            self.store.amend_intent(pending, intent)
            purpose = f" {invocation['purpose']}" if role == "accept" else ""
            self.progress(f"dispatch {role.upper()}{purpose} {prompt.prompt_message_id}")
            if deadline is not None:
                request_seconds = min(request_seconds, deadline - time.time())
            if self.interrupted() or request_seconds <= 0:
                # Still on the synchronous side of POST. No admission is possible.
                self.charge_time()
                self.store.complete(self.batch, pending, {"sent": False}, abandoned=True)
                hold("DIRECTED_PROMPT_NOT_DISPATCHED", "stopped before prompt POST")
            dispatched = native.submit(client, prompt, text, session, quiet, request_seconds)
            intent = dict(intent, acknowledgement=dispatched.acknowledgement)
            self.store.amend_intent(pending, intent)
            self.progress.acknowledged_request(invocation, self.details)
        else:
            state = "acknowledged" if intent.get("acknowledgement") else "possibly sent"
            self.progress.milestone(f"{turn_label(invocation)} | checking {state} request without resending")
            from ..runtime.session import Quiescence
            rules = native.permissions(self.runtime, native.session_key(invocation), self.protected_paths)
            session = native.verify_session(client, prompt.session_id, binding, self.repository.checkout, rules)
            value = intent.get("admission")
            try:
                quiet = Quiescence(tuple(value["active_sessions"]), value["inbox_items"], value["pending_approvals"])
            except (KeyError, TypeError):
                hold("DIRECTED_ADMISSION_CONFLICT", "missing or malformed original prompt inventory",
                     "preserve the checkout and dispatch evidence without resending")
            dispatched = native.dispatch_from(prompt, session, quiet, intent.get("acknowledgement", {}))

        def stop_turn():
            native.interrupt_prompt(self, pending)
            self.require_quiet()

        read_only = bool(bounded or reboot or intent.get("interrupted") or "terminal_workspace" in intent)
        activity = "reading" if read_only else "waiting for"
        self.progress.last_event = None
        self.progress(f"{role.upper()} {activity} native turn | observation unknown")
        client.progress = self.progress
        observation = native.observe_directed(client, dispatched, binding, intent["deadline"],
                                             self.runtime, self.interrupted, stop_turn,
                                             read_only=read_only, verify_full_export_afterward=True,
                                             on_active=self.remember_activity,
                                             on_source=lambda source, text: self.record_interval(pending, source, text),
                                             on_history=lambda page: self.record_fragment(page, prompt.session_id),
                                             on_wait=lambda: self.waiting(pending["intent"], client))
        report, observed = self.capture_source(pending, observation)
        self.require_quiet(wait_for_writers=not read_only, writer_deadline=intent["deadline"])
        snapshot = self.repository.observe().snapshot()
        if reboot and identity(snapshot) != reboot["workspace_sha256"]:
            hold("DIRECTED_UNKNOWN_WORK", "workspace changed during reboot recovery")
        stopped_workspace = pending["intent"].get("stopped_workspace_sha256")
        if stopped_workspace and identity(snapshot) != stopped_workspace:
            hold("DIRECTED_UNKNOWN_WORK", "checkout changed after the private runtime stopped")
        prior = pending["intent"].get("terminal_workspace")
        if prior is not None and snapshot != prior:
            hold("DIRECTED_UNKNOWN_WORK", "workspace changed after the terminal turn was observed")
        if prior is None:
            self.store.amend_intent(pending, dict(pending["intent"], terminal_workspace=snapshot,
                                                  terminal_git=git_identity(self.repository)))
        try:
            self.progress(f"{role.upper()} terminal {observation.outcome}, exporting session")
            exported = export_session(client, prompt.session_id)
            native_export = self.store.receipt(self.batch["batch_id"], self.json_bytes(exported))
            intent = pending["intent"]
            original = unique_json(read_evidence(observed))
            if not self.overlaps_dispatch(exported, original):
                unmatched = dict(intent.get("unmatched_exports", {}))
                unmatched[native_export["sha256"]] = native_export
                self.store.amend_intent(pending, dict(intent, unmatched_exports=unmatched))
                try:
                    self.verify_unmatched(native_export, original)
                except ForksyncError:
                    self.store.amend_intent(pending, dict(pending["intent"], conflicting_export=native_export))
                    raise
                hold("AUTH_CURRENT_TURN_MISSING", "export does not identify this session and request",
                     "preserve the session and resume to read the original prompt again without replay")
            # Link each new read before checking it. A restart must also check
            # interrupted reads and older journals' misclassified "unmatched" data.
            reads = list(intent.get("export_reads", []))
            if not reads and "terminal_export" in intent:
                reads.append(intent["terminal_export"])
            if not reads or reads[-1] != native_export:
                reads.append(native_export)
                self.store.amend_intent(pending, dict(intent, terminal_export=reads[0], export_reads=reads))
            try:
                messages = None
                for evidence in intent.get("unmatched_exports", {}).values():
                    self.verify_unmatched(evidence, original)
                tail = []
                for evidence in reads:
                    prior = exported if evidence == native_export else unique_json(read_evidence(evidence))
                    current = verify_export(prior, original, allow_continuation=True)
                    self.verify_history(prior["messages"], prompt.session_id, prompt.prompt_message_id)
                    if current[:len(tail)] != tail:
                        hold("AUTH_ATTRIBUTION_AMBIGUOUS", "original export continuation changed")
                    tail = current
                self.require_quiet()
                messages = self.current_messages(observation.as_dict())
                current = verify_messages(messages, observation.as_dict(), allow_continuation=True)
                self.verify_history(messages, prompt.session_id, prompt.prompt_message_id, full=False)
                if current[:len(tail)] != tail:
                    hold("AUTH_ATTRIBUTION_AMBIGUOUS", "native continuation disappeared after export")
                if retained := pending["intent"].get("continuation"):
                    earlier = unique_json(read_evidence(retained))
                    if current[:len(earlier)] != earlier:
                        hold("AUTH_ATTRIBUTION_AMBIGUOUS", "previously observed post-export activity changed")
                if current:
                    continuation = self.store.receipt(self.batch["batch_id"], self.json_bytes(current))
                    self.store.amend_intent(pending, dict(pending["intent"], continuation=continuation))
                    check_continuation(current, observation.as_dict())
                    self.store.amend_intent(pending, dict(pending["intent"], boundary=current[-1]["id"]))
            except ForksyncError as exc:
                if exc.code in {"AUTH_ATTRIBUTION_AMBIGUOUS", "AUTH_CURRENT_TURN_MISSING",
                                "AUTH_EXECUTION_IDENTITY_MISMATCH", "AUTH_TERMINAL_NOT_OBSERVED"}:
                    conflict = dict(pending["intent"], conflicting_export=evidence)
                    if messages is not None:
                        conflict["conflicting_messages"] = self.store.receipt(self.batch["batch_id"], self.json_bytes(messages))
                    self.store.amend_intent(pending, conflict)
                    if exc.code == "AUTH_CURRENT_TURN_MISSING":
                        hold("AUTH_ATTRIBUTION_AMBIGUOUS", "correlated native evidence contradicts the dispatch identity")
                raise
            self.progress("export matches observed turn")
        except (OSError, ValueError, MemoryError, RecursionError) as exc:
            hold("DIRECTED_TURN_EVIDENCE_MISSING", f"native evidence capture failed ({type(exc).__name__})")
        commands = focused_command_outcomes(exported, observation, self.runtime["shell_action"],
                                            retain_empty="recipe_argv" in invocation["manifest"])
        focused = self.store.receipt(self.batch["batch_id"], self.json_bytes(dict(
            turn_id=invocation["turn_id"], prompt_message_id=prompt.prompt_message_id,
            admission_checkpoint=invocation["manifest"]["checkpoint"],
            workspace_before_sha256=identity(intent["before"]), workspace_terminal_sha256=identity(snapshot),
            source_at_command=None, commands=commands,
        ))) if commands else None
        self.require_quiet()
        # A possibly sent prompt still needs observation and writer release.
        # Preserve its evidence but never attribute edits or decisions to a
        # dispatch made against a negative inventory by an older controller.
        self.verify_admission(pending, observed)
        self.finish_turn(pending, observation, report, native_export, observed, focused)

    def is_protected(self, path):
        return any(path == pattern.removesuffix("/**") or path.startswith(pattern.removesuffix("/**") + "/")
                   for pattern in self.protected_paths)

    def restores_absence(self, workspace):
        # Merge conflict resolution can leave upstream instructions in the
        # draft. Only their deletion can produce the frozen absence at F0.
        return ("AGENTS.md" not in self.authority["sources"]
                and any(item.path == b"AGENTS.md" and item.kind == "missing"
                        for item in workspace.content_identity)
                and any(change.path == b"AGENTS.md" and change.status == b".D"
                        for change in workspace.changes))

    def implementation_delta(self, intent, authority, turn_id, next_operation):
        if intent.get("writer_contract") != "exclusive_checkout":
            hold("DIRECTED_UNKNOWN_WORK", "the pending turn lacks exclusive writer admission")
        workspace = self.repository.inspect_workspace_changes(self.lock, authority)
        if workspace.snapshot() != intent["terminal_workspace"] or not self.prompt_git_matches(intent):
            hold("DIRECTED_UNKNOWN_WORK", "workspace or Git state changed before checkpoint admission")
        for path in workspace.changed_paths:
            if path == b"AGENTS.md" and self.restores_absence(workspace):
                continue
            if self.is_protected(os.fsdecode(path)):
                hold("DIRECTED_PROTECTED_PATH", f"implementation edited protected path {os.fsdecode(path)}")
        return dict(workspace=workspace.snapshot(), turn_id=turn_id,
                    git_identity=intent["git_before"], next_operation=next_operation)

    def recover_instruction_removal(self):
        # Older controllers completed the prompt but refused the delta. Keep
        # that history intact and admit only the exact recorded deletion.
        if not self.details["turns"] or not self.context_pending():
            return
        turn = self.details["turns"][-1]
        anchor = self.details["current_checkpoint"]
        if (turn["role"] != "implement" or turn["status"] != "incomplete"
                or (turn["result"] or {}).get("status") != "ready_for_acceptance"
                or turn["manifest"]["checkpoint"] != anchor or not self.restores_absence(self.repository.observe())):
            return
        effect = self.store.effect(turn["effect_id"])
        intent = effect["intent"]
        observed = effect["observed"]
        if (effect["batch_id"] != self.batch["batch_id"] or effect["kind"] != "prompt"
                or effect["status"] != "completed" or not intent["sent"] or intent.get("interrupted")
                or intent["anchor_commit"] != anchor["commit"] or observed["turn_id"] != turn["turn_id"]
                or any(turn[k] != v for k, v in intent["invocation"].items())
                or any(turn[k] != v for k, v in intent["prompt"].items())
                or any(observed[k] != turn[k] for k in ("export", "observation", "report"))):
            hold("DIRECTED_UNKNOWN_WORK", "completed implementation evidence differs")
        for key in ("prompt", "report", "export", "observation", "focused_commands"):
            if turn.get(key):
                read_evidence(turn[key])
        observation = unique_json(read_evidence(turn["observation"]))
        if (observation["outcome"] != "succeeded" or observation["identity"] != turn["actual_binding"]
                or any(observation[k] != v for k, v in intent["prompt"].items())
                or any(event["status"] not in {"completed", "error"} for event in observation["tool_events"])):
            hold("DIRECTED_WRITER_UNRECONCILED", "completed turn cannot establish the recorded delta")
        self.require_quiet()
        authority = git_authority(self, self.details["work_branch"], anchor["commit"])
        delta = self.implementation_delta(intent, authority, turn["turn_id"], "implement")
        self.details["attributable_delta"] = delta
        self.batch["next_operation"] = "checkpoint"
        self.store.save(self.batch)

    def repair_red_validation(self):
        """Ordinary target updates require green validation before final ACCEPT."""
        return ((self.authority.get("internal_config") or self.authority.get("repeat_from"))
                and not self.config["validation"]["policy"]["allow_inherited_preexisting"]
                and not self.active_inherited_red_review())

    def recover_stat_only_hold(self):
        """Reconcile a completed evidence-only retry proposal misclassified by old Git observation."""
        blocker = self.details.get("blocker") or {}
        candidate = self.details.get("final_candidate")
        receipt = self.details.get("last_validation")
        turns = self.details["turns"]
        if (self.batch["status"] != "hold" or blocker.get("code") != "GIT_ASSIGNMENT_EMPTY"
                or blocker.get("message") != "assignment produced no workspace changes"
                or blocker.get("stop_requested") or blocker.get("release", {}).get("work") != "stopped"
                or not turns or not candidate or candidate != self.details["current_checkpoint"]
                or not receipt or receipt["exit_code"] == 0 or not receipt["execution_complete"]
                or not self.review_before_validation or not self.repair_red_validation()
                or self.context_pending() or self.details.get("attributable_delta")):
            return
        turn = turns[-1]
        result = turn.get("result") or {}
        manifest = turn["manifest"]
        if (turn["role"] != "implement" or turn["status"] != "incomplete"
                or result.get("status") != "ready_for_acceptance" or result["knowledge_proposals"]
                or manifest["checkpoint"] != candidate or manifest["validation"] != self.details["validation_ref"]
                or manifest["authority_sha256"] != self.batch["authority_sha256"]
                or manifest["binding"] != self.binding("implement") or not turn.get("focused_commands")):
            return

        effect = self.store.effect(turn["effect_id"])
        if not effect:
            hold("DIRECTED_UNKNOWN_WORK", "missing completed implementation effect")
        intent, observed = effect["intent"], effect["observed"]
        if (effect["batch_id"] != self.batch["batch_id"] or effect["kind"] != "prompt"
                or effect["status"] != "completed" or not intent["sent"] or intent.get("interrupted")
                or intent["writer_contract"] != "exclusive_checkout" or intent["anchor_commit"] != candidate["commit"]
                or observed["turn_id"] != turn["turn_id"]
                or any(turn[k] != v for k, v in intent["invocation"].items())
                or any(turn[k] != v for k, v in intent["prompt"].items())
                or any(observed[k] != turn[k] for k in ("export", "observation", "report"))
                or intent.get("terminal_report") != turn["report"]):
            hold("DIRECTED_UNKNOWN_WORK", "completed implementation evidence differs")

        # The only permitted difference is the historical stale-stat flag.
        # No content, stage, branch, commit or original authority may differ.
        self.require_quiet()
        authority = git_authority(self, self.details["work_branch"], candidate["commit"])
        workspace = self.repository.verify_admission(self.lock, authority, require_clean=True)
        snapshot = workspace.snapshot()
        if (intent["before"] != snapshot
                or intent["terminal_workspace"] != dict(snapshot, worktree_matches_index=False)):
            return
        verify_delivery(self.repository, self.config, candidate)
        check_locator(self.repository, turn["visible"])
        for key in ("prompt", "report", "export", "observation", "focused_commands"):
            read_evidence(turn[key])
        observation = unique_json(read_evidence(turn["observation"]))
        if (observation["outcome"] != "succeeded" or observation["identity"] != turn["actual_binding"]
                or any(observation[k] != v for k, v in intent["prompt"].items())
                or any(event["status"] not in {"completed", "error"} for event in observation["tool_events"])
                or observation["assistant_text"].encode() != read_evidence(turn["report"])):
            hold("DIRECTED_WRITER_UNRECONCILED", "completed turn cannot establish the recorded retry evidence")
        focused = unique_json(read_evidence(turn["focused_commands"]))
        if (focused["turn_id"] != turn["turn_id"] or focused["prompt_message_id"] != turn["prompt_message_id"]
                or focused["admission_checkpoint"] != candidate
                or focused["workspace_before_sha256"] != identity(snapshot)
                or focused["workspace_terminal_sha256"] != identity(intent["terminal_workspace"])):
            hold("DIRECTED_UNKNOWN_WORK", "focused evidence differs from the completed turn")
        open_ids = {key for key, item in self.details["findings"].items() if item["status"] != "closed"}
        blocking_ids = {key for key in open_ids if self.details["findings"][key]["payload"]["blocking"]}
        verify_export(unique_json(read_evidence(turn["export"])), observation)
        self.fresh_decisions()
        if native_result(observation, intent["invocation"], open_ids, blocking_ids=blocking_ids) != (
                result, turn.get("decision")):
            hold("DIRECTED_UNKNOWN_WORK", "completed implementation result differs")
        self.unchanged_findings(blocking_ids)

        # Keep the original effect, report, observation, focused commands and
        # blocker. Only reconcile the controller's classification; the usual
        # retry admission and independent readiness review still apply.
        turn["status"] = "succeeded"
        try:
            self.revalidate_unchanged_candidate(turn, workspace)
        except (ForksyncError, OSError, ValueError):
            turn["status"] = "incomplete"
            raise
        turn["reconciliation"] = dict(rule="stat-only/1", effect_id=effect["effect_id"],
                                      observation_sha256=turn["observation"]["sha256"], original_status="incomplete", blocker=blocker,
                                      terminal_workspace_sha256=identity(intent["terminal_workspace"]),
                                      reconciled_workspace_sha256=identity(snapshot))
        for finding_id in result["findings_addressed"]:
            self.details["findings"][finding_id].update(status="addressed", addressed_by_turn_id=turn["turn_id"])
        self.batch["next_operation"] = "accept"
        self.batch["status"] = "active"
        self.details["blocker"] = None
        self.charge_time()
        self.store.save(self.batch)
        self.progress("Recovered completed evidence-only IMPLEMENT; independent retry review still required", permanent=True)

    def needs_readiness(self):
        # A red receipt remains visible during the independent retry decision.
        receipt = self.details.get("last_validation")
        return self.review_before_validation and (
            receipt is None or (self.repair_red_validation() and receipt["exit_code"] != 0))

    def recent_evidence(self):
        """Look back through contiguous IMPLEMENT slices on this candidate and receipt only."""
        turns = self.details["turns"]
        clarified = clarified_sources(turns)
        for index in reversed(range(len(turns))):
            turn = turns[index]
            if (turn["role"] != "implement" or turn["manifest"]["checkpoint"] != self.details["final_candidate"]
                    or turn["manifest"]["validation"] != self.details["validation_ref"]):
                break
            if not turn.get("focused_commands"):
                continue
            if turn["status"] == "succeeded" or (turn["turn_id"] in clarified
                    and new_observations(turn, turns[:index], checkout=self.config["checkout"])):
                yield turn, turns[:index]

    def active_inherited_red_review(self):
        """An explicit, receipt-bound authorization to review, not to accept."""
        approval = self.details.get("inherited_red_review")
        if (approval and approval["candidate"] == self.details.get("final_candidate")
                and approval["candidate"] == self.details["current_checkpoint"]
                and approval["validation"] == self.details.get("validation_ref")
                and approval["authority_sha256"] == self.batch["authority_sha256"]):
            return approval
        return None

    def authorize_inherited_red_review(self, path):
        candidate = self.details.get("final_candidate")
        receipt = self.details.get("last_validation")
        blocker = self.details.get("blocker") or {}
        if (self.batch["status"] != "hold" or blocker.get("release", {}).get("work") != "stopped"
                or self.batch["next_operation"] not in {"implement", "accept", "promotion"}
                or not candidate or candidate != self.details["current_checkpoint"]
                or not receipt or not receipt["execution_complete"] or not receipt["exit_code"]
                or self.details.get("attributable_delta") or self.context_pending()):
            hold("DIRECTED_INHERITED_REVIEW_SCOPE", "requires a stopped, unchanged candidate with complete red evidence and no outstanding engineering")
        verify_originals(self.authority)
        self.require_quiet()
        work = exact_workspace(self.repository, self.details["work_branch"], candidate["commit"], candidate["tree"])
        self.verified_validation(work)
        try:
            source = Path(path).resolve(strict=True)
            if not source.is_file() or source.stat().st_size > 64 * 1024 * 1024:
                raise ValueError("comparison must be a regular ZIP no larger than 64 MiB")
            data = source.read_bytes()
            with ZipFile(BytesIO(data)) as archive:
                if (not any(not member.is_dir() for member in archive.infolist())
                        or sum(member.file_size for member in archive.infolist()) > 256 * 1024 * 1024
                        or archive.testzip() is not None):
                    raise ValueError("comparison ZIP is empty, oversized or corrupt")
        except (OSError, ValueError, BadZipFile, RuntimeError, NotImplementedError) as exc:
            hold("DIRECTED_INHERITED_EVIDENCE_INVALID", str(exc))
        self.details["inherited_red_review"] = dict(
            candidate=candidate, validation=self.details["validation_ref"],
            authority_sha256=self.batch["authority_sha256"],
            comparison=self.store.receipt(self.batch["batch_id"], data, "zip"))
        self.details["final_review"] = None
        self.batch["next_operation"] = "accept"
        self.store.save(self.batch)

    def authorize_validation_retry(self, context_digest):
        """One explicit exception to the autonomous retry cap, never to acceptance."""
        candidate = self.details.get("final_candidate")
        receipt = self.details.get("last_validation")
        blocker = self.details.get("blocker") or {}
        if (self.batch["status"] != "hold" or blocker.get("release", {}).get("work") != "stopped"
                or self.batch["next_operation"] != "implement"
                or not candidate or candidate != self.details["current_checkpoint"]
                or not receipt or not receipt["execution_complete"] or not receipt["exit_code"]
                or not self.review_before_validation or not self.repair_red_validation()
                or candidate["tree"] not in self.details.get("same_tree_validation_retries", {})
                or self.details.get("attributable_delta")
                or context_digest in self.details.get("engineering_context", {})):
            hold("DIRECTED_RETRY_SCOPE", "an extra retry requires a stopped, unchanged red candidate, spent retry and new evidence")
        verify_originals(self.authority)
        self.require_quiet()
        workspace = exact_workspace(self.repository, self.details["work_branch"], candidate["commit"], candidate["tree"])
        self.verified_validation(workspace)
        self.details["operator_validation_retry"] = dict(
            candidate=candidate, receipt_id=receipt["receipt_id"], context_digest=context_digest)

    def approved_validation_retry(self):
        approval = self.details.get("operator_validation_retry")
        if (approval and approval["candidate"] == self.details.get("final_candidate")
                and approval["receipt_id"] == (self.details.get("last_validation") or {}).get("receipt_id")
                and approval["context_digest"] in self.details.get("engineering_context", {})):
            return approval
        return None

    def revalidate_unchanged_candidate(self, record, workspace):
        receipt = self.verified_validation(workspace)
        candidate = self.details["final_candidate"]
        retries = self.details.setdefault("same_tree_validation_retries", {})
        approval = self.approved_validation_retry()
        if candidate["tree"] in retries and not approval:
            hold("DIRECTED_NO_PROGRESS", "retry exhausted on this tree. Fix a proven fork regression or report the blocker")
        # Keep the real first red receipt; a focused pass is not a full-profile pass.
        if self.review_before_validation:
            for witness, prior in self.recent_evidence():
                if approval and approval["context_digest"] not in witness["manifest"].get("engineering_context", {}):
                    continue
                if checks := new_observations(witness, prior, successful_shell=True):
                    break
            else:
                hold("DIRECTED_NO_PROGRESS", "unchanged red candidate requires a new successful focused check "
                     "of the failed operation without masked exits, in the relevant working directory")
            self.details["validation_retry"] = dict(receipt_id=receipt["receipt_id"], turn_id=witness["turn_id"],
                                                    checks=checks, focused_commands=witness["focused_commands"])
            if approval:
                self.details["validation_retry"]["operator_approval"] = approval
        else:
            focused = record.get("focused_commands")
            if not new_observations(record, self.details["turns"][:-1], successful_shell=True):
                hold("DIRECTED_NO_PROGRESS", "retrying the unchanged red candidate requires new successful focused evidence")
            retries[candidate["tree"]] = dict(receipt_id=receipt["receipt_id"], turn_id=record["turn_id"],
                                              focused_commands=focused)
        self.details["final_review"] = None

    def finish_turn(self, effect, observation, report, native_export, observed, focused):
        intent = effect["intent"]
        invocation = intent["invocation"]
        role = invocation["role"]
        turn_id = invocation["turn_id"]
        work = self.details["work_branch"]
        anchor = self.details["current_checkpoint"]
        authority = git_authority(self, work, anchor["commit"])
        workspace = self.repository.verify_admission(self.lock, authority, require_clean=False)
        if workspace.snapshot() != intent["terminal_workspace"]:
            hold("DIRECTED_UNKNOWN_WORK", "workspace changed after terminal observation")
        blocker = None
        result = decision = None
        open_ids = {key for key, item in self.details["findings"].items() if item["status"] != "closed"}
        blocking_ids = {key for key in open_ids if self.details["findings"][key]["payload"]["blocking"]}
        try:
            check_locator(self.repository, invocation["visible"])
            if intent.get("interrupted") or self.interrupted():
                hold("DIRECTED_INTERRUPTED", "operator interrupted the recorded native turn")
            if intent.get("continuation"):
                hold("DIRECTED_DECISION_SUPERSEDED", "material native history followed the first idle")
            source = observation.source
            if source.get("conflict") or source["prompt_sha256"] != observation.request_hash:
                hold("AUTH_ATTRIBUTION_AMBIGUOUS", source.get("conflict") or "observed prompt differs from submitted text")
            if not observation.succeeded:
                reason = "native turn did not complete successfully"
                if observation.terminal_error_type == "provider.no-route":
                    binding = invocation["manifest"]["binding"]
                    reason = f"provider.no-route: model {binding['provider_id']}/{binding['model_id']} unavailable"
                elif observation.terminal_error_type == "provider.transport":
                    binding = invocation["manifest"]["binding"]
                    reason = f"provider.transport: model {binding['provider_id']}/{binding['model_id']} transport failed"
                hold("DIRECTED_TURN_INCOMPLETE", reason)
            result, decision = native_result(observation.as_dict(), invocation, open_ids,
                                             blocking_ids=blocking_ids, focused=focused)
        except ForksyncError as exc:
            blocker = exc.as_dict()
        record = dict(invocation, batch_id=self.batch["batch_id"], effect_id=effect["effect_id"],
                      **intent["prompt"], status="incomplete" if blocker else "succeeded",
                      result=result, decision=decision, report=report, export=native_export, observation=observed,
                      continuation=intent.get("continuation"), boundary=intent.get("boundary", observation.idle_message_id),
                      focused_commands=focused,
                      actual_binding=observation.identity, tool_event_count=len(observation.tool_events),
                      started_at=intent["started_at"], finished_at=time.time(),
                      active_seconds=max(0.0, time.time() - intent["started_at"]))
        self.details["turns"].append(record)
        clarifying = (record.get("recovery") or {}).get("clarification")
        if clarifying:
            # Never reuse a restricted history for engineering or a different report.
            self.details["sessions"].pop("clarification")
        self.details[f"previous_{'implementation' if role == 'implement' else 'review'}"] = report["path"]
        next_operation = role
        preserve_delta = False
        try:
            verify_originals(self.authority)
            if self.recipe_evolution and self.details.get("final_candidate"):
                self.shaped_recipe(self.details["final_candidate"])
            check_locator(self.repository, invocation["visible"])
            if not self.prompt_git_matches(intent):
                hold("DIRECTED_GIT_CHANGED", "the native turn changed repository refs or local configuration")
            if any(event.status not in {"completed", "error"} for event in observation.tool_events):
                hold("DIRECTED_WRITER_UNRECONCILED", "the terminal native turn contains unresolved tool work")
            if clarifying:
                if observation.tool_events or workspace.snapshot() != intent["before"]:
                    hold("DIRECTED_CLARIFICATION_UNSAFE", "tool activity or workspace change during clarification")
            elif role == "accept":
                if workspace.snapshot() != intent["before"]:
                    hold("DIRECTED_REVIEW_EDITED", "ACCEPT did not preserve the exact candidate workspace",
                         "preserve unexpected work and reconcile the checkout before resuming")
            elif not workspace.clean:
                delta = self.implementation_delta(intent, authority, turn_id, role)
                preserve_delta = True
            if blocker:
                # All earlier attribution, quietness and Git checks still apply.
                # An empty terminal transport error is no more useful than no-route.
                if (blocker["code"] == "DIRECTED_TURN_INCOMPLETE"
                        and _retryable_empty_provider_turn(observation)
                        and workspace.snapshot() == intent["before"] and not intent.get("interrupted")):
                    hold(MODEL_UNAVAILABLE, blocker["message"])
                raise Hold(**blocker)
            if result["knowledge_proposals"]:
                self.details["pending_knowledge"].append(dict(turn_id=turn_id, proposals=result["knowledge_proposals"]))
            if role == "implement":
                if result["status"] == "ready_for_acceptance":
                    candidate = self.details.get("final_candidate")
                    reassign = ("owners" in result and result["owners"] != self.details.get("series_owners", {}))
                    if not preserve_delta and not reassign and candidate and anchor["tree"] == candidate["tree"]:
                        if anchor != candidate:
                            hold("DIRECTED_NO_PROGRESS", "repair returned to the rejected tree")
                        if self.details.get("last_validation") and not self.details["last_validation"]["execution_complete"]:
                            hold("DIRECTED_NO_PROGRESS", "incomplete validation requires a repaired candidate")
                        receipt = self.details.get("last_validation")
                        outstanding = self.unchanged_findings(blocking_ids)
                        if (self.repair_red_validation() and receipt and receipt["exit_code"] != 0
                                and (self.review_before_validation or not blocking_ids)):
                            self.revalidate_unchanged_candidate(record, workspace)
                            next_operation = "accept" if self.review_before_validation else "validation"
                        elif invocation["manifest"].get("engineering_context") and not outstanding:
                            # The note may arrive after shaping or validation.
                            if receipt:
                                self.verified_validation(workspace)
                            next_operation = "accept" if receipt or self.review_before_validation else "validation"
                        else:
                            self.evidence_followup(record, outstanding, workspace)
                            next_operation = "accept"
                    else:
                        next_operation = "shape"
                elif result["status"] == "hold":
                    hold("DIRECTED_IMPLEMENT_HOLD", "IMPLEMENT recorded unresolved blockers")
                elif self.review_before_validation and (not result["remaining_obligations"] or result["blockers"]):
                    hold("DIRECTED_NO_PROGRESS", "a partial slice needs concrete remaining obligations and no blocker")
                elif not preserve_delta and (not result["remaining_obligations"] or result["blockers"]
                                             or not new_observations(record, self.details["turns"][:-1])):
                    hold("DIRECTED_NO_PROGRESS", "continuation needs new observations and remaining obligations")
                for finding_id in result["findings_addressed"]:
                    self.details["findings"][finding_id].update(status="addressed", addressed_by_turn_id=turn_id)
            else:
                verdict = result["verdict"]
                if verdict == "findings":
                    self.record_findings(turn_id, result["findings"])
                    next_operation = "implement"
                elif verdict == "pass" and invocation["purpose"] == "readiness":
                    if not blocking_ids <= set(result["resolved_finding_ids"]):
                        hold("DIRECTED_FINDINGS_OPEN", "readiness review omitted explicit finding closure")
                    if (invocation.get("result_schema_version") in REVIEW_VERSIONS or self.details.get("validation_retry")) and not (
                            result["validation_assessment"] or "").strip():
                        hold("DIRECTED_VALIDATION_ASSESSMENT_MISSING", "explain the decisive evidence before validation")
                    check_retry(result, self.details.get("validation_retry"))
                    next_operation = "validation"
                elif verdict == "pass":
                    self.details["final_review"] = record
                    next_operation = "promotion"
                else:
                    hold("DIRECTED_ACCEPT_HOLD", "ACCEPT recorded unresolved evidence or behavior")
        except ForksyncError as exc:
            blocker = exc.as_dict()
            record["status"] = "incomplete"
            reason = record["rejection"] = rejection(record, blocker, delta=preserve_delta)
            reason["next_action"] = resume_action(self.batch, role, reason)
            if reason["eligibility"] == "clarify":
                reason["charged_turns"] = self.details["consumption"]["turns"]
            else:
                if clarifying and reason["code"] in (REPORT_DEFECT, MODEL_UNAVAILABLE):
                    blocker = dict(blocker, code=CLARIFICATION_LIMIT,
                                   message="Report clarification exhausted. " + reason["message"])
                self.details["deferred_hold"] = dict(blocker, next_action=reason["next_action"])
        if self.context_pending():
            self.details["final_review"] = None
            next_operation = "implement"
        if preserve_delta:
            self.details["attributable_delta"] = dict(delta, next_operation=next_operation)
            next_operation = "checkpoint"
        self.complete(effect, next_operation, {"turn_id": turn_id, "observation": observed, "report": report,
                                               "export": native_export})
        if decision and (decision["representation"] != "fenced" or decision.get("ignored_input_echo")):
            form = decision.get("ignored_input_echo") or decision["representation"] + " JSON"
            self.progress.milestone(f"{role.upper()} normalized {form} | {turn_id}")

    def unchanged_findings(self, blocking_ids):
        """Keep verified repairs open for final closure without asking for the same edit twice."""
        candidate = self.details["final_candidate"]
        reviews = {turn["turn_id"]: turn for turn in self.details["turns"] if turn["role"] == "accept"}
        outstanding = blocking_ids.copy()
        evidence_only = set()
        if self.review_before_validation:
            for review in reviews.values():
                if review["status"] == "succeeded" and review["candidate"] == candidate:
                    outstanding.difference_update(review["result"]["resolved_finding_ids"])
                    # A later final review can reopen a readiness conclusion,
                    # including a scheduled lane that omitted its witness.
                    if "resolution_bases" in review["manifest"] and review["result"]["verdict"] == "findings":
                        missing = blocking_ids.intersection(review["result"]["missing_evidence"])
                        outstanding.update(missing)
                        evidence_only.update(missing)
        # A retry cannot bypass a requested source change, even after a red run.
        for key in outstanding - evidence_only:
            finding = self.details["findings"][key]
            review = reviews[finding["source_turn_id"]]
            if (review["candidate"] != candidate
                    or finding["payload"]["id"] not in review["result"]["missing_evidence"]):
                hold("DIRECTED_NO_PROGRESS", "a rejected implementation requires a changed candidate")
        return outstanding

    def evidence_followup(self, record, blocking_ids, workspace):
        # A completed evidence-only slice since FINDINGS already demonstrated progress.
        evidence = {turn["turn_id"]: turn["focused_commands"]["sha256"] for turn, prior in self.recent_evidence()
                    if turn is not record or new_observations(record, prior)}
        if not blocking_ids or not evidence:
            hold("DIRECTED_NO_PROGRESS", "unchanged candidate requires new evidence for the finding")
        if not self.needs_readiness():
            self.verified_validation(workspace)
        self.details["review_followup"] = dict(evidence=evidence, findings=sorted(blocking_ids))
        self.details["final_review"] = None

    def record_findings(self, turn_id, findings):
        for finding in findings:
            finding_id = f"{turn_id}:{finding['id']}"
            self.details["findings"][finding_id] = dict(
                finding_id=finding_id, batch_id=self.batch["batch_id"], source_turn_id=turn_id,
                status="open", payload=finding, created_at=time.time(),
                addressed_by_turn_id=None, closed_by_accept_turn_id=None,
            )

    def shaped_recipe(self, candidate, *, prepare=False, reference=None):
        """Only an unbound shape may create inputs. Recovery is strictly read-only."""
        original = self.authority["recipe"]
        if not self.recipe_evolution:
            return original
        verify_delivery(self.repository, self.config, candidate)
        commit = candidate["commit"]
        batch_id = self.batch["batch_id"]
        directory = self.store.root / "inputs" / batch_id / commit
        if directory.resolve() != directory:
            hold("DIRECTED_INPUT_CHANGED", "candidate recipe directory is redirected")
        args = self.repository.checkout, commit, directory, self.config["validation"]
        if prepare:
            recipe = prepare_validation(*args)
        else:
            recipe, _ = resolve_validation(*args)
        if recipe["argv"][:-1] != original["argv"][:-1]:
            hold("DIRECTED_INPUT_CHANGED", "candidate interpreter or environment differs from F0")
        if prepare:
            return self.store.receipt(batch_id, self.json_bytes(recipe))

        if reference is None:
            reference = self.details.get("candidate_recipe")
        checksum = identity(recipe)
        metadata = self.store.root / "receipts" / batch_id / f"{checksum}.json"
        if reference != {"path": str(metadata), "sha256": checksum} or read_evidence(reference) != self.json_bytes(recipe):
            hold("DIRECTED_INPUT_CHANGED", "candidate invocation differs from the shaped source")
        try:
            verify_validation(recipe)
        except ValueError as exc:
            hold("DIRECTED_INPUT_CHANGED", str(exc))
        return recipe

    def validation_binding(self, intent, receipt=None):
        verify_originals(self.authority)
        candidate = self.details["final_candidate"]
        recipe = self.shaped_recipe(candidate)
        invocation = dict(argv=recipe["argv"], cwd=self.config["checkout"], recipe_sha256=recipe["sha256"])
        expected = dict(invocation, candidate=candidate, argv_sha256=identity(recipe["argv"]))
        if self.recipe_evolution:
            expected["candidate_recipe"] = self.details["candidate_recipe"]
        if any(intent.get(key) != value for key, value in expected.items()):
            hold("DIRECTED_VALIDATION_STALE", "validation intent differs from the shaped invocation")
        if receipt is not None:
            actual = dict(invocation, recipe_metadata_sha256=identity(recipe), candidate_commit=candidate["commit"],
                          candidate_tree=candidate["tree"], parent=candidate["parent"], batch_id=self.batch["batch_id"])
            if any(receipt.get(key) != value for key, value in actual.items()):
                hold("DIRECTED_VALIDATION_STALE", "receipt differs from the validation intent")
        return recipe

    def recover_stopped_validation(self, pending, receipt, *, confirm_reboot=False):
        """Return timeout cleanup for repair. Only interruption can restart qualification."""
        intent = pending["intent"]
        observation = intent.get("validation_observation") or {}
        process = intent.get("process") or {}
        timed_out = observation.get("error") == "validation timed out"
        interrupted = self.review_before_validation and observation.get("error") == "validation interrupted"
        if (receipt["execution_complete"] or not (timed_out or interrupted)
                or type(receipt["exit_code"]) is not int or receipt["exit_code"] == 0
                or process.get("owner_uid") != os.getuid()
                or not process.get("pid") or process["pid"] <= 1
                or process["pid"] != process.get("pgid")
                or not pending["created_at"] <= process["started_at"] <= observation["created_at"]):
            hold("DIRECTED_RECOVERY_SCOPE", "recovery requires a recorded interruption or timeout with a nonzero child exit")
        if confirm_reboot:
            boot = native.mac_boot()
            if boot["boot_time"] <= observation["created_at"] + 2:
                hold("DIRECTED_BOOT_UNKNOWN", "no verified reboot after the interrupted validation")
            cleanup = dict(interrupted_reboot=boot)
        else:
            proof = interrupted_validation_cleanup(intent, receipt)
            if not proof:
                hold("DIRECTED_VALIDATION_WRITER_UNKNOWN", "cannot establish cleanup of the stopped validation scope")
            cleanup = dict(interrupted_cleanup=proof)
        if timed_out:
            return cleanup
        self.require_quiet()
        candidate = self.details["final_candidate"]
        workspace = exact_workspace(self.repository, self.details["work_branch"], candidate["commit"], candidate["tree"])
        check_validation_identity(workspace.snapshot() != intent["before"], intent["git_before"],
                                  git_identity(self.repository), "After interruption cleanup", released=True)
        observed = dict(receipt=intent["validation_receipt"], exit_code=receipt["exit_code"],
                        execution_complete=False, writers_reconciled=True, **cleanup)
        review = self.details["turns"][-1]
        if review["turn_id"] != intent["readiness_turn_id"]:
            hold("DIRECTED_REVIEW_STALE", "interrupted validation belongs to another readiness review")
        manifest = review["manifest"]
        # Restore the independent readiness premises, not the interrupted result.
        # Its receipt stays in the completed effect; no run or retry count is reset.
        previous = manifest["validation"]
        original = self.details.copy()
        self.details.update(last_validation=unique_json(read_evidence(previous)) if previous else None,
                            validation_ref=previous, readiness_turn_id=manifest["readiness_turn_id"],
                            validation_retry=manifest["validation_retry"])
        try:
            self.verify_review(review, readiness=True)
            if previous:
                self.verified_validation(workspace)
            if not self.needs_readiness():
                hold("DIRECTED_VALIDATION_STALE", "the original approval no longer requires validation")
        except Exception:
            self.details.clear()
            self.details.update(original)
            raise
        self.details["validation_restart_of"] = pending["effect_id"]
        self.complete(pending, "validation", observed)
        self.progress.milestone("Interrupted validation cleanup reconciled | restart pending")

    def check_validation_launch(self, pending):
        if self.review_before_validation:
            self.close_decisions()
        else:
            self.fresh_decisions()
        intent = pending["intent"]
        before = self.repository.observe()
        check_validation_identity(before.snapshot() != intent["before"], intent["git_before"],
                                  git_identity(self.repository), "Before validation")
        return before, self.validation_binding(intent)

    def validation(self, pending, *, confirm_reboot=False):
        resuming = pending is not None
        recovered_cleanup = False
        if preparing_validation(pending):
            # Reconcile the original generation, including a lost stop reply.
            # Leave any pre-created streams intact. A fresh effect ID gets its
            # own directory after the ordinary approval and budget gates.
            self.check_validation_launch(pending)
            self.charge_time()
            self.store.complete(self.batch, pending, {"launched": False}, abandoned=True)
            return
        if pending:
            if "validation_receipt" in pending["intent"]:
                receipt = unique_json(read_evidence(pending["intent"]["validation_receipt"]))
                if "validation_observation" in pending["intent"]:
                    checked = receipt_from_observation(self, pending)
                    # Older receipts treated a reaped lane timeout as unknown
                    # cleanup. Only the cleanup finding and diagnostics can
                    # improve. All facts and incomplete qualification stay fixed.
                    recovered_cleanup = (receipt["execution_complete"] is False
                                         and receipt["writers_reconciled"] is False
                                         and checked["writers_reconciled"] is True
                                         and checked == dict(receipt, writers_reconciled=True, gaps=checked["gaps"]))
                    if not recovered_cleanup and checked != receipt:
                        hold("DIRECTED_VALIDATION_STALE", "receipt differs from retained execution observation")
            elif "validation_observation" in pending["intent"]:
                # The controller had observed the actual child exit and
                # retained the immutable output before the receipt was linked.
                receipt = receipt_from_observation(self, pending)
            else:
                candidate = pending["intent"]["candidate"]
                self.details["last_validation"] = {
                    "receipt_id": pending["effect_id"], "candidate_commit": candidate["commit"],
                    "candidate_tree": candidate["tree"], "exit_code": None, "execution_complete": False,
                    "gaps": ["the original child exit has no durable observation"],
                }
                hold("DIRECTED_VALIDATION_EXIT_LOST", "the recipe may have launched without a durable child exit",
                     "keep the checkout exclusive and inspect the original process and logs. A missing exit cannot be replayed")
        else:
            if self.interrupted():
                hold("DIRECTED_INTERRUPTED", "controller interrupted before validation launch")
            self.budget("validation_runs")
            self.require_quiet()
            candidate = self.details["final_candidate"]
            before = exact_workspace(self.repository, self.details["work_branch"], candidate["commit"], candidate["tree"])
            recipe = self.shaped_recipe(candidate)
            approval = {}
            if self.review_before_validation:
                # Do not spend a full run when no turn remains to assess its result.
                self.budget("turns")
                turns = self.details["turns"]
                review = turns[-1] if turns else None
                if not self.needs_readiness():
                    hold("DIRECTED_VALIDATION_STALE", "an applicable receipt already exists")
                self.verify_review(review, readiness=True)
                restart_id = self.details.get("validation_restart_of")
                restart = self.store.effect(restart_id) if restart_id else None
                if (restart and restart["batch_id"] == self.batch["batch_id"]
                        and restart["kind"] == "validation" and restart["status"] == "completed"
                        and ((restart["observed"] or {}).get("interrupted_reboot")
                             or (restart["observed"] or {}).get("interrupted_cleanup"))
                        and restart["intent"]["candidate"] == candidate
                        and restart["intent"]["readiness_turn_id"] == review["turn_id"]):
                    approval["restart_of"] = restart_id
                if self.details.get("last_validation"):
                    previous = self.verified_validation(before)
                    retry = self.details.get("validation_retry")
                    check_retry(review["result"], retry)
                    operator_approval = self.approved_validation_retry()
                    if (not retry or retry["receipt_id"] != previous["receipt_id"]
                            or (candidate["tree"] in self.details["same_tree_validation_retries"]
                                and not approval.get("restart_of")
                                and (not operator_approval or retry.get("operator_approval") != operator_approval))):
                        hold("DIRECTED_NO_PROGRESS", "no independent permission for a repeat on this tree")
                    if operator_approval:
                        approval["operator_validation_retry"] = operator_approval
                approval["readiness_turn_id"] = review["turn_id"]
            self.budget("validation_runs")
            self.check_stop()
            self.check_disk()
            pending = self.store.begin(self.batch, "validation", dict(
                phase="preparing", **approval,
                **({"candidate_recipe": self.details["candidate_recipe"]} if self.recipe_evolution else {}),
                candidate=candidate, before=before.snapshot(), git_before=git_identity(self.repository),
                argv=recipe["argv"], cwd=self.config["checkout"], recipe_sha256=recipe["sha256"], argv_sha256=identity(recipe["argv"]),
            ))
            timeout = self.config["validation"]["timeout_seconds"]
            self.check_stop()
            receipt = execute_recipe(self, pending, self.interrupted, timeout)
        if "validation_receipt" not in pending["intent"]:
            evidence = self.store.receipt(self.batch["batch_id"], self.json_bytes(receipt))
            self.store.amend_intent(pending, dict(pending["intent"], validation_receipt=evidence))
        self.progress(f"validation child exit {receipt['exit_code']}")
        if self.review_before_validation:
            self.details["readiness_turn_id"] = pending["intent"]["readiness_turn_id"]
            if retry := self.details.pop("validation_retry", None):
                self.details["same_tree_validation_retries"].setdefault(receipt["candidate_tree"], retry)
        self.details["last_validation"] = receipt
        self.details["validation_ref"] = pending["intent"]["validation_receipt"]
        self.validation_binding(pending["intent"], receipt)
        if receipt["receipt_id"] != pending["effect_id"]:
            hold("DIRECTED_VALIDATION_STALE", "receipt belongs to a different effect")
        intent = pending["intent"]
        observation = intent.get("validation_observation") or {}
        stopped = not receipt["execution_complete"] and reconcile_validation_stop(pending, receipt)
        if observation:
            # Full identity through the write. Only positive cleanup evidence
            # permits a later change confined to remote-tracking refs.
            check_validation_identity(not observation["workspace_after_clean"]
                                      or observation["workspace_after_sha256"] != identity(intent["before"]),
                                      intent["git_before"], observation["git_after"], "During validation")
            check_validation_identity(self.repository.observe().snapshot() != intent["before"], observation["git_after"],
                                      git_identity(self.repository), "After validation observation",
                                      released=receipt["writers_reconciled"] or stopped)
        error = observation.get("error")
        cleanup = None
        if (confirm_reboot or (error == "validation timed out" and not stopped and not receipt["writers_reconciled"])
                or (resuming and not self.interrupted() and self.review_before_validation
                    and error == "validation interrupted")):
            cleanup = self.recover_stopped_validation(pending, receipt, confirm_reboot=confirm_reboot)
            if cleanup is None:
                return
        elif stopped or (error == "validation timed out" and receipt["writers_reconciled"]):
            cleanup = (dict(cleanup_archive=receipt["archive"]) if recovered_cleanup or receipt["writers_reconciled"]
                       else dict(cleanup_trace=receipt["stderr"]))
        if cleanup:
            observed = dict(receipt=self.details["validation_ref"], exit_code=receipt["exit_code"],
                            execution_complete=False, writers_reconciled=True, **cleanup)
            try:
                self.require_quiet()
            except Hold as exc:
                if not resuming or exc.code != "DIRECTED_RUNTIME_UNRECONCILED":
                    raise
                observed["runtime_reboot"] = native.reboot_evidence(self, pending, self.details["runtime"])
            check_validation_identity(self.repository.observe().snapshot() != intent["before"], intent["git_before"],
                                      git_identity(self.repository), "After validation cleanup", released=True)
            # Commit cleanup, any retired runtime generation and the repair
            # handoff together. The original qualification stays incomplete.
            if "runtime_reboot" in observed:
                self.details.setdefault("runtime_history", []).append(self.details["runtime"])
                self.details["runtime"] = None
            self.complete(pending, "implement", observed)
            self.progress.milestone("Incomplete validation | cleanup verified, returning to IMPLEMENT")
            return
        if not receipt["writers_reconciled"]:
            hold("DIRECTED_VALIDATION_WRITER_UNKNOWN", "validation writer or process exit remains unresolved")
        if not receipt["execution_complete"]:
            self.details["deferred_hold"] = dict(
                code="DIRECTED_VALIDATION_INCOMPLETE",
                message="the retained validation receipt has unresolved execution or coverage gaps",
                next_action="inspect the retained gaps and logs, then resume for repair within the remaining budget")
        next_operation = "accept" if receipt["execution_complete"] else "implement"
        if receipt["execution_complete"] and receipt["exit_code"] != 0 and self.repair_red_validation():
            self.progress("Final validation red | returning to IMPLEMENT to check the fork delta")
            self.details["final_review"] = None
            next_operation = "implement"
        self.complete(pending, next_operation,
                      {"receipt": self.details["validation_ref"], "exit_code": receipt["exit_code"]})
        self.progress.validation(receipt)

    def verified_validation(self, workspace):
        receipt = unique_json(read_evidence(self.details["validation_ref"]))
        validation = self.store.effect(receipt["receipt_id"])
        if (not validation or validation["kind"] != "validation" or validation["status"] != "completed"
                or validation["batch_id"] != self.batch["batch_id"]
                or validation["intent"].get("validation_receipt") != self.details["validation_ref"]):
            hold("DIRECTED_VALIDATION_STALE", "missing matching completed validation effect")
        self.validation_binding(validation["intent"], receipt)
        if self.review_before_validation:
            ready_id = self.details.get("readiness_turn_id")
            ready = next((t for t in self.details["turns"] if t["turn_id"] == ready_id), None)
            if (not ready or validation["intent"].get("readiness_turn_id") != ready_id
                    or ready["purpose"] != "readiness" or (ready.get("result") or {}).get("verdict") != "pass"):
                hold("DIRECTED_VALIDATION_STALE", "validation belongs to another readiness review")
            # A prior controller could have spent a run on a split competing
            # decision. A matching export reproduces those bytes, not permission.
            if ready.get("decision"):
                observed = unique_json(read_evidence(ready["observation"]))
                open_ids = {k for k, item in ready["manifest"]["findings"].items() if item["status"] != "closed"}
                if native_result(observed, ready, open_ids) != (ready["result"], ready["decision"]):
                    hold("DIRECTED_REVIEW_STALE", "the retained readiness decision changed")
        if (receipt != self.details["last_validation"]
                or receipt["workspace_after_sha256"] != identity(workspace.snapshot())
                or not receipt["writers_reconciled"]):
            hold("DIRECTED_VALIDATION_STALE", "validation is not bound to the exact clean candidate and invocation")
        for key in ("archive", "stdout", "stderr"):
            read_evidence(receipt[key])
        if not receipt["execution_complete"]:
            hold("DIRECTED_VALIDATION_INCOMPLETE", "validation execution is incomplete")
        if type(receipt["exit_code"]) is not int:
            hold("DIRECTED_VALIDATION_INCOMPLETE", "validation exit is unknown")
        return receipt

    def verify_review(self, review, *, readiness=False):
        """Check the latest independent turn at both boundaries, before spending a run or moving a ref."""
        candidate = self.details["final_candidate"]
        purposes = {"readiness"} if readiness else {"final", "final_followup"}
        if not review or review["role"] != "accept" or review["purpose"] not in purposes:
            hold("DIRECTED_REVIEW_PURPOSE", "a current independent ACCEPT is required for this operation")
        if not review.get("decision"):
            hold("DIRECTED_SOURCE_MISSING", "historical review cannot prove terminal decision boundaries")
        if (review["status"] != "succeeded" or review != self.details["turns"][-1]
                or review["session_id"] != self.details["sessions"].get("accept")
                or any(turn["session_id"] == review["session_id"] and turn["role"] == "implement"
                       for turn in self.details["turns"])):
            hold("DIRECTED_REVIEW_INDEPENDENCE", "review is not the exact latest independent ACCEPT turn")
        effect = self.completed_prompt(review)
        if (effect["intent"]["prompt"] != {
                    key: review[key] for key in ("session_id", "prompt_message_id", "attempt_id", "request_hash")}
                or any(review[key] != value for key, value in effect["intent"]["invocation"].items())
                or effect["intent"].get("interrupted") or effect["intent"].get("continuation")
                or effect["intent"].get("terminal_observation") != review["observation"]
                or any(effect["observed"][key] != review[key] for key in ("observation", "report", "export"))):
            hold("DIRECTED_REVIEW_STALE", "review cannot be correlated with its completed dispatched effect")
        # A previous controller could finish a prompt after misclassifying
        # a contradictory read. Upgrading cannot make that permission usable.
        for turn in self.details["turns"]:
            if not turn.get("boundary"):
                continue
            completed = effect if turn["effect_id"] == review["effect_id"] else self.completed_prompt(turn)
            native.require_admission(completed["intent"].get("admission"))
            for ref in completed["intent"].get("unmatched_exports", {}).values():
                self.verify_unmatched(ref, unique_json(read_evidence(turn["observation"])))
        result = review["result"]
        if (review["candidate"] != candidate or review["scope"] !=
                self.config["validation"]["policy"]["qualification"]["approved_scope"]
                or result["purpose"] != review["purpose"]
                or result["verdict"] != "pass" or result["missing_evidence"]
                or any(finding["blocking"] for finding in result["findings"])):
            hold("DIRECTED_REVIEW_STALE", "review does not cover the exact candidate and mandatory scope")
        if review["boundary"] != review["decision"]["idle_id"]:
            hold("DIRECTED_REVIEW_STALE", "review no longer identifies its terminal idle")
        if review["actual_binding"] != native.execution_identity(self.binding("accept")):
            hold("DIRECTED_REVIEW_STALE", "review used a different role binding")
        manifest = review["manifest"]
        if (manifest.get("objections", {}) != objections(self.details["turns"][:-1], self.details)
                or identity(manifest) != review["manifest_sha256"] or manifest["candidate"] != candidate
                or manifest["checkpoint"] != self.details["current_checkpoint"]
                or (self.recipe_evolution and manifest.get("candidate_recipe") != self.details.get("candidate_recipe"))
                or manifest.get("engineering_context", {}) != self.details.get("engineering_context", {})
                or manifest.get("inherited_red_review") != self.active_inherited_red_review()
                or manifest["validation"] != self.details["validation_ref"]
                or manifest.get("readiness_turn_id") != self.details.get("readiness_turn_id")
                or manifest.get("validation_retry") != self.details.get("validation_retry")
                or manifest["authority_sha256"] != self.batch["authority_sha256"]
                or manifest["references"] != self.authority["references"]
                or manifest["knowledge"] != self.details["candidate_knowledge"]
                or manifest.get("review_followup") != self.details.get("review_followup")
                or manifest["findings"] != self.details["findings"]):
            hold("DIRECTED_EVIDENCE_STALE", "the review evidence manifest changed")
        if approval := manifest.get("inherited_red_review"):
            read_evidence(approval["comparison"])
        for note in manifest.get("engineering_context", {}).values():
            read_evidence(note["receipt"])
        read_evidence(review["prompt"])
        observed = unique_json(read_evidence(review["observation"]))
        if (observed["outcome"] != "succeeded" or not observed["assistant_message_ids"]
                or observed["identity"] != review["actual_binding"]
                or any(observed[key] != review[key] for key in ("session_id", "prompt_message_id", "attempt_id", "request_hash"))
                or review["prompt"]["sha256"] != review["request_hash"]):
            hold("DIRECTED_REVIEW_STALE", "native observation does not identify the dispatched review turn")
        exported = unique_json(read_evidence(review["export"]))
        verify_export(exported, observed)
        self.verify_history(exported["messages"], review["session_id"], review["prompt_message_id"])
        if (observed["assistant_text"].encode() != read_evidence(review["report"])
                or native_result(observed, review, set(self.details["findings"])) != (result, review.get("decision"))):
            hold("DIRECTED_REVIEW_STALE", "native result differs from the recorded verdict")
        verify_delivery(self.repository, self.config, candidate)
        knowledge = self.candidate_knowledge(candidate["commit"])
        if knowledge != manifest["knowledge"]:
            hold("DIRECTED_KNOWLEDGE_STALE", "final knowledge did not receive exact-tree review")
        # Recheck the originals behind the reviewed links, even on CAS recovery.
        for name, evidence in review["visible"].items():
            if name.startswith(("focused-", "report-", "continuation-")):
                read_evidence(evidence)
        blocking = {key for key, item in self.details["findings"].items()
                    if item["status"] != "closed" and item["payload"]["blocking"]}
        if not blocking <= set(result["resolved_finding_ids"]):
            hold("DIRECTED_FINDINGS_OPEN", "the independent review omitted explicit finding closure")
        self.fresh_decisions()
        return knowledge

    def evaluate_promotion_gate(self):
        self.lock.require_held(self.repository.layout)
        self.budget()
        verify_originals(self.authority)
        check_locator(self.repository, self.details["visible"])
        native.require_probe_cleanup(self.repository.layout)
        self.require_quiet()
        review = self.details.get("final_review")
        candidate = self.details["final_candidate"]
        knowledge = self.verify_review(review)
        result = review["result"]
        workspace = exact_workspace(self.repository, self.details["work_branch"], candidate["commit"], candidate["tree"])
        if checked_tip(self.repository, self.config["destination_branch"]) != self.details["destination_expected"]:
            hold("DIRECTED_DESTINATION_MOVED", "the destination CAS expected tip changed")
        receipt = self.verified_validation(workspace)
        if (receipt["exit_code"] == 0 and review.get("result_schema_version") in REVIEW_VERSIONS
                and not (result["validation_assessment"] or "").strip()):
            hold("DIRECTED_VALIDATION_ASSESSMENT_MISSING", "final PASS requires an evidence-linked assessment")
        if receipt["exit_code"] != 0:
            policy = self.config["validation"]["policy"]
            approval = self.active_inherited_red_review()
            if not policy["allow_inherited_preexisting"] and not approval:
                hold("DIRECTED_INHERITED_RED_FORBIDDEN", "frozen policy does not permit inherited preexisting failures")
            if not approval and not any(reference.get("execution_complete") and type(reference.get("exit_code")) is int
                       and reference["exit_code"] != 0
                       for reference in applicable_references(self.authority).values()):
                hold("DIRECTED_VALIDATION_REFERENCE_MISSING",
                     "no applicable completed reference records a nonzero outcome")
            assessment = result.get("validation_assessment")
            if not isinstance(assessment, str) or not assessment.strip():
                hold("DIRECTED_VALIDATION_ASSESSMENT_MISSING",
                     "nonzero PASS requires an explicit validation assessment")
        return dict(candidate=candidate, review=review["turn_id"], proof=review["manifest_sha256"],
                    validation=receipt["receipt_id"], knowledge=knowledge,
                    closed=result["resolved_finding_ids"],
                    validation_assessment=result.get("validation_assessment"))

    def promotion(self, pending):
        branch = self.config["destination_branch"]
        old = self.details["destination_expected"]
        tip = checked_tip(self.repository, branch)
        if pending:
            intent = pending["intent"]
            if tip == intent["new_value"]:
                self.finish_promotion(pending, tip)
                return
            if tip != intent["expected_old"]:
                hold("DIRECTED_DESTINATION_MOVED", "destination now holds a third commit")
            if self.context_pending() or not (self.details.get("final_review") or {}).get("decision"):
                # Local CAS is synchronous under this lock. The exact old
                # value proves no advance, so retire the stale permission.
                self.batch["next_operation"] = "implement" if self.context_pending() else "accept"
                self.details["final_review"] = None
                self.store.complete(self.batch, pending, {"unchanged_tip": tip}, abandoned=True)
                return
        try:
            gate = self.evaluate_promotion_gate()
        except Hold as exc:
            if pending is None and exc.code in {"DIRECTED_VALIDATION_ASSESSMENT_MISSING", "DIRECTED_FINDINGS_OPEN"}:
                rejected = self.details["final_review"]
                reason = rejection(rejected, exc.as_dict())
                self.details.setdefault("rejections", {})[rejected["turn_id"]] = reason
                # A report correction must retain any evidence-only handoff.
                followup = self.details.get("review_followup") or {}
                self.details["review_followup"] = dict(followup, rejected_turn_id=rejected["turn_id"], **exc.as_dict())
                self.details["final_review"] = None
                self.batch["next_operation"] = "accept"
                hold(exc.code, exc.message, resume_action(self.batch, "accept", reason))
            raise
        self.check_stop()
        candidate = gate["candidate"]
        intent = dict(destination_ref=ref(branch), expected_old=old, new_value=candidate["commit"],
                      final_tree=candidate["tree"], gate_sha256=identity(gate), gate=gate)
        if pending and pending["intent"] != intent:
            hold("DIRECTED_GATE_CHANGED", "current promotion gate no longer matches the original CAS intent")
        pending = pending or self.store.begin(self.batch, "promotion", intent)
        self.close_decisions()
        if self.evaluate_promotion_gate() != gate:
            hold("DIRECTED_GATE_CHANGED", "promotion premises changed during private runtime shutdown")
        self.check_stop()
        self.budget()
        if not self.repository.update_ref_cas(self.lock, intent["destination_ref"], candidate["commit"], old).updated:
            hold("DIRECTED_DESTINATION_MOVED", "destination compare-and-swap failed")
        self.finish_promotion(pending, checked_tip(self.repository, branch))

    def finish_promotion(self, effect, tip):
        # This path only records an already-observed exact ref effect; it cannot issue a new CAS.
        intent = effect["intent"]
        gate = intent["gate"]
        candidate = gate["candidate"]
        if (tip != intent["new_value"] or tip != candidate["commit"] or intent["final_tree"] != candidate["tree"]
                or intent["gate_sha256"] != identity(gate) or intent["destination_ref"] != ref(self.config["destination_branch"])
                or intent["expected_old"] != self.details["destination_expected"]):
            hold("DIRECTED_PROMOTION_UNRESOLVED", "observed destination does not identify the recorded CAS")
        verify_delivery(self.repository, self.config, candidate)
        accepted = dict(project_id=self.batch["project_id"], accepted_upstream=self.config["endpoint"], accepted_fork=tip,
                        batch_id=self.batch["batch_id"], knowledge=gate["knowledge"], updated_at=time.time())
        for key in gate["closed"]:
            self.details["findings"][key].update(status="closed", closed_by_accept_turn_id=gate["review"])
        self.details["final_candidate"] = candidate
        self.batch["status"] = "accepted"
        self.details["blocker"] = None
        self.complete(effect, "return_checkout", {"tip": tip, "observed_at": time.time()}, accepted=accepted)

    def release(self, pending, requested, bounded, *, recovering_stop=False):
        """Report only positive evidence. An idle runtime can still be needed for recovery."""
        record = self.details["runtime"]
        sessions = self.details["session_history"]
        kind = pending and pending["kind"]
        intent = pending["intent"] if pending else {}
        outcome = {"runtime": "unknown", "work": "unknown"}
        try:
            if kind == "runtime_start" or ("reopen" in intent and intent["reopen"].get("runtime") != record):
                return outcome
            if not record or native.runtime_stopped(record, sessions):
                outcome["runtime"] = "stopped" if record else "not started"
            else:
                stopping_prompt = requested and kind == "prompt" and intent["sent"] and not (
                    bounded or "reopen" in intent or "terminal_workspace" in intent)
                if stopping_prompt:
                    try:
                        native.interrupt_prompt(self, pending, reconcile=recovering_stop)
                    except Hold as exc:
                        if exc.code not in {"RUNTIME_HTTP_FAILED", "RUNTIME_HTTP_DEADLINE"} or not pending["intent"].get("stop"):
                            raise
                        # A request may have taken effect despite a lost reply.
                        # Observe the recorded stop; do not repeat its POST.
                        self.progress("Stop response unavailable | checking actual release")
                self.client = native.reattach(record, native.limits(self.runtime))
                self.require_quiet(releasing=True, wait_for_stop=bool(stopping_prompt))
                outcome["runtime"] = "idle"
                # A delayed POST can still admit work. A nested recovery launch
                # cannot safely be replaced again inside the same effect.
                if kind == "prompt" and intent["sent"] and not intent.get("acknowledgement"):
                    return outcome
                if requested and not bounded and "reopen" not in intent and not (
                        kind == "session_create" and intent["requested"]):
                    if kind == "prompt" and intent["sent"] and "terminal_workspace" not in intent:
                        # A stopped generation cannot explain any later edit.
                        # Keep this separate from a verified terminal observation.
                        snapshot = identity(self.repository.observe().snapshot())
                        self.store.amend_intent(pending, dict(pending["intent"], stopped_workspace_sha256=snapshot))
                    if (self.batch["next_operation"] in {"validation", "promotion"} and self.details["turns"]
                            and self.details["turns"][-1].get("decision") and self.details["turns"][-1]["role"] == "accept"):
                        self.close_decisions()
                    else:
                        if kind != "prompt" and self.details["turns"]:
                            self.fresh_decisions()
                        self.progress("Stopping private runtime | verifying shutdown")
                        native.stop_client(record, native.limits(self.runtime), sessions)
                    if not native.runtime_stopped(record, sessions):
                        outcome["runtime"] = "unknown"
                        return outcome
                    outcome["runtime"] = "stopped"
            if kind == "validation":
                receipt = self.details.get("last_validation") or {}
                if receipt.get("receipt_id") != pending["effect_id"] or not receipt.get("writers_reconciled"):
                    outcome["validation"] = "cleanup unknown"
                    return outcome
            outcome["work"] = "stopped"
        except (ForksyncError, OSError, KeyError, TypeError, ValueError) as exc:
            outcome["reason"] = getattr(exc, "code", type(exc).__name__)
            if isinstance(exc, native.ActiveSessions):
                self.remember_activity(exc.sessions)
            if isinstance(exc, native.ObservedWriter):
                outcome.update(work="still running", runtime="active")
            elif outcome["reason"] == "AUTH_QUIESCENCE_TIMEOUT" and self.client:
                try:
                    if set(self.client.active_sessions(deadline_seconds=self.client.deadline_seconds)) & set(sessions):
                        outcome.update(work="still running", runtime="active")
                except (ForksyncError, OSError, ValueError):
                    pass
            else:
                outcome["runtime"] = "unknown"
        return outcome

    def wait_model_retry(self, seconds):
        deadline = time.monotonic() + seconds
        while True:
            self.check_stop()
            self.budget("turns")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return
            time.sleep(min(remaining, 0.2))

    def drive(self, *, initializing=False, replacements=(), selected=None, confirm_reboot=False):
        self.progress.plan(self.batch)
        old_blocker = self.details.get("blocker")
        prior_turns = tuple(self.details["turns"])
        try:
            while True:
                operation = self.batch["next_operation"]
                pending = self.store.pending()
                if pending and pending["batch_id"] != self.batch["batch_id"]:
                    hold("DIRECTED_PENDING_EFFECT", "a different batch owns the unresolved effect")
                if pending and pending["kind"] not in {operation} | (
                        {"runtime_start", "session_create", "prompt"} if operation in {"implement", "accept"} else set()):
                    hold("DIRECTED_PENDING_EFFECT", "pending effect contradicts the journaled next operation")
                if selected:
                    if operation == "checkpoint":
                        delta = self.details.get("attributable_delta") or {}
                        if delta.get("turn_id") != selected["intent"]["prompt"]["attempt_id"]:
                            hold("DIRECTED_RECOVERY_SCOPE", "checkpoint belongs to another turn")
                    elif not (operation == "implement" and pending and pending["effect_id"] == selected["effect_id"]):
                        if self.details.get("deferred_hold"):
                            blocker = self.details.pop("deferred_hold")
                            hold(blocker["code"], blocker["message"], blocker.get("next_action"))
                        break
                # Reconcile a completed CAS even if its prior premises no longer hold.
                completed_cas = bool(pending and pending["kind"] == "promotion" and
                                     checked_tip(self.repository, self.config["destination_branch"]) == pending["intent"]["new_value"])
                # Older versions could complete a turn against a negative sample.
                # Reconcile issued work first. Check recovered turns once before
                # any new dispatch, shaping, validation or unperformed promotion.
                if (prior_turns and not completed_cas and operation in {"implement", "accept", "shape", "validation", "promotion"}
                        and not (pending and (pending["kind"] == "validation" or
                                              pending["kind"] == "prompt" and pending["intent"]["sent"]))):
                    for turn in prior_turns:
                        self.verify_admission(self.completed_prompt(turn), turn["observation"])
                    prior_turns = ()
                # A crash can land after linking a page but before comparing it.
                if not completed_cas and operation not in {"return_checkout", "done"}:
                    for evidence in self.details.get("history_fragments", {}).values():
                        self.check_recorded_fragment(evidence)
                if not completed_cas and any(stop.get("conflict") for stop in self.details.get("decision_stops", {}).values()):
                    hold("DIRECTED_FINALITY_UNKNOWN", "a recorded session changed across private runtime shutdown")
                # Preserve specific failures (for example an ACCEPT edit) and
                # checkpoint an attributed delta before exposing its deferred HOLD.
                if self.details.get("deferred_hold") and operation not in {"checkpoint", "restore"}:
                    blocker = self.details.pop("deferred_hold")
                    last = self.details["turns"][-1] if self.details["turns"] else {}
                    model_retries = last.get("rejection", {}).get("attempt", 0)
                    if (blocker["code"] == MODEL_UNAVAILABLE and pending is None and not selected
                            and not self.interrupted() and 0 < model_retries <= len(MODEL_RETRY_DELAYS)
                            and self.details["turns"][-1]["role"] == operation):
                        delay = MODEL_RETRY_DELAYS[model_retries - 1]
                        self.progress(f"{blocker['message']} | retry {model_retries}/{len(MODEL_RETRY_DELAYS)} "
                                      + (f"in {delay}s" if delay else "now"), permanent=True)
                        self.wait_model_retry(delay)
                        self.store.save(self.batch)
                    else:
                        hold(blocker["code"], blocker["message"], blocker.get("next_action", "inspect the original report and reconcile the recorded blocker"))
                if not completed_cas and operation not in {"done", "checkpoint"} and not (
                        pending and pending["kind"] in {"prompt", "validation"}):
                    self.check_stop()
                if not completed_cas and operation not in {"return_checkout", "done"}:
                    verify_originals(self.authority)
                    if operation not in INIT_OPERATIONS:
                        if checked_tip(self.repository, self.config["destination_branch"]) != self.details["destination_expected"]:
                            hold("DIRECTED_DESTINATION_MOVED", "destination moved during engineering")
                    if pending is None or pending["kind"] != "prompt":
                        check_locator(self.repository, self.details["visible"])
                if operation == "implement" and pending is None:
                    self.recover_stat_only_hold()
                if self.batch["next_operation"] == "implement" and pending is None:
                    self.recover_instruction_removal()
                operation = self.batch["next_operation"]
                if pending is None and operation in {"shape", "validation", "accept", "promotion"} and self.context_pending():
                    self.batch["next_operation"] = operation = "implement"
                    self.details["final_review"] = None
                    self.store.save(self.batch)
                if (not pending and (operation == "promotion" or (operation == "validation" and self.review_before_validation))
                        and self.details["turns"] and not self.details["turns"][-1].get("decision")):
                    # An unused aggregate-only verdict has no recoverable authorization.
                    self.details["final_review"] = None
                    self.batch["next_operation"] = operation = "accept"
                    self.store.save(self.batch)
                if replacements and pending is None:
                    self.replace_models(replacements)
                    replacements = ()
                    operation = self.batch["next_operation"]
                if operation == "done":
                    self.details["blocker"] = None
                    self.store.save(self.batch)
                    break
                if initializing and operation not in INIT_OPERATIONS:
                    break
                phase = ("recover " + pending["kind"] + " for " if pending else "") + operation.upper()
                if pending:
                    self.progress.milestone(f"Recovering {pending['kind']} | {operation.upper()}")
                self.progress(phase + " | observation unknown")
                if operation in GIT_OPERATIONS:
                    if operation in INIT_OPERATIONS:
                        native.require_probe_cleanup(self.repository.layout)
                        native.verify_profile(self.config)
                    if operation != "checkpoint":
                        self.check_stop()
                    git_step(self, operation)
                elif operation in {"implement", "accept"}:
                    self.prompt(operation, pending, bounded=bool(selected), confirm_reboot=confirm_reboot)
                elif operation == "validation":
                    self.validation(pending, confirm_reboot=confirm_reboot and selected is None)
                    confirm_reboot = False
                elif operation == "promotion":
                    self.promotion(pending)
                else:
                    hold("DIRECTED_NEXT_OPERATION_INVALID", "unknown directed operation")
                if self.batch["status"] == "hold" and old_blocker == self.details.get("blocker"):
                    self.batch["status"] = "active"
                    self.details["blocker"] = None
                    self.store.save(self.batch)
        except (ForksyncError, OSError, ValueError, SyntaxError) as exc:
            if isinstance(exc, native.ActiveSessions):
                self.remember_activity(exc.sessions)
            blocker = (exc.as_dict() if isinstance(exc, ForksyncError)
                       else {"code": "DIRECTED_IO_ERROR", "message": str(exc)})
            pending = self.store.pending()
            if preparing_validation(pending) and pending["batch_id"] == self.batch["batch_id"]:
                self.store.complete(self.batch, pending, {"launched": False}, abandoned=True)
            if blocker.get("next_action") in (None, "reconcile the recorded evidence before resuming"):
                if blocker["code"] == "DIRECTED_FINALITY_UNKNOWN":
                    blocker["next_action"] = ("Keep the batch sessions exclusive. Inspect their native events and "
                                              "the private shutdown record. A conflicting event blocks reuse of this decision.")
                elif blocker["code"].startswith("AUTH_") or blocker["code"] in {
                        "DIRECTED_DECISION_SUPERSEDED", "DIRECTED_SOURCE_MISSING"}:
                    blocker["next_action"] = ("Keep the checkout exclusive. Compare the original prompt, native "
                                              "observation, export and session tail. Do not redispatch or edit the journal.")
                else:
                    blocker.setdefault("next_action", "reconcile the recorded blocker before resuming")
            if blocker["code"] == "DIRECTED_DECISION_SUPERSEDED" or (
                    blocker["code"] == "DIRECTED_BUDGET_EXHAUSTED" and pending and pending["kind"] == "promotion") or (
                    blocker["code"] == "DIRECTED_FINALITY_UNKNOWN"
                    and any(stop.get("conflict") for stop in self.details.get("decision_stops", {}).values())):
                self.retire_unused_permission(blocker)
            if self.batch["status"] != "accepted":
                self.batch["status"] = "hold"
            recovering_stop = blocker["code"] == "DIRECTED_STOP_PENDING"
            requested = self.interrupted() or recovering_stop
            release = self.release(self.store.pending(), requested, bool(selected), recovering_stop=recovering_stop)
            if not requested and self.interrupted():
                requested = True
                release = self.release(self.store.pending(), True, bool(selected))
            if requested and release["work"] == "stopped" and blocker["code"] in {
                    "DIRECTED_WRITER_ACTIVE", "DIRECTED_STOP_PENDING"}:
                blocker.update(code="DIRECTED_INTERRUPTED", message="the requested private runtime stop was reconciled")
            blocker.update(stop_requested=requested, release=release)
            if release["work"] != "stopped":
                evidence = "validation logs and lane cleanup" if "validation" in release else "owned session and job inventory"
                blocker["next_action"] = f"keep the checkout exclusive and check directed status and {evidence} before resuming"
                if requested and (self.store.pending() or {}).get("intent", {}).get("stop"):
                    blocker["next_action"] += (
                        f"; reconcile the recorded stop with forksync directed resume --checkout "
                        f"{self.repository.checkout} --run-id {self.batch['batch_id']}")
            elif requested and blocker["code"] in {"DIRECTED_INTERRUPTED", "DIRECTED_PROMPT_NOT_DISPATCHED",
                                                   "DIRECTED_TURN_UNRESOLVED"}:
                blocker["next_action"] = (
                    f"forksync directed resume --checkout {self.repository.checkout} "
                    f"--run-id {self.batch['batch_id']}")
            self.details["blocker"] = blocker
            self.charge_time()
            pending = self.store.pending()
            stop = dict(operation=self.batch["next_operation"], blocker=blocker, consumption=self.details["consumption"].copy(),
                        effect_id=pending["effect_id"] if pending else None,
                        turn_id=self.details["turns"][-1]["turn_id"] if self.details["turns"] else None)
            self.details.setdefault("stops", []).append(stop)
            self.store.save(self.batch)
        pending = self.store.pending()
        result = _status(self.repository, self.batch, self.store.accepted(self.batch["project_id"]), pending)
        if initializing and not result["blocker"]:
            self.progress.milestone("Draft activated | ready for directed run")
        else:
            self.progress.finish(result, pending)
        if selected and result["status"] == "active":
            result["status"] = "partial"
        return result
