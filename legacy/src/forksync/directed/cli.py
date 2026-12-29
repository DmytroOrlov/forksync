"""Directed operator commands registered by the existing CLI."""

import json
import os
import shlex
import sqlite3
import subprocess
import sys
import time

from ..git_engine import GitRepository
from ..outcomes import ForksyncError
from .config import DirectedConfig
from .disk import describe_disk
from .controller import _interrupt_event, activity_event, _lock, drive_batch, init_batch, retire_batch, status
from .native import probe_runtime
from .progress import terminal_text
from .telegram import notify_completion
from .state import DirectedStore, hold, state_directory


def register(subparsers):
    directed = subparsers.add_parser("directed", help="maintain a selected fork endpoint")
    commands = directed.add_subparsers(dest="directed_command", required=True)
    for name in ("recommend", "probe", "init", "run", "resume", "status", "interrupt", "retire"):
        parser = commands.add_parser(name)
        parser.add_argument("--checkout", help="repository checkout (default: current Git checkout root)")
        parser.add_argument("--json", dest="json_output", action="store_true")
        if name in {"probe", "init", "resume"}:
            parser.add_argument("--config", required=name != "resume")
        if name in {"init", "run"}:
            parser.add_argument("--recover-measurement", "--retry-measurement", dest="recover_measurement",
                                action="store_true",
                                help="explicitly authorize recovery of a conclusively stopped pre-batch measurement")
        if name == "recommend":
            parser.description = "Compare upstream endpoints and request one advisory OpenCode plan, without starting an update."
            parser.add_argument("--target", required=True, metavar="COMMIT", help="wanted upstream horizon")
            parser.add_argument("--upstream", metavar="COMMIT", help="explicit verified common base")
            parser.add_argument("--candidate", action="append", default=[], metavar="COMMIT",
                                help="also preview this integrated endpoint (repeatable)")
            parser.add_argument("--evidence-only", action="store_true", help="local comparisons without OpenCode")
            parser.add_argument("--yes", action="store_true", help="approve one turn using retained settings")
        if name == "run":
            source = parser.add_mutually_exclusive_group(required=True)
            source.add_argument("--config")
            source.add_argument("--target", metavar="COMMIT",
                                help="local commit ID. On first use select OpenCode interactively without a config file")
            parser.add_argument("--engineering-context", metavar="PATH")
            parser.add_argument("--series", metavar="OID,...|single",
                                help="default: preserve linear fork history; ordered full reference IDs or single for one net commit")
            parser.add_argument("--scope", help="authorize this update under the full fork contract, local delivery only")
            parser.add_argument("--destination", metavar="BRANCH", help="separate local destination branch")
            parser.add_argument("--upstream", metavar="COMMIT", help="explicit common base when the merge base is ambiguous")
            parser.add_argument("--mandatory-repair", metavar="TEXT",
                                help="explicit named mandatory repair for a measured failing F0 (FR-011)")
            parser.add_argument("--measure-f0", action="store_true",
                                help="require a complete F0 receipt before the first update; measure if missing")
            parser.add_argument("--f0-evidence", "--evidence", dest="f0_evidence", metavar="ZIP",
                                help="existing complete verified native F0 receipt archive")
            parser.add_argument("--yes", "--approve", dest="approve", action="store_true",
                                help="approve the printed plan using retained settings")
        if name == "retire":
            parser.add_argument("--run-id", required=True)
            parser.add_argument("--reason", required=True)
        if name == "resume":
            parser.add_argument("--run-id")
            parser.add_argument("--recover-prompt", metavar="EFFECT_ID")
            parser.add_argument("--confirm-reboot", action="store_true",
                                help="confirm this Mac restarted after the selected prompt or pending validation")
            parser.add_argument("--engineering-context", metavar="PATH")
            parser.add_argument("--retry-validation", action="store_true",
                                help="authorize one extra full run on the unchanged red candidate with new --engineering-context")
            parser.add_argument("--review-inherited-red", metavar="ZIP",
                                help="review the exact retained complete red receipt against executed comparison evidence")
            parser.add_argument("--replace-model", action="append", default=[])


def handle(args):
    from ..cli import _emit

    notify = args.directed_command in {"run", "resume"}
    started = time.monotonic()
    payload = None
    # These credentials belong to the operator's CLI, not subprocesses,
    # the candidate recipe, or the selected model. Restore the caller's env.
    telegram = {key: os.environ.pop(key) for key in ("TELEGRAM", "TELEGRAM_CHAT_ID")
                if notify and key in os.environ}

    def emit(value):
        nonlocal payload
        payload = value
        return _emit(value, as_json=args.json)

    try:
        if args.directed_command in {"run", "resume", "recommend"}:
            # Keep repeated signals harmless through lock release and JSON emission.
            with _interrupt_event() as interrupted:
                return _handle(args, interrupted, emit=emit)
        return _handle(args, emit=emit)
    finally:
        if notify:
            try:
                # Lock-owning commands have returned or unwound. A delivery
                # failure must never change the journal or CLI exit.
                notify_completion(telegram, args.directed_command, payload,
                                  run_id=getattr(args, "run_id", None),
                                  elapsed=time.monotonic() - started)
            finally:
                os.environ.update(telegram)


def _checkout(value):
    if value is not None:
        return value
    try:
        completed = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=os.getcwd(),
                                   capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as exc:
        hold("DIRECTED_CHECKOUT_REQUIRED", f"could not determine the current Git checkout root: {exc}")
    if completed.returncode != 0 or not completed.stdout.strip():
        hold("DIRECTED_CHECKOUT_REQUIRED", "run from a Git checkout or supply --checkout",
             "cd to the prepared fork checkout or pass --checkout PATH")
    return completed.stdout.strip()


def _status_headline(payload):
    disk = describe_disk(payload["disk"])
    space = "disk ok" if payload["disk"]["state"] == "ok" else disk
    state = payload["status"]
    if "retirement_reason" in payload and state == "hold":
        return "retirement pending | " + space
    if "batch_id" not in payload or "retirement_reason" in payload:
        return payload["detail"].removesuffix(" | " + disk) + " | " + space
    if state == "accepted" and payload["operation"] == "done":
        tip = payload.get("destination_tip")
        parts = [payload["destination_branch"] + (f" at {tip[:12]}" if tip else "")]
    else:
        parts = ["checkout return pending" if payload["operation"] == "return_checkout" else payload["operation"].upper()]
        activity = payload["activity"]
        event = activity_event(activity)
        redundant = activity["source"] == "journal" and (event == "unknown" or (state == "hold" and event == "awaiting dispatch"))
        if not redundant:
            parts.append(f"{activity['source']}: {event}")
        if commit := (payload.get("current_checkpoint") or {}).get("commit"):
            parts.append("checkpoint " + commit[:12])
    if state != "hold" and payload.get("next_action"):
        action = _status_action(payload)
        if action != payload["operation"]:
            parts.append(action)
    return " | ".join([*parts, space])


def _status_action(payload):
    action = payload["next_action"]
    if not payload.get("blocker") and payload.get("pending_effect") and action == payload.get("operation"):
        return "observe or reconcile the pending effect before resuming"
    # Preserve any stop reconciliation command appended to this historical guidance.
    old = "keep the checkout exclusive and check directed status and "
    if action.startswith(old):
        return "Keep the checkout exclusive. Check " + action[len(old):]
    return action


def _print_hold_diagnostics(payload, checkout, *, compact=False):
    """Present retained observations; never infer that a checkout is released."""
    def line(message):
        print(terminal_text(message), file=sys.stderr, flush=True)

    blocker = payload.get("blocker") or {}
    code = blocker.get("code")
    release = blocker.get("release") or {}
    if compact:
        if code:
            message = blocker.get("message") if payload.get("batch_id") else None
            line(code + (" — " + message if message else ""))
        entries = [f"{key} {release[key]}" for key in ("work", "runtime", "validation", "reason")
                   if key in release and not (key == "reason" and release[key] == code)]
        if entries:
            line("Last recorded: " + ", ".join(entries))
    elif code:
        line("Blocker: " + json.dumps(code))
    if payload.get("batch_id") and payload.get("consumption"):
        if not compact:
            checkpoint = (payload.get("current_checkpoint") or {}).get("commit")
            line(f"Checkpoint {checkpoint} | destination {json.dumps(payload['destination_branch'])} "
                 f"at {payload['destination_tip']} | shaped={bool(payload.get('final_candidate'))} | "
                 f"validations={payload['consumption']['validation_runs']} | ACCEPT turns={payload['review_turns']} | "
                 f"pending={json.dumps(payload.get('pending_effect'))}")
        pending = payload.get("pending_effect") or {}
        if blocker.get("code") == "DIRECTED_ADMISSION_CONFLICT":
            line("The original writer check does not authorize this turn. A later idle session cannot repair it.")
        if pending.get("kind") == "prompt":
            if pending.get("sent") is False:
                line("Prompt not sent. One turn is reserved. Resuming after release may incur costs." if compact else
                     "Prompt not sent. One turn is reserved. After release, resume may send this request and incur model costs.")
            elif pending.get("sent") is True:
                line("Prompt possibly sent. Resume checks it without resending. Later turns can incur costs." if compact else
                     "Prompt possibly sent. Resume checks the original request without resending it. Later turns can incur costs.")
        if payload.get("rejections"):
            reason = payload["rejections"][-1]
            if compact:
                message = "" if reason.get("message") == blocker.get("message") else " | " + json.dumps(reason.get("message"))
                line(f"Last rejected {reason['role'].upper()} {reason['purpose']}{message} | {reason['eligibility']}")
            else:
                line(f"Last rejected {reason['role'].upper()} {reason['purpose']} ({reason['seconds']:.1f}s) "
                     f"{reason['code']} | {json.dumps(reason['message'])} | {reason['eligibility']}")
                line(f"  Checkpoint {reason['checkpoint']} | new changes retained={reason['retained_change']}")
                for name in ("report", "observation", "export"):
                    line(f"  {name}: " + json.dumps(reason[name]["path"]))
            if reason.get("reported_objections") and reason["role"] == "accept":
                line("  ACCEPT reported " + json.dumps(reason["reported_objections"])[:800])
        if not compact:
            for name, ref in payload.get("pending_evidence", {}).items():
                line(f"  {name}: " + json.dumps(ref["path"]))
    if release and not compact:
        line("Last recorded release: " + ", ".join(
            f"{key}={json.dumps(release[key])}" for key in ("work", "runtime", "validation", "reason") if key in release))
    receipt = payload.get("last_validation")
    if receipt and (not compact or receipt.get("exit_code") != 0 or not receipt.get("execution_complete")
                    or not receipt.get("writers_reconciled")):
        line(f"Last validation receipt: exit={receipt.get('exit_code')}, "
             f"complete={receipt.get('execution_complete')}, "
             f"writers reconciled in receipt={receipt.get('writers_reconciled', 'unknown')}")
        for gap in (receipt.get("gaps") or [])[:4]:
            detail = json.dumps(gap, ensure_ascii=True)
            line("  - " + (detail if len(detail) <= 800 else detail[:800] + " [truncated]"))
        for key in ("stderr", "stdout", "archive"):
            if path := (receipt.get(key) or {}).get("path"):
                line(f"  {key}: " + json.dumps(path))
    if path := (payload.get("activity") or {}).get("stderr_path"):
        line("Pending validation stderr: " + json.dumps(path))
    if payload.get("batch_id") and not compact:
        line("Read-only status: " + _status_command(checkout))


def _status_command(checkout):
    target = [] if checkout in (None, ".") else ["--checkout", checkout]
    return shlex.join(["forksync", "status", *target, "--json"])


def _handle(args, interrupted=None, *, emit):
    from ..cli import _error_payload, _state_path, cmd_interrupt, check_legacy_effects

    name = args.directed_command
    command = f"directed {name}"
    try:
        requested_checkout = args.checkout
        args.checkout = _checkout(requested_checkout)
        if name == "recommend":
            from ..store import RepositoryLock
            from .recommend import recommend
            # A pure Git comparison needs the same lock, without native PID observation.
            acquire = RepositoryLock.acquire if args.evidence_only else _lock
            with acquire(args.checkout) as lock:
                check_legacy_effects(lock, _state_path(None))
                payload = recommend(lock, args, interrupted)
        elif name == "init":
            payload = init_batch(args.checkout, args.config,
                                 check_legacy=lambda lock, repo: check_legacy_effects(lock, _state_path(None)),
                                 recover_measurement=args.recover_measurement)
            if payload["status"] == "active":
                payload["status"] = "partial"
        elif name == "run" and args.target is not None:
            payload = init_batch(args.checkout, None, target=args.target, scope=args.scope,
                                 engineering_context=args.engineering_context, interrupted=interrupted,
                                 destination=args.destination, series=args.series,
                                 upstream=args.upstream, mandatory_repair=args.mandatory_repair,
                                 evidence=args.f0_evidence, approve=args.approve, measure_f0=args.measure_f0,
                                 recover_measurement=args.recover_measurement)
        elif name == "run" and (args.scope is not None or args.engineering_context is not None
                                or args.destination is not None or args.series is not None
                                or args.upstream is not None or args.mandatory_repair is not None
                                or args.f0_evidence is not None or args.recover_measurement or args.measure_f0):
            hold("DIRECTED_CONFIG_INVALID", "scope and other target options require --target")
        elif name in {"run", "resume"}:
            payload = drive_batch(args.checkout, args.config, interrupted=interrupted, run_id=getattr(args, "run_id", None),
                                  recover_prompt=getattr(args, "recover_prompt", None),
                                  confirm_reboot=getattr(args, "confirm_reboot", False),
                                  engineering_context=getattr(args, "engineering_context", None),
                                  replace_model=getattr(args, "replace_model", ()),
                                  retry_validation=getattr(args, "retry_validation", False),
                                  review_inherited_red=getattr(args, "review_inherited_red", None))
        elif name == "retire":
            payload = retire_batch(args.checkout, args.run_id, args.reason)
        elif name == "status":
            payload = status(args.checkout)
            if payload["status"] == "active":
                payload.update(status="partial", batch_status="active")
        elif name == "interrupt":
            return cmd_interrupt(args)
        else:
            with _lock(args.checkout) as lock:
                repository = GitRepository.open(lock.layout.checkout)
                accepted = None
                if (state_directory(lock.layout) / "state.db").exists():
                    with DirectedStore(lock.layout) as store:
                        batch = store.batch()
                        accepted = store.accepted(batch["project_id"]) if batch else None
                config = DirectedConfig.load(args.config, repository, accepted)
                result = probe_runtime(config, repository)
                payload = {"status": "partial", "probe": result, "detail": "runtime compatibility probe completed"}
        code = 0 if name == "status" else {
            "accepted": 0, "retired": 0, "partial": 1, "hold": 3,
            "evidence": 0, "recommended": 0, "blocked": 3,
        }.get(payload["status"], 6)
        if payload.get("blocker") and name != "status":
            code = 3
        human_status = name == "status" and not args.json
        if human_status:
            emit(dict(payload, command=command, exit_code=code, detail=_status_headline(payload)))
            sys.stdout.flush()
        if (not args.json and payload.get("next_action")
                and payload.get("status") in {"hold", "failed", "security_failure"}):
            try:
                _print_hold_diagnostics(payload, requested_checkout, compact=human_status)
                if reported := payload.get("implementation_hold"):
                    print("IMPLEMENT reported (not independently verified):", file=sys.stderr, flush=True)
                    for blocker in reported["reported_blockers"][:3]:
                        message = json.dumps(blocker, ensure_ascii=True)
                        # Model-authored text is untrusted: do not emit terminal control codes.
                        print("  - " + (message if len(message) <= 800 else message[:800] + " [truncated]"),
                              file=sys.stderr, flush=True)
                    if len(reported["reported_blockers"]) > 3:
                        print("  More reported blockers in the retained report.", file=sys.stderr, flush=True)
                    print("IMPLEMENT report: " + json.dumps(reported["report"]["path"]),
                          file=sys.stderr, flush=True)
                action = _status_action(payload) if human_status else payload["next_action"]
                print(f"Next: {terminal_text(action)}", file=sys.stderr, flush=True)
                if human_status and payload.get("batch_id"):
                    print("Details: " + terminal_text(_status_command(requested_checkout)), file=sys.stderr, flush=True)
            except (OSError, ValueError):
                pass
        if human_status and not payload.get("blocker") and payload.get("rejections"):
            reason = payload["rejections"][0]
            print(terminal_text(f"First rejection {reason['code']} | {reason['message']} | "
                                f"report {reason['report']['path']} | full history in status --json"), file=sys.stderr)
        return code if human_status else emit(dict(payload, command=command, exit_code=code))
    except ForksyncError as exc:
        payload = _error_payload(command, exc)
        if payload["exit_code"] == 3:
            payload.update(blocker=exc.as_dict(), next_action=exc.next_action)
        if exc.next_action:
            try:
                print(f"Next: {terminal_text(exc.next_action)}", file=sys.stderr, flush=True)
            except (OSError, ValueError):
                pass
        return emit(payload)
    except (OSError, ValueError, sqlite3.Error) as exc:
        return emit({"command": command, "status": "failed", "exit_code": 2,
                     "detail": f"directed state or input could not be read ({type(exc).__name__})"})
